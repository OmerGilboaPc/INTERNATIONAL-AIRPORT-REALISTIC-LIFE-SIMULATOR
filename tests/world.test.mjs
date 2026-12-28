import { test, before, after } from 'node:test'; import assert from 'node:assert/strict'; import { open } from './helpers.mjs';
let s; before(async () => { s = await open('shot=1&q=high&h=10'); await s.page.evaluate(() => game.enter()); }); after(() => s?.close());
const VIEWS = { hall: [0, 6, 36], security: [-10, 6, 10], 'duty free': [0, 6, -16], gates: [18, 6, -34], lounge: [30, 6, -3], arrivals: [10, 0, 38], reclaim: [0, 0, 13], apron: [20, 0, -56], kerb: [-30, 6, 52], runway: [0, 0, -300] };

test('loads from a sub path without errors or missing files', () => { assert.deepEqual(s.errors, []); assert.deepEqual(s.missing, []); });

test('every area renders a lit, varied picture within the drawing budget', async () => {
  const r = await s.page.evaluate(async V => {
    const g = window.game; const out = {}; const c = document.createElement('canvas'); c.width = 96; c.height = 54; const x = c.getContext('2d', { willReadFrequently: true });
    for (const [n, p] of Object.entries(V)) { T.at(p); T.run(.4); g.e.post.resetExposure(); await T.render(3); g.step(.033); const info = g.e.r.info.render; x.drawImage(g.e.r.domElement, 0, 0, 96, 54); const d = x.getImageData(0, 0, 96, 54).data; let m = 0, v = 0; const k = d.length / 4; for (let i = 0; i < d.length; i += 4) m += d[i + 1] / k; for (let i = 0; i < d.length; i += 4) v += (d[i + 1] - m) ** 2 / k; out[n] = { mean: m, dev: Math.sqrt(v), calls: info.calls, tris: info.triangles }; }
    return out;
  }, VIEWS);
  for (const [n, q] of Object.entries(r)) { assert.ok(q.mean > 45 && q.mean < 225, `${n} brightness ${q.mean}`); assert.ok(q.dev > 14, `${n} contrast ${q.dev}`); assert.ok(q.calls < 2000, `${n} draw calls ${q.calls}`); assert.ok(q.tris < 9e6, `${n} triangles ${q.tris}`); }
});

test('the player walks, runs, turns and jumps', async () => {
  const r = await s.page.evaluate(() => {
    const P = game.player; const go = keys => { T.at([20, 6, 40]); T.run(.5); const a = P.world.clone(); T.run(2, keys, Math.PI / 2); return +P.world.distanceTo(a).toFixed(2); }; const walk = go(['KeyW']), run = go(['KeyW', 'ShiftLeft']); T.at([20, 6, 40]); T.run(.5); let top = 0; game.input.press('Space'); for (let i = 0; i < 30; i++) { game.step(1 / 30, false); top = Math.max(top, P.world.y - 6); } T.run(1); return { walk, run, top, land: P.world.y };
  });
  assert.ok(r.walk > 2 && r.walk < 5, `walk ${r.walk}`); assert.ok(r.run > r.walk * 1.7, `run ${r.run}`); assert.ok(r.top > .25 && r.top < 1.4, `jump ${r.top}`); assert.ok(Math.abs(r.land - 6) < .05);
});

test('twenty minutes of random walking never leaves the solid world', async () => {
  const r = await s.page.evaluate(async () => {
    const P = game.player, bad = []; let seed = 7; const R = () => (seed = (seed * 16807) % 2147483647) / 2147483647; const starts = [[0, 6, 36], [-45, 6, 30], [0, 6, -12], [40, 6, -34], [-70, 6, -34], [28, 6, 0], [0, 0, 38], [10, 0, 0], [-30, 6, 52], [20, 0, -56]];
    for (const p of starts) { T.at(p); T.run(.3); for (let i = 0; i < 60; i++) { T.run(1, [['KeyW', 'KeyW', 'KeyA', 'KeyD'][Math.floor(R() * 4)], ...(R() < .6 ? ['ShiftLeft'] : []), ...(R() < .15 ? ['Space'] : [])], R() * 6.28, 20); const w = P.world; if (!Number.isFinite(w.x + w.y + w.z) || w.y < -.6 || w.y > 13 || Math.abs(w.x) > 1500 || Math.abs(w.z) > 1500) { bad.push([p, w.toArray()]); break; } if (P.space || P.drive) break; } await T.wait(1); }
    return bad;
  });
  assert.deepEqual(r, []);
});

test('solid walls stop the player at full speed', async () => {
  const r = await s.page.evaluate(() => { const P = game.player; const hit = (p, yaw) => { T.at(p); T.run(.3); T.run(6, ['KeyW', 'ShiftLeft'], yaw); return P.world.toArray(); }; return { west: hit([-56, 6, 30], Math.PI / 2), glass: hit([-78, 6, -40], 0), belt: hit([-20, 0, 2], -Math.PI / 2) }; });
  assert.ok(r.west[0] > -60.2, `went through the hall wall ${r.west}`); assert.ok(r.glass[2] > -46.4, `went through the glass ${r.glass}`); assert.ok(r.belt[1] > -.1);
});

test('day, dusk and night all render', async () => {
  const r = await s.page.evaluate(async () => { const g = game, o = {}; T.at([20, 0, -56]); for (const h of [6, 12, 19, 23]) { g.jump ? g.jump(Math.floor(g.now / 1440) * 1440 + 1440 + h * 60) : 0; T.run(.3); await T.render(2); o[h] = { day: g.e.sky.daylight, lamps: g.e.sky.night }; } return o; });
  assert.ok(r[12].day > .9, JSON.stringify(r)); assert.ok(r[23].day < .1, JSON.stringify(r)); assert.ok(r[23].lamps > .8, JSON.stringify(r)); assert.deepEqual(s.errors, []);
});

test('resolution follows the frame time, and automatic graphics step down', async () => {
  const r = await s.page.evaluate(() => {
    const g = game, e = g.e, o = {}, feed = (ms, sec) => { let low = 0; for (let t = 0; t < sec * 1000; t += ms) if (e.pace(ms)) low++; return low; }; e.setQuality(e.q); feed(16.7, 5); o.fast = e.dyn; e.pace(5000); feed(16.7, 3); o.gap = e.dyn; feed(33.3, 40); o.steady30 = e.dyn; feed(16.7, 60); o.back = e.dyn;
    let t = 0; while (e.dyn > .56 && t < 60000) { e.pace(120); t += 120; } o.reactsIn = t / 1000; o.low = feed(120, 8); g.q.delete('q'); g.play.ui.set.q = 'auto'; g.setTier('medium'); g.easier(); o.tier = e.q.tier; g.easier(); o.last = e.q.tier; g.q.set('q', 'low'); e.setQuality(e.q); return o;
  });
  assert.equal(r.fast, 1); assert.equal(r.gap, 1, 'a single long gap changes nothing'); assert.ok(r.steady30 >= .79, `30 Hz display keeps ${r.steady30}`); assert.equal(r.back, 1); assert.ok(r.reactsIn < 5, `needs ${r.reactsIn} s`); assert.ok(r.low >= 1); assert.deepEqual([r.tier, r.last], ['low', 'low']);
});
