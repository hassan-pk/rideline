// The riding bike against trees, rails, walls and stones: three circles along the bike against each shape, seen from above.
// A graze pushes it off and costs speed; a blow throws him.
import type { Obstacle } from '../world/obstacles.ts';
import type { Moto } from './moto.ts';
const CELL = 12, HARD = 5.2;
export class Collide {
  private grid = new Map<number, Obstacle[]>(); /** Of the last step: speed of the blow, m/s. */ graze = 0;
  constructor(list: readonly Obstacle[]) { for (const o of list) { const r = o.kind === 'box' ? Math.hypot(o.hx!, o.hz!) : o.r!; for (let i = Math.floor((o.x - r - 1) / CELL); i <= Math.floor((o.x + r + 1) / CELL); i++) for (let j = Math.floor((o.z - r - 1) / CELL); j <= Math.floor((o.z + r + 1) / CELL); j++) { const k = i * 65536 + j; let a = this.grid.get(k); if (!a) this.grid.set(k, a = []); a.push(o); } } }
  step(m: Moto) {
    this.graze = 0; if (m.crashed) return; const near = this.grid.get(Math.floor(m.x / CELL) * 65536 + Math.floor(m.z / CELL)); if (!near) return; const h = m.heading, s = Math.sin(h), c = Math.cos(h);
    for (const o of near) for (const [along, r] of [[0.95, 0.2], [0.25, 0.32], [-0.7, 0.2]] as const) {
      const px = m.x + s * along, pz = m.z + c * along, top = o.kind === 'box' ? o.y + o.hy! : o.y + o.h!; if (m.y > top - 0.1 || m.y + 1.2 < (o.kind === 'box' ? o.y - o.hy! : o.y)) continue; let nx: number, nz: number, deep: number;
      if (o.kind === 'capsule') { nx = px - o.x; nz = pz - o.z; const d = Math.hypot(nx, nz) || 0.001; deep = r + o.r! - d; nx /= d; nz /= d; }
      else { const cy = Math.cos(o.yaw ?? 0), sy = Math.sin(o.yaw ?? 0), dx = px - o.x, dz = pz - o.z, lx = dx * cy - dz * sy, lz = dx * sy + dz * cy, qx = Math.max(-o.hx!, Math.min(o.hx!, lx)), qz = Math.max(-o.hz!, Math.min(o.hz!, lz)); let ex = lx - qx, ez = lz - qz, d = Math.hypot(ex, ez); if (d < 1e-6) { const ax = o.hx! - Math.abs(lx), az = o.hz! - Math.abs(lz); if (ax < az) { ex = Math.sign(lx) || 1; ez = 0; deep = r + ax; } else { ex = 0; ez = Math.sign(lz) || 1; deep = r + az; } } else { deep = r - d; ex /= d; ez /= d; } nx = ex * cy + ez * sy; nz = -ex * sy + ez * cy; }
      if (deep <= 0) continue; m.x += nx * deep; m.z += nz * deep; const vx = Math.sin(m.course) * m.speed, vz = Math.cos(m.course) * m.speed, into = -(vx * nx + vz * nz); if (into <= 0) continue; if (into > this.graze) this.graze = into; if (into > HARD) { m.crashed = 'hit'; return; }
      // Along the rail it goes on, a little slower.
      const tx = vx + nx * into, tz = vz + nz * into, v = Math.hypot(tx, tz) * (1 - Math.min(0.3, into * 0.05)); if (v > 0.3 && m.speed > 0) { m.course = Math.atan2(tx, tz); m.speed = v; } else m.speed *= 0.2; m.leanRate += (nx * c - nz * s) * into * 0.25;
    }
  }
}
