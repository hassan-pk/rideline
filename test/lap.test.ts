// An automatic rider on the real test road: does the chopper get round, and how?
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createGround } from '../src/world/ground.ts';
import { createObstacles } from '../src/world/obstacles.ts';
import { road } from '../src/world/road.ts';
import { Collide } from '../src/physics/collide.ts';
import { ADVENTURE, CHOPPER, CRUISER, type BikeSpec } from '../src/physics/bikes.ts';
import { Moto, NO_HANDS, STEP, G } from '../src/physics/moto.ts';
const ground = createGround(), obstacles = createObstacles(ground);
/** Looks ahead, brakes for the tightest bend it sees, steers at a point on its lane. `brave`: share of the lean it uses. */
export function lap(spec: BikeSpec, brave: number, metres = road.length) {
  const m = new Moto(spec, ground), c = new Collide(obstacles), s0 = road.start; m.place(s0.x, s0.z, s0.heading); let done = 0, last = road.nearest(m.x, m.z).s, time = 0, lean = 0, off = 0, top = 0, press = 0, air = 0, graze = 0; const lane = road.nearest(m.x, m.z).offset;
  while (done < metres && time < 420 && !m.crashed) {
    const n = road.nearest(m.x, m.z); let d = n.s - last; if (d < -road.length / 2) d += road.length; if (d > road.length / 2) d -= road.length; done += d; last = n.s; off = Math.max(off, Math.abs(n.offset - lane));
    let safe = 40; for (let a = 0; a < 110; a += 4) { const k = Math.abs(road.at((n.s + a) % road.length).curvature), v = Math.sqrt(Math.tan(spec.maxLean * brave) * G / Math.max(k, 1e-4)); safe = Math.min(safe, Math.sqrt(v * v + 2 * 4.5 * Math.max(0, a - 4))); }
    const look = 4 + m.speed * 0.55, p = road.at((n.s + look) % road.length), tx = p.x + Math.cos(p.heading) * lane, tz = p.z - Math.sin(p.heading) * lane, ang = Math.atan2(tx - m.x, tz - m.z) - m.course, e = Math.atan2(Math.sin(ang), Math.cos(ang)), dist = Math.hypot(tx - m.x, tz - m.z), want = 2 * Math.sin(e) / dist, most = Math.min(Math.tan(spec.lock) / spec.wheelbase, Math.tan(spec.maxLean) * G / Math.max(0.01, m.speed ** 2));
    const x = { ...NO_HANDS, steer: Math.max(-1, Math.min(1, want / most)), throttle: m.speed < safe - 0.5 ? Math.min(1, (safe - m.speed) * 0.4) : 0, brake: m.speed > safe + 0.6 ? Math.min(1, (m.speed - safe) * 0.35) : 0 };
    for (let i = 0; i < 4 && !m.crashed; i++) { m.step(x); c.step(m); time += STEP; graze = Math.max(graze, c.graze); } lean = Math.max(lean, Math.abs(m.lean)); top = Math.max(top, m.speed); press = Math.max(press, m.pressF, m.pressR); if (m.airborne) air++;
  }
  return { crashed: m.crashed, done: Math.round(done), time: +time.toFixed(1), lean: +(lean * 57.3).toFixed(1), off: +off.toFixed(2), top: +(top * 3.6).toFixed(0), press: +press.toFixed(3), air, graze: +graze.toFixed(1), at: Math.round(last), mean: +(done / time * 3.6).toFixed(0) };
}
test('the chopper rides the loop: calm and brisk', () => { for (const b of [0.55, 0.85]) { const r = lap(CHOPPER, b); console.log('chopper', b, JSON.stringify(r)); assert.equal(r.crashed, null); assert.ok(r.done >= road.length - 5 && r.off < 2 && r.graze === 0, JSON.stringify(r)); } });
test('the adventure bike is quicker through the bends', () => { const a = lap(ADVENTURE, 0.85), c = lap(CHOPPER, 0.85); console.log('adventure', JSON.stringify(a)); assert.equal(a.crashed, null); assert.ok(a.time < c.time - 3); });
test('the power cruiser rides the loop', () => { for (const b of [0.6, 0.9]) { const r = lap(CRUISER, b); console.log('cruiser', b, JSON.stringify(r)); assert.equal(r.crashed, null); assert.ok(r.off < 2 && r.graze === 0); } });
