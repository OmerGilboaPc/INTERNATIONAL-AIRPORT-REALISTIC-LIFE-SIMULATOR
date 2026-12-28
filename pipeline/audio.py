"""All sound for the game. Speech: Kokoro-82M (Apache-2.0). Everything else is synthesised here with numpy, so there are no third party recordings.
   python audio.py voices MODELS_DIR | walla MODELS_DIR | sfx        output: public/assets/audio"""
import sys, os, json, hashlib, subprocess, zlib
import numpy as np
from scipy import signal
from lines import *
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'assets', 'audio'); SR = 44100
rng = np.random.default_rng(7)

def save(name, x, sr=SR, kb=64):
    p = os.path.join(OUT, name + '.mp3'); os.makedirs(os.path.dirname(p), exist_ok=True); x = np.asarray(x, np.float32); ch = 1 if x.ndim == 1 else x.shape[1]
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', str(ch), '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{kb}k', '-map_metadata', '-1', p], input=x.tobytes(), check=True)
def norm(x, peak=.8): return x * (peak / max(1e-9, np.abs(x).max()))
def band(x, lo, hi, sr=SR, o=2): return signal.sosfilt(signal.butter(o, [lo, hi], 'band', fs=sr, output='sos'), x, axis=0)
def low(x, f, sr=SR, o=2): return signal.sosfilt(signal.butter(o, f, 'low', fs=sr, output='sos'), x, axis=0)
def high(x, f, sr=SR, o=2): return signal.sosfilt(signal.butter(o, f, 'high', fs=sr, output='sos'), x, axis=0)
def trim(x, sr, th=.006, pre=.02, post=.05):
    e = np.abs(x) > th
    if not e.any(): return x
    i = max(0, np.argmax(e) - int(pre * sr)); j = min(len(x), len(x) - np.argmax(e[::-1]) + int(post * sr)); y = x[i:j].copy(); n = min(len(y) // 4, int(.008 * sr)); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); return y
def key(t, k): return hashlib.md5((k + '|' + t).encode()).hexdigest()[:10]

# ---- speech
F = ['af_heart', 'af_bella', 'bf_emma', 'bf_isabella', 'af_sarah', 'af_nova', 'bf_alice']; M = ['am_michael', 'bm_george', 'am_fenrir', 'bm_fable', 'am_puck', 'bm_lewis', 'am_eric']
def pick(pool, t): return pool[zlib.crc32(t.encode()) % len(pool)]
def engine(d):
    from kokoro_onnx import Kokoro; import onnxruntime as ort; so = ort.SessionOptions(); so.intra_op_num_threads = 1
    k = Kokoro.from_session(ort.InferenceSession(os.path.join(d, 'kokoro-v1.0.onnx'), so, providers=['CPUExecutionProvider']), os.path.join(d, 'voices-v1.0.bin'))
    return lambda t, v, sp=1.0, lang=None: k.create(t, voice=v, speed=sp, lang=lang or ('en-gb' if v[0] == 'b' else 'en-us'))[0]
def cabin_fx(x, sr): return norm(np.tanh(band(x, 380, 3600, sr) * 5) * .5, .75)
def pa_fx(x, sr): y = band(x, 220, 6200, sr); return norm(np.tanh(y * 4.2) * .5, .8)
def jobs():
    J = []
    for g, l in LINES.items():
        for t0 in l:
            for t in expand(t0):
                for sx, pool in (('f', F), ('m', M)):
                    if g == 'captain': v = 'bm_george' if sx == 'm' else 'bf_isabella'
                    elif g == 'crew': v = 'bf_emma' if sx == 'f' else 'am_michael'
                    else: v = pick(pool, t0 + g)
                    if g in ('captain', 'crew') and '{city}' in t0 and sx == 'm': continue
                    J.append(('v/' + key(t, sx), spoken(t), v, 1.04 if g in ('flying', 'late', 'greeter', 'landed') else 1.0, 'cabin' if g == 'captain' and t0 != LINES['captain'][0] or g == 'crew' and ('{city}' in t0 or 'exits' in t0) else '', t, sx))
    P = 'bf_emma'; pa = lambda n, t, s=.94: J.append(('pa/' + n, t, P, s, 'pa', None, 'pa'))
    for i, a in enumerate(AIR): pa(f'al{i}', a + ' flight,')
    for i, n in enumerate(NUM): pa(f'd{i}', n + ','); pa(f'e{i}', n + '.')
    for c in CITY: pa('to_' + c.replace(' ', '').lower().replace('ã', 'a'), 'to ' + spoken(c) + ','); pa('from_' + c.replace(' ', '').lower().replace('ã', 'a'), 'from ' + spoken(c) + ',')
    for i, g in enumerate(GATE): pa(f'board{i}', f'is now boarding at gate {spoken(g)}. Please have your boarding pass and passport ready.'); pa(f'last{i}', f'Please go to gate {spoken(g)} immediately. The gate is about to close.')
    for i in (1, 2, 3): pa(f'belt{i}', f'has landed. Baggage will be on belt {NUM[i]}.')
    pa('final', 'This is the final call for')
    for i, t in enumerate(NOTICE): pa(f'n{i}', t)
    return J
def voices(d, part, parts):
    say = engine(d); J = jobs(); n = 0
    for i, (name, t, v, sp, fx, _, _) in enumerate(J):
        if i % parts != part or os.path.exists(os.path.join(OUT, name + '.mp3')): continue
        x = trim(np.asarray(say(t, v, sp)), 24000); x = cabin_fx(x, 24000) if fx == 'cabin' else pa_fx(x, 24000) if fx == 'pa' else norm(x, .8); save(name, x, 24000, 40); n += 1
    print('part', part, 'made', n)
def manifest():
    m = {}
    for name, t, v, sp, fx, text, sx in jobs():
        if text: m.setdefault(text, {})[sx] = name[2:]
    json.dump({'lines': LINES, 'notice': NOTICE, 'clip': m}, open(os.path.join(OUT, '..', '..', '..', 'src', 'data', 'lines.json'), 'w'), ensure_ascii=False, separators=(',', ':')); print(len(m), 'lines')

def ir(t60, sr=SR, bright=5000, pre=.012, seed=1):
    r = np.random.default_rng(seed); n = int(t60 * sr * 1.1); t = np.arange(n) / sr; o = np.zeros((n, 2))
    for lo, hi, k in ((60, 400, 1.15), (400, 1600, 1), (1600, bright, .62)): o += band(r.standard_normal((n, 2)), lo, hi) * np.exp(-6.9 * t / (t60 * k))[:, None]
    o[:int(pre * sr)] = 0; return o / np.sqrt((o ** 2).sum(0)).mean()
def conv(x, h):
    if x.ndim == 1: x = np.stack([x, x], 1)
    return np.stack([signal.fftconvolve(x[:, i], h[:, i]) for i in (0, 1)], 1)
def wrap(x, L):
    n = int(L * SR); o = np.zeros((n,) + x.shape[1:]); 
    for i in range(0, len(x), n): s = x[i:i + n]; o[:len(s)] += s
    return o
PAD = .25
def loop(name, x, kb=64, peak=.7):
    """Periodic signal with run-in and run-out so the decoder's padding never shows at the seam."""
    x = norm(x, peak); p = int(PAD * SR); save('loop/' + name, np.concatenate([x[-p:], x, x[:p]]), SR, kb); LOOPS[name] = round(len(x) / SR, 4)
LOOPS = {}
def shaped(L, f, ch=1, seed=3):
    """Noise with spectrum f(freq) that repeats exactly every L seconds."""
    n = int(L * SR); fr = np.fft.rfftfreq(n, 1 / SR); r = np.random.default_rng(seed); o = []
    for _ in range(ch): o.append(np.fft.irfft(f(np.maximum(fr, 1e-3)) * np.exp(2j * np.pi * r.random(len(fr))) * r.rayleigh(1, len(fr)), n))
    o = np.stack(o, 1) if ch > 1 else o[0]; return o / o.std()
def tone(L, f, a=1, vib=0, vf=.5, ph=0): t = np.arange(int(L * SR)) / SR; f = round(f * L) / L; vf = max(1, round(vf * L)) / L; return a * np.sin(2 * np.pi * f * t + vib * np.sin(2 * np.pi * vf * t + ph) + ph)
def slow(L, sm, seed): return shaped(L, lambda f: (f < sm) * (f > .01) * 1.0, 1, seed)

def walla(d):
    """Crowd murmur: dozens of overlapping conversations in several languages, far away in a large hall."""
    say = engine(d); L = 48; mix = np.zeros((int(L * SR), 2)); T = []
    en = [t.replace('{city}', 'Lisbon').replace('{gate}', 'A2') for k in ('flying', 'landed', 'staff', 'early', 'late', 'greeter', 'barista') for t in LINES[k]] + ['Did you bring the tickets? I put them in the blue bag.', 'We should eat something before we board.', 'No, it was the other terminal last time, I am sure.', 'Call me when you land, all right?', 'Look at that one, it is huge.', 'Yes, two adults, and one bag to check in.']
    for i, t in enumerate(en): T.append((t, (F + M)[i % 14], None))
    T += [(t, v, l) for v, l, ts in (('ef_dora', 'es', ['¿Dónde está la puerta de embarque? No la veo por ninguna parte.', 'Tenemos tiempo para tomar un café antes del vuelo.']), ('em_alex', 'es', ['Espera un momento, voy a preguntar en el mostrador.']), ('ff_siwis', 'fr-fr', ['Je crois que notre avion part dans une heure.', "On peut s'asseoir ici, il y a de la place."]), ('if_sara', 'it', ['Il volo per Roma è in ritardo di venti minuti.', 'Hai preso il passaporto?']), ('im_nicola', 'it', ['Andiamo a prendere qualcosa da bere.'])) for t in ts]
    H = ir(2.1, bright=3600, seed=5); clips = [signal.resample_poly(trim(np.asarray(say(t, v, 1.0, l)), 24000), 147, 80) for t, v, l in T]
    for i in range(210):
        c = clips[(i * 7 + i // 40) % len(clips)]; f = rng.uniform(.94, 1.06); c = np.interp(np.arange(0, len(c) - 1, f), np.arange(len(c)), c); far = rng.uniform(.25, 1); c = low(c, 700 + 2600 * (1 - far) ** 1.5) * rng.uniform(.5, 1) / (.35 + far * 1.5); p = rng.uniform(-.9, .9); s = int(rng.uniform(0, L) * SR); st = np.stack([c * np.sqrt((1 - p) / 2), c * np.sqrt((1 + p) / 2)], 1); y = conv(st, H); y = y * (.35 + far * .75) ; y[:len(st)] += st * (1 - far) * .55; idx = (np.arange(len(y)) + s) % len(mix); np.add.at(mix, idx, y)
    mix /= mix.std(); hv = shaped(L, lambda f: 1 / (1 + (f / 110) ** 1.6) * (f > 28), 2, 8) * .20; cl = np.zeros_like(mix)
    for i in range(26):       # cups, trays, luggage handles
        n = int(.5 * SR); t = np.arange(n) / SR; fs = rng.uniform(1800, 4600); c = sum(np.sin(2 * np.pi * fs * k * t + rng.uniform(0, 6)) * np.exp(-t * rng.uniform(18, 40) * k) for k in (1, 2.31, 3.7)) if i % 2 else band(rng.standard_normal(n), 300, 1800) * np.exp(-t * 38); p = rng.uniform(0, 1); y = conv(np.stack([c * p, c * (1 - p)], 1) * rng.uniform(.2, .8), H); np.add.at(cl, (np.arange(len(y)) + int(rng.uniform(0, L) * SR)) % len(cl), y)
    loop('hall', mix * .8 + hv + cl / cl.std() * .10, 80, .62)

def sfx():
    global rng; t = lambda s: np.arange(int(s * SR)) / SR; no = lambda s: rng.standard_normal(int(s * SR)); env = lambda x, a, d: x * np.minimum(1, np.arange(len(x)) / SR / a) * np.exp(-np.arange(len(x)) / SR * d)
    def put(o, x, s): i = int(s * SR); o[i:i + len(x)] += x[:len(o) - i]; return o
    for i in range(5):      # footsteps on stone: heel, then sole
        o = np.zeros(int(.34 * SR)); f = rng.uniform(.9, 1.12); put(o, env(band(no(.12), 900 * f, 3800 * f), .0012, 75) * .9, .004); T = t(.14); put(o, np.sin(2 * np.pi * 118 * f * T) * np.exp(-T * 46) * .55, .004); put(o, env(band(no(.12), 420 * f, 2300 * f), .004, 62) * .42, .066 + rng.uniform(0, .02)); put(o, env(band(no(.16), 2400, 7000), .02, 48) * .05, .08); save(f'fx/step{i}', norm(o, .7), SR, 56)
    def bell(fs, d, s): T = t(s); return sum(a * np.sin(2 * np.pi * f * T) * np.exp(-T * d * k) for f, a, k in ((fs, 1, 1), (fs * 2.004, .28, 1.7), (fs * 3.01, .10, 2.6), (fs * 4.2, .04, 4))) * np.minimum(1, T / .006)
    o = np.zeros(int(3.2 * SR)); [put(o, bell(f, 2.3, 2.4) * .7, s) for f, s in ((523.25, 0), (659.25, .36), (783.99, .72))]; save('fx/chime', norm(o, .62), SR, 64)
    o = np.zeros(int(1.9 * SR)); put(o, bell(587.3, 3.2, 1.4), 0); put(o, bell(466.2, 3.0, 1.4), .42); save('fx/chime2', norm(o, .55), SR, 56); save('fx/ding', norm(bell(988, 3.4, 1.4), .5), SR, 56)
    bp = lambda f, s, d=0: np.sign(np.sin(2 * np.pi * f * t(s))) * .25 * np.minimum(1, np.minimum(t(s) / .003, (s - t(s)) / .006)) + np.sin(2 * np.pi * f * t(s)) * .7 * np.minimum(1, np.minimum(t(s) / .003, (s - t(s)) / .006))
    save('fx/beep', norm(low(np.concatenate([bp(1960, .085), np.zeros(1500)]), 7000), .4), SR, 48); save('fx/deny', norm(low(np.concatenate([bp(330, .13), np.zeros(2600), bp(262, .24)]), 3000), .45), SR, 48); save('fx/alarm', norm(low(np.concatenate([np.concatenate([bp(1480, .11), np.zeros(2400)]) for _ in range(3)]), 6000), .42), SR, 48)
    T = t(1.15); w = np.sin(np.pi * np.clip(T / 1.0, 0, 1)) ** .6; o = band(no(1.15), 260, 1500) * w * .5 + np.sin(2 * np.pi * (92 + 60 * w) * T) * w * .16; put(o, env(low(no(.2), 420), .002, 34) * 1.4, .93); save('fx/slide', norm(o, .5), SR, 56)
    o = np.zeros(int(.7 * SR)); put(o, env(band(no(.08), 1500, 6000), .0006, 130) * .8, 0); put(o, env(low(no(.22), 520), .002, 30) * 1.1, .03); put(o, env(band(no(.3), 300, 1100), .05, 12) * .16, .06); save('fx/latch', norm(o, .55), SR, 56)
    o = np.zeros(int(.62 * SR)); T = t(.5); put(o, env(low(no(.5), 210, o=3), .003, 15) * 2.4, .01); put(o, np.sin(2 * np.pi * 68 * T) * np.exp(-T * 17) * .5, .01); put(o, env(band(no(.1), 900, 4200), .001, 90) * .35, .0); save('fx/thud', norm(o, .8), SR, 56)
    o2 = np.zeros(int(.8 * SR)); put(o2, env(band(no(.08), 1200, 5200), .001, 110) * .35, 0); put(o2, o[:int(.5 * SR)] * .9, .045); put(o2, env(band(no(.1), 700, 2400), .001, 70) * .3, .06); save('fx/cardoor', norm(o2, .7), SR, 56)
    o = np.zeros(int(1.5 * SR)); T = t(1.25); put(o, band(no(1.25), 700, 5200) * (np.sin(2 * np.pi * 21 * T) > -.2) * .4 + np.sin(2 * np.pi * 186 * T) * .18 * (np.sin(2 * np.pi * 21 * T) > 0), .06); put(o, env(band(no(.1), 1400, 7000), .001, 60) * 1.3, 1.33); save('fx/print', norm(o, .36), SR, 56)
    o = np.zeros(int(.9 * SR)); put(o, bp(2350, .07) * .5, 0); put(o, env(low(no(.3), 700), .002, 26) * .9, .22); put(o, bell(3100, 16, .4) * .2, .22); save('fx/till', norm(o, .5), SR, 56); o = np.zeros(int(.4 * SR)); put(o, env(low(no(.25), 380), .001, 32) * 1.6, .02); put(o, env(band(no(.05), 1800, 5000), .001, 170) * .3, .02); save('fx/stamp', norm(o, .7), SR, 48)
    T = t(.75); w = np.sin(np.pi * np.clip(T / .62, 0, 1)); o = np.sin(2 * np.pi * np.cumsum(210 + 260 * w) / SR) * w * .22 + band(no(.75), 900, 3600) * w * .12; put(o, env(low(no(.15), 700), .002, 45) * .6, .56); save('fx/gate', norm(o, .42), SR, 48)
    o = np.zeros(int(.9 * SR)); put(o, env(low(no(.6), 420), .002, 9) * 1.8, 0); put(o, env(band(no(.5), 700, 3500), .002, 18) * .8, .01); [put(o, bell(f, 14, .6) * .13, .01) for f in (412, 873, 1390)]; save('fx/bump', norm(o, .75), SR, 56); o = np.zeros(int(.36 * SR)); put(o, env(low(no(.3), 300), .002, 26) * 1.6, 0); put(o, env(band(no(.12), 800, 3200), .001, 60) * .7, .004); save('fx/land', norm(o, .65), SR, 48)
    T = t(.5); save('fx/drink', norm(env(band(no(.5), 500, 2600), .06, 8) * (1 + .7 * np.sin(2 * np.pi * 17 * T)), .16), SR, 48); T = t(1.1); o = np.zeros(int(1.4 * SR)); [put(o, bell(f, 11, .7) * a, s) for f, a, s in ((2640, .7, 0), (3420, .4, .02), (2110, .35, .31))]; save('fx/cup', norm(o, .3), SR, 48)
    # loops ------------------------------------------------------------
    L = 24; x = shaped(L, lambda f: 1 / (1 + (f / 170) ** 1.25) * (f > 25), 2, 11); g = 1 + .32 * np.clip(slow(L, .35, 12), -2, 2); x = x * g[:, None]; far = low(shaped(L, lambda f: 1 / (1 + (f / 90) ** 2) * (f > 30), 2, 13), 260) * (.7 + .3 * np.clip(slow(L, .12, 14), -1.5, 2))[:, None]; b = np.zeros_like(x)
    for i in range(15):      # small birds
        s0 = rng.uniform(0, L - 2); p = rng.uniform(.1, .9); a = rng.uniform(.25, 1); base = rng.uniform(2900, 5200)
        for k in range(rng.integers(2, 7)): n = int(rng.uniform(.045, .11) * SR); tt = np.arange(n) / n; ph = np.cumsum(base * (1 + rng.uniform(-.22, .22) * tt + .06 * np.sin(tt * 9))) / SR; c = np.sin(2 * np.pi * ph) * np.sin(np.pi * tt) ** 1.3 * a; i0 = int((s0 + k * rng.uniform(.10, .17)) * SR); b[i0:i0 + n, 0] += c * (1 - p); b[i0:i0 + n, 1] += c * p
    b = wrap(conv(b, ir(.9, bright=6500, seed=9)) * .8, L) + b * .5; loop('outside', x * .30 + far * .35 + b * .42, 80, .55)
    L = 12; x = shaped(L, lambda f: (1 / (1 + (f / 260) ** 1.1) + .16 * np.exp(-((f - 1900) / 1500) ** 2)) * (f > 30), 2, 21); x += (tone(L, 400, .10) + tone(L, 800, .05) + tone(L, 1200, .03))[:, None]; loop('cabin', x, 64, .5)       # packs and equipment cooling on the ground
    x = shaped(L, lambda f: (1 / (1 + (f / 210) ** 1.45) + .05 * np.exp(-((f - 700) / 500) ** 2)) * (f > 28), 2, 22); x *= (1 + .05 * slow(L, .4, 23))[:, None]; x += (tone(L, 87, .28, .5, .2) + tone(L, 174, .10, .5, .3, 1) + tone(L, 89.5, .2, .4, .25, 2))[:, None]; loop('cruise', x, 80, .62)
    L = 8; w = sum(tone(L, f, a, .8, v, p) for f, a, v, p in ((1430, .30, .7, 0), (2860, .16, .9, 1), (3960, .13, .5, 2), (5210, .06, .6, 3), (715, .16, .4, 1.4))) * (1 + .12 * slow(L, 2, 31)); x = shaped(L, lambda f: (1 / (1 + (f / 420) ** 1.1) + .30 * np.exp(-((f - 2600) / 1300) ** 2)) * (f > 35), 1, 32); loop('idle', x * .55 + w * 1.05, 64, .6)
    x = shaped(L, lambda f: (f / 130) ** .9 / (1 + (f / 170) ** 2.15) * (f > 24), 1, 33); cr = np.clip(slow(L, 14, 34), 0, 4) ** 2 * .16; x = x * (1 + cr) + .22 * shaped(L, lambda f: np.exp(-((f - 1500) / 1100) ** 2), 1, 35); saw = sum(tone(L, 74 * k, .085 / k ** .35 * (1 + .6 * np.sin(k * 5)), .6, .6, k) for k in range(2, 26)); loop('roar', x + saw * .8, 64, .72)
    L = 4; e = sum(tone(L, 33 * k, a, .5, 1.5, k) for k, a in ((1, .5), (2, .8), (3, .35), (4, .4), (6, .22), (8, .12))) ; loop('car', shaped(L, lambda f: 1 / (1 + (f / 640) ** 1.5) * (f > 60) * (1 + 1.6 * np.exp(-((f - 900) / 420) ** 2)), 1, 41) * .55 + e * .35, 56, .6); d = np.maximum(0, tone(L, 23, 1)) ** 5; e = sum(tone(L, 23 * k, a, .4, 2, k) for k, a in ((1, .7), (2, 1), (3, .6), (4, .5), (5, .35), (7, .2), (9, .15))); loop('truck', e * .5 + shaped(L, lambda f: 1 / (1 + (f / 900) ** 1.2) * (f > 90), 1, 42) * (.22 + .75 * d), 56, .65)
    x = shaped(L, lambda f: np.exp(-((f - 330) / 260) ** 2) + .35 / (1 + (f / 1500) ** 2) * (f > 70), 1, 43) * (1 + .25 * slow(L, 18, 44)); c = np.zeros(int(L * SR)); [put(c, env(band(no(.09), 700, 3200), .001, 60) * a, i * L / 14 + dd) for i in range(14) for dd, a in ((0, 1.6), (.055, 1.0))]; loop('wheels', x * .55 + c * .8, 56, .55)
    st = np.zeros(int(L * SR)); [put(st, env(band(no(.12), 300, 1600), .006, 34) * .7, i * L / 6) for i in range(6)]; loop('escalator', tone(L, 100, .4) + tone(L, 200, .26, .2, .5) + tone(L, 300, .1) + shaped(L, lambda f: 1 / (1 + (f / 380) ** 1.5) * (f > 50), 1, 45) * .35 + st, 48, .45); loop('belt', tone(L, 50, .3) + tone(L, 100, .4, .3, 1) + shaped(L, lambda f: 1 / (1 + (f / 520) ** 1.4) * (f > 60), 1, 46) * .5 + np.roll(st, 9000) * .5, 48, .5)
    json.dump(LOOPS, open(os.path.join(OUT, 'sfx.json'), 'w'))
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'voices': voices(a[2], int(a[3]) if len(a) > 3 else 0, int(a[4]) if len(a) > 4 else 1)
    elif a[1] == 'manifest': manifest()
    elif a[1] == 'walla': walla(a[2]); p = os.path.join(OUT, 'sfx.json'); m = json.load(open(p)) if os.path.exists(p) else {}; m.update(LOOPS); json.dump(m, open(p, 'w'))
    else: sfx()
