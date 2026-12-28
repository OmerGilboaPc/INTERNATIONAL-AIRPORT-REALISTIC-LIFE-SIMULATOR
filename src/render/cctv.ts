// Live pictures for the video wall in the security control room: six fixed cameras, rendered one at a time while someone is there to watch.
import * as THREE from 'three';
import { G } from '../core/shading';
import { mkCanvas } from '../world/signs';

type V3 = [number, number, number];
const VIEWS: { n: string; p: V3; to: V3; fov: number }[] = [
  { n: 'CAM 01  CHECK-IN HALL', p: [-52, 12.2, 38], to: [0, 5.2, 24], fov: 66 }, { n: 'CAM 02  SECURITY', p: [-15.5, 8.75, 13.5], to: [6, 5.6, 0], fov: 74 }, { n: 'CAM 03  PIER WEST', p: [-34, 10.6, -44], to: [-86, 4, -30], fov: 58 },
  { n: 'CAM 04  STAND A3', p: [-8, 21, -55], to: [16, 0, -78], fov: 66 }, { n: 'CAM 05  BAGGAGE RECLAIM', p: [30, 3.15, 5], to: [-12, -1.2, -10], fov: 68 }, { n: 'CAM 06  KERBSIDE', p: [44, 11.5, 62], to: [-24, 5, 50], fov: 52 },
];
const W = 416, H = 196;
export class Cctv {
  tex: THREE.Texture[] = []; private rt: THREE.WebGLRenderTarget[]; private raw: THREE.WebGLRenderTarget; private i = 0; private wait = 0; cam = new THREE.PerspectiveCamera(60, W / H, .15, 1600); private q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); private s = new THREE.Scene(); private oc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); private mat: THREE.ShaderMaterial; private osd = mkCanvas(W, 24); private osdT = new THREE.CanvasTexture(this.osd); ready = 0;
  constructor() {
    this.raw = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 2, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.rt = VIEWS.map(() => new THREE.WebGLRenderTarget(W, H, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter })); this.tex = this.rt.map(r => r.texture); this.cam.layers.enable(1);
    this.mat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, toneMapped: false, uniforms: { t: { value: this.raw.texture }, o: { value: this.osdT }, z: { value: 0 } }, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: `varying vec2 v; uniform sampler2D t, o; uniform float z; void main(){ vec3 c = max(vec3(0.), textureLod(t, v, 0.).rgb); float a = 0.; for (int y = 0; y < 3; y++) for (int x = 0; x < 5; x++) a += log(clamp(dot(textureLod(t, (vec2(x, y) + .5) / vec2(5., 3.), 5.).rgb, vec3(.21, .72, .07)), .004, 8.)); c *= .29 / exp(a / 15. * .85); c = 1. - exp(-c * 1.1);
        c = mix(vec3(dot(c, vec3(.21, .72, .07))), c, .78) * vec3(.94, 1.0, 1.04); vec2 g = v - .5; c *= 1. - dot(g, g) * .8; c *= .96 + .04 * sin(v.y * ${H}. * 3.14159); c += (fract(sin(dot(gl_FragCoord.xy + z, vec2(12.9898, 78.233))) * 43758.5453) - .5) * .02;
        if (v.y > 1. - 24. / ${H}.) { vec4 k = texture2D(o, vec2(v.x, 1. - (1. - v.y) * ${H}. / 24.)); c = mix(c, k.rgb, k.a); } gl_FragColor = vec4(c, 1.); }` }); this.q.material = this.mat; this.q.frustumCulled = false; this.s.add(this.q);
  }
  /** Camera to draw next, or null when it is not time yet. */
  next(dt: number): THREE.PerspectiveCamera | null {
    if ((this.wait -= dt) > 0 && this.ready >= VIEWS.length) return null; this.wait = .22; const v = VIEWS[this.i]; this.cam.position.set(...v.p); this.cam.lookAt(...v.to); this.cam.fov = v.fov; this.cam.updateProjectionMatrix(); this.cam.updateMatrixWorld(true); return this.cam;
  }
  render(r: THREE.WebGLRenderer, scene: THREE.Scene, now: number) {
    const c = this.osd.getContext('2d')!; const s = Math.floor(now * 60) % 86400, p = (n: number) => String(Math.floor(n)).padStart(2, '0'); c.clearRect(0, 0, W, 24); c.fillStyle = 'rgba(4,8,12,.62)'; c.fillRect(0, 0, W, 24); c.font = '600 14px "Inter Variable", sans-serif'; c.textBaseline = 'middle'; c.fillStyle = '#f2f6f8'; c.fillText(VIEWS[this.i].n, 8, 13); c.textAlign = 'right'; c.fillText(`${p(s / 3600)}:${p(s / 60 % 60)}:${p(s % 60)}`, W - 8, 13); c.textAlign = 'left'; this.osdT.needsUpdate = true;
    const on = G.uReflOn.value, o = r.getRenderTarget(); G.uReflOn.value = 0; r.shadowMap.needsUpdate = false; r.setRenderTarget(this.raw); r.setClearColor(0, 1); r.clear(); r.render(scene, this.cam); this.mat.uniforms.z.value = (now * 977) % 91; r.setRenderTarget(this.rt[this.i]); r.render(this.s, this.oc); r.setRenderTarget(o); G.uReflOn.value = on; this.i = (this.i + 1) % VIEWS.length; this.ready++;
  }
}
