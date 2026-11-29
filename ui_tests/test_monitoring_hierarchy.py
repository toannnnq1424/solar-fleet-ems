"""Populated monitoring hierarchy; isolated fixtures, no customer data."""

from pathlib import Path

from playwright.sync_api import expect
from test_device_vendor_chart import open_chart
from test_energy_distribution import setup


def test_distribution_is_primary_totals_accessible_and_reference_layout(browser_page):
    page = setup(browser_page)
    page.evaluate("""async () => {
      const {energySummary}=await import('/static/energy-summary.js');
      const {addPanelExpansion}=await import('/static/panel-expand.js');
      const periods={today:{generation_kwh:371.2,consumption_kwh:1033.85,
        charge_kwh:20,discharge_kwh:15,import_kwh:662.65,export_kwh:0,
        self_use_kwh:371.2,distribution:window.splitFixture},month:{generation_kwh:700}};
      window.currentSummary=energySummary(window.energyUI,{},periods);
      window.currentPeriods=periods;
      const card=document.createElement('section');card.className='card dashboard-energy';
      const h=document.createElement('h2');h.textContent='Generation & consumption';
      card.append(h,window.currentSummary);addPanelExpansion(card,h.textContent);
      document.body.replaceChildren(card);
    }""")
    expect(page.locator('.energy-totals-detail')).not_to_have_attribute('open', '')
    expect(page.locator('.distribution-ring')).to_have_count(2)
    expect(page.locator('.distribution-section').first).to_be_visible()
    page.get_by_text('Energy totals', exact=True).click()
    expect(page.locator('.energy-total.generation strong')).to_have_text('371.2')
    page.evaluate('window.currentSummary.updatePeriods({}, window.currentPeriods)')
    expect(page.locator('.energy-totals-detail')).to_have_attribute('open', '')
    page.get_by_text('Energy totals', exact=True).click()
    page.get_by_role('button', name='Month', exact=True).click()
    expect(page.locator('.energy-totals-detail')).to_have_attribute('open', '')
    page.get_by_role('button', name='Today', exact=True).click()
    expect(page.locator('.energy-totals-detail')).not_to_have_attribute('open', '')
    # Native fullscreen is covered separately; use the supported fallback here
    # so Chromium's OS window state does not prevent responsive viewport checks.
    page.evaluate("document.querySelector('.dashboard-energy').requestFullscreen=undefined")
    page.get_by_role('button', name='Expand: Generation & consumption', exact=True).click()
    output = Path('work/qa-goodwe-hierarchy')
    output.mkdir(parents=True, exist_ok=True)
    for theme in ('light', 'dark'):
        page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
        colors = page.evaluate("""() => {
          const label=document.querySelector('.distribution-value');
          return {ink:getComputedStyle(label).color,
            expected:getComputedStyle(document.documentElement).color};
        }""")
        assert colors['ink'] == colors['expected']
        for width in (1440, 390):
            page.set_viewport_size({'width': width, 'height': 1000})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
            first, second = [item.bounding_box() for item in page.locator('.distribution-section').all()]
            assert first and second
            if width == 1440:
                assert abs(first['y'] - second['y']) < 2
                assert second['x'] > first['x']
            else:
                assert second['y'] > first['y']
            page.screenshot(path=str(output / f'consumption-{theme}-{width}.png'), full_page=True)


def test_vendor_chart_stable_slot_before_native_and_navigation_not_occluded(browser_page):
    page, _, panel, _ = open_chart(browser_page)
    assert page.evaluate("""() => {
      const chart=document.querySelector('.device-vendor-chart-panel');
      const native=document.querySelector('.native-readings');
      return !!(chart.compareDocumentPosition(native)&Node.DOCUMENT_POSITION_FOLLOWING);
    }""")
    page.get_by_role('button', name='Vendor charts', exact=True).click()
    header = page.locator('#dialog-title').bounding_box()
    chart = panel.bounding_box()
    assert chart['y'] > header['y'] + header['height']
    page.evaluate('window.savedChart=document.querySelector(".device-vendor-chart-panel")')
    page.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(panel.get_by_role('button', name='Operation', exact=True)).to_have_attribute('aria-pressed', 'true')
    assert page.evaluate('window.savedChart===document.querySelector(".device-vendor-chart-panel")')
    diagnostics = page.locator('.device-monitor-diagnostics')
    expect(diagnostics).not_to_have_attribute('open', '')
    page.get_by_role('button', name='Charts & diagnostics', exact=True).click()
    expect(diagnostics).to_have_attribute('open', '')
    page.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(diagnostics).to_have_attribute('open', '')
    expect(page.locator('.device-title')).to_contain_text('SIMULATOR Deye')
    page.get_by_role('button', name='Vendor charts', exact=True).click()
    # Scrolled cards must not draw their expansion button above the sticky title.
    assert page.evaluate("""() => {
      const dialog=document.querySelector('dialog[open]');
      const heading=dialog.querySelector('.dialog-heading');
      const button=dialog.querySelector('.device-vendor-chart-panel .panel-expand-button');
      const h=heading.getBoundingClientRect(), b=button.getBoundingClientRect();
      dialog.scrollTop += b.y+b.height/2-(h.y+h.height/2);
      const moved=button.getBoundingClientRect();
      const hit=document.elementFromPoint(moved.x+moved.width/2,h.y+h.height/2);
      return heading.contains(hit);
    }""")


def test_power_axis_rounds_bounds_preserves_negative_zero_and_peak(browser_page):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate("""async () => {
      const {powerAxis}=await import('/static/vendor-power-chart.js');
      return [powerAxis([-160120,280610]),powerAxis([0]),powerAxis([null,NaN])];
    }""")
    assert result[0] == {'min': -200000, 'max': 300000,
                         'ticks': [-200000, -100000, 0, 100000, 200000, 300000]}
    assert all(row['min'] <= 0 < row['max'] and 0 in row['ticks'] for row in result)


def test_coverage_excludes_future_dates_without_inventing_unknown_reference(browser_page):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate("""async () => {
      const {calendarModel,energyCoverage}=await import('/static/energy-calendar.js');
      const rows=[1,9,20].map(d=>({start_date:`2026-10-${String(d).padStart(2,'0')}`,
        end_date:`2026-10-${String(d).padStart(2,'0')}`,generation_kwh:0}));
      const model=calendarModel(rows,'2026-10','generation_kwh','2026-10-09');
      return ['2026-10-09','2026-11-01','2026-09-30',null].map(ref=>
        energyCoverage(model.days,ref,item=>item.value!==null));
    }""")
    assert result == [
        {'observed': 2, 'expected': 9, 'partial': True, 'afterReference': 1},
        {'observed': 3, 'expected': 31, 'partial': False, 'afterReference': 0},
        {'observed': 0, 'expected': 0, 'partial': False, 'afterReference': 3},
        {'observed': 3, 'expected': None, 'partial': False, 'afterReference': 0},
    ]


def test_donut_caps_stay_inside_tiny_nonzero_sector(browser_page):
    page = setup(browser_page)
    result = page.evaluate("""() => {
      window.splitFixture.ac_generation.parts_kwh={load:371.19,grid:.01};
      window.drawSplit(window.splitFixture);
      return [...document.querySelectorAll('[data-distribution="ac_generation"] .distribution-arc')]
        .map(el=>({width:Number(el.getAttribute('stroke-width')),
          length:Number(el.getAttribute('stroke-dasharray').split(' ')[0]),
          cap:el.getAttribute('stroke-linecap')}));
    }""")
    assert len(result) == 2
    tiny = result[1]
    sector = .01 / 371.2 * 100
    assert tiny['cap'] == 'round' and 0 < tiny['width'] < 21
    assert 0 < tiny['length'] + tiny['width'] / (2 * 3.141592653589793 * 74) * 100 < sector
