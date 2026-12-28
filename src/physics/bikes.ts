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
  /** How far the rider lets it lean by himself, rad, and how quickly it falls into a bend. */ maxLean: number; agility: number; /** The most it can turn over in a second, rad/s, and how much the weight of its front wheel slows that at speed. */ rollCap: number; gyro: number;
  /** Turning weight of crank and flywheel, kg m2. */ crank: number; /** How fast the throttle opens, shares a second. */ opens: number;
  /** Lean at which metal touches the road, rad. */ scrape: number; /** Share of the squat that chain or belt holds up. */ antiSquat: number;
  /** Crank degrees from one firing to the next, together 720, and how strongly it shakes at idle, rad. */ beat: readonly number[]; shake: number;
  /** Greatest turn of the front wheel, rad. */ lock: number;
  /** How he sits: the back, rad forward (minus: leaning back); how far the knees and elbows point outwards. */ back: number; knees: number; elbows: number;
}
/** Sources and reasons for all numbers: docs/BIKE_RESEARCH.md. */
export const ADVENTURE: BikeSpec = {
  name: 'Ridgeline 700', mass: 300, wheelbase: 1.53, cgX: 0.71, cgY: 0.68, wheelR: 0.32, pitchInertia: 74,
  torque: [[800, 36], [2000, 48], [3500, 59], [5000, 64], [6500, 66], [7500, 63.5], [8900, 55], [9500, 45], [10000, 0]],
  idle: 1300, redline: 9800, gears: [16.8, 12.55, 9.64, 7.68, 6.44, 5.69], engineBrake: 14, shiftTime: 0.2,
  frontBrake: 2100, rearBrake: 1100, springF: 19000, springR: 23000, dampF: 1600, dampR: 1850, travelF: 0.21, travelR: 0.2,
  grip: 1.08, drag: 0.55, maxLean: 0.77, agility: 1, rollCap: 1.3, gyro: 1.6, crank: 0.024, opens: 4.5, scrape: 0.803, antiSquat: 0.5, beat: [270, 450], shake: 0.0017,
  lock: 0.62, back: 0.2, knees: 0.28, elbows: 1,
};
/** A classic for later: a long, low V-twin. It pulls from nothing, wants a firm hand to lean, and the pegs touch the road early. */
export const CHOPPER: BikeSpec = {
  name: 'Old Thunder', mass: 385, wheelbase: 1.8, cgX: 0.82, cgY: 0.56, wheelR: 0.325, pitchInertia: 135,
  torque: [[600, 82], [1200, 112], [2000, 128], [2800, 134], [3600, 128], [4500, 112], [5200, 92], [5700, 60], [6000, 0]],
  idle: 900, redline: 5500, gears: [9.6, 6.6, 4.9, 3.9, 3.25], engineBrake: 34, shiftTime: 0.4,
  frontBrake: 2350, rearBrake: 2050, springF: 27000, springR: 41000, dampF: 2300, dampR: 3000, travelF: 0.15, travelR: 0.09,
  grip: 1.0, drag: 0.72, maxLean: 0.56, agility: 0.8, rollCap: 0.85, gyro: 2.3, crank: 0.14, opens: 3.5, scrape: 0.541, antiSquat: 0.3, beat: [315, 405], shake: 0.0061,
  lock: 0.56, back: -0.04, knees: 0.45, elbows: 0.35,
};
/** The first bike: a modern power cruiser. Heavy and strong from below, but it leans willingly for its weight. */
export const CRUISER: BikeSpec = {
  name: 'Karakoram V2', mass: 345, wheelbase: 1.62, cgX: 0.77, cgY: 0.6, wheelR: 0.33, pitchInertia: 98,
  torque: [[700, 72], [1500, 102], [2500, 118], [3800, 124], [5200, 121], [6400, 109], [7400, 88], [7900, 45], [8200, 0]],
  idle: 1000, redline: 7600, gears: [11.6, 8.0, 6.1, 4.9, 4.1, 3.55], engineBrake: 27, shiftTime: 0.28,
  frontBrake: 2500, rearBrake: 1550, springF: 28000, springR: 37000, dampF: 2250, dampR: 2750, travelF: 0.13, travelR: 0.11,
  grip: 1.03, drag: 0.66, maxLean: 0.66, agility: 0.92, rollCap: 1.05, gyro: 2.1, crank: 0.07, opens: 4.5, scrape: 0.646, antiSquat: 0.3, beat: [285, 435], shake: 0.0035,
  lock: 0.58, back: 0.14, knees: 0.34, elbows: 0.75,
};
