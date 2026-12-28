"""Binary KeyValues3 v5 model block reader and type-preserving writer.

The public values are regular Python dictionary/list/number subclasses.
A numeric value retains its on-disk type. Typed arrays retain their length
format and element type. Replace individual numbers with plain Python
values to let the encoder choose a type for the new value.
"""
from struct import Struct, unpack_from, pack

import s2

_HEADER = Struct('<I16sIHH4IHH18I')
_SCALARS = {2:'?', 3:'q', 4:'Q', 5:'d', 11:'i', 12:'I', 19:'f',
            20:'h', 21:'H', 22:'b', 23:'B'}
_CONST = {1:None, 13:True, 14:False, 15:0, 16:1, 17:0., 18:1., 26:0, 27:1}
_CODECS = {k:Struct('<'+fmt) for k,fmt in _SCALARS.items()}
_LIMIT = 128*1024*1024


class Object(dict):
    flag = 0
    guid = s2.GENERIC


class Array(list):
    kind = 8
    element = None


class String(str):
    flag = 0


class UInt64(int):
    kind = 4


class UInt32(int):
    kind = 12


class Int64(int):
    kind = 3


class Float32(float):
    kind = 19


_NUMBER = {3:Int64,4:UInt64,5:float,11:int,12:UInt32,19:Float32}
for _id in (15,16,17,18,20,21,22,23,26,27):
    _name = 'KVNumber'+str(_id)
    _base = float if _id in (17,18) else int
    _NUMBER[_id] = globals()[_name] = type(_name, (_base,), {'kind':_id})


def _check(ok, detail):
    if not ok:
        raise ValueError('Invalid KV3 v5: ' + detail)


class _Lane:
    """One bounded stream in a decoded buffer."""
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def take(self, n):
        start = self.pos
        self.pos += n
        _check(0 <= n and self.pos <= len(self.data), 'short lane')
        return self.data[start:self.pos]

    def next(self):
        n = self.data[self.pos]
        self.pos += 1
        return n

    def read(self, fmt):
        value = fmt.unpack_from(self.data,self.pos)[0]
        self.pos += fmt.size
        return value

    def end(self):
        _check(self.pos == len(self.data), 'unconsumed lane (%d/%d)' % (self.pos,len(self.data)))


def _lanes(source, counts):
    streams = {}
    for width,count in zip((1,2,4,8),counts):
        if count:
            source.take(-source.pos % width)
        streams[width] = _Lane(source.take(count*width))
    return streams


def _decode(codec, source, size, compressed):
    _check(size <= _LIMIT, 'size limit')
    if codec == 0:
        return source.take(size)
    data = source.take(compressed)
    if codec == 1:
        import lz4.block
        raw = lz4.block.decompress(data,uncompressed_size=size)
    else:
        import zstandard
        raw = zstandard.ZstdDecompressor().decompress(data,max_output_size=size)
    _check(len(raw) == size, 'decompressed length')
    return raw


def _blobs(source, two, header):
    count,size = header[13:15]
    lengths = [two.read(_CODECS[12]) for _ in range(count)]
    _check(sum(lengths) == size and size <= _LIMIT, 'blob sizes')
    _check(two.take(4) == s2.END, 'trailer')
    blobs = []
    if count:
        codec = header[2]
        if codec == 1:
            import lz4.block
            frame = header[4]
            window = b''
            for length in lengths:
                blob = bytearray()
                while len(blob) < length:
                    n = two.read(_CODECS[21])
                    chunk = lz4.block.decompress(source.take(n),uncompressed_size=frame,dict=window)
                    _check(0 < len(chunk) <= length-len(blob), 'invalid frame')
                    blob.extend(chunk)
                    window = (window+chunk)[-65536:]
                blobs.append(bytes(blob))
        else:
            compressed = header[12]-header[18]-header[20]
            buf = _Lane(_decode(codec,source,size,compressed))
            blobs = [buf.take(n) for n in lengths]
            buf.end()
        _check(source.take(4) == s2.END, 'blob trailer')
    two.end()
    source.end()
    blobs.reverse()
    return blobs


def loads(block):
    """Decode a complete DATA, MDAT or CTRL block, preserving types for dumps()."""
    source = _Lane(bytes(block))
    h = _HEADER.unpack(source.take(_HEADER.size))
    _check(h[0] == 0x4b563305 and h[2] in (0,1,2) and h[3] == 0, 'signature or codec')
    _check(h[17]+h[19] == h[11] <= _LIMIT, 'buffer sizes')
    one = _Lane(_decode(h[2],source,h[17],h[18]))
    two = _Lane(_decode(h[2],source,h[19],h[20]))
    auxiliary = _lanes(one,(h[5],h[15],h[6],h[7]))
    one.end()
    lengths = _Lane(two.take(h[26]*4))
    main = _lanes(two,h[21:25])
    types = _Lane(two.take(h[8]))
    blobs = _blobs(source,two,h)
    strings = []
    pool = auxiliary[1]
    count = auxiliary[4].read(_CODECS[12])
    _check(count <= len(pool.data), 'string count')
    for _ in range(count):
        end = pool.data.index(0,pool.pos)
        strings.append(pool.data[pool.pos:end].decode('utf-8'))
        pool.pos = end+1

    def string():
        ix = main[4].read(_CODECS[11])
        if ix == -1:
            return ''
        _check(0 <= ix < len(strings), 'bad string id')
        return strings[ix]

    def node():
        tag = types.next()
        flag = types.next() if tag & 128 else 0
        _check(not tag & 64 and flag <= 7, 'unknown node flag')
        return (tag & 63,flag)

    def read(spec, lane):
        kind,flag = spec
        _check(not flag or kind in (6,9), 'unexpected flag')
        if kind in _CONST:
            x = _CONST[kind]
            return _NUMBER[kind](x) if kind in _NUMBER else x
        if kind in _CODECS:
            fmt = _CODECS[kind]
            x = lane[fmt.size].read(fmt)
            return _NUMBER[kind](x) if kind != 2 else x
        if kind == 6:
            value = string()
            if flag == 1:
                return s2.Resource(value)
            if flag == 2:
                return s2.ResourceName(value)
            if flag:
                value = String(value)
                value.flag = flag
            return value
        if kind == 7:
            return blobs.pop()
        if kind == 9:
            n = lengths.read(_CODECS[12])
            obj = Object()
            obj.flag = flag
            for _ in range(n):
                tag = node()
                key = string()
                _check(key not in obj,'duplicate key')
                obj[key] = read(tag,main)
            return obj
        if kind in (8,10,24,25):
            n = main[4].read(_CODECS[12]) if kind in (8,10) else main[1].next()
            _check(n <= 8*1024*1024, 'array size')
            if kind == 8:
                return Array(read(node(),main) for _ in range(n))
            element = node()
            values = auxiliary if kind == 25 else main
            arr = Array(read(element,values) for _ in range(n))
            arr.kind,arr.element = kind,element
            return arr
        raise ValueError('Unknown KV3 type %d' % kind)

    result = read(node(),main)
    _check(not blobs, 'unused blobs')
    for stream in (types,lengths,*main.values(),*auxiliary.values()):
        stream.end()
    if isinstance(result,(Object,Array)):
        result.guid = h[1]
    return result


def _spec(value):
    """Select a node type. New literals follow s2.kv3 defaults."""
    if isinstance(value, dict):
        return 9, getattr(value,'flag',0)
    if isinstance(value,(list,tuple)):
        kind = getattr(value,'kind',8)
        if not value or kind == 8:
            return 8,0
        return (10 if len(value)>255 else kind),0
    if isinstance(value,s2.Resource):
        return 6,1
    if isinstance(value,s2.ResourceName):
        return 6,2
    if isinstance(value,str):
        return 6,getattr(value,'flag',0)
    if isinstance(value,bytes):
        return 7,0
    if value is None:
        return 1,0
    if isinstance(value,bool):
        return (13 if value else 14),0
    if hasattr(value,'kind'):
        return value.kind,0
    if isinstance(value,int):
        if -(1<<31) <= value < (1<<31):
            return 11,0
        return (3 if value<0 else 4),0
    if isinstance(value,float):
        return 5,0
    raise TypeError('Unknown KV3 value type: '+str(type(value)))


def _join_lanes(lanes, prefix=b''):
    data = bytearray(prefix)
    for width, stream in lanes.items():
        if stream:
            data.extend(bytes(-len(data) % width))
            data.extend(stream)
    return bytes(data)


def dumps(value):
    """Write uncompressed v5, preserving the type information retained by loads.

    Appended values in existing typed arrays inherit the element type. For a new
    heterogeneous array, assign a plain list. Newly constructed dictionaries
    and lists may freely contain s2.Resource, s2.ResourceName and numbers.
    """
    main = {w:bytearray() for w in (1,2,4,8)}
    aux = {w:bytearray() for w in (1,2,4,8)}
    types, lengths = bytearray(), bytearray()
    strings, blobs = {}, []
    nodes = arrays = elements = main_arrays = 0

    def name(v):
        _check(isinstance(v,str) and '\0' not in v, 'bad string')
        main[4].extend(pack('<i',strings.setdefault(v,len(strings)) if v else -1))

    def tag(spec):
        kind, flag = spec
        if flag:
            types.extend((128|kind,flag))
        else:
            types.append(kind)

    def write(x,lane,element=None):
        nonlocal nodes,arrays,elements,main_arrays
        # The original writer reserves nodes for the root and object fields.
        # Packed array children use their own allocation.
        if element is None:
            nodes += 1
            spec = _spec(x)
            tag(spec)
        else:
            spec = element
        kind,flag = spec
        if kind in _CODECS:
            fmt = _CODECS[kind]
            _check(isinstance(x,(float,int)), 'non-numeric typed array value')
            lane[fmt.size].extend(fmt.pack(x))
        elif kind in _CONST:
            _check(x == _CONST[kind], 'value changed in a constant typed array')
        elif kind == 6:
            _check(not getattr(x,'flag',0) or _spec(x) == spec, 'string flag changed')
            name(x)
        elif kind == 7:
            _check(isinstance(x,bytes), 'blob required')
            blobs.append(x)
        elif kind == 9:
            _check(isinstance(x,dict),'object required')
            lengths.extend(pack('<I',len(x)))
            for k, v in x.items():
                name(k)
                write(v,main)
        elif kind in (8,10,24,25):
            _check(isinstance(x,(list,tuple)), 'array required')
            arrays += 1
            # Across the supplied models the allocator counts auxiliary
            # arrays of 32 or more entries. Smaller ones stay packed.
            if kind != 25 or len(x) >= 32:
                main_arrays += 1
                elements += max(1,len(x))
            if kind in (8,10):
                main[4].extend(pack('<I',len(x)))
            else:
                main[1].append(len(x))
            subtype = None
            if kind != 8:
                _check(x and getattr(x,'element',None), 'typed array missing element schema')
                subtype = x.element
                tag(subtype)
            target = aux if kind == 25 else main
            for child in x:
                write(child,target,subtype)
        else:
            raise ValueError('Unknown KV3 kind %d' % kind)

    write(value,main)
    aux[1][:0] = b''.join(s.encode('utf-8') + b'\0' for s in strings)
    aux[4][:0] = pack('<I',len(strings))
    one = _join_lanes(aux)
    two = _join_lanes(main,lengths) + types + b''.join(pack('<I',len(b)) for b in blobs) + s2.END
    total = len(one)+len(two)
    objects = len(lengths)//4
    h = _HEADER.pack(0x4b563305,getattr(value,'guid',s2.GENERIC),0,0,0,
                     len(aux[1]),len(aux[4])//4,len(aux[8])//8,len(types),
                     min(objects,65535),min(arrays,65535),total,total,len(blobs),
                     sum(map(len,blobs)),len(aux[2])//2,0,len(one),0,len(two),0,
                     *(len(b)//w for w,b in main.items()),nodes,objects,main_arrays,elements)
    return h + one + two + b''.join(blobs) + (s2.END if blobs else b'')
