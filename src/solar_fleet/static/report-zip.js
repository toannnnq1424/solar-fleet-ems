// Stored UTF-8 entries for the bounded report export. ZIP APPNOTE §§4.3, 4.4.
function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) {
      crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
    }
  }
  return (crc ^ 0xffffffff) >>> 0;
}

export function reportZip(files, type = 'application/zip') {
  const encoder = new TextEncoder();
  const entries = [], directory = [];
  let entryOffset = 0, directorySize = 0;
  const now = new Date();
  const time = (now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1);
  const year = Math.min(2107, Math.max(1980, now.getFullYear()));
  const date = ((year - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate();
  for (const file of files) {
    const name = encoder.encode(file.name);
    const data = encoder.encode(file.text);
    const local = new DataView(new ArrayBuffer(30));
    const listing = new DataView(new ArrayBuffer(46));

    // Both records carry the same version, flags, time, CRC, sizes and name length.
    local.setUint32(0, 0x04034b50, true);
    local.setUint16(4, 20, true);
    local.setUint16(6, 0x0800, true);
    local.setUint16(10, time, true);
    local.setUint16(12, date, true);
    local.setUint32(14, crc32(data), true);
    local.setUint32(18, data.length, true);
    local.setUint32(22, data.length, true);
    local.setUint16(26, name.length, true);

    listing.setUint32(0, 0x02014b50, true);
    listing.setUint16(4, 20, true);
    new Uint8Array(listing.buffer).set(new Uint8Array(local.buffer, 4, 26), 6);
    listing.setUint32(42, entryOffset, true);

    entries.push(local.buffer, name, data);
    directory.push(listing.buffer, name);
    entryOffset += local.byteLength + name.byteLength + data.byteLength;
    directorySize += listing.byteLength + name.byteLength;
  }

  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true);
  end.setUint16(8, files.length, true);
  end.setUint16(10, files.length, true);
  end.setUint32(12, directorySize, true);
  end.setUint32(16, entryOffset, true);
  return new Blob([...entries, ...directory, end.buffer], {type});
}
