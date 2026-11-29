"""Synthetic vendor alarm calendar/page/transport contracts; no live sessions."""

import asyncio
import copy
import json
import time
from datetime import datetime

import httpx
import pytest
from pydantic import ValidationError
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply

from solar_fleet.adapters.goodwe_alarm_history import CURVE, HISTORY, MAX_FIELDS, parse_history, request_body
from solar_fleet.adapters.goodwe_plus import GoodWePlus
from solar_fleet.budgets import Budgets
from solar_fleet.domain import SafetyError, VendorError
from solar_fleet.transport_guard import check_transport_guard, guarded_read
from solar_fleet.vendor_alarm_history import (
    AlarmCalendarWindow,
    VendorAlarmCurveQuery,
    VendorAlarmHistory,
    VendorAlarmHistoryEntry,
    VendorAlarmHistoryQuery,
)

SERIAL = "fixture-inverter"
PLANT = "fixture-plant"


def query(**updates):
    return VendorAlarmHistoryQuery(start_day="2026-10-01", end_day="2026-10-31", **updates)


def row(number=1, **updates):
    return {"devicesn": SERIAL, "stationId": PLANT, "warningid": f"PRIVATE_RECORD_CANARY_{number}",
            "warningname": "Synthetic alarm", "warningNameEn": "Synthetic English alarm", "status": 1,
            "alarmLevel": "Total_FaultLevel_Fault", "stationTimeSpan": 7,
            "confirmed": False, "starStatus": True, "happentimes": "2026-10-02 11:30:00",
            "recoverytimes": "2026-10-02 12:30:00", "happentime": "1790900000000",
            "recoverytime": "1790903600000", "userId": "PRIVATE_USER_CANARY",
            "current_user_id": "PRIVATE_CURRENT_USER_CANARY", "stationName": "PRIVATE_ALIAS_CANARY",
            "cause": "PRIVATE_CAUSE_CANARY", "solution": "PRIVATE_SOLUTION_CANARY",
            "url": "https://example.invalid/PRIVATE_URL_CANARY", **updates}


def payload(*rows, current=1, total=None):
    return {"dataList": list(rows), "size": 15, "current": current,
            "total": len(rows) if total is None else total, "extras": {"private": "PRIVATE_EXTRA_CANARY"}}


def occurring_row(number=1, **updates):
    return row(number, **{"status": 0, "recoverytimes": None, **updates})


def parse(data, selected_query=None):
    return parse_history(data, serial=SERIAL, plant=PLANT, query=selected_query or query())


async def discovered(client, *, budgets=None):
    adapter = GoodWePlus(copy.deepcopy(CONFIG), copy.deepcopy(CREDENTIALS), client=client, budgets=budgets)
    await adapter.stations()
    await adapter.devices(PLANT)
    adapter.inventory_ready = True
    return adapter


@pytest.mark.parametrize("start,end", [("2024-02-29", "2024-02-29"),
    ("2026-10-01", "2026-10-31"), ("2026-12-31", "2027-01-01")])
def test_query_is_strict_vendor_calendar_with_inclusive_31_day_limit(start, end):
    result = VendorAlarmHistoryQuery(start_day=start, end_day=end)
    assert result.model_dump() == {"start_day": start, "end_day": end, "status": "all", "date_basis": "occurrence", "page": 1}


@pytest.mark.parametrize("change", [
    {"start_day": "2026-02-29"}, {"start_day": "0000-01-01"}, {"start_day": "20261001"},
    {"start_day": "2026-10-1"}, {"start_day": "2026-10-01T00:00:00Z"}, {"start_day": True},
    {"start_day": datetime(2026, 10, 1)}, {"start_day": "２０２６-１０-０１"},
    {"end_day": "2026-11-01"}, {"end_day": "2026-09-30"}, {"end_day": None},
    {"page": True}, {"page": "1"}, {"page": 1.0}, {"page": 0}, {"page": 101},
    {"status": 0}, {"status": "active"}, {"date_basis": "recovery"}, {"timeType": 2},
    {"sn": "foreign"}, {"stationId": "foreign"}, {"page_size": 100}, {"timezone": "UTC"},
])
def test_query_rejects_bad_days_unknown_filters_and_scope_overrides(change):
    with pytest.raises(ValidationError):
        VendorAlarmHistoryQuery.model_validate({**query().model_dump(), **change})


def test_four_recovered_records_project_only_calendar_labels_and_safe_titles():
    selected = query(status="recovered")
    result = parse(payload(*(row(number) for number in range(1, 5))), selected)
    assert result.query == selected and result.total == 4 and result.page_size == 15
    assert result.source == "VENDOR_ALARM_HISTORY" and result.source_timestamp is None
    assert result.control_eligible is False and result.received_at.utcoffset() is not None
    assert result.entries[0].model_dump() == {"number": 1, "title": "Synthetic alarm", "state": "recovered",
        "level": "fault", "occurred_text": "2026-10-02 11:30:00", "recovered_text": "2026-10-02 12:30:00",
        "acknowledged": False, "guidance": None, "curve_reference": None}
    output = result.model_dump_json(exclude={"serial"})
    for private in ("CANARY", SERIAL, PLANT, "179090", "warningid", "userId", "code", "url", "cause"):
        assert private not in output
    assert [entry.number for entry in result.entries] == [1, 2, 3, 4]
    assert VendorAlarmHistory.model_validate_json(result.model_dump_json()) == result


async def test_event_curve_requires_a_scoped_recent_page_and_qualifies_reported_fields(monkeypatch):
    calls = []
    code = "E-G3-0-2-0201"

    def handle(req):
        if req.url.path == HISTORY:
            return envelope(payload(row(warningname=code + "_warning", cause=code + "_reason",
                solution=code + "_solution", confirmed=True)))
        if req.url.path == CURVE:
            calls.append(json.loads(req.content))
            return envelope({"selectedTime": 60, "dataList": [{"item": "pAc", "unit": "kW", "powerData": [
                {"tp": "2026-10-02 11:29:00", "power": 0},
                {"tp": "2026-10-02 11:30:00", "power": None},
                {"tp": "2026-10-02 11:31:00", "power": -2.25},
            ]}]})
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError, match="vendor_alarm_selection_expired"):
            await adapter.vendor_alarm_curve(SERIAL, VendorAlarmCurveQuery(reference="a" * 32))
        history = await adapter.vendor_alarm_history(SERIAL, query())
        entry = history.entries[0]
        assert entry.guidance == "grid_undervoltage" and entry.acknowledged is True
        selection = VendorAlarmCurveQuery(reference=entry.curve_reference)
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(CURVE, body={})
        result = await adapter.vendor_alarm_curve(SERIAL, selection)
        assert [point.power_kw for point in result.points] == [0, None, -2.25]
        assert calls == [{"warningId": row()["warningid"], "startTime": "2026-10-02 10:30:00",
                          "endTime": "2026-10-02 12:30:00"}]
        assert "CANARY" not in result.model_dump_json()
        expires = adapter.alarm_curve_references[selection.reference].expires_at
        monkeypatch.setattr("solar_fleet.adapters.goodwe_alarm_history.time.monotonic", lambda: expires)
        with pytest.raises(VendorError, match="vendor_alarm_selection_expired"):
            await adapter.vendor_alarm_curve(SERIAL, selection)
        assert len(calls) == 1


def test_active_null_clocks_do_not_fall_back_to_singular_epoch_or_station_offset():
    result = parse(payload(row(status=0, happentimes=None, recoverytimes=None, stationTimeSpan=None)),
                   query(status="occurring"))
    assert result.entries[0].state == "occurring"
    assert result.entries[0].occurred_text is None and result.entries[0].recovered_text is None
    assert result.source_timestamp is None
    native = row()
    native.pop("happentimes")
    native.pop("recoverytimes")
    assert parse(payload(native)).entries[0].occurred_text is None
    assert parse(payload(native)).entries[0].recovered_text is None


@pytest.mark.parametrize("status,expected", [(0, "occurring"), (1, "recovered"), (2, "unknown"),
    (-1, "unknown"), (None, "unknown")])
def test_only_exact_reviewed_statuses_define_vendor_state(status, expected):
    assert parse(payload(row(status=status))).entries[0].state == expected


@pytest.mark.parametrize("level,expected", [("Total_FaultLevel_Fault", "fault"),
    ("Total_FaultLevel_Warning", "unknown"), ("fault", "unknown"), ("critical", "unknown"),
    (None, "unknown"), ("", "unknown")])
def test_only_observed_reviewed_level_key_is_mapped(level, expected):
    assert parse(payload(row(alarmLevel=level))).entries[0].level == expected


@pytest.mark.parametrize("text", ["<b>private</b>", "&lt;b&gt;private&lt;/b&gt;", "x@example.invalid",
    "https://example.invalid/private", "www.example.invalid", "token=PRIVATE_CANARY", "Bearer PRIVATE_CANARY",
    "password PRIVATE_CANARY", "Contact +84 123 456 789", "line\nbreak", "bidi\u202eprivate", " padded ", SERIAL, PLANT,
    "PRIVATE_RECORD_CANARY_1", ""])
def test_unsafe_titles_use_only_safe_english_fallback_or_null(text):
    native = row(warningname=text)
    assert parse(payload(native)).entries[0].title == "Synthetic English alarm"
    native["warningNameEn"] = None
    assert parse(payload(native)).entries[0].title is None


def test_missing_title_does_not_fall_back_to_alias_code_cause_or_solution():
    native = row(warningname=None, warningNameEn=None, warningName="PRIVATE_ALIAS_CANARY", code="PRIVATE_CODE_CANARY")
    assert parse(payload(native)).entries[0].title is None


@pytest.mark.parametrize("field", ["happentimes", "recoverytimes"])
@pytest.mark.parametrize("value", ["", "2026-02-29 00:00:00", "2026-10-02 24:00:00", "2026-10-02 11:60:00",
    "2026-10-02 11:30:60", "2026-10-02 11:30",
    "2026-10-02T11:30:00Z", "2026-10-02 11:30:00+07:00", "1790900000000", 1790900000000, False, {}])
def test_malformed_plural_calendar_text_is_rejected_without_clock_inference(field, value):
    with pytest.raises(VendorError, match="^vendor_invalid_alarm_history$"):
        parse(payload(row(**{field: value})))


@pytest.mark.parametrize("field,value", [("devicesn", None), ("devicesn", "foreign"),
    ("stationId", None), ("stationId", "foreign")])
def test_every_alarm_row_requires_exact_device_and_discovered_plant(field, value):
    with pytest.raises(VendorError, match="^vendor_device_identity_invalid$"):
        parse(payload(row(**{field: value})))


def test_mixed_page_never_skips_foreign_records_or_substitutes_sn_alias():
    with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
        parse(payload(row(1), row(2, devicesn="foreign")))
    native = row(sn=SERIAL)
    native.pop("devicesn")
    with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
        parse(payload(native))


@pytest.mark.parametrize("value", [None, True, 123, "", " padded", "x" * 161, "line\nbreak"])
def test_warning_id_is_bounded_required_and_internal_only(value):
    with pytest.raises(VendorError, match="vendor_invalid_alarm_history"):
        parse(payload(row(warningid=value)))


def test_duplicate_warning_ids_and_missing_ids_fail_closed():
    with pytest.raises(VendorError, match="vendor_invalid_alarm_history"):
        parse(payload(row(), row()))
    native = row()
    native.pop("warningid")
    with pytest.raises(VendorError, match="vendor_invalid_alarm_history"):
        parse(payload(native))


@pytest.mark.parametrize("change", [
    {"size": True}, {"size": 15.0}, {"size": 100}, {"current": True}, {"current": 2},
    {"total": True}, {"total": "1"}, {"total": -1}, {"total": 1.0}, {"total": 2**53},
    {"total": 2}, {"dataList": None}, {"dataList": {}}, {"dataList": [None]},
    {"dataList": [row(i) for i in range(16)], "total": 16},
])
def test_malformed_inconsistent_or_partial_page_is_not_an_empty_success(change):
    with pytest.raises(VendorError, match="vendor_invalid_alarm_history"):
        parse({**payload(row()), **change})


@pytest.mark.parametrize("key", ["size", "current", "total", "dataList"])
def test_required_page_metadata_cannot_be_missing(key):
    data = payload(row())
    data.pop(key)
    with pytest.raises(VendorError, match="vendor_invalid_alarm_history"):
        parse(data)


@pytest.mark.parametrize("field,value", [("warningname", []), ("warningNameEn", "x" * 201),
    ("status", True), ("status", False), ("status", "1"), ("status", 1.0), ("status", 2**1000),
    ("alarmLevel", {}), ("alarmLevel", "x" * 161)])
def test_malformed_bounded_fields_fail_with_fixed_private_safe_errors(field, value):
    with pytest.raises(VendorError, match="^vendor_invalid_alarm_history$") as error:
        parse(payload(row(**{field: value})))
    assert "input_value" not in str(error.value) and "CANARY" not in str(error.value)


def test_oversized_objects_and_unknown_filters_remain_bounded():
    for data in (None, [], {str(i): None for i in range(MAX_FIELDS + 1)},
                 payload({**row(), **{str(i): None for i in range(MAX_FIELDS)}})):
        with pytest.raises(VendorError, match="vendor_invalid_alarm_history"):
            parse(data)
    with pytest.raises(VendorError, match="vendor_invalid_alarm_history"):
        parse(payload(row(status=0)), query(status="recovered"))


def test_empty_page_and_last_page_counts_are_exact_with_local_ordinals():
    assert parse(payload()).entries == []
    assert parse(payload(current=100, total=4), query(page=100)).entries == []
    result = parse(payload(row(16), current=2, total=16), query(page=2))
    assert result.entries[0].number == 1
    with pytest.raises(VendorError, match="vendor_invalid_alarm_history"):
        parse(payload(current=2, total=16), query(page=2))


@pytest.mark.parametrize("updates", [
    {"control_eligible": True}, {"control_eligible": 0}, {"source_timestamp": datetime.now()},
    {"received_at": datetime(2026, 10, 1)}, {"source": "CANONICAL_ALARM"}, {"page_size": True},
    {"page_size": 15.0}, {"page_size": 100}, {"total": True}, {"event_id": "fabricated"},
    {"entries": [{"number": 1, "severity": "critical"}]},
    {"entries": [{"number": True}]}, {"entries": [{"number": 2}]},
    {"entries": [{"number": 1, "occurred_text": "2026-10-01T00:00:00Z"}]},
])
def test_shared_dto_has_no_canonical_ids_severity_or_unaware_clocks(updates):
    with pytest.raises(ValidationError):
        VendorAlarmHistory.model_validate({**parse(payload(row())).model_dump(), **updates})


def test_shared_dto_revalidates_query_and_nested_instances_after_mutation():
    result = parse(payload(row()))
    result.entries[0].state = "ACTIVE"
    with pytest.raises(ValidationError):
        VendorAlarmHistory.model_validate(result)
    result = parse(payload(row()))
    result.query.page = True
    with pytest.raises(ValidationError):
        VendorAlarmHistory.model_validate(result)
    assert VendorAlarmHistoryEntry(number=1, title="<script>private</script>").title is None


@pytest.mark.parametrize("status", ["all", "occurring", "recovered"])
async def test_one_explicit_device_page_uses_exact_wire_dates_status_and_device_budget(status):
    calls = []
    selected = query(status=status)

    def handle(req):
        if req.url.path == HISTORY:
            calls.append(req)
            assert req.method == "POST" and not req.url.query
            assert req.url.host == "hk-gateway.semsportal.com"
            expected = {"timeType": 1, "sn": SERIAL, "startTime": "2026-10-01 00:00:00",
                        "endTime": "2026-10-31 23:59:59", "pageIndex": 1, "pageSize": 15}
            if status != "all":
                expected["status"] = {"occurring": 0, "recovered": 1}[status]
            assert json.loads(req.content) == expected
            return envelope(payload(row(status=0 if status == "occurring" else 1)))
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        assert not calls
        for _ in range(2):
            result = await adapter.vendor_alarm_history(SERIAL, selected)
            assert result.query == selected and result.control_eligible is False
        assert len(calls) == 2 and len(adapter.budgets.events[f"device:{SERIAL}"]) == 2
        assert not adapter.alarm_history_lock.locked()
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(HISTORY, body=request_body(SERIAL, selected))
        with pytest.raises(VendorError, match="vendor_alarm_contract_not_implemented"):
            await adapter.alerts(SERIAL, None, None)
        assert len(calls) == 2


@pytest.mark.parametrize("total", [0, 1, 16, 75])
async def test_open_count_reads_only_selected_inverter_and_checks_every_page(total):
    pages = []
    days = {"start_day": "2026-10-01", "end_day": "2026-10-31"}
    edge_clocks = ("2026-10-31 23:59:59", "2026-10-01 00:00:00")
    rows = [occurring_row(number, confirmed=bool(number % 2), happentimes=edge_clocks[number % 2])
            for number in range(1, total + 1)]

    def handle(req):
        if req.url.path != HISTORY:
            return reply(req)
        assert req.method == "POST" and not req.url.query and req.url.host == "hk-gateway.semsportal.com"
        page = len(pages) + 1
        body = json.loads(req.content)
        assert body == {"timeType": 1, "status": 0, "sn": SERIAL, "startTime": "2026-10-01 00:00:00",
                        "endTime": "2026-10-31 23:59:59", "pageIndex": page, "pageSize": 15}
        pages.append(page)
        return envelope(payload(*rows[(page - 1) * 15:page * 15], current=page, total=total))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        adapter.device_routes["second-inverter"] = (PLANT, "INVERTER")
        assert not pages and not hasattr(adapter, "read_station_open_alarms")
        assert await adapter.vendor_open_alarm_count(SERIAL, **days) == total
        assert pages == list(range(1, max(1, (total + 14) // 15) + 1))
        assert len(adapter.budgets.events[f"device:{SERIAL}"]) == len(pages)
        assert not adapter.alarm_curve_references


@pytest.mark.parametrize("second, error", [
    (payload(occurring_row(1), current=2, total=16), "vendor_invalid_alarm_history"),
    (payload(occurring_row(16), current=2, total=17), "vendor_invalid_alarm_history"),
    (payload(*(occurring_row(i) for i in (16, 17)), current=2, total=17), "vendor_invalid_alarm_history"),
    (payload(occurring_row(16), current=1, total=16), "vendor_invalid_alarm_history"),
    (payload(occurring_row(16, devicesn="second-inverter"), current=2, total=16), "vendor_device_identity_invalid"),
    (payload(occurring_row(16, stationId="other-plant"), current=2, total=16), "vendor_device_identity_invalid"),
    (payload(occurring_row(16, status=1), current=2, total=16), "vendor_invalid_alarm_history"),
    (payload(occurring_row(16, recoverytimes="2026-10-03 10:00:00"), current=2, total=16),
     "vendor_invalid_alarm_history"),
    (payload(occurring_row(16, happentimes=None), current=2, total=16), "vendor_invalid_alarm_history"),
    (payload(occurring_row(16, happentimes="2026-09-30 23:59:59"), current=2, total=16),
     "vendor_invalid_alarm_history"),
    (payload(occurring_row(16, happentimes="2026-11-01 00:00:00"), current=2, total=16),
     "vendor_invalid_alarm_history"),
])
async def test_open_count_rejects_conflicting_or_incomplete_pages(second, error):
    def handle(req):
        if req.url.path != HISTORY:
            return reply(req)
        return envelope(second if json.loads(req.content)["pageIndex"] == 2 else
                        payload(*(occurring_row(i) for i in range(1, 16)), total=16))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError, match=f"^{error}$"):
            await adapter.vendor_open_alarm_count(SERIAL, start_day="2026-10-01", end_day="2026-10-31")


async def test_open_count_respects_page_limit_without_returning_partial_totals():
    pages = []

    def handle(req):
        if req.url.path != HISTORY:
            return reply(req)
        pages.append(json.loads(req.content)["pageIndex"])
        return envelope(payload(*(occurring_row(i) for i in range(1, 16)), total=76))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError, match="^vendor_invalid_alarm_history$"):
            await adapter.vendor_open_alarm_count(SERIAL, start_day="2026-10-01", end_day="2026-10-31")
        assert pages == [1]


async def test_open_count_requires_hk_discovery_inverter_and_explicit_calendar_window():
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        dates = {"start_day": "2026-10-01", "end_day": "2026-10-31"}
        adapter = GoodWePlus({**CONFIG, "region": "eu"}, CREDENTIALS, client=client)
        with pytest.raises(VendorError, match="^adapter_feature_not_implemented$"):
            await adapter.vendor_open_alarm_count(SERIAL, **dates)
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        with pytest.raises(VendorError, match="^device_discovery_required$"):
            await adapter.vendor_open_alarm_count(SERIAL, **dates)
        adapter = await discovered(client)
        with pytest.raises(VendorError, match="^adapter_feature_not_implemented$"):
            await adapter.vendor_open_alarm_count("fixture-logger", **dates)
        with pytest.raises(VendorError, match="^vendor_invalid_alarm_history_query$"):
            await adapter.vendor_open_alarm_count(SERIAL, start_day=dates["start_day"], end_day="2026-11-01")


async def test_station_alarm_participants_require_exactly_one_discovered_hk_inverter():
    method = "read_station_open_alarms"
    trend = "read_station_trend"
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await discovered(client)
        adapter.device_routes["foreign-inverter"] = ("other-plant", "INVERTER")
        assert adapter.station_read_inverters(method, PLANT) == {SERIAL}
        assert adapter.station_read_inverters(method, "other-plant") is None
        assert adapter.station_read_inverters(trend, PLANT) == {SERIAL}
        assert adapter.station_read_inverters("unsupported", PLANT) is None

        adapter.device_routes["second-inverter"] = (PLANT, "INVERTER")
        assert adapter.station_read_inverters(method, PLANT) is None
        assert adapter.station_read_inverters(trend, PLANT) == {SERIAL, "second-inverter"}
        route = adapter.device_routes.pop("second-inverter")
        adapter.device_routes.pop(SERIAL)
        assert adapter.station_read_inverters(method, PLANT) is None
        assert adapter.station_read_inverters(trend, PLANT) is None
        adapter.device_routes[" invalid-serial"] = route
        assert adapter.station_read_inverters(method, PLANT) is None
        adapter.device_routes[SERIAL] = adapter.device_routes.pop(" invalid-serial")

        adapter.inventory_ready = False
        assert adapter.station_read_inverters(method, PLANT) is None
        assert adapter.station_read_inverters(trend, PLANT) is None
        adapter.inventory_ready = True
        adapter.region = "eu"
        assert adapter.station_read_inverters(method, PLANT) is None
        assert adapter.station_read_inverters(trend, PLANT) == {SERIAL}


@pytest.mark.parametrize("failure, error, calls", [
    ("budget", "local_rate_budget_exhausted", [1]),
    ("route_changed", "vendor_device_identity_invalid", [1, 2]),
    ("authority_revoked", "synthetic_binding_revision_changed", [1, 2]),
])
async def test_open_count_aborts_mid_read_without_releasing_a_partial_result(failure, error, calls):
    pages, revoked = [], False
    adapter = None

    def guard():
        if revoked:
            raise SafetyError("synthetic_binding_revision_changed")

    def handle(req):
        nonlocal revoked
        if req.url.path != HISTORY:
            return reply(req)
        page = json.loads(req.content)["pageIndex"]
        pages.append(page)
        if page == 1:
            return envelope(payload(*(occurring_row(i) for i in range(1, 16)), total=16))
        if failure == "route_changed":
            adapter.device_routes[SERIAL] = ("other-plant", "INVERTER")
        if failure == "authority_revoked":
            revoked = True
        return envelope(payload(occurring_row(16), current=2, total=16))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        budgets = Budgets(device_per_minute=1) if failure == "budget" else None
        adapter = await discovered(client, budgets=budgets)
        with pytest.raises(SafetyError, match=f"^{error}$"):
            await guarded_read(guard, adapter.vendor_open_alarm_count, SERIAL,
                               start_day="2026-10-01", end_day="2026-10-31")
        assert pages == calls
        assert not adapter.alarm_history_lock.locked() and not adapter.io_lock.locked()
        assert not adapter.alarm_curve_references


@pytest.mark.parametrize("serial,expected", [("foreign", "device_discovery_required"),
    (None, "device_discovery_required"), (True, "device_discovery_required"), ([], "device_discovery_required"),
    ("fixture-battery", "adapter_feature_not_implemented"), ("fixture-meter", "adapter_feature_not_implemented"),
    ("fixture-logger", "adapter_feature_not_implemented")])
async def test_unqualified_device_kinds_fail_before_alarm_io(serial, expected):
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError, match=expected):
            await adapter.vendor_alarm_history(serial, query())


async def test_mutated_or_extra_query_is_rejected_before_authentication():
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await discovered(client)
        invalid = query()
        invalid.page = True
        for value in (invalid, {**query().model_dump(), "sn": "foreign"}):
            with pytest.raises(VendorError, match="vendor_invalid_alarm_history_query"):
                await adapter.vendor_alarm_history(SERIAL, value)


@pytest.mark.parametrize("mutation", ["route", "route_aba", "routes", "plants", "inventory", "region", "credentials"])
@pytest.mark.parametrize("when", ["auth", "budget", "response"])
async def test_binding_loss_at_each_io_boundary_fails_closed(mutation, when):
    calls = []
    adapter = None

    def invalidate():
        if mutation == "route":
            adapter.device_routes[SERIAL] = ("foreign", "INVERTER")
        elif mutation == "route_aba":
            old = adapter.device_routes.pop(SERIAL)
            adapter.device_routes[SERIAL] = tuple(list(old))  # Equal route, new discovery identity.
        elif mutation == "routes":
            adapter.device_routes = dict(adapter.device_routes)
        elif mutation == "plants":
            adapter.plant_ids = set(adapter.plant_ids)
        elif mutation == "inventory":
            adapter.inventory_ready = False
        elif mutation == "region":
            adapter.region = "eu"
        else:
            adapter.credentials = dict(adapter.credentials)

    def handle(req):
        if req.url.path == HISTORY:
            calls.append(req)
            if when == "response":
                invalidate()
            return envelope(payload(row()))
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        original_auth, original_acquire = adapter.authenticate, adapter.budgets.acquire

        async def authenticate():
            result = await original_auth()
            invalidate()
            return result

        async def acquire(*args):
            await original_acquire(*args)
            invalidate()

        if when == "auth":
            adapter.authenticate = authenticate
        elif when == "budget":
            adapter.budgets.acquire = acquire
        with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
            await adapter.vendor_alarm_history(SERIAL, query())
        assert len(calls) == int(when == "response")
        assert not adapter.alarm_history_lock.locked() and not adapter.io_lock.locked()


@pytest.mark.parametrize("boundary", ["alarm_lock", "auth_lock", "io_lock", "budget", "response", "cancel"])
async def test_outer_authority_aba_revocation_and_cancellation_restore_context_and_locks(boundary):
    calls, revision = [], 0

    def guard():
        if revision != 0:
            raise SafetyError("synthetic_binding_revision_changed")

    async def handle(req):
        nonlocal revision
        if req.url.path == HISTORY:
            calls.append(req)
            if boundary == "cancel":
                raise asyncio.CancelledError()
            if boundary == "response":
                revision += 2  # A disable/restore still changes authority revision.
            return envelope(payload(row()))
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        lock = {"alarm_lock": adapter.alarm_history_lock, "auth_lock": adapter.auth_lock,
                "io_lock": adapter.io_lock}.get(boundary)
        if lock:
            if boundary == "auth_lock":
                adapter.invalidate_auth()
            await lock.acquire()
        if boundary == "budget":
            original = adapter.budgets.acquire

            async def acquire(*args):
                nonlocal revision
                await original(*args)
                revision += 2

            adapter.budgets.acquire = acquire
        task = asyncio.create_task(guarded_read(guard, adapter.vendor_alarm_history, SERIAL, query()))
        if lock:
            await asyncio.sleep(0)
            revision += 2
            lock.release()
        with pytest.raises(asyncio.CancelledError if boundary == "cancel" else SafetyError):
            await task
        assert len(calls) == int(boundary in ("response", "cancel"))
        assert not adapter.alarm_history_lock.locked() and not adapter.io_lock.locked()
        check_transport_guard()
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(HISTORY, body=request_body(SERIAL, query()))


async def test_permit_is_task_bound_single_use_and_body_and_query_are_snapshotted():
    calls = []
    selected, body = query(), None

    def handle(req):
        if req.url.path == HISTORY:
            calls.append(req)
            assert json.loads(req.content) == request_body(SERIAL, query())
            return envelope(payload(row()))
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        original_read, original_auth = adapter.read, adapter.authenticate

        async def authenticate():
            body["sn"], body["pageIndex"] = "foreign", 2
            selected.page = 2
            return await original_auth()

        async def read(path, **kwargs):
            nonlocal body
            body = kwargs["body"]
            with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
                await asyncio.create_task(original_read(path, **copy.deepcopy(kwargs)))
            result = await original_read(path, **kwargs)
            with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
                await original_read(path, body=request_body(SERIAL, query()))
            return result

        adapter.read, adapter.authenticate = read, authenticate
        result = await adapter.vendor_alarm_history(SERIAL, selected)
        assert result.query.page == 1 and len(calls) == 1


@pytest.mark.parametrize("change", ["extra", "status_bool", "type_bool", "page_bool", "size", "params", "sn"])
async def test_permit_rejects_any_changed_request_and_consumes_malformed_attempt(change):
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await discovered(client)
        original = adapter.read

        async def read(path, **kwargs):
            body = kwargs["body"]
            if change == "extra":
                body["stationId"] = PLANT
            elif change == "status_bool":
                body["status"] = True
            elif change == "type_bool":
                body["timeType"] = True
            elif change == "page_bool":
                body["pageIndex"] = True
            elif change == "size":
                body["pageSize"] = 100
            elif change == "params":
                kwargs["params"] = {}
            else:
                body["sn"] = "foreign"
            with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
                await original(path, **kwargs)
            return await original(path, body=request_body(SERIAL, query(status="recovered")))

        adapter.read = read
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.vendor_alarm_history(SERIAL, query(status="recovered"))


@pytest.mark.parametrize("change", ["redirects", "client"])
@pytest.mark.parametrize("when", ["before", "auth", "budget", "response"])
async def test_replaced_or_redirect_enabled_client_never_receives_unqualified_io(change, when):
    calls, adapter = [], None
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as replacement:
        def invalidate():
            if change == "redirects":
                adapter.client.follow_redirects = True
            else:
                adapter.client = replacement

        def handle(req):
            if req.url.path == HISTORY:
                calls.append(req)
                if when == "response":
                    invalidate()
                return envelope(payload(row()))
            return reply(req)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            adapter = await discovered(client)
            original_auth, original_acquire = adapter.authenticate, adapter.budgets.acquire

            async def authenticate():
                result = await original_auth()
                invalidate()
                return result

            async def acquire(*args):
                await original_acquire(*args)
                invalidate()

            if when == "before":
                original_read = adapter.read

                async def read(path, **kwargs):
                    invalidate()
                    return await original_read(path, **kwargs)

                adapter.read = read
            elif when == "auth":
                adapter.authenticate = authenticate
            elif when == "budget":
                adapter.budgets.acquire = acquire
            with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
                await adapter.vendor_alarm_history(SERIAL, query())
            assert len(calls) == int(when == "response")


@pytest.mark.parametrize("failure", ["budget", "backoff", "rate", "http_rate", "auth", "session",
    "business", "network", "redirect", "json", "missing_data"])
async def test_transport_errors_are_private_safe_without_retry_cache_or_fallback(failure):
    calls = []

    def handle(req):
        if req.url.path != HISTORY:
            return reply(req)
        calls.append(req)
        if failure == "network":
            raise httpx.ReadTimeout("PRIVATE_CANARY")
        return {"rate": envelope({}, "GY0429"), "http_rate": httpx.Response(429),
            "auth": httpx.Response(403), "session": envelope({}, "C0602"),
            "business": envelope({}, "PRIVATE_CANARY"),
            "redirect": httpx.Response(302, headers={"Location": "https://example.invalid/PRIVATE_CANARY"}),
            "json": httpx.Response(200, text="PRIVATE_CANARY"),
            "missing_data": httpx.Response(200, json={"code": "00000"})}.get(failure, envelope(payload(row())))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client, budgets=Budgets(device_per_minute=1))
        if failure == "budget":
            await adapter.vendor_alarm_history(SERIAL, query())
            calls.clear()
        elif failure == "backoff":
            adapter.cooldown_until = time.monotonic() + 60
        with pytest.raises(VendorError) as error:
            await adapter.vendor_alarm_history(SERIAL, query())
        assert "PRIVATE_CANARY" not in str(error.value)
        assert len(calls) == int(failure not in ("budget", "backoff"))
        if failure in ("rate", "http_rate"):
            with pytest.raises(VendorError, match="vendor_backoff_active"):
                await adapter.vendor_alarm_history(SERIAL, query())
            assert len(calls) == 1
        assert not adapter.alarm_history_lock.locked() and not adapter.io_lock.locked()


async def test_hk_recovery_basis_checks_returned_recovery_day():
    selected = VendorAlarmHistoryQuery(start_day="2026-10-02", end_day="2026-10-02",
                                       status="recovered", date_basis="recovery")
    item = row(happentimes="2026-10-01 23:45:00", recoverytimes="2026-10-02 00:15:00")

    def handle(req):
        if req.url.path != HISTORY:
            return reply(req)
        assert json.loads(req.content) == {"timeType": 2, "sn": SERIAL, "startTime": "2026-10-02 00:00:00",
                                           "endTime": "2026-10-02 23:59:59", "pageIndex": 1,
                                           "pageSize": 15, "status": 1}
        return envelope(payload(item))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        result = await adapter.vendor_alarm_history(SERIAL, selected)
        assert result.entries[0].occurred_text.startswith("2026-10-01")
        item["recoverytimes"] = "2026-10-03 00:15:00"
        with pytest.raises(VendorError, match="vendor_invalid_alarm_history"):
            await adapter.vendor_alarm_history(SERIAL, selected)


@pytest.mark.parametrize("second_valid", [True, False])
async def test_sems_station_calendar_count_requires_every_bound_inverter(second_valid):
    second = "secondary-inverter"
    calls = []
    window = AlarmCalendarWindow(start_day="2026-10-01", end_day="2026-10-31")

    def handle(req):
        if req.url.path != HISTORY:
            return reply(req)
        body = json.loads(req.content)
        assert body["status"] == 0 and body["pageIndex"] == 1
        assert (body["startTime"], body["endTime"]) == ("2026-10-01 00:00:00", "2026-10-31 23:59:59")
        calls.append(body["sn"])
        if body["sn"] == SERIAL:
            return envelope(payload(occurring_row(1)))
        if second_valid:
            return envelope(payload(occurring_row(1, devicesn=second), occurring_row(2, devicesn=second)))
        return envelope(payload(occurring_row(1)))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        adapter.device_routes[second] = (PLANT, "INVERTER")
        adapter.device_routes["foreign-inverter"] = ("foreign-plant", "INVERTER")
        if second_valid:
            result = await adapter.read_station_open_alarms_window(PLANT, window)
            assert (result.station_id, result.coverage, result.inverter_count, result.count, result.window) == (
                PLANT, "inverter_calendar_window", 2, 3, window,
            )
        else:
            with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
                await adapter.read_station_open_alarms_window(PLANT, window)
        assert calls == [SERIAL, second]
        adapter.device_routes["third-inverter"] = (PLANT, "INVERTER")
        with pytest.raises(VendorError, match="station_alarms_unavailable"):
            await adapter.read_station_open_alarms_window(PLANT, window)
        assert calls == [SERIAL, second]
