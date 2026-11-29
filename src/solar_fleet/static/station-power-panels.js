import { seriesSpacing } from './series-spacing.js';
import {l,number,date} from './i18n.js';
import {receiptView,vendorReceiptFresh} from './vendor-freshness.js';
import {wideTable,replaceKeepingTablePosition,timeMatrix} from './wide-table.js';
import {downloadVendorSeries} from './vendor-series-csv.js';
import { reportCalendarDay } from './energy-summary.js';

const coreChannels = [
  ['pv_w', 'Công suất PV', 'Solar PV', 'generation'],
  ['load_w', 'Công suất tải', 'Consumption', 'consumption'],
  ['battery_w', 'Công suất pin', 'Battery (+ charge / − discharge)', 'discharge'],
  ['grid_w', 'Điện lưới', 'Grid (+ import / − export)', 'import'],
  ['battery_soc', 'SOC', 'SOC', 'self-use'],
];
const phaseChannels = [
  ['load_a_w', 'Công suất tải pha A', 'Load phase A', 'load-phase-a'],
  ['load_b_w', 'Công suất tải pha B', 'Load phase B', 'load-phase-b'],
  ['load_c_w', 'Công suất tải pha C', 'Load phase C', 'load-phase-c'],
  ['grid_a_w', 'Điện lưới pha A', 'Grid phase A', 'grid-phase-a'],
  ['grid_b_w', 'Điện lưới pha B', 'Grid phase B', 'grid-phase-b'],
  ['grid_c_w', 'Điện lưới pha C', 'Grid phase C', 'grid-phase-c'],
];
const numeric = value => typeof value === 'number' && Number.isFinite(value);
// Rounded domain with a real zero tick; presentation only, never alter samples.
export function powerAxis(values) {
  const finite = values.filter(numeric);
  const low = Math.min(0, ...finite), high = Math.max(1000, ...finite);
  const raw = (high - low) / 5;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const step = ([1, 2, 2.5, 5, 10].find(n => n * magnitude >= raw) || 10) * magnitude;
  const min = Math.floor(low / step) * step, max = Math.ceil(high / step) * step;
  const ticks = Array.from({length: Math.round((max - min) / step) + 1}, (_, i) => min + i * step);
  return {min, max, ticks};
}

const node = (tag, attributes = {}, text = '') => {
  const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  element.textContent = text; return element;
};

function stationTime(timestamp, zone) {
  const match = /^UTC([+-])(\d{2}):(\d{2})$/.exec(zone || '');
  if (match) {
    const offset = (Number(match[2]) * 60 + Number(match[3])) * (match[1] === '+' ? 1 : -1);
    return new Date(Date.parse(timestamp) + offset * 60000).toISOString().slice(11, 16);
  }
  try { return new Intl.DateTimeFormat('en-GB', {hour:'2-digit', minute:'2-digit', hour12:false, timeZone:zone || 'UTC'}).format(new Date(timestamp)); }
  catch { return date(timestamp); }
}

const dayBoundsCache = new Map();
export function stationDayBounds(day, zone) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(day || '') || !zone) return null;
  const key = day + '\n' + zone;
  if (dayBoundsCache.has(key)) return dayBoundsCache.get(key);
  const midnight = Date.parse(day + 'T00:00:00Z');
  if (!Number.isFinite(midnight) || new Date(midnight).toISOString().slice(0,10) !== day) return null;
  function resolve(target) {
    const fixed = /^UTC([+-])(\d{2}):(\d{2})$/.exec(zone);
    if (fixed) {
      const minutes = Number(fixed[2])*60 + Number(fixed[3]);
      if (Number(fixed[3]) > 59 || minutes > 840) return null;
      return target - minutes*60000*(fixed[1] === '+' ? 1 : -1);
    }
    try {
      const format = new Intl.DateTimeFormat('en-GB', {timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
      let candidate = target;
      for (let n=0;n<4;n++) {
        const p = Object.fromEntries(format.formatToParts(new Date(candidate)).map(v=>[v.type,v.value]));
        const local = Date.UTC(+p.year,+p.month-1,+p.day,+p.hour,+p.minute,+p.second);
        if (local === target) return candidate;
        candidate += target-local;
      }
    } catch { /* Unknown timezone does not inherit the browser zone. */ }
    return null;
  }
  const start=resolve(midnight), end=resolve(midnight+86400000);
  const bounds = start !== null && end !== null && end > start ? Object.freeze([start, end]) : null;
  if (dayBoundsCache.size >= 64) dayBoundsCache.delete(dayBoundsCache.keys().next().value);
  dayBoundsCache.set(key, bounds);
  return bounds;
}

// One shared view of independently dated power/SOC and tariff observations.
export function powerPanels(ui, report = {}, prefs = {}) {
  report ||= {};
  const {div,e,btn}=ui;
  const day=reportCalendarDay(report);
  if (prefs.matrixDay !== day) {
    prefs.matrixDay = day;
    prefs.matrixWindow = 0;
  }
  const validPoint=p=>p && typeof p.timestamp==='string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(p.timestamp) && Number.isFinite(Date.parse(p.timestamp));
  const points=(Array.isArray(report.power_curve)?report.power_curve:[]).filter(p=>validPoint(p) && Date.parse(p.timestamp)<=Date.now()+5000).slice(0,1500);
  const curve=report.tariff_curve;
  const qualified=curve?.quality==='VENDOR_REPORTED' && curve.control_eligible===false && curve.day===day && curve.source_timezone===report.source_timezone && /^[A-Z]{3}$/.test(curve.currency || '');
  const prices=qualified && Array.isArray(curve.points) ? curve.points.filter(validPoint).slice(0,1500):[];
  const currency=qualified && /^[A-Z]{3}$/.test(curve.currency || '') ? curve.currency:null;
  const symbol=({VND:'₫',USD:'$',EUR:'€'})[currency] || currency;
  const priceUnit=currency?symbol+'/kWh':'';
  let priceFresh=qualified && vendorReceiptFresh(curve);
  const host=div('vendor-power-chart station-power-panels');
  if (report.overview_curve_received_at && points.length) host.append(e('p',
    l('Bản biểu đồ nhận lúc ', 'Chart received at ') + date(report.overview_curve_received_at), 'small muted'));
  const historyNotice = report.monitoring_read_deferred
    ? l('Đang chờ lượt đọc công suất tiếp theo từ hãng.', 'Waiting for the next vendor power read.')
    : l('Chưa có lịch sử công suất từ hãng.', 'No vendor power history yet.');
  if(!points.length && !prices.length && !stationDayBounds(day,report.source_timezone)) {
    host.append(e('p',historyNotice,'muted'));return host;
  }
  const priceChannels=[['buy','Giá mua','Import tariff','price-buy'],['sell','Giá bán','Export tariff','price-sell']];
  const visible=new Set(prefs.visible || [...coreChannels,...phaseChannels,...priceChannels].map(c=>c[0]));
  let phasesShown=!!prefs.phases, selectedTime=null, pinned=false;
  const channels=()=>phasesShown?[...coreChannels,...phaseChannels]:coreChannels;
  const selectedChannels=()=>channels().filter(c=>visible.has(c[0]));
  const selectedPrices=()=>priceChannels.filter(c=>visible.has(c[0]));
  const format=(point,key)=>numeric(point?.values?.[key])?number(point.values[key]===0?0:key==='battery_soc'?point.values[key]:point.values[key]/1000,2)+(key==='battery_soc'?' %':' kW'):'—';
  const priceText=value=>value!==0 && (Math.abs(value)<0.000001 || Math.abs(value)>1e9)?String(value):number(value,10);
  const formatPrice=(point,key)=>priceFresh && numeric(point?.values?.[key])?priceText(point.values[key])+' '+priceUnit:'—';
  const toolbar=div('power-chart-legend'),priceLegend=div('power-chart-legend tariff-chart-legend');
  const plot=div('power-chart-plot'), tableHost=div('power-chart-table');
  tableHost.hidden=!prefs.table;plot.hidden=!!prefs.table;
  const mode=btn(prefs.table?l('Biểu đồ','Chart'):l('Bảng số liệu','Data table'),()=>{
    tableHost.hidden=!tableHost.hidden;plot.hidden=!tableHost.hidden;prefs.table=!tableHost.hidden;
    mode.textContent=tableHost.hidden?l('Bảng số liệu','Data table'):l('Biểu đồ','Chart');orientation.hidden = tableHost.hidden; if(!tableHost.hidden)renderTable();
  },'secondary');
  const phaseToggle=btn(l('Chỉ số phân tách pha','Phase breakdown'),()=>{
    phasesShown=!phasesShown;prefs.phases=phasesShown;phaseToggle.setAttribute('aria-pressed',String(phasesShown));renderLegend();render();
  },'secondary power-phase-toggle');
  phaseToggle.setAttribute('aria-pressed',String(phasesShown));
  phaseToggle.disabled=!points.some(p=>phaseChannels.some(([key])=>numeric(p.values?.[key])));
  if(phaseToggle.disabled)phaseToggle.title=l('Chưa có số đo từng pha trong kỳ này.','No phase readings in this period.');
  const observed = points.filter(point => [...coreChannels, ...phaseChannels].some(([key]) => numeric(point.values?.[key])));
  const exportChannels = [...coreChannels, ...phaseChannels].filter(([key]) =>
    observed.some(point => numeric(point.values?.[key])));
  const orientation = btn(prefs.matrix ? l('Theo mốc giờ','Time rows') : l('Theo chỉ số','Metric rows'), () => {
    prefs.matrix = !prefs.matrix;
    orientation.textContent = prefs.matrix ? l('Theo mốc giờ','Time rows') : l('Theo chỉ số','Metric rows');
    orientation.setAttribute('aria-pressed', String(!!prefs.matrix));
    renderTable();
  }, 'secondary');
  orientation.hidden = !prefs.table;
  orientation.setAttribute('aria-pressed', String(!!prefs.matrix));
  const download = btn(l('Tải CSV', 'Download CSV'), () => {
    const unit = key => key === 'battery_soc' ? '%' : 'W';
    downloadVendorSeries('station-power-' + day + '.csv',
      [l('Thời điểm đo (ISO 8601)', 'Measurement time (ISO 8601)'), l('Múi giờ nhà máy', 'Station timezone'),
        ...exportChannels.map(([key,vi,en]) => l(vi,en) + ' (' + unit(key) + ')')],
      observed.map(point => [point.timestamp, report.source_timezone,
        ...exportChannels.map(([key]) => point.values[key])]));
  }, 'secondary');
  download.disabled = !observed.length;
  const heading=div('power-chart-toolbar vendor-series-toolbar',
    div('vendor-series-heading row-wrap',e('strong',day || l('Chưa có ngày đo','Measurement day unavailable')),
      e('small', [report.source_timezone || l('Chưa rõ múi giờ','Timezone unavailable'),
        number(observed.length,0) + ' ' + l('mốc có số đo','reported timestamps'),
        seriesSpacing(observed.map(point => point.timestamp))].filter(Boolean).join(' · '), 'muted')),
    div('power-chart-actions',phaseToggle,mode,orientation,download));
  const saveVisibility=()=>{prefs.visible=[...visible];render();};
  function keyButton(channel, disabled=false) {
    const [key,vi,en,tone]=channel;
    const button=btn(l(vi,en),()=>{visible.has(key)?visible.delete(key):visible.add(key);button.setAttribute('aria-pressed',String(visible.has(key)));saveVisibility();},'power-chart-key '+tone);
    button.setAttribute('aria-pressed',String(visible.has(key)));button.disabled=disabled;
    if(disabled)button.title=l('Chưa có giá điện cho ngày này.','No tariffs for this day.');
    else if(key==='battery_w')button.title=l('Dương: sạc pin. Âm: xả pin.','Positive: charge. Negative: discharge.');
    else if(key==='grid_w')button.title=l('Dương: mua điện. Âm: lên lưới.','Positive: import. Negative: export.');return button;
  }
  function renderLegend() {
    toolbar.replaceChildren(...channels().filter(c=>c[0]!=='battery_soc').map(c=>keyButton(c)));
    priceLegend.replaceChildren(...priceChannels.map(c=>keyButton(c,!priceFresh || !prices.some(p=>numeric(p.values?.[c[0]])))),keyButton(coreChannels.find(c=>c[0]==='battery_soc')));
  }
  const times=()=>[...new Set([...points,...(priceFresh?prices:[])].map(p=>Date.parse(p.timestamp)))].sort((a,b)=>a-b);
  function renderTable() {
    const powerByTime=new Map(points.map(p=>[Date.parse(p.timestamp),p]));
    const priceByTime=new Map((priceFresh?prices:[]).map(p=>[Date.parse(p.timestamp),p]));
    const selected=selectedChannels(), priced=currency?selectedPrices():[];
    const stamps = times(), columns = [
      ...selected.map(([key,vi,en]) => [l(vi,en), index => format(powerByTime.get(stamps[index]),key)]),
      ...priced.map(([key,vi,en]) => [l(vi,en) + ' (' + priceUnit + ')', index => formatPrice(priceByTime.get(stamps[index]),key)]),
    ];
    const clock = stamps.map(ts => stationTime(new Date(ts).toISOString(), report.source_timezone));
    const label = l('Số đo công suất nhà máy','Station power readings');
    if (prefs.matrix && stamps.length && columns.length) {
      replaceKeepingTablePosition(tableHost, timeMatrix(ui, {table:label, metric:l('Chỉ số','Metric'),
        previous:l('Mốc trước','Earlier readings'), next:l('Mốc sau','Later readings'),
        range:(first,last,total) => l('Mốc ','Timestamps ') + number(first,0) + '–' + number(last,0) + ' / ' + number(total,0)},
      clock, columns, index => { prefs.matrixWindow = index; }, prefs.matrixWindow));
    } else {
      replaceKeepingTablePosition(tableHost, wideTable(ui.table(
        [l('Giờ nhà máy','Station time'), ...columns.map(([title]) => title)],
        clock.map((time,index) => [time, ...columns.map(([,value]) => value(index))])), label));
    }
  }
  const peaks=div('power-chart-peaks');
  for(const [key,vi,en,tone] of coreChannels.filter(c=>c[0]!=='battery_soc')) {
    const values=points.map(p=>p.values?.[key]).filter(numeric),peak=values.length?Math.max(...values):null,minimum=values.length?Math.min(...values):null;
    const range=key==='battery_w'||key==='grid_w';
    const peakVi={pv_w:'Công suất PV cực đại',load_w:'Công suất tải tối đa',battery_w:'Công suất cực đại khi sạc/xả pin',grid_w:'Lưới điện mua/bán điện đỉnh'};
    const tile=div('power-peak '+tone,e('span',l(peakVi[key] || vi,range?en:en+' peak'),'power-peak-label'),
      div('power-peak-value',e('strong',peak===null?'—':(range?number(minimum===0?0:minimum/1000,2)+' / ':'')+number(peak===0?0:peak/1000,2)),e('small',peak===null?'':'kW')));
    tile.title=range?l('Nhỏ nhất / lớn nhất trong số đo đã nhận.','Minimum / maximum of received readings.'):l('Cực đại trong số đo đã nhận.','Peak of received readings.');peaks.append(tile);
  }
  host.append(heading,peaks,priceLegend,plot,tableHost,toolbar);
  const source=e('details','','energy-source-detail');
  source.append(e('summary',l('Nguồn & thời gian','Source & time')),
    e('p',l('Công suất và giá điện giữ mốc thời gian riêng. Ô trống không được nội suy. Công suất pin: dương là sạc, âm là xả; điện lưới: dương là mua, âm là lên lưới.','Power and tariffs retain independent timestamps. Missing values are not interpolated. Battery: positive charge, negative discharge; grid: positive import, negative export.'),'small muted'));
  if(qualified)source.append(e('p',l('Giá điện nhận lúc: ','Tariffs received: ')+date(curve.received_at)+' · '+(currency || '—'),'small muted'));
  host.append(source);
  function render() {
    if(!tableHost.hidden)renderTable();plot.replaceChildren();
    const svg=node('svg',{viewBox:'0 0 900 540',class:'station-power-svg',role:'group','aria-label':l('Giá điện, SOC và công suất theo thời gian','Tariffs, SOC and power over time')});
    const bounds=stationDayBounds(day,report.source_timezone),grid=times();
    const validBounds=bounds && [...points,...prices].every(p=>Date.parse(p.timestamp)>=bounds[0] && Date.parse(p.timestamp)<bounds[1]);
    const [start,end]=validBounds?bounds:[grid[0]??Date.now(),grid.at(-1)??Date.now()+60000];
    const x=ts=>65+(ts-start)/Math.max(60000,end-start)*770;
    const powers=points.flatMap(p=>selectedChannels().filter(c=>c[0]!=='battery_soc').map(c=>p.values?.[c[0]])).filter(numeric);
    const power=powerAxis(powers),py=value=>465-(value-power.min)/(power.max-power.min)*175,sy=value=>210-value/100*150;
    const observedPrices=priceFresh?prices.flatMap(p=>selectedPrices().map(c=>p.values?.[c[0]])).filter(numeric):[];
    const axis=priceAxis(observedPrices),ty=value=>210-(value/axis.scale-axis.min)/(axis.max-axis.min)*150;
    const upper=node('g',{'data-panel':'tariff'}),lower=node('g',{'data-panel':'power'});
    upper.append(node('text',{x:65,y:24,class:'chart-panel-title'},l('Giá điện & SOC','Tariffs & SOC')));
    if(currency && priceFresh)upper.append(node('text',{x:65,y:46},priceUnit));
    upper.append(node('text',{x:849,y:46},'%'));
    for(let tick=0;tick<=100;tick+=25) {
      upper.append(node('line',{x1:65,x2:835,y1:sy(tick),y2:sy(tick),class:'chart-grid'}),node('text',{x:849,y:sy(tick)+4},String(tick)));
    }
    if(observedPrices.length)for(const tick of axis.ticks)upper.append(node('text',{x:54,y:ty(tick)+4,'text-anchor':'end'},priceText(tick)));
    else upper.append(node('text',{x:450,y:140,'text-anchor':'middle',class:'chart-empty-label'},l('Chưa có giá điện','No tariff data')));
    lower.append(node('text',{x:65,y:258,class:'chart-panel-title'},l('Công suất','Power')),node('text',{x:65,y:282},'kW'));
    for(const tick of power.ticks)lower.append(node('line',{x1:65,x2:835,y1:py(tick),y2:py(tick),class:'chart-grid'}),node('text',{x:54,y:py(tick)+4,'text-anchor':'end'},number(tick/1000,1)));
    if(!points.length)lower.append(node('text',{x:450,y:380,'text-anchor':'middle',class:'chart-empty-label'},historyNotice));
    const ticks=validBounds?6:5;
    for(let tick=0;tick<=ticks;tick++) {
      const ts=start+(end-start)*tick/ticks;
      svg.append(node('text',{x:x(ts),y:500,'text-anchor':tick===0?'start':tick===ticks?'end':'middle'},validBounds&&tick===ticks?'24:00':stationTime(new Date(ts).toISOString(),report.source_timezone)));
    }
    function trace(parent,rows,key,tone,y) {
      const group=node('g',{class:'power-chart-trace '+tone,'data-metric':key});let previous=null,path='';
      for(const [index,point] of rows.entries()) {
        const value=point.values?.[key],time=Date.parse(point.timestamp);
        if(!numeric(value)){previous=null;continue;}
        path+=(previous!==null&&time>previous&&time-previous<=300000?' L':' M')+x(time)+' '+y(value);
        const next=rows[index+1];
        if((previous===null||time-previous>300000)&&(!next||!numeric(next.values?.[key])||Date.parse(next.timestamp)-time>300000))group.append(node('circle',{cx:x(time),cy:y(value),r:3,class:'power-isolated-point'}));
        previous=time;
      }
      group.append(node('path',{d:path}));parent.append(group);
    }
    for(const [key,,,tone] of selectedChannels())trace(key==='battery_soc'?upper:lower,points,key,tone,key==='battery_soc'?sy:py);
    if(priceFresh)for(const [key,,,tone] of selectedPrices())trace(upper,prices,key,tone,ty);
    svg.append(upper,lower);
    const cross=node('line',{y1:55,y2:470,class:'chart-crosshair'}),markers=node('g',{class:'power-inspection-markers'});svg.append(cross,markers);
    const inspector=div('chart-inspector');inspector.hidden=true;inspector.setAttribute('role','tooltip');
    const hit=node('rect',{x:65,y:55,width:770,height:415,class:'chart-hit-target',tabindex:0,role:'slider','aria-label':l('Chọn thời điểm để xem thông số','Select time to inspect readings'),'aria-valuemin':0,'aria-valuemax':Math.max(0,grid.length-1)});
    const powerByTime=new Map(points.map(p=>[Date.parse(p.timestamp),p])),priceByTime=new Map((priceFresh?prices:[]).map(p=>[Date.parse(p.timestamp),p]));
    const hide=()=>{inspector.hidden=true;cross.classList.remove('is-visible');markers.replaceChildren();};
    const showAt=ts=>{
      selectedTime=ts;const point=powerByTime.get(ts),price=priceByTime.get(ts);
      inspector.replaceChildren(e('strong',stationTime(new Date(ts).toISOString(),report.source_timezone)));
      markers.replaceChildren();const list=e('dl');let known=false;
      const addMark=(key,tone,value,y)=>{const group=node('g',{class:'power-chart-trace '+tone});group.append(node('circle',{cx:x(ts),cy:y(value),r:3.5,class:'power-isolated-point'}));markers.append(group);};
      for(const [key,vi,en,tone] of selectedChannels()) {
        list.append(e('dt',l(vi,en),'inspector-series '+tone),e('dd',format(point,key)));
        if(numeric(point?.values?.[key])){known=true;addMark(key,tone,point.values[key],key==='battery_soc'?sy:py);}
      }
      if(currency)for(const [key,vi,en,tone] of selectedPrices()) {
        list.append(e('dt',l(vi,en),'inspector-series '+tone),e('dd',formatPrice(price,key)));
        if(priceFresh&&numeric(price?.values?.[key])){known=true;addMark(key,tone,price.values[key],ty);}
      }
      inspector.append(known?list:e('p',l('Chưa có số đo tại thời điểm này.','No reading at this time.')));
      inspector.hidden=false;cross.setAttribute('x1',x(ts));cross.setAttribute('x2',x(ts));cross.classList.add('is-visible');
      hit.setAttribute('aria-valuenow',Math.max(0,grid.indexOf(ts)));hit.setAttribute('aria-valuetext',stationTime(new Date(ts).toISOString(),report.source_timezone));
    };
    const inspectPointer=event=>{
      const matrix=svg.getScreenCTM();if(!matrix)return;const point=svg.createSVGPoint();point.x=event.clientX;point.y=event.clientY;
      const local=point.matrixTransform(matrix.inverse()),ts=start+Math.max(0,Math.min(1,(local.x-65)/770))*(end-start);
      const nearest=grid.reduce((best,value)=>Math.abs(value-ts)<Math.abs(best-ts)?value:best,grid[0]??ts);
      showAt(Math.abs(nearest-ts)<=150000?nearest:ts);
    };
    hit.onpointermove=event=>{if(!pinned)inspectPointer(event);};
    hit.onfocus=()=>showAt(selectedTime??grid.at(-1)??start);
    hit.onclick=event=>{if(event.detail)inspectPointer(event);else showAt(selectedTime??grid.at(-1)??start);pinned=!pinned;};
    hit.onkeydown=event=>{
      let index=grid.indexOf(selectedTime);if(index<0)index=0;
      const target={ArrowLeft:index-1,ArrowRight:index+1,Home:0,End:grid.length-1}[event.key];
      if(target!==undefined){event.preventDefault();if(grid.length)showAt(grid[Math.max(0,Math.min(grid.length-1,target))]);}
      if(event.key==='Escape'){event.stopPropagation();pinned=false;hide();}
    };
    hit.onblur=()=>{pinned=false;hide();};svg.onpointerleave=()=>{if(!pinned&&document.activeElement!==hit)hide();};
    svg.append(hit);plot.append(svg,inspector);if(pinned&&selectedTime!==null)showAt(selectedTime);
  }
  renderLegend();render();
  if(qualified)host.append(receiptView(curve,fresh=>{if(priceFresh!==fresh){priceFresh=fresh;renderLegend();render();}},'tariff-expiry'));
  return host;
}

function priceAxis(values) {
  const scale=Math.max(0,...values.map(Math.abs)) || 1;
  const low=Math.min(0,...values.map(v=>v/scale)),high=Math.max(0,...values.map(v=>v/scale)),range=high-low || 1;
  const magnitude=10**Math.floor(Math.log10(range/4)),step=([1,2,2.5,5,10].find(n=>n*magnitude>=range/4)||10)*magnitude;
  const min=Math.floor(low/step)*step,max=high===low?min+step:Math.ceil(high/step)*step;
  return {min,max,scale,ticks:Array.from({length:Math.round((max-min)/step)+1},(_,i)=>(min+i*step)*scale).filter(Number.isFinite)};
}
