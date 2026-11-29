"""Native task selection contracts. Isolated simulator only; no vendor or hardware."""

import pytest
from conftest import login
from playwright.sync_api import expect


def capability(intent="SET_WORK_MODE", **changes):
    return {
        "intent": intent,
        "state": "VERIFIED",
        "hardware_verified": True,
        "semantic_match": "exact",
        "required_role": "Installer",
        "required_permission": None,
        "reason": "PRIVATE_CAPABILITY_REASON_DO_NOT_DISPLAY",
        "constraints": {},
        **changes,
    }


def native_info():
    return {
        "device": {"id": "SIM-NATIVE-DEVICE"},
        "adapter": {
            "id": "SIMULATOR_INTERNAL_ADAPTER_IDENTIFIER_" + "X" * 100,
            "groups": [
                {"id": "basic", "label": {"vi": "Cơ bản", "en": "Basic"},
                 "intents": ["SET_WORK_MODE"]},
                {"id": "battery", "label": {"vi": "Pin / BMS", "en": "Battery / BMS"},
                 "intents": ["SET_RESERVE_SOC", "SET_MAX_CHARGE_CURRENT", "SET_MAX_DISCHARGE_CURRENT"]},
                {"id": "export", "label": {"vi": "Phát lưới", "en": "Export"},
                 "intents": ["SET_EXPORT_LIMIT"]},
                {"id": "advanced", "label": {"vi": "Nâng cao", "en": "Advanced"}, "intents": []},
                {"id": "meter", "label": {"vi": "Công tơ", "en": "Meter"}, "intents": []},
            ],
        },
        "capabilities": [
            capability(state="UNKNOWN", hardware_verified=False),
            capability("SET_RESERVE_SOC", required_permission="battery.configure"),
            capability("SET_MAX_CHARGE_CURRENT", semantic_match="approximate"),
            capability("SET_MAX_DISCHARGE_CURRENT", state="UNSUPPORTED", hardware_verified=False,
                       semantic_match="unsupported"),
            capability("SET_EXPORT_LIMIT", required_role="Senior Engineer"),
            capability("SET_TOU", state="UNKNOWN", hardware_verified=False),
            capability("SET_POWER_FACTOR", semantic_match="requires_manual_configuration"),
        ],
        "control_profiles": [{
            "group": "battery", "intent": "SET_TOU", "semantics": "exact",
            "explanation": {"vi": "PROFILE_ENGINEERING_EXPLANATION_VI", "en": "PROFILE_ENGINEERING_EXPLANATION_EN"},
            "expires_at": "2026-10-01T00:00:00Z",
        }],
    }


def mount_native(page, origin, info=None, principal=None, language="en", theme="light"):
    """Minimal DOM helpers; real module/CSS, no login or application API access."""
    requests = []

    def deny_api(route):
        requests.append((route.request.method, route.request.url))
        route.abort()

    page.route("**/api/**", deny_api)
    page.route("**/native-task-fixture", lambda route: route.fulfill(
        content_type="text/html", body="""<!doctype html><html><head>
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <link rel="stylesheet" href="/static/app.css"></head><body><main class="card"></main></body></html>"""))
    page.goto(origin + "/native-task-fixture")
    page.evaluate("""async ({info,principal,language,theme}) => {
      const {nativeDevice}=await import('/static/native-device.js');
      const {setLanguage,l}=await import('/static/i18n.js');
      setLanguage(language);document.documentElement.dataset.theme=theme;
      const e=(tag,text='',cls='')=>{
        const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;
      };
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children);return n;};
      const btn=(text,action,cls='')=>{
        const n=e('button',text,cls);n.type='button';n.onclick=action;return n;
      };
      const tabs=(options,current,change)=>{
        const n=div('tabs');n.setAttribute('role','tablist');
        for(const [id,label] of options){
          const b=btn(label,()=>change(id),id===current?'active':'');
          b.setAttribute('role','tab');b.setAttribute('aria-selected',String(id===current));n.append(b);
        }
        return n;
      };
      window.mountNative=(data,user)=>{
        window.nativeInfo=data;window.nativePrincipal=user;
        window.nativeBefore=JSON.stringify(data);window.nativeForms=[];
        const ui={div,tabs,btn,principal:user,
          p:(text,cls='muted')=>e('p',text,cls),
          card:(title,...children)=>div('card',e('h2',title),...children),
          notice:(vi,en)=>e('div',l(vi,en),'notice'),
          controlForm:(device,cap)=>window.nativeForms.push({
            device:device.id,intent:cap.intent,sameDevice:device===data.device,
            sameCapability:data.capabilities.includes(cap)}),
          api:()=>{throw new Error('Native task selection must not call an API');}};
        document.querySelector('main').replaceChildren(nativeDevice(ui,data));
      };
      window.mountNative(info,principal);
    }""", {"info": native_info() if info is None else info, "principal": principal,
            "language": language, "theme": theme})
    return page.locator("main"), requests


@pytest.mark.parametrize("language,theme,width", [
    ("en", "light", 1440), ("vi", "dark", 1440),
    ("vi", "light", 390), ("en", "dark", 390),
])
def test_grouped_tasks_keyboard_localization_and_closed_details(browser_page, language, theme, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    root, requests = mount_native(page, origin, principal={"role": "Installer", "permissions": []},
                                  language=language, theme=theme)
    vi = language == "vi"
    expect(root.locator("table,.badge")).to_have_count(0)
    expect(root.locator(".native-device-choices button")).to_have_count(1)
    expect(root.locator(".native-device-action")).to_contain_text(
        "Chưa nghiệm thu" if vi else "has not been commissioned")
    assert "SIMULATOR_INTERNAL_ADAPTER" not in root.inner_text()
    assert "PRIVATE_CAPABILITY_REASON" not in root.text_content()
    assert "PROFILE_ENGINEERING_EXPLANATION" not in root.inner_text()
    assert "VERIFIED" not in root.inner_text() and "exact" not in root.inner_text()

    battery = root.get_by_role("tab", name="Pin / BMS" if vi else "Battery / BMS", exact=True)
    battery.press("Enter")
    expect(battery).to_be_focused()
    expect(battery).to_have_attribute("aria-selected", "true")
    choices = root.locator(".native-device-choices button")
    expect(choices).to_have_count(4)  # Includes the profile's extra intent, once.
    expect(choices.locator("strong")).to_have_text([
        "Pin dự phòng (SOC)" if vi else "Reserve SOC",
        "Dòng sạc tối đa" if vi else "Maximum charge current",
        "Dòng xả tối đa" if vi else "Maximum discharge current",
        "Lịch sạc / xả" if vi else "Charge / discharge schedule",
    ])
    action = root.locator(".native-device-action")
    expect(action).to_have_attribute("aria-live", "polite")
    expect(action).to_contain_text("thiếu quyền" if vi else "lacks permission")
    expect(action.locator("button")).to_have_count(0)
    requirements = root.locator(".native-device-requirements")
    expect(requirements).not_to_have_attribute("open", "")
    requirements.locator("summary").press("Enter")
    expect(requirements.locator(".reading-meta-grid")).to_be_visible()
    expect(requirements).to_contain_text("battery.configure")
    requirements.locator("summary").press("Space")
    expect(requirements.locator(".reading-meta-grid")).not_to_be_visible()

    choices.first.focus()
    choices.first.press("Tab")
    expect(choices.nth(1)).to_be_focused()
    choices.nth(1).press("Space")
    expect(choices.nth(1)).to_be_focused()
    expect(choices.nth(1)).to_have_attribute("aria-pressed", "true")
    expect(root.locator('.control-task-card[aria-pressed="true"]')).to_have_count(1)
    expect(action).to_contain_text("ánh xạ chức năng chính xác" if vi else "exact function mapping")
    expect(requirements).not_to_have_attribute("open", "")
    choices.nth(2).press("Enter")
    expect(action).to_contain_text("chưa hỗ trợ" if vi else "unsupported")
    choices.nth(3).press("Enter")
    expect(action).to_contain_text("Chưa nghiệm thu" if vi else "has not been commissioned")

    root.get_by_role("tab", name="Phát lưới" if vi else "Export", exact=True).press("Enter")
    expect(action).to_contain_text("Vai trò tài khoản" if vi else "account role")
    battery.press("Enter")
    expect(root.locator('.control-task-card[aria-pressed="true"] strong')).to_have_text(
        "Lịch sạc / xả" if vi else "Charge / discharge schedule")
    root.get_by_role("tab", name="Nâng cao" if vi else "Advanced", exact=True).press("Enter")
    expect(root.locator(".native-device-choices button strong")).to_have_text(
        "Hệ số công suất" if vi else "Power factor")
    expect(action).to_contain_text("ánh xạ chức năng chính xác" if vi else "exact function mapping")
    root.get_by_role("tab", name="Công tơ" if vi else "Meter", exact=True).press("Enter")
    expect(root).to_contain_text("Chưa có chức năng trong nhóm này." if vi else "No functions are available in this group.")
    expect(action).to_have_count(0)

    technical = root.locator(".native-device-details")
    expect(technical).not_to_have_attribute("open", "")
    technical.locator("summary").press("Enter")
    expect(technical).to_contain_text("SIMULATOR_INTERNAL_ADAPTER_IDENTIFIER_")
    expect(technical).to_contain_text("PROFILE_ENGINEERING_EXPLANATION_VI" if vi else "PROFILE_ENGINEERING_EXPLANATION_EN")
    expect(technical).to_contain_text("2026-10-01T00:00:00Z")
    expect(technical).to_contain_text("Khớp chính xác" if vi else "Exact match")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    technical.locator("summary").press("Space")
    assert "SIMULATOR_INTERNAL_ADAPTER" not in root.inner_text()
    expect(root.locator("[style],style,link[rel=stylesheet]")).to_have_count(0)
    assert page.evaluate("JSON.stringify(window.nativeInfo) === window.nativeBefore")
    assert page.evaluate("window.nativeForms") == []
    assert requests == []


# Explicit outcomes preserve this view's existing role ordering, including its
# lack of an Administrator bypass. Profile descriptors never grant execution.
GATE_CASES = [
    ("operator", {"required_role": "Operator"}, {"role": "Operator"}, True, ""),
    ("installer-over-operator", {"required_role": "Operator"}, {"role": "Installer"}, True, ""),
    ("engineer-over-operator", {"required_role": "Operator"}, {"role": "Senior Engineer"}, True, ""),
    ("installer", {}, {"role": "Installer"}, True, ""),
    ("engineer-over-installer", {}, {"role": "Senior Engineer"}, True, ""),
    ("engineer", {"required_role": "Senior Engineer"}, {"role": "Senior Engineer"}, True, ""),
    ("operator-under-installer", {}, {"role": "Operator"}, False, "role"),
    ("installer-under-engineer", {"required_role": "Senior Engineer"}, {"role": "Installer"}, False, "role"),
    ("viewer", {"required_role": "Operator"}, {"role": "Viewer"}, False, "role"),
    ("administrator", {"required_role": "Operator"}, {"role": "Administrator"}, False, "role"),
    ("no-principal", {}, None, False, "role"),
    ("unknown-role", {}, {"role": "Unrecognized"}, False, "role"),
    ("unknown-required-role", {"required_role": "Unrecognized"}, {"role": "Senior Engineer"}, False, "role"),
    ("missing-required-role", {"required_role": None}, {"role": "Senior Engineer"}, False, "role"),
    ("unknown-capability", {"state": "UNKNOWN"}, {"role": "Installer"}, False, "commissioning"),
    ("unsupported-capability", {"state": "UNSUPPORTED"}, {"role": "Installer"}, False, "unsupported"),
    ("uncommissioned", {"hardware_verified": False}, {"role": "Installer"}, False, "commissioning"),
    ("missing-hardware-proof", {"hardware_verified": None}, {"role": "Installer"}, False, "commissioning"),
    ("approximate", {"semantic_match": "approximate"}, {"role": "Installer"}, False, "mapping"),
    ("unsupported-mapping", {"semantic_match": "unsupported"}, {"role": "Installer"}, False, "mapping"),
    ("manual-mapping", {"semantic_match": "requires_manual_configuration"}, {"role": "Installer"}, False, "mapping"),
    ("missing-permissions", {"required_permission": "battery.configure"}, {"role": "Installer"}, False, "permission"),
    ("empty-permissions", {"required_permission": "battery.configure"},
     {"role": "Installer", "permissions": []}, False, "permission"),
    ("different-permission", {"required_permission": "battery.configure"},
     {"role": "Installer", "permissions": ["grid.configure"]}, False, "permission"),
    ("exact-permission", {"required_permission": "battery.configure"},
     {"role": "Installer", "permissions": ["battery.configure"]}, True, ""),
    ("engineer-without-permission", {"required_permission": "battery.configure"},
     {"role": "Senior Engineer", "permissions": []}, False, "permission"),
    ("permission-does-not-override-role", {"required_permission": "battery.configure"},
     {"role": "Viewer", "permissions": ["battery.configure"]}, False, "role"),
    ("empty-required-permission", {"required_permission": ""}, {"role": "Installer"}, True, ""),
]


@pytest.mark.parametrize("language", ["en", "vi"])
def test_exact_eligibility_matrix_and_form_arguments_without_writes(browser_page, language):
    page, origin = browser_page
    root, requests = mount_native(page, origin, language=language)
    reasons = {
        "role": "Vai trò tài khoản" if language == "vi" else "account role",
        "permission": "thiếu quyền" if language == "vi" else "lacks permission",
        "commissioning": "Chưa nghiệm thu" if language == "vi" else "has not been commissioned",
        "unsupported": "chưa hỗ trợ" if language == "vi" else "unsupported",
        "mapping": "ánh xạ chức năng chính xác" if language == "vi" else "exact function mapping",
    }
    for name, changes, principal, allowed, reason in GATE_CASES:
        info = native_info()
        info["adapter"]["groups"] = info["adapter"]["groups"][:1]
        info["capabilities"] = [capability(**changes)]
        info["control_profiles"] = []
        page.evaluate("({info,principal})=>window.mountNative(info,principal)",
                      {"info": info, "principal": principal})
        task = root.locator(".control-task-card")
        task.press("Enter")
        expect(task).to_be_focused()
        expect(task).to_have_attribute("aria-pressed", "true")
        assert page.evaluate("window.nativeForms") == [], name
        configure = root.locator(".native-device-action").get_by_role(
            "button", name="Thiết lập" if language == "vi" else "Configure", exact=True)
        expect(configure).to_have_count(int(allowed))
        if allowed:
            expect(configure).to_be_enabled()
            configure.press("Enter")
            assert page.evaluate("window.nativeForms") == [{
                "device": "SIM-NATIVE-DEVICE", "intent": "SET_WORK_MODE",
                "sameDevice": True, "sameCapability": True,
            }], name
        else:
            expect(root.locator(".native-device-action")).to_contain_text(reasons[reason])
        assert "PRIVATE_CAPABILITY_REASON" not in root.text_content(), name
        assert page.evaluate("JSON.stringify(window.nativeInfo) === window.nativeBefore"), name
    assert requests == []


@pytest.mark.parametrize("account,allowed", [("ui-review", True), ("ui-viewer", False), ("ui-admin", False)])
def test_device_dialog_uses_real_shared_tabs_and_existing_form_without_sending(browser_page, account, allowed):
    page, origin = browser_page
    login(page, origin, account)

    def detail(route):
        response = route.fetch()
        body = response.json()
        body["adapter"]["id"] = "SIMULATOR_PRIVATE_ADAPTER_ID"
        route.fulfill(response=response, json=body)

    page.route("**/api/devices/*", detail)
    writes = []
    page.on("request", lambda request: writes.append(request.url)
            if request.method in {"POST", "PUT", "PATCH", "DELETE"} else None)
    page.goto(origin + "/#devices/main")
    page.get_by_role("button", name="Detail & native readings", exact=True).first.click()
    page.locator("#dialog").get_by_role("tab", name="Advanced Config", exact=True).click()
    root = page.locator("#dialog .native-device-tasks")
    expect(root).to_be_visible()
    basic = root.get_by_role("tab", name="Basic", exact=True)
    basic.focus()
    basic.press("ArrowRight")
    battery = root.get_by_role("tab", name="Battery / BMS", exact=True)
    expect(battery).to_be_focused()
    battery.press("Enter")
    expect(battery).to_be_focused()
    expect(battery).to_have_attribute("aria-selected", "true")
    battery.press("End")
    expect(root.get_by_role("tab").last).to_be_focused()
    root.get_by_role("tab").last.press("Home")
    expect(basic).to_be_focused()
    basic.press("ArrowRight")
    battery.press("Enter")
    task = root.get_by_role("button", name="Choose function: Maximum charge current", exact=True)
    task.press("Space")
    expect(task).to_be_focused()
    expect(task).to_have_attribute("aria-pressed", "true")
    assert "SIMULATOR_PRIVATE_ADAPTER_ID" not in root.inner_text()
    configure = root.get_by_role("button", name="Configure", exact=True)
    expect(configure).to_have_count(int(allowed))
    if allowed:
        configure.press("Enter")
        expect(page.locator("#dialog form")).to_be_visible()
        expect(page.locator("#dialog input[type=number]")).to_have_count(1)
        expect(page.locator("#dialog-title")).to_have_text("Maximum charge current")
    else:
        expect(root.locator(".native-device-action")).to_contain_text("account role")
        expect(page.locator("#dialog form")).to_have_count(0)
    assert writes == []
    assert page.request.get(origin + "/api/commands").json() == []


def test_empty_descriptor_does_not_invent_settings_or_actions(browser_page):
    page, origin = browser_page
    info = native_info()
    info["adapter"]["groups"] = []
    root, requests = mount_native(page, origin, info=info)
    expect(root).to_contain_text("No settings groups are available for this connection.")
    expect(root.get_by_role("button")).to_have_count(0)
    expect(root.locator("table,.control-task-cards")).to_have_count(0)
    assert "SIMULATOR_INTERNAL_ADAPTER" not in root.inner_text()
    assert page.evaluate("window.nativeForms") == []
    assert requests == []
