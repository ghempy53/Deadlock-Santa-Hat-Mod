"""Verify the hats exported independently from the packaged VPK using Source 2 Viewer."""
import argparse
import json
import os
from pathlib import Path
import re
from struct import Struct, unpack_from
import subprocess
import tempfile
import math
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'source'))
import hat
import placement
import drape
import skin


MESH = 'santahats_cap'
MATERIAL = 'materials/santahats/cap.vmat'
VERTICES = 3281
TRIANGLES = 5964
TEXTURES = {'g_tColor': 'cap_color.vtex', 'g_tNormalRoughness': 'cap_normal.vtex',
            'g_tAmbientOcclusion': 'cap_white.vtex', 'g_tTintMaskRimLightMask': 'cap_white.vtex',
            'g_tNprOutlineMask': 'cap_white.vtex', 'g_tNprTransmissiveColor': 'cap_black.vtex'}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def verify_glb(path, fit, suffix='', pieces=()):
    data = path.read_bytes()
    magic, version, size, length, kind = unpack_from('<4sIII4s', data)
    require((magic, version, size, kind) == (b'glTF', 2, len(data), b'JSON'), 'invalid GLB')
    doc = json.loads(data[20:20+length])
    size, kind = unpack_from('<I4s', data, 20+length)
    binary = memoryview(data)[28+length:]
    require(kind == b'BIN\0' and size == len(binary), 'invalid binary chunk')

    def values(i, shape, count):
        a = doc['accessors'][i]
        require((a['type'], a['count']) == (shape, count), 'unexpected accessor shape')
        view = doc['bufferViews'][a['bufferView']]
        code = {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}[a['componentType']]
        record = Struct('<' + {'VEC4':'4','VEC3':'3','MAT4':'16','SCALAR':''}[shape] + code)
        stride = view.get('byteStride', record.size)
        start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
        scale = {'B': 255, 'H': 65535}[code] if a.get('normalized') else 1
        for j in range(count):
            row = record.unpack_from(binary, start+j*stride)
            yield tuple(x/scale for x in row) if scale != 1 else row

    group = 'santahats_'+suffix if pieces else MESH+suffix
    nodes = [n for n in doc['nodes'] if 'mesh' in n and n['name'].endswith('.'+group)]
    require(len(nodes) == 1, 'expected a single hat node')
    node = nodes[0]
    mesh = doc['meshes'][node['mesh']]
    require(mesh['name'] == node['name'] and len(mesh['primitives']) == 1, 'unexpected hat mesh')
    prim = mesh['primitives'][0]
    attrs = prim['attributes']
    require(prim.get('mode', 4) == 4, 'hat is not a triangle mesh')
    if pieces:
        import chess
        points, faces = chess.miniature()
        count = len(points)*len(pieces)
        for attr in ('POSITION','NORMAL','TANGENT','TEXCOORD_0','JOINTS_0','WEIGHTS_0'):
            require(doc['accessors'][attrs[attr]]['count']==count, 'wrong chess '+attr+' count')
        joints = doc['skins'][node['skin']]['joints']
        joint_names = [doc['nodes'][n]['name'] for n in joints]
        bones = values(attrs['JOINTS_0'], 'VEC4', count)
        weights = values(attrs['WEIGHTS_0'], 'VEC4', count)
        positions = values(attrs['POSITION'], 'VEC3', count)
        indices = values(prim['indices'], 'SCALAR', len(faces)*3*len(pieces))
        for j,piece in enumerate(pieces):
            joint = joint_names.index(chess.bone(piece))
            for vertex in chess.fitted(piece):
                xyz = next(positions)
                target = (vertex[1],vertex[2],vertex[0])
                require(max(abs(a*.0254-b) for a,b in zip(target,xyz))<1.e-6, 'displaced hat on '+piece)
                active = [(i,w) for i,w in zip(next(bones),next(weights)) if w]
                require(active==[(joint,1.)], 'bad joint influence for '+piece)
            for tri in faces:
                for index in tri[:3]:
                    require(next(indices)[0]==j*len(points)+index, 'unexpected triangle on '+piece)
    else:
        for attribute in ('POSITION', 'TEXCOORD_0', 'NORMAL', 'TANGENT'):
            require(doc['accessors'][attrs[attribute]]['count'] == VERTICES, 'incorrect '+attribute+' count')
        indices = values(prim['indices'], 'SCALAR', TRIANGLES*3)
        require(all(0 <= i < VERTICES for (i,) in indices), 'out-of-range hat index')
        joints = doc['skins'][node['skin']]['joints']
        joint_names = [doc['nodes'][n]['name'] for n in joints]
        head = joint_names.index(fit['bone'])
        fixed = fit.get('rigid',False)
        if fixed:
            require('santahats_bend'+suffix not in joint_names,'rigid hat has a bend joint')
            bend = -1
        else:
            bend = joint_names.index('santahats_bend'+suffix)
            require(joints[bend] in doc['nodes'][joints[head]].get('children', []),'tip is not a child of head')
        joint_rows = values(attrs['JOINTS_0'], 'VEC4', VERTICES)
        weight_rows = values(attrs['WEIGHTS_0'], 'VEC4', VERTICES)
        expected = [0.]*VERTICES if fixed else hat.weights(fit['profile'])
        for j, (ids, weights) in enumerate(zip(joint_rows, weight_rows)):
            spring = round(255*expected[j])/255
            amount = sum(w for b,w in zip(ids,weights) if b==bend)
            require(all(b in (head,bend) or not w for b,w in zip(ids,weights)), 'unexpected influence')
            require(abs(sum(weights)-1)<1.e-5 and abs(amount-spring)<1.e-5, f'bad weight at {j}')
        v,t = hat.mesh(fit['profile'])
        fitted = drape.apply(v,t,fit)
        for src, row in zip(fitted,values(attrs['POSITION'],'VEC3',VERTICES)):
            x,y,z=src[:3]
            require(max(abs(a*.0254-b) for a,b in zip((y,z,x),row))<1.e-6,'bad fitted vertex')
        if not fixed:
            pivot,tip = placement.anchor_points(fitted,t,fit)
            skin=doc['skins'][node['skin']]
            matrices=list(values(skin['inverseBindMatrices'],'MAT4',len(joints)))
            inv=matrices[bend]
            # GLB matrices are column-major. Source X,Y,Z become glTF Z,X,Y.
            def to_bone(p):
                q=[p[1]*.0254,p[2]*.0254,p[0]*.0254,1]
                return [sum(q[c]*inv[4*c+r] for c in range(4)) for r in range(3)]
            require(math.hypot(*to_bone(pivot))<.0002,'bend pivot displaced')
            require(abs(math.hypot(*to_bone(tip))-math.dist(pivot,tip)*.0254)<.0002,'wrong lever arm')
    mat = doc['materials'][prim['material']]
    vmat = mat['extras']['vmat']
    require(vmat['Name'] == MATERIAL and vmat['ShaderName'] == 'pbr.vfx', 'unexpected hat material')
    for key, name in TEXTURES.items():
        require(Path(vmat['TextureParams'][key]).name == name, 'incorrect texture for '+key)
    image_id = mat['pbrMetallicRoughness']['baseColorTexture']['index']
    texture = doc['textures'][image_id]
    require(texture['name'] == TEXTURES['g_tColor'], 'wrong base color texture')
    image = doc['images'][texture['source']]
    if 'uri' in image:
        png = path.with_name(Path(image['uri']).name).read_bytes()
    else:
        view = doc['bufferViews'][image['bufferView']]
        png = binary[view.get('byteOffset', 0):]
    require(png[:8] == b'\x89PNG\r\n\x1a\n' and unpack_from('>II', png, 16) == (256, 256),
            'missing or invalid color atlas')


def verify(package, fits):
    import build
    import chess
    heroes = [h for h in fits if re.fullmatch('hero_[a-z0-9_]+', h)]
    import helpers
    require(len(heroes)==44 and set(fits)-set(heroes)==(set(build.FORMS)|set(helpers.MODELS)),
            'expected 44 heroes, four forms and four utility models')
    require(all(fits[k]['path']==v for k,v in helpers.MODELS.items()), 'Unexpected utility model')
    models = {f['path'] for f in fits.values()}
    require(len(models) == len(fits) and all(re.fullmatch(r'models/[a-z0-9_/-]+\.vmdl_c', p)
                                             for p in models), 'ambiguous model paths')
    viewer = [os.environ.get('S2V', 'Source2Viewer-CLI'), '-i', package]
    subprocess.run(viewer + ['--vpk_verify'], check=True)
    entries = subprocess.check_output(viewer + ['--vpk_list'], text=True).splitlines()
    names = [line.split()[0] for line in entries if line.strip()]
    expected = models | {MATERIAL+'_c'} | {'materials/santahats/'+name+'_c' for name in TEXTURES.values()}
    require(len(names) == len(expected) and set(names) == expected, f'package inventory mismatch {set(names)^expected}')
    with tempfile.TemporaryDirectory() as td:
        # Filter the export to the custom geometry so it can resolve all materials from this VPK alone.
        meshes=','.join(sorted({g[0] for g in chess.GROUPS} | {MESH+s for f in fits.values() for s,_ in skin.placements(f)}))
        result = subprocess.run(viewer + ['-o', td, '-e', 'vmdl_c', '--gltf_export_format', 'glb',
                                '--gltf_mesh_list', meshes, '--gltf_export_materials', '--threads', '4'],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if result.returncode or any(not (Path(td)/f['path']).with_suffix('.glb').is_file()
                                    for f in fits.values()):
            raise RuntimeError('Incomplete Source 2 Viewer export\n'+result.stdout[-3000:])
        if 'Failed to find shader "pbr.vfx"' in result.stdout:
            print('Local pbr.vfx shader unavailable. Checking material links and color atlas only.')
        for hero, fit in sorted(fits.items()):
            try:
                file=(Path(td)/fit['path']).with_suffix('.glb')
                for suffix,placement in skin.placements(fit):
                    verify_glb(file,placement,suffix)
                if hero=='hero_chessmaster':
                    for group,_,keys in chess.GROUPS:
                        verify_glb(file,fit,group[len('santahats_'):],keys)
                    print('Verified 32 board hats and three held variants, including their joints and material.')
            except Exception as exc:
                raise ValueError(f'{hero} failed export verification. {exc}') from exc
            print(f'{hero} -> {fit["bone"]}')
    count=sum(1 for f in fits.values() for _ in skin.placements(f))
    print(f'Verified {count} hat meshes, {VERTICES} vertices and {TRIANGLES} triangles each, '
          'bind transforms, joint weights, material links and color atlas.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('fits', type=Path)
    args = parser.parse_args()
    fits = json.loads(args.fits.read_text())
    fits.update(json.loads(args.fits.with_name('forms.json').read_text()))
    fits.update(json.loads(args.fits.with_name('utility.json').read_text()))
    verify(args.package.resolve(), fits)
