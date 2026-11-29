"""Synthetic historical callback diagnostics; never hardware/result acceptance."""

import copy
import json

import pytest
from pydantic import ValidationError
from test_device_charts import setup_reader
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_control_history import MAX_EVIDENCE_JSON, parse_history
from solar_fleet.domain import VendorError
from solar_fleet.vendor_control_history import (
    VendorCallbackEvidence,
    VendorControlHistory,
    VendorControlHistoryEntry,
)

SERIAL = "fixture-callback-inverter"
PLANT = "fixture-callback-plant"
REQUEST_ID = "a1" * 16
BATCH_ID = "b2" * 16


def history_row(*, numeric=False):
    request = {"sn": SERIAL, "plant_id": PLANT, "waiting_for_device": True,
               "device_name": "PRIVATE_NAME_CANARY", "control_item_logs": [], "control_item_log": {}}
    if numeric:
        request.update(addr_func_map={}, address_map={}, bit_addresses=[])
    else:
        request.update(function_name="fixture_named_function", data={"private": "PARAMETERS_CANARY"})
    response = {"code": 0, "msg": "op_success" if numeric else "SUCCESS"}
    if not numeric:
        response["requestId"] = REQUEST_ID
    callback = {"requestId": REQUEST_ID, "batchId": BATCH_ID, "sn": SERIAL,
                "rspCode": 0, "rspMsg": "Success"}
    if numeric:
        callback.update(rspCodes={SERIAL: {"private": "PRIVATE_CODE_CANARY"}}, data={},
                        resultValues={SERIAL: {"private": "PRIVATE_RESULT_CANARY"}})
    return {"deviceSn": SERIAL, "plantId": PLANT, "requestId": REQUEST_ID, "batchId": BATCH_ID,
            "recordStatus": "success", "operatorTime": "2026-10-01 00:00:00", "channel": "WEB",
            "controlItemLog": {}, "req": json.dumps(request), "resp": response, "callbackReq": callback,
            "updateTime": "PRIVATE_UPDATE_CANARY", "userId": "PRIVATE_USER_CANARY"}


def parse(*rows):
    return parse_history({"dataList": list(rows), "total": len(rows)}, serial=SERIAL, plant=PLANT, page=1)


def evidence(native):
    return parse(native).entries[0].callback_evidence


def mutate_request(native, key, value):
    request = json.loads(native["req"])
    request[key] = value
    native["req"] = json.dumps(request)


@pytest.mark.parametrize("numeric", [False, True])
@pytest.mark.parametrize("batch", ["b2" * 16, "b2" * 4])
def test_reviewed_named_and_numeric_reports_remain_historical_and_private(numeric, batch):
    native = history_row(numeric=numeric)
    native["batchId"] = native["callbackReq"]["batchId"] = batch
    result = parse(native)
    observed = result.entries[0].callback_evidence
    assert observed.model_dump() == {
        "callback_observed": True, "scope_correlation": "matched",
        "response_correlation": "unavailable" if numeric else "matched",
        "callback_correlation": "matched", "vendor_result": "reported_success",
    }
    assert result.control_eligible is False and result.source_timestamp is None
    assert result.entries[0].issued_at == "2026-10-01 00:00:00"
    output = result.model_dump_json(exclude={"serial"})
    assert len(output) < 1000
    for private in (SERIAL, PLANT, REQUEST_ID, batch, "CANARY", "requestId", "batchId", "updateTime",
                    "resultValues", "rspCodes", "function_name", "address_map", "order_id"):
        assert private not in output


@pytest.mark.parametrize("field,values", [
    ("code", [True, False, 0.0, "0", "00000", None, -1, 1, {}, []]),
    ("rspCode", [True, False, 0.0, "0", "SUCCESS", None, -1, 1, {}, []]),
    ("recordStatus", [None, "SUCCESS", "Success", "success ", "unknown", "failed", "0", ""]),
])
def test_only_exact_integer_zero_and_reviewed_record_status_report_success(field, values):
    for value in values:
        native = history_row()
        target = native["resp"] if field == "code" else native["callbackReq"] if field == "rspCode" else native
        target[field] = value
        observed = evidence(native)
        assert observed.vendor_result == "unknown"
        assert observed.callback_observed is True


@pytest.mark.parametrize("field", ["code", "rspCode", "recordStatus"])
def test_missing_success_fields_remain_unknown(field):
    native = history_row()
    target = native["resp"] if field == "code" else native["callbackReq"] if field == "rspCode" else native
    target.pop(field)
    assert evidence(native).vendor_result == "unknown"


def test_success_messages_alone_and_unreviewed_request_shapes_are_unknown():
    native = history_row()
    native["resp"].pop("code")
    native["callbackReq"].pop("rspCode")
    assert evidence(native).vendor_result == "unknown"
    native = history_row()
    request = json.loads(native["req"])
    request.pop("function_name")
    native["req"] = json.dumps(request)
    assert evidence(native).vendor_result == "unknown"


@pytest.mark.parametrize("key", ["addr_func_map", "address_map", "bit_addresses"])
@pytest.mark.parametrize("value", [None, False, "PRIVATE_PARAMETERS_CANARY"])
def test_malformed_numeric_request_containers_are_unknown(key, value):
    native = history_row(numeric=True)
    mutate_request(native, key, value)
    assert evidence(native).vendor_result == "unknown"


def test_mixed_named_numeric_request_is_not_a_reviewed_success_shape():
    native = history_row(numeric=True)
    mutate_request(native, "function_name", "fixture_named_function")
    native["resp"]["requestId"] = REQUEST_ID
    assert evidence(native).vendor_result == "unknown"


def test_private_extras_never_enter_diagnostics_even_when_all_joins_match():
    native = history_row()
    private = {"token": "PRIVATE_TOKEN_CANARY", "userId": "PRIVATE_USER_CANARY",
               "sn": "PRIVATE_SERIAL_CANARY", "url": "https://example.invalid/PRIVATE_URL_CANARY",
               "params": {"PRIVATE_ADDRESS_CANARY": "PRIVATE_PARAMETER_CANARY"}}
    mutate_request(native, "private", private)
    native["resp"]["private"] = private
    native["callbackReq"]["private"] = private
    output = parse(native).model_dump_json(exclude={"serial"})
    assert "CANARY" not in output and "https://" not in output
    assert evidence(native).vendor_result == "reported_success"


@pytest.mark.parametrize("section,key,state", [
    ("req", "sn", "scope_correlation"), ("req", "plant_id", "scope_correlation"),
    ("callbackReq", "sn", "scope_correlation"), ("resp", "requestId", "response_correlation"),
    ("callbackReq", "requestId", "callback_correlation"),
    ("callbackReq", "batchId", "callback_correlation"),
])
def test_each_exact_scope_and_identifier_comparison_can_conflict(section, key, state):
    native = history_row()
    value = "f3" * 16 if key in ("requestId", "batchId") else "fixture-foreign"
    if section == "req":
        mutate_request(native, key, value)
    else:
        native[section][key] = value
    observed = evidence(native)
    assert getattr(observed, state) == "conflict"
    assert observed.vendor_result == "unknown"


@pytest.mark.parametrize("section,key,state", [
    ("req", "sn", "scope_correlation"), ("req", "plant_id", "scope_correlation"),
    ("callbackReq", "sn", "scope_correlation"), ("resp", "requestId", "response_correlation"),
    ("callbackReq", "requestId", "callback_correlation"),
    ("callbackReq", "batchId", "callback_correlation"),
    (None, "requestId", "response_correlation"), (None, "batchId", "callback_correlation"),
])
@pytest.mark.parametrize("value", [None, True, 0, {}, "", "x" * 201])
def test_missing_or_malformed_binding_is_unavailable_without_coercion(section, key, state, value):
    native = history_row()
    if section == "req":
        mutate_request(native, key, value)
    else:
        (native[section] if section else native)[key] = value
    observed = evidence(native)
    assert getattr(observed, state) == "unavailable"
    assert observed.vendor_result == "unknown"


@pytest.mark.parametrize("key", ["requestId", "batchId"])
@pytest.mark.parametrize("value", ["a" * 31, "a" * 33, "é" * 32, "a" * 31 + " ", "a" * 31 + "/"])
def test_unreviewed_identifier_shapes_are_unknown(key, value):
    native = history_row()
    native[key] = native["callbackReq"][key] = value
    if key == "requestId":
        native["resp"][key] = value
    assert evidence(native).callback_correlation == "unavailable"
    assert evidence(native).vendor_result == "unknown"


def test_known_conflict_is_preserved_when_another_join_field_is_missing():
    native = history_row()
    native["callbackReq"].pop("batchId")
    native["callbackReq"]["requestId"] = "f3" * 16
    assert evidence(native).callback_correlation == "conflict"
    mutate_request(native, "sn", None)
    native["callbackReq"]["sn"] = "fixture-foreign"
    assert evidence(native).scope_correlation == "conflict"


@pytest.mark.parametrize("numeric", [False, True])
def test_response_identifier_is_never_invented_or_filled_from_callback(numeric):
    native = history_row(numeric=numeric)
    native["resp"].pop("requestId", None)
    observed = evidence(native)
    assert observed.response_correlation == "unavailable" and observed.callback_correlation == "matched"
    assert observed.vendor_result == ("reported_success" if numeric else "unknown")
    native["resp"]["requestId"] = None
    assert evidence(native).vendor_result == "unknown"


@pytest.mark.parametrize("section", ["req", "resp", "callbackReq"])
@pytest.mark.parametrize("value", [None, [], "not-an-object", 1, False, {}])
def test_malformed_or_empty_objects_do_not_claim_a_success(section, value):
    native = history_row()
    native[section] = value
    observed = evidence(native)
    assert observed.vendor_result == "unknown"
    if section == "callbackReq":
        assert observed.callback_observed is None


@pytest.mark.parametrize("change", ["text", "integer", "depth", "width", "nodes", "cycle", "nan"])
@pytest.mark.parametrize("section", ["req", "resp", "callbackReq"])
def test_oversized_or_malformed_nested_evidence_is_bounded_and_unknown(section, change):
    native = history_row()
    obj = json.loads(native[section]) if section == "req" else native[section]
    if change == "text":
        obj["private"] = "SECRET_CANARY" * (MAX_EVIDENCE_JSON // 10)
    elif change == "integer":
        obj["private"] = 10**100
    elif change == "depth":
        nested = {}
        obj["private"] = nested
        for _ in range(20):
            nested["child"] = {}
            nested = nested["child"]
    elif change == "width":
        obj["private"] = dict.fromkeys(range(257)) if section != "req" else [None] * 257
    elif change == "nodes":
        obj["private"] = [[None] * 200 for _ in range(20)]
    elif change == "cycle":
        if section == "req":
            native[section] = "[" * 2000 + "0" + "]" * 2000
        else:
            obj["private"] = obj
    elif change == "nan":
        obj["private"] = float("nan")
    if section == "req" and change != "cycle":
        native[section] = json.dumps(obj)
    observed = evidence(native)
    assert observed.vendor_result == "unknown"
    if section == "callbackReq":
        assert observed.callback_observed is None
    assert "SECRET_CANARY" not in observed.model_dump_json()


@pytest.mark.parametrize("nested", [False, True])
def test_duplicate_json_keys_in_request_are_rejected_even_if_values_match(nested):
    native = history_row()
    if nested:
        native["req"] = native["req"][:-1] + ', "private": {"key": 1, "key": 1}}'
    else:
        native["req"] = native["req"][:-1] + ', "sn": ' + json.dumps(SERIAL) + '}'
    observed = evidence(native)
    assert observed.scope_correlation == "unavailable" and observed.vendor_result == "unknown"


def test_duplicate_request_ids_do_not_create_unambiguous_correlated_reports():
    first = history_row()
    second = copy.deepcopy(first)
    second["batchId"] = second["callbackReq"]["batchId"] = "c4" * 16
    for entry in parse(first, second).entries:
        assert entry.callback_evidence.response_correlation == "unavailable"
        assert entry.callback_evidence.callback_correlation == "unavailable"
        assert entry.callback_evidence.vendor_result == "unknown"


def test_separate_rows_never_join_by_time_value_or_identifiers():
    first, second = history_row(), history_row()
    first.pop("callbackReq")
    second.pop("resp")
    second["requestId"] = second["callbackReq"]["requestId"] = "c4" * 16
    results = parse(first, second).entries
    assert results[0].callback_evidence.callback_observed is None
    assert results[1].callback_evidence.response_correlation == "unavailable"
    assert all(entry.callback_evidence.vendor_result == "unknown" for entry in results)


@pytest.mark.parametrize("key,value", [("deviceSn", "foreign"), ("plantId", "foreign")])
def test_callback_success_does_not_bypass_existing_row_identity_guards(key, value):
    native = history_row()
    native[key] = value
    with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
        parse(native)


@pytest.mark.parametrize("updates", [
    {"callback_observed": 1}, {"callback_observed": False}, {"callback_observed": "true"},
    {"scope_correlation": True}, {"response_correlation": "success"},
    {"callback_correlation": "failed"}, {"vendor_result": "failed"},
    {"requestId": REQUEST_ID}, {"raw": {}}, {"order_id": "fabricated"},
    {"control_eligible": True}, {"source_timestamp": "2026-10-28T00:00:00Z"},
    {"vendor_result": "reported_success"},
])
def test_shared_dto_rejects_unbounded_fields_coercions_and_inconsistent_reports(updates):
    with pytest.raises(ValidationError):
        VendorCallbackEvidence.model_validate(updates)


def test_nested_dto_is_revalidated_after_mutation_and_keeps_legacy_absence():
    entry = VendorControlHistoryEntry(callback_evidence=evidence(history_row()))
    entry.callback_evidence.callback_observed = 1
    with pytest.raises(ValidationError):
        VendorControlHistory(serial=SERIAL, page=1, total=1, entries=[entry])
    assert "callback_evidence" not in VendorControlHistoryEntry().model_dump()


def test_api_projects_only_bounded_diagnostics_and_does_not_create_orders_or_storage(local, monkeypatch):
    client, controller, adapter, _ = setup_reader(local, monkeypatch)

    async def read(serial, page):
        result = parse(history_row())
        return result.model_copy(update={"serial": serial, "page": page})

    adapter.vendor_control_history = read
    headers = login(local, "operator")
    before = list(controller.store.db.iterdump())
    response = client.post("/api/devices/sim-device/vendor-control-history", json={"page": 1}, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["entries"][0]["callback_evidence"]["vendor_result"] == "reported_success"
    assert body["control_eligible"] is False and body["source_timestamp"] is None
    assert all(private not in response.text for private in (SERIAL, PLANT, REQUEST_ID, BATCH_ID, "CANARY"))
    assert list(controller.store.db.iterdump()) == before
    assert not controller.store.commands()


@pytest.mark.parametrize("field,value", [
    ("callback_observed", 1), ("vendor_result", "failed"),
    ("response_correlation", "conflict"), ("scope_correlation", "unavailable"),
])
def test_api_revalidates_mutated_callback_evidence_after_vendor_await(local, monkeypatch, field, value):
    client, controller, adapter, _ = setup_reader(local, monkeypatch)

    async def read(serial, page):
        result = parse(history_row()).model_copy(update={"serial": serial, "page": page})
        setattr(result.entries[0].callback_evidence, field, value)
        return result

    adapter.vendor_control_history = read
    response = client.post("/api/devices/sim-device/vendor-control-history", json={"page": 1},
                           headers=login(local, "operator"))
    assert response.status_code == 409
    assert "CANARY" not in response.text and REQUEST_ID not in response.text
    assert not controller.store.commands()
