"""Local cache/cadence contracts; mocked vendor reads, no live account."""

from datetime import datetime, timezone
from types import SimpleNamespace

import httpx
import pytest
from test_device_charts import payload, setup_reader
from test_device_period_charts import energy
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_plus import STATION_INFO, GoodWePlus


@pytest.mark.parametrize("period", ["day", "week", "month"])
@pytest.mark.parametrize("active", [True, False])
async def test_only_current_period_cache_expires_after_sixty_seconds(monkeypatch, period, active):
    import solar_fleet.adapters.goodwe_device_charts as charts

    clock = {"now": 100.0}
    monkeypatch.setattr(charts, "time", SimpleNamespace(monotonic=lambda: clock["now"]))
    monkeypatch.setattr(charts, "utcnow", lambda: datetime(2026, 10, 13, 5, tzinfo=timezone.utc))
    calls = []
    day = "2026-10-13" if active else "2026-09-29"
    group = "mppt_curve" if period == "day" else "electricity_histogram"

    def handler(req):
        if req.url.path == STATION_INFO:
            return envelope({"stationId": "fixture-plant", "timeZone": "UTC+07:00"})
        if req.url.path.endswith("/getMetricConfig"):
            return envelope({"groups": [{"code": group}]})
        if req.url.path.endswith("/timeSeriesData"):
            calls.append(req)
            data = payload(day) if period == "day" else energy()
            if not active and period != "day":
                data["xAxis"] = [{"xAxi": "2026-09-28"}, {"xAxi": "2026-09-29"}]
            data["yAxis"][0]["data"][0] = len(calls)
            return envelope(data)
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        assert (await adapter.device_chart_catalog("fixture-inverter")).refresh_interval_seconds == 60
        first = await adapter.device_chart("fixture-inverter", group, day, period)
        clock["now"] += 59.999
        assert (await adapter.device_chart("fixture-inverter", group, day, period)) == first
        clock["now"] += .001
        second = await adapter.device_chart("fixture-inverter", group, day, period)
        assert len(calls) == (2 if active else 1)
        assert second.series[0].values[0] == (2 if active else 1)
        assert second.timestamps == first.timestamps  # Never invent measurement times.
        assert second.control_eligible is False
        clock["now"] = 400
        await adapter.device_chart("fixture-inverter", group, day, period)
        assert len(calls) == (3 if active else 2)


def test_shared_catalogue_applies_account_policy_without_advertising_vendor_sla(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    original = adapter.device_chart_catalog

    async def catalog(serial):
        return (await original(serial)).model_copy(update={"refresh_interval_seconds": 60})

    adapter.device_chart_catalog = catalog
    ctl.store.put("collection_policy", ctl.device("sim-device").integration_id, {"interval_seconds": 240})
    login(local, "viewer")
    result = c.get("/api/devices/sim-device/charts").json()
    assert result["refresh_interval_seconds"] == 240
    assert "serial" not in result and not ctl.store.commands()
