// Where things stand beside the road. Always the same result, so that the physics, the tests and
// the drawing agree without sharing anything but this file.
import { MELT, noise, riverHalf, riverX, type Ground, type GroundHit } from './ground.ts';
import { road, SHOULDER } from './road.ts';

export interface Tree { x: number; y: number; z: number; height: number; turn: number; /** 0..1 */ tint: number }
export interface Rock { x: number; y: number; z: number; /** rough radius */ r: number; turn: number; shape: number }
/** A run along the loop on one side; s1 may be larger than the loop's length. */
export interface Run { s0: number; s1: number; side: 1 | -1 }
export interface Sign { x: number; y: number; z: number; heading: number; kind: 'left' | 'right' | 'chevronLeft' | 'chevronRight' }
export interface Marker { x: number; y: number; z: number; heading: number }

export interface Placement {
  trees: Tree[]; /** Trees on the far slopes, only to look at. */ farTrees: Tree[];
  /** Low bushes; one rides through them. */ bushes: Tree[];
  rocks: Rock[]; rails: Run[]; walls: Run[]; signs: Sign[]; markers: Marker[];
}

/** Distance of the rail's face and of the wall's foot from the outer edge of the shoulder. */
export const RAIL_OUT = 0.3, WALL_OUT = 0.35, WALL_THICK = 0.55;

export function random(seed: number): () => number {
  let a = seed;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Point beside the loop, `out` metres outside the shoulder's edge. */
export function beside(s: number, side: number, out: number): { x: number; z: number; heading: number } {
  const p = road.at(s), o = side * (p.halfWidth + SHOULDER + out);
  return { x: p.x + Math.cos(p.heading) * o, z: p.z - Math.sin(p.heading) * o, heading: p.heading };
}

export function createPlacement(ground: Ground): Placement {
  const hit: GroundHit = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'dirt' };
  const y = (x: number, z: number) => ground.sample(x, z, hit).y;
  const { main, branch, pad } = road;
  const L = main.length;

  /** Free of everything one can ride on? */
  const clear = (x: number, z: number, room: number): boolean => {
    if (Math.abs(x - pad.x) < pad.hx + room + 3 && Math.abs(z - pad.z) < pad.hz + room + 3) return false;
    const b = branch.nearestSample(x, z);
    if (Math.hypot(x - branch.px[b], z - branch.pz[b]) < 2.7 + room + 1) return false;
    const n = main.nearestSample(x, z);
    return Math.hypot(x - main.px[n], z - main.pz[n]) > main.half[n] + SHOULDER + room;
  };
  /** On the inner side of a bend, where the rider looks through to see the road ahead? */
  const inSight = (x: number, z: number, deep: number): boolean => {
    const n = main.nearestSample(x, z), side = (x - main.px[n]) * main.tz[n] - (z - main.pz[n]) * main.tx[n];
    if (Math.abs(side) > main.half[n] + SHOULDER + deep) return false;
    for (let j = -24; j <= 24; j += 6) if (main.k[(n + j + main.count) % main.count] * side > Math.abs(side) / 260) return true;
    return false;
  };
  const openSide = (s: number, side: number): boolean => { // the branch or the pad joins here
    const q = beside(s, side, 1.5);
    if (Math.abs(q.x - pad.x) < pad.hx + 6 && Math.abs(q.z - pad.z) < pad.hz + 8) return true;
    const b = branch.nearestSample(q.x, q.z);
    return Math.hypot(q.x - branch.px[b], q.z - branch.pz[b]) < 6;
  };

  /** Runs on one side where `want` holds; short holes are filled, short runs dropped. */
  const runs = (want: (s: number, side: number) => boolean, hole: number, least: number): Run[] => {
    const out: Run[] = [];
    for (const side of [1, -1] as const) {
      const step = 2, n = Math.floor(L / step), ok: boolean[] = [];
      for (let i = 0; i < n; i++) ok.push(want(i * step, side));
      let i0 = 0;
      while (ok[i0] && i0 < n) i0++; // begin outside a run
      let from = -1, last = -1;
      const close = () => {
        if (from >= 0 && (last - from) * step >= least) out.push({ s0: from * step, s1: last * step, side });
        from = -1;
      };
      for (let k = 0; k < n; k++) {
        const i = i0 + k;
        if (openSide((i % n) * step, side)) { close(); continue; }
        if (ok[i % n]) { if (from < 0) from = i; last = i; } else if (from >= 0 && (i - last) * step > hole) close();
      }
      close();
    }
    return out;
  };

  const relief = (s: number, side: number, out: number) => { const q = beside(s, side, out); return y(q.x, q.z) - road.at(s).y; };
  const rails = runs((s, side) => {
    const p = road.at(s), outer = p.curvature * side < 0, k = Math.abs(p.curvature);
    const fall = Math.min(relief(s, side, 5), relief(s, side, 9));
    return fall < -2.1 || (outer && k > 1 / 75 && fall < -0.9) || (outer && k > 1 / 20 && fall < 0.6);
  }, 14, 20);
  const railed = (s: number, side: number) => rails.some((r) => r.side === side && ((s >= r.s0 - 4 && s <= r.s1 + 4) || (s + L >= r.s0 - 4 && s + L <= r.s1 + 4)));
  const walls = runs((s, side) => relief(s, side, MELT) > 1.75 && noise(s / 70, side * 9) > -0.12 && !railed(s, side), 8, 14);

  const signs: Sign[] = [];
  const sign = (s: number, side: number, out: number, kind: Sign['kind'], turn = 0) => {
    const q = beside((s + L) % L, side, out);
    if (!openSide((s + L) % L, side)) signs.push({ x: q.x, y: y(q.x, q.z), z: q.z, heading: q.heading + turn, kind });
  };
  let inBend = false;
  for (let s = 0; s < L; s += 2) {
    const c = road.at(s).curvature, k = Math.abs(c);
    if (!inBend && k > 1 / 62) { inBend = true; sign(s - 55, 1, 0.9, c > 0 ? 'left' : 'right'); } else if (k < 1 / 200) inBend = false;
  }
  for (let s = 0; s < L; s += 2) { // chevrons on the outside of the hairpins
    const c = road.at(s).curvature;
    if (Math.abs(c) < 1 / 13) continue;
    const side = c > 0 ? -1 : 1, kind = c > 0 ? 'chevronLeft' : 'chevronRight';
    for (let i = 0; i < 5; i++) sign(s + 2 + i * 5.5, side, 1.0, kind, (c > 0 ? 1 : -1) * 0.35);
    s += 60;
  }

  const markers: Marker[] = [];
  for (let s = 10; s < L; s += Math.abs(road.at(s).curvature) > 0.006 ? 18 : 40) for (const side of [1, -1]) {
    if (railed(s, side) || openSide(s, side) || walls.some((w) => w.side === side && s > w.s0 - 2 && s < w.s1 + 2)) continue;
    const q = beside(s, side, 0.25);
    markers.push({ x: q.x, y: y(q.x, q.z), z: q.z, heading: q.heading });
  }

  // Pines stand in groups: a slow noise says where a group is, a second one how dense it is.
  const trees: Tree[] = [], farTrees: Tree[] = [];
  const rnd = random(7);
  const wood = (x: number, z: number) => noise(x / 85 + 3.1, z / 85) + 0.45 * noise(x / 30, z / 30 + 8);
  for (let gz = -430; gz < 730; gz += 6) for (let gx = -330; gx < 830; gx += 6) {
    const x = gx + rnd() * 5.4, z = gz + rnd() * 5.4, pick = rnd(), size = rnd(), turn = rnd() * 6.283, tint = rnd();
    const w = wood(x, z);
    if (w < 0.47 && pick > 0.007) continue;
    if (w >= 0.47 && pick > 0.5 + (w - 0.47) * 1.8) continue;
    if (Math.abs(x - riverX(z)) < 40) continue;
    const n = main.nearestSample(x, z), d = Math.hypot(x - main.px[n], z - main.pz[n]);
    ground.sample(x, z, hit);
    if (hit.ny < 0.8) continue;
    // In the middle of a group they are tall, at its rim young.
    const height = 4.2 + (3.2 + 5.5 * Math.min(1, Math.max(0, (w - 0.45) * 2.4))) * (0.35 + 0.9 * size);
    const t = { x, y: hit.y - 0.08, z, height, turn, tint };
    if (d < 78) { if (clear(x, z, 3.2) && !inSight(x, z, 9)) trees.push(t); } else farTrees.push(t);
  }

  const bushes: Tree[] = [];
  for (let i = 0; i < 15000; i++) {
    const s = rnd() * L, side = rnd() < 0.5 ? 1 : -1, out = 1.5 + 130 * Math.pow(rnd(), 1.5), q = beside(s, side, out);
    const size = rnd(), turn = rnd() * 6.283, tint = rnd();
    if (noise(q.x / 28 + 60, q.z / 28) + 0.6 * noise(q.x / 7, q.z / 7 + 30) < 0.12 + 0.5 * rnd() || Math.abs(q.x - riverX(q.z)) < 34) continue;
    if (!clear(q.x, q.z, 1.6) || inSight(q.x, q.z, 13)) continue;
    ground.sample(q.x, q.z, hit);
    if (hit.ny > 0.76) bushes.push({ x: q.x, y: hit.y - 0.05, z: q.z, height: 0.35 + 0.75 * size * size, turn, tint });
  }

  const rocks: Rock[] = [];
  const rock = (x: number, z: number, r: number, deep: number) => {
    if (clear(x, z, r * 1.25 + 0.5) && !(r > 0.6 && inSight(x, z, 5)) && Math.abs(x - riverX(z)) > riverHalf(z)) rocks.push({ x, y: y(x, z) - r * deep, z, r, turn: rnd() * 6.283, shape: Math.floor(rnd() * 3) });
  };
  for (let i = 0; i < 1500; i++) { // boulders in fields, many small, few large
    const s = rnd() * L, side = rnd() < 0.5 ? 1 : -1, out = 1 + rnd() * rnd() * 60, q = beside(s, side, out);
    if (noise(q.x / 34 + 20, q.z / 34) + 0.25 * noise(q.x / 9, q.z / 9) < 0.18) continue;
    rock(q.x, q.z, 0.28 + 1.5 * Math.pow(rnd(), 3.2), 0.25);
  }
  for (let s = 0; s < L; s += 7) for (const side of [1, -1]) { // outcrops where the slope above the road is steep
    if (relief(s, side, 9) < 3.2 || rnd() < 0.35) continue;
    const q = beside(s + rnd() * 5, side, 5.5 + rnd() * 5);
    rock(q.x, q.z, 1.6 + rnd() * 1.9, 0.4);
  }
  for (let i = 0; i < 260; i++) { // the river's banks
    const z = -430 + rnd() * 1150, side = rnd() < 0.5 ? 1 : -1, x = riverX(z) + side * (riverHalf(z) - 2 + rnd() * 16);
    if (noise(x / 25, z / 25 + 40) > 0) rock(x, z, 0.3 + 1.1 * Math.pow(rnd(), 3), 0.3);
  }
  // Nothing grows out of a boulder.
  const kept = trees.filter((t) => !rocks.some((r) => Math.hypot(r.x - t.x, r.z - t.z) < r.r + 0.6));
  return { trees: kept, farTrees, bushes, rocks, rails, walls, signs, markers };
}
