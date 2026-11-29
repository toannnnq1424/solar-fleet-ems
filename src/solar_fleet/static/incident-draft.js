import { l, t } from './i18n.js';
import { icon } from './icons.js';

export function openIncidentDraft(ui, {equipment, title: initialTitle = '', context = '', onSaved, parent} = {}) {
  const {e, div, btn, field, form, input, select, siteSelect, api, closeDialog, showDialog} = ui;
  const titleText = l('Ghi nhận cảnh báo','Record alert');
  const nested = parent ? e('dialog', '', 'incident-draft-dialog') : null;
  const cancel = nested ? () => nested.close() : closeDialog;
  const title = input('text',initialTitle.slice(0,200),true);
  title.maxLength = 200;
  const description = e('textarea');
  description.required = true; description.rows = 4; description.maxLength = 4000;
  description.value = context.slice(0,4000);
  const severity = select([['critical',l('Nguy cấp','Critical')],['high',l('Cao','High')],
    ['medium',l('Trung bình','Medium')],['low',l('Thấp','Low')]],'medium');
  const site = equipment ? null : siteSelect();
  const draft = form(async () => {
    const body = {site_id:equipment?.device.site_id || site.value, title:title.value,
      description:description.value, severity:severity.value};
    if (equipment) body.device_id = equipment.device.id;
    const record = await api('/records/incident',body);
    if (!draft.isConnected) return;
    cancel();
    await onSaved?.(record);
  }, undefined, cancel);
  draft.finish(equipment ? div('incident-draft-scope',e('strong',equipment.label),
    e('small',[equipment.site,equipment.vendor].filter(Boolean).join(' · '),'muted')) : field(t('plants'),site),
    field(t('name'),title),field(l('Mô tả','Description'),description),field(l('Mức độ','Severity'),severity));
  if (!nested) {
    showDialog(titleText,draft);
    return;
  }
  const close = btn('', cancel, 'icon-button');
  close.append(icon('close'));
  close.setAttribute('aria-label', l('Đóng', 'Close'));
  nested.setAttribute('aria-label', titleText);
  nested.append(div('dialog-heading', e('h2', titleText), close), div('incident-draft-body',draft));
  nested.addEventListener('close', () => nested.remove(), {once:true});
  parent.append(nested);
  nested.showModal();
  title.focus();
}
