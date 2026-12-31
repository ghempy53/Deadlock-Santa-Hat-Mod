"""Exercise shared index streams and the boundaries of individual hat masks."""
import unittest
from unittest.mock import patch

import numpy as np

import hair
import headwear


class HeadwearTests(unittest.TestCase):
    def test_bebop_cable_preserves_hinge_and_rejects_a_joined_housing(self):
        # UV seam between the moving loop and its rigid end, then a separate hinge.
        xyz = np.array([[-2,0,106], [-1,1,105], [-1,0,103],
                        [-1,0,103], [-1,1,105], [1,0,100.5],
                        [0,0,101], [0,1,101], [1,1,100.5]], float)
        faces = np.arange(9).reshape(3, 3)
        np.testing.assert_array_equal(hair.bebop_cable(xyz, faces, 0), [True, True, False])
        xyz[6] = xyz[5]
        xyz[7, 2] = 95
        with self.assertRaises(ValueError):
            hair.bebop_cable(xyz, faces, 0)
        xyz[0, 2] = 105
        with self.assertRaises(ValueError):
            hair.bebop_cable(xyz, faces, 0)

    def test_tails_preserve_connected_scalp(self):
        xyz = np.array([[-8,0,82], [-5,1,82], [-6,0,80],
                        [-8,2,82], [-5,3,82], [-6,2,80],
                        [-6,2,80], [-5,3,82], [1,2,80]], float)
        # Coincident points on the UV seam connect the second lock to the scalp.
        faces = np.arange(9).reshape(3, 3)
        for select in (hair.celeste_tail, hair.celeste_bow, hair.paige_tail, hair.paige_tie):
            np.testing.assert_array_equal(select(xyz, faces, 0), [True, False, False])

    def test_geist_comb_keeps_earring_and_opposite_side(self):
        xyz = np.array([[1,-5,95], [1,-4,96], [2,-5,102],
                        [1,-5,94], [2,-4,95], [1,-5,88],
                        [1,5,95], [1,4,96], [2,5,102]], float)
        mask = hair.geist_pin(xyz, np.arange(9).reshape(3, 3), 0)
        np.testing.assert_array_equal(mask, [True, False, False])

    def test_rat_king_masks_only_detached_tall_points(self):
        # One spire, one low plate and one high part attached to a side rail.
        xyz = np.array([[48, 1, 95], [47, 2, 96], [48, 2, 115],
                        [51, 0, 95], [52, 0, 95], [51, 1, 97],
                        [51, 3, 96], [51, 2, 97], [51, 2, 112],
                        [51, 3, 96], [51, 10, 93], [50, 11, 95]])
        faces = np.arange(12).reshape(-1, 3)
        for lod in range(4):
            selected = headwear.millinery.crown_points(xyz, faces, lod)
            np.testing.assert_array_equal(selected, [True, False, False, False])

    def test_graves_buns_keep_scalp_and_connected_locks(self):
        # At a duplicated seam, the first strand enters a bun's sphere but
        # continues to the nape. Both isolated coils should disappear.
        xyz = np.array([[-8, 5, 86], [-9, 4, 85], [-7, 5, 85],
                        [-8, 5, 86], [-9, 6, 81], [-7, 6, 82],
                        [-9, 4, 88], [-7, 5, 89], [-8, 4, 89],
                        [-9, -4, 88], [-7, -5, 89], [-8, -4, 89],
                        [-8, 0, 88], [-7, 0, 87], [-9, 0, 88]], float)
        mask = headwear.graves_buns(xyz, np.arange(15).reshape(5, 3), 0)
        np.testing.assert_array_equal(mask, [False, False, True, True, False])

    def test_warden_chin_strap_survives_above_helmet_edge(self):
        # Two strap triangles meet at a duplicated seam above the cutoff.
        xyz = np.array([[1, 0, 94], [2, 1, 97], [3, 2, 98],
                        [2, 1, 97], [3, 2, 98], [4, 2, 99],
                        [0, 0, 97], [1, 2, 101], [1, 0, 109]], float)
        mask = headwear.warden(xyz, np.arange(9).reshape(3, 3), 0)
        np.testing.assert_array_equal(mask, [False, False, True])

    def test_nightcap_rejects_joined_clothing_and_extra_islands(self):
        xyz = np.array([[1, 0, 50], [2, 1, 55], [3, 2, 62],
                        [1, 0, 31], [2, 1, 32], [3, 2, 33]], float)
        ix = np.arange(6).reshape(2, 3)
        np.testing.assert_array_equal(headwear.nightcap(xyz, ix, 0), [True, False])
        for index, z in ((0, 40), (5, 61), (2, 59)):
            changed = xyz.copy()
            changed[index, 2] = z
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, 'nightcap'):
                headwear.nightcap(changed, ix, 0)

    def test_both_watch_glass_orders_survive(self):
        # Sleeping and menu clothes store the accessory on opposite sides
        # of the draw that contains the nightcap.
        stream = dict(m_nElementSizeInBytes=2, m_nElementCount=9,
                      m_bMeshoptCompressed=True, m_bCompressedZSTD=False, m_nBlockIndex=1)
        mesh = dict(m_nDataBlock=0, m_indexBuffers=[stream])
        blocks = [('MDAT', b''), ('MIDX', b'')]
        xyz = np.array([[1, 0, 50], [2, 1, 55], [3, 2, 62],
                        [1, 0, 31], [2, 1, 32], [3, 2, 33],
                        [3, 0, 22], [4, 1, 21], [5, 2, 21]], float)
        ix = np.arange(9, dtype='<u2').reshape(3, 3)
        for j in (0, 1):
            parts = [ix[:2], ix[2:]] if j == 0 else [ix[2:], ix[:2]]
            draws = [(xyz, part) for part in parts]
            calls = [dict(m_indexBuffer=dict(m_hBuffer=0, m_nBindOffsetBytes=0),
                          m_nBaseVertex=0, m_nStartIndex=i*parts[0].size,
                          m_nIndexCount=part.size, m_nVertexCount=len(xyz))
                     for i, part in enumerate(parts)]
            scene = dict(m_drawCalls=calls, m_meshlets=[], m_rtProxyDrawCalls=[])
            with self.subTest(draw=j), patch.object(headwear.kvread, 'loads',
                    return_value=dict(m_sceneObjects=[scene])):
                out = headwear.replacement(blocks, mesh, draws, j, headwear.nightcap, 0)
                expected = [bytes(6)+ix[1].tobytes(), ix[2].tobytes()]
                self.assertEqual(out, b''.join(expected if not j else reversed(expected)))
                calls[1]['m_nStartIndex'] += 1
                with self.assertRaisesRegex(ValueError, 'draw range'):
                    headwear.replacement(blocks, mesh, draws, j, headwear.nightcap, 0)
        np.testing.assert_array_equal(ix.ravel(), np.arange(9))
