import { advisoryCalculator } from "./advisory-calculator.js";
import { dispatchPlanCard } from "./dispatch-plan.js";
import { l, t, date, number } from "./i18n.js";
import { calculationFields } from "./calculation-fields.js";
import { metricTiles } from './ui-visuals.js';
import { ruleOverview } from './rule-overview.js';
import { equipmentCatalog } from './equipment-labels.js';

export async function renderEmsWorkspace(ui) {
  const {state, div, e, p, btn, badge, card, table, select, field, notice, api, go, operator, ruleForm, showDialog, raw} = ui;
  const root = div("stack ems-workspace-root");
  const equipment = equipmentCatalog(state.fleet.devices || [], state.fleet.sites || []);
  const equipmentById = new Map(equipment.map(entry => [entry.device.id, entry]));
  const disclosure = (title, className, ...content) => {
    const details = e('details', '', `workspace-disclosure ${className}`);
    details.append(e('summary', title), div('workspace-disclosure-body', ...content));
    return details;
  };
  const rules = (state.ops.rule||[]).filter(r=>!state.site||r.site_id===state.site);
  const toolbar = div('form-actions ems-toolbar');
  if(operator()) toolbar.append(btn(l("+ Tạo quy tắc nháp","+ Create draft rule"),ruleForm,"primary"));
  toolbar.append(
    btn(l("Triển khai nhiều thiết bị","Fleet rollout"),()=>go("operations","","rollouts")),
    btn(l("Lịch / TOU","Schedules / TOU"),()=>go("operations","schedules")),
    btn(l("Nhật ký lệnh","Command journal"),()=>go("operations","journal")));
  root.append(div('ems-action-panel', toolbar,
    p(l('Chỉ tham khảo · không tự gửi lệnh thiết bị.', 'Advisory only · no automatic equipment commands.'), 'notice ems-advisory-status'),
    p(rules.length
      ? (operator() ? l('Chọn quy tắc để đánh giá số đo hiện tại.', 'Select a rule to evaluate current readings.')
        : l('Chọn quy tắc để xem điều kiện và đề xuất.', 'Select a rule to inspect conditions and proposals.'))
      : (operator() ? l('Tạo quy tắc nháp để bắt đầu.', 'Create a draft rule to get started.')
        : l('Chưa có quy tắc được lưu.', 'No saved rules.')), 'ems-next-action')),
    disclosure(l('Điều kiện tính toán', 'Calculation requirements'), 'ems-guidance',
      p(l('Điều độ yêu cầu lịch sử đo đã xác minh và cấu hình pin, giá điện rõ ràng. Kết quả chỉ là ước tính, không phát lệnh; chưa tính hóa đơn EVN hoặc phạt phản kháng.',
        'Dispatch requires verified history and explicit battery and tariff configuration. Results are advisory only, not commands, EVN bills or reactive-energy penalties.'))));

  // 1. OPERATING RULES
  root.append(metricTiles(ui,[['settings',l('Quy tắc đã lưu','Saved rules'),rules.length],
    ['calendar',l('Lịch đã lưu','Saved schedules'),(state.ops.schedule||[]).filter(r=>!state.site||r.site_id===state.site).length,'','purple'],
    ['clock',l('Lượt đánh giá đã lưu','Recorded evaluations'),(state.ops.rule_run||[]).filter(r=>!state.site||r.site_id===state.site).length,'','green']]));
  const ruleStates = new Map();
  for (const rule of rules) ruleStates.set(rule.state, (ruleStates.get(rule.state) || 0) + 1);
  if (ruleStates.size) root.append(div('form-actions ems-rule-states', ...[...ruleStates].map(([status, count]) =>
    badge(`${status ? t(status) : l('Chưa rõ trạng thái', 'State unavailable')} · ${count}`, 'gray'))));
  const workGrid=div('ems-reference-grid');root.append(workGrid);
  root.insertBefore(ruleOverview(ui,rules),workGrid);

  const runs = (state.ops.rule_run||[]).filter(r=>!state.site||r.site_id===state.site);
  workGrid.append(card(l("Lịch sử đánh giá","Evaluation history"),table([l("Quy tắc","Rule"),l("Thời điểm","Time"),l("Kết quả điều kiện","Condition state")],
    runs.map(r=>[rules.find(s=>s.id===r.rule_id)?.name||r.rule_id,date(r.evaluated_at),r.condition_state]))));

  const planning = dispatchPlanCard(ui, {compactHelp: true});
  planning.classList.add('ems-planning');
  workGrid.append(planning);

  // 3. EVN TARIFF & CIRCULAR 15 POWER FACTOR ANALYSIS
  const tariffContainer = div("stack");
  const tariffCard = card(l("Điện nhập tại công tơ thanh toán", "Billing meter import observations"));

  const loadTariffBtn = btn(l("Đọc điện nhập và độ phủ dữ liệu", "Read import energy and coverage"), async () => {
    const currentSiteId = state.site;
    if (!currentSiteId) return;
    loadTariffBtn.disabled = true;
    tariffContainer.replaceChildren(p(l("Đang tải dữ liệu điện nhập...", "Loading import observations...")));
    try {
      const data = await api(`/sites/${encodeURIComponent(currentSiteId)}/tariff-analysis`);
      tariffContainer.replaceChildren(
        p(l('Chỉ là ước tính · không phải hóa đơn.', 'Estimate only · not a bill.'), 'ems-tariff-status'),
        disclosure(l('Giới hạn ước tính', 'Estimate limits'), 'ems-tariff-limits',
          p(l("Ước tính từ công suất quan sát và giá khai báo, không phải hóa đơn. Không tính khoảng thiếu giá hoặc vượt ranh giới giá; chưa gồm thuế, phí, phản kháng.",
            "Estimate from observed power and declared rates, not a bill. Missing or unaligned tariff intervals excluded; taxes, fees and reactive energy excluded."))),
        table([l("Chỉ số", "Metric"), l("Giá trị", "Value")], [
          [l("Điện nhập đo được (kWh)", "Observed import (kWh)"), number(data.observed_import_kwh)],
          [l("Độ phủ dữ liệu", "Observation coverage"), `${number(data.coverage * 100)}%`],
          [l("Tiền điện", "Bill"), number(data.total_active_bill_vnd)],
          [l("Chi phí nhập ước tính (VND)", "Estimated import cost (VND)"), number(data.estimated_import_cost_vnd)],
          [l("Độ phủ được định giá", "Priced coverage"), `${number(data.priced_coverage * 100)}%`],
          [l("Nguồn giá khai báo", "Declared rate sources"), [...new Set((data.priced_intervals || []).map(v => v.source))].join("; ") || "—"],
          [l("Trạng thái", "Status"), data.status === "PARTIAL_OBSERVATIONS"
            ? l("Số đo chưa đầy đủ", "Partial observations")
            : data.status === "INSUFFICIENT_DATA" ? l("Chưa đủ dữ liệu", "Insufficient data") : t("unknown")]
        ])
      );
    } catch (err) {
      tariffContainer.replaceChildren(p(err.message, "bad"));
    } finally {
      loadTariffBtn.disabled = false;
    }
  });

  tariffCard.append(
    p(l('Chọn nhà máy để đọc điện nhập.', 'Select a plant to read import observations.'), 'field-help'),
    disclosure(l('Yêu cầu công tơ và biểu giá', 'Meter and tariff requirements'), 'ems-tariff-requirements',
      p(l("Cần chọn công tơ thanh toán. Chưa tính tiền điện hoặc xác nhận tuân thủ phản kháng khi thiếu biểu giá và dữ liệu phù hợp.",
        "An explicit billing meter is required. Missing tariffs or observations cannot establish bills or reactive-energy compliance."))),
    loadTariffBtn,
    tariffContainer
  );
  workGrid.append(tariffCard);

  // 4. MULTI-VENDOR COMPATIBILITY
  const intents = [...new Set((state.fleet.devices||[]).flatMap(d=>(d.capabilities||[]).map(c=>c.intent)))];
  const intent = select((intents.length?intents:['SET_RESERVE_SOC','SET_ZERO_EXPORT','SET_TOU']).map(id=>[id,t(id)]));
  const result = div("stack");
  const assess = btn(l("Kiểm tra khả năng từng thiết bị","Assess each device"),async()=>{
    const ids = (state.fleet.sites||[]).filter(s=>!state.site||s.id===state.site).map(s=>s.id);
    if(!ids.length) {result.replaceChildren(p(l("Chưa có nhà máy.","No plants.")));return;}
    const data = await api('/ems/batch-assess',{site_ids:ids,intents:[intent.value]});
    result.replaceChildren(table([t('plants'),t('status'),l('Thiết bị / lý do','Device / reason')],data.sites.map(s=>[
      s.name,s.status,s.targets.length ? div('stack', ...s.targets.map(d=>div('stack gap-sm',
        e('strong', equipmentById.get(d.device_id)?.label || l('Thiết bị không còn trong danh mục','Equipment no longer in inventory')),
        badge(d.state), disclosure(l('Lý do đánh giá', 'Assessment reason'), 'ems-assessment-reason', p(d.reason)))))
        : l('Chưa có thiết bị','No devices')])));
  });
  workGrid.append(card(l("Tương thích đa hãng","Multi-vendor compatibility"),field(l("Chức năng","Intent"),intent),assess,result));

  // 5. HISTORICAL BASELINE FORECAST
  const forecastDevices = equipment.filter(entry => !state.site || entry.device.site_id === state.site);
  const forecastDevice = select(forecastDevices.map(entry => [
    entry.device.id,
    [entry.label, entry.site, entry.vendor].filter(Boolean).join(' · ')
  ]));
  const forecastResult = div("stack");
  const feedback = e('input'); feedback.type = 'checkbox';
  const feedbackLabel = e('label', '', 'row');
  feedbackLabel.append(feedback, e('span', l('Hiệu chỉnh tải giờ hiện tại bằng số đo mới', 'Blend current-hour load with fresh readings')));
  feedback.addEventListener('change', () => forecastResult.replaceChildren());
  forecastDevice.addEventListener('change', () => forecastResult.replaceChildren());
  const forecastStatus = code => new Map(Object.entries({
    COLD_START: l('Chưa đủ lịch sử để dự báo', 'Insufficient history for a baseline'),
    SINGLE_VERIFIED_SOURCE_REQUIRED: l('Cần một nguồn đo đã xác minh', 'One verified measurement source required'),
    CONFLICTING_OBSERVATIONS: l('Số đo mâu thuẫn, chưa thể dự báo', 'Conflicting readings; baseline unavailable'),
    STALE_TRAINING_DATA: l('Dữ liệu học đã cũ', 'Training observations are stale'),
    BASELINE_ONLY: l('Ước tính tham khảo theo lịch sử', 'Advisory historical baseline'),
  })).get(code) || l('Chưa xác định trạng thái dự báo', 'Baseline status unavailable');
  const forecastBasis = code => new Map(Object.entries({
    WEEKDAY_HOUR: l('Cùng thứ và giờ', 'Same weekday and hour'),
    SAME_HOUR_FALLBACK: l('Cùng giờ của các ngày khác', 'Same hour on other days'),
    NO_OBSERVATIONS: l('Chưa có số đo', 'No observations'),
    LIVE_LOAD_BLEND: l('Hiệu chỉnh với tải đo gần nhất', 'Blended with latest load reading'),
  })).get(code) || l('Chưa xác định cơ sở', 'Basis unavailable');
  const forecastButton = btn(l("Tính dự báo 24 giờ", "Calculate 24-hour baseline"), async () => {
    if (!forecastDevice.value) { forecastResult.replaceChildren(p(l("Chọn thiết bị trước.", "Choose a device first."))); return; }
    forecastButton.disabled = forecastDevice.disabled = true;
    forecastResult.replaceChildren(p(l('Đang tính dự báo…', 'Calculating baseline…')));
    try {
      const value = await api(`/devices/${encodeURIComponent(forecastDevice.value)}/forecast-baseline${feedback.checked ? '?feedback=true' : ''}`);
      // Only canonical metrics belong in this presentation; vendor fields are not UI labels.
      forecastResult.replaceChildren(...['pv_w', 'load_w'].filter(metric => value.metrics?.[metric]).map(metric => {
        const data = value.metrics[metric];
        return card(metric === 'pv_w' ? l('Công suất PV', 'PV power') : l('Công suất tải', 'Load power'),
          p(`${forecastStatus(data.status)} · ${number(data.training_days)} ${l('ngày', 'dates')} · ${number(data.training_hours)} h`),
          table([l('Giờ địa phương', 'Local time'), 'W', l('Cơ sở dự báo', 'Basis')], (data.points || []).map(point => [
            date(point.local_time), point.value_w === null ? '—' : number(point.value_w), forecastBasis(point.method)])));
      }));
      if (!forecastResult.childElementCount) forecastResult.append(p(l('Chưa có dữ liệu dự báo.', 'No baseline data available.')));
    } catch (err) { forecastResult.replaceChildren(p(err.message, 'bad')); }
    finally { forecastButton.disabled = forecastDevice.disabled = false; }
  }, 'primary');
  workGrid.append(card(l("Dự báo theo lịch sử", "Historical baseline forecast"),
    p(l('Dự báo tham khảo · không gửi lệnh thiết bị.', 'Advisory forecast · no equipment commands.'), 'field-help ems-forecast-status'),
    disclosure(l('Yêu cầu dữ liệu dự báo', 'Baseline data requirements'), 'ems-forecast-requirements',
      p(l("Học theo ngày trong tuần và giờ từ dữ liệu W đã xác minh. Cần tối thiểu 3 ngày, 24 giờ đủ mẫu. Kết quả để tham khảo; không tự gửi lệnh.",
        "Learn weekday/hour patterns from verified W observations. Requires at least 3 dates and 24 sufficiently sampled hours. Advisory results do not dispatch commands."))),
    field(l("Thiết bị dự báo", "Forecast device"), forecastDevice),
    feedbackLabel, forecastButton, forecastResult));

  const engineering = div('stack ems-engineering-body');
  root.append(disclosure(l("Công cụ kỹ sư · tính toán tham khảo", "Engineering tools · advisory calculations"),
    'engineering-tools', engineering));

  engineering.append(advisoryCalculator(ui, "Grid response estimate", "/grid-code/evaluate",
    "voltage_v, frequency_hz, current_power_kw; volt_watt, volt_var, freq_watt, protection"));

  // 7. FORTESCUE 3-PHASE SYMMETRICAL COMPONENTS & BALANCER (IEC 61000-4-30)
  const balancerContainer = div("stack gap-sm");
  const phaseFields = calculationFields(ui, '/phase-balancer/dispatch',()=>balancerContainer.replaceChildren());

  const evaluateBalancerBtn = btn(l("Phân tích mất cân bằng 3 pha", "Analyze 3-Phase Unbalance & Dispatch"), async () => {
    balancerContainer.replaceChildren(p(l("Đang phân tích thành phần đối xứng Fortescue...", "Computing Fortescue symmetrical components...")));
    try {
      const payload = phaseFields.read();
      phaseFields.root.disabled=evaluateBalancerBtn.disabled=true;
      const data = await api("/phase-balancer/dispatch", payload);
      const measured = payload.measurement;

      const unb = data.unbalance_metrics || {};
      const sp = data.dispatch_setpoints || {};
      const vufBadge = badge(`VUF: ${number(unb.vuf_pct)}%`);
      const cufBadge = badge(`CUF: ${number(unb.cuf_pct)}%`);

      const kpis = div("overview-kpis",
        div("fact", e("span", l("Hệ số mất cân bằng áp (VUF):", "Voltage Unbalance (VUF):")), e("b", `${number(unb.vuf_pct)}%`), vufBadge),
        div("fact", e("span", l("Hệ số mất cân bằng dòng (CUF):", "Current Unbalance (CUF):")), e("b", `${number(unb.cuf_pct)}%`), cufBadge),
        div("fact", e("span", l("Dòng trung tính ước tính:", "Estimated neutral current:")), e("b", `${number(unb.i_neutral_amps)} A`))
      );

      const dispatchTable = table(
        [l("Pha", "Phase"), l("Công suất tải (kW)", "Load Power (kW)"), l("Công suất điều độ Inverter (kW)", "Inverter Dispatch (kW)"), l("Bù phản kháng (kVAR)", "Reactive Var (kVAR)")],
        [
          ["L1", measured.p_l1, `${number(sp.p_l1_kw)} kW`, `${number(sp.q_l1_kvar)} kVAR`],
          ["L2", measured.p_l2, `${number(sp.p_l2_kw)} kW`, `${number(sp.q_l2_kvar)} kVAR`],
          ["L3", measured.p_l3, `${number(sp.p_l3_kw)} kW`, `${number(sp.q_l3_kvar)} kVAR`],
          [e("b", l("Tổng cộng", "Total")), number(measured.p_l1 + measured.p_l2 + measured.p_l3), number(sp.total_p_kw), number(sp.total_q_kvar)]
        ]
      );

      balancerContainer.replaceChildren(
        notice(
          `Ước tính theo chuẩn IEC 61000-4-30 giả định góc lệch pha 120°. Không xác nhận tuân thủ, không gửi lệnh và không bảo đảm giảm lệch áp.`,
          `Estimate assuming 120° phase displacement. Not a compliance assessment; no commands sent or voltage correction guaranteed.`
        ),
        kpis,
        dispatchTable
      );
    } catch (err) {
      balancerContainer.replaceChildren(p(err.message, "bad"));
    } finally { phaseFields.root.disabled=evaluateBalancerBtn.disabled=false; }
  }, "primary");

  const balancerToolbar = div("form-actions",evaluateBalancerBtn);

  engineering.append(card(
    l("Kiểm tra và cân bằng công suất ba pha", "Three-phase power balance estimate"),
    p(l("Phân tách hệ thống 3 pha thành các thành phần đối xứng thứ tự thuận (Positive), thứ tự nghịch (Negative) và thứ tự không (Zero) để phát hiện lệch pha và điều độ bù công suất.",
        "Decomposes 3-phase measurements into positive, negative, and zero sequence components under IEC 61000-4-30 for phase balancing.")),
    phaseFields.root,
    balancerToolbar,
    balancerContainer
  ));

  engineering.append(advisoryCalculator(ui, "Heat pump estimate", "/thermal/heat-pump-cop",
    "ambient_temp_c, supply_temp_c, required_thermal_kw, carnot_efficiency, min_electric_kw, max_electric_kw"));
  engineering.append(advisoryCalculator(ui, "SG-ready recommendation", "/thermal/sg-ready-evaluate",
    "pv_surplus_kw, grid_price, is_grid_peak_lock, surplus_threshold_kw, forced_surplus_kw, tank_temp_c, min_temp_c, normal_setpoint_c, boost_setpoint_c"));

  // 9. EV FLEET DYNAMIC LOAD MANAGEMENT (DLM)
  const dlmContainer = div("stack gap-sm");
  const evFields=calculationFields(ui,'/ev-fleet/optimize-dlm',()=>dlmContainer.replaceChildren());

  const evaluateDlmBtn = btn(l("Tối ưu hóa phân bổ sạc xe điện (DLM)", "Optimize Dynamic EV Fleet DLM"), async () => {
    evaluateDlmBtn.disabled = true;
    dlmContainer.replaceChildren(p(l("Đang tính phân bổ tham khảo...", "Computing advisory allocation with fixed phases...")));
    try {
      const payload=evFields.read();evFields.root.disabled=true;
      const data = await api("/ev-fleet/optimize-dlm", payload);

      const alloc = data.chargers;
      const dlmTable = table(
        [l("Trạm sạc", "Charger"), l("Xe kết nối", "Vehicle"), l("SOC hiện tại", "Current SOC"), l("Chế độ", "Mode"), l("Pha (1p/3p)", "Phases"), l("Dòng cấp (A)", "Current (A)"), l("Công suất (kW)", "Power (kW)"), t("status")],
        alloc.map(a => [
          a.charger_id,
          a.vehicle_id ?? "—",
          number(a.vehicle_soc),
          badge(a.mode, "blue"),
          badge(a.phases === 3 ? "3-Pha (3P)" : "1-Pha (1P)", a.phases === 3 ? "good" : "gray"),
          `${number(a.allocated_amps)} A`,
          `${number(a.power_kw)} kW`,
          badge(a.is_charging ? l("Đề xuất sạc", "Proposed charging") : l("Không phân bổ", "Not allocated"), "gray")
        ])
      );

      const kpis = div("overview-kpis",
        div("fact", e("span", l("Tổng công suất sạc EV:", "Total EV Power:")), e("b", `${number(data.total_ev_power_kw)} kW`)),
        div("fact", e("span", l("Phụ tải dự kiến:", "Estimated Site Load:")), e("b", `${number(data.building_base_load_kw + data.total_ev_power_kw)} kW`)),
        div("fact", e("span", l("Dư địa trước phân bổ:", "Headroom Before Allocation:")), e("b", `${number(data.available_headroom_kw)} kW`)),
        div("fact", e("span", l("PV dư còn lại:", "Remaining Solar Surplus:")), e("b", `${number(data.remaining_solar_kw)} kW`))
      );

      dlmContainer.replaceChildren(
        notice(
          "Ước tính từ đầu vào người dùng, không phải số đo đã xác minh. Không gửi lệnh sạc hoặc chuyển pha.",
          "Estimated from user-supplied inputs, not verified telemetry. No charging or phase-switch commands are sent."
        ),
        p(data.freshness?.status === "USER_REPORTED_RECENT"
          ? l("Thời điểm khai báo trong 5 phút; chưa xác minh nguồn đo.", "Declared timestamps are within 5 minutes; telemetry remains unverified.")
          : l("Chưa xác định độ mới: thiếu thời điểm đo tại site hoặc trạm sạc.", "Freshness unknown: site or charger observation timestamps are missing.")),
        kpis,
        dlmTable
      );
    } catch (err) {
      dlmContainer.replaceChildren(p(err.message, "bad"));
    } finally {
      evFields.root.disabled=evaluateDlmBtn.disabled = false;
    }
  });

  engineering.append(card(
    l("Phân bổ công suất trạm sạc", "EV charging power allocation"),
    p(l("Tính phân bổ tham khảo từ thông số nhập rõ ràng. Giữ nguyên số pha đã cấu hình, không điều khiển thiết bị.",
        "Calculate advisory allocations from explicit inputs. Configured phases remain fixed; no equipment is controlled.")),
    p(l("Thời điểm đo là tùy chọn; bỏ trống nghĩa là chưa rõ độ mới. Nếu nhập, phải trong 5 phút và không ở tương lai.",
        "Observation timestamps are optional; blank means unknown freshness. Supplied timestamps must be within 5 minutes and not in the future.")),
    evFields.root,
    div("form-actions",evaluateDlmBtn),
    dlmContainer
  ));

  return root;
}
