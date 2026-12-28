const test = require('node:test');
const assert = require('node:assert/strict');
require('./vpk.js');
const {pack,open,crc32} = globalThis.Vpk;
const b = text => new TextEncoder().encode(text);

test('standard CRC-32 check vector', () => {
  assert.equal(crc32(b('123456789')), 0xcbf43926);
  assert.equal(crc32(new Uint8Array(0)), 0);
});

test('single file V1: deterministic tree and identical bytes after reading', async () => {
  const entries = new Map([
    ['scripts/heroes.vdata_c', b('roster')],
    ['readme', b('plain')],
    ['root.md', b('')],
    ['models/hero/hero.mdl.vmdl_c', b('model')],
    ['models/hero/hat.vmdl_c', Uint8Array.of(2, 255, 16, 0, 228)],
    ['models/hero/étoile.vmdl_c', b('non-ASCII stem')],
    ['effects/a.vpcf_c', b('effect')]
  ]);
  const vpk = pack(entries);
  assert.deepEqual(vpk, pack(new Map([...entries].reverse())));
  const local = await open(async name => {
    assert.equal(name, 'addon.vpk');
    return new Blob([vpk]);
  }, 'addon.vpk');
  assert.deepEqual(local.paths.slice().sort(), [...entries.keys()].sort());
  for (const [path, expected] of entries) assert.deepEqual(await local.read(path), expected);
  await assert.rejects(local.read('missing'), /Missing/);
  const filtered = await open(async () => new Blob([vpk]), 'addon.vpk', new Set(['vpcf_c', 'vdata_c']));
  assert.deepEqual(filtered.paths, ['scripts/heroes.vdata_c', 'effects/a.vpcf_c']);
});

function syntheticV2() {
  // Construct directly rather than using the writer. Verify separate chunks
  // and preloads, plus embedded data offsets relative to the end of the tree.
  const records = [];
  function entry(name, preload, index, offset, data) {
    const fields = Buffer.alloc(18);
    fields.writeUInt32LE(crc32(b(preload + data)), 0);
    fields.writeUInt16LE(preload.length, 4);
    fields.writeUInt16LE(index, 6);
    fields.writeUInt32LE(offset, 8);
    fields.writeUInt32LE(data.length, 12);
    fields.writeUInt16LE(65535, 16);
    records.push(b(name + '\0'), fields, b(preload));
  }
  records.push(b('vmdl_c\0models/heroes\0'));
  entry('split', 'head', 7, 2, 'body');
  entry('inline', 'first', 0x7fff, 3, 'second');
  entry('preload', 'whole', 1024, 100, '');
  records.push(b('\0\0\0'));
  const tree = Buffer.concat(records);
  const header = Buffer.alloc(28);
  [0x55aa1234, 2, tree.length, 9, 0, 0, 0].forEach((v,i) => header.writeUInt32LE(v, i * 4));
  return {file: Buffer.concat([header,tree,b('abcsecond')]), archive: b('xxbodyy')};
}

test('split V2, preload only and inline reads, lazy chunk selection', async () => {
  const {file, archive} = syntheticV2(), requested = [];
  const reader = await open(async name => {
    requested.push(name);
    if (name === 'pak01_dir.vpk') return new Blob([file]);
    if (name === 'pak01_007.vpk') return new Blob([archive]);
    throw Error('unexpected access ' + name);
  });
  assert.deepEqual(await reader.read('models/heroes/preload.vmdl_c'), b('whole'));
  assert.deepEqual(await reader.read('models/heroes/inline.vmdl_c'), b('firstsecond'));
  assert.deepEqual(requested, ['pak01_dir.vpk']);
  assert.deepEqual(await reader.read('models/heroes/split.vmdl_c'), b('headbody'));
  assert.deepEqual(requested, ['pak01_dir.vpk','pak01_007.vpk']);
});

test('reject corrupted entries, truncated chunks, malformed indices and unsafe output paths', async () => {
  const {file, archive} = syntheticV2();
  for (const [chunk,reason] of [[b('xxboDy'), /CRC mismatch/], [archive.slice(0,5), /Truncated/]]) {
    const reader = await open(async name => new Blob([name === 'pak01_dir.vpk' ? file : chunk]));
    await assert.rejects(reader.read('models/heroes/split.vmdl_c'), reason);
  }
  const one = pack(new Map([['a/b.c', b('x')]]));
  one[one.length - 1] = 0;
  await assert.rejects((await open(async () => new Blob([one]))).read('a/b.c'), /CRC/);
  one[18 + 16] = 0;
  await assert.rejects(open(async () => new Blob([one])), /directory entry/);
  await assert.rejects(open(async () => new Blob([file.slice(0,-1)])), /Truncated/);
  await assert.rejects(open(async () => new Blob([Buffer.alloc(28)])), /signature/);
  for (const path of ['../escape.vmdl_c', 'a//x', '/root.txt', 'C:\\abc', 'n\0m']) {
    assert.throws(() => pack(new Map([[path, b('x')]])), /Invalid/);
  }
});
