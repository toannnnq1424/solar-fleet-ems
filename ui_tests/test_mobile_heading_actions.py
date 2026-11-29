"""Shared heading actions remain usable in both languages and themes."""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language', ['en', 'vi'])
@pytest.mark.parametrize('theme,width', [('light', 390), ('dark', 390), ('light', 600), ('dark', 1440)])
def test_heading_actions_keep_readable_balanced_boxes_across_workspaces(browser_page, language, theme, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': width, 'height': 1000})
    page.get_by_label('Language / Ngôn ngữ').select_option(language)
    page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
    for route in ['operations/main/journal', 'operations/main/rules', 'devices/main', 'reports/analytics']:
        page.goto(origin + '/#' + route)
        heading = page.locator('.page-heading')
        actions = heading.locator(':scope > .row')
        expect(actions.locator('button')).to_have_count(2)
        page.evaluate('document.fonts.ready')
        boxes = actions.locator('button').evaluate_all('''buttons=>buttons.map(button=>{
          const box=button.getBoundingClientRect(),style=getComputedStyle(button);
          return {width:box.width,height:box.height,top:box.top,scroll:button.scrollWidth,
            client:button.clientWidth,flex:style.flex,cssWidth:style.width,overflow:style.overflow};
        })''')
        if width <= 600:
            assert abs(boxes[0]['width'] - boxes[1]['width']) <= 1, (route, boxes)
            assert abs(boxes[0]['top'] - boxes[1]['top']) <= 1, (route, boxes)
            assert all(box['width'] >= 120 and 44 <= box['height'] <= 70 for box in boxes), (route, boxes)
        assert all(box['scroll'] <= box['client'] + 1 for box in boxes), (route, boxes)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), route
    assert page.request.get(origin + '/api/commands').json() == []
