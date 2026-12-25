from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import PlainTextResponse

from app.config import Settings, get_settings
from app.schemas.oauth import AuthMethod
from app.scopes import offered_scopes

router = APIRouter(tags=["discovery"])

_CACHE_HEADERS = {"Cache-Control": "public, max-age=3600"}


@router.get("/.well-known/oauth-authorization-server")
async def authorization_server_metadata(
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    base = settings.issuer
    auth_methods = [method.value for method in AuthMethod]
    for k, v in _CACHE_HEADERS.items():
        response.headers[k] = v
    return {
        "issuer": base,
        "authorization_endpoint": f"{base}/authorize",
        "token_endpoint": f"{base}/token",
        "registration_endpoint": f"{base}/register",
        "revocation_endpoint": f"{base}/revoke",
        "introspection_endpoint": f"{base}/introspect",
        "response_types_supported": ["code"],
        "response_modes_supported": ["query"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "token_endpoint_auth_methods_supported": auth_methods,
        "revocation_endpoint_auth_methods_supported": auth_methods,
        "introspection_endpoint_auth_methods_supported": auth_methods,
        "code_challenge_methods_supported": ["S256"],
        "scopes_supported": offered_scopes(settings.publish_read_scope),
        "protected_resources": [base],
        "authorization_response_iss_parameter_supported": True,
        "service_documentation": "https://docs.omnidim.io/docs/get-started/authentication",
    }


@router.get("/.well-known/oauth-protected-resource")
async def protected_resource_metadata(
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    base = settings.issuer
    for k, v in _CACHE_HEADERS.items():
        response.headers[k] = v
    return {
        "resource": base,
        "resource_name": "OmniDimension MCP",
        "authorization_servers": [base],
        "scopes_supported": offered_scopes(settings.publish_read_scope),
        "bearer_methods_supported": ["header"],
        "resource_documentation": "https://docs.omnidim.io/docs/get-started/authentication",
    }


@router.get("/.well-known/openai-apps-challenge", response_class=PlainTextResponse)
async def openai_apps_challenge(
    settings: Annotated[Settings, Depends(get_settings)],
) -> PlainTextResponse:
    if not settings.openai_apps_challenge:
        raise HTTPException(status_code=404)
    return PlainTextResponse(settings.openai_apps_challenge, headers={"Cache-Control": "no-store"})


@router.get("/.well-known/mcp/server-card.json")
async def server_card(
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    from app import __version__
    from app.routes.icons import server_icons
    from app.routes.mcp import INSTRUCTIONS, PROTOCOL_VERSION, _tools_for_listing

    base = settings.issuer
    for k, v in _CACHE_HEADERS.items():
        response.headers[k] = v
    return {
        "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
        "name": "io.github.Omnidim/omnidim-mcp-server",
        "title": "OmniDimension",
        "description": (
            "Official MCP server for OmniDimension. Build and deploy voice AI agents, "
            "make calls, and run call campaigns, workflows and WhatsApp."
        ),
        "version": __version__,
        "websiteUrl": "https://omnidim.io",
        "icons": server_icons(),
        "repository": {"url": "https://github.com/Omnidim/omnidim-mcp-server", "source": "github"},
        "remotes": [
            {"type": "streamable-http", "url": f"{base}/mcp"},
            {"type": "streamable-http", "url": f"{base}/mcp/readonly"},
        ],
        "packages": [
            {
                "registryType": "npm",
                "identifier": "@omnidim-ai/mcp-server",
                "transport": {"type": "stdio"},
            },
        ],
        "protocolVersion": PROTOCOL_VERSION,
        "authentication": {
            "type": "oauth2",
            "authorizationServer": f"{base}/.well-known/oauth-authorization-server",
        },
        "documentation": "https://docs.omnidim.io/docs/mcp",
        "instructions": INSTRUCTIONS,
        "tools": [
            {
                "name": t["name"],
                "title": t["annotations"].get("title") or t["name"],
                "description": t["description"],
                "annotations": t["annotations"],
            }
            for t in _tools_for_listing(read_only=False)
        ],
    }
