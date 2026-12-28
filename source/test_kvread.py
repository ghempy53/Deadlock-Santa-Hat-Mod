"""Unit checks for KV3 v5 schema preservation and supported compression."""
import struct
import unittest
import kvread
import s2


def compressed(block, codec):
    """Repackage uncompressed v5 buffers into independent test frames."""
    h = list(kvread._HEADER.unpack_from(block))
    x = 120 + h[17]
    y = x + h[19]
    first, second = block[120:x], block[x:y]
    if codec == 1:
        import lz4.block
        compress = lambda b: lz4.block.compress(b,store_size=False)
        h[4] = 16384
        if h[13]:
            sizes, payload = [], []
            for n in struct.unpack_from('<%dI' % h[13],second,len(second)-4-4*h[13]):
                for off in range(0,n,h[4]):
                    b = compress(block[y+off:y+min(n,off+h[4])])
                    sizes.append(struct.pack('<H',len(b)))
                    payload.append(b)
                y += n
            second += b''.join(sizes)
            h[16] = 2*len(sizes)
            h[19] += h[16]
            h[11] += h[16]
            blobs = b''.join(payload)
        else:
            blobs = b''
    elif codec == 2:
        import zstandard
        compress = zstandard.ZstdCompressor().compress
        blobs = compress(block[y:-4]) if h[13] else b''
    first, second = compress(first),compress(second)
    h[2],h[18],h[20] = codec,len(first),len(second)
    h[12] = len(first)+len(second)+len(blobs)
    return kvread._HEADER.pack(*h) + first + second + blobs + (s2.END if h[13] else b'')


class CodecTest(unittest.TestCase):
    def test_proxy(self):
        values = dict(path=s2.Resource('materials/hat.vmat'), other=s2.ResourceName('hat'),
                      bounds=[True,False,None,4.5,0,2**63+1], blob=b'\0\xff', empty=b'')
        doc = kvread.loads(s2.kv3(values))
        self.assertEqual(doc,values)
        self.assertIs(type(doc['path']),s2.Resource)
        self.assertIs(type(doc['other']),s2.ResourceName)
        self.assertIs(type(doc['bounds'][-1]),kvread.UInt64)
        self.assertEqual(kvread.dumps(doc),s2.kv3(values))

    def test_typed(self):
        values = kvread.Object(v=kvread.UInt64(2), tag=kvread.UInt32(0), scale=kvread.Float32(3.5),
                               bytes=b'deadlock'*7000, zero=b'', more=b'\0'*32)
        for kind in (10,24,25):
            for elem,items in ((2,[True, False]),(4,[2**40,5]),(19,[1.25,-2.75]),
                               (6,[s2.Resource('hat'),s2.Resource('shoe')]),(9,[dict(size=1)])):
                arr = kvread.Array(items)
                arr.kind,arr.element = kind,(elem,int(elem==6))
                values[str(kind)+'_'+str(elem)] = arr
        plain = kvread.dumps(values)
        for b in (plain,compressed(plain,1),compressed(plain,2)):
            doc = kvread.loads(b)
            self.assertEqual(doc,values)
            self.assertEqual(kvread.dumps(doc),plain)
            self.assertIs(type(doc['v']),kvread.UInt64)
            self.assertIs(type(doc['tag']),kvread.UInt32)
            self.assertIs(type(doc['scale']),kvread.Float32)
            self.assertIs(type(doc['25_6'][0]),s2.Resource)
            doc['24_9'].append({'new':True})
            doc['25_4'].append(2**63+22)
            self.assertEqual(kvread.loads(kvread.dumps(doc)),doc)

    def test_bad_trailer(self):
        with self.assertRaises(ValueError):
            kvread.loads(s2.kv3({})[:-4]+bytes(4))

if __name__ == '__main__':
    unittest.main()
