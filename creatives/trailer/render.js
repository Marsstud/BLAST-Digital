// node render.js <headsDir> <outDir> [onlyTimes,comma]
// Renders trailer.html frame by frame (30 fps) to JPEG; window.seek(t) drives everything.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [heads, out, only] = process.argv.slice(2);
  const FPS = 30, END = 23.4;
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.addInitScript(h => { window.HEADS = h; }, 'file://' + path.resolve(heads) + '/');
  await p.goto('file://' + path.join(__dirname, 'trailer.html'));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(500);
  const times = only ? only.split(',').map(Number) : [...Array(Math.round(END * FPS)).keys()].map(i => i / FPS);
  let n = 0;
  for (const t of times) {
    await p.evaluate(t => window.seek(t), t);
    const name = only ? `p${t.toFixed(2)}.jpg` : `f_${String(n).padStart(4, '0')}.jpg`;
    await p.screenshot({ path: path.join(out, name), type: 'jpeg', quality: 93 });
    n++;
  }
  await b.close();
  console.log('rendered', n);
})();
