/** Pictures of the rider in three.js.  node render.mjs <out dir> [sheet|final|name,name] [--lod] [--clay] */
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const req = createRequire(import.meta.url);
let chromium; try { ({ chromium } = req('playwright')); } catch { ({ chromium } = req('/opt/node22/lib/node_modules/playwright')); }
const root = path.resolve(import.meta.dirname, '../..');
const out = process.argv[2], what = process.argv[3] ?? 'sheet', lod = process.argv.includes('--lod'), clay = process.argv.includes('--clay');
export const SHOTS = {
  cback: { pose: 'cruise', from: [0, 1.7, -3.2], at: [0, .88, .35], fov: 26 },
  cquarter: { pose: 'cruise', from: [2.2, 1.6, -2.2], at: [0, .85, .5], fov: 28 },
  cside: { pose: 'cruise', from: [4, 1.15, .5], at: [0, .85, .6], fov: 26 },
  cfront: { pose: 'cruise', from: [-2.0, 1.4, 3.4], at: [0, .95, .5], fov: 26, light: [-.5, .7, .6] },
  cfirst: { pose: 'cruise', from: [0, 1.56, .44, 'eye'], at: [0, .98, 1.0], fov: 75, hide: true },
  clean: { pose: 'cruiselean', from: [.9, 1.4, -3.2], at: [.45, .68, .35], fov: 28, lean: 40 },
  cleanfront: { pose: 'cruiselean', from: [2.6, 1.2, 3.4], at: [.5, .68, .5], fov: 27, lean: 40, light: [.5, .7, .6] },
  chead: { pose: 'cruise', from: [1.0, 1.65, 1.5], at: [0, 1.36, .4], fov: 24, light: [.5, .7, .6] },
  cback2: { pose: 'cruise', from: [.75, 1.6, -1.1], at: [0, 1.2, .35], fov: 34 },
  cleg: { pose: 'cruise', from: [1.9, .8, .3], at: [.18, .5, .6], fov: 26 },
  cfists: { pose: 'cruise', from: [.12, 1.45, .55], at: [.36, 1.06, .85], fov: 28 },
  back: { pose: 'ride', from: [0, 1.75, -3.6], at: [0, .98, .35], fov: 25 },
  quarter: { pose: 'ride', from: [2.3, 1.7, -2.4], at: [0, .98, .4], fov: 26 },
  side: { pose: 'ride', from: [4, 1.2, .4], at: [0, .97, .45], fov: 27 },
  front: { pose: 'ride', from: [-1.9, 1.5, 3.2], at: [0, 1.07, .45], fov: 26, light: [-.5, .7, .6] },
  first: { pose: 'ride', from: [0, 1.60, .55, 'eye'], at: [0, 1.0, 1.0], fov: 75, hide: true },
  lean: { pose: 'lean', from: [.9, 1.4, -3.4], at: [.45, .78, .3], fov: 26, lean: 40 },
  leanfront: { pose: 'lean', from: [2.4, 1.2, 3.2], at: [.6, .75, .4], fov: 30, lean: 40, light: [.5, .7, .6] },
  stand: { pose: 'stand', from: [2.6, 1.7, -2.4], at: [0, 1.15, .4], fov: 32 },
  standside: { pose: 'stand', from: [4, 1.4, .4], at: [0, 1.15, .4], fov: 30 },
  walk: { pose: 'walk', from: [2.4, 1.5, -2.8], at: [0, .95, 0], fov: 32 },
  walkfront: { pose: 'walk', from: [-1.8, 1.4, 3.4], at: [0, .95, 0], fov: 30, light: [-.5, .7, .6] },
  tfront: { pose: 'tpose', from: [0, 1.2, 4], at: [0, .95, 0], fov: 30, light: [-.5, .7, .6] },
  tback: { pose: 'tpose', from: [0, 1.3, -4], at: [0, .95, 0], fov: 30 },
  hands: { pose: 'ride', from: [.75, 1.45, .75], at: [.33, 1.13, .85], fov: 32 },
  shoulder: { pose: 'ride', from: [1.0, 1.75, -.4], at: [.15, 1.3, .45], fov: 34 },
  knee: { pose: 'ride', from: [1.2, .9, 1.4], at: [.15, .6, .45], fov: 34, light: [.5, .7, .6] },
  helmet: { pose: 'ride', from: [.9, 1.75, 1.5], at: [0, 1.58, .5], fov: 24, light: [.5, .7, .6] },
  seat: { pose: 'stand', from: [.5, 1.0, -1.6], at: [0, .98, .2], fov: 30, bikeOn: false },
  spot: { pose: 'ride', from: [1.0, 1.95, .25], at: [.16, 1.36, .42], fov: 14 },
  fists: { pose: 'ride', from: [.12, 1.5, .62], at: [.33, 1.13, .9], fov: 26 },
  under: { pose: 'ride', from: [.1, .95, 1.35], at: [.36, 1.13, .9], fov: 22, light: [.1, .7, .8] },
  boot: { pose: 'ride', from: [1.3, .7, -.1], at: [.17, .45, .33], fov: 26 },
  port: { pose: 'ride', from: [.9, 1.75, 1.5], at: [.08, 1.62, .56], fov: 7, light: [.5, .7, .6] },
  hem: { pose: 'stand', from: [.35, 1.0, -1.2], at: [.05, 1.1, .1], fov: 16, bikeOn: false },
  thighs: { pose: 'ride', from: [1.0, 1.7, 1.3], at: [0, .85, .5], fov: 32, bikeOn: false, light: [.5, .7, .6] },
  helmetback: { pose: 'ride', from: [.55, 1.75, -.75], at: [0, 1.5, .4], fov: 32 },
};
const mime = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript', '.glb': 'model/gltf-binary' };
const srv = http.createServer((q, s) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'content-type': mime[path.extname(f)] ?? 'application/octet-stream' }); fs.createReadStream(f).pipe(s); }).listen(0);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const pg = await b.newPage({ viewport: { width: 1280, height: 1280 } });
pg.on('console', (m) => { if (m.type() === 'error' && !m.text().includes('404')) console.log(m.text()); }); pg.on('pageerror', (e) => console.log(String(e)));
await pg.goto(`http://localhost:${srv.address().port}/assets-src/rider/view.html`); await pg.waitForFunction('window.ready');
await pg.evaluate((u) => window.load(u), `/public/models/rider${lod ? '_lod' : ''}.glb`);
fs.mkdirSync(out, { recursive: true });
const FINAL = { cback: 'back', cquarter: 'three-quarter', clean: 'leaning', cfirst: 'first-person', cfront: 'front' };
const names = what === 'sheet' ? Object.keys(SHOTS) : what === 'final' ? Object.keys(FINAL) : what.split(',');
for (const n of names) {
  const fin = what === 'final';
  const { info, url } = await pg.evaluate(([s]) => { const info = window.shot(s); return { info, url: document.querySelector('canvas').toDataURL('image/jpeg', s.q) }; }, [{ ...SHOTS[n], clay, w: fin ? 1280 : 640, h: fin ? 960 : 640, q: fin ? .9 : .93 }]);
  if (info) console.log(n, JSON.stringify(info));
  fs.writeFileSync(path.join(out, `${fin ? FINAL[n] : n}.jpg`), Buffer.from(url.split(',')[1], 'base64'));
}
await b.close(); srv.close();
