"""Nested schema captions on isolated fixture DOMs; no vendor or command I/O."""

import json

import pytest
from playwright.sync_api import expect
from test_control_schema_editor import assert_value, read_schema
from test_control_schema_editor import mount_schema as mount_editor_fixture

NUMBER = {"type": "number", "minimum": 0, "maximum": 10}


def mount_schema(page, origin, schema, options, language, theme="light"):
    root, requests = mount_editor_fixture(page, origin, {"type": "object"}, {}, language, theme)
    # Match response.json(): JSON.parse preserves own __proto__ properties,
    # unlike Playwright's object-argument deserializer.
    page.evaluate("""serialized=>{
      const {schema,options}=JSON.parse(serialized);
      window.mountSchema(schema,options);
    }""", json.dumps({"schema": schema, "options": options}))
    assert page.evaluate("window.schemaMounted"), page.locator("#error").text_content()
    return root, requests


def assert_clean_captions(root, native_keys):
    text = root.inner_text()
    attributes = root.locator("[aria-label], [title]").evaluate_all(
        "nodes=>nodes.flatMap(n=>[n.getAttribute('aria-label'),n.getAttribute('title')]).join(' ')"
    )
    for key in native_keys:
        assert key not in text
        assert key not in attributes
    assert root.locator("label.field > span").evaluate_all(
        "nodes=>nodes.every(n=>n.textContent.trim().length>0)"
    )


@pytest.mark.parametrize("language", ["vi", "en"])
def test_nested_titles_shared_labels_and_numbered_fallbacks_keep_exact_draft(browser_page, language):
    page, origin = browser_page
    vi = language == "vi"
    schema = {
        "type": "object", "required": ["native_group_0xA1", "mode"],
        "properties": {
            "native_group_0xA1": {
                "type": "object", "required": ["start_t", "value", "enabled", "rows"],
                "properties": {
                    "start_t": {"type": "string", "maxLength": 5},
                    "value": {**NUMBER, "title": "Reviewed power limit"},
                    "enabled": {"type": "boolean"},
                    "rows": {
                        "type": "array", "minItems": 1, "maxItems": 2,
                        "items": {
                            "type": "object",
                            "required": ["native_count_0xF", "native_state_0xB", "constructor", "__proto__"],
                            "properties": {
                                "native_count_0xF": {**NUMBER, "type": "integer"},
                                "native_state_0xB": {"type": "boolean"},
                                "constructor": {
                                    "type": "object", "required": ["native_leaf_0xC"],
                                    "properties": {"native_leaf_0xC": {"type": "string"}},
                                },
                                "__proto__": {
                                    "type": "array", "maxItems": 4,
                                    "items": {"enum": [0, False, "0", ""]},
                                },
                            },
                        },
                    },
                    "native_note_0xE": {"type": "string", "title": "   "},
                    "constructor": NUMBER,
                    "__proto__": {"type": "string"},
                },
            },
            "mode": {"enum": [0, False, "manual"]},
        },
    }
    initial = {
        "native_group_0xA1": {
            "start_t": "00:00", "value": 0, "enabled": False,
            "rows": [{
                "native_count_0xF": 0, "native_state_0xB": False,
                "constructor": {"native_leaf_0xC": "explicit"},
                "__proto__": [0, False, "0", ""],
            }],
            "native_note_0xE": "", "constructor": 0, "__proto__": "",
        },
        "mode": 0,
    }
    root, requests = mount_schema(page, origin, schema, {"blank": True, "initial": initial}, language)
    captions = root.locator("label.field > span").all_text_contents()
    assert ("Thông số 1" if vi else "Parameter 1") in captions
    assert ("Giờ bắt đầu" if vi else "Start time") in captions
    assert "Reviewed power limit" in captions  # A reviewed title wins over the shared value label.
    assert ("Trạng thái" if vi else "State") in captions
    assert ("Các khung giờ" if vi else "Time slots") in captions
    assert ("Chế độ" if vi else "Mode") in captions
    assert ("Có dùng Thông số 5" if vi else "Include Parameter 5") in captions
    expect(root.get_by_role("spinbutton", name="Reviewed power limit", exact=True)).to_have_value("0")
    expect(root.get_by_role("textbox", name="Giờ bắt đầu" if vi else "Start time", exact=True)).to_have_value("00:00")
    assert_clean_captions(root, [
        "native_group_0xA1", "start_t", "native_count_0xF", "native_state_0xB",
        "native_leaf_0xC", "native_note_0xE", "constructor", "__proto__",
    ])
    assert_value(page, initial)  # The receipt compares serialized JSON, including zero versus false.
    assert page.evaluate("JSON.stringify(window.schemaInput)===window.schemaBefore")
    assert page.evaluate("!Object.hasOwn(Object.prototype,'native_leaf_0xC')")
    assert not requests


@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("native_key", ["constructor", "__proto__"])
def test_absent_prototype_named_optional_arrays_need_explicit_inclusion(browser_page, language, native_key):
    page, origin = browser_page
    vi = language == "vi"
    schema = {
        "type": "object", "required": ["native_parent_0xC"],
        "properties": {"native_parent_0xC": {
            "type": "object", "properties": {
                native_key: {"type": "array", "maxItems": 1, "items": NUMBER},
            },
        }},
    }
    root, requests = mount_schema(page, origin, schema,
                                  {"blank": True, "initial": {"native_parent_0xC": {}}}, language)
    expect(page.locator("#error")).to_be_empty()
    assert_value(page, {"native_parent_0xC": {}})
    include = root.get_by_role("checkbox", name="Có dùng Thông số 1" if vi else "Include Parameter 1", exact=True)
    expect(include).not_to_be_checked()
    include.focus()
    include.press("Space")
    expect(include).to_be_checked()
    assert not read_schema(page)["ok"]  # Inclusion alone does not select an empty list.
    root.get_by_role("button", name="Dùng danh sách rỗng" if vi else "Use empty list", exact=True).click()
    assert_value(page, {"native_parent_0xC": {native_key: []}})
    add = root.get_by_role("button", name="+ Thêm dòng" if vi else "+ Add row", exact=True)
    add.focus()
    add.press("Enter")
    expect(root.get_by_role("spinbutton")).to_be_focused()
    expect(root.get_by_role("spinbutton")).to_have_value("")
    assert not read_schema(page)["ok"]
    root.get_by_role("spinbutton").fill("0")
    assert_value(page, {"native_parent_0xC": {native_key: [0]}})
    expect(add).to_be_disabled()
    include.uncheck()
    assert_value(page, {"native_parent_0xC": {}})
    include.check()
    assert_value(page, {"native_parent_0xC": {native_key: [0]}})
    assert_clean_captions(root, [native_key, "native_parent_0xC"])
    assert page.evaluate("JSON.stringify(window.schemaInput)===window.schemaBefore")
    assert not requests


@pytest.mark.parametrize("language", ["vi", "en"])
def test_numbered_fields_preserve_blank_defaults_steps_and_explicit_empty_choices(browser_page, language):
    page, origin = browser_page
    vi = language == "vi"
    properties = {
        "native_number_0xA": {"type": "integer", "minimum": 1, "maximum": 9, "multipleOf": 2, "default": 6},
        "native_bool_0xB": {"type": "boolean", "default": True},
        "native_text_0xC": {"type": "string", "default": "UNTOUCHED_DEFAULT"},
        "native_choice_0xD": {"enum": [False, 0, "0"]},
        "native_list_0xE": {"type": "array", "maxItems": 0, "items": NUMBER},
        "value": {**NUMBER, "default": 8},
    }
    schema = {"type": "object", "required": list(properties)[:-1], "properties": properties}
    root, requests = mount_schema(page, origin, schema, {"blank": True}, language)
    prefix = "Thông số" if vi else "Parameter"
    number = root.get_by_role("spinbutton", name=f"{prefix} 1", exact=True)
    boolean = root.get_by_role("combobox", name=f"{prefix} 2", exact=True)
    text = root.get_by_role("textbox", name=f"{prefix} 3", exact=True)
    choice = root.get_by_role("combobox", name=f"{prefix} 4", exact=True)
    for control in (number, boolean, text, choice):
        expect(control).to_have_value("")
    expect(number).to_have_attribute("step", "any")  # Schema step remains anchored at zero.
    assert not read_schema(page)["ok"]
    number.fill("4")
    boolean.select_option("false")
    choice.select_option("1")  # Numeric zero keeps its type even beside false and string zero.
    root.get_by_role("button", name="Dùng danh sách rỗng" if vi else "Use empty list", exact=True).click()
    assert not read_schema(page)["ok"]  # Untouched empty text is still not an explicit value.
    root.get_by_role("button", name="Dùng giá trị rỗng" if vi else "Use empty value", exact=True).click()
    number.fill("3")
    assert not read_schema(page)["ok"]
    number.fill("4")
    expected = {"native_number_0xA": 4, "native_bool_0xB": False,
                "native_text_0xC": "", "native_choice_0xD": 0, "native_list_0xE": []}
    assert_value(page, expected)
    include = root.get_by_role("checkbox", name="Có dùng Giá trị mới" if vi else "Include New value", exact=True)
    include.check()
    assert not read_schema(page)["ok"]
    root.get_by_role("spinbutton", name="Giá trị mới" if vi else "New value", exact=True).fill("0")
    assert_value(page, {**expected, "value": 0})
    assert_clean_captions(root, list(properties)[:-1])
    assert page.evaluate("JSON.stringify(window.schemaInput)===window.schemaBefore")
    assert not requests


@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("width", [390, 1440])
def test_nested_captions_name_keyboard_controls_and_wrap_on_mobile(browser_page, language, width):
    page, origin = browser_page
    vi = language == "vi"
    page.set_viewport_size({"width": width, "height": 1000})
    title = ("Khung giờ đã được kiểm tra cho lịch sạc và xả của hệ thống lưu trữ năng lượng" if vi else
             "Reviewed time slots for the charging and discharging schedule of the energy storage system")
    text_title = ("Ghi chú đã được kiểm tra để người vận hành nhận biết mục đích của khung giờ" if vi else
                  "Reviewed operator note describing the intended purpose of this scheduled time slot")
    schema = {
        "type": "object", "required": ["native_schedule_0xA"],
        "properties": {"native_schedule_0xA": {
            "type": "array", "title": title, "minItems": 1, "maxItems": 2,
            "items": {
                "type": "object", "required": ["native_note_0xB", "native_power_0xC"],
                "properties": {
                    "native_note_0xB": {"type": "string", "title": text_title},
                    "native_power_0xC": NUMBER,
                },
            },
        }},
    }
    root, requests = mount_schema(page, origin, schema, {"blank": True}, language,
                                  "dark" if vi else "light")
    row = root.get_by_role("group", name="Dòng 1" if vi else "Row 1", exact=True)
    text = row.get_by_role("textbox", name=text_title, exact=True)
    assert text.evaluate("n=>document.getElementById(n.getAttribute('aria-labelledby')).textContent") == text_title
    text.evaluate("n=>document.getElementById(n.getAttribute('aria-labelledby')).click()")
    expect(text).to_be_focused()
    text.fill("explicit operator note")
    text.press("Tab")
    empty = row.get_by_role("button", name="Dùng giá trị rỗng" if vi else "Use empty value", exact=True)
    expect(empty).to_be_focused()
    empty.press("Tab")
    expect(row.get_by_role("spinbutton", name="Thông số 2" if vi else "Parameter 2", exact=True)).to_be_focused()
    row.get_by_role("spinbutton").fill("0")
    add = root.get_by_role("button", name="+ Thêm dòng" if vi else "+ Add row", exact=True)
    add.focus()
    add.press("Enter")
    second = root.get_by_role("group", name="Dòng 2" if vi else "Row 2", exact=True)
    expect(second.get_by_role("textbox", name=text_title, exact=True)).to_be_focused()
    expect(add).to_be_disabled()
    second.get_by_role("button", name="Xóa dòng 2" if vi else "Remove row 2", exact=True).click()
    expect(text).to_be_focused()
    expect(add).to_be_enabled()
    assert_value(page, {"native_schedule_0xA": [{"native_note_0xB": "explicit operator note", "native_power_0xC": 0}]})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert root.locator("label.field > span").evaluate_all("""nodes=>nodes.every(n=>{
      const box=n.getBoundingClientRect();
      return box.left>=-1 && box.right<=innerWidth+1 && n.scrollWidth<=n.clientWidth+1;
    })""")
    if width == 390:
        assert text.evaluate("""n=>{
          const caption=document.getElementById(n.getAttribute('aria-labelledby'));
          return caption.getBoundingClientRect().height>parseFloat(getComputedStyle(caption).lineHeight)*1.5;
        }""")
    assert_clean_captions(root, ["native_schedule_0xA", "native_note_0xB", "native_power_0xC"])
    assert page.evaluate("JSON.stringify(window.schemaInput)===window.schemaBefore")
    assert not requests
