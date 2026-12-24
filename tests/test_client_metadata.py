import asyncio
import json
import secrets
import socket
import threading
from collections.abc import AsyncIterator, Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
import respx
from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import OAuthClient
from app.services import client_metadata
from tests.oauth_flow import REDIRECT, SECRET, mcp_status, pkce, refresh

PUBLIC = "93.184.215.14"
SLOW_HOST = "slow.example.com"
real_resolve = client_metadata._resolve
LOOPBACK_CALLBACK = "http://localhost/callback"


@pytest.fixture(autouse=True)
def web() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_called=False) as router:
        yield router


@pytest.fixture(autouse=True)
def resolves_to(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    def answer(*addresses: str) -> None:
        async def resolve(host: str) -> list[str]:
            return list(addresses)

        monkeypatch.setattr(client_metadata, "_resolve", resolve)

    answer(PUBLIC)
    return answer


@pytest.fixture
def slow_dns(monkeypatch: pytest.MonkeyPatch) -> Iterator[threading.Event]:
    answers = threading.Event()
    lookup = socket.getaddrinfo

    def getaddrinfo(host: str, *args: Any, **kwargs: Any) -> Any:
        if host == SLOW_HOST:
            answers.wait(10)
            raise socket.gaierror
        return lookup(host, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)
    monkeypatch.setattr(client_metadata, "_resolve", real_resolve)
    yield answers
    answers.set()


def new_client_id(host: str = "app.example.com") -> str:
    return f"https://{host}/oauth/{secrets.token_hex(8)}.json"


def document(client_id: str, /, **overrides: object) -> dict[str, object]:
    return {
        "client_id": client_id,
        "client_name": "Example App",
        "redirect_uris": [REDIRECT],
        "token_endpoint_auth_method": "none",
        **overrides,
    }


def serve(
    web: respx.MockRouter,
    client_id: str,
    body: bytes | None = None,
    /,
    *,
    cache_control: str | None = "max-age=300",
    content_type: str | None = "application/json",
    **overrides: object,
) -> respx.Route:
    sent = {"Cache-Control": cache_control, "Content-Type": content_type}
    headers = {name: value for name, value in sent.items() if value}
    content = json.dumps(document(client_id, **overrides)) if body is None else body
    return web.get(host=PUBLIC, path=httpx.URL(client_id).path).mock(
        return_value=Response(200, content=content, headers=headers)
    )


def json_response(chunks: AsyncIterator[bytes]) -> Response:
    return Response(200, content=chunks, headers={"Content-Type": "application/json"})


async def authorize(
    client: AsyncClient, client_id: str, redirect_uri: str = REDIRECT, challenge: str = "c" * 43
) -> Response:
    return await client.get(
        "/authorize",
        params={
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        },
        follow_redirects=False,
    )


def assert_refused(res: Response, reason: str, error: str = "invalid_client") -> None:
    assert res.status_code == 400, res.text
    assert "location" not in res.headers
    assert res.json()["error"] == error
    assert reason in res.json()["error_description"]


async def consent_details(client: AsyncClient, res: Response) -> dict[str, object]:
    assert res.status_code == 302, res.text
    request_id = res.headers["location"].rsplit("=", 1)[1]
    details = await client.get(f"/internal/authorization-request/{request_id}", headers=SECRET)
    return details.json()


async def test_client_with_the_longest_allowed_url_signs_in_refreshes_and_calls_mcp(
    client: AsyncClient, web: respx.MockRouter
) -> None:
    client_id = new_client_id().ljust(512, "a")
    route = serve(web, client_id)
    verifier, challenge = pkce()
    res = await authorize(client, client_id, challenge=challenge)
    assert res.status_code == 302, res.text

    issued = await client.post(
        "/internal/issue-code",
        headers=SECRET,
        json={
            "request_id": res.headers["location"].rsplit("=", 1)[1],
            "odoo_user_id": 1,
            "odoo_api_key_id": 1,
            "odoo_api_key_value": "fake-upstream-key",
            "approved_scope": "omnidim:all",
        },
    )
    tokens = await client.post(
        "/token",
        data={
            "grant_type": "authorization_code",
            "client_id": client_id,
            "code": issued.json()["code"],
            "redirect_uri": REDIRECT,
            "code_verifier": verifier,
        },
    )
    assert tokens.status_code == 200, tokens.text

    grant = await refresh(client, {"client_id": client_id, **tokens.json()})
    assert await mcp_status(client, grant) == 200
    assert route.call_count == 1


async def test_fetch_dials_the_checked_address_and_verifies_the_client_host(
    client: AsyncClient, web: respx.MockRouter
) -> None:
    client_id = new_client_id()
    route = serve(web, client_id)
    assert (await authorize(client, client_id)).status_code == 302
    sent = route.calls.last.request
    assert sent.url.host == PUBLIC
    assert sent.headers["host"] == "app.example.com"
    assert sent.extensions["sni_hostname"] == "app.example.com"


@pytest.mark.parametrize(
    ("client_id", "reason"),
    [
        ("http://app.example.com/client.json", "https"),
        ("ftp://app.example.com/client.json", "https"),
        ("HTTPS://app.example.com/client.json", "https"),
        ("https://app.example.com", "path"),
        ("https://app.example.com/", "path"),
        ("https://user@app.example.com/client.json", "user"),
        ("https://app.example.com:8443/client.json", "port"),
        ("https://app.example.com/client.json#", "fragment"),
        ("https://app.example.com/client.json#a", "fragment"),
        ("https://app.example.com:443/client.json", "normal form"),
        ("https://APP.example.com/client.json", "normal form"),
        ("https://app.example.com/a/../client.json", "normal form"),
        ("https://app.example.com:port/client.json", "not a valid URL"),
        ("https://claude.ai%2eexample.com/client.json", "letters, digits"),
        ("https://claude.ai\\.example.com/client.json", "letters, digits"),
        ("https://app_1.example.com/client.json", "letters, digits"),
        ("https://[::1]/client.json", "letters, digits"),
        ("https://app.example.com/\0", "not a valid URL"),
        ("https://app.example.com/" + "a" * 500, "at most 512"),
    ],
)
async def test_unusable_client_id_urls_are_refused_without_a_fetch(
    client: AsyncClient, web: respx.MockRouter, client_id: str, reason: str
) -> None:
    assert_refused(await authorize(client, client_id), reason)
    assert not web.calls


@pytest.mark.parametrize(
    "addresses",
    [
        ["127.0.0.1"],
        ["10.0.0.5"],
        ["172.16.0.5"],
        ["192.168.1.5"],
        ["169.254.169.254"],
        ["100.64.0.1"],
        ["0.1.2.3"],
        ["224.0.0.1"],
        [PUBLIC, "10.0.0.5"],
        [],
    ],
)
async def test_hosts_resolving_to_a_non_public_address_are_refused(
    client: AsyncClient,
    web: respx.MockRouter,
    resolves_to: Callable[..., None],
    addresses: list[str],
) -> None:
    resolves_to(*addresses)
    assert_refused(await authorize(client, new_client_id()), "public address")
    assert not web.calls


@pytest.mark.parametrize("host", ["127.0.0.1", "169.254.169.254", "2130706433"])
async def test_address_literals_go_through_the_same_check(
    client: AsyncClient, web: respx.MockRouter, monkeypatch: pytest.MonkeyPatch, host: str
) -> None:
    monkeypatch.undo()
    assert_refused(await authorize(client, f"https://{host}/client.json"), "public address")
    assert not web.calls


async def test_unknown_host_is_refused(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def resolve(host: str) -> list[str]:
        raise socket.gaierror

    monkeypatch.setattr(client_metadata, "_resolve", resolve)
    assert_refused(await authorize(client, new_client_id()), "public address")


async def test_slow_client_hosts_do_not_delay_other_lookups(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, slow_dns: threading.Event
) -> None:
    monkeypatch.setattr(client_metadata, "FETCH_SECONDS", 0.2)
    loop = asyncio.get_running_loop()
    loop.set_default_executor(ThreadPoolExecutor(2))
    answers = await asyncio.gather(*(authorize(client, new_client_id(SLOW_HOST)) for _ in range(4)))
    assert {res.status_code for res in answers} == {400}
    try:
        await asyncio.wait_for(loop.getaddrinfo("127.0.0.1", 443), 2)
    finally:
        slow_dns.set()


async def test_too_many_waiting_lookups_are_refused_at_once(
    client: AsyncClient, slow_dns: threading.Event
) -> None:
    waiting = [
        asyncio.create_task(real_resolve(SLOW_HOST)) for _ in range(client_metadata.MAX_LOOKUPS)
    ]
    await asyncio.sleep(0)
    res = await authorize(client, new_client_id(SLOW_HOST))
    assert res.status_code == 503
    assert res.headers["retry-after"] == "60"
    assert res.json()["error"] == "temporarily_unavailable"

    slow_dns.set()
    await asyncio.gather(*waiting, return_exceptions=True)
    assert_refused(await authorize(client, new_client_id(SLOW_HOST)), "public address")


async def test_redirects_are_not_followed(client: AsyncClient, web: respx.MockRouter) -> None:
    client_id = new_client_id()
    target = web.get("https://169.254.169.254/latest/meta-data")
    serve(web, client_id).mock(
        return_value=Response(302, headers={"Location": "https://169.254.169.254/latest/meta-data"})
    )
    assert_refused(await authorize(client, client_id), "HTTP 302")
    assert not target.called


async def test_slow_document_is_refused(
    client: AsyncClient, web: respx.MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def drip() -> AsyncIterator[bytes]:
        while True:
            yield b" "
            await asyncio.sleep(0.01)

    monkeypatch.setattr(client_metadata, "FETCH_SECONDS", 0.1)
    client_id = new_client_id()
    serve(web, client_id).mock(return_value=json_response(drip()))
    assert_refused(await authorize(client, client_id), "could not be fetched")


async def test_document_of_5120_bytes_is_accepted_and_one_more_byte_is_not(
    client: AsyncClient, web: respx.MockRouter
) -> None:
    client_id = new_client_id()
    largest = json.dumps(document(client_id)).encode().ljust(5120)
    serve(web, client_id, largest + b" ")
    assert_refused(await authorize(client, client_id), "larger than 5120 bytes")
    serve(web, client_id, largest)
    assert (await authorize(client, client_id)).status_code == 302


@pytest.mark.parametrize(
    "content_type",
    [
        "application/json; charset=utf-8",
        "Application/JSON",
        "application/vnd.example+json",
    ],
)
async def test_json_content_types_are_accepted(
    client: AsyncClient, web: respx.MockRouter, content_type: str
) -> None:
    client_id = new_client_id()
    serve(web, client_id, content_type=content_type)
    assert (await authorize(client, client_id)).status_code == 302


@pytest.mark.parametrize(
    "content_type", [None, "text/html", "text/plain; note=application/json", "application/jsonp"]
)
async def test_other_content_types_are_refused(
    client: AsyncClient, web: respx.MockRouter, content_type: str | None
) -> None:
    client_id = new_client_id()
    serve(web, client_id, content_type=content_type)
    assert_refused(await authorize(client, client_id), "must be served as JSON")


async def test_proxy_settings_of_the_server_are_not_used(
    web: respx.MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    proxied = 0

    async def proxy(_: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        nonlocal proxied
        proxied += 1
        writer.close()

    async def this_machine(host: str) -> str:
        return "127.0.0.1"

    monkeypatch.setattr(client_metadata, "_public_address", this_machine)
    web.stop()
    async with await asyncio.start_server(proxy, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        monkeypatch.setenv("HTTPS_PROXY", f"http://127.0.0.1:{port}")
        monkeypatch.setenv("NO_PROXY", "")
        with pytest.raises(httpx.HTTPError):
            await client_metadata._fetch(httpx.URL(new_client_id()))
    assert proxied == 0


async def test_oversized_document_stops_the_download(
    client: AsyncClient, web: respx.MockRouter
) -> None:
    sent = 0

    async def twenty_kilobytes() -> AsyncIterator[bytes]:
        nonlocal sent
        for _ in range(20):
            sent += 1024
            yield b" " * 1024

    client_id = new_client_id()
    serve(web, client_id).mock(return_value=json_response(twenty_kilobytes()))
    assert_refused(await authorize(client, client_id), "larger than 5120 bytes")
    assert sent == 6 * 1024


async def test_unreachable_document_is_refused(client: AsyncClient, web: respx.MockRouter) -> None:
    client_id = new_client_id()
    serve(web, client_id).mock(side_effect=httpx.ConnectError)
    assert_refused(await authorize(client, client_id), "could not be fetched")


@pytest.mark.parametrize("status", [204, 404, 500])
async def test_only_http_200_is_accepted(
    client: AsyncClient, web: respx.MockRouter, status: int
) -> None:
    client_id = new_client_id()
    serve(web, client_id).mock(return_value=Response(status, json=document(client_id)))
    assert_refused(await authorize(client, client_id), f"HTTP {status}")


@pytest.mark.parametrize("body", [b"<html>", b"[]", b"", b"\xff\xfe"])
async def test_document_that_is_not_a_json_object_is_refused(
    client: AsyncClient, web: respx.MockRouter, body: bytes
) -> None:
    client_id = new_client_id()
    serve(web, client_id, body)
    assert_refused(await authorize(client, client_id), "not valid")


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"client_id": "https://app.example.com/other.json"}, "does not match its URL"),
        ({"client_name": None}, "client_name"),
        ({"client_name": " "}, "client_name"),
        ({"client_name": "a" * 101}, "client_name"),
        ({"client_name": "Example\u202eApp"}, "client_name"),
        ({"redirect_uris": []}, "redirect_uris"),
        ({"redirect_uris": ["http://app.example.com/cb"]}, "redirect_uris"),
        ({"client_secret": "s"}, "client_secret"),
        ({"token_endpoint_auth_method": "client_secret_basic"}, "token_endpoint_auth_method"),
        ({"token_endpoint_auth_method": "private_key_jwt"}, "token_endpoint_auth_method"),
    ],
)
async def test_broken_documents_name_the_field(
    client: AsyncClient, web: respx.MockRouter, overrides: dict[str, object], reason: str
) -> None:
    client_id = new_client_id()
    serve(web, client_id, **overrides)
    assert_refused(await authorize(client, client_id), reason)


async def test_document_offering_none_beside_a_key_based_method_is_accepted(
    client: AsyncClient, web: respx.MockRouter
) -> None:
    client_id = new_client_id()
    metadata: dict[str, object] = {
        "token_endpoint_auth_method": "private_key_jwt",
        "token_endpoint_auth_methods_supported": ["none", "private_key_jwt"],
        "grant_types": ["authorization_code", "urn:ietf:params:oauth:grant-type:jwt-bearer"],
    }
    serve(web, client_id, **metadata)
    assert (await authorize(client, client_id)).status_code == 302


@pytest.mark.parametrize(
    "redirect_uri",
    [
        REDIRECT + "/",
        REDIRECT + "?a=b",
        REDIRECT.replace("https://claude.ai", "https://claude.ai:8443"),
        "https://evil.example.com/cb",
    ],
)
async def test_redirect_uri_must_match_the_document_exactly(
    client: AsyncClient, web: respx.MockRouter, redirect_uri: str
) -> None:
    client_id = new_client_id()
    serve(web, client_id)
    res = await authorize(client, client_id, redirect_uri)
    assert_refused(res, "redirect_uri does not match", "invalid_request")


@pytest.mark.parametrize(
    ("redirect_uri", "allowed"),
    [
        (LOOPBACK_CALLBACK, True),
        ("http://localhost:51234/callback", True),
        ("http://127.0.0.1:51234/callback", False),
        ("http://localhost:51234/other", False),
        ("http://localhost:51234@evil.example.com/callback", False),
        ("https://localhost:51234/callback", False),
    ],
)
async def test_loopback_redirect_may_use_any_port_and_nothing_else(
    client: AsyncClient, web: respx.MockRouter, redirect_uri: str, allowed: bool
) -> None:
    client_id = new_client_id()
    serve(web, client_id, redirect_uris=[LOOPBACK_CALLBACK])
    res = await authorize(client, client_id, redirect_uri)
    assert res.status_code == (302 if allowed else 400), res.text


async def test_document_is_read_again_only_after_its_cache_time(
    client: AsyncClient,
    web: respx.MockRouter,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    client_id = new_client_id()
    route = serve(web, client_id)
    await authorize(client, client_id)
    await authorize(client, client_id)
    assert route.call_count == 1

    async with session_factory() as session:
        row = await session.get_one(OAuthClient, client_id)
        expires_at = datetime.fromisoformat(row.metadata_json["metadata_expires_at"])
        assert timedelta(0) < expires_at - datetime.now(UTC) <= timedelta(seconds=300)
        row.metadata_json = {"metadata_expires_at": datetime.now(UTC).isoformat()}
        await session.commit()
    serve(web, client_id, redirect_uris=["https://app.example.com/new"])
    assert_refused(await authorize(client, client_id), "redirect_uri", "invalid_request")
    assert (await authorize(client, client_id, "https://app.example.com/new")).status_code == 302


@pytest.mark.parametrize(
    ("cache_control", "seconds"),
    [
        ("public, max-age=300", 300),
        ("max-age=31536000", 3600),
        ("max-age=" + "9" * 5000, 3600),
        ("no-cache, max-age=300", 0),
        ("no-store", 0),
        ("private, max-age=300", 0),
        ("max-age=-1", 0),
        ("max-age=1, max-age=300", 0),
        ("", 0),
    ],
)
def test_cache_time_follows_the_header_up_to_one_hour(cache_control: str, seconds: int) -> None:
    assert client_metadata._cache_seconds(cache_control) == seconds


async def test_document_without_cache_time_is_read_every_time(
    client: AsyncClient, web: respx.MockRouter
) -> None:
    client_id = new_client_id()
    route = serve(web, client_id, cache_control=None)
    await authorize(client, client_id)
    await authorize(client, client_id)
    assert route.call_count == 2


async def test_failure_is_not_cached_and_old_details_are_not_reused(
    client: AsyncClient, web: respx.MockRouter
) -> None:
    client_id = new_client_id()
    serve(web, client_id, cache_control="no-store")
    assert (await authorize(client, client_id)).status_code == 302
    serve(web, client_id).mock(return_value=Response(500))
    assert_refused(await authorize(client, client_id), "HTTP 500")
    serve(web, client_id)
    assert (await authorize(client, client_id)).status_code == 302


async def test_consent_details_give_the_verified_host_apart_from_the_name(
    client: AsyncClient, web: respx.MockRouter
) -> None:
    client_id = new_client_id("xn--bcher-kva.example.com")
    serve(web, client_id)
    details = await consent_details(client, await authorize(client, client_id))
    assert details["client_id"] == client_id
    assert details["client_name"] == "Example App"
    assert details["verified_host"] == "xn--bcher-kva.example.com"


async def test_registered_client_has_no_verified_host_whatever_its_name(
    client: AsyncClient,
) -> None:
    name = "Example App (app.example.com)"
    registered = await client.post(
        "/register", json={"redirect_uris": [REDIRECT], "client_name": name}
    )
    details = await consent_details(client, await authorize(client, registered.json()["client_id"]))
    assert details["client_name"] == name
    assert details["verified_host"] is None


async def test_registered_client_still_signs_in_with_exact_redirects(
    client: AsyncClient, web: respx.MockRouter
) -> None:
    registered = await client.post(
        "/register",
        json={"redirect_uris": ["http://localhost:4000/callback"], "client_name": "Registered"},
    )
    client_id = registered.json()["client_id"]
    res = await authorize(client, client_id, "http://localhost:4000/callback")
    assert (await consent_details(client, res))["client_name"] == "Registered"
    other_port = await authorize(client, client_id, "http://localhost:5000/callback")
    assert_refused(other_port, "redirect_uri does not match", "invalid_request")
    assert not web.calls


async def test_metadata_advertises_client_id_documents_and_registration(
    client: AsyncClient,
) -> None:
    body = (await client.get("/.well-known/oauth-authorization-server")).json()
    assert body["client_id_metadata_document_supported"] is True
    assert "none" in body["token_endpoint_auth_methods_supported"]
    assert body["registration_endpoint"].endswith("/register")
