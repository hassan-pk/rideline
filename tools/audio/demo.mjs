// Renders a short ride without a loudspeaker, through the game's own RideAudio class in a headless browser, to tools/audio/demo.mp3.
//   npx vite --port 5873 &   then   NODE_PATH=$(npm root -g) node tools/audio/demo.mjs http://localhost:5873   (needs Playwright and ffmpeg)
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
const { chromium } = createRequire(import.meta.url)('playwright');
const browser = await chromium.launch(), page = await browser.newPage(); page.on('console', m => console.log(m.text())); page.on('pageerror', e => console.log(String(e)));
await page.goto(`${process.argv[2]}/tools/audio/listen.html`);
const raw = await page.evaluate(async () => {
  const { RideAudio } = await import('/src/audio/audio.ts'); const RATE = 44100, LENGTH = 22, ctx = new OfflineAudioContext(1, LENGTH * RATE, RATE), audio = new RideAudio('/audio/', () => ctx);
  await audio.load(); audio.wake();
  // A little bike: revs follow the throttle in neutral, the gear and the speed when riding.
  const state = { rpm: 930, throttle: 0, load: 0, speed: 0, surface: 'asphalt', slip: 0, airborne: false, sliding: 0, firstPerson: false, engineOn: false };
  const PER = [0, 330, 215, 160]; let gear = 0, cut = 0, popAt = 0; const done = new Set(), once = (key, t, at, act) => { if (t >= at && !done.has(key)) { done.add(key); act(); } };
  const frame = (t, dt) => {
    once('start', t, .3, () => { state.engineOn = true; state.rpm = 1500; audio.start(); }); once('first', t, 6.2, () => { gear = 1; audio.shift(); }); once('stop', t, 20.2, () => { state.engineOn = false; audio.stop(); });
    const gas = t < 4.6 ? 0 : t < 5 ? .7 : t < 6.4 ? 0 : t < 15 ? 1 : 0; cut = Math.max(0, cut - dt); state.throttle += ((cut ? 0 : gas) - state.throttle) * Math.min(1, dt * 14);
    if (!gear || (state.speed < 3.2 && t > 15)) { if (t > 15 && gear) gear = 0; const goal = 930 + state.throttle * 4200; state.rpm += (goal - state.rpm) * dt * (goal > state.rpm ? 5 : 2.2); state.load = (goal - state.rpm) / 2500; state.speed = Math.max(0, state.speed - dt * 3); }
    else {
      const wheel = state.speed * PER[gear]; state.speed += (state.throttle * (gear === 1 ? 5.4 : gear === 2 ? 4.6 : 3.4) - (1 - state.throttle) * (cut ? .5 : t > 17.5 ? 9 : 4.5)) * dt; state.speed = Math.max(0, state.speed);
      state.rpm += (Math.max(wheel, state.throttle > .3 ? 1900 : 1000) - state.rpm) * Math.min(1, dt * 12); state.load = state.throttle * 1.7 - .7;
      if (state.throttle > .9 && wheel > 5150 && gear < 3) { gear++; cut = .28; audio.shift(); }
      if (t > 15 && wheel < 1700 && gear > 1) { gear--; audio.shift(); }
      if (t > 15.1 && state.rpm > 2300 && t > popAt) { popAt = t + .25 + Math.random() * .5; audio.pop(); }
    }
    audio.update(state, dt);
    if (Math.round(t * 60) % 60 === 0) console.log(`${t.toFixed(1)} s gear ${gear} ${state.rpm.toFixed(0)} rpm ${(state.speed * 3.6).toFixed(0)} km/h load ${state.load.toFixed(2)}`);
  };
  let before = 0; for (let t = 1 / 60; t < LENGTH - .02; t += 1 / 60) { const q = Math.round(t * RATE / 128) * 128 / RATE; void ctx.suspend(q).then(() => { frame(q, q - before); before = q; return ctx.resume(); }); }
  const x = (await ctx.startRendering()).getChannelData(0), bytes = new Uint8Array(x.buffer); let s = ''; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768)); return btoa(s);
});
await browser.close();
const made = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'f32le', '-ar', '44100', '-ac', '1', '-i', '-', '-map_metadata', '-1', '-codec:a', 'libmp3lame', '-b:a', '128k', new URL('demo.mp3', import.meta.url).pathname], { input: Buffer.from(raw, 'base64') });
process.stdout.write(made.stderr);
