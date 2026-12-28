import { test, before, after } from 'node:test'; import assert from 'node:assert/strict'; import { open } from './helpers.mjs';
let s; before(async () => { s = await open(); }); after(() => s?.close());
const ev = (f, a) => s.page.evaluate(f, a);

test('check in at a kiosk with the on-screen steps', async () => {
  await ev(() => { game.enter(); const k = game.life.pts.kiosk[4]; T.at(k.p, k.r + Math.PI); T.use(/Check in/); T.run(.3); });
  const flights = s.page.locator('.kioskp .fl'); await flights.first().waitFor({ timeout: 20000 }); assert.ok(await flights.count() >= 3, 'flights offered'); const click = l => l.evaluate(e => e.click()); await click(flights.nth(2));
  const free = s.page.locator('.seatmap .sr.e button:not([disabled])'); assert.ok(await free.count() > 20, 'free seats'); await click(free.nth(12)); await click(s.page.getByText('One suitcase to check')); await click(s.page.getByText('Print boarding pass', { exact: true }));
  const t = await ev(() => { const T_ = game.play.trip; return T_ && { label: T_.label, city: T_.t.out.city }; }); assert.ok(t?.label && t.city, 'boarding pass issued'); await ev(() => game.play.ui.close());
});

test('bag drop, security and passport control', async () => {
  const r = await ev(() => {
    const g = game, Y = g.play, P = g.player, L = g.life.pts, o = {}; if (!Y.trip.checked) { Y.trip.checked = true; } if (Y.trip.checked) { const q = Y.objective(); T.at(q.p); T.use(/Drop your suitcase|Drop/); T.run(2.5); } o.dropped = Y.trip.dropped;
    const l = L.lane[2]; P.place(l.ax, 6, 1.4, Math.PI); T.run(2.2, ['KeyW'], 0); T.run(4); o.sentBack = P.world.z > 0 && !Y.trip.sec; P.place(l.p[0], 6, l.p[2], -Math.PI / 2); T.use(/tray/); T.run(1.2); P.place(l.ax, 6, 1.4, Math.PI); T.run(2.6, ['KeyW'], 0); o.sec = Y.trip.sec; T.at(Y.objective().p); T.use(/passport/i); T.run(3); o.pass = Y.trip.pass; return o;
  });
  assert.deepEqual(r, { dropped: true, sentBack: true, sec: true, pass: true });
});

test('the gate refuses early passengers, then boards them over the bridge', async () => {
  const r = await ev(async () => {
    const g = game, Y = g.play, P = g.player, o = {}, t = Y.trip.t, gi = t.gate, sc = g.life.pts.scan[gi]; if (t.out.est - g.now > 31) { T.at(sc.p); T.use(/boarding pass/); T.run(1.2); o.early = !Y.trip.scanned; } else o.early = true;
    g.jump(t.out.est - 22); T.run(2); T.at(sc.p); T.use(/boarding pass/); T.run(1.4); o.scanned = Y.trip.scanned; P.place(g.e.air.data.gates[gi].bx, 6, -46, Math.PI);
    for (const q of g.ops.walkway(gi)) { for (let i = 0; i < 40 && Math.hypot(q[0] - P.world.x, q[2] - P.world.z) > .5 && !g.ride.aboard; i++) T.run(.3, ['KeyW'], Math.atan2(P.world.x - q[0], P.world.z - q[2])); if (g.ride.aboard) break; } o.aboard = g.ride.aboard; return o;
  });
  assert.deepEqual(r, { early: true, scanned: true, aboard: true });
});

test('flight deck and own seat', async () => {
  const r = await ev(() => { const g = game, Y = g.play, P = g.player, C = g.cabins, o = {}; P.p.set(0, 0, C.data.front - .6); P.camYaw = Math.PI; T.use(/flight deck/); T.run(1.2); P.p.set(.05, 0, C.data.front + .2); P.camYaw = Math.PI; T.use(/seat/); T.run(1); o.cockpit = Y.inCockpit; P.stand(); T.run(.5); const q = C.data.seats[Y.trip.seat]; P.p.set(q[0] * .4, 0, q[1] + .2); P.camYaw = Math.atan2(P.p.x - q[0], P.p.z - q[1]); T.use(/your seat/); T.run(1); o.seated = !!P.seat; return o; });
  assert.deepEqual(r, { cockpit: true, seated: true });
});

test('push back, take-off, cruise and landing', async () => {
  const r = await ev(async () => {
    const g = game, R = g.ride, o = {}, home = g.play.trip.t.out.city; T.use(/Rest until/); await T.until(() => R.visit.phase === 'push', 40); o.push = R.visit.phase; T.run(2); T.use(/Skip to take-off/); await T.until(() => R.visit.phase === 'roll', 30); await T.until(() => R.visit.phase === 'climb', 90); o.v = R.visit.pose.v; await T.until(() => R.stage === 'cruise' && R.cruiseT > 5, 200); o.cruise = R.stage; T.use(/Skip ahead/); await T.until(() => R.stage === 'land', 30); o.from = R.visit.t.inb.city === home; T.run(2); o.text = g.play.objective().text;
    await T.until(() => R.visit.phase === 'landing', 200); o.landed = R.visit.phase; await T.until(() => R.visit.phase === 'gate', 400, 2); o.gate = R.visit.phase; return o;
  });
  assert.equal(r.push, 'push'); assert.ok(r.v > 60 && r.v < 110, `rotation speed ${r.v}`); assert.equal(r.cruise, 'cruise'); assert.ok(r.from); assert.match(r.text, /Flying home/); assert.equal(r.landed, 'landing'); assert.equal(r.gate, 'gate');
});

test('leave the aircraft, collect the suitcase', async () => {
  const r = await ev(async () => {
    const g = game, Y = g.play, P = g.player, C = g.cabins, o = {}; await T.until(() => C.ac.doorOpen() > .95 && g.ops.docked(g.ride.visit.g), 90); T.use(/Stand/); T.run(1); const d = C.data.door; P.p.set(0, 0, -d[0]); for (let i = 0; i < 20 && g.ride.aboard; i++) T.run(.4, ['KeyW'], Math.atan2(P.p.x - (d[2] + 1), P.p.z + d[0])); o.out = !g.ride.aboard; T.run(.5); const belt = Y.bagBelt; o.belt = belt > 0; const q = g.life.pts.reclaim.find(r => r.n === belt); T.at(q.p, q.r); T.run(.5); if (g.now < Y.bagAt) { g.jump(Y.bagAt + 1); T.at(q.p, q.r); } T.use(/Take your suitcase/); T.run(2); o.bag = Y.hasCase; return o;
  });
  assert.deepEqual(r, { out: true, belt: true, bag: true }); assert.deepEqual(s.errors, []);
});
