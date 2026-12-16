const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {runs,exact}=require('../v4/math.js');
require('../v4/courses.js');
const read=f=>fs.readFileSync(f,'utf8');
test('每节短课的主公式都有完整 TeX，章节定位存在',()=>{
 for(const c of LandauCourses){
  assert.ok(exact[c.eq],c.key);
  assert.deepEqual(runs(c.eq),[{code:exact[c.eq],raw:c.eq,start:0}]);
  assert.ok(read(c.url+'/'+c.key+'.html').includes('id="'+c.anchor+'"'));
 }
});
test('所有课程表达式使用原文自带 KaTeX 严格编译，保留原词偏移',()=>{
 const katex=require('../sample/assets/katex.min.js');
 let n=0;
 function check(obj){
  if(typeof obj==='string')for(const {code,raw,start} of runs(obj)){
   assert.equal(obj.slice(start,start+raw.length),raw);
   assert.match(katex.renderToString(code,{strict:'error'}),/katex-mathml/);n++;
  }else if(obj&&typeof obj==='object')Object.values(obj).forEach(check);
 }
 check(LandauCourses);
 assert.ok(n>=300);
 assert.equal(runs('检验 f(z) = z̄。')[0].code,'f(z)=\\bar z');
 assert.equal(runs('在 uₓ=vᵧ 时。')[0].code,'u_x=v_y');
});
test('八卷开场的教材及短课入口同时存在，章目录可定位',()=>{
 for(let i=0;i<8;i++){
  const html=read((i?'vol'+(i+1):'sample')+'/index.html');
  assert.ok(html.includes('class="toc-item" href="L'+i+'-01.html"'));
  assert.ok(html.includes('class="toc-ch" id="ch1"'));
  assert.ok(LandauCourses.some(c=>c.key==='L'+i+'-01'));
 }
});
test('全书 178 节可以在课堂按第一段定位，八卷目录只用有效课号',()=>{
 const ids=new Set();
 for(let i=0;i<8;i++){
  const dir=i?'vol'+(i+1):'sample';
  const html=read(dir+'/index.html');
  for(const [,id] of html.matchAll(/class="toc-item" href="(L[0-7]-\d{2})\.html"/g)){
   assert.ok(read(dir+'/'+id+'.html').includes('<h2 id="s-'+id+'-01"'),id);
   ids.add(id);
  }
 }
 assert.equal(ids.size,178);
 const studio=read('v4/studio.js');
 assert.ok(studio.includes("a.href='#'+d.id"));
 assert.ok(studio.includes('original.href=d.path'));
});
test('首次打开原文立即对照，字体迟到、手动阅读和隐藏恢复',async()=>{
 const queue=[],events={},controls=['text','pair','guide'].map(read=>({dataset:{read},setAttribute(){}}));
 let offset=300,resolve;
 const win={scrollY:0,scrollTo({top}){this.scrollY=top}};
 const heading={isConnected:true,getBoundingClientRect:()=>({top:offset-win.scrollY})};
 const doc={getElementById:()=>heading,fonts:{ready:new Promise(r=>resolve=r)},addEventListener:(t,f)=>events[t]=f,
  documentElement:{clientWidth:360},elementFromPoint:()=>({closest:()=>heading})};
 const frame={contentDocument:doc,contentWindow:win,clientHeight:300,isConnected:true,setAttribute(){},removeAttribute(){}};
 const nodes={desk:{dataset:{},querySelectorAll:()=>controls,querySelector:()=>controls[2]},original:{replaceChildren(){},append(){}},fullText:{},pinText:{}};
 const context={window:{},document:{getElementById:k=>nodes[k],createElement:t=>t==='iframe'?frame:{remove(){},setAttribute(){}}},requestAnimationFrame:f=>queue.push(f)};
 require('node:vm').runInNewContext(read('v4/reading.js'),context);
 context.window.LandauReading({key:'L2-02',url:'vol3',anchor:'s-L2-02-03'});
 const flush=()=>{while(queue.length)queue.shift()()};
 controls[0].onclick();controls[1].onclick();frame.onload();flush();
 assert.equal(win.scrollY,284);
 offset=480;resolve();await Promise.resolve();flush();assert.equal(win.scrollY,464);
 win.scrollY=550;controls[2].onclick();offset=600;controls[1].onclick();flush();assert.equal(win.scrollY,670);
 nodes.pinText.onclick();events.wheel();win.scrollY=730;flush();assert.equal(win.scrollY,730);
});
test('独立阅读保留原生导航，加载中使用最后请求的本课锚点',()=>{
 const elements={},checks=[],scrolled=[];
 const cache={};
 const frame={clientHeight:250,isConnected:true,setAttribute(){},removeAttribute(){},
  contentWindow:{scrollY:0,scrollTo(x){scrolled.push(x.top)}}};
 frame.contentDocument={URL:'https://example.invalid/vol7/L6-02.html',
  getElementById:id=>id==='s-L6-02-02'?cache[id]??=( {isConnected:true,getBoundingClientRect:()=>({top:420})}):null,
  addEventListener(){}};
 elements.desk={dataset:{},querySelectorAll:()=>[],querySelector:()=>({})};
 elements.original={replaceChildren(){},append(){}};
 elements.fullText={id:'fullText',getAttribute(){return this.href}};
 elements.pinText={};
 const context={window:{},document:{getElementById:id=>elements[id],
  createElement:tag=>tag==='iframe'?frame:{remove(){},setAttribute(){}}},requestAnimationFrame(){}};
 require('node:vm').runInNewContext(read('v4/reading.js'),context);
 context.window.LandauReading({key:'L6-02',url:'vol7',anchor:'s-L6-02-01'});
 const nav=context.window.LandauReaderNavigate;
 assert.equal(nav('L6-03','s-L6-03-02'),false);
 assert.equal(nav('L6-02','s-L6-02-01'),true);assert.equal(nav('L6-02','s-L6-02-02'),true);
 frame.onload();assert.deepEqual(scrolled,[404]);
 assert.equal(elements.fullText.href,'vol7/L6-02.html#s-L6-02-02');
 elements.desk.onclick({target:{closest:sel=>sel==='a'?elements.fullText:null},preventDefault(){checks.push('blocked')}});
 assert.deepEqual(checks,[]);
});
