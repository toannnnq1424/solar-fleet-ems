"""Shared-shell geometry and keyboard contracts on the isolated SIMULATOR.

Status copy is injected into the existing label after the fixture connects:
these tests cover layout of both states, not WebSocket reconnect behavior.
"""

import pytest
from conftest import login
from playwright.sync_api import expect

LABELS = {
    "vi": {
        "site": "SIMULATOR Nhà máy điện mặt trời khu công nghiệp phía Đông mở rộng giai đoạn hai",
        "account": "SIMULATOR-tài-khoản-quản-trị-vận-hành-khu-vực-phía-Nam-rất-dài",
        "connected": "Đã kết nối cập nhật màn hình",
        "disconnected": "Kết nối UI: DISCONNECTED",
        "menu": "Menu tài khoản",
    },
    "en": {
        "site": "SIMULATOR Eastern industrial estate solar plant expansion phase two with a long name",
        "account": "SIMULATOR-regional-operations-administrator-with-a-very-long-account-label",
        "connected": "Screen updates connected",
        "disconnected": "UI connection: DISCONNECTED",
        "menu": "Account menu",
    },
}


def long_shell_labels(page, labels):
    def account(route):
        response = route.fetch()
        data = response.json()
        if "user" in data:
            data["user"]["id"] = labels["account"]
        route.fulfill(response=response, json=data)

    def fleet(route):
        response = route.fetch()
        data = response.json()
        for site in data["sites"]:
            site.update(name=labels["site"], account_label=labels["account"])
        route.fulfill(response=response, json=data)

    page.route("**/api/me", account)
    page.route("**/api/fleet", fleet)


def assert_header_geometry(page, status, width):
    # Update and measure in one task so a fixture refresh cannot change the copy
    # between injection and measurement. No style overrides or duplicate shell.
    geometry = page.locator(".topbar").evaluate(
        """(bar, status) => {
      const label = bar.querySelector('.stream-status');
      label.textContent = status;
      const box = node => {
        const r = node.getBoundingClientRect();
        return {left:r.left, right:r.right, top:r.top, bottom:r.bottom,
                width:r.width, height:r.height};
      };
      const visible = [...bar.children].filter(node => node.getClientRects().length);
      const range = document.createRange();
      range.selectNodeContents(label);
      const rects = [...range.getClientRects()].map(r => ({top:r.top, bottom:r.bottom}));
      return {
        header:box(bar), status:box(label), text:label.textContent,
        lines:new Set(rects.map(r => Math.round(r.top))).size,
        textWidth:range.getBoundingClientRect().width,
        children:visible.map(box),
        controls:visible.filter(node => node.matches('button, select')).map(box),
        pageWidth:document.documentElement.scrollWidth,
        headerWidth:bar.scrollWidth,
        clientWidth:bar.clientWidth,
        statusFont:parseFloat(getComputedStyle(label).fontSize),
        lineHeight:parseFloat(getComputedStyle(label).lineHeight),
      };
    }""",
        status,
    )
    assert geometry["text"] == status
    assert geometry["lines"] == 1, geometry
    assert geometry["statusFont"] >= 12, geometry
    assert geometry["status"]["height"] <= geometry["lineHeight"] + 1, geometry
    assert geometry["textWidth"] <= geometry["status"]["width"] + 1, geometry
    assert geometry["pageWidth"] <= width + 1, geometry
    assert geometry["headerWidth"] <= geometry["clientWidth"] + 1, geometry
    assert geometry["header"]["height"] <= (112 if width <= 1280 else 72), geometry
    header = geometry["header"]
    for child in geometry["children"]:
        assert child["left"] >= header["left"] - 1, geometry
        assert child["right"] <= header["right"] + 1, geometry
        assert child["top"] >= header["top"] - 1, geometry
        assert child["bottom"] <= header["bottom"] + 1, geometry
    for control in geometry["controls"]:
        assert control["width"] >= 36 and control["height"] >= 36, geometry
    for index, a in enumerate(geometry["children"]):
        for b in geometry["children"][index + 1 :]:
            assert (
                a["right"] <= b["left"] + 1
                or b["right"] <= a["left"] + 1
                or a["bottom"] <= b["top"] + 1
                or b["bottom"] <= a["top"] + 1
            ), geometry


def assert_header_keyboard(page, account_name):
    controls = page.locator(".topbar button:visible, .topbar select:visible")
    # Enter the first control via Tab, then follow the actual DOM tab sequence.
    controls.first.focus()
    page.keyboard.press("Shift+Tab")
    for control in controls.all():
        page.keyboard.press("Tab")
        expect(control).to_be_focused()
        assert control.evaluate("""node => {
          const style = getComputedStyle(node);
          return node.matches(':focus-visible') && style.outlineStyle !== 'none'
                 && parseFloat(style.outlineWidth) >= 2;
        }""")
        assert control.evaluate("node => node.getAttribute('aria-label') || node.textContent.trim()"), (
            "Header controls need accessible names"
        )
    # The account control must still reveal the full identity when it is hidden
    # on compact screens or ellipsized on desktop.
    page.keyboard.press("Enter")
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    expect(dialog).to_contain_text(account_name)
    page.keyboard.press("Escape")
    expect(dialog).not_to_be_visible()


@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("connection", ["connected", "disconnected"])
@pytest.mark.parametrize("width", [390, 840, 1024, 1440])
def test_shared_topbar_reflows_with_long_labels(browser_page, language, connection, width):
    page, origin = browser_page
    labels = LABELS[language]
    long_shell_labels(page, labels)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.locator(".topbar .scope select").select_option("SIM-SITE-0")
    page.set_viewport_size({"width": width, "height": 950})

    for route in ("overview/inbox", "settings/main/connections"):
        page.goto(origin + "/#" + route)
        expect(page.locator("#content .progress-loading")).to_have_count(0)
        expect(page.locator("#content")).not_to_be_empty()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(page.locator(".stream-status")).to_have_text(labels["connected"])
        expect(page.locator(".topbar")).to_have_count(1)
        expect(page.locator(".shell > .sidebar")).to_have_count(1)
        expect(page.locator('link[rel="stylesheet"]')).to_have_count(1)
        expect(page.locator("style, .topbar [style]")).to_have_count(0)
        scope = page.locator(".topbar .scope select")
        expect(scope).to_have_value("SIM-SITE-0")
        expect(scope.locator("option:checked")).to_contain_text(labels["site"])
        expect(scope.locator("option:checked")).not_to_contain_text(labels["account"])
        expect(page.locator(".topbar .account b")).to_have_text(labels["account"])
        expect(page.get_by_role("button", name=labels["menu"], exact=True)).to_be_in_viewport()

        sidebar = page.locator(".shell > .sidebar")
        mobile_menu = page.locator(".topbar .mobile-nav-toggle")
        if width == 390:
            expect(sidebar).not_to_be_visible()
            expect(mobile_menu).to_be_visible()
            mobile_menu.focus()
            mobile_menu.press("Enter")
            expect(mobile_menu).to_have_attribute("aria-expanded", "true")
            expect(sidebar).to_be_visible()
            page.keyboard.press("Escape")
            expect(sidebar).not_to_be_visible()
            expect(mobile_menu).to_have_attribute("aria-expanded", "false")
            expect(mobile_menu).to_be_focused()
        else:
            expect(sidebar).to_be_visible()
            expect(mobile_menu).not_to_be_visible()
            assert page.locator(".topbar").bounding_box()["x"] >= 200
            expect(page.locator(".topbar .search-trigger")).to_be_visible()
            expect(page.locator(".topbar > .icon-button")).to_have_count(3)
        if width == 1440:
            expect(page.locator(".topbar .account")).to_be_visible()
            assert page.locator(".topbar .account b").evaluate("node => node.scrollWidth > node.clientWidth")

        assert_header_geometry(page, labels[connection], width)
        assert_header_keyboard(page, labels["account"])

    assert page.request.get(origin + "/api/commands").json() == []
