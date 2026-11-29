"""Shared comparison task: isolated fixture accounts, no vendor or commands."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize(
    "language,width,theme,account", [("en", 1440, "light", "ui-admin"), ("vi", 390, "dark", "ui-viewer")]
)
def test_comparison_selection_result_editing_scope_and_no_commands(
    browser_page, language, width, theme, account
):
    page, origin = browser_page
    login(page, origin, account)
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")
    page.set_viewport_size({"width": width, "height": 1000})
    page.goto(origin + "/#reports/comparison")
    page.reload()
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    root = page.locator(".comparison-workspace")
    expect(root).to_be_visible()
    expect(
        page.get_by_role(
            "navigation",
            name="Main navigation" if language == "en" else "Điều hướng chính",
            include_hidden=True,
        )
    ).to_have_count(1)
    create = root.get_by_role(
        "button", name="Create results" if language == "en" else "Tạo kết quả", exact=True
    )
    expect(create).to_be_disabled()
    root.get_by_role(
        "tab", name="Equipment comparison" if language == "en" else "So sánh thiết bị", exact=True
    ).click()
    targets = root.locator(".comparison-target")
    expect(targets).to_have_count(3)
    targets.first.get_by_role("checkbox").check()
    selected = targets.first.get_attribute("data-target-id")
    root.get_by_label("Name" if language == "en" else "Tên", exact=True).check()
    root.get_by_label("AC output power" if language == "en" else "Công suất AC", exact=True).check()
    root.get_by_label("Generation" if language == "en" else "Lượng điện năng phát", exact=True).check()
    search = root.get_by_label("Search within scope" if language == "en" else "Tìm trong phạm vi", exact=True)
    search.fill("does-not-match")
    expect(targets).to_have_count(0)
    expect(create).to_be_enabled()
    search.fill("")
    expect(root.locator(".comparison-target input:checked")).to_have_count(1)
    with page.expect_request("**/api/comparison/query") as query:
        create.click()
    expect(root.locator(".comparison-table")).to_be_visible()
    assert query.value.post_data_json["target_ids"] == [selected]
    assert query.value.post_data_json["metric_ids"] == ["name", "ac_kw", "generation_kwh"]
    expect(root.locator(".comparison-builder")).to_be_hidden()
    expect(root.locator(".comparison-table tbody")).not_to_contain_text("VENDOR_REPORTED")
    expect(root.locator(".comparison-table")).not_to_contain_text("[REDACTED]")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    row_header = root.locator(".comparison-table th[scope=row]").first
    assert row_header.evaluate("el=>getComputedStyle(el).backgroundColor") == root.locator(
        ".comparison-result"
    ).evaluate("el=>getComputedStyle(el).backgroundColor")
    if width < 640:
        assert (
            root.locator(".comparison-table").bounding_box()["width"]
            <= root.locator(".comparison-result .table-scroll").bounding_box()["width"] + 1
        )
    folder = Path("work/qa-gw44")
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f"comparison-result-{language}-{theme}-{width}.png"), full_page=True)
    root.get_by_role(
        "button", name="Edit selection" if language == "en" else "Đổi lựa chọn", exact=True
    ).click()
    expect(root.locator(".comparison-builder")).to_be_visible()
    expect(root.locator(".comparison-target input:checked")).to_have_count(1)
    assert page.request.get(origin + "/api/commands").json() == []
    assert page.locator("style").count() == 0 and page.locator("link[rel=stylesheet]").count() == 1


def test_comparison_zero_missing_expiry_and_failed_refresh_clears_results(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-viewer")
    calls = []

    def reply(route):
        body = route.request.post_data_json
        calls.append(body)
        now = datetime.now(timezone.utc)
        cells = [
            dict(
                target_id=i,
                value=0,
                state="AVAILABLE",
                source="VENDOR_REPORTED",
                received_at=now.isoformat(),
                receipt_valid_until=(now + timedelta(seconds=3)).isoformat(),
            )
            for i in body["target_ids"]
        ]
        route.fulfill(
            json=dict(
                kind=body["kind"],
                period=body["period"],
                columns=[dict(id=i, name="Synthetic plant") for i in body["target_ids"]],
                groups=[
                    dict(
                        id="latest",
                        label_vi="Bản nhận mới nhất",
                        label_en="Latest received values",
                        rows=[
                            dict(
                                id="pv_w",
                                label_vi="Công suất PV",
                                label_en="PV power",
                                unit="kW",
                                cells=cells,
                            ),
                            dict(
                                id="load_w",
                                label_vi="Công suất tải",
                                label_en="Load power",
                                unit="kW",
                                cells=[{**c, "value": None, "state": "UNAVAILABLE"} for c in cells],
                            ),
                        ],
                    )
                ],
            )
        )

    page.route("**/api/comparison/query", reply)
    page.goto(origin + "/#reports/comparison")
    root = page.locator(".comparison-workspace")
    root.locator(".comparison-target").first.get_by_role("checkbox").check()
    root.get_by_label("PV power", exact=True).check()
    root.get_by_role("button", name="Create results", exact=True).click()
    table = root.locator(".comparison-table")
    expect(table).to_contain_text("0 kW")
    expect(table.get_by_role("row").filter(has_text="Load power")).to_contain_text("—")
    expect(table).not_to_contain_text("0.00 kW")
    expect(table.get_by_role("row").filter(has_text="PV power")).to_contain_text("—", timeout=7000)
    page.unroute("**/api/comparison/query")
    page.route(
        "**/api/comparison/query", lambda r: r.fulfill(status=503, json={"detail": "PRIVATE_RAW_ERROR"})
    )
    root.get_by_role("button", name="Refresh results", exact=True).click()
    expect(root.locator("[role=alert]")).to_contain_text("Could not create results")
    expect(table).to_have_count(0)
    assert "PRIVATE_RAW" not in root.inner_text()
    assert page.request.get(origin + "/api/commands").json() == []


def test_comparison_obsolete_async_result_is_not_applied_after_selection_change(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    pending = []
    page.route("**/api/comparison/query", lambda r: pending.append(r))
    page.goto(origin + "/#reports/comparison")
    root = page.locator(".comparison-workspace")
    root.locator(".comparison-target").first.get_by_role("checkbox").check()
    root.get_by_label("Name", exact=True).check()
    root.get_by_role("button", name="Create results", exact=True).click()
    root.get_by_role("tab", name="Equipment comparison", exact=True).click()
    pending[0].fulfill(json={"columns": [], "groups": []})
    expect(root.locator(".comparison-table")).to_have_count(0)
    expect(root.locator(".comparison-builder")).to_be_visible()
    expect(root.locator(".comparison-target input:checked")).to_have_count(0)
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("kind", ["site", "device"])
def test_detail_shortcuts_share_comparison_owner_and_keep_exact_selection(browser_page, kind):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    now = datetime.now(timezone.utc)
    if kind == "device":

        def detail(route):
            response = route.fetch()
            body = response.json()
            body["latest"].update(
                received_at=now.isoformat(),
                receipt_expired=False,
                receipt_valid_until=(now + timedelta(minutes=5)).isoformat(),
                reported={"serial": body["device"]["vendor_id"], "ac_kw": 0, "periods": {}},
            )
            route.fulfill(response=response, json=body)

        page.route("**/api/devices/*", detail)
        page.route("**/api/devices/*/history", lambda r: r.fulfill(json={"samples": []}))
        page.goto(origin + "/#devices/main")
        page.get_by_role("button", name="Detail & native readings", exact=True).first.click()
        page.locator(".device-report-panel").get_by_role("button", name="Compare data", exact=True).click()
    else:

        def overview(route):
            response = route.fetch()
            body = response.json()
            body["vendor_report"] = {
                "source_clock": "2020-01-01T07:00:00",
                "source_timezone": "UTC+07:00",
                "power_curve": [{"timestamp": "2020-01-01T00:00:00Z", "values": {"pv_w": 0}}],
            }
            route.fulfill(response=response, json=body)

        page.route("**/api/sites/*/overview-summary", overview)
        page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
        page.goto(origin + "/#overview/main/overview")
        page.locator("solar-station-history").get_by_role(
            "button", name="Compare data", exact=True
        ).first.click()
    root = page.locator(".comparison-workspace")
    expect(root).to_be_visible()
    expect(page.locator("dialog[open]")).to_have_count(0)
    expect(root.locator(".comparison-target input:checked")).to_have_count(1)
    expect(root.get_by_label("Name", exact=True)).to_be_checked()
    expect(root.get_by_label("Generation", exact=True)).to_be_checked()
    expect(root.get_by_role("button", name="Create results", exact=True)).to_be_enabled()
    assert page.url.endswith("#reports/comparison")
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize('language,width,theme', [('en', 1440, 'light'), ('vi', 390, 'dark')])
def test_battery_metrics_share_builder_units_scope_and_export_owner(browser_page, language, width, theme):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    def battery_readings(route):
        body = route.request.post_data_json
        now = datetime.now(timezone.utc)
        route.fulfill(json={
            'kind': body['kind'], 'period': body['period'],
            'columns': [{'id': i, 'name': 'Synthetic battery'} for i in body['target_ids']],
            'groups': [{
                'id': 'latest', 'label_vi': 'Số liệu mới nhất', 'label_en': 'Latest readings',
                'rows': [{
                    'id': key, 'label_vi': vi_label, 'label_en': en_label, 'unit': unit,
                    'cells': [{
                        'target_id': i, 'value': value, 'state': 'AVAILABLE',
                        'source': 'VENDOR_REPORTED', 'received_at': now.isoformat(),
                        'receipt_valid_until': (now + timedelta(minutes=5)).isoformat(),
                    } for i in body['target_ids']],
                } for key, vi_label, en_label, unit, value in [
                    ('battery_soc_pct', 'SOC của pin', 'Battery SOC', '%', 0),
                    ('battery_power_kw', 'Công suất pin', 'Battery power', 'kW', -1.23),
                ]],
            }],
        })
    page.route('**/api/comparison/query', battery_readings)
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")
    page.set_viewport_size({'width': width, 'height': 1000})
    page.goto(origin + '/#reports/comparison')
    page.reload()
    page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
    vi = language == 'vi'
    root = page.locator('.comparison-workspace')
    root.get_by_role('tab', name='So sánh thiết bị' if vi else 'Equipment comparison', exact=True).click()
    root.locator('.comparison-target').first.get_by_role('checkbox').check()
    root.get_by_label('SOC của pin' if vi else 'Battery SOC', exact=True).check()
    root.get_by_label('Công suất pin' if vi else 'Battery power', exact=True).check()
    with page.expect_request('**/api/comparison/query') as request:
        root.get_by_role('button', name='Tạo kết quả' if vi else 'Create results', exact=True).click()
    assert request.value.post_data_json['metric_ids'] == ['battery_soc_pct', 'battery_power_kw']
    table = root.locator('.comparison-table')
    expect(table).to_contain_text('SOC của pin' if vi else 'Battery SOC')
    expect(table).to_contain_text('Công suất pin' if vi else 'Battery power')
    expect(table).to_contain_text('%')
    expect(table).to_contain_text('kW')
    expect(table.get_by_role('row').filter(has_text='SOC của pin' if vi else 'Battery SOC')).to_contain_text('0 %')
    expect(table.get_by_role('row').filter(has_text='Công suất pin' if vi else 'Battery power')).to_contain_text('-1.23 kW')
    expect(table).not_to_contain_text('battery_soc_pct')
    expect(table).not_to_contain_text('battery_power_kw')
    expect(root.get_by_role('button', name='Tải CSV' if vi else 'Download CSV', exact=True)).to_be_enabled()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('device_type,metrics', [
    ('BAT_SYS', ['name', 'battery_soc_pct', 'battery_power_kw']),
    ('BATTERY_BANK', ['name', 'battery_soc_pct', 'battery_power_kw']),
    ('BATTERY_RACK', ['name', 'battery_soc_pct', 'battery_power_kw']),
    ('DONGLE', ['name', 'serial', 'vendor']),
    ('SMART_METER', ['name', 'serial', 'vendor']),
])
def test_equipment_shortcut_selects_metrics_for_its_family(browser_page, device_type, metrics):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    selected = []

    def fleet(route):
        response = route.fetch()
        body = response.json()
        for device in body['devices']:
            device['type'] = device_type
        route.fulfill(response=response, json=body)

    def detail(route):
        response = route.fetch()
        body = response.json()
        body['device']['type'] = device_type
        selected.append(body['device']['id'])
        now = datetime.now(timezone.utc)
        body['latest'].update(
            received_at=now.isoformat(), receipt_expired=False,
            receipt_valid_until=(now + timedelta(minutes=5)).isoformat(),
            reported={'serial': body['device']['vendor_id'], 'battery_soc_pct': 0,
                      'battery_power_kw': -1.23, 'periods': {}},
        )
        route.fulfill(response=response, json=body)

    page.route('**/api/fleet', fleet)
    page.route('**/api/devices/*', detail)
    page.route('**/api/devices/*/history', lambda r: r.fulfill(json={'samples': []}))
    page.goto(origin + '/#devices/main')
    page.reload()
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    page.locator('.device-report-panel').get_by_role('button', name='Compare data', exact=True).click()
    root = page.locator('.comparison-workspace')
    expect(root.locator('.comparison-target input:checked')).to_have_count(1)
    expect(root.locator('.comparison-metric-list input:checked')).to_have_count(len(metrics))
    with page.expect_request('**/api/comparison/query') as query:
        root.get_by_role('button', name='Create results', exact=True).click()
    body = query.value.post_data_json
    assert body['target_ids'] == [selected[-1]] and body['metric_ids'] == metrics
    assert page.request.get(origin + '/api/commands').json() == []
