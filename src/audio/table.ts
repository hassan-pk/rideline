// Written by tools/audio/build.py. loop: where the repeating stretch lies in the file, in seconds; rpm: the revs it was cut at.
export interface Clip { loop?: [number, number]; rpm?: number }
/** The voice of one bike. pull and coast name its engine loops from low to high revs, for a working engine and for a closed throttle. */
export interface SoundSet { idle: number; redline: number; tone: number; pull: readonly string[]; coast: readonly string[]; clips: Record<string, Clip> }
export const SHARED: Record<string, Clip> = {
  amb_mountain: { loop: [0.12, 31.12] },
  amb_stream: { loop: [0.12, 25.12] },
  chassis_clunk: {},
  click_1: {},
  click_2: {},
  crash_1: {},
  crash_2: {},
  crash_3: {},
  pop_1: {},
  pop_2: {},
  pop_3: {},
  slide_road: { loop: [0.12, 2.57] },
  tyre_asphalt: { loop: [0.12, 8.62] },
  tyre_gravel: { loop: [0.12, 8.62] },
  tyre_skid: { loop: [0.12, 2.92] },
  tyre_wet: { loop: [0.12, 10.12] },
  wind_speed: { loop: [0.12, 11.62] },
};
export const SETS = {
  cruiser: {
    idle: 1000, redline: 7600, tone: 1.15,
    pull: ["pull_1100", "pull_1700", "pull_2300", "pull_3300", "pull_4400", "pull_5700", "pull_7000"],
    coast: ["pull_1100", "pull_1700", "coast_2300", "coast_3100", "coast_3900", "coast_5600"],
    clips: {
      coast_2300: { loop: [0.12, 2.937551], rpm: 2299.9 },
      coast_3100: { loop: [0.12, 2.442449], rpm: 3100.2 },
      coast_3900: { loop: [0.12, 2.889388], rpm: 3899.8 },
      coast_5600: { loop: [0.12, 2.82], rpm: 5600.0 },
      gear: {},
      pull_1100: { loop: [0.12, 4.047347], rpm: 1100.0 },
      pull_1700: { loop: [0.12, 6.967188], rpm: 1700.0 },
      pull_2300: { loop: [0.12, 4.763741], rpm: 2299.9 },
      pull_3300: { loop: [0.12, 2.738776], rpm: 3299.3 },
      pull_4400: { loop: [0.12, 2.820612], rpm: 4399.0 },
      pull_5700: { loop: [0.12, 2.771429], rpm: 5702.6 },
      pull_7000: { loop: [0.12, 2.742857], rpm: 7000.0 },
      start: {},
      stop: {},
    },
  },
  chopper: {
    idle: 900, redline: 5500, tone: 1,
    pull: ["pull_1000", "pull_1450", "pull_2150", "pull_3200", "pull_4300", "pull_5300"],
    coast: ["pull_1000", "pull_1450", "coast_2150", "coast_3200", "coast_4700"],
    clips: {
      coast_2150: { loop: [0.12, 3.133469], rpm: 2150.3 },
      coast_3200: { loop: [0.12, 2.820408], rpm: 3199.5 },
      coast_4700: { loop: [0.12, 2.877551], rpm: 4699.8 },
      gear: {},
      pull_1000: { loop: [0.12, 4.08], rpm: 1000.0 },
      pull_1450: { loop: [0.12, 3.678957], rpm: 1449.9 },
      pull_2150: { loop: [0.12, 2.519615], rpm: 2150.3 },
      pull_3200: { loop: [0.12, 2.820408], rpm: 3199.5 },
      pull_4300: { loop: [0.12, 2.883469], rpm: 4298.9 },
      pull_5300: { loop: [0.12, 2.767755], rpm: 5302.6 },
      start: {},
      stop: {},
    },
  },
} satisfies Record<string, SoundSet>;
export type SetName = keyof typeof SETS;
