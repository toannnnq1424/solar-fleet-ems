import { l, t, date, number as formatNumber } from "./i18n.js";
import { renderMappingWorkspace } from "./mapping-workspace.js";
import { metricTiles } from './ui-visuals.js';
import { analyticsWorkspace } from './analytics-workspace.js';
import { collectionCoverage, lastCollectionBatch } from './collection-coverage.js';
import { accountConnectionBadge, accountConnectionTone } from './account-connection-state.js';

const aliases = {quality: "overview", sync: "sync_logs", agents: "agent"};
const sections = new Set(["overview", "sources", "meters", "cloud", "agent", "collection", "mapping", "diagnostics", "sync_logs", "warehouse"]);

export function dataWorkspaceSection(state) {
  const section = state.section === "main" ? state.tab || "overview" : state.section;
  return aliases[section] || section;
}

export function ownsDataWorkspaceRoute(state) {
  return state.page === "reports" && sections.has(dataWorkspaceSection(state));
}

export async function renderDataConnectionsWorkspace(ui, forcedSection) {
  const {state, div, e, p, btn, badge, number, card, table, tabs, select, field, fact, notice, api, go, form, input, showDialog, closeDialog, refresh, admin} = ui;
  const root=div("stack data-connections-root");
  const selected=forcedSection||dataWorkspaceSection(state);
  const key=aliases[selected]||selected||'overview';
  const change = tab => go('reports',tab,'main');
  const routes = [
    [l('Nguồn và kết nối','Sources & connections'), [['overview',l('Tổng quan','Overview')],
      ['sources',l('Nguồn dữ liệu','Sources')],['cloud',l('Tài khoản cloud','Cloud accounts')],
      ['agent','Local Agent'],['collection',l('Thu thập','Collection')],['mapping',l('Ánh xạ','Mapping')]]],
    [l('Số đo và chẩn đoán','Readings & diagnostics'), [['telemetry',l('Dữ liệu đo','Measurements')],
      ['meters',l('Công tơ 3 pha','Smart Meters')],['warehouse',l('Kho dữ liệu & phân tích','History & analytics')],
      ['diagnostics',l('Chẩn đoán','Diagnostics')],['sync_logs',l('Nhật ký đồng bộ','Sync log')]]],
  ];
  const menu = tabs(routes.flatMap(([, items]) => items),key,change);
  menu.className = 'data-section-navigation';
  menu.setAttribute('aria-label',l('Mục dữ liệu và kết nối','Data & connection sections'));
  const buttons = [...menu.children];
  for (const [label,items] of routes) {
    const title = e('span',label,'small muted'); title.setAttribute('aria-hidden','true');
    const group = div('data-section-group', title, div('data-section-links',...buttons.splice(0,items.length)));
    group.setAttribute('role','presentation');
    menu.append(group);
  }
  root.append(menu);
  if(key==='meters') {
    const meters = (state.fleet.devices || []).filter(d => (!state.site || d.site_id === state.site) && /meter/i.test(d.type || ""));
    root.append(card(l("Công tơ & số đo đã thu thập", "Meters & collected observations"),
      p(l("Mở thiết bị để xem số đo công suất, điện năng và chất lượng điện đã thu thập.", "Open a meter to view collected power, energy and power quality readings.")),
      !meters.length ? p(l('Chưa có công tơ trong phạm vi đã chọn.', 'No meters in the selected scope.')) : null,
      table([l("Thiết bị", "Device"), l("Model", "Model"), l("Thao tác", "Action")], meters.map(d => [d.name || d.id, d.model || "—",
        btn(l("Mở dữ liệu thiết bị", "Open device measurements"), () => go("devices", d.id))]))));
    return root;
  }
  if(key==='cloud') {
    root.append(card(l('Tài khoản cloud dùng chung','Shared cloud accounts'),p(l('Thêm kết nối, kiểm tra và đồng bộ thiết bị tại trang tài khoản hãng.','Add connections, check access and synchronize devices in vendor accounts.')),
      btn(l('Mở tài khoản hãng','Open vendor accounts'),()=>go('settings','connections'),'primary')));
    return root;
  }
  if(key==='agent') {
    let devices = [];
    try {
      devices = await api('/agent/devices');
    } catch (error) {
      root.append(card(l('Bộ thu thập tại công trình', 'On-site data collector'), p(error.message, 'bad'),
        btn(l('Thử lại', 'Retry'), () => ui.render(), 'secondary')));
      return root;
    }

    devices = devices.filter(d => !state.site || d.site_id === state.site);
    const siteList = (state.fleet?.sites || []).map(s => [s.id, s.name]);
    const openAddDialog = () => {
      const devId = input('text'); devId.placeholder = 'inv-local-01'; devId.required = true;
      const sitePicker = select(siteList, state.site || siteList[0]?.[0]);
      const vendorPicker = select([
        ['growatt', 'Growatt (SPH / MIN / MID / MAX)'],
        ['sungrow', 'Sungrow (SHx / SH / SG)'],
        ['huawei', 'Huawei (SUN2000 / LUNA2000)'],
        ['deye', 'Deye (Hybrid SG01/SG04)'],
        ['sunsynk', 'Sunsynk (Hybrid 3.6k-16k)'],
        ['goodwe', 'GoodWe (UDP 8899 / TCP 502)'],
        ['eybond', 'Eybond (SMG / PI17 / PI30 / Bluesun)'],
        ['solis', 'Solis (S6 / 4G / 5G)'],
        ['sofar', 'Sofar Solar (HYD / ME series)'],
        ['solax', 'SolaX (X1 / X3 Hybrid)'],
        ['foxess', 'FoxESS (H1 / H3 / KH series)'],
      ], 'growatt');
      const transportPicker = select([
        ['modbus_tcp', 'Modbus TCP (502)'],
        ['sunsynk_local', 'Sunsynk / Deye Modbus TCP (Direct 502)'],
        ['goodwe_udp', 'GoodWe UDP (8899)'],
        ['eybond_local', 'Eybond / Bluesun LAN (8000)'],
        ['solarman_v5', 'SOLARMAN V5 (8899)'],
      ], 'modbus_tcp');
      const addr = input('text'); addr.placeholder = '192.168.1.100'; addr.required = true;
      const port = input('number', 502); port.min = '1'; port.max = '65535'; port.required = true;
      const series = input('text'); series.placeholder = 'SPH, SHx, SUN2000...';
      const unitId = input('number', 1); unitId.min = '1'; unitId.max = '255'; unitId.required = true;
      const interval = input('number', 15); interval.min = '5'; interval.max = '300'; interval.required = true;
      const loggerSerial = input('number'); loggerSerial.min = '1'; loggerSerial.max = '4294967295'; loggerSerial.step = '1';
      const loggerField = field(l('Số sê-ri logger SOLARMAN', 'SOLARMAN logger serial'), loggerSerial);
      const updateTransport = () => {
        const solarman = transportPicker.value === 'solarman_v5';
        loggerField.hidden = !solarman; loggerSerial.disabled = !solarman; loggerSerial.required = solarman;
      };
      transportPicker.onchange = () => {
        port.value = String({modbus_tcp: 502, sunsynk_local: 502, goodwe_udp: 8899, eybond_local: 8000, solarman_v5: 8899}[transportPicker.value]);
        updateTransport();
      };
      updateTransport();

      const f = form(async () => {
        await api('/agent/devices', {
          device_id: devId.value.trim(),
          site_id: sitePicker.value,
          transport: transportPicker.value,
          address: addr.value.trim(),
          port: Number(port.value),
          vendor: vendorPicker.value,
          model_series: series.value.trim(),
          unit_id: Number(unitId.value),
          logger_serial: transportPicker.value === 'solarman_v5' ? Number(loggerSerial.value) : null,
          poll_interval_s: Number(interval.value),
        });
        closeDialog();
        await refresh();
      });

      f.finish(
        p(l('Lưu cấu hình sẽ bật thu thập tại địa chỉ này. Kiểm tra đúng thiết bị, giao thức và cổng trước khi lưu.', 'Saving starts collection at this address. Check the equipment, transport and port before saving.'), 'field-help'),
        field(l('Mã định danh thiết bị', 'Device ID'), devId),
        field(l('Nhà máy', 'Site / Plant'), sitePicker),
        field(l('Hãng sản xuất', 'Inverter Vendor'), vendorPicker),
        field(l('Giao thức truyền dẫn', 'Transport Protocol'), transportPicker),
        field(l('Địa chỉ IP / Host', 'IP Address / Host'), addr),
        field(l('Cổng mạng (Port)', 'Network Port'), port),
        loggerField,
        field(l('Dòng máy / Profile', 'Model Series / Profile'), series),
        field(l('Modbus Slave ID (Unit ID)', 'Slave / Unit ID'), unitId),
        field(l('Chu kỳ đọc (giây)', 'Poll Interval (seconds)'), interval),
      );
      showDialog(l('Thêm biến tần kết nối cục bộ', 'Add Local Inverter'), f);
    };

    const pollDevice = async (id, trigger) => {
      trigger.disabled = true;
      trigger.setAttribute('aria-busy', 'true');
      try {
        const res = await api('/agent/devices/' + encodeURIComponent(id) + '/poll', {});
        const content = div('stack', p(id));
        if (res.status === 'success') {
          content.append(p(l('Đã nhận phản hồi thiết bị.', 'Equipment response received.')),
            table([l('Thông số', 'Parameter'), l('Giá trị', 'Value')], Object.entries(res.points || {}).map(([key, value]) => [t(key), value ?? '—'])));
        } else {
          content.append(p(l('Chưa đọc được dữ liệu. Kiểm tra địa chỉ và kết nối rồi thử lại.', 'No readings received. Check the address and connection, then retry.'), 'bad'));
        }
        await refresh();
        showDialog(l('Kết quả đọc thiết bị', 'Equipment poll result'), content);
      } catch (err) {
        const message = p(l('Không đọc được thiết bị: ', 'Could not poll equipment: ') + err.message, 'bad');
        message.setAttribute('role', 'alert');
        showDialog(l('Kết quả đọc thiết bị', 'Equipment poll result'), message);
      } finally {
        trigger.disabled = false;
        trigger.removeAttribute('aria-busy');
      }
    };

    const disableDevice = (id) => {
      const f = form(async () => {
        await api('/agent/devices/' + encodeURIComponent(id) + '/delete', {});
        closeDialog();
        await refresh();
      }, l('Tắt thu thập', 'Disable polling'));
      f.finish(p(id), p(l('Dừng đọc tự động cho thiết bị này. Hồ sơ và dữ liệu đã thu thập vẫn được giữ lại.', 'Stop automatic polling for this equipment. Its record and collected data are retained.')));
      showDialog(l('Tắt thu thập cục bộ', 'Disable local polling'), f);
    };

    const rows = devices.map(d => {
      const st = d.status || {};
      const statusBadge = d.enabled === false ? badge(l('Đã tắt thu thập', 'Polling disabled')) : st.quarantined
        ? badge(l('Cách ly (Lỗi liên tiếp)', 'Quarantined'), 'bad')
        : st.consecutive_failures > 0
          ? badge(`${st.consecutive_failures} ${l('lỗi', 'errors')}`, 'warn')
          : st.last_poll ? badge(l('Đã có lần đọc', 'Poll recorded')) : badge(l('Chưa có lần đọc', 'Not yet polled'));
      const poll = btn(l('Đọc ngay', 'Poll now'), () => pollDevice(d.device_id, poll), 'secondary');
      poll.disabled = d.enabled === false;
      if (poll.disabled) poll.title = l('Thiết bị đã tắt thu thập.', 'Polling is disabled for this equipment.');

      return [
        d.device_id,
        siteList.find(([id]) => id === d.site_id)?.[1] || d.site_id || '—',
        `${d.vendor?.toUpperCase() || '—'} (${d.model_series || '—'})`,
        `${d.transport || '—'} @ ${d.address || '—'}:${d.port ?? d.effective_port ?? '—'}`,
        statusBadge,
        st.last_poll ? date(st.last_poll) : '—',
        div('row gap-xs',
          poll,
          admin() && d.enabled !== false ? btn(l('Tắt thu thập', 'Disable polling'), () => disableDevice(d.device_id), 'danger') : null
        ),
      ];
    });

    root.append(
      card(
        l('Bộ thu thập tại công trình', 'On-site data collector'),
        p(l(
          'Quản lý thiết bị đọc qua mạng tại trạm và xem lần đọc gần nhất. Chọn công trình trên thanh đầu trang để lọc danh sách.',
          'Manage equipment polled over the site network and review its latest poll. Use the plant scope above to filter the list.'
        )),
        admin() && siteList.length ? btn(l('Thêm biến tần cục bộ', 'Add Local Inverter'), openAddDialog, 'primary') : null,
        !siteList.length ? p(l('Thêm công trình trước khi cấu hình thu thập cục bộ.', 'Add a plant before configuring local collection.')) : null
      ),
      card(
        l('Danh sách thiết bị kết nối nội bộ', 'Local Connected Inverters'),
        !devices.length ? p(l('Chưa cấu hình thiết bị cục bộ trong phạm vi đã chọn.', 'No local equipment configured in the selected scope.')) : null,
        table(
              [
                l('Mã thiết bị', 'Device ID'),
                l('Nhà máy', 'Site'),
                l('Hãng / Dòng máy', 'Vendor / Series'),
                l('Giao thức & Địa chỉ', 'Transport & Address'),
                l('Trạng thái', 'Status'),
                l('Lần đọc cuối', 'Last Poll'),
                l('Thao tác', 'Actions'),
              ],
              rows
            )
      ),
      notice(
        'Lần đọc đã ghi nhận không xác nhận thiết bị hiện đang trực tuyến. Xem thời điểm và chất lượng số đo trong hồ sơ thiết bị.',
        'A recorded poll does not confirm current connectivity. Review measurement timestamps and quality in the equipment record.'
      )
    );
    return root;
  }
  if(key==='collection') {
    if(!admin()){root.append(p(l('Cần quyền quản trị để thay đổi chu kỳ thu thập.','Administrator access is required for collection policies.')));return root;}
    const data=await api('/collection');
    const editPolicy=(c)=>{
      const interval=input('number',c.policy.interval_seconds), limit=input('number',c.policy.max_devices_per_poll);
      interval.min=String(c.minimum_interval_seconds||120);interval.max='3600';limit.min='1';limit.max='50';
      const f=form(async()=>{await api('/collection/'+encodeURIComponent(c.integration_id),{revision:c.policy.revision,interval_seconds:Number(interval.value),max_devices_per_poll:Number(limit.value)});closeDialog();await refresh();});
      f.finish(field(l('Chu kỳ (giây)','Interval (seconds)'),interval),field(l('Thiết bị mỗi lượt','Devices per poll'),limit));showDialog(c.name,f);
    };
    const columns = [t('name'), l('Chính sách','Policy'), l('Độ phủ đọc','Collection coverage'), t('status'), l('Thao tác','Action')];
    const rows = data.connections.map(c => {
      const coverage = collectionCoverage(c.coverage);
      const limit = c.state?.batch_limit;
      return [
        c.name,
        div('stack-tight',
          e('span', formatNumber(c.policy.interval_seconds, 0) + l(' giây mỗi lượt', ' seconds per poll')),
          e('small', formatNumber(c.policy.max_devices_per_poll, 0) + l(' thiết bị theo cấu hình', ' configured devices'), 'muted'),
          Number.isInteger(limit) ? e('small', formatNumber(limit, 0) + l(' thiết bị tối đa lúc đọc', ' effective devices per poll'), 'muted') : null),
        div('stack-tight',
          coverage ? e('span', coverage.received + ' · ' + coverage.responses) : e('span', '—'),
          coverage ? e('small', coverage.withValues + ' · ' + coverage.readings, 'muted') : null,
          coverage?.withoutValues ? e('small', formatNumber(coverage.withoutValues, 0) +
            l(' phản hồi không có giá trị đo', ' responses without readings'), 'muted') : null,
          coverage?.pending ? e('small', formatNumber(coverage.pending, 0) +
            l(' thiết bị chưa có phản hồi còn hiệu lực', ' devices without a current response'), 'muted') : null,
          e('small', lastCollectionBatch(c.state), 'muted')),
        div('stack-tight',
          accountConnectionBadge(ui,c),
          e('small', date(c.state?.last_attempt), 'muted')),
        btn(l('Chỉnh sửa','Edit'),()=>editPolicy(c)),
      ];
    });
    root.append(card(l('Chính sách thu thập','Collection policies'),table(columns, rows, {responsiveRecords:true})));
    return root;
  }
  const plantId=state.site||(state.fleet.sites||[])[0]?.id;
  if(!plantId){root.append(p(l('Thêm nhà máy và kết nối trước.','Add a plant and connection first.')));return root;}
  const picker=select((state.fleet.sites||[]).map(s=>[s.id,s.name]),plantId);
  picker.onchange=()=>{state.site=picker.value;ui.render();};root.append(field(t('plants'),picker));
  if(key==='warehouse') {
    root.append(await analyticsWorkspace(ui,plantId));
    return root;
  }
  if(key==='mapping') {
    root.append(await renderMappingWorkspace(ui,plantId));
    return root;
  }
  let data;
  try {
    data=await api('/data-sources?site_id='+encodeURIComponent(plantId));
  } catch (error) {
    const message=p(l('Không tải được nguồn dữ liệu. ', 'Could not load data sources. ')+error.message,'bad');
    message.setAttribute('role','alert');
    root.append(card(l('Nguồn dữ liệu','Data sources'),message,btn(l('Thử lại','Retry'),()=>ui.render())));
    return root;
  }
  if(key==='sync_logs') {
    root.append(card(l('Lỗi đồng bộ gần đây','Recent synchronization errors'),
      p(l('Tối đa 10 lỗi đã ghi nhận. Danh sách trống không xác nhận đồng bộ thành công.', 'Up to 10 recorded errors. An empty list does not confirm a successful sync.'), 'field-help'),
      data.recent_sync_errors.length ? table([l('Thời điểm','Time'),l('Sự kiện','Event'),l('Chi tiết','Details')],
      data.recent_sync_errors.map(r=>[date(r.time),t(r.title),r.desc||'—'])) : p(l('Chưa ghi nhận lỗi đồng bộ.', 'No synchronization errors recorded.'))));
  } else if(key==='diagnostics') {
    root.append(card(l('Chất lượng dữ liệu','Data quality'),badge(t(data.diagnostics.status)),
      fact(l('Số đo hợp lệ / đã nhận','Accepted / received observations'),data.diagnostics.data_freshness),
      p(l('Số mẫu vượt qua kiểm tra chất lượng và thời gian trên tổng số mẫu đã nhận.', 'Samples that passed quality and freshness checks, out of all received samples.'))),
      btn(l('Nghiệm thu / bàn giao','Commissioning / handover'),()=>{state.site=plantId;return go('operations','','handover');}));
  } else {
    const sourcePath = e('details', '', 'workspace-disclosure');
    sourcePath.append(e('summary', l('Đường đi dữ liệu', 'Data path')),
      div('stack source-path-details',div('source-path',
        e('span',l('Thiết bị / tài khoản hãng','Equipment / vendor account')),e('span','↓'),
        e('span',l('Kiểm tra nguồn và thời gian','Source and timestamp checks')),e('span','↓'),
        e('span',l('Chuẩn hóa → hiển thị','Normalize → display'))),p(l('Sơ đồ nguyên tắc, không xác nhận kết nối đang hoạt động.','Conceptual path, not proof of an active connection.'),'field-help')));
    root.append(metricTiles(ui,[['database',l('Nguồn đã cấu hình','Configured sources'),data.sources.length],
      ['cloud',l('Tài khoản hãng','Vendor accounts'),data.sources.filter(s=>s.type==='Cloud').length,'','purple'],
      ['clock',l('Nguồn có mốc đồng bộ','Sources with sync timestamps'),data.sources.filter(s=>s.last_sync).length,'','green']]),
      div('source-reference-layout',div('stack',card(l('Nguồn dữ liệu đã kết nối','Configured data sources'),
      !data.sources.length ? div('stack', p(l('Chưa có nguồn dữ liệu gắn với công trình này.', 'No data sources are linked to this plant.')),
        btn(l('Mở tài khoản hãng','Open vendor accounts'),()=>go('settings','connections')),
        btn(l('Cấu hình Local Agent','Configure Local Agent'),()=>{state.site=plantId;return go('reports','agent','main');})) : null,
      table([t('name'),l('Loại','Type'),t('status'),l('Quyền','Access'),l('Đồng bộ cuối','Last sync')],
      data.sources.map(s=>[s.name,t(s.type),badge(t(s.status), accountConnectionTone(s.status)),t(s.permissions),date(s.last_sync)]))),
      div('source-settings-row',
      card(l('Ưu tiên nguồn','Source priority'),div('source-priority-list',...data.priority.map((s,index)=>div('row',badge(String(index+1)),e('b',t(s.title))))),
        btn(l('Sửa chính sách nguồn','Edit source policy'),()=>go('settings','','source_policy'))),
      card(l('Thu thập dữ liệu','Data collection'),p(l('Xem và chỉnh chu kỳ đọc cho từng kết nối.','Review polling intervals for each connection.'),'field-help'),
        btn(l('Mở cấu hình thu thập','Open collection settings'),()=>go('reports','collection','main'))))),
      div('stack',card(l('Chất lượng dữ liệu','Data quality'),
        ui.fact(l('Mẫu được chấp nhận / đã nhận','Accepted / received samples'),data.diagnostics.data_freshness),
        ui.fact(l('Chất lượng số đo','Measurement quality'),t(data.diagnostics.data_quality)),
        ui.fact(l('Chênh lệch cloud và tại trạm','Cloud / local difference'),data.diagnostics.cloud_vs_local_diff==null?'—':number(data.diagnostics.cloud_vs_local_diff)),
        p(l('Dấu — là chưa đánh giá; không phải sai lệch bằng 0.','A dash means not evaluated, not zero deviation.'),'field-help')),
      card(l('Lỗi đồng bộ gần đây','Recent synchronization errors'),
        data.recent_sync_errors.length?table([l('Thời điểm','Time'),l('Sự kiện','Event')],data.recent_sync_errors.slice(0,5).map(r=>[date(r.time),t(r.title)])):
          p(l('Chưa ghi nhận lỗi đồng bộ.','No synchronization errors recorded.')),
        btn(l('Xem nhật ký đồng bộ','View synchronization log'),()=>go('reports','sync_logs','main'))))),
      sourcePath,
      notice('Trạng thái đã đăng ký agent không đồng nghĩa thiết bị đang trực tuyến. Dữ liệu thiếu nguồn xác minh chưa được dùng làm chỉ số vận hành.',
        'Agent enrollment does not establish online status. Unverified measurements are not used as operational KPIs.'));
  }
  return root;
}

export function createDataWorkspace(ui) {
  return {view:section=>renderDataConnectionsWorkspace(ui,section)};
}
