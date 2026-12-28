// Footpeg on asphalt: a short tail of sparks that jump, fall and are gone.
import { AdditiveBlending, BufferAttribute, BufferGeometry, LineBasicMaterial, LineSegments } from 'three';
const N = 48;
export class Sparks {
  private p = new Float32Array(N * 3); private v = new Float32Array(N * 3); private life = new Float32Array(N); private next = 0; private due = 0; private line = new Float32Array(N * 6); private geo = new BufferGeometry(); readonly root: LineSegments;
  constructor() { this.geo.setAttribute('position', new BufferAttribute(this.line, 3)); this.root = new LineSegments(this.geo, new LineBasicMaterial({ color: '#ffb35c', transparent: true, opacity: 0.9, blending: AdditiveBlending, depthWrite: false })); this.root.frustumCulled = false; this.root.visible = false; }
  /** `strength` 0..1; from a point on the road, thrown back along `vx vz` (the speed of the bike). */
  update(dt: number, strength: number, x: number, y: number, z: number, vx: number, vz: number) {
    this.due += strength * dt * 130; while (this.due > 1) { this.due--; const i = this.next = (this.next + 1) % N, r = () => Math.random() - 0.5, k = 0.45 + Math.random() * 0.35; this.p.set([x + r() * 0.05, y + 0.02, z + r() * 0.05], i * 3); this.v.set([vx * k + r() * 1.6, 0.5 + Math.random() * 1.7, vz * k + r() * 1.6], i * 3); this.life[i] = 0.18 + Math.random() * 0.3; }
    let any = false; for (let i = 0; i < N; i++) { const a = i * 3, b = i * 6; if (this.life[i] > 0) { any = true; this.life[i] -= dt; this.v[a + 1] -= 9.81 * dt; for (let j = 0; j < 3; j++) this.p[a + j] += this.v[a + j] * dt; if (this.p[a + 1] < y) { this.p[a + 1] = y; this.v[a + 1] *= -0.4; } for (let j = 0; j < 3; j++) { this.line[b + j] = this.p[a + j]; this.line[b + j + 3] = this.p[a + j] - this.v[a + j] * 0.012; } } else this.line.fill(0, b, b + 6); }
    this.root.visible = any; if (any) this.geo.attributes.position.needsUpdate = true;
  }
}
