"""Use a synthetic rig to check cosmetic-only changes through the real packer."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
import hat
import rigid
import skin
import os
import zipfile

import build
import s2
from test_ambient import HEADER, BODY


def rig():
    meta=dict(m_name='models/testing/rig.vmdl',m_modelInfo=dict(m_keyValueText=HEADER+BODY),
              m_refMeshes=[], m_refMeshGroupMasks=[1], m_refLODGroupMasks=[3],
              m_nDefaultMeshGroupMask=1, m_modelSkeleton=dict(m_boneName=['root','head'],
                    m_nParent=[-1,0],m_boneSphere=[1.,1.],m_nFlag=[0,0x3c80],
                    m_bonePosParent=[[0.,0.,0.],[0.,0.,58.]],
                    m_boneRotParent=[[0.,0.,0.,1.]]*2, m_boneScaleParent=[1.,1.]),
              m_remappingTableStarts=[0], m_remappingTable=[1])
    mesh=dict(m_attachments=[dict(value=dict(m_name='head_fx'))],m_hitboxsets=[],
              m_skeleton=dict(m_bones=[dict(m_boneName='head',m_parentName='root',
                                            m_invBindPose=[1,0,0,0,0,1,0,0,0,0,1,-58])]))
    ctrl=dict(embedded_meshes=[dict(m_nMeshIndex=0,m_Name='body',m_nDataBlock=1)])
    return s2.resource(1,[('DATA',s2.kv3(meta)),('MDAT',s2.kv3(mesh)),('MVTX',b'unmodified vertices'),
                          ('PHYS',skin.compress(dict(m_pFeModel=None))),('CTRL',s2.kv3(ctrl)),('RERL',s2.rerl(['materials/stock.vmat']))])


@unittest.skipUnless(os.environ.get('MODLOCK'), 'MODLOCK required')
class BuildTests(unittest.TestCase):
    def test_preservation(self):
        stock = [('MVTX',b'positions and UVs'),('MIDX',b'face triangles'),('MDAT',b'material slots'),
                 ('MRPH',b'expressions'),('ANIM',b'animation')]
        ctrl = {'embedded_meshes':[{'m_Name':'head'}]}
        build.verify_original(stock,stock,ctrl,ctrl)
        for i,(tag,raw) in enumerate(stock):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                altered = stock.copy()
                altered[i] = (tag,raw[:-1])
                build.verify_original(stock,altered,ctrl,ctrl)
        with self.assertRaises(ValueError):
            build.verify_original(stock,stock,ctrl,{'embedded_meshes':[]})

    def test_projectile_attachment(self):
        raw=s2.resource(1,[(t,v) for t,v in s2.blocks(rig()) if t!='PHYS'])
        path='models/testing/rig.vmdl_c'
        geometry=hat.mesh()
        fit=dict(path=path,sha256=build.digest(raw),bone='head',profile='standard',radii=[3.]*3,
                 center=[0,0,62],angles=[0,0,0],fall=125,rigid=True)
        result=build.attach(raw,'form_test',path,fit,geometry)
        blocks=list(s2.blocks(result[path]))
        self.assertNotIn('PHYS',dict(blocks))
        self.assertEqual(len(blocks[-3][1]),rigid.RIGID.size*len(geometry[0]))
        self.assertEqual(build.decode(blocks[0][1])['m_modelSkeleton']['m_boneName'],['root','head'])
        with self.assertRaises(ValueError):
            build.attach(raw,'form_test',path,dict(fit,rigid=False),geometry)

    def test_attachment(self):
        raw=rig()
        path='models/testing/rig.vmdl_c'
        geometry=hat.mesh()
        fit=dict(sha256=build.digest(raw),bone='head',profile='standard',radii=[6.5]*3,center=[0,0,62],angles=[0,90,0],path=path)
        result=build.attach(raw,'hero_test',path,fit,geometry)
        self.assertEqual(set(result),{path})
        blocks=list(s2.blocks(result[path]))
        self.assertEqual(blocks[2][1],b'unmodified vertices')
        self.assertEqual(blocks[1],list(s2.blocks(raw))[1])
        self.assertEqual(build.decode(blocks[0][1])['m_refLODGroupMasks'],[3,3])
        row=rigid.SKINNED.unpack_from(blocks[-3][1])
        x,y,z=geometry[0][0][:3]
        for actual,want in zip(row,(-6.5*y,6.5*x,62+6.5*z)):
            self.assertAlmostEqual(actual,want,places=5)
        weights=[(r[-8],r[-4:]) for r in rigid.SKINNED.iter_unpack(blocks[-3][1])]
        self.assertTrue(all(sum(w)==255 for i,w in weights))
        self.assertEqual(weights[-1],(1,(255,0,0,0)))
        self.assertEqual(weights[0],(0,(255,0,0,0)))
        self.assertTrue(any(w[1] > 0 for i,w in weights))
        phys=build.decode(dict(blocks)['PHYS'])['m_pFeModel']
        self.assertEqual(phys['m_nNodeCount'],2)
        self.assertEqual(phys['m_nStaticNodes'],1)
        self.assertEqual(phys['m_Rods'][0]['nNode'],[0,1])
        for key,value in [('bone','missing'),('sha256','wrong'),('radii',[1,0,1])]:
            with self.assertRaises(ValueError):
                build.attach(raw,'hero_test',path,dict(fit,**{key:value}),geometry)
        with self.assertRaises(ValueError):
            build.attach(raw,'hero_test','models/testing/wrong.vmdl_c',fit,geometry)
        with self.assertRaises(ValueError):
            build.attach(result[path],'hero_test',path,dict(fit,sha256=build.digest(result[path])),geometry)
        if os.getenv('S2V'):
            with tempfile.TemporaryDirectory() as td:
                file=Path(td)/'mock.vpk'
                build.pack(result,file)
                self.assertTrue(file.exists())
                with self.assertRaises(ValueError):
                    build.pack(result,file)

    def test_variants(self):
        for base,group,want in [(16,'head_@1_#&heropicker_head',48),
                                (7,'default_@3_#&head_ui',15),(1,'default_@1_#&inflated',1)]:
            meta=dict(m_refMeshGroupMasks=[base],m_meshGroups=['misc']*base.bit_length()+[group])
            self.assertEqual(skin.cap_group(meta),want)
        path='stock/hazev2_head_invis.vmat'
        group=dict(m_name='smoke',m_materials=['stock/hazev2.vmat',path])
        self.assertEqual(skin.material_for(group),path)
        self.assertEqual(skin.material_for(dict(group,m_name='default')),'materials/santahats/cap.vmat')

    def test_roster(self):
        path='models/testing/rig.vmdl_c'
        item={'m_strModelName':path[:-2],'m_eHeroDevelopmentState':'EHeroDevState_Release'}
        data={'hero_test':item,'hero_test_disabled':dict(item,m_bDisabled=True),
              'hero_debug':dict(item,m_eHeroDevelopmentState='EHeroDevState_DebugOnly')}
        with zipfile.ZipFile(BytesIO(),'w') as z:
            z.writestr(build.ROSTER,s2.resource(0,[('DATA',s2.kv3(data))]))
            with self.assertRaises(ValueError):
                build.roster(z)
            z.writestr(path,rig())
            self.assertEqual(build.roster(z),{'hero_test':path})
