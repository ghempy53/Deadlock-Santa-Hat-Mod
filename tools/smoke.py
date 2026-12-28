"""Exercise the new files in isolation. This internal archive has no hero overrides."""
from pathlib import Path
import sys, tempfile, subprocess, os, json, hashlib
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'source'))
import hat, model, effect

os.environ['MODLOCK_NO_UPDATE_CHECK']='1'
modlock=os.environ.get('MODLOCK', 'modlock')
viewer=os.environ.get('S2V','Source2Viewer-CLI')
files=model.build(*hat.mesh(),effect.BASE_RADIUS,0.)
files['particles/santahats/test.vpcf_c']=effect.compile_particle(2,None,6,[0,0,2],[0]*3)
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    for name,data in files.items():
        f=root/'files'/name
        f.parent.mkdir(exist_ok=True, parents=True)
        f.write_bytes(data)
    package=root/'asset-check.vpk'
    run=lambda args: subprocess.run(args,check=True)
    for i in [1,2]:
        run([modlock,'vpk','pack',root/'files',package])
        current=hashlib.sha256(package.read_bytes()).hexdigest()
        if i==2 and current!=first:
            raise ValueError('Rebuild mismatch')
        first=current
    print('Internal asset test',current,package.stat().st_size,flush=True)
    run([viewer,'-i',package,'--vpk_verify'])
    run([viewer,'-i',package,'--test','--test_gltf','--test_particles'])
    d=json.loads(subprocess.check_output([modlock,'kv3','--archive',package,'--block','DATA','particles/santahats/test.vpcf_c']))
    assert d==effect.definition(2,None,6,[0,0,2],[0]*3)
