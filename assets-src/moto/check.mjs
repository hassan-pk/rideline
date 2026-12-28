// node check.mjs <bike>: does the model keep docs/CONTRACT.md? Reads both GLB files and the measures in ../<bike>/spec.json.
import { readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { KHRONOS_EXTENSIONS } from '@gltf-transform/extensions';
import { Matrix4, Quaternion, Vector3 } from 'three';

const here = path.dirname(fileURLToPath(import.meta.url));
const bike = process.argv[2] ?? 'bike';
const spec = JSON.parse(readFileSync(path.join(here, '..', bike, 'spec.json')));
const io = new NodeIO().registerExtensions(KHRONOS_EXTENSIONS);
let failed = 0;
const test = (good, text) => {
  if (!good) failed++;
  console.log(`${good ? 'ok  ' : 'FAIL'} ${text}`);
};
const near = (a, b, tol) => a.every((x, i) => Math.abs(x - b[i]) <= tol);
const show = (a) => a.map((x) => x.toFixed(3)).join(', ');
const parents = { frame: 'bike', steer: 'frame', fork_lower: 'steer', wheel_front: 'fork_lower', swingarm: 'frame', wheel_rear: 'swingarm', lever_clutch: 'steer', lever_brake: 'steer', grip_l: 'steer', grip_r: 'steer', peg_l: 'frame', peg_r: 'frame', seat: 'frame', eye: 'frame', light_front: null, exhaust_end: 'frame' };
const materials = ['paint', 'glass', 'mirror', 'headlight', 'taillight', 'indicator_l', 'indicator_r', 'dash_screen'];

for (const lod of [false, true]) {
  const file = path.join(here, '../../public/models', `${bike}${lod ? '_lod' : ''}.glb`);
  console.log(`\n${path.basename(file)}`);
  const root = (await io.read(file)).getRoot();
  const nodes = new Map(root.listNodes().map((n) => [n.getName(), n]));
  const world = (n) => new Matrix4().fromArray(n.getWorldMatrix());
  const at = (name) => new Vector3().setFromMatrixPosition(world(nodes.get(name))).toArray();
  const axis = (name, i) => new Vector3().setFromMatrixColumn(world(nodes.get(name)), i).toArray();
  const missing = ['bike', ...Object.keys(parents)].filter((n) => !nodes.has(n));
  test(!missing.length, `all nodes${missing.length ? `, missing: ${missing}` : ''}`);
  if (missing.length) continue;
  const wrong = Object.entries(parents).filter(([n, p]) => p && nodes.get(n).getParentNode()?.getName() !== p).map(([n]) => n);
  test(!wrong.length, `parents ${wrong}`);
  test([...nodes.values()].every((n) => near(n.getWorldScale(), [1, 1, 1], 1e-4)), 'no scale on any node');
  test(near(at('wheel_front'), spec.axle_f, 0.001), `front axle ${show(at('wheel_front'))}`);
  test(near(at('wheel_rear'), spec.axle_r, 0.001), `rear axle ${show(at('wheel_rear'))}`);
  const a = (spec.rake * Math.PI) / 180;
  const up = [0, Math.cos(a), -Math.sin(a)];
  test(near(axis('steer', 1), up, 0.001) && near(axis('fork_lower', 1), up, 0.001), `steer and fork_lower: local Y is the steering axis at ${spec.rake} degrees`);
  for (const n of ['wheel_front', 'wheel_rear', 'swingarm']) test(near(axis(n, 0), [1, 0, 0], 0.001), `${n}: local X is the bike's X`);
  test(near(axis('grip_l', 0), [1, 0, 0], 0.55) && near(axis('grip_r', 0), [-1, 0, 0], 0.55), `grips point outwards: ${show(axis('grip_l', 0))} / ${show(axis('grip_r', 0))}`);
  test(near(axis('light_front', 2), [0, 0, 1], 0.1), 'light_front: Z along the beam');
  for (const [n, p] of Object.entries(spec.points)) test(near(at(n), p, 0.045), `${n} ${show(at(n))} (asked for ${p})`);

  let tris = 0;
  let calls = 0;
  const box = [[1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]];
  const below = (n, top) => { for (let p = n; p; p = p.getParentNode()) if (p.getName() === top) return true; return false; };
  const points = (top) => {
    const out = [];
    const inv = world(nodes.get(top)).invert();
    for (const n of nodes.values()) {
      if (!n.getMesh() || !below(n, top)) continue;
      const m = inv.clone().multiply(world(n));
      for (const p of n.getMesh().listPrimitives()) {
        const v = p.getAttribute('POSITION');
        for (let i = 0; i < v.getCount(); i++) out.push(new Vector3(...v.getElement(i, [])).applyMatrix4(m));
      }
    }
    return out;
  };
  for (const n of nodes.values()) for (const p of n.getMesh()?.listPrimitives() ?? []) { tris += p.getIndices().getCount() / 3; calls++; }
  for (const v of points('bike')) v.toArray().forEach((x, i) => { box[0][i] = Math.min(box[0][i], x); box[1][i] = Math.max(box[1][i], x); });
  test(tris <= (lod ? 6000 : 60000), `${tris} triangles`);
  console.log(`     ${calls} meshes; box ${show(box[0])} to ${show(box[1])}, length ${(box[1][2] - box[0][2]).toFixed(2)}`);
  test(box[0][1] > -0.006, `nothing below the ground (${box[0][1].toFixed(3)})`);

  // Turn each wheel about local X: its outline must stay round about the pivot, and centred.
  for (const [n, r] of [['wheel_front', spec.radius_f], ['wheel_rear', spec.radius_r]]) {
    const pts = points(n);
    const worst = [];
    for (let k = 0; k < 24; k++) {
      const q = new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), (k * Math.PI) / 12 + 0.05);
      let low = 0;
      for (const p of pts) low = Math.min(low, p.clone().applyQuaternion(q).y);
      worst.push(-low);
    }
    const lo = Math.min(...worst);
    const hi = Math.max(...worst);
    test(hi - lo < (lod ? 0.008 : 0.004) && Math.abs(hi - r) < 0.006, `${n}: radius ${lo.toFixed(4)} to ${hi.toFixed(4)} through one turn`);
  }
  const mats = root.listMaterials().map((m) => m.getName());
  test(mats.length <= 12, `${mats.length} materials: ${mats.join(' ')}`);
  const lost = materials.filter((m) => !mats.includes(m));
  test(!lost.length, `materials the game changes ${lost.length ? `, missing: ${lost}` : ''}`);
  const dash = nodes.get('dash_screen')?.getMesh()?.listPrimitives()[0];
  if (dash) {
    // Upright for the rider: V grows downwards in glTF, so the higher corners have V = 0; U grows to the rider's right (-X).
    const m = world(nodes.get('dash_screen'));
    const uv = dash.getAttribute('TEXCOORD_0');
    const c = [...Array(uv.getCount()).keys()].map((i) => ({ p: new Vector3(...dash.getAttribute('POSITION').getElement(i, [])).applyMatrix4(m), uv: uv.getElement(i, []) }));
    const mean = (f, k) => c.filter(f).reduce((s, q) => s + q.p.getComponent(k), 0) / c.filter(f).length;
    test(mean((q) => q.uv[0] > 0.9, 0) < mean((q) => q.uv[0] < 0.1, 0) && mean((q) => q.uv[1] < 0.1, 2) > mean((q) => q.uv[1] > 0.9, 2) - 0.02, 'dash_screen: UV upright for the rider');
  } else test(false, 'dash_screen mesh');
  const big = root.listTextures().map((t) => t.getSize()).filter((s) => Math.max(...s) > 1024);
  test(!big.length, 'textures at most 1024');
  const mb = statSync(file).size / 1e6;
  test(mb < 3, `${mb.toFixed(2)} MB`);
}
console.log(failed ? `\n${failed} FAILED` : '\nall fine');
process.exitCode = failed ? 1 : 0;
