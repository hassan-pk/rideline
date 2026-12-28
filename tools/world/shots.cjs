// Takes pictures of the world: NODE_PATH=$(npm root -g) node tools/world/shots.cjs <url> <out folder> [quality] [names...]
const { chromium } = require('playwright');
const SHOTS = {
  straight: { s: '125', look: '40' }, sweep: { s: '455', look: '30' }, lake: { s: '560', look: '28' }, climb: { s: '900', look: '26' },
  hairpin: { s: '1040', look: '22', h: '1.7' }, inhair: { s: '1312', look: '16', o: '1.8' }, high: { s: '1660', look: '30' }, down: { s: '1890', look: '30' }, fork: { s: '2185', look: '30' },
  valley: { eye: '520,14,210', at: '-140,0,420', fov: '58' }, valley2: { eye: '470,30,330', at: '60,0,-250', fov: '55' }, peaks: { eye: '-14,2.2,250', at: '-60,40,900', fov: '50' },
  pad: { eye: '4,1.6,20', at: '45,0,95' }, tarmac: { s: '330', look: '6', h: '1.2', lh: '0' }, verge: { s: '700', o: '2.6', look: '12', h: '1.1', lh: '0.2' }, branch: { eye: '120,1.6,-126.5', at: '40,1.2,-122' }, junction: { eye: '1.6,1.6,-95', at: '10,0.6,-55' }, river: { eye: '-55,2.5,150', at: '-110,-3,260' }, tree: { s: '548', o: '2', look: '9', h: '1.6', lh: '3' }, post: { s: '61.6', o: '2.3', look: '3', h: '0.5', lh: '0.1', fov: '30' }, chase: { s: '1540', o: '1', look: '24', h: '2.3' },
};
(async () => {
  const [url, out, quality = '1', ...names] = process.argv.slice(2);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  p.on('console', (m) => { if (m.type() !== 'debug') console.log(m.text().slice(0, 1500)); });
  p.on('pageerror', (e) => console.log('ERROR', e.message));
  const t = Date.now();
  await p.goto(`${url}?still=1&q=${quality}${process.argv.includes('post') ? '&post=1' : ''}`);
  await p.waitForFunction(() => document.title === 'ready', null, { timeout: 90000 });
  console.log('ready after', Date.now() - t);
  for (const n of names.length ? names : Object.keys(SHOTS)) {
    const r = await p.evaluate(async (s) => { for (const k of ['s', 'o', 'h', 'lh', 'look', 'fov', 'eye', 'at']) if (!(k in s)) s[k] = undefined; const u = Object.fromEntries(Object.entries(s).filter(([, v]) => v !== undefined)); return window.shot({ o: '1.6', h: '1.55', lh: '1.15', fov: '62', ...u }); }, SHOTS[n]);
    await p.screenshot({ path: `${out}/${n}.png`, timeout: 60000 });
    console.log(n, JSON.stringify(r));
  }
  await b.close();
})();
