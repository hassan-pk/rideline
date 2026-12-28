// Light of the day in one table, the sky, and the haze. Golden hour will be a second table.
import {
  BackSide, Color, DirectionalLight, FogExp2, Mesh, PMREMGenerator, Scene, ShaderChunk, ShaderMaterial, SphereGeometry, Vector3,
  type Texture, type WebGLRenderer,
} from 'three';

export interface Day {
  /** Direction to the sun. */ sun: [number, number, number];
  sunColor: [number, number, number]; sunPower: number;
  zenith: [number, number, number]; horizon: [number, number, number];
  /** Haze in the shade and towards the sun. */ haze: [number, number, number]; hazeSun: [number, number, number];
  /** Haze per metre at the valley floor, and the height over which it thins out. */ hazeDensity: number; hazeHeight: number;
  /** Light coming back from the ground. */ ground: [number, number, number];
  cloud: [number, number, number]; cloudShade: [number, number, number];
  skyPower: number; /** How strongly the sky lights things. */ fill: number; exposure: number;
}
export const LATE_MORNING: Day = {
  sun: [-0.72, 0.6, -0.3], sunColor: [1, 0.93, 0.82], sunPower: 5.8,
  zenith: [0.075, 0.2, 0.52], horizon: [0.5, 0.67, 0.86],
  haze: [0.42, 0.56, 0.74], hazeSun: [0.86, 0.84, 0.78], hazeDensity: 0.000085, hazeHeight: 1500,
  ground: [0.26, 0.22, 0.17], cloud: [1.25, 1.22, 1.18], cloudShade: [0.5, 0.57, 0.68],
  skyPower: 1.0, fill: 0.62, exposure: 0.78,
};

const v3 = (c: readonly number[]) => `vec3(${c.map((x) => x.toFixed(4)).join(',')})`;
const unit = (c: readonly number[]) => { const l = Math.hypot(...c); return c.map((x) => x / l); };

/**
 * Haze for every material of the game: thinner with height, brighter towards the sun, and added before
 * tone mapping (three adds its fog after it, which looks milky). Must run before materials compile.
 */
export function useHaze(day: Day): void {
  const s = v3(unit(day.sun));
  ShaderChunk.fog_pars_vertex = `#ifdef USE_FOG
varying highp vec3 vFogWorld;
#endif`;
  ShaderChunk.fog_vertex = `#ifdef USE_FOG
vFogWorld = transpose(mat3(viewMatrix)) * (mvPosition.xyz - viewMatrix[3].xyz);
#endif`;
  ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
uniform vec3 fogColor;
uniform float fogDensity;
varying highp vec3 vFogWorld;
vec3 addHaze(vec3 c) {
  highp vec3 d = vFogWorld - cameraPosition;
  float len = length(d);
  float rise = d.y / ${day.hazeHeight.toFixed(1)};
  float thin = abs(rise) < 0.001 ? 1.0 : (1.0 - exp(-rise)) / rise;
  float amount = 1.0 - exp(-fogDensity * len * thin * exp(-cameraPosition.y / ${day.hazeHeight.toFixed(1)}));
  float glow = pow(max(dot(d / max(len, 0.001), ${s}), 0.0), 5.0);
  return mix(c, mix(fogColor, ${v3(day.hazeSun)}, 0.65 * glow), amount);
}
#endif`;
  ShaderChunk.fog_fragment = '';
  if (!ShaderChunk.opaque_fragment.includes('addHaze')) ShaderChunk.opaque_fragment += `
#ifdef USE_FOG
gl_FragColor.rgb = addHaze(gl_FragColor.rgb);
#endif`;
}
export const makeFog = (day: Day) => { const f = new FogExp2(0xffffff, day.hazeDensity); f.color.setRGB(...day.haze); return f; };

export function makeSky(day: Day, clouds: Texture): Mesh<SphereGeometry, ShaderMaterial> {
  const m = new ShaderMaterial({
    side: BackSide, depthWrite: false, depthTest: false, fog: false,
    uniforms: { clouds: { value: clouds }, disc: { value: 1 } },
    vertexShader: `varying vec3 vDir;
void main() { vDir = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }`,
    fragmentShader: `uniform sampler2D clouds; uniform float disc; varying vec3 vDir;
void main() {
  vec3 d = normalize(vDir), sun = ${v3(unit(day.sun))};
  float up = max(d.y, 0.0), s = max(dot(d, sun), 0.0);
  vec3 c = mix(${v3(day.horizon)}, ${v3(day.zenith)}, 1.0 - pow(1.0 - up, 3.2));
  c = mix(${v3(day.haze)}, c, smoothstep(-0.02, 0.16, d.y));
  c += ${v3(day.sunColor)} * (0.10 * pow(s, 6.0) + 0.35 * pow(s, 60.0) + 1.2 * pow(s, 900.0));
  float a = atan(d.x, d.z) / 6.2831853 + 0.5, e = asin(clamp(d.y, 0.0, 1.0)) / 1.5707963;
  vec2 uv = vec2(a + 0.13, e);
  // atan jumps behind us; explicit derivatives keep the seam away.
  vec2 dx = dFdx(uv), dy = dFdy(uv); dx.x -= floor(dx.x + 0.5); dy.x -= floor(dy.x + 0.5);
  vec2 k = textureGrad(clouds, uv, dx, dy).rg;
  float cover = smoothstep(0.12, 0.75, k.r) * smoothstep(0.0, 0.10, e) * smoothstep(1.0, 0.85, e) * 0.92;
  vec3 cl = mix(${v3(day.cloudShade)}, ${v3(day.cloud)}, smoothstep(0.35, 0.95, k.g)) * (1.0 + 0.5 * pow(s, 8.0));
  cl = mix(${v3(day.haze)} * 1.25, cl, smoothstep(0.02, 0.35, e));
  c = mix(c, cl, cover);
  c += disc * vec3(60.0, 54.0, 45.0) * smoothstep(0.99990, 0.99996, s) * (1.0 - cover);
  c = mix(${v3(day.ground)}, c, smoothstep(-0.06, -0.01, d.y));
  gl_FragColor = vec4(c * ${day.skyPower.toFixed(3)}, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`,
  });
  const mesh = new Mesh(new SphereGeometry(1, 32, 14), m);
  mesh.frustumCulled = false; mesh.renderOrder = -10; mesh.name = 'sky';
  return mesh;
}

/** Light from the whole sky and from the ground, for every material. */
export function skyLight(renderer: WebGLRenderer, sky: Mesh<SphereGeometry, ShaderMaterial>): Texture {
  const pm = new PMREMGenerator(renderer), scene = new Scene();
  const copy = new Mesh(sky.geometry, sky.material);
  copy.scale.setScalar(10); copy.frustumCulled = false;
  scene.add(copy);
  sky.material.uniforms.disc.value = 0; // the sun itself is the directional light
  const t = pm.fromScene(scene, 0, 0.1, 100, { size: 128 });
  sky.material.uniforms.disc.value = 1;
  pm.dispose();
  return t.texture;
}

export function makeSun(day: Day): DirectionalLight {
  const sun = new DirectionalLight(new Color().setRGB(...day.sunColor), day.sunPower);
  sun.castShadow = true; sun.name = 'sun';
  sun.position.set(...day.sun);
  // Small on purpose: the ground casts no shadow, and a larger bias lifts the shadow off the tyres.
  sun.shadow.bias = -0.00006; sun.shadow.normalBias = 0.012;
  return sun;
}

const right = new Vector3(), up = new Vector3(), dir = new Vector3();
/** Puts the shadow's box around a point, moving in whole texels so that edges do not crawl. */
export function followSun(sun: DirectionalLight, day: Day, x: number, y: number, z: number): void {
  dir.set(...day.sun).normalize();
  right.set(0, 1, 0).cross(dir).normalize(); up.crossVectors(dir, right);
  const cam = sun.shadow.camera, texel = (cam.right - cam.left) / sun.shadow.mapSize.x;
  const a = Math.round((x * right.x + y * right.y + z * right.z) / texel) * texel;
  const b = Math.round((x * up.x + y * up.y + z * up.z) / texel) * texel;
  const c = x * dir.x + y * dir.y + z * dir.z;
  sun.target.position.set(right.x * a + up.x * b + dir.x * c, right.y * a + up.y * b + dir.y * c, right.z * a + up.z * b + dir.z * c);
  sun.position.copy(sun.target.position).addScaledVector(dir, 140);
  sun.target.updateMatrixWorld();
}
