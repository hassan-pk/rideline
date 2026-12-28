import test from 'node:test';
import assert from 'node:assert/strict';
import { createGround, type GroundHit } from '../src/world/ground.ts';
import { road, SHOULDER } from '../src/world/road.ts';
import { createObstacles } from '../src/world/obstacles.ts';

const ground = createGround();
const hit = (): GroundHit => ({ y: 0, nx: 0, ny: 1, nz: 0, surface: 'dirt' });
const at = (s: number, o: number) => { const p = road.at(s); return { x: p.x + Math.cos(p.heading) * o, z: p.z - Math.sin(p.heading) * o, p }; };

test('the loop is closed and has the ordered length', () => {
  const a = road.at(0), b = road.at(road.length - 1e-6);
  assert.ok(Math.hypot(a.x - b.x, a.z - b.z) < 1e-3 && Math.abs(a.y - b.y) < 1e-3);
  assert.ok(road.length > 2500 && road.length < 3000);
});

test('radii, grades, bank, straight, hairpins and climb are in range', () => {
  let low = Infinity, high = -Infinity, straight = 0, run = 0, hairpins = 0, inside = false, kLast = road.at(0).curvature;
  for (let s = 0; s < road.length; s += 0.5) {
    const p = road.at(s), k = Math.abs(p.curvature);
    assert.ok(k <= 1 / 9, `radius ${1 / k} at ${s}`);
    assert.ok(Math.abs(p.grade) <= 0.09, `grade ${p.grade} at ${s}`);
    assert.ok(Math.abs(p.bank) <= (4 * Math.PI) / 180 + 1e-9);
    assert.ok(p.curvature * p.bank >= -1e-5, 'banked into the bend');
    assert.ok(Math.abs(p.curvature - kLast) < 0.012, `curvature jumps at ${s}`);
    kLast = p.curvature;
    low = Math.min(low, p.y); high = Math.max(high, p.y);
    run = k < 1 / 2000 ? run + 0.5 : 0; straight = Math.max(straight, run);
    if (k > 1 / 12 && !inside) { hairpins++; inside = true; } else if (k < 1 / 20) inside = false;
  }
  assert.equal(hairpins, 2);
  assert.ok(straight >= 350, `straight ${straight}`);
  assert.ok(high - low > 40 && high - low < 50, `climb ${high - low}`);
});

test('height never steps and normals never jump, along the road', () => {
  const a = hit(), b = hit();
  for (const o of [-4.4, -3.25, -1.5, 0, 1.6, 3.25, 4.4, 5.5, 7]) {
    let first = true;
    for (let s = 0; s < road.length; s += 0.01) {
      const q = at(s, o);
      ground.sample(q.x, q.z, b);
      if (!first) {
        const lim = Math.abs(o) > 5 ? 0.02 : 0.004;
        assert.ok(Math.abs(b.y - a.y) < lim, `height step ${b.y - a.y} at s ${s} o ${o}`);
        if (Math.abs(o) < 5) assert.ok(a.nx * b.nx + a.ny * b.ny + a.nz * b.nz > 1 - 2e-5, `normal jump at s ${s} o ${o}`);
      }
      first = false; a.y = b.y; a.nx = b.nx; a.ny = b.ny; a.nz = b.nz;
    }
  }
});

test('height never steps and normals never jump, across the road', () => {
  const a = hit(), b = hit();
  for (let s = 0; s < road.length; s += 3) {
    let first = true;
    for (let o = -8.5; o <= 8.5; o += 0.01) {
      const q = at(s, o);
      ground.sample(q.x, q.z, b);
      if (!first) {
        assert.ok(Math.abs(b.y - a.y) < 0.03, `height step ${b.y - a.y} at s ${s} o ${o}`);
        if (Math.abs(o) < q.p.halfWidth + SHOULDER - 0.02) assert.ok(a.nx * b.nx + a.ny * b.ny + a.nz * b.nz > 1 - 1e-5, `normal jump at s ${s} o ${o}`);
      }
      first = false; a.y = b.y; a.nx = b.nx; a.ny = b.ny; a.nz = b.nz;
    }
  }
});

test('the land has no steps either: branch, junctions, pad', () => {
  const a = hit(), b = hit();
  const lines: number[][] = [];
  const m = road.branch;
  for (let i = 0; i <= m.count; i += 2) lines.push([m.px[i] - 9 * m.tz[i], m.pz[i] + 9 * m.tx[i], m.tz[i], -m.tx[i], 18]);
  for (let z = 20; z < 160; z += 3) lines.push([-10, z, 1, 0, 100]);
  for (let x = -10; x < 90; x += 3) lines.push([x, 25, 0, 1, 130]);
  for (const [x, z, dx, dz, len] of lines) {
    for (let d = 0; d < len; d += 0.01) {
      ground.sample(x + dx * d, z + dz * d, b);
      if (d > 0) assert.ok(Math.abs(b.y - a.y) < 0.02, `step ${b.y - a.y} at ${x + dx * d}, ${z + dz * d}`);
      a.y = b.y;
    }
  }
});

test('the normal is the slope of the height', () => {
  const a = hit(), b = hit(), c = hit(), d = hit(), e = hit(), h = 0.01;
  for (let s = 0; s < road.length; s += 7.3) for (const o of [-3.9, -1.7, 0.4, 3.0, 4.1]) {
    const { x, z } = at(s, o);
    ground.sample(x, z, a); ground.sample(x + h, z, b); ground.sample(x - h, z, c); ground.sample(x, z + h, d); ground.sample(x, z - h, e);
    assert.ok(Math.abs((b.y - c.y) / (2 * h) + a.nx / a.ny) < 0.012 && Math.abs((d.y - e.y) / (2 * h) + a.nz / a.ny) < 0.012, `s ${s} o ${o}`);
  }
});

test('surfaces', () => {
  const h = hit(), sur = (x: number, z: number) => ground.sample(x, z, h).surface;
  for (let s = 0; s < road.length; s += 5) { const q = at(s, 1.5); assert.equal(sur(q.x, q.z), 'asphalt'); const r = at(s, q.p.halfWidth + 0.6); assert.equal(sur(r.x, r.z), 'gravel'); }
  const b = road.branch, i = b.count >> 1;
  assert.equal(sur(b.px[i], b.pz[i]), 'gravel');
  const p = road.pad;
  for (let x = -p.hx; x <= p.hx; x += 5) for (let z = -p.hz; z <= p.hz; z += 5) {
    assert.equal(sur(p.x + x, p.z + z), 'asphalt');
    assert.ok(Math.abs(h.y - p.y) < 0.006 && h.ny > 0.9998);
  }
});

test('nearest and toRoad', () => {
  const q = at(1234.5, 2), n = road.nearest(q.x, q.z);
  assert.ok(Math.abs(n.s - 1234.5) < 0.01 && Math.abs(n.offset - 2) < 0.01);
  const r = road.toRoad(q.x + 20, q.z), h = hit();
  ground.sample(r.x, r.z, h);
  assert.equal(h.surface, 'asphalt');
  assert.ok(Math.abs(h.y - r.y) < 0.08);
});

test('sample takes less than 2 microseconds', () => {
  const h = hit(), pts: number[] = [];
  for (let i = 0; i < 4000; i++) { const q = at((i * 37.7) % road.length, ((i * 0.77) % 12) - 6); pts.push(q.x, q.z); }
  let best = Infinity;
  for (let r = 0; r < 20; r++) {
    const t = performance.now();
    for (let i = 0; i < pts.length; i += 2) ground.sample(pts[i], pts[i + 1], h);
    best = Math.min(best, (performance.now() - t) / 4000);
  }
  console.log(`sample: ${(best * 1000).toFixed(2)} microseconds`);
  assert.ok(best < 0.002);
});

test('nothing stands on the road, the branch or the pad', () => {
  const list = createObstacles(ground);
  const kinds: Record<string, number> = {};
  for (const o of list) {
    kinds[o.what] = (kinds[o.what] ?? 0) + 1;
    const pts: [number, number][] = [];
    if (o.kind === 'box') for (const a of [-1, 1]) for (const b of [-1, 0, 1]) pts.push([o.x + Math.cos(o.yaw!) * a * o.hx! + Math.sin(o.yaw!) * b * o.hz!, o.z - Math.sin(o.yaw!) * a * o.hx! + Math.cos(o.yaw!) * b * o.hz!]);
    else for (let a = 0; a < 6.28; a += 0.4) pts.push([o.x + Math.cos(a) * o.r!, o.z + Math.sin(a) * o.r!]);
    for (const [x, z] of pts) {
      const n = road.nearest(x, z);
      assert.ok(n.distance > n.halfWidth + SHOULDER, `${o.what} at ${x}, ${z}: ${n.distance}`);
      const b = road.branch, i = b.nearestSample(x, z);
      assert.ok(Math.hypot(x - b.px[i], z - b.pz[i]) > 2.7, `${o.what} on the branch`);
      assert.ok(Math.abs(x - road.pad.x) > road.pad.hx || Math.abs(z - road.pad.z) > road.pad.hz, `${o.what} on the pad`);
    }
    for (const v of Object.values(o)) assert.ok(typeof v === 'string' || Number.isFinite(v));
  }
  console.log(JSON.stringify(kinds));
  assert.ok(kinds.tree >= 300 && kinds.tree <= 600, `${kinds.tree} trees`);
  assert.ok(kinds.rail && kinds.wall && kinds.rock && kinds.post);
});
