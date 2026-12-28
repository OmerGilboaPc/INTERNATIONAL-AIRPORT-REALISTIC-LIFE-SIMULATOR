"""World context: architecture helpers on top of Geo plus instances, bake lights, signs, semantic points and walkable areas."""
from geo import *

class Proto:
    def __init__(self, name): self.name = name; self.g = Geo(); self.g.zone = name; self.emit = []
class World(Geo):
    def __init__(self, atlas):
        super().__init__(atlas); self.protos = {}; self.inst = {}; self.lights = []; self.signs = []; self.pts = {}; self.walk = []; self.links = []; self.doors = []; self.meta = {}
    # -- prototypes ------------------------------------------------------------------------------------------------
    def proto(self, name):
        p = Proto(name); self.protos[name] = p; return p.g
    def put(self, name, x, y, z, ry=0, s=1, solid=True, tint=None):
        """Place an instance; its collision boxes are copied to the world."""
        if name not in self.protos: raise KeyError(name)
        m = self.M @ trans(x, y, z) @ rot_y(ry) @ (scale(*s) if isinstance(s, (tuple, list)) else scale(s))
        self.inst.setdefault((self.zone, name), []).append((m, tint))
        if solid:
            old = self.M; self.M = m; g = self.protos[name].g
            for b in g.boxes:
                with self.at(b[0], b[1], b[2], b[6]): self.collide(-b[3], -b[4], -b[5], b[3], b[4], b[5], b[7])
            self.M = old
        return m
    # -- lights ----------------------------------------------------------------------------------------------------
    def area(self, x, y, z, sx, sz, watts, col=(1, .86, .7), down=True, dir=None):
        """Bake-only area light. Default faces down."""
        p = self.M @ V(x, y, z, 1); d = V(0, -1 if down else 1, 0) if dir is None else norm(self.M[:3, :3] @ V(*dir)); a = norm(self.M[:3, :3] @ V(1, 0, 0))
        self.lights.append(dict(p=p[:3].tolist(), d=d.tolist(), x=a.tolist(), sx=sx, sy=sz, w=watts, c=list(col)))
    # -- signs and points ------------------------------------------------------------------------------------------
    def sign(self, kind, o, u, v, **k):
        """Runtime-drawn panel: o = lower left, u = width vector, v = height vector."""
        M = self.M; P = lambda t: [round(float(q), 3) for q in (M[:3, :3] @ np.asarray(t, float) + M[:3, 3])]; D = lambda t: [round(float(q), 4) for q in M[:3, :3] @ np.asarray(t, float)]
        self.signs.append(dict(k=kind, o=P(o), u=D(u), v=D(v), zone=self.zone, **k))
    def pt(self, group, x, y, z, ry=0, **k):
        p = self.M @ V(x, y, z, 1); f = self.M[:3, :3] @ rot_y(ry)[:3, :3] @ V(0, 0, 1)
        self.pts.setdefault(group, []).append(dict(p=[round(float(t), 3) for t in p[:3]], r=round(math.atan2(f[0], f[2]), 4), **k))
    def walkable(self, x0, z0, x1, z1, y, tag=0): self.walk.append([x0, z0, x1, z1, y, tag])
    # -- architecture ----------------------------------------------------------------------------------------------
    def slab(self, mat, x0, z0, x1, z1, y, holes=(), lm=8, up=True, chunk=40):
        """Horizontal surface with rectangular holes, split into strips and chunks."""
        xs = sorted({x0, x1, *[c for h in holes for c in (h[0], h[2]) if x0 < c < x1], *np.arange(math.ceil(x0 / chunk) * chunk, x1, chunk).tolist()} | {x0})
        for a, b in zip(xs[:-1], xs[1:]):
            if b - a < 1e-6: continue
            cuts = [(h[1], h[3]) for h in holes if h[0] <= a + 1e-6 and h[2] >= b - 1e-6]; z = z0
            for c0, c1 in sorted(cuts) + [(z1, z1)]:
                if c0 - z > 1e-6:
                    if up: self.quad(mat, (a, y, c0), (b - a, 0, 0), (0, 0, z - c0), lm)
                    else: self.quad(mat, (a, y, z), (b - a, 0, 0), (0, 0, c0 - z), lm)
                z = max(z, c1)
    def wall(self, x0, z0, x1, z1, y0, y1, mat, mat2=None, t=.24, op=(), lm=5, reveal=None, col=True, ends=True, skirt=None):
        """Straight wall centred on the line. For walls along x, mat faces the left side of the direction (x0,z0)->(x1,z1) and mat2 the right; walls along z are the other way round. op: (s0, s1, height[, sill]) openings."""
        if abs(z1 - z0) > abs(x1 - x0): mat, mat2 = mat2, mat
        L = math.hypot(x1 - x0, z1 - z0); a = math.atan2(-(z1 - z0), x1 - x0); reveal = reveal or mat or mat2; ends = ends and reveal; H = y1 - y0; ops = sorted([(o[0], o[1], o[2], o[3] if len(o) > 3 else 0) for o in op])
        with self.at(x0, y0, z0, a):
            for side, mt in ((-1, mat), (1, mat2)):
                if mt is None: continue
                z = side * t / 2
                def q(s0, s1, h0, h1):
                    if s1 - s0 < 1e-4 or h1 - h0 < 1e-4: return
                    n = max(1, int(math.ceil((s1 - s0) / 40)))
                    for k in range(n):
                        a0, a1 = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
                        g = (.012 if h0 == 0 else 0, .012 if h1 == H else 0)       # reach a little into floor and ceiling so no light shows through the joint
                        if side > 0: self.quad(mt, (a0, h0, z), (a1 - a0, 0, 0), (0, h1 - h0, 0), lm, grow=g)
                        else: self.quad(mt, (a1, h0, z), (a0 - a1, 0, 0), (0, h1 - h0, 0), lm, grow=g)
                s = 0
                for o0, o1, oh, sill in ops: q(s, o0, 0, H); q(o0, o1, oh, H); q(o0, o1, 0, sill); s = o1
                q(s, L, 0, H)
                if skirt:
                    s = 0
                    for o0, o1, oh, sill in ops + [(L, L, 0, 0)]:
                        if o0 - s > .05: self.rbox(skirt, s, 0, z - .012, o0, .12, z + .012, .004)
                        s = o1
            for o0, o1, oh, sill in ops:
                if oh < H: self.quad(reveal, (o0, oh, -t / 2), (o1 - o0, 0, 0), (0, 0, t), lm)
                self.quad(reveal, (o0, sill, t / 2), (0, 0, -t), (0, oh - sill, 0), lm); self.quad(reveal, (o1, sill, -t / 2), (0, 0, t), (0, oh - sill, 0), lm)
                if sill: self.quad(reveal, (o0, sill, t / 2), (o1 - o0, 0, 0), (0, 0, -t), lm)
            if ends:
                self.quad(reveal, (0, 0, -t / 2), (0, 0, t), (0, H, 0), lm); self.quad(reveal, (L, 0, t / 2), (0, 0, -t), (0, H, 0), lm)
            if col:
                s = 0
                for o0, o1, oh, sill in ops + [(L, L, H, 0)]:
                    if o0 - s > .01: self.collide(s, 0, -t / 2, o0, min(H, 6), t / 2)
                    if sill > 0: self.collide(o0, 0, -t / 2, o1, sill, t / 2)
                    s = o1
    def glazing(self, x0, z0, x1, z1, y0, y1, dx=3, dy=3, glass='glass', frame='metal_white', fin=.32, op=(), col=True, fw=.07, spid=True):
        """Curtain wall: glass sheets, vertical fins and transoms. op = (s0, s1, height) door openings."""
        L = math.hypot(x1 - x0, z1 - z0); a = math.atan2(-(z1 - z0), x1 - x0); H = y1 - y0; n = max(1, round(L / dx)); w = L / n; rows = max(1, round(H / dy)); h = H / rows
        inop = lambda s, y=0: any(o[0] - .01 < s < o[1] + .01 and y < o[2] - .01 for o in op)
        with self.at(x0, y0, z0, a):
            for k in range(n + 1):
                s = k * w; y = max([o[2] for o in op if o[0] + .05 < s < o[1] - .05] + [0]); self.rbox(frame, s - fw / 2, y, -fin / 2, s + fw / 2, H, fin / 2, .008)
            for r in range(rows + 1):
                y = min(max(r * h, .06), H - .04); s = 0
                for o0, o1, oh in sorted([o for o in op if y < o[2] - .05]) + [(L, L, 0)]:
                    if o0 - s > .02: self.rbox(frame, s, y - .045, -.07, o0, y + .045, .07, .008)
                    s = o1
            for k in range(n):
                s0, s1 = k * w + .02, (k + 1) * w - .02; c = (s0 + s1) / 2; y = max([o[2] for o in op if o[0] < c < o[1]] + [.1]); self.quad(glass, (s0, y, .0), (s1 - s0, 0, 0), (0, H - y, 0))
            for o0, o1, oh in op:
                self.rbox(frame, o0, oh - .06, -.12, o1, oh + .1, .12, .01)
                for s in (o0, o1): self.rbox(frame, s - .06, 0, -.12, s + .06, oh, .12, .01)
            if col:
                s = 0
                for o0, o1, oh in sorted(op) + [(L, L, H)]:
                    if o0 - s > .01: self.collide(s, 0, -.15, o0, min(H, 6), .15)
                    s = o1
    def balustrade(self, x0, y, z0, x1, z1, h=1.1, col=True):
        L = math.hypot(x1 - x0, z1 - z0); a = math.atan2(-(z1 - z0), x1 - x0); n = max(1, round(L / 1.5)); w = L / n
        with self.at(x0, y, z0, a):
            for k in range(n): self.box('glass_rail', k * w + .01, .04, -.008, (k + 1) * w - .01, h - .04, .008, faces='zZ')
            self.rod('steel', (0, h, 0), (L, h, 0), .026, 12); self.rbox('steel', 0, -.02, -.035, L, .07, .035, .006)
            if col: self.collide(0, 0, -.06, L, h + .1, .06)
    def queue_line(self, pts, y):
        """Belt barrier through points: posts every 2 m plus belts."""
        for (xa, za), (xb, zb) in zip(pts[:-1], pts[1:]):
            L = math.hypot(xb - xa, zb - za); n = max(1, round(L / 2.0)); a = math.atan2(-(zb - za), xb - xa)
            with self.at(xa, y, za, a):
                for k in range(n + 1): self.put('stanchion', k * L / n, 0, 0, solid=False)
                for hh in (.92,): self.box('paint_navy', 0, hh - .025, -.0015, L, hh + .025, .0015, faces='zZ')
                self.collide(0, 0, -.05, L, 1.0, .05, 1)
