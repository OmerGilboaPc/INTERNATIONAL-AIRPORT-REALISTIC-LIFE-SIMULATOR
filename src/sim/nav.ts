// Navigation: A* on the baked walk grids with wall clearance, line of sight smoothing and multi floor routes.
import { gunzip } from '../core/assets';
export type P3 = [number, number, number];
export interface Leg { pts: P3[]; kind: 'walk' | 'ride' | 'stairs' | 'lift'; v?: number; }
interface Link { k: 'ride' | 'stairs'; a: P3; b: P3; up: boolean | null; zone: 'hall' | 'arr'; v: number; }
class Heap { id: Int32Array; f: Float32Array; n = 0; constructor(m: number) { this.id = new Int32Array(m); this.f = new Float32Array(m); } push(i: number, f: number) { let k = this.n++; while (k > 0) { const p = (k - 1) >> 1; if (this.f[p] <= f) break; this.id[k] = this.id[p]; this.f[k] = this.f[p]; k = p; } this.id[k] = i; this.f[k] = f; } pop() { const r = this.id[0]; const i = this.id[--this.n], f = this.f[this.n]; let k = 0; for (;;) { let c = 2 * k + 1; if (c >= this.n) break; if (c + 1 < this.n && this.f[c + 1] < this.f[c]) c++; if (this.f[c] >= f) break; this.id[k] = this.id[c]; this.f[k] = this.f[c]; k = c; } this.id[k] = i; this.f[k] = f; return r; } }
export class Grid {
  g!: Uint8Array; clear!: Uint8Array; private gs!: Float32Array; private st!: Uint32Array; private from!: Int32Array; private cl!: Uint32Array; private run = 0; private heap!: Heap; y: number; x0: number; z0: number; nx: number; nz: number; res: number;
  constructor(public d: any) { this.y = d.y; this.x0 = d.x; this.z0 = d.z; this.nx = d.nx; this.nz = d.nz; this.res = d.res; }
  async load() {
    const s = atob(this.d.d), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); this.g = (await gunzip(u)).slice(); const n = this.nx * this.nz; this.prune(n); const c = this.clear = new Uint8Array(n).fill(9); const nx = this.nx;
    for (let i = 0; i < n; i++) { if (!this.g[i]) { c[i] = 0; continue; } const x = i % nx; c[i] = Math.min(x ? c[i - 1] + 1 : 1, i >= nx ? c[i - nx] + 1 : 1, 9); } for (let i = n - 1; i >= 0; i--) { const x = i % nx; c[i] = Math.min(c[i], x < nx - 1 ? c[i + 1] + 1 : 1, i < n - nx ? c[i + nx] + 1 : 1); }
    this.gs = new Float32Array(n); this.st = new Uint32Array(n); this.cl = new Uint32Array(n); this.from = new Int32Array(n); this.heap = new Heap(n * 2); return this;
  }
  /** Drop pockets nobody can walk out of. */
  private prune(n: number) { const seen = new Uint8Array(n), nx = this.nx; for (let s = 0; s < n; s++) { if (seen[s] || !this.g[s]) continue; const l = [s]; seen[s] = 1; for (let k = 0; k < l.length; k++) { const c = l[k], x = c % nx; for (const q of [x ? c - 1 : -1, x < nx - 1 ? c + 1 : -1, c - nx, c + nx]) if (q >= 0 && q < n && !seen[q] && this.g[q]) { seen[q] = 1; l.push(q); } } if (l.length < 900) for (const c of l) this.g[c] = 0; } }
  cell(x: number, z: number) { const i = Math.floor((x - this.x0) / this.res), j = Math.floor((z - this.z0) / this.res); return i < 0 || j < 0 || i >= this.nx || j >= this.nz ? -1 : j * this.nx + i; }
  ok(c: number, staff: boolean) { return c >= 0 && (this.g[c] === 1 || (staff && this.g[c] === 3)); }
  open(x: number, z: number, staff = false) { return this.ok(this.cell(x, z), staff); }
  cx(c: number) { return this.x0 + (c % this.nx + .5) * this.res; } cz(c: number) { return this.z0 + (Math.floor(c / this.nx) + .5) * this.res; }
  near(x: number, z: number, staff = false, R = 9) { const c = this.cell(x, z); if (this.ok(c, staff)) return c; const i0 = Math.floor((x - this.x0) / this.res), j0 = Math.floor((z - this.z0) / this.res); let best = -1, bd = 1e9; for (let r = 1; r <= R && best < 0; r++) for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) { if (Math.max(Math.abs(i), Math.abs(j)) !== r) continue; const a = i0 + i, b = j0 + j; if (a < 0 || b < 0 || a >= this.nx || b >= this.nz) continue; const q = b * this.nx + a; if (!this.ok(q, staff)) continue; const d = (this.cx(q) - x) ** 2 + (this.cz(q) - z) ** 2; if (d < bd) { bd = d; best = q; } } return best; }
  los(a: number, b: number, staff: boolean, min = 1) { let x = a % this.nx, y = Math.floor(a / this.nx); const X = b % this.nx, Y = Math.floor(b / this.nx); const dx = Math.abs(X - x), dy = Math.abs(Y - y), sx = x < X ? 1 : -1, sy = y < Y ? 1 : -1; let e = dx - dy, n = dx + dy; for (;;) { const c = y * this.nx + x; if (!this.ok(c, staff) || this.clear[c] < min) return false; if (x === X && y === Y) return true; if (--n < -2) return true; const e2 = 2 * e; if (e2 > -dy && e2 < dx) { if (!this.ok(y * this.nx + x + sx, staff) && !this.ok((y + sy) * this.nx + x, staff)) return false; } if (e2 > -dy) { e -= dy; x += sx; } if (e2 < dx) { e += dx; y += sy; } } }
  /** Path in world points, or null. `seed` varies lane choice between walkers. */
  path(ax: number, az: number, bx: number, bz: number, staff = false, seed = 0): P3[] | null {
    const s = this.near(ax, az, staff), t = this.near(bx, bz, staff); if (s < 0 || t < 0) return null; const y = this.y; if (s === t) return [[bx, y, bz]]; const nx = this.nx, H = this.heap; H.n = 0; const run = ++this.run; const tx = t % nx, ty = Math.floor(t / nx); const h = (c: number) => { const dx = Math.abs(c % nx - tx), dy = Math.abs(Math.floor(c / nx) - ty); return (dx + dy - .586 * Math.min(dx, dy)) * 1.02; };
    this.gs[s] = 0; this.st[s] = run; this.from[s] = -1; H.push(s, h(s)); let found = false, it = 0; const D = [1, -1, nx, -nx, nx + 1, nx - 1, -nx + 1, -nx - 1];
    while (H.n && it++ < 120000) { const c = H.pop(); if (this.cl[c] === run) continue; this.cl[c] = run; if (c === t) { found = true; break; } const x = c % nx; for (let k = 0; k < 8; k++) { const q = c + D[k]; if (q < 0 || q >= this.g.length || Math.abs(q % nx - x) > 1 || this.cl[q] === run || !this.ok(q, staff)) continue; if (k > 3 && (!this.ok(c + (k === 4 || k === 6 ? 1 : -1), staff) || !this.ok(c + (k < 6 ? nx : -nx), staff))) continue; const w = this.clear[q]; const n = seed ? ((Math.imul((q >> 3) ^ seed, 0x9e3779b1) >>> 24) / 255) * .7 : 0; const g = this.gs[c] + (k < 4 ? 1 : 1.414) * (1 + (w < 2 ? 1.6 : w < 3 ? .5 : w < 4 ? .15 : 0) + n * .6); if (this.st[q] !== run || g < this.gs[q]) { this.gs[q] = g; this.st[q] = run; this.from[q] = c; H.push(q, g + h(q)); } } }
    if (!found) return null; const cells: number[] = []; for (let c = t; c >= 0; c = this.from[c]) cells.push(c); cells.reverse(); const out: P3[] = []; let i = 0; while (i < cells.length - 1) { let j = Math.min(cells.length - 1, i + 60); const m = Math.min(2, this.clear[cells[i]]); while (j > i + 1 && !this.los(cells[i], cells[j], staff, this.clear[cells[j]] < 2 ? 1 : m)) j -= j - i > 12 ? 4 : 1; i = Math.max(i + 1, j); out.push([this.cx(cells[i]), y, this.cz(cells[i])]); } if (this.open(bx, bz, staff)) out[out.length - 1] = [bx, y, bz]; return out;
  }
}
export class Nav {
  floors: Grid[] = []; links: Link[] = []; budget = 0;
  async load(w: any) {
    this.floors = await Promise.all(w.nav.map((d: any) => new Grid(d).load())); for (const e of w.meta.escalators) { const hall = e.name.startsWith('hall'); this.links.push({ k: 'ride', a: e.a, b: e.b, up: e.up, zone: hall ? 'hall' : 'arr', v: .62 }); }
    const s = w.links.find((l: any) => l.k === 'stairs'); this.links.push({ k: 'stairs', a: s.a, b: s.b, up: null, zone: 'hall', v: .7 });
  }
  grid(y: number) { return this.floors[y > 3 ? 1 : 0]; }
  /** Full route between floors. Travellers from the concourse go down by the arrivals escalators. */
  route(a: P3, b: P3, staff = false, seed = 0): Leg[] | null {
    const fa = a[1] > 3 ? 1 : 0, fb = b[1] > 3 ? 1 : 0; if (fa === fb) { const p = this.floors[fa].path(a[0], a[2], b[0], b[2], staff, seed); return p && [{ kind: 'walk', pts: p }]; }
    const up = fb > fa; const zone = (fa ? a : b)[2] < -8 ? 'arr' : 'hall'; let L = this.links.filter(l => l.zone === zone && (l.up === up || l.up === null)); if (seed % 7 !== 3) L = L.filter(l => l.k === 'ride'); const l = L[0]; const dir = Math.sign(l.b[0] - l.a[0]); const lo: P3 = [l.a[0] - dir * 1.3, 0, l.a[2]], hi: P3 = [l.b[0] + dir * 1.3, 6, l.b[2]]; const s = up ? lo : hi, t = up ? hi : lo;
    const p1 = this.floors[fa].path(a[0], a[2], s[0], s[2], staff, seed), p2 = this.floors[fb].path(t[0], t[2], b[0], b[2], staff, seed); if (!p1 || !p2) return null; const j = ((seed * 7919) % 100) / 100 - .5, z = l.a[2] + (l.k === 'stairs' ? j * 1.2 : up ? .22 : -.22); const A: P3 = [l.a[0], 0, z], B: P3 = [l.b[0], 6, z];
    return [{ kind: 'walk', pts: p1 }, { kind: l.k, pts: up ? [A, B] : [B, A], v: l.v }, { kind: 'walk', pts: p2 }];
  }
}
