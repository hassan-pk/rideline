// The test road: a closed loop, a gravel branch across its foot, and the flat test pad.
// Plan view is a polygon with a rounded corner at each point. Every corner is an arc with
// curvature easing in and out, so the steering never has to jump.
// Offsets across the road are positive to the left (the +X side when heading is 0).

export interface RoadPoint {
  /** Distance along the centre line, metres. */ s: number;
  x: number; y: number; z: number;
  /** Turn about Y; 0 looks along +Z, positive turns left. */ heading: number;
  /** 1/radius, positive in left bends. */ curvature: number;
  /** Rise per metre forward. */ grade: number;
  /** Radians, positive when the left side is lower (left bends). */ bank: number;
  halfWidth: number;
}
export interface RoadHit extends RoadPoint {
  /** Signed distance from the centre line, positive to the left. */ offset: number;
  /** Distance to the nearest centre point. */ distance: number;
}
export interface Placement { x: number; y: number; z: number; heading: number; s: number }

export const SHOULDER = 1.2;
const MAX_BANK = (4 * Math.PI) / 180;
const FINE = 0.05;

/** Corner: x, z, radius, length of the curvature ease on each side. */
type Corner = [number, number, number, number];

const LOOP: Corner[] = [
  [0, -170, 95, 45],
  [0, 420, 120, 55],
  [130, 545, 50, 26],
  [235, 505, 40, 22],
  [330, 575, 46, 24],
  [500, 535, 11, 12],
  [265, 405, 11, 12],
  [505, 330, 80, 36],
  [545, 190, 44, 24],
  [455, 105, 42, 24],
  [500, -15, 56, 28],
  [400, -140, 100, 45],
  [215, -150, 85, 40],
  [130, -290, 60, 30],
];

/** Grade along the loop: share of the length, grade. Smooth in between. */
const GRADES: [number, number][] = [
  [0, 0], [0.105, 0], [0.13, 0.02], [0.155, -0.015], [0.18, 0], [0.21, 0], [0.25, 0.04], [0.29, 0.015], [0.33, 0.055], [0.355, 0.085], [0.38, 0.085],
  [0.41, 0.03], [0.43, 0.035], [0.46, 0.085], [0.48, 0.08], [0.505, 0.03], [0.525, 0.03], [0.56, 0.055], [0.60, 0],
  [0.64, -0.045], [0.67, -0.06], [0.70, -0.045], [0.73, -0.065], [0.77, -0.085], [0.80, -0.07], [0.84, -0.055], [0.87, -0.07], [0.90, -0.06], [0.945, 0], [1, 0],
];

const smooth = (t: number) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));

interface Piece { len: number; k0: number; k1: number }

/** Smallest rounded corner: ease, arc, ease. Returns its pieces and the distance from the corner point to its ends. */
function corner(angle: number, radius: number, ease: number): { pieces: Piece[]; tangent: number } {
  const a = Math.abs(angle), k = Math.sign(angle) / radius;
  const e = Math.min(ease, a * radius); // an ease turns by half of what the arc would
  const arc = a * radius - e;
  const pieces = [{ len: e, k0: 0, k1: k }, { len: arc, k0: k, k1: k }, { len: e, k0: k, k1: 0 }];
  let x = 0, z = 0, h = 0;
  for (const p of pieces) {
    const n = Math.max(1, Math.ceil(p.len / FINE)), d = p.len / n;
    for (let i = 0; i < n; i++) {
      const mid = h + 0.5 * d * bend(p, (i + 0.25) / n);
      x += Math.sin(mid) * d; z += Math.cos(mid) * d;
      h += d * bend(p, (i + 0.5) / n);
    }
  }
  return { pieces, tangent: Math.hypot(x, z) / (2 * Math.cos(a / 2)) };
}
const bend = (p: Piece, t: number) => p.k0 + (p.k1 - p.k0) * smooth(t);

/** One centre line, sampled about every metre; between samples it is a cubic. */
export class Path {
  readonly closed: boolean;
  readonly length: number;
  readonly count: number;
  readonly step: number;
  readonly px: Float64Array; readonly pz: Float64Array;
  readonly tx: Float64Array; readonly tz: Float64Array;
  readonly k: Float64Array; readonly h: Float64Array; readonly g: Float64Array;
  readonly bank: Float64Array; readonly half: Float64Array;
  /** Change per metre of bank and half width. */
  readonly dBank: Float64Array; readonly dHalf: Float64Array;
  // Result of `locate`; plain fields, so that nothing is allocated.
  s = 0; offset = 0; i = 0; f = 0; cx = 0; cz = 0; dx = 0; dz = 1;

  constructor(corners: Corner[], closed: boolean, halfWidth: number, banked: boolean) {
    this.closed = closed;
    const pieces: Piece[] = [];
    const n = corners.length;
    const dir = (a: Corner, b: Corner) => Math.atan2(b[0] - a[0], b[1] - a[1]);
    const cut: { pieces: Piece[]; tangent: number }[] = [];
    for (let i = 0; i < n; i++) {
      if (!closed && (i === 0 || i === n - 1)) { cut.push({ pieces: [], tangent: 0 }); continue; }
      const h0 = dir(corners[(i + n - 1) % n], corners[i]), h1 = dir(corners[i], corners[(i + 1) % n]);
      cut.push(corner(Math.atan2(Math.sin(h1 - h0), Math.cos(h1 - h0)), corners[i][2], corners[i][3]));
    }
    const a = corners[0], b = corners[1];
    const h = dir(a, b);
    let x = a[0] + Math.sin(h) * cut[0].tangent, z = a[1] + Math.cos(h) * cut[0].tangent;
    for (let i = 0; i < (closed ? n : n - 1); i++) {
      const j = (i + 1) % n;
      const line = Math.hypot(corners[j][0] - corners[i][0], corners[j][1] - corners[i][1]) - cut[i].tangent - cut[j].tangent;
      if (line < 0) throw new Error(`road corner ${i} and ${j} overlap by ${(-line).toFixed(1)} m`);
      pieces.push({ len: line, k0: 0, k1: 0 }, ...cut[j].pieces);
    }
    this.length = pieces.reduce((q, p) => q + p.len, 0);
    this.count = Math.round(this.length);
    this.step = this.length / this.count;
    const size = this.count + 1;
    const make = () => new Float64Array(size);
    this.px = make(); this.pz = make(); this.tx = make(); this.tz = make();
    this.k = make(); this.h = make(); this.g = make(); this.bank = make(); this.half = make();
    this.dBank = make(); this.dHalf = make();
    // Integrate in small steps that end exactly on the samples.
    let pi = 0, inPiece = 0, head = h;
    const curv = (d: number) => { // curvature `d` metres ahead of the running position
      let q = inPiece + d, m = pi;
      while (m < pieces.length - 1 && q > pieces[m].len) { q -= pieces[m].len; m++; }
      const p = pieces[m];
      return p.len > 0 ? bend(p, q / p.len) : 0;
    };
    const sub = Math.ceil(this.step / FINE), d = this.step / sub;
    for (let i = 0; i < size; i++) {
      this.px[i] = x; this.pz[i] = z; this.tx[i] = Math.sin(head); this.tz[i] = Math.cos(head); this.k[i] = curv(0);
      for (let j = 0; j < sub; j++) {
        const mid = head + 0.5 * d * curv(d * 0.25);
        x += Math.sin(mid) * d; z += Math.cos(mid) * d;
        head += d * curv(d * 0.5);
        inPiece += d;
        while (pi < pieces.length - 1 && inPiece > pieces[pi].len) { inPiece -= pieces[pi].len; pi++; }
      }
    }
    // The rounding error of the sum (well below a millimetre a metre) is spread over the whole length.
    const ex = closed ? this.px[0] : corners[n - 1][0], ez = closed ? this.pz[0] : corners[n - 1][1];
    const rx = ex - this.px[size - 1], rz = ez - this.pz[size - 1];
    for (let i = 0; i < size; i++) {
      const f = i / (size - 1);
      this.px[i] += rx * f; this.pz[i] += rz * f;
      const q = this.k[i] * 60;
      this.bank[i] = banked ? (MAX_BANK * q) / Math.sqrt(1 + q * q) : 0;
      this.half[i] = halfWidth + (banked ? 1.1 * smooth((Math.abs(this.k[i]) - 0.035) / 0.045) : 0);
    }
    if (closed) for (const q of [this.tx, this.tz, this.k, this.bank, this.half]) q[size - 1] = q[0];
    for (let i = 0; i < size; i++) {
      const a = i > 0 ? i - 1 : closed ? size - 2 : 0, b = i < size - 1 ? i + 1 : closed ? 1 : i;
      this.dBank[i] = (this.bank[b] - this.bank[a]) / (2 * this.step);
      this.dHalf[i] = (this.half[b] - this.half[a]) / (2 * this.step);
    }
  }

  /** Heights from a list of [share of the length, grade]; a loop is closed by making the way down longer or shorter. */
  setGrades(list: [number, number][], y0: number): void {
    const at = (f: number) => {
      let i = 0;
      while (i < list.length - 2 && f > list[i + 1][0]) i++;
      const [a, ga] = list[i], [b, gb] = list[i + 1];
      return ga + (gb - ga) * smooth((f - a) / (b - a));
    };
    const fine = 8, d = this.step / fine;
    let up = 0, down = 0;
    for (let i = 0; i < this.count * fine; i++) {
      const g = at((i + 0.5) / (this.count * fine));
      if (g > 0) up += g; else down -= g;
    }
    const scale = this.closed ? up / down : 1;
    let y = y0;
    for (let i = 0; i <= this.count; i++) {
      const g = at(i / this.count);
      this.h[i] = y; this.g[i] = g < 0 ? g * scale : g;
      for (let j = 0; j < fine; j++) { const q = at((i + (j + 0.5) / fine) / this.count); y += d * (q < 0 ? q * scale : q); }
    }
    if (this.closed) { this.h[this.count] = this.h[0]; this.g[this.count] = this.g[0]; }
  }

  /** Smooth height between two ends with given grades (for the branch). */
  setEnds(y0: number, g0: number, y1: number, g1: number): void {
    const L = this.length;
    for (let i = 0; i <= this.count; i++) {
      const t = i / this.count, t2 = t * t, t3 = t2 * t;
      this.h[i] = (2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * L * g0 + (3 * t2 - 2 * t3) * y1 + (t3 - t2) * L * g1;
      this.g[i] = ((6 * t2 - 6 * t) * (y0 - y1)) / L + (3 * t2 - 4 * t + 1) * g0 + (3 * t2 - 2 * t) * g1;
    }
  }

  /** Centre line at distance s: sets i, f, cx, cz and the unit direction dx, dz. */
  at(s: number): void {
    const L = this.length;
    if (this.closed) { s %= L; if (s < 0) s += L; } else s = s < 0 ? 0 : s > L ? L : s;
    const st = this.step;
    let i = (s / st) | 0;
    if (i >= this.count) i = this.count - 1;
    const f = s / st - i, g = 1 - f, j = i + 1;
    const a = g * g * (1 + 2 * f), b = f * f * (3 - 2 * f), c = f * g * g * st, d = -f * f * g * st;
    const { px, pz, tx, tz } = this;
    this.cx = a * px[i] + b * px[j] + c * tx[i] + d * tx[j];
    this.cz = a * pz[i] + b * pz[j] + c * tz[i] + d * tz[j];
    const e = (6 * f * g) / st, u = g * (1 - 3 * f), v = f * (3 * f - 2);
    let qx = e * (px[j] - px[i]) + u * tx[i] + v * tx[j], qz = e * (pz[j] - pz[i]) + u * tz[i] + v * tz[j];
    const l = 1 / Math.sqrt(qx * qx + qz * qz);
    qx *= l; qz *= l;
    this.dx = qx; this.dz = qz; this.s = s; this.i = i; this.f = f;
  }

  /** Nearest centre point, searching from sample `i`. Sets s, offset and everything `at` sets. */
  locate(x: number, z: number, i: number): void {
    let s = i * this.step;
    for (let n = 0; n < 5; n++) {
      this.at(s);
      const ex = x - this.cx, ez = z - this.cz;
      const along = ex * this.dx + ez * this.dz;
      const off = ex * this.dz - ez * this.dx;
      this.offset = off;
      if (along < 1e-7 && along > -1e-7) return;
      const k = this.k[this.i] + (this.k[this.i + 1] - this.k[this.i]) * this.f;
      let w = 1 - k * off;
      if (w < 0.3) w = 0.3;
      let m = along / w;
      if (m > 6) m = 6; else if (m < -6) m = -6;
      s = this.s + m;
      if (!this.closed && (s < 0 || s > this.length)) { this.at(s); this.offset = (x - this.cx) * this.dz - (z - this.cz) * this.dx; return; }
    }
    this.at(s);
    this.offset = (x - this.cx) * this.dz - (z - this.cz) * this.dx;
  }

  /** Cubic through values `a` with slopes `b`, at the point set by `at`. */
  cubic(a: Float64Array, b: Float64Array): number {
    const i = this.i, j = i + 1, f = this.f, g = 1 - f, st = this.step;
    return g * g * (1 + 2 * f) * a[i] + f * f * (3 - 2 * f) * a[j] + f * g * g * st * b[i] - f * f * g * st * b[j];
  }
  /** Slope of the same cubic. */
  slope(a: Float64Array, b: Float64Array): number {
    const i = this.i, j = i + 1, f = this.f, g = 1 - f;
    return ((6 * f * g) / this.step) * (a[j] - a[i]) + g * (1 - 3 * f) * b[i] + f * (3 * f - 2) * b[j];
  }
  height(): number { return this.cubic(this.h, this.g); }
  /** How many samples a mesh may skip from sample i on without leaving the profile by more than some millimetres. */
  stride(i: number): number {
    const k = Math.abs(this.k[i]);
    let b = 0, g = 0;
    for (let j = i; j < Math.min(this.count, i + 3); j++) { b = Math.max(b, Math.abs(this.dBank[j + 1] - this.dBank[j])); g = Math.max(g, Math.abs(this.dHalf[j + 1] - this.dHalf[j])); }
    return k > 0.03 || b > 0.0008 || g > 0.01 ? 1 : k > 0.012 || b > 0.0002 ? 2 : 3;
  }
  lerp(a: Float64Array): number { return a[this.i] + (a[this.i + 1] - a[this.i]) * this.f; }

  /** Slow search for the nearest sample, for set-up and rare calls. */
  nearestSample(x: number, z: number): number {
    let best = 0, bd = Infinity;
    for (let i = 0; i <= this.count; i++) {
      const dx = x - this.px[i], dz = z - this.pz[i], d = dx * dx + dz * dz;
      if (d < bd) { bd = d; best = i; }
    }
    return best;
  }

  point(s: number): RoadPoint {
    this.at(s);
    return {
      s: this.s, x: this.cx, y: this.height(), z: this.cz, heading: Math.atan2(this.dx, this.dz),
      curvature: this.lerp(this.k), grade: this.lerp(this.g), bank: this.cubic(this.bank, this.dBank), halfWidth: this.cubic(this.half, this.dHalf),
    };
  }
}

export interface Pad { x: number; y: number; z: number; /** half sizes */ hx: number; hz: number }

export class Road {
  readonly main = new Path(LOOP, true, 3.25, true);
  readonly branch: Path;
  /** The flat asphalt area for tests; its long side is parallel to Z. */
  readonly pad: Pad;
  readonly length: number;
  /** A good place to begin: on the straight, left lane, looking along the road. */
  readonly start: Placement;

  constructor() {
    this.main.setGrades(GRADES, 0);
    this.length = this.main.length;
    const a = this.main.point(BRANCH[0]), b = this.main.point(BRANCH[1]);
    this.branch = new Path([[a.x, a.z, 0, 0], ...BRANCH_CORNERS, [b.x, b.z, 0, 0]], false, 2.3, false);
    this.branch.setEnds(a.y, a.grade, b.y, 0);
    this.pad = { x: 8 + 30, y: 0, z: 90, hx: 30, hz: 45 };
    this.start = this.placeAt(this.main.nearestSample(0, 0) * this.main.step);
  }
  at(s: number): RoadPoint { return this.main.point(s); }

  /** Position of a point beside the centre line, on the road plane (without crown). */
  private placeAt(s: number): Placement {
    const p = this.main.point(s), o = p.halfWidth * 0.5;
    return { x: p.x + Math.cos(p.heading) * o, y: p.y - Math.tan(p.bank) * o, z: p.z - Math.sin(p.heading) * o, heading: p.heading, s: p.s };
  }
  nearest(x: number, z: number): RoadHit {
    const m = this.main;
    m.locate(x, z, m.nearestSample(x, z));
    const offset = m.offset, distance = Math.hypot(x - m.cx, z - m.cz);
    return { ...m.point(m.s), offset, distance };
  }
  /** Where to stand a fallen bike up again: the middle of the left lane, looking along the loop. */
  toRoad(x: number, z: number): Placement { return this.placeAt(this.nearest(x, z).s); }
}

/** The gravel branch: distances on the loop where it leaves and joins, and its corners. */
const BRANCH: [number, number] = [2205, 62];
const BRANCH_CORNERS: Corner[] = [[160, -129, 90, 25], [32, -122, 26, 12]];

export const road = new Road();
