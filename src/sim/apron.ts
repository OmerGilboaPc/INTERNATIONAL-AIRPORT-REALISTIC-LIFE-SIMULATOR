// Ground crew: marshalling aircraft in, working the belts and dollies, refuelling, the walk-round and the send-off.
import { Agent, pick, rand, Script } from './agent';
import type { Life } from './life';
import { GX, Ops, RATE } from './ops';
import { P3 } from './nav';
import { FIELD } from './tracks';
import { currentTurn, turn } from './schedule';

const N = FIELD.nose, VEST = '#2a3442', TROUSER = '#1f242b';
export class Apron {
  constructor(private life: Life, private ops: Ops) { life.onHire = () => this.hire(); }
  private hire() { const L = this.life, W = (i: number) => (i % 3 === 1 ? 'vestorange' : 'vest'); for (let g = 0; g < 5; g++) { const mk = (i: number, f: (a: Agent) => Script) => { const a = L.crewMember(W(i + g), VEST, TROUSER, undefined, i + g); a.role = 'ramp'; a.staff = true; a.speed = 1.3; a.place(GX[g] + 9 + i * .9, 0, -47.4 + (i % 2) * .7, Math.PI); a.gen = f(a); return a; }; mk(0, a => this.marshaller(a, g)); mk(1, a => this.loader(a, g, 0)); mk(2, a => this.loader(a, g, 1)); if (L.scale > .6) mk(3, a => this.fueller(a, g)); mk(4, a => this.lead(a, g)); } }
  private home(g: number, i: number): P3 { return [GX[g] + 9 + i * .9, 0, -47.4 + (i % 2) * .7]; }
  /** Walk in the open, no walk grid on the apron. */
  private *to(a: Agent, x: number, z: number, face?: number, via: P3[] = []): Script { yield* this.life.walk(a, [...via, [x, 0, z]], face); }
  private min(g: number) { return this.life.now - currentTurn(g, this.life.now).on; }
  private left(g: number) { return currentTurn(g, this.life.now).off - this.life.now; }
  private *rest(a: Agent, g: number, i: number, until: () => boolean): Script { const h = this.home(g, i); if (Math.hypot(a.x - h[0], a.z - h[2]) > 1) yield* this.to(a, h[0], h[2], Math.PI); while (!until()) { a.pose = pick(['stand', 'folded', 'phone', 'listen', 'idle']); a.hold = a.pose === 'phone' ? 'phone' : ''; a.want = Math.PI + rand(-.7, .7); yield rand(3, 8); } a.pose = a.hold = ''; }
  private *marshaller(a: Agent, g: number): Script {
    for (; ;) {
      const due = () => { const n = this.life.now, c = currentTurn(g, n), t = n < c.on ? c : turn(g, c.k + 1); return (t.on - n) * RATE; }; yield* this.rest(a, g, 0, () => due() < 46 && due() > 3); const x = GX[g]; a.speed = 1.7; yield* this.to(a, x, -54.4, Math.PI, [[x + 2, 0, -49.4]]); a.speed = 1.3; a.hold = 'baton'; a.pose = 'stand'; yield () => due() < 24 || due() > 400; a.pose = 'marshal'; yield () => due() < 1.2 || due() > 400; a.pose = 'hands_up'; yield 4; a.pose = 'stand'; yield 3; a.hold = ''; a.pose = '';
      yield* this.to(a, x + 2.6, -60.2, -Math.PI / 2 - .4, [[x + 3, 0, -55]]); a.pose = 'reach'; yield 3; a.pose = 'talk'; yield 5; a.pose = ''; yield* this.to(a, x + 3.4, -56.2, -Math.PI / 2);
    }
  }
  /** One belt loader each: bags from belt to dolly, later from dolly to belt. */
  private *loader(a: Agent, g: number, k: number): Script {
    for (; ;) {
      const job = () => this.ops.jobs[g].filter(j => j.kind === 'belt')[k], up = () => { const j = job(); return !!j && j.v.on && this.min(g) > j.t0 + 3 && this.min(g) < j.t1 - .4; }; yield* this.rest(a, g, 1 + k, up); const v = job()?.v; if (!v) { yield 3; continue; } const w = currentTurn(g, this.life.now).wide; const sx = v.x - (w ? 4.9 : 3.35), sz = v.z + (w ? 1.6 : -1.32); a.speed = 1.6; const side = GX[g] + 11 > v.x ? N + 5.6 : v.z + 4; yield* this.to(a, sx, sz, 0, [[GX[g] + 4, 0, side], [sx - 1.8, 0, side], [sx - 1.8, 0, sz]]); a.speed = 1.3;
      while (up() && this.min(g) > 0) { const m = this.min(g), idle = m > 19.5 && m < 23 || m > 35.5; if (idle) { a.pose = pick(['folded', 'stand']); a.want = -Math.PI / 2 + rand(-.6, .6); yield rand(2, 4); continue; } const flip = m < 20; a.want = flip ? 0 : Math.PI; a.pose = 'reach'; a.fast = rand(.95, 1.2); yield 1.5; a.want = flip ? Math.PI : 0; a.pose = 'serve'; yield rand(1.3, 1.9); } a.fast = 0; a.pose = ''; yield* this.to(a, this.home(g, 1 + k)[0], this.home(g, 1 + k)[2], Math.PI, [[a.x - 1.6, 0, a.z], [a.x - 1.6, 0, side], [GX[g] + 4, 0, side]]);
    }
  }
  private *fueller(a: Agent, g: number): Script {
    for (; ;) { const job = () => this.ops.jobs[g].find(j => j.kind === 'fuel'), up = () => { const j = job(); return !!j && j.v.on && this.min(g) > j.t0 + 3.2 && this.min(g) < j.t1 - .5; }; const h = this.home(g, 3); a.actor.on = false; a.place(h[0], 0, h[2]); yield up; const v = job()!.v; const s = Math.sin(v.yaw), c = Math.cos(v.yaw); a.place(v.x + c * 1.75 + s * 3.2, 0, v.z - s * 1.75 + c * 3.2, v.yaw + Math.PI); a.actor.on = true; const qx = v.x + c * 1.95 - s * 2.4, qz = v.z - s * 1.95 - c * 2.4; yield* this.to(a, qx, qz, v.yaw - Math.PI / 2); while (up()) { a.pose = pick(['reach', 'desk', 'folded', 'stand']); yield rand(4, 9); } a.pose = ''; yield* this.to(a, v.x + c * 1.75 + s * 3.2, v.z - s * 1.75 + c * 3.2); }
  }
  /** Turnaround lead: walk-round after arrival, headset at the nose, clear signal at push-back. */
  private *lead(a: Agent, g: number): Script {
    for (; ;) {
      yield* this.rest(a, g, 4, () => this.min(g) > 1.6 && this.left(g) > 4); const x = GX[g], w = currentTurn(g, this.life.now).wide, hw = w ? 4.2 : 3.2, e = w ? 17 : 11, L = w ? 58 : 32; yield* this.to(a, x + 4.6, N + 1.5, Math.PI); a.pose = 'call'; a.hold = 'call'; yield 4; a.pose = a.hold = '';
      for (const [px, pz, f] of [[x + hw + 1.2, N - (w ? 14 : 9), -Math.PI / 2], [x + e, N - (w ? 19 : 9.5), -Math.PI * .6], [x + e + 3, N - (w ? 34 : 19), -Math.PI / 2], [x + hw + 1, N - L * .75, -Math.PI / 2]] as number[][]) { yield* this.to(a, px, pz, f); a.pose = pick(['stand', 'folded', 'desk']); yield rand(3, 7); a.pose = ''; } yield* this.to(a, x + e + 3, N - (w ? 34 : 19)); yield* this.to(a, x + 5, N + 1.5, Math.PI + .5);
      while (this.left(g) > .8 && this.min(g) > 0) { a.pose = pick(['folded', 'stand', 'talk', 'call']); a.hold = a.pose === 'call' ? 'call' : ''; a.want = Math.PI + rand(-.8, .8); yield rand(4, 9); } a.pose = a.hold = ''; yield* this.to(a, x + (g === 4 ? -13 : 13), N + 1.2, -Math.PI * .75); a.pose = 'wave'; yield 9; a.pose = 'stand'; yield 5; a.pose = '';
    }
  }
}
