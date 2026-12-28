const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(__dirname + '/../exporters/Export Deadlock Heroes v2.html', 'utf8');
const sandbox = {Blob, TextEncoder, TextDecoder, DataView, Uint8Array, Map, Set, ArrayBuffer, URL, document:{getElementById:()=>({})}};
vm.createContext(sandbox);
for(const parts of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) vm.runInContext(parts[1],sandbox);
assert.ok(!html.includes('showDirectoryPicker') && !html.includes('@@'));
const base=process.argv[2];
async function test(){
  for(const folder of ['raw','raw-moved','lz4','lz4-moved','zstd','zstd-moved']) {
    const load=name=>fs.readFileSync(base+'/'+folder+'/'+name);
    const result=await sandbox.collect(async name=>new Blob([load(name)]),()=>{});
    assert.equal(result.missing.length,0);
    assert.equal(result.included.length,45);
    assert.equal(result.included.some(p=>p.includes('heroes_live/')),folder.endsWith('-moved'));
    assert.ok(!result.included.some(p=>p.includes('unrelated/')));
    fs.writeFileSync(base+'/'+folder+'.zip',new Uint8Array(await result.blob.arrayBuffer()));
    const broken=async()=>sandbox.collect(async name=>{
      const b=load(name);
      if(name==='pak01_000.vpk') b[3]^=1;
      return new Blob([b]);
    },()=>{});
    await assert.rejects(broken,/CRC/);
    console.log('PASS',folder);
  }
}
test().catch(e=>{console.error(e);process.exitCode=1;});
