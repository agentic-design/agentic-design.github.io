/* Run from website: node scripts/render_fem_browser.cjs. Requires a local site
   server at 127.0.0.1:8765 and playwright (NODE_PATH can point to its install). */
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const out = path.resolve('../outputs/verification_fem/renders'); fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1200, height: 850 }, deviceScaleFactor: 1 });
  await page.route('**/fem-preview', r => r.fulfill({ contentType: 'text/html', body: '<style>body{margin:0}canvas{display:block;width:1200px;height:850px}</style><canvas></canvas>' }));
  await page.goto('http://127.0.0.1:8765/fem-preview');
  await page.evaluate(async () => { const { createFEMViewer } = await import('/assets/fem-viewer.js'); window.viewer = await createFEMViewer(document.querySelector('canvas')); });
  for (const name of ['task', 'jam']) {
    await page.evaluate(name => { viewer.setCase(name); viewer.setCamera(45, 23); }, name);
    await page.screenshot({ path: `${out}/${name}.png` });
    await page.evaluate(() => viewer.setCamera(45, 23, 3.4, [-69, -31, -141]));
    await page.screenshot({ path: `${out}/${name}-detail.png` });
  }
  await page.evaluate(() => viewer.setView('assembly')); await page.screenshot({ path: `${out}/assembly.png` });
  await page.evaluate(() => { viewer.setView('stress'); viewer.setLoads(true); viewer.setCamera(45, 23); }); await page.screenshot({ path: `${out}/loads.png` });
  await page.evaluate(() => viewer.setLoads(false));
  for (let k = 0; k < 300; k++) {
    await page.evaluate(k => {
      if (k === 0) { viewer.setView('stress'); viewer.setCase('task'); }
      if (k === 100) viewer.setCase('jam');
      if (k === 200) viewer.setView('deformation');
      if (k < 100) viewer.setCamera(45 + 25 * Math.sin(k / 100 * Math.PI), 23);
      else if (k < 200) viewer.setCamera(45 - 20 * Math.sin((k - 100) / 100 * Math.PI), 23);
      else { viewer.setCamera(45, 23); viewer.setDeformation(200 * Math.sin((k - 200) / 99 * Math.PI) ** 2); }
    }, k);
    await page.screenshot({ path: `${out}/${String(k).padStart(4, '0')}.png` });
  }
  await browser.close(); console.log('FEM figures and 300 video frames rendered');
})().catch(error => { console.error(error); process.exit(1); });
