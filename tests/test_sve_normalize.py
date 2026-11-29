"""Synthetic SVE contracts only; no live sessions, payloads or customer IDs.

Auth/transport, discovery binding and plugin registration are tested by their
own owner. These cases exercise only the pure normalizers and shared DTO/point
shapes. Authored for the consolidated verification phase; not run in isolation
during implementation.
"""

import copy
import json
import math
from datetime import UTC, datetime

import pytest

from solar_fleet.adapters.deye import source_time
from solar_fleet.adapters.plugins import builtins
from solar_fleet.adapters.sve_normalize import (
    normalize_device,
    normalize_latest,
    normalize_station,
    normalize_timestamp,
)
from solar_fleet.integration import DeviceReport
from solar_fleet.telemetry import normalize_points

SERIAL = "SIMULATOR-SVE-ONLY"
CLOCK = "2030-01-02 10:15:30"
ZONE = "+7.0"
INSTANT = datetime(2030, 1, 2, 3, 15, 30, tzinfo=UTC)


def readings(result):
    return {point["key"]: point for point in result["dataList"]}


def metadata(result, source="InverterDetail"):
    return result["nativeMetadata"]["sources"][source]


def test_station_directory_uses_plant_identity_and_name_only():
    row = {"AutoID": 0, "GoodsTypeName": "Trạm giả lập / محطة اختبار", "CurrPac": 123,
           "GoodsName": "Wrong device name", "view": "Wrong alternate name"}
    assert normalize_station(row, source_timezone=ZONE) == {
        "id": 0, "name": "Trạm giả lập / محطة اختبار", "regionTimezone": "UTC+07:00",
    }
    assert normalize_station({"AutoID": "SIMULATOR-PLANT"}) == {
        "id": "SIMULATOR-PLANT", "name": "SIMULATOR-PLANT", "regionTimezone": None,
    }


@pytest.mark.parametrize("identity", [None, True, False, 0.5, float("nan"), "", " ", " padded", {}, []])
def test_station_identity_rejects_malformed_values(identity):
    with pytest.raises(ValueError, match="^sve_invalid_station_identity$"):
        normalize_station({"AutoID": identity})


def test_device_directory_retains_model_product_name_and_original_status():
    row = {"AutoID": "SIMULATOR-INTERNAL", "GoodsID": SERIAL, "GoodsName": "Synthetic inverter",
           "ModelName": "SIMULATOR MODEL", "Light": 1, "DataTime": CLOCK, "Timezone": ZONE,
           "ModelType": "2", "isHybrid": True, "InvRealTimeInfo": "SYNTHETIC-UNRETAINED"}
    assert normalize_device(row) == {
        "deviceSn": SERIAL, "deviceType": "INVERTER", "model": "SIMULATOR MODEL",
        "connectStatus": 1, "collectionTime": INSTANT.timestamp(), "productId": "2",
        "reportedName": "Synthetic inverter",
    }
    result = normalize_device({"GoodsID": SERIAL, "Light": 0, "ModelType": 0})
    assert result["connectStatus"] == 0 and result["productId"] == 0
    assert result["collectionTime"] is None and result["model"] is None


@pytest.mark.parametrize("identity", [None, True, False, 0, 12345, "", " ", " padded", {}, []])
def test_serial_is_never_inferred_coerced_or_trimmed(identity):
    with pytest.raises(ValueError, match="^sve_invalid_device_identity$"):
        normalize_device({"GoodsID": identity})
    with pytest.raises(ValueError, match="^sve_invalid_device_identity$"):
        normalize_latest(identity)


@pytest.mark.parametrize("value,expected", [(None, None), (False, None), (True, None),
                                          (1.0, None), ("1", 1), ("0", 0), (9, 9),
                                          ("unknown", None), ("-1", None), (-1, None), (1000, None)])
def test_connectivity_enum_does_not_guess_boolean_or_operating_status(value, expected):
    row = {"GoodsID": SERIAL, "Light": value, "Operatingstatus": 1}
    assert normalize_device(row)["connectStatus"] == expected
    assert normalize_latest(SERIAL, detail=row)["deviceState"] == expected
    assert normalize_device({"GoodsID": SERIAL, "Operatingstatus": 1})["connectStatus"] is None


@pytest.mark.parametrize(
    "clock,zone,expected",
    [
        (CLOCK, ZONE, INSTANT),
        (CLOCK, "UTC+07:00", INSTANT),
        (CLOCK, "+07:00", INSTANT),
        (CLOCK, "Asia/Ho_Chi_Minh", INSTANT),
        ("2030-01-02T03:15:30Z", None, INSTANT),
        ("2030-01-02T10:15:30+07:00", "invalid/zone", INSTANT),
        ("2030-01-02T09:00:30+05:45", None, INSTANT),
        ("2030-01-02T09:00:30", "+5.75", INSTANT),
        ("2030-01-01T23:45:30", "-3.5", INSTANT),
        (CLOCK, None, None),
        (CLOCK, "5", None),  # A timezone catalogue ID is not an offset.
        (CLOCK, 7, None),
        (CLOCK, False, None),
        (CLOCK, "+14.01", None),
        (CLOCK, "+7.001", None),
        (CLOCK, "+7.000000000000000000000000000000000001", None),
        (CLOCK, "UTC+07:99", None),
        (CLOCK, "+07:99", None),
        (CLOCK, "invalid/zone", None),
        (CLOCK, "localtime", None),
        ("2030-01-02T10:15:30+14:01", None, None),
        ("2030-01-02T10:15:30+12:99", None, None),
        ("2030-01-02", ZONE, None),
        ("2030-01-02T10:15", ZONE, None),
        ("2030-02-30T10:15:30", ZONE, None),
        ("2030-01-02T10:15:60", ZONE, None),
        ("1970-01-01T00:00:00Z", None, None),
        ("1969-12-31T23:59:59Z", None, None),
        (0, ZONE, None),
        (1_234_567_890, ZONE, None),
        (1_234_567_890_000, ZONE, None),
        (float("nan"), ZONE, None),
        (True, ZONE, None),
        (None, ZONE, None),
        ({}, ZONE, None),
        ("2026-10-25T02:30:00", "Europe/Amsterdam", None),
        ("2026-03-29T02:30:00", "Europe/Amsterdam", None),
    ],
)
def test_timestamp_units_zones_and_dst_are_explicit(clock, zone, expected):
    result = normalize_timestamp(clock, source_timezone=zone)
    assert result == (expected.timestamp() if expected is not None else None)


def test_device_zone_is_not_repaired_from_fallback_or_machine_clock():
    row = {"GoodsID": SERIAL, "DataTime": CLOCK, "Timezone": None}
    assert normalize_device(row, source_timezone=ZONE)["collectionTime"] is None
    row["Timezone"] = "invalid/zone"
    assert normalize_device(row, source_timezone=ZONE)["collectionTime"] is None
    del row["Timezone"]
    assert normalize_device(row, source_timezone=ZONE)["collectionTime"] == INSTANT.timestamp()


def test_detail_wh_is_converted_only_in_report_and_not_confused_with_ac_output():
    row = {"GoodsID": SERIAL, "DataTime": CLOCK, "Light": 1,
           "CurrPac": "-1234.5", "EToday": "0", "ETotal": "45.25", "Htotal": "0"}
    result = normalize_latest(SERIAL, detail=row, source_timezone=ZONE)
    assert result["collectionTime"] == INSTANT.timestamp()
    assert readings(result) == {
        "InverterDetail.CurrPac": {"key": "InverterDetail.CurrPac", "value": -1234.5, "unit": "W"},
        "InverterDetail.EToday": {"key": "InverterDetail.EToday", "value": 0.0, "unit": "Wh"},
        "InverterDetail.ETotal": {"key": "InverterDetail.ETotal", "value": 45.25, "unit": "Wh"},
        "InverterDetail.Htotal": {"key": "InverterDetail.Htotal", "value": 0.0, "unit": "Hrs"},
    }
    report = DeviceReport.model_validate(result["reported"])
    assert report.periods["today"].generation_kwh == 0
    assert report.periods["total"].generation_kwh == 0.04525 and report.counters_available
    assert report.ac_kw is None and report.rated_kw is None and report.battery_power_kw is None
    assert report.source_clock == CLOCK and report.serial == SERIAL


def test_flow_preserves_both_batteries_signed_powers_and_unknown_units():
    row = {"TotalDCpower": "0", "Pbat": "-250", "Pbat2": "125", "SOC": "0", "SOC2": "100",
           "gridCurrpac": "-400", "epsCurrpac": "0", "loadCurrpac": "700", "genCurrpac": "-12",
           "coupleCurrpac": "+0", "Mode": "0080", "display": "03", "volt": "51.2", "genVac": "0"}
    result = normalize_latest(SERIAL, flow=row, source_timezone=ZONE)
    points = readings(result)
    for field, value in (("Pbat", -250), ("Pbat2", 125), ("gridCurrpac", -400), ("genCurrpac", -12)):
        assert points[f"getHybridFlowgraph.{field}"]["value"] == value
        assert points[f"getHybridFlowgraph.{field}"]["unit"] == "W"
    assert points["getHybridFlowgraph.SOC"]["value"] == 0
    assert points["getHybridFlowgraph.SOC2"]["unit"] == "%"
    assert points["getHybridFlowgraph.volt"] == {"key": "getHybridFlowgraph.volt", "value": 51.2, "unit": None}
    assert points["getHybridFlowgraph.genVac"]["unit"] is None
    assert metadata(result, "getHybridFlowgraph")["fields"]["Mode"] == "0080"
    assert result["collectionTime"] is None and "reported" not in result
    assert not any("import" in key or "export" in key or "charge" in key for key in points)


@pytest.mark.parametrize("value,watts", [("0", 0), ("412.5", 412.5), ("-1", None), ("--", None)])
def test_undated_pv_input_is_display_only(value, watts):
    result = normalize_latest(SERIAL, info={"TotalDCpower": value}, source_timezone=ZONE)
    assert result["collectionTime"] is None
    if watts is None:
        assert "reported" not in result
    else:
        report = DeviceReport.model_validate(result["reported"])
        assert report.received_pv_input_w == watts
        assert report.source_clock is None and report.pv_dc_kw is None and report.ac_kw is None


def test_information_arrays_keep_source_units_indices_missing_values_and_signs():
    row = {"DataTime": CLOCK, "Tntc": "0", "EToday": "1.25", "Peackpower": "6000",
           "ACDCInfo": {"Vdc": ["0", "350.5"], "Idc": ["0", None],
                        "Pdc": ["0", "1.25"], "Pac": ["-250"]},
           "gridVac": ["230", None, "0"], "gridCurrpac": ["-1000", "0", "250"],
           "gridFac": "50", "capacity": "0", "BMS_temp": "-30", "SOC": "0", "SOH": "100"}
    result = normalize_latest(SERIAL, info=row, source_timezone=ZONE)
    points = readings(result)
    prefix = "InverterDetailInfoNewone."
    assert points[prefix + "ACDCInfo.Pdc[1]"]["unit"] == "kW"
    assert points[prefix + "ACDCInfo.Pdc[1]"]["value"] == 1.25
    assert points[prefix + "ACDCInfo.Pac[0]"]["unit"] == "W"
    assert points[prefix + "gridCurrpac[0]"]["value"] == -1000
    assert points[prefix + "gridVac[1]"]["value"] is None
    assert points[prefix + "gridVac[2]"]["value"] == 0
    assert points[prefix + "gridFac"]["unit"] == "Hz"
    assert points[prefix + "capacity"]["unit"] == "Ah"
    assert points[prefix + "BMS_temp"] == {
        "key": prefix + "BMS_temp", "value": None, "unit": "°C", "sourceValue": "-30",
    }
    assert metadata(result, "InverterDetailInfoNewone")["readingValidity"][prefix + "BMS_temp"] == "SOURCE_UNAVAILABLE"
    report = DeviceReport.model_validate(result["reported"])
    assert report.temperature_c == 0 and report.periods["today"].generation_kwh == 1.25
    assert report.rated_kw is None and report.ac_kw is None and report.battery_soc_pct is None


@pytest.mark.parametrize("value", [None, "", " ", "-", "--", "—", True, False, [], {},
                                   "null", "NaN", "Infinity", "-Inf", "1,234.5", "1.234,5",
                                   "10 W", "0x10", "١٢", "1_000", "1e999", "1e-999", "9" * 200,
                                   "1e-9999999999999999999999999999999999999999999999999999999999999999",
                                   float("nan"), float("inf"), float("-inf"), 10 ** 1000])
def test_invalid_and_nonfinite_measurements_are_unknown_never_zero(value):
    result = normalize_latest(SERIAL, detail={"CurrPac": value})
    assert result["dataList"] == [{"key": "InverterDetail.CurrPac", "value": None, "unit": "W"}]
    assert metadata(result)["readingValidity"]["InverterDetail.CurrPac"] != "VALID"
    assert "reported" not in result
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize("value,expected", [(0, 0.0), (0.0, 0.0), ("0", 0.0), ("+0.00", 0.0),
                                           ("-12.25", -12.25), ("1.2e3", 1200.0), (" .5 ", 0.5)])
def test_numeric_parsing_preserves_valid_zero_and_signed_native_readings(value, expected):
    result = normalize_latest(SERIAL, detail={"CurrPac": value})
    assert result["dataList"][0]["value"] == expected
    assert metadata(result)["readingValidity"]["InverterDetail.CurrPac"] == "VALID"


def test_negative_zero_and_negative_counters_are_not_rectified():
    result = normalize_latest(SERIAL, detail={"CurrPac": "-0", "EToday": "-1", "DataTime": CLOCK},
                              source_timezone=ZONE)
    assert math.copysign(1, result["dataList"][0]["value"]) == -1
    assert readings(result)["InverterDetail.EToday"]["value"] == -1
    assert "reported" not in result


@pytest.mark.parametrize("value", [{"unknown": 1}, "230", None, ["1"] * 65])
def test_malformed_information_array_does_not_invent_phase_values(value):
    result = normalize_latest(SERIAL, info={"gridVac": value})
    assert result["dataList"] == [{"key": "InverterDetailInfoNewone.gridVac", "value": None, "unit": "V"}]
    assert metadata(result, "InverterDetailInfoNewone")["readingValidity"]["InverterDetailInfoNewone.gridVac"] == "INVALID"


def test_malformed_nested_array_and_empty_channels_do_not_gain_zeroes():
    result = normalize_latest(SERIAL, info={"gridVac": [], "ACDCInfo": {"Pdc": [["1"], "2"]}})
    assert "InverterDetailInfoNewone.gridVac" not in readings(result)
    assert readings(result)["InverterDetailInfoNewone.ACDCInfo.Pdc[0]"]["value"] is None
    assert readings(result)["InverterDetailInfoNewone.ACDCInfo.Pdc[1]"]["value"] == 2
    result = normalize_latest(SERIAL, info={"ACDCInfo": "invalid"})
    assert result["dataList"] == []
    assert metadata(result, "InverterDetailInfoNewone")["readingValidity"]["InverterDetailInfoNewone.ACDCInfo"] == "INVALID"


@pytest.mark.parametrize("second_clock", [None, "bad clock", "2030-01-02 10:20:30"])
def test_conflicting_or_invalid_source_clock_is_not_masked(second_clock):
    result = normalize_latest(SERIAL, detail={"DataTime": CLOCK, "EToday": "0"},
                              info={"DataTime": second_clock, "Tntc": "20"}, source_timezone=ZONE)
    assert result["collectionTime"] is None
    assert metadata(result)["sourceClock"] == CLOCK
    assert metadata(result)["collectionTime"] == INSTANT.timestamp()
    assert metadata(result, "InverterDetailInfoNewone")["sourceClock"] == second_clock
    report = DeviceReport.model_validate(result["reported"])
    assert report.periods["today"].generation_kwh == 0
    assert report.temperature_c is None


def test_clockless_flow_cannot_borrow_detail_time_or_connectivity():
    result = normalize_latest(SERIAL, detail={"DataTime": CLOCK, "Light": 1, "CurrPac": "0"},
                              flow={"Pbat": "-5", "Operatingstatus": 4}, source_timezone=ZONE)
    assert result["collectionTime"] is None and result["deviceState"] == 1
    assert metadata(result, "getHybridFlowgraph")["collectionTime"] is None
    assert metadata(result)["collectionTime"] == INSTANT.timestamp()


def test_same_instant_with_different_source_offsets_can_share_timestamp():
    result = normalize_latest(SERIAL, detail={"DataTime": CLOCK, "EToday": "0"},
                              info={"DataTime": "2030-01-02T03:15:30Z", "Tntc": "0"}, source_timezone=ZONE)
    assert result["collectionTime"] == INSTANT.timestamp()
    assert result["reported"]["temperature_c"] == 0
    assert result["reported"]["source_clock"] == CLOCK


def test_same_clock_disagreement_does_not_choose_a_canonical_energy_value():
    result = normalize_latest(SERIAL, detail={"DataTime": CLOCK, "EToday": "1"},
                              info={"DataTime": CLOCK, "EToday": "2", "Tntc": "0"}, source_timezone=ZONE)
    report = DeviceReport.model_validate(result["reported"])
    assert report.periods == {} and not report.counters_available and report.temperature_c == 0
    assert readings(result)["InverterDetail.EToday"]["value"] == 1
    assert readings(result)["InverterDetailInfoNewone.EToday"]["value"] == 2


@pytest.mark.parametrize("unusable", [None, "--", "NaN", -1, True, []])
def test_unusable_counter_does_not_mask_valid_sibling_at_same_instant(unusable):
    result = normalize_latest(
        SERIAL, detail={"DataTime": CLOCK, "EToday": "0", "ETotal": unusable},
        info={"DataTime": CLOCK, "EToday": unusable, "ETotal": "2.5"}, source_timezone=ZONE,
    )
    report = DeviceReport.model_validate(result["reported"])
    assert report.periods["today"].generation_kwh == 0
    assert report.periods["total"].generation_kwh == 2.5
    assert report.source_clock == CLOCK


def test_zero_clock_and_missing_timezone_remain_visible_and_unclocked():
    result = normalize_latest(SERIAL, detail={"DataTime": 0, "EToday": "0"}, source_timezone=ZONE)
    assert result["collectionTime"] is None and "reported" not in result
    assert metadata(result)["sourceClockValue"] == 0
    result = normalize_latest(SERIAL, detail={"DataTime": CLOCK, "EToday": "0"})
    assert result["collectionTime"] is None and "reported" not in result
    assert metadata(result)["sourceClock"] == CLOCK and metadata(result)["sourceTimezone"] is None


@pytest.mark.parametrize("source", ["detail", "info", "flow"])
def test_supplied_endpoint_identity_must_match_authorized_serial(source):
    with pytest.raises(ValueError, match="^sve_device_identity_mismatch$"):
        normalize_latest(SERIAL, **{source: {"GoodsID": "SIMULATOR-OTHER", "CurrPac": 1}})
    with pytest.raises(ValueError, match="^sve_invalid_device_identity$"):
        normalize_latest(SERIAL, **{source: {"GoodsID": None}})


@pytest.mark.parametrize("row", [[], "invalid", 0, True])
def test_malformed_rows_fail_without_echoing_payload(row):
    for operation in (normalize_station, normalize_device):
        with pytest.raises(ValueError, match="^sve_invalid_row$"):
            operation(row)
    for source in ("detail", "info", "flow"):
        with pytest.raises(ValueError, match="^sve_invalid_row$"):
            normalize_latest(SERIAL, **{source: row})


def test_no_payload_pass_through_mutation_or_retained_reference():
    row = {"GoodsID": SERIAL, "DataTime": CLOCK, "CurrPac": "0", "MDSPVersion": "SIMULATOR-FW",
           "InvRealTimeInfo": "SYNTHETIC-DO-NOT-RETAIN", "token": "SYNTHETIC-DO-NOT-RETAIN",
           "unknownW": "25", "data": {"unreviewed": "SYNTHETIC-DO-NOT-RETAIN"},
           "ACDCInfo": {"Pdc": ["1.25"]}}
    original = copy.deepcopy(row)
    result = normalize_latest(SERIAL, detail=row, info=row, source_timezone=ZONE)
    assert row == original
    assert "SYNTHETIC-DO-NOT-RETAIN" not in json.dumps(result)
    assert not any("unknownW" in key for key in readings(result))
    assert metadata(result)["fields"]["MDSPVersion"] == "SIMULATOR-FW"
    row["ACDCInfo"]["Pdc"][0] = "999"
    assert readings(result)["InverterDetailInfoNewone.ACDCInfo.Pdc[0]"]["value"] == 1.25


def test_shared_controller_point_shape_remains_native_unverified():
    result = normalize_latest(SERIAL, detail={"DataTime": CLOCK, "CurrPac": "-150", "EToday": "0"},
                              source_timezone=ZONE)
    timestamp = source_time(result["collectionTime"])
    assert timestamp == INSTANT
    samples = normalize_points("SIMULATOR-DEVICE", "SIMULATOR-BINDING", result["dataList"], timestamp,
                               namespace="sve", evidence_ids=["SIMULATOR_TEST_ONLY"])
    assert {sample.metric for sample in samples} == {"sve.InverterDetail.CurrPac", "sve.InverterDetail.EToday"}
    assert all(sample.quality != "GOOD" for sample in samples)
    assert samples[0].value == -150 and samples[0].unit == "W"
    assert samples[1].value == 0 and samples[1].unit == "Wh"


def test_empty_and_partial_results_have_no_fabricated_readings_or_clocks():
    result = normalize_latest(SERIAL)
    assert result == {"deviceSn": SERIAL, "deviceState": None, "collectionTime": None,
                      "dataList": [], "nativeMetadata": {"sources": {}}}
    assert normalize_latest(SERIAL, detail={}, info={}, flow={}) == result
    result = normalize_latest(SERIAL, info={"Operatingstatus": 1})
    assert result["deviceState"] is None and result["dataList"] == [] and "reported" not in result


def test_detail_wh_matches_info_kwh_without_false_counter_conflict():
    result = normalize_latest(SERIAL, detail={"DataTime": CLOCK, "EToday": "1250", "ETotal": "2045000"},
                              info={"DataTime": CLOCK, "EToday": "1.25", "ETotal": "2045"},
                              source_timezone=ZONE)
    assert result["reported"]["periods"]["today"]["generation_kwh"] == 1.25
    assert result["reported"]["periods"]["total"]["generation_kwh"] == 2045
    assert readings(result)["InverterDetail.ETotal"]["value"] == 2045000
    assert readings(result)["InverterDetail.ETotal"]["unit"] == "Wh"


def test_hybrid_pv_fields_are_bounded_native_channels_without_borrowing_clock():
    from solar_fleet.adapters.sve import present_native
    result = present_native(normalize_latest(SERIAL, detail={"DataTime": CLOCK, "EToday": "0"},
        info={"data": {"Vdc": ["0", "310"], "Idc": [None, "0.5"], "Pdc": ["0", "0.155"],
                       "token": "SYNTHETIC-PRIVATE"}, "Tntc": "0", "EFDay": "2", "bms2ChargeCurLimit": "0"},
        source_timezone=ZONE))
    assert result["collectionTime"] is None
    assert metadata(result, "InverterDetailInfoNewone")["collectionTime"] is None
    assert result["reported"].get("temperature_c") is None
    assert "SYNTHETIC-PRIVATE" not in json.dumps(result)
    points = readings(result)
    assert points["InverterDetailInfoNewone.data.Pdc[1]"]["value"] == 0.155
    assert points["InverterDetailInfoNewone.data.Pdc[1]"]["channel"] == "MPPT-2"
    assert points["InverterDetailInfoNewone.data.Pdc[1]"]["unit"] == "kW"
    assert points["InverterDetailInfoNewone.EFDay"]["title"] == "import_energy_today"
    assert points["InverterDetailInfoNewone.EFDay"]["group"] == "grid_parameters"
    assert points["InverterDetailInfoNewone.bms2ChargeCurLimit"]["channel"] == "BATTERY-2"


def test_information_ports_preserve_phase_completeness_zero_and_battery_identity():
    result = normalize_latest(SERIAL, info={"loadCurrpac": [0, "105.3"], "epsCurrpac": [None, 42],
        "gridCurrpac": [-88], "connectType": "3", "SOC": 0, "SOC2": 65, "toPbat": 230, "fromPbat": 0})
    assert result["reported"]["received_ports"] == {
        "load_w": 105.3, "grid_magnitude_w": 88, "battery1_soc": 0, "battery2_soc": 65,
        "battery1_charge_w": 230, "battery1_discharge_w": 0,
    }
    assert result["collectionTime"] is None


@pytest.mark.parametrize(("connect_type", "ports"), [
    (None, {"battery1_soc": 44}), (True, {"battery1_soc": 44}), (99, {"battery1_soc": 44}),
    (1, {"battery1_soc": 44}), ("2", {"battery2_soc": 0}), (3, {"battery1_soc": 44, "battery2_soc": 0}),
])
def test_secondary_battery_summary_requires_source_display_type(connect_type, ports):
    result = normalize_latest(SERIAL, info={"connectType": connect_type, "SOC": 44, "SOC2": "0"})
    assert result["reported"]["received_ports"] == ports
    assert result["reported"].get("electrical") is None
    assert readings(result)["InverterDetailInfoNewone.SOC2"]["value"] == 0


@pytest.mark.parametrize("soc", [None, "--", True, {}, "-1", "100.01", "NaN"])
def test_invalid_secondary_battery_soc_does_not_mask_independent_fields(soc):
    result = normalize_latest(SERIAL, info={"connectType": 2, "SOC": 82, "SOC2": soc,
                                           "volt2": "51.2", "SOH2": "100.01", "BMS_temp2": "-28.1"})
    assert result["reported"].get("received_ports") is None
    electrical = DeviceReport.model_validate(result["reported"]).electrical
    assert electrical.model_dump(exclude_none=True, exclude_defaults=True) == {
        "battery2": {"voltage_v": 51.2},
    }
    assert result["collectionTime"] is None


def test_inverter_electrical_uses_information_fields_and_keeps_battery_boundaries():
    result = normalize_latest(SERIAL, info={
        "connectType": 3, "TotalDCpower": "0", "gridFac": "49.9", "gridCurrpac": [-160],
        "rawl1": -150, "loadCurrpac": [30], "brand": "Lead-Acid battery",
        "volt": "52.3", "BMS_temp": "-28", "SOH": 60,
        "volt2": "-1", "BMS_temp2": "0", "SOH2": "0", "SOC2": 25,
        "toPbat2": 200, "fromPbat2": 0,
    }, flow={"SOC2": 100, "gridCurrpac": 500, "Pbat2": 200})
    report = result["reported"]
    assert report["electrical"] == {
        "solar_w": 0, "grid_frequency_hz": 49.9,
        "grid_phases": {"L1": {"reported_power_w": -160}},
        "battery": {"voltage_v": 52.3, "temperature_c": -28},
        "battery2": {"bms_soh_pct": 0, "temperature_c": 0},
    }
    assert report["received_ports"] == {"load_w": 30, "grid_magnitude_w": 160, "battery2_soc": 25}
    assert report.get("source_clock") is None
    assert report.get("battery_soc_pct") is None and report.get("battery_power_kw") is None
    assert readings(result)["InverterDetailInfoNewone.rawl1"]["value"] == -150


def test_inverter_grid_phases_keep_independent_values_at_their_source_indices():
    result = normalize_latest(SERIAL, info={
        "gridVac": [228, None, 0], "gridIac": [0, 1, 2, 3], "gridCurrpac": ["-15", None, "0"],
        "rawl1": 50, "rawl2": -75, "ACDCInfo": {"Vac": [230, 231, 232]},
    })
    report = result["reported"]
    assert report["electrical"] == {"grid_phases": {
        "L1": {"voltage_v": 228, "reported_power_w": -15},
        "L3": {"voltage_v": 0, "reported_power_w": 0},
    }}
    assert report.get("received_ports") is None
    assert report.get("source_clock") is None


def test_inverter_grid_phase_order_and_current_survive_missing_sibling_values():
    result = normalize_latest(SERIAL, info={
        "gridVac": [None, None, 0], "gridIac": [0, None, "-1.1"], "gridCurrpac": [None, -15, 0],
    })
    phases = result["reported"]["electrical"]["grid_phases"]
    assert list(phases) == ["L1", "L2", "L3"]
    assert phases == {
        "L1": {"current_a": 0}, "L2": {"reported_power_w": -15},
        "L3": {"voltage_v": 0, "current_a": -1.1, "reported_power_w": 0},
    }


def test_ct_ac_and_bms_readings_are_allowlisted_and_malformed_values_stay_unknown():
    result = normalize_latest(SERIAL, info={
        "rawl1": float("inf"), "rawl2": [22], "pccPower": 550,
        "BMS_Status": True, "BMS_Status2": "65536", "BMS_version": "--", "BMS_version2": {"v": "1.2"},
        "ACDCInfo": {"Vac": [0, 1, 2, 3], "Iac": [None, "1"]},
        "data": {"Vac": [228], "Iac": [2], "cellVoltage": [3.3]}, "cellVoltage": [3.3],
    })
    source = "InverterDetailInfoNewone"
    points = readings(result)
    validity = metadata(result, source)["readingValidity"]
    for field in ("rawl1", "rawl2", "BMS_Status", "BMS_Status2", "BMS_version", "BMS_version2", "ACDCInfo.Vac"):
        assert points[f"{source}.{field}"]["value"] is None
        assert validity[f"{source}.{field}"] != "VALID"
    assert points[f"{source}.ACDCInfo.Iac[0]"]["value"] is None
    assert points[f"{source}.ACDCInfo.Iac[1]"]["value"] == 1
    assert "reported" not in result and result["collectionTime"] is None
    assert not any(key.endswith(("rawl3", "pccPower", "cellVoltage", "Vac[3]")) or ".data." in key for key in points)
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize(("available", "unavailable"), [
    ("BMS_temp", "BMS_temp2"),
    ("BMS_temp2", "BMS_temp"),
])
def test_sve_keeps_each_measurement_endpoint_clock_without_promoting_telemetry(available, unavailable):
    result = normalize_latest(
        SERIAL, detail={"DataTime": CLOCK, "CurrPac": 10},
        info={"DataTime": "2030-01-02 10:17:30", "SOC": 40, available: -28, unavailable: "-28.1"},
        flow={"loadCurrpac": 12}, source_timezone=ZONE,
    )
    source = "InverterDetailInfoNewone"
    unavailable_key = f"{source}.{unavailable}"
    plugin = builtins().require("SVE")
    observation = plugin.measurement(result)
    assert observation.timestamp is None
    samples = normalize_points("SIMULATOR-DEVICE", "SIMULATOR-BINDING", observation.points,
                               observation.timestamp, point_timestamps=observation.point_timestamps, namespace="sve")
    rows = {row.metric: row for row in samples}
    assert rows["sve.InverterDetail.CurrPac"].source_timestamp == INSTANT
    assert rows[f"sve.{source}.{available}"].value == -28
    assert rows[f"sve.{source}.{available}"].source_timestamp == INSTANT.replace(minute=17)
    assert rows[f"sve.{unavailable_key}"].value is None
    assert rows[f"sve.{unavailable_key}"].source_timestamp == INSTANT.replace(minute=17)
    assert readings(result)[unavailable_key]["sourceValue"] == "-28.1"
    assert metadata(result, source)["readingValidity"][unavailable_key] == "SOURCE_UNAVAILABLE"
    assert rows["sve.getHybridFlowgraph.loadCurrpac"].source_timestamp is None
    assert all(row.quality != "GOOD" for row in samples)
    assert builtins().require("Deye").measurement(result).point_timestamps is None
