"""Instanced prop library. Every prop stands on y=0, centred, facing +z."""
import random, glob, os
from world import *

def screen(g, x, y, z, w, h, tilt=0, mat='screen_idle', back='plastic_black', ry=0, t=.03):
    with g.at(x, y, z, ry, -tilt):
        g.rbox(back, -w / 2 - .012, -h / 2 - .012, -t, w / 2 + .012, h / 2 + .012, 0, .006); g.quad01(mat, (-w / 2, -h / 2, .0015), (w, 0, 0), (0, h, 0))

def shelf_goods(g, rnd, x0, x1, y, z, depth, hmax, pal, kind='box'):
    """Fill a shelf run with believable stock: repeated facings of the same product."""
    if kind == 'book': from shopfit import books; return books(g, rnd, x0, x1, y, z, depth + .05, hmax)
    x = x0 + .02
    while x < x1 - .06:
        c = rnd.choice(pal); c2 = rnd.choice(pal); w = rnd.uniform(.05, .11); h = min(hmax, rnd.uniform(.1, .26)); n = rnd.randint(2, 5); d = min(depth * .8, w * rnd.uniform(.6, 1.2))
        k = rnd.random() if kind == 'mix' else (0 if kind == 'box' else .9)
        for _ in range(n):
            if x + w > x1 - .01: break
            cx = x + w / 2
            with g.tint(c):
                if k < .55:
                    g.box('vc', x + .003, y, z - d / 2, x + w - .003, y + h, z + d / 2, faces='xXYZ')
                    with g.tint(c2): g.quad('vc', (x + .012, y + h * .28, z + d / 2 + .001), (w - .024, 0, 0), (0, h * .3, 0))
                else:
                    r = w * .36; g.cyl('vc_gloss', cx, y, z, r, y + h * .66, 10, bevel=.004)
                    with g.tint(c2): g.cyl('vc_metal', cx, y + h * .66, z, r * .36, y + h * .9, 8)
                    with g.tint((.95, .93, .88)): g.cyl('vc', cx, y + h * .15, z, r * 1.02, y + h * .5, 10, caps=False)
            x += w + .006
        x += rnd.uniform(.005, .05)

GOLDS = [(.75, .55, .25), (.9, .85, .75), (.08, .08, .09), (.55, .08, .12), (.95, .95, .95), (.1, .15, .35)]
COSM = [(.93, .7, .72), (.98, .92, .9), (.85, .8, .95), (.2, .2, .22), (.9, .88, .8), (.75, .85, .9), (.95, .5, .45)]
SPIR = [(.45, .22, .05), (.6, .35, .08), (.1, .25, .12), (.75, .75, .7), (.3, .05, .06), (.12, .12, .14), (.85, .7, .35)]
CHOC = [(.35, .18, .1), (.75, .1, .12), (.95, .8, .3), (.2, .3, .6), (.55, .2, .5), (.95, .95, .92), (.1, .45, .35)]

def build_props(W):
    R = random.Random(7)
    g = W.proto('stanchion'); g.cyl('steel', 0, 0, 0, .16, .022, 24, bevel=.006); g.cyl('steel', 0, .02, 0, .03, .88, 12); g.cyl('metal_black', 0, .87, 0, .034, .98, 12, bevel=.004)

    # --- gate seating: beam mounted, 4 places, armrests with sockets
    def seat_row(name, n, leather):
        g = W.proto(name); w = .6; L = n * w
        g.rbox('metal_black', -L / 2, .3, -.06, L / 2, .37, .04, .012)
        for s in (-1, 1):
            x = s * (L / 2 - .35); g.rbox('aluminium', x - .03, .02, -.03, x + .03, .32, .03, .01); g.rbox('aluminium', x - .035, 0, -.3, x + .035, .03, .3, .012)
        for k in range(n):
            x = -L / 2 + w * (k + .5)
            with g.at(x, 0, 0):
                t = np.linspace(0, 1, 9)
                seat = [(.26, .425), (.24, .45), (.12, .447), (-.06, .43), (-.18, .432), (-.215, .47), (-.25, .62), (-.285, .8), (-.3, .87), (-.32, .875), (-.335, .86), (-.31, .74), (-.275, .58), (-.24, .44), (-.2, .385), (-.05, .37), (.12, .385), (.24, .395), (.26, .41)]
                g.extrude(leather, seat, -.255, .255, crease=50)
                for yy in (.55, .68): pass
        for k in range(n + 1):
            x = -L / 2 + w * k; g.rbox('aluminium', x - .012, .36, -.22, x + .012, .62, -.18, .004); g.rbox('aluminium', x - .012, .36, .1, x + .012, .62, .14, .004); g.rbox('plastic_black', x - .028, .61, -.24, x + .028, .645, .18, .012)
            if k % 2 == 1: g.rbox('plastic_white', x - .024, .5, .14, x + .024, .6, .165, .006)
        g.collide(-L / 2, 0, -.33, L / 2, .9, .28); return [(-L / 2 + w * (k + .5), .44, -.02) for k in range(n)]
    W.meta['seats'] = {'seat4': seat_row('seat4', 4, 'leather_black'), 'seat3t': seat_row('seat3t', 3, 'leather_tan')}

    # --- check-in counter (two desks and two belts), agents stand at -z
    g = W.proto('checkin')
    for s in (-1, 1):
        with g.at(s * .95, 0, 0):
            g.rbox('gloss_white', -.62, 0, -.3, .3, 1.02, .28, .02); g.rbox('wood_oak', -.62, .1, .281, .3, .86, .3, .004); g.rbox('metal_black', -.62, 0, .27, .3, .09, .295, .004)
            g.rbox('gloss_white', -.68, 1.02, -.12, .34, 1.07, .36, .015); g.rbox('plastic_grey', -.6, .74, -.72, .28, .77, -.28, .006)
            screen(g, -.32, 1.24, -.34, .46, .28, 0, 'screen_app', ry=math.pi); g.rbox('metal_black', -.34, .77, -.38, -.3, 1.1, -.35, .004)
            g.rbox('plastic_black', -.45, .772, -.6, -.1, .79, -.47, .004); g.rbox('plastic_white', .02, 1.07, .0, .2, 1.2, .14, .02); g.rbox('metal_black', -.2, 1.07, .12, -.05, 1.1, .3, .01)
            # belt
            g.rbox('steel', .36, 0, -1.6, .94, .3, .5, .01); g.rbox('rubber', .4, .3, -1.6, .9, .315, .46, .004); g.rbox('steel', .33, .28, -1.6, .39, .5, .5, .012); g.rbox('steel', .91, .28, -1.6, .97, .5, .5, .012); g.rbox('paint_yellow', .4, .29, .46, .9, .317, .5, .003)
            screen(g, .65, .62, .44, .16, .09, 10, 'screen_scale'); g.rod('steel', (.65, .45, .43), (.65, .58, .43), .01, 6)
    g.collide(-1.9, 0, -.32, 1.9, 1.07, .5)
    # --- self service kiosk
    g = W.proto('kiosk')
    g.rbox('metal_black', -.24, 0, -.2, .24, .03, .2, .01)
    g.extrude('gloss_white', [(.12, .03), (.14, .8), (.17, .98), (.02, 1.42), (-.06, 1.44), (-.12, 1.36), (-.12, .03)], -.21, .21, crease=25)
    with g.at(0, 1.2, .1, 0, -.33): g.rbox('gloss_black', -.185, -.18, -.02, .185, .21, .012, .01); g.quad01('screen_kiosk', (-.165, -.15, .0135), (.33, 0, 0), (0, .34, 0))
    g.rbox('metal_black', -.12, .72, .12, .12, .76, .16, .005); g.rbox('emit_blue', -.1, .765, .143, .1, .772, .147, .001); g.rbox('metal_black', .02, .86, .13, .16, .93, .19, .01); g.rbox('paint_navy', -.212, .03, -.1, .212, .3, .12, .004)
    with g.at(0, 1.44, -.09): g.rod('metal_white', (0, 0, 0), (0, .5, 0), .014, 8); g.rbox('paint_navy', -.16, .45, -.012, .16, .75, .012, .008)
    g.collide(-.24, 0, -.2, .24, 1.5, .2)
    # --- security: x-ray lane, 9 m along z, passenger side +x
    g = W.proto('xray')
    def rollers(z0, z1):
        g.rbox('steel', -.42, .78, z0, -.36, .92, z1, .01); g.rbox('steel', .36, .78, z0, .42, .92, z1, .01)
        for zz in np.arange(z0 + .06, z1 - .03, .075): g.rod('aluminium', (-.36, .85, zz), (.36, .85, zz), .024, 8, caps=False)
        for zz in (z0 + .25, z1 - .25):
            for x in (-.38, .38): g.rbox('steel', x - .025, 0, zz - .025, x + .025, .8, zz + .025, .006)
    rollers(1.35, 4.5); rollers(-4.5, -1.35)
    g.rbox('gloss_white', -.62, .0, -1.0, .62, .78, 1.0, .03); g.rbox('gloss_white', -.62, 1.36, -1.0, .62, 1.62, 1.0, .05); g.rbox('gloss_white', -.62, .78, -1.0, -.4, 1.4, 1.0, .02); g.rbox('gloss_white', .4, .78, -1.0, .62, 1.4, 1.0, .02)
    g.rbox('paint_navy', -.625, .5, -.8, .625, .62, .8, .004); g.rbox('rubber', -.38, .84, -1.36, .38, .87, 1.36, .006)
    for s in (-1, 1):
        g.rbox('steel', -.45, .7, s * 1.36 - (.36 if s > 0 else 0), .45, .82, s * 1.36 + (0 if s > 0 else .36), .01)
        for k in range(8): g.quad('rubber', (-.4 + k * .1, .87, s * 1.0), (.096, 0, 0), (0, .5, 0), two=True)
    g.rbox('emit_green', .621, 1.45, .3, .63, 1.49, .36, .001); g.rbox('emit_red', .621, 1.45, .5, .63, 1.49, .56, .001)
    with g.at(-1.15, 0, -.2, -math.pi / 2):
        g.rbox('plastic_grey', -.6, .72, -.35, .6, .76, .35, .01); g.rbox('metal_black', -.55, 0, -.3, -.5, .72, .3, .01); g.rbox('metal_black', .5, 0, -.3, .55, .72, .3, .01)
    screen(g, -1.02, 1.12, -.5, .52, .34, 0, 'screen_xray', ry=-math.pi / 2); screen(g, -1.02, 1.12, .1, .52, .34, 0, 'screen_xray', ry=-math.pi / 2)
    for zz, n in ((3.6, 6), (-4.1, 3)):
        for k in range(n): g.rbox('plastic_grey', -.29, .88 + k * .045, zz - .21, .29, .91 + k * .045, zz + .21, .015)
    g.collide(-.62, 0, -4.5, .62, 1.6, 4.5); g.collide(-1.55, 0, -.85, -.85, 1.3, .45)
    # tray with belongings
    g = W.proto('tray'); g.rbox('plastic_grey', -.29, 0, -.21, .29, .012, .21, .006)
    for a in ((-.29, -.21, .29, -.195), (-.29, .195, .29, .21), (-.29, -.21, -.275, .21), (.275, -.21, .29, .21)): g.rbox('plastic_grey', a[0], .0, a[1], a[2], .09, a[3], .005)
    with g.tint((.12, .13, .18)): g.rbox('vc', -.2, .012, -.13, .08, .06, .13, .02)
    with g.tint((.35, .36, .38)): g.rbox('vc_metal', .1, .012, -.12, .25, .035, .1, .006)
    # --- body scanner: glass cylinder with two posts
    g = W.proto('scanner'); g.cyl('metal_black', 0, 0, 0, 1.0, .04, 40, bevel=.01); g.cyl('gloss_white', 0, 2.25, 0, 1.0, 2.42, 40, bevel=.03)
    for s in (-1, 1):
        with g.at(0, 0, 0, s * math.pi / 2): g.lathe('gloss_white', [(.99, .04), (.99, 2.25)], 6, -.35, .35); g.lathe('gloss_white', [(.86, 2.25), (.86, .04)], 6, -.35, .35)
        for q in (-1, 1): g.rbox('gloss_white', s * .93 - .07, .04, q * .36 - .02, s * .93 + .07, 2.25, q * .36 + .02, .006)
        with g.at(0, 0, 0, s * math.pi / 2):
            for a0, a1 in ((.36, .95), (-.95, -.36)): g.lathe('glass', [(.96, .04), (.96, 2.25)], 6, a0, a1)
        g.collide(s * .92 - .1, 0, -.75, s * .92 + .1, 2.3, .75)
    for s in (-1, 1): g.box('mark_yellow', s * .14 - .05, .041, -.14, s * .14 + .05, .043, .14, faces='Y')
    g.rbox('emit_green', -.2, 2.3, .985, .2, 2.36, 1.005, .004)
    g = W.proto('archway')
    for s in (-1, 1): g.rbox('plastic_grey', s * .43 - .05, 0, -.3, s * .43 + .05, 2.1, .3, .02); g.rbox('emit_green', s * .43 - .02, .5, .301, s * .43 + .02, 1.7, .304, .001); g.collide(s * .43 - .05, 0, -.3, s * .43 + .05, 2.1, .3)
    g.rbox('plastic_grey', -.48, 2.1, -.3, .48, 2.32, .3, .02); g.rbox('gloss_black', -.2, 2.14, .3, .2, 2.28, .304, .004); g.quad01('screen_scale', (-.18, 2.15, .306), (.36, 0, 0), (0, .12, 0))
    # --- passport e-gate and booth (passenger walks towards -z)
    g = W.proto('egate')
    for s in (-1, 1):
        g.rbox('gloss_white', s * .46 - .09, 0, -.9, s * .46 + .09, 1.02, .9, .03); g.rbox('metal_black', s * .46 - .092, 0, -.9, s * .46 + .092, .1, .9, .004); g.rbox('emit_blue', s * .46 - .05, 1.018, -.7, s * .46 + .05, 1.023, .7, .001)
        g.collide(s * .46 - .09, 0, -.9, s * .46 + .09, 1.1, .9)
    g.rbox('gloss_white', .37, 1.0, -.55, .55, 2.0, -.4, .02); screen(g, .46, 1.62, -.395, .13, .42, 0, 'screen_egate'); screen(g, .46, 1.07, .55, .13, .18, 60, 'screen_kiosk')
    g = W.proto('booth')
    g.rbox('wood_oak', -1.1, 0, -.9, 1.1, 1.05, -.8, .01); g.rbox('wood_oak', -1.1, 0, -.9, -1.0, 1.05, .9, .01); g.rbox('gloss_white', -1.1, 0, .8, 1.1, 1.05, .92, .02); g.rbox('gloss_white', -1.15, 1.05, .55, 1.15, 1.1, 1.05, .015)
    g.rbox('wood_oak', 1.0, 0, -.1, 1.1, 1.05, .9, .01)
    for x in (-1.06, 1.06): g.rbox('steel', x - .03, 1.05, .82, x + .03, 2.5, .88, .006); g.rbox('steel', x - .03, 1.05 if x < 0 else 0, -.88, x + .03, 2.5, -.82, .006)
    g.box('glass', -1.03, 1.35, .845, 1.03, 2.2, .855, faces='zZ'); g.box('glass', -1.065, 1.1, -.82, -1.055, 2.2, .82, faces='xX'); g.rbox('gloss_white', -1.2, 2.4, -1.0, 1.2, 2.72, 1.1, .03); g.rbox('emit_soft', -.8, 2.392, -.6, .8, 2.4, .6, .002)
    screen(g, -.45, 1.3, .35, .46, .28, 0, 'screen_app', ry=math.pi); g.rbox('metal_black', .1, 1.1, .7, .3, 1.25, .85, .01); g.collide(-1.15, 0, -.9, 1.15, 2.5, 1.0)
    # --- trolley, bins, machines
    g = W.proto('trolley')
    for s in (-1, 1): g.tube('steel', [(s * .24, .16, .5), (s * .27, .18, .1), (s * .28, .22, -.3), (s * .28, .6, -.42), (s * .27, .98, -.5)], .014, 8); g.lathe  # noqa
    g.rod('plastic_black', (-.29, .99, -.5), (.29, .99, -.5), .02, 10); g.rbox('steel', -.26, .15, -.3, .26, .17, .5, .006); g.rbox('steel', -.25, .62, -.42, .25, .8, -.24, .01); g.rbox('paint_navy', -.24, .4, -.4, .24, .62, -.385, .004)
    for p in ((-.22, .06, -.3), (.22, .06, -.3), (0, .06, .42)): g.rod('rubber', (p[0] - .02, .06, p[2]), (p[0] + .02, .06, p[2]), .06, 12)
    g.collide(-.3, 0, -.5, .3, 1, .5, 1)
    g = W.proto('bin3'); g.rbox('gloss_white', -.62, 0, -.2, .62, 1.0, .2, .02); g.rbox('metal_black', -.62, 0, -.2, .62, .06, .2, .005)
    for k, c in enumerate(('paint_green', 'paint_navy', 'plastic_black')): x = (k - 1) * .4; g.rbox(c, x - .17, .82, .2, x + .17, .95, .206, .003); g.rbox('gloss_black', x - .12, .72, .2, x + .12, .79, .204, .002); g.rbox('steel', x - .185, .08, .2, x + .185, .68, .203, .002)
    g.collide(-.62, 0, -.2, .62, 1, .2)
    g = W.proto('vending'); g.rbox('metal_black', -.48, .05, -.42, .48, 1.95, .38, .02); g.rbox('emit_soft', -.4, 1.72, .38, .4, 1.88, .386, .002); g.box('glass', -.42, .55, .385, .2, 1.68, .39, faces='Z'); g.rbox('gloss_black', .24, .9, .38, .44, 1.65, .39, .003); screen(g, .34, 1.45, .392, .15, .22, 0, 'screen_kiosk')
    for r in range(5): g.rbox('steel', -.42, .56 + r * .22, .0, .2, .57 + r * .22, .36, .002); shelf_goods(g, R, -.42, .2, .57 + r * .22, .28, .12, .17, CHOC + SPIR, 'mix')
    g.box('emit_soft', -.42, 1.66, .3, .2, 1.68, .36, faces='y'); g.rbox('gloss_black', -.3, .2, .38, .1, .42, .39, .003); g.collide(-.48, 0, -.42, .48, 1.95, .4)
    g = W.proto('atm'); g.rbox('paint_navy', -.4, 0, -.35, .4, 1.9, .3, .03); g.rbox('emit_blue', -.36, 1.62, .3, .36, 1.8, .306, .002); g.rbox('gloss_black', -.3, .95, .3, .3, 1.5, .31, .004); screen(g, 0, 1.3, .315, .4, .28, 0, 'screen_kiosk'); g.rbox('steel', -.3, .9, .28, .3, .95, .42, .01); g.collide(-.4, 0, -.35, .4, 1.9, .4)
    g = W.proto('charge'); g.cyl('gloss_white', 0, 0, 0, .28, .03, 24, bevel=.008); g.rbox('gloss_white', -.16, .03, -.05, .16, 1.55, .05, .02); screen(g, 0, 1.25, .055, .24, .42, 0, 'screen_ad'); g.rbox('metal_black', -.13, .7, .05, .13, .9, .06, .004); g.collide(-.2, 0, -.15, .2, 1.5, .15)
    g = W.proto('totem'); g.rbox('metal_black', -.45, 0, -.12, .45, .06, .12, .01); g.rbox('gloss_black', -.42, .06, -.07, .42, 2.1, .07, .015); g.quad01('screen_ad', (-.38, .3, .0715), (.76, 0, 0), (0, 1.72, 0)); g.quad01('screen_ad', (.38, .3, -.0715), (-.76, 0, 0), (0, 1.72, 0)); g.collide(-.45, 0, -.12, .45, 2, .12)
    g = W.proto('extinguisher'); g.rbox('paint_red', -.17, .9, 0, .17, 1.6, .16, .01); g.quad('glass', (-.13, .95, .163), (.26, 0, 0), (0, .55, 0)); g.cyl('paint_red', 0, .98, .08, .06, 1.38, 14, bevel=.02)
    # --- information desk (curved front), gate podium
    g = W.proto('infodesk'); a = 1.15
    for r0, r1, y0, y1, mt in ((1.9, 1.96, .08, 1.0, 'wood_oak'), (1.86, 1.93, 0, .08, 'metal_black')):
        g.lathe(mt, [(r1, y0), (r1, y1)], 40, -a, a); g.lathe('gloss_white', [(r0, y1), (r0, y0)], 40, -a, a)
    g.lathe('gloss_white', [(1.4, 1.03), (1.4, 1.0), (2.1, 1.0), (2.1, 1.05), (1.4, 1.05)], 40, -a, a); g.lathe('emit_soft', [(1.985, .985), (1.965, .985)], 40, -a, a)
    for s in (-1, 1):
        with g.at(0, 0, 0, s * a): g.rbox('gloss_white', -.03, 0, 1.4, .03, 1.05, 2.08, .01)
    for s in (-.5, .5):
        with g.at(0, 0, 0, s): screen(g, 0, 1.26, 1.5, .5, .3, 0, 'screen_app', ry=math.pi); g.rbox('metal_black', -.02, 1.05, 1.52, .02, 1.2, 1.55, .004)
    for t in np.linspace(-a, a, 6):
        with g.at(0, 0, 0, t): g.collide(-.55, 0, 1.4, .55, 1.05, 2.1)
    g.cyl('metal_white', 0, 0, 0, .09, 3.2, 20); g.cyl('gloss_white', 0, 3.0, 0, .75, 3.5, 40, bevel=.03); g.collide(-.1, 0, -.1, .1, 3, .1)
    g = W.proto('podium'); g.rbox('gloss_white', -.95, 0, -.28, .95, 1.05, .28, .025); g.rbox('wood_panel', -.9, .12, .281, .9, .92, .3, .004); g.rbox('metal_black', -.95, 0, -.26, .95, .08, .285, .004); g.rbox('gloss_black', -1.0, 1.05, -.05, 1.0, 1.09, .36, .012); g.rbox('emit_soft', -.88, .955, .283, .88, .975, .289, .001)
    for s in (-.45, .45): screen(g, s, 1.32, -.12, .46, .28, 0, 'screen_app', ry=math.pi); g.rbox('metal_black', s - .02, 1.05, -.1, s + .02, 1.25, -.07, .004)
    g.collide(-1, 0, -.3, 1, 1.09, .36)
    g = W.proto('bpgate')   # boarding pass reader
    for s in (-1, 1): g.rbox('gloss_white', s * .5 - .08, 0, -.5, s * .5 + .08, 1.0, .5, .025); g.rbox('emit_green', s * .5 - .04, 1.0, -.35, s * .5 + .04, 1.005, .35, .001); g.collide(s * .5 - .08, 0, -.5, s * .5 + .08, 1, .5)
    with g.at(.5, 1.05, .3, 0, -.5): g.rbox('gloss_black', -.07, -.05, -.1, .07, .02, .1, .01); g.quad01('screen_egate', (-.055, .0215, .08), (.11, 0, 0), (0, 0, -.16))
    # --- shop fixtures
    def gondola(name, pal, kind, seed, hdr=None):
        g = W.proto(name); r = random.Random(seed); g.rbox('gloss_white', -.62, 0, -.34, .62, .12, .34, .01); g.rbox('gloss_white', -.62, .12, -.02, .62, 1.52, .02, .006)
        for s in (-1, 1): g.rbox('steel', s * .61 - .012, .1, -.3, s * .61 + .012, 1.52, .3, .004)
        for lv in range(4):
            y = .14 + lv * .36
            for s in (0, math.pi):
                with g.at(0, 0, 0, s): g.rbox('gloss_white', -.6, y - .02, .02, .6, y, .32, .004); g.rbox('emit_soft', -.58, y - .024, .3, .58, y - .02, .31, .001) if lv else None; shelf_goods(g, r, -.59, .59, y, .17, .2, .28, pal, kind)
        g.rbox('gloss_black', -.62, 1.52, -.05, .62, 1.6, .05, .008); g.collide(-.62, 0, -.34, .62, 1.6, .34)
    gondola('gond_cosm', COSM, 'mix', 1); gondola('gond_spir', SPIR, 'bottle', 2); gondola('gond_choc', CHOC, 'box', 3); gondola('gond_book', None, 'book', 4)
    def wallshelf(name, pal, kind, seed, frame='gloss_white'):
        g = W.proto(name); r = random.Random(seed); g.rbox(frame, -1.2, 0, 0, 1.2, .35, .42, .01); g.rbox(frame, -1.2, .35, 0, 1.2, 2.5, .04, .006); g.rbox(frame, -1.2, 2.42, 0, 1.2, 2.62, .44, .012); g.box('emit_soft', -1.14, 2.415, .1, 1.14, 2.42, .36, faces='y')
        for s in (-1, 1): g.rbox(frame, s * 1.18 - .02, .35, 0, s * 1.18 + .02, 2.45, .4, .006)
        for lv in range(5):
            y = .37 + lv * .41; g.rbox('glass_rail' if lv else frame, -1.15, y - .02, .04, 1.15, y - .005, .38, .002)
            g.box('emit_warm', -1.12, y - .0225, .045, 1.12, y - .0205, .06, faces='yZ') if lv else None
            shelf_goods(g, r, -1.14, 1.14, y - .004, .2, .2, .3, pal, kind)
        g.collide(-1.2, 0, 0, 1.2, 2.5, .44)
    wallshelf('wall_cosm', COSM, 'mix', 11); wallshelf('wall_perf', GOLDS + COSM, 'bottle', 12); wallshelf('wall_spir', SPIR, 'bottle', 13, 'wood_dark'); wallshelf('wall_book', None, 'book', 14, 'wood_oak'); wallshelf('wall_choc', CHOC, 'box', 15)
    g = W.proto('island'); r = random.Random(21); g.lathe('gloss_white', [(0, 0), (.72, 0), (.72, .1), (.66, .12), (.66, .82), (.8, .86), (.8, .9), (0, .9)], 36); g.lathe('emit_warm', [(.79, .855), (.68, .83)], 36)
    for ring, rad, yy in ((14, .62, .9), (9, .4, 1.02), (1, 0, 1.2)):
        if rad: pass
        if yy > .9: g.cyl('gloss_white', 0, .9, 0, rad + .1, yy, 28)
        for k in range(ring):
            a = k * 2 * math.pi / ring
            with g.at(rad * math.sin(a), yy, rad * math.cos(a), a), g.tint(r.choice(GOLDS + COSM)): h = r.uniform(.1, .2); g.rbox('vc_gloss', -.035, 0, -.025, .035, h * .7, .025, .006); g.cyl('vc_metal', 0, h * .7, 0, .016, h, 8)
    g.collide(-.7, 0, -.7, .7, 1.1, .7)
    g = W.proto('till'); g.rbox('gloss_white', -1.1, 0, -.35, 1.1, .95, .35, .02); g.rbox('wood_dark', -1.15, .95, -.4, 1.15, 1.0, .4, .01); g.rbox('emit_warm', -1.0, .06, .351, 1.0, .075, .355, .001); screen(g, -.5, 1.22, -.05, .36, .24, 8, 'screen_app', ry=math.pi); g.rbox('metal_black', -.55, 1.0, -.1, -.45, 1.12, 0, .01); g.rbox('metal_black', .1, 1.0, .1, .2, 1.05, .26, .006); g.collide(-1.15, 0, -.4, 1.15, 1, .4)
    g = W.proto('cloth_rail'); r = random.Random(5)
    for s in (-1, 1): g.rod('metal_black', (s * .7, 0, 0), (s * .7, 1.45, 0), .014, 8); g.rbox('metal_black', s * .7 - .02, 0, -.25, s * .7 + .02, .03, .25, .006)
    g.rod('metal_black', (-.7, 1.45, 0), (.7, 1.45, 0), .014, 8); tone = [(.12, .13, .16), (.75, .7, .6), (.25, .3, .4), (.55, .5, .42), (.9, .88, .84)]
    for k in range(18):
        with g.at(-.62 + k * .073, 0, 0), g.tint(r.choice(tone)): L = r.uniform(.6, .95); g.extrude('vc', [(-.2, 1.34), (0, 1.41), (.2, 1.34), (.23, 1.3), (.2, 1.4 - L), (-.2, 1.4 - L), (-.23, 1.3)], -.018, .018, crease=20)
    g.collide(-.75, 0, -.25, .75, 1.5, .25)
    g = W.proto('plinth'); g.rbox('floor_marble', -.4, 0, -.4, .4, .8, .4, .01); r = random.Random(3)
    with g.tint((.42, .23, .13)): # handbag
        g.extrude('leather_tan', [(-.07, .8), (.07, .8), (.045, 1.0), (.03, 1.03), (-.03, 1.03), (-.045, 1.0)], -.16, .16, crease=40)
    for s in (-1, 1): g.tube('leather_tan', [(.08 * math.cos(t), 1.03 + .13 * math.sin(t), s * .025) for t in np.linspace(0, math.pi, 12)], .007, 6)
    g.rbox('gold', -.02, .95, .05, .02, .98, .058, .003); g.collide(-.4, 0, -.4, .4, 1.1, .4)
    g = W.proto('vitrine'); g.rbox('wood_dark', -.6, 0, -.3, .6, .85, .3, .01); g.box('glass', -.58, .85, -.28, .58, 1.15, .28, faces='xXzZY'); g.rbox('fabric_sand', -.55, .85, -.25, .55, .87, .25, .005)
    for k in range(8):
        with g.at(-.45 + k * .128, .87, .05 * (k % 2)): g.lathe('gold' if k % 3 else 'chrome', [(.024, .01), (.028, .02), (.024, .03)], 16); g.cyl('gloss_black', 0, .012, 0, .022, .03, 16)
    g.box('emit_warm', -.55, 1.135, -.27, .55, 1.145, -.255, faces='yZ'); g.collide(-.6, 0, -.3, .6, 1.15, .3)
    # --- cafe
    g = W.proto('cafebar'); L = 3.0
    g.rbox('wood_panel', -L, 0, .28, L, 1.05, .34, .008); g.rbox('metal_black', -L, 0, -.4, L, .1, .3, .005); g.rbox('floor_marble', -L - .05, 1.05, -.42, L + .05, 1.1, .42, .012); g.rbox('gloss_white', -L, .1, -.4, -L + .05, 1.05, .3, .005); g.rbox('gloss_white', L - .05, .1, -.4, L, 1.05, .3, .005)
    g.rbox('emit_warm', -L + .05, 1.03, .345, L - .05, 1.045, .35, .001)
    for x in np.arange(-L + .12, L, .16): g.rbox('wood_panel', x - .03, .12, .34, x + .03, 1.0, .365, .006)
    with g.at(-1.7, 1.1, -.05):  # pastry case
        g.rbox('steel', -.85, 0, -.32, .85, .05, .32, .006); g.box('glass', -.85, .05, .3, .85, .5, .31, faces='zZ'); g.box('glass', -.85, .5, -.3, .85, .51, .31, faces='yY'); g.box('emit_warm', -.8, .485, .2, .8, .495, .24, faces='y'); rr = random.Random(9)
        for lv in (.06, .28):
            g.rbox('glass_rail', -.83, lv - .008, -.28, .83, lv, .28, .002)
            for k in range(8):      # trays of croissants, buns, tarts and slices of cake
                x = -.72 + k * .205; kind = (k + (lv > .1) * 3) % 4; g.rbox('gloss_white', x - .09, lv, -.24, x + .09, lv + .008, .24, .003)
                for q in range(4):
                    z = -.18 + q * .12
                    if kind == 0:
                        with g.tint((.5, .25, .07)): [g.sphere('vc', x + .048 * t, lv + .03, z + .016 * t * t, .026 - .011 * abs(t), 8, 6, .85) for t in (-1, -.5, 0, .5, 1)]
                    elif kind == 1:
                        with g.tint((.42, .19, .05)): g.sphere('vc', x, lv + .026, z, .046, 12, 8, .66)
                        with g.tint((.75, .66, .5)): g.cyl('vc', x, lv + .05, z, .02, lv + .058, 10)
                    elif kind == 2:
                        with g.tint((.55, .33, .13)): g.cyl('vc', x, lv + .008, z, .036, lv + .03, 14, r1=.044)
                        with g.tint(rr.choice([(.4, .02, .03), (.75, .5, .08), (.05, .04, .12)])): g.sphere('vc_gloss', x, lv + .032, z, .036, 12, 6, .4)
                    else:
                        for h, c in ((.0, (.12, .05, .025)), (.022, (.75, .68, .58)), (.03, (.12, .05, .025)), (.052, (.72, .1, .12) if lv > .1 else (.75, .68, .58))):
                            with g.tint(c): g.box('vc', x - .055, lv + .008 + h, z - .034, x + .055, lv + .03 + h, z + .034, faces='xXzZY')
    with g.at(.4, 1.1, -.1):  # espresso machine
        g.rbox('chrome', -.42, .06, -.22, .42, .42, .22, .03); g.rbox('metal_black', -.4, .0, -.2, .4, .06, .26, .01); g.rbox('wood_dark', -.42, .42, -.2, .42, .45, .2, .01)
        for x in (-.22, .0, .22): g.cyl('chrome', x, .2, .25, .035, .28, 14); g.rod('wood_dark', (x, .23, .28), (x, .2, .42), .014, 8)
        for k in range(8): g.cyl('gloss_white', -.35 + k * .1, .45, 0, .035, .51, 12, r1=.042)
    for k in range(5): g.cyl('gloss_white', 1.3 + k * .09, 1.1, -.2, .035, 1.24, 12, r1=.042)
    screen(g, 1.9, 1.3, 0, .34, .24, 8, 'screen_app', ry=math.pi); g.collide(-L, 0, -.42, L, 1.1, .42)
    g = W.proto('backbar'); r = random.Random(33); g.rbox('wood_dark', -2.6, 0, 0, 2.6, .9, .5, .01); g.rbox('floor_marble', -2.6, .9, 0, 2.6, .94, .52, .008); g.rbox('wood_dark', -2.6, .94, 0, 2.6, 2.6, .04, .006)
    for y in (1.35, 1.75, 2.15): g.rbox('wood_oak', -2.5, y - .03, .04, 2.5, y, .28, .005); g.box('emit_warm', -2.45, y - .034, .05, 2.45, y - .031, .07, faces='yZ'); shelf_goods(g, r, -2.45, 2.45, y, .15, .16, .26, SPIR + [(.95, .95, .93)] * 3, 'bottle')
    g.rbox('steel', -2.2, .94, .08, -1.5, 1.3, .45, .02); g.rbox('metal_black', 1.5, .94, .08, 2.1, 1.28, .45, .02); g.collide(-2.6, 0, 0, 2.6, 2.5, .52)
    # --- restaurant booth sofa, office
    g = W.proto('booth_sofa'); g.rbox('leather_tan', -.8, .12, -.55, .8, .44, .12, .05); g.rbox('leather_tan', -.8, .3, -.62, .8, 1.05, -.42, .06); g.rbox('wood_dark', -.8, 0, -.6, .8, .12, .05, .008)
    for k in range(7): g.rbox('leather_tan', -.79 + k * .226, .48, -.44, -.575 + k * .226, 1.0, -.38, .03)
    g.collide(-.8, 0, -.62, .8, 1.05, .1)
    g = W.proto('booth_table'); g.rbox('wood_oak', -.65, .72, -.4, .65, .76, .4, .012); g.cyl('metal_black', 0, 0, 0, .25, .02, 24); g.cyl('metal_black', 0, .02, 0, .035, .72, 12); g.collide(-.65, 0, -.4, .65, .78, .4)
    g = W.proto('desk'); g.rbox('wood_oak', -.8, .71, -.4, .8, .74, .4, .008)
    for s in (-1, 1): g.rbox('metal_white', s * .76 - .025, 0, -.36, s * .76 + .025, .71, -.31, .004); g.rbox('metal_white', s * .76 - .025, 0, .31, s * .76 + .025, .71, .36, .004)
    for s in (-.29, .29): screen(g, s, 1.02, -.12, .54, .32, 0, 'screen_app', ry=-s * .5); g.rbox('metal_black', s - .02, .74, -.18, s + .02, .95, -.15, .004)
    g.rbox('plastic_black', -.22, .74, .1, .22, .755, .24, .004); g.rbox('plastic_white', .5, .74, .0, .72, .76, .3, .002); g.cyl('gloss_white', -.55, .74, .12, .04, .84, 14); g.rbox('metal_white', .38, .05, -.3, .72, .62, .25, .01); g.collide(-.8, 0, -.4, .8, 1.1, .4)
    g = W.proto('officechair'); g.rbox('fabric_grey', -.25, .44, -.24, .25, .52, .26, .035)
    with g.at(0, .75, -.25, 0, -.12): g.rbox('fabric_grey', -.22, -.2, -.035, .22, .32, .035, .035)
    g.cyl('chrome', 0, .1, 0, .028, .44, 10); g.rbox('metal_black', -.03, .45, -.28, .03, .8, -.24, .01)
    for k in range(5):
        a = k * 2 * math.pi / 5; g.rod('metal_black', (0, .11, 0), (.28 * math.sin(a), .07, .28 * math.cos(a)), .018, 6); g.sphere('plastic_black', .29 * math.sin(a), .03, .29 * math.cos(a), .03, 8, 6)
    g.collide(-.25, 0, -.28, .25, .9, .26)
    g = W.proto('cabinet'); g.rbox('metal_white', -.45, 0, -.22, .45, 1.9, .22, .01)
    for s in (-1, 1): g.rbox('panel_grey', s * .224 - .215, .06, .22, s * .224 + .215, 1.86, .228, .004); g.rbox('chrome', s * .04 - .008, .9, .228, s * .04 + .008, 1.1, .25, .004)
    g.collide(-.45, 0, -.22, .45, 1.9, .23)
    g = W.proto('locker')
    for k in range(4): x = -.6 + k * .3; g.rbox('paint_teal' if k % 2 else 'metal_white', x + .004, 0, -.25, x + .296, 1.85, .25, .008); g.rbox('metal_black', x + .23, .95, .25, x + .25, 1.05, .258, .003)
    g.collide(-.6, 0, -.25, .6, 1.85, .25)
    g = W.proto('rack')      # server rack
    g.rbox('metal_black', -.3, 0, -.45, .3, 2.05, .45, .01); r = random.Random(8)
    for k in range(18): y = .12 + k * .104; g.rbox('gloss_black', -.27, y, .45, .27, y + .09, .456, .002); [g.box(r.choice(['emit_green', 'emit_blue', 'emit_amber']), -.24 + j * .03, y + .04, .4565, -.23 + j * .03, y + .05, .458, faces='Z') for j in range(r.randint(1, 6))]
    g.collide(-.3, 0, -.45, .3, 2.05, .45)
    # --- luggage (tinted by instance colour through vertex colour material)
    def case(name, w, h, d, ribs=7):
        g = W.proto(name)
        with g.tint((1, 1, 1)):
            g.rbox('case', -w / 2, .055, -d / 2, w / 2, .055 + h, d / 2, .035)
            for k in range(ribs):
                x = -w / 2 + .05 + k * (w - .1) / (ribs - 1)
                for s in (-1, 1): g.rbox('case', x - .011, .1, s * d / 2 - .006, x + .011, .01 + h, s * d / 2 + .006, .005)
        g.box('metal_black', -w / 2 - .001, .05, -.006, w / 2 + .001, .058 + h, .006, faces='xXY')
        for sx in (-1, 1):
            for sz in (-1, 1): g.rod('rubber', (sx * (w / 2 - .045) - .013, .026, sz * (d / 2 - .035)), (sx * (w / 2 - .045) + .013, .026, sz * (d / 2 - .035)), .026, 10); g.rbox('plastic_black', sx * (w / 2 - .045) - .02, .03, sz * (d / 2 - .035) - .02, sx * (w / 2 - .045) + .02, .06, sz * (d / 2 - .035) + .02, .005)
        g.rbox('plastic_black', -.09, .055 + h, -.012, .09, .08 + h, .012, .008)
    case('case_l', .5, .72, .3); case('case_m', .42, .58, .26); case('case_s', .36, .48, .22, 6)
    g = W.proto('case_handle')     # telescopic handle for rolled cases, origin at the case top
    for s in (-1, 1): g.rod('aluminium', (s * .1, 0, 0), (s * .1, .46, 0), .008, 6, caps=False)
    g.rbox('plastic_black', -.125, .45, -.018, .125, .485, .018, .012)
    g = W.proto('duffel')
    with g.tint((1, 1, 1)): g.lathe  # noqa
    with g.at(0, .17, 0, 0, 0, math.pi / 2), g.tint((1, 1, 1)): g.lathe('case_soft', [(0, -.29), (.1, -.285), (.15, -.26), (.165, -.2), (.17, 0), (.165, .2), (.15, .26), (.1, .285), (0, .29)], 20, crease=60)
    for s in (-1, 1): g.tube('plastic_black', [(.1 * math.cos(t), .3 + .13 * math.sin(t), s * .05) for t in np.linspace(0, math.pi, 10)], .009, 6)
    # --- cone, wet floor sign, fire hose etc.
    g = W.proto('cone'); g.rbox('rubber', -.2, 0, -.2, .2, .03, .2, .01); g.lathe('paint_orange', [(.15, .03), (.025, .7), (0, .7)], 18); g.lathe('mark_white', [(.1165, .22), (.081, .42)], 18)
    g.collide(-.15, 0, -.15, .15, .6, .15, 1)

def read_glb(path):
    """Minimal reader for uncompressed GLB (Poly Haven props, converted by assets/convert.mjs)."""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); o = 20 + n + 8
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; dt = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a['componentType']]; k = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a['type']]
        st = v.get('byteStride') or dt().nbytes * k; s = o + v.get('byteOffset', 0) + a.get('byteOffset', 0); raw = np.frombuffer(b, np.uint8, count=(a['count'] - 1) * st + dt().nbytes * k, offset=s)
        q = np.lib.stride_tricks.as_strided(raw, (a['count'], dt().nbytes * k), (st, 1)).copy().view(dt).reshape(a['count'], k).astype(float)
        if a.get('normalized'): q = q / np.iinfo(dt).max
        return q
    out = []
    def walk(ni, M):
        nd = j['nodes'][ni]; T = np.eye(4)
        if 'matrix' in nd: T = np.array(nd['matrix'], float).reshape(4, 4).T
        else:
            if 'scale' in nd: T = np.diag([*nd['scale'], 1.0])
            if 'rotation' in nd:
                x, y, z, w = nd['rotation']; R = np.eye(4); R[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]; T = R @ T
            if 'translation' in nd: T = trans(*nd['translation']) @ T
        W_ = M @ T
        if 'mesh' in nd:
            for pr in j['meshes'][nd['mesh']]['primitives']:
                p = acc(pr['attributes']['POSITION']); idx = acc(pr['indices'])[:, 0].astype(int) if 'indices' in pr else np.arange(len(p)); mt = j['materials'][pr['material']]
                out.append((W_, p, acc(pr['attributes']['NORMAL']), acc(pr['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in pr['attributes'] else np.zeros((len(p), 2)), idx, mt))
        for c in nd.get('children', []): walk(c, W_)
    for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    return out

PH = {}  # material name -> average albedo, filled by load_ph
def load_ph(W, folder):
    """Register converted Poly Haven models as prototypes 'ph.<id>' with material names '<id>#<k>'."""
    cols = json.load(open(folder + '/avg.json'))
    for f in sorted(glob.glob(folder + '/*.glb')):
        name = os.path.basename(f)[:-4]; g = W.proto('ph.' + name); lo = np.full(3, 1e9); hi = -lo
        turn = np.diag([-1., 1., -1., 1.]) if name.split('.')[0] in ('chair', 'sofa', 'stool') else np.eye(4)      # these come with their back towards +z; ours face +z
        for k, (M, p, n, u, idx, mt) in enumerate(read_glb(f)):
            M = turn @ M
            mat = f"ph:{mt['name']}"; PH[mat] = cols.get(mt['name'], [.5, .5, .5])
            with g.at(m=M): g._emit(mat, p, n, u, idx)
            q = p @ M[:3, :3].T + M[:3, 3]; lo = np.minimum(lo, q.min(0)); hi = np.maximum(hi, q.max(0))
        W.meta.setdefault('dims', {})[name] = [lo.round(3).tolist(), hi.round(3).tolist()]
        shrink = .55 if name.startswith('plant') else .95; c = (lo + hi) / 2; h = (hi - lo) / 2 * shrink
        g.collide(c[0] - h[0], 0, c[2] - h[2], c[0] + h[0], min(hi[1], 1.6), c[2] + h[2])
