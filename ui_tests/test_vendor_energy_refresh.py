"""Mounted local-only energy refresh; synthetic snapshots, no vendor access."""
from playwright.sync_api import expect
from test_energy_views_extended import open_views


def setup(browser_page, kind='summary'):
    page, _ = open_views(browser_page)
    page.clock.install()
    page.evaluate("""async kind => {
      const {attachVendorRefresh}=await import('/static/vendor-live-panel.js');
      const {energySummary}=await import('/static/energy-summary.js');
      const {energyHistoryPanel}=await import('/static/energy-calendar.js');
      const ui=window.energyUI; ui.state={page:'reports'};
      window.requests=[];
      ui.api=path=>new Promise((resolve,reject)=>window.requests.push({path,resolve,reject}));
      const report={source_clock:'2020-01-02T07:00:00',periods:{month:{generation_kwh:5}},
        daily_energy:[{start_date:'2020-01-02',end_date:'2020-01-02',generation_kwh:5,consumption_kwh:7}]};
      window.energyReport=report;
      window.buildEnergy=(site='S')=>{
        if(kind==='calendar') return energyHistoryPanel(ui,report,'fixture-live:'+site,site);
        const summary=energySummary(ui,{},report.periods,{period:'month'});
        const card=ui.card('Energy',summary);
        attachVendorRefresh(ui,card,site,(next,snapshot)=>summary.updatePeriods(snapshot?.comparison_yield_load,next?.periods));
        return card;
      };
      const panel=window.buildEnergy(); panel.dataset.expanded='true';
      window.originalPanel=panel;
      document.body.replaceChildren(panel);
    }""", kind)
    return page, page.locator('.card').first


def tick(page):
    page.clock.run_for(15001)


def test_inverter_energy_labels_scope_and_expires_today_independently(browser_page):
    page, _ = open_views(browser_page)
    page.clock.install()
    values = page.evaluate("""async () => {
      const {inverterEnergyPanel,singleInverterDay} = await import('/static/inverter-energy.js');
      const now=Date.now();
      const stamp=delta=>new Date(now+delta).toISOString();
      const row={device_id:'fixture-inverter',measured_at:stamp(-1000),today_valid_until:stamp(1000),valid_until:stamp(30000),
        today:{generation_kwh:0,consumption_kwh:8},total:{generation_kwh:55}};
      const data={inverter_energy:{inverter_count:1,rows:[row]},equipment:{items:[
        {id:row.device_id,type:'INVERTER',name:'Fixture inverter',vendor:'Deye'}]}};
      const panel=inverterEnergyPanel(window.energyUI);
      document.body.replaceChildren(panel);
      panel.showSnapshot(data);
      return [singleInverterDay(data.inverter_energy)?.generation_kwh,
        singleInverterDay({...data.inverter_energy,inverter_count:2}),
        singleInverterDay(data.inverter_energy, now+1000)];
    }""")
    assert values == [0, None, None]
    expect(page.get_by_role('heading', name='Inverter energy')).to_be_visible()
    expect(page.locator('.energy-total.generation strong')).to_have_text('0')
    expect(page.locator('.energy-total.consumption strong')).to_have_text('8')
    page.clock.run_for(1200)
    expect(page.get_by_role('button',name='Today',exact=True)).to_be_disabled()
    expect(page.get_by_role('button',name='Lifetime',exact=True)).to_have_attribute('aria-pressed','true')
    expect(page.locator('.energy-total.generation strong')).to_have_text('55')


def resolve(page, value, index=-1):
    page.evaluate("""({value,index})=>{
      const report=window.energyReport;
      window.requests.at(index).resolve({vendor_report:value===null?null:{...report,
        periods:{month:{generation_kwh:value},today:{generation_kwh:0}},
        daily_energy:[{...report.daily_energy[0],generation_kwh:value}]}});
    }""", {'value':value,'index':index})


def test_summary_refresh_retains_period_and_card_and_clears_missing_values(browser_page):
    page, panel = setup(browser_page)
    tick(page)
    assert page.evaluate('window.requests.length') == 1
    resolve(page, 15)
    expect(panel.locator('.energy-total.generation strong')).to_have_text('15')
    expect(panel.get_by_role('button',name='Month',exact=True)).to_have_attribute('aria-pressed','true')
    expect(panel.get_by_role('button',name='Today',exact=True)).to_be_enabled()
    assert page.evaluate('window.originalPanel===document.querySelector(".card")')
    tick(page)
    resolve(page, None)
    expect(panel.locator('.energy-total.generation strong')).to_have_text('—')
    expect(panel.get_by_role('button',name='Month',exact=True)).to_have_attribute('aria-pressed','true')
    expect(panel.get_by_role('button',name='Month',exact=True)).to_be_disabled()


def test_calendar_refresh_preserves_view_month_metric_and_waits_for_focus(browser_page):
    page, panel = setup(browser_page,'calendar')
    panel.get_by_role('button',name='Heatmap',exact=True).click()
    picker=panel.get_by_label('Displayed month',exact=True)
    picker.focus()
    tick(page)
    assert page.evaluate('window.requests.length') == 0
    picker.press('Tab')
    page.evaluate('document.activeElement.blur()')
    page.clock.run_for(10)
    assert page.evaluate('window.requests.length') == 1
    resolve(page, 12)
    expect(panel.get_by_role('button',name='Heatmap',exact=True)).to_have_attribute('aria-pressed','true')
    expect(picker).to_have_value('2020-01')
    expect(panel.locator('[data-day="2020-01-02"]')).to_have_attribute('aria-label','2020-01-02 · 12 kWh')
    assert page.evaluate('window.originalPanel===document.querySelector(".card")')


def test_delayed_response_does_not_replace_focused_or_hidden_content(browser_page):
    page, panel = setup(browser_page)
    tick(page)
    page.evaluate("const field=document.createElement('input');document.querySelector('.card').append(field);field.focus()")
    resolve(page, 88)
    expect(panel.locator('.energy-total.generation strong')).to_have_text('5')
    page.evaluate('document.activeElement.blur()')
    page.clock.run_for(10)
    assert page.evaluate('window.requests.length') == 2
    page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
    resolve(page, 99)
    expect(panel.locator('.energy-total.generation strong')).to_have_text('5')
    page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});document.dispatchEvent(new Event('visibilitychange'))")
    page.clock.run_for(10)
    resolve(page, 21)
    expect(panel.locator('.energy-total.generation strong')).to_have_text('21')


def test_concurrent_reads_share_request_and_unmount_retires_old_scope(browser_page):
    page, _ = setup(browser_page)
    page.evaluate("const p=window.buildEnergy();p.dataset.expanded='true';document.body.append(p)")
    tick(page)
    assert page.evaluate('window.requests.length') == 1
    resolve(page, 12)
    expect(page.locator('.energy-total.generation strong')).to_have_text(['12','12'])
    tick(page)
    page.evaluate("const p=window.buildEnergy('OTHER');p.dataset.expanded='true';document.body.replaceChildren(p)")
    resolve(page, 99)
    expect(page.locator('.energy-total.generation strong')).to_have_text('5')
    tick(page)
    assert page.evaluate('window.requests.at(-1).path') == '/sites/OTHER/overview-summary'
    resolve(page, 0)
    expect(page.locator('.energy-total.generation strong')).to_have_text('0')


def test_transport_error_retains_snapshot_but_revocation_clears_it(browser_page):
    page, panel = setup(browser_page)
    tick(page)
    page.evaluate("window.requests.at(-1).reject(Object.assign(new Error('unavailable'),{status:503}))")
    expect(panel.get_by_role('status')).to_contain_text('Update unavailable')
    expect(panel.locator('.energy-total.generation strong')).to_have_text('5')
    tick(page)
    page.evaluate("window.requests.at(-1).reject(Object.assign(new Error('scope changed'),{status:409,code:'session_authority_changed'}))")
    expect(panel.locator('.energy-total.generation strong')).to_have_text('—')
    expect(panel.get_by_role('status')).to_contain_text('scope changed')


def test_overview_mounted_energy_refreshes_without_expansion_and_replaces_both_sources(browser_page):
    page, panel = setup(browser_page)
    page.evaluate("window.energyUI.state={page:'overview',tab:'overview'};window.originalPanel.dataset.expanded='false'")
    tick(page)
    assert page.evaluate('window.requests.length') == 1
    resolve(page, 6)
    expect(panel.locator('.energy-total.generation strong')).to_have_text('6')
    page.evaluate("window.originalPanel.dataset.expanded='true';document.dispatchEvent(new Event('panel-expansion-change'))")
    page.clock.run_for(10)
    page.evaluate("window.requests.at(-1).resolve({comparison_yield_load:{month:{yield_kwh:42}},vendor_report:window.energyReport})")
    expect(panel.locator('.energy-total.generation strong')).to_have_text('42')
    tick(page)
    resolve(page, 14)
    expect(panel.locator('.energy-total.generation strong')).to_have_text('14')
    tick(page)
    resolve(page, None)
    expect(panel.locator('.energy-total.generation strong')).to_have_text('—')
