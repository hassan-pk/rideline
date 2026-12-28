// After a fall nobody rides any more: bike and rider become loose bodies in a Rapier world, with the speed they had.
// The rider is eleven capsules on joints; elbows and knees bend only the way they can. The world is made for one fall and thrown away.
import RAPIER from '@dimforge/rapier3d-compat';
import { Object3D, Quaternion, Vector3 } from 'three';
import type { Ground, GroundHit } from '../world/ground.ts';
import type { Obstacle } from '../world/obstacles.ts';
import type { Rider } from '../game/rider.ts';
import { G, type Moto } from './moto.ts';

let ready: Promise<void> | null = null;
export const loadFall = () => ready ??= RAPIER.init();
const LIMBS: [string, string, number, number][] = [ // bone, to which bone it reaches, radius, kg
  ['hips', 'spine', 0.15, 16], ['chest', 'neck', 0.16, 24], ['head', '', 0.14, 6], ['upper_arm_l', 'forearm_l', 0.055, 2.6], ['upper_arm_r', 'forearm_r', 0.055, 2.6], ['forearm_l', 'hand_l', 0.045, 2], ['forearm_r', 'hand_r', 0.045, 2],
  ['thigh_l', 'shin_l', 0.08, 8], ['thigh_r', 'shin_r', 0.08, 8], ['shin_l', 'foot_l', 0.06, 5], ['shin_r', 'foot_r', 0.06, 5]];
const JOINT: Record<string, string> = { chest: 'hips', head: 'chest', upper_arm_l: 'chest', upper_arm_r: 'chest', forearm_l: 'upper_arm_l', forearm_r: 'upper_arm_r', thigh_l: 'hips', thigh_r: 'hips', shin_l: 'thigh_l', shin_r: 'thigh_r' };
const SIZE = 150, CELL = 2;

export class Fall {
  time = 0; /** Of the bike, m/s: for the sound of sliding. */ sliding = 0; /** Strongest blow since the last look. */ blow = 0;
  private world: RAPIER.World; private bike: RAPIER.RigidBody; private parts: { bone: Object3D; body: RAPIER.RigidBody; q0: Quaternion; off: Vector3 }[] = []; private view: Object3D; private rider: Rider; private bikeOff = new Vector3(); private bikeQ = new Quaternion(); private left = 0; private was = new Vector3();
  constructor(m: Moto, view: Object3D, inner: Object3D, rider: Rider, ground: Ground, obstacles: readonly Obstacle[]) {
    const w = this.world = new RAPIER.World({ x: 0, y: -G, z: 0 }); w.timestep = 1 / 60; this.view = view; this.rider = rider;
    const n = SIZE / CELL + 1, pts = new Float32Array(n * n * 3), idx = new Uint32Array((n - 1) * (n - 1) * 6), h: GroundHit = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' }, ox = m.x - SIZE / 2 + Math.sin(m.course) * 40, oz = m.z - SIZE / 2 + Math.cos(m.course) * 40;
    for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = ox + i * CELL, z = oz + j * CELL; pts[k++] = x; pts[k++] = ground.sample(x, z, h).y; pts[k++] = z; }
    for (let j = 0, k = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const p = j * n + i; idx[k++] = p; idx[k++] = p + n; idx[k++] = p + 1; idx[k++] = p + 1; idx[k++] = p + n; idx[k++] = p + n + 1; }
    w.createCollider(RAPIER.ColliderDesc.trimesh(pts, idx).setFriction(0.75));
    for (const o of obstacles) if (Math.abs(o.x - m.x) < SIZE / 2 && Math.abs(o.z - m.z) < SIZE / 2) { const y = new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), o.yaw ?? 0), d = o.kind === 'box' ? RAPIER.ColliderDesc.cuboid(o.hx!, o.hy!, o.hz!) : RAPIER.ColliderDesc.capsule(Math.max(0.01, o.h! / 2 - o.r!), o.r!); w.createCollider(d.setTranslation(o.x, o.kind === 'box' ? o.y : o.y + o.h! / 2, o.z).setRotation(y).setFriction(0.5)); }
    // What they had when he let go. A bike that hits something stops; the rider does not.
    const v = new Vector3(Math.sin(m.course), 0, Math.cos(m.course)).multiplyScalar(m.speed).setY(m.vy), bv = v.clone(), rv = v.clone(); if (m.crashed === 'hit') { bv.multiplyScalar(-0.12).setY(1.6); rv.multiplyScalar(0.72).setY(2 + Math.min(3, Math.abs(m.speed) * 0.12)); } else rv.setY(rv.y + 0.6);
    const q = inner.getWorldQuaternion(new Quaternion()), cg = inner.localToWorld(new Vector3(0, 0.5, m.spec.cgX)); this.bikeOff.set(0, -0.5, -m.spec.cgX); this.bikeQ.copy(q);
    const b = this.bike = w.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(cg.x, cg.y, cg.z).setRotation(q).setLinvel(bv.x, bv.y, bv.z).setAngularDamping(0.5).setCcdEnabled(true)), box = (x: number, y: number, z: number, px: number, py: number, pz: number, kg: number) => w.createCollider(RAPIER.ColliderDesc.cuboid(x, y, z).setTranslation(px, py - 0.5, pz - m.spec.cgX).setMass(kg).setFriction(0.42).setRestitution(0.12), b);
    box(0.17, 0.24, 0.42, 0, 0.55, 0.76, 130); box(0.12, 0.1, 0.55, 0, 0.88, 0.55, 40); box(0.41, 0.05, 0.05, 0, 1.12, 0.95, 8); const side = new Quaternion().setFromAxisAngle(new Vector3(0, 0, 1), Math.PI / 2); for (const z of [0, m.spec.wheelbase]) w.createCollider(RAPIER.ColliderDesc.cylinder(0.055, m.spec.wheelR).setTranslation(0, m.spec.wheelR - 0.5, z - m.spec.cgX).setRotation(side).setMass(16).setFriction(0.8).setRestitution(0.2), b);
    const fwd = new Vector3(0, 0, 1).applyQuaternion(q), spin = fwd.clone().multiplyScalar(-Math.sign(m.lean || 0.5) * (m.crashed === 'hit' ? 1.5 : 2.2)); if (m.crashed === 'hit') spin.addScaledVector(new Vector3(1, 0, 0).applyQuaternion(q), 2.5); b.setAngvel(spin, true);
    const bodies = new Map<string, RAPIER.RigidBody>(), at = (n: string) => rider.bones.get(n)!.getWorldPosition(new Vector3()); let k = 0;
    for (const [name, end, r, kg] of LIMBS) {
      const bone = rider.bones.get(name)!, from = at(name), to = end ? at(end) : from.clone().add(new Vector3(0, 0.2, 0).applyQuaternion(bone.getWorldQuaternion(new Quaternion()))), mid = from.clone().add(to).multiplyScalar(0.5), dir = to.clone().sub(from), long = dir.length();
      // Every body starts untilted; its shape is tilted instead. So one hinge axis is the same for both sides of a joint.
      const body = w.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(mid.x, mid.y, mid.z).setLinvel(rv.x, rv.y + (k++ % 3) * 0.1, rv.z).setAngularDamping(1.8).setLinearDamping(0.05).setCcdEnabled(true)); w.createCollider(RAPIER.ColliderDesc.capsule(Math.max(0.01, long / 2 - r * 0.4), r).setRotation(new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), dir.normalize())).setMass(kg).setFriction(0.6).setRestitution(0.05).setCollisionGroups(0x00020001), body);
      bodies.set(name, body); this.parts.push({ bone, body, q0: bone.getWorldQuaternion(new Quaternion()), off: from.sub(mid) });
    }
    for (const [name, on] of Object.entries(JOINT)) {
      const A = bodies.get(on)!, B = bodies.get(name)!, p = at(name), a = A.translation(), c = B.translation(), l1 = { x: p.x - a.x, y: p.y - a.y, z: p.z - a.z }, l2 = { x: p.x - c.x, y: p.y - c.y, z: p.z - c.z };
      if (/forearm|shin/.test(name)) {
        const d1 = p.clone().sub(at(on)).normalize(), d2 = at(name.startsWith('f') ? name.replace('forearm', 'hand') : name.replace('shin', 'foot')).sub(p).normalize(), axis = d1.clone().cross(d2), now = Math.acos(Math.max(-1, Math.min(1, d1.dot(d2)))); if (axis.lengthSq() < 1e-4) axis.set(1, 0, 0); axis.normalize();
        const j = w.createImpulseJoint(RAPIER.JointData.revolute(l1, l2, axis), A, B, true) as RAPIER.RevoluteImpulseJoint; j.setLimits(-now + 0.05, 2.45 - now);
      } else w.createImpulseJoint(RAPIER.JointData.spherical(l1, l2), A, B, true);
    }
    this.was.copy(bv);
  }
  /** True once everything lies still, or after a while. */
  update(dt: number): boolean {
    this.time += dt; this.left += Math.min(dt, 0.1); while (this.left >= 1 / 60) { this.left -= 1 / 60; this.world.step(); const v = this.bike.linvel(), d = Math.hypot(v.x - this.was.x, v.y - this.was.y, v.z - this.was.z); this.blow = Math.max(this.blow, d); this.was.set(v.x, v.y, v.z); }
    const t = this.bike.translation(), r = this.bike.rotation(), q = new Quaternion(r.x, r.y, r.z, r.w); this.view.position.copy(this.bikeOff).applyQuaternion(q).add(t as Vector3); this.view.quaternion.copy(q);
    for (const p of this.parts) { const pt = p.body.translation(), pr = p.body.rotation(), k = new Quaternion(pr.x, pr.y, pr.z, pr.w), world = k.clone().multiply(p.q0), parent = p.bone.parent!; parent.updateWorldMatrix(true, false); if (p.bone.name === 'hips') { const o = p.off.clone().applyQuaternion(k).add(pt as Vector3); p.bone.position.copy(parent.worldToLocal(o)); } p.bone.quaternion.copy(parent.getWorldQuaternion(new Quaternion()).invert().multiply(world)); p.bone.updateWorldMatrix(false, true); }
    const v = this.bike.linvel(), h = this.parts[0].body.linvel(); this.sliding = Math.hypot(v.x, v.z); return this.time > 7 || this.time > 2.4 && this.sliding + Math.hypot(h.x, h.y, h.z) < 0.5;
  }
  /** Where the rider lies, for the camera. */
  get hips() { return this.parts[0].body.translation(); }
  get place() { return this.bike.translation(); }
  end() { this.world.free(); }
}
