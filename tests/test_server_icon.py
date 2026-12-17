import pytest
from httpx import AsyncClient

from app.config import get_settings
from tests.oauth_flow import mint_access_token

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
ICO_MAGIC = b"\x00\x00\x01\x00"


@pytest.mark.parametrize(
    ("path", "content_type", "magic"),
    [
        ("/favicon.ico", "image/x-icon", ICO_MAGIC),
        ("/apple-touch-icon.png", "image/png", PNG_MAGIC),
    ],
)
async def test_icon_is_served_without_sign_in(
    client: AsyncClient, path: str, content_type: str, magic: bytes
) -> None:
    res = await client.get(path)

    assert res.status_code == 200
    assert res.headers["content-type"] == content_type
    assert res.content.startswith(magic)


async def test_initialize_names_an_icon_the_server_itself_serves(client: AsyncClient) -> None:
    token = await mint_access_token(client)

    res = await client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
    )

    [icon] = res.json()["result"]["serverInfo"]["icons"]
    assert icon["src"].startswith(f"{get_settings().issuer}/")
    served = await client.get(icon["src"])
    assert served.status_code == 200
    assert served.headers["content-type"] == icon["mimeType"]
    width, height = (int.from_bytes(served.content[i : i + 4]) for i in (16, 20))
    assert icon["sizes"] == [f"{width}x{height}"]
