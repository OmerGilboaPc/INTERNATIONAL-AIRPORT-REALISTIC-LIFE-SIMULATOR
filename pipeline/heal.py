"""Repairs baked light maps: refills texels that lie inside other geometry and evens out the seams between coplanar charts."""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

def charts(W, A, k):
    """Every light map rectangle with the corner positions and the normal of its surface. k: texels per atlas unit."""
    tri = {}
    for (zone, mat, lm), b in W.bufs.items():
        if not lm: continue
        d = b.cat(); t = d['i'].reshape(-1, 3); r = d['l'][:, 0].astype(int)
        for q in t: tri.setdefault(r[q[0]], []).append((d['p'][q], d['l'][q][:, 1:], d['n'][q[0]]))
    out = []
    for i, it in enumerate(A.items):
        w, h, x, y, pg = it[:5]; flip = it[5]; T = tri.get(i)
        if T is None: continue
        flat = len(T) == 2 and all(np.dot(T[0][2], q[2]) > .999 for q in T)
        o = eu = ev = None
        if flat:                # affine map from chart (u, v) to the world
            P = np.concatenate([q[0] for q in T]); L = np.concatenate([q[1] for q in T]); C = np.linalg.lstsq(np.c_[np.ones(len(L)), L], P, rcond=None)[0]; o, eu, ev = C
        if flip: w, h = h, w; eu, ev = ev, eu
        out.append(dict(x=x * k, y=y * k, w=w * k, h=h * k, pg=pg, n=T[0][2], o=o, eu=eu, ev=ev))
    return out

def hidden(L, wide=17):
    """Texels that are black although the surface right beside them is lit."""
    ref = ndi.maximum_filter(ndi.uniform_filter(L, 5, mode='nearest'), wide, mode='nearest'); rim = np.ones(L.shape, bool); rim[8:-8, 8:-8] = False; bad = L < np.where(rim, .3, .1) * ref
    if not bad.any(): return bad
    for lim in (.5, .55, .6): bad |= ndi.binary_dilation(bad, np.ones((3, 3))) & (L < lim * ref)
    return ndi.binary_dilation(bad, np.ones((3, 3)))

def refill(v, bad):
    ok = (~bad).astype(np.float32); out = v.copy(); todo = bad.copy()
    for s in (1.2, 2.5, 5, 10, 20, 40):
        w = ndi.gaussian_filter(ok, s, mode='nearest'); f = todo & (w > .08 if s < 40 else todo)
        if f.any():
            for c in range(3): g = ndi.gaussian_filter(v[..., c] * ok, s, mode='nearest'); out[..., c][f] = g[f] / np.maximum(w[f], 1e-6)
            todo &= ~f
        if not todo.any(): break
    return out

def heal(maps, ch, page, band=14):
    """maps: light sets as (H, W, 3) arrays, changed in place, first row at v = 0."""
    ch = [c for c in ch if c['pg'] == page]; S = lambda c: (slice(c['y'], c['y'] + c['h']), slice(c['x'], c['x'] + c['w'])); n = 0
    for c in ch:
        if c['n'][1] > .5 or min(c['w'], c['h']) < 6: continue      # floors keep the contact shadows of what stands on them
        s = S(c); bad = hidden(sum(m[s].mean(2) for m in maps))
        if bad.any() and not bad.all():
            n += int(bad.sum())
            for m in maps: m[s] = refill(m[s], bad)
    # seams: both sides move to their common mean, fading out over the band
    E = []
    for i, c in enumerate(ch):
        if c['o'] is None: continue
        w, h = c['w'], c['h']; xs, ys = np.arange(w), np.arange(h)
        for q, (X, Y) in enumerate(((xs, 0 * xs), (xs, 0 * xs + h - 1), (0 * ys, ys), (0 * ys + w - 1, ys))):
            U = np.clip((X - .5) / max(w - 2, 1), 0, 1); V = np.clip((Y - .5) / max(h - 2, 1), 0, 1); P = c['o'] + U[:, None] * c['eu'] + V[:, None] * c['ev']; E.append((P, np.full(len(X), i), X, Y, np.full(len(X), q)))
    P = np.concatenate([e[0] for e in E]); I, X, Y, Q = (np.concatenate([e[k] for e in E]) for k in (1, 2, 3, 4)); N = np.array([c['n'] for c in ch])[I]; T = cKDTree(np.c_[P, N * .5]); D, J = T.query(np.c_[P, N * .5], k=6, distance_upper_bound=.06)
    J = np.where(np.isinf(D), 0, J); good = ~np.isinf(D) & (I[J] != I[:, None]); has = good.any(1); pick = J[np.arange(len(P)), good.argmax(1)]; ax, ay = np.array([c['x'] for c in ch])[I] + X, np.array([c['y'] for c in ch])[I] + Y; seams = 0
    for m in maps:
        v = m[ay, ax]; dv = np.where(has[:, None], (v[pick] - v) / 2, 0); a = 0
        for P_, i_, X_, Y_, Q_ in E:
            b = a + len(X_); d, hs = dv[a:b], has[a:b]; a = b
            if hs.mean() < .2: continue
            c = ch[i_[0]]; s = S(c); q = Q_[0]; dd = ndi.gaussian_filter1d(d, 1.5, axis=0, mode='nearest'); L = c['h'] if q < 2 else c['w']; B = min(band, L // 2)
            if B < 2: continue
            f = (.5 + .5 * np.cos(np.pi * np.arange(B) / B)).astype(np.float32); t = m[s]; seams += 1
            if q == 0: t[:B] += dd[None] * f[:, None, None]
            elif q == 1: t[-B:] += dd[None] * f[::-1, None, None]
            elif q == 2: t[:, :B] += dd[:, None] * f[None, :, None]
            else: t[:, -B:] += dd[:, None] * f[None, ::-1, None]
        np.maximum(m, 0, out=m)
        for c in ch:            # renew the margin around the chart
            s = S(c); M = 5; y0, y1, x0, x1 = c['y'], c['y'] + c['h'], c['x'], c['x'] + c['w']; H, W_ = m.shape[:2]; p = np.pad(m[s], ((M, M), (M, M), (0, 0)), 'edge'); a0, a1, b0, b1 = max(0, y0 - M), min(H, y1 + M), max(0, x0 - M), min(W_, x1 + M); m[a0:a1, b0:b1] = p[a0 - y0 + M:a1 - y0 + M, b0 - x0 + M:b1 - x0 + M]
    print(f'healed {n} texels, {seams // len(maps)} chart edges matched')
