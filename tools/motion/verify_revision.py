"""Compare the R14 release with merged R13, including animated hat draw streams."""
import argparse
import math
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from verify_swing import drape, hat, placement, Models, check, kvread, mechanism, rigid, s2, worker

import build

BASE = 'b2504e80b54128bde42bf5c117c93b8e94ccbb945b1e9e21d4d608a15b6625f4'
SHORTER = {'hero_bebop', 'hero_nano'}
CHANGED = SHORTER | {'hero_necro', 'hero_ghost', 'hero_unicorn', 'hero_bookworm'}

# Keep all 18 placements, including Rat King's primary and shoulder mouse.
SWING_FITS = {
    ('hero_baba', ''), ('hero_punkgoat', ''), ('hero_tengu', ''), ('hero_krill', ''),
    ('hero_viscous', ''), ('hero_orion', '_owl'), ('hero_forge', '_carry'),
    ('hero_ratking', '_mouse'), ('hero_necro', ''), ('hero_unicorn', ''),
    ('hero_mirage', ''), ('hero_ratking', ''), ('hero_nurse', ''),
    ('hero_magician', ''), ('hero_bookworm', ''),
} | {(key, '') for key in CHANGED}


def check_hat(before, after, key, fit):
    # Both models end in a cap draw. Extra hair masks can shift its block index.
    check([tag for tag, _ in after[-3:]] == ['MVTX', 'MIDX', 'MDAT'], 'Missing cap')
    check(before[-2] == after[-2], 'Topology changed for ' + key)
    a, b = (list(rigid.SKINNED.iter_unpack(blocks[-3][1])) for blocks in (before, after))
    check(len(a) == len(b) and a != b, 'Expected a refitted cap for ' + key)
    for u, v in zip(a, b):
        check(u[3:5] == v[3:5] and u[6:] == v[6:], 'UVs or skinning changed for ' + key)
    profile = fit['profile']
    geometry = hat.mesh(profile)
    fitted = drape.apply(*geometry, fit)
    if key in SHORTER:
        n = len(hat._crown(profile).points)
        m = len(hat._pom(profile).points)
        check(a[n:-m] == b[n:-m], 'Cuff changed for ' + key)
        cuff = max(v[2] for v in a[n:-m])
        old, new = [max(v[2] for v in cap[:n])-cuff for cap in (a, b)]
        check(new < .90*old, 'Crown still too tall for ' + key)
        drop = a[-1][2] - b[-1][2]
        check(drop > 0, 'Pom should hang lower for ' + key)
        print(f'{key} crest above fur {old:.3f} -> {new:.3f}, pom down {drop:.3f}')
    if key == 'hero_necro':
        n = len(hat._crown(profile).points)
        m = len(hat._pom(profile).points)
        check(min(v[0] for v in b[n:-m]) < min(v[0] for v in a[n:-m])-1.,
              'Graves needs more rear coverage')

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
    print(f'All {len(SWING_FITS)} fits clear at 128 deflections each with positive pom bounds.')


def compare(base, candidate, folder, heroes):
    check(hashlib.sha256(base.read_bytes()).hexdigest() == BASE, 'Expected the merged R13 VPK')
    old, new = Models(base), Models(candidate)
    check(old.directory.keys() == new.directory.keys() and len(old.directory) == 57,
          'Resource inventory changed')
    fits = json.loads((Path(__file__).resolve().parents[2] / 'source/fits.json').read_text())
    expected = {fits[key]['path']: key for key in CHANGED}
    changed = {path for path in old.directory if old.read(path) != new.read(path)}
    check(changed == expected.keys(), f'Unexpected revision paths {changed ^ expected.keys()}')
    with ZipFile(heroes) as stock:
        for path, key in expected.items():
            fit = fits[key]
            # Rebuild from the pinned stock model to include the derived bend rig,
            # draw bounds and reviewed alternates, independent of the export.
            raw = build.read_entry(stock, path)
            rebuilt = build.attach(raw, key, path, fit, hat.mesh(fit['profile']))[path]
            check(new.read(path) == rebuilt, 'Unexplained packed differences for ' + key)
            before, after = [list(s2.blocks(pkg.read(path))) for pkg in (old, new)]
            check_hat(before, after, key, fit)
    print('51 identical resources. Only the six requested hero models changed.')
    clearance(new, folder, fits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('folder', type=Path, help='Full model export of the candidate')
    parser.add_argument('--heroes', required=True, type=Path, help='Original hero archive')
    args = parser.parse_args()
    compare(args.base, args.candidate, args.folder, args.heroes)
