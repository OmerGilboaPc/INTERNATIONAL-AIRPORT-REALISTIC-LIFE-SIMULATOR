"""Builds every runtime asset for the airport.  python build.py geo|bake [--quality 1] [--spp 64] --ph <converted poly haven dir>"""
import argparse, base64, gzip, json, os, subprocess, sys, time
import numpy as np
import mats
from terminal import *
from props import build_props, load_ph, PH
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = ROOT + '/public/assets/world'; TMP = os.environ.get('BAKE_DIR') or os.path.dirname(os.path.abspath(__file__)) + '/out'
VOL = dict(o=[-112, .5, -48], d=[2.0, 1.6, 2.0], n=[113, 12, 57])

def make(a):
    A = Atlas(2048); W = World(A); build_props(W); import shopfit; shopfit.fit(W); load_ph(W, a.ph); build_terminal(W)
    import exterior; exterior.build(W)
    pages, use = A.pack(); print('lightmap pages', pages, f'{use:.0%}'); return W, A

def lm_uv(A, l):
    it = np.array(A.items, dtype=object); R = np.array([[i[2], i[3], i[4], i[5], i[0], i[1]] for i in A.items], float)[l[:, 0].astype(int)]; u, v = l[:, 1], l[:, 2]; f = R[:, 3] > 0
    u2, v2 = np.where(f, v, u), np.where(f, u, v); w, h = np.where(f, R[:, 5], R[:, 4]), np.where(f, R[:, 4], R[:, 5])
    return np.stack([(R[:, 0] + .5 + u2 * (w - 1)) / A.size, (R[:, 1] + .5 + v2 * (h - 1)) / A.size], 1), R[:, 2].astype(int)

def static_meshes(W, A):
    out = []
    for (zone, mat, lm), b in sorted(W.bufs.items()):
        d = b.cat()
        if not lm: out.append((f'{zone}|{mat}|-1', mat, d, None)); continue
        uv, page = lm_uv(A, d['l']); tri = d['i'].reshape(-1, 3); tp = page[tri[:, 0]]
        for pg in np.unique(tp):
            t = tri[tp == pg]; used, inv = np.unique(t, return_inverse=True); e = {k: d[k][used] for k in 'pnu'}; e['i'] = inv.reshape(-1); e['c'] = d['c'][used] if d['c'] is not None else None; e['uv1'] = uv[used]; out.append((f'{zone}|{mat}|{pg}', mat, e, pg))
    return out

def nav(W, res=.4, r=.32):
    """Walkable bitmaps per floor from floor rectangles minus inflated colliders. Tag bit marks staff areas."""
    floors = []
    B = np.array(W.boxes, float)
    for y in sorted({w[4] for w in W.walk}):
        ws = [w for w in W.walk if w[4] == y]; x0 = min(w[0] for w in ws); z0 = min(w[1] for w in ws); x1 = max(w[2] for w in ws); z1 = max(w[3] for w in ws); nx, nz = int(math.ceil((x1 - x0) / res)), int(math.ceil((z1 - z0) / res)); G = np.zeros((nz, nx), np.uint8)
        X, Z = np.meshgrid(x0 + (np.arange(nx) + .5) * res, z0 + (np.arange(nz) + .5) * res)
        for a, b, c, d, _, tag in ws: G[(X > a) & (X < c) & (Z > b) & (Z < d)] = 3 if tag else 1
        for h in W.meta.get('voids', {}).get(str(y), []): G[(X > h[0] - r) & (X < h[2] + r) & (Z > h[1] - r) & (Z < h[3] + r)] = 0
        for bx in B:
            if bx[1] + bx[4] < y + .12 or bx[1] - bx[4] > y + 1.6: continue
            R_ = math.hypot(bx[3], bx[5]) + r + res; i0, i1 = int((bx[0] - R_ - x0) / res), int((bx[0] + R_ - x0) / res) + 2; j0, j1 = int((bx[2] - R_ - z0) / res), int((bx[2] + R_ - z0) / res) + 2; i0, j0 = max(0, i0), max(0, j0)
            if i1 <= 0 or j1 <= 0 or i0 >= nx or j0 >= nz: continue
            dx, dz = X[j0:j1, i0:i1] - bx[0], Z[j0:j1, i0:i1] - bx[2]; c, s = math.cos(bx[6]), math.sin(bx[6]); lx, lz = dx * c - dz * s, dx * s + dz * c
            G[j0:j1, i0:i1][(abs(lx) < bx[3] + r) & (abs(lz) < bx[5] + r)] = 0
        floors.append(dict(y=y, x=x0, z=z0, nx=nx, nz=nz, res=res, d=base64.b64encode(gzip.compress(G.tobytes(), 9)).decode())); print(f'nav floor {y}: {nx}x{nz} open {(G > 0).mean():.0%}')
        W.navdbg = getattr(W, 'navdbg', {}); W.navdbg[y] = G
    return floors

def split_slivers(d, longest=24.0, thin=.5):
    """Halve the long edges of very thin triangles. Long slivers lose their depth precision and show through walls."""
    p, n, u, tri = d['p'], d['n'], d['u'], d['i'].reshape(-1, 3); ext = {k: d[k] for k in ('c', 'uv1') if d.get(k) is not None}; done = []
    while len(tri):
        q = p[tri]; e = np.linalg.norm(q - np.roll(q, -1, 1), axis=2); k = e.argmax(1); L = e.max(1); alt = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / np.maximum(L, 1e-9); m = (L > np.where(alt < .04, 9, longest)) & (alt < thin); done.append(tri[~m]); tri = tri[m]; k = k[m]
        if not len(tri): break
        r = np.arange(len(tri)); a, b, c = tri[r, k], tri[r, (k + 1) % 3], tri[r, (k + 2) % 3]; v = len(p) + r; mid = lambda x: np.concatenate([x, (x[a] + x[b]) / 2]); p, n, u = mid(p), mid(n), mid(u); ext = {q_: mid(x) for q_, x in ext.items()}; tri = np.concatenate([np.stack([a, v, c], 1), np.stack([v, b, c], 1)])
    return {**d, 'p': p, 'n': n, 'u': u, **ext, 'i': np.concatenate(done).reshape(-1)}

def geo(a):
    t = time.time(); W, A = make(a); os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
    W.meta['voids'] = {'6.0': [(-52.2, 10, -42.6, 16.6), (68.4, -32.1, 78, -28)], '0': []}
    st = static_meshes(W, A); n1 = write_glb(TMP + '/static.glb', [(n, m, split_slivers(d)) for n, m, d, _ in st])
    pm = [(f'{p.name}|{mat}', mat, b.cat()) for p in W.protos.values() for (z, mat, _), b in sorted(p.g.bufs.items())]; n2 = write_glb(TMP + '/props.glb', pm); print('static tris', n1, 'proto tris', n2)
    inst = []
    for (zone, name), lst in sorted(W.inst.items()):
        rows = []
        for M, tint in lst:
            s = np.linalg.norm(M[:3, :3], axis=0); rows += [*(round(float(v), 3) for v in M[:3, 3]), round(math.atan2(-M[2, 0] / s[0], M[0, 0] / s[0]), 4), *(round(float(v), 3) for v in s)]
        inst.append([zone, name, rows])
    fl = nav(W); w = dict(walk=W.walk, inst=inst, signs=W.signs, pts=W.pts, doors=W.doors, meta=W.meta, boxes=W.boxes, links=W.links, nav=fl, vol=VOL, gates=GATES, atlas=dict(pages=A.pages))
    json.dump(w, open(OUT + '/world.json', 'w'), separators=(',', ':')); mats.export(ROOT + '/src/data/materials.json')
    for n in ('static', 'props'): subprocess.check_call(['node', ROOT + '/pipeline/tools/pack.mjs', f'{TMP}/{n}.glb', f'{OUT}/{n}.amb'])
    from PIL import Image
    for y, G in W.navdbg.items(): Image.fromarray((G * 80).astype(np.uint8)).resize((G.shape[1] * 2, G.shape[0] * 2), 0).save(f'{TMP}/nav{int(y)}.png')
    print(f'geo {time.time() - t:.0f}s', {f: round(os.path.getsize(OUT + '/' + f) / 1e6, 2) for f in os.listdir(OUT)})

def scene(W, A, ph):
    from bake import Scene
    S = Scene(ph); lm = {}
    for name, mat, d, pg in static_meshes(W, A):
        if mat.startswith(('mark', 'decal')): continue      # paint lies on the ground; as geometry it would black out the light map below
        if pg is None: S.obj(S.mesh(name, d['p'], d['i'], [(mat, 0, len(d['i']) // 3)]))
        else: lm.setdefault(pg, []).append((mat, d))
    targets = {}
    for pg, lst in lm.items():
        N = T = 0; P = []; I = []; U = []; mm = []
        for mat, d in lst: P.append(d['p']); I.append(d['i'] + N); U.append(d['uv1']); N += len(d['p']); n = len(d['i']) // 3; mm.append((mat, T, T + n)); T += n
        targets[pg] = S.obj(S.mesh(f'LM{pg}', np.concatenate(P), np.concatenate(I), mm, np.concatenate(U), f'@{pg}'))
    ms = {}
    for (zone, name), lst in W.inst.items():
        if name not in ms:
            N = T = 0; P = []; I = []; mm = []
            for (z, mat, _), b in W.protos[name].g.bufs.items(): d = b.cat(); P.append(d['p']); I.append(d['i'] + N); N += len(d['p']); n = len(d['i']) // 3; mm.append((mat, T, T + n)); T += n
            ms[name] = S.mesh(name, np.concatenate(P), np.concatenate(I), mm)
        for M, _ in lst: S.obj(ms[name], M)
    if not any(k[0].startswith('ext') for k in W.bufs):
        g = np.array([[-500, -.05, 500], [500, -.05, 500], [500, -.05, -500], [-500, -.05, -500]], float); S.obj(S.mesh('ground', g, [0, 1, 2, 0, 2, 3], [('concrete_apron', 0, 2)]))
    S.lamps(W.lights); S.sun((.25, .62, .74)); return S, targets

def probe_object(S, vol=None):
    """Tiny cubes, one lightmap texel per face, hidden from every ray so they never shadow anything."""
    vol = vol or VOL; o, d, n = vol['o'], vol['d'], vol['n']; X = np.stack(np.meshgrid(*(o[k] + d[k] * np.arange(n[k]) for k in range(3)), indexing='ij'), -1).reshape(-1, 3); N = len(X); TW = 768; TH = int(math.ceil(N * 6 / TW)); r = .002
    ax = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float); P = []; U = []
    a1 = np.array([[0, 1, 0], [0, 0, 1], [0, 0, 1], [1, 0, 0], [1, 0, 0], [0, 1, 0]], float); a2 = np.cross(ax, a1)
    t = np.arange(N * 6).reshape(N, 6); cu, cv = t % TW, t // TW
    for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)): P.append(X[:, None] + r * (ax + sa * a1 + sb * a2)[None]); U.append(np.stack([(cu + .5 + sa * .5) / TW, (cv + .5 + sb * .5) / TH], -1))
    P = np.stack(P, 2).reshape(-1, 3); U = np.stack(U, 2).reshape(-1, 2); q = np.arange(N * 6)[:, None] * 4; I = np.concatenate([q, q + 1, q + 2, q, q + 2, q + 3], 1); ob = S.obj(S.mesh('PROBES', P, I, [('plaster', 0, N * 12)], U, '@P'))
    ob.data.materials[0].node_tree.nodes[1].inputs[0].default_value = (1, 1, 1, 1)
    ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = ob.visible_shadow = False; return ob, TW, TH, N

def bake(a):
    t = time.time(); W, A = make(a); os.makedirs(TMP, exist_ok=True); S, targets = scene(W, A, PH); sz = int(2048 * a.quality); sets = a.sets.split(','); pages = [int(p) for p in a.pages.split(',')] if a.pages else sorted(targets)
    print(f'scene {time.time() - t:.0f}s', flush=True)
    if a.probes:
        ob, TW, TH, N = probe_object(S)
        for w in sets: np.save(f'{TMP}/pr_{w}.npy', S.bake(ob, 'P', TW, TH, a.spp * 2, w, margin=0)[..., :3].reshape(-1, 3)[:N * 6].reshape(N, 6, 3))
    if not a.probes or a.pages:
        for pg in pages:
            for w in sets: r = S.bake(targets[pg], str(pg), sz, sz, a.spp, w); np.save(f'{TMP}/lm{pg}_{w}.npy', S.denoise(r)[..., :3].astype(np.float16))
    print(f'bake {time.time() - t:.0f}s')

SUN = .55     # share of sun bounce in the daylight set
def encode(a):
    """Combine bakes: lightmaps as brightness (fourth root, full size) plus tint (half size), and a quantised L1 irradiance volume."""
    from PIL import Image
    R = 4.0; pg = 0; rep = {}; rng = np.random.default_rng(1)
    def save(v, path, q): v = v * 255 + rng.uniform(-.5, .5, v.shape); Image.fromarray(np.clip(np.round(v), 0, 255).astype(np.uint8), 'L').save(path, quality=q, method=6)
    half = lambda v: v.reshape(v.shape[0] // 2, 2, v.shape[1] // 2, 2, 3).mean((1, 3))
    def level(v, name):      # tint: shares of red and blue side by side, .05 to .80 mapped to 0..1 (see src/core/lightmap.ts)
        save((np.clip(v.mean(2), 0, R) / R) ** .25, f'{OUT}/{name}.webp', 94); c = half(v); t = c.sum(2, keepdims=True); c = np.where(t > 1e-4, c / np.maximum(t, 1e-4), 1 / 3); save((np.concatenate([c[..., 0], c[..., 2]], 1) - .05) / .75, f'{OUT}/{name}_c.webp', 94)
    W, A = make(a); from heal import charts, heal
    while os.path.exists(f'{TMP}/lm{pg}_lamp.npy'):
        L = lambda w: np.maximum(np.nan_to_num(np.load(f'{TMP}/lm{pg}_{w}.npy').astype(np.float32)), 0)
        sets = [L('sky') + SUN * L('sun') * 3, L('lamp')]; heal(sets, charts(W, A, sets[0].shape[0] // A.size), pg)
        for nm, v in zip(('day', 'lamp'), sets):
            v = v[::-1]; level(v, f'lm{pg}_{nm}'); level(half(v), f'lm{pg}_{nm}_s'); rep[f'{pg}{nm}'] = [round(float(np.percentile(v, q)), 3) for q in (50, 90, 99)]
        pg += 1
    encode_volume(VOL['n'], lambda w: np.load(f'{TMP}/pr_{w}.npy'), OUT + '/probes.bin'); print('encoded', pg, 'pages', rep)

def encode_volume(n, v, path):
    """Ambient cubes -> L0 plus a directional term per axis, 8 bit, two light sets. v(set) gives (N, 6, 3) irradiance."""
    R = 4.0; buf = []
    for E in (v('sky') + SUN * v('sun') * 3, v('lamp')):
        E = np.nan_to_num(E).reshape(*n, 6, 3); bad = E.sum((3, 4)) < .004 * 18
        for _ in range(6):      # grow valid light into probes buried in slabs and walls
            if not bad.any(): break
            acc = np.zeros_like(E); cnt = np.zeros(E.shape[:3])
            for ax in range(3):
                for s in (-1, 1): ok = ~np.roll(bad, s, ax); acc += np.roll(E, s, ax) * ok[..., None, None]; cnt += ok
            fix = bad & (cnt > 0); E[fix] = (acc[fix] / cnt[fix][:, None, None]); bad &= ~fix
        c0 = E.mean(3); c1 = np.stack([(E[..., 0, :] - E[..., 1, :]) / 2, (E[..., 2, :] - E[..., 3, :]) / 2, (E[..., 4, :] - E[..., 5, :]) / 2], 3)   # x y z
        q0 = np.round(np.sqrt(np.clip(c0, 0, R) / R) * 255).astype(np.uint8); q1 = np.round(np.clip(c1 / np.maximum(c0[..., None, :], 1e-4), -1, 1) * 127 + 128).astype(np.uint8); buf += [q0, q1[..., 0, :], q1[..., 1, :], q1[..., 2, :]]
    data = np.stack(buf, 0).transpose(0, 3, 2, 1, 4)     # set, z, y, x, rgb (x fastest, then y, then z)
    open(path, 'wb').write(gzip.compress(data.tobytes(), 9)); print('volume', data.shape, os.path.getsize(path) // 1000, 'kB')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--ph'); ap.add_argument('--quality', type=float, default=1); ap.add_argument('--spp', type=int, default=64); ap.add_argument('--sets', default='lamp,sky,sun'); ap.add_argument('--pages', default=''); ap.add_argument('--probes', action='store_true')
    a = ap.parse_args(); dict(geo=geo, bake=bake, encode=encode)[a.cmd](a)
