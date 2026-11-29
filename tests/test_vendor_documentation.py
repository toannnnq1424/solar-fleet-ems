"""Local vendor documentation shares the plugin registry and site authorization."""

from test_workspaces import local as local
from test_workspaces import login


def test_documentation_is_scoped_and_platform_specific_without_vendor_reads(local):
    client, ctl = local
    path = "/api/devices/sim-device/documentation"
    assert client.get(path).status_code == 401
    login(local, "other")
    assert client.get(path).status_code in (403, 404)
    login(local, "viewer")
    device = ctl.device("sim-device")
    identity = device.identity.model_copy(update={"vendor": "GoodWe"})
    ctl.store.put("device", device.id, device.model_copy(update={"identity": identity}).model_dump(mode="json"))
    config = {"id": device.integration_id, "vendor": "GoodWe", "platform": "sems_plus"}
    ctl.store.put("integration", device.integration_id, config)
    documents = client.get(path).json()["documents"]
    manual = next(doc for doc in documents if doc["kind"] == "user_manual")
    assert manual["label"] == {"vi": "Hướng dẫn sử dụng SEMS+", "en": "SEMS+ user manual"}
    assert manual["url"].startswith("https://semsplus.goodwe.com/#/user_manual/")
    assert all(doc["url"].startswith("https://") for doc in documents)
    ctl.store.put("integration", device.integration_id, {**config, "platform": "sems"})
    legacy = client.get(path).json()
    assert legacy["device_id"] == device.id
    assert all(doc["kind"] != "user_manual" for doc in legacy["documents"])
    assert not ctl.store.commands()


def test_sec3000c_manual_requires_goodwe_logger_model(local, monkeypatch):
    client, ctl = local
    login(local, "viewer")
    device = ctl.device("sim-device")
    identity = device.identity.model_copy(update={"vendor": "GoodWe", "model": None})
    path = "/api/devices/sim-device/documentation"
    source = "GOODWE_SEC3000C_MANUAL_20261128"
    monkeypatch.setattr(ctl, "reported_information", lambda _: {"reported_model": "SEC3000C"})
    ctl.store.put("device", device.id, device.model_copy(update={"identity": identity}).model_dump(mode="json"))
    protocol = "GOODWE_SEC3000C_MODBUS_V06"
    assert source not in client.get(path).text and protocol not in client.get(path).text
    logger = device.model_copy(update={"identity": identity, "type": "DATA_LOGGER"})
    ctl.store.put("device", device.id, logger.model_dump(mode="json"))
    manual = next(doc for doc in client.get(path).json()["documents"] if doc.get("source_id") == source)
    assert manual["url"].startswith("https://emea.goodwe.com/")
    assert any(doc["source_id"] == protocol and doc["kind"] == "protocol"
               for doc in client.get(path).json()["documents"])
    monkeypatch.setattr(ctl, "reported_information", lambda _: {"reported_model": "SEC3000"})
    assert source not in client.get(path).text
    assert not ctl.store.commands()
