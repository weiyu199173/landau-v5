'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const read=p=>fs.readFileSync(path.resolve(__dirname,'..',p),'utf8');
require('../v4/courses.js');
require('../v4/experiments.js');
const courses=globalThis.LandauCourses;
const render=globalThis.LandauExperiments.render;
test('八卷场景独立、无远程引用，178 节与八个目录都接入主题',()=>{
 const graphics=new Set();
 let count=0,missing=0;
 for(let n=1;n<=8;n++){
  const dir=n===1?'sample':'vol'+n;
  const css=read(dir+'/assets/base.css');
  assert.ok(css.startsWith('@import url("../../assets/reader-space.css")'));
  assert.ok(css.includes('scenes/'+n+'.svg'));
  const svg=read('v4/scenes/'+n+'.svg');graphics.add(svg);
  assert.doesNotMatch(svg,/NaN|Infinity|<script|<image|href=|undefined/);
  assert.match(svg,/viewBox="0 0 1200 480"/);
  assert.ok(svg.length<90000);
  const index=read(dir+'/index.html');
  for(const fragment of ['assets/base.css','assets/symbols.js','class="cover-grid"'])assert.ok(index.includes(fragment),dir+fragment);
  for(const file of fs.readdirSync(path.resolve(__dirname,'..',dir)).filter(f=>/^L\d-\d+\.html$/.test(f))){
   const source=read(dir+'/'+file);
   for(const fragment of ['assets/base.css','assets/glossary.js','class="lesson-head"'])assert.ok(source.includes(fragment),file+fragment);
   count++;
   if(!source.includes('assets/paper.js'))missing++;
  }
 }
 assert.equal(graphics.size,8);assert.equal(count,178);assert.equal(missing,40);
});
test('逆时针相位弧在 0 和整圈取不同路径，361 个落点保持单位模',()=>{
 for(let i=0;i<=360;i++){
  const [svg,label]=render('rotate',i);
  const a=i*Math.PI/180;
  const pair=label.match(/\(([^,]+), ([^)]+)\)/);
  assert.ok(Math.abs(+pair[1]-Math.cos(a))<.00051&&Math.abs(+pair[2]-Math.sin(a))<.00051);
  if(i===0)assert.doesNotMatch(svg,/data-phase/);
  else if(i===360)assert.match(svg,/<circle data-phase="360"/);
  else assert.ok(svg.includes('data-phase="'+i+'" d="M396 125 A96 96 0 '+(i>180?1:0)+' 0 '));
 }
});
test('深色主题样本色值对比度及关键控件边界达到阈值',()=>{
 const css=read('v4/space.css');
 function lum(hex){
  return hex.match(/../g).map(h=>parseInt(h,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((t,v,i)=>t+v*[.2126,.7152,.0722][i],0);
 }
 for(const [fg,bg,min] of [['dce5ef','101a2b',4.5],['71e4d0','101a2b',4.5],['647f99','101a2b',3],['ffe1a4','081222',4.5],['fff0c6','192c46',4.5],['ffedbf','483716',4.5]]){
  assert.ok(css.includes('#'+fg)&&css.includes('#'+bg));
  assert.ok((lum(fg)+.05)/(lum(bg)+.05)>=min,fg+'/'+bg);
 }
});
function reader(url,mode,disabled=false){
 const storage=new Map([['landau.v5.reader.mode',mode]]);
 const node=()=>({attrs:{},children:[],setAttribute(k,v){this.attrs[k]=v},getAttribute(k){return this.attrs[k]},addEventListener(k,f){this[k]=f},appendChild(c){this.children.push(c)},querySelector(){return null}});
 const root=node(),bar=node(),head={parentNode:{insertBefore(n){this.nav=n}}};
 const ctx={window:{dispatchEvent(){}},URL,location:new URL(url),CustomEvent:class {},localStorage:{
  getItem(k){if(disabled)throw Error('disabled');return storage.get(k)},
  setItem(k,v){if(disabled)throw Error('disabled');storage.set(k,v)}
 },document:{documentElement:root,currentScript:{src:new URL('../assets/paper.js?v=1',url).href},readyState:'complete',
  createElement:node,querySelector(k){return k==='.topbar'?bar:k==='.lesson-head,.cover-grid'?head:null}}};
 vm.runInNewContext(read('assets/paper.js'),ctx);
 return {root,storage,button:bar.children[0],links:head.parentNode.nav.children.map(a=>a.href)};
}
test('原文主题在无偏好、已选日读与禁用存储时均可切换',()=>{
 for(const [mode,disabled,want] of [[null,false,'night'],['light',false,'light'],['night',false,'night'],['light',true,'night']]){
  const {root,button,storage}=reader('https://example.org/landau-v4/vol4/L3-01.html',mode,disabled);
  assert.equal(root.attrs['data-mode'],want);button.click();
  assert.notEqual(root.attrs['data-mode'],want);
  if(!disabled)assert.equal(storage.get('landau.v5.reader.mode'),root.attrs['data-mode']);
 }
});
test('每一节试样原文可回到同一短课，其他原文没有虚构入口',()=>{
 const root='https://example.org/landau-v4/';
 for(const c of courses){
  const {links}=reader(root+c.url+'/'+c.key+'.html');
  assert.deepEqual(links,[c.key,'books','me'].map(k=>root+'index.html#'+k));
 }
 assert.deepEqual(reader(root+'vol7/L6-99.html').links,['books','me'].map(k=>root+'index.html#'+k));
});
test('全量短课概念卡内容完整、原文定位与延伸课号有效',()=>{
 const sandbox={window:{}};
 vm.runInNewContext(read('v4/catalog.js'),sandbox);
 const rows=sandbox.window.landauIndex;
 const titles=new Set();
 for(const c of courses){
  const raw=JSON.parse(read('v4/lessons/'+c.key+'.json'));
  assert.deepEqual(raw,c);
  for(const k of ['english','example','symbols','condition','pitfall','related']){
   assert.ok(c.guide?.[k]?.trim(),c.key+' '+k);
   assert.doesNotMatch(c.guide[k],/[<>]/);
  }
  titles.add(c.guide.english);
  const other=rows.find(r=>r[0]===c.guide.related);
  assert.ok(other&&other[0]!==c.key);
  assert.ok(read(other[4]).includes('class="lesson"'));
  assert.equal(read(c.url+'/'+c.key+'.html').split('id="'+c.anchor+'"').length,2);
 }
 assert.equal(titles.size,courses.length);
});
test('新入口落在自由度、速度合成和球面角盈的对应章节',()=>{
 for(const [key,term] of [['L2-01','fig-dof'],['L6-01','fig-excess'],['L4-01','速度合成']]){
  const c=courses.find(c=>c.key===key);
  const segment=read(c.url+'/'+key+'.html').split('id="'+c.anchor+'"')[1].split('<h2')[0];
  assert.ok(segment.includes(term),key+' '+term);
 }
});
test('第四卷卡片与真实原文、一键返回交叉核对',()=>{
 const sandbox={window:{}};
 for(const file of ['assets/symbols-data.js','data/formulas/vol04/L3-01.js'])vm.runInNewContext(read(file),sandbox);
 const doc=read('vol4/L3-01.html'),data=sandbox.window;
 assert.equal(data.LANDAU_FORMULA_CARDS.length,8);
 for(const c of data.LANDAU_FORMULA_CARDS)assert.ok(doc.includes('id="'+c.eq_id+'"'));
 assert.ok(data.SYMBOLS_DATA.some(d=>d.vol===4&&d.key==='i'));
 assert.ok(doc.includes('data-sym="i"'));
 const terms=[...doc.matchAll(/<span class="term"[^>]*data-term="([^"]+)"/g)];
 assert.ok(terms.length>0);
 for(const [,key] of terms)assert.ok(doc.includes('class="gloss-item" data-term="'+key+'"'),key);
});
test('部署前脚本语法及页面内联测试脚本检查',()=>{
 for(const f of ['studio','learning','center','courses','experiments'])new vm.Script(read('v4/'+f+'.js'));
 for(const f of ['symbols','paper','glossary','formula-card'])new vm.Script(read('assets/'+f+'.js'));
 const testPage=read('tests/viewport.html');
 const inline=testPage.match(/<script>\n([\s\S]+?)<\/script>/i);
 assert.ok(inline);
 new vm.Script(inline[1]);
});
test('八卷原文旧图的显式色板有屏幕夜读映射',()=>{
 const colors=new Set();
 for(let n=1;n<=8;n++){
  const dir=n===1?'sample':'vol'+n;
  for(const file of fs.readdirSync(path.resolve(__dirname,'..',dir)).filter(f=>/^(?:index|L\d-\d+)\.html$/.test(f))){
   for(const [,hex] of read(dir+'/'+file).matchAll(/['"](#[\da-f]{6})['"]/gi))colors.add(hex);
  }
 }
 const css=read('assets/reader-space.css');
 for(const color of colors)for(const attr of ['stroke','fill']){
  assert.ok(css.includes('['+attr+'="'+color+'"]'),attr+' '+color);
 }
});
