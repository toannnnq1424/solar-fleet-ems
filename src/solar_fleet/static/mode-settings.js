import {date,l,number} from './i18n.js';
import {icon} from './icons.js';
import {receiptView,vendorReceiptFresh} from './vendor-freshness.js';

const kinds={self_use:['Tự dùng','Self use','home'],backup:['Chế độ dự phòng','Backup mode','shield'],
  tou:['TOU','TOU','calendar'],peak_shaving:['Peak Shaving','Peak Shaving','gridTower'],
  delayed_charge:['Sạc thông minh','Smart charging','battery'],off_grid:['Ngoài lưới','Off grid','gridTower']};
const states={enabled:['Bật','On'],disabled:['Tắt','Off'],unknown:['Chưa xác định','Unknown'],default:['Mặc định','Default']};
const dayNames=[['CN','Sun'],['T2','Mon'],['T3','Tue'],['T4','Wed'],['T5','Thu'],['T6','Fri'],['T7','Sat']];
const monthNames=[['Th1','Jan'],['Th2','Feb'],['Th3','Mar'],['Th4','Apr'],['Th5','May'],['Th6','Jun'],['Th7','Jul'],['Th8','Aug'],['Th9','Sep'],['Th10','Oct'],['Th11','Nov'],['Th12','Dec']];
const val=(n,unit)=>typeof n==='number'&&Number.isFinite(n)?number(n,2)+' '+unit:'—';
const modeTitle=kind=>l(...kinds[kind].slice(0,2));

function configurationChanges(previous,current) {
  const changes=[];
  const add=(label,before,after,format=String)=>{
    if(before!=null&&after!=null&&JSON.stringify(before)!==JSON.stringify(after))
      changes.push([label,format(before),format(after)]);
  };
  const toggle=value=>l(...states[value?'enabled':'disabled']);
  const calendar=(values,names)=>values.map(value=>names[value]?l(...names[value]):'—').join(', ')||l('Chưa đặt','Not set');
  for(const mode of current.modes){
    const old=previous.modes.find(row=>row.kind===mode.kind);
    if(!old)continue;
    if(old.state!=='unknown'&&mode.state!=='unknown')
      add(modeTitle(mode.kind),old.state,mode.state,state=>l(...states[state]));
    if(mode.kind==='backup'){
      add(l('Dự phòng · Sạc từ lưới','Backup · Grid charging'),old.grid_charge_enabled,mode.grid_charge_enabled,toggle);
      add(l('Dự phòng · Công suất sạc','Backup · Charging power'),old.grid_charge_power_pct,mode.grid_charge_power_pct,n=>val(n,'%'));
    }
  }
  for(const slot of current.slots){
    const old=previous.slots.find(row=>row.kind===slot.kind&&row.number===slot.number);
    if(!old)continue;
    const prefix=modeTitle(slot.kind)+' · '+l('Nhóm ','Group ')+number(slot.number,0)+' · ';
    add(prefix+l('Trạng thái','Status'),old.enabled,slot.enabled,toggle);
    add(prefix+l('Thời gian','Time'),old.start&&old.end?[old.start,old.end]:null,
      slot.start&&slot.end?[slot.start,slot.end]:null,range=>range.join(' – '));
    for(const [key,label,names] of [['weekdays',l('Ngày','Days'),dayNames],['months',l('Tháng','Months'),monthNames]]){
      const ordered=row=>Array.isArray(row[key])?[...row[key]].sort((a,b)=>a-b):null;
      add(prefix+label,ordered(old),ordered(slot),values=>calendar(values,names));
    }
    const direction=value=>value==='charge'?l('Sạc','Charge'):l('Xả','Discharge');
    add(prefix+l('Chế độ sạc/xả','Charge/discharge'),old.direction,slot.direction,direction);
    for(const [key,label,unit] of [['power_pct',l('Công suất','Power'),'%'],
      ['import_limit_kw',l('Giới hạn mua điện','Import limit'),'kW'],['soc_pct','SOC','%']])
      add(prefix+label,old[key],slot[key],n=>val(n,unit));
  }
  return changes;
}

// Reported configuration is inspectable; choosing a card is never a command.
export function configuredModes(ui,deviceId,{autoRead=false}={}) {
  const {e,div,p,btn,api,table}=ui;
  const root=e('details','','mode-settings-panel');
  const summary=e('summary');summary.append(icon('settings'),e('span',l('Chế độ làm việc','Work modes')));
  const status=p(l('Chưa đọc cấu hình.','Configuration not read.'),'small');status.setAttribute('role','status');
  const content=div('mode-settings-content');
  const context=()=>JSON.stringify([ui.state?.epoch,ui.state?.site,ui.state?.me?.user]);
  const owner=context();
  let busy=false, previous=null, selected;
  async function loadModeSettings(){
    if(busy||!root.isConnected)return;
    if(context()!==owner){content.replaceChildren();status.textContent=l('Phạm vi đã đổi. Mở lại thiết bị.','The scope changed. Reopen the equipment.');return;}
    busy=true;read.disabled=true;content.replaceChildren();status.textContent=l('Đang đọc…','Reading…');
    try {
      const data=await api('/devices/'+encodeURIComponent(deviceId)+'/mode-settings',{});
      if(!root.isConnected)return;
      if(context()!==owner){content.replaceChildren();status.textContent=l('Phạm vi đã đổi. Mở lại thiết bị.','The scope changed. Reopen the equipment.');return;}
      const reasons={adapter_feature_not_implemented:['Kết nối này chưa hỗ trợ đọc cấu hình chế độ.','Mode settings are not available for this connection.'],
        remote_target_unverified:['Chưa xác định được thiết bị đích cho cấu hình.','The configuration target could not be verified.'],
        scheme_unverified:['Phiên bản chế độ này chưa được hỗ trợ.','This work-mode version is not supported yet.'],
        no_visible_modes:['Hãng chưa công bố nhóm chế độ cho thiết bị.','No visible work modes were reported for this device.']};
      if(Object.hasOwn(reasons,data.reason)){status.textContent=l(...reasons[data.reason]);return;}
      if(data.device_id!==deviceId || data.quality!=='VENDOR_REPORTED' || data.source_timestamp!==null || data.control_eligible!==false ||
        !Array.isArray(data.modes) || data.modes.length>6 || new Set(data.modes.map(m=>m.kind)).size!==data.modes.length ||
        data.modes.some(m=>!Object.hasOwn(kinds,m.kind)||!Object.hasOwn(states,m.state)) || !Array.isArray(data.slots) || data.slots.length>14)
        throw new Error('invalid_mode_settings');
      const comparable=previous&&vendorReceiptFresh(data)&&
        Date.parse(data.received_at)>Date.parse(previous.received_at);
      const changes=comparable?configurationChanges(previous,data):[];
      const previousTime=comparable?previous.received_at:null;
      if(vendorReceiptFresh(data)&&(!previous||Date.parse(data.received_at)>Date.parse(previous.received_at)))previous=data;
      if(!data.modes.some(mode=>mode.kind===selected))
        selected=data.modes.find(mode=>mode.state==='enabled')?.kind || data.modes[0]?.kind;
      let fresh=false;
      const choices=div('configured-mode-choices'),detail=div('configured-mode-detail');
      const comparison=div('configured-mode-comparison');
      choices.setAttribute('role','group');choices.setAttribute('aria-label',l('Chọn chế độ để xem','Choose a mode to inspect'));
      const buttons=[];
      const field=(label,text)=>div('configured-mode-fact',e('span',label,'small muted'),e('strong',text));
      const draw=()=>{
        status.textContent=!fresh?l('Cần cập nhật cấu hình.','Refresh settings to update.'):changes.length
          ? l('Có thay đổi so với lần đọc trước.','Changes since the previous read.')
          : l('Hãng báo cáo','Vendor reported');
        comparison.hidden=!fresh||!changes.length;
        for(const [button,mode,label] of buttons){
          button.setAttribute('aria-pressed',String(selected===mode.kind));
          label.dataset.state=fresh?mode.state:'unknown';
          label.textContent=l(...states[label.dataset.state]);
        }
        const mode=data.modes.find(m=>m.kind===selected);detail.replaceChildren();if(!mode)return;
        detail.append(e('h3',l(...kinds[mode.kind].slice(0,2))));
        if(mode.kind==='backup')detail.append(div('configured-mode-facts',
          field(l('Sạc từ lưới','Grid charging'),fresh&&typeof mode.grid_charge_enabled==='boolean'?l(...states[mode.grid_charge_enabled?'enabled':'disabled']):'—'),
          field(l('Công suất sạc theo định mức','Charging power / rated output'),fresh?val(mode.grid_charge_power_pct,'%'):'—')));
        const rows=data.slots.filter(s=>s.kind===mode.kind);
        const show=rows.filter(s=>s.configured===true),incomplete=rows.filter(s=>s.configured===null);
        const renderRows=slots=>{
          const headings=[l('Nhóm làm việc','Work group'),l('Trạng thái','State'),l('Thời gian','Time'),
            l('Theo tuần','Weekdays'),l('Theo tháng','Months'),l('Công suất / giới hạn','Power / limit'),'SOC'];
          const rows=table(headings,slots.map(s=>[
          String(s.number),fresh&&typeof s.enabled==='boolean'?l(...states[s.enabled?'enabled':'disabled']):'—',
          fresh?[s.start||'—',s.end||'—'].join(' – '):'—',
          fresh&&Array.isArray(s.weekdays)?(s.weekdays.length===7&&new Set(s.weekdays).size===7&&s.weekdays.every(d=>dayNames[d])
            ?l('Mỗi ngày','Every day'):s.weekdays.map(d=>dayNames[d]?l(...dayNames[d]):'—').join(', ')||l('Chưa đặt','Not set')):'—',
          fresh&&Array.isArray(s.months)?(s.months.length===12&&new Set(s.months).size===12&&s.months.every(m=>monthNames[m])
            ?l('Cả năm','All year'):s.months.map(m=>monthNames[m]?l(...monthNames[m]):'—').join(', ')||l('Chưa đặt','Not set')):'—',
          fresh?(s.kind==='peak_shaving'?val(s.import_limit_kw,'kW'):
            [s.direction?l(...(s.direction==='charge'?['Sạc','Charge']:['Xả','Discharge'])):'',val(s.power_pct,'%'),
              s.power_basis==='export'||s.kind==='delayed_charge'?l('Giới hạn phát lưới','Export limit'):''].filter(Boolean).join(' · ')):'—',
          fresh?val(s.soc_pct,'%'):'—']));
          rows.classList.add('responsive-record-table');
          rows.querySelectorAll('tr').forEach((row,index)=>{
            row.classList.add(index?'record-row':'record-header');
            if(index)[...row.cells].forEach((cell,column)=>{cell.dataset.label=headings[column];});
          });
          return rows;
        };
        if(['tou','peak_shaving','delayed_charge'].includes(mode.kind)){
          detail.append(show.length?renderRows(show):p(l('Chưa có khung giờ hoàn chỉnh.','No complete time slots reported.'),'muted'));
          if(incomplete.length){const unknown=e('details','','reading-details');unknown.append(e('summary',l('Khung giờ chưa đủ dữ liệu','Incomplete time slots')+' ('+incomplete.length+')'),renderRows(incomplete));detail.append(unknown);}
        }
      };
      for(const mode of data.modes){const title=kinds[mode.kind],label=e('small'),b=btn('',()=>{selected=mode.kind;draw();},'configured-mode-choice');
        b.append(icon(title[2]),e('strong',l(...title.slice(0,2))),label);b.setAttribute('aria-label',l('Xem chế độ: ','Inspect mode: ')+l(...title.slice(0,2)));
        buttons.push([b,mode,label]);choices.append(b);}
      const receipt=receiptView(data,current=>{fresh=current;draw();},'configured-mode-receipt');
      if(changes.length)comparison.append(table([l('Thiết lập','Setting'),
        l('Trước','Before')+' · '+date(previousTime),l('Sau','After')+' · '+date(data.received_at)],changes));
      receipt.append(comparison,choices,detail);content.append(receipt);
    } catch {if(root.isConnected){content.replaceChildren();status.textContent=l('Chưa đọc được cấu hình. Thử lại sau.','Could not read settings. Try again later.');}}
    finally {busy=false;read.disabled=false;}
  }
  const read=btn(l('Đọc cấu hình chế độ','Read mode settings'),loadModeSettings,'secondary');
  root.append(summary,div('mode-settings-toolbar',status,read),content);
  if(autoRead){
    function initialRead(){
      if(!root.open||!root.isConnected)return;
      root.removeEventListener('toggle',initialRead);
      void loadModeSettings();
    }
    root.addEventListener('toggle',initialRead);
  }
  return root;
}
