import * as THREE from 'three';
import { Engine } from './core/engine';
import { detect, PRESETS, Tier } from './core/quality';
import { Aircraft, AircraftKit } from './world/aircraft';
import { Actor, Crowd } from './people/crowd';
import { Nav } from './sim/nav';
import { Props } from './people/props';
import { Life } from './sim/life';
import { currentTurn } from './sim/schedule';
import { onProgress, texturesReady } from './core/assets';
export class Game {
  e!: Engine; crowd = new Crowd(256); nav = new Nav(); props!: Props; life!: Life; now = 600; q = new URLSearchParams(location.search); free: number[] | null = null;
  async start() {
    const tier = (this.q.get('q') as Tier) || detect(); const e = this.e = new Engine(document.querySelector('#view')!, PRESETS[tier]); onProgress(f => { const b = document.querySelector<HTMLElement>('#load .bar i'); if (b) b.style.width = Math.round(f * 100) + '%'; });
    const kit = new AircraftKit(e.air.envs.get('ext') || ({} as any)); await Promise.all([e.air.load(), kit.load(), this.crowd.load({})]); e.scene.add(this.crowd.group); if (this.q.has('cast')) this.castTest(); kit.env = e.air.envs.get('ext')!; [[-80, 'w', 0], [-30, 'n', 1], [10, 'n', 3], [50, 'n', 4], [90, 'n', 2]].forEach(([x, k, al], i) => { const a = new Aircraft(kit, k as any, al as number, 0, i); a.g.position.set(x as number, 0, -58); e.scene.add(a.g); a.g.updateMatrixWorld(); if (i === 1) { a.door(0, 1, true); a.update(3, 0); a.update(3, 0); } }); await texturesReady(); this.now = +(this.q.get('h') || 10) * 60; e.air.signs.now = this.now; e.setTime(this.now / 60, true); if (!this.q.has('cast')) { await this.nav.load(e.air.data); this.props = new Props(e.air, this.crowd); e.scene.add(this.props.group); this.life = new Life(e.air, this.crowd, this.nav, this.props); this.life.ops = { docked: g => { const t = currentTurn(g, this.now); return this.now > t.on + 2 && this.now < t.off - 1.5; }, bridge: g => { const b = e.air.data.gates[g].bx; return [[b, 5.4, -53], [b, 5.4, -58], [b - 8, 5, -64]]; }, boarded: () => false }; this.life.populate(this.now); }
    document.querySelector('#load')!.classList.add('done'); (window as any).ready = true; if (!this.q.has('shot')) this.loop();
  }
  private last = 0; private loop = (t = 0) => { requestAnimationFrame(this.loop); const dt = Math.min(.1, (t - this.last) / 1000 || .016); this.last = t; this.step(dt); };
  castTest() {
    const C = ['idle', 'walk', 'run', 'stand', 'phone', 'call', 'folded', 'talk', 'listen', 'desk', 'serve', 'guard', 'wand', 'wave', 'reach', 'scan', 'drink', 'marshal', 'sit', 'sit_phone', 'sit_cross', 'sit_type', 'sit_eat', 'sit_talk', 'sit_sleep', 'drive', 'hands_up', 'idle2', 'walk2']; const T = ['#2f5d8a', '#b7433b', '#e8e2d4', '#24282e', '#6b7f52', '#d9b44a'], Bm = ['#33476a', '#20242b', '#7d7562', '#4a5563'], H = ['#2a1c12', '#6b4423', '#0f0d0c', '#b98d4f', '#8a8782']; let i = 0;
    for (const v of this.crowd.vars.values()) { const a = new Actor(v); a.x = (i % 11 - 5) * 1.0; a.y = 6; a.z = 20 - Math.floor(i / 11) * 2; a.setTint(v.kind === 'guard' ? '#e9eef4' : v.kind === 'crew' ? '#1c2b4a' : T[i % 6], v.kind === 'guard' ? '#1a1d24' : v.kind === 'crew' ? '#1c2b4a' : Bm[i % 4], H[i % 5]); a.clip = C[(i + (+(this.q.get('ci') || 0))) % C.length]; a.t = i * .37; this.crowd.add(a); i++; } console.info('walk', [...this.crowd.clips.values()].filter(c => c.v).map(c => c.name + ' ' + c.v.toFixed(2)).join(', '));
  }
  step(dt: number) { this.crowd.setEnv(this.e.air.envs.get('hall')!.tex.value); if (this.life) { this.now += dt * .1; this.life.update(dt, this.now, this.e.cam.position); } this.crowd.update(dt, this.e.cam); if (this.life) { this.props.begin(); this.life.dressing(this.e.cam.position); this.props.end(); } this.e.air.signs.update(this.now); this.e.render(dt, this.e.cam.position); }
  view(x: number, y: number, z: number, yaw: number, pitch: number, fov = 58) { const c = this.e.cam; c.position.set(x, y, z); c.rotation.set(THREE.MathUtils.degToRad(pitch), THREE.MathUtils.degToRad(yaw), 0, 'YXZ'); c.fov = fov; c.updateProjectionMatrix(); c.updateMatrixWorld(); }
}
