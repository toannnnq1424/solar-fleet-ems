"""Topology identity and freshness contracts using only the isolated UI fixture."""

from datetime import UTC, datetime, timedelta

import pytest
from conftest import login
from playwright.sync_api import expect

LONG_NAME = "Workshop roof · " + "LongEquipmentName" * 10
ORDER = ["sim-custom", "sim-inv2", "sim-inv10", "sim-bank", "sim-battery",
         "sim-logger10", "sim-logger2", "sim-meter"]
SERIALS = ["CUSTOM1", "INV2", "INV10", "BANK1", "BAT1", "LOG10", "LOG2", "MTR1"]


def words(lang):
    if lang == "vi":
        return {
            "titles": [LONG_NAME, "Biến tần 1", "Biến tần 2", "Cụm pin 1", "Pin 1",
                       "Bộ ghi dữ liệu 1", "Bộ ghi dữ liệu 2", "Công tơ 1"],
            "groups": ["Biến tần", "Cụm pin", "Pin", "Bộ ghi dữ liệu", "Công tơ"],
            "find": "Tìm thiết bị", "type": "Loại thiết bị", "all": "Tất cả thiết bị",
            "connections": "Kết nối", "viewing": "Thiết bị đang xem",
            "records": "Hồ sơ kết nối", "open": "Mở chi tiết thiết bị", "power": "Công suất",
        }
    return {
        "titles": [LONG_NAME, "Inverter 1", "Inverter 2", "Battery bank 1", "Battery 1",
                   "Data logger 1", "Data logger 2", "Meter 1"],
        "groups": ["Inverter", "Battery bank", "Battery", "Data logger", "Meter"],
        "find": "Find equipment", "type": "Equipment type", "all": "All equipment",
        "connections": "Connections", "viewing": "Viewing equipment",
        "records": "Connection records", "open": "Open equipment details", "power": "Power",
    }


def topology_payload(now=None, ttl_seconds=300):
    now = now or datetime.now(UTC)
    channel = {
        "quality": "GOOD", "source": "SIMULATOR",
        "source_timestamp": (now - timedelta(seconds=1)).isoformat(),
        "valid_until": (now + timedelta(seconds=ttl_seconds)).isoformat(),
    }
    base = {"site_id": "SIM-SITE-0", "status": "UNKNOWN", "vendor": None, "brand": None,
            "power_kw": None, "soc_pct": None, "identity": None}
    nodes = [
        {**base, "id": "sim-meter", "type": "SMART_METER", "name": "SMART_METER",
         "serial_number": "MTR1", "model": "Huawei meter model fixture"},
        {**base, "id": "sim-inv10", "type": "INVERTER", "name": "  INV10  ",
         "serial": "INV10", "model": "GoodWe model fixture", "vendor_report": {"ac_kw": 2.75},
         "vendor_receipt": {"received_at": now.isoformat(), "receipt_expired": False,
                            "receipt_valid_until": (now + timedelta(seconds=ttl_seconds)).isoformat()}},
        {**base, "id": "sim-logger2", "type": "LOGGER", "name": "LOGGER",
         "serial_number": "LOG2", "identity": {"vendor": "Declared logger vendor", "model": "Logger identity fixture"}},
        {**base, "id": "sim-bank", "type": "BATTERY_BANK", "name": " ", "vendor_id": "BANK1"},
        {**base, "id": "sim-custom", "type": "INVERTER", "name": LONG_NAME, "serial": "CUSTOM1"},
        {**base, "id": "sim-inv2", "type": "INVERTER", "name": None, "serial": "INV2",
         "model": "SYNTH model two", "power_kw": 0, "soc_pct": 54,
         "reading_channels": {"power_kw": {**channel}, "soc_pct": {**channel}}},
        {**base, "id": "sim-battery", "type": "BAT_SYS", "name": "BAT_SYS", "serial": "BAT1",
         "power_kw": 19, "soc_pct": 77, "reading_channels": {},
         "vendor_report": {"soc_pct": 92}, "reported_information": {
             "source": "VENDOR_REPORTED", "control_eligible": False,
             "information_read": True, "reported_model": "Reported pack fixture"}},
        {**base, "id": "sim-logger10", "type": "DATA_LOGGER", "name": "DATA_LOGGER", "vendor_id": "LOG10"},
    ]
    return {
        "site": {"id": "SIM-SITE-0", "name": "Synthetic topology plant"}, "nodes": nodes,
        "edges": [
            {"source": "sim-inv10", "target": "sim-meter", "connection": "AC"},
            {"source": "sim-bank", "target": "sim-inv10", "connection": "DC"},
            {"source": "sim-custom", "target": "sim-inv10", "connection": "RS485"},
        ],
        "records": [{"id": "SIM-LINKS"}], "validation": {},
    }


def open_topology(page, origin, lang, payload):
    reads = []

    def topology(route):
        reads.append(route.request.url)
        route.fulfill(json=payload)

    page.route("**/topology-detail", topology)
    login(page, origin, "ui-admin")
    page.add_init_script(f"localStorage.setItem('solar-fleet-language', '{lang}')")
    page.goto(origin + "/#topology/main")
    page.reload()
    expect(page.locator(".system-equipment-card")).to_have_count(len(ORDER))
    return reads


def card(page, key):
    return page.locator(f'.system-equipment-card[data-device-id="{key}"]')


def fact(page, label):
    return page.locator(".system-topology-inspector .fact").filter(
        has=page.locator(":scope > span", has_text=label)
    ).locator(":scope > b")


@pytest.mark.parametrize("lang,width", [("en", 1440), ("vi", 390)])
def test_catalog_labels_group_order_and_keyboard_selection(browser_page, lang, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    payload = topology_payload()
    open_topology(page, origin, lang, payload)
    text = words(lang)
    cards = page.locator(".system-equipment-card")
    expect(cards.locator(":scope > strong")).to_have_text(text["titles"])
    assert cards.evaluate_all("nodes => nodes.map(node => node.dataset.deviceId)") == ORDER
    expect(page.locator(".system-group-heading h3")).to_have_text(text["groups"])
    expect(page.get_by_label(text["type"], exact=True).locator("option")).to_have_text(
        [text["all"], *text["groups"]]
    )
    for index, key in enumerate(ORDER):
        expect(card(page, key).locator(":scope > small")).to_contain_text(SERIALS[index])
        expect(card(page, key)).to_have_accessible_name(f'{text["titles"][index]} · {SERIALS[index]}')
    expect(card(page, "sim-custom")).to_have_attribute("title", LONG_NAME + " · CUSTOM1")
    assert card(page, "sim-custom").locator(':scope > strong').evaluate(
        'node => node.getBoundingClientRect().height <= parseFloat(getComputedStyle(node).lineHeight) * 2 + 1'
    )
    card(page, "sim-inv10").press("Space")
    expect(card(page, "sim-inv10")).to_be_focused()
    expect(card(page, "sim-inv10")).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".system-topology-inspector h3")).to_have_text(text["titles"][2])
    expect(fact(page, "Số sê-ri" if lang == "vi" else "Serial number")).to_have_text("INV10")
    # A vendor-like model is not evidence for a vendor badge or vendor identity.
    expect(fact(page, "Hãng" if lang == "vi" else "Vendor")).to_have_text("—")
    expect(fact(page, "Model")).to_have_text("GoodWe model fixture")
    expect(fact(page, text["power"])).to_contain_text(
        "AC · hãng báo cáo" if lang == "vi" else "AC · vendor reported"
    )
    expect(page.locator(".system-topology-inspector > .badge")).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

    payload["nodes"].reverse()
    page.reload()
    expect(cards.locator(":scope > strong")).to_have_text(text["titles"])
    assert cards.evaluate_all("nodes => nodes.map(node => node.dataset.deviceId)") == ORDER
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("lang", ["en", "vi"])
def test_raw_identity_model_search_and_type_filters_keep_ordinals(browser_page, lang):
    page, origin = browser_page
    open_topology(page, origin, lang, topology_payload())
    text = words(lang)
    search = page.get_by_label(text["find"], exact=True)
    cards = page.locator(".system-equipment-card")
    cases = [
        ("inv10", "sim-inv10", text["titles"][2]),
        ("GOODWE MODEL FIXTURE", "sim-inv10", text["titles"][2]),
        ("sim-inv2", "sim-inv2", text["titles"][1]),
        ("Logger identity fixture", "sim-logger2", text["titles"][6]),
        ("Reported pack fixture", "sim-battery", text["titles"][4]),
        ("BAT_SYS", "sim-battery", text["titles"][4]),
        ("MTR1", "sim-meter", text["titles"][7]),
        ("BANK1", "sim-bank", text["titles"][3]),
        ("Workshop roof", "sim-custom", LONG_NAME),
    ]
    for query, key, title in cases:
        search.fill(query)
        expect(cards).to_have_count(1)
        expect(card(page, key).locator("strong")).to_have_text(title)
        expect(page.locator(".system-topology-inspector h3")).to_have_text(title)
        expect(search).to_be_focused()
    search.fill("")
    types = page.get_by_label(text["type"], exact=True)
    types.select_option("logger")
    expect(cards.locator("strong")).to_have_text(text["titles"][5:7])
    search.fill("LOG2")
    expect(cards.locator("strong")).to_have_text(text["titles"][6])
    search.fill("INV10")
    expect(cards).to_have_count(0)
    expect(page.locator(".system-topology-counts")).to_contain_text("0 / 8")
    search.fill("")
    types.select_option("inverter")
    expect(cards.locator("strong")).to_have_text(text["titles"][:3])
    search.fill("INV10")
    expect(cards.locator("strong")).to_have_text(text["titles"][2])
    types.select_option("")
    search.fill("")
    expect(cards.locator("strong")).to_have_text(text["titles"])
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("lang,width", [("en", 1440), ("vi", 390)])
def test_selector_diagram_records_and_details_use_same_labels_and_exact_ids(browser_page, lang, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    open_topology(page, origin, lang, topology_payload())
    text = words(lang)
    labels = [f"{title} · {serial}" for title, serial in zip(text["titles"], SERIALS, strict=True)]
    card(page, "sim-inv10").press("Enter")
    page.get_by_role("button", name=text["connections"], exact=True).click()
    picker = page.get_by_label(text["viewing"], exact=True)
    expect(picker.locator("option")).to_have_text(labels)
    assert picker.locator("option").evaluate_all("nodes => nodes.map(node => node.value)") == ORDER
    picker.select_option("sim-inv10")
    expect(picker).to_be_focused()
    expect(picker).to_have_value("sim-inv10")
    expect(page.locator(".system-link-path")).to_have_count(3)
    for key, index in [("sim-inv10", 2), ("sim-meter", 7), ("sim-bank", 3), ("sim-custom", 0)]:
        node = page.locator(f'.system-link-node[data-device-id="{key}"]').first
        expect(node).to_have_accessible_name(labels[index])
        expect(node.locator("title")).to_have_text(labels[index])
        expect(node.locator(".system-svg-name")).to_have_text(
            LONG_NAME[:26] + "…" if key == "sim-custom" else text["titles"][index]
        )
        expect(node.locator("text").nth(2)).to_have_text(SERIALS[index])
    assert page.locator(".system-link-path").evaluate_all(
        "nodes => nodes.map(node => [node.dataset.source, node.dataset.target])"
    ) == [["sim-inv10", "sim-meter"], ["sim-bank", "sim-inv10"], ["sim-custom", "sim-inv10"]]
    page.get_by_text(text["records"] + " · 1", exact=True).click()
    records = page.locator(".system-topology-records").first.locator("tbody tr")
    assert records.evaluate_all("rows => rows.map(row => [...row.cells].map(cell => cell.textContent))") == [
        [labels[2], labels[7], "AC"], [labels[3], labels[2], "DC"], [labels[0], labels[2], "RS485"],
    ]

    # Filter only one endpoint; activating its visible peer still selects that exact ID.
    page.get_by_label(text["find"], exact=True).fill("INV10")
    meter = page.locator('.system-link-node[data-device-id="sim-meter"]')
    meter.press("Space")
    expect(meter).to_be_focused()
    expect(picker).to_have_value("sim-meter")
    expect(page.get_by_label(text["find"], exact=True)).to_have_value("")
    expect(page.locator(".system-topology-inspector h3")).to_have_text(text["titles"][7])
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

    # Fulfil a synthetic detail response after observing the unchanged target URL.
    detail = page.request.get(origin + "/api/devices/SIM-DEVICE-0").json()
    page.route("**/api/devices/sim-meter", lambda route: route.fulfill(json=detail))
    page.route("**/api/devices/sim-meter/history", lambda route: route.fulfill(json={"samples": []}))
    page.route("**/api/journal/realtime/sim-meter", lambda route: route.fulfill(json={"energy_flow": {}}))
    with page.expect_request(origin + "/api/devices/sim-meter") as request:
        page.get_by_role("button", name=text["open"], exact=True).click()
    assert request.value.method == "GET"
    expect(page.get_by_role("dialog")).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("lang", ["en", "vi"])
def test_power_and_soc_expire_without_requests_or_replacing_focused_topology(browser_page, lang):
    page, origin = browser_page
    # This case isolates deadline timers, with no source invalidations. The
    # mounted-refresh suite separately drives real READY/changes/reset packets.
    page.add_init_script("""window.WebSocket=class {
      constructor(){queueMicrotask(()=>this.onopen?.());}
      close(){this.onclose?.({code:1000});}
    };""")
    now = datetime(2026, 10, 23, 3, tzinfo=UTC)
    page.clock.install(time=now - timedelta(seconds=1))
    page.clock.pause_at(now)
    reads = open_topology(page, origin, lang, topology_payload(now, ttl_seconds=5))
    text = words(lang)
    card(page, "sim-inv2").click()
    expect(card(page, "sim-inv2").locator(".system-equipment-card-foot b")).to_have_text("0 kW")
    expect(fact(page, text["power"]).locator("b")).to_have_text("0 kW")
    expect(fact(page, text["power"])).to_contain_text(
        "PV · số đo chuẩn hóa" if lang == "vi" else "PV · normalized reading"
    )
    expect(fact(page, "SOC")).to_have_text("54 %")
    expect(card(page, "sim-inv10").locator(".system-equipment-card-foot b")).not_to_have_text("—")
    expect(card(page, "sim-battery").locator(".system-equipment-card-foot b")).to_have_text("—")
    page.locator(".system-topology-source summary").click()
    expect(page.locator(".system-topology-source")).to_contain_text(
        "thời điểm đo nguồn chưa được xác minh" if lang == "vi" else "source measurement time is unverified"
    )
    search = page.get_by_label(text["find"], exact=True)
    search.focus()
    page.locator(".system-topology-body").evaluate("node => node.dataset.expiryCanary = 'mounted'")
    read_count = len(reads)
    page.clock.fast_forward(6000)
    expect(search).to_be_focused()
    expect(page.locator(".system-topology-body")).to_have_attribute("data-expiry-canary", "mounted")
    expect(card(page, "sim-inv2").locator(".system-equipment-card-foot b")).to_have_text("—")
    expect(card(page, "sim-inv10").locator(".system-equipment-card-foot b")).to_have_text("—")
    expect(fact(page, text["power"]).locator("b")).to_have_text("—")
    expect(fact(page, "SOC")).to_have_text("—")
    assert len(reads) == read_count
    card(page, "sim-battery").click()
    expect(fact(page, "SOC")).to_have_text("—")
    expect(fact(page, "Model")).to_contain_text("Reported pack fixture")
    assert page.request.get(origin + "/api/commands").json() == []
