import { l } from './i18n.js';
import { icon } from './icons.js';
import { geographicMap, validPosition } from './geographic-map.js';

// Cross-origin frame load is not proof that tiles or an API key are valid.
// Describe the wait, leave provider errors inside the frame, and never retry
// automatically or replace the selected plant/camera during receipt updates.
function embedViewport(ui, frame, provider, reload) {
  const {div, p, btn} = ui;
  const message = p('', 'map-embed-message');
  message.setAttribute('role', 'status');
  let timer;
  const retry = btn(l('Thử lại', 'Try again'), reload);
  const status = div('map-embed-status', message, retry);
  const viewport = div('map-embed-viewport', frame, status);
  const start = () => {
    clearTimeout(timer);
    status.hidden = false;
    retry.hidden = true;
    message.textContent = l('Đang mở ', 'Opening ') + provider + '…';
    timer = setTimeout(() => {
      if (!viewport.isConnected) return;
      message.textContent = l('Bản đồ đang tải lâu hơn dự kiến.', 'The map is taking longer to open.');
      retry.hidden = false;
    }, 12000);
  };
  frame.addEventListener('load', () => { clearTimeout(timer); status.hidden = true; });
  frame.addEventListener('error', () => {
    clearTimeout(timer);
    message.textContent = l('Chưa mở được khung bản đồ.', 'Could not open the map frame.');
    status.hidden = false;
    retry.hidden = false;
  });
  return {viewport, start};
}

// Provider interface: inventory, selection and metrics do not depend on Google.
// Embed's selected-plant view is deliberately not presented as a fleet cluster map.
export function providerMap(ui, sites, selectedId, onSelect, state, config) {
  if(config.provider==='offline')return geographicMap(ui,sites,selectedId,onSelect,state);
  if(config.provider==='osm')return openStreetMap(ui,sites,selectedId);
  const {div,e,p,btn,select,field,go}=ui;
  const selected=sites.find(site=>site.id===selectedId);
  const root=div('google-map-frame');
  if(!config.configured||!config.browser_key){
    root.append(div('map-provider-empty',icon('map'),e('h3',l('Kết nối Google Maps','Connect Google Maps')),
      p(l('Admin thêm API key để hiển thị bản đồ đường phố và vệ tinh.','An administrator can add an API key to show street and satellite maps.'))));
    if(ui.admin())root.firstChild.append(btn(l('Cài đặt Google Maps','Google Maps settings'),()=>go('settings','maps'),'primary'));
    return root;
  }
  if(!selected||!validPosition(selected)){
    root.append(div('map-provider-empty',icon('map'),e('h3',l('Chưa có tọa độ hợp lệ','No valid coordinates')),
      p(l('Chọn nhà máy có GPS hoặc cập nhật vị trí trong hồ sơ.','Select a plant with GPS or update its location in the plant profile.'))));
    return root;
  }
  const kind=select([['roadmap',l('Đường phố','Street map')],['satellite',l('Vệ tinh','Satellite')]],state.maptype||'roadmap');
  const frame=e('iframe','','google-map-embed');
  frame.title=l('Google Maps · Nhà máy đang chọn','Google Maps · Selected plant');
  frame.referrerPolicy='strict-origin-when-cross-origin';
  frame.allowFullscreen=true;
  const embed=embedViewport(ui,frame,'Google Maps',()=>load());
  const load=()=>{
    embed.start();
    state.maptype=kind.value;
    const location=selected.latitude+','+selected.longitude;
    const params=new URLSearchParams({key:config.browser_key,q:location,center:location,
      zoom:'15',maptype:kind.value,language:l('vi','en')});
    frame.src='https://www.google.com/maps/embed/v1/place?'+params;
  };
  kind.onchange=load;
  const toolbar=div('google-map-toolbar',div('stack gap-none',e('b',selected.name),e('small',l('Vị trí nhà máy đang chọn','Selected plant location'),'muted')),
    field(l('Nền bản đồ','Map background'),kind),btn(l('Về vị trí nhà máy','Recenter plant'),load));
  root.append(toolbar,embed.viewport);
  const help=e('details','','google-map-help');
  help.append(e('summary',l('Bản đồ không hiển thị?','Map not displaying?')),
    p(l('Kiểm tra Maps Embed API, billing và giới hạn website của key trong Google Cloud. Bản đồ bị Google từ chối sẽ hiển thị lỗi ngay trong khung; SolarOne không xem được nội dung khung bên ngoài.','Check Maps Embed API, billing and website restrictions in Google Cloud. Google displays key errors inside its frame; SolarOne cannot inspect third-party frame contents.'),'field-help'));
  if(ui.admin())help.append(btn(l('Cài đặt Google Maps','Google Maps settings'),()=>go('settings','maps')));
  root.append(help);load();
  return root;
}

function openStreetMap(ui, sites, selectedId) {
  const {div,e,p,btn,go}=ui;
  const selected=sites.find(site=>site.id===selectedId);
  const root=div('google-map-frame osm-map-frame');
  if(!selected||!validPosition(selected)){
    root.append(div('map-provider-empty',icon('map'),e('h3',l('Chưa có tọa độ hợp lệ','No valid coordinates')),
      p(l('Chọn nhà máy có GPS hoặc cập nhật vị trí trong hồ sơ.','Select a plant with GPS or update its location in the plant profile.'))));
    return root;
  }
  const frame=e('iframe','','google-map-embed osm-map-embed');
  frame.title=l('OpenStreetMap · Nhà máy đang chọn','OpenStreetMap · Selected plant');
  frame.referrerPolicy='strict-origin-when-cross-origin';frame.allowFullscreen=true;
  const embed=embedViewport(ui,frame,'OpenStreetMap',()=>load());
  const load=()=>{
    embed.start();
    const lat=selected.latitude,lon=selected.longitude;
    const centerLat=Math.max(-85.04,Math.min(85.04,lat));
    const centerLon=Math.max(-179.99,Math.min(179.99,lon));
    const params=new URLSearchParams({bbox:[centerLon-.01,centerLat-.006,centerLon+.01,centerLat+.006].join(','),
      layer:'mapnik',marker:lat+','+lon});
    frame.src='https://www.openstreetmap.org/export/embed.html?'+params;
  };
  const attribution=e('a','© OpenStreetMap contributors');
  attribution.href='https://www.openstreetmap.org/copyright';attribution.target='_blank';attribution.rel='noopener noreferrer';
  const help=e('details','','google-map-help');
  help.append(e('summary',l('Thông tin bản đồ','Map information')),
    p(l('OpenStreetMap nhận tọa độ đang xem, IP và tên miền ứng dụng. Không gửi API key Google, tên nhà máy, số sê-ri hoặc số liệu điện. Không có lớp vệ tinh; khả năng tải phụ thuộc dịch vụ bản đồ.',
      'OpenStreetMap receives viewed coordinates, IP and app origin. Google API keys, plant names, serial numbers and energy readings are not sent. No satellite layer; availability depends on the map service.')));
  if(ui.admin())help.append(btn(l('Cài đặt bản đồ','Map settings'),()=>go('settings','maps')));
  root.append(div('google-map-toolbar',div('stack gap-none',e('b',selected.name),e('small','OpenStreetMap','muted')),
    btn(l('Về vị trí nhà máy','Recenter plant'),load)),embed.viewport,div('google-map-toolbar',attribution),help);
  load();return root;
}
