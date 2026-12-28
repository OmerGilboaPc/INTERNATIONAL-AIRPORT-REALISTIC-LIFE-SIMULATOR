// Irradiance volume: ambient colour plus a dominant direction per cell, for two baked light sets that are blended on the CPU.
import * as THREE from 'three';
import { bytes, gunzip } from './assets';
export interface VolDef { o: number[]; d: number[]; n: number[]; }
export class Volume {
  n = 0; day!: Float32Array; lamp!: Float32Array; dir!: [Float32Array, Float32Array]; a!: THREE.Data3DTexture; b!: THREE.Data3DTexture; A!: Uint16Array; B!: Uint16Array; U = { uVolA: { value: null as THREE.Data3DTexture | null }, uVolB: { value: null as THREE.Data3DTexture | null }, uVolMin: { value: new THREE.Vector3() }, uVolSize: { value: new THREE.Vector3() }, uVolN: { value: new THREE.Vector3() } };
  constructor(public def: VolDef) { }
  async load(url: string) {
    const v = this.def, d = await gunzip(await bytes(url)); const n = this.n = v.n[0] * v.n[1] * v.n[2]; const rd = (o: number) => { const f = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) f[i] = d[o * n * 3 + i]; return f; };
    const sq = (f: Float32Array) => { for (let i = 0; i < f.length; i++) { const x = f[i] / 255; f[i] = x * x * 4; } return f; }; this.day = sq(rd(0)); this.lamp = sq(rd(4));
    const dir = (b: number, c0: Float32Array) => { const o = new Float32Array(n * 3); for (let a = 0; a < 3; a++) { const c = rd(b + 1 + a); for (let i = 0; i < n; i++) { const L = c0[i * 3] * .2126 + c0[i * 3 + 1] * .7152 + c0[i * 3 + 2] * .0722; const s = (c[i * 3] - 128) / 127 * c0[i * 3] * .2126 + (c[i * 3 + 1] - 128) / 127 * c0[i * 3 + 1] * .7152 + (c[i * 3 + 2] - 128) / 127 * c0[i * 3 + 2] * .0722; o[i * 3 + a] = L > 0 ? s : 0; } } return o; }; this.dir = [dir(0, this.day), dir(4, this.lamp)];
    const mk = () => { const A = new Uint16Array(n * 4); const t = new THREE.Data3DTexture(A as any, v.n[0], v.n[1], v.n[2]); t.type = THREE.HalfFloatType; t.format = THREE.RGBAFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; return { A, t }; }; const a = mk(), b = mk();
    this.a = a.t; this.b = b.t; this.A = a.A; this.B = b.A; const U = this.U; U.uVolA.value = a.t; U.uVolB.value = b.t; U.uVolN.value.set(v.n[0], v.n[1], v.n[2]); U.uVolMin.value.set(v.o[0], v.o[1], v.o[2]); U.uVolSize.value.set(v.d[0] * (v.n[0] - 1), v.d[1] * (v.n[1] - 1), v.d[2] * (v.n[2] - 1)); return this;
  }
  /** Blend both light sets for the given daylight and lamp colours. */
  mix(D: THREE.Color, L: THREE.Color) {
    const { n, day, lamp, dir, A, B } = this, H = THREE.DataUtils.toHalfFloat; const dc = [D.r, D.g, D.b], lc = [L.r, L.g, L.b]; const dl = D.r * .2126 + D.g * .7152 + D.b * .0722, ll = L.r * .2126 + L.g * .7152 + L.b * .0722;
    for (let i = 0; i < n; i++) { let lum = 0; for (let c = 0; c < 3; c++) { const x = day[i * 3 + c] * dc[c] + lamp[i * 3 + c] * lc[c]; A[i * 4 + c] = H(x); lum += x * [.2126, .7152, .0722][c]; } A[i * 4 + 3] = 15360; for (let c = 0; c < 3; c++) { const s = (dir[0][i * 3 + c] * dl + dir[1][i * 3 + c] * ll) / (lum + 1e-4); B[i * 4 + c] = H(Math.max(0, Math.min(1, s * .5 + .5))); } B[i * 4 + 3] = 15360; } this.a.needsUpdate = this.b.needsUpdate = true;
  }
  /** Mean irradiance near a point. */
  at(p: number[]) { const v = this.def; const i = [0, 1, 2].map(k => Math.max(0, Math.min(v.n[k] - 1, Math.round((p[k] - v.o[k]) / v.d[k])))); const q = i[0] + v.n[0] * (i[1] + v.n[1] * i[2]); const F = THREE.DataUtils.fromHalfFloat; const A = this.A; return F(A[q * 4]) * .2126 + F(A[q * 4 + 1]) * .7152 + F(A[q * 4 + 2]) * .0722; }
}
