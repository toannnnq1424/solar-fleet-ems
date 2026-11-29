import { l, date, number } from './i18n.js';
import { deviceReportPanel } from './device-report.js';
import { nativeReadingsPanel } from './native-readings.js';
import { requestLatestReadings, refreshReadingMessage } from './reading-refresh.js';
import { expandedPanel } from './panel-expand.js';
import {readingAccessRevoked, readingEventApplies} from './vendor-live-panel.js';
import { vendorReceiptFresh } from './vendor-freshness.js';

// Automatic refresh reads local snapshots only; the explicit vendor-read button
// uses the shared cadence/budget guard. Never refresh control forms.
// Shared by the device dialog and the monitoring workspace.
export function deviceLiveMonitor(ui, initial, id, options = {}) {
  const {div, e, p, btn, api} = ui;
  let info = initial, related = options.initial, busy = false, stopped = false, mounted = false, timer;
  let revision = 0, recoveryPending = false, recoveryTimer, livePending = false;
  const status = p('', 'field-help');
  status.setAttribute('role', 'status');
  const cadenceText = p('', 'field-help');
  const cadenceDetail = document.createElement('details');
  cadenceDetail.className = 'energy-source-detail device-refresh-detail';
  const cadenceTitle = document.createElement('summary');
  cadenceTitle.textContent = l('Chu kỳ cập nhật', 'Update cadence');
  cadenceDetail.append(cadenceTitle, cadenceText);
  const content = div('stack');
  const summary = div('device-monitor-summary');
  const vendorChart = options.chart || null;
  const mutableNodes = selector => [...summary.querySelectorAll(selector), ...content.querySelectorAll(selector)];
  const containsMutable = node => summary.contains(node) || content.contains(node);
  const navigate = (selector) => {
    const target = root.querySelector(selector) || root.parentElement?.querySelector(selector);
    if (!target) return;
    for (let parent = target; parent && parent !== root; parent = parent.parentElement) {
      if (parent.tagName === 'DETAILS') parent.open = true;
    }
    target.tabIndex = -1;
    target.scrollIntoView({block: 'start', behavior: 'auto'});
    target.focus({preventScroll: true});
  };
  const navActions = [
    [l('Tổng quan thiết bị', 'Device summary'), '.device-report-panel'],
    [l('Biểu đồ hãng', 'Vendor charts'), '.device-vendor-chart-panel'],
    [l('Thông số hãng', 'Vendor parameters'), '.native-readings'],
    [l('Biểu đồ & chẩn đoán', 'Charts & diagnostics'), '.device-live-details'],
  ];
  navActions.push([l('Số đo tại trạm', 'On-site readings'), '.device-local-model-readings']);
  const localReadings = div('device-local-model-readings');
  function renderLocalReadings() {
    const rows = info.local_model_readings || [];
    const profile = info.local_model_profile;
    localReadings.hidden = shortcuts[4].hidden = !rows.length && !profile;
    localReadings.replaceChildren();
    if (!rows.length) {
      if (!profile) return;
      const prepare = ui.go && ui.state ? btn(l('Mở hồ sơ đọc tại trạm', 'Open on-site read profile'), () => {
        ui.state.selectedInspectorDevice = id;
        ui.state.modelLibraryTarget = {deviceId: id, profileId: profile};
        ui.closeDialog?.();
        return ui.go('devices', 'inspector');
      }, 'secondary') : null;
      localReadings.append(ui.card(l('Số đo tại trạm', 'On-site readings'),
        p(info.local_model_agent_bound === false
          ? l('Thiết bị này chưa được gán cho Local Agent nào đang bật.',
            'This equipment is not assigned to an enabled Local Agent.')
          : l('Đang chờ bản đọc đầu tiên từ Local Agent của thiết bị.',
            'Waiting for the first reading from the equipment’s Local Agent.'), 'muted'), prepare));
      return;
    }
    const columns = [l('Thông số toàn hệ thống', 'System parameter'), l('Giá trị', 'Value'),
      l('Bộ thu thập', 'Collector'), l('Giờ đọc tại trạm', 'On-site read time')];
    function localReadingValue(row) {
      if (row.field_id === 'grid_connection') return row.value === 1 ? l('Hòa lưới', 'On-grid') : l('Tách lưới', 'Off-grid');
      if (row.field_id === 'control_mode') return row.value === 1 ? l('Điều khiển từ xa', 'Remote control') : l('Điều khiển tại chỗ', 'Local control');
      if (row.field_id === 'ess_reactive_power') {
        return div('stack gap-none', e('span', number(row.value, 3)), e('small',
          l('Cần đối chiếu đơn vị với GoodWe', 'Unit pending confirmation from GoodWe'), 'muted'));
      }
      return number(row.value, 3) + (row.unit ? ' ' + row.unit : '');
    }
    localReadings.append(ui.card(l('Số liệu tại trạm qua SEC3000C', 'SEC3000C on-site readings'),
      ui.table(columns, rows.map(row => [
        l(row.name_vi || row.name, row.name), localReadingValue(row),
        row.agent_id,
        div('stack gap-none', e('span', date(row.observed_at)),
          row.stale ? e('small', l('Bản đọc đã cũ', 'Stale reading'), 'muted') : null),
      ]))));
  }
  const shortcuts = navActions.map(([label, selector]) => btn(label, () => navigate(selector), 'link'));
  shortcuts[1].hidden = !vendorChart;
  const navigation = div('device-monitor-navigation', ...shortcuts);
  navigation.setAttribute('role', 'group');
  navigation.setAttribute('aria-label', l('Vùng giám sát thiết bị', 'Device monitoring sections'));
  const refreshButton = btn(l('Lấy bản nhận mới nhất', 'Load latest receipt'), () => update());
  const resultMessage = p('', 'field-help');
  resultMessage.setAttribute('role', 'status');
  const fetchButton = initial.can_refresh ? btn(l('Lấy số liệu mới nhất', 'Fetch latest readings'), async () => {
    fetchButton.disabled = true;
    try {
      const result = await requestLatestReadings(api, {device_id: id});
      await update();
      if (root.isConnected) resultMessage.textContent = refreshReadingMessage(result);
    } catch {
      if (root.isConnected) resultMessage.textContent = l('Chưa đọc được số liệu mới. Kiểm tra quyền và kết nối.', 'Could not fetch new readings. Check permissions and connection.');
    } finally { fetchButton.disabled = false; }
  }, 'primary') : null;
  const root = div('stack device-live-monitor',
    div('device-live-toolbar', div('device-live-status', status, cadenceDetail), div('row device-live-actions', refreshButton, fetchButton)), resultMessage, navigation,
    summary, vendorChart, localReadings, content);
  function ageLabel() {
    const stamp = Date.parse(info.latest?.received_at);
    const age = Number.isFinite(stamp) ? Math.max(0, Math.floor((Date.now() - stamp) / 1000)) : null;
    const cadence = info.latest?.collection_interval_seconds;
    status.textContent = vendorReceiptFresh(info.collection_receipt) && !info.collection_receipt.has_values ?
      l('Hãng đã phản hồi. Bản nhận chưa có giá trị đo.', 'Vendor responded. The receipt contains no readings.') :
      age == null ? (info.inventory_observation?.source === 'VENDOR_INVENTORY'
        ? l('Có thông tin danh mục hãng. Chưa nhận số đo riêng.', 'Vendor inventory available. No device readings received.')
        : l('Chưa có bản nhận.', 'No receipt yet.')) :
      l('Bản nhận cách đây ', 'Receipt age: ') + age + l(' giây.', ' seconds.');
    cadenceText.textContent = l('Tự cập nhật màn hình mỗi 15 giây.', 'Screen refreshes every 15 seconds.') + ' ' +
      (Number.isFinite(cadence) ? l('Chu kỳ lấy từ hãng: tối thiểu ', 'Vendor collection: at least ') +
        Math.ceil(cadence / 60) + l(' phút; có thể lâu hơn khi xoay vòng thiết bị hoặc lỗi kết nối. ', ' minutes; rotation or connection failures can take longer. ') : '') +
      l(' Không phải luồng đo tức thời từ biến tần.', ' Not a real-time inverter stream.');
  }
  function draw() {
    // Preserve read-only filters and calendar choice across receipt changes.
    const key = el => el.getAttribute('aria-label') ||
      document.getElementById(el.getAttribute('aria-labelledby'))?.textContent || el.name || el.type;
    const choices = new Map(mutableNodes('input,select').map(el =>
      [key(el), {value: el.value, checked: el.checked, option: el.selectedOptions?.[0]?.textContent}]));
    const disclosureKey = el => el.querySelector('summary')?.textContent?.replace(/\s*\(\d+\)$/, '');
    const disclosures = new Map(mutableNodes('details').map(el => [disclosureKey(el), el.open]));
    const toggles = new Set(mutableNodes('button[data-monitor-choice][aria-pressed="true"]')
      .map(el => el.dataset.monitorChoice));
    const report = deviceReportPanel({...ui,
      openEquipmentInfo: options.openInformation ? () => options.openInformation(info) : null},
    info.latest, {...info.device, name: options.name || info.device?.name},info.related_equipment);
    const inventory = info.inventory_observation;
    const inventoryCard = inventory?.source === 'VENDOR_INVENTORY' && inventory.source_timestamp ? ui.card(
      l('Danh mục bộ thu thập của hãng', 'Vendor collector inventory'),
      div('fact', e('span', l('Lần cập nhật phía hãng', 'Last vendor update')),
        e('strong', date(inventory.source_timestamp))),
      ...(typeof inventory.product_code === 'string' && inventory.product_code ? [div('fact',
        e('span', l('Mã sản phẩm hãng', 'Vendor product code')), e('strong', inventory.product_code))] : [])) : null;
    shortcuts[0].hidden = !report;
    shortcuts[3].hidden = !options.render;
    summary.replaceChildren(...[report, inventoryCard].filter(Boolean));
    summary.hidden = !report && !inventoryCard;
    renderLocalReadings();
    const diagnostics = document.createElement('details');
    diagnostics.className = 'energy-source-detail device-monitor-diagnostics';
    const diagnosticsTitle = document.createElement('summary');
    diagnosticsTitle.textContent = l('Biểu đồ & chẩn đoán', 'Charts & diagnostics');
    if (options.render) diagnostics.append(diagnosticsTitle, options.render(info, related));
    const parameters = document.createElement('details');
    parameters.className = 'energy-source-detail device-native-disclosure';
    const parametersTitle = document.createElement('summary');
    parametersTitle.textContent = l('Thông số hãng', 'Vendor parameters');
    parameters.append(parametersTitle, nativeReadingsPanel(ui, info.latest));
    content.replaceChildren(parameters, ...(options.render ? [diagnostics] : []));
    for (const el of mutableNodes('input,select')) {
      const previous = choices.get(key(el));
      if (!previous) continue;
      if (el.type === 'checkbox') el.checked = previous.checked;
      else if (el.tagName === 'SELECT') {
        // Channel options can be reordered as new history arrives: match the
        // displayed channel identity, not the previous numeric array index.
        const option = [...el.options].find(o => o.textContent === previous.option);
        if (option) el.value = option.value;
      } else el.value = previous.value;
      el.dispatchEvent(new Event(el.tagName === 'INPUT' && el.type !== 'checkbox' ? 'input' : 'change'));
    }
    for (const el of mutableNodes('details')) el.open = disclosures.get(disclosureKey(el)) ?? false;
    for (const el of mutableNodes('button[data-monitor-choice]')) {
      if (toggles.has(el.dataset.monitorChoice) && el.getAttribute('aria-pressed') !== 'true') el.click();
    }
    ageLabel();
  }
  async function update(liveUpdate = false) {
    if (stopped || busy || !root.isConnected || document.hidden) return;
    if (!liveUpdate && expandedPanel() && containsMutable(expandedPanel())) return;
    // Never steal focus while choosing a period or typing a native-field filter.
    if (!liveUpdate && containsMutable(document.activeElement) && (document.activeElement.matches('input,select,textarea') || document.activeElement.closest('.related-batteries'))) return;
    busy = true; refreshButton.disabled = true;
    recoveryPending = false;
    const requestRevision = revision;
    try {
      const [next, nextRelated] = await Promise.all([
        api('/devices/' + encodeURIComponent(id)), options.load ? options.load() : related,
      ]);
      if (stopped || !root.isConnected || document.hidden || requestRevision !== revision) return;
      // Focus/fullscreen may have changed while the local requests were pending.
      // Never tear down a reader's active interaction after an async response.
      const editing = containsMutable(document.activeElement) && (document.activeElement.matches('input,select,textarea') || document.activeElement.closest('.related-batteries'));
      const expanded = expandedPanel() && containsMutable(expandedPanel());
      if (!liveUpdate && (editing || expanded)) return;
      info = next;
      related = nextRelated;
      options.onSnapshot?.(info);
      if (editing || expanded) {
        summary.querySelector('.device-report-panel')?.updateData?.(info.latest, info.related_equipment || {});
        content.querySelector('.native-readings')?.updateData?.(info.latest);
        renderLocalReadings();
        ageLabel();
      } else draw();
    } catch (error) {
      if (!stopped && root.isConnected && requestRevision === revision) {
        // Do not retain private readings after a scope/session revocation.
        // A transient transport error must not erase the reader's filters.
        if (readingAccessRevoked(error)) {
          summary.replaceChildren(); content.replaceChildren(); vendorChart?.remove();
          localReadings.replaceChildren(); localReadings.hidden = shortcuts[4].hidden = true;
          options.onSnapshot?.(null);
        }
        resultMessage.textContent = '';
        status.textContent = l('Không lấy được dữ liệu mới. Kiểm tra phiên đăng nhập và kết nối SolarOne.',
          'Could not refresh. Check your session and SolarOne connection.');
      }
    } finally {
      busy = false; refreshButton.disabled = false;
      if (livePending && !stopped) {
        livePending = false; recoveryTimer = setTimeout(() => update(true), 0);
      } else if (recoveryPending && !stopped) recoveryTimer = setTimeout(update, 0);
    }
  }
  function tick() {
    if (stopped || !root.isConnected) return stop();
    // Local snapshot fallback must keep read-only values current even when
    // the stream is interrupted and a filter/period/battery link has focus.
    // update(true) preserves that interaction through the in-place path.
    update(true);
    timer = setTimeout(tick, 15000);
  }
  function stop() {
    stopped = true; clearTimeout(timer); clearTimeout(recoveryTimer); observer.disconnect();
    document.removeEventListener('panel-expansion-change', onExpansion);
    document.removeEventListener('visibilitychange', onVisibility);
    document.removeEventListener('solar-readings-ready', onReadings);
    root.removeEventListener('focusout', onFocusOut);
  }
  function recover() {
    recoveryPending = true;
    update();
  }
  function onVisibility() {
    ++revision;
    if (!document.hidden) recover();
  }
  function onReadings(event) {
    if (!readingEventApplies(event, info.device?.site_id)) return;
    ++revision;
    if (busy) livePending = true;
    else update(true);
  }
  function onFocusOut(event) {
    if (!containsMutable(event.target) || (!event.target.matches('input,select,textarea') && !event.target.closest('.related-batteries'))) return;
    // Wait until the browser has assigned the next focused element.
    clearTimeout(recoveryTimer);
    recoveryTimer = setTimeout(recover, 0);
  }
  let wasExpanded = false;
  function onExpansion() {
    const expanded = !!expandedPanel() && containsMutable(expandedPanel());
    const collapsed = wasExpanded && !expanded;
    if (expanded !== wasExpanded) ++revision;
    wasExpanded = expanded;
    if (collapsed) recover();
  }
  document.addEventListener('panel-expansion-change', onExpansion);
  document.addEventListener('visibilitychange', onVisibility);
  document.addEventListener('solar-readings-ready', onReadings);
  root.addEventListener('focusout', onFocusOut);
  const observer = new MutationObserver(() => {
    if (root.isConnected) mounted = true;
    else if (mounted) stop();
  });
  observer.observe(document.body, {childList: true, subtree: true});
  draw();
  timer = setTimeout(tick, 15000);
  return root;
}
