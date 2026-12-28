// Textures and the shader of the ground. All ground kinds sit in one pair of texture arrays, so that
// terrain, verge, road edge, rocks and far mountains use the same pictures and only two samplers.
import {
  DataArrayTexture, DataTexture, LinearFilter, LinearMipmapLinearFilter, MeshStandardMaterial, RepeatWrapping, RGBAFormat, SRGBColorSpace, TextureLoader,
  type Texture, type WebGLRenderer,
} from 'three';

const BASE = (import.meta.env?.BASE_URL ?? '/') + 'textures/world/';
export const LAYERS = ['grass', 'dirt', 'scree', 'rock', 'gravel', 'asphalt'] as const;

export async function image(name: string): Promise<HTMLImageElement> {
  const im = new Image();
  im.src = `${BASE}${name}.webp`;
  await im.decode();
  return im;
}
export function pixels(im: HTMLImageElement, w = im.width, h = im.height): Uint8ClampedArray<ArrayBuffer> {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.drawImage(im, 0, 0, w, h);
  return g.getImageData(0, 0, w, h).data as Uint8ClampedArray<ArrayBuffer>;
}

export interface Pictures {
  color: DataArrayTexture; normal: DataArrayTexture; macro: DataTexture;
  road: Texture; wall: Texture; wallN: Texture; bark: Texture; pine: Texture; grass: Texture; signs: Texture; clouds: Texture; mountains: Texture;
}

/** Tiling cloud noise in three independent channels: breaks up everything that repeats. */
function macroNoise(): DataTexture {
  const n = 256, data = new Uint8Array(n * n * 4);
  let seed = 9;
  const rnd = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
  for (let ch = 0; ch < 3; ch++) {
    const sum = new Float32Array(n * n);
    let amp = 1;
    for (let cells = 4; cells <= 64; cells *= 2, amp *= 0.6) {
      // Random slopes at the lattice points, not random values: value noise shows its squares.
      const g = Float32Array.from({ length: cells * cells }, () => rnd() * Math.PI * 2);
      const dot = (i: number, j: number, a: number, b: number) => { const w = g[(j % cells) * cells + (i % cells)]; return Math.cos(w) * a + Math.sin(w) * b; };
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const u = (x / n) * cells, v = (y / n) * cells, i = u | 0, j = v | 0, a = u - i, b = v - j;
        const s = a * a * (3 - 2 * a), t = b * b * (3 - 2 * b);
        sum[y * n + x] += amp * ((dot(i, j, a, b) * (1 - s) + dot(i + 1, j, a - 1, b) * s) * (1 - t) + (dot(i, j + 1, a, b - 1) * (1 - s) + dot(i + 1, j + 1, a - 1, b - 1) * s) * t);
      }
    }
    const sorted = Float32Array.from(sum).sort(), lo = sorted[(n * n * 0.02) | 0], hi = sorted[(n * n * 0.98) | 0];
    for (let i = 0; i < n * n; i++) data[i * 4 + ch] = Math.max(0, Math.min(255, ((sum[i] - lo) / (hi - lo)) * 255));
  }
  const t = new DataTexture(data, n, n, RGBAFormat);
  t.wrapS = t.wrapT = RepeatWrapping; t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return t;
}

/** Textures exist at once with a flat colour and get their pictures when these have arrived. */
export function loadPictures(renderer: WebGLRenderer, quality: number): { pictures: Pictures; ready: Promise<void> } {
  const flat: Record<string, number[]> = { grass: [160, 145, 111], dirt: [146, 126, 101], scree: [141, 133, 122], rock: [131, 121, 109], gravel: [143, 136, 125], asphalt: [104, 104, 105] };
  const waits: Promise<unknown>[] = [];
  const aniso = Math.min(renderer.capabilities.getMaxAnisotropy(), [2, 4, 8][quality]);
  const array = (suffix: string, size: number, srgb: boolean) => {
    const px = size * size * 4, data = new Uint8Array(px * LAYERS.length);
    LAYERS.forEach((l, i) => { const c = srgb ? flat[l] : [128, 128, 128]; for (let k = 0; k < px; k += 4) { data[i * px + k] = c[0]; data[i * px + k + 1] = c[1]; data[i * px + k + 2] = c[2]; data[i * px + k + 3] = 255; } });
    const t = new DataArrayTexture(data, size, size, LAYERS.length);
    t.format = RGBAFormat; t.wrapS = t.wrapT = RepeatWrapping; t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter;
    t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true;
    if (srgb) t.colorSpace = SRGBColorSpace;
    waits.push(Promise.all(LAYERS.map(async (l, i) => { data.set(pixels(await image(l + suffix), size, size), i * px); })).then(() => { t.needsUpdate = true; }));
    return t;
  };
  const loader = new TextureLoader();
  const single = (name: string, srgb: boolean, repeat = true) => {
    let done!: () => void;
    waits.push(new Promise<void>((ok) => { done = ok; }));
    const t = loader.load(`${BASE}${name}.webp`, done, undefined, () => { console.error('texture missing: ' + name); done(); });
    if (srgb) t.colorSpace = SRGBColorSpace;
    if (repeat) t.wrapS = t.wrapT = RepeatWrapping;
    t.anisotropy = aniso;
    return t;
  };
  const small = quality === 0;
  const pictures: Pictures = {
    color: array('_c', small ? 512 : 1024, true), normal: array('_n', small ? 256 : 512, false), macro: macroNoise(),
    road: single('road', false), wall: single('wall_c', true), wallN: single('wall_n', false), bark: single('bark_c', true),
    pine: single('pine', true, false), grass: single('grass', true, false), signs: single('signs', true, false),
    clouds: single('clouds', false), mountains: single('mountains_n', false, false),
  };
  pictures.clouds.flipY = true;
  pictures.mountains.flipY = false;
  return { pictures, ready: Promise.all(waits).then(() => {}) };
}

/** Shared by all shaders that use the arrays. Metres per tile of each layer are in SCALE. */
export const GROUND_PARS = `
uniform highp sampler2DArray tColor; uniform highp sampler2DArray tNormal; uniform sampler2D tMacro;
const float SCALE[6] = float[6](2.3, 2.6, 3.4, 7.0, 2.1, 2.7);
vec3 gColor; vec3 gBump; float gHeight;
// One layer seen from above (or along an axis): colour, slopes along u and v, height.
void take(int layer, vec2 p, vec2 dx, vec2 dy) {
  float s = 1.0 / SCALE[layer];
  vec2 q = p * s; dx *= s; dy *= s;
  gColor = textureGrad(tColor, vec3(q, float(layer)), dx, dy).rgb;
  vec3 n = textureGrad(tNormal, vec3(q, float(layer)), dx, dy).rgb;
#ifdef FINE
  // The same picture larger and turned: takes over with distance, so that no pattern shows.
  float far = smoothstep(9.0, 45.0, vDist) * (layer == 3 ? 0.35 : 0.7);
  if (far > 0.0) {
    mat2 r = mat2(0.788, 0.616, -0.616, 0.788) * 0.19;
    gColor = mix(gColor, textureGrad(tColor, vec3(r * q, float(layer)), r * dx, r * dy).rgb, far);
  }
#endif
  gBump = vec3(n.x - 0.5, 0.5 - n.y, 0.0) * 2.0; gHeight = n.z;
}
`;

export const groundUniforms = (p: Pictures) => ({ tColor: { value: p.color }, tNormal: { value: p.normal }, tMacro: { value: p.macro } });

export type GroundKind = 'land' | 'road' | 'rock' | 'far';

/**
 * The ground's material. Vertices of `land` carry `mixes` = grass, scree, gravel, shade; the rest is dirt, and
 * steep parts turn into rock. `road` carries uv (across, metres along) and `edge` (metres from the edge, 1 = plain).
 */
export function groundMaterial(pictures: Pictures, kind: GroundKind, quality: number): MeshStandardMaterial {
  const m = new MeshStandardMaterial({ roughness: 1, metalness: 0 });
  m.name = kind;
  m.defines = { ...m.defines, ['KIND_' + kind.toUpperCase()]: 1 };
  if (quality > 0) m.defines.FINE = 1;
  m.customProgramCacheKey = () => `ground-${kind}-${quality > 0}`;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, groundUniforms(pictures), { tRoad: { value: pictures.road }, tFar: { value: pictures.mountains } });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
varying highp vec3 vWorld; varying vec3 vUpN; varying float vDist;
#ifdef KIND_LAND
attribute vec4 mixes; varying vec4 vMixes;
#endif
#ifdef KIND_ROAD
attribute vec3 lane; varying vec3 vLane;
#endif
#ifdef KIND_ROCK
varying float vFoot;
#endif`).replace('#include <fog_vertex>', `#include <fog_vertex>
vec4 wp = vec4(transformed, 1.0); vec3 wn = objectNormal;
#ifdef USE_INSTANCING
wp = instanceMatrix * wp; wn = mat3(instanceMatrix) * wn;
#endif
vWorld = (modelMatrix * wp).xyz; vUpN = normalize(wn); vDist = length(vWorld - cameraPosition);
#ifdef KIND_LAND
vMixes = mixes;
#endif
#ifdef KIND_ROAD
vLane = lane;
#endif
#ifdef KIND_ROCK
vFoot = position.y;
#endif`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying highp vec3 vWorld; varying vec3 vUpN; varying float vDist;
#ifdef KIND_LAND
varying vec4 vMixes;
#endif
#ifdef KIND_ROAD
varying vec3 vLane; uniform sampler2D tRoad;
#endif
#ifdef KIND_ROCK
varying float vFoot;
#endif
#ifdef KIND_FAR
uniform sampler2D tFar;
#endif
${GROUND_PARS}
vec3 sBase; vec3 sNormal; float sRough; float sOpen;
// Rock from the sides: two projections are enough, the top is covered by something else or by the third.
void takeRock(vec3 p, vec3 n, vec3 px, vec3 py, float size) {
  vec3 w = pow(abs(n), vec3(5.0)); w /= w.x + w.y + w.z;
  vec3 c = vec3(0.0), b = vec3(0.0); float h = 0.0;
  p /= size; px /= size; py /= size;
  if (w.x > 0.04) { take(3, vec2(p.z, -p.y), vec2(px.z, -px.y), vec2(py.z, -py.y)); c += gColor * w.x; b += vec3(0.0, -gBump.y, gBump.x) * w.x; h += gHeight * w.x; }
  if (w.z > 0.04) { take(3, vec2(p.x, -p.y), vec2(px.x, -px.y), vec2(py.x, -py.y)); c += gColor * w.z; b += vec3(gBump.x, -gBump.y, 0.0) * w.z; h += gHeight * w.z; }
  if (w.y > 0.04) { take(3, p.xz, px.xz, py.xz); c += gColor * w.y; b += vec3(gBump.x, 0.0, gBump.y) * w.y; h += gHeight * w.y; }
  float k = 1.0 / max(0.05, step(0.04, w.x) * w.x + step(0.04, w.y) * w.y + step(0.04, w.z) * w.z);
  gColor = c * k; gBump = b * k; gHeight = h * k;
}
void over(int layer, float amount, vec2 p, vec2 dx, vec2 dy, inout vec3 c, inout vec3 b, inout float h) {
  if (amount < 0.02) return;
  take(layer, p, dx, dy);
  float a = clamp((amount * 1.7 - 0.35 + (gHeight - h) * 0.9) * 2.2, 0.0, 1.0) * smoothstep(0.02, 0.2, amount);
  a = mix(a, 1.0, smoothstep(0.85, 1.0, amount));
  c = mix(c, gColor, a); b = mix(b, vec3(gBump.x, 0.0, gBump.y), a); h = mix(h, gHeight, a);
}
void ground() {
  vec3 N = normalize(vUpN);
  highp vec3 p = vWorld; vec3 px = dFdx(vWorld), py = dFdy(vWorld);
  vec3 macro = texture2D(tMacro, p.xz / 173.0).rgb, near = texture2D(tMacro, p.zx / 23.0).rgb;
  sRough = 0.95; sOpen = 1.0;
  vec3 c, b; float h;
#ifdef KIND_LAND
  take(1, p.xz, px.xz, py.xz); c = gColor; b = vec3(gBump.x, 0.0, gBump.y); h = gHeight;
  float ragged = (near.r - 0.5) * 0.9 + (macro.r - 0.5) * 0.5;
  over(2, clamp(vMixes.y + ragged * 4.0 * vMixes.y * (1.0 - vMixes.y), 0.0, 1.0), p.xz, px.xz, py.xz, c, b, h);
  over(0, clamp(vMixes.x + ragged * 4.0 * vMixes.x * (1.0 - vMixes.x), 0.0, 1.0), p.xz, px.xz, py.xz, c, b, h);
  over(4, clamp(vMixes.z - 0.5 * smoothstep(0.55, 0.85, near.b) * step(0.05, vMixes.z), 0.0, 1.0), p.xz, px.xz, py.xz, c, b, h);
  // Large, slow changes of tone: drier and greener stretches, paler soil.
  c *= mix(vec3(0.80, 0.84, 0.74), vec3(1.16, 1.10, 1.02), mix(macro.g, near.g, 0.35));
  // Low growth and bare spots, metres in size.
  float speck = texture2D(tMacro, vec2(p.x * 0.6 - p.z * 0.8, p.x * 0.8 + p.z * 0.6) / 71.0 + near.gb * 0.06).b;
  c *= mix(vec3(1.0), mix(vec3(0.70, 0.74, 0.66), vec3(1.10, 1.07, 1.02), smoothstep(0.12, 0.72, speck)), (0.25 + 0.75 * vMixes.x) * mix(1.0, 0.5, smoothstep(100.0, 400.0, vDist)));
  // Tufts too far away to be drawn one by one.
  vec2 tp = mat2(0.819, 0.574, -0.574, 0.819) * p.xz;
  float tuft = texture2D(tMacro, tp / 10.7 + near.rb * 0.12).g * 0.55 + texture2D(tMacro, tp.yx / 4.1).r * 0.45;
  c *= mix(1.0, mix(0.66, 1.06, smoothstep(0.28, 0.60, tuft)), smoothstep(4.0, 30.0, vDist) * mix(1.0, 0.35, smoothstep(60.0, 260.0, vDist)) * (0.15 + 0.85 * smoothstep(0.1, 0.7, vMixes.x)) * (1.0 - vMixes.z));
  float steep = smoothstep(0.86, 0.72, N.y + (near.b - 0.5) * 0.16 + (h - 0.5) * 0.08);
  if (steep > 0.01) {
    takeRock(p, N, px, py, 1.0);
    float a = clamp((steep * 1.7 - 0.35 + (gHeight - h) * 0.6) * 2.0, 0.0, 1.0);
    gColor *= mix(0.66, 1.08, macro.b) * mix(0.8, 1.12, texture2D(tMacro, vec2((p.x + p.z) / 90.0, p.y / 5.0)).r);
    c = mix(c, gColor, a); b = mix(b, gBump * 1.9, a); h = mix(h, gHeight, a); sRough = mix(0.95, 0.86, a);
  }
  sOpen = (0.55 + 0.45 * smoothstep(0.0, 0.55, h)) * (1.0 - 0.6 * vMixes.w);
  c *= 1.0 - 0.5 * vMixes.w;
#endif
#ifdef KIND_ROAD
  take(5, p.xz, px.xz, py.xz); c = gColor; b = vec3(gBump.x, 0.0, gBump.y) * 0.8; h = gHeight;
  c *= mix(0.86, 1.13, macro.r) * mix(0.93, 1.07, near.g);
  float rough = 0.86;
  if (vLane.z < 0.5) {
    vec2 uv = vec2(vLane.x, vLane.y / 26.0), dx = dFdx(uv), dy = dFdy(uv);
    vec3 r = textureGrad(tRoad, uv, dx, dy).rgb;
    // Cracks and stains a second time, mirrored and with another length: the repetition falls apart.
    vec2 uv2 = vec2(1.0 - uv.x, uv.y * 0.618 + 0.37);
    vec3 r2 = textureGrad(tRoad, uv2, vec2(-dx.x, dx.y * 0.618), vec2(-dy.x, dy.y * 0.618)).rgb;
    float some = smoothstep(0.38, 0.62, texture2D(tMacro, vec2(vLane.y / 640.0, 0.31)).g);
    float dark = mix(r.g, r2.g, some), crack = max(r.b * (1.0 - 0.7 * some), r2.b * some);
    c *= 1.0 - 0.52 * dark; rough -= 0.16 * dark;
    c = mix(c, c * 0.28, clamp(crack, 0.0, 1.0));
    float paint = r.r * smoothstep(0.12, 0.42, r.r + (h - 0.5) * 0.5 + (near.r - 0.5) * 0.25);
    paint *= 1.0 - 0.75 * crack;
    c = mix(c, vec3(0.60, 0.59, 0.55), paint * 0.88); rough = mix(rough, 0.68, paint); b *= 1.0 - 0.5 * paint;
  }
  // Sand and small stones creep in from the shoulder.
  float edge = vLane.z > 0.5 ? 2.0 : min(vLane.x, 1.0 - vLane.x) * 6.5;
  float creep = smoothstep(0.34, 0.0, edge - 0.28 * near.r - 0.14 * macro.b + 0.1);
  if (creep > 0.01) {
    take(4, p.xz, px.xz, py.xz);
    float a = clamp((creep * 1.8 - 0.5 + (gHeight - 0.5) * 1.1) * 2.2, 0.0, 1.0);
    c = mix(c, gColor, a); b = mix(b, vec3(gBump.x, 0.0, gBump.y), a); rough = mix(rough, 0.95, a);
  }
  sRough = rough;
#endif
#ifdef KIND_ROCK
  takeRock(p, N, px, py, 0.55); c = gColor * mix(0.86, 1.2, near.g); b = gBump * 1.2; h = gHeight; sRough = 0.88;
  float moss = smoothstep(0.55, 0.9, N.y) * smoothstep(0.45, 0.7, near.r);
  c = mix(c, c * vec3(1.02, 0.98, 0.78), moss);
  float foot = smoothstep(0.05, -0.55, vFoot);
  c *= mix(1.0, 0.7, foot); sOpen = (0.5 + 0.5 * smoothstep(0.0, 0.6, h)) * mix(1.0, 0.5, foot);
#endif
#ifdef KIND_FAR
  vec3 baked = texture2D(tFar, vec2((p.x + 6918.0) / 14336.0, (p.z + 7018.0) / 14336.0)).rgb;
  vec2 g = baked.rg * 2.0 - 1.0;
  N = normalize(vec3(g.x, sqrt(max(0.02, 1.0 - dot(g, g))), g.y));
  takeRock(p, N, px, py, 9.0); c = gColor * vec3(1.26, 1.19, 1.10); b = gBump * 0.9; h = gHeight;
  vec3 wide = texture2D(tMacro, p.xz / 1900.0).rgb;
  c *= mix(0.72, 1.18, near.g * 0.3 + macro.b * 0.7) * mix(vec3(0.93, 0.95, 1.0), vec3(1.08, 1.0, 0.9), wide.r);
  // Bands of the rock show on the steep faces.
  float band = texture2D(tMacro, vec2((p.x + p.z) / 5200.0, p.y / 420.0)).r;
  c *= mix(1.0, mix(0.78, 1.16, band), smoothstep(0.85, 0.6, N.y));
  float soft = smoothstep(0.70, 0.86, N.y + (macro.r - 0.5) * 0.14 + (h - 0.5) * 0.08);
  vec3 scree = vec3(0.262, 0.232, 0.198) * mix(0.82, 1.14, near.r);
  vec3 dry = vec3(0.285, 0.232, 0.125) * mix(0.75, 1.15, macro.g);
  float green = smoothstep(700.0, 120.0, p.y + (wide.g - 0.5) * 420.0);
  c = mix(c, mix(scree, dry, green), soft * 0.9);
  // Darker growth: follows height, hollows and the slopes turned away from the sun, with wide soft borders.
  vec3 slow = texture2D(tMacro, vec2(p.x * 0.8 + p.z * 0.6, p.z * 0.8 - p.x * 0.6) / 3100.0).rgb;
  float moist = 0.55 * slow.g + 0.45 * wide.b + 0.55 * (N.x * 0.7 + N.z * 0.3) + 0.12 * (macro.r - 0.5);
  float wood = green * smoothstep(0.30, 0.85, moist) * smoothstep(0.55, 0.8, N.y) * smoothstep(20.0, 140.0, p.y);
  c = mix(c, vec3(0.115, 0.112, 0.062) * mix(0.8, 1.2, near.g), wood * 0.62);
  float snow = smoothstep(0.35, 0.62, baked.b + (h - 0.5) * 0.35 + (near.r - 0.5) * 0.25);
  c = mix(c, vec3(0.86, 0.89, 0.93), snow); b *= 1.0 - 0.75 * snow; sRough = mix(0.95, 0.7, snow);
#endif
  sBase = c;
  sNormal = normalize(N + b * vec3(1.0, 0.8, 1.0));
}`)
      .replace('#include <map_fragment>', 'ground(); diffuseColor.rgb = sBase;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = sRough;')
      .replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix * vec4(sNormal, 0.0)).xyz);')
      .replace('#include <aomap_fragment>', `// Shadows of clouds on the slopes; not close by, where the bike would not share them.
float cloud = 0.62 * smoothstep(0.56, 0.74, texture2D(tMacro, vWorld.xz / 2600.0 + 0.23).b) * smoothstep(110.0, 320.0, vDist);
reflectedLight.directDiffuse *= 1.0 - cloud; reflectedLight.directSpecular *= 1.0 - cloud;
reflectedLight.indirectDiffuse *= sOpen; reflectedLight.indirectSpecular *= sOpen;`);
  };
  return m;
}
