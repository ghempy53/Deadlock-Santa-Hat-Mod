"""Original, deterministic floppy Santa hat. Run with an optional output .obj path.

Coordinates are Z up, X forward, Y left. A unit approximates the cuff radius. The origin sits on its lower edge, at the center of the head.
"""
from math import cos, sin, radians, tau, exp, sqrt
from pathlib import Path
import sys

VELVET, FUR = 0, 1
NAMES = ('oxblood_velvet', 'ivory_shearling')


def _cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def _unit(a):
    length = sqrt(sum(x*x for x in a))
    return tuple(x/length for x in a)


def _face(vertices, tri):
    a, b, c = (vertices[i] for i in tri[:3])
    return _cross([b[i]-a[i] for i in range(3)], [c[i]-a[i] for i in range(3)])


class _Part:
    """Sweep a strip of counter-clockwise rings. Share normals across UV cuts."""
    def __init__(self, segments, material):
        self.n = segments
        self.material = material
        self.points = []
        self.faces = []
        self.previous = None

    def ring(self, generate, v):
        n = self.n
        row = len(self.points)
        for i in range(n+1):
            xyz, color = generate(tau*(i % n)/n)
            self.points.append((*xyz, i/n, v, *color))
        if self.previous is not None:
            for i in range(n):
                a, c = self.previous+i, row+i
                self.faces.extend(((a, a+1, c+1), (a, c+1, c)))
        self.previous = row

    def pole(self, upper, xyz, color, v):
        first = self.previous if upper else 0
        for i in range(self.n):
            pole = len(self.points)
            self.points.append((*xyz, (i+.5)/self.n, v, *color))
            a = first+i
            self.faces.append((a, a+1, pole) if upper else (a+1, a, pole))

    def append_to(self, vertices, triangles):
        start = len(vertices)
        # Position keys weld the cuff's two periodic boundaries and ball poles.
        normals = {p[:3]: [0., 0., 0.] for p in self.points}
        for tri in self.faces:
            face = _face(self.points, tri)
            for j in tri:
                average = normals[self.points[j][:3]]
                for k in range(3):
                    average[k] += face[k]
            triangles.append((start+tri[0], start+tri[1], start+tri[2], self.material))
        for point in self.points:
            vertices.append((*point[:3], *_unit(normals[point[:3]]), *point[3:]))


# Sweep the rolled cloth from its roots to the tied end. The near and far
# seams have different lengths. Compress the inside of the elbow into a deep
# fold and let the longer, outer seam hang vertically over the trim.
#            Near (depth,z)   Far (depth,z)   Half width
_CUTS = [
    (.825, .190, -.825, .190, .825),
    (.871, .323, -.871, .323, .871),
    (.854, .447, -.874, .468, .879),
    (.822, .501, -.871, .550, .871),
    (.788, .548, -.844, .637, .858),
    (.777, .596, -.808, .698, .829),
    (.791, .653, -.770, .757, .807),
    (.820, .716, -.773, .831, .792),
    (.824, .795, -.743, .916, .777),
    (.792, .865, -.696,1.002, .745),
    (.747, .918, -.637,1.089, .702),
    (.721, .979, -.550,1.176, .660),
    (.714,1.038, -.441,1.264, .621),
    (.738,1.092, -.310,1.342, .580),
    (.777,1.132, -.151,1.412, .529),
    (.828,1.145,  .031,1.466, .483),
    (.884,1.135,  .218,1.496, .448),
    (.938,1.108,  .427,1.505, .409),
    (.980,1.065,  .656,1.487, .379),
    (1.006,.997,  .883,1.437, .353),
    (1.032,.913, 1.070,1.351, .322),
    (1.072,.822, 1.213,1.225, .272),
    (1.120,.739, 1.314,1.079, .217),
    (1.165,.661, 1.362, .905, .179),
    (1.194,.585, 1.372, .742, .132),
    (1.207,.510, 1.363, .571, .089),
]

# Direction of fall, brim radii, height. Keep UVs and surface colors
# identical across all silhouettes so the entire roster shares one atlas.
_VARIANTS = {
    'standard': (56, 1.045, .985, 1.00),
    'haze':     (76, 1.115, .980, 1.09),
    'bebop':    (61, 1.065,1.065, .94),
    'venator':  (43, 1.065, .942, .98),
    'calico':   (78, 1.048, .968, 1.04),
}


def _smooth(t):
    t = min(1.,max(0.,t))
    return t*t*(3-2*t)


def _hat_space(lean, across, z, variant):
    angle, rx, ry, height = _VARIANTS[variant]
    c, s = cos(radians(angle)), sin(radians(angle))
    x, y = -c*lean+s*across, -s*lean-c*across
    root = 1-_smooth((z-.36)/.91)
    if variant == 'haze':
        # Seat the brow low. Turn the back edge sharply upwards into an
        # arch over the smoke, with the pom well away from its path.
        opening = _bump((x+1.02)/.716)
        z += 0.89*opening*(1.-z/2.0) - .104*root*_smooth((x+.05)/.86)
        x -= .115*root*opening
        y *= 1+.076*opening*root
    elif variant == 'bebop':
        # Spread the lower cap over the metal dome. Clear the side bolts.
        z += root*(.084*y*y-.021)
        x *= 1+.02*root
        # Give the rear bracket room under the fold without enlarging the
        # cuff or pulling cloth away from the brow.
        relief = _smooth((-x-.32)/.38) * _bump((y+.068)/.54)
        x -= .130 * relief * _bump((z-.650)/.223)
        y *= 1+.02*root
    elif variant == 'venator':
        # A long oval seat with a little relief over the temples.
        z += root*(.057*y*y-.054*x)
    elif variant == 'calico':
        # Keep the bobble clear of the back of the head and tip the band
        # up on the other side to make room for the sweep of the fringe.
        z += root*(.103*y+.043*x+.025)
        y += .04*root
    return rx*x, ry*y, height*z


def _velvet(t):
    return (.715*t, .126*t, .147*t)


def _ivory(t):
    return (min(1, .985*t), min(.98,.914*t), .814*t)


def _bump(t):
    return exp(-t*t)


def _crown(variant='standard'):
    part = _Part(48, VELVET)
    for index, (near,inner,far,outer,width) in enumerate(_CUTS):
        s = index/(len(_CUTS)-1)

        def fabric(a):
            # The vertical pleats open into two oblique folds where the
            # cloth pools on the band. Pinch the cut edge at the tie.
            foot = _bump((s-.20)/.168)
            middle = _bump((s-.50)/.25)
            tie = _bump((s-.886)/.116)
            b = a+.20*sin(5*s)-.40*s
            pleat = .023*cos(7*b+.23)+.013*sin(11*b+.91)+.016*sin(4*b-1.2)
            pleat += .045*_bump((b-3.4+.60*s)/.27) - .074*_bump((b-3.11+.6*s)/.17)
            pleat += .040*_bump((b-1.55-.44*s)/.22) - .076*_bump((b-1.29-.44*s)/.21)
            low = s-.246-.063*cos(a-.22)-.030*sin(2*a+.6)
            high = s-.414+.108*sin(a-.92)
            folds = (.044*_bump((low-.055)/.053)-.088*_bump(low/.039))*(.58-.417*sin(a))
            folds += (.058*_bump((high-.052)/.054)-.090*_bump(high/.038))*(.52+.46*sin(a-.39))
            gather = .033*sin(4*a+5.5*s)+.022*sin(7*a-3*s)+.021*cos(3*a-3*s)
            # Protect the tight inside of the fold against rumpling through
            # itself while keeping deep shadows between the layered seams.
            crease = max(0,cos(a))**4*_bump((s-.583)/.275)
            drape = 1 + (foot*pleat+folds+middle*gather+tie*(.061*cos(6*b)+.049*sin(4*b)))*(1-.93*crease)
            cut = .5*(1+cos(a)*drape)
            lean = far+(near-far)*cut
            z = outer+(inner-outer)*cut
            lateral = width*sin(a)*drape + .067*sin(5.2*s)*sin(s*tau*.5)
            xyz = _hat_space(lean,lateral,z,variant)
            shade = .286*_bump((z-.373)/.117)*foot + .38*crease
            nap = .032*sin(3*b-.3)+.011*sin(9*a+4*s)
            return xyz, _velvet(.981-shade+1.02*(drape-1)+nap-.183*tie)

        part.ring(fabric, (index+1)/(len(_CUTS)+1))
    # Soften the ridge left by each cut of the crown. Keep its base, knot,
    # UVs and shaded seam colors intact. Duplicate seam vertices receive
    # the same displacement on both sides.
    original = part.points[:]
    stride = part.n+1
    for j in range(stride,len(original)-stride):
        prev, p, nxt = original[j-stride], original[j], original[j+stride]
        smooth = tuple(.18*(prev[k]+nxt[k])+.64*p[k] for k in range(3))
        part.points[j] = smooth+p[3:]
    part.pole(False, _hat_space(0,0,.18,variant), _velvet(.47), 0)
    part.pole(True, _hat_space(1.29,0,.47,variant), _velvet(.53), 1)
    return part


def _cuff(variant='standard'):
    profile = [
        (.826, .022), (.908, .014), (.966, .049), (.996, .116),
        (1.006,.193), (1.002,.270), (.987, .349), (.955, .418),
        (.897, .458), (.826, .463), (.762, .436), (.724, .372),
        (.707, .267), (.718, .146), (.761, .063),
    ]
    part = _Part(70, FUR)
    for index in range(len(profile)+1):
        r,z = profile[index % len(profile)]
        v = index/len(profile)
        phase = tau*(v % 1)

        def wool(a):
            scallop = a+.020*sin(phase*2+a*6)+.028*sin(3*a)
            lock = sin(15*scallop+phase)+.55*sin(22*a-2*phase+.7)+.29*sin(31*a+3*phase)
            wave = .018*sin(a*4+.27)+.009*sin(8*a-1.9)+.005*sin(13*a+phase)
            ridge = .009*lock+.009*sin(11*a-phase*2)
            radius = r+ridge + .008*sin(7*a)
            lift = .030*sin(a-.7) + .018*sin(3*a+1) + wave + .006*lock
            color = _ivory(.953+.021*lock + .015*sin(8*a+phase) + .018*sin(3*a-.15)
                           - .174*_bump(z/.078) - .119*_bump((r-.73)/.087))
            return _hat_space(radius*cos(a), radius*sin(a), z+lift,variant), color

        part.ring(wool, v)
    return part


def _pom(variant='standard'):
    rings = 20
    part = _Part(36, FUR)
    cx,cy,cz = _hat_space(1.305,-.006,.485,variant)

    def tuft(x,y,h):
        lobes = sin(10*x+2*h+.5)*cos(8*y-4*h)+.84*sin(10*h-4*y)*cos(7*x+5*y)
        fluff = .59*cos(18*y+13*x+5*h)+.41*sin(17*x-11*y+10*h)+.4*cos(22*h-7*y-5*x)
        d = .268*(1+.047*lobes+.033*fluff)
        color = _ivory(.955+.036*lobes+.026*fluff - .17*max(0,h)**4+.031*h)
        return (cx+d*x, cy+d*y, cz+1.047*d*h), color

    for j in range(1, rings):
        lat = tau*(j/rings-.5)/2
        part.ring(lambda a: tuft(cos(lat)*cos(a), cos(lat)*sin(a), sin(lat)), j/rings)
    part.pole(False,*tuft(0,0,-1),0)
    part.pole(True,*tuft(0,0,1),1)
    return part


def _parts(variant):
    if variant not in _VARIANTS:
        raise ValueError('Unknown hat variant '+str(variant))
    return _crown(variant), _cuff(variant), _pom(variant)


def mesh(variant='standard'):
    """Return (vertices, triangles). Each vertex is (x,y,z, nx,ny,nz, u,v, r,g,b)
    in object space with sRGB floats. Triangles (i,j,k,material) are zero-based
    CCW from outside. Velvet = 0, shearling = 1. UVs use a bottom-left origin.
    """
    vertices, triangles = [], []
    for part in _parts(variant):
        part.append_to(vertices, triangles)
    return vertices, triangles


def weights(variant='standard'):
    """Tip joint influence for each vertex. The cuff and seat stay rigid."""
    crown, cuff, pom = _parts(variant)
    return ([_smooth((p[4]-.35)/.52) for p in crown.points] +
            [0.]*len(cuff.points) + [1.]*len(pom.points))


def export(path, variant="standard"):
    """Write OBJ geometry and its diffuse material library."""
    path = Path(path)
    materials = path.with_suffix('.mtl')
    vertices, triangles = mesh(variant)
    with materials.open('w', encoding='utf-8', newline='\n') as out:
        for name, color in zip(NAMES, (_velvet(1), _ivory(1))):
            print('newmtl', name, file=out)
            print('Kd', *color, file=out)
            print('Ks 0.035 0.03 0.025\nNs 14\nillum 2\n', file=out)
    with path.open('w', encoding='utf-8', newline='\n') as out:
        print('mtllib', materials.name, file=out)
        print('o Winters_Eve', file=out)
        for keyword, start, stop in (('v', 0, 3), ('vt', 6, 8), ('vn', 3, 6)):
            for p in vertices:
                print(keyword, *(f'{x:.8f}' for x in p[start:stop]), file=out)
        last = None
        for a,b,c,mat in triangles:
            if mat != last:
                print('usemtl', NAMES[mat], file=out)
                last = mat
            print('f', *(f'{k}/{k}/{k}' for k in (a+1,b+1,c+1)), file=out)


if __name__ == '__main__':
    export(sys.argv[1] if len(sys.argv) > 1 else 'hat.obj')
