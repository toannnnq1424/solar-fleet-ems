import { l, t } from './i18n.js';
import { icon } from './icons.js';
import { equipmentCatalog } from './equipment-labels.js';
import { equipmentIllustration } from './equipment-visuals.js';
import { equipmentModel } from './reported-identity.js';
import { equipmentPower, equipmentSoc } from './device-report.js';
import { readingAccessRevoked } from './vendor-live-panel.js';
import { accountConnectionBadge, equipmentDisplayStatus, equipmentStatusLabel, paintStatusBadge, statusView } from './account-connection-state.js';

// The shared workspace/reading-refresh owner publishes its scoped stream packet
// as solar-readings-ready (ready/changes/reset). One mounted local GET per burst;
// no independent socket, collector POST, recurring timer or per-device waterfall.
// Exported here so the map uses the same lifecycle rather than another owner.
export function attachSystemReadingRefresh(ui, root, {siteIds, topics, load, apply, discoverPlants = false}) {
  const context = () => JSON.stringify([ui.state.epoch, ui.state.page, ui.state.section,
    ui.state.tab, ui.state.site, ui.state.me?.user?.id, ui.state.me?.user?.role,
    [...(ui.state.me?.user?.site_ids || [])].sort()]);
  const initialContext = context();
  const sentinel = ui.e('solar-system-reading-refresh');
  sentinel.hidden = true;
  const message = ui.p('', 'field-help');
  message.setAttribute('role', 'status');
  message.hidden = true;
  let mounted = false, retired = false, busy = false, pending = false, revision = 0, timer;
  const current = () => mounted && !retired && root.isConnected && context() === initialContext;
  const stop = () => {
    mounted = false; ++revision; pending = false; clearTimeout(timer);
    document.removeEventListener('solar-readings-ready', onReady);
    document.removeEventListener('visibilitychange', onVisibility);
    window.removeEventListener('hashchange', onRoute);
    window.removeEventListener('pagehide', stop);
  };
  const retire = () => { retired = true; root.hidden = true; stop(); };
  const schedule = () => {
    clearTimeout(timer);
    if (!current()) { if (mounted) retire(); return; }
    if (pending && !busy && !document.hidden) timer = setTimeout(refresh, 1000);
  };
  const invalidate = () => { ++revision; pending = true; schedule(); };
  async function refresh() {
    if (!current()) { if (mounted) retire(); return; }
    if (busy || document.hidden || !pending) return;
    busy = true; pending = false;
    const request = revision;
    try {
      const next = await load();
      if (!current()) { if (mounted) retire(); return; }
      if (request !== revision || document.hidden) return;
      apply(next); message.textContent = ''; message.hidden = true;
    } catch (error) {
      if (!current()) { if (mounted) retire(); return; }
      if (request !== revision) return;
      if (readingAccessRevoked(error || {})) { retire(); return; }
      // API/session owners handle diagnostics. Never echo native error fields.
      message.textContent = l('Chưa cập nhật được số đo. Giữ bộ lọc và kiểm tra kết nối SolarOne.',
        'Readings could not update. Filters are retained; check the SolarOne connection.');
      message.hidden = false;
    } finally {
      busy = false;
      if (pending) schedule();
    }
  }
  function onReady(event) {
    const packet = event.detail;
    if (!packet || typeof packet !== 'object') return;
    if (packet.site_id && !siteIds.includes(packet.site_id)) return;
    if (['ready', 'reset'].includes(packet.type) || (packet.type === 'changes' &&
        Array.isArray(packet.changes) && packet.changes.some(change =>
          topics.includes(change.topic) &&
          (siteIds.includes(change.site_id) || (discoverPlants && change.topic === 'plants'))))) invalidate();
  }
  function onVisibility() {
    ++revision;
    if (document.hidden) { clearTimeout(timer); pending = true; }
    else invalidate();
  }
  function onRoute() { if (!current()) retire(); }
  sentinel.start = () => {
    if (retired || mounted) return;
    mounted = true;
    if (!current()) { retire(); return; }
    document.addEventListener('solar-readings-ready', onReady);
    document.addEventListener('visibilitychange', onVisibility);
    window.addEventListener('hashchange', onRoute);
    window.addEventListener('pagehide', stop);
  };
  sentinel.stop = stop;
  root.append(message, sentinel);
}

if (!customElements.get('solar-system-reading-refresh')) {
  customElements.define('solar-system-reading-refresh', class extends HTMLElement {
    connectedCallback() { this.start?.(); }
    disconnectedCallback() { this.stop?.(); }
  });
}

export function createTopologyView(ui) {
  return { render: () => renderTopologyWorkspace(ui), renderTopology: () => renderTopologyWorkspace(ui) };
}

const connectionLabel = edge => edge.connection || l('Chưa khai báo loại','Type not recorded');
const svgNode = (tag, attrs = {}, text = '') => {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
  Object.entries(attrs).forEach(([key,value]) => el.setAttribute(key, String(value)));
  el.textContent = text;
  return el;
};

// Each saved link has its own lane and boundary ports. Source/target are record
// endpoints, NOT measured power direction: no arrows or animation are inferred.
export function connectionDiagram(ui, selected, links, byId, choose, catalog = equipmentCatalog([...byId.values()])) {
  const {div,btn,p} = ui;
  const labels = new Map(catalog.map(row=>[row.device.id,row]));
  links=links.filter(edge=>edge.source!==edge.target&&byId.has(edge.source)&&byId.has(edge.target));
  if(!links.length)return p(l('Chưa có kết nối hợp lệ trong hồ sơ.','No valid recorded connections.'),'empty-state');
  const height = Math.max(230, links.length * 142 + 36);
  const svg = svgNode('svg', {viewBox:`0 0 760 ${height}`,class:'system-link-diagram',role:'group',
    'aria-label':l('Các kết nối của thiết bị đã chọn','Selected equipment connections')});
  const short = (s,n=27) => s.length > n ? s.slice(0,n-1)+'…' : s;
  const drawDevice = (d,x,y) => {
    const row = labels.get(d.id);
    const group = svgNode('g',{role:'button',tabindex:0,'aria-label':row.label,
      class:'system-link-node'+(d.id===selected?.id?' selected':''),'data-device-id':d.id});
    group.append(svgNode('rect',{x,y,width:236,height:92,rx:14}),svgNode('title',{},row.label),
      svgNode('text',{x:x+16,y:y+20,class:'system-svg-type'},short(row.groupLabel)),
      svgNode('text',{x:x+16,y:y+42,class:'system-svg-name'},short(row.title)),
      svgNode('text',{x:x+16,y:y+61,class:'system-svg-type'},short(row.serial || '—')),
      svgNode('text',{x:x+16,y:y+80,class:'system-svg-status'},equipmentStatusLabel(d)));
    group.onclick=()=>choose(d.id);
    group.onkeydown=event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();choose(d.id);}};
    svg.append(group);
  };
  links.forEach((edge,index)=>{
    const y=28+index*142;
    const a=byId.get(edge.source), b=byId.get(edge.target);
    svg.append(svgNode('path',{d:`M 260 ${y+46} H 500`,class:'system-link-path',
      'data-source':edge.source,'data-target':edge.target}),
    svgNode('circle',{cx:260,cy:y+46,r:4,class:'system-link-port'}),
    svgNode('circle',{cx:500,cy:y+46,r:4,class:'system-link-port'}),
    svgNode('text',{x:380,y:y+30,'text-anchor':'middle',class:'system-svg-type'},connectionLabel(edge)));
    drawDevice(a,24,y);drawDevice(b,500,y);
  });
  const viewport=div('system-diagram-viewport',svg);
  let zoom=1;
  const apply=()=>{svg.setAttribute('width',String(760*zoom));svg.setAttribute('height',String(height*zoom));};
  const fit=()=>{zoom=Math.min(1,Math.max(.35,viewport.clientWidth/760));apply();};
  const controls=div('system-diagram-controls',btn('−',()=>{zoom=Math.max(.35,zoom-.15);apply();},'icon-button'),
    btn('+',()=>{zoom=Math.min(2,zoom+.15);apply();},'icon-button'),btn(l('Vừa khung','Fit diagram'),fit));
  controls.children[0].setAttribute('aria-label',l('Thu nhỏ sơ đồ','Zoom out diagram'));
  controls.children[1].setAttribute('aria-label',l('Phóng to sơ đồ','Zoom in diagram'));
  const expiry=statusView(()=>svg.querySelectorAll('.system-link-node').forEach(node=>{
    node.querySelector('.system-svg-status').textContent=equipmentStatusLabel(byId.get(node.dataset.deviceId));
  }));
  expiry.hidden=true;
  return div('system-diagram',controls,viewport,expiry,p(l('Kết nối đã khai báo · Không biểu diễn chiều công suất','Recorded connections · Not power-flow directions'),'field-help'));
}

// Only structural IDs/explicit port labels enter this view. Never consume a
// relationship's context, raw discovery fields, electrical edges or telemetry.
function hierarchyIndex(snapshot, siteId, allowedIds) {
  const nodes=new Map(), roots=[];
  if(snapshot?.site_id!==siteId||snapshot.quality!=='VENDOR_REPORTED'||snapshot.control_eligible!==false||
      !Array.isArray(snapshot.roots))return {nodes,roots,truncated:false};
  const visit=(row,parentId=null,depth=0)=>{
    if(!row||typeof row.id!=='string'||!allowedIds.has(row.id)||nodes.has(row.id)||nodes.size>=200||depth>4||
        row.parent_id!==parentId||!Array.isArray(row.children)||
        (row.port!=null&&(typeof row.port!=='string'||!/^\d{1,2}$/.test(row.port))))return null;
    const node={id:row.id,parentId,port:parentId===null?null:row.port,children:[]};
    nodes.set(node.id,node);
    row.children.forEach(child=>{const next=visit(child,node.id,depth+1);if(next)node.children.push(next);});
    return node;
  };
  snapshot.roots.forEach(row=>{const root=visit(row);if(root)roots.push(root);});
  return {nodes,roots,truncated:snapshot.truncated===true};
}

function equipmentHierarchy(ui, index, catalog, matches, selectedId, choose, collapsed, redraw) {
  const {div,e,p}=ui, labels=new Map(catalog.map(row=>[row.device.id,row]));
  const order=new Map(catalog.map((row,i)=>[row.device.id,i]));
  const visible=new Set(catalog.filter(matches).map(row=>row.device.id));
  const filtered=visible.size!==catalog.length, included=new Set(visible);
  visible.forEach(id=>{
    let parent=index.nodes.get(id)?.parentId;
    while(parent){included.add(parent);parent=index.nodes.get(parent)?.parentId;}
  });
  const sort=(a,b)=>(a.port==null)-(b.port==null)||(Number(a.port||0)-Number(b.port||0))||
    order.get(a.id)-order.get(b.id);
  const buildTree=(roots,label)=>{
    const tree=div('stack gap-sm');tree.setAttribute('role','tree');tree.setAttribute('aria-label',label);
    const items=()=>Array.from(tree.querySelectorAll('[role="treeitem"]')).filter(item=>!item.closest('[hidden]'));
    const focus=item=>{
      if(!item)return;
      items().forEach(node=>node.tabIndex=node===item?0:-1);item.focus({preventScroll:true});
    };
    const build=(node,level)=>{
      if(!included.has(node.id))return null;
      const row=labels.get(node.id), children=[...node.children].sort(sort).filter(child=>included.has(child.id));
      const expanded=filtered||!collapsed.has(node.id);
      const item=div('system-hierarchy-item stack gap-sm');
      item.dataset.deviceId=node.id;item.setAttribute('role','treeitem');item.tabIndex=-1;
      item.setAttribute('aria-label',row.label);item.setAttribute('aria-level',String(level));
      item.setAttribute('aria-selected',String(node.id===selectedId));
      const header=div('system-equipment-card');
      const visual=div('system-hierarchy-visual',
        ['inverter','storage','bank','battery','rack'].includes(row.group)?
          equipmentIllustration(row.device.type):icon(row.group==='meter'?'meter':row.group==='logger'?'server':'device'));
      visual.setAttribute('aria-hidden','true');
      const title=e('strong',row.title);title.title=row.title;
      const facts=div('system-hierarchy-facts',e('small',row.groupLabel));
      if(row.serial){
        const serial=e('small',row.serial,'system-hierarchy-serial');serial.title=row.serial;facts.append(serial);
      }
      if(node.port!=null){
        const port=e('small',l('Cổng','Port')+' '+node.port,'system-hierarchy-port');
        port.title=l('Cổng được báo cáo','Reported port')+' · '+node.port;facts.append(port);
      }
      const copy=div('system-hierarchy-copy',title,facts);
      if(!visible.has(node.id))copy.append(p(l('Thiết bị cha · ngữ cảnh bộ lọc','Parent equipment · filter context'),'field-help'));
      header.append(visual,copy);
      item.append(header);
      item.onclick=event=>{
        if(event.target.closest('[role="treeitem"]')!==item)return;
        event.stopPropagation();choose(node.id);
      };
      if(children.length){
        item.setAttribute('aria-expanded',String(expanded));
        const toggle=e('button','','icon-button');toggle.type='button';
        toggle.append(icon(expanded?'chevronDown':'chevronRight'));
        toggle.onclick=event=>{
          event.stopPropagation();
          if(expanded)collapsed.add(node.id);else collapsed.delete(node.id);
          redraw(node.id);
        };
        toggle.tabIndex=-1;toggle.disabled=filtered;
        toggle.setAttribute('aria-label',(expanded?l('Thu gọn','Collapse'):l('Mở rộng','Expand'))+' · '+row.label);
        header.append(toggle);
        const group=div('sld-tree-children stack gap-sm');group.setAttribute('role','group');group.hidden=!expanded;
        if(children.every(child=>!child.children.length))group.classList.add('system-hierarchy-leaves');
        children.forEach(child=>{const next=build(child,level+1);if(next)group.append(next);});item.append(group);
      }
      return item;
    };
    roots.forEach(node=>{const item=build(node,1);if(item)tree.append(item);});
    const active=items().find(item=>item.dataset.deviceId===selectedId)||items()[0];if(active)active.tabIndex=0;
    tree.onfocusin=event=>{
      const item=event.target.closest('[role="treeitem"]');
      if(item&&event.target===item)items().forEach(node=>node.tabIndex=node===item?0:-1);
    };
    tree.onkeydown=event=>{
      const item=event.target.closest('[role="treeitem"]');if(!item||event.target!==item)return;
      const list=items(), position=list.indexOf(item), node=index.nodes.get(item.dataset.deviceId);
      if(!['ArrowDown','ArrowUp','Home','End','ArrowRight','ArrowLeft','Enter',' '].includes(event.key))return;
      event.preventDefault();event.stopPropagation();
      if(event.key==='ArrowDown')focus(list[Math.min(position+1,list.length-1)]);
      else if(event.key==='ArrowUp')focus(list[Math.max(position-1,0)]);
      else if(event.key==='Home')focus(list[0]);
      else if(event.key==='End')focus(list.at(-1));
      else if(event.key==='Enter'||event.key===' ')choose(item.dataset.deviceId);
      else if(event.key==='ArrowRight'&&item.hasAttribute('aria-expanded')){
        if(item.getAttribute('aria-expanded')==='false'){collapsed.delete(node.id);redraw(node.id);}
        else focus(item.querySelector('[role="group"] [role="treeitem"]'));
      }else if(event.key==='ArrowLeft'){
        if(item.getAttribute('aria-expanded')==='true'&&!filtered){collapsed.add(node.id);redraw(node.id);}
        else focus(list.find(el=>el.dataset.deviceId===node?.parentId));
      }
    };
    return tree;
  };
  const root=div('stack gap-md');
  const help=e('details','','system-topology-source');
  help.append(e('summary',l('Nguồn quan hệ thiết bị','Equipment relationship source')),
    p(l('Quan hệ do hãng báo cáo; sơ đồ đấu dây được quản lý riêng trong Kết nối.',
      'Associations reported by the vendor; wiring is managed separately in Connections.'),'field-help'));
  const linked=buildTree([...index.roots].sort(sort),l('Phân cấp thiết bị được báo cáo','Reported equipment hierarchy'));
  root.append(linked.childElementCount?linked:p(l('Chưa có quan hệ được báo cáo còn hiệu lực.','No current reported associations.'),'empty-state'));
  const unlinked=catalog.filter(row=>!index.nodes.has(row.device.id)&&visible.has(row.device.id))
    .map(row=>({id:row.device.id,children:[],port:null}));
  if(unlinked.length){
    const tree=buildTree(unlinked,l('Thiết bị chưa liên kết','Unlinked equipment'));
    tree.classList.add('system-hierarchy-leaves');
    root.append(e('h3',l('Thiết bị chưa liên kết','Unlinked equipment')),tree);
  }
  if(index.truncated)root.append(p(l('Một số quan hệ vượt giới hạn hiển thị. Danh mục vẫn có đầy đủ thiết bị.',
    'Some associations exceed the display limit. The equipment inventory remains complete.'),'notice'));
  if(!visible.size)root.append(p(l('Không có thiết bị phù hợp.','No matching equipment.'),'empty-state'));
  root.append(help);
  return root;
}

export async function renderTopologyWorkspace(ui) {
  const {state,div,e,p,btn,card,table,select,field,input,api,go,sites,deviceDetail}=ui;
  const plants=sites();
  if(!plants.length){
    const empty = card(l('Sơ đồ hệ thống','System diagram'),p(t('noData')));
    empty.setAttribute('data-system-awaiting-plant', '');
    return empty;
  }
  const id=plants.some(s=>s.id===state.site)?state.site:plants[0].id;
  const data=await api('/sites/'+encodeURIComponent(id)+'/topology-detail');
  let nodes=data.nodes || [], byId=new Map(nodes.map(d=>[d.id,d]));
  // Use the complete inventory for ordinals; filtering must not rename devices.
  let catalog=equipmentCatalog(nodes,plants), labels=new Map(catalog.map(row=>[row.device.id,row]));
  let hierarchy=hierarchyIndex(data.equipment_hierarchy,id,new Set(byId.keys()));
  const collapsed=new Set();
  const visibleEdges=(snapshot, index)=>(snapshot.edges || []).filter(edge=>index.has(edge.source)&&index.has(edge.target));
  let edges=visibleEdges(data,byId);
  const picker=select(plants.map(s=>[s.id,[s.name,s.vendor].filter(Boolean).join(' · ')]),id);
  picker.onchange=()=>{state.site=picker.value;ui.render();};
  const search=input('search');search.placeholder=l('Tên, số sê-ri, model…','Name, serial, model…');
  const catalogGroups=()=>new Map(catalog.map(row=>[row.group,row.groupLabel]));
  let groups=catalogGroups();
  const types=select([['',l('Tất cả thiết bị','All equipment')],...groups]);
  const body=div('system-topology-body'), counts=div('system-topology-counts');counts.setAttribute('role','status');
  let selectedId=catalog[0]?.device.id, view='equipment';
  let readingSlots=[], statusSlots=[];
  const powerOrSoc=(device,render)=>{
    const slot=div('stack gap-none',render(ui,device));
    readingSlots.push({slot,device,render});return slot;
  };
  const deviceStatus=device=>{
    const label=ui.badge(''),owner=statusView(()=>paintStatusBadge(label,equipmentDisplayStatus(device)));
    owner.append(label);statusSlots.push(owner);return owner;
  };
  const tabs=div('segmented row');
  const matches=row=>(!types.value||types.value===row.group)&&
    [row.search,row.device.name,row.device.model,row.device.identity?.model,
      row.device.serial,row.device.serial_number,row.device.vendor_id,row.device.id]
      .filter(Boolean).join(' ').toLocaleLowerCase().includes(search.value.trim().toLocaleLowerCase());
  const choose=(deviceId)=>{
    if(!labels.has(deviceId))return;
    // A connected peer can sit outside the current inventory filter.
    if(!matches(labels.get(deviceId))){search.value='';types.value='';}
    let parent=hierarchy.nodes.get(deviceId)?.parentId;
    while(parent){collapsed.delete(parent);parent=hierarchy.nodes.get(parent)?.parentId;}
    selectedId=deviceId;draw(deviceId);
  };
  const inventoryTab=btn(l('Thiết bị','Equipment'),()=>{view='equipment';draw();});
  const hierarchyTab=btn(l('Phân cấp được báo cáo','Reported hierarchy'),()=>{view='hierarchy';draw();});
  const connectionsTab=btn(l('Kết nối','Connections'),()=>{view='connections';draw();});
  tabs.append(inventoryTab,hierarchyTab,connectionsTab);
  const draw=focusId=>{
    readingSlots=[];statusSlots=[];
    inventoryTab.setAttribute('aria-pressed',String(view==='equipment'));
    hierarchyTab.setAttribute('aria-pressed',String(view==='hierarchy'));
    connectionsTab.setAttribute('aria-pressed',String(view==='connections'));
    const rows=catalog.filter(matches);
    if(!rows.some(row=>row.device.id===selectedId))selectedId=rows[0]?.device.id;
    const selected=byId.get(selectedId);
    const selectedLabel=labels.get(selectedId);
    const links=edges.filter(edge=>edge.source===selectedId||edge.target===selectedId);
    counts.replaceChildren(e('span',`${rows.length} / ${nodes.length} `+l('thiết bị','equipment')),
      e('span',`${edges.length} `+l('kết nối đã khai báo','recorded connections')));
    const canvas=div('system-topology-canvas');
    if(view==='equipment'){
      canvas.classList.add('system-topology-inventory');
      Array.from(new Set(rows.map(row=>row.group))).forEach(type=>{
        const group=rows.filter(row=>row.group===type);
        const grid=div('system-equipment-grid',...group.map(row=>{
          const d=row.device;
          const item=btn('',()=>choose(d.id),'system-equipment-card');
          item.dataset.deviceId=d.id;item.setAttribute('aria-pressed',String(d.id===selectedId));
          item.setAttribute('aria-label',row.label);item.title=row.label;
          const family = ['storage','bank','battery','rack'].includes(row.group) ? 'battery'
            : row.group === 'meter' ? 'meter' : row.group === 'logger' ? 'server' : 'device';
          const symbol=div('system-equipment-symbol',icon(family));
          symbol.dataset.equipmentGlyph = family;
          symbol.setAttribute('aria-hidden','true');
          item.append(div('system-equipment-card-head',symbol,e('span',row.groupLabel)),
            e('strong',row.title),e('small',[row.serial,row.vendor,d.model||d.identity?.model].filter(Boolean).join(' · ')||'—'),
            div('system-equipment-card-foot',deviceStatus(d),powerOrSoc(d,equipmentPower)));
          return item;
        }));
        canvas.append(div('system-equipment-group',div('system-group-heading',e('h3',groups.get(type)),e('span',String(group.length))),grid));
      });
      if(!rows.length)canvas.append(p(l('Không có thiết bị phù hợp.','No matching equipment.'),'empty-state'));
    }else if(view==='hierarchy'){
      canvas.append(equipmentHierarchy(ui,hierarchy,catalog,matches,selectedId,choose,collapsed,draw));
    }else{
      const devicePicker=select(rows.map(row=>[row.device.id,row.label]),selectedId);
      devicePicker.onchange=()=>{
        selectedId=devicePicker.value;draw();
        body.querySelector('.system-topology-canvas select')?.focus({preventScroll:true});
      };
      canvas.append(field(l('Thiết bị đang xem','Viewing equipment'),devicePicker));
      if(links.length)canvas.append(connectionDiagram(ui,selected,links,byId,choose,catalog));
      else canvas.append(div('system-topology-empty',div('system-empty-symbol',icon('network')),e('h3',l('Chưa có kết nối được khai báo','No recorded connections')),
        p(l('Thiết bị vẫn có trong danh mục. Thêm hồ sơ đấu nối để xem sơ đồ nhánh.','Equipment remains in the inventory. Add connection records to view its branches.')),
        btn(l('Khai báo kết nối','Record connections'),()=>{state.site=id;go('devices','','topology');})));
    }
    const inspector=div('system-topology-inspector');
    if(selected){
      const fact=(label,value)=>div('fact',e('span',label),e('b',value??'—'));
      inspector.append(e('span',l('THIẾT BỊ ĐANG CHỌN','SELECTED EQUIPMENT'),'eyebrow'),e('h3',selectedLabel.title),deviceStatus(selected),
        fact(l('Loại thiết bị','Equipment type'),selectedLabel.groupLabel),fact(l('Hãng','Vendor'),selectedLabel.vendor||'—'),fact('Model',equipmentModel(ui,selected)),fact(l('Số sê-ri','Serial number'),selectedLabel.serial||'—'),
        fact(l('Công suất','Power'),powerOrSoc(selected,equipmentPower)),
        fact('SOC',powerOrSoc(selected,equipmentSoc)),
        fact(l('Kết nối đã khai báo','Recorded connections'),String(links.length)),
        btn(l('Mở chi tiết thiết bị','Open equipment details'),()=>deviceDetail(selected.id),'primary'));
      if(links.length&&view==='equipment')inspector.append(btn(l('Xem nhánh kết nối','View connections'),()=>{view='connections';draw();}));
      const note=e('details','','system-topology-source');
      note.append(e('summary',l('Nguồn và trạng thái','Source & status')),p(l('PV và SOC chuẩn hóa chỉ hiển thị khi số đo còn hiệu lực. AC, công suất pin và SOC hãng báo cáo thuộc đúng thiết bị đang xem và ẩn khi bản nhận hết hạn; thời điểm đo nguồn chưa được xác minh. Dấu — là chưa có số liệu hợp lệ, không đồng nghĩa thiết bị tắt.',
        'Normalized PV and SOC appear only while their readings are valid. Vendor-reported AC, battery power and SOC belong to the selected device and hide when their receipt expires; source measurement time is unverified. — means no valid reading, not powered off.'),'field-help'));
      inspector.append(note);
      inspector.append(div('fact',e('span',l('Kết nối tài khoản Cloud','Cloud account connection')),
        accountConnectionBadge(ui,()=>selected.account_connection)));
    }else inspector.append(p(l('Chọn thiết bị để xem chi tiết.','Select equipment to inspect.')));
    const prior=focusId||body.querySelector('[data-device-id]:focus')?.dataset.deviceId;
    body.replaceChildren(canvas,inspector);
    if(prior){
      const target=Array.from(body.querySelectorAll('[data-device-id]')).find(el=>el.dataset.deviceId===prior&&!el.closest('[hidden]'));
      if(target){
        if(target.getAttribute('role')==='treeitem')target.tabIndex=0;
        target.focus({preventScroll:true});
      }else body.querySelector('[role="treeitem"][tabindex="0"]')?.focus({preventScroll:true});
    }
  };
  search.oninput=()=>draw();types.onchange=()=>draw();draw();
  const records=e('details','','system-topology-records');
  function renderRecords(snapshot){
    records.replaceChildren(e('summary',l('Hồ sơ kết nối','Connection records')+` · ${snapshot.records?.length||0}`),
      edges.length?table([l('Thiết bị','Equipment'),l('Kết nối với','Connected to'),l('Loại','Type')],edges.map(edge=>[labels.get(edge.source).label,labels.get(edge.target).label,connectionLabel(edge)])):p(l('Chưa có đường kết nối trong hồ sơ.','No connections recorded.')));
    if(snapshot.unresolved_connection_count)records.append(p(`${snapshot.unresolved_connection_count} `+l('kết nối cần kiểm tra lại thiết bị trong hồ sơ.','connections require checking the equipment records.'),'field-help'));
  }
  renderRecords(data);
  const checks=e('details','','system-topology-records');
  checks.append(e('summary',l('Kiểm tra điện','Electrical checks')),table([l('Hạng mục','Check'),t('status')],Object.entries(data.validation||{}).map(([key,value])=>[
    ({dc_ac_ratio:l('Tỷ lệ DC/AC','DC/AC ratio'),rs485_bus:l('Đường truyền RS485','RS485 bus'),phase_balance:l('Cân bằng ba pha','Three-phase balance')})[key]||key,t(value.status||'UNKNOWN')])));
  const inventoryNotice=div('row-wrap topology-inventory-change',
    p(l('Có thiết bị đổi định danh. Tải lại danh mục để xem quan hệ mới.',
      'An equipment identity changed. Reload inventory to review its new relationships.'), 'field-help'),
    btn(l('Tải lại danh mục','Reload inventory'),()=>ui.render(),'secondary'));
  inventoryNotice.hidden=true;
  inventoryNotice.setAttribute('role','status');
  const root=div('stack system-topology',div('system-topology-toolbar',field(t('plants'),picker),field(l('Tìm thiết bị','Find equipment'),search),field(l('Loại thiết bị','Equipment type'),types)),
    div('system-topology-header',div('stack gap-none',e('h2',data.site?.name||l('Sơ đồ hệ thống','System diagram')),counts),tabs),inventoryNotice,body,records,checks);
  const identity=d=>JSON.stringify([d.type,d.integration_id,d.vendor_id,d.serial,d.serial_number]);
  const mountedIdentities=new Map(nodes.map(device=>[device.id,identity(device)]));
  const retiredIds=new Set();
  attachSystemReadingRefresh(ui,root,{siteIds:[id],topics:['telemetry','devices','plants','collection'],
    load:()=>api('/sites/'+encodeURIComponent(id)+'/topology-detail'),
    apply:next=>{
      if(next.site?.id!==id||!Array.isArray(next.nodes)||new Set(next.nodes.map(d=>d.id)).size!==next.nodes.length||
          next.nodes.some(d=>d.site_id!==id))throw new Error('invalid_topology_snapshot');
      // A new identity must not inherit a hierarchy or recorded edge keyed by
      // the old ID. A full reload binds the inventory and its relationships together.
      const incoming = new Map();
      for (const device of next.nodes) {
        const signature = identity(device);
        if (mountedIdentities.has(device.id) && mountedIdentities.get(device.id) !== signature) {
          retiredIds.add(device.id);
        }
        if (!retiredIds.has(device.id)) {
          mountedIdentities.set(device.id, signature);
          incoming.set(device.id, device);
        }
      }
      inventoryNotice.hidden = !retiredIds.size;
      const nextEdges=visibleEdges(next,incoming);
      const inventoryChanged=nodes.length!==incoming.size||nodes.some(device=>!incoming.has(device.id));
      const nextHierarchy=hierarchyIndex(next.equipment_hierarchy,id,new Set(incoming.keys()));
      const hierarchyChanged=JSON.stringify([...hierarchy.nodes.values()])!==JSON.stringify([...nextHierarchy.nodes.values()])||
        hierarchy.truncated!==nextHierarchy.truncated;
      hierarchy=nextHierarchy;
      if(inventoryChanged||JSON.stringify(edges)!==JSON.stringify(nextEdges)){
        const sourceOpen=body.querySelector('.system-topology-source')?.open;
        if(selectedId&&!incoming.has(selectedId))selectedId=null;
        nodes=[...incoming.values()];byId=incoming;edges=nextEdges;
        catalog=equipmentCatalog(nodes,plants);labels=new Map(catalog.map(row=>[row.device.id,row]));
        groups=catalogGroups();
        const type=types.value;
        types.replaceChildren(...select([['',l('Tất cả thiết bị','All equipment')],...groups]).children);
        types.value=groups.has(type)?type:'';
        renderRecords(next);
        draw();
        const source=body.querySelector('.system-topology-source');
        if(source&&sourceOpen)source.open=true;
        return;
      }
      nodes.forEach(device=>{
        const latest=incoming.get(device.id);
        ['power_kw','soc_pct','reading_channels','vendor_report','vendor_receipt','account_connection'].forEach(key=>{
          device[key]=latest[key]??null;
        });
        device.status=latest.status||'UNKNOWN';
      });
      readingSlots.forEach(({slot,device,render})=>slot.replaceChildren(render(ui,device)));
      statusSlots.forEach(owner=>owner.render());
      body.querySelectorAll('.system-link-node').forEach(node=>{
        node.querySelector('.system-svg-status').textContent=equipmentStatusLabel(byId.get(node.dataset.deviceId));
      });
      // Qualification can disappear after a binding/credential ABA or discovery
      // retirement. Reconcile structure only when it changes, retaining search,
      // type, selection, expansion and keyboard focus on surviving inventory.
      if(hierarchyChanged&&view==='hierarchy')draw();
    }});
  return root;
}
