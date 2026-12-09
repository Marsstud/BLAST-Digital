// node render-overlay.js <outDir> <durationSec> [fps] [onlyTimes,comma]
// env WORDS=<words.json> OVERLAY=<file.html> BG=<bg.html> pick another script (defaults: take2.words.json, overlay.html)
// Renders bg.png and transparent overlay frames (overlay.html driven by window.seek)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [out, dur, fpsArg, only] = process.argv.slice(2);
  const fps = +(fpsArg || 30), END = +dur;
  fs.mkdirSync(out, { recursive: true });
  const words = JSON.parse(fs.readFileSync(process.env.WORDS || path.join(__dirname, 'take2.words.json'), 'utf8'));
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.goto('file://' + path.join(__dirname, process.env.BG || 'bg.html'));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(400);
  await p.screenshot({ path: path.join(out, 'bg.png') });
  await p.addInitScript(({ w, e }) => { window.WORDS = w; window.END = e; }, { w: words, e: END });
  await p.goto('file://' + path.join(__dirname, process.env.OVERLAY || 'overlay.html'));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(400);
  const times = only ? only.split(',').map(Number) : [...Array(Math.round(END * fps)).keys()].map(i => i / fps);
  let n = 0;
  for (const t of times) {
    await p.evaluate(t => window.seek(t), t);
    const name = only ? `t${t.toFixed(2)}.png` : `ov_${String(n).padStart(4, '0')}.png`;
    await p.screenshot({ path: path.join(out, name), omitBackground: true });
    n++;
  }
  await b.close();
  console.log('rendered', n);
})();
