// Flight schedule: a deterministic, endless timetable. Every gate cycles through turnarounds; boards are derived from it.
export interface Airline { name: string; code: string; a: string; b: string; bg: string; style: number; }
export const AIRLINES: Airline[] = [
  { name: 'Aurelia Airways', code: 'AUL', a: '#14294d', b: '#d8a445', bg: '#f4f4f2', style: 0 }, { name: 'Nordhaven', code: 'NVN', a: '#0e6b8c', b: '#8fd0dd', bg: '#f5f7f8', style: 1 },
  { name: 'Pacific Crown', code: 'PCW', a: '#0d7a6b', b: '#e9c46a', bg: '#f6f6f3', style: 2 }, { name: 'Solis Air', code: 'SLS', a: '#d9541e', b: '#f6b23c', bg: '#f7f5f1', style: 3 },
  { name: 'Kestrel Air', code: 'KSL', a: '#8f1d2c', b: '#c9ccd1', bg: '#f3f3f3', style: 1 }, { name: 'Azure Atlantic', code: 'AZT', a: '#1552a8', b: '#5fb0ea', bg: '#f5f7fa', style: 2 }, { name: 'Halcyon', code: 'HCN', a: '#4a3a86', b: '#b8a6e8', bg: '#f5f4f8', style: 0 },
];
const CITY: [string, string, number][] = [['London', 'LHR', 0], ['Paris', 'CDG', 0], ['New York', 'JFK', 1], ['Dubai', 'DXB', 1], ['Singapore', 'SIN', 1], ['Tokyo', 'HND', 1], ['Rome', 'FCO', 0], ['Madrid', 'MAD', 0], ['Lisbon', 'LIS', 0], ['Vienna', 'VIE', 0], ['Copenhagen', 'CPH', 0], ['Stockholm', 'ARN', 0], ['Athens', 'ATH', 0], ['Zurich', 'ZRH', 0], ['Amsterdam', 'AMS', 0], ['Berlin', 'BER', 0], ['Prague', 'PRG', 0], ['Oslo', 'OSL', 0], ['Dublin', 'DUB', 0], ['Barcelona', 'BCN', 0], ['Los Angeles', 'LAX', 1], ['Toronto', 'YYZ', 1], ['Hong Kong', 'HKG', 1], ['Seoul', 'ICN', 1], ['Bangkok', 'BKK', 1], ['Cape Town', 'CPT', 1], ['São Paulo', 'GRU', 1], ['Boston', 'BOS', 1], ['Geneva', 'GVA', 0], ['Warsaw', 'WAW', 0], ['Helsinki', 'HEL', 0], ['Milan', 'MXP', 0], ['Edinburgh', 'EDI', 0], ['Nice', 'NCE', 0], ['Budapest', 'BUD', 0], ['Larnaca', 'LCA', 0], ['Sydney', 'SYD', 1], ['Mumbai', 'BOM', 1]];
export const GATE_IDS = ['A1', 'A2', 'A3', 'A4', 'A5'];
export const rnd = (seed: number) => { let s = Math.imul(seed ^ 0x9e3779b9, 0x85ebca6b) >>> 0; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
export interface Flight { no: string; al: number; city: string; iata: string; gate: string; t: number; est: number; belt: number; row: string; real: boolean; key: number; }
/** One aircraft visit to a gate. Times in simulated minutes since day zero. */
export interface Turn { gate: number; k: number; al: number; on: number; off: number; inb: Flight; out: Flight; wide: boolean; }
export const PERIOD = 72, STAY = 50;     // minutes between arrivals on one stand, minutes on blocks
const OFFSET = [4, 33, 18, 48, 62];
const ROW = ['A', 'A', 'B', 'B', 'C', 'C', 'D'];
const cache = new Map<number, Turn>();
export function turn(g: number, k: number): Turn {
  const id = k * 8 + g; const c = cache.get(id); if (c) return c; if (cache.size > 400) cache.clear();
  const r = rnd(id * 7919 + 17), wide = g === 0; const al = wide ? [0, 5, 2, 0][Math.floor(r() * 4)] : Math.floor(r() * AIRLINES.length); const pick = () => { for (;;) { const c = CITY[Math.floor(r() * CITY.length)]; if (!!c[2] === wide) return c; } }; const a = pick(); let b = pick(); if (b === a) b = pick();
  const on = OFFSET[g] + k * PERIOD + Math.floor(r() * 5), off = on + STAY + Math.floor(r() * 4); const n = 100 + Math.floor(r() * 880); const late = r() < .2 ? 5 * Math.ceil(r() * 4) : 0;
  const f = (c: [string, string, number], t: number, est: number, i: number): Flight => ({ no: `${AIRLINES[al].code} ${n + i}`, al, city: c[0], iata: c[1], gate: GATE_IDS[g], t, est, belt: 1 + (id % 3), row: ROW[al], real: true, key: id * 2 + i });
  const t: Turn = { gate: g, k, al, on, off, wide, inb: f(a, on - late, on, 0), out: f(b, off - (late ? 5 : 0), off, 1) }; cache.set(id, t); return t;
}
export const currentTurn = (g: number, now: number) => turn(g, Math.floor((now - OFFSET[g] + (PERIOD - STAY) - 6) / PERIOD));
export const nextTurn = (g: number, now: number) => turn(g, Math.floor((now - OFFSET[g] + (PERIOD - STAY) - 6) / PERIOD) + 1);
/** Flights of the neighbouring piers, only shown on the boards. */
function other(i: number, dep: boolean): Flight { const r = rnd(i * 104729 + (dep ? 3 : 11)); const c = CITY[Math.floor(r() * CITY.length)], al = Math.floor(r() * AIRLINES.length); const t = i * 9 + Math.floor(r() * 7); return { no: `${AIRLINES[al].code} ${100 + Math.floor(r() * 880)}`, al, city: c[0], iata: c[1], gate: (r() < .5 ? 'B' : 'C') + (1 + Math.floor(r() * 18)), t, est: t + (r() < .14 ? 5 * Math.ceil(r() * 7) : 0), belt: 1 + Math.floor(r() * 3), row: ROW[al], real: false, key: 1e7 + i * 2 + (dep ? 1 : 0) }; }
export function board(now: number, dep: boolean, n: number): Flight[] {
  const l: Flight[] = []; const lo = now - (dep ? 4 : 14); for (let g = 0; g < 5; g++) { const k0 = Math.floor((now - OFFSET[g]) / PERIOD) - 1; for (let k = k0; k < k0 + 8; k++) { const t = turn(g, k); const f = dep ? t.out : t.inb; if (f.est >= lo) l.push(f); } }
  for (let i = Math.floor(lo / 9) - 6; l.length < n * 2 + 20; i++) { const f = other(i, dep); if (f.est >= lo) l.push(f); } return l.sort((a, b) => a.t - b.t || a.key - b.key).slice(0, n);
}
export type Tone = 'n' | 'g' | 'y' | 'r';
export function depStatus(f: Flight, now: number): [string, Tone] { const d = f.est - now; if (d <= 0) return ['Departed', 'n']; if (d <= 5) return ['Gate closed', 'r']; if (d <= 11) return ['Final call', 'r']; if (d <= 28) return ['Boarding', 'g']; if (f.est > f.t + 1) return ['Delayed ' + clock(f.est), 'y']; if (d <= 45) return ['Go to gate', 'g']; return d < 170 ? ['Check-in ' + f.row, 'n'] : ['On time', 'n']; }
export function arrStatus(f: Flight, now: number): [string, Tone] { const d = f.est - now; if (d <= -6) return ['Baggage on belt ' + f.belt, 'g']; if (d <= 0) return ['Landed', 'g']; if (d <= 12) return ['Landing', 'y']; if (f.est > f.t + 1) return ['Expected ' + clock(f.est), 'y']; return ['On time', 'n']; }
export const clock = (m: number) => { const t = ((Math.floor(m) % 1440) + 1440) % 1440; return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`; };
