"""Direct the folded crown in model space without turning the fitted cuff."""
from functools import lru_cache
from math import atan2, sin, cos, radians, degrees, tau, isfinite
import hat
import placement
import tailor


@lru_cache(maxsize=1)
def _template():
    # Parametric source rings before any head-specific correction. Reverse
    # the standard profile's simple rotation and oval scale.
    cap = hat._crown('standard')
    angle, rx, ry, h = hat._VARIANTS['standard']
    c,s = cos(radians(angle)),sin(radians(angle))
    points = [(-c*x/rx-s*y/ry,s*x/rx-c*y/ry,z/h) for x,y,z,*_ in cap.points]
    return cap.n, points


def _turn(space, p, a):
    x,y,z = p
    return space(cos(a)*x-sin(a)*y,sin(a)*x+cos(a)*y,z)


def _direction(fit, space, offset):
    # Solve for the desired *world* azimuth after oval scaling and all three
    # rotations. This also accounts for the exact center of the tuft.
    angle = radians(fit['fall'])
    if not isfinite(angle):
        raise ValueError('Invalid hat direction')
    def center(a):
        p = _turn(space,(1.305,-.006,.485),a)
        q = next(placement.transform([p+(0.,0.,1.)],fit))[:3]
        return tuple(x+y for x,y in zip(q,offset))
    def error(a):
        x,y,_ = (p-c for p,c in zip(center(a),fit['center']))
        return atan2(y*cos(angle)-x*sin(angle),x*cos(angle)+y*sin(angle))
    a = -error(0.)
    for _ in range(16):
        err = error(a)
        if abs(err) < 1e-10:
            break
        slope = (error(a+.0001)-err)/.0001
        a -= err/max(.5,slope)
    if abs(error(a)) > 1e-6:
        raise ValueError('Cannot orient pom on this fit')
    return a


def apply(vertices,triangles,fit):
    """Fit R2 mesh. Optional fall is the pom azimuth in degrees from +X toward +Y."""
    if 'fall' not in fit:
        return list(placement.transform(vertices,fit))
    profile = fit.get('profile','standard')
    def space(x,y,z):
        return hat._hat_space(x,y,z,profile)
    n, source = _template()
    stride = n+1
    rows = (len(source)-2*n)//stride
    first = next(i+1 for i in range(len(source),len(vertices)-1)
                 if vertices[i][7] == 1 and vertices[i+1][7] < .5)
    root = space(1.305,-.006,.485)
    pom = list(placement.transform(vertices[first:],fit))
    center = next(placement.transform([root+(0.,0.,1.)],fit))[:3]
    offset = [(min(v[i] for v in pom)+max(v[i] for v in pom))/2-center[i] for i in range(3)]
    angle = _direction(fit,space,offset)
    shift = round(angle*n/tau)
    new = list(vertices)
    # Re-index each ring by the closest whole segment to the angular offset.
    # Adjacent rings now meet on the same physical meridian even after a half
    # turn. The arcs above the transition remain rigid and retain their folds.
    fixed = 4
    for j in range(fixed,rows):
        f = hat._smooth((j-fixed+1)/8.)
        for i in range(stride):
            k = j*stride+i
            q = _turn(space,source[j*stride+(i-shift)%n],angle)
            new[k] = tuple((1-f)*a+f*b for a,b in zip(vertices[k],q))+tuple(vertices[k][3:])
    for k in range(rows*stride+n,len(source)):
        new[k] = _turn(space,source[k],angle)+tuple(vertices[k][3:])
    # Translate the pom as one rigid part, preserving its shape and lighting.
    goal = _turn(space,(1.305,-.006,.485),angle)
    for k in range(first,len(new)):
        new[k] = tuple(a+b-c for a,b,c in zip(vertices[k],goal,root))+tuple(vertices[k][3:])
    # Lift only the free fold and pom to clear ears and long hair. Express the
    # world-space vertical offset in local coordinates before rebuilding normals.
    lift = {'models/heroes_wip/inferno/inferno.vmdl_c': 1.38,
            'models/heroes_wip/wraith/wraith.vmdl_c': 1.17,
            'models/heroes_wip/ratking/ratking.vmdl_c': 5.6,
            'models/heroes_wip/ivy/ivy.vmdl_c': 1.8,
            'models/heroes_staging/viper/viper.vmdl_c': 1.1}.get(fit.get('path'),0.)
    if lift:
        pitch, yaw, roll = map(radians, fit['angles'])
        x, y, z = -sin(pitch), cos(pitch)*sin(roll), cos(pitch)*cos(roll)
        x, y, z = (a/b for a,b in zip((x,y,z), fit['radii']))
        delta = (x*cos(yaw)+y*sin(yaw), -x*sin(yaw)+y*cos(yaw), z)
        for k, v in enumerate(new):
            if k >= first or rows*stride+n <= k < len(source):
                rise = lift
            elif k < rows*stride:
                rise = lift * hat._smooth((k//stride-10)/14.)
            else:
                continue
            if rise:
                new[k] = tuple(v[i]+rise*delta[i] for i in range(3)) + tuple(v[3:])

    # Area-weighted normals welded at the meridian and duplicated end poles.
    normals = {p[:3]:[0.,0.,0.] for p in new[:len(source)]}
    for tri in triangles:
        if tri[3] != hat.VELVET:
            continue
        face = hat._face(new,tri)
        for i in tri[:3]:
            out = normals[new[i][:3]]
            for j in range(3):
                out[j] += face[j]
    for k in range(fixed*stride,len(source)):
        if rows*stride <= k < rows*stride+n:
            continue
        p = new[k]
        new[k] = p[:3]+hat._unit(normals[p[:3]])+p[6:]
    return tailor.shape(list(placement.transform(new,fit)), triangles, fit)
