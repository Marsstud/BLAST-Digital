// Финальный экспорт в максимальном качестве → final/
// Статика: PNG 2160×2700 (×2) + PNG 1080×1350 + JPG 1080×1350 (q95, для загрузки в Ads Manager).
// Видео: рендер ×2 без сжатия (PNG-кадры) → 4K-мастер 2160×3840 + 1080×1920 (сжатие с 4K, высокий битрейт), звук из audio/*.mix.wav.
const { chromium } = require('playwright');
const fs=require('fs'),path=require('path'),os=require('os'),{execFileSync}=require('child_process');
const R=__dirname,F=path.join(R,'final'),only=process.argv[2]||'';
const ff=a=>execFileSync('ffmpeg',['-y','-loglevel','error',...a]);
(async()=>{fs.mkdirSync(path.join(F,'static'),{recursive:true});fs.mkdirSync(path.join(F,'video'),{recursive:true});
const b=await chromium.launch();
for(const f of fs.readdirSync(path.join(R,'static')).filter(f=>f.endsWith('.html')&&f.includes(only))){
  const n=path.basename(f,'.html'),p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:2});
  await p.goto('file://'+path.join(R,'static',f));await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
  const big=path.join(F,'static',n+'@2x-2160x2700.png');await p.screenshot({path:big});await p.close();
  ff(['-i',big,'-vf','scale=1080:1350:flags=lanczos',path.join(F,'static',n+'-1080x1350.png')]);
  ff(['-i',big,'-vf','scale=1080:1350:flags=lanczos','-q:v','1',path.join(F,'static',n+'-1080x1350.jpg')]);
  console.log('✓ static',n);}
for(const f of fs.readdirSync(path.join(R,'video')).filter(f=>f.endsWith('.html')&&f.includes(only))){
  const n=path.basename(f,'.html'),p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:2});
  await p.goto('file://'+path.join(R,'video',f)+'?render=1');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
  const dur=await p.evaluate(()=>window.DURATION),fps=30,N=Math.round(dur*fps),tmp=fs.mkdtempSync(path.join(os.tmpdir(),'fr-'));
  for(let i=0;i<N;i++){await p.evaluate(ms=>seek(ms),i/fps*1000);await p.screenshot({path:path.join(tmp,String(i).padStart(5,'0')+'.png')});}
  await p.close();const wav=path.join(R,'audio',n+'.mix.wav'),inp=['-framerate',String(fps),'-i',path.join(tmp,'%05d.png'),'-i',wav];
  const v=['-c:v','libx264','-profile:v','high','-preset','slow','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709'];
  const a=['-c:a','aac','-b:a','320k','-ar','48000','-shortest','-movflags','+faststart'];
  ff([...inp,...v,'-crf','12','-maxrate','60M','-bufsize','120M',...a,path.join(F,'video',n+'-4K-2160x3840.mp4')]);
  ff([...inp,'-vf','scale=1080:1920:flags=lanczos',...v,'-crf','14','-maxrate','25M','-bufsize','50M',...a,path.join(F,'video',n+'-1080x1920.mp4')]);
  fs.rmSync(tmp,{recursive:true});console.log('✓ video',n,dur+'s');}
await b.close();})();
