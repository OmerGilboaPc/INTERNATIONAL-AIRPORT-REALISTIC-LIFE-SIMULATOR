// A walking person: route following, steering around others, luggage, and a script written as a generator.
import * as THREE from 'three';
import { Actor, Crowd } from '../people/crowd';
import { CASE_COL, Props } from '../people/props';
import { Leg, Nav, P3 } from './nav';
import { Flight } from './schedule';

export type Wait = number | (() => boolean); export type Script = Generator<Wait, void, any>;
let seed = 1; const R = Math.random; export const pick = <T>(l: T[]) => l[Math.floor(R() * l.length)]; export const rand = (a: number, b: number) => a + R() * (b - a);
export const wrap = (a: number) => { a %= Math.PI * 2; return a > Math.PI ? a - Math.PI * 2 : a < -Math.PI ? a + Math.PI * 2 : a; };
export class Agent {
  id = seed++; actor: Actor; x = 0; y = 0; z = 0; vx = 0; vz = 0; yaw = 0; want = 0; speed = 1.35; legs: Leg[] = []; li = 0; pi = 0; moving = false; run = false; r = .27; gen: Script | null = null; wait: Wait = 0; idle = 'stand'; pose = ''; sitting = false; staff = false; role = 'passenger'; flight: Flight | null = null; stage = 0; dead = false; ghost = 0; carry = ''; hold = ''; bag = -1; bagCol = CASE_COL[0]; pack = false; packCol = CASE_COL[0]; purse = false; cx = 0; cz = 0; ctilt = 0; cyaw = 0; trolley = false; zone = ''; zt = 0; stuck = 0; private lx = 0; private lz = 0; private st = 0; ride = 0; leader: Agent | null = null; seat: any = null; spot: any = null; look: { x: number; y: number; z: number } | null = null; note = ''; near = false; local: THREE.Matrix4 | null = null; stride = rand(.96, 1.05); queue: any = null; slot = -1; fast = 0; pause = 0; fixed = false;
  constructor(actor: Actor) { this.actor = actor; actor.scale = rand(.975, 1.03); }
  get arrived() { return !this.moving; }
  place(x: number, y: number, z: number, yaw = this.yaw) { this.x = x; this.y = y; this.z = z; this.yaw = this.want = yaw; this.cx = x - Math.sin(yaw) * .8; this.cz = z - Math.cos(yaw) * .8; this.vx = this.vz = 0; return this; }
  follow(l: Leg[]) { this.legs = l; this.li = this.pi = 0; this.moving = l.length > 0; this.sitting = false; this.pose = ''; this.stuck = 0; this.st = 0; this.lx = this.x; this.lz = this.z; }
  direct(pts: P3[]) { this.follow([{ kind: 'walk', pts }]); this.ghost = 99; }
  stop() { this.moving = false; this.legs = []; if (this.ghost > 50) this.ghost = 0; }
  /** Advance along the route; `near` returns people close by. */
  move(dt: number, nav: Nav, others: (a: Agent, f: (x: number, z: number, vx: number, vz: number, r: number) => void) => void) {
    this.ride = 0; if (this.pause > 0) this.pause -= dt; if (!this.moving || this.pause > 0 && this.legs[this.li].kind === 'walk' && this.ghost < 50) { this.vx *= Math.exp(-dt * 9); this.vz *= Math.exp(-dt * 9); if (Math.abs(this.vx) + Math.abs(this.vz) > .02 && !this.sitting && !this.fixed) { this.x += this.vx * dt; this.z += this.vz * dt; } const d = wrap(this.want - this.yaw); this.yaw += Math.sign(d) * Math.min(Math.abs(d), dt * 3.6 * Math.min(1, .25 + Math.abs(d))); return; }
    const leg = this.legs[this.li], t = leg.pts[this.pi]; let dx = t[0] - this.x, dz = t[2] - this.z, d = Math.hypot(dx, dz); const last = this.pi === leg.pts.length - 1, end = last && this.li === this.legs.length - 1;
    if (d < (end ? .12 : leg.kind !== 'walk' ? .1 : .42)) { if (leg.kind === 'walk' && this.ghost > 50 || leg.kind !== 'walk') this.y = t[1]; if (!last) this.pi++; else if (!end) { this.li++; this.pi = 0; if (this.legs[this.li].kind !== 'walk') { const q = this.legs[this.li].pts[0]; this.y = q[1]; } } else { this.stop(); return; } return; }
    dx /= d; dz /= d; const sp = this.speed * (this.run ? 2.1 : 1); let v = sp;
    if (leg.kind === 'ride' || leg.kind === 'stairs') { if (this.pi > 0) { const s = leg.pts[0]; const L = Math.hypot(t[0] - s[0], t[2] - s[2]); v = leg.kind === 'ride' ? .62 : .62 * this.speed; this.y = s[1] + (t[1] - s[1]) * Math.min(1, Math.max(0, 1 - d / L)); this.ride = leg.kind === 'ride' ? 1 : 0; } this.vx = dx * v; this.vz = dz * v; this.x += this.vx * dt; this.z += this.vz * dt; this.turn(Math.atan2(dx, dz), dt, 6); return; }
    if (this.ghost > 50) { const s = this.pi ? leg.pts[this.pi - 1] : null; if (s && Math.abs(s[1] - t[1]) > .01) { const L = Math.hypot(t[0] - s[0], t[2] - s[2]) || 1; this.y = s[1] + (t[1] - s[1]) * Math.min(1, Math.max(0, 1 - d / L)); } }
    if (end) v = Math.min(sp, .35 + d * 1.6); let ax = 0, az = 0, slow = 1; const free = this.ghost > 0; if (this.ghost > 0 && this.ghost < 50) this.ghost -= dt;
    if (!free) others(this, (ox, oz, ovx, ovz, r) => {
      const ex = ox - this.x, ez = oz - this.z, e = Math.hypot(ex, ez) || .01, m = this.r + r; if (e < m) { const k = (m - e) * 7; ax -= ex / e * k; az -= ez / e * k; }
      const rvx = dx * v - ovx, rvz = dz * v - ovz, cl = (ex * rvx + ez * rvz), rr = rvx * rvx + rvz * rvz; if (cl <= 0 || rr < .01) return; const tc = cl / rr; if (tc > 2.4) return; const px = ex - rvx * tc, pz = ez - rvz * tc, pd = Math.hypot(px, pz); const need = m + .16; if (pd > need) return; let sx = -dz, sz = dx; const side = px * sx + pz * sz; const s = Math.abs(side) < .04 ? (this.id % 5 ? -1 : 1) : -Math.sign(side); const k = (1 - tc / 2.4) * (1 - pd / need * .5) * 1.7; ax += sx * s * k; az += sz * s * k; if (e < m + .55 && ex * dx + ez * dz > 0) slow = Math.min(slow, Math.max(.08, (e - m) / .55)); });
    let wx = dx * v * slow + ax, wz = dz * v * slow + az; const w = Math.hypot(wx, wz), mx = sp * 1.12; if (w > mx) { wx *= mx / w; wz *= mx / w; } const k = 1 - Math.exp(-dt * 5.5); this.vx += (wx - this.vx) * k; this.vz += (wz - this.vz) * k; let nx = this.x + this.vx * dt, nz = this.z + this.vz * dt;
    if (this.ghost < 50) { const g = nav.grid(this.y); if (!g.open(nx, nz, true) && g.open(this.x, this.z, true)) { if (g.open(nx, this.z, true)) { nz = this.z; this.vz *= .5; } else if (g.open(this.x, nz, true)) { nx = this.x; this.vx *= .5; } else { nx = this.x; nz = this.z; this.vx *= .3; this.vz *= .3; if (free) { nx += dx * v * dt; nz += dz * v * dt; } } } } this.x = nx; this.z = nz; const s2 = Math.hypot(this.vx, this.vz); if (s2 > .15) this.turn(Math.atan2(this.vx, this.vz), dt, 7);
    this.st += dt; if (this.st > 1.6) { const g = Math.hypot(this.x - this.lx, this.z - this.lz); this.lx = this.x; this.lz = this.z; this.st = 0; if (g < .3 && this.ghost < 50) { this.stuck++; const e = leg.pts[leg.pts.length - 1]; const p = this.stuck < 7 ? nav.grid(this.y).path(this.x, this.z, e[0], e[2], this.staff, this.id + this.stuck) : null; if (p) { leg.pts = p; this.pi = 0; if (this.stuck > 2) this.ghost = 1.2; } else if (this.stuck >= 7) { this.ghost = 99; this.stuck = 0; } } else this.stuck = 0; }
  }
  private turn(y: number, dt: number, k: number) { const d = wrap(y - this.yaw); this.yaw = wrap(this.yaw + d * (1 - Math.exp(-dt * k))); this.want = this.yaw; }
  /** Push state to the visible body and its luggage. */
  show(dt: number, crowd: Crowd, cam: THREE.Vector3) {
    const a = this.actor; a.x = this.x; a.y = this.y; a.z = this.z; a.yaw = this.yaw; const v = Math.hypot(this.vx, this.vz); a.over = '';
    if (this.pose) { a.play(this.pose, .45); a.rate = this.fast || .92 + (this.id % 9) * .02; }
    else if (v > .22 && this.ride === 0) { const run = v > 2.05; const c = run ? 'run' : 'walk'; if (a.clip !== c) a.play(c, .22); a.rate = v / (crowd.clips.get(c)!.v * a.scale * a.v.h / 1.75) * this.stride; if (this.trolley) a.over = 'push'; else if (this.bag >= 0) a.over = 'drag'; else if (this.hold === 'phone' || this.hold === 'cup') a.over = 'hold'; else if (this.pack && this.id % 4 === 0) a.over = 'strap'; else if (this.purse) a.over = 'handbag'; }
    else { a.play(this.idle, .35); a.rate = .85 + (this.id % 11) * .03; if (this.trolley) a.over = 'push'; else if (this.purse && this.idle === 'stand') a.over = 'handbag'; }
    if (this.look) { const dx = this.look.x - this.x, dz = this.look.z - this.z, dy = this.look.y - this.y - 1.6; let q = wrap(Math.atan2(dx, dz) - this.yaw); if (Math.abs(q) > 1.5) q = 0; const p = -Math.atan2(dy, Math.hypot(dx, dz)); a.lookY += (q * .8 - a.lookY) * Math.min(1, dt * 4); a.lookP += (p * .7 - a.lookP) * Math.min(1, dt * 4); } else { a.lookY *= Math.exp(-dt * 3); a.lookP *= Math.exp(-dt * 3); }
    const near = Math.hypot(this.x - cam.x, this.z - cam.z) < 70 && Math.abs(this.y - cam.y) < 16; this.near = near; if (this.bag >= 0 && !this.trolley) this.dragCase(dt, v);
  }
  /** Draw what this person carries; runs after the skeletons are posed. */
  luggage(props: Props) {
    const a = this.actor, near = this.near && a.on; if (this.pack && a.shown) props.carried(a, 'pack', this.packCol); if (this.purse && a.shown) props.carried(a, 'handbag', this.packCol); if (this.hold && a.shown) props.carried(a, this.hold);
    if (this.trolley) { const f = .72, x = this.x + Math.sin(this.yaw) * f, z = this.z + Math.cos(this.yaw) * f; if (near) { props.at('trolley', x, this.y, z, this.yaw + Math.PI); props.lying(0, x + Math.sin(this.yaw) * .32, this.y + .22, z + Math.cos(this.yaw) * .32, this.yaw + Math.PI, this.bagCol); props.lying(1, x + Math.sin(this.yaw) * .26, this.y + .54, z + Math.cos(this.yaw) * .26, this.yaw + Math.PI, this.packCol); } }
    else if (this.bag >= 0 && near) props.case(this.bag, this.cx, this.y + .001, this.cz, this.cyaw, this.ctilt, this.bagCol, 1);
  }
  private dragCase(dt: number, v: number) {
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw); const go = v > .22 || this.ride > 0; const upright = !go || this.ride > 0; const hx = this.x - c * .30 - s * (upright ? 0 : .20), hz = this.z + s * .30 - c * (upright ? 0 : .20);
    if (!upright) { let dx = hx - this.cx, dz = hz - this.cz; const d = Math.hypot(dx, dz) || .01, L = .86; if (d > 3) { this.cx = hx - s * L; this.cz = hz - c * L; } else { this.cx = hx - dx / d * L; this.cz = hz - dz / d * L; } dx = hx - this.cx; dz = hz - this.cz; const y = Math.atan2(dx, dz); this.cyaw += wrap(y - this.cyaw) * Math.min(1, dt * 12); this.ctilt += (.88 - this.ctilt) * Math.min(1, dt * 8); }
    else { const tx = this.x - c * .42 - s * .06, tz = this.z + s * .42 - c * .06; const k = Math.min(1, dt * 5); if (Math.hypot(tx - this.cx, tz - this.cz) > .02 && this.ctilt > .06 || this.ride) { this.cx += (tx - this.cx) * k; this.cz += (tz - this.cz) * k; } this.cyaw += wrap(this.yaw - this.cyaw) * k; this.ctilt *= 1 - k; }
  }
}
