// Puts the parts together and keeps the time: the ride in exact steps, everything seen once per picture.
import { ACESFilmicToneMapping, PerspectiveCamera, Scene, WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { BikeView } from './game/bike.ts';
import { Cameras } from './game/cameras.ts';
import { Input } from './game/input.ts';
import { Rider } from './game/rider.ts';
import { Sparks } from './game/sparks.ts';
import { CRUISER } from './physics/bikes.ts';
import { Collide } from './physics/collide.ts';
import type { Fall } from './physics/fall.ts';
import { Moto, STEP } from './physics/moto.ts';
import { RideAudio } from './audio/audio.ts';
import { Ui, type Settings } from './ui/ui.ts';
import { createWorld } from './world/world.ts';

const KEY = 'rideline', phone = matchMedia('(pointer:coarse)').matches, settings: Settings = { sound: true, quality: phone ? 1 : 2, gears: 'auto', steer: 1 };
try { Object.assign(settings, JSON.parse(localStorage.getItem(KEY) ?? '{}')); } catch { /* A fresh start is fine. */ }
const canvas = document.getElementById('view') as HTMLCanvasElement, bar = document.querySelector('#load b') as HTMLElement, progress = (p: number) => { bar.style.width = p + '%'; };
const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); renderer.toneMapping = ACESFilmicToneMapping; renderer.shadowMap.enabled = true;
const scene = new Scene(), camera = new PerspectiveCamera(55, 1, 0.2, 9000), audio = new RideAudio();
const sharp = () => Math.min(devicePixelRatio, [1, 1.35, 2][settings.quality]);
function fit() { renderer.setPixelRatio(sharp()); renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }
addEventListener('resize', fit); fit();

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); let parts = 0; const got = <T>(x: T) => { progress(15 + ++parts * 25); return x; };
const [bikeFile, riderFile, world] = await Promise.all([loader.loadAsync('models/bike.glb').then(got), loader.loadAsync(settings.quality ? 'models/rider.glb' : 'models/rider_lod.glb').then(got), Promise.resolve().then(() => createWorld(scene, renderer, settings.quality as 0 | 1 | 2)).then(got)]);
const moto = new Moto(CRUISER, world.ground), bike = new BikeView(bikeFile.scene), rider = new Rider(riderFile.scene), collide = new Collide(world.obstacles), cameras = new Cameras(camera, world.ground);
const sparks = new Sparks(); scene.add(bike.root, rider.root, sparks.root); riderFile.scene.traverse(o => { if ((o as { isMesh?: boolean }).isMesh) o.castShadow = true; });
/* Comes a moment later; until then the full model throws its own shadow. */ loader.loadAsync('models/bike_lod.glb').then(f => bike.shadowFrom(f.scene)).catch(() => { /* Then it stays so. */ });
const seat = { seat: bike.part('seat'), gripL: bike.part('grip_l'), gripR: bike.part('grip_r'), pegL: bike.part('peg_l'), pegR: bike.part('peg_r'), ground: 0 };
const s0 = world.road.start; moto.place(s0.x, s0.z, s0.heading);

/** Rapier is large and only needed for a fall: it comes when the game can already be played. */
let falls: typeof import('./physics/fall.ts') | null = null;
let mode: 'menu' | 'ride' | 'fall' = 'menu', fall: Fall | null = null, last = 0, left = 0, time = 0, away = false, saidOff = 0;
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(settings)); } catch { /* Then not. */ } };
const apply = () => { moto.auto = settings.gears === 'auto'; input.sensitivity = settings.steer; audio.mute(!settings.sound); };
const ui = new Ui(document.getElementById('ui')!, settings, { change() { save(); apply(); fit(); world.setQuality(settings.quality as 0 | 1 | 2); audio.click(); }, go, camera: look, pause, reset });
const input = new Input(ui.root, p => { if (p === 'any') { audio.wake(); return; } if (p === 'pause') { if (mode === 'menu') go(); else pause(); return; } if (mode === 'menu') return; if (p === 'camera') look(); if (p === 'reset') reset(); });
function look() { cameras.first = !cameras.first; cameras.reset(); }
function go() { audio.wake(); if (mode === 'menu') { mode = fall ? 'fall' : 'ride'; ui.menu(false); audio.sleep(false); if (!started) { started = true; audio.start(); ui.say(ui.root.classList.contains('touch') ? 'Gas on the right, bar on the left' : 'W to ride, A and D to lean', 5); } } }
let started = false;
function pause() { if (mode === 'menu') return; mode = 'menu'; input.release(); ui.menu(true, 'Continue'); audio.sleep(true); }
/** Back on the road, upright, where he left it. */
function reset(x = moto.x, z = moto.z) { fall?.end(); fall = null; const r = world.road.toRoad(x, z); moto.place(r.x, r.z, r.heading); cameras.reset(); mode = 'ride'; bike.root.quaternion.identity(); }
document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); }); addEventListener('blur', () => input.release());

function step() {
  input.gears(); moto.step(input.controls); collide.step(moto); if (moto.shifted) audio.shift(); if (moto.landed > 2.5) audio.clunk(Math.min(1, moto.landed / 7)); if (collide.graze > 1) audio.clunk(Math.min(1, collide.graze / 5));
}
let byHand = false;
function frame(now: number) { requestAnimationFrame(frame); const dt = Math.min(0.1, (now - last) / 1000 || 0); last = now; if (!document.hidden && !byHand) tick(dt, now); }
function tick(dt: number, now: number) {
  const live = mode !== 'menu'; if (live) time += dt;
  input.locked = mode !== 'ride'; input.update(dt, Math.abs(moto.speed));
  if (mode === 'ride') { left += dt; while (left >= STEP && !moto.crashed) { left -= STEP; step(); }
    if (moto.crashed) { mode = 'fall'; left = 0; audio.crash(Math.min(1, Math.abs(moto.speed) / 25)); draw(0, dt, now); if (falls) fall = new falls.Fall(moto, bike.root, bike.body, rider, world.ground, world.obstacles); ui.say('Ouch. Back on the road in a moment.', 2.6); } }
  if (mode === 'fall' && !fall && !away) { away = true; ui.dark(true); setTimeout(() => { reset(); away = false; ui.dark(false); }, 700); }
  if (mode === 'fall' && fall) { const done = fall.update(dt); if (fall.blow > 3) { audio.crash(Math.min(1, fall.blow / 14)); fall.blow = 0; } if (done && !away) { away = true; ui.dark(true); setTimeout(() => { const p = fall!.place; reset(p.x, p.z); away = false; ui.dark(false); }, 320); } }
  draw(mode === 'ride' ? left : 0, live ? dt : 0, now);
}
/** What is seen lies up to one step ahead of the last exact step: at 144 pictures a second nothing trembles. */
function draw(ahead: number, dt: number, now: number) {
  const m = moto, keep = [m.x, m.y, m.z, m.course, m.lean, m.pitch]; if (ahead) { m.x += Math.sin(m.course) * m.speed * ahead; m.z += Math.cos(m.course) * m.speed * ahead; m.y += m.vy * ahead; m.course += m.speed * m.bend * ahead; m.lean += m.leanRate * ahead; m.pitch += m.pitchRate * ahead; }
  let fx = m.x, fy = m.y, fz = m.z;
  if (fall) { const h = fall.hips, p = fall.place; fx = (h.x + p.x) / 2; fy = Math.min(h.y, p.y) - 0.3; fz = (h.z + p.z) / 2; m.speed = fall.sliding; }
  else {
    bike.update(m, m.x, m.y, m.z, now); bike.root.updateMatrixWorld(true); seat.ground = m.under.c.y;
    rider.update(bike.body, seat, { lean: m.lean, surge: Math.max(-1, Math.min(1, m.accel / 7)), steer: m.steer, look: Math.max(-0.9, Math.min(0.9, Math.atan(m.bend * Math.min(30, 6 + m.speed)) * 1.2)), stand: m.airborne ? 1 : m.speed > 4 && (m.under.r.surface === 'gravel' || m.under.r.surface === 'dirt' || m.under.r.surface === 'grass') ? 0.55 : 0, footDown: m.speed < 1.2 && mode !== 'menu' || m.speed < 0.3 ? 1 : 0, back: m.spec.back, knees: m.spec.knees, elbows: m.spec.elbows, speed: m.speed, time, headless: cameras.first && !fall }, dt || 1e-4);
  }
  { // The peg on the inner side of the bend.
    const metal = m.under.r.surface === 'asphalt' || m.under.r.surface === 'wet' ? m.touch * Math.min(1, m.speed / 8) : 0, side = Math.sign(m.lean) * 0.42, h = m.heading; sparks.update(dt, fall ? 0 : metal, m.x + Math.cos(h) * side, m.under.c.y, m.z - Math.sin(h) * side, Math.sin(h) * m.speed, Math.cos(h) * m.speed); }
  const first = cameras.first; if (fall) cameras.first = false; cameras.update(m, fx, fy, fz, bike.part('eye'), rider.bones.get('head')!, dt || 1e-4, time); cameras.first = first;
  world.update(camera, dt, { x: fx, y: fy, z: fz }); ui.update(m, now); const off = m.under.r.surface;
  if (mode === 'ride' && (off === 'grass' || off === 'rock') && m.speed > 6 && now - saidOff > 25000) { saidOff = now; ui.say('Soft ground: be gentle with the bar', 2.5); }
  audio.update({ rpm: m.rpm, throttle: m.throttle, load: m.throttle > 0.05 ? m.throttle : -Math.min(1, m.rpm / m.spec.redline), speed: Math.abs(m.speed), surface: m.under.r.surface, slip: fall ? 0 : m.slip, airborne: m.airborne, sliding: fall ? Math.min(1, fall.sliding / 12) : m.touch * 0.45 * Math.min(1, m.speed / 8), firstPerson: cameras.first && !fall, engineOn: started && !fall }, dt);
  [m.x, m.y, m.z, m.course, m.lean, m.pitch] = keep; renderer.render(scene, camera);
}
await Promise.race([world.ready, new Promise(r => setTimeout(r, 8000))]); apply(); ui.menu(true); progress(100); draw(0, 0, performance.now()); requestAnimationFrame(t => { last = t; frame(t); }); document.getElementById('load')!.classList.add('gone'); setTimeout(() => document.getElementById('load')!.remove(), 700);
void audio.load(); void import('./physics/fall.ts').then(async f => { await f.loadFall(); falls = f; }).catch(() => { /* Then a fall is only a dark moment. */ });
/** For the automatic checks: a look and a hand. */
(window as unknown as { ride: unknown }).ride = { moto, input, cameras, renderer, world, camera, rider, bike, scene, go, reset, settings, look, /** Checks may run the time themselves. */ hand(yes: boolean) { byHand = yes; }, tick: (dt: number) => tick(dt, performance.now()), get mode() { return mode; }, get fall() { return fall; } };
