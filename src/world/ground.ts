// The ground as pure mathematics: height, normal and surface anywhere, for the physics, for placing
// things and for the drawn terrain. No three.js, no DOM.
// On the road the height is the exact road profile (grade, bank, crown, shoulder). Beside it the
// profile melts into a smooth height grid, which was bent beforehand so that it meets the road.
import { road, SHOULDER, type Path, type Road } from './road.ts';

export type Surface = 'asphalt' | 'wet' | 'gravel' | 'dirt' | 'grass' | 'rock';
export interface GroundHit { y: number; nx: number; ny: number; nz: number; surface: Surface }
export interface Ground {
  /** Height, normal and surface at a point. Pure mathematics, no meshes: it is called about a thousand times a second, and in Node tests. Must not allocate: it fills `out`. */
  sample(x: number, z: number, out: GroundHit): GroundHit;
}

/** The part of the world that has the fine grid; the road lies well inside. */
export const FIELD = { x0: -350, z0: -450, size: 1200 };
/** Width in which the road's shoulder melts into the land. */
export const MELT = 3.2;
const BRANCH_EDGE = 0.4, BRANCH_MELT = 2.8, PAD_MELT = 9;
const CELL = 3, N = FIELD.size / CELL + 1;
const MAX_BANK = (4 * Math.PI) / 180;

const step = (t: number) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));

// ---- noise ------------------------------------------------------------------------------------
function hash(x: number, y: number): number {
  let h = Math.imul(x, 0x27d4eb2d) ^ Math.imul(y, 0x165667b1);
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
  return (h ^ (h >>> 13)) >>> 0;
}
function corner(h: number, x: number, y: number): number {
  const a = (h & 1023) * 0.006135923; // 2 pi / 1024
  return Math.cos(a) * x + Math.sin(a) * y;
}
/** Gradient noise, about -1..1. */
export function noise(x: number, y: number): number {
  const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j;
  const a = u * u * u * (u * (u * 6 - 15) + 10), b = v * v * v * (v * (v * 6 - 15) + 10);
  const p = corner(hash(i, j), u, v), q = corner(hash(i + 1, j), u - 1, v);
  const r = corner(hash(i, j + 1), u, v - 1), s = corner(hash(i + 1, j + 1), u - 1, v - 1);
  const m = p + (q - p) * a, n = r + (s - r) * a;
  return (m + (n - m) * b) * 1.5;
}

// ---- the valley without a road ----------------------------------------------------------------
/** The river's middle line (x at a given z) and its water level. */
export function riverX(z: number): number {
  const far = z > 700 ? (z - 700) * (z - 700) * 0.00016 : z < -500 ? (z + 500) * (z + 500) * 0.00022 : 0;
  return -105 + 30 * Math.sin(z / 170 + 0.6) + 14 * Math.sin(z / 67) + far;
}
export const riverLevel = (z: number) => -5.2 + z * 0.0035;
export const riverHalf = (z: number) => 11 + 4 * Math.sin(z / 93 + 1);

/** Rounded corner: 0 below a, then rising with slope 1. */
const soft = (x: number, a: number, w: number) => { const t = (x - a) / w; return t <= -1 ? 0 : t >= 1 ? x - a : (w * (t + 1) * (t + 1)) / 4; };

/** Sharp crests, rounded valleys, detail mostly on the crests: 0..1. */
function ridges(x: number, z: number, octaves: number): number {
  let sum = 0, amp = 0.55, weight = 1, f = 1;
  for (let o = 0; o < octaves; o++) {
    let n = 1 - Math.abs(noise(x * f + o * 17.3, z * f - o * 9.1)) * 1.25;
    if (n < 0) n = 0;
    n *= n * weight;
    sum += n * amp;
    weight = n * 1.6; if (weight > 1) weight = 1;
    amp *= 0.5; f *= 2.07;
  }
  return sum;
}

/** A few summits that stand out: x, z, reach, extra share. */
const PEAKS = [-500, 5000, 2600, 0.75, 4600, 2300, 2300, 0.6, -4700, 900, 2400, 0.5, 1800, -5200, 2500, 0.6];

/** Height of the land as nature made it, from the river to the peaks. */
export function natural(x: number, z: number): number {
  const u = x - riverX(z), level = riverLevel(z), a = Math.abs(u), half = riverHalf(z);
  // Bed, gravel banks, first terrace.
  let y = level - 1.1 + 2.1 * step((a - half + 5) / 14) + 3.4 * step((a - 34) / 34);
  // The flank with the road is mild for 600 m, the other side climbs at once.
  // Spurs and side valleys: the walls step forward and back.
  const spur = 0.5 + 0.5 * noise(x / 1500 + 5.3, z / 1050 + 0.4) + 0.22 * noise(x / 600, z / 420);
  y += u > 0 ? 0.088 * soft(u, 85, 40) + (0.12 + 0.5 * spur) * soft(u, 720, 170) : 0.2 * soft(a, 75, 40) + (0.06 + 0.5 * spur) * soft(a, 210, 110);
  const flank = step((a - 60) / 160);
  if (flank > 0) {
    const wx = x + 40 * noise(x / 210, z / 210), wz = z + 40 * noise(x / 190 + 7, z / 190);
    y += flank * (11 * noise(wx / 260, wz / 230) + 4.5 * (ridges(wx / 150, wz / 150, 3) - 0.35));
  }
  y += 0.9 * noise(x / 38, z / 38) * (0.3 + 0.7 * flank) + 0.12 * noise(x / 13, z / 13);
  // High mountains: the further from the river the higher, cut by valleys.
  const far = soft(a, 760, 260);
  if (far > 0) {
    const grow = 1 - Math.exp(-far / 2100);
    const wx = x + 420 * noise(x / 2100, z / 2100 + 3), wz = z + 420 * noise(x / 1900 + 9, z / 1900);
    let tall = 0.85 + 0.45 * noise(x / 4100 + 2, z / 4100);
    for (let i = 0; i < PEAKS.length; i += 4) {
      const dx = (x - PEAKS[i]) / PEAKS[i + 2], dz = (z - PEAKS[i + 1]) / PEAKS[i + 2], d = dx * dx + dz * dz;
      if (d < 1) tall += PEAKS[i + 3] * (1 - d) * (1 - d);
    }
    y += grow * tall * (1950 * ridges(wx / 3700 + 4.2, wz / 3700 + 1.7, 6) + 260 * (tall - 0.8));
    y -= (0.1 + 0.5 * spur) * soft(a, 1500, 500); // the steady climb of the flanks ends, the ridges take over
  }
  return y;
}

/** 0..1: how much dry grass grows here (without looking at the slope). */
export function growth(x: number, z: number): number {
  const u = Math.abs(x - riverX(z));
  const n = noise(x / 46, z / 46) * 0.75 + noise(x / 15 + 5, z / 15) * 0.4;
  return step((u - 26) / 22) * step(0.62 + n * 0.9);
}

// ---- small unevenness -------------------------------------------------------------------------
// Sums of sines: exact slopes for the normal, and no steps ever. [kx, kz, phase, share]
const ASPHALT = [0.83, 0.62, 0.3, 0.42, -0.71, 1.45, 1.9, 0.3, 2.05, -0.55, 4.1, 0.16, 0.9, 2.5, 2.6, 0.12];
const LOOSE = [1.15, 1.75, 0.7, 0.34, -2.9, 1.3, 2.2, 0.26, 3.4, 3.1, 5.0, 0.2, -4.6, 5.3, 1.2, 0.12, 7.4, 2.2, 3.3, 0.08];
let by = 0, bx = 0, bz = 0;
function waves(t: number[], x: number, z: number): void {
  by = 0; bx = 0; bz = 0;
  for (let i = 0; i < t.length; i += 4) {
    const a = t[i] * x + t[i + 1] * z + t[i + 2], c = Math.cos(a) * t[i + 3];
    by += Math.sin(a) * t[i + 3]; bx += c * t[i]; bz += c * t[i + 1];
  }
}
const AMP_ASPHALT = 0.003, AMP_GRAVEL = 0.011, AMP_LAND = 0.016;

/** How the hillside leans across the loop: [distance, rise per metre to the left]. This makes drops and cuts. */
const LEAN = [0, 0.05, 480, 0.05, 580, 0.26, 700, 0.34, 900, 0.36, 1040, 0.26, 1085, -0.3, 1290, -0.34, 1330, 0.22, 1440, 0.24, 1540, -0.38,
  1700, -0.48, 1800, -0.4, 1960, -0.46, 2080, -0.34, 2170, -0.06, 2260, 0.05, 2320, 0.3, 2430, 0.26, 2520, 0.06, 2620, 0.05];
function lean(s: number): number {
  let i = 0;
  while (i < LEAN.length - 4 && s > LEAN[i + 2]) i += 2;
  return LEAN[i + 1] + (LEAN[i + 3] - LEAN[i + 1]) * step((s - LEAN[i]) / (LEAN[i + 2] - LEAN[i]));
}

// ---- everything together ----------------------------------------------------------------------
class Land implements Ground {
  private readonly road: Road;
  private readonly grid = new Float32Array(N * N);
  private readonly mainAt = new Int16Array(N * N).fill(-1);
  private readonly branchAt = new Int16Array(N * N).fill(-1);
  private gy = 0; private gx = 0; private gz = 0;

  constructor(r: Road) {
    this.road = r;
    this.index(r.main, this.mainAt, 13);
    this.index(r.branch, this.branchAt, 9);
    this.bend();
  }

  /** For every cell the nearest sample of a centre line, as the start of the exact search. */
  private index(p: Path, out: Int16Array, reach: number): void {
    const best = new Float32Array(N * N).fill(reach * reach);
    const n = Math.ceil(reach / CELL);
    for (let i = 0; i <= p.count; i++) {
      const cx = Math.round((p.px[i] - FIELD.x0) / CELL), cz = Math.round((p.pz[i] - FIELD.z0) / CELL);
      for (let b = cz - n; b <= cz + n; b++) for (let a = cx - n; a <= cx + n; a++) {
        const dx = FIELD.x0 + a * CELL - p.px[i], dz = FIELD.z0 + b * CELL - p.pz[i], d = dx * dx + dz * dz, k = b * N + a;
        if (d < best[k]) { best[k] = d; out[k] = i; }
      }
    }
  }

  /** Fill the grid: nature, moved up or down around the road by what the road needs there. */
  private bend(): void {
    const pts: number[] = [];
    const add = (x: number, y: number, z: number, lx = 0, lz = 0) => pts.push(x, z, y - natural(x, z), lx, lz);
    const { main, branch, pad } = this.road;
    for (let i = 0; i < main.count; i += 6) {
      const t = lean(i * main.step); // rise towards the left normal
      add(main.px[i], main.h[i] - 0.12, main.pz[i], main.tz[i] * t, -main.tx[i] * t);
    }
    for (let i = 0; i <= branch.count; i += 6) add(branch.px[i], branch.h[i] - 0.08, branch.pz[i]);
    for (let a = -1; a <= 1.01; a += 0.25) for (let b = -1; b <= 1.01; b += 0.2) add(pad.x + a * pad.hx, pad.y - 0.1, pad.z + b * pad.hz);
    const p = Float64Array.from(pts), STEP = 2, M = (N - 1) / STEP + 1, move = new Float32Array(M * M);
    for (let j = 0; j < M; j++) for (let i = 0; i < M; i++) {
      const x = FIELD.x0 + i * CELL * STEP, z = FIELD.z0 + j * CELL * STEP;
      let sum = 0, w = 0, near = Infinity;
      for (let q = 0; q < p.length; q += 5) {
        const dx = x - p[q], dz = z - p[q + 1], d = dx * dx + dz * dz;
        if (d < near) near = d;
        const v = 1 / ((d + 6) * (d + 6));
        w += v; sum += v * (p[q + 2] + (dx * p[q + 3] + dz * p[q + 4]) / (1 + d / 2200));
      }
      const river = step((Math.abs(x - riverX(z)) - 32) / 40); // the river keeps its bed
      move[j * M + i] = (sum / w) * (1 - step((Math.sqrt(near) - 12) / 190)) * river;
    }
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const a = Math.min(M - 2, (i / STEP) | 0), b = Math.min(M - 2, (j / STEP) | 0), f = i / STEP - a, g = j / STEP - b, k = b * M + a;
      const m = (move[k] * (1 - f) + move[k + 1] * f) * (1 - g) + (move[k + M] * (1 - f) + move[k + M + 1] * f) * g;
      this.grid[j * N + i] = natural(FIELD.x0 + i * CELL, FIELD.z0 + j * CELL) + m;
    }
  }

  /** The grid as a quadratic B-spline: height and slopes are both continuous. */
  private land(x: number, z: number): void {
    const u = (x - FIELD.x0) / CELL, v = (z - FIELD.z0) / CELL;
    const i = Math.floor(u + 0.5), j = Math.floor(v + 0.5);
    if (i < 1 || j < 1 || i > N - 2 || j > N - 2) { // far outside: nobody rides there, slow but right
      this.gy = natural(x, z);
      this.gx = natural(x + 0.5, z) - natural(x - 0.5, z);
      this.gz = natural(x, z + 0.5) - natural(x, z - 0.5);
      return;
    }
    const a = u - i, b = v - j, g = this.grid;
    const a0 = 0.5 * (0.5 - a) * (0.5 - a), a1 = 0.75 - a * a, a2 = 0.5 * (0.5 + a) * (0.5 + a);
    const b0 = 0.5 * (0.5 - b) * (0.5 - b), b1 = 0.75 - b * b, b2 = 0.5 * (0.5 + b) * (0.5 + b);
    const da0 = a - 0.5, da1 = -2 * a, da2 = a + 0.5;
    const k = j * N + i, p = k - N, q = k + N;
    const r0 = a0 * g[p - 1] + a1 * g[p] + a2 * g[p + 1], r1 = a0 * g[k - 1] + a1 * g[k] + a2 * g[k + 1], r2 = a0 * g[q - 1] + a1 * g[q] + a2 * g[q + 1];
    this.gy = b0 * r0 + b1 * r1 + b2 * r2;
    this.gx = (b0 * (da0 * g[p - 1] + da1 * g[p] + da2 * g[p + 1]) + b1 * (da0 * g[k - 1] + da1 * g[k] + da2 * g[k + 1]) + b2 * (da0 * g[q - 1] + da1 * g[q] + da2 * g[q + 1])) / CELL;
    this.gz = ((b - 0.5) * r0 - 2 * b * r1 + (b + 0.5) * r2) / CELL;
  }

  sample(x: number, z: number, out: GroundHit): GroundHit {
    this.land(x, z);
    let y = this.gy, sx = this.gx, sz = this.gz;
    let made: Surface | null = null;
    let hard = 0, loose = 0; // how much of the asphalt's and the gravel's unevenness belongs here

    // Test pad: a rounded rectangle.
    const { pad, main, branch } = this.road;
    const ex = Math.abs(x - pad.x) - pad.hx, ez = Math.abs(z - pad.z) - pad.hz;
    if (ex < PAD_MELT && ez < PAD_MELT) {
      const qx = ex > 0 ? ex : 0, qz = ez > 0 ? ez : 0, d = Math.sqrt(qx * qx + qz * qz), t = d / PAD_MELT;
      if (t < 1) {
        const w = 1 - step(t), dw = d > 0 ? (-6 * t * (1 - t)) / PAD_MELT / d : 0, up = pad.y - y;
        sx = sx * (1 - w) + up * dw * qx * (x > pad.x ? 1 : -1);
        sz = sz * (1 - w) + up * dw * qz * (z > pad.z ? 1 : -1);
        y += up * w;
        hard = 1 - step(d / 1.2);
        loose = 1 - hard;
        if (d <= 0) made = 'asphalt'; else if (d < 4) made = 'gravel';
      }
    }

    const ci = Math.round((x - FIELD.x0) / CELL), cj = Math.round((z - FIELD.z0) / CELL);
    if (ci >= 0 && cj >= 0 && ci < N && cj < N) {
      const cell = cj * N + ci;
      const bi = this.branchAt[cell];
      if (bi >= 0) {
        branch.locate(x, z, bi);
        const px = x - branch.cx, pz = z - branch.cz, d = Math.sqrt(px * px + pz * pz), edge = 2.3 + BRANCH_EDGE, t = (d - edge) / BRANCH_MELT;
        if (t < 1) {
          // Rounded crown; two shallow wheel tracks would be ruts, so none in this milestone.
          const c = Math.sqrt(d * d + 1), g = branch.slope(branch.h, branch.g);
          const v = branch.height() - 0.025 * (c - 1), w = 1 - step(t), r = d > 1e-6 ? 1 / d : 0;
          const dw = t > 0 ? (-6 * t * (1 - t)) / BRANCH_MELT : 0, across = (-0.025 * d) / c;
          sx += (g * branch.dx + across * px * r - sx) * w + (v - y) * dw * px * r;
          sz += (g * branch.dz + across * pz * r - sz) * w + (v - y) * dw * pz * r;
          y += (v - y) * w;
          loose += (1 - loose) * w; hard *= 1 - w;
          if (d < 2.3 + BRANCH_EDGE) made = 'gravel';
        }
      }
      const mi = this.mainAt[cell];
      if (mi >= 0) {
        main.locate(x, z, mi);
        const o = main.offset, d = o < 0 ? -o : o, side = o < 0 ? -1 : 1;
        const half = main.cubic(main.half, main.dHalf), t = (d - half - SHOULDER) / MELT;
        if (t < 1) {
          const bank = main.cubic(main.bank, main.dBank);
          const tilt = Math.tan(bank), flat = 0.02 * (1 - (bank * bank) / (MAX_BANK * MAX_BANK));
          const c = Math.sqrt(o * o + 0.36), e = d - half;
          const drop = e <= 0 ? 0 : e < 0.4 ? (e * e) / 0.8 : e - 0.2; // the shoulder falls away a little more
          const v = main.height() - tilt * o - flat * (c - 0.6) - 0.03 * drop;
          const fall = 0.03 * (e <= 0 ? 0 : e < 0.4 ? e / 0.4 : 1);
          const across = -tilt - (flat * o) / c - side * fall;
          const k = main.lerp(main.k), turn = main.slope(main.bank, main.dBank), widen = main.slope(main.half, main.dHalf);
          const along = (main.slope(main.h, main.g) - turn * o + (0.04 * bank * turn * (c - 0.6)) / (MAX_BANK * MAX_BANK) + fall * widen) / (1 - k * o);
          const w = 1 - step(t), dw = t > 0 ? ((-6 * t * (1 - t)) / MELT) * side : 0;
          const lx = main.dz, lz = -main.dx; // to the left
          sx += (along * main.dx + across * lx - sx) * w + (v - y) * dw * lx;
          sz += (along * main.dz + across * lz - sz) * w + (v - y) * dw * lz;
          y += (v - y) * w;
          const s = 1 - step((e + 0.25) / 0.7);
          hard += (s - hard) * w; loose += (1 - s - loose) * w;
          if (e < 0) made = 'asphalt'; else if (e < SHOULDER) made = 'gravel';
        }
      }
    }
    const a = hard * AMP_ASPHALT;
    if (a > 0) { waves(ASPHALT, x, z); y += a * by; sx += a * bx; sz += a * bz; }
    const b = loose * AMP_GRAVEL + (1 - hard - loose) * AMP_LAND;
    if (b > 1e-5) { waves(LOOSE, x, z); y += b * by; sx += b * bx; sz += b * bz; }

    const l = 1 / Math.sqrt(1 + sx * sx + sz * sz);
    out.y = y; out.nx = -sx * l; out.ny = l; out.nz = -sz * l;
    out.surface = made ?? wild(x, z, l);
    return out;
  }
}

function wild(x: number, z: number, ny: number): Surface {
  if (ny < 0.8) return 'rock';
  if (Math.abs(x - riverX(z)) < 30) return 'gravel';
  const g = growth(x, z);
  return g > 0.5 ? 'grass' : ny < 0.9 ? 'gravel' : 'dirt';
}

export function createGround(): Ground { return new Land(road); }
