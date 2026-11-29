"""Neutral, explicit-edge chart; synthetic isolated browser only."""
from playwright.sync_api import expect
from test_energy_views_extended import open_views


def setup(browser_page):
    page,_=open_views(browser_page)
    page.evaluate("""async()=>{
      const {energyAllocation}=await import('/static/energy-allocation.js');
      window.allocation={status:'REPORTED',sources_kwh:{solar:100,grid:20},targets_kwh:{battery:30,load:90},
        edges:[{source:'solar',target:'battery',energy_kwh:30},{source:'solar',target:'load',energy_kwh:70},{source:'grid',target:'load',energy_kwh:20}]};
      window.drawAllocation=value=>document.body.replaceChildren(energyAllocation(window.energyUI,value));
      window.drawAllocation(window.allocation);
    }""")
    return page


def test_explicit_edges_preserve_direction_and_actual_values(browser_page):
    page=setup(browser_page)
    expect(page.locator('.allocation-link')).to_have_count(3)
    expect(page.locator('.allocation-link[data-source="grid"][data-target="battery"]')).to_have_count(0)
    expect(page.locator('.allocation-partial')).to_have_count(0)
    expect(page.locator('.allocation-node-percent')).to_have_count(4)
    page.get_by_text('Energy-flow values',exact=True).click()
    expect(page.locator('.allocation-details')).to_contain_text('Solar → Battery30 kWh')
    page.locator('.allocation-link').first.focus()
    expect(page.locator('.allocation-link').first).to_be_focused()
    for theme in ['light','dark']:
        page.evaluate('v=>document.documentElement.dataset.theme=v',theme)
        for width in [390,768,1440]:
            page.set_viewport_size({'width':width,'height':900})
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')


def test_partial_missing_zero_and_invalid_do_not_invent_allocation(browser_page):
    page=setup(browser_page)
    page.evaluate('delete window.allocation.targets_kwh.load;window.drawAllocation(window.allocation)')
    expect(page.locator('.allocation-node-percent')).to_have_count(0)
    expect(page.locator('.allocation-partial')).to_be_visible()
    expect(page.locator('.allocation-link')).to_have_count(3)
    page.evaluate("window.allocation.edges.push({...window.allocation.edges[0]});window.drawAllocation(window.allocation)")
    expect(page.locator('.allocation-link')).to_have_count(0)
    expect(page.locator('.allocation-unavailable')).to_be_visible()
    page.evaluate("window.drawAllocation({status:'REPORTED',edges:[{source:'grid',target:'load',energy_kwh:0}]})")
    expect(page.locator('.allocation-link')).to_have_count(0)
    expect(page.locator('.allocation-node-percent')).to_have_count(0)
    page.get_by_text('Energy-flow values',exact=True).click()
    expect(page.locator('.allocation-details')).to_contain_text('0 kWh')
    for status in ['EMPTY','INVALID','UNAVAILABLE']:
        page.evaluate('status=>window.drawAllocation({status,edges:window.allocation.edges})',status)
        expect(page.locator('.allocation-link')).to_have_count(0)


def test_summary_view_survives_refresh_and_period_change(browser_page):
    page=setup(browser_page)
    page.evaluate("""async()=>{
      const {energySummary}=await import('/static/energy-summary.js');
      window.nativePeriods={today:{allocation:window.allocation},month:{allocation:window.allocation}};
      window.summary=energySummary(window.energyUI,{},window.nativePeriods);
      document.body.replaceChildren(window.summary);
    }""")
    page.get_by_role('button',name='Energy flow',exact=True).click()
    expect(page.locator('.allocation-link')).to_have_count(3)
    page.get_by_role('button',name='Month',exact=True).click()
    expect(page.get_by_role('button',name='Energy flow',exact=True)).to_have_attribute('aria-pressed','true')
    page.evaluate('window.summary.updatePeriods({},window.nativePeriods)')
    expect(page.locator('.allocation-link')).to_have_count(3)
    page.evaluate('window.summary.updatePeriods({},{})')
    expect(page.locator('.allocation-link')).to_have_count(0)


def test_all_supported_node_labels_fit_their_cards_in_both_languages(browser_page):
    page = setup(browser_page)
    for language in ('en', 'vi'):
        page.evaluate("""async language => {
          const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
          const sources=['solar','battery','grid','third_party','generator'];
          const targets=['battery','load','grid'];
          window.drawAllocation({status:'REPORTED',
            sources_kwh:Object.fromEntries(sources.map(key=>[key,30])),
            targets_kwh:Object.fromEntries(targets.map(key=>[key,50])),
            edges:sources.flatMap(source=>targets.map(target=>({source,target,energy_kwh:10})))});
          await document.fonts.ready;
        }""", language)
        for width in (320, 390, 768, 1440):
            page.set_viewport_size({'width': width, 'height': 1000})
            assert page.evaluate("""() => [...document.querySelectorAll('.allocation-node')].every(node=>{
              const box=node.querySelector('rect').getBBox();
              return [...node.querySelectorAll('text')].every(text=>{
                const label=text.getBBox();
                return label.x>=box.x+10 && label.x+label.width<=box.x+box.width-10;
              });
            })""")
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
