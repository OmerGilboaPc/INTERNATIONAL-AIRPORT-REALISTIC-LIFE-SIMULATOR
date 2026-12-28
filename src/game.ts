// Wires the airport, its people and machines, the player and the interface into one frame loop.
import * as THREE from 'three';
import { Engine } from './core/engine';
import { onProgress, texturesReady } from './core/assets';
import { detect, PRESETS, Tier } from './core/quality';
import { Actor, Crowd } from './people/crowd';
import { Props } from './people/props';
import { Input } from './player/input';
import { Player } from './player/player';
import { Life } from './sim/life';
import { Agent } from './sim/agent';
import { Nav, P3 } from './sim/nav';
import { Ops } from './sim/ops';
import { Traffic } from './sim/traffic';
import { AircraftKit } from './world/aircraft';
import { FlightRide } from './sim/flight';
import { Cabins } from './world/cabin';
import { Door, Machines } from './world/machines';
import { Fleet } from './world/vehicles';

export class Game {
  e!: Engine; crowd = new Crowd(256); nav = new Nav(); props!: Props; life!: Life; fleet!: Fleet; ops!: Ops; traffic!: Traffic; machines!: Machines; input!: Input; player!: Player; rate = 6; paused = false; now = 600; q = new URLSearchParams(location.search); playing = false; badge = false; ride!: FlightRide; cabins!: Cabins; private fadeQ: { t: number; f: () => void | Promise<void>; stage: number } | null = null; dark = 0; out = true;
  async start() {
    const tier = (this.q.get('q') as Tier) || detect(); const canvas = document.querySelector<HTMLCanvasElement>('#view')!; const e = this.e = new Engine(canvas, PRESETS[tier]); onProgress(f => { const b = document.querySelector<HTMLElement>('#load .bar i'); if (b) b.style.width = Math.round(f * 100) + '%'; });
    const kit = new AircraftKit(e.air.envs.get('ext') || ({} as any), tier === 'low' ? 1024 : 2048); const veh = this.fleet = new Fleet(null as any); await Promise.all([e.air.load(), kit.load(), this.crowd.load({}), veh.load(), (this.cabins = new Cabins(this.crowd)).load()]); kit.env = (veh as any).env = e.air.envs.get('ext')!; e.scene.add(this.crowd.group, veh.group); if (this.q.has('cast')) this.castTest();
    this.now = +(this.q.get('h') || 10) * 60; await this.nav.load(e.air.data); this.machines = new Machines(e.air); e.scene.add(this.machines.group); this.ops = new Ops(kit, e.air, veh); e.scene.add(this.ops.group); this.traffic = new Traffic(veh, e.air.col); veh.setParked(e.air.data.meta.parked); this.ops.update(.01, this.now, e.cam.position, 1, 0); this.fleet.end();
    this.input = new Input(canvas); this.player = new Player(this.crowd, e.air.col, e.cam, this.input); this.player.ceiling = () => this.ceiling(); await texturesReady(); e.air.signs.now = this.now; e.setTime(this.now / 60, true);
    if (!this.q.has('cast')) {
      this.props = new Props(e.air, this.crowd); e.scene.add(this.props.group); e.hideForProbe = [this.crowd.group, this.props.group, veh.group, this.ops.group]; this.life = new Life(e.air, this.crowd, this.nav, this.props); this.ride = new FlightRide(this, this.cabins); this.life.ops = { docked: g => this.ops.docked(g) && !!this.ops.atGate(g), bridge: g => this.ops.walkway(g), boarded: (g, a) => this.seatPassenger(g, a) }; this.ops.onDoor = t => this.life.deboard(t); this.life.events.push((k, i) => { if (k === 'egate' || k === 'scan') this.machines.openFlap(k, i); }); this.life.populate(this.now);
      this.player.setLook({ v: 'm1', top: '#2f4f78', bottom: '#23262d', hair: '#2a1c12' }); this.player.actor.on = false; this.machines.allow = d => this.mayUse(d);
    }
    document.querySelector('#load')!.classList.add('done'); (window as any).ready = true; if (!this.q.has('shot')) { this.begin(); this.loop(); }
  }
  begin(x = 0, y = 6, z = 50, yaw = Math.PI) { this.playing = true; this.input.enabled = true; this.player.place(x, y, z, yaw); }
  /** Black out, run `f` while nothing is visible, and come back. */
  fade(f: () => void | Promise<void>) { if (this.fadeQ) { void f(); return; } this.fadeQ = { t: 0, f, stage: 0 }; }
  private fading(dt: number) { const q = this.fadeQ; if (!q) return; if (q.stage === 0) { this.dark = Math.min(1, this.dark + dt / .7); if (this.dark >= 1) { q.stage = 1; void Promise.resolve(q.f()).then(() => { q.stage = 2; q.t = 0; this.e.post.resetExposure(); }); } } else if (q.stage === 2) { q.t += dt; if (q.t > .35) { this.dark = Math.max(0, this.dark - dt / .9); if (this.dark <= 0) this.fadeQ = null; } } const el = document.querySelector<HTMLElement>('#fade'); if (el) el.style.opacity = String(this.dark); }
  /** Show or hide everything on the ground; hidden while cruising above the clouds. */
  outside(v: boolean) { this.out = v; this.e.air.group.visible = this.fleet.group.visible = this.props.group.visible = this.machines.group.visible = v; }
  /** Move the clock to another moment and set the whole airport up for it. */
  jump(m: number) { this.now = m; this.life.reset(m); this.e.air.signs.now = m; this.ops.update(.01, m, this.e.cam.position, this.e.q.lod, this.e.time); this.e.setTime(m / 60 % 24, true); }
  /** Boarding passengers walk down the aisle of a visible cabin and sit down; elsewhere they simply disappear through the door. */
  private seatPassenger(g: number, a: Agent) { const C = this.cabins, v = this.ride.visit; if (!C.ac || v?.g !== g || v.phase !== 'gate') return null; const o = C.claim(this.now); if (!o) return null; const T = this, e = C.group!.matrixWorld.elements, M = C.data; const W = (x: number, z: number): P3 => [x + e[12], e[13], z + e[14]]; const ax = C.kind === 'w' ? (o.x > 0 ? 1.02 : -1.02) : 0; return (function* () { a.speed = Math.min(a.speed, 1.05); yield* T.life.walk(a, [W(.55, -M.door[0]), W(ax, -M.door[0] - .6), W(ax, o.z + .1)]); if (C.ac && T.ride.visit === v) { yield .5; C.settle(o, a.actor, T.now); } })(); }
  private last = 0; private loop = (t = 0) => { requestAnimationFrame(this.loop); const dt = Math.min(.1, (t - this.last) / 1000 || .016); this.last = t; this.step(dt); };
  /** Highest point the camera may reach above the player. */
  private ceiling() { const p = this.player.world, z = this.e.air.zoneAt(p.x, p.y + 1, p.z); return p.y + ({ hall: 8.5, sec: 2.75, lounge: 2.7, duty: 3.1, arr: 3.2, bag: 3.2, staff: 2.4, bhs: 4.3, concW: 5, concC: 5, concE: 5 } as Record<string, number>)[z] || (z.startsWith('shop') ? p.y + 2.8 : 1e3); }
  /** Doors that do not open for everyone. */
  private mayUse(d: Door) { if (d.n.startsWith('gate')) return this.badge && this.ops.docked(+d.n[4] - 1); return this.badge; }
  private near = (d: Door, r: number) => { const g = d.n.startsWith('gate') ? +d.n[4] - 1 : -1; if (g >= 0 && !this.ops.docked(g)) return false; if (g >= 0) r = d.w / 2 + .9; for (const a of this.life?.all || []) if (a.actor.on && Math.abs(a.y - d.p[1]) < 1.2 && Math.abs(a.x - d.p[0]) < r && Math.abs(a.z - d.p[2]) < r && (!d.s || a.staff) && (g < 0 || Math.abs(a.x - d.p[0]) < .9 && a.moving)) return true; return false; };
  castTest() {
    const C = ['idle', 'walk', 'run', 'stand', 'phone', 'call', 'folded', 'talk', 'listen', 'desk', 'serve', 'guard', 'wand', 'wave', 'reach', 'scan', 'drink', 'marshal', 'sit', 'sit_phone', 'sit_cross', 'sit_type', 'sit_eat', 'sit_talk', 'sit_sleep', 'drive', 'hands_up', 'idle2', 'walk2', 'jump']; const T = ['#2f5d8a', '#b7433b', '#e8e2d4', '#24282e', '#6b7f52', '#d9b44a'], Bm = ['#33476a', '#20242b', '#7d7562', '#4a5563'], H = ['#2a1c12', '#6b4423', '#0f0d0c', '#b98d4f', '#8a8782']; let i = 0;
    for (const v of this.crowd.vars.values()) { const a = new Actor(v); a.x = (i % 11 - 5) * 1.0; a.y = 6; a.z = 20 - Math.floor(i / 11) * 2; a.setTint(v.kind === 'guard' ? '#e9eef4' : v.kind === 'crew' ? '#1c2b4a' : T[i % 6], v.kind === 'guard' ? '#1a1d24' : v.kind === 'crew' ? '#1c2b4a' : Bm[i % 4], H[i % 5]); a.clip = C[(i + (+(this.q.get('ci') || 0))) % C.length]; a.t = i * .37; this.crowd.add(a); i++; } console.info('walk', [...this.crowd.clips.values()].filter(c => c.v).map(c => c.name + ' ' + c.v.toFixed(2)).join(', '));
  }
  step(dt: number, draw = true) {
    const e = this.e, P = this.player, p = P.world, cam = e.cam.position; this.crowd.setEnv(e.air.envs.get('hall')!.tex.value); if (!this.paused) this.now += dt / 60 * this.rate; e.setTime(this.now / 60 % 24);
    this.fleet.night = 1 - e.sky.daylight; this.fleet.update(dt, cam, cam.z > 44 || cam.y > 14); if (this.playing) { this.input.poll(); Object.assign(this.life.player, { x: p.x, y: p.y, z: p.z, vx: P.vel.x, vz: P.vel.z }); Object.assign(this.traffic.player, { x: p.x, y: p.y, z: p.z }); }
    this.traffic.update(dt); this.ops.update(dt, this.now, cam, e.q.lod, e.time); this.machines.update(dt, this.now, cam, this.playing ? p : FAR, this.near); if (this.playing) { P.carried = !P.space && P.ground && this.machines.carry(p.x, p.y, p.z, P.carry); P.update(dt, e.zone !== 'ext' || !!P.space); this.ride.update(dt); const C = this.cabins; if (C.capture && draw && --C.capture === 0) { const m = C.group!.matrixWorld.elements, a = this.crowd.group.visible; this.crowd.group.visible = false; e.r.shadowMap.needsUpdate = false; e.air.captureCabin(e.r, e.scene, C.env, new THREE.Vector3().copy(C.env.pos.value).applyMatrix4(C.group!.matrixWorld), Math.atan2(m[8], m[10]), 128); C.env.lum.value = C.lum(); this.crowd.group.visible = a; } } this.fading(dt);
    if (this.life) this.life.update(dt, this.now, cam); this.crowd.update(dt, e.cam);
    if (this.life) { this.props.begin(); this.life.dressing(cam); this.machines.bags(this.props, cam, this.now); for (const b of this.ops.collect(cam)) this.props.raw(b.k, b.m, b.c); this.props.end(); } this.fleet.end(); if (draw) { e.air.signs.update(this.now); e.render(dt, cam); }
  }
  view(x: number, y: number, z: number, yaw: number, pitch: number, fov = 58) { const c = this.e.cam; c.position.set(x, y, z); c.rotation.set(THREE.MathUtils.degToRad(pitch), THREE.MathUtils.degToRad(yaw), 0, 'YXZ'); c.fov = fov; c.updateProjectionMatrix(); c.updateMatrixWorld(); }
}
const FAR = new THREE.Vector3(0, -999, 0);
