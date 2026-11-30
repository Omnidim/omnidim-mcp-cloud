from app.security import hash_secret

OMNIDIM_SHA256 = "6408bb4c89c24762c0366095d527d83173cea509ac9afecbc44ade50d019a8a5"


def test_stored_hashes_stay_sha256_hex_so_existing_tokens_keep_working() -> None:
    assert hash_secret("omnidim") == OMNIDIM_SHA256
