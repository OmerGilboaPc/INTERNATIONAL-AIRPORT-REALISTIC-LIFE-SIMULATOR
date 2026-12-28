// Things people carry: rolling cases, bags, phones, cups. Instanced and refilled every frame.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { material } from '../core/materials';
import { enhance } from '../core/shading';
import { Airport } from '../world/airport';
import { Actor, Crowd } from './crowd';
import { B } from './clips';

interface Pool { ms: THREE.InstancedMesh[]; n: number; max: number; tint: boolean; }
const box = (w: number, h: number, d: number, r: number, x = 0, y = 0, z = 0) => { const g = new RoundedBoxGeometry(w, h, d, 2, r); g.translate(x, y, z); return g.index ? g.toNonIndexed() : g; };
const cyl = (r: number, h: number, x = 0, y = 0, z = 0, r2 = r) => { const g = new THREE.CylinderGeometry(r2, r, h, 14); g.translate(x, y, z); return g.toNonIndexed(); };
const M = new THREE.Matrix4(), N = new THREE.Matrix4(), V = new THREE.Vector3(), Q = new THREE.Quaternion(), E = new THREE.Euler(), O = new THREE.Vector3(1, 1, 1);
export const CASES = ['case_l', 'case_m', 'case_s']; const CH: Record<string, number> = { case_l: .8, case_m: .66, case_s: .56 };
export const CASE_COL = ['#20242a', '#2b3a55', '#7a2230', '#5a6b58', '#c0b8a8', '#a8472e', '#3f7d86', '#8c8f94', '#d9a63c', '#5c3f6e'].map(c => new THREE.Color(c));

export class Props {
  group = new THREE.Group(); pools = new Map<string, Pool>();
  constructor(private air: Airport, private crowd: Crowd) {
    for (const [n, m] of [['case_l', 150], ['case_m', 160], ['case_s', 130], ['case_handle', 180], ['duffel', 30], ['trolley', 24], ['tray', 30]] as [string, number][]) this.fromProto(n, m);
    const strap = (x: number) => { const g = new THREE.TorusGeometry(.17, .016, 6, 14, Math.PI); g.rotateY(Math.PI / 2); g.rotateX(0); g.scale(1, 1.05, .78); g.translate(x, .02, .10); return g.toNonIndexed(); };
    this.make('pack', mergeGeometries([box(.29, .43, .15, .055, 0, 0, -.05), box(.23, .22, .06, .028, 0, -.07, -.145), box(.10, .03, .03, .01, 0, .225, -.03), strap(.085), strap(-.085)].map(strip))!, { rough: .85, tint: true, max: 90 });
    this.make('handbag', mergeGeometries([box(.29, .20, .10, .03, 0, -.30, 0), (() => { const g = new THREE.TorusGeometry(.085, .008, 6, 16, Math.PI); g.translate(0, -.21, 0); return g.toNonIndexed(); })()].map(strip))!, { rough: .5, tint: true, max: 60 });
    this.make('phone', strip(box(.072, .148, .009, .004)), { rough: .2, color: '#101216', max: 60 }); this.make('phonelit', strip(box(.066, .140, .002, .001, 0, 0, .0058)), { emit: '#9fc4ff', max: 60 });
    this.make('cup', mergeGeometries([cyl(.030, .105, 0, 0, 0, .041), cyl(.0425, .010, 0, .056, 0)].map(strip))!, { rough: .7, color: '#efe9df', max: 50 });
    this.make('wand', mergeGeometries([cyl(.016, .15, 0, 0, 0), box(.05, .24, .022, .01, 0, .19, 0)].map(strip))!, { rough: .4, color: '#17191d', max: 12 });
    this.make('baton', strip(cyl(.022, .38, 0, .2, 0, .028)), { emit: '#ff5a1e', max: 8 }); this.make('radio', strip(box(.055, .13, .034, .008)), { rough: .5, color: '#15171a', max: 24 });
    this.make('tablet', strip(box(.17, .24, .010, .005)), { rough: .3, color: '#1a1c20', max: 20 });
  }
  private fromProto(name: string, max: number) { const parts = this.air.protos.get(name) || []; const env = this.air.envs.get('hall'); this.pools.set(name, { n: 0, max, tint: true, ms: parts.map(p => { const m = new THREE.InstancedMesh(p.geo, material(p.mat, { env, envKey: 'hall' }), max); m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; m.count = 0; m.userData.tint = p.mat.startsWith('case'); if (m.userData.tint) m.setColorAt(0, CASE_COL[0]); this.group.add(m); return m; }) }); }
  private make(name: string, g: THREE.BufferGeometry, o: { rough?: number; color?: string; emit?: string; tint?: boolean; max: number }) {
    const env = this.air.envs.get('hall'); let m: THREE.Material; if (o.emit) { const b = new THREE.MeshBasicMaterial(); b.color.set(o.emit).multiplyScalar(1.7); m = enhance(b, { key: 'e' }); } else { const s = new THREE.MeshStandardMaterial({ roughness: o.rough, color: o.color || '#ffffff' }); m = enhance(s, { env, key: 'prop' }); (m as any)._env = env; }
    const im = new THREE.InstancedMesh(g, m, o.max); im.castShadow = !o.emit && name !== 'phone'; im.receiveShadow = true; im.frustumCulled = false; im.count = 0; im.userData.tint = !!o.tint; if (o.tint) im.setColorAt(0, CASE_COL[0]); this.group.add(im); this.pools.set(name, { ms: [im], n: 0, max: o.max, tint: !!o.tint });
  }
  begin() { for (const p of this.pools.values()) p.n = 0; }
  put(name: string, m: THREE.Matrix4, c?: THREE.Color) { const p = this.pools.get(name); if (!p || p.n >= p.max) return; for (const q of p.ms) { q.setMatrixAt(p.n, m); if (c && q.userData.tint) q.setColorAt(p.n, c); } p.n++; }
  end() { const t = this.air.envs.get('hall')!.tex.value; for (const p of this.pools.values()) for (const m of p.ms) { m.count = p.n; m.visible = p.n > 0; if (p.n) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; } const s = m.material as THREE.MeshStandardMaterial; if ((s as any)._env && s.envMap !== t) { const had = !!s.envMap; s.envMap = t; if (!had) s.needsUpdate = true; } } }
  /** Fixed offset from a bone, in T-pose axes (x along the left arm, y up, z forward). */
  onBone(a: Actor, bone: number, x: number, y: number, z: number, rx: number, ry: number, rz: number, name: string, c?: THREE.Color, s = 1) { if (!a.shown || !this.crowd.bone(a, bone, M)) return; M.multiply(N.compose(V.set(x, y, z), Q.setFromEuler(E.set(rx, ry, rz)), new THREE.Vector3(s, s, s))); this.put(name, M, c); }
  carried(a: Actor, k: string, c?: THREE.Color) {
    if (a.dist > 60) return; const R = B.handR, L = B.handL;
    if (k === 'pack') this.onBone(a, B.chest, 0, .10, -.125, .06, 0, 0, 'pack', c); else if (k === 'handbag') this.onBone(a, B.farmL, .17, 0, 0, 0, 0, Math.PI / 2 * 0, 'handbag', c);
    else if (k === 'phone') { this.onBone(a, R, -.095, -.034, .012, Math.PI / 2, 0, Math.PI / 2, 'phone'); this.onBone(a, R, -.095, -.034, .012, Math.PI / 2, 0, Math.PI / 2, 'phonelit'); } else if (k === 'call') this.onBone(a, R, -.095, -.034, .012, Math.PI / 2, 0, Math.PI / 2, 'phone');
    else if (k === 'cup') this.onBone(a, R, -.085, -.052, .03, Math.PI / 2, 0, 0, 'cup'); else if (k === 'wand') this.onBone(a, R, -.09, -.04, .03, Math.PI / 2, 0, 0, 'wand'); else if (k === 'baton') { this.onBone(a, R, -.09, -.03, .03, Math.PI / 2, 0, 0, 'baton'); this.onBone(a, L, .09, -.03, .03, Math.PI / 2, 0, 0, 'baton'); } else if (k === 'tablet') this.onBone(a, L, .14, -.05, .02, Math.PI / 2, 0, Math.PI / 2, 'tablet');
  }
  /** A rolling case. tilt 0 stands upright; yaw points from the wheels towards the hand. */
  case(kind: number, x: number, y: number, z: number, yaw: number, tilt: number, c: THREE.Color, handle = 1) { const n = CASES[kind]; Q.setFromEuler(E.set(tilt, yaw, 0, 'YXZ')); E.order = 'XYZ'; M.compose(V.set(x, y, z), Q, O); this.put(n, M, c); if (handle > .05) { N.makeTranslation(0, CH[n] - .48 * (1 - handle), -.08 + kind * .01); M.multiply(N); this.put('case_handle', M); } }
  raw(kind: number, m: THREE.Matrix4, c: THREE.Color) { this.put(CASES[kind], m, c); }
  lying(kind: number, x: number, y: number, z: number, yaw: number, c: THREE.Color) { Q.setFromEuler(E.set(Math.PI / 2, yaw, 0, 'YXZ')); E.order = 'XYZ'; M.compose(V.set(x, y + .14, z), Q, O); this.put(CASES[kind], M, c); }
  at(name: string, x: number, y: number, z: number, yaw: number, c?: THREE.Color) { M.compose(V.set(x, y, z), Q.setFromEuler(E.set(0, yaw, 0)), O); this.put(name, M, c); }
}
function strip(g: THREE.BufferGeometry) { const q = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(q.attributes)) if (!['position', 'normal', 'uv'].includes(k)) q.deleteAttribute(k); return q; }
