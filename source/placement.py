"""Scale and tilt each profile in its hero's bind pose."""
import math


def transform(vertices, fit):
    # Turn the fold towards the free side first. The oval cuff can then be
    # sized to front-back depth and temple width independently of the pom.
    pitch, yaw, roll = map(math.radians, fit['angles'])
    cp, cy, cr = map(math.cos, (pitch, yaw, roll))
    sp, sy, sr = map(math.sin, (pitch, yaw, roll))
    center, radii = fit['center'], fit['radii']
    if len(center) != 3 or len(radii) != 3 or any(not 0 < a < 32 for a in radii):
        raise ValueError('Bad cap transform')

    def project(x, y, z, scale):
        x, y = (cy*x-sy*y)*scale[0], (sy*x+cy*y)*scale[1]
        z *= scale[2]
        y, z = cr*y-sr*z, sr*y+cr*z
        return cp*x+sp*z, y, cp*z-sp*x

    normal_scale = [1/a for a in radii]
    for v in vertices:
        point = project(*v[:3], radii)
        normal = project(*v[3:6], normal_scale)
        length = math.hypot(*normal)
        yield (tuple(a+b for a,b in zip(center,point)) +
               tuple(a/length for a in normal) + tuple(v[6:]))


def anchor_points(fitted, triangles, fit):
    # The final connected component is the fur ball. Average over its
    # bounding box to avoid bias from duplicated vertices at poles and seam.
    root = max(i for triangle in triangles if not triangle[3] for i in triangle[:3])
    first = next(i for i in range(root+1,len(fitted)) if i+1<len(fitted) and
                 fitted[i][7] == 1. and fitted[i+1][7] < .5)
    ball = fitted[first+1:]
    tip = tuple((max(c)+min(c))/2 for c in zip(*(v[:3] for v in ball)))
    pivot = next(transform([(0.,0.,.86,0.,0.,1.)],fit))[:3]
    return pivot, tip
