// Everything flat on the screen: instrument, buttons, pedals, menu.
import '@fontsource/barlow-condensed/500.css';
import '@fontsource/barlow-condensed/600.css';
import css from './ui.css?inline';
import type { Moto } from '../physics/moto.ts';
export interface Settings { sound: boolean; quality: number; gears: 'auto' | 'manual'; steer: number }
const CHOICES: { key: keyof Settings; label: string; of: [string, Settings[keyof Settings]][] }[] = [
  { key: 'gears', label: 'Gearbox', of: [['Automatic', 'auto'], ['Manual', 'manual']] }, { key: 'steer', label: 'Steering', of: [['Calm', 0.75], ['Normal', 1], ['Quick', 1.3]] },
  { key: 'quality', label: 'Graphics', of: [['Low', 0], ['Medium', 1], ['High', 2]] }, { key: 'sound', label: 'Sound', of: [['On', true], ['Off', false]] }];
const KEYS = [['W / S', 'throttle, brakes'], ['A / D', 'lean left, right'], ['Space', 'rear brake alone'], ['E / F', 'gear up, down (manual)'], ['C', 'camera'], ['R', 'back on the road'], ['P', 'pause']], THUMB = [['Left thumb', 'push the bar to lean'], ['Right thumb', 'gas and brakes']];
const ic = (d: string) => `<svg viewBox="0 0 24 24">${d}</svg>`;
export class Ui {
  readonly root: HTMLElement; private needle: SVGElement; private arc: SVGElement; private speed: SVGElement; private gear: SVGElement; private sayEl: HTMLElement; private until = 0; private shown = { v: -1, g: '' };
  constructor(root: HTMLElement, settings: Settings, on: { change(): void; go(): void; camera(): void; pause(): void; reset(): void }) {
    const s = document.createElement('style'); s.textContent = css; document.head.append(s); this.root = root; const ticks = Array.from({ length: 10 }, (_, i) => { const a = (-210 + i * 240 / 9) * Math.PI / 180; return `M${100 + Math.cos(a) * 88} ${100 + Math.sin(a) * 88}L${100 + Math.cos(a) * (i > 7 ? 76 : 80)} ${100 + Math.sin(a) * (i > 7 ? 76 : 80)}`; }).join('');
    root.innerHTML = `<div id="gauge"><svg viewBox="0 0 200 200"><circle cx="100" cy="100" r="97" fill="#12191ccc" stroke="#f3ead955" stroke-width="3"/><path d="${ticks}" stroke="#f3ead9" stroke-width="3.500" stroke-linecap="round"/><path d="M${100 + Math.cos(-0.056) * 88} ${100 + Math.sin(-0.056) * 88}A88 88 0 0 1 ${100 + Math.cos(Math.PI / 6) * 88} ${100 + Math.sin(Math.PI / 6) * 88}" stroke="#e2452c" stroke-width="5" fill="none"/><g id="needle"><path d="M100 100L172 100" stroke="#f0a63c" stroke-width="4" stroke-linecap="round"/></g><circle cx="100" cy="100" r="47" fill="#12191c"/><text class="n" x="100" y="117">0</text><text class="u" x="100" y="137">km/h</text><text class="g" x="100" y="178">N</text></svg></div>
<div class="top"><button class="ic" id="cam" aria-label="Camera">${ic('<path d="M3 8h4l2-3h6l2 3h4v11H3z"/><circle cx="12" cy="13" r="3.500"/>')}</button><button class="ic" id="back" aria-label="Back on the road">${ic('<path d="M4 12a8 8 0 1 0 3-6.200M4 4v5h5"/>')}</button><button class="ic" id="stop" aria-label="Pause">${ic('<path d="M8 5v14M16 5v14"/>')}</button></div>
<div class="pad" id="bar"><div id="knob">${ic('<path d="M2 9c4 0 5 3 10 3s6-3 10-3M2 9v3M22 9v3M12 12v6"/>')}</div></div><button class="pad pedal" id="gas">GAS</button><button class="pad pedal" id="brake">BRAKE</button><button class="pad pedal" id="rear">REAR</button><div class="shift"><button class="ic" id="gdown" aria-label="Gear down">${ic('<path d="M12 5v14M6 13l6 6 6-6"/>')}</button><button class="ic" id="gup" aria-label="Gear up">${ic('<path d="M12 19V5M6 11l6-6 6 6"/>')}</button></div>
<div id="say" role="status"></div><div id="flash"></div>
<div id="menu"><div class="post"><h1>RIDELINE<small>Beyond the Roads</small></h1><button class="go">Ride</button>${CHOICES.map(c => `<div class="row">${c.label}<span>${c.of.map(([t], i) => `<button data-k="${c.key}" data-i="${i}">${t}</button>`).join('')}</span></div>`).join('')}<div class="keys desk">${KEYS.map(([a, b]) => `<b>${a}</b><i style="font-style:normal">${b}</i>`).join('')}</div><div class="keys thumb">${THUMB.map(([a, b]) => `<b>${a}</b><i style="font-style:normal">${b}</i>`).join('')}</div></div></div>`;
    const q = (x: string) => root.querySelector(x) as HTMLElement; this.needle = q('#needle') as unknown as SVGElement; this.arc = this.needle; this.speed = q('.n') as unknown as SVGElement; this.gear = q('.g') as unknown as SVGElement; this.sayEl = q('#say');
    const press = (x: string, f: () => void) => q(x).addEventListener('click', e => { (e.currentTarget as HTMLElement).blur(); f(); }); press('#cam', on.camera); press('#back', on.reset); press('#stop', on.pause); press('.go', on.go);
    const show = () => { for (const b of root.querySelectorAll<HTMLElement>('[data-k]')) { const c = CHOICES.find(c => c.key === b.dataset.k)!; b.classList.toggle('on', settings[c.key] === c.of[+b.dataset.i!][1]); } root.classList.toggle('manual', settings.gears === 'manual'); };
    for (const b of root.querySelectorAll<HTMLElement>('[data-k]')) b.addEventListener('click', () => { const c = CHOICES.find(c => c.key === b.dataset.k)!; (settings as unknown as Record<string, unknown>)[c.key] = c.of[+b.dataset.i!][1]; b.blur(); show(); on.change(); }); show();
    root.classList.toggle('touch', matchMedia('(pointer:coarse)').matches && !matchMedia('(hover:hover) and (pointer:fine)').matches);
  }
  menu(open: boolean, words = 'Ride') { this.root.classList.toggle('menuing', open); this.root.querySelector('#menu')!.classList.toggle('on', open); this.root.querySelector('.go')!.textContent = words; }
  dark(yes: boolean) { this.root.querySelector('#flash')!.classList.toggle('on', yes); }
  say(words: string, seconds = 3) { this.sayEl.textContent = words; this.sayEl.classList.add('on'); this.until = performance.now() + seconds * 1000; }
  update(m: Moto, now: number) {
    if (this.until && now > this.until) { this.sayEl.classList.remove('on'); this.until = 0; } this.arc.setAttribute('transform', `rotate(${(-210 + 240 * Math.min(1.02, m.rpm / (m.spec.redline * 1.09))).toFixed(1)} 100 100)`);
    const v = Math.round(Math.abs(m.speed) * 3.6), g = Math.abs(m.speed) < 0.2 && m.throttle < 0.02 ? 'N' : String(m.gear); if (v !== this.shown.v) { this.shown.v = v; this.speed.textContent = String(v); } if (g !== this.shown.g) { this.shown.g = g; this.gear.textContent = g; }
  }
}
