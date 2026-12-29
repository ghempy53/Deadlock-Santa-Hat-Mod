"""Compare the R13 release with merged R12, including animated hat draw streams."""
import argparse
import math
import hashlib
import json
from pathlib import Path

from verify_swing import drape, hat, placement, Models, check, kvread, mechanism, rigid, s2, skin, worker


BASE = 'a277a74224d17713f6f382f2840adcd4c90c8796df36a84b62eda8a12867c7ce'
CHANGED = {'hero_bebop', 'hero_nano'}

# Keep all 17 placements, including Rat King's primary and shoulder mouse.
SWING_FITS = {
    ('hero_baba', ''), ('hero_punkgoat', ''), ('hero_tengu', ''), ('hero_krill', ''),
    ('hero_viscous', ''), ('hero_orion', '_owl'), ('hero_forge', '_carry'),
    ('hero_ratking', '_mouse'), ('hero_necro', ''), ('hero_unicorn', ''),
    ('hero_mirage', ''), ('hero_ratking', ''), ('hero_nurse', ''),
    ('hero_magician', ''), ('hero_bookworm', ''),
} | {(key, '') for key in CHANGED}


def check_hat(before, after, key, fit):
    # Recreate only the hat from the R12 joints. Bound the allowed changes to
    # positions, normals and tangents of the seat, plus the derived mesh bounds.
    ctrl = kvread.loads(dict(before)['CTRL'])
    cap, = [m for m in ctrl['embedded_meshes'] if m['m_Name'] == skin.NAME]
    start = cap['m_vertexBuffers'][0]['m_nBlockIndex']
    data = kvread.loads(before[cap['m_nDataBlock']][1])
    bone, tip = data['m_skeleton']['m_bones']
    geometry = hat.mesh(fit['profile'])
    fitted = drape.apply(*geometry, fit)
    _, streams = skin.cap(cap['m_nMeshIndex'], start, bone, tip, fit, geometry, fitted)
    expected = before[:start] + streams + before[start+len(streams):]
    check(after == expected, 'Unexpected model or hat data changed for ' + key)
    check(before[start+1] == after[start+1], 'Topology changed for ' + key)
    a, b = before[start][1], after[start][1]
    check(len(a) == len(b) and a != b, 'Expected a refitted cap for ' + key)
    for u, v in zip(rigid.SKINNED.iter_unpack(a), rigid.SKINNED.iter_unpack(b)):
        check(u[3:5] == v[3:5] and u[6:] == v[6:], 'UVs or skinning changed for ' + key)
        # The first blended ring shares normals with the reshaped fixed row.
        weight = sum(w for j, w in zip(u[-8:-4], u[-4:]) if j == 1)
        if weight:
            check(u[:3] == v[:3], 'Moving vertex shifted for ' + key)
        if weight > 1:
            check(u[5] == v[5], 'Loose fabric shading changed for ' + key)

    phys = kvread.loads(dict(after)['PHYS'])
    pivot, end, _, _ = mechanism(phys['m_pFeModel'], '')
    anchors = placement.anchor_points(fitted, geometry[1], fit)
    check(all(math.dist(x, y) < .0001 for x, y in zip((pivot, end), anchors)),
          'Wrong pivot or tip for ' + key)


def clearance(package, folder, fits):
    """Use the actual swing worker and draw weights from the candidate."""
    failures = []
    for key, suffix in sorted(SWING_FITS):
        result = worker((package, folder, key, fits[key], 32, [0., .25, .5, .75, 1.],
                         False, False))[key + suffix]
        check(result['samples'] == 128, 'Incomplete swing sample for ' + key + suffix)
        if result['hits'] or result['sweep_gap'] <= 0:
            failures.append(key + suffix)
    check(not failures, 'Review swing clearance on ' + ', '.join(failures))
    print('All 17 fits clear at 128 deflections each with positive pom bounds.')


def compare(base, candidate, folder):
    check(hashlib.sha256(base.read_bytes()).hexdigest() == BASE, 'Expected the merged R12 VPK')
    old, new = Models(base), Models(candidate)
    check(old.directory.keys() == new.directory.keys() and len(old.directory) == 57,
          'Resource inventory changed')
    fits = json.loads((Path(__file__).resolve().parents[2] / 'source/fits.json').read_text())
    expected = {fits[key]['path']: key for key in CHANGED}
    changed = {path for path in old.directory if old.read(path) != new.read(path)}
    check(changed == expected.keys(), f'Unexpected revision paths {changed ^ expected.keys()}')
    for path, key in expected.items():
        before, after = [list(s2.blocks(pkg.read(path))) for pkg in (old, new)]
        check_hat(before, after, key, fits[key])
    print('55 identical resources. Only two hat fits and their bounds changed. Moving positions preserved.')
    clearance(new, folder, fits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('folder', type=Path, help='Full model export of the candidate')
    args = parser.parse_args()
    compare(args.base, args.candidate, args.folder)
