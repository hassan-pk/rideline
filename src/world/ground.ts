export type Surface = 'asphalt' | 'wet' | 'gravel' | 'dirt' | 'grass' | 'rock';
export interface GroundHit { y: number; nx: number; ny: number; nz: number; surface: Surface }
export interface Ground { sample(x: number, z: number, out: GroundHit): GroundHit }
