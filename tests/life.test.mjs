import { test, before, after } from 'node:test'; import assert from 'node:assert/strict'; import { open } from './helpers.mjs';
let s; before(async () => { s = await open(); await s.page.evaluate(() => game.enter()); }); after(() => s?.close()); const ev = (f, a) => s.page.evaluate(f, a);

test('passengers move on their own, spread out, and stay on walkable ground', async () => {
  const r = await ev(async () => {
    const g = game, L = g.life; T.at([0, 6, 30]); T.run(20, [], 0, 15); await T.wait(5); const start = new Map(L.all.map(a => [a, [a.x, a.z]])); const seen = new Set(), phases = [], bad = []; let close = 0, pairs = 0;
    for (let i = 0; i < 90; i++) {
      T.run(1, [], 0, 15); const up = L.all.filter(a => a.moving && !a.staff); for (const a of L.all) if (!Number.isFinite(a.x + a.y + a.z)) bad.push('nan');
      if (i % 10 === 0) { for (let p = 0; p < up.length; p++) for (let q = p + 1; q < up.length; q++) if (Math.abs(up[p].y - up[q].y) < 1) { const d = Math.hypot(up[p].x - up[q].x, up[p].z - up[q].z); if (d < 3) pairs++; if (d < .22) close++; } await T.wait(1); }
      for (const a of L.all) { const b = start.get(a); if (b && Math.hypot(a.x - b[0], a.z - b[1]) > 4) seen.add(a); }
    }
    return { all: L.all.length, staff: L.all.filter(a => a.staff).length, moved: seen.size, bad, close, pairs };
  });
  assert.ok(r.all > 120, `people ${r.all}`); assert.ok(r.staff > 40, `staff ${r.staff}`); assert.ok(r.moved > 25, `moved ${r.moved}`); assert.deepEqual(r.bad, []); assert.ok(r.close <= r.pairs * .06 + 2, `overlaps ${r.close} of ${r.pairs}`);
});

test('walking cycles are not in step with each other', async () => {
  const v = await ev(() => { const g = game; const p = g.life.all.filter(a => a.moving).map(a => a.actor.t ?? a.actor.time ?? a.actor.phase).filter(Number.isFinite); return p; });
  assert.ok(v.length > 8, `walkers ${v.length}`); const f = v.map(x => +(x % 1).toFixed(2)); assert.ok(new Set(f).size > f.length * .5);
});

test('aircraft follow the timetable without jumping, and stands are never shared', async () => {
  const r = await ev(async () => {
    const g = game, O = g.ops, jumps = [], phases = new Set(), last = new Map(); let clash = 0; T.at([0, 6, 30]);
    for (let i = 0; i < 1500; i++) { g.now += .1; O.update(.6, g.now, g.e.cam.position, 0, i); for (const v of O.visits.values()) { if (!v.on) { last.delete(v); continue; } phases.add(v.phase); const p = v.pose, q = last.get(v); if (q) { const d = Math.hypot(p.x - q[0], p.y - q[1], p.z - q[2]); if (d > 140) jumps.push([v.id, v.phase, d]); } last.set(v, [p.x, p.y, p.z]); } const on = [...O.visits.values()].filter(v => v.on && v.pose.y < 1); for (let a = 0; a < on.length; a++) for (let b = a + 1; b < on.length; b++) if (Math.hypot(on[a].pose.x - on[b].pose.x, on[a].pose.z - on[b].pose.z) < 22) clash++; if (i % 200 === 0) await T.wait(1); }
    return { jumps: jumps.slice(0, 5), clash, phases: [...phases] };
  });
  assert.deepEqual(r.jumps, []); assert.equal(r.clash, 0, 'aircraft overlap'); for (const p of ['approach', 'landing', 'taxiin', 'gate', 'push', 'taxi', 'roll', 'climb']) assert.ok(r.phases.includes(p), `${p} missing from ${r.phases}`);
});

test('ground vehicles, lifts and staff vehicles work', async () => {
  const r = await ev(async () => {
    const g = game, Y = g.play, P = g.player, o = {}; g.jump(610); T.run(1); const road = g.fleet.list.filter(v => v.on); const a = new Map(road.map(v => [v, [v.x, v.z]])); T.run(12, [], 0, 15); o.moving = road.filter(v => Math.hypot(v.x - a.get(v)[0], v.z - a.get(v)[1]) > 3).length;
    const l = g.machines.lifts[0]; P.place(l.p[0], 0, l.p[2] + 2, Math.PI); o.lift = await T.until(() => { if (l.at === 0 && l.state !== 'move' && l.door > .8) return true; if (/lift/.test(Y.spot?.label || '')) { const s = Y.spot; Y.spot = null; s.act(); } return false; }, 40); if (!o.lift) throw new Error('the lift never came'); P.place(l.p[0], 0, l.p[2], 0); o.lift = await T.until(() => { if (Math.abs(P.world.y - 6) < .1 && l.door > .9) return true; if (/Departures/.test(Y.spot?.label || '')) { const s = Y.spot; Y.spot = null; s.act(); } return false; }, 90);
    Y.setMode('staff'); o.drive = []; for (const d of Y.drive.list) { const v = d.v; for (const k of [1, -1]) { const e = (g.fleet.meta[v.type].W + .8) * k, x = v.x + Math.cos(v.yaw) * e, z = v.z - Math.sin(v.yaw) * e; P.place(x, g.e.air.col.ground(x, z, v.y + 1), z, v.yaw); Y.age = 1; T.run(.2); if (/Drive/.test(Y.spot?.label || '')) break; } T.use(/Drive/); const x = v.x, z = v.z; T.run(4, ['KeyW']); o.drive.push(Math.hypot(v.x - x, v.z - z) > 4); T.run(4, ['Space']); T.use(/Get out/); await T.wait(1); } return o;
  });
  assert.ok(r.moving >= 4, `vehicles moving ${r.moving}`); assert.ok(r.lift, 'lift'); assert.ok(r.drive.length >= 5 && r.drive.every(Boolean), JSON.stringify(r.drive)); assert.deepEqual(s.errors, []);
});
