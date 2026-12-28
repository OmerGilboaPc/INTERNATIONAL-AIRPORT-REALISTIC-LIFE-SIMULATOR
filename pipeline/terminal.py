"""Aurelia International, Terminal 1: two public levels, airside concourse, back of house."""
from world import *
L2 = 6.0; WARM = (1, .80, .58); NEUT = (1, .90, .78); COOL = (.88, .95, 1)
GATES = [dict(id='A1', x=-80, wide=True, bx=-64), dict(id='A2', x=-30, wide=False, bx=-17), dict(id='A3', x=10, wide=False, bx=23), dict(id='A4', x=50, wide=False, bx=63), dict(id='A5', x=90, wide=False, bx=103)]
hall_y = lambda x: L2 + 12.2 + 1.7 * math.cos(2 * math.pi * x / 24)
conc_y = lambda x, z: L2 + 7.2 + (-26 - z) * .15 + .7 * math.cos(2 * math.pi * x / 24)

def strip(W, x0, y, z0, x1, z1, mat='emit_white', w=None, col=NEUT):
    """Recessed ceiling light line plus its bake light."""
    W.quad(mat, (x0, y, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0))
    if w: W.area((x0 + x1) / 2, y - .02, (z0 + z1) / 2, x1 - x0, z1 - z0, w, col)
def downlights(W, x0, z0, x1, z1, y, nx, nz, w, col=WARM, r=.09):
    for i in range(nx):
        for k in range(nz):
            x = x0 + (x1 - x0) * (i + .5) / nx; z = z0 + (z1 - z0) * (k + .5) / nz; W.put('downlight', x, y, z, solid=False)
    W.area((x0 + x1) / 2, y - .03, (z0 + z1) / 2, (x1 - x0) * .92, (z1 - z0) * .92, w, col)

def ceiling_flat(W, x0, z0, x1, z1, y, mat='ceiling_white', lm=4, holes=()): W.slab(mat, x0, z0, x1, z1, y, holes, lm, up=False)

def relief(W, L, H, mat='wood_panel', depth=.34, sp=.19, w=.075, back='wood_dark', phase=0.0, glow=True):
    """Sculpted timber wall in local space: vertical fins of varying depth that together form rolling waves. Wall face at z=0, room towards +z."""
    if back: W.quad(back, (0, 0, .012), (L, 0, 0), (0, H, 0), 5)
    ys = np.linspace(0, H, max(8, int(H * 2.3))); n = int(L / sp)
    for i in range(n):
        x = (i + .5) * L / n; d = .05 + depth * (.5 + .5 * np.sin(x * .42 + phase + 1.15 * np.sin(ys * .85 + x * .16))) ** 1.25
        for a, b, fl in ((lambda y, q: (x - w / 2, y, q), lambda y, q: (x + w / 2, y, q), False),):
            W.grid(mat, np.array([[a(y, q), b(y, q)] for y, q in zip(ys, d)]), uv=np.array([[(y, 0), (y, w)] for y in ys]), smooth=False, flip=True)
        for s in (-1, 1): W.grid(mat, np.array([[(x + s * w / 2, y, 0), (x + s * w / 2, y, q)] for y, q in zip(ys, d)]), uv=np.array([[(y, 0), (y, q)] for y, q in zip(ys, d)]), smooth=False, flip=s < 0)
    if glow:
        W.rbox('metal_black', 0, -.02, 0, L, .05, depth + .16, .01); W.quad('emit_warm', (.05, .052, depth + .13), (L - .1, 0, 0), (0, 0, -.07)); W.area(L / 2, .1, depth + .1, L * .96, .08, 14 * L, WARM, down=False)
def raft(W, x, z, y, a, b, col=NEUT):
    """Floating timber ceiling panel with rounded ends and a glowing edge."""
    r = a; S = 14; o = [(x + r * math.cos(t), z + b - r + r * math.sin(t)) for t in np.linspace(0, math.pi, S)] + [(x + r * math.cos(t), z - b + r + r * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, S)]; o.append(o[0])
    rim = lambda k, h: [(x + (p - x) * k, h, q if abs(q - z) < 1e-6 else z + (q - z) * (1 - (1 - k) * a / b)) for p, q in o]
    G = np.stack([np.array(rim(1, y)), np.array(rim(1, y + .12))]); W.grid('wood_panel', G, uv=np.stack([np.array([(i * .4, 0) for i in range(len(o))]), np.array([(i * .4, .12) for i in range(len(o))])]), smooth=False, flip=True)
    G = np.stack([np.array(rim(.955, y + .13)), np.array(rim(.955, y + .2))]); W.grid('emit_warm', G, smooth=False, flip=True)
    W.poly('ceiling_black', [(p, y + .02, q) for p, _, q in rim(.995, 0)[:-1]], (0, -1, 0))
    for zz in np.arange(z - b + .1, z + b, .16):
        d = max(0, abs(zz - z) - (b - r)); h = math.sqrt(max(0, r * r - d * d)) * .985
        if h > .25: W.box('wood_slat', x - h, y - .015, zz - .05, x + h, y + .03, zz + .05, faces='yzZ')
    W.area(x, y - .05, z, a * 1.4, b * 1.6, 200, col)

def planter(W, x, y, z, ry=0, s=1):
    """Timber planter with greenery."""
    W.put('ph.planter.box-long', x, y, z, ry, s); d = W.meta['dims']['planter.box-long']; a = (d[1][0] - d[0][0]) * s; b = (d[1][2] - d[0][2]) * s; L = max(a, b); along = a >= b
    with W.at(x, y, z, ry):
        for i, q in enumerate((-.33, 0, .33)): W.put('ph.plant.floor-02', *( (q * L, .02, 0) if along else (0, .02, q * L)), i * 2.1 + x, .82 + .12 * (i % 2), solid=False)

def y_column(W, x, z, y0, ytop, spread=3.0):
    """Tree column: concrete foot, tapered steel branches."""
    with W.at(x, y0, z):
        W.lathe('concrete', [(0, 0), (.62, 0), (.62, .12), (.5, .2), (.42, 2.6), (.42, 2.62), (0, 2.62)], 36); W.cyl('steel', 0, 2.62, 0, .3, 2.95, 28); H = ytop - y0
        for sx in (-1, 1):
            for sz in (-1, 1):
                p = [(sx * (.12 + (spread - .12) * t ** 1.35), 2.8 + (H - 2.8) * t, sz * (.12 + (spread * .72 - .12) * t ** 1.35)) for t in np.linspace(0, 1, 14)]
                W.tube('metal_white', p, [.17 - .07 * t for t in np.linspace(0, 1, 14)], 14)
                W.cyl('steel', p[-1][0], H - .08, p[-1][2], .16, H + .02, 16)
        W.collide(-.5, 0, -.5, .5, 3, .5)

def escalator(W, x_top, z, y0=0, y1=L2, dirx=1, up=True, name='e'):
    """Escalator whose top landing edge is x_top; the incline runs towards -dirx going down."""
    run = (y1 - y0) / math.tan(math.radians(30)); H = y1 - y0; f = 1.6
    with W.at(x_top, y0, z, 0 if dirx > 0 else math.pi):       # local: +x = up direction, top edge at x=0
        xb = -run
        prof = [(xb - f, 0), (xb, 0), (0, H), (f, H)]
        for s in (-1, 1):
            zz = s * .62
            low = [(xb - f, -.02), (xb + .35, -.02), (.2, H - .72), (f, H - .72)]; top = [(xb - f, .32), (xb - .1, .32), (-.1, H + .32), (f, H + .32)]
            for k in range(3):     # skirt
                a, b, c, d = low[k], low[k + 1], top[k + 1], top[k]; o = zz + s * .16
                W.poly('steel', [(a[0], a[1], o), (b[0], b[1], o), (c[0], c[1], o), (d[0], d[1], o)], (0, 0, s)); i = zz - s * .09
                W.poly('steel', [(a[0], a[1], i), (b[0], b[1], i), (c[0], c[1], i), (d[0], d[1], i)], (0, 0, -s))
                W.poly('steel_dark', [(d[0], d[1], i), (c[0], c[1], i), (c[0], c[1], o), (d[0], d[1], o)], (0, 1, 0) if k != 1 else (-.5, .866, 0))
            path = [(xb - f - .28, .55)] + [(xb - f - .34 + .06 * math.cos(t), .8) for t in (0,)] + [(xb - f - .3, 1.02), (xb - f - .1, 1.12), (xb - f + .3, 1.14), (xb - .2, 1.14), (xb + .3, 1.34), (-.3, H + .94), (.2, H + 1.14), (f - .3, H + 1.14), (f + .1, H + 1.12), (f + .3, H + 1.02), (f + .34, H + .8), (f + .28, H + .55)]
            W.tube('rubber', [(a, b, zz) for a, b in path], .036, 8)
            g = path[3:-3]
            for a, b in zip(g[:-1], g[1:]):
                base = lambda x: .32 if x <= xb - .1 else (H + .32 if x >= -.1 else .32 + (x - xb + .1) * H / run)
                W.poly('glass_rail', [(a[0], base(a[0]), zz), (b[0], base(b[0]), zz), (b[0], b[1] - .03, zz), (a[0], a[1] - .03, zz)], (0, 0, s))
            W.collide(xb - f, 0, zz - .1, xb, 1.1, zz + .1); W.collide(0, H, zz - .1, f, H + 1.1, zz + .1)
            n = 6
            for k in range(n): xa = xb + run * k / n; W.collide(xa, max(0, H * k / n - .6), zz - .1, xa + run / n, H * (k + 1) / n + 1.0, zz + .1)
        W.poly('panel_white', [(xb + .35, -.02, -.78), (.2, H - .72, -.78), (.2, H - .72, .78), (xb + .35, -.02, .78)], (.5, -.866, 0))
        for x0, x1, y in ((xb - f, xb - .12, .006), (.12, f, H + .006)): W.quad('step', (x0, y, .5), (x1 - x0, 0, 0), (0, 0, -1.0)); W.quad('paint_yellow', ((x1 - .07) if y < 1 else x0, y + .002, .5), (.07, 0, 0), (0, 0, -1.0))
        P = lambda x, y, z: (W.M @ V(x, y, z, 1))[:3].round(3).tolist()
        W.meta.setdefault('escalators', []).append(dict(name=name, a=P(xb, 0, 0), b=P(0, H, 0), f=f, up=up))
        W.meta.setdefault('ramps', []).append([P(xb, 0, -.53), P(xb, 0, .53), P(0, H, .53), P(0, H, -.53)])

def infill(W, x_top, z0, z1, y0=0, y1=L2):
    """Metal closing strip between neighbouring escalators, following the balustrade bases."""
    H = y1 - y0; run = H / math.tan(math.radians(30)); xb = -run; f = 1.6; w = z1 - z0
    with W.at(x_top, y0, z0):
        top = [(xb - f, 0), (xb - f, .3), (xb - .1, .3), (-.1, H + .3), (f, H + .3), (f, H)]
        for (a, b), (c, d) in zip(top[:-1], top[1:]): W.poly('steel', [(a, b, 0), (a, b, w), (c, d, w), (c, d, 0)], (-(d - b) or 0, (c - a), 0) if c - a else ((-1 if d > b else 1), 0, 0))
        W.poly('panel_white', [(xb + .35, -.02, 0), (.2, H - .72, 0), (.2, H - .72, w), (xb + .35, -.02, w)], (.5, -.866, 0))

def stairs(W, x_top, z, w, y0=0, y1=L2, dirx=1):
    H = y1 - y0; n = 36; run = H / math.tan(math.radians(30)); r = H / n; t = run / n
    with W.at(x_top, y0, z, 0 if dirx > 0 else math.pi):
        for k in range(n):
            x = -run + k * t; W.quad('floor_terrazzo', (x, (k + 1) * r, w / 2), (t + .02, 0, 0), (0, 0, -w)); W.quad('floor_terrazzo_dark', (x, k * r, -w / 2), (0, 0, w), (0, r, 0)); W.quad('metal_black', (x, (k + 1) * r + .001, w / 2), (.035, 0, 0), (0, 0, -w))
        W.poly('panel_white', [(-run + .4, 0, -w / 2), (.02, H - .3, -w / 2), (.02, H - .3, w / 2), (-run + .4, 0, w / 2)], (.5, -.866, 0))
        for s in (-1, 1):
            W.poly('panel_white', [(-run, 0, s * w / 2), (-run + .4, 0, s * w / 2), (.02, H - .3, s * w / 2), (.02, H, s * w / 2)], (0, 0, s))
            W.poly('glass_rail', [(-run, .1, s * w / 2), (0, H + .1, s * w / 2), (0, H + .95, s * w / 2), (-run, .95, s * w / 2)], (0, 0, s)); W.rod('steel', (-run - .2, .95, s * w / 2), (.2, H + 1.05, s * w / 2), .025, 10)
            for k in range(6): xa = -run + run * k / 6; W.collide(xa, max(0, H * k / 6 - .4), s * w / 2 - .06, xa + run / 6, H * (k + 1) / 6 + 1.0, s * w / 2 + .06)
        P = lambda x, y, z: (W.M @ V(x, y, z, 1))[:3].round(3).tolist()
        W.meta.setdefault('ramps', []).append([P(-run, 0, -w / 2), P(-run, 0, w / 2), P(0, H, w / 2), P(0, H, -w / 2)]); W.links.append(dict(k='stairs', a=P(-run - .5, 0, 0), b=P(.5, H, 0)))

def elevator(W, x, z, ry, name, frame='steel', glass=True, both=(0, L2), staff=False):
    """Shaft for a 2.0 x 2.0 car; doors on local +z at each level. The car itself is a runtime object."""
    with W.at(x, 0, z, ry):
        for y, h in zip(both, (both[1] - both[0], 4.0)):
            m = 'glass' if glass else 'panel_grey'
            for s in (-1, 1): W.rbox(frame, s * 1.2 - .06, y, -1.2, s * 1.2 + .06, y + h, -1.08, .01); W.rbox(frame, s * 1.2 - .06, y, 1.08, s * 1.2 + .06, y + h, 1.2, .01); W.quad(m, (s * 1.2, y, -s * 1.08), (0, 0, s * 2.16), (0, h, 0)); W.quad(m, (s * 1.2, y, s * 1.08), (0, 0, -s * 2.16), (0, h, 0)) if not glass else None
            W.quad(m, (1.14, y, -1.18), (-2.28, 0, 0), (0, h, 0))
            for s in (-1, 1): W.rbox(frame, s * .85 - .3, y, 1.1, s * .85 + .3, y + h, 1.2, .01); W.collide(s * .85 - .3, y, 1.05, s * .85 + .3, y + 2.4, 1.2); W.collide(s * 1.2 - .06, y, -1.2, s * 1.2 + .06, y + 3, 1.2)
            W.rbox(frame, -.56, y + 2.2, 1.1, .56, y + h, 1.2, .01); W.collide(-1.2, y, -1.2, 1.2, y + 3, -1.1); W.rbox(frame, -1.26, y + h - .12, -1.26, 1.26, y + h, 1.26, .01)
            W.rbox('gloss_black', .68, y + 1.05, 1.2, .78, y + 1.35, 1.215, .004); W.rbox('emit_blue', .71, y + 1.12, 1.215, .75, y + 1.16, 1.218, .001); W.sign('lift', (-.28, y + 2.3, 1.205), (.56, 0, 0), (0, .2, 0), lift=name)
        W.rbox('metal_black', -1.14, both[0] - .1, -1.14, 1.14, both[0] + .005, 1.1, .01)
        p = (W.M @ V(0, 0, 0, 1))[:3]; W.meta.setdefault('lifts', []).append(dict(name=name, p=[round(float(p[0]), 3), 0, round(float(p[2]), 3)], r=ry, levels=list(both), staff=staff)); q = (W.M @ V(0, 0, 2.1, 1))[:3]
        W.links.append(dict(k='lift', name=name, a=[round(float(q[0]), 2), both[0], round(float(q[2]), 2)], b=[round(float(q[0]), 2), both[1], round(float(q[2]), 2)]))

def door(W, x, z, y, ry, w=1.0, h=2.15, kind='swing', name='', mat='wood_oak', staff=False, auto=False):
    """Runtime animated door in an opening centred on x,z."""
    p = W.M @ V(x, y, z, 1); W.doors.append(dict(p=[round(float(t), 3) for t in p[:3]], r=ry, w=w, h=h, k=kind, n=name, m=mat, s=staff, a=auto))
    with W.at(x, y, z, ry):
        for s in (-1, 1): W.rbox('steel', s * (w / 2 + .03) - .03, 0, -.15, s * (w / 2 + .03) + .03, h + .06, .15, .006)
        W.rbox('steel', -w / 2 - .06, h, -.15, w / 2 + .06, h + .06, .15, .006)

def build_terminal(W):
    g = W.proto('downlight'); g.lathe('metal_white', [(.075, -.012), (.1, -.012), (.105, 0)], 20); g.lathe('emit_warm', [(0, -.004), (.076, -.004)], 16)
    g = W.proto('spot'); g.rod('metal_black', (0, 0, 0), (0, -.08, 0), .012, 6); g.cyl('metal_black', 0, -.24, 0, .04, -.08, 14); g.lathe('emit_warm', [(0, -.241), (.034, -.241)], 12)
    hall(W); upper_mid(W); shops(W); concourse(W); arrivals(W); backstage(W)

# ======================================================================================================= DEPARTURES HALL
def hall(W):
    y = L2
    with W.z('hall'):
        voids = [(-52.2, 10, -42.6, 16.6)]
        # floor: light terrazzo field, dark borders
        W.slab('floor_terrazzo', -60, 9.6, 60, 42.4, y, voids, 10); W.slab('floor_terrazzo_dark', -60, 8, 60, 9.6, y, (), 10); W.slab('floor_terrazzo_dark', -60, 42.4, 60, 44, y, (), 10)
        W.walkable(-60, 8, 60, 44, y)
        for x in (-30, 0, 30): W.quad('mat_entry', (x - 3, y + .004, 43.6), (6, 0, 0), (0, 0, -3.2))
        # void edges
        for a, b, c, d in ((-52.2, 10, -42.6, 10), (-52.2, 16.6, -42.6, 16.6), (-52.2, 10, -52.2, 16.6)): W.balustrade(a, y, b, c, d)
        for q in ((-52.2, 10, -42.6, 10), (-42.6, 16.6, -52.2, 16.6), (-52.2, 16.6, -52.2, 10), (-42.6, 10, -42.6, 16.6)): W.quad('panel_white', (q[0], y - 1.1, q[1]), (q[2] - q[0], 0, q[3] - q[1]), (0, 1.1, 0), 5, two=False)
        escalator(W, -42.6, 11.1, dirx=1, up=True, name='hall-up'); escalator(W, -42.6, 13.0, dirx=1, up=False, name='hall-down'); stairs(W, -42.6, 15.3, 2.0, dirx=1); [infill(W, -42.6, a, b) for a, b in ((10.02, 10.32), (11.88, 12.22), (13.78, 14.28))]
        elevator(W, -38.6, 9.35, 0, 'L1'); elevator(W, -35.8, 9.35, 0, 'L2')
        # roof: timber slats along z following the wave, skylights at the crests
        sky = [-48, -24, 0, 24, 48]
        k = 0
        for x in np.arange(-59.85, 60, .30):
            insky = any(abs(x - s) < 1.75 for s in sky); yy = hall_y(x)
            segs = [(8.05, 12.2), (39.8, 43.95)] if insky else [(8.05, 43.95)]
            for a, b in segs: W.box('wood_slat', x - .035, yy, a, x + .035, yy + .2, b, faces='xXyzZ')
            k += 1
        n = 60
        for i in range(n):       # dark plenum above the slats
            xa, xb = -60 + 2 * i, -58 + 2 * i
            zs = [(8, 44)] if not any(abs((xa + xb) / 2 - s) < 2.1 for s in sky) else [(8, 12), (40, 44)]
            for a, b in zs: W.poly('ceiling_black', [(xa, hall_y(xa) + .45, a), (xb, hall_y(xb) + .45, a), (xb, hall_y(xb) + .45, b), (xa, hall_y(xa) + .45, b)], (0, -1, 0))
        for s in sky:            # skylight wells
            yy = hall_y(s); x0, x1, z0, z1 = s - 1.75, s + 1.75, 12.2, 39.8; h = 1.7
            for q in ((x0, z0, x1, z0), (x1, z1, x0, z1), (x1, z0, x1, z1), (x0, z1, x0, z0)): W.quad('ceiling_white', (q[0], yy - .1, q[1]), (q[2] - q[0], 0, q[3] - q[1]), (0, h, 0), 4)
            for zz in np.arange(z0, z1 + .1, (z1 - z0) / 12): W.rbox('metal_white', x0, yy + h - .25, zz - .04, x1, yy + h, zz + .04, .01)
            W.quad('glass', (x0, yy + h, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0))
            for sx in (-1, 1): W.box('emit_warm', s + sx * 1.72 - .03, yy - .02, z0, s + sx * 1.72 + .03, yy, z1, faces='y'); W.area(s + sx * 1.6, yy - .1, 26, .1, 27, 420, WARM)
        for x in (-54, -42, -30, -18, -6, 6, 18, 30, 42, 54):   # light lines between slats
            yy = hall_y(x) - .02; W.box('emit_white', x - .05, yy, 9.5, x + .05, yy + .06, 42.5, faces='xXy'); W.area(x, yy - .06, 26, .14, 33, 1050, NEUT)
        for x in (-36, -12, 12, 36):
            for z in (17.5, 35): y_column(W, x, z, y, hall_y(x) + .05)
        # south glass wall with three vestibules
        ops = [(x + 60 - 3, x + 60 + 3, 2.7) for x in (-30, 0, 30)]
        top = lambda x: hall_y(x)
        W.glazing(-60, 44, 60, 44, y, y + 10.5, 3, 3.5, fin=.4, op=ops); curtain_top(W, 44, y + 10.5)
        for x in (-30, 0, 30):
            for s in (-1, 1): door(W, x + s * 1.5, 44, y, 0, 2.9, 2.6, 'slide', '', 'glass', auto=True); door(W, x + s * 1.5, 40.4, y, 0, 2.9, 2.6, 'slide', '', 'glass', auto=True)
            for s in (-1, 1): W.quad('glass', (x + s * 3.05, y, 40.4), (0, 0, 3.6), (0, 2.9, 0)); W.collide(x + s * 3.05 - .05, y, 40.4, x + s * 3.05 + .05, y + 2.8, 44); W.rbox('metal_white', x + s * 3.05 - .05, y, 40.34, x + s * 3.05 + .05, y + 2.95, 40.46, .01)
            W.rbox('metal_white', x - 3.1, y + 2.75, 40.3, x + 3.1, y + 3.0, 44, .02); W.rbox('metal_white', x - .05, y, 40.36, x + .05, y + 2.75, 40.44, .01)
            W.sign('exit', (x - 1.0, y + 2.78, 40.29 - .0), (2.0, 0, 0), (0, .2, 0), flip=1)
        # east and west ends
        for s in (-1, 1):
            a = (-60, 44, -60, 8) if s < 0 else (60, 8, 60, 44)
            W.glazing(*a, y, y + 10.5, 3, 3.5, fin=.4)
        for s in (-1, 1): side_top(W, s * 60, y + 10.5)
        # north wall: stone below, timber fins above, big board
        W.wall(-60, 8, 60, 8, y, y + 5.2, None, 'stone_wall', .3, op=[(30.6, 32.0, 2.15), (36, 76, 4.2)], lm=6, reveal='steel', skirt='metal_black')
        W.quad('stone_wall', (-60, y + 5.2, 8.15), (120, 0, 0), (0, 5.6, 0), 0) if False else None
        for a in range(-60, 60, 40): W.quad('panel_white', (a, y + 5.2, 8.12), (40, 0, 0), (0, 9.0, 0), 5)
        for x in np.arange(-59.6, 60, .8):
            if abs(x) > 17.5: W.rbox('wood_panel', x - .05, y + 5.3, 8.12, x + .05, hall_y(x) - .3, 8.42, .008)
        W.rbox('metal_white', -60, y + 5.05, 8.1, 60, y + 5.3, 8.5, .02)
        # departures board
        W.rbox('gloss_black', -16.2, y + 6.0, 8.2, 16.2, y + 10.4, 8.55, .03); W.sign('fids', (-15.9, y + 6.15, 8.56), (31.8, 0, 0), (0, 4.1, 0), dep=1, cols=4); W.area(0, y + 8.2, 8.9, 30, 3.6, 160, (.6, .75, 1), dir=(0, 0, 1))
        checkin(W, y); hall_furniture(W, y)

def curtain_top(W, z, y):
    """Glass infill between the flat top of the curtain wall and the wave."""
    n = 40
    for i in range(n):
        a, b = -60 + 3 * i, -57 + 3 * i; W.poly('glass', [(a, y, z), (b, y, z), (b, hall_y(b) + .2, z), (a, hall_y(a) + .2, z)], (0, 0, 1)); W.rbox('metal_white', a - .035, y, z - .2, a + .035, hall_y(a) + .2, z + .2, .008)
        p = [(a, hall_y(a) + .1, z), (b, hall_y(b) + .1, z)]; W.rod('metal_white', *p, .07, 6)
def side_top(W, x, y):
    yt = hall_y(x) + .2
    for k in range(12): z = 8 + 3 * k; W.quad('glass', (x, y, z + 3 if x < 0 else z), (0, 0, -3 if x < 0 else 3), (0, yt - y, 0)); W.rbox('metal_white', x - .2, y, z - .035, x + .2, yt, z + .035, .008)

def checkin(W, y):
    """Four check-in islands, each with counters on both sides and a header with airline screens."""
    n = 0; airlines = ['Aurelia Airways', 'Aurelia Airways', 'Nordhaven', 'Pacific Crown', 'Solis Air', 'Kestrel Air', 'Azure Atlantic', 'Halcyon']
    for i, x in enumerate((-22, -8, 8, 22)):
        with W.at(x, y, 26):
            for s in (-1, 1):
                for k in range(4):
                    with W.at(s * 2.6, 0, -7.2 + k * 4.0, s * math.pi / 2): W.put('checkin', 0, 0, 0)
                    n += 2
                    for q in (-1, 1): W.pt('counter', s * 1.75, 0, -7.2 + k * 4.0 - s * q * 1.22, s * math.pi / 2, k='checkin', isl=i); W.pt('serve', s * 3.65, 0, -7.2 + k * 4.0 - s * q * 1.05, -s * math.pi / 2, k='checkin', isl=i * 2 + (s > 0), d=n)
            # belt spine, header
            W.rbox('steel', -.55, 0, -9.4, .55, .42, 7.2, .02, col=True); W.rbox('rubber', -.45, .42, -9.4, .45, .435, 7.2, .004)
            for zz in (-9.3, -1.2, 7.1):
                W.rbox('metal_white', -.09, .42, zz - .09, .09, 3.0, zz + .09, .012)
            W.rbox('gloss_white', -2.9, 3.0, -9.5, 2.9, 3.18, 7.3, .03)
            for s in (-1, 1):
                W.rbox('gloss_black', s * 2.88 - .05, 3.05, -9.4, s * 2.88 + .05, 3.8, 7.2, .015); W.box('emit_soft', s * 1.9 - .06, 2.99, -9.2, s * 1.9 + .06, 3.0, 7.0, faces='y'); W.area(s * 1.9, 2.97, -1.1, .12, 16, 130, NEUT)
                for k in range(8):
                    zz = -9.1 + k * 2.03; o = (s * 2.935, 3.12, zz + (1.9 if s > 0 else 0)); W.sign('desk', o, (0, 0, -1.9 * s), (0, .62, 0), al=airlines[i * 2 + (s > 0)], num=i * 16 + (k if s > 0 else 8 + k) + 1)
            for zz, f in ((-9.52, -1), (7.32, 1)): W.sign('row', (-1.3 * f, 3.2, zz), (2.6 * f, 0, 0), (0, 1.3, 0), t='ABCD'[i]); W.rbox('paint_navy', -1.35, 3.18, min(zz, zz - .1 * f), 1.35, 4.55, max(zz, zz - .1 * f) - .002 * (f > 0) + .0, .02) if False else None
            W.rbox('paint_navy', -1.32, 3.18, -9.51, 1.32, 4.52, -9.4, .02); W.rbox('paint_navy', -1.32, 3.18, 7.2, 1.32, 4.52, 7.31, .02)
            # queues either side
        for s in (-1, 1):
            if (i == 0 and s < 0) or (i == 3 and s > 0) or True:
                xq = x + s * 5.4
                if i in (1, 2) and False: continue
                W.queue_line([(xq - .9 * s, 17.5), (xq - .9 * s, 32)], y); W.pt('queue', xq + (-.0) * s, y, 32.5, math.pi, k='checkin', isl=i * 2 + (s > 0), n=9)

def hall_furniture(W, y):
    with W.at(0, y, 33.5): W.put('infodesk', 0, 0, 0, 0); W.pt('counter', 0, 0, 1.0, 0, k='info'); W.pt('serve', 0, 0, 2.75, math.pi, k='info'); W.sign('ring', (0, 3.02, 0), (.76, 0, 0), (0, .46, 0), t='INFORMATION')
    # kiosk clusters near the doors
    for cx in (-44, -15, 15, 44):
        for k in range(3):
            for s in (-1, 1): W.put('kiosk', cx + (k - 1) * 1.25, y, 35.6 + s * .32, 0 if s > 0 else math.pi); W.pt('kiosk', cx + (k - 1) * 1.25, y, 35.6 + s * 1.0, math.pi if s > 0 else 0)
    # seating, plants, trolleys
    for x, z, r in ((-56.5, 24, math.pi / 2), (-56.5, 27, math.pi / 2), (-56.5, 30, math.pi / 2), (56.5, 24, -math.pi / 2), (56.5, 27, -math.pi / 2), (56.5, 30, -math.pi / 2), (56.5, 21, -math.pi / 2), (-48, 20.5, 0), (-45.2, 20.5, 0), (46, 20, 0), (49, 20, 0)): seat(W, 'seat4', x, y, z, r)
    for x, z in ((-57.5, 20.5), (-57.5, 34), (57.5, 34), (57.5, 17.5), (-36, 41), (-24, 41), (24, 41), (36, 41), (-6.5, 41.5), (6.5, 41.5), (41.5, 10), (20.5, 9.6), (-26, 9.6)): W.put('ph.plant.floor-tall' if int(x) % 2 else 'ph.plant.floor-02', x, y, z, x * 1.3, 1.6)
    for x in (-38, 38):
        for k in range(6): W.put('trolley', x, y, 38.6 + k * .27 - .6, 0)
    for x, z, r in ((-19, 41.9, math.pi), (19, 41.9, math.pi), (-32.5, 9.0, 0), (45, 9.0, 0), (-59, 38, math.pi / 2)): W.put('bin3', x, y, z, r)
    for x in (48, 50.2, 52.4): W.put('vending', x, y, 8.75, 0)
    for x in (55, 56.3): W.put('atm', x, y, 8.7, 0)
    for x, z in ((-52, 36), (52, 36), (-29, 20), (29.4, 20), (0, 20)): W.put('totem', x, y, z, math.pi / 2 if abs(x) > 40 else 0)
    for x in (-33, 33): W.put('charge', x, y, 28, 0)
    W.put('extinguisher', -31.2 + 4, y, 8.15, 0); W.put('extinguisher', 40.5, y, 8.15, 0)
    # a small coffee bar in the east bay
    with W.at(50, y, 14.2): W.put('cafebar', 0, 0, 0, 0, (1, 1, 1)); W.put('backbar', 0, 0, -3.4); W.pt('counter', .5, 0, -1.0, 0, k='cafe'); W.pt('counter', -1.8, 0, -1.0, 0, k='cafe'); W.pt('serve', 1.9, 0, .95, math.pi, k='cafe', shop='Volta Coffee'); W.rbox('metal_black', -3.2, 3.0, -.5, 3.2, 3.7, .5, .02); W.sign('brand', (-2.9, 3.12, .51), (5.8, 0, 0), (0, .46, 0), t='VOLTA COFFEE', st='volta'); W.sign('menu', (-2.4, 2.75, -3.33), (4.8, 0, 0), (0, .9, 0), t='cafe'); W.rbox('metal_black', -2.5, 2.7, -3.4, 2.5, 3.7, -3.34, .01)
    for s in (-1, 1): W.rod('metal_black', (50 + s * 3.1, y + 3.7, 14.2), (50 + s * 3.1, hall_y(50 + s * 3.1), 14.2), .02, 6)
    for x, z in ((46.5, 17.2), (49.4, 17.6), (52.4, 17.1), (55.4, 17.5)): cafe_table(W, x, y, z)
    # overhead wayfinding gantries
    for x, a in ((0, 'sec'), (-34, 'w'), (34, 'e')):
        z = 14.0 if a == 'sec' else 22
        W.rbox('metal_black', x - 3.3, y + 3.6, z - .09, x + 3.3, y + 4.35, z + .09, .02)
        for s in (-1, 1): W.rod('steel', (x + s * 2.6, y + 4.35, z), (x + s * 2.6, hall_y(x + s * 2.6), z), .02, 6)
        for f in (1, -1): W.sign('way', (x - 3.2 * f, y + 3.66, z + .095 * f), (6.4 * f, 0, 0), (0, .63, 0), t=a + ('' if f > 0 else '_b'))

def seat(W, name, x, y, z, r):
    W.put(name, x, y, z, r)
    with W.at(x, y, z, r):
        for sx, sy, sz in W.meta['seats'][name]: W.pt('seat', sx, 0, sz, 0, h=sy)
def cafe_table(W, x, y, z, n=2, r=0.3, table='ph.table.cafe-round', chair='ph.chair.dining', group='cafeseat'):
    W.put(table, x, y, z, r)
    for k in range(n):
        a = r + k * 2 * math.pi / n; d = .78
        with W.at(x, y, z, a): W.put(chair, 0, 0, -d, 0); W.pt(group, 0, 0, -d + .02, 0, h=.46)

# ======================================================================================================= SECURITY, PASSPORT, LOUNGE
def upper_mid(W):
    y = L2; C = y + 4.4
    with W.z('sec'):
        W.slab('floor_terrazzo', -26, -14, 14, 8, y, (), 10); W.walkable(-26, -14, 14, 8, y)
        ceiling_flat(W, -26, -14, 14, 8, C, 'ceiling_metal')
        W.wall(-26, 8, -26, -14, y, C, 'panel_white', None, .3, lm=6, skirt='metal_black'); W.wall(14, -14, 14, 8, y, C, 'panel_white', None, .3, lm=6, skirt='metal_black')
        W.wall(-26, 8, 14, 8, C - .2, C + .8, None, 'panel_white', .3, lm=4, col=False, ends=False) if False else None
        lanes = []
        for k in range(6):
            x = -22.4 + k * 6.55; W.put('xray', x, y, .2); W.put('scanner' if k % 2 == 0 else 'archway', x + 2.7, y, -.4); lanes.append(dict(x=x, arch=x + 2.7))
            W.pt('guard', x + 3.9, y, -1.9, .0, k='sec'); W.pt('counter', x - 1.75, y, -.2, math.pi / 2, k='xray')
            W.rbox('glass_frost', x + 3.95, y, -.55, x + 3.99, y + 1.5, .55, .004, col=True); W.pt('lane', x + 1.05, y, 4.3, math.pi, i=k, ax=x + 2.7)
            for zz in (3.4, 4.0, -3.4): W.put('tray', x, y + .87, zz, solid=False)
            W.rbox('gloss_black', x - .7, y + 2.75, 4.55, x + 2.9, y + 3.15, 4.65, .015); W.sign('lane', (x - .65, y + 2.79, 4.655), (3.5, 0, 0), (0, .32, 0), n=k + 1)
            for q in (-.4, 2.6): W.rod('steel', (x + q, y + 3.15, 4.6), (x + q, C, 4.6), .012, 6)
        W.meta['lanes'] = lanes
        for z in (-12.6, -9.2, -4, .2, 5.4): strip(W, -25, C - .004, z - .07, 13, z + .07, 'emit_cool', 420, COOL)
        # queue mazes (partly in the hall)
        for k in range(5): x = -17.8 + k * 6.55; W.queue_line([(x + .35, 4.8), (x + .35, 7.6)], y)
        with W.z('hall'):
            for k in range(4): zz = 9.6 + k * 1.25; W.queue_line([(-20 + (1.6 if k % 2 else 0), zz), (8 - (0 if k % 2 else 1.6), zz)], y)
            W.pt('queue', 9.0, y, 14.6, math.pi, k='security', n=24)
            W.rbox('gloss_black', -24, y + 4.22, 7.8, 16, y + 5.0, 8.25, .02); W.sign('way', (-22, y + 4.3, 8.26), (36, 0, 0), (0, .62, 0), t='security')
        # passport control row
        for k in range(8): W.put('egate', -23.5 + k * 1.15, y, -11.5); W.pt('egate', -23.5 + k * 1.15, y, -10, math.pi, i=k)
        W.collide(-24.4, y, -11.6, -24.0, y + 1.1, -11.4)
        for k in range(4):
            x = -11.6 + k * 5.2; W.put('booth', x, y, -11.5); W.pt('counter', x, y, -11.75, 0, k='passport'); W.pt('serve', x, y, -10.1, math.pi, k='passport'); W.sign('booth', (x - .6, y + 2.44, -10.39), (1.2, 0, 0), (0, .24, 0), t='PASSPORT CONTROL')
            if k < 3: W.rbox('glass_frost', x + 3.4, y, -11.6, x + 3.8, y + 1.2, -11.56, .004)
        W.rbox('paint_navy', -25.8, y + 3.2, -10.55, 13.8, y + 3.9, -10.4, .02); W.sign('way', (-24, y + 3.24, -10.39), (36, 0, 0), (0, .6, 0), t='passport')
        for x, z in ((-25.3, -6.6), (13.3, -6.6), (13.3, 6.8)): W.put('bin3', x, y, z, math.pi / 2 if x < 0 else -math.pi / 2)
        for x in (-3, 3): W.put('ph.bench.painted', x, y, -5.9) if False else None
        W.rbox('metal_black', -10, y, -5.6, 0, y + .42, -5.1, .01, col=True); W.rbox('leather_grey', -10, y + .42, -5.62, 0, y + .5, -5.08, .02)
        for k in range(6): W.pt('seat', -9 + k * 1.6, y, -5.35, 0, h=.48, sec=1)
    # premium lounge looking into the hall
    with W.z('lounge'):
        x0, x1, z0, z1 = 14.3, 46, -14, 8; Cl = y + 3.9
        W.slab('carpet_lounge', x0, z0, x1, z1 - 4, y, (), 10); lounge_rooms(W, y, Cl); W.slab('floor_oak', x0, z1 - 4, x1, z1, y, (), 10); W.walkable(x0, z0, x1, z1, y); ceiling_flat(W, x0, z0, x1, z1, Cl, 'ceiling_white')
        W.wall(14.3, 8, 14.3, -14, y, Cl, 'wood_panel', None, .3, lm=6); W.wall(46, -14, 46, 8, y, Cl, 'wood_panel', None, .3, lm=6); W.wall(46, -14, 14.3, -14, y, Cl, 'stone_wall', 'panel_white', .3, op=[(25.3, 27.3, 2.4)], lm=6) if False else W.wall(14.3, -14, 46, -14, y, Cl, None, 'stone_wall', .3, op=[(4.0, 6.0, 2.5)], lm=6)
        W.glazing(14.6, 8, 46, 8, y, Cl, 2.6, 3.9, frame='bronze', fin=.16)
        downlights(W, x0 + 1, z0 + 1, x1 - 1, z1 - 1, Cl, 9, 6, 900, WARM)
        for a in ((x0, z0, x1, z0 + .1), (x0, z1 - .5, x1, z1 - .4)): W.box('emit_warm', a[0], Cl - .06, a[1], a[2], Cl - .02, a[3], faces='yzZ')
        door(W, 19.3, -14, y, 0, 1.9, 2.4, 'slide', 'lounge', 'glass_dark', auto=True)
        with W.at(24.5, y, -9): W.rbox('floor_marble', -1.6, 0, -.4, 1.6, 1.05, .4, .02, col=True); W.pt('counter', 0, 0, -.9, 0, k='lounge'); W.pt('serve', 0, 0, .9, math.pi, k='lounge')
        with W.at(24.5, y, -13.84): W.sign('brand', (-1.8, 2.1, .02), (3.6, 0, 0), (0, .5, 0), t='MERIDIAN LOUNGE', st='gold')
        for i, (x, z) in enumerate(((18, 0), (25, 0), (32, 0), (39, 0), (32, -7), (39, -7))):
            with W.at(x, y, z, 0 if i % 2 else math.pi / 2):
                W.put('ph.table.coffee-rect', 0, 0, 0, 0); W.quad('rug_sand' if i % 2 else 'rug_blue', (-2.1, .012, 1.35), (4.2, 0, 0), (0, 0, -3.5)); W.put('ph.decor.books' if i % 3 else 'ph.decor.vase-ceramic', .2, W.meta['dims']['table.coffee-rect'][1][1], .05, i, solid=False); W.put('ph.table.side-tall', 1.35, 0, -1.75, 0); W.put('ph.plant.table', 1.35, W.meta['dims']['table.side-tall'][1][1], -1.75, i, solid=False)
                for s in (-1, 1): W.put('ph.chair.arm-modern' if i % 3 else 'ph.chair.lounge-midcentury', s * 1.7, 0, .0, -s * math.pi / 2); W.pt('loungeseat', s * 1.62, 0, 0, -s * math.pi / 2, h=.42)
                W.put('ph.sofa.three-seat' if i % 2 else 'ph.sofa.two-seat', 0, 0, -1.7, 0); [W.pt('loungeseat', q, 0, -1.6, 0, h=.42) for q in (-.5, .5)]
        for x in (16, 21.5, 28.5, 35.5, 42.5): W.put('ph.plant.floor-tall', x, y, 6.6, x)
        with W.at(44.9, y, -3, -math.pi / 2): W.put('backbar', 0, 0, 0); W.put('cafebar', 0, 0, 1.9, 0); W.pt('counter', 0, 0, .95, 0, k='bar'); [W.put('ph.stool.bar-metal', q, 0, 2.75) for q in (-2, -1, 0, 1, 2)]
        for x in (18, 25, 32, 39): W.put('ph.light.pendant-modern', x, Cl - W.meta['dims']['light.pendant-modern'][1][1], 0, 0, solid=False); W.area(x, Cl - 1.0, 0, .5, .5, 45, WARM)

def lounge_rooms(W, y, Cl):
    """Entrance screen, work booths and buffet of the premium lounge."""
    for x in np.arange(29.0, 29.9, .16): W.rbox('wood_panel', x - .03, y, -13.6, x + .03, Cl, -13.2, .004)
    for z in np.arange(-13.7, -6.2, .17): W.rbox('wood_panel', 28.75, y, z - .03, 28.95, Cl, z + .03, .004)       # timber screen beside reception
    W.collide(28.7, y, -13.8, 29.0, y + 2.6, -6.2); W.rbox('metal_black', 28.7, y, -13.8, 29.0, y + .06, -6.2, .005)
    with W.at(14.62, y, 4.0, math.pi / 2): relief(W, 17.6, Cl - y - .1, depth=.24, phase=1.0)
    for i, z in enumerate((-11.6, -8.6, -5.6)):      # work booths
        with W.at(17.2, y, z, math.pi / 2):
            W.put('booth_table', 0, 0, 0, math.pi / 2)
            for s in (-1, 1):
                with W.at(0, 0, s * .95, 0 if s < 0 else math.pi): W.put('booth_sofa', 0, 0, 0); [W.pt('loungeseat', q, 0, -.1, 0, h=.46) for q in (-.4, .4)]
        W.rbox('wood_dark', 15.6, y, z - 1.52 + 3.0 * 0, 18.6, y + 1.35, z - 1.46, .01, col=True)
        W.put('ph.light.pendant-modern', 17.2, Cl - W.meta['dims']['light.pendant-modern'][1][1], z, 0, solid=False); W.area(17.2, Cl - 1.0, z, .4, .4, 30, WARM)
    with W.at(36.2, y, -13.1):       # buffet along the back wall
        W.rbox('floor_marble', -4.6, .9, -.45, 4.6, .96, .45, .012); W.rbox('wood_dark', -4.5, 0, -.42, 4.5, .9, .36, .01, col=True); W.rbox('emit_warm', -4.4, .84, .362, 4.4, .86, .37, .002)
        for k, q in enumerate(np.arange(-4.0, 4.1, 1.0)):
            W.lathe('steel' if k % 2 else 'gloss_white', [(0, .96), (.26, .96), (.30, 1.02), (.27, 1.02), (.23, .985), (0, .985)], 26) if False else None
            with W.at(q, .96, -.05): W.cyl('gloss_white' if k % 2 else 'wood_oak', 0, 0, 0, .27, .03, 26); [W.cyl(['paint_red', 'paint_yellow', 'leaf_solid', 'wood_oak'][(k + j) % 4], .13 * math.cos(j * 1.05), .03, .13 * math.sin(j * 1.05), .055, .12, 12, r1=.03) for j in range(6)]
        W.quad('wood_panel', (-4.8, 1.3, -.72), (9.6, 0, 0), (0, 1.5, 0), 4); W.rbox('emit_warm', -4.7, 1.26, -.72, 4.7, 1.29, -.68, .002)
    for x, z in ((29.8, -6.0), (29.8, 3.4), (44.6, -10.8), (44.6, 3.2), (20.4, -5.0)): W.put('ph.plant.floor-02', x, y, z, x * 2, 1.25)
    for x in (21.5, 35.5): planter(W, x, y, 0, math.pi / 2, 1.1)
    for x, z in ((26.2, -3.9), (27.4, -4.3), (34.4, -3.4)): W.put('ph.ottoman.round', x, y, z, x)

# ======================================================================================================= SHOPS
SHOPS = [('MERIDIAN KITCHEN', -60, -42, 'rest'), ('CAFÉ LINDEN', -42, -26, 'cafe'), ('DUTY FREE', -26, 26, 'duty'), ('MAISON VERNE', 26, 38, 'lux'), ('ORBIS WATCHES', 38, 49, 'watch'), ('PAGE & PAPER', 49, 60, 'book')]
def shops(W):
    y = L2
    for name, x0, x1, kind in SHOPS:
        with W.z('duty' if kind == 'duty' else 'shop:' + kind):
            C = y + (4.2 if kind == 'duty' else 3.8); fl = dict(rest='floor_oak', cafe='floor_tile', duty='floor_marble', lux='floor_marble', watch='carpet_lounge', book='floor_oak')[kind]; wl = dict(rest='brick', cafe='plaster', duty='panel_white', lux='stone_wall', watch='wood_dark', book='paint_blue')[kind]
            W.slab(fl, x0, -26, x1, -14, y, (), 10); W.walkable(x0, -26, x1, -14, y); ceiling_flat(W, x0, -26, x1, -14, C, 'ceiling_black' if kind in ('rest', 'watch') else 'ceiling_white')
            if kind != 'duty':
                W.wall(x0, -14, x0, -26, y, C, wl, None, .24, lm=6); W.wall(x1, -26, x1, -14, y, C, wl, None, .24, lm=6); W.wall(x0, -14, x1, -14, y, C, wl, None, .2, lm=6)
            else:
                W.wall(-26, -14, -26, -26, y, C, wl, None, .24, lm=6); W.wall(26, -26, 26, -14, y, C, wl, None, .24, lm=6)
                W.wall(14, -14, 26, -14, y, C, wl, None, .3, op=[(4.3, 6.3, 2.5)], lm=6)
            # shopfront: fascia with halo sign, side piers, partial glazing
            W.wall(x0, -26, x1, -26, y + 3.4, y + 5.0, 'gloss_black' if kind in ('rest', 'watch', 'lux') else 'panel_white', wl, .4, lm=5, col=False, ends=False)
            for x in (x0, x1): W.rbox('steel_dark' if kind != 'lux' else 'bronze', x - .22, y, -26.24, x + .22, y + 3.4, -25.76, .015, col=True)
            tw = min(9 if kind == 'duty' else 6.4, (x1 - x0) * .62); cx = (x0 + x1) / 2
            W.sign('brand', (cx + tw / 2, y + 3.78, -26.225), (-tw, 0, 0), (0, .72, 0), t=name, st=kind); W.box('emit_warm', x0 + .3, y + 3.385, -26.1, x1 - .3, y + 3.4, -26.02, faces='y'); W.area(cx, y + 3.37, -26.15, x1 - x0 - 1, .1, 14 * (x1 - x0), WARM)
            with W.at(0, y, 0): globals()['shop_' + kind](W, x0, x1, C - y)
def glassfront(W, x0, x1, a, b, frame='steel_dark'):
    """Shop glazing leaving an opening a..b."""
    for s, e in ((x0 + .22, a), (b, x1 - .22)):
        if e - s < .3: continue
        n = max(1, round((e - s) / 1.8)); w = (e - s) / n
        for k in range(n): W.box('glass', s + k * w + .02, .1, -26.01, s + (k + 1) * w - .02, 3.36, -25.99, faces='zZ'); W.rbox(frame, s + k * w - .02, 0, -26.05, s + k * w + .02, 3.4, -25.95, .005)
        W.rbox(frame, e - .02, 0, -26.05, e + .02, 3.4, -25.95, .005); W.rbox(frame, s, 0, -26.05, e, .1, -25.95, .005); W.collide(s, 0, -26.06, e, 3.2, -25.94)
def shop_rest(W, x0, x1, C):
    W.wall(-60, -14.05, -59.99, -14.05, 0, .1, 'brick') if False else None
    with W.at(-51, 0, -17.4): W.put('cafebar', 0, 0, 0, math.pi); W.pt('counter', 1.2, 0, .95, math.pi, k='rest'); W.pt('counter', -1.6, 0, .95, math.pi, k='rest'); W.pt('serve', -1.9, 0, -.95, 0, k='rest', shop='Meridian Kitchen')
    W.put('backbar', -51, 0, -14.12, math.pi); W.sign('menu', (-48.6, 2.72, -14.16), (-4.8, 0, 0), (0, .9, 0), t='rest')
    for x in (-58.2, -55.6): 
        for z in (-18.2, -21.6): booth(W, x + .6, z)
    for x in (-46.4, -44):
        for z in (-19.5, -22.2, -24.6): cafe_table(W, x, 0, z, 2, .4)
    for x in (-52.4, -49.6):
        for z in (-21.0, -24.0): cafe_table(W, x, 0, z, 4, .2)
    for x in (-57.6, -52.4, -49.6, -45.2):
        for z in (-19.8, -23.4): W.put('ph.light.pendant-industrial', x, C - W.meta['dims']['light.pendant-industrial'][1][1], z, 0, solid=False); W.area(x, C - 1.0, z, .35, .35, 38, WARM)
    W.area(-51, C - .1, -20, 16, 10, 260, WARM)
    for x in (-42.9,): W.put('ph.plant.floor-02', x, 0, -25.2, 1, 1.3)
    W.put('podium', -47.8, 0, -25.3, math.pi, .7)
def booth(W, x, z):
    W.put('booth_table', x, 0, z, math.pi / 2)
    for s in (-1, 1): 
        with W.at(x, 0, z + s * .95, 0 if s < 0 else math.pi): W.put('booth_sofa', 0, 0, 0); [W.pt('cafeseat', q, 0, -.1, 0, h=.46) for q in (-.4, .4)]
def shop_cafe(W, x0, x1, C):
    with W.at(-34, 0, -17.2): W.put('cafebar', 0, 0, 0, math.pi); W.pt('counter', .8, 0, .95, math.pi, k='cafe'); W.pt('counter', -1.4, 0, .95, math.pi, k='cafe'); W.pt('serve', -1.9, 0, -.95, 0, k='cafe', shop='Café Linden')
    W.put('backbar', -34, 0, -14.12, math.pi); W.sign('menu', (-31.6, 2.72, -14.16), (-4.8, 0, 0), (0, .9, 0), t='cafe')
    for x, z in ((-40, -19), (-40, -22), (-40, -24.8), (-37, -21), (-37, -24.2), (-34, -22), (-34, -24.9), (-31, -21), (-31, -24.2), (-28.2, -19), (-28.2, -22), (-28.2, -24.8)): cafe_table(W, x, 0, z, 2, x * .7)
    for a in np.arange(x0 + 1.5, x1, 2.2): W.put('ph.light.pendant-modern', a, C - W.meta['dims']['light.pendant-modern'][1][1], -17.6, 0, solid=False)
    downlights(W, x0 + .6, -25.4, x1 - .6, -14.6, C, 6, 4, 420, WARM); W.box('green_wall', x0 + .13, .9, -25, x0 + .2, 3.2, -18, faces='X')
def shop_duty(W, x0, x1, C):
    # serpentine: curved light coves, perfume islands, gondolas, perimeter walls
    for i, x in enumerate(np.arange(-22, 23, 5.5)): W.put('island', x, 0, -20 + (1.6 if i % 2 else -1.4)); W.area(x, C - .1, -20 + (1.6 if i % 2 else -1.4), 1.2, 1.2, 60, NEUT)
    kinds = ['gond_cosm', 'gond_cosm', 'gond_spir', 'gond_choc', 'gond_spir', 'gond_cosm', 'gond_choc', 'gond_cosm']
    for i, x in enumerate(np.arange(-19.3, 20, 5.5)):
        for z in (-16.8, -23.6):
            for q in (-1, 1): W.put(kinds[(i + (z < -20)) % 8], x + q * .64, 0, z, 0)
    for z, k in ((-24, 'wall_perf'), (-21.5, 'wall_cosm'), (-19, 'wall_perf'), (-16.5, 'wall_cosm')): W.put(k, -25.87, 0, z, math.pi / 2)
    for z, k in ((-24, 'wall_spir'), (-21.5, 'wall_spir'), (-19, 'wall_choc'), (-16.5, 'wall_choc')): W.put(k, 25.87, 0, z, -math.pi / 2)
    for x in (-23.4, 22.6): W.put('till', x, 0, -14.9 if x < 0 else -25, math.pi if x < 0 else 0) if False else None
    for s, x in ((1, 9.5), (1, 12.4)): W.put('till', x, 0, -15.2, math.pi); W.pt('counter', x, 0, -14.65, math.pi, k='shop'); W.pt('serve', x + .3, 0, -16.1, 0, k='shop', shop='Duty Free')
    for i, x in enumerate(np.arange(-22, 23, 5.5)):
        for z in (-15.2, -18.4, -21.8, -25.0): W.pt('browse', x + 1.1, 0, z, (i * 1.7) % 6.28)
    zz = np.linspace(x0, x1, 40)
    for off in (-3.2, 3.2):      # sinuous cove
        P = [(x, C - .015, -20 + off + 1.1 * math.sin(x * .24)) for x in zz]
        for a, b in zip(P[:-1], P[1:]): W.poly('emit_white', [(a[0], a[1], a[2] - .09), (b[0], b[1], b[2] - .09), (b[0], b[1], b[2] + .09), (a[0], a[1], a[2] + .09)], (0, -1, 0))
        for k in range(4): W.area(-19.5 + 13 * k, C - .05, -20 + off, 12, .3, 230, NEUT)
    downlights(W, x0 + 1, -25.6, x1 - 1, -14.4, C, 12, 3, 700, NEUT)
def shop_lux(W, x0, x1, C):
    glassfront(W, x0, x1, 30, 34, 'bronze')
    for x in (27.8, 36.2): W.put('plinth', x, 0, -24.7, .3); W.put('cloth_rail', x, 0, -17.5, math.pi / 2)
    for x in (29.4, 32, 34.6): W.put('plinth', x, 0, -20.2, .1 * x)
    for x in (28.6, 32, 35.4): W.rbox('wood_dark', x - 1.4, .3, -14.5, x + 1.4, 2.7, -14.1, .01); [W.box('emit_warm', x - 1.3, .6 + k * .7 + .55, -14.6, x + 1.3, .6 + k * .7 + .56, -14.52, faces='yz') for k in range(3)]; [W.rbox('leather_tan' if (k + j) % 2 else 'leather_black', x - 1.0 + j * .7, .62 + k * .7, -14.58, x - .65 + j * .7, .9 + k * .7, -14.44, .03) for k in range(3) for j in range(3)]
    W.put('till', 35.2, 0, -16.2, math.pi, .85); W.pt('counter', 35.2, 0, -15.3, math.pi, k='shop'); W.put('ph.sofa.two-seat', 32, 0, -17.2, math.pi); downlights(W, x0 + .5, -25.6, x1 - .5, -14.4, C, 5, 5, 420, WARM)
    for x, z in ((31, -22.4), (33.5, -18.6), (29, -18.9)): W.pt('browse', x, 0, z, x)
def shop_watch(W, x0, x1, C):
    glassfront(W, x0, x1, 41.8, 45.2, 'bronze')
    for x in (39.6, 47.4): W.put('vitrine', x, 0, -24.8); [W.put('vitrine', x, 0, z, math.pi / 2) for z in (-22, -19.4)]
    for x in (42.4, 44.6): W.put('vitrine', x, 0, -20.6)
    W.rbox('gold', 38.4, 1.0, -14.16, 48.6, 1.02, -14.1, .003); W.sign('ad', (47.5, 1.0, -14.15), (-8, 0, 0), (0, 2.2, 0), i=5); W.put('till', 43.5, 0, -15.8, math.pi, .9); W.pt('counter', 43.5, 0, -14.9, math.pi, k='shop'); downlights(W, x0 + .5, -25.6, x1 - .5, -14.4, C, 5, 5, 300, WARM)
    for x, z in ((41, -22), (46, -20), (43.5, -22)): W.pt('browse', x, 0, z, x)
def shop_book(W, x0, x1, C):
    for z in (-24.6, -22.1, -19.6, -17.1): W.put('wall_book', x1 - .13, 0, z, -math.pi / 2)
    for x in (51.2, 53.8, 56.4): W.put('wall_book', x, 0, -14.12, math.pi)
    for x in (52.0, 55.4):
        for z in (-18.2, -20.8, -23.4): W.put('gond_book', x, 0, z, math.pi / 2); W.pt('browse', x + 1.1, 0, z, -math.pi / 2)
    W.put('till', 50.4, 0, -21.4, math.pi / 2, .85); W.pt('counter', 49.6, 0, -21.4, math.pi / 2, k='shop'); W.pt('serve', 51.3, 0, -21.4, -math.pi / 2, k='shop', shop='Page & Paper'); downlights(W, x0 + .5, -25.6, x1 - .5, -14.4, C, 5, 5, 460, NEUT)

# ======================================================================================================= CONCOURSE
def concourse(W):
    y = L2; X0, X1, Z0, Z1 = -110, 110, -46, -26
    voids = [(68.4, -32.1, 78, -28.0)]
    for cname, a, b in (('concW', -110, -44), ('concC', -44, 44), ('concE', 44, 110)):
        with W.z(cname):
            W.slab('floor_terrazzo', a, -36.4, b, -26, y, voids, 10); W.slab('floor_terrazzo_dark', a, -36.9, b, -36.4, y, (), 10); W.slab('floor_terrazzo_dark', a, -46, b, -45.2, y, (), 10)
            cuts = sorted([g['bx'] for g in GATES if a < g['bx'] < b]); x = a
            for c in cuts + [None]:       # carpet lounges with terrazzo aisles to each gate door
                e = (c - 3.2) if c is not None else b
                if e - x > .5: W.slab('carpet_gate', x, -45.2, e, -36.9, y, (), 9)
                if c is not None: W.slab('floor_terrazzo', c - 3.2, -45.2, c + 3.2, -36.9, y, (), 9); x = c + 3.2
    W.walkable(X0, Z0, X1, Z1, y)
    for i, (zone, a, b) in enumerate((('concW', -110, -44), ('concC', -44, 44), ('concE', 44, 110))):
        with W.z(zone):
            for x in np.arange(a + .175, b, .35):    # sloped timber slats
                p0, p1 = conc_y(x, -26), conc_y(x, -46); s = .035
                P = [(x - s, p0, -26), (x + s, p0, -26), (x + s, p1, -46), (x - s, p1, -46)]; W.poly('wood_slat', P, (0, -1, 0))
                for q in (-1, 1): W.poly('wood_slat', [(x + q * s, p0, -26), (x + q * s, p1, -46), (x + q * s, p1 + .2, -46), (x + q * s, p0 + .2, -26)], (q, 0, 0))
            n = int((b - a) / 2)
            for k in range(n): xa, xb = a + 2 * k, a + 2 * k + 2; W.poly('ceiling_black', [(xa, conc_y(xa, -26) + .4, -26), (xb, conc_y(xb, -26) + .4, -26), (xb, conc_y(xb, -46) + .4, -46), (xa, conc_y(xa, -46) + .4, -46)], (0, -1, 0))
            for x in np.arange(a + 3 + (a % 6) * 0, b, 6):
                p0, p1 = conc_y(x, -28) - .02, conc_y(x, -44.5) - .02; W.poly('emit_white', [(x - .05, p0, -28), (x + .05, p0, -28), (x + .05, p1, -44.5), (x - .05, p1, -44.5)], (0, -1, 0)); W.area(x, (p0 + p1) / 2 - .1, -36.2, .12, 16, 330, NEUT)
            for x in np.arange(-108, 109, 12):
                if a <= x < b and not (67 < x < 79):
                    if not any(abs(x - g['bx']) < 3.4 for g in GATES): y_column(W, x, -37.6, y, conc_y(x, -37.6) + .1, 1.8)
            # north glazing
            ops = [(g['bx'] - a - 1.6, g['bx'] - a + 1.6, 2.7) for g in GATES if a < g['bx'] < b]
            W.glazing(b, -46, a, -46, y, y + 9.0, 3, 3, fin=.36, op=[(b - a - o[1], b - a - o[0], o[2]) for o in ops])
            for x in np.arange(a, b, 3): yt = conc_y(x, -46); yu = conc_y(x + 3, -46); W.poly('glass', [(x, y + 9, -46), (x + 3, y + 9, -46), (x + 3, yu + .1, -46), (x, yt + .1, -46)], (0, 0, -1))
    # rear wall of the wings and band above the shops
    with W.z('concW'): rear(W, -110, -60, y); W.wall(-110, -26, -110, -46, y, y + 11, 'panel_white', None, .3, lm=5); end_wall(W, -109.8, -26.4, math.pi / 2, y)
    with W.z('concE'): rear(W, 60, 110, y); W.wall(110, -46, 110, -26, y, y + 11, 'panel_white', None, .3, lm=5); end_wall(W, 109.8, -45.4, -math.pi / 2, y)
    for zone, a, b in (('concW', -60, -44), ('concC', -44, 44), ('concE', 44, 60)):
        with W.z(zone):
            W.wall(a, -26, b, -26, y + 5.0, y + 8.6, 'wood_panel', None, .4, lm=5, col=False, ends=False); W.rbox('metal_white', a, y + 4.9, -26.5, b, y + 5.05, -25.9, .01)
    with W.z('concE'):
        for a, b, c, d in ((68.4, -28, 78, -28), (68.4, -32.1, 78, -32.1), (68.4, -32.1, 68.4, -28)): W.balustrade(a, y, b, c, d)
        for q in ((68.4, -32.1, 78, -32.1), (78, -28, 68.4, -28), (68.4, -28, 68.4, -32.1), (78, -32.1, 78, -28)): W.quad('panel_white', (q[0], y - 1.1, q[1]), (q[2] - q[0], 0, q[3] - q[1]), (0, 1.1, 0), 5)
        escalator(W, 78, -31.05, dirx=1, up=False, name='arr-down'); escalator(W, 78, -29.1, dirx=1, up=True, name='arr-up'); [infill(W, 78, a, b) for a, b in ((-32.08, -31.83), (-30.27, -29.88), (-28.32, -28.02))]; elevator(W, 63.6, -27.4, math.pi, 'L3')
        W.rbox('gloss_black', 72, y + 3.3, -32.6, 78.6, y + 3.95, -32.45, .015); W.sign('way', (78.4, y + 3.34, -32.61), (-6.2, 0, 0), (0, .56, 0), t='arrivals')
        for q in (72.6, 78): W.rod('steel', (q, y + 3.95, -32.5), (q, conc_y(q, -32.5), -32.5), .014, 6)
    with W.z('concW'):   # travelators
        for s, z in ((1, -31.2), (-1, -29.2)): travelator(W, -98, -64, z, y, s)
    for gt in GATES: gate(W, gt, y)
    # pylons with screens, ads, retail islands
    for zone, xs in (('concW', (-56,)), ('concC', (-36, 0, 36)), ('concE', (57,))):
        with W.z(zone):
            for x in xs:
                W.rbox('metal_black', x - 2.6, y + 3.0, -31.6, x + 2.6, y + 4.6, -31.4, .02)
                for s in (-1, 1): W.rod('steel', (x + s * 2, y + 4.6, -31.5), (x + s * 2, conc_y(x + s * 2, -31.5), -31.5), .02, 6)
                for f in (1, -1): W.sign('fids', (x - 2.5 * f, y + 3.08, -31.5 + .105 * f), (5.0 * f, 0, 0), (0, 1.44, 0), dep=1, cols=2, small=1)
    for zone, x in (('concW', -47), ('concC', -12), ('concC', 28), ('concE', 84)):
        with W.z(zone): W.rbox('metal_black', x - 3.3, y + 3.5, -33.9, x + 3.3, y + 4.2, -33.72, .02); [W.rod('steel', (x + s * 2.6, y + 4.2, -33.8), (x + s * 2.6, conc_y(x + s * 2.6, -33.8), -33.8), .018, 6) for s in (-1, 1)]; [W.sign('way', (x - 3.2 * f, y + 3.55, -33.81 + .095 * f), (6.4 * f, 0, 0), (0, .6, 0), t='conc' + ('' if f > 0 else '_b')) for f in (1, -1)]
    with W.z('concC'):
        for x in (-22, 22): retail_island(W, x, y, -31.2)
        for x in (-6, 6): planter(W, x, y, -31.5, 0, 1.2); W.put('totem', x * .3, y, -31.5, math.pi / 2)
    for x, zone in ((-104, 'concW'), (-59, 'concW'), (-41, 'concC'), (-8, 'concC'), (33, 'concC'), (47, 'concE'), (81.5, 'concE'), (107, 'concE')):
        with W.z(zone): W.put('bin3', x, y, -36.2, math.pi); W.put('charge', x + 1.6, y, -36.2, math.pi)

def end_wall(W, x, z, ry, y):
    """Relief and light at the end of the pier."""
    with W.at(x, y + .1, z, ry): relief(W, 19.0, 7.4, depth=.55, sp=.24, w=.1)

def rear(W, a, b, y):
    ops = [] ; W.wall(a, -26, b, -26, y, y + 8.6, 'stone_wall', None, .3, op=ops, lm=6, skirt='metal_black')
    s = 1 if a > 0 else -1
    for k in range(4):
        x = a + 7 + k * 11.5 if a < 0 else a + 8.4 + k * 11.5
        W.rbox('metal_black', x - 2.1, y + .5, -26.24, x + 2.1, y + 3.1, -26.14, .015); W.sign('ad', (x + 2.0, y + .6, -26.245), (-4.0, 0, 0), (0, 2.4, 0), i=k + (0 if a < 0 else 4)); W.area(x, y + 1.8, -26.5, 4, 2.4, 30, (1, 1, 1), dir=(0, 0, -1))
        for q in (-1, 1): W.rbox('wood_panel', x + q * 3.1 - .55, y + .12, -26.2, x + q * 3.1 + .55, y + 8.4, -26.12, .01)
    # wc niche doors
    x = a + 1.8 if a > 0 else b - 2.4
    for q, t in ((-.75, 'm'), (.75, 'w')): W.rbox('wood_dark', x + q - .45, y, -26.2, x + q + .45, y + 2.15, -26.13, .01); W.rbox('chrome', x + q + .3, y + .95, -26.24, x + q + .34, y + 1.2, -26.2, .005)
    W.sign('wc', (x + .6, y + 2.3, -26.17), (-1.2, 0, 0), (0, .5, 0))
    if a > 0:
        for q in (92, 94.2): W.put('vending', q, y, -26.62, math.pi)
    else: [W.put('vending', q, y, -26.62, math.pi) for q in (-61.6 - 3, -61.6 - 5.2)]

def travelator(W, xa, xb, z, y, d):
    with W.at(0, y, z):
        for s in (-1, 1):
            zz = s * .72; W.rbox('steel', xa, 0, zz - .11, xb, .16, zz + .11, .01); W.tube('rubber', [(xa - .3, .5, zz), (xa - .32, .8, zz), (xa - .2, .95, zz), (xa + .1, .99, zz), ((xa + xb) / 2, .99, zz), (xb - .1, .99, zz), (xb + .2, .95, zz), (xb + .32, .8, zz), (xb + .3, .5, zz)], .035, 8)
            n = 16; w = (xb - xa) / n
            for k in range(n): W.box('glass_rail', xa + k * w + .01, .16, zz - .006, xa + (k + 1) * w - .01, .96, zz + .006, faces='zZ')
            W.box('emit_soft', xa, .06, zz - s * .111 - .001, xb, .08, zz - s * .111 + .001, faces='z' if s > 0 else 'Z'); W.collide(xa - .3, 0, zz - .11, xb + .3, 1.0, zz + .11)
        for a, b in ((xa - .1, xa + 1.2), (xb - 1.2, xb + .1)): W.quad('step', (a, .012, .6), (b - a, 0, 0), (0, 0, -1.2))
        W.meta.setdefault('travelators', []).append(dict(a=[xa + 1.2, y, z], b=[xb - 1.2, y, z], d=d))

def retail_island(W, x, y, z):
    with W.at(x, y, z):
        W.rbox('wood_dark', -3, 0, -1.2, 3, .95, -.8, .015, col=True); W.rbox('wood_dark', -3, 0, .8, 3, .95, 1.2, .015, col=True); W.rbox('floor_marble', -3.05, .95, -1.25, 3.05, 1.0, -.75, .008); W.rbox('floor_marble', -3.05, .95, .75, 3.05, 1.0, 1.25, .008)
        for s in (-1, 1): W.rbox('wood_dark', s * 2.8 - .2, 0, -.8, s * 2.8 + .2, .95, .8, .015, col=True); [W.rod('metal_black', (s * 2.85, 1.0, q * 1.05), (s * 2.85, 2.7, q * 1.05), .03, 8) for q in (-1, 1)]
        W.rbox('gloss_black', -3.1, 2.7, -1.3, 3.1, 3.05, 1.3, .02); W.box('emit_warm', -2.9, 2.69, -1.1, 2.9, 2.7, 1.1, faces='y'); W.area(0, 2.66, 0, 5.6, 2, 120, WARM)
        nm = 'NOOK JUICE BAR' if x < 0 else 'GELATO ROMA'
        for f in (1, -1): W.sign('brand', (-1.6 * f, 2.74, 1.305 * f), (3.2 * f, 0, 0), (0, .27, 0), t=nm, st='cafe')
        rr = random_goods = __import__('random').Random(int(x)); from props import shelf_goods, CHOC
        for s in (-1, 1): shelf_goods(W, rr, -2.7, 1.2, 1.0, s * 1.05, .2, .22, CHOC, 'mix'); W.box('glass', -2.8, 1.0, s * 1.22 - .004, 1.3, 1.4, s * 1.22 + .004, faces='zZ')
        W.pt('counter', 1.9, 0, 0, 0, k='cafe'); W.pt('serve', 2.0, 0, 1.75, math.pi, k='cafe', shop=nm.title())

def gate(W, gt, y):
    x, bx = gt['x'], gt['bx']; zone = 'concW' if bx < -44 else ('concC' if bx < 44 else 'concE')
    with W.z(zone):
        for s in (-1, 1): door(W, bx + s * .8, -46, y, 0, 1.5, 2.5, 'slide', 'gate' + gt['id'], 'glass')
        W.put('podium', bx + 4.6, y, -43.2, math.pi); W.pt('counter', bx + 4.2, y, -44.0, math.pi, k='gate', g=gt['id']); W.pt('counter', bx + 5.1, y, -44.0, math.pi, k='gate', g=gt['id']); W.pt('serve', bx + 4.6, y, -42.0, 0, k='gate', g=gt['id'])
        W.put('bpgate', bx - .55, y, -43.4); W.put('bpgate', bx + .62, y, -43.4) if False else None; W.pt('scan', bx - .55, y, -42.4, math.pi, g=gt['id']); W.pt('counter', bx + .75, y, -43.5, 0, k='gateagent', g=gt['id'])
        W.queue_line([(bx - 1.6, -42.6), (bx - 1.6, -37.2)], y); W.pt('queue', bx - .55, y, -42.0, math.pi, k='gate', g=gt['id'], n=14)
        # gate display wall
        W.rbox('gloss_black', bx - 3.1, y + 2.95, -45.3, bx + 3.1, y + 4.5, -45.12, .02); W.sign('gate', (bx - 3.0, y + 3.02, -45.11), (6.0, 0, 0), (0, 1.4, 0), g=gt['id'])
        for s in (-1, 1): W.rod('steel', (bx + s * 2.5, y + 4.5, -45.2), (bx + s * 2.5, conc_y(bx, -45.2), -45.2), .025, 6)
        W.rbox('paint_yellow', bx - .55, y + 5.0, -37.3, bx + .55, y + 6.1, -37.18, .02); [W.sign('gatenum', (bx - .5 * f, y + 5.05, -37.24 + .065 * f), (1.0 * f, 0, 0), (0, 1.0, 0), t=gt['id']) for f in (1, -1)]; W.rod('steel', (bx, y + 6.1, -37.24), (bx, conc_y(bx, -37.24), -37.24), .02, 6)
        # seats
        rows = 0; span = (bx - 3.8 - (30 if gt['wide'] else 24), bx - 4.2)
        for xx in np.arange(span[0] + 2, span[1] - .5, 3.6):
            for z in (-44.0, -40.6, -38.4):
                if any(abs(xx - c) < 2.1 and abs(z + 37.6) < 1.4 for c in np.arange(-108, 109, 12)): continue
                if z == -44.0: seat(W, 'seat4', xx, y, z, math.pi)
                else: seat(W, 'seat4', xx, y, z, 0 if z == -38.4 else math.pi); 
        W.put('ph.plant.floor-02', span[0] + .2, y, -42.4, 1, 1.5); W.put('ph.plant.floor-tall', bx + 7.2, y, -44.6, 2, 1.5)
        for q in (8.5, 10.0): W.put('ph.sofa.two-seat', bx + q + .6, y, -40.5 + (q - 8.5) * 0, 0) if q < 9 and bx + 11 < 109 else None

# ======================================================================================================= LEVEL 1 PUBLIC
def arrivals(W):
    C = 4.7
    with W.z('arr'):
        W.slab('floor_terrazzo', -60, 8, -33, 18, 0, (), 9); W.slab('floor_terrazzo', -60, 18, 60, 42.4, 0, (), 9); W.slab('floor_terrazzo_dark', -60, 42.4, 60, 44, 0, (), 9); W.walkable(-60, 18, 60, 44, 0); W.walkable(-60, 8, -33, 18, 0)
        ceiling_flat(W, -60, 8, 60, 44, C, 'ceiling_metal', holes=[(-52.2, 10, -42.6, 16.6)])
        W.wall(-60, 8, -33, 8, 0, C, None, 'panel_white', .3, lm=5, skirt='metal_black'); W.wall(-33, 8, -33, 18, 0, C, 'panel_white', None, .3, lm=5); W.wall(-33, 18, 60, 18, 0, C, 'panel_white', 'stone_wall', .3, op=[(27, 39, 3.0)], lm=6, skirt='metal_black')
        W.glazing(-60, 44, 60, 44, 0, C, 3, 2.35, op=[(27, 33, 2.6), (57, 63, 2.6), (87, 93, 2.6)], fin=.24)
        for x in (-30, 0, 30): [door(W, x + s * 1.5, 44, 0, 0, 2.9, 2.5, 'slide', '', 'glass', auto=True) for s in (-1, 1)]; W.quad('mat_entry', (x - 3, .004, 43.6), (6, 0, 0), (0, 0, -2.4))
        for s in (-1, 1): a = (-60, 44, -60, 8) if s < 0 else (60, 18, 60, 44); W.wall(*a, 0, C, 'panel_white', None, .3, lm=5)
        for z in (21, 26, 31, 36, 41): strip(W, -58, C - .004, z - .08, 58, z + .08, 'emit_white', 900, NEUT)
        strip(W, -41.5, C - .004, 12.9, -34, 13.1, 'emit_white', 90, NEUT)
        for x in np.arange(-48, 49, 12):
            for z in (23.5, 37): W.cyl('concrete', x, 0, z, .45, C, 36); W.cyl('steel', x, 0, z, .465, .25, 36); W.collide(x - .42, 0, z - .42, x + .42, 3, z + .42)
        with W.at(-59.84, .1, 43.2, math.pi / 2): relief(W, 24.8, C - .2, depth=.3, phase=1.4)
        with W.at(59.84, .1, 18.4, -math.pi / 2): relief(W, 10.6, C - .2, depth=.3, phase=2.6)
        for x, z in ((-46, 30.2), (-30, 30.2), (30, 38.6), (46, 30.2)): planter(W, x, 0, z, 0, 1.2)
        # customs exit portal, barrier rail where people wait
        for s in (-1, 1): door(W, s * 1.5, 18, 0, 0, 2.9, 2.6, 'slide', '', 'glass_frost', auto=True); W.rbox('panel_grey', s * 4.55 - 1.5, 0, 17.9, s * 4.55 + 1.5, 3.0, 18.2, .02, col=True)
        W.rbox('paint_yellow', -6, 3.05, 18.16, 6, 3.9, 18.3, .02); W.sign('way', (-5.8, 3.12, 18.31), (11.6, 0, 0), (0, .7, 0), t='arrivals_exit')
        for s in (-1, 1): W.balustrade(s * 4.2, 0, 19.5, s * 7.5, 25.5, 1.05) if s > 0 else W.balustrade(s * 7.5, 0, 25.5, s * 4.2, 19.5, 1.05)
        for k in range(9): a = -1.0 + k * .25; W.pt('greet', 9.0 * math.sin(a * 1.25), 0, 21 + 7.4 * math.cos(a * .8), math.pi + a * .7)
        W.rbox('gloss_black', 12, 2.6, 18.16, 22, 4.3, 18.3, .02); W.sign('fids', (12.1, 2.68, 18.31), (9.8, 0, 0), (0, 1.54, 0), dep=0, cols=2); W.rbox('gloss_black', -24, 2.6, 18.16, -14, 4.3, 18.3, .02); W.sign('fids', (-23.9, 2.68, 18.31), (9.8, 0, 0), (0, 1.54, 0), dep=0, cols=2)
        W.put('infodesk', 0, 0, 34); W.pt('counter', 0, 0, 35, 0, k='info'); W.pt('serve', 0, 0, 36.7, math.pi, k='info'); W.sign('ring', (0, 3.02, 34), (.76, 0, 0), (0, .46, 0), t='INFORMATION')
        # car rental, exchange, sim desks along the back wall
        for x, t, st in ((30, 'NORTHSTAR CAR HIRE', 'way'), (40, 'CURRENCY EXCHANGE', 'gold'), (50, 'TOURIST INFORMATION', 'duty')):
            W.rbox('gloss_white', x - 3.2, 0, 20.4, x + 3.2, 1.05, 21.0, .02, col=True); W.rbox('wood_oak', x - 3.2, .1, 21.0, x + 3.2, .9, 21.02, .004); W.rbox('paint_navy' if st != 'gold' else 'gloss_black', x - 3.4, 2.5, 18.16, x + 3.4, 3.5, 18.34, .02); W.sign('brand', (x - 3.0, 2.72, 18.35), (6, 0, 0), (0, .56, 0), t=t, st=st); [W.pt('counter', x + q, 0, 19.7, 0, k='desk') for q in (-1.4, 1.4)]; W.pt('serve', x - 1.4, 0, 21.9, math.pi, k='desk')
        for x, z, r in ((-20, 28, 0), (-17, 28, 0), (-20, 29.2, math.pi), (-17, 29.2, math.pi), (18, 30, 0), (21, 30, 0), (18, 31.2, math.pi), (21, 31.2, math.pi), (-56.8, 28, math.pi / 2), (-56.8, 31, math.pi / 2), (-56.8, 34, math.pi / 2)): seat(W, 'seat4', x, 0, z, r)
        for x, z in ((-24, 28.6), (-12.5, 28.6), (13.5, 30.6), (25.5, 30.6), (-58.5, 25), (-58.5, 37), (58, 42), (-34, 42), (34, 42), (5, 42), (-5, 42)): W.put('ph.plant.floor-tall', x, 0, z, x, 1.4)
        for x in (52, 54, 56): W.put('vending', x, 0, 24.6, math.pi) if False else None
        for z in (30, 32.2, 34.4): W.put('vending', 59.3, 0, z, -math.pi / 2)
        for x, z in ((-10, 42.6), (12, 42.6), (45, 42.6)): W.put('bin3', x, 0, z, math.pi)
        for k in range(7): W.put('trolley', -40, 0, 38 + k * .27, 0); W.put('trolley', 41, 0, 38 + k * .27, 0)
        for x in (-30, 30): W.rbox('metal_black', x - 3.3, 3.2, 31.9, x + 3.3, 3.9, 32.08, .02); [W.rod('steel', (x + s * 2.6, 3.9, 32), (x + s * 2.6, C, 32), .018, 6) for s in (-1, 1)]; [W.sign('way', (x - 3.2 * f, 3.25, 31.99 + .095 * f), (6.4 * f, 0, 0), (0, .6, 0), t='arrhall') for f in (1, -1)]
    # baggage claim
    with W.z('bag'):
        C = 4.5
        rings = [(x - 4.1, -19.6, x + 4.1, 7.6) for x in (-15, 5, 25)]; W.slab('floor_terrazzo', -26.5, -34, 40, 18, 0, rings, 9); [W.slab('floor_terrazzo_dark', *r, 0, (), 9) for r in rings]; reclaim_rooms(W, C); W.walkable(-26.5, -34, 40, 18, 0); ceiling_flat(W, -26.5, -34, 40, 18, C, 'ceiling_metal')
        W.slab('floor_terrazzo', 40, -34, 84, -26, 0, (), 9); W.walkable(40, -34, 84, -26, 0); ceiling_flat(W, 40, -34, 84, -26, C, 'ceiling_metal', holes=[(68.4, -32.1, 78, -28.0)])
        W.wall(-26.5, 18, -26.5, -34, 0, C, 'panel_white', None, .3, lm=5, op=[(12, 13.4, 2.15)], skirt='metal_black'); W.wall(40, -26, 40, 18, 0, C, 'panel_white', None, .3, lm=5, skirt='metal_black'); W.wall(-26.5, 18, 40, 18, 0, C, 'panel_white', None, .28, op=[(20.5, 32.5, 3.0)], lm=5, col=False) if False else None
        W.wall(40, 18, -26.5, 18.0, 0, C, None, None, .3, lm=0, col=False, ends=False); [W.quad('panel_white', (b, 0, 17.84), (a - b, 0, 0), (0, C, 0), 5) for a, b in ((-26.5, -6), (6, 40))]; W.quad('panel_white', (6, 3.0, 17.84), (-12, 0, 0), (0, C - 3, 0), 5)
        W.wall(-26.5, -34, 84, -34, 0, C, None, 'panel_white', .3, lm=5, skirt='metal_black'); W.wall(40, -26, 84, -26, 0, C, 'panel_white', None, .3, lm=5, skirt='metal_black'); W.wall(84, -34, 84, -26, 0, C, 'panel_white', None, .3, lm=5)
        for x in np.arange(-22, 40, 8.85): strip(W, x - .08, C - .004, -33, x + .08, 17, 'emit_white', 620, NEUT)
        for x in np.arange(44, 84, 8):
            if not 67 < x < 79: strip(W, x - .08, C - .004, -33.4, x + .08, -26.6, 'emit_white', 110, NEUT)
        for i, x in enumerate((-15, 5, 25)): carousel(W, x, -6, i + 1, C)
        for x in np.arange(-5, 30, 20):
            for z in (-28, -17, 5, 14): W.cyl('concrete', x, 0, z, .42, C, 32); W.cyl('steel', x, 0, z, .435, .25, 32); W.collide(x - .4, 0, z - .4, x + .4, 3, z + .4)
        for k in range(5): W.put('egate', 46, 0, -33.1 + .3 + k * 1.15, math.pi / 2) if False else None
        for k in range(8): W.put('trolley', -25.4, 0, 4 + k * .27, 0); W.put('trolley', 38.8, 0, -10 + k * .27, 0)
        for z in (-26, -29): seat(W, 'seat4', 37.8, 0, z + 14, -math.pi / 2) if False else None
        for x, z, r in ((-25.6, -10, math.pi / 2), (-25.6, -13, math.pi / 2), (39.1, 4, -math.pi / 2), (39.1, 7, -math.pi / 2)): seat(W, 'seat4', x, 0, z, r)
        for x in (-20, 14, 34): planter(W, x, 0, 16.6, 0, 1.2)
        for k in range(3): W.sign('ad', (-26.34, .8, -16 - k * 6 + 2), (0, 0, -4.0), (0, 2.4, 0), i=k + 2); W.rbox('metal_black', -26.36, .72, -16 - k * 6 - 2.08, -26.345, 3.28, -16 - k * 6 + 2.08, .004)
        W.rbox('paint_yellow', -5.8, 3.1, 17.6, 5.8, 3.8, 17.75, .02); W.sign('way', (5.7, 3.14, 17.59), (-11.4, 0, 0), (0, .6, 0), t='customs')
        door(W, -26.5, 5.3, 0, math.pi / 2, 1.3, 2.1, 'swing', 'STAFF ONLY', 'metal_white', staff=True)

def reclaim_rooms(W, C):
    """Timber rafts, relief wall, seating islands and the baggage services desk."""
    for x in (-15, 5, 25): raft(W, x, -6, C - .34, 2.9, 11.6)
    with W.at(39.84, 0, 17.0, -math.pi / 2): pass
    with W.at(39.84, .1, -9.4, -math.pi / 2): pass
    with W.at(39.84, .1, -25.4, math.pi * 1.5): relief(W, 28.4, C - .2, depth=.3)
    with W.at(-26.34, .1, 4.2, math.pi / 2): relief(W, 15.6, C - .2, depth=.26, phase=2.0)
    with W.at(-20, .1, -33.84): relief(W, 50, C - .2, depth=.3, phase=.6)
    for x in (-5, 15):                 # benches back to back between the belts
        for z in (-11.6, -8.6, -2.6, .4):
            for s in (-1, 1): seat(W, 'seat4', x + s * .42, 0, z, s * math.pi / 2)
        planter(W, x, 0, -5.6, math.pi / 2, 1.1); W.put('bin3', x, 0, -14.0, 0); W.put('ph.plant.floor-tall', x, 0, 2.6, x, 1.25)
    for x, z in ((-24.6, 16.4), (38.2, 16.4), (38.2, -24.6), (-24.8, -32.4), (18, -32.2), (2, -32.2)): W.put('ph.plant.floor-tall', x, 0, z, x * 3, 1.3)
    with W.at(-21.0, 0, 11.6):         # baggage services
        W.rbox('gloss_white', -3.4, 0, -.35, 3.4, 1.05, .35, .02, col=True); W.rbox('wood_oak', -3.4, .1, .35, 3.4, .92, .372, .004); W.rbox('emit_warm', -3.3, .04, .30, 3.3, .07, .345, .002)
        for q in (-3.2, 3.2): W.rbox('metal_black', q - .06, 0, -.3, q + .06, 3.1, -.18, .01)
        W.rbox('paint_navy', -3.6, 2.62, -.36, 3.6, 3.42, -.12, .02); W.sign('brand', (-3.2, 2.78, -.115), (6.4, 0, 0), (0, .5, 0), t='BAGGAGE SERVICES', st='way')
        for q in (-1.5, 1.5): W.pt('counter', q, 0, -1.1, 0, k='desk'); W.rbox('gloss_black', q + .5, 1.05, -.2, q + 1.0, 1.42, -.16, .008)
        W.pt('serve', -1.5, 0, 1.15, math.pi, k='desk'); W.pt('serve', 1.5, 0, 1.15, math.pi, k='desk')

def carousel(W, x, z, n, C):
    """Flat plate reclaim belt: racetrack loop, plates animated at runtime."""
    with W.at(x, 0, z):
        hx, L, r = 1.7, 9.0, 1.7; S = 20
        def loop(rad, y): return [(hx * 0 + rad * math.cos(t), y, L + rad * math.sin(t)) for t in np.linspace(0, math.pi, S)] + [(rad * math.cos(t), y, -L + rad * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, S)]
        def band(mat, r0, y0, r1, y1, flip=False):
            a = np.array(loop(r0, y0) + [loop(r0, y0)[0]]); b = np.array(loop(r1, y1) + [loop(r1, y1)[0]]); W.grid(mat, np.stack([a, b]), smooth=True, closed_v=True, flip=flip)
        band('steel', 2.25, 0, 2.25, .4); band('steel', 2.25, .4, 2.15, .42); band('steel', 2.15, .42, 2.15, .36); band('rubber', 2.15, .36, 1.15, .38); band('steel', 1.15, .38, 1.15, .62); band('steel', 1.15, .62, .95, .66); band('panel_grey', .95, .66, .0, .66)
        W.collide(-2.2, 0, -L - 1.4, 2.2, .7, L + 1.4); W.collide(-1.3, 0, -L - 2.2, 1.3, .7, L + 2.2)
        for zz in (-6, 0, 6):
            W.rbox('metal_black', -.12, .6, zz - .12, .12, 2.5, zz + .12, .01)
        W.rbox('gloss_black', -1.5, 2.4, -.14, 1.5, 3.4, .14, .02); W.rod('steel', (0, 3.4, 0), (0, C, 0), .03, 8)
        for f in (1, -1): W.sign('reclaim', (-1.45 * f, 2.45, .145 * f), (2.9 * f, 0, 0), (0, .9, 0), n=n)
        W.rbox('steel', -.7, .66, 3.2, .7, 1.5, 4.6, .03); W.quad('rubber', (-.6, .7, 3.19), (1.2, 0, 0), (0, .7, 0), two=True)
        W.meta.setdefault('carousels', []).append(dict(p=[x, .4, z], L=L, r=1.65, n=n))
        for k in range(14):
            s = -1 if k % 2 else 1; W.pt('reclaim', s * 2.75, 0, -8 + (k // 2) * 2.6, -s * math.pi / 2, n=n)

# ======================================================================================================= BACK OF HOUSE
def backstage(W):
    y = L2; C = y + 3.0
    with W.z('staff'):
        # corridor from the hall to the staff lift
        W.slab('floor_resin', -30.6, -14, -27.2, 7.85, y, (), 9); W.walkable(-30.6, -14, -27.2, 8, y, 1); ceiling_flat(W, -30.6, -14, -27.2, 7.85, C, 'ceiling_white')
        W.wall(-27.2, -14, -27.2, 7.85, y, C, 'paint_grey', None, .2, lm=6); W.wall(-30.6, 7.85, -30.6, -14, y, C, 'paint_grey', 'plaster', .2, op=[(4.0, 5.1, 2.1), (14.5, 15.6, 2.1)], lm=6); W.wall(-30.6, -14, -27.2, -14, y, C, None, 'paint_grey', .2, lm=6); W.quad('paint_grey', (-27.2, y, 7.84), (-3.4, 0, 0), (0, 3, 0), 6) if False else None
        for z in (-10, -5, 0, 5): strip(W, -29.0, C - .004, z - .6, -28.8, z + .6, 'emit_cool', 70, COOL)
        W.box('paint_yellow', -30.49, y + 1.0, -14, -30.485, y + 1.12, 7.8, faces='X') if False else None
        door(W, -28.7, 8, y, 0, 1.3, 2.1, 'swing', 'STAFF ONLY', 'metal_white', staff=True); W.sign('plate', (-27.9, y + 1.4, 8.16), (.34, 0, 0), (0, .34, 0), t='STAFF ONLY')
        door(W, -30.6, 3.3, y, math.pi / 2, 1.0, 2.05, 'swing', 'SECURITY CONTROL', 'paint_grey', staff=True); door(W, -30.6, -7.2, y, math.pi / 2, 1.0, 2.05, 'swing', 'AIRPORT OPERATIONS', 'paint_grey', staff=True)
        for z, t in ((2.1, 'SECURITY CONTROL'), (-8.4, 'OPERATIONS CENTRE')): W.sign('plate', (-30.49, y + 1.4, z), (0, 0, -.5), (0, .3, 0), t=t)
        elevator(W, -28.9, -12.6, 0, 'S1', 'steel', False, staff=True); W.put('extinguisher', -27.32, y, -4, -math.pi / 2)
        W.sign('plate', (-27.31, y + 1.3, 1.6), (0, 0, 1.6), (0, .9, 0), t='notice')
        # security control room
        for z0, z1, nm in ((-2.9, 7.85, 'sec'), (-14, -3.1, 'ops')):
            W.slab('carpet_office', -46, z0, -30.7, z1, y, (), 9); W.walkable(-46, z0, -30.7, z1, y, 1); ceiling_flat(W, -46, z0, -30.7, z1, C, 'ceiling_white'); W.wall(-46, z1, -46, z0, y, C, 'paint_blue' if nm == 'sec' else 'plaster', None, .2, lm=6)
            for xx in (-42, -37, -33): [strip(W, xx - .6, C - .004, zz - .1, xx + .6, zz + .1, 'emit_cool' if nm == 'sec' else 'emit_white', 32 if nm == 'sec' else 80, COOL) for zz in (z0 + 2.6, z1 - 2.6)]
        W.wall(-46, -3, -30.7, -3, y, C, 'plaster', 'plaster', .2, lm=6); W.quad('plaster', (-30.7, y, 7.84), (-15.3, 0, 0), (0, 3, 0), 6); W.quad('plaster', (-46, y, -13.99), (15.3, 0, 0), (0, 3, 0), 6); W.collide(-46, y, 7.8, -30.7, y + 3, 7.9); W.collide(-46, y, -14.1, -30.7, y + 3, -13.95)
        W.rbox('metal_black', -45.9, y + .8, -1.6, -45.8, y + 2.8, 6.6, .01)       # video wall
        for r in range(3):
            for k in range(6): W.sign('cctv', (-45.79, y + .85 + r * .65, 6.5 - k * 1.35), (0, 0, -1.31), (0, .62, 0), i=r * 6 + k)
        W.area(-45.5, y + 1.8, 2.5, 8, 2, 60, (.55, .75, 1), dir=(1, 0, 0))
        for zz in (-.4, 1.9, 4.2): 
            for xx in (-42.6, -39.6): W.put('desk', xx, y, zz, math.pi / 2); W.put('officechair', xx + .8, y, zz, -math.pi / 2); W.pt('deskseat', xx + .78, y, zz, -math.pi / 2, h=.5)
        W.put('rack', -31.4, y, 6.9, math.pi); W.put('rack', -32.05, y, 6.9, math.pi); W.put('rack', -32.7, y, 6.9, math.pi); W.put('locker', -36, y, 7.55, math.pi); W.put('locker', -37.3, y, 7.55, math.pi)
        for xx in (-43.5, -40.5, -37.5, -34.5):
            for zz, r in ((-6, 0), (-7.0 - .0, math.pi)): pass
            W.put('desk', xx, y, -6.4, 0); W.put('desk', xx, y, -7.3, math.pi); W.put('officechair', xx, y, -5.6, math.pi); W.put('officechair', xx, y, -8.1, 0); W.pt('deskseat', xx, y, -5.62, math.pi, h=.5); W.pt('deskseat', xx, y, -8.08, 0, h=.5)
        for xx in (-45, -44, -43, -42): W.put('cabinet', xx, y, -13.7, 0)
        W.sign('ops', (-39.8, y + .95, -13.97), (6.4, 0, 0), (0, 1.8, 0)); W.rbox('metal_black', -39.9, y + .88, -13.99, -33.3, y + 2.82, -13.975, .004); W.put('ph.plant.floor-02', -31.6, y, -12.9, 1, 1.2); W.put('ph.plant.floor-02', -45.2, y, -3.8, 1, 1.2)
    # baggage hall level 1
    with W.z('bhs'):
        C = 5.0
        W.slab('floor_resin', -60, -46, -26.5, 8, 0, (), 7); W.walkable(-60, -46, -26.5, 8, 0, 1); ceiling_flat(W, -60, -46, -26.5, 8, C, 'concrete')
        W.wall(-60, 8, -60, -46, 0, C, 'concrete', None, .3, lm=5); W.wall(-26.5, -46, -26.5, 8, 0, C, 'concrete', None, .3, lm=5, op=[(50.6 + .1, 52.1 - .1, 2.15)], col=True) if False else [W.quad('concrete', (-26.66, 0, a), (0, 0, b - a), (0, C, 0), 5) for a, b in ((-46, 4.6), (6.0, 8))]; W.quad('concrete', (-26.66, 2.1, 4.6), (0, 0, 1.4), (0, C - 2.1, 0), 5)
        W.wall(-60, 8, -26.5, 8, 0, C, 'concrete', None, .3, lm=5)
        ops = [(3, 8.4, 4.2), (12, 17.4, 4.2), (22, 27.4, 4.2), (30, 31.2, 2.15)]; W.wall(-60, -46, -26.5, -46, 0, C + .5, None, 'concrete', .3, op=ops, lm=5, reveal='steel_dark')
        for z in np.arange(-42, 8, 7): strip(W, -58, C - .5, z - .06, -29, z + .06, 'emit_cool', 420, COOL); W.rbox('metal_white', -58, C - .5, z - .1, -29, C - .4, z + .1, .01)
        door(W, -29.4, -46, 0, 0, 1.1, 2.1, 'swing', 'APRON ACCESS', 'paint_yellow', staff=True)
        for x in (-54, -42):
            for z in (-34, -22, -10, 2): W.rbox('concrete_dark', x - .35, 0, z - .35, x + .35, C, z + .35, .03, col=True); W.box('paint_yellow', x - .36, 0, z - .36, x + .36, 1.1, z + .36, faces='xXzZ')
        conveyor(W, [(-57.5, 3), (-57.5, -38)], .9); conveyor(W, [(-48, 5), (-48, -36)], 1.1); conveyor(W, [(-36, 5), (-36, -36)], .9); conveyor(W, [(-57, 4.6), (-36, 4.6)], 2.6)
        for z in (-30, -24, -18, -12): W.pt('bagwork', -46.6, 0, z, -math.pi / 2); W.pt('bagwork', -34.6, 0, z, -math.pi / 2)
        for z in (-15, -8): W.put('rack', -27.4, 0, z, -math.pi / 2); W.put('cabinet', -27.1, 0, z + 1.2, -math.pi / 2)
        W.put('locker', -27.2, 0, 2.6, -math.pi / 2); W.put('desk', -28.6, 0, -20, math.pi / 2); W.put('officechair', -27.8, 0, -20, -math.pi / 2); W.pt('deskseat', -27.82, 0, -20, -math.pi / 2, h=.5)
        for x in (-59.7,): [W.put('extinguisher', x, 0, z, math.pi / 2) for z in (-40, -20, 0)]
        for a in (-50.5, -40.5, -33): W.box('mark_yellow', a - .06, .003, -45, a + .06, .004, 6, faces='Y')

def conveyor(W, pts, h):
    for (xa, za), (xb, zb) in zip(pts[:-1], pts[1:]):
        L = math.hypot(xb - xa, zb - za)
        with W.at(xa, 0, za, math.atan2(-(zb - za), xb - xa)):
            for s in (-1, 1): W.rbox('metal_white', 0, h - .22, s * .5 - .04, L, h + .1, s * .5 + .04, .008); W.rbox('paint_yellow', 0, h + .1, s * .5 - .03, L, h + .13, s * .5 + .03, .004)
            W.box('rubber', 0, h - .05, -.46, L, h, .46, faces='yY'); n = max(2, int(L / 3))
            for k in range(n + 1):
                x = min(max(.1, L * k / n), L - .1)
                for s in (-1, 1): W.rbox('metal_white', x - .04, 0, s * .5 - .04, x + .04, h - .2, s * .5 + .04, .006)
            if h < 2: W.collide(0, 0, -.55, L, h + .1, .55)
            P = lambda x, y, z: (W.M @ V(x, y, z, 1))[:3].round(3).tolist(); W.meta.setdefault('belts', []).append([P(0, h, 0), P(L, h, 0)])
