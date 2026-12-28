"""Encode one rigidly weighted Source 2 skin stream in the native 24-byte layout."""
from math import atan2, copysign, hypot, isfinite, tau
from struct import Struct

SOURCE = Struct("<12f")
RIGID = Struct("<3f2hII")


def _frame(nx, ny, nz, tx, ty, tz, handedness):
    # Project onto an octahedron, then unfold the lower hemisphere.
    length = abs(nx) + abs(ny) + abs(nz)
    if length == 0 or handedness not in (-1., 1.):
        raise ValueError("Invalid normal or tangent sign")
    x, y = nx/length, ny/length
    if nz < 0:
        x, y = copysign(1-abs(y), x), copysign(1-abs(x), y)
    u, v = (1+x)*511.5, (1+y)*511.5

    # Pick the nearest decoded unit normal from the four corners of the cell.
    # Using its own tangent basis avoids discontinuity at the equator.
    best = -2.
    for a in (int(u), min(1023, int(u)+1)):
        for b in (int(v), min(1023, int(v)+1)):
            i, j = 2*a-1023, 2*b-1023
            k = 1023-abs(i)-abs(j)
            if k < 0:
                i, j = copysign(1023-abs(j), i), copysign(1023-abs(i), j)
            magnitude = hypot(i, j, k)
            score = (nx*i + ny*j + nz*k)/magnitude
            if score > best:
                best = score
                bits = (a << 12) | (b << 22)
                x, y, z = i/magnitude, j/magnitude, k/magnitude

    # Project the tangent onto an orthonormal frame around the packed normal.
    sign = 1. if z >= 0 else -1.
    d = 1. / (1. + abs(z))
    along = tx*(1. - x*x*d) - ty*x*y*d - tz*sign*x
    across = -tx*sign*x*y*d + ty*sign*(1. - y*y*d) - tz*y
    if hypot(along, across) < 1e-6:
        raise ValueError("Tangent is parallel to its normal")
    steps = round((atan2(across, along) % tau) * (2047. / tau))
    return bits | (steps << 1) | int(handedness > 0)


def pack_vertices(verts):
    """Float XYZ, SNORM16 UV, packed tangent frame, and four local bone indices."""
    if not verts or len(verts) % SOURCE.size:
        raise ValueError("Invalid source vertex buffer length")
    packed = bytearray()
    for row in SOURCE.iter_unpack(verts):
        u, v = row[10:]
        if not all(map(isfinite, row)) or max(abs(u), abs(v)) > 1:
            raise ValueError("Invalid vertex or UV outside the signed normalized range")
        packed.extend(RIGID.pack(*row[:3], round(u*32767), round(v*32767),
                                 _frame(*row[3:10]), 0))
    return bytes(packed)


SKINNED = Struct('<3f2hI4B4B')


def pack_skinned(verts, tip_weights):
    """Add two joint indices and normalized byte weights to each packed frame."""
    source = pack_vertices(verts)
    if len(source) != len(tip_weights)*RIGID.size:
        raise ValueError('Weight count mismatch')
    out = bytearray()
    for i, w in enumerate(tip_weights):
        if not 0 <= w <= 1:
            raise ValueError('Invalid joint weight')
        tip = round(w*255)
        out += source[i*RIGID.size:i*RIGID.size+20]
        # The largest influence comes first, even at the poles.
        if tip <= 127:
            out += bytes([0,1,0,0,255-tip,tip,0,0])
        else:
            out += bytes([1,0,0,0,tip,255-tip,0,0])
    return bytes(out)
