import { reportZip } from './report-zip.js';
import { l, number } from './i18n.js';

const mime = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
const spreadsheet = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main';
const office = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships';
const packageBase = 'http://schemas.openxmlformats.org/package/2006';
const prolog = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';

function xml(value) {
  return String(value).slice(0, 32767)
    .replace(/[^\u0009\u000A\u000D\u0020-\uD7FF\uE000-\uFFFD\u{10000}-\u{10FFFF}]/gu, '')
    .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}

function columnName(index) {
  let name = '';
  for (let number = index + 1; number > 0; number = Math.floor((number - 1) / 26)) {
    name = String.fromCharCode(65 + (number - 1) % 26) + name;
  }
  return name;
}

function worksheet(columns, rows) {
  const names = columns.map((_, index) => columnName(index));
  const content = [columns, ...rows].map((row, index) => {
    const rowNumber = index + 1;
    const cells = row.map((value, column) => {
      if (value == null) return '';
      const address = names[column] + rowNumber;
      if (typeof value === 'number' && Number.isFinite(value)) return '<c r="' + address + '"><v>' + value + '</v></c>';
      return '<c r="' + address + '" t="inlineStr"><is><t xml:space="preserve">' + xml(value) + '</t></is></c>';
    }).join('');
    return '<row r="' + rowNumber + '">' + cells + '</row>';
  }).join('');
  return '<worksheet xmlns="' + spreadsheet + '"><sheetViews><sheetView workbookViewId="0">' +
    '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>' +
    '<sheetData>' + content + '</sheetData><autoFilter ref="A1:' + names.at(-1) + (rows.length + 1) + '"/></worksheet>';
}

export function reportWorkbook(sheets) {
  const entries = sheets.map((sheet, index) => ({
    id: index + 1, sheet, path: 'worksheets/sheet' + (index + 1) + '.xml',
  }));
  const override = (part, kind) =>
    '<Override PartName="/xl/' + part + '" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.' + kind + '+xml"/>';
  const relationships = items => '<Relationships xmlns="' + packageBase + '/relationships">' +
    items.map(({id, path, type}) => '<Relationship Id="rId' + id + '" Type="' + office + '/' + type +
      '" Target="' + path + '"/>').join('') + '</Relationships>';
  const files = [
    {name:'[Content_Types].xml', text:'<Types xmlns="' + packageBase + '/content-types">' +
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
      '<Default Extension="xml" ContentType="application/xml"/>' + override('workbook.xml', 'sheet.main') +
      entries.map(({path}) => override(path, 'worksheet')).join('') + '</Types>'},
    {name:'_rels/.rels', text:relationships([{id:1, path:'xl/workbook.xml', type:'officeDocument'}])},
    {name:'xl/workbook.xml', text:'<workbook xmlns="' + spreadsheet + '" xmlns:r="' + office + '">' +
      '<bookViews><workbookView/></bookViews><sheets>' +
      entries.map(({id, sheet}) => '<sheet name="' + xml(sheet.name) + '" sheetId="' + id + '" r:id="rId' + id + '"/>').join('') +
      '</sheets></workbook>'},
    {name:'xl/_rels/workbook.xml.rels', text:relationships(entries.map(entry => ({...entry, type:'worksheet'})))},
    ...entries.map(({path, sheet}) => ({name:'xl/' + path, text:worksheet(sheet.columns, sheet.rows)})),
  ];
  return reportZip(files.map(file => ({...file, text:prolog + file.text})), mime);
}

export function inverterSheet(entry, index, columns, rows) {
  return {
    name:l('Biến tần', 'Inverter') + ' ' + number(index + 1, 0),
    columns:[l('Nhà máy','Plant'), l('Hãng','Vendor'), l('Biến tần','Inverter'), l('Số sê-ri','Serial number'), ...columns],
    rows:rows.map(row => [entry.site, entry.vendor, entry.title, entry.serial, ...row]),
  };
}
