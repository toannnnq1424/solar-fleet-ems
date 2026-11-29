import { date, l, t, number } from './i18n.js';
import { plantMedia } from './plant-media.js';
import { validPosition } from './geographic-map.js';
import { providerMap } from './map-provider.js';
import { clockView, lastVendorMeasurement, measurementFresh, receiptView, vendorMeasurementFresh } from './vendor-freshness.js';
import { attachSystemReadingRefresh } from './topology-view.js';
import { accountConnectionBadge, paintStatusBadge, plantDisplayStatus, statusView } from './account-connection-state.js';

const measurement=(value,unit)=>Number.isFinite(value)?number(value)+' '+unit:'—';
const sourceLabel=value=>value==='VENDOR_REPORTED'?l('Hãng báo cáo','Vendor reported'):value==='CANONICAL'?l('Số đo chuẩn hóa','Normalized readings'):value==='DECLARED'?l('Hồ sơ khai báo','Declared record'):l('Chưa rõ nguồn','Source unavailable');

export async function renderGisMapWorkspace(ui) {
  const {state,div,e,p,btn,card,input,select,field,api,go}=ui;
  const [data,config]=await Promise.all([api('/fleet/map-data'),api('/maps/config')]);
  const search=input('search');
  search.placeholder=l('Tên, địa chỉ hoặc hãng…','Name, address or vendor…');
  const scopePlants=data.plants.filter(s=>!state.site||s.id===state.site);
  const vendors=()=>Array.from(new Set(scopePlants.map(s=>s.vendor).filter(Boolean))).sort().map(v=>[v,v]);
  const statuses=()=>Array.from(new Map(scopePlants.map(site=>{
    const view=plantDisplayStatus(site);return [view.state,view.label];
  })));
  const allVendors=['',l('Tất cả hãng','All vendors')], allStatuses=['',l('Tất cả trạng thái','All statuses')];
  const vendor=select([allVendors,...vendors()]);
  const status=select([allStatuses,...statuses()]);
  const viewState={};
  let readingSlots=[], valueSlots=[], statusSlots=[];
  const powerValue=site=>{
    const slot=e('span');
    const renderPower=()=>{
      const value=e('span');
      const owner=statusView(()=>{
        const current=site.power_source==='VENDOR_REPORTED'
          ? vendorMeasurementFresh(site.power_reading) : measurementFresh(site.power_reading);
        const last=lastVendorMeasurement(site.vendor_power_reading);
        const text=current ? measurement(site.current_power_kw,'kW') : last
          ? measurement(site.vendor_power_reading.kw,'kW')+' · '+l('Số gần nhất','Last reading') : '—';
        if(value.textContent!==text)value.textContent=text;
        value.title=last && !current ? date(last) : '';
      });
      owner.append(value);return owner;
    };
    slot.append(renderPower());readingSlots.push({slot,render:renderPower});return slot;
  };
  const yieldValue=site=>{
    const slot=e('span');
    const renderYield=()=>{
      const value=e('span');
      const render=fresh=>{value.textContent=measurement(fresh?site.today_yield_kwh:null,'kWh');};
      const owner=site.yield_calendar_day ? receiptView(site.vendor_reading, render, '')
        : clockView(site.vendor_reading, status=>render(status==='CURRENT'));
      owner.append(value);return owner;
    };
    slot.append(renderYield());readingSlots.push({slot,render:renderYield});return slot;
  };
  const valueSlot=render=>{
    const value=e('span',render());valueSlots.push({value,render});return value;
  };
  const siteStatus=site=>{
    const value=ui.badge('');
    const owner=statusView(()=>paintStatusBadge(value,plantDisplayStatus(site)));
    owner.append(value);statusSlots.push(owner);return owner;
  };
  const out=div('map-reference-layout');
  const counts=div('map-result-count');
  counts.setAttribute('role','status');
  let selectedId=(scopePlants.find(validPosition) || scopePlants[0])?.id;
  const siteList=div('map-site-list');
  const directory=card(l('Danh sách nhà máy','Plant directory'),siteList);
  directory.classList.add('map-directory');
  const detail=card(l('Thông tin nhà máy','Plant information'));
  detail.classList.add('map-site-detail');
  const detailContent=div('stack'), emptyDirectory=p(l('Không có nhà máy phù hợp với bộ lọc.','No plants match these filters.'),'empty-state');
  directory.append(emptyDirectory);detail.append(detailContent);
  const mapCanvas=div('map-canvas');
  out.append(directory,mapCanvas,detail);
  let map, mapKey;
  const open=s=>{state.site=s.id;go('overview');};
  const matchingPlants=()=>{
    const query=search.value.trim().toLocaleLowerCase();
    return scopePlants.filter(s=>(!vendor.value||s.vendor===vendor.value)&&(!status.value||plantDisplayStatus(s).state===status.value)&&(s.name+' '+(s.address||'')+' '+(s.vendor||'')).toLocaleLowerCase().includes(query));
  };
  const draw=(focusTarget=null)=>{
    readingSlots=[];valueSlots=[];statusSlots=[];
    const rows=matchingPlants();
    if(!rows.some(s=>s.id===selectedId))selectedId=rows[0]?.id;
    const selected=rows.find(s=>s.id===selectedId);
    const located=rows.filter(validPosition).length;
    counts.replaceChildren(e('b',rows.length+' / '+scopePlants.length+' '+l('nhà máy','plants')),e('span',located+' '+l('có GPS','with GPS')+' · '+(rows.length-located)+' '+l('chưa có GPS','without GPS')));
    const choose=(id,fromDirectory=false)=>{
      selectedId=id;
      if(fromDirectory)viewState.focusId=id;
      draw(fromDirectory?'directory':'marker');
    };
    // Retain an unchanged embed/SVG. Moving an iframe through replaceChildren,
    // even as the same JS node, reloads its cross-origin camera and disclosures.
    const selectedLocation=selected?[selected.id,selected.latitude,selected.longitude]:null;
    const nextMapKey=JSON.stringify(config.provider==='offline'
      ?[config.provider,selectedId,rows.map(s=>[s.id,s.latitude,s.longitude])]
      :[config.provider,selectedLocation]);
    if(nextMapKey!==mapKey){
      map=providerMap(ui,rows,selectedId,id=>choose(id),viewState,config);
      mapKey=nextMapKey;mapCanvas.replaceChildren(map);
    }
    const oldScroll=siteList.scrollTop;
    siteList.replaceChildren(...rows.map(s=>{
      const item=btn('',()=>choose(s.id,true),'map-site-button');
      item.dataset.siteId=s.id;
      item.setAttribute('aria-pressed',String(s.id===selectedId));
      item.append(div('map-site-heading',plantMedia(ui,state.fleet.sites.find(v=>v.id===s.id)||s,true,{variant:'fleet'}),div('stack gap-none',e('b',s.name),e('small',s.vendor||l('Chưa khai báo hãng','Vendor not recorded'),'muted'))),
        div('map-site-reading',e('span',l('Công suất','Power')),e('strong',powerValue(s))),
        div('map-site-state',siteStatus(s),accountConnectionBadge(ui,()=>s.cloud_connections||[]),e('small',validPosition(s)?l('Có GPS','GPS located'):l('Chưa có vị trí GPS','GPS unavailable'),'muted')));
      return item;
    }));
    siteList.scrollTop=oldScroll;emptyDirectory.hidden=!!rows.length;
    detailContent.replaceChildren();
    if(selected){
      const site=state.fleet.sites.find(s=>s.id===selected.id)||selected;
      const metric=(label,value)=>div('map-detail-metric',e('span',label),e('b',value));
      const provenance=e('details','','map-provenance');
      provenance.append(e('summary',l('Nguồn dữ liệu','Data sources')),
        p(valueSlot(()=>l('Công suất: ','Power: ')+sourceLabel(selected.power_source)+'. '+l('Sản lượng: ','Generation: ')+sourceLabel(selected.yield_source)+'.'),'field-help'),
        p(l('Vĩ độ: ','Latitude: ')+sourceLabel(selected.metadata_sources?.latitude)+'. '+l('Kinh độ: ','Longitude: ')+sourceLabel(selected.metadata_sources?.longitude)+'.','field-help'),
        p(l('—: chưa có số liệu. Có số đo không xác nhận kết nối trực tuyến.','— means unavailable. Available readings do not establish online connectivity.'),'field-help'));
      const focus=btn(l('Định vị trên bản đồ','Locate on map'),()=>{viewState.focusId=selected.id;mapKey=null;draw('map');});
      focus.disabled=!validPosition(selected);
      detailContent.append(div('map-detail-heading',plantMedia(ui,site,true),div('stack gap-none',e('h3',selected.name),p(selected.vendor||l('Chưa khai báo hãng','Vendor not recorded')))),
        siteStatus(selected),p(selected.address||l('Chưa có địa chỉ','Address not recorded'),'map-detail-address'),
        div('fact',e('span',l('Kết nối Cloud','Cloud connection')),accountConnectionBadge(ui,()=>selected.cloud_connections||[])),
        div('map-detail-metrics',metric(l('Công suất hiện tại','Current power'),powerValue(selected)),metric(l('Sản lượng hôm nay','Generation today'),yieldValue(selected))),
        div('fact',e('span',l('Công suất khai báo','Declared capacity')),e('b',measurement(selected.capacity_kwp,'kWp'))),
        div('fact',e('span',l('Cảnh báo đang mở','Open alerts')),e('b',valueSlot(()=>Number.isFinite(selected.alert_count)?number(selected.alert_count):'—'))),
        div('fact',e('span','GPS'),e('b',validPosition(selected)?number(selected.latitude,4)+', '+number(selected.longitude,4):l('Chưa có GPS hợp lệ','No valid GPS'))),
        div('map-detail-actions',focus,btn(l('Mở nhà máy','Open plant'),()=>open(selected),'primary')),provenance);
      if(ui.admin())detailContent.append(btn(l('Chỉnh sửa hồ sơ','Edit plant information'),()=>ui.siteForm(site)));
    }else detailContent.append(p(l('Không có nhà máy phù hợp.','No matching plants.'),'empty-state'));
    if(focusTarget==='directory')directory.querySelector('[aria-pressed="true"]')?.focus({preventScroll:true});
    if(focusTarget==='marker')map.querySelector('.geo-marker.selected')?.focus({preventScroll:true});
    if(focusTarget==='map')map.querySelector('svg,iframe')?.focus({preventScroll:true});
  };
  const filter=()=>{delete viewState.focusId;draw();};
  const reset=btn(l('Xóa bộ lọc','Clear filters'),()=>{search.value='';vendor.value='';status.value='';filter();});
  search.oninput=filter;vendor.onchange=filter;status.onchange=filter;draw();
  const disclosure=e('details','','map-workspace-help');
  const mapInfo={
    google:[l('Google Maps · Vị trí nhà máy','Google Maps · Plant location'),
      l('Chọn nhà máy trong danh sách để xem vị trí trên Google Maps. Google nhận tọa độ và IP; không nhận số sê-ri hoặc số liệu điện.','Select a plant from the directory to view its location on Google Maps. Google receives coordinates and IP, not serial numbers or energy readings.')],
    osm:[l('OpenStreetMap · Vị trí nhà máy','OpenStreetMap · Plant location'),
      l('Bản đồ đường phố trực tuyến, không cần API key. OpenStreetMap nhận tọa độ đang xem, IP và tên miền ứng dụng; không nhận tên nhà máy, số sê-ri, số liệu điện hoặc API key Google. Không có lớp vệ tinh.',
        'Online street map, no API key required. OpenStreetMap receives viewed coordinates, IP and app origin, not plant names, serial numbers, energy readings or Google API keys. No satellite layer.')],
    offline:[l('Bản đồ ngoại tuyến · Cách sử dụng','Offline map · About & controls'),
      l('Bờ biển Natural Earth tổng quát, không phải bản đồ đường phố. Kéo hoặc dùng phím mũi tên để di chuyển, +/− để thu phóng.','Generalized Natural Earth coastlines, not a street map. Drag or use arrow keys to pan, +/− to zoom.')],
  }[config.provider] || [];
  disclosure.append(e('summary',mapInfo[0]),p(mapInfo[1],'field-help'));
  if(ui.admin())disclosure.append(btn(l('Cài đặt bản đồ','Map settings'),()=>go('settings','maps')));
  const root=div('stack map-workspace-root',div('map-query-panel',div('map-filters',field(l('Tìm nhà máy','Find a plant'),search),field(l('Hãng','Vendor'),vendor),field(t('status'),status),reset),div('map-workspace-meta',counts,disclosure)),out);
  const scope=state.site;
  const siteIds=scopePlants.map(s=>s.id);
  attachSystemReadingRefresh(ui,root,{siteIds,discoverPlants:!scope,topics:['telemetry','plants','devices','incidents','alarms','collection','integrations','connections'],
    load:()=>api('/fleet/map-data'),
    apply:next=>{
      if(!Array.isArray(next.plants)||new Set(next.plants.map(s=>s.id)).size!==next.plants.length)throw new Error('invalid_map_snapshot');
      const scoped=next.plants.filter(site=>!scope||site.id===scope);
      const incoming=new Map(scoped.map(s=>[s.id,s]));
      if(scopePlants.some(site=>!incoming.has(site.id)))throw Object.assign(new Error('map_scope_changed'),{code:'session_authority_changed'});
      // Profile/GPS/provider edits are explicit navigation, never an automatic
      // map reset. Keep stable directory identities and their current selection.
      scopePlants.forEach(site=>{
        const latest=incoming.get(site.id);
        ['current_power_kw','power_source','power_reading','vendor_power_reading','today_yield_kwh','yield_source','alert_count',
          'cloud_connections','operating_status','measurement_status','vendor_reading'].forEach(key=>{
          site[key]=latest?.[key]??null;
        });
        site.status=latest?.status||'UNKNOWN';
      });
      const known=new Set(siteIds);
      const added=scoped.filter(site=>!known.has(site.id));
      const statusOptionsBefore = Array.from(status.options, option=>option.value);
      if(added.length){
        scopePlants.push(...added);
        siteIds.push(...added.map(site=>site.id));
        const choice=vendor.value;
        vendor.replaceChildren(...select([allVendors,...vendors()]).children);
        vendor.value=choice;
      }
      const newStatuses=[allStatuses,...statuses()];
      // Keep the applied facet even when its last member changes status.
      if(status.value && !newStatuses.some(([id])=>id===status.value)){
        newStatuses.push([status.value,status.selectedOptions[0].textContent]);
      }
      if(JSON.stringify(statusOptionsBefore)!==JSON.stringify(newStatuses.map(([key])=>key))){
        const choice=status.value;
        status.replaceChildren(...select(newStatuses).children);
        status.value=choice;
      }
      const membershipChanged=status.value && JSON.stringify(matchingPlants().map(site=>site.id)) !==
        JSON.stringify(Array.from(siteList.children,node=>node.dataset.siteId));
      if(added.length || membershipChanged){
        const openProvenance=detailContent.querySelector('.map-provenance')?.open;
        const focused=siteList.contains(document.activeElement) ? document.activeElement.dataset.siteId : null;
        draw();
        const provenance=detailContent.querySelector('.map-provenance');
        if(provenance&&openProvenance)provenance.open=true;
        if(focused)[...siteList.children].find(node=>node.dataset.siteId===focused)?.focus({preventScroll:true});
        return;
      }
      readingSlots.forEach(({slot,render})=>slot.replaceChildren(render()));
      valueSlots.forEach(({value,render})=>{value.textContent=render();});
      statusSlots.forEach(owner=>owner.render());
      // Only decoration expires/updates. The offline owner keeps its geometry,
      // selection, layers, keyboard handlers and camera intact.
      map?.querySelector('solar-connection-state-view')?.render();
    }});
  return root;
}
export function createGisMapView(ui){return {renderMap:()=>renderGisMapWorkspace(ui)};}
