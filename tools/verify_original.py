"""Verify the packed VPK against the player's unmodified models at all LODs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import build
import kvread
import model
import s2
import skin
import wraith

check = build.check
HAT_PATHS = {model.MATERIAL+'_c'} | {
    'materials/santahats/cap_'+name+'.vtex_c' for name in ('color','normal','black','white')
}


# Reviewed selections on the three stock clothing draws. Verify the actual
# rendered triangles without reusing the builder's connected-component filter.
FEDORA_MASKS = {
    'wraith_model': 'b6008ff81f8596187fe0bfc0bea690ed44b22559f7944f109e3f8c35c5a06e96',
    'wraith_model_lod1': '0894a5cd4ddcea2e2558dfecbd4ee668615633801d6650c66268a555b10d52d0',
    'wraith_model_lod2': '2e5ab757e7b159a96e01693a43a6a1b2a2a827d3ba6879e2010ed5d93a5e2b1d',
}


def check_fedora(src,dst,expected):
    import numpy as np
    before=wraith.export(src)
    after=wraith.export(dst)
    offset=len(src)
    for mesh in expected['embedded_meshes']:
        name=mesh['m_Name']
        if name not in FEDORA_MASKS:
            continue
        check(len(before[name])==len(after[name])==4,'Missing Wraith draw')
        for j,((p,t),(v,u)) in enumerate(zip(before[name],after[name])):
            check(np.array_equal(p,v) and t.shape==u.shape,'Wraith vertices or draw size changed')
            if j<2:
                check(np.array_equal(t,u),'Wraith head or body changed')
                continue
            hidden=np.any(t!=u,axis=1)
            check(np.all(u[hidden]==0),'Unexpected replacement triangles')
            if j==2:
                check(hidden.all() and p[:,2].min()>92.,'Unexpected hat cards')
            else:
                check(build.digest(hidden.tobytes())==FEDORA_MASKS[name],
                      'Wraith clothing outside the reviewed fedora changed')
            mesh['m_indexBuffers'][j].update(m_nBlockIndex=offset,m_bMeshoptCompressed=False)
            check(dst[offset][1]==u.astype('<u2').tobytes(),'Alternate index stream mismatch')
            offset+=1
    check(offset==len(src)+6,'Missing Wraith detail levels')


def compare(old,new,fit):
    src=list(s2.blocks(old))
    dst=list(s2.blocks(new))
    chess=fit['path']=='models/heroes_wip/chessmaster/chessmaster.vmdl_c'
    names=[skin.NAME+t for t,_ in skin.placements(fit)]
    if chess:
        names+=['santahats_board','santahats_held_n','santahats_held_b','santahats_held_q']
    count=len(names)
    indices=6 if fit['path']==wraith.PATH else 0
    check(len(dst)==len(src)+indices+count*3,'Unexpected resource block count')
    check([k for k,v in dst[len(src):]]==['MIDX']*indices+['MVTX','MIDX','MDAT']*count,'Unexpected new draw blocks')
    tally=Counter()
    for i,(tag,b) in enumerate(src):
        code,raw=dst[i]
        check(code==tag,'Stock block order changed')
        if tag not in ('CTRL','DATA','RERL','PHYS'):
            check(raw==b, f'Stock {tag} at block {i} changed')
            tally[tag]+=1
    before,after=dict(src),dict(dst)
    check(skin.dependencies(before['RERL'])+[model.MATERIAL]==skin.dependencies(after['RERL']),
          'Stock resource dependency changed')
    control=kvread.loads(after['CTRL'])
    extras=control['embedded_meshes'][-count:]
    del control['embedded_meshes'][-count:]
    expected=kvread.loads(before['CTRL'])
    if indices:
        check_fedora(src,dst,expected)
        tally['fedora_streams']=indices
    check(control==expected,'Stock mesh bindings changed')
    check([s['m_Name'] for s in extras]==names,'Extra mesh name')
    original=kvread.loads(before['DATA'])
    packed=kvread.loads(after['DATA'])
    for group in packed.get('m_materialGroups',[]):
        added=group['m_materials'].pop()
        check(added==skin.material_for(group),'Incorrect hat material variant')
    if chess:
        check(packed['m_refMeshGroupMasks'][-4:]==[64,2,4,8], 'Chess piece group mismatch')
        check(packed['m_refLODGroupMasks'][-4:]==[15]*4,'Missing chess piece detail levels')
        labels=['board_'+f+r for r in '1278' for f in 'abcdefgh']+['board_extra']*3
        ids=original['m_modelSkeleton']['m_boneName']
        palette=packed['m_remappingTable']
        check([ids[i] for i in palette[-35:]]==labels,'Chess piece joint assignment changed')
        check(packed['m_remappingTableStarts'][-4:]==[len(palette)-n for n in (35,3,2,1)],
              'Chess palette offset')
        del palette[-35:]
        tally['chess_hats']=35
    for key in ('m_refMeshGroupMasks','m_refLODGroupMasks','m_remappingTableStarts'):
        del packed[key][-count:]
    moving=sum(not row.get('rigid',False) for _,row in skin.placements(fit))
    del packed['m_remappingTable'][-(sum(1 for _ in skin.placements(fit))+moving):]
    if moving:
        for column in packed['m_modelSkeleton'].values():
            del column[-moving:]
    check(packed==original,'Stock material slots, bones, visibility or other model data changed')
    tally['models']+=1
    tally['meshes']+=len(control['embedded_meshes'])
    tally['materials']+=sum(len(g['m_materials']) for g in original.get('m_materialGroups',[]))
    return tally


def verify(package,inputs):
    paths={}
    for table,source in inputs:
        for entry in json.loads(table.read_text()).values():
            path=entry['path']
            check(path not in paths,'Duplicate model path')
            paths[path]=(entry,source)
    wanted=HAT_PATHS|set(paths)
    listing=subprocess.check_output([build.MODLOCK,'vpk','list',package],text=True,env=build.ENV)
    names=[line.strip().split(maxsplit=1)[1] for line in listing.splitlines() if line.strip()]
    check(set(names)==wanted and len(names)==len(wanted),'Unexpected override paths')
    totals=Counter()
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([build.MODLOCK,'vpk','unpack',package,td],env=build.ENV,check=True,stdout=subprocess.DEVNULL)
        for name,(fit,source) in sorted(paths.items()):
            if source.is_dir():
                data=(source/name).read_bytes()
            else:
                with zipfile.ZipFile(source) as z:
                    data=build.read_entry(z,name)
            check(build.digest(data)==fit['sha256'],'Source changed at '+name)
            try:
                totals.update(compare(data,(Path(td)/name).read_bytes(),fit))
            except Exception as exc:
                raise ValueError(name+' failed original model comparison') from exc
    print('Preserved original blocks and material slots',dict(totals))
    return totals


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('package',type=Path)
    args.add_argument('heroes',type=Path)
    args.add_argument('forms',type=Path)
    args.add_argument('utility',type=Path,nargs='?')
    opts=args.parse_args()
    inputs=[(build.ROOT/'source/fits.json',opts.heroes),(build.ROOT/'source/forms.json',opts.forms)]
    if opts.utility:
        inputs.append((build.ROOT/'source/utility.json',opts.utility))
    verify(opts.package,inputs)
