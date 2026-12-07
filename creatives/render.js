// Рендер креативов: node render.js [static|video|all] [фильтр]
// PNG: 1080x1350 (лента 4:5). MP4: 1080x1920 (Reels/Stories/TikTok), 30 fps.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const ROOT = __dirname, OUT = path.join(ROOT, 'out');
const mode = process.argv[2] || 'all', filter = process.argv[3] || '';
const list = d => fs.readdirSync(path.join(ROOT, d)).filter(f => f.endsWith('.html') && f.includes(filter)).map(f => path.join(ROOT, d, f));

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  if (mode !== 'video') for (const file of list('static')) {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1350 } });
    await page.goto('file://' + file); await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(300);
    const out = path.join(OUT, path.basename(file, '.html') + '.png');
    await page.screenshot({ path: out }); console.log('✓', out); await page.close();
  }
  if (mode !== 'static') for (const file of list('video')) {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    await page.goto('file://' + file + '?render=1'); await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(300);
    const dur = await page.evaluate(() => window.DURATION), fps = 30, frames = Math.round(dur * fps);
    const tmp = fs.mkdtempSync(path.join(require('os').tmpdir(), 'frames-'));
    for (let i = 0; i < frames; i++) {
      await page.evaluate(ms => window.seek(ms), (i / fps) * 1000);
      await page.screenshot({ path: path.join(tmp, String(i).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 95 });
    }
    const out = path.join(OUT, path.basename(file, '.html') + '.mp4');
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', path.join(tmp, '%05d.jpg'),
      '-f', 'lavfi', '-t', String(dur), '-i', 'anullsrc=r=44100:cl=stereo', '-shortest',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-c:a', 'aac', '-movflags', '+faststart', out]);
    fs.rmSync(tmp, { recursive: true }); console.log('✓', out, `(${dur}s)`); await page.close();
  }
  await browser.close();
})();
