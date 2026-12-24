#!/usr/bin/env python3
"""mechcalc - small, tested formulas for an independent mechanical design check.

Units everywhere: mm, N, MPa, N*mm, kg. Exceptions are written in the docstring.
Run `python3 mechcalc.py` for the self-test before the first use in a session.
Every function is a first-order estimate. It does not replace a standard's full procedure.
"""
from math import pi, sqrt, tan, atan, atan2, cos, sin, radians, degrees, log
import itertools
import numpy as np

E_STEEL, G_STEEL, g = 210000.0, 81000.0, 9.81

# ---------------------------------------------------------------- sections
def rhs(h, b, t, corners=True):
    """Hollow rectangle, h along the bending direction. corners=True takes 4 % off I for the radii."""
    k = .96 if corners else 1.0
    I = (b*h**3 - (b-2*t)*(h-2*t)**3)/12*k; Iw = (h*b**3 - (h-2*t)*(b-2*t)**3)/12*k
    Am = (h-t)*(b-t)
    return dict(A=(h*b-(h-2*t)*(b-2*t))*(.97 if corners else 1), I=I, Iw=Iw, W=I/(h/2), Ww=Iw/(b/2),
                J=4*Am**2*t/(2*(h-t+b-t)), Wt=2*Am*t, h=h, b=b)
def tube(D, d=0.0):
    """Round tube, or a solid bar with d=0."""
    I = pi*(D**4-d**4)/64
    return dict(A=pi*(D*D-d*d)/4, I=I, Iw=I, W=2*I/D, Ww=2*I/D, J=2*I, Wt=4*I/D, h=D, b=D)
def plate(h, b):
    """Solid rectangle, h along the bending direction."""
    a, c = max(h, b), min(h, b); J = a*c**3*(1/3-.21*c/a*(1-(c/a)**4/12))
    return dict(A=h*b, I=b*h**3/12, Iw=h*b**3/12, W=b*h*h/6, Ww=h*b*b/6, J=J, Wt=J/c, h=h, b=b)

# ---------------------------------------------------------------- strength
def von_mises(sigma, tau): return sqrt(sigma**2 + 3*tau**2)
def cantilever(F, L, s, E=E_STEEL):
    """End load. -> sigma, deflection"""
    return F*L/s['W'], F*L**3/(3*E*s['I'])
def simple_beam(F, L, s, a=None, E=E_STEEL):
    """Point load at a (default mid span). -> sigma, deflection under the load"""
    a = L/2 if a is None else a; b = L-a
    return F*a*b/L/s['W'], F*a*a*b*b/(3*E*s['I']*L)
def shaft(M, T, d, fy, Kf=1.0):
    """Round shaft, bending M and torque T. Kf is a fatigue notch factor on bending. -> sigma_eq, SF"""
    s = von_mises(32*M*Kf/(pi*d**3), 16*T/(pi*d**3)); return s, fy/s
def pin_double_shear(F, d, t_mid, t_side, gap=0.0):
    """Pin in a fork. -> shear, bending (load spread on the plates), bearing pressure in the thinner side"""
    return F/(2*pi*d*d/4), F*(t_mid/8+t_side/4+gap/2)*32/(pi*d**3), max(F/(d*t_mid), F/(2*d*t_side))
def lug_tearout(F, t, d, e):
    """Edge distance e from the hole centre. -> shear stress on the two tear planes"""
    return F/(2*t*(e-d/2))
def fillet_weld(F, L, a, M=0.0, h=None):
    """Two parallel fillets, throat a, length L each, spaced h apart, load F along them and moment M between them.
    -> resultant throat stress"""
    return sqrt((F/(2*a*L))**2 + ((M/h)/(a*L) if h else 0)**2)
AS = {5: 14.2, 6: 20.1, 8: 36.6, 10: 58.0, 12: 84.3, 14: 115, 16: 157, 20: 245, 24: 353, 30: 561}
def bolt(size, grade=8.8):
    """-> stress area, yield N, preload at 70 % proof N (use for slip: n*mu*preload/SF)"""
    fy = int(grade)*100*(grade-int(grade)); A = AS[size]; return A, A*fy, .7*A*fy*.9
def buckling(L, s, fy, K=1.0, E=E_STEEL):
    """Euler or Johnson, whichever governs. K: 1 pinned, 2 cantilever, .7 fixed-pinned. -> critical force N, slenderness"""
    r = sqrt(min(s['I'], s['Iw'])/s['A']); lam = K*L/r; lc = pi*sqrt(2*E/fy)
    return (pi**2*E*s['A']/lam**2 if lam > lc else s['A']*fy*(1-(lam/lc)**2/2)), lam
def natural_freq(static_deflection):
    """-> Hz, from the static sag in mm under the real mass"""
    return sqrt(g*1000/static_deflection)/(2*pi)

# ---------------------------------------------------------------- machine elements
def bearing_life(C, P, rpm, roller=False):
    """C and P in the same unit. -> L10h hours"""
    return (C/P)**(10/3 if roller else 3)*1e6/(60*rpm)
def spring(d, D, n, G=81500.0, F=None):
    """Compression spring, D mean diameter, n active coils. -> rate N/mm, corrected shear stress at F, solid length (ground ends)"""
    C = D/d; K = (4*C-1)/(4*C-4)+.615/C
    return G*d**4/(8*D**3*n), (K*8*F*D/(pi*d**3) if F else None), d*(n+2)
def gear_force(T, d_pitch, alpha=20.0): 
    """-> tangential, radial N"""
    Ft = 2*T/d_pitch; return Ft, Ft*tan(radians(alpha))
def gear_bending(Ft, b, m, z, K=1.5):
    """Lewis, 20 deg full depth, rough. -> root stress"""
    return K*Ft/(b*m*(.484-2.87/z))
def lead_screw(F, d2, lead, mu=.12, flank=15.0):
    """Trapezoidal thread, flank half angle. -> raising torque, lowering torque (positive = self-locking), efficiency"""
    m = mu/cos(radians(flank)); f = lead/(pi*d2)
    up = F*d2/2*(f+m)/(1-m*f); dn = F*d2/2*(m-f)/(1+m*f); return up, dn, F*lead/(2*pi*up)
def key(T, d, b, h, L):
    """-> shear, side pressure (key half-depth)"""
    F = 2*T/d; return F/(b*L), F/(h/2*L)

# ---------------------------------------------------------------- hydraulics and drives
def cylinder(bore, rod, bar):
    """-> push N (full bore), pull N (rod side). Drawings often quote push for a cylinder that pulls."""
    p = bar/10; return p*pi*bore**2/4, p*pi*(bore**2-rod**2)/4
def rod_buckling(rod, L, fy=355.0, K=1.0):
    """L pin to pin at full stroke. -> critical force N"""
    return buckling(L, tube(rod), fy, K)[0]
def hyd_motor(cc, bar, eta=.9):
    """-> torque N*m"""
    return cc*1e-6*bar*1e5/(2*pi)*eta
def hyd_speed(lpm, cc, eta=.93):
    """-> rpm"""
    return lpm*1000/cc*eta
def pump_power(lpm, bar, eta=.85):
    """-> kW at the shaft"""
    return lpm*bar/600/eta
def drive(mass, wheel_torque, r, slope=0.0, roll=.05, mu=.5, driven=1.0):
    """mass kg, wheel_torque total N*m, r wheel radius m, slope and roll as fractions, driven = share of weight on driven wheels.
    -> dict: need N, torque_force N, grip N, ok, max_slope, hold N (what a brake must hold on this slope; do not count rolling resistance as a brake)"""
    W = mass*g; c = cos(atan(slope)); need = W*(sin(atan(slope))+roll*c); Ft = wheel_torque/r; grip = mu*W*driven*c
    return dict(need=need, torque_force=Ft, grip=grip, ok=min(Ft, grip) >= need, max_slope=min(Ft, mu*W*driven)/W-roll, hold=W*sin(atan(slope)))
def sleeve_slide(W, lever, length, mu):
    """Carriage on a post, load W at `lever` from the post, guide length `length`.
    -> lift force, net force that lowers it (negative = jammed), friction above which it jams"""
    N = W*lever/length; return W+2*mu*N, W-2*mu*N, length/(2*lever)

# ---------------------------------------------------------------- system
def tip_angle(cg_height, track_half, cg_offset=0.0):
    """-> static tipping angle, degrees"""
    return degrees(atan((track_half-abs(cg_offset))/cg_height))
def tip_margin(masses, edge):
    """masses: [(kg, x)], edge: x of the tipping line, load beyond it tips. -> stabilising / overturning moment"""
    s = sum(m*(edge-x) for m, x in masses if x < edge); o = sum(m*(x-edge) for m, x in masses if x > edge)
    return float('inf') if o == 0 else s/o
def cleat_conveyor(width, cleat, pitch, speed, incline, bulk, repose=20.0):
    """mm, m/s, deg, kg/m3. Material wedge behind each cleat. -> t/h"""
    a = radians(max(incline-repose, 1)); L = min(cleat/tan(a), pitch); A = L*(cleat-L*tan(a)/2)
    return A*1e-6*width/1000*bulk/(pitch/1000)*speed*3.6
def shaker(me, m_total, hz):
    """me kg*m of eccentric mass, m_total kg that moves. -> force N, amplitude mm, acceleration m/s2 (well above resonance)"""
    w = 2*pi*hz; return me*w*w, me/m_total*1000, me*w*w/m_total

# ---------------------------------------------------------------- verdict from a range, not from one number
def judge(f, nominal, ranges, limit, sense='min', known_low_confidence=False, strict=False):
    """f(**inputs) -> value. ranges: {name: (low, high)} for every input that is an assumption.
    sense 'min': value must be >= limit, 'max': value must be <= limit.
    -> dict(value, low, high, status). 'p' only when the whole range is good, 'f' when nominal and at least
    half of the corner cases are bad, otherwise 'u'. strict=True (input is only a simulation): 'f' needs the whole range
    to be bad, because the inputs are guesses. The driver is the assumption that moves the result most."""
    ok = (lambda v: v >= limit) if sense == 'min' else (lambda v: v <= limit)
    v0 = f(**nominal); names = list(ranges); vals = [v0]
    for combo in itertools.product(*[ranges[n] for n in names]): vals.append(f(**{**nominal, **dict(zip(names, combo))}))
    good = sum(ok(v) for v in vals[1:]) if len(vals) > 1 else (1 if ok(v0) else 0); n = max(1, len(vals)-1)
    st = 'p' if ok(v0) and good == n and not known_low_confidence else 'f' if not ok(v0) and good <= (0 if strict else n/2) else 'u'
    drv = max(names, key=lambda k: abs(f(**{**nominal, k: ranges[k][0]})-f(**{**nominal, k: ranges[k][1]}))) if names else None
    return dict(value=v0, low=min(vals), high=max(vals), status=st, driver=drv)

# ---------------------------------------------------------------- 3D beam frame (direct stiffness)
class Frame3D:
    """fr = Frame3D(); fr.member((0,0,0),(0,1000,0), rhs(100,100,5), up=(1,0,0), name='leg')
    `up` is the direction the section height h points to. fr.fix(p) or fr.fix(p,'xyz'), fr.spring(p,'x',k), fr.load(p,(Fx,Fy,Fz),(Mx,My,Mz)).
    res = fr.solve() -> res['stress'][name] peak sigma at member ends, res['disp'](p), res['react'](p). Split members at every load and joint."""
    def __init__(s): s.N = {}; s.M = []; s.S = {}; s.F = {}
    def n(s, p): return s.N.setdefault(tuple(round(float(c), 3) for c in p), len(s.N))
    def member(s, p, q, sec, up, name, truss=False, E=E_STEEL, G=G_STEEL): s.M.append((s.n(p), s.n(q), sec, np.array(up, float), name, truss, E, G))
    def chain(s, pts, sec, up, name):
        for a, b in zip(pts[:-1], pts[1:]): s.member(a, b, sec, up, name)
    def fix(s, p, dofs='xyzabc'):
        for c in dofs: s.S[(s.n(p), 'xyzabc'.index(c))] = 1e12
    def spring(s, p, dof, k): s.S[(s.n(p), 'xyzabc'.index(dof))] = k
    def load(s, p, F, M=(0, 0, 0)): s.F[s.n(p)] = s.F.get(s.n(p), np.zeros(6)) + np.array([*F, *M], float)
    def _k(s, m, P):
        a, b, c, up, _, truss, E, G = m; d = P[b]-P[a]; L = np.linalg.norm(d); x = d/L; y = up-np.dot(up, x)*x
        if np.linalg.norm(y) < 1e-6: raise ValueError('"up" is parallel to member %s' % m[4])
        y /= np.linalg.norm(y); z = np.cross(x, y); R = np.array([x, y, z]); T = np.zeros((12, 12))
        for i in range(4): T[3*i:3*i+3, 3*i:3*i+3] = R
        k = np.zeros((12, 12)); ea = E*c['A']/L; gj = G*c['J']/L
        if truss: k[0, 0] = k[6, 6] = ea; k[0, 6] = k[6, 0] = -ea; return k, T, L
        for i, j, v in ((0, 6, ea), (3, 9, gj)): k[i, i] += v; k[j, j] += v; k[i, j] -= v; k[j, i] -= v
        for I, v1, t1, v2, t2, sg in ((c['I'], 1, 5, 7, 11, 1), (c['Iw'], 2, 4, 8, 10, -1)):
            q = E*I/L**3; ix = [v1, t1, v2, t2]; B = q*np.array([[12, 6*L*sg, -12, 6*L*sg], [6*L*sg, 4*L*L, -6*L*sg, 2*L*L], [-12, -6*L*sg, 12, -6*L*sg], [6*L*sg, 2*L*L, -6*L*sg, 4*L*L]])
            for i in range(4):
                for j in range(4): k[ix[i], ix[j]] += B[i, j]
        return k, T, L
    def solve(s):
        P = np.zeros((len(s.N), 3)); 
        for p, i in s.N.items(): P[i] = p
        nd = 6*len(P); K = np.zeros((nd, nd)); F = np.zeros(nd); keep = []
        for m in s.M:
            k, T, L = s._k(m, P); kg = T.T@k@T; d = [6*m[0]+i for i in range(6)]+[6*m[1]+i for i in range(6)]; K[np.ix_(d, d)] += kg; keep.append((k, T, d))
        for (i, j), k in s.S.items(): K[6*i+j, 6*i+j] += k
        for i, f in s.F.items(): F[6*i:6*i+6] += f
        dz = np.where(np.abs(np.diag(K)) < 1e-9)[0]; K[dz, dz] = 1.0
        if np.linalg.cond(K) > 1e17: raise ValueError('the frame is a mechanism: a support or a joint is missing')
        u = np.linalg.solve(K, F); st = {}; ends = {}
        for m, (k, T, d) in zip(s.M, keep):
            f = k@T@u[d]; c = m[2]
            for e in (f[:6], f[6:]):
                sig = abs(e[0])/c['A'] + (0 if m[5] else abs(e[5])/c['W']+abs(e[4])/c['Ww']); tau = 0 if m[5] else abs(e[3])/c['Wt']
                st[m[4]] = max(st.get(m[4], 0), von_mises(sig, tau)); ends.setdefault(m[4], []).append(e)
        return dict(stress=st, ends=ends, disp=lambda p: u[6*s.n(p):6*s.n(p)+3], react=lambda p: np.array([-s.S.get((s.n(p), j), 0)*u[6*s.n(p)+j] for j in range(6)]))

# ---------------------------------------------------------------- self-test against values worked by hand
def selftest():
    bad = []
    def t(name, got, want, tol=.01):
        if abs(got-want) > tol*max(1e-9, abs(want)): bad.append('%s: got %.5g, expected %.5g' % (name, got, want))
    s = rhs(100, 100, 5, corners=False); t('rhs I', s['I'], 2865833); t('tube W', tube(50)['W'], 12272); t('plate W', plate(100, 10)['W'], 16667)
    t('cantilever', cantilever(1000, 1000, s)[0], 17.446); t('cantilever defl', cantilever(1000, 1000, s)[1], .5539); t('simple beam', simple_beam(1000, 2000, s)[0], 8.723)
    t('shaft', shaft(1e6, 0, 50, 650)[0], 81.49); t('euler', buckling(2000, tube(20), 355)[0], 4070); t('johnson', buckling(100, tube(40), 355)[0], 443000, .02)
    t('bolt M12 8.8 yield', bolt(12)[1], 53952); t('bearing', bearing_life(35, 7, 1000), 2083); t('spring', spring(16, 140, 16)[0], 15.21)
    t('screw eff', lead_screw(10000, 22, 5, .1, 0)[2], .4168, .02); t('cyl push', cylinder(40, 25, 140)[0], 17593); t('cyl pull', cylinder(40, 25, 140)[1], 10721)
    t('hyd motor', hyd_motor(800, 160, 1), 2037); t('pump', pump_power(60, 200, 1), 20); t('tip', tip_angle(1000, 1000), 45); t('tip margin', tip_margin([(100, 0), (50, 1500)], 1000), 4)
    d = drive(1000, 1000, .4, .1, .05, .5); t('drive need', d['need'], 1464, .01); t('sleeve jam', sleeve_slide(5000, 800, 240, .1)[2], .15); t('fn', natural_freq(1), 15.76)
    t('shaker', shaker(2, 400, 15)[1], 5); t('fillet', fillet_weld(10000, 100, 5), 10); t('gear', gear_force(1e5, 100)[0], 2000)
    fr = Frame3D(); fr.chain([(0, 0, 0), (500, 0, 0), (1000, 0, 0)], s, (0, 1, 0), 'c'); fr.fix((0, 0, 0)); fr.load((1000, 0, 0), (0, -1000, 0)); r = fr.solve()
    t('frame stress', r['stress']['c'], 17.446); t('frame defl', -r['disp']((1000, 0, 0))[1], .5539); t('frame reaction', r['react']((0, 0, 0))[1], 1000)
    fr = Frame3D(); H, B, P = 1000., 1000., 1000.   # pinned portal, equal sections, centre load: corner moment P*B/8*3/(2k+3), k=H/B
    fr.chain([(0, 0, 0), (0, H, 0)], s, (1, 0, 0), 'leg'); fr.chain([(0, H, 0), (B/2, H, 0), (B, H, 0)], s, (0, 1, 0), 'beam'); fr.chain([(B, H, 0), (B, 0, 0)], s, (1, 0, 0), 'leg')
    for x in (0, B): fr.fix((x, 0, 0), 'xyzab')
    fr.load((B/2, H, 0), (0, -P, 0)); r = fr.solve(); t('portal corner moment', max(abs(e[5]) for e in r['ends']['leg']), P*B/8*3/5, .02)
    j = judge(lambda mu, F: F*mu, dict(mu=.5, F=10), dict(mu=(.3, .7)), 4); t('judge low', j['low'], 3); bad += [] if j['status'] == 'u' else ['judge status']
    bad += [] if judge(lambda F: F, dict(F=10), dict(F=(9, 11)), 4)['status'] == 'p' and judge(lambda F: F, dict(F=3), dict(F=(2, 5)), 4)['status'] == 'f' else ['judge p/f']
    bad += [] if judge(lambda F: F, dict(F=3), dict(F=(2, 5)), 4, strict=True)['status'] == 'u' and judge(lambda F: F, dict(F=2), dict(F=(1, 3)), 4, strict=True)['status'] == 'f' else ['judge strict']
    print('SELFTEST FAILED\n  '+'\n  '.join(bad) if bad else 'SELFTEST OK'); return not bad
if __name__ == '__main__': raise SystemExit(0 if selftest() else 1)
