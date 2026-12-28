// What should be heard for a given state of the ride. Pure arithmetic, no Web Audio: the Node tests run it.
import type { SoundSet } from './table.ts';

export type Surface = 'asphalt' | 'wet' | 'gravel' | 'dirt' | 'grass' | 'rock';
export interface RideState {
  rpm: number;
  /** 0..1 */ throttle: number;
  /** -1 (engine brakes) .. 1 (engine pulls) */ load: number;
  /** m/s */ speed: number;
  surface: Surface;
  /** 0..1 */ slip: number;
  airborne: boolean;
  /** 0..1, the bike lies on the road */ sliding: number;
  firstPerson: boolean;
  engineOn: boolean;
}

/** Neighbours melt only in the middle third of the way (in pitch) between them, so that no loop has to be bent far while it is heard. */
const ZONE = 0.35;

const clamp = (x: number, a = 0, b = 1) => x < a ? a : x > b ? b : x;
const smooth = (x: number, a: number, b: number) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };

/** The engine loops of one bike, ready for the mixer. The two rows (engine working, throttle closed) hold places in `names`; a loop may stand in both. */
export interface EngineMix { idle: number; redline: number; tone: number; names: string[]; rpm: number[]; pull: number[]; coast: number[] }
export function engineMix(set: SoundSet): EngineMix {
  const names = [...new Set([...set.pull, ...set.coast])], place = (n: string) => names.indexOf(n);
  return { idle: set.idle, redline: set.redline, tone: set.tone, names, rpm: names.map(n => set.clips[n].rpm!), pull: set.pull.map(place), coast: set.coast.map(place) };
}

function addRow(m: EngineMix, row: readonly number[], rpm: number, power: number, out: Float32Array): void {
  let i = 0;
  while (i < row.length - 2 && rpm > m.rpm[row[i + 1]]) i++;
  const a = m.rpm[row[i]], b = m.rpm[row[i + 1]];
  const t = clamp((Math.log(rpm / a) / Math.log(b / a) - 0.5) / ZONE + 0.5), s = Math.sin(t * Math.PI / 2) ** 2;
  out[row[i]] += power * (1 - s); out[row[i + 1]] += power * s;
}

/** Gain of every engine loop for these revs; the squares add up to 1. load -1..1 moves between the two rows. Playback speed of loop i is `bend(m, i, rpm)`. */
export function engineGains(m: EngineMix, rpm: number, load: number, out: Float32Array): void {
  out.fill(0);
  const pull = smooth(load, -0.45, 0.15), r = clamp(rpm, 300, 12000);
  addRow(m, m.pull, r, pull, out); addRow(m, m.coast, r, 1 - pull, out);
  for (let i = 0; i < out.length; i++) out[i] = Math.sqrt(out[i]);
}
export const bend = (m: EngineMix, i: number, rpm: number) => clamp(rpm / m.rpm[i], 0.7, 1.4);

export interface Levels {
  engine: number; /** Hz */ engineTone: number;
  asphalt: number; wet: number; gravel: number; skid: number; slide: number; wind: number; calm: number;
  roll: number; skidRate: number; slideRate: number; windRate: number;
}
export const newLevels = (): Levels => ({ engine: 0, engineTone: 1000, asphalt: 0, wet: 0, gravel: 0, skid: 0, slide: 0, wind: 0, calm: 0, roll: 1, skidRate: 1, slideRate: 1, windRate: 1 });

/** How the ground sounds: share of the asphalt, wet and gravel loops, squeal, scraping. */
const GROUND: Record<Surface, readonly [number, number, number, number, number]> = {
  asphalt: [1, 0, 0, 1, 1], wet: [0.6, 1, 0, 0.35, 0.8], gravel: [0.2, 0, 1, 0, 0.6], dirt: [0.3, 0, 0.55, 0, 0.4], grass: [0.2, 0, 0.3, 0, 0.25], rock: [0.6, 0, 0.35, 0.5, 1],
};

/** Levels (as gain) and playback speeds for everything but the choice of the engine loops. */
export function rideLevels(m: Pick<EngineMix, 'idle' | 'redline' | 'tone'>, s: RideState, out: Levels): Levels {
  const revs = clamp((s.rpm - m.idle) / (m.redline - m.idle)), gas = clamp(s.throttle), v = Math.max(0, s.speed), g = GROUND[s.surface], slip = clamp(s.slip), lying = clamp(s.sliding);
  // The loops are all equally loud; the bike gets louder with revs and much louder with the throttle.
  out.engine = s.engineOn ? (0.85 + 0.3 * revs + gas * (0.35 + 0.4 * revs)) * (s.firstPerson ? 0.85 : 1) : 0;
  out.engineTone = 1100 * m.tone * 2 ** (1.1 * revs + gas * (2.1 - 0.4 * revs)) * (s.firstPerson ? 0.55 : 1);
  const touch = s.airborne ? 0 : 1 - 0.8 * lying, roll = clamp(v / 32) ** 0.8 * touch, loose = 1 + 1.2 * slip;
  out.asphalt = 0.75 * roll * g[0]; out.wet = 0.8 * roll * g[1] * (1 + 0.5 * slip); out.gravel = clamp(0.95 * roll * g[2] * loose + 0.25 * g[2] * slip * touch, 0, 1.4);
  out.skid = 0.9 * smooth(slip, 0.12, 0.9) * g[3] * touch * (0.4 + 0.6 * clamp(v / 6));
  out.slide = 1.1 * lying * g[4] * (s.airborne ? 0 : 1) * clamp(v / 4);
  out.wind = 1.15 * clamp(v / 42, 0, 1.3) ** 1.7 * (s.firstPerson ? 1.6 : 1);
  out.calm = 0.8 * (1 - 0.8 * smooth(v, 2, 18)) * (s.engineOn ? 0.7 : 1);
  out.roll = 0.75 + 0.45 * clamp(v / 35, 0, 1.2); out.skidRate = 0.88 + 0.2 * clamp(v / 30) + 0.08 * slip; out.slideRate = 0.8 + 0.3 * clamp(v / 25); out.windRate = 0.85 + 0.3 * clamp(v / 42, 0, 1.2);
  return out;
}
