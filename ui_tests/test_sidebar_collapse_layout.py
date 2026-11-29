"""Shared shell/layout contracts on a run-owned synthetic server only.

No authenticated desktop browser or real vendor data is used. These authored
regressions are reserved for the consolidated UI verification phase.
"""

from pathlib import Path
from urllib.parse import urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect

pytestmark = pytest.mark.parametrize("fixture_server", ["empty"], indirect=True)

PREFERENCE = "solar-fleet-sidebar-collapsed:"
LABELS = {
    "vi": {"collapse": "Thu gọn thanh điều hướng", "expand": "Mở rộng thanh điều hướng"},
    "en": {"collapse": "Collapse sidebar", "expand": "Expand sidebar"},
}


def ready(page):
    expect(page.locator("#content .progress-loading")).to_have_count(0)
    expect(page.locator("#content")).not_to_be_empty()


def no_page_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    expect(page.locator('link[rel="stylesheet"]')).to_have_count(1)
    expect(page.locator("style, .shell [style]")).to_have_count(0)


def presentation_fixture(page, origin):
    """Only documented presentation DTOs; reject unexpected API mutations."""
    roles = [
        ("Admin", "Quản trị viên hệ thống"),
        ("Senior Engineer", "Kỹ sư cấp cao phụ trách vận hành và bảo trì"),
        ("Installer", "Kỹ thuật viên lắp đặt"),
        ("Viewer", "Người xem dữ liệu"),
    ]
    mutations = []
    summary = {
        "devices": {"total": 128, "attention": 5, "fresh": 100, "healthy": 96},
        "work_orders": {"total": 12, "open": 4, "in_progress": 3, "overdue": 1, "awaiting_review": 2},
        "plans": {"total": 8, "active": 6, "due_soon": 2},
        "firmware": {"total_requests": 3, "pending_requests": 2},
        "total_labor_minutes": 125,
    }
    payloads = {
        "/api/maintenance/summary": summary,
        "/api/maintenance/health": {"items": []},
        "/api/maintenance/firmware": {"inventory": [], "requests": [{
            "id": "SYNTHETIC-OTA", "site_id": "SYNTHETIC-SITE", "device_id": "SYNTHETIC-DEVICE",
            "device_name": "Synthetic equipment with a long maintenance label", "vendor": "Synthetic vendor",
            "current_firmware": "SYNTHETIC-1.0", "target_version": "SYNTHETIC-1.1",
            "sha256": "a" * 64, "maintenance_window": "2026-11-11T08:00:00+00:00",
            "state": "QUEUED_FOR_MAINTENANCE_WINDOW", "release_reference": "Synthetic reference",
            "notes": "Presentation fixture only; never sent to equipment.",
        }]},
        "/api/admin/summary": {
            "total_users": 2, "active_users": 2, "roles_count": len(roles),
            "linked_cloud_accounts": 0, "sensitive_perms_count": 0, "hash_chain_valid": False,
        },
        "/api/admin/users": {"items": [{
            "id": "synthetic-maintenance-reviewer@example.invalid", "name": "Synthetic maintenance reviewer",
            "role": roles[1][0], "role_name_vi": roles[1][1], "site_ids": ["SYNTHETIC-SITE"],
            "site_names": ["Synthetic plant with a long descriptive name"], "active": True, "last_login_at": None,
        }, {
            "id": "synthetic-viewer@example.invalid", "name": "Synthetic viewer", "role": roles[3][0],
            "role_name_vi": roles[3][1], "site_ids": ["*"], "active": True, "last_login_at": None,
        }], "total": 2},
        "/api/admin/roles-matrix": {"roles": [
            {"role": role, "name_vi": vi, "permissions": {"view_data": True}}
            for role, vi in roles
        ]},
        "/api/admin/cloud-accounts": {"items": []},
        "/api/admin/security-log": {"entries": []},
    }

    def respond(route):
        request = route.request
        path = urlsplit(request.url).path
        if request.method == "GET":
            if path in payloads:
                route.fulfill(json=payloads[path])
            else:
                route.fallback()
        elif request.method == "POST" and path in ("/api/login", "/api/logout"):
            route.fallback()
        else:
            mutations.append((request.method, path))
            route.fulfill(status=409, json={"detail": "fixture_disallowed_mutation"})

    page.route(origin + "/api/**", respond)
    return mutations


@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("width", [840, 1100, 1440])
def test_desktop_rail_keeps_navigation_named_keyboard_accessible_and_content_mounted(
    browser_page, language, width,
):
    page, origin = browser_page
    mutations = presentation_fixture(page, origin)
    page.set_viewport_size({"width": width, "height": 950})
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.goto(origin + "/#incidents/health")
    ready(page)
    device_filter = page.get_by_label("Loại thiết bị" if language == "vi" else "Device type", exact=True)
    device_filter.select_option("INVERTER")
    page.locator("#content").evaluate("el => { window.sidebarOriginalContent = el; }")
    sidebar = page.locator(".shell > .sidebar")
    original_width = sidebar.bounding_box()["width"]
    navigation = page.locator("#workspace-navigation")
    names = navigation.locator("button").evaluate_all("nodes => nodes.map(n => n.getAttribute('aria-label'))")
    assert names and all(names) and len(names) == len(set(names))
    toggle = page.locator(".sidebar-collapse-toggle")
    expect(toggle).to_have_attribute("aria-label", LABELS[language]["collapse"])
    expect(toggle).to_have_attribute("aria-controls", "workspace-sidebar")
    toggle.focus()
    toggle.press("Enter")
    expect(toggle).to_be_focused()
    expect(toggle).to_have_attribute("aria-label", LABELS[language]["expand"])
    expect(toggle).to_have_attribute("title", LABELS[language]["expand"])
    expect(toggle).to_have_attribute("aria-expanded", "false")
    assert 60 <= sidebar.bounding_box()["width"] <= 80
    assert sidebar.bounding_box()["width"] < original_width - 100
    assert page.locator(".main").bounding_box()["x"] == sidebar.bounding_box()["width"]
    assert page.locator("#content").evaluate("el => el === window.sidebarOriginalContent")
    expect(device_filter).to_have_value("INVERTER")
    expect(navigation.locator("button")).to_have_count(len(names))
    for name in names:
        page.keyboard.press("Tab")
        button = navigation.get_by_role("button", name=name, exact=True)
        expect(button).to_be_focused()
        expect(button).to_have_attribute("title", name)
        expect(button.locator(".sidebar-nav-label")).not_to_be_visible()
        assert button.evaluate("""node => {
          const box = node.getBoundingClientRect(), css = getComputedStyle(node);
          return box.width >= 44 && box.height >= 44 && node.matches(':focus-visible')
            && css.outlineStyle !== 'none' && parseFloat(css.outlineWidth) >= 2;
        }""")
    # Escape in a desktop rail must not focus the hidden mobile menu.
    page.keyboard.press("Escape")
    expect(navigation.get_by_role("button", name=names[-1], exact=True)).to_be_focused()
    toggle.focus()
    toggle.press("Space")
    expect(toggle).to_be_focused()
    expect(toggle).to_have_attribute("aria-expanded", "true")
    expect(toggle).to_have_attribute("aria-label", LABELS[language]["collapse"])
    assert sidebar.bounding_box()["width"] == original_width
    expect(device_filter).to_have_value("INVERTER")
    assert not mutations
    no_page_overflow(page)


def test_sidebar_preference_survives_reload_and_is_isolated_between_authenticated_users(browser_page):
    page, origin = browser_page
    presentation_fixture(page, origin)
    login(page, origin, "ui-admin")
    page.get_by_role("button", name="Collapse sidebar", exact=True).click()
    expect(page.locator(".sidebar-collapse-toggle")).to_have_attribute("aria-expanded", "false")
    page.reload()
    expect(page.get_by_role("button", name="Expand sidebar", exact=True)).to_be_visible()
    page.goto(origin + "/#settings/main/users")
    ready(page)
    expect(page.locator(".sidebar-collapse-toggle")).to_have_attribute("aria-expanded", "false")
    page.locator(".sidebar-bottom").get_by_role("button", name="Sign out", exact=True).click()
    login(page, origin, "ui-review")
    expect(page.get_by_role("button", name="Collapse sidebar", exact=True)).to_be_visible()
    assert page.evaluate("key => localStorage.getItem(key)", PREFERENCE + "ui-review") is None
    page.get_by_role("button", name="Collapse sidebar", exact=True).click()
    page.get_by_role("button", name="Expand sidebar", exact=True).click()
    page.locator(".sidebar-bottom").get_by_role("button", name="Sign out", exact=True).click()
    login(page, origin, "ui-admin")
    expect(page.get_by_role("button", name="Expand sidebar", exact=True)).to_be_visible()
    assert page.evaluate("key => localStorage.getItem(key)", PREFERENCE + "ui-admin") == "true"
    assert page.evaluate("key => localStorage.getItem(key)", PREFERENCE + "ui-review") == "false"


def test_unavailable_sidebar_storage_does_not_block_toggle_or_navigation(browser_page):
    page, origin = browser_page
    page.add_init_script("""(() => {
      const get = Storage.prototype.getItem, set = Storage.prototype.setItem;
      Storage.prototype.getItem = function(key) {
        if (key.startsWith('solar-fleet-sidebar-collapsed:')) throw new Error('Synthetic denied storage');
        return get.call(this, key);
      };
      Storage.prototype.setItem = function(key, value) {
        if (key.startsWith('solar-fleet-sidebar-collapsed:')) throw new Error('Synthetic denied storage');
        return set.call(this, key, value);
      };
    })();""")
    login(page, origin, "ui-admin")
    page.get_by_role("button", name="Collapse sidebar", exact=True).click()
    page.locator("#workspace-navigation").get_by_role("button", name="Maintenance", exact=True).click()
    ready(page)
    expect(page.get_by_role("button", name="Expand sidebar", exact=True)).to_be_visible()
    page.get_by_role("button", name="Expand sidebar", exact=True).click()
    expect(page.get_by_role("button", name="Collapse sidebar", exact=True)).to_be_visible()


@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("width", [390, 760])
def test_saved_desktop_rail_does_not_change_mobile_drawer_navigation(browser_page, language, width):
    page, origin = browser_page
    mutations = presentation_fixture(page, origin)
    page.add_init_script("localStorage.setItem('solar-fleet-sidebar-collapsed:ui-admin', 'true');")
    page.set_viewport_size({"width": width, "height": 950})
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.goto(origin + "/#incidents/health")
    ready(page)
    sidebar = page.locator(".shell > .sidebar")
    menu = page.locator(".mobile-nav-toggle")
    expect(sidebar).not_to_be_visible()
    expect(page.locator(".sidebar-collapse-toggle")).not_to_be_visible()
    menu.focus()
    menu.press("Enter")
    expect(sidebar).to_be_visible()
    expect(menu).to_have_attribute("aria-expanded", "true")
    expect(sidebar.locator('[aria-current="page"]')).to_be_focused()
    assert all(node.is_visible() for node in sidebar.locator(".sidebar-nav-label").all())
    page.keyboard.press("Escape")
    expect(sidebar).not_to_be_visible()
    expect(menu).to_be_focused()
    expect(menu).to_have_attribute("aria-expanded", "false")
    menu.press("Enter")
    sidebar.get_by_role("button", name="Người dùng" if language == "vi" else "Users", exact=True).click()
    ready(page)
    expect(sidebar).not_to_be_visible()
    expect(page.locator(".mobile-nav-toggle")).to_have_attribute("aria-expanded", "false")
    assert page.evaluate("key => localStorage.getItem(key)", PREFERENCE + "ui-admin") == "true"
    no_page_overflow(page)
    page.set_viewport_size({"width": 1440, "height": 950})
    expect(page.get_by_role("button", name=LABELS[language]["expand"], exact=True)).to_be_visible()
    assert 60 <= sidebar.bounding_box()["width"] <= 80
    assert not mutations


def assert_single_line_control(button):
    assert button.evaluate("""node => {
      const range = document.createRange(); range.selectNodeContents(node);
      const lines = new Set([...range.getClientRects()].filter(r => r.width && r.height).map(r => Math.round(r.top)));
      const box = node.getBoundingClientRect(), cell = node.closest('td').getBoundingClientRect();
      return lines.size === 1 && box.width >= 44 && box.height <= 48
        && box.left >= cell.left - 1 && box.right <= cell.right + 1;
    }""")


@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("width", [390, 1100, 1440])
def test_maintenance_summary_reflows_and_table_details_never_break_into_letters(browser_page, language, width):
    page, origin = browser_page
    mutations = presentation_fixture(page, origin)
    page.set_viewport_size({"width": width, "height": 1000})
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.goto(origin + "/#incidents/firmware")
    ready(page)
    cards = page.locator(".maintenance-kpi-grid > .card")
    expect(cards).to_have_count(4)
    geometry = cards.evaluate_all("""nodes => nodes.map(node => {
      const box = node.getBoundingClientRect(), heading = node.querySelector('h2').getBoundingClientRect();
      return {width: box.width, height: box.height, headingHeight: heading.height, top: box.top};
    })""")
    assert all(card["width"] >= 260 and card["height"] < 260 and card["headingHeight"] < 100 for card in geometry), geometry
    if width == 1100:
        assert len({round(card["top"]) for card in geometry}) == 2, geometry
    details = page.locator(".maintenance-workspace-root .table-action-cell").get_by_role(
        "button", name="Xem chi tiết" if language == "vi" else "Details", exact=True,
    )
    expect(details).to_have_count(1)
    assert_single_line_control(details)
    details.focus()
    details.press("Enter")
    dialog = page.get_by_role("dialog")
    expect(dialog).to_contain_text("Synthetic reference")
    page.keyboard.press("Escape")
    expect(dialog).not_to_be_visible()
    no_page_overflow(page)
    assert not mutations


@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("width", [390, 1100, 1440])
def test_users_directory_and_permissions_are_full_width_stacked_without_squashed_roles(
    browser_page, language, width,
):
    page, origin = browser_page
    mutations = presentation_fixture(page, origin)
    page.set_viewport_size({"width": width, "height": 1000})
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.goto(origin + "/#settings/main/users")
    ready(page)
    layout = page.locator(".users-reference-layout")
    directory = layout.locator(":scope > .users-directory-card")
    permissions = layout.locator(":scope > .users-permissions-card")
    expect(directory).to_be_visible()
    expect(permissions).to_be_visible()
    outer, users, matrix = layout.bounding_box(), directory.bounding_box(), permissions.bounding_box()
    assert abs(users["x"] - matrix["x"]) <= 1
    assert abs(users["width"] - outer["width"]) <= 1
    assert abs(matrix["width"] - outer["width"]) <= 1
    assert matrix["y"] >= users["y"] + users["height"] + 8
    expect(directory.locator(".users-directory-table tbody tr")).to_have_count(2)
    for wrapper in (directory.locator(".table-scroll"), permissions.locator(".table-scroll")):
        assert wrapper.evaluate("""node => {
          const boundary = node.getBoundingClientRect(), card = node.closest('.card').getBoundingClientRect();
          return boundary.left >= card.left && boundary.right <= card.right + 1
            && getComputedStyle(node).overflowX === 'auto';
        }""")
        # Role names must stay inside their cells even with long translations.
        clipped = wrapper.locator("tbody tr").evaluate_all("""rows => rows.flatMap(row =>
          [...row.cells].flatMap(cell => {
            const box = cell.getBoundingClientRect(), range = document.createRange();
            range.selectNodeContents(cell);
            return [...range.getClientRects()].some(r => r.left < box.left - 1 || r.right > box.right + 1)
              ? [{column:cell.cellIndex,width:box.width,text:cell.textContent}] : [];
          }))""")
        assert not clipped, clipped
    expect(directory.locator(".user-name").first).to_have_text(
        "synthetic-maintenance-reviewer@example.invalid"
    )
    # The action rule must not force descriptions/identities onto one line.
    expect(directory.locator("tbody tr td:first-child").first).not_to_have_css("white-space", "nowrap")
    for button in directory.locator(".table-action-cell button").all():
        assert_single_line_control(button)
    if width == 390:
        expect(directory.locator("tbody tr").first).to_have_css("display", "grid")
        expect(permissions.locator("tbody tr").first).to_have_css("display", "grid")
    for table in (directory.locator(".table-scroll"), permissions.locator(".table-scroll")):
        assert table.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
    no_page_overflow(page)
    assert not mutations
    if language == "vi" and width in (390, 1440):
        output = Path("work/sve-qa")
        output.mkdir(parents=True, exist_ok=True)
        layout.screenshot(path=output / f"users-permissions-vi-{width}.png")
