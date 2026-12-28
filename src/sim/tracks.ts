// Paths with speed profiles, and the full arrival / departure movement of an aircraft as a function of time.
export interface Pose { x: number; y: number; z: number; yaw: number; pitch: number; roll: number; v: number; steer: number; }
const wrap = (a: number) => { a %= Math.PI * 2; return a > Math.PI ? a - Math.PI * 2 : a < -Math.PI ? a + Math.PI * 2 : a; };
export interface Way { x: number; z: number; r?: number; v?: number; }        // v: speed limit of the leg that starts here
/** Polyline with rounded corners, resampled, with acceleration limited timing. */
export class Track {
  n: number; X: Float32Array; Z: Float32Array; Y: Float32Array; T: Float32Array; V: Float32Array; ds: number; len: number; time: number; K: Float32Array;
  constructor(w: Way[], o: { v: number; acc?: number; dec?: number; lat?: number; v0?: number; v1?: number; ds?: number }) {
    const P: number[][] = []; const push = (x: number, z: number, v: number, k: number) => P.push([x, z, v, k]); let v = w[0].v ?? o.v; push(w[0].x, w[0].z, v, 0);
    for (let i = 1; i < w.length; i++) { const b = w[i]; if (i === w.length - 1) { push(b.x, b.z, v, 0); break; } const a = w[i - 1], c = w[i + 1]; const ux = b.x - a.x, uz = b.z - a.z, L1 = Math.hypot(ux, uz) || 1e-6, vx = c.x - b.x, vz = c.z - b.z, L2 = Math.hypot(vx, vz) || 1e-6; const d = (ux * vx + uz * vz) / L1 / L2; const th = Math.acos(Math.max(-1, Math.min(1, d))); const nv = b.v ?? v;
      if (th < .01 || th > 3.1) { push(b.x, b.z, nv, 0); v = nv; continue; } let r = b.r ?? 6; const t = Math.min(r * Math.tan(th / 2), L1 * .499, L2 * .499); r = t / Math.tan(th / 2); const lim = Math.min(Math.sqrt((o.lat ?? 1.2) * r), v, 1e9); const n = Math.max(4, Math.ceil(th * r / 1.5)); const s = Math.sign(ux * vz - uz * vx); const p0x = b.x - ux / L1 * t, p0z = b.z - uz / L1 * t; const nx = -uz / L1 * s, nz = ux / L1 * s; const cx = p0x + nx * r, cz = p0z + nz * r; push(p0x, p0z, v, 0); for (let k = 1; k <= n; k++) { const q = th * k / n; push(cx - nx * r * Math.cos(q) + ux / L1 * r * Math.sin(q), cz - nz * r * Math.cos(q) + uz / L1 * r * Math.sin(q), k === n ? nv : lim, 1); P[P.length - 1][2] = k === n ? nv : lim; } P[P.length - n - 1][2] = lim; v = nv; }
    const cum = [0]; for (let i = 1; i < P.length; i++) cum.push(cum[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); this.len = cum[cum.length - 1]; const n = this.n = Math.max(2, Math.ceil(this.len / (o.ds ?? .5)) + 1); this.ds = this.len / (n - 1);
    this.X = new Float32Array(n); this.Z = new Float32Array(n); this.Y = new Float32Array(n); this.V = new Float32Array(n); this.T = new Float32Array(n); this.K = new Float32Array(n); let j = 0; for (let i = 0; i < n; i++) { const s = i * this.ds; while (j < P.length - 2 && cum[j + 1] < s) j++; const f = Math.min(1, (s - cum[j]) / ((cum[j + 1] - cum[j]) || 1)); this.X[i] = P[j][0] + (P[j + 1][0] - P[j][0]) * f; this.Z[i] = P[j][1] + (P[j + 1][1] - P[j][1]) * f; this.V[i] = P[j][2]; }
    const A = o.acc ?? 1, D = o.dec ?? 1.2; this.V[0] = Math.min(this.V[0], o.v0 ?? 0); this.V[n - 1] = Math.min(this.V[n - 1], o.v1 ?? 0); for (let i = 1; i < n; i++) this.V[i] = Math.min(this.V[i], Math.sqrt(this.V[i - 1] ** 2 + 2 * A * this.ds)); for (let i = n - 2; i >= 0; i--) this.V[i] = Math.min(this.V[i], Math.sqrt(this.V[i + 1] ** 2 + 2 * D * this.ds)); for (let i = 1; i < n; i++) this.T[i] = this.T[i - 1] + this.ds * 2 / Math.max(.02, this.V[i] + this.V[i - 1]); this.time = this.T[n - 1];
  }
  /** Fractional sample index at time t. */
  idx(t: number) { if (t <= 0) return 0; if (t >= this.time) return this.n - 1; let a = 0, b = this.n - 1; while (b - a > 1) { const m = (a + b) >> 1; if (this.T[m] <= t) a = m; else b = m; } const v0 = this.V[a], v1 = this.V[b], q = t - this.T[a], h = this.T[b] - this.T[a]; const s = v0 * q + (v1 - v0) * q * q / (2 * h); return a + Math.min(1, s / this.ds); }
  xz(i: number): [number, number] { i = Math.max(0, Math.min(this.n - 1.0001, i)); const a = Math.floor(i), f = i - a; return [this.X[a] + (this.X[a + 1] - this.X[a]) * f, this.Z[a] + (this.Z[a + 1] - this.Z[a]) * f]; }
  yaw(i: number) { const [a, b] = this.xz(i - 1), [c, d] = this.xz(i + 1); return Math.atan2(c - a, d - b); }
  v(i: number) { const a = Math.max(0, Math.min(this.n - 2, Math.floor(i))); return this.V[a] + (this.V[a + 1] - this.V[a]) * Math.min(1, i - a); }
}
export const FIELD = { rwy: -410, twa: -230, lane: -165, rwy2: -640, twb: -525, link: 180, exit: -620, head: 1230, nose: -58, td: 960 };
export interface AcDims { n: number; m: number; }      // nose and main gear positions behind the nose tip (negative)
const memo = new Map<string, any>(); const keep = <T>(k: string, f: () => T): T => { let v = memo.get(k); if (!v) memo.set(k, v = f()); return v; };
/** Ground path of the nose wheel with a trailing main gear. */
class Rolling { yaws: Float32Array; t: Track; constructor(t: Track, base: number, yaw0: number, fix?: number) { this.t = t; const y = this.yaws = new Float32Array(t.n); let mx = t.X[0] - Math.sin(yaw0) * base, mz = t.Z[0] - Math.cos(yaw0) * base; for (let i = 0; i < t.n; i++) { const dx = t.X[i] - mx, dz = t.Z[i] - mz, d = Math.hypot(dx, dz) || 1; mx = t.X[i] - dx / d * base; mz = t.Z[i] - dz / d * base; y[i] = Math.atan2(dx, dz); } if (fix !== undefined) { const res = wrap(y[t.n - 1] - fix), w = 80 / t.ds; for (let i = Math.max(0, Math.floor(t.n - w)); i < t.n; i++) { const q = 1 - (t.n - 1 - i) / w; y[i] -= res * q * q * (3 - 2 * q); } } }
  yaw(i: number) { const a = Math.max(0, Math.min(this.t.n - 2, Math.floor(i))); return this.yaws[a] + wrap(this.yaws[a + 1] - this.yaws[a]) * Math.min(1, i - a); } }
const smooth = (a: number, b: number, x: number) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const side = (x: number) => x < 0 ? -1 : 1;
function arrivalTrack(x: number, d: AcDims, rwy = FIELD.rwy) { const L = side(x) * FIELD.link, zs = FIELD.nose + d.n; const t = new Track([{ x: 7200, z: rwy, v: 70 }, { x: FIELD.td - 60, z: rwy, v: 66 }, { x: FIELD.exit, z: rwy, r: 48, v: 11 }, { x: FIELD.exit, z: FIELD.twa, r: 45, v: 15 }, { x: L, z: FIELD.twa, r: 33, v: 8 }, { x: L, z: FIELD.lane, r: 31, v: 8 }, { x, z: FIELD.lane, r: 30, v: 4.2 }, { x, z: zs - 12, r: 1, v: 1.6 }, { x, z: zs }], { v: 70, acc: .7, dec: 1.55, lat: .85, v0: 70, v1: 0, ds: 1 }); return new Rolling(t, d.n - d.m, -Math.PI / 2, 0); }
const GS = Math.tan(3 * Math.PI / 180);
function glide(x: number): [number, number] { const d = x - FIELD.td; const h = d <= 0 ? 0 : d < 260 ? d * d / 520 * GS : (d - 130) * GS; return [h, d > 260 ? .045 : d > 0 ? .045 + .05 * (1 - d / 260) : .095 * smooth(-230, -20, d)]; }
/** t = seconds before blocks (positive), returns the pose of the nose tip reference at wheels level. */
export function arrival(x: number, d: AcDims, t: number): Pose | null { const r = keep(`a${x},${d.n}`, () => arrivalTrack(x, d)); const q = r.t.time - t; if (q < 0) return null; const i = r.t.idx(q); const [px, pz] = r.t.xz(i), yaw = r.yaw(i), v = r.t.v(i); const [h, p] = px > FIELD.td - 260 && v > 30 ? glide(px) : [0, 0]; return ref(px, pz, yaw, d, h, p, v, wrap(r.t.yaw(i) - yaw)); }
export const arrivalTime = (x: number, d: AcDims) => keep(`a${x},${d.n}`, () => arrivalTrack(x, d)).t.time;
/** Nose tip position from the nose wheel. Pitch turns about the main gear. */
function ref(nx: number, nz: number, yaw: number, d: AcDims, h: number, pitch: number, v: number, steer: number): Pose { return { x: nx - Math.sin(yaw) * d.n, z: nz - Math.cos(yaw) * d.n, y: h + Math.sin(pitch) * -d.m, yaw, pitch, roll: 0, v, steer }; }
export const PUSH = { pause: 14 };
interface Dep { push: Track; roll: Rolling; hold: Rolling; dir: number; p1: number; p2: number; }
function departure_(x: number, d: AcDims): Dep {
  const s = side(x), zm = FIELD.nose + d.m; const push = new Track([{ x, z: zm, v: 1.9 }, { x, z: FIELD.lane, r: 27, v: 1.9 }, { x: x - s * 50, z: FIELD.lane }], { v: 1.9, acc: .22, dec: .25, lat: .3, ds: .5 }); const base = d.n - d.m; const nx = x - s * 50 + s * base; const y0 = s * Math.PI / 2;
  const L = s * FIELD.link, zh = FIELD.rwy + 64; const a = new Track([{ x: nx, z: FIELD.lane, v: 8 }, { x: L, z: FIELD.lane, r: 31, v: 8 }, { x: L, z: FIELD.twa, r: 33, v: 15 }, { x: FIELD.head, z: FIELD.twa, r: 45, v: 10 }, { x: FIELD.head, z: zh }], { v: 15, acc: .5, dec: .7, lat: .85, ds: 1 }); const roll = new Rolling(a, base, y0);
  const b = new Track([{ x: FIELD.head, z: zh, v: 7 }, { x: FIELD.head, z: FIELD.rwy, r: 46, v: 90 }, { x: -11000, z: FIELD.rwy }], { v: 90, acc: 1.95, dec: 3, lat: .9, ds: 1.5, v1: 90 }); return { push, roll, hold: new Rolling(b, base, Math.PI), dir: s, p1: push.time + PUSH.pause, p2: push.time + PUSH.pause + a.time };
}
const dep = (x: number, d: AcDims) => keep(`d${x},${d.n}`, () => departure_(x, d));
export type Phase = 'push' | 'start' | 'taxi' | 'hold' | 'roll' | 'climb';
/** t = seconds after off blocks. `go` = seconds after off blocks when cleared for take-off. */
export function departure(x: number, d: AcDims, t: number, go: number): (Pose & { phase: Phase }) | null {
  const D = dep(x, d); const base = d.n - d.m;
  if (t < D.p1) { const i = D.push.idx(t); const [mx, mz] = D.push.xz(i), yaw = wrap(D.push.yaw(i) + Math.PI); const e = D.push.yaw(Math.min(D.push.n - 2, i + 2)) - D.push.yaw(Math.max(1, i - 2)); return { x: mx - Math.sin(yaw) * d.m, z: mz - Math.cos(yaw) * d.m, y: 0, yaw, pitch: 0, roll: 0, v: -D.push.v(i), steer: wrap(e) * 2.2, phase: t < D.push.time ? 'push' : 'start' }; }
  if (t < D.p2 || t < go) { const i = D.roll.t.idx(t - D.p1); const [px, pz] = D.roll.t.xz(i), yaw = D.roll.yaw(i); return { ...ref(px, pz, yaw, d, 0, 0, D.roll.t.v(i), wrap(D.roll.t.yaw(i) - yaw)), phase: t < D.p2 ? 'taxi' : 'hold' }; }
  const k = D.hold, q = t - Math.max(go, D.p2); if (q > k.t.time) return null; const i = k.t.idx(q); const [px, pz] = k.t.xz(i), yaw = k.yaw(i), v = k.t.v(i); void base; const xr = -240; let h = 0, p = 0; if (px < xr) { const e = xr - px; p = .17 * smooth(0, 190, e) - .035 * smooth(900, 2200, e); const f = Math.max(0, e - 130); h = f < 420 ? f * f / 840 * .15 : (f - 210) * .15; } return { ...ref(px, pz, yaw, d, h, p, v, wrap(k.t.yaw(i) - yaw)), phase: h > 0 ? 'climb' : 'roll' };
}
export const taxiOut = (x: number, d: AcDims) => dep(x, d).p2; export const rollTime = 62; export const pushTime = (x: number, d: AcDims) => dep(x, d).push.time;
/** Background circuit on the second runway: land, taxi back, depart. Returns pose within one loop. */
const LOOP: { app?: Rolling; out?: Rolling } = {};
export function circuit(d: AcDims, t: number): (Pose & { air: boolean; phase: Phase }) | null {
  LOOP.app ??= new Rolling(new Track([{ x: 6500, z: FIELD.rwy2, v: 70 }, { x: FIELD.td - 60, z: FIELD.rwy2, v: 66 }, { x: FIELD.exit, z: FIELD.rwy2, r: 48, v: 11 }, { x: FIELD.exit, z: FIELD.twb, r: 45, v: 16 }, { x: FIELD.head, z: FIELD.twb, r: 42, v: 9 }, { x: FIELD.head, z: FIELD.rwy2 + 60 }], { v: 70, acc: .7, dec: 1.55, lat: .85, v0: 70, ds: 1.5 }), d.n - d.m, -Math.PI / 2);
  LOOP.out ??= new Rolling(new Track([{ x: FIELD.head, z: FIELD.rwy2 + 60, v: 7 }, { x: FIELD.head, z: FIELD.rwy2, r: 44, v: 90 }, { x: -9000, z: FIELD.rwy2 }], { v: 90, acc: 1.95, dec: 3, lat: .9, ds: 1.5, v1: 90 }), d.n - d.m, Math.PI);
  const A = LOOP.app, B = LOOP.out, w = 25; if (t < A.t.time + w) { const i = A.t.idx(t); const [px, pz] = A.t.xz(i), yaw = A.yaw(i), v = A.t.v(i); const [h, p] = px > FIELD.td - 260 && v > 30 ? glide(px) : [0, 0]; return { ...ref(px, pz, yaw, d, h, p, v, wrap(A.t.yaw(i) - yaw)), air: h > 1, phase: 'taxi' }; }
  const q = t - A.t.time - w; if (q > B.t.time) return null; const i = B.t.idx(q); const [px, pz] = B.t.xz(i), yaw = B.yaw(i), v = B.t.v(i); let h = 0, p = 0; const xr = -240; if (px < xr) { const e = xr - px; p = .17 * smooth(0, 190, e) - .035 * smooth(900, 2200, e); const f = Math.max(0, e - 130); h = f < 420 ? f * f / 840 * .15 : (f - 210) * .15; } return { ...ref(px, pz, yaw, d, h, p, v, wrap(B.t.yaw(i) - yaw)), air: h > 1, phase: h > 0 ? 'climb' : 'roll' };
}
