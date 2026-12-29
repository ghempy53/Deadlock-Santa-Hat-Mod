"""Hide Wraith's old fedora with alternate draw indices on the reviewed model.

The native model combines the fedora and clothing. Keep every source block
except CTRL intact, including the original compressed index buffers. Only
the body mesh's hat decorations and disconnected fedora surfaces get
zero-area triangles in the alternate streams. Hand cards are separate.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import unpack_from
import subprocess
import tempfile

import numpy as np
import kvread
import s2
import skin

PATH = 'models/heroes_wip/wraith/wraith.vmdl_c'
STOCK = '457463137295e596d862dfb7e07124c911d5fc4ad635dcb9328e97ba174050fb'
# Triangle counts for the hat cards and feathered fedora at each detail level.
LEVELS = {
    'wraith_model': (512, 4196),
    'wraith_model_lod1': (302, 4188),
    'wraith_model_lod2': (39, 1503),
}

# An exporter that reorders vertices or flips winding must stop the build
# before any glTF indices can be bound to the unchanged game vertices.
CLOTHES = {
    'wraith_model': '0db6964e9f1f959804b6f77b3802dba8d66361eacea5f3e720ad54a7887197a2',
    'wraith_model_lod1': 'e17d0e1ce51ff6333727f823d3b1a8e9d0afc862a723af3c7fea113e28bac07a',
    'wraith_model_lod2': '25a46272cde84b95ef00bcb954f1ab1f58c5928d5315f30355ea29918cdf26bf',
}


def require(ok, why):
    if not ok:
        raise ValueError('Wraith headwear: '+why)


def export(blocks, names=LEVELS):
    """Have Source 2 Viewer decode meshoptimizer data at the requested levels."""
    temp = list(blocks)
    i, = [j for j,(tag,_) in enumerate(temp) if tag=='DATA']
    data = kvread.loads(temp[i][1])
    masks = data['m_refLODGroupMasks']
    for j in range(len(masks)):
        masks[j] |= 1
    temp[i] = ('DATA',skin.compress(data))
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder)/'wraith.vmdl_c'
        dst = src.with_suffix('.glb')
        src.write_bytes(s2.resource(1,temp))
        subprocess.run([os.environ.get('S2V','Source2Viewer-CLI'),'-i',src,'-o',dst,
                        '--gltf_export_format','glb','--gltf_mesh_list',','.join(names)],
                       check=True,stdout=subprocess.DEVNULL)
        blob = dst.read_bytes()
    size = unpack_from('<I',blob,12)[0]
    glb = json.loads(blob[20:20+size])

    def array(i):
        a = glb['accessors'][i]
        v = glb['bufferViews'][a['bufferView']]
        dtype = np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']])
        width = {'SCALAR':1,'VEC3':3}[a['type']]
        start = 28 + size + a.get('byteOffset',0) + v.get('byteOffset',0)
        return np.ndarray((a['count'],width), dtype=dtype, buffer=blob, offset=start,
                          strides=(v.get('byteStride',dtype.itemsize*width),dtype.itemsize))

    levels = {}
    for mesh in glb['meshes']:
        name = mesh['name'].split('.')[-1]
        require(name not in levels, 'duplicate mesh')
        levels[name] = [(array(p['attributes']['POSITION'])[:,[2,0,1]]/.0254,
                         array(p['indices']).reshape(-1,3)) for p in mesh['primitives']]
    require(set(levels)==set(names), 'incomplete detail levels')
    return levels


def islands(xyz, triangles):
    """Select whole clothing islands, never clip triangles at a height plane."""
    # Weld coincident positions for connectivity only, including UV seams.
    _, weld = np.unique(np.round(xyz,4),axis=0,return_inverse=True)
    ids = weld.ravel()[triangles]
    parent = np.arange(len(xyz))
    while True:
        prev = parent
        parent = prev.copy()
        np.minimum.at(parent, ids, prev[ids].min(axis=1)[:,None])
        parent = parent[parent]
        if np.array_equal(prev,parent):
            break
    return parent[ids[:,0]]


def hat_surfaces(xyz, triangles):
    labels = islands(xyz, triangles)
    low = np.full(len(xyz),np.inf)
    np.minimum.at(low,labels,xyz[triangles,2].min(axis=1))
    # The hat's lowest point is 86.86. The next island starts below 80.
    return low[labels] > 86.5


def alternate(indices, hidden):
    # Preserve draw lengths and the order of every unaffected triangle.
    result = indices.astype('<u2',copy=True)
    result[hidden] = 0
    return result.tobytes()


def prepare(source):
    require(sha256(source).hexdigest()==STOCK, 'unreviewed source')
    blocks = list(s2.blocks(source))
    levels = export(blocks)
    ci, = [j for j,(tag,_) in enumerate(blocks) if tag=='CTRL']
    ctrl = kvread.loads(blocks[ci][1])
    for mesh in ctrl['embedded_meshes']:
        name = mesh['m_Name']
        if name not in LEVELS:
            continue
        draws = levels.pop(name)
        tag,raw = blocks[mesh['m_nDataBlock']]
        require(tag=='MDAT', 'missing mesh data')
        scene, = kvread.loads(raw)['m_sceneObjects']
        calls = scene['m_drawCalls']
        require(len(calls)==len(draws)==4 and not scene['m_meshlets'] and
                not scene['m_rtProxyDrawCalls'], 'unexpected draw layout')
        for j,material in ((2,'wraith_cards'),(3,'wraith_clothes')):
            call = calls[j]
            stream = mesh['m_indexBuffers'][j]
            xyz, ix = draws[j]
            require(Path(call['m_material']).stem==material and
                    call['m_indexBuffer']==dict(m_hBuffer=j,m_nBindOffsetBytes=0) and
                    call['m_nBaseVertex']==call['m_nStartIndex']==0 and
                    call['m_nIndexCount']==stream['m_nElementCount']==ix.size and
                    call['m_nVertexCount']==len(xyz) and ix.size and ix.max()<len(xyz)<=65536 and
                    stream['m_nElementSizeInBytes']==2 and stream['m_bMeshoptCompressed'] and
                    blocks[stream['m_nBlockIndex']][0]=='MIDX', 'unexpected stream '+name)
            if j==2:
                require(xyz[:,2].min()>92., 'unexpected body cards')
                hidden = np.ones(len(ix),dtype=bool)
            else:
                hidden = hat_surfaces(xyz,ix)
            require(hidden.sum()==LEVELS[name][j-2], 'review selection for '+name)
            replacement = alternate(ix,hidden)
            if j==3:
                require(sha256(replacement).hexdigest()==CLOTHES[name],
                        'unexpected clothing indices for '+name)
            stream.update(m_nBlockIndex=len(blocks),m_bMeshoptCompressed=False)
            blocks.append(('MIDX',replacement))
    require(not levels, 'missing body mesh')
    blocks[ci] = ('CTRL',skin.compress(ctrl))
    return s2.resource(unpack_from('<H',source,6)[0],blocks)
