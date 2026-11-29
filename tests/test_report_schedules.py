"""Private report schedules and exact local calendar closure."""

from datetime import datetime, timezone

import pytest
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.workspaces import previous_report_period

PATH = "/api/reports/report-schedules"


@pytest.mark.parametrize(("interval", "zone", "expected"), [
    ("week", "Asia/Ho_Chi_Minh", ("2026-10-26", "2026-11-01")),
    ("week", "UTC", ("2026-10-19", "2026-10-25")),
    ("month", "Asia/Ho_Chi_Minh", ("2026-10-01", "2026-10-31")),
])
def test_closed_period_follows_selected_timezone(interval, zone, expected):
    now = datetime(2026, 11, 1, 17, 0, tzinfo=timezone.utc)
    assert previous_report_period(interval, zone, now) == dict(zip(("start", "end"), expected))


def test_report_schedule_owner_and_exact_period(local, monkeypatch):
    client, controller = local
    clock = [datetime(2026, 11, 20, 1, tzinfo=timezone.utc)]
    monkeypatch.setattr("solar_fleet.workspaces.utcnow", lambda: clock[0])
    config = {"name": "Local cross-vendor review", "site_ids": ["sim-site", "other-site"],
              "interval": "month", "timezone": "Asia/Ho_Chi_Minh", "summary": "total"}
    admin = login(local)
    created = client.post(PATH, json=config, headers=admin)
    assert created.status_code == 201
    row = created.json()
    url = PATH + "/" + row["id"]
    assert client.get(url).json() == row
    assert row["period"] == {"start": "2026-10-01", "end": "2026-10-31"}
    assert row["due"] is True and "owner" not in row
    review = {"revision": row["revision"], "period_start": "2026-09-01"}
    assert client.post(url + "/review", json=review, headers=admin).status_code == 409
    review["period_start"] = "2026-10-01"
    updated = client.post(url + "/review", json=review, headers=admin).json()
    assert not updated["due"] and updated["last_reviewed_period"] == "2026-10-01"
    assert client.get(url).json() == updated
    assert client.post(url + "/review", json=review, headers=admin).status_code == 409
    edited = client.post(url, json={**config, "name": "Renamed review", "revision": updated["revision"]},
                         headers=admin)
    assert edited.status_code == 200 and edited.json()["last_reviewed_period"] == "2026-10-01"
    updated = edited.json()
    clock[0] = datetime(2026, 11, 30, 17, 30, tzinfo=timezone.utc)
    assert client.get(PATH).json()["schedules"][0]["due"] is True
    assert client.post(url + "/enabled", json={"enabled": False, "revision": updated["revision"]},
                       headers=admin).json()["due"] is False
    other = login(local, "scoped-admin")
    assert client.get(PATH).json() == {"schedules": []}
    assert client.get(url).status_code == 404
    assert client.post(url + "/review", json=review, headers=other).status_code == 404
    assert client.post(PATH, json=config, headers=other).status_code == 403
    admin = login(local)
    revision = client.get(PATH).json()["schedules"][0]["revision"]
    assert client.request("DELETE", url, json={"revision": revision}, headers=admin).status_code == 200
    assert client.get(PATH).json() == {"schedules": []}
    assert client.get(url).status_code == 404
    assert controller.store.commands() == []


def test_saved_summary_change_requires_new_review(local):
    client, _ = local
    headers = login(local)
    config = {"name": "Report review", "site_ids": ["sim-site", "other-site"],
              "interval": "week", "timezone": "Asia/Ho_Chi_Minh", "summary": "average"}
    schedule = client.post(PATH, json=config, headers=headers).json()
    url = PATH + "/" + schedule["id"]
    reviewed = client.post(url + "/review", json={
        "revision": schedule["revision"], "period_start": schedule["period"]["start"],
    }, headers=headers).json()
    assert reviewed["due"] is False

    renamed = client.post(url, json={**config, "name": "Renamed", "revision": reviewed["revision"]},
                          headers=headers).json()
    assert renamed["summary"] == "average"
    assert renamed["last_reviewed_period"] == schedule["period"]["start"]

    edited = client.post(url, json={**config, "summary": "off", "revision": renamed["revision"]},
                         headers=headers).json()
    assert edited["summary"] == "off"
    assert edited["last_reviewed_period"] is None
    assert edited["last_reviewed_at"] is None
    assert edited["due"] is True


def test_review_receipt_keeps_period_when_calendar_rolls_over(local, monkeypatch):
    client, _ = local
    headers = login(local)
    before = datetime(2026, 11, 30, 16, 59, 59, tzinfo=timezone.utc)
    after = datetime(2026, 11, 30, 17, 0, tzinfo=timezone.utc)
    monkeypatch.setattr("solar_fleet.workspaces.utcnow", lambda: before)
    config = {"name": "Monthly review", "site_ids": ["sim-site", "other-site"],
              "interval": "month", "timezone": "Asia/Ho_Chi_Minh", "summary": "total"}
    schedule = client.post(PATH, json=config, headers=headers).json()
    url = PATH + "/" + schedule["id"]
    instants = iter([before, after])
    monkeypatch.setattr("solar_fleet.workspaces.utcnow", lambda: next(instants, after))
    reviewed = client.post(url + "/review", json={
        "revision": schedule["revision"], "period_start": "2026-10-01",
    }, headers=headers).json()

    assert reviewed["period"] == schedule["period"]
    assert reviewed["last_reviewed_at"] == before.isoformat()
    assert reviewed["due"] is False
    current = client.get(url).json()
    assert current["period"]["start"] == "2026-11-01"
    assert current["due"] is True
