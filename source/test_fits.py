"""Exercise the reviewed fits with the same mesh generator used by the packer."""
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
import drape
import hat
import placement
import skin
import tailor
import build


class FitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        cls.old = json.loads((root/'fits-r3.json').read_text())
        cls.forms = json.loads((root/"forms.json").read_text())
        cls.current = json.loads((root/'fits.json').read_text())

    def test_preserved_fits(self):
        for hero in ('hero_fencer', 'hero_baba', 'hero_punkgoat', 'hero_viscous', 'hero_frank'):
            with self.subTest(hero=hero):
                fit = self.current[hero]
                expected = dict(self.old[hero], **build.CLEARANCE_FIXES.get(hero, {}))
                self.assertEqual({k:v for k,v in fit.items() if k!='inflated'}, expected)
                self.assertGreater(self.old[hero]['fall'] * fit['fall'], 0)
                vs,ts = hat.mesh(fit['profile'])
                before = drape.apply(vs, ts, self.old[hero])
                after = drape.apply(vs, ts, fit)
                if hero in build.CLEARANCE_FIXES:
                    np.testing.assert_array_equal(np.array(before)[:,6:], np.array(after)[:,6:])
                else:
                    self.assertEqual(before, after)

    def test_swing_preserves_cuff_and_pom_shape(self):
        # Move the free end in the chosen direction without dragging the brim.
        fit = self.current['hero_fencer']
        vs, ts = hat.mesh(fit['profile'])
        before = np.array(drape.apply(vs, ts, fit))
        after = np.array(drape.apply(vs, ts, dict(fit, reach=1.5, lift=-.6)))
        n = len(hat._crown(fit['profile']).points)
        m = len(hat._pom(fit['profile']).points)
        np.testing.assert_array_equal(before[n:-m,:3], after[n:-m,:3])
        angle = math.radians(fit['fall'])
        delta = [1.5*math.cos(angle),1.5*math.sin(angle),-.6]
        np.testing.assert_allclose(before[-m:,:3]+delta, after[-m:,:3], atol=1e-7)
        np.testing.assert_array_equal(before[:,6:], after[:,6:])

    def test_round_six_placement(self):
        previous = json.loads(Path(__file__).with_name('fits-r5.json').read_text())
        for key in ('fencer', 'frank'):
            self.assertEqual(self.current['hero_'+key], previous['hero_'+key])
        self.assertEqual(self.current['hero_viscous']['inflated'], previous['hero_viscous']['inflated'])
        self.assertLess(self.current['hero_lash']['fall']*previous['hero_lash']['fall'],0)
        self.assertLess(self.current['hero_viper']['center'][0],
                        previous['hero_viper']['center'][0]-2)
        self.assertEqual(self.current['hero_ratking']['mouse'],
                         dict(previous['hero_ratking']['mouse'], fall=-168, reach=.04, lift=.07))
        self.assertLess(self.current['hero_orion']['owl']['travel'],previous['hero_orion']['owl']['travel'])

    def test_seven_intact(self):
        self.assertFalse(hasattr(skin,'REMOVE'))
        self.assertEqual(self.current['hero_gigawatt']['bone'],'head')
        # The reviewed lift follows the socket axis. Moving back down to
        # the R7 center lets the rim show through the outer fur.
        origin = np.array([2.32521, .000027, 94.523182])
        axis = np.array([math.sin(math.radians(10)), 0, math.cos(math.radians(10))])
        offset = self.current['hero_gigawatt']['center'] - origin
        self.assertAlmostEqual(offset @ axis, .65, delta=.01)
        self.assertLess(np.linalg.norm(np.cross(offset, axis)), .01)

    def test_rear_view(self):
        for hero in ('ghost','unicorn','bookworm','priest','hornet'):
            key = 'hero_'+hero
            self.assertLess(self.old[key]['fall']*self.current[key]['fall'],0)
        # Keep Ivy's knot outside the near wing and to the side of her face.
        f = self.current['hero_tengu']
        vs, ts = hat.mesh(f['profile'])
        _, tip = placement.anchor_points(drape.apply(vs, ts, f), ts, f)
        self.assertLess(tip[1], f['center'][1] - f['radii'][1] - f['travel'])
        self.assertLess(abs(tip[0] - f['center'][0]), .5*f['radii'][0])
        self.assertGreater(abs(self.current['hero_werewolf']['fall']),140)
        # Dynamo needs rear clearance and a lateral silhouette from the front.
        f = self.current['hero_dynamo']
        vs, ts = hat.mesh(f['profile'])
        _, tip = placement.anchor_points(drape.apply(vs, ts, f), ts, f)
        self.assertLess(tip[0], f['center'][0])
        self.assertLess(tip[1], f['center'][1] - f['radii'][1])
        # Keep the pom behind Rat King's head and out of the shoulder fur.
        f=self.current['hero_ratking']
        vs,ts=hat.mesh(f['profile'])
        _,tip=placement.anchor_points(drape.apply(vs,ts,f),ts,f)
        self.assertLess(tip[0],f['center'][0])
        self.assertLess(tip[1],f['center'][1]-17)
        self.assertLess(self.current['hero_forge']['center'][2],self.old['hero_forge']['center'][2])

    def test_alternate_visibility(self):
        for hero,key,bone,mask in [('hero_forge','carry','turret_carry_0',16),
                                   ('hero_orion','owl','owl_head_0',2048),
                                   ('hero_viscous','inflated','inflated_center',2)]:
            extra = self.current[hero][key]
            self.assertEqual((extra['bone'],extra['mask']),(bone,mask))
            meta = dict(m_meshGroups=['body']+['off']*(mask.bit_length()-2)+[skin.ALT_GROUPS['_'+key]],
                        m_refMeshGroupMasks=[1,mask],m_nDefaultMeshGroupMask=1)
            self.assertEqual(skin.cap_group(meta),1)
            self.assertEqual(skin.cap_group(meta,'_'+key),mask)
            meta['m_nDefaultMeshGroupMask'] |= mask
            with self.assertRaises(ValueError):
                skin.cap_group(meta,'_'+key)
        def group(*groups):
            return skin.cap_group(dict(m_meshGroups=list(groups),m_refMeshGroupMasks=[1]))
        self.assertEqual(group('body','off','default_@2_#&shadow_form'),5)
        self.assertEqual(group('body','off','head_@0_#&base','head_@1_#&head_ui','head_@2_#&no_head'),12)

    def test_mina_and_mirage(self):
        self.assertEqual(self.current['hero_vampirebat']['fall'],180)
        row = self.current['hero_mirage']
        vertices,faces=hat.mesh(row['profile'])
        points=np.array(drape.apply(vertices,faces,row))
        band=points[len(hat._crown(row['profile']).points):-len(hat._pom(row['profile']).points)]
        middle=band[np.abs(band[:,1])<1.7]
        self.assertLess(middle[middle[:,0]<-3.,2].min(),91.)
        self.assertGreater(middle[middle[:,0]>-1.,2].min(),91.)
        self.assertGreater(row['travel'],0)

    def test_one_mouse(self):
        row = self.current['hero_ratking']
        mice = [f for k,f in skin.placements(row) if f['bone'].startswith('minion')]
        self.assertEqual(len(mice),1)
        self.assertEqual(mice[0]['mask'],63)

    def test_form_rigs(self):
        self.assertEqual(set(self.forms),set(build.FORMS))
        self.assertEqual(self.forms['form_nano']['bone'],'cat_head')
        self.assertEqual(self.forms['form_orion']['bone'],self.current['hero_orion']['owl']['bone'])
        self.assertEqual([k for k,f in self.forms.items() if f.get('rigid')],['form_orion'])

    def test_wolf_pom_clears_raised_mane(self):
        # In hero select the mane rises behind the head. Keep the pom on
        # Silver's original side, ahead of the mane and above the ear.
        wolf = self.forms['form_silver']
        vertices, faces = hat.mesh(wolf['profile'])
        fitted = drape.apply(vertices, faces, wolf)
        _, tip = placement.anchor_points(fitted, faces, wolf)
        x, y, z = np.subtract(tip, wolf['center'])
        self.assertGreater(x, 3.4)
        self.assertLess(y, -16.)
        self.assertGreater(z, 7.)
        self.assertEqual(wolf['travel'], 2.7)

    def test_all_falls(self):
        self.assertEqual(set(self.old), set(self.current))
        variants = {fit['profile'] for fit in self.current.values()}
        meshes = {profile:hat.mesh(profile) for profile in variants}
        count = 0
        for hero,row in {**self.current,**self.forms}.items():
            for suffix,fit in skin.placements(row):
                with self.subTest(hero=hero+suffix):
                    vs,ts = meshes[fit['profile']]
                    vertices = drape.apply(vs,ts,fit)
                    _,tip = placement.anchor_points(vertices,ts,fit)
                    x,y,_ = (a-b for a,b in zip(tip,fit['center']))
                    angle = math.degrees(math.atan2(y,x))
                    if suffix!="_carry":
                        self.assertTrue(75 - 1e-6 <= abs(angle) <= 180)
                    self.assertAlmostEqual(math.remainder(angle-fit["fall"],360),0,places=5)
                    v = np.array(vertices)
                    self.assertTrue(np.isfinite(v).all())
                    faces = v[np.array(ts)[:,:3]]
                    points = faces[:,:,:3]
                    n = np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
                    self.assertGreater((n[:,None,:]*faces[:,:,3:6]).sum(axis=2).min(),0)
                    count += 1
        self.assertEqual(count,53)

    def test_fur_lining_stays_closed(self):
        # Fur has two UV seams. Warping the inner rows must preserve the
        # matching positions and shared normals around both loops.
        for name, fit in {**self.current, **self.forms}.items():
            if 'lining' not in fit and name not in ('hero_mirage', 'hero_haze'):
                continue
            with self.subTest(hero=name):
                crown, cuff, pom = hat._parts(fit['profile'])
                vertices, faces = hat.mesh(fit['profile'])
                result = drape.apply(vertices, faces, fit)
                band = np.array(result[len(crown.points):-len(pom.points)])
                rows = band[:, :6].reshape(-1, cuff.n+1, 6)
                np.testing.assert_array_equal(rows[0], rows[-1])
                np.testing.assert_array_equal(rows[:, 0], rows[:, -1])
                if 'lining' in fit:
                    original = drape.apply(vertices, faces, dict(fit, lining=None))
                    outer = np.array(original[len(crown.points):-len(pom.points)])
                    mask = (band[:, 7] >= .2) & (band[:, 7] <= .6)
                    np.testing.assert_array_equal(band[mask, :3], outer[mask, :3])
                if name == 'hero_familiar':
                    self.assertLess(band[:, 2].min(), 49.3)

    def test_turnback_only_changes_inner_fur(self):
        tested = set()
        for key, fit in {**self.current, **self.forms}.items():
            if 'turnback' not in fit:
                continue
            with self.subTest(fit=key):
                self.assertIn('lining', fit)
                tested.add(key)
                crown, _, pom = hat._parts(fit['profile'])
                vertices, faces = hat.mesh(fit['profile'])
                before = np.array(drape.apply(vertices, faces, dict(fit, turnback=None)))
                after = np.array(drape.apply(vertices, faces, fit))
                np.testing.assert_array_equal(before[:, 6:], after[:, 6:])
                np.testing.assert_array_equal(before[:len(crown.points)], after[:len(crown.points)])
                np.testing.assert_array_equal(before[-len(pom.points):], after[-len(pom.points):])
                diff = np.any(before[:, :3] != after[:, :3], axis=1)
                self.assertTrue(diff.any())
                self.assertTrue(np.all((after[diff, 7] < .2) | (after[diff, 7] > .6)))
        self.assertTrue({'hero_bookworm', 'hero_dynamo', 'hero_nurse', 'form_baba'} <= tested)

    def test_refitted_cuffs(self):
        def band(key):
            f=self.current['hero_'+key]
            vs,ts=hat.mesh(f['profile'])
            pose=np.asarray(drape.apply(vs,ts,f))
            start=len(hat._crown(f['profile']).points)
            end=-len(hat._pom(f['profile']).points)
            x,y,z=pose[start:end,:3].T
            return x-f['center'][0],y-f['center'][1],z

        # Without the buns, the roll follows the hair down to the nape.
        x,y,z=band('necro')
        self.assertLess(z[(abs(x)<1)&(abs(y)>4)].min(),85)
        self.assertLess(z[(x>2)&(abs(y)<1)].min(),84)
        rear = z[(x<0)&(abs(y)<1)].min()
        self.assertGreater(rear,83)
        self.assertLess(rear,85)
        # Wraith's back edge rests on her hair, with the brow clear.
        x,y,z=band('wraith')
        self.assertLess(z[(x<0)&(abs(y)<1)].min(),90)
        self.assertGreater(z[(x>2)&(abs(y)<1)].min(),89)
        # Seat Rat King's cuff over the remaining crown base and arch over the ears.
        x,y,z=band('ratking')
        self.assertLess(z[(x>2)&(abs(y)<1)].min(),91.5)
        self.assertLess(abs(y).max(),11)
        self.assertGreater(z[(x<-2)&(abs(y)>6)].max(),97.5)

    def test_three_folds(self):
        # Keep the cloth seam welded and the ball round through each custom bend.
        for hero in ('hero_bebop', 'hero_nano', 'hero_tengu'):
            with self.subTest(hero=hero):
                f = self.current[hero]
                vs, ts = hat.mesh(f['profile'])
                placed = np.asarray(list(placement.transform(vs, f)))
                fitted = np.asarray(drape.apply(vs, ts, f))
                np.testing.assert_array_equal(fitted[:, 6:], placed[:, 6:])
                ball = len(hat._pom(f['profile']).points)
                np.testing.assert_allclose(np.diff(fitted[-ball:, :3], axis=0),
                                           np.diff(placed[-ball:, :3], axis=0), atol=1e-10)
                start = len(hat._crown(f['profile']).points)
                # Every latitude has two UVs for the meridian.
                rings = fitted[:start-96].reshape(-1, 49, fitted.shape[1])
                np.testing.assert_allclose(rings[:, 0, :6], rings[:, -1, :6], atol=1e-8)
                top = fitted[:start, 2].max()
                self.assertGreater(top - f['center'][2], f['radii'][2]*1.20)

    def test_calico_fold_bounds(self):
        f = self.current['hero_nano']
        vs, ts = hat.mesh(f['profile'])
        base = np.asarray(drape.apply(vs, ts, dict(f, side_fold=False)))
        fitted = np.asarray(drape.apply(vs, ts, f))
        count = len(hat._crown(f['profile']).points)
        moved = np.any(fitted[:, :3] != base[:, :3], axis=1)
        self.assertFalse(moved[count:].any())
        self.assertEqual(set(np.rint(fitted[moved, 7]*27).astype(int)), set(range(4,23)))

    def test_cast_and_jump_leave_free_fold_in_place(self):
        for key, adjust in [('hero_bebop', '_cast_clearance'), ('hero_nano', '_jump_clearance')]:
            with self.subTest(hero=key):
                fit = self.current[key]
                profile = fit['profile']
                vertices, faces = hat.mesh(profile)
                with patch.object(tailor, adjust, lambda x, y, z, *_: (x, y, z)):
                    old = np.asarray(drape.apply(vertices, faces, fit))
                new = np.asarray(drape.apply(vertices, faces, fit))
                moved = np.any(new[:, :3] != old[:, :3], axis=1)
                split = len(hat._crown(profile).points)
                self.assertTrue(moved[:split].any() and moved[split:].any())
                np.testing.assert_array_equal(old[:, 6:], new[:, 6:])
                self.assertFalse(moved[np.rint(255*np.array(hat.weights(profile))) > 0].any())
                rows = np.rint(new[:split, 7]*(len(hat._CUTS)+1))
                self.assertLessEqual(rows[moved[:split]].max(), 9)

    def test_cast_stud_and_jump_ears_change_only_fixed_velvet(self):
        for key, adjust, first in [('hero_bebop', '_shoulder_fold', 6), ('hero_nano', '_ear_fold', 7)]:
            with self.subTest(hero=key):
                fit = self.current[key]
                profile = fit['profile']
                mesh = hat.mesh(profile)
                with patch.object(tailor, adjust, lambda x, y, z, *_: (x, y, z)):
                    old = np.asarray(drape.apply(*mesh, fit))
                new = np.asarray(drape.apply(*mesh, fit))
                moved = np.any(new[:, :3] != old[:, :3], axis=1)
                split = len(hat._crown(profile).points)
                np.testing.assert_array_equal(new[split:], old[split:])
                self.assertFalse(moved[np.rint(255*np.array(hat.weights(profile))) > 0].any())
                rows = np.rint(new[moved, 7]*(len(hat._CUTS)+1))
                self.assertEqual(set(rows), set(range(first, 10)))

    def test_bebop_brim(self):
        fit = self.current['hero_bebop']
        v,t = hat.mesh('bebop')
        pose = np.array(drape.apply(v,t,fit))[:,:3]-fit['center']
        band = pose[len(hat._crown('bebop').points):-len(hat._pom('bebop').points)]
        # The fur stays above the optics and dips along the side plates.
        front = band[(band[:,0]>6) & (abs(band[:,1])<2.)]
        side = band[abs(band[:,1])>5.]
        self.assertGreater(front[:,2].min()-side[:,2].min(),.9)
        self.assertLess(band[:,0].max(),8.2)
        self.assertLess(abs(band[:,1]).max(),6.15)

    def test_revised_knots_inside_poms(self):
        # The end of the red cloth must stay inside the ball, even when
        # the two pieces are fitted separately. Check the duplicated tip vertices.
        for hero in ('bebop', 'nano', 'necro', 'unicorn', 'mirage', 'ratking',
                     'nurse', 'magician', 'bookworm'):
            with self.subTest(hero=hero):
                fit = self.current['hero_'+hero]
                profile = fit['profile']
                vs, ts = hat.mesh(profile)
                fitted = drape.apply(vs, ts, fit)
                _, center = placement.anchor_points(fitted, ts, fit)
                points = np.array(fitted)[:, :3]
                ball = points[-len(hat._pom(profile).points):]
                inner = np.linalg.norm(ball - center, axis=1).min()
                cap = hat._crown(profile)
                knot = points[len(cap.points)-cap.n:len(cap.points)]
                self.assertLess(np.linalg.norm(knot-center, axis=1).max(), inner)

    def test_celeste_brim(self):
        fit = self.current['hero_unicorn']
        v,t = hat.mesh(fit['profile'])
        pose = np.array(drape.apply(v,t,fit))
        # In this bind pose the center of the front edge clears her horn
        # and the rear roll now dips over the former ponytail attachment.
        front = pose[(pose[:,0]>2) & (abs(pose[:,1])<1.2)]
        back = pose[(pose[:,0]<-3.2) & (abs(pose[:,1])<2.2)]
        side = pose[abs(pose[:,1])>5]
        self.assertGreater(front[:,2].min()-side[:,2].min(),1.5)
        self.assertLess(back[:,2].min(), side[:,2].min())
        self.assertGreater(back[:,2].min(), side[:,2].min()-1.5)

    def test_lower_crests_preserve_seat(self):
        for hero, fold in [('hero_bebop', '_low_bebop'), ('hero_nano', '_calico_drape')]:
            with self.subTest(hero=hero):
                fit = self.current[hero]
                profile = fit['profile']
                mesh = hat.mesh(profile)
                with patch.object(tailor, fold, lambda *_: None):
                    old = np.array(drape.apply(*mesh, fit))
                new = np.array(drape.apply(*mesh, fit))
                n = len(hat._crown(profile).points)
                m = len(hat._pom(profile).points)
                np.testing.assert_array_equal(old[n:-m], new[n:-m])
                self.assertGreater(old[:n, 2].max()-new[:n, 2].max(), 1.25)
                self.assertTrue((new[-m:, 2] < old[-m:, 2]).all())


if __name__=='__main__':
    unittest.main()
