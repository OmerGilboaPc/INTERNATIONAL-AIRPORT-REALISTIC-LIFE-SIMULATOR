// Material library: names come from the build pipeline, surfaces from materials.json and the texture sets.
import * as THREE from 'three';
import table from '../data/materials.json';
import { enhance, G, ShadeOpts, ZoneEnv } from './shading';
import { tex } from './assets';

type Row = { a?: number; c: string; r: number; m: number; t?: string; s?: number; floor?: number; sheen?: number; glass?: number; e?: number; ec?: string };
const T = table as unknown as Record<string, Row>; let means: Record<string, number[]> = {}, ph: Record<string, any> = {};
export const setTextureInfo = (m: typeof means, p: typeof ph) => { means = m; ph = p; };
const GN = 'float gn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1., 0.), vec2(127.1, 311.7)), dot(i + vec2(0., 1.), vec2(127.1, 311.7)), dot(i + 1., vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }';
const cache = new Map<string, THREE.Material>(); export const emitters: { m: THREE.MeshBasicMaterial; c: THREE.Color; e: number }[] = [];
export const matRow = (n: string) => T[n];
export interface MatCtx { env?: ZoneEnv; envKey?: string; lm?: { day: THREE.Texture; lamp: THREE.Texture }; page?: number; outdoor?: boolean; screens?: (name: string) => THREE.Material | null; vcolor?: boolean; extra?: Partial<ShadeOpts>; extraKey?: string; }

export function material(name: string, x: MatCtx = {}): THREE.Material {
  const key = [name, x.envKey || '', x.page ?? -1, x.outdoor ? 'o' : '', x.vcolor ? 'v' : '', x.extraKey || ''].join('|'); const hit = cache.get(key); if (hit) return hit;
  let m: THREE.Material; const lm = x.lm && (x.page ?? -1) >= 0 ? x.lm : undefined; const base: ShadeOpts = { env: x.env, lm, outdoor: x.outdoor, key: x.extraKey, ...x.extra };
  if (name.startsWith('screen')) { const s = x.screens?.(name); if (s) { cache.set(key, s); return s; } }
  if (name === 'multi') m = enhance(new THREE.MeshStandardMaterial({ vertexColors: true }), { ...base, surf: true, key: (x.extraKey || '') + 'multi' });
  else if (name.startsWith('ph:')) {
    const p = ph[name.slice(3)] || {}; const s = new THREE.MeshStandardMaterial({ roughness: p.rough ?? 1, metalness: p.rt ? p.metal ?? 0 : 0, side: p.two ? THREE.DoubleSide : THREE.FrontSide }); s.color.setRGB(...((p.c || [1, 1, 1]).slice(0, 3) as [number, number, number]));
    if (p.ct) s.map = tex('ph/' + p.ct, { srgb: true, flip: false }); if (p.nt) s.normalMap = tex('ph/' + p.nt, { flip: false }); if (p.rt) { s.roughnessMap = tex('ph/' + p.rt, { flip: false }); s.metalnessMap = s.roughnessMap; } if (p.alpha !== 'OPAQUE' && p.alpha) { s.alphaTest = .45; s.side = THREE.DoubleSide; }
    m = enhance(s, base);
  } else {
    const d = T[name] || (name.startsWith('case') ? { c: '#ffffff', r: name === 'case_soft' ? .85 : .34, m: 0, ...(name === 'case_soft' ? { t: 'linen', s: .5 } : {}) } : { c: '#8a8a8a', r: .6, m: 0 }) as Row;
    if (d.e) { const b = new THREE.MeshBasicMaterial(); const c = new THREE.Color(d.ec || d.c); b.color.copy(c).multiplyScalar(d.e); emitters.push({ m: b, c, e: d.e }); m = enhance(b, { key: 'e' }); }
    else {
      const s = d.sheen ? new THREE.MeshPhysicalMaterial({ sheen: .35, sheenRoughness: .8, sheenColor: new THREE.Color(d.c).lerp(new THREE.Color(1, 1, 1), .4) }) : new THREE.MeshStandardMaterial(); s.color.set(d.c); s.roughness = d.r; s.metalness = d.m;
      if (d.t) { const mean = means[d.t] || [.5, .5, .5]; s.map = tex(`tex/${d.t}_c.webp`, { srgb: true, repeat: 1 / (d.s || 1) }); s.normalMap = tex(`tex/${d.t}_n.webp`, { repeat: 1 / (d.s || 1) }); s.color.r /= mean[0]; s.color.g /= mean[1]; s.color.b /= mean[2]; s.normalScale.setScalar(name.startsWith('floor') ? .16 : /steel|chrome|aluminium/.test(name) ? .22 : name.startsWith('wood') ? .6 : 1); base.nr = true; }
      if (name.startsWith('vc') || x.vcolor) s.vertexColors = true;
      if (d.glass) { s.opacity = d.glass; s.side = THREE.DoubleSide; base.glass = true; s.envMapIntensity = 1.0; }
      if (d.floor) base.floor = true; if (['grass', 'asphalt', 'asphalt_runway', 'concrete_apron', 'paving'].includes(name)) { base.vary = .3; base.key = 'macro'; base.extraFragPars = GN; base.extraColor = '{ vec2 w = vWPos.xz; diffuseColor.rgb *= .80 + .26 * gn(w * .031) + .20 * gn(w * .0083 + 5.) - .10 * smoothstep(.55, .8, gn(w * .19 + 2.)); }'; }
      if (name === 'glass_frost') s.roughness = .55;
      if (d.a) { s.transparent = true; s.opacity = d.a; s.depthWrite = false; }
      if (/^(mark|decal)/.test(name)) { s.polygonOffset = true; s.polygonOffsetFactor = name.startsWith('decal') ? -3 : -4; s.polygonOffsetUnits = name.startsWith('decal') ? -24 : -40; } else if (/^(asphalt|concrete_apron|paving|kerb)/.test(name)) { s.polygonOffset = true; s.polygonOffsetFactor = -1.5; s.polygonOffsetUnits = name === 'kerb' ? -30 : name === 'asphalt_runway' ? -16 : name === 'paving' ? -14 : name === 'asphalt' ? -12 : -8; }
      if (name.startsWith('leaf')) { s.map = leafTexture(); s.alphaTest = .42; s.side = THREE.DoubleSide; s.vertexColors = true; s.color.set(name === 'leaf' ? '#5d7a34' : '#75863a'); base.extraEnd = 'gl_FragColor.rgb *= 1.;'; base.extraNormal = 'normal = normalize(vNormal);'; base.key = 'leaf'; }
      if (name.startsWith('city') || name === 'tower_glass') Object.assign(base, cityShader(name)), base.key = name;
      if (name === 'grass') { base.vary = 0; base.key = 'grass'; base.extraFragPars = GN;
        base.extraColor = `{ vec2 w = vWPos.xz; float d = length(vWPos - cameraPosition); vec3 a = diffuseColor.rgb, b = diffuse * texture2D(map, mat2(.8, .6, -.6, .8) * w * .031).rgb, c = diffuse * texture2D(map, w * .0067 + .3).rgb; vec3 g = mix(a, mix(b, c, .45), smoothstep(12., 160., d) * .82); float n = gn(w * .0052) * .55 + gn(w * .021) * .3 + gn(w * .11) * .15; float m = gn(w * .0021 + 7.); g = mix(g, g * vec3(1.62, 1.28, .92), smoothstep(.36, .74, n)); g *= .78 + .5 * m; float hill = smoothstep(6., 60., vWPos.y); g = mix(g, vec3(.045, .075, .030) * (.7 + .8 * gn(w * .03)), hill * smoothstep(.40, .56, gn(w * .0034 + 3.) * .6 + gn(w * .012) * .4)); diffuseColor.rgb = g; }`; }
      if (name === 'solar') { base.extraColor = '{ vec2 g = abs(fract(vWPos.xz * vec2(1.0, .65) * 3.) - .5); diffuseColor.rgb += smoothstep(.46, .5, max(g.x, g.y)) * .12; }'; base.key = 'solar'; }
      m = enhance(s, base);
    }
  }
  m.name = name; m.shadowSide = THREE.DoubleSide; cache.set(key, m); return m;
}
let leafT: THREE.Texture | null = null;
/** A spray of leaves with alpha, drawn once. */
function leafTexture() {
  if (leafT) return leafT; const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d')!; const R = ((s) => () => (s = (s * 16807) % 2147483647) / 2147483647)(77); x.translate(128, 128);
  for (let i = 0; i < 46; i++) { const a = R() * 6.28, r = Math.sqrt(R()) * 98; x.save(); x.translate(Math.cos(a) * r, Math.sin(a) * r); x.rotate(a + (R() - .5) * 2.2); const v = 150 + R() * 105 | 0; x.fillStyle = `rgb(${v * .94 | 0},${v},${v * .86 | 0})`; const L = 17 + R() * 13, W = L * .42; x.beginPath(); x.moveTo(-L, 0); x.quadraticCurveTo(0, -W * 1.5, L, 0); x.quadraticCurveTo(0, W * 1.5, -L, 0); x.fill(); x.strokeStyle = 'rgba(40,50,20,.35)'; x.lineWidth = 1.2; x.beginPath(); x.moveTo(-L, 0); x.lineTo(L, 0); x.stroke(); x.restore(); }
  const im = x.getImageData(0, 0, 256, 256), d = im.data; for (let i = 0; i < d.length; i += 4) if (d[i + 3] < 128) { d[i] = d[i + 1] = d[i + 2] = 190; } x.putImageData(im, 0, 0); leafT = new THREE.CanvasTexture(c); leafT.colorSpace = THREE.SRGBColorSpace; leafT.anisotropy = 4; return leafT;
}
/** Procedural window grids for distant buildings, lit at random after dark. */
function cityShader(name: string): Partial<ShadeOpts> {
  const near = name === 'tower_glass', w = near ? '1.9, 3.4' : name === 'city' ? '3.2, 3.3' : '2.4, 3.6';
  return { uniforms: { uNight: G.uApronOn }, extraFragPars: 'uniform float uNight; varying vec3 vWN; float hcity(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); } vec3 cityGlow;', extraVertPars: 'varying vec3 vWN;', extraVert: 'vWN = normalize(mat3(modelMatrix) * normal);',
    extraColor: `cityGlow = vec3(0.); if (abs(vWN.y) < .5) { vec2 q = vec2(abs(vWN.x) > abs(vWN.z) ? vWPos.z : vWPos.x, vWPos.y) / vec2(${w}); vec2 f = fract(q), id = floor(q); float aa = fwidth(q.y) * .7; float m = smoothstep(.16, .16 + aa, f.x) * smoothstep(.16, .16 + aa, 1. - f.x) * smoothstep(.2, .2 + aa, f.y) * smoothstep(.16, .16 + aa, 1. - f.y); m = mix(m, .42, clamp(aa * 1.3 - .2, 0., 1.)); float h = hcity(id + floor(vWPos.xz * .013)); ${near ? 'diffuseColor.rgb = mix(diffuseColor.rgb * 1.5, diffuseColor.rgb * .7, m);' : 'diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.09, .12, .15), m * .8);'} cityGlow = mix(vec3(1., .72, .42), vec3(.8, .9, 1.), step(.75, fract(h * 7.3))) * m * step(${near ? '.55' : '.6'}, h) * uNight * (.35 + fract(h * 31.) * .9) * ${near ? '.5' : '.45'}; }`, extraEnd: 'gl_FragColor.rgb += cityGlow;' };
}
/** Rebind reflection probe textures after they were captured. */
export function bindEnv(envs: Map<string, ZoneEnv>) { for (const [k, m] of cache) { const e = envs.get(k.split('|')[1]); const s = m as THREE.MeshStandardMaterial; if (e && s.isMeshStandardMaterial && s.envMap !== e.tex.value) { const had = !!s.envMap; s.envMap = e.tex.value; if (had !== !!s.envMap) s.needsUpdate = true; } } }
/** Lamp level drives every emitter. */
export function setLamps(level: number) { G.uLampE.value = .25 + .75 * level; for (const e of emitters) e.m.color.copy(e.c).multiplyScalar(e.e * (.25 + .75 * level)); }
export const allMaterials = () => [...cache.values()]; export { G };
