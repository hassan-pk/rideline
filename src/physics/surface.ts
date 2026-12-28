import type { Surface } from '../world/ground.ts';
/** Share of the dry grip, and how much of the weight it costs to roll. */
export const SURFACES: Record<Surface, { grip: number; roll: number }> = {
  asphalt: { grip: 1, roll: 0.014 }, wet: { grip: 0.66, roll: 0.017 }, rock: { grip: 0.72, roll: 0.03 },
  gravel: { grip: 0.56, roll: 0.034 }, dirt: { grip: 0.6, roll: 0.04 }, grass: { grip: 0.44, roll: 0.065 },
};
