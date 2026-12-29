"""Check all 35 miniature fits on Solomon's packaged GLB, including held variants.

Report visible crossings above the lower rolled hem. The vertex palette and
hat topology are separately checked against the package by verify_export.py.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

import verify_contacts as contacts
import chess


def check(folder, proposal=False):
    scan = contacts.compile_probe()
    path = (folder / contacts.FIT['hero_chessmaster']['path']).with_suffix('.glb')
    meshes = {}
    for label, _, p, t in contacts.unpack(path):
        meshes.setdefault(label, []).append((p,t))
    vertices, faces = chess.miniature()
    nv, nt = len(vertices), len(faces)
    if (nv, nt) != (203, 292):
        raise ValueError('Review ring indices for new miniature geometry')
    # 128 outside crown faces, two 8-triangle fans, five cuff strips
    # of 20 triangles, then the pom. Ignore concealed underside and seam.
    regions = np.full(nt, 'inside', dtype='U6')
    regions[:128] = regions[136:144] = 'crown'
    regions[164:204] = 'cuff'
    regions[244:] = 'pom'
    size = 240
    views = []
    for elevation in (0, 32, -28):
        for angle in range(0,360,15):
            az, el = np.radians([angle,elevation])
            c,s = math.cos(az),math.sin(az)
            x,z = math.cos(el),math.sin(el)
            views.append([[-s,c,0],[-z*c,-z*s,x],[x*c,x*s,z]])
    report = {}
    for group,_,pieces in chess.GROUPS:
        (p,t), = meshes[group]
        if len(p) != nv*len(pieces) or len(t) != nt*len(pieces):
            raise ValueError('Wrong number of chess caps in '+group)
        for i,key in enumerate(pieces):
            label = ('b' if key[-1] in '78' else 'w')+'_board_piece_'+key
            triangles = t[i*nt:(i+1)*nt]
            if triangles.min()<i*nv or triangles.max()>=(i+1)*nv:
                raise ValueError('Crossed piece boundaries on '+key)
            pts = p[i*nv:(i+1)*nv]
            if proposal:
                pts = np.array(chess.fitted(key))[:,:3]
            center = (pts.max(0)+pts.min(0))*.5
            span = np.linalg.norm(pts-center,axis=1).max()*2.2
            dirs = np.array(views)
            dirs[:,:2,:] *= size/span
            cap = np.ascontiguousarray(pts[triangles-i*nv]-center)
            body = np.ascontiguousarray(np.vstack([q[ix] for q,ix in meshes[label]])-center)
            out = np.empty((10000,7))
            n = scan(cap.ctypes.data,nt,body.ctypes.data,len(body),out.ctypes.data,len(out),
                     dirs.ctypes.data,len(dirs),size,span/size)
            if n < 0:
                raise ValueError('Excessive intersections on '+key)
            visible = out[:n][out[:n,6]>0]
            region = regions[visible[:,0].astype(int)]
            report[key] = {part:float(visible[region==part,5].sum())
                           for part in ('crown','cuff','pom')}
            report[key]['seated'] = bool(n)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--proposal', action='store_true')
    args = parser.parse_args()
    results = check(args.folder, args.proposal)
    print(json.dumps(results, indent=2))
    if not args.proposal:
        for piece, row in results.items():
            if not row['seated'] or any(row[k] for k in ('crown','cuff','pom')):
                raise ValueError('Review miniature contact on '+piece)
