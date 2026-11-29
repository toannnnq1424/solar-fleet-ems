"""Read-only firmware matrix evidence from synthetic, site-scoped records."""

from datetime import timedelta

import pytest
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.controller import entity_id
from solar_fleet.device_information import DeviceInformation, FirmwareObservation
from solar_fleet.domain import utcnow

MATRIX = "/api/fleet/firmware-matrix"
LOGGER_MANUAL = "GOODWE_SEC3000C_MANUAL_20261128"
LOGGER_PROTOCOL = "GOODWE_SEC3000C_MODBUS_V06"
PLATFORM_MANUAL = "GOODWE_SEMSPLUS_USER_MANUAL_20261111"


def goodwe_logger(ctl, *, model=None):
    device = ctl.device("sim-device")
    identity = device.identity.model_copy(update={"vendor": "GoodWe", "model": model, "firmware": None})
    device = device.model_copy(update={"identity": identity, "type": "DATA_LOGGER"})
    ctl.store.put("device", device.id, device.model_dump(mode="json"))
    config = {"id": device.integration_id, "vendor": "GoodWe", "platform": "sems_plus", "enabled": True}
    ctl.store.put("integration", config["id"], config)
    binding_id = entity_id(config["id"], "binding", device.vendor_id)
    ctl.store.put("binding", binding_id, {
        "id": binding_id,
        "device_id": device.id,
        "site_id": device.site_id,
        "integration_id": config["id"],
        "vendor_device_sn": device.vendor_id,
        "source": "VENDOR_CLOUD",
        "telemetry_enabled": True,
    })
    return device, config


def test_matrix_uses_canonical_scoped_device_and_stored_firmware(local):
    client, ctl = local
    assert client.get(MATRIX).status_code == 401
    device = ctl.device("sim-device")
    login(local, "viewer")
    assert client.get(MATRIX, params={"site_id": "other-site"}).status_code == 403

    response = client.get(MATRIX, params={"site_id": device.site_id})
    assert response.status_code == 200
    result = response.json()
    row, = result["devices"]
    assert (row["device_id"], row["site_id"], row["vendor"], row["device_type"]) == (
        device.id, device.site_id, device.identity.vendor, device.type,
    )
    assert row["serial"] == row["device_name"] == device.vendor_id
    assert row["model"] == device.identity.model
    assert row["model_source"] == "DEVICE_IDENTITY"
    assert row["current_firmware"] == device.identity.firmware
    assert row["reported_information"] is None and row["documents"] == []
    assert row["latest_firmware"] is None and row["update_available"] is None
    assert row["ota_supported"] is False and row["last_check"] is None
    assert {"release_date", "sha256_hash"}.isdisjoint(row)
    assert result["vendors_summary"] == {"SIMULATOR": {"total": 1, "versions": ["TEST-1"]}}
    assert result["total_devices"] == 1
    assert not ctl.adapters and not ctl.store.commands()


def test_matrix_recovers_retained_identity_components_and_document_evidence(local):
    client, ctl = local
    device, _ = goodwe_logger(ctl)
    observation = DeviceInformation(
        serial=device.vendor_id, received_at=utcnow() - timedelta(days=1),
        reported_model="SEC3000C", reported_name="Bộ ghi dữ liệu mái Đông",
        reported_device_version="020304", information_read=True, firmware_read=True,
        firmware=[FirmwareObservation(number=1, version="V1.2.3"), FirmwareObservation(number=2)],
    )
    ctl.remember_information(device, observation)
    before = ctl.reported_information(device)
    login(local, "viewer")

    result = client.get(MATRIX).json()
    row, = result["devices"]
    assert row["model"] == "SEC3000C" and row["model_source"] == "VENDOR_REPORTED"
    assert row["device_name"] == "Bộ ghi dữ liệu mái Đông"
    assert row["reported_information"] == before
    assert row["reported_information"]["control_eligible"] is False
    assert row["last_check"] == before["received_at"]
    assert row["current_firmware"] is None
    assert result["vendors_summary"]["GoodWe"]["versions"] == []
    assert {doc["source_id"] for doc in row["documents"]} == {PLATFORM_MANUAL, LOGGER_MANUAL, LOGGER_PROTOCOL}
    assert all(doc["url"].startswith("https://") and set(doc["label"]) == {"vi", "en"}
               for doc in row["documents"])
    assert row["latest_firmware"] is None and row["ota_supported"] is False
    assert ctl.device(device.id) == device
    assert ctl.reported_information(device) == before
    assert not ctl.adapters and not ctl.store.commands()


@pytest.mark.parametrize("change", ["binding_aba", "wrong_serial", "future_receipt", "wrong_platform"])
def test_matrix_hides_retained_evidence_after_scope_or_receipt_changes(local, change):
    client, ctl = local
    device, config = goodwe_logger(ctl)
    ctl.remember_information(device, DeviceInformation(
        serial=device.vendor_id, information_read=True, firmware_read=True, reported_model="SEC3000C",
        firmware=[FirmwareObservation(number=1, version="V1.2.3")],
    ))
    if change == "binding_aba":
        binding, = ctl.store.list("binding")
        ctl.store.put("binding", binding["id"], {**binding, "telemetry_enabled": False})
        ctl.store.put("binding", binding["id"], binding)
    elif change == "wrong_platform":
        ctl.store.put("integration", config["id"], {**config, "platform": "sems"})
    else:
        row = ctl.store.get("device_information", device.id)
        invalid = {"wrong_serial": ("serial", "FOREIGN-SYNTHETIC"),
                   "future_receipt": ("received_at", (utcnow() + timedelta(days=1)).isoformat())}
        field, value = invalid[change]
        row["observation"][field] = value
        ctl.store.put("device_information", device.id, row)
    login(local, "viewer")

    row, = client.get(MATRIX).json()["devices"]
    assert row["reported_information"] is None and row["last_check"] is None
    assert row["model"] is None and row["model_source"] is None
    expected = set() if change == "wrong_platform" else {PLATFORM_MANUAL}
    assert {doc["source_id"] for doc in row["documents"]} == expected


def test_matrix_only_uses_matching_registered_document_sources(local, monkeypatch):
    client, ctl = local
    device, config = goodwe_logger(ctl, model="SEC3000C")
    original = ctl.registry.describe

    def mismatched_document(vendor):
        description = original(vendor)
        docs = description["documentation"]
        protocol = next(doc for doc in docs if doc.get("source_id") == LOGGER_PROTOCOL)
        return {**description, "documentation": [
            *docs,
            {**protocol, "url": "https://unverified.invalid/protocol"},
            {**protocol, "source_id": "UNREGISTERED_PROTOCOL"},
        ]}

    monkeypatch.setattr(ctl.registry, "describe", mismatched_document)
    login(local, "viewer")
    row, = client.get(MATRIX).json()["devices"]
    assert row["model_source"] == "DEVICE_IDENTITY"
    assert [(doc["source_id"], doc["kind"]) for doc in row["documents"]] == [
        (PLATFORM_MANUAL, "user_manual"), (LOGGER_MANUAL, "user_manual"), (LOGGER_PROTOCOL, "protocol"),
    ]

    wrong_type = device.model_copy(update={"type": "INVERTER"})
    ctl.store.put("device", device.id, wrong_type.model_dump(mode="json"))
    row, = client.get(MATRIX).json()["devices"]
    assert [doc["source_id"] for doc in row["documents"]] == [PLATFORM_MANUAL]

    other_identity = device.identity.model_copy(update={"model": "SEC3000"})
    other_logger = device.model_copy(update={"identity": other_identity})
    ctl.store.put("device", device.id, other_logger.model_dump(mode="json"))
    row, = client.get(MATRIX).json()["devices"]
    assert [doc["source_id"] for doc in row["documents"]] == [PLATFORM_MANUAL]

    ctl.store.put("device", device.id, device.model_dump(mode="json"))
    ctl.store.put("integration", config["id"], {**config, "platform": "sems"})
    row, = client.get(MATRIX).json()["devices"]
    assert [doc["source_id"] for doc in row["documents"]] == [LOGGER_MANUAL, LOGGER_PROTOCOL]


def test_matrix_keeps_recorded_identity_when_partial_vendor_evidence_conflicts(local):
    client, ctl = local
    device, _ = goodwe_logger(ctl, model="SEC3000C")
    identity = device.identity.model_copy(update={"firmware": "V3.0"})
    device = device.model_copy(update={"name": "Local equipment name", "identity": identity})
    ctl.store.put("device", device.id, device.model_dump(mode="json"))
    ctl.remember_information(device, DeviceInformation(
        serial=device.vendor_id, information_read=True, firmware_reason="rate_limited",
        reported_model="SEC3000", reported_name="Vendor equipment name", reported_device_version="010101",
    ))
    login(local, "viewer")

    row, = client.get(MATRIX).json()["devices"]
    assert row["device_name"] == "Local equipment name"
    assert row["model"] == "SEC3000C" and row["model_source"] == "DEVICE_IDENTITY"
    assert row["current_firmware"] == "V3.0" and row["last_check"] is None
    assert row["reported_information"]["reported_model"] == "SEC3000"
    assert row["reported_information"]["firmware_reason"] == "rate_limited"
    assert [doc["source_id"] for doc in row["documents"]] == [PLATFORM_MANUAL]
