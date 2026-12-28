"""Minimal Source 2 resource and binary KV3 v5 writer for the Santa hat."""
from struct import pack, pack_into, unpack_from
from uuid import UUID
import math

GENERIC = UUID("7412167c-06e9-4698-aff2-e63eb59037e7").bytes_le
END = pack("<I", 0xffeedd00)


class Resource(str):
    """Strong reference."""


class ResourceName(str):
    """Named reference."""


def pad(value, alignment):
    return value + bytes(-len(value) % alignment)


def kv3(value):
    strings, types = {}, bytearray()
    lengths, words, wide, blobs = bytearray(), bytearray(), bytearray(), []
    nodes = arrays = elements = 0

    def string(s):
        if "\0" in s:
            raise ValueError("NUL in KV3 string")
        words.extend(pack("<i", strings.setdefault(s, len(strings)) if s else -1))

    def visit(x):
        nonlocal arrays, elements, nodes
        nodes += 1
        if isinstance(x, dict):
            types.append(9)
            lengths.extend(pack("<I", len(x)))
            for key, child in x.items():
                string(key)
                visit(child)
        elif isinstance(x, (list,tuple)):
            types.append(8)
            words.extend(pack("<I", len(x)))
            arrays += 1
            elements += max(1,len(x))
            for item in x:
                visit(item)
        elif isinstance(x, str):
            if type(x) in (Resource, ResourceName):
                types.extend((134, 1 if type(x) is Resource else 2))
            else:
                types.append(6)
            string(x)
        elif isinstance(x, bytes):
            types.append(7)
            blobs.append(x)
        elif x is None:
            types.append(1)
        elif isinstance(x, bool):
            types.append(13 if x else 14)
        elif isinstance(x, int):
            if -2**31 <= x < 2**31:
                types.append(11)
                words.extend(pack("<i", x))
            else:
                types.append(3 if x < 0 else 4)
                wide.extend(pack("<q" if x < 0 else "<Q", x))
        elif isinstance(x, float) and math.isfinite(x):
            types.append(5)
            wide.extend(pack("<d", x))
        else:
            raise ValueError(f"Unexpected KV3 value {x!r}")

    visit(value)
    pool = b''.join(s.encode() + b'\0' for s in strings)
    one = pad(pool, 4) + pack("<I", len(strings))
    two = lengths + words
    if wide:
        two = pad(two, 8) + wide
    two.extend(types)
    for b in blobs:
        two.extend(pack("<I",len(b)))
    two.extend(END)
    size = len(one) + len(two)
    objects = len(lengths)//4
    header = pack("<I16sIHH4IHH18I", 0x4b563305, GENERIC, 0,0,0, len(pool),1,0,len(types),
                  min(65535,objects),min(65535,arrays), size,size,len(blobs),sum(map(len,blobs)),0,0,
                  len(one),0,len(two),0,0,0,len(words)//4,len(wide)//8,nodes,objects,arrays,elements)
    return header + one + two + b''.join(blobs) + (END if blobs else b'')


def red2(compiler):
    return kv3(dict(m_InputDependencies=[], m_AdditionalInputDependencies=[], m_ArgumentDependencies=[],
                    m_SpecialDependencies=[dict(m_String="Version", m_CompilerIdentifier=compiler,
                                                 m_nFingerprint=1, m_nUserData=0)],
                    m_AdditionalRelatedFiles=[], m_ChildResourceList=[], m_WeakReferenceList=[],
                    m_SearchableUserData={}, m_SubassetReferences=None, m_SubassetDefinitions=None))


def resource(version, blocks):
    body = bytearray(16+12*len(blocks))
    for i, (name, data) in enumerate(blocks):
        if len(name) != 4:
            raise ValueError("Expected four-character block type")
        body.extend(bytes(-len(body)%16))
        pos = 16+12*i
        pack_into("<4sII",body,pos,name.encode(),len(body)-pos-4,len(data))
        body.extend(data)
    pack_into("<IHHII",body,0,len(body),12,version,8,len(blocks))
    return bytes(body)


def blocks(data):
    size, header, version, offset, count = unpack_from("<IHHII", data)
    if header != 12 or size > len(data) or offset+8+12*count > size:
        raise ValueError('Invalid resource')
    for ix in range(count):
        pos = 8+offset+ix*12
        tag, off, n = unpack_from("<4sII",data,pos)
        start = pos+4+off
        if start+n > size:
            raise ValueError("Invalid block bounds")
        yield tag.decode(), data[start:start+n]


def path_id(path):
    """Source 2 RERL MurmurHash64B on canonical resource path without _c."""
    data = path.encode("utf-8")
    def mul(x):
        return (x*0x5bd1e995)&0xffffffff
    h = [0xedabcdef ^ len(data), 0]
    for i in range(0,len(data),4):
        chunk = data[i:i+4]
        word = int.from_bytes(chunk,"little")
        if len(chunk)==4:
            k = mul(word)
            h[i//4%2] = mul(h[i//4%2]) ^ mul(k ^ (k>>24))
        else:
            h[1] = mul(h[1] ^ word)
    for i, shift in enumerate((18,22,17,19)):
        h[i%2] = mul(h[i%2] ^ (h[(i+1)%2]>>shift))
    return h[0]<<32 | h[1]


def rerl(paths):
    refs = list(dict.fromkeys(paths))
    result = bytearray(8+16*len(refs))
    pack_into("<II",result,0,8 if refs else 0,len(refs))
    for i,path in enumerate(refs):
        pos=8+16*i
        pack_into("<QII",result,pos,path_id(path),len(result)-pos-8,0)
        result.extend(path.encode()+b'\0')
    return bytes(result)
