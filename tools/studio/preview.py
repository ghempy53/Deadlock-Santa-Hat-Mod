"""Static Santa Hats utility contact sheet from a complete Source 2 Viewer GLB export."""
from pathlib import Path
import argparse, ctypes as ct, json, math, os, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def program():
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / 'draw.dylib'
        flags = ['clang', '-O3','-dynamiclib']
        if os.getenv('SDKROOT'):
            flags.extend(['-isysroot',os.environ['SDKROOT']])
        subprocess.run(flags+[str(Path(__file__).with_name('shade.c')),'-o',str(dst)],check=True)
        lib = ct.CDLL(str(dst)).draw
        lib.argtypes=[ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_void_p]
        lib.restype=None
    return lib

def glb(p):
    data=Path(p).read_bytes();L=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+L])
    def buf(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']]);num={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        x=np.ndarray((a['count'],num),dtype=dt,buffer=data,offset=28+L+a.get('byteOffset',0)+v.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*num),dt.itemsize))
        return x/np.iinfo(dt).max if a.get('normalized',False) else x
    return g,buf

def render(v,t,cam,focus,span,size=400,raw=False):
    az,el=np.radians(cam);c,s=np.cos,np.sin
    A=np.array([[-s(az),c(az),0],[c(az)*s(el),s(az)*s(el),-c(el)],[c(az)*c(el),s(az)*c(el),s(el)]])
    xyz=(v[:,:3]-focus)@A.T*(size/span)+[size/2,size/2,0]
    pts=np.ascontiguousarray(np.hstack([xyz,v[:,3:6]@A.T,v[:,6:]]),dtype=np.float32)
    ts=np.ascontiguousarray(t,dtype=np.int32)
    dst=np.zeros((size,size,3),np.uint8);z=np.zeros((size,size),np.float32);ids=np.zeros((size,size),np.uint8)
    lib(size,pts.ctypes.data,ts.ctypes.data,len(ts),dst.ctypes.data,z.ctypes.data,ids.ctypes.data)
    return (dst,z,ids) if raw else dst

def font(size=18,face='Arial Bold'):return ImageFont.truetype('/System/Library/Fonts/Supplemental/'+face+'.ttf',size)


# Body view, frontal, profile, rear. Camera zero points along model X.
views={
    'turret': ('Deployed turret','McGinnis',(-49,23),((-5,7),(-81,9),(176,14)), [17,0,62],31),
    'nibbler': ('Nibbler','Rat King',(-49,30),((4,12),(-72,17),(-174,42)), [6.63,0,1.05],8.05),
    'rabbit': ('Rabbit','Sinclair',(-39,11),((-6,10),(-77,8),(135,35)), [4,0,63],45),
    'assistant': ('Spectral Assistant','Sinclair',(24,7),((-6,10),(75,8),(-170,19)),[0,1,84],36),
}

def mesh(path,profile):
    doc,read=glb(path)
    vertices=[]; faces=[]; hats=0; offset=0
    for mesh in doc['meshes']:
        if mesh['name'].endswith('.turret_range_markers'):
            # Inactive alternate range geometry in the placement preview.
            continue
        ishat=mesh['name'].endswith('.santahats_cap')
        for part in mesh['primitives']:
            a=part['attributes']
            pos=read(a['POSITION'])[:,[2,0,1]]/.0254
            nor=read(a['NORMAL'])[:,[2,0,1]]
            ix=read(part['indices']).astype(np.int32).reshape(-1,3)
            if ix.min()<0 or ix.max()>=len(pos):raise ValueError('Invalid triangle index')
            if ishat:
                hats+=1
                src,fs=hat.mesh(profile)
                if len(src)!=len(pos) or len(fs)!=len(ix):raise ValueError('Unexpected cap model')
                # Use only color references from the hat palette. Positions,
                # normals and triangles come directly from the exported mesh.
                attrs=np.hstack([255*np.array(src)[:,8:],np.full((len(src),1),2)])
            else:
                attrs=np.tile([157,174,179,1],(len(pos),1))
            vertices.append(np.hstack([pos,nor,attrs]))
            faces.append(ix+offset)
            offset+=len(pos)
    if hats!=1:raise ValueError('Expected one hat mesh in '+str(path))
    return np.vstack(vertices),np.vstack(faces)

def fit_frame(v,cam):
    az,el=np.radians(cam)
    u=np.array([-np.sin(az),np.cos(az),0.])
    w=np.array([np.cos(az)*np.sin(el),np.sin(az)*np.sin(el),-np.cos(el)])
    p=v[:,:3]@np.stack([u,w]).T
    center=(p.max(0)+p.min(0))*.5
    return u*center[0]+w*center[1],np.ptp(p,axis=0).max()*1.12

def shot(v,t,cam,focus,span,size):
    return Image.fromarray(render(v,t,cam,focus,span,size*2)).resize((size,size),Image.Resampling.LANCZOS)

def sheet(src,folder,output):
    fits=json.loads((src/'utility.json').read_text())
    im=Image.new('RGB',(1780,2180),'#0d171b')
    pen=ImageDraw.Draw(im)
    gold='#efc28c'; cream='#f5ecda'; muted='#abc0c4'
    pen.rectangle((31,33,37,112),fill='#cf383b')
    pen.text((60,24),'Santa Hats   /   Utility fits',fill=cream,font=font(43,'Georgia'))
    pen.text((60,87),'Deployed models and ability forms    •    Geometry from the packaged VPK    •    Studio shading',fill=muted,font=font(22,'Arial'))
    pen.text((1745,52),'DEADLOCK     /     V6',font=font(22),fill=gold,anchor='rm')
    for i,(key,(label,owner,cam,others,center,span)) in enumerate(views.items()):
        f=fits['utility_'+key]
        path=folder/Path(f['path']).with_suffix('.glb')
        v,t=mesh(path,f['profile'])
        y=143+i*498
        pen.line((32,y,1748,y),fill='#405257',width=1)
        pen.text((33,y+15),str(i+1).zfill(2),fill=gold,font=font(23))
        pen.text((83,y+7),label,fill=cream,font=font(31,'Georgia'))
        pen.text((1744,y+27),owner.upper(),fill=gold,font=font(19),anchor='rm')
        for col,angle in enumerate([cam,*others]):
            pt,scope=fit_frame(v,cam) if col==0 else (center,span)
            im.paste(shot(v,t,angle,pt,scope,420),(32+col*432,y+55))
    pen.text((33,2135),'Full model    /    Front    /    Profile    /    Rear angle',font=font(21,'Arial'),fill=muted)
    pen.text((1745,2147),'Static poses without game shaders',font=font(21,'Arial'),fill=muted,anchor='rm')
    im.save(output)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('glb_folder',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    sys.path.insert(0,str(args.source.resolve()))
    import hat
    lib=program()
    sheet(args.source,args.glb_folder,args.output)
