// Puts the test world together. Everything stands on `ground`, which the physics use too.
import { ACESFilmicToneMapping, PCFShadowMap, type Camera, type DirectionalLight, type Object3D, type Scene, type WebGLRenderer } from 'three';
import { createGround, type Ground } from './ground.ts';
import { followSun, LATE_MORNING, makeFog, makeSky, makeSun, skyLight, useHaze } from './light.ts';
import { groundMaterial, loadPictures } from './materials.ts';
import { createObstacles, type Obstacle } from './obstacles.ts';
import { createPlacement } from './placement.ts';
import { Plants } from './plants.ts';
import { road, type Road } from './road.ts';
import { buildAsphalt, buildRoadside } from './roadside.ts';
import { buildLand, buildMountains, buildRiver, loadMountains, Pieces, Shade } from './terrain.ts';

export type Quality = 0 | 1 | 2;
export interface World {
  ground: Ground; road: Road; obstacles: Obstacle[]; sun: DirectionalLight;
  /** Call every frame. `focus`: the point that needs the sharpest shadows (the bike); without it a point ahead of the camera. */
  update(camera: Camera, dt: number, focus?: { x: number; y: number; z: number }): void;
  setQuality(q: Quality): void;
  /** Fulfilled when all textures and the mountains are there; before that the world shows plain colours. */
  ready: Promise<void>;
}

export function createWorld(scene: Scene, renderer: WebGLRenderer, quality: Quality): World {
  const day = LATE_MORNING;
  useHaze(day);
  renderer.toneMapping = ACESFilmicToneMapping; renderer.toneMappingExposure = day.exposure;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFShadowMap;
  scene.fog = makeFog(day);

  const ground = createGround(), placement = createPlacement(ground), obstacles = createObstacles(ground, placement);
  const { pictures, ready: loaded } = loadPictures(renderer, quality);
  const land = groundMaterial(pictures, 'land', quality), asphalt = groundMaterial(pictures, 'road', quality);
  const rock = groundMaterial(pictures, 'rock', quality), far = groundMaterial(pictures, 'far', quality);
  const plants = new Plants(ground, placement, pictures, rock);
  const sky = makeSky(day, pictures.clouds), sun = makeSun(day);
  const pieces = new Pieces(), roadside = buildRoadside(ground, placement, pictures);
  const add = (...o: Object3D[]) => scene.add(...o);
  add(sky, sun, sun.target, buildLand(ground, new Shade(placement, day.sun), land, quality, pieces), buildAsphalt(ground, asphalt, pieces), roadside, buildRiver(ground, pictures, plants.time), plants.group);
  scene.environment = skyLight(renderer, sky);
  scene.environmentIntensity = day.fill;

  const ready = Promise.all([
    loaded.then(() => {
      plants.paint(renderer);
      scene.environment?.dispose();
      scene.environment = skyLight(renderer, sky); // now with clouds
    }),
    loadMountains().then((h) => add(buildMountains(h, far, quality))),
  ]).then(() => {});

  const setQuality = (q: Quality) => {
    const size = [1024, 2048, 2048][q], half = [24, 34, 42][q], cam = sun.shadow.camera;
    if (sun.shadow.mapSize.x !== size) { sun.shadow.map?.dispose(); sun.shadow.map = null; sun.shadow.mapSize.set(size, size); }
    cam.left = cam.bottom = -half; cam.right = cam.top = half; cam.near = 1; cam.far = 260;
    cam.updateProjectionMatrix();
    plants.setQuality(q);
    // On weak phones only what stands close to the road or is large casts a shadow.
    roadside.traverse((o) => { if (o.name !== 'signs') o.castShadow = q > 0 || o.name === 'rail' || o.name === 'walls'; });
  };
  setQuality(quality);

  const e = { x: 0, y: 0, z: 0 };
  return {
    ground, road, obstacles, sun, ready, setQuality,
    update(camera, dt, focus) {
      plants.update(camera, dt);
      const m = camera.matrixWorld.elements, half = sun.shadow.camera.right, l = Math.hypot(m[8], m[10]) || 1;
      pieces.swap(m[12], m[13], m[14]);
      // The box lies ahead of the camera, but the point asked for stays well inside.
      e.x = m[12] - (m[8] / l) * half * 0.72; e.y = m[13]; e.z = m[14] - (m[10] / l) * half * 0.72;
      if (focus) {
        const dx = e.x - focus.x, dz = e.z - focus.z, d = Math.hypot(dx, dz), most = half * 0.75;
        if (d > most) { e.x = focus.x + (dx / d) * most; e.z = focus.z + (dz / d) * most; }
        e.y = focus.y;
      } else e.y -= 1.5;
      followSun(sun, day, e.x, e.y, e.z);
    },
  };
}
