"""Interiors of the cafe, restaurant, fashion, watch and book shops: fittings (fit) and layouts (shop_*).
Layouts work in local space: floor at y = 0, open front at z = -26, rear wall at z = -14."""
import math, random
import numpy as np
from props import shelf_goods, screen
from terminal import L2, WARM, NEUT, glassfront, cafe_table, downlights
SOFT = (1, .87, .71); CLEAR = (1, .94, .86)
KRAFT = [(.35, .22, .11), (.7, .65, .55), (.04, .06, .045), (.13, .05, .025), (.02, .02, .025), (.25, .28, .2)]
SPINE = [(.18, .035, .035), (.025, .055, .11), (.3, .2, .07), (.6, .56, .48), (.04, .09, .07), (.025, .025, .03), (.22, .1, .045), (.07, .04, .075), (.32, .32, .34), (.08, .12, .14), (.42, .38, .29), (.13, .025, .05)]

def ribbon(g, mat, A, B, want):
    """Strip between two point rows, facing the side that want(point) points to."""
    A, B = np.asarray(A, float), np.asarray(B, float); k = len(A) // 2; n = np.cross(A[k] - A[k - 1], B[k] - A[k]); G = np.stack([A, B]); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]; w = np.linalg.norm(B[k] - A[k])
    # grid normal = d/du x d/dv, u from A to B and v along the row
    g.grid(mat, G, uv=np.stack([np.stack([u, 0 * u], 1), np.stack([u, 0 * u + w], 1)]), smooth=False, flip=np.dot(-n, want(A[k])) < 0)

def books(g, r, x0, x1, y, z, depth, hmax):
    """A row of books: runs of one series, single spines and now and then a cover facing out."""
    x = x0 + .01; back = z - depth / 2
    while x < x1 - .03:
        if r.random() < .09 and x + .17 < x1:
            w, h = r.uniform(.12, .16), min(hmax, r.uniform(.19, .24)); c, c2 = r.choice(SPINE), r.choice(SPINE)
            with g.at(x + w / 2, y, back + depth * .72, 0, -.14):
                with g.tint(c): g.box('vc', -w / 2, 0, -.02, w / 2, h, 0, faces='xXYZ')
                with g.tint(c2): g.quad('vc', (-w * .36, h * .3, .001), (w * .72, 0, 0), (0, h * .42, 0))
                with g.tint((.88, .85, .78)): g.quad('vc', (-w * .3, h * .82, .001), (w * .6, 0, 0), (0, h * .06, 0))
            x += w + .02; continue
        n = r.choice((1, 1, 1, 2, 3, 5)); c = r.choice(SPINE); lab = r.choice(((.85, .82, .74), (.72, .56, .25), (.75, .75, .76))); w = r.uniform(.014, .042); h = min(hmax, r.uniform(.165, .25)); d = r.uniform(.12, .17); band = r.random()
        for _ in range(n):
            if x + w > x1: break
            f = back + min(d + .03, depth * .95)
            with g.tint(c): g.box('vc', x, y, f - d, x + w - .0012, y + h, f, faces='xXYZ')
            if w > .02 or n > 1:
                with g.tint(lab): g.quad('vc', (x + w * .18, y + h * (.55 if band < .6 else .2), f + .0008), (w * .62, 0, 0), (0, h * (.22 if band < .6 else .1), 0))
            x += w
        if r.random() < .06: x += r.uniform(.03, .09)

def arch(wi, h, n=30):
    """Outline of a round-headed opening, half width wi, from the left foot over the top to the right foot."""
    return [(-wi, 0)] + [(-wi * math.cos(t), h - wi + wi * math.sin(t)) for t in np.linspace(0, math.pi, n)] + [(wi, 0)]

def bag(g, x, y, z, s, mat, ry=0, form=0):
    with g.at(x, y, z, ry, s=s):
        if form == 0: g.extrude(mat, [(-.07, 0), (.07, 0), (.045, .2), (.03, .23), (-.03, .23), (-.045, .2)], -.15, .15, crease=40); H = .23; w = .08
        elif form == 1: g.rbox(mat, -.13, 0, -.05, .13, .17, .05, .03); g.rbox(mat, -.132, .07, .035, .132, .175, .056, .015); H = .17; w = .1
        else: g.lathe(mat, [(0, 0), (.12, 0), (.14, .05), (.13, .17), (.09, .2), (0, .2)], 20); H = .19; w = .09
        for q in ((-.025, .025) if form == 0 else (0,)): g.tube(mat, [(w * math.cos(t), H + .12 * math.sin(t), q) for t in np.linspace(0, math.pi, 10)] if form else [(q, H + .13 * math.sin(t), w * math.cos(t)) for t in np.linspace(0, math.pi, 10)], .006, 6)
        if form == 1: g.rbox('gold', -.02, .06, .055, .02, .09, .061, .003)
        if form == 0: g.rbox('gold', .05, .14, -.02, .058, .17, .02, .003)

def pot(g, x, z, r, h, mat='steel'):
    g.lathe(mat, [(0, 0), (r * .95, 0), (r, .01), (r, h), (r * 1.04, h + .004), (r * .96, h + .002), (r * .94, h * .5), (0, h * .5)], 22)

def fit(W):
    baggage_fit(W)
    # ------------------------------------------------------------------------------------------------ cafe
    g = W.proto('banquette'); g.rbox('wood_dark', -.8, 0, -.5, .8, .1, .06, .006); g.rbox('wood_oak', -.8, .1, -.56, .8, 1.12, -.5, .006)
    for s in (-.4, .4): g.rbox('fabric_green', s - .396, .1, -.5, s + .396, .46, .1, .045)
    for k in range(10): g.rbox('fabric_green', -.798 + k * .16, .44, -.5, -.642 + k * .16, 1.05, -.37, .034)
    g.collide(-.8, 0, -.56, .8, 1.1, .1)
    g = W.proto('table_sq'); g.rbox('wood_oak', -.34, .725, -.34, .34, .755, .34, .008); g.cyl('metal_black', 0, 0, 0, .21, .018, 24, bevel=.005); g.cyl('metal_black', 0, .018, 0, .028, .725, 12); g.collide(-.34, 0, -.34, .34, .76, .34)
    g = W.proto('hightable'); g.rbox('wood_panel', -1.3, 1.0, -.38, 1.3, 1.055, .38, .012); g.rod('metal_black', (-1.05, .22, 0), (1.05, .22, 0), .014, 8)
    for s in (-1, 1): g.rbox('metal_black', s * 1.05 - .025, 0, -.3, s * 1.05 + .025, 1.0, -.25, .004); g.rbox('metal_black', s * 1.05 - .025, 0, .25, s * 1.05 + .025, 1.0, .3, .004); g.rbox('metal_black', s * 1.05 - .025, .95, -.3, s * 1.05 + .025, 1.0, .3, .004); g.rbox('metal_black', s * 1.05 - .025, 0, -.3, s * 1.05 + .025, .03, .3, .004)
    g.collide(-1.3, 0, -.38, 1.3, 1.05, .38)
    def cupcup(g, x, y, z, c):
        g.cyl('gloss_white', x, y, z, .07, y + .012, 20, bevel=.004)
        with g.at(x, y + .012, z), g.tint(c): g.lathe('vc_gloss', [(0, 0), (.026, 0), (.036, .03), (.04, .058), (.036, .058), (.033, .045), (0, .045)], 18); g.tube('vc_gloss', [(.038 + .017 * math.sin(t), .032 + .017 * math.cos(t), 0) for t in np.linspace(.2, math.pi - .2, 8)], .0045, 6)
        with g.tint((.16, .08, .04)): g.cyl('vc', x, y + .012 + .04, z, .034, y + .012 + .0465, 16)
    g = W.proto('set_cafe'); cupcup(g, -.13, 0, .1, (.93, .92, .88)); g.cyl('gloss_white', .13, 0, -.06, .1, .014, 24, bevel=.005)
    with g.tint((.62, .36, .14)):       # croissant
        for k, t in enumerate(np.linspace(-1, 1, 7)): g.sphere('vc', .13 + .062 * t, .032, -.06 + .03 * t * t, .034 - .016 * abs(t), 10, 7, .8)
    g.rbox('metal_black', -.06, 0, -.2, .06, .012, -.15, .003); g.rbox('wood_oak', -.05, .012, -.18, .05, .15, -.172, .003)
    with g.tint((.95, .94, .9)): g.quad('vc', (-.042, .02, -.171), (.084, 0, 0), (0, .12, 0))
    g = W.proto('set_cafe2'); cupcup(g, .1, 0, .06, (.2, .3, .27))
    g.cyl('glass', -.12, 0, .08, .03, .13, 16, r1=.035)
    with g.tint((.9, .55, .15)): g.cyl('vc_gloss', -.12, .008, .08, .027, .1, 14, r1=.031)
    with g.at(-.02, 0, -.14): g.lathe('wood_oak', [(0, 0), (.045, 0), (.05, .02), (.04, .07), (0, .07)], 16); [g.rod('leaf_solid', (0, .06, 0), (.05 * math.cos(a), .15 + .02 * (a % 1), .05 * math.sin(a)), .004, 5) for a in np.arange(0, 6.2, .55)]; [g.sphere('leaf_solid', .055 * math.cos(a), .155 + .02 * (a % 1), .055 * math.sin(a), .017, 8, 6, .7) for a in np.arange(0, 6.2, .55)]
    g = W.proto('wall_cafe'); r = random.Random(41); g.rbox('wood_oak', -1.2, 0, 0, 1.2, .8, .42, .008); g.rbox('metal_black', -1.2, 0, .02, 1.2, .08, .4, .004)
    for k in range(4): g.rbox('wood_panel', -1.185 + k * .5975, .11, .42, -.605 + k * .5975, .78, .438, .004); g.rbox('metal_black', -.7 + k * .5975, .42, .438, -.685 + k * .5975, .54, .452, .003)
    for x in (-1.18, -.4, .4, 1.18): g.rbox('metal_black', x - .012, .8, .02, x + .012, 2.6, .05, .003); g.rbox('metal_black', x - .012, 2.57, .02, x + .012, 2.6, .34, .003)
    for lv in range(4):
        y = 1.2 + lv * .44; g.rbox('wood_oak', -1.2, y - .032, .03, 1.2, y, .32, .005); g.box('emit_warm', -1.15, y - .036, .05, 1.15, y - .0325, .07, faces='yZ')
    shelf_goods(g, r, -1.15, -.1, 1.2, .18, .2, .26, KRAFT, 'box'); shelf_goods(g, r, .45, 1.1, 1.64, .18, .2, .26, KRAFT, 'bottle'); books(g, r, -.35, .35, 2.08, .19, .2, .26)
    for k in range(5): cupcup(g, .02 + k * .2, .8, .22, r.choice([(.93, .92, .88), (.22, .32, .28), (.55, .3, .18)]))
    for k in range(4): cupcup(g, .5 + k * .19, 1.2, .18, (.93, .92, .88))
    for k in range(6): g.cyl('gloss_white', -1.0 + (k % 3) * .2, .8, .2, .085, .8 + .02 * (3 + k), 20)
    g.collide(-1.2, 0, 0, 1.2, 2.6, .45)
    # ------------------------------------------------------------------------------------------------ restaurant
    g = W.proto('winewall'); r = random.Random(7); g.rbox('wood_dark', -.84, 0, 0, .84, .5, .44, .008); g.rbox('wood_dark', -.84, .5, 0, -.78, 2.75, .4, .006); g.rbox('wood_dark', .78, .5, 0, .84, 2.75, .4, .006); g.rbox('wood_dark', -.84, 2.7, 0, .84, 2.85, .42, .008); g.rbox('metal_black', -.78, .5, .02, .78, 2.7, .04, .002)
    for s in (-1, 1): g.box('emit_warm', s * .775 - .004, .52, .3, s * .775 + .004, 2.68, .32, faces='xXZ')
    for i in range(13): g.rbox('gold', -.78, .52 + i * .168, .06, .78, .526 + i * .168, .36, .001)
    glass = [(.03, .09, .04), (.05, .05, .05), (.16, .1, .03), (.3, .33, .22)]; foil = [(.4, .04, .06), (.6, .46, .2), (.1, .1, .11), (.65, .65, .66), (.12, .2, .32)]
    for i in range(13):
        for k in range(14):
            if r.random() < .1: continue
            x, y = -.715 + k * .11, .526 + i * .168 + .041
            with g.at(x, y, .07, 0, math.pi / 2):      # lying, neck towards the room
                with g.tint(r.choice(glass)): g.lathe('vc_gloss', [(.0385, 0), (.0385, .19), (.03, .215), (.0145, .245), (.0145, .29)], 10)
                with g.tint(r.choice(foil)): g.lathe('vc_metal', [(.0165, .245), (.0165, .302), (0, .302)], 10)
    g.collide(-.84, 0, 0, .84, 2.8, .44)
    g = W.proto('kitchen'); r = random.Random(12); L = 3.6       # open kitchen line, 7.2 m
    for k in range(6):
        x = -L + k * 1.2; g.rbox('steel', x + .006, .1, 0, x + 1.194, .88, .68, .008); g.rbox('metal_black', x + .01, 0, .05, x + 1.19, .1, .62, .004)
        if k in (1, 2): g.rbox('gloss_black', x + .1, .24, .68, x + 1.1, .72, .69, .008); g.rbox('chrome', x + .12, .77, .7, x + 1.08, .79, .72, .008)
        else: g.rbox('chrome', x + .35, .74, .695, x + .85, .755, .71, .006); g.rbox('chrome', x + .35, .44, .695, x + .85, .455, .71, .006)
    g.rbox('steel', -L, .88, 0, L, .92, .7, .006); g.rbox('steel', -L, .92, 0, L, 1.3, .015, .002)
    for k in range(4):          # gas hob with pans
        x = -2.1 + k * .56
        for z in (.2, .5): g.cyl('metal_black', x, .92, z, .105, .945, 18); [g.rbox('metal_black', x + dx - .006 - .1 * (dx == 0), .945, z + dz - .006 - .1 * (dz == 0), x + dx + .006 + .1 * (dx == 0), .96, z + dz + .006 + .1 * (dz == 0), .001) for dx, dz in ((0, .05), (0, -.05), (.05, 0), (-.05, 0))]
        with g.at(x, .96, .2): pot(g, 0, 0, .12 + .02 * (k % 2), .1 + .05 * (k % 3), 'steel' if k % 2 else 'metal_black')
        if k % 2 == 0:
            with g.at(x, .96, .5): pot(g, 0, 0, .13, .045, 'metal_black'); g.rod('metal_black', (0, .035, .12), (.02, .06, .34), .01, 8)
    x0, x1 = -2.6, .1; H = [(1.98, .92), (2.14, .92), (2.55, .42), (3.2, .42)]; ribbon(g, 'steel', [(x0, *q) for q in H], [(x1, *q) for q in H], lambda q: np.array([0, .3, 1]))      # extractor hood
    for x, n in ((x0, -1), (x1, 1)): g.poly('steel', [(x, *q) for q in H + [(3.2, 0), (1.98, 0)]], (n, 0, 0))
    g.box('metal_black', x0 + .02, 2.0, .04, x1 - .02, 2.02, .88, faces='y'); g.box('emit_warm', x0 + .3, 1.99, .55, x1 - .3, 1.998, .65, faces='yzZ')
    for lv, y in enumerate((1.5, 1.86, 2.22)):         # crockery shelves
        g.rbox('steel', .5, y - .025, 0, L, y, .34, .004); g.box('emit_warm', .55, y - .029, .05, L - .05, y - .0255, .065, faces='yZ')
        for k in range(8):
            x = .72 + k * .37; t = r.random()
            if t < .5: h = r.randint(5, 14) * .012; g.cyl('gloss_white', x, y, .17, .12, y + h, 24, bevel=.004)
            elif t < .75: h = r.randint(3, 6); [g.cyl('gloss_white', x, y + j * .035, .17, .05, y + j * .035 + .05, 18, r1=.085) for j in range(h)]
            else:
                with g.at(x, y, .17): pot(g, 0, 0, .1, .14, 'steel')
    for k in range(9): g.rod('chrome', (-2.45 + k * .3, 1.62, .06), (-2.45 + k * .3, 1.44 - .06 * (k % 3), .06), .006, 6); g.sphere('chrome', -2.45 + k * .3, 1.42 - .06 * (k % 3), .06, .035, 10, 7, 1.3) if k % 2 else g.rbox('chrome', -2.48 + k * .3, 1.3 - .06 * (k % 3), .055, -2.42 + k * .3, 1.46 - .06 * (k % 3), .065, .003)
    g.rod('chrome', (-2.6, 1.62, .06), (.1, 1.62, .06), .008, 8)
    for k in range(3):      # chopping boards and trays
        g.rbox('wood_oak', .7 + k * 1.0, .92, .2, 1.1 + k * 1.0, .945, .5, .006)
        for j in range(5):
            with g.tint(r.choice([(.75, .12, .08), (.2, .45, .12), (.9, .6, .15), (.85, .8, .65)])): g.sphere('vc', .78 + k * 1.0 + j * .06, .965, .28 + .13 * (j % 2), .024, 10, 7)
    g.collide(-L, 0, 0, L, 2.4, .72)
    g = W.proto('set_rest'); r = random.Random(3)
    for s in (-1, 1):
        g.cyl('gloss_white', 0, 0, s * .22, .13, .012, 28, r1=.14); g.cyl('gloss_white', 0, .012, s * .22, .085, .016, 24)
        with g.tint((.5, .16, .14) if s < 0 else (.86, .84, .78)): g.rbox('vc', -.05, .016, s * .22 - .04, .05, .032, s * .22 + .04, .006)
        g.rbox('chrome', -.175, 0, s * .22 - .09, -.16, .004, s * .22 + .09, .001); g.rbox('chrome', .16, 0, s * .22 - .09, .175, .004, s * .22 + .09, .001)
        with g.at(.21, 0, s * .1): g.lathe('glass', [(.033, 0), (.004, .006), (.004, .085), (.03, .11), (.038, .15), (.032, .19)], 16)
    g.cyl('metal_black', 0, 0, 0, .035, .02, 16, bevel=.003); g.lathe('glass', [(.036, .02), (.036, .1)], 16)
    with g.tint((.95, .92, .85)): g.cyl('vc', 0, .02, 0, .022, .075, 12)
    g.lathe('emit_warm', [(0, .078), (.005, .086), (.003, .1), (0, .108)], 8)
    g = W.proto('heatlamp'); g.rod('metal_black', (0, .3, 0), (0, 1.0, 0), .006, 6); g.lathe('copper', [(.012, .33), (.03, .31), (.045, .25), (.13, .06), (.135, .0)], 28); g.lathe('emit_warm', [(.12, .03), (0, .035)], 20)
    # ------------------------------------------------------------------------------------------------ fashion and watches
    g = W.proto('niche'); D, T = .38, .055; I, O = arch(.62, 2.5), arch(.62 + T, 2.5 + T); at = lambda P, z: [(x, y, z) for x, y in P]; mid = np.array([0, 1.4, 0]); inw = lambda q: (mid - q) * (1, 1, 0); out = lambda q: (q - mid) * (1, 1, 0)
    ribbon(g, 'bronze', at(I, D), at(O, D), lambda q: (0, 0, 1)); ribbon(g, 'panel_white', at(I, .02), at(I, D), inw); ribbon(g, 'bronze', at(O, 0), at(O, D), out)
    g.poly('stone_wall', at(I, .02), (0, 0, 1)); J = arch(.60, 2.48); K = arch(.575, 2.455); ribbon(g, 'emit_warm', at(J, .028), at(K, .028), lambda q: (0, 0, 1))
    g.rbox('wood_dark', -.62, 0, .02, .62, .42, D - .01, .006); g.rbox('gold', -.62, .42, .02, .62, .428, D, .002)
    for y in (.98, 1.5): g.rbox('glass_rail', -.61, y - .016, .03, .61, y, D - .05, .003); [g.cyl('gold', s * .59, y - .03, .2, .012, y - .016, 10) for s in (-1, 1)]
    bag(g, -.28, .43, .2, 1.15, 'leather_tan', math.pi / 2); bag(g, .27, .43, .2, 1.2, 'leather_black', 0, 1); bag(g, 0, .98, .2, 1.1, 'leather_cream', math.pi / 2); bag(g, .33, .98, .2, .85, 'leather_tan', 0, 2); bag(g, -.33, .98, .2, .85, 'leather_black', 0, 1); bag(g, -.2, 1.5, .2, 1.0, 'leather_red', 0, 1); bag(g, .22, 1.5, .2, .95, 'leather_cream', 0, 2)
    g.collide(-.68, 0, 0, .68, 2.5, D)
    for name, coat, scarf, lap in (('form_a', (.06, .075, .12), (.62, .55, .44), 1), ('form_b', (.5, .4, .28), (.13, .13, .15), 1)):      # dressmaker's stands wearing coats
        g = W.proto(name); g.cyl('gold', 0, 0, 0, .16, .015, 28, bevel=.004); g.cyl('gold', 0, .015, 0, .014, .75, 10)
        ry = np.array([.70, .74, .9, 1.02, 1.12, 1.24, 1.36, 1.44, 1.49, 1.52]); rx = np.array([.225, .228, .205, .178, .165, .183, .2, .195, .15, .075]); th = np.linspace(0, 2 * math.pi, 41)
        with g.tint(coat):
            G = np.array([[(a * math.sin(t), y, a * (.62 if y < 1.4 else .62 + (y - 1.4) * 1.5) * math.cos(t) * (1 + .03 * math.cos(9 * t) * (1.0 - y if y < 1.0 else 0))) for t in th] for a, y in zip(rx, ry)]); g.grid('vc_cloth', G, uv=np.stack(np.meshgrid(np.linspace(0, 1, 41), ry), -1), closed_v=True, flip=True)
            for s in (-1, 1): g.tube('vc_cloth', [(s * .185, 1.45, 0), (s * .235, 1.32, .01), (s * .255, 1.12, .02), (s * .262, .93, .045)], .046, 12)
            g.rbox('vc_cloth', -.004, .72, .112, .03, 1.24, .128, .004)
        with g.tint(tuple(min(1, q * 1.5 + .02) for q in coat)):
            for s in (-1, 1): g.poly('vc_cloth', [(s * .015, 1.2, .121), (s * .1, 1.42, .112), (s * .055, 1.5, .09)], (0, .1, 1))
        with g.tint(scarf): g.tube('vc_cloth', [(.085 * math.sin(t), 1.49 + .012 * math.cos(2 * t), .075 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 22)], .03, 10); g.rbox('vc_cloth', .02, 1.2, .118, .085, 1.48, .14, .01)
        for y in (.95, 1.08): g.sphere('gold', .055, y, .12, .011, 8, 6)
        g.lathe('wood_dark', [(.06, 1.52), (.055, 1.56), (.02, 1.575), (.015, 1.6), (0, 1.605)], 20); g.collide(-.24, 0, -.18, .24, 1.6, .18)
    g = W.proto('ringlight')          # 2.8 m ring on three cables, origin at the ring
    P = lambda R, y: [(R * math.cos(t), y, R * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 65)[:-1]]
    g.lathe('bronze', [(1.36, .0), (1.36, .07), (1.44, .07), (1.44, .0)], 64); g.lathe('emit_warm', [(1.362, -.004), (1.438, -.004)], 64)
    for k in range(3): a = k * 2.094; g.rod('metal_black', (1.4 * math.cos(a), .07, 1.4 * math.sin(a)), (.12 * math.cos(a), .75, .12 * math.sin(a)), .004, 5)
    g.cyl('bronze', 0, .74, 0, .14, .8, 24)
    g = W.proto('watchwall'); r = random.Random(17); g.rbox('bronze', -.62, .7, 0, .62, 2.5, .05, .008); g.rbox('fabric_sand', -.57, .75, .05, .57, 2.45, .07, .004)
    for s in (-1, 1): g.rbox('bronze', s * .6 - .02, .7, .04, s * .6 + .02, 2.5, .2, .004)
    for y in (.7, 2.46): g.rbox('bronze', -.62, y, .04, .62, y + .04, .2, .004)
    g.box('emit_warm', -.56, 2.452, .08, .56, 2.458, .11, faces='yZ')
    for i, y in enumerate((.86, 1.27, 1.68, 2.09)):
        g.rbox('glass_rail', -.58, y - .012, .06, .58, y, .19, .002)
        for k in range(5):
            x = -.44 + k * .22
            with g.at(x, y, .125, 0, -.35):
                with g.tint((.88, .84, .76)): g.rbox('vc', -.045, 0, -.03, .045, .1, .03, .02)
                strap = ['leather_black', 'leather_tan', 'steel', 'gold'][(i * 5 + k * 3) % 4]; g.rbox(strap, -.013, -.002, .026, .013, .102, .036, .004)
                with g.at(0, .052, .034, 0, math.pi / 2): g.cyl('gold' if (i + k) % 3 == 0 else 'chrome', 0, 0, 0, .023, .009, 20, bevel=.002); g.cyl('gloss_white' if (i * 2 + k) % 3 else 'gloss_black', 0, .009, 0, .0185, .0095, 18); g.rbox('metal_black', -.001, .0095, -.013, .001, .0102, 0, .0002); g.rbox('metal_black', 0, .0095, -.001, .01, .0102, .001, .0002)
    g.quad('glass', (-.58, .74, .197), (1.16, 0, 0), (0, 1.72, 0)); g.collide(-.62, 0, 0, .62, 2.5, .22)
    # ------------------------------------------------------------------------------------------------ books
    g = W.proto('booktable'); r = random.Random(23); g.rbox('wood_oak', -.95, .68, -.6, .95, .73, .6, .01)
    for sx in (-1, 1):
        for sz in (-1, 1): g.rbox('metal_black', sx * .87 - .025, 0, sz * .52 - .025, sx * .87 + .025, .68, sz * .52 + .025, .004)
    g.rbox('wood_oak', -.85, .18, -.5, .85, .205, .5, .006); g.rbox('wood_oak', -.4, .73, -.2, .4, .93, .2, .008)
    def pile(x, y, z, a):
        c, c2, h = r.choice(SPINE), r.choice(SPINE), 0; w, d = r.uniform(.125, .15), r.uniform(.19, .22)
        for k in range(r.randint(3, 9)):
            t = r.uniform(.016, .026)
            with g.at(x + r.uniform(-.004, .004), y + h, z, a + r.uniform(-.05, .05)):
                with g.tint(c): g.box('vc', -w / 2, 0, -d / 2, w / 2, t, d / 2, faces='xXzZ')
                with g.tint((.86, .83, .75)): g.box('vc', -w / 2 + .001, .002, d / 2, w / 2 + .0006, t - .002, d / 2 + .0006, faces='XZ')
            h += t
        with g.at(x, y + h, z, a):
            with g.tint(c): g.quad('vc', (-w / 2, 0, d / 2), (w, 0, 0), (0, 0, -d))
            with g.tint(c2): g.quad('vc', (-w * .36, .0008, d * .1), (w * .72, 0, 0), (0, 0, -d * .42))
            with g.tint((.9, .87, .8)): g.quad('vc', (-w * .32, .0008, d * .36), (w * .64, 0, 0), (0, 0, -d * .1))
    for i in range(8):
        for k in range(3):
            x, z = -.8 + i * .228, -.42 + k * .42
            if k == 1 and abs(x) < .5: continue
            pile(x, .73, z, .0)
    for i in range(4): pile(-.28 + i * .19, .93, 0, 0)
    for i in range(6): pile(-.7 + i * .28, .205, .2, 0)
    g.collide(-.95, 0, -.6, .95, .95, .6)
    g = W.proto('magrack'); g.rbox('wood_dark', -1.6, .3, 0, 1.6, 2.35, .04, .006); g.rbox('wood_dark', -1.6, 0, 0, 1.6, .3, .34, .008)
    for k in range(4): y = .36 + k * .5; g.rbox('wood_dark', -1.58, y - .02, .02, 1.58, y, .15, .003); g.rbox('chrome', -1.58, y + .08, .145, 1.58, y + .09, .15, .002)
    g.collide(-1.6, 0, 0, 1.6, 2.3, .34)

# ==================================================================================================================== layouts
def pendant(W, name, x, z, y, s, C, watts=26, col=SOFT):
    """Pendant lamp with its lower edge at height y on a longer cable."""
    d = W.meta['dims'][name[3:]]; W.put(name, x, y - d[0][1] * s, z, x + z, s, solid=False); top = y + (d[1][1] - d[0][1]) * s
    if C - top > .02: W.rod('metal_black', (x, top - .03, z), (x, C, z), .006, 5)
    if watts: W.area(x, y - .04, z, .28 * s * 2, .28 * s * 2, watts, col)
def art(W, x, y, z, ry, w, h, i, frame='metal_black'):
    with W.at(x, y, z, ry): W.rbox(frame, -w / 2 - .03, -h / 2 - .03, 0, w / 2 + .03, h / 2 + .03, .03, .004); W.sign('art', (-w / 2, -h / 2, .031), (w, 0, 0), (0, h, 0), i=i)
def picture_light(W, x, y, z, ry, w, watts=10):
    with W.at(x, y, z, ry): W.rbox('gold', -w / 2, -.012, .1, w / 2, .012, .13, .005); W.box('emit_warm', -w / 2 + .01, -.015, .105, w / 2 - .01, -.0125, .125, faces='y'); W.rod('gold', (0, 0, .12), (0, -.02, 0), .006, 6)
def slats(W, x0, x1, z, h, face=-1, sp=.105, w=.05, d=.045, mat='wood_slat'):
    """Vertical timber battens on a rear wall (facing -z for face = -1)."""
    for x in np.arange(x0 + w, x1, sp): W.box(mat, x - w / 2, 0, z + (face * d if face < 0 else 0), x + w / 2, h, z + (0 if face < 0 else d), faces='xXzZ')

def shop_cafe(W, x0, x1, C):
    with W.at(-34, 0, -17.2): W.put('cafebar', 0, 0, 0, math.pi); W.pt('counter', .8, 0, .95, math.pi, k='cafe'); W.pt('counter', -1.4, 0, .95, math.pi, k='cafe'); W.pt('serve', -1.9, 0, -.95, 0, k='cafe', shop='Café Linden')
    W.put('backbar', -34, 0, -14.12, math.pi); W.rbox('metal_black', -36.7, 2.68, -14.2, -31.3, 3.66, -14.12, .01); W.sign('menu', (-31.6, 2.72, -14.21), (-4.8, 0, 0), (0, .9, 0), t='cafe')
    W.quad('wood_dark', (x1 - .13, 0, -14.115), (-(x1 - x0) + .26, 0, 0), (0, C, 0), 5); slats(W, x0 + .14, -36.75, -14.12, C); slats(W, -31.25, x1 - .14, -14.12, C)
    for a, b in ((x0 + .3, -36.8), (-31.2, x1 - .3)): W.box('emit_warm', a, C - .05, -14.34, b, C - .035, -14.30, faces='yz'); W.rbox('wood_oak', a, C - .12, -14.42, b, C - .0, -14.36, .004); W.area((a + b) / 2, C - .1, -14.3, b - a, .06, 34 * (b - a) / 5, SOFT)
    # timber baffles over the seating, light between them
    for x in np.arange(x0 + .7, x1 - .5, .46): W.box('wood_pale', x - .035, 3.14, -25.4, x + .035, 3.4, -18.9, faces='xXyYzZ')
    for z in (-24.6, -19.7): W.box('metal_black', x0 + .5, 3.4, z - .02, x1 - .5, 3.43, z + .02, faces='yzZ'); [W.rod('metal_black', (x, 3.42, z), (x, C, z), .005, 4) for x in np.arange(x0 + 1.4, x1, 3.2)]
    for x in np.arange(x0 + .93, x1 - .9, 1.84): W.box('emit_white', x - .024, 3.3, -25.2, x + .024, 3.33, -19.1, faces='xXyY')
    W.area(-34, 3.12, -22.2, 14.4, 6.0, 330, SOFT); downlights(W, x0 + .6, -18.6, x1 - .6, -15.0, C, 6, 2, 120, SOFT)
    # green wall with a long bench below
    W.box('green_wall', x0 + .13, 1.32, -25.1, x0 + .22, 3.2, -17.7, faces='XyYzZ'); [W.rbox('wood_oak', x0 + .12, a, -25.18, x0 + .3, a + .07, -17.62, .006) for a in (1.25, 3.2)]; [W.rbox('wood_oak', x0 + .12, 1.25, z - .07, x0 + .3, 3.27, z, .006) for z in (-25.11, -17.62)]
    W.box('emit_warm', x0 + .3, 3.19, -25, x0 + .32, 3.2, -17.8, faces='yX'); W.area(x0 + .42, 3.24, -21.4, .06, 7, 46, SOFT)
    for k in range(4):
        z = -24.3 + k * 1.92
        with W.at(x0 + .72, 0, z, math.pi / 2): W.put('banquette', 0, 0, 0); [W.pt('cafeseat', q, 0, -.27, 0, h=.46) for q in (-.42, .42)]
        for q in (-.42, .42): W.put('table_sq', x0 + 1.42, 0, z + q); W.put('set_cafe' if (k + (q > 0)) % 2 else 'set_cafe2', x0 + 1.42, .756, z + q, 1.4 * k + q, solid=False); W.put('ph.chair.dining', x0 + 2.12, 0, z + q, -math.pi / 2); W.pt('cafeseat', x0 + 2.1, 0, z + q, -math.pi / 2, h=.46)
    # shared table
    W.put('hightable', -35.0, 0, -23.9); W.put('set_cafe2', -35.7, 1.056, -23.85, .4, solid=False); W.put('ph.plant.table', -35.0, 1.056, -23.9, 0, solid=False); W.put('set_cafe', -34.2, 1.056, -23.95, 2.4, solid=False)
    for x in (-35.9, -35.0, -34.1):
        for s in (-1, 1): W.put('ph.stool.bar-metal', x, 0, -23.9 + s * .72, 0 if s < 0 else math.pi)
        pendant(W, 'ph.light.pendant-modern', x, -23.9, 2.02, 1.0, 3.14)
    for x, z in ((-32.4, -20.7), (-31.6, -23.6), (-29.2, -20.0), (-29.0, -23.0), (-28.0, -25.0)): cafe_table(W, x, 0, z, 2, x * .7); W.put('set_cafe' if x < -30 else 'set_cafe2', x, .748, z, x, solid=False); pendant(W, 'ph.light.pendant-modern', x, z, 2.1, .9, 3.14, 18) if z > -24 else None
    for z in (-16.0, -18.5): W.put('wall_cafe', x1 - .13, 0, z, -math.pi / 2); W.put('ph.plant.table', x1 - .32, 1.64, z + .7, 0, 1.0, solid=False); W.put('ph.plant.table', x1 - .32, 2.08, z - .8, 1, .9, solid=False)
    for i, z in enumerate((-21.0, -22.6, -24.2)): art(W, x1 - .125, 1.78, z, -math.pi / 2, .9, 1.25, i, 'wood_oak')
    W.put('ph.plant.floor-tall', x1 - .7, 0, -20.1, .5, 1.3); W.put('ph.plant.floor-tall', x0 + .6, 0, -16.6, 1.9, 1.4); W.put('ph.plant.floor-02', x0 + .7, 0, -15.2, .5, 1.3)

def shop_rest(W, x0, x1, C):
    # open kitchen behind the pass
    W.quad('tile_white', (-46.6, 0, -14.115), (-8.8, 0, 0), (0, 3.2, 0), 6); W.rbox('metal_black', -55.45, 3.2, -14.3, -46.55, 3.3, -14.1, .006); W.put('kitchen', -51, 0, -14.14, math.pi); W.area(-49.8, 1.96, -14.7, 2.4, .5, 24, SOFT); W.area(-53.2, 3.0, -14.9, 3, .4, 20, SOFT)
    with W.at(-51, 0, -17.4): W.put('cafebar', 0, 0, 0, math.pi); W.pt('counter', 1.2, 0, .95, math.pi, k='rest'); W.pt('counter', -1.6, 0, .95, math.pi, k='rest'); W.pt('serve', -1.9, 0, -.95, 0, k='rest', shop='Meridian Kitchen')
    W.rbox('metal_black', -53.6, 2.62, -17.1, -48.4, 3.6, -17.02, .01); W.sign('menu', (-48.6, 2.66, -17.105), (-4.8, 0, 0), (0, .9, 0), t='rest'); [W.rod('metal_black', (x, 3.6, -17.06), (x, C, -17.06), .012, 6) for x in (-53.2, -48.8)]
    for x in (-50.2, -49.6, -49.0): W.put('heatlamp', x, 1.72, -17.3, 0, solid=False); W.rod('metal_black', (x, 2.7, -17.3), (x, C, -17.3), .006, 5); W.area(x, 1.7, -17.3, .2, .2, 9, WARM)
    # beams, duct, panelled dado
    for x in (-57.6, -53.4, -49.2, -45.0): W.rbox('wood_dark', x - .1, C - .3, -25.9, x + .1, C - .02, -14.3, .012)
    W.tube('steel', [(x0 + .3, C - .52, -19.9), (x1 - .3, C - .52, -19.9)], .19, 24, caps=True)
    for x in np.arange(x0 + 1.2, x1 - .4, 2.1):
        with W.at(x, C - .52, -19.9, 0, 0, math.pi / 2): W.cyl('steel', 0, -.02, 0, .2, .02, 24)
        W.rod('metal_black', (x, C - .34, -19.9), (x, C, -19.9), .006, 5)
    for s, x in ((1, x0 + .12), (-1, x1 - .12)):
        W.box('wood_dark', min(x, x + s * .03), 0, -25.7, max(x, x + s * .03), 1.12, -14.2, faces='XY' if s > 0 else 'xY'); W.rbox('wood_dark', min(x, x + s * .06), 1.12, -25.7, max(x, x + s * .06), 1.17, -14.2, .006)
        for z in np.arange(-25.4, -14.4, .8): W.rbox('wood_dark', min(x + s * .03, x + s * .045), .16, z, max(x + s * .03, x + s * .045), 1.0, z + .66, .006)
    for z in (-24.7, -22.98): W.put('winewall', x0 + .14, 0, z, math.pi / 2)
    W.put('winewall', x1 - .14, 0, -16.0, -math.pi / 2); W.put('winewall', x1 - .14, 0, -17.72, -math.pi / 2)
    for i, (x, z, r) in enumerate(((x0 + .125, -20.9, math.pi / 2), (x0 + .125, -18.9, math.pi / 2), (x0 + .125, -16.6, math.pi / 2), (x1 - .125, -20.2, -math.pi / 2), (x1 - .125, -22.2, -math.pi / 2), (x1 - .125, -24.2, -math.pi / 2))): art(W, x, 2.05, z, r, 1.3, .95, 3 + i); picture_light(W, x, 2.68, z, r, .5); W.area(x + (.3 if r > 0 else -.3), 2.66, z, .3, .5, 9, WARM)
    for x in (-57.9, -55.3):
        for z in (-17.6, -21.0): booth(W, x, z); pendant(W, 'ph.light.pendant-industrial', x, z, 1.95, .5, C, 24, WARM)
    for x in (-46.6, -44.0):
        for z in (-19.4, -22.0, -24.5): cafe_table(W, x, 0, z, 2, .4); W.put('set_rest', x, .748, z, .4, solid=False); pendant(W, 'ph.light.pendant-industrial', x, z, 2.05, .5, C, 20, WARM)
    for x in (-52.6, -49.8):
        for z in (-21.2, -24.0): cafe_table(W, x, 0, z, 4, .2); W.put('set_rest', x, .748, z, .2, solid=False); pendant(W, 'ph.light.pendant-industrial', x, z, 2.05, .5, C, 22, WARM)
    W.area(-51, C - .05, -21, 16, 8, 150, SOFT)
    W.put('podium', -47.6, 0, -25.5, math.pi, .7); W.put('ph.plant.floor-tall', x1 - .75, 0, -25.3, 1, 1.3); W.put('ph.plant.floor-tall', x0 + .7, 0, -14.9, 2, 1.4); W.put('ph.plant.floor-02', -46.0, 0, -14.9, 1, 1.3)
def booth(W, x, z):
    W.put('booth_table', x, 0, z); [W.put('set_rest', x + q, .762, z, 0, solid=False) for q in (-.33, .33)]
    for s in (-1, 1):
        with W.at(x, 0, z + s * .76, 0 if s < 0 else math.pi): W.put('booth_sofa', 0, 0, 0); [W.pt('cafeseat', q, 0, -.28, 0, h=.44) for q in (-.4, .4)]

def tray(W, x0, x1, C, drop=.34, rim=1.3, watts=150, col=NEUT):
    """Lowered ceiling border with light hidden along its inner edge."""
    a, b, c, d = x0 + .12, -25.8, x1 - .12, -14.1; y = C - drop
    for p, q, r, s in ((a, b, c, b + rim), (a, d - rim, c, d), (a, b + rim, a + rim, d - rim), (c - rim, b + rim, c, d - rim)): W.quad('plaster', (p, y, q), (r - p, 0, 0), (0, 0, s - q), 4)
    i, j, k, l = a + rim, b + rim, c - rim, d - rim
    W.quad('plaster', (i, y, l), (0, 0, j - l), (0, drop, 0), 4); W.quad('plaster', (k, y, j), (0, 0, l - j), (0, drop, 0), 4); W.quad('plaster', (i, y, j), (k - i, 0, 0), (0, drop, 0), 4); W.quad('plaster', (k, y, l), (i - k, 0, 0), (0, drop, 0), 4)
    for p, q, r, s in ((i, j, k, j + .05), (i, l - .05, k, l), (i, j, i + .05, l), (k - .05, j, k, l)): W.box('emit_warm', p, y + .02, q, r, y + .05, s, faces='xXzZY'); W.area((p + r) / 2, y + .08, (q + s) / 2, max(.06, r - p), max(.06, s - q), watts / 4, col, down=False)

def shop_lux(W, x0, x1, C):
    glassfront(W, x0, x1, 30, 34, 'bronze'); tray(W, x0, x1, C, col=CLEAR)
    W.quad('wood_dark', (x1 - .13, 0, -14.115), (-(x1 - x0) + .26, 0, 0), (0, C - .34, 0), 5); slats(W, x0 + .14, 28.0, -14.12, C - .34, mat='wood_panel'); slats(W, 36.0, x1 - .14, -14.12, C - .34, mat='wood_panel')
    for x in (29.45, 32, 34.55):
        with W.at(x, 0, -14.13, math.pi): W.put('niche', 0, 0, 0)
        W.area(x, 2.2, -14.42, .8, .2, 14, SOFT)
    W.sign('brand', (33.9, 2.78, -14.13), (-3.8, 0, 0), (0, .46, 0), t='MAISON VERNE', st='lux')
    for z in (-23.9, -21.7, -19.5):
        for s, x in ((1, x0 + .13), (-1, x1 - .13)): W.put('niche', x, 0, z, s * math.pi / 2); W.area(x + s * .22, 2.2, z, .2, .8, 14, SOFT)
    for s, x in ((1, x0 + .8), (-1, x1 - .8)): W.put('cloth_rail', x, 0, -17.0, math.pi / 2)
    W.box('rug_ivory', 29.4, .001, -21.2, 34.6, .014, -17.4, faces='xXYzZ'); W.put('ph.sofa.two-seat', 32, 0, -17.95, math.pi); W.put('ph.table.coffee-rect', 32, 0, -19.4, math.pi / 2); W.put('ph.decor.books', 31.75, .391, -19.4, .3, solid=False); W.put('ph.decor.vase-ceramic', 32.35, .391, -19.4, 0, .7, solid=False)
    for x in (30.4, 33.6): W.put('ph.ottoman.round', x, 0, -20.0, x)
    for x in (28.9, 32, 35.1): W.put('plinth', x, 0, -22.7, .1 * x)
    for x, k in ((27.0, 'form_a'), (28.5, 'form_b'), (35.5, 'form_b'), (37.0, 'form_a')): W.put(k, x, .12, -25.2, math.pi + (.35 if x < 32 else -.35)); W.area(x, C - .36, -24.9, .2, .2, 16, CLEAR)
    for a, b in ((x0 + .3, 29.6), (34.4, x1 - .3)): W.rbox('floor_marble', a, 0, -25.8, b, .12, -24.7, .01, col=True)
    W.put('till', 35.4, 0, -16.0, math.pi, .85); W.pt('counter', 35.4, 0, -15.1, math.pi, k='shop'); W.pt('serve', 35.4, 0, -16.95, 0, k='shop', shop='Maison Verne')
    W.put('ringlight', 32, C - .82, -19.6, 0, solid=False); W.area(32, C - .84, -19.6, 2.6, 2.6, 90, CLEAR)
    for x, z in ((28.2, -24.35), (35.8, -24.35), (28.0, -18.7), (36.0, -18.7)): W.put('downlight', x, C - .34, z, solid=False); W.area(x, C - .37, z, .2, .2, 24, CLEAR)
    W.area(32, C - .06, -20, 8, 8, 110, CLEAR)
    for x, z, r in ((31, -23.6, 0), (33.5, -21.6, 1), (27.6, -21.7, -math.pi / 2), (36.4, -19.5, math.pi / 2), (32, -15.4, 0)): W.pt('browse', x, 0, z, r)

def shop_watch(W, x0, x1, C):
    glassfront(W, x0, x1, 41.8, 45.2, 'bronze')
    for x in (39.6, 47.4): W.put('vitrine', x, 0, -24.8)
    for z in (-23.3, -21.2, -19.1, -17.0):
        for s, x in ((1, x0 + .13), (-1, x1 - .13)): W.put('watchwall', x, 0, z, s * math.pi / 2); W.area(x + s * .2, 2.42, z, .1, 1, 9, NEUT)
    for x in (42.4, 44.6): W.put('vitrine', x, 0, -20.6); W.put('vitrine', x, 0, -22.4)
    W.put('ringlight', 43.5, 2.72, -21.5, 0, 1.15, solid=False); W.rod('metal_black', (43.5, 3.6, -21.5), (43.5, C, -21.5), .02, 6); W.area(43.5, 2.68, -21.5, 2.8, 2.8, 120, SOFT)
    W.rbox('gold', 38.4, .93, -14.16, 48.6, .95, -14.1, .003); W.sign('ad', (47.5, 1.0, -14.15), (-8, 0, 0), (0, 2.2, 0), i=5); W.put('till', 43.5, 0, -15.8, math.pi, .9); W.pt('counter', 43.5, 0, -14.9, math.pi, k='shop'); W.pt('serve', 43.5, 0, -16.75, 0, k='shop', shop='Orbis Watches'); downlights(W, x0 + .5, -25.6, x1 - .5, -14.4, C, 5, 5, 230, SOFT)
    for x in (40.3, 46.7): W.put('ph.chair.lounge-midcentury', x, 0, -15.6, math.pi + (.5 if x < 43 else -.5)); W.put('ph.table.side-tall', x + (1 if x < 43 else -1), 0, -15.3)
    for x, z, r in ((39.5, -22.2, -math.pi / 2), (47.4, -20.2, math.pi / 2), (43.5, -23.6, 0), (41.4, -20.6, math.pi / 2)): W.pt('browse', x, 0, z, r)

def shop_book(W, x0, x1, C):
    heads = iter(('FICTION', 'CRIME', 'TRAVEL', 'HISTORY', 'NEW IN', 'BESTSELLERS', 'CHILDREN'))
    def unit(x, z, ry):
        with W.at(x, 0, z, ry): W.put('wall_book', 0, 0, 0); W.sign('head', (-.8, 2.435, .4415), (1.6, 0, 0), (0, .165, 0), t=next(heads))
    for z in (-24.4, -21.95, -19.5, -17.05): unit(x1 - .13, z, -math.pi / 2)
    for x in (51.6, 54.1, 56.6): unit(x, -14.12, math.pi)
    for x in (52.4, 55.6): W.put('booktable', x, 0, -23.6); W.pt('browse', x, 0, -24.7, 0); W.put('gond_book', x, 0, -19.2, math.pi / 2); W.put('gond_book', x, 0, -17.7, math.pi / 2); W.pt('browse', x + 1.1, 0, -18.4, -math.pi / 2)
    W.put('booktable', 54.0, 0, -21.4); W.pt('browse', 54, 0, -20.3, math.pi)
    W.put('magrack', x0 + .13, 0, -17.2, math.pi / 2)
    for k in range(4): W.sign('mags', (x0 + .245, .365 + k * .5, -15.64), (0, 0, -3.12), (-.05, .43, 0), i=k)
    W.pt('browse', x0 + 1.1, 0, -17.2, -math.pi / 2); art(W, x0 + .125, 1.95, -23.2, math.pi / 2, 2.4, 1.2, 9, 'wood_oak'); picture_light(W, x0 + .125, 2.68, -23.2, math.pi / 2, 1.0)
    W.put('till', 50.4, 0, -21.4, math.pi / 2, .85); W.pt('counter', 49.6, 0, -21.4, math.pi / 2, k='shop'); W.pt('serve', 51.3, 0, -21.4, -math.pi / 2, k='shop', shop='Page & Paper')
    W.put('ph.chair.lounge-midcentury', 58.2, 0, -15.3, math.pi + .8); W.put('ph.plant.floor-02', 50.0, 0, -14.8, 1, 1.2)
    for z in np.arange(-25.2, -14.6, .62): W.box('wood_pale', x0 + .5, 3.36, z - .035, x1 - .5, 3.58, z + .035, faces='xXyYzZ')
    for x in (x0 + 2, x1 - 2): W.box('metal_black', x - .02, 3.58, -25.4, x + .02, 3.61, -14.5, faces='yxX'); [W.rod('metal_black', (x, 3.6, z), (x, C, z), .005, 4) for z in (-24, -20, -16)]
    for z in (-24.27, -21.17, -18.07, -15.6): W.box('emit_white', x0 + .7, 3.5, z - .024, x1 - .7, 3.53, z + .024, faces='yYzZ')
    W.area((x0 + x1) / 2, 3.34, -20, 9.6, 10.6, 330, NEUT); [W.area(x1 - .75, 3.1, z, .1, 2, 24, SOFT) for z in (-23, -18.5)]

# ==================================================================================================================== lounge and baggage hall
def lounge_ceiling(W, y, Cl):
    from terminal import raft
    for x, z in ((18, 0), (25, 0), (32, 0), (39, 0), (32, -7.2), (39, -7.2)): raft(W, x, z, Cl - .36, 2.2, 2.7, SOFT)
    W.rbox('wood_dark', 42.2, Cl - .55, -6.4, 45.8, Cl - .43, .4, .02); [W.rod('metal_black', (x, Cl - .44, z), (x, Cl, z), .012, 6) for x in (42.6, 45.3) for z in (-6, 0)]      # canopy over the bar
    W.box('emit_warm', 42.24, Cl - .58, -6.3, 42.28, Cl - .55, .3, faces='xXy')
    for z in (-5.0, -3.0, -1.0): pendant(W, 'ph.light.pendant-modern', 43.2, z, y + 2.05, .8, Cl - .55, 26)
    for i, z in enumerate((-10.6, -8.9)): art(W, 45.83, y + 1.8, z, -math.pi / 2, 1.2, .9, 3 + i * 2, 'wood_oak'); picture_light(W, 45.83, y + 2.42, z, -math.pi / 2, .5)

def baggage_fit(W):
    """Fittings that only the baggage hall uses."""
    g = W.proto('scan_tunnel')      # barcode reader over a belt, belt along z
    for s in (-1, 1): g.rbox('paint_navy', s * .78 - .1, 0, -.55, s * .78 + .1, 2.15, .55, .02); g.rbox('emit_green', s * .885 - .004, 1.75, -.1, s * .885 + .004, 1.82, .1, .001); g.rbox('paint_yellow', s * .78 - .105, .0, -.555, s * .78 + .105, .16, .555, .02)
    g.rbox('paint_navy', -.88, 2.0, -.55, .88, 2.45, .55, .02); g.rbox('gloss_black', -.6, 2.08, .55, .1, 2.38, .556, .004); g.quad01('screen_scale', (-.56, 2.1, .558), (.5, 0, 0), (0, .25, 0)); g.box('emit_red', -.6, 1.995, -.02, .6, 2.0, .02, faces='y')
    for z in (-.35, .35): g.rbox('metal_white', -.2, 2.45, z - .1, .2, 2.62, z + .1, .02)
    for s in (-1, 1): g.collide(s * .78 - .1, 0, -.55, s * .78 + .1, 2.4, .55)
    for k, tone in enumerate(((.78, .8, .82), (.05, .1, .2), (.55, .3, .04))):
        g = W.proto(f'ulc{k}')      # LD3 style container, contoured side towards +x
        F = lambda z: [(-.78, 0, z), (.78, 0, z), (1.18, .5, z), (1.18, 1.6, z), (-.78, 1.6, z)]
        g.poly('aluminium', F(.76), (0, 0, 1)); g.poly('aluminium', F(-.76), (0, 0, -1))
        for a, b, n in ((0, 1, (0, -1, 0)), (1, 2, (1, -.8, 0)), (2, 3, (1, 0, 0)), (3, 4, (0, 1, 0)), (4, 0, (-1, 0, 0))): p, q = F(.76)[a], F(.76)[b]; g.poly('aluminium', [p, q, (q[0], q[1], -.76), (p[0], p[1], -.76)], n)
        with g.tint(tone): g.rbox('vc', -.72, .1, .755, .74, 1.52, .772, .004)
        for x in (-.76, 0, .76): g.rbox('steel', x - .02, .02, .76, x + .02, 1.58, .785, .004)
        for zz in (-.76, .76): g.rbox('steel', -.8, 1.56, zz - .025, 1.2, 1.62, zz + .025, .004); g.rbox('steel', -.8, 0, zz - .025, .8, .06, zz + .025, .004)
        g.rbox('steel_dark', -.80, -.12, -.78, .80, .02, .78, .01); g.collide(-.8, 0, -.78, 1.2, 1.6, .78)

def baggage_hall(W, C):
    for x in (-51.4, -40.4):         # air ducts with flanges
        W.rbox('steel', x - .5, C - .42, -45.0, x + .5, C - .06, 6.5, .02)
        for z in np.arange(-43.5, 6, 3.5): W.rbox('steel', x - .54, C - .46, z - .02, x + .54, C - .03, z + .02, .004)
        for z in np.arange(-39, 4, 7.0): W.rbox('metal_white', x - .3, C - .5, z - .3, x + .3, C - .42, z + .3, .01)
    W.rbox('metal_white', -45.35, C - .85, -45, -44.65, C - .81, 6.8, .004); [W.rbox('metal_white', x, C - .85, -45, x + .02, C - .74, 6.8, .003) for x in (-45.35, -44.67)]; [W.rod('metal_white', (x, C - .8, z), (x, C, z), .008, 5) for x in (-45.33, -44.67) for z in np.arange(-42, 6, 3.0)]
    for k, x in enumerate((-45.2, -45.08, -44.98, -44.86)): W.tube(['plastic_black', 'plastic_grey', 'paint_orange', 'plastic_black'][k], [(x, C - .79, -45), (x, C - .79, 6.8)], .035, 6)
    for z in np.arange(-40.5, 6, 7.0): W.rod('paint_red', (-59.6, C - .2, z), (-26.8, C - .2, z), .035, 8); [(W.rod('paint_red', (x, C - .2, z), (x, C - .34, z), .014, 6), W.cyl('chrome', x, C - .38, z, .03, C - .34, 10)) for x in (-56, -47.5, -36.5, -30.5)]
    W.rod('paint_red', (-59.6, C - .2, -44), (-59.6, C - .2, 7), .06, 10)
    for x, z, n in ((-57.5, -7, '1'), (-48, -5, '2'), (-36, -5, '3')):
        W.put('scan_tunnel', x, 0, z)
        for s in (1, -1): W.sign('gatenum', (x - .45 * s, 3.1, z - 8 + .03 * s), (.9 * s, 0, 0), (0, .9, 0), t=n)
        W.rbox('metal_black', x - .48, 3.07, z - 8.025, x + .48, 4.03, z - 7.975, .01); [W.rod('metal_black', (x + q, 4.02, z - 8), (x + q, C, z - 8), .01, 5) for q in (-.35, .35)]
    for z, r, k in ((-27.0, 0, 0), (-29.1, 0, 1), (-31.2, 0, 0), (-34.6, 0, 2), (-36.7, 0, 0)): W.put(f'ulc{k}', -28.6, .14, z, r)
    W.rbox('paint_yellow', -59.84, .42, -45.6, -59.76, .62, 7.6, .01); W.rbox('metal_black', -59.84, .1, -45.6, -59.78, .4, 7.6, .01)
    W.rbox('paint_yellow', -59.6, .42, 7.76, -30, .62, 7.84, .01); W.rbox('metal_black', -59.6, .1, 7.78, -30, .4, 7.84, .01)
    for x0, x1 in ((-57, -51.6), (-48, -42.6), (-38, -32.6)):      # hatched area at the doors
        for k in range(9): a = x0 + k * .6; W.poly('mark_yellow', [(a, .004, -44.2), (a + .22, .004, -44.2), (a + .82, .004, -45.4), (a + .6, .004, -45.4)], (0, 1, 0))
        for z in (-44.15, -45.45): W.box('mark_yellow', x0, .003, z - .05, x1 + .4, .004, z + .05, faces='Y')
