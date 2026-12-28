"""Append one head-bound draw with a simulated cloth tip to an existing Source 2 hero resource."""
import math
import struct
from functools import reduce
from operator import or_

import lz4.block
import kvread
import model
import rigid
import motion
import hat
import drape
from placement import anchor_points
import s2

NAME = 'santahats_cap'

def require(good, message):
    if not good:
        raise ValueError(message)


def compress(obj):
    """Match the game's two independently compressed metadata streams."""
    block = kvread.dumps(obj)
    header = list(kvread._HEADER.unpack_from(block))
    start = kvread._HEADER.size
    end = start + header[17]
    require(not header[13] and end+header[19] == len(block), 'Unexpected inline blob')
    one = lz4.block.compress(block[start:end], store_size=False)
    two = lz4.block.compress(block[end:], store_size=False)
    header[2], header[4] = 1, 16384
    header[12], header[18], header[20] = len(one)+len(two), len(one), len(two)
    return kvread._HEADER.pack(*header) + one + two


def dependencies(block):
    offset, count = struct.unpack_from('<II', block)
    result = []
    for pos in range(offset, offset+count*16, 16):
        key, relative = struct.unpack_from('<Qq', block, pos)
        start = pos+8+relative
        name = block[start:block.index(0, start)].decode()
        require(key == s2.path_id(name), 'Unexpected resource ID for '+name)
        result.append(name)
    require(len(set(result)) == count, 'Repeated resource dependency')
    return result


def bounds(points):
    axes = list(zip(*points))
    return [min(a) for a in axes], [max(a) for a in axes]


def get_bone(blocks, meshes, data, target):
    names = data['m_modelSkeleton']['m_boneName']
    require(names.count(target) == 1, 'Missing or ambiguous head bone '+target)
    index = names.index(target)
    for i, entry in enumerate(meshes):
        tag, block = blocks[entry['m_nDataBlock']]
        require(tag == 'MDAT', 'Invalid embedded mesh')
        bones = kvread.loads(block)['m_skeleton']['m_bones']
        for j, bone in enumerate(bones):
            if bone['m_boneName'] == target:
                offset = data['m_remappingTableStarts'][i] + j
                require(data['m_remappingTable'][offset] == index, 'Original joint remap mismatch')
                return index, bone
    raise ValueError('No inverse bind pose found for '+target)


def cap(entry_index, block_index, bone, tip_bone, fit, geometry, fitted):
    vertices, triangles = geometry
    uv = model._atlas_uv(vertices, triangles)
    raw = model._vertices(fitted, triangles, uv, 1., 0.)
    # Grey Talon's projectile has an animated head and no cloth solver.
    if tip_bone is None:
        vb = rigid.pack_vertices(raw)
        stream_type, bones, layout = rigid.RIGID, [bone], model.RIGID_FIELDS
    else:
        vb = rigid.pack_skinned(raw, hat.weights(fit['profile']))
        stream_type, bones = rigid.SKINNED, [bone,tip_bone]
        layout = model.RIGID_FIELDS + (("blendweight", "", "", 28, 24),)
    ib = b''.join(struct.pack('<3H', a,b,c) for a,b,c,_ in triangles)
    # Use rounded vertex positions for both the scene and bone-space bounds.
    xyz = [v[:3] for v in stream_type.iter_unpack(vb)]
    lo, hi = bounds(xyz)
    inv = bone['m_invBindPose']
    require(len(inv) == 12, 'Unexpected inverse bind pose')
    local = [tuple(inv[j]*x+inv[j+1]*y+inv[j+2]*z+inv[j+3] for j in (0,4,8))
             for x,y,z in xyz]
    low, high = bounds(local)
    bone.update(m_parentName='', m_flSphereRadius=max(math.hypot(*p) for p in local),
                m_bbox=dict(m_vecCenter=[(a+b)/2 for a,b in zip(low,high)],
                            m_vecSize=[(b-a)/2 for a,b in zip(low,high)]))
    vert = model._buffer(block_index, len(vertices), stream_type.size, 1, layout)
    idx = model._buffer(block_index+1, len(ib)//2, 2, 2)
    for stream in (vert, idx):
        stream.update(m_bCreateRawBuffer=False, m_bCreateBufferSRV=False)
        for field in stream['m_inputLayoutFields']:
            del field['m_nInstanceStepRate']
    entry = dict(m_Name=NAME, m_nMeshIndex=entry_index, m_nDataBlock=block_index+2,
                 m_nMorphBlock=-1, m_vertexBuffers=[vert], m_indexBuffers=[idx],
                 m_toolsBuffers=[], m_nVBIBBlock=-1, m_nToolsVBBlock=-1)
    binding = dict(m_hBuffer=0, m_nBindOffsetBytes=0)
    draw = dict(m_flUvDensity=4.9*max(fit['radii']), m_vTintColor=[1.]*3, m_flAlpha=1.,
                m_nNumMeshlets=0, m_nFirstMeshlet=0, m_nAppliedIndexOffset=0,
                m_nEmissivePrimitiveCount=-1, m_nDepthVertexBufferIndex=255,
                m_nMeshletPackedIVBIndex=255, m_rigidMeshParts=[], m_rootBvhNodes=[],
                m_nPrimitiveType='RENDER_PRIM_TRIANGLES', m_nBaseVertex=0,
                m_nVertexCount=len(vertices), m_nStartIndex=0, m_nIndexCount=len(ib)//2,
                m_indexBuffer=binding, m_meshletPackedIVB=binding,
                m_material=s2.Resource(model.MATERIAL), m_vertexBuffers=[binding],
                m_bUseCompressedNormalTangent=True)
    scene = dict(m_vMinBounds=lo, m_vMaxBounds=hi, m_drawCalls=[draw], m_drawBounds=[],
                 m_meshlets=[], m_rtProxyDrawCalls=[], m_vTintColor=[0.]*4)
    mesh = dict(_class='CRenderMesh', m_sceneObjects=[scene], m_constraints=[],
                m_skeleton=dict(m_bones=bones, m_boneParents=[], m_nBoneWeightCount=len(bones)),
                m_bUseUV2ForCharting=False, m_bEmbeddedMapMesh=False, m_pGroomData=None,
                m_attachments=[], m_hitboxsets=[], m_morphSet='')
    return entry, [('MVTX',vb), ('MIDX',ib), ('MDAT',compress(mesh))]


ALT_GROUPS = {'_carry':'turret_carry_@1_#&turret_carry', '_owl':'owl_@1_#&owl_bodygroup', '_inflated':'default_@1_#&inflated'}


def cap_group(data, suffix=''):
    if suffix in ALT_GROUPS:
        name = ALT_GROUPS[suffix]
        require(data['m_meshGroups'].count(name) == 1, 'Missing alternate group '+name)
        mask = 1 << data['m_meshGroups'].index(name)
        masks = data['m_refMeshGroupMasks']
        require(mask in masks and not mask & data['m_nDefaultMeshGroupMask'],
                'Expected a hidden alternate mesh '+name)
        return masks[masks.index(mask)]
    # Follow Mina's head even when the body and head switch independently.
    groups = data.get('m_meshGroups', [])
    if 'head_@2_#&no_head' in groups:
        return sum(1 << groups.index(group) for group in ('head_@0_#&base','head_@1_#&head_ui'))
    # The two menu heads and Calico's shadow share their main head pose.
    mask = data['m_refMeshGroupMasks'][0]
    for i, group in enumerate(data.get('m_meshGroups', [])):
        if group in ('head_@1_#&heropicker_head','default_@3_#&head_ui','default_@2_#&shadow_form'):
            mask |= 1 << i
    return mask


def material_for(group):
    # The sentry uses contextual tints for placement and its destroyed state.
    # Keep those cues across the entire object, including the new hat draw.
    sentry = {
        'preview_good':'models/heroes_wip/mcginnis/turret/materials/turret_preview_good.vmat',
        'preview_bad':'models/heroes_wip/mcginnis/turret/materials/turret_preview_bad.vmat',
        'destroyed':'models/npc/boss_tier_02/material/boss_tier_02_head_destroyed.vmat',
    }
    first = sentry.get(group['m_name'])
    if first and group['m_materials'][:2]==[first,'models/props_gameplay/turret/materials/turret_range_markers.vmat']:
        return s2.Resource(first)
    # In Haze's smoke variant use the original invisible-head resource.
    if group['m_name'] == 'smoke':
        original, = [p for p in group['m_materials'] if p.endswith('/hazev2_head_invis.vmat')]
        return s2.Resource(original)
    return s2.Resource(model.MATERIAL)


def patch(source, fit, geometry, hero):
    size, _, version = struct.unpack_from('<IHH',source)
    require(size == len(source), 'Unexpected trailing data')
    blocks = list(s2.blocks(source))
    tags = [tag for tag,_ in blocks]
    require(all(tags.count(t) == 1 for t in ('CTRL','DATA','RERL')), 'Invalid model headers')
    ctrl = kvread.loads(blocks[tags.index('CTRL')][1])
    data = kvread.loads(blocks[tags.index('DATA')][1])
    paths = dependencies(blocks[tags.index('RERL')][1])
    require(model.MATERIAL not in paths, 'Hat already present')
    require(data['m_name'].lower().replace('\\','/')+'_c' == fit['path'], 'Wrong model path')
    meshes = ctrl['embedded_meshes']
    groups, lod = data['m_refMeshGroupMasks'], data['m_refLODGroupMasks']
    starts, table = data['m_remappingTableStarts'], data['m_remappingTable']
    require(not data['m_refMeshes'] and len(meshes)==len(starts)==len(groups)==len(lod)>0,
            'Unknown mesh layout')
    require(groups[0] & data['m_nDefaultMeshGroupMask'] and lod[0]&1, 'Hidden base mesh')
    require(all(m['m_nMeshIndex']==i and m['m_Name'] != NAME for i,m in enumerate(meshes)),
            'Ambiguous mesh index')
    import motion_check
    for group in data.get('m_materialGroups', []):
        group['m_materials'].append(material_for(group))
    for suffix, placement in placements(fit):
        index, bone = get_bone(blocks, meshes, data, placement['bone'])
        shape = geometry if placement['profile']==fit['profile'] else hat.mesh(placement['profile'])
        fitted = drape.apply(*shape, placement)
        pivot, tip = anchor_points(fitted, shape[1], placement)
        name = motion.BONE+suffix
        rigid_fit = placement.get('rigid',False)
        require(rigid_fit == ('PHYS' not in tags), 'Unexpected physics layout')
        if rigid_fit:
            tip_bone = None
        else:
            original = blocks[tags.index('PHYS')][1]
            tip_index, tip_bone = motion.install(blocks, data, index, bone, pivot, tip, name,
                                                 placement.get("travel",4.))
            motion_check.verify(kvread.loads(original), kvread.loads(blocks[tags.index('PHYS')][1]), name,
                                data['m_name'].split('/')[-1].split('.')[0])
        entry, extra = cap(len(meshes), len(blocks), bone, tip_bone, placement, shape, fitted)
        entry['m_Name'] = NAME+suffix
        meshes.append(entry)
        mask = cap_group(data,suffix)
        require(placement.get('mask',mask)==mask, 'Incorrect mesh group for '+suffix)
        groups.append(mask)
        lod.append(reduce(or_, lod))
        starts.append(len(table))
        table.append(index)
        if not rigid_fit:
            table.append(tip_index)
        blocks.extend(extra)
    blocks[tags.index('CTRL')] = ('CTRL', compress(ctrl))
    blocks[tags.index('DATA')] = ('DATA', compress(data))
    blocks[tags.index('RERL')] = ('RERL', s2.rerl(paths+[model.MATERIAL]))
    return s2.resource(version,blocks)


def placements(fit):
    yield '', fit
    for key in ('mo', 'owl', 'inflated', 'mouse', 'carry'):
        if key in fit:
            yield '_'+key, fit[key]
