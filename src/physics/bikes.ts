// What makes one motorcycle different from another. Numbers in SI units; the reasons are in docs/MOTORCYCLE_PHYSICS.md.
export interface BikeSpec {
  name: string; /** Bike and rider together, kg. */ mass: number; wheelbase: number;
  /** Centre of gravity: ahead of the rear axle, above the road. */ cgX: number; cgY: number;
  wheelR: number; /** Turning resistance about the cross axis, kg m2. */ pitchInertia: number;
  /** Newton metres over revs, straight lines between the points. */ torque: readonly (readonly [number, number])[];
  idle: number; redline: number; /** Engine turns for one turn of the rear wheel. */ gears: readonly number[];
  /** Newton metres that the closed throttle takes, at the red line. */ engineBrake: number; shiftTime: number;
  /** Greatest braking forces at the tyres, N. */ frontBrake: number; rearBrake: number;
  springF: number; springR: number; dampF: number; dampR: number; travelF: number; travelR: number;
  /** Tyre grip on dry asphalt; other surfaces are a share of it. */ grip: number; /** cd times area. */ drag: number;
  /** How far the rider lets it lean by himself, rad, and how quickly it falls into a bend. */ maxLean: number; agility: number;
  /** Greatest turn of the front wheel, rad. */ lock: number;
  /** How he sits: the back, rad forward (minus: leaning back); how far the knees and elbows point outwards. */ back: number; knees: number; elbows: number;
}
export const ADVENTURE: BikeSpec = {
  name: 'Ridgeline 700', mass: 300, wheelbase: 1.53, cgX: 0.74, cgY: 0.66, wheelR: 0.32, pitchInertia: 95,
  torque: [[800, 34], [2000, 48], [3500, 60], [5000, 66], [6500, 69], [7500, 66], [8500, 58], [9200, 44], [9600, 0]],
  idle: 1300, redline: 9000, gears: [16.6, 11.4, 8.7, 7.1, 6.05, 5.35], engineBrake: 17, shiftTime: 0.16,
  frontBrake: 2330, rearBrake: 1150, springF: 25000, springR: 29000, dampF: 1900, dampR: 2150, travelF: 0.19, travelR: 0.19,
  grip: 1.08, drag: 0.62, maxLean: 0.77, agility: 1, lock: 0.62, back: 0.2, knees: 0.28, elbows: 1,
};
/** A classic for later: a long, low V-twin. It pulls from nothing, wants a firm hand to lean, and the pegs touch the road early. */
export const CHOPPER: BikeSpec = {
  name: 'Old Thunder', mass: 385, wheelbase: 1.8, cgX: 0.82, cgY: 0.56, wheelR: 0.325, pitchInertia: 165,
  torque: [[600, 82], [1200, 112], [2000, 128], [2800, 134], [3600, 128], [4500, 112], [5200, 92], [5700, 60], [6000, 0]],
  idle: 900, redline: 5500, gears: [9.6, 6.6, 4.9, 3.9, 3.25], engineBrake: 34, shiftTime: 0.26,
  frontBrake: 2300, rearBrake: 2000, springF: 27000, springR: 41000, dampF: 2300, dampR: 3000, travelF: 0.15, travelR: 0.1,
  grip: 1.0, drag: 0.78, maxLean: 0.62, agility: 0.8, lock: 0.56, back: -0.04, knees: 0.45, elbows: 0.35,
};
/** The first bike: a modern power cruiser. Heavy and strong from below, but it leans willingly for its weight. */
export const CRUISER: BikeSpec = {
  name: 'Karakoram V2', mass: 315, wheelbase: 1.62, cgX: 0.76, cgY: 0.6, wheelR: 0.33, pitchInertia: 118,
  torque: [[700, 60], [1500, 82], [2500, 97], [3800, 104], [5200, 102], [6400, 92], [7400, 74], [7900, 40], [8200, 0]],
  idle: 1000, redline: 7600, gears: [12.4, 8.6, 6.5, 5.2, 4.35, 3.75], engineBrake: 27, shiftTime: 0.2,
  frontBrake: 2350, rearBrake: 1450, springF: 26000, springR: 33000, dampF: 2050, dampR: 2450, travelF: 0.14, travelR: 0.12,
  grip: 1.05, drag: 0.7, maxLean: 0.7, agility: 0.92, lock: 0.58, back: 0.14, knees: 0.34, elbows: 0.75,
};
