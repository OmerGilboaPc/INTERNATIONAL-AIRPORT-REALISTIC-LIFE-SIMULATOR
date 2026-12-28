// Asset loading: packed meshes (.amb), bitmap textures and JSON, with byte-free progress reporting.
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

export const BASE = 'assets/';
let total = 0, done = 0; let onProg: (f: number, label: string) => void = () => {};
export const onProgress = (f: typeof onProg) => { onProg = f; };
export async function track<T>(p: Promise<T>, label = ''): Promise<T> { total++; try { return await p; } finally { done++; onProg(done / total, label); } }
export const json = <T = any>(u: string) => track(fetch(BASE + u).then(r => { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json() as Promise<T>; }), u);
export const bytes = (u: string) => track(fetch(BASE + u).then(r => { if (!r.ok) throw new Error(u + ' ' + r.status); return r.arrayBuffer(); }), u);
export async function gunzip(b: ArrayBuffer | Uint8Array): Promise<Uint8Array> {
  const u = b instanceof Uint8Array ? b : new Uint8Array(b); if (u[0] !== 0x1f || u[1] !== 0x8b) return u;   // some hosts already inflate
  return new Uint8Array(await new Response(new Blob([u as BlobPart]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}

export interface Amb { name: string; mat: string; geo: THREE.BufferGeometry; }
/** Decode a packed mesh container into plain float geometry. */
export async function loadAmb(url: string): Promise<{ meshes: Amb[]; extras: any }> {
  const buf = await bytes(url); await MeshoptDecoder.ready; const dv = new DataView(buf); const hl = dv.getUint32(4, true); const h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, hl))); const base = 8 + hl;
  const src = (r: number[]) => new Uint8Array(buf, base + r[0], r[1]);
  const meshes = h.meshes.map((e: any) => {
    const v = e.v, g = new THREE.BufferGeometry(); const dec = (r: number[], st: number) => { const o = new Uint8Array(v * st); (MeshoptDecoder as any).decodeVertexBuffer(o, v, st, src(r)); return o.buffer; };
    const P = new Uint16Array(dec(e.P, 8)), U = new Uint16Array(dec(e.U, 4)); const p = new Float32Array(v * 3), u = new Float32Array(v * 2);
    for (let i = 0; i < v; i++) { for (let c = 0; c < 3; c++) p[i * 3 + c] = e.pl[c] + P[i * 4 + c] / 65535 * e.pe[c]; u[i * 2] = e.ul[0] + U[i * 2] / 65535 * e.ue[0]; u[i * 2 + 1] = e.ul[1] + U[i * 2 + 1] / 65535 * e.ue[1]; }
    g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); const nb = new THREE.InterleavedBuffer(new Int8Array(dec(e.N, 4)), 4); g.setAttribute('normal', new THREE.InterleavedBufferAttribute(nb, 3, 0, true));
    if (e.L) g.setAttribute('lmuv', new THREE.BufferAttribute(new Uint16Array(dec(e.L, 4)), 2, true)); if (e.C) g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(dec(e.C, 4)), 4, true));
    const io = new Uint8Array(e.i * 4); (MeshoptDecoder as any).decodeIndexBuffer(io, e.i, 4, src(e.I)); const i32 = new Uint32Array(io.buffer); g.setIndex(new THREE.BufferAttribute(v < 65536 ? new Uint16Array(i32) : i32, 1)); g.computeBoundingSphere(); g.computeBoundingBox();
    return { name: e.n, mat: e.m, geo: g };
  });
  return { meshes, extras: h.x };
}

const tcache = new Map<string, THREE.Texture>(); export let ANISO = 8; export const setAniso = (n: number) => { ANISO = n; }; let texScale = 1; export const setTexScale = (s: number) => { texScale = s; };
/** Texture that starts as a flat colour and swaps in the decoded bitmap when ready. */
export function tex(url: string, o: { srgb?: boolean; flip?: boolean; repeat?: number; fill?: [number, number, number]; full?: boolean } = {}): THREE.Texture {
  const k = url + '|' + (o.repeat || 1) + (o.flip === false ? 'n' : ''); const c = tcache.get(k); if (c) return c;
  const t = new THREE.Texture(); tcache.set(k, t); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = ANISO; if (o.repeat) t.repeat.setScalar(o.repeat); t.flipY = false;
  track(fetch(BASE + url).then(r => { if (!r.ok) throw new Error(url); return r.blob(); }).then(async b => { let bm = await createImageBitmap(b, { imageOrientation: o.flip === false ? 'none' : 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); if (texScale < 1 && !o.full && bm.width > 256) { const s = await createImageBitmap(bm, { resizeWidth: bm.width * texScale, resizeHeight: bm.height * texScale, resizeQuality: 'medium' }); bm.close(); bm = s; } t.image = bm; t.needsUpdate = true; }).catch(e => console.warn('texture', url, e)), url.split('/').pop());
  return t;
}
export const texturesReady = () => new Promise<void>(r => { const f = () => { if (done >= total) r(); else setTimeout(f, 60); }; f(); });
