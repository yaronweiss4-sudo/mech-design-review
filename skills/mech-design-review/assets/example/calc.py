#!/usr/bin/env python3
"""Independent check of the example project (a fictional workshop crane). Pattern to copy: every number that
appears on the page is printed here first, assumptions carry a range, and cases.json lets build_page.py
prove that the page's JavaScript gives the same numbers."""
import json, os, sys
from math import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'scripts'))
from mechcalc import *
def pr(k, v): print('%-34s %s' % (k, {a: (round(b, 2) if isinstance(b, float) else b) for a, b in v.items()} if isinstance(v, dict) else v))

# ---- given by the (fictional) drawings
LOAD, DYN, FRONT, REAR = 500, 1.25, 1200, -50                      # kg, dynamic factor, wheel positions
OWN = [(22, 0), (14, 500), (10, 1050), (9, 250), (30, 575), (10, 575)]    # mast, boom, extension, cylinder, legs, wheels+cross beam
outer, inner, mast, leg = rhs(80, 80, 5), rhs(60, 60, 5), rhs(120, 120, 6), rhs(100, 60, 5)
PIV, CLOW, CUP = (0, 1700), (100, 900), (500, 1630)                 # boom pivot, lower and upper cylinder pins
F = lambda kg, dyn=DYN: kg*g*dyn

def cyl(kg, reach, ang=0.0):
    a = radians(ang); x, y = CUP[0]-PIV[0], CUP[1]-PIV[1]; ux, uy = x*cos(a)-y*sin(a), x*sin(a)+y*cos(a)
    dx, dy = PIV[0]+ux-CLOW[0], PIV[1]+uy-CLOW[1]; L = hypot(dx, dy); arm = ux*dy/L-uy*dx/L
    Fc = F(kg)*reach*cos(a)/arm; return Fc, L, dx/L, dy/L

# ---- system: tipping over the front wheels, level floor, load at rest
def tip(kg, reach, slope=0.0):                                     # slope toward the front, percent
    t = slope/100; hs = lambda x, y: x+y*t; own = [(m, hs(x, 600)) for m, x in OWN]
    return tip_margin(own+[(kg, hs(reach, 1100))], FRONT)
pr('tipping, reach 1500', judge(lambda reach, slope: tip(LOAD, reach, slope), dict(reach=1500, slope=0), dict(slope=(0, 2)), 1.4))
pr('tipping, reach 1200', tip(LOAD, 1200)); pr('reach where it tips', [r for r in range(1000, 1501, 5) if tip(LOAD, r) >= 1][-1])
# ---- boom
def boom(kg, reach, fy=235.0): s1, s2 = F(kg)*(reach-500)/outer['W'], F(kg)*max(0, reach-1000)/inner['W']; return s1, s2, fy/max(s1, s2)
pr('boom S235, reach 1500', boom(LOAD, 1500)); pr('boom S355, reach 1500', boom(LOAD, 1500, 355)); o2, i2 = rhs(100, 80, 6), rhs(80, 60, 5)
pr('fix 100x80x6 + 80x60x5 S355', [355/(F(LOAD)*1000/o2['W']), 355/(F(LOAD)*500/i2['W'])]); pr('boom S235, reach 1000', boom(LOAD, 1000))
# ---- cylinder 40/22, 200 bar
Fc, L, ex, ey = cyl(LOAD, 1500); swing = [(a, *cyl(LOAD, 1500, a)[:2]) for a in range(0, 51)]                        # the whole stroke, not only its ends
pr('cylinder force min..max', (min(q[1] for q in swing), max(q[1:2]+q[:1] for q in swing))); pr('length min..max', (swing[0][2], swing[-1][2])); pr('push available', cylinder(40, 22, 200)[0])
def rod(d, K): return min(rod_buckling(d, l, K=K)/f for _, f, l in swing)          # K 0.55: the barrel stiffens the rod, K 1: the whole length is rod
pr('rod 22 buckling factor', judge(lambda K: rod(22, K), dict(K=.8), dict(K=(.55, 1))  , 3)); pr('rod 32', judge(lambda K: rod(32, K), dict(K=.8), dict(K=(.55, 1)), 3))
# ---- what the answers to the questions would change
pr('load only at reach 1000: tip, boom', (tip(LOAD, 1000), boom(LOAD, 1000)[2])); pr('  and the rod', min(rod_buckling(22, l, K=.8)/f for f, l, *_ in (cyl(LOAD, 1000, a) for a in range(51))))
# ---- mast, pivot pin, legs, wheels
pr('mast', (F(LOAD)*1500/mast['W'], 235/(F(LOAD)*1500/mast['W']))); Rp = max(hypot(f*x, f*y-F(LOAD)) for f, _, x, y in (cyl(LOAD, 1500, a) for a in range(51))); pr('pivot force, worst', Rp); pr('pin 25: shear, bending, bearing', pin_double_shear(Rp, 25, 80, 8))
tot = LOAD+sum(m for m, _ in OWN); pr('front wheel kg, share .5-.7', [tot*.5, tot*.7]); Fw = tot*.5*g*DYN; pr('leg', (Fw*FRONT/leg['W'], 355/(Fw*FRONT/leg['W'])))
pr('own mass', tot-LOAD); pr('wheels', judge(lambda share: tot*share, dict(share=.5), dict(share=(.5, .7)), 350, 'max'))

cases = [dict(sim='system', set=dict(reach=r, load=500, slope=s), expect=dict(margin=tip(500, r, s))) for r, s in ((1300, 0), (1500, 0), (1400, 2))]
cases += [dict(sim='boom', set=dict(load=k, reach=r), expect=dict(s1=boom(k, r)[0], sf=boom(k, r)[2])) for k, r in ((500, 1500), (800, 1200))]
cases += [dict(sim='cyl', set=dict(ang=a, reach=1500, d=22), expect=dict(F=cyl(500, 1500, a)[0]/1000, L=cyl(500, 1500, a)[1], sf=rod_buckling(22, cyl(500, 1500, a)[1], K=.8)/cyl(500, 1500, a)[0])) for a in (0, 25, 50)]
json.dump(cases, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cases.json'), 'w'), indent=1)
