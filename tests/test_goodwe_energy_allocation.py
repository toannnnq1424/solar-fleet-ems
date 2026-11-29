"""Synthetic public-client wire examples only; no account, network or equipment."""

import pytest
from pydantic import ValidationError

from solar_fleet.goodwe_energy_allocation import (
    EnergyAllocation,
    EnergyAllocationEdge,
    advertised_allocation_items,
    parse_energy_allocation,
)

ITEMS = ["proPvStats", "proDischarStats", "proPurchaseStats", "proThirdStats",
         "proDieselStats", "proCharStats", "proConsumStats", "proGridStats"]


def test_explicit_sparse_edges_are_kwh_and_neutral_with_zero_preserved():
    data = {"links": {"proPvStats:proCharStats": "1250.125",
                      "proDischarStats:proConsumStats": 30,
                      "proPurchaseStats:proCharStats": 0,
                      "proThirdStats:proGridStats": "2.5e2",
                      "proDieselStats:proConsumStats": 70},
            "proPvStats": 999999, "proConsumStats": 999999}
    result = parse_energy_allocation(data, items=ITEMS)
    assert result.status == "REPORTED"
    assert [(e.source, e.target, e.energy_kwh) for e in result.edges] == [
        ("solar", "battery", 1250.125), ("battery", "load", 30.0), ("grid", "battery", 0.0),
        ("third_party", "grid", 250.0), ("generator", "load", 70.0)]
    assert not any(e.source == "solar" and e.target == "load" for e in result.edges)
    assert EnergyAllocation.model_validate_json(result.model_dump_json()) == result


@pytest.mark.parametrize("payload,status", [
    (None, "UNAVAILABLE"), ({}, "UNAVAILABLE"), ({"links": None}, "UNAVAILABLE"),
    ({"links": {}}, "EMPTY"), ({"links": []}, "INVALID"), ([], "INVALID"),
    ({"data": {"links": {}}}, "UNAVAILABLE"),
    ({"proPvStats": 100, "proCharStats": 20, "proConsumStats": 80}, "UNAVAILABLE"),
])
def test_absence_empty_and_invalid_do_not_fabricate_edges(payload, status):
    result = parse_energy_allocation(payload, items=ITEMS)
    assert result.status == status and result.edges == ()


@pytest.mark.parametrize("value", [True, False, None, -1, "-0.1", "", " ", "1_000", "0x10",
                                    "NaN", "Infinity", float("inf"), float("nan"), {}, [],
                                    "1e999", "1" * 101, 10 ** 1000])
def test_invalid_edge_rejects_whole_result_instead_of_partial_or_absolute_value(value):
    result = parse_energy_allocation({"links": {
        "proPvStats:proConsumStats": 10, "proPurchaseStats:proConsumStats": value}}, items=ITEMS)
    assert result.status == "INVALID" and result.edges == ()


@pytest.mark.parametrize("key", ["proPvStats", "proPvStats:proConsumStats:extra", 2,
                                  "unknown:proConsumStats", "proConsumStats:proPvStats",
                                  "proPvStats:unknown", "proPvStats :proConsumStats"])
def test_only_explicit_known_directional_wire_keys_are_accepted(key):
    result = parse_energy_allocation({"links": {key: 5}}, items=ITEMS)
    assert result.status == "INVALID" and not result.edges


def test_advertisement_is_allowlisted_and_required_for_both_ends():
    metadata = {"chartMap": {"generate_flow_snaki":
                            "proConsumStats,proPvStats,futureNode,proPvStats"}}
    items = advertised_allocation_items(metadata)
    assert items == ["proPvStats", "proConsumStats"]
    assert parse_energy_allocation({"links": {"proPvStats:proConsumStats": 0}},
                                   items=items).status == "REPORTED"
    assert parse_energy_allocation({"links": {"proPurchaseStats:proConsumStats": 1}},
                                   items=items).status == "INVALID"
    assert parse_energy_allocation({"links": {"proPvStats:proConsumStats": 1}},
                                   items=[]).status == "UNAVAILABLE"


@pytest.mark.parametrize("metadata", [None, [], {}, {"chartMap": []},
    {"chartMap": {"generate_flow_column": ",".join(ITEMS)}},
    *({"chartMap": {"generate_flow_snaki": value}} for value in
      [None, [], True, "", "proPvStats", "proConsumStats", "x" * 2001])])
def test_missing_or_unusable_advertisement_never_defaults_to_all_nodes(metadata):
    assert advertised_allocation_items(metadata) == []


@pytest.mark.parametrize("items", ["proPvStats", [True], [[]], ["unknown"], ITEMS + [ITEMS[0]],
                                   ["proPvStats", "proPvStats", "proConsumStats"]])
def test_invalid_request_items_fail_closed(items):
    assert parse_energy_allocation({"links": {}}, items=items).status == "INVALID"


def test_neutral_model_rejects_duplicate_edges_and_status_mismatch():
    edge = EnergyAllocationEdge(source="solar", target="load", energy_kwh=1.0)
    for status, edges in [("REPORTED", ()), ("EMPTY", (edge,)), ("INVALID", (edge,)),
                          ("UNAVAILABLE", (edge,)), ("REPORTED", (edge, edge))]:
        with pytest.raises(ValidationError):
            EnergyAllocation(status=status, edges=edges)


@pytest.mark.parametrize("value", [True, "1.0", -1, float("inf"), float("nan")])
def test_persisted_neutral_edge_does_not_bypass_numeric_validation(value):
    with pytest.raises(ValidationError):
        EnergyAllocationEdge(source="solar", target="load", energy_kwh=value)
