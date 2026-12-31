"""Compare the Bebop cable fix with merged R14."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from verify_swing import Models, check, hat, kvread, s2, skin, worker

import build

BASE = '45febb8abc5e1d421814629a84365298aea4a27c80b70d7c74f17af4ac205951'
CHANGED = {'hero_bebop'}

# Keep all 18 placements, including Rat King's primary and shoulder mouse.
SWING_FITS = {
    ('hero_baba', ''), ('hero_punkgoat', ''), ('hero_tengu', ''), ('hero_krill', ''),
    ('hero_viscous', ''), ('hero_orion', '_owl'), ('hero_forge', '_carry'),
    ('hero_ratking', '_mouse'), ('hero_necro', ''), ('hero_unicorn', ''),
    ('hero_mirage', ''), ('hero_ratking', ''), ('hero_nurse', ''),
    ('hero_magician', ''), ('hero_bookworm', ''), ('hero_nano', ''), ('hero_ghost', ''),
} | {(key, '') for key in CHANGED}


def check_cable(before, after):
    """Account for three index overrides without accepting any new hat bytes."""
    first = len(before) - 3
    check([tag for tag, _ in before[first:]] == ['MVTX', 'MIDX', 'MDAT'], 'Missing R14 cap')
    check([tag for tag, _ in after[first:-3]] == ['MIDX'] * 3, 'Expected three cable masks')
    check(before[-3:] == after[-3:], 'Bebop hat changed')
    for i, block in enumerate(before[:first]):
        if block[0] != 'CTRL':
            check(after[i] == block, f'Bebop block {i} changed')

    # The embedded cap moves past the new streams. Only the head draw on each
    # body level may redirect its indices. verify_original checks the face masks.
    expected = kvread.loads(dict(before)['CTRL'])
    meshes = {m['m_Name']: m for m in expected['embedded_meshes']}
    for lod, name in enumerate(('body', 'body_lod1', 'body_lod2')):
        stream = meshes[name]['m_indexBuffers'][4]
        stream.update(m_nBlockIndex=first + lod, m_bMeshoptCompressed=False)
    cap = meshes[skin.NAME]
    cap['m_nDataBlock'] += 3
    for kind in ('m_indexBuffers', 'm_vertexBuffers'):
        for stream in cap[kind]:
            stream['m_nBlockIndex'] += 3
    check(expected == kvread.loads(dict(after)['CTRL']), 'Unexpected mesh binding change')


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
    check(hashlib.sha256(base.read_bytes()).hexdigest() == BASE, 'Expected the merged R14 VPK')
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
            check_cable(before, after)
    print('56 identical resources. Bebop keeps the complete R14 hat and original physics.')
    clearance(new, folder, fits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('folder', type=Path, help='Full model export of the candidate')
    parser.add_argument('--heroes', required=True, type=Path, help='Original hero archive')
    args = parser.parse_args()
    compare(args.base, args.candidate, args.folder, args.heroes)
