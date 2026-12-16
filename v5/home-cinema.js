(() => {
  'use strict';
  const home = document.getElementById('home');
  if (!home || !('IntersectionObserver' in window)) return;
  const frames = [...home.querySelectorAll(':scope > [data-frame]')];
  const names = ['封面','第一卷 · 月面','第二卷 · 彗星','第三卷 · 环行星','第四卷 · 双星','第五卷 · 中子星','第六卷 · 创生之柱','第七卷 · 引力透镜','第八卷 · 螺旋星系'];
  const rail = document.createElement('nav');
  rail.className = 'cineRail';
  rail.setAttribute('aria-label','首页九幕导航');
  if (!frames.length) return;
  const links = new Map();
  frames.forEach((el,i) => {
    const a = document.createElement('a');
    a.href = '#'+(i===0?'home':el.id);
    a.textContent = el.dataset.frame;
    a.title = names[i]; a.setAttribute('aria-label',names[i]);
    rail.append(a); links.set(el,a);
  });
  home.append(rail);
  function set(el) {
    for (const [frame,link] of links) {
      if (frame===el) link.setAttribute('aria-current','location');
      else link.removeAttribute('aria-current');
    }
  }
  const observer = new IntersectionObserver(records => {
    for (const row of records) if (row.isIntersecting) set(row.target);
  },{rootMargin:'-48% 0px -51% 0px'});
  frames.forEach(el=>observer.observe(el));
  set(frames[0]);
})();
