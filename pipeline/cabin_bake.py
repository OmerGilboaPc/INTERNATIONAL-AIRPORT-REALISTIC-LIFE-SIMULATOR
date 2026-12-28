"""Bakes for the aircraft interiors: vertex occlusion for every part and an irradiance volume per cabin."""
import math, sys, time
import bpy
import numpy as np
from cabin import make, write, OUT, LAY
from geo import *
import build
from bake import Scene

def bufs(g, zone): return [(m, b.cat()) for (z, m, _), b in sorted(g.bufs.items()) if z == zone]
def merge(l):
    N = T = 0; P = []; I = []; mm = []
    for m, d in l: P.append(d['p']); I.append(d['i'] + N); N += len(d['p']); n = len(d['i']) // 3; mm.append((m, T, T + n)); T += n
    return np.concatenate(P), np.concatenate(I), mm
def occlude(S, ob, spp):
    """Ambient occlusion averaged per vertex."""
    me = ob.data; c = me.color_attributes.new('ao', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = c; S.mode('lamp'); S.s.world.light_settings.distance = .55; S.s.cycles.samples = spp
    for o in S.s.collection.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    n = len(me.loops); a = np.empty(n * 4, np.float32); c.data.foreach_get('color', a); v = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', v); s = np.bincount(v, a[::4], len(me.vertices)); k = np.bincount(v, minlength=len(me.vertices)); return .30 + .70 * s / np.maximum(k, 1)
def bake(spp=48):
    t = time.time(); g, X = make(); ao = {}; put = lambda zone, l, a: [ao.__setitem__((zone, m), a[o:o + len(d['p'])]) for (m, d), o in zip(l, np.cumsum([0] + [len(d['p']) for _, d in l]))]; which = sys.argv[2] if len(sys.argv) > 2 else 'nw'
    protos = sorted({z for z, _, _ in g.bufs} - {'n', 'w', 'nc', 'wc'})
    for k in 'nw':
        S = Scene(); parts = {}
        for z in (k, k + 'c'): l = bufs(g, z); P, I, mm = merge(l); parts[z] = (l, S.obj(S.mesh(z, P, I, mm)))
        ms = {z: S.mesh(z, *merge(bufs(g, z))) for z in protos}; rot = lambda nm, q: (math.pi if q == 3 and nm == 'cart' else (math.pi if q == 2 else 0))
        for nm, x, z, q in X[k]['inst']: S.obj(ms[nm], trans(x, 0, z) @ (scale(-1, 1, 1) if nm == 'first' and q else np.eye(4)) @ rot_y(rot(nm, q)))
        S.lamps([dict(p=(x, y, z), sx=.26, sy=.9 if p > 1 else .3, w=7.5 * p, c=(1, .90, .78), d=(0, -1, 0), x=(1, 0, 0)) for x, y, z, p in X[k]['lights']]); S.sun((.55, .5, .67)); L = LAY[k]; T = L['T']
        e = np.array([[-300, -T['floor'], 300], [300, -T['floor'], 300], [300, -T['floor'], -300], [-300, -T['floor'], -300]], float); S.obj(S.mesh('ground', e, [0, 1, 2, 0, 2, 3], [('concrete_apron', 0, 2)]))
        for z, (l, ob) in parts.items(): a = occlude(S, ob, spp); put(z, l, a); print(z, 'ao', a.mean().round(3), f'{time.time() - t:.0f}s', flush=True)
        w = T['wid'][10][1]; o = [-w + .12, .12, -L['aft'] - .1]; n = [9 if k == 'n' else 13, 6 if k == 'n' else 7, int((L['aft'] - L['ck']['g0']) / .75) + 2]; hi = [w - .12, L['ceil'] - .06 if k == 'n' else L['ceil'] + .02, -L['ck']['g0'] - .1]; vol = dict(o=o, n=n, d=[(b - a) / (c - 1) for a, b, c in zip(o, hi, n)])
        ob, TW, TH, N = build.probe_object(S, vol); E = {q: S.bake(ob, 'P' + k, TW, TH, 192, q, margin=0)[..., :3].reshape(-1, 3)[:N * 6].reshape(N, 6, 3) for q in ('lamp', 'sky', 'sun')}; build.encode_volume(n, E.get, f'{OUT}/cabin_{k}.bin'); X[k]['vol'] = vol
    S = Scene(); obs = {}      # prototypes stand in their own small room with neighbours in front and behind
    for i, z in enumerate(protos):
        l = bufs(g, z); P, I, mm = merge(l); me = S.mesh(z, P, I, mm); c = np.array([i * 40., 0, 0]); obs[z] = (l, S.obj(me, trans(*c)))
        if z in ('eco3n', 'eco3', 'eco2', 'biz', 'bizw'): n2 = me.copy(); [S.obj(n2, trans(*(c + V(0, 0, q)))) for q in ((-.78, .78) if z[0] == 'e' else (-1.02, 1.02) if z == 'biz' else (-1.5, 1.5))]
        f = np.array([[-4, 0, 4], [4, 0, 4], [4, 0, -4], [-4, 0, -4]], float) + c; S.obj(S.mesh('f' + z, f, [0, 1, 2, 0, 2, 3], [('plaster', 0, 2)]))
    S.lamps([]); S.sun((0, 1, .1))
    for z, (l, ob) in obs.items(): a = occlude(S, ob, spp); put(z, l, a); print(z, a.mean().round(3), flush=True)
    write(g, X, ao); print(f'{time.time() - t:.0f}s')
