// 2.5D collision: oriented boxes in a hash grid, floor rectangles with voids, ramps. Shared by the player and the camera.
import * as THREE from 'three';
export interface Box { x: number; y: number; z: number; hx: number; hy: number; hz: number; c: number; s: number; on: boolean; soft: boolean; tag?: string; }
export interface Floor { x0: number; z0: number; x1: number; z1: number; y: number; holes?: number[][]; on?: boolean; }
export interface Ramp { a: number[]; b: number[]; w: number; on?: boolean; id?: string; }     // centre line from a to b
const CELL = 4;
export class Collide {
  grid = new Map<number, Box[]>(); boxes: Box[] = []; dyn: Box[] = []; floors: Floor[] = []; ramps: Ramp[] = [];
  static box(b: number[], tag?: string): Box { return { x: b[0], y: b[1], z: b[2], hx: b[3], hy: b[4], hz: b[5], c: Math.cos(b[6] || 0), s: Math.sin(b[6] || 0), on: true, soft: b[7] === 1, tag }; }
  private key(i: number, j: number) { return (i + 2000) * 4096 + (j + 2000); }
  add(b: Box) { this.boxes.push(b); const ex = Math.abs(b.hx * b.c) + Math.abs(b.hz * b.s), ez = Math.abs(b.hx * b.s) + Math.abs(b.hz * b.c); for (let i = Math.floor((b.x - ex) / CELL); i <= Math.floor((b.x + ex) / CELL); i++) for (let j = Math.floor((b.z - ez) / CELL); j <= Math.floor((b.z + ez) / CELL); j++) { const k = this.key(i, j); const l = this.grid.get(k); if (l) l.push(b); else this.grid.set(k, [b]); } }
  private near(x: number, z: number) { return this.grid.get(this.key(Math.floor(x / CELL), Math.floor(z / CELL))); }
  /** Highest walkable surface at (x,z) not above `max`. */
  ground(x: number, z: number, max: number): number {
    let g = -1e3; for (const f of this.floors) if (f.on !== false && f.y <= max && f.y > g && x >= f.x0 && x <= f.x1 && z >= f.z0 && z <= f.z1 && !(f.holes && f.holes.some(h => x > h[0] && x < h[2] && z > h[1] && z < h[3]))) g = f.y;
    for (const r of this.ramps) { if (r.on === false) continue; const dx = r.b[0] - r.a[0], dz = r.b[2] - r.a[2], L2 = dx * dx + dz * dz; const t = ((x - r.a[0]) * dx + (z - r.a[2]) * dz) / L2; if (t < 0 || t > 1) continue; const px = r.a[0] + dx * t - x, pz = r.a[2] + dz * t - z; if (px * px + pz * pz > r.w * r.w / 4) continue; const y = r.a[1] + (r.b[1] - r.a[1]) * t; if (y <= max + .25 && y > g) g = y; }
    const top = (b: Box) => { if (!b.on || b.soft) return; const y = b.y + b.hy; if (y > max || y <= g || b.hx < .15 || b.hz < .15) return; const dx = x - b.x, dz = z - b.z; if (Math.abs(dx * b.c - dz * b.s) < b.hx && Math.abs(dx * b.s + dz * b.c) < b.hz) g = y; };
    const n = this.near(x, z); if (n) for (const b of n) top(b); for (const b of this.dyn) top(b); return g;
  }
  /** Push a vertical capsule out of walls. Returns true when touched. */
  resolve(p: THREE.Vector3, r: number, h: number, step = .42): boolean {
    let hit = false; for (let it = 0; it < 3; it++) { let moved = false;
      const test = (b: Box) => { if (!b.on || p.y + step > b.y + b.hy || p.y + h < b.y - b.hy) return; const dx = p.x - b.x, dz = p.z - b.z; const lx = dx * b.c - dz * b.s, lz = dx * b.s + dz * b.c; const qx = Math.max(-b.hx, Math.min(b.hx, lx)), qz = Math.max(-b.hz, Math.min(b.hz, lz)); let ox = lx - qx, oz = lz - qz; const d2 = ox * ox + oz * oz; if (d2 >= r * r) return; if (d2 > 1e-9) { const d = Math.sqrt(d2), k = (r - d) / d; ox *= k; oz *= k; } else { const px = b.hx - Math.abs(lx), pz = b.hz - Math.abs(lz); if (px < pz) { ox = Math.sign(lx || 1) * (px + r); oz = 0; } else { oz = Math.sign(lz || 1) * (pz + r); ox = 0; } } p.x += ox * b.c + oz * b.s; p.z += -ox * b.s + oz * b.c; moved = hit = true; };
      const seen = new Set<Box>(); for (const [ox, oz] of [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r]]) { const n = this.near(p.x + ox, p.z + oz); if (n) for (const b of n) if (!seen.has(b)) { seen.add(b); test(b); } } for (const b of this.dyn) test(b); if (!moved) break; } return hit;
  }
  /** Distance along a ray until a box, or `max`. */
  ray(o: THREE.Vector3, d: THREE.Vector3, max: number, pad = .12): number {
    let best = max; const seen = new Set<Box>(); const test = (b: Box) => { if (!b.on || b.soft || b.hy < .3) return; const ox = o.x - b.x, oy = o.y - b.y, oz = o.z - b.z; const lx = ox * b.c - oz * b.s, lz = ox * b.s + oz * b.c, dx = d.x * b.c - d.z * b.s, dz = d.x * b.s + d.z * b.c; let t0 = 0, t1 = best; for (const [p, v, e] of [[lx, dx, b.hx + pad], [oy, d.y, b.hy + pad * .5], [lz, dz, b.hz + pad]]) { if (Math.abs(v) < 1e-7) { if (Math.abs(p) > e) return; continue; } let a = (-e - p) / v, c = (e - p) / v; if (a > c) [a, c] = [c, a]; t0 = Math.max(t0, a); t1 = Math.min(t1, c); if (t0 > t1) return; } if (t0 > .05) best = t0; };
    for (let t = 0; t <= max; t += CELL * .4) { const n = this.near(o.x + d.x * t, o.z + d.z * t); if (n) for (const b of n) if (!seen.has(b)) { seen.add(b); test(b); } } for (const b of this.dyn) test(b); return best;
  }
}
