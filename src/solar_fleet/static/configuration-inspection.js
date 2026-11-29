import { date, l, number } from './i18n.js';
import { readingDetails } from './data-policy.js';
import { reportedModel, reportedName, reportedDeviceVersion, reportedFirmware } from './reported-identity.js';

const numericKinds = new Set(['charge_end_soc', 'charge_power', 'charge_soc_upper',
  'ongrid_soc_lower', 'offgrid_soc_lower']);

// Shared read-only presentation: a menu is not permission and cache is not readback.
export function configurationInspection(ui, deviceId, initialScope = 'battery', onInformation = null, device = null, {autoRead = false, fixedScope = false} = {}) {
  const {div, e, p, btn, table, api} = ui;
  const root = div('stack configuration-inspection');
  const output = div('stack');
  output.setAttribute('aria-live', 'polite');
  let diagnostics;
  function prepareOutput() {
    output.replaceChildren();
    diagnostics = readingDetails(ui, p(l(
      'Danh mục hãng không xác nhận quyền ghi. Giá trị lưu đệm không xác nhận cấu hình hiện tại trên thiết bị; không dùng để nghiệm thu lệnh.',
      'A vendor catalogue does not confirm write access. Cached values do not confirm current device settings or command success.'), 'muted'));
    diagnostics.classList.add('settings-reading-help');
  }
  function finishOutput(result) {
    const source = result.source === 'CLOUD_SETTINGS' ? l('Cấu hình cloud', 'Cloud settings') :
      result.source === 'VENDOR_CACHE' ? l('Bản lưu gần nhất', 'Last saved values') :
      result.source === 'VENDOR_REQUEST' ? l('Đọc theo yêu cầu', 'Requested read') : l('Hãng báo cáo', 'Vendor reported');
    const meta = div('settings-result-meta', e('span', source, 'settings-source-chip'));
    if (result.received_at) meta.append(e('span', l('SolarOne nhận ', 'Received by SolarOne ') + date(result.received_at), 'muted'));
    output.prepend(meta);
    output.append(diagnostics);
  }
  const labels = {
    charge_start: ['Bắt đầu sạc ngay', 'Start immediate charging'],
    charge_stop: ['Dừng sạc ngay', 'Stop immediate charging'],
    charge_end_soc: ['SOC kết thúc sạc', 'End-of-charge SOC'],
    charge_power: ['Công suất sạc ngay', 'Immediate charging power'],
    charge_soc_upper: ['Giới hạn trên của SOC', 'SOC upper limit'],
    ongrid_soc_lower: ['Giới hạn dưới của SOC được kết nối lưới', 'On-grid SOC lower limit'],
    offgrid_soc_lower: ['Giới hạn dưới của SOC ngoại tuyến', 'Off-grid SOC lower limit'],
    other: ['Thông số khác của hãng', 'Other vendor parameter'],
  };
  const states = {
    cached: ['Lưu đệm · chưa xác minh tại thiết bị', 'Cached · not verified at device'],
    reported: ['Phản hồi yêu cầu đọc · chưa xác minh tại thiết bị', 'Read-request response · not verified at device'],
    action: ['Chỉ có trong danh mục · chưa gửi lệnh', 'Listed action · no command sent'],
    ambiguous: ['Không đọc: định danh tham số trùng', 'Not read: ambiguous parameter identity'],
    unavailable: ['Chưa có giá trị đọc được', 'No readable value'],
  };
  const shortStates = {
    cached: ['Đã lưu', 'Saved'], reported: ['Hãng báo cáo', 'Vendor reported'],
    action: ['Chưa khả dụng', 'Unavailable'], ambiguous: ['Chưa xác định', 'Unconfirmed'],
    unavailable: ['Chưa có dữ liệu', 'No data'],
  };
  const groupReasons = {
    selection_missing: ['Thiếu chỉ số chọn cấu hình; chưa đọc nhóm này.', 'Selection index missing; this group was not read.'],
    connection_unconfirmed: ['Hãng chưa xác nhận nhóm đang kết nối; chưa đọc cấu hình.', 'Connection not confirmed by vendor; settings were not read.'],
    request_rejected: ['Hãng từ chối yêu cầu đọc nhóm này. Chưa có giá trị được xác minh.', 'The vendor rejected this group read. No verified values are available.'],
    rate_limited: ['Đã chạm giới hạn đọc của hãng; dừng các nhóm còn lại.', 'Vendor rate limit reached; remaining group reads stopped.'],
    backoff: ['Kết nối đang tạm nghỉ; dừng các nhóm còn lại.', 'Connection is backing off; remaining group reads stopped.'],
    not_attempted: ['Chưa gửi yêu cầu đọc vì lượt này đã bị tạm dừng. Không tự thử lại.', 'Not requested because this inspection was paused. No automatic retry.'],
  };
  function rangeDescription(setting) {
    if (['charge_start', 'charge_stop'].includes(setting.kind)) return l('Không áp dụng', 'Not applicable');
    const intervals = setting.declared_range;
    if (!intervals?.length) return l('Chưa xác định', 'Unknown');
    const text = intervals.map(range => `${range.minimum_inclusive ? '[' : '('}${number(range.minimum)} – ${number(range.maximum)}${range.maximum_inclusive ? ']' : ')'}`).join(' ∪ ');
    const within = setting.value == null || intervals.some(range =>
      (range.minimum_inclusive ? setting.value >= range.minimum : setting.value > range.minimum) &&
      (range.maximum_inclusive ? setting.value <= range.maximum : setting.value < range.maximum));
    const dependency = setting.range_dependency === 'other_setting' ?
      l(' · Phụ thuộc thiết lập khác', ' · Depends on another setting') :
      setting.range_dependency === 'unknown' ? l(' · Giới hạn chưa đối chiếu', ' · Limits not cross-checked') : '';
    return text + (setting.unit ? ' ' + setting.unit : '') + dependency + (within ? '' :
      l(' · Giá trị trả về nằm ngoài khoảng khai báo', ' · Returned value is outside the declared range'));
  }
  let pending = false, viewRevision = 0, initialRead = false, retryTimer;
  const requiresRequest = value => value === 'requested' || value === 'requested-device';
  const visible = () => root.isConnected && !root.closest('[hidden],[inert]') &&
    [...root.getClientRects()].some(rect => rect.width > 0 && rect.height > 0);
  const readInitial = () => {
    if (!autoRead || initialRead || scope.disabled || !visible() || !scope.value || requiresRequest(scope.value)) return;
    initialRead = true;
    void readSettings(true);
  };
  const scope = e('select');
  scope.setAttribute('aria-label', l('Phạm vi cấu hình', 'Settings scope'));
  const parentOnly = device?.metadata?.configuration_on_parent === true;
  const scopes = [
    ['identity', 'Model & phiên bản thiết bị', 'Device model & versions'],
    ['battery', 'Pin · giá trị lưu đệm', 'Battery · cached values'],
    ['requested', 'Pin · yêu cầu đọc tham số', 'Battery · request parameter read'],
    ['inverter', 'Biến tần · danh mục cấu hình', 'Inverter · settings catalogue'],
    ['cloud-system', 'Hệ thống · cấu hình cloud', 'System · cloud settings'],
    ['cloud-battery', 'Pin · cấu hình cloud', 'Battery · cloud settings'],
    ['cloud-tou', 'Lịch theo giờ · cấu hình cloud', 'Time of use · cloud settings'],
    ['requested-device', 'Yêu cầu thiết bị đọc cấu hình', 'Request device settings'],
  ];
  const devicePath = '/devices/' + encodeURIComponent(deviceId);
  function setScopes(available) {
    scope.replaceChildren();
    for (const [value, vi, en] of scopes) {
      if (!available.includes(value)) continue;
      const option = e('option', l(vi, en)); option.value = value; scope.append(option);
    }
    if (available.includes(initialScope)) scope.value = initialScope;
  }
  if (!device) setScopes(scopes.slice(0, 4).map(([value]) => value));
  scope.addEventListener('change', () => {
    viewRevision++;
    clearTimeout(retryTimer);
    output.replaceChildren();
    if (autoRead && visible() && !requiresRequest(scope.value)) void readSettings(true);
  });
  async function readSettings(allowRetry = false) {
    if (pending || !root.isConnected) return;
    clearTimeout(retryTimer);
    pending = true;
    read.disabled = true;
    scope.disabled = true;
    root.setAttribute('aria-busy', 'true');
    output.replaceChildren(p(l('Đang đọc…', 'Reading…')));
    const revision = viewRevision, selectedScope = scope.value;
    try {
      const isCatalogue = selectedScope === 'inverter';
      const isInformation = selectedScope === 'identity';
      const requested = selectedScope === 'requested';
      const deviceRequest = selectedScope === 'requested-device';
      const cloudGroup = selectedScope.startsWith('cloud-') ? selectedScope.slice(6) : null;
      const path = deviceRequest ? '/configuration?group=device' :
        cloudGroup ? '/configuration?group=' + encodeURIComponent(cloudGroup) :
        isInformation ? '/information-inspection' : isCatalogue ? '/configuration-catalogue' :
          requested ? '/configuration-read' : '/configuration-inspection';
      const result = await api(devicePath + path, {});
      if (!root.isConnected || revision !== viewRevision || selectedScope !== scope.value) return;
      prepareOutput();
      if (deviceRequest || cloudGroup) {
        renderCloudSettings(result);
        if (deviceRequest) diagnostics.append(p(l(
          'Kết quả của yêu cầu đọc riêng. Hãng chưa cung cấp mốc đo tại thiết bị để xác minh cấu hình cho lệnh.',
          'Result of the separate read request. The vendor supplies no device measurement timestamp for command verification.')));
        finishOutput({...result, source: deviceRequest ? 'VENDOR_REQUEST' : 'CLOUD_SETTINGS'});
        return;
      }
      if (isInformation) {
        renderInformation(result);
        onInformation?.(result);
        finishOutput(result);
        return;
      }
      if (isCatalogue) {
        renderCatalogue(result);
        finishOutput(result);
        return;
      }
      if (result.available && result.source !== (requested ? 'VENDOR_REQUEST' : 'VENDOR_CACHE')) {
        throw new Error('invalid_read_source');
      }
      // Defense in depth: never display a number that contradicts its read state,
      // or arbitrary vendor text masquerading as a unit, even on stale clients.
      const settings = (result.sections || []).flatMap(section => section.settings || []);
      for (const setting of settings) {
        const numeric = numericKinds.has(setting.kind);
        const hasValue = setting.value != null;
        const observed = ['cached', 'reported'].includes(setting.state);
        if (hasValue !== observed || (hasValue && (!numeric || !Number.isFinite(setting.value))) ||
            (observed && setting.state !== (requested ? 'reported' : 'cached')) ||
            (setting.unit != null && (!numeric || !['%', 'W', 'kW', 'A', 'V'].includes(setting.unit))) ||
            (setting.state === 'action' && !['charge_start', 'charge_stop'].includes(setting.kind)) ||
            (setting.range_dependency != null && !['unknown', 'none', 'other_setting'].includes(setting.range_dependency))) {
          throw new Error('invalid_setting_observation');
        }
      }
      for (const state of new Set(settings.map(setting => setting.state))) {
        diagnostics.append(p(l(...(states[state] || states.unavailable)), 'muted'));
      }
      if (requested) diagnostics.append(p(l(
        'Đây là phản hồi từ yêu cầu đọc tham số riêng, không phải truy vấn lưu đệm. Chưa có bằng chứng thời điểm đo tại thiết bị; chưa dùng để xác minh lệnh.',
        'This response comes from a separate parameter-read request, not a cache query. Device measurement time is not established; it cannot verify commands.'), 'muted'));
      if (result.reason === 'battery_index_unavailable') {
        output.append(p(l('Hãng trả về nhóm pin nhưng thiếu chỉ số chọn cấu hình. SolarOne chưa đọc nhóm đó, không tự đoán chỉ số.',
          'The vendor returned battery groups without a settings selection index. SolarOne did not read those groups or invent an index.')));
      }
      if (result.reason === 'battery_connection_unavailable') {
        output.append(p(l('Một số nhóm pin chưa được hãng xác nhận đang kết nối nên chưa đọc cấu hình của các nhóm đó.',
          'Some battery groups are not confirmed connected by the vendor; their settings were not read.')));
      }
      if (!result.available && !result.sections?.length) {
        if (['battery_index_unavailable', 'battery_connection_unavailable'].includes(result.reason)) return;
        output.append(p(result.reason === 'adapter_feature_not_implemented'
          ? l('Kết nối này chưa triển khai đọc danh mục cấu hình.', 'This connection does not implement settings inspection.')
          : l('Không có danh mục cấu hình pin đọc được. Không suy ra thiết bị không hỗ trợ.',
            'No readable battery settings catalogue. This does not establish that the device lacks support.')));
        return;
      }
      diagnostics.append(p(l('Phạm vi: cấu hình pin chung. Không phải toàn bộ cấu hình biến tần.',
        'Scope: general battery settings, not all inverter settings.'), 'muted'));
      diagnostics.append(
        p(l('Khoảng khai báo lấy từ danh mục hãng, chưa phải giới hạn vận hành an toàn đã nghiệm thu. Dấu [ ] gồm giá trị biên; ( ) không gồm giá trị biên. Không tự sửa giá trị ngoài khoảng.',
          'Declared ranges come from the vendor catalogue, not commissioned safe operating limits. [ ] include endpoints; ( ) exclude them. Out-of-range values are not automatically corrected.'), 'muted'),
        p(l('Số nhóm là thứ tự trong phản hồi này, không phải tên hay số thứ tự pin vật lý.',
          'Group numbers are positions in this response, not physical battery names or identifiers.'), 'muted'));
      if (settings.some(setting => setting.range_dependency === 'other_setting')) diagnostics.append(p(l(
        'Một số khoảng còn phụ thuộc thiết lập khác trên thiết bị. Khoảng hiển thị chưa đủ để xác nhận giá trị có thể ghi.',
        'Some ranges also depend on other device settings. The displayed interval alone does not establish a writable value.'), 'muted settings-range-dependency'));
      const sections = result.sections || [];
      const completed = sections.filter(section => !section.state || section.state === 'read').length;
      diagnostics.append(p(l(`${completed}/${sections.length} nhóm đã đọc danh mục; ${sections.length - completed} nhóm chưa đọc được.`,
        `${completed}/${sections.length} group catalogues read; ${sections.length - completed} groups unavailable.`), 'settings-coverage'));
      const numeric = settings.filter(setting => numericKinds.has(setting.kind));
      const observed = numeric.filter(setting => setting.value != null).length;
      diagnostics.append(p(l(`${observed}/${numeric.length} tham số dạng số có giá trị trong các nhóm đã đọc (không tính nút thao tác).`,
        `${observed}/${numeric.length} numeric parameters have values in the groups read (excluding action buttons).`), 'settings-value-coverage'));
      if (result.received_at) diagnostics.append(p(l('SolarOne nhận phản hồi: ', 'Response received by SolarOne: ') +
        date(result.received_at) + l(' · Không phải thời điểm đo tại thiết bị.', ' · Not the device measurement time.'), 'muted settings-received-at'));
      for (const section of result.sections || []) {
        const block = div('stack settings-inspection-group');
        block.append(e('h3', l('Nhóm pin ', 'Battery group ') + section.number));
        output.append(block);
        if (section.state === 'unavailable') {
          block.append(p(l(...(Object.hasOwn(groupReasons, section.reason) ? groupReasons[section.reason] :
            ['Nhóm này chưa đọc được cấu hình.', 'Settings unavailable for this group.'])), 'settings-group-unavailable'));
          continue;
        }
        const settings = section.settings.filter(setting => setting.kind !== 'other');
        const remaining = section.settings.length - settings.length;
        if (settings.length) {
          const headings = [l('Chức năng', 'Function'), requested ? l('Giá trị trả về', 'Returned value') : l('Giá trị lưu đệm', 'Cached value'), l('Khoảng do hãng khai báo', 'Vendor-declared range'), l('Trạng thái', 'State')];
          const values = table(headings, settings.map(setting => [
              l(...(labels[setting.kind] || labels.other)),
              setting.value == null ? '—' : number(setting.value) + ' ' + (setting.unit || l('(chưa rõ đơn vị)', '(unit unknown)')),
              rangeDescription(setting),
              l(...(shortStates[setting.state] || shortStates.unavailable)),
            ]));
          values.classList.add('settings-observations');
          // Reflow the same semantic table on mobile, without duplicated values.
          values.querySelectorAll('tr').forEach((row, index) => {
            row.classList.add(index ? 'setting-observation-row' : 'setting-observation-header');
            if (index) [...row.children].forEach((cell, column) => { cell.dataset.label = headings[column]; });
          });
          block.append(values);
        }
        if (!section.settings.length) block.append(p(l('Danh mục trả về không có mục cấu hình; không suy ra thiết bị không hỗ trợ.',
          'The returned catalogue is empty; this does not establish lack of device support.'), 'muted'));
        if (remaining) diagnostics.append(p(l(
          `${remaining} mục khác trong danh mục hãng chưa có ánh xạ được xác minh; chưa đọc giá trị hoặc cho phép điều khiển.`,
          `${remaining} other vendor catalogue entries have no verified mapping; their values were not read and control is unavailable.`), 'muted'));
      }
      finishOutput(result);
    } catch (error) {
      if (!root.isConnected || revision !== viewRevision || selectedScope !== scope.value) return;
      // Do not render arbitrary vendor error text or leave old values on failure.
      const errors = {
        dynamic_read_busy: ['Đang có một yêu cầu đọc cấu hình. Hãy đợi yêu cầu đó kết thúc.',
          'A settings request is already in progress. Wait for it to finish.'],
        dynamic_read_failed: ['Hãng báo yêu cầu đọc cấu hình thất bại.', 'The vendor reported a failed settings request.'],
        dynamic_read_timeout: ['Hãng chưa trả kết quả trong thời hạn chờ.', 'The vendor did not return a result within the wait window.'],
        local_rate_budget_exhausted: ['Đã hết lượt đọc cấu hình trong khoảng hiện tại.',
          'The settings read budget for this interval is exhausted.'],
        vendor_rate_limited: ['Hãng đang giới hạn tần suất đọc. Đợi lượt cập nhật tiếp theo rồi thử lại; chưa có lệnh nào được gửi.',
          'The vendor is limiting read requests. Wait for the next update before retrying; no command was sent.'],
        vendor_backoff_active: ['Kết nối đang tạm nghỉ sau lỗi hoặc giới hạn tần suất. Đợi lượt cập nhật tiếp theo rồi thử lại.',
          'The connection is backing off after an error or rate limit. Wait for the next update before retrying.'],
        goodwe_plus_request_rejected: ['SEMS+ từ chối yêu cầu đọc cấu hình này. Chưa có giá trị xác minh hoặc lệnh điều khiển được gửi.',
          'SEMS+ rejected this settings read. No verified values or control command resulted.'],
        device_discovery_required: ['Danh mục của hãng đang chờ lượt đồng bộ tiếp theo. Thử đọc lại sau khi đồng bộ hoàn tất.',
          'The vendor inventory is waiting for its next sync. Retry after the sync completes.'],
        vendor_auth_or_permission_denied: ['Hãng từ chối xác thực hoặc quyền đọc nhóm này. Kiểm tra quyền tài khoản hãng.',
          'Authentication or read access for this group was denied. Check the vendor account permissions.'],
        vendor_request_rejected: ['Hãng từ chối yêu cầu đọc nhóm này.', 'The vendor rejected the read request for this group.'],
        vendor_http_error: ['Máy chủ hãng trả lỗi khi đọc nhóm này.', 'The vendor server returned an error for this group.'],
        vendor_device_identity_invalid: ['Phản hồi của hãng không khớp thiết bị đã chọn.',
          'The vendor response did not match the selected equipment.'],
        vendor_invalid_configuration_inspection: ['Phản hồi cấu hình chưa đúng định dạng đã xác minh. SolarOne không dùng các giá trị này để điều khiển.',
          'The settings response does not match the verified format. SolarOne will not use these values for control.'],
        vendor_invalid_device_information: ['Phản hồi model hoặc phiên bản chưa đúng định dạng đã xác minh. Không cập nhật hồ sơ thiết bị.',
          'The model or version response does not match the verified format. Device identity was not updated.'],
        vendor_read_context_changed: ['Kết nối hoặc phạm vi thiết bị vừa thay đổi. Tải lại màn hình rồi đọc lại cấu hình.',
          'The connection or device scope changed. Reload the workspace before reading settings again.'],
      };
      const message = Object.hasOwn(errors, error?.code) ? errors[error.code] :
        ['Không đọc được cấu hình. Kiểm tra kết nối/quyền đọc rồi thử lại.',
          'Settings could not be read. Check the connection/read access and retry.'];
      const feedback = p(l(...message));
      feedback.setAttribute('role', 'status');
      output.replaceChildren(feedback);
      const retryDelay = error?.retryAfterSeconds ??
        (error?.code === 'device_discovery_required' ? 15 : null);
      if (allowRetry && !requiresRequest(selectedScope) && Number.isFinite(retryDelay) && retryDelay <= 300 &&
          ['local_rate_budget_exhausted', 'vendor_rate_limited', 'vendor_backoff_active',
            'device_discovery_required'].includes(error?.code)) {
        feedback.textContent = l('Đang chờ lượt đọc tiếp theo. SolarOne sẽ thử lại nếu màn hình này vẫn mở.',
          'Waiting for the next read window. SolarOne will retry if this panel stays open.');
        retryTimer = setTimeout(() => {
          if (!document.hidden && visible() && revision === viewRevision && selectedScope === scope.value) {
            void readSettings();
          }
        }, Math.max(5, retryDelay) * 1000);
      }
      const diagnostic = error?.diagnostic;
      const code = typeof diagnostic?.vendor_code === 'string' &&
        /^(?:-?[0-9]{1,9}|[A-Z]{1,8}[0-9]{1,12})$/.test(diagnostic.vendor_code) ? diagnostic.vendor_code : null;
      const status = diagnostic?.http_status;
      const details = [];
      if (Number.isInteger(status) && status >= 100 && status <= 599) details.push('HTTP ' + status);
      if (code) details.push(l('Mã hãng ', 'Vendor code ') + code);
      if (details.length) output.append(p(details.join(' · '), 'small muted settings-read-diagnostic'));
    } finally {
      pending = false;
      read.disabled = false;
      scope.disabled = false;
      root.setAttribute('aria-busy', 'false');
    }
  }
  const read = btn(l('Đọc thông số', 'Read settings'), () => readSettings(), 'primary');
  function renderCloudSettings(result) {
    const labels = {
      battCapacity: ['Dung lượng pin', 'Battery capacity'],
      battLowCapacity: ['Ngưỡng pin thấp', 'Low battery threshold'],
      battShutDownCapacity: ['Ngưỡng tắt do pin thấp', 'Battery shutdown threshold'],
      maxChargeCurrent: ['Dòng sạc tối đa', 'Maximum charge current'],
      maxDischargeCurrent: ['Dòng xả tối đa', 'Maximum discharge current'],
      energyPattern: ['Ưu tiên phân bổ điện', 'Energy priority'],
      maxSellPower: ['Công suất phát lưới tối đa', 'Maximum export power'],
      maxSolarPower: ['Công suất PV tối đa', 'Maximum PV power'],
      systemWorkMode: ['Chế độ vận hành hệ thống', 'System operating mode'],
      workMode: ['Chế độ vận hành', 'Operating mode'],
      configuredOperatingMode: ['Chế độ đã lưu', 'Configured operating mode'],
      chargeThresholdMode: ['Đơn vị ngưỡng sạc', 'Charging threshold basis'],
      gridChargeEndSocPct: ['Mức pin khi dừng sạc từ lưới (%)', 'Grid charging stop SOC (%)'],
      gridChargeEndVoltageV: ['Điện áp khi dừng sạc từ lưới (V)', 'Grid charging stop voltage (V)'],
      gridChargeAction: ['Cho phép sạc từ lưới', 'Allow grid charging'],
      gridChargeAmpere: ['Dòng sạc từ lưới', 'Grid charge current'],
      solarSellAction: ['Cho phép phát lưới', 'Allow grid export'],
      zeroExportPower: ['Ngưỡng giới hạn phát lưới', 'Zero export threshold'],
      touAction: ['Trạng thái lịch theo giờ', 'Time-of-use setting'],
      touDays: ['Ngày áp dụng lịch', 'Scheduled days'],
      time: ['Giờ bắt đầu', 'Start time'], power: ['Công suất', 'Power'],
      soc: ['SOC', 'SOC'], voltage: ['Điện áp', 'Voltage'],
      enableGridCharge: ['Sạc từ lưới', 'Grid charging'],
      enableGeneration: ['Bật phát điện', 'Enable generation'],
      enableSell: ['Bật phát lưới', 'Enable export'],
    };
    const display = value => {
      if (value == null || value === '' || value === '[REDACTED]') return null;
      if (typeof value === 'number') return number(value);
      if (typeof value === 'boolean') return value ? l('Có', 'Yes') : l('Không', 'No');
      return typeof value === 'string' ? value : JSON.stringify(value);
    };
    const label = key => Object.hasOwn(labels, key) ? l(...labels[key]) : key;
    const {timeUseSettingItems: schedule, ...values} = result.values || {};
    const rows = [];
    const enums = {
      configuredOperatingMode: {
        self_use: l('Tự dùng', 'Self-consumption'), priority_export: l('Ưu tiên phát lưới', 'Feed-in priority'),
        tou: l('Theo lịch', 'Time based'), backup: l('Dự phòng', 'Backup'),
      },
      chargeThresholdMode: {soc: 'SOC (%)', voltage: l('Điện áp (V)', 'Voltage (V)')},
    };
    for (const [key, value] of Object.entries(values)) {
      const text = Object.hasOwn(enums, key) ? enums[key][value] ?? null : display(value);
      if (text != null) rows.push([label(key), text]);
    }
    if (rows.length) output.append(table([l('Thông số', 'Setting'), l('Giá trị', 'Value')], rows));
    const slots = Array.isArray(schedule) ? schedule.filter(slot => slot && typeof slot === 'object' && !Array.isArray(slot)) : [];
    const fields = [...new Set(slots.flatMap(Object.keys))];
    if (fields.length) output.append(e('h3', l('Khung giờ', 'Time slots')),
      table(fields.map(label), slots.map(slot => fields.map(field => display(slot[field]) ?? '—'))));
    if (!rows.length && !fields.length) {
      output.append(p(l('Hãng chưa trả giá trị cho nhóm này.', 'The vendor returned no values for this group.')));
    }
  }

  function renderInformation(result) {
    if (result.reason === 'adapter_feature_not_implemented') {
      output.append(p(l('Kết nối này chưa triển khai đọc model và phiên bản thiết bị.',
        'This connection does not implement device model and version reads.')));
      return;
    }
    diagnostics.append(p(l('Thông tin do hãng báo cáo, chưa phải hồ sơ tương thích đã nghiệm thu. Không tự đổi model, firmware hoặc quyền điều khiển của thiết bị.',
      'Vendor-reported information, not a commissioned compatibility profile. The device model, firmware and control permissions are not automatically changed.'), 'muted'));
    const rows = [];
    if (reportedModel(result)) rows.push([l('Model', 'Model'), reportedModel(result)]);
    if (reportedName(result)) rows.unshift([l('Tên thiết bị', 'Equipment name'), reportedName(result)]);
    if (reportedDeviceVersion(result)) rows.push([l('Phiên bản vi chương trình', 'Firmware version'), reportedDeviceVersion(result)]);
    if (rows.length) output.append(table([l('Thông tin', 'Information'), l('Giá trị', 'Value')], rows));
    const versions = [];
    for (const component of result.firmware || []) versions.push([
      l('Phiên bản thành phần ', 'Component version ') + component.number, component.version ?? '—']);
    if (versions.length) diagnostics.append(table([l('Phiên bản', 'Version'), l('Giá trị', 'Value')], versions));
    for (const [read, reason, title] of [
      [result.information_read, result.information_reason, l('Thông tin thiết bị', 'Device information')],
      [result.firmware_read, result.firmware_reason, l('Phiên bản firmware', 'Firmware versions')],
    ]) if (!read) output.append(p(title + ': ' + l(...(groupReasons[reason] ||
      ['Chưa đọc được.', 'Unavailable.'])), 'settings-group-unavailable'));
    if (result.firmware_read && !result.firmware?.length) diagnostics.append(p(l('Hãng chưa trả về phiên bản thành phần.', 'No component versions returned by the vendor.'), 'muted'));
    diagnostics.append(p(l('Số thứ tự theo phản hồi hãng; chưa suy ra thành phần ARM, DSP hay BMS khi chưa có ánh xạ được xác minh.',
      'Numbers follow the vendor response order; ARM, DSP or BMS identity is not inferred without a verified mapping.'), 'muted'));
    if (result.received_at) diagnostics.append(p(l('SolarOne nhận phản hồi: ', 'Response received by SolarOne: ') + date(result.received_at), 'muted'));
  }
  function renderCatalogue(result) {
    const reasons = {
      adapter_feature_not_implemented: ['Kết nối chưa triển khai đọc danh mục biến tần.', 'This connection does not implement inverter catalogue reads.'],
      remote_identity_unverified: ['Hãng trả về định danh điều khiển khác thiết bị đang chọn. Chưa xác minh liên kết nên SolarOne không đọc tiếp.',
        'The vendor returned a different remote-control identity. Its association is unverified, so SolarOne did not continue reading.'],
      empty_catalogue: ['Hãng chưa trả về nhóm cấu hình hiển thị được; không suy ra thiết bị không hỗ trợ.',
        'No visible configuration categories were returned; this does not establish lack of device support.'],
    };
    diagnostics.append(p(l('Phạm vi: danh mục cấu hình biến tần. Chưa đọc giá trị các tham số; danh mục không xác nhận quyền điều khiển.',
      'Scope: inverter settings catalogue. Parameter values have not been read; listing does not confirm control access.'), 'muted'));
    if (Object.hasOwn(reasons, result.reason)) output.append(p(l(...reasons[result.reason])));
    const categories = result.categories ?? [];
    // Validate the complete presentation before appending any group. A stale
    // client must not display contradictory counts or promote a listed row.
    if (!Array.isArray(categories) || categories.length > 24 ||
        (result.control_eligible !== undefined && result.control_eligible !== false)) {
      throw new Error('invalid_catalogue');
    }
    const categoryNumbers = new Set();
    let entryCount = 0;
    for (const category of categories) {
      if (!category || !Number.isInteger(category.number) || category.number < 1 || category.number > 24 ||
          categoryNumbers.has(category.number) || !['read', 'unavailable'].includes(category.state)) {
        throw new Error('invalid_catalogue');
      }
      categoryNumbers.add(category.number);
      if (category.state === 'unavailable') {
        if (category.parameter_count != null || category.entries != null || !category.reason) {
          throw new Error('invalid_catalogue');
        }
        continue;
      }
      if (!Number.isInteger(category.parameter_count) || category.parameter_count < 0 ||
          category.parameter_count > 200 || category.reason != null) throw new Error('invalid_catalogue');
      if (category.entries == null) continue;
      if (!Array.isArray(category.entries) || category.entries.length !== category.parameter_count ||
          category.entries.length > 200) throw new Error('invalid_catalogue');
      const ordinals = new Set();
      for (const entry of category.entries) {
        if (!entry || !Number.isInteger(entry.number) || entry.number < 1 || entry.number > 200 ||
            ordinals.has(entry.number) || !Object.hasOwn(labels, entry.kind) || entry.state !== 'listed') {
          throw new Error('invalid_catalogue');
        }
        ordinals.add(entry.number);
      }
      entryCount += category.entries.length;
      if (entryCount > 1200) throw new Error('invalid_catalogue');
    }
    if (!categories.length) return;
    const completed = categories.filter(category => category.state === 'read').length;
    diagnostics.append(p(l(`${completed}/${categories.length} nhóm cấu hình đã đọc danh mục.`,
      `${completed}/${categories.length} configuration group catalogues read.`), 'settings-coverage'));
    const names = {
      general: ['Chức năng chung', 'General functions'], work_mode: ['Chế độ làm việc', 'Work modes'],
      basic: ['Cài đặt cơ bản', 'Basic settings'], advanced: ['Cài đặt nâng cao', 'Advanced settings'],
      battery: ['Cài đặt pin', 'Battery settings'], grid: ['Cài đặt lưới điện', 'Grid settings'],
      other: ['Nhóm cấu hình khác', 'Other configuration group'],
    };
    for (const category of categories) {
      const title = l(...(Object.hasOwn(names, category.kind) ? names[category.kind] : names.other));
      const group = div('card stack settings-inspection-group configuration-catalogue-group',
        e('h3', title + ' · ' + number(category.number, 0)));
      output.append(group);
      if (category.state !== 'read') {
        group.append(p(l(...(Object.hasOwn(groupReasons, category.reason) ? groupReasons[category.reason] :
          ['Chưa đọc được nhóm này.', 'This group could not be read.'])), 'settings-group-unavailable'));
        continue;
      }
      group.append(p(l('Số mục tham số: ', 'Parameter entries: ') + number(category.parameter_count, 0)),
        p(l('Đã đọc danh mục · chưa đọc giá trị', 'Catalogue read · values not read'), 'muted'));
      const details = e('details', '', 'reading-details configuration-catalogue-functions');
      details.append(e('summary', l('Danh sách chức năng', 'Function list')));
      group.append(details);
      if (category.entries == null) {
        details.append(p(l('Phản hồi này chỉ có số lượng, chưa trả chi tiết chức năng.',
          'This response contains counts only; function details were not returned.'), 'muted'));
        continue;
      }
      if (!category.entries.length) {
        details.append(p(l('Hãng trả về danh sách chức năng rỗng cho nhóm này.',
          'The vendor returned an empty function list for this group.'), 'muted'));
        continue;
      }
      const known = category.entries.filter(entry => entry.kind !== 'other');
      if (known.length) {
        const list = e('ul', '', 'configuration-catalogue-known');
        for (const entry of known) list.append(e('li', number(entry.number, 0) + '. ' + l(...labels[entry.kind])));
        details.append(list);
      }
      const unknown = category.entries.length - known.length;
      if (unknown) details.append(p(l(`${unknown} chức năng khác chưa có ánh xạ được xác minh.`,
        `Other functions without verified mapping: ${unknown}.`), 'muted configuration-catalogue-unmapped'));
      details.append(p(l('Chỉ liệt kê chức năng; chưa đọc giá trị hoặc gửi lệnh.',
        'Functions listed only; no values read or commands sent.'), 'muted'));
    }
  }
  const scopeField = e('label', '', 'field');
  scopeField.append(e('span', l('Phạm vi cấu hình', 'Settings scope')), scope);
  scopeField.hidden = fixedScope;
  const toolbar = div('settings-inspection-toolbar', scopeField, read);
  const optionsStatus = div('settings-options-status');
  optionsStatus.setAttribute('aria-live', 'polite');
  root.append(toolbar, optionsStatus);
  if (parentOnly) root.append(p(l('Mở biến tần quản lý pin để đọc cấu hình pin.',
    'Open the parent inverter to read battery settings.'), 'muted'));
  root.append(output);
  const previous = device?.reported_information ||
    ui.state?.fleet?.devices?.find(row => row.id === deviceId)?.reported_information;
  const showPrevious = () => {
    if ((scope.value === 'identity' || !scope.value) && (reportedModel(previous) || reportedName(previous) ||
        reportedDeviceVersion(previous) || reportedFirmware(previous).length)) {
      prepareOutput(); renderInformation(previous); finishOutput(previous);
    }
  };
  if (device) {
    async function loadScopes() {
      toolbar.hidden = true;
      optionsStatus.replaceChildren(p(l('Đang kiểm tra khả năng đọc…', 'Checking available reads…'), 'muted'));
      try {
        const {scopes: available, reason} = await api(devicePath + '/configuration-options');
        const allowed = Array.isArray(available) ? available : [];
        setScopes(allowed.filter(value => (!parentOnly || value === 'identity') && (!fixedScope || value === initialScope)));
        toolbar.hidden = !scope.options.length;
        optionsStatus.replaceChildren();
        if (toolbar.hidden) {
          const hasBinding = reason === 'adapter_feature_not_implemented';
          optionsStatus.append(p(hasBinding ?
            l('Kết nối này chưa cung cấp đường đọc cấu hình cho thiết bị đã chọn.',
              'This connection has no settings reader for the selected equipment.') :
            l('Chưa thể đọc cấu hình từ kết nối của thiết bị này. Kiểm tra liên kết và quyền đọc.',
              'Settings cannot be read from this equipment connection. Check its binding and read access.'), 'muted'));
        }
        showPrevious();
        if (autoRead && !toolbar.hidden && !requiresRequest(scope.value)) {
          if (visible()) readInitial();
          else {
            const ready = new ResizeObserver(() => {
              if (!visible()) return;
              ready.disconnect();
              readInitial();
            });
            ready.observe(root);
          }
        }
      } catch {
        optionsStatus.replaceChildren(p(l('Không tải được danh sách nhóm có thể đọc.',
          'Could not load the available read groups.'), 'muted'),
          btn(l('Thử lại', 'Retry'), loadScopes, 'secondary'));
      }
    }
    void loadScopes();
  } else {
    showPrevious();
  }
  return root;
}
