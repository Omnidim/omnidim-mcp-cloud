import pytest

from app.services.dispatcher import _redact

HEX = "63d70bce6ec892e9028b42252a0731f1"


@pytest.mark.parametrize(
    "name",
    [
        "secret",
        "token",
        "key",
        "api_key",
        "apikey",
        "sig",
        "signature",
        "auth",
        "password",
        "access_token",
    ],
)
def test_secret_query_values_are_masked(name: str) -> None:
    url = f"https://crm.example.com/hook?tenant=acme&{name}={HEX}&x=1"
    assert _redact(url) == f"https://crm.example.com/hook?tenant=acme&{name}=[redacted]&x=1"


def test_bearer_values_are_masked() -> None:
    assert _redact(f"Authorization: Bearer {HEX}") == "Authorization: Bearer [redacted]"
    assert _redact(f"bearer {HEX}") == "bearer [redacted]"


@pytest.mark.parametrize(
    "key",
    [
        "authorization",
        "Authorization",
        "token",
        "signature",
        "webhook_secret",
        "lead_square_access_key",
        "private_key",
    ],
)
def test_secret_keys_are_masked(key: str) -> None:
    assert _redact({key: HEX}) == {key: "[redacted]"}


def test_evidence_is_kept() -> None:
    kept = {
        "id": 11989127,
        "call_sid": "CA" + HEX,
        "to_number": "+15551234567",
        "total_tokens": 4044,
        "monkey": "keyboard",
        "webhook_url": "https://crm.example.com/hook?tenant=acme",
        "text": "the token was rejected",
    }
    assert _redact(kept) == kept


@pytest.mark.parametrize("field", ["number_provider", "call_service"])
def test_a_row_with_a_carrier_label_uses_that_name(field: str) -> None:
    reply = {"rows": [{"id": 1, field: "provider_a", "carrier_label": "Carrier 1"}]}
    assert _redact(reply) == {"rows": [{"id": 1, field: "Carrier 1", "carrier_label": "Carrier 1"}]}


@pytest.mark.parametrize("label", [None, ""])
def test_a_row_with_no_carrier_label_keeps_its_provider(label: str | None) -> None:
    row = {"number_provider": "twilio", "call_service": "twilio", "carrier_label": label}
    assert _redact(row) == row
