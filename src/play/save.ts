// Keeps the visit in this browser: time of day, place, ticket and belongings. Used by "Continue" on the title screen
// and when the device takes the graphics context away.
import type { Game } from '../game';
import { turn } from '../sim/schedule';

const KEY = 'airport.visit'; const DAY = 1440;
interface Visit { v: 1; now: number; p: [number, number, number]; yaw: number; mode: 'traveller' | 'staff'; trip: Record<string, any> | null; hasCase: boolean; wallet: number; things: string[]; stats: { walked: number; flights: number }; belt: number; beltAt: number; }

export function saveVisit(g: Game) {
  const P = g.player, Y = g.play, w = P.world; if (!g.playing || P.scripted || !Number.isFinite(w.x + w.y + w.z)) return; const T = Y.trip; let p: [number, number, number] = [w.x, w.y, w.z], now = g.now, trip: Visit['trip'] = null;
  if (T && !T.done) { const { t, ...rest } = T; trip = { ...rest, gate: t.gate, k: t.k }; }
  // Aboard an aircraft: come back to the gate in time to board again. After landing: come back to arrivals.
  if (P.space || g.ride.aboard) { if (T && !T.done && g.ride.stage !== 'land' && g.ride.stage !== 'in') { now = Math.min(now, T.t.out.est - 14); trip = { ...trip, aboard: false, scanned: false }; p = [g.e.air.data.gates[T.t.gate].bx + 4, 6, -39]; } else { trip = null; p = [56, 0, -27]; } }
  else if (w.y > 5.2 && w.z < -46.6) p = [w.x, 6, -40];     // on a boarding bridge
  const d: Visit = { v: 1, now, p, yaw: P.yaw, mode: Y.mode, trip, hasCase: Y.hasCase, wallet: Y.wallet, things: Y.things, stats: Y.stats, belt: Y.bagBelt, beltAt: Y.bagAt }; try { localStorage.setItem(KEY, JSON.stringify(d)); } catch { /* private mode */ }
}
export function loadVisit(): Visit | null { try { const d = JSON.parse(localStorage.getItem(KEY) || 'null'); return d && d.v === 1 && Number.isFinite(d.now) && Array.isArray(d.p) && d.p.every(Number.isFinite) ? d : null; } catch { return null; } }
export const visitClock = (d: Visit) => { const m = Math.floor(((d.now % DAY) + DAY) % DAY); return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; };
export function resumeVisit(g: Game, d: Visit) {
  const Y = g.play; g.jump(d.now); if (d.mode === 'staff') Y.setMode('staff'); Y.hasCase = d.hasCase; Y.wallet = d.wallet; Y.things = d.things || []; Y.stats = { ...Y.stats, ...d.stats }; Y.bagBelt = d.belt || 0; Y.bagAt = d.beltAt || 0;
  if (d.trip) { const { gate, k, ...rest } = d.trip; const t = turn(gate, k); if (t.out.est > d.now) { Y.trip = { ...(rest as any), t }; Y.ui.pass(true); } }
  const [x, y, z] = d.p; const f = g.e.air.col.ground(x, z, y + .6); g.player.place(x, Math.abs(f - y) < 1.2 ? f : y, z, d.yaw);
}
