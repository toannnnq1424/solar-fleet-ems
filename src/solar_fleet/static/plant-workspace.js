import { wideTable, replaceKeepingTablePosition, tableColumnPicker } from './wide-table.js';
import { attachSystemReadingRefresh } from './topology-view.js';
import { lastVendorMeasurement, receiptView, stationPowerReport, vendorClockState, vendorMeasurementFresh, vendorReceiptFresh } from './vendor-freshness.js';
import { directoryStatusFilter, plantPowerStatus } from './directory-status.js';
import { statusView } from './account-connection-state.js';
import { reportCalendarDay } from './energy-summary.js';
import { assetDirectorySort } from './fleet-plant-directory.js';
// Plant Workspace: Comprehensive management of solar plant portfolio, customers, regions, onboarding wizard, and benchmarking.
// Follows strict single design system and integrated sub-tab navigation.

import { l, t, date, number } from "./i18n.js";
import { icon } from "./icons.js";
import { plantMedia, plantIllustrations } from "./plant-media.js";
import { openPlantSharing, openSharingOrganizations } from './site-sharing.js';

function svgEl(tag, attrs = {}) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

// SVG Bar Chart for Benchmarking Specific Yield (kWh/kWp)
function renderBenchmarkingSvg(plants, height = 220) {
  const data = plants.filter(p => Number.isFinite(p.specific_yield_kwh_per_kwp) && p.specific_yield_kwh_per_kwp >= 0).slice(0, 10);
  if (!data.length) return null;

  const svg = svgEl("svg", {
    class: "benchmarking-chart-svg",
    width: "100%",
    height: String(height),
  });

  const padLeft = 8;
  const padRight = 3;
  const padTop = 20;
  const padBottom = 40;
  const plotW = 100 - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const maxVal = Math.max(5, Math.ceil(Math.max(...data.map(p => p.specific_yield_kwh_per_kwp))));
  // Grid lines
  for (let i = 0; i <= 5; i++) {
    const yVal = (i / 5) * maxVal;
    const yPos = padTop + plotH - (i / 5) * plotH;
    svg.append(svgEl("line", {
      x1: `${padLeft}%`,
      y1: yPos,
      x2: `${100 - padRight}%`,
      y2: yPos,
      stroke: "#e2e8f0",
      "stroke-dasharray": i === 0 ? "none" : "2,2",
      "stroke-width": "1",
    }));
    const tLab = svgEl("text", {
      x: `${padLeft - 1.4}%`,
      y: yPos + 4,
      "text-anchor": "end",
      fill: "#64748b",
      "font-size": "10",
    });
    tLab.textContent = number(yVal);
    svg.append(tLab);
  }

  // Percentage positions fill the viewport at each width while text stays the same size.
  const slotW = plotW / data.length;
  const barW = Math.min(6, slotW - 2);
  data.forEach((p, idx) => {
    const center = padLeft + (idx + 0.5) * slotW;
    const val = p.specific_yield_kwh_per_kwp;
    const barH = (val / maxVal) * plotH;
    const y = padTop + plotH - barH;
    const color = "var(--primary, #2563eb)";

    svg.append(svgEl("rect", {
      x: `${center - barW / 2}%`,
      y: y,
      width: `${barW}%`,
      height: barH,
      fill: color,
      rx: "4",
    }));

    const valTxt = svgEl("text", {
      x: `${center}%`,
      y: y - 5,
      "text-anchor": "middle",
      fill: color,
      "font-size": "10",
      "font-weight": "bold",
    });
    valTxt.textContent = number(val);

    const labelSlot = svgEl("svg", {
      x: `${center - slotW / 2}%`, width: `${slotW}%`, y: height - 24, height: 24,
    });
    const nameTxt = svgEl("text", {
      x: "50%",
      y: 12,
      "text-anchor": "middle",
      fill: "#475569",
      "font-size": "10",
      "font-weight": "600",
    });
    const name = p.name || l("Nhà máy", "Plant");
    nameTxt.textContent = name.length > 8 ? name.slice(0, 7) + "…" : name;
    const nameTitle = svgEl("title");
    nameTitle.textContent = name;
    labelSlot.append(nameTitle, nameTxt);

    svg.append(valTxt, labelSlot);
  });

  return svg;
}


function renderStatusDonutSvg(segments, centerLabel, centerSub) {
  const radius = 38;
  const circumference = 2 * Math.PI * radius;
  const total = segments.reduce((sum, s) => sum + s.value, 0) || 1;

  const svg = svgEl("svg", {
    viewBox: "0 0 110 110",
    width: "110",
    height: "110",
  });

  svg.append(svgEl("circle", {
    cx: "55",
    cy: "55",
    r: String(radius),
    fill: "none",
    stroke: "#f1f5f9",
    "stroke-width": "12",
  }));

  let accumulated = 0;
  segments.forEach((seg) => {
    if (!seg.value) return;
    const strokeDash = (seg.value / total) * circumference;
    const strokeOffset = -((accumulated / total) * circumference);
    const circle = svgEl("circle", {
      cx: "55",
      cy: "55",
      r: String(radius),
      fill: "none",
      stroke: seg.color,
      "stroke-width": "12",
      "stroke-dasharray": `${strokeDash} ${circumference - strokeDash}`,
      "stroke-dashoffset": String(strokeOffset),
      transform: "rotate(-90 55 55)",
      "stroke-linecap": "round",
    });
    accumulated += seg.value;
    svg.append(circle);
  });

  const txt1 = svgEl("text", {
    x: "55",
    y: "53",
    "text-anchor": "middle",
    fill: "#0f172a",
    "font-size": "15",
    "font-weight": "bold",
  });
  txt1.textContent = centerLabel;

  const txt2 = svgEl("text", {
    x: "55",
    y: "67",
    "text-anchor": "middle",
    fill: "#64748b",
    "font-size": "9",
  });
  txt2.textContent = centerSub;

  svg.append(txt1, txt2);
  return svg;
}

// ============================================================================
// ONBOARDING WIZARD (4-Step Dialog & Inline Stepper)
// ============================================================================

export function openPlantWizard(ui, onComplete) {
  const { e, div, btn, badge, card, field, input, select, notice, showDialog, closeDialog, api, refresh } = ui;
  let currentStep = 1;

  const wizardData = {
    name: "",
    customer: "",
    plant_type: "",
    address: "",
    latitude: null,
    longitude: null,
    timezone: "Asia/Ho_Chi_Minh",
    capacity_kwp: null,
    battery_capacity_kwh: null,
    grid_limit_kw: null,
    tariff_type: "",
    inverter_vendor: "",
  };

  const container = div("stack wizard-container");

  function renderStep() {
    container.replaceChildren();

    const stepsHeader = div("commissioning-stepper");
    const steps = [
      [1, l("1. Thông tin chung", "1. Basic Info")],
      [2, l("2. Vị trí & Tọa độ", "2. Location & GPS")],
      [3, l("3. Kỹ thuật & Biểu giá", "3. Technical Specs")],
      [4, l("4. Kiểm tra & Lưu", "4. Review & Save")],
    ];
    for (const [sNum, sLabel] of steps) {
      const item = div("step-item" + (sNum < currentStep ? " completed" : sNum === currentStep ? " current" : ""),
        div("step-circle", String(sNum)),
        div("step-label", sLabel)
      );
      if (sNum === currentStep) item.setAttribute("aria-current", "step");
      stepsHeader.append(item);
    }
    container.append(stepsHeader);

    if (currentStep === 1) {
      const nameInput = input("text", wizardData.name);
      nameInput.placeholder = l("VD: Nhà máy Năng Lượng Mặt Trời Long An 100kWp", "e.g. Long An Solar Rooftop 100kWp");
      const customerInput = input("text", wizardData.customer);
      customerInput.placeholder = l("VD: Công ty TNHH May Mặc Tân Bình", "e.g. Tan Binh Garment Co.");
      const typeSelect = select(
        [
          ["", l("Chưa xác định", "Not specified")],
          ["ROOFTOP_CI", l("Áp mái Công nghiệp & Thương mại (C&I)", "Commercial & Industrial Rooftop")],
          ["RESIDENTIAL", l("Hộ gia đình (Residential)", "Residential")],
          ["GROUND_MOUNT", l("Mặt đất (Ground Mount Solar)", "Ground Mount Solar")],
          ["AGRIVOLTAICS", l("Nông nghiệp kết hợp (Agrivoltaics)", "Agrivoltaics")],
        ],
        wizardData.plant_type
      );
      const choices = div("plant-type-choices");
      function updateChoices() {
        for (const button of choices.children) button.setAttribute("aria-pressed", String(button.dataset.kind === typeSelect.value));
      }
      for (const [kind, asset] of Object.entries(plantIllustrations)) {
        const choice = btn("", () => { typeSelect.value = kind; updateChoices(); }, "plant-type-choice");
        choice.dataset.kind = kind;
        choice.append(plantMedia(ui, {plant_type:kind}),e("b",asset.label()));
        choice.setAttribute("aria-label",asset.label());
        choices.append(choice);
      }
      typeSelect.onchange = updateChoices; updateChoices();

      container.append(
        card(
          l("Bước 1: Thông tin cơ bản & Chủ sở hữu", "Step 1: Basic Info & Owner"),
          field(l("Tên nhà máy / trạm phát điện", "Plant name"), nameInput),
          field(l("Khách hàng / Doanh nghiệp sở hữu", "Customer / Plant Owner"), customerInput),
          field(l("Loại hình công trình lắp đặt", "Installation type"), typeSelect),
          choices
        ),
        div("row justify-end",
          btn(l("Hủy", "Cancel"), closeDialog),
          btn(l("Tiếp tục →", "Next →"), () => {
            if (!nameInput.value.trim()) {
              alert(l("Vui lòng nhập tên nhà máy!", "Please enter plant name!"));
              return;
            }
            wizardData.name = nameInput.value.trim();
            wizardData.customer = customerInput.value.trim();
            wizardData.plant_type = typeSelect.value;
            currentStep = 2;
            renderStep();
          }, "primary")
        )
      );
    } else if (currentStep === 2) {
      const addrInput = input("text", wizardData.address);
      addrInput.placeholder = l("VD: KCN VSIP II, Bến Cát, Bình Dương", "e.g. VSIP II Industrial Park, Binh Duong");
      const latInput = input("number", wizardData.latitude);
      latInput.step = "0.0001";
      latInput.min = "-90";
      latInput.max = "90";
      const lngInput = input("number", wizardData.longitude);
      lngInput.step = "0.0001";
      lngInput.min = "-180";
      lngInput.max = "180";
      const tzSelect = select(
        [
          ["Asia/Ho_Chi_Minh", "Asia/Ho_Chi_Minh (UTC+7)"],
          ["Asia/Bangkok", "Asia/Bangkok (UTC+7)"],
          ["Asia/Singapore", "Asia/Singapore (UTC+8)"],
          ["UTC", "UTC (UTC+0)"],
        ],
        wizardData.timezone
      );

      container.append(
        card(
          l("Bước 2: Địa chỉ & Tọa độ GPS", "Step 2: Location & GPS Coordinates"),
          field(l("Địa chỉ chi tiết công trình", "Address"), addrInput),
          div("grid grid-2",
            field(l("Vĩ độ (Latitude)", "Latitude"), latInput),
            field(l("Kinh độ (Longitude)", "Longitude"), lngInput)
          ),
          field(l("Múi giờ vận hành", "Operating timezone"), tzSelect),
          notice(
            "Tọa độ GPS chính xác giúp hệ thống tự động đồng bộ dự báo thời tiết và bức xạ mặt trời.",
            "Accurate GPS coordinates enable automated solar irradiance and weather forecasts."
          )
        ),
        div("row justify-between",
          btn(l("← Quay lại", "← Back"), () => { currentStep = 1; renderStep(); }),
          btn(l("Tiếp tục →", "Next →"), () => {
            if (!latInput.reportValidity() || !lngInput.reportValidity()) return;
            if ((latInput.value === "") !== (lngInput.value === "")) {
              alert(l("Nhập cả hai tọa độ hoặc để trống cả hai.", "Enter both coordinates or leave both blank."));
              return;
            }
            wizardData.address = addrInput.value.trim();
            wizardData.latitude = latInput.value === "" ? null : Number(latInput.value);
            wizardData.longitude = lngInput.value === "" ? null : Number(lngInput.value);
            wizardData.timezone = tzSelect.value;
            currentStep = 3;
            renderStep();
          }, "primary")
        )
      );
    } else if (currentStep === 3) {
      const capInput = input("number", wizardData.capacity_kwp);
      capInput.min = "0";
      capInput.max = "10000000";
      capInput.step = "any";
      const batInput = input("number", wizardData.battery_capacity_kwh);
      batInput.min = "0";
      batInput.max = "10000000";
      batInput.step = "any";
      const gridLimitInput = input("number", wizardData.grid_limit_kw);
      gridLimitInput.min = "0";
      gridLimitInput.max = "10000000";
      gridLimitInput.step = "any";
      const vendorSelect = select(
        [
          ["", l("Chưa khai báo", "Not declared")],
          ["GoodWe", "GoodWe Inverter"],
          ["Sungrow", "Sungrow Inverter"],
          ["Huawei", "Huawei FusionSolar"],
          ["Growatt", "Growatt Inverter"],
          ["Solis", "Solis Ginlong"],
          ["Deye", "Deye Hybrid Inverter"],
          ["Bluesun", "Bluesun Inverter"],
        ],
        wizardData.inverter_vendor
      );
      const tariffSelect = select(
        [
          ["", l("Chưa khai báo", "Not declared")],
          ["TOU_INDUSTRIAL", l("Biểu giá điện sản xuất EVN (3 khung giờ)", "EVN Industrial TOU")],
          ["TOU_COMMERCIAL", l("Biểu giá điện kinh doanh EVN", "EVN Commercial TOU")],
          ["FLAT_RATE", l("Giá cố định theo hợp đồng PPA", "Flat PPA Rate")],
        ],
        wizardData.tariff_type
      );

      container.append(
        card(
          l("Bước 3: Thông số kỹ thuật & Biểu giá điện", "Step 3: Technical Specs & Tariff"),
          div("grid grid-2",
            field(l("Tổng công suất pin mặt trời (kWp)", "PV Capacity (kWp)"), capInput),
            field(l("Dung lượng pin lưu trữ (kWh)", "Battery Capacity (kWh)"), batInput)
          ),
          div("grid grid-2",
            field(l("Hãng biến tần chính", "Primary Inverter Vendor"), vendorSelect),
            field(l("Giới hạn phát lưới khai báo (kW)", "Declared export limit (kW)"), gridLimitInput)
          ),
          field(l("Loại biểu giá khai báo", "Declared tariff type"), tariffSelect),
          notice("Chỉ lưu hồ sơ khai báo; không áp dụng giới hạn lên thiết bị hoặc thiết lập giá tính tiền.",
            "Inventory declarations only; does not apply device limits or configure billing rates.")
        ),
        div("row justify-between",
          btn(l("← Quay lại", "← Back"), () => { currentStep = 2; renderStep(); }),
          btn(l("Tiếp tục →", "Next →"), () => {
            if (![capInput, batInput, gridLimitInput].every(control => control.reportValidity())) return;
            wizardData.capacity_kwp = capInput.value === "" ? null : Number(capInput.value);
            wizardData.battery_capacity_kwh = batInput.value === "" ? null : Number(batInput.value);
            wizardData.inverter_vendor = vendorSelect.value;
            wizardData.grid_limit_kw = gridLimitInput.value === "" ? null : Number(gridLimitInput.value);
            wizardData.tariff_type = tariffSelect.value;
            currentStep = 4;
            renderStep();
          }, "primary")
        )
      );
    } else if (currentStep === 4) {
      container.append(
        card(
          l("Bước 4: Xác nhận & Khởi tạo nhà máy", "Step 4: Review & Initialize Plant"),
          div("fact-box",
            div("fact", e("span", l("Tên nhà máy:", "Plant name:")), e("b", wizardData.name)),
            div("fact", e("span", l("Khách hàng:", "Customer:")), e("b", wizardData.customer || "—")),
            div("fact", e("span", l("Địa chỉ:", "Address:")), e("b", wizardData.address || "—")),
            div("fact", e("span", l("Tọa độ GPS:", "GPS Coordinates:")), e("b", wizardData.latitude === null ? "—" : `${wizardData.latitude}, ${wizardData.longitude}`)),
            div("fact", e("span", l("Công suất PV:", "PV Capacity:")), e("b", wizardData.capacity_kwp === null ? "—" : `${wizardData.capacity_kwp} kWp`)),
            div("fact", e("span", l("Loại công trình:", "Installation type:")), e("b", plantIllustrations[wizardData.plant_type]?.label() || (wizardData.plant_type === 'AGRIVOLTAICS' ? l('Nông nghiệp kết hợp','Agrivoltaics') : '—'))),
            div("fact", e("span", l("Pin lưu trữ:", "Battery:")), e("b", `${number(wizardData.battery_capacity_kwh)} kWh`)),
            div("fact", e("span", l("Giới hạn phát lưới khai báo:", "Declared export limit:")), e("b", `${number(wizardData.grid_limit_kw)} kW`)),
            div("fact", e("span", l("Hãng chính:", "Primary Vendor:")), badge(wizardData.inverter_vendor || "—")),
            div("fact", e("span", l("Loại biểu giá khai báo:", "Declared tariff type:")), e("b", wizardData.tariff_type || "—"))
          ),
          notice(
            "Chỉ tạo hồ sơ nhà máy. Chưa nghiệm thu thiết bị, áp dụng giới hạn điều khiển hoặc cấu hình giá tính tiền.",
            "Creates inventory only. Does not commission devices, apply control limits or configure billing rates."
          )
        ),
        div("row justify-between",
          btn(l("Quay lại", "Back"), () => { currentStep = 3; renderStep(); }),
          btn(l("Hoàn tất & Tạo nhà máy", "Finish & Create"), async () => {
            try {
              const resp = await api("/sites", {
                name: wizardData.name,
                customer: wizardData.customer,
                address: wizardData.address,
                latitude: wizardData.latitude,
                longitude: wizardData.longitude,
                timezone: wizardData.timezone,
                capacity_kwp: wizardData.capacity_kwp,
                declared_specs: {
                  plant_type: wizardData.plant_type || null,
                  battery_capacity_kwh: wizardData.battery_capacity_kwh,
                  grid_limit_kw: wizardData.grid_limit_kw,
                  inverter_vendor: wizardData.inverter_vendor || null,
                  tariff_type: wizardData.tariff_type || null,
                },
              });
              closeDialog();
              if (onComplete) onComplete(resp);
              else await refresh();
            } catch (err) {
              alert(err.message);
            }
          }, "primary")
        )
      );
    }
  }

  renderStep();
  showDialog(l("Thêm nhà máy · 4 bước", "Add plant · 4 steps"), container);
}

// ============================================================================
// 1-CLICK CLOUD ONBOARDING WIZARD (Non-technical user friendly)
// ============================================================================

export function openCloudOnboardingModal(ui) {
  // A single real account workflow; never pretend that a form authenticates.
  ui.go("settings", "connections");
}

// ============================================================================
// MAIN PLANT WORKSPACE (5 SUB-TABS)
// ============================================================================

export async function renderPlantsMainWorkspace(ui) {
  const { state, e, div, btn, badge, card, table, api, go, sites, select, field } = ui;
  const container = div("stack plant-workspace");

  const subtabs = [
    ["portfolio", l("Danh mục nhà máy", "Plant Portfolio")],
    ["customers", l("Khách hàng & Chủ đầu tư", "Customers & Ownership")],
    ["regions", l("Phân vùng & Cụm trạm", "Regions & Clusters")],
    ["onboarding", l("Thêm nhà máy", "Add plant")],
    ["benchmarking", l("So sánh hiệu suất", "Benchmarking")],
  ];

  const currentTab = state.plantsTab || "portfolio";
  const subnav = ui.tabs(subtabs, currentTab, id => {
      state.plantsTab = id;
      return ui.render();
  });
  subnav.setAttribute('aria-label', l('Mục nhà máy', 'Plant sections'));
  container.append(subnav);

  const plantList = sites() || [];

  if (currentTab === "portfolio") {
    const canManagePlants = ui.admin();
    const actions = div("plant-portfolio-actions",
      canManagePlants ? btn(l("+ Thêm nhà máy", "+ Add plant"), () => openPlantWizard(ui, () => ui.refresh()), "primary") : null,
      btn(l("Kết nối tài khoản hãng", "Connect vendor account"), () => openCloudOnboardingModal(ui), "secondary"),
      canManagePlants ? btn(l("Tổ chức", "Organizations"), () => openSharingOrganizations(ui), "secondary") : null);
    actions.setAttribute('role', 'group');
    actions.setAttribute('aria-label', l('Thiết lập nhà máy', 'Plant setup'));
    const query = ui.input("search");
    query.placeholder = l("Tìm nhà máy, khách hàng, địa chỉ, SN…", "Search plant, customer, address, SN…");
    query.setAttribute("aria-label", l("Tìm nhà máy", "Search plants"));
    const vendorNames = plants => [...new Set(plants.map(s => s.vendor).filter(value => value?.trim()))].sort();
    const vendors = vendorNames(plantList);
    const vendor = select([["", l("Tất cả hãng", "All vendors")], ...vendors.map(v => [v, v])]);
    vendor.setAttribute("aria-label", l("Hãng", "Vendor"));
    const grouping = select([
      ["", l("Không phân nhóm", "No grouping")], ["vendor", l("Nhóm theo hãng", "Group by vendor")],
    ]);
    grouping.setAttribute("aria-label", l("Phân nhóm nhà máy", "Group plants"));
    const groupingField = div('field-inline', grouping);
    groupingField.hidden = !vendors.length;
    const scope = state.site;
    const user = state.me?.user?.id;
    const previous = state.plantDirectory || {};
    const saved = previous.site === scope && previous.user === user ? previous : {};
    query.value = saved.query || '';
    if (vendors.includes(saved.vendor)) vendor.value = saved.vendor;
    if (!groupingField.hidden && saved.grouping === 'vendor') grouping.value = 'vendor';
    let inventoryKnown = Array.isArray(state.fleet.devices);
    const knownCapacity = value => Number.isFinite(value) && value >= 0 ? value : null;
    const currentPv = (report, now = Date.now()) => {
      const watts = report?.power?.pv_w;
      return Number.isFinite(watts) && watts >= 0 && vendorMeasurementFresh(report, now) ? watts / 1000 : null;
    };
    function directoryEntries(plants, devices) {
      const inventory = new Map();
      for (const device of devices) {
        if (!inventory.has(device.site_id)) inventory.set(device.site_id, []);
        inventory.get(device.site_id).push(device);
      }
      return plants.map(site => {
        const linked = inventory.get(site.id) || [];
        const address = site.address || site.display_metadata?.address || "";
        const capacity = knownCapacity(site.capacity_kwp) ?? knownCapacity(site.display_metadata?.capacity_kwp);
        const deviceCount = inventoryKnown ? linked.length : null;
        return { site, address, capacity, deviceCount,
          search: [site.id, site.vendor_id, site.name, site.customer, address, site.vendor,
          ...linked.flatMap(device => [device.name, device.serial, device.serial_number, device.vendor_id])].join(" ").toLocaleLowerCase(),
          identity: JSON.stringify([site.id, site.integration_id, site.vendor_id, site.name, site.vendor, site.customer,
            address, site.capacity_kwp, capacity, site.declared_specs?.plant_type || site.plant_type, deviceCount]) };
      });
    }
    let entries = directoryEntries(plantList, state.fleet.devices || []), shownEntries = [];
    let readingsShown = plantList.some(site => site.vendor_report || site.vendor_power_report);
    const readingNodes = new Map();
    const reports = new Map(plantList.map(site => [site.id, site.vendor_report]));
    const powerStates = new Map(), powerReports = new Map(), powerBadges = new Map();
    const powerLabels = new Map([
      ['current', l('Có số liệu công suất mới', 'Current power data')],
      ['unknown', l('Chờ bản đo công suất', 'No current power data')],
    ]);
    const operatingLabels = new Map([
      ['WORKING', l('Đang chạy','Working')],
      ['WAITING', l('Đang chờ','Waiting')],
      ['OFFLINE', l('Ngoại tuyến','Offline')],
      ['BUILDING', l('Đang xây dựng','Under construction')],
    ]);
    const operatingLabel = l('Trạng thái do hãng báo cáo','Vendor operating status');
    const operating = select([['',l('Mọi trạng thái vận hành','All operating states')], ...operatingLabels],
      operatingLabels.has(saved.operating) ? saved.operating : '');
    operating.setAttribute('aria-label',operatingLabel);
    const operatingState = id => {
      const report = reports.get(id)?.operating_status;
      return operatingLabels.has(report?.state) && vendorReceiptFresh(report) ? report.state : null;
    };
    const operatingClock = receiptView(null, () => {});
    operatingClock.hidden = true;
    const operatingNodes = new Map();
    const statusNodes = new Map();
    const statusFilter = directoryStatusFilter(ui, {
      label: l('Số liệu công suất nhà máy', 'Plant power data'),
      states: [
        ['current', l('Có số đo mới', 'Fresh power data')],
        ['unknown', l('Thiếu số đo mới', 'No fresh power data')],
      ],
      statusOf: ({site}) => powerStates.get(site.id),
      initial: saved.status,
      onChange: () => update(),
    });
    let powerExpiry = Infinity;
    const powerClock = statusView(() => {
      if (Date.now() >= powerExpiry) {
        refreshPowerStates();
        updateFromSnapshot();
      }
    });
    powerClock.hidden = true;
    const columns = [
      {id:'plant', label:l('Nhà máy','Plant'), fixed:true},
      {id:'pv', label:l('Công suất PV (kW)','PV power (kW)'), reading:true, numeric:true,
        sortLabel:l('Công suất PV mới (kW)', 'Fresh PV power (kW)'),
        sortHelp:l('Sắp xếp theo công suất PV có thời điểm đo còn hạn', 'Sort by PV power with a current measurement timestamp')},
      {id:'generation', label:l('Sản lượng hôm nay (kWh)', "Today's generation (kWh)"), reading:true, sortable:false},
      {id:'vendor', label:l('Hãng / nền tảng','Manufacturer / platform'), sortLabel:l('Hãng','Vendor')},
      {id:'customer', label:l('Khách hàng','Customer'), sortable:false},
      {id:'equipment', label:l('Thiết bị','Equipment'), sortLabel:l('Số thiết bị','Equipment count'), numeric:true},
      ...(canManagePlants ? [{id:'actions', label:l('Thao tác','Actions'), fixed:true, sortable:false}] : []),
    ];
    const ordering = assetDirectorySort(ui, [
      ...columns, {id:'capacity', label:l('Công suất lắp đặt (kWp)', 'Installed capacity (kWp)')},
    ], saved.sort || '', () => update(), l('Thứ tự mặc định', 'Default order'));
    const sortField = field(l('Sắp xếp nhà máy', 'Sort plants'), ordering.control);
    sortField.classList.add('asset-sort-field');
    const availableOptions = () => columns.filter(column => !column.fixed && (!column.reading || readingsShown));
    const picker = tableColumnPicker(ui, 'plant-portfolio', availableOptions(), update);
    const tableColumns = () => columns.filter(column => (column.fixed || picker.visible(column.id)) &&
      (!column.reading || readingsShown));
    const results = div("plant-portfolio-results");
    const count = e("span", "", "small muted plant-portfolio-count");
    count.setAttribute("role", "status");
    const clear = btn(l('Xóa bộ lọc', 'Clear filters'), () => {
      query.value = vendor.value = operating.value = '';
      statusFilter.reset();
      update();
      query.focus();
    }, 'link');
    function plantRow({ site, address, capacity: installed, deviceCount }, visibleColumns) {
      const name = btn(site.name || site.id, () => ui.openPlant(site.id), "link plant-portfolio-name");
      name.title = site.name || site.id;
      const location = e("span", address || l("Chưa khai báo địa chỉ", "Address not recorded"), "small muted plant-portfolio-address");
      location.title = address;
      const capacity = installed === null ? null : e("span", number(installed, 1) + " kWp",
        "small muted plant-portfolio-capacity");
      if (capacity) capacity.title = knownCapacity(site.capacity_kwp) !== null
        ? l("Công suất đã khai báo", "Declared capacity") : l('Công suất do hãng báo cáo', 'Vendor-reported capacity');
      const cells = {
        plant: () => div('plant-portfolio-identity', plantMedia(ui, site, true),
          div('plant-portfolio-copy', name,
            div('row plant-portfolio-badges', plantOperatingBadge(site.id), plantStatus(site.id)),
            location, capacity)),
        pv: () => plantReading(site.id, report => Number.isFinite(report.power?.pv_w) ? report.power.pv_w / 1000 : null, true),
        generation: () => plantReading(site.id, report => {
          const period = report.periods?.today, day = reportCalendarDay(report);
          return day && period?.start_date === day && period.end_date === day ? period.generation_kwh : null;
        }),
        vendor: () => site.vendor || '—',
        customer: () => site.customer || '—',
        equipment: () => number(deviceCount, 0),
        actions: () => btn(l('Chia sẻ','Share'), () => openPlantSharing(ui, site), 'plant-share-action'),
      };
      return visibleColumns.map(({id}) => cells[id]());
    }
    function plantReading(id, selectValue, power = false) {
      const render = node => {
        if (power) {
          const report = powerReports.get(id), last = lastVendorMeasurement(report);
          const receiptOnly = vendorClockState(report) === 'UNAVAILABLE' && vendorReceiptFresh(report);
          const value = last || vendorMeasurementFresh(report) || receiptOnly ? selectValue(report) : null;
          node.textContent = Number.isFinite(value) ? number(value, 3) : '—';
          return;
        }
        const report = reports.get(id);
        node.configure(report, fresh => {
          const value = fresh ? selectValue(report) : null;
          node.textContent = Number.isFinite(value) ? number(value, 3) : '—';
        });
      };
      const node = power ? e('span', '', 'plant-portfolio-reading')
        : receiptView(null, () => {}, 'plant-portfolio-reading');
      if (!readingNodes.has(id)) readingNodes.set(id, []);
      readingNodes.get(id).push(() => render(node));
      render(node);
      return node;
    }
    function plantStatus(id) {
      const {label, tone, title} = powerBadges.get(id);
      const node = badge(label, tone);
      node.title = title;
      node.classList.add('plant-portfolio-status');
      statusNodes.set(id, node);
      return node;
    }
    function plantOperatingBadge(id) {
      const nativeState = operatingState(id);
      const node = badge(operatingLabels.get(nativeState) || '—',
        nativeState === 'WORKING' ? 'good' : nativeState === 'OFFLINE' ? 'bad' : 'gray');
      node.title = operatingLabel;
      node.hidden = !nativeState;
      operatingNodes.set(id,node);
      return node;
    }
    function refreshOperatingStates() {
      const observations = entries.map(({site}) => reports.get(site.id)?.operating_status).filter(Boolean);
      if (!observations.length && document.activeElement === operating) query.focus();
      operating.hidden = !observations.length;
      if (operating.hidden) operating.value = '';
      const earliest = observations.filter(item => vendorReceiptFresh(item))
        .reduce((first, item) => !first ||
          Date.parse(item.receipt_valid_until) < Date.parse(first.receipt_valid_until) ? item : first, null);
      operatingClock.configure(earliest, fresh => {
        if (earliest && !fresh) {
          refreshOperatingStates();
          updateFromSnapshot();
        }
      });
    }
    function refreshPowerStates() {
      powerStates.clear();
      powerReports.clear();
      powerBadges.clear();
      powerExpiry = Infinity;
      const now = Date.now();
      for (const {site} of entries) {
        const report = stationPowerReport(reports.get(site.id), site.vendor_power_report, 'pv_w', now);
        powerReports.set(site.id, report);
        const hasPv = Number.isFinite(report?.power?.pv_w);
        const status = plantPowerStatus(report, 'pv_w', now);
        const current = status === 'current';
        const last = hasPv ? lastVendorMeasurement(report, now) : null;
        const receiptOnly = hasPv && vendorClockState(report, now) === 'UNAVAILABLE' && vendorReceiptFresh(report, now);
        powerStates.set(site.id, status);
        const label = last ? l('Số đo gần nhất', 'Last power reading')
          : receiptOnly ? l('Hãng đã trả số', 'Vendor reading received') : powerLabels.get(status);
        const title = current || last
          ? (report.power_origin === 'INVERTER_TREND' ? l('Mẫu biểu đồ hãng ', 'Vendor chart sample ')
            : l('Thời điểm đo ', 'Measured at ')) + date(last || report.source_timestamp)
          : receiptOnly ? l('Chưa xác minh được giờ đo', 'Measurement time unverified') : '';
        powerBadges.set(site.id, {label, title, tone: current ? 'good' : last || receiptOnly ? 'warn' : 'gray'});
        if (current) powerExpiry = Math.min(powerExpiry, Date.parse(report.receipt_valid_until), Date.parse(report.measurement_valid_until));
        else if (last) powerExpiry = Math.min(powerExpiry, Date.parse(report.display_valid_until));
        else if (receiptOnly) powerExpiry = Math.min(powerExpiry, Date.parse(report.receipt_valid_until));
      }
    }
    function matchingPlants() {
      const term = query.value.trim().toLocaleLowerCase();
      const candidates = entries.filter(({site, search}) =>
        (!vendor.value || site.vendor === vendor.value) &&
        (!operating.value || operatingState(site.id) === operating.value) && search.includes(term));
      const visible = statusFilter.apply(candidates);
      const label = number(visible.length, 0) + " / " + number(entries.length, 0) + " " + l("nhà máy", "plants");
      if (count.textContent !== label) count.textContent = label;
      const filtered = !!(term || vendor.value || operating.value || statusFilter.selected !== 'all');
      if (!filtered && document.activeElement === clear) query.focus();
      clear.hidden = !filtered;
      const now = Date.now();
      return ordering.order(visible, (entry, key) => {
        if (key === 'plant') return entry.site.name || entry.site.id;
        if (key === 'vendor') return entry.site.vendor?.trim() || null;
        if (key === 'pv') return currentPv(powerReports.get(entry.site.id), now);
        return key === 'capacity' ? entry.capacity : entry.deviceCount;
      }, (a, b) => ordering.compareText(a.site.name || a.site.id, b.site.name || b.site.id) ||
        a.site.id.localeCompare(b.site.id));
    }
    function saveDirectory() {
      state.plantDirectory = {site: scope, user, query: query.value, vendor: vendor.value,
        grouping: grouping.value, status: statusFilter.selected, operating: operating.value, sort: ordering.control.value};
    }
    function update(visible = matchingPlants()) {
      shownEntries = visible;
      saveDirectory();
      readingNodes.clear();
      statusNodes.clear();
      operatingNodes.clear();
      const visibleColumns = tableColumns();
      const headers = visibleColumns.map(column => column.label);
      const grouped = grouping.value === "vendor";
      const groups = new Map();
      for (const entry of visible) {
        const key = grouped ? entry.site.vendor?.trim() || "" : "";
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key).push(entry);
      }
      const ordered = [...groups];
      if (grouped && ordering.key !== 'vendor') {
        ordered.sort(([a], [b]) => ordering.compareText(a, b));
      }
      const displayed = ordered.flatMap(([, plants]) => plants);
      const listing = wideTable(table(headers, displayed.map(entry => plantRow(entry, visibleColumns)), {responsiveRecords: true}),
        l("Danh sách nhà máy", "Plant portfolio"));
      const element = listing.querySelector("table");
      element.setAttribute("aria-label", l("Danh sách nhà máy", "Plant portfolio"));
      element.querySelectorAll("thead th").forEach((cell, index) => {
        cell.dataset.column = visibleColumns[index].id;
        if (visibleColumns[index].reading || visibleColumns[index].numeric) cell.classList.add('numeric-cell');
        ordering.header(cell, visibleColumns[index]);
      });
      const rows = [...element.querySelectorAll("tbody > tr")];
      displayed.forEach(({ site }, index) => {
        const row = rows[index];
        row.classList.add("plant-portfolio-row");
        row.dataset.siteId = site.id;
        [...row.children].forEach((cell, column) => {
          cell.dataset.column = visibleColumns[column].id;
          if (visibleColumns[column].reading || visibleColumns[column].numeric) cell.classList.add('numeric-cell');
        });
      });
      if (grouped) {
        let index = 0;
        for (const [key, plants] of ordered) {
          const heading = e("tr", "", "plant-portfolio-group");
          const label = e("th", (key || l("Chưa khai báo hãng", "Vendor not recorded")) + " · " +
            number(plants.length, 0) + " " + l("nhà máy", "plants"));
          label.colSpan = headers.length;
          heading.append(label);
          rows[index].before(heading);
          index += plants.length;
        }
      }
      if (!displayed.length) {
        element.querySelector(".table-empty").replaceChildren(e("span", entries.length
          ? l("Không có nhà máy phù hợp. Thử đổi bộ lọc hoặc từ khóa.", "No matching plants. Try another filter or search.")
          : canManagePlants
            ? l("Chưa có nhà máy. Kết nối tài khoản hãng hoặc thêm nhà máy.", "No plants yet. Connect a vendor account or add a plant.")
            : l("Chưa có nhà máy. Hãy kết nối tài khoản hãng.", "No plants yet. Connect a vendor account.")));
      }
      const focusedSort = results.contains(document.activeElement) && document.activeElement.dataset.assetSort;
      replaceKeepingTablePosition(results, listing);
      if (focusedSort) results.querySelector('[data-asset-sort="' + focusedSort + '"]')?.focus({preventScroll:true});
    }
    function updateFromSnapshot(rebuild = false) {
      const visible = matchingPlants();
      if (rebuild || visible.length !== shownEntries.length ||
          visible.some((entry, index) => entry.identity !== shownEntries[index].identity)) {
        const focusInList = results.contains(document.activeElement);
        update(visible);
        if (focusInList && !results.contains(document.activeElement)) statusFilter.focus();
        return;
      }
      saveDirectory();
      for (const {site} of visible) {
        const node = statusNodes.get(site.id);
        const power = powerBadges.get(site.id);
        if (node && (node.textContent !== power.label || node.title !== power.title)) {
          node.replaceWith(plantStatus(site.id));
        }
        const operatingBadge = operatingNodes.get(site.id);
        const stateLabel = operatingLabels.get(operatingState(site.id));
        if (operatingBadge && (operatingBadge.hidden !== !stateLabel || (stateLabel && operatingBadge.textContent !== stateLabel))) {
          operatingBadge.replaceWith(plantOperatingBadge(site.id));
        }
        readingNodes.get(site.id)?.forEach(render => render());
      }
    }
    query.oninput = () => update();
    vendor.onchange = operating.onchange = () => update();
    grouping.onchange = () => update();
    refreshPowerStates();
    refreshOperatingStates();
    update();
    const filterPanel = div('directory-filter-panel',
      div('plant-portfolio-toolbar', query, vendor, operating),
      div('directory-results-toolbar',
        div('row-wrap directory-query-state', statusFilter.root, count, clear),
        div('row-wrap directory-display-options', sortField, groupingField, picker.root)));
    filterPanel.setAttribute('role', 'search');
    filterPanel.setAttribute('aria-label', l('Lọc danh sách nhà máy', 'Filter plant directory'));
    const portfolio = card(l("Danh sách nhà máy", "Plant portfolio"),
      actions, filterPanel, results, powerClock, operatingClock);
    portfolio.classList.add('workspace-list', 'plant-portfolio', 'stack', 'gap-sm');
    container.append(portfolio);
    const siteIds = plantList.map(site => site.id);
    attachSystemReadingRefresh(ui, portfolio, {
      siteIds, discoverPlants: !scope, topics: ['telemetry', 'plants', 'devices', 'collection'],
      load: ui.readFleet || (() => api('/fleet')),
      apply: next => {
        if (!Array.isArray(next?.sites) || !Array.isArray(next?.devices)) throw new Error('invalid_plant_snapshot');
        const plants = next.sites.filter(site => !scope || scope === site.id);
        const names = vendorNames(plants);
        const previousVendor = vendor.value;
        if (JSON.stringify([...vendor.options].slice(1).map(option => option.value)) !== JSON.stringify(names)) {
          vendor.replaceChildren(...select([['', l('Tất cả hãng', 'All vendors')], ...names.map(name => [name, name])]).children);
          vendor.value = names.includes(previousVendor) ? previousVendor : '';
        }
        if (!names.length && document.activeElement === grouping) query.focus();
        groupingField.hidden = !names.length;
        if (groupingField.hidden) grouping.value = '';
        siteIds.splice(0, siteIds.length, ...plants.map(site => site.id));
        const inventoryChanged = !inventoryKnown;
        inventoryKnown = true;
        entries = directoryEntries(plants, next.devices);
        reports.clear();
        for (const {site} of entries) reports.set(site.id, site.vendor_report);
        refreshPowerStates();
        refreshOperatingStates();
        const columnsChanged = !readingsShown && entries.some(({site}) => site.vendor_report || site.vendor_power_report);
        if (columnsChanged) {
          readingsShown = true;
          picker.setColumns(availableOptions());
        }
        updateFromSnapshot(columnsChanged || inventoryChanged);
      },
    });

  // SUB-TAB 2: CUSTOMERS & OWNERSHIP
  } else if (currentTab === "customers") {
    const custMap = new Map();
    plantList.forEach((s) => {
      const cName = s.customer || l("Chưa khai báo chủ sở hữu", "Owner not recorded");
      if (!custMap.has(cName)) {
        custMap.set(cName, { name: cName, plants: [], totalKwp: 0 });
      }
      const item = custMap.get(cName);
      item.plants.push(s);
      item.totalKwp = item.totalKwp == null || s.capacity_kwp == null ? null : item.totalKwp + s.capacity_kwp;
    });

    const custList = Array.from(custMap.values());

    const custCard = card(
      l("Danh mục Khách hàng & Chủ đầu tư sở hữu trạm", "Customers & Plant Ownership Portfolio"),
      div("row",
        div("overview-kpis",
          div("fact", e("span", l("Khách hàng đã khai báo:", "Recorded customers:")), e("b", `${new Set(plantList.map(s=>s.customer).filter(Boolean)).size}`)),
          div("fact", e("span", l("Tổng công suất quản lý:", "Total Managed Capacity:")), e("b", plantList.some(p=>p.capacity_kwp==null) ? '—' : `${number(plantList.reduce((acc, p) => acc + p.capacity_kwp, 0))} kWp`))
        ),
        btn(l("+ Thêm Khách hàng mới", "+ Add New Customer"), () => {
          openPlantWizard(ui, () => ui.refresh());
        }, "primary")
      ),
      table(
        [l("Khách hàng / Doanh nghiệp", "Customer / Company"), l("Số lượng trạm", "Plants Count"), l("Tổng công suất (kWp)", "Total Capacity"), l("Người liên hệ", "Contact Person"), l("Số điện thoại / Email", "Phone / Email"), l("Thao tác", "Action")],
        custList.map((c) => [
          e("b", c.name),
          badge(`${c.plants.length} ${l("nhà máy", "plants")}`),
          c.totalKwp==null?'—':`${number(c.totalKwp)} kWp`,
          "—",
          "—",
          btn(l("Xem các trạm →", "View Plants →"), () => {
            state.plantsTab = "portfolio";
            ui.render();
          }, "link")
        ])
      )
    );
    container.append(custCard);

  // SUB-TAB 3: REGIONS & CLUSTERS
  } else if (currentTab === "regions") {
    container.append(e("p", l("Đang tải dữ liệu phân vùng và cụm trạm…", "Loading regions and cluster data…"), "small muted"));
    try {
      const regData = await api("/fleet/regions-summary");
      const quantity=(value,unit)=>value==null?'—':number(value)+' '+unit;
      const regGrid = div('grid three region-summary',...[
        ['north',l('Miền Bắc','North')],['central',l('Miền Trung','Central')],['south',l('Miền Nam','South')]
      ].map(([key,label])=>{
        const region=regData.regions[key]||{};
        return card(label,
          div('row',icon('map'),e('strong',String(region.plants_count??'—')),e('span',l('nhà máy','plants'))),
          div('fact',e('span',l('Công suất đã khai báo','Declared capacity')),e('b',quantity(region.total_kwp,'kWp'))),
          div('fact',e('span',l('Sản lượng hôm nay','Generation today')),e('b',quantity(region.today_kwh,'kWh'))),
          div('fact',e('span',l('Tỷ lệ có kết nối','Online ratio')),e('b',quantity(region.online_pct,'%'))));
      }));

      container.replaceChildren(
        subnav,
        card(
          l("Phân bố nhà máy theo vùng địa lý toàn quốc", "Nationwide Regional Plant Distribution"),
          e('p',l('Các trạm chưa khai báo khu vực không được tự gán vào miền. Dấu — là chưa đủ dữ liệu.','Plants without a recorded region are not assigned automatically. A dash means insufficient data.')),
          regGrid,
          btn(l('Xem danh mục nhà máy','View plant directory'),()=>{state.plantsTab='portfolio';ui.render();},'link')
        )
      );
    } catch (err) {
      container.replaceChildren(subnav, e("p", `${l("Lỗi:", "Error:")} ${err.message}`, "small bad"));
    }

  // SUB-TAB 4: ONBOARDING WIZARD INLINE
  } else if (currentTab === "onboarding") {
    const wizardCard = card(
      l("Thêm nhà máy từng bước", "Add a plant step by step"),
      div("row",
        e("p", l(
          "Tạo hồ sơ với tên, vị trí và thông số bạn biết. Có thể để trống thông tin chưa rõ và bổ sung sau. Bước này chưa kết nối hay điều khiển thiết bị.",
          "Create a record with the name, location and specifications you know. Leave unknown information blank and add it later. This does not connect or control equipment."
        ), "small muted"),
        btn(l("Bắt đầu thêm nhà máy", "Start adding a plant"), () => openPlantWizard(ui, () => {
          state.plantsTab = "portfolio";
          ui.refresh();
        }), "primary")
      )
    );
    container.append(wizardCard);

  // SUB-TAB 5: BENCHMARKING
  } else if (currentTab === "benchmarking") {
    const prefs = state.plantBenchmark ||= { period: "today", start: "", end: "" };
    const period = select([
      ["today", l("Hôm nay", "Today")], ["week", l("Tuần này", "This week")],
      ["month", l("Tháng này", "This month")], ["year", l("Năm nay", "This year")],
      ["custom", l("Khoảng ngày", "Date range")],
    ], prefs.period);
    const start = ui.input("date"), end = ui.input("date");
    start.value = prefs.start; end.value = prefs.end;
    const dateRange = div("benchmark-date-range",
      ui.field(l("Từ ngày", "Start date"), start), ui.field(l("Đến ngày", "End date"), end));
    dateRange.hidden = period.value !== "custom";
    const form = e("form", "", "benchmark-controls");
    form.append(ui.field(l("Kỳ so sánh", "Comparison period"), period), dateRange);
    const message = e("p", "", "small muted benchmark-status");
    message.setAttribute("role", "status");
    const results = div("stack benchmark-results");
    container.append(form, message, results);

    const epoch = state.epoch;
    const regionalDay = new Intl.DateTimeFormat(undefined, {dateStyle: "short", timeZone: "UTC"});
    const dayLabel = day => regionalDay.format(new Date(day + "T00:00:00Z"));
    const quantity = (value, unit) => Number.isFinite(value) ? `${number(value)} ${unit}` : "—";
    const fact = (label, value) => div("fact", e("span", label), e("b", value));
    const capacitySources = {
      DECLARED: l("Theo hồ sơ nhà máy", "Plant profile"),
      VENDOR_REPORTED: l("Do hãng báo cáo", "Vendor reported"),
    };
    const renderBench = (bench, selected) => {
      const plants = bench.plants ?? [];
      const reading = (value, unit, ...details) => {
        const label = quantity(value, unit);
        const hints = details.filter(Boolean);
        return hints.length ? div("stack gap-none", e("b", label),
          ...hints.map(hint => e("small", hint, "muted"))) : label;
      };
      const coverageCount = key => {
        const count = bench.coverage?.[key];
        return Number.isFinite(count) && Number.isFinite(bench.total_plants)
          ? `${number(count, 0)} / ${number(bench.total_plants, 0)}` : "—";
      };
      const daily = selected === "today";
      const kpis = div("overview-kpis",
        fact(l("Nhà máy có công suất PV", "Plants with PV capacity"), coverageCount("with_capacity")),
        fact(daily ? l("Nhà máy có sản lượng ngày", "Plants with daily yield") :
          l("Nhà máy có số liệu đủ kỳ", "Plants with complete periods"),
          coverageCount(daily ? "with_daily_yield" : "with_full_period")),
        fact(l("Nhà máy có sản lượng riêng", "Plants with specific yield"), coverageCount("with_specific_yield")),
        fact(l("Sản lượng riêng trung bình", "Fleet average specific yield"), quantity(bench.fleet_avg_specific_yield, "kWh/kWp")),
      );
      const allZero = bench.coverage?.with_specific_yield > 0 &&
        plants.every(plant => (plant.specific_yield_kwh_per_kwp ?? 0) === 0);
      const chart = allZero ? e("p", l("Các nhà máy đủ số liệu đều ghi nhận 0 kWh/kWp.",
        "All plants with sufficient data reported 0 kWh/kWp."), "small muted") :
        renderBenchmarkingSvg(plants) ??
        e("p", l("Chưa có nhà máy đủ số liệu để so sánh sản lượng riêng.",
          "No plants have enough data to compare specific yield."), "small muted");

      const ranges = new Set(plants.filter(plant => plant.period_start && plant.period_end).map(plant =>
        plant.period_start === plant.period_end ? dayLabel(plant.period_start) :
          dayLabel(plant.period_start) + " – " + dayLabel(plant.period_end)));
      const notes = [
        ranges.size === 1 ? [...ranges][0] : ranges.size ? l("Theo lịch từng nhà máy", "By each plant’s calendar") : "",
        plants.some(plant => plant.period_in_progress) ? l("Ngày cuối đang diễn ra", "Last day in progress") : "",
      ].filter(Boolean).join(" · ");
      const sourceLabel = plant => ({
        VENDOR_REPORTED: daily ? l("Báo cáo ngày từ hãng", "Vendor daily report") :
          l("Báo cáo kỳ từ hãng", "Vendor period report"),
        DAILY_BUCKETS: l("Cộng số liệu ngày từ hãng", "Sum of vendor daily readings"),
      })[plant.yield_source];
      const days = plant => Number.isInteger(plant.observed_days) && Number.isInteger(plant.requested_days) &&
        (!daily || plant.observed_days === 0)
        ? l("Có số liệu ", "Data for ") + number(plant.observed_days, 0) + " / " +
          number(plant.requested_days, 0) + l(" ngày", " days") : "";
      const comparisonTable = card(
        l("So sánh dữ liệu các nhà máy", "Plant Data Comparison"),
        table(
          [l("Nhà máy", "Plant"), l("Công suất PV", "PV capacity"),
            daily ? l("Sản lượng ngày", "Daily yield") : l("Sản lượng trong kỳ", "Period generation"),
            l("Sản lượng riêng", "Specific yield")],
          plants.map(plant => [
            btn(plant.name, async () => {
              state.site = plant.id;
              state.tab = "overview";
              await go("overview");
            }, "link"),
            reading(plant.capacity_kwp, "kWp", capacitySources[plant.capacity_source]),
            reading(plant.period_yield_kwh ?? (daily ? plant.today_yield_kwh : null), "kWh", days(plant), sourceLabel(plant),
              ranges.size > 1 && plant.period_start && plant.period_end ?
                dayLabel(plant.period_start) + (plant.period_end !== plant.period_start ? " – " + dayLabel(plant.period_end) : "") : ""),
            quantity(plant.specific_yield_kwh_per_kwp, "kWh/kWp"),
          ]), {responsiveRecords: true}),
        div("row between",
          e("span", l("Cần dữ liệu bức xạ tham chiếu để tính PR.", "Irradiance reference required for PR."), "small muted"),
          btn(l("Xem báo cáo PR", "View PR report"), async () => {
            state.page = "reports";
            state.section = "analytics";
            state.tab = "performance";
            await go("reports", "performance", "analytics");
          }, "secondary")));
      results.replaceChildren(notes ? e("p", notes, "small muted benchmark-period-note") : "",
        kpis, card(l("So sánh sản lượng riêng (kWh/kWp)", "Specific Yield Comparison (kWh/kWp)"), chart), comparisonTable);
    };
    let activeQuery;
    const isCurrent = query => query === activeQuery && state.epoch === epoch;
    function paint(query, bench) {
      const key = JSON.stringify([bench.coverage, bench.fleet_avg_specific_yield,
        (bench.plants ?? []).map(plant => [plant.id, plant.name, plant.capacity_kwp, plant.capacity_source,
          plant.period_yield_kwh, plant.today_yield_kwh, plant.yield_source, plant.specific_yield_kwh_per_kwp,
          plant.period_start, plant.period_end, plant.period_in_progress, plant.observed_days, plant.requested_days])]);
      if (query.rendered !== key) {
        renderBench(bench, query.selected);
        query.rendered = key;
      }
    }
    async function hydrate(query, bench) {
      if (!isCurrent(query)) return;
      paint(query, bench);
      const targets = (bench.plants ?? []).filter(plant => plant.history_request && !query.attempted.has(plant.id));
      if (!targets.length) return;
      results.setAttribute("aria-busy", "true");
      message.textContent = l("Đang bổ sung các ngày còn thiếu từ hãng…", "Checking missing days with vendors…");
      let index = 0, received = false, failed = false;
      async function fill() {
        while (isCurrent(query) && index < targets.length) {
          const plant = targets[index++];
          query.attempted.add(plant.id);
          try {
            const data = await api("/sites/" + encodeURIComponent(plant.id) + "/station-energy-period?monitoring=true",
              plant.history_request);
            received ||= !!data.daily_energy?.length;
          } catch {
            failed = true;
          }
        }
      }
      await Promise.all([fill(), fill()]);
      if (!isCurrent(query)) return;
      if (received) {
        const hydrated = await api(query.url);
        if (!isCurrent(query)) return;
        if (!results.contains(document.activeElement)) paint(query, hydrated);
      }
      message.textContent = failed
        ? l("Một số lượt đọc từ hãng chưa thành công. Độ phủ được ghi trong từng dòng.",
          "Some vendor reads could not complete. Coverage is shown per plant.") : "";
    }
    async function apply(query, bench) {
      query.busy = true;
      try {
        await hydrate(query, bench);
      } catch {
        if (isCurrent(query)) message.textContent = l("Không tải được số liệu so sánh.", "Could not load comparison data.");
      } finally {
        query.busy = false;
        if (isCurrent(query)) results.removeAttribute("aria-busy");
      }
    }
    async function load() {
      activeQuery = null;
      const selected = period.value;
      results.replaceChildren();
      results.removeAttribute("aria-busy");
      const params = new URLSearchParams({period: selected});
      if (selected === "custom") {
        if (!start.value || !end.value) {
          message.textContent = l("Chọn ngày bắt đầu và ngày kết thúc.", "Choose a start and end date.");
          return;
        }
        const span = (Date.parse(end.value) - Date.parse(start.value)) / 86400000;
        if (span < 0 || span >= 366) {
          message.textContent = l("Chọn khoảng hợp lệ dài tối đa 366 ngày.", "Choose a valid range of up to 366 days.");
          return;
        }
        params.set("start_day", start.value); params.set("end_day", end.value);
      }
      const query = activeQuery = {url: "/fleet/plants-benchmarking?" + params, selected, attempted: new Set(), busy: true};
      results.setAttribute("aria-busy", "true");
      message.textContent = l("Đang tải số liệu so sánh…", "Loading comparison data…");
      try {
        const bench = await api(query.url);
        if (!isCurrent(query)) return;
        message.textContent = "";
        await apply(query, bench);
      } catch {
        query.busy = false;
        if (!isCurrent(query)) return;
        message.textContent = l("Không tải được số liệu so sánh.", "Could not load comparison data.");
        results.removeAttribute("aria-busy");
      }
    }
    const update = () => {
      Object.assign(prefs, {period: period.value, start: start.value, end: end.value});
      dateRange.hidden = period.value !== "custom";
      void load();
    };
    form.onsubmit = event => { event.preventDefault(); update(); };
    period.onchange = start.onchange = end.onchange = update;
    attachSystemReadingRefresh(ui, container, {
      siteIds: (state.fleet.sites ?? []).map(plant => plant.id),
      topics: ["plants", "telemetry", "collection"], discoverPlants: true,
      load: async () => {
        const query = activeQuery;
        if (!query || query.busy || results.contains(document.activeElement)) return null;
        return {query, bench: await api(query.url)};
      },
      apply: next => {
        if (next && isCurrent(next.query) && !next.query.busy && !results.contains(document.activeElement)) {
          void apply(next.query, next.bench);
        }
      },
    });
    void load();

  }

  return container;
}
