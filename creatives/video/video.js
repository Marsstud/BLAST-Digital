// Детерминированный таймлайн: seek(ms) ставит все CSS-анимации на нужный кадр.
// Сцены: <section class="scene" data-s="0" data-e="2.5"> (секунды). В браузере — проигрывается по кругу.
(function(){
  const scenes=[...document.querySelectorAll('.scene')];
  const bar=document.querySelector('.progress');
  window.seek=function(ms){
    const t=ms/1000;
    scenes.forEach(s=>s.classList.toggle('on',t>=+s.dataset.s&&t<+s.dataset.e));
    document.getAnimations().forEach(a=>{a.pause();a.currentTime=ms;});
    const cur=scenes.find(s=>s.classList.contains('on'));document.body.classList.toggle('on-dark',!!cur&&cur.classList.contains('dark'));
    if(bar) bar.style.width=(100*t/window.DURATION)+'%';
    if(window.onSeek) window.onSeek(t);
  };
  if(!location.search.includes('render')){
    const t0=performance.now();
    (function loop(){seek((performance.now()-t0)%(window.DURATION*1000));requestAnimationFrame(loop);})();
  } else seek(0);
})();
