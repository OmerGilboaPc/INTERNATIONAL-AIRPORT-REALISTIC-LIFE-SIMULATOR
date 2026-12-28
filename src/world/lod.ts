// Levels of detail for furniture, plants and fittings. Simplified copies are made once while loading; every instance then
// picks its level by the size its error would have on screen, so nothing changes visibly while far objects cost very little.
import * as THREE from 'three';
import { MeshoptSimplifier } from 'meshoptimizer';

interface Level { geo: THREE.BufferGeometry; err: number }          // err: metres of error, or the distance rule of thumb for foliage
const tris = (g: THREE.BufferGeometry) => (g.index ? g.index.count : g.attributes.position.count) / 3;
const share = (g: THREE.BufferGeometry, idx: Uint32Array, pos?: THREE.BufferAttribute) => { const o = new THREE.BufferGeometry(); for (const k in g.attributes) o.setAttribute(k, g.attributes[k]); if (pos) o.setAttribute('position', pos); o.setIndex(new THREE.BufferAttribute(g.attributes.position.count < 65536 ? new Uint16Array(idx) : idx, 1)); o.boundingSphere = g.boundingSphere; o.boundingBox = g.boundingBox; return o; };

/** Closed surfaces: error bounded edge collapse. */
export function solidLevels(g: THREE.BufferGeometry): Level[] {
  const pos = g.attributes.position as THREE.BufferAttribute; if (g.index!.count < 300 || (pos as any).isInterleavedBufferAttribute || !(pos.array instanceof Float32Array)) return []; const P = pos.array as Float32Array, idx = new Uint32Array(g.index!.array), n = idx.length; const k = MeshoptSimplifier.getScale(P, 3), out: Level[] = []; let last = n;
  for (const [ratio, max] of [[.34, .02], [.1, .07], [.03, .16]]) { const [r, e] = MeshoptSimplifier.simplify(idx, P, 3, Math.max(36, Math.floor(n * ratio / 3) * 3), max, ['Prune']); if (r.length < last * .72) { out.push({ geo: share(g, r), err: Math.max(e, .0004) * k }); last = r.length; } } return out;
}
/** Foliage: fewer but larger leaves. */
function leafLevels(g: THREE.BufferGeometry): Level[] {
  const pos = g.attributes.position as THREE.BufferAttribute, idx = g.index!.array, V = pos.count, root = new Uint32Array(V); for (let i = 0; i < V; i++) root[i] = i; const find = (i: number) => { while (root[i] !== i) { root[i] = root[root[i]]; i = root[i]; } return i; };
  for (let i = 0; i < idx.length; i += 3) { const a = find(idx[i]), b = find(idx[i + 1]), c = find(idx[i + 2]); root[b] = a; root[find(c)] = a; }
  const C = new Map<number, [number, number, number, number]>(); for (let i = 0; i < V; i++) { const r = find(i); let c = C.get(r); if (!c) C.set(r, c = [0, 0, 0, 0]); c[0] += pos.getX(i); c[1] += pos.getY(i); c[2] += pos.getZ(i); c[3]++; } if (C.size < 24) return solidLevels(g);
  const R = g.boundingSphere!.radius, hash = (r: number) => ((r * 2654435761) >>> 0) / 4294967296;
  return ([[.42, 1.40, .0085], [.17, 2.05, .026]] as const).map(([p, s, e]) => { const q = new Float32Array(V * 3), I: number[] = []; for (let i = 0; i < V; i++) { const c = C.get(find(i))!; const x = c[0] / c[3], y = c[1] / c[3], z = c[2] / c[3]; q[i * 3] = x + (pos.getX(i) - x) * s; q[i * 3 + 1] = y + (pos.getY(i) - y) * s; q[i * 3 + 2] = z + (pos.getZ(i) - z) * s; } for (let i = 0; i < idx.length; i += 3) if (hash(find(idx[i])) < p) I.push(idx[i], idx[i + 1], idx[i + 2]); return { geo: share(g, new Uint32Array(I), new THREE.BufferAttribute(q, 3)), err: e * R }; });
}

export class Set3 {
  d: Float32Array; private c: Float32Array; private src: Float32Array; private r: number;
  constructor(public l: THREE.InstancedMesh[], public err: number[]) { const m = l[0], n = m.count; this.src = new Float32Array(m.instanceMatrix.array); this.c = new Float32Array(n * 4); this.d = new Float32Array(n); const s = m.geometry.boundingSphere!; this.r = s.radius; const v = new THREE.Vector3(), M = new THREE.Matrix4(); for (let i = 0; i < n; i++) { m.getMatrixAt(i, M); v.copy(s.center).applyMatrix4(M); this.c.set([v.x, v.y, v.z, M.getMaxScaleOnAxis()], i * 4); } }
  /** f: pixels per metre at one metre; tol: accepted error in pixels. */
  pick(x: number, y: number, z: number, f: number, tol: number): number {
    const l = this.l, n = this.d.length, cnt = l.map(() => 0); let t = 0;
    for (let i = 0; i < n; i++) { const j = i * 4, s = this.c[j + 3], d = Math.max(.3, Math.hypot(this.c[j] - x, this.c[j + 1] - y, this.c[j + 2] - z) - this.r * s * .6), px = f * s / d; if (this.r * 2 * px < 1.4) continue; let k = 0; while (k < this.err.length && this.err[k] * px < tol) k++; const a = l[k].instanceMatrix.array as Float32Array, o = cnt[k]++ * 16, q = i * 16; for (let e = 0; e < 16; e++) a[o + e] = this.src[q + e]; }
    l.forEach((m, k) => { m.count = cnt[k]; t += cnt[k] * tris(m.geometry); if (cnt[k]) m.instanceMatrix.needsUpdate = true; }); return t;
  }
}
export const lodReady = MeshoptSimplifier.ready;
export class Lods {
  private sets: Set3[] = []; private at = new THREE.Vector3(1e9, 0, 0); tris = 0; tol = 1;
  /** Adds levels to every heavy instanced mesh in the zone lists. */
  async build(zones: Map<string, THREE.Object3D[]>, group: THREE.Group) {
    await MeshoptSimplifier.ready; const done = new Map<THREE.BufferGeometry, Level[]>(); let t = performance.now();
    for (const list of zones.values()) for (const o of [...list]) { const m = o as THREE.InstancedMesh; if (!m.isInstancedMesh || m.instanceColor || !m.geometry.index) continue; const n = tris(m.geometry); if (n < 160 || n * m.count < 1500) continue;
      let L = done.get(m.geometry); if (!L) { const mt = m.material as THREE.MeshStandardMaterial; done.set(m.geometry, L = mt.alphaTest > 0 ? leafLevels(m.geometry) : solidLevels(m.geometry)); if (performance.now() - t > 24) { await new Promise(r => setTimeout(r)); t = performance.now(); } } if (!L.length) continue;
      const all = [m, ...L.map(q => { const c = new THREE.InstancedMesh(q.geo, m.material, m.count); c.count = 0; c.castShadow = m.castShadow; c.receiveShadow = m.receiveShadow; c.layers.mask = m.layers.mask; c.renderOrder = m.renderOrder; c.name = m.name; c.matrixAutoUpdate = false; c.boundingSphere = m.boundingSphere; c.boundingBox = m.boundingBox; list.push(c); group.add(c); return c; })]; this.sets.push(new Set3(all, L.map(q => q.err))); }
  }
  update(cam: THREE.PerspectiveCamera, force = false) { const p = cam.position; if (!force && p.distanceToSquared(this.at) < .5) return; this.at.copy(p); const f = 450 / Math.tan(cam.fov * Math.PI / 360); this.tris = 0; for (const s of this.sets) this.tris += s.pick(p.x, p.y, p.z, f, this.tol); }
}
