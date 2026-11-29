"""Synthetic source/receipt clocks; never a vendor or production session."""
from pathlib import Path

import pytest
from playwright.sync_api import expect


@pytest.mark.parametrize('lang,theme', [('en', 'light'), ('vi', 'dark')])
def test_clock_badge_expires_and_future_never_recovers_by_waiting(browser_page, lang, theme):
    page, origin = browser_page
    page.goto(origin)
    page.clock.install()
    page.set_viewport_size({'width': 390, 'height': 800})
    result = page.evaluate('''async ({lang,theme})=>{
      const {setLanguage}=await import('/static/i18n.js');setLanguage(lang);
      const {vendorClockBadge}=await import('/static/vendor-report.js');
      const {vendorMeasurementFresh}=await import('/static/vendor-freshness.js');
      const now=Date.now(), iso=n=>new Date(n).toISOString();
      const report={received_at:iso(now),receipt_valid_until:iso(now+600000),
        source_timestamp:iso(now),measurement_valid_until:iso(now+300000),
        measurement_fresh:true,source_clock_state:'CURRENT'};
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const ui={div:cls=>e('div','',cls),badge:(text,cls)=>e('span',text,'badge '+cls)};
      document.documentElement.dataset.theme=theme;
      const main=e('main','','card');main.append(e('h2',lang==='vi'?'Trạng thái giờ cập nhật':'Update clock status'));
      main.append(vendorClockBadge(ui,report));document.body.replaceChildren(main);
      const future={...report,source_timestamp:iso(now+60000),measurement_valid_until:iso(now+360000)};
      return {future:vendorMeasurementFresh(future,now+120000),
        unknown:vendorMeasurementFresh({...report,source_timestamp:null},now)};
    }''', {'lang': lang, 'theme': theme})
    assert result == {'future': False, 'unknown': False}
    badge = page.locator('solar-clock-view')
    expect(badge).to_contain_text('còn trong hạn' if lang == 'vi' else 'within freshness window')
    page.clock.run_for(300001)
    expect(badge).to_contain_text('đã cũ' if lang == 'vi' else 'is stale')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    folder = Path('work/qa-vendor-clock')
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f'{lang}-{theme}-390.png'))
    page.clock.run_for(300001)
    expect(badge).to_contain_text('Chưa nhận bản cập nhật đúng hạn' if lang == 'vi' else 'No recent receipt')
