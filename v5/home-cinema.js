(() => {
  'use strict';
  const home = document.getElementById('home');
  if (!home || !('IntersectionObserver' in window)) return;
  const frames = [...home.querySelectorAll(':scope > [data-frame]')];
  const names = ['引力与光','波形观测','镜头转换','进入课堂','全书星图','下一步'];
  const rail = document.createElement('nav');
  rail.className = 'cineRail';
  rail.setAttribute('aria-label','首页六幕导航');
  if (!frames[5]?.id) frames[5].id = 'cine-end';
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
