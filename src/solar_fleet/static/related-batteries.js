import {l,number} from './i18n.js';
import {icon} from './icons.js';
import {equipmentCatalog} from './equipment-labels.js';
import {receiptView} from './vendor-freshness.js';
import {powerQuantity} from './ui-visuals.js';

const batteryTypes=new Set(['BATTERY','BAT_SYS','BATTERY_SYSTEM','BATTERY_BANK','BATTERY_RACK']);
const numeric=v=>typeof v==='number'&&Number.isFinite(v);

// Associations are explicit vendor reports, never electrical/control acceptance.
// Each child retains its own receipt; no averaging, sum or station fallback.
function batteryProjection(device,related={}) {
  if(related?.parent_id!==device.id || related.site_id!==device.site_id ||
    related.quality!=='VENDOR_REPORTED' || related.control_eligible!==false)return null;
  const direct=(Array.isArray(related.children)?related.children:[]).filter(child=>
    child?.parent_id===device.id && child.site_id===device.site_id && child.id!==device.id &&
    typeof child.id==='string' && batteryTypes.has(child.type));
  if(!direct.length || direct.length>200 || new Set(direct.map(c=>c.id)).size!==direct.length)return null;
  const bankByLeaf=new Map(),children=[];
  for(const child of direct) {
    const nested=child.type==='BATTERY_BANK'&&Array.isArray(child.children)?child.children.filter(leaf=>
      leaf?.parent_id===child.id && leaf.site_id===device.site_id && leaf.id!==device.id &&
      leaf.id!==child.id && typeof leaf.id==='string' && batteryTypes.has(leaf.type)):[];
    if(nested.length)for(const leaf of nested){bankByLeaf.set(leaf.id,child);children.push(leaf);}
    else children.push(child);
  }
  if(children.length>200 || new Set(children.map(c=>c.id)).size!==children.length)return null;
  return {direct,children,bankByLeaf};
}

export function relatedBatteries(ui,device,related={}) {
  if(!batteryProjection(device,related))return null;
  const {e,div,btn}=ui;
  const details=e('details','','related-batteries');
  const title=e('summary');
  const count=e('b');
  title.append(icon('battery'),e('span',l('Pin liên kết','Related batteries')),count);
  const list=div('related-battery-list');
  const rows=new Map();
  function update(next) {
    const projection=batteryProjection(device,next);
    if(!projection) {
      details.hidden=true;list.replaceChildren();rows.clear();count.textContent='0';return;
    }
    details.hidden=false;
    const {direct,children,bankByLeaf}=projection;
    count.textContent=String(children.length);
    const childById=new Map([...direct,...children].map(child=>[child.id,child]));
    const inventory=(ui.state?.fleet?.devices || children).map(device=>({...device,...childById.get(device.id)}));
    const inventoryIds=new Set(inventory.map(device=>device.id));
    for(const child of childById.values())if(!inventoryIds.has(child.id))inventory.push(child);
    const labels=new Map(equipmentCatalog(inventory,ui.state?.fleet?.sites || []).map(entry=>[entry.device.id,entry]));
    const catalog=children.map(child=>labels.get(child.id));
    catalog.sort((a,b)=>{
      const ap=a.device.port,bp=b.device.port;
      return ap!=null&&bp!=null?Number(ap)-Number(bp):ap!=null?-1:bp!=null?1:0;
    });
    const retained=new Set();
    for(const [index,entry] of catalog.entries()) {
      const child=entry.device;
      const identity=JSON.stringify([child.site_id,child.parent_id,child.vendor_id,child.type,child.port]);
      const port=typeof child.port==='string'&&/^[0-9]{1,2}$/.test(child.port)?l('Cổng ','Port ')+child.port:null;
      const label=entry.generated&&port?l('Pin · ','Battery · ')+port:entry.title;
      const bank=bankByLeaf.get(child.id),parentLabel=bank?labels.get(bank.id)?.title:null;
      let item=rows.get(child.id);
      if(item && item.identity!==identity){item.row.remove();rows.delete(child.id);item=null;}
      if(!item) {
        const soc=e('strong'),power=e('strong'),values=div('related-battery-values');
        const receipt=receiptView({},()=>{},'related-battery-receipt');
        values.append(div('related-battery-soc',e('span','SOC','small muted'),soc),
          div('related-battery-power',e('span',l('Công suất hãng','Reported power'),'small muted'),power));
        receipt.append(values);
        const name=btn&&ui.deviceDetail?btn(label,()=>ui.deviceDetail(child.id),'link'):e('b',label);
        const context=e('span','','small muted'),serial=e('span','','small muted');
        const row=div('related-battery-row',div('related-battery-name',name,context,serial),receipt);
        item={identity,row,name,context,serial,receipt,soc,power};rows.set(child.id,item);
      }
      item.name.textContent=label;
      item.context.textContent=[parentLabel,port].filter(Boolean).join(' · ');
      item.context.hidden=!item.context.textContent;
      item.serial.textContent=entry.serial;
      const reading=child.reading || {};
      const meta=reading.quality==='VENDOR_REPORTED' && reading.control_eligible===false?reading:{};
      item.receipt.configure(meta,fresh=>{
        item.soc.textContent=fresh&&numeric(reading.soc_pct)&&reading.soc_pct>=0&&reading.soc_pct<=100?number(reading.soc_pct,1)+' %':'—';
        item.power.textContent=powerQuantity(fresh?reading.power_kw:null);
      });
      retained.add(child.id);
      // Leave unchanged rows mounted so an open disclosure or focused device
      // link survives a reading update. Reorder only an actual topology change.
      if(list.children[index]!==item.row)list.insertBefore(item.row,list.children[index] || null);
    }
    for(const [id,item] of rows)if(!retained.has(id)){item.row.remove();rows.delete(id);}
  }
  details.append(title,list);
  details.updateData=update;
  update(related);
  return details;
}
