"""Tailor individual brims in bind-pose space. Preserve stock hero geometry."""
from math import exp
import math

import hat


def paige(x,y,z,center):
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    # Ease the brow over the front curl. The back now sits directly on the hair.
    x+=hat._smooth((x-2)/3.7)*exp(-((y+2.3)/3.2)**2)*hat._smooth((8.-z)/4.)*.47
    return x+a,y+b,z+c


def solomon(x,y,z,center):
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    w=hat._smooth((-x-2.)/5.4)*exp(-(y/5.8)**4)*hat._smooth((9.-z)/4.5)
    x-=w*.92
    z+=w*.34
    return x+a,y+b,z+c


def mcginnis(x,y,z,center):
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    opening=hat._smooth((x-2.4)/3.4)*exp(-((y-.2)/3.9)**2)*hat._smooth((8.7-z)/5.2)
    x+=.9*opening
    z+=.08*opening
    return x+a,y+b,z+c


def _celeste(x, y, z, center):
    # Only lift the front edge around the horn. The old rear arch cleared a bow.
    brow = exp(-((y+.62)/4.35)**2)*hat._smooth((x-.18)/5.35)
    root = hat._smooth((95.55-z)/11.1)
    return x-2.04*root*brow, y, z+2.84*root*brow


def _bebop(x, y, z, center):
    # Pull the fur in around the dome, keeping the brow high over the optics
    # and wrapping the far side lower behind the side plates.
    a,b,c = center
    x,y,z = x-a,y-b,z-c
    root = hat._smooth((6.-z)/3.8)
    front = hat._smooth((x-2.)/5.)
    rear = hat._smooth((-x-2.)/4.)
    z += root * (-1.18 - .55*y/6. + 1.75*front + .28*rear)
    x -= root * (front - .80*rear)
    y *= 1. - .062*root
    return x+a, y+b, z+c


def haze(x,y,z,center):
    a,b,c=center
    x,y,z = x-a,y-b,z-c
    seat = hat._smooth((8.-z)/6.0)
    rear = hat._smooth((-x-4.5)/6.)
    front = hat._smooth((x-4.)/4.)
    z += -.88*seat*front + seat*.50*rear
    x -= .26*seat*front
    return x+a,y+b,z+c


def _seven(x,y,z,center):
    # Lock the cuff to Seven's tilted circular socket while allowing
    # the hook to rise above the electrical deck.
    a,b,c = center
    u = .984808*(x-a) - .173648*(z-c)
    v = y-b
    w = .173648*(x-a) + .984808*(z-c)
    # Reverse the roll in the boss and cuff, fading into the upright fold.
    level = .990268*w - .139173*v
    weight = hat._smooth((7.3-level)/4.9)
    v += weight*(.139173*w-.009732*v)
    w += weight*(level-w)
    return a+.984808*u+.173648*w, b+v, c-.173648*u+.984808*w


def doorman(x,y,z,center):
    # Follow the hair above the temples and expose the loose front curls.
    a,b,c=center
    q,v,w=x-a,y-b,z-c
    root=hat._smooth((5.-w+.48*q)/3.8)
    front=hat._smooth((q-2.)/3.8)
    back=hat._smooth((-q-1.)/5.3)
    side=hat._smooth((abs(v)-2.3)/2.7)
    z+=root*(.92*front-.4*back-.32*side)
    return x,y,z


def viper(x,y,z,center):
    # Cup the broad crown behind the eyes and taper the band between her fins.
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    root=hat._smooth((6.5-z)/4.5)
    front=hat._smooth((x-.5)/5.)
    rear=hat._smooth((-x-1.4)/4.1)
    y*=1.-.095*root
    z-=root*(.375+.35*front+1.70*rear)
    return x+a,y+b,z+c


# Each row follows the velvet from the seated side of the bun to the tie.
# Span, inner and outer (y,z) and tilt are in the head's bind coordinates.
_CALICO_FOLD = (
    (-9.14,5.55, -4.33,4.15,  3.65,5.72,-.27),
    (-8.95,5.35, -4.83,5.03,  2.55,6.85, .19),
    (-7.78,5.12, -5.32,5.89, -1.48,8.85, .36),
    (-7.70,4.85, -5.79,6.61, -5.23,8.82, .45),
    (-7.27,4.62, -6.16,6.96, -5.52,9.05, .38),
    (-6.75,4.38, -6.49,7.38, -5.85,9.27, .28),
    (-6.20,4.12, -6.82,7.73, -6.16,9.51, .20),
    (-5.70,3.86, -7.11,8.00, -6.44,9.85, .14),
    (-5.21,3.62, -7.36,8.24, -6.70,10.26,.08),
    (-4.77,3.34, -7.59,8.45, -6.97,10.69,0.),
    (-4.35,3.12, -7.80,8.57, -7.27,11.04,0.),
    (-3.97,2.94, -8.00,8.58, -7.59,11.34,0.),
    (-3.60,2.73, -8.17,8.46, -7.88,11.63,0.),
    (-3.21,2.55, -8.30,8.19, -8.51,11.44,0.),
    (-2.79,2.32, -8.40,7.74, -9.10,11.00,0.),
    (-2.21,2.08, -8.55,7.12, -9.55,10.31,0.),
)


def _calico_fold(u, j, center):
    a,b,yi,zi,yo,zo,tilt = _CALICO_FOLD[j]
    angle = math.tau*(u % 1.)
    s,c = math.sin(angle),math.cos(angle)
    x = .5*(a+b+(b-a)*s)
    y = .5*(yi+yo+(yi-yo)*c)
    z = .5*(zi+zo+(zi-zo)*c)-tilt*s
    # Raise a soft arch on the cat's ear side while the fold sweeps past.
    arch = hat._smooth((j-.2)/2.8)*hat._smooth((12-j)/8.)
    z += 1.72*arch*(1.-.64*c)*(.35+.65*math.exp(-((x+2.)/4.7)**2))
    # Roll the upper edge into the bend and gather the velvet near the tie.
    z += .68*hat._smooth((j-3)/5.)*hat._smooth((16-j)/4.)*(1.-.17*c)
    pleat = (.44*math.cos(angle*4+j*.43)+.58*math.sin(angle*3-j*.65)
             +.39*math.cos(angle*7-j*.22))*(.8+.2*c)
    fold = .115*pleat*hat._smooth((16-j)/4.)
    x += s*fold*hat._smooth((j+1)/4.)
    y -= fold
    z -= c*fold
    return x+center[0],y+center[1],z+center[2]


def _calico_seat(x, y, z, v, center, fur):
    # Follow the hairline on the cat side, tapering into the stationary fold.
    # Keep the inner edge of the rolled cuff seated against the hair.
    dx, dy, dz = (a-b for a,b in zip((x,y,z), center))
    smooth = hat._smooth
    if fur:
        row = round(v*15)
        roll = smooth((row-1.)/3.5)*smooth((14.-row)/4.)
        side = smooth((dy-1.4)/3.9)
        front = exp(-((dx-.5)/4.5)**2)
        x += .58*roll*smooth((-dx-4.)/4.6)
        y -= side*roll*(.9 + .44*front*smooth(dz/1.8))
        z -= .65*side*front*smooth((dz+.15)/2.4)
        z += .7*side*front*smooth(-dz/1.6)
    elif 1 <= (row := round(v*(len(hat._CUTS)+1))) <= 9:
        side = smooth((dy-1.7)/3.)*smooth((10-row)/2.)
        nape = smooth((dy-2.)/2.4)*smooth((4.6-dz)/1.3)*smooth((-dx-1.)/2.)*smooth((dx+9.1)/1.5)
        x += .6*smooth((4.8-dz)/3.)*smooth((-dx-4.)/3.) - .2*nape
        y -= .45*side*(1. + smooth((dx+3.)/2.)) + .9*nape
    return x, y, z


def _shoulder_fold(x, y, z, center, row):
    """Ease the fixed crown forward over the plate, below the hinge."""
    if not 6 <= row <= 9:
        return x, y, z
    smooth = hat._smooth
    dx, dy = x-center[0], y-center[1]
    w = smooth((row-5.)/3.)
    side = smooth((dy-.5)/1.9)
    if row == 9:
        # Leave the stud pocket open at full retraction.
        side *= 1.-smooth((dx-1.)/1.8)
    back = smooth((1.6-dx)/2.6)*smooth((1.-dy)/2.)
    x += .4*w*side
    y += w*(.7*back-.65*side)

    # Tip the opposite fold across the stud's path between keys 11 and 12.
    if row >= 8:
        fold = smooth((dx+1.)/2.)*smooth(5.-dx)*smooth((-dy-1.3)/2.5)
        front = smooth((dx-1.)/2.8)
        if row == 8:
            x -= .7*fold
            y += fold*(-.65+1.45*front)
            z += fold*(-.35+.55*front)
        else:
            x += .4*fold
            y += fold*(-.65+.1*front)
            z += fold*(.05+.5*front)
    return x, y, z


def _ear_fold(x, y, z, center, row, u):
    """Shape the fixed side where the cat passes through at takeoff."""
    side = hat._smooth((u-.35)/.07)*hat._smooth((.65-u)/.07)
    dx = x-center[0]
    arch = side*exp(-((dx+1.)/1.75)**2)
    if row == 7:
        y += .08*arch - .32*side*exp(-((dx+4.2)/2.1)**2)
        z -= .05*arch
    elif row == 8:
        y -= .12*arch
        z += .4*side*exp(-((dx-1.35)/1.75)**2)
    elif row == 9:
        x += .12*arch
        y += .25*arch
        z += .32*arch
    return x, y, z


def _cast_clearance(x, y, z, center, v, fur):
    # Keep room for the retracting stud near the top. Lift the seated
    # velvet over the shoulder and taper the fur more gently at the back.
    cx, cy, cz = center
    smooth = hat._smooth
    if not fur:
        h = z-cz
        w = smooth((h-4.)/3.9)*smooth(10.-27.*v)
        x += .16*w*(1.7-(x-cx))
        y += w*(.85*smooth((cy-y-1.)/3.4)*smooth(9.-27.*v)
                + .18*smooth((y-cy+1.)/3.))
        z += .91*smooth((5.-h)/3.2)
        x, y, z = _shoulder_fold(x, y, z, center, round(v*(len(hat._CUTS)+1)))
    else:
        rear = smooth((cx-x-1.)/3.6)*smooth((cy-y+1.)/3.2)
        x += .20*rear - .035*(x-cx)
        y -= .035*(y-cy)
        inside = smooth((.35-min(v, 1.-v))/.22)
        # Cover the front seam over the coarser dome at the third detail level.
        lining = .56 - .08*smooth((x-cx-2.)/1.6)*smooth((y-cy-1.)/1.5)
        z += .72 - .28*rear + inside*lining
    return x, y, z


def _jump_clearance(x, y, z, u, v, center, fur):
    row = round(v*(15 if fur else len(hat._CUTS)+1))
    smooth = hat._smooth
    dx, dy = x-center[0], y-center[1]
    rear = smooth((-dx-6.25)/1.8)
    if fur:
        # Ease the outside of the roll down and in, leaving the lining fixed.
        roll = smooth((row-1.)/2.5)*smooth((11.-row)/3.)
        back = smooth((-dx-2.)/3.)
        side = roll*smooth((dy-1.6)/2.7)
        rim = roll*rear*smooth((dy+1.)/2.35)*smooth((9.-row)/2.)
        top = smooth((row-4.)/2.)
        x += .58*rim
        y -= side*(.5+.12*back+(.15*back-.05)*top)
        z -= .15*side+.2*rim
    elif 2 <= row <= 9:
        # Take in the back over the bun. Turn the fixed fold back before
        # the cat springs up, retaining the anchored edge of the moving fold.
        side = smooth((u-.31)/.11)*smooth((.725-u)/.1)
        front = side*smooth((6.-dx)/3.)
        face = front*smooth((dx+1.8)/2.4)
        x += rear*smooth((row-1)/3.)*(.19 if row <= 6 else .53 if row < 9 else 0.)
        if row <= 6:
            y -= front*smooth((dx+4.05)/3.5)*(.39,.78,.78,.78,.08)[row-2]
            if row == 5:
                y += .29*face
        else:
            arch = side*exp(-((dx+.92)/2.18)**2)
            x += (.05,-.63,.43)[row-7]*arch
            y += (-.34,-.17,.52)[row-7]*arch
            z += (.06,.4,.38)[row-7]*arch
            if row == 7:
                y += .12*face
            if row == 8:
                y += .53*face-.28*side*smooth((-dx-1.)/3.)
                z += .8*face
            x, y, z = _ear_fold(x, y, z, center, row, u)
    return x, y, z


def calico(x,y,z,center):
    # Two-stage roll. The velvet takes the bun's volume while the cuff hugs the hairline.
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    rear=hat._smooth((-x-1.)/4.5)
    front=hat._smooth((x-.6)/4.5)
    root=hat._smooth((6.9-z)/4.8)
    fold=hat._smooth((11.2-z)/3.4)
    knot=-.61+2.40*hat._smooth((z+1.2)/2.87)+1.31*hat._smooth((z-1.72)/2.4)
    x-=rear*knot*fold+.4*front*root
    y*=1.+.165*rear*fold-.04*root
    y-=.63*rear*hat._smooth((-y-.7)/1.8)*fold
    z+=rear*(.52*fold-.88*root)-.74*front*root-.69*root
    return x+a,y+b,z+c


def mirage(x,y,z,center):
    # Round the band over the rear knot and turn its front edge in above the forelock.
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    rear=hat._smooth((-x-1.4)/5.4)*exp(-(y/5.75)**4)
    fold=hat._smooth((10.8-z)/3.1)
    top=hat._smooth((z-.8)/2.75)
    upper=hat._smooth((z+1.78)/3.15)
    front=hat._smooth((x-2.)/4.)*fold
    x+=front*(1.64*hat._smooth((z-1.52)/2.65)-.39)
    x-=.81*hat._smooth((x-6.31)/1.90)
    x-=rear*fold*(.56+2.31*upper+1.35*top)
    z+=rear*fold*(2.10*top-1.10)
    return x+a,y+b,z+c


def _mirage_taper(x, y, z, center, v, fur):
    # Slim the sides and lower the velvet. Retain extra depth over the
    # hair knot and fade out the lateral taper toward the pom attachment.
    q, r, s = (a-b for a, b in zip((x,y,z), center))
    front = hat._smooth((q-1.)/4.)
    back = hat._smooth((-q-2.)/6.)
    outside = hat._smooth((abs(r)-2.)/4.)
    upper = hat._smooth((s-3.)/4.)
    high = 0. if fur else upper*(1.-hat._smooth((v-.53)/.37))
    x -= .105*q*(.38*outside+.6*high)
    y -= .149*r*(.25+.65*front+.35*back+.55*high)
    z -= .146*max(s-3.,0.)*upper*(1.-.68*back)
    if fur:
        z -= .05*(s-.4)*(1.-hat._smooth((s-2.)/2.5))
    return x, y, z


def ratking(x,y,z,center):
    # The five spires are hidden. Round off the upper fold, draw the cuff
    # inward at the temples and arch back up around the base of each ear.
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    droop=hat._smooth((-y-6.)/9.)*hat._smooth((z-5.)/7.)
    shell=hat._smooth((z-5.)/11.)
    seat=1.-shell
    arch=hat._smooth((-x+4.)/10.)*hat._smooth((abs(y)-2.)/5.)*seat
    edge=hat._smooth((14.-z)/7.)
    x=x*(1.-.23*seat-.05*edge)+.95*seat+.4*shell+2.5*arch
    y=y*(1.-.03*seat+.035*shell-.13*edge)
    brow=hat._smooth((x+3.)/4.)*edge*(1.+.85*hat._smooth((abs(y)-3.)/5.))
    z=z*(1.-.11*seat)-1.05*seat+2.6*arch-2.15*droop-.78*brow
    x*=1.-.13*shell
    y*=1.-.09*shell
    return a+x,b+y,c+z


def _violet(x,y,z,center):
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    # Cover the beret edge at the temple and leave the sweep of bangs visible.
    side=hat._smooth((y-1.)/4.8)*exp(-((x+1.85)/5.1)**2)
    rear=hat._smooth((-x-2.3)/3.8)*exp(-((y-2.2)/6.)**2)
    y+=side*.64
    x-=rear*.52
    return x+a,y+b,z+c


def _harrow(x,y,z,center):
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    front=hat._smooth((x-1.)/5.4)
    seat=hat._smooth((9.-z)/6.)
    y*=1.+.043*seat
    z+=seat*(.5*hat._smooth((-x-1.8)/4.2)-.81*front)
    return x+a,y+b,z+c


_CUTS = {
    'models/heroes_staging/viper/viper.vmdl_c': viper,
    'models/heroes_wip/chessmaster/chessmaster.vmdl_c': solomon,
    'models/heroes_staging/mirage_v2/mirage.vmdl_c': mirage,
    'models/heroes_wip/artist/artist.vmdl_c': _violet,
    'models/heroes_wip/nurse/nurse.vmdl_c': _harrow,
    'models/heroes_wip/ratking/ratking.vmdl_c': ratking,
    'models/heroes_staging/nano/nano_v2/nano.vmdl_c': calico,
    'models/heroes_wip/doorman_v2/doorman.vmdl_c': doorman,
    'models/heroes_wip/mcginnis/mcginnis.vmdl_c': mcginnis,
    'models/heroes_wip/bookworm/bookworm.vmdl_c': paige,
    'models/heroes_staging/gigawatt_prisoner/gigawatt_prisoner.vmdl_c': _seven,
    'models/heroes_staging/haze/haze.vmdl_c': haze,
    'models/heroes_wip/unicorn/unicorn.vmdl_c': _celeste,
    'models/heroes_staging/bebop/bebop.vmdl_c': _bebop,
}


def _bebop_fold(x, y, z, u, v, fit):
    """Pass over the retracting plate without raising the fur or moving the tie."""
    cx, cy, cz = fit['center']
    smooth = hat._smooth
    # Pull in the midsection, then let the loose end fall at full width.
    sx, sy, dx, dy, dz, lo, hi = fit['cinch']
    w = smooth((v-lo)/(hi-lo)) * smooth((.86-v)/(.86-hi))
    x += w * (dx - (x-cx)*sx)
    y += w * (dy - (y-cy)*sy)
    z += w * dz
    # Open the rear of the bend over the shoulder stud.
    ease = smooth((v-.225)/.145) * smooth((.67-v)/(.67-.37))
    ease *= smooth((4.5-(x-cx))/6.)
    x += .9*ease
    y -= .45*ease
    z += 1.75*ease
    # Round the outer arc, leaving a deeper tuck along its inner seam.
    dome = smooth((v-.22)/.28) * smooth((.82-v)/.32)
    z += dome * (.6 - .55*math.cos(math.tau*u))
    y -= dome * .8
    y += w * .09 * (cy-y)
    x += w * .09 * (cx-x) * .66
    z -= w * smooth((x-cx+.5)/6) * 1.15
    # The stud reaches this side between retraction keys 11 and 12.
    z += 1.9*exp(-((x-cx-2.85)/3.5)**2-((y-cy+4.7)/2.1)**2-((z-cz-10.2)/2.8)**2)
    return x, y, z


def _calico_drape(points, end, bobble, center):
    """Roll the crest over sooner and ease the tip down to the zipline limit."""
    cx, cy, cz = center
    # Ease the takeoff side around the ear tips without compressing the bun.
    pocket = {7: (0., -.02, .04), 8: (-.2, -.57, -.39),
              9: (-.74, -.53, .45), 10: (0., .01, .42),
              11: (0., 0., .26), 12: (0., 0., .05)}
    for i, v in enumerate(points):
        if end < i < bobble:
            continue
        x, y, z = v[:3]
        if i < bobble:
            row = round((len(hat._CUTS)+1)*v[7])
            blend = hat._smooth((row-19.)/6.)
            drop = 1.05*max(0., z-cz-7.65)/3.84
            drop += 1.85*hat._smooth((cy-y-4.95)/3.8)
            z -= drop*(1.-blend) + .4*blend
            if row in pocket:
                gain = math.sin(math.pi*(v[6]%1.))**6
                dx, dy, dz = pocket[row]
                x, y, z = x+gain*dx, y+gain*dy, z+gain*dz
        else:
            z -= .4
        points[i] = (x,y,z) + v[3:]

    # Spread the bend over three fixed rings, leaving the weighted fold alone.
    # Each row includes both copies of the UV seam.
    curve = {7: (.31, 0., -.25, 0.), 8: (.83, -.14, .06, .35),
             9: (.33, 0., .13, .06)}
    stride = next(i for i, v in enumerate(points) if v[7] != points[0][7])
    for row, (step, dx, dy, dz) in curve.items():
        for i in range((row-1)*stride, row*stride):
            v, after = points[i], points[i+stride]
            gain = math.sin(math.pi*(v[6]%1.))**6
            if row == 7:
                gain *= hat._smooth((v[0]-cx+3.75)/1.8)
            xyz = tuple(a+gain*(step*(b-a)+d) for a, b, d in zip(v, after, (dx,dy,dz)))
            points[i] = xyz + v[3:]


def _low_bebop(points, end, bobble, fit):
    """Roll the crown over the cast stud and carry the pom with the tie."""
    smooth = hat._smooth
    center = fit['center']
    angle = math.radians(fit['fall'])
    offset = (.58*math.cos(angle), .58*math.sin(angle), -3.)
    for i, p in enumerate(points):
        if i >= bobble:
            points[i] = tuple(a+b for a,b in zip(p,offset)) + p[3:]
            continue
        row = round(p[7]*(len(hat._CUTS)+1))
        if i > end or row < 9:
            continue
        x, y, z = (a-b for a, b in zip(p, center))
        if row == 9:
            # Leave the retracting stud a little more room inside the fold.
            x += .12*smooth((x-1.)/1.5)*smooth((-y-2.)/1.5)
        else:
            tie = smooth((row-18.)/6.)
            crest = .38*math.log1p(exp((z-11.3)/.62))
            fall = .42*smooth((-y-3.2)/6.)*smooth((row-10.)/6.)
            z -= (1.-tie)*(crest+fall)
            # Add fullness under the bend and turn the end down alongside the head.
            inside = smooth((math.cos(math.tau*(p[6] % 1.-.085))+.5)/1.5)
            z -= smooth((22.-row)/3.)*(1.6*inside*smooth((row-12.)/5.) + .35*smooth((row-14.)/4.))
            y -= 1.25*smooth((row-10.)/5.)*smooth((23.-row)/4.)
            x, y, z = (a+tie*b for a,b in zip((x,y,z),offset))
        points[i] = (x+center[0], y+center[1], z+center[2]) + p[3:]


def _ivy(points, end, bobble, center):
    """Draw velvet ahead of the two wing spurs. Keep the tuft at its sewn knot."""
    smooth = hat._smooth
    cx, cy, cz = center
    before = points[end][:3]
    for i in range(end + 1):
        v = points[i]
        x, y, z = v[0]-cx, v[1]-cy, v[2]-cz
        rise = smooth((z-2.3)/6) * smooth((1.-v[7])/.12)
        x += 5.5*rise*(1-smooth((-y-3)/6))*(1-.39*smooth((x-1)/7))*(1-.42*smooth((y+.5)/4))
        y += .25*rise
        scale = (.3 + .12*smooth((x+3)/8) + .23*smooth((x-3)/5)
                 + .44*smooth((y+3)/4) + .40*smooth((-y-4.8)/4.5))
        z -= max(z-1.35, 0)*(1-scale)*smooth((x+7)/3.8)
        z -= .78*smooth((-y-7.2)/2.9)
        points[i] = (x+cx, y+cy, z+cz) + v[3:]
    offset = tuple(a-b for a,b in zip(points[end],before))
    for i in range(bobble, len(points)):
        v = points[i]
        points[i] = tuple(a+b for a,b in zip(v,offset)) + v[3:]

    # Relax only the upper fold. Weld the duplicate meridian on every pass.
    n = 48
    stride = n+1
    if end+1 != 26*stride+2*n:
        raise ValueError('Review Ivy crown topology')
    for _ in range(3):
        prev = points.copy()
        for j in range(7,25):
            w = .72*smooth((j-6)/6)*smooth((25-j)/5)
            for k in range(n):
                i = j*stride+k
                v = prev[i]
                near = (i-stride, i+stride, j*stride+(k-1)%n, j*stride+(k+1)%n)
                p = tuple(v[d]+w*(.25*sum(prev[a][d] for a in near)-v[d]) for d in range(3))
                points[i] = p+v[3:]
            seam = j*stride+n
            points[seam] = points[seam-n][:3]+prev[seam][3:]


def shape(fitted, triangles, fit):
    """Apply after placement in bind-pose coordinates. Keep the pom rigid."""
    cut = _CUTS.get(fit.get('path'))
    adjustments = fit.get('relief', ())
    reach = fit.get('reach', 0.)
    lift = fit.get('lift', 0.)
    lining = fit.get('lining')
    if not (cut or adjustments or reach or lift or lining):
        return fitted
    end = max(i for face in triangles if face[3] == hat.VELVET for i in face[:3])
    bobble = next(i+1 for i in range(end+1,len(fitted)-1)
                  if fitted[i][7] == 1. and fitted[i+1][7] < .5)
    adjusted = list(fitted)
    cx,cy,cz = fit['center']
    angle = math.radians(fit['fall'])
    offset = (reach*math.cos(angle), reach*math.sin(angle), lift)
    for i, v in enumerate(fitted):
        if i >= bobble:
            # Move the intact pom with the knot. The motion pivot stays fixed.
            adjusted[i] = tuple(a+b for a,b in zip(v,offset)) + tuple(v[3:])
            continue
        point = v[:3]
        if cut is not None:
            point = cut(*point,fit['center'])
        x,y,z = point
        # Each entry gives a center, a spread and a displacement in model units.
        # This eases the fabric over individual locks, pins or raised seams.
        for (a,b,c),(rx,ry,rz),(dx,dy,dz) in adjustments:
            r = ((x-cx-a)/rx)**2+((y-cy-b)/ry)**2+((z-cz-c)/rz)**2
            w = exp(-r)
            x,y,z = x+dx*w, y+dy*w, z+dz*w
        if lining and i>end:
            # Tuck only the inner rows of fur under the brim. The front edge
            # can descend further over a sloping brow than over the nape.
            inside = (.5 + .5*math.cos(math.tau*(v[7]%1.+.1)))**3
            # Preserve the outside surface through the top of the roll.
            if .2 <= v[7] <= .6:
                inside = 0.
            front = hat._smooth((x-cx+1.)/5.)
            depth,width,drop = lining
            x -= (x-cx)*depth*inside
            y -= (y-cy)*width*inside
            z -= drop*inside*(.25+.75*front)
            if fit.get('turnback'):
                # Fold the inner fur toward the scalp to conceal the red
                # crown underside. Leave the outside rows at full radius.
                inset, lower = fit['turnback']
                if cut is paige:
                    # Ease into the high arch over her rear bun.
                    inside *= 1.-.55*hat._smooth((cx-x+1.)/3.)*hat._smooth(abs(y-cy)/2.5)
                x -= (x-cx)*inset*inside
                y -= (y-cy)*inset*inside
                z -= lower*inside
        if cut is haze and i>end:
            # Roll the inner fur back over the lining, following the smoke
            # opening. Keep the outer arch and escaping strands untouched.
            inside = .5 + .5*math.cos(math.tau*(v[7]%1.+.1))
            z -= 1.35*inside**3*hat._smooth((cx-x-4.)/4.)
        if cut is mirage and i>end:
            # Thicken the inner roll beneath the knot without pushing the
            # outer edge through the swept hair. UV rows 0 and 15 coincide.
            inner = .5 + .5*math.cos(math.tau*(v[7]%1.+.1))
            back = hat._smooth((cx-x+1.)/6.)
            seat = inner**3*(.08+.15*back)
            x -= (x-cx)*seat
            y -= (y-cy)*seat*.75
            z -= seat*1.7
        if i<=end and (lift or reach):
            w = hat._smooth((v[7]-.37)/.5)
            x,y,z = (a+w*b for a,b in zip((x,y,z),offset))
        if i <= end and cut is calico and fit.get('side_fold'):
            # Use the cloth UVs so the two sides of the seam meet exactly.
            row = round((len(hat._CUTS)+1)*v[7]) - 7
            if 0 <= row < len(_CALICO_FOLD):
                x, y, z = _calico_fold(v[6], row, fit['center'])
            # Scoop out the front of the shoulder cat's path on takeoff.
            # Retain the volume on the opposite side over the bun.
            if -3 <= row <= 2:
                tuck = 2.6*exp(-((x-cx-2.2)/2.9)**2-((y-cy-2.)/3.8)**2-((z-cz-6.25)/2.45)**2)
                y -= tuck
                z -= .35*tuck
        if i <= end and cut is _bebop and fit.get('cinch'):
            x, y, z = _bebop_fold(x, y, z, v[6], v[7], fit)
        if cut is _bebop and fit.get('cinch'):
            # Fit the roll and lower crown together. Keep room around
            # the rivets above the optics and at the rear of the head.
            a, b, h = x-cx, y-cy, z-cz
            smooth = hat._smooth
            seat = smooth((7.6-h)/5.45)
            seat *= 1. - .85*smooth((abs(a)-3.)/2.35)*smooth((h-2.15)/1.55)
            x -= .08*a*seat
            y -= .08*b*seat
            if i <= end:
                # Narrow the rear and open a pocket for the shoulder stud
                # at full retraction. End the adjustment before the hinge.
                w = smooth((h-3.15)/3.65)*smooth((12.5-h)/3.5)
                w *= smooth(10.-27.*v[7])
                w *= smooth((a+4.4)/4.2 + smooth((h-5.25)/2.35))
                x += w*(1.1-.27*a)
                pocket = smooth((b+1.7)/3.2)*smooth((7.15-a)/4.6)
                y += w*(1.05*pocket*smooth((h-4.2)/4.5) + .55*smooth((-b-2.7)/1.8))
            else:
                # Lift the lining and cant the white roll away from the plate.
                inside = smooth((.265-min(v[7], 1.-v[7]))/.23)
                z += .045*b + .32*inside
            x, y, z = _cast_clearance(x, y, z, fit['center'], v[7], i > end)
        if cut is calico:
            x, y, z = _calico_seat(x, y, z, v[7], fit['center'], i > end)
            x, y, z = _jump_clearance(x, y, z, v[6], v[7], fit['center'], i > end)
        if cut is mirage:
            x, y, z = _mirage_taper(x, y, z, fit['center'], v[7], i > end)
        if cut is ratking and i <= end:
            # Blend the last five rings back into the knot inside the pom.
            # The cuff, lower crown and the rigid ball keep their placements.
            tuck = hat._smooth((v[7]*(len(hat._CUTS)+1)-21.)/5.)
            x += tuck*(v[0]+offset[0]-x)
            y += tuck*(v[1]+offset[1]-y)
            z += tuck*(v[2]+offset[2]-z)
        adjusted[i] = (x,y,z) + tuple(v[3:])

    if fit.get('path') == 'models/heroes_wip/ivy/ivy.vmdl_c':
        _ivy(adjusted, end, bobble, fit['center'])

    if cut is _bebop and fit.get('cinch'):
        _low_bebop(adjusted, end, bobble, fit)
    elif cut is calico:
        _calico_drape(adjusted, end, bobble, fit['center'])

    # Recompute surface normals, sharing the result at UV seams.
    normals = {v[:3]: [0.,0.,0.] for v in adjusted[:bobble]}
    for face in triangles:
        if face[0] >= bobble:
            continue
        n = hat._face(adjusted, face)
        for i in face[:3]:
            total = normals[adjusted[i][:3]]
            for j in range(3):
                total[j] += n[j]
    for i, v in enumerate(adjusted[:bobble]):
        adjusted[i] = v[:3] + hat._unit(normals[v[:3]]) + v[6:]
    return adjusted
