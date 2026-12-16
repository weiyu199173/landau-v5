/* Inclusive, local-only homepage wave stage. Keeps the public state separate from learning data. */
(function(root){
'use strict';
const MODEL='wave-overlap', COURSE='L0-15', VERSION=1, TAU=2*Math.PI;
const valid=(phase,ratio)=>Number.isInteger(phase)&&phase>=0&&phase<=360&&Number.isInteger(ratio)&&ratio>=0&&ratio<=100;
function decode(hash,kind){
 const pattern=kind==='course'?/^#L0-15\/wave-v1-(\d{1,3})-(\d{1,3})$/:/^#waves\/v1-(\d{1,3})-(\d{1,3})$/;
 const m=String(hash).match(pattern);
 return m&&valid(+m[1],+m[2])?{phase:+m[1],ratio:+m[2]}:null;
}
function encode(state,kind){
 const {phase,ratio}=state;
 if(!valid(phase,ratio))throw new RangeError('Wave state out of bounds');
 return (kind==='course'?'#'+COURSE+'/wave-v':'#waves/v')+VERSION+'-'+phase+'-'+ratio;
}
function amplitude(phase,ratio){
 const r=ratio/100,p=phase*Math.PI/180;
 return Math.hypot(1+r*Math.cos(p),r*Math.sin(p));
}
function draw(svg,state,t=0){
 const rad=state.phase*Math.PI/180,r=state.ratio/100;
 const points=[[],[],[]];
 for(let i=0;i<=112;i++){
  const x=900*i/112,angle=3.1*TAU*i/112-t;
  const a=Math.sin(angle),b=r*Math.sin(angle+rad);
  [a,b,a+b].forEach((y,j)=>points[j].push((i?'L':'M')+x.toFixed(1)+' '+(93-35*y).toFixed(2)));
 }
 svg.querySelectorAll('[data-wave]').forEach((p,j)=>p.setAttribute('d',points[j].join(' ')));
}
const read=(state)=>amplitude(state.phase,state.ratio).toFixed(2)+' A';
function result(state){
 if(state.ratio===100&&state.phase===180)return '完全相消：每个波峰都与同样深的波谷重合。';
 if(state.phase===180)return '方向相反，但振幅不等；合成后仍有 '+read(state)+'。';
 if(state.phase%360===0)return '同相：相加后的振幅是 '+read(state)+'。';
 return '合成振幅是 '+read(state)+'；试着把相位差调到 180°。';
}
function docMenu(){return document.querySelector('.v5Nav')}
function mount(){
 const id=s=>document.getElementById(s),stage=id('waveStage');
 if(!stage)return;
 const svg=id('wave'),phase=id('phase'),amp=id('secondAmplitude'),link=id('waveEnter'),origin=link.getAttribute('href');
 const initial={phase:90,ratio:100};
 const presets=Array.from(stage.querySelectorAll('[data-p]')),half=id('halfWave'),waveAnnouncement=id('waveResultAnnouncement');
 let state={...initial},t=0,playing=false,visible=true,frame=0,stamp=0;
 const motion=root.matchMedia('(prefers-reduced-motion: reduce)');
 const motionButton=id('motion'),report=id('why'),shareValue=id('waveShareValue'),shareStatus=id('waveShareStatus');
 const disclose=id('waveSharePanel');
 const anchor=document.getElementById('waveComparison')||document.getElementById('waves');
 function carry(){
  link.href=root.LandauCourseRuntimeReady?encode(state,'course'):origin;
 }
 function render(announce=true){
  draw(svg,state,t);
  id('angle').textContent=state.phase+'°';
  id('ratio').textContent=(state.ratio/100).toFixed(2)+' A';
  id('amp').textContent=read(state);
  phase.setAttribute('aria-valuetext',state.phase+' 度');
  amp.setAttribute('aria-valuetext',state.ratio+'% 的第一列波振幅');
  carry();
  const message=result(state);
  if(report.textContent!==message)report.textContent=message;
  presets.forEach(button=>button.setAttribute('aria-pressed',String(state.phase===+button.dataset.p)));
  half.setAttribute('aria-pressed',String(state.ratio===50));
  if(announce&&waveAnnouncement)waveAnnouncement.textContent=message;
  if(disclose.open)updateShare();
 }
 function updateShare(){
  const url=new URL(root.location.href);
  url.search='';
  url.hash=encode(state,'share');
  shareValue.value=url.href;
 }
 function runnable(){return playing&&visible&&!document.hidden&&!motion.matches}
 function tick(now){
  frame=0;
  if(!runnable()){stamp=0;return}
  if(stamp)t+=(Math.min(48,now-stamp)/1000)*2.2;
  stamp=now;draw(svg,state,t);frame=root.requestAnimationFrame(tick);
 }
 function schedule(){
  if(frame){root.cancelAnimationFrame(frame);frame=0}
  stamp=0;
  if(runnable())frame=root.requestAnimationFrame(tick);
  motionButton.setAttribute('aria-pressed',String(playing&&!motion.matches));
  motionButton.textContent=motion.matches?'低动态模式':playing?'暂停':'播放波形';
  motionButton.disabled=motion.matches;
 }
 function set(next){
  state=next;phase.value=next.phase;amp.value=next.ratio;render();
 }
 function restore(){
  const code=root.location.hash,parsed=decode(code,'share');
  if(parsed){
   set(parsed);id('waveReplayNotice').textContent='已复现分享中的相位与振幅；不会改写学习记录。';
   root.requestAnimationFrame(()=>{if(root.location.hash===code)anchor.scrollIntoView({block:'start'})});
  }else if(code.startsWith('#waves/')){
   id('waveReplayNotice').textContent='无法读取这个实验状态，已使用默认值。';set({...initial});
  }else id('waveReplayNotice').textContent='';
 }
 phase.disabled=amp.disabled=false;
 stage.querySelectorAll('button[disabled]').forEach(b=>{b.disabled=false});
 id('waveShare').hidden=false;
 phase.addEventListener('input',()=>{state.phase=+phase.value;render(false)});
 amp.addEventListener('input',()=>{state.ratio=+amp.value;render(false)});
 [phase,amp].forEach(el=>el.addEventListener('change',()=>render()));
 presets.forEach(b=>b.addEventListener('click',()=>set({...state,phase:+b.dataset.p})));
 id('halfWave').addEventListener('click',()=>set({...state,ratio:50}));
 id('resetWave').addEventListener('click',()=>{t=0;playing=false;schedule();set({...initial});
  if(root.location.hash.startsWith('#waves/'))root.history.replaceState(root.history.state,'','#waves');
  id('waveReplayNotice').textContent='';
 });
 motionButton.addEventListener('click',()=>{playing=!playing;schedule()});
 id('stepWave').addEventListener('click',()=>{playing=false;schedule();t+=Math.PI/8;draw(svg,state,t)});
 disclose.addEventListener('toggle',()=>{if(disclose.open)updateShare()});
 id('waveCopy').addEventListener('click',async()=>{
  updateShare();
  try{await navigator.clipboard.writeText(shareValue.value);shareStatus.textContent='实验链接已复制。'}
  catch{shareValue.focus();shareValue.select();shareStatus.textContent='请复制已选中的链接。'}
 });
 const menu=docMenu();
 if(menu)menu.addEventListener('click',event=>{
  if(event.target.closest('a[href]')&&menu.open){menu.open=false;menu.querySelector('summary')?.focus({preventScroll:true})}
 });
 root.addEventListener('hashchange',restore);
 root.addEventListener('landau-course-ready',carry);
 if('IntersectionObserver' in root)new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;schedule()}).observe(stage);
 document.addEventListener('visibilitychange',schedule);
 motion.addEventListener('change',()=>{if(motion.matches)playing=false;schedule()});
 schedule();render();restore();
}
function mountContinuation(key,part,applyPhase){
 // Read the preview state into an isolated learning aid; never write it into the saved lesson.
 const raw='#'+key+'/'+part,state=decode(raw,'course'),doc=root.document;
 if(key!==COURSE||!part?.startsWith('wave-')||!doc)return false;
 const paper=doc.getElementById('paper'),section=doc.createElement('div');
 section.className='waveBridge';section.setAttribute('role','region');section.setAttribute('aria-label','从首页带来的实验状态');
 const h=doc.createElement('h3'),text=doc.createElement('p'),line=doc.createElement('p'),a=doc.createElement('a');
 h.textContent=state?'用同一组参数继续思考':'这个预告状态暂时不可用';
 text.textContent=state?'你带来的条件：相位差 '+state.phase+'°，第二列振幅是第一列的 '+state.ratio+'%。在预告的单位里，合成振幅为 '+read(state)+'。':'可能来自旧版或参数越界。你仍可照常阅读教材和完成导学。';
 line.textContent='下方导学改用 3 格和 4 格两支相量。先用相同的相位差作对照，再比较等幅和不等幅时能否完全抵消。这个预告状态不会覆盖原来的学习记录。';
 a.href=state?encode(state,'share'):'#waves';a.textContent='复现预告的两个参数 ↗';
 section.append(h,text);
 if(state){
  const ns='http://www.w3.org/2000/svg',svg=doc.createElementNS(ns,'svg');
  svg.setAttribute('viewBox','0 0 900 186');svg.setAttribute('class','v5BridgePlot');
  svg.setAttribute('aria-hidden','true');
  for(const [i,className] of ['v5First','v5Second','v5Sum'].entries()){
   const path=doc.createElementNS(ns,'path');path.setAttribute('data-wave',String(i));path.setAttribute('class',className);svg.append(path);
  }
  draw(svg,state);section.append(svg);
 }
 section.append(line,a);
 if(state&&typeof applyPhase==='function'){
  const b=doc.createElement('button'),p=Math.min(state.phase,360-state.phase);
  b.type='button';b.textContent='将等效相位 '+p+'° 用于下方导学';b.onclick=()=>{applyPhase(p);b.textContent='已将 '+p+'° 用于下方导学';};
  section.append(b);
 }
 paper.firstElementChild?.prepend(section);
 return !!state;
}
root.LandauExperience=Object.freeze({MODEL,COURSE,VERSION,encode,decode,amplitude,draw,mountContinuation});
if(root.document)mount();
})(globalThis);
