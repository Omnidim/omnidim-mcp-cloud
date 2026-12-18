from __future__ import annotations

from typing import Any

import structlog

from app.config import get_settings
from app.connect_tools import CONNECT_INTEGRATION_TYPES, CONNECT_PATHS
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


def connect_integration(arguments: dict[str, Any], token: ResolvedToken) -> ToolResult:
    integration_type = arguments.get("integration_type")
    label = (
        CONNECT_INTEGRATION_TYPES.get(integration_type)
        if isinstance(integration_type, str)
        else None
    )
    log.info(
        "tool_result",
        tool="connectIntegration",
        integration_type=integration_type if label is not None else None,
        outcome="ok" if label is not None else "bad_arguments",
        status=None,
        duration_ms=0,
        client_id=token.client_id,
        client_name=token.client_name,
        odoo_user_id=token.odoo_user_id,
    )
    if label is None:
        raise DispatchError(
            -32602,
            "connectIntegration needs an integration_type from: "
            + ", ".join(CONNECT_INTEGRATION_TYPES),
        )
    url = f"{get_settings().dashboard_base_url.rstrip('/')}/integration?connect={integration_type}"
    return ToolResult(
        text=(
            f"Send the user this link to connect {label}: {url}\n"
            f"It opens the {label} connect dialog. They sign in there, on their OmniDimension "
            f"account. Do not ask for a password or token in the chat. When the user says it is "
            f"done, call `listIntegrations` with integration_type `{integration_type}` and order "
            f"`newest` to find the new integration, then attach it to the agent with "
            f"`agentIntegrationActions`."
        )
    )
