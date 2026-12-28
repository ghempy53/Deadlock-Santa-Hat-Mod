"""Guard the independent joints and tiny meshes on Solomon's board."""
import unittest

import numpy as np

import chess


class ChessTests(unittest.TestCase):
    def test_piece_channels(self):
        self.assertEqual([m for _,m,_ in chess.GROUPS], [64,2,4,8])
        self.assertEqual({chess.bone(key) for key in chess.BOARD},
                         {'board_'+f+r for f in 'abcdefgh' for r in '1278'})
        self.assertEqual([chess.bone(k) for _,_,keys in chess.GROUPS[1:] for k in keys],
                         ['board_extra']*3)

    def test_fitted_miniatures(self):
        vertices,faces = chess.miniature()
        self.assertLess(len(vertices)*len(chess.BOARD),65536)
        triangles = np.array(faces)[:,:3]
        for _,_,keys in chess.GROUPS:
            for k in keys:
                with self.subTest(piece=k):
                    v = np.array(chess.fitted(k))
                    self.assertEqual(len(v),len(vertices))
                    self.assertTrue(np.isfinite(v).all())
                    a,b,c = v[triangles,:3].transpose(1,0,2)
                    normal = np.cross(b-a,c-a)
                    self.assertGreater((normal*v[triangles,3:6].mean(axis=1)).sum(axis=1).min(),0)
