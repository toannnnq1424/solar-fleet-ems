"""Hybrid MPPT discovery uses the reviewed native container, isolated only."""

import pytest
from test_sve import CONFIG, CREDENTIALS, DAY, MONITOR, SN, discover, fixed_now, wire

from solar_fleet.adapters.sve import SVE


@pytest.mark.parametrize("container", ["data", "ACDCInfo"])
async def test_mppt_chart_queries_only_returned_channels(monkeypatch, container):
    fixed_now(monkeypatch)

    def extra(path, body):
        if path == MONITOR + "InverterDetailInfoNewone":
            return {container: {"Vdc": [0, 300], "Idc": [0, 1], "Pdc": [0, 0.3]}}
        if path == MONITOR + "getHybridCompareData":
            assert len(body["Type"]) == 6
            assert all(key.startswith(("mppt1", "mppt2")) for key in body["Type"])
            return {"data": [{"inDate": DAY, "inTime": "00:04:00", "mppt1Pdc": 0}]}

    calls, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        chart = await adapter.device_chart(SN, "mppt_curve", DAY, "day")
        assert len(chart.timestamps) == 1
        assert chart.series[0].values == [0] and chart.series[0].unit == "W"
        assert sum(path == MONITOR + "getHybridCompareData" for path, *_ in calls) == 1
