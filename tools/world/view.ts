// Test page for the world alone. ?s=metres&o=offset&h=height&look=ahead in metres&fov=&q=quality
// or ?eye=x,y,z&at=x,y,z (y above the ground). Without either, it rides along the road.
import { BoxGeometry, Mesh, MeshStandardMaterial, PerspectiveCamera, Scene, WebGLRenderer } from 'three';
import { createWorld, type Quality } from '../../src/world/world.ts';

const q = new URLSearchParams(location.search), num = (k: string, d: number) => Number(q.get(k) ?? d);
const renderer = new WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(innerWidth, innerHeight);
document.body.append(renderer.domElement);
const scene = new Scene(), camera = new PerspectiveCamera(num('fov', 62), innerWidth / innerHeight, 0.1, 12000);
const t0 = performance.now();
const world = createWorld(scene, renderer, num('q', 1) as Quality);
const built = performance.now() - t0;
const hit = { y: 0, nx: 0, ny: 1, nz: 0, surface: 'dirt' as const };
const place = (s: number, o: number, h: number, look: number) => {
  const a = world.road.at(s), b = world.road.at(s + look), x = a.x + Math.cos(a.heading) * o, z = a.z - Math.sin(a.heading) * o;
  camera.position.set(x, world.ground.sample(x, z, hit).y + h, z);
  const y = world.ground.sample(b.x, b.z, hit).y;
  camera.lookAt(b.x, y + num('lh', h * 0.75), b.z);
};
const shot = async (p: Record<string, string>) => {
  for (const [k, v] of Object.entries(p)) q.set(k, v);
  camera.fov = num('fov', 62); camera.updateProjectionMatrix();
  if (p.eye) {
    const [a, b] = [p.eye, p.at].map((t) => t.split(',').map(Number));
    camera.position.set(a[0], world.ground.sample(a[0], a[2], hit).y + a[1], a[2]);
    camera.lookAt(b[0], world.ground.sample(b[0], b[2], hit).y + b[1], b[2]);
  } else place(num('s', 60), num('o', 1.6), num('h', 1.55), num('look', 25));
  camera.updateMatrixWorld();
  world.update(camera, 0.016);
  renderer.info.autoReset = false; renderer.info.reset();
  renderer.render(scene, camera);
  return { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, built };
};
if (q.has('post')) { // a thin post in the left lane: does its shadow begin at its foot?
  const a = world.road.at(64), post = new Mesh(new BoxGeometry(0.05, 0.6, 0.05), new MeshStandardMaterial({ color: 0xcc3311 }));
  const x = a.x + 1.6; post.position.set(x, world.ground.sample(x, a.z, hit).y + 0.3, a.z); post.castShadow = true; scene.add(post);
}
Object.assign(window, { shot, world, scene, renderer });
await world.ready;
document.title = 'ready';
if (!q.has('still')) {
  let s = 60, last = performance.now();
  renderer.setAnimationLoop((now) => { const dt = Math.min(0.05, (now - last) / 1000); last = now; s += dt * 18; place(s, 1.6, 1.55, 25); camera.updateMatrixWorld(); world.update(camera, dt); renderer.render(scene, camera); });
}
