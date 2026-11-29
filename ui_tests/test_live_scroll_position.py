"""Live renders preserve a long monitoring page; isolated fixture only."""

from conftest import login
from playwright.sync_api import expect


def test_live_refresh_keeps_old_content_until_ready_and_preserves_scroll(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#overview/main/overview")
    expect(page.locator(".plant-trends")).to_be_visible()
    page.evaluate("window.scrollTo(0,1400)")
    start = page.evaluate("window.scrollY")
    assert start > 500
    page.evaluate("""() => {
      window.originalDashboard=document.querySelector('.site-dashboard');
      window.originalDashboard.dataset.refreshTest='before';
      window.minimumRefreshScroll=scrollY;
      window.observeRefreshScroll=()=>{window.minimumRefreshScroll=Math.min(window.minimumRefreshScroll,scrollY);};
      window.addEventListener('scroll',window.observeRefreshScroll);
      document.dispatchEvent(new Event('visibilitychange'));
    }""")
    expect(page.locator('[data-refresh-test="before"]')).to_have_count(0)
    assert abs(page.evaluate("window.scrollY") - start) < 2
    assert page.evaluate("window.minimumRefreshScroll") >= start - 2
    assert page.request.get(origin + "/api/commands").json() == []


def test_live_refresh_does_not_replace_an_active_form(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#overview/main/overview")
    field = page.get_by_label("Device to inspect", exact=True)
    expect(field).to_be_visible()
    field.focus()
    page.evaluate("""() => {
      window.originalDashboard=document.querySelector('.site-dashboard');
      document.dispatchEvent(new Event('visibilitychange'));
    }""")
    expect(field).to_be_focused()
    assert page.evaluate("window.originalDashboard === document.querySelector('.site-dashboard')")
