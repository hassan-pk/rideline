/** Verifies both rider files against docs/CONTRACT.md.  node assets-src/rider/check.mjs */
import fs from 'node:fs'; import path from 'node:path';
import { Matrix4, Quaternion, Vector3 } from 'three';

const dir = path.resolve(import.meta.dirname, '../../public/models');
const LIMB = ['shoulder', 'upper_arm', 'forearm', 'hand', 'fingers', 'thigh', 'shin', 'foot', 'toe'];
const NEED = ['hips', 'spine', 'chest', 'neck', 'head', ...['l', 'r'].flatMap((s) => LIMB.map((n) => `${n}_${s}`))];
const PARENT = { spine: 'hips', chest: 'spine', neck: 'chest', head: 'neck', shoulder: 'chest', upper_arm: 'shoulder', forearm: 'upper_arm', hand: 'forearm', fingers: 'hand', thumb: 'hand', thigh: 'hips', shin: 'thigh', foot: 'shin', toe: 'foot' };
// where each bone points to: the head of the next one, or a direction
const NEXT = { hips: 'spine', spine: 'chest', chest: 'neck', neck: 'head', shoulder: 'upper_arm', upper_arm: 'forearm', forearm: 'hand', hand: 'fingers', thigh: 'shin', shin: 'foot', foot: 'toe' };
const FILES = { 'rider.glb': { tris: 22000, mats: 6, bytes: 2.5 * 1024 * 1024, tex: 1024 }, 'rider_lod.glb': { tris: 3500, mats: 6, bytes: 1024 * 1024, tex: 1024 } };
const TYPES = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }, SIZE = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
let failed = 0, heads = {};

function imageSize(b) {
  if (b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  for (let i = 2; i < b.length;) { const m = b[i + 1], l = b.readUInt16BE(i + 2); if (m >= 0xc0 && m <= 0xc3) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)]; i += 2 + l; }
  return [0, 0];
}

for (const [file, max] of Object.entries(FILES)) {
  const ok = (name, good, note = '') => { if (!good) failed++; console.log(`${good ? 'ok  ' : 'FAIL'} ${file}: ${name}${note !== '' ? ` (${note})` : ''}`); };
  const buf = fs.readFileSync(path.join(dir, file)), n = buf.readUInt32LE(12), g = JSON.parse(buf.subarray(20, 20 + n)), bin = buf.subarray(28 + n);
  const read = (i) => {
    const a = g.accessors[i], v = g.bufferViews[a.bufferView], T = TYPES[a.componentType], k = SIZE[a.type], step = v.byteStride ?? k * T.BYTES_PER_ELEMENT, out = new Float64Array(a.count * k);
    const o = (v.byteOffset ?? 0) + (a.byteOffset ?? 0), max = a.normalized ? { 5121: 255, 5123: 65535, 5120: 127, 5122: 32767 }[a.componentType] : 1;
    for (let e = 0; e < a.count; e++) { const s = bin.subarray(o + e * step, o + e * step + k * T.BYTES_PER_ELEMENT), t = new T(new Uint8Array(s).buffer); for (let j = 0; j < k; j++) out[e * k + j] = t[j] / max; }
    return out;
  };
  ok('file size', buf.length <= max.bytes, `${(buf.length / 1024).toFixed(0)} KB`);
  ok('one skin, no animation', g.skins?.length === 1 && !g.animations?.length);
  ok('one skinned mesh', g.nodes.filter((x) => x.mesh !== undefined).length === 1 && g.nodes.some((x) => x.mesh !== undefined && x.skin === 0));
  const skin = g.skins[0], names = skin.joints.map((j) => g.nodes[j].name);
  ok('bone names', NEED.every((x) => names.includes(x)) && names.every((x) => NEED.includes(x) || /^thumb_[lr]$/.test(x)), `${names.length} bones`);
  const up = {}; g.nodes.forEach((x, i) => x.children?.forEach((c) => { up[c] = i; }));
  const world = (i) => { const x = g.nodes[i], m = x.matrix ? new Matrix4().fromArray(x.matrix) : new Matrix4().compose(new Vector3(...(x.translation ?? [0, 0, 0])), new Quaternion(...(x.rotation ?? [0, 0, 0, 1])), new Vector3(...(x.scale ?? [1, 1, 1]))); return up[i] === undefined ? m : world(up[i]).multiply(m); };
  const base = (x) => x.replace(/_[lr]$/, ''), side = (x) => x.match(/_[lr]$/)?.[0] ?? '', mid = new Set(['hips', 'spine', 'chest', 'neck', 'head']);
  const M = Object.fromEntries(skin.joints.map((j) => [g.nodes[j].name, world(j)])), at = (x) => new Vector3().setFromMatrixPosition(M[x]);
  ok('parents', names.every((x) => { const p = PARENT[base(x)]; return !p || g.nodes[up[skin.joints[names.indexOf(x)]]].name === (mid.has(p) ? p : p + side(x)); }));
  ok('no scale on bones or above', g.nodes.every((x) => !x.scale || x.scale.every((s) => Math.abs(s - 1) < 1e-5)));
  let worst = 0;
  for (const x of names) {
    const nx = NEXT[base(x)], y = new Vector3().setFromMatrixColumn(M[x], 1);
    const want = nx ? at(mid.has(nx) ? nx : nx + side(x)).sub(at(x)).normalize() : base(x) === 'head' ? new Vector3(0, 1, 0) : base(x) === 'toe' ? new Vector3(0, 0, 1) : null;
    if (want) worst = Math.max(worst, y.angleTo(want) * 180 / Math.PI);
  }
  ok('Y along every bone', worst < 2, `worst ${worst.toFixed(2)} degrees`);
  const ibm = read(skin.inverseBindMatrices); let bind = 0;
  names.forEach((x, i) => { const m = new Matrix4().fromArray([...ibm.subarray(i * 16, i * 16 + 16)]).multiply(M[x]).elements, id = new Matrix4().elements; for (let k = 0; k < 16; k++) bind = Math.max(bind, Math.abs(m[k] - id[k])); });
  ok('rest pose is the bind pose', bind < 1e-4, bind.toExponential(1));
  const lr = (x) => at(x + '_l').x > 0 && Math.abs(at(x + '_l').x + at(x + '_r').x) < 1e-5;
  ok('T-pose, +X is left', LIMB.every(lr) && Math.abs(at('hand_l').y - at('upper_arm_l').y) < .02 && Math.abs(at('foot_l').x - at('thigh_l').x) < .05);
  ok('faces +Z', at('toe_l').z > at('foot_l').z);
  const prims = g.meshes[0].primitives; let lostArea = 0, area = 0, tris = 0, wBad = 0, nBad = 0, thin = 0, sets = 0, lo = [9, 9, 9], hi = [-9, -9, -9];
  for (const p of prims) {
    const idx = read(p.indices), P = read(p.attributes.POSITION), N = read(p.attributes.NORMAL), W = read(p.attributes.WEIGHTS_0);
    tris += idx.length / 3; if (p.attributes.WEIGHTS_1 !== undefined) sets++;
    for (let i = 0; i < W.length; i += 4) if (Math.abs(W[i] + W[i + 1] + W[i + 2] + W[i + 3] - 1) > .01) wBad++;
    for (let i = 0; i < N.length; i += 3) { if (!(Math.abs(Math.hypot(N[i], N[i + 1], N[i + 2]) - 1) < .02)) nBad++; for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], P[i + k]); hi[k] = Math.max(hi[k], P[i + k]); } }
    if (p.attributes.TEXCOORD_0 !== undefined && g.materials[p.material].pbrMetallicRoughness?.baseColorTexture) {
      // a piece of skin without room in the texture shows as noise
      const U = read(p.attributes.TEXCOORD_0), l = [];
      for (let i = 0; i < idx.length; i += 3) { const [a, b, c] = [idx[i], idx[i + 1], idx[i + 2]], q = (x) => new Vector3(P[x * 3], P[x * 3 + 1], P[x * 3 + 2]); const A = q(b).sub(q(a)).cross(q(c).sub(q(a))).length(); l.push([A, Math.abs((U[b * 2] - U[a * 2]) * (U[c * 2 + 1] - U[a * 2 + 1]) - (U[b * 2 + 1] - U[a * 2 + 1]) * (U[c * 2] - U[a * 2])) / A]); }
      const m = l.map((x) => x[1]).sort((x, y) => x - y)[l.length >> 1]; for (const [A, k] of l) { area += A; if (k < m * .1) lostArea += A; }
    }
    const v = (i) => new Vector3(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]);
    for (let i = 0; i < idx.length; i += 3) { const a = v(idx[i]); if (v(idx[i + 1]).sub(a).cross(v(idx[i + 2]).sub(a)).length() < 1e-10) thin++; }
  }
  ok('triangles', tris <= max.tris, tris);
  ok('materials', g.materials.length <= max.mats && g.materials.some((m) => m.name === 'jacket'), g.materials.map((m) => m.name).join(', '));
  ok('at most 4 weights, sum 1', !sets && !wBad, wBad);
  ok('normals are unit length', !nBad, nBad);
  ok('whole surface has texture', lostArea / area < .01, `${(100 * lostArea / area).toFixed(2)} % without`);
  ok('no triangle without area', !thin, thin);
  ok('stands on the origin', Math.abs(lo[1]) < .005 && Math.abs(lo[0] + hi[0]) < .02, `height ${hi[1].toFixed(3)}, span ${(hi[0] - lo[0]).toFixed(3)}`);
  const sizes = (g.images ?? []).map((i) => { const v = g.bufferViews[i.bufferView]; return imageSize(bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength)); });
  ok('textures', sizes.every(([a, b]) => a <= max.tex && b <= max.tex && a > 0), sizes.map((s) => s.join('x')).join(' '));
  // both levels must have the same skeleton
  for (const x of names) { if (heads[x] && heads[x].distanceTo(at(x)) > 1e-5) ok(`same place in both files: ${x}`, false); heads[x] ??= at(x); }
}
console.log(failed ? `${failed} problem(s)` : 'all good'); process.exit(failed ? 1 : 0);
