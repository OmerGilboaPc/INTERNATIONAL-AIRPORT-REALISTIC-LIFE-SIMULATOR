// The player's own flight: walking on board, riding along through push-back, take-off and cruise, and coming back in with a later arrival.
import * as THREE from 'three';
import type { Game } from '../game';
import { Cabins } from '../world/cabin';
import { CloudSea } from '../world/clouds';
import { RATE, Visit } from './ops';
import { G } from '../core/shading';
import { arrivalTime, FIELD, Pose } from './tracks';
import { currentTurn, Turn, turn } from './schedule';

const SC = new THREE.Color(), L = new THREE.Vector3(), IM = new THREE.Matrix4();
export class FlightRide {
  visit: Visit | null = null; aboard = false; stage: 'gate' | 'taxi' | 'air' | 'cruise' | 'land' | 'in' = 'gate'; cruiseT = 0; cruiseLen = 95; pose: Pose = { x: 0, y: 0, z: 0, yaw: 0, pitch: 0, roll: 0, v: 0, steer: 0 }; clouds = new CloudSea(); busy = false; said = new Set<string>(); total = 120;
  onSay: (key: string, v: Visit) => void = () => { };
  constructor(private g: Game, public cabins: Cabins) { g.e.scene.add(this.clouds.mesh); }
  private say(k: string) { const v = this.visit!; const id = v.id + k; if (this.said.has(id)) return; this.said.add(id); this.onSay(k, v); }
  /** Closest aircraft on a stand whose cabin could be seen or entered from here. */
  private nearest(p: THREE.Vector3): Visit | null { const O = this.g.ops; let b: Visit | null = null, bd = 42; for (let g = 0; g < 5; g++) { const v = O.atGate(g); if (!v?.hi) continue; const m = v.hi.m, d = Math.hypot(p.x - v.x - m.doors[0].x, p.z - FIELD.nose - m.doors[0].z); if (d < bd) { bd = d; b = v; } } return b; }
  update(dt: number) {
    const g = this.g, P = g.player, C = this.cabins, O = g.ops; if (!this.aboard) { this.visit = this.nearest(P.world); if (!this.visit && C.ac) C.attach(null, null); } const v = this.visit; O.inside = this.aboard ? v : null; if (!v?.hi) { this.clouds.mesh.visible = false; return; }
    C.attach(v.hi, v.t); C.now = g.now; const M = C.data, d = M.door, grp = C.group!; const open = v.hi.doorOpen() > .9 && O.docked(v.g) && v.phase === 'gate';
    if (!this.aboard && open && !P.seat && !P.scripted) { L.copy(P.p).applyMatrix4(IM.copy(grp.matrixWorld).invert()); if (Math.abs(L.z + d[0]) < d[1] / 2 + .15 && L.x < d[2] - .04 && L.x > 0 && Math.abs(L.y) < .7) { P.enter(C.space!); this.aboard = true; O.inside = v; this.stage = 'gate'; this.say('welcome'); } }
    else if (this.aboard && open && !P.seat && P.p.x > d[2] + .16 && Math.abs(P.p.z + d[0]) < d[1]) { P.leave(); this.aboard = false; O.inside = null; C.ckWant = 0; }
    const p = v.pose, S = C.st; S.alt = p.y * (v.phase === 'cruise' ? 3.4 : 1); S.speed = p.v; S.pitch = p.pitch; S.roll = p.roll; S.head = -p.yaw; S.n1 = v.hi.n1; const inb = v.phase === 'gate' ? g.now < v.t.on + 12 : ['approach', 'landing', 'taxiin'].includes(v.phase); S.f = inb ? v.t.inb : v.t.out; S.inbound = inb;
    if (this.stage !== 'cruise') { S.left = v.phase === 'gate' && !inb || ['push', 'start', 'taxi', 'hold', 'roll'].includes(v.phase) ? 0 : inb ? Math.max(0, (v.t.on - g.now)) : this.total; S.prog = inb ? 1 - Math.min(1, Math.max(0, v.t.on - g.now) / 120) * .12 : v.phase === 'climb' ? .03 : 0; }
    const dark = g.e.sky.daylight < .35; C.mood = v.phase === 'gate' ? 'board' : ['roll', 'climb', 'landing', 'approach'].includes(v.phase) ? (dark ? 'night' : 'dim') : v.phase === 'cruise' ? (dark ? 'night' : 'cruise') : 'cruise'; if (this.aboard) this.ride(dt, v);
    C.update(dt, g.now, g.e.cam.position, this.aboard, open); P.shake = !this.aboard ? 0 : v.phase === 'roll' || v.phase === 'landing' && p.y < .5 ? Math.min(.006, p.v * .00009) : v.phase === 'climb' || v.phase === 'approach' ? .0012 : v.phase.startsWith('taxi') && p.v > 2 ? .0009 : 0;
  }
  private ride(dt: number, v: Visit) {
    const g = this.g, left = v.t.off - g.now; if (v.phase === 'gate' && left < 2.4 && left > 0) this.say('doors'); if (v.phase === 'push') { this.stage = 'taxi'; this.say('push'); } if (v.phase === 'taxi') this.say('safety'); if (v.phase === 'roll') { this.stage = 'air'; this.say('takeoff'); }
    if (v.phase === 'climb' && v.pose.y > 520 && !this.busy) this.fade(() => this.toCruise()); if (this.stage === 'cruise') this.cruise(dt); if (v.phase === 'approach') this.say('landing'); if (v.phase === 'taxiin') this.say('landed'); if (v.phase === 'gate' && this.stage === 'land') this.stage = 'gate';
  }
  private fade(f: () => void, text = '') { this.busy = true; this.g.fade(async () => { f(); this.busy = false; }, text); }
  private toCruise() { const g = this.g; this.stage = 'cruise'; this.cruiseT = 0; this.total = this.visit!.kind === 'w' ? 480 : 135; Object.assign(this.pose, { x: 0, y: 3000, z: 0, yaw: -Math.PI / 2, pitch: .035, roll: 0, v: 236, steer: 0 }); g.ops.hold = this.pose; g.outside(false); this.clouds.mesh.visible = true; this.say('cruise'); }
  private cruise(dt: number) {
    this.cruiseT += dt; const t = this.cruiseT, p = this.pose, C = this.cabins, u = Math.min(1, t / this.cruiseLen); p.roll = Math.sin(t * .11) * .045 + Math.sin(t * .37) * .006; p.pitch = .035 + Math.sin(t * .23) * .004; p.y = 3000 + Math.sin(t * .6) * .10 + Math.sin(t * 1.7) * .03; p.yaw = -Math.PI / 2 + Math.sin(t * .055) * .10; this.clouds.travel(dt, p); { const K = this.g.e.sky; this.clouds.light(this.g.e.cam.position, K.lightDir, SC.copy(K.sun.color).multiplyScalar(K.sun.intensity * .32), G.uSkyUp.value, G.uSkyHz.value); } C.st.prog = .06 + .88 * u; C.st.left = this.total * (1 - u) + 6; if (t > this.cruiseLen - 22) this.say('descent'); if (t > this.cruiseLen && !this.busy) this.fade(() => this.toArrival(), `Three days later, on the flight home from ${this.visit!.t.out.city}`);
  }
  /** Ends the cruise early. */
  skip() { if (this.stage === 'cruise' && !this.busy) this.cruiseT = Math.max(this.cruiseT, this.cruiseLen); }
  private toArrival() {
    const g = this.g, v0 = this.visit!, from = g.now + this.total * .5; let best: { t: Turn; g: number } | null = null, bs = 1e9; for (let q = 0; q < 5; q++) { const c = currentTurn(q, from); for (let k = c.k; k < c.k + 4; k++) { const t = turn(q, k); if (t.wide !== v0.t.wide || t.on < from + 24) continue; const s = t.on - from + (t.al === v0.t.al ? 0 : 160); if (s < bs) { bs = s; best = { t, g: q }; } } }
    const { t, g: gate } = best!; t.inb.city = v0.t.out.city; t.inb.iata = v0.t.out.iata;       // the flight home comes from the city you flew to
    const O = g.ops; O.hold = null; const v = O.visit(gate, t.k); const m = O.kit.meta[v.kind].gear; const at = t.on - Math.min(24, (arrivalTime(v.x, { n: m.n, m: m.m }) - 1) / RATE); O.inside = this.visit = v; this.stage = 'land'; this.clouds.mesh.visible = false; g.outside(true); g.jump(at); if (v.hi) this.cabins.attach(v.hi, v.t); g.player.space = this.cabins.space; 
  }
}
