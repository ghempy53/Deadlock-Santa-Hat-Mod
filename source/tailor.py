"""Tailor individual brims in bind-pose space. Preserve stock hero geometry."""
from math import exp
import math

import hat


def paige(x,y,z,center):
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    arch=hat._smooth((-x-.35)/6.)*exp(-((y+.4)/5.5)**4)*hat._smooth((10.5-z)/6.25)
    x+=arch*2.57+hat._smooth((x-2)/3.7)*exp(-((y+2.3)/3.2)**2)*hat._smooth((8.-z)/4.)*.47
    z+=arch*2.66
    return x+a,y+b,z+c


def graves(x,y,z,center):
    # Seat the cuff on the fringe and temples, then sweep it up over both buns.
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    base=hat._smooth((10.9-z)/6.4)
    buns=hat._smooth((-x+2.35)/6.5)*hat._smooth((abs(y)+1.75)/5.95)*base
    temples=exp(-((x-.96)/3.52)**2)*hat._smooth((abs(y)-.65)/3.95)*base
    fringe=hat._smooth((x-.2)/5.)*base
    x+=1.63*buns-.47*fringe
    y*=1.-.11*temples
    z+=2.1*buns-1.35*temples-.53*fringe
    return x+a,y+b,z+c


def solomon(x,y,z,center):
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    w=hat._smooth((-x-2.)/5.4)*exp(-(y/5.8)**4)*hat._smooth((9.-z)/4.5)
    x-=w*.92
    z+=w*.34
    return x+a,y+b,z+c


def geist(x,y,z,center):
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    sweep=hat._smooth((-y-1.5)/4)*exp(-((x+1.25)/4.5)**2)*hat._smooth((9-z)/5.5)
    high=hat._smooth((-x+.7)/5.2)*hat._smooth((y+.3)/3.7)*hat._smooth((8.-z)/4.8)
    x-=.82*high
    y+=sweep*2.27+.34*high+hat._smooth((y-2)/4.)*hat._smooth((7.-z)/4.)*.35
    z+=sweep*1.65+.52*high
    return x+a,y+b,z+c


def mcginnis(x,y,z,center):
    a,b,c=center
    x,y,z=x-a,y-b,z-c
    opening=hat._smooth((x-2.4)/3.4)*exp(-((y-.2)/3.9)**2)*hat._smooth((8.7-z)/5.2)
    x+=.9*opening
    z+=.08*opening
    return x+a,y+b,z+c


def _celeste(x,y,z,center):
    a,b,c=center
    brow=exp(-((y+.62)/4.35)**2)*hat._smooth((x-.18)/5.35)
    ribbon=exp(-((y-.30)/6.4)**2)*hat._smooth((-x-.5)/5.2)
    root=hat._smooth((95.55-z)/11.1)
    x+=root*(1.22*ribbon-1.98*brow)
    z+=root*(2.8*brow+4.35*ribbon)
    return x,y,z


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


def sinclair(v,center,velvet):
    # Follow the top hat's four-degree tilt. Lengthen the lower velvet rings
    # to cover the crown, leaving the upper hook and pom unchanged.
    t=hat._smooth((v[7]-.12)/.24) if velvet else 0.
    if t>=1:
        return tuple(v[:3])
    a,b,h=center
    p=math.radians(-4.)
    c,s=math.cos(p),math.sin(p)
    x,y,z=v[0]-a,v[1]-b,v[2]-h
    x,z=c*x-s*z,s*x+c*z
    z-=4.67*(1-t)
    if velvet:
        scale=.85+.15*hat._smooth((z+.9)/2.1)
        x*=scale
        y*=scale
        rad=math.hypot(x/6.11,y/5.28)
        if rad>.3:
            minimum=.86+.2*hat._smooth((z+2.25)/4.56)
            ripple=.016*math.cos((v[6]%1.)*math.tau*7.+v[7]*10.)
            q=1+(max(0.,minimum/rad-1)+ripple)*(1-hat._smooth((v[7]-.288)/.11))
            x*=q
            y*=q
        # Wrap the rigid top hat with diagonal gathers at the crown.
        theta=math.atan2(y,x)
        rr=.5+.5*math.cos(2.25*z+.67*math.sin(theta)+.78*math.cos(2*theta))
        scale=1.+(.02+.069*rr)*math.exp(-((z-.55)/3.45)**2)
        x*=scale
        y*=scale
        z-=.56*hat._smooth((z-3.15)/4.)*hat._smooth((.68-v[7])/.28)
    else:
        x*=.892
        y*=.842
        z+=.78*hat._smooth((abs(y)-3.7)/1.85)
    return a+c*x+s*z,b+y,h-s*x+c*z


def holliday(x,y,z,center):
    # Curve the cuff to clear both rolled edges of the cowboy brim.
    a,b,c=center
    q,v,w=x-a,y-b,z-c
    root=hat._smooth((7.-w+.16*q)/3.9)
    front=hat._smooth((q-1.)/5.)
    side=hat._smooth((abs(v)-2.2)/3.8)
    back=hat._smooth((-q-1.)/5.2)
    higher_edge=hat._smooth((-v-1.)/3.)*hat._smooth((q-1.)/3.)
    x+=root*(.43*front-.29*back)
    z+=root*(1.03*side-1.06*front-1.02*back+.82*higher_edge)
    return x,y,z


def doorman(x,y,z,center):
    # Clear the front insignia and let the side buttons show.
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


def ivy(x, y, z, center):
    # Wrap the asymmetric beret and let the original visor emerge at the brow.
    a,b,c = center
    x,y,z = x-a,y-b,z-c
    side = hat._smooth((-y-1.35)/5.)*exp(-((x+2.8)/4.)**2)
    seat = hat._smooth((9.-z)/6.)
    y -= side*seat*1.5
    z -= 1.35*seat*hat._smooth((x+1.)/5.)
    return x+a,y+b,z+c


def ratking(x,y,z,center):
    # Keep the upper fold tall enough for the metal crown. Pull the cuff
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
    z=z*(1.-.22*seat)-1.05*seat+3.35*shell+2.6*arch-3.65*droop-.78*brow
    return a+x,b+y,c+z


def rem(x, y, z, center):
    # Leave room for the original pom on one side and hug the other temple.
    a,b,c = center
    x,y,z = x-a,y-b,z-c
    side = hat._smooth((-y+2.)/8.)
    y *= 1.-.30*side
    x *= 1.-.08*side
    return x+a,y+b,z+c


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
    'models/heroes_wip/necro/necro.vmdl_c': graves,
    'models/heroes_wip/chessmaster/chessmaster.vmdl_c': solomon,
    'models/heroes_staging/mirage_v2/mirage.vmdl_c': mirage,
    'models/heroes_wip/artist/artist.vmdl_c': _violet,
    'models/heroes_wip/nurse/nurse.vmdl_c': _harrow,
    'models/heroes_wip/ivy/ivy.vmdl_c': ivy,
    'models/heroes_wip/ratking/ratking.vmdl_c': ratking,
    'models/heroes_wip/familiar/familiar_wip.vmdl_c': rem,
    'models/heroes_staging/nano/nano_v2/nano.vmdl_c': calico,
    'models/heroes_staging/magician_v2/magician.vmdl_c': sinclair,
    'models/heroes_staging/astro/astro.vmdl_c': holliday,
    'models/heroes_wip/doorman_v2/doorman.vmdl_c': doorman,
    'models/heroes_wip/geist/geist.vmdl_c': geist,
    'models/heroes_wip/mcginnis/mcginnis.vmdl_c': mcginnis,
    'models/heroes_wip/bookworm/bookworm.vmdl_c': paige,
    'models/heroes_staging/gigawatt_prisoner/gigawatt_prisoner.vmdl_c': _seven,
    'models/heroes_staging/haze/haze.vmdl_c': haze,
    'models/heroes_wip/unicorn/unicorn.vmdl_c': _celeste,
    'models/heroes_staging/bebop/bebop.vmdl_c': _bebop,
}


def shape(fitted, triangles, fit):
    """Apply after placement in bind-pose coordinates. Keep the pom rigid."""
    cut = _CUTS.get(fit.get('path'))
    adjustments = fit.get('relief', ())
    reach = fit.get('reach', 0.)
    lift = fit.get('lift', 0.)
    if not (cut or adjustments or reach or lift):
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
            point = sinclair(v,fit['center'],i<=end) if cut is sinclair else cut(*point,fit['center'])
        x,y,z = point
        # Each entry gives a center, a spread and a displacement in model units.
        # This eases the fabric over individual locks, pins or raised seams.
        for (a,b,c),(rx,ry,rz),(dx,dy,dz) in adjustments:
            r = ((x-cx-a)/rx)**2+((y-cy-b)/ry)**2+((z-cz-c)/rz)**2
            w = exp(-r)
            x,y,z = x+dx*w, y+dy*w, z+dz*w
        if i<=end and (lift or reach):
            w = hat._smooth((v[7]-.37)/.5)
            x,y,z = (a+w*b for a,b in zip((x,y,z),offset))
        adjusted[i] = (x,y,z) + tuple(v[3:])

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
