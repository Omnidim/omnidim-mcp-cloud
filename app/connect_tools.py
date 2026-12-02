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
