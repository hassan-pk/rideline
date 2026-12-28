// The drawn motorcycle: takes the numbers of the physics and moves every part that moves on a real one.
import { CanvasTexture, Color, Mesh, MeshStandardMaterial, Object3D, SRGBColorSpace, SpotLight, Vector3 } from 'three';
import type { Moto } from '../physics/moto.ts';
const TYRE = 0.065;

export class BikeView {
  readonly root = new Object3D(); /** Leans and pitches with the bike; x left, y up, z forward. */ readonly body = new Object3D(); private parts = new Map<string, Object3D>(); private rest = new Map<string, Vector3>();
  private rake: number; private armLength: number; private armRest: number; private lamp: SpotLight; private tail: MeshStandardMaterial | null = null; private head: MeshStandardMaterial | null = null; private dash: CanvasRenderingContext2D | null = null; private dashTex: CanvasTexture | null = null; private shown = ''; private dashAt = 0;
  constructor(model: Object3D) {
    this.root.add(this.body); this.body.add(model); model.updateWorldMatrix(true, true);
    for (const n of ['frame', 'steer', 'fork_lower', 'wheel_front', 'swingarm', 'wheel_rear', 'lever_clutch', 'lever_brake', 'grip_l', 'grip_r', 'peg_l', 'peg_r', 'seat', 'eye', 'light_front', 'exhaust_end']) { const o = model.getObjectByName(n); if (!o) throw new Error('bike without ' + n); this.parts.set(n, o); this.rest.set(n, o.position.clone()); }
    { const up = new Vector3(0, 1, 0).transformDirection(this.part('steer').matrixWorld); this.rake = Math.acos(Math.min(1, Math.abs(up.y))); } const arm = this.rest.get('wheel_rear')!; this.armLength = Math.hypot(arm.y, arm.z); this.armRest = this.part('swingarm').rotation.x;
    const find = (name: string) => { let m: MeshStandardMaterial | null = null; model.traverse(o => { const x = (o as Mesh).material as MeshStandardMaterial | undefined; if (x?.name === name) m = x; }); return m as MeshStandardMaterial | null; };
    this.tail = find('taillight'); this.head = find('headlight'); if (this.tail) this.tail.emissive = new Color('#ff1a0a'); if (this.head) { this.head.emissive = new Color('#fff1d8'); this.head.emissiveIntensity = 1.2; }
    this.lamp = new SpotLight('#ffeacc', 0, 70, 0.5, 0.6, 1.4); this.part('light_front').add(this.lamp, this.lamp.target); this.lamp.target.position.set(0, -0.12, 3);
    const screen = find('dash_screen'); if (screen) { const c = document.createElement('canvas'); c.width = 512; c.height = 288; this.dash = c.getContext('2d')!; this.dashTex = new CanvasTexture(c); this.dashTex.colorSpace = SRGBColorSpace; this.dashTex.flipY = false; screen.color.set('#000'); screen.map = null; screen.emissive.set('#fff'); screen.emissiveMap = this.dashTex; screen.emissiveIntensity = 1; screen.roughness = 0.25; screen.needsUpdate = true; }
    model.traverse(o => { if ((o as Mesh).isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  }
  /** The simple model throws the shadow: from above nobody sees the difference, and it has a tenth of the triangles. */
  shadowFrom(simple: Object3D) {
    const cast: Mesh[] = []; simple.traverse(o => { if ((o as Mesh).isMesh && /_(parts|paint|seat)$/.test(o.name) && this.parts.has(o.parent!.name)) cast.push(o as Mesh); }); if (cast.length < 6) return;
    this.body.traverse(o => { o.castShadow = false; }); const unseen = new MeshStandardMaterial({ colorWrite: false, depthWrite: false });
    for (const o of cast) { const to = this.part(o.parent!.name); o.material = unseen; o.castShadow = true; o.receiveShadow = false; to.add(o); }
  }
  part(n: string) { return this.parts.get(n)!; }
  /** `dark`: 0 day .. 1 night. */
  update(m: Moto, x: number, y: number, z: number, now: number, dark = 0) {
    const s = m.spec, v = Math.abs(m.speed), h = m.heading, sin = Math.sin(h), cos = Math.cos(h), b = s.cgX, roll = m.lean;
    // The point between tyre and road wanders over the round tyre: the bike rolls on it instead of turning on a knife edge.
    this.root.position.set(x - sin * b, y - Math.sin(m.pitch) * b + TYRE * (1 - Math.cos(roll)), z - cos * b); this.root.rotation.set(-m.pitch, h, 0, 'YXZ'); this.body.position.x = -Math.sin(roll) * TYRE * 0.4; this.body.rotation.z = -roll - this.shake(m);
    // At walking pace a rider is never quite still: the bar hunts for the balance and the bike answers half a second later.
    const slow = Math.min(1, Math.max(0, (v - 0.3) / 0.7)) * Math.min(1, Math.max(0, (4.5 - v) / 3)), hunt = (t: number) => Math.sin(t * 5.1) * 0.6 + Math.sin(t * 7.3 + 1) * 0.4, most = 0.0135 * s.gyro; this.body.rotation.z += slow * most * 0.33 * hunt(m.time - 0.5);
    const sagF = s.mass * 9.81 * b / s.wheelbase / s.springF, sagR = s.mass * 9.81 * (1 - b / s.wheelbase) / s.springR, front = Math.max(-0.12, Math.min(0.15, m.pressF - sagF)), rear = Math.max(-0.12, Math.min(0.15, m.pressR - sagR));
    this.part('fork_lower').position.copy(this.rest.get('fork_lower')!); this.part('fork_lower').position.y += front / Math.cos(this.rake); this.part('swingarm').rotation.x = this.armRest + Math.asin(rear / this.armLength);
    this.part('steer').rotation.order = 'XYZ'; this.turnBar(m.steer + slow * most * hunt(m.time)); this.part('wheel_front').rotation.x = m.turnF; this.part('wheel_rear').rotation.x = m.turnR; this.part('lever_brake').rotation.y = -m.frontBrake * 0.22;
    if (this.tail) this.tail.emissiveIntensity = m.frontBrake + m.rearBrake > 0.05 ? 3.5 : 0.5; this.lamp.intensity = dark * 220; this.lamp.visible = dark > 0.02;
    if (this.dash && now - this.dashAt > 60) { this.dashAt = now; this.drawDash(m); }
  }
  /** Every firing is a kick, and the gaps between them are the character of the engine. With more revs the kicks melt together. */
  private shake(m: Moto) {
    if (!m.engineOn) return 0; const s = m.spec, cycle = 120 / m.rpm; let at = 0, sum = 0; for (const gap of s.beat) { let since = m.phase - at / 720; if (since < 0) since++; sum += Math.exp(-since * cycle * 24) * Math.sin(since * cycle * 75); at += gap; }
    return s.shake * sum / (1 + ((m.rpm - s.idle) / 900) ** 2);
  }
  private bar = 0; private turnBar(to: number) { this.part('steer').rotateY(to - this.bar); this.bar = to; }
  private drawDash(m: Moto) {
    const key = [Math.round(Math.abs(m.speed) * 3.6), m.gear, Math.round(m.rpm / 100)].join(); if (key === this.shown) return; this.shown = key; const g = this.dash!, w = 512, h = 288, r = Math.min(1, m.rpm / m.spec.redline); g.fillStyle = '#0a0f12'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 32; i++) { const on = i / 32 < r; g.fillStyle = on ? i > 28 ? '#ff4a2b' : '#ffb454' : '#22303a'; const k = 26 + i * 0.9; g.fillRect(22 + i * 14.8, 66 - k, 11, k); }
    g.fillStyle = '#f3ead9'; g.textBaseline = 'alphabetic'; g.textAlign = 'right'; g.font = '600 168px "Barlow Condensed", sans-serif'; g.fillText(String(Math.round(Math.abs(m.speed) * 3.6)), 318, 236); g.textAlign = 'left'; g.font = '500 40px "Barlow Condensed", sans-serif'; g.fillStyle = '#93a5ad'; g.fillText('km/h', 330, 234);
    g.fillStyle = '#ffb454'; g.font = '600 92px "Barlow Condensed", sans-serif'; g.textAlign = 'center'; g.fillText(Math.abs(m.speed) < 0.2 && m.throttle < 0.02 ? 'N' : String(m.gear), 446, 176); this.dashTex!.needsUpdate = true;
  }
}
