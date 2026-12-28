"""Check hat geometry, seams, winding, UVs and color range."""
from collections import Counter
import math
import unittest
import hat


class MeshTests(unittest.TestCase):
    def test_geometry(self):
        vertices, triangles = hat.mesh()
        self.assertTrue(vertices and triangles)
        self.assertLessEqual(len(triangles), 6000)
        self.assertEqual({tri[3] for tri in triangles}, {hat.VELVET, hat.FUR})
        self.assertEqual((vertices, triangles), hat.mesh())
        for p in vertices:
            self.assertEqual(len(p), 11)
            self.assertTrue(all(math.isfinite(t) for t in p))
            self.assertAlmostEqual(math.hypot(*p[3:6]), 1)
            self.assertTrue(all(0 <= t <= 1 for t in p[6:]))
        # After welding UV seams, each edge has one forward and one reverse use.
        edges = Counter()
        for a,b,c,m in triangles:
            p,q,r = (vertices[i] for i in (a,b,c))
            edges.update(((p[:3],q[:3]),(q[:3],r[:3]),(r[:3],p[:3])))
            n = hat._face(vertices, (a,b,c))
            self.assertGreater(math.hypot(*n), 1e-8)
            self.assertGreater((q[6]-p[6])*(r[7]-p[7])-(r[6]-p[6])*(q[7]-p[7]), 0)
            for vert in (p,q,r):
                self.assertGreater(sum(i*j for i,j in zip(n,vert[3:6])), 0)
        for edge,count in edges.items():
            self.assertEqual(count, 1)
            self.assertEqual(edges[edge[::-1]], 1)

    def test_winding(self):
        for part in (hat._crown(),hat._cuff(),hat._pom()):
            vertices, triangles = [], []
            part.append_to(vertices,triangles)
            volume = sum(sum(i*j for i,j in zip(hat._face(vertices, tri), vertices[tri[0]][:3]))/6
                         for tri in triangles)
            self.assertGreater(volume, 0)


if __name__ == '__main__':
    unittest.main()
