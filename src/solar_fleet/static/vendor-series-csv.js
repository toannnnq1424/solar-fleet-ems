// Download only the bounded, normalized report already visible to this session.
// Headers may include vendor captions. Escape spreadsheet formula prefixes;
// finite numeric cells retain their original sign and precision.
export function vendorSeriesCsv(headers, rows) {
  const cell = value => {
    if (typeof value === 'number') return Number.isFinite(value) ? String(value) : '';
    if (value == null) return '';
    let safe = String(value);
    if (/^[\s\uFEFF]*[=+\-@]|^[\t\r\n]/u.test(safe)) safe = "'" + safe;
    return '"' + safe.replaceAll('"', '""') + '"';
  };
  const csv = [headers, ...rows].map(row => row.map(cell).join(',')).join('\r\n');
  return '\uFEFF' + csv + '\r\n';
}

export function downloadBlob(filename, blob) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  try {
    document.body.append(anchor);
    anchor.click();
  } finally {
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  }
}

export function downloadVendorSeries(filename, headers, rows) {
  downloadBlob(filename, new Blob([vendorSeriesCsv(headers, rows)], {type:'text/csv;charset=utf-8'}));
}
