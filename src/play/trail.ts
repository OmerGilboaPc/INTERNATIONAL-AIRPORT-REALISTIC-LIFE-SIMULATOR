// Guidance: a line of soft chevrons on the floor from the player to a chosen place, recomputed as they walk.
import * as THREE from 'three';
import { Nav, P3 } from '../sim/nav';
import { enhance } from '../core/shading';

export class Trail {
  mesh: THREE.InstancedMesh; to: P3 | null = null; name = ''; dist = 0; next: P3 | null = null; private pts: P3[] = []; private age = 9; staff = false; private t = 0;
  constructor(private nav: Nav) {
    const s = new THREE.Shape(); s.moveTo(-.17, -.11); s.lineTo(0, .06); s.lineTo(.17, -.11); s.lineTo(.17, -.02); s.lineTo(0, .15); s.lineTo(-.17, -.02); const g = new THREE.ShapeGeometry(s).rotateX(-Math.PI / 2).rotateY(Math.PI); const m = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffc72c').multiplyScalar(1.5), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -8, polygonOffsetUnits: -60 }); enhance(m, { key: 'e' });
    this.mesh = new THREE.InstancedMesh(g, m, 90); this.mesh.frustumCulled = false; this.mesh.count = 0; this.mesh.layers.set(1); this.mesh.renderOrder = 3;
  }
  set(to: P3 | null, name = '') { if (to && this.to && Math.hypot(to[0] - this.to[0], to[2] - this.to[2]) < .05 && to[1] === this.to[1]) { this.name = name; return; } this.to = to; this.name = name; this.age = 9; if (!to) { this.pts = []; this.mesh.count = 0; this.dist = 0; } }
  update(dt: number, p: THREE.Vector3, show: boolean) {
    this.t += dt; this.age += dt; if (!this.to) return; if (this.age > 1.4) { this.age = 0; const l = this.nav.route([p.x, p.y, p.z], this.to, this.staff, 1); this.pts = l ? l.flatMap(q => q.pts) : [[p.x, p.y, p.z], this.to]; if (l) this.pts.unshift([p.x, p.y, p.z]); let d = 0; for (let i = 1; i < this.pts.length; i++) d += Math.hypot(this.pts[i][0] - this.pts[i - 1][0], this.pts[i][2] - this.pts[i - 1][2]); this.dist = d; }
    let n = 0; const step = .85, off = (this.t * .9) % step; let acc = -off - .3; this.next = this.pts[1] || this.to; if (show) for (let i = 1; i < this.pts.length && n < 34; i++) { const a = this.pts[i - 1], b = this.pts[i], L = Math.hypot(b[0] - a[0], b[2] - a[2]); if (L < .01) continue; const yaw = Math.atan2(b[0] - a[0], b[2] - a[2]); let s = step - acc; if (acc < 0) s = -acc; for (; s < L && n < 34; s += step) { const u = s / L; const f = Math.min(1, (s + (i > 1 ? 9 : 0)) / 1.6) * Math.min(1, (34 - n) / 9); M.makeRotationY(yaw); M.scale(V.setScalar(Math.max(.01, f))); M.setPosition(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + .022, a[2] + (b[2] - a[2]) * u); this.mesh.setMatrixAt(n, M); n++; } acc = L - (s - step); }
    this.mesh.count = n; if (n) { this.mesh.instanceMatrix.needsUpdate = true; }
  }
}
const M = new THREE.Matrix4(), V = new THREE.Vector3();
