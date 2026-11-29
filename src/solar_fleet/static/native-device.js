import { l, t, language } from "./i18n.js";

export function nativeDevice(ui, info) {
  const { div, p, card, tabs, btn, notice, controlForm, principal } = ui;
  const root = div("stack native-device-tasks"),
    content = div("stack"),
    adapter = info.adapter;
  if (!adapter.groups.length)
    return card(
      l("Theo hãng / OEM", "Vendor / OEM native"),
      p(
        l(
          "Chưa có nhóm cấu hình cho kết nối này.",
          "No settings groups are available for this connection.",
        ),
      ),
    );
  const groups = adapter.groups.map((g) => ({ ...g, intents: [...g.intents] }));
  for (const profile of info.control_profiles || []) {
    const group = groups.find((g) => g.id === profile.group);
    if (group && !group.intents.includes(profile.intent)) group.intents.push(profile.intent);
  }
  const remaining = info.capabilities.filter((c) => !groups.some((g) => g.intents.includes(c.intent)));
  const advanced = groups.find((g) => g.id === "advanced");
  if (advanced) advanced.intents.push(...remaining.map((c) => c.intent));

  const element = (tag, text = "", cls = "") => {
    const node = document.createElement(tag);
    node.textContent = text;
    node.className = cls;
    return node;
  };
  const fact = (label, value) => div("reading-meta-item",
    element("span", label), element("strong", value || "—"));
  const roleRank = (role) => ({Operator: 1, Installer: 2, "Senior Engineer": 3}[role] || 0);
  const requiredRank = (c) => ({Operator: 1, Installer: 2, "Senior Engineer": 3}[c.required_role] || 99);
  // Keep the original per-capability gate; only the existing form can proceed.
  const canConfigure = (c) => c.state === "VERIFIED" && c.hardware_verified &&
    c.semantic_match === "exact" && roleRank(principal?.role) >= requiredRank(c) &&
    (!c.required_permission || principal?.permissions?.includes(c.required_permission));
  const roleLabel = (role) => ({
    Operator: l("Vận hành", "Operator"),
    Installer: l("Lắp đặt", "Installer"),
    "Senior Engineer": l("Kỹ sư cao cấp", "Senior Engineer"),
  }[role] || l("Chưa xác định", "Unspecified"));
  const compatibility = (value) => ({
    exact: l("Khớp chính xác", "Exact match"),
    approximate: l("Khớp một phần", "Partial match"),
    unsupported: l("Không hỗ trợ", "Unsupported"),
    requires_manual_configuration: l("Cần cấu hình thủ công", "Manual configuration required"),
  }[value] || l("Chưa xác minh", "Unverified"));
  function lockReason(c) {
    if (c.state === "UNSUPPORTED")
      return l("Thiết bị này chưa hỗ trợ chức năng.", "This function is unsupported on this equipment.");
    if (c.state !== "VERIFIED" || !c.hardware_verified)
      return l("Chưa nghiệm thu chức năng trên thiết bị này.", "This function has not been commissioned on this equipment.");
    if (c.semantic_match !== "exact")
      return l("Chưa có ánh xạ chức năng chính xác.", "An exact function mapping is not verified.");
    if (roleRank(principal?.role) < requiredRank(c))
      return l("Vai trò tài khoản chưa đủ để thiết lập.", "Your account role cannot configure this function.");
    return l("Tài khoản thiếu quyền cho chức năng này.", "Your account lacks permission for this function.");
  }
  function requirements(c) {
    const details = element("details", "", "reading-details native-device-requirements");
    details.append(element("summary", l("Điều kiện thiết lập", "Setup requirements")),
      div("reading-meta-grid",
        fact(l("Xác minh chức năng", "Function verification"),
          ["VERIFIED", "UNSUPPORTED", "UNKNOWN"].includes(c.state) ? t(c.state) : t("UNKNOWN")),
        fact(l("Nghiệm thu thiết bị", "Device commissioning"),
          c.hardware_verified ? l("Đã nghiệm thu", "Commissioned") : l("Chưa nghiệm thu", "Not commissioned")),
        fact(l("Mức tương thích", "Compatibility"), compatibility(c.semantic_match)),
        fact(l("Vai trò yêu cầu", "Required role"), roleLabel(c.required_role)),
        fact(l("Quyền yêu cầu", "Required permission"),
          c.required_permission || l("Không yêu cầu thêm", "No additional permission"))));
    return details;
  }

  const selected = new Map();
  const groupTabs = tabs(groups.map((g) => [g.id, g.label[language] || g.label.en]), groups[0].id, draw);
  groupTabs.setAttribute("aria-label", l("Nhóm cấu hình", "Settings groups"));
  const groupButtons = [...groupTabs.querySelectorAll('[role="tab"]')];
  // Selection is synchronous. Avoid the shared async action wrapper disabling
  // a focused tab; retain the shared tab styling and arrow-key navigation.
  groupButtons.forEach((button, index) => { button.onclick = () => draw(groups[index].id); });
  function draw(id) {
    const group = groups.find((g) => g.id === id),
      capabilities = info.capabilities.filter((c) =>
        group.intents.includes(c.intent),
      );
    // Keep the shared tab nodes mounted so keyboard activation retains focus.
    groupButtons.forEach((button, index) => {
      const active = groups[index].id === id;
      button.classList.toggle("active", active);
      button.setAttribute("aria-selected", String(active));
    });
    const panel = card(group.label[language] || group.label.en);
    panel.classList.add("stack");
    if (!capabilities.length) {
      panel.append(p(l("Chưa có chức năng trong nhóm này.", "No functions are available in this group.")));
      content.replaceChildren(panel);
      return;
    }
    const choices = div("control-task-cards native-device-choices"),
      action = div("control-action-body native-device-action"),
      buttons = [];
    choices.setAttribute("role", "group");
    choices.setAttribute("aria-label", l("Chọn chức năng", "Choose function"));
    action.setAttribute("aria-live", "polite");
    action.setAttribute("aria-atomic", "true");
    function choose(c) {
      selected.set(id, c.intent);
      for (const [button, intent] of buttons)
        button.setAttribute("aria-pressed", String(intent === c.intent));
      const available = canConfigure(c);
      action.replaceChildren(element("h3", t(c.intent)), p(available
        ? l("Nhập giá trị và xem trước thay đổi trước khi xác nhận.", "Enter values and preview the change before confirming.")
        : lockReason(c)));
      if (available) action.append(btn(l("Thiết lập", "Configure"), () => {
        if (canConfigure(c)) controlForm(info.device, c);
      }, "primary"));
      action.append(requirements(c));
    }
    for (const c of capabilities) {
      const button = element("button", "", "control-task-card");
      button.type = "button";
      button.onclick = () => choose(c);
      button.setAttribute("aria-label", l("Chọn chức năng: ", "Choose function: ") + t(c.intent));
      button.append(element("strong", t(c.intent)), element("small", canConfigure(c)
        ? l("Có thể thiết lập", "Setup available") : l("Đang khóa", "Locked")));
      buttons.push([button, c.intent]);
      choices.append(button);
    }
    choose(capabilities.find((c) => c.intent === selected.get(id)) || capabilities[0]);
    panel.append(choices, action);
    content.replaceChildren(panel);
  }

  const technical = element("details", "", "reading-details native-device-details");
  technical.append(element("summary", l("Thông tin kỹ thuật", "Technical details")),
    div("reading-meta-grid", fact(l("Bộ kết nối", "Adapter"), adapter.id)),
    notice(
      "Thông số hiển thị theo adapter, còn quyền thực thi được kiểm tra theo thiết bị. Dữ liệu gốc của hãng không phải lệnh có thể gửi tự do.",
      "Descriptors come from the adapter; execution is validated per device. Vendor data does not expose arbitrary command submission.",
    ));
  if (info.control_profiles?.length) {
    technical.append(element("h3", l("Hồ sơ áp dụng cho thiết bị", "Device acceptance profiles")));
    for (const profile of info.control_profiles) technical.append(div("stack",
      element("strong", t(profile.intent)),
      div("reading-meta-grid",
        fact(l("Mức tương thích", "Compatibility"), compatibility(profile.semantics)),
        fact(l("Hết hạn nghiệm thu", "Acceptance expires"), profile.expires_at)),
      p(profile.explanation[language] || profile.explanation.en)));
  }
  root.append(groupTabs, content, technical);
  draw(groups[0].id);
  return root;
}
