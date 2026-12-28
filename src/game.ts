import * as THREE from 'three';
import { Engine } from './core/engine';
import { detect, PRESETS, Tier } from './core/quality';
import { Aircraft, AircraftKit } from './world/aircraft';
import { onProgress, texturesReady } from './core/assets';
export class Game {
  e!: Engine; now = 600; q = new URLSearchParams(location.search); free: number[] | null = null;
  async start() {
    const tier = (this.q.get('q') as Tier) || detect(); const e = this.e = new Engine(document.querySelector('#view')!, PRESETS[tier]); onProgress(f => { const b = document.querySelector<HTMLElement>('#load .bar i'); if (b) b.style.width = Math.round(f * 100) + '%'; });
    const kit = new AircraftKit(e.air.envs.get('ext') || ({} as any)); await Promise.all([e.air.load(), kit.load()]); kit.env = e.air.envs.get('ext')!; [[-80, 'w', 0], [-30, 'n', 1], [10, 'n', 3], [50, 'n', 4], [90, 'n', 2]].forEach(([x, k, al], i) => { const a = new Aircraft(kit, k as any, al as number, 0, i); a.g.position.set(x as number, 0, -58); e.scene.add(a.g); a.g.updateMatrixWorld(); if (i === 1) { a.door(0, 1, true); a.update(3, 0); a.update(3, 0); } }); await texturesReady(); this.now = +(this.q.get('h') || 10) * 60; e.air.signs.now = this.now; e.setTime(this.now / 60, true); document.querySelector('#load')!.classList.add('done'); (window as any).ready = true; if (!this.q.has('shot')) this.loop();
  }
  private last = 0; private loop = (t = 0) => { requestAnimationFrame(this.loop); const dt = Math.min(.1, (t - this.last) / 1000 || .016); this.last = t; this.step(dt); };
  step(dt: number) { this.e.air.signs.update(this.now); this.e.render(dt, this.e.cam.position); }
  view(x: number, y: number, z: number, yaw: number, pitch: number, fov = 58) { const c = this.e.cam; c.position.set(x, y, z); c.rotation.set(THREE.MathUtils.degToRad(pitch), THREE.MathUtils.degToRad(yaw), 0, 'YXZ'); c.fov = fov; c.updateProjectionMatrix(); c.updateMatrixWorld(); }
}
