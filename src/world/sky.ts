// Atmosphere and time of day: single scattering sky, clouds, stars, sun and moon light, and all ambient colours.
import * as THREE from 'three';
import { G } from '../core/shading';

const ATMO = /* glsl */`
const vec3 bR = vec3(5.8, 13.5, 33.1) * 1e-6; const float bM = 5.0e-6; const vec3 bO = vec3(.65, 1.881, .085) * 1e-6; const float RE = 6371e3, RT = 6471e3;
vec2 sph(vec3 o, vec3 d, float r){ float b = dot(o,d), c = dot(o,o) - r*r, h = b*b - c; if (h < 0.) return vec2(1e9,-1e9); h = sqrt(h); return vec2(-b-h, -b+h); }
vec3 dens(float h){ return vec3(exp(-h/8000.), exp(-h/1200.), max(0., 1. - abs(h - 25e3)/15e3)); }
vec3 od(vec3 o, vec3 d){ float t = sph(o,d,RT).y / 6.; vec3 s = vec3(0.); for (int i=0;i<6;i++){ s += dens(length(o + d*t*(float(i)+.5)) - RE); } return s * t; }
vec3 trans(vec3 q){ return exp(-(bR*q.x + bM*1.1*q.y + bO*q.z)); }
vec3 atmosphere(vec3 d, vec3 sun){
  vec3 o = vec3(0., RE + 60., 0.); vec2 g = sph(o, d, RE); float T = sph(o, d, RT).y; if (g.x > 0.) T = min(T, g.x); float mu = dot(d, sun);
  float pR = .0597 * (1. + mu*mu); float gg = .78; float pM = .1193 * ((1.-gg*gg)*(1.+mu*mu)) / ((2.+gg*gg)*pow(1.+gg*gg-2.*gg*mu, 1.5));
  vec3 q = vec3(0.), sR = vec3(0.), sM = vec3(0.), ms = vec3(0.); float prev = 0.;
  for (int i=0;i<16;i++){ float x = (float(i)+1.)/16.; float t = T*x*x; float dt = t - prev; vec3 p = o + d*(prev + dt*.5); prev = t; vec3 de = dens(length(p)-RE); q += de*dt; vec3 u = normalize(p); 
    float shadow = sph(p, sun, RE - 200.).x > 0. ? 0. : 1.; vec3 tr = trans(q + od(p, sun)) * shadow; sR += tr*de.x*dt; sM += tr*de.y*dt; ms += trans(q*.7) * (de.x*bR + de.y*bM) * dt * smoothstep(-.16, .5, dot(u, sun)); }
  return (sR*bR*pR + sM*bM*pM) * 20. + ms * vec3(.50,.62,.78) * .55;
}`;
export const SKY_SCALE = 1.35;

class Lut {
  rt = new THREE.WebGLRenderTarget(256, 128, { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping });
  mat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { sun: { value: new THREE.Vector3() } }, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: `varying vec2 v; uniform vec3 sun; ${ATMO}\n void main(){ float a = (v.x - .5) * 6.2831853; float s = v.y * 2. - 1.; float e = sign(s) * s * s * 1.5707963; vec3 d = vec3(cos(e)*sin(a), sin(e), cos(e)*cos(a)); gl_FragColor = vec4(max(vec3(0.), atmosphere(d, sun)) * ${SKY_SCALE.toFixed(2)}, 1.); }` });
  scene = new THREE.Scene(); cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); constructor() { const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat); q.frustumCulled = false; this.scene.add(q); }
  render(r: THREE.WebGLRenderer, s: THREE.Vector3) { this.mat.uniforms.sun.value.copy(s); const o = r.getRenderTarget(); r.setRenderTarget(this.rt); r.render(this.scene, this.cam); r.setRenderTarget(o); }
}
// --- CPU copy of the same integral for light colours
const bR = [5.8e-6, 13.5e-6, 33.1e-6], bM = 5e-6, bO = [.65e-6, 1.881e-6, .085e-6], RE = 6371e3, RT = 6471e3;
const ray = (o: number[], d: number[], r: number) => { const b = o[0] * d[0] + o[1] * d[1] + o[2] * d[2], c = o[0] ** 2 + o[1] ** 2 + o[2] ** 2 - r * r, h = b * b - c; return h < 0 ? [1e9, -1e9] : [-b - Math.sqrt(h), -b + Math.sqrt(h)]; };
const den = (h: number) => [Math.exp(-h / 8000), Math.exp(-h / 1200), Math.max(0, 1 - Math.abs(h - 25e3) / 15e3)];
const optical = (o: number[], d: number[], n = 24) => { const t = ray(o, d, RT)[1] / n; const s = [0, 0, 0]; for (let i = 0; i < n; i++) { const k = t * (i + .5); const q = den(Math.hypot(o[0] + d[0] * k, o[1] + d[1] * k, o[2] + d[2] * k) - RE); for (let c = 0; c < 3; c++) s[c] += q[c] * t; } return s; };
const T3 = (q: number[]) => bR.map((b, i) => Math.exp(-(b * q[0] + bM * 1.1 * q[1] + bO[i] * q[2])));
function scatter(d: number[], s: number[]) {
  const o = [0, RE + 60, 0]; const T = ray(o, d, RT)[1]; const mu = d[0] * s[0] + d[1] * s[1] + d[2] * s[2]; const pR = .0597 * (1 + mu * mu), g = .78, pM = .1193 * ((1 - g * g) * (1 + mu * mu)) / ((2 + g * g) * Math.pow(1 + g * g - 2 * g * mu, 1.5)); const q = [0, 0, 0], out = [0, 0, 0]; let prev = 0;
  for (let i = 0; i < 16; i++) { const x = (i + 1) / 16, t = T * x * x, dt = t - prev, m = prev + dt * .5; prev = t; const p = [d[0] * m, o[1] + d[1] * m, d[2] * m]; const L = Math.hypot(p[0], p[1], p[2]); const e = den(L - RE); for (let c = 0; c < 3; c++) q[c] += e[c] * dt; const sh = ray(p, s, RE - 200)[0] > 0 ? 0 : 1; const oo = optical(p, s, 6); const tr = T3([q[0] + oo[0], q[1] + oo[1], q[2] + oo[2]]); const u = (p[0] * s[0] + p[1] * s[1] + p[2] * s[2]) / L; let ss = Math.min(1, Math.max(0, (u + .16) / .66)); ss = ss * ss * (3 - 2 * ss); const t7 = T3(q.map(v => v * .7));
    for (let c = 0; c < 3; c++) out[c] += (tr[c] * sh * e[0] * bR[c] * pR + tr[c] * sh * e[1] * bM * pM) * 20 * dt + t7[c] * (e[0] * bR[c] + e[1] * bM) * dt * ss * [.5, .62, .78][c] * .55; }
  return out.map(v => v * SKY_SCALE);
}

export class Sky {
  sunDir = new THREE.Vector3(0, 1, 0); lightDir = new THREE.Vector3(0, 1, 0); sun = new THREE.DirectionalLight(0xffffff, 3); far = new THREE.DirectionalLight(0xffffff, 0); group = new THREE.Group(); dome: THREE.Mesh; envScene = new THREE.Scene(); lut = new Lut();
  hour = 10; daylight = 1; night = 0; sunLevel = 1; cloud = .46; private noon: number[]; private last = new THREE.Vector3(9, 9, 9); mat: THREE.ShaderMaterial; uDayLum = 1;
  constructor(noise: THREE.Texture) {
    this.mat = new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: { lut: { value: this.lut.rt.texture }, noise: { value: noise }, sun: { value: this.sunDir }, moon: { value: new THREE.Vector3(.3, .5, .6).normalize() }, t: G.uTime, night: { value: 0 }, sunCol: { value: new THREE.Color() }, amb: { value: new THREE.Color() }, cover: { value: .46 }, glow: { value: 0 }, env: { value: 0 }, uReflPass: G.uReflPass },
      vertexShader: 'varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; }',
      fragmentShader: /* glsl */`varying vec3 d; uniform sampler2D lut, noise; uniform vec3 sun, moon, sunCol, amb; uniform float t, night, cover, glow, env, uReflPass;
      vec3 sky(vec3 r){ float e = asin(clamp(r.y, -1., 1.)); vec2 q = vec2(atan(r.x, r.z) / 6.2831853 + .5, .5 + .5 * sign(e) * sqrt(abs(e) / 1.5707963)); return textureLod(lut, q, 0.).rgb; }
      float n2(vec2 p){ return texture2D(noise, p).r; }
      float cl(vec2 p){ float b = n2(p * .021 + t * .00006) * .62 + n2(p * .067 - t * .0001) * .26 + n2(p * .21 + t * .0002) * .13 + n2(p * .73) * .055; return smoothstep(1. - cover, 1. - cover + .30, b * 1.02); }
      float h31(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      void main(){
        vec3 r = normalize(d); vec3 c = sky(vec3(r.x, max(r.y, .003), r.z)); float hz = exp(-max(0., r.y) * 9.);
        float mu = dot(r, sun); if (env < .5) { float disc = smoothstep(.99994, .99997, mu); c += sunCol * (disc * 220. + pow(max(0., mu), 1800.) * 2.6 + pow(max(0., mu), 90.) * .10); }
        c += vec3(.0045, .0065, .0125) * night * (1. + hz * 1.3) + vec3(.060, .036, .017) * glow * hz;
        if (night > .02 && r.y > 0. && env < .5) { vec3 g = floor(r * 210.); float s = h31(g); vec3 f = fract(r * 210.) - .5; c += step(.9965, s) * smoothstep(.42, .0, length(f)) * (.25 + 2.2 * fract(s * 913.)) * night * .30 * smoothstep(0., .25, r.y); float mm = dot(r, moon); c += vec3(.95, .93, .86) * smoothstep(.99990, .99993, mm) * 1.6 * night + vec3(.5, .6, .8) * pow(max(0., mm), 500.) * .03 * night; }
        if (r.y > .015) { vec2 p = r.xz / (r.y + .035) * 6.; float k = cl(p); if (k > .003) { vec2 sd = normalize(sun.xz + 1e-4) * (1.2 - sun.y) * .9; float l = exp(-(cl(p + sd * .6) * 1.1 + cl(p + sd * 1.6) * .9) * 1.05); float thick = smoothstep(0., 1., k);
          vec3 lit = sunCol * (.30 + .42 * pow(max(0., mu), 6.)) * (l + (1. - thick) * .45) + amb * (.95 - thick * .30); lit += vec3(.02, .013, .008) * glow * .8; float a = k * smoothstep(.015, .16, r.y) * .92; c = mix(c, lit, a); } }
        c = mix(c, amb * .5, smoothstep(0., -.25, r.y) * .85); gl_FragColor = vec4(c, uReflPass > .5 ? 40. : 1.);
      }` });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), this.mat); this.dome.frustumCulled = false; this.dome.renderOrder = -10; this.group.add(this.dome);
    const em = this.mat.clone(); em.uniforms = { ...this.mat.uniforms, env: { value: 1 } }; const e = new THREE.Mesh(this.dome.geometry, em); e.frustumCulled = false; e.scale.setScalar(10); this.envScene.add(e);
    this.group.add(this.sun, this.sun.target, this.far, this.far.target); this.sun.castShadow = this.far.castShadow = true;
    this.noon = this.average([0, Math.sin(1.05), Math.cos(1.05)]);
  }
  private average(s: number[]) { const o = [0, 0, 0]; let w = 0; for (const [d, k] of [[[0, 1, 0], 1], [[.7, .7, 0], 1], [[-.7, .7, 0], 1], [[0, .7, .7], 1], [[0, .7, -.7], 1], [[.94, .34, 0], .6], [[-.94, .34, 0], .6], [[0, .34, .94], .6], [[0, .34, -.94], .6]] as [number[], number][]) { const c = scatter(d, s); for (let i = 0; i < 3; i++) o[i] += Math.min(c[i], 3) * k; w += k; } return o.map(v => v / w); }
  static dirAt(h: number, out = new THREE.Vector3()) { const a = (h - 12.4) / 12 * Math.PI * .92, tilt = .74; return out.set(-Math.sin(a), Math.cos(a) * Math.cos(tilt) + .06, Math.cos(a) * Math.sin(tilt)).normalize(); }
  /** Returns true when the light changed enough that reflection probes and the volume should refresh. */
  setHour(h: number, renderer: THREE.WebGLRenderer, force = false): boolean {
    this.hour = ((h % 24) + 24) % 24; Sky.dirAt(this.hour, this.sunDir); if (!force && this.sunDir.distanceToSquared(this.last) < 4e-6) return false; this.last.copy(this.sunDir);
    const s = [this.sunDir.x, this.sunDir.y, this.sunDir.z]; this.lut.render(renderer, this.sunDir); const el = this.sunDir.y; const vis = THREE.MathUtils.smoothstep(el, -.035, .03); const tr = T3(optical([0, RE + 60, 0], [s[0], Math.max(s[1], .004), s[2]])); const I = 8.6 * vis * (1 - this.cloud * .25);
    const nightF = 1 - THREE.MathUtils.smoothstep(el, -.2, .02); this.night = nightF; const av = this.average(s); const nb = [.0040, .0058, .011]; for (let i = 0; i < 3; i++) av[i] += nb[i] * nightF * 2;
    const sunCol = new THREE.Color(tr[0] * I, tr[1] * I, tr[2] * I); (this.mat.uniforms.sunCol.value as THREE.Color).copy(sunCol); (this.mat.uniforms.amb.value as THREE.Color).setRGB(av[0], av[1], av[2]); this.mat.uniforms.night.value = nightF; this.mat.uniforms.glow.value = nightF;
    if (sunCol.r > .02) { this.sun.color.copy(sunCol); this.lightDir.copy(this.sunDir); this.sunLevel = 1; } else { this.sun.color.setRGB(.030, .042, .065); this.lightDir.copy(this.mat.uniforms.moon.value); this.sunLevel = 0; } this.sun.intensity = 1; this.far.color.setRGB(0, 0, 0); this.far.intensity = 1; G.uSunDir.value.copy(this.lightDir);
    const up = scatter([0, 1, 0], s); G.uSkyUp.value.setRGB(up[0] * .5 + av[0] * .5 + nb[0] * nightF, up[1] * .5 + av[1] * .5 + nb[1] * nightF, up[2] * .5 + av[2] * .5 + nb[2] * nightF).multiplyScalar(.92); const hz = this.average([s[0], s[1], s[2]]); G.uSkyHz.value.setRGB(hz[0] * 1.02 + nb[0] * nightF * 1.6, hz[1] + nb[1] * nightF * 1.6, hz[2] * .96 + nb[2] * nightF * 1.6);
    for (const c of [G.uSkyUp.value, G.uSkyHz.value]) { const l = c.r * .2126 + c.g * .7152 + c.b * .0722; c.lerp(new THREE.Color(l, l, l), .60).multiplyScalar(1.5); } const sd = Math.max(0, el) / Math.PI; G.uGround.value.setRGB((av[0] + sunCol.r * sd) * .22, (av[1] + sunCol.g * sd) * .215, (av[2] + sunCol.b * sd) * .2);
    const lum = (c: number[]) => c[0] * .2126 + c[1] * .7152 + c[2] * .0722; const k = lum(av) / lum(this.noon); G.uDay.value.setRGB(av[0] / this.noon[0], av[1] / this.noon[1], av[2] / this.noon[2]).lerp(new THREE.Color(k, k, k), .35)
      .multiplyScalar(.74); this.uDayLum = k; this.daylight = THREE.MathUtils.smoothstep(k, .02, .5);
    const f = [0, 1, 2, 3].map(i => scatter([Math.sin(i * 1.57), .035, Math.cos(i * 1.57)], s)); const fc = [0, 1, 2].map(c => f.reduce((a, b) => a + Math.min(2, b[c]), 0) / 4); G.uFog.value.set(fc[0] * .82 + .008 * nightF, fc[1] * .84 + .0078 * nightF, fc[2] * .88 + .0095 * nightF, .000115); const sc = .06 * vis; G.uFogSun.value.set(sunCol.r * sc, sunCol.g * sc, sunCol.b * sc, 1);
    return true;
  }
  /** Follow the focus point with texel-snapped shadow frusta. */
  private m = new THREE.Matrix4(); private v = new THREE.Vector3();
  place(focus: THREE.Vector3, nearR: number, farR: number, farDue: boolean) {
    const set = (l: THREE.DirectionalLight, R: number, depth: number) => { const c = l.shadow.camera; const tx = 2 * R / l.shadow.mapSize.x; this.m.lookAt(this.lightDir, new THREE.Vector3(), new THREE.Vector3(0, 1, 0)); const inv = this.m.clone().invert(); this.v.copy(focus).applyMatrix4(inv); this.v.x = Math.round(this.v.x / tx) * tx; this.v.y = Math.round(this.v.y / tx) * tx; this.v.applyMatrix4(this.m); l.target.position.copy(this.v); l.position.copy(this.v).addScaledVector(this.lightDir, depth); if (c.right !== R || c.far !== depth * 2) { c.left = c.bottom = -R; c.right = c.top = R; c.near = 1; c.far = depth * 2; c.updateProjectionMatrix(); } l.target.updateMatrixWorld(); l.updateMatrixWorld(); };
    set(this.sun, nearR, 160); if (farDue) { set(this.far, farR, 420); this.far.shadow.needsUpdate = true; }
  }
}
/** Small tiling fbm texture for clouds and general variation. */
export function noiseTexture(n = 256): THREE.DataTexture {
  const d = new Uint8Array(n * n * 4); const rnd = (() => { let s = 1234567; return () => (s = (s * 16807) % 2147483647) / 2147483647; })(); const oct = [8, 16, 32, 64, 128].map(f => ({ f, g: Float32Array.from({ length: f * f }, rnd) }));
  const smp = (g: Float32Array, f: number, x: number, y: number) => { const X = x * f, Y = y * f, x0 = Math.floor(X), y0 = Math.floor(Y); let a = X - x0, b = Y - y0; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); const at = (i: number, j: number) => g[((j + f) % f) * f + (i + f) % f]; return (at(x0, y0) * (1 - a) + at(x0 + 1, y0) * a) * (1 - b) + (at(x0, y0 + 1) * (1 - a) + at(x0 + 1, y0 + 1) * a) * b; };
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { let v = 0, w = 0, a = 1; for (const o of oct) { v += smp(o.g, o.f, x / n, y / n) * a; w += a; a *= .52; } v = (v / w - .5) * 1.7 + .5; const i = (y * n + x) * 4; d[i] = d[i + 1] = d[i + 2] = Math.max(0, Math.min(255, v * 255)); d[i + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
