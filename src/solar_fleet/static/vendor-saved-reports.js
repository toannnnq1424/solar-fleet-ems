import { l } from './i18n.js';
import { icon } from './icons.js';
import { equipmentCatalog } from './equipment-labels.js';

export function savedVendorReports(ui, site) {
  const {e,div,p,api} = ui;
  const device = equipmentCatalog(ui.devices(),ui.sites())
    .find(entry=>entry.device.site_id===site.id && entry.group==='inverter' &&
      !entry.device.metadata?.discovery_missing &&
      (!site.integration_id || entry.device.integration_id===site.integration_id))?.device;
  const root = e('details','','reading-details vendor-saved-reports');
  root.append(e('summary',l('Báo cáo đã lưu tại hãng','Reports saved with the vendor')));
  if (!device) {
    root.append(p(l('Chưa có biến tần để đọc báo cáo.','No inverter available to read reports.'),'small muted'));
    return root;
  }
  const status = e('span','','small muted');
  status.setAttribute('role','status');
  const list = div('stack vendor-saved-report-list');
  let page = 1, requestedPage = 1, hasMore = false, busy = false, retired = false;
  // Keep values, not mutable inventory objects, across the asynchronous read.
  const deviceScope = item => JSON.stringify(item ? [item.id,item.site_id,item.integration_id,
    item.vendor_id,item.type,!!item.metadata?.discovery_missing] : null);
  const siteScope = item => JSON.stringify(item ? [item.id,item.integration_id,item.vendor_id] : null);
  const authority = () => JSON.stringify([ui.state?.site || '',ui.state?.me?.user?.id,
    ui.state?.me?.user?.role,ui.state?.me?.user?.site_ids]);
  const deviceId = device.id, binding = deviceScope(device), plantBinding = siteScope(site);
  const openingAuthority = authority(), openingRoute = globalThis.location?.hash;
  const inScope = () => authority()===openingAuthority && globalThis.location?.hash===openingRoute &&
    ui.sites().some(item=>siteScope(item)===plantBinding) &&
    ui.devices().some(item=>deviceScope(item)===binding);
  const current = () => root.isConnected && !retired && inScope();
  const read = e('button',l('Đọc báo cáo đã lưu','Read saved reports'),'secondary');
  read.type = 'button';
  const readLabel = e('span',l('Đọc báo cáo đã lưu','Read saved reports'));
  read.onclick = () => load(requestedPage);
  read.replaceChildren(icon('refresh'),readLabel);
  const previous = e('button',l('Trang trước','Previous page'),'secondary');
  const next = e('button',l('Trang sau','Next page'),'secondary');
  previous.type = next.type = 'button';
  previous.onclick = () => load(page-1);
  next.onclick = () => load(page+1);
  const pagination = div('review-pagination',previous,next);
  const pageFormat = new Intl.NumberFormat();
  pagination.hidden = true;
  function updateControls() {
    const disabled = busy || retired || !inScope();
    read.disabled = disabled;
    previous.disabled = disabled || page<=1;
    next.disabled = disabled || !hasMore || page>=50;
  }
  function retire() {
    if (!root.isConnected) return;
    retired = true;
    list.replaceChildren();
    pagination.hidden = true;
    status.textContent = l('Phạm vi đã thay đổi. Hãy mở lại báo cáo.','The scope changed. Reopen reports.');
    updateControls();
  }
  async function load(targetPage) {
    if (busy || !Number.isInteger(targetPage) || targetPage<1 || targetPage>50 ||
        (targetPage>page && !hasMore)) return;
    if (!current()) { retire(); return; }
    busy = true;
    requestedPage = targetPage;
    readLabel.textContent = l('Đọc báo cáo đã lưu','Read saved reports');
    status.textContent = l('Đang đọc…','Reading…');
    updateControls();
    try {
      const result = await api('/devices/' + encodeURIComponent(deviceId) + '/station-saved-reports',{page:targetPage});
      if (!current()) { retire(); return; }
      if (result?.device_id!==deviceId || typeof result.available!=='boolean') throw new Error('invalid_saved_reports');
      if (!result.available) {
        list.replaceChildren();
        status.textContent = l('Kết nối chưa hỗ trợ danh sách này.','This connection does not support saved reports.');
        read.hidden = true;
        pagination.hidden = true;
        return;
      }
      if (result.page!==targetPage || typeof result.has_more!=='boolean' ||
          !Array.isArray(result.reports) || result.reports.length>15) throw new Error('invalid_saved_reports');
      const cards = result.reports.map(report => {
        if (typeof report?.name!=='string' || !report.name.trim() || [...report.name].length>200 ||
            typeof report.created_text!=='string' || !/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(report.created_text) ||
            !['READY','RECORDED','UNKNOWN'].includes(report.state)) throw new Error('invalid_saved_reports');
        const created = new Date(report.created_text.replace(' ','T')+'Z');
        if (!Number.isFinite(created.valueOf()) || created.getUTCFullYear()<1 ||
            created.toISOString().slice(0,19)!==report.created_text.replace(' ','T')) throw new Error('invalid_saved_reports');
        // Format the vendor wall clock without assigning the browser's time zone.
        const createdLabel = new Intl.DateTimeFormat(undefined,{
          dateStyle:'short',timeStyle:'short',timeZone:'UTC',
        }).format(created);
        const row = div('vendor-saved-report',icon('report'),div('stack gap-xs',
          e('strong',report.name),e('small',l('Tạo theo giờ hãng ','Created in vendor time ')+createdLabel,'muted')));
        let url;
        try { url = new URL(report.download_url); } catch {}
        if (report.state==='READY' && url?.protocol==='https:' && !url.username && !url.password) {
          const link = e('a',l('Tải XLSX','Download XLSX'),'vendor-saved-report-download');
          link.href = url.href; link.target = '_blank'; link.rel = 'noopener noreferrer';
          link.addEventListener('click', event => {
            if (current()) return;
            event.preventDefault();
            retire();
          });
          link.prepend(icon('download')); row.append(link);
        } else row.append(e('span',report.state==='RECORDED' ? l('Đã lưu','Saved') :
          l('Tệp chưa sẵn sàng','File not available'),'small muted'));
        return row;
      });
      page = targetPage; hasMore = result.has_more;
      status.textContent = l('Trang ','Page ')+pageFormat.format(page) + (page===50 && hasMore ?
        l(' · Đã đến giới hạn tra cứu.',' · Lookup limit reached.') : '');
      list.replaceChildren(...(cards.length ? cards : [p(
        l('Trang này chưa có báo cáo riêng của nhà máy.','No report for this plant on this page.'),'small muted')]));
      pagination.hidden = page===1 && !hasMore;
    } catch (error) {
      if (!current() || [401,403,404,409].includes(error?.status)) {
        retire();
      } else {
        readLabel.textContent = l('Thử lại trang báo cáo','Retry report page');
        const retainedPage = list.childElementCount && targetPage!==page
          ? l(' Đang hiển thị trang ',' Showing page ')+pageFormat.format(page)+'.' : '';
        status.textContent = l('Chưa đọc được trang ','Could not read page ')+pageFormat.format(targetPage)+
          l('. Hãy thử lại.','. Try again.')+retainedPage;
      }
    } finally {
      busy = false;
      updateControls();
    }
  }
  root.append(div('vendor-saved-report-controls',read,status),list,pagination);
  updateControls();
  return root;
}
