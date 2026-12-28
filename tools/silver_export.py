"""Make the offline one-model file picker from the tested v2 components."""
from pathlib import Path
import base64
tools=Path(__file__).parent
s=(tools/'export.html.in').read_text()
s=s.replace('Hero model export','Silver · Wolf form').replace('File picker &nbsp; · &nbsp; v2','Santa Hats &nbsp; · &nbsp; Silver')
s=s.replace('Export hero models','Export Silver’s wolf form').replace('Save hero ZIP','Save wolf ZIP').replace('deadlock-hero-models.zip','silver-wolf.zip')
s=s.replace('The page finds model paths from your installed roster. It saves only those models and roster data.', 'Only Silver’s transformed model is saved. Select the files directly, just like in the v2 exporter.')
s=s.replace('@@READER@@',(tools/'vpk.js').read_text()).replace('@@IMAGE@@',base64.b64encode((tools/'thumb.jpg').read_bytes()).decode()).replace('@@PATHS@@','')
s=s.replace("const rosterPath='scripts/heroes.vdata_c';","const form='models/heroes_wip/werewolf/transform/werewolf_transform.vmdl_c';")
s=s[:s.index('async function collect')] + r'''async function collect(getFile,report) {
    const game=await Vpk.open(getFile, 'pak01_dir.vpk',new Set(['vmdl_c']));
    if(!game.paths.includes(form)) throw Error('Wolf model unavailable. Check that you selected the pak01 files in Deadlock’s game → citadel folder.');
    const data=await game.read(form);
    if(data.length<16 || data.length>128*1024*1024 || data[4]!==12 || data[5]!==0)
        throw Error('Unexpected wolf model format.');
    report(1,form,1);
    return {blob:makeZip(new Map([[form,data]])),included:[form]};
}
''' + s[s.index('let lastUrl;'):]
s=s[:s.index('        const count=result.included')] + '''        el('files').textContent=result.included.join('\\n');
        status.textContent='The wolf model passed the file checks. Click Save wolf ZIP and keep the archive private.';
''' + s[s.index('    } catch(e)'):]
s=s.replace(r'game\citadel','game → citadel')
(tools.parent/'exporters'/'Export Silver Wolf.html').write_text(s)
