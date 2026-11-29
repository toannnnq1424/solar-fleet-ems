"""Synthetic UI policy fixture; no production sessions, databases or network."""
from pathlib import Path

import pytest
from playwright.sync_api import expect


@pytest.mark.parametrize('lang,theme,width', [('vi','light',390), ('en','dark',390), ('vi','light',1440)])
def test_budget_confirmation_revision_errors_and_layout(browser_page, lang, theme, width):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 900})
    page.route('**/budget-fixture', lambda route: route.fulfill(content_type='text/html', body='''
      <html><head><meta name="viewport" content="width=device-width,initial-scale=1">
      <link rel="stylesheet" href="/static/app.css"></head><body><main class="card"></main></body></html>'''))
    page.goto(origin + '/budget-fixture')
    page.evaluate('''async ({lang,theme})=>{
      const {setLanguage}=await import('/static/i18n.js');setLanguage(lang);
      document.documentElement.dataset.theme=theme;
      const {archiveCapacity}=await import('/static/archive-capacity.js');
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const div=cls=>e('div','',cls);window.writes=[];
      const ui={e,div,p:(text,cls)=>e('p',text,cls),input:type=>{const n=e('input');n.type=type;return n;},
        field:(text,input)=>{const n=e('label',text);n.append(input);return n;},
        select:(options,value)=>{const n=e('select');for(const [v,t] of options)n.add(new Option(t,v));n.value=value;return n;},
        api:(path,body)=>body?new Promise((resolve,reject)=>window.writes.push({path,body,resolve,reject})):
          Promise.resolve({limit_bytes:268435456,used_bytes:268435000,revision:3,choices:[268435456,536870912,805306368]})};
      document.querySelector('main').append(await archiveCapacity(ui));
    }''', {'lang':lang,'theme':theme})
    select, check, save = page.get_by_role('combobox'), page.get_by_role('checkbox'), page.get_by_role('button')
    expect(save).to_be_disabled()
    select.select_option('536870912')
    expect(save).to_be_disabled()
    check.check()
    select.select_option('805306368')
    expect(check).not_to_be_checked()
    select.select_option('536870912')
    check.check()
    save.click()
    expect(save).to_be_disabled()
    assert page.evaluate('window.writes[0].body') == {'limit_bytes':536870912,'expected_revision':3,'confirmed':True}
    page.evaluate('window.writes[0].resolve({limit_bytes:536870912,used_bytes:268435000,revision:4})')
    expect(save).to_be_disabled()
    expect(page.locator('main')).to_contain_text('512 MiB')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    folder=Path('work/qa-archive-capacity')
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder/f'{lang}-{theme}-{width}.png'), full_page=True)
    select.select_option('805306368')
    check.check()
    save.click()
    assert page.evaluate('window.writes[1].body.expected_revision') == 4
    page.evaluate('window.writes[1].reject(new Error("SECRET_CANARY"))')
    expect(select).to_be_disabled()
    expect(save).to_be_disabled()
    assert 'SECRET_CANARY' not in page.locator('main').inner_text()
