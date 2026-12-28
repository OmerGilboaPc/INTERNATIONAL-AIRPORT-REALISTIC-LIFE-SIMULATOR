// Lightmaps arrive as two small grey images, brightness and tint, because 8 bit colour WebP leaves green and pink
// patches in dim light. The graphics card joins them once into a 10 bit texture (same memory as 8 bit).
import * as THREE from 'three';
import { BASE, track } from './assets';

const vert = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const frag = `precision highp float; varying vec2 vUv; uniform sampler2D tL, tC; uniform vec2 px;
// Average the neighbours that differ by no more than one step: turns the 8 bit staircase back into a gradient.
float smoothed(sampler2D t, vec2 u, vec2 p, vec2 lo, vec2 hi, float lim) {
  float c = texture2D(t, clamp(u, lo, hi)).r, s = c * 2., n = 2.;
  for (int i = 0; i < 16; i++) { float a = float(i) * 2.39996, r = 1. + float(i) * .45; float v = texture2D(t, clamp(u + vec2(cos(a), sin(a)) * r * p, lo, hi)).r; if (abs(v - c) < lim) { s += v; n += 1.; } }
  return s / n; }
void main(){
  float l = smoothed(tL, vUv, px, vec2(0.), vec2(1.), 1.7 / 255.); l *= l; l *= l;
  vec2 cp = vec2(px.x, px.y * 2.), u = vec2(vUv.x * .5, vUv.y); float r = smoothed(tC, u, cp, cp * .5, vec2(.5 - cp.x * .5, 1.), 2.2 / 255.), b = smoothed(tC, u + vec2(.5, 0.), cp, vec2(.5 + cp.x * .5, 0.), vec2(1.), 2.2 / 255.);
  r = r * .75 + .05; b = b * .75 + .05; vec3 c = l * 3. * vec3(r, max(0., 1. - r - b), b);
  float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5; gl_FragColor = vec4(sqrt(sqrt(clamp(c, 0., 1.))) + n / 1023., 1.);
}`;
/** Light is stored as its fourth root over a range of 4; shaders read `4 * v^4`. */
export function lightmap(r: THREE.WebGLRenderer, name: string): THREE.Texture {
  const rt = new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); const t = rt.texture; t.internalFormat = 'RGB10_A2'; t.type = 'UNSIGNED_INT_2_10_10_10_REV' as unknown as THREE.TextureDataType; t.name = name;
  const grey = async (u: string) => { const q = await fetch(BASE + u); if (!q.ok) throw new Error(u); const m = await createImageBitmap(await q.blob(), { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); const x = new THREE.Texture(m as any); x.flipY = false; x.format = THREE.RGBAFormat; x.generateMipmaps = false; x.minFilter = x.magFilter = THREE.LinearFilter; x.needsUpdate = true; return x; };
  void track(Promise.all([grey(`world/${name}.webp`), grey(`world/${name}_c.webp`)]).then(([l, c]) => {
    const w = (l.image as ImageBitmap).width, h = (l.image as ImageBitmap).height; rt.setSize(w, h);
    const m = new THREE.ShaderMaterial({ vertexShader: vert, fragmentShader: frag, uniforms: { tL: { value: l }, tC: { value: c }, px: { value: new THREE.Vector2(1 / w, 1 / h) } }, depthTest: false, depthWrite: false, toneMapped: false }); const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); q.frustumCulled = false; const s = new THREE.Scene(); s.add(q);
    const old = r.getRenderTarget(), au = r.shadowMap.autoUpdate; r.shadowMap.autoUpdate = false; r.setRenderTarget(rt); r.render(s, new THREE.Camera()); r.setRenderTarget(old); r.shadowMap.autoUpdate = au;
    for (const x of [l, c]) { x.dispose(); (x.image as ImageBitmap).close(); } m.dispose(); q.geometry.dispose();
  }), name);
  return t;
}
