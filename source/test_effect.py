import unittest
import effect
import s2


class ParticleTests(unittest.TestCase):
    def test_reference_ids(self):
        self.assertEqual(s2.path_id('materials/particles/sequence_test/sequence_test.vtex'),0x3a21bc3218b6a9bc)
        self.assertEqual(s2.path_id('dev/helper/reflectivity_90b_color_tga_88186957.vtex'),0xedf586e15e87a9f5)

    def test_child_and_cp(self):
        for old in [None,'particles/abilities/inferno/inferno_hand_ambient.vpcf']:
            args = (3,old,6.6,[0,0,2],[5,15,0])
            d = effect.definition(*args)
            self.assertEqual(len(d.get('m_Children',[])),int(bool(old)))
            self.assertEqual(d['m_nMaxParticles'],1)
            self.assertEqual(d['m_Initializers'][0]['m_nControlPointNumber'],3)
            self.assertEqual(d['m_Operators'][0]['m_nControlPointNumber'],3)
            self.assertEqual(d['m_Operators'][1]['m_TransformInput']['m_nControlPoint'],3)
            self.assertAlmostEqual(d['m_Renderers'][0]['m_vecComponentScale']['m_vLiteralValue'][0],1.1)
            parts=dict(s2.blocks(effect.compile_particle(*args)))
            if old:
                self.assertIn(old.encode()+b'\0',parts['RERL'])
                self.assertEqual(d['m_Children'][0]['m_ChildRef'],old)
            self.assertIn(effect.MODEL.encode()+b'\0',parts['RERL'])

    def test_invalid_input(self):
        for cp,old,radius in [(0,None,6),(64,None,6),(2,'particles/santahats/foo.vpcf',6),(2,None,0)]:
            with self.assertRaises(ValueError):
                effect.compile_particle(cp,old,radius,[0]*3,[0]*3)
