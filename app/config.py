from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Literal["development", "staging", "production"] = "development"
    log_level: Literal["debug", "info", "warning", "error"] = "info"

    database_url: str
    database_pool_size: int = 5
    database_max_overflow: int = 5

    public_base_url: str = Field(description="Public origin clients use to reach this service.")
    dashboard_base_url: str = Field(description="Origin where the consent screen is hosted.")
    odoo_internal_base_url: str
    odoo_internal_shared_secret: str
    backend_base_url: str = "https://omnidim.io/api/v1"

    token_signing_key: str = Field(min_length=32)
    access_token_ttl_seconds: int = 3600
    operator_client_id: str = "omniop-operator"

    openai_apps_challenge: str = ""
    publish_read_scope: bool = False
    public_tool_list: bool = False

    @field_validator("publish_read_scope", "public_tool_list", mode="before")
    @classmethod
    def _blank_is_off(cls, value: object) -> object:
        return value.strip() or False if isinstance(value, str) else value

    @field_validator("public_base_url")
    @classmethod
    def _issuer_shape(cls, value: str) -> str:
        # RFC 8414 section 2: the issuer has no query or fragment component.
        parts = urlsplit(value)
        if parts.query or parts.fragment or not parts.netloc:
            raise ValueError("public_base_url must be an origin or path with no query or fragment")
        return value

    @property
    def issuer(self) -> str:
        return self.public_base_url.rstrip("/")


@lru_cache
def get_settings() -> Settings:
    return Settings.model_validate({})
