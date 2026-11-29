"""Four diagram choices with isolated synthetic device receipts; no vendor I/O."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from conftest import login
from playwright.sync_api import expect


def test_flow_picker_balanced_by_card_width_in_both_languages_and_themes(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    card = page.locator('.energy-flow-card')
    expect(card.locator('.flow-view-button')).to_have_count(4)
    expect(card.get_by_role('button', name='Expand: Energy flow', exact=True)).to_have_count(1)
    expect(card.get_by_role('button', name='Fullscreen', exact=True)).to_have_count(0)
    # Retain the real shared component; only size its host in this synthetic
    # fixture. A wide viewport with a narrow card must still use two columns.
    output = Path('work/qa-goodwe-flow-picker')
    output.mkdir(parents=True, exist_ok=True)
    labels = {
        'en': ['Perspective model', 'Power flow', 'Plant diagram', 'Inverter diagram'],
        'vi': ['Mô hình phối cảnh', 'Sơ đồ dòng điện', 'Sơ đồ nhà máy', 'Biến tần'],
    }
    for language, names in labels.items():
        page.reload()
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option(language)
        expect(card.locator('.flow-view-button')).to_have_count(4)
        expect(card.locator('.flow-view-button span')).to_have_text(names)
        card.evaluate('el => document.body.replaceChildren(el)')
        for theme in ('light', 'dark'):
            page.evaluate('theme => document.documentElement.dataset.theme=theme', theme)
            for viewport, width, columns in ((1440, 584, 2), (1440, 660, 4), (1440, 960, 4), (390, 366, 2)):
                page.set_viewport_size({'width': viewport, 'height': 1000})
                card.evaluate('(el,width) => el.style.width=`${width}px`', width)
                picker = card.locator('.flow-view-picker')
                boxes = [button.bounding_box() for button in picker.get_by_role('button').all()]
                assert all(box and box['height'] >= 44 for box in boxes)
                assert max(box['width'] for box in boxes) - min(box['width'] for box in boxes) < 1
                assert abs(boxes[0]['y'] - boxes[1]['y']) < 1
                assert (boxes[2]['y'] > boxes[0]['y'] + 40) == (columns == 2)
                assert abs(boxes[2]['y'] - boxes[3]['y']) < 1
                assert picker.evaluate('el=>el.scrollWidth<=el.clientWidth+1')
                assert picker.locator('span').evaluate_all(
                    'els=>els.every(el=>el.scrollWidth<=el.clientWidth+1)')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                for button in picker.get_by_role('button').all():
                    button.click()
                    expect(button).to_have_attribute('aria-pressed', 'true')
                    expect(picker.locator('[aria-pressed="true"]')).to_have_count(1)
                picker.get_by_role('button', name=names[2], exact=True).click()
                if language == 'vi':
                    card.screenshot(path=str(output / f'flow-{theme}-{width}.png'))
    assert page.request.get(origin + '/api/commands').json() == []


def test_four_views_isolate_inverter_receipts_and_follow_theme(browser_page):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    meta = {'quality': 'VENDOR_REPORTED', 'received_at': now.isoformat(),
            'receipt_valid_until': (now + timedelta(minutes=5)).isoformat(),
            'receipt_expired': False, 'measurement_fresh': False}

    def overview(route):
        response = route.fetch()
        body = response.json()
        body['equipment']['items'] = [
            {'id': 'scope-a', 'type': 'INVERTER', 'name': 'Fixture A'},
            {'id': 'scope-b', 'type': 'INVERTER', 'name': 'Fixture B'},
        ]
        body['vendor_report'] = None
        body['energy_flow'] = {'pv_w': 987000, 'channels': {'pv_w': meta}}
        route.fulfill(response=response, json=body)

    failed = [False]

    def device(route):
        if failed[0]:
            route.fulfill(status=403, json={'detail': 'test_scope_revoked'})
            return
        watts = 0 if route.request.url.endswith('scope-a') else 12000
        route.fulfill(json={'energy_flow': {'pv_w': watts, 'inverter_ac_w': watts + 500,
            'channels': {'pv_w': meta, 'inverter_ac_w': meta}}})

    page.route('**/api/sites/*/overview-summary', overview)
    page.route('**/api/journal/realtime/scope-*', device)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    root = page.locator('solar-energy-flow')
    for name in ('Perspective model', 'Power flow', 'Plant diagram', 'Inverter diagram'):
        expect(root.get_by_role('button', name=name, exact=True)).to_be_visible()
    root.get_by_role('button', name='Inverter diagram', exact=True).click()
    expect(root).to_have_attribute('data-scope', 'device')
    expect(root.locator('.node-solar .power-value')).to_have_text('0 W')
    expect(root.locator('.node-load .power-value')).to_have_text('500 W')
    expect(root.locator('.node-load')).to_contain_text('AC output')
    expect(root).not_to_contain_text('987')
    expect(root.locator('.power-branch.is-active')).to_have_count(0)
    picker = root.get_by_label('Diagram inverter', exact=True)
    picker.select_option('scope-b')
    expect(root.locator('.node-solar .power-value')).to_have_text('12 kW')
    expect(root.locator('.node-load .power-value')).to_have_text('12.5 kW')
    failed[0] = True
    picker.select_option('scope-a')
    expect(root).to_contain_text('Unable to read inverter')
    expect(root.locator('.node-load .power-value')).to_have_text('—')
    expect(root.locator('.node-solar .power-value')).to_have_text('—')
    root.get_by_role('button', name='Plant diagram', exact=True).click()
    expect(root).to_have_attribute('data-scope', 'plant')
    expect(root.locator('.node-solar .power-value')).to_have_text('987 kW')
    expect(root.get_by_label('Diagram inverter')).to_be_hidden()
    root.get_by_role('button', name='Power flow', exact=True).click()
    stage = root.locator('.power-flow-stage')
    light = stage.evaluate('el=>getComputedStyle(el).backgroundColor')
    for theme in ('light', 'dark'):
        page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
        colors = stage.evaluate('''el=>{
          const token=document.createElement('span');token.style.backgroundColor='var(--monitor-surface)';
          el.append(token);const expected=getComputedStyle(token).backgroundColor;token.remove();
          return {actual:getComputedStyle(el).backgroundColor,expected};
        }''')
        assert colors['actual'] == colors['expected']
    assert colors['actual'] != light
    assert page.request.get(origin + '/api/commands').json() == []


def test_single_inverter_readings_reach_dashboard_without_plant_flow_claim(browser_page):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    receipt = {"received_at": now.isoformat(), "receipt_valid_until": (now + timedelta(minutes=5)).isoformat()}
    ports = {"load_w": 1200, "backup_w": 110, "battery1_soc": 0}

    def overview(route):
        response = route.fetch()
        body = response.json()
        body["equipment"]["items"] = [{
            "id": "scope-only", "type": "INVERTER", "name": "Fixture port source",
            "vendor_receipt": receipt, "vendor_report": {"received_pv_input_w": 2000, "received_ports": ports},
        }]
        body["energy_flow"] = {"channels": {}}
        body["vendor_report"] = None
        route.fulfill(response=response, json=body)

    page.route("**/api/sites/*/overview-summary", overview)
    values = {"pv_w": 2000, "inverter_load_w": 1200, "eps_w": 110, "battery_soc": 0, "grid_magnitude_w": 15}
    page.route("**/api/journal/realtime/scope-only", lambda r: r.fulfill(json={"energy_flow": {
        **values, "reported_port_scope": "inverter",
        "channels": {key: {**receipt, "quality": "VENDOR_REPORTED"} for key in values},
    }}))
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#overview/main/overview")
    tiles = page.locator(".site-metrics")
    expect(tiles).to_contain_text("Fixture port source")
    expect(tiles).to_contain_text("2 kW")
    expect(tiles).to_contain_text("Backup load 110 W")
    expect(tiles).to_contain_text("0 %")
    flow = page.locator("solar-energy-flow")
    expect(flow).to_have_attribute("data-scope", "device")
    expect(flow.locator(".node-load")).to_contain_text("Load port")
    expect(flow.locator(".node-grid")).to_contain_text("Power magnitude")
    expect(flow.locator(".power-branch.is-active")).to_have_count(0)
    flow.get_by_role("button", name="Plant diagram", exact=True).click()
    expect(flow.locator(".node-load .power-value")).to_have_text("—")
