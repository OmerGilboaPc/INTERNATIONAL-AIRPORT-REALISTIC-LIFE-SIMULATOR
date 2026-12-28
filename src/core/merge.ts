// Draw call reduction: every untextured part of an object becomes one mesh, with colour, roughness, metalness, tint mask and glow stored per vertex.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { matRow } from './materials';

export interface Part { mat: string; geo: THREE.BufferGeometry; }
const FOLD = /^(steel|leather_black|belt|rubber)$/;       // textures too fine to matter on small moving parts
export const solid = (n: string, fold = true) => { const r = matRow(n) as any; return !!r && !r.glass && !r.a && !r.sheen && !r.floor && (!r.t || fold && FOLD.test(n)) && !/^(screen|ph:|vc|leaf|mark|decal|city|solar|case|grass)/.test(n) && !['ac_body', 'ac_fin', 'ac_window', 'tower_glass'].includes(n); };
const C = new THREE.Color();
/** Geometry with surface attributes. `tint` returns the tint mask for a material (0 none, 1 first, .5 second colour). */
export function paint(parts: { mat: string; geo: THREE.BufferGeometry; m?: THREE.Matrix4 }[], tint: (n: string) => number): THREE.BufferGeometry {
  const l = parts.map(p => { let g = new THREE.BufferGeometry(); const s = p.geo, n = s.attributes.position.count; const P = new Float32Array(n * 3), N = new Float32Array(n * 3); const sp = s.attributes.position, sn = s.attributes.normal; for (let i = 0; i < n; i++) { P[i * 3] = sp.getX(i); P[i * 3 + 1] = sp.getY(i); P[i * 3 + 2] = sp.getZ(i); N[i * 3] = sn.getX(i); N[i * 3 + 1] = sn.getY(i); N[i * 3 + 2] = sn.getZ(i); } g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); if (s.index) g.setIndex(new THREE.BufferAttribute(new Uint32Array(s.index.array), 1)); else g.setIndex(Array.from({ length: n }, (_, i) => i)); if (p.m) g = g.applyMatrix4(p.m);
    const r = matRow(p.mat) as any; const t = tint(p.mat); C.set(t ? '#ffffff' : r.e ? r.ec || r.c : r.c); const c = new Uint16Array(n * 3), q = new Uint8Array(n * 4); const rr = [C.r, C.g, C.b].map(v => Math.round(Math.min(1, v) * 65535)), S = [r.r, r.m, t, Math.min(1, (r.e || 0) / 8)].map(v => Math.round(v * 255)); for (let i = 0; i < n; i++) { c.set(rr, i * 3); q.set(S, i * 4); } g.setAttribute('color', new THREE.BufferAttribute(c, 3, true)); g.setAttribute('aSurf', new THREE.BufferAttribute(q, 4, true)); return g; });
  const o = l.length === 1 ? l[0] : mergeGeometries(l)!; o.computeBoundingBox(); o.computeBoundingSphere(); return o;
}
/** Splits a part list into one merged piece (named "multi") and whatever needs its own material. */
export function fuse(parts: Part[], tint: (n: string) => number = () => 0, fold = true): Part[] { const a = parts.filter(p => solid(p.mat, fold)), b = parts.filter(p => !solid(p.mat, fold)); if (a.length < 2) return parts; return [{ mat: 'multi', geo: paint(a, tint) }, ...b]; }
