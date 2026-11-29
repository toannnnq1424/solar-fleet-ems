import { l, number, date } from "./i18n.js";
import { equipmentCatalog } from './equipment-labels.js';

function calculationError(error) {
  const messages = {
    fresh_verified_battery_soc_required: [
      'Cần SOC đã xác minh trong 5 phút gần nhất từ đúng thiết bị và kết nối đang được phép. Số liệu lưu đệm hoặc giờ nhận không thay thế giờ đo.',
      'A verified SOC measurement within the last 5 minutes is required from this device and its authorized connection. Cached data or receipt time cannot replace measurement time.'],
    site_dispatch_device_required: [
      'Chọn thiết bị làm ranh giới đo trong cấu hình điều độ của nhà máy. Không tự ghép SOC và lịch sử của nhiều biến tần.',
      'Select a measurement-boundary device in plant dispatch settings. SOC and history from different inverters are not combined.'],
    complete_verified_hourly_profile_required: [
      'Chưa đủ 24 giờ có số đo PV và tải đã xác minh từ cùng nguồn trong 7 ngày gần nhất. Giờ thiếu không được tính thành 0.',
      'Verified PV and load observations from the same source must cover all 24 hours within the last 7 days. Missing hours are not treated as zero.'],
    ems_local_history_unavailable: [
      'Chế độ đọc hãng theo nhu cầu không lưu lịch sử để tính lịch EMS. Bạn vẫn có thể xem lịch sử hãng trong màn Dữ liệu nếu kết nối hỗ trợ.',
      'Vendor-on-demand mode does not retain history for EMS scheduling. You can still view supported vendor history in the Data workspace.'],
    site_timezone_required: ['Cần múi giờ nhà máy hợp lệ để nhóm số đo theo giờ.',
      'A valid plant timezone is required for hourly observations.'],
    evn_tariff_selection_invalid: ['Chọn cấp điện áp có trong nhóm biểu giá đã chọn.',
      'Select a voltage level available for the selected tariff category.'],
    fleet_battery_topology_required: [
      'Để tính cho nhiều biến tần, khai báo kết nối DC đến một bộ pin riêng cho mỗi biến tần trong Sơ đồ hệ thống. Pin dùng chung cần cách tính riêng.',
      'For multiple inverters, declare a DC connection to a separate battery bank for each inverter in System topology. Shared banks require a separate calculation.'],
  };
  return Object.hasOwn(messages, error?.code) ? l(...messages[error.code]) : error.message;
}

// Both schedule and EMS views consume the same scoped, storage-backed engine.
export function dispatchPlanCard(ui, {compactHelp = false} = {}) {
  const {state, div, e, p, btn, badge, card, table, select, field, input, notice} = ui;
  const root = div("stack gap-md");
  const help = text => {
    if (!compactHelp) return [p(text)];
    const details = e('details', '', 'workspace-disclosure ems-planning-details');
    details.append(e('summary', l('Cơ sở và giới hạn', 'Basis and limits')),
      div('workspace-disclosure-body', p(text)));
    return [p(l('Chỉ tham khảo · không gửi lệnh · không phải hóa đơn.',
      'Advisory only · no equipment commands · not a bill.'), 'field-help ems-calculation-status'), details];
  };

  // SECTION 1: EVN TOU OPTIMIZATION & ARBITRAGE (VND)
  const evnContainer = div("stack gap-sm");
  const catSelect = select([
    ["MANUFACTURING", l("Sản xuất / Công nghiệp", "Manufacturing")],
    ["COMMERCIAL_BUSINESS", l("Kinh doanh / Thương mại", "Commercial Business")],
    ["ADMINISTRATIVE", l("Hành chính sự nghiệp", "Administrative")],
  ], "MANUFACTURING");
  const commonVoltages = [
    ["LOW_VOLTAGE_UNDER_22KV", l("Hạ thế (< 22 kV)", "Low Voltage (< 22 kV)")],
    ["MEDIUM_VOLTAGE_22_110KV", l("Trung thế (22 - 110 kV)", "Medium Voltage (22 - 110 kV)")],
    ["HIGH_VOLTAGE_110KV", l("Cao thế (≥ 110 kV)", "High Voltage (≥ 110 kV)")],
  ];
  const administrativeVoltages = [
    ["LOW_VOLTAGE", l("Hạ áp", "Low voltage")],
    ["MEDIUM_VOLTAGE", l("Trung áp", "Medium voltage")],
  ];
  const voltSelect = select(commonVoltages, commonVoltages[0][0]);
  catSelect.addEventListener('change', () => {
    evnContainer.replaceChildren();
    const selected = voltSelect.value;
    const choices = catSelect.value === 'ADMINISTRATIVE' ? administrativeVoltages : commonVoltages;
    voltSelect.replaceChildren(...choices.map(([value, label]) => new Option(label, value)));
    voltSelect.value = choices.some(([value]) => value === selected) ? selected : choices[0][0];
  });
  voltSelect.addEventListener('change', () => evnContainer.replaceChildren());

  const runEvnBtn = btn(l("Tính lịch tham khảo 24 giờ", "Estimate a 24-hour schedule"), async () => {
    if (!state.site) {
      evnContainer.replaceChildren(p(l("Vui lòng chọn nhà máy.", "Select a plant first.")));
      return;
    }
    runEvnBtn.disabled = true;
    catSelect.disabled = voltSelect.disabled = true;
    evnContainer.replaceChildren(p(l("Đang tính lịch sạc/xả…", "Estimating the charge and discharge schedule…")));
    try {
      const q = `category=${encodeURIComponent(catSelect.value)}&voltage=${encodeURIComponent(voltSelect.value)}`;
      const res = await ui.api(`/sites/${encodeURIComponent(state.site)}/ems-optimization?${q}`);
      const dispatchTime = new Intl.DateTimeFormat(undefined, {
        dateStyle: 'short', timeStyle: 'short', timeZone: res.timezone,
      });
      const stamp = value => dispatchTime.format(new Date(value));

      const kpis = div("grid grid-4 gap-sm",
        div("card kpi-card",
          div("stack", e("span", l("Chi phí cơ sở (Không pin)", "Baseline Cost (No ESS)"), "kpi-label"),
            e("b", `${number(res.total_baseline_cost_vnd)} đ`, "kpi-value"))),
        div("card kpi-card",
          div("stack", e("span", l("Chi phí điện ước tính", "Estimated electricity cost"), "kpi-label"),
            e("b", `${number(res.total_optimized_cost_vnd)} đ`, "kpi-value green"))),
        div("card kpi-card",
          div("stack", e("span", l("Tiết kiệm ròng trong ngày", "Net Daily Savings"), "kpi-label"),
            e("b", `${number(res.net_savings_vnd)} đ`, "kpi-value orange"))),
        div("card kpi-card",
          div("stack", e("span", l("Thay đổi chi phí (%)", "Estimated cost reduction (%)"), "kpi-label"),
            e("b", `${res.savings_pct}%`, "kpi-value"))),
      );

      const tableSlots = table(
        [
          l("Giờ", "Hour"),
          l("Khung giá EVN", "EVN Tier"),
          l("Đơn giá", "Tariff"),
          "PV (kW)",
          l("Phụ tải (kW)", "Load (kW)"),
          l("Hành động", "Action"),
          l("Sạc/Xả (kW)", "ESS kW"),
          l("Mua lưới (kW)", "Grid (kW)"),
          "SOC %",
          l("Tiền điện", "Cost"),
        ],
        (res.slots_24h || []).map(s => {
          const tierBadge = s.tier === "MIXED" ? badge(l("Chuyển khung giá", "Tariff transition"), "gray") : s.tier === "PEAK"
            ? badge(l("Cao điểm", "Peak"), "red")
            : s.tier === "OFF_PEAK"
              ? badge(l("Thấp điểm", "Off-Peak"), "green")
              : badge(l("Bình thường", "Normal"), "blue");

          const pEss = s.charge_kw > 0
            ? `+${number(s.charge_kw, 3)} kW`
            : s.discharge_kw > 0
              ? `−${number(s.discharge_kw, 3)} kW`
              : "0 kW";

          return [
            s.start_at ? stamp(s.start_at) : `${s.hour}:00`,
            tierBadge,
            `${number(s.rate_vnd)} đ`,
            number(s.solar_kw),
            number(s.load_kw),
            s.action === "GRID_CHARGE"
              ? badge(l("Nạp lưới giờ rẻ", "Grid Charge"), "green")
              : s.action === "PEAK_DISCHARGE"
                ? badge(l("Xả đỉnh giờ đắt", "Peak Shave"), "orange")
                : s.action === "PV_CHARGE" ? badge(l("Sạc từ PV", "Solar charge"), "green")
                  : s.action === "BATTERY_DISCHARGE" ? badge(l("Xả cấp tải", "Discharge to load"), "orange")
                    : badge(l("Tự dùng", "Self-use"), "gray"),
            pEss,
            number(s.grid_import_kw),
            `${number(s.battery_soc_pct, 2)}%`,
            `${number(s.cost_vnd)} đ`,
          ];
        })
      );

      const touProgTable = table(
        [
          l("Bắt đầu", "Start"),
          l("Kết thúc", "End"),
          l("Hoạt động pin", "Battery operation"),
          l("Công suất (W)", "Power (W)"),
          l("SOC cuối khoảng", "End SOC"),
          l("Nạp từ lưới", "Grid Charge"),
        ],
        (res.tou_programme?.slots || []).map(ts => [
          ts.start_at ? stamp(ts.start_at) : ts.time,
          ts.end_at ? stamp(ts.end_at) : '—',
          ts.mode === 'charge' ? l('Sạc', 'Charge') :
            ts.mode === 'discharge' ? l('Xả cấp tải', 'Discharge to load') : l('Không sạc/xả', 'Idle'),
          ts.power_w == null ? '—' : `${number(ts.power_w)} W`,
          `${number(ts.target_soc, 2)}%`,
          ts.grid_charge ? badge(l("Bật", "Enabled"), "green") : badge(l("Tắt", "Disabled"), "gray"),
        ])
      );

      const lowVal = res.scenarios?.low_solar_savings_vnd ?? res.scenarios?.p10_gloomy_savings_vnd;
      const highVal = res.scenarios?.high_solar_savings_vnd ?? res.scenarios?.p90_sunny_savings_vnd;
      const scenarioBar = res.scenarios ? div("row gap-md wrap align-center card",
        e("b", l("Phân tích độ nhạy quang năng (Độ nhạy thời tiết):", "Solar Generation Sensitivity Scenarios:"), "muted"),
        badge(`${l("Kịch bản nắng yếu (-55%):", "Low Solar (-55%):")} ${number(lowVal)} đ`, "warn"),
        badge(`${l("Kịch bản chuẩn:", "Nominal:")} ${number(res.scenarios.nominal_savings_vnd)} đ`, "blue"),
        badge(`${l("Kịch bản nắng mạnh (+35%):", "High Solar (+35%):")} ${number(highVal)} đ`, "good"),
        badge(`${l("Sau hao mòn pin:", "Net after wear:")} ${number(res.net_profit_after_wear_vnd ?? res.net_savings_vnd)} đ`, "blue-soft"),
      ) : div();

      evnContainer.replaceChildren(
        p(l('Giờ đo SOC đầu vào: ', 'Input SOC measurement time: ') + date(res.source_timestamp), 'muted'),
        kpis,
        scenarioBar,
        card(l("Kế hoạch điều độ 24 giờ", "24-Hour Dispatch Plan"),
          res.timezone ? p(l('Múi giờ nhà máy · ', 'Plant time zone · ') + res.timezone, 'muted') : null,
          tableSlots),
        card(l("Các khoảng sạc và xả theo kết quả", "Charge and discharge intervals"),
          p(l('Các khoảng lấy từ tính toán theo quy tắc. Kết quả dùng các giả định về hiệu suất và hao mòn pin, chỉ để tham khảo.',
            'Intervals follow the rule-based estimate. The calculation uses battery efficiency and wear assumptions.')),
          res.battery_assumptions ? p(l('Hiệu suất sạc/xả · ', 'Charge/discharge efficiency · ') +
            number(res.battery_assumptions.charge_efficiency * 100, 2) + '% / ' +
            number(res.battery_assumptions.discharge_efficiency * 100, 2) + '% · ' +
            l('SOC dự phòng · ', 'Reserve SOC · ') +
            number(res.battery_assumptions.reserve_soc_pct, 2) + '%', 'muted') : null,
          touProgTable
        )
      );
    } catch (err) {
      evnContainer.replaceChildren(p(calculationError(err), "bad"));
    } finally {
      runEvnBtn.disabled = false;
      catSelect.disabled = voltSelect.disabled = false;
    }
  }, "primary");

  root.append(
    card(
      l("Ước tính lịch sạc / xả tiết kiệm điện", "Estimate a cost-saving battery schedule"),
      ...help(l(
        "Chọn nhóm giá điện phù hợp để tính lịch tham khảo từ số đo và cấu hình pin. Kết quả chưa áp dụng cho thiết bị và không phải hóa đơn. Nhờ đơn vị lắp đặt xác nhận nhóm giá nếu bạn chưa rõ.",
        "Select a tariff category to estimate a schedule from measurements and battery configuration. Results are not sent to equipment and are not a bill. Ask your installer to confirm the category if unsure."
      )),
      div("row gap-sm align-center wrap",
        field(l("Nhóm khách hàng", "Customer Group"), catSelect),
        field(l("Cấp điện áp", "Voltage Level"), voltSelect),
        runEvnBtn
      ),
      evnContainer
    )
  );

  // SECTION 2: MULTI-INVERTER FLEET BALANCING
  const balanceContainer = div("stack gap-sm");
  const targetPowerInput = input("number", ""); targetPowerInput.min = "1"; targetPowerInput.max = "500"; targetPowerInput.required = true;
  const modeSelect = select([
    ["charge", l("Nạp sạc (Charge)", "Charge")],
    ["discharge", l("Xả tải (Discharge)", "Discharge")],
  ], "charge");
  for (const control of [targetPowerInput, modeSelect]) control.addEventListener('input', () => balanceContainer.replaceChildren());

  const runBalanceBtn = btn(l("Phân bổ công suất cân bằng pin", "Compute Balanced Allocation"), async () => {
    if (!state.site) { balanceContainer.replaceChildren(p(l("Chọn nhà máy trước khi tính toán.", "Select a plant before calculating."))); return; }
    if (!targetPowerInput.reportValidity()) return;
    runBalanceBtn.disabled = true;
    targetPowerInput.disabled = modeSelect.disabled = true;
    balanceContainer.replaceChildren(p(l('Đang tính phân bổ…', 'Calculating allocation…')));
    try {
      const res = await ui.api(`/sites/${encodeURIComponent(state.site)}/fleet-balance`, {
        target_total_kw: Number(targetPowerInput.value),
        mode: modeSelect.value,
      });

      const equipment = equipmentCatalog(state.fleet.devices || [], state.fleet.sites || []);
      const allocated = equipment.filter(entry => Object.hasOwn(res.allocations || {}, entry.device.id));
      const missing = Object.keys(res.allocations || {}).filter(id => !equipment.some(entry => entry.device.id === id));
      const rows = [...allocated, ...missing.map(id => ({device: {id}}))].map(entry => {
        const devId = entry.device.id;
        const kw = res.allocations[devId];
        const devLabel = entry.label ? [entry.label, entry.vendor].filter(Boolean).join(' · ')
          : l('Thiết bị không còn trong danh mục', 'Equipment no longer in inventory');
        return [
          devLabel,
          `${number(kw, 3)} kW`,
          `${number(res.projected_socs?.[devId], 2)}%`,
        ];
      });

      balanceContainer.replaceChildren(
        p(l(`${res.eligible_members ?? rows.length} thiết bị đủ dữ liệu; ${res.excluded_members ?? 0} thiết bị bị loại do thiếu số đo mới, cấu hình hợp lệ hoặc kết nối.`,
          `${res.eligible_members ?? rows.length} eligible devices; ${res.excluded_members ?? 0} excluded for missing fresh readings, valid configuration or connectivity.`)),
        ...(res.battery_topology === 'DECLARED_INDEPENDENT'
          ? [p(l('Các bộ pin riêng được xác định từ sơ đồ đã khai báo.', 'Separate battery banks are based on the declared topology.'), 'muted')]
          : []),
        notice(l(
          `Ước tính phân bổ ${res.target_total_kw} kW. Kết quả chỉ để tham khảo, chưa gửi lệnh tới thiết bị.`,
          `Estimated allocation of ${res.target_total_kw} kW. Advisory only; no equipment command has been sent.`
        )),
        table([l("Biến tần", "Inverter"), l("Công suất phân bổ", "Allocated Power"), l("SOC dự kiến sau 1h", "Projected SOC (1h)")], rows)
      );
    } catch (err) {
      balanceContainer.replaceChildren(p(calculationError(err), "bad"));
    } finally {
      runBalanceBtn.disabled = false;
      targetPowerInput.disabled = modeSelect.disabled = false;
    }
  });

  root.append(
    card(
      l("Chia công suất giữa các biến tần", "Allocate power across inverters"),
      ...help(l(
        "Nhập công suất mong muốn để tính phân bổ tham khảo trong 1 giờ. Cần SOC mới đã xác minh và giới hạn của từng thiết bị; phép tính chưa gồm tổn hao pin. Không tự điều khiển thiết bị.",
        "Enter the requested power for a 1-hour advisory allocation. Fresh verified SOC and each device's limits are required; battery losses are not modeled. Calculations do not control equipment."
      )),
      div("row gap-sm align-center wrap",
        field(l("Tổng công suất mục tiêu (kW)", "Target Total Power (kW)"), targetPowerInput),
        field(l("Chế độ", "Mode"), modeSelect),
        runBalanceBtn
      ),
      balanceContainer
    )
  );

  return root;
}
