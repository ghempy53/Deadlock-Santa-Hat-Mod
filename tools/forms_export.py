"""Make the offline ultimate forms file picker from the tested v2 components."""
from pathlib import Path
import base64
tools=Path(__file__).parent
s=(tools/'export.html.in').read_text()
s=s.replace('Hero model export','Ultimate forms').replace('File picker &nbsp; · &nbsp; v2','Santa Hats &nbsp; · &nbsp; Supplemental files')
s=s.replace('Export hero models','Export ultimate forms').replace('Save hero ZIP','Save forms ZIP').replace('deadlock-hero-models.zip','deadlock-forms.zip')
s=s.replace('The page finds model paths from your installed roster. It saves only those models and roster data.', 'Saves only the wolf, owl, other candidate forms and related ability references. This does not export the original heroes again.')
s=s.replace('@@READER@@',(tools/'vpk.js').read_text()).replace('@@IMAGE@@',base64.b64encode((tools/'thumb.jpg').read_bytes()).decode()).replace('@@PATHS@@','')
import json
paths=json.loads((tools/'form_paths.json').read_text())
s=s.replace("const rosterPath='scripts/heroes.vdata_c';","const forms="+json.dumps(paths)+";")
s=s[:s.index('async function collect')] + r'''async function collect(getFile,report) {
    const game=await Vpk.open(getFile,'pak01_dir.vpk',new Set(['vmdl_c','vdata_c','vpcf_c']));
    const entries=new Map(), index=new Set(game.paths), missing=[];
    for(const path of forms) {
        if(!index.has(path)){missing.push(path);continue;}
        const data=await game.read(path);
        if(data.length<16 || data.length>128*1024*1024 || data[4]!==12 || data[5]!==0)
            throw Error('Unexpected game file format in '+path);
        entries.set(path,data);
        report(entries.size,path,forms.length);
    }
    if(!entries.size)throw Error('Wolf and owl models unavailable. Choose the pak01 files inside game → citadel.');
    return {blob:makeZip(entries),included:Array.from(entries.keys()),missing};
}
''' + s[s.index('let lastUrl;'):]
s=s[:s.index('        const count=result.included')] + '''        el('files').textContent=result.included.join('\\n')+(result.missing.length?'\\n\\nUnavailable\\n'+result.missing.join('\\n'):'');
        status.textContent='Verified '+result.included.length+' resources. '+(result.missing.length?result.missing.length+' paths unavailable. ':'')+'Click Save forms ZIP and keep the archive private.';
''' + s[s.index('    } catch(e)'):]
s=s.replace(r'game\citadel','game → citadel')
(tools.parent/'exporters'/'Export Deadlock Forms.html').write_text(s)
