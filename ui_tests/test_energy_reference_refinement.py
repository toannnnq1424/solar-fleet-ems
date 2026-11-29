"""GW-41 reference-energy visuals; synthetic fixtures only, no vendor or hardware.

Run in the main worker's consolidated phase. Screenshots use the actual shared
stylesheet/view modules, not a parallel mock implementation or a signed-in tab.
"""

from pathlib import Path

import pytest
from playwright.sync_api import expect
from test_energy_views_extended import REPORT, open_views

OUTPUT = Path(__file__).resolve().parents[1] / "work" / "qa-energy-reference-refinement"
SPLIT = {
    "ac_generation": {"status": "REPORTED", "total_kwh": 371.2, "parts_kwh": {"load": 371.2, "grid": 0}},
    "consumption": {
        "status": "REPORTED", "total_kwh": 1033.85,
        "parts_kwh": {"pv_storage": 371.2, "grid": 662.65, "generator": 0},
    },
}


def mount_summary(browser_page, language, theme, width):
    page, _ = open_views(browser_page)
    page.set_viewport_size({"width": width, "height": 1100})
    page.evaluate("""async ({language,theme,split}) => {
      const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
      document.documentElement.lang=language;document.documentElement.dataset.theme=theme;
      const {energySummary}=await import('/static/energy-summary.js');
      const allocation={status:'REPORTED',sources_kwh:{solar:100,grid:20},
        targets_kwh:{battery:30,load:90},edges:[
          {source:'solar',target:'battery',energy_kwh:30},
          {source:'solar',target:'load',energy_kwh:70},
          {source:'grid',target:'load',energy_kwh:20}]};
      // Independent interface fixtures: never calculate attribution from totals.
      window.referencePeriods={today:{distribution:split,allocation,
        generation_kwh:371.2,consumption_kwh:1033.85,import_kwh:662.65,export_kwh:0},
        month:{generation_kwh:0,consumption_kwh:null,export_kwh:0}};
      window.referenceSummary=energySummary(window.energyUI,{},window.referencePeriods);
      const card=window.energyUI.card(language==='vi'?'Điện năng':'Energy',window.referenceSummary);
      card.classList.add('dashboard-energy');document.body.replaceChildren(card);
      await document.fonts.ready;
    }""", {"language": language, "theme": theme, "split": SPLIT})
    return page, page.locator(".dashboard-energy")


def screenshot(panel, name):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    panel.screenshot(path=str(OUTPUT / f"{name}.png"))


def assert_reference_blocks(page):
    """Readability, actual nonoverlapping tracks and theme-aware contrast."""
    problems = page.evaluate("""() => {
      const problems=[];
      const rgb=color=>{
        const value=color.trim();
        if(!value.startsWith('#')) return value.match(/[0-9.]+/g).slice(0,3).map(Number);
        const hex=value.slice(1);
        const expanded=hex.length===3 ? [...hex].map(digit=>digit.repeat(2)).join('') : hex;
        return expanded.match(/.{2}/g).slice(0,3).map(part=>parseInt(part,16));
      };
      const luminance=color=>rgb(color).map(v=>v/255)
        .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
        .reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
      const contrast=(a,b)=>{
        const x=luminance(a),y=luminance(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);
      };
      for(const section of document.querySelectorAll('.distribution-section')) {
        const body=section.querySelector('.distribution-body'),style=getComputedStyle(body);
        const bounds=body.getBoundingClientRect();
        const ring=body.querySelector('.distribution-ring').getBoundingClientRect();
        if(ring.left<bounds.left-1||ring.right>bounds.right+1||
           ring.top<bounds.top-1||ring.bottom>bounds.bottom+1) problems.push('ring outside block');
        const colors=['--distribution-local-bg','--distribution-side-bg','--surface']
          .map(key=>style.getPropertyValue(key).trim());
        if(new Set(colors).size!==3) problems.push('missing per-side background tones');
        if(['::before','::after'].some(part=>getComputedStyle(body,part).backgroundImage!=='none'))
          problems.push('decorative gloss');
        if(body.classList.contains('with-generator')) colors.push(style.getPropertyValue('--distribution-generator-bg').trim());
        for(const el of section.querySelectorAll('.distribution-label-name,.distribution-value,.distribution-percent')) {
          const box=el.getBoundingClientRect();
          if(box.left<ring.right-1&&box.right>ring.left+1&&box.top<ring.bottom-1&&box.bottom>ring.top+1)
            problems.push('ring overlaps '+el.textContent);
          if(box.left<bounds.left-1||box.right>bounds.right+1||el.scrollWidth>el.clientWidth+1)
            problems.push('clipped '+el.textContent);
          // Check the text against each flat background and the surrounding surface.
          if(colors.some(color=>contrast(getComputedStyle(el).color,color)<4.5))
            problems.push('contrast '+el.textContent);
        }
        for(const [selector,min] of [['.distribution-label-name',13],
          ['.distribution-value strong',20],['.distribution-percent',14]]) {
          for(const el of section.querySelectorAll(selector))
            if(parseFloat(getComputedStyle(el).fontSize)<min) problems.push('small type '+selector);
        }
        if(bounds.height>(body.classList.contains('with-generator')?430:320)) problems.push('unnecessarily tall block');
      }
      if(document.documentElement.scrollWidth>innerWidth+1) problems.push('page overflow');
      return problems;
    }""")
    assert not problems, problems


@pytest.mark.parametrize("width", [390, 840, 1440])
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("language", ["vi", "en"])
def test_reference_consumption_blocks_layout_values_switching_and_missing(browser_page, language, theme, width):
    page, panel = mount_summary(browser_page, language, theme, width)
    ac = panel.locator('[data-distribution="ac_generation"]')
    consumption = panel.locator('[data-distribution="consumption"]')
    headings = ["Phát điện AC", "Lượng điện năng tiêu thụ"] if language == "vi" else [
        "AC generation", "Energy consumption",
    ]
    labels = ["Tới Tải", "Tới Lưới", "Từ PV và pin", "Từ Lưới"] if language == "vi" else [
        "To Load", "To Grid", "From PV and battery", "From Grid",
    ]
    expect(panel.locator(".distribution-section h3")).to_have_text(headings)
    expect(panel.locator(".distribution-label-name")).to_have_text(labels)
    # This browser context uses en-GB regardless of the UI label language.
    decimal = "."
    expect(ac.locator(".distribution-percent")).to_have_text([f"100{decimal}00 %", f"0{decimal}00 %"])
    expect(consumption.locator(".distribution-percent")).to_have_text([f"35{decimal}90 %", f"64{decimal}10 %"])
    expect(consumption.locator(".distribution-total")).to_have_text(f"1{decimal}03 MWh")
    expect(panel.locator(".energy-unit-label")).to_be_hidden()
    assert_reference_blocks(page)
    first, second = [item.bounding_box() for item in panel.locator(".distribution-section").all()]
    if width == 1440:
        assert abs(first["y"] - second["y"]) < 1
    else:
        assert second["y"] >= first["y"] + first["height"]
    panel.locator(".distribution-label").first.focus()
    expect(panel.locator(".distribution-label").first).to_be_focused()
    screenshot(panel, f"consumption-{language}-{theme}-{width}")
    if width == 1440:
        # The sidebar dashboard can contain a narrow card on a wide screen.
        panel.evaluate("el=>el.style.width='390px'")
        assert_reference_blocks(page)
        screenshot(panel, f"embedded-consumption-{language}-{theme}-{width}")
        panel.evaluate("el=>el.style.removeProperty('width')")

    # No vendor refresh or data fetch is caused by display-mode/period changes.
    requests = []
    page.on("request", lambda request: requests.append(request.url))
    flow = "Dòng chảy năng lượng" if language == "vi" else "Energy flow"
    consumption_view = "Giám sát tiêu thụ" if language == "vi" else "Consumption monitoring"
    panel.get_by_role("button", name=flow, exact=True).click()
    expect(panel.locator(".allocation-link")).to_have_count(3)
    expect(panel.locator('.allocation-link[data-source="grid"][data-target="battery"]')).to_have_count(0)
    panel.get_by_role("button", name=consumption_view, exact=True).click()
    expect(consumption.locator(".distribution-percent")).to_have_text([f"35{decimal}90 %", f"64{decimal}10 %"])
    panel.get_by_role("button", name="Tháng" if language == "vi" else "Month", exact=True).click()
    expect(panel.locator(".distribution-section")).to_have_count(0)
    expect(panel.locator('.energy-total[data-metric="generation_kwh"] strong')).to_have_text("0")
    expect(panel.locator('.energy-total[data-metric="consumption_kwh"] strong')).to_have_text("—")
    panel.get_by_role("button", name="Hôm nay" if language == "vi" else "Today", exact=True).click()
    expect(panel.get_by_role("button", name=consumption_view, exact=True)).to_have_attribute("aria-pressed", "true")
    assert not requests

    page.evaluate("""() => {
      const distribution=structuredClone(window.referencePeriods.today.distribution);
      for(const split of Object.values(distribution)) {
        split.total_kwh=0;for(const key in split.parts_kwh) split.parts_kwh[key]=0;
      }
      window.referenceSummary.updatePeriods({},{today:{distribution}});
    }""")
    expect(panel.locator(".distribution-arc")).to_have_count(0)
    expect(panel.locator(".distribution-value strong")).to_have_text([f"0{decimal}00"] * 4)
    expect(panel.locator(".distribution-percent")).to_have_text(["—"] * 4)
    expect(panel.locator(".distribution-total")).to_have_text([f"0{decimal}00 kWh"] * 2)
    assert_reference_blocks(page)
    if width == 390:
        screenshot(panel, f"zero-{language}-{theme}-{width}")

    page.evaluate("""() => {
      const distribution=structuredClone(window.referencePeriods.today.distribution);
      distribution.ac_generation.status='INVALID';
      distribution.consumption.total_kwh=null;
      distribution.consumption.parts_kwh.pv_storage=null;
      window.referenceSummary.updatePeriods({},{today:{distribution}});
    }""")
    expect(ac.locator(".distribution-value strong")).to_have_text(["—", "—"])
    expect(panel.locator(".distribution-total strong")).to_have_text(["—", "—"])
    expect(panel.locator(".distribution-percent")).to_have_text(["—"] * 4)
    expect(panel.locator(".distribution-arc")).to_have_count(0)
    expect(consumption.locator(".distribution-value strong")).to_have_text(["—", f"662{decimal}65"])
    # Invalid numbers cannot resurface through native hover/accessibility text.
    assert "371" not in ac.locator(".distribution-label").first.get_attribute("title")
    assert_reference_blocks(page)
    # Chromium/Playwright's month-input interaction can leave style="" after
    # temporary actionability work. It contains no CSS and is not route styling.
    expect(panel.locator('style, [style]:not([style=""]), link[rel=stylesheet]')).to_have_count(0)
    if width == 390:
        screenshot(panel, f"missing-{language}-{theme}-{width}")

    page.evaluate("""() => {
      const distribution=structuredClone(window.referencePeriods.today.distribution);
      distribution.consumption.parts_kwh.generator=100;
      distribution.consumption.total_kwh+=100;
      window.referenceSummary.updatePeriods({},{today:{distribution}});
    }""")
    expect(consumption.locator(".distribution-label-name")).to_have_text(labels[2:] + [
        "Từ máy phát điện" if language == "vi" else "From generator"])
    expect(consumption.locator(".distribution-arc")).to_have_count(3)
    shares = consumption.locator(".distribution-percent").all_text_contents()
    assert round(sum(float(share.removesuffix(" %").replace(",", ".")) for share in shares), 2) == 100
    assert_reference_blocks(page)
    if width == 390:
        screenshot(panel, f"generator-{language}-{theme}-{width}")


def assert_history_controls(panel):
    problems = panel.locator(".energy-history-controls").evaluate("""root => {
      const problems=[];
      for(const el of root.querySelectorAll('button,input,select,.field')) {
        if(!el.getClientRects().length) continue;
        const box=el.getBoundingClientRect(),bounds=root.getBoundingClientRect();
        if(box.left<bounds.left-1||box.right>bounds.right+1||el.scrollWidth>el.clientWidth+1)
          problems.push('overflow '+(el.getAttribute('aria-label')||el.textContent));
      }
      for(const el of root.querySelectorAll('.energy-history-views button')) {
        if(!el.textContent.trim()||el.scrollHeight>el.clientHeight+1) problems.push('clipped view label');
        if(el.getBoundingClientRect().height<44) problems.push('small touch target');
      }
      const selected=root.querySelector('.energy-history-views [aria-pressed="true"]');
      if(!selected) problems.push('missing selected view');
      else {
        const style=getComputedStyle(selected);
        const lum=color=>color.match(/[0-9.]+/g).slice(0,3).map(Number).map(v=>v/255)
          .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
          .reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
        const a=lum(style.color),b=lum(style.backgroundColor);
        if((Math.max(a,b)+.05)/(Math.min(a,b)+.05)<4.5) problems.push('selected-label contrast');
      }
      return problems;
    }""")
    assert not problems, problems


@pytest.mark.parametrize("width", [390, 840, 1440])
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("language", ["vi", "en"])
def test_history_views_keep_labels_alignment_and_truthful_zero_missing(browser_page, language, theme, width):
    page, panel = open_views(browser_page)
    page.set_viewport_size({"width": width, "height": 1100})
    page.evaluate("""async ({language,theme,report}) => {
      const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
      document.documentElement.lang=language;document.documentElement.dataset.theme=theme;
      // Match the real shell's async btn/finally behaviour. A synchronous-only
      // fixture otherwise misses the boundary-arrow re-enabling regression.
      const fixtureButton=window.energyUI.btn;
      window.energyUI.btn=(text,action,cls)=>{
        const button=fixtureButton(text,()=>{},cls);
        button.onclick=async()=>{
          button.disabled=true;
          try {await action();} finally {button.disabled=false;}
        };
        return button;
      };
      window.mountHistory(report,'reference-'+language+'-'+theme);
      await document.fonts.ready;
    }""", {"language": language, "theme": theme, "report": REPORT})
    interval, period, metric, month = ["Khoảng hiển thị", "Kỳ có dữ liệu", "Chỉ số", "Tháng hiển thị"] if language == "vi" else [
        "Chart interval", "Available period", "Metric", "Displayed month",
    ]
    names = ["Biểu đồ cột", "Bản đồ nhiệt", "Bảng số liệu"] if language == "vi" else ["Bar chart", "Heatmap", "Data table"]
    panel.get_by_label(interval, exact=True).select_option("week")
    panel.get_by_label(period, exact=True).select_option("2026-09-28")
    requests = []
    page.on("request", lambda request: requests.append(request.url))
    for index in (0, 1, 2, 0):
        button = panel.get_by_role("button", name=names[index], exact=True)
        button.click()
        expect(button).to_have_attribute("aria-pressed", "true")
        expect(panel.locator('.energy-history-views [aria-pressed="true"]')).to_have_count(1)
        assert_history_controls(panel)
        if index == 1:
            expect(panel.locator(".energy-history-periods")).to_be_hidden()
            expect(panel.get_by_label(month, exact=True)).to_be_visible()
            expect(panel.get_by_label(metric, exact=True)).to_be_enabled()
            panel.get_by_label(month, exact=True).fill("2026-10")
            panel.get_by_label(month, exact=True).press("Tab")
            panel.get_by_label(metric, exact=True).select_option("self_use_kwh")
            zero = panel.locator('.calendar-day[data-day="2026-10-01"]')
            missing = panel.locator('.calendar-day[data-day="2026-10-02"]')
            expect(zero).to_have_class("calendar-day zero")
            expect(zero.locator(".calendar-day-value")).to_have_text("0")
            expect(missing.locator(".calendar-day-value")).to_have_text("—")
            zero.focus()
            zero.press("ArrowRight")
            expect(missing).to_be_focused()
            expect(panel.locator(".calendar-inspector")).to_contain_text(
                "Không được hiểu là 0" if language == "vi" else "Missing does not mean zero")
            missing.press("Escape")
            panel.get_by_label(metric, exact=True).focus()
        else:
            expect(panel.get_by_label(metric, exact=True)).to_be_hidden()
            expect(panel.get_by_label(period, exact=True)).to_have_value("2026-09-28")
            arrows = panel.locator(".energy-history-periods > button")
            expect(arrows.first).to_be_disabled()
            expect(arrows.last).to_be_enabled()
            boxes = [node.bounding_box() for node in [arrows.first, panel.get_by_label(period, exact=True), arrows.last]]
            assert max(box["y"] for box in boxes) - min(box["y"] for box in boxes) < 1
            assert all(abs(box["height"] - 40) < 1 for box in boxes)
            expect(panel.get_by_role("status")).to_contain_text("2/7")
            if index == 0:
                expect(panel.locator('.energy-zero[data-day="2026-10-01"]')).to_have_count(4)
            else:
                expect(panel.locator("tbody tr")).to_have_count(2)
                expect(panel.locator("tbody tr").filter(has_text="2026-09-30")).to_contain_text("—")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        screenshot(panel, f"history-{language}-{theme}-{width}-{index}")
    arrows = panel.locator(".energy-history-periods > button")
    arrows.last.click()
    expect(panel.get_by_label(period, exact=True)).to_have_value("2026-10-05")
    page.evaluate("() => Promise.resolve()")
    expect(arrows.last).to_be_disabled()
    arrows.first.click()
    expect(panel.get_by_label(period, exact=True)).to_have_value("2026-09-28")
    page.evaluate("() => Promise.resolve()")
    expect(arrows.first).to_be_disabled()
    assert not requests
    expect(panel.locator('style, [style]:not([style=""]), link[rel=stylesheet]')).to_have_count(0)


def test_independent_split_denominators_do_not_force_unrelated_rates_to_100(browser_page):
    page, panel = mount_summary(browser_page, "en", "light", 840)
    page.evaluate("""() => window.referenceSummary.updatePeriods({},{today:{distribution:{
      ac_generation:{status:'REPORTED',total_kwh:100,parts_kwh:{load:80,grid:20}},
      consumption:{status:'REPORTED',total_kwh:1000,parts_kwh:{pv_storage:80,grid:920,generator:0}}
    }}})""")
    expect(panel.locator('[data-distribution="ac_generation"] .distribution-percent')).to_have_text(["80.00 %", "20.00 %"])
    expect(panel.locator('[data-distribution="consumption"] .distribution-percent')).to_have_text(["8.00 %", "92.00 %"])
    expect(panel.locator(".distribution-total")).to_have_text(["100.00 kWh", "1.00 MWh"])
    page.evaluate("""() => window.referenceSummary.updatePeriods({},{today:{distribution:{
      ac_generation:{status:'REPORTED',total_kwh:101,parts_kwh:{load:80,grid:20}},
      consumption:{status:'REPORTED',total_kwh:1000,parts_kwh:{pv_storage:80,grid:920}}
    }}})""")
    # A mismatching total or an unreported generator is not silently repaired.
    expect(panel.locator(".distribution-percent")).to_have_text(["—"] * 4)
    expect(panel.locator(".distribution-arc")).to_have_count(0)
    expect(panel.locator(".distribution-total")).to_have_text(["101.00 kWh", "1.00 MWh"])


@pytest.mark.parametrize("language", ["vi", "en"])
def test_short_allocation_nodes_show_reported_zero_without_invented_paths(browser_page, language):
    page, _ = mount_summary(browser_page, language, "light", 390)
    page.evaluate("""async () => {
      const {energyAllocation}=await import('/static/energy-allocation.js');
      window.drawReferenceAllocation=value=>document.body.replaceChildren(energyAllocation(window.energyUI,value));
      window.drawReferenceAllocation({status:'REPORTED',sources_kwh:{grid:0},targets_kwh:{load:0},
        edges:[{source:'grid',target:'load',energy_kwh:0}]});await document.fonts.ready;
    }""")
    expect(page.locator(".allocation-node-value")).to_have_text(["0 kWh", "0 kWh"])
    expect(page.locator(".allocation-link, .allocation-node-percent")).to_have_count(0)
    assert page.locator(".allocation-node").evaluate_all("""nodes=>nodes.every(node=>{
      const box=node.querySelector('rect').getBBox();
      return [...node.querySelectorAll('text')].every(text=>{
        const label=text.getBBox();return label.y>=box.y&&label.y+label.height<=box.y+box.height;
      });
    })""")
    page.evaluate("""() => window.drawReferenceAllocation({status:'REPORTED',sources_kwh:{grid:0},
      edges:[{source:'grid',target:'load',energy_kwh:0}]})""")
    expect(page.locator('.allocation-node[data-side="target"] .allocation-node-value')).to_have_text("—")
    expect(page.locator(".allocation-link, .allocation-node-percent")).to_have_count(0)
    expect(page.locator(".allocation-partial")).to_be_visible()
