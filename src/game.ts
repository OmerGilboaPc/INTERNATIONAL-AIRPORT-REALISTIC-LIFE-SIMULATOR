import * as THREE from 'three';
import { Engine } from './core/engine';
import { detect, PRESETS, Tier } from './core/quality';
import { Aircraft, AircraftKit } from './world/aircraft';
import { Actor, Crowd } from './people/crowd';
import { Nav } from './sim/nav';
import { Props } from './people/props';
import { Life } from './sim/life';
import { Ops } from './sim/ops';
import { Traffic } from './sim/traffic';
import { Fleet } from './world/vehicles';
import { onProgress, texturesReady } from './core/assets';
export class Game {
  e!: Engine; crowd = new Crowd(256); nav = new Nav(); props!: Props; life!: Life; fleet!: Fleet; ops!: Ops; traffic!: Traffic; rate = 6; paused = false; now = 600; q = new URLSearchParams(location.search); free: number[] | null = null;
  async start() {
    const tier = (this.q.get('q') as Tier) || detect(); const e = this.e = new Engine(document.querySelector('#view')!, PRESETS[tier]); onProgress(f => { const b = document.querySelector<HTMLElement>('#load .bar i'); if (b) b.style.width = Math.round(f * 100) + '%'; });
    const kit = new AircraftKit(e.air.envs.get('ext') || ({} as any), tier === 'low' ? 1024 : 2048); const veh = this.fleet = new Fleet(null as any); await Promise.all([e.air.load(), kit.load(), this.crowd.load({}), veh.load()]); kit.env = (veh as any).env = e.air.envs.get('ext')!; e.scene.add(this.crowd.group, veh.group); if (this.q.has('cast')) this.castTest();
    this.now = +(this.q.get('h') || 10) * 60; await this.nav.load(e.air.data); this.ops = new Ops(kit, e.air, veh); e.scene.add(this.ops.group); this.traffic = new Traffic(veh, e.air.col); veh.setParked(e.air.data.meta.parked); this.ops.update(.01, this.now, e.cam.position, 1, 0); this.fleet.end(); await texturesReady(); e.air.signs.now = this.now; e.setTime(this.now / 60, true);
    if (!this.q.has('cast')) { this.props = new Props(e.air, this.crowd); e.scene.add(this.props.group); e.hideForProbe = [this.crowd.group, this.props.group, veh.group, this.ops.group]; this.life = new Life(e.air, this.crowd, this.nav, this.props); this.life.ops = { docked: g => this.ops.docked(g) && !!this.ops.atGate(g), bridge: g => this.ops.walkway(g), boarded: () => false }; this.ops.onDoor = t => this.life.deboard(t); this.life.populate(this.now); }
    document.querySelector('#load')!.classList.add('done'); (window as any).ready = true; if (!this.q.has('shot')) this.loop();
  }
  private last = 0; private loop = (t = 0) => { requestAnimationFrame(this.loop); const dt = Math.min(.1, (t - this.last) / 1000 || .016); this.last = t; this.step(dt); };
  castTest() {
    const C = ['idle', 'walk', 'run', 'stand', 'phone', 'call', 'folded', 'talk', 'listen', 'desk', 'serve', 'guard', 'wand', 'wave', 'reach', 'scan', 'drink', 'marshal', 'sit', 'sit_phone', 'sit_cross', 'sit_type', 'sit_eat', 'sit_talk', 'sit_sleep', 'drive', 'hands_up', 'idle2', 'walk2']; const T = ['#2f5d8a', '#b7433b', '#e8e2d4', '#24282e', '#6b7f52', '#d9b44a'], Bm = ['#33476a', '#20242b', '#7d7562', '#4a5563'], H = ['#2a1c12', '#6b4423', '#0f0d0c', '#b98d4f', '#8a8782']; let i = 0;
    for (const v of this.crowd.vars.values()) { const a = new Actor(v); a.x = (i % 11 - 5) * 1.0; a.y = 6; a.z = 20 - Math.floor(i / 11) * 2; a.setTint(v.kind === 'guard' ? '#e9eef4' : v.kind === 'crew' ? '#1c2b4a' : T[i % 6], v.kind === 'guard' ? '#1a1d24' : v.kind === 'crew' ? '#1c2b4a' : Bm[i % 4], H[i % 5]); a.clip = C[(i + (+(this.q.get('ci') || 0))) % C.length]; a.t = i * .37; this.crowd.add(a); i++; } console.info('walk', [...this.crowd.clips.values()].filter(c => c.v).map(c => c.name + ' ' + c.v.toFixed(2)).join(', '));
  }
  step(dt: number) {
    const e = this.e, cam = e.cam.position; this.crowd.setEnv(e.air.envs.get('hall')!.tex.value); if (!this.paused) this.now += dt / 60 * this.rate; e.setTime(this.now / 60 % 24);
    this.fleet.night = 1 - e.sky.daylight; this.fleet.update(dt, cam, cam.z > 44 || cam.y > 14); this.traffic.update(dt); this.ops.update(dt, this.now, cam, e.q.lod, e.time); if (this.life) this.life.update(dt, this.now, cam); this.crowd.update(dt, e.cam);
    if (this.life) { this.props.begin(); this.life.dressing(cam); for (const b of this.ops.collect(cam)) this.props.raw(b.k, b.m, b.c); this.props.end(); } this.fleet.end(); e.air.signs.update(this.now); e.render(dt, cam);
  }
  view(x: number, y: number, z: number, yaw: number, pitch: number, fov = 58) { const c = this.e.cam; c.position.set(x, y, z); c.rotation.set(THREE.MathUtils.degToRad(pitch), THREE.MathUtils.degToRad(yaw), 0, 'YXZ'); c.fov = fov; c.updateProjectionMatrix(); c.updateMatrixWorld(); }
}
