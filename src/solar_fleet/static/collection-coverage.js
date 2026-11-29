import { l, number } from './i18n.js';

const count = value => number(value, 0);

export function collectionCoverage(coverage) {
  if (!coverage?.eligible) return null;
  return {
    responses: l('Thiết bị có phản hồi từ hãng', 'Equipment with vendor responses'),
    readings: l('Thiết bị có giá trị đo', 'Equipment with readings'),
    received: count(coverage.received) + '/' + count(coverage.eligible),
    withValues: count(coverage.with_values) + '/' + count(coverage.eligible),
    withoutValues: coverage.received - coverage.with_values,
    pending: coverage.eligible - coverage.received,
  };
}

export function lastCollectionBatch(state) {
  const facts = [];
  if (Number.isInteger(state?.requested) && state.requested > 0 && Number.isInteger(state.received)) {
    facts.push(count(state.received) + '/' + count(state.requested) + l(' phản hồi', ' responses'));
  }
  if (Number.isInteger(state?.station_power_received) && state.station_power_received >= 0) {
    facts.push(count(state.station_power_received) + l(' nhà máy nhận số công suất', ' plants with a power reading'));
  }
  return facts.length ? [l('Lượt gần nhất', 'Latest batch'), ...facts].join(' · ') : '';
}
