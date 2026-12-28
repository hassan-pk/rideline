// Puts the rider on the bike, every picture anew: hips on the saddle, hands on the grips, boots on the pegs, eyes where he wants to go.
// Two-bone inverse kinematics for arms and legs; the back is bent by a few angles. All targets are points of the bike, so nothing can drift off.
import { Bone, Matrix4, Object3D, Quaternion, Vector3 } from 'three';

const NAMES = ['hips', 'spine', 'chest', 'neck', 'head', 'shoulder', 'upper_arm', 'forearm', 'hand', 'fingers', 'thigh', 'shin', 'foot', 'toe'] as const;
const V = () => new Vector3(), Q = () => new Quaternion();
const a = V(), b = V(), c = V(), d = V(), e = V(), n = V(), pole = V(), m1 = new Matrix4(), m2 = new Matrix4(), q1 = Q(), q2 = Q(), q3 = Q();
/** A turn that has `y` as its second axis and `x` as near as possible to its first. */
function frame(out: Matrix4, y: Vector3, x: Vector3) { b.copy(y).normalize(); a.copy(x).addScaledVector(b, -x.dot(b)).normalize(); c.crossVectors(a, b); return out.makeBasis(a, b, c); }

interface Rest { q: Quaternion; /** From the rest frame (bone, hinge) to the bone's own turn. */ fix: Quaternion; length: number }
export interface Pose { /** To the left, rad. */ lean: number; /** -1..1: hard braking to full throttle. */ surge: number; steer: number; /** Bend ahead, for the head: rad to the left. */ look: number; /** 0..1 */ stand: number; /** Left boot on the ground: 0..1. */ footDown: number; /** From the bike: how he sits. */ back: number; knees: number; elbows: number; speed: number; time: number; /** Leave the head out: the camera is inside. */ headless: boolean }
export interface Seat { seat: Object3D; gripL: Object3D; gripR: Object3D; pegL: Object3D; pegR: Object3D; /** Height of the road under the left boot, world. */ ground: number }

export class Rider {
  readonly root: Object3D; readonly bones = new Map<string, Bone>(); private rest = new Map<string, Rest>(); private hipQ = Q(); private smooth = { lean: 0, surge: 0, look: 0, foot: 1, stand: 0 };
  constructor(root: Object3D) {
    this.root = root; root.updateWorldMatrix(true, true); const want = new Set<string>(); for (const k of NAMES) if (['hips', 'spine', 'chest', 'neck', 'head'].includes(k)) want.add(k); else { want.add(k + '_l'); want.add(k + '_r'); }
    root.traverse(o => { if (want.has(o.name)) this.bones.set(o.name, o as Bone); if ((o as unknown as { isSkinnedMesh?: boolean }).isSkinnedMesh) o.frustumCulled = false; });
    for (const w of want) if (!this.bones.has(w) && !/fingers|toe/.test(w)) throw new Error('rider without ' + w);
    // In the rest pose (arms out, palms down) the elbow is a hinge about the up axis, the knee about the cross axis; a hand is known by its thumb, which points forward.
    const next: Record<string, string> = { upper_arm_l: 'forearm_l', upper_arm_r: 'forearm_r', forearm_l: 'hand_l', forearm_r: 'hand_r', thigh_l: 'shin_l', thigh_r: 'shin_r', shin_l: 'foot_l', shin_r: 'foot_r' };
    for (const [name, o] of this.bones) {
      const q = o.getWorldQuaternion(Q()), side = name.endsWith('_l') ? 1 : -1, dir = new Vector3(0, 1, 0).applyQuaternion(q), hinge = /arm/.test(name) ? new Vector3(0, -side, 0) : /hand/.test(name) ? new Vector3(0, 0, 1) : new Vector3(1, 0, 0);
      const to = next[name] && this.bones.get(next[name]), length = to ? o.getWorldPosition(V()).distanceTo(to.getWorldPosition(V())) : 0;
      frame(m1, dir, hinge); q1.setFromRotationMatrix(m1); this.rest.set(name, { q, fix: q1.clone().invert().multiply(q), length });
    }
    this.hipQ.copy(this.rest.get('hips')!.q);
  }
  private bone(n: string) { return this.bones.get(n)!; }
  private world(o: Object3D, q: Quaternion) { o.parent!.getWorldQuaternion(q3); o.quaternion.copy(q3.invert().multiply(q)); o.updateWorldMatrix(false, false); }
  /** Points a bone along `dir`, its hinge along `hinge`. */
  private aim(name: string, dir: Vector3, hinge: Vector3) { frame(m2, dir, hinge); q2.setFromRotationMatrix(m2).multiply(this.rest.get(name)!.fix); this.world(this.bone(name), q2); }
  /** `turn` in the bike's own axes, on top of how the bone stands on a straight back. */
  private bend(name: string, bike: Quaternion, x: number, y: number, z: number) { q1.setFromAxisAngle(n.set(0, 1, 0), y); q2.setFromAxisAngle(n.set(0, 0, 1), z); q1.multiply(q2); q2.setFromAxisAngle(n.set(1, 0, 0), x); q1.multiply(q2); q2.copy(bike).multiply(q1).multiply(this.rest.get(name)!.q); this.world(this.bone(name), q2); }
  /** Two bones from `first` to `target`, the joint towards `to`. */
  private limb(first: string, second: string, target: Vector3, to: Vector3) {
    const from = this.bone(first).getWorldPosition(d), l1 = this.rest.get(first)!.length, l2 = this.rest.get(second)!.length; e.copy(target).sub(from); const far = Math.min(e.length(), (l1 + l2) * 0.999); e.normalize();
    const along = (l1 * l1 - l2 * l2 + far * far) / (2 * far), out = Math.sqrt(Math.max(0, l1 * l1 - along * along)); pole.copy(to).addScaledVector(e, -to.dot(e)).normalize();
    const joint = V().copy(from).addScaledVector(e, along).addScaledVector(pole, out), end = V().copy(from).addScaledVector(e, far), hinge = V().crossVectors(e, pole).normalize();
    // Arms and legs fold the other way round: the hinge of the rest pose says which.
    this.aim(first, V().copy(joint).sub(from), hinge); this.aim(second, V().copy(end).sub(joint), hinge);
  }

  update(bike: Object3D, seat: Seat, p: Pose, dt: number) {
    const s = this.smooth, k = (r: number) => 1 - Math.exp(-dt * r); s.lean += (p.lean - s.lean) * k(9); s.surge += (p.surge - s.surge) * k(6); s.look += (p.look - s.look) * k(5); s.foot += (p.footDown - s.foot) * k(7); s.stand += (p.stand - s.stand) * k(7);
    const q = bike.getWorldQuaternion(Q()), up = V().set(0, 1, 0).applyQuaternion(q), fwd = V().set(0, 0, 1).applyQuaternion(q), left = V().set(1, 0, 0).applyQuaternion(q), wind = Math.min(1, p.speed / 45);
    // The body goes a little further into the bend than the bike when it is fast, and stays more upright when it is slow.
    const into = s.lean * (0.06 + 0.16 * wind), breathe = Math.sin(p.time * 1.7) * 0.006, fold = p.back + 0.16 * wind + s.surge * 0.07 + (s.surge < 0 ? s.surge * 0.1 : 0) + s.stand * 0.35;
    // Hips.
    const hips = this.bone('hips'), at = seat.seat.getWorldPosition(V()).addScaledVector(left, into * 0.28).addScaledVector(up, 0.095 + s.stand * 0.2).addScaledVector(fwd, -0.02 + (s.surge < 0 ? 0.02 : -0.02) * Math.abs(s.surge) + s.stand * 0.1);
    this.bend('hips', q, fold * 0.45, s.look * 0.08, -into * 0.5); hips.parent!.worldToLocal(at); hips.position.copy(at); hips.updateWorldMatrix(false, true);
    this.bend('spine', q, fold * 0.8, s.look * 0.12, -into * 0.8); this.bend('chest', q, fold * 1.05 + breathe, s.look * 0.2, -into); this.bone('chest').updateWorldMatrix(false, true);
    // The head stays nearer to level than everything else, and looks through the bend.
    const level = s.lean * 0.52; this.bend('neck', q, fold * 0.55, s.look * 0.45, level * 0.45); this.bend('head', q, 0.02 - s.surge * 0.03, s.look * 0.85, level); this.bone('head').scale.setScalar(p.headless ? 0.001 : 1); this.bone('head').updateWorldMatrix(false, true);
    for (const l of [1, -1]) {
      const x = l === 1 ? '_l' : '_r', side = V().copy(left).multiplyScalar(l);
      // Arms.
      const grip = l === 1 ? seat.gripL : seat.gripR, palm = grip.getWorldPosition(V()), bar = V().set(1, 0, 0).applyQuaternion(grip.getWorldQuaternion(q1)).normalize(), hand = V().copy(fwd).addScaledVector(up, -0.3).addScaledVector(bar, -0.12); hand.addScaledVector(bar, -hand.dot(bar) * 0.8).normalize();
      const wrist = V().copy(palm).addScaledVector(hand, -0.085).addScaledVector(up, 0.022); this.limb('upper_arm' + x, 'forearm' + x, wrist, V().copy(side).multiplyScalar(p.elbows).addScaledVector(up, -0.7).addScaledVector(fwd, -0.3)); this.aim('hand' + x, hand, V().copy(bar).negate());
      // Legs.
      const peg = (l === 1 ? seat.pegL : seat.pegR).getWorldPosition(V()), down = l === 1 ? s.foot : 0, sole = V().copy(fwd).addScaledVector(up, -0.1).addScaledVector(side, 0.12);
      if (down > 0.001) { const g = V().copy(peg).addScaledVector(side, 0.17).addScaledVector(fwd, -0.02); g.y = seat.ground + 0.03; peg.y += Math.sin(down * Math.PI) * 0.08; peg.lerp(g, down); }
      const ankle = V().copy(peg).addScaledVector(fwd, -0.115).addScaledVector(up, 0.105); this.limb('thigh' + x, 'shin' + x, ankle, V().copy(fwd).addScaledVector(side, p.knees + s.stand * 0.1).addScaledVector(up, 0.8)); this.aim('foot' + x, sole, V().copy(left));
    }
  }
}
