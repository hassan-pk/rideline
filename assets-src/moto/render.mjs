// Pictures of the bike in three.js, as players see it: node render.mjs <bike> <out folder> [views, comma separated] [--lod] [--w=1280] [--jpg]
// Needs Playwright with Chromium (a global install is found too).
import { createServer } from 'node:http';
import { readFile, mkdir } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { execSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const args = process.argv.slice(2);
const flags = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const [bike, out, views] = args.filter((a) => !a.startsWith('--'));
let playwright;
try {
  playwright = createRequire(import.meta.url)('playwright');
} catch {
  playwright = createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright');
}
const types = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.glb': 'model/gltf-binary' };
const server = createServer(async (q, r) => {
  const p = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  try {
    if (!p.startsWith(root)) throw 0;
    const b = await readFile(p);
    r.writeHead(200, { 'content-type': types[path.extname(p)] ?? 'application/octet-stream' }).end(b);
  } catch {
    r.writeHead(404).end();
  }
}).listen(0);
const port = server.address().port;
const w = Number(flags.w ?? 1280);
const h = Math.round(w * 0.625);
const browser = await playwright.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: w, height: h } });
page.on('console', (m) => m.type() !== 'warning' && console.log('page:', m.text()));
page.on('pageerror', (e) => (console.log('page error:', e.message), process.exit(1)));
await page.goto(`http://localhost:${port}/assets-src/moto/render.html?model=${bike}${'lod' in flags ? '_lod' : ''}`);
await page.waitForFunction('window.ready', null, { timeout: 40000 });
await mkdir(out, { recursive: true });
for (const v of (views ?? 'side,front,rear,top,eye').split(',')) {
  await page.evaluate((n) => window.shot(n), v);
  const jpg = 'jpg' in flags;
  await page.screenshot({ path: path.join(out, `${v}.${jpg ? 'jpg' : 'png'}`), ...(jpg ? { type: 'jpeg', quality: Number(flags.q ?? 84) } : {}) });
}
await browser.close();
server.close();
