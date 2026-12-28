// Renders a short ride on one bike without a loudspeaker, through the game's own RideAudio class in a headless browser, to tools/audio/demo-<set>.mp3.
//   npx vite --port 5873 &   then   NODE_PATH=$(npm root -g) node tools/audio/demo.mjs http://localhost:5873 cruiser   (needs Playwright and ffmpeg)
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
const { chromium } = createRequire(import.meta.url)('playwright');
const set = process.argv[3] ?? 'cruiser', browser = await chromium.launch(), page = await browser.newPage(); page.on('console', m => console.log(m.text())); page.on('pageerror', e => console.log(String(e)));
await page.goto(`${process.argv[2]}/tools/audio/listen.html`);
const raw = await page.evaluate(async set => {
  const { RideAudio } = await import('/src/audio/audio.ts'), spec = (await import('/src/physics/bikes.ts'))[set.toUpperCase()]; const RATE = 44100, LENGTH = 23, ctx = new OfflineAudioContext(1, LENGTH * RATE, RATE), audio = new RideAudio('/audio/', () => ctx);
  await audio.load(set); audio.wake();
  // A straight road and the bike's own torque curve and gears: start, idle, two blips, through the gears, off the gas, stop.
  const state = { rpm: spec.idle, throttle: 0, load: 0, speed: 0, surface: 'asphalt', slip: 0, airborne: false, sliding: 0, firstPerson: false, engineOn: false }, turn = spec.wheelR * Math.PI / 30;
  const torque = rpm => { const t = spec.torque; for (let i = 1; i < t.length; i++) if (rpm < t[i][0]) { const [a, x] = t[i - 1], [b, y] = t[i]; return x + (y - x) * Math.max(0, (rpm - a) / (b - a)); } return 0; };
  let gear = 0, cut = 0, popAt = 0; const done = new Set(), once = (key, t, at, act) => { if (t >= at && !done.has(key)) { done.add(key); act(); } };
  const frame = (t, dt) => {
    once('start', t, .3, () => { state.engineOn = true; state.rpm = 1.3 * spec.idle; audio.start(); }); once('first', t, 7, () => { gear = 1; audio.shift(); }); once('stop', t, 21.4, () => { state.engineOn = false; audio.stop(); });
    const gas = t < 4.5 ? 0 : t < 4.85 ? .6 : t < 5.7 ? 0 : t < 6.05 ? .8 : t < 7.3 ? 0 : t < 15.5 ? 1 : 0; cut = Math.max(0, cut - dt); state.throttle += ((cut ? 0 : gas) - state.throttle) * Math.min(1, dt * 14);
    if (!gear || (t > 16 && state.speed < 4)) { gear = 0; const goal = spec.idle + state.throttle * (spec.redline - spec.idle); state.rpm += (goal - state.rpm) * dt * (goal > state.rpm ? 4 : 2.6); state.load = state.throttle > .05 ? state.throttle : -Math.min(1, (state.rpm - spec.idle) / spec.redline); state.speed = Math.max(0, state.speed - dt * 5); }
    else {
      const g = spec.gears[gear - 1], wheel = state.speed / turn * g, slow = spec.engineBrake * Math.min(1, wheel / spec.redline) * g / spec.wheelR + (t > 17 ? 2100 : 0);
      state.speed = Math.max(0, state.speed + ((state.throttle * torque(Math.max(wheel, 2200)) * g / spec.wheelR - (1 - state.throttle) * slow - .6 * spec.drag * state.speed ** 2) / spec.mass) * dt);
      state.rpm += (Math.max(wheel, state.throttle > .3 && gear === 1 ? 2200 * spec.redline / 7600 : spec.idle) - state.rpm) * Math.min(1, dt * 14); state.load = state.throttle > .05 ? state.throttle : -Math.min(1, state.rpm / spec.redline);
      if (state.throttle > .9 && wheel > .96 * spec.redline && gear < spec.gears.length) { gear++; cut = spec.shiftTime; audio.shift(); }
      if (t > 15.5 && wheel < .3 * spec.redline && gear > 1) { gear--; audio.shift(); }
      if (t > 15.6 && state.rpm > .4 * spec.redline && t > popAt) { popAt = t + .35 + Math.random() * .6; audio.pop(); }
    }
    audio.update(state, dt);
    if (Math.round(t * 60) % 60 === 0) console.log(`${t.toFixed(1)} s gear ${gear} ${state.rpm.toFixed(0)} rpm ${(state.speed * 3.6).toFixed(0)} km/h load ${state.load.toFixed(2)}`);
  };
  let before = 0; for (let t = 1 / 60; t < LENGTH - .02; t += 1 / 60) { const q = Math.round(t * RATE / 128) * 128 / RATE; void ctx.suspend(q).then(() => { frame(q, q - before); before = q; return ctx.resume(); }); }
  const x = (await ctx.startRendering()).getChannelData(0), bytes = new Uint8Array(x.buffer); let s = ''; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768)); return btoa(s);
}, set);
await browser.close();
const made = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'f32le', '-ar', '44100', '-ac', '1', '-i', '-', '-map_metadata', '-1', '-codec:a', 'libmp3lame', '-b:a', '128k', new URL(`demo-${set}.mp3`, import.meta.url).pathname], { input: Buffer.from(raw, 'base64') });
process.stdout.write(made.stderr);
