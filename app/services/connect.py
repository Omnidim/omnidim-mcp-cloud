from __future__ import annotations

from typing import Any

import structlog

from app.config import get_settings
from app.connect_tools import CONNECT_PATHS
from app.services.bearer import ResolvedToken
from app.services.dispatcher import DispatchError, ToolResult

log = structlog.get_logger()


def connect_phone_number(arguments: dict[str, Any], token: ResolvedToken) -> ToolResult:
    provider = arguments.get("provider")
    found = CONNECT_PATHS.get(provider) if isinstance(provider, str) else None
    log.info(
        "tool_result",
        tool="connectPhoneNumber",
        provider=provider if found is not None else None,
        outcome="ok" if found is not None else "bad_arguments",
        status=None,
        duration_ms=0,
        client_id=token.client_id,
        client_name=token.client_name,
        odoo_user_id=token.odoo_user_id,
    )
    if found is None:
        raise DispatchError(
            -32602, f"connectPhoneNumber needs a provider from: {', '.join(CONNECT_PATHS)}"
        )
    label, path, list_tool = found
    url = f"{get_settings().dashboard_base_url.rstrip('/')}{path}"
    return ToolResult(
        text=(
            f"Send the user this link to connect their {label} number: {url}\n"
            f"They finish there, signed in to their OmniDimension account. Do not ask for the "
            f"{label} credentials in the chat. When the user says it is done, call `{list_tool}` "
            f"to find the new number."
        )
    )
