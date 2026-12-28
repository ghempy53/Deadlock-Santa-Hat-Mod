"""Exercise model patching with synthetic resources, including both codecs."""
import json
import os
from pathlib import Path
from struct import pack_into, unpack_from
import subprocess
import tempfile
import unittest

from ambient import HERO, _compress, _decompress, _edit, patch
from s2 import blocks, kv3, resource

HEADER = ('<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} '
          'format:generic:version{7412167c-06e9-4698-aff2-e63eb59037e7} -->\n')
NEW, OLD = 'particles/santahats/cap.vpcf', 'particles/old/hand.vpcf'
BODY = '''{
   AnotherClass = { m_hAmbientParticle = "particles/leave_me.vpcf" }
   CCitadelHeroModelGameData_t = {
       // A brace in a comment }
       m_strZiplineAttachFX_AttachmentName = "palm_L"
       m_hAmbientParticle = resource_name:"particles/old/hand.vpcf"
       m_vecAmbientParticleSettings = [
           { m_nCP = 0 m_eAttachmentType = "PATTACH_ABSORIGIN_FOLLOW" },
           { m_nCP = 1 m_strAttachmentName = "palm_R" },
           { m_nCP = 2 m_strAttachmentName = "eyes" },
           { m_nCP = 4 } /* don't edit this */
       ]
   }
   Other = "test } { [ ]"
}'''


def fixture(body=BODY, method=0, last=False, blob=False):
    doc = dict(m_name='models/localtest.vmdl', m_modelInfo=dict(
        m_keyValueText=HEADER+body, m_nFlags=4), m_bones=[1., 2., 4.])
    if blob:
        doc['blob'] = b'abc'
    data = kv3(doc)
    n, _, m = unpack_from('<3I', data, 72)
    if method:
        header = bytearray(data[:120])
        one = _compress(method, data[120:120+n])
        two = _compress(method, data[120+n:120+n+m])
        pack_into('<IHH', header, 20, method, 0, 16384 if method == 1 else 0)
        pack_into('<I', header, 52, len(one)+len(two))
        pack_into('<I', header, 76, len(one))
        pack_into('<I', header, 84, len(two))
        data = bytes(header) + one + two + data[120+n+m:]
    items = [('CTRL', kv3({})), ('DATA', data), ('MDAT', kv3(dict(m_attachments=[]))),
             ('MVTX', bytes(range(256)))]
    if last:
        items.append(items.pop(1))
    return resource(1, items)


def read_v5(model):
    raw = dict(blocks(model))['DATA']
    method = unpack_from('<I', raw, 20)[0]
    n, encoded1, m, encoded2 = unpack_from('<4I', raw, 72)
    size, packed = unpack_from('<2I', raw, 48)
    assert size == n + m and (not method or packed == encoded1+encoded2)
    end = 120 + (encoded1 or n)
    pool = _decompress(method, raw[120:end], n)
    count = unpack_from('<I', pool, len(pool)-4)[0]
    strings = pool.split(b'\x00', count)[:count]
    text = next(s.decode() for s in strings if s.startswith(b'<!--'))
    return text, raw[end:]


class TestAmbient(unittest.TestCase):
    def test_round_trip(self):
        for method in (0, 1, 2):
            for last in (False, True):
                with self.subTest(method=method, last=last):
                    original = fixture(method=method, last=last)
                    patched, old, cp = patch(original, NEW, 'head_fx')
                    self.assertEqual((old, cp), (OLD, 3))
                    self.assertEqual([b for b in blocks(original) if b[0]!='DATA'],
                                     [b for b in blocks(patched) if b[0]!='DATA'])
                    text, tail = read_v5(patched)
                    self.assertEqual(tail, read_v5(original)[1])
                    self.assertIn('m_nCP = 3 m_eAttachmentType = "PATTACH_POINT_FOLLOW" '
                                  'm_strAttachmentName = "head_fx"', text)
                    self.assertIn('m_hAmbientParticle = resource_name:"'+NEW+'"', text)
                    self.assertNotIn(OLD, text)
                    for existing in ('m_nCP = 0', 'm_nCP = 1', 'palm_R', 'palm_L', 'eyes',
                                     'particles/leave_me.vpcf', '/* don\'t edit this */'):
                        self.assertIn(existing, text)
                    with self.assertRaisesRegex(ValueError, 'Recursive'):
                        patch(patched, NEW, 'head_fx')

    def test_unset(self):
        for body in ('{}', '{ '+HERO+' = {} }',
                     '{ "'+HERO+'" = [ { m_hAmbientParticle = resource_name:"" }, ] }',
                     '{ '+HERO+' = { m_vecAmbientParticleSettings = [] } }',
                     '{ '+HERO+' = { m_hAmbientParticle = null } }',
                     '{ '+HERO+' = { m_vecAmbientParticleSettings = [ {}, ] } }'):
            with self.subTest(body=body):
                patched, old, cp = patch(fixture(body, blob=True), NEW, 'head_fx')
                self.assertIsNone(old)
                self.assertEqual(cp, 2)
                new_text = read_v5(patched)[0]
                self.assertEqual(new_text.count(NEW), 1)
                self.assertIn('resource_name:"' + NEW + '"', new_text)
                self.assertEqual(new_text.count('PATTACH_ABSORIGIN_FOLLOW'),
                                 0 if '[ {}, ]' in body else 1)
                self.assertEqual(read_v5(patched)[1], read_v5(fixture(body, blob=True))[1])

    def test_bad_metadata(self):
        all_cps = ', '.join('{m_nCP='+str(i)+'}' for i in range(2,64))
        for body in (BODY[:-1], BODY.replace('m_nCP = 1','m_nCP = -2'),
                     BODY.replace(OLD,'../bad.vpcf'),
                     '{ '+HERO+' = 8 }', '{ '+HERO+' = [] }', '{ '+HERO+' = [{},{}] }',
                     '{ '+HERO+' = { m_vecAmbientParticleSettings = true } }',
                     '{ '+HERO+' = { m_vecAmbientParticleSettings = [' + all_cps + '] } }',
                     '{ '+HERO+' = {} '+HERO+' = {} }'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                patch(fixture(body), NEW, 'head_fx')

    def test_document_and_caller(self):
        original = fixture()
        for model, path, attachment in [
                (b'', NEW, 'a'), (original[:-1], NEW, 'a'),
                (original, 'particles/../bad.vpcf', 'a'), (original, NEW, 'key"bad'),
                (original, NEW+'_c', 'a'), (original.replace(b'DATA', b'CTRL'), NEW, 'a'),
                (original.replace(b'\5' + b'3VK', b'\4' + b'3VK'), NEW, 'a'),
                (original.replace(b'm_keyValueText', b'm_xxxValueText'), NEW, 'a')]:
            with self.assertRaises(ValueError):
                patch(model, path, attachment)

    def test_modlock(self):
        exe = os.getenv('MODLOCK')
        if not exe:
            self.skipTest('Set MODLOCK to decode test model independently')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.vmdl_c'
            for method in (0, 1, 2):
                def decode(model):
                    path.write_bytes(model)
                    return json.loads(subprocess.check_output(
                        [exe, 'kv3', '--block', 'DATA', str(path)],
                        env={**os.environ, 'MODLOCK_NO_UPDATE_CHECK': '1'}))
                model = fixture(method=method)
                expected = decode(model)
                expected['m_modelInfo']['m_keyValueText'] = _edit(HEADER+BODY, NEW, 'head_fx')[0]
                self.assertEqual(decode(patch(model, NEW, 'head_fx')[0]), expected)


if __name__ == '__main__':
    unittest.main()
