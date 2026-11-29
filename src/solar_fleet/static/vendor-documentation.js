import { l, language } from './i18n.js';
import { icon } from './icons.js';

const documentKinds = {
  user_manual: ['Hướng dẫn sử dụng', 'User manual'],
  protocol: ['Tài liệu giao thức', 'Protocol documentation'],
};

export function vendorDocumentation(ui, deviceId) {
  const {e, div, p, btn, api} = ui;
  const content = div('stack gap-xs');
  content.tabIndex = -1;
  const status = p('', 'small muted');
  status.setAttribute('role', 'status');
  status.hidden = true;
  const retry = btn(l('Thử lại','Try again'), () => load(true), 'secondary');
  retry.hidden = true;
  const root = div('review-tool vendor-documentation',
    e('h4',l('Tài liệu hãng','Vendor documentation')),status,content,retry);
  async function load(fromRetry) {
    if (fromRetry && !root.isConnected) return;
    retry.disabled = true;
    status.textContent = l('Đang tải tài liệu…','Loading documentation…');
    status.hidden = false;
    content.setAttribute('aria-busy', 'true');
    content.replaceChildren();
    try {
      const result = await api('/devices/' + encodeURIComponent(deviceId) + '/documentation');
      if (!root.isConnected) return;
      if (result?.device_id !== deviceId || !Array.isArray(result.documents)) throw new Error('invalid_documentation');
      const links = [];
      for (const doc of result.documents) {
        if (typeof doc?.url !== 'string' || typeof doc.title !== 'string') continue;
        let url;
        try { url = new URL(doc.url); } catch { continue; }
        if (url.protocol !== 'https:' || url.username || url.password) continue;
        const label = doc.label?.[language] || (Object.hasOwn(documentKinds, doc.kind)
          ? l(...documentKinds[doc.kind]) : l('Trang thông tin hãng','Vendor information'));
        const link = e('a','','vendor-documentation-link');
        link.href = url.href;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.setAttribute('aria-description', l('Mở trong thẻ mới', 'Opens in a new tab'));
        link.append(icon('report'),div('stack gap-xs',e('strong',label),e('small',doc.title,'muted')),icon('arrowUpRight'));
        links.push(link);
      }
      content.replaceChildren(...(links.length ? links : [
        p(l('Danh mục chưa có tài liệu khớp với thiết bị hoặc nền tảng hãng này.',
          'The catalogue has no documentation matching this equipment or vendor platform.'),'small muted'),
      ]));
      retry.hidden = true;
      if (fromRetry) content.focus({preventScroll: true});
    } catch (error) {
      if (!root.isConnected) return;
      const unavailable = error.status === 403 || error.status === 404;
      const message = p(unavailable
        ? l('Tài liệu của thiết bị này không khả dụng. Hãy kiểm tra nhà máy hoặc thiết bị đã chọn.',
          'Documentation for this equipment is unavailable. Check the selected plant or equipment.')
        : l('Chưa tải được tài liệu.','Could not load documentation.'),'small muted');
      message.setAttribute('role', 'alert');
      content.replaceChildren(message);
      retry.hidden = unavailable;
      if (fromRetry && unavailable) content.focus({preventScroll: true});
    } finally {
      status.hidden = true;
      content.removeAttribute('aria-busy');
      retry.disabled = false;
    }
  }
  // The local registry lookup starts after the caller attaches the component.
  queueMicrotask(load);
  return root;
}
