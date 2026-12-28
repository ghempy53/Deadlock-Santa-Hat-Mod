const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const sandbox = {TextDecoder, Uint8Array, DataView};
vm.runInNewContext(fs.readFileSync(__dirname+'/roster.js','utf8'), sandbox);
const paths = bytes => [...sandbox.heroPaths(bytes)];

// Model-like text occurs in another block and in auxiliary data following the
// string pool. The parser must ignore both, and account for the halfword lane.
function fixture(codec) {
  const strings = [
    'models/new/one.vmdl', 'models/new/one.vmdl', 'models/new/one.vmdl_c',
    'MODELS/NEW/two.VMDL', 'models/../outside.vmdl', 'materials/new/three.vmat',
    'path=models/new/generic.vmdl', 'models/new/one.vmdl.bak'
  ];
  const first = Buffer.from([...strings,'models/wrong/extra.vmdl',''].join('\0'));
  const words = Math.ceil((Math.ceil(first.length/2)*2+6)/4)*4;
  const raw = Buffer.alloc(words+4);
  first.copy(raw);
  raw.writeUInt32LE(strings.length,words);
  assert.ok(raw.length >= 15 && raw.length < 255);
  const codecs = [
    raw,
    // LZ4 raw block with a single literal run.
    Buffer.concat([Buffer.from([0xf0,raw.length-15]),raw]),
    // Zstandard single-segment frame, one uncompressed block.
    Buffer.concat([Buffer.from([0x28,0xb5,0x2f,0xfd,0x20,raw.length,
                               (raw.length<<3)|1,raw.length>>5,0]),raw])
  ];
  const packed = codecs[codec];
  const head = Buffer.alloc(120);
  [[0,0x4b563305],[20,codec],[28,first.length],[32,1],[64,3],
   [72,raw.length],[76,codec ? packed.length : 0]].forEach(([i,x])=>head.writeUInt32LE(x,i));
  const data = Buffer.concat([head,packed]);
  const file = Buffer.alloc(80+data.length);
  file.writeUInt32LE(file.length,0);
  file.writeUInt16LE(12,4);
  file.writeUInt32LE(8,8);
  file.writeUInt32LE(2,12);
  file.write('RED2',16);
  file.writeUInt32LE(28,20);
  file.writeUInt32LE(32,24);
  file.write('models/wrong/block.vmdl\0',48);
  file.write('DATA',28);
  file.writeUInt32LE(48,32);
  file.writeUInt32LE(data.length,36);
  data.copy(file,80);
  return file;
}
for (const [codec,label] of ['plain','LZ4','Zstandard'].entries()) {
  test('discover only safe and unique model names, '+label,()=>{
    const data = fixture(codec);
    assert.deepEqual(paths(data),['models/new/one.vmdl_c','models/new/two.vmdl_c']);
    assert.throws(()=>paths(data.subarray(0,data.length-1)),/roster/);
  });
}
test('reject malformed references and compression',()=>{
  const x = fixture(1);
  x.writeUInt32LE(0xffffffff,32);
  assert.throws(()=>paths(x),/DATA/);
  const y = fixture(1);
  y[200]=0; y[201]=0; y[202]=0;
  assert.throws(()=>paths(y),/LZ4/);
  const z = fixture(2);
  z[100]=8;
  assert.throws(()=>paths(z),/compression/);
});
