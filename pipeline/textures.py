"""Tileable PBR texture sets. <set>_c.webp holds sRGB colour (its mean is divided out at runtime), <set>_n.webp holds normal.xy in RG and roughness/2 in B."""
import sys, json, os
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates
OUT, PHI = sys.argv[1], sys.argv[2]; ONLY = sys.argv[3].split(',') if len(sys.argv) > 3 else None; os.makedirs(OUT, exist_ok=True); META = {}
rng = np.random.default_rng(5)
def fnoise(n, beta, lo=0, hi=1e9, ax=1.0, ay=1.0, seed=0):
    """Tileable spectral noise, normalised to unit variance; ax/ay stretch the grain."""
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; X, Y = np.meshgrid(f * ax, f * ay); k = np.hypot(X, Y); k[0, 0] = 1; A = k ** (-beta / 2); A[(k < lo) | (k > hi)] = 0; A[0, 0] = 0
    z = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * A).real; return (z - z.mean()) / (z.std() + 1e-9)
def cells(n, count, seed, jitter=None):
    r = np.random.default_rng(seed); p = r.uniform(0, n, (count, 2)); t = cKDTree(p, boxsize=n); y, x = np.mgrid[0:n, 0:n]; q = np.stack([x, y], -1).reshape(-1, 2).astype(float)
    if jitter is not None: q = (q + jitter.reshape(-1, 2)) % n
    d, i = t.query(q, k=2, workers=4); return d[:, 0].reshape(n, n), d[:, 1].reshape(n, n), i[:, 0].reshape(n, n), r
def lines(n, count, w, axis, soft=1.0):
    c = np.arange(n) + .5; d = np.abs((c / n * count + .5) % 1 - .5) * n / count; m = np.clip((w / 2 + soft / 2 - d) / soft, 0, 1); return np.broadcast_to(m[None, :] if axis == 'x' else m[:, None], (n, n))
def save(name, col, h, rough, ns=1.0, q=82):
    if ONLY and name not in ONLY: return
    n = h.shape[0]; col = np.clip(col, 0, 1); dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * ns; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * ns; l = np.sqrt(dx * dx + dy * dy + 1); N = np.stack([-dx / l * .5 + .5, dy / l * .5 + .5, np.clip(np.broadcast_to(rough, h.shape) / 2, 0, 1)], -1)
    Image.fromarray((col * 255 + .5).astype(np.uint8)).save(f'{OUT}/{name}_c.webp', quality=q, method=6); Image.fromarray((np.clip(N, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{OUT}/{name}_n.webp', quality=88, method=6)
    lin = np.where(col <= .04045, col / 12.92, ((col + .055) / 1.055) ** 2.4); META[name] = [round(float(x), 4) for x in lin.reshape(-1, 3).mean(0)]
G = lambda v, c=(1, 1, 1): v[..., None] * np.array(c)
want = lambda n: not ONLY or n in ONLY

if want('terrazzo'):
    n = 1024; warp = np.stack([fnoise(n, 1.5, 20, seed=1), fnoise(n, 1.5, 20, seed=2)], -1) * .8; col = G(np.full((n, n), .76), (1, .975, .94)) + G(fnoise(n, 1, 30, seed=3) * .012); mask = np.zeros((n, n))
    pal = np.array([[.90, .885, .85], [.80, .78, .74], [.66, .64, .61], [.86, .80, .70], [.50, .485, .47], [.93, .92, .90], [.72, .66, .57], [.36, .35, .345]]); pw = np.array([.26, .2, .14, .12, .06, .14, .06, .02])
    for cnt, seed, keep, edge in ((26000, 4, .75, .55), (5200, 5, .34, .9)):
        d1, d2, i, r = cells(n, cnt, seed, warp); on = r.random(cnt) < keep; pc = pal[r.choice(8, cnt, p=pw)] * r.uniform(.94, 1.05, (cnt, 1)); m = on[i] * np.clip((d2 - d1 - edge) * 1.6, 0, 1); col = col * (1 - m[..., None]) + pc[i] * m[..., None]; mask = np.maximum(mask, m)
    j = np.maximum(lines(n, 2, 1.6, 'x'), lines(n, 2, 1.6, 'y')); col = col * (1 - j[..., None] * .55); blot = fnoise(n, 2.4, 1, 40, seed=6); save('terrazzo', col, -j * .6 + mask * .02, 1.0 + blot * .10 + j * 1.2 - mask * .08, 1.0, 84)
if want('marble'):
    n = 1024; T = 3; s = n // T; col = np.zeros((n, n, 3)); ro = np.zeros((n, n)); base = [fnoise(1024, 2.6, 1, 300, seed=20 + k) for k in range(4)]
    y, x = np.mgrid[0:n, 0:n].astype(float); wx = x + base[0] * 60; wy = y + base[1] * 60; v1 = map_coordinates(base[2], [wy % n, wx % n], order=1, mode='wrap'); v2 = map_coordinates(base[3], [(wx * 1.7) % n, (wy * 1.3) % n], order=1, mode='wrap')
    r = np.random.default_rng(9)
    for a in range(T + 1):
        for b in range(T + 1):
            ya, yb, xa, xb = a * n // T, min(n, (a + 1) * n // T), b * n // T, min(n, (b + 1) * n // T)
            if ya >= n or xa >= n: continue
            oy, ox = r.integers(0, n, 2); A = np.roll(np.roll(v1, oy, 0), ox, 1)[ya:yb, xa:xb]; C = np.roll(np.roll(v2, ox, 0), oy, 1)[ya:yb, xa:xb]
            vein = np.exp(-np.abs(A) * 9) * .22 + np.exp(-np.abs(C) * 16) * .12; t = .885 + r.uniform(-.018, .018) - vein + np.roll(base[0], oy, 0)[ya:yb, xa:xb] * .012; col[ya:yb, xa:xb] = G(t, (1, .985, .96)) + G(vein, (.02, .0, -.03))
    j = np.maximum(lines(n, T, 1.6, 'x'), lines(n, T, 1.6, 'y')); save('marble', col * (1 - j[..., None] * .4), -j * .6, 1 + base[1] * .08 + j, 1.0)
if want('concrete'):
    n = 1024; a, b, c = fnoise(n, 2.2, 1, 60, seed=30), fnoise(n, 1.2, 20, 500, seed=31), fnoise(n, 0, 100, seed=32); d1, d2, i, r = cells(n, 900, 33); pit = np.clip(1.6 - d1, 0, 1) * (r.random(900) < .6)[i]; v = .70 + a * .035 + b * .02 + c * .012 - pit * .22; save('concrete', G(v, (1, .985, .955)), b * .1 + c * .05 - pit * 1.2, 1 + a * .07 + b * .04, 1.0)
if want('plaster'):
    n = 512; a, b = fnoise(n, 2, 1, 40, seed=40), fnoise(n, .8, 20, 250, seed=41); save('plaster', G(.86 + a * .008 + b * .006), b * .22, 1 + a * .03, .8)
if want('panel'):
    n = 512; j = np.maximum(lines(n, 2, 2.0, 'x'), lines(n, 1, 2.0, 'y')); a = fnoise(n, 2.4, 1, 30, seed=43); save('panel', G(.86 + a * .004 - j * .45), -j * 1.0 + a * .03, 1 + a * .04 + j, 1.2)
if want('ceiltile'):
    n = 512; d1, d2, i, r = cells(n, 5200, 44); p = np.clip(1.5 - d1, 0, 1) * (r.random(5200) < .6)[i]; j = np.maximum(lines(n, 2, 5, 'x', 2), lines(n, 2, 5, 'y', 2)); save('ceiltile', G(.86 - p * .22 + j * .02), -p * .5 - j * .8, np.full((n, n), 1.0), 1)
if want('ceilmetal'):
    n = 512; j = lines(n, 8, 9, 'x', 3); a = fnoise(n, 1.5, 1, 40, ax=.05, seed=45); save('ceilmetal', G(.84 - j * .66 + a * .006), -j * 3, 1 + a * .05 + j, 1)
if want('limestone'):
    n = 1024; a, b = fnoise(n, 2.0, 2, 300, ax=.35, ay=1.6, seed=50), fnoise(n, 1, 40, 500, seed=51); rows, cols = 4, 2; y, x = np.mgrid[0:n, 0:n]; r_ = y * rows // n; off = (r_ % 2) * (n // cols // 2); c_ = ((x + off) % n) * cols // n; t = np.random.default_rng(3).uniform(-.03, .03, (rows, cols))[r_, c_]
    dx = np.abs((((x + off) % n) / n * cols + .5) % 1 - .5) * n / cols; j = np.maximum(np.clip(1.6 - dx, 0, 1), lines(n, rows, 1.8, 'y')); d1, d2, i, rr = cells(n, 1500, 52); pit = np.clip(2.0 - d1, 0, 1) * (rr.random(1500) < .5)[i]
    v = .79 + a * .028 + b * .012 + t - pit * .14; save('limestone', G(v, (1, .955, .87)) * (1 - j[..., None] * .5), a * .12 + b * .12 - pit * 1.2 - j * 2.2, 1 + a * .05, 1)
if want('wood'):
    n = 1024; planks = 4; col = np.zeros((n, n, 3)); hh = np.zeros((n, n)); r = np.random.default_rng(8)
    st = [fnoise(n, 1.7, 1, 512, ax=1.0, ay=18, seed=60 + k) for k in range(3)]; fine = fnoise(n, .7, 40, 512, ax=1, ay=30, seed=65); big = fnoise(n, 3, 1, 20, ax=1, ay=6, seed=66); y, x = np.mgrid[0:n, 0:n]
    for p in range(planks):
        a, b = p * n // planks, (p + 1) * n // planks; sh = r.integers(0, n); s = np.roll(st[p % 3], sh, 0)[:, a:b]; B_ = np.roll(big, sh, 0)[:, a:b]; ring = np.sin(((x[:, a:b] - a) / 256 * 22 + B_ * 3.4)) * .5 + .5; v = .66 + s * .038 + fine[:, a:b] * .02 - ring ** 3 * .075 + r.uniform(-.035, .035); col[:, a:b] = np.stack([v * 1.05, v * .86, v * .66], -1) ; hh[:, a:b] = -ring * .15 + fine[:, a:b] * .12
    pore = np.clip(fnoise(n, .3, 60, 512, ax=1, ay=40, seed=67) - 1.7, 0, 1); save('wood', col * (1 - pore[..., None] * .3), hh - pore * .5, 1 + fine * .06 + pore * .2, 1.0)
if want('brushed'):
    n = 512; a = fnoise(n, .5, 2, 256, ax=.02, ay=1, seed=70); b = fnoise(n, 2, 1, 20, seed=71); save('brushed', G(.82 + a * .018), a * .10, 1 + a * .10 + b * .06, 1)
if want('escstep'):
    n = 256; j = lines(n, 44, 3.2, 'x', 1.4); save('escstep', G(.72 - j * .55), -j * 2.5, 1 + j * .6, 1)
if want('tactile'):
    n = 512; y, x = np.mgrid[0:n, 0:n]; f = 8; d = np.hypot((x / n * f) % 1 - .5, (y / n * f) % 1 - .5); dome = np.clip((.3 - d) * 12, 0, 1); a = fnoise(n, 1.5, 4, 200, seed=73); save('tactile', G(.8 + dome * .05 + a * .015), dome * 5, 1 - dome * .15 + a * .05, 1)
if want('tile'):
    n = 512; j = np.maximum(lines(n, 4, 3.0, 'x', 1.5), lines(n, 4, 3.0, 'y', 1.5)); y, x = np.mgrid[0:n, 0:n]; t = np.random.default_rng(4).uniform(-.03, .03, (4, 4))[y * 4 // n, x * 4 // n]; a = fnoise(n, 2, 2, 200, seed=74); save('tile', G(.80 + t + a * .015) * (1 - j[..., None] * .35), -j * 2, 1 + j * 1.8 + a * .06, 1)
if want('asphalt'):
    n = 1024; d1, d2, i, r = cells(n, 60000, 80); s = r.uniform(-1, 1, 60000)[i]; ag = np.clip((d2 - d1) * .7, 0, 1); a, b = fnoise(n, 2.4, 1, 30, seed=81), fnoise(n, 1.3, 8, 200, seed=82); cr = fnoise(n, 2.2, 2, 200, seed=83); crack = np.clip(1 - np.abs(cr) * 60, 0, 1) * (fnoise(n, 3, 1, 6, seed=84) > 1.0); v = .46 + s * .07 * ag + a * .03 + b * .018 - (1 - ag) * .05 - crack * .16; save('asphalt', G(v, (1, 1, 1.01)), ag * .9 + s * .3 - crack * 2, 1 + a * .05 - s * .05, .9)
if want('apron'):
    n = 1024; a, b, c = fnoise(n, 2.4, 1, 30, seed=90), fnoise(n, 1.4, 10, 300, seed=91), fnoise(n, .3, 100, seed=92); y, x = np.mgrid[0:n, 0:n]; t = np.random.default_rng(6).uniform(-.03, .03, (2, 2))[y * 2 // n, x * 2 // n]; j = np.maximum(lines(n, 2, 4.0, 'x', 1.5), lines(n, 2, 4.0, 'y', 1.5)); d1, d2, i, r = cells(n, 60, 93); rad = r.uniform(4, 34, 60) * (r.random(60) < .5); oil = np.clip((rad[i] - d1 + fnoise(n, 2, 4, 200, seed=94) * 6) / 14, 0, 1); streak = np.clip(fnoise(n, 2, 1, 200, ax=.06, ay=1, seed=95) - .8, 0, 2) * .035
    v = .69 + a * .03 + b * .02 + c * .015 + t - oil * .11 - streak; save('apron', G(v, (1, .985, .95)) * (1 - j[..., None] * .62), b * .15 + c * .2 - j * 2, 1 + a * .06 - oil * .22, 1)
if want('paving'):
    n = 1024; rows = 10; cols = 5; y, x = np.mgrid[0:n, 0:n]; r_ = y * rows // n; off = (r_ % 2) * (n // cols // 2); X = (x + off) % n; c_ = X * cols // n; t = np.random.default_rng(7).uniform(-.05, .05, (rows, cols))[r_, c_]; dx = np.abs((X / n * cols + .5) % 1 - .5) * n / cols; j = np.maximum(np.clip(3 - dx, 0, 1), lines(n, rows, 5, 'y', 1.5)); a, c = fnoise(n, 1.6, 6, 400, seed=96), fnoise(n, .2, 100, seed=97); save('paving', G(.72 + t + a * .02 + c * .025, (1, .98, .94)) * (1 - j[..., None] * .5), a * .1 + c * .25 - j * 3, 1 + a * .04, 1)
if want('grass'):
    n = 1024; im = Image.new('RGB', (n, n), (74, 88, 44)); d = ImageDraw.Draw(im); r = np.random.default_rng(100); H = np.zeros((n, n)); big = fnoise(n, 2.2, 1, 24, seed=101); cn = 46000; px, py = r.uniform(0, n, cn), r.uniform(0, n, cn); an = r.uniform(0, 2 * np.pi, cn); ln = r.uniform(6, 20, cn); lum = r.uniform(.55, 1.25, cn)
    for k in range(cn):
        g = big[int(py[k]), int(px[k])]; dry = min(1, max(0, .28 + g * .2 + r.uniform(-.2, .2))); c = np.array([88, 112, 46]) * (1 - dry) + np.array([158, 146, 88]) * dry; c = tuple(int(min(255, v * lum[k])) for v in c); ex, ey = px[k] + np.cos(an[k]) * ln[k], py[k] + np.sin(an[k]) * ln[k]
        for ox in (0, -n if ex > n else (n if ex < 0 else 0)):
            for oy in (0, -n if ey > n else (n if ey < 0 else 0)): d.line([(px[k] + ox, py[k] + oy), (ex + ox, ey + oy)], fill=c, width=1 + (k % 4 == 0))
    c = np.asarray(im).astype(float) / 255; l = c.mean(-1); save('grass', c * (1 + big[..., None] * .06), l * 7, np.full((n, n), 1.0), .5, 78)
if want('hedge'):
    n = 512; im = Image.new('RGB', (n, n), (18, 30, 12)); d = ImageDraw.Draw(im); r = np.random.default_rng(110)
    for k in range(9000):
        x, y, a, L = r.uniform(0, n), r.uniform(0, n), r.uniform(0, 6.28), r.uniform(6, 15); t = k / 9000; g = np.array([38, 66, 24]) * (.35 + t * 1.25) * r.uniform(.8, 1.25); w = L * .33
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                if -20 < x + ox < n + 20 and -20 < y + oy < n + 20: d.polygon([(x + ox + np.cos(a) * L, y + oy + np.sin(a) * L), (x + ox - np.sin(a) * w, y + oy + np.cos(a) * w), (x + ox - np.cos(a) * L * .5, y + oy - np.sin(a) * L * .5), (x + ox + np.sin(a) * w, y + oy - np.cos(a) * w)], fill=tuple(int(min(255, v)) for v in g))
    c = np.asarray(im).astype(float) / 255; save('hedge', c, c.mean(-1) * 14, np.full((n, n), .9), .6)
if want('seam'):
    n = 256; j = lines(n, 1, 9, 'x', 3); a = fnoise(n, 2, 1, 40, seed=112); save('seam', G(.82 + a * .01 - lines(n, 1, 14, 'x', 3) * .08), j * 7, 1 + a * .06, 1)
if want('louvre'):
    n = 256; y = (np.arange(n) / n * 5) % 1; v = np.broadcast_to(y[:, None], (n, n)); save('louvre', G(.25 + .55 * v), np.zeros((n, n)) + v * 9 * (v < .93), np.full((n, n), 1.), 1)
# Poly Haven sources (CC0): keep the pattern, drop to a neutral mean so materials can tint them
for name, src, gray, size in (('herringbone', 'floor.oak-herringbone', 0, 512), ('carpet', 'floor.carpet-wool', 1, 512), ('brick', 'wall.brick-red', 0, 512), ('leather', 'fabric.leather', 1, 512), ('linen', 'fabric.linen', 1, 512)):
    if not want(name): continue
    I = lambda k: np.asarray(Image.open(f'{PHI}/{src}_{k}.webp').convert('RGB').resize((size, size), 3)).astype(float) / 255
    c, nn, ro = I('c'), I('n'), I('r')[..., 1]
    if gray: g = c.mean(-1); c = G(np.clip(.7 * g / g.mean(), 0, 1))
    N = np.stack([nn[..., 0], nn[..., 1], np.clip(ro / ro.mean() / 2, 0, 1)], -1); Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/{name}_c.webp', quality=84, method=6); Image.fromarray((N * 255).astype(np.uint8)).save(f'{OUT}/{name}_n.webp', quality=88, method=6)
    lin = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); META[name] = [round(float(x), 4) for x in lin.reshape(-1, 3).mean(0)]
p = f'{OUT}/mean.json'; old = json.load(open(p)) if os.path.exists(p) else {}; old.update(META); json.dump(old, open(p, 'w')); print(len(META), 'sets')
