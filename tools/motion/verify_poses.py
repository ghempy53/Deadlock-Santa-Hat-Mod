"""Replay neutral-swing regressions on models from a packaged VPK.

Only the named full-body, non-additive clips are evaluated.
Helpers are evaluated with their body group plus the default body.
This checks the animation geometry before any dynamic spring displacement.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np

from verify_swing import Models, Tree, check, check_skin, kvread, s2, skin, template


# Counts use the union of key times across channels. Missing frames must fail.
CASES = {
    'hero_baba': {'outofcombat_stand_idle': 121},
    'hero_bebop': {'ability_generic_cast': 21},
    'hero_forge': {'hero_pose': 4},
    'hero_krill': {'ability_throw_sand': 19},
    'hero_orion': {'ability_guided_arrow_fire': 19},
    'hero_punkgoat': {'primary_walk_n': 37},
    'hero_ratking': {'weapon_stand_idle': 78},
    'hero_viscous': {'zipline_loop': 100},
    'hero_drifter': {'zipline_tmp': 69},
    'hero_dynamo': {'zipline_loop': 117},
    'hero_nano': {'slide_forward': 41, 'slide_getup': 19, 'ability_generic_cast': 26,
                  'jump_start': 21},
    'hero_nurse': {'zipline_attached_loop1': 89, 'zipline_attached_start': 66,
                   'zipline_attached_loop2': 89},
    'hero_tengu': {'jump_start': 25, 'slide_getup': 21, 'zipline_loop': 33},
    'hero_unicorn': {'zipline_attached_loop': 103},
}

# Limits on affected key times and summed intersecting moving triangles.
# The pad, shoulder cat and wings still cross the fold. Pom contacts fail
# separately even when the crown is already in contact at the same key.
FOLD_LIMITS = {
    ('hero_bebop', 'ability_generic_cast'): (18, 1882),
    ('hero_nano', 'jump_start'): (7, 175),
    ('hero_tengu', 'zipline_loop'): (33, 5584),
}

# Include the parent and equipment even when the helper is normally hidden.
HELPERS = {
    'hero_forge': ('_carry', 'turret_carry'),
    'hero_orion': ('_owl', 'owl_bodygroup'),
    'hero_ratking': ('_mouse', 'ratking_minion2_model'),
}


def export(folder, source, stem, clips):
    model = folder / (stem + '.vmdl_c')
    output = model.with_suffix('.glb')
    model.write_bytes(source)
    subprocess.run([os.environ.get('S2V', 'Source2Viewer-CLI'), '-i', model,
                    '-o', output, '--gltf_export_format', 'glb',
                    '--gltf_animation_list', ','.join(clips), '--gltf_keep_all_keyframes',
                    '--gltf_compose_additive'], stdout=subprocess.DEVNULL, check=True)
    raw = output.read_bytes()
    magic, version, size, length, kind = struct.unpack_from('<4sIII4s', raw)
    check((magic, version, size, kind) == (b'glTF', 2, len(raw), b'JSON'), 'Bad GLB')
    doc = json.loads(raw[20:20+length])
    check(raw[24+length:28+length] == b'BIN\0', 'Missing buffer')

    def read(index):
        a = doc['accessors'][index]
        view = doc['bufferViews'][a['bufferView']]
        check(view['buffer'] == 0 and 'sparse' not in a, 'Unexpected data layout')
        dtype = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']])
        n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        start = 28 + length + view.get('byteOffset', 0) + a.get('byteOffset', 0)
        values = np.ndarray((a['count'], n), dtype, raw, offset=start,
                            strides=(view.get('byteStride', dtype.itemsize*n), dtype.itemsize))
        return values / np.iinfo(dtype).max if a.get('normalized') else values

    return doc, read


def frames(doc, read, clip):
    """Interpolate translation and scale linearly, and rotate on the shorter arc."""
    nodes = doc['nodes']
    check(all('matrix' not in node for node in nodes), 'Expected TRS nodes')
    channels = []
    for channel in clip['channels']:
        target = channel['target']
        sampler = clip['samplers'][channel['sampler']]
        check(sampler.get('interpolation', 'LINEAR') == 'LINEAR', 'Unexpected interpolation')
        times = read(sampler['input'])[:, 0].astype(float)
        check(np.all(np.diff(times) > 0), 'Unordered times')
        channels.append((target['node'], target['path'], times, read(sampler['output']).astype(float)))
    clock = np.unique(np.concatenate([ts for _, _, ts, _ in channels]))
    values = {}
    for field, default in [('translation', [0]*3), ('rotation', [0, 0, 0, 1]), ('scale', [1]*3)]:
        bind = np.array([node.get(field, default) for node in nodes], dtype=float)
        values[field] = np.repeat(bind[None, :, :], len(clock), axis=0)
    for index, field, times, samples in channels:
        upper = np.searchsorted(times, clock).clip(0, len(times)-1)
        lower = np.maximum(0, upper-1)
        span = times[upper] - times[lower]
        t = ((clock - times[lower]) / np.where(span > 0, span, 1)).clip(0, 1)[:, None]
        a, b = samples[lower], samples[upper]
        if field == 'rotation':
            dot = (a*b).sum(axis=1, keepdims=True)
            b = np.where(dot < 0, -b, b)
            angle = np.arccos(np.abs(dot).clip(0, 1))
            # The matrix conversion normalizes the result, including parallel keys.
            blend = a*np.sin((1-t)*angle) + b*np.sin(t*angle)
            result = np.where(np.abs(dot) < .99999, blend, (1-t)*a + t*b)
        else:
            result = (1-t)*a + t*b
        values[field][:, index] = result
    q = values['rotation']
    x, y, z, w = (q / np.linalg.norm(q, axis=2, keepdims=True)).transpose(2, 0, 1)
    m = np.zeros((*x.shape, 4, 4))
    m[:, :, :3, :3] = np.array([
        [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]
    ]).transpose(2, 3, 0, 1) * values['scale'][:, :, None, :]
    m[:, :, :3, 3] = values['translation']
    m[:, :, 3, 3] = 1.
    for i, node in enumerate(nodes):
        for j in node.get('children', []):
            check(j > i, 'Expected parents before children')
            m[:, j] = m[:, i] @ m[:, j]
    check(np.isfinite(m).all(), 'Invalid pose')
    return m


def scene(doc, read, active, suffix=''):
    vertices, triangles, influences = [], [], []
    offset = 0
    cap = None
    seen = set()
    for node in doc['nodes']:
        if 'mesh' not in node:
            continue
        name = node['name'].split('.', 1)[-1]
        parts = doc['meshes'][node['mesh']]['primitives']
        if name == skin.NAME + suffix:
            (part,) = parts
            cap = read(part['attributes']['POSITION']).astype(float)
        if name not in active:
            continue
        check(node['skin'] == 0, 'Unexpected body skeleton')
        seen.add(name)
        for part in parts:
            attr = part['attributes']
            xyz = read(attr['POSITION'])
            faces = read(part['indices']).reshape(-1, 3).astype(np.int32)
            live = np.all(faces != np.roll(faces, 1, axis=1), axis=1)
            triangles.append(faces[live] + offset)
            vertices.append(np.column_stack((xyz, np.ones(len(xyz)))))
            sets = sorted(key[7:] for key in attr if key.startswith('JOINTS_'))
            joint = np.hstack([read(attr['JOINTS_'+i]) for i in sets])
            weight = np.hstack([read(attr['WEIGHTS_'+i]) for i in sets]).astype(float)
            total = weight.sum(axis=1, keepdims=True)
            check(np.all(total > 0), 'Unbound body vertex')
            weight /= total
            for ids, w in zip(joint.T, weight.T):
                idx = np.flatnonzero(w)
                if len(idx):
                    influences.append((idx+offset, ids[idx], w[idx, None]))
            offset += len(xyz)
    check(seen == active and cap is not None, 'Missing visible body or cap')
    pos = np.vstack(vertices)
    faces = np.vstack(triangles)
    check(len(faces) > 0, 'Missing character geometry')

    def deform(transform):
        body = np.zeros((len(pos), 3))
        for idx, joints, weights in influences:
            body[idx] += weights * np.einsum('ijk,ik->ij', transform[joints, :3], pos[idx])
        return body

    return cap, faces, deform


def audit(package, folder, key, fit):
    source = package.read(fit['path'])
    content = list(s2.blocks(source))
    blocks = dict(content)
    data, ctrl = (kvread.loads(blocks[tag]) for tag in ('DATA', 'CTRL'))
    active = {m['m_Name'] for m, mask, lod in zip(ctrl['embedded_meshes'],
              data['m_refMeshGroupMasks'], data['m_refLODGroupMasks'])
              if lod & 1 and mask & data['m_nDefaultMeshGroupMask']
              and not m['m_Name'].startswith('santahats_')}
    doc, read = export(folder, source, Path(fit['path']).stem, CASES[key])
    suffix, group = HELPERS.get(key, ('', None))
    if group:
        active.add(group)
        fit = dict(skin.placements(fit))[suffix]
    cap, faces, deform = scene(doc, read, active, suffix)
    # Match exported positions, vertex order, swing weights and packed triangles.
    cap = cap[:, [2, 0, 1]] / .0254
    check_skin(content, ctrl, fit, suffix, cap)
    skeleton = doc['skins'][0]
    joints = skeleton['joints']
    head = [doc['nodes'][j]['name'] for j in joints].index(fit['bone'])
    bind = read(skeleton['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    vertices, _, crown, _, pom, weights = template(fit['profile'])
    check(len(vertices) == len(cap), 'Review cap topology')
    moving = np.vstack((crown[weights[crown, 0].max(axis=1) > .01], pom))
    points = cap[np.unique(moving)]
    lo, hi = points.min(0), points.max(0)
    clips = {a['name']: a for a in doc['animations']}
    check(clips.keys() == CASES[key].keys(), 'Missing animation')
    for label, count in CASES[key].items():
        poses = frames(doc, read, clips[label])
        check(len(poses) == count, 'Unexpected key count for '+label)
        collisions = pom_hits = face_hits = 0
        for pose in poses:
            transforms = pose[joints] @ bind
            body = deform(np.linalg.inv(transforms[head]) @ transforms)[:, [2, 0, 1]] / .0254
            # Exclude triangles entirely outside the moving part's bounding box.
            code = (body < lo).astype(np.uint8) + 2*(body > hi).astype(np.uint8)
            outside = np.bitwise_and.reduce(code[faces], axis=1).any(axis=1)
            if not outside.all():
                tree = Tree(body[faces[~outside]])
                hits = tree.hit(cap, moving) >= 0
                collisions += int(hits.any())
                face_hits += int(hits.sum())
                pom_hits += int(hits[-len(pom):].any())
        print(key + suffix, label, collisions, 'moving contacts,', pom_hits,
              'pom contacts in', count, 'key times,', face_hits, 'triangle crossings', flush=True)
        max_keys, max_faces = FOLD_LIMITS.get((key, label), (0, 0))
        if pom_hits or collisions > max_keys or face_hits > max_faces:
            yield key + suffix + ' ' + label


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vpk', type=Path)
    args = parser.parse_args()
    package = Models(args.vpk)
    fits = json.loads((Path(__file__).resolve().parents[2]/'source/fits.json').read_text())
    with tempfile.TemporaryDirectory() as folder:
        failed = [name for key in CASES for name in audit(package, Path(folder), key, fits[key])]
    check(not failed, 'Review neutral contacts in ' + ', '.join(failed))
