// Road and apron vehicles: every part is one instanced pool that is refilled each frame from the list of live vehicles.
import { fuse } from '../core/merge';
import * as THREE from 'three';
import { json, loadAmb } from '../core/assets';
import { material } from '../core/materials';
import { ZoneEnv } from '../core/shading';
import { glowTex } from './aircraft';
import { lodReady, solidLevels } from './lod';

export interface VMeta { L: number; W: number; H: number; ax: [number, number, number][]; r: number; w: string; seat?: number[]; pivot?: number[]; boom?: number; box?: number[]; reach?: number; deck?: number; }
export class Veh {
  x = 0; y = 0; z = 0; yaw = 0; pitch = 0; v = 0; steer = 0; spin = 0; on = true; col = new THREE.Color('#ffffff'); lift = 0; extra = ''; bags: { k: number; c: THREE.Color }[] = []; dist = 0; brake = false; shadow = true; far = false; r = 1.2; roof = 0;
  type: string; constructor(type: string, col = '#ffffff') { this.type = type; this.col.set(col); }
  at(x: number, z: number, yaw: number, y = 0) { this.x = x; this.y = y; this.z = z; this.yaw = yaw; return this; }
}
interface Pool { ms: THREE.InstancedMesh[]; n: number; max: number; lo: THREE.Vector3; hi: THREE.Vector3; }
const M = new THREE.Matrix4(), N = new THREE.Matrix4(), O = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ'), P = new THREE.Vector3(), S = new THREE.Vector3(1, 1, 1), ONE = new THREE.Vector3(1, 1, 1);
const CAP: Record<string, number> = { wh_car: 90, wh_car_far: 1100, wh_truck: 260, sedan: 14, hatch: 14, suv: 14, van: 10, sedan_far: 110, hatch_far: 110, suv_far: 110, van_far: 60, dolly: 24, uld: 24, ulddolly: 12, jbleg: 6, jbbogie: 6, jbslat: 100, jbneck: 6, taxisign: 30 };
export const CAR_COL = ['#e9eaeb', '#d3d6d8', '#1a1c1f', '#4a4f55', '#8b9096', '#23344d', '#7a1f22', '#e9eaeb', '#1a1c1f', '#3c4a3f', '#9c8f7a', '#1d4a7a'];

export class Fleet {
  group = new THREE.Group(); meta!: Record<string, VMeta>; pools = new Map<string, Pool>(); list: Veh[] = []; private geo = new Map<string, { mat: string; geo: THREE.BufferGeometry }[]>(); parked: Veh[] = []; private pick: Veh[] = []; private pickAge = 9; private heads: THREE.InstancedMesh; private nh = 0; night = 0;
  constructor(private env: ZoneEnv) { const g = new THREE.PlaneGeometry(1, 1); g.rotateX(-Math.PI / 2); const m = new THREE.MeshBasicMaterial({ map: glowTex(), blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, color: '#fff2d8', polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -60 }); this.heads = new THREE.InstancedMesh(g, m, 60); this.heads.frustumCulled = false; this.heads.count = 0; this.heads.layers.set(1); this.heads.renderOrder = 2; this.group.add(this.heads); }
  async load() { const [m, a] = await Promise.all([json('world/vehicles.json'), loadAmb('world/vehicles.amb')]); this.meta = m; for (const x of a.meshes) { const [k, mat] = x.name.split('|'); const l = this.geo.get(k); if (l) l.push({ mat, geo: x.geo }); else this.geo.set(k, [{ mat, geo: x.geo }]); } for (const [k, l] of this.geo) { const t = l.some(p => p.mat === 'carpaint'), f = fuse(l, n => n === 'carpaint' ? 1 : 0); if (t && f[0].mat === 'multi') f[0].geo.userData.tint = true; this.geo.set(k, f); }
    await lodReady; for (const [k, l] of [...this.geo]) { if (l.reduce((a, p) => a + p.geo.index!.count, 0) < 900) continue; const q = l.map(p => /decal|plate|emit/.test(p.mat) ? [] : solidLevels(p.geo)), e: number[] = []; for (let n = 0; n < Math.max(...q.map(x => x.length)); n++) { e.push(Math.max(...q.map(x => x[Math.min(n, x.length - 1)]?.err || 0))); this.geo.set(k + '@' + (n + 1), l.map((p, i) => { const g = q[i][Math.min(n, q[i].length - 1)]?.geo || p.geo; g.userData.tint = p.geo.userData.tint; return { mat: p.mat, geo: g }; })); } this.err.set(k, e); }
  }
  private err = new Map<string, number[]>(); eye = new THREE.Vector3(); tol = 1.1;
  private pool(name: string): Pool | null {
    const h = this.pools.get(name); if (h) return h; const g = this.geo.get(name); if (!g) return null; const max = CAP[name.split('@')[0]] || 12; const far = name.includes('_far'); const ms = g.map(p => { const m = new THREE.InstancedMesh(p.geo, material(p.mat, { env: this.env, envKey: 'ext', outdoor: true }), max); m.count = 0; m.castShadow = !far && !/emit|head|tail|plate|screen/.test(p.mat); m.receiveShadow = true; m.userData.tint = p.mat === 'carpaint' || !!p.geo.userData.tint; if (m.userData.tint) m.setColorAt(0, ONEC); m.boundingSphere = new THREE.Sphere(); m.name = name; this.group.add(m); return m; }); const o = { ms, n: 0, max, lo: new THREE.Vector3(), hi: new THREE.Vector3() }; this.pools.set(name, o); return o;
  }
  put(name: string, m: THREE.Matrix4, c?: THREE.Color) { const er = this.err.get(name); if (er) { const w = m.elements, px = 780 / Math.max(1, Math.hypot(w[12] - this.eye.x, w[13] - this.eye.y, w[14] - this.eye.z) - 4); let k = 0; while (k < er.length && er[k] * px < this.tol) k++; if (k) name += '@' + k; } const p = this.pool(name); if (!p || p.n >= p.max) return; for (const q of p.ms) { q.setMatrixAt(p.n, m); if (q.userData.tint) q.setColorAt(p.n, c || ONEC); } const e = m.elements; P.set(e[12], e[13], e[14]); if (!p.n) { p.lo.copy(P); p.hi.copy(P); } else { p.lo.min(P); p.hi.max(P); } p.n++; }
  /** Part at an offset from a vehicle frame. */
  part(name: string, base: THREE.Matrix4, x: number, y: number, z: number, ry = 0, rx = 0, sx = 1, sy = 1, sz = 1, c?: THREE.Color) { O.multiplyMatrices(base, N.compose(P.set(x, y, z), Q.setFromEuler(E.set(rx, ry, 0)), S.set(sx, sy, sz))); this.put(name, O, c); }
  matrix(v: Veh, out = M) { return out.compose(P.set(v.x, v.y, v.z), Q.setFromEuler(E.set(v.pitch, v.yaw, 0)), ONE); }
  private draw(v: Veh, far: boolean) {
    const t = this.meta[v.type]; if (!t) return; this.matrix(v); const car = t.w === 'wh_car'; this.put(car && far ? v.type + '_far' : v.type, M, v.col); const w = car && far ? 'wh_car_far' : t.w; if (v.dist < 260) for (const [z, x, st] of t.ax) for (const s of [1, -1]) { O.multiplyMatrices(M, N.compose(P.set(s * x, t.r, z), Q.setFromEuler(E.set(s * v.spin, (st ? v.steer : 0) + (s < 0 ? Math.PI : 0), 0)), S.set(car ? 1 : t.r < .3 ? .6 : 1.1, t.r, t.r))); this.put(w, O); }
    if (v.extra) for (const x of v.extra.split(' ')) if (x === 'taxisign' || x === 'lightbar' || x === 'followsign') this.part(x, M, 0, t.H + .005, -.1);
    if (v.type === 'beltloader') { const p = t.pivot!; this.part('boom', M, p[0], p[1], p[2], 0, -v.lift, 1, 1, 1, v.col); } else if (v.type === 'catering') { const b = t.box!; this.part('caterbox', M, b[0], b[1] + v.lift, b[2], 0, 0, 1, 1, 1, v.col); if (v.lift > .15) { const a = Math.atan2(v.lift, 2.6), L = Math.hypot(v.lift, 2.6); for (const s of [1, -1]) this.part('scissor', M, 0, b[1] + v.lift / 2, b[2] - .3, 0, s * a, 1, 1, L); } } else if (v.type === 'loader') this.part('loaderdeck', M, 0, 1.0 + v.lift, -.2);
    else if (v.type === 'pushback' && v.extra === 'bar') this.part('towbar', M, 0, 0, 3.3);
    if (this.night > .25 && v.v > .3 && v.dist < 220 && this.nh < 60) { O.multiplyMatrices(M, N.compose(P.set(0, .03 - v.y * 0, t.L / 2 + 7), Q.identity(), S.set(9, 1, 17))); this.heads.setMatrixAt(this.nh++, O); }
  }
  setParked(rows: number[][]) { let i = 0; for (const r of rows) { const k = ['sedan', 'hatch', 'suv', 'sedan', 'suv', 'hatch', 'van'][(i * 7 + (i >> 3)) % 7]; const v = new Veh(k, CAR_COL[(i * 5 + (i >> 2)) % CAR_COL.length]); v.at(r[0], r[2], r[3], r[1]); this.parked.push(v); i++; } }
  update(dt: number, cam: THREE.Vector3, showParked: boolean) {
    this.eye.copy(cam); for (const p of this.pools.values()) p.n = 0; this.nh = 0; this.pickAge += dt; if (this.pickAge > .4) { this.pickAge = 0; for (const v of this.parked) v.dist = Math.hypot(v.x - cam.x, v.z - cam.z) + Math.abs(v.y - cam.y + 1.5) * 9; this.pick = showParked ? this.parked.filter(v => v.dist < 190).sort((a, b) => a.dist - b.dist).slice(0, 230) : []; }
    let near = 0; for (const v of this.list) { if (!v.on) continue; v.dist = Math.hypot(v.x - cam.x, v.y - cam.y, v.z - cam.z); v.spin += v.v * dt / (this.meta[v.type]?.r || .4); if (v.dist < 900) { const f = v.dist > 42 || near > 12; if (!f) near++; this.draw(v, f); } }
    for (const v of this.pick) { const f = v.dist > 26 || near > 12; if (!f) near++; this.draw(v, f); }
  }
  end() { for (const p of this.pools.values()) for (const m of p.ms) { m.count = p.n; m.visible = p.n > 0; if (p.n) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; const s = m.boundingSphere!; s.center.copy(p.lo).add(p.hi).multiplyScalar(.5); s.radius = p.lo.distanceTo(p.hi) / 2 + 9; } } this.heads.count = this.nh; this.heads.visible = this.nh > 0; if (this.nh) this.heads.instanceMatrix.needsUpdate = true; (this.heads.material as THREE.MeshBasicMaterial).opacity = .5 * this.night; }
}
const ONEC = new THREE.Color(1, 1, 1);
