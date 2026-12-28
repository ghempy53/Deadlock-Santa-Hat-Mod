"""Check the actual archive's solver, ragdoll and collision data with a second KV3 reader."""
from pathlib import Path
import json
import os
import subprocess
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import build
import motion
import motion_check
import s2
import skin
import hat


def verify(package, source, fits):
    n=0
    with zipfile.ZipFile(source) as z:
        for hero,fit in sorted(fits.items()):
            path=fit['path']
            raw=build.read_entry(z,path)
            build.check(build.digest(raw)==fit['sha256'], 'Source hash mismatch')
            hdr=dict(s2.blocks(raw))
            mod=[build.MODLOCK,'kv3','--archive',str(package),'--block']
            def read(tag):
                return json.loads(subprocess.check_output(mod+[tag,path],env=build.ENV))
            data=read('DATA')
            stem=Path(path).stem
            sk=data['m_modelSkeleton']
            existing=build.decode(hdr['DATA'])
            build.check(data['m_modelInfo']==existing['m_modelInfo'],'Changed model metadata')
            if fit.get('rigid'):
                build.check('PHYS' not in hdr and sk==existing['m_modelSkeleton'],'Fixed hat changed rig')
                print(hero,'rigid attachment verified')
                continue
            old=build.decode(hdr['PHYS'])
            phys=read('PHYS')
            placements=list(skin.placements(fit))
            # Compare one install at a time. In a dual model, reproduce the
            # intermediate solver and compare the final step to the actual VPK.
            if len(placements)==2:
                suffix,_=placements[-1]
                first=dict(fit)
                del first[suffix[1:]]
                middle=skin.patch(raw,first,hat.mesh(first['profile']),hero)
                intermediate=build.decode(dict(s2.blocks(middle))['PHYS'])
                motion_check.verify(old,intermediate,motion.BONE,stem)
                old=intermediate
            else:
                build.check(len(placements)==1,'Unexpected number of hats')
            motion_check.verify(old,phys,motion.BONE+placements[-1][0],stem)
            for suffix,placement in placements:
                name=motion.BONE+suffix
                head=sk['m_boneName'].index(placement['bone'])
                bend=sk['m_boneName'].index(name)
                build.check(sk['m_nParent'][bend]==head and sk['m_nFlag'][bend]&8,'Cloth parent')
                fe=phys['m_pFeModel']
                root,end=[fe['m_CtrlName'].index(k) for k in [name,'$cc'+name+'_Ctr']]
                build.check(root<fe['m_nStaticNodes']<=end and fe['m_NodeIntegrator'][end]['flGravity']>0,
                            'Expected a fixed pivot and a gravity-driven endpoint')
                build.check(any(r['nNode']==[root,end] for r in fe['m_Rods']),'Missing rod')
                rod, = [r for r in fe['m_Rods'] if r['nNode']==[root,end]]
                limit, = [r for r in fe['m_AnimStrayRadii'] if r['nNode']==[end,end]]
                expected = min(.4*rod['flMaxDist'],placement.get('travel',4.))
                build.check(abs(limit['flMaxDist']-expected)<.0001,'Incorrect motion limit for '+name)
                n+=1
            print(hero,'verified',flush=True)
    print('Verified',n,'cloth controls across',len(fits),'models')


if __name__=='__main__':
    package,source,table=map(Path,sys.argv[1:4])
    verify(package,source,json.loads(table.read_text()))
    extra=Path(sys.argv[4]) if len(sys.argv)>4 else source.with_name('deadlock-forms.zip')
    verify(package,extra,json.loads(table.with_name('forms.json').read_text()))
    utility=Path(sys.argv[5]) if len(sys.argv)>5 else build.PRIVATE/'deadlock-utility-v2.zip'
    verify(package,utility,json.loads(table.with_name('utility.json').read_text()))
