// Meshes of the land: chunks that get coarser away from the road, an exact strip along the road and the
// gravel branch (the coarse chunks dive under it), the mountains around, and the river.
import { BufferAttribute, BufferGeometry, Color, Group, Mesh, MeshStandardMaterial, type Material } from 'three';
import { FIELD, growth, MELT, noise, riverHalf, riverLevel, riverX, type Ground, type GroundHit } from './ground.ts';
import { image, pixels, type Pictures } from './materials.ts';
import type { Placement } from './placement.ts';
import { road, SHOULDER } from './road.ts';

export const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/**
 * Two versions of a piece of road: the exact one and, further than `reach`, a rough one.
 * `swap` is called with the camera's position.
 */
export class Pieces {
  private readonly list: { near: Mesh; far: Mesh; x: number; y: number; z: number; r: number }[] = [];
  add(near: Mesh, far: Mesh): void {
    near.geometry.computeBoundingSphere();
    const s = near.geometry.boundingSphere!;
    far.visible = false;
    this.list.push({ near, far, x: s.center.x, y: s.center.y, z: s.center.z, r: s.radius });
  }
  swap(x: number, y: number, z: number): void {
    for (const p of this.list) { const near = Math.hypot(x - p.x, y - p.y, z - p.z) - p.r < 130; p.near.visible = near; p.far.visible = !near; }
  }
}

/** Collects vertices; every mesh of the world is built through it. */
export class Builder {
  pos: number[] = []; nor: number[] = []; idx: number[] = [];
  extra: Record<string, { size: number; data: number[]; bytes?: boolean }> = {};
  get count() { return this.pos.length / 3; }
  vertex(x: number, y: number, z: number, nx: number, ny: number, nz: number): number {
    this.pos.push(x, y, z); this.nor.push(nx, ny, nz);
    return this.pos.length / 3 - 1;
  }
  put(name: string, bytes: boolean, ...v: number[]): void { (this.extra[name] ??= { size: v.length, data: [], bytes }).data.push(...v); }
  quad(a: number, b: number, c: number, d: number): void { this.idx.push(a, b, c, a, c, d); }
  geometry(): BufferGeometry {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(this.pos), 3));
    g.setAttribute('normal', new BufferAttribute(Int8Array.from(this.nor, (v) => Math.round(Math.max(-1, Math.min(1, v)) * 127)), 3, true));
    for (const [k, e] of Object.entries(this.extra)) {
      g.setAttribute(k, e.bytes ? new BufferAttribute(Uint8Array.from(e.data, (v) => Math.round(Math.max(0, Math.min(1, v)) * 255)), e.size, true) : new BufferAttribute(new Float32Array(e.data), e.size));
    }
    g.setIndex(this.count > 65535 ? new BufferAttribute(new Uint32Array(this.idx), 1) : new BufferAttribute(new Uint16Array(this.idx), 1));
    return g;
  }
}

/** Soft darkness on the ground under trees and rocks, in a coarse grid; it also stands in for shadows far away. */
export class Shade {
  private readonly cells = new Map<number, number[]>();
  private readonly list: number[] = [];
  constructor(p: Placement, sun: readonly number[]) {
    const lx = -sun[0] / sun[1], lz = -sun[2] / sun[1];
    const add = (x: number, z: number, r: number, power: number) => {
      const i = this.list.push(x, z, r, power) - 4;
      for (let a = Math.floor((x - r) / 16); a <= Math.floor((x + r) / 16); a++) for (let b = Math.floor((z - r) / 16); b <= Math.floor((z + r) / 16); b++) {
        const k = a * 4096 + b; let c = this.cells.get(k); if (!c) this.cells.set(k, c = []); c.push(i);
      }
    };
    for (const t of [...p.trees, ...p.farTrees]) { add(t.x, t.z, 1.2 + t.height * 0.2, 0.7); add(t.x + lx * t.height * 0.42, t.z + lz * t.height * 0.42, 1 + t.height * 0.26, 0.6); }
    for (const r of p.rocks) if (r.r > 0.6) add(r.x, r.z, r.r * 1.7, 0.8);
  }
  at(x: number, z: number): number {
    const c = this.cells.get(Math.floor(x / 16) * 4096 + Math.floor(z / 16));
    if (!c) return 0;
    let open = 1;
    for (const i of c) {
      const dx = x - this.list[i], dz = z - this.list[i + 1], r = this.list[i + 2], d = (dx * dx + dz * dz) / (r * r);
      if (d < 1) open *= 1 - this.list[i + 3] * (1 - d) * (1 - d);
    }
    return 1 - open;
  }
}

/** What covers the ground: grass, scree, gravel, shade. `made` = 0..1 how much it belongs to the road. */
export function cover(x: number, z: number, ny: number, made: number, shade: number, out: number[]): void {
  const u = Math.abs(x - riverX(z)), bank = 1 - smooth(22, 36, u + 5 * noise(x / 9, z / 9));
  const flat = smooth(0.80, 0.93, ny);
  const g = growth(x, z) * flat * (1 - bank);
  const scree = smooth(0.95, 0.84, ny) * 0.8 + smooth(0.15, 0.6, noise(x / 60 + 9, z / 60)) * 0.55;
  out[0] = g * (1 - made); out[1] = Math.min(1, Math.max(scree * (1 - made), bank)); out[2] = made; out[3] = shade;
}

const hit: GroundHit = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'dirt' };
const mix = [0, 0, 0, 0];

/** Distance from the loop's and the branch's outer edges, quickly, from a coarse table. */
function roadDistance(): (x: number, z: number) => number {
  const S = 1.5, n = Math.ceil(FIELD.size / S) + 1, R = 16, d = new Float32Array(n * n).fill(R);
  const stamp = (px: Float64Array, pz: Float64Array, edge: (i: number) => number) => {
    for (let i = 0; i < px.length; i++) {
      const e = edge(i), ci = Math.round((px[i] - FIELD.x0) / S), cj = Math.round((pz[i] - FIELD.z0) / S), r = Math.ceil((R + e) / S);
      for (let b = cj - r; b <= cj + r; b++) for (let a = ci - r; a <= ci + r; a++) {
        const v = Math.hypot(FIELD.x0 + a * S - px[i], FIELD.z0 + b * S - pz[i]) - e;
        if (v < d[b * n + a]) d[b * n + a] = v;
      }
    }
  };
  const { main, branch } = road;
  stamp(main.px, main.pz, (i) => main.half[i] + SHOULDER);
  stamp(branch.px, branch.pz, () => 2.7);
  return (x, z) => {
    const i = Math.round((x - FIELD.x0) / S), j = Math.round((z - FIELD.z0) / S);
    return i < 0 || j < 0 || i >= n || j >= n ? R : d[j * n + i];
  };
}

export function buildLand(ground: Ground, shade: Shade, material: Material, quality: number, pieces = new Pieces()): Group {
  const group = new Group(); group.name = 'land';
  const near = roadDistance(), { main, branch, pad } = road;
  const far = (x: number, z: number) => { // rough distance to the loop
    let d = Infinity;
    for (const p of [main, branch]) for (let i = 0; i < p.count; i += 8) d = Math.min(d, Math.hypot(x - p.px[i], z - p.pz[i]));
    return d;
  };
  const DIVE = 3.6;
  const finish = (b: Builder, name: string): Mesh => {
    const mesh = new Mesh(b.geometry(), material);
    mesh.receiveShadow = true; mesh.matrixAutoUpdate = false; mesh.name = name;
    group.add(mesh);
    return mesh;
  };
  const chunk = (b: Builder, x0: number, z0: number, size: number, cells: number, rough = false) => {
    const s = size / cells, n = cells + 1, base = b.count;
    let lowest = Infinity;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const x = x0 + i * s, z = z0 + j * s;
      ground.sample(x, z, hit);
      let y = hit.y;
      const d = near(x, z);
      if (rough) y -= d < 0.5 ? 1.4 : d < 5 ? 0.7 : 0;
      else if (d < DIVE) y -= d < 1.2 ? 3.2 : 1.6;
      else if (Math.abs(x - pad.x) < pad.hx && Math.abs(z - pad.z) < pad.hz) y -= 0.05;
      lowest = Math.min(lowest, y);
      b.vertex(x, y, z, hit.nx, hit.ny, hit.nz);
      const px = Math.max(0, Math.abs(x - pad.x) - pad.hx), pz = Math.max(0, Math.abs(z - pad.z) - pad.hz);
      cover(x, z, hit.ny, Math.max(1 - smooth(0.4, 2.6, d), 1 - smooth(2, 7, Math.hypot(px, pz))), shade.at(x, z), mix);
      b.put('mixes', true, mix[0], mix[1], mix[2], mix[3]);
    }
    for (let j = 0; j < cells; j++) for (let i = 0; i < cells; i++) {
      const k = base + j * n + i;
      // Split along the flatter diagonal.
      const f = Math.abs(b.pos[k * 3 + 1] - b.pos[(k + n + 1) * 3 + 1]) < Math.abs(b.pos[(k + 1) * 3 + 1] - b.pos[(k + n) * 3 + 1]);
      if (f) b.idx.push(k, k + n, k + n + 1, k, k + n + 1, k + 1); else b.idx.push(k, k + n, k + 1, k + 1, k + n, k + n + 1);
    }
    // A skirt hides the seams between fine and coarse chunks.
    const rim: number[] = [];
    for (let i = 0; i < cells; i++) rim.push(base + i);
    for (let j = 0; j < cells; j++) rim.push(base + j * n + cells);
    for (let i = cells; i > 0; i--) rim.push(base + cells * n + i);
    for (let j = cells; j > 0; j--) rim.push(base + j * n);
    const first = b.count, edge = size > 100 ? 4 : 1.2;
    for (const k of rim) {
      b.vertex(b.pos[k * 3], b.pos[k * 3 + 1] - edge, b.pos[k * 3 + 2], b.nor[k * 3], b.nor[k * 3 + 1], b.nor[k * 3 + 2]);
      const m = b.extra.mixes.data; b.put('mixes', true, m[k * 4], m[k * 4 + 1], m[k * 4 + 2], m[k * 4 + 3]);
    }
    for (let q = 0; q < rim.length; q++) { const r = (q + 1) % rim.length; b.quad(rim[q], rim[r], first + r, first + q); }
  };
  // Fine squares share a mesh of 150 m: a few more triangles out of view, far fewer draw calls.
  const split = (x: number, z: number, size: number, block?: Builder) => {
    const d = far(x + size / 2, z + size / 2) - size * 0.7071, b = block ?? (size <= 150 ? new Builder() : undefined);
    if (size > 300 || (size > 150 && d < 170) || (size > 75 && d < 40) || (size > 37.5 && d < 11)) {
      const h = size / 2;
      split(x, z, h, b); split(x + h, z, h, b); split(x, z + h, h, b); split(x + h, z + h, h, b);
      if (b && !block) {
        const far = new Builder();
        chunk(far, x, z, size, 20, true);
        pieces.add(finish(b, 'land fine'), finish(far, 'land rough'));
      }
    } else {
      const own = b ?? new Builder();
      chunk(own, x, z, size, size > 200 ? 18 : size > 100 ? 15 : size > 50 ? [7, 9, 9][quality] : 11);
      if (!block) finish(own, 'land');
    }
  };
  split(FIELD.x0, FIELD.z0, FIELD.size);

  // Strips along both roads, from under the asphalt outwards.
  const strip = (b: Builder, from: number, to: number, p: typeof main, side: number, outs: number[], edge: (i: number) => number, reach: number, skip = 1) => {
    const base = b.count; let row = -1;
    for (let i = from; ;) {
      const k = p.k[i], e = edge(i);
      const limit = k * side > 0.02 ? 1 / Math.abs(k) - 0.15 : Infinity; // not beyond the centre of a hairpin
      for (let a = 0; a < outs.length; a++) {
        const o = Math.min(limit, e + outs[a]) * side, x = p.px[i] + p.tz[i] * o, z = p.pz[i] - p.tx[i] * o;
        ground.sample(x, z, hit);
        let y = hit.y;
        if (a === outs.length - 1 && limit === Infinity) y -= 0.35;
        const other = p === main ? 0 : 1;
        if (other) { // the branch dives under the loop's asphalt
          const n = main.nearestSample(x, z), d = Math.hypot(x - main.px[n], z - main.pz[n]) - main.half[n];
          if (d < 0.2) y -= 0.12; else if (d < SHOULDER + MELT) y -= 0.012;
        } else if (outs[a] < 0) y -= 0.05;
        b.vertex(x, y, z, hit.nx, hit.ny, hit.nz);
        const n = 0.8 * noise(x / 2.3, z / 2.3);
        cover(x, z, hit.ny, hit.surface === 'asphalt' ? 1 : 1 - smooth(reach, reach + 1.6, outs[a] + n), shade.at(x, z), mix);
        if (other && outs[a] < 0) { // packed wheel tracks, loose stones between and beside them
          const o1 = 2.3 + outs[a], track = Math.max(0, 1 - Math.abs(o1 - 0.8) / 0.55);
          mix[2] = 1 - 0.62 * track;
        }
        b.put('mixes', true, mix[0], mix[1], mix[2], mix[3]);
      }
      const w = outs.length, r = (b.count - base) / w - 1;
      if (row >= 0) for (let a = 0; a < w - 1; a++) {
        const q = base + r * w + a, l = base + row * w + a;
        if (side > 0) b.quad(l, q, q + 1, l + 1); else b.quad(l, l + 1, q + 1, q);
      }
      row = r;
      if (i >= to) break;
      i = Math.min(to, i + p.stride(i) * skip);
    }
  };
  const LEN = 202, wide = quality === 0 ? [-0.12, 0.3, 1.2, 1.8, 2.5, 3.2, 3.8, 4.5, 6, 8.6] : [-0.12, 0.2, 0.6, 1.2, 1.5, 1.85, 2.25, 2.75, 3.2, 3.6, 3.95, 4.4, 5.3, 6.6, 8.6];
  for (let i = 0; i < main.count; i += LEN) {
    const b = new Builder();
    for (const side of [1, -1]) strip(b, i, Math.min(main.count, i + LEN), main, side, wide, (k) => main.half[k], SHOULDER - 0.1);
    const rough = new Builder();
    for (const side of [1, -1]) strip(rough, i, Math.min(main.count, i + LEN), main, side, [-0.12, 1.2, 2.75, 4.4, 8.6], (k) => main.half[k], SHOULDER - 0.1, 3);
    pieces.add(finish(b, 'verge'), finish(rough, 'verge far'));
  }
  const lane = new Builder();
  for (const side of [1, -1]) strip(lane, 0, branch.count, branch, side, [-2.3, -1.85, -1.5, -1.1, -0.6, 0, 0.4, 1.1, 1.9, 2.8, 4.2, 6.6], () => 2.3, 0.1);
  finish(lane, 'gravel road');
  return group;
}

export interface Heights { size: number; x0: number; z0: number; cell: number; data: Float32Array }
export async function loadMountains(): Promise<Heights> {
  const im = await image('mountains_h'), M = im.width, px = pixels(im), data = new Float32Array(M * M), n = M * M;
  for (let j = 0; j < M; j++) for (let i = 0; i < M; i++) {
    const k = j * M + i, d = px[k * 4] | (px[(k + n) * 4] << 8);
    data[k] = d + (i ? data[k - 1] : j ? data[k - M] : 0);
    if (data[k] > 65535) data[k] -= 65536;
  }
  for (let i = 0; i < n; i++) data[i] = data[i] / 10 - 200;
  return { size: M, x0: 250 - 7168, z0: 150 - 7168, cell: 28, data };
}

/** The mountains around, on rings that widen with distance. Inside the field they hide under the land. */
export function buildMountains(h: Heights, material: Material, quality: number): Group {
  const group = new Group(); group.name = 'mountains';
  const M = h.size, cx = 250, cz = 150, half = FIELD.size / 2;
  const at = (x: number, z: number) => {
    const u = Math.min(M - 1.001, Math.max(0, (x - h.x0) / h.cell)), v = Math.min(M - 1.001, Math.max(0, (z - h.z0) / h.cell));
    const i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * M + i, d = h.data;
    return (d[k] * (1 - a) + d[k + 1] * a) * (1 - b) + (d[k + M] * (1 - a) + d[k + M + 1] * a) * b;
  };
  const SECTORS = 8, per = [22, 38, 42][quality], rings = [30, 44, 48][quality];
  const radius = (r: number) => half - 25 + (r < 6 ? r * 12 : 72 + (6500 - 72) * Math.pow((r - 6) / (rings - 6), 1.45));
  for (let s = 0; s < SECTORS; s++) {
    const b = new Builder();
    for (let r = 0; r <= rings; r++) for (let i = 0; i <= per; i++) {
      const a = ((s + i / per) / SECTORS) * Math.PI * 2, c = Math.sin(a), d = Math.cos(a);
      // Squares near the field, circles far out.
      const R = radius(r), square = R / Math.max(Math.abs(c), Math.abs(d)), t = smooth(half, 2600, R), l = square * (1 - t) + R * t;
      const x = cx + c * l, z = cz + d * l;
      let y = at(x, z);
      if (R < half) y -= 14;
      const e = Math.max(14, l * 0.012), sx = (at(x - e, z) - at(x + e, z)) / (2 * e), sz = (at(x, z - e) - at(x, z + e)) / (2 * e), q = 1 / Math.hypot(sx, sz, 1);
      b.vertex(x, y, z, sx * q, q, sz * q);
    }
    for (let r = 0; r < rings; r++) for (let i = 0; i < per; i++) { const k = r * (per + 1) + i; b.quad(k, k + per + 1, k + per + 2, k + 1); }
    const mesh = new Mesh(b.geometry(), material);
    mesh.matrixAutoUpdate = false;
    group.add(mesh);
  }
  return group;
}

/** The river (and the pool it leaves beside the first bend): one flat sheet a little wider than the bed. */
export function buildRiver(ground: Ground, p: Pictures, time: { value: number }): Mesh {
  const b = new Builder(), S = 5, x0 = FIELD.x0, z0 = FIELD.z0 + 4, nz = Math.floor((FIELD.size - 8) / S);
  const id = new Map<number, number>();
  const depth = (x: number, z: number) => riverLevel(z) - ground.sample(x, z, hit).y;
  const vert = (i: number, j: number) => {
    const k = i * 1000 + j; let v = id.get(k);
    if (v === undefined) {
      const x = x0 + i * S, z = z0 + j * S;
      v = b.vertex(x, riverLevel(z), z, 0, 1, 0);
      const inRiver = Math.abs(x - riverX(z)) < riverHalf(z) + 16;
      b.put('deep', false, depth(x, z), inRiver ? 1 : 0.1);
      id.set(k, v);
    }
    return v;
  };
  for (let j = 0; j < nz; j++) for (let i = 0; i < 110; i++) {
    const x = x0 + i * S, z = z0 + j * S;
    let wet = false;
    for (const [a, c] of [[0, 0], [1, 0], [0, 1], [1, 1]]) if (depth(x + a * S, z + c * S) > 0) wet = true;
    if (wet) b.quad(vert(i, j), vert(i, j + 1), vert(i + 1, j + 1), vert(i + 1, j));
  }
  const m = new MeshStandardMaterial({ color: new Color().setRGB(0.055, 0.115, 0.112), roughness: 0.12, metalness: 0, transparent: true, envMapIntensity: 0.55 });
  m.name = 'water';
  m.onBeforeCompile = (s) => {
    s.uniforms.tMacro = { value: p.macro }; s.uniforms.time = time;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 deep; varying vec2 vDeep; varying vec3 vP;')
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvDeep = deep; vP = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vDeep; varying vec3 vP; uniform sampler2D tMacro; uniform float time;')
      .replace('#include <map_fragment>', `
float run = time * 1.1 * vDeep.y;
vec2 q = vP.xz * vec2(1.0, 0.55);
vec4 w1 = texture2D(tMacro, (q + vec2(0.3 * sin(time * 0.3), run)) / 5.1), w2 = texture2D(tMacro, (q.yx * 1.3 + vec2(run * 1.6, 2.0)) / 3.3);
vec4 w3 = texture2D(tMacro, (q + vec2(2.0, run * 1.3)) / 19.0);
float still = 0.25 + 0.75 * vDeep.y;
float foam = smoothstep(0.66, 0.84, w1.b * 0.5 + w2.g * 0.35 + w3.r * 0.35) * smoothstep(1.1, 0.35, vDeep.x) * vDeep.y;
foam = max(foam, 0.7 * smoothstep(0.16, 0.02, vDeep.x + 0.10 * (w1.r - 0.5)) * vDeep.y);
diffuseColor.rgb = mix(vec3(0.15, 0.21, 0.18), diffuseColor.rgb, smoothstep(0.1, 1.0, vDeep.x));
diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.75, 0.80, 0.80), foam);
diffuseColor.a = smoothstep(-0.02, 0.10, vDeep.x) * mix(0.72, 0.97, smoothstep(0.05, 0.7, vDeep.x));`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(0.10, 0.8, foam);')
      .replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix * vec4(normalize(vec3((w1.r + w2.r - 1.0) * 0.24 * still, 1.0, (w1.g + w2.b - 1.0) * 0.24 * still)), 0.0)).xyz);');
  };
  const mesh = new Mesh(b.geometry(), m);
  mesh.name = 'river'; mesh.receiveShadow = true;
  return mesh;
}
