/* paper.js · 主题状态与夜读开关（不改 KaTeX） */
(function () {
  'use strict';
  var root = document.documentElement;
  var SELF = (document.currentScript && document.currentScript.src) || '';
  /* 站点根：统一去掉卷目录与 assets/paper.js，避免生成 /volN/search.html 这类死链 */
  // A versioned volume must open the matching classroom, not a cached batch.
  const courseQuery=SELF.match(/[?]courses=[a-f0-9]{12}$/)?.[0]||'';
  var SITE = (function () {
    try {
      var u = new URL(SELF, location.href);
      /* 去掉末尾 assets/paper.js 得到站点根；若上上位是卷目录（volN/、sample/）再退一层。
         这样 GitHub Pages 子路径（/landau-v3/…）与本地根路径都能得到正确根，
         不会生成 /search.html 这类越级死链。 */
      u.pathname = u.pathname.replace(/assets\/paper\.js$/, '');
      var segs = u.pathname.split('/');
      if (/^(?:vol\d+|sample)$/i.test(segs[segs.length - 2] || '')) segs.splice(segs.length - 2, 1);
      u.pathname = segs.join('/');
      u.search = ''; u.hash = '';
      return u.href;
    } catch (e) {
      return SELF.replace(/assets\/paper\.js(?:\?.*)?$/, '');
    }
  })();
  // Rebuilt by v4/build_courses.cjs. Keep original lessons lightweight.
  var SHORT_COURSES = ["L0-01","L0-02","L0-03","L0-04","L0-05","L0-06","L0-07","L0-08","L0-09","L0-10","L0-11","L0-12","L0-13","L0-14","L0-15","L0-16","L0-17","L0-18","L0-19","L0-20","L0-21","L0-22","L0-23","L0-24","L0-25","L0-26","L0-27","L0-28","L0-29","L0-30","L1-01","L1-02","L1-03","L1-04","L1-05","L1-06","L1-07","L1-08","L1-09","L1-10","L1-11","L1-12","L1-13","L1-14","L1-15","L1-16","L1-17","L1-18","L1-19","L1-20","L1-21","L1-22","L1-23","L1-24","L1-25","L1-26","L1-27","L1-28","L2-01","L2-02","L2-03","L2-04","L2-05","L2-06","L2-07","L2-08","L2-09","L2-10","L2-11","L2-12","L2-13","L2-14","L2-15","L2-16","L2-17","L2-18","L2-19","L3-01","L3-02","L3-03","L3-04","L3-05","L3-06","L3-07","L3-08","L3-09","L3-10","L3-11","L3-12","L3-13","L3-14","L3-15","L3-16","L3-17","L3-18","L3-19","L3-20","L3-21","L3-22","L3-23","L4-01","L4-02","L4-03","L4-04","L4-05","L4-06","L4-07","L4-08","L4-09","L4-10","L4-11","L4-12","L4-13","L4-14","L4-15","L4-16","L4-17","L4-18","L4-19","L4-20","L4-21","L4-22","L4-23","L5-01","L5-02","L5-03","L5-04","L5-05","L5-06","L5-07","L5-08","L5-09","L5-10","L5-11","L5-12","L5-13","L5-14","L5-15","L5-16","L5-17","L5-18","L5-19","L5-20","L5-21","L5-22","L5-23","L6-01","L6-02","L6-03","L6-04","L6-05","L6-06","L6-07","L6-08","L6-09","L6-10","L6-11","L6-12","L6-13","L6-14","L6-15","L6-16","L6-17","L6-18","L6-19","L6-20","L6-21","L6-22","L7-01","L7-02","L7-03","L7-04","L7-05","L7-06","L7-07","L7-08","L7-09","L7-10"];
  var KEY_MODE = 'landau.v5.reader.mode';
  var KEY_PAL = 'landau.v5.reader.palette';

  function read(k) {
    try { return localStorage.getItem(k); } catch (e) { return null; }
  }
  function write(k, v) {
    try { localStorage.setItem(k, v); } catch (e) {}
  }

  /* 尽早应用，避免夜读状态闪烁；doctype 已解析时直接生效 */
  if (!root.getAttribute('data-palette')) {
    var p = read(KEY_PAL);
    if (p === 'a' || p === 'b') root.setAttribute('data-palette', p);
  }
  root.setAttribute('data-mode',read(KEY_MODE)==='light'?'light':'night');

  function label() {
    var night = root.getAttribute('data-mode') === 'night';
    return night ? '日读' : '夜读';
  }

  function sync(btn) {
    var night = root.getAttribute('data-mode') === 'night';
    btn.textContent = label();
    btn.setAttribute('aria-pressed', night ? 'true' : 'false');
    btn.setAttribute('aria-label', night ? '切换到浅色纸感模式' : '切换到夜读模式');
  }

  function mountBack(bar){
    if(!bar.insertBefore || bar.querySelector('.iv-back'))return;
    var path=location.pathname,entry=null;
    var current=path.match(/\/(sample|vol[2-8])\/(L[0-7]-\d{2})\.html$/);
    var sitePath=new URL(SITE).pathname;
    var key='landau.v5.reader.entry';
    var targets={'#home':'首页','#books':'选卷','#finder':'检索','#volumes':'卷目录','#lessons':'课程','#waves':'实验室','#me':'我的学习'};
    try{
      var saved=JSON.parse(sessionStorage.getItem(key));
      if(saved && saved.path===path){
        entry=saved;
        sessionStorage.removeItem(key);
        if(window.history)history.replaceState(Object.assign({},history.state,{landauReader:saved}),'');
      }else if(window.history && history.state && history.state.landauReader && history.state.landauReader.path===path){
        entry=history.state.landauReader;
      }
    }catch(e){}
    var back=document.createElement('a');
    back.className='iv-back';
    var fallback=current&&SHORT_COURSES.includes(current[2])?'#'+current[2]:'#books';
    var name=fallback==='#books'?'八卷目录':'互动短课';
    var from=entry&&entry.hash;
    var course=from&&/^#L[0-7]-\d{2}(?:\/(?:note|formula|ch[0-9]+))?$/.test(from);
    if(entry && (Object.prototype.hasOwnProperty.call(targets,from)||course)){
      fallback=from;name=course?'课堂':targets[from];
    }
    back.href=SITE+'index.html'+courseQuery+fallback;
    if(entry && entry.reader && /^(?:(?:sample|vol[2-8])\/(?:index|L[0-7]-\d{2})|search|symbols|spec)\.html$/.test(entry.reader)){
      back.href=SITE+entry.reader;
      name=entry.reader==='search.html'?'搜索':entry.reader==='symbols.html'?'符号表':entry.reader.endsWith('/index.html')?'本卷目录':'原文';
    }else if(!entry&&current&&fallback==='#books'){
      back.href=SITE+current[1]+'/index.html';name='本卷目录';
    }
    back.textContent='← 返回'+name;
    back.addEventListener('click',function(){
      if(!entry)return;
      try{
        if(entry.reader){
          sessionStorage.setItem('landau.v5.reader.resume',JSON.stringify(entry));
          if(entry.parent)sessionStorage.setItem(key,JSON.stringify(entry.parent));
          else sessionStorage.removeItem(key);
        }else if(entry.hash===fallback){
          sessionStorage.setItem('landau.v5.reader.return',JSON.stringify(entry));
          sessionStorage.removeItem(key);
        }
      }catch(e){}
    });
    bar.insertBefore(back,bar.firstChild);
    function resume(){
      try{
        var data=JSON.parse(sessionStorage.getItem('landau.v5.reader.resume'));
        if(!data||sitePath+data.reader!==path)return;
        sessionStorage.removeItem('landau.v5.reader.resume');
        var q=document.getElementById('q')||document.getElementById('sym-search');
        if(q&&data.q){q.value=data.q;q.dispatchEvent(new Event('input'))}
        if(Number.isFinite(data.y))window.setTimeout(function(){window.scrollTo(0,data.y)},q?180:0);
      }catch(e){}
    }
    if(document.readyState==='complete')resume();
    else window.addEventListener('load',resume,{once:true});
    document.addEventListener('click',function(e){
      var a=e.target.closest && e.target.closest('a[href]');
      if(!a||a===back||e.metaKey||e.ctrlKey||e.shiftKey||a.target==='_blank')return;
      var target=new URL(a.href,location.href);
      if(target.origin!==location.origin||!target.pathname.startsWith(sitePath)||target.pathname===path)return;
      var rel=target.pathname.slice(sitePath.length);
      if(!/^(?:(?:sample|vol[2-8])\/(?:index|L[0-7]-\d{2})|search|symbols|spec)\.html$/.test(rel))return;
      var q=document.getElementById('q')||document.getElementById('sym-search');
      var next={path:target.pathname,reader:path.slice(sitePath.length),y:window.scrollY,q:q?q.value:''};
      if(entry)next.parent=Object.assign({},entry,{parent:null});
      // Keep the original destination while paging through consecutive lessons.
      if(current && /\/L[0-7]-\d{2}\.html$/.test(rel)){
        next=entry?Object.assign({},entry,{path:target.pathname}):{path:target.pathname,reader:current[1]+'/index.html'};
      }
      try{sessionStorage.setItem(key,JSON.stringify(next))}catch(e){}
    },true);
  }

  function premiere(cover){
    const title=cover.querySelector('h1'),first=cover.querySelector('.toc-item');
    const volume=Number(first.getAttribute('href')[1])+1;
    const prompts=['车向左开，刹车距离会是负数吗？','当时间间隔趋近于零，速度还剩下什么？','一根细线，怎样改变运动的自由度？','乘上一个虚数，平面为什么会旋转？','追着一束光飞行，你会看见什么？','如果电荷现在移动，远处何时知道？','三角形的内角和，能告诉我们空间的形状吗？','把一根弦分成无数段，运动方程会怎样改变？'];
    const hero=document.createElement('section');
    hero.className='premiere';
    hero.dataset.volume=String(volume);
    hero.innerHTML='<div class="cosmos"></div><canvas aria-hidden="true"></canvas><div class="opening"><div class="series"></div><div class="headline"></div><p></p><div class="launch"><a>开始互动导学 →</a><a>阅读第一节</a><a>章节目录 ↓</a></div></div><button type="button">暂停星轨</button>';
    hero.querySelector('.series').textContent=cover.querySelector('.series').textContent;
    hero.querySelector('.headline').append(title);
    hero.querySelector('p').textContent=prompts[volume-1];
    const links=hero.querySelectorAll('a');
    // Keep separate textbook and classroom links in the chapter catalogue.
    cover.querySelectorAll('.toc-item').forEach(item=>{
      const key=item.getAttribute('href').match(/^(L[0-7]-\d{2})\.html$/)?.[1];
      if(!key)return;
      item.dataset.film=String(volume-1);item.dataset.take=key.slice(-2);
    });
    const style=document.createElement('link');
    style.rel='stylesheet';style.href=SITE+'v4/cinema.css';document.head.append(style);
    const film=document.createElement('script');
    film.src=SITE+'v4/cinema.js';document.head.append(film);
    links[0].href=SITE+'index.html'+courseQuery+'#'+first.getAttribute('href').slice(0,-5)+'/'+cover.querySelector('.toc-ch').id;links[1].textContent='本卷导言 ↓';links[1].href='#intro';cover.id='intro';
    links[2].href='#'+cover.querySelector('.toc-ch').id;
    cover.before(hero);
    const canvas=hero.querySelector('canvas'),ctx=canvas.getContext('2d');
    const still=matchMedia('(prefers-reduced-motion: reduce)'),toggle=hero.querySelector('button');
    let paused=still.matches,visible=true,frame=0,t=0,last=0;
    const stars=Array.from({length:400},()=>[Math.random(),Math.random(),Math.random()]);
    function draw(now){
      frame=0;
      if(!visible)return;
      if(!paused&&last)t+=Math.min(50,now-last)*.001;
      last=now;
      const box=hero.getBoundingClientRect(),w=box.width,h=box.height,d=Math.min(devicePixelRatio,1.6);
      if(canvas.width!==Math.round(w*d)||canvas.height!==Math.round(h*d)){
        canvas.width=Math.round(w*d);canvas.height=Math.round(h*d);
      }
      const p=paused?0:Math.max(0,-box.top/h);
      hero.style.setProperty('--travel',p);
      ctx.setTransform(d,0,0,d,0,0);ctx.clearRect(0,0,w,h);
      ctx.fillStyle='#e4faff';
      for(const [x,y,z] of stars){
        ctx.globalAlpha=.48+.4*Math.sin(t*(1+z)+32*x);
        const r=.35+1.45*z*z;
        ctx.fillRect(((x+t*z*.002)%1)*w,((y+p*z*.2)%1)*h,r,r);
      }
      ctx.translate(w*(w<700?.63:.75),h*(w<700?.28:.48)+p*h*.1);
      ctx.rotate(-.42+.064*volume);
      ctx.globalCompositeOperation='lighter';
      for(let i=0;i<3;i++){
        const a=Math.min(w*.46,h*.64)*(1+i*.22),b=a*(.24+.03*volume);
        const phase=t*(.19+.075*i)+i*2.1+volume;
        ctx.strokeStyle=i===1?'#ffcb88':'#8eeaff';
        ctx.globalAlpha=.23;ctx.lineWidth=.8;ctx.beginPath();ctx.ellipse(0,0,a,b,0,0,Math.PI*2);ctx.stroke();
        for(let j=0;j<72;j++){
          const f=phase-j*.009,x=a*Math.cos(f),y=b*Math.sin(f);
          ctx.globalAlpha=(1-j/72)*.85;ctx.lineWidth=1.7;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(a*Math.cos(f+.01),b*Math.sin(f+.01));ctx.stroke();
          if(j===0){
            const light=ctx.createRadialGradient(x,y,0,x,y,24);
            light.addColorStop(0,'white');light.addColorStop(.15,'#afffff');light.addColorStop(1,'#4dbfff00');
            ctx.fillStyle=light;ctx.fillRect(x-24,y-24,48,48);
          }
        }
      }
      ctx.globalCompositeOperation='source-over';
      if(!paused)queue();
    }
    function queue(){if(visible&&!frame)frame=requestAnimationFrame(draw)}
    function motion(value){paused=value;toggle.textContent=paused?'播放星轨':'暂停星轨';queue()}
    toggle.onclick=()=>motion(!paused);
    still.addEventListener?.('change',()=>motion(still.matches));
    new IntersectionObserver(([item])=>{visible=item.isIntersecting;queue()}).observe(hero);
    window.addEventListener('resize',queue);
    const paperMode=()=>{if(root.dataset.mode==='light'){visible=false;motion(true)}else{visible=true;motion(still.matches)}};
    window.addEventListener('ld-themechange',paperMode);
    if(root.dataset.mode==='light')motion(true);else motion(paused);
    if(/^#ch\d+$/.test(location.hash))document.getElementById(location.hash.slice(1))?.scrollIntoView();
  }

  function mountMobileNav(bar,nav){
    if(!nav||bar.querySelector('.reader-menu')||!window.matchMedia)return;
    const media=matchMedia('(max-width:700px)');
    const marker=document.createComment('reader navigation');
    const menu=document.createElement('details');
    const title=document.createElement('summary');
    menu.className='reader-menu';
    title.textContent='目录与工具';
    menu.append(title);
    nav.before(marker);
    const move=()=>{
      menu.open=false;
      if(media.matches){marker.after(menu);menu.append(nav)}
      else{marker.after(nav);menu.remove()}
    };
    menu.addEventListener('keydown',e=>{
      if(e.key==='Escape'&&menu.open){e.preventDefault();menu.open=false;title.focus()}
    });
    menu.addEventListener('click',e=>{if(e.target.closest('a[href]'))menu.open=false});
    document.addEventListener('pointerdown',e=>{if(menu.open&&!menu.contains(e.target))menu.open=false});
    if(media.addEventListener)media.addEventListener('change',move);else media.addListener(move);
    move();
  }

  function mount() {
    if(window.parent!==window && location.search==='?iv=embed'){
      root.setAttribute('data-embedded','true');
      document.addEventListener('click',function(e){
        const a=e.target.closest('a[href]');
        if(a && !a.getAttribute('href').startsWith('#'))a.target='_top';
      },true);
      return;
    }
    const cover=document.querySelector('main.cover');
    if(cover && cover.querySelector('.toc-item') && cover.querySelector('.toc-ch'))premiere(cover);
    var head=document.querySelector('.lesson-head,.cover-grid');
    if(head && !document.querySelector('.iv-return')){
      var back=document.createElement('nav');
      back.className='iv-return';
      back.setAttribute('aria-label','返回互动学习');
      var id=location.pathname.match(/\/(L[0-7]-\d+)\.html$/);
      var entries=[['#books','← 八卷目录'],['#me','我的学习']];
      if(id && SHORT_COURSES.includes(id[1])){
        entries.unshift(['#'+id[1],'返回互动短课']);
      }
      entries.forEach(function(entry){
        var a=document.createElement('a');a.href=SITE+'index.html'+courseQuery+entry[0];a.textContent=entry[1];back.appendChild(a);
      });
      head.parentNode.insertBefore(back,head);
    }
    var bar = document.querySelector('.topbar');
    if (!bar) return;
    mountBack(bar);

    /* 全局入口：搜索 / 符号（由脚本注入，不改 178 页顶栏标记） */
    var nav = bar.querySelector('.topnav');
    if (nav && SITE && !nav.querySelector('[data-global-nav]')) {
      [['search.html', '搜索'], ['symbols.html', '符号']].forEach(function (it) {
        if(location.pathname.endsWith('/'+it[0])||nav.querySelector('a[href$="'+it[0]+'"]'))return;
        var a = document.createElement('a');
        a.href = SITE + it[0];
        a.textContent = it[1];
        a.setAttribute('data-global-nav', '');
        nav.appendChild(a);
      });
    }

    if(nav){
      const here=location.pathname.replace(/\/$/,'/index.html');
      nav.querySelectorAll('a[aria-current="page"]').forEach(a=>{
        const target=new URL(a.href,location.href);
        if(target.origin!==location.origin||target.hash||target.pathname.replace(/\/$/,'/index.html')!==here)
          a.removeAttribute('aria-current');
      });
    }
    mountMobileNav(bar,nav);
    if (bar.querySelector('.theme-toggle')) return;
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'tool theme-toggle';
    sync(btn);
    btn.addEventListener('click', function () {
      var night = root.getAttribute('data-mode') === 'night';
      if (night) root.setAttribute('data-mode','light');
      else root.setAttribute('data-mode', 'night');
      write(KEY_MODE, night ? 'light' : 'night');
      sync(btn);
      window.dispatchEvent(new CustomEvent('ld-themechange', {
        detail: { mode: night ? 'light' : 'night', palette: root.getAttribute('data-palette') || 'a' }
      }));
    });
    bar.appendChild(btn);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount);
  else mount();

  window.LabTheme = {
    trapDialogTab: function(panel,e) {
      const stops=[...panel.querySelectorAll('a[href],button,input,select,textarea,summary,[tabindex]')]
        .filter(el=>el.tabIndex>=0&&!el.disabled&&el.getClientRects().length&&getComputedStyle(el).visibility==='visible');
      if(!stops.length)return false;
      const at=stops.indexOf(document.activeElement);
      if(at<0||e.shiftKey&&at===0||!e.shiftKey&&at===stops.length-1){
        e.preventDefault();
        (e.shiftKey?stops.at(-1):stops[0]).focus();
        return true;
      }
      return false;
    },
    setMode: function (m) {
      if (m === 'night') root.setAttribute('data-mode', 'night');
      else root.setAttribute('data-mode','light');
      write(KEY_MODE, m === 'night' ? 'night' : 'light');
      var btn = document.querySelector('.theme-toggle');
      if (btn) sync(btn);
    },
    setPalette: function (p) {
      if (p !== 'a' && p !== 'b') return;
      root.setAttribute('data-palette', p);
      write(KEY_PAL, p);
    }
  };
})();

