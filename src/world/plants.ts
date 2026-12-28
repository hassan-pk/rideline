// Everything that stands about in numbers: pines in three levels of detail, tufts, stones, boulders.
// Each kind is one instanced mesh that holds only what is near and in view; it is refilled as the camera moves.
import {
  BufferGeometry, Color, DoubleSide, Float32BufferAttribute, Group, IcosahedronGeometry, InstancedBufferAttribute, InstancedMesh, LinearFilter, LinearMipmapLinearFilter,
  Matrix4, Mesh, MeshStandardMaterial, OrthographicCamera, Quaternion, Scene, ShaderMaterial, Vector3, WebGLRenderTarget, type Camera, type Material, type PerspectiveCamera, type WebGLRenderer,
} from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { growth, noise, riverX, type Ground, type GroundHit } from './ground.ts';
import type { Pictures } from './materials.ts';
import { random, type Placement, type Rock, type Tree } from './placement.ts';
import { Builder } from './terrain.ts';

const TAU = Math.PI * 2;

/** An instanced mesh that is filled anew from the front. */
class Crowd {
  readonly mesh: InstancedMesh;
  n = 0;
  constructor(g: BufferGeometry, m: Material, max: number, name: string, cast: boolean) {
    this.mesh = new InstancedMesh(g, m, max);
    this.mesh.instanceColor = new InstancedBufferAttribute(new Float32Array(max * 3).fill(1), 3);
    this.mesh.frustumCulled = false; this.mesh.count = 0; this.mesh.name = name;
    this.mesh.castShadow = cast; this.mesh.receiveShadow = true;
  }
  begin() { this.n = 0; }
  add(m: Float32Array, mo: number, c: Float32Array, co: number) {
    if (this.n >= this.mesh.instanceMatrix.count) return;
    const a = this.mesh.instanceMatrix.array, b = this.mesh.instanceColor!.array, i = this.n * 16, j = this.n * 3;
    for (let k = 0; k < 16; k++) a[i + k] = m[mo + k];
    b[j] = c[co]; b[j + 1] = c[co + 1]; b[j + 2] = c[co + 2];
    this.n++;
  }
  end() {
    const { mesh, n } = this;
    mesh.count = n; mesh.visible = n > 0;
    mesh.instanceMatrix.clearUpdateRanges(); mesh.instanceMatrix.addUpdateRange(0, n * 16); mesh.instanceMatrix.needsUpdate = true;
    mesh.instanceColor!.clearUpdateRanges(); mesh.instanceColor!.addUpdateRange(0, n * 3); mesh.instanceColor!.needsUpdate = true;
  }
}

/** Ready matrices and colours of a fixed list of things. */
interface Listed { n: number; pos: Float32Array; size: Float32Array; matrix: Float32Array; color: Float32Array; shape: Uint8Array }
const m4 = new Matrix4(), quat = new Quaternion(), v1 = new Vector3(), v2 = new Vector3(), UP = new Vector3(0, 1, 0);
function listed(n: number): Listed { return { n, pos: new Float32Array(n * 3), size: new Float32Array(n), matrix: new Float32Array(n * 16), color: new Float32Array(n * 3).fill(1), shape: new Uint8Array(n) }; }
function setItem(l: Listed, i: number, x: number, y: number, z: number, turn: number, sx: number, sy: number, sz: number, tone: number, warm: number, shape: number): void {
  m4.compose(v1.set(x, y, z), quat.setFromAxisAngle(UP, turn), v2.set(sx, sy, sz)).toArray(l.matrix, i * 16);
  l.pos.set([x, y, z], i * 3); l.size[i] = Math.max(sx, sy, sz); l.shape[i] = shape;
  l.color.set([tone * (1 + warm), tone, tone * (1 - warm)], i * 3);
}

/** What the camera sees, as a cone; a little wider than the picture. */
class View {
  x = 0; y = 0; z = 0; dx = 0; dy = 0; dz = 1; cos = 0;
  private readonly p = new Vector3(1e9, 0, 0); private readonly d = new Vector3();
  /** Takes over the camera; true when it moved enough to sort again. */
  set(c: Camera): boolean {
    c.getWorldPosition(v1); c.getWorldDirection(v2);
    if (v1.distanceToSquared(this.p) < 0.8 && v2.dot(this.d) > 0.9994) return false;
    this.p.copy(v1); this.d.copy(v2);
    [this.x, this.y, this.z, this.dx, this.dy, this.dz] = [v1.x, v1.y, v1.z, v2.x, v2.y, v2.z];
    const pc = c as PerspectiveCamera, h = Math.tan((((pc.fov ?? 60) / 2) * Math.PI) / 180);
    this.cos = Math.cos(Math.min(3, Math.atan(h * Math.hypot(1, pc.aspect ?? 1.8)) + 0.09));
    return true;
  }
  /** Distance, or -1 when out of view. `r`: size of the thing; `keep`: metres around the camera where all is kept (shadows). */
  see(x: number, y: number, z: number, r: number, keep: number): number {
    const a = x - this.x, b = y - this.y, c = z - this.z, d = Math.sqrt(a * a + b * b + c * c);
    if (d < keep + r) return d;
    // Widen the cone by the size of the thing.
    return a * this.dx + b * this.dy + c * this.dz > d * this.cos - r * 1.2 ? d : -1;
  }
}

// ---- pines --------------------------------------------------------------------------------------
/** A pine of height 1. `cards`: number of branches; `rows`: how finely each is bent. */
function pineGeometry(seed: number, cards: number, rows: number, sides: number): BufferGeometry {
  const b = new Builder(), r = random(seed), slim = 0.85 + r() * 0.3;
  const bend = (y: number) => 0.012 * Math.sin(y * 5 + seed);
  const trunk = [0, 0.03, 0.2, 0.5, 0.8, 0.99];
  for (let i = 0; i < trunk.length; i++) for (let a = 0; a <= sides; a++) {
    const y = trunk[i], q = (a / sides) * TAU, R = (0.0165 * (1 - y * 0.93) + (i === 0 ? 0.009 : 0)) * 1.05;
    b.vertex(Math.cos(q) * R + bend(y), y, Math.sin(q) * R, Math.cos(q), 0, Math.sin(q));
    b.put('uv', false, (a / sides) * 1, y * 9); b.put('tone', false, 0.55 + 0.45 * Math.max(0, 1 - y * 3), 1);
    if (i && a) { const k = b.count - 1, l = k - sides - 1; b.idx.push(l - 1, k - 1, k, l - 1, k, l); }
  }
  const low = 0.13 + r() * 0.08;
  for (let c = 0; c < cards; c++) {
    const f = Math.pow((c + r() * 0.6) / cards, 0.92), y = low + (0.985 - low) * f, up = 1 - f;
    const turn = c * 2.39996 + r() * 0.7;
    // Longest a third up; the lowest ones are thin and hang.
    const L = (0.05 + 0.215 * Math.pow(up, 0.75) * (0.72 + 0.28 * Math.min(1, f * 6))) * slim * (0.75 + r() * 0.5) * (cards < 60 ? 1.12 : 1);
    const rise = -0.30 + 0.95 * Math.pow(f, 1.4) + (r() - 0.5) * 0.35, W = L * (0.34 + 0.10 * r()), roll = (r() - 0.5) * 1.5, fold = 0.3 + r() * 0.3;
    const dx = Math.sin(turn), dz = Math.cos(turn), first = b.count;
    for (let i = 0; i <= rows; i++) for (const side of [-1, 0, 1]) {
      const t = i / rows, h = L * t * Math.cos(rise), g = L * (t * Math.sin(rise) - 0.24 * t * t + 0.02);
      const s = side * W, sx = s * Math.cos(roll), sy = -Math.abs(s) * fold + s * Math.sin(roll);
      const x = dx * h + dz * sx, z = dz * h - dx * sx, yy = y + g + sy;
      const n = Math.hypot(x, z) + 0.02, out = 0.75, l = Math.hypot((x / n) * out, 0.5 + 0.35 * f, (z / n) * out);
      b.vertex(x + bend(y), yy, z, ((x / n) * out) / l, (0.5 + 0.35 * f) / l, ((z / n) * out) / l);
      b.put('uv', false, 0.5 + side * 0.49, 0.01 + 0.98 * t);
      b.put('tone', false, (0.34 + 0.72 * Math.min(1, Math.hypot(x, z) / (0.05 + 0.2 * up))) * (0.72 + 0.33 * f), 0);
    }
    for (let i = 0; i < rows; i++) for (let s = 0; s < 2; s++) { const k = first + i * 3 + s; b.quad(k, k + 1, k + 4, k + 3); }
  }
  return b.geometry();
}

/** A low bush of branch cards that spread from the ground. */
function bushGeometry(): BufferGeometry {
  const b = new Builder(), r = random(77);
  for (let c = 0; c < 11; c++) {
    const turn = c * 2.4 + r(), rise = 0.35 + 0.95 * r(), L = 0.75 + 0.35 * r(), W = 0.30 + 0.12 * r(), dx = Math.sin(turn), dz = Math.cos(turn), k = b.count, roll = (r() - 0.5) * 1.4;
    for (const t of [0, 1]) for (const side of [-1, 1]) {
      const h = L * t * Math.cos(rise), y = L * t * Math.sin(rise) + side * W * Math.sin(roll) * (0.4 + 0.6 * t), s = side * W * Math.cos(roll);
      b.vertex(dx * h + dz * s, y, dz * h - dx * s, dx * 0.5, 0.75, dz * 0.5);
      b.put('uv', false, 0.5 + side * 0.49, 0.04 + 0.95 * t); b.put('tone', false, 0.55 + 0.5 * t, 0);
    }
    b.quad(k, k + 1, k + 3, k + 2);
  }
  return b.geometry();
}

function pineMaterial(p: Pictures, time: { value: number }): MeshStandardMaterial {
  const m = new MeshStandardMaterial({ map: p.pine, alphaTest: 0.42, side: DoubleSide, roughness: 0.92 });
  m.name = 'pine';
  m.onBeforeCompile = (s) => {
    s.uniforms.tBark = { value: p.bark }; s.uniforms.time = time;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 tone; varying vec2 vTone; uniform float time;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vTone = tone;
#ifdef USE_INSTANCING
float ph = instanceMatrix[3].x * 0.13 + instanceMatrix[3].z * 0.17;
transformed.xz += (0.006 * sin(time * 1.3 + ph) + 0.0035 * (1.0 - tone.y) * sin(time * 3.7 + ph + position.x * 30.0 + position.y * 17.0)) * position.y * vec2(1.0, 0.6);
#endif`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vTone; uniform sampler2D tBark;')
      .replace('#include <map_fragment>', `
if (vTone.y > 0.5) { diffuseColor.rgb = texture2D(tBark, vMapUv).rgb * vTone.x; }
else { vec4 leaf = texture2D(map, vMapUv); diffuseColor.a = leaf.a; diffuseColor.rgb = leaf.rgb * vTone.x * vec3(0.92, 0.98, 0.80); }`)
      // Needles are lit through: the shaded side must not go black, and both faces light alike.
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);')
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= 0.45 + 0.55 * vTone.x; reflectedLight.indirectSpecular *= 0.3 * vTone.x;');
  };
  return m;
}

/** Pictures of the near trees, for the far ones. */
function pinePictures(shapes: BufferGeometry[], p: Pictures): { target: WebGLRenderTarget; draw(r: WebGLRenderer): void } {
  const target = new WebGLRenderTarget(512, 512, { generateMipmaps: true, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, samples: 4 });
  const mat = new ShaderMaterial({
    side: DoubleSide, uniforms: { leaf: { value: p.pine }, bark: { value: p.bark } },
    vertexShader: 'attribute vec2 tone; varying vec2 vT; varying vec2 vUv; void main() { vT = tone; vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform sampler2D leaf; uniform sampler2D bark; varying vec2 vT; varying vec2 vUv;
void main() { vec4 c = texture2D(leaf, vUv); if (vT.y > 0.5) c = vec4(texture2D(bark, vUv).rgb, 1.0); else c.rgb *= vec3(0.92, 0.98, 0.80); if (c.a < 0.35) discard; gl_FragColor = vec4(sqrt(c.rgb * vT.x), 1.0); }`,
  });
  return {
    target,
    draw(r) {
      const cam = new OrthographicCamera(-0.25, 0.25, 1, 0, -2, 2), old = r.getRenderTarget(), color = r.getClearColor(new Color()), alpha = r.getClearAlpha(), auto = r.autoClear;
      r.setRenderTarget(target); r.setClearColor(0x1a2210, 0); r.clear(); r.autoClear = false;
      shapes.forEach((g, i) => {
        const s = new Scene(); s.add(new Mesh(g, mat)); cam.updateMatrixWorld();
        target.viewport.set(i * 256, 0, 256, 512); target.scissor.set(i * 256, 0, 256, 512);
        r.setRenderTarget(target); r.render(s, cam);
      });
      target.viewport.set(0, 0, 512, 512); target.scissor.set(0, 0, 512, 512);
      r.setRenderTarget(old); r.setClearColor(color, alpha); r.autoClear = auto;
    },
  };
}

function farPineMaterial(target: WebGLRenderTarget): MeshStandardMaterial {
  const m = new MeshStandardMaterial({ roughness: 1, alphaTest: 0.5, side: DoubleSide });
  m.name = 'far pine';
  m.onBeforeCompile = (s) => {
    s.uniforms.tTree = { value: target.texture };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vT;')
      .replace('#include <beginnormal_vertex>', `
vec2 toCam = normalize(cameraPosition.xz - instanceMatrix[3].xz + 0.001);
vec3 side = vec3(toCam.y, 0.0, -toCam.x);
vec3 nw = normalize(side * position.x * 3.0 + vec3(0.0, 0.62, 0.0) + vec3(toCam.x, 0.0, toCam.y) * 0.45);
vec3 objectNormal = nw * mat3(instanceMatrix); // undoes the turn of the instance`)
      .replace('#include <begin_vertex>', `
mat3 tm = mat3(instanceMatrix); vec3 s2 = vec3(dot(tm[0], tm[0]), dot(tm[1], tm[1]), dot(tm[2], tm[2]));
vec3 transformed = ((side * position.x * sqrt(s2.x) + vec3(0.0, position.y * sqrt(s2.y), 0.0)) * tm) / s2;
vT = vec2((position.x * 2.0 + 0.5 + step(0.5, fract(instanceMatrix[3].x * 0.5))) * 0.5, position.y);`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vT; uniform sampler2D tTree;')
      .replace('#include <map_fragment>', 'vec4 t = texture2D(tTree, vT); diffuseColor.rgb = t.rgb * t.rgb / max(t.a * t.a, 0.05); diffuseColor.a = t.a * 1.35;')
      .replace('#include <normal_fragment_begin>', 'float faceDirection = 1.0; vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;')
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= 0.7; reflectedLight.indirectSpecular *= 0.2;');
  };
  return m;
}

// ---- tufts --------------------------------------------------------------------------------------
function tuftGeometry(): BufferGeometry {
  const b = new Builder();
  for (let c = 0; c < 3; c++) {
    const a = (c / 3) * Math.PI + 0.2, x = Math.cos(a) * 0.62, z = Math.sin(a) * 0.62, k = b.count;
    for (const [s, h] of [[-1, 0], [1, 0], [1, 1], [-1, 1]]) { b.vertex(x * s, h, z * s, 0, 1, 0); b.put('uv', false, (s * 0.5 + 0.5) / 4, 0.015 + h * 0.97); }
    b.quad(k, k + 1, k + 2, k + 3);
  }
  return b.geometry();
}
function tuftMaterial(p: Pictures, time: { value: number }): MeshStandardMaterial {
  const m = new MeshStandardMaterial({ map: p.grass, alphaTest: 0.35, side: DoubleSide, roughness: 1 });
  m.name = 'tuft';
  m.onBeforeCompile = (s) => {
    s.uniforms.time = time;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vH; uniform float time;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vH = position.y;
vec2 at = instanceMatrix[3].xz;
vMapUv.x += floor(fract(at.x * 1.37 + at.y * 2.11) * 4.0) * 0.25;
float gust = sin(time * 1.7 + at.x * 0.21 + at.y * 0.13) + 0.5 * sin(time * 4.3 + at.x * 0.9);
transformed.xz += position.y * position.y * gust * 0.05;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vH;')
      .replace('#include <color_fragment>', '#include <color_fragment>\nfloat lum = dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1)); diffuseColor.rgb = mix(vec3(lum), diffuseColor.rgb, 0.72) * vec3(1.0, 0.97, 0.98) * (0.72 + 0.5 * vH);')
      .replace('#include <normal_fragment_begin>', 'float faceDirection = 1.0; vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;')
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= 0.45 + 0.55 * vH; reflectedLight.indirectSpecular *= 0.0;');
  };
  return m;
}

// ---- stones -------------------------------------------------------------------------------------
/** A ball cut by random planes: flat faces and edges like broken rock. */
function rockGeometry(seed: number, detail: number): BufferGeometry {
  const ico = new IcosahedronGeometry(1, detail); ico.deleteAttribute('uv'); ico.deleteAttribute('normal');
  const g = mergeVertices(ico, 1e-3), pos = g.getAttribute('position'), r = random(seed), planes: number[][] = [];
  for (let i = 0; i < 15; i++) { v1.set(r() * 2 - 1, r() * 2 - 1, r() * 2 - 1).normalize(); planes.push([v1.x, v1.y, v1.z, 0.62 + r() * 0.36]); }
  const sx = 0.95 + r() * 0.35, sz = 0.85 + r() * 0.3, sy = 0.68 + r() * 0.22;
  for (let i = 0; i < pos.count; i++) {
    v1.fromBufferAttribute(pos, i).normalize();
    let R = 1.12;
    for (const [x, y, z, d] of planes) { const c = v1.x * x + v1.y * y + v1.z * z; if (c > 0.05) R = Math.min(R, d / c); }
    R *= 1 + 0.05 * noise(v1.x * 3 + seed, v1.y * 3 + v1.z * 2);
    pos.setXYZ(i, v1.x * R * sx, v1.y * R * sy, v1.z * R * sz);
  }
  // Each face keeps part of its own direction, so that edges read as edges.
  g.computeVertexNormals();
  const flat = g.toNonIndexed(), a = flat.getAttribute('position'), n = flat.getAttribute('normal'), e1 = new Vector3(), e2 = new Vector3(), q = new Vector3();
  for (let i = 0; i < a.count; i += 3) {
    q.fromBufferAttribute(a, i); e1.fromBufferAttribute(a, i + 1).sub(q); e2.fromBufferAttribute(a, i + 2).sub(q); e1.cross(e2).normalize();
    for (let k = 0; k < 3; k++) { q.fromBufferAttribute(n, i + k).lerp(e1, 0.45).normalize(); n.setXYZ(i + k, q.x, q.y, q.z); }
  }
  const out = new BufferGeometry();
  out.setAttribute('position', new Float32BufferAttribute(a.array, 3)); out.setAttribute('normal', new Float32BufferAttribute(n.array, 3));
  return out;
}

const CELL = 10;
interface Cell { n: number; tufts: Listed; stones: Listed; y: number }

export class Plants {
  readonly group = new Group();
  readonly time = { value: 0 };
  private readonly trees: Listed; private readonly rocks: Listed; private readonly bushes: Listed;
  private readonly near: Crowd[]; private readonly middle: Crowd[]; private readonly far: Crowd;
  private readonly rockNear: Crowd[]; private readonly rockFar: Crowd[];
  private readonly bush: Crowd; private readonly tufts: Crowd; private readonly stones: Crowd;
  private readonly pictures: { target: WebGLRenderTarget; draw(r: WebGLRenderer): void };
  private readonly cells = new Map<number, Cell>();
  private readonly view = new View();
  private readonly ground: Ground;
  private reach = { near: 45, middle: 130, grass: 42, density: 170 };
  private dirty = true;

  constructor(ground: Ground, p: Placement, pics: Pictures, rockMaterial: Material) {
    this.ground = ground;
    this.group.name = 'plants';
    const all: Tree[] = [...p.trees, ...p.farTrees];
    this.trees = listed(all.length);
    all.forEach((t, i) => {
      const wide = t.height * (1.12 - t.height * 0.018) * (0.9 + 0.25 * t.tint);
      setItem(this.trees, i, t.x, t.y, t.z, t.turn, wide, t.height, wide, 0.82 + 0.36 * t.tint, (t.tint * 7.3 % 1 - 0.4) * 0.12, t.x * 0.5 - Math.floor(t.x * 0.5) >= 0.5 ? 1 : 0);
    });
    this.rocks = listed(p.rocks.length);
    p.rocks.forEach((r: Rock, i) => setItem(this.rocks, i, r.x, r.y, r.z, r.turn, r.r, r.r, r.r, 0.92 + 0.16 * ((r.turn * 3.7) % 1), 0.02, r.shape));

    this.bushes = listed(p.bushes.length);
    p.bushes.forEach((t, i) => {
      setItem(this.bushes, i, t.x, t.y, t.z, t.turn, t.height * 1.25, t.height, t.height * 1.25, 1, 0, 0);
      // Sage grey, olive, and some that are dry and brown.
      const c = t.tint < 0.55 ? [1.55, 1.42, 1.5] : t.tint < 0.85 ? [1.25, 1.12, 0.95] : [1.95, 1.35, 1.0], k = 0.8 + 0.4 * ((t.turn * 5.1) % 1);
      this.bushes.color.set([c[0] * k, c[1] * k, c[2] * k], i * 3);
    });

    const pine = pineMaterial(pics, this.time), fine = [3, 8].map((s) => pineGeometry(s, 128, 1, 6)), rough = [3, 8].map((s) => pineGeometry(s, 46, 1, 3));
    this.near = fine.map((g, i) => new Crowd(g, pine, 160, 'pine near ' + i, true));
    this.middle = rough.map((g, i) => new Crowd(g, pine, 420, 'pine middle ' + i, true));
    this.pictures = pinePictures(fine, pics);
    const card = new Builder();
    for (const [x, y] of [[-0.25, 0], [0.25, 0], [0.25, 1], [-0.25, 1]]) card.vertex(x, y, 0, 0, 1, 0);
    card.quad(0, 1, 2, 3);
    this.far = new Crowd(card.geometry(), farPineMaterial(this.pictures.target), all.length, 'pine far', false);
    this.rockNear = [1, 2, 3].map((s) => new Crowd(rockGeometry(s * 5, 4), rockMaterial, 120, 'rock near ' + s, true));
    this.rockFar = [1, 2, 3].map((s) => new Crowd(rockGeometry(s * 5, 1), rockMaterial, 260, 'rock far ' + s, true));
    this.bush = new Crowd(bushGeometry(), pine, 1500, 'bushes', false);
    this.tufts = new Crowd(tuftGeometry(), tuftMaterial(pics, this.time), 9000, 'tufts', false);
    this.stones = new Crowd(rockGeometry(40, 0), rockMaterial, 1600, 'stones', false);
    for (const c of [...this.near, ...this.middle, this.far, ...this.rockNear, ...this.rockFar, this.bush, this.tufts, this.stones]) this.group.add(c.mesh);
  }

  /** Once the textures are there. */
  paint(renderer: WebGLRenderer): void { this.pictures.draw(renderer); this.dirty = true; }

  setQuality(q: 0 | 1 | 2): void {
    this.reach = [{ near: 22, middle: 75, grass: 24, density: 130 }, { near: 36, middle: 110, grass: 38, density: 330 }, { near: 55, middle: 170, grass: 50, density: 400 }][q];
    this.cells.clear(); this.dirty = true;
  }

  private cell(i: number, j: number): Cell {
    const key = i * 65536 + j;
    let c = this.cells.get(key);
    if (c) return c;
    if (this.cells.size > 260) this.cells.clear();
    const r = random(i * 7919 + j * 104729 + 17), hit: GroundHit = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'dirt' }, max = this.reach.density;
    const tufts = listed(max), stones = listed(36);
    let t = 0, s = 0;
    for (let k = 0; k < max; k++) {
      const x = (i + r()) * CELL, z = (j + r()) * CELL, a = r(), b = r(), turn = r() * TAU, tone = r();
      this.ground.sample(x, z, hit);
      if (hit.surface !== 'grass' && hit.surface !== 'dirt') continue;
      if (hit.ny < 0.8 || Math.abs(x - riverX(z)) < 34) continue;
      const g = growth(x, z), clump = noise(x / 3.1, z / 3.1) * 0.7 + noise(x / 11 + 3, z / 11) * 0.6;
      if (a > (0.15 + 0.85 * g) * Math.max(0.10, 0.5 + 1.1 * clump)) continue;
      const h = (0.15 + 0.34 * b * b * b + 0.12 * Math.max(0, clump)) * (0.65 + 0.35 * g);
      setItem(tufts, t++, x, hit.y - 0.03, z, turn, h * 1.05, h, h * 1.05, 0.8 + 0.3 * tone, 0.10 * (r() - 0.35) - 0.05 * Math.max(0, clump), 0);
    }
    for (let k = 0; k < 36; k++) {
      const x = (i + r()) * CELL, z = (j + r()) * CELL, size = 0.025 + 0.11 * Math.pow(r(), 3), turn = r() * TAU, a = r();
      this.ground.sample(x, z, hit);
      if (hit.surface === 'asphalt' || (hit.surface === 'gravel' && a > 0.35 && size > 0.05) || (hit.surface === 'grass' && a > 0.45)) continue;
      setItem(stones, s++, x, hit.y - size * 0.15, z, turn, size, size, size, 0.95 + 0.25 * r(), 0.02, 0);
    }
    tufts.n = t; stones.n = s;
    c = { n: t, tufts, stones, y: this.ground.sample((i + 0.5) * CELL, (j + 0.5) * CELL, hit).y };
    this.cells.set(key, c);
    return c;
  }

  update(camera: Camera, dt: number): void {
    this.time.value = (this.time.value + dt) % 1000;
    const v = this.view;
    if (!v.set(camera) && !this.dirty) return;
    this.dirty = false;
    const { near, middle, grass } = this.reach;
    for (const c of [...this.near, ...this.middle, this.far, ...this.rockNear, ...this.rockFar, this.bush, this.tufts, this.stones]) c.begin();
    const t = this.trees;
    for (let i = 0; i < t.n; i++) {
      const h = t.size[i], d = v.see(t.pos[i * 3], t.pos[i * 3 + 1] + h / 2, t.pos[i * 3 + 2], h * 0.55, 28);
      if (d < 0) continue;
      (d < near ? this.near[t.shape[i]] : d < middle ? this.middle[t.shape[i]] : this.far).add(t.matrix, i * 16, t.color, i * 3);
    }
    const r = this.rocks;
    for (let i = 0; i < r.n; i++) {
      const s = r.size[i], d = v.see(r.pos[i * 3], r.pos[i * 3 + 1], r.pos[i * 3 + 2], s, 12);
      if (d < 0 || d > 140 + s * 220) continue;
      (d < 12 + s * 22 ? this.rockNear : this.rockFar)[r.shape[i]].add(r.matrix, i * 16, r.color, i * 3);
    }
    const u = this.bushes, last = middle * 1.15;
    for (let i = 0; i < u.n; i++) {
      const d = v.see(u.pos[i * 3], u.pos[i * 3 + 1], u.pos[i * 3 + 2], u.size[i], 0);
      if (d >= 0 && d < last * (0.4 + 0.6 * u.size[i])) this.bush.add(u.matrix, i * 16, u.color, i * 3);
    }
    const n = Math.ceil(grass / CELL), ci = Math.floor(v.x / CELL), cj = Math.floor(v.z / CELL);
    for (let j = cj - n; j <= cj + n; j++) for (let i = ci - n; i <= ci + n; i++) {
      const x = (i + 0.5) * CELL, z = (j + 0.5) * CELL, flat = Math.hypot(x - v.x, z - v.z);
      if (flat > grass + 7) continue;
      const c = this.cell(i, j);
      if (v.see(x, c.y, z, 8, 0) < 0) continue;
      // Fewer tufts far away, instead of an edge.
      const part = Math.min(1, Math.max(0, (grass + 6 - flat) / (grass * 0.6)));
      for (let k = Math.floor(c.tufts.n * part) - 1; k >= 0; k--) this.tufts.add(c.tufts.matrix, k * 16, c.tufts.color, k * 3);
      if (flat < 30) for (let k = 0; k < c.stones.n; k++) this.stones.add(c.stones.matrix, k * 16, c.stones.color, k * 3);
    }
    for (const c of [...this.near, ...this.middle, this.far, ...this.rockNear, ...this.rockFar, this.bush, this.tufts, this.stones]) c.end();
  }
}
