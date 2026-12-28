const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const test = require('node:test');
const html = fs.readFileSync(__dirname + '/../exporters/Export Deadlock Forms.html','utf8');
const sandbox = {Blob, TextEncoder, TextDecoder, DataView, Uint8Array, Map, Set, ArrayBuffer, URL, document:{getElementById:()=>({})}};
vm.createContext(sandbox);
for(const parts of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) vm.runInContext(parts[1],sandbox);
const wolf='models/heroes_wip/werewolf/transform/werewolf_transform.vmdl_c';
const bytes=new Uint8Array(60);bytes[4]=12;
const owl='models/heroes_staging/grey_talon/grey_talon_owl.vmdl_c';
const pack=()=>sandbox.Vpk.pack(new Map([[wolf,bytes],[owl,bytes],['models/unrelated.vmdl_c',bytes]]));
const collect=b=>sandbox.collect(async()=>new Blob([b]),()=>{});
test('Forms file picker isolates selected models and writes a ZIP',async()=>{
  assert.ok(!html.includes('showDirectoryPicker') && !html.includes('@@'));
  const out=await collect(pack());
  assert.deepEqual(Array.from(out.included),[wolf,owl]);
  const zip=Buffer.from(await out.blob.arrayBuffer());
  assert.equal(zip.readUInt32LE(0),0x04034b50);
  assert.ok(!zip.includes('unrelated'));
  if(process.env.FORMS_FIXTURE)fs.writeFileSync(process.env.FORMS_FIXTURE,zip);
});
test('Forms file picker rejects wrong archives and bad checksums',async()=>{
  await assert.rejects(collect(sandbox.Vpk.pack(new Map([['models/unrelated.vmdl_c',bytes]]))),/unavailable/);
  const b=pack();b[b.length-1]^=1;
  await assert.rejects(collect(b),/CRC/);
});
