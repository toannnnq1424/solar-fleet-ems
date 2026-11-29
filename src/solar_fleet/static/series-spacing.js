import { l, number } from './i18n.js';

// Describe received timestamps. A chart with gaps cannot establish the
// upstream reporting interval, even if a subset of samples is evenly spaced.
export function seriesSpacing(timestamps) {
  const times = [...new Set(timestamps.map(stamp => Date.parse(stamp)).filter(Number.isFinite))].sort((a,b) => a-b);
  if (times.length < 2) return '';
  const spacing = times[1] - times[0];
  if (times.some((time,index) => index > 0 && time - times[index - 1] !== spacing)) {
    return l('Khoảng cách giữa các mốc thay đổi', 'Timestamp spacing varies');
  }
  const period = spacing % 60000 === 0 ? number(spacing / 60000, 0) + l(' phút', ' min') :
    number(spacing / 1000, 3) + l(' giây', ' s');
  return l('Cách nhau ', 'Spaced ') + period;
}
