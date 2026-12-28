// The asphalt and everything people built beside it: guard rails, stone walls, signs, marker posts.
import { BoxGeometry, Group, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, Quaternion, Vector3, type Material } from 'three';
import type { Ground, GroundHit } from './ground.ts';
import type { Pictures } from './materials.ts';
import { RAIL_TOP, WALL_TOP } from './obstacles.ts';
import { beside, RAIL_OUT, random, WALL_OUT, WALL_THICK, type Placement } from './placement.ts';
import { road } from './road.ts';
import { Builder, Pieces } from './terrain.ts';

const hit: GroundHit = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'dirt' };

export function buildAsphalt(ground: Ground, material: Material, pieces = new Pieces()): Group {
  const group = new Group(); group.name = 'road';
  const { main, pad } = road, LEN = 202;
  // The markings repeat every 26 m; stretch them a little so that the loop closes without a seam.
  const along = (Math.round(main.length / 26) * 26) / main.length;
  const done = (b: Builder, name: string): Mesh => {
    const m = new Mesh(b.geometry(), material);
    m.receiveShadow = true; m.matrixAutoUpdate = false; m.name = name;
    group.add(m);
    return m;
  };
  for (let from = 0; from < main.count; from += LEN) {
    const to = Math.min(main.count, from + LEN);
    const make = (across: number[], skip: number): Builder => {
      const b = new Builder(), w = across.length;
      let rows = 0;
      for (let i = from; ;) {
        for (const a of across) {
          const o = a * main.half[i], x = main.px[i] + main.tz[i] * o, z = main.pz[i] - main.tx[i] * o;
          ground.sample(x, z, hit);
          b.vertex(x, hit.y, z, hit.nx, hit.ny, hit.nz);
          b.put('lane', false, 0.5 + a / 2, i * main.step * along, 0);
        }
        if (rows++) for (let a = 0; a < w - 1; a++) { const q = (rows - 1) * w + a, l = q - w; b.quad(l, q, q + 1, l + 1); }
        if (i >= to) break;
        i = Math.min(to, i + main.stride(i) * skip);
      }
      return b;
    };
    pieces.add(done(make([-1, -0.94, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 0.94, 1], 1), 'asphalt'), done(make([-1, 0, 1], 3), 'asphalt far'));
  }
  const b = new Builder(), nx = 12, nz = 18;
  for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) {
    const x = pad.x + (i / nx - 0.5) * 2 * pad.hx, z = pad.z + (j / nz - 0.5) * 2 * pad.hz;
    ground.sample(x, z, hit);
    b.vertex(x, hit.y, z, hit.nx, hit.ny, hit.nz);
    b.put('lane', false, 0.5, 0, 1);
  }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const k = j * (nx + 1) + i; b.quad(k, k + nx + 1, k + nx + 2, k + 1); }
  done(b, 'pad');
  return group;
}

export function buildRoadside(ground: Ground, p: Placement, pictures: Pictures): Group {
  const group = new Group(); group.name = 'roadside';
  const add = (m: Mesh, name: string) => { m.castShadow = m.receiveShadow = true; m.name = name; group.add(m); return m; };
  const y = (x: number, z: number) => ground.sample(x, z, hit).y;

  // Guard rail: the usual wave profile, rolled steel, dull zinc. (out from the road, height)
  const zinc = new MeshStandardMaterial({ color: 0xb4b2ac, roughness: 0.6, metalness: 0.22, side: 2 });
  zinc.name = 'zinc';
  zinc.onBeforeCompile = (s) => {
    s.uniforms.tMacro = { value: pictures.macro };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <fog_vertex>', '#include <fog_vertex>\n#ifdef USE_INSTANCING\nvP = (instanceMatrix * vec4(position, 1.0)).xyz;\n#else\nvP = position;\n#endif');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP; uniform sampler2D tMacro;')
      .replace('#include <roughnessmap_fragment>', `
vec3 d1 = texture2D(tMacro, vec2(vP.x + vP.z, vP.y * 1.7) / 3.1).rgb, d2 = texture2D(tMacro, vec2(vP.x - vP.z, vP.y * 0.4) / 19.0).rgb;
float rust = smoothstep(0.62, 0.86, d1.r * 0.6 + d2.g * 0.5);
diffuseColor.rgb *= mix(0.72, 1.1, d1.g); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.22, 0.115, 0.06), rust * 0.75);
float roughnessFactor = mix(0.42 + 0.25 * d1.b, 0.9, rust);`)
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = mix(metalness, 0.0, rust);');
  };
  const PROFILE: [number, number][] = [[0.055, 0.78], [0.0, 0.745], [0.0, 0.69], [0.075, 0.645], [0.075, 0.605], [0.0, 0.56], [0.0, 0.505], [0.055, 0.47]];
  const posts: [number, number, number, number][] = [];
  for (const r of p.rails) {
    const b = new Builder(), w = PROFILE.length; let row = 0;
    for (let s = r.s0; ; ) {
      const end = Math.min(s - r.s0, r.s1 - s), sink = end < 4 ? 0.62 * (1 - end / 4) ** 2 : 0; // ends run into the ground
      const a = beside(s, r.side, RAIL_OUT), base = y(a.x, a.z) - sink, lx = Math.cos(a.heading) * r.side, lz = -Math.sin(a.heading) * r.side;
      for (let i = 0; i < w; i++) {
        const [o, h] = PROFILE[i], [o0, h0] = PROFILE[Math.max(0, i - 1)], [o1, h1] = PROFILE[Math.min(w - 1, i + 1)];
        const t = Math.hypot(o1 - o0, h1 - h0), n = (h1 - h0) / t, up = -(o1 - o0) / t; // towards the road
        b.vertex(a.x + lx * o, base + h, a.z + lz * o, lx * n, up, lz * n);
      }
      if (row++) for (let i = 0; i < w - 1; i++) { const q = (row - 1) * w + i, l = q - w; if (r.side > 0) b.quad(l, q, q + 1, l + 1); else b.quad(l, l + 1, q + 1, q); }
      if (s >= r.s1) break;
      s = Math.min(r.s1, s + (Math.abs(road.at(s).curvature) > 0.03 ? 1 : 2));
    }
    for (let s = r.s0 + 3; s < r.s1 - 2; s += 4) { const a = beside(s, r.side, RAIL_OUT + 0.15); posts.push([a.x, y(a.x, a.z), a.z, a.heading]); }
    add(new Mesh(b.geometry(), zinc), 'rail');
  }
  const m4 = new Matrix4(), q = new Quaternion(), v = new Vector3(), one = new Vector3(1, 1, 1), upv = new Vector3(0, 1, 0);
  const instanced = (g: BoxGeometry, mat: Material, at: [number, number, number, number][], name: string) => {
    const im = new InstancedMesh(g, mat, at.length);
    at.forEach(([x, h, z, t], i) => im.setMatrixAt(i, m4.compose(v.set(x, h, z), q.setFromAxisAngle(upv, t), one)));
    im.computeBoundingSphere();
    add(im, name);
    return im;
  };
  const post = new BoxGeometry(0.09, 1.0, 0.13); post.translate(0, RAIL_TOP - 0.03 - 0.5, 0);
  instanced(post, zinc, posts, 'rail posts');

  // Dry stone walls that hold the cut slopes.
  const stone = new MeshStandardMaterial({ map: pictures.wall, roughness: 0.95 });
  stone.name = 'wall';
  stone.onBeforeCompile = (s) => {
    s.uniforms.tHigh = { value: pictures.wallN }; s.uniforms.tMacro = { value: pictures.macro };
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tHigh; uniform sampler2D tMacro;\nfloat wallH;')
      .replace('#include <normal_fragment_maps>', `
vec3 t = texture2D(tHigh, vMapUv).rgb; wallH = t.z;
vec3 ex = normalize(dFdx(vViewPosition) * dFdy(vMapUv.y) - dFdy(vViewPosition) * dFdx(vMapUv.y));
vec3 ey = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
normal = normalize(normal + (ex * (t.x - 0.5) + ey * (t.y - 0.5)) * 2.2);`)
      .replace('#include <color_fragment>', 'diffuseColor.rgb *= mix(0.75, 1.15, texture2D(tMacro, vMapUv * vec2(0.11, 0.2)).r);')
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= 0.3 + 0.7 * smoothstep(0.1, 0.6, wallH);');
  };
  const wall = new Builder(), rnd = random(21);
  for (const r of p.walls) {
    let row = 0, high = 1;
    for (let s = r.s0; ; s = Math.min(r.s1, s + 1)) {
      const end = Math.min(s - r.s0, r.s1 - s), t = Math.min(1, 0.45 + end * 0.14);
      high += (0.9 + rnd() * 0.25 - high) * 0.6;
      const a = beside(s, r.side, WALL_OUT);
      const h = WALL_TOP * high * t, ya = y(a.x, a.z), lx = Math.cos(a.heading) * r.side, lz = -Math.sin(a.heading) * r.side, j = (rnd() - 0.5) * 0.05;
      // Foot, leaning front, rounded top, back.
      const pts: [number, number, number, number, number][] = [
        [-0.05, -0.35, -1, 0.1, 0], [0.02 + j, h * 0.5, -1, 0.12, 0.5], [0.07 + j, h - 0.05, -0.8, 0.6, 0.95], [0.16, h, -0.1, 1, 1.05], [WALL_THICK - 0.05, h - 0.02, 0.2, 1, 1.45], [WALL_THICK + 0.1, h - 0.7, 1, 0.2, 2]];
      for (const [o, up, n, ny, tv] of pts) {
        const l = Math.hypot(n, ny);
        wall.vertex(a.x + lx * o, ya + up, a.z + lz * o, (lx * n) / l, ny / l, (lz * n) / l);
        wall.put('uv', false, (s * r.side) / 1.9, (up < 0 ? -0.35 : 0) / 1.9 + (tv * WALL_TOP) / 1.9);
      }
      if (row++) for (let i = 0; i < pts.length - 1; i++) { const k = wall.count - 2 * pts.length + i, n = k + pts.length; if (r.side > 0) wall.quad(k, n, n + 1, k + 1); else wall.quad(k, k + 1, n + 1, n); }
      if (s >= r.s1) break;
    }
  }
  add(new Mesh(wall.geometry(), stone), 'walls');

  // Signs: all plates in one mesh, all poles in another.
  const plate = new MeshStandardMaterial({ map: pictures.signs, roughness: 0.5 }), plates = new Builder(), poles: [number, number, number, number][] = [];
  plate.name = 'signs';
  for (const s of p.signs) {
    const chevron = s.kind.startsWith('chevron'), i = ['left', 'right', 'chevronLeft', 'chevronRight'].indexOf(s.kind);
    const h = chevron ? 1.05 : 1.75, e = chevron ? 0.3 : 0.42, lx = Math.cos(s.heading), lz = -Math.sin(s.heading), fx = -Math.sin(s.heading), fz = -Math.cos(s.heading);
    // The plate looks back along the road; seen from there the left side of the picture is on the left (+lx).
    const pts = chevron ? [[-1, -1], [1, -1], [1, 1], [-1, 1]] : [[0, -1], [1, 0], [0, 1], [-1, 0]];
    const first = plates.count;
    for (const back of [0, 1]) for (const [a, b] of pts) {
      const f = back ? 0.045 : 0.06, n = back ? -1 : 1;
      plates.vertex(s.x - lx * a * e + fx * f, s.y + h + b * e, s.z - lz * a * e + fz * f, fx * n, 0, fz * n);
      if (back) plates.put('uv', false, 0.004, 0.99); else { const k = chevron ? 0.98 : 0.94; plates.put('uv', false, (i + 0.5 + a * 0.5 * k) / 4, 0.5 + b * 0.5 * k); }
    }
    plates.idx.push(first, first + 1, first + 2, first, first + 2, first + 3, first + 4, first + 6, first + 5, first + 4, first + 7, first + 6);
    poles.push([s.x, s.y, s.z, s.heading]);
  }
  add(new Mesh(plates.geometry(), plate), 'signs');
  const pole = new BoxGeometry(0.06, 2.1, 0.06); pole.translate(0, 0.85, 0);
  instanced(pole, zinc, poles, 'sign poles');

  // Low marker posts, chalk white with a red band.
  const paint = new MeshStandardMaterial({ roughness: 0.85 });
  paint.name = 'marker';
  paint.onBeforeCompile = (s) => {
    s.uniforms.tMacro = { value: pictures.macro };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvP = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP; uniform sampler2D tMacro;')
      .replace('#include <color_fragment>', `diffuseColor.rgb = mix(vec3(0.62, 0.60, 0.55), vec3(0.42, 0.07, 0.04), step(0.40, vP.y) * step(vP.y, 0.52));
diffuseColor.rgb *= mix(0.45, 1.05, smoothstep(0.1, 0.6, texture2D(tMacro, vP.xy * 1.3 + vP.z).r + vP.y * 0.7));`);
  };
  const stub = new BoxGeometry(0.15, 0.95, 0.12); stub.translate(0, 0.17, 0);
  instanced(stub, paint, p.markers.map((k) => [k.x, k.y, k.z, k.heading]), 'markers');
  return group;
}
