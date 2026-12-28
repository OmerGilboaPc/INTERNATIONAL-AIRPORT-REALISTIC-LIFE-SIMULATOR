import { test, before, after } from 'node:test'; import assert from 'node:assert/strict'; import { open } from './helpers.mjs';
// The visit is kept in the browser: leaving the page or losing the graphics context must not lose it.
let s; before(async () => { s = await open('q=low&h=10'); await ready(); }); after(() => s?.close()); const ev = (f, a) => s.page.evaluate(f, a); const LONG = { timeout: 240000 };
const ready = async () => { await s.page.waitForFunction('window.ready', null, LONG); await ev(() => { game.gone = true; }); }; const playing = () => s.page.waitForFunction(() => game.playing, null, LONG);
// Nothing here depends on the picture. Without a graphics card undrawn frames hold up the page change for minutes, so drawing stops at once.
const reload = async () => { await s.page.reload({ timeout: 240000 }); await ready(); };
const state = () => ev(() => ({ now: game.now, p: game.player.world.toArray(), label: game.play.trip?.label, city: game.play.trip?.t.out.city, wallet: game.play.wallet, playing: game.playing, sec: game.play.trip?.sec }));

test('leaving the page keeps the visit, Continue brings it back', async () => {
  assert.equal(await s.page.locator('.ghost').count(), 0, 'no Continue on the first visit'); await s.page.locator('.pri').first().evaluate(b => b.click()); await playing();
  await ev(() => { const g = game, Y = g.play; g.jump(735); const t = Y.options()[1]; Y.checkIn(t, { i: 40, label: '12C', cls: 'e' }, false); Y.ui.close(); Y.trip.sec = Y.trip.pass = true; Y.wallet = 211; g.player.place(20, 6, -36, 1); }); const a = await state(); assert.ok(a.city);
  await reload(); const b = s.page.locator('.ghost'); await b.waitFor(LONG); assert.match(await b.innerText(), /^Continue at 12:\d\d$/); await b.evaluate(e => e.click()); await playing(); const c = await state();
  assert.ok(Math.abs(c.now - a.now) < 4, `time ${a.now} -> ${c.now}`); assert.ok(Math.hypot(c.p[0] - a.p[0], c.p[1] - a.p[1], c.p[2] - a.p[2]) < 1, `place ${a.p} -> ${c.p}`); assert.deepEqual([c.label, c.city, c.wallet, c.sec], [a.label, a.city, 211, true]);
});

test('a lost graphics context offers to carry on, and does', async () => {
  const a = await state(); await ev(() => { game.e.r.getContext().getExtension('WEBGL_lose_context').loseContext(); }); const b = s.page.locator('.lost .pri'); await b.waitFor(LONG);
  await Promise.all([s.page.waitForEvent('load', LONG), b.evaluate(e => e.click())]); await ready(); await playing(); const c = await state(); assert.equal(await s.page.locator('.title').count(), 0, 'no title screen'); assert.equal(await ev(() => sessionStorage.getItem('airport.back')), null, 'marker cleared'); assert.ok(Math.abs(c.p[2] - a.p[2]) < 1.5 && c.city === a.city, JSON.stringify(c));
});

test('leaving while aboard comes back to the gate, ready to board again', async () => {
  await ev(() => { const g = game, T = g.play.trip; g.jump(T.t.out.est - 8); T.scanned = T.aboard = true; g.ride.aboard = true; g.ride.stage = 'gate'; }); await reload(); await s.page.locator('.ghost').evaluate(e => e.click(), null, LONG); await playing();
  const r = await ev(() => { const T = game.play.trip, G = game.e.air.data.gates[T.t.gate]; return { left: T.t.out.est - game.now, near: Math.hypot(game.player.world.x - G.bx, game.player.world.z + 42), y: game.player.world.y, scanned: T.scanned, aboard: T.aboard }; });
  assert.ok(r.left > 10 && r.left < 15 && r.near < 8 && Math.abs(r.y - 6) < .1 && !r.scanned && !r.aboard, JSON.stringify(r)); assert.deepEqual(s.errors.filter(e => !/context/i.test(e)), []);
});
