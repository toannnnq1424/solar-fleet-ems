import { l } from './i18n.js';
import { icon } from './icons.js';

export function reportCenter(ui) {
  const {div,e,btn,go} = ui;
  const groups = [
    [l('Mở báo cáo','Open a report'), [
      ['station-report','plant',l('Báo cáo trạm','Station report'),
        l('Chọn kỳ, xem điện năng và tải CSV.', 'Choose a period, view energy readings and download CSV.')],
      ['inverter-report','device',l('Báo cáo biến tần','Inverter report'),
        l('Xem vận hành theo ngày hoặc điện năng theo kỳ.', 'View daily operation or energy by period.')],
    ]],
    [l('Công cụ báo cáo','Reporting tools'), [
      ['analytics','report',l('Phân tích & xuất','Analysis & export'),
        l('Tạo và tải tệp từ số đo hoặc bản tổng hợp của hãng.', 'Generate and download a file from verified readings or a vendor snapshot.')],
      ['comparison','chart',l('So sánh dữ liệu','Data comparison'),
        l('Đối chiếu chỉ số của nhiều nhà máy hoặc thiết bị.', 'Compare metrics across plants or equipment.')],
      ['report-schedules','calendar',l('Lịch báo cáo','Report schedules'),
        l('Chuẩn bị và theo dõi các kỳ tuần, tháng đã khép.', 'Prepare and track closed weekly and monthly periods.')],
    ]],
  ];
  const sections = groups.map(([title, entries], index) => {
    const section = e('section', '', 'stack-tight report-launch-section');
    const heading = e('h2', title);
    heading.id = 'report-launch-group-' + index;
    section.setAttribute('aria-labelledby', heading.id);
    const choices = entries.map(([route,glyph,label,description]) => {
      const button = btn('', () => go('reports','',route), 'review-equipment-row report-launch-row');
      const symbol = e('span', icon(glyph), 'review-list-icon');
      const copy = e('span', '', 'stack gap-xs report-launch-copy');
      copy.append(e('strong',label),e('small',description,'muted'));
      button.append(symbol,copy,icon('chevronRight'));
      return button;
    });
    section.append(heading, div('stack gap-xs',...choices));
    return section;
  });
  return div('report-center', div('report-launch-grid', ...sections));
}
