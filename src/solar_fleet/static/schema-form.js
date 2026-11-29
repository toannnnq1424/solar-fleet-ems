// Forms are generated only from a reviewed, bounded device schema; the server remains authoritative.
import { l, t } from "./i18n.js";

let rowSequence = 0;

const fieldLabels = {
  value: ["Giá trị mới", "New value"],
  enabled: ["Trạng thái", "State"],
  mode: ["Chế độ", "Mode"],
  note: ["Ghi chú", "Note"],
  rows: ["Các khung giờ", "Time slots"],
  slots: ["Các khung giờ", "Time slots"],
  tou_schedule: ["Lịch sạc/xả", "Charge/discharge schedule"],
};

// Captions only: native property names remain untouched in read(). Do not
// humanize unknown codes or treat inherited names as reviewed translations.
export function fieldCaption(key, schema, index) {
  if (typeof schema.title === "string" && schema.title.trim()) return schema.title;
  if (Object.hasOwn(fieldLabels, key)) return l(...fieldLabels[key]);
  const translated = t(key);
  return translated !== key ? translated : l(`Thông số ${index + 1}`, `Parameter ${index + 1}`);
}

export function schemaControl(schema, ui, depth = 0, options = {}) {
  const { e, div, input, select, field, btn } = ui;
  const { blank = false, initial } = options;
  if (
    depth > 5 ||
    !schema ||
    schema.$ref ||
    schema.oneOf ||
    schema.anyOf ||
    schema.allOf ||
    schema.if
  )
    throw new Error(
      l(
        "Profile cần form riêng cho cấu trúc này.",
        "This profile requires a dedicated form for this structure.",
      ),
    );
  if (schema.const !== undefined) {
    if (initial !== undefined && JSON.stringify(initial) !== JSON.stringify(schema.const)) throw new Error(l("Giá trị đã lưu khác hồ sơ hiện tại.", "Saved value differs from the current profile."));
    return {
      node: e("span", JSON.stringify(schema.const)),
      read: () => schema.const,
    };
  }
  if (schema.enum) {
    if (!Array.isArray(schema.enum) || !schema.enum.length)
      throw new Error(l("Danh sách giá trị của hồ sơ không hợp lệ.", "The profile's value list is invalid."));
    if (initial !== undefined && !schema.enum.some(v=>JSON.stringify(v)===JSON.stringify(initial))) throw new Error(l("Giá trị đã lưu không còn trong danh sách của hồ sơ.", "Saved value is no longer listed in the profile."));
    const node = select(
      [...(blank ? [["", l("Chọn giá trị", "Choose a value")]] : []), ...schema.enum.map((v, i) => [
        String(i),
        typeof v === "boolean" ? (v ? l("Bật", "On") : l("Tắt", "Off")) :
          typeof v === "object" ? JSON.stringify(v) : String(v),
      ])],
      initial === undefined ? (blank ? "" : "0") : String(schema.enum.findIndex(v => JSON.stringify(v) === JSON.stringify(initial))),
    );
    return { node, read: () => {
      if (node.value === "" || !Object.hasOwn(schema.enum, node.value)) throw new Error(l("Chọn giá trị trong danh sách.", "Choose a listed value."));
      return schema.enum[Number(node.value)];
    } };
  }
  if (schema.type === "object") {
    if (initial !== undefined && (initial === null || typeof initial !== "object" || Array.isArray(initial)))
      throw new Error(l("Bản nháp cần một nhóm thông số.", "The draft must contain a parameter object."));
    if (initial && Object.keys(initial).some(key => !Object.hasOwn(schema.properties || {}, key))) throw new Error(l("Có trường đã lưu chưa có định nghĩa trong hồ sơ.", "A saved field has no definition in the profile."));
    const node = div("form-grid"),
      controls = [];
    for (const [index, [key, child]] of Object.entries(schema.properties || {}).entries()) {
      const c = schemaControl(child, ui, depth + 1, {
          blank, initial: initial != null && Object.hasOwn(initial, key) ? initial[key] : undefined,
        }),
        caption = fieldCaption(key, child, index),
        required = (schema.required || []).includes(key),
        enabled = input("checkbox");
      enabled.checked = required || (initial != null && Object.hasOwn(initial, key));
      const labelled = field(caption, c.node);
      // Blank text controls include an explicit-empty action in a wrapper.
      // Name the editable input with the same caption as its containing group.
      if (c.labelTarget) c.labelTarget.setAttribute("aria-labelledby", c.node.getAttribute("aria-labelledby"));
      const container = div("stack", labelled);
      if (!required) {
        container.prepend(
          field(l("Có dùng ", "Include ") + caption, enabled),
        );
        c.node.hidden = !enabled.checked;
        enabled.onchange = () => {
          c.node.hidden = !enabled.checked;
        };
      }
      controls.push({ key, c, enabled, required });
      node.append(container);
    }
    if (
      (schema.required || []).some(
        (key) => !controls.some((c) => c.key === key),
      )
    )
      throw new Error(
        l(
          "Thiếu định nghĩa trường bắt buộc.",
          "Required field schema is missing.",
        ),
      );
    return {
      node,
      read: () =>
        Object.fromEntries(
          controls
            .filter((c) => c.required || c.enabled.checked)
            .map((c) => [c.key, c.c.read()]),
        ),
    };
  }
  if (schema.type === "array") {
    const min = schema.minItems === undefined ? 0 : schema.minItems,
      max = schema.maxItems;
    if (
      !Number.isInteger(min) || min < 0 ||
      !Number.isInteger(max) || max < 0 || max > 168 || min > max ||
      !schema.items ||
      Array.isArray(schema.items)
    )
      throw new Error(
        l(
          "Cần giới hạn số dòng đúng model.",
          "A bounded model-specific row count is required.",
        ),
      );
    if (initial !== undefined && (!Array.isArray(initial) || initial.length < min || initial.length > max))
      throw new Error(l("Số dòng bản nháp không nằm trong giới hạn của hồ sơ.", "Draft row count is outside the profile's limits."));
    const node = div("stack schema-array"),
      list = div("stack"),
      summary = e("p", "", "field-help schema-array-summary"),
      entries = [];
    let explicit = !blank || initial !== undefined;
    summary.setAttribute("role", "status");
    // The shared async button restores disabled after its action. Reapply the
    // row bounds afterwards so reaching a limit keeps the button disabled.
    const boundedButton = (label, action) => {
      const button = btn(label, action), click = button.onclick;
      // A containing field label must not become the action's accessible name.
      button.setAttribute("aria-label", label);
      button.onclick = async (event) => {
        try { await click.call(button, event); }
        finally { update(); }
      };
      return button;
    };
    const add = boundedButton(l("+ Thêm dòng", "+ Add row"), () => {
      addRow(undefined, true);
    });
    const empty = min === 0 && blank ? boundedButton(l("Dùng danh sách rỗng", "Use empty list"), () => {
      if (entries.length) return;
      explicit = true;
      update();
    }) : null;
    const update = () => {
      add.disabled = entries.length >= max;
      add.title = add.disabled ? l("Đã đạt số dòng tối đa.", "Maximum rows reached.") : "";
      summary.textContent = l(`${entries.length} / ${max} dòng`, `${entries.length} / ${max} rows`) +
        (!entries.length && explicit ? l(' · Để trống', ' · Empty') : '');
      summary.title = l(`Cho phép ${min}–${max} dòng.`, `Allow ${min}–${max} rows.`);
      summary.setAttribute('aria-label', summary.textContent + '. ' + summary.title);
      if (empty) empty.disabled = entries.length > 0 || explicit;
      entries.forEach((entry, index) => {
        entry.heading.textContent = l(`Dòng ${index + 1}`, `Row ${index + 1}`);
        entry.remove.textContent = l("Xóa dòng", "Remove row");
        entry.remove.setAttribute("aria-label", l(`Xóa dòng ${index + 1}`, `Remove row ${index + 1}`));
        entry.remove.disabled = entries.length <= min;
        entry.remove.title = entry.remove.disabled ? l("Phải giữ số dòng tối thiểu.", "Keep the minimum row count.") : "";
      });
    };
    const focusRow = (entry) => {
      const target = entry?.c.node;
      (target?.matches("input,select,textarea,button") ? target :
        target?.querySelector("input,select,textarea,button"))?.focus();
    };
    const addRow = (value, focus = false) => {
      if (entries.length >= max) return;
      const c = schemaControl(schema.items, ui, depth + 1, {blank, initial: value}),
        heading = e("h3", "", "array-row-heading"),
        row = div("array-row"),
        entry = {c, heading, row};
      heading.id = `schema-row-${++rowSequence}`;
      row.setAttribute("role", "group");
      row.setAttribute("aria-labelledby", heading.id);
      entry.remove = boundedButton("", () => {
          if (entries.length <= min) return;
          const index = entries.indexOf(entry);
          entries.splice(index, 1);
          row.remove();
          explicit = true;
          update();
          if (entries.length) focusRow(entries[Math.min(index, entries.length - 1)]);
          else add.focus();
        });
      row.append(div("stack", div("row array-row-header", heading, entry.remove), c.node));
      entries.push(entry);
      list.append(row);
      if (focus) {
        explicit = true;
        update();
        focusRow(entry);
      }
    };
    if (Array.isArray(initial)) {
      initial.forEach(value => addRow(value));
    } else while (entries.length < min) addRow();
    const actions = div("row", add);
    if (empty) actions.append(empty);
    node.append(summary, list, actions);
    update();
    return { node, read: () => {
      if (!entries.length && !explicit)
        throw new Error(l("Thêm dòng hoặc chọn danh sách rỗng.", "Add a row or choose an empty list."));
      if (entries.length < min || entries.length > max)
        throw new Error(l("Kiểm tra số dòng và giới hạn.", "Check the row count and its limits."));
      return entries.map(({c}) => c.read());
    } };
  }
  if (schema.type === "boolean") {
    if (initial !== undefined && typeof initial !== "boolean")
      throw new Error(l("Trạng thái đã lưu không hợp lệ.", "The saved state is invalid."));
    if (blank) {
      const node = select([["", l("Chọn trạng thái", "Choose a state")], ["true", l("Bật", "On")], ["false", l("Tắt", "Off")]], typeof initial === 'boolean' ? String(initial) : "");
      return {node, read: () => {
        if (!['true', 'false'].includes(node.value)) throw new Error(l("Chọn bật hoặc tắt.", "Choose on or off."));
        return node.value === 'true';
      }};
    }
    const node = input("checkbox");
    node.checked = initial === true;
    return { node, read: () => node.checked };
  }
  if (["integer", "number"].includes(schema.type)) {
    // JSON Schema multipleOf is anchored at zero. Legacy Constraint.step is
    // relative to its minimum; callers explicitly supply that separate base.
    const stepBase = options.stepBase ?? 0;
    if (!Number.isFinite(schema.minimum) || !Number.isFinite(schema.maximum) ||
      schema.minimum > schema.maximum ||
      !Number.isFinite(stepBase) ||
      (schema.multipleOf != null && (!Number.isFinite(schema.multipleOf) || schema.multipleOf <= 0)))
      throw new Error(
        l(
          "Cần giới hạn đã xác minh cho thông số.",
          "Verified parameter bounds are required.",
        ),
      );
    if (initial !== undefined && (typeof initial !== "number" || !Number.isFinite(initial)))
      throw new Error(l("Giá trị số đã lưu không hợp lệ.", "The saved numeric value is invalid."));
    const node = input("number", initial ?? (blank ? "" : schema.default ?? schema.minimum));
    node.min = schema.minimum;
    node.max = schema.maximum;
    const step = schema.multipleOf ?? (schema.type === "integer" ? 1 : null);
    const onStep = value => step == null || Math.abs((value-stepBase)/step-Math.round((value-stepBase)/step)) <= 1e-8;
    // Native HTML anchors step at min. Disable only that conflicting browser
    // grid; bounds stay native and read() enforces the reviewed grid below.
    node.step = step != null && onStep(schema.minimum) ? step : 'any';
    return {
      node,
      read: () => {
        if (node.value === "" || !node.checkValidity() ||
          !Number.isFinite(Number(node.value)) || !onStep(Number(node.value)) ||
          (schema.type === "integer" && !Number.isInteger(Number(node.value))))
          throw new Error(
            l(
              "Kiểm tra giá trị và giới hạn.",
              "Check the value and its limits.",
            ),
          );
        return Number(node.value);
      },
    };
  }
  if (schema.type === "string") {
    if (initial !== undefined && typeof initial !== "string")
      throw new Error(l("Giá trị văn bản đã lưu không hợp lệ.", "The saved text value is invalid."));
    const node = input("text", initial ?? (blank ? "" : schema.default ?? ""));
    node.maxLength = schema.maxLength ?? 256;
    node.minLength = schema.minLength ?? 0;
    if (schema.pattern) node.pattern = schema.pattern;
    let explicit = !blank || initial !== undefined;
    const markExplicit = () => { explicit = true; };
    node.addEventListener("input", markExplicit);
    node.addEventListener("change", markExplicit);
    const wrapper = div("stack", node);
    if (blank) {
      wrapper.setAttribute("role", "group");
      node.setAttribute("aria-label", schema.title || l("Giá trị văn bản", "Text value"));
    }
    if (blank && node.minLength === 0) {
      const hint = e("span", "", "field-help");
      wrapper.append(btn(l("Dùng giá trị rỗng", "Use empty value"), () => {
        node.value = "";
        explicit = true;
        hint.textContent = l("Đã chọn giá trị rỗng.", "Empty value selected.");
        node.focus();
      }), hint);
      node.addEventListener("input", () => { hint.textContent = ""; });
    }
    return {
      node: blank ? wrapper : node,
      labelTarget: blank ? node : undefined,
      read: () => {
        if (!explicit || node.value.length < node.minLength ||
          node.value.length > node.maxLength || !node.checkValidity())
          throw new Error(
            l("Thông số không đúng định dạng.", "Parameter format is invalid."),
          );
        return node.value;
      },
    };
  }
  throw new Error(
    l(
      "Kiểu thông số chưa có form được hỗ trợ.",
      "No supported form for this parameter type.",
    ),
  );
}
