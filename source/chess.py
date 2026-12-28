"""Tiny rigid caps on Solomon's 32 existing board joints and three held pieces."""
from functools import lru_cache
import math
import struct

import hat
import kvread
import model
import placement
import rigid
import s2
import skin

BOARD = tuple(f+r for r in '1278' for f in 'abcdefgh')
GROUPS = (
    ('santahats_board', 64, BOARD),
    ('santahats_held_n', 2, ('extra_n',)),
    ('santahats_held_b', 4, ('extra_b',)),
    ('santahats_held_q', 8, ('extra_q',)),
)
_PATH = 'models/heroes_wip/chessmaster/chessmaster.vmdl'
_FILE = 'rnbqkbnr'
# Board positions come from the physical models, slightly offset from the
# joints that move them. The folded board animates each piece independently.
_BACK = (7.508, 5.355, 3.237, 1.097, -.976, -3.105, -5.171, -7.473)
_FRONT = (7.455, 5.304, 3.153, 1.141, -.948, -3.067, -5.227, -7.473)
# x, cuff base z, radius x/y, height, pitch, yaw, roll, in the white rank.
_FITS = {
    'r': (-7.409, 7.698, .854, .868, .820, 1., -22., 1.),
    'n': (-7.537, 7.833, .657, .647, .721, 6., -25., -4.),
    'b': (-7.412, 8.040, .509, .520, .630, -3., -14., 6.),
    'q': (-7.408, 8.792, .856, .847, .844, -1., -26., 2.),
    'k': (-7.410, 9.340, .674, .667, .815, 1., -14., -4.),
    'p': (-5.225, 6.273, .514, .529, .588, -3., -18., -2.),
}
# The three held variants use the same local joint, rotated to +X up.
_HELD = {'n': ('b1', 7.485, -2.841), 'b': ('c1', 7.485, -.724),
         'q': ('d1', 7.485, 1.410)}


def bone(key):
    return 'board_extra' if key.startswith('extra_') else 'board_'+key


@lru_cache(None)
def miniature():
    """Resample three existing UV islands for sub-inch pieces."""
    vertices, triangles = [], []
    crown, cuff, pom = hat._parts('standard')
    for src, segments, rows in (
            (crown, 8, (0, 2, 5, 8, 12, 16, 19, 22, 25)),
            (cuff, 10, (0, 3, 6, 9, 12, 15)),
            (pom, 6, (3, 8, 13, 17))):
        part = hat._Part(segments, src.material)
        for row in rows:
            start = row*(src.n+1)

            def sample(a):
                pt = src.points[start+round(a*src.n/math.tau)]
                return pt[:3], pt[5:]

            part.ring(sample, src.points[start][4])
        if src is not cuff:
            for upper, pt in ((False, src.points[-2*src.n]), (True, src.points[-1])):
                part.pole(upper, pt[:3], pt[5:], pt[4])
        part.append_to(vertices, triangles)
    return vertices, triangles


def fitted(key):
    if key.startswith('extra_'):
        slot, dy, dz = _HELD[key[-1]]
        return [(z-13.902, x+dy, y+dz, nz, nx, ny, *rest)
                for x,y,z,nx,ny,nz,*rest in fitted(slot)]
    index = 'abcdefgh'.index(key[0])
    pawn = key[1] in '27'
    x,z,rx,ry,rz,pitch,yaw,roll = _FITS['p' if pawn else _FILE[index]]
    y = (_FRONT if pawn else _BACK)[index]
    fit = dict(center=[x, y, z], angles=[pitch, yaw, roll], radii=[rx, ry, rz])
    points = list(placement.transform(miniature()[0], fit))
    if key[1] in '78':
        delta = .129 if pawn else .009
        return [(delta-u, 2*y-v, w, -nx, -ny, nz, *rest)
                for u,v,w,nx,ny,nz,*rest in points]
    return points


def _parts(blocks):
    tags = [tag for tag, _ in blocks]
    skin.require(tags.count('CTRL') == tags.count('DATA') == 1, 'Missing model metadata')
    ctrl = kvread.loads(blocks[tags.index('CTRL')][1])
    data = kvread.loads(blocks[tags.index('DATA')][1])
    skin.require(data['m_name'] == _PATH and not data['m_materialGroups'],
                 'Unknown chessboard model')
    return ctrl, data


def _draw(blocks, ctrl, data, label, mask, keys):
    meshes = ctrl['embedded_meshes']
    names = data['m_modelSkeleton']['m_boneName']
    width = rigid.RIGID.size
    verts, faces = miniature()
    vertex, indices, joints = bytearray(), bytearray(), []
    data['m_remappingTableStarts'].append(len(data['m_remappingTable']))
    for rank, key in enumerate(keys):
        src = ('w' if key[-1] in '12' or key.startswith('extra_') else 'b')+'_board_piece_'+key
        matches = [i for i,m in enumerate(meshes) if m['m_Name'] == src]
        skin.require(len(matches) == 1 and data['m_refMeshGroupMasks'][matches[0]] == mask,
                     'Unexpected chess piece group '+src)
        m = matches[0]
        tag, srcblock = blocks[meshes[m]['m_nDataBlock']]
        skin.require(tag == 'MDAT', 'Missing chess piece draw')
        bones = kvread.loads(srcblock)['m_skeleton']['m_bones']
        index = names.index(bone(key))
        local, = [i for i,b in enumerate(bones) if b['m_boneName'] == bone(key)]
        skin.require(data['m_remappingTable'][data['m_remappingTableStarts'][m]+local] == index,
                     'Unexpected board joint')
        data['m_remappingTable'].append(index)
        # These joints already follow the moving board or hand. Bind without
        # adding any per-piece PHYS controls, bones, or extra material slots.
        piece, streams = skin.cap(len(meshes), len(blocks), bones[local], None,
                                  {'radii': [.86]*3}, (verts, faces), fitted(key))
        if rank == 0:
            entry = piece
            meta = kvread.loads(streams[-1][1])
        joints.append(bones[local])
        buf = bytearray(streams[0][1])
        buf[20::width] = bytes([rank])*len(verts)
        vertex.extend(buf)
        offset = rank*len(verts)
        for a,b,c,_ in faces:
            indices.extend(struct.pack('<3H', offset+a, offset+b, offset+c))
    nv, ni = len(vertex)//width, len(indices)//2
    entry['m_Name'] = label
    entry['m_vertexBuffers'][0]['m_nElementCount'] = nv
    entry['m_indexBuffers'][0]['m_nElementCount'] = ni
    meta['m_skeleton']['m_bones'] = joints
    scene, = meta['m_sceneObjects']
    scene['m_vMinBounds'], scene['m_vMaxBounds'] = skin.bounds(
        v[:3] for v in rigid.RIGID.iter_unpack(vertex))
    scene['m_drawCalls'][0].update(m_nVertexCount=nv, m_nIndexCount=ni)
    data['m_refMeshGroupMasks'].append(mask)
    data['m_refLODGroupMasks'].append(15)
    meshes.append(entry)
    blocks.extend([('MVTX', bytes(vertex)), ('MIDX', bytes(indices)), ('MDAT', skin.compress(meta))])


def patch(raw):
    """Append four draws after the main Santa hat, retaining all original blocks."""
    blocks = list(s2.blocks(raw))
    tags = [t for t,_ in blocks]
    ctrl, data = _parts(blocks)
    skin.require(ctrl['embedded_meshes'][-1]['m_Name'] == skin.NAME, 'Expected base cap first')
    skin.require(data['m_meshGroups'][:4] == ['extra_piece_@0_#&none','extra_piece_@1_#&N',
                 'extra_piece_@2_#&B','extra_piece_@3_#&Q'] and
                 data['m_meshGroups'][6] == 'autodefault' and data['m_nDefaultMeshGroupMask'] == 81,
                 'Unexpected Solomon masks')
    for group in GROUPS:
        _draw(blocks, ctrl, data, *group)
    blocks[tags.index('CTRL')] = ('CTRL', skin.compress(ctrl))
    blocks[tags.index('DATA')] = ('DATA', skin.compress(data))
    version, = struct.unpack_from('<H', raw, 6)
    result = s2.resource(version, blocks)
    verify(raw, result)
    return result


def verify(raw, result):
    old, new = list(s2.blocks(raw)), list(s2.blocks(result))
    before, original = _parts(old)
    ctrl, data = _parts(new)
    check = skin.require
    vertices, faces = miniature()
    names = original['m_modelSkeleton']['m_boneName']
    check(len(new) == len(old)+3*len(GROUPS), 'Unexpected board draw count')
    for (ta, a),(tb, b) in zip(old,new):
        check(ta == tb and (ta in ('CTRL','DATA') or a == b), 'Changed original block '+ta)
    for label, mask, keys in reversed(GROUPS):
        entry = ctrl['embedded_meshes'].pop()
        check((entry['m_Name'],entry['m_nMeshIndex'],entry['m_nDataBlock']) ==
              (label, len(ctrl['embedded_meshes']), len(new)-1), 'Wrong chess draw')
        check([t for t,_ in new[-3:]] == ['MVTX','MIDX','MDAT'], 'Missing cap geometry')
        nv, ni = len(keys)*len(vertices), len(keys)*len(faces)*3
        for i,typ,size,num in ((3,'vertex',24,nv),(2,'index',2,ni)):
            stream, = entry['m_'+typ+'Buffers']
            check((stream['m_nElementCount'],stream['m_nElementSizeInBytes'],stream['m_nBlockIndex'])
                  == (num,size,len(new)-i) and len(new[-i][1]) == size*num,'Chess stream mismatch')
        check(data['m_refMeshGroupMasks'].pop() == mask and data['m_refLODGroupMasks'].pop() == 15,
              'Incorrect board visibility')
        start = data['m_remappingTableStarts'].pop()
        table = data['m_remappingTable']
        check(table[start:] == [names.index(bone(k)) for k in keys], 'Bad chess palette')
        del table[start:]
        meta = kvread.loads(new[-1][1])
        sk = meta['m_skeleton']
        check(sk['m_nBoneWeightCount'] == 1 and
              [b['m_boneName'] for b in sk['m_bones']] == [bone(k) for k in keys], 'Bad rigid joints')
        call, = meta['m_sceneObjects'][0]['m_drawCalls']
        check(call['m_material'] == model.MATERIAL and (call['m_nVertexCount'],call['m_nIndexCount'])
              == (nv,ni) and not meta['m_hitboxsets'] and not meta['m_attachments'], 'Bad board material')
        for i,v in enumerate(rigid.RIGID.iter_unpack(new[-3][1])):
            check(v[-1] == i//len(vertices), 'Crossed board joints')
        for j,face in enumerate(struct.iter_unpack('<3H',new[-2][1])):
            slot, local = divmod(j, len(faces))
            check(face == tuple(slot*len(vertices)+i for i in faces[local][:3]),'Crossed board triangles')
        del new[-3:]
    check(data == original and ctrl == before, 'Unexpected changes to Solomon')
