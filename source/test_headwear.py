"""Exercise shared index streams and the boundaries of individual hat masks."""
import unittest
from unittest.mock import patch

import numpy as np

import headwear


class HeadwearTests(unittest.TestCase):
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
