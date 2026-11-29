import { wideTable } from './wide-table.js';
import {l, number, date, language} from './i18n.js';
import {equipmentCatalog, equipmentTypeLabel} from './equipment-labels.js';
import {receiptView} from './vendor-freshness.js';
import {readingDetails} from './data-policy.js';
import {icon} from './icons.js';

// All detail/chart shortcuts reach this same workflow and authorization boundary.
export function comparisonEntry(ui, kind, id) {
  if (!ui.go || !id) return null;
  return ui.btn(l('So sánh dữ liệu','Compare data'), async () => {
    let metrics = ['name','pv_w','generation_kwh'];
    if (kind === 'device') {
      const entry = equipmentCatalog(ui.state.fleet.devices,ui.state.fleet.sites).find(row=>row.device.id===id);
      metrics = ['bank','battery','rack'].includes(entry?.group) ? ['name','battery_soc_pct','battery_power_kw'] :
        ['logger','meter','other'].includes(entry?.group) ? ['name','serial','vendor'] : ['name','ac_kw','generation_kwh'];
    }
    ui.state.comparisonSeed={kind,target_ids:[id],metric_ids:metrics,period:'today'};
    ui.closeDialog?.();
    await ui.go('reports','','comparison');
  },'secondary comparison-entry');
}

// One monitoring-only owner for all vendors. No request to a vendor or command
// endpoint; selection ids and independent clocks survive filtering/pagination.
export async function comparisonWorkspace(ui) {
  const {state,e,div,p,btn,card,input,select,field,tabs,api} = ui;
  const scope = state.site || '', owner = state.me.user.id;
  const key = owner + ':' + scope;
  const prefs = state.comparisonDrafts ||= {};
  const seed = state.comparisonSeed;
  if (seed) { prefs[key] = {...seed}; delete state.comparisonSeed; }
  const draft = prefs[key] ||= {kind:'site',target_ids:[],metric_ids:[],period:'today'};
  draft.kind = draft.kind === 'device' ? 'device' : 'site';
  const authorized = () => (draft.kind === 'device' ? state.fleet.devices : state.fleet.sites)
    .filter(row => !scope || (draft.kind === 'device' ? row.site_id : row.id) === scope);
  draft.target_ids = (draft.target_ids || []).filter(id => authorized().some(row=>row.id===id)).slice(0,5);
  let selected = new Set(draft.target_ids), chosen = new Set(draft.metric_ids || []);
  let catalog = {targets:[],groups:[],total:0}, offset = 0, listRequest = 0, queryRequest = 0, exportRequest = 0, busy = false, loadingTargets = false;
  const root = div('stack comparison-workspace');
  const list = div('comparison-target-list'), metrics = div('comparison-metric-list'), basket = div('comparison-basket');
  const counts = p('', 'comparison-count'), metricCount = p('', 'comparison-count');
  const error = p('', 'error'); error.setAttribute('role','alert');
  const search = input('search'); search.maxLength=100; search.placeholder=l('Tên hoặc SN thiết bị','Name or equipment SN');
  const kindFilter = select([['',l('Tất cả loại thiết bị','All equipment types')]]);
  const period = select([['today',l('Ngày','Day')],['month',l('Tháng','Month')],['year',l('Năm','Year')]],draft.period || 'today');
  const result = div('comparison-result'), editor = div('comparison-builder');
  const generate = btn(l('Tạo kết quả','Create results'),createResult,'primary');
  const next = btn(l('Xem thêm','Load more'),()=>loadTargets(true));
  const label = row => l(row.label_vi,row.label_en);
  const names = new Map(equipmentCatalog(state.fleet.devices,state.fleet.sites).map(r=>[r.device.id,r]));
  const targetLabel = target => draft.kind === 'device' ? names.get(target.id)?.title || target.display_name || l(target.display_label_vi,target.display_label_en) || target.name || l('Thiết bị','Equipment') :
    target.name || l('Nhà máy','Plant');
  const context = () => [state.epoch,state.me?.user?.id,state.site].join(':');
  const save = () => Object.assign(draft,{target_ids:[...selected],metric_ids:[...chosen],period:period.value});
  function invalidate() { ++queryRequest; ++exportRequest; result.replaceChildren(); result.hidden=true; editor.hidden=false; error.textContent=''; save(); }
  function update() {
    save(); counts.textContent=selected.size + ' / 5 ' + l('đối tượng','targets');
    metricCount.textContent=chosen.size + ' / 24 ' + l('chỉ số','metrics');
    generate.disabled=busy || loadingTargets || !selected.size || !chosen.size;
    generate.hidden=editor.hidden;
    for (const box of list.querySelectorAll('input')) box.disabled=loadingTargets || (!box.checked && selected.size>=5);
    for (const box of metrics.querySelectorAll('input')) box.disabled=loadingTargets || (!box.checked && chosen.size>=24);
    basket.replaceChildren(...catalog.groups.flatMap(g=>g.metrics).filter(m=>chosen.has(m.id)).map(m=>{
      const remove=btn('×',()=>{chosen.delete(m.id); invalidate(); drawMetrics(); update();},'icon-button');
      remove.setAttribute('aria-label',l('Bỏ chỉ số ','Remove metric ')+label(m));
      return div('comparison-basket-item',e('span',label(m)),remove);
    }));
    if (!chosen.size) basket.append(div('comparison-empty', icon('report'),
      e('strong', l('Chưa chọn chỉ số nào','No metrics selected')),
      p(l('Chọn các chỉ số từ danh sách để thêm vào đây.','Choose metrics from the list to add them here.'))));
  }
  function drawTargets() {
    const rows=[]; let plant;
    for (const target of catalog.targets) {
      if(draft.kind==='device' && plant!==target.site_id) {
        plant=target.site_id;
        rows.push(e('h4',names.get(target.id)?.site || state.fleet.sites.find(s=>s.id===plant)?.name || l('Nhà máy','Plant'),'comparison-site-heading'));
      }
      const box=input('checkbox'); box.checked=selected.has(target.id);
      box.setAttribute('aria-label',targetLabel(target)+(target.serial ? ' · '+target.serial : ''));
      box.onchange=()=>{box.checked ? selected.add(target.id) : selected.delete(target.id); invalidate(); update();};
      const row=e('label','','comparison-target'); row.dataset.targetId=target.id;
      row.append(box,div('comparison-target-symbol',icon(draft.kind === 'device' ? 'device' : 'plant')),div('stack gap-xs',e('strong',targetLabel(target)),
        e('small',[target.serial || '',target.vendor || ''].filter(Boolean).join(' · '),'muted')));rows.push(row);
    }
    list.replaceChildren(...rows);
    if (!catalog.targets.length) list.append(p(l('Không có đối tượng phù hợp.','No matching targets.'),'muted'));
    next.hidden=catalog.targets.length>=catalog.total;
    update();
  }
  function drawMetrics() {
    metrics.replaceChildren(...catalog.groups.map(group=>{
      const detail=e('details','','comparison-metric-group');detail.open=true;
      detail.append(e('summary',label(group)),...group.metrics.map(m=>{
        const box=input('checkbox');box.checked=chosen.has(m.id); box.setAttribute('aria-label',label(m));
        box.onchange=()=>{box.checked ? chosen.add(m.id) : chosen.delete(m.id); invalidate(); update();};
        const row=e('label','','check');row.append(box,e('span',label(m)+(m.unit?' ('+m.unit+')':'')));return row;
      }));return detail;
    }));update();
  }
  async function loadTargets(more=false) {
    const request=++listRequest, ctx=context();
    if(!more) offset=0;
    else offset=catalog.targets.length;
    const params=new URLSearchParams({kind:draft.kind,offset,limit:100});
    if(scope)params.set('site_id',scope);
    if(search.value.trim())params.set('q',search.value.trim());
    if(draft.kind==='device' && kindFilter.value)params.set('device_type',kindFilter.value);
    loadingTargets=true;list.setAttribute('aria-busy','true');next.disabled=true;update();
    try {
      const data=await api('/comparison/catalog?'+params);
      if(request!==listRequest || ctx!==context())return;
      catalog={...data,targets:more?[...catalog.targets,...data.targets]:data.targets};
      const valid=new Set(catalog.groups.flatMap(g=>g.metrics).map(m=>m.id));
      chosen=new Set([...chosen].filter(id=>valid.has(id)));
      const oldType=kindFilter.value;
      kindFilter.replaceChildren(new Option(l('Tất cả loại thiết bị','All equipment types'),''),
        ...(data.types || []).map(type=>new Option(namesType(type),type)));
      kindFilter.value=oldType; typeField.hidden=draft.kind!=='device';
      drawTargets();drawMetrics(); error.textContent='';
    } catch { if(request===listRequest && ctx===context()) {
      list.replaceChildren(); catalog.targets=[];next.hidden=true;
      error.textContent=l('Không tải được danh sách so sánh. Hãy thử lại.','Could not load comparison choices. Try again.');
    }} finally {
      if(request===listRequest && ctx===context()) {
        loadingTargets=false;list.setAttribute('aria-busy','false');next.disabled=false;update();
      }
    }
  }
  const namesType = equipmentTypeLabel;
  function valueCell(cell,row) {
    const value = e('strong','','comparison-cell-value');
    const text = val => typeof val==='number' ? number(val,2)+(row.unit?' '+row.unit:'') : val || '—';
    const draw=fresh=>{
      value.textContent=text(fresh && cell.state==='AVAILABLE' ? cell.value : null);
      value.title=[cell.source==='VENDOR_REPORTED'?l('Hãng báo cáo','Vendor reported'):cell.source==='DECLARED'?l('Thông tin khai báo','Declared information'):l('Chưa có số liệu','No data'),
        cell.received_at ? l('Nhận: ','Received: ')+date(cell.received_at):'',
        cell.source_timestamp ? l('Giờ hãng: ','Vendor clock: ')+cell.source_timestamp:'',
        cell.start_date ? cell.start_date+' – '+cell.end_date:''].filter(Boolean).join(' · ');
    };
    if(cell.source==='VENDOR_REPORTED' && cell.receipt_valid_until && row.group!=='basic') {
      const view=receiptView({received_at:cell.received_at,receipt_valid_until:cell.receipt_valid_until,
        receipt_expired:cell.state==='EXPIRED'},draw,'comparison-cell');view.append(value);return view;
    }
    draw(cell.state!=='EXPIRED');return value;
  }
  async function createResult() {
    if(busy || loadingTargets || !selected.size || !chosen.size)return;
    ++exportRequest;
    busy=true;update();result.replaceChildren();error.textContent='';
    const request=++queryRequest, ctx=context();
    const body={kind:draft.kind,target_ids:[...selected],metric_ids:[...chosen],period:period.value,site_id:scope || null};
    try {
      const data=await api('/comparison/query',body);
      if(request!==queryRequest || ctx!==context())return;
      const table=e('table','','comparison-table'),head=e('tr');
      const first=e('th',l('Chỉ số','Metric'));first.scope='col';head.append(first);
      for(const column of data.columns) {
        const th=e('th');th.scope='col';th.append(e('strong',targetLabel(column)),e('small',column.serial || column.vendor || '','muted'));head.append(th);
      }
      const thead=e('thead');thead.append(head);table.append(thead);
      const tbody=e('tbody');
      for(const group of data.groups) {
        const title=e('tr','','comparison-group-title'),heading=e('th',label(group));
        heading.colSpan=data.columns.length+1;heading.scope='rowgroup';title.append(heading);tbody.append(title);
        for(const row of group.rows) {
          const tr=e('tr'),name=e('th',label(row));name.scope='row';tr.append(name);
          for(const column of data.columns) {
            const cell=row.cells.find(c=>c.target_id===column.id) || {state:'UNAVAILABLE'};
            const td=e('td');td.append(valueCell(cell,{...row,group:group.id}));tr.append(td);
          } tbody.append(tr);
        }
      }table.append(tbody);
      const exportStatus=p('', 'muted');exportStatus.setAttribute('role','status');
      const exports=[];
      let exporting=false;
      async function exportResult(format) {
        if(exporting)return;
        exporting=true;exports.forEach(button=>button.disabled=true);
        error.textContent='';exportStatus.textContent=l('Đang xuất…','Exporting…');
        const token=++exportRequest, exportContext=context();
        try {
          // Use the shared JSON POST transport for credentials, CSRF and login
          // recovery. Only the exact result selection is sent, never cell data.
          const artifact=await api('/comparison/export',{...body,format,language});
          if(token!==exportRequest || request!==queryRequest || exportContext!==context() || !root.isConnected)return;
          const bytes=Uint8Array.from(atob(artifact.artifact_base64),char=>char.charCodeAt(0));
          const url=URL.createObjectURL(new Blob([bytes],{type:artifact.mime_type}));
          try {
            const anchor=e('a');anchor.href=url;anchor.download=artifact.filename;
            document.body.append(anchor);
            try {anchor.click();} finally {anchor.remove();}
          } finally {setTimeout(()=>URL.revokeObjectURL(url),5000);}
          exportStatus.textContent=l('Đã tải · Xuất lúc: ','Downloaded · Exported at: ')+date(artifact.exported_at);
          exportStatus.title=artifact.exported_at;
        } catch {
          if(token===exportRequest && request===queryRequest && exportContext===context() && root.isConnected) {
            exportStatus.textContent='';
            error.textContent=l('Chưa tải được tệp. Kiểm tra phạm vi và thử lại.','Could not download the file. Check the scope and retry.');
          }
        } finally {exporting=false;exports.forEach(button=>button.disabled=false);}
      }
      exports.push(btn(l('Tải CSV','Download CSV'),()=>exportResult('csv')),
        btn(l('Tải Excel','Download Excel'),()=>exportResult('excel')));
      const edit=btn(l('Đổi lựa chọn','Edit selection'),()=>{
        ++exportRequest;exportStatus.textContent='';error.textContent='';result.hidden=true;editor.hidden=false;update();
      });
      const again=btn(l('Cập nhật kết quả','Refresh results'),createResult);
      result.replaceChildren(div('toolbar',edit,again,...exports,p(l('Kỳ điện năng: ','Energy period: ')+period.selectedOptions[0].textContent)),exportStatus,
        wideTable(div('table-scroll',table),l('Kết quả so sánh','Comparison results')),readingDetails(ui,
        p(l('Tệp đọc dữ liệu lúc xuất; giá trị có thể khác màn hình.','Exports read current data; values may differ from this view.')),
        p(l('So sánh các bản nhận độc lập đang có. Di chuột vào giá trị để xem nguồn và thời điểm; ô thiếu hoặc bản nhận hết hạn hiển thị —. Công suất là bản nhận mới nhất, kỳ chọn áp dụng cho bộ đếm điện năng.',
          'Compares existing independent receipts. Hover a value for its source and time; missing or expired values show —. Power uses the latest receipt; the selected period applies to energy counters.'))));
      editor.hidden=true;result.hidden=false;
    } catch { if(request===queryRequest && ctx===context()) error.textContent=l('Chưa tạo được kết quả. Kiểm tra phạm vi và thử lại.','Could not create results. Check the scope and retry.'); }
    finally {busy=false;update();}
  }
  const mode=div('comparison-mode');
  function drawMode() {mode.replaceChildren(tabs([['site',l('So sánh nhà máy điện','Plant comparison')],
    ['device',l('So sánh thiết bị','Equipment comparison')]],draft.kind,async kind=>{
    if(kind===draft.kind)return;
    draft.kind=kind;selected.clear();chosen.clear();search.value='';kindFilter.value='';
    // Old catalogue inputs belong to the previous target kind. Remove them
    // before awaiting a replacement so a fast click cannot select stale IDs.
    catalog={targets:[],groups:[],total:0};metrics.replaceChildren();
    list.replaceChildren(p(l('Đang tải lựa chọn…','Loading choices…'),'muted'));
    invalidate();drawMode();await loadTargets();
  }));}
  drawMode();
  const typeField=field(l('Loại thiết bị','Equipment type'),kindFilter);
  const stepCard = (step,title,caption,...children) => {
    const panel = card('', div('task-card-heading', e('span',String(step),'task-step'),
      div('task-card-heading-copy', e('h2',title),p(caption))), ...children);
    panel.classList.add('task-card'); return panel;
  };
  const targetCard=stepCard(1,l('Chọn đối tượng','Choose targets'),l('Chọn phạm vi và thiết bị cần so sánh.','Choose the plants or equipment to compare.'),counts,
    field(l('Tìm trong phạm vi','Search within scope'),search),typeField,list,next);
  const clear = btn(l('Xóa tất cả','Clear all'),()=>{chosen.clear();invalidate();drawMetrics();update();},'link comparison-clear');
  editor.append(targetCard,stepCard(2,l('Chọn chỉ số','Choose metrics'),l('Chọn các chỉ số để so sánh.','Choose the metrics to compare.'),metrics),
    stepCard(3,l('Chỉ số đã chọn','Selected metrics'),l('Xem lại trước khi tạo kết quả.','Review before creating results.'),div('row between',metricCount,clear),basket));
  const resultHint=div('comparison-result-hint',icon('chart'),div('',e('strong',l('Kết quả so sánh','Comparison results')),
    p(l('Sau khi chọn đối tượng và chỉ số, nhấn “Tạo kết quả” để xem dữ liệu so sánh.','Choose targets and metrics, then create the comparison results.'))));
  root.append(div('comparison-toolbar',mode,field(l('Kỳ điện năng','Energy period'),period),generate),error,editor,resultHint,result);
  search.oninput=()=>loadTargets();kindFilter.onchange=()=>loadTargets();period.onchange=invalidate;
  await loadTargets();update();return root;
}
