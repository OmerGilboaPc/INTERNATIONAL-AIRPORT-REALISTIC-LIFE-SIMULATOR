"""Aircraft interiors: cabin shell, seats, galleys and cockpit for both airliners, fitted inside the fuselage of aircraft.py.
python cabin.py geo   writes cabin.amb + cabin.json (seat map, colliders); python cabin.py bake adds baked occlusion and an irradiance volume per type."""
import json, math, os, random, subprocess, sys
import numpy as np
from geo import *
from aircraft import N, W_, Skin, ROOT, OUT, TMP
R = random.Random(4)
# lay: classes as (kind, first row s, rows, pitch); gal: galley and lavatory blocks (s0, s1, side, kind); div: class dividers
LAY = dict(
    n=dict(T=N, off=-.085, aisle=[0], ceil=2.18, bin=1.62, eco=.475, rows=[('biz', 6.95, 3, 1.02), ('eco', 10.55, 25, .762)], div=[9.72], gal=[(3.62, 4.42, 1, 'lav'), (3.62, 4.42, -1, 'galley'), (5.62, 6.02, -1, 'closet'), (5.62, 6.02, 1, 'closet'), (29.75, 30.75, 1, 'lav'), (29.75, 30.75, -1, 'lav')], aft=32.3,
        ck=dict(floor=3.40, gy=4.26, g0=1.46, g1=2.02, ss=2.84, sx=.50, wall=3.56, pw=1.12, ow=.34, fr=[(90.8, 1.60, 2.42), (60, 1.66, 2.50), (58, 1.72, 2.52), (34, 2.18, 2.86), (33, 2.24, 2.90), (13, 3.02, 3.22)])),
    w=dict(T=W_, off=-.11, aisle=[-1.02, 1.02], ceil=2.46, bin=1.82, eco=.49, rows=[('first', 9.9, 2, 2.15), ('bizw', 14.6, 3, 1.5), ('eco', 22.6, 19, .80), ('eco', 41.0, 14, .80)], div=[13.05, 21.35, 40.05], gal=[(5.45, 6.75, 1, 'lav'), (5.45, 6.75, -1, 'galley'), (5.45, 6.75, 0, 'closet'), (19.65, 20.95, 0, 'galley'), (19.65, 20.95, 1, 'lav'), (19.65, 20.95, -1, 'lav'), (37.0, 37.95, 0, 'lav'), (39.25, 39.95, 0, 'galley'), (52.3, 53.3, 0, 'galley'), (52.3, 53.3, 1, 'lav'), (52.3, 53.3, -1, 'lav')], aft=55.3,
        ck=dict(floor=5.30, gy=6.18, g0=2.30, g1=3.06, ss=4.02, sx=.62, wall=5.38, pw=1.52, ow=.42, fr=[(90.8, 2.40, 3.42), (62, 2.50, 3.52), (60, 2.56, 3.55), (37, 3.10, 3.98), (36, 3.18, 4.02), (16, 4.10, 4.52)])))

# ------------------------------------------------------------------------------------------------ helpers
def soft(p, it=2):
    """Round the corners of a closed outline."""
    q = np.array(p, float)
    for _ in range(it): a, b = q, np.roll(q, -1, 0); q = np.stack([a * .75 + b * .25, a * .25 + b * .75], 1).reshape(-1, 2)
    return q
def cushion(g, mat, prof, x0, x1, r=.03, n=3, it=2):
    """Upholstered block: a (z, y) outline swept along x with rolled ends."""
    q = soft(prof, it); a = q; b = np.roll(q, -1, 0)
    if (a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]).sum() < 0: q = q[::-1]
    d = np.roll(q, -1, 0) - np.roll(q, 1, 0); nn = norm(np.stack([d[:, 1], -d[:, 0]], 1)); t = np.linspace(0, math.pi / 2, n + 1); st = [(x0 + r * (1 - math.cos(k)), r * (1 - math.sin(k))) for k in t] + [(x1 - r * (1 - math.cos(k)), r * (1 - math.sin(k))) for k in t[::-1]]
    P = np.array([[(x, y - i * ny, z - i * nz) for (z, y), (nz, ny) in zip(q, nn)] for x, i in st]); P = np.concatenate([P, P[:, :1]], 1); c = P.mean((0, 1)); g.grid(mat, P, closed_v=True, flip=facing(P, c) > 0)
    for k, s in ((0, -1), (-1, 1)):
        F = P[k][:-1]; idx = np.array(earclip(np.stack([F[:, 2], F[:, 1]], 1))); v = F[idx[0]]
        if np.cross(v[1] - v[0], v[2] - v[0])[0] * s < 0: idx = idx[:, ::-1]
        g._emit(mat, F, np.tile([s, 0, 0], (len(F), 1)), np.stack([F[:, 2], F[:, 1]], 1), idx)
def facing(P, c):
    """Positive when the grid's own normals point at c."""
    P = np.asarray(P, float); du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); n = np.cross(du, dv); return (n * (np.asarray(c) - P)).sum()
def surf(g, mat, P, c, **k): g.grid(mat, P, flip=facing(P, c) < 0, **k)

class Shell:
    """Cross-section helper; heights are above the cabin floor."""
    def __init__(self, L): self.L, self.T = L, L['T']; self.S = Skin(self.T); self.fl = self.T['floor'] - self.T['yc']; self.o = L['off']
    def p(self, s, y, sd=1, o=None):
        q = self.S(s, self.S.ang(s, np.asarray(y) + self.fl), self.o if o is None else o); q = np.array(q); q[..., 0] *= sd; q[..., 1] -= self.T['floor']; return q
    def x(self, s, y): return float(self.p(s, y)[0])
    def c(self, s): return (0, 1.1, -s)

def seats(g):
    # ---- economy triple and double, facing +z
    for nm, n, w in (('eco3n', 3, .475), ('eco3', 3, .49), ('eco2', 2, .49)):
        g.zone = nm; H = n * w / 2
        for i in range(n):
            x = (i - (n - 1) / 2) * w; hw = w / 2 - .028
            cushion(g, 'seat', [(.245, .475), (.262, .41), (.20, .36), (-.22, .345), (-.24, .44), (-.05, .455)], x - hw, x + hw, .04); cushion(g, 'seat', [(-.155, .43), (-.185, .62), (-.262, .98), (-.30, 1.0), (-.345, .98), (-.29, .70), (-.235, .42)], x - hw + .006, x + hw - .006, .045)
            cushion(g, 'seat_head', [(-.248, .985), (-.272, 1.17), (-.31, 1.215), (-.362, 1.20), (-.372, 1.12), (-.35, .98), (-.30, .97)], x - .155, x + .155, .035)
            with g.at(x, .80, -.352, 0, -.17):
                g.rbox('plastic_grey', -hw + .012, -.33, -.012, hw - .012, .33, .02, .012); g.rbox('ac_liner', -.19, -.11, -.030, .19, .115, -.012, .008); g.rbox('plastic_black', -.03, .10, -.036, .03, .125, -.028, .003); g.rbox('gloss_black', -.135, .135, -.022, .135, .305, -.01, .006); g.quad01('screen_ife', (.12, .15, -.0228), (-.24, 0, 0), (0, .14, 0))
                g.rbox('fabric_grey', -.17, -.31, -.028, .17, -.13, -.012, .006); g.rbox('vc', -.11, -.27, -.034, .05, -.105, -.028, .001) if False else None
            g.quad01('screen_card', (x + .10, .55, -.325), (-.17, 0, 0), (0, .15, -.022)) if i % 2 == 0 else None
            for s in (-1, 1): g.rbox('metal_black', x + s * .19 - .02, .455, -.17, x + s * .19 + .02, .475, .02, .004); 
            g.rbox('steel', x - .02, .476, -.04, x + .02, .486, .01, .003)
        for i in range(n + 1): x = -H + i * w; g.rbox('plastic_black', x - .024, .605, -.20, x + .024, .648, .13, .014); g.rbox('plastic_grey', x - .018, .38, -.21, x + .018, .615, -.12, .008)
        for x in (-H * .6, H * .6): g.rod('aluminium', (x, .36, .12), (x, .03, .20), .016, 8); g.rod('aluminium', (x, .36, -.14), (x, .03, -.20), .016, 8); g.rbox('aluminium', x - .02, 0, -.27, x + .02, .03, .24, .006)
        for z in (.12, -.14): g.rod('aluminium', (-H + .05, .35, z), (H - .05, .35, z), .018, 8)
    # ---- business double for the narrow body, for the wide body with shells
    for nm, wide in (('biz', 0), ('bizw', 1)):
        g.zone = nm; w = .60 if not wide else .66; con = .10
        for sx in (-1, 1):
            x = sx * (w / 2 + con); hw = w / 2 - .02
            cushion(g, 'seat_leather', [(.29, .47), (.31, .39), (.24, .33), (-.24, .32), (-.26, .44), (-.05, .455)], x - hw + .03, x + hw - .03, .05); cushion(g, 'seat_leather', [(-.13, .43), (-.17, .64), (-.255, 1.0), (-.30, 1.03), (-.385, 1.0), (-.33, .70), (-.27, .42)], x - hw + .035, x + hw - .035, .055)
            cushion(g, 'seat_leather', [(-.225, .96), (-.24, 1.18), (-.29, 1.25), (-.36, 1.23), (-.37, 1.10), (-.33, .97)], x - .19, x + .19, .05); cushion(g, 'seat_leather', [(.33, .40), (.37, .30), (.35, .12), (.30, .12), (.28, .36)], x - hw + .05, x + hw - .05, .03)
            for s in (-1, 1): cushion(g, 'seat_leather', [(-.20, .60), (-.20, .665), (.22, .665), (.25, .63), (.22, .60)], x + s * hw - .045, x + s * hw + .045, .02); g.rbox('plastic_grey', x + s * hw - .035, .2, -.22, x + s * hw + .035, .61, .20, .02)
            B = -.42 if not wide else -.62
            if not wide:
                with g.at(x, .82, -.392, 0, -.17): g.rbox('plastic_grey', -hw + .02, -.40, -.02, hw - .02, .36, .02, .02); g.rbox('gloss_black', -.20, .06, -.034, .20, .30, -.018, .008); g.quad01('screen_ife', (.18, .075, -.0348), (-.36, 0, 0), (0, .21, 0)); g.rbox('leather_grey', -.2, -.34, -.036, .2, -.10, -.018, .008)
            else:
                arcp = [(x - hw - .03, .14), (x - hw - .03, -.30)] + [(x - (hw + .03) * math.cos(t), -.30 - .28 * math.sin(t)) for t in np.linspace(.2, math.pi - .2, 9)] + [(x + hw + .03, -.30), (x + hw + .03, .14)]; P = np.array([[(a, y, b) for y in (.05, .6, 1.12, 1.24)] for a, b in arcp]); surf(g, 'seat_shell', P, (x, .7, 6)); Q = P.copy(); d = norm(np.stack([P[:, 0, 0] - x, P[:, 0, 2] + .1], 1)); Q[..., 0] += d[:, None, 0] * .035; Q[..., 2] += d[:, None, 1] * .035; surf(g, 'seat_shell', Q, Q * 2 - np.array([x, Q[..., 1].mean(), -.1])); surf(g, 'wood_dark', np.stack([P[:, -1], Q[:, -1]], 1), (x, 9, 0))
                g.rbox('seat_shell', x - .24, .35, -.86, x + .24, 1.16, -.57, .03); g.rbox('gloss_black', x - .2, .74, -.872, x + .2, 1.06, -.855, .006); g.quad01('screen_ife', (x + .185, .755, -.8728), (-.37, 0, 0), (0, .285, 0)); g.rbox('wood_dark', x - .24, .60, -.90, x + .24, .625, -.60, .006); g.rbox('seat_leather', x - .2, .12, -.93, x + .2, .42, -.80, .04)
        g.rbox('seat_shell' if wide else 'plastic_grey', -con + .02, 0, -.35, con - .02, .60, .24, .03); g.rbox('wood_dark', -con - .01, .60, -.36, con + .01, .625, .26, .008); g.cyl('glass_dark', 0, .625, .12, .032, .70, 16) if wide else None
        for x in (-w / 2 - con, w / 2 + con): g.rbox('aluminium', x - .16, 0, -.28, x + .16, .33, .22, .03)
    # ---- first class suite, 1.18 wide, door on +x
    g.zone = 'first'; W2 = .585
    for x, z0, z1, h in ((-W2, -.95, 1.12, 1.22), (W2 - .035, -.95, -.05, 1.22), (W2 - .035, .72, 1.12, 1.22)): g.rbox('seat_shell', x, 0, z0, x + .035, h, z1, .01); g.rbox('wood_dark', x - .004, h, z0, x + .039, h + .018, z1, .004); g.rbox('wood_panel', x + (.035 if x < 0 else -.004), .62, z0 + .05, x + (.039 if x < 0 else 0), h - .06, z1 - .05, .001)
    g.rbox('seat_shell', -W2, 0, -.985, W2, 1.30, -.95, .01); g.rbox('seat_shell', -W2, 0, 1.12, W2, 1.30, 1.155, .01); g.rbox('wood_dark', -W2, 1.30, -.99, W2, 1.318, -.945, .004); g.rbox('wood_dark', -W2, 1.30, 1.115, W2, 1.318, 1.16, .004)
    cushion(g, 'seat_leather', [(.30, .47), (.33, .38), (.26, .30), (-.30, .30), (-.32, .44), (-.05, .455)], -.20, .46, .06); cushion(g, 'seat_leather', [(-.18, .43), (-.23, .66), (-.33, 1.02), (-.39, 1.08), (-.48, 1.05), (-.42, .70), (-.36, .42)], -.19, .45, .07); cushion(g, 'fabric_sand', [(-.20, .55), (-.24, .82), (-.30, .86), (-.33, .80), (-.27, .52)], -.02, .30, .05)
    cushion(g, 'seat_leather', [(-.26, .60), (-.26, .68), (.26, .68), (.29, .64), (.26, .60)], .40, .52, .03); g.rbox('wood_dark', -W2 + .035, 0, -.6, -.22, .60, .42, .01); g.rbox('wood_dark', -W2 + .035, .60, -.62, -.21, .63, .44, .006); cushion(g, 'seat_leather', [(.74, .43), (1.09, .43), (1.09, .24), (.74, .24)], -.25, .44, .04); g.rbox('wood_dark', -.25, 0, .76, .44, .24, 1.10, .01)
    g.rbox('gloss_black', -.38, .62, 1.095, .40, 1.10, 1.118, .008); g.quad01('screen_ife', (.375, .64, 1.0945), (-.73, 0, 0), (0, .44, 0)); g.cyl('gold', -.40, .63, -.44, .05, .645, 20); g.rod('gold', (-.40, .64, -.44), (-.40, .86, -.44), .007, 8); g.lathe('emit_cabin', [(0, 0)], 4) if False else None
    with g.at(-.40, .86, -.44): g.lathe('emit_warm', [(.055, 0), (.035, .10)], 18); g.lathe('gold', [(.036, .10), (0, .102)], 14)
    with g.at(-.40, .63, .18): g.lathe('glass', [(.004, .07), (.034, .10), (.036, .17)], 14); g.lathe('glass', [(.032, 0), (.004, .006), (.004, .07)], 14)
    g.zone = 'ckdoor'; g.rbox('panel_grey', .005, .012, -.018, .705, 1.90, .018, .008); g.cyl('gloss_black', .355, 1.5, -.02, .012, 1.52, 10)      # hinged on its -x edge
    for q in (-1, 1): g.rbox('steel', .58, .92, min(q * .018, q * .045), .66, 1.0, max(q * .018, q * .045), .008)
    g.rbox('gloss_black', .55, 1.12, -.028, .65, 1.26, -.018, .004)
    # ---- crew jump seat and service trolley
    g.zone = 'jump'; cushion(g, 'paint_navy', [(.36, .47), (.38, .43), (.0, .42), (.0, .48)], -.21, .21, .02); cushion(g, 'paint_navy', [(.05, .56), (.06, 1.2), (.01, 1.22), (.0, .55)], -.21, .21, .02); g.rbox('plastic_grey', -.23, .2, -.04, .23, 1.35, .005, .02)
    g.zone = 'cart'; g.rbox('aluminium', -.15, .10, -.40, .15, 1.0, .40, .012); g.rbox('plastic_grey', -.155, 1.0, -.405, .155, 1.035, .405, .012); g.rbox('paint_navy', -.13, .16, .401, .13, .94, .408, .006); g.rbox('steel', -.10, .90, .408, .10, .93, .43, .008)
    for x in (-.11, .11):
        for z in (-.33, .33): g.rod('rubber', (x - .015, .05, z), (x + .015, .05, z), .05, 12)
    for i in range(6): g.cyl('glass' if i % 2 else 'plastic_white', -.09 + (i % 3) * .09, 1.035, -.28 + (i // 3) * .1, .03, 1.035 + .09 + (i % 2) * .13, 12)
    g.rbox('plastic_white', -.1, 1.035, .05, .1, 1.09, .3, .01)

def galley(g, X, H, s0, s1, kind, x0, x1, face):
    """Monument between x0 and x1; face = +1 looks towards the nose, -1 towards the tail."""
    z0, z1 = -s1, -s0; m = 'galley' if kind == 'galley' else 'ac_liner'; g.rbox(m, x0, 0, z0, x1, H, z1, .02); X['box'].append([x0, z0, x1, z1, H]); zz = z1 if face > 0 else z0; L = x1 - x0
    with g.at((x0 + x1) / 2, 0, zz, 0 if face > 0 else math.pi):
        if kind == 'galley':
            n = max(2, int(L / .32)); w = (L - .06) / n
            for i in range(n): x = -L / 2 + .03 + i * w; g.rbox('aluminium', x + .008, .06, 0, x + w - .008, .98, .014, .008); g.rbox('metal_black', x + w * .5 - .05, .84, .014, x + w * .5 + .05, .87, .03, .006); g.rbox('paint_red', x + w * .5 - .018, .985, .004, x + w * .5 + .018, 1.02, .02, .004)
            g.rbox('steel', -L / 2 + .01, 1.03, -.02, L / 2 - .01, 1.055, .05, .006); m2 = max(2, int(L / .42)); w = (L - .06) / m2
            for i in range(m2):
                x = -L / 2 + .03 + i * w; g.rbox('gloss_black' if i % 2 else 'aluminium', x + .01, 1.10, 0, x + w - .01, 1.50, .012, .01); g.rbox('steel', x + .04, 1.45, .012, x + w - .04, 1.47, .03, .005); g.rbox('emit_green' if i % 2 else 'emit_soft', x + .05, 1.14, .012, x + .07, 1.16, .015, .001); g.rbox('aluminium', x + .01, 1.54, 0, x + w - .01, H - .06, .012, .01); g.rbox('metal_black', x + w / 2 - .04, 1.60, .012, x + w / 2 + .04, 1.62, .026, .004)
            g.box('emit_soft', -L / 2 + .05, 1.525, .0, L / 2 - .05, 1.535, .02, faces='Zy')
        elif kind == 'lav':
            g.rbox('panel_grey', -.33, .02, 0, .33, 1.92, .016, .012); g.rbox('ac_gap', -.004, .04, .016, .004, 1.90, .0175, .001); g.rbox('steel', .22, .92, .016, .28, 1.06, .034, .008); g.rbox('emit_green', .235, 1.00, .034, .265, 1.015, .036, .001); g.quad01('screen_lav', (-.09, 1.45, .0175), (.18, 0, 0), (0, .18, 0)); g.rbox('steel', -.3, .06, .016, .3, .2, .02, .004)
        else: g.rbox('wood_dark', -L / 2 + .03, .04, 0, -.004, H - .08, .014, .008); g.rbox('wood_dark', .004, .04, 0, L / 2 - .03, H - .08, .014, .008); [g.rod('steel', (s * .03, .9, .03), (s * .03, 1.1, .03), .007, 8) for s in (-1, 1)]

def bulkhead(g, C, s, x0, x1, H, mat, t=.045, X=None):
    """Partition across the cabin from x0 to x1 (None = lining)."""
    sd = 1 if (x1 is None and x0 >= 0) else -1
    if x1 is None: xi = abs(x0); ys = np.linspace(0, H, 12); out = [(sd * (C.x(s, y) + .02), y) for y in ys if C.x(s, y) > xi]; pts = [(sd * xi, 0)] + out + [(sd * xi, out[-1][1])]
    else: pts = [(x0, 0), (x1, 0), (x1, H), (x0, H)]
    if len(pts) > 4: k = pts[-2]; pts[-1] = (pts[-1][0], k[1])
    for z, n in ((-s + t / 2, 1), (-s - t / 2, -1)): g.poly(mat, [(a, b, z) for a, b in pts], (0, 0, n))
    for (a, b), (c, d) in ((pts[0], pts[-1]), (pts[1], pts[2])) if x1 is not None else ((pts[0], pts[-1]),): e = 1 if a > (0 if x1 is None and sd < 0 else ((x0 + x1) / 2 if x1 is not None else 1e9)) else -1; e = -sd if x1 is None else e; g.quad('metal_white', (a, 0, -s + (t / 2 if e > 0 else -t / 2)), (0, 0, -t if e > 0 else t), (0, d if x1 is None else H, 0))
    if X is not None: xs = [a for a, _ in pts]; X['box'].append([min(xs), -s - t / 2, max(xs), -s + t / 2, H])

def curtain(g, x0, x1, s, H):
    x = np.linspace(x0, x1, 40); P = np.array([[(a, y, -s + .028 * math.sin(i * 1.15) + .01 * math.sin(i * 2.7)) for y in (.06, H)] for i, a in enumerate(x)]); g.grid('curtain', P, two=True); g.rod('aluminium', (x0, H + .01, -s), (x1, H + .01, -s), .012, 8)

def cabin(g, k):
    L = LAY[k]; T = L['T']; C = Shell(L); g.zone = k; X = dict(box=[], seats=[], inst=[], floor=T['floor'], lights=[], rowsign=[]); H = L['ceil']; Bn = L['bin']; wide = k == 'w'; c = C.c; doors = [(d[0], d[1], d[2]) for d in T['door']]; s0, s1 = L['ck']['wall'], L['aft']; wy = T['yc'] + T['wh'][1] - T['floor']; ww, wh = T['wh'][2], T['wh'][3]; b0, b1 = wy - wh / 2 - .12, wy + wh / 2 + .12; wp = T['win'][2]
    nogo = [(d[0] - d[1] / 2 - .06, d[0] + d[1] / 2 + .06) for d in doors]; blk = [(a, b) for a, b, sd, kd in L['gal']]; allw = np.arange(T['win'][0], T['win'][1], wp)
    # ---- side walls with real window openings
    top = Bn + .30
    for sd in (1, -1):
        cuts = [s0] + [v for q in nogo for v in q] + [s1]; segs = [(a, b) for a, b in zip(cuts[::2], cuts[1::2]) if b > a]
        for a, b in segs:
            n = max(2, int((b - a) / .7) + 1); ss = np.linspace(a, b, n); G = lambda y0, y1, m: np.array([[C.p(s, y, sd) for y in np.linspace(y0, y1, m)] for s in ss]); surf(g, 'ac_dado', G(0, .40, 4), c((a + b) / 2)); surf(g, 'ac_liner', G(.40, b0, 3), c((a + b) / 2)); surf(g, 'ac_liner', G(b1, top, 4), c((a + b) / 2)); g.grid('aluminium', np.array([[C.p(s, y, sd, C.o - e) for y, e in ((.385, .012), (.415, .012))] for s in ss]), flip=sd > 0) if False else None
            ws = [w for w in allw if w - wp / 2 > a + .02 and w + wp / 2 < b - .02 and not any(abs(w - d[0]) < d[1] * .5 + .3 for d in doors) and not any(q0 - .05 < w < q1 + .05 for q0, q1 in ((l[0], l[1]) for l in L['gal'] if l[2] == sd))]; e = a; B = lambda u, v: surf(g, 'ac_liner', np.array([[C.p(s, y, sd) for y in np.linspace(b0, b1, 5)] for s in np.linspace(u, v, max(2, int((v - u) / .5) + 1))]), c(u))
            for w in ws:
                if w - wp / 2 > e + .001: B(e, w - wp / 2)
                e = w + wp / 2; hh = (b1 - b0) / 2; an = np.sort(np.concatenate([np.linspace(0, 2 * math.pi, 37)[:-1], [math.atan2(q * hh, r * wp / 2) % (2 * math.pi) for q in (1, -1) for r in (1, -1)]])); ca, sa = np.cos(an), np.sin(an); ou = 1 / np.maximum(np.abs(ca) / (wp / 2), np.abs(sa) / hh); f = lambda kx, ky, q: (np.sign(ca) * np.abs(ca) ** .62 * ww / 2 * kx, np.sign(sa) * np.abs(sa) ** .62 * wh / 2 * ky)
                rec = (ca * ou, sa * ou); inn = f(1.42, 1.24, 0); ri = lambda q, o: np.array([C.p(w + u, wy + v, sd, o) for u, v in zip(*q)]); cl = lambda r: np.vstack([r, r[:1]])
                rows = [ri(rec, C.o), ri([(1 - .55) * p + .55 * q for p, q in zip(rec, inn)], C.o), ri(inn, C.o)]; surf(g, 'ac_liner', np.stack([cl(r) for r in rows]), c(w), closed_v=True); surf(g, 'plastic_white', np.stack([cl(ri(inn, C.o)), cl(ri(f(1.12, 1.06, 0), C.o * .55)), cl(ri(f(1.03, 1.02, 0), C.o * .2))]), np.array(C.p(w, wy, sd, -.9)), closed_v=True)
                gl = ri(f(1.06, 1.03, 0), C.o * .45); g._emit('glass_cabin', np.vstack([C.p(w, wy, sd, C.o * .45)[None], gl]), np.repeat(np.array([[-sd, 0, 0]], float), len(gl) + 1, 0), np.zeros((len(gl) + 1, 2)), [[0, i + 1, (i + 1) % len(gl) + 1] for i in range(len(gl))])
                if R.random() < .22: q = R.choice([.25, .4, .4, .7, 1.0]); y1 = wy + wh / 2 * 1.1; y0 = y1 - wh * 1.1 * q; surf(g, 'plastic_white', np.array([[C.p(s, y, sd, C.o * .62) for y in np.linspace(y0, y1, 5)] for s in np.linspace(w - ww * .62, w + ww * .62, 6)]), c(w)); g.rbox('plastic_white', *(lambda p: (p[0] - .008, p[1], p[2] - .05, p[0] + .008, p[1] + .016, p[2] + .05))(C.p(w, y0, sd, C.o * .7)), .004)
            if e < b - .001: B(e, b)
        # door surrounds: every exit but the boarding door is closed from the inside
        for i, (ds, dw, dh) in enumerate(doors):
            a, b = ds - dw / 2 - .06, ds + dw / 2 + .06; ss = np.linspace(a, b, 4); op = sd > 0 and i == 0
            surf(g, 'ac_liner', np.array([[C.p(s, y, sd) for y in np.linspace(dh + .04, max(top, dh + .1), 3)] for s in ss]), c(ds))
            for e in (a, b): P = np.array([[C.p(e, y, sd, o) for o in (C.o, -.005)] for y in np.linspace(0, dh + .04, 8)]); surf(g, 'panel_grey', P, (0, 1, -ds))
            P = np.array([[C.p(s, dh + .04, sd, o) for o in (C.o, -.005)] for s in ss]); surf(g, 'panel_grey', P, (sd * 2, 0, -ds)); P = np.array([[C.p(s, .003, sd, o) for o in (C.o - .02, .0)] for s in ss]); surf(g, 'steel_dark', P, (sd * 2, 5, -ds))
            if not op:
                P = np.array([[C.p(s, y, sd, C.o * .4) for y in np.linspace(0, dh + .04, 10)] for s in ss]); surf(g, 'panel_white', P, c(ds)); q = C.p(ds, .42, sd, C.o); g.rbox('plastic_grey', min(q[0], q[0] - sd * .14), .16, -ds - dw * .4, max(q[0], q[0] - sd * .14), .72, -ds + dw * .4, .05); q = C.p(ds, 1.05, sd, C.o); g.rbox('steel', q[0] - .02, 1.03, -ds - .2, q[0] + .02, 1.07, -ds + .2, .015); g.rbox('paint_red', q[0] - .03, 1.02, -ds + .2, q[0] + .03, 1.08, -ds + .25, .01)
                q = C.p(ds, wy, sd, C.o * .5); g.rbox('gloss_black', q[0] - .012, wy - .13, -ds - .09, q[0] + .012, wy + .13, -ds + .09, .012); X['box'].append([*sorted((sd * (C.x(ds, .9) - .12), sd * (C.x(ds, .9) + .1)))[:1], -b, max(sd * (C.x(ds, .9) - .12), sd * (C.x(ds, .9) + .1)), -a, 2])
            for e in (a - .09, b + .02): q = [C.p(e + .035, y, sd, C.o - .012) for y in np.linspace(.5, 1.7, 7)]; g.tube('steel', q[1:5], .012, 8)
    # ---- floor: carpet with darker service areas
    svc = sorted([(s0, 6.05 if not wide else 8.55)] + [(doors[-1][0] - (2.0 if not wide else 2.0), s1)] + ([(18.2, 21.0), (36.95, 40.0)] if wide else [])); cs = sorted({s0, s1, *[v for q in svc for v in q]})
    for a, b in zip(cs[:-1], cs[1:]):
        m = 'galley_floor' if any(q0 <= (a + b) / 2 <= q1 for q0, q1 in svc) else 'carpet_cabin'
        for u, v in zip(np.linspace(a, b, max(2, int((b - a) / 3) + 1))[:-1], np.linspace(a, b, max(2, int((b - a) / 3) + 1))[1:]): n = 5; xs = np.linspace(-1, 1, 9); P = np.array([[(q * (C.x(s, .02) + .03), 0, -s) for q in xs] for s in np.linspace(u, v, n)]); g.grid(m, P, uv=np.stack([-P[..., 2], P[..., 0]], 2), flip=facing(P, (0, 5, -a)) < 0)
    for ax in L['aisle']:
        for q in (-1, 1): [g.box('emit_path', ax + q * .235 - .008, 0, -b, ax + q * .235 + .008, .006, -a, faces='YxX') for a, b in ((r[1] - .5, r[1] + (r[2] - 1) * r[3] + .5) for r in L['rows'])]
    # ---- overhead bins, passenger service units, ceiling
    zones = []; e = s0
    for d in L['div'] + [s1]: zones.append((e, d)); e = d
    first = lambda s: wide and s < 13.05
    def binrun(a, b, prof, under, sd, xc, latch):
        n = max(1, round((b - a) / (1.02 if not wide else 1.16))); w = (b - a) / n; back = [(x - (.012 if x > xc else -.012) * (1 if prof[0][0] > prof[-1][0] else -1), y + .012) for x, y in prof]; both = np.array([[(sd * x, y, -s) for x, y in back] for s in (a, b)]); surf(g, 'ac_gap', both, (sd * xc, .9, -(a + b) / 2))
        for i in range(n):
            u, v = a + i * w + .005, a + (i + 1) * w - .005; surf(g, 'ac_bin', np.array([[(sd * x, y, -s) for x, y in prof] for s in np.linspace(u, v, 3)]), (sd * xc, .9, -(u + v) / 2)); m = (u + v) / 2; x, y = latch; g.rbox('plastic_grey', sd * x - .035, y - .012, -m - .06, sd * x + .035, y + .014, -m + .06, .008)
        surf(g, 'ac_liner', np.array([[(sd * x, y, -s) for x, y in under] for s in np.linspace(a, b, max(2, int((b - a) / 1.0) + 1))]), (sd * xc, 0, -(a + b) / 2))
    runs = [(6.1, 29.7)] if not wide else [(13.1, 18.2), (21.4, 36.9), (40.1, 52.2)]
    for a, b in runs:
        for sd in (1, -1):
            for u, v in zip(np.linspace(a, b, int((b - a) / 5) + 2)[:-1], np.linspace(a, b, int((b - a) / 5) + 2)[1:]):
                xw = min(C.x(u, Bn + .06), C.x(v, Bn + .06)) + .03
                if not wide: binrun(u, v, [(.96, Bn - .02), (.86, Bn + .0), (.77, Bn + .09), (.71, Bn + .24), (.69, Bn + .40), (.70, Bn + .50)], [(xw, Bn + .05), (1.2, Bn + .02), (.95, Bn - .018)], sd, .2, (.84, Bn + .02))
                else: binrun(u, v, [(1.78, Bn - .02), (1.66, Bn + .0), (1.55, Bn + .10), (1.48, Bn + .28), (1.46, Bn + .46), (1.48, Bn + .56)], [(xw, Bn + .05), (2.1, Bn + .02), (1.77, Bn - .018)], sd, .9, (1.63, Bn + .02)); binrun(u, v, [(.36, Bn + .02), (.50, Bn + .05), (.62, Bn + .16), (.67, Bn + .32), (.66, Bn + .50)], [(.0, Bn + .05), (.2, Bn + .03), (.37, Bn + .022)], sd, 1.0, (.50, Bn + .065))
    def ceiling(a, b, prof, sd): n = max(2, int((b - a) / 1.0) + 1); surf(g, 'ac_ceiling', np.array([[(sd * x, y, -s) for x, y in prof] for s in np.linspace(a, b, n)]), (0, .5, -(a + b) / 2))
    def cove(a, b, x, y, sd, d=1): [g.box('emit_cabin', min(sd * x, sd * (x + .03 * d)), y, -v + .01, max(sd * x, sd * (x + .03 * d)), y + .012, -u - .01, faces='yxXY') for u, v in zip(np.linspace(a, b, max(2, int((b - a) / 1.5) + 1))[:-1], np.linspace(a, b, max(2, int((b - a) / 1.5) + 1))[1:])]
    for sd in (1, -1):
        for a, b in runs:
            if not wide: ceiling(a, b, [(.80, Bn + .47), (.72, Bn + .56), (.52, H - .03), (.25, H), (0, H + .01)], sd); cove(a, b, .70, Bn + .52, sd)
            else: ceiling(a, b, [(1.56, Bn + .53), (1.45, Bn + .64), (1.25, H + .10), (1.02, H + .13), (.82, H + .10), (.66, Bn + .60), (.58, Bn + .52)], sd); cove(a, b, 1.47, Bn + .58, sd); cove(a, b, .67, Bn + .55, sd, -1)
        # service areas and first class have a plain vaulted ceiling
        ps = sorted([s0] + [v for q in runs for v in q] + [s1])
        for a, b in zip(ps[::2], ps[1::2]):
            n = max(2, int((b - a) / .8) + 1); yy = np.linspace(top - .02, top + .02, 2); q = [(1.0, top - .01), (.9, top + .06)] if not wide else [(1.0, top - .01), (.92, H - .04), (.80, H + .10)]
            P = np.array([[(sd * (C.p(s, top)[0] * f + (.004 if f == 1 else 0)), C.p(s, top)[1] - .012 if f == 1 else y, -s) for f, y in q] + [(sd * f, H - (0 if wide else .0) + (.14 if wide else .0), -s) for f in ((1.6, .8, 0) if wide else (.7, .35, 0))] for s in np.linspace(a, b, n)]); surf(g, 'ac_ceiling', P, (0, .4, -(a + b) / 2)); cove(a, b, 1.95 if wide else .98, H + .02 if wide else H - .075, sd, -1)
            for s in np.arange(a + .4, b - .2, .8): g.cyl('emit_soft', sd * (.6 if wide else .3), H + (.128 if wide else -.012), -s, .045, H + (.139 if wide else -.001), 16, caps=True); X['lights'].append([sd * (.6 if wide else .3), H + (.1 if wide else -.04), -s, 1])
    # ---- closed ends of the bin runs, and headers over the aisles
    lowp = [(9, Bn + .05), (1.2, Bn + .02), (.96, Bn - .02), (.86, Bn), (.77, Bn + .09), (.71, Bn + .24), (.69, Bn + .56), (.52, H - .03), (.25, H), (0, H + .01)] if not wide else [(9, Bn + .05), (2.1, Bn + .02), (1.78, Bn - .02), (1.66, Bn), (1.55, Bn + .10), (1.48, Bn + .28), (1.45, Bn + .64), (1.25, H + .10), (1.02, H + .13), (.82, H + .10), (.68, Bn + .60), (.67, Bn + .32), (.62, Bn + .16), (.50, Bn + .05), (.36, Bn + .02), (0, Bn + .05)]
    for a, b in runs:
        for s, n in ((a, 1), (b, -1)):
            for sd in (1, -1):
                pr = [(min(x, C.x(s, Bn + .06) + .03), y) for x, y in lowp]
                for (x0, y0), (x1, y1) in zip(pr[:-1], pr[1:]): tp = H + (.17 if wide else .06); g.poly('ac_liner', [(sd * x0, y0, -s), (sd * x1, y1, -s), (sd * x1, tp, -s), (sd * x0, tp, -s)], (0, 0, n))
    # ---- partitions, galleys, lavatories
    for a, b, sd, kd in L['gal']:
        face = 1 if a > doors[0][0] and kd != 'closet' else -1
        if wide and a in (19.65, 37.0): face = 1
        if wide and a in (5.45, 39.25): face = -1
        if not wide and a > 20: face = -1 if False else 1
        if not wide:
            xi = .32 if kd != 'closet' else .36; xo = min(C.x(a, .3), C.x(b, .3), C.x(a, 1.9), C.x(b, 1.9)) - .005; xo = max(xo, 1.0); hh = 2.0
            if a > 20: # aft lavatories face the aisle
                g.rbox('ac_liner', min(sd * xi, sd * xo), 0, -b, max(sd * xi, sd * xo), H - .02, -a, .02); X['box'].append([min(sd * xi, sd * xo), -b, max(sd * xi, sd * xo), -a, 2]); 
                with g.at(sd * xi, 0, -(a + b) / 2, -sd * math.pi / 2): g.rbox('panel_grey', -.30, .02, 0, .30, 1.90, .014, .01); g.rbox('steel', .2, .92, .014, .26, 1.06, .03, .008); g.rbox('emit_green', .215, 1.0, .03, .245, 1.015, .032, .001); g.quad01('screen_lav', (-.08, 1.45, .0155), (.16, 0, 0), (0, .16, 0))
            else: galley(g, X, H - .02, a, b, kd, min(sd * xi, sd * xo), max(sd * xi, sd * xo), -1 if a < 5 else 1)
        else:
            if sd == 0: w = .62 if kd != 'closet' else .5; galley(g, X, H + .1, a, b, kd, -w, w, face)
            else: xo = min(C.x(a, .3), C.x(b, .3), C.x(a, 2.0), C.x(b, 2.0)) - .005; galley(g, X, H + .02, a, b, kd, min(sd * 1.42, sd * xo), max(sd * 1.42, sd * xo), face)
    if not wide: bulkhead(g, C, 9.72, .34, None, H + .02, 'cab_wood', X=X); bulkhead(g, C, 9.72, -.34, None, H + .02, 'cab_wood', X=X); curtain(g, .30, .56, 9.80, 1.98); curtain(g, -.56, -.30, 9.80, 1.98); bulkhead(g, C, 10.02 - .0, .6, None, 1.0, 'ac_liner') if False else None
    else:
        for d in L['div']: bulkhead(g, C, d, 1.42, None, H + .16, 'cab_wood', X=X); bulkhead(g, C, d, -1.42, None, H + .16, 'cab_wood', X=X); bulkhead(g, C, d, -.62, .62, H + .16, 'cab_wood', X=X); [(curtain(g, q * 1.02 - .40, q * 1.02 - .24, d + .06, 2.05), g.rbox('cab_wood', q * 1.02 - .41, 2.12, -d - .022, q * 1.02 + .41, H + .16, -d + .022, .004)) for q in (1, -1)]; [g.quad01('screen_map', (-.45, 1.05, -d - .0235), (.9, 0, 0), (0, .5, 0))] if False else None; g.rbox('gloss_black', -.44, 1.05, -d - .035, .44, 1.56, -d - .022, .006); g.quad01('screen_map', (.42, 1.065, -d - .0355), (-.84, 0, 0), (0, .48, 0))
    # rear pressure bulkhead with the aft galley, cockpit wall and door
    xb = C.x(s1, .3)
    for sd in (1, -1): bulkhead(g, C, s1, sd * .0001, None, H + (.13 if wide else .01), 'ac_liner')
    n = 4 if not wide else 8; galley(g, X, H - .02, s1 - .72, s1 - .01, 'galley', -min(xb, 1.05 if not wide else 1.9), min(xb, 1.05 if not wide else 1.9), 1)
    for sd in (1, -1): bulkhead(g, C, s0 + .02, sd * .36, None, H + (.13 if wide else .01), 'ac_liner')
    g.box('ac_liner', -.36, 1.92, -s0 - .04, .36, H + (.13 if wide else .01), -s0, faces='zZy')
    for q in ([doors[0][0], doors[-1][0]] if not wide else [d[0] for d in doors]):
        for sd in (1, -1): x = sd * (.62 if not wide else 1.2); y = H - (.17 if not wide else .02); g.rbox('metal_white', x - .15, y, -q - .02, x + .15, y + .12, -q + .02, .008); g.quad01('screen_exit', (x - .14, y + .008, -q + .0205), (.28, 0, 0), (0, .104, 0)); g.quad01('screen_exit', (x + .14, y + .008, -q - .0205), (-.28, 0, 0), (0, .104, 0))
    # ---- seats and service units
    row = 1
    def unit(x, s, y, n):
        g.rbox('plastic_grey', x - .17, y - .012, -s - .09, x + .17, y + .006, -s + .09, .006)
        for i in range(n): g.cyl('emit_soft', x + (i - (n - 1) / 2) * .10, y - .016, -s + .04, .016, y - .012, 10)
        g.quad01('screen_belt', (x + .09, y - .0126, -s - .07), (-.18, 0, 0), (0, 0, .055))
    for kd, sa, nr, pitch in L['rows']:
        for r in range(nr):
            s = sa + r * pitch; xo = C.x(s, .55) - .02
            def put(nm, x, w, xs, h, t=0): X['inst'].append([nm, round(x, 3), round(-s, 3), t]); X['box'].append([x - w / 2, -s - .40, x + w / 2, -s + .22, .62]); X['seats'].extend([[round(x + q, 3), round(-s, 3), kd[0], row, h] for q in xs])
            if kd == 'eco':
                w = L['eco']
                if not wide: [put('eco3n', sd * (xo - 1.5 * w - .02), 3 * w, (-w, 0, w), .475) for sd in (1, -1)]; [unit(sd * 1.18, s - .2, Bn + .02, 3) for sd in (1, -1)]
                else:
                    tri = xo - 3 * w > 1.02 + .20
                    for sd in (1, -1): put('eco3' if tri else 'eco2', sd * (xo - (1.5 if tri else 1) * w - .02), (3 if tri else 2) * w, (-w, 0, w) if tri else (-w / 2, w / 2), .475); unit(sd * 2.05, s - .2, Bn + .02, 3)
                    put('eco3', 0, 3 * w, (-w, 0, w), .475); unit(0, s - .2, Bn + .035, 3)
            elif kd == 'biz': [put('biz', sd * (xo - .75), 1.42, (-.40, .40), .485) for sd in (1, -1)]; [unit(sd * 1.12, s - .2, Bn + .02, 2) for sd in (1, -1)]
            elif kd == 'bizw': [put('bizw', x, 1.56, (-.43, .43), .485) for x in (-(xo - .80), 0, xo - .80)]; [unit(x, s - .2, Bn + (.02 if x else .035), 2) for x in (-2.05, 0, 2.05)]
            else:
                for x, t in ((xo - .60, 1), (-(xo - .60), 0), (-.61, 1), (.61, 0)): X['inst'].append(['first', round(x, 3), round(-s, 3), t]); X['seats'].append([round(x + (-.13 if t else .13), 3), round(-s, 3), 'f', row, .485]); X['box'] += [[x - .585, -s - .99, x + .585, -s - .94, 1.3], [x - .585, -s + 1.11, x + .585, -s + 1.16, 1.3], [x - .585, -s - .6, x + .585, -s + .30, .62]] + [[x + q * .57 - .025, -s - .95, x + q * .57 + .025, -s + (1.12 if (q > 0) == bool(t) else -.05), 1.3] for q in (1, -1)]
            row += 1
    for sd in (1, -1): X['inst'].append(['jump', sd * (.62 if not wide else .3), round(-s0 - .05, 3) if not wide else round(-6.78, 3), 2]) if not wide else None
    X['inst'].append(['cart', .72 if not wide else 0, round(-(s1 - 1.15), 3) if not wide else round(-(s1 - 1.3), 3), 3])
    X['wall'] = [[round(-float(s), 2), round(C.x(float(s), .95) - .02, 3)] for s in np.linspace(s0, s1, 26)]; X['door'] = [doors[0][0], doors[0][1], round(C.x(doors[0][0], .9), 3)]; X['front'], X['aft'], X['ceil'], X['wins'] = -s0, -s1 + .72, H, [round(-float(a), 3) for a in allw]
    # lamps for the bake
    for ax in (L['aisle'] if wide else [0]):
        for a, b in runs: X['lights'] += [[ax, H + (.05 if wide else -.05), -s, 1.6] for s in np.arange(a + .5, b, 1.0)]
    cockpit(g, k, L, C, X); return X

def cockpit(g, k, L, C, X):
    ck = L['ck']; T = L['T']; S = C.S; yc = T['yc'] - T['floor']; o = -.055; F = np.array(ck['fr']); order = F[::-1]; lo = lambda a: np.interp(a, order[:, 0], order[:, 1]); hi = lambda a: np.interp(a, order[:, 0], order[:, 2]); f0 = ck['floor'] - T['floor']; gy = ck['gy'] - T['floor']; g0, g1, wall, pw = ck['g0'], ck['g1'], ck['wall'], ck['pw']; ss, sx = ck['ss'], ck['sx']; eye = (0, f0 + 1.1, -ss); g.zone = k + 'c'
    def P(s, a, sd, off=o): q = np.array(S(s, math.radians(a), off)); q[0] *= sd; q[1] -= T['floor']; return q
    amin = F[-1, 0]
    for sd in (1, -1):
        af = lambda s: math.degrees(S.ang(s, f0 - yc + 1e-3)); surf(g, 'cock_wall', np.array([[P(s, af(s) + (amin - af(s)) * t, sd) for t in np.linspace(0, 1, 9)] for s in np.linspace(g0, wall, 10)]), eye)
        aa = np.unique(np.concatenate([np.linspace(amin, 90, 22), F[1:-1, 0]])); surf(g, 'cock_wall', np.array([[P(hi(a) + (wall - hi(a)) * t, a, sd) for t in np.linspace(0, 1, 7)] for a in aa]), eye); surf(g, 'cock_wall', np.array([[P(g0 + (lo(a) - g0) * t, a, sd) for t in np.linspace(0, 1, 4)] for a in aa]), eye)
        for a0, a1 in ((F[2, 0] - 1.2, F[1, 0] + 1.2), (F[4, 0] - 1.2, F[3, 0] + 1.2), (88.6, 90)): surf(g, 'cock_wall', np.array([[P(lo(a) + (hi(a) - lo(a)) * t, a, sd) for t in np.linspace(0, 1, 5)] for a in np.linspace(a0, a1, 3)]), eye); [surf(g, 'metal_black', np.array([[P(lo(a) + (hi(a) - lo(a)) * t, a, sd, q) for q in (o, .0)] for t in np.linspace(0, 1, 5)]), eye) for a in (a0, a1)]
        for a0, a1 in ((F[1, 0], F[0, 0]), (F[3, 0], F[2, 0]), (F[5, 0], F[4, 0])):
            for f in (lo, hi): surf(g, 'metal_black', np.array([[P(f(a), a, sd, q) for q in (o, .0)] for a in np.linspace(a0, a1, 7)]), eye)
            q0, q1 = max(amin, a0), min(90, a1); G = np.array([[P(lo(a) + (hi(a) - lo(a)) * t, a, sd, -.02) for t in np.linspace(0, 1, 5)] for a in np.linspace(q0, q1, 7)]); g.grid('glass_cabin', G, flip=facing(G, eye) < 0)
    # floor, back wall
    xs = lambda s: abs(P(s, math.degrees(S.ang(s, f0 - yc + .02)), 1)[0]); G = np.array([[(q * xs(s), f0, -s) for q in np.linspace(-1, 1, 5)] for s in np.linspace(g0, wall, 6)]); surf(g, 'carpet_office', G, (0, 9, -ss)); X['ck'] = dict(floor=round(f0, 3), seat=[[q * sx, round(f0, 3), -ss] for q in (1, -1)], eye=[sx, round(f0 + 1.17, 3), -ss + .1], wall=wall)
    yt = lambda s: float(S.t(s)) + yc
    for q in (1, -1): pts = [(q * .36, f0)] + [tuple(P(wall, a, q)[:2]) for a in np.linspace(math.degrees(S.ang(wall, f0 - yc + 1e-3)), 78, 12)]; pts = [p for p in pts if abs(p[0]) >= .359]; pts.append((q * .36, pts[-1][1])); g.poly('cock_wall', [(a, b, -wall + .005) for a, b in pts], (0, 0, 1))
    g.quad('cock_wall', (-.36, f0 + 1.75, -wall + .005), (.72, 0, 0), (0, max(.05, yt(wall) - f0 - 1.75), 0))
    if f0 > .05: g.quad('ac_dado', (.36, 0, -wall), (-.72, 0, 0), (0, f0, 0))
    # glareshield and main panel
    n = 24; x = np.linspace(-1, 1, n); G = np.array([[(q * pw * (.80 + .2 * t), gy - .02 * t - .05 * abs(q) ** 3 + .015 * math.sin(t * 3), -(g0 + (g1 - .10 * q * q - g0) * t)) for t in np.linspace(0, 1, 6)] for q in x]); surf(g, 'cock_dark', G, (0, 9, -g1)); E = G[:, -1]; lip = np.stack([E, E + V(0, -.035, -.012), E + V(0, -.05, .02), E + V(0, -.045, .12)], 1); surf(g, 'cock_dark', lip, (0, gy - .3, -g1 - 1))
    py0, py1 = f0 + .34, gy - .055; tl = .28
    with g.at(0, py0, -g1, math.pi, -tl):
        h = (py1 - py0) / math.cos(tl) + .02; g.rbox('cock_panel', -pw * .92, 0, -.05, pw * .92, h, 0, .01); d = h * .70; w = d * 1.32; y = h * .22
        for x, m in ((-sx - w * .53, 'screen_pfd'), (-sx + w * .53, 'screen_nd'), (sx - w * .53, 'screen_nd'), (sx + w * .53, 'screen_pfd')): x = max(-pw * .92 + w / 2 + .02, min(pw * .92 - w / 2 - .02, x)); g.rbox('metal_black', x - w / 2 - .012, y - .012, 0, x + w / 2 + .012, y + d + .012, .008, .004); g.quad01(m, (x - w / 2, y, .0085), (w, 0, 0), (0, d, 0))
        c = 2 * (sx - w * 1.10); 
        if c > .16: g.rbox('metal_black', -c / 2, y - .012, 0, c / 2, y + d + .012, .008, .004); g.quad01('screen_eicas', (-c / 2 + .012, y, .0085), (c - .024, 0, 0), (0, d, 0))
        for i in range(26): x = -pw * .85 + i * pw * 1.7 / 25; g.cyl('plastic_grey', x, h * .07, 0, .008, h * .07 + .001, 8) if False else None; g.rbox('vc', x - .012, h * .05, 0, x + .012, h * .12, .010, .002) if i % 3 else g.rbox('emit_green', x - .010, h * .07, 0, x + .010, h * .09, .004, .001)
    # autopilot panel under the glareshield lip
    g.rbox('cock_panel', -.44, gy - .085, -g1 + .02 - .10, .44, gy - .012, -g1 + .02 + .0, .008) if False else None
    with g.at(0, gy - .062, -g1 - .028, 0, 0, 0):
        g.rbox('cock_panel', -.42, -.035, .0, .42, .035, .05, .006)
        with g.at(0, 0, 0, math.pi):
            for i in range(5): x = -.34 + i * .17; g.rbox('gloss_black', x - .05, .006, -.002, x + .05, .028, .003, .002); g.rbox('emit_amber', x - .036, .011, .003, x + .036, .023, .0036, .0004)
            for i in range(5):
                with g.at(-.34 + i * .17, -.014, 0, 0, math.pi / 2): g.cyl('plastic_grey', 0, 0, 0, .011, .022, 12)
    # pedestal with thrust levers, radios, flight management screens
    pz0, pz1 = -ss - .10, -g1 + .06; ph = f0 + .50; g.rbox('cock_panel', -.19, f0, pz0, .19, ph, pz1, .02)
    with g.at(0, ph, 0):
        L_ = pz1 - pz0; a = pz1 - .06
        for sd in (-1, 1): g.rbox('gloss_black', sd * .095 - .075, 0, a - .17, sd * .095 + .075, .006, a, .003); g.quad01('screen_fms', (sd * .095 + .066, .0065, a - .11), (-.132, 0, 0), (0, 0, .10)); [g.rbox('plastic_grey', sd * .095 - .066 + i * .022, .006, a - .16 + j * .015, sd * .095 - .05 + i * .022, .010, a - .149 + j * .015, .001) for i in range(6) for j in range(3)]
        m = a - .33; g.rbox('metal_black', -.12, 0, m - .12, .12, .03, m + .12, .012)
        for sd in (-1, 1): g.rod('aluminium', (sd * .035, .0, m), (sd * .035, .15, m + .05), .009, 8); g.rbox('plastic_white', sd * .035 - .03, .14, m + .025, sd * .035 + .03, .18, m + .085, .012)
        g.rod('aluminium', (.10, 0, m - .02), (.10, .09, m - .05), .007, 8); g.rbox('plastic_white', .08, .085, m - .065, .12, .105, m - .035, .006); g.rod('aluminium', (-.10, 0, m), (-.10, .08, m - .06), .007, 8); g.rbox('plastic_grey', -.12, .075, m - .08, -.08, .10, m - .045, .006)
        for i in range(3): z = m - .20 - i * .10; g.rbox('gloss_black', -.16, 0, z - .04, -.02, .005, z + .03, .003); g.rbox('emit_amber', -.145, .005, z - .008, -.045, .0056, z + .012, .0003); [g.cyl('plastic_grey', .04 + j * .045, 0, z, .012, .022, 12) for j in range(3)]
    # overhead panel
    ow = ck['ow']; sa, sb = hi(90) + .10, min(wall - .12, hi(90) + .95); ya, yb = yt(sa) - .075, yt(sb) - .075; an = math.atan2(yb - ya, sb - sa); ln = math.hypot(yb - ya, sb - sa)
    with g.at(0, ya, -sa, 0, an):         # local -z runs aft and up
        g.rbox('cock_panel', -ow, -.03, -ln, ow, .03, 0, .012); r = random.Random(9)
        for j in range(int(ln / .062)):
            for i in range(int(2 * ow / .062)):
                x, z = -ow + .045 + i * .062, -.05 - j * .062; t = r.random()
                if abs(x) > ow - .02 or z < -ln + .03: continue
                if t < .34: g.rbox('gloss_black', x - .018, -.036, z - .014, x + .018, -.03, z + .014, .002); g.rbox(r.choice(['emit_green', 'emit_amber', 'emit_blue', 'plastic_white', 'plastic_white']), x - .011, -.0366, z - .005, x + .011, -.036, z + .003, .0002)
                elif t < .66: g.rod('steel', (x, -.03, z), (x + r.uniform(-.006, .006), -.055, z + r.choice((-.01, .01))), .004, 6); g.cyl('metal_black', x, -.034, z, .009, -.03, 8)
                elif t < .84: g.cyl('plastic_grey', x, -.05, z, .012, -.03, 12)
    # seats, sidesticks, side consoles
    for sd in (1, -1):
        with g.at(sd * sx, f0, -ss):
            cushion(g, 'leather_black', [(.24, .42), (.26, .36), (.20, .31), (-.22, .30), (-.24, .40), (-.05, .405)], -.22, .22, .05); cushion(g, 'fabric_sand', [(-.12, .39), (-.15, .60), (-.22, .92), (-.27, .94), (-.30, .90), (-.25, .62), (-.21, .38)], -.21, .21, .05); cushion(g, 'fabric_sand', [(-.185, .95), (-.20, 1.10), (-.24, 1.13), (-.28, 1.10), (-.275, .96)], -.13, .13, .04); g.rbox('plastic_grey', -.18, .05, -.2, .18, .31, .18, .03); g.rbox('metal_black', -.24, .0, -.26, .24, .05, .24, .01)
            for q in (-1, 1): g.rbox('leather_black', q * .265 - .03, .60, -.22, q * .265 + .03, .64, .10, .015); g.rod('metal_black', (q * .265, .60, -.2), (q * .23, .42, -.2), .012, 8)
        xc = sd * (min(xs(ss), pw * 1.05) - .13); g.rbox('cock_panel', xc - .13, f0, -ss - .35, xc + .13, f0 + .56, -g1 - .10, .03); q = (xc - sd * .02, f0 + .56, -ss + .30); g.cyl('metal_black', q[0], q[1], q[2], .05, q[1] + .015, 18); g.rod('metal_black', q, (q[0], q[1] + .10, q[2] - .01), .012, 8); g.rod('plastic_black', (q[0], q[1] + .06, q[2]), (q[0], q[1] + .17, q[2] - .025), .020, 12); g.rbox('paint_red', q[0] - .008, q[1] + .15, q[2] - .05, q[0] + .008, q[1] + .165, q[2] - .035, .004)
    X['box'] += [[-pw, -g1 - .02, pw, -g0, 2], [-.2, pz0, .2, pz1, .6]] + [[q * sx - .26, -ss - .30, q * sx + .26, -ss + .25, .5] for q in (1, -1)]; X['ckbox'] = 4

def make():
    g = Geo(); seats(g); X = {k: cabin(g, k) for k in 'nw'}; return g, X
def write(g, X, ao=None):
    ms = []
    for (zone, mat, lm), b in sorted(g.bufs.items()):
        d = b.cat()
        if ao is not None and (zone, mat) in ao: d['c'] = np.repeat(ao[(zone, mat)][:, None], 3, 1)
        ms.append((f'{zone}|{mat}', mat, d))
    import mats; mats.export(ROOT + '/src/data/materials.json'); os.makedirs(TMP, exist_ok=True); write_glb(TMP + '/cabin.glb', ms); json.dump(X, open(OUT + '/cabin.json', 'w'), separators=(',', ':'), default=float); t = {}
    for m in ms: z = m[0].split('|')[0]; t[z] = t.get(z, 0) + len(m[2]['i']) // 3
    print('tris', t, 'seats', {k: len(v['seats']) for k, v in X.items()}); subprocess.run(['node', ROOT + '/pipeline/tools/pack.mjs', TMP + '/cabin.glb', OUT + '/cabin.amb'], check=True)
if __name__ == '__main__':
    if sys.argv[1:] == ['bake']: from cabin_bake import bake; bake()
    else: write(*make())
