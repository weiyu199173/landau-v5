const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const test=require('node:test'),path=require('node:path');
// Strictly a DOM stub. Layout, native keyboard events and scrolling need tests/viewport.html.
test('模拟交互 · 八卷切换、全量课答题、专注、星图、续学及首页顺序',()=>{
const els={},calls={},disk=new Map();
class Node {
 constructor(){this.value='';this.children=[];this.attrs={};this.dataset={};this.handlers={};this.state=new Set();this.classList={add:k=>this.state.add(k),remove:k=>this.state.delete(k),toggle:(k,v)=>{if(v??!this.state.has(k))this.state.add(k);else this.state.delete(k)}}}
 add(n){this.append(n)}
 append(...kids){this.children.push(...kids)}
 replaceChildren(...kids){this.children=kids}
 getContext(){return null}
 setAttribute(k,v){this.attrs[k]=String(v)}
 getAttribute(k){return this.attrs[k]}
 addEventListener(k,f){this.handlers[k]=f}
 dispatchEvent(e){this.handlers[e.type]?.(e);this['on'+e.type]?.(e)}
 focus(){this.onfocus?.()}
 click(){this.onclick?.()}
 scrollIntoView(){}
 getBoundingClientRect(){return {top:1}}
 querySelectorAll(k){return k==='button'?this.children:[]}
 querySelector(k){if(k==='select')return {options:[{}]};return null}
 get innerHTML(){return this.html}
 set innerHTML(html){
 this.html=html;this.children=[];
 for(const m of html.matchAll(/<([a-z0-9]+)\b([^>]*)>/gi)){
 const [,tag,attr]=m,id=attr.match(/\bid="([^"]+)"/)?.[1];
 if(id){const n=els[id]=new Node();n.value=attr.match(/value="([^"]+)"/)?.[1]||'';n.hidden=attr.includes('hidden');}
 if(tag==='button')this.children.push(new Node());
 }
 }}
const document=new Node();document.body=new Node();document.body.innerHTML=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
document.createDocumentFragment=document.createElement=()=>new Node();
document.getElementById=k=>els[k]||null;
const ctx={document,console,matchMedia:()=>new Node(),cancelAnimationFrame(){},performance,clearTimeout,setTimeout,scrollTo(){},location:{hash:'#books'},Option:Node,Event,
 addEventListener(k,fn){calls[k]=fn},localStorage:{getItem:k=>disk.get(k)??null,setItem:(k,v)=>disk.set(k,v)}};
ctx.window=ctx;
document.currentScript={src:'https://example.org/v4/studio.js?v=545'};
vm.createContext(ctx);
for(const f of ['catalog','learning','center','courses','experiments','studio']){
 vm.runInContext(fs.readFileSync(path.join(__dirname,'..','v4',f+'.js'),'utf8'),ctx,{filename:f+'.js'});
}
function visit(hash){ctx.location.hash=hash;calls.hashchange()}
function enter(section,hash){
 const a={getAttribute:()=>hash,closest:k=>k===section};
 document.handlers.click({target:{closest:()=>a}});visit(hash);
}
visit('#L3-01');assert.equal(els.courseBack.href,'#lessons');
visit('#me');enter('#me','#L3-01');
assert.equal(els.courseBack.href,'#me');
enter('#left','#L3-02');assert.equal(els.courseBack.href,'#me');
els.courseBack.onclick();visit(els.courseBack.href);assert.equal(els.me.hidden,false);
visit('#books');
els.query.value='复数';els.volume.value='3';els.query.oninput();
enter('#results','#L3-01');
assert.equal(els.courseBack.href,'#finder');
els.query.value='';els.volume.value='';
els.courseBack.onclick();visit(els.courseBack.href);
assert.equal(els.query.value,'复数');assert.equal(els.volume.value,'3');
els.clear.onclick();visit('#lessons');
enter('#lessons','#L0-01');assert.equal(els.courseBack.href,'#lessons');visit('#books');
assert.deepEqual([...els.cards.innerHTML.matchAll(/href="#(L.-..)"/g)].map(m=>m[1]),['L0-01','L1-03','L4-01']);
assert.equal(els.atlas.children.length,8);
for(let i=0;i<8;i++){
 els.atlas.children[i].focus();
 assert.ok(els.atlasView.innerHTML.includes('scenes/'+(i+1)+'.svg'));
 els.filterBook.onclick();
 assert.equal(els.volume.value,String(i));assert.ok(!els.matches.textContent.includes('没有'));
}
// Use the actual chapter links, including the chapter suffix, independently of the course list.
const volume=fs.readFileSync(path.join(__dirname,'../vol5/index.html'),'utf8');
const paper=fs.readFileSync(path.join(__dirname,'../assets/paper.js'),'utf8');
const ids=JSON.parse(paper.match(/var SHORT_COURSES = (.*);/)[1]);
const keys=[...volume.split('id="ch3"')[1].matchAll(/class="toc-item" href="(L4-\d+)[.]html"/g)].map(m=>m[1]);
assert.deepEqual(keys,Array.from({length:10},(_,i)=>'L4-'+(14+i)));
assert.match(volume,/data-reader-theme="1" src="..\/assets\/paper[.]js[?]courses=[a-f0-9]{12}"/);
for(const key of keys){
 assert.ok(ids.includes(key),key+' must show an experiment');
 visit('#'+key+'/ch3');
 assert.equal(els.desk.state.has('outlineMode'),false,key);
 assert.ok(els.paper.innerHTML.includes(ctx.LandauCourses.find(c=>c.key===key).q));
 assert.equal(els.courseBack.href,'vol5/index.html?v=545#ch3');
}
const sixth=fs.readFileSync(path.join(__dirname,'../vol6/index.html'),'utf8');
assert.equal(sixth.match(/paper[.]js[?]courses=([a-f0-9]+)/)[1],volume.match(/paper[.]js[?]courses=([a-f0-9]+)/)[1]);
let chapter;
for(const [,ch,key] of sixth.matchAll(/id="(ch[0-9]+)"|class="toc-item" href="(L5-\d+)[.]html"/g)){
 if(ch){chapter=ch;continue}
 const item=ctx.LandauCourses.find(c=>c.key===key);
 assert.equal(ids.includes(key),!!item,key);
 if(!item)continue;
 visit('#'+key+'/'+chapter);
 assert.ok(els.paper.innerHTML.includes(item.q),key);
 assert.equal(els.courseBack.href,'vol6/index.html?v=545#'+chapter);
}
{
const sixth=fs.readFileSync(path.join(__dirname,'../vol7/index.html'),'utf8');
assert.equal(sixth.match(/paper[.]js[?]courses=([a-f0-9]+)/)[1],volume.match(/paper[.]js[?]courses=([a-f0-9]+)/)[1]);
let chapter;
for(const [,ch,key] of sixth.matchAll(/id="(ch[0-9]+)"|class="toc-item" href="(L6-\d+)[.]html"/g)){
 if(ch){chapter=ch;continue}
 const item=ctx.LandauCourses.find(c=>c.key===key);
 assert.equal(ids.includes(key),!!item,key);
 if(!item)continue;
 visit('#'+key+'/'+chapter);
 assert.ok(els.paper.innerHTML.includes(item.q),key);
 assert.equal(els.courseBack.href,'vol7/index.html?v=545#'+chapter);
}
}
{
const sixth=fs.readFileSync(path.join(__dirname,'../vol8/index.html'),'utf8');
assert.equal(sixth.match(/paper[.]js[?]courses=([a-f0-9]+)/)[1],volume.match(/paper[.]js[?]courses=([a-f0-9]+)/)[1]);
let chapter;
for(const [,ch,key] of sixth.matchAll(/id="(ch[0-9]+)"|class="toc-item" href="(L7-\d+)[.]html"/g)){
 if(ch){chapter=ch;continue}
 const item=ctx.LandauCourses.find(c=>c.key===key);
 assert.equal(ids.includes(key),!!item,key);
 if(!item)continue;
 visit('#'+key+'/'+chapter);
 assert.ok(els.paper.innerHTML.includes(item.q),key);
 assert.equal(els.courseBack.href,'vol8/index.html?v=545#'+chapter);
}
}
for(const c of ctx.LandauCourses){
 visit('#'+c.key);
 assert.ok(els.paper.innerHTML.includes(c.q));
 for(const field of ['condition','pitfall','symbols','english','example'])assert.ok(els.right.innerHTML.includes(c.guide[field]));
 const ordered=[...ctx.LandauCourses].map(x=>x.key).sort();
 const i=ordered.indexOf(c.key);
 if(i>0)assert.ok(els.paper.innerHTML.includes('href="#'+ordered[i-1]+'">← 上节'));
 if(i+1<ordered.length)assert.ok(els.paper.innerHTML.includes('href="#'+ordered[i+1]+'">下节'));
 assert.ok(els.paper.innerHTML.includes('scenes/'+(1+Number(c.key[1]))+'.svg'));
 assert.ok(els.paper.innerHTML.includes('data-film="'+c.key[1]+'" data-take="'+c.key.slice(-2)+'"'));
 assert.equal(els.compareReadout.hidden,true);
 els.exactValue.valueAsNumber=c.min/c.scale;els.exactValue.onchange();
 assert.equal(+els.slider.value,c.min);assert.ok(els.stepLess.disabled);
 els.holdValue.click();const fixed=els.compareReadout.textContent;
 els.stepMore.click();assert.equal(+els.slider.value,c.min+1);
 assert.equal(els.compareReadout.textContent,fixed);
 for(const raw of [NaN,(c.min+.5)/c.scale,(c.max+1)/c.scale]){
  els.exactValue.valueAsNumber=raw;els.exactValue.onchange();
  assert.equal(+els.slider.value,c.min+1);
  assert.ok(els.labNotice.textContent);
 }
 els.reset.click();assert.equal(+els.slider.value,c.init);
 els.slider.oninput({target:{value:c.max}});
 assert.ok(els.stepMore.disabled);
 assert.equal(+els.exactValue.value,c.max/c.scale);
 els.clearValue.click();assert.ok(els.compareReadout.hidden);
 assert.equal(+els.slider.value,c.max);
 els.focusMode.onclick();assert.ok(els.desk.state.has('focusReading'));els.focusMode.onclick();
 els.post.children[(c.right+1)%3].onclick();assert.ok(els.finish.hidden);
 els.post.children[c.right].onclick();assert.equal(els.finish.hidden,false);
 visit('#me');
 const map=els.meBody.children.find(x=>String(x.className).split(/\s+/).includes('journey'));
 assert.ok(map.innerHTML.includes('aria-current="step" aria-label="'+c.key));
 visit('#'+c.key);
 assert.equal(+els.slider.value,c.max);assert.equal(els.finish.hidden,false);
}
});

test('原文顶部返回 · 直达、跨卷、从搜索和课堂进入、禁用存储',()=>{
 const site='https://example.org/landau-v4/';
 function open(rel,entry,disabled=false){
  const disk=new Map([['landau.v5.reader.entry',JSON.stringify(entry)]]);
  const node=()=>({children:[],attrs:{},setAttribute(k,v){this.attrs[k]=v},getAttribute(k){return this.attrs[k]},addEventListener(k,f){this[k]=f},insertBefore(c){this.children.unshift(c)},appendChild(c){this.children.push(c)},querySelector(){return null}});
  const root=node(),bar=node(),document={documentElement:root,currentScript:{src:site+'assets/paper.js'},readyState:'complete',getElementById(){return null},createElement:node,querySelector(k){return k==='.topbar'?bar:null},addEventListener(k,f){this[k]=f}};
  const ctx={window:{},URL,document,location:new URL(site+rel),sessionStorage:{
   getItem(k){if(disabled)throw Error('disabled');return disk.get(k)},setItem(k,v){disk.set(k,v)},removeItem(k){disk.delete(k)}
  }};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../assets/paper.js'),'utf8'),ctx);
  const link=bar.children[0];assert.equal(link.className,'iv-back');
  return {link,disk,document};
 }
 const rel='vol4/L3-01.html',entry={path:'/landau-v4/'+rel,hash:'#L3-01',source:{hash:'#me/notes'}};
 const {link,disk}=open(rel,entry);
 assert.equal(link.href,site+'index.html#L3-01');link.click();
 assert.deepEqual(JSON.parse(disk.get('landau.v5.reader.return')),entry);
 assert.equal(open(rel,{...entry,hash:'#finder'}).link.href,site+'index.html#finder');
 assert.equal(open(rel,{...entry,reader:'search.html'}).link.href,site+'search.html');
 assert.equal(open(rel,{...entry,reader:'vol4/index.html'}).link.href,site+'vol4/index.html');
 assert.equal(open(rel,{...entry,reader:'https://other.invalid/',hash:'//other.invalid/'}).link.href,site+'index.html#L3-01');
 assert.equal(open('vol2/L1-14.html',entry,true).link.href,site+'index.html#L1-14');
 assert.equal(open('vol7/L6-02.html',entry,true).link.href,site+'index.html#L6-02');
 assert.equal(open('vol4/index.html',null,true).link.href,site+'index.html#books');
});
