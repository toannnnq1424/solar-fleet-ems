"""Isolated monitoring clock contracts; never production credentials or control writes."""

from datetime import timedelta

import httpx
import pytest
from test_goodwe_connection import BODY, transport
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_plus import STATION_PAGE, GoodWePlus
from solar_fleet.domain import utcnow
from solar_fleet.vendor_clock import monitoring_clock_status, monitoring_instant


@pytest.mark.parametrize(
    "clock,zone,expected",
    [
        ("2026-10-10T09:00:00", "UTC+07:00", "2026-10-10T02:00:00+00:00"),
        ("2026-10-10T09:00:00", "Asia/Ho_Chi_Minh", "2026-10-10T02:00:00+00:00"),
        ("2026-10-10T09:00:00", "UTC-03:30", "2026-10-10T12:30:00+00:00"),
        ("2026-10-10T09:00:00Z", None, "2026-10-10T09:00:00+00:00"),
        ("2026-10-10T09:00:00+14:01", None, None),
        ("2026-10-10T09:00:00-15:00", None, None),
        ("2026-10-10T09:00:00+12:99", None, None),
        ("2026-10-10T09:00:00", None, None),
        ("2026-10-10", "UTC+07:00", None),
        ("2026-10-10T09:00", "UTC+07:00", None),
        ("20261010T090000", "UTC+07:00", None),
        ("2026-10-10T09:00:00", "UTC+14:01", None),
        ("2026-10-10T09:00:00", "UTC+07:99", None),
        ("2026-10-10T09:00:00", "not/a/zone", None),
        ("2026-10-25T02:30:00", "Europe/Amsterdam", None),
        ("2026-03-29T02:30:00", "Europe/Amsterdam", None),
    ],
)
def test_explicit_zone_only_and_dst_ambiguity(clock, zone, expected):
    value = monitoring_instant(clock, zone)
    assert (value.isoformat() if value else None) == expected


def metadata_reply(req):
    if req.url.path == STATION_PAGE:
        return envelope(
            {
                "dataList": [
                    {
                        "id": "fixture-plant",
                        "timeZone": "UTC+07:00",
                        "googleAddress": "Synthetic test address",
                        "installedPower": 10,
                        "pvInstallP": 12,
                    }
                ]
            }
        )
    return reply(req)


async def test_metadata_cached_and_not_borrowed_for_device_clock():
    calls = []

    def handler(req):
        calls.append(req.url.path)
        return metadata_reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        for _ in range(2):
            report = await adapter.station_report("fixture-plant")
            assert report.source_timezone == "UTC+07:00"
            assert report.installed_kw == 10 and report.pv_capacity_kw == 12
        assert calls.count(STATION_PAGE) == 1
        observed = await adapter.latest(["fixture-inverter"])
        assert observed[0].get("collectionTime") is None


def test_monitoring_clock_expires_without_control_promotion(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl, metadata_reply)
    account = client.post("/api/connections/goodwe", json=BODY, headers=headers).json()["id"]
    client.post("/api/sync", json={}, headers=headers)
    site = next(s for s in ctl.store.list("site") if s.get("integration_id") == account)
    row = ctl.store.get("station_report", site["id"])
    now = utcnow()
    local_clock = (now + timedelta(hours=7)).replace(tzinfo=None).isoformat()
    row["report"].update(source_clock=local_clock, source_timezone="UTC+07:00")
    row["received_at"] = now.isoformat()
    ctl.store.put("station_report", site["id"], row)
    for age, fresh in [(0, True), (299, True), (300, False), (-6, False)]:
        monkeypatch.setattr("solar_fleet.controller.utcnow", lambda: now + timedelta(seconds=age))
        report = ctl.reported_station(site["id"])
        assert report["measurement_fresh"] is fresh
        assert report["quality"] == "VENDOR_REPORTED" and not report["control_eligible"]
    assert ctl.store.commands() == []


def test_future_source_never_becomes_valid_merely_by_waiting():
    received = utcnow()
    source = received + timedelta(seconds=60)
    for age in (0, 60, 120):
        result = monitoring_clock_status(source.isoformat(), None, received,
            received + timedelta(seconds=age), 60, False)
        assert result['source_clock_state'] == 'FUTURE'
        assert not result['measurement_fresh']


def test_repeated_source_and_new_receipt_do_not_renew_source_deadline():
    source = utcnow()
    for age, state in ((0, 'CURRENT'), (299, 'CURRENT'), (300, 'STALE'), (600, 'STALE')):
        now = source + timedelta(seconds=age)
        result = monitoring_clock_status(source.isoformat(), None, now, now, 60, False)
        assert result['source_clock_state'] == state
        assert result['measurement_valid_until'] == (source + timedelta(seconds=300)).isoformat()
    assert monitoring_clock_status(source.isoformat(), None, source, source, 60, True)['source_clock_state'] == 'RECEIPT_STALE'
    assert monitoring_clock_status('2026-10-16T10:00:00', None, source, source, 60, False)['source_clock_state'] == 'UNAVAILABLE'
    assert monitoring_clock_status('9999-12-31T23:59:59Z', None, source, source, 60, False)['measurement_fresh'] is False


def test_controller_future_report_does_not_gain_motion_authority(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl, metadata_reply)
    account = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    client.post('/api/sync', json={}, headers=headers)
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == account)
    row = ctl.store.get('station_report', site['id'])
    received = utcnow()
    row['report'].update(source_clock=(received + timedelta(seconds=60)).isoformat())
    row['received_at'] = received.isoformat()
    ctl.store.put('station_report', site['id'], row)
    monkeypatch.setattr('solar_fleet.controller.utcnow', lambda: received + timedelta(seconds=120))
    report = ctl.reported_station(site['id'])
    assert report['source_clock_state'] == 'FUTURE'
    assert not report['measurement_fresh'] and not report['control_eligible']
    assert ctl.store.commands() == []
