// Keys and fingers become what a rider does: throttle, brakes, a push on the bar. Both work at any time.
import type { Controls } from '../physics/moto.ts';
export type Press = 'camera' | 'pause' | 'reset' | 'up' | 'down' | 'any';
const KEYS: Record<string, 'gas' | 'brake' | 'left' | 'right' | 'rear'> = { KeyW: 'gas', ArrowUp: 'gas', KeyS: 'brake', ArrowDown: 'brake', KeyA: 'left', ArrowLeft: 'left', KeyD: 'right', ArrowRight: 'right', Space: 'rear', KeyZ: 'gas', KeyQ: 'left' };
const ONCE: Record<string, Press> = { KeyC: 'camera', KeyP: 'pause', KeyR: 'reset', ShiftLeft: 'up', ShiftRight: 'up', KeyE: 'up', ControlLeft: 'down', KeyF: 'down' };
export class Input {
  readonly controls: Controls = { throttle: 0, brake: 0, rearBrake: 0, steer: 0, up: false, down: false }; /** 0.5 .. 1.5 */ sensitivity = 1; touched = false; locked = false;
  private down = new Set<string>(); private key = 0; private finger = { steer: 0, on: false, gas: 0, brake: 0, rear: 0 }; private ups = 0; private downs = 0;
  constructor(root: HTMLElement, press: (p: Press) => void) {
    addEventListener('keydown', e => { if (e.repeat) { if (KEYS[e.code]) e.preventDefault(); return; } const o = ONCE[e.code]; if (KEYS[e.code]) { this.down.add(e.code); e.preventDefault(); } if (o === 'up') this.ups++; else if (o === 'down') this.downs++; else if (o) press(o); press('any'); });
    addEventListener('keyup', e => this.down.delete(e.code)); addEventListener('blur', () => this.release());
    const q = (s: string) => root.querySelector(s) as HTMLElement, bar = q('#bar'), knob = q('#knob'); let from = 0, id = -1;
    const steer = (e: PointerEvent) => { const w = Math.min(120, bar.clientWidth * 0.42), x = Math.max(-1, Math.min(1, (e.clientX - from) / w)); this.finger.steer = -Math.sign(x) * Math.abs(x) ** 1.35; knob.style.transform = `translate(${x * w}px)`; };
    bar.addEventListener('pointerdown', e => { id = e.pointerId; bar.setPointerCapture(id); const r = bar.getBoundingClientRect(); from = r.left + r.width / 2; this.finger.on = true; this.touched = true; steer(e); press('any'); });
    bar.addEventListener('pointermove', e => { if (e.pointerId === id) steer(e); }); const end = (e: PointerEvent) => { if (e.pointerId !== id) return; id = -1; this.finger.on = false; this.finger.steer = 0; knob.style.transform = ''; }; bar.addEventListener('pointerup', end); bar.addEventListener('pointercancel', end);
    for (const [s, k] of [['#gas', 'gas'], ['#brake', 'brake'], ['#rear', 'rear']] as const) { const b = q(s), set = (v: number) => { this.finger[k] = v; b.classList.toggle('on', v > 0); }; b.addEventListener('pointerdown', e => { b.setPointerCapture(e.pointerId); this.touched = true; set(1); press('any'); }); for (const t of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) b.addEventListener(t, () => set(0)); }
    q('#gup').addEventListener('pointerdown', () => { this.ups++; }); q('#gdown').addEventListener('pointerdown', () => { this.downs++; });
    root.addEventListener('contextmenu', e => e.preventDefault());
  }
  release() { this.down.clear(); this.finger.gas = this.finger.brake = this.finger.rear = this.finger.steer = 0; }
  private has(k: string) { for (const c of this.down) if (KEYS[c] === k) return true; return false; }
  /** Once per picture. `v`: speed, m/s. */
  update(dt: number, v: number) {
    const c = this.controls, f = this.finger, want = (this.has('left') ? 1 : 0) - (this.has('right') ? 1 : 0);
    // A key knows only all or nothing. So the push on the bar grows while it is held, more slowly the faster he rides, and a tap is a small correction.
    const grow = (3.4 - 1.5 * Math.min(1, v / 40)) * this.sensitivity, back = 5.5; this.key = want === 0 ? Math.sign(this.key) * Math.max(0, Math.abs(this.key) - back * dt) : Math.sign(this.key) === -want ? this.key + want * (grow + back) * dt : Math.max(-1, Math.min(1, this.key + want * grow * dt));
    c.steer = this.locked ? 0 : Math.max(-1, Math.min(1, f.on ? f.steer * Math.min(1.2, 0.75 + 0.25 * this.sensitivity) : this.key)); c.throttle = this.locked ? 0 : Math.max(this.has('gas') ? 1 : 0, f.gas); c.brake = this.locked ? 0 : Math.max(this.has('brake') ? 1 : 0, f.brake); c.rearBrake = this.locked ? 0 : Math.max(this.has('rear') ? 1 : 0, f.rear);
  }
  /** Gear presses since the last step: one step gets one press. */
  gears() { this.controls.up = this.ups > 0; this.controls.down = this.downs > 0; if (this.ups) this.ups--; if (this.downs) this.downs--; }
}
