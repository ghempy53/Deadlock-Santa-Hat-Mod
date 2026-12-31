"""Inventory, fit and package original hats on the player's exported Deadlock rigs."""
import argparse
import kvread
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

import ambient
import skin
import hat
import model
import s2

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT/'private'
ROSTER = 'scripts/heroes.vdata_c'
MODLOCK = os.getenv('MODLOCK','modlock')
ENV = dict(os.environ,MODLOCK_NO_UPDATE_CHECK='1')
VERSION = 'deadlock-santa-hats-r15.vpk'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decode(b):
    """Use a second implementation to decode each block, including compressed KV3."""
    with tempfile.NamedTemporaryFile(suffix='.kv3') as tmp:
        tmp.write(b)
        tmp.flush()
        return json.loads(subprocess.check_output([MODLOCK,'kv3',tmp.name],env=ENV))


def read_entry(z,path):
    matches = [i for i in z.infolist() if i.filename == path]
    check(len(matches)==1, f'Expected one copy of {path}')
    entry=matches[0]
    check(16<=entry.file_size<=128*1024**2, f'Unexpected size for {path}')
    return z.read(entry)


def roster(z):
    data=decode(dict(s2.blocks(read_entry(z,ROSTER)))['DATA'])
    result={}
    for name, item in data.items():
        if not re.fullmatch('hero_[a-z0-9_]+', name) or not isinstance(item,dict):
            continue
        if item.get('m_eHeroDevelopmentState')!='EHeroDevState_Release' or item.get('m_bDisabled'):
            continue
        path=item['m_strModelName'].lower().replace('\\','/')+'_c'
        check(re.fullmatch(r'models/[a-z0-9_/-]+\.vmdl_c',path), 'Invalid model path')
        result[name]=path
    check(result and len(result)==len(set(result.values())), 'Empty or ambiguous roster')
    missing=set(result.values())-set(z.namelist())
    check(not missing, 'Missing models: '+', '.join(sorted(missing)))
    return result


# Bind each extra to a model actually referenced by an ability on this client.
FORMS = {
    'form_orion': 'ability_guided_arrow.m_ProjectileModel',
    'form_silver': 'ability_werewolf_transformation.m_WerewolfModifier.m_WerewolfModel.m_ModelName',
    'form_baba': 'ability_baba_ultimate_2.m_TargetModifier.m_ImpactModifier.m_HexModifier.m_CursedModel.m_ModelName',
    'form_nano': 'ability_nano_catform.m_ModelChange.m_ModelName',
}


def form_roster(z):
    block = dict(s2.blocks(read_entry(z,'scripts/abilities.vdata_c')))['DATA']
    abilities = kvread.loads(block)
    found = {}
    for name,ref in FORMS.items():
        link = abilities
        for part in ref.split('.'):
            link = link[part]
        path = str(link).lower().replace(chr(92),'/')+'_c'
        check(re.fullmatch(r'models/[a-z0-9_/-]+[.]vmdl_c',path) and path in z.namelist(),
              'Missing or invalid form for '+name)
        found[name] = path
    check(len(set(found.values()))==len(found),'Duplicate transformed model')
    return found


def metadata(data):
    source=None
    anchors={}
    heads=[]
    for tag,block in s2.blocks(data):
        if tag=='DATA':
            source=decode(block)
        if tag!='MDAT':
            continue
        mesh=decode(block)
        for entry in mesh.get('m_attachments',[]):
            attachment=entry.get('value',entry)
            name=attachment.get('m_name') or entry.get('key')
            if name:
                anchors.setdefault(name,attachment)
        for entry in mesh.get('m_hitboxsets',[]):
            group=entry.get('value',entry)
            for box in group.get('m_HitBoxes',group.get('m_hitboxes',[])):
                if re.search('head|neck|skull|face',json.dumps(box),re.I) and box not in heads:
                    heads.append(box)
    check(source is not None, 'Missing model data')
    return source,anchors,heads


def inspect(z,roster_map):
    report={}
    for hero,path in roster_map.items():
        data=read_entry(z,path)
        source,anchors,heads=metadata(data)
        possible={n:a for n,a in anchors.items() if re.search('head|eye|face|mouth|hat|neck',n,re.I)}
        text=source['m_modelInfo']['m_keyValueText']
        sk=source.get('m_modelSkeleton',{})
        report[hero]=dict(path=path, sha256=digest(data), anchors=sorted(anchors), candidates=possible,
            heads=heads, bones=sk.get('m_boneName',[]), ambient=ambient.HERO in text)
        print(hero,', '.join(possible) or 'REVIEW',flush=True)
    PRIVATE.mkdir(exist_ok=True)
    (PRIVATE/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')


def verify_original(original, new, before, cfg):
    """Reject any stock mesh rewrite, including inactive meshes and low LODs."""
    check(len(original)==len(new), 'Unexpected original block count')
    for i,((tag,raw),(newtag,block)) in enumerate(zip(original,new)):
        check(newtag==tag, 'Changed block order')
        if tag not in ('DATA','PHYS','CTRL','RERL'):
            check(raw==block, f'Original {tag} at block {i} changed')
    check(before==cfg,'Original mesh, material or buffer binding changed')


def attach(data, hero, path, fit, geometry):
    import motion
    check(fit['path']==path and fit['sha256']==digest(data), f'{hero} source changed. Review its fit.')
    import hair
    import headwear
    if path==headwear.REM:
        data=headwear.replace_seasonal_cap(data)
    if path in headwear.RULES or path in hair.TRIMS:
        data=headwear.prepare(data,path)
    if hero=='hero_wraith':
        import wraith
        check(path==wraith.PATH, 'Wrong model for fedora replacement')
        data=wraith.prepare(data)
    changed=skin.patch(data,fit,geometry,hero)
    original=list(s2.blocks(data))
    new=list(s2.blocks(changed))
    placements=list(skin.placements(fit))
    check(len(new)==len(original)+3*len(placements),'Unexpected block count')
    old,after=dict(original),dict(new)
    check(skin.dependencies(old['RERL'])+[model.MATERIAL]==skin.dependencies(after['RERL']),
          'Unexpected dependency change')
    cfg=decode(after['CTRL'])
    meta=decode(after['DATA'])
    sk=meta['m_modelSkeleton']
    for suffix,placement in reversed(placements):
        mesh=cfg['embedded_meshes'].pop()
        n=len(cfg['embedded_meshes'])
        last=len(new)-1
        check([k for k,b in new[-3:]]==['MVTX','MIDX','MDAT'],'Unexpected cap blocks')
        check((mesh['m_Name'],mesh['m_nMeshIndex'],mesh['m_nDataBlock'])==
              (skin.NAME+suffix,n,last),'Wrong cap binding')
        rigid_fit=placement.get('rigid',False)
        for kind,offset,size,count in [('vertex',3,24 if rigid_fit else 28,len(geometry[0])),('index',2,2,len(geometry[1])*3)]:
            buf,=mesh['m_'+kind+'Buffers']
            check((buf['m_nBlockIndex'],buf['m_nElementSizeInBytes'],buf['m_nElementCount'])==
                  (len(new)-offset,size,count) and len(new[-offset][1])==size*count,
                  'Wrong '+kind+' buffer')
        target=sk['m_boneName'].index(placement['bone'])
        if not rigid_fit:
            check(meta['m_remappingTable'].pop()==len(sk['m_boneName'])-1, 'Bad bend palette')
            check(sk['m_boneName'][-1]==motion.BONE+suffix and sk['m_nParent'][-1]==target,
                  'Unexpected joint parent')
            for column in sk.values():
                column.pop()
        check(meta['m_remappingTable'].pop()==target, 'Bad head palette')
        check(meta['m_remappingTableStarts'].pop()==len(meta['m_remappingTable']), 'Bad palette start')
        mask=meta['m_refMeshGroupMasks'].pop()
        check(mask==skin.cap_group(meta,suffix) and
              bool(mask & meta['m_nDefaultMeshGroupMask']) == (suffix not in skin.ALT_GROUPS),
              'Bad body group')
        lod=meta['m_refLODGroupMasks'].pop()
        check(all(level&lod==level for level in meta['m_refLODGroupMasks']), 'Missing detail level')
        draw=decode(new[-1][1])
        bones=draw['m_skeleton']['m_bones']
        check(bones[0]['m_boneName']==placement['bone'] and
              draw['m_skeleton']['m_nBoneWeightCount']==len(bones)==(1 if rigid_fit else 2)
              and not draw['m_hitboxsets'] and not draw['m_attachments'], 'Invalid hat skeleton')
        if not rigid_fit:
            check(bones[1]['m_boneName']==motion.BONE+suffix and
                  bones[1]['m_parentName']==placement['bone'], 'Invalid bend joint')
        call,=draw['m_sceneObjects'][0]['m_drawCalls']
        check(call['m_material']==model.MATERIAL and call['m_bUseCompressedNormalTangent'],
              'Invalid hat draw call')
        del new[-3:]
    for variant in meta.get('m_materialGroups', []):
        target=variant['m_materials'].pop()
        check(target==skin.material_for(variant), 'Bad cap material for '+variant['m_name'])
    check(meta==decode(old['DATA']), f'{hero} unexpected DATA change')
    verify_original(original,new,decode(old['CTRL']),cfg)
    if hero == 'hero_chessmaster':
        import chess
        changed = chess.patch(changed)
    return {path:changed}


def pack(files,out):
    check(not out.exists(), f'Preserve previous package before building {out.name}')
    with tempfile.TemporaryDirectory() as td:
        stage=Path(td)/'resources'
        for path,data in files.items():
            target=stage/path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
        def package(i):
            name=Path(td)/f'round-{i}.vpk'
            subprocess.run([MODLOCK,'vpk','pack',stage,name],check=True,env=ENV)
            return name
        one=package(1)
        payload=one.read_bytes()
        check(payload==package(2).read_bytes(), 'Rebuild failed to reproduce')
        viewer=os.environ.get('S2V','Source2Viewer-CLI')
        subprocess.run([viewer,'-i',one,'--vpk_verify'],check=True)
        listing=subprocess.check_output([viewer,'-i',one,'--vpk_list'],text=True)
        actual={line.split()[0] for line in listing.splitlines() if line.strip()}
        check(actual==set(files),f'Entry mismatch {actual ^ set(files)}')
        with out.open('xb') as dest:
            dest.write(payload)
        print(out,len(files),len(payload),digest(payload))


def cached_paths(z,table):
    """Only accept a complete set of the exact original models previously pinned."""
    ref=json.loads((ROOT/'source'/table).read_text())
    paths={key:r['path'] for key,r in ref.items()}
    check(sorted(z.namelist())==sorted(paths.values()), 'Expected only the pinned models')
    for name,path in paths.items():
        check(digest(read_entry(z,path))==ref[name]['sha256'], 'Cached model changed at '+path)
    return paths


# Only these changes to the approved R3 base fits address measured contacts.
# Keep the original side, profile and attachment joint. Inflated Viscous
# has a separate placement, which first appeared in the R5 table.
CLEARANCE_FIXES = {
    'hero_baba': dict(fall=-75, reach=2, lift=2.25, travel=3.6,
                      relief=[[[7, 0, .7], [3.5, 6, 2.2], [1.05, 0, 1]],
                              [[-4, 1.3, 7.25], [2.95, 3.3, 2.6], [1.15, 0, 0]]],
                      lining=[.12, .08, .6]),
    'hero_punkgoat': dict(fall=110, reach=1, lift=1.1, travel=2.905, lining=[.2, .2, .1]),
    'hero_viscous': dict(fall=115, radii=[9.75, 9.45, 8.6],
                         center=[.326615, .000011, 90.79302],
                         reach=1.05, lift=.86, travel=4.),
}


def main():
    args=argparse.ArgumentParser()
    args.add_argument('--input',type=Path,default=PRIVATE/'deadlock-hero-models.zip')
    args.add_argument('--forms',type=Path,help='Supplemental ability models and ability metadata')
    args.add_argument('--utility',type=Path,default=PRIVATE/'deadlock-utility-v2.zip',
                      help='Utility v2 export with equipped abilities, NPCs and four utility models')
    args.add_argument('--fits',type=Path,help='Build only with a reviewed fit for every released model')
    args.add_argument('--model-cache',action='store_true',
                      help='Use verified model-only ZIPs from the previous review')
    opt=args.parse_args()
    with zipfile.ZipFile(opt.input) as z:
        released=cached_paths(z,'fits-r5.json') if opt.model_cache else roster(z)
        if not opt.fits:
            inspect(z,released)
            return
        fits=json.loads(opt.fits.read_text())
        check(set(released)==set(fits), 'Fit list must match the exported release roster')
        baseline=json.loads((ROOT/'source'/'fits-r3.json').read_text())
        for hero in ('hero_fencer','hero_baba','hero_punkgoat','hero_viscous','hero_frank'):
            expected = dict(baseline[hero], **CLEARANCE_FIXES.get(hero, {}))
            check({k:v for k,v in fits[hero].items() if k!='inflated'} == expected,
                  f'{hero} must retain the reviewed base fit')
        for hero,fit in fits.items():
            for suffix,cap in skin.placements(fit):
                if suffix=='_carry':
                    check(hero=='hero_forge' and cap['bone']=='turret_carry_0','Invalid turret case joint')
                else:
                    check(75 <= abs(cap.get('fall',0)) <= 180, f'{hero}{suffix} needs a side or rear-facing pom')
        geometry=hat.mesh()
        files=model.build(*geometry,1.,0.)
        del files[model.MODEL+'_c']
        files[model.MATERIAL+'_c']=model._material(model.RIGID_FIELDS)
        for hero,path in released.items():
            print('Checking',hero,flush=True)
            geometry=hat.mesh(fits[hero]['profile'])
            files.update(attach(read_entry(z,path),hero,path,fits[hero],geometry))
        forms=json.loads(opt.fits.with_name('forms.json').read_text())
        with zipfile.ZipFile(opt.forms or opt.input.with_name('deadlock-forms.zip')) as extra:
            references=cached_paths(extra,'forms-r5.json') if opt.model_cache else form_roster(extra)
            check(set(forms)==set(references),'Incomplete alternate forms')
            for key,path in references.items():
                print('Checking',key,flush=True)
                fit=forms[key]
                check(fit.get('rigid',False)==(key=='form_orion'),'Unexpected rigid attachment')
                files.update(attach(read_entry(extra,path),key,path,fit,hat.mesh(fit['profile'])))
        import helpers
        utility=json.loads(opt.fits.with_name('utility.json').read_text())
        with zipfile.ZipFile(opt.utility) as zutil:
            files.update(helpers.attach_all(zutil,utility,released))
        check(len(files)==5+len(released)+len(forms)+len(utility), 'Output file count mismatch')
        pack(files,ROOT/VERSION)


if __name__=='__main__':
    main()
