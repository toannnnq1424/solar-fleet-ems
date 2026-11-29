import { l, date, number } from './i18n.js';
import { icon } from './icons.js';
import { metricTiles } from './ui-visuals.js';
import { receiptView } from './vendor-freshness.js';
import { vendorClockBadge } from './vendor-report.js';

// Declared configuration is deliberately separate from measured connectivity.
export function networkWorkspace(ui, siteId, data) {
  const {div,e,p,card,table,btn,field,select,badge}=ui;
  const agents=data.agents||[],profiles=data.profiles||[],local=data.local_agent||{},bus=data.rs485_bus||{},logger=data.solarman_logger||{};
  const devices=(ui.state.fleet.devices||[]).filter(d=>d.site_id===siteId);
  const deviceName=id=>devices.find(d=>d.id===id)?.name||id||'—';
  const facts=rows=>div('stack',...rows.map(([label,value])=>div('fact',e('span',label),e('b',value??'—'))));
  const unknown=()=>badge(l('Chưa có bằng chứng','No evidence'),'gray');
  const plant=(ui.state.fleet.sites||[]).find(s=>s.id===siteId);
  const reported=plant?.vendor_report;
  const cloudStatus=div('fact');
  const cloudReceipt=receiptView(reported,fresh=>cloudStatus.replaceChildren(
    e('span',l('Đồng bộ dữ liệu','Data synchronization')),badge(!reported?l('Chưa nhận dữ liệu','No received data'):
      fresh?l('Đã nhận dữ liệu','Data received'):l('Cần cập nhật','Refresh needed'),fresh?'good':'warn')),'network-cloud-receipt');
  cloudReceipt.append(cloudStatus);
  const cloud=card(l('Kết nối hãng','Vendor connection'),cloudReceipt,vendorClockBadge(ui,reported),
    facts([[l('Nhà máy','Plant'),plant?.name],[l('Hãng','Vendor'),plant?.vendor],
      [l('Bản nhận gần nhất','Last receipt'),reported?.received_at?date(reported.received_at):null],
      [l('Giờ cập nhật phía hãng','Vendor update clock'),reported?.source_clock],
      [l('Múi giờ nhà máy','Station timezone'),reported?.source_timezone]]),
    div('form-actions',btn(l('Tài khoản & quyền truy cập','Account & access'),()=>ui.go('settings','connections'),'secondary'),
      btn(l('Xem dữ liệu nhà máy','View plant data'),()=>ui.go('overview','main','overview'),'secondary')));
  const equipment=card(l('Danh sách logger & bộ thu thập','Loggers & collectors'),
    div('form-actions',btn(l('Quản lý nguồn dữ liệu','Manage data sources'),()=>ui.go('reports','sources')),btn(l('Cấu hình Local Agent','Configure Local Agent'),()=>ui.go('reports','agent','main'))),
    table([l('Tên','Name'),l('Trạng thái hồ sơ','Record status'),l('Lần nhận dữ liệu gần nhất','Last upload received')],
      agents.map(a=>{
        const timestamp=date(a.last_upload_received_at);
        const receipt=timestamp==='—'?null:e('time',timestamp);
        if(receipt) receipt.dateTime=a.last_upload_received_at;
        const status=a.enabled===false?l('Đã vô hiệu hóa','Disabled'):
          a.local_collector?l('Bộ thu nội bộ','Internal collector'):
          a.enabled===true?l('Đã đăng ký','Enrolled'):l('Chưa xác định','Unknown');
        return [a.name||a.id,badge(status,'gray'),receipt||l('Chưa ghi nhận','None recorded')];
      }), {responsiveRecords: true}),
    agents.length?p(l('Giờ SolarOne nhận lô dữ liệu đã xác thực. Lô có thể chứa số đo cũ. Cần tín hiệu định kỳ hoặc phép kiểm tra tại trạm để xác định kết nối hiện tại.',
      'SolarOne records when it accepts an authenticated upload. It may contain older readings. Current connectivity requires a periodic signal or an on-site check.'),'field-help'):null,
    !agents.length?p(l('Chưa có bộ thu thập được đăng ký tại công trình này.','No collectors enrolled at this site.'),'field-help'):null);
  const savedProfile=ui.state.networkProfileSelection;
  const selectedId=savedProfile?.siteId===siteId && profiles.some(r=>r.id===savedProfile.id) ? savedProfile.id : profiles[0]?.id||'';
  const selection=select([['',l('Chọn hồ sơ kết nối','Choose a connection profile')],...profiles.map(r=>[r.id,r.name||r.id])],selectedId);
  selection.disabled=!profiles.length;
  const configuration=div('stack'),topology=div('network-topology');
  const draw=()=>{
    const profile=profiles.find(r=>r.id===selection.value);
    if(!profile){
      const message=profiles.length?l('Chọn hồ sơ để xem cấu hình và sơ đồ.', 'Choose a profile to view its configuration and diagram.'):
        l('Chưa có hồ sơ kết nối tại công trình này. Mở hồ sơ logger & mạng để khai báo.', 'No connection profiles at this site. Open logger & network profiles to add one.');
      configuration.replaceChildren(p(message,'field-help'));
      topology.replaceChildren(p(message,'field-help'));
      return;
    }
    const label=l('Chưa khai báo','Not declared');
    const address=profile?.address||'—';
    configuration.replaceChildren(facts([[l('Thiết bị','Equipment'),profile?deviceName(profile.device_id):null],
      [l('Kết nối khai báo','Declared connection'),profile?.connection],[l('Địa chỉ / cổng tại máy','Address / local port'),address],
      [l('Cổng TCP','TCP port'),profile?.port],[l('Địa chỉ Modbus','Modbus unit ID'),profile?.slave_id],
      [l('Tốc độ truyền khai báo','Declared baud rate'),profile?.baud],[l('Chẵn lẻ khai báo','Declared parity'),profile?.parity],
      [l('Cấp IP tự động (khai báo)','Automatic IP (declared)'),typeof profile?.dhcp==='boolean'?(profile.dhcp?l('Bật','On'):l('Tắt','Off')):null],
      [l('Ghi chú','Notes'),profile?.notes||null]]));
    const node=(glyph,title,detail)=>div('network-node',icon(glyph),e('b',title),p(detail,'field-help'));
    topology.replaceChildren(div('network-declared-link',node('device',l('Thiết bị','Equipment'),profile?deviceName(profile.device_id):label),
      div('network-link-label',e('span',profile?.connection||label),icon('arrowRight')),
      node('network',l('Hồ sơ đường truyền','Connection profile'),profile?.name||label)),
      p(l('Đường nét đứt thể hiện cấu hình đã khai báo. Trạng thái kết nối cần số liệu quan sát.', 'Dashed links show declared configuration. Connectivity requires observed data.'),'field-help'));
  };
  selection.onchange=()=>{ui.state.networkProfileSelection={siteId,id:selection.value};draw();};draw();
  const saved=card(l('Cấu hình mạng đã khai báo','Declared network configuration'),field(l('Hồ sơ kết nối','Connection profile'),selection),configuration,
    p(l('Đây là hồ sơ lưu trong SolarOne, không phải cấu hình vừa đọc từ thiết bị.','This is a SolarOne record, not configuration freshly read from equipment.'),'notice'),
    btn(l('Mở hồ sơ logger & mạng','Open logger & network profiles'),()=>{ui.state.site=siteId;return ui.go('devices','','network_profile');}));
  const security=card(l('Bảo mật & kết nối cloud','Security & cloud connection'),
    facts([[l('Chứng chỉ thiết bị','Device certificate'),null],[l('Hạn chứng chỉ','Certificate expiry'),null],[l('Đường hầm bảo mật','Secure tunnel'),null]]),
    p(l('Chưa có dữ liệu xác minh chứng chỉ và đường hầm của thiết bị.', 'Device certificate and tunnel verification are unavailable.'),'field-help'),
    btn(l('Quản lý tài khoản hãng','Manage vendor accounts'),()=>ui.go('settings','connections')));
  const serial=card(l('Đường truyền RS485','RS485 bus'),facts([[l('Tốc độ truyền đã quan sát','Observed baud rate'),bus.baudrate],
    [l('Kiểm tra chẵn lẻ','Parity'),bus.parity],[l('Điện trở cuối tuyến','Termination resistance'),bus.termination_resistor_ohm==null?null:number(bus.termination_resistor_ohm)+' Ω']]),
    p(l('Chưa hỗ trợ quét RS485 trực tiếp tại đây.', 'Direct RS485 scanning is unavailable here.'),'field-help'));
  const diagnostics=card(l('Chẩn đoán mạng','Network diagnostics'),
    facts([[l('Kết nối hiện tại','Current connectivity'),local.connected===true?l('Đã xác nhận','Confirmed'):local.connected===false?l('Mất kết nối','Disconnected'):l('Chưa xác định','Unknown')],
      [l('Độ trễ quan sát','Observed latency'),local.latency_ms==null?null:number(local.latency_ms)+' ms'],
      [l('Giao thức logger','Logger protocol'),logger.protocol],[l('Sê-ri logger','Logger serial'),logger.serial]]),
    table([l('Phép kiểm tra','Check'),l('Kết quả','Result')],['Ping','DNS',l('Internet','Internet'),l('Mất gói','Packet loss')].map(label=>[label,unknown()])),
    p(l('Cần bộ chẩn đoán tại trạm để thực hiện các phép kiểm tra này.', 'These checks require an on-site network diagnostic service.'),'field-help'));
  const firmware=card(l('Firmware & sự kiện','Firmware & events'),
    p(l('Xem phiên bản và lịch sử cập nhật trong hồ sơ bảo trì, hoặc mở nhật ký sự kiện.', 'Review versions and update history in maintenance records, or open the event journal.'),'field-help'),
    div('form-actions',btn(l('Bảo trì firmware','Firmware maintenance'),()=>ui.go('incidents','','firmware')),btn(l('Mở nhật ký','Open journal'),()=>ui.go('operations','journal','main'))));
  const onsite = div('stack',
    metricTiles(ui,[['server',l('Hồ sơ bộ thu thập','Collector records'),agents.length],['network',l('Hồ sơ kết nối','Connection profiles'),profiles.length],['device',l('Thiết bị trong công trình','Equipment at this site'),devices.length]]),
    div('network-reference-grid',div('stack',equipment,div('network-config-grid',saved,security),serial),div('stack',card(l('Sơ đồ kết nối khai báo','Declared connection diagram'),topology),diagnostics,firmware)));
  if (reported && !agents.length && !profiles.length) {
    const optional = e('details', '', 'card network-optional');
    optional.append(e('summary', l('Kết nối tại trạm · tùy chọn', 'On-site connections · optional')),
      p(l('Dữ liệu đang được lấy qua tài khoản hãng. Mở phần này khi cần cấu hình Local Agent hoặc kết nối thiết bị trực tiếp.',
        'Data is collected through the vendor account. Open this section to configure a Local Agent or a direct equipment connection.')), onsite);
    return div('stack network-reference', cloud, optional);
  }
  return div('stack network-reference', cloud, onsite);
}
