from __future__ import annotations

from typing import Any, Final

CONNECT_PATHS: Final[dict[str, tuple[str, str, str]]] = {
    "twilio": ("Twilio", "/phone-numbers?import=twilio", "listPhoneNumbers"),
    "exotel": ("Exotel", "/phone-numbers?import=exotel", "listPhoneNumbers"),
    "sip_trunk": ("SIP trunk", "/phone-numbers?import=sip_trunk", "listPhoneNumbers"),
    "whatsapp": ("WhatsApp", "/whatsapp/connect", "listWhatsappNumbers"),
}

CONNECT_PHONE_NUMBER_TOOL: Final[dict[str, Any]] = {
    "name": "connectPhoneNumber",
    "description": (
        "Get the link where the user connects a number they already own: Twilio, Exotel, a "
        "SIP trunk, or WhatsApp. The user signs in to that provider or enters its credentials "
        "on omnidim.io, so no password, token or API key ever goes through the chat. Never ask "
        "the user to paste one here. Give the user the link, wait until they say it is done, "
        "then find the new number with the list tool this tool names. To get a new number "
        "instead, use `searchPhoneNumbers` and `purchasePhoneNumber`.\n\n(Tags: Phone numbers)"
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "provider": {
                "type": "string",
                "enum": list(CONNECT_PATHS),
                "description": "Where the number lives now.",
            }
        },
        "required": ["provider"],
    },
    "annotations": {
        "title": "Connect your own number",
        "readOnlyHint": True,
        "destructiveHint": False,
        "openWorldHint": False,
    },
}


CONNECT_INTEGRATION_TYPES: Final[dict[str, str]] = {
    "calendly": "Calendly",
    "google_sheets": "Google Sheets (after each call)",
    "google_sheets_during_call": "Google Sheets (during the call)",
    "google_calendar": "Google Calendar",
    "hubspot": "HubSpot",
    "salesforce": "Salesforce",
    "zoho_bigin": "Zoho Bigin",
    "slack": "Slack",
}

CONNECT_INTEGRATION_TOOL: Final[dict[str, Any]] = {
    "name": "connectIntegration",
    "description": (
        "Get the link where the user connects an app that needs their own sign-in: Calendly, "
        "Google Sheets, Google Calendar, HubSpot, Salesforce, Zoho Bigin or Slack. The link "
        "opens that app's connect dialog on omnidim.io, where the user signs in, so no "
        "password or token goes through the chat. Give the user the link, wait until they say "
        "it is done, then find the new integration with `listIntegrations` "
        "(`integration_type` set, `order: newest`) and attach it with "
        "`agentIntegrationActions`.\n\n(Tags: Integrations)"
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "integration_type": {
                "type": "string",
                "enum": list(CONNECT_INTEGRATION_TYPES),
                "description": "The app to connect.",
            }
        },
        "required": ["integration_type"],
    },
    "annotations": {
        "title": "Connect an app that needs sign-in",
        "readOnlyHint": True,
        "destructiveHint": False,
        "openWorldHint": False,
    },
}
