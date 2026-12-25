import json
from typing import Any

from app.routes.mcp import _tools_for_listing
from app.tool_hints import (
    ALWAYS_LOADED,
    CALLER_TEXT_NOTE,
    CONTACTS_AGREED_NOTE,
    KEYS_STAY_OUT_NOTE,
    NOTED_TOOLS,
)

TOOL_LIST_BUDGET_CHARS = 205_000


def _listed(read_only: bool = False) -> dict[str, dict[str, Any]]:
    return {t["name"]: t for t in _tools_for_listing(read_only=read_only)}


def test_core_tools_ask_claude_to_load_them_up_front() -> None:
    listed = _listed()
    loaded = {name for name, t in listed.items() if t.get("_meta", {}).get("anthropic/alwaysLoad")}
    assert loaded == {"listAgents", "listPhoneNumbers", "readGuide", "searchDocs"}


def test_tools_that_return_caller_text_warn_that_it_is_untrusted() -> None:
    listed = _listed()
    warned = {name for name, t in listed.items() if CALLER_TEXT_NOTE in t["description"]}
    assert warned == {
        "getCallLog",
        "listCallLogs",
        "getCallEvents",
        "getWhatsappMessage",
        "listWhatsappMessages",
        "getWhatsappConversation",
        "listWhatsappConversations",
    }


def _told(note: str) -> set[str]:
    return {name for name, t in _listed().items() if note in t["description"]}


def test_only_the_bulk_list_tools_ask_if_the_contacts_agreed() -> None:
    assert _told(CONTACTS_AGREED_NOTE) == {
        "createBulkCall",
        "addBulkCallContacts",
        "addWhatsappCampaignContacts",
    }


def test_the_custom_api_tools_send_the_user_to_the_dashboard_for_keys() -> None:
    assert _told(KEYS_STAY_OUT_NOTE) == {"createCustomApiIntegration", "agentIntegrationActions"}


def test_every_hinted_tool_is_served_so_a_rename_fails_here() -> None:
    assert ALWAYS_LOADED.union(*NOTED_TOOLS.values()) <= set(_listed())


def test_the_read_only_endpoint_keeps_the_same_hints() -> None:
    listed = _listed(read_only=True)
    assert listed["listAgents"]["_meta"] == {"anthropic/alwaysLoad": True}
    assert listed["getCallLog"]["description"].endswith(CALLER_TEXT_NOTE)


def test_the_full_tool_list_stays_inside_its_budget() -> None:
    size = len(json.dumps(_tools_for_listing(read_only=False)))
    assert size <= TOOL_LIST_BUDGET_CHARS, (
        f"tools/list is {size} characters, over the {TOOL_LIST_BUDGET_CHARS} budget. "
        "Cut or merge tools, or raise the budget in a commit that says why."
    )
