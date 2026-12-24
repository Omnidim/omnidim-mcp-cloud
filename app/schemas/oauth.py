from enum import StrEnum
from typing import Annotated, Final, Literal
from urllib.parse import urlparse

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

GrantType = Literal["authorization_code", "refresh_token"]
ResponseType = Literal["code"]
BEARER: Final = "Bearer"


class AuthMethod(StrEnum):
    BASIC = "client_secret_basic"
    POST = "client_secret_post"
    NONE = "none"


def is_allowed_redirect(uri: str) -> bool:
    parsed = urlparse(uri)
    if parsed.fragment:
        return False
    if parsed.username or parsed.password:
        return False
    if not parsed.hostname:
        return False
    if parsed.scheme == "https":
        return True
    if parsed.scheme == "http":
        return parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    return False


class ClientMetadataDocument(BaseModel):
    model_config = ConfigDict(extra="ignore")

    client_id: str
    client_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    redirect_uris: list[str]
    token_endpoint_auth_method: str = AuthMethod.NONE
    token_endpoint_auth_methods_supported: list[str] = []
    client_secret: None = None
    client_secret_expires_at: None = None

    @field_validator("client_name")
    @classmethod
    def _reject_invisible_characters(cls, value: str) -> str:
        if not value.isprintable():
            raise ValueError("must not contain control or invisible characters")
        return value

    @field_validator("redirect_uris")
    @classmethod
    def _keep_allowed_redirects(cls, value: list[str]) -> list[str]:
        allowed = [uri for uri in value if is_allowed_redirect(uri)]
        if not allowed:
            raise ValueError("must list at least one https or loopback http address")
        return allowed

    @model_validator(mode="after")
    def _require_public_client(self) -> "ClientMetadataDocument":
        offered = {self.token_endpoint_auth_method, *self.token_endpoint_auth_methods_supported}
        if AuthMethod.NONE not in offered:
            raise ValueError("token_endpoint_auth_method must be 'none'")
        return self


class ClientRegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    redirect_uris: Annotated[list[str], Field(min_length=1)]
    client_name: str | None = None
    grant_types: list[GrantType] = ["authorization_code", "refresh_token"]
    response_types: Annotated[list[ResponseType], Field(min_length=1)] = ["code"]
    token_endpoint_auth_method: AuthMethod = AuthMethod.NONE
    scope: str | None = None
    software_id: str | None = None
    software_version: str | None = None
    software_statement: str | None = None

    @field_validator("redirect_uris")
    @classmethod
    def _validate_redirect_uris(cls, value: list[str]) -> list[str]:
        for uri in value:
            if not is_allowed_redirect(uri):
                raise ValueError(f"redirect_uri must use https or be loopback http: {uri}")
        return value

    @field_validator("software_statement")
    @classmethod
    def _reject_software_statement(cls, value: str | None) -> str | None:
        if value is not None:
            raise ValueError("software_statement is not currently accepted by this server")
        return value

    @model_validator(mode="after")
    def _check_grant_response_consistency(self) -> "ClientRegistrationRequest":
        gt = set(self.grant_types)
        rt = set(self.response_types)
        if "authorization_code" in gt and "code" not in rt:
            raise ValueError(
                "response_types must include 'code' when grant_types includes 'authorization_code'"
            )
        if "code" in rt and "authorization_code" not in gt:
            raise ValueError(
                "grant_types must include 'authorization_code' when response_types includes 'code'"
            )
        if "refresh_token" in gt and "authorization_code" not in gt:
            raise ValueError("refresh_token grant requires authorization_code grant")
        return self


class IssueCodeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str
    odoo_user_id: int
    odoo_api_key_id: int
    odoo_api_key_value: str | None = None
    approved_scope: str
    browser_id: str | None = Field(default=None, min_length=32, max_length=128)


class IssueTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    odoo_user_id: int = Field(gt=0)
    odoo_api_key_id: int = Field(gt=0)
    odoo_api_key_value: str = Field(min_length=1)
    scope: str = "omnidim:all"


class IssueTokenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    access_token: str
    token_type: Literal["Bearer"] = BEARER
    expires_in: int
    scope: str
    grant_id: str


class IssueCodeResponse(BaseModel):
    code: str
    redirect_to: str


class DisconnectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    odoo_user_id: int
    apps: list[Annotated[str, Field(min_length=1, max_length=255)]] = Field(
        min_length=1, max_length=20
    )


class DenyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str


class DenyResponse(BaseModel):
    redirect_to: str


class ClientRegistrationResponse(BaseModel):
    client_id: str
    client_id_issued_at: int
    redirect_uris: list[str]
    grant_types: list[str]
    response_types: list[str]
    token_endpoint_auth_method: str
    client_name: str
    scope: str | None = None
    software_id: str | None = None
    software_version: str | None = None
    client_secret: str | None = None
    # RFC 7591 §3.2.1: when client_secret is issued, this field is REQUIRED
    # and a value of `0` means the secret does not expire. Absent when no
    # secret is issued (public clients).
    client_secret_expires_at: int | None = None
