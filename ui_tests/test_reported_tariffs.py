"""Synthetic tariff/SOC/power contracts, isolated from real accounts and devices."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect

DAY = "2020-01-01"


def prices(seconds=300):
    now = datetime.now(UTC)
    return {
        "day": DAY,
        "source_timezone": "UTC+07:00",
        "currency": "EUR",
        "quality": "VENDOR_REPORTED",
        "control_eligible": False,
        "received_at": now.isoformat(),
        "receipt_valid_until": (now + timedelta(seconds=seconds)).isoformat(),
        "points": [
            {"timestamp": DAY + "T00:00:00Z", "values": {"buy": 0, "sell": -0.15}},
            {"timestamp": DAY + "T00:01:00Z", "values": {"buy": 0.00001, "sell": None}},
            {"timestamp": DAY + "T00:02:00Z", "values": {"buy": 0.25, "sell": 0.1}},
        ],
    }


def open_panel(page, origin, *, cached=None, fetch=None):
    def overview(route):
        response = route.fetch()
        body = response.json()
        body["vendor_report"] = {
            "source_clock": DAY + "T07:03:00",
            "source_timezone": "UTC+07:00",
            "power_curve": [
                {
                    "timestamp": DAY + "T00:00:00Z",
                    "values": {"pv_w": 0, "battery_w": -1200, "battery_soc": 41},
                },
                {"timestamp": DAY + "T00:02:00Z", "values": {"pv_w": 3000, "battery_soc": 43}},
                {"timestamp": DAY + "T00:03:00Z", "values": {"pv_w": 4000, "battery_soc": 44}},
            ],
        }
        route.fulfill(response=response, json=body)

    posts = []

    def tariff(route):
        if route.request.method == "POST":
            posts.append(route.request.post_data_json)
            if fetch:
                fetch(route)
            else:
                route.fulfill(json=prices())
        else:
            route.fulfill(
                json={
                    "day": DAY,
                    "tariff_curve": cached,
                    "fetch_available": True,
                    "fetch_min_day": DAY,
                    "fetch_max_day": "2020-01-03",
                }
            )

    page.route("**/api/sites/*/overview-summary", overview)
    page.route("**/api/sites/*/tariff-curve*", tariff)
    page.route("**/api/sites/*/tariff-curve/fetch", tariff)
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#overview/main/overview")
    panel = page.locator(".station-history-panel")
    expect(panel.get_by_role("button", name="Load tariffs", exact=True)).to_be_visible()
    return panel, posts


def test_explicit_price_read_two_panels_shared_cursor_without_borrowed_values(browser_page):
    page, origin = browser_page
    panel, posts = open_panel(page, origin)
    expect(panel.locator('[data-panel="tariff"]')).to_contain_text("No tariff data")
    assert posts == []
    panel.get_by_role("button", name="Load tariffs", exact=True).click()
    expect(panel.locator(".power-chart-trace.price-buy path")).to_have_count(1)
    expect(panel.locator('[data-panel="power"] .generation')).to_have_count(1)
    expect(panel.locator('[data-panel="tariff"] .self-use')).to_have_count(1)
    expect(panel.locator('[data-panel="tariff"]')).to_contain_text("€/kWh")
    hit = panel.get_by_role("slider")
    hit.focus()
    hit.press("Home")
    tip = panel.get_by_role("tooltip")
    expect(tip).to_contain_text("0 €/kWh")
    expect(tip).to_contain_text("-0.15 €/kWh")
    expect(tip).to_contain_text("-1.2 kW")
    hit.press("ArrowRight")
    expect(tip).to_contain_text("07:01")
    expect(tip).to_contain_text("0.00001 €/kWh")
    expect(tip.locator("dd").first).to_have_text("—")
    hit.press("End")
    expect(tip).to_contain_text("07:03")
    expect(tip.locator("dd").last).to_have_text("—")
    hit.press("Escape")
    panel.get_by_role("button", name="Data table", exact=True).click()
    expect(panel.get_by_role("columnheader", name="Import tariff (€/kWh)", exact=True)).to_be_visible()
    expect(panel.locator("tbody tr")).to_have_count(4)
    assert posts == [{"day": DAY}]
    assert page.request.get(origin + "/api/commands").json() == []


def test_prices_expire_independently_and_never_refetch_on_their_own(browser_page):
    page, origin = browser_page
    page.clock.install()
    panel, posts = open_panel(page, origin, cached=prices(10))
    expect(panel.locator(".power-chart-trace.price-buy")).to_have_count(1)
    page.clock.run_for(11001)
    expect(panel.locator(".power-chart-trace.price-buy")).to_have_count(0)
    expect(panel.locator('[data-panel="tariff"]')).to_contain_text("No tariff data")
    expect(panel.locator('[data-panel="power"] .generation')).to_have_count(1)
    assert posts == []


def test_late_price_response_cannot_restore_old_live_chart_beneath_history_day(browser_page):
    page, origin = browser_page
    pending = []
    panel, posts = open_panel(page, origin, fetch=lambda route: pending.append(route))
    page.route(
        "**/api/sites/*/station-history*",
        lambda route: route.fulfill(
            json={
                "day": "2019-12-31",
                "source_clock": "2019-12-31",
                "source_timezone": "UTC+07:00",
                "available_dates": ["2019-12-31"],
                "power_curve": [],
            }
        ),
    )
    panel.get_by_role("button", name="Load tariffs", exact=True).click()
    panel.get_by_role("button", name="Saved history", exact=True).click()
    expect(panel.locator(".station-history-content .power-chart-toolbar")).to_contain_text("2019-12-31")
    assert len(pending) == 1
    pending[0].fulfill(json=prices())
    expect(panel.locator(".power-chart-trace.price-buy")).to_have_count(0)
    expect(panel.locator(".station-history-content .power-chart-toolbar")).to_contain_text("2019-12-31")
    assert len(posts) == 1


def test_failed_explicit_read_clears_prices_and_does_not_replay_or_echo_details(browser_page):
    page, origin = browser_page
    panel, posts = open_panel(
        page,
        origin,
        cached=prices(),
        fetch=lambda route: route.fulfill(status=409, json={"detail": "PRIVATE_CANARY"}),
    )
    expect(panel.locator(".power-chart-trace.price-buy")).to_have_count(1)
    panel.get_by_role("button", name="Load tariffs", exact=True).click()
    expect(panel.get_by_role("status")).to_contain_text("Tariffs unavailable.")
    expect(panel).not_to_contain_text("PRIVATE_CANARY")
    expect(panel.locator(".power-chart-trace.price-buy")).to_have_count(0)
    expect(panel.locator('[data-panel="power"] .generation')).to_have_count(1)
    assert len(posts) == 1


@pytest.mark.parametrize("language,theme,width", [("en", "light", 1600), ("vi", "dark", 430)])
def test_global_theme_labels_and_narrow_plot_scroll_without_page_overflow(
    browser_page, language, theme, width
):
    page, origin = browser_page
    panel, posts = open_panel(page, origin, cached=prices())
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    page.set_viewport_size({"width": width, "height": 1000})
    expect(panel.locator('[data-panel="tariff"]')).to_contain_text(
        "Giá điện & SOC" if language == "vi" else "Tariffs & SOC"
    )
    expect(panel.locator(".power-chart-trace.price-buy")).to_have_count(1)
    if language == "vi":
        expect(panel.get_by_role("button", name="Công suất pin", exact=True)).to_have_attribute(
            "title", "Dương: sạc pin. Âm: xả pin."
        )
        expect(panel.locator(".power-chart-peaks")).to_contain_text("Công suất PV cực đại")
        expect(panel.locator(".power-chart-peaks")).not_to_contain_text("Pin (+ sạc / − xả)")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
    if width < 700:
        assert panel.locator(".power-chart-plot").evaluate("e=>e.scrollWidth>e.clientWidth")
    color = panel.locator(".price-buy path").evaluate("e=>getComputedStyle(e).stroke")
    assert color not in ("none", "rgb(0, 0, 0)")
    page.get_by_role(
        "button",
        name="Phóng to: Công suất trong ngày" if language == "vi" else "Expand: Power today",
        exact=True,
    ).click()
    ratio = panel.locator(".station-power-svg").evaluate(
        "e=>e.getBoundingClientRect().width/e.getBoundingClientRect().height"
    )
    assert abs(ratio - 900 / 540) < 0.02
    output = Path("work/qa-gw45")
    output.mkdir(parents=True, exist_ok=True)
    panel.screenshot(path=str(output / f"tariff-panels-{language}-{theme}-{width}.png"))
    assert posts == []


@pytest.mark.parametrize(
    "change", [{"currency": None}, {"day": "2019-12-31"}, {"source_timezone": "UTC+08:00"}]
)
def test_unqualified_prices_never_borrow_currency_or_other_day_source(browser_page, change):
    page, origin = browser_page
    panel, posts = open_panel(page, origin, cached={**prices(), **change})
    expect(panel.locator(".power-chart-trace.price-buy")).to_have_count(0)
    expect(panel.locator('[data-panel="power"] .generation')).to_have_count(1)
    assert posts == []
