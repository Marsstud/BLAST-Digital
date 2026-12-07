// Раскадровка: кадры из видео-шаблонов + текст озвучки, что на экране, звук, задача кадра.
// node storyboard/build.js → storyboard/*.png и storyboard/index.html
const { chromium } = require('playwright'); const fs=require('fs'),path=require('path');
const D=__dirname, SB=JSON.parse(fs.readFileSync(path.join(D,'storyboard.json')));
const plan=JSON.parse(fs.readFileSync(path.join(D,'../audio/plan.json')));
const CSS=fs.readFileSync(path.join(D,'sb.css'),'utf8');
const fmt=s=>{s=Math.max(0,s);return `0:${String(Math.floor(s)).padStart(2,'0')}`;};
(async()=>{const b=await chromium.launch();let all='';
 for(const [name,v] of Object.entries(SB)){
  const p=await b.newPage({viewport:{width:1080,height:1920}});
  await p.goto('file://'+path.join(D,'../video',name+'.html')+'?render=1');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
  const sc=plan[name].scenes; const rows=[];
  for(let i=0;i<v.shots.length;i++){const s=v.shots[i];await p.evaluate(ms=>seek(ms),s.t*1000);
   const img=(await p.screenshot({type:'jpeg',quality:80})).toString('base64');
   rows.push({...s,img,from:s.from??sc[i][0],to:s.to??sc[i][1],n:i+1});}
  await p.close();
  const html=`<section class="sb"><header><div><div class="label">Раскадровка</div><h1>${v.title}</h1></div>
   <div class="meta"><div><span class="label">Длина</span>${v.len} · 9:16 · 1080×1920</div><div><span class="label">Голос</span>${v.voice}</div><div><span class="label">Музыка</span>${v.music}</div></div></header>
   <div class="grid" style="grid-template-columns:repeat(${rows.length},1fr)">${rows.map(r=>`<article>
    <div class="tc"><b>${String(r.n).padStart(2,'0')}</b><span>${fmt(r.from)}–${fmt(r.to)}</span></div>
    <img src="data:image/jpeg;base64,${r.img}">
    <div class="goal">${r.goal}</div>
    <dl><dt>Голос</dt><dd class="vo">«${r.vo}»</dd><dt>Кадр</dt><dd>${r.screen}</dd><dt>Звук</dt><dd>${r.sfx}</dd></dl></article>`).join('')}</div></section>`;
  all+=html;
  const page=await b.newPage({viewport:{width:rows.length*440+120,height:1200}});
  await page.setContent(`<!DOCTYPE html><html><head><meta charset="utf-8"><style>${CSS}</style></head><body>${html}</body></html>`);
  await page.evaluate(()=>document.fonts.ready);await page.waitForTimeout(400);
  const h=await page.evaluate(()=>document.body.scrollHeight);await page.setViewportSize({width:rows.length*440+120,height:h});
  await page.screenshot({path:path.join(D,name+'.png'),fullPage:true});await page.close();console.log('✓',name);
 }
 fs.writeFileSync(path.join(D,'index.html'),`<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>Раскадровка — таргет-креативы</title><link rel="stylesheet" href="sb.css"></head><body>${all}</body></html>`);
 await b.close();})();
