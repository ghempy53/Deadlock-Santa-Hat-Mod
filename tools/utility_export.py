"""Make the offline utility models file picker from the tested v2 components."""
from pathlib import Path
import base64
tools=Path(__file__).parent
s=(tools/'export.html.in').read_text()
s=s.replace('Hero model export','Utility model export').replace('File picker &nbsp; · &nbsp; v2','Santa Hats &nbsp; · &nbsp; Utility v2')
s=s.replace('Export hero models','Export utility models').replace('Save hero ZIP','Save utility ZIP').replace('deadlock-hero-models.zip','deadlock-utility-v2.zip')
s=s.replace('The page finds model paths from your installed roster. It saves only those models and roster data.', 'Includes McGinnis’s turret, Rat King’s mice, Solomon’s chess pieces, Sinclair’s rabbit and Spectral Assistant, plus supporting models, effects, clips, material references and three game tables.')
s=s.replace('@@READER@@',(tools/'vpk.js').read_text()).replace('@@IMAGE@@',base64.b64encode((tools/'thumb.jpg').read_bytes()).decode()).replace('@@PATHS@@','')
import json
paths=json.loads((tools/'utility_paths.json').read_text())
s=s.replace("const rosterPath='scripts/heroes.vdata_c';","const forms="+json.dumps(paths)+";")
s=s[:s.index('async function collect')] + r'''async function collect(getFile,report) {
    const game=await Vpk.open(getFile,'pak01_dir.vpk',new Set(['vmdl_c','vdata_c','vpcf_c','vmat_c','vnmskel_c','vnmclip_c']));
    const entries=new Map(), index=new Set(game.paths), missing=[];
    for(const path of forms) {
        if(!index.has(path)){missing.push(path);continue;}
        const data=await game.read(path);
        if(data.length<16 || data.length>128*1024*1024 || data[4]!==12 || data[5]!==0)
            throw Error('Unexpected game file format in '+path);
        entries.set(path,data);
        report(entries.size,path,forms.length);
    }
    if(!entries.has(forms[0]) || !entries.has(forms[2]) || !entries.has(forms[3]) || !entries.has(forms[4]))throw Error('Utility models unavailable. Choose the pak01 files inside game → citadel.');
    return {blob:makeZip(entries),included:Array.from(entries.keys()),missing};
}
''' + s[s.index('let lastUrl;'):]
s=s[:s.index('        const count=result.included')] + '''        el('files').textContent=result.included.join('\\n')+(result.missing.length?'\\n\\nUnavailable\\n'+result.missing.join('\\n'):'');
        status.textContent='Verified '+result.included.length+' resources. '+(result.missing.length?result.missing.length+' paths unavailable. ':'')+'Click Save utility ZIP and keep the archive private.';
''' + s[s.index('    } catch(e)'):]
s=s.replace(r'game\citadel','game → citadel')
(tools.parent/'exporters'/'Export Deadlock Utility v2.html').write_text(s)
