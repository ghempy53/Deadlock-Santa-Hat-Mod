"""Compare the R9 release with merged R8, including hats sharing a model."""
import argparse
import hashlib
import json
from pathlib import Path

from verify_swing import Models, check, kvread, mechanism, s2, skin, worker


BASE = 'eb0a7d6cdd5952743b76cb11ccb7d32b80a54e4c43b313718dbf0c00b6007de4'
# Only the named draw may change. An empty suffix means the main fit.
CHANGED = {
    'hero_baba': '', 'hero_bebop': '', 'hero_punkgoat': '', 'hero_nano': '',
    'hero_tengu': '', 'hero_krill': '', 'hero_viscous': '',
    'hero_orion': '_owl', 'hero_forge': '_carry', 'hero_ratking': '_mouse',
}


def draw(content, suffix):
    blocks = dict(content)
    ctrl = kvread.loads(blocks['CTRL'])
    data = kvread.loads(blocks['DATA'])
    index, = [i for i, m in enumerate(ctrl['embedded_meshes'])
              if m['m_Name'] == skin.NAME + suffix]
    mesh = ctrl['embedded_meshes'][index]
    streams = tuple(content[buf['m_nBlockIndex']]
                    for field in ('m_vertexBuffers', 'm_indexBuffers') for buf in mesh[field])
    check(tuple(tag for tag, _ in streams) == ('MVTX', 'MIDX'), 'Unexpected draw streams')
    pivot, tip, travel, solver = mechanism(kvread.loads(blocks['PHYS'])['m_pFeModel'], suffix)
    return (streams, data['m_refMeshGroupMasks'][index], data['m_refLODGroupMasks'][index],
            tuple(pivot), tuple(tip), travel, solver)


def clearance(package, folder, fits):
    """Use the actual swing worker and draw weights from the candidate."""
    failures = []
    for key, suffix in CHANGED.items():
        result = worker((package, folder, key, fits[key], 32, [0., .25, .5, .75, 1.],
                         False, False))[key + suffix]
        check(result['samples'] == 128, 'Incomplete swing sample for ' + key + suffix)
        if result['hits'] or result['sweep_gap'] <= 0:
            failures.append(key + suffix)
    check(not failures, 'Review swing clearance on ' + ', '.join(failures))
    print('All ten fits clear at 128 deflections each with positive pom bounds.')


def compare(base, candidate, folder):
    check(hashlib.sha256(base.read_bytes()).hexdigest() == BASE, 'Expected the merged R8 VPK')
    old, new = Models(base), Models(candidate)
    check(old.directory.keys() == new.directory.keys() and len(old.directory) == 57,
          'Resource inventory changed')
    fits = json.loads((Path(__file__).resolve().parents[2] / 'source/fits.json').read_text())
    expected = {fits[key]['path']: key for key in CHANGED}
    changed = {path for path in old.directory if old.read(path) != new.read(path)}
    check(changed == expected.keys(), f'Unexpected revision paths {changed ^ expected.keys()}')
    protected = []
    for path, key in expected.items():
        before, after = [list(s2.blocks(pkg.read(path))) for pkg in (old, new)]
        for suffix, _ in skin.placements(fits[key]):
            a, b = draw(before, suffix), draw(after, suffix)
            check(a[1:3] == b[1:3], 'Visibility changed for ' + key + suffix)
            if suffix == CHANGED[key]:
                check(a[0] != b[0], 'No geometry change for ' + key + suffix)
            else:
                check(a == b, 'Protected draw or motion changed for ' + key + suffix)
                protected.append(key + suffix)
    check(len(protected) == 5, 'Missing shared attachments')
    print('47 identical resources. Preserved draws and motion:', ', '.join(protected))
    clearance(new, folder, fits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('folder', type=Path, help='Full model export of the candidate')
    args = parser.parse_args()
    compare(args.base, args.candidate, args.folder)
