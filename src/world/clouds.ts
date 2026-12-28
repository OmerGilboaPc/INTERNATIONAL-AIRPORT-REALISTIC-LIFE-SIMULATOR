// Cloud deck seen from cruise altitude: a stack of alpha layers that reads as volume when looking down across it.
import * as THREE from 'three';
import { G } from '../core/shading';
import { Pose } from '../sim/tracks';
import { noiseTexture } from './sky';

export class CloudSea {
  mesh: THREE.InstancedMesh; private u = { uOff: { value: new THREE.Vector2() }, uNoise: { value: null as THREE.Texture | null }, uEye: { value: new THREE.Vector3() }, uSunD: { value: new THREE.Vector3(0, 1, 0) }, uSunC: { value: new THREE.Color(1, 1, 1) }, uAmb: { value: new THREE.Color(.5, .6, .8) }, uHor: { value: new THREE.Color(.7, .8, .9) } };
  constructor() {
    const N = 14, R = 8600, g = new THREE.CircleGeometry(R, 48).rotateX(-Math.PI / 2); this.u.uNoise.value = noiseTexture(); const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: this.u,
      vertexShader: 'varying vec3 vP; varying float vL; void main(){ vL = instanceMatrix[3].y; vec4 w = modelMatrix * vec4(position + vec3(0., vL, 0.), 1.); vP = w.xyz; vL /= 380.; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: `varying vec3 vP; varying float vL; uniform vec2 uOff; uniform sampler2D uNoise; uniform vec3 uEye, uSunD, uSunC, uAmb, uHor;
float N(vec2 p){ return texture2D(uNoise, p).r; } float D(vec2 p){ float a = N(p * .000052) * .55 + N(p * .000171 + .3) * .28 + N(p * .00062 + .7) * .12 + N(p * .0023) * .05; return smoothstep(.36, .74, a); }
void main(){ vec2 q = vP.xz + uOff; float d = D(q), h = d - vL * .92; float dist = length(vP - uEye); float w = .035 + dist * .000006; float a = smoothstep(0., w * 2.2, h); if (a < .01) discard; float s = D(q + uSunD.xz * 260.) - vL * .92 - uSunD.y * .3; float lit = clamp(1. - max(0., s) * 2.1, .12, 1.) * clamp(.35 + vL * .9, 0., 1.); vec3 v = normalize(vP - uEye); float silver = pow(max(0., dot(v, uSunD)), 6.) * .7; vec3 c = uAmb * (.42 + .58 * vL) + uSunC * (lit * (.30 + .30 * max(0., uSunD.y)) + silver * lit * .25); float f = 1. - exp(-dist * dist * 3.2e-8); c = mix(c, uHor, f); a *= .72 * (1. - smoothstep(7600., 8500., dist)); gl_FragColor = vec4(c, a); }` });
    this.mesh = new THREE.InstancedMesh(g, m, N); const M = new THREE.Matrix4(); for (let i = 0; i < N; i++) this.mesh.setMatrixAt(i, M.makeTranslation(0, 380 * i / (N - 1), 0)); this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.renderOrder = -2; this.mesh.position.y = 1500;
  }
  travel(dt: number, p: Pose) { this.u.uOff.value.x += Math.sin(p.yaw) * p.v * dt; this.u.uOff.value.y += Math.cos(p.yaw) * p.v * dt; }
  light(eye: THREE.Vector3, sunDir: THREE.Vector3, sun: THREE.Color, amb: THREE.Color, hor: THREE.Color) { this.mesh.position.x = eye.x; this.mesh.position.z = eye.z; this.u.uEye.value.copy(eye); this.u.uSunD.value.copy(sunDir); this.u.uSunC.value.copy(sun); this.u.uAmb.value.copy(amb); this.u.uHor.value.copy(hor); void G; }
}
