"""History toolbar layout/contrast on synthetic data, never customer sessions."""

from pathlib import Path

import pytest
from playwright.sync_api import expect
from test_energy_views_extended import REPORT, open_views


@pytest.mark.parametrize('language', ['vi', 'en'])
@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_history_selected_labels_filters_and_period_alignment(browser_page, language, theme):
    page, panel = open_views(browser_page)
    page.evaluate("""async ({language,theme,report}) => {
      const {setLanguage}=await import('/static/i18n.js');
      setLanguage(language); document.documentElement.dataset.theme=theme;
      window.mountHistory(report, 'toolbar-'+language+'-'+theme);
    }""", {'language': language, 'theme': theme, 'report': REPORT})
    names = ['Biểu đồ cột', 'Bản đồ nhiệt', 'Bảng số liệu'] if language == 'vi' else [
        'Bar chart', 'Heatmap', 'Data table']
    interval = 'Khoảng hiển thị' if language == 'vi' else 'Chart interval'
    metric = 'Chỉ số' if language == 'vi' else 'Metric'
    period = 'Kỳ có dữ liệu' if language == 'vi' else 'Available period'
    page.get_by_label(interval, exact=True).select_option('week')
    page.get_by_label(period, exact=True).select_option('2026-09-28')
    assert panel.locator('.energy-history-controls select:enabled').evaluate_all("""controls=>controls.every(control=>{
      const style = getComputedStyle(control);
      const hex = style.getPropertyValue('--field-surface').trim();
      const background = 'rgb(' + hex.slice(1).match(/.{2}/g).map(value => parseInt(value, 16)).join(', ') + ')';
      return style.backgroundColor === background && style.backgroundImage === 'none' && style.boxShadow === 'none';
    })""")
    label_color = panel.locator('.energy-history-controls .field > span').first.evaluate(
        'el=>getComputedStyle(el).color')
    token = panel.evaluate("el=>getComputedStyle(el).getPropertyValue('--muted').trim().replace('#','')")
    assert label_color == 'rgb(' + ', '.join(str(int(token[i:i+2], 16)) for i in (0, 2, 4)) + ')'
    label_contrast = panel.locator('.energy-history-controls .field > span').first.evaluate("""el=>{
      const lum=color=>color.match(/[0-9.]+/g).slice(0,3).map(Number).map(v=>v/255)
        .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
        .reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
      const a=lum(getComputedStyle(el).color),b=lum(getComputedStyle(el.closest('.card')).backgroundColor);
      return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
    }""")
    assert label_contrast >= 4.5
    output = Path('work/qa-energy-history-toolbar')
    output.mkdir(parents=True, exist_ok=True)
    for width in (1280, 680, 390):
        page.set_viewport_size({'width': width, 'height': 1000})
        for index, name in enumerate(names):
            button = panel.get_by_role('button', name=name, exact=True)
            button.click()
            expect(button).to_have_attribute('aria-pressed', 'true')
            expect(panel.locator('.energy-history-views [aria-pressed="true"]')).to_have_count(1)
            contrast = button.evaluate("""el => {
              const style=getComputedStyle(el);
              const luminance=color=>color.match(/[0-9.]+/g).slice(0,3)
                .map(Number).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
                .reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
              const a=luminance(style.color),b=luminance(style.backgroundColor);
              return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
            }""")
            assert contrast >= 4.5
            assert button.evaluate('el=>el.scrollWidth<=el.clientWidth+1')
            assert panel.locator('.energy-history-controls').evaluate(
                'el=>el.scrollWidth<=el.clientWidth+1')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            if width == 390:
                tabs = [item.bounding_box() for item in panel.locator('.energy-history-views button').all()]
                assert max(item['width'] for item in tabs) - min(item['width'] for item in tabs) < 1
                assert all(item['height'] >= 44 for item in tabs)
            if index == 1:
                expect(panel.get_by_label(metric, exact=True)).to_be_visible()
                expect(panel.get_by_label(metric, exact=True)).to_be_enabled()
                expect(panel.locator('.energy-history-periods')).to_be_hidden()
            else:
                expect(panel.get_by_label(metric, exact=True)).to_be_hidden()
                expect(panel.get_by_label(period, exact=True)).to_have_value('2026-09-28')
                arrows = panel.locator('.energy-history-periods > button')
                expect(arrows.first).to_be_disabled()
                expect(arrows.last).to_be_enabled()
                boxes = [item.bounding_box() for item in [arrows.first,
                    panel.get_by_label(period, exact=True), arrows.last]]
                assert max(box['y'] for box in boxes) - min(box['y'] for box in boxes) < 1
                assert all(abs(box['height'] - 40) < 1 for box in boxes)
            bounds = panel.bounding_box()
            status = panel.get_by_role('status').bounding_box()
            page.screenshot(path=str(output / f'{language}-{theme}-{width}-{index}.png'), clip={
                'x': bounds['x'], 'y': bounds['y'], 'width': bounds['width'],
                'height': status['y'] + status['height'] - bounds['y'] + 12})
            if index == 2:
                rows = panel.locator('.energy-history-table tbody tr')
                assert rows.count() == 2
                assert max(row.bounding_box()['height'] for row in rows.all()) < 120
                assert rows.first.locator('td').nth(1).evaluate("cell=>getComputedStyle(cell).textAlign") == 'end'
