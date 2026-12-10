// Детерминированный таймлайн: seek(ms) ставит все CSS-анимации на нужный кадр.
// Сцены: <section class="scene" data-s="0" data-e="2.5"> (секунды исходного таймлайна).
// window.RETIME = [[s,e],...] — новые границы сцен (под длину озвучки). Внутри сцены
// анимации идут в обычной скорости, затем «держат» финальный кадр до конца сцены.
(function(){
  const scenes=[...document.querySelectorAll('.scene')];
  const bar=document.querySelector('.progress');
  const R=window.RETIME;
  if(R) window.DURATION=R[R.length-1][1];
  function toSrc(t){ // новое время → исходное
    if(!R) return t;
    for(let i=0;i<R.length;i++){const [ns,ne,kk]=R[i];if(t<ne||i===R.length-1){
      const s=+scenes[i].dataset.s,e=Math.min(+scenes[i].dataset.e,s+60),len=e-s,nlen=ne-ns;
      const k=kk||(nlen<len?len/nlen:1);           // k — скорость анимаций сцены
      const st=s+(t-ns)*k;return (i===R.length-1)?st:Math.min(st,e-0.001);}}
    return t;
  }
  window.seek=function(ms){
    const T=ms/1000,t=toSrc(T);
    scenes.forEach(s=>s.classList.toggle('on',t>=+s.dataset.s&&t<+s.dataset.e));
    document.getAnimations().forEach(a=>{a.pause();a.currentTime=t*1000;});
    const cur=scenes.find(s=>s.classList.contains('on'));document.body.classList.toggle('on-dark',!!cur&&cur.classList.contains('dark'));
    if(bar) bar.style.width=(100*T/window.DURATION)+'%';
    if(window.onSeek) window.onSeek(t);
  };
  if(!location.search.includes('render')){
    const t0=performance.now();
    (function loop(){seek((performance.now()-t0)%(window.DURATION*1000));requestAnimationFrame(loop);})();
  } else seek(0);
})();
