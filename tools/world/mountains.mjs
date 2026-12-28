// Bakes the mountains around the valley: takes `natural` from the game itself, lets water and falling
// stones work on it, and writes heights, normals and a cover map into public/textures/world.
//   node tools/world/mountains.mjs [preview.png]
import sharp from 'sharp';
import { writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { FIELD, natural } from '../../src/world/ground.ts';

const N = 1024, SIZE = 14336, X0 = 250 - SIZE / 2, Z0 = 150 - SIZE / 2, C = SIZE / N;
const h = new Float32Array(N * N), first = new Float32Array(N * N), keep = new Float32Array(N * N), flow = new Float32Array(N * N), fill = new Float32Array(N * N);
const smooth = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));
for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
  const x = X0 + i * C, z = Z0 + j * C, k = j * N + i;
  h[k] = first[k] = natural(x, z);
  const cx = FIELD.x0 + FIELD.size / 2, cz = FIELD.z0 + FIELD.size / 2, r = FIELD.size / 2;
  keep[k] = smooth((Math.max(Math.abs(x - cx), Math.abs(z - cz)) - r - 30) / 500); // nothing changes where the game has its own ground
}
let seed = 1;
const rnd = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

function talus(rounds, limit) {
  const m = limit * C;
  for (let r = 0; r < rounds; r++) for (let j = 1; j < N - 1; j++) for (let i = 1; i < N - 1; i++) {
    const k = j * N + i; let low = k, d = 0;
    for (const q of [k - 1, k + 1, k - N, k + N]) if (h[k] - h[q] > d) { d = h[k] - h[q]; low = q; }
    if (d > m) { const v = (d - m) * 0.45 * keep[k]; h[k] -= v; h[low] += v; fill[low] += v; }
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
talus(30, 1.35);
rain(1_300_000);
talus(25, 1.15);
rain(350_000);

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
  const steep = 1 - 1 / l, sun = (sx * -0.55 + sz * -0.5) / l;
  let snow = smooth((h[k] - 900 + 330 * hollow - 260 * sun - 60 * Math.min(4, fill[k] * -0.02)) / 420) * smooth((0.50 + 0.10 * hollow - steep + 0.16 * smooth((h[k] - 1300) / 900)) / 0.12);
  n[k * 3] = 127.5 + 127.5 * (sx / l); n[k * 3 + 1] = 127.5 + 127.5 * (sz / l); n[k * 3 + 2] = 255 * snow;
  const lit = Math.max(0.12, (sx * -0.55 + 0.66 + sz * -0.5) / l) * 1.15, o = ((N - 1 - j) * N + (N - 1 - i)) * 3;
  const col = snow > 0.5 ? [235, 240, 248] : [140, 126, 110];
  for (let c = 0; c < 3; c++) prev[o + c] = Math.min(255, col[c] * lit);
}
await sharp(n, { raw: { width: N, height: N, channels: 3 } }).webp({ quality: 90, effort: 6 }).toFile('public/textures/world/mountains_n.webp');
if (process.argv[2]) await sharp(prev, { raw: { width: N, height: N, channels: 3 } }).png().toFile(process.argv[2]);
