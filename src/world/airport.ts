// Loads the built airport: static architecture, instanced props, lightmaps, irradiance volume, probes and collision.
import { Lods } from './lod';
import * as THREE from 'three';
import { json, loadAmb, tex, Amb } from '../core/assets';
import { G, makeEnv, ZoneEnv } from '../core/shading';
import { bindEnv, material, setTextureInfo } from '../core/materials';
import { Volume } from '../core/volume';
import { Collide } from './collide';
import { Signs } from './signs';
import { fuse } from '../core/merge';

export const L2 = 6;
export interface Pt { p: [number, number, number]; r: number; k?: string; h?: number; g?: string; n?: number; i?: number; isl?: number; shop?: string; d?: number; ax?: number; sec?: number; used?: boolean; zone?: string; }
export interface GateDef { id: string; x: number; wide: boolean; bx: number; }
export interface WorldData { inst: [string, string, number[]][]; signs: any[]; pts: Record<string, Pt[]>; doors: any[]; meta: any; boxes: number[][]; links: any[]; nav: any[]; vol: { o: number[]; d: number[]; n: number[] }; gates: GateDef[]; atlas: { pages: number }; }
const PROBES: Record<string, [number[], number[], number[]]> = {   // position, box min, box max
  hall: [[0, 9.2, 25], [-60, 6, 8], [60, 18.5, 44]], sec: [[-6, 8.4, 1.5], [-26, 6, -14], [14, 10.4, 8]], lounge: [[28, 8, -3], [14.3, 6, -14], [46, 9.9, 8]], duty: [[0, 8.2, -20], [-26, 6, -26], [26, 10.2, -14]],
  'shop:rest': [[-51, 8.2, -22], [-60, 6, -26], [-42, 9.8, -14]], 'shop:cafe': [[-34, 8.2, -21], [-42, 6, -26], [-26, 9.8, -14]], 'shop:lux': [[32, 8, -21.5], [26, 6, -26], [38, 9.8, -14]], 'shop:watch': [[43.5, 8.4, -21.8], [38, 6, -26], [49, 9.8, -14]], 'shop:book': [[53.8, 8.4, -21], [49, 6, -26], [60, 9.8, -14]],
  concW: [[-78, 8.8, -35], [-110, 6, -46], [-44, 14, -26]], concC: [[0, 8.8, -34], [-44, 6, -46], [44, 14, -26]], concE: [[84, 8.8, -36], [44, 6, -46], [110, 14, -26]], arr: [[0, 2.4, 28], [-60, 0, 8], [60, 4.7, 44]], bag: [[14, 2.4, -14], [-26.5, 0, -34], [40, 4.5, 18]], staff: [[-38, 7.8, 1], [-46, 6, -14], [-27.2, 9, 8]], bhs: [[-42, 3.2, -18], [-60, 0, -46], [-26.5, 5, 8]],
};
export class Airport {
  lods = new Lods(); data!: WorldData; group = new THREE.Group(); envs = new Map<string, ZoneEnv>(); col = new Collide(); zones = new Map<string, THREE.Object3D[]>(); protos = new Map<string, Amb[]>(); signs!: Signs; private vol!: Volume;
  async load(fine = true) {
    const [w, st, pr, mean, ph] = await Promise.all([json<WorldData>('world/world.json'), loadAmb('world/static.amb'), loadAmb('world/props.amb'), json('tex/mean.json'), json('ph/ph.json')]); this.data = w; setTextureInfo(mean, ph); for (const z of [...Object.keys(PROBES), 'ext']) this.envs.set(z, makeEnv()); this.signs = new Signs(this);
    const lms = Array.from({ length: w.atlas.pages }, (_, i) => { const f = (n: string) => { const t = tex(`world/lm${i}_${n}${fine ? '' : '_s'}.webp`, { full: true }); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.anisotropy = 1; return t; }; return { day: f('day'), lamp: f('lamp') }; });
    for (const m of st.meshes) { const [zone, mat, page] = m.name.split('|'); const ext = zone.startsWith('ext'); const o = new THREE.Mesh(m.geo, material(mat, { env: this.envs.get(this.envKey(zone)), envKey: this.envKey(zone), page: +page, lm: +page >= 0 ? lms[+page] : undefined, outdoor: ext && !zone.includes('near'), vcolor: false })); this.reg(o, zone, mat); }
    for (const m of pr.meshes) { const [p] = m.name.split('|'); const l = this.protos.get(p); if (l) l.push(m); else this.protos.set(p, [m]); } for (const [k, l] of this.protos) this.protos.set(k, fuse(l.map(q => ({ ...q, mat: q.mat ?? q.name.split('|')[1], geo: q.geo })), () => 0, false) as any);
    for (const [zone, name, rows] of w.inst) this.instances(zone, name, rows);
    for (const b of w.boxes) this.col.add(Collide.box(b)); for (const f of w.nav) void f;
    const voids = w.meta.voids || {}; for (const r of (w as any).walk || []) this.col.floors.push({ x0: r[0], z0: r[1], x1: r[2], z1: r[3], y: r[4], holes: voids[String(r[4])] || voids[r[4].toFixed(1)] });
    this.col.floors.push({ x0: -3000, z0: -3000, x1: 3000, z1: 3000, y: 0 }); for (const q of w.meta.ramps || []) { const a = [(q[0][0] + q[1][0]) / 2, q[0][1], (q[0][2] + q[1][2]) / 2], b = [(q[2][0] + q[3][0]) / 2, q[2][1], (q[2][2] + q[3][2]) / 2]; this.col.ramps.push({ a, b, w: Math.hypot(q[1][0] - q[0][0], q[1][2] - q[0][2]) }); }
    await this.loadVolume(); await this.signs.build(); await this.lods.build(this.zones, this.group);
  }
  envKey(z: string) { if (this.envs.has(z)) return z; const b = z.split(':')[0]; return this.envs.has(b) ? b : 'ext'; }
  private reg(o: THREE.Object3D, zone: string, mat: string) {
    o.name = zone + '|' + mat; const flat = /^(mark|decal|asphalt|concrete_apron|paving|grass)/.test(mat); const g = flat || mat.startsWith('glass') || mat.startsWith('emit') || mat.startsWith('screen'); o.castShadow = !g; o.receiveShadow = !mat.startsWith('emit'); o.matrixAutoUpdate = false; o.updateMatrix(); if (mat.startsWith('glass')) o.renderOrder = 5; const z = zone; const l = this.zones.get(z); if (l) l.push(o); else this.zones.set(z, [o]); this.group.add(o);
  }
  /** Instanced copies of a prototype. rows: x y z yaw sx sy sz per instance. */
  instances(zone: string, name: string, rows: number[], colors?: THREE.Color[], tiled = false): THREE.InstancedMesh[] {
    if (!tiled && rows.length / 7 > 60 && zone.startsWith('ext')) return this.split(zone, name, rows);
    const parts = this.protos.get(name); if (!parts) { console.warn('no proto', name); return []; } const n = rows.length / 7; const M = new THREE.Matrix4(), q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0); const out: THREE.InstancedMesh[] = []; const k = this.envKey(zone);
    for (const p of parts) { const im = new THREE.InstancedMesh(p.geo, material(p.mat, { env: this.envs.get(k), envKey: k, outdoor: zone.startsWith('ext') && !zone.includes('near'), screens: s => this.signs.screen(s) }), n); for (let i = 0; i < n; i++) { const r = rows.slice(i * 7, i * 7 + 7); M.compose(new THREE.Vector3(r[0], r[1], r[2]), q.setFromAxisAngle(Y, r[3]), new THREE.Vector3(r[4], r[5], r[6])); im.setMatrixAt(i, M); if (colors && p.mat.startsWith('case')) im.setColorAt(i, colors[i]); } im.computeBoundingSphere(); im.computeBoundingBox(); this.reg(im, zone, p.mat); if (['downlight', 'spot', 'fence'].includes(name) || name.startsWith('lt_') || p.mat.startsWith('vc')) im.castShadow = false; if (p.mat.startsWith('vc') || ['tray', 'stanchion', 'kiosk'].includes(name)) im.layers.set(1); out.push(im); } return out;
  }
  /** Break large outdoor sets into tiles so the frustum can reject them. */
  private split(zone: string, name: string, rows: number[]) { const t = new Map<string, number[]>(), S = zone === 'ext:trees' ? 900 : zone === 'ext:air' ? 1100 : 420; for (let i = 0; i < rows.length; i += 7) { const k = Math.floor(rows[i] / S) + ',' + Math.floor(rows[i + 2] / S); let l = t.get(k); if (!l) t.set(k, l = []); l.push(...rows.slice(i, i + 7)); } const out: THREE.InstancedMesh[] = []; for (const l of t.values()) out.push(...this.instances(zone, name, l, undefined, true)); return out; }
  private async loadVolume() { this.vol = await new Volume(this.data.vol).load('world/probes.bin'); for (const k of ['uVolA', 'uVolB', 'uVolN', 'uVolMin', 'uVolSize'] as const) G[k].value = this.vol.U[k].value as any; }
  /** Blend both baked light sets into the volume for the current hour. */
  mixVolume() { this.vol.mix(G.uDay.value, G.uLamp.value); }
  /** Mean irradiance at a point, used to normalise probe reflections. */
  irradiance(p: number[]) { return this.vol.at(p); }

  // ---- reflection probes
  private cube?: THREE.WebGLCubeRenderTarget; private cubeCam?: THREE.CubeCamera; private pm?: THREE.PMREMGenerator; private queue: string[] = []; private olds: THREE.WebGLRenderTarget[] = []; private rts = new Map<string, THREE.WebGLRenderTarget>();
  queueProbes(first?: string) { const all = Object.keys(PROBES); this.queue = first && all.includes(first) ? [first, ...all.filter(z => z !== first)] : all; }
  probePos(z: string) { return PROBES[z][0]; }
  get probesPending() { return this.queue.length; }
  captureNext(r: THREE.WebGLRenderer, scene: THREE.Scene, size: number, before: (zone: string) => void): boolean {
    const z = this.queue.shift(); if (!z) return false; if (!this.cube) { this.cube = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: false }); this.cubeCam = new THREE.CubeCamera(.2, 900, this.cube); this.cubeCam.layers.set(0); this.pm = new THREE.PMREMGenerator(r); }
    const [p, a, b] = PROBES[z], e = this.envs.get(z)!; before(z); this.cubeCam!.position.set(p[0], p[1], p[2]); this.cubeCam!.updateMatrixWorld(true); const on = G.uReflOn.value; G.uReflOn.value = 0; this.cubeCam!.update(r, scene); G.uReflOn.value = on; const rt = this.pm!.fromCubemap(this.cube.texture); const old = this.rts.get(z); this.rts.set(z, rt); e.tex.value = rt.texture; e.pos.value.set(p[0], p[1], p[2]); e.min.value.set(a[0], a[1], a[2]); e.max.value.set(b[0], b[1], b[2]); e.lum.value = this.irradiance(p); bindEnv(this.envs); if (old) this.olds.push(old); while (this.olds.length > 2) this.olds.shift()!.dispose(); return true;
  }
  private cabRt?: THREE.WebGLRenderTarget;
  /** One-off reflection capture for an aircraft cabin; box and position are in cabin space. */
  captureCabin(r: THREE.WebGLRenderer, scene: THREE.Scene, e: ZoneEnv, world: THREE.Vector3, yaw: number, size: number) {
    if (!this.pm || !this.cube) return; const cam = new THREE.CubeCamera(.15, 400, this.cube); cam.layers.enableAll(); cam.children.forEach(c => c.layers.enableAll()); cam.position.copy(world); cam.rotation.y = yaw; cam.updateMatrixWorld(true); const on = G.uReflOn.value; G.uReflOn.value = 0; cam.update(r, scene); G.uReflOn.value = on; const rt = this.pm.fromCubemap(this.cube.texture); e.tex.value = rt.texture; if (this.cabRt) this.olds.push(this.cabRt); this.cabRt = rt; bindEnv(this.envs); void size;
  }
  private skyRt?: THREE.WebGLRenderTarget;
  captureSky(r: THREE.WebGLRenderer, s: THREE.Scene) { this.pm ??= new THREE.PMREMGenerator(r); const rt = this.pm.fromScene(s, 0, .1, 100); const e = this.envs.get('ext')!; e.tex.value = rt.texture; e.lum.value = (G.uSkyUp.value.g + G.uSkyHz.value.g) * .5; bindEnv(this.envs); const o = this.skyRt; this.skyRt = rt; if (o) this.olds.push(o); }
  zoneAt(x: number, y: number, z: number): string { for (const k in PROBES) { const [, a, b] = PROBES[k]; if (x > a[0] - .1 && x < b[0] + .1 && y > a[1] - .5 && y < b[1] && z > a[2] - .1 && z < b[2] + .1) return k; } if (y < 4 && x > 40 && x < 84 && z > -34 && z < -26) return 'bag'; return 'ext'; }
  /** Zone level visibility from the camera position. */
  cull(x: number, y: number, z: number) {
    const cz = this.zoneAt(x, y, z), low = y < 4.9; const air = z < -13, ext = cz === 'ext'; const nearHallVoid = x < -34 && x > -60 && z > 6 && z < 24, nearConcVoid = x > 58 && x < 90 && z < -24;
    for (const [k, l] of this.zones) { const b = k.split(':')[0]; let v = true;
      if (b.startsWith('ext')) v = true;
      else if (ext) v = b === 'hall' || b.startsWith('conc') || b === 'arr' || b === 'bhs' || (b === 'shop' && z < -40);
      else if (low) v = b === 'arr' ? cz === 'arr' || cz === 'bag' : b === 'bag' ? cz === 'bag' || cz === 'arr' || (cz === 'bhs' && x > -34) : b === 'bhs' ? cz === 'bhs' || cz === 'bag' : b === 'hall' ? cz === 'arr' && nearHallVoid : b === 'concE' ? cz === 'bag' && nearConcVoid : false;
      else v = b === 'arr' ? nearHallVoid && !air : b === 'bag' ? nearConcVoid : b === 'bhs' ? false : b === 'staff' ? cz === 'staff' || cz === 'hall' || cz === 'sec' || (cz === 'duty' && x < 0) : b === 'lounge' ? cz === 'lounge' || cz === 'hall' || (cz === 'duty' && x > 8) : b === 'shop' ? air && cz !== 'lounge' : b === 'duty' ? cz !== 'staff' && (air || Math.abs(x) < 34) : b.startsWith('conc') ? air || cz === 'sec' : b === 'hall' ? !air || cz === 'lounge' || cz === 'sec' : b === 'sec' ? cz !== 'staff' : true;
      if ((l[0] as any)._v !== v) { (l[0] as any)._v = v; for (const o of l) o.visible = v; } }
    return cz;
  }
}
