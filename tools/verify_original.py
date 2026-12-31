"""Verify the packed VPK against the player's unmodified models at all LODs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import build
import kvread
import model
import s2
import skin
import wraith

check = build.check
HAT_PATHS = {model.MATERIAL+'_c'} | {
    'materials/santahats/cap_'+name+'.vtex_c' for name in ('color','normal','black','white')
}


# v6 benchmark, including everything that can affect the shared surface.
LOCKED = {
    'models/heroes_wip/artist/artist.vmdl_c': '54c377c115bf8eacbdc3a346d1587cb93d713a40207fd16c124976e66ca5c9f4',
    'materials/santahats/cap.vmat_c': '8866d73f53171e43fca583174c743fb337adb8fa99d4d577e615dc78aaa3bd7c',
    'materials/santahats/cap_black.vtex_c': '3f29f6d3bb94cd92404f828623e92282d52d96561e36ad6e9fef8fb0ada9046d',
    'materials/santahats/cap_color.vtex_c': '413177dc0f6388dbf7b699e04f551e12589f476ec08a2746eb917cfd6cb8c4c2',
    'materials/santahats/cap_normal.vtex_c': 'e9214de9bcd713f00c7bdfe8cb2f91181a62b6412e4572c6d176e8d19d9ac974',
    'materials/santahats/cap_white.vtex_c': 'ef6175642f6e7be5825b86f9a67acca183368b8251e68d33008854813719b343',
}

# Independently reviewed triangle masks, not the builder's stream digests.
# An empty tuple indicates a dedicated hat draw with no other surfaces.
HEADWEAR = {
    'models/heroes_wip/ratking/ratking.vmdl_c': ('ratking_model', 2, (
        'd57789dced389b634ad1dd18dfdbdc3af29f7326675c8b650dba67976d718d30',
        '8a1d42f7d56136fc9966f69070b9c96aa76954002633c8b68864190a0677a63a',
        '17a78f819fa119ddc26c4330a33cf3985c2cba7546b2aa902b17ca6d2950efff',
        'a7202fec3a6dbc9a18b1bbadfe39628a6907f013f1675d008b8187839dce22f8')),
    # Only the two bun clusters on necro_hair. Both face meshes stay intact.
    'models/heroes_wip/necro/necro.vmdl_c': ('necro', 1, (
        '1b4db86fb8b4e77dfc99a6e12834f5e0d03f27e1c29bf1f31dfb46d9f1b4f199',
        '9dc40e3c8c7fd9461ff7cad0f78dd269429d84af84421979dc851868ebf661c9',
        'ea262ac119a9b4eaab0346e3655f323fca7b8846972edcff952d05940b260340',
        '240bb1dd584800020fd230172e734a6d84e830ffb4cf4720542b454efb63620c')),
    'models/heroes_wip/drifter/drifter.vmdl_c': ('drifter_model', 0, (
        '226aa47e3c5e482650824191f99122fdfd541238bea6bf5d3daf0b97824d9798',
        'acdd5eea2a0ac0319dabf4c82e3f8518a3ed7262e3aa1018b73ad8bcbcddb9da',
        '7b3a13a4be5fbbc9e883859c12ae75262ebf7cf5f8f2648e867f7f37e47f5bc5',
        '61003ef42f9c7a517ba251b4a976ac2a088aa9d8a458476ce98df7736b68b5b6')),
    'models/heroes_wip/ivy/ivy.vmdl_c': ('ivy', 1, (
        '79dab0325354c1b5a4043283d43434268f3b32a1783d86cdd5a4ef2aed5b0114',
        'cc524779fb3a0edad0a646c3a5de0ee1a8d968b7116773458ba2875f662546fb',
        'd51836ba8e0e76c0a4466855933b04ae412bf7a9c200ccad7cdd20929d426620')),
    'models/heroes_staging/digger/digger.vmdl_c': ('hat', 0, ()),
    'models/heroes_wip/inferno/inferno.vmdl_c': ('hat', 0, ()),
    'models/heroes_staging/warden/warden.vmdl_c': ('hat', 0, (
        'd5c7292609fa3cb6e5dd8bad03923a420fe9187b701405783eab68c728396b2d',
        'ca1db4fcc8289e992fc93459804a0d60d738ec74a5c3a86d5ee5e82139a22b7c',
        'a16dcce6d778ae5ee6ac050d07d41de733fc35482c786bee8abb009646a01a0a',
        '489e185e9cdd4069b55b598446959fb24790642686fb4cdb4fbe92385aee74fd')),
    'models/heroes_staging/astro/astro.vmdl_c': ('body', 1, (
        'dfd523415dbc69732a427b952100e0582a5700fafd4b717366e354eca876b301',
        '0ad58059b1c8e6e3ab1015643a98cb2fcf988c13181f7a4a85f73fb9b709e016',
        '267b48dbc20429c18d2a108b7a91f5d161c08d34f57895f3a49e93e7654d74a3',
        'ab30544c98799c0c66e271e94456f7cdba38188f29940b7d3d9d8ee5ae61d744')),
    'models/heroes_staging/magician_v2/magician.vmdl_c': ('magician_body', 0, (
        'a0e064ec53954727258fc5b4b40c1c7c8a9be990ee2267146fb47d50c81c9aaf',
        '23819e0f30c6277d52c3c5c8cebef56414b110553cdad734b350dbfa036074af',
        'ad5461bef675d0f3452646a4efb6aa6bd2a9f2d5f8ae708e30d128ebbde0d349',
        'd54305ec0a25f51d17c6f7436ac407181c71e23326dd0e7281b5e1162a91d20e')),
    'models/heroes_wip/doorman_v2/doorman.vmdl_c': ('doorman', 1, (
        '33f2a1ebed3d6873f2f23130ccbf348f58dde37d76e7856ad887fe0bf14ef458',
        'de97fb0c99eb2985d5a6d6fa39eef72383579e432304078e913ca8bda842d216',
        '990843470c9e8e9875adca8324e1d28d617018672cfe9b47c2fe7346cfc16c9e',
        'ed3c7fe23b25c7fa095f3b04df2cb61cb476e65d393ffe64ba90a11a2b2893f6')),
}


# Independent draw masks. Only the listed islands can collapse to zero.
TRIMS = {
    'models/heroes_staging/bebop/bebop.vmdl_c': ('body', {
        # Connected components containing headCable_jiggle weights, 360 / 108 / 34 faces.
        4: (4, 'bebop_head.vmat', (
            '8bb4f39eb33560002701d4e306a52ba52bfa0088d69538936ebb1cfb12600149',
            'a7bd9e3b2df81c47db3955cfa788c92b8dbf3a9f0db89c3c36ae879a46cf3d1f',
            '6a9e4c26fd4730a000f10d11ce5aa6a829d415e6bd64361606e604becdc49bc6',
        )),
    }),
    'models/heroes_wip/geist/geist.vmdl_c': ('ghost', {
        3: (3, 'geist_clothes.vmat', (
            'cb062fd54be784cb5f95c419b7461b231cd0e166b9d27132e11d3f7925e69dca',
            '5d118ef8e5e06fceea7a6e5b9fff9e52c7f9dd16cae8999e3dc436fd7f6519cb',
            '46342510babc5bd81c70a69371d0bdbf05401c6d6f1d7976003b02d7af14b485',
        )),
    }),
    'models/heroes_wip/bookworm/bookworm.vmdl_c': ('head', {
        0: (0, 'boomworm_upper.vmat', (
            '8246f751d0b68a934601f08f27174423528a706c9e8beaca4b4eb41e5949436e',
            '9dbd4f5edd9464ddde0589b5f3a12e51a7c9af07175df3623b9fa9e966ccf215',
            'd8c3737d36ffddd4023dc8ad05ddb80615ffc2747bdb9e4107c222c603eabed2',
            'e88d13bf4386203aed8beb9abd49082c44a478af131057c699de2de643906e91',
        )),
        2: (0, 'bookworm_hair.vmat', (
            '26690478bd3292417a4a695f6acc25a55f24e8fbdfbee70cf5501f31d8a782ab',
            '7e7320a14f3d30aa76cef575a40c37fa8dd122ac4c4f1d319c5b1e8a56f6c0b2',
            'f4441103d8ef4039fcd4f3d00af993ad118d2789462f7a566bbb7f8995f1e74c',
            'd5ace08e58048fa99327b3781589a5eae428715c8a199fdbc90900f53eaa89d8',
        )),
    }),
    'models/heroes_wip/unicorn/unicorn.vmdl_c': ('unicorn_body', {
        3: (3, 'unicorn_vc.vmat', (
            '3113f29c962316f966ca6f9484f99325334063572d9cac55551a7cb09530524f',
            '067daecff0d22ee21d3a2e03a6941756bc39660aaeee2e6b37f16ed8001d4c09',
            '7614500601503027f5f1b0d17c4defe048cea2e156d254d08f7d7f4179f81432',
            '45cd39b7ce87d34a9ee685a95aa69213ff30a5ca994cb036f4afa563a9c6589e',
        )),
        4: (4, 'unicorn_hair.vmat', (
            '959da892792c8383daea5a6e5d59df6348af0f58c7bf6ae92e308b49d4db1463',
            '2b1e35b934c9dbcf5c32d1110f398a1b7d199735e52a5016068c22d24dc0b398',
            '4ec7c6bdca5aa7db5ca43150b9100c2dea8d0823bd92a74a90b0bbe196bb2cc7',
            'e18403db0a96d303fc11fc85b86ab9a48a660aeace0bbb8021fb41d49a751ce0',
        )),
        5: (5, 'unicorn_clothes.vmat', (
            '7ead6ae9abee4a83c0437016f4259f5d6547104e5be528c680ee595f73498f17',
            '94aceb1e88a0fffc9c984a19b961b07b473f529c2b10d6644d1eda49a0ae5f5a',
            'aead813137080ff11f0f42dc52502174aff7f3b769a18cc2154de434d6c55164',
            '4d01bdac9c729c521652f4a3c5168d487a1f1e824fc0c09fe9ecfe81ae501e1c',
        )),
    }),
}


def check_selection(old, new, digest):
    import numpy as np
    check(old.shape == new.shape, 'Index count changed')
    hidden = np.any(old != new, axis=1)
    check(np.all(new[hidden] == 0), 'Nonzero replacement triangle')
    check(build.digest(hidden.tobytes()) == digest if digest else hidden.all(),
          'Triangle selection outside reviewed headwear')


def check_headwear(src, dst, expected, rule, first=0):
    base, target, masks = rule
    slot = 1 if base in ('necro', 'ratking_model') else 0
    check_draws(src, dst, expected, base, {target: (slot, None, masks)}, first)


def check_draws(src, dst, expected, base, targets, first=0):
    import numpy as np
    count, = {len(masks) or 4 for _, _, masks in targets.values()}
    slots = sorted({slot for slot, _, _ in targets.values()})
    names = [base] + [base+'_lod'+str(i) for i in range(1, count)]
    before, after = wraith.export(src, names), wraith.export(dst, names)
    for lod, name in enumerate(names):
        mesh, = [m for m in expected['embedded_meshes'] if m['m_Name'] == name]
        scene, = kvread.loads(src[mesh['m_nDataBlock']][1])['m_sceneObjects']
        calls = scene['m_drawCalls']
        check(len(before[name]) == len(after[name]) == len(calls) > max(targets), 'Missing draw')
        buffers = {slot: bytearray() for slot in slots}
        for i, ((p, t), (v, u)) in enumerate(zip(before[name], after[name])):
            check(np.array_equal(p, v), 'Headwear vertices changed')
            binding = calls[i]['m_indexBuffer']['m_hBuffer']
            if i in targets:
                slot, material, masks = targets[i]
                if material:
                    check(calls[i]['m_material'].endswith('/'+material), 'Wrong accessory draw')
                check(calls[i]['m_indexBuffer']['m_hBuffer'] == slot, 'Unexpected mask binding')
                if base == 'necro':
                    check(calls[i]['m_material'].endswith('/necro_hair.vmat'), 'Wrong hair draw')
                if base == 'ratking_model':
                    check(calls[i]['m_material'].endswith('/ratking_gear.vmat'), 'Wrong crown draw')
                check_selection(t, u, masks[lod] if masks else None)
            else:
                check(np.array_equal(t, u), 'Neighboring draw changed')
            if binding in buffers:
                buffers[binding].extend(u.astype('<u2').tobytes())
        # Check the entire stream including adjacent draws such as Paige's glasses.
        for j, (slot, raw) in enumerate(buffers.items()):
            stream = mesh['m_indexBuffers'][slot]
            offset = len(src) + first + lod*len(slots) + j
            check(len(raw) == stream['m_nElementCount'] * 2 and dst[offset][1] == raw,
                  'Alternate index stream mismatch')
            stream.update(m_nBlockIndex=offset, m_bMeshoptCompressed=False)


def check_visibility(original, packed, fit):
    from functools import reduce
    from operator import or_
    levels = reduce(or_, original['m_refLODGroupMasks'])
    start = len(original['m_refMeshGroupMasks'])
    groups = packed['m_refMeshGroupMasks'][start:]
    check(packed['m_refLODGroupMasks'][start:] == [levels]*len(groups), 'Missing hat LOD')
    # Alternate heads and forms on the reviewed inputs. All other primary hats
    # use the base mesh visibility, including Seven's no-gun variant.
    overrides = {'nano': 5, 'vampirebat': 12, 'chessmaster': 48, 'familiar_wip': 15}
    base = original['m_refMeshGroupMasks'][0]
    for i, (suffix, _) in enumerate(skin.placements(fit)):
        expected = ({'_owl': 2048, '_carry': 16, '_inflated': 2}.get(suffix, base)
                    if suffix else overrides.get(Path(fit['path']).stem, base))
        check(groups[i] == expected, 'Incorrect hat visibility '+suffix)


# Reviewed selections on the three stock clothing draws. Verify the actual
# rendered triangles without reusing the builder's connected-component filter.
FEDORA_MASKS = {
    'wraith_model': 'b6008ff81f8596187fe0bfc0bea690ed44b22559f7944f109e3f8c35c5a06e96',
    'wraith_model_lod1': '0894a5cd4ddcea2e2558dfecbd4ee668615633801d6650c66268a555b10d52d0',
    'wraith_model_lod2': '2e5ab757e7b159a96e01693a43a6a1b2a2a827d3ba6879e2010ed5d93a5e2b1d',
}


REM = 'models/heroes_wip/familiar/familiar_wip.vmdl_c'
# Rem's sleeping and menu meshes combine their seasonal caps with
# ordinary clothing. The watch glass shares the same index stream.
REM_ALTERNATES = (
    ('8inf_clothes_nosim', 0, (
        'af8f6ab2f9b8579f11c8531537e9b116212838b9876ee5d3782dcf7fdf5869a5',
        '22060bc4be6b60c5c960f18e012c8019bc76f717589bea83c8edb64422115899',
        '7f2e94a1ea75c75cb995603626860ae2e5b38678667bd74fd9911bbcf8ea66cb',
        '26cfa5d8daa08787c9eceda1cb6bcf548be17e6a0d1458b9a9dd9d213a8e8aa3')),
    ('8inf_clothes_no_shirt', 1, (
        '451eb6f01910d93ff8bce01537ef2ff7c0d99634b7b8eda7add331b0f73b7c73',)),
)
SEASONAL = {'clothes', 'clothes_lod1', 'clothes_lod2', 'clothes_lod3'}


def check_double_stream(src, dst, expected, seasonal):
    import numpy as np
    levels = sorted(SEASONAL) if seasonal else list(FEDORA_MASKS)
    before=wraith.export(src, levels)
    after=wraith.export(dst, levels)
    offset=len(src)
    for mesh in expected['embedded_meshes']:
        name=mesh['m_Name']
        if name not in levels:
            continue
        check(len(before[name])==len(after[name])==4,'Missing draw '+name)
        for j,((p,t),(v,u)) in enumerate(zip(before[name],after[name])):
            check(np.array_equal(p,v) and t.shape==u.shape,'Vertices or draw size changed '+name)
            if j<2:
                check(np.array_equal(t,u),'Stock draw changed '+name)
                continue
            hidden=np.any(t!=u,axis=1)
            check(np.all(u[hidden]==0),'Unexpected replacement triangles')
            if seasonal:
                check(hidden.all() and p[:,2].min()>49., 'Unexpected Rem hat surface')
            elif j==2:
                check(hidden.all() and p[:,2].min()>92.,'Unexpected hat cards')
            else:
                check(build.digest(hidden.tobytes())==FEDORA_MASKS[name],
                      'Wraith clothing outside the reviewed fedora changed')
            mesh['m_indexBuffers'][j].update(m_nBlockIndex=offset,m_bMeshoptCompressed=False)
            check(dst[offset][1]==u.astype('<u2').tobytes(),'Alternate index stream mismatch')
            offset+=1
    check(offset==len(src)+2*len(levels),'Missing headwear detail levels')


def compare(old,new,fit):
    src=list(s2.blocks(old))
    dst=list(s2.blocks(new))
    chess=fit['path']=='models/heroes_wip/chessmaster/chessmaster.vmdl_c'
    names=[skin.NAME+t for t,_ in skin.placements(fit)]
    if chess:
        names+=['santahats_board','santahats_held_n','santahats_held_b','santahats_held_q']
    count=len(names)
    rule=HEADWEAR.get(fit['path'])
    trim=TRIMS.get(fit['path'])
    indices = {wraith.PATH: 6, REM: 13}.get(fit['path'], 0)
    if rule:
        indices = len(rule[2]) or 4
    if trim:
        indices = sum(len(m) for m in {slot: masks for slot, _, masks in trim[1].values()}.values())
    check(len(dst)==len(src)+indices+count*3,'Unexpected resource block count')
    check([k for k,v in dst[len(src):]]==['MIDX']*indices+['MVTX','MIDX','MDAT']*count,'Unexpected new draw blocks')
    tally=Counter()
    for i,(tag,b) in enumerate(src):
        code,raw=dst[i]
        check(code==tag,'Stock block order changed')
        if tag not in ('CTRL','DATA','RERL','PHYS'):
            check(raw==b, f'Stock {tag} at block {i} changed')
            tally[tag]+=1
    before,after=dict(src),dict(dst)
    check(skin.dependencies(before['RERL'])+[model.MATERIAL]==skin.dependencies(after['RERL']),
          'Stock resource dependency changed')
    control=kvread.loads(after['CTRL'])
    extras=control['embedded_meshes'][-count:]
    del control['embedded_meshes'][-count:]
    expected=kvread.loads(before['CTRL'])
    if rule:
        check_headwear(src,dst,expected,rule)
        tally['headwear_streams']=indices
    elif trim:
        check_draws(src, dst, expected, *trim)
        tally['hair_streams']=indices
    elif indices:
        check_double_stream(src, dst, expected, fit['path']==REM)
        if fit['path']==REM:
            first = 8
            for alternate in REM_ALTERNATES:
                check_headwear(src, dst, expected, alternate, first)
                first += len(alternate[2])
        tally['seasonal_streams' if fit['path']==REM else 'fedora_streams']=indices
    check(control==expected,'Stock mesh bindings changed')
    check([s['m_Name'] for s in extras]==names,'Extra mesh name')
    original=kvread.loads(before['DATA'])
    packed=kvread.loads(after['DATA'])
    check_visibility(original,packed,fit)
    tally['full_hats']=sum(1 for _ in skin.placements(fit))
    for group in packed.get('m_materialGroups',[]):
        added=group['m_materials'].pop()
        check(added==skin.material_for(group),'Incorrect hat material variant')
    if chess:
        check(packed['m_refMeshGroupMasks'][-4:]==[64,2,4,8], 'Chess piece group mismatch')
        check(packed['m_refLODGroupMasks'][-4:]==[15]*4,'Missing chess piece detail levels')
        labels=['board_'+f+r for r in '1278' for f in 'abcdefgh']+['board_extra']*3
        ids=original['m_modelSkeleton']['m_boneName']
        palette=packed['m_remappingTable']
        check([ids[i] for i in palette[-35:]]==labels,'Chess piece joint assignment changed')
        check(packed['m_remappingTableStarts'][-4:]==[len(palette)-n for n in (35,3,2,1)],
              'Chess palette offset')
        del palette[-35:]
        tally['chess_hats']=35
    for key in ('m_refMeshGroupMasks','m_refLODGroupMasks','m_remappingTableStarts'):
        del packed[key][-count:]
    moving=sum(not row.get('rigid',False) for _,row in skin.placements(fit))
    del packed['m_remappingTable'][-(sum(1 for _ in skin.placements(fit))+moving):]
    if moving:
        for column in packed['m_modelSkeleton'].values():
            del column[-moving:]
    check(packed==original,'Stock material slots, bones, visibility or other model data changed')
    tally['models']+=1
    tally['meshes']+=len(control['embedded_meshes'])
    tally['materials']+=sum(len(g['m_materials']) for g in original.get('m_materialGroups',[]))
    return tally


def verify(package,inputs):
    paths={}
    for table,source in inputs:
        for entry in json.loads(table.read_text()).values():
            path=entry['path']
            check(path not in paths,'Duplicate model path')
            paths[path]=(entry,source)
    wanted=HAT_PATHS|set(paths)
    listing=subprocess.check_output([build.MODLOCK,'vpk','list',package],text=True,env=build.ENV)
    names=[line.strip().split(maxsplit=1)[1] for line in listing.splitlines() if line.strip()]
    check(set(names)==wanted and len(names)==len(wanted),'Unexpected override paths')
    totals=Counter()
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([build.MODLOCK,'vpk','unpack',package,td],env=build.ENV,check=True,stdout=subprocess.DEVNULL)
        for name,digest in LOCKED.items():
            check(build.digest((Path(td)/name).read_bytes())==digest,'Violet lock failed at '+name)
        for name,(fit,source) in sorted(paths.items()):
            if source.is_dir():
                data=(source/name).read_bytes()
            else:
                with zipfile.ZipFile(source) as z:
                    data=build.read_entry(z,name)
            check(build.digest(data)==fit['sha256'],'Source changed at '+name)
            try:
                totals.update(compare(data,(Path(td)/name).read_bytes(),fit))
            except Exception as exc:
                raise ValueError(name+' failed original model comparison') from exc
    print('Preserved original blocks and material slots',dict(totals))
    return totals


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('package',type=Path)
    args.add_argument('heroes',type=Path)
    args.add_argument('forms',type=Path)
    args.add_argument('utility',type=Path,nargs='?')
    opts=args.parse_args()
    inputs=[(build.ROOT/'source/fits.json',opts.heroes),(build.ROOT/'source/forms.json',opts.forms)]
    if opts.utility:
        inputs.append((build.ROOT/'source/utility.json',opts.utility))
    verify(opts.package,inputs)
