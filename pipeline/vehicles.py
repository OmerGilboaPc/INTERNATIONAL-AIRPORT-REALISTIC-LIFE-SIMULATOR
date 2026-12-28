"""Road and apron vehicles plus the moving jet bridge parts. Local axes: forward +z, left +x, wheels on y=0.
Writes vehicles.amb (meshes named <part>|<material>) and vehicles.json (length, width, height, axles, lights)."""
import json, math, os, subprocess
import numpy as np
from geo import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = ROOT + '/public/assets/world'; TMP = ROOT + '/pipeline/out'
META = {}
def interp(t): a = np.array(t, float).T; from scipy.interpolate import PchipInterpolator as PC; return PC(*a)

# ------------------------------------------------------------------------------------------------ passenger cars
CARS = dict(
    sedan=dict(L=4.75, W=.915, ax=(.88, 3.72), r=.335, sill=.21, top=[(0, .60), (.05, .67), (.2, .74), (.5, .80), (1.35, .955), (2.2, 1.0), (3.4, 1.03), (4.0, 1.065), (4.55, 1.06), (4.68, 1.0), (4.75, .86)], gh=(1.28, 2.10, 3.22, 4.10), roof=1.45, rw=.60),
    hatch=dict(L=4.25, W=.895, ax=(.83, 3.42), r=.325, sill=.21, top=[(0, .60), (.05, .68), (.2, .77), (.5, .84), (1.15, .98), (2.2, 1.02), (3.4, 1.05), (4.0, 1.08), (4.2, 1.02), (4.25, .88)], gh=(1.08, 1.88, 3.45, 4.14), roof=1.49, rw=.62),
    suv=dict(L=4.72, W=.95, ax=(.90, 3.72), r=.375, sill=.29, top=[(0, .74), (.05, .84), (.2, .95), (.5, 1.02), (1.3, 1.12), (2.2, 1.16), (3.4, 1.18), (4.4, 1.2), (4.66, 1.14), (4.72, .96)], gh=(1.22, 1.98, 4.00, 4.60), roof=1.70, rw=.68),
    van=dict(L=5.15, W=.985, ax=(.92, 4.10), r=.35, sill=.25, top=[(0, .72), (.05, .82), (.2, .92), (.45, 1.0), (.95, 1.13), (2.0, 1.17), (4.2, 1.18), (5.05, 1.18), (5.12, 1.1), (5.15, .95)], gh=(.80, 1.75, 4.80, 5.08), roof=1.94, rw=.80))
def car(g, name, T, hi):
    L, W = T['L'], T['W']; H = interp(T['top']); n = 2.6; af, ar = .62, .50; Ra = T['r'] + .055
    def wid(s): f = np.clip(1 - s / af, 0, 1); r = np.clip(1 - (L - s) / ar, 0, 1); return W * (1 - f ** n) ** (1 / n) * (1 - r ** 3.2) ** (1 / 3.2)
    def low(s):
        b = T['sill'] + .10 * np.clip(1 - s / .5, 0, 1) ** 2 + .16 * np.clip(1 - (L - s) / .6, 0, 1) ** 2
        for a in T['ax']: d = np.abs(s - a); b = np.where(d < Ra, np.maximum(b, T['r'] + np.sqrt(np.maximum(Ra ** 2 - d ** 2, 0))), b)
        return b
    def X(s, y):      # half width of the side at height y
        m = .60; h = H(s); lo = np.clip((m - y) / .5, 0, 1); up = np.clip((y - m) / np.maximum(h - m, .1), 0, 1); return wid(s) * (1 - .055 * lo ** 2 - .035 * up ** 2 - .012 * np.exp(-((y - (m + .16)) / .03) ** 2))
    ns = 16 if hi else 6; q = (1 - np.cos(np.linspace(0, math.pi / 2, 12 if hi else 5))); st = [af * q, L - ar * q]
    for a in T['ax']: st.append(a + Ra * np.sin(np.linspace(-math.pi / 2, math.pi / 2, 17 if hi else 7))); st.append(np.array([a - Ra - .001, a + Ra + .001]))
    st.append(np.linspace(af, L - ar, ns)); ss = np.unique(np.round(np.clip(np.concatenate(st), 0, L), 4)); nb = 9 if hi else 3; nc = 5 if hi else 2; rc = .085
    rows = []
    for s in ss:
        w, h, b = float(wid(s)), float(H(s)), float(low(s)); rr = min(rc, w * .5, (h - b) * .5); ys = np.linspace(b, h - rr, nb); p = [(float(X(s, y)), y) for y in ys]; x1 = p[-1][0]
        p += [(x1 - rr * (1 - math.cos(t)), h - rr + rr * math.sin(t)) for t in np.linspace(0, math.pi / 2, nc + 1)[1:]]; xe = p[-1][0]; cr = .035 * min(1, w / W); p += [(xe * (1 - k), h + cr * (1 - (1 - k) ** 2)) for k in ((.35, .7, 1) if hi else (1,))]; rows.append([(x, y, L / 2 - s) for x, y in p])
    P = np.array(rows); g.zone = name
    for sd in (1, -1): Q = P.copy(); Q[..., 0] *= sd; g.grid('carpaint', Q, flip=sd < 0)
    # underside, arch liners
    U = np.array([[(sd * max(0, float(wid(s)) - .03), T['sill'] + .02 if abs(s - .4) > .39 else float(low(s)), L / 2 - s) for sd in (1, -1)] for s in np.linspace(.03, L - .05, 6)]); g.grid('plastic_black', U, flip=True)
    for a in T['ax']:
        for sd in (1, -1): t = np.linspace(0, math.pi, 13 if hi else 6); g.grid('plastic_black', np.array([[(sd * x, T['r'] + math.sin(q) * Ra * .995, L / 2 - a + math.cos(q) * Ra * .995) for x in (W - .02, W - .32)] for q in t]), flip=sd > 0); g.box('plastic_black', *sorted((sd * (W - .33), sd * (W - .32)))[:1], T['sill'], L / 2 - a - Ra, sorted((sd * (W - .33), sd * (W - .32)))[1], T['r'] + Ra, L / 2 - a + Ra, faces='xX')
    # glasshouse
    a, b, c, d = T['gh']; R, rw = T['roof'], T['rw']; bw = lambda s: float(X(s, H(s) - .07)) - .025; m = 7 if hi else 3
    def side(s):      # roof line height and half width at station s
        if s <= b: k = (s - a) / (b - a); k = max(0, k); return float(H(s)) - .01 + (R - .03 - H(s)) * (k ** .92), k
        if s >= c: k = (d - s) / (d - c); k = max(0, k); return float(H(s)) - .01 + (R - .045 - H(s)) * (k ** .8), k
        k = (s - b) / (c - b); return R - .03 - .015 * k + .03 * math.sin(k * math.pi), 1
    S = np.unique(np.round(np.concatenate([np.linspace(a, b, 8 if hi else 3), np.linspace(b, c, 8 if hi else 3), np.linspace(c, d, 8 if hi else 3)]), 4)); G = []
    for s in S:
        y1, k = side(s); y0 = float(H(s)) - .03; x0 = bw(s); x1 = x0 + (rw - x0) * min(1, (y1 - y0) / (R - y0)); r = min(.09, (y1 - y0) * .4); row = [(x0 + (x1 - x0) * t + .02 * math.sin(t * math.pi), y0 + (y1 - r - y0) * t) for t in np.linspace(0, 1, m)]; e = row[-1]; row += [(e[0] - (.12) * (1 - math.cos(q)), e[1] + r * math.sin(q)) for q in np.linspace(0, math.pi / 2, 4 if hi else 2)[1:]]; e = row[-1]; row += [(e[0] * (1 - t), e[1] + .03 * (1 - (1 - t) ** 2)) for t in (.5, 1)]; G.append([(x, y, L / 2 - s) for x, y in row])
    G = np.array(G); iR = [i for i, s in enumerate(S) if b - 1e-3 <= s <= c + 1e-3]
    for sd in (1, -1):
        Q = G.copy(); Q[..., 0] *= sd; g.grid('car_glass', Q, flip=sd < 0); o = Q[iR[0]:iR[-1] + 1, m - 1:].copy(); o[..., 1] += .008; o[..., 0] *= 1.006; g.grid('carpaint', o, flip=sd < 0)
        # pillars
        for s0, s1, wd in ((a, b, .055), (c, d, .10)): I = [i for i, s in enumerate(S) if s0 - 1e-3 <= s <= s1 + 1e-3]; band = np.array([[Q[i, m - 1] * V(1.008, 1, 1) + V(0, .004, 0), Q[i, m - 1] + V(sd * .012, -wd * (1.3 if s0 == c else .7), 0) + V(sd * wd * .30, 0, 0)] for i in I]); g.grid('carpaint', band, flip=sd < 0, two=True)
        mid = (b + c) / 2 - .05; ps = [mid] + ([c - .1] if name.startswith(('suv', 'van')) else [])
        for pm in ps: yb, yt = float(H(pm)) - .03, R - .12; g.grid('plastic_black', np.array([[(sd * (bw(pm) + (rw - bw(pm)) * t + .02 * math.sin(t * math.pi) + .006), yb + (yt - yb) * t, L / 2 - pm + z) for t in np.linspace(0, .97, 5)] for z in (.045, -.045)]), flip=sd < 0, two=True)
        # mirrors, handles, door seams
        z = L / 2 - (a + .42 * (b - a)) - .12; x = bw(a + .5) + .02; y = float(H(a + .5)) + .04
        if hi:
            with g.at(sd * (x + .11), y, z, -sd * .15): g.rbox('carpaint', -.10, -.01, -.06, .10, .13, .07, .035); g.quad('chrome', (.085, .015, -.0605), (-.17, 0, 0), (0, .095, 0))
            for dz in ((b + .55, b + .62 + (c - b) * .5) if name[0] != 'v' else (b + .2,)): sy = float(H(dz)) - .16; xx = float(X(dz, sy)); g.rbox('carpaint', sd * xx - .012, sy - .012, L / 2 - dz - .09, sd * xx + .018, sy + .014, L / 2 - dz + .09, .008)
            for dz in (a + .36, mid, c + .12 if name[0] != 'v' else mid + 1): yy = np.linspace(max(T['sill'] + .1, float(low(dz)) + .02), float(H(dz)) - .05, 7); g.grid('plastic_black', np.array([[(sd * (float(X(dz, y)) + .0015), y, L / 2 - dz + z) for y in yy] for z in (.004, -.004)]), flip=sd < 0)
    # front and rear faces: patches placed by solving for the station where the side reaches x
    def face(mat, x0, x1, y0, y1, rear=False, o=.006, nx=9, ny=3, skew=0, one=False):
        for sd in ((1,) if one else (1, -1)):
            xs = np.linspace(x0, x1, nx if hi else 4); R_ = []
            for x in xs:
                r = []
                for k in np.linspace(0, 1, ny): y = y0 + (y1 - y0) * k + skew * (abs(x) - abs(x0)); lo, hi_ = (0, .8); 
                for k in np.linspace(0, 1, ny):
                    y = y0 + (y1 - y0) * k + skew * (abs(x) - abs(x0)); lo, up = 0.0, .75
                    for _ in range(24): md = (lo + up) / 2; v = float(X(L - md if rear else md, y)); lo, up = (md, up) if v < abs(x) else (lo, md)
                    r.append((sd * x, y, (-L / 2 + lo - o) if rear else (L / 2 - lo + o)))
                R_.append(r)
            g.grid(mat, np.array(R_), flip=(sd > 0) == rear)
    t = T['top'][1][1]; u = t - .02
    face('car_head', W * .52, W * .95, u - .13, u - .03, skew=.03, o=.010); face('gloss_black', W * .48, W * .97, u - .15, u - .01, skew=.03, o=.006); face('gloss_black', -W * .42, W * .42, u - .20, u - .06, one=True, o=.006); face('plastic_black', -W * .70, W * .70, T['sill'] + .13, T['sill'] + .25, one=True); face('chrome', -.06, .06, u - .165, u - .09, one=True, o=.014)
    r = float(H(L - .08)); face('car_tail', W * .50, W * .96, r - .20, r - .08, True, o=.010); face('gloss_black', -W * .5, W * .5, r - .17, r - .11, True, one=True); face('plastic_black', -W * .8, W * .8, T['sill'] + .18, T['sill'] + .30, True, one=True); face('plate', -.26, .26, r - .36, r - .25, True, one=True, o=.012); face('plate', -.26, .26, T['sill'] + .27, T['sill'] + .38, one=True, o=.014)
    META[name] = dict(L=L, W=W, H=R, ax=[[L / 2 - T['ax'][0], W - .11, 1], [L / 2 - T['ax'][1], W - .11, 0]], r=T['r'], w='wh_car')

def wheels(g):
    for nm, rub, n in (('wh_car', .20, 28), ('wh_car_far', .20, 12), ('wh_truck', .27, 24)):
        g.zone = nm; tr = nm == 'wh_truck'; h = rub / 2
        with g.at(rz=-math.pi / 2):       # axis along +x; outer side +x
            ri = .72 if not tr else .62
            g.lathe('rubber', [(ri, -h), (.93, -h), (.985, -h * .8), (1, -h * .5), (1, h * .5), (.985, h * .8), (.93, h), (ri, h * .95)], n)
            if nm.endswith('far'): g.lathe('aluminium', [(0, h * .4), (ri, h * .7)], n); continue
            g.lathe('aluminium', [(ri + .01, h * .95), (ri - .05, h * .85), (ri - .07, h * .1)], n); g.lathe('metal_black', [(0, -h * .3), (ri - .02, -h * .3)], n)
        if tr:
            with g.at(rz=-math.pi / 2): g.lathe('metal_white', [(0, h * .55), (.24, h * .55), (.30, h * .2), (ri - .05, h * .1)], n)
            [g.rod('steel', (h * .2, math.cos(a) * .4, math.sin(a) * .4), (h * .6, math.cos(a) * .4, math.sin(a) * .4), .035, 6) for a in np.arange(10) * math.pi / 5]
        else:
            for k in range(5):
                a = k * 2 * math.pi / 5
                for q in (-.13, .13): c, s = math.cos(a + q), math.sin(a + q); g.rod('aluminium', (h * .62, math.cos(a) * .10, math.sin(a) * .10), (h * .55, c * (ri - .03), s * (ri - .03)), .042, 6)
            with g.at(rz=-math.pi / 2): g.lathe('aluminium', [(.17, h * .3), (.17, h * .72), (.10, h * .8), (0, h * .8)], 16)

def lamps(g, zf, zb, x, y, yb=None):
    for s in (1, -1): g.rbox('car_head', s * x - .13, y - .07, zf - .02, s * x + .13, y + .07, zf + .012, .01); g.rbox('car_tail', s * x - .09, (yb or y) - .10, zb - .012, s * x + .09, (yb or y) + .10, zb + .02, .01)
def beacon(g, x, y, z): g.cyl('emit_amber', x, y, z, .065, y + .12, 12); g.cyl('metal_black', x, y - .03, z, .08, y, 12)
def cab(g, z0, z1, w, y0, y1, slope=.35, mat='carpaint'):
    """Forward control truck cab with raked windscreen. z1 is the front."""
    ym = y0 + (y1 - y0) * .44; pr = [(z0, y0), (z1, y0), (z1 + .02, ym), (z1 - slope * .5, y1 - .10), (z1 - slope * .5 - .12, y1), (z0, y1)]; g.extrude(mat, pr, -w, w, crease=20)
    a, b = V(0, ym + .06, z1 + .02 - slope * .02), V(0, y1 - .14, z1 - slope * .5 + .02); g.quad('car_glass', (-w + .08, a[1], a[2] + .015), (2 * w - .16, 0, 0), b - a); [g.quad('car_glass', (s * (w + .004), ym + .06, z1 - .22 if s > 0 else z0 + .28), (0, 0, (z0 + .28 - z1 + .22) * s), (0, y1 - ym - .22, 0)) for s in (1, -1)]
    g.rbox('plastic_black', -w * .7, y0 + .12, z1 - .02, w * .7, y0 + .42, z1 + .03, .01); [g.rbox('plastic_black', s * w - .02 + (0 if s > 0 else -.14), ym + .1, z1 - .1, s * w + .02 + (.14 if s > 0 else 0), ym + .52, z1 - .02, .02) for s in (1, -1)]; [g.quad('plastic_black', (s * (w + .003), y0 + .1, z1 - .16 if s > 0 else z0 + .2), (0, 0, (z0 + .2 - z1 + .16) * s), (0, .012, 0)) for s in (1, -1)]
def chassis(g, z0, z1, w, y=.62): [g.box('metal_black', s * w * .42 - .06, y - .18, z0, s * w * .42 + .06, y, z1) for s in (1, -1)]; g.box('metal_black', -w * .42, y - .14, z0, w * .42, y - .06, z1, faces='yYzZ')
def seat(g, x, y, z): g.rbox('leather_black', x - .22, y, z - .22, x + .22, y + .12, z + .22, .04); g.rbox('leather_black', x - .21, y + .1, z - .26, x + .21, y + .58, z - .16, .04)

def trucks(g):
    # city bus / coach
    for nm, L, H, col in (('bus', 11.9, 3.05, 0), ('coach', 12.6, 3.55, 1)):
        g.zone = nm; W = 1.27; z0, z1 = -L / 2, L / 2; yf = .34; bl = 1.12 if not col else 1.55
        g.rbox('carpaint', -W, yf, z0, W, bl, z1, .09); g.rbox('carpaint', -W, H - .36, z0, W, H, z1, .12); g.rbox('car_glass', -W + .012, bl - .05, z0 + .02, W - .012, H - .3, z1 - .012, .05); g.rbox('metal_white', -W + .2, H - .02, z0 + 1.0, W - .2, H + .22, z0 + 4.2, .05)
        for s in (1, -1): [g.rbox('plastic_black', s * (W - .004) - .01, bl, z - .04, s * (W - .004) + .01, H - .34, z + .04, .004) for z in np.arange(z0 + 1.4, z1 - .8, 1.45)]
        for z in ((z1 - 1.35, .2, -1.6) if not col else (z1 - 1.2,)): [g.rbox('gloss_black', -W - .012, yf + .06, z - .60, -W + .03, H - .42, z + .60, .02), [g.rbox('metal_black', -W - .02, yf + .06, z + q - .02, -W + .02, H - .42, z + q + .02, .005) for q in (-.6, 0, .6)]]
        g.quad('screen_bus', (W * .72, H - .30, z1 + .006), (-W * 1.44, 0, 0), (0, .24, 0), uvo=None) if False else g.quad01('emit_amber', (-W * .55, H - .25, z1 + .006), (W * 1.1, 0, 0), (0, .12, 0)); lamps(g, z1, z0, .95, .72, 1.0)
        for s in (1, -1): g.rbox('plastic_black', s * (W + .16) - .1, H - 1.35, z1 + .05, s * (W + .16) + .1, H - .75, z1 + .16, .03); g.rod('metal_black', (s * W, H - .5, z1 - .1), (s * (W + .16), H - .7, z1 + .1), .02, 6)
        ax = [z1 - 2.65, z0 + 3.1] if not col else [z1 - 2.7, z0 + 3.4]
        for z in ax: [g.rbox('plastic_black', s * W - .004 - (.3 if s > 0 else 0), yf - .02, z - .62, s * W + .004 + (0 if s > 0 else .3), 1.08, z + .62, .1) for s in (1, -1)]
        META[nm] = dict(L=L, W=W, H=H + .2, ax=[[ax[0], W - .12, 1], [ax[1], W - .12, 0]], r=.49, w='wh_truck')
    # apron passenger bus: wide, low, doors both sides
    g.zone = 'apronbus'; L = 13.6; W = 1.5; H = 3.0; z0, z1 = -L / 2, L / 2
    g.rbox('carpaint', -W, .28, z0, W, 1.0, z1, .1); g.rbox('carpaint', -W, H - .42, z0, W, H, z1, .12); g.rbox('car_glass', -W + .012, .95, z0 + .02, W - .012, H - .38, z1 - .012, .06); g.rbox('metal_white', -W + .3, H - .02, -3, W - .3, H + .25, 1.5, .06)
    for s in (1, -1):
        for z in (z1 - 3.4, .1, z0 + 3.0): g.rbox('gloss_black', s * W - .02, .30, z - .85, s * W + .02, H - .46, z + .85, .01); [g.rbox('metal_black', s * W - .03, .30, z + q - .025, s * W + .03, H - .46, z + q + .025, .006) for q in (-.85, 0, .85)]
    lamps(g, z1, z0, 1.15, .66, .8); beacon(g, 0, H + .27, -1); META['apronbus'] = dict(L=L, W=W, H=H + .4, ax=[[z1 - 1.5, W - .15, 1], [z0 + 1.35, W - .15, 0]], r=.46, w='wh_truck')
    # box truck (deliveries)
    g.zone = 'boxtruck'; L = 7.6; z0, z1 = -3.8, 3.8; chassis(g, z0, z1 - .5, 1.1); cab(g, z1 - 1.75, z1, 1.08, .42, 2.55); g.rbox('metal_white', -1.2, .82, z0, 1.2, 3.25, z1 - 1.9, .04); [g.rbox('steel', s * 1.2 - .012, .82, z0 + q, s * 1.2 + .012, 3.2, z0 + q + .05, .004) for s in (1, -1) for q in np.arange(.1, 5.8, .95)]; g.rbox('steel_dark', -1.12, .45, z0 - .06, 1.12, .60, z0 + .04, .01); lamps(g, z1, z0, .85, .62, .72); META['boxtruck'] = dict(L=L, W=1.2, H=3.25, ax=[[z1 - .95, .96, 1], [z0 + 1.5, .96, 0]], r=.44, w='wh_truck')
    # baggage tractor
    g.zone = 'tug'; g.rbox('carpaint', -.68, .30, -1.45, .68, .86, 1.45, .06); g.rbox('carpaint', -.62, .84, .52, .62, 1.10, 1.40, .07); g.rbox('metal_black', -.70, .24, -1.52, .70, .40, 1.55, .03); g.rbox('carpaint', -.62, .84, -1.42, .62, .98, -.62, .04); seat(g, .30, .86, -.28); seat(g, -.30, .86, -.28); [g.rod('metal_black', (s * .60, .95, z), (s * .56, 2.02, z * .92), .028, 8) for s in (1, -1) for z in (.62, -.72)]; g.rbox('carpaint', -.66, 2.0, -.95, .66, 2.07, .82, .03); g.quad('glass', (-.58, 1.12, .625), (1.16, 0, 0), (0, .85, -.05)); g.tube('metal_black', [(.30 + math.cos(a) * .17, 1.30 + math.sin(a) * .13, .18 + math.sin(a) * .10) for a in np.linspace(0, 2 * math.pi, 15)[:-1]], .016, 6, closed=True); g.rod('metal_black', (.30, 1.30, .18), (.30, 1.05, .42), .02, 6); g.rod('steel', (0, .42, -1.5), (0, .42, -1.72), .04, 8); lamps(g, 1.46, -1.45, .5, .62); beacon(g, 0, 2.09, 0); META['tug'] = dict(L=3.0, W=.7, H=2.2, ax=[[.95, .60, 1], [-.92, .60, 0]], r=.30, w='wh_truck', seat=[.30, .98, -.28])
    # baggage dolly with canopy
    g.zone = 'dolly'; g.rbox('steel_dark', -.78, .42, -1.45, .78, .52, 1.45, .02); [g.rod('steel', (s * .74, .5, z), (s * .74, 1.82, z), .025, 8) for s in (1, -1) for z in (-1.4, 0, 1.4)]; g.rbox('carpaint', -.82, 1.80, -1.5, .82, 1.86, 1.5, .02); [g.rbox('carpaint', -.80, .5, z - .015, .80, 1.8, z + .015, .008) for z in (-1.43, 1.43)]; g.rod('steel_dark', (0, .44, 1.45), (0, .40, 2.05), .035, 8); [g.box('mark_yellow', s * .785 - .003, .43, -1.4, s * .785 + .003, .51, 1.4, faces='xX') for s in (1, -1)]; META['dolly'] = dict(L=3.0, W=.8, H=1.9, ax=[[1.0, .62, 1], [-1.0, .62, 0]], r=.21, w='wh_truck', deck=.52)
    # belt loader: chassis and separate boom (pivot at its rear end)
    g.zone = 'beltloader'; g.rbox('carpaint', -1.0, .35, -3.4, 1.0, .82, 2.6, .05); g.rbox('metal_black', -1.02, .28, -3.45, 1.02, .42, 2.65, .02); g.rbox('carpaint', .30, .80, 1.1, .98, 1.15, 2.5, .05); seat(g, .64, .84, .75); g.rod('metal_black', (.64, 1.1, 1.25), (.64, 1.36, 1.10), .02, 6); g.tube('metal_black', [(.64 + math.cos(a) * .17, 1.38 + math.sin(a) * .1, 1.08 + math.sin(a) * .1) for a in np.linspace(0, 2 * math.pi, 13)[:-1]], .016, 6, closed=True); lamps(g, 2.61, -3.4, .8, .62); beacon(g, .85, 1.17, 1.4); META['beltloader'] = dict(L=6.1, W=1.0, H=1.4, ax=[[1.7, .88, 1], [-2.4, .88, 0]], r=.33, w='wh_truck', pivot=[-.32, .95, -3.2], boom=7.4, seat=[.64, .96, .75])
    g.zone = 'boom'; BL = 7.4; [g.rbox('carpaint', s * .42 - .04, -.12, 0, s * .42 + .04, .12, BL, .02) for s in (1, -1)]; g.quad('belt', (-.38, .09, BL), (.76, 0, 0), (0, 0, -BL)); g.quad('metal_black', (-.38, -.08, 0), (.76, 0, 0), (0, 0, BL)); [g.rod('steel', (-.4, 0, z), (.4, 0, z), .09, 12) for z in (.02, BL - .02)]; g.rbox('rubber', -.46, -.1, BL, .46, .12, BL + .1, .03); [g.rod('paint_yellow', (.46, .1, z), (.46, 1.0, z), .018, 6) for z in np.arange(.4, BL, 1.3)]; g.rod('paint_yellow', (.46, 1.0, .4), (.46, 1.0, BL - .5), .02, 6)
    # fuel truck
    g.zone = 'fueltruck'; z0, z1 = -5.0, 5.0; chassis(g, z0, z1 - .4, 1.15, .80); cab(g, z1 - 1.9, z1, 1.18, .5, 2.75)
    prof = [(-.0, 0)] ; E = [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)[:-1]]; sup = lambda c: math.copysign(abs(c) ** .72, c)
    G = np.array([[(1.18 * k * sup(c), 1.95 + .92 * k * sup(s), z) for c, s in E + E[:1]] for z, k in ((z0 + .1, .0), (z0 + .1, .82), (z0 + .16, .93), (z0 + .32, 1), (z1 - 2.25, 1), (z1 - 2.1, .93), (z1 - 2.04, .82), (z1 - 2.04, 0))]); g.grid('metal_white', G[1:7], closed_v=True, flip=True); g.poly('metal_white', G[1][:-1], (0, 0, -1)); g.poly('metal_white', G[6][:-1], (0, 0, 1))
    g.box('paint_red', -1.0, 2.84, z0 + .5, 1.0, 2.9, z1 - 2.5); [g.rod('steel', (s * .95, 2.88, z), (s * .95, 3.35, z), .02, 6) for s in (1, -1) for z in np.linspace(z0 + .5, z1 - 2.6, 6)]; [g.rod('steel', (s * .95, 3.35, z0 + .5), (s * .95, 3.35, z1 - 2.6), .02, 6) for s in (1, -1)]; [g.rbox('steel_dark', s * 1.2 - .06, .6, -1.0, s * 1.2 + .06, 1.3, 1.2, .03) for s in (1, -1)]; [g.box('mark_red', s * 1.183 - .002, 1.75, z0 + .4, s * 1.183 + .002, 2.05, z1 - 2.3, faces='xX') for s in (1, -1)]
    with g.at(1.05, 1.0, z0 + 1.2, 0, 0, math.pi / 2): g.lathe('rubber', [(.18, -.22), (.42, -.22), (.42, .22), (.18, .22)], 20)
    lamps(g, z1, z0 + .02, .92, .75, .9); beacon(g, 0, 2.78, z1 - 1.0); META['fueltruck'] = dict(L=10, W=1.2, H=3.0, ax=[[z1 - 1.3, 1.02, 1], [z0 + 2.3, 1.02, 0], [z0 + 1.15, 1.02, 0]], r=.5, w='wh_truck')
    # catering truck: chassis and lifting body
    g.zone = 'catering'; z0, z1 = -4.2, 4.2; chassis(g, z0, z1 - .4, 1.15, .80); cab(g, z1 - 1.75, z1, 1.18, .5, 2.55); lamps(g, z1, z0, .92, .75, .8); beacon(g, 0, 2.58, z1 - .9); [g.rbox('steel_dark', s * 1.2 - .05, .45, -1.5, s * 1.2 + .05, .95, .8, .02) for s in (1, -1)]; META['catering'] = dict(L=8.4, W=1.2, H=3.6, ax=[[z1 - 1.05, 1.0, 1], [z0 + 1.8, 1.0, 0]], r=.48, w='wh_truck', box=[0, .95, -.95], reach=5.35)
    g.zone = 'caterbox'; g.rbox('carpaint', -1.22, 0, -3.2, 1.22, 2.35, 2.55, .05); g.rbox('steel_dark', -1.2, -.10, 2.5, 1.2, .02, 5.3, .02); [g.rod('paint_yellow', (s * 1.15, 0, z), (s * 1.15, 1.05, z), .022, 6) for s in (1, -1) for z in (2.7, 3.5, 4.3, 5.2)]; [g.rod('paint_yellow', (s * 1.15, y, 2.7), (s * 1.15, y, 5.2), .02, 6) for s in (1, -1) for y in (.55, 1.05)]; g.rbox('gloss_black', -.75, .02, 2.54, .75, 2.05, 2.57, .01); g.rbox('rubber', -1.2, -.1, 5.28, 1.2, .1, 5.4, .03)
    g.zone = 'scissor'; [g.rbox('steel_dark', s * .7 - .04, -.05, -.5, s * .7 + .04, .05, .5, .02) for s in (1, -1)]        # one arm, unit length along z
    # aircraft tractor and tow bar
    g.zone = 'pushback'; g.rbox('carpaint', -1.35, .38, -3.4, 1.35, 1.30, 3.4, .10); g.rbox('metal_black', -1.38, .28, -3.5, 1.38, .50, 3.5, .04); g.rbox('metal_black', -1.0, 1.28, -3.0, 1.0, 1.36, .6, .02)
    pr = [(1.1, 1.25), (3.1, 1.25), (2.75, 2.15), (1.2, 2.15)]; g.extrude('car_glass', pr, -1.12, 1.12, crease=20); g.rbox('carpaint', -1.18, 2.12, 1.1, 1.18, 2.22, 2.85, .04); [g.rod('carpaint', (s * 1.14, 1.28, a), (s * 1.14, 2.14, b), .05, 6) for s in (1, -1) for a, b in ((1.1, 1.2), (3.12, 2.77))]; lamps(g, 3.41, -3.4, 1.05, .85); beacon(g, .8, 2.24, 1.6); beacon(g, -.8, 2.24, 1.6); [g.box('mark_black', s * 1.352 - .002, .75, z, s * 1.352 + .002, .95, z + .3, faces='xX') for s in (1, -1) for z in np.arange(-3.1, 3, .6)]; META['pushback'] = dict(L=7.0, W=1.38, H=2.4, ax=[[2.1, 1.12, 1], [-2.1, 1.12, 0]], r=.52, w='wh_truck')
    g.zone = 'towbar'; g.rod('paint_yellow', (0, .42, 0), (0, .42, 4.2), .06, 10); [g.rbox('metal_black', s * .2 - .06, .3, 4.1, s * .2 + .06, .54, 4.5, .02) for s in (1, -1)]; g.rbox('paint_red', -.3, .36, 3.9, .3, .48, 4.15, .02); [g.rod('metal_black', (s * .3, .18, 1.6), (s * .3 + s * .08, .18, 1.6), .18, 14) for s in (1, -1)]; g.rod('steel', (-.38, .18, 1.6), (.38, .18, 1.6), .03, 6)
    # passenger stairs, ground power unit, cargo loader, container
    g.zone = 'stairs'; g.rbox('carpaint', -1.0, .35, -3.2, 1.0, .85, 2.4, .06); g.rbox('metal_black', -1.02, .28, -3.25, 1.02, .42, 2.45, .02); y1 = 3.32; n = 18
    for k in range(n): t = k / n; g.rbox('aluminium', -.75, .55 + t * (y1 - .55), -3.0 + t * 4.6, .75, .60 + t * (y1 - .55), -2.70 + t * 4.6, .008)
    g.rbox('aluminium', -.95, y1 - .06, 1.55, .95, y1, 3.4, .01); [g.poly('metal_white', [(s * .8, .45, -3.05), (s * .8, y1 - .1, 1.6), (s * .8, y1 + .95, 1.6), (s * .8, 1.45, -3.05)], (s * f, 0, 0)) for s in (1, -1) for f in (1, -1)]; [g.poly('glass_rail', [(s * .95, y1, 1.6), (s * .95, y1, 3.3), (s * .95, y1 + 1.05, 3.3), (s * .95, y1 + 1.05, 1.6)], (s * f, 0, 0)) for s in (1, -1) for f in (1, -1)]; [g.rod('steel', (s * .8, 1.45, -3.05), (s * .95, y1 + 1.0, 1.6), .03, 8) for s in (1, -1)]; [g.rod('steel', (s * .7, .8, z), (s * .7, y1 - .1, z * 1), .06, 8) for s in (1, -1) for z in (1.7, 2.3)]; lamps(g, 2.41, -3.2, .8, .62); META['stairs'] = dict(L=6.6, W=1.02, H=4.4, ax=[[1.5, .88, 1], [-2.2, .88, 0]], r=.33, w='wh_truck')
    g.zone = 'gpu'; g.rbox('carpaint', -.72, .45, -1.2, .72, 1.45, 1.2, .06); g.rbox('metal_black', -.75, .36, -1.25, .75, .48, 1.25, .02); g.rbox('louvre', -.5, .7, 1.19, .5, 1.25, 1.215, .005); g.rod('steel_dark', (0, .42, 1.2), (0, .3, 2.0), .035, 8); g.rbox('screen_app', .722, 1.0, -.3, .726, 1.25, .2, .001) if False else None; META['gpu'] = dict(L=2.5, W=.75, H=1.5, ax=[[.8, .62, 1], [-.8, .62, 0]], r=.25, w='wh_truck')
    g.zone = 'loader'; g.rbox('carpaint', -1.75, .35, -4.2, 1.75, .78, 4.2, .05); g.rbox('metal_black', -1.78, .28, -4.25, 1.78, .42, 4.25, .02); g.rbox('carpaint', 1.2, .78, 1.6, 1.75, 1.2, 2.9, .04); [g.rod('paint_yellow', (1.7, .78, z), (1.7, 1.85, z), .025, 6) for z in (3.1, 4.1)]; lamps(g, 4.21, -4.2, 1.5, .6); beacon(g, 1.5, 1.24, 2.0); META['loader'] = dict(L=8.4, W=1.78, H=2, ax=[[2.9, 1.55, 1], [-2.9, 1.55, 0]], r=.36, w='wh_truck')
    g.zone = 'loaderdeck'; g.rbox('steel_dark', -1.7, -.16, -3.4, 1.7, 0, 3.4, .02); [g.rod('steel', (-1.5, .02, z), (1.5, .02, z), .035, 8) for z in np.arange(-3.2, 3.3, .32)]; [g.rbox('paint_yellow', s * 1.66 - .04, 0, -3.4, s * 1.66 + .04, .12, 3.4, .01) for s in (1, -1)]
    g.zone = 'uld'; g.extrude('aluminium', [(-.76, 0), (.76, 0), (.76, 1.6), (-.76, 1.6)], -.78, .78, crease=20); g.extrude('aluminium', [(-.76, .5), (.76, .5), (.76, 1.6), (-.76, 1.6)], .78, 1.18, crease=20); g.rbox('carpaint', -.70, .15, .755, .72, 1.5, .775, .004); [g.rbox('steel', x - .02, .02, .76, x + .02, 1.58, .785, .004) for x in (-.76, 0, .76)]; g.rbox('steel_dark', -.80, -.05, -.78, .80, .02, .78, .01)
    g.zone = 'ulddolly'; g.rbox('steel_dark', -.95, .38, -1.6, .95, .50, 1.6, .02); [g.rod('steel', (-.9, .52, z), (.9, .52, z), .03, 8) for z in np.arange(-1.5, 1.6, .3)]; g.rod('steel_dark', (0, .42, 1.6), (0, .38, 2.2), .035, 8); META['ulddolly'] = dict(L=3.3, W=.95, H=.6, ax=[[1.1, .75, 1], [-1.1, .75, 0]], r=.21, w='wh_truck', deck=.55)
    # fire engine
    g.zone = 'fire'; z0, z1 = -5.2, 5.2; chassis(g, z0, z1 - .4, 1.3, .9); cab(g, z1 - 2.6, z1, 1.45, .6, 3.1); g.rbox('carpaint', -1.48, .8, z0, 1.48, 3.0, z1 - 2.75, .08); [g.rbox('aluminium', s * 1.48 - .012, 1.05, z, s * 1.48 + .012, 2.5, z + 1.25, .006) for s in (1, -1) for z in np.arange(z0 + .5, z1 - 4.2, 1.4)]; g.rod('metal_white', (0, 3.45, z1 - 1.0), (0, 3.6, z1 + .5), .09, 10); g.rbox('paint_red', -.3, 3.05, z1 - 1.4, .3, 3.55, z1 - .8, .05); [g.box('mark_white', s * 1.484 - .002, .85, z0 + .1, s * 1.484 + .002, 1.0, z1 - 2.8, faces='xX') for s in (1, -1)]; lamps(g, z1, z0, 1.15, .95, 1.1); [g.rbox('emit_blue', s * 1.0 - .3, 3.1, z1 - .9, s * 1.0 + .3, 3.25, z1 - .6, .03) for s in (1, -1)];
    zr = z0 - .012       # rear: shutter, chevrons, steps and handrails; roof ladder, hose reels, wheel arches
    g.rbox('aluminium', -1.0, 1.35, zr - .012, 1.0, 2.62, z0 + .02, .01); [g.box('steel_dark', -.97, y, zr - .018, .97, y + .012, zr - .011, faces='yYz') for y in np.arange(1.45, 2.6, .12)]; g.rbox('metal_black', -.98, 1.38, zr - .04, .98, 1.44, zr, .008)
    for s in (1, -1):
        for k in range(9):       # yellow stripes over the red panel, leaning away from the centre
            y = .86 + k * .24; q = [(s * 1.44, y), (s * 1.44, min(2.96, y + .12)), (s * 1.03, min(2.96, y + .36)), (s * 1.03, min(2.96, y + .24))]
            if q[3][1] < 2.94: g.poly('mark_yellow', [(a, b, zr + .006) for a, b in q], (0, 0, -1))
        g.rod('chrome', (s * 1.22, 1.1, zr - .07), (s * 1.22, 2.7, zr - .07), .018, 8); g.rbox('metal_black', s * .95 - .35, .52, z0 - .3, s * .95 + .35, .58, z0 + .05, .01)
        for z in (z1 - 1.5, 0, z0 + 1.5):       # dark wheel wells with a rubber lip
            t = np.linspace(0, math.pi, 22); X = s * 1.506; g.poly('plastic_black', [(X, .60, z - .80)] + [(X, .64 + .78 * math.sin(a), z - .80 * math.cos(a)) for a in t] + [(X, .60, z + .80)], (s, 0, 0)); g.tube('rubber', [(X, .64 + .78 * math.sin(a), z - .80 * math.cos(a)) for a in t], [.035] * 22, 6)
        for a, b in ((z0 + .1, z0 + .68), (z0 + 2.32, -.84), (.84, z1 - 2.8)): g.rbox('metal_black', s * 1.34 - .1, .48, a, s * 1.34 + .1, .84, b, .03)
        [g.rbox('steel_dark', s * 1.494 - .003, y, z + .06, s * 1.494 + .003, y + .012, z + 1.19, .001) for z in np.arange(z0 + .5, z1 - 4.2, 1.4) for y in np.arange(1.2, 2.45, .16)]
        g.rod('aluminium', (s * .22 - .75, 3.12, z0 + .4), (s * .22 - .75, 3.12, z1 - 3.3), .03, 8); g.rod('chrome', (s * 1.40, 3.08, z0 + .3), (s * 1.40, 3.08, z1 - 3.0), .02, 8)
    [g.rod('aluminium', (-.97, 3.12, z), (-.53, 3.12, z), .016, 6) for z in np.arange(z0 + .6, z1 - 3.4, .32)]; g.rbox('metal_black', .15, 3.0, z0 + .6, 1.1, 3.16, z0 + 2.6, .03)
    g.rbox('metal_white', -1.42, .52, z1 - .02, 1.42, .86, z1 + .26, .05); g.rbox('gloss_black', -.85, .98, z1 + .012, .85, 1.34, z1 + .034, .01); [g.rbox('car_head', s * .55 - .1, .62, z1 + .25, s * .55 + .1, .76, z1 + .275, .02) for s in (1, -1)]; [g.rbox('emit_blue', s * 1.1 - .12, 2.72, z0 - .03, s * 1.1 + .12, 2.86, z0 + .02, .02) for s in (1, -1)]
    META['fire'] = dict(L=10.4, W=1.5, H=3.6, ax=[[z1 - 1.5, 1.41, 1], [0, 1.41, 0], [z0 + 1.5, 1.41, 0]], r=.62, w='wh_truck')
    # roof signs and light bars for cars
    g.zone = 'taxisign'; g.rbox('emit_amber', -.24, 0, -.07, .24, .13, .07, .03); g.rbox('metal_black', -.27, -.02, -.09, .27, .012, .09, .008)
    g.zone = 'lightbar'; g.rbox('emit_blue', -.55, .02, -.11, -.08, .12, .11, .03); g.rbox('emit_blue', .08, .02, -.11, .55, .12, .11, .03); g.rbox('metal_black', -.57, 0, -.12, .57, .03, .12, .01)
    g.zone = 'followsign'; g.rbox('metal_black', -.62, 0, -.10, .62, .42, .10, .02); g.quad('emit_amber', (.52, .08, -.102), (-1.04, 0, 0), (0, .26, 0)); beacon(g, .5, .44, 0); beacon(g, -.5, .44, 0)

def bridge(g):
    """Telescopic tunnel sections (6 m along +z from the pivot side) and the round cab."""
    for nm, w, h, out, inn in (('jba', 3.0, 2.70, 'cladding', 'panel_white'), ('jbb', 2.66, 2.48, 'metal_white', 'panel_white')):
        g.zone = nm; t = .08; L = 6.0
        for s in (-1, 1):
            xo, xi = s * w / 2, s * (w / 2 - t); a, b = 1.02, 1.94       # window band between sill and head
            out_ = lambda m, z0, z1, y0, y1: g.quad(m, (xo, y0, z1 if s > 0 else z0), (0, 0, (z0 - z1) * s), (0, y1 - y0, 0)); in_ = lambda m, z0, z1, y0, y1, x=xi: g.quad(m, (x, y0, z0 if s > 0 else z1), (0, 0, (z1 - z0) * s), (0, y1 - y0, 0))
            for z0, z1, y0, y1 in ((0, L, -.2, a), (0, L, b, h + .08), (0, .5, a, b), (L - .5, L, a, b)): out_(out, z0, z1, y0, y1); in_(inn, z0, z1, max(0, y0), min(h - .1, y1))
            g.quad('glass_cabin', (s * (w / 2 - .04), a, L - .5 if s > 0 else .5), (0, 0, (1 - L) * s), (0, b - a, 0)); g.box('metal_black', min(xo, xi), a - .02, .5, max(xo, xi), a, L - .5, faces='Y'); g.box('metal_black', min(xo, xi), b, .5, max(xo, xi), b + .02, L - .5, faces='y')
            for z in np.arange(1.7, L - 1, 1.3): g.box('metal_black', min(xo, xi), a, z, max(xo, xi), b, z + .07, faces='xXzZ')
            g.rod('steel', (s * (w / 2 - t - .06), .95, .1), (s * (w / 2 - t - .06), .95, L - .1), .022, 8)
            for z in np.arange(.4, L - .2, 1.3): g.rbox(out, s * (w / 2 + .02) - .03, -.2, z, s * (w / 2 + .02) + .03, h + .08, z + .10, .01)
        g.box(out, -w / 2, h, 0, w / 2, h + .1, L, faces='Y'); g.box('cladding_dark', -w / 2, -.24, 0, w / 2, -.2, L, faces='y')
        for z in (0, L):
            for a, b, c, d in ((-w / 2 - .03, -.27, w / 2 + .03, 0), (-w / 2 - .03, h - .08, w / 2 + .03, h + .14), (-w / 2 - .03, 0, -w / 2 + t, h), (w / 2 - t, 0, w / 2 + .03, h)): g.box(out, a, b, z - .08 if z else 0, c, d, z if z else .08)
        g.quad('rubber_floor', (-w / 2 + t, .01, L), (w - 2 * t, 0, 0), (0, 0, -L)); g.quad('panel_white', (-w / 2 + t, h - .1, 0), (w - 2 * t, 0, 0), (0, 0, L)); [g.quad('emit_white', (-.10, h - .104, z), (.20, 0, 0), (0, 0, 1.1)) for z in np.arange(.6, L - .8, 1.9)]
    # rotunda: slats of the curved curtain that closes the drum beside the tunnel, and the neck between drum and tunnel
    g.zone = 'jbslat'; g.box('cladding', -.108, 0, 1.90, .108, 2.76, 1.955, faces='xXZ'); g.box('panel_white', -.108, 0, 1.895, .108, 2.76, 1.90, faces='z'); g.rod('steel', (.108, 0, 1.955), (.108, 2.76, 1.955), .014, 5)
    g.zone = 'jbneck'
    for s in (-1, 1): g.box('cladding', s * 1.47 - .03, -.2, 1.22, s * 1.47 + .03, 2.76, 2.44, faces='xXzZ'); g.quad('panel_white', (s * 1.435, 0, 1.22 if s < 0 else 2.44), (0, 0, 1.22 if s < 0 else -1.22), (0, 2.74, 0))
    g.quad('rubber_floor', (-1.45, .006, 2.12), (2.9, 0, 0), (0, 0, -.92)); g.box('panel_white', -1.44, 2.48, 1.2, 1.44, 2.76, 2.5, faces='yzZ'); g.box('cladding', -1.5, 2.76, 1.2, 1.5, 2.86, 2.5, faces='yYzZxX'); g.box('cladding_dark', -1.5, -.24, 1.2, 1.5, -.004, 2.12, faces='yzZ')
    g.zone = 'jbcab'; r = 2.15; h = 2.62       # opening towards -x, tunnel arrives from the +x +z diagonal
    seg = lambda a0, a1, rr, mat, flip, y0=0, y1=h: g.grid(mat, np.array([[(rr * math.cos(t), y, rr * math.sin(t)) for y in (y0, y1)] for t in np.radians(np.linspace(a0, a1, 14))]), flip=flip)
    for a0, a1 in ((-138, 6), (84, 138)): seg(a0, a1, r, 'cladding', True); seg(a0, a1, r - .08, 'panel_white', False); seg(a0 + 8, a1 - 8, r + .008, 'car_glass', True, 1.05, 2.05) if a0 < 0 else None
    g.cyl('cladding_dark', 0, -.32, 0, r + .08, -.004, 36); g.cyl('rubber_floor', 0, -.01, 0, r - .02, .004, 36); g.cyl('cladding', 0, h - .02, 0, r + .10, h + .2, 36); g.cyl('panel_white', 0, h - .06, 0, r - .06, h - .03, 36); g.quad('emit_white', (-.45, h - .065, -.45), (.9, 0, 0), (0, 0, .9))
    g.box('rubber_floor', -2.5, -.05, -1.35, -1.4, .006, 1.35, faces='yYxzZ'); g.box('cladding_dark', -2.3, -.3, -1.45, -1.4, -.05, 1.45); g.box('cladding', -2.2, h - .08, -1.5, -1.4, h + .12, 1.5)
    for i in range(6):
        x = -1.62 - i * .16; [g.box('rubber', x - .10, 0, s * 1.46 - .07, x, h, s * 1.46 + .07) for s in (-1, 1)]; g.box('rubber', x - .10, h - .10, -1.53, x, h + .06, 1.53); [g.box('metal_black', x - .16, .02, s * 1.43 - .03, x - .10, h - .06, s * 1.43 + .03) for s in (-1, 1)]; g.box('metal_black', x - .16, h - .08, -1.46, x - .10, h, 1.46)
    for up in (1, -1):       # hood that leans on the fuselage above the door
        g.poly('rubber', [(-2.45, h + .05 + up * .01, -1.5), (-2.45, h + .05 + up * .01, 1.5), (-3.42, h - .34 + up * .01, 1.5), (-3.42, h - .34 + up * .01, -1.5)], (-.37 * up, .93 * up, 0))
        for s in (-1, 1): g.poly('rubber', [(-2.45, 1.35, s * 1.46 + up * .01), (-2.45, h + .05, s * 1.46 + up * .01), (-3.42, h - .34, s * 1.46 + up * .01), (-2.72, 1.45, s * 1.46 + up * .01)], (0, 0, up))
    g.rbox('metal_black', .1, 0, -1.95, 1.1, 1.05, -1.55, .03); g.quad('screen_app', (.95, 1.08, -1.62), (-.7, 0, 0), (0, .22, -.14)); g.rod('steel', (.6, 1.02, -1.5), (.6, 1.22, -1.46), .02, 6)
    g.zone = 'jbleg'; [g.rbox('steel_dark', s * 1.95 - .15, 0, -.15, s * 1.95 + .15, 1.0, .15, .02) for s in (-1, 1)]; g.rbox('steel_dark', -2.1, .93, -.18, 2.1, 1.0, .18, .01)
    g.zone = 'jbbogie'; g.rbox('steel_dark', -2.15, .52, -.25, 2.15, .88, .25, .03); g.rbox('paint_yellow', -.6, .85, -.32, .6, 1.25, .32, .04); g.rbox('emit_amber', -.06, 1.25, -.06, .06, 1.38, .06, .02)
    for s in (-1, 1):
        for q in (-.28, .28):
            with g.at(s * 1.95 + q, .48, 0, 0, 0, math.pi / 2): g.lathe('rubber', [(0, -.16), (.4, -.16), (.48, -.08), (.48, .08), (.4, .16), (0, .16)], 22)

def main():
    g = Geo(); wheels(g)
    for n, T in CARS.items(): car(g, n, T, True); car(g, n + '_far', T, False)
    trucks(g); bridge(g); ms = []
    for (zone, mat, lm), b in sorted(g.bufs.items()): ms.append((f'{zone}|{mat}', mat, b.cat()))
    os.makedirs(TMP, exist_ok=True); write_glb(TMP + '/vehicles.glb', ms); json.dump(META, open(OUT + '/vehicles.json', 'w')); t = {}
    for m in ms: k = m[0].split('|')[0]; t[k] = t.get(k, 0) + len(m[2]['i']) // 3
    print(t); subprocess.run(['node', ROOT + '/pipeline/tools/pack.mjs', TMP + '/vehicles.glb', OUT + '/vehicles.amb'], check=True)
if __name__ == '__main__': main()
