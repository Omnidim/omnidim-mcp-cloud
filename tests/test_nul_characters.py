import pytest
from httpx import AsyncClient, Response

from tests.oauth_flow import REDIRECT, SECRET, approve, new_user_id

NUL = "abc\0"


def assert_invalid_request(res: Response) -> None:
    assert res.status_code == 400, res.text
    assert res.json()["error"] == "invalid_request"


@pytest.mark.parametrize("field", ["client_id", "state", "resource"])
async def test_authorize_refuses_a_nul_character(client: AsyncClient, field: str) -> None:
    grant = await approve(
        client, app_name="App", odoo_user_id=new_user_id(), api_key_id=1, browser_id=None
    )
    params = {
        "client_id": grant["client_id"],
        "redirect_uri": REDIRECT,
        "response_type": "code",
        "code_challenge": "c" * 43,
        "code_challenge_method": "S256",
        field: NUL,
    }
    assert_invalid_request(await client.get("/authorize", params=params))


@pytest.mark.parametrize(
    ("path", "form"),
    [
        (
            "/token",
            {
                "grant_type": "authorization_code",
                "code": "c",
                "redirect_uri": REDIRECT,
                "code_verifier": "v" * 43,
            },
        ),
        ("/token", {"grant_type": "refresh_token", "refresh_token": "t"}),
        ("/revoke", {"token": "t"}),
    ],
)
async def test_token_routes_refuse_a_nul_character_in_client_id(
    client: AsyncClient, path: str, form: dict[str, str]
) -> None:
    assert_invalid_request(await client.post(path, data={**form, "client_id": NUL}))


async def test_register_refuses_a_nul_character(client: AsyncClient) -> None:
    body = {"redirect_uris": [REDIRECT], "client_name": NUL}
    assert_invalid_request(await client.post("/register", json=body))


async def test_issue_code_refuses_a_nul_character(client: AsyncClient) -> None:
    body = {
        "request_id": NUL,
        "odoo_user_id": 1,
        "odoo_api_key_id": 1,
        "approved_scope": "omnidim:all",
    }
    res = await client.post("/internal/issue-code", headers=SECRET, json=body)
    assert res.status_code == 404
