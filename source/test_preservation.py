"""Reject subtle selection and visibility regressions without game files."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

import build
import drape
import hat
import headwear

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import verify_original as audit


class PreservationTests(unittest.TestCase):
    def test_selection_is_exact(self):
        before = np.arange(1, 10, dtype='<u2').reshape(3, 3)
        digest = build.digest(bytes([0, 1, 0]))
        after = before.copy()
        after[1] = 0
        audit.check_selection(before, after, digest)
        for wrong in ([0], [2], [0, 1], [0, 1, 2], []):
            altered = before.copy()
            altered[wrong] = 0
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                audit.check_selection(before, altered, digest)
        after[1] = [1, 1, 1]
        with self.assertRaises(ValueError):
            audit.check_selection(before, after, digest)

    def test_seven_visibility(self):
        fit = {'path': 'models/heroes_staging/gigawatt_prisoner/gigawatt_prisoner.vmdl_c'}
        stock = dict(m_refLODGroupMasks=[1, 2, 4, 8], m_refMeshGroupMasks=[3]*4)
        for levels, mask in ((15, 3), (7, 3), (15, 1), (15, 7)):
            packed = dict(m_refLODGroupMasks=[1, 2, 4, 8, levels],
                          m_refMeshGroupMasks=[3]*4+[mask])
            if (levels, mask) == (15, 3):
                audit.check_visibility(stock, packed, fit)
            else:
                with self.subTest(levels=levels, mask=mask), self.assertRaises(ValueError):
                    audit.check_visibility(stock, packed, fit)

    def test_seasonal_hat_only_on_rem(self):
        self.assertEqual(headwear.REM, audit.REM)
        self.assertNotIn(headwear.REM, audit.HEADWEAR)
        with self.assertRaisesRegex(ValueError, 'unreviewed'):
            headwear.replace_seasonal_cap(b'wrong clothing model')

    def test_reviewed_exceptions(self):
        fits = json.loads(Path(__file__).with_name('fits.json').read_text())
        self.assertNotIn(fits['hero_gigawatt']['path'], audit.HEADWEAR)
        self.assertEqual(set(headwear.RULES), set(audit.HEADWEAR))
        for path, (_, prefix, draw, _, hashes) in headwear.RULES.items():
            name, index, masks = audit.HEADWEAR[path]
            self.assertEqual((prefix, draw, len(hashes)), (name, index, len(masks) or 4))
        self.assertEqual(set(audit.LOCKED), audit.HAT_PATHS | {fits['hero_artist']['path']})

    def test_sinclair_keeps_head_crossing_hat_height(self):
        rule = headwear.RULES['models/heroes_staging/magician_v2/magician.vmdl_c']
        xyz = np.array([[0, 0, 80], [1, 0, 92], [0, 1, 92],
                        [1, 0, 92], [0, 1, 92], [1, 1, 95],
                        [0, 0, 91], [1, 0, 98], [0, 1, 100]], dtype=float)
        triangles = np.arange(9).reshape(3, 3)
        for lod in range(4):
            selected = rule[3](xyz, triangles, lod)
            np.testing.assert_array_equal(selected, [False, False, True])

    def test_nibbler_fur_reaches_both_temples(self):
        fit = json.loads(Path(__file__).with_name('utility.json').read_text())['utility_nibbler']
        profile = fit['profile']
        vertices, triangles = hat.mesh(profile)
        fitted = drape.apply(vertices, triangles, fit)
        crown, cuff, _ = hat._parts(profile)
        points = fitted[len(crown.points):len(crown.points)+len(cuff.points)]
        for side in (-1, 1):
            # Near x=6.97 the temple surface lies at z=1.461 at |y|=.65
            # and descends toward each ear at about 1.1 units per unit.
            distance = min(z - 1.461 + 1.1*(side*y-.65)
                           for x, y, z, *_ in points
                           if abs(x-6.97) < .13 and .55 < side*y < .75)
            self.assertLess(distance, 0)
            self.assertGreater(distance, -.08)
