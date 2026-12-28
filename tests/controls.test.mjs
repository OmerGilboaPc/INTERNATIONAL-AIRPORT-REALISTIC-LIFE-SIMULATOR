import { test, before, after } from 'node:test'; import assert from 'node:assert/strict'; import { open } from './helpers.mjs';
// A phone held sideways, driven with real touch events; the page runs its own frame loop here.
let s, cdp; before(async () => { s = await open('q=low&h=10', { viewport: { width: 844, height: 390 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 }); cdp = await s.page.context().newCDPSession(s.page); }); after(() => s?.close());
const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) }); const ev = (f, a) => s.page.evaluate(f, a); const sleep = ms => new Promise(r => setTimeout(r, ms));

test('title screen starts the game with a tap', async () => {
  const b = s.page.locator('.pri').first(); await b.waitFor(); const box = await b.boundingBox(); await touch('touchStart', [[box.x + box.width / 2, box.y + box.height / 2]]); await touch('touchEnd', []); await s.page.waitForFunction(() => window.game.playing, null, { timeout: 240000 });
});

test('left thumb walks, right thumb looks around', async () => {
  await s.page.waitForFunction(() => game.input.enabled && !game.player.scripted && game.dark < .05, null, { timeout: 240000 }); const a = await ev(() => ({ p: game.player.world.toArray(), y: game.player.camYaw }));
  // Wait for the movement, not for a fixed time: without a graphics card a frame can take seconds.
  await touch('touchStart', [[120, 280]]); await touch('touchMove', [[120, 230]]); await s.page.waitForFunction(z => game.player.world.z < z - 1, a.p[2], { timeout: 400000, polling: 250 }).catch(() => { }); const w = await ev(() => game.player.world.toArray()); await touch('touchEnd', []);
  assert.ok(a.p[2] - w[2] > 1 && Math.abs(w[0] - a.p[0]) < .5, `walked straight ahead: ${w} from ${a.p}`);
  const stop = await ev(async () => { const P = game.player, d = []; for (let n = 0, z = P.world.z; n < 12; n++) { await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0))); d.push(Math.abs(P.world.z - z)); z = P.world.z; } return d; }); assert.ok(stop.at(-1) < .005, `stops after letting go: ${stop.map(v => v.toFixed(3))}`);
  await touch('touchStart', [[600, 200]]); for (let i = 1; i <= 8; i++) { await touch('touchMove', [[600 + i * 14, 200]]); await sleep(60); } await touch('touchEnd', []); await s.page.waitForFunction(y => Math.abs(game.player.camYaw - y) > .15, a.y, { timeout: 240000, polling: 250 }).catch(() => { }); const y = await ev(() => game.player.camYaw); assert.ok(Math.abs(y - a.y) > .15, `turned ${y - a.y}`);
});

test('controls are on screen, large enough and do not overlap', async () => {
  const r = await ev(() => [...document.querySelectorAll('.pads .ib, .tr .ib')].filter(b => b.offsetParent && getComputedStyle(b).visibility !== 'hidden').map(b => { const q = b.getBoundingClientRect(); return { n: b.title || b.getAttribute('aria-label'), x: q.x, y: q.y, w: q.width, h: q.height }; })); assert.ok(r.length >= 4, JSON.stringify(r));
  for (const b of r) { assert.ok(b.w >= 40 && b.h >= 40, `${b.n} is ${b.w}x${b.h}`); assert.ok(b.x >= 0 && b.y >= 0 && b.x + b.w <= 844 && b.y + b.h <= 390, `${b.n} off screen`); } for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) { const a = r[i], b = r[j]; assert.ok(a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y, `${a.n} overlaps ${b.n}`); }
});

test('menu, map and flight board open and fit the screen', async () => {
  for (const f of ['menu', 'map', 'fids']) { const q = await ev(async f => { const u = game.play.ui; u[f](); await new Promise(r => setTimeout(r, 400)); const p = document.querySelector('.panel').getBoundingClientRect(); const c = !!document.querySelector('.panel .x'); u.close(); return { x: p.x, y: p.y, r: p.right, b: p.bottom, c }; }, f); assert.ok(q.x >= -1 && q.y >= -1 && q.r <= 845 && q.b <= 391, `${f} ${JSON.stringify(q)}`); assert.ok(q.c, f + ' can be closed'); }
});

test('settings are kept, quality tiers switch, places are reachable', async () => {
  const r = await ev(async () => {
    const g = game, u = g.play.ui, o = { tiers: [], fell: [] }; for (const q of ['medium', 'high', 'ultra', 'low']) { g.setTier(q); await new Promise(r => setTimeout(r, 300)); o.tiers.push(g.e.q.name ?? q); } u.set.sens = 1.7; u.save(); o.saved = JSON.parse(localStorage.getItem('airport.settings')).sens;
    for (const [n, x, y, z] of [['Main entrance', 0, 6, 50], ['Departure hall', 0, 6, 38], ['Arrivals hall', 0, 0, 36], ['Reclaim', -5, 0, 5], ['Gates', 18, 6, -36], ['Apron', -8, 0, -47.5], ['Control room', -36, 6, -1], ['Forecourt', 20, 0, 52]]) { g.player.place(x, y, z, 0); for (let i = 0; i < 30; i++) g.player.update?.(1 / 30); await new Promise(r => setTimeout(r, 900)); if (Math.abs(g.player.world.y - y) > .3) o.fell.push([n, g.player.world.y]); } return o;
  });
  assert.equal(r.tiers.length, 4); assert.equal(r.saved, 1.7); assert.deepEqual(r.fell, []);
});

test('sound starts with the first tap and mixes ambience', async () => { const r = await ev(async () => { const a = game.audio; await new Promise(r => setTimeout(r, 1500)); return { state: a.ctx?.state, loops: Object.values(a.loops).filter(l => l.s).length }; }); assert.equal(r.state, 'running'); assert.ok(r.loops >= 1, 'ambience playing'); assert.deepEqual(s.errors, []); assert.deepEqual(s.missing, []); });
