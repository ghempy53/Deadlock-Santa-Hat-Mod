"""Checks for the narrow headwear exception on Wraith."""
import unittest
from unittest.mock import patch

import numpy as np

import wraith


class FedoraTests(unittest.TestCase):
    def test_unknown_source_stops_before_export(self):
        with patch.object(wraith,'export') as export:
            with self.assertRaisesRegex(ValueError,'unreviewed source'):
                wraith.prepare(b'unreviewed')
            export.assert_not_called()

    def test_connected_clothing_survives_across_uv_seams(self):
        # The upper half of a garment sits entirely above the cutoff. Its
        # duplicate seam vertices still join it to the lower half.
        points=np.array([[0,0,80],[1,0,90],[0,1,91],
                         [1,0,90],[0,1,91],[1,1,92],
                         [0,0,95],[1,0,95],[0,1,95]],dtype=float)
        triangles=np.arange(9,dtype='<u2').reshape(-1,3)
        mask=wraith.hat_surfaces(points,triangles)
        np.testing.assert_array_equal(mask,[False,False,True])
        raw=triangles.tobytes()
        alt=wraith.alternate(triangles,mask)
        self.assertEqual(triangles.tobytes(),raw)
        self.assertEqual(alt,raw[:12]+bytes(6))
