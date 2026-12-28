"""Procedural geometry kernel for the airport.

Coordinates follow three.js: x east, y up, z south (metres). Every primitive writes positions, normals, UV0 in
metres (materials decide the tile size) and, for lightmapped surfaces, a rectangle in a shared lightmap atlas (UV1).
"""
import math, json, struct
from contextlib import contextmanager
import numpy as np

V = lambda *a: np.array(a, dtype=np.float64)

def norm(v):
    v = np.asarray(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.where(n < 1e-12, 1, n)

def rot_y(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0] = c; m[0, 2] = s; m[2, 0] = -s; m[2, 2] = c; return m
def rot_x(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[1, 1] = c; m[1, 2] = -s; m[2, 1] = s; m[2, 2] = c; return m
def rot_z(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0] = c; m[0, 1] = -s; m[1, 0] = s; m[1, 1] = c; return m
def trans(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m
def scale(x, y=None, z=None):
    y = x if y is None else y; z = x if z is None else z; return np.diag([x, y, z, 1.0])

class Atlas:
    """Shelf packer for lightmap rectangles. Rect edges sit on texel centres so neighbouring quads match exactly."""
    PAD = 3
    def __init__(self, size=2048): self.size = size; self.items = []; self.pages = 0
    def add(self, w, h): self.items.append([w, h, 0, 0, 0]); return len(self.items) - 1
    def pack(self):
        P = self.PAD; S = self.size
        order = sorted(range(len(self.items)), key=lambda i: (-min(self.items[i][:2]), -max(self.items[i][:2])))
        pages = []   # each: list of shelves [y, h, x]
        for i in order:
            it = self.items[i]; it.append(False)
            w, h = it[0], it[1]
            if h > w: w, h = h, w; it[5] = True
            w2, h2 = w + 2 * P, h + 2 * P
            if w2 > S: raise ValueError(f'lightmap rect too large {it}')
            best = None
            for pi, pg in enumerate(pages):
                for sh in pg['sh']:
                    if h2 <= sh[1] and sh[2] + w2 <= S:
                        waste = sh[1] - h2
                        if best is None or waste < best[0]: best = (waste, pi, sh)
                if best: break
            if best and best[0] <= max(4, h2 * .35):
                _, pi, sh = best
            else:
                pi = None
                for k, pg in enumerate(pages):
                    if pg['y'] + h2 <= S: pi = k; break
                if pi is None: pages.append({'y': 0, 'sh': []}); pi = len(pages) - 1
                pg = pages[pi]; sh = [pg['y'], h2, 0]; pg['sh'].append(sh); pg['y'] += h2
            it[2], it[3], it[4] = sh[2] + P, sh[0] + P, pi; sh[2] += w2
        self.pages = len(pages)
        used = sum((i[0] + 2 * P) * (i[1] + 2 * P) for i in self.items)
        return self.pages, used / (S * S * max(1, self.pages))

class Buf:
    __slots__ = ('p', 'n', 'u', 'l', 'i', 'c', 'nv')
    def __init__(self): self.p = []; self.n = []; self.u = []; self.l = []; self.i = []; self.c = []; self.nv = 0
    def add(self, p, n, u, idx, lm=None, col=None):
        p = np.asarray(p, float); k = len(p)
        self.p.append(p); self.n.append(np.asarray(n, float)); self.u.append(np.asarray(u, float))
        self.i.append(np.asarray(idx, np.int64).reshape(-1) + self.nv)
        self.l.append(lm if lm is not None else np.zeros((k, 3)))
        self.c.append(col); self.nv += k
    def cat(self):
        cols = None
        if any(c is not None for c in self.c):
            cols = np.concatenate([np.broadcast_to(np.asarray(c if c is not None else (1, 1, 1), float), (len(p), 3)) for c, p in zip(self.c, self.p)])
        return dict(p=np.concatenate(self.p), n=np.concatenate(self.n), u=np.concatenate(self.u), l=np.concatenate(self.l),
                    i=np.concatenate(self.i), c=cols)

class Geo:
    """Mesh accumulator with a transform stack. Buffers are keyed by (zone, material)."""
    def __init__(self, atlas=None):
        self.bufs = {}; self.M = np.eye(4); self.zone = 'z'; self.atlas = atlas; self.flip = False; self.col = None; self.boxes = []
    def buf(self, mat, lm=False):
        k = (self.zone, mat, bool(lm)); b = self.bufs.get(k)
        if b is None: b = self.bufs[k] = Buf()
        return b
    @contextmanager
    def at(self, x=0, y=0, z=0, ry=0, rx=0, rz=0, s=None, m=None):
        old = self.M; L = trans(x, y, z) @ rot_y(ry) @ rot_x(rx) @ rot_z(rz)
        if s is not None: L = L @ (scale(*s) if isinstance(s, (tuple, list)) else scale(s))
        if m is not None: L = L @ m
        self.M = old @ L
        try: yield self
        finally: self.M = old
    @contextmanager
    def z(self, name):
        old = self.zone; self.zone = name
        try: yield self
        finally: self.zone = old
    @contextmanager
    def tint(self, c):
        old = self.col; self.col = c
        try: yield self
        finally: self.col = old
    def _emit(self, mat, p, n, u, idx, lm=None, tri=False):
        M = self.M; p = np.asarray(p, float); n = np.asarray(n, float)
        P = p @ M[:3, :3].T + M[:3, 3]
        A = M[:3, :3]; d = np.linalg.det(A)
        N = norm(n @ np.linalg.inv(A)) if abs(d) > 1e-12 else n   # inverse transpose, row vector form
        idx = np.asarray(idx).reshape(-1, 3)
        if d < 0: idx = idx[:, ::-1]
        bad = ~(np.linalg.norm(N, axis=1) > .5)
        if bad.any() and len(idx):              # surfaces that collapse to a line: use the faces around the vertex
            q = P[idx]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); acc = np.zeros_like(P)
            for k in range(3): np.add.at(acc, idx[:, k], fn)
            acc[np.linalg.norm(acc, axis=1) < 1e-12] = (0, 1, 0); N = np.array(N); N[bad] = norm(acc)[bad]
        self.buf(mat, lm is not None).add(P, N, u, idx, lm, self.col)

    # ---- flat pieces -------------------------------------------------------------------------------------------
    def quad(self, mat, o, u, v, lm=0, uvo=None, uvs=1.0, two=False, grow=(0, 0)):
        """Quad o, o+u, o+u+v, o+v; normal = u x v. lm = lightmap texels per metre (0: probe lit). grow: extra length at both ends of v that the light map ignores."""
        o, u, v = (np.asarray(t, float) for t in (o, u, v)); n = norm(np.cross(u, v)); lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        e = norm(v); p = np.array([o - e * grow[0], o + u - e * grow[0], o + u + v + e * grow[1], o + v + e * grow[1]])
        if uvo is None:
            # world aligned so tiles run through neighbouring quads
            W = p @ self.M[:3, :3].T + self.M[:3, 3]; wu = norm(self.M[:3, :3] @ u); wv = norm(self.M[:3, :3] @ v)
            uv = np.stack([W @ wu, W @ wv], 1) * uvs
        else:
            a, b = uvo; uv = np.array([[a, b], [a + lu, b], [a + lu, b + lv], [a, b + lv]]) * uvs
        L = None
        if lm and self.atlas is not None:
            w = max(2, int(math.ceil(lu * lm)) + 1); h = max(2, int(math.ceil(lv * lm)) + 1)
            S = self.atlas.size - 8; w = min(w, S); h = min(h, S)
            r = self.atlas.add(w, h); L = np.array([[r, 0, 0], [r, 1, 0], [r, 1, 1], [r, 0, 1]], float)
        self._emit(mat, p, np.repeat(n[None], 4, 0), uv, [0, 1, 2, 0, 2, 3], L)
        if two: self.quad(mat, o + v, u, -v, lm, uvo, uvs)
    def quad01(self, mat, o, u, v, rect=(0, 0, 1, 1)):
        """Quad with 0..1 UVs (screens, signs, decals)."""
        o, u, v = (np.asarray(t, float) for t in (o, u, v)); n = norm(np.cross(u, v)); a, b, c, d = rect
        self._emit(mat, [o, o + u, o + u + v, o + v], np.repeat(n[None], 4, 0), [[a, b], [c, b], [c, d], [a, d]], [0, 1, 2, 0, 2, 3])
    def poly(self, mat, pts, normal=(0, 1, 0)):
        """Convex planar polygon."""
        p = np.asarray(pts, float); n = norm(normal); k = len(p)
        c = np.cross(p[1] - p[0], p[2] - p[0])
        idx = [(0, i, i + 1) if c @ n > 0 else (0, i + 1, i) for i in range(1, k - 1)]
        a = norm(np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0))); b = np.cross(n, a)
        self._emit(mat, p, np.repeat(n[None], k, 0), np.stack([p @ a, p @ b], 1), idx)

    def box(self, mat, x0, y0, z0, x1, y1, z1, lm=0, faces='xXyYzZ', col=False):
        """Axis aligned box given by min/max corners. faces: lower case = negative side."""
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        if 'Y' in faces: self.quad(mat, (x0, y1, z1), (dx, 0, 0), (0, 0, -dz), lm)
        if 'y' in faces: self.quad(mat, (x0, y0, z0), (dx, 0, 0), (0, 0, dz), lm)
        if 'Z' in faces: self.quad(mat, (x0, y0, z1), (dx, 0, 0), (0, dy, 0), lm)
        if 'z' in faces: self.quad(mat, (x1, y0, z0), (-dx, 0, 0), (0, dy, 0), lm)
        if 'X' in faces: self.quad(mat, (x1, y0, z1), (0, 0, -dz), (0, dy, 0), lm)
        if 'x' in faces: self.quad(mat, (x0, y0, z0), (0, 0, dz), (0, dy, 0), lm)
        if col: self.collide(x0, y0, z0, x1, y1, z1)
    def rbox(self, mat, x0, y0, z0, x1, y1, z1, r=0.01, col=False):
        """Bevelled box: flat faces keep their normals and a one segment bevel blends between them."""
        c = V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); h = V(x1 - x0, y1 - y0, z1 - z0) / 2; r = min(r, h.min() * .98)
        ax = int(h.argmax())
        if h[ax] * 2 > 24 and h[ax] * 2 / r > 900:       # hairline bevels on very long parts turn into slivers that lose depth precision
            n = int(math.ceil(h[ax] * 2 / 5)); lo = [x0, y0, z0]; hi = [x1, y1, z1]; e = 'xyz'[ax]
            for k in range(n):
                a = list(lo); b = list(hi); a[ax] = lo[ax] + 2 * h[ax] * k / n; b[ax] = lo[ax] + 2 * h[ax] * (k + 1) / n; self.box(mat, *a, *b, faces=''.join(f for f in 'xXyYzZ' if f.lower() != e or (k == 0 and f == e) or (k == n - 1 and f == e.upper())))
            if col: self.collide(x0, y0, z0, x1, y1, z1)
            return
        P = []; N = []; U = []; idx = []; key = {}
        for ax in range(3):
            a, b = (ax + 1) % 3, (ax + 2) % 3
            for s in (-1, 1):
                base = len(P)
                for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    q = np.zeros(3); q[ax] = s * h[ax]; q[a] = sa * (h[a] - r); q[b] = sb * (h[b] - r)
                    sg = [0, 0, 0]; sg[ax] = s; sg[a] = sa; sg[b] = sb; key[(ax, tuple(sg))] = len(P)
                    P.append(q + c); n = np.zeros(3); n[ax] = s; N.append(n)
                    w = q + c; U.append((w[0], w[1]) if ax == 2 else ((w[2], w[1]) if ax == 0 else (w[0], w[2])))
                idx += [(base, base + 1, base + 2), (base, base + 2, base + 3)] if s > 0 else [(base, base + 2, base + 1), (base, base + 3, base + 2)]
        def tri(a, b, d):
            n = np.cross(P[b] - P[a], P[d] - P[a]); m = (P[a] + P[b] + P[d]) / 3 - c
            idx.append((a, b, d) if n @ m > 0 else (a, d, b))
        for ax in range(3):       # 12 edges, parallel to axis ax
            a, b = (ax + 1) % 3, (ax + 2) % 3
            for sa in (-1, 1):
                for sb in (-1, 1):
                    def k(face, e):
                        sg = [0, 0, 0]; sg[ax] = e; sg[a] = sa; sg[b] = sb; return key[(face, tuple(sg))]
                    A, B, C, D = k(a, -1), k(a, 1), k(b, 1), k(b, -1); tri(A, B, C); tri(A, C, D)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1): tri(key[(0, (sx, sy, sz))], key[(1, (sx, sy, sz))], key[(2, (sx, sy, sz))])
        self._emit(mat, P, N, U, idx)
        if col: self.collide(x0, y0, z0, x1, y1, z1)

    # ---- curved pieces -----------------------------------------------------------------------------------------
    def grid(self, mat, P, uv=None, closed_u=False, closed_v=False, flip=False, smooth=True, two=False):
        """Surface from a (nu, nv, 3) point grid with smooth normals. Normal = dP/du x dP/dv."""
        P = np.asarray(P, float); nu, nv = P.shape[:2]
        def diff(A, ax, closed):
            if closed:
                B = A if not np.allclose(np.take(A, 0, ax), np.take(A, -1, ax)) else np.delete(A, -1, ax)
                g = (np.roll(B, -1, ax) - np.roll(B, 1, ax))
                return g if B.shape == A.shape else np.concatenate([g, np.take(g, [0], ax)], ax)
            return np.gradient(A, axis=ax)
        du, dv = diff(P, 0, closed_u), diff(P, 1, closed_v)
        # degenerate rows (poles) borrow the neighbour's tangent
        for d, ax in ((du, 0), (dv, 1)):
            bad = np.linalg.norm(d, axis=2) < 1e-9
            if bad.any():
                if ax == 1:
                    for i in range(nu):
                        if bad[i].all(): d[i] = d[min(i + 1, nu - 1)] if i == 0 else d[i - 1]
                else:
                    for j in range(nv):
                        if bad[:, j].all(): d[:, j] = d[:, min(j + 1, nv - 1)] if j == 0 else d[:, j - 1]
        N = norm(np.cross(du, dv)) * (-1 if flip else 1)
        if uv is None:
            su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).max(1))])
            sv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).max(0))])
            uv = np.stack(np.meshgrid(su, sv, indexing='ij'), 2)
        i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); a = (i * nv + j).ravel(); b = a + nv; c = b + 1; d = a + 1
        idx = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        if flip: idx = idx[:, ::-1]
        if smooth: self._emit(mat, P.reshape(-1, 3), N.reshape(-1, 3), np.asarray(uv).reshape(-1, 2), idx)
        else:
            q = P.reshape(-1, 3)[idx]; fn = norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]))
            self._emit(mat, q.reshape(-1, 3), np.repeat(fn, 3, 0), np.asarray(uv).reshape(-1, 2)[idx].reshape(-1, 2), np.arange(len(idx) * 3))
        if two: self.grid(mat, P, uv, closed_u, closed_v, not flip, smooth)
    def lathe(self, mat, prof, seg=24, a0=0, a1=2 * math.pi, crease=35):
        """Revolve (radius, y) profile around y. Hard edges where the profile turns more than `crease` degrees."""
        for part in split_profile(prof, crease):
            r = np.array(part, float); t = np.linspace(a0, a1, seg + 1)
            P = np.stack([r[:, None, 0] * np.sin(t), np.repeat(r[:, 1:2], seg + 1, 1), r[:, None, 0] * np.cos(t)], 2)
            d = np.gradient(r, axis=0) if len(r) > 1 else r; nr = norm(np.stack([d[:, 1], -d[:, 0]], 1))
            N = np.stack([nr[:, None, 0] * np.sin(t), np.repeat(nr[:, 1:2], seg + 1, 1), nr[:, None, 0] * np.cos(t)], 2)
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))]); R = max(r[:, 0].max(), .01)
            uv = np.stack([np.repeat((t * R)[None], len(r), 0), np.repeat(s[:, None], seg + 1, 1)], 2)
            n = seg + 1; i, j = np.meshgrid(np.arange(len(r) - 1), np.arange(seg), indexing='ij'); a = (i * n + j).ravel(); b = a + n
            idx = np.concatenate([np.stack([a, a + 1, b + 1], 1), np.stack([a, b + 1, b], 1)])
            q = P.reshape(-1, 3)[idx]; keep = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) > 1e-10
            self._emit(mat, P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2), idx[keep])
    def cyl(self, mat, x, y0, z, r, y1, seg=20, r1=None, caps=True, bevel=0):
        r1 = r if r1 is None else r1
        prof = ([(0, y0)] if caps else []) + ([(r - bevel, y0), (r, y0 + bevel)] if bevel else [(r, y0)]) + ([(r1, y1 - bevel), (r1 - bevel, y1)] if bevel else [(r1, y1)]) + ([(0, y1)] if caps else [])
        with self.at(x, 0, z): self.lathe(mat, prof, seg)
    def rod(self, mat, a, b, r, seg=10, caps=True):
        """Cylinder between two points."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); d = d / L
        x = norm(np.cross(d, (0, 1, 0) if abs(d[1]) < .95 else (1, 0, 0))); z = np.cross(x, d); m = np.eye(4); m[:3, 0] = x; m[:3, 1] = d; m[:3, 2] = z; m[:3, 3] = a
        n = int(math.ceil(L / 2)) if L > 10 else 1      # an edge-on facet can take its depth from either end, so long rails are built from short pieces
        with self.at(m=m): self.lathe(mat, ([(0, 0)] if caps else []) + [(r, L * k / n) for k in range(n + 1)] + ([(0, L)] if caps else []), seg)
    def tube(self, mat, path, r, seg=8, closed=False, caps=True):
        """Round tube along a polyline (rotation minimising frames)."""
        P = np.asarray(path, float); n = len(P); T = norm(np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0))
        u = norm(np.cross(T[0], (0, 1, 0) if abs(T[0][1]) < .9 else (1, 0, 0))); U = [u]
        for k in range(1, n): u = u - T[k] * (u @ T[k]); u = norm(u); U.append(u)
        U = np.array(U); W = np.cross(T, U); t = np.linspace(0, 2 * math.pi, seg + 1); r = np.broadcast_to(np.asarray(r, float), (n,))
        G = P[:, None] + r[:, None, None] * (np.cos(t)[None, :, None] * U[:, None] + np.sin(t)[None, :, None] * W[:, None])
        if closed: G = np.concatenate([G, G[:1]])
        self.grid(mat, G, closed_v=True, closed_u=closed, flip=True)
        if caps and not closed:
            for k, s in ((0, -1), (-1, 1)): self.poly(mat, G[k][:-1], T[k] * s)
    def extrude(self, mat, prof, x0, x1, closed=True, caps=True, crease=30, capmat=None, two=False):
        """Extrude a (z, y) outline along x. Outline counter-clockwise seen from +x looks like z right->left: outward normals."""
        pr = [tuple(p) for p in prof]
        if closed and pr[0] != pr[-1]: pr.append(pr[0])
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pr[:-1], pr[1:])) if closed else 1
        if area < 0: pr = pr[::-1]
        s0 = 0
        for part in split_profile(pr, crease, closed):
            q = np.array(part, float); d = np.gradient(q, axis=0) if len(q) > 1 else q; nn = norm(np.stack([d[:, 1], -d[:, 0]], 1)); k = len(q)
            s = s0 + np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); s0 = s[-1]
            P = np.concatenate([np.stack([np.full(k, x), q[:, 1], q[:, 0]], 1) for x in (x0, x1)]); N = np.tile(np.stack([np.zeros(k), nn[:, 1], nn[:, 0]], 1), (2, 1))
            uv = np.concatenate([np.stack([np.full(k, x), s], 1) for x in (x0, x1)]); a = np.arange(k - 1)
            idx = np.concatenate([np.stack([a, a + 1, a + 1 + k], 1), np.stack([a, a + 1 + k, a + k], 1)])
            t = P[idx[0]]; g = np.cross(t[1] - t[0], t[2] - t[0])
            if g @ N[idx[0][0]] < 0: idx = idx[:, ::-1]
            self._emit(mat, P, N, uv, idx)
            if two: self._emit(mat, P, -N, uv, idx[:, ::-1])
        if closed and caps:
            q = np.array(pr[:-1], float); tri = earclip(q)
            for x, s in ((x0, -1), (x1, 1)):
                P = np.stack([np.full(len(q), x), q[:, 1], q[:, 0]], 1); idx = np.array(tri); t = P[idx[0]]
                if np.cross(t[1] - t[0], t[2] - t[0])[0] * s < 0: idx = idx[:, ::-1]
                self._emit(capmat or mat, P, np.tile([s, 0, 0], (len(q), 1)), q, idx)
    def sphere(self, mat, x, y, z, r, seg=16, rings=10, sy=1):
        with self.at(x, y, z, s=(1, sy, 1)): self.lathe(mat, [(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0, math.pi, rings + 1)], seg, crease=60)

    # ---- collision ---------------------------------------------------------------------------------------------
    def collide(self, x0, y0, z0, x1, y1, z1, kind=0):
        """Oriented (yaw only) collision box in world space: centre, half size, yaw."""
        c = self.M @ np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, 1]); sc = np.linalg.norm(self.M[:3, :3], axis=0)
        yaw = math.atan2(-self.M[2, 0], self.M[0, 0])
        self.boxes.append([*(round(float(t), 3) for t in c[:3]), *(round(float(t), 3) for t in (V(x1 - x0, y1 - y0, z1 - z0) / 2 * sc)), round(yaw, 4), kind])

def split_profile(prof, crease=35, closed=False):
    """Split a polyline where it turns sharply so each part can be smooth shaded."""
    p = [np.asarray(q, float) for q in prof]; parts = []; cur = [p[0]]
    for k in range(1, len(p)):
        if np.linalg.norm(p[k] - p[k - 1]) < 1e-9: continue
        cur.append(p[k])
        if k < len(p) - 1:
            a, b = norm(p[k] - p[k - 1]), norm(p[k + 1] - p[k])
            if a @ b < math.cos(math.radians(crease)): parts.append(cur); cur = [p[k]]
    parts.append(cur); return [q for q in parts if len(q) > 1]

def earclip(q):
    n = len(q); idx = list(range(n)); tris = []
    area = sum(q[i][0] * q[(i + 1) % n][1] - q[(i + 1) % n][0] * q[i][1] for i in range(n)); sgn = 1 if area > 0 else -1
    cr = lambda a, b, c: ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) * sgn
    guard = 0
    while len(idx) > 3 and guard < 5000:
        guard += 1; done = False
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cr(q[a], q[b], q[c]) <= 1e-12: continue
            if any(cr(q[a], q[b], q[o]) >= -1e-12 and cr(q[b], q[c], q[o]) >= -1e-12 and cr(q[c], q[a], q[o]) >= -1e-12 for o in idx if o not in (a, b, c)): continue
            tris.append((a, b, c)); idx.pop(k); done = True; break
        if not done: idx.pop(0) if len(idx) > 3 else None
    tris.append(tuple(idx)); return tris

# ---- outlines -------------------------------------------------------------------------------------------------------
def arc(cx, cy, r, a0, a1, n=8): return [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(math.radians(a0), math.radians(a1), n + 1)]
def rrect(x0, y0, x1, y1, r, n=4): return arc(x1 - r, y0 + r, r, -90, 0, n) + arc(x1 - r, y1 - r, r, 0, 90, n) + arc(x0 + r, y1 - r, r, 90, 180, n) + arc(x0 + r, y0 + r, r, 180, 270, n)

# ---- GLB export ----------------------------------------------------------------------------------------------------
def write_glb(path, meshes, extras=None):
    """meshes: list of (name, material, dict(p,n,u,l,i,c)). UV1 is only written when `l` holds real atlas UVs."""
    blob = bytearray(); views = []; acc = []; mats = []; matid = {}; ms = []; nodes = []
    def view(a, target):
        while len(blob) % 4: blob.append(0)
        o = len(blob); b = a.tobytes(); blob.extend(b); views.append(dict(buffer=0, byteOffset=o, byteLength=len(b), target=target)); return len(views) - 1
    def accessor(a, typ, ct, target, mm=False):
        d = dict(bufferView=view(a, target), componentType=ct, count=len(a), type=typ)
        if mm: d['min'] = [float(x) for x in a.min(0)]; d['max'] = [float(x) for x in a.max(0)]
        acc.append(d); return len(acc) - 1
    for name, mat, m in meshes:
        if len(m['i']) == 0: continue
        if mat not in matid: matid[mat] = len(mats); mats.append(dict(name=mat))
        at = dict(POSITION=accessor(m['p'].astype(np.float32), 'VEC3', 5126, 34962, True), NORMAL=accessor(m['n'].astype(np.float32), 'VEC3', 5126, 34962),
                  TEXCOORD_0=accessor(m['u'].astype(np.float32), 'VEC2', 5126, 34962))
        if m.get('uv1') is not None: at['TEXCOORD_1'] = accessor(m['uv1'].astype(np.float32), 'VEC2', 5126, 34962)
        if m.get('c') is not None:
            c = np.concatenate([m['c'], np.ones((len(m['c']), 1))], 1); at['COLOR_0'] = accessor(np.round(np.clip(c, 0, 1) * 255).astype(np.uint8), 'VEC4', 5121, 34962); acc[-1]['normalized'] = True
        i = m['i']; i = i.astype(np.uint16) if i.max() < 65535 else i.astype(np.uint32)
        ind = accessor(i, 'SCALAR', 5123 if i.dtype == np.uint16 else 5125, 34963)
        ms.append(dict(name=name, primitives=[dict(attributes=at, indices=ind, material=matid[mat])])); nodes.append(dict(name=name, mesh=len(ms) - 1))
    while len(blob) % 4: blob.append(0)
    j = dict(asset=dict(version='2.0', generator='airport pipeline'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=ms, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    if extras: j['scenes'][0]['extras'] = extras
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob))); f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack('<II', len(blob), 0x004E4942)); f.write(blob)
    return sum(len(m['i']) // 3 for _, _, m in meshes)
