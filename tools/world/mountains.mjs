// Bakes the mountains around the valley: takes `natural` from the game itself, lets water and falling
// stones work on it, and writes heights, normals and a cover map into public/textures/world.
//   node tools/world/mountains.mjs [preview.png]
import sharp from 'sharp';
import { writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { FIELD, natural, noise } from '../../src/world/ground.ts';

const SIZE = 14336, X0 = 250 - SIZE / 2, Z0 = 150 - SIZE / 2;
let N = 256, C = SIZE / N;
let h, keep, flow, fill;
const smooth = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));
/** Nothing changes where the game has its own ground. */
const free = (x, z) => smooth((Math.max(Math.abs(x - FIELD.x0 - FIELD.size / 2), Math.abs(z - FIELD.z0 - FIELD.size / 2)) - FIELD.size / 2 - 30) / 500);
/** Next finer grid: nature's shape plus what has been worn away so far. */
function refine(n) {
  const old = h, M = N, change = old && old.map((v, k) => v - natural(X0 + (k % M) * C, Z0 + Math.floor(k / M) * C));
  N = n; C = SIZE / N;
  h = new Float32Array(N * N); keep = new Float32Array(N * N); flow = new Float32Array(N * N); fill = new Float32Array(N * N);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const x = X0 + i * C, z = Z0 + j * C, k = j * N + i;
    keep[k] = free(x, z); h[k] = natural(x, z);
    if (change) {
      const u = Math.min(M - 1.001, (i * M) / N), v = Math.min(M - 1.001, (j * M) / N), a = u | 0, b = v | 0, p = u - a, q = v - b, o = b * M + a;
      h[k] += (change[o] * (1 - p) + change[o + 1] * p) * (1 - q) + (change[o + M] * (1 - p) + change[o + M + 1] * p) * q;
    }
  }
}
/** Broken rock: sharp small crests, more of them where it is high and steep. */
function crags(size, tall) {
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const x = X0 + i * C, z = Z0 + j * C, k = j * N + i;
    const r = 1 - Math.abs(noise(x / size, z / size) + 0.5 * noise(x / size * 2.1 + 9, z / size * 2.1)) * 1.4;
    h[k] += keep[k] * tall * (r - 0.4) * smooth((h[k] - 250) / 700);
  }
}
let seed = 1;
const rnd = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

/** Too steep slopes slide down, to all eight sides at once, so that the grid's directions do not show. */
function talus(rounds, limit) {
  const side = [[1, 1], [-1, 1], [N, 1], [-N, 1], [N + 1, 1.4142], [N - 1, 1.4142], [1 - N, 1.4142], [-1 - N, 1.4142]], move = new Float32Array(N * N);
  for (let r = 0; r < rounds; r++) {
    move.fill(0);
    for (let j = 1; j < N - 1; j++) for (let i = 1; i < N - 1; i++) {
      const k = j * N + i; let sum = 0, most = 0;
      for (const [o, l] of side) { const d = h[k] - h[k + o] - limit * C * l; if (d > 0) { sum += d; if (d > most) most = d; } }
      if (!sum) continue;
      const v = most * 0.5 * keep[k];
      move[k] -= v;
      for (const [o, l] of side) { const d = h[k] - h[k + o] - limit * C * l; if (d > 0) move[k + o] += (v * d) / sum; }
    }
    for (let k = 0; k < h.length; k++) h[k] += move[k];
  }
}
function rain(drops) {
  for (let n = 0; n < drops; n++) {
    let x = 2 + rnd() * (N - 5), z = 2 + rnd() * (N - 5), dx = 0, dz = 0, speed = 1, water = 1, load = 0;
    for (let life = 0; life < 70; life++) {
      const i = x | 0, j = z | 0, u = x - i, v = z - j, k = j * N + i;
      const a = h[k], b = h[k + 1], c = h[k + N], d = h[k + N + 1];
      const gx = ((b - a) * (1 - v) + (d - c) * v) / C, gz = ((c - a) * (1 - u) + (d - b) * u) / C;
      dx = dx * 0.25 - gx * 0.75; dz = dz * 0.25 - gz * 0.75;
      const l = Math.hypot(dx, dz); if (l < 1e-5) break;
      dx /= l; dz /= l;
      const y = (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
      x += dx; z += dz;
      if (x < 2 || z < 2 || x > N - 3 || z > N - 3) break;
      const i2 = x | 0, j2 = z | 0, p = x - i2, q = z - j2, k2 = j2 * N + i2;
      const drop = (h[k2] * (1 - p) + h[k2 + 1] * p) * (1 - q) + (h[k2 + N] * (1 - p) + h[k2 + N + 1] * p) * q - y;
      const room = Math.max(-drop / C, 0.02) * speed * water * 9;
      let move;
      if (load > room || drop > 0) move = drop > 0 ? Math.min(drop, load) : (load - room) * 0.25;
      else move = -Math.min((room - load) * 0.32, -drop);
      load -= move; move *= keep[k];
      h[k] += move * (1 - u) * (1 - v); h[k + 1] += move * u * (1 - v); h[k + N] += move * (1 - u) * v; h[k + N + 1] += move * u * v;
      if (move > 0) fill[k] += move * 0.5;
      flow[k] += water;
      speed = Math.min(6, Math.sqrt(Math.max(0, speed * speed - drop * 0.25))); water *= 0.975;
    }
  }
}
refine(256); talus(40, 1.0); rain(50_000); talus(10, 0.95);
refine(512); crags(420, 62); talus(20, 1.15); rain(120_000); talus(10, 1.1);
refine(1024); crags(150, 26); talus(12, 1.35); rain(220_000); talus(10, 1.3);

// Heights for the mesh, half the resolution, in decimetres.
const M = 512, out = new Uint16Array(M * M);
let low = Infinity, high = -Infinity;
for (const v of h) { low = Math.min(low, v); high = Math.max(high, v); }
for (let j = 0; j < M; j++) for (let i = 0; i < M; i++) out[j * M + i] = Math.round((h[2 * j * N + 2 * i] + 200) * 10);
// Differences between neighbours pack far better than the heights themselves.
const diff = new Uint16Array(M * M);
for (let j = 0; j < M; j++) for (let i = 0; i < M; i++) diff[j * M + i] = out[j * M + i] - (i ? out[j * M + i - 1] : j ? out[(j - 1) * M] : 0);
const split = Buffer.alloc(M * M * 2);
for (let i = 0; i < M * M; i++) { split[i] = diff[i] & 255; split[M * M + i] = diff[i] >> 8; }
console.log('low', low, 'high', high, 'packed', gzipSync(split).length >> 10, 'KB');
await sharp(split, { raw: { width: M, height: 2 * M, channels: 1 } }).webp({ lossless: true, effort: 6 }).toFile('public/textures/world/mountains_h.webp');

// Normal (x, z) and cover: B = snow. Second map would cost another texture, so rock/scree comes from slope and G of the detail.
const n = Buffer.alloc(N * N * 3), prev = Buffer.alloc(N * N * 3);
for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
  const k = j * N + i, at = (a, b) => h[Math.min(N - 1, Math.max(0, b)) * N + Math.min(N - 1, Math.max(0, a))];
  const sx = (at(i - 1, j) - at(i + 1, j)) / (2 * C), sz = (at(i, j - 1) - at(i, j + 1)) / (2 * C), l = Math.hypot(sx, sz, 1);
  let mean = 0; for (const [a, b] of [[4, 0], [-4, 0], [0, 4], [0, -4], [3, 3], [-3, 3], [3, -3], [-3, -3]]) mean += at(i + a, j + b) / 8;
  const hollow = Math.max(-1, Math.min(1, (mean - h[k]) / 22));
  // Snow lies high, in hollows and gullies, less on steep and on sunny sides, never on walls.
  const steep = 1 - 1 / l, sun = (sx * -0.7 + sz * -0.3) / l;
  let snow = smooth((h[k] - 900 + 330 * hollow - 260 * sun - 60 * Math.min(4, fill[k] * -0.02)) / 420) * smooth((0.50 + 0.10 * hollow - steep + 0.16 * smooth((h[k] - 1300) / 900)) / 0.12);
  // Snow lies smooth: its normals come from a wider neighbourhood.
  const wx = (at(i - 4, j) - at(i + 4, j)) / (8 * C), wz = (at(i, j - 4) - at(i, j + 4)) / (8 * C), wl = Math.hypot(wx, wz, 1);
  const ax = (sx / l) * (1 - 0.6 * snow) + (wx / wl) * 0.6 * snow, az = (sz / l) * (1 - 0.6 * snow) + (wz / wl) * 0.6 * snow;
  n[k * 3] = 127.5 + 127.5 * ax; n[k * 3 + 1] = 127.5 + 127.5 * az; n[k * 3 + 2] = 255 * snow;
  const lit = Math.max(0.12, (sx * -0.72 + 0.6 + sz * -0.3) / l) * 1.15, o = ((N - 1 - j) * N + (N - 1 - i)) * 3;
  const col = snow > 0.5 ? [235, 240, 248] : [140, 126, 110];
  for (let c = 0; c < 3; c++) prev[o + c] = Math.min(255, col[c] * lit);
}
await sharp(n, { raw: { width: N, height: N, channels: 3 } }).webp({ quality: 90, effort: 6 }).toFile('public/textures/world/mountains_n.webp');
if (process.argv[2]) await sharp(prev, { raw: { width: N, height: N, channels: 3 } }).png().toFile(process.argv[2]);
