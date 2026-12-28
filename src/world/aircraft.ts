// Aircraft instances: livery, spinning fans, landing gear, passenger doors, lights.
import * as THREE from 'three';
import { json, loadAmb, Amb } from '../core/assets';
import { enhance, G, ZoneEnv } from '../core/shading';
import { material, matRow } from '../core/materials';
import { AIRLINES, rnd } from '../sim/schedule';
import { AcMeta, livery } from './livery';
import { fuse, paint, solid } from '../core/merge';
const TINT = (n: string) => n === 'ac_tail' ? 1 : n === 'ac_nacelle' ? .5 : 0;

export type Kind = 'n' | 'w';
export class AircraftKit {
  meta!: Record<Kind, AcMeta>; parts = new Map<string, Amb[]>(); constructor(public env: ZoneEnv, public texW = 2048) { }
  async load() { const [m, a] = await Promise.all([json('world/aircraft.json'), loadAmb('world/aircraft.amb')]); this.meta = m; for (const x of a.meshes) { const k = x.name.split('|')[0]; const l = this.parts.get(k); if (l) l.push(x); else this.parts.set(k, [x]); }
    for (const [k, l] of this.parts) if (k[1] === '0') this.parts.set(k, fuse(l, TINT) as Amb[]);
    for (const k of ['n', 'w'] as Kind[]) {      // distant version: one mesh for everything that needs no texture, one for the landing gear
      const g = (n: string) => this.parts.get(k + '1:' + n) || [], e = m[k].eng, all = [...g('fix'), ...g('fin'), ...g('glass')].filter(p => solid(p.mat)); const fans = [1, -1].flatMap(s => g('fan').map(p => ({ mat: p.mat, geo: p.geo, m: new THREE.Matrix4().makeTranslation(s * e.x, e.y, e.z) }))); const rest = (n: string) => g(n).filter(p => !solid(p.mat)); const fin = rest('fin'), gl = rest('glass'); const gear = paint([...g('gearN'), ...g('gearL'), ...g('gearR')], TINT);
      this.parts.set(k + '1:fix', [{ name: '', mat: 'multi', geo: paint([...all, ...fans], TINT) }]); this.parts.set(k + '1:fin', fin); this.parts.set(k + '1:glass', gl); this.parts.set(k + '1:fan', []); this.parts.set(k + '1:gears', [{ name: '', mat: 'multi', geo: gear }]);
    } }
}
let glowT: THREE.Texture | null = null;
export function glowTex() { if (glowT) return glowT; const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!; const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.12, 'rgba(255,255,255,.75)'); g.addColorStop(.35, 'rgba(255,255,255,.16)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return glowT = new THREE.CanvasTexture(c); }
/** Point light seen as a glow that stays visible at distance. */
export function glow(col: string, k: number, size: number) { const m = new THREE.SpriteMaterial({ map: glowTex(), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }); m.color.set(col).multiplyScalar(k); const s = new THREE.Sprite(m); s.scale.setScalar(size); s.userData.k = k; s.layers.set(1); return s; }

export class Aircraft {
  g = new THREE.Group(); body = new THREE.Group(); fans: THREE.Object3D[] = []; legs: { o: THREE.Object3D; y: number; z: number; axis: 'x' | 'z'; s: number }[] = []; doors: { o: THREE.Object3D; side: number; i: number; open: number; want: number }[] = []; m: AcMeta; reg: string; gear = 1; n1 = 0; private ang = 0; lights: Record<string, THREE.Sprite[]> = {}; uDoor = { value: new THREE.Vector4(0, 0, 0, 0) }; uHull = { value: 0 }; hull: THREE.Object3D[] = []; beacon = false; strobe = false; landing = false; nav = true; steer = 0; primed = false; private far: THREE.Object3D | null = null; lit = { value: .7 };
  constructor(kit: AircraftKit, public kind: Kind, public al: number, public lod: 0 | 1, seed = 1) {
    const m = this.m = kit.meta[kind], A = AIRLINES[al], r = rnd(seed * 31 + al); this.reg = 'M-' + 'ABCDEFGHJKLMNPRSTUVWXYZ'[Math.floor(r() * 23)] + 'ABCDEFGHJKLMNPRSTUVWXYZ'[Math.floor(r() * 23)] + 'ABCDEFGHJKLMNPRSTUVWXYZ'[Math.floor(r() * 23)] + 'ABCDEFGHJKLMNPRSTUVWXYZ'[Math.floor(r() * 23)]; const lv = livery(kind, al, m, this.reg, kit.texW); this.g.add(this.body); const pre = kind + lod + ':';
    const base = (n: string) => { const d = matRow(n); return new THREE.MeshStandardMaterial({ color: d.c, roughness: d.r, metalness: d.m }); }; const own = (n: string): THREE.Material => {
      const key = 'ac' + n;
      if (n === 'multi') { const nac = new THREE.Color(A.style === 1 || A.style === 3 ? A.a : matRow('ac_nacelle').c); return enhance(new THREE.MeshStandardMaterial({ vertexColors: true }), { env: kit.env, outdoor: true, surf: true, key: 'acmulti', uniforms: { uTintA: { value: new THREE.Color(A.a) }, uTintB: { value: nac } } }); }
      if (n === 'ac_body') { const s = base(n); s.map = lv.body; s.color.set('#ffffff'); return enhance(s, { env: kit.env, outdoor: true, key, uniforms: { uDoor: this.uDoor }, extraVertPars: 'varying vec3 vLP;', extraVert: 'vLP = position;', extraFragPars: 'varying vec3 vLP; uniform vec4 uDoor;', extraColor: 'if (uDoor.w > 0. && vLP.x > 0. && vLP.z < uDoor.x && vLP.z > uDoor.y && vLP.y > uDoor.z && vLP.y < uDoor.w) discard;' }); }
      if (n === 'ac_fin') { const s = base(n); s.map = lv.fin; s.color.set('#ffffff'); return enhance(s, { env: kit.env, outdoor: true, key }); } if (n === 'ac_tail' || n === 'ac_nacelle') { const s = base(n); if (n === 'ac_tail') s.color.set(A.a); else if (A.style === 1 || A.style === 3) s.color.set(A.a); return enhance(s, { env: kit.env, outdoor: true, key: 'actint' }); }
      if (n === 'ac_window') { const s = base(n); return enhance(s, { env: kit.env, outdoor: true, key, uniforms: { uNight: G.uApronOn, uLit: this.lit }, extraFragPars: 'uniform float uNight, uLit;', extraEnd: '{ float h = fract(sin(floor(vWPos.z * 1.7 + vWPos.x * .3) * 12.9898) * 43758.5453); gl_FragColor.rgb += vec3(1., .78, .52) * (.10 + .9 * step(.3, h)) * uLit * (.10 + .75 * uNight); }' }); } return material(n, { env: kit.env, envKey: 'ext', outdoor: true });
    }; const mc = new Map<string, THREE.Material>(); const mat = (n: string) => { let q = mc.get(n); if (!q) mc.set(n, q = own(n)); return q; };
    const add = (part: string, to: THREE.Object3D) => { const l: THREE.Mesh[] = []; for (const p of kit.parts.get(pre + part) || []) { const o = new THREE.Mesh(p.geo, mat(p.mat)); o.castShadow = !/window|rim|gap|screen/.test(p.mat); o.receiveShadow = true; to.add(o); l.push(o); } return l; };
    this.hull.push(...add('body', this.body), ...add('glass', this.body)); add('fix', this.body); add('fin', this.body); for (const s of [1, -1]) { const f = new THREE.Group(); f.position.set(s * m.eng.x, m.eng.y, m.eng.z); add('fan', f); this.body.add(f); this.fans.push(f); }
    if (lod) { const p = new THREE.Group(); add('gears', p); this.body.add(p); this.far = p; } else for (const [n, y, z, axis, s] of [['gearN', m.gear.ntop, m.gear.n, 'x', 1], ['gearL', m.gear.top, m.gear.m, 'z', 1], ['gearR', m.gear.top, m.gear.m, 'z', -1]] as [string, number, number, 'x' | 'z', number][]) { const p = new THREE.Group(); const x = axis === 'z' ? s * (m.gear.mx + .1) : 0; p.position.set(x, y, z); const q = new THREE.Group(); q.position.set(-x, -y, -z); add(n, q); p.add(q); this.body.add(p); this.legs.push({ o: p, y, z, axis, s }); }
    if (!lod) m.doors.forEach((_, i) => { for (const [q, side] of [['P', 1], ['S', -1]] as [string, number][]) { const o = new THREE.Group(); const l = add(`door${q}${i}`, o); if (l.length) { this.body.add(o); this.doors.push({ o, side, i, open: 0, want: 0 }); if (!(side > 0 && i === 0)) o.visible = false; } } });
    const L = (k: string, c: string, i: number, s: number, x: number, y: number, z: number) => { const q = glow(c, i, s); q.position.set(x, y, z); this.body.add(q); (this.lights[k] ||= []).push(q); }; const [tx, ty, tz] = m.tip; L('nav', '#ff2010', 3, 1.3, tx, ty, tz); L('nav', '#10ff50', 3, 1.3, -tx, ty, tz); L('nav', '#ffffff', 2, 1.1, 0, m.tail[1], m.tail[2] - .2); L('strobe', '#ffffff', 16, 4, tx, ty, tz - .4); L('strobe', '#ffffff', 16, 4, -tx, ty, tz - .4); L('beacon', '#ff1808', 10, 2.6, 0, m.top[1] + .15, m.top[2]); L('beacon', '#ff1808', 10, 2.6, 0, m.bot[1] - .15, m.bot[2]); for (const s of [1, -1]) L('land', '#fff4dd', 26, 5, s * (m.hw + .9), m.yc - m.hw * .6, m.eng.z + 1.2); L('land', '#fff4dd', 18, 3.4, 0, 1.5, m.gear.n + .5); this.update(0, 0);
  }
  door(i: number, side: number, open: boolean) { for (const d of this.doors) if (d.i === i && d.side === side) d.want = open ? 1 : 0; }
  doorOpen(i = 0, side = 1) { return this.doors.find(d => d.i === i && d.side === side)?.open ?? 0; }
  dispose() { this.g.traverse(o => { const m = (o as THREE.Mesh).material as THREE.Material; if (m && !m.name) m.dispose(); }); }
  setHull(v: boolean) { for (const o of this.hull) o.visible = v; }
  update(dt: number, t: number) {
    if (this.far) this.far.visible = this.gear > .4;
    this.ang += dt * this.n1 * 34; for (const f of this.fans) f.rotation.z = this.ang; for (const l of this.legs) { const u = 1 - this.gear; const o = l.o; o.visible = this.gear > .02; if (l.axis === 'x') { o.rotation.order = 'YXZ'; o.rotation.x = -u * 1.65; o.rotation.y = this.steer * (1 - u); } else o.rotation.z = -l.s * u * 1.5; }
    for (const d of this.doors) { if (d.open !== d.want) { d.open += Math.sign(d.want - d.open) * Math.min(Math.abs(d.want - d.open), dt / 3.2); } const m = this.m.doors[d.i], a = Math.min(1, d.open * 3), b = Math.max(0, (d.open - .22) / .78), e = b * b * (3 - 2 * b); d.o.position.set(d.side * (a * .16 + e * .30), a * .03, e * (m.w + .16)); d.o.rotation.y = -d.side * e * .10; if (d.i === 0 && d.side > 0) { if (d.open > .02) this.uDoor.value.set(m.z + m.w / 2, m.z - m.w / 2, this.m.sill, this.m.sill + m.h); else this.uDoor.value.w = 0; } }
    const f = (k: string, on: boolean, v = 1) => { for (const s of this.lights[k] || []) { s.visible = on; s.material.opacity = v; } }; f('nav', this.nav); f('beacon', this.beacon && (t % 1.1) < .16); f('strobe', this.strobe && ((t % 1.3) < .06 || ((t + .16) % 1.3) < .06)); f('land', this.landing);
  }
}
