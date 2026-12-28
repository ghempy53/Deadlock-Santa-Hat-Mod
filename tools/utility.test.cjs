const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const test = require('node:test');
const html = fs.readFileSync(__dirname + '/../exporters/Export Deadlock Utility v2.html','utf8');
const sandbox = {Blob, TextEncoder, TextDecoder, DataView, Uint8Array, Map, Set, ArrayBuffer, URL, document:{getElementById:()=>({})}};
vm.createContext(sandbox);
for(const parts of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) vm.runInContext(parts[1],sandbox);
const [turret,carry,units,abilities,heroes] = require('./utility_paths.json');
const expected=require('./utility_paths.json');
test('Includes the separate helpers without broken fragments',()=>{
  for (const model of ['turret','magician_rabbit_model','magician_cloneturret_model','chessmaster_chesspiece_king','chessmaster_chesspiece_rook','chessmaster_chesspiece_knight','chessmaster_chesspiece_bishop','chessmaster_queen','rabbit'])
    assert.ok(expected.some(path=>path.endsWith('/'+model+'.vmdl_c')),model);
  assert.equal(new Set(expected).size,expected.length);
  assert.ok(expected.every(path=>!path.includes('/piece_')));
});
const bytes=new Uint8Array(60);bytes[4]=12;
const pack=()=>sandbox.Vpk.pack(new Map([...expected.map(p=>[p,bytes]),['models/unrelated.vmdl_c',bytes]]));
const collect=b=>sandbox.collect(async()=>new Blob([b]),()=>{});
test('Utility file picker isolates selected models and writes a ZIP',async()=>{
  assert.ok(!html.includes('showDirectoryPicker') && !html.includes('@@'));
  const out=await collect(pack());
  assert.deepEqual(Array.from(out.included),expected);
  const zip=Buffer.from(await out.blob.arrayBuffer());
  assert.equal(zip.readUInt32LE(0),0x04034b50);
  assert.ok(!zip.includes('unrelated'));
  if(process.env.UTILITY_FIXTURE)fs.writeFileSync(process.env.UTILITY_FIXTURE,zip);
});
test('Utility file picker rejects wrong archives and bad checksums',async()=>{
  await assert.rejects(collect(sandbox.Vpk.pack(new Map([['models/unrelated.vmdl_c',bytes]]))),/unavailable/);
  const b=pack();b[b.length-1]^=1;
  await assert.rejects(collect(b),/CRC/);
});
