"""Plant/vendor equipment scopes; synthetic browser fixtures, no vendor sessions.

Authored for consolidated verification. These tests do not establish live UI,
hardware acceptance or independent native-speaker translation review.
"""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize("language,width", [("en", 1440), ("vi", 390)])
def test_native_groups_preserve_exact_ids_and_clear_removed_selection(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    page.goto(origin)
    result = page.evaluate("""async language => {
      const {equipmentCatalog} = await import('/static/equipment-labels.js');
      const {setEquipmentOptions} = await import('/static/equipment-scope-select.js');
      const {setLanguage} = await import('/static/i18n.js');
      setLanguage(language);
      const sites = [{id:'SIM-PLANT-A',name:'Synthetic shared plant / 测试电站'},
        {id:'SIM-PLANT-B',name:'Synthetic shared plant / 测试电站'}];
      const devices = [
        {id:'SIM-TARGET-A',site_id:'SIM-PLANT-A',integration_id:'SIM-CONNECTION-A',
          type:'INVERTER',name:'Synthetic roof',vendor_id:'SIM-SAME-SERIAL',identity:{vendor:'SVE'}},
        {id:'SIM-TARGET-B',site_id:'SIM-PLANT-B',integration_id:'SIM-CONNECTION-B',
          type:'INVERTER',name:'Synthetic roof',vendor_id:'SIM-SAME-SERIAL',identity:{vendor:'GoodWe'}},
      ];
      const before = JSON.stringify({sites,devices});
      const entries = equipmentCatalog(devices,sites);
      const label = document.createElement('label');
      label.className = 'field';
      const caption = document.createElement('span');
      caption.textContent = language === 'vi' ? 'Thiết bị thử nghiệm' : 'Synthetic equipment';
      const select = document.createElement('select');
      select.id = 'synthetic-equipment-select';
      select.setAttribute('aria-label',caption.textContent);
      label.append(caption,select);document.body.append(label);
      let changes = 0; select.onchange = () => changes++;
      const handler = select.onchange;
      const returned = setEquipmentOptions(select,entries);
      const initial = select.value;
      select.value = 'SIM-TARGET-B';select.focus();
      setEquipmentOptions(select,entries);
      const preserved = select.value;
      const focus = document.activeElement === select;
      const groups = [...select.querySelectorAll('optgroup')].map(group => ({
        label:group.label,site:group.dataset.siteId,vendor:group.dataset.vendor,
        connection:group.dataset.integrationId,
        options:[...group.children].map(option => ({id:option.value,text:option.textContent,title:option.title})),
      }));
      // A replacement with the same serial is a different device, never a fallback.
      const replacement = {...devices[1],id:'SIM-REPLACEMENT'};
      setEquipmentOptions(select,equipmentCatalog([devices[0],replacement],sites));
      const removed = select.value, removedIndex = select.selectedIndex;
      setEquipmentOptions(select,[],{placeholder:language === 'vi' ? 'Không có thiết bị' : 'No equipment'});
      const empty = {value:select.value,count:select.options.length,prompt:select.options[0].textContent};
      select.disabled = true;
      setEquipmentOptions(select,entries);
      return {groups,initial,preserved,removed,removedIndex,empty,focus,changes,
        handlerPreserved:select.onchange === handler,disabledPreserved:select.disabled,
        sameNode:returned === select,unchanged:before === JSON.stringify({sites,devices}),
        prompt:select.options[0].textContent,accessibleLabel:select.getAttribute('aria-label')};
    }""", language)
    assert result["sameNode"] and result["unchanged"] and result["focus"]
    assert result["handlerPreserved"] and result["disabledPreserved"] and result["changes"] == 0
    assert result["initial"] == result["removed"] == "" and result["removedIndex"] == 0
    assert result["preserved"] == "SIM-TARGET-B"
    assert result["prompt"] == ("Chọn thiết bị" if language == "vi" else "Choose equipment")
    assert result["accessibleLabel"] == ("Thiết bị thử nghiệm" if language == "vi" else "Synthetic equipment")
    assert result["empty"] == {"value": "", "count": 1,
                               "prompt": "Không có thiết bị" if language == "vi" else "No equipment"}
    by_vendor = {group["vendor"]: group for group in result["groups"]}
    assert len(by_vendor) == 2
    for vendor, suffix in (("SVE", "A"), ("GoodWe", "B")):
        group = by_vendor[vendor]
        assert group["label"] == f"Synthetic shared plant / 测试电站 · {vendor}"
        assert group["site"] == f"SIM-PLANT-{suffix}" and group["connection"] == f"SIM-CONNECTION-{suffix}"
        assert group["options"] == [{"id": f"SIM-TARGET-{suffix}",
                                      "text": "Synthetic roof · SIM-SAME-SERIAL",
                                      "title": group["label"] + " · Synthetic roof · SIM-SAME-SERIAL"}]


@pytest.mark.parametrize("language", ["vi", "en"])
def test_equal_plant_vendor_labels_keep_connections_separate_and_text_safe(browser_page, language):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate("""async language => {
      const {equipmentScopeGroups,setEquipmentOptions} = await import('/static/equipment-scope-select.js');
      const {setLanguage} = await import('/static/i18n.js');setLanguage(language);
      const serial = 'SIM-' + 'LONG-SERIAL-'.repeat(20);
      const title = 'Synthetic <img src=x onerror="throw 1"> · محطة اختبار';
      const entry = (id,site,connection) => Object.freeze({
        device:Object.freeze({id,site_id:site,integration_id:connection}),
        site:'Synthetic identical plant',vendor:'SVE',title,serial,label:title+' · '+serial});
      const entries = Object.freeze([entry('SIM-A1','SIM-A','SIM-C1'),
        entry('SIM-A2','SIM-A','SIM-C2'),entry('SIM-B','SIM-B','SIM-C3')]);
      const before = JSON.stringify(entries);
      const groups = equipmentScopeGroups(entries);
      const select = document.createElement('select');setEquipmentOptions(select,entries);
      return {groups:groups.map(group=>({key:group.key,label:group.label,
          ids:group.entries.map(row=>row.device.id)})),
        titles:[...select.querySelectorAll('optgroup option')].map(option=>option.title),
        values:[...select.querySelectorAll('optgroup option')].map(option=>option.value),
        serial,title,unchanged:before===JSON.stringify(entries),htmlNodes:select.querySelectorAll('img,script').length};
    }""", language)
    assert result["unchanged"] and result["htmlNodes"] == 0
    assert result["values"] == ["SIM-A1", "SIM-A2", "SIM-B"]
    groups = result["groups"]
    assert len({group["key"] for group in groups}) == len({group["label"] for group in groups}) == 3
    plant_label = "Mã nhà máy: " if language == "vi" else "Plant ID: "
    connection_label = "Kết nối: " if language == "vi" else "Connection: "
    assert groups[0]["label"] == "Synthetic identical plant · SVE · " + plant_label + "SIM-A · " + connection_label + "SIM-C1"
    assert groups[1]["label"].endswith(connection_label + "SIM-C2")
    assert groups[2]["label"] == "Synthetic identical plant · SVE · " + plant_label + "SIM-B"
    assert all(result["serial"] in title and result["title"] in title for title in result["titles"])


@pytest.mark.parametrize("language", ["en", "vi"])
def test_missing_vendor_is_localized_without_serial_brand_guessing(browser_page, language):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate("""async language => {
      const {setEquipmentOptions} = await import('/static/equipment-scope-select.js');
      const {setLanguage} = await import('/static/i18n.js');setLanguage(language);
      const select = document.createElement('select');
      setEquipmentOptions(select,[{device:{id:'SIM-OPAQUE-ID',site_id:'SIM-PLANT'},
        title:'Synthetic equipment',serial:'SIM-SVE-GOODWE-SERIAL',vendor:'',site:'',
        label:'Synthetic equipment · SIM-SVE-GOODWE-SERIAL'}]);
      const group = select.querySelector('optgroup');
      return {label:group.label,vendor:group.dataset.vendor,id:group.firstElementChild.value};
    }""", language)
    assert result == {"label": "Nhà máy chưa xác định · Hãng chưa xác định" if language == "vi" else
                      "Plant unavailable · Vendor unavailable", "vendor": "", "id": "SIM-OPAQUE-ID"}


@pytest.mark.parametrize("language,width", [("en", 1440), ("vi", 390)])
def test_schedule_checkbox_headers_stay_in_plant_and_submit_exact_device_ids(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.set_viewport_size({"width": width, "height": 1000})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")
    plant_name = "Synthetic same-name plant / Nhà máy thử nghiệm / 测试电站"
    submitted = []
    pending = []
    hold_compilation = False
    compiled_plan = {"id": "SIM-COMPILATION", "state": "BLOCKED", "schedule_name": "Synthetic weekly",
                     "source_revision": 1, "expires_at": "2030-01-01T00:00:00Z",
                     "timeline": {"timezone": "Asia/Ho_Chi_Minh", "windows": []},
                     "targets": [], "weekly_gaps": []}

    def fleet(route):
        response = route.fetch()
        body = response.json()
        base = body["devices"][0]
        body["sites"] = [{"id": f"SIM-SCOPE-{key}", "name": plant_name, "vendor": vendor,
                          "timezone": "Asia/Ho_Chi_Minh", "source": "SIMULATOR"}
                         for key, vendor in (("A", "SVE"), ("B", "GoodWe"))]
        body["devices"] = [
            {**base, "id": target, "site_id": f"SIM-SCOPE-{plant}", "integration_id": connection,
             "vendor_id": "SIM-SAME-SERIAL", "type": kind, "name": "Synthetic roof",
             "identity": {**base["identity"], "vendor": vendor, "model": "SIMULATOR MODEL"}}
            for target, plant, vendor, connection, kind in (
                ("SIM-A-SVE", "A", "SVE", "SIM-CONNECTION-A", "INVERTER"),
                ("SIM-A-GOODWE", "A", "GoodWe", "SIM-CONNECTION-B", "INVERTER"),
                ("SIM-B-GOODWE", "B", "GoodWe", "SIM-CONNECTION-C", "INVERTER"),
                ("SIM-A-METER", "A", "SVE", "SIM-CONNECTION-A", "SMART_METER"),
            )
        ]
        route.fulfill(response=response, json=body)

    def operations(route):
        response = route.fetch()
        body = response.json()
        body["schedule"] = [{"id": f"SIM-SCHEDULE-{key}", "site_id": f"SIM-SCOPE-{key}",
                             "name": f"Synthetic weekly {key}", "timezone": "Asia/Ho_Chi_Minh",
                             "slots": [], "state": "DRAFT", "revision": 1} for key in ("A", "B")]
        route.fulfill(response=response, json=body)

    def compile_schedule(route):
        submitted.append({"url": route.request.url, "body": route.request.post_data_json})
        if hold_compilation:
            pending.append(route)
        else:
            route.fulfill(json=compiled_plan)

    page.route("**/api/fleet", fleet)
    page.route("**/api/operations", operations)
    page.route("**/api/schedule-compilations**", lambda route: route.fulfill(json=[]))
    page.route("**/api/schedules/*/compile", compile_schedule)
    page.goto(origin + "/#operations/schedule-plans")
    page.reload()  # Load the synthetic inventory and schedules into the real workspace.
    targets = page.locator(".schedule-equipment-targets")
    schedule = page.get_by_label("Chọn lịch tuần" if language == "vi" else "Weekly schedule", exact=True)
    expect(schedule).to_have_value("SIM-SCHEDULE-A")
    expect(targets.locator(".equipment-scope-heading")).to_have_count(2)
    expect(targets.get_by_role("group", name=plant_name + " · SVE", exact=True)).to_be_visible()
    expect(targets.get_by_role("group", name=plant_name + " · GoodWe", exact=True)).to_be_visible()
    expect(targets.get_by_role("checkbox")).to_have_count(2)  # Other plant and meter are excluded.
    expect(targets.locator("select")).to_have_count(0)
    first = targets.get_by_role("group", name=plant_name + " · SVE", exact=True).get_by_role("checkbox")
    first.focus()
    page.keyboard.press("Space")
    expect(first).to_be_checked()
    compile_button = page.get_by_role("button", name="Kiểm tra & biên dịch" if language == "vi" else "Check & compile", exact=True)
    with page.expect_response(lambda response: response.url.endswith("/SIM-SCHEDULE-A/compile") and
                              response.request.method == "POST") as compilation:
        compile_button.click()
    assert compilation.value.status == 200
    expect(page.get_by_role("heading", name="Kết quả biên dịch" if language == "vi" else "Compilation result", exact=True)).to_be_visible()
    assert submitted[-1]["body"]["device_ids"] == ["SIM-A-SVE"]
    assert submitted[-1]["url"].endswith("/SIM-SCHEDULE-A/compile")

    schedule.select_option("SIM-SCHEDULE-B")
    expect(page.get_by_role("heading", name="Kết quả biên dịch" if language == "vi" else "Compilation result", exact=True)).to_have_count(0)
    expect(targets.locator(".equipment-scope-heading")).to_have_text([plant_name + " · GoodWe"])
    expect(targets.get_by_role("checkbox")).to_have_count(1)
    expect(targets.get_by_role("checkbox")).not_to_be_checked()
    targets.get_by_role("checkbox").check()
    with page.expect_response(lambda response: response.url.endswith("/SIM-SCHEDULE-B/compile") and
                              response.request.method == "POST") as compilation:
        compile_button.click()
    assert compilation.value.status == 200
    expect(compile_button).to_be_enabled()
    assert submitted[-1]["body"]["device_ids"] == ["SIM-B-GOODWE"]
    assert submitted[-1]["url"].endswith("/SIM-SCHEDULE-B/compile")

    # A late result for plant B must not reopen its compilation under plant A.
    hold_compilation = True
    with page.expect_request(lambda request: request.url.endswith("/SIM-SCHEDULE-B/compile") and
                             request.method == "POST"):
        compile_button.click()
    expect(compile_button).to_be_disabled()
    assert len(pending) == 1
    expect(schedule).to_be_disabled()
    scope = page.get_by_label("Phạm vi nhà máy" if language == "vi" else "Plant scope", exact=True)
    scope.select_option("SIM-SCOPE-A")
    expect(schedule).to_have_value("SIM-SCHEDULE-A")
    pending.pop().fulfill(json=compiled_plan)
    expect(compile_button).to_be_enabled()
    expect(page.get_by_role("heading", name="Kết quả biên dịch" if language == "vi" else "Compilation result", exact=True)).to_have_count(0)
    expect(targets.get_by_role("checkbox").first).not_to_be_checked()
    expect(targets.get_by_role("checkbox").nth(1)).not_to_be_checked()
    expect(targets.locator("style,[style],link[rel=stylesheet]")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
    assert page.request.get(origin + "/api/commands").json() == []
