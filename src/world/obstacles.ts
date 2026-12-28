// What one can hit. Boxes: x, y, z is the centre, hx/hy/hz are half sizes, `yaw` turns about Y like
// a heading, so hz points along the road. Capsules stand upright: x, y, z is the centre, r the
// radius, h the length of the straight part (0 = a ball), full height h + 2 r.
import type { Ground, GroundHit } from './ground.ts';
import { beside, createPlacement, RAIL_OUT, WALL_OUT, WALL_THICK, type Placement } from './placement.ts';
import { road } from './road.ts';

export interface Obstacle { kind: 'capsule' | 'box'; x: number; y: number; z: number; /** capsule */ r?: number; h?: number; /** box: half sizes and turn about Y */ hx?: number; hy?: number; hz?: number; yaw?: number; what: 'tree' | 'rock' | 'rail' | 'post' | 'wall' }

export const RAIL_TOP = 0.78, WALL_TOP = 1.15;

export function createObstacles(ground: Ground, placement: Placement = createPlacement(ground)): Obstacle[] {
  const out: Obstacle[] = [];
  const hit: GroundHit = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'dirt' };
  const along = (s0: number, s1: number, side: number, off: number, half: number, low: number, top: number, what: 'rail' | 'wall') => {
    for (let s = s0; s < s1 - 0.1;) {
      const tight = Math.abs(road.at(s).curvature) > 0.03 ? 1.5 : 3;
      const e = Math.min(s1, s + tight), a = beside(s, side, off), b = beside(e, side, off);
      const x = (a.x + b.x) / 2, z = (a.z + b.z) / 2, y = ground.sample(x, z, hit).y;
      out.push({ kind: 'box', x, y: y + (low + top) / 2, z, hx: half, hy: (top - low) / 2, hz: Math.hypot(b.x - a.x, b.z - a.z) / 2 + 0.05, yaw: Math.atan2(b.x - a.x, b.z - a.z), what });
      s = e;
    }
  };
  for (const r of placement.rails) along(r.s0, r.s1, r.side, RAIL_OUT + 0.08, 0.08, -0.1, RAIL_TOP, 'rail');
  for (const w of placement.walls) along(w.s0, w.s1, w.side, WALL_OUT + WALL_THICK / 2, WALL_THICK / 2, -0.3, WALL_TOP, 'wall');
  for (const t of placement.trees) {
    const r = 0.07 + t.height * 0.014, full = Math.min(4, t.height * 0.6);
    out.push({ kind: 'capsule', x: t.x, y: t.y + full / 2, z: t.z, r, h: full - 2 * r, what: 'tree' });
  }
  for (const k of placement.rocks) if (k.r > 0.4) out.push({ kind: 'capsule', x: k.x, y: k.y + k.r * 0.1, z: k.z, r: k.r * 0.88, h: 0, what: 'rock' });
  for (const p of placement.signs) out.push({ kind: 'capsule', x: p.x, y: p.y + 0.9, z: p.z, r: 0.05, h: 1.7, what: 'post' });
  return out;
}
