/**
 * Test poses for the rider, by inverse kinematics, the way the game does it.
 * Every limb gets the direction of its bone and the axis of its hinge, so the twist is always defined.
 */
import * as T from 'three';

const v = (x, y, z) => new T.Vector3(x, y, z);
const rad = T.MathUtils.degToRad;
const rot = (x, y, z) => new T.Quaternion().setFromEuler(new T.Euler(rad(x), rad(y), rad(z), 'YXZ'));

export class Poser {
  constructor(root) {
    this.root = root; this.b = {}; this.rest = {}; this.p0 = {};
    root.updateMatrixWorld(true);
    root.traverse((o) => { if (o.isBone) { this.b[o.name] = o; this.rest[o.name] = o.getWorldQuaternion(new T.Quaternion()); this.p0[o.name] = o.getWorldPosition(v()); } });
    this.local = Object.fromEntries(Object.entries(this.b).map(([n, o]) => [n, [o.position.clone(), o.quaternion.clone()]]));
    this.palm = { l: v(.800, 1.3845, -.012), r: v(-.800, 1.3845, -.012) };
  }
  reset() { for (const [n, [p, q]] of Object.entries(this.local)) { this.b[n].position.copy(p); this.b[n].quaternion.copy(q); } }
  /** Turns a bone away from its rest direction by q, in the space of the rider (not of its parent). */
  set(name, q) {
    const o = this.b[name];
    const w = q.clone().multiply(this.rest[name]);
    o.parent.updateWorldMatrix(true, false);
    o.quaternion.copy(o.parent.getWorldQuaternion(new T.Quaternion()).invert().multiply(w));
    o.updateWorldMatrix(false, false);
  }
  pos(name) { this.b[name].updateWorldMatrix(true, false); return this.b[name].getWorldPosition(v()); }
  basis(d, h) { const y = d.clone().normalize(), x = h.clone().addScaledVector(y, -h.dot(y)).normalize(); return new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(x, y, x.clone().cross(y))); }
  aim(name, d, h, d0, h0) { this.set(name, this.basis(d, h).multiply(this.basis(d0, h0).invert())); }
  /** Two bones reach `end`; the joint between them points towards `pole`. */
  limb(a, c, e, end, pole, h0) {
    const A = this.pos(a), la = this.p0[a].distanceTo(this.p0[c]), lc = this.p0[c].distanceTo(this.p0[e]);
    const d = end.clone().sub(A), len = Math.min(d.length(), (la + lc) * .999); d.normalize();
    const k = (la * la + len * len - lc * lc) / (2 * la * len), s = Math.sqrt(Math.max(0, 1 - k * k));
    const side = pole.clone().addScaledVector(d, -pole.dot(d)).normalize();
    const mid = A.clone().addScaledVector(d, la * k).addScaledVector(side, la * s), stop = A.clone().addScaledVector(d, len);
    const u = mid.clone().sub(A), w = stop.clone().sub(mid), h = u.clone().cross(w);
    this.aim(a, u, h, this.p0[c].clone().sub(this.p0[a]), h0);
    this.aim(c, w, h, this.p0[e].clone().sub(this.p0[c]), h0);
    return 180 - T.MathUtils.radToDeg(Math.PI - u.angleTo(w));
  }
  hand(s, grip, pitch = 12, yaw = 0, pole = v(.75, -.55, -.35)) {
    const m = s === 'l' ? 1 : -1;
    const q = rot(pitch, 0, 0).premultiply(rot(0, yaw * m, 0)).multiply(rot(0, -90 * m, 0));
    const wrist = grip.clone().sub(this.palm[s].clone().sub(this.p0['hand_' + s]).applyQuaternion(q));
    const bend = this.limb('upper_arm_' + s, 'forearm_' + s, 'hand_' + s, wrist, v(pole.x * m, pole.y, pole.z), v(0, -m, 0));
    this.set('hand_' + s, q); return bend;
  }
  foot(s, ball, pitch = 0, out = 8, pole = v(.22, .3, 1), toe = 0) {
    const m = s === 'l' ? 1 : -1, q = rot(pitch, out * m, 0);
    const ankle = ball.clone().sub(this.p0['toe_' + s].clone().sub(this.p0['foot_' + s]).applyQuaternion(q));
    const bend = this.limb('thigh_' + s, 'shin_' + s, 'foot_' + s, ankle, v(pole.x * m, pole.y, pole.z), v(1, 0, 0));
    this.set('foot_' + s, q); this.set('toe_' + s, rot(pitch + toe, out * m, 0)); return bend;
  }
  body(hip, pitch, turn = 0, roll = 0, head = {}) {
    this.b.hips.parent.updateWorldMatrix(true, false);
    this.b.hips.position.copy(this.b.hips.parent.worldToLocal(hip.clone()));
    const [a, b, c] = pitch;
    this.set('hips', rot(a, turn * .15, roll * .2)); this.set('spine', rot(b, turn * .5, roll * .6)); this.set('chest', rot(c, turn, roll));
    this.set('neck', rot(c * .6 + (head.p ?? 0) * .4, (turn + (head.y ?? 0)) / 2, (roll + (head.r ?? 0)) / 2));
    this.set('head', rot(head.p ?? 0, head.y ?? 0, head.r ?? 0));
    for (const s of ['l', 'r']) this.set('shoulder_' + s, rot(c * .9, turn - (s === 'l' ? 1 : -1) * (head.reach ?? 8), roll));
  }
}

export const GRIP = { l: v(.36, 1.12, .92), r: v(-.36, 1.12, .92) };
export const PEG = { l: v(.17, .36, .42), r: v(-.17, .36, .42) };

/** The power cruiser. */
export const CGRIP = { l: v(.40, 1.05, .88), r: v(-.40, 1.05, .88) };
export const CPEG = { l: v(.25, .34, .80), r: v(-.25, .34, .80) };

/** Poses in the space of the bike. The lean of the whole bike is the caller's. */
export const POSES = {
  tpose: (p) => p.reset(),
  ride: (p) => { p.reset(); p.body(v(0, .93, .32), [4, 10, 15], 0, 0, { p: 4 }); const e = p.hand('l', GRIP.l), k = p.foot('l', PEG.l, 6); p.hand('r', GRIP.r); p.foot('r', PEG.r, 6); return { elbow: e, knee: k }; },
  cruise: (p) => { p.reset(); p.body(v(0, .84, .28), [2, 8, 13], 0, 0, { p: 2 }); const o = v(.75, -.6, -.3), kn = v(.18, .6, 1), e = p.hand('l', CGRIP.l, 14, 8, o), k = p.foot('l', CPEG.l, -8, 8, kn); p.hand('r', CGRIP.r, 14, 8, o); p.foot('r', CPEG.r, -8, 8, kn); return { elbow: e, knee: k }; },
  cruiselean: (p) => { p.reset(); p.body(v(.025, .84, .27), [3, 11, 17], 12, -6, { p: 4, y: 24, r: 24 }); const o = v(.75, -.6, -.3); p.hand('l', CGRIP.l.clone().add(v(0, 0, -.03)), 14, 8, o); p.hand('r', CGRIP.r.clone().add(v(0, 0, .03)), 14, 8, o); p.foot('l', CPEG.l, -8, 14, v(.45, .6, 1)); p.foot('r', CPEG.r, -8, 5, v(.1, .6, 1)); },
  /** Leaning to the left (roll of the bike is negative about Z), upper body turned into the bend, head level. */
  lean: (p) => { p.reset(); p.body(v(.03, .93, .30), [6, 14, 20], 14, -7, { p: 6, y: 26, r: 24 }); p.hand('l', GRIP.l.clone().add(v(0, 0, -.03))); p.hand('r', GRIP.r.clone().add(v(0, 0, .03))); p.foot('l', PEG.l, 6, 14, v(.5, .3, 1)); p.foot('r', PEG.r, 6, 4); },
  stand: (p) => { p.reset(); p.body(v(0, 1.20, .20), [22, 30, 36], 0, 0, { p: 8 }); p.hand('l', GRIP.l, 25); p.hand('r', GRIP.r, 25); p.foot('l', PEG.l, 4); p.foot('r', PEG.r, 4); },
  walk: (p) => {
    p.reset(); p.body(v(0, .945, 0), [2, 4, 5], 6, 0, { p: 0, reach: 0 });
    p.foot('l', v(.10, .042, .40), -14, 6); p.foot('r', v(-.10, .05, -.24), 32, 6, v(.1, .3, 1), -26);
    for (const [s, m, z] of [['l', 1, -.16], ['r', -1, .24]]) {
      const a = p.pos('upper_arm_' + s);
      p.limb('upper_arm_' + s, 'forearm_' + s, 'hand_' + s, a.clone().add(v(.085 * m, -.49, z)), v(.3 * m, 0, -1), v(0, -m, 0));
      p.b['hand_' + s].quaternion.copy(p.local['hand_' + s][1]);
    }
  },
};
