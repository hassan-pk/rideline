// What costs how much: NODE_PATH=$(npm root -g) node tools/world/count.cjs <url> [quality] — draw calls and triangles all along the loop.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 640, height: 360 } });
  p.on('pageerror', (e) => console.log('ERROR', e.message));
  await p.goto(`${process.argv[2]}?still=1&q=${process.argv[3] ?? 1}`);
  await p.waitForFunction(() => document.title === 'ready', null, { timeout: 90000 });
  const rows = await p.evaluate(async () => {
    const out = [];
    for (let s = 0; s < 2614; s += 130) { const r = await window.shot({ s: String(s), o: '1.6', h: '1.55', look: '25' }); out.push([s, r.calls, r.triangles]); }
    return out;
  });
  const max = (i) => rows.reduce((a, r) => (r[i] > a[i] ? r : a));
  const mean = (i) => Math.round(rows.reduce((a, r) => a + r[i], 0) / rows.length);
  console.log('calls: mean', mean(1), 'most', max(1)[1], 'at', max(1)[0], '| triangles: mean', mean(2), 'most', max(2)[2], 'at', max(2)[0]);
  const worst = max(2)[0];
  console.log(await p.evaluate(async (s) => {
    const parts = {}; await window.shot({ s: String(s) });
    window.scene.traverse((o) => { if (!o.isMesh) return; const f = o.onBeforeRender; o.onBeforeRender = (...a) => { const k = o.name || o.material.name, n = ((o.geometry.index ?? o.geometry.attributes.position).count / 3) * (o.isInstancedMesh ? o.count : 1); (parts[k] ??= [0, 0]); parts[k][0]++; parts[k][1] += n; }; });
    await window.shot({ s: String(s) });
    return JSON.stringify(parts);
  }, worst));
  await b.close();
})();
