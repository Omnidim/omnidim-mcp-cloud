from __future__ import annotations

import base64
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Final, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

from app.services.bearer import ResolvedToken
from app.services.dispatcher import DispatchError, fetch_payload, log_event_upstream_error

EVENTS_EXTENSION: Final = "io.modelcontextprotocol/events"
NEXT_POLL_MS: Final = 30_000
MAX_EVENTS: Final = 100
MAX_PAGES: Final = 5
REPLAY_HOURS: Final = 24
_PAGE_SIZE: Final = 120
_REMEMBERED_CALLS: Final = 100
_LISTED_DAYS: Final = 2
_CALL_CHANNELS: Final = frozenset({"Call", "Web Call", "Widget-Call"})
_FINAL_CAMPAIGN_STATUSES: Final = frozenset({"completed", "failed", "cancelled", "archived"})

INVALID_PARAMS: Final = -32602
UNKNOWN_EVENT: Final = -32023
UPSTREAM_FAILED: Final = -32000


def _now() -> datetime:
    return datetime.now(UTC)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class CallArguments(_Strict):
    agent_id: int | None = Field(
        default=None, ge=1, description="Only calls of this agent. Leave out for every agent."
    )


class CampaignArguments(_Strict):
    bulk_call_id: int = Field(ge=1, description="The call campaign to watch.")


class CallFinished(BaseModel):
    call_log_id: int = Field(description="Pass it to getCallLog for the transcript and summary.")
    request_id: int | None = Field(description="The requestId that dispatchCall returned.")
    agent_name: str
    status: str = Field(description="For example completed, no-answer, busy or failed.")
    direction: str
    channel: str
    duration_seconds: int


class CampaignFinished(BaseModel):
    bulk_call_id: int
    status: str = Field(description="completed, failed, cancelled or archived.")
    total_contacts: int
    completed: int
    failed: int
    busy: int
    no_answer: int


class PollParams(BaseModel):
    model_config = ConfigDict(strict=True)

    name: str
    arguments: dict[str, Any] | None = None
    cursor: str | None = None
    max_age_ms: int | None = Field(default=None, alias="maxAgeMs", ge=0)
    max_events: int | None = Field(default=None, alias="maxEvents", ge=1)


class _CallCursor(_Strict):
    kind: Literal["call"] = "call"
    agent_id: int | None
    after: int
    seen: list[int] = Field(max_length=_REMEMBERED_CALLS)
    at: int


class _CampaignCursor(_Strict):
    kind: Literal["campaign"] = "campaign"
    bulk_call_id: int
    open_since: int | None


def _call_time(value: object) -> object:
    if isinstance(value, str) and value:
        return datetime.strptime(value, "%m/%d/%Y %H:%M:%S").replace(tzinfo=UTC)
    return None


def _blank_if_unset(value: object) -> object:
    return value or ""


_Text = Annotated[str, BeforeValidator(_blank_if_unset)]


class _RequestRef(BaseModel):
    id: int = 0


class _CallRow(BaseModel):
    id: int
    bot_name: _Text = ""
    time_of_call: Annotated[datetime | None, BeforeValidator(_call_time)] = None
    call_direction: _Text = ""
    call_status: _Text = ""
    channel_type: _Text = ""
    call_duration_in_minutes: int = 0
    call_duration_in_seconds: int = 0
    call_request_id: _RequestRef = _RequestRef()
    is_simulation: bool = False

    @property
    def is_call(self) -> bool:
        return self.channel_type in _CALL_CHANNELS and not self.is_simulation


class _CallPage(BaseModel):
    call_log_data: list[_CallRow]


class _CampaignSummary(BaseModel):
    total_contacts: int = 0
    completed: int = 0
    failed: int = 0
    busy: int = 0
    no_answer: int = 0


class _CampaignStatus(BaseModel):
    campaign_status: str
    summary: _CampaignSummary


@dataclass(frozen=True)
class PollResult:
    cursor: str
    events: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False
    has_more: bool = False

    def as_reply(self) -> dict[str, Any]:
        return {
            "events": self.events,
            "cursor": self.cursor,
            "truncated": self.truncated,
            "hasMore": self.has_more,
            "nextPollMs": NEXT_POLL_MS,
        }


def _millis(moment: datetime) -> int:
    return int(moment.timestamp() * 1000)


def _encoded(cursor: BaseModel) -> str:
    return base64.urlsafe_b64encode(cursor.model_dump_json().encode()).decode().rstrip("=")


def _decoded[C: BaseModel](cursor: str, model: type[C]) -> C:
    try:
        raw = base64.b64decode(cursor + "=" * (-len(cursor) % 4), altchars=b"-_", validate=True)
        return model.model_validate_json(raw)
    except ValueError as exc:
        raise DispatchError(
            INVALID_PARAMS, "cursor is not valid. Poll without a cursor to start from now."
        ) from exc


def _refuse_other_arguments(made_for: int | None, asked: int | None) -> None:
    if made_for != asked:
        raise DispatchError(
            INVALID_PARAMS,
            "cursor belongs to other arguments. Poll without a cursor to start from now.",
        )


def _occurrence(name: str, event_id: str, moment: datetime, data: BaseModel) -> dict[str, Any]:
    return {
        "eventId": event_id,
        "name": name,
        "timestamp": moment.isoformat(timespec="seconds"),
        "data": data.model_dump(),
    }


def _parsed_upstream[M: BaseModel](tool: str, payload: Any, model: type[M]) -> M:
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        log_event_upstream_error(tool, 200)
        raise DispatchError(
            UPSTREAM_FAILED, "The OmniDimension API could not answer this poll. Poll again later."
        ) from exc


async def _call_page(agent_id: int | None, page: int, token: ResolvedToken) -> list[_CallRow]:
    arguments: dict[str, Any] = {
        "pageno": page,
        "pagesize": _PAGE_SIZE,
        "include_details": "false",
        "date_from": (_now() - timedelta(days=_LISTED_DAYS)).date().isoformat(),
    }
    if agent_id is not None:
        arguments["agentid"] = agent_id
    payload = await fetch_payload("listCallLogs", arguments, token)
    return _parsed_upstream("listCallLogs", payload, _CallPage).call_log_data


async def _calls_after(
    low_mark: int, agent_id: int | None, token: ResolvedToken
) -> tuple[dict[int, _CallRow], bool]:
    rows: dict[int, _CallRow] = {}
    for page in range(1, MAX_PAGES + 1):
        found = await _call_page(agent_id, page, token)
        rows.update({row.id: row for row in found})
        reached_low_mark = len(found) < _PAGE_SIZE or found[-1].id <= low_mark + 1
        if reached_low_mark:
            return rows, True
    return rows, False


def _advanced(low_mark: int, handled: set[int]) -> tuple[int, list[int]]:
    forgotten = sorted(handled)[:-_REMEMBERED_CALLS]
    if forgotten:
        low_mark = max(low_mark, forgotten[-1])
    return low_mark, sorted(i for i in handled if i > low_mark)


def _call_event(row: _CallRow) -> dict[str, Any]:
    return _occurrence(
        "call.finished",
        f"call_{row.id}",
        row.time_of_call or _now(),
        CallFinished(
            call_log_id=row.id,
            request_id=row.call_request_id.id or None,
            agent_name=row.bot_name,
            status=row.call_status,
            direction=row.call_direction,
            channel=row.channel_type,
            duration_seconds=row.call_duration_in_minutes * 60 + row.call_duration_in_seconds,
        ),
    )


async def _start_calls(agent_id: int | None, token: ResolvedToken) -> PollResult:
    page = await _call_page(agent_id, 1, token)
    low_mark, seen = _advanced(0, {row.id for row in page})
    cursor = _CallCursor(agent_id=agent_id, after=low_mark, seen=seen, at=_millis(_now()))
    return PollResult(_encoded(cursor))


async def _poll_calls(params: PollParams, token: ResolvedToken) -> PollResult:
    arguments = _checked_arguments(CallArguments, params)
    if params.cursor is None:
        return await _start_calls(arguments.agent_id, token)
    cursor = _decoded(params.cursor, _CallCursor)
    _refuse_other_arguments(cursor.agent_id, arguments.agent_id)

    rows, complete = await _calls_after(cursor.after, arguments.agent_id, token)
    low_mark = cursor.after if complete else max(cursor.after, min(rows) - 1)
    seen = set(cursor.seen)
    fresh = [rows[i] for i in sorted(rows) if i > low_mark and i not in seen]
    calls = [row for row in fresh if row.is_call]
    oldest = None if params.max_age_ms is None else _millis(_now()) - params.max_age_ms
    wanted = [
        row
        for row in calls
        if oldest is None or row.time_of_call is None or _millis(row.time_of_call) >= oldest
    ]
    limit = min(params.max_events or MAX_EVENTS, MAX_EVENTS)
    waiting = wanted[limit:]
    first_waiting = waiting[0].id if waiting else None
    handled = seen | {row.id for row in fresh if first_waiting is None or row.id < first_waiting}
    low_mark, remembered = _advanced(low_mark, handled)
    now = _millis(_now())
    return PollResult(
        cursor=_encoded(
            _CallCursor(agent_id=arguments.agent_id, after=low_mark, seen=remembered, at=now)
        ),
        events=[_call_event(row) for row in wanted[:limit]],
        truncated=(
            not complete
            or len(wanted) < len(calls)
            or now - cursor.at > timedelta(hours=REPLAY_HOURS) / timedelta(milliseconds=1)
        ),
        has_more=bool(waiting),
    )


async def _poll_campaign(params: PollParams, token: ResolvedToken) -> PollResult:
    bulk_call_id = _checked_arguments(CampaignArguments, params).bulk_call_id
    cursor = None if params.cursor is None else _decoded(params.cursor, _CampaignCursor)
    if cursor is not None:
        _refuse_other_arguments(cursor.bulk_call_id, bulk_call_id)
    payload = await fetch_payload("getBulkCallLiveStatus", {"bulk_call_id": bulk_call_id}, token)
    campaign = _parsed_upstream("getBulkCallLiveStatus", payload, _CampaignStatus)
    open_since = None if cursor is None else cursor.open_since
    if campaign.campaign_status not in _FINAL_CAMPAIGN_STATUSES:
        still_open = _millis(_now()) if open_since is None else open_since
        return PollResult(
            _encoded(_CampaignCursor(bulk_call_id=bulk_call_id, open_since=still_open))
        )
    finished = _encoded(_CampaignCursor(bulk_call_id=bulk_call_id, open_since=None))
    if open_since is None:
        return PollResult(finished)
    data = CampaignFinished(
        bulk_call_id=bulk_call_id,
        status=campaign.campaign_status,
        **campaign.summary.model_dump(),
    )
    event_id = f"campaign_{bulk_call_id}_{open_since}"
    return PollResult(finished, [_occurrence("campaign.finished", event_id, _now(), data)])


@dataclass(frozen=True)
class EventSource:
    title: str
    description: str
    tool: str
    arguments: type[BaseModel]
    payload: type[BaseModel]
    poll: Callable[[PollParams, ResolvedToken], Awaitable[PollResult]]


EVENTS: Final[dict[str, EventSource]] = {
    "call.finished": EventSource(
        title="Call finished",
        description=(
            "A phone or web call ended, whether it was answered or not. Use it after "
            "dispatchCall instead of asking for the call log again and again: the event's "
            "request_id is the requestId that dispatchCall returned. Read the transcript with "
            "getCallLog. The summary and extracted details can take a minute longer than the event."
        ),
        tool="listCallLogs",
        arguments=CallArguments,
        payload=CallFinished,
        poll=_poll_calls,
    ),
    "campaign.finished": EventSource(
        title="Call campaign finished",
        description=(
            "A call campaign stopped for good: completed, failed, cancelled or archived. It "
            "reports only a change after you subscribe, so check getBulkCallLiveStatus once "
            "right after subscribing. A paused campaign has not finished."
        ),
        tool="getBulkCallLiveStatus",
        arguments=CampaignArguments,
        payload=CampaignFinished,
        poll=_poll_campaign,
    ),
}


def events_for_listing() -> list[dict[str, Any]]:
    return [
        {
            "name": name,
            "title": source.title,
            "description": source.description,
            "delivery": ["poll"],
            "inputSchema": source.arguments.model_json_schema(),
            "payloadSchema": source.payload.model_json_schema(),
        }
        for name, source in EVENTS.items()
    ]


def _invalid(exc: ValidationError) -> DispatchError:
    first = exc.errors()[0]
    where = ".".join(str(part) for part in first["loc"]) or "params"
    return DispatchError(INVALID_PARAMS, f"{where}: {first['msg']}")


def _checked_arguments[A: BaseModel](model: type[A], params: PollParams) -> A:
    try:
        return model.model_validate(params.arguments or {})
    except ValidationError as exc:
        raise _invalid(exc) from exc


def parse_poll(params: dict[str, Any]) -> tuple[PollParams, EventSource]:
    try:
        parsed = PollParams.model_validate(params)
    except ValidationError as exc:
        raise _invalid(exc) from exc
    source = EVENTS.get(parsed.name)
    if source is None:
        raise DispatchError(UNKNOWN_EVENT, "unknown event. See events/list for the names.")
    return parsed, source
