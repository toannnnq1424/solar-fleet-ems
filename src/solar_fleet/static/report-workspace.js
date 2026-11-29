import { l, number } from "./i18n.js";
import { metricTiles, dailyEnergyChart, percentageGauge } from './ui-visuals.js';
import { icon } from './icons.js';
import { marketScenarioEditor } from './market-scenario-editor.js';
import { energyHistoryPanel } from './energy-calendar.js';
import { energySummary, energyPeriodsWithWeek } from './energy-summary.js';
import { vendorPowerHistory } from './vendor-power-chart.js';
import { attachVendorRefresh } from './vendor-live-panel.js';

export async function renderReportWorkspace(ui) {
  const {state, div, e, p, btn, card, table, select, field, notice, api, download, operator} = ui;
  const root = div("stack gap-sm report-workspace-root");
  const siteId = state.site;
  const account = state.me?.user?.id;
  const picker = select([["day",l("Hôm nay","Today")],["week",l("7 ngày","7 days")],
    ["month",l("Tháng này","This month")],["year",l("Năm nay","This year")]],state.reportPeriod || "month");
  const period = picker.value;
  picker.onchange = () => {state.reportPeriod = picker.value; return ui.render();};
  const verifiedWorkspace = div('stack gap-sm report-verified-workspace',
    div('vendor-report-controls report-period-toolbar', field(l("Khoảng thời gian","Period"),picker)));
  root.append(verifiedWorkspace);
  const energyPrefs = state.reportEnergyPrefs ||= {};
  const scopedSites = (ui.sites?.() || []).filter(site => !siteId || site.id === siteId);
  const vendorSites = scopedSites.filter(site => site.vendor_report || site.source === 'VENDOR_CLOUD');
  const vendorReports = vendorSites.length > 1 ? div('stack') : root;
  for (const site of vendorSites) {
    const report = site.vendor_report;
    const body = div('stack gap-sm');
    const region = div('stack report-vendor-region', body);
    if (siteId && ui.go) region.append(div('row',
      btn(l('Mở báo cáo trạm', 'Open station report'), () => ui.go('reports', '', 'station-report'), 'secondary')));
    let summaryView = null, waitingView = null, activityChart = null;
    const drawVendor = next => {
      const restoreFocus = body.contains(document.activeElement);
      if (!next) {
        summaryView = null;
        activityChart = null;
        if (waitingView) return;
        const refreshDetails = e('details', '', 'report-source-details');
        refreshDetails.append(e('summary', l('Cách cập nhật', 'How updates work')),
          p(l('Đang chờ bản tổng hợp từ bộ thu thập. Màn hình tự kiểm tra bản nhận; không gửi thêm yêu cầu tới hãng.',
            'Waiting for the collector snapshot. This screen checks local receipts automatically, without additional vendor requests.')));
        const status = e('span', l('Đang chờ dữ liệu hãng.', 'Waiting for vendor data.'), 'small muted');
        status.setAttribute('role', 'status');
        waitingView = card(l('Báo cáo từ hãng · ', 'Vendor report · ') + (site.name || site.id),
          div('row between report-vendor-waiting', status, refreshDetails));
        waitingView.classList.add('stack', 'gap-xs', 'report-vendor-waiting-card');
        body.replaceChildren(waitingView);
        if (restoreFocus) refreshDetails.querySelector('summary').focus({preventScroll:true});
      } else if (summaryView) {
        summaryView.updatePeriods({}, energyPeriodsWithWeek(next));
        activityChart.updateLatest(next);
      }
      else {
        waitingView = null;
        summaryView = energySummary(ui, {}, energyPeriodsWithWeek(next), energyPrefs[site.id] ||= {period:'month'});
        const prefs = energyPrefs[site.id];
        activityChart = vendorPowerHistory(ui, next, site.id);
        const activity = card(l('Công suất & SOC', 'Power & SOC'), activityChart);
        const statistics = energyHistoryPanel(ui, next, 'report:' + site.id, site.id);
        const views = [
          ['statistics', l('Thống kê điện năng', 'Energy statistics'), statistics],
          ['activity', l('Công suất & SOC', 'Power & SOC'), activity],
        ];
        const chooser = div('report-view-switch segmented-controls');
        chooser.setAttribute('role', 'group');
        chooser.setAttribute('aria-label', l('Loại báo cáo nhà máy', 'Plant report view'));
        const actions = views.map(([key, label]) => btn(label, () => {
          show(key);
          document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail:{type:'reset',site_id:site.id}}));
        }, 'secondary'));
        function show(key) {
          prefs.view = key;
          views.forEach(([id,,panel], index) => {
            panel.hidden = key !== id;
            actions[index].setAttribute('aria-pressed', String(key === id));
          });
        }
        chooser.append(...actions);
        show(prefs.view === 'activity' ? 'activity' : 'statistics');
        const vendorCard = card(l('Báo cáo từ hãng · ', 'Vendor report · ') + (site.name || site.id),
          ui.badge(l('Hãng báo cáo', 'Vendor reported')), summaryView);
        vendorCard.classList.add('stack', 'gap-sm', 'vendor-report-summary');
        body.replaceChildren(vendorCard, div('stack gap-sm report-vendor-views', chooser, statistics, activity));
        if (restoreFocus) summaryView.querySelector('.energy-source-detail > summary').focus({preventScroll:true});
      }
    };
    drawVendor(report);
    // Keep an owner mounted even when RAM is empty immediately after restart.
    attachVendorRefresh(ui, region, site.id, drawVendor);
    vendorReports.append(region);
  }
  if (vendorReports !== root) {
    const previews = e('details', '', 'reading-details');
    previews.open = state.reportVendorPreviewsOpen ?? false;
    previews.ontoggle = () => { if (previews.isConnected) state.reportVendorPreviewsOpen = previews.open; };
    previews.append(e('summary', l('Báo cáo từ hãng theo nhà máy', 'Vendor reports by plant') +
      ' · ' + number(vendorSites.length, 0)), vendorReports);
    root.append(previews);
  }
  const analysis=e('details','','report-analysis');
  const analysisTitle=e('summary',l('Số đo đã xác minh','Verified measurements'));
  const analysisBody=div('stack report-analysis-body');
  analysis.append(analysisTitle,analysisBody);
  const params = new URLSearchParams({period});
  if (siteId) params.set("site_id",siteId);
  let summary, series, archive;
  try {
    [summary,series,archive] = await Promise.all([
      api("/reports/analytics/summary?"+params),api("/reports/analytics/timeseries?"+params),
      api("/reports/recent"+(siteId ? "?site_id="+encodeURIComponent(siteId) : ""))]);
  } catch(error) {
    verifiedWorkspace.append(notice("Không tải được báo cáo: "+error.message,"Report unavailable: "+error.message,true),
      div('row', btn(l('Thử lại','Retry'), () => ui.render(), 'secondary')));
    return root;
  }
  const hasNumber=value=>typeof value==='number' && Number.isFinite(value);
  const temporaryReports = summary.storage_mode === 'VENDOR_ON_DEMAND';
  const mini=series.mini_charts||series;
  const hasReadings=['pv_generation_kwh','load_consumption_kwh','grid_import_kwh','grid_export_kwh',
    'self_consumption_rate_pct','cost_savings_vnd','avoided_co2_kg','uptime_pct'].some(key=>hasNumber(summary[key])) ||
    (series.main_chart||[]).some(row=>['pv_kwh','load_kwh','self_consumption_kwh','grid_export_kwh'].some(key=>hasNumber(row[key]))) ||
    (mini.battery_bars||[]).some(row=>hasNumber(row.cycles)) ||
    (mini.grid_bars||[]).some(row=>hasNumber(row.import_kwh)||hasNumber(row.export_kwh)) ||
    (mini.incident_bars||[]).some(row=>hasNumber(row.count)&&row.count>0) ||
    hasNumber(mini.self_consumption_donut?.rate_pct);
  analysis.open=state.reportAnalysisOpen ?? hasReadings;
  analysis.ontoggle=()=>{state.reportAnalysisOpen=analysis.open;};
  analysisTitle.append(e('span',hasReadings ? l('Có số liệu đo đếm','Metered data available') :
    l('Chưa đủ số đo','Insufficient measurements'),'small muted'));
  analysisBody.append(metricTiles(ui,[
    ['sun',l('Sản lượng','Generation'),summary.pv_generation_kwh,'kWh','green'],
    ['home',l('Tiêu thụ','Consumption'),summary.load_consumption_kwh,'kWh','solar'],
    ['bolt',l('Nhập lưới','Grid import'),summary.grid_import_kwh,'kWh'],
    ['grid',l('Xuất lưới','Grid export'),summary.grid_export_kwh,'kWh','purple'],
    ['refresh',l('Tự dùng','Self consumption'),summary.self_consumption_rate_pct,'%','green'],
    ['chart',l('Tiết kiệm','Savings'),summary.cost_savings_vnd,'VND','solar'],
    ['leaf',l('Giảm phát thải','Avoided emissions'),summary.avoided_co2_kg,'kg','green'],
    ['shield',l('Thời gian hoạt động','Availability'),summary.uptime_pct,'%','green'],
  ],'report-metrics'));
  const provenance = e('details', '', 'report-source-details');
  provenance.append(e('summary', l('Điều kiện tính toán', 'Calculation requirements')), p(l(
    "Dấu — nghĩa là chưa đủ bằng chứng đo đếm. Chưa tính tiền tiết kiệm, phát thải hoặc tỷ lệ tự dùng khi thiếu cấu hình và nguồn năng lượng pin.",
    "A dash means insufficient measurement evidence. Savings, emissions, self-consumption and battery attribution require configuration and evidence of battery energy sources.")),
    p(l('Phân tích này chỉ dùng số đo SolarOne đã xác minh.',
      'This analysis uses verified SolarOne measurements only.')));
  const channels=[['pv_kwh',l('Sản lượng','Generation'),'generation'],['load_kwh',l('Tiêu thụ','Consumption'),'consumption'],
    ['self_consumption_kwh',l('Tự dùng','Self consumption'),'self-use'],['grid_export_kwh',l('Xuất lưới','Grid export'),'export']];
  const rows = series.main_chart || [];
  const available = channels.filter(([key]) => rows.some(row => hasNumber(row[key]) && row[key] >= 0));
  const visible=new Set(channels.map(([key])=>key)),plot=div('report-main-plot'),legend=div('chart-legend report-chart-toggles');
  const plotStatus=p('','chart-reading');plotStatus.setAttribute('role','status');
  const drawPlot=()=>{
    if (!available.some(([key]) => visible.has(key))) {
      plot.replaceChildren(p(visible.size ? l('Chưa có điện năng đo đếm phù hợp','No matching energy observations') :
        l('Chọn thông số phía trên để xem biểu đồ','Select a metric above to view the chart'), 'report-chart-empty small muted'));
      return;
    }
    plot.replaceChildren(dailyEnergyChart(rows, {keys:channels.filter(([key])=>visible.has(key)),lineKeys:['pv_kwh','load_kwh']}));
    plot.querySelectorAll('.energy-bar,.energy-point').forEach(bar=>{bar.onfocus=()=>plotStatus.textContent=bar.getAttribute('aria-label');bar.onmouseenter=bar.onfocus;});
  };
  legend.hidden = !available.length;
  channels.forEach(([key,label,tone])=>{const button=btn(label,()=>{
    if(visible.has(key))visible.delete(key);else visible.add(key);button.setAttribute('aria-pressed',String(visible.has(key)));plotStatus.textContent='';drawPlot();
  },tone);button.setAttribute('aria-pressed','true');legend.append(button);});drawPlot();
  const dataTable=e('details','','report-data-table');
  dataTable.hidden = !rows.length;
  dataTable.append(e('summary',l('Xem bảng số liệu theo ngày','View daily data table')),
    table([l('Ngày','Date'),...channels.map(([,label])=>label+' (kWh)')],rows.map(row=>[row.date,...channels.map(([key])=>row[key]==null?'—':number(row[key]))])));
  const daily = card(l("Sản lượng theo ngày","Daily energy"),legend,plot,plotStatus,dataTable);
  daily.classList.add('report-chart-panel');
  const reportAside=div('stack report-aside');
  const reportMain=div('stack report-main',daily);
  analysisBody.append(reportMain, provenance);
  verifiedWorkspace.append(div('report-layout',analysis,reportAside));
  const exportScope = JSON.stringify([account, siteId]);
  if (state.reportExportOptions?.scope !== exportScope) state.reportExportOptions = {scope:exportScope};
  const exportOptions = state.reportExportOptions;
  const format = select([["csv","CSV"],["excel","Excel (.xlsx)"],["html",l("HTML có thể in","Printable HTML")]],
    exportOptions.format || "csv");
  format.onchange = () => {exportOptions.format = format.value; outcome.replaceChildren();};
  const outcome = div("stack");
  outcome.setAttribute('role', 'status');
  const includeEstimate = select([["no",l("Không", "No")],["yes",l("Có", "Yes")]], exportOptions.estimate || "no");
  includeEstimate.onchange = () => {exportOptions.estimate = includeEstimate.value; outcome.replaceChildren();};
  const estimateField = field(l("Kèm chi phí mua điện ước tính", "Include estimated import cost"), includeEstimate);
  const estimateHelp = p(l('Chi phí ước tính, không phải hóa đơn.', 'Estimated costs, not a utility bill.'), 'field-help');
  const estimateControls = div('stack gap-xs report-estimate-controls', estimateField, estimateHelp);
  const estimateDetails = p(l('Cần chọn công tơ tính tiền và khai báo giá điện. Giới hạn: 30 ngày, 20 nhà máy, 10.000 mẫu đo mỗi nhà máy.',
    'Select a billing meter and declare electricity rates first. Limited to 30 days, 20 plants and 10,000 readings per plant.'));
  const dataBasis = select([
    ['VENDOR_REPORTED', l('Dữ liệu hãng', 'Vendor data')],
    ['VERIFIED_MEASUREMENTS', l('Số đo đã xác minh', 'Verified measurements')],
  ], state.reportDataBasis || 'VERIFIED_MEASUREMENTS');
  const basisHelp = p('', 'field-help');
  const basisDetails = p('');
  const exportDetails = e('details', '', 'report-source-details');
  exportDetails.append(e('summary', l('Nguồn dữ liệu & giới hạn', 'Data sources & limits')), basisDetails, estimateDetails);
  basisHelp.id = 'report-export-source-help';
  dataBasis.setAttribute('aria-describedby', basisHelp.id);
  estimateHelp.id = 'report-estimate-help';
  includeEstimate.setAttribute('aria-describedby', estimateHelp.id);
  let generating = false;
  const generate = e('button', '', 'primary'); generate.type = 'button';
  generate.append(icon('download'), e('span', l("Tạo báo cáo","Generate report")));
  generate.onclick = async () => {
    if (generate.disabled || !root.isConnected) return;
    const epoch = state.epoch;
    const inScope = () => root.isConnected && state.epoch === epoch && state.site === siteId &&
      state.me?.user?.id === account;
    generating = true;
    outcome.replaceChildren(p(l('Đang tạo tệp báo cáo…', 'Preparing report file…')));
    updateBasis();
    try {
      const record=await api("/reports/generate",{site_id:siteId||null,period,format:format.value,report_type:"energy",
        data_basis:dataBasis.value,include_import_estimate:dataBasis.value === 'VERIFIED_MEASUREMENTS' && includeEstimate.value === "yes"});
      if (!inScope()) return;
      await download(record.download_url.replace(/^\/api/,""),"solarone-report."+record.extension);
      if (!inScope()) return;
      archive = [record, ...archive.filter(row => row.id !== record.id)].slice(0, 10);
      renderArchive();
      outcome.replaceChildren(p(record.storage === 'TEMPORARY'
        ? l('Đã tải tệp. Bản trên SolarOne chỉ lưu tạm tối đa 10 phút, không lưu lịch sử trên máy.',
          'File downloaded. SolarOne keeps a temporary copy for up to 10 minutes, not a local history archive.')
        : l("Đã lưu báo cáo và tải tệp.","Report saved and downloaded.")));
    } catch(error) {if (inScope()) outcome.replaceChildren(p(error.message,"bad"));}
    finally {generating = false; updateBasis();}
  };
  function updateBasis() {
    const vendor = dataBasis.value === 'VENDOR_REPORTED';
    includeEstimate.disabled = generating || vendor;
    estimateControls.hidden = estimateDetails.hidden = vendor;
    dataBasis.disabled = format.disabled = picker.disabled = generating;
    generate.disabled = generating || vendor && !siteId;
    basisHelp.textContent = vendor ? (!siteId
      ? l('Chọn một nhà máy ở thanh đầu trang.', 'Choose one plant in the topbar.')
      : l('Tổng hợp hãng · chưa xác minh đo đếm.', 'Vendor totals · not verified metering.'))
      : l('Chỉ dùng số đo SolarOne đã xác minh.', 'Verified SolarOne measurements only.');
    basisDetails.textContent = vendor
      ? l('Xuất bản tổng hợp hãng đã nhận, không gọi hãng thêm hoặc lưu lịch sử nền. Kỳ ngày/tháng/năm theo lịch hãng; 7 ngày cộng các ngày đã nhận và ghi rõ số ngày thiếu cho từng chỉ số. Không phải báo cáo đo đếm/tính tiền.',
        'Exports the received vendor snapshot without additional vendor calls or background recording. Day/month/year use vendor calendar totals; 7 days sums received buckets with per-metric coverage and missing days. Not a metering or billing report.')
      : l('Chỉ dùng số đo SolarOne đã xác minh. Ô thiếu dữ liệu vẫn để trống, không thay bằng tổng hợp hãng.',
        'Uses only verified SolarOne measurements. Missing values remain blank, never substituted with vendor aggregates.');
  }
  dataBasis.onchange = () => {state.reportDataBasis = dataBasis.value; outcome.replaceChildren(); updateBasis();};
  updateBasis();
  if (operator()) {
    const controls = div('stack gap-sm report-export-fields',
      div('stack gap-xs', field(l('Nguồn tệp xuất', 'Export data source'), dataBasis), basisHelp),
      field(l("Định dạng","Format"),format), estimateControls);
    const exportCard = card(l("Xuất báo cáo","Export report"), controls, generate, outcome, exportDetails);
    exportCard.classList.add('stack', 'gap-sm', 'report-export-card');
    reportAside.append(exportCard);
  } else reportAside.append(p(l("Cần quyền vận hành để tạo báo cáo. Có thể tải báo cáo đã lưu trong phạm vi được phép.", "Operator access is required to generate reports. Authorized archived reports remain downloadable.")));
  const smallChart=(rows,keys,unit,label)=>dailyEnergyChart(rows||[],{keys,unit,label,compact:true,integer:keys[0][0]==='count',emptyLabel:l('Chưa đủ dữ liệu','Insufficient data')});
  const ratio=mini.self_consumption_donut||{};
  const breakdown = e('details', '', 'reading-details');
  breakdown.append(e('summary', l('Chi tiết các chỉ số', 'Metric breakdown')), div('report-mini-grid',
    card(l('Tỷ lệ tự dùng','Self consumption'),percentageGauge(ratio.rate_pct??summary.self_consumption_rate_pct,l('Tự dùng','Self use')),
      ui.fact(l('Điện tự dùng','Self-used energy'),ratio.self_consumption_kwh==null?'—':number(ratio.self_consumption_kwh)+' kWh')),
    card(l('Chu kỳ pin','Battery cycles'),smallChart(mini.battery_bars,[['cycles',l('Chu kỳ','Cycles'),'self-use']],l('chu kỳ','cycles'),l('Chu kỳ pin theo ngày','Daily battery cycles')),
      p(l('Chỉ hiển thị khi có số chu kỳ được xác minh.','Only shown when cycle counts are verified.'))),
    card(l('Nhập / xuất lưới','Grid import / export'),smallChart(mini.grid_bars,[['import_kwh',l('Nhập lưới','Import'),'grid-import'],['export_kwh',l('Xuất lưới','Export'),'export']],'kWh',l('Điện năng trao đổi với lưới','Grid energy exchange')),
      div('chart-legend',e('span',l('Nhập','Import'),'grid-import'),e('span',l('Xuất','Export'),'export'))),
    card(l('Cảnh báo theo ngày','Daily alerts'),smallChart(mini.incident_bars,[['count',l('Cảnh báo','Alerts'),'incident']],l('lần','events'),l('Số cảnh báo theo ngày','Daily alert count')),
      p(l('Từ sự cố đã được ghi nhận trong kỳ.','From incidents recorded in this period.')))));
  reportMain.append(breakdown);
  const archiveList=div('report-archive-list');
  const archiveDetails=e('details','','report-source-details');
  archiveDetails.append(e('summary',l('Thời hạn tệp','File availability')),
    p(l('SolarOne không lưu kho báo cáo ở chế độ đọc từ hãng. Bản tạm giữ tối đa 10 phút, có thể hết hạn sớm khi bộ nhớ đầy.',
      'SolarOne does not retain a report archive in vendor-on-demand mode. Temporary copies last up to 10 minutes and may be evicted earlier if the cache is full.')));
  function renderArchive() {
    archiveList.replaceChildren();
    archiveDetails.hidden = !temporaryReports && !archive.some(row => row.storage === 'TEMPORARY');
    archive.forEach(r => {
      const action = btn(icon('download'), () => download(r.download_url.replace(/^\/api/,""), "report."+r.extension), 'icon-button');
      action.setAttribute('aria-label', l('Tải xuống','Download')+' · '+r.title);
      archiveList.append(div('report-archive-item', icon('fileText'),
        div('stack gap-xs', e('b',r.title), p(r.format+' · '+number(r.size_bytes)+' B','muted'),
          ...(r.data_basis === 'VENDOR_REPORTED' ? [p(l('Dữ liệu hãng · chưa xác minh đo đếm', 'Vendor data · not verified metering'), 'field-help')] : []),
          ...(r.storage === 'TEMPORARY' ? [p(l('Bản tạm · tối đa 10 phút.',
            'Temporary copy · up to 10 minutes.'),'field-help')] : [])), action));
    });
    if (!archive.length) archiveList.append(e('span', temporaryReports
      ? l('Chưa có tệp báo cáo','No report files yet') : l('Chưa có báo cáo đã lưu','No saved reports yet'),
    'small muted report-archive-status'));
  }
  renderArchive();
  const archiveCard = card(temporaryReports ? l('Tệp tải gần đây', 'Recent downloads') : l("Báo cáo đã lưu","Report archive"),
    archiveList, ...(temporaryReports ? [p(l('Tải tệp về máy để giữ lại.', 'Download files to keep them.'),'field-help')] : []),
    archiveDetails);
  archiveCard.classList.add('stack', 'gap-sm', 'workspace-list', 'report-archive-card');
  reportAside.append(archiveCard);

  const marketTools=e('details','','engineering-tools');
  marketTools.append(e('summary',l('Công cụ kỹ sư · kịch bản thị trường','Engineering tools · market scenarios')),card(
    l("Ước tính kịch bản thị trường", "Advisory market scenario"),
    marketScenarioEditor(ui)
  ));
  root.append(marketTools);

  return root;
}
