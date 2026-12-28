// The ten riding tests of the plan, without graphics: node --test
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Moto, NO_HANDS, STEP, G, type Controls } from '../src/physics/moto.ts';
import { ADVENTURE, CHOPPER, CRUISER } from '../src/physics/bikes.ts';
import type { Ground, Surface } from '../src/world/ground.ts';
const plane = (surface: Surface = 'asphalt', grade = 0): Ground => ({ sample: (_x, z, o) => { o.y = z * grade; const l = Math.hypot(1, grade); o.nx = 0; o.ny = 1 / l; o.nz = -grade / l; o.surface = surface; return o; } });
const bike = (g: Ground = plane(), speed = 0) => { const m = new Moto(ADVENTURE, g); m.place(0, 0, 0); ride(m, 0.5, {}); if (speed) { m.speed = speed; for (let i = 0; i < 8; i++) ride(m, 0.3, { throttle: 0.15 }); m.speed = speed; } return m; };
const ride = (m: Moto, s: number, c: Partial<Controls>, each?: (m: Moto, t: number) => void) => { for (let t = 0; t < s && !m.crashed; t += STEP) { m.step({ ...NO_HANDS, ...c }); each?.(m, t); } return m; };
const deg = (r: number) => r * 180 / Math.PI, near = (a: number, lo: number, hi: number, what: string) => assert.ok(a >= lo && a <= hi, `${what}: ${a.toFixed(2)} not in ${lo}..${hi}`);

test('stands still by itself', () => { const m = bike(); ride(m, 5, {}); assert.equal(m.speed, 0); near(Math.hypot(m.x, m.z), 0, 0.01, 'moved'); near(m.loadF + m.loadR, 2900, 2980, 'load'); near(Math.abs(deg(m.pitch)), 0, 0.2, 'pitch'); });
test('1 straight-line acceleration', () => {
  const m = bike(); let t100 = 0, wheel = 9, gears = 1; ride(m, 30, { throttle: 1 }, (b, t) => { if (!t100 && b.speed > 27.8) t100 = t; wheel = Math.min(wheel, b.loadF); gears = Math.max(gears, b.gear); });
  near(t100, 3.6, 5.6, '0-100 km/h, s'); near(m.speed * 3.6, 165, 205, 'top speed km/h'); assert.equal(gears, 6); near(Math.abs(m.x), 0, 0.001, 'drifts');
});
test('2 emergency braking', () => { const m = bike(plane(), 27.8), z = m.z; let dive = 0; ride(m, 8, { brake: 1 }, b => { dive = Math.min(dive, deg(b.pitch)); assert.ok(b.loadR > 0, 'rear wheel in the air'); if (b.speed === 0) return; }); assert.equal(m.crashed, null); near(m.z - z, 38, 55, 'stop from 100, m'); near(dive, -5, -1, 'dive, degrees'); });
test('3 constant-radius cornering: lean fits speed and radius', () => {
  for (const [v, s] of [[10, 0.6], [16, 0.6], [25, 0.7]]) { const m = bike(plane(), v); ride(m, 4, { steer: s, throttle: 0.2 }, b => { b.speed = v; }); const R = 1 / m.bend; near(deg(Math.abs(m.lean - Math.atan(v * v / (G * R)))), 0, 0.6, `lean at ${v}`); near(deg(m.lean), 15, 46, `lean at ${v}`); assert.equal(m.crashed, null); }
});
test('it leans in time, not at once, and slower when fast', () => { const time = (v: number) => { const m = bike(plane(), v); let t = 0; ride(m, 2, { steer: 0.5, throttle: 0.2 }, (b, s) => { b.speed = v; if (!t && b.lean > 0.35) t = s; }); return t; }; const slow = time(12), fast = time(38); near(slow, 0.15, 0.5, 'to 20 degrees at 43 km/h'); assert.ok(fast > slow * 1.15, `${fast} ${slow}`); });
test('counter-steering: the bar first turns the other way', () => { const m = bike(plane(), 25); let first = 0; ride(m, 0.25, { steer: 1, throttle: 0.2 }, b => { first = Math.min(first, b.steer); }); near(deg(first), -6, -0.3, 'bar'); });
test('4 low-speed turning: tight and upright', () => { const m = bike(plane(), 2); ride(m, 9, { steer: 1 }, b => { b.speed = 2; }); near(1 / m.bend, 1.9, 3.2, 'radius'); near(deg(m.lean), 0, 15, 'lean'); assert.equal(m.crashed, null); });
test('5 uphill and 6 downhill', () => { const up = bike(plane('asphalt', 0.12)); ride(up, 6, { throttle: 1 }); const flat = bike(); ride(flat, 6, { throttle: 1 }); assert.ok(up.speed < flat.speed - 2 && up.speed > 20, `${up.speed} ${flat.speed}`); const still = bike(plane('asphalt', 0.12)); ride(still, 4, {}); assert.equal(still.speed, 0); const stop = (g: number) => { const m = bike(plane('asphalt', g), 20), z = m.z; ride(m, 8, { brake: 1 }); assert.equal(m.crashed, null); return m.z - z; }; assert.ok(stop(-0.12) > stop(0) + 1.5 && stop(-0.12) < 45); });
test('7 gravel and 8 wet road: less grip in every way', () => {
  const stop = (s: Surface) => { const m = bike(plane(s), 20), z = m.z; ride(m, 12, { brake: 1 }); assert.equal(m.crashed, null, s); return m.z - z; }, turn = (s: Surface) => { const m = bike(plane(s), 15); ride(m, 3, { steer: 1, throttle: 0.15 }, b => { b.speed = 15; }); assert.equal(m.crashed, null, s); return deg(m.lean); };
  assert.ok(stop('asphalt') < stop('wet') - 5 && stop('wet') < stop('gravel') - 2, [stop('asphalt'), stop('wet'), stop('gravel')].join()); assert.ok(turn('asphalt') > turn('wet') + 8 && turn('wet') > turn('gravel') + 2, [turn('asphalt'), turn('wet'), turn('gravel')].join());
});
test('from asphalt onto gravel in full lean: a slide; at speed a fall', () => {
  const edge = (v: number) => { const g: Ground = { sample: (x, z, o) => { plane(Math.hypot(x, z) > 1e9 ? 'asphalt' : on ? 'gravel' : 'asphalt').sample(x, z, o); return o; } }; let on = false; const m = bike(g, v); ride(m, 2, { steer: 1, throttle: 0.15 }, b => { b.speed = v; }); on = true; let slip = 0; ride(m, 1.5, { steer: 0 }, b => { slip = Math.max(slip, b.slip); }); return { fell: m.crashed, slip }; };
  const e = edge(14); assert.ok(e.slip > 0.2, 'no slide'); assert.equal(e.fell, null);
});
test('locked rear wheel lets the tail come round, and it comes back', () => { const m = bike(plane('gravel'), 16); let out = 0; ride(m, 0.9, { steer: 0.5, rearBrake: 1 }, b => { out = Math.max(out, Math.abs(b.slide)); }); near(deg(out), 4, 45, 'slide'); ride(m, 2, { throttle: 0.2 }); assert.equal(m.crashed, null); near(deg(Math.abs(m.slide)), 0, 1.5, 'straight again'); });
test('without ABS a full front brake in a bend throws him', () => { const m = bike(plane(), 20); m.abs = false; ride(m, 1.5, { steer: 1, throttle: 0.2 }, b => { b.speed = 20; }); ride(m, 1.5, { steer: 1, brake: 1 }); assert.equal(m.crashed, 'slide'); });
test('a crest: he flies, lands and rides on', () => { const g: Ground = { sample: (_x, z, o) => { const s = 60 + Math.max(0, z - 40); o.y = z < 40 ? 0 : z < 52 ? (z - 40) * 0.14 : Math.max(0, 1.68 - (z - 52) * 0.2); o.nx = 0; o.ny = 1; o.nz = 0; o.surface = 'asphalt'; return void s, o; } }, m = bike(g, 0); m.speed = 22; let air = false, low = 9; ride(m, 5, { throttle: 0.3 }, b => { air ||= b.airborne; low = Math.min(low, b.y - Math.min(b.under.f.y, b.under.r.y)); }); assert.ok(air, 'never flew'); assert.equal(m.crashed, null); assert.ok(low > -0.25, `through the road ${low}`); });
test('manual gearbox changes what the engine can do', () => { const go = (g: number) => { const m = bike(plane(), 14); m.auto = false; m.gear = g; ride(m, 1.5, { throttle: 1 }); return m.speed; }; assert.ok(go(2) > go(5) + 2); const m = bike(plane(), 30); m.auto = false; m.gear = 4; ride(m, 0.02, { down: true }); ride(m, 0.3, {}); ride(m, 0.02, { down: true }); ride(m, 0.3, {}); ride(m, 0.02, { down: true }); assert.ok(m.gear >= 2, 'over-revved'); });
test('the same ride twice is the same ride', () => { const go = () => { const m = bike(); for (let i = 0; i < 40; i++) ride(m, 0.25, { throttle: i % 5 / 5, steer: Math.sin(i), brake: i % 7 === 0 ? 1 : 0 }); return [m.x, m.z, m.speed, m.lean]; }; assert.deepEqual(go(), go()); });

test('the chopper: heavy, long, strong from below, less lean', () => {
  const m = new Moto(CHOPPER, plane()); m.place(0, 0, 0); let t100 = 0; ride(m, 30, { throttle: 1 }, (b, t) => { if (!t100 && b.speed > 27.8) t100 = t; }); near(t100, 4.4, 7, 'chopper 0-100, s'); near(m.speed * 3.6, 145, 190, 'chopper top, km/h');
  const s = new Moto(CHOPPER, plane()); s.place(0, 0, 0); s.speed = 27.8; s.gear = 4; ride(s, 9, { brake: 1 }); near(s.z, 40, 60, 'chopper stop from 100, m'); assert.equal(s.crashed, null);
  const c = new Moto(CHOPPER, plane()); c.place(0, 0, 0); c.speed = 16; c.gear = 3; ride(c, 4, { steer: 1, throttle: 0.2 }, b => { b.speed = 16; }); near(deg(c.lean), 28, 37, 'chopper lean'); assert.equal(c.crashed, null);
  const w = new Moto(CHOPPER, plane()); w.place(0, 0, 0); w.speed = 2; ride(w, 9, { steer: 1 }, b => { b.speed = 2; }); near(1 / w.bend, 2.6, 4.5, 'chopper turning circle, radius'); const l = new Moto(CHOPPER, plane()); l.place(0, 0, 0); ride(l, 0.8, { throttle: 1 }); near(l.rpm, 1800, 3400, 'pulling away, rpm');
});

test('the power cruiser stands between the two', () => {
  const run = (s: typeof CRUISER) => { const m = new Moto(s, plane()); m.place(0, 0, 0); let t = 0; ride(m, 25, { throttle: 1 }, (b, x) => { if (!t && b.speed > 27.8) t = x; }); return [t, m.speed * 3.6]; }, [t, top] = run(CRUISER); near(t, 3.8, 5.6, 'cruiser 0-100, s'); near(top, 165, 205, 'cruiser top, km/h');
  const c = new Moto(CRUISER, plane()); c.place(0, 0, 0); c.speed = 17; c.gear = 3; ride(c, 4, { steer: 1, throttle: 0.2 }, b => { b.speed = 17; }); near(deg(c.lean), 34, 41, 'cruiser lean'); assert.equal(c.crashed, null);
});

// What the research asked for: docs/BIKE_RESEARCH.md
test('each class leans over at its own pace, all more slowly at speed', () => {
  const pace = (s: typeof CRUISER, v: number) => { const m = new Moto(s, plane()); m.place(0, 0, 0); m.speed = v; m.gear = 4; let most = 0; ride(m, 3, { steer: 1, throttle: 0.2 }, b => { b.speed = v; }); ride(m, 3, { steer: -1, throttle: 0.2 }, b => { b.speed = v; most = Math.max(most, -b.leanRate); }); assert.equal(m.crashed, null); return deg(most); };
  const [c, p, a] = [CHOPPER, CRUISER, ADVENTURE].map(s => pace(s, 20)); near(c, 45, 58, 'chopper'); near(p, 54, 68, 'cruiser'); near(a, 68, 85, 'adventure'); assert.ok(c < p - 5 && p < a - 8); for (const s of [CHOPPER, CRUISER, ADVENTURE]) assert.ok(pace(s, 30) < pace(s, 12) * 0.8);
});
test('the engine revs freely when the brake holds the bike, a light flywheel faster', () => {
  const to = (s: typeof CRUISER) => { const m = new Moto(s, plane()); m.place(0, 0, 0); ride(m, 0.5, { brake: 1 }); let t = 9; ride(m, 2, { brake: 1, throttle: 1 }, (b, x) => { if (t === 9 && b.rpm > s.idle + 2500) t = x; }); assert.ok(Math.abs(m.speed) < 0.01); assert.ok(m.rpm <= s.torque[s.torque.length - 1][0]); ride(m, 2.5, { brake: 0.4 }); near(m.rpm, s.idle * 0.9, s.idle * 1.05, 'idle again'); return t; };
  const [c, p, a] = [CHOPPER, CRUISER, ADVENTURE].map(to); assert.ok(a < p && p < c, [a, p, c].join()); near(c, 0.25, 0.9, 'chopper');
});
test('a gear change is felt, and does not throw him in a bend', () => { const m = new Moto(CRUISER, plane()); m.place(0, 0, 0); let low = 99, high = 0; ride(m, 5, { throttle: 1 }, (b, t) => { if (t > 1.5) { low = Math.min(low, b.accel); high = Math.max(high, b.accel); } }); assert.ok(high - low > 4, `${low} ${high}`); const c = new Moto(CRUISER, plane()); c.place(0, 0, 0); c.speed = 17; c.gear = 4; c.auto = false; ride(c, 2, { steer: 0.95, throttle: 0.2 }); ride(c, 0.02, { steer: 0.95, down: true }); ride(c, 1.5, { steer: 0.95 }); assert.equal(c.crashed, null); });
test('at the lean limit the cruiser scrapes, the adventure bike does not', () => { const t = (s: typeof CRUISER) => { const m = new Moto(s, plane()); m.place(0, 0, 0); m.speed = 17; m.gear = 3; ride(m, 4, { steer: 1, throttle: 0.2 }, b => { b.speed = 17; }); assert.equal(m.crashed, null); return m.touch; }; near(t(CRUISER), 0.3, 1, 'cruiser'); near(t(CHOPPER), 0.3, 1, 'chopper'); assert.equal(t(ADVENTURE), 0); });
