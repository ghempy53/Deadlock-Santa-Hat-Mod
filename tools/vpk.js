// Browser and Node VPK reader for local Blob/File slices, plus a single-file V1 writer.
(() => {
  'use strict';
  const MAGIC = 0x55aa1234, INLINE = 0x7fff, HEADER = 12, ENTRY = 18;
  const utf8 = new TextEncoder();
  const table = Uint32Array.from({length: 256}, (_, i) => {
    for (let n = 0; n < 8; n++) i = (i >>> 1) ^ (i & 1 ? 0xedb88320 : 0);
    return i >>> 0;
  });

  function crc32(bytes) {
    let crc = -1;
    for (let i = 0; i < bytes.length; i++) crc = (crc >>> 8) ^ table[(crc ^ bytes[i]) & 255];
    return (~crc) >>> 0;
  }

  async function slice(file, at, size, name) {
    if (at + size > file.size) throw new Error('Truncated VPK data in ' + name);
    const data = await file.slice(at, at + size).arrayBuffer();
    if (data.byteLength !== size) throw new Error('Short read from ' + name);
    return new Uint8Array(data);
  }

  // Only the directory tree stays in memory. Store one integer per entry for
  // metadata and fetch external chunks lazily. Pass a Set of extensions to
  // avoid decoding unrelated file names in a large game index.
  async function open(getFile, basename = 'pak01_dir.vpk', extensions = null) {
    if (!/^[^/\\:]+\.vpk$/i.test(basename)) throw new Error('Invalid VPK basename');
    const file = await getFile(basename);
    const head = new DataView((await slice(file, 0, HEADER, basename)).buffer);
    if (head.getUint32(0, true) !== MAGIC) throw new Error('Invalid VPK signature in ' + basename);
    const version = head.getUint32(4, true), size = head.getUint32(8, true);
    if (version !== 1 && version !== 2) throw new Error('Unsupported VPK version ' + version);
    const start = version === 2 ? 28 : HEADER;
    const dataStart = start + size;
    if (!size || size > 512 * 1024 * 1024 || dataStart > file.size) {
      throw new Error('Invalid VPK directory size in ' + basename);
    }
    let dataLength = file.size - dataStart;
    if (version === 2) {
      const sections = new DataView((await slice(file, HEADER, 16, basename)).buffer);
      dataLength = sections.getUint32(0, true);
      if (dataStart + dataLength > file.size) throw new Error('Truncated VPK file data in ' + basename);
    }
    const tree = await slice(file, start, size, basename), d = new DataView(tree.buffer);
    const decode = new TextDecoder('utf-8');
    const offsets = new Map();
    let pos = 0;
    function token(keep = true) {
      const p = pos, end = tree.indexOf(0, p);
      if (end < 0) throw new Error('Incomplete VPK directory in ' + basename);
      pos = end + 1;
      if (end === p) return '';
      return keep ? decode.decode(tree.subarray(p, end)) : true;
    }
    for (let ext; (ext = token()); ) {
      const keep = !extensions || extensions.has(ext);
      const suffix = ext === ' ' ? '' : '.' + ext;
      for (let dir; (dir = token(keep)); ) {
        const prefix = !keep || dir === ' ' ? '' : dir + '/';
        for (let stem; (stem = token(keep)); ) {
          if (pos + ENTRY > size || d.getUint16(pos + 16, true) !== 0xffff) {
            throw new Error('Invalid VPK directory entry at byte ' + pos);
          }
          if (keep) {
            const path = prefix + stem + suffix;
            if (offsets.has(path)) throw new Error('Duplicate VPK entry ' + path);
            offsets.set(path, pos);
          }
          pos += ENTRY + d.getUint16(pos + 4, true);
          if (pos > size) throw new Error('Truncated VPK preload data');
        }
      }
    }
    if (tree.subarray(pos).some(b => b !== 0)) throw new Error('Unexpected bytes after VPK directory');
    const base = basename.replace(/(?:_dir)?\.vpk$/i, '');
    async function read(path) {
      const p = offsets.get(path);
      if (p === undefined) throw new Error('Missing VPK entry ' + path);
      const expected = d.getUint32(p, true), preload = d.getUint16(p + 4, true);
      const index = d.getUint16(p + 6, true), offset = d.getUint32(p + 8, true);
      const length = d.getUint32(p + 12, true);
      let bytes = new Uint8Array(0);
      if (length) {
        if (index === INLINE) {
          if (offset + length > dataLength) throw new Error('VPK entry outside data section: ' + path);
          bytes = await slice(file, dataStart + offset, length, basename);
        } else {
          const chunk = base + '_' + String(index).padStart(3, '0') + '.vpk';
          bytes = await slice(await getFile(chunk), offset, length, chunk);
        }
      }
      if (preload) {
        const full = new Uint8Array(preload + length);
        full.set(tree.subarray(p + ENTRY, p + ENTRY + preload));
        full.set(bytes, preload);
        bytes = full;
      }
      if (crc32(bytes) !== expected) throw new Error('VPK CRC mismatch for ' + path);
      return bytes;
    }
    return {paths: Array.from(offsets.keys()), read};
  }

  function pack(entries) {
    const groups = new Map();
    let treeSize = 1, dataSize = 0;
    for (const [path, bytes] of entries) {
      if (!(bytes instanceof Uint8Array)) throw new Error('Expected Uint8Array for ' + path);
      if (typeof path !== 'string' || /[\\\0:]/.test(path) ||
          path.split('/').some(s => !s || s === '.' || s === '..' || s === ' ')) {
        throw new Error('Invalid VPK path ' + path);
      }
      const slash = path.lastIndexOf('/'), dot = path.lastIndexOf('.');
      const dir = slash < 0 ? ' ' : path.slice(0, slash);
      const hasExt = dot > slash + 1 && dot < path.length - 1;
      const ext = hasExt ? path.slice(dot + 1) : ' ';
      if (hasExt && ext === ' ') throw new Error('Invalid VPK extension ' + path);
      const stem = utf8.encode(path.slice(slash + 1, hasExt ? dot : path.length));
      if (!groups.has(ext)) {
        groups.set(ext, new Map());
        treeSize += utf8.encode(ext).length + 2;
      }
      const dirs = groups.get(ext);
      if (!dirs.has(dir)) {
        dirs.set(dir, new Map());
        treeSize += utf8.encode(dir).length + 2;
      }
      if (dirs.get(dir).has(path)) throw new Error('Duplicate VPK entry ' + path);
      dirs.get(dir).set(path, {stem, bytes});
      treeSize += stem.length + 1 + ENTRY;
      dataSize += bytes.length;
    }
    if (dataSize > 0xffffffff || treeSize > 0xffffffff) throw new Error('VPK exceeds 32-bit size limit');
    const output = new Uint8Array(HEADER + treeSize + dataSize);
    const d = new DataView(output.buffer);
    d.setUint32(0, MAGIC, true);
    d.setUint32(4, 1, true);
    d.setUint32(8, treeSize, true);
    let pos = HEADER, data = 0;
    function string(encoded) {
      output.set(encoded, pos);
      pos += encoded.length + 1;
    }
    for (const ext of [...groups.keys()].sort()) {
      string(utf8.encode(ext));
      const dirs = groups.get(ext);
      for (const dir of [...dirs.keys()].sort()) {
        string(utf8.encode(dir));
        const files = dirs.get(dir);
        for (const path of [...files.keys()].sort()) {
          const {stem, bytes} = files.get(path);
          string(stem);
          d.setUint32(pos, crc32(bytes), true);
          d.setUint16(pos + 6, INLINE, true);
          d.setUint32(pos + 8, data, true);
          d.setUint32(pos + 12, bytes.length, true);
          d.setUint16(pos + 16, 0xffff, true);
          pos += ENTRY;
          output.set(bytes, HEADER + treeSize + data);
          data += bytes.length;
        }
        pos++;
      }
      pos++;
    }
    if (pos + 1 !== HEADER + treeSize) throw new Error('VPK tree length mismatch');
    return output;
  }

  globalThis.Vpk = {open, pack, crc32};
})();
