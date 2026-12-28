"""Two airliners, lofted from profile curves. Local axes: nose tip at z=0, tail towards -z, port side +x, wheels on y=0.
Writes aircraft.amb (meshes named <type><lod>:<part>|<material>) and aircraft.json (dimensions, doors, gear, light positions)."""
import json, math, os, subprocess, sys
import numpy as np
from scipy.interpolate import PchipInterpolator as PC
from geo import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = ROOT + '/public/assets/world'; TMP = ROOT + '/pipeline/out'
N = dict(k='n', L=37.57, yc=3.95, floor=3.40,
    top=[(0, -.62), (.02, -.50), (.08, -.40), (.2, -.27), (.45, -.08), (.9, .16), (1.5, .44), (2.0, .80), (2.6, 1.22), (3.2, 1.56), (4.0, 1.83), (5.0, 1.99), (6.2, 2.07), (26, 2.07), (30, 2.03), (34, 1.82), (36.4, 1.55), (37.57, 1.36)],
    bot=[(0, -.62), (.02, -.75), (.08, -.87), (.2, -1.0), (.45, -1.18), (.9, -1.42), (1.5, -1.63), (2.5, -1.84), (3.6, -1.98), (5.2, -2.07), (23.5, -2.07), (25.5, -1.97), (28, -1.55), (31, -.72), (34, .12), (36.4, .72), (37.57, .96)],
    wid=[(0, 0), (.02, .14), (.08, .28), (.2, .43), (.45, .65), (.9, .92), (1.5, 1.2), (2.5, 1.53), (3.6, 1.77), (5.0, 1.92), (6.4, 1.975), (24, 1.975), (27, 1.90), (30, 1.60), (33, 1.10), (36, .52), (37.57, .20)],
    wing=[(0, 11.3, 7.2, -1.28, .15, 0), (1.9, 12.2, 6.2, -1.22, .15, 0), (6.4, 14.52, 3.85, -.82, .12, 0), (11.5, 17.15, 2.72, -.36, .11, 0), (16.6, 19.78, 1.62, .12, .10, 0), (17.15, 20.10, 1.45, .24, .09, .35), (17.55, 20.50, 1.20, .62, .085, 1.0), (17.78, 21.00, .92, 1.25, .08, 1.28), (17.95, 21.75, .50, 2.35, .08, 1.33)],
    eng=dict(x=5.75, y=1.52, s=11.7, r=1.24, L=4.6), hs=[(0, 31.3, 4.2, .95, .11, 0), (.5, 31.6, 3.9, .98, .11, 0), (6.2, 34.9, 1.45, 1.55, .09, 0)], vs=[(1.55, 28.6, 6.9), (2.1, 29.9, 5.8), (5.0, 32.3, 3.95), (7.65, 34.5, 2.25), (7.85, 34.85, 1.75)],
    ng=5.07, mg=(17.75, 3.795), wr=.58, nr=.38, bogie=1, win=(6.4, 30.6, .533), wh=(.13, .56, .24, .36), door=[(5.02, .83, 1.86, 'p'), (31.35, .76, 1.8, 'p')], exits=[(14.7, .5, 1.0), (15.55, .5, 1.0)], cargo=[(8.9, 1.82, 1.24), (23.0, 1.82, 1.2)], sill=3.40)
W_ = dict(k='w', L=66.8, yc=5.75, floor=5.02,
    top=[(0, -.95), (.03, -.76), (.12, -.60), (.35, -.36), (.8, -.03), (1.5, .36), (2.3, .74), (3.0, 1.16), (4.0, 1.78), (5.0, 2.24), (6.4, 2.66), (8.2, 2.93), (10.2, 3.05), (46, 3.05), (53, 2.98), (60, 2.62), (64.4, 2.18), (66.8, 1.8)],
    bot=[(0, -.95), (.03, -1.14), (.12, -1.31), (.35, -1.56), (.8, -1.86), (1.5, -2.15), (2.5, -2.42), (4.0, -2.70), (6.2, -2.94), (8.5, -3.05), (43, -3.05), (47, -2.86), (52, -2.10), (57, -.98), (62, .22), (66.8, 1.18)],
    wid=[(0, 0), (.03, .20), (.12, .40), (.35, .68), (.8, 1.05), (1.5, 1.47), (2.5, 1.91), (4.0, 2.38), (6.2, 2.76), (8.5, 2.94), (10.5, 2.98), (44, 2.98), (49, 2.86), (54, 2.40), (59, 1.66), (64, .76), (66.8, .28)],
    wing=[(0, 19.4, 13.6, -1.95, .14, 0), (2.9, 21.6, 11.6, -1.85, .14, 0), (10.4, 27.2, 7.1, -1.0, .115, 0), (18.5, 32.5, 5.1, .0, .105, 0), (27.6, 38.4, 3.0, 1.35, .10, 0), (29.6, 40.0, 2.45, 1.82, .09, .25), (31.2, 41.7, 1.75, 2.55, .085, .55), (32.1, 43.3, .95, 3.35, .08, .8), (32.45, 44.6, .35, 3.95, .08, .95)],
    eng=dict(x=10.4, y=2.45, s=21.5, r=1.93, L=6.9), hs=[(0, 54.6, 7.8, 1.25, .11, 0), (1.0, 55.2, 7.3, 1.32, .11, 0), (9.6, 61.0, 2.5, 2.35, .09, 0)], vs=[(2.3, 50.4, 11.2), (3.2, 52.4, 9.6), (7.0, 56.3, 6.7), (11.0, 60.2, 3.8), (11.35, 60.9, 2.9)],
    ng=6.3, mg=(33.6, 5.3), wr=.70, nr=.53, bogie=2, win=(9.4, 56.6, .635), wh=(.20, .72, .27, .42), door=[(7.55, 1.07, 1.98, 'p'), (18.9, 1.07, 1.98, 'p'), (38.6, 1.07, 1.98, 'p'), (54.0, 1.07, 1.98, 'p')], exits=[], cargo=[(12.4, 2.9, 1.75), (43.5, 2.9, 1.75)], sill=5.02)
TYPES = dict(n=N, w=W_)

class Skin:
    """Fuselage surface: s metres aft of the nose, a angle (0 = port horizontal, 90 deg = crown)."""
    def __init__(self, T): f = lambda k: PC(*np.array(T[k]).T); self.t, self.b, self.w, self.T = f('top'), f('bot'), f('wid'), T
    def __call__(self, s, a, o=0.0):
        s = np.clip(np.asarray(s, float), 0, self.T['L']); t, b, w = self.t(s), self.b(s), self.w(s); c, r = (t + b) / 2, (t - b) / 2; return np.stack(np.broadcast_arrays((w + o) * np.cos(a), self.T['yc'] + c + (r + o) * np.sin(a), -s), -1)
    def ang(self, s, y):      # angle on the port side whose height above the reference line is y
        t, b = self.t(s), self.b(s); return np.arcsin(np.clip((y - (t + b) / 2) / ((t - b) / 2 + 1e-9), -1, 1))
def patch(g, mat, S, s0, s1, a0, a1, o, ns=6, na=8, taper=None, round_=0, side=1, down=True):
    """Piece of skin, slightly raised. taper(u, v) may warp the corners; corners can be rounded."""
    u, v = np.linspace(0, 1, ns), np.linspace(0, 1, na); U, V_ = np.meshgrid(u, v, indexing='ij'); s = s0 + (s1 - s0) * U; a = a0 + (a1 - a0) * V_
    if taper: s, a = taper(U, V_)
    P = S(s, a, o); P[..., 0] *= side; g.grid(mat, P, flip=(side < 0) != down, uv=np.stack([U, V_], 2))
def pill(g, mat, S, sc, yc, w, h, o, side, n=14, rim=None):
    """Rounded window on the skin."""
    q = np.linspace(0, 2 * math.pi, n + 1)[:-1]; e = 3.2; cx = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** (2 / e) * w / 2; cy = np.sign(np.sin(q)) * np.abs(np.sin(q)) ** (2 / e) * h / 2
    def ring(k, oo): s = sc + cx * k; P = S(s, S.ang(s, yc + cy * k), oo); P[:, 0] *= side; return P
    c = S(sc, S.ang(sc, yc), o); c = c * V(side, 1, 1); R = ring(1, o); nn = norm(V(side, .15, 0)); P = np.vstack([c[None], R]); idx = [[0, i + 1, (i + 1) % n + 1] if side > 0 else [0, (i + 1) % n + 1, i + 1] for i in range(n)]; g._emit(mat, P, np.repeat(nn[None], n + 1, 0), np.zeros((n + 1, 2)), idx)
    if rim: A, B = ring(1.0, o + .003), ring(1.18, o - .001); P = np.stack([np.vstack([A, A[:1]]), np.vstack([B, B[:1]])], 1); g.grid(rim, P, flip=side > 0)
def foil(n=14, t=.12, camber=.018):
    x = .5 * (1 - np.cos(np.linspace(0, math.pi, n))); yt = 5 * t * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); yc = camber * 4 * x * (1 - x) * (1 - .3 * x); return np.concatenate([np.stack([x[::-1], (yc + yt)[::-1]], 1), np.stack([x[1:], (yc - yt)[1:]], 1)])
def surface(g, mat, secs, yc, n=14, sub=4, side=1, camber=.018, tip=True, zone=None):
    """Loft wing-like sections (x, s, chord, y, t/c, cant)."""
    A = np.array(secs, float); q = np.linspace(0, len(A) - 1, (len(A) - 1) * sub + 1); i = np.minimum(q.astype(int), len(A) - 2); f = (q - i)[:, None]; B = A[i] * (1 - f) + A[i + 1] * f; F = [foil(n, b[4], camber) for b in B]
    P = np.array([[(side * (b[0] - math.sin(b[5]) * p[1] * b[2]), yc + b[3] + math.cos(b[5]) * p[1] * b[2], -(b[1] + p[0] * b[2])) for p in fo] for b, fo in zip(B, F)]); uv = np.stack([np.abs(P[..., 2]), np.abs(P[..., 0]) + P[..., 1] * .5], 2); g.grid(mat, P, uv=uv, flip=side > 0)
    if tip: m = len(F[0]) // 2; a = P[-1]; L = np.stack([a[:m + 1], a[::-1][:m + 1]], 1); g.grid(mat, L, flip=side < 0)
    return P
def spin(g, mat, prof, x, y, seg, fl=1, a0=0, a1=2 * math.pi, uvs=1):
    """Revolve (r, s) about a fore-aft axis at (x, y)."""
    for part in split_profile(prof, 32):
        r = np.array(part, float); t = np.linspace(a0, a1, seg + 1); P = np.stack([x + r[:, None, 0] * np.cos(t), y + r[:, None, 0] * np.sin(t), -np.repeat(r[:, 1:2], seg + 1, 1)], 2); g.grid(mat, P)

def build(g, T, lod):
    k = T['k']; S = Skin(T); hi = lod == 0; Z = lambda p: g.z(f'{k}{lod}:{p}'); L = T['L']; yc = T['yc']
    # ---- fuselage skin, u along the body, v around it starting at the keel
    ss = np.unique(np.concatenate([[0, .02, .05, .1, .2, .35, .55, .8, 1.1], np.linspace(1.5, T['wid'][10][0], 14 if hi else 6), np.linspace(T['wid'][10][0], T['wid'][11][0], 16 if hi else 5), np.linspace(T['wid'][11][0], L, 26 if hi else 9)])); aa = np.linspace(-math.pi / 2, 1.5 * math.pi, 65 if hi else 25)
    SS, AA = np.meshgrid(ss, aa, indexing='ij'); P = S(SS, AA); uv = np.stack([SS / L, (AA + math.pi / 2) / (2 * math.pi)], 2)
    with Z('body'): g.grid('ac_body', P, uv=uv, closed_v=True)
    with Z('fix'):
        e = S(np.full(17, L), np.linspace(0, 2 * math.pi, 17)); g.poly('metal_black', [tuple(p) for p in e[:-1]], (0, 0, -1)) if hi else None
        # wing to body fairing
        root, c = T['wing'][1][1], T['wing'][1][2]; fs = np.linspace(root - c * .32, root + c * 1.45, 22 if hi else 9); r0 = T['wid'][10][1]; pr = np.sin(np.clip((fs - fs[0]) / (fs[-1] - fs[0]), 0, 1) * math.pi) ** .55; aa = np.linspace(math.radians(188), math.radians(352), 21 if hi else 9)
        G = np.array([[(np.cos(a) * r0 * (.93 + .17 * p), yc + np.sin(a) * abs(T['bot'][12][1]) * (.93 + .25 * p) , -s) for a in aa] for s, p in zip(fs, pr)]); g.grid('ac_white', G)
        # wings, winglets, stabilisers
        for sd in (1, -1):
            surface(g, 'ac_wing', T['wing'][:5], yc, 14 if hi else 7, 5 if hi else 1, sd, tip=False); surface(g, 'ac_tail', T['wing'][4:], yc, 14 if hi else 7, 4 if hi else 1, sd)
            surface(g, 'ac_white', T['hs'], yc, 10 if hi else 6, 3 if hi else 1, sd, camber=0)
            # flap track fairings, control surface gaps, static wicks
            if hi:
                tipi = 4; W = np.array(T['wing'][1:tipi + 1]); f = lambda x, j: np.interp(x, W[:, 0], W[:, j])
                for q in ((.21, .40, .60, .78) if k == 'w' else (.24, .45, .68)):
                    x = W[0, 0] + (W[-1, 0] - W[0, 0]) * q; c = f(x, 2); s0, y0 = f(x, 1) + c * .52, yc + f(x, 3) - c * .062; ln = (3.1 if k == 'n' else 5.6) * (1.15 - q * .5); w = .17 if k == 'n' else .27
                    r = np.linspace(0, 1, 11); G = np.array([[(sd * x + np.cos(a) * w * math.sin(math.pi * min(1, t * 1.02 + .02)) ** .6, y0 - .06 - .25 * w * t * 2 + np.sin(a) * w * 1.35 * math.sin(math.pi * min(1, t * 1.02 + .02)) ** .6, -(s0 + ln * t)) for a in np.linspace(0, 2 * math.pi, 13)] for t in r]); g.grid('ac_white', G, closed_v=True)
                for a, b, c0, c1 in ((.02, .62, .70, .985), (.66, .97, .74, .985)):      # flaps and ailerons outlined on the upper skin
                    for q0, q1, m in ((c0, c0 + .008, 0),):
                        xs = np.linspace(W[0, 0] + (W[-1, 0] - W[0, 0]) * a, W[0, 0] + (W[-1, 0] - W[0, 0]) * b, 14); fo = foil(40, .12); up = fo[:40][::-1]
                        yy = lambda x, q: yc + f(x, 3) + np.interp(q, up[:, 0], up[:, 1] / .12 * 1) * f(x, 4) * f(x, 2) * 1.0 + .006; G = np.array([[(sd * x, yy(x, q), -(f(x, 1) + q * f(x, 2))) for q in (q0, q1)] for x in xs]); g.grid('ac_gap', G, flip=sd < 0)
                    for x in (W[0, 0] + (W[-1, 0] - W[0, 0]) * a, W[0, 0] + (W[-1, 0] - W[0, 0]) * b): G = np.array([[(sd * (x + d), yc + f(x, 3) + np.interp(q, up[:, 0], up[:, 1] / .12) * f(x, 4) * f(x, 2) + .006, -(f(x, 1) + q * f(x, 2))) for d in (0, .025)] for q in np.linspace(c0, c1, 5)]); g.grid('ac_gap', G, flip=sd > 0)
        # fin
        V0 = np.array(T['vs'], float); F = foil(12 if hi else 7, .105, 0); B = [V0[0] * (1 - t) + V0[1] * t if j == 0 else V0[j] * (1 - t) + V0[j + 1] * t for j in range(len(V0) - 1) for t in (np.linspace(0, 1, 4)[:-1] if hi else (0,))] + [V0[-1]]
    with Z('fin'):
        P = np.array([[(p[1] * b[2], yc + b[0], -(b[1] + p[0] * b[2])) for p in F] for b in B]); s0, s1, h0, h1 = V0[0, 1], V0[-1, 1] + V0[-1, 2] + 1, V0[0, 0], V0[-1, 0]; uv = np.stack([(-P[..., 2] - s0) / (s1 - s0), (P[..., 1] - yc - h0) / (h1 - h0)], 2); g.grid('ac_fin', P, uv=uv); m = len(F) // 2; g.grid('ac_tail', np.stack([P[-1][:m + 1], P[-1][::-1][:m + 1]], 1), flip=True)
    # ---- cockpit glass and cabin windows
    with Z('glass'):
        if k == 'n': fr = [((1.60, 2.42), (1.66, 2.50), 90.8, 60), ((1.72, 2.52), (2.18, 2.86), 58, 34), ((2.24, 2.90), (3.02, 3.22), 33, 13)]
        else: fr = [((2.40, 3.42), (2.50, 3.52), 90.8, 62), ((2.56, 3.55), (3.10, 3.98), 60, 37), ((3.18, 4.02), (4.10, 4.52), 36, 16)]
        for (a0, a1), (b0, b1), d0, d1 in fr:
            for sd in (1, -1):
                d0r, d1r = math.radians(d0 + .4), math.radians(d1); tp = lambda U, V_: ((a0 + (b0 - a0) * V_) * (1 - U) + (a1 + (b1 - a1) * V_) * U, d0r + (d1r - d0r) * V_)
                patch(g, 'ac_screen', S, 0, 1, 0, 1, .006, 5, 8, tp, side=sd)
                if hi: tq = lambda U, V_: tp(U * 1.10 - .05, V_ * 1.06 - .03); patch(g, 'metal_black', S, 0, 1, 0, 1, .003, 5, 8, tq, side=sd)
        s0, s1, p = T['win']; y, h, w = T['wh'][1], T['wh'][3], T['wh'][2]; skip = [(d[0], d[1] * .5 + .3) for d in T['door']]
        for s in np.arange(s0, s1, p if hi else p):
            if any(abs(s - q[0]) < q[1] for q in skip): continue
            for sd in (1, -1): pill(g, 'ac_window', S, s, y, w, h, .004, sd, 12 if hi else 4, 'ac_rim' if hi else None)
    # ---- engines
    E = T['eng']; r, l, s0 = E['r'], E['L'], E['s']; sg = 48 if hi else 16
    for sd, nm in ((1, 'L'), (-1, 'R')):
        x, y = sd * E['x'], E['y']
        with Z('fix'):
            lip = [(r * .86, .16 * r), (r * .885, .045 * r), (r * .93, 0), (r * .975, .035 * r), (r * 1.015, .16 * r)]
            spin(g, 'ac_lip', lip, x, y, sg, -1); spin(g, 'ac_nacelle', [(r * 1.015, .16 * r), (r * 1.075, .5 * r), (r * 1.09, l * .33), (r * 1.04, l * .52), (r * .93, l * .70), (r * .90, l * .705), (r * .90, l * .60)], x, y, sg, -1); spin(g, 'ac_duct', [(r * .80, l * .30), (r * .82, .5 * r), (r * .86, .16 * r)], x, y, sg, -1)
            spin(g, 'steel_dark', [(0, l * .31), (r * .8, l * .31)], x, y, sg, -1)
            spin(g, 'ac_core', [(r * .70, l * .55), (r * .66, l * .70), (r * .50, l * .87), (r * .47, l * .88), (r * .47, l * .8)], x, y, sg, -1); spin(g, 'steel_dark', [(r * .36, l * .8), (r * .27, l * .92), (r * .07, l * 1.05), (0, l * 1.055)], x, y, sg, -1); spin(g, 'metal_black', [(r * .92, l * .62), (r * .3, l * .62)], x, y, sg, -1)
            # pylon
            wr = np.array(T['wing']); yy = yc + np.interp(E['x'], wr[:5, 0], wr[:5, 3]); sw = np.interp(E['x'], wr[:5, 0], wr[:5, 1]); hw = .16 * r
            for q in (1, -1): Q = [(x + q * hw, y + r * .75, -(s0 + l * .22)), (x + q * hw, y + r * 1.05, -(s0 + l * .2)), (x + q * hw, yy + .12, -(sw + .3)), (x + q * hw, yy - .1, -(sw + 2.6 * r)), (x + q * hw * .3, y + r * .42, -(s0 + l * 1.02)), (x + q * hw, y + r * .5, -(s0 + l * .6))]; g.poly('ac_white', Q, (q, 0, 0))
            g.poly('ac_white', [(x - hw, y + r * 1.05, -(s0 + l * .2)), (x + hw, y + r * 1.05, -(s0 + l * .2)), (x + hw, yy + .12, -(sw + .3)), (x - hw, yy + .12, -(sw + .3))], (0, .9, .4))
        # shift the nacelle profile: spin() uses s from 0, so move by s0
    # ---- fans (origin at the hub, turned at runtime)
    with Z('fan'):
        nb = (24 if k == 'n' else 22) if hi else 10; g.lathe if False else None
        spin(g, 'metal_black', [(0, -.42 * r), (.06 * r, -.40 * r), (.16 * r, -.26 * r), (.25 * r, 0), (.25 * r, .12 * r)], 0, 0, 24 if hi else 10, -1)
        if hi: 
            t = np.linspace(0, 1, 26); a = t * 5.2; rr = (.05 + .17 * t) * r; zz = -(-.41 + .33 * t ** 1.3) * r + .012; G = np.array([[(np.cos(q) * (R + d), np.sin(q) * (R + d), z) for d in (0, .022 * r)] for q, R, z in zip(a, rr, zz)]); g.grid('mark_white_s', G, two=True)
        for i in range(nb):
            a = i * 2 * math.pi / nb; G = []
            for q in np.linspace(0, 1, 6 if hi else 2):
                R = (.22 + .60 * q) * r; tw = math.radians(28 + 36 * q); c = (.17 + .13 * math.sin(q * 2.2)) * r; sweep = .10 * r * q * q; ca, sa = math.cos(a), math.sin(a); G.append([(ca * R - sa * (d * c * math.sin(tw)), sa * R + ca * (d * c * math.sin(tw)), -(d * c * math.cos(tw) + sweep + .02)) for d in (-.5, 0, .5)])
            g.grid('ac_blade', np.array(G), two=True)
    # ---- landing gear, one zone per leg so each can retract
    def wheel(x, y, z, rad, w):
        with g.at(x, y, z, 0, 0, -math.pi / 2): 
            n = 28 if hi else 10; g.lathe('rubber', [(rad * .55, -w / 2), (rad * .9, -w / 2), (rad, -w * .3), (rad, w * .3), (rad * .9, w / 2), (rad * .55, w / 2)], n); g.lathe('ac_hub', [(0, -w * .34), (rad * .3, -w * .36), (rad * .55, -w * .5)], n); g.lathe('ac_hub', [(rad * .55, w * .5), (rad * .3, w * .36), (0, w * .34)], n)
    with Z('gearN'):
        nr, s = T['nr'], T['ng']; top = yc + float(S.b(s)) + .3; g.rod('ac_strut', (0, nr, -s), (0, top, -s + .12), .075 * nr / .38, 14); g.rod('chrome', (0, nr, -s), (0, nr + .55, -s + .03), .05 * nr / .38, 12); g.rod('ac_strut', (-.3, nr, -s), (.3, nr, -s), .05, 10); [wheel(q * .25 * nr / .38, nr, -s, nr, .22 * nr / .38) for q in (-1, 1)]; g.rod('ac_strut', (0, nr + .9, -s + .1), (0, top, -s - 1.0), .04, 8)
        for q in (-1, 1): g.box('ac_white', q * .36 - .015, top - .85, -s - .6, q * .36 + .015, top - .1, -s + .75); g.cyl('steel', q * .16, nr + .95, -s + .16, .001, nr + .96, 6) if False else None
        with g.at(0, nr + 1.0, -s + .2, 0, math.pi / 2): g.cyl('metal_black', 0, -.06, 0, .12, .04, 16); g.lathe('emit_white', [(.1, .045), (0, .045)], 14) if False else None
    for sd, nm in ((1, 'gearL'), (-1, 'gearR')):
        with Z(nm):
            s, x = T['mg']; x *= sd; wr = T['wr']; top = yc - 1.0; g.rod('ac_strut', (x, wr, -s), (x + sd * .1, top, -s), .13 * wr / .58, 16); g.rod('chrome', (x, wr, -s), (x, wr + .75, -s), .09 * wr / .58, 14); g.rod('ac_strut', (x, wr + 1.0, -s), (x - sd * 1.6, top, -s), .06, 10); g.box('ac_white', x + sd * .33 - .02, wr + .55, -s - .55, x + sd * .33 + .02, top + .05, -s + .55)
            if T['bogie'] == 1: [wheel(x + q * .465, wr, -s, wr, .42) for q in (-1, 1)]; g.rod('ac_strut', (x - .5, wr, -s), (x + .5, wr, -s), .08, 10)
            else:
                g.rod('ac_strut', (x, wr, -s - 1.02), (x, wr, -s + 1.02), .14, 12)
                for zz in (-1.02, 1.02): [wheel(x + q * .87, wr, -s + zz, wr, .52) for q in (-1, 1)]; g.rod('ac_strut', (x - .9, wr, -s + zz), (x + .9, wr, -s + zz), .09, 10)
            for j in range(3): g.rod('metal_black', (x + .07 * sd, wr + .1 + j * .1, -s + .15), (x + .07 * sd, top - .2, -s + .15 + j * .04), .014, 5) if hi else None
    # ---- details, doors, lights
    if hi:
        with Z('fix'):
            for s, h in ((L * .22, .34), (L * .36, .42)): P = [(0, yc + float(S.t(s)) - .02, -s), (0, yc + float(S.t(s)) - .02, -s - .5), (0, yc + float(S.t(s)) + h, -s - .55), (0, yc + float(S.t(s)) + h, -s - .32)]; [g.poly('ac_white', [(q * .02, *p[1:]) for p in P], (q, 0, 0)) for q in (1, -1)]
            for s in (L * .3, L * .55): P = [(0, yc + float(S.b(s)) + .02, -s), (0, yc + float(S.b(s)) + .02, -s - .4), (0, yc + float(S.b(s)) - .36, -s - .5), (0, yc + float(S.b(s)) - .36, -s - .3)]; [g.poly('ac_white', [(q * .02, *p[1:]) for p in P], (q, 0, 0)) for q in (1, -1)]
            for sd in (1, -1):
                for s, y in ((T['door'][0][0] - 2.2 * (1 if k == 'n' else 1.4), -.45), (T['door'][0][0] - 1.9 * (1 if k == 'n' else 1.4), -.75)): p = S(s, S.ang(s, y)); p[0] *= sd; g.rod('chrome', p, (p[0] + sd * .12, p[1] - .03, p[2]), .012, 6); g.rod('chrome', (p[0] + sd * .12, p[1] - .03, p[2] - .05), (p[0] + sd * .12, p[1] - .03, p[2] + .16), .012, 6)
        for i, (s, w, h, sd) in enumerate(T['door']):      # opening door leaves, hinged forward at runtime
            for side, q in ((1, 'P'), (-1, 'S')):
                with Z(f'door{q}{i}'):
                    fl = T['sill'] - yc; ss = np.linspace(s - w / 2, s + w / 2, 7); hh = np.linspace(fl, fl + h, 14); G = np.array([[S(a, S.ang(a, b), .012) for b in hh] for a in ss]); G[..., 0] *= side; uv = np.array([[(a / L, (S.ang(a, b) + math.pi / 2) / (2 * math.pi) if side > 0 else (1.5 * math.pi - S.ang(a, b)) / (2 * math.pi)) for b in hh] for a in ss]); g.grid('ac_body', G, uv=uv, flip=side < 0); I = G.copy(); I[..., 0] -= side * .13; g.grid('panel_white', I, flip=side > 0)
                    for a, b in ((G[0], I[0]), (I[-1], G[-1]), (I[:, 0], G[:, 0]), (G[:, -1], I[:, -1])): g.grid('rubber', np.stack([a, b], 1), two=True)
                    c = S(s, S.ang(s, fl + h * .72), .016) * V(side, 1, 1); g.rbox('metal_black', c[0] - .02, c[1] - .16, c[2] - .1, c[0] + .004, c[1] + .16, c[2] + .1, .01) if False else None; m = I[3, 5]; g.rod('steel', (m[0] - side * .06, m[1], m[2] - .22), (m[0] - side * .06, m[1], m[2] + .22), .022, 8); g.rbox('plastic_grey', min(m[0], m[0] - side * .16), T['sill'] + .1, m[2] - .3, max(m[0], m[0] - side * .16), T['sill'] + .62, m[2] + .3, .04)
def shift_engines(g):
    pass

def main():
    g = Geo(); meta = {}
    global spin; base = spin
    for T in TYPES.values():
        for lod in (0, 1):
            def eng_spin(gg, mat, prof, x, y, seg, fl=1, **k): return base(gg, mat, [(r, s + (T['eng']['s'] if abs(x) > 1 else 0)) for r, s in prof], x, y, seg, fl, **k)
            spin = eng_spin; build(g, T, lod)
        S = Skin(T); w = np.array(T['wing']); tip = w[-1]
        meta[T['k']] = dict(L=T['L'], yc=T['yc'], floor=T['floor'], sill=T['sill'], span=float(tip[0] * 2), hw=T['wid'][10][1], doors=[dict(z=-d[0], w=d[1], h=d[2], x=float(S(d[0], S.ang(d[0], T['sill'] - T['yc'] + .9))[0])) for d in T['door']], cargo=[dict(z=-c[0], w=c[1], h=c[2]) for c in T['cargo']], eng=dict(x=T['eng']['x'], y=T['eng']['y'], z=-(T['eng']['s'] + T['eng']['L'] * .24), r=T['eng']['r'], back=-(T['eng']['s'] + T['eng']['L'])), gear=dict(n=-T['ng'], m=-T['mg'][0], mx=T['mg'][1], wr=T['wr'], nr=T['nr'], top=T['yc'] - 1.0, ntop=float(T['yc'] + S.b(T['ng']) + .3)), tip=[float(w[4][0]), float(T['yc'] + w[4][3]), float(-w[4][1] - .2)], fin=[0, T['yc'] + T['vs'][-1][0], -(T['vs'][-1][1])], tail=[0, T['yc'] + 1.2, -T['L']], top=[0, float(T['yc'] + S.t(T['L'] * .4)), -T['L'] * .4], bot=[0, float(T['yc'] + S.b(T['L'] * .45)), -T['L'] * .45], win=T['win'], wh=T['wh'], vs=[T['vs'][0][1], T['vs'][-1][1] + T['vs'][-1][2] + 1, T['vs'][0][0], T['vs'][-1][0]])
    ms = []
    for (zone, mat, lm), b in sorted(g.bufs.items()): d = b.cat(); ms.append((f'{zone}|{mat}', mat, d))
    os.makedirs(TMP, exist_ok=True); write_glb(TMP + '/aircraft.glb', ms); json.dump(meta, open(OUT + '/aircraft.json', 'w')); print('tris', {f'{t}{l}': sum(len(m[2]['i']) // 3 for m in ms if m[0].startswith(f'{t}{l}:')) for t in 'nw' for l in (0, 1)}); subprocess.run(['node', ROOT + '/pipeline/tools/pack.mjs', TMP + '/aircraft.glb', OUT + '/aircraft.amb'], check=True)
if __name__ == '__main__': main()
