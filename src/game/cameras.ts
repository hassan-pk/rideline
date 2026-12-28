// Two ways to see the ride. Behind the bike: a camera on a soft arm that swings wide in bends and drops back under throttle.
// Through the visor: the rider's eyes; the head keeps nearer to level than the bike, as a rider's does, so that the horizon tilts but does not sicken.
import { MathUtils, Object3D, PerspectiveCamera, Quaternion, Vector3 } from 'three';
import type { Moto } from '../physics/moto.ts';
import type { Ground, GroundHit } from '../world/ground.ts';
const UP = new Vector3(0, 1, 0), to = new Vector3(), at = new Vector3(), fwd = new Vector3(), q = new Quaternion(), hit: GroundHit = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' };
const damp = MathUtils.damp;
export class Cameras {
  first = false; /** Metres behind, and above: the player may change both. */ distance = 4.3; height = 1.62; private yaw = 0; private back = 4.3; private lift = 0; private roll = 0; private side = 0; private fresh = true; private look = 0; private pitch = 0; private lastY = 0;
  readonly camera: PerspectiveCamera; private ground: Ground;
  constructor(camera: PerspectiveCamera, ground: Ground) { this.camera = camera; this.ground = ground; }
  reset() { this.fresh = true; }
  /** `x y z`: the bike, already smooth between two steps. `eye`: the point in the frame. */
  update(m: Moto, x: number, y: number, z: number, eye: Object3D, head: Object3D, dt: number, time: number) {
    const c = this.camera, v = Math.abs(m.speed), fast = Math.min(1, v / 45), portrait = c.aspect < 1, ahead = Math.atan(m.bend * Math.min(26, 5 + v * 0.9)) * 1.1;
    if (this.fresh) { this.yaw = m.course; this.back = this.distance; this.roll = this.side = 0; this.lastY = y; this.look = 0; this.pitch = m.pitch; }
    if (this.first) {
      eye.getWorldPosition(at); head.getWorldPosition(to); this.look = damp(this.look, MathUtils.clamp(ahead * 0.55, -0.6, 0.6), 5, dt); this.pitch = damp(this.pitch, m.pitch, 7, dt); this.roll = damp(this.roll, m.lean * 0.62, 12, dt);
      c.position.copy(at); // Engine through the seat, wind at the helmet, and metal that rattles over the asphalt.
      const buzz = m.engineOn ? 0.0004 + 0.0011 * (m.rpm / m.spec.redline) ** 2 : 0, wind = 0.0028 * Math.min(1.6, (v / 33) ** 2), rattle = m.touch * 0.0022;
      c.position.y += Math.sin(time * 47) * buzz + (Math.sin(time * 17.3) * 0.5 + Math.sin(time * 29.9 + 2) * 0.3 + Math.sin(time * 41 + 1) * 0.2) * wind + Math.sin(time * 118) * rattle; c.position.x += Math.sin(time * 61) * buzz * 0.6 + (Math.sin(time * 13.7 + 4) * 0.6 + Math.sin(time * 33.1) * 0.4) * wind;
      const h = m.heading + this.look, p = this.pitch - 0.075; fwd.set(Math.sin(h) * Math.cos(p), Math.sin(p), Math.cos(h) * Math.cos(p)); to.copy(c.position).add(fwd); c.up.copy(UP).applyQuaternion(q.setFromAxisAngle(fwd, this.roll)); c.lookAt(to); this.lens(portrait ? 84 : 70 + fast * 8, dt); c.near = 0.06; this.fresh = false; return;
    }
    // It follows the course, not the nose: in a slide one sees the bike go sideways.
    let turn = MathUtils.euclideanModulo(m.course - this.yaw + Math.PI, 2 * Math.PI) - Math.PI; this.yaw += turn * (1 - Math.exp(-dt * (2.6 + fast * 3.4)));
    this.back = damp(this.back, this.distance * (portrait ? 1.25 : 1) + fast * 1.1 + MathUtils.clamp(m.accel, -9, 9) * 0.055, 3.2, dt); this.roll = damp(this.roll, m.lean * 0.16, 4, dt); this.side = damp(this.side, m.lean * 0.55, 3, dt); this.lastY = damp(this.lastY, y, 9, dt); this.look = damp(this.look, ahead * 0.3, 3, dt);
    const sin = Math.sin(this.yaw), cos = Math.cos(this.yaw); at.set(x - sin * this.back + cos * this.side * -0.5, this.lastY + this.height - fast * 0.18, z - cos * this.back - sin * this.side * -0.5);
    // Never into the hill behind, never below the road.
    this.ground.sample(at.x, at.z, hit); let low = hit.y + 0.7; this.ground.sample((at.x + x) / 2, (at.z + z) / 2, hit); low = Math.max(low, 2 * (hit.y + 0.35) - (y + 1)); this.lift = low > at.y ? damp(this.lift, low - at.y, 14, dt) : damp(this.lift, 0, 3, dt); at.y = Math.max(at.y + this.lift, hit.y + 0.4);
    c.position.copy(at); const h = this.yaw + this.look; to.set(x + Math.sin(h) * 2.4, this.lastY + 0.98, z + Math.cos(h) * 2.4); fwd.copy(to).sub(at).normalize(); c.up.copy(UP).applyQuaternion(q.setFromAxisAngle(fwd, this.roll)); c.lookAt(to); this.lens(portrait ? 70 : 52 + fast * 14, dt); c.near = 0.2; this.fresh = false;
  }
  private lens(fov: number, dt: number) { const c = this.camera; c.fov = this.fresh ? fov : damp(c.fov, fov, 3, dt); c.updateProjectionMatrix(); }
}
