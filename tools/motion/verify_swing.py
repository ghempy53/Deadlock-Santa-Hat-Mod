"""Offline cap-tip stress test. Compare the packed PHYS pivot, rod and goal radius
with the skinned pom and estimate clearance across the entire idealized spherical
swing. The body is fixed at its bind pose. This does not model engine relaxation,
other parts of the cloth, animated hair, or moving equipment.
"""
from pathlib import Path
import argparse
import binascii
import json
import math
import struct
import sys

import numpy as np
import ctypes as ct
from functools import lru_cache
import concurrent.futures
import os

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'source'))
import rigid
import kvread
import s2
import skin
import drape
import placement
import hat

def check(ok, message):
    if not ok:
        raise ValueError(message)

class Models:
    """Read only version 1 single-file VPK entries, leaving the directory intact."""
    def __init__(self,path):
        self.path=path
        self.directory={}
        with path.open('rb') as fp:
            magic,version,size=struct.unpack('<III',fp.read(12))
            check(magic==0x55aa1234 and version==1 and 0<size<16777216,'Expected project VPK')
            data=fp.read(size)
        pos=0
        def key():
            nonlocal pos
            start=pos; pos=data.index(b'\0',pos)+1
            return data[start:pos-1].decode('utf-8')
        while (ext:=key()):
            while (folder:=key()):
                while (stem:=key()):
                    crc,pre,idx,off,n,end=struct.unpack_from('<IHHIIH',data,pos)
                    check((pre,idx,end)==(0,32767,65535),'Unexpected VPK chunk')
                    check(n<=128*1024**2,'Oversized model')
                    self.directory[f'{folder}/{stem}.{ext}']=(size+12+off,n,crc)
                    pos+=18
    def read(self,path):
        off,n,crc=self.directory[path]
        with self.path.open('rb') as f:
            f.seek(off); data=f.read(n)
        check(len(data)==n and binascii.crc32(data)==crc,'Resource checksum mismatch')
        return data

def geometry(file):
    data=file.read_bytes()
    magic,v,length,size,kind=struct.unpack_from('<4sIII4s',data)
    check((magic,v,length,kind)==(b'glTF',2,len(data),b'JSON'),'Expected whole GLB')
    doc=json.loads(data[20:20+size])
    def get(i):
        a=doc['accessors'][i]
        b=doc['bufferViews'][a['bufferView']]
        dtype=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        width={'VEC3':3,'SCALAR':1,'VEC4':4}[a['type']]
        offset=28+size+a.get('byteOffset',0)+b.get('byteOffset',0)
        return np.ndarray((a['count'],width),dtype,buffer=data,offset=offset,
                          strides=(b.get('byteStride',width*dtype.itemsize),dtype.itemsize))
    triangles={}; hats={}
    for n in doc['nodes']:
        if 'mesh' not in n:continue
        name=n['name'].split('.',1)[1]
        check(name not in triangles and name not in hats, 'Duplicate visible mesh '+name)
        frames=[]
        for p in doc['meshes'][n['mesh']]['primitives']:
            attrs=p['attributes']
            xyz=get(attrs['POSITION'])[:,[2,0,1]].astype(float)/.0254
            if name.startswith('santahats_cap'):
                hats[name]=xyz
            elif not name.startswith('santahats_'):
                # Exclude collapsed headwear triangles from the distance bound.
                ix=get(p['indices']).reshape(-1,3)
                frames.append(xyz[ix[(ix[:,0]!=ix[:,1]) & (ix[:,1]!=ix[:,2]) & (ix[:,0]!=ix[:,2])]])
        if frames:triangles[name]=np.concatenate(frames)
    return triangles,hats

def squared(v):
    return np.sum(v*v,axis=-1)

def distance2(points,axis,length,travel):
    """Exact squared point-to-spherical-cap distance relative to a fixed pivot."""
    ca=1.-.5*(travel/length)**2
    sa=math.sqrt(1.-ca*ca)
    axial=points@axis
    r2=squared(points); d=np.sqrt(r2)
    radial=np.sqrt(np.maximum(0.,r2-axial*axial))
    return np.where(axial>=ca*d,(d-length)**2,
                    (axial-ca*length)**2+(radial-sa*length)**2)

def bound(triangles,pivot,tip,travel,eps=.003):
    """Enclose the global minimum distance using barycentric subdivision.
    For any center q on the cap, the squared distance from q to a triangle point
    is the interpolation of squared vertex distances minus barycentric variance.
    The variance is at most longest_edge_squared / 3. This holds for every q.
    """
    axis=tip-pivot
    length=np.linalg.norm(axis); axis/=length
    ids=np.arange(len(triangles))
    tri=triangles-pivot
    upper=float('inf')
    for depth in range(24):
        d2=distance2(tri,axis,length,travel).min(1)
        j=np.argmin(d2)
        if d2[j]<upper:
            upper=d2[j]; i=ids[j]
        longest=np.max(squared(tri-tri[:,[1,2,0]]),axis=1)
        lower=np.maximum(d2-longest/3,0)
        keep=lower<max(0,math.sqrt(upper)-eps)**2
        if not np.any(keep):
            return max(0.,math.sqrt(upper)-eps),math.sqrt(upper),int(i)
        ids=np.tile(ids[keep],4)
        a,b,c=tri[keep].transpose(1,0,2)
        ab,bc,ca=.5*(a+b),.5*(b+c),.5*(c+a)
        tri=np.array([[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]).transpose(0,2,1,3).reshape(-1,3,3)
    raise RuntimeError('Subdivision failed to converge')

def targets(groups,default,key,suffix):
    """Main body plus all exported head choices in the same bind pose."""
    allowed={name for name,mask in groups.items() if mask&default}
    allowed|={n for n in groups if 'head' in n or n.endswith('_hero_picker')}
    if key=='hero_punkgoat': allowed={n for n in allowed if not 'jitter' in n}
    if key=='hero_nano': allowed.add('shadow_form')
    if suffix=='_carry': allowed.add('turret_carry')
    if suffix=='_owl': allowed.add('owl_bodygroup')
    if suffix=='_inflated': allowed={'inflated'}
    if suffix=='_mouse': allowed={'ratking_minion2_model'}
    return sorted(allowed)

def mechanism(fe,suffix):
    bend='santahats_bend'+suffix
    a,b=[fe['m_CtrlName'].index(k) for k in (bend,'$cc'+bend+'_Ctr')]
    pivot,tip=[np.array(fe['m_InitPose'][i][:3],float) for i in (a,b)]
    rod,=[r for r in fe['m_Rods'] if r['nNode']==[a,b]]
    goal,=[r for r in fe['m_AnimStrayRadii'] if r['nNode']==[b,b]]
    length=np.linalg.norm(tip-pivot)
    check(abs(rod['flMinDist']-length)<.0001 and abs(rod['flMaxDist']-length)<.0001,'Rod length mismatch')
    check(0<goal['flMaxDist']<=.40001*length and a<fe['m_nStaticNodes']<=b,'Pin or endpoint mismatch')
    check(abs(fe['m_NodeInvMasses'][b]*8.*length-1.)<.0001,'Inverse mass mismatch')
    return pivot,tip,goal['flMaxDist'],dict(**fe['m_NodeIntegrator'][b],goalRelaxation=goal['flRelaxationFactor'])

lib=ct.CDLL(os.environ['SWING_LIBRARY'])
ptr=ct.c_void_p
lib.create.argtypes=[ptr,ct.c_int]
lib.create.restype=ptr
lib.destroy.argtypes=[ptr];lib.destroy.restype=None
lib.hit.argtypes=[ptr,ptr,ptr,ct.c_int,ptr]
lib.hit.restype=None

class Tree:
    def __init__(self,tri):
        mesh=np.ascontiguousarray(tri,dtype=np.float64)
        check(mesh.ndim==3 and mesh.shape[1:]==(3,3),'Bad triangle array')
        self.n=len(mesh)
        self.obj=lib.create(mesh.ctypes.data,len(mesh))
    def __del__(self):
        if hasattr(self, 'obj'):
            lib.destroy(self.obj)
    def hit(self,pos,idx):
        p=np.ascontiguousarray(pos,dtype=np.float64)
        i=np.ascontiguousarray(idx,dtype=np.int32)
        check(p.shape[1:]==(3,) and i.shape[1:]==(3,) and i.min()>=0 and i.max()<len(p),'Bad triangle indices')
        out=np.full(len(i),-1,dtype=np.int32)
        lib.hit(self.obj,p.ctypes.data,i.ctypes.data,len(i),out.ctypes.data)
        return out

def rotation(pivot,tip,travel,angle):
    arm=tip-pivot
    length=np.linalg.norm(arm)
    u=arm/length
    down=np.array([0.,0.,-1.])
    if abs(u[2])>.999:
        down=np.array([0.,-1.,0.])
    n=np.cross(u,down)
    n/=np.linalg.norm(n)
    v=np.cross(n,u)*np.cos(angle)+n*np.sin(angle)
    c=1.-.5*(travel/length)**2
    s=np.sqrt(1.-c*c)
    return np.eye(3)+(c-1.)*(np.outer(u,u)+np.outer(v,v))+s*(np.outer(v,u)-np.outer(u,v))

lib.refit.argtypes=[ptr,ptr,ptr]; lib.refit.restype=None
lib.knot.argtypes=[ptr,ptr,ct.c_int]; lib.knot.restype=None

def knot(tree):
    out=np.zeros(33,np.int32)
    lib.knot(tree.obj,out.ctypes.data,16)
    return int(out[0]),out[1:].reshape(-1,2)[:out[0]].tolist()

def refit(tree,p,indices):
    p=np.ascontiguousarray(p,dtype=np.float64)
    i=np.ascontiguousarray(indices,dtype=np.int32)
    check(p.shape[1:]==(3,) and i.shape==(tree.n,3) and i.min()>=0 and i.max()<len(p),'Refit topology mismatch')
    lib.refit(tree.obj,p.ctypes.data,i.ctypes.data)

@lru_cache(16)
def template(profile):
    v,t=hat.mesh(profile)
    weights=np.round(255*np.array(hat.weights(profile)))[:,None]/255
    idx=np.array(t,np.int32)[:,:3]
    crown,band,pom=hat._parts(profile)
    split=len(crown.faces);end=split+len(band.faces)
    return v,t,idx[:split],idx[split:end],idx[end:],weights

def inspect(f,body=None,n=12,steps=(0.,.55,1.),actual=None):
    v,t,crown,band,pom,weights=template(f['profile'])
    if actual is None:
        a=np.array(drape.apply(v,t,f))
        pos=a[:,:3]
        pivot,tip=map(np.asarray,placement.anchor_points(a,t,f))
        travel=0. if f.get('rigid') else min(f.get('travel',4.),.4*np.linalg.norm(tip-pivot))
    else:
        pos,pivot,tip,travel=actual
    check(pos.shape==(len(v),3) and np.all(np.isfinite(pos)),'Bad hat vertices')
    if body is not None:
        # Bound every displaced vertex, including the outer tuft. Minimal
        # rotation through angle a gives chord length 2*r*sin(a/2).
        margin=weights*travel*np.linalg.norm(pos-pivot,axis=1)[:,None]/np.linalg.norm(tip-pivot)
        low=(pos-margin).min(0)
        high=(pos+margin).max(0)
        keep=((body.max(1)>=low)&(body.min(1)<=high)).all(1)
        bodytree=Tree(body[keep])
    rim=Tree(pos[band]); tuft=Tree(pos[pom]); cloth=Tree(pos[crown])
    result={'rest':{},'motion':{},'hits':{},'samples':0}
    rest=result['rest']
    motion=result['motion']
    high=weights[crown,0].max(axis=1)>.01
    upper=weights[crown,0].min(axis=1)>.55
    sewn=weights[crown,0].min(axis=1)>.94
    stationary=~high
    for key,tree in zip(('self_crown','self_cuff','self_pom'),(cloth,rim,tuft)):
        rest[key],examples=knot(tree)
        if examples:result[key+'_example']=examples[0]
    for scale in ([0] if travel==0 else steps):
        for j in range(n if scale else 1):
            frame={}
            Q=rotation(pivot,tip,travel*scale,math.tau*j/n)
            p=pos+weights*((pos-pivot)@(Q-np.eye(3)).T)
            if scale:
                refit(cloth,p,crown)
                refit(tuft,p,pom)
                count,examples=knot(cloth)
                frame['self_crown']=count
                if count:result['self_crown_example']=examples[0]
            c=rim.hit(p,crown)>=0
            u=tuft.hit(p,crown)>=0
            frame['cuff_free_fold']=int((c&high).sum())
            frame['pom_crown']=int((u&~sewn).sum())
            frame['pom_cuff']=int((rim.hit(p,pom)>=0).sum())
            if not scale:
                frame['sewn_cuff']=int((c&stationary).sum())
                frame['sewn_pom']=int((u&sewn).sum())
            if body is not None:
                target=bodytree.hit(p,crown)>=0
                frame['body_fold']=int((target&upper).sum())
                frame['body_mid']=int((target&high&~upper).sum())
                frame['body_pom']=int((bodytree.hit(p,pom)>=0).sum())
                if not scale:
                    frame['body_base']=int((target&stationary).sum())
                    frame['body_cuff']=int((bodytree.hit(p,band)>=0).sum())
            if not scale:rest.update(frame)
            else:
                result['samples']+=1
                for key,value in frame.items():
                    motion[key]=max(motion.get(key,0),value)
                    if value:
                        result['hits'][key]=result['hits'].get(key,0)+1
                        if key not in result:result[key]=[scale,j]
    return result

def brief(res):
    ignore={'body_cuff','body_base','sewn_cuff','sewn_pom'}
    def view(group):
        return ','.join(k+'='+str(v) for k,v in group.items() if k not in ignore and v) or 'clear'
    return 'rest '+view(res['rest'])+' | motion '+view(res['hits'])+' / '+str(res['samples'])


def variants(key,meta,ctrl,menu):
    if not menu:
        yield '',None,False
        return
    # Only independently switch heads or body groups actually named by this pin.
    # A live game may display other combinations or apply procedural motion.
    options={
        'hero_bookworm':['facedef'],
        'hero_chessmaster':['heropicker_head'],
        'hero_doorman':['head_ui_confident'],
        'hero_drifter':['head_title'],
        'hero_familiar':['head_ui','sleeping'],
        'hero_inferno':['flame_hair_on'],
        'hero_nano':['shadow_form'],
        'hero_fencer':['smug','smug_reduced','cocky'],
        'hero_necro':['grim'],
        'hero_nurse':['facedef'],
        'hero_priest':['head_ui_gritty','head_ui_psycho'],
        'hero_vampirebat':['head_ui'],
        'hero_wraith':['wraith_model_hero_picker'],
    }
    masks=meta['m_refMeshGroupMasks']
    groups=meta['m_meshGroups']
    default=meta['m_nDefaultMeshGroupMask']
    cap,=[masks[i] for i,m in enumerate(ctrl['embedded_meshes']) if m['m_Name']==skin.NAME]
    for option in options.get(key,[]):
        i,=[j for j,s in enumerate(groups) if s.endswith('#&'+option)]
        family=groups[i].split('_@')[0]+'_@'
        mask=default & ~sum(1<<j for j,s in enumerate(groups) if s.startswith(family))
        mask|=1<<i
        check(mask & cap,'Santa hat is missing in '+key+' / '+option)
        exported=any((1<<i)&masks[j] and meta['m_refLODGroupMasks'][j]&1
                     for j,m in enumerate(ctrl['embedded_meshes']) if not m['m_Name'].startswith('santahats_'))
        # Some advertised groups (e.g. Paige's facedef on client 6913)
        # have no mesh in the export. Do not count those as stress tests.
        yield '/'+option,mask,exported

def check_skin(content,ctrl,fit,suffix,p):
    """Confirm the tested positions and weights match the archived draw."""
    mesh,=[m for m in ctrl['embedded_meshes'] if m['m_Name']==skin.NAME+suffix]
    tag,stream=content[mesh['m_vertexBuffers'][0]['m_nBlockIndex']]
    check(tag=='MVTX','Expected a vertex block')
    fixed=fit.get('rigid')
    packed=rigid.RIGID if fixed else rigid.SKINNED
    data=np.array(list(packed.iter_unpack(stream)))
    check(np.max(np.abs(data[:,:3]-p))<.0001,'Unexpected GLB position')
    if not fixed:
        expected=template(fit['profile'])[-1][:,0]
        actual=((data[:,-8:-4]==1)*data[:,-4:]).sum(axis=1)
        check(np.max(np.abs(actual-expected*255))<1.e-5,'Unexpected blend weights')
    tag,stream=content[mesh['m_indexBuffers'][0]['m_nBlockIndex']]
    check(tag=='MIDX','Expected index block')
    check(np.array_equal(np.frombuffer(stream,'<u2').reshape(-1,3),
            np.array(template(fit['profile'])[1])[:,:3]),'Unexpected topology')

def worker(job):
    vpk,folder,key,row,n,steps,proposal,menu=job
    path=row['path']
    content=list(s2.blocks(vpk.read(path)))
    blocks=dict(content)
    meta=kvread.loads(blocks['DATA']);ctrl=kvread.loads(blocks['CTRL'])
    groups={m['m_Name']:mask for m,mask,lod in zip(ctrl['embedded_meshes'],meta['m_refMeshGroupMasks'],
               meta['m_refLODGroupMasks']) if lod&1 and not m['m_Name'].startswith('santahats_')}
    geo,hats=geometry((folder/path).with_suffix('.glb'))
    check(set(groups)==set(geo),'Unexpected GLB meshes for '+key)
    data={}
    for suffix,f in skin.placements(row):
        if menu and suffix:continue
        profile=f['profile']
        size=len(hat._pom(profile).points)
        solver=None
        fixed=f.get('rigid')
        if proposal or fixed:
            raw,idx=hat.mesh(profile)
            fitted=np.array(drape.apply(raw,idx,f))
            pivot,tip=map(np.asarray,placement.anchor_points(fitted,idx,f))
            travel=0. if fixed else min(f.get('travel',4.),.4*np.linalg.norm(tip-pivot))
            p=fitted[:,:3]
        else:
            fe=kvread.loads(blocks['PHYS'])['m_pFeModel']
            pivot,tip,travel,solver=mechanism(fe,suffix)
            p=hats[skin.NAME+suffix]
            center=(p[-size:].max(0)+p[-size:].min(0))*.5
            check(np.linalg.norm(center-tip)<.0001,'GLB and PHYS disagree')
        if not proposal:
            check_skin(content,ctrl,f,suffix,p)
            if fixed:
                check(np.abs(hats[skin.NAME+suffix]-p).max()<.0001,'Unexpected rigid attachment')
        length=np.linalg.norm(tip-pivot)
        radius=np.linalg.norm(p[-size:]-tip,axis=1).max()
        for variant,mask,exported in variants(key,meta,ctrl,menu):
            if menu and not exported:
                data[key+variant]=dict(active_mask=mask,exported_variant=False)
                continue
            if mask is None:
                labels=targets(groups,meta['m_nDefaultMeshGroupMask'],key,suffix)
            else:
                labels=sorted(name for name,bits in groups.items() if mask&bits)
            ends=np.cumsum([len(geo[label]) for label in labels])
            tri=np.concatenate([geo[label] for label in labels])
            # Any potentially closer surface must lie within the rest vertex
            # upper bound plus maximum displacement around the rest point.
            padding=squared(tri-tip).min()**.5+travel+.1
            near=~np.any((tri.min(1)>tip+padding)|(tri.max(1)<tip-padding),axis=1)
            idx=np.flatnonzero(near)
            def margin(amount):
                a,b,i=bound(tri[idx],pivot,tip,amount)
                return a-radius,labels[np.searchsorted(ends,idx[i],side='right')]
            full,closest=margin(travel)
            rest=margin(0.)[0]
            info=inspect(f,tri,n,steps,(p,pivot,tip,travel))
            info.update(length=length,radius=radius,travel=travel,angle=math.degrees(2*math.asin(travel/(2*length))),
                        rest_gap=rest,sweep_gap=full,closest=closest,solver=solver,labels=labels)
            if mask is not None:
                info.update(active_mask=mask,exported_variant=exported)
            data[key+suffix+variant]=info
    return data

def self_check():
    """Check the analytical bound, a mesh crossing, and a sewn seam."""
    p=np.array([0.,0.,0.])
    q=np.array([10.,0.,0.])
    tri=np.array([[[12.,-3.,-2.],[12.,3.,-2.],[12.,0.,3.]]])
    lo,hi,_=bound(tri,p,q,3.)
    check(lo<=2.000001 and hi>=1.999999 and hi-lo<.00301,'Bad swing bound')
    rot=rotation(p,q,3.,.67)
    check(abs(np.linalg.norm(rot@q-q)-3.)<1.e-8,'Bad rotation')
    crossed=np.concatenate([tri,np.array([[[11.,0.,0.],[14.,0.,0.],[14.,1.,1.]]])])
    check(knot(Tree(crossed))[0]==1,'Missed synthetic crossing')
    sewn=np.concatenate([tri,np.array([[[12.,-3.,-2.],[12.,3.,-2.],[12.,0.,-3.]]])])
    check(knot(Tree(sewn))[0]==0,'Sewn triangles reported as tangled')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('vpk',type=Path)
    ap.add_argument('folder',type=Path)
    ap.add_argument('fits',type=Path)
    ap.add_argument('--out',type=Path)
    ap.add_argument('--jobs',type=int,default=3)
    ap.add_argument('--count',type=int,default=24)
    ap.add_argument('--steps',type=float,nargs='+',default=[0.,.5,.75,1.])
    ap.add_argument('--select',nargs='+')
    ap.add_argument('--proposal',action='store_true',help='Compare proposed generated hats against the archived bodies')
    ap.add_argument('--menu',action='store_true',help='Check available hero-select and alternate head groups separately')
    args=ap.parse_args()
    self_check()
    check(args.count>0 and args.steps[0]==0. and all(0.<=s<=1. for s in args.steps),'Invalid sample range')
    fits=json.loads(args.fits.read_text());fits.update(json.loads(args.fits.with_name('forms.json').read_text()))
    fits.update(json.loads(args.fits.with_name('utility.json').read_text()))
    models=Models(args.vpk)
    jobs=[(models,args.folder,k,row,args.count,args.steps,args.proposal,args.menu)
          for k,row in sorted(fits.items()) if not args.select or k in args.select]
    results={}
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.jobs) as ex:
        for rows in ex.map(worker,jobs):
            for label,info in rows.items():
                if not info.get('exported_variant',True):
                    print(label,'skipped, no exported mesh')
                    continue
                print(f"{label:<25} gap {info['rest_gap']:5.2f} → {info['sweep_gap']:5.2f}   {brief(info)}",flush=True)
                results[label]=info
    check(results, 'No matching entries')
    if args.out:
        with args.out.open('w') as output:
            json.dump(results,output,indent=2,allow_nan=False)
            output.write('\n')
    print(len(results),'fits,',sum(x['samples'] for x in results.values()),'moving poses,',
          sum(any(x['rest'][k] for k in ('self_crown','self_cuff','self_pom')) for x in results.values()),
          'rest self-intersections,',sum(bool(x['hits'].get('self_crown')) for x in results.values()),
          'fits with a folded crown crossing itself.')
