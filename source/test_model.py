"""Check compiled asset wiring, geometry and texture pixels without game files."""
from math import hypot
from struct import iter_unpack, unpack_from
import unittest

import hat
import model
import s2


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vertices, cls.triangles = hat.mesh()
        cls.files = model.build(cls.vertices, cls.triangles, 5.1, 2.)

    def test_references(self):
        refs = {}
        self.assertEqual(len(self.files), 6)
        for path, data in self.files.items():
            fields = dict(s2.blocks(data))
            self.assertTrue({"RED2", "DATA"} <= fields.keys())
            refs[path] = set()
            if "RERL" not in fields:
                continue
            table = fields["RERL"]
            offset, count = unpack_from("<II", table)
            for pos in range(offset, offset + count*16, 16):
                key, rel = unpack_from("<QI", table, pos)
                start = pos+8+rel
                name = table[start:table.index(0, start)].decode()
                self.assertEqual(key, s2.path_id(name))
                self.assertIn(name + "_c", self.files)
                refs[path].add(name + "_c")
        self.assertEqual(refs[model.MODEL + "_c"], {model.MATERIAL + "_c"})
        self.assertEqual(refs[model.MATERIAL + "_c"],
                         {k for k in self.files if k.endswith(".vtex_c")})

    def test_mesh(self):
        parts = dict(s2.blocks(self.files[model.MODEL + "_c"]))
        self.assertEqual(list(parts)[4:], ["MDAT", "MVTX", "MIDX"])
        rows = list(iter_unpack("<12f", parts["MVTX"]))
        self.assertEqual(len(rows), len(self.vertices))
        self.assertEqual(list(iter_unpack("<3H", parts["MIDX"])),
                         [triangle[:3] for triangle in self.triangles])
        for src, dst in zip(self.vertices, rows):
            for axis in range(3):
                offset = 2 if axis == 2 else 0
                self.assertAlmostEqual(5.1*src[axis] + offset, dst[axis], places=5)
                self.assertAlmostEqual(src[3+axis], dst[3+axis], places=6)
            self.assertAlmostEqual(hypot(*dst[6:9]), 1., places=6)
            self.assertAlmostEqual(sum(x*y for x,y in zip(dst[3:6],dst[6:9])), 0, places=6)
            self.assertEqual(dst[9], 1.)
            self.assertTrue(0 <= dst[10] <= 1 and 0 <= dst[11] <= 1)

    def test_texture_data(self):
        for path, data in self.files.items():
            if path.endswith(".vtex_c"):
                size = unpack_from("<I", data)[0]
                info = dict(s2.blocks(data))["DATA"]
                w, h, depth, fmt, levels = unpack_from("<3HBB", info, 20)
                self.assertEqual((h, depth, fmt, levels), (w, 1, 4, w.bit_length()))
                self.assertEqual(len(data)-size, sum(4*(w>>i)**2 for i in range(levels)))
        n = model.SIDE
        colors = self.files[model.BASE + "_color.vtex_c"][-4*n*n:]
        noise = self.files[model.BASE + "_normal.vtex_c"][-4*n*n:]
        self.assertEqual(max(colors[3::4]), 0)  # Not metallic.
        for i in range(0, 4*n*n, 256):
            red, green, blue = colors[i:i+3]
            if i < 2*n*n:
                self.assertGreater(red, 3*max(green, blue))
                self.assertLess(noise[i+2], 210)
            else:
                self.assertTrue(red > green > blue > 90)
                self.assertGreater(noise[i+2], 210)

    def test_bad_sizes(self):
        for value in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                model.build(self.vertices, self.triangles, value, 0)


if __name__ == "__main__":
    unittest.main()
