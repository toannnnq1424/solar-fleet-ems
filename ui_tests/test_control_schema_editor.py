"""Command input contracts; isolated fixtures only, never vendor sessions or hardware."""

import json
from datetime import datetime, timedelta, timezone

import pytest
from conftest import login, select_control_function
from playwright.sync_api import expect

NUMBER = {"type": "number", "minimum": 0, "maximum": 50, "default": 25}
ROW = {
    "type": "object",
    "required": ["value", "enabled", "label"],
    "properties": {
        "value": {**NUMBER, "title": "Value"},
        "enabled": {"type": "boolean", "title": "Enabled", "default": False},
        "label": {"type": "string", "title": "Label", "maxLength": 30},
    },
}


def mount_schema(page, origin, schema, options=None, language="en", theme="light"):
    """Load the real editor/CSS with DOM helpers matching the shared form helpers."""
    requests = []

    def deny_api(route):
        requests.append(route.request.url)
        route.abort()

    page.route("**/api/**", deny_api)
    page.route("**/control-schema-fixture", lambda route: route.fulfill(
        content_type="text/html",
        body="""<!doctype html><html><head>
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <link rel="stylesheet" href="/static/app.css"></head><body>
        <main class="card"><div id="editor"></div>
        <button type="button" id="read">Read parameters</button>
        <pre id="result"></pre><p id="error" role="alert"></p></main></body></html>""",
    ))
    page.goto(origin + "/control-schema-fixture")
    page.evaluate("""async ({schema,options,language,theme}) => {
      const {schemaControl}=await import('/static/schema-form.js');
      const {setLanguage}=await import('/static/i18n.js');
      setLanguage(language);document.documentElement.dataset.theme=theme;
      const e=(tag,text='',cls='')=>{
        const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;
      };
      const div=(cls,...children)=>{
        const n=e('div','',cls);n.append(...children.filter(Boolean));return n;
      };
      const input=(type='text',value='')=>{
        const n=e('input');n.type=type;n.value=value??'';return n;
      };
      const select=(options,value='')=>{
        const n=e('select');
        for(const [id,label] of options){const o=e('option',label);o.value=id;n.append(o);}
        n.value=value;if(n.selectedIndex<0&&options.length)n.selectedIndex=0;return n;
      };
      let sequence=0;
      const field=(label,control)=>{
        const caption=e('span',label);caption.id='schema-field-'+(++sequence);
        control.setAttribute('aria-labelledby',caption.id);
        const n=e('label','','field');n.append(caption,control);return n;
      };
      const error=document.querySelector('#error');
      const btn=(text,action,cls='')=>{
        const n=e('button',text,cls);n.type='button';
        // Match workspace.js: the helper restores disabled after awaiting action.
        n.onclick=async()=>{
          n.disabled=true;
          try{await action();}catch(err){error.textContent=err.message;}
          finally{n.disabled=false;}
        };return n;
      };
      window.mountSchema=(nextSchema,nextOptions)=>{
        window.schemaInput={schema:nextSchema,options:nextOptions};
        window.schemaBefore=JSON.stringify(window.schemaInput);
        window.schemaResult=null;window.schemaMounted=false;
        error.textContent='';document.querySelector('#result').textContent='';
        document.querySelector('#editor').replaceChildren();
        try{
          window.schemaEditor=schemaControl(nextSchema,{e,div,input,select,field,btn},0,nextOptions);
          document.querySelector('#editor').append(window.schemaEditor.node);
          window.schemaMounted=true;
        }catch(err){error.textContent=err.message;}
      };
      document.querySelector('#read').onclick=()=>{
        error.textContent='';
        try{
          const value=window.schemaEditor.read();
          window.schemaResult={ok:true,value,json:JSON.stringify(value)};
          document.querySelector('#result').textContent=JSON.stringify(value);
        }catch(err){
          window.schemaResult={ok:false,error:err.message};error.textContent=err.message;
        }
      };
      window.mountSchema(schema,options);
    }""", {"schema": schema, "options": {} if options is None else options,
            "language": language, "theme": theme})
    return page.locator("#editor"), requests


def read_schema(page):
    page.get_by_role("button", name="Read parameters", exact=True).click()
    return page.evaluate("window.schemaResult")


def assert_value(page, expected):
    result = read_schema(page)
    assert result["ok"], result
    # JSON distinguishes numeric zero from false, and empty text from an empty list.
    assert result["json"] == json.dumps(expected, separators=(",", ":"))


@pytest.mark.parametrize("schema,expected", [
    (NUMBER, 25),
    ({"enum": [False, 0, ""]}, False),
    ({"type": "boolean"}, False),
    ({"type": "string", "default": "legacy"}, "legacy"),
    ({"type": "array", "minItems": 1, "maxItems": 2,
      "items": {"type": "number", "minimum": 0, "maximum": 1}}, [0]),
    ({"type": "array", "maxItems": 0, "items": NUMBER}, []),
])
def test_legacy_callers_keep_their_existing_defaults(browser_page, schema, expected):
    page, origin = browser_page
    _, requests = mount_schema(page, origin, schema)
    assert_value(page, expected)
    assert not requests


@pytest.mark.parametrize("initial", [0, False, ""])
def test_restored_enum_values_keep_their_types(browser_page, initial):
    page, origin = browser_page
    root, requests = mount_schema(page, origin, {"enum": [0, False, ""]},
                                  {"blank": True, "initial": initial})
    expect(root.locator("select")).not_to_have_value("")
    assert_value(page, initial)
    assert not requests


@pytest.mark.parametrize("language", ["en", "vi"])
@pytest.mark.parametrize("enabled", [True, False])
def test_single_boolean_enum_is_localized_explicit_and_stays_boolean(
    browser_page, language, enabled,
):
    page, origin = browser_page
    schema = {"enum": [enabled], "default": enabled}
    root, requests = mount_schema(page, origin, schema, {"blank": True}, language)
    choice = root.get_by_role("combobox")
    expect(choice).to_have_value("")
    label = ("Bật" if enabled else "Tắt") if language == "vi" else ("On" if enabled else "Off")
    expect(choice.locator("option")).to_have_text([
        "Chọn giá trị" if language == "vi" else "Choose a value", label,
    ])
    assert not read_schema(page)["ok"]
    choice.select_option("0")
    assert_value(page, enabled)
    page.evaluate("({schema,enabled})=>window.mountSchema(schema,{blank:true,initial:enabled})",
                  {"schema": schema, "enabled": enabled})
    expect(choice).to_have_value("0")
    assert_value(page, enabled)
    assert not requests


def test_restored_draft_keeps_zero_false_empty_and_omitted_values(browser_page):
    page, origin = browser_page
    schema = {"type": "object", "required": ["value", "enabled", "label", "rows"],
              "properties": {**ROW["properties"],
                             "rows": {"type": "array", "maxItems": 2, "items": NUMBER},
                             "optional": {"type": "boolean"}}}
    initial = {"value": 0, "enabled": False, "label": "", "rows": [], "optional": False}
    root, requests = mount_schema(page, origin, schema, {"blank": True, "initial": initial})
    expect(root.get_by_label("Include Parameter 5", exact=True)).to_be_checked()
    expect(root.get_by_label("Value", exact=True)).to_have_value("0")
    assert_value(page, initial)
    assert page.evaluate("JSON.stringify(window.schemaInput)===window.schemaBefore")
    root.get_by_label("Include Parameter 5", exact=True).uncheck()
    assert_value(page, {key: value for key, value in initial.items() if key != "optional"})
    root.get_by_label("Include Parameter 5", exact=True).check()
    assert_value(page, initial)
    assert not requests


@pytest.mark.parametrize("language,theme,width", [
    ("en", "light", 1440), ("vi", "dark", 1440),
    ("en", "dark", 390), ("vi", "light", 390),
])
def test_numbered_rows_keep_values_and_enforce_add_remove_limits(
    browser_page, language, theme, width,
):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    root, requests = mount_schema(
        page, origin, {"type": "array", "minItems": 1, "maxItems": 3, "items": ROW},
        {"blank": True}, language, theme,
    )
    vi = language == "vi"
    row_name = "Dòng" if vi else "Row"
    remove_name = "Xóa dòng" if vi else "Remove row"
    add = root.get_by_role("button", name="+ Thêm dòng" if vi else "+ Add row", exact=True)
    summary = root.locator(".schema-array-summary")
    expect(root.get_by_role("heading")).to_have_text([f"{row_name} 1"])
    expect(root.get_by_role("button", name=f"{remove_name} 1", exact=True)).to_be_disabled()
    expect(summary).to_have_text("1 / 3 dòng" if vi else "1 / 3 rows")
    expect(summary).to_have_attribute('title', 'Cho phép 1–3 dòng.' if vi else 'Allow 1–3 rows.')
    assert not read_schema(page)["ok"]  # Required initial row has no implicit defaults.

    def fill_row(index, value, enabled, label):
        row = root.get_by_role("group", name=f"{row_name} {index}", exact=True)
        row.get_by_label("Value", exact=True).fill(str(value))
        row.get_by_label("Enabled", exact=True).select_option(str(enabled).lower())
        row.get_by_role("textbox").fill(label)

    fill_row(1, 0, False, "first")
    add.focus()
    add.press("Enter")
    second = root.get_by_role("group", name=f"{row_name} 2", exact=True)
    expect(second.get_by_label("Value", exact=True)).to_be_focused()
    expect(second.get_by_label("Value", exact=True)).to_have_value("")
    expect(second.get_by_label("Enabled", exact=True)).to_have_value("")
    assert not read_schema(page)["ok"]
    fill_row(2, 22, True, "second")
    add.click()
    fill_row(3, 33, False, "third")
    expect(add).to_be_disabled()  # Includes shared async button's finally block.
    expect(summary).to_have_text("3 / 3 dòng" if vi else "3 / 3 rows")
    add.evaluate("node=>node.click()")
    expect(root.locator(".array-row")).to_have_count(3)
    root.get_by_role("button", name=f"{remove_name} 2", exact=True).click()
    expect(root.get_by_role("heading")).to_have_text([f"{row_name} 1", f"{row_name} 2"])
    expect(add).to_be_enabled()
    assert_value(page, [{"value": 0, "enabled": False, "label": "first"},
                        {"value": 33, "enabled": False, "label": "third"}])
    root.get_by_role("button", name=f"{remove_name} 1", exact=True).click()
    remove = root.get_by_role("button", name=f"{remove_name} 1", exact=True)
    expect(remove).to_be_disabled()
    remove.evaluate("node=>node.click()")
    expect(root.locator(".array-row")).to_have_count(1)
    expect(root.get_by_role("heading")).to_have_text([f"{row_name} 1"])
    assert_value(page, [{"value": 33, "enabled": False, "label": "third"}])
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert page.evaluate("JSON.stringify(window.schemaInput)===window.schemaBefore")
    assert not requests


def test_new_empty_list_requires_a_choice_and_zero_maximum_is_valid(browser_page):
    page, origin = browser_page
    root, requests = mount_schema(page, origin,
                                  {"type": "array", "minItems": 0, "maxItems": 0, "items": NUMBER},
                                  {"blank": True})
    expect(root.get_by_role("button", name="+ Add row", exact=True)).to_be_disabled()
    assert not read_schema(page)["ok"]
    empty = root.get_by_role("button", name="Use empty list", exact=True)
    empty.click()
    expect(empty).to_be_disabled()
    expect(root.get_by_role("status")).to_have_text("0 / 0 rows · Empty")
    assert_value(page, [])
    assert not requests


def test_new_empty_text_requires_a_choice_and_zero_max_length_is_preserved(browser_page):
    page, origin = browser_page
    root, requests = mount_schema(page, origin, {"type": "string", "maxLength": 0}, {"blank": True})
    expect(root.get_by_role("textbox")).to_have_attribute("maxlength", "0")
    assert not read_schema(page)["ok"]
    root.get_by_role("button", name="Use empty value", exact=True).click()
    assert_value(page, "")
    assert not requests


def test_optional_new_value_is_omitted_until_included_and_entered(browser_page):
    page, origin = browser_page
    root, requests = mount_schema(page, origin,
                                  {"type": "object", "properties": {"value": NUMBER}},
                                  {"blank": True})
    assert_value(page, {})
    include = root.get_by_label("Include New value", exact=True)
    include.check()
    assert not read_schema(page)["ok"]
    root.get_by_label("New value", exact=True).fill("0")
    assert_value(page, {"value": 0})
    include.uncheck()
    assert_value(page, {})
    include.check()
    assert_value(page, {"value": 0})
    assert not requests


@pytest.mark.parametrize("bounds", [
    {"minItems": -1, "maxItems": 2}, {"maxItems": -1},
    {"minItems": 3, "maxItems": 2}, {"minItems": 1.5, "maxItems": 2},
    {"minItems": None, "maxItems": 2}, {"maxItems": 2.5},
    {"maxItems": 169}, {"maxItems": None}, {},
])
def test_invalid_array_bounds_are_rejected_without_padding_or_hanging(browser_page, bounds):
    page, origin = browser_page
    root, requests = mount_schema(page, origin, {"type": "array", "items": NUMBER, **bounds},
                                  {"blank": True})
    assert page.evaluate("window.schemaMounted") is False
    expect(page.get_by_role("alert")).to_have_text("A bounded model-specific row count is required.")
    expect(root.locator(".array-row")).to_have_count(0)
    assert not requests


@pytest.mark.parametrize("bounds", [
    {"minimum": 5, "maximum": 1}, {"minimum": None, "maximum": 1},
    {"minimum": "0", "maximum": 1}, {"minimum": 0, "maximum": None},
    {"minimum": 0, "maximum": 1, "multipleOf": 0},
    {"minimum": 0, "maximum": 1, "multipleOf": -1},
])
def test_invalid_numeric_bounds_do_not_create_a_default_value(browser_page, bounds):
    page, origin = browser_page
    root, requests = mount_schema(page, origin, {"type": "number", **bounds}, {"blank": True})
    assert page.evaluate("window.schemaMounted") is False
    expect(page.get_by_role("alert")).to_have_text("Verified parameter bounds are required.")
    expect(root.locator("input")).to_have_count(0)
    assert not requests


@pytest.mark.parametrize("initial", [None, [], [0, 1, 2], False])
def test_invalid_restored_row_counts_are_not_silently_repaired(browser_page, initial):
    page, origin = browser_page
    _, requests = mount_schema(page, origin,
                               {"type": "array", "minItems": 1, "maxItems": 2, "items": NUMBER},
                               {"blank": True, "initial": initial})
    assert page.evaluate("window.schemaMounted") is False
    expect(page.get_by_role("alert")).to_have_text("Draft row count is outside the profile's limits.")
    assert page.evaluate("JSON.stringify(window.schemaInput)===window.schemaBefore")
    assert not requests


@pytest.mark.parametrize("language,theme,width", [("en", "light", 1440), ("vi", "dark", 390)])
def test_actual_command_form_requires_explicit_values_before_preview(
    browser_page, language, theme, width,
):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    vi = language == "vi"
    plans, commands = [], []

    def control_state(route):
        response = route.fetch()
        data = response.json()
        for capability in data["intent_capabilities"]:
            if capability["intent"] == "SET_MAX_CHARGE_CURRENT":
                # Extend the already verified simulator capability; no real grant.
                capability["constraints"] = {
                    "value": {"min": 0, "max": 50, "step": 1, "unit": "A"},
                    "mode": {"enum": [0, False, ""]},
                    "enabled": {"json_schema": {"type": "boolean", "default": False}},
                    "note": {"json_schema": {"type": "string", "default": "UNTOUCHED_DEFAULT"}},
                    "rows": {"json_schema": {"type": "array", "minItems": 1, "maxItems": 2,
                                             "items": NUMBER}},
                    "constructor": {"min": 0, "max": 1, "step": 1, "unit": "kW"},
                }
        route.fulfill(response=response, json=data)

    def preview(route):
        body = route.request.post_data_json
        plans.append(body)
        route.fulfill(json={
            "id": "SIM-SCHEMA-PLAN", "digest": "SIM-SCHEMA-DIGEST", "intent": body["intent"],
            "previous": {}, "expected": body["parameters"], "risks": [],
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
        })

    def deny_command(route):
        if route.request.method == "POST":
            commands.append(route.request.post_data_json)
            route.fulfill(status=409, json={"detail": "SIMULATOR_COMMAND_DENIED"})
        else:
            route.continue_()

    page.route("**/api/control/device-state/*", control_state)
    page.route("**/api/plans", preview)
    page.route("**/api/commands", deny_command)
    login(page, origin, "ui-admin")
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    page.goto(origin + "/#operations/main")
    page.reload()
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    select_control_function(page, "SET_MAX_CHARGE_CURRENT")
    page.get_by_role("button", name="Xem trước thay đổi" if vi else "Preview change", exact=True).click()
    dialog = page.get_by_role("dialog")
    form = dialog.locator("form")
    expect(form).to_be_visible()
    expect(form).to_contain_text("Chọn giá trị mới" if vi else "Choose new values")
    expect(form.get_by_label("Giá trị mới (A)" if vi else "New value (A)", exact=True)).to_have_value("")
    expect(form.get_by_label("Chế độ" if vi else "Mode", exact=True)).to_have_value("")
    expect(form.get_by_label("Trạng thái" if vi else "State", exact=True)).to_have_value("")
    expect(form.get_by_role("textbox")).to_have_value("")
    row = form.get_by_role("group", name="Dòng 1" if vi else "Row 1", exact=True)
    expect(row.locator("input")).to_have_value("")
    submit = form.get_by_role("button", name="Kiểm tra & xem trước" if vi else "Validate & preview", exact=True)

    def blocked():
        submit.click()
        expect(form.get_by_role("alert")).not_to_be_empty()
        assert plans == []
        assert commands == []

    blocked()
    form.get_by_label("Giá trị mới (A)" if vi else "New value (A)", exact=True).fill("0")
    blocked()
    form.get_by_label("Chế độ" if vi else "Mode", exact=True).select_option("0")
    blocked()
    form.get_by_label("Trạng thái" if vi else "State", exact=True).select_option("false")
    blocked()
    form.get_by_role("button", name="Dùng giá trị rỗng" if vi else "Use empty value", exact=True).click()
    blocked()  # New array row is still blank, even though its schema has a default.
    row.locator("input").fill("0")
    blocked()
    # An unknown reviewed key, including an Object-prototype name, receives a
    # neutral caption while retaining its exact submitted key and explicit zero.
    form.get_by_label("Thông số 6 (kW)" if vi else "Parameter 6 (kW)", exact=True).fill("0")
    submit.click()
    expect(page.locator("#dialog-title")).to_have_text("Xem trước thay đổi" if vi else "Preview change")
    preview_table = dialog.locator('table')
    expect(preview_table).to_contain_text('Giá trị mới (A)' if vi else 'New value (A)')
    expect(preview_table).to_contain_text('Thông số 6 (kW)' if vi else 'Parameter 6 (kW)')
    expect(preview_table).not_to_contain_text('constructor')
    expect(preview_table.get_by_role('row').filter(has_text='Trạng thái' if vi else 'State')).to_contain_text('false')
    fields = dialog.locator('details').filter(has_text='Tên trường đối chiếu' if vi else 'Readback field names')
    expect(fields.locator('pre')).not_to_be_visible()
    fields.locator('summary').click()
    expect(fields.locator('pre')).to_contain_text('constructor')
    fields.locator('summary').click()
    assert len(plans) == 1
    assert json.dumps(plans[0]["parameters"], separators=(",", ":")) == (
        '{"value":0,"mode":0,"enabled":false,"note":"","rows":[0],"constructor":0}'
    )
    confirm = dialog.get_by_role("button", name="Xác nhận gửi lệnh" if vi else "Confirm and send", exact=True)
    expect(confirm).to_be_disabled()
    acknowledgement = dialog.get_by_role("checkbox")
    acknowledgement.check()
    expect(confirm).to_be_enabled()
    acknowledgement.uncheck()
    expect(confirm).to_be_disabled()
    assert commands == []
    page.keyboard.press("Escape")
    select_control_function(page, "SET_ZERO_EXPORT")
    expect(page.get_by_role("button", name="Xem trước thay đổi" if vi else "Preview change", exact=True)).to_have_count(0)
    assert len(plans) == 1 and commands == []


@pytest.mark.parametrize('schema,options,accepted,rejected', [
    ({'type': 'number', 'minimum': 1, 'maximum': 7, 'multipleOf': 2}, {'blank': True}, [2, 4, 6], [1, 3, 5]),
    ({'type': 'number', 'minimum': -3, 'maximum': 3, 'multipleOf': 2}, {'blank': True}, [-2, 0, 2], [-3, -1, 1]),
    ({'type': 'number', 'minimum': 1, 'maximum': 7, 'multipleOf': 2}, {'blank': True, 'stepBase': 1}, [1, 3, 5, 7], [2, 4, 6]),
    ({'type': 'number', 'minimum': 0.1, 'maximum': 0.5, 'multipleOf': 0.2}, {'blank': True}, [0.2, 0.4], [0.1, 0.3, 0.5]),
    ({'type': 'integer', 'minimum': 0.5, 'maximum': 3.5}, {'blank': True}, [1, 2, 3], [0.5, 1.5, 3.5]),
])
def test_numeric_grid_preserves_json_multiple_and_legacy_relative_minimum(browser_page, schema, options, accepted, rejected):
    page, origin = browser_page
    root, requests = mount_schema(page, origin, schema, options)
    field = root.get_by_role('spinbutton')
    for value in accepted:
        field.fill(str(value))
        assert_value(page, value)
    for value in rejected:
        field.fill(str(value))
        assert not read_schema(page)['ok']
    assert not requests
