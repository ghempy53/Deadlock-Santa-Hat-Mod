"""Round 2. Shared material layout and bounce weight continuity."""
import math
import unittest
import hat


class ShapeTests(unittest.TestCase):
    def test_all(self):
        source, triangles = hat.mesh()
        for variant in ('standard','haze','bebop','venator','calico'):
            with self.subTest(variant=variant):
                v, t = hat.mesh(variant)
                w = hat.weights(variant)
                self.assertEqual(triangles,t)
                self.assertEqual([p[6:] for p in source],[p[6:] for p in v])
                self.assertEqual(len(w),len(v))
                self.assertEqual((min(w),max(w)),(0,1))
                self.assertGreater(len(set(w)),10)
                seen = {}
                for index,p in enumerate(v):
                    self.assertEqual(seen.setdefault(p[:3],w[index]),w[index])
                    self.assertAlmostEqual(math.hypot(*p[3:6]),1.)
                for tri in t:
                    n = hat._face(v,tri)
                    for j in tri[:3]:
                        self.assertGreater(sum(a*b for a,b in zip(n,v[j][3:6])),0)
                crown,cuff,pom = hat._parts(variant)
                self.assertTrue(all(x == 0 for x in w[len(crown.points):-len(pom.points)]))
                self.assertTrue(all(x == 1 for x in w[-len(pom.points):]))
                for p,x in zip(crown.points,w):
                    if p[4] < .35:
                        self.assertEqual(x,0.)
                    elif p[4] >= .87:
                        self.assertEqual(x,1.)

    def test_haze_arch(self):
        p = hat._cuff('haze').points
        front = min(z for x,y,z,*_ in p if x > .93)
        rear = min(z for x,y,z,*_ in p if x < -.93)
        self.assertGreater(rear-front,.76)

    def test_bebop_bracket(self):
        # Rear corner of the metal bracket, in hat coordinates for the
        # reviewed fit. Cast a horizontal ray through the cloth at that point.
        x,y,z = -.858,-.189,.611
        vertices,faces = hat.mesh("bebop")
        hits = []
        for a,b,c,mat in faces:
            if mat != hat.VELVET:
                continue
            p = vertices[a]
            q = [n-m for m,n in zip(p,vertices[b])]
            r = [n-m for m,n in zip(p,vertices[c])]
            det = q[1]*r[2]-q[2]*r[1]
            if abs(det) < 1e-10:
                continue
            u = ((y-p[1])*r[2]-(z-p[2])*r[1])/det
            v = (q[1]*(z-p[2])-q[2]*(y-p[1]))/det
            if u>=0 and v>=0 and u+v<=1:
                hits.append(p[0]+u*q[0]+v*r[0])
        self.assertLess(min(hits),x-.025)

    def test_unknown(self):
        with self.assertRaises(ValueError):
            hat.mesh('unknown')


if __name__ == '__main__':
    unittest.main()
