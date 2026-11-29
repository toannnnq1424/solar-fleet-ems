import { l } from './i18n.js';

export async function mapSettings(ui) {
  const {div,e,p,btn,card,input,select,field,api,go}=ui;
  let saved=await api('/admin/map-settings');
  const choices=[['google','Google Maps'],['osm','OpenStreetMap']];
  if(saved.provider==='offline')choices.push(['offline',l('Ngoại tuyến · Natural Earth','Offline · Natural Earth')]);
  const provider=select(choices,saved.provider);
  const key=input('password');key.autocomplete='new-password';key.spellcheck=false;
  key.placeholder=saved.configured?l('Đã lưu key · để trống để giữ nguyên','Key saved · leave blank to keep'):l('Dán Google Maps API key','Paste Google Maps API key');
  const status=p(saved.configured?l('Đã lưu API key','API key saved'):l('Chưa có API key','No API key saved'),'field-help');
  status.setAttribute('role','status');
  const keyField=field('Google Maps API key',key);
  const googleGuide=div('map-settings-guide');
  const osmGuide=div('map-settings-guide',e('h3','OpenStreetMap'),
    p(l('Bản đồ đường phố, kéo và thu phóng. Không cần API key; không có lớp vệ tinh.','Street map with pan and zoom. No API key required; no satellite layer.')),
    p(l('API key Google đã lưu được giữ nguyên và không gửi tới OpenStreetMap.','Any saved Google API key is retained and never sent to OpenStreetMap.')),
    p(l('OpenStreetMap nhận tọa độ nhà máy đang chọn, IP và tên miền ứng dụng. Không gửi tên nhà máy, số sê-ri hoặc số liệu điện.','OpenStreetMap receives selected plant coordinates, IP and app origin. Plant names, serial numbers and energy readings are not sent.')));
  const showProvider=()=>{
    const google=provider.value==='google';keyField.hidden=googleGuide.hidden=!google;key.disabled=!google;
    osmGuide.hidden=provider.value!=='osm';
    status.textContent=google?(saved.configured?l('Đã lưu API key','API key saved'):l('Chưa có API key','No API key saved')):
      provider.value==='osm'?l('Không cần API key. Bấm Lưu để áp dụng.','No API key required. Save to apply.'):l('Bản đồ ngoại tuyến hiện có.','Existing offline map.');
  };
  provider.onchange=()=>{key.value='';showProvider();};
  const save=btn(l('Lưu cấu hình bản đồ','Save map settings'),async()=>{
    if(provider.value==='google'&&!saved.configured&&!key.value.trim()){
      status.textContent=l('Nhập API key trước khi bật Google Maps.','Enter an API key before enabling Google Maps.');
      key.focus();return;
    }
    save.disabled=provider.disabled=key.disabled=true;
    try{
      const payload={provider:provider.value};if(provider.value==='google'&&key.value.trim())payload.api_key=key.value.trim();
      saved=await api('/admin/map-settings',payload);
      key.value='';key.placeholder=saved.configured?l('Đã lưu key · để trống để giữ nguyên','Key saved · leave blank to keep'):l('Dán Google Maps API key','Paste Google Maps API key');
      status.textContent=saved.provider==='google'?l('Đã lưu. Mở Bản đồ để kiểm tra Google Maps.','Saved. Open Map to verify Google Maps.'):
        saved.provider==='osm'?l('Đã lưu OpenStreetMap. Mở Bản đồ để xem.','OpenStreetMap saved. Open Map to view.'):l('Đã lưu chế độ bản đồ ngoại tuyến.','Offline map settings saved.');
    }catch(error){
      status.textContent=error.code==='invalid_google_maps_browser_key'?
        l('API key không đúng định dạng. Kiểm tra lại key trong Google Cloud.','Invalid API key format. Check the key in Google Cloud.'):
        l('Chưa lưu được cấu hình. Kiểm tra kết nối rồi thử lại.','Settings were not saved. Check your connection and try again.');
    }finally{save.disabled=provider.disabled=false;key.disabled=provider.value!=='google';}
  },'primary');
  const link=e('a',l('Hướng dẫn cấu hình Google Maps','Google Maps setup guide'));
  link.href='https://developers.google.com/maps/documentation/embed/get-api-key';link.target='_blank';link.rel='noopener noreferrer';
  googleGuide.append(e('h3',l('Thiết lập trong Google Cloud','Configure in Google Cloud')),
      p(l('1. Bật Maps Embed API và liên kết billing.','1. Enable Maps Embed API and link billing.')),
      p(l('2. Giới hạn key theo Website (HTTP referrers) và chỉ Maps Embed API.','2. Restrict the key to Websites (HTTP referrers) and Maps Embed API only.')),
      p(l('Website hiện tại: ','Current website: ')+location.origin+'/*'),
      p(l('Key được mã hóa khi lưu, nhưng là browser key: người dùng đã đăng nhập có thể xem nó khi tải bản đồ. Không dùng server key hoặc key không giới hạn.','The key is encrypted at rest but is a browser key: authenticated users can inspect it when loading maps. Do not use a server key or an unrestricted key.')),
      p(l('Google nhận tọa độ nhà máy đang chọn, IP và tên miền ứng dụng. Không gửi số sê-ri hoặc số liệu điện.','Google receives the selected plant coordinates, IP and app origin. Serial numbers and energy measurements are not sent.')),link);
  showProvider();
  return card(l('Nhà cung cấp bản đồ','Map provider'),div('map-settings-grid',div('stack',field(l('Nhà cung cấp bản đồ','Map provider'),provider),keyField,status,
    div('row',save,btn(l('Mở Bản đồ','Open Map'),()=>go('plants','','map')))),googleGuide,osmGuide));
}
