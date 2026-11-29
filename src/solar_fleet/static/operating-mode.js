import {l} from './i18n.js';
import {icon} from './icons.js';
import {receiptView} from './vendor-freshness.js';

const labels={
  ai:['AI','AI'],self_use:['Tự dùng','Self use'],
  pv_priority_charging:['Ưu tiên PV sạc pin','PV charging priority'],
  pv_priority_export:['Ưu tiên PV phát lưới','PV export priority'],
  priority_import:['Ưu tiên mua điện','Import priority'],priority_export:['Ưu tiên bán điện','Export priority'],
  energy_saving:['Tiết kiệm năng lượng','Energy saving'],off_grid:['Ngoài lưới','Off grid'],
  battery_standby:['Pin chờ','Battery standby'],import:['Mua điện','Import'],export:['Bán điện','Export'],
  battery_charging:['Sạc pin','Battery charging'],battery_discharging:['Xả pin','Battery discharging'],
  backup:['Chế độ dự phòng','Backup mode'],tou:['TOU','TOU'],delayed_charge:['Sạc trễ','Delayed charging'],
  peak_shaving:['Peak Shaving','Peak Shaving'],pv_priority_export_power:['Ưu tiên công suất PV phát lưới','PV export power priority'],
  forced_shutdown_standby:['Chờ sau lệnh dừng','Forced shutdown standby'],
};

// Display read scoped to the selected device.
export function operatingMode(ui,deviceId,{autoRead=false}={}) {
  const {e,div,p,btn,api}=ui;
  const value=e('strong',l('Chưa đọc chế độ','Mode not read'),'operating-mode-value');
  const status=p('','small muted');status.setAttribute('role','status');
  const result=div('operating-mode-receipt');
  let busy=false;
  const context=()=>JSON.stringify([ui.state?.epoch,ui.state?.site,ui.state?.me?.user?.id]);
  const owner=context();
  async function loadMode(){
    if(busy||!root.isConnected||context()!==owner)return;
    busy=true;read.disabled=true;status.textContent=l('Đang đọc…','Reading…');
    result.replaceChildren();value.textContent='—';
    try {
      const data=await api('/devices/'+encodeURIComponent(deviceId)+'/operating-mode',{});
      if(!root.isConnected||context()!==owner)return;
      if(data.reason==='adapter_feature_not_implemented'){
        status.textContent=l('Kết nối này chưa hỗ trợ đọc chế độ.','Mode reads are not available for this connection.');
        return;
      }
      if(data.device_id!==deviceId || data.quality!=='VENDOR_REPORTED' || data.control_eligible!==false || data.source_timestamp!==null)
        throw new Error('invalid_mode_report');
      const label=Object.hasOwn(labels,data.mode)?l(...labels[data.mode]):null;
      const receipt=receiptView(data,fresh=>{
        value.textContent=fresh&&label?label:l('Chưa xác định','Unknown');
        status.textContent=fresh?(label?l('Hãng báo cáo','Vendor reported'):l('Hãng chưa trả về chế độ nhận diện được.','No recognized mode returned.')):
          l('Cần cập nhật chế độ.','Refresh the mode to update.');
      },'operating-mode-source');
      result.append(receipt);
    } catch {
      if(root.isConnected){value.textContent='—';result.replaceChildren();status.textContent=l('Chưa đọc được chế độ. Thử lại sau.','Could not read the mode. Try again later.');}
    } finally {busy=false;read.disabled=false;}
  }
  const read=btn(l('Đọc chế độ','Read mode'),loadMode,'secondary');
  const root=div('operating-mode-read',div('operating-mode-icon',icon('activity')),
    div('operating-mode-copy',e('span',l('Chế độ vận hành','Operating mode'),'small muted'),value,status,result),read);
  if(autoRead){
    const ready=new ResizeObserver(()=>{
      if(!root.isConnected||!root.getClientRects().length)return;
      ready.disconnect();
      void loadMode();
    });
    ready.observe(root);
  }
  return root;
}
