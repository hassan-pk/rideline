// All sound of the ride: recorded loops mixed by revs, load, speed and ground, and short single sounds.
import { SETS, SHARED, type Clip, type SetName, type SoundSet } from './table.ts';
import { bend, engineGains, engineMix, newLevels, rideLevels, type EngineMix, type RideState } from './mix.ts';
export type { RideState, Surface } from './mix.ts';
export type { SetName } from './table.ts';

/** Heard when the sounds of the chosen bike cannot be loaded. */
const FALLBACK: SetName = 'chopper';

/** A number of the sound graph that glides to its goal. Asks the browser only when the goal has really moved. */
class Knob {
  private goal = NaN;
  private readonly param: AudioParam;
  private readonly glide: number;
  constructor(param: AudioParam, glide: number, start: number) { this.param = param; this.glide = glide; param.value = start; }
  set(value: number, now: number, glide = this.glide): void {
    if (!Number.isFinite(value) || Math.abs(value - this.goal) <= 0.003 * Math.abs(this.goal)) return;
    this.goal = value; this.param.setTargetAtTime(value, now, glide);
  }
}
interface Voice { gain: Knob; rate: Knob }
/** All that belongs to one bike: its sounds, and once the sound engine runs its own strand of the graph. */
interface Voices { name: SetName; mix: EngineMix; clips: Record<string, Clip>; buffers: Map<string, AudioBuffer>; gains: Float32Array; voices: (Voice | undefined)[]; sources: AudioBufferSourceNode[]; out: GainNode | null }
type Loop = 'tyre_asphalt' | 'tyre_gravel' | 'tyre_wet' | 'tyre_skid' | 'slide_road' | 'wind_speed' | 'amb_mountain' | 'amb_stream';

export class RideAudio {
  private readonly folder: string;
  private readonly makeContext: () => BaseAudioContext;
  private ctx: BaseAudioContext | null = null;
  private readonly buffers = new Map<string, AudioBuffer>();
  private readonly voices = new Map<Loop, Voice>();
  private bike: Voices | null = null;
  /** The bike asked for last: a slow download of an earlier choice must not win. */
  private wanted: SetName = 'cruiser';
  private shared: Promise<unknown> | null = null;
  private main!: Knob; private engineGain!: Knob; private engineTone!: Knob;
  private mainNode!: GainNode; private engineNode!: GainNode; private shots!: GainNode;
  private readonly levels = newLevels();
  private muted = false; private asleep = false; private sleepTimer = 0;
  /** Seconds since start(): the loops wait while the recorded start is heard. */
  private sinceStart = 99;
  private wobble = 0; private breath = 0;
  private mountain = 1; private stream = 0;

  /** `makeContext` is for tests and for rendering without a loudspeaker. */
  constructor(folder = 'audio/', makeContext: () => BaseAudioContext = () => new AudioContext({ latencyHint: 'interactive' })) { this.folder = folder; this.makeContext = makeContext; }

  /** Fetches and decodes the sounds of the road (once) and of this bike. Never fails: a missing file is simply not heard.
   *  May be called before the first touch, and again whenever another bike is chosen: the old engine is heard until the new one is ready. */
  async load(bike: SetName = this.wanted): Promise<void> {
    this.wanted = bike;
    this.shared ??= this.fetchAll('shared', SHARED, this.buffers, name => this.addLoop(name));
    await Promise.all([this.shared, this.loadBike(bike)]);
  }

  private async loadBike(name: SetName): Promise<void> {
    if (this.bike?.name === name) return;
    const set: SoundSet = SETS[name], buffers = new Map<string, AudioBuffer>();
    await this.fetchAll(name, set.clips, buffers);
    if (this.wanted !== name) return;
    if (!set.pull.some(n => buffers.has(n))) { if (name !== FALLBACK && this.bike?.name !== FALLBACK) { this.wanted = FALLBACK; await this.loadBike(FALLBACK); } return; }
    const mix = engineMix(set), old = this.bike;
    this.bike = { name, mix, clips: set.clips, buffers, gains: new Float32Array(mix.names.length), voices: [], sources: [], out: null };
    if (!this.ctx) return;
    if (old?.out) { const now = this.ctx.currentTime; old.out.gain.setTargetAtTime(0, now, 0.04); for (const s of old.sources) s.stop(now + 0.3); old.sources[0].onended = () => old.out!.disconnect(); }
    this.addEngine();
  }

  private async fetchAll(folder: string, clips: Record<string, Clip>, into: Map<string, AudioBuffer>, ready?: (name: string) => void): Promise<void> {
    let decoder: OfflineAudioContext;
    try { decoder = new OfflineAudioContext(1, 1, 44100); } catch { return; }
    await Promise.all(Object.keys(clips).map(async name => {
      try {
        const answer = await fetch(`${this.folder}${folder}/${name}.mp3`);
        if (!answer.ok) return;
        into.set(name, await decoder.decodeAudioData(await answer.arrayBuffer())); ready?.(name);
      } catch { /* silent on purpose */ }
    }));
  }

  /** Call from a touch, click or key: browsers allow sound only then. Safe to call again and again. */
  wake(): void {
    if (!this.ctx) {
      try { this.ctx = this.makeContext(); } catch { return; }
      this.build(this.ctx);
      for (const name of this.buffers.keys()) this.addLoop(name);
      this.addEngine();
    }
    if (!this.asleep) this.resume();
  }

  mute(yes: boolean): void { this.muted = yes; this.setMain(); }

  /** For advertisements, the pause menu and a hidden page: fades out quickly and then stops the sound engine altogether. */
  sleep(yes: boolean): void {
    if (yes === this.asleep) return;
    this.asleep = yes; clearTimeout(this.sleepTimer);
    if (!this.ctx) return;
    if (yes) { this.setMain(); this.sleepTimer = setTimeout(() => { const c = this.ctx; if (this.asleep && c && 'close' in c) void (c as AudioContext).suspend().catch(() => {}); }, 160) as unknown as number; }
    else { this.resume(); this.setMain(); }
  }

  /** How near the quiet places are, 0..1: mountain wind with birds, a stream. */
  ambience(mountain: number, stream: number): void { this.mountain = mountain; this.stream = stream; }

  update(state: RideState, dt: number): void {
    const ctx = this.ctx;
    if (!ctx || this.asleep) return;
    const bike = this.bike, now = ctx.currentTime, l = rideLevels(bike?.mix ?? SETS[FALLBACK], state, this.levels), step = Math.min(Math.max(dt, 0), 0.1);
    this.sinceStart += step;
    // A big twin does not idle evenly: revs and level wander a little, less and less as it spins up.
    const idle = bike?.mix.idle ?? 1000, loose = Math.max(0, Math.min(1, (2.4 * idle - state.rpm) / (1.4 * idle))), kick = Math.sqrt(step);
    this.wobble += -5 * step * this.wobble + kick * (Math.random() - 0.5) * 5; this.breath += -7 * step * this.breath + kick * (Math.random() - 0.5) * 5;
    const rpm = state.rpm * (1 + this.wobble * (0.003 + 0.022 * loose));
    if (bike) {
      engineGains(bike.mix, rpm, state.load, bike.gains);
      for (let i = 0; i < bike.voices.length; i++) { const v = bike.voices[i]; if (v) { v.gain.set(bike.gains[i], now); v.rate.set(bend(bike.mix, i, rpm), now); } }
    }
    // The loops come in under the last second of the recorded start.
    const ready = Math.max(0, Math.min(1, (this.sinceStart - (bike?.buffers.get('start')?.duration ?? 0) + 1) / 0.7));
    this.engineGain.set(l.engine * ready * (1 + 0.08 * loose * this.breath), now, state.engineOn ? 0.05 : 0.03);
    this.engineTone.set(l.engineTone, now);
    this.loop('tyre_asphalt', l.asphalt, l.roll, now); this.loop('tyre_wet', l.wet, l.roll, now); this.loop('tyre_gravel', l.gravel, l.roll, now);
    this.loop('tyre_skid', l.skid, l.skidRate, now); this.loop('slide_road', l.slide, l.slideRate, now); this.loop('wind_speed', l.wind, l.windRate, now);
    this.loop('amb_mountain', l.calm * this.mountain, 1, now); this.loop('amb_stream', l.calm * this.stream, 1, now);
  }

  /** The starter and the first beats. Set engineOn in the state at the same moment. */
  start(): void { this.sinceStart = 0; this.shot('start', 0.7); }
  stop(): void { this.sinceStart = 99; this.shot('stop', 0.6); }
  shift(): void { this.shot('gear', 0.55, 0.06); }
  pop(): void { this.shot(Math.random() < 0.4 ? 'pop_1' : Math.random() < 0.6 ? 'pop_2' : 'pop_3', 0.35 + 0.25 * Math.random(), 0.12); }
  /** strength 0..1: the suspension at its stop, a stone against the frame. */
  clunk(strength: number): void { const s = Math.max(0, Math.min(1, strength)); if (s > 0.03) this.shot('chassis_clunk', 0.15 + 0.65 * s, 0.1); }
  crash(strength: number): void {
    const s = Math.max(0, Math.min(1, strength));
    this.shot('crash_3', 0.35 + 0.55 * s, 0.08);
    if (s > 0.3) this.shot(Math.random() < 0.5 ? 'crash_1' : 'crash_2', 0.25 + 0.65 * s, 0.08);
  }
  click(): void { this.shot(Math.random() < 0.5 ? 'click_1' : 'click_2', 0.9); }

  private build(ctx: BaseAudioContext): void {
    // The limiter catches a crash on top of a full-throttle engine. Browsers lift the level behind a compressor on their own (here by 1.7 dB); the last gain takes that back.
    const limiter = ctx.createDynamicsCompressor(), last = ctx.createGain(), tone = ctx.createBiquadFilter();
    limiter.threshold.value = -4; limiter.knee.value = 2; limiter.ratio.value = 20; limiter.attack.value = 0.002; limiter.release.value = 0.12; last.gain.value = 0.8;
    this.mainNode = ctx.createGain(); this.engineNode = ctx.createGain(); this.shots = ctx.createGain();
    tone.type = 'lowpass'; tone.Q.value = 0.4;
    this.engineNode.connect(tone).connect(this.mainNode); this.shots.connect(this.mainNode); this.mainNode.connect(limiter).connect(last).connect(ctx.destination);
    this.main = new Knob(this.mainNode.gain, 0.03, 0); this.engineGain = new Knob(this.engineNode.gain, 0.05, 0); this.engineTone = new Knob(tone.frequency, 0.05, 1500);
    this.setMain();
  }
  private setMain(): void { if (this.ctx) this.main.set(this.muted || this.asleep ? 0 : 1, this.ctx.currentTime); }
  private resume(): void { const c = this.ctx; if (c && 'close' in c && c.state !== 'running') void (c as AudioContext).resume().catch(() => {}); }

  private play(ctx: BaseAudioContext, buffer: AudioBuffer, marks: [number, number], out: AudioNode): [Voice, AudioBufferSourceNode] {
    const source = ctx.createBufferSource(), gain = ctx.createGain();
    source.buffer = buffer; source.loop = true; source.loopStart = marks[0]; source.loopEnd = marks[1];
    const voice: Voice = { gain: new Knob(gain.gain, 0.04, 0), rate: new Knob(source.playbackRate, 0.03, 1) };
    source.connect(gain).connect(out); source.start(0, marks[0] + Math.random() * (marks[1] - marks[0])); return [voice, source];
  }
  private addLoop(name: string): void {
    const buffer = this.buffers.get(name), marks = SHARED[name].loop;
    if (this.ctx && buffer && marks && !this.voices.has(name as Loop)) this.voices.set(name as Loop, this.play(this.ctx, buffer, marks, this.mainNode)[0]);
  }
  private addEngine(): void {
    const ctx = this.ctx, bike = this.bike;
    if (!ctx || !bike || bike.out) return;
    const out = bike.out = ctx.createGain(); out.connect(this.engineNode);
    bike.mix.names.forEach((name, i) => { const buffer = bike.buffers.get(name), marks = bike.clips[name].loop; if (buffer && marks) { const [voice, source] = this.play(ctx, buffer, marks, out); bike.voices[i] = voice; bike.sources.push(source); } });
  }
  private loop(name: Loop, gain: number, rate: number, now: number): void { const v = this.voices.get(name); if (v) { v.gain.set(gain, now, 0.08); v.rate.set(rate, now, 0.1); } }

  /** A short sound, each time a little higher or lower by up to `spread`. */
  private shot(name: string, volume: number, spread = 0): void {
    const ctx = this.ctx, buffer = this.bike?.buffers.get(name) ?? this.buffers.get(name);
    if (!ctx || !buffer || this.asleep || this.muted) return;
    const source = ctx.createBufferSource(), gain = ctx.createGain();
    source.buffer = buffer; source.playbackRate.value = 1 + spread * (Math.random() * 2 - 1); gain.gain.value = volume;
    source.connect(gain).connect(this.shots); source.onended = () => gain.disconnect(); source.start();
  }
}
