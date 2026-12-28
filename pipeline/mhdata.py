"""Reader for the CC0 MakeHuman data: base mesh, morph targets, fitted clothes and hair, rig and weights."""
import gzip, json, os, struct
import numpy as np
T = dict(Float32Array=np.float32, Uint32Array=np.uint32, Int32Array=np.int32, Uint16Array=np.uint16, Int16Array=np.int16, Uint8Array=np.uint8, Int8Array=np.int8, Float64Array=np.float64)
def pack(path):
    b = open(path, 'rb').read()
    if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
    assert b[:4] == b'MHP1'; n = struct.unpack('<I', b[4:8])[0]; h = json.loads(b[8:8 + n]); o = 8 + n
    return h['meta'], {a['name']: np.frombuffer(b, T[a['type']], a['length'], o + a['offset']) for a in h['arrays']}
class Data:
    def __init__(self, assets, mh):
        self.dir = assets; self.meta, self.base = pack(assets + '/base.pack'); self.tm, self.t = pack(assets + '/targets.pack'); self.cat = json.load(open(assets + '/catalog.json'))
        self.rig = json.load(open(mh + '/makehuman/data/rigs/default.mhskel')); self.w = json.load(open(mh + '/makehuman/data/rigs/default_weights.mhw'))['weights']
    def target(self, V, name, w):
        if abs(w) < 1e-4: return
        a, n, s = self.tm['targets'][name]; q = slice(a, a + n); t = self.t
        f = lambda c: np.cumsum((t[c + 'lo'][q].astype(np.uint16) | (t[c + 'hi'][q].astype(np.uint16) << 8)).astype(np.int16).astype(int)) * (s * w)   # delta coded
        i = np.cumsum(t['idx'][q].astype(int)); V[i, 0] += f('x'); V[i, 1] += f('y'); V[i, 2] += f('z')
    def body(self, gender=1., age=.5, weight=.5, muscle=.5, height=.5, prop=.7, race=(0, 0, 1), extra=()):
        """gender 0 female..1 male; age in years; weight/muscle/height 0..1; race (african, asian, caucasian). Returns all base vertices in decimetres."""
        V = self.base['positions'].reshape(-1, 3).astype(np.float64).copy(); has = self.tm['targets']
        G = {'female': 1 - gender, 'male': gender}; A = {'child': max(0, (25 - age) / 13.) if age < 25 else 0, 'old': max(0, (age - 25) / 65.)}; A['child'] = min(1, A['child']); A['young'] = 1 - A['child'] - A['old']
        tri = lambda v, n: {'min' + n: max(0, 1 - 2 * v), 'max' + n: max(0, 2 * v - 1), 'average' + n: 1 - abs(2 * v - 1)}
        M, W, H = tri(muscle, 'muscle'), tri(weight, 'weight'), tri(height, 'height'); P = {'idealproportions': max(0, 2 * prop - 1), 'uncommonproportions': max(0, 1 - 2 * prop)}; R = dict(zip(('african', 'asian', 'caucasian'), race))
        for g, gv in G.items():
            for a, av in A.items():
                for r, rv in R.items():
                    k = f'macrodetails/{r}-{g}-{a}'
                    if k in has: self.target(V, k, gv * av * rv)
                for m, mv in M.items():
                    for w, wv in W.items():
                        q = gv * av * mv * wv; k = f'macrodetails/universal-{g}-{a}-{m}-{w}'
                        if k in has: self.target(V, k, q)
                        for h, hv in H.items():
                            k = f'macrodetails/height/{g}-{a}-{m}-{w}-{h}'
                            if k in has: self.target(V, k, q * hv)
                        for p, pv in P.items():
                            k = f'macrodetails/proportions/{g}-{a}-{m}-{w}-{p}'
                            if k in has: self.target(V, k, q * pv)
        for k, w in extra: self.target(V, k, w)
        return V
    def fit(self, V, file):
        """Fit a proxy (clothes, hair, eyes) to the body; returns vertices, faces (fan triangulated), uv per corner, delete mask, weight refs."""
        m, a = pack(self.dir + '/' + file); r = a['refs'].reshape(-1, 3).astype(int); w = a['weights'].reshape(-1, 3); o = a['offsets'].reshape(-1, 3); sc = []
        for ax, q in enumerate(m['scale']): sc.append(abs(V[int(q[0]), ax] - V[int(q[1]), ax]) / q[2] if q else 1.)
        P = (V[r] * w[..., None]).sum(1) + o * np.array(sc); T, U = tris(a['faceSizes'], a['faceVerts'], a['faceUVs'])
        return dict(v=P, t=T, tu=U, uv=a['uvs'].reshape(-1, 2), refs=r, w=w, dele=a.get('deleteVerts', np.zeros(0, int)).astype(int), meta=m)
def tris(sz, fv, fu):
    sz = sz.astype(int); off = np.concatenate([[0], np.cumsum(sz)[:-1]]).astype(int); T = []; U = []
    for k in range(1, int(sz.max()) - 1):
        q = sz > k + 1; o = off[q]; T.append(np.stack([fv[o], fv[o + k], fv[o + k + 1]], 1)); U.append(np.stack([fu[o], fu[o + k], fu[o + k + 1]], 1))
    return np.concatenate(T).astype(int), np.concatenate(U).astype(int)
