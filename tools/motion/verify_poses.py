"""Replay animation and swing regressions on models from a packaged VPK.

Only the named full-body, non-additive clips are evaluated.
Helpers are evaluated with their body group plus the default body.
Use neutral swing throughout. Also test 12 full excursions at each key time
on the STRESS clips. These extremes are not a simulation of the solver.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np

import exposure

from verify_swing import Models, Tree, check, check_skin, kvread, mechanism, rotation, s2, skin, template


# Counts use the union of key times across channels. Missing frames must fail.
CASES = {
    'hero_baba': {'outofcombat_stand_idle': 121},
    'hero_bebop': {
        'ability_generic_cast': 21, 'primary_run_n': 21, 'jump_start': 27, 'slide_getup': 25,
        'slide_forward': 61, 'zipline_loop': 61, 'primary_stand_idle': 121, 'turn_180_l': 17,
        'bebop_ability_uppercut_02': 39, 'ui_hero_select': 201,
    },
    'hero_forge': {'hero_pose': 4},
    'hero_krill': {'ability_throw_sand': 19},
    'hero_orion': {'ability_guided_arrow_fire': 19},
    'hero_punkgoat': {'primary_walk_n': 37},
    'hero_ratking': {'weapon_stand_idle': 78},
    'hero_viscous': {'zipline_loop': 100},
    'hero_drifter': {'zipline_tmp': 69},
    'hero_dynamo': {'zipline_loop': 117},
    'hero_nano': {
        'primary_stand_idle': 96, 'primary_run_n': 20, 'jump_start': 21, 'slide_forward': 41,
        'slide_getup': 19, 'zipline_loop': 51, 'turn_180_l': 38, 'ability_idle': 96,
        'ability_generic_cast': 26, 'ui_hero_select': 96,
    },
    'hero_nurse': {'zipline_attached_loop1': 89, 'zipline_attached_start': 66,
                   'zipline_attached_loop2': 89},
    'hero_tengu': {
        'primary_run_n': 19, 'turn_90_l': 21, 'zipline_loop': 33, 'slide_forward': 11,
        'slide_getup': 21, 'primary_stand_idle': 61, 'jump_start': 25, 'ability_true_form': 49,
        'stone_form_cast': 9, 'ui_hero_select': 51,
    },
    'hero_necro': {'ui_hero_select': 5, 'run_n': 17, 'dash_air_forward': 26},
    'hero_magician': {'ui_hero_select': 15, 'jump_start': 25, 'primary_run_n': 17},
    'hero_bookworm': {'ui_pose': 12, 'out_of_combat_stand_idle': 41, 'respawn_countdown_idle': 41},
    'hero_mirage': {'zipline_loop': 96, 'ability_tornado': 16, 'ui_main_menu': 8, 'jump_start': 26},
    'hero_unicorn': {'zipline_attached_loop': 103},
    'hero_ghost': {'slide_getup': 16},
}

# No moving contacts are allowed. Compare the visible length of the remaining
# seated crown crossings as well, so a change cannot simply hide them in the base.
EXPOSURE_LIMITS = {
    # Total velvet, total fur, rear velvet, rear fur. Keep Ivy's velvet check.
    ('hero_bebop', 'ability_generic_cast'): (1142., 554., 449., 60.),
    ('hero_nano', 'jump_start'): (168., 657., 91., 75.),
    ('hero_tengu', 'zipline_loop'): (0., np.inf, 0., np.inf),
}
# Total object crossing, rear three, worst instant, worst rear instant.
# Include seven intermediate samples per interval to catch brief peaks.
OBJECT_LIMITS = {
    ('hero_bebop', 'ability_generic_cast'): (12256., 3742., 102., 38.),
    ('hero_nano', 'jump_start'): (1834., 1062., 59.2, 23.5),
}
# A smaller overall crossing can still hide a worse puncture in the velvet.
# Limit the visible stud or ear total and peak separately over the same poses.
DETAIL_LIMITS = {
    'hero_bebop': (67., 19.5),
    'hero_nano': (108., 18.),
}
STRESS = {key for key, _ in EXPOSURE_LIMITS} | {'hero_mirage', 'hero_bookworm', 'hero_necro', 'hero_nurse', 'hero_unicorn', 'hero_ghost'}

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


def frames(doc, read, clip, divisions=1):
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
    if divisions > 1:
        subkeys = clock[:-1, None] + np.diff(clock)[:, None] * np.arange(divisions) / divisions
        clock = np.append(subkeys.ravel(), clock[-1])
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


def scene(doc, read, active, suffix='', key=None):
    selected, ears = [], []
    joints = [doc['nodes'][j]['name'] for j in doc['skins'][0]['joints']]
    cable = joints.index('headCable_jiggle') if key == 'hero_bebop' else None
    shoulder = np.array([name.startswith(('shoulder', 'armUpperAtClavicle')) for name in joints])
    ear = np.array([name.startswith(('cat_ear_0_', 'cat_ear_1_')) for name in joints])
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
            if key == 'hero_bebop':
                # The original vertices and physics stay in the model. No rendered
                # face can follow the rear cable, even at full jiggle displacement.
                follows_cable = ((joint == cable) & (weight > 0)).any(axis=1)
                check(not follows_cable[faces[live]].any(), 'Visible rear cable on Bebop')
                # Classify each triangle by mean influence from the plates and upper arm.
                influence = (shoulder[joint] * weight).sum(axis=1)
                selected.append(influence[faces[live]].mean(axis=1) > .5)
            elif key == 'hero_nano':
                selected.append(np.full(live.sum(), name == 'cat_v2'))
                influence = (ear[joint] * weight).sum(axis=1)
                ears.append(influence[faces[live]].max(axis=1) > .01)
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

    obstacle = np.concatenate(selected) if selected else None
    return cap, faces, deform, obstacle, np.concatenate(ears) if ears else None


def stud_faces(body, faces, shoulder, center):
    """Locate the cap and shaft on the retracted plate at the last cast key."""
    # Identify the stud once in head space, then track the same triangles.
    xyz = body[faces].mean(axis=1) - center
    radial = np.linalg.norm(xyz[:, :2] - [2.56, 1.74], axis=1)
    stud = shoulder & (xyz[:, 2] > 7.3) & (radial < 1.5)
    check(stud.sum() == 144, 'Review the shoulder stud selection')
    return stud


def check_weapon(doc, read, clip, joints, bind, head, cap, moving, pivot, tip, travel, weights):
    """Stress the optional front gun separately from the normal cast geometry."""
    _, faces, deform, _, _ = scene(doc, read, {'bebop_gun_front_model'})
    trials = [cap]
    for angle in np.arange(48) * np.pi / 24:
        delta = rotation(pivot, tip, travel, angle) - np.eye(3)
        trials.append(cap + weights * ((cap - pivot) @ delta.T))
    points = np.stack(trials)[:, np.unique(moving)]
    lo, hi = points.min((0, 1)), points.max((0, 1))
    poses = frames(doc, read, clip, 32)
    check(len(poses) == 641, 'Missing front gun cast samples')
    contacts = 0
    for pose in poses:
        transforms = pose[joints] @ bind
        body = deform(np.linalg.inv(transforms[head]) @ transforms)[:, [2, 0, 1]] / .0254
        code = (body < lo).astype(np.uint8) + 2*(body > hi).astype(np.uint8)
        outside = np.bitwise_and.reduce(code[faces], axis=1).any(axis=1)
        if not outside.all():
            tree = Tree(body[faces[~outside]])
            contacts += int(any((tree.hit(p, moving) >= 0).any() for p in trials))
    print('Bebop optional front gun:', contacts, 'affected times in', len(poses),
          'cast poses at neutral and 48 full swings', flush=True)
    return contacts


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
    cap, faces, deform, selected, ears = scene(doc, read, active, suffix, key)
    # Match exported positions, vertex order, swing weights and packed triangles.
    cap = cap[:, [2, 0, 1]] / .0254
    check_skin(content, ctrl, fit, suffix, cap)
    skeleton = doc['skins'][0]
    joints = skeleton['joints']
    head = [doc['nodes'][j]['name'] for j in joints].index(fit['bone'])
    bind = read(skeleton['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    vertices, _, crown, band, pom, weights = template(fit['profile'])
    check(len(vertices) == len(cap), 'Review cap topology')
    mobile = weights[crown, 0].max(axis=1) > .01
    moving = np.vstack((crown[mobile], pom))
    fixed = crown[~mobile]
    hat = Tree(cap[np.vstack((crown, band, pom))])
    swings = []
    if key in STRESS:
        pivot, tip, travel, _ = mechanism(kvread.loads(blocks['PHYS'])['m_pFeModel'], suffix)
        for angle in np.arange(12) * np.pi / 6:
            delta = rotation(pivot, tip, travel, angle) - np.eye(3)
            swings.append(cap + weights * ((cap - pivot) @ delta.T))
    points = np.stack([cap, *swings])[:, np.unique(moving)]
    lo, hi = points.min((0, 1)), points.max((0, 1))
    clips = {a['name']: a for a in doc['animations']}
    check(clips.keys() == CASES[key].keys(), 'Missing animation')
    for label, count in CASES[key].items():
        target = OBJECT_LIMITS.get((key, label))
        # Catch the brief shawl contact just after the first slide recovery key.
        divisions = 8 if target or key == 'hero_ghost' else 1
        if target:
            check(selected is not None and selected.any(), 'Missing moving obstacle')
        if (target and key == 'hero_bebop'
                and check_weapon(doc, read, clips[label], joints, bind, head, cap,
                                 moving, pivot, tip, travel, weights)):
            yield key + ' front gun'
        poses = frames(doc, read, clips[label], divisions)
        check(len(poses) == (count-1)*divisions+1, 'Unexpected key count for '+label)
        if target:
            detail = np.zeros(len(poses))
            if key == 'hero_bebop':
                final = poses[-1, joints] @ bind
                body = deform(np.linalg.inv(final[head]) @ final)[:, [2, 0, 1]] / .0254
                mask = stud_faces(body, faces, selected, fit['center'])
            else:
                check(ears is not None and ears.sum() == 1405 and selected[ears].all(),
                      'Review the shoulder cat ear selection')
                mask = ears
        intermediate = intermediate_forced = 0
        collisions = pom_hits = face_hits = 0
        forced = forced_pom = worst_sum = 0
        lengths = np.zeros((3, 8))
        obstacle = np.zeros((len(poses), 2, 8)) if target else None
        limit = EXPOSURE_LIMITS.get((key, label))
        for i, pose in enumerate(poses):
            transforms = pose[joints] @ bind
            body = deform(np.linalg.inv(transforms[head]) @ transforms)[:, [2, 0, 1]] / .0254
            # Exclude triangles entirely outside the moving part's bounding box.
            code = (body < lo).astype(np.uint8) + 2*(body > hi).astype(np.uint8)
            outside = np.bitwise_and.reduce(code[faces], axis=1).any(axis=1)
            if limit is not None:
                # Off-screen intersections can be hidden by unrelated equipment.
                # Use the whole posed body as an occluder, including the cat.
                full = Tree(body[faces])
                rays = exposure.views(transforms[head])
                for index, group in enumerate((moving, fixed, band)):
                    crossing = group[full.hit(cap, group) >= 0]
                    if i % divisions == 0:
                        lengths[index] += exposure.projected(full, hat, cap[crossing], rays)
                    if target and index > 0:
                        obstacle[i, index-1] = exposure.projected(full, hat, cap[crossing], rays, selected)
                    if target and index == 1:
                        detail[i] = exposure.projected(full, hat, cap[crossing], rays, mask).sum()
            if not outside.all():
                tree = Tree(body[faces[~outside]])
                hits = tree.hit(cap, moving) >= 0
                trials = [tree.hit(p, moving) >= 0 for p in swings]
                if i % divisions:
                    intermediate += int(hits.any())
                    intermediate_forced += int(np.any(trials))
                    continue
                collisions += int(hits.any())
                face_hits += int(hits.sum())
                pom_hits += int(hits[-len(pom):].any())
                if swings:
                    trials = np.vstack(trials)
                    forced += int(trials.any())
                    forced_pom += int(trials[:, -len(pom):].any())
                    worst_sum += int(trials.sum(axis=1).max())
        if swings:
            print(key + suffix, label, forced, 'forced contacts,', forced_pom,
                  'forced pom keys,', worst_sum, 'summed worst counts', flush=True)
        print(key + suffix, label, collisions, 'moving contacts,', pom_hits,
              'pom contacts in', count, 'key times,', face_hits, 'triangle crossings', flush=True)
        if divisions > 1:
            print(key, label, intermediate, 'neutral and', intermediate_forced,
                  'forced contacts between keys in', len(poses)-count, 'additional poses', flush=True)
        if limit is not None:
            print(key, label, 'projected units across eight views, loose, fixed, fur',
                  lengths.sum(axis=1).round(2), 'rear three', lengths[:, 3:6].sum(axis=1).round(2),
                  flush=True)
            rear = lengths[:, 3:6]
            totals = (lengths[:2].sum(), lengths[2].sum(), rear[:2].sum(), rear[2].sum())
        failed_detail = False
        if target:
            total, peak = DETAIL_LIMITS[key]
            failed_detail = detail.sum() > total or detail.max() > peak
            if key == 'hero_bebop':
                # Keep the retracted stud out of the velvet at every authored key.
                failed_detail |= detail[::divisions].any()
            print(key, label, 'stud' if key == 'hero_bebop' else 'ears',
                  'fixed velvet total and peak', np.round([detail.sum(), detail.max()], 2),
                  'peak index', detail.argmax(), 'affected times', np.count_nonzero(detail), flush=True)
            all_views = obstacle.sum(axis=(1, 2))
            rear_views = obstacle[:, :, 3:6].sum(axis=(1, 2))
            measured = (all_views.sum(), rear_views.sum(), all_views.max(), rear_views.max())
            print(key, label, 'obstacle totals and peaks (all, rear)', np.round(measured, 2),
                  'peak indices', all_views.argmax(), rear_views.argmax(),
                  'key-only velvet and fur', obstacle[::divisions].sum(axis=(0, 2)).round(2),
                  flush=True)
        if (failed_detail or collisions or forced or intermediate or intermediate_forced
                or (target and any(a > b for a, b in zip(measured, target)))
                or (limit is not None and any(a > b for a, b in zip(totals, limit)))):
            yield key + suffix + ' ' + label


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vpk', type=Path)
    args = parser.parse_args()
    exposure.self_check()
    package = Models(args.vpk)
    fits = json.loads((Path(__file__).resolve().parents[2]/'source/fits.json').read_text())
    with tempfile.TemporaryDirectory() as folder:
        failed = [name for key in CASES for name in audit(package, Path(folder), key, fits[key])]
    check(not failed, 'Review contacts in ' + ', '.join(failed))
