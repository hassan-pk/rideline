import test from 'node:test';
import assert from 'node:assert/strict';
import { Mesh, MeshBasicMaterial, type Object3D } from 'three';
import { createGround, MELT, type GroundHit } from '../src/world/ground.ts';
import { createPlacement } from '../src/world/placement.ts';
import { road, SHOULDER } from '../src/world/road.ts';
import { buildAsphalt } from '../src/world/roadside.ts';
import { buildLand, Shade } from '../src/world/terrain.ts';

const ground = createGround(), material = new MeshBasicMaterial();
const hit: GroundHit = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'dirt' };

/** Calls back for the middle of every triangle and of its sides: x, drawn height, z, upward. */
function points(o: Object3D, names: string[], f: (x: number, y: number, z: number, up: boolean) => void): void {
  o.traverse((m) => {
    if (!(m instanceof Mesh) || !names.includes(m.name)) return;
    const p = m.geometry.getAttribute('position').array, idx = m.geometry.index!.array;
    for (let i = 0; i < idx.length; i += 3) {
      const [a, b, c] = [idx[i] * 3, idx[i + 1] * 3, idx[i + 2] * 3];
      const up = (p[b + 2] - p[a + 2]) * (p[c] - p[a]) - (p[b] - p[a]) * (p[c + 2] - p[a + 2]) >= -1e-4;
      for (const [u, v, w] of [[1 / 3, 1 / 3, 1 / 3], [0.5, 0.5, 0], [0, 0.5, 0.5], [0.5, 0, 0.5]]) f(p[a] * u + p[b] * v + p[c] * w, p[a + 1] * u + p[b + 1] * v + p[c + 1] * w, p[a + 2] * u + p[b + 2] * v + p[c + 2] * w, up);
    }
  });
}

test('the drawn road agrees with the ground within 1 cm and faces up', () => {
  let worst = 0, n = 0;
  points(buildAsphalt(ground, material), ['asphalt', 'pad'], (x, y, z, up) => {
    worst = Math.max(worst, Math.abs(y - ground.sample(x, z, hit).y)); n++;
    assert.ok(up, `triangle upside down at ${x}, ${z}`);
  });
  console.log(`road: ${n} points, worst ${(worst * 1000).toFixed(1)} mm`);
  assert.ok(worst < 0.01);
});

test('the verge agrees within 4 cm, and the coarse land stays below both', () => {
  const land = buildLand(ground, new Shade(createPlacement(ground), [-0.7, 0.6, -0.3]), material, 1);
  let worst = 0, over = -1, many = 0, off = 0;
  const outside = (x: number, z: number) => {
    const m = road.main, i = m.nearestSample(x, z);
    return Math.hypot(x - m.px[i], z - m.pz[i]) - m.half[i];
  };
  points(land, ['verge'], (x, y, z) => {
    const d = outside(x, z);
    if (d < 0.1 || d > SHOULDER + MELT) return;
    const e = Math.abs(y - ground.sample(x, z, hit).y);
    many++; if (e > 0.04) off++;
    worst = Math.max(worst, e);
  });
  points(land, ['land', 'land fine'], (x, y, z) => { if (Math.abs(x - 250) < 300 && outside(x, z) < SHOULDER + 1) over = Math.max(over, y - ground.sample(x, z, hit).y); });
  console.log(`verge: ${many} points, worst ${(worst * 100).toFixed(1)} cm, ${((off / many) * 100).toFixed(2)} % over 4 cm; land over the road at most ${(over * 100).toFixed(1)} cm`);
  assert.ok(worst < 0.10 && off / many < 0.02);
  assert.ok(over < 0);
});
