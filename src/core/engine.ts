// Renderer, quality settings and the frame: sun shadows, floor mirror, HDR scene and post chain.
import * as THREE from 'three';
import { G, patchChunks } from './shading';
import { setAniso, setTexScale } from './assets';
import { setLamps } from './materials';
import { isTouch, Quality } from './quality';
import { noiseTexture, Sky } from '../world/sky';
import { Mirror } from '../render/mirror';
import { Post } from '../render/post';
import { Airport } from '../world/airport';

export class Engine {
  r: THREE.WebGLRenderer; scene = new THREE.Scene(); cam = new THREE.PerspectiveCamera(58, 1, .08, 9000); sky: Sky; air = new Airport(); mirror: Mirror; post: Post; time = 0; frame = 0; dyn = 1; zone = 'hall'; private farAge = 99; private lastFocus = new THREE.Vector3(1e9, 0, 0); private skyAge = 0; private volAge = 0; private dirty = false; lamp = 1; auto = true; private win = { sum: 0, n: 0, min: 1e9, max: 0 }; private gap = false; private wait = 0; private drops = 0; private slow = 0;
  constructor(public canvas: HTMLCanvasElement, public q: Quality) {
    patchChunks(); this.r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, depth: false }); this.r.toneMapping = THREE.NoToneMapping; this.r.outputColorSpace = THREE.LinearSRGBColorSpace; this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFShadowMap; this.r.shadowMap.autoUpdate = false; this.r.info.autoReset = false;
    setAniso(Math.min(q.aniso, this.r.capabilities.getMaxAnisotropy())); setTexScale(isTouch() ? .5 : q.tex); this.sky = new Sky(noiseTexture()); this.scene.add(this.sky.group, this.air.group); this.cam.layers.enable(1); this.mirror = new Mirror(q.mirror || .3); this.post = new Post(this.r, q); this.applyShadow(); this.resize(); addEventListener('resize', () => this.resize());
  }
  private applyShadow() { const s = this.sky.sun.shadow, f = this.sky.far.shadow; s.mapSize.setScalar(this.q.shadow); f.mapSize.setScalar(Math.min(4096, this.q.shadow * (this.q.tier === 'low' ? 1 : 1))); s.bias = -.00025; s.normalBias = Math.max(.035, 4 * this.q.nearR / this.q.shadow); f.bias = -.0006; f.normalBias = .32; s.radius = 1.6; f.radius = 1.4; f.autoUpdate = false; s.map?.dispose(); (s as any).map = null; f.map?.dispose(); (f as any).map = null; this.farAge = 99; }
  setQuality(q: Quality) { this.q = q; this.dyn = 1; this.slow = this.drops = this.wait = 0; this.applyShadow(); this.mirror.scale = q.mirror || .3; this.post = new Post(this.r, q); this.resize(true); this.scene.traverse(o => { const m = (o as THREE.Mesh).material as THREE.Material; if (m && !Array.isArray(m)) m.needsUpdate = true; }); }
  /**
   * Follows the real frame time (ms) with the resolution, judged about once a second. Raising it again waits longer after every drop,
   * so it does not swing. A steady 30 frames a second is taken as the display's own limit (iPhone low power mode) and only costs a little.
   * Returns true when even the lowest resolution stays slow, so that a lower preset can take over.
   */
  pace(ms: number): boolean {
    if (!this.auto) return false; const long = ms > 1500; if (long && !this.gap) { this.gap = true; return false; } this.gap = long;     // one long gap: another tab, or a loading hitch
    const w = this.win; w.sum += ms; w.n++; w.min = Math.min(w.min, ms); w.max = Math.max(w.max, ms); if (w.sum < 1200 || w.n < 3) return false;
    const f = w.sum / w.n, steady = Math.abs(f - 33.3) < 1.5 && w.max - w.min < 6, low = steady ? .8 : .55; this.win = { sum: 0, n: 0, min: 1e9, max: 0 }; this.wait--; let t = this.dyn;
    if (f > 25 && t > low) t = Math.max(low, t * Math.min(.95, Math.max(.7, Math.sqrt(21 / f)))); else if (f < 17.6 && t < 1 && this.wait <= 0) t = Math.min(1, t * 1.07);
    if (t < this.dyn) { this.drops++; this.wait = Math.min(60, 3 * 2 ** this.drops); } if (Math.abs(t - this.dyn) > .004) { this.dyn = t; this.resize(); }
    this.slow = f > 38 && this.dyn < .56 ? this.slow + 1 : 0; if (this.slow < 3) return false; this.slow = 0; return true;
  }
  resize(force = false) { const w = innerWidth, h = innerHeight; const d = Math.min(devicePixelRatio || 1, this.q.dpr * (isTouch() ? 1.4 : 1)) * this.q.scale * this.dyn; this.r.setPixelRatio(1); const W = Math.round(w * d), H = Math.round(h * d); this.r.setSize(W, H, false); this.canvas.style.width = '100%'; this.canvas.style.height = '100%'; if (force) { this.post.w = 0; } this.post.setSize(W, H); this.mirror.setSize(W, H); G.uRes.value.set(W, H); this.cam.aspect = w / h; this.cam.updateProjectionMatrix(); }
  /** Set the clock; `jump` rebuilds all light at once. */
  setTime(hour: number, jump = false) {
    const ch = this.sky.setHour(hour, this.r, jump); if (ch || jump) { this.dirty = true; const d = this.sky.daylight; this.lamp = 1 - .28 * d; G.uLamp.value.setRGB(this.lamp, this.lamp, this.lamp); setLamps(.72 + .28 * (1 - d)); G.uApronOn.value = 1 - THREE.MathUtils.smoothstep(d, .12, .6); }
    if (jump) { this.air.mixVolume(); this.air.captureSky(this.r, this.sky.envScene); this.air.queueProbes(this.zone); while (this.air.probesPending) this.probe(); this.volAge = this.skyAge = 0; this.dirty = false; this.farAge = 99; this.lastFocus.x = 1e9; this.post.resetExposure(); }
  }
  hideForProbe: THREE.Object3D[] = []; notInMirror: THREE.Object3D[] = [];
  private probe() { const vis = this.hideForProbe.map(o => o.visible); this.hideForProbe.forEach(o => o.visible = false); this.air.captureNext(this.r, this.scene, this.q.probe, z => { const p = ({ hall: [0, 9.2, 25] } as any)[z]; void p; this.cullFor(z); }); this.hideForProbe.forEach((o, i) => o.visible = vis[i]); this.air.cull(this.cam.position.x, this.cam.position.y, this.cam.position.z); }
  private cullFor(z: string) { const e = this.air.probePos(z); this.air.cull(e[0], e[1], e[2]); }
  render(dt: number, focus: THREE.Vector3) {
    this.time += dt; this.frame++; G.uTime.value = this.time; const c = this.cam; c.updateMatrixWorld(); this.air.lods.tol = 1.1 / this.q.lod; this.air.lods.update(c); const p = c.position; this.zone = this.air.cull(p.x, p.y, p.z); this.r.info.reset();
    if (this.dirty) { this.volAge += dt; this.skyAge += dt; if (this.volAge > 4) { this.air.mixVolume(); this.volAge = 0; } if (this.skyAge > 14) { this.air.captureSky(this.r, this.sky.envScene); this.air.queueProbes(this.zone); this.skyAge = 0; this.dirty = false; } } if (this.air.probesPending && this.frame % 24 === 0) this.probe();
    this.farAge += dt; const due = this.q.far && (this.lastFocus.distanceTo(focus) > 45 || this.farAge > 6); if (due) { this.lastFocus.copy(focus); this.farAge = 0; } this.sky.place(focus, this.q.nearR, 340, due); if (due) this.sky.far.shadow.needsUpdate = true;
    const out = this.zone === 'ext'; const y = p.y > 5.2 ? 6 : 0; const useM = this.q.mirror > 0 && !out && p.y - y < 9; if (useM) { this.r.shadowMap.needsUpdate = false; const hid = this.notInMirror.filter(o => o.visible); for (const [k, l] of this.air.zones) if (k.startsWith('ext:') && k !== 'ext:near') for (const o of l) if (o.visible) hid.push(o); for (const o of hid) o.visible = false; this.mirror.render(this.r, this.scene, c, y); for (const o of hid) o.visible = true; } else G.uReflOn.value = 0;
    this.r.shadowMap.needsUpdate = true; this.r.setRenderTarget(this.post.main); this.r.setClearColor(0, 1); this.r.clear(); this.r.render(this.scene, c); this.post.render(c, dt, this.time);
  }
}
