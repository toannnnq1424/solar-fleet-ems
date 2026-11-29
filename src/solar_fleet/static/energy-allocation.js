import { l, number } from './i18n.js';
import { energyDistribution } from './energy-distribution.js';

const sources = ['solar', 'battery', 'grid', 'third_party', 'generator'];
const targets = ['battery', 'load', 'grid'];
const label = key => ({solar:l('Mặt trời','Solar'), battery:l('Pin','Battery'),
  grid:l('Lưới điện','Grid'), load:l('Sử dụng tải','Load use'),
  third_party:l('Nguồn bên thứ ba','Third-party source'), generator:l('Máy phát điện','Generator')})[key];
const finite = v => typeof v === 'number' && Number.isFinite(v) && v >= 0;
const close = (a,b) => finite(a) && finite(b) && Math.abs(a-b) <= Math.max(.02,b*.0001);
const amount = v => finite(v) ? number(v >= 1000 ? v/1000 : v,2)+(v >= 1000?' MWh':' kWh') : '—';
const ns = 'http://www.w3.org/2000/svg';
let sequence = 0;
const svg = (tag,attrs={},text=null) => {
  const el=document.createElementNS(ns,tag);
  for(const [k,v] of Object.entries(attrs)) el.setAttribute(k,v);
  if(text!==null) el.textContent=text;
  return el;
};

// Explicit interval edges only. This chart does not derive paths from power,
// independent energy totals, self-use rates or electrical topology.
export function energyAllocation(ui, allocation) {
  const root=ui.div('energy-allocation');
  root.append(ui.div('allocation-heading',ui.e('h3',l('Nguồn năng lượng','Energy source')),
    ui.e('h3',l('Điểm đến năng lượng','Energy destination'))));
  const edges=allocation?.edges;
  const pairs=new Set();
  const valid=allocation?.status==='REPORTED' && Array.isArray(edges) && edges.length>0 && edges.length<=15 &&
    edges.every(e=>sources.includes(e.source)&&targets.includes(e.target)&&finite(e.energy_kwh)&&
      !pairs.has(e.source+':'+e.target)&&pairs.add(e.source+':'+e.target));
  if(!valid) {
    root.append(ui.e('p',l('Chưa có dữ liệu dòng chảy năng lượng cho kỳ này.','No energy-flow data for this period.'),'allocation-unavailable muted'));
    return root;
  }
  const totals=[allocation.sources_kwh||{},allocation.targets_kwh||{}];
  const sums=[{},{}];
  for(const e of edges) {
    sums[0][e.source]=(sums[0][e.source]||0)+e.energy_kwh;
    sums[1][e.target]=(sums[1][e.target]||0)+e.energy_kwh;
  }
  const columns=[sources,targets].map((order,i)=>order.filter(k=>k in sums[i] || k in totals[i]));
  const total=edges.reduce((a,e)=>a+e.energy_kwh,0);
  if(!finite(total)) {
    root.append(ui.e('p',l('Dữ liệu dòng chảy không hợp lệ.','Invalid energy-flow data.'),'allocation-unavailable muted'));
    return root;
  }
  const complete=columns.every((keys,i)=>keys.length && keys.every(k=>close(totals[i][k],sums[i][k]||0)));
  const chart=svg('svg',{viewBox:'0 0 700 540',role:'img','aria-label':l('Dòng chảy năng lượng','Energy flow'),class:'allocation-chart'});
  const defs=svg('defs');chart.append(defs);
  const prefix='allocation-'+ ++sequence;
  const n=Math.max(...columns.map(c=>c.length));
  // Keep a reported zero (and an unknown native total) visible on short nodes,
  // without drawing a fictitious ribbon or estimating the missing total.
  const minimumHeight=72;
  const scale=total>0 ? (540-12*(n-1)-minimumHeight*n)/total : 0;
  const layouts=columns.map((keys,i)=>{
    let y=0;
    return Object.fromEntries(keys.map(k=>{
      const height=minimumHeight+(sums[i][k]||0)*scale;
      const node={y,height,cursor:y+minimumHeight/2};y+=height+12;
      return [k,node];
    }));
  });
  const ordered=[...edges].sort((a,b)=>sources.indexOf(a.source)-sources.indexOf(b.source)||targets.indexOf(a.target)-targets.indexOf(b.target));
  for(const [index,e] of ordered.entries()) {
    if(e.energy_kwh===0) continue;
    const a=layouts[0][e.source],b=layouts[1][e.target],width=e.energy_kwh*scale;
    const gradient=svg('linearGradient',{id:prefix+'-'+index,x1:'0%',x2:'100%',y1:'0%',y2:'0%'});
    gradient.append(svg('stop',{offset:'0%',class:'allocation-color '+e.source}),svg('stop',{offset:'100%',class:'allocation-color '+e.target}));
    defs.append(gradient);
    const path=svg('path',{d:`M170 ${a.cursor} C330 ${a.cursor} 370 ${b.cursor} 530 ${b.cursor} L530 ${b.cursor+width} C370 ${b.cursor+width} 330 ${a.cursor+width} 170 ${a.cursor+width} Z`,
      fill:`url(#${prefix}-${index})`,class:'allocation-link',tabindex:0,
      'aria-label':label(e.source)+' → '+label(e.target)+': '+amount(e.energy_kwh),
      'data-source':e.source,'data-target':e.target});
    path.append(svg('title',{},label(e.source)+' → '+label(e.target)+' · '+amount(e.energy_kwh)));
    chart.append(path);a.cursor+=width;b.cursor+=width;
  }
  columns.forEach((keys,i)=>keys.forEach(k=>{
    const node=layouts[i][k],x=i?530:0;
    const g=svg('g',{class:'allocation-node '+k,tabindex:0,'data-side':i?'target':'source','data-node':k});
    g.append(svg('rect',{x,y:node.y,width:170,height:node.height,rx:11,class:'allocation-node-bg'}));
    g.append(svg('text',{x:x+12,y:node.y+25,class:'allocation-node-label'},label(k)));
    // Missing native totals stay unknown, even when some edges are present.
    g.append(svg('text',{x:x+12,y:node.y+57,class:'allocation-node-value'},amount(totals[i][k])));
    if(complete && total>0 && node.height>=110) g.append(svg('text',{x:x+12,y:node.y+node.height-13,class:'allocation-node-percent'},number(totals[i][k]/total*100,2)+'%'));
    const hint=label(k)+' · '+amount(totals[i][k]);g.setAttribute('aria-label',hint);g.append(svg('title',{},hint));
    chart.append(g);
  }));
  root.append(ui.div('allocation-chart-scroll',chart));
  if(!complete) root.append(ui.e('p',l('Chỉ hiển thị các luồng đã nhận.','Only reported flows are shown.'),'allocation-partial small muted'));
  const detail=ui.e('details','','allocation-details');detail.append(ui.e('summary',l('Số liệu dòng chảy','Energy-flow values')));
  for(const e of edges) detail.append(ui.div('fact',ui.e('span',label(e.source)+' → '+label(e.target)),ui.e('strong',amount(e.energy_kwh))));
  root.append(detail);
  return root;
}

export function energyBreakdown(ui, period, prefs={}) {
  const root=ui.div('energy-breakdown');
  const tabs=ui.div('segmented energy-breakdown-tabs');
  tabs.setAttribute('role','group');tabs.setAttribute('aria-label',l('Cách xem năng lượng','Energy view'));
  const content=ui.div('energy-breakdown-content');
  function draw(view) {
    prefs.energyView=view;
    for(const button of tabs.children) button.setAttribute('aria-pressed',String(button.dataset.view===view));
    content.replaceChildren(view==='flow'?energyAllocation(ui,period?.allocation):energyDistribution(ui,period?.distribution));
  }
  for(const [id,title] of [['consumption',l('Giám sát tiêu thụ','Consumption monitoring')],['flow',l('Dòng chảy năng lượng','Energy flow')]]) {
    const button=ui.btn(title,()=>draw(id),'secondary');button.dataset.view=id;tabs.append(button);
  }
  draw(prefs.energyView==='flow'?'flow':'consumption');
  root.append(tabs,content);return root;
}
