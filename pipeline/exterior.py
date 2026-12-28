"""Everything outdoors: building shell and roofs, apron, taxiways, runways, jet bridge roots, landside roads, parking, tower, hangars, landscape."""
from world import *
L2 = 6.0
from terminal import GATES, hall_y, conc_y, door, strip
RWY = [dict(z=-410, x0=-1300, x1=1300, w=60, n=('09R', '27L')), dict(z=-640, x0=-1250, x1=1250, w=50, n=('09L', '27R'))]
TWA, LANE, TWB, TWC = -230, -165, -525, -755; LINKS = (-180, 180); CONN = (-1230, -620, 620, 1230)
R = np.random.default_rng(11)

def flat(W, mat, x0, z0, x1, z1, y=0, lm=0, n=1):
    xs = np.linspace(x0, x1, n + 1)
    for a, b in zip(xs[:-1], xs[1:]): W.quad(mat, (a, y, z1), (b - a, 0, 0), (0, 0, z0 - z1), lm)
def ribbon(W, mat, pts, w, y=0, off=0, y1=None, lm=0):
    """Flat strip of width w along a polyline (x, z)."""
    P = np.asarray(pts, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; nrm = np.stack([-d[:, 1], d[:, 0]], 1); a, b = P + nrm * (off - w / 2), P + nrm * (off + w / 2); ys = np.full(len(P), y) if y1 is None else np.linspace(y, y1, len(P))
    G = np.stack([np.stack([a[:, 0], ys, a[:, 1]], 1), np.stack([b[:, 0], ys, b[:, 1]], 1)], 1); W.grid(mat, G, uv=G[..., [0, 2]], flip=True)
def curve(x0, z0, x1, z1, r, n=10, first='x'):
    """Corner path from (x0,z0) to (x1,z1): straight, rounded corner of radius r, straight."""
    sx, sz = np.sign(x1 - x0) or 1, np.sign(z1 - z0) or 1; r = min(r, abs(x1 - x0), abs(z1 - z0)); t = np.linspace(0, math.pi / 2, n)
    if first == 'x': return [(x0, z0)] + [(x1 - sx * r + sx * r * math.sin(a), z0 + sz * r * (1 - math.cos(a))) for a in t] + [(x1, z1)]
    return [(x0, z0)] + [(x0 + sx * r * (1 - math.cos(a)), z1 - sz * r + sz * r * math.sin(a)) for a in t] + [(x1, z1)]
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', 'L': 'fed', 'R': 'abefg/', 'A': 'abcefg'}
def glyph(W, mat, ch, x, z, h, ry, y=.0):
    """Painted block character, h metres tall, readable when travelling along +z rotated by ry."""
    w, t = h * .42, h * .13; s = dict(a=(-w, -h / 2, w, -h / 2 + t), d=(-w, h / 2 - t, w, h / 2), g=(-w, -t / 2, w, t / 2), b=(w - t, -h / 2, w, 0), c=(w - t, 0, w, h / 2), f=(-w, -h / 2, -w + t, 0), e=(-w, 0, -w + t, h / 2))
    with W.at(x, y, z, ry):
        for c in SEG.get(ch, ''):
            if c == '/': W.poly(mat, [(0, 0, 0), (t * 1.2, 0, 0), (w, 0, h / 2), (w - t * 1.2, 0, h / 2)], (0, 1, 0)); continue
            a, b, c2, d = s[c]; W.quad(mat, (a, 0, d), (c2 - a, 0, 0), (0, 0, b - d))
def word(W, mat, t, x, z, h, ry, y=0):
    n = len(t); w = h * 1.1
    for i, ch in enumerate(t): o = (i - (n - 1) / 2) * w; glyph(W, mat, ch, x + o * math.cos(ry), z - o * math.sin(ry), h, ry, y)

# ------------------------------------------------------------------------------------------------------ prototypes
def protos(W):
    for nm, m in (('lt_white', 'emit_white'), ('lt_blue', 'emit_blue'), ('lt_green', 'emit_green'), ('lt_red', 'emit_red'), ('lt_amber', 'emit_amber')):
        g = W.proto(nm); g.cyl('metal_black', 0, 0, 0, .09, .22, 8); g.sphere(m, 0, .30, 0, .13, 8, 6)
    g = W.proto('flood'); g.lathe('concrete', [(0, 0), (.55, 0), (.55, .9), (.3, 1.0)], 16); g.cyl('steel', 0, .9, 0, .24, 24, 14, r1=.13)
    g.rbox('metal_black', -2.4, 23.6, -.2, 2.4, 23.9, .2, .03)
    for i in range(6):
        for s in (0, 1):
            with g.at(-2.1 + i * .84, 24.15 + s * .55, .1, 0, .75): g.rbox('metal_black', -.36, -.22, -.12, .36, .22, .1, .03); g.quad('emit_white', (-.31, -.18, .102), (.62, 0, 0), (0, .36, 0))
    g.rod('metal_black', (-2.1, 23.8, 0), (-2.1, 25, 0), .04, 6); g.rod('metal_black', (2.1, 23.8, 0), (2.1, 25, 0), .04, 6)
    g = W.proto('lamp'); g.cyl('steel', 0, 0, 0, .09, 8.5, 10, r1=.055); g.rod('steel', (0, 8.4, 0), (0, 8.75, 1.8), .04, 8); g.rbox('metal_black', -.16, 8.68, 1.4, .16, 8.80, 2.3, .03); g.quad('emit_warm', (-.12, 8.675, 1.45), (.24, 0, 0), (0, 0, .8))
    g = W.proto('bollard'); g.cyl('steel', 0, 0, 0, .08, .95, 14, bevel=.02); g.cyl('emit_warm', 0, .78, 0, .081, .84, 14, caps=False); g.collide(-.09, 0, -.09, .09, .95, .09)
    g = W.proto('fence'); 
    for x in (0, 3): g.rod('steel', (x, 0, 0), (x, 2.6, 0), .035, 6)
    for y in np.arange(.15, 2.5, .3): g.box('steel', 0, y, -.006, 3, y + .012, .006, faces='zZyY')
    for x in np.arange(.15, 3, .15): g.box('steel', x, .1, -.006, x + .01, 2.45, .006, faces='zZ')
    for y in (2.55, 2.7, 2.85): g.rod('steel', (0, y, (y - 2.5) * .8), (3, y, (y - 2.5) * .8), .008, 4)
    g = W.proto('acunit'); g.rbox('metal_white', -1.4, .2, -1.0, 1.4, 1.7, 1.0, .04); g.rbox('metal_black', -1.3, 0, -.9, 1.3, .2, .9, .02); [g.cyl('metal_black', s * .65, 1.7, 0, .5, 1.78, 20) for s in (-1, 1)]; g.box('louvre', -1.2, .4, 1.0, 1.2, 1.5, 1.01, faces='Z')
    g = W.proto('solar'); 
    with g.at(0, .5, 0, 0, -.2): g.rbox('solar', -1.0, -.02, -1.6, 1.0, .03, 1.6, .008)
    # stop shelter, bench at the kerb
    g = W.proto('shelter')
    for x in (-2.4, 2.4): g.rod('steel_dark', (x, 0, -.6), (x, 2.5, -.6), .05, 10)
    g.rbox('metal_black', -2.8, 2.5, -1.0, 2.8, 2.62, 1.0, .03); g.quad('glass', (-2.4, .15, -.6), (4.8, 0, 0), (0, 2.2, 0)); g.quad('emit_white', (-2.4, 2.498, -.5), (4.8, 0, 0), (0, 0, .12)); g.rbox('wood_oak', -1.8, .42, -.5, 1.2, .48, -.1, .01); [g.rbox('metal_black', x, 0, -.45, x + .06, .42, -.15, .01) for x in (-1.6, 1.0)]; g.collide(-2.8, 0, -.7, 2.8, 2.5, -.5)
    # trees: trunk, limbs and leaf cards
    for k, (H, rad, leafm, tint) in enumerate(((9.5, 3.0, 'leaf', 1), (12.5, 3.6, 'leaf', .9), (7.0, 2.3, 'leaf_b', 1))):
        for lod, n in (('', 420), ('_far', 46)):
            g = W.proto(f'tree{k}{lod}'); r = np.random.default_rng(40 + k); tr = H * .36; g.tube('bark', [(0, 0, 0), (.06, tr * .5, .03), (0, tr, 0), (.05, H * .72, -.05)], [.2 + H * .008, .17, .14, .05], 8 if not lod else 5)
            if not lod:
                for i in range(9): a = i * 2.4; b = tr * (.8 + .1 * i / 2); L = rad * (.55 + .25 * r.random()); g.tube('bark', [(0, b, 0), (math.cos(a) * L * .5, b + L * .45, math.sin(a) * L * .5), (math.cos(a) * L, b + L * .8, math.sin(a) * L)], [.07, .05, .02], 5)
            c = np.array([0, tr + (H - tr) * .5, 0]); e = np.array([rad, (H - tr) * .56, rad]); sz = .62 if not lod else 1.9
            for i in range(n):
                d = r.normal(size=3); d /= np.linalg.norm(d); q = (.62 + .38 * r.random() ** .5) * (1 + .16 * math.sin(d[0] * 5 + k) * math.cos(d[2] * 4 + d[1] * 3)); p = c + d * e * q; n2 = norm(d + r.normal(size=3) * .55); u = norm(np.cross(n2, r.normal(size=3))); v = np.cross(n2, u); s = sz * (.75 + .5 * r.random()); sh = .55 + .45 * max(0, min(1, (p[1] - tr) / (H - tr) * .7 + .3 * (q - .6) / .4)); g.col = (sh * tint, sh * tint, sh * tint * .95)
                g._emit(leafm, [p - u * s - v * s, p + u * s - v * s, p + u * s + v * s, p - u * s + v * s], np.repeat(norm(d * .8 + V(0, .5, 0))[None], 4, 0), [[0, 0], [1, 0], [1, 1], [0, 1]], [0, 1, 2, 0, 2, 3])
            g.col = None; g.collide(-.25, 0, -.25, .25, 3, .25) if not lod else None
    for nm, L in (('hedge', 4.0),):
        g = W.proto(nm); g.rbox('green_wall', -L / 2, 0, -.45, L / 2, 1.0, .45, .12, col=True)
    # taxiway sign
    g = W.proto('twsign'); g.rbox('metal_black', -1.0, .15, -.12, 1.0, .85, .12, .02); g.rbox('mark_yellow', -.95, .2, -.125, .95, .8, .125, .005); [g.box('mark_black', x - .1, .35, -.128, x + .1, .65, .128, faces='zZ') for x in (-.5, 0, .5)]; [g.rod('metal_black', (x, 0, 0), (x, .2, 0), .04, 6) for x in (-.7, .7)]
    # jet bridge pieces: pivot at the origin, tunnel along +z
    def tunnel(nm, w, h, L, out, inn):
        g = W.proto(nm); t = .09
        for s in (-1, 1): g.box(out, s * w / 2 - (t if s > 0 else 0), 0, 0, s * w / 2 + (0 if s > 0 else t), h, L, faces='X' if s > 0 else 'x'); g.quad(inn, (s * (w / 2 - t), .06, 0 if s < 0 else L), (0, 0, L if s < 0 else -L), (0, h - .16, 0))
        g.box(out, -w / 2, h, 0, w / 2, h + .08, L, faces='Y'); g.box(out, -w / 2, -.22, 0, w / 2, -.2, L, faces='y'); g.box(out, -w / 2, -.2, 0, w / 2, h + .08, L, faces='zZxX') if False else None
        for z in (0, L):      # end rings
            for a, b, c, d in ((-w / 2 - .03, -.25, w / 2 + .03, 0), (-w / 2 - .03, h - .08, w / 2 + .03, h + .12), (-w / 2 - .03, 0, -w / 2 + t, h), (w / 2 - t, 0, w / 2 + .03, h)): g.box(out, a, b, z - .08 if z else 0, c, d, z if z else .08)
        g.quad('rubber_floor', (-w / 2 + t, .02, L), (w - 2 * t, 0, 0), (0, 0, -L)); g.quad('panel_white', (-w / 2 + t, h - .1, 0), (w - 2 * t, 0, 0), (0, 0, L)); 
        for z in np.arange(1.2, L, 2.2): g.quad('emit_white', (-.12, h - .104, z), (.24, 0, 0), (0, 0, 1.1))
        for s in (-1, 1): g.rod('steel', (s * (w / 2 - t - .06), .95, .1), (s * (w / 2 - t - .06), .95, L - .1), .025, 8); [g.box(out, s * w / 2 - (0 if s > 0 else .05), 0, z, s * w / 2 + (.05 if s > 0 else 0), h, z + .08) for z in np.arange(1.0, L, 1.6)]
        for s in (-1, 1): g.quad('glass_dark', (s * (w / 2 + .006), 1.0, .6 if s < 0 else L - .6), (0, 0, (L - 1.2) if s < 0 else -(L - 1.2)), (0, .0001, 0)) if False else None
    tunnel('jb_a', 3.1, 2.75, 9.0, 'cladding', 'panel_white'); tunnel('jb_b', 2.75, 2.5, 9.0, 'metal_white', 'panel_grey')
    g = W.proto('jb_cab')     # origin at floor centre, opening towards -x, tunnel side +z back
    w = 1.75
    g.box('cladding', -w, 2.6, -w, w, 2.8, w); g.box('metal_black', -w, -.25, -w, w, 0, w); g.quad('rubber_floor', (-w, .004, w), (2 * w, 0, 0), (0, 0, -2 * w)); g.quad('panel_white', (-w, 2.598, -w), (2 * w, 0, 0), (0, 0, 2 * w)); g.quad('emit_white', (-.5, 2.59, -.5), (1, 0, 0), (0, 0, 1))
    g.box('metal_white', -w, 0, -w - .08, w, 2.6, -w, faces='xXyYzZ'); g.box('metal_white', w - .08, 0, -w, w, 2.6, w); g.rbox('metal_black', .3, .0, -w + .02, 1.2, 1.15, -w + .5, .02); g.quad('screen_app', (.4, 1.16, -w + .42), (.6, 0, 0), (0, .02, -.3)) if False else None
    for i in range(5): z = i * .14; [g.box('rubber', -w - .16 - z, 0.0, s * (w - .06) - .05, -w - .04 - z, 2.62, s * (w - .06) + .05) for s in (-1, 1)]; g.box('rubber', -w - .16 - z, 2.56, -w, -w - .04 - z, 2.72, w)
    g.box('metal_black', -w - .75, -.12, -w + .1, -w, -.0, w - .1); g.collide(-w, 0, -w - .1, w, 2.6, -w + .05); g.collide(w - .1, 0, -w, w, 2.6, w)
    g = W.proto('jb_leg'); [g.rbox('steel_dark', s * 1.9 - .16, 0, -.16, s * 1.9 + .16, 1.0, .16, .02) for s in (-1, 1)]     # scaled in y at runtime
    g = W.proto('jb_wheels'); g.rbox('steel_dark', -2.1, .55, -.25, 2.1, .85, .25, .03); [g.lathe('rubber', [(.12, -.2), (.42, -.2), (.48, -.12), (.48, .12), (.42, .2), (.12, .2)], 24) for _ in (0,)] if False else None
    for s in (-1, 1):
        for q in (-.35, .35):
            with g.at(s * 1.9 + q * .8, .48, 0, 0, 0, math.pi / 2): g.lathe('rubber', [(0, -.16), (.4, -.16), (.48, -.08), (.48, .08), (.4, .16), (0, .16)], 22)
    g.rbox('paint_yellow', -.5, .85, -.3, .5, 1.3, .3, .04)

# ------------------------------------------------------------------------------------------------------ building shell
def shell(W):
    with W.z('ext:near'):
        # ground floor airside wall under the concourse, one cladding skin with roller doors
        ops = [(110 - 57, 110 - 51.6, 4.2), (110 - 48, 110 - 42.6, 4.2), (110 - 38, 110 - 32.6, 4.2), (110 - 30, 110 - 28.8, 2.15)]
        W.wall(110, -46.3, -110, -46.3, 0, 5.4, None, 'cladding_dark', .3, op=sorted([(220 - b, 220 - a, h) for a, b, h in ops]), lm=3, reveal='steel_dark', skirt=None)
        for x in np.arange(-108, 110, 12):
            if not (-60 < x < -28): W.rbox('louvre', x + 3, 3.2, -46.62, x + 8, 4.6, -46.44, .02); W.rbox('metal_white', x + .5, .1, -46.6, x + 2.6, 2.4, -46.44, .02) if int(x) % 24 == 0 else None
        W.rbox('metal_white', -110.3, 5.35, -46.75, 110.3, 6.02, -45.9, .05); [W.quad('emit_warm', (x, 5.345, -46.62), (10, 0, 0), (0, 0, .12)) for x in range(-110, 110, 10)]
        for x in np.arange(-105, 110, 15): W.rbox('metal_black', x - .15, 4.9, -46.9, x + .15, 5.1, -46.45, .02); W.quad('emit_white', (x - .12, 4.898, -46.86), (.24, 0, 0), (0, 0, .3)); W.area(x, 4.85, -46.9, .6, .4, 60, (1, .9, .75))
        # landside faces of the wings, wing ends, side walls of the middle block
        for a, b in ((-110, -60.2), (60.2, 110)): W.wall(a, -25.6, b, -25.6, 0, 14.2, None, 'cladding', .3, lm=2.5)
        for s in (-1, 1): x = s * 110.35; W.wall(x, -46 if s > 0 else -25.6, x, -25.6 if s > 0 else -46, 0, 14.3, None, 'cladding', .3, lm=2.5) if False else W.quad('cladding', (x, 0, -25.5 if s > 0 else -46.4), (0, 0, -20.9 if s > 0 else 20.9), (0, 14.3, 0), 2.5); W.collide(x - .2, 0, -46.5, x + .2, 6, -25.4)
        for s in (-1, 1): x = s * 60.35; W.quad('cladding', (x, 0, 8.1 if s > 0 else -25.6), (0, 0, -33.7 if s > 0 else 33.7), (0, 12.2, 0), 2.5); W.quad('stone_wall', (x, 0, 44.2 if s > 0 else 8.1), (0, 0, -36.1 if s > 0 else 36.1), (0, 6.0, 0), 3); W.collide(x - .3, 0, -26, x + .3, 6, 44)
        for s in (-1, 1): W.collide(s * 85 - 25, 0, -25.8, s * 85 + 25, 6, -25.4)
        for x in np.arange(-59, 60, 3): W.quad('cladding', (x - 1, 12.0, 7.86), (0, 0, 0), (0, 0, 0)) if False else None
        W.quad('cladding', (60, 11.6, 7.8), (-120, 0, 0), (0, 8.9, 0), 2)     # hall gable above the mid roof
    with W.z('ext:roof'):
        xs = np.linspace(-62.5, 62.5, 84); zs = [1.5, 12, 26, 40, 50, 59.5]; sky = (-48, -24, 0, 24, 48)
        top = lambda x: hall_y(x) + .75
        for a, b in zip(zs[:-1], zs[1:]):      # wave roof in strips, cut around the skylights
            for i in range(len(xs) - 1):
                xm = (xs[i] + xs[i + 1]) / 2
                if any(abs(xm - s) < 1.8 for s in sky) and a >= 12 and b <= 40: continue
                W.poly('roof_metal', [(xs[i], top(xs[i]), b), (xs[i + 1], top(xs[i + 1]), b), (xs[i + 1], top(xs[i + 1]), a), (xs[i], top(xs[i]), a)], (0, 1, 0))
        for s in sky: [W.quad('metal_white', q0, q1, (0, .75, 0)) for q0, q1 in (((s - 2, top(s), 12), (0, 0, 28)), ((s + 2, top(s), 40), (0, 0, -28)), ((s + 2, top(s), 12), (-4, 0, 0)), ((s - 2, top(s), 40), (4, 0, 0)))]
        G = np.array([[(x, hall_y(x) + .2, z) for z in (44.2, 59.2)] for x in xs]); W.grid('wood_panel', G, uv=G[..., [2, 0]], flip=False)     # canopy soffit
        G = np.array([[(x, hall_y(x) + .2 + .56 * t, 59.5 + .0 * t) for t in (0, 1)] for x in xs]); W.grid('metal_white', G, uv=G[..., [0, 1]])
        G = np.array([[(x, hall_y(x) - .15 + .9 * t, 1.5) for t in (0, 1)] for x in xs]); W.grid('metal_white', G, uv=G[..., [0, 1]], flip=True)
        for s in (-1, 1): W.quad('metal_white', (s * 62.5, hall_y(62.5) + .1, 59.5 if s > 0 else 1.5), (0, 0, -58 if s > 0 else 58), (0, .66, 0)); W.quad('panel_white', (s * 62.5 if s < 0 else 60, hall_y(62) + .1, 1.5), (2.5, 0, 0), (0, 0, 43))
        for x in (-54, -30, -6, 18, 42): W.tube('metal_white', [(x, 6, 58.0), (x + 1.4, 12, 57.6), (x + 5, hall_y(x + 5) + .2, 56)], [.26, .22, .14], 16); W.tube('metal_white', [(x + 12, 6, 58.0), (x + 10.6, 12, 57.6), (x + 7, hall_y(x + 7) + .2, 56)], [.26, .22, .14], 16)
        xc = np.linspace(-112, 112, 130)
        G = np.array([[(x, conc_y(x, z) + .62, z) for z in (-25, -46, -50.5)] for x in xc]); W.grid('roof_metal', G, uv=G[..., [2, 0]]); G = np.array([[(x, conc_y(x, z) + .2, z) for z in (-46.2, -50.4)] for x in xc]); W.grid('wood_panel', G, uv=G[..., [2, 0]], flip=True)
        G = np.array([[(x, conc_y(x, -50.5) + .2 + .42 * t, -50.5) for t in (0, 1)] for x in xc]); W.grid('metal_white', G, uv=G[..., [0, 1]], flip=True); G = np.array([[(x, conc_y(x, -25) - .4 + 1.02 * t, -25) for t in (0, 1)] for x in xc]); W.grid('metal_white', G, uv=G[..., [0, 1]])
        flat(W, 'roof_flat', -60.4, -25, 60.4, 8, 11.7, 0, 4)
        for q in ((-60.4, -25, .3, 33), (60.1, -25, .3, 33)): W.rbox('metal_white', q[0], 11.6, q[1], q[0] + q[2], 12.5, q[1] + q[3], .03)
        for x in np.arange(-52, 54, 13): [W.put('acunit', x, 11.7, z, 0, solid=False) for z in (-3, -14)]
        for x in np.arange(-46, 47, 6.5):
            for z in (-19, -8.5, 3): W.put('solar', x, 11.7, z, 0, solid=False); W.put('solar', x + 2.15, 11.7, z, 0, solid=False)
        # wing roofs carry solar rows
    with W.z('ext:near'):
        W.rbox('metal_white', -21.4, 14.9, 59.55, 21.4, 16.9, 59.75, .05); W.sign('logo', (-21, 15.0, 59.76), (42, 0, 0), (0, 1.8, 0), t='MERIDIAN INTERNATIONAL AIRPORT'); [W.rod('steel', (x, 16.8, 59.6), (x, hall_y(x) + .5, 59.4), .05, 8) for x in (-20, -10, 0, 10, 20)]

# ------------------------------------------------------------------------------------------------------ airfield
def airside(W):
    AP = (-330, -205, 300, -46.4)
    with W.z('ext:near'):
        flat(W, 'concrete_apron', -140, -140, 140, -46.4, 0, 1.0, 4)
        with W.at():      # head of stand road
            for z in (-48.4, -55.6): flat(W, 'mark_white', -140, z - .08, 140, z + .08, .0, 0, 4)
            for x in np.arange(-138, 140, 6): flat(W, 'mark_white', x, -52.06, x + 3, -51.94)
        for gt in GATES:
            x, wide = gt['x'], gt['wide']; hw = 32 if wide else 18.5; zt = -132 if wide else -104
            flat(W, 'mark_yellow', x - .075, -165, x + .075, -58, .0)
            for t in ((-60.4, 'mark_yellow'), (-62.2, 'mark_yellow')): flat(W, t[1], x - 1.2, t[0] - .1, x + 1.2, t[0] + .1)
            for s in (-1, 1): flat(W, 'mark_red', x + s * hw - .1, zt, x + s * hw + .1, -57.4); 
            flat(W, 'mark_red', x - hw, -57.5, x + hw, -57.3); word(W, 'mark_yellow', gt['id'], x + 4, -66 - 0, 3.0, math.pi)
            for s in (-1, 1): flat(W, 'mark_white', x + s * (hw - 5) - .06, zt + 14, x + s * (hw - 5) + .06, -60)
            flat(W, 'mark_white', x - hw + 5, -60.1, x - 6, -59.9); flat(W, 'decal_stain', x - 4, -90, x + 4, -70)
            # stand number board and docking guidance on the facade
            W.rbox('metal_black', x - 1.0, 7.4, -47.6, x + 1.0, 9.6, -47.3, .03); W.sign('standid', (x + .9, 7.5, -47.61), (-1.8, 0, 0), (0, 2.0, 0), t=gt['id']); W.rod('metal_black', (x, 8.5, -47.3), (x, 8.5, -46), .06, 8)
            bridge_root(W, gt)
        fl = []
        for x in (-116, -52, -8, 30, 72, 116): W.put('flood', x, 0, -57.0 if abs(x) < 115 else -52, math.pi); fl.append([x, 24, -57.0]); W.area(x, 24, -58.5, 5, 1.2, 9000, (1, .93, .82), dir=(0, -.75, -.66)); W.collide(x - .6, 0, -57.6, x + .6, 6, -56.4)
        for x in np.arange(-130, 131, 26): W.rbox('concrete', x - .9, 0, -47.6, x + .9, .8, -47.2, .04) if False else None
        W.meta['floods'] = fl
    with W.z('ext:air'):
        flat(W, 'concrete_apron', -330, -205, 300, -140, 0, 0, 5); flat(W, 'concrete_apron', -330, -140, -140, -46.4, 0, 0, 2); flat(W, 'concrete_apron', 140, -140, 300, -46.4, 0, 0, 2); flat(W, 'concrete_apron', -330, -46.4, -112, 20, 0, 0, 2); flat(W, 'concrete_apron', 112, -46.4, 300, 20, 0, 0, 2)
        ribbon(W, 'mark_yellow', [(-320, LANE), (290, LANE)], .3)
        # remote stands east and west of the pier
        for x in (-160, -200, 160, 200, 240): flat(W, 'mark_yellow', x - .075, -165, x + .075, -62); flat(W, 'mark_red', x - 19, -104, x - 18.8, -58); flat(W, 'mark_red', x + 18.8, -104, x + 19, -58)
        # taxiways
        flat(W, 'asphalt', -1310, TWA - 13, 1310, TWA + 13, 0, 0, 20); flat(W, 'asphalt', -1260, TWB - 12, 1260, TWB + 12, 0, 0, 16); flat(W, 'asphalt', -900, TWC - 13, 900, TWC + 13, 0, 0, 12)
        for x in LINKS: flat(W, 'asphalt', x - 14, TWA + 12, x + 14, -204); flat(W, 'asphalt', x - 40, -222, x + 40, -204.5)
        for x in CONN: flat(W, 'asphalt', x - 14, RWY[0]['z'] - 20, x + 14, TWA); flat(W, 'asphalt', x - 14, RWY[1]['z'] - 20, x + 14, RWY[0]['z'])
        for x in (-400, 400): flat(W, 'asphalt', x - 14, TWC, x + 14, RWY[1]['z'])
        for z in (TWA, TWB, TWC):
            L = 1300 if z == TWA else 1240 if z == TWB else 890; ribbon(W, 'mark_yellow', np.stack([np.linspace(-L, L, 14), np.full(14, z)], 1), .3); [ribbon(W, 'mark_yellow', np.stack([np.linspace(-L, L, 14), np.full(14, z + s * 11.4)], 1), .15) for s in (-1, 1)]
        for lx in LINKS:
            for s in (-1, 1): ribbon(W, 'mark_yellow', curve(lx + s * 60, TWA, lx, LANE, 34), .3); ribbon(W, 'mark_yellow', curve(lx, TWA, lx + s * 60, LANE, 34, first='z'), .3)
        for cx in CONN:
            for s in (-1, 1):
                if abs(cx + s * 60) < 1300: ribbon(W, 'mark_yellow', curve(cx + s * 60, TWA, cx, RWY[0]['z'], 40), .3); ribbon(W, 'mark_yellow', curve(cx, TWA, cx + s * 60, RWY[0]['z'], 45, first='z'), .3)
            for z in (RWY[0]['z'] + 62, RWY[1]['z'] + 58, RWY[0]['z'] - 58):       # holding positions
                for q in range(2): flat(W, 'mark_yellow', cx - 13, z + q * .6, cx + 13, z + q * .6 + .3)
                for q in range(2): [flat(W, 'mark_yellow', cx - 13 + i * 1.8, z - .6 - q * .6, cx - 12.1 + i * 1.8, z - .3 - q * .6) for i in range(15)]
            W.put('twsign', cx + 19, 0, RWY[0]['z'] + 62, 0); W.put('twsign', cx - 19, 0, TWA - 20, math.pi / 2)
        for r in RWY: runway(W, r)
        for x in np.arange(-1290, 1291, 60):
            for s in (-1, 1): W.put('lt_blue', x, 0, TWA + s * 13.6, solid=False) if not any(abs(x - c) < 16 for c in (*LINKS, *CONN)) else None
        for x in np.arange(-1230, 1231, 90): W.put('lt_blue', x, 0, TWB + 12.8, solid=False); W.put('lt_blue', x, 0, TWB - 12.8, solid=False)
        # wind sock, radar, ILS
        W.rod('paint_orange', (330, 0, -300), (330, 6, -300), .08, 8); W.lathe('paint_orange', [(.0, 0)], 8) if False else None
        with W.at(330, 5.8, -300, .6, 0, 1.45): W.lathe('paint_orange', [(.45, 0), (.36, 1.2), (.3, 2.2), (.2, 3.6)], 14)
        with W.at(-420, 0, -320): W.rbox('metal_white', -3, 0, -3, 3, 3, 3, .05); W.cyl('steel', 0, 3, 0, .6, 12, 12); W.sphere('metal_white', 0, 16, 0, 4.4, 28, 18)

def runway(W, r):
    z, x0, x1, w = r['z'], r['x0'], r['x1'], r['w']; h = w / 2; y = 0
    flat(W, 'asphalt_runway', x0 - 60, z - h - 7, x1 + 60, z + h + 7, 0, 0, 24)
    for s in (-1, 1): ribbon(W, 'mark_white', np.stack([np.linspace(x0, x1, 20), np.full(20, z + s * (h - 1))], 1), .9)
    for x in np.arange(x0 + 95, x1 - 95, 50): flat(W, 'mark_white', x, z - .45, x + 30, z + .45)
    for s, n in ((1, r['n'][0]), (-1, r['n'][1])):
        e = x0 if s > 0 else x1; X = lambda d: e + s * d; q = lambda a, b, za, zb: flat(W, 'mark_white', min(X(a), X(b)), z + za, max(X(a), X(b)), z + zb)
        for i in range(8):
            for k in (-1, 1): c = k * (3.4 + i * 3.1); q(6, 42, c - .9, c + .9)
        word(W, 'mark_white', n[:2], X(58), z, 13, math.pi / 2 if s > 0 else -math.pi / 2) if False else [glyph(W, 'mark_white', ch, X(60), z + o * s, 12, -s * math.pi / 2) for ch, o in zip(n[:2], (-5, 5))]; glyph(W, 'mark_white', n[2], X(80), z, 11, -s * math.pi / 2)
        for k in (-1, 1): q(300, 350, k * 11 - 4, k * 11 + 4); [q(d, d + 22, k * (9 + 3 * i) - .9, k * (9 + 3 * i) + .9) for d, m in ((150, 3), (450, 2), (600, 2), (750, 1)) for i in range(m)]
        flat(W, 'decal_rubber', min(X(180), X(760)), z - 9, max(X(180), X(760)), z - 2.4); flat(W, 'decal_rubber', min(X(180), X(760)), z + 2.4, max(X(180), X(760)), z + 9)
        for i in range(9): W.put('lt_green', X(-2), 0, z - h + 2 + i * (w - 4) / 8, solid=False)
        for i in range(9): W.put('lt_red', X(-4), 0, z - h + 2 + i * (w - 4) / 8, solid=False)
        for d in range(30, 700, 30): [W.put('lt_white', X(-d), 0, z + o, solid=False) for o in ((0,) if d % 90 else (-9, -6, -3, 0, 3, 6, 9))]
        for i in range(4): W.put('lt_red' if i > 1 else 'lt_white', X(320), 0, z + s * (h + 12 + i * 5), solid=False, s=2)
    for x in np.arange(x0, x1 + 1, 60): W.put('lt_white', x, 0, z - h - 1, solid=False); W.put('lt_white', x, 0, z + h + 1, solid=False)

def bridge_root(W, gt):
    """Fixed walkway from the gate door down to the rotunda; the telescopic part is animated at runtime."""
    bx = gt['bx']; w = 1.55; z0, z1 = -46.2, -53.0; y0, y1 = L2, L2 - .6; H = 2.8; zr = -55.0
    for s in (-1, 1):
        a = (bx + s * w, y0, z0); 
        P = [(bx + s * w, y0 - .2, z0), (bx + s * w, y1 - .2, z1), (bx + s * w, y1 + H, z1), (bx + s * w, y0 + H, z0)]; W.poly('cladding', P, (s, 0, 0))
        i = w - .1; W.poly('glass', [(bx + s * i, y0 + .9, z0), (bx + s * i, y1 + .9, z1), (bx + s * i, y1 + 2.3, z1), (bx + s * i, y0 + 2.3, z0)], (-s, 0, 0)) if False else None
        W.poly('panel_white', [(bx + s * i, y0, z0), (bx + s * i, y1, z1), (bx + s * i, y1 + H - .1, z1), (bx + s * i, y0 + H - .1, z0)], (-s, 0, 0)); W.rod('steel', (bx + s * (i - .06), y0 + .95, z0), (bx + s * (i - .06), y1 + .95, z1), .025, 8); W.collide(bx + s * w - .1, y1 - .3, z1, bx + s * w + .1, y0 + 2.6, z0)
    W.poly('rubber_floor', [(bx - w, y0 + .004, z0), (bx + w, y0 + .004, z0), (bx + w, y1 + .004, z1), (bx - w, y1 + .004, z1)], (0, 1, 0)); W.poly('panel_white', [(bx - w, y0 + H - .1, z0), (bx + w, y0 + H - .1, z0), (bx + w, y1 + H - .1, z1), (bx - w, y1 + H - .1, z1)], (0, -1, 0)); W.poly('roof_flat', [(bx - w, y0 + H, z0), (bx + w, y0 + H, z0), (bx + w, y1 + H, z1), (bx - w, y1 + H, z1)], (0, 1, 0)); W.poly('cladding_dark', [(bx - w, y0 - .2, z0), (bx + w, y0 - .2, z0), (bx + w, y1 - .2, z1), (bx - w, y1 - .2, z1)], (0, -1, 0))
    for z in (-48, -51): yy = L2 + H - .11 - .6 * (z0 - z) / (z0 - z1); W.quad('emit_white', (bx - .12, yy, z - .6), (.24, 0, 0), (0, 0, 1.2)); W.area(bx, yy - .03, z, .3, 1.2, 45, (1, .95, .88))
    # rotunda drum: open towards the walkway (+z) and the tunnel (-z side)
    r = 2.05; a0, a1 = math.radians(130), math.radians(50)
    for b0, b1 in ((math.radians(-58), math.radians(58)), (math.radians(122), math.radians(238))): pass
    seg = lambda t0, t1, rr, mat, flip: W.grid(mat, np.array([[(bx + rr * math.cos(t), y1 + yy, zr + rr * math.sin(t)) for yy in (0, H - .02)] for t in np.linspace(t0, t1, 14)]), flip=flip)
    for t0, t1 in ((math.radians(-28), math.radians(42)), (math.radians(138), math.radians(196))): seg(t0, t1, r, 'cladding', True); seg(t0, t1, r - .1, 'panel_white', False); [W.collide(bx + r * math.cos(t) - .15, y1, zr + r * math.sin(t) - .2, bx + r * math.cos(t) + .15, y1 + 2.5, zr + r * math.sin(t) + .2) for t in np.linspace(t0, t1, 7)]
    W.cyl('cladding_dark', bx, y1 - .35, zr, r + .1, y1 - .004, 40); W.cyl('rubber_floor', bx, y1 - .01, zr, r - .02, y1 + .003, 40); W.cyl('cladding', bx, y1 + H - .04, zr, r + .12, y1 + H + .2, 40); W.lathe('emit_white', [(0, 0)], 8) if False else None; W.quad('emit_white', (bx - .4, y1 + H - .05, zr - .4), (.8, 0, 0), (0, 0, .8)); W.area(bx, y1 + H - .08, zr, .8, .8, 50, (1, .95, .88))
    W.cyl('concrete', bx, 0, zr, .75, y1 - .3, 28); W.collide(bx - .7, 0, zr - .7, bx + .7, 4, zr + .7); W.rbox('paint_yellow', bx - .78, 0, zr - .78, bx + .78, 1.0, zr + .78, .05)
    W.meta.setdefault('ramps', []).append([[bx - w, y0, z0 + .4], [bx + w, y0, z0 + .4], [bx + w, y1, z1], [bx - w, y1, z1]]); W.meta.setdefault('rotunda', []).append([bx, y1, zr, r])
    # apron stair beside the rotunda
    with W.at(bx + 2.1, 0, zr + .4):
        n = 26; L = 5.4
        for k in range(n): t = k / n; W.rbox('steel_dark', .1 + t * L, (1 - t) * (y1 - .1) - .04, -.5, .1 + t * L + .3, (1 - t) * (y1 - .1), .5, .005)
        for s in (-1, 1): W.rod('paint_yellow', (.1, y1 + .9, s * .5), (L + .2, 1.0, s * .5), .025, 8); W.poly('steel_dark', [(.1, y1 - .35, s * .52), (L + .3, -.0, s * .52), (L + .3, .22, s * .52), (.1, y1 - .1, s * .52)], (0, 0, s)); [W.rod('paint_yellow', (.1 + L * t, (1 - t) * y1, s * .5), (.1 + L * t, (1 - t) * y1 + .95, s * .5), .018, 6) for t in np.linspace(0, 1, 7)]

# ------------------------------------------------------------------------------------------------------ landside
def landside(W):
    with W.z('ext:near'):
        # departures kerb and viaduct
        D = 110; flat(W, 'paving', -D, 44, D, 52, 6.0, 2.2, 6); W.walkable(-60, 44, 60, 52, 6.0); W.rbox('kerb', -D, 5.8, 51.85, D, 6.01, 52.1, .03); flat(W, 'asphalt', -D, 52, D, 66, 5.86, 1.6, 6)
        for z in (56.6, 61.2): [flat(W, 'mark_white', x, z - .07, x + 3, z + .07, 5.86) for x in np.arange(-D, D, 7)]
        for x in (-30, 0, 30): [flat(W, 'mark_white', x - 2.8 + i * 1.1, 52.2, x - 2.2 + i * 1.1, 65.6, 5.86) for i in range(6)]
        flat(W, 'mark_yellow', -D, 52.5, D, 52.62, 5.86, 0, 4)
        W.box('concrete', -D, 5.0, 44.3, D, 5.8, 66.4, faces='y', lm=1.5); W.box('concrete', -D, 5.0, 66.0, D, 6.0, 66.4, faces='Zz', lm=1.5); W.box('concrete', -D, 5.99, 66, D, 6.0, 66.4, faces='Y')
        W.balustrade(-D, 6.0, 66.2, D, 66.2, 1.0); 
        for s in (-1, 1): W.balustrade(s * 60.4, 6.0, 44.2, s * D, 44.2, 1.1)
        for s in (-1, 1): W.collide(s * D - .1, 5.9, 44, s * D + .1, 8, 66)      # keep the player on the deck
        for x in np.arange(-97.5, 98, 15):       # between the crossings
            for z in (55, 64.5): W.cyl('concrete', x, 0, z, .48, 5.0, 28); W.collide(x - .45, 0, z - .45, x + .45, 4.6, z + .45); (W.cyl('paint_yellow', x, 0, z, .505, .95, 28, bevel=.012), W.cyl('metal_black', x, .4, z, .509, .58, 28)) if z > 60 else None
        for x in np.arange(-105, 106, 15):
            W.quad('emit_white', (x + 6, 4.998, 48), (3, 0, 0), (0, 0, .25)); W.area(x + 7.5, 4.95, 48.1, 3, .3, 130, (1, .9, .78)); W.quad('emit_white', (x + 6, 4.998, 60), (3, 0, 0), (0, 0, .25)); W.area(x + 7.5, 4.95, 60.1, 3, .3, 130, (1, .9, .78))
        # arrivals forecourt below
        flat(W, 'paving', -112, 44, 112, 56.5, 0.0, 2.0, 6); W.walkable(-60, 44, 60, 56.5, 0.0); W.rbox('kerb', -112, -.1, 56.4, 112, .015, 56.65, .01); flat(W, 'asphalt', -112, 56.5, 112, 84, -.0, 1.2, 6); 
        for z in (61, 69.8, 76.4): [flat(W, 'mark_white', x, z - .07, x + 3, z + .07) for x in np.arange(-110, 110, 7)]
        for x in (-30, 0, 30): [flat(W, 'mark_white', x - 2.8 + i * 1.1, 56.8, x - 2.2 + i * 1.1, 83.8) for i in range(6)]
        for x in np.arange(-57, 58, 3.8):
            if all(abs(x - c) > 3.4 for c in (-30, 0, 30)): W.put('bollard', x, 6.0, 51.3); W.put('bollard', x, 0, 55.8)
        for x in (-48, -15, 15, 48): W.put('ph.bench.painted', x, 6.0, 47.6, math.pi); W.put('ph.planter.box-long', x + 5, 6.0, 48.4, 0, 1.2); W.put('trolley', x - 4, 6.0, 46.0, 0); W.put('trolley', x - 4.7, 6.0, 46.0, 0); W.put('bin3', x + 2, 6.0, 46.6, 0)
        for x in (-44, 44): W.put('shelter', x, 0, 54.0, 0); 
        W.put('ph.bench.painted', -12, 0, 47.2, math.pi); W.put('ph.bench.painted', 12, 0, 47.2, math.pi); [W.put('trolley', -20 - i * .32, 0, 47, 0) for i in range(5)]
        for x, t in ((-44, 'BUS'), (0, 'TAXI'), (44, 'BUS')): W.rod('steel', (x + 3.6, 0, 55.5), (x + 3.6, 3.2, 55.5), .05, 8); W.rbox('paint_navy', x + 3.1, 2.5, 55.46, x + 4.1, 3.3, 55.54, .02); [W.sign('stop', (x + 3.6 - .45 * f, 2.55, 55.5 + .045 * f), (.9 * f, 0, 0), (0, .7, 0), t=t) for f in (1, -1)]
    with W.z('ext:land'):
        for s in (-1, 1):      # viaduct ramps down to grade
            n = 24; xs = np.linspace(110, 240, n); ys = 5.86 * (1 - np.clip((xs - 110) / 130, 0, 1)) ** 1.0; ys = 5.86 * (.5 + .5 * np.cos(np.linspace(0, math.pi, n)))
            G = np.array([[(s * x, y + .0, z) for z in (52, 66)] for x, y in zip(xs, ys)]); W.grid('asphalt', G, uv=G[..., [0, 2]], flip=s > 0)
            for z in (51.8, 66): G = np.array([[(s * x, yy, z + .2 * t) for yy, t in ((max(0, y - .9) if y > 1 else 0, 0), (y + .9, 0), (y + .9, 1), (max(0, y - .9) if y > 1 else 0, 1))] for x, y in zip(xs, ys)]); W.grid('concrete', G, flip=s > 0, smooth=False)
            for x in (122, 140, 158): yy = float(np.interp(x, xs, ys)); [W.cyl('concrete', s * x, 0, z, .5, yy - .8, 16) for z in (54, 64)] if yy > 1.6 else None
            flat(W, 'asphalt', min(s * 240, s * 1500), 52, max(s * 240, s * 1500), 84, 0, 0, 8); flat(W, 'asphalt', min(s * 112, s * 240), 66.3, max(s * 112, s * 240), 84); flat(W, 'paving', min(s * 112, s * 240), 44, max(s * 112, s * 240), 51.7) if False else None
            for z in (59, 69.8, 76.4): [flat(W, 'mark_white', s * x if s > 0 else s * x - 3, z - .07, s * x + 3 if s > 0 else s * x, z + .07) for x in np.arange(244 if z == 59 else 114, 900, 9)]
            flat(W, 'mark_white', min(s * 240, s * 1500), 67.9, max(s * 240, s * 1500), 68.1, 0, 0, 4)
            for x in np.arange(130, 760, 34): W.put('lamp', s * x, 0, 85.6, math.pi)
        for x in np.arange(-98, 99, 28): W.put('lamp', x, 0, 85.6, math.pi); 
        # connector to the car park and garage
        garage(W, -58, 96, 58, 150); hotel(W, 128, 118); tower(W, -152, 12); hangar(W, -262, -20, 70); hangar(W, -262, -20 + 78, 62) if False else None; cargo(W)
        for x0, x1 in ((-9, 9),): flat(W, 'asphalt', x0, 84, x1, 96.2)
        # landscaped strip between road and garage
        for x in np.arange(-104, 105, 13):
            if abs(x) > 13: W.put('tree%d' % (int(abs(x)) % 3), x + R.uniform(-1.5, 1.5), -.04, 90 + R.uniform(-1.2, 1.2), R.uniform(0, 6.3), R.uniform(.72, 1.0))
        for x in np.arange(-100, 101, 5):
            if abs(x) > 12: W.put('hedge', x, -.06, 86.9, 0)
        for i in range(5): W.rod('steel', (-20 + i * 3.2 + (0 if i < 0 else 0), 0, 88.4), (-20 + i * 3.2, 11, 88.4), .06, 8) if False else None
        # trees along the approach, clumps beyond
        for s in (-1, 1):
            for x in np.arange(150, 900, 17):
                if s > 0 and 95 < x < 165: continue
                W.put('tree%d' % R.integers(3), s * x + R.uniform(-3, 3), -.05, 92 + R.uniform(-2, 6), R.uniform(0, 6.3), R.uniform(.7, 1.1), solid=False); W.put('tree%d%s' % (R.integers(3), '_far' if x > 260 else ''), s * x + R.uniform(-3, 3), -.05, 44 + R.uniform(-8, 2) if x > 320 else 104 + R.uniform(-2, 6), R.uniform(0, 6.3), R.uniform(.7, 1.1), solid=False)
        # airside / landside fence
        for s in (-1, 1):
            for x in np.arange(112, 600, 3): W.put('fence', s * x if s > 0 else s * x - 3, 0, 34, 0, solid=False)
            W.collide(min(s * 60, s * 600), 0, 33.9, max(s * 60, s * 600), 3, 34.1); flat(W, 'paving', min(s * 60.5, s * 112), -25, max(s * 60.5, s * 112), 44); 
            for x in np.arange(66, 112, 3): W.put('fence', s * x if s > 0 else s * x - 3, 0, 34, 0, solid=False)

def car_rows(W, y, xs, zs, p=.8):
    for x in xs:
        for z, ry in zs:
            if R.random() < p: W.meta.setdefault('parked', []).append([round(float(x + R.uniform(-.12, .12)), 2), round(float(y), 2), round(float(z + R.uniform(-.25, .25)), 2), round(ry + R.choice([0, math.pi]), 3)])

def garage(W, x0, z0, x1, z1):
    F = 3.1; n = 5
    for k in range(n + 1):
        y = k * F
        if k: W.rbox('concrete', x0, y - .35, z0, x1, y, z1, .03)
        else: flat(W, 'floor_garage', x0, z0, x1, z1, .0)
        if k:
            for a in ((x0, z0, x1, z0 + .2), (x0, z1 - .2, x1, z1), (x0, z0, x0 + .2, z1), (x1 - .2, z0, x1, z1)): W.rbox('concrete', a[0], y, a[1], a[2], y + .95, a[3], .02)
        if k < n:
            for zc in (z0 + 14, z0 + 27, z0 + 40):
                for x in np.arange(x0 + 8, x1, 14): W.rbox('concrete', x - .3, y, zc - .3, x + .3, y + F - .3, zc + .3, .02); W.quad('emit_cool', (x + 5, y + F - .36, zc - .1), (2, 0, 0), (0, 0, .2)); W.collide(x - .3, y, zc - .3, x + .3, y + 3, zc + .3) if k == 0 else None
        rows = [(z0 + 3.4, 0), (z0 + 16.6 - 2.6, 0), (z0 + 24, 0), (z0 + 30, 0), (z0 + 38, 0), (z1 - 3.4, 0)]
        car_rows(W, y, np.arange(x0 + 4, x1 - 3, 2.8), rows, .86 if k < 2 else .7 if k < 4 else .45)
        if k == 0: [flat(W, 'mark_white', x - .05, z - 2.5, x + .05, z + 2.5) for z, _ in rows for x in np.arange(x0 + 2.6, x1 - 2, 2.8)]
    # facade fins and stair cores
    for x in np.arange(x0 + .4, x1, .9):
        if abs(x) > 8: W.box('metal_white' if int(x * 3) % 4 else 'wood_slat', x - .04, 1.2 if abs(x) < 9 else .3, z0 - .28, x + .04, n * F + .9, z0 - .06, faces='xXzZ')
    for sx in (x0 - 4, x1): W.rbox('stone_wall', sx, 0, z0 + 20, sx + 4, n * F + 4, z0 + 30, .04); W.box('glass_dark', sx + .5, 1, z0 + 19.94, sx + 3.5, n * F + 3, z0 + 19.98, faces='z')
    W.rbox('paint_navy', -8, 3.2, z0 - .5, 8, 4.4, z0 - .2, .03); W.sign('parking', (7.8, 3.3, z0 - .51), (-15.6, 0, 0), (0, 1.0, 0), t='P1'); W.collide(x0, 0, z0 - .2, -9, 3, z0 + .2); W.collide(9, 0, z0 - .2, x1, 3, z0 + .2)

def hotel(W, x, z):
    fl = 13; h = 3.4; w, d = 38, 17
    with W.at(x, 0, z, -.12):
        W.rbox('stone_wall', -w / 2 - 6, 0, -d / 2 - 5, w / 2 + 6, 5.4, d / 2 + 5, .05); W.box('glass_dark', -w / 2 - 5, .3, -d / 2 - 5.04, w / 2 + 5, 4.4, -d / 2 - 5.02, faces='z'); W.rbox('metal_white', -8, 4.2, -d / 2 - 10, 8, 4.6, -d / 2 - 4, .04)
        W.box('tower_glass', -w / 2, 5.4, -d / 2, w / 2, 5.4 + fl * h, d / 2, faces='xXzZ'); W.rbox('metal_white', -w / 2 - .4, 5.4 + fl * h, -d / 2 - .4, w / 2 + .4, 7 + fl * h, d / 2 + .4, .05)
        for k in range(fl + 1): W.rbox('metal_white', -w / 2 - .25, 5.3 + k * h, -d / 2 - .25, w / 2 + .25, 5.7 + k * h, d / 2 + .25, .03)
        for q in np.arange(-w / 2, w / 2 + .1, w / 10): [W.box('metal_white', q - .12, 5.4, s * (d / 2 + .1) - .16, q + .12, 5.4 + fl * h, s * (d / 2 + .1) + .16, faces='xXzZ') for s in (-1, 1)]
        W.sign('hotel', (8, 5.8 + fl * h - 0, -d / 2 - .45), (-16, 0, 0), (0, 1.1, 0), t='HOTEL SOLENNE'); W.collide(-w / 2 - 6, 0, -d / 2 - 5, w / 2 + 6, 5, d / 2 + 5)

def tower(W, x, z):
    with W.at(x, 0, z):
        prof = [(5.2, 0), (5.2, .5), (3.6, 4), (3.1, 20), (3.2, 38), (4.6, 43), (6.2, 45.5), (6.2, 46.2)]; W.lathe('concrete_plain', prof, 40)
        for k in range(20): a = k * math.pi / 10; W.tube('metal_white', [((r + .03) * math.cos(a), h, (r + .03) * math.sin(a)) for r, h in prof[2:7]], [.10] * 5, 6)
        W.cyl('metal_white', 0, 46.2, 0, 7.4, 47, 40, bevel=.1); W.lathe('glass_dark', [(6.0, 47.0), (7.3, 51.2)], 12, crease=5); W.lathe('metal_white', [(0, 51.2), (7.9, 51.2), (7.9, 51.9), (6.2, 52.8), (0, 53)], 40)
        for k in range(12): a = k * math.pi / 6; W.rod('metal_white', (6.02 * math.cos(a), 47, 6.02 * math.sin(a)), (7.32 * math.cos(a), 51.2, 7.32 * math.sin(a)), .09, 6)
        W.cyl('metal_black', 0, 47, 0, 5.2, 48, 30); W.lathe('emit_soft', [(0, 51.1), (3, 51.1)], 20); W.cyl('steel', 0, 53, 0, .14, 63, 8, r1=.05); W.sphere('emit_red', 0, 63.1, 0, .22, 10, 8); W.cyl('steel', 2.6, 53, 0, .08, 57, 8); W.sphere('metal_white', -2.4, 54, .8, 1.2, 18, 12)
        for a in np.arange(0, 6.28, .26): W.rod('steel', (7.3 * math.cos(a), 47, 7.3 * math.sin(a)), (7.3 * math.cos(a), 48.1, 7.3 * math.sin(a)), .02, 4) if False else None
        W.rbox('cladding', -9, 0, -7, 9, 5, 7, .05); W.box('glass_dark', -8.6, 1.2, -7.04, 8.6, 3.6, -7.02, faces='z'); W.collide(-9, 0, -7, 9, 5, 7)

def hangar(W, x, z, w):
    d = 62; H = 17; hw = w / 2
    with W.at(x, 0, z):
        P = [(math.cos(t) * hw, 9 + math.sin(t) * (H - 9)) for t in np.linspace(0, math.pi, 30)]; G = np.array([[(a, b, zz) for zz in (-d / 2, d / 2)] for a, b in P]); W.grid('roof_metal', G, uv=G[..., [2, 0]]); W.grid('cladding_dark', G * [1, .985, 1], uv=G[..., [2, 0]], flip=True)
        for s in (-1, 1): W.box('cladding', s * hw - .15, 0, -d / 2, s * hw + .15, 9, d / 2); W.collide(s * hw - .3, 0, -d / 2, s * hw + .3, 6, d / 2)
        for zz, n in ((d / 2, 1), (-d / 2, -1)):
            if n > 0: W.poly('cladding', [(-hw, 0, zz), (hw, 0, zz)] + [(a, b, zz) for a, b in P], (0, 0, 1)); W.poly('cladding', [(-hw, 0, zz - .1), (hw, 0, zz - .1)] + [(a, b, zz - .1) for a, b in P], (0, 0, -1)); W.collide(-hw, 0, zz - .2, hw, 6, zz + .2)
            else: W.poly('cladding', [(-hw, 11.5, zz), (hw, 11.5, zz)] + [(a, b, zz) for a, b in P if b > 11.5], (0, 0, -1)); [W.rbox('metal_white', a, 0, zz - .3 - i % 2 * .3, a + 9, 11.4, zz - .05 - i % 2 * .3, .03) for i, a in enumerate((-hw, -hw + 2, hw - 11, hw - 9))]
        flat(W, 'floor_garage', -hw, -d / 2, hw, d / 2, .01); [W.quad('emit_cool', (a, 9.5, zz), (.3, 0, 0), (0, 0, 6)) for a in (-22, -8, 8, 22) for zz in (-22, -6, 10)]; W.sign('hangar', (hw * .55, 12.2, -d / 2 - .05), (-hw * 1.1, 0, 0), (0, 2.4, 0), t='AURELIA TECHNICS'); W.rbox('paint_yellow', -20, 0, 20, -14, 3.4, 23, .04, col=True); [W.rbox('paint_red', 12 + i * 3, 0, 26, 13.8 + i * 3, 1.1, 27, .03, col=True) for i in range(4)]
def cargo(W):
    for x, w in ((200, 72), (284, 60)):
        with W.at(x, 0, 2): W.box('cladding', -w / 2, 0, -14, w / 2, 11, 14, faces='xXzZ'); W.rbox('roof_metal', -w / 2 - .5, 11, -14.6, w / 2 + .5, 11.6, 14.6, .05); [W.rbox('metal_white', a, 0, -14.12, a + 4.4, 4.6, -14, .02) for a in np.arange(-w / 2 + 3, w / 2 - 5, 7.4)]; W.box('paint_navy', -w / 2, 7.4, -14.03, w / 2, 9.4, -14.01, faces='z'); W.collide(-w / 2, 0, -14, w / 2, 6, 14)
    # north side: second terminal pier and cargo village as a backdrop
    for x, w, h in ((-420, 260, 16), (-60, 340, 19), (330, 230, 15)):
        with W.at(x, 0, -905): W.box('tower_glass', -w / 2, 5, 0, w / 2, h, 34, faces='xXzZ'); W.box('cladding', -w / 2, 0, 0, w / 2, 5, 34, faces='xXzZ'); W.rbox('roof_metal', -w / 2 - 3, h, -3, w / 2 + 3, h + 1.4, 40, .1)
    flat(W, 'concrete_apron', -620, -870, 520, TWC - 12, 0, 0, 5)

def terrain(W):
    """Grass field that rises into hills beyond the perimeter, plus a town on the southern horizon."""
    n2 = lambda x, z: (np.sin(x * .0011 + 1.3) * np.cos(z * .0013 - .4) + .5 * np.sin(x * .0027 - z * .0021 + 2) + .28 * np.sin(x * .0061 + z * .0047) + .14 * np.sin(x * .013 - z * .011))
    def H(x, z):
        d = np.maximum(np.maximum(np.abs(x) - 1900, -z - 1250), z - 700); t = np.clip(d / 3600, 0, 1); return -.06 + t * t * (3 - 2 * t) * 300 * (.55 + .45 * n2(x, z)).clip(.04, 2) + np.clip(d / 300, 0, 1) * 2.0 * n2(x * 5, z * 5)
    rr = np.concatenate([[0, 200, 420, 700, 1000, 1300, 1600], np.linspace(1850, 8400, 30)]); A = np.linspace(0, 2 * math.pi, 121)
    P = np.zeros((len(A), len(rr), 3)); P[..., 0] = np.cos(A)[:, None] * rr * 1.0; P[..., 2] = np.sin(A)[:, None] * rr - 250; P[..., 1] = H(P[..., 0], P[..., 2])
    with W.z('ext:far'): W.grid('grass', P, uv=P[..., [0, 2]], flip=False, closed_u=False)
    with W.z('ext:city'):
        for i in range(210):
            cx, cz = (-900, 1500) if i % 3 else (1100, 1750); q = R.normal(size=2); x, z = cx + q[0] * 430, cz + abs(q[1]) * 330; core = math.exp(-(q[0] ** 2 + q[1] ** 2) * .55); h = R.uniform(9, 22) + core * R.uniform(20, 135) * (i % 4 == 0 or core > .7); w, d = R.uniform(16, 40), R.uniform(16, 34); y = float(H(np.array(x), np.array(z))) - 1
            with W.at(x, y, z, R.uniform(-.2, .2)): W.box('city' if i % 2 else 'city_b', -w / 2, 0, -d / 2, w / 2, h, d / 2, faces='xXzZY')
    with W.z('ext:trees'):
        k = 0
        while k < 620:
            x, z = R.uniform(-2600, 2600), R.uniform(-1500, 1500)
            if (abs(x) < 1500 and -1080 < z < 150) or (abs(x) < 240 and z > 0 and z < 260): continue
            n = R.integers(2, 6)
            for _ in range(n): xx, zz = x + R.normal() * 14, z + R.normal() * 14; W.put('tree%d_far' % R.integers(3), xx, float(H(np.array(xx), np.array(zz))) - .2, zz, R.uniform(0, 6.3), R.uniform(.9, 1.8), solid=False)
            k += n
        for x in np.arange(-1500, 1500, 11): W.put('tree%d_far' % R.integers(3), x + R.uniform(-4, 4), 0, -1090 + R.uniform(-9, 9), R.uniform(0, 6), R.uniform(1.1, 1.9), solid=False)

def build(W):
    protos(W); shell(W); airside(W); landside(W); terrain(W)
    W.meta['stands'] = [dict(id=g['id'], x=g['x'], bx=g['bx'], wide=g['wide'], nose=-58.0) for g in GATES]; W.meta['field'] = dict(rwy=[{k: v for k, v in r.items()} for r in RWY], twa=TWA, lane=LANE, twb=TWB, twc=TWC, links=LINKS, conn=CONN)
