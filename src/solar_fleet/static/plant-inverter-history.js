import { l } from './i18n.js';
import { deviceVendorChart } from './device-vendor-chart.js';
import { equipmentCatalog } from './equipment-labels.js';

export function plantInverterHistory(ctx, siteId, data, {rememberSelection = false} = {}) {
  if (!data.vendor_inverter_chart_ids?.length) return null;
  const authorized = new Set(data.vendor_inverter_chart_ids);
  const choices = equipmentCatalog(data.equipment?.items).filter(item => authorized.has(item.device.id));
  if (!choices.length) return null;
  const options = choices.map(item => [item.device.id, item.label]);
  const scope = ctx.div('stack gap-sm plant-device-history');
  const heading = ctx.div('row plant-device-history-heading', ctx.badge(l('Dữ liệu biến tần', 'Inverter readings'), 'blue'));
  const chart = ctx.div('stack');
  const locationAtRender = location.hash;
  const accountAtRender = ctx.state.me?.user?.id;
  scope.dataset.chartScope = JSON.stringify([accountAtRender, siteId, locationAtRender,
    data.vendor_inverter_chart_revision, options]);
  const preferenceScope = JSON.stringify([accountAtRender, siteId, data.vendor_inverter_chart_revision]);
  if (rememberSelection && ctx.state.inverterChartSelection?.scope !== preferenceScope) {
    ctx.state.inverterChartSelection = {scope:preferenceScope, device:options[0][0], channels:new Map()};
  }
  const prefs = rememberSelection ? ctx.state.inverterChartSelection : null;
  const initial = options.some(([id]) => id === prefs?.device) ? prefs.device : options[0][0];
  const show = id => {
    if (prefs) {
      prefs.device = id;
      if (!prefs.channels.has(id)) prefs.channels.set(id, {});
    }
    chart.replaceChildren(deviceVendorChart(ctx, id, {siteId, focusKind:'operation', autoLoad:rememberSelection,
      selection:prefs?.channels.get(id),
      inContext:() => ctx.state.me?.user?.id === accountAtRender &&
        (ctx.state.site || ctx.state.stationReportCenter?.subject) === siteId && location.hash === locationAtRender}));
  };
  if (options.length === 1) heading.append(ctx.e('strong', options[0][1]));
  else {
    const picker = ctx.select(options, initial);
    picker.onchange = () => show(picker.value);
    heading.append(ctx.field(l('Biến tần hiển thị','Chart inverter'), picker));
  }
  if (prefs) heading.append(ctx.btn(l('Mở báo cáo biến tần', 'Open inverter report'), () => {
    if (!scope.isConnected || ctx.state.site !== siteId ||
        ctx.state.me?.user?.id !== accountAtRender || location.hash !== locationAtRender) return;
    const device = prefs.device;
    ctx.state.inverterReportCenter = {
      mode:'operation', subject:device,
      chartStart:{account:accountAtRender, siteId, device, selection:{...prefs.channels.get(device)}},
    };
    return ctx.go('reports', '', 'inverter-report');
  }, 'secondary'));
  scope.append(heading, chart);
  show(initial);
  return scope;
}

export function useStationPower(data) {
  const report = data.vendor_report;
  return (data.vendor_station_history_available && data.vendor_overview_read?.available)
    || report?.power_curve?.length || (report?.source_timezone && report?.source_clock &&
    (data.vendor_station_history_available !== false || !data.vendor_inverter_chart_ids?.length));
}
