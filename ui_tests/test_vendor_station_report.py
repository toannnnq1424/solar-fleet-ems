"""Synthetic monitoring presentation; never inserts observations into real storage."""

from datetime import datetime, timedelta, timezone

from conftest import login
from playwright.sync_api import expect

REPORT = {
    'vendor': 'SIMULATOR', 'quality': 'VENDOR_REPORTED', 'control_eligible': False,
    'source_clock': '2026-10-08T06:45:00', 'received_at': '2026-10-08T00:00:00Z',
    'receipt_expired': True, 'power': {'pv_w': 0, 'load_w': 1234, 'battery_soc': 40, 'battery_w': 500, 'grid_w': 1734},
    'periods': {'today': {'start_date': '2026-10-08', 'end_date': '2026-10-08', 'generation_kwh': 12.0}},
    'daily_energy': [{'start_date': '2026-10-08', 'end_date': '2026-10-08', 'generation_kwh': 12.0}],
}


def test_fleet_site_reports_keep_real_zero_and_explicit_quality_without_control(browser_page):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    report = {**REPORT, 'received_at': now.isoformat(), 'receipt_expired': False,
              'receipt_valid_until': (now + timedelta(seconds=300)).isoformat()}
    def fleet(route):
        response = route.fetch()
        body = response.json()
        body['sites'][0]['vendor_report'] = report
        route.fulfill(response=response, json=body)
    def overview(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = report
        body['energy_flow'] = {'channels': {}, 'has_readings': False}
        body['plant_status'] = {}
        route.fulfill(response=response, json=body)
    page.route('**/api/fleet', fleet)
    page.route('**/api/sites/*/overview-summary', overview)
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#overview/main')
    page.get_by_label('View', exact=True).select_option('cards')
    expect(page.locator('.vendor-report-summary')).to_contain_text('0 kW')
    expect(page.locator('.vendor-report-summary')).not_to_contain_text('Receipt expired')
    page.locator('.fleet-plant-open').first.click()
    expect(page.locator('.site-metrics')).to_contain_text('12 kWh')
    expect(page.locator('.site-metrics')).to_contain_text('Vendor reported')
    expect(page.locator('.vendor-report-provenance')).to_contain_text('2026-10-08 06:45:00')
    page.get_by_role('tab', name='Energy', exact=True).click()
    chart = page.locator('.energy-history-chart')
    day = chart.locator('.chart-hit-target[data-day="2026-10-08"]')
    day.hover()
    expect(chart.get_by_role('tooltip')).to_be_visible()
    expect(chart.get_by_role('tooltip')).to_contain_text('2026-10-08')
    expect(chart.get_by_role('tooltip')).to_contain_text('12 kWh')
    expect(chart.get_by_role('tooltip')).to_contain_text('—')
    day.focus()
    day.press('Escape')
    expect(chart.get_by_role('tooltip')).not_to_be_visible()
    expect(page.locator('.power-branch.is-active')).to_have_count(0)
    expect(page.locator('.power-flow')).to_contain_text('Vendor data · awaiting fresh measurement')
    flow = page.locator('.power-flow')
    for view in ('Perspective model', 'Plant diagram', 'Power flow'):
        flow.get_by_role('button', name=view, exact=True).click()
        expect(flow.locator('.node-battery')).to_contain_text('Charging')
        expect(flow.locator('.node-grid')).to_contain_text('Import')
        expect(flow.locator('.power-branch.is-active')).to_have_count(0)
        expect(flow.locator('.art-charging-bolt')).to_have_count(0)
    for width in (1600, 1024, 430):
        page.set_viewport_size({'width': width, 'height': 1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    page.goto(origin + '/#reports/analytics/main')
    expect(page.locator('.vendor-report-summary')).to_contain_text('Vendor reported')
    report_region = page.locator('.report-vendor-region')
    picker = report_region.get_by_role('group', name='Plant report view')
    expect(report_region.locator('.energy-history-panel')).to_be_visible()
    history = report_region.locator('solar-station-history')
    history.evaluate('node => { window.originalHistory = node; }')
    picker.get_by_role('button', name='Power & SOC', exact=True).click()
    expect(history).to_be_visible()
    expect(report_region.locator('.energy-history-panel')).to_be_hidden()
    picker.get_by_role('button', name='Energy statistics', exact=True).click()
    expect(history).to_be_hidden()
    expect(report_region.locator('.energy-history-panel')).to_be_visible()
    assert history.evaluate('node => node === window.originalHistory')
    assert page.request.get(origin + '/api/commands').json() == []


def test_vendor_flow_expires_while_open_and_keeps_historical_energy(browser_page):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    report = {**REPORT, 'received_at': now.isoformat(), 'receipt_expired': False,
              'receipt_valid_until': (now + timedelta(seconds=30)).isoformat()}

    def overview(route):
        response = route.fetch()
        body = response.json()
        body.update(vendor_report=report, energy_flow={'channels': {}}, plant_status={})
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/*/overview-summary', overview)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    flow = page.locator('solar-energy-flow')
    expect(flow.locator('.node-battery')).to_contain_text('500 W')
    flow.get_by_role('button', name='Solar PV', exact=True).hover()
    expect(flow.get_by_role('tooltip')).to_contain_text('Vendor clock (timezone unverified)')
    expect(flow.get_by_role('tooltip')).to_contain_text('SolarOne received:')
    page.clock.install()
    page.clock.fast_forward(31000)
    flow = page.locator('solar-energy-flow')
    expect(flow.locator('.node-battery')).to_contain_text('—')
    expect(flow.locator('.flow-motion-status')).to_contain_text('Old values hidden')
    expect(flow.locator('.power-branch.is-active')).to_have_count(0)
    expect(page.locator('.site-metrics')).to_contain_text('12 kWh')
    expect(page.locator('.site-metrics')).not_to_contain_text('1.23 kW')
    page.get_by_role('button', name='Expand: Energy flow', exact=True).click()
    flow.get_by_role('button', name='Read latest snapshot', exact=True).click()
    expect(flow.locator('.node-battery')).to_contain_text('—')  # repeat GET cannot renew receipt
    expect(flow.locator('.power-branch.is-active')).to_have_count(0)
    assert page.request.get(origin + '/api/commands').json() == []


def test_overview_refreshes_readings_provenance_and_receipt_together(browser_page):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    report = REPORT

    def overview(route):
        if report is None:
            route.fulfill(status=403, json={'detail': 'Plant access revoked'})
            return
        response = route.fetch()
        body = response.json()
        body.update(vendor_report=report, energy_flow={'channels': {}}, plant_status={})
        route.fulfill(response=response, json=body)

    def update():
        page.evaluate("""document.dispatchEvent(new CustomEvent('solar-readings-ready', {
          detail: {type: 'changes', changes: [{site_id: 'SIM-SITE-0', topic: 'collection'}]}
        }))""")

    page.route('**/api/sites/*/overview-summary', overview)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    metrics = page.locator('.site-metrics')
    provenance = page.locator('.overview-data-notices details.overview-provenance')
    receipt = page.locator('.overview-cloud-receipt')
    expect(metrics).to_contain_text('12 kWh')
    provenance.locator(':scope > summary').click()
    technical = provenance.get_by_text('Technical details', exact=True)
    technical.click()
    expect(receipt).to_contain_text('Receipt expired')
    report = {**REPORT, 'source_clock': '2026-10-09T06:55:00',
              'received_at': now.isoformat(), 'receipt_expired': False,
              'receipt_valid_until': (now + timedelta(minutes=5)).isoformat(),
              'periods': {'today': {'generation_kwh': 17.0}}}
    update()
    expect(metrics).to_contain_text('17 kWh')
    expect(provenance).to_contain_text('2026-10-09 06:55:00')
    expect(provenance).not_to_contain_text('2026-10-08 06:45:00')
    expect(provenance.locator('details[open] summary')).to_have_text('Technical details')
    expect(technical).to_be_focused()
    expect(receipt).to_contain_text('Recently received')

    report = None
    update()
    expect(metrics).not_to_contain_text('17 kWh')
    expect(provenance).to_have_count(0)
    expect(receipt).to_contain_text('No receipt yet')


def test_deferred_overview_keeps_last_measured_power_and_prior_energy_with_labels(browser_page):
    page, origin = browser_page
    now = datetime(2026, 11, 29, 3, tzinfo=timezone.utc)
    earlier = now - timedelta(minutes=7)
    day = "2026-11-29"
    report = {
        **REPORT, "vendor": "Deye", "source_timezone": "UTC+07:00", "calendar_day": day,
        "source_clock": earlier.isoformat(), "source_timestamp": earlier.isoformat(),
        "source_clock_state": "RECEIPT_STALE", "measurement_fresh": False,
        "received_at": earlier.isoformat(), "receipt_expired": True,
        "measurement_valid_until": (earlier + timedelta(minutes=6)).isoformat(),
        "receipt_valid_until": (earlier + timedelta(minutes=6)).isoformat(),
        "display_valid_until": (earlier + timedelta(minutes=10)).isoformat(),
        "monitoring_read_deferred": True, "periods": {}, "daily_energy": [],
        "daily_energy_status": "UNAVAILABLE", "power_curve_status": "UNAVAILABLE",
    }
    prior = {
        "source_timezone": "UTC+07:00", "calendar_day": day, "received_at": earlier.isoformat(),
        "display_valid_until": report["display_valid_until"],
        "periods": {"today": {"start_date": day, "end_date": day, "generation_kwh": 0}},
        "daily_energy": [{"start_date": day, "end_date": day, "generation_kwh": 0}],
        "power_curve": [{"timestamp": earlier.isoformat(), "values": {"pv_w": 0, "load_w": 1234}}],
        "power_curve_status": "REPORTED",
    }

    def overview(route):
        result = route.fetch()
        body = result.json()
        body.update(vendor_report=report, vendor_overview_prior=prior,
                    energy_flow={"channels": {}}, plant_status={})
        inverter = next(item for item in body["equipment"]["items"] if item["type"] == "INVERTER")
        inverter.update(vendor_report={"received_ports": {"battery1_soc": 0}}, soc_pct=None,
                        vendor_receipt={"received_at": now.isoformat(),
                                        "receipt_valid_until": (now + timedelta(minutes=5)).isoformat()})
        route.fulfill(response=result, json=body)

    page.route('**/api/sites/*/overview-summary', overview)
    page.clock.set_fixed_time(now)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    expect(page.locator('.site-metrics')).to_contain_text('Last reading')
    expect(page.locator('.site-metrics')).to_contain_text('0 kWh')
    expect(page.locator('.site-metrics')).to_contain_text('1.2 kW')
    expect(page.locator('.power-flow')).to_contain_text('Last measured')
    expect(page.locator('.power-branch.is-active')).to_have_count(0)
    expect(page.locator('.dashboard-chart')).to_contain_text('Chart received at')
    expect(page.locator('.dashboard-energy')).to_contain_text('Some readings are from the receipt')
    expect(page.locator('.dashboard-equipment tbody')).to_contain_text('0 %')
    expect(page.locator('.dashboard-equipment tbody')).to_contain_text('Battery 1')
    page.get_by_role('tab', name='Energy', exact=True).click()
    expect(page.locator('.energy-history-panel')).to_contain_text('0 kWh')


def test_only_inverter_receipt_on_fleet_keeps_device_scope(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    now = datetime.now(timezone.utc)
    def fleet(route):
        response = route.fetch()
        body = response.json()
        site = body["sites"][0]
        site["vendor_report"] = None
        devices = [d for d in body["devices"] if d["site_id"] == site["id"] and d["type"] == "INVERTER"]
        only = devices[0]
        body["devices"] = [d for d in body["devices"] if d not in devices[1:]]
        only.update(name="SIM port source", vendor_report={"received_ports": {"load_w": 0, "backup_w": 360}},
                    vendor_receipt={"received_at": now.isoformat(),
                                    "receipt_valid_until": (now + timedelta(minutes=5)).isoformat()})
        route.fulfill(response=response, json=body)
    page.route("**/api/fleet", fleet)
    page.reload()
    page.goto(origin + "/#overview/main")
    page.get_by_label("View", exact=True).select_option("cards")
    card = page.locator(".fleet-plant-summary").filter(has_text="SIM port source")
    expect(card).to_contain_text("0 kW")
    expect(card).to_contain_text("Backup load 360 W")
    expect(card.locator(".vendor-report-provenance")).to_have_count(0)


def test_plant_inverter_history_uses_native_calendar_in_overview_and_data(browser_page):
    page, origin = browser_page
    page.add_init_script('''window.WebSocket=class {
        constructor(){window.fixtureSocket=this;queueMicrotask(()=>this.onopen?.());}
        close(){}
    };''')
    stamped = "2026-10-13"
    calls = []
    binding_revision = ["first-revision"]
    overview_reads = []

    def overview(route):
        response = route.fetch()
        body = response.json()
        body["vendor_report"] = {**REPORT, "power_curve": []}
        body["vendor_station_history_available"] = False
        body["vendor_inverter_chart_ids"] = ["fixture-inverter"]
        body["vendor_inverter_chart_revision"] = binding_revision[0]
        overview_reads.append(binding_revision[0])
        body["equipment"]["items"] = [
            {"id": "fixture-inverter", "type": "INVERTER", "name": "SIM inverter chart"},
            {"id": "other-inverter", "type": "INVERTER", "name": "SIM other inverter"},
        ]
        route.fulfill(response=response, json=body)

    def chart(route):
        calls.append((route.request.method, route.request.url.split("/")[-2], route.request.post_data_json))
        if route.request.method == "GET":
            route.fulfill(json={"available": True, "device_id": "fixture-inverter", "timezone": "UTC+07:00",
                "today": stamped, "max_days": 31, "groups": [
                    {"id": "operation_summary", "kind": "operation", "label": "operation_summary"},
                    {"id": "grid_measurements", "kind": "operation", "label": "grid_measurements"},
                ]})
            return
        query = route.request.post_data_json
        day, group = query["day"], query["group"]
        label = "pv_power" if group == "operation_summary" else "PHASE-A:power"
        route.fulfill(json={"device_id": "fixture-inverter", "group": group, "day": day,
            "timezone": "UTC+07:00", "timestamps": [day + "T08:00:00+07:00", day + "T08:05:00+07:00"],
            "series": [{"id": label, "label": label, "unit": "W", "values": [0, 1590]}],
            "quality": "VENDOR_REPORTED", "control_eligible": False, "received_at": stamped + "T02:00:00Z"})

    def fleet(route):
        response = route.fetch()
        body = response.json()
        body["devices"][0]["id"] = "fixture-inverter"
        body["devices"][0]["name"] = "SIM inverter chart"
        route.fulfill(response=response, json=body)

    page.route("**/api/fleet", fleet)
    page.route("**/api/sites/*/overview-summary", overview)
    page.route("**/api/devices/*/charts", chart)
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    for route in ("overview", "data"):
        page.goto(origin + "/#overview/main/" + route)
        graph = page.locator(".plant-device-history")
        expect(graph).to_contain_text("SIM inverter chart")
        expect(graph).not_to_contain_text("SIM other inverter")
        expect(graph.get_by_role("button", name="Load chart", exact=True)).to_have_count(0)
        expect(graph.get_by_label("Chart day", exact=True)).to_have_value(stamped)
        expect(graph).to_contain_text("PV power")
        if route == "overview":
            graph.evaluate("node => { window.originalChart = node; window.originalShell = node.closest('.shell'); }")
            start = len(overview_reads)
            page.evaluate("window.fixtureSocket.onmessage({data: JSON.stringify({type:'reset',cursor:1000})})")
            expect(page.locator(".dashboard-chart")).to_contain_text("PV power")
            # Wait for the replacement shell so this asserts across an actual refresh.
            page.wait_for_function("""() => window.originalChart.isConnected &&
                window.originalChart.closest('.shell') !== window.originalShell""")
            assert len(overview_reads) > start
            assert graph.evaluate("node => node === window.originalChart")
            binding_revision[0] = "changed-revision"
            page.evaluate("window.fixtureSocket.onmessage({data: JSON.stringify({type:'reset',cursor:1001})})")
            page.wait_for_function("() => !window.originalChart.isConnected")
            expect(graph).to_contain_text("PV power")
    assert all(device_id == "fixture-inverter" for _, device_id, _ in calls)
    assert [body for method, _, body in calls if method == "POST"] == [
        {"group": "operation_summary", "day": stamped}] * 3
    graph.get_by_label("Measurement group", exact=True).select_option("grid_measurements")
    expect(graph).to_contain_text("Phase A")
    graph.get_by_role("button", name="Previous day", exact=True).click()
    expect(graph.get_by_label("Chart day", exact=True)).to_have_value("2026-10-12")
    page.goto(origin + "/#overview/main/overview")
    expect(graph.get_by_label("Measurement group", exact=True)).to_have_value("grid_measurements")
    expect(graph.get_by_label("Chart day", exact=True)).to_have_value("2026-10-12")
    expect(graph).to_contain_text("Phase A")
    expect(graph).not_to_contain_text("Phase B")
    assert calls[-1][2] == {"group": "grid_measurements", "day": "2026-10-12"}
    count = len(calls)
    graph.get_by_role("button", name="Open inverter report", exact=True).click()
    expect(page.get_by_label("Choose inverter", exact=True)).to_have_value("fixture-inverter")
    assert len(calls) == count
    page.get_by_role("button", name="Load report", exact=True).click()
    expect(page.get_by_label("Chart day", exact=True)).to_have_value("2026-10-12")
    expect(page.get_by_label("Measurement group", exact=True)).to_have_value("grid_measurements")
    expect(page.get_by_role("region", name="Operation monitoring")).to_contain_text("Phase A")
