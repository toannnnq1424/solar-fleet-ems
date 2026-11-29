"""Browser regression for the Equipment Review container breakpoint."""

from conftest import login
from playwright.sync_api import expect


def test_equipment_review_filters_follow_the_layout_breakpoint(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.goto(origin + "/#incidents/pv-review")

    review = page.locator('.equipment-review-center[data-review="pv"]')
    filters = review.locator(".review-equipment-filters")
    search = filters.get_by_label("Find equipment", exact=True)
    plant = filters.get_by_label("Plant", exact=True)
    expect(plant).to_be_visible()
    search.fill("SIM-DEVICE-0")

    def positions(width):
        review.evaluate("(el, width) => { el.style.inlineSize = width + 'px'; }", width)
        return search.bounding_box(), plant.bounding_box(), review.locator(".review-detail").bounding_box()

    # Fractional widths can result from the shell's fluid padding and browser zoom.
    for width in (1049, 1049.5):
        search_box, plant_box, detail_box = positions(width)
        assert abs(search_box["y"] - plant_box["y"]) < 1
        assert plant_box["x"] >= search_box["x"] + search_box["width"]
        assert detail_box["y"] >= plant_box["y"] + plant_box["height"]

    search_box, plant_box, detail_box = positions(1050)
    assert abs(search_box["x"] - plant_box["x"]) < 1
    assert plant_box["y"] >= search_box["y"] + search_box["height"]
    assert detail_box["x"] >= search_box["x"] + search_box["width"]
    expect(search).to_have_value("SIM-DEVICE-0")
    expect(search).to_be_focused()
