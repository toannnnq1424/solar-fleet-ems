"""Shared distribution UI, independent of any vendor fields or API."""
from playwright.sync_api import expect
from test_energy_views_extended import open_views


def setup(browser_page):
    page,_=open_views(browser_page)
    page.evaluate("""async()=>{
      const {energyDistribution}=await import('/static/energy-distribution.js');
      window.splitFixture={
        ac_generation:{status:'REPORTED',total_kwh:371.2,parts_kwh:{load:371.2,grid:0}},
        consumption:{status:'REPORTED',total_kwh:1033.85,parts_kwh:{pv_storage:371.2,grid:662.65,generator:0}}};
      window.drawSplit=value=>document.body.replaceChildren(energyDistribution(window.energyUI,value));
      window.drawSplit(window.splitFixture);
    }""")
    return page


def test_pair_labels_numbers_totals_and_percentages_use_same_denominator(browser_page):
    page=setup(browser_page)
    ac=page.locator('[data-distribution="ac_generation"]')
    use=page.locator('[data-distribution="consumption"]')
    expect(ac.get_by_role('heading')).to_have_text('AC generation')
    expect(ac.locator('.distribution-label-name')).to_have_text(['To Load','To Grid'])
    expect(ac.locator('.distribution-percent')).to_have_text(['100.00 %','0.00 %'])
    expect(ac.locator('.distribution-arc')).to_have_count(1)
    expect(use.locator('.distribution-label-name')).to_have_text(['From PV and battery','From Grid'])
    expect(use.locator('.distribution-percent')).to_have_text(['35.90 %','64.10 %'])
    expect(use.locator('.distribution-total')).to_have_text('1.03 MWh')
    assert page.evaluate("""() => getComputedStyle(document.querySelector('.energy-distribution')).fontFamily ===
      getComputedStyle(document.body).fontFamily""")


def test_unknown_zero_exception_and_generator_not_fabricated(browser_page):
    page=setup(browser_page)
    page.evaluate("window.splitFixture.consumption.parts_kwh.generator=100;window.splitFixture.consumption.total_kwh+=100;window.drawSplit(window.splitFixture)")
    use=page.locator('[data-distribution="consumption"]')
    expect(use.locator('.distribution-label-name')).to_have_text(['From PV and battery','From Grid','From generator'])
    expect(use.locator('.distribution-arc')).to_have_count(3)
    page.evaluate("window.splitFixture.consumption.status='INVALID';window.drawSplit(window.splitFixture)")
    expect(use.locator('.distribution-arc')).to_have_count(0)
    expect(use.locator('.distribution-value strong')).to_have_text(['—','—','—'])
    page.evaluate("for(const s of Object.values(window.splitFixture)){s.status='REPORTED';s.total_kwh=0;for(const k in s.parts_kwh)s.parts_kwh[k]=0;}window.drawSplit(window.splitFixture)")
    expect(page.locator('.distribution-arc')).to_have_count(0)
    expect(page.locator('.distribution-percent')).to_have_text(['—','—','—','—'])
    expect(page.locator('.distribution-total')).to_have_text(['0.00 kWh','0.00 kWh'])
    page.evaluate('window.drawSplit(null)')
    expect(page.locator('.distribution-arc')).to_have_count(0)
    expect(page.locator('.distribution-unavailable')).to_have_count(2)


def test_distribution_responsive_theme_and_keyboard_labels(browser_page):
    page=setup(browser_page)
    for theme in ('light','dark'):
        page.evaluate("theme=>document.documentElement.dataset.theme=theme",theme)
        for width in (390,768,1440):
            page.set_viewport_size({'width':width,'height':1000})
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            assert page.evaluate("[...document.querySelectorAll('.distribution-label')].every(e=>e.scrollWidth<=e.clientWidth+1)")
    page.locator('.distribution-label').first.focus()
    expect(page.locator('.distribution-label').first).to_be_focused()


def test_displayed_shares_sum_to_100_for_each_independent_donut(browser_page):
    page = setup(browser_page)
    page.evaluate("""() => {
      window.splitFixture.ac_generation={status:'REPORTED',total_kwh:2,
        parts_kwh:{load:1.0001,grid:.9999}};
      window.splitFixture.consumption={status:'REPORTED',total_kwh:3,
        parts_kwh:{pv_storage:1,grid:1,generator:1}};
      window.drawSplit(window.splitFixture);
    }""")
    for section in page.locator('.distribution-section').all():
        shares = section.locator('.distribution-percent').all_text_contents()
        assert round(sum(float(share.removesuffix(' %')) for share in shares), 2) == 100
    # Presentation rounding must not rewrite the energies or the measured arcs.
    expect(page.locator('[data-distribution="ac_generation"] .distribution-value strong')).to_have_text(['1.00', '1.00'])
    assert page.evaluate("window.splitFixture.ac_generation.parts_kwh.load") == 1.0001


def assert_distribution_layout(page):
    problems = page.evaluate("""() => {
      const problems=[];
      for (const section of document.querySelectorAll('.distribution-section')) {
        const ring=section.querySelector('.distribution-ring').getBoundingClientRect();
        const bounds=section.getBoundingClientRect();
        const body=section.querySelector('.distribution-body').getBoundingClientRect();
        if (ring.top<body.top-1 || ring.bottom>body.bottom+1) problems.push('ring outside card');
        for (const el of section.querySelectorAll('.distribution-label-name,.distribution-value,.distribution-percent')) {
          const box=el.getBoundingClientRect();
          if (box.left<ring.right-1 && box.right>ring.left+1 && box.top<ring.bottom-1 && box.bottom>ring.top+1)
            problems.push('overlap: '+el.textContent);
          if (box.left<bounds.left-1 || box.right>bounds.right+1 || el.scrollWidth>el.clientWidth+1)
            problems.push('overflow: '+el.textContent);
        }
      }
      if (document.documentElement.scrollWidth>innerWidth+1) problems.push('page overflow');
      return problems;
    }""")
    assert not problems, problems


def test_narrow_and_expanded_cards_reserve_space_for_labels_and_ring(browser_page):
    page = setup(browser_page)
    page.evaluate("""async () => {
      const {energySummary}=await import('/static/energy-summary.js');
      const {addPanelExpansion}=await import('/static/panel-expand.js');
      window.splitFixture.ac_generation={status:'REPORTED',total_kwh:999.99,
        parts_kwh:{load:999.99,grid:0}};
      window.splitFixture.consumption={status:'REPORTED',total_kwh:1762.64,
        parts_kwh:{pv_storage:999.99,grid:662.65,generator:100}};
      window.referencePeriods={today:{distribution:window.splitFixture,generation_kwh:999.99,
        consumption_kwh:1762.64,charge_kwh:20,discharge_kwh:15,import_kwh:662.65,
        export_kwh:0,self_use_kwh:999.99},month:{generation_kwh:2000}};
      window.summary=energySummary(window.energyUI,{},window.referencePeriods);
      const card=window.energyUI.div('card dashboard-energy',
        window.energyUI.e('h2','Energy'),window.summary);
      addPanelExpansion(card,'Energy');document.body.replaceChildren(card);
      await document.fonts.ready;
    }""")
    expect(page.locator('.energy-totals-detail')).not_to_have_attribute('open', '')
    for expanded in (False, True):
        if expanded:
            page.get_by_role('button', name='Expand: Energy', exact=True).click()
        for language in ('en', 'vi'):
            page.evaluate("""async language => {
              const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
              window.summary.updatePeriods({},window.referencePeriods);
            }""", language)
            if language == 'vi':
                expect(page.locator('.distribution-label-name')).to_have_text(
                    ['Tới Tải', 'Tới Lưới', 'Từ PV và pin', 'Từ Lưới', 'Từ máy phát điện'])
            for theme in ('light', 'dark'):
                page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
                for width in (320, 390, 520, 768, 1040, 1440):
                    page.set_viewport_size({'width': width, 'height': 1000})
                    assert_distribution_layout(page)
                    if expanded:
                        expect(page.locator('.dashboard-energy')).to_have_attribute('data-expanded', 'true')
                        first, second = [node.bounding_box() for node in page.locator('.distribution-section').all()]
                        if width == 1440:
                            assert abs(first['y'] - second['y']) < 2
                        if width <= 768:
                            assert second['y'] >= first['y'] + first['height']
        page.evaluate("""async () => {
          const {setLanguage}=await import('/static/i18n.js');setLanguage('en');
          window.summary.updatePeriods({},window.referencePeriods);
        }""")
    page.keyboard.press('Escape')
    expect(page.locator('.dashboard-energy')).not_to_have_attribute('data-expanded', 'true')
    # A narrow card inside a wide workspace must use its own available width.
    page.locator('.dashboard-energy').evaluate("el=>el.style.width='400px'")
    assert_distribution_layout(page)
