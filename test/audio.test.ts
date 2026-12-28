import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync, statSync } from 'node:fs';
import { bend, engineGains, engineMix, newLevels, rideLevels, type RideState } from '../src/audio/mix.ts';
import { SETS, SHARED, type Clip, type SoundSet } from '../src/audio/table.ts';
import { RideAudio } from '../src/audio/audio.ts';

const folder = new URL('../public/audio/', import.meta.url);
const ride = (over: Partial<RideState> = {}): RideState => ({ rpm: 3000, throttle: 0.5, load: 0.5, speed: 15, surface: 'asphalt', slip: 0, airborne: false, sliding: 0, firstPerson: false, engineOn: true, ...over });

for (const [name, set] of Object.entries(SETS) as [string, SoundSet][]) {
  const m = engineMix(set), now = new Float32Array(m.names.length), before = new Float32Array(m.names.length);
  test(`${name}: powers add up to one, no jumps, little bending`, () => {
    for (const load of [-1, -0.3, 0, 1]) for (let rpm = Math.round(set.idle * 0.87); rpm <= set.redline * 1.03; rpm += 5) {
      engineGains(m, rpm, load, now);
      let power = 0;
      for (let i = 0; i < now.length; i++) {
        power += now[i] ** 2;
        if (rpm > set.idle * 0.88) assert.ok(Math.abs(now[i] - before[i]) < 0.06, `${m.names[i]} jumps at ${rpm}`);
        if (now[i] > 0.3) { const b = bend(m, i, rpm); assert.ok(b > 0.74 && (b < 1.32 || rpm > m.rpm[m.coast.at(-1)!]), `${m.names[i]} bent to ${b} at ${rpm}`); assert.equal(b, rpm / m.rpm[i], 'every audible loop is in tune'); }
      }
      assert.ok(Math.abs(power - 1) < 1e-4, `power ${power} at ${rpm}`); before.set(now);
    }
  });
  test(`${name}: no jump when the load changes`, () => {
    engineGains(m, 3500, -1, before);
    for (let load = -1; load <= 1; load += 0.005) { engineGains(m, 3500, load, now); now.forEach((g, i) => assert.ok(Math.abs(g - before[i]) < 0.13)); before.set(now); }
  });
}
test('levels stay finite and sensible', () => {
  const l = newLevels();
  for (const surface of ['asphalt', 'wet', 'gravel', 'dirt', 'grass', 'rock'] as const) for (const speed of [0, 1, 20, 80]) for (const slip of [0, 1]) for (const throttle of [0, 1]) {
    rideLevels(SETS.cruiser, ride({ surface, speed, slip, throttle, sliding: slip }), l);
    for (const [k, v] of Object.entries(l)) assert.ok(Number.isFinite(v) && v >= 0 && (k === 'engineTone' ? v > 300 && v < 20000 : v < 3.2), `${k} ${v}`);
  }
  const shut = rideLevels(SETS.cruiser, ride({ throttle: 0 }), newLevels()), open = rideLevels(SETS.cruiser, ride({ throttle: 1 }), newLevels()), inside = rideLevels(SETS.cruiser, ride({ firstPerson: true }), newLevels()), outside = rideLevels(SETS.cruiser, ride(), newLevels()), air = rideLevels(SETS.cruiser, ride({ airborne: true, slip: 1 }), newLevels());
  assert.ok(open.engine > shut.engine && open.engineTone > 2 * shut.engineTone); assert.ok(inside.engineTone < outside.engineTone && inside.wind > outside.wind); assert.equal(air.asphalt + air.skid + air.gravel, 0);
  assert.equal(rideLevels(SETS.cruiser, ride({ engineOn: false }), newLevels()).engine, 0);
});
test('files: all there, none left over, loops marked, small enough', () => {
  for (const [part, clips] of [['shared', SHARED], ...Object.entries(SETS).map(([n, s]) => [n, s.clips])] as [string, Record<string, Clip>][]) {
    let size = 0;
    for (const [name, clip] of Object.entries(clips)) { const f = new URL(`${part}/${name}.mp3`, folder); assert.ok(existsSync(f), `${part}/${name}`); size += statSync(f).size; if (clip.loop) assert.ok(clip.loop[1] > clip.loop[0] + 0.4, name); }
    assert.equal(readdirSync(new URL(`${part}/`, folder)).length, Object.keys(clips).length); assert.ok(size < (part === 'shared' ? 1.5e6 : 1e6), `${part} ${size} bytes`);
  }
  for (const s of Object.values(SETS) as SoundSet[]) { for (const n of [...s.pull, ...s.coast]) assert.ok(s.clips[n].loop && s.clips[n].rpm, n); for (const n of ['start', 'stop', 'gear']) assert.ok(s.clips[n], n); }
});
test('works without any sound output', async () => {
  const a = new RideAudio('nowhere/'); await a.load(); a.wake(); a.update(ride(), 0.016); a.start(); a.crash(1); a.mute(true); a.sleep(true); a.sleep(false); a.stop();
});
