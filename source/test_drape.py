"""Check the posed crown, closed seams, fixed seat and angular target."""
import math
import unittest

import drape
import hat
import placement


class DrapeTests(unittest.TestCase):
    def test_directions(self):
        for profile in ('standard','haze','bebop','calico','venator'):
            v,t = hat.mesh(profile)
            fit = dict(profile=profile, center=[1.,-.85,96.],
                       angles=[11.,115.,-5.],radii=[7.,5.9,6.1])
            old = list(placement.transform(v,fit))
            self.assertEqual(drape.apply(v,t,fit),old)
            root = max(i for a,b,c,m in t if m == hat.VELVET for i in (a,b,c))
            end = next(i for i in range(root+1,len(v)-1) if v[i][7]==1 and v[i+1][7]<.5)
            for target in (-105,105):
                with self.subTest(profile=profile,fall=target):
                    fitted = drape.apply(v,t,dict(fit,fall=target))
                    self.assertEqual(len(fitted),len(v))
                    self.assertEqual(old[root+1:end+1],fitted[root+1:end+1])
                    # The first four crown rings are sewn into the cuff.
                    self.assertEqual(old[:4*49],fitted[:4*49])
                    pivot,tip=placement.anchor_points(fitted,t,fit)
                    dx,dy,dz=(a-b for a,b in zip(tip,fit['center']))
                    self.assertAlmostEqual(math.degrees(math.atan2(dy,dx)),target,places=5)
                    self.assertEqual(placement.anchor_points(old,t,fit)[0],pivot)
                    seams={}
                    for p,q in zip(old,fitted):
                        self.assertEqual(p[6:],q[6:])
                        self.assertEqual(seams.setdefault(p[:3],q[:6]),q[:6])
                        self.assertAlmostEqual(math.hypot(*q[3:6]),1.)
                        # Bound the fitted model-space AABB including the pom.
                        for x,c,r in zip(q[:3],fit['center'],fit['radii']):
                            self.assertLess(abs(x-c),2.25*r)
                    for tri in t:
                        n=hat._face(fitted,tri)
                        for j in tri[:3]:
                            self.assertGreater(sum(a*b for a,b in zip(n,fitted[j][3:6])),0.)

if __name__ == '__main__':
    unittest.main()
