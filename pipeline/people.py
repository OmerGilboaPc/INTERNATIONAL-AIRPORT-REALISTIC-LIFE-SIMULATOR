"""Cast of the airport: morphed bodies with fitted clothes and hair, one atlas each, skinned to a common 27 bone rig.
Source data: MakeHuman base mesh, targets, clothes, hair and skins (CC0)."""
import json, os, sys, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from mhdata import Data, tris
HERE = os.path.dirname(os.path.abspath(__file__))
SIDE = ['clav', 'uarm', 'farm', 'hand', 'fingA', 'fingB', 'thumb', 'thigh', 'shin', 'foot', 'toe']
BONES = ['hips', 'spine', 'chest', 'neck', 'head'] + [b + s for s in 'LR' for b in SIDE]; BI = {b: i for i, b in enumerate(BONES)}
PAR = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'clav': 'chest', 'uarm': 'clav', 'farm': 'uarm', 'hand': 'farm', 'fingA': 'hand', 'fingB': 'fingA', 'thumb': 'hand', 'thigh': 'hips', 'shin': 'thigh', 'foot': 'shin', 'toe': 'foot'}
HEAD = {'hips': 'spine05', 'spine': 'spine04', 'chest': 'spine02', 'neck': 'neck01', 'head': 'head', 'clav': 'clavicle', 'uarm': 'upperarm01', 'farm': 'lowerarm01', 'hand': 'wrist', 'fingA': 'finger3-1', 'fingB': 'finger3-2', 'thumb': 'finger1-1', 'thigh': 'upperleg01', 'shin': 'lowerleg01', 'foot': 'foot', 'toe': 'toe2-1'}
def bone(n):
    s = ''
    if n[-2:] in ('.L', '.R'): n, s = n[:-2], n[-1]
    p = n.rstrip('0123456789-') if not n.startswith('finger') else n
    if n.startswith('finger'): f, j = n[6], n[8]; return ('thumb' if f == '1' else 'fingA' if j == '1' else 'fingB') + s
    m = {'root': 'hips', 'pelvis': 'hips', 'spine05': 'hips', 'spine04': 'spine', 'spine03': 'spine', 'spine02': 'chest', 'spine01': 'chest', 'breast': 'chest', 'neck01': 'neck', 'neck02': 'neck', 'neck03': 'neck'}
    if n in m: return m[n]
    if p in m: return m[p]
    q = {'clavicle': 'clav', 'shoulder': 'clav', 'upperarm': 'uarm', 'lowerarm': 'farm', 'wrist': 'hand', 'metacarpal': 'hand', 'upperleg': 'thigh', 'lowerleg': 'shin', 'foot': 'foot', 'toe': 'toe'}
    return q[p] + s if p in q else 'head'
# atlas slots: source uv rect (u0, v0 top-down, u1, v1) -> pixel rect
AW, AH = 2048, 1024; SLOT = {'outfit': (0, 0, 1024, 1024), 'head': (1024, 0, 420, 780), 'body': (1444, 0, 604, 440), 'hands': (1444, 440, 604, 140), 'hair': (1444, 580, 604, 444), 'shoes': (1024, 784, 232, 240), 'eyes': (1260, 784, 92, 92), 'brows': (1356, 784, 88, 92), 'lashes': (1260, 880, 92, 64)}
SRC = {'head': (.63, .17, 1., .87), 'body': (0, 0, .78, .86), 'hands': (0, .82, .78, 1.)}
def mapuv(uv, slot):
    a = SRC.get(slot, (0, 0, 1, 1)); x, y, w, h = SLOT[slot]; u = (uv[:, 0] - a[0]) / (a[2] - a[0]); v = (1 - uv[:, 1] - a[1]) / (a[3] - a[1]); return np.stack([(x + np.clip(u, .002, .998) * w) / AW, (y + np.clip(v, .002, .998) * h) / AH], 1)
def islands(n, t):
    p = np.arange(n)
    while 1:
        q = p.copy(); m = p[t].min(1)
        for k in range(3): np.minimum.at(q, t[:, k], m)
        q = q[q]
        if (q == p).all(): return p
        p = q
def raster(uv, t, vals, S):
    """Interpolate vertex values into a square texture; returns (S,S,k) and coverage."""
    out = np.zeros((S, S, vals.shape[1]), np.float32); cov = np.zeros((S, S), bool); P = uv * S - .5
    for a, b, c in t:
        A, B, C = P[a], P[b], P[c]; x0, y0 = np.floor(np.minimum(np.minimum(A, B), C)).astype(int) - 1; x1, y1 = np.ceil(np.maximum(np.maximum(A, B), C)).astype(int) + 2; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S), min(y1, S); d = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
        if x1 <= x0 or y1 <= y0 or abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); w1 = ((X - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y - A[1])) / d; w2 = ((B[0] - A[0]) * (Y - A[1]) - (X - A[0]) * (B[1] - A[1])) / d; w0 = 1 - w1 - w2; m = (w0 > -.35) & (w1 > -.35) & (w2 > -.35)
        q = w0[..., None] * vals[a] + w1[..., None] * vals[b] + w2[..., None] * vals[c]; o = out[y0:y1, x0:x1]; o[m] = q[m]; cov[y0:y1, x0:x1] |= m
    return out, cov
def grow(img, cov, n=6):
    img = img.astype(np.float32); cov = cov.copy()
    for _ in range(n):
        s = np.zeros_like(img); k = np.zeros(cov.shape, np.float32); c = cov.astype(np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)): s += np.roll(img * c[..., None], (dy, dx), (0, 1)); k += np.roll(c, (dy, dx), (0, 1))
        m = ~cov & (k > 0); img[m] = s[m] / k[m][:, None]; cov |= m
    return img
def words(txt, w, h, size):
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); f = None
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(p): f = ImageFont.truetype(p, size); break
    d.text((w / 2, h / 2), txt, fill=255, font=f or ImageFont.load_default(size), anchor='mm'); return np.asarray(im).astype(np.float32) / 255
def paint(kind, P, front, torso, rgb, part):
    """Uniform details painted in object space. P = position / body height."""
    x, y = P[..., 0], P[..., 1]; k = lambda m, c, a=1.: (rgb.__setitem__(m, rgb[m] * (1 - a) + np.array(c) * a), part.__setitem__(m, 0))
    def text(t, cx, cy, w, h, col, side, size=60):
        W = words(t, 512, int(512 * h / w), size); u = (x - cx) / w * (1 if side else -1) + .5; v = .5 - (y - cy) / h; m = (u > 0) & (u < 1) & (v > 0) & (v < 1) & (front == side) & torso; a = np.zeros(x.shape, np.float32); a[m] = W[np.clip((v[m] * W.shape[0]).astype(int), 0, W.shape[0] - 1), np.clip((u[m] * 512).astype(int), 0, 511)]; q = a > .02; rgb[q] = rgb[q] * (1 - a[q][:, None]) + np.array(col) * a[q][:, None]
    if kind in ('vest', 'vestorange'):
        base = (205, 230, 32) if kind == 'vest' else (240, 92, 22); v = torso & (y > .555) & (y < .845) & ~((y > .73) & (np.abs(x) < .030 + (y - .73) * .18) & front); g = rgb[v].mean(1, keepdims=True); k(v, base); rgb[v] *= .80 + .28 * g / max(1, g.mean())
        for lo, hi in ((.600, .628), (.668, .696)): k(v & (y > lo) & (y < hi), (196, 200, 202))
        k(v & (y > .696) & (np.abs(np.abs(x) - .062) < .0125), (196, 200, 202)); k(v & front & (np.abs(x) < .0035), (60, 62, 60)); text('RAMP', 0, .765, .13, .034, (40, 42, 44), False, 90)
    if kind == 'guard':
        v = torso & (y > .60) & (y < .84) & ~((y > .745) & (np.abs(x) < .026 + (y - .745) * .30) & front); k(v, (24, 26, 30)); text('SECURITY', 0, .765, .15, .034, (232, 234, 236), False, 78); text('SECURITY', .048, .735, .060, .015, (232, 234, 236), True, 78)
        for cx in (-.052, .052): k(v & front & (np.abs(x - cx) < .030) & (np.abs(y - .665) < .024), (34, 36, 41)); k(v & front & (np.abs(x - cx) < .030) & (np.abs(y - .690) < .0022), (12, 13, 15))
    if kind in ('crew', 'pilot'):
        k(torso & front & (np.abs(x - .050) < .020) & (np.abs(y - .752) < .0042), (214, 176, 84)); k(torso & front & (np.hypot(x - .050, y - .752) < .0062), (232, 200, 110))
    if kind in ('lanyard', 'crew', 'guard2', 'cook'):
        n = np.abs(x) - np.clip((y - .655) * .40, 0, .06); k(torso & front & (y > .655) & (y < .83) & (np.abs(n) < .0036), (26, 60, 120)); k(torso & front & (np.abs(x) < .0165) & (np.abs(y - .640) < .024), (238, 240, 242)); k(torso & front & (np.abs(x + .006) < .0065) & (np.abs(y - .644) < .0085), (150, 120, 104)); k(torso & front & (np.abs(x) < .0165) & (np.abs(y - .660) < .0035), (26, 60, 120))
    if kind == 'cook': v = front & (y > .33) & (y < .745) & (np.abs(x) < .115 - .06 * np.clip((y - .62) / .1, 0, 1)); g = rgb[v].mean(1, keepdims=True); k(v, (38, 44, 42)); rgb[v] *= .8 + .3 * g / max(1, g.mean())
# name, gender, age, race, height, weight, muscle, skin, outfit, hair, shoes, eyes, brow, paint, extra morphs
F, M = 0., 1.; AF, AS, CA = (1, 0, 0), (0, 1, 0), (0, 0, 1)
CAST = [
    ('f1', F, 27, CA, .55, .48, .5, 'young_caucasian_female', 'female_casualsuit01', 'ponytail01', 'shoes04', 'blue', 1, None),
    ('f2', F, 30, AF, .60, .52, .5, 'young_african_female', 'female_casualsuit01', 'afro01', 'shoes04', 'darkbrown', 3, None),
    ('f3', F, 42, AS, .45, .47, .45, 'middleage_asian_female', 'toigo_female_double-breasted_suit', 'toigo_blunt_bob', 'shoes05', 'darkbrown', 5, None),
    ('f4', F, 68, CA, .42, .62, .4, 'old_caucasian_female', 'female_elegantsuit01', 'toigo_curled_under_bob', 'shoes05', 'grey', 6, None),
    ('f5', F, 24, AS, .50, .42, .45, 'young_asian_female', 'female_elegantsuit01', 'long01', 'shoes05', 'darkbrown', 8, None),
    ('f6', F, 34, CA, .66, .50, .55, 'young_caucasian_female2', 'toigo_halter_dress_midi', 'toigo_inverted_bob', 'shoes05', 'green', 2, None),
    ('m1', M, 29, CA, .56, .50, .58, 'young_caucasian_male', 'male_casualsuit02', 'short02', 'shoes04', 'brown', 7, None),
    ('m2', M, 26, AF, .66, .48, .62, 'young_african_male', 'male_casualsuit04', 'short03', 'shoes04', 'darkbrown', 9, None),
    ('m3', M, 46, CA, .60, .60, .55, 'middleage_caucasian_male', 'male_casualsuit05', 'short01', 'shoes01', 'blue', 10, None),
    ('m4', M, 38, AS, .45, .50, .5, 'middleage_asian_male', 'male_casualsuit03', 'short04', 'shoes01', 'darkbrown', 11, None),
    ('m5', M, 70, CA, .48, .64, .42, 'old_caucasian_male', 'male_casualsuit01', 'short04', 'shoes01', 'grey', 12, None),
    ('m6', M, 44, AF, .62, .56, .6, 'middleage_african_male', 'male_elegantsuit01', 'short03', 'shoes05', 'darkbrown', 4, None),
    ('m7', M, 23, AS, .52, .44, .5, 'young_asian_male', 'male_casualsuit06', 'culturalibre_hair_05', 'shoes04', 'darkbrown', 7, None),
    ('m8', M, 52, (0, .5, .5), .55, .66, .5, 'middleage_caucasian_male', 'toigo_male_double-breasted_suit', 'short01', 'shoes05', 'brown', 10, None),
    ('s1', F, 31, CA, .62, .46, .5, 'young_caucasian_female', 'toigo_female_double-breasted_suit', 'elvs_reverse_french_braid_bun', 'shoes05', 'brown', 2, 'crew'),
    ('s2', M, 35, AS, .58, .50, .55, 'young_asian_male', 'male_elegantsuit01', 'short02', 'shoes05', 'darkbrown', 9, 'crew'),
    ('s3', M, 40, CA, .68, .60, .7, 'middleage_caucasian_male', 'male_casualsuit01', 'short04', 'shoes05', 'blue', 10, 'guard'),
    ('s4', F, 33, AF, .60, .54, .6, 'young_african_female', 'male_casualsuit01', 'elvs_reverse_french_braid_bun', 'shoes05', 'darkbrown', 3, 'guard'),
    ('s5', M, 37, AF, .60, .56, .65, 'middleage_african_male', 'male_casualsuit01', 'short03', 'shoes03', 'darkbrown', 4, 'vest'),
    ('s6', M, 28, CA, .58, .50, .6, 'young_caucasian_male2', 'male_casualsuit01', 'short02', 'shoes03', 'green', 7, 'vestorange'),
    ('s7', F, 45, AS, .46, .56, .5, 'middleage_asian_female', 'male_casualsuit03', 'bob02', 'shoes04', 'darkbrown', 5, 'cook'),
    ('s8', M, 50, AF, .57, .58, .5, 'old_african_male', 'male_worksuit01', 'short04', 'shoes03', 'darkbrown', 12, 'lanyard'),
]
SUIT = ('elegantsuit01', 'breasted_suit', 'toigo_female_suit')
def build(D, row, out):
    name, g, age, race, hgt, wgt, mus, skin, outfit, hair, shoe, eye, brow, kind = row; V = D.body(gender=g, age=age, race=race, height=hgt, weight=wgt, muscle=mus, prop=.72); base = D.base; nb = len(V); cat = {o['id']: o for s in ('outfits', 'hair', 'shoes') for o in D.cat[s]}; T = D.dir + '/textures/'
    W = np.zeros((nb, len(BONES)), np.float32); ro = base['wOff']; vi = np.repeat(np.arange(nb), np.diff(ro)); bm = np.array([BI[bone(b['name'])] for b in D.meta['bones']]); np.add.at(W, (vi, bm[base['wBone']]), base['wVal']); W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
    J = np.zeros((len(BONES), 3))
    for b, i in BI.items(): s = '' if b in HEAD else b[-1]; h = HEAD[b if b in HEAD else b[:-1]] + ('.' + s if s else '') + '____head'; J[i] = V[D.meta['joints'][h]].mean(0)
    parts = []; dele = np.zeros(nb, bool); H = V[:13380, 1].max() - V[:13380, 1].min()
    atlas = np.zeros((AH, AW, 4), np.float32); atlas[..., 3] = 255; lin = lambda a: (a / 255.) ** 2.2
    def put(slot, im, box=None):
        x, y, w, h = SLOT[slot]; im = im.convert('RGBA'); a = SRC.get(slot)
        if a: im = im.crop((int(a[0] * im.width), int(a[1] * im.height), int(a[2] * im.width), int(a[3] * im.height)))
        atlas[y:y + h, x:x + w] = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32)
    def level(L, m, to): L = L.astype(np.float32); mu = (lin(L[m]).mean() if m.any() else .5) ** (1 / 2.2) * 255; return np.clip(L * to / max(mu, 1), 0, 255)
    def add(v, t, tu, uvA, w, part, tag):
        fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v)
        for k in range(3): np.add.at(n, t[:, k], fn)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); key = t.reshape(-1).astype(np.int64) * (len(uvA) + 1) + tu.reshape(-1); u, first, inv = np.unique(key, return_index=True, return_inverse=True); vi, ui = t.reshape(-1)[first], tu.reshape(-1)[first]; parts.append(dict(tag=tag, v=v[vi], n=n[vi], uv=uvA[ui], w=w[vi], part=part[ui] if len(part) == len(uvA) else np.full(len(vi), part[0]), t=inv.reshape(-1, 3)))
    fits = {}
    for s, i in (('outfit', outfit), ('shoes', shoe), ('hair', hair)):
        o = cat[i]; f = D.fit(V, o['file']); f['w4'] = (W[f['refs']] * np.maximum(f['w'], 0)[..., None]).sum(1); f['w4'] /= np.maximum(f['w4'].sum(1, keepdims=True), 1e-6); f['m'] = o['material']; fits[s] = f
        if s != 'hair': dele[f['dele'][f['dele'] < nb]] = 1
    # outfit: tintable islands take the neutral dye texture, the rest keeps its colours
    f = fits['outfit']; m = f['m']; S = 1024; img = np.asarray(Image.open(T + m['diffuse']).convert('RGB').resize((S, S), Image.LANCZOS)).astype(np.float32); cm = np.array([int(m['color'][i:i + 2], 16) / 255 for i in (1, 3, 5)]); img = img * (cm / max(cm.max(), .65) if cm.max() < .99 else 1); dye = np.asarray(Image.open(T + m['dye']).convert('L').resize((S, S), Image.LANCZOS)).astype(np.float32)
    uv = f['uv'].copy(); isl = islands(len(uv), f['tu']); y0 = V[:13380, 1].min(); td = np.stack([uv[:, 0], 1 - uv[:, 1]], 1); part = np.zeros(len(uv), int); cen = td[f['tu']].mean(1); px = (np.clip(cen, 0, .999) * S).astype(int); suit = any(outfit.endswith(q) for q in SUIT); drop = np.zeros(len(f['t']), bool); vc = islands(len(f['v']), f['t']); mask = Image.new('L', (S, S)); dr = ImageDraw.Draw(mask)
    hy = (f['v'][f['t']].mean(1)[:, 1] - y0) / H
    for k in np.unique(isl[f['tu'][:, 0]]):
        q = isl[f['tu'][:, 0]] == k; c = img[px[q, 1], px[q, 0]].mean(0); y = hy[q]; vq = vc[f['t'][q][:, 0]][0]; ext = np.ptp(f['v'][vc == vq], axis=0).max() / H
        if ext < .035: drop |= q; continue
        lum = c.mean(); sat = c.max() - c.min(); tint = (lum < 105 and sat < 40) if suit else True; p = (2 if y.mean() < .5 or (y.min() < .35 and y.max() < .68) else 1) if tint else 0
        if outfit == 'male_worksuit01': p = 1 if lum > 200 else 2
        part[isl == k] = p
        if p:
            for tri in f['tu'][q]: dr.polygon([tuple(z) for z in td[tri] * S], fill=255)
    mk = np.asarray(mask) > 0
    if 'casualsuit' in outfit:   # remove the print on the chest using the plain back panel
        big = np.abs(dye - np.asarray(Image.fromarray(dye.astype(np.uint8)).filter(ImageFilter.GaussianBlur(40))).astype(np.float32)); 
    dy = dye.copy()
    for p in (1, 2):
        mm = np.zeros((S, S), bool); im = Image.new('L', (S, S)); d2 = ImageDraw.Draw(im); [d2.polygon([tuple(z) for z in td[tri] * S], fill=255) for tri in f['tu'][part[f['tu'][:, 0]] == p]]; mm = np.asarray(im.filter(ImageFilter.MaxFilter(7))) > 0; core = np.asarray(im) > 0
        if p == 1 and outfit in LOGO: dy = unprint(dy, LOGO[outfit])
        dy[mm] = level(dy, core, 205)[mm]
    ti = np.asarray(mask.filter(ImageFilter.MaxFilter(7))) > 0; img[ti] = dy[ti][:, None]
    if kind:
        torso = W[:, [BI[b] for b in ('hips', 'spine', 'chest', 'neck', 'clavL', 'clavR')]].sum(1); fw = f['w4'][:, [BI[b] for b in ('hips', 'spine', 'chest', 'neck', 'clavL', 'clavR')]].sum(1); vals = np.concatenate([(f['v'] - [0, y0, 0]) / H, fw[:, None], np.zeros((len(f['v']), 1))], 1); fnz = np.cross(f['v'][f['t'][:, 1]] - f['v'][f['t'][:, 0]], f['v'][f['t'][:, 2]] - f['v'][f['t'][:, 0]]); vn = np.zeros((len(f['v']), 3)); [np.add.at(vn, f['t'][:, k], fnz) for k in range(3)]; vals[:, 4] = vn[:, 2] / np.maximum(np.linalg.norm(vn, axis=1), 1e-9)
        U = np.zeros((len(uv), 5)); U[f['tu'].reshape(-1)] = vals[f['t'].reshape(-1)]; R, cov = raster(td, f['tu'], U, S); pt = np.ones((S, S), int); paint(kind, R[..., :3], R[..., 4] > 0, (R[..., 3] > .52) & cov, img, pt); UNT = (pt == 0) & cov
    else: UNT = np.zeros((S, S), bool)
    # alpha of the outfit area carries the "no tint" mask for painted details
    a = np.full((S, S), 255.); a[UNT] = 160.; atlas[0:1024, 0:1024, :3] = img; atlas[0:1024, 0:1024, 3] = a
    k = ~drop; uvA = mapuv(uv, 'outfit'); add(f['v'], f['t'][k], f['tu'][k], uvA, f['w4'], part, 'outfit')
    # skin
    im = Image.open(T + f'skin_{skin}.jpg').convert('RGB'); [put(s, im) for s in ('body', 'hands', 'head')]; BT, BU = tris(np.full(len(base['faceVerts']) // 4, 4), base['faceVerts'], base['faceUVs']); buv = base['uvs'].reshape(-1, 2); keep = (BT < 13380).all(1) & ~dele[BT].all(1); c = buv[BU].mean(1); c[:, 1] = 1 - c[:, 1]; mouth = ((c[:, 0] < .17) & (c[:, 1] > .34) & (c[:, 1] < .47)) | ((c[:, 0] > .745) & (c[:, 1] > .855)); keep &= ~mouth
    sl = np.where((c[:, 0] > .63) & (c[:, 1] < .87) & (c[:, 1] > .17), 0, np.where(c[:, 1] > .82, 2, 1))
    for i, s in enumerate(('head', 'body', 'hands')):
        q = keep & (sl == i)
        if q.any(): add(V, BT[q], BU[q], mapuv(buv, s), W, np.array([4]), 'skin' + str(i))
    # only skin that is visible keeps its texture; everything under clothes becomes a plain tone
    for i, sl_ in ((1, 'body'), (2, 'hands')):
        x, y, w, h = SLOT[sl_]; im = Image.new('L', (w, h)); d3 = ImageDraw.Draw(im); q = keep & (sl == i); U_ = mapuv(buv, sl_) * [AW, AH] - [x, y]; [d3.polygon([tuple(z) for z in U_[tri]], fill=255) for tri in BU[q]]; mm = np.asarray(im.filter(ImageFilter.MaxFilter(5))) > 0; reg = atlas[y:y + h, x:x + w, :3]; tone = np.median(reg[mm], axis=0) if mm.any() else reg.reshape(-1, 3).mean(0); reg[~mm] = tone
    # hair, shoes, eyes, brows, lashes
    f = fits['hair']; h = Image.open(T + f['m']['dye']).convert('RGBA'); A = np.asarray(h).astype(np.float32).copy(); q = A[..., 3] > 128; A[..., :3] = level(A[..., 0], q, 190)[..., None]; A[..., :3] = np.where(q[..., None], A[..., :3], 150); put('hair', Image.fromarray(A.astype(np.uint8))); add(f['v'], f['t'], f['tu'], mapuv(f['uv'], 'hair'), f['w4'], np.array([3]), 'hair')
    f = fits['shoes']; put('shoes', Image.open(T + f['m']['diffuse'])); add(f['v'], f['t'], f['tu'], mapuv(f['uv'], 'shoes'), f['w4'], np.array([0]), 'shoes')
    for s, file, tx in (('eyes', 'eyes_low-poly', f'eyes_{eye}.png'), ('brows', f'eyebrows_eyebrow{brow:03d}', f'eyebrows_eyebrow{brow:03d}.png'), ('lashes', 'eyelashes_eyelashes01', 'eyelashes_eyelashes01.png')):
        f = D.fit(V, f'proxies/{file}.pack'); w = np.zeros((len(f['v']), len(BONES)), np.float32); w[:, BI['head']] = 1; put(s, Image.open(T + tx)); add(f['v'], f['t'], f['tu'], mapuv(f['uv'], s), w, np.array([5 if s == 'eyes' else 3 if s == 'brows' else 0]), s)
    lo = min(p['v'][:, 1].min() for p in parts if p['tag'] == 'shoes'); top = max(p['v'][:, 1].max() for p in parts if p['tag'].startswith('skin')); sc = .1 * ((1.775 if g > .5 else 1.655) + (hgt - .56) * .75) / ((top - lo) * .1); off = np.array([0, -lo, -J[BI['footL'], 2] - .35]); J = (J + off) * sc
    os.makedirs(out + '/tex', exist_ok=True); Image.fromarray(np.clip(atlas, 0, 255).astype(np.uint8), 'RGBA').save(f'{out}/tex/{name}.png')
    hd = []; blob = b''
    for p in parts:
        w = p['w']; o = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, o, 1); ww /= ww.sum(1, keepdims=True); arr = [((p['v'] + off) * sc).astype(np.float32), p['n'].astype(np.float32), p['uv'].astype(np.float32), ww.astype(np.float32), o.astype(np.uint8), np.asarray(p['part']).astype(np.uint8), p['t'].astype(np.uint32)]; e = dict(tag=p['tag'], nv=len(p['v']), nt=len(p['t']), off=[])
        for a in arr: b = a.tobytes(); e['off'].append(len(blob)); blob += b + b'\0' * (-len(b) % 4)
        hd.append(e)
    open(f'{out}/{name}.raw', 'wb').write(blob); print(name, 'tris', sum(e['nt'] for e in hd), {e['tag']: e['nt'] for e in hd}, 'height %.2f' % ((top - lo) * sc), flush=True)
    return dict(name=name, sex='f' if g < .5 else 'm', kind=kind or '', suit=suit, parts=hd, J=np.round(J, 4).tolist(), h=round(float(top - lo) * sc, 3), outfit=outfit)
LOGO = {'female_casualsuit01': 1, 'male_casualsuit02': 1, 'male_casualsuit04': 1, 'male_casualsuit06': 1}
def unprint(L, _):
    """Replace the bright chest print by surrounding cloth: a wide median keeps folds, drops lines."""
    im = Image.fromarray(L.astype(np.uint8)); low = im.resize((256, 256), Image.LANCZOS).filter(ImageFilter.MedianFilter(41)).resize((1024, 1024), Image.BICUBIC); a = np.asarray(low).astype(np.float32); d = L - a; m = Image.fromarray(((d > 9) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(2)); w = np.asarray(m).astype(np.float32) / 255; return L * (1 - w) + (a + np.random.default_rng(1).normal(0, 3, L.shape)) * w
if __name__ == '__main__':
    out = sys.argv[1]; D = Data(sys.argv[2], sys.argv[3]); only = sys.argv[4].split(',') if len(sys.argv) > 4 and sys.argv[4] else None; os.makedirs(out, exist_ok=True)
    from concurrent.futures import ProcessPoolExecutor
    rows = [r for r in CAST if not only or r[0] in only]
    with ProcessPoolExecutor(4) as ex: L = list(ex.map(build, [D] * len(rows), rows, [out] * len(rows)))
    json.dump(dict(bones=BONES, parent=[BI[PAR[b]] if b in PAR else BI[PAR[b[:-1]] + b[-1]] if b not in BONES[:5] and PAR[b[:-1]] + b[-1] in BI else (BI[PAR[b[:-1]]] if b not in BONES[:5] else -1) for b in BONES], cast=L), open(out + '/people.json', 'w'))
