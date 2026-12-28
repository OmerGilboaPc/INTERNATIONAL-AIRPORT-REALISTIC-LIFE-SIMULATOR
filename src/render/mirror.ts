// Planar reflection of the polished floors, with height stored in alpha so blur grows with distance from the floor.
import * as THREE from 'three';
import { G } from '../core/shading';
export class Mirror {
  rt: THREE.WebGLRenderTarget; cam = new THREE.PerspectiveCamera(); on = true; scale: number; private none = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
  constructor(scale = .5) { this.scale = scale; this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }); this.cam.layers.set(0); this.none.needsUpdate = true; }
  setSize(w: number, h: number) { this.rt.setSize(Math.max(4, Math.floor(w * this.scale)), Math.max(4, Math.floor(h * this.scale))); }
  private n = new THREE.Vector3(0, 1, 0); private pl = new THREE.Plane(); private q = new THREE.Vector4(); private c4 = new THREE.Vector4();
  render(r: THREE.WebGLRenderer, scene: THREE.Scene, cam: THREE.PerspectiveCamera, y: number) {
    const c = this.cam, p = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld); if (p.y - y < .15) { G.uReflOn.value = 0; return; }
    const M = new THREE.Matrix4().set(1, 0, 0, 0, 0, -1, 0, 2 * y, 0, 0, 1, 0, 0, 0, 0, 1); const dir = new THREE.Vector3(0, 0, -1).transformDirection(cam.matrixWorld), up = new THREE.Vector3(0, 1, 0).transformDirection(cam.matrixWorld); const pos = p.clone().applyMatrix4(M); dir.y *= -1; up.y *= -1;
    c.position.copy(pos); c.up.copy(up); c.lookAt(pos.clone().add(dir)); c.far = cam.far; c.near = cam.near; c.updateMatrixWorld(); c.projectionMatrix.copy(cam.projectionMatrix);
    // oblique near plane just below the floor, so walls that end on the floor are cut cleanly. The image comes out flipped left to right; the floor shader flips the lookup back.
    this.pl.setFromNormalAndCoplanarPoint(this.n, new THREE.Vector3(0, y - .02, 0)); this.pl.applyMatrix4(c.matrixWorldInverse); const e = c.projectionMatrix.elements; this.c4.set(this.pl.normal.x, this.pl.normal.y, this.pl.normal.z, this.pl.constant); this.q.set((Math.sign(this.c4.x) + e[8]) / e[0], (Math.sign(this.c4.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); this.c4.multiplyScalar(2 / this.c4.dot(this.q)); e[2] = this.c4.x; e[6] = this.c4.y; e[10] = this.c4.z + 1; e[14] = this.c4.w; c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    G.uReflOn.value = 0; G.uReflPass.value = 1; G.uReflY.value = y; G.uRefl.value = this.none; const o = r.getRenderTarget(); r.setRenderTarget(this.rt); r.setClearColor(0, 1); r.clear(); r.render(scene, c); r.setRenderTarget(o); G.uReflPass.value = 0; G.uReflOn.value = 1; G.uRefl.value = this.rt.texture;
  }
}
