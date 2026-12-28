// The motorcycle. Two wheels in a line that stay up because they are ridden, not because they stand on four corners.
//
// The rider's wish is a bend (a curvature). A single-track vehicle can only follow it by leaning: tan(lean) = v2 * curvature / g.
// So the wish first becomes a lean, the lean takes time to build up, and only the lean that is really there bends the path.
// Below walking pace nothing holds it up but the rider: there the handlebar steers directly and the lean stays small.
// Front and rear stand on their own springs. Braking and driving push the load from one wheel to the other through the height of the
// centre of gravity, and each tyre can give no more than grip * load, sideways and lengthways together.
// No clock, no randomness, no graphics: the same input gives the same ride. It runs in Node (test/).
import type { Ground, GroundHit } from '../world/ground.ts';
import type { BikeSpec } from './bikes.ts';
import { SURFACES } from './surface.ts';

export const STEP = 1 / 120, G = 9.81;
/** Riders on a winding road were measured at up to 41 degrees of lean a second; whoever hurries does more, and a thumb on glass has no feel to wait with. The same for all bikes, so that they keep their differences. */
const HURRY = 1.4;
export interface Controls { /** 0..1 */ throttle: number; brake: number; rearBrake: number; /** -1 right .. 1 left */ steer: number; /** Manual gearbox only: one press. */ up: boolean; down: boolean }
export const NO_HANDS: Controls = { throttle: 0, brake: 0, rearBrake: 0, steer: 0, up: false, down: false };
export type Crash = 'slide' | 'hit' | 'landing';

const clamp = (v: number, a: number, b: number) => v < a ? a : v > b ? b : v;
const toward = (v: number, to: number, by: number) => v < to ? Math.min(to, v + by) : Math.max(to, v - by);
const smooth = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const hit = (): GroundHit => ({ y: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' });

export class Moto {
  spec: BikeSpec; ground: Ground;
  // Where it is. x and z: the point below the centre of gravity; y: height of the road-level line of the bike there.
  x = 0; y = 0; z = 0; vy = 0; /** Nose up, rad. */ pitch = 0; pitchRate = 0;
  /** Where it goes and, with a slide, where it points. Grows to the left. */ course = 0; /** The tail beside the course. */ slide = 0;
  /** Along the course, m/s. */ speed = 0; /** To the left, rad. */ lean = 0; leanRate = 0; /** Handlebar, to the left, rad. */ steer = 0;
  /** Of the path, 1/m. */ bend = 0;
  gear = 1; rpm = 0; throttle = 0; frontBrake = 0; rearBrake = 0; engineOn = true; auto = true; private shift = 0; private sinceShift = 9; private held = 0; private open = false; private down = false; /** Push of the flywheel when the clutch bites, N, and for how long still. */ private jerk = 0; private jerkFor = 0;
  /** Where the engine is in its cycle, 0..1, and the time ridden, s: for the shaking. */ phase = 0; time = 0; /** 0..1: metal on the road. */ touch = 0;
  /** Suspension: how far each spring is pressed, m. */ pressF = 0; pressR = 0; /** Road under each wheel one step ago: between two steps it rises smoothly, not in stairs. */ private oldF = 0; private oldR = 0;
  loadF = 0; loadR = 0; spinF = 0; spinR = 0; turnF = 0; turnR = 0;
  /** 0..1 and more: how much of each tyre's grip is used. */ usedF = 0; usedR = 0; /** Something slides. */ slipF = 0; slipR = 0;
  /** Assistance: no locked front wheel, no spinning rear wheel. */ abs = true; traction = true;
  readonly under = { f: hit(), r: hit(), c: hit() };
  /** Set when he falls; the game takes over from there. */ crashed: Crash | null = null; private loss = 0; private overF = 0; private ease = 1; private overR = 0; private air = 0; /** Events of the last step, for sound. */ shifted = 0; landed = 0;
  /** Longitudinal acceleration, for the rider's body and the camera. */ accel = 0; private sagF: number; private sagR: number;

  constructor(spec: BikeSpec, ground: Ground) {
    this.spec = spec; this.ground = ground; const s = spec;
    this.sagF = s.mass * G * s.cgX / s.wheelbase / s.springF; this.sagR = s.mass * G * (1 - s.cgX / s.wheelbase) / s.springR; this.rpm = s.idle;
  }
  get heading() { return this.course + this.slide; }
  get airborne() { return this.air > 0.08; }
  get slip() { return Math.max(this.slipF, this.slipR); }

  /** Upright and standing still, at a place. */
  place(x: number, z: number, heading: number) {
    this.x = x; this.z = z; this.course = heading; this.slide = this.speed = this.lean = this.leanRate = this.steer = this.bend = this.vy = this.pitchRate = this.throttle = this.accel = 0;
    this.gear = 1; this.rpm = this.spec.idle; this.crashed = null; this.loss = this.overF = this.overR = this.air = this.held = this.shift = this.jerk = this.jerkFor = this.touch = 0; this.open = false; this.spinF = this.spinR = this.slipF = this.slipR = 0;
    this.feel(); const { f, r } = this.under, L = this.spec.wheelbase, b = this.spec.cgX; this.pitch = Math.atan2(f.y - r.y, L); this.y = r.y + (f.y - r.y) * b / L; this.pressF = this.sagF; this.pressR = this.sagR; this.oldF = f.y; this.oldR = r.y;
  }
  /** What is under both wheels and under the middle. */
  private feel() {
    const h = this.heading, s = Math.sin(h), c = Math.cos(h), b = this.spec.cgX, a = this.spec.wheelbase - b;
    this.ground.sample(this.x + s * a, this.z + c * a, this.under.f); this.ground.sample(this.x - s * b, this.z - c * b, this.under.r); this.ground.sample(this.x, this.z, this.under.c);
  }
  torqueAt(rpm: number) {
    const t = this.spec.torque; if (rpm <= t[0][0]) return t[0][1];
    for (let i = 1; i < t.length; i++) if (rpm < t[i][0]) { const [a, p] = t[i - 1], [b, q] = t[i]; return p + (q - p) * (rpm - a) / (b - a); } return 0;
  }

  step(c: Controls) {
    if (this.crashed) return; const S = this.spec, dt = STEP, m = S.mass, L = S.wheelbase, b = S.cgX, a = L - b; this.shifted = this.landed = 0;
    this.feel(); const { f, r } = this.under, v = Math.abs(this.speed), onF = this.loadF > 1, onR = this.loadR > 1;
    const muF = S.grip * SURFACES[f.surface].grip, muR = S.grip * SURFACES[r.surface].grip, mu = Math.min(muF, muR);

    // ---- The hands. Nobody opens a throttle or squeezes a lever in no time.
    this.throttle = toward(this.throttle, clamp(c.throttle, 0, 1), dt * (c.throttle > this.throttle ? S.opens : 9));
    this.frontBrake = toward(this.frontBrake, clamp(c.brake, 0, 1), dt * (c.brake > this.frontBrake ? 5 : 12)); this.rearBrake = toward(this.rearBrake, clamp(Math.max(c.rearBrake, c.brake * 0.45), 0, 1), dt * 8);

    // ---- Bend: from the wish to the lean to the path.
    const v2 = Math.max(v * v, 0.01), grade = Math.cos(this.pitch);
    // The rider asks for no more than he trusts the road to hold, with something in hand for a brake or a gust of throttle.
    const side = Math.min(Math.tan(S.maxLean) * G, mu * G * grade * 0.84), tightest = Math.tan(S.lock) / L, most = Math.min(tightest, side / v2), want = clamp(c.steer, -1, 1) * most;
    const riding = smooth(2.2, 6.5, v), wantLean = Math.atan(v2 * want / G) * (this.airborne ? 0 : 1);
    if (!this.airborne) {
      // Fast wheels are gyroscopes: at speed the same bike falls into a bend more slowly.
      const w = (8.2 - 3.4 * smooth(8, 45, v)) * S.agility, fastest = HURRY / Math.hypot(1 / S.rollCap, S.gyro * v / 45);
      // The heavier the wheel and the faster it turns, the more push at the bar it takes: a heavy bike leans over slowly, and all bikes more slowly at speed.
      const rate = clamp((wantLean - this.lean) * w / 1.84, -fastest, fastest); this.leanRate += (rate - this.leanRate) * Math.min(1, 1.84 * w * dt);
    } else this.leanRate *= 1 - dt * 1.5;
    this.lean += this.leanRate * dt; this.touch = this.airborne ? 0 : clamp((Math.abs(this.lean) - S.scrape + 0.017) / 0.05, 0, 1);
    const byLean = G * Math.tan(this.lean) / v2, byBar = toward(this.bend, want, dt * 1.6);
    if (!this.airborne) this.bend = clamp(byBar + (byLean - byBar) * riding, -tightest, tightest); else this.bend *= 1 - dt * 3;
    // The bar shows what the wheel does, and for a moment the push the other way that starts every lean.
    this.steer += (clamp(Math.atan(L * this.bend) - this.leanRate * 0.035 * S.gyro / 1.6 * riding, -S.lock, S.lock) - this.steer) * Math.min(1, dt * 18);

    // ---- Gearbox and engine.
    const wheelRpm = v / S.wheelR * 60 / (2 * Math.PI); let ratio = S.gears[this.gear - 1]; this.sinceShift += dt; this.gears(c, wheelRpm);
    ratio = S.gears[this.gear - 1]; const joined = wheelRpm * ratio, shifting = this.shift > 0, /** Brake held at a standstill: the engine may be blipped. */ blip = v < 0.3 && this.frontBrake > 0.3 && this.throttle > 0.05, clutch = shifting || blip ? 0 : 1; this.shift = Math.max(0, this.shift - dt);
    // Pulling away the clutch slips: the engine holds revs that the wheel does not have yet.
    const span = S.redline - S.idle, launch = S.idle + (this.gear === 1 ? 0.34 : 0.12) * span * this.throttle, slips = joined < launch, target = Math.max(joined, launch), limit = S.torque[S.torque.length - 1][0];
    // The clutch bites after a change: what the flywheel turns too fast or too slowly goes into the wheel as a jerk.
    if (this.open && clutch && v > 2) { this.jerk = clamp(S.crank * (this.rpm - joined) * Math.PI / 30 / 0.12 * ratio / S.wheelR, -0.25 * m * G, 0.25 * m * G); this.jerkFor = 0.12; } this.open = shifting;
    if (clutch) this.rpm += (Math.max(S.idle, target) - this.rpm) * Math.min(1, dt * 22);
    else if (shifting && this.down) this.rpm += (this.rpm + 0.7 * (joined - this.rpm) - this.rpm) * Math.min(1, dt * 14); // a blip of the throttle for the lower gear
    else this.rpm += ((shifting ? 0 : this.torqueAt(this.rpm) * this.throttle) - S.engineBrake * (0.25 + 0.75 * this.rpm / S.redline)) / S.crank * 30 / Math.PI * dt; // free: only the flywheel holds against the gas
    this.rpm = clamp(this.rpm, S.idle * 0.92, limit); this.phase = (this.phase + this.rpm / 120 * dt) % 1; this.time += dt;
    const push = this.torqueAt(this.rpm) * this.throttle, hold = slips && v < 2 ? 0 : S.engineBrake * (0.25 + 0.75 * this.rpm / S.redline) * (1 - this.throttle);
    let drive = this.engineOn ? (push - hold) * ratio / S.wheelR * 0.93 * clutch : 0; if (this.jerkFor > 0) { this.jerkFor -= dt; drive += this.jerk; } if (hold > push && v < 0.6) drive *= v / 0.6;

    // ---- What the tyres can give. Sideways first: that keeps him up; what is left may drive or brake.
    const need = v2 * Math.abs(this.bend) * m, needF = need * b / L, needR = need * a / L, mostF = muF * this.loadF, mostR = muR * this.loadR * (1 - 0.12 * this.touch);
    const leftF = Math.sqrt(Math.max(0, mostF * mostF - needF * needF)), leftR = Math.sqrt(Math.max(0, mostR * mostR - needR * needR));
    let brakeF = this.frontBrake * S.frontBrake, brakeR = this.rearBrake * S.rearBrake; this.slipF = this.slipR = 0;
    // The rear wheel gets light under hard braking: the rider's fingers know, long before it lifts.
    if (this.loadR < 0.12 * m * G) brakeF *= clamp(this.loadR / (0.12 * m * G), 0.25, 1);
    if (brakeF > leftF * 0.96) { if (!this.abs && brakeF > leftF) this.slipF = 1; brakeF = leftF * (this.abs ? 0.96 : 0.8); }
    let rear = drive - brakeR; const pulled = c.rearBrake > 0.7 && brakeR > leftR * 0.9;
    if (rear < -leftR) { this.slipR = pulled ? 1 : 0.25; rear = -leftR * (pulled ? 0.8 : 0.96); } else if (rear > leftR * 0.97) { this.slipR = this.traction ? 0.3 : 1; rear = leftR * (this.traction ? 0.97 : 0.82); }
    // The front wheel comes up: the throttle hand gives in before he goes over.
    // In a bend it needs far more load to hold its line.
    const floor = Math.max(0.1 * m * G, this.traction ? needF / muF * 1.25 : 0); if (drive > 0 && rear > 0 && this.throttle > 0.1) { this.ease += (clamp(this.loadF / floor, 0.12, 1) - this.ease) * Math.min(1, dt * 12); rear *= this.ease; } else this.ease = 1;
    if (!onR) { rear = 0; brakeR = 0; } if (!onF) brakeF = 0;
    this.usedF = mostF > 1 ? Math.hypot(needF, brakeF) / mostF : 0; this.usedR = mostR > 1 ? Math.hypot(needR, rear) / mostR : 0;

    // ---- Along the road.
    const wind = 0.6 * S.drag * v * v, roll = (SURFACES[r.surface].roll * this.loadR + SURFACES[f.surface].roll * this.loadF) * Math.min(1, v), climb = m * G * Math.sin(this.pitch) * (onR || onF ? 1 : 0), scrub = this.slide * this.slide * m * 5;
    const dir = Math.sign(this.speed) || 1, before = this.speed; let pull = rear - brakeF * dir, resist = (wind + roll + scrub) * dir;
    if (dir < 0) pull = drive + brakeF + brakeR; // rolling back: everything pushes forward
    const force = pull - resist - climb; /* Wheels and flywheel must be turned faster too. */ const heavy = m + 1.2 / S.wheelR ** 2 + (clutch && !slips ? S.crank * ratio * ratio / S.wheelR ** 2 : 0); let next = this.speed + force / heavy * dt;
    if (before > 0 && next < 0 || before < 0 && next > 0) next = 0; if (before === 0 && next < 0 && this.throttle >= 0.05) next = 0; // his foot holds it until the clutch bites
    // Standing: brakes or feet hold him, also on a hill. Holding the brake pushes him slowly backwards, to get out of a corner.
    if (Math.abs(before) < 0.25 && this.throttle < 0.05) { this.held = c.brake > 0.5 ? this.held + dt : 0; next = this.held > 0.6 ? -1.1 : Math.abs(next) < 0.3 ? 0 : next; } else if (before < 0) { if (c.brake > 0.5 && this.throttle < 0.05) next = -1.1; else this.held = 0; }
    this.speed = next; this.accel += ((next - before) / dt - this.accel) * Math.min(1, dt * 14);

    // ---- Sideways too much: the path widens, the tail comes round, and if it lasts he is down.
    // A tyre does not let go in a blink: it has to roll a little until its force follows the load, so a small bump is no slide.
    const rolled = 1 - Math.exp(-dt * Math.max(4, v) / 1.6); this.overF += ((mostF > 1 ? Math.min(3, needF / mostF) : 0) - this.overF) * rolled; this.overR += ((mostR > 1 ? Math.min(3, Math.hypot(needR, Math.max(0, Math.abs(rear) - leftR * 0.9)) / mostR) : 0) - this.overR) * rolled;
    const { overF, overR } = this, held = Math.min(1, 1 / Math.max(overF, 0.001));
    const locked = pulled && onR ? (Math.sign(this.bend) || 0) * Math.min(1, Math.abs(this.bend) * 30) * 1.1 : 0, spin = !this.traction && this.slipR === 1 && rear > 0 ? Math.sign(this.lean) * 1.6 : 0;
    const out = overR > 1 ? Math.sign(this.bend) * Math.min(2.2, (overR - 1) * 4) : 0;
    this.slide += ((v > 2 ? locked + spin + out : 0) - this.slide * (this.slipR === 1 ? 1.4 : 5)) * dt; if (Math.abs(this.slide) > 0.04) this.slipR = Math.max(this.slipR, Math.min(1, Math.abs(this.slide) * 4)); if (overF > 1) this.slipF = Math.max(this.slipF, Math.min(1, (overF - 1) * 2));
    const over = Math.max(overF, overR) - 1.12; this.loss = over > 0 && v > 4 && !this.airborne ? this.loss + over * dt : Math.max(0, this.loss - dt * 0.6);
    if (this.slipF === 1 && Math.abs(this.lean) > 0.3 && brakeF > 100) this.loss += dt * 1.2;
    if (this.loss > 0.3 || Math.abs(this.slide) > 0.95) { this.crashed = 'slide'; return; }
    this.course += this.speed * this.bend * held * dt; this.x += Math.sin(this.course) * this.speed * dt; this.z += Math.cos(this.course) * this.speed * dt;

    // ---- Up and down: a beam on two springs, in two finer steps, so that a hard stop stays calm.
    for (let i = 1; i <= 2; i++) this.springs(dt / 2, rear - brakeF, i / 2, Math.max(0, rear)); this.oldF = f.y; this.oldR = r.y;
    const wheels = this.speed / S.wheelR; this.spinF += (((this.slipF === 1 && brakeF > 0) ? 0 : wheels) - this.spinF) * Math.min(1, dt * 30); this.spinR += ((pulled && this.slipR === 1 ? 0 : this.slipR === 1 && rear > 0 ? this.rpm / ratio * Math.PI / 30 : wheels) - this.spinR) * Math.min(1, dt * 30);
    this.turnF = (this.turnF + this.spinF * dt) % (2 * Math.PI); this.turnR = (this.turnR + this.spinR * dt) % (2 * Math.PI);
  }

  private springs(dt: number, along: number, part: number, drive: number) {
    const S = this.spec, { f, r } = this.under, roadF = this.oldF + (f.y - this.oldF) * part, roadR = this.oldR + (r.y - this.oldR) * part, b = S.cgX, a = S.wheelbase - b, sp = Math.sin(this.pitch), one = (ground: number, body: number, sag: number, old: number, k: number, c: number, travel: number) => {
      const press = clamp(ground - body + sag, -0.02, travel + 0.05), rate = (press - old) / dt; if (press <= 0) return [press, 0];
      // Compression is damped less than rebound, as in every fork; near the end of the travel the rubber stop comes in.
      const stop = press > travel ? (press - travel) * k * 12 : 0; return [press, Math.max(0, k * press + stop + clamp(rate, -3, 3) * c * (rate > 0 ? 0.75 : 1.25))];
    };
    const [pf, nf] = one(roadF, this.y + sp * a, this.sagF, this.pressF, S.springF, S.dampF, S.travelF), [pr, spring] = one(roadR, this.y - sp * b, this.sagR, this.pressR, S.springR, S.dampR, S.travelR);
    // The pull of chain or belt props the swingarm up: under gas the tail sinks less than the load would make it.
    const nr = spring > 0 ? spring + S.antiSquat * drive * S.cgY / S.wheelbase : 0;
    this.pressF = pf; this.pressR = pr; this.loadF = nf; this.loadR = nr;
    const flying = nf + nr < 1; if (flying) this.air += dt; else { if (this.air > 0.18) { this.landed = Math.max(this.landed, -this.vy); if (-this.vy > 9.5 || Math.abs(this.lean) > 0.7) this.crashed = 'landing'; } this.air = 0; }
    this.vy += ((nf + nr) / S.mass - G) * dt; this.y += this.vy * dt;
    this.pitchRate += ((nf * a - nr * b + (flying ? 0 : along * S.cgY)) / S.pitchInertia - this.pitchRate * (flying ? 1.2 : 0.4)) * dt; this.pitch += this.pitchRate * dt;
    // Never through the road, whatever happened.
    const low = Math.max(roadF - (this.y + sp * a), roadR - (this.y - sp * b)) - 0.22; if (low > 0) { this.y += low; if (this.vy < 0) this.vy *= 0.3; }
  }

  private gears(c: Controls, wheelRpm: number) {
    const S = this.spec, last = S.gears.length, to = (g: number) => { this.down = g < this.gear; this.gear = g; this.shift = S.shiftTime; this.sinceShift = 0; this.shifted = 1; };
    if (this.shift > 0) return; const now = wheelRpm * S.gears[this.gear - 1];
    if (!this.auto) { if (c.up && this.gear < last) to(this.gear + 1); else if (c.down && this.gear > 1 && wheelRpm * S.gears[this.gear - 2] < S.redline) to(this.gear - 1); return; }
    // Automatic: it changes up later the wider the throttle is, and down early under braking, so that the engine helps.
    const span = S.redline - S.idle, up = S.idle + span * (0.31 + 0.6 * this.throttle ** 1.6), down = S.idle + span * (0.1 + 0.27 * this.throttle + (this.frontBrake > 0.3 ? 0.12 : 0));
    if (this.gear < last && now > up && this.sinceShift > 0.45 && Math.abs(this.lean) < 0.75) to(this.gear + 1);
    else if (this.gear > 1 && now < down && this.sinceShift > 0.3 && wheelRpm * S.gears[this.gear - 2] < S.redline * 0.9) to(this.gear - 1);
  }
}
