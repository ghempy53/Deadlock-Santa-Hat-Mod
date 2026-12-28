"""Locate stock geometry crossing a Santa hat in exported, high-detail GLBs.

Run from the project root with a whole-model Source 2 Viewer GLB export.
Uses client units, where X is forward, Y is left and Z is up. Coordinates
are relative to each cap center. Contact length sums 3D segments, not areas.
The output helps locate possible problems for visual review. A horn, costume
pin, outline shell or deliberately seated edge can also give a contact.
Fourteen depth views estimate exposure using only triangles near the cap.
No texture alpha, animated head motion, other LODs or true solver are modeled.
"""
from pathlib import Path
import argparse
import ctypes as C
from functools import lru_cache
import json
import math
import struct
import subprocess
import sys
import tempfile
import zipfile

import numpy as np

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT/'source'))
import hat
import drape
import kvread
import s2

BASE = ROOT/'private/models-r5'
DS = ROOT/'source'
FIT = {**json.loads((DS/'fits.json').read_text()), **json.loads((DS/'forms.json').read_text())}
FIT.update(json.loads((DS/'utility.json').read_text()))
UTILITY = ROOT/'private/deadlock-utility-v2.zip'
CACHE = Path(__file__).resolve().parent


def compile_probe():
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp)/'contacts.dylib'
        flags = ['-O3', '-std=c++17', '-fPIC', '-dynamiclib']
        sdk = Path('/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk')
        if sdk.is_dir():
            flags.extend(['-isysroot', str(sdk)])
        subprocess.run(['clang++', *flags, str(CACHE/'contacts.cpp'), '-o', str(dest)], check=True)
        probe = C.CDLL(str(dest)).scan
    P, I = C.c_void_p, C.c_int
    probe.argtypes = [P,I,P,I,P,I,P,I,I,C.c_double]
    probe.restype = I
    return probe


def unpack(path):
    with path.open('rb') as fp:
        fp.seek(12);l,k=struct.unpack('<II',fp.read(8));o=json.loads(fp.read(l));fp.read(8);raw=fp.read()
    def values(i):
        a=o['accessors'][i];view=o['bufferViews'][a['bufferView']]
        fmt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        count={'VEC3':3,'SCALAR':1}[a['type']]
        return np.ndarray((a['count'],count),dtype=fmt,buffer=raw,offset=view.get('byteOffset',0)+a.get('byteOffset',0),strides=(view.get('byteStride',count*fmt.itemsize),fmt.itemsize))
    for n in o['nodes']:
        if 'mesh' not in n:continue
        label=n['name'].split('.',1)[-1]
        for i,m in enumerate(o['meshes'][n['mesh']]['primitives']):
            p=values(m['attributes']['POSITION'])[:,[2,0,1]].astype(float)/.0254
            t=values(m['indices']).reshape((-1,3))
            yield label,i,p,t


@lru_cache(64)
def groups(hero):
    path=FIT[hero]['path']
    archive=BASE/('deadlock-hero-models.zip' if hero.startswith('hero_') else 'deadlock-forms.zip')
    with zipfile.ZipFile(UTILITY if hero.startswith('utility_') else archive) as z:
        blocks=list(s2.blocks(z.read(path)))
    data=kvread.loads(dict(blocks)['DATA'])
    meshes=kvread.loads(dict(blocks)['CTRL'])['embedded_meshes']
    obj={}
    for md,mask,lod in zip(meshes,data['m_refMeshGroupMasks'],data['m_refLODGroupMasks']):
        if not lod&1:continue
        calls=[c['m_material'].split('/')[-1].split('.')[0]for s in kvread.loads(blocks[md['m_nDataBlock']][1])['m_sceneObjects']for c in s['m_drawCalls']]
        obj[md['m_Name']]=(mask,calls)
    return obj,data['m_nDefaultMeshGroupMask']


@lru_cache(8)
def source(name,root='r5',mode=None):
    hero='hero_krill' if name=='hero_mo' else name
    row=FIT[hero]
    objs,chosen=groups(hero)
    if mode: chosen=mode
    caps={};body=[];ids=[];mats=[]
    for label,i,p,t in unpack((ROOT/root/row['path']).with_suffix('.glb')):
        if label.startswith('santahats_'):
            caps[label]=(p,t)
            continue
        mask,materials=objs[label]
        if not mask&chosen:continue
        if hero=='hero_krill' and ((label=='body')!=(name=='hero_mo')):continue
        if hero=='hero_ratking' and label!='ratking_model':continue
        if hero=='hero_ghost' and 'shawl' in label:continue
        body.append(p[t]);ids.append(np.full(len(t),len(mats),np.int32));mats.append(materials[i] if i<len(materials) else label)
    return np.vstack(body),np.concatenate(ids),mats,caps


def audit(name,root='r5',row=None,mode=None,quality=0):
    b,ix,mats,caps=source(name,root,mode)
    h='hero_krill' if name=='hero_mo' else name
    f=FIT[h]['mo'] if name=='hero_mo' else FIT[h]
    if row is not None:
        f=row
        vs,tri=hat.mesh(f['profile']);p=np.array(drape.apply(vs,tri,f))[:,:3];t=np.array(tri,dtype=int)[:,:3]
    else:
        p,t=caps['santahats_cap'+('_mo' if name=='hero_mo' else '')]
    if len(t)!=5964 or len(p)!=3281:
        raise ValueError('Review cap topology before assigning fabric and cuff regions')
    cen=np.array(f['center']);R=np.mean(f['radii'][:2])
    a=np.ascontiguousarray(p[t]-cen)
    keep=((b.max(1)>=p.min(0)) & (b.min(1)<=p.max(0))).all(1)
    b=np.ascontiguousarray(b[keep]-cen);ix=ix[keep]
    dirs=[]
    size=300 if not quality else 560
    for el,M in [(.14,8),(.72,4),(1.43,2)]:
        for az in np.arange(M)*math.tau/M:
            c,s,C1,S=math.cos(az),math.sin(az),math.cos(el),math.sin(el)
            dirs.append([[-s,c,0],[-S*c,-S*s,C1],[c*C1,s*C1,S]])
    dirs=np.array(dirs);dirs[:,:2,:]*=size/(4.4*R)
    out=np.empty((60000,7),float)
    if not len(b):return out[:0],ix,mats,np.empty(0,dtype='U9'),R
    m=scan(a.ctypes.data,len(a),b.ctypes.data,len(b),out.ctypes.data,len(out),dirs.ctypes.data,len(dirs),size,4.4*R/size*1.2)
    if m<0:raise ValueError('Contact array exhausted')
    out=out[:m]
    # The crown has 25 strips and its two end fans. The lower fan,
    # inner trim and lower rolled edge are intended to sit on the head.
    # Report the outward-facing upper six strips of the cuff separately.
    layers=np.full(m,'pom',dtype='<U9')
    faces=out[:,0]
    layers[faces<2496]='crown'
    layers[(faces>=2400)&(faces<2448)]='underside'
    band=(faces-2496)//140
    layers[(band>=0)&(band<15)]='under'
    layers[(band>=3)&(band<=8)]='cuff'
    layers[(band>=1)&(band<=2)]='seam'
    return out,ix[out[:,1].astype(int)],mats,layers,R

def report(name, folder, proposal=False):
    row=FIT['hero_krill']['mo'] if name=='hero_mo' else FIT[name]
    a,mi,mats,layer,_=audit(name,folder,row if proposal else None,quality=1)
    observations=[]
    for m in np.unique(mi):
        for label in ('crown','cuff','pom','seam'):
            idx=(layer==label)&(mi==m)
            if not idx.any():
                continue
            exposed=idx & (a[:,6]>0)
            visible=a[exposed,5].sum()
            coords=a[exposed,2:5] if visible else a[idx,2:5]
            observations.append(dict(
                material=mats[m],region=label,
                total=round(float(a[idx,5].sum()),4),
                exposed=round(float(visible),4),
                min=coords.min(0).round(3).tolist(),
                max=coords.max(0).round(3).tolist()))
    return observations


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path, help='Whole GLB export of the VPK')
    cli.add_argument('names', nargs='*', help='Hero or form keys, or hero_mo')
    cli.add_argument('--proposal', action='store_true', help='Fit from source against the supplied GLBs')
    cli.add_argument('--cache',type=Path,default=BASE,help='Directory containing the two original ZIPs')
    cli.add_argument('--utility',type=Path,default=UTILITY,help='Original utility v2 ZIP')
    args=cli.parse_args()
    UTILITY=args.utility
    BASE=args.cache
    scan=compile_probe()
    result={}
    for name in (args.names or [*FIT,'hero_mo']):
        result[name]=report(name,args.folder,args.proposal)
    print(json.dumps(result,indent=2))
