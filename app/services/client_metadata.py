from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Final

import httpx
import structlog
from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import OAuthClient
from app.models.oauth import CLIENT_ID_LENGTH
from app.schemas.oauth import AuthMethod, ClientMetadataDocument
from app.services.authorize import AuthorizeError, is_url_client

log = structlog.get_logger()

FETCH_SECONDS: Final = 5.0
DOCUMENT_MAX_BYTES: Final = 5 * 1024
CACHE_MAX_SECONDS: Final = 3600
EXPIRES_AT: Final = "metadata_expires_at"
MAX_LOOKUPS: Final = 16
_HOST: Final = re.compile(r"[a-z0-9.-]+")
_JSON_TYPE: Final = re.compile(r"application/([a-z0-9.-]+\+)?json")
_LOOKUP_THREADS: Final = ThreadPoolExecutor(max_workers=8, thread_name_prefix="client-lookup")
_free_lookups: Final = threading.BoundedSemaphore(MAX_LOOKUPS)


def _refused(description: str) -> AuthorizeError:
    return AuthorizeError("invalid_client", description)


def _host(url: httpx.URL) -> str:
    return url.raw_host.decode("ascii")


def _document_url(client_id: str) -> httpx.URL:
    if len(client_id) > CLIENT_ID_LENGTH:
        raise _refused(f"client_id URL must be at most {CLIENT_ID_LENGTH} characters")
    if not client_id.startswith("https://"):
        raise _refused("client_id URL must use https")
    try:
        url = httpx.URL(client_id)
    except httpx.InvalidURL as exc:
        raise _refused("client_id is not a valid URL") from exc
    if str(url) != client_id:
        raise _refused("client_id URL must be in its normal form")
    if url.userinfo or "#" in client_id or url.port is not None or url.path == "/":
        raise _refused("client_id URL must have a path and no user, port or fragment")
    if not _HOST.fullmatch(_host(url)):
        raise _refused("client_id host may only have letters, digits, dots and hyphens")
    return url


async def _resolve(host: str) -> list[str]:
    if not _free_lookups.acquire(blocking=False):
        raise AuthorizeError(
            "temporarily_unavailable", "too many client hosts are being looked up", 503
        )
    lookup = _LOOKUP_THREADS.submit(
        socket.getaddrinfo, host, 443, socket.AF_INET, socket.SOCK_STREAM
    )
    lookup.add_done_callback(lambda _: _free_lookups.release())
    return [str(sockaddr[0]) for *_, sockaddr in await asyncio.wrap_future(lookup)]


def _is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    return ip.is_global and not ip.is_multicast


async def _public_address(host: str) -> str:
    try:
        addresses = await _resolve(host)
    except (OSError, UnicodeError):
        addresses = []
    if not addresses or not all(map(_is_public, addresses)):
        raise _refused("client_id host does not resolve to a public address")
    return addresses[0]


async def _fetch(url: httpx.URL) -> tuple[bytes, str]:
    host = _host(url)
    address = await _public_address(host)
    async with (
        httpx.AsyncClient(trust_env=False, follow_redirects=False) as client,
        client.stream(
            "GET",
            url.copy_with(host=address),
            headers={"Host": host, "Accept": "application/json", "Accept-Encoding": "identity"},
            extensions={"sni_hostname": host},
        ) as response,
    ):
        if response.status_code != httpx.codes.OK:
            raise _refused(
                f"client metadata document returned HTTP {response.status_code}, expected 200"
            )
        content_type = response.headers.get("content-type", "").partition(";")[0].strip().lower()
        if not _JSON_TYPE.fullmatch(content_type):
            raise _refused("client metadata document must be served as JSON")
        body = b""
        async for chunk in response.aiter_raw():
            body += chunk
            if len(body) > DOCUMENT_MAX_BYTES:
                raise _refused(
                    f"client metadata document is larger than {DOCUMENT_MAX_BYTES} bytes"
                )
        return body, response.headers.get("cache-control", "")


def _parse(body: bytes, client_id: str) -> ClientMetadataDocument:
    try:
        document = ClientMetadataDocument.model_validate_json(body)
    except ValidationError as exc:
        error = exc.errors()[0]
        problem = ": ".join([*map(str, error["loc"]), error["msg"]])
        raise _refused(f"client metadata document is not valid: {problem}") from exc
    if document.client_id != client_id:
        raise _refused("client_id in the client metadata document does not match its URL")
    return document


def _cache_seconds(cache_control: str) -> int:
    directives = [part.strip().lower().partition("=") for part in cache_control.split(",")]
    if {name for name, _, _ in directives} & {"no-store", "no-cache", "private"}:
        return 0
    ages = [value for name, _, value in directives if name == "max-age"]
    if len(ages) != 1 or not ages[0].isdecimal():
        return 0
    return min(int(ages[0][:10]), CACHE_MAX_SECONDS)


async def _load(client_id: str, url: httpx.URL) -> tuple[ClientMetadataDocument, int]:
    try:
        async with asyncio.timeout(FETCH_SECONDS):
            body, cache_control = await _fetch(url)
    except (httpx.HTTPError, OSError) as exc:
        raise _refused("client metadata document could not be fetched") from exc
    return _parse(body, client_id), _cache_seconds(cache_control)


def _is_fresh(client: OAuthClient | None) -> bool:
    expires_at = client.metadata_json.get(EXPIRES_AT) if client is not None else None
    return expires_at is not None and datetime.fromisoformat(expires_at) > datetime.now(UTC)


async def refresh_url_client(factory: async_sessionmaker[AsyncSession], client_id: str) -> None:
    try:
        url = _document_url(client_id)
        async with factory() as session:
            if _is_fresh(await session.get(OAuthClient, client_id)):
                return
        document, cache_seconds = await _load(client_id, url)
    except AuthorizeError as exc:
        log.warning(
            "client_metadata_document_refused",
            client_id=client_id[:CLIENT_ID_LENGTH],
            reason=exc.description,
        )
        raise

    expires_at = datetime.now(UTC) + timedelta(seconds=cache_seconds)
    current = {
        "client_name": document.client_name,
        "redirect_uris": document.redirect_uris,
        "metadata_json": {EXPIRES_AT: expires_at.isoformat()},
    }
    async with factory() as session:
        await session.execute(
            insert(OAuthClient)
            .values(
                client_id=client_id,
                grant_types=["authorization_code", "refresh_token"],
                response_types=["code"],
                scope="",
                token_endpoint_auth_method=AuthMethod.NONE,
                **current,
            )
            .on_conflict_do_update(
                index_elements=[OAuthClient.client_id],
                set_={**current, "updated_at": func.now()},
            )
        )
        await session.commit()
    log.info("client_metadata_document_fetched", client_id=client_id, cache_seconds=cache_seconds)


def verified_host(client_id: str) -> str | None:
    return _host(httpx.URL(client_id)) if is_url_client(client_id) else None
