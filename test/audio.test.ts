import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync, statSync } from 'node:fs';
import { ENGINE, ENGINE_RPM, bend, engineGains, newLevels, rideLevels, type RideState } from '../src/audio/mix.ts';
import { CLIPS, type Clip } from '../src/audio/table.ts';
import { RideAudio } from '../src/audio/audio.ts';

const folder = new URL('../public/audio/', import.meta.url);
const ride = (over: Partial<RideState> = {}): RideState => ({ rpm: 3000, throttle: 0.5, load: 0.5, speed: 15, surface: 'asphalt', slip: 0, airborne: false, sliding: 0, firstPerson: false, engineOn: true, ...over });

test('engine loops: powers add up to one, no jumps, little bending', () => {
  const now = new Float32Array(ENGINE.length), before = new Float32Array(ENGINE.length);
  for (const load of [-1, -0.3, 0, 1]) for (let rpm = 780; rpm <= 6000; rpm += 5) {
    engineGains(rpm, load, now);
    let power = 0;
    for (let i = 0; i < now.length; i++) {
      power += now[i] ** 2;
      if (rpm > 780) assert.ok(Math.abs(now[i] - before[i]) < 0.06, `${ENGINE[i]} jumps at ${rpm}`);
      if (now[i] > 0.3) { const b = bend(i, rpm); assert.ok(b > 0.74 && b < 1.29, `${ENGINE[i]} bent to ${b} at ${rpm}`); assert.equal(b, rpm / ENGINE_RPM[i], 'every audible loop is in tune'); }
    }
    assert.ok(Math.abs(power - 1) < 1e-4, `power ${power} at ${rpm}`); before.set(now);
  }
});
test('engine loops: no jump when the load changes', () => {
  const a = new Float32Array(ENGINE.length), b = new Float32Array(ENGINE.length); engineGains(3500, -1, b);
  for (let load = -1; load <= 1; load += 0.005) { engineGains(3500, load, a); a.forEach((g, i) => assert.ok(Math.abs(g - b[i]) < 0.13)); b.set(a); }
});
test('levels stay finite and sensible', () => {
  const l = newLevels();
  for (const surface of ['asphalt', 'wet', 'gravel', 'dirt', 'grass', 'rock'] as const) for (const speed of [0, 1, 20, 80]) for (const slip of [0, 1]) for (const throttle of [0, 1]) {
    rideLevels(ride({ surface, speed, slip, throttle, sliding: slip }), l);
    for (const [k, v] of Object.entries(l)) assert.ok(Number.isFinite(v) && v >= 0 && (k === 'engineTone' ? v > 300 && v < 20000 : v < 3.2), `${k} ${v}`);
  }
  const shut = rideLevels(ride({ throttle: 0 }), newLevels()), open = rideLevels(ride({ throttle: 1 }), newLevels()), inside = rideLevels(ride({ firstPerson: true }), newLevels()), outside = rideLevels(ride(), newLevels()), air = rideLevels(ride({ airborne: true, slip: 1 }), newLevels());
  assert.ok(open.engine > shut.engine && open.engineTone > 2 * shut.engineTone); assert.ok(inside.engineTone < outside.engineTone && inside.wind > outside.wind); assert.equal(air.asphalt + air.skid + air.gravel, 0);
  assert.equal(rideLevels(ride({ engineOn: false }), newLevels()).engine, 0);
});
test('files: all there, none left over, loops marked, small enough', () => {
  let size = 0;
  for (const [name, clip] of Object.entries(CLIPS) as [string, Clip][]) { const f = new URL(`${name}.mp3`, folder); assert.ok(existsSync(f), name); size += statSync(f).size; if (clip.loop) assert.ok(clip.loop[1] > clip.loop[0] + 0.4, name); }
  assert.equal(readdirSync(folder).filter(f => f.endsWith('.mp3')).length, Object.keys(CLIPS).length); assert.ok(size < 3.5e6, `${size} bytes`);
  ENGINE.forEach((name, i) => assert.ok(Math.abs((CLIPS[name] as Clip).rpm! / ENGINE_RPM[i] - 1) < 0.002, name));
});
test('works without any sound output', async () => {
  const a = new RideAudio('nowhere/'); await a.load(); a.wake(); a.update(ride(), 0.016); a.start(); a.crash(1); a.mute(true); a.sleep(true); a.sleep(false); a.stop();
});
