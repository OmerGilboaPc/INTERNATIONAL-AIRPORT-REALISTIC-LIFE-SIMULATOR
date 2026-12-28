// Landside traffic: car following along the departures viaduct, the arrivals forecourt and the airport road, plus roaming apron vehicles.
import * as THREE from 'three';
import { CAR_COL, Fleet, Veh } from '../world/vehicles';
import { Box, Collide } from '../world/collide';
import { Track } from './tracks';

interface Lane { t: Track; y: (x: number) => number; kerb: number; name: string; cars: Car[]; every: number; next: number; }
interface Car { v: Veh; s: number; lat: number; want: number; vel: number; v0: number; stop: number; dwell: number; state: 0 | 1 | 2 | 3; L: number; }
const R = Math.random, rand = (a: number, b: number) => a + R() * (b - a);
const ramp = (x: number) => { const a = Math.abs(x); return a <= 110 ? 5.86 : a >= 240 ? 0 : 5.86 * (.5 + .5 * Math.cos(Math.PI * (a - 110) / 130)); };
export class Traffic {
  lanes: Lane[] = []; roam: { v: Veh; tr: Veh[]; t: Track; p: number; wait: number; back: boolean }[] = []; player = { x: 0, y: -99, z: 0 }; private near: Box[] = []; density = 1; mine: Veh | null = null;
  constructor(public fleet: Fleet, col: Collide) {
    const mk = (name: string, p: [number, number, number?][], y: (x: number) => number, kerb: number, every: number) => this.lanes.push({ name, t: new Track(p.map(q => ({ x: q[0], z: q[1], r: q[2] ?? 40 })), { v: 14, ds: 1, v0: 14, v1: 14 }), y, kerb, cars: [], every, next: 0 });
    mk('up', [[620, 57.5], [250, 57.5], [225, 58.9], [-225, 58.9], [-250, 57.5], [-620, 57.5]], ramp, -4.5, 9); mk('low', [[620, 64], [262, 64], [234, 69.4, 30], [122, 69.4, 30], [96, 65.2, 30], [-96, 65.2, 30], [-122, 69.4, 30], [-234, 69.4, 30], [-262, 64], [-620, 64]], () => 0, -6.2, 10); mk('east', [[-620, 73.2], [620, 73.2]], () => 0, 0, 13); mk('east2', [[-620, 80.2], [620, 80.2]], () => 0, 0, 17);
    for (const l of this.lanes) for (let s = 30; s < l.t.len - 20; s += rand(70, 150)) this.spawn(l, s);
    const kinds: [string, string, number][] = [['tug', '#e8e9ea', 3], ['suv', '#e9b21c', 0], ['van', '#eef0f1', 0], ['apronbus', '#eef0f1', 0], ['tug', '#e9b21c', 0]]; kinds.forEach(([k, c, n], i) => { const v = new Veh(k, c); if (i === 1) v.extra = 'followsign'; if (i === 2) v.extra = 'lightbar'; const tr = Array.from({ length: n }, () => new Veh('dolly', '#2f5d9b')); fleet.list.push(v, ...tr); const t = new Track([{ x: -132, z: -50.2 }, { x: 132, z: -50.2, r: 1.36 }, { x: 132, z: -52.95, r: 1.36 }, { x: -132, z: -52.95, r: 1.36 }, { x: -132, z: -50.3 }], { v: 7, acc: 1, dec: 1.2, lat: 2.6, ds: .3 }); this.roam.push({ v, tr, t, p: t.time * i / kinds.length, wait: 0, back: false }); });
    for (let i = 0; i < 12; i++) { const b = Collide.box([0, -80, 0, 1, 1, 1, 0]); col.dyn.push(b); this.near.push(b); }
  }
  private spawn(l: Lane, s: number) {
    const r = R(); let k = r < .3 ? 'sedan' : r < .5 ? 'suv' : r < .68 ? 'hatch' : r < .8 ? 'van' : 'sedan', c = CAR_COL[Math.floor(R() * CAR_COL.length)], x = ''; const air = l.name === 'up' || l.name === 'low'; if (r >= .8 && air) { c = '#e7b416'; x = 'taxisign'; } if (l.name === 'low' && R() < .16) { k = R() < .5 ? 'bus' : 'coach'; c = k === 'bus' ? '#1f5f8c' : '#e9eaeb'; x = ''; } else if (!air && R() < .12) { k = 'boxtruck'; c = '#e6e8ea'; } else if (R() < .03) { k = 'sedan'; c = '#20386b'; x = 'lightbar'; }
    const v = new Veh(k, c); v.extra = x; this.fleet.list.push(v); const L = this.fleet.meta[k].L; let stop = -1; if (air && R() < .72) { const at = k === 'bus' || k === 'coach' ? (R() < .5 ? 44 : -44) + rand(-2, 2) : [-30, 0, 30][Math.floor(R() * 3)] + rand(-15, 15); let b = 0; for (let i = 0; i < l.t.n; i++) if (l.t.X[i] <= at) { b = i * l.t.ds; break; } stop = b; if (stop < s + 30) stop = -1; } l.cars.push({ v, s, lat: 0, want: 0, vel: 11, v0: rand(10, 13.5), stop, dwell: rand(16, 50), state: stop > 0 ? 0 : 3, L });
  }
  boxes() { return this.near; }
  /** Cars standing at the departures kerb. */
  kerb() { return this.lanes[0].cars.filter(c => c.state === 2).map(c => c.v); }
  update(dt: number) {
    const P = this.player; for (const l of this.lanes) {
      l.cars.sort((a, b) => b.s - a.s); l.next -= dt; if (l.next <= 0) { l.next = l.every * rand(.5, 1.6) / this.density; const last = l.cars[l.cars.length - 1]; if (!last || last.s > 22) this.spawn(l, 0); }
      for (let i = l.cars.length - 1; i >= 0; i--) if (l.cars[i].s > l.t.len - 2) { const v = l.cars[i].v, j = this.fleet.list.indexOf(v); if (j >= 0) this.fleet.list.splice(j, 1); l.cars.splice(i, 1); }
      for (const c of l.cars) {
        let v0 = c.v0; const [x, z] = l.t.xz(c.s / l.t.ds); if ((l.name === 'up' || l.name === 'low') && Math.abs(x) < 120) v0 = Math.min(v0, 7.5); let gap = 1e3, dv = 0; const see = (g: number, u: number) => { if (g < gap) { gap = g; dv = c.vel - u; } };
        for (const o of l.cars) if (o !== c && o.s > c.s && o.s - c.s < 60 && (Math.abs(o.lat - c.lat) < 2.1 || Math.abs(o.lat - c.want) < 1.6 && c.want !== c.lat)) see(o.s - c.s - (o.L + c.L) / 2, o.vel);
        if (c.state === 0 && c.s > c.stop - 34) { c.want = l.kerb; c.state = 1; } if (c.state === 1) { see(c.stop - c.s + 2.2, 0); if (c.vel < .15 && c.stop - c.s < 2.5) { c.state = 2; c.v.brake = true; } } if (c.state === 2) { c.dwell -= dt; if (c.dwell < 0) { const clear = !l.cars.some(o => o !== c && Math.abs(o.lat) < 2 && o.s > c.s - 26 && o.s < c.s + 9); if (clear) { c.state = 3; c.want = 0; } } }
        const y = l.y(x); if (Math.abs(P.y - y) < 1.6) { const dx = P.x - c.v.x, dz = P.z - c.v.z, f = dx * Math.sin(c.v.yaw) + dz * Math.cos(c.v.yaw), q = Math.abs(dx * Math.cos(c.v.yaw) - dz * Math.sin(c.v.yaw)); if (f > 0 && f < 26 && q < 1.7) see(f - c.L / 2 - .8, 0); }
        const T = 1.3, s0 = 2.1, a = 1.5, b = 2.4; const st = s0 + Math.max(0, c.vel * T + c.vel * dv / (2 * Math.sqrt(a * b))); let acc = a * (1 - (c.vel / v0) ** 4 - (gap < 900 ? (st / Math.max(.4, gap)) ** 2 : 0)); if (c.state === 2) acc = -4; acc = Math.max(-7, Math.min(a, acc)); c.vel = Math.max(0, c.vel + acc * dt); c.s += c.vel * dt; const lat0 = c.lat; c.lat += Math.sign(c.want - c.lat) * Math.min(Math.abs(c.want - c.lat), c.vel * dt * .26);
        const [px, pz] = l.t.xz(c.s / l.t.ds); void z; const yaw = l.t.yaw(Math.min(l.t.n - 3, c.s / l.t.ds)); const nx = -Math.cos(yaw), nz = Math.sin(yaw); void nx; const sgn = l.kerb ? 1 : 0; c.v.x = px; c.v.z = pz + c.lat * sgn; void nz; const dl = c.vel > .05 ? (c.lat - lat0) / Math.max(1e-3, c.vel * dt) : 0; const dir = Math.sin(yaw) < 0 ? 1 : -1; const wy = yaw + Math.atan(dl) * dir; c.v.yaw += Math.atan2(Math.sin(wy - c.v.yaw), Math.cos(wy - c.v.yaw)) * Math.min(1, dt * 4 + (c.v.dist > 300 ? 1 : 0)); c.v.steer = Math.max(-.5, Math.min(.5, (wy - c.v.yaw) * 2)); const e = 1.4, sx = Math.sin(yaw); c.v.y = l.y(px); c.v.pitch = -Math.atan2(l.y(px + sx * e) - l.y(px - sx * e), 2 * e); c.v.v = c.vel;
      }
    }
    for (const r of this.roam) { if (r.wait > 0) { r.wait -= dt; r.v.v = 0; r.tr.forEach(u => u.v = 0); continue; } r.p += dt; if (r.p > r.t.time) { r.p = 0; r.wait = rand(4, 40); } const i = r.t.idx(r.p), [x, z] = r.t.xz(i); const dx = P.x - x, dz = P.z - z, y = r.t.yaw(i), f = dx * Math.sin(y) + dz * Math.cos(y); if (P.y < 2 && f > 0 && f < 9 && Math.abs(dx * Math.cos(y) - dz * Math.sin(y)) < 1.6) { r.p -= dt; r.v.v = 0; continue; } r.v.x = x; r.v.z = z; r.v.yaw = y; r.v.v = r.t.v(i); let off = 1.7; for (const u of r.tr) { const L = this.fleet.meta[u.type].L / 2 + .55, j = Math.max(0, i - (off + L) / r.t.ds); const p = r.t.xz(j); u.x = p[0]; u.z = p[1]; u.yaw = r.t.yaw(Math.max(1, j)); u.v = r.v.v; off += L * 2; } }
    const c = this.fleet.list.filter(v => v.on && v !== this.mine && Math.hypot(v.x - P.x, v.z - P.z) < 22 && Math.abs(v.y - P.y) < 3).sort((a, b) => Math.hypot(a.x - P.x, a.z - P.z) - Math.hypot(b.x - P.x, b.z - P.z)); this.near.forEach((b, i) => { const v = c[i]; if (!v) { b.on = false; return; } const m = this.fleet.meta[v.type]; b.on = true; b.x = v.x; b.y = v.y + m.H / 2; b.z = v.z; b.hx = m.W; b.hy = m.H / 2; b.hz = m.L / 2; b.c = Math.cos(v.yaw); b.s = Math.sin(v.yaw); });
  }
}
