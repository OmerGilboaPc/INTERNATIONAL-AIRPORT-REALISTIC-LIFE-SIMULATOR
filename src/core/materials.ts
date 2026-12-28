// Material library: names come from the build pipeline, surfaces from materials.json and the texture sets.
import * as THREE from 'three';
import table from '../data/materials.json';
import { enhance, G, ShadeOpts, ZoneEnv } from './shading';
import { tex } from './assets';

type Row = { c: string; r: number; m: number; t?: string; s?: number; floor?: number; sheen?: number; glass?: number; e?: number; ec?: string };
const T = table as unknown as Record<string, Row>; let means: Record<string, number[]> = {}, ph: Record<string, any> = {};
export const setTextureInfo = (m: typeof means, p: typeof ph) => { means = m; ph = p; };
const cache = new Map<string, THREE.Material>(); export const emitters: { m: THREE.MeshBasicMaterial; c: THREE.Color; e: number }[] = [];
export const matRow = (n: string) => T[n];
export interface MatCtx { env?: ZoneEnv; envKey?: string; lm?: { day: THREE.Texture; lamp: THREE.Texture }; page?: number; outdoor?: boolean; screens?: (name: string) => THREE.Material | null; vcolor?: boolean; extra?: Partial<ShadeOpts>; extraKey?: string; }

export function material(name: string, x: MatCtx = {}): THREE.Material {
  const key = [name, x.envKey || '', x.page ?? -1, x.outdoor ? 'o' : '', x.vcolor ? 'v' : '', x.extraKey || ''].join('|'); const hit = cache.get(key); if (hit) return hit;
  let m: THREE.Material; const lm = x.lm && (x.page ?? -1) >= 0 ? x.lm : undefined; const base: ShadeOpts = { env: x.env, lm, outdoor: x.outdoor, key: x.extraKey, ...x.extra };
  if (name.startsWith('screen')) { const s = x.screens?.(name); if (s) { cache.set(key, s); return s; } }
  if (name.startsWith('ph:')) {
    const p = ph[name.slice(3)] || {}; const s = new THREE.MeshStandardMaterial({ roughness: p.rough ?? 1, metalness: p.rt ? p.metal ?? 0 : 0, side: p.two ? THREE.DoubleSide : THREE.FrontSide }); s.color.setRGB(...((p.c || [1, 1, 1]).slice(0, 3) as [number, number, number]));
    if (p.ct) s.map = tex('ph/' + p.ct, { srgb: true, flip: false }); if (p.nt) s.normalMap = tex('ph/' + p.nt, { flip: false }); if (p.rt) { s.roughnessMap = tex('ph/' + p.rt, { flip: false }); s.metalnessMap = s.roughnessMap; } if (p.alpha !== 'OPAQUE' && p.alpha) { s.alphaTest = .45; s.side = THREE.DoubleSide; }
    m = enhance(s, base);
  } else {
    const d = T[name] || (name.startsWith('case') ? { c: '#ffffff', r: name === 'case_soft' ? .85 : .34, m: 0, ...(name === 'case_soft' ? { t: 'linen', s: .5 } : {}) } : { c: '#8a8a8a', r: .6, m: 0 }) as Row;
    if (d.e) { const b = new THREE.MeshBasicMaterial(); const c = new THREE.Color(d.ec || d.c); b.color.copy(c).multiplyScalar(d.e); emitters.push({ m: b, c, e: d.e }); m = enhance(b, { key: 'e' }); }
    else {
      const s = d.sheen ? new THREE.MeshPhysicalMaterial({ sheen: .35, sheenRoughness: .8, sheenColor: new THREE.Color(d.c).lerp(new THREE.Color(1, 1, 1), .4) }) : new THREE.MeshStandardMaterial(); s.color.set(d.c); s.roughness = d.r; s.metalness = d.m;
      if (d.t) { const mean = means[d.t] || [.5, .5, .5]; s.map = tex(`tex/${d.t}_c.webp`, { srgb: true, repeat: 1 / (d.s || 1) }); s.normalMap = tex(`tex/${d.t}_n.webp`, { repeat: 1 / (d.s || 1) }); s.color.r /= mean[0]; s.color.g /= mean[1]; s.color.b /= mean[2]; s.normalScale.setScalar(name.startsWith('floor') ? .5 : 1); base.nr = true; }
      if (name.startsWith('vc') || x.vcolor) s.vertexColors = true;
      if (d.glass) { s.opacity = d.glass; s.side = THREE.DoubleSide; base.glass = true; s.envMapIntensity = 1.0; }
      if (d.floor) base.floor = true; if (['grass', 'asphalt', 'asphalt_runway', 'concrete_apron', 'paving'].includes(name)) base.vary = name === 'grass' ? .9 : .55;
      if (name === 'glass_frost') s.roughness = .55;
      m = enhance(s, base);
    }
  }
  m.name = name; m.shadowSide = THREE.DoubleSide; cache.set(key, m); return m;
}
/** Rebind reflection probe textures after they were captured. */
export function bindEnv(envs: Map<string, ZoneEnv>) { for (const [k, m] of cache) { const e = envs.get(k.split('|')[1]); const s = m as THREE.MeshStandardMaterial; if (e && s.isMeshStandardMaterial && s.envMap !== e.tex.value) { const had = !!s.envMap; s.envMap = e.tex.value; if (had !== !!s.envMap) s.needsUpdate = true; } } }
/** Lamp level drives every emitter. */
export function setLamps(level: number) { for (const e of emitters) e.m.color.copy(e.c).multiplyScalar(e.e * (.25 + .75 * level)); }
export const allMaterials = () => [...cache.values()]; export { G };
