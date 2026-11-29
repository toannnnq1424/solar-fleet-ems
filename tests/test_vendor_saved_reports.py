"""Scoped report discovery excludes other plants and never stores vendor files."""

import json

import httpx
import pytest
from test_device_charts import setup_reader
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_plus import GoodWePlus
from solar_fleet.domain import VendorError
from solar_fleet.integration import SavedVendorReportPage

RECORDS = "/sems/sems-report/api/report/records"
FILE = "https://oversea-gops-hk.oss-cn-hongkong.aliyuncs.com/reports/fixture.xlsx"


def record(**changes):
    return {"stationIds": ["fixture-plant"], "reportCategorize": "STATION",
            "reportName": "Fixture saved report", "createTime": "2026-11-11 15:00:00",
            "status": "COMPLETED", "reportPath": FILE, "creator": "PRIVATE",
            "id": "PRIVATE-NATIVE-ID", **changes}


@pytest.mark.parametrize("url", [FILE, "http://oversea-gops-hk.oss-cn-hongkong.aliyuncs.com/report.xlsx",
    "https://foreign.invalid/report.xlsx", FILE + "?credential=PRIVATE", FILE + "#fragment",
    "https://user:password@oversea-gops-hk.oss-cn-hongkong.aliyuncs.com/report.xlsx",
    "https://oversea-gops-hk.oss-cn-hongkong.aliyuncs.com:444/report.xlsx", FILE.replace(".xlsx", ".html")])
async def test_native_reports_filter_scope_and_only_offer_known_vendor_files(url):
    calls = []

    def handle(request):
        if request.url.path != RECORDS:
            return reply(request)
        calls.append(json.loads(request.content))
        rows = [record(reportPath=url), record(stationIds=["foreign"]),
                record(stationIds=["fixture-plant", "foreign"])]
        return envelope({"dataList": rows, "current": 1, "total": 16})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        adapter.inventory_ready = True
        with pytest.raises(VendorError, match="device_discovery_required"):
            await adapter.station_saved_reports("foreign", 1)
        assert not calls
        result = await adapter.station_saved_reports("fixture-inverter", 1)
        assert result.station_id == "fixture-plant" and result.has_more
        assert len(result.reports) == 1
        assert result.reports[0].download_url == (FILE if url == FILE else None)
        assert "PRIVATE" not in result.model_dump_json()
        assert calls == [{"currentPage": 1, "pageSize": 15}]


def test_api_saved_report_page_requires_device_scope_and_checks_station_identity(local, monkeypatch):
    client, ctl, adapter, _ = setup_reader(local, monkeypatch)
    site = ctl.store.get("site", "sim-site")
    ctl.store.put("site", "sim-site", {**site, "vendor_id": "fixture-plant"})
    path = "/api/devices/sim-device/station-saved-reports"
    assert client.post(path, json={}).status_code in (401, 403)
    assert client.post(path, json={}, headers=login(local, "other")).status_code in (403, 404)
    headers = login(local, "viewer")
    assert client.post(path, json={}, headers=headers).json()["available"] is False
    station = ["fixture-plant"]

    async def read(serial, page):
        return SavedVendorReportPage(station_id=station[0], page=page, has_more=False, reports=[])

    adapter.station_saved_reports = read
    response = client.post(path, json={}, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"device_id": "sim-device", "available": True,
                               "page": 1, "has_more": False, "reports": []}
    assert client.post(path, json={"page": True}, headers=headers).status_code == 422
    station[0] = "foreign"
    assert client.post(path, json={}, headers=headers).status_code == 409
    assert not ctl.store.commands()
