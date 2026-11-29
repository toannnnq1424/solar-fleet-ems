import { l, t, date } from './i18n.js';

// One read-only inspector for every adapter. No mapping, interpolation or writes.
export function nativeReadingsPanel(ui, latest = {}) {
  const {e, div, p, card, field, input, select, table} = ui;
  let points = (Array.isArray(latest?.native?.dataList) ? latest.native.dataList : [])
    .filter(point => point && typeof point === 'object' && !Array.isArray(point));
  const text = value => typeof value === 'string' ? value
    : typeof value === 'number' && Number.isFinite(value) ? String(value) : '';
  // Zero is a valid native group ID. Never derive groups from metric names/codes.
  const groupKey = point => text(point.group_id ?? point.group);
  const groups = new Map();
  for (const point of points) {
    const key = groupKey(point);
    if (!groups.has(key)) groups.set(key, t(text(point.group) || key) || l('Chưa có nhóm', 'Ungrouped'));
  }
  // Keep option values equal to native IDs, including an explicitly empty ID.
  let allGroups = '__all_native_groups__';
  while (groups.has(allGroups)) allGroups = '_' + allGroups;
  const search = input('search');
  const group = select([[allGroups, l('Tất cả nhóm', 'All groups')], ...groups], allGroups);
  const technical = input('checkbox');
  const count = p('', 'field-help');
  count.setAttribute('role', 'status');
  const content = div('native-readings-content');
  search.placeholder = l('Tìm tên hoặc mã thông số…', 'Find a name or parameter code…');

  const valueText = value => {
    const raw = text(value), trimmed = raw.trim();
    // Retain vendor strings/precision and status text, but never show NaN,
    // infinity or numeric overflow as a reading (nor coerce missing data to 0).
    if (!trimmed || /^[+-]?(?:nan|infinity|∞)$/i.test(trimmed)) return '—';
    const numeric = Number(trimmed);
    return !Number.isNaN(numeric) && !Number.isFinite(numeric) ? '—' : raw;
  };
  const readingName = point => {
    const name = text(point.title) || text(point.name);
    const key = text(point.key);
    return name ? t(name) : t(key) !== key ? t(key) : '';
  };
  const parameterName = point => {
    let label = readingName(point) || l('Thông số chưa có tên', 'Unnamed parameter');
    const channel = /^(?:PHASE-[ABC]|MPPT-\d{1,2}|PV-\d{1,2}|BATTERY-[12])$/.test(text(point.channel))
      ? text(point.channel) : text(point.key).match(/(?:^|:)(PHASE-[ABC]|MPPT-\d+|PV-\d+)(?=:|$)/)?.[1];
    if (channel && (point.title || point.name)) label += ' · ' + channel.replace('PHASE-', l('Pha ', 'Phase '))
      .replace('BATTERY-', l('Pin ', 'Battery '));
    const name = div('native-reading-name', e('b', label));
    if (technical.checked && text(point.key) && label !== text(point.key)) {
      name.append(e('small', text(point.key), 'field-help'));
    }
    return name;
  };
  const nativeValue = point => e('span', valueText(point.value), 'native-reading-value');
  const unit = point => text(point.unit) || '—';
  let view = 'cards';
  const cardsButton = e('button', l('Thẻ theo nhóm', 'Grouped cards'));
  const tableButton = e('button', l('Bảng dữ liệu', 'Data table'));
  const views = div('segmented-controls native-readings-views', cardsButton, tableButton);
  views.setAttribute('role', 'group');
  views.setAttribute('aria-label', l('Cách xem thông số', 'Reading view'));
  for (const [button, mode] of [[cardsButton, 'cards'], [tableButton, 'table']]) {
    button.type = 'button';
    button.dataset.monitorChoice = 'native-readings-' + mode;
    button.onclick = () => { view = mode; render(); };
  }
  const render = () => {
    const query = search.value.trim().toLocaleLowerCase();
    const selected = points.filter(point => (group.value === allGroups || groupKey(point) === group.value)
      && [point.title, point.name, point.key, point.group, groupKey(point), readingName(point), groups.get(groupKey(point))]
        .some(value => text(value).toLocaleLowerCase().includes(query)));
    count.textContent = `${selected.length} / ${points.length} ` + l('thông số', 'parameters');
    cardsButton.setAttribute('aria-pressed', String(view === 'cards'));
    tableButton.setAttribute('aria-pressed', String(view === 'table'));
    content.classList.toggle('native-readings-table', view === 'table');
    if (!selected.length) {
      content.replaceChildren(p(points.length ? l('Không có thông số khớp bộ lọc.', 'No parameters match these filters.')
        : l('Chưa có số đo cho thiết bị này.', 'No readings for this device yet.'), 'empty'));
    } else if (view === 'table') {
      content.replaceChildren(table(
        [l('Thông số', 'Parameter'), l('Giá trị gốc', 'Native value'), l('Đơn vị', 'Unit'), l('Nhóm', 'Group')],
        selected.map(point => [parameterName(point), nativeValue(point), unit(point), groups.get(groupKey(point))]),
      ));
    } else {
      const sections = new Map();
      for (const point of selected) {
        const key = groupKey(point);
        if (!sections.has(key)) sections.set(key, []);
        sections.get(key).push(point);
      }
      content.replaceChildren(...[...sections].map(([key, readings]) => {
        const section = e('section', '', 'native-reading-group');
        section.dataset.groupId = key;
        section.append(e('h3', groups.get(key)), div('native-metric-grid', ...readings.map(point =>
          div('card native-metric-card', parameterName(point),
            div('native-metric-measurement', nativeValue(point), e('span', unit(point), 'muted native-reading-unit'))))));
        return section;
      }));
    }
  };
  const provenance = e('details', '', 'native-readings-details');
  const sourceDetails = div('native-readings-provenance');
  function renderProvenance() {
    const clock = value => date(Number.isFinite(value) && value > 0 && value < 10_000_000_000 ? value * 1000 :
      typeof value === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? value : null);
    const sources = latest?.native?.nativeMetadata?.sources;
    const endpointClocks = [
      ['InverterDetail', l('Tổng quan biến tần', 'Inverter overview')],
      ['InverterDetailInfoNewone', l('Thông số điện và pin', 'Electrical and battery readings')],
      ['getHybridFlowgraph', l('Luồng điện', 'Power flow')],
    ].filter(([key]) => sources?.[key]);
    const measured = endpointClocks.length
      ? endpointClocks.map(([key, label]) => {
        const measuredAt = clock(sources[key].collectionTime);
        return p(label + ' · ' + (measuredAt === '—'
          ? l('Hãng chưa báo giờ đo', 'Measurement time not reported') : measuredAt));
      })
      : [p(l('Thời điểm đo: ', 'Measurement time: ') + clock(latest?.native?.collectionTime))];
    sourceDetails.replaceChildren(p(l('Nguồn: ', 'Source: ') + (text(latest?.source) || '—')),
      p(l('SolarOne nhận lúc: ', 'Received by SolarOne: ') + date(latest?.received_at)), ...measured);
  }
  renderProvenance();
  provenance.append(e('summary', l('Nguồn & thời điểm đo', 'Source & measurement details')),
    sourceDetails,
    p(l('Giữ nguyên nhóm, nhãn, giá trị và đơn vị do hãng cung cấp. —: thiếu hoặc giá trị không hữu hạn. Thời điểm nhận không phải thời điểm đo; dữ liệu chưa quy đổi, không suy ra lịch sử hay trạng thái kết nối.',
      'Groups, labels, values and units are supplied by the vendor. —: missing or nonfinite value. Receipt time is not measurement time; no metric mapping, history or connectivity state is inferred.'), 'field-help'));
  search.oninput = render; group.onchange = render; technical.onchange = render;
  search.disabled = group.disabled = technical.disabled = !points.length;
  const root = card(l('Thông số gốc từ hãng', 'Vendor native readings'),
    div('native-readings-toolbar', field(l('Tìm thông số', 'Find parameters'), search),
      field(l('Nhóm thông số', 'Parameter group'), group), count),
    div('native-readings-options', views, field(l('Hiện mã kỹ thuật', 'Show technical codes'), technical)),
    content, provenance);
  root.classList.add('native-readings'); render();
  root.updateData = next => {
    latest = next || {};
    points = (Array.isArray(latest.native?.dataList) ? latest.native.dataList : [])
      .filter(point => point && typeof point === 'object' && !Array.isArray(point));
    groups.clear();
    for (const point of points) {
      const key = groupKey(point);
      if (!groups.has(key)) groups.set(key, t(text(point.group) || key) || l('Chưa có nhóm', 'Ungrouped'));
    }
    if (document.activeElement !== group) {
      const selected = group.value, wasAll = selected === allGroups;
      while (groups.has(allGroups)) allGroups = '_' + allGroups;
      const choices = select([[allGroups,l('Tất cả nhóm','All groups')],...groups], wasAll ? allGroups : selected);
      group.replaceChildren(...choices.children);
      group.value = wasAll || !groups.has(selected) ? allGroups : selected;
    }
    search.disabled = group.disabled = technical.disabled = !points.length;
    renderProvenance();
    render();
  };
  return root;
}
