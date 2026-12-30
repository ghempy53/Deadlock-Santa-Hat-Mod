"""Hide reviewed headwear with alternate indices. Preserve original buffers."""
from hashlib import sha256
from struct import unpack_from

import numpy as np

import hair
import kvread
import millinery
import s2
import skin
import wraith


def require(ok, message):
    if not ok:
        raise ValueError('Headwear: '+message)


def replacement(blocks, mesh, draws, target_draw, select, lod, slot=0):
    return replace_draws(blocks, mesh, draws, {target_draw: select}, lod, slot)


def replace_draws(blocks, mesh, draws, selectors, lod, slot):
    """Reconstruct one stream, including any adjacent draws sharing it."""
    tag, raw = blocks[mesh['m_nDataBlock']]
    require(tag == 'MDAT', 'missing draw data')
    scene, = kvread.loads(raw)['m_sceneObjects']
    calls = scene['m_drawCalls']
    require(len(calls) == len(draws) and not scene['m_meshlets'] and
            not scene['m_rtProxyDrawCalls'], 'unexpected layout')
    stream = mesh['m_indexBuffers'][slot]
    require(stream['m_nElementSizeInBytes'] == 2 and stream['m_bMeshoptCompressed']
            and not stream['m_bCompressedZSTD']
            and blocks[stream['m_nBlockIndex']][0] == 'MIDX', 'unexpected index format')
    for target in selectors:
        require(calls[target]['m_indexBuffer']['m_hBuffer'] == slot, 'wrong stream')
    out = bytearray()
    for j, (call, (xyz, ix)) in enumerate(zip(calls, draws)):
        binding = call['m_indexBuffer']
        if binding['m_hBuffer'] != slot:
            continue
        require(binding['m_nBindOffsetBytes'] == call['m_nBaseVertex'] == 0 and
                2*call['m_nStartIndex'] == len(out) and ix.size == call['m_nIndexCount']
                and ix.size and ix.max() < call['m_nVertexCount'] <= len(xyz) <= 65536,
                'unexpected draw range')
        if j in selectors:
            mask = selectors[j](xyz, ix, lod)
            require(mask.dtype == np.bool_ and mask.shape == (len(ix),) and mask.any(),
                    'invalid hat triangle selection')
            out.extend(wraith.alternate(ix, mask))
        else:
            out.extend(ix.astype('<u2').tobytes())
    require(len(out) == 2*stream['m_nElementCount'], 'incomplete shared stream')
    return bytes(out)


def prepare(source, path):
    if path in hair.TRIMS:
        digest, prefix, streams = hair.TRIMS[path]
    else:
        digest, prefix, draw, select, hashes = RULES[path]
        slot = 1 if select in (graves_buns, millinery.crown_points) else 0
        streams = {slot: ({draw: select}, hashes)}
    count, = {len(hashes) for _, hashes in streams.values()}
    require(sha256(source).hexdigest() == digest, 'unreviewed input '+path)
    blocks = list(s2.blocks(source))
    names = [prefix]+[prefix+'_lod'+str(i) for i in range(1, count)]
    levels = wraith.export(blocks, names)
    ci, = [j for j,(tag,_) in enumerate(blocks) if tag == 'CTRL']
    ctrl = kvread.loads(blocks[ci][1])
    for mesh in ctrl['embedded_meshes']:
        name = mesh['m_Name']
        if name not in names:
            continue
        lod = names.index(name)
        draws = levels.pop(name)
        for slot, (selectors, hashes) in streams.items():
            raw = replace_draws(blocks, mesh, draws, selectors, lod, slot)
            require(sha256(raw).hexdigest() == hashes[lod], 'unexpected indices '+name)
            mesh['m_indexBuffers'][slot].update(m_nBlockIndex=len(blocks), m_bMeshoptCompressed=False)
            blocks.append(('MIDX',raw))
    require(not levels, 'missing detail level')
    blocks[ci] = ('CTRL',skin.compress(ctrl))
    return s2.resource(unpack_from('<H',source,6)[0], blocks)


def holliday(xyz, ix, lod):
    # The wide brim spans both outer corners. The tall crown is the only
    # connected piece above 90. Leave both earrings, eyes and hair intact.
    labels = wraith.islands(xyz, ix)
    high = np.full(len(xyz), -np.inf)
    np.maximum.at(high, labels, xyz[ix, 2].max(1))
    width = np.zeros(len(xyz))
    np.maximum.at(width, labels, abs(xyz[ix, 1]).max(1))
    return (high[labels] > 90) | ((high[labels] > 88) & (width[labels] > 9))


def infernus(xyz, ix, lod):
    return np.ones(len(ix), dtype=bool)


def warden(xyz, ix, lod):
    # Keep the original chin strap even though it shares the helmet mesh.
    labels = wraith.islands(xyz, ix)
    low = np.full(len(xyz), np.inf)
    np.minimum.at(low, labels, xyz[ix, 2].min(1))
    return low[labels] > 96


def drifter(xyz, ix, lod):
    # The cap panels, buttons and visor sit well above the mantle.
    labels = wraith.islands(xyz, ix)
    low = np.full(len(xyz), np.inf)
    np.minimum.at(low, labels, xyz[ix, 2].min(1))
    return low[labels] > 99


def ivy(xyz, ix, lod):
    # The small facial accessory ends below z=78 on every LOD. Select the beret pieces
    # and the trim attached to them. Both ears are on a different draw.
    labels = wraith.islands(xyz, ix)
    low = np.full(len(xyz), np.inf)
    np.minimum.at(low, labels, xyz[ix, 2].min(1))
    return low[labels] > 78


def graves_buns(xyz, ix, lod):
    # Only the two tied buns and their wisps fit entirely inside these
    # spheres. Keep the scalp and all long locks that enter either sphere.
    labels = wraith.islands(xyz, ix)
    chosen = np.zeros(len(ix), dtype=bool)
    for y in (-4.7, 4.7):
        radius2 = np.sum((xyz - (-8.2, y, 87.5))**2, axis=1)
        farthest = np.zeros(len(xyz))
        np.maximum.at(farthest, labels, radius2[ix].max(1))
        chosen |= farthest[labels] < 4**2
    return chosen


RULES = {
    'models/heroes_wip/necro/necro.vmdl_c': (
        'e687cc194e9eadcc8d046314dd3f109fbc51d8558b7505bce76eeac876a25f93',
        'necro', 1, graves_buns, (
            'afaebfdf3142503cbd266a3b32ac10a2c6b99d197dfc14de32998aa97fa50db5',
            '68a2b7eefe06722e4e83a0715c584fa9b00dda0b19110862d8fdc3b9328caf68',
            '2c8ab2d4c61fde237551bd17cdd1896ae66e5bdfb48961d522c1e6d720b67781',
            'b7b57a20d5f1d411c06b6cd4ad3e5175363b786d299a94b8b004370921a6afa9',
        )),
    'models/heroes_wip/drifter/drifter.vmdl_c': (
        '61ce7269d75d8c4047da9082e8e0641e18ee691f55b1f7940d64578fdaf36caa',
        'drifter_model', 0, drifter, (
            '0e6cbe1f1d7db134762d0077f9b76c16ed05aa6cabb80d6f76c7f961bb887750',
            '358bedac4008831f9705eb5a2d0cb309c7587194d31b671cc3d858c2ac7c70b1',
            'f98e8f854ac90742fad7af9fb4a5702cff21cd322400356152a5722de98e7175',
            '7610687be72f9903cb986575df7406bbe6ca04c12adba4c8c2d23280b43f0ac5',
        )),
    'models/heroes_wip/ivy/ivy.vmdl_c': (
        'a2eab749e71bff51590c01930a3ede0e514959796d23a11d76870014e94f1e8f',
        'ivy', 1, ivy, (
            '0512bed34ed8225efab315222f0c355c8ef061cef23bc77911f691ee8f3626da',
            '4085180a4fbf2fd37affd203543b3a1c5433cde34682d46add79d61d4009699a',
            'a5dd31b148551b5bf453fcbd3922bfbba6afb4de4557f846e15c63413319d4bc',
        )),
    'models/heroes_staging/astro/astro.vmdl_c': (
        'be25f13bda94cea49a77ffd80a5a828423ea5740d6c5bec661200447705cca36',
        'body', 1, holliday, (
            '83d3514d8dc9253adfdf2a898efdbd6e2e5fe98bd0bd9173b7484218fb4e3f6e',
            'f615e241af1329abc594c39a7d9f0db3be677d67176c5fcf4de1a06e45ade240',
            '0d78cecd477865128fddd3f88ff89b92cdf9c51417c0f729455ce47a250ec3db',
            '424164180aae9c53b43cfffd757951fc519dbf6cf3f4f0061477795dd2a12f8e',
        )),
    'models/heroes_staging/warden/warden.vmdl_c': (
        '741ece67c4b80564201f9a6bc3482aa6761bc4c5e686e1f88e5df10b451a3d4e',
        'hat', 0, warden, (
            '43197a45335311d3d073d9f83e66608f4d6b77b69952035f2b4fa403042cb202',
            'd607c362a09e288798473ca5f33e89e3860e4f32f218e9463f770ec2b83ad7f4',
            '629bbf8abde21d58c59d64b92d83052a40e192ab363b2192334d4d7bf5ff34ed',
            '82a614a6a1de6b280bcf06b78b0b9fd0f703984e6512ccec2098b9dba33217ec',
        )),
    'models/heroes_wip/inferno/inferno.vmdl_c': (
        'b866bf4b189f62e0cc8c2f83a58f25c6c6d4aa44070e075a2027d10b1d965983',
        'hat', 0, infernus, (
            'cd461666d1efd6397f0d6105aac9ffabe83cd2218e9d4f3ebbc7fdc8430fbed1',
            'f353b892baeadebe05f6eb7611a84f516468ecdb4af0d97c1fa955b7d1b48733',
            '8fed3741100e135a4c993790b4acbf6d241db3f67cf819286bf49b0b754f0144',
            'd8dc67a3a7619375277dd8eb1f7993e3dba6ed1f4e1979d2cbd715a47ee7f83f',
        )),
}
RULES.update(millinery.RULES)


REM = 'models/heroes_wip/familiar/familiar_wip.vmdl_c'


# Sleeping and hero-select clothing use a different nightcap with a tassel.
# Both share an index stream with the watch glass, in opposite draw order.
# Preserve all adjacent shirt and accessory triangles.
REM_NIGHTCAPS = {
    '8inf_clothes_nosim': (0, 'd901eac92a89945a265659751827be38a457a133c8f107d3fe21d2a48902d78d'),
    '8inf_clothes_nosim_lod1': (0, '4f6688efa7193c70e27d5a6571b0f82e73c60640b197685775da133cda38f865'),
    '8inf_clothes_nosim_lod2': (0, '0cbd3235b717d17f9054b5d61702161da55bc5eeb30a82e2a30e6c22cf2ea001'),
    '8inf_clothes_nosim_lod3': (0, 'cbc883564b667db0368c79a72f8d862742e42900157c94edfb167a77600342f9'),
    '8inf_clothes_no_shirt': (1, '581784388b2acc29404cb047fcdd3f42e42f1c66481dbc35c419befcb8adbe72'),
}


def nightcap(xyz, ix, lod):
    labels = wraith.islands(xyz, ix)
    high = np.full(len(xyz), -np.inf)
    np.maximum.at(high, labels, xyz[ix, 2].max(1))
    selected = high[labels] > 60
    require(len(np.unique(labels[selected])) == 1 and xyz[ix[selected], 2].min() > 49.4,
            'unexpected nightcap extent')
    return selected


def replace_seasonal_cap(source):
    """Rem has separate fur and cloth draws in his ordinary clothing mesh."""
    require(sha256(source).hexdigest() ==
            'aff4f358d069998d9b4a0411375923c98f277b83d46cc94c64d5dd82576a1475',
            'unreviewed Rem source')
    blocks = list(s2.blocks(source))
    ci, = [j for j,(tag,_) in enumerate(blocks) if tag == 'CTRL']
    ctrl = kvread.loads(blocks[ci][1])
    levels = wraith.export(blocks, REM_NIGHTCAPS)
    for lod, counts in enumerate(((3228,7926), (3228,6798), (2409,3216), (594,645))):
        name = 'clothes' + ('_lod'+str(lod) if lod else '')
        mesh, = [m for m in ctrl['embedded_meshes'] if m['m_Name'] == name]
        tag, raw = blocks[mesh['m_nDataBlock']]
        scene, = kvread.loads(raw)['m_sceneObjects']
        calls = scene['m_drawCalls']
        require(tag == 'MDAT' and len(calls) == 4 and
                not scene['m_meshlets'] and not scene['m_rtProxyDrawCalls'] and
                [c['m_indexBuffer']['m_hBuffer'] for c in calls] == [0,1,2,3],
                'unexpected clothing layout')
        for j, material in ((2,'helper_hat_xmas'), (3,'familiar_clothes_xmas')):
            call = calls[j]
            stream = mesh['m_indexBuffers'][j]
            count = counts[j-2]
            require(call['m_material'].endswith('/'+material+'.vmat') and
                    call['m_nIndexCount'] == stream['m_nElementCount'] == count and
                    stream['m_nElementSizeInBytes'] == 2 and stream['m_bMeshoptCompressed'] and
                    call['m_nStartIndex'] == call['m_indexBuffer']['m_nBindOffsetBytes'] == 0 and
                    blocks[stream['m_nBlockIndex']][0] == 'MIDX', 'unexpected seasonal stream')
            stream.update(m_nBlockIndex=len(blocks), m_bMeshoptCompressed=False)
            blocks.append(('MIDX', bytes(count*2)))
    for name, (draw, digest) in REM_NIGHTCAPS.items():
        mesh, = [m for m in ctrl['embedded_meshes'] if m['m_Name'] == name]
        lod = int(name[-1]) if '_lod' in name else 0
        raw = replacement(blocks, mesh, levels[name], draw, nightcap, lod)
        require(sha256(raw).hexdigest() == digest, 'unexpected clothing indices '+name)
        mesh['m_indexBuffers'][0].update(m_nBlockIndex=len(blocks), m_bMeshoptCompressed=False)
        blocks.append(('MIDX', raw))
    blocks[ci] = ('CTRL',skin.compress(ctrl))
    return s2.resource(unpack_from('<H',source,6)[0], blocks)
