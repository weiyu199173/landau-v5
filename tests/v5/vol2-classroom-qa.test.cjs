'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const at=p=>path.resolve(__dirname,'../..',p);
require(at('v5/lesson-map.generated.js'));
require(at('v4/courses.js'));
require(at('v4/experiments.js'));
const ids=Array.from({length:28},(_,i)=>'L1-'+String(i+1).padStart(2,'0'));
const byId=Object.fromEntries(LandauCourses.map(c=>[c.key,c]));
const meaning=(s,n,k)=>a.ok(typeof s==='string'&&s.trim().length>=n,k);
function question(t,k){
 meaning(t.prompt,5,k);meaning(t.rationale,8,k);
 a.equal(t.choices.length,3,k);a.equal(new Set(t.choices.map(x=>x.trim())).size,3,k);
 a.ok(t.choices.every(x=>typeof x==='string'&&x.trim()),k);a.ok([0,1,2].includes(t.correct),k);
}
test('Vol 2 has 28 real lessons and preserves all 197 original subsection anchors',()=>{
 let count=0;
 for(const id of ids){
  const [file,,anchors]=LandauV5LessonMap[id],html=fs.readFileSync(at(file),'utf8');
  a.equal(file,'vol2/'+id+'.html');
  const doc=[...html.matchAll(new RegExp('id="(s-'+id+'-\\d{2})"','g'))].map(x=>x[1]);
  a.deepEqual(anchors.map(x=>x[0]),doc,id);count+=doc.length;a.ok(byId[id],id);
 }
 a.equal(count,197);
});
test('Vol 2 is a complete authored set, with real changed readings and unique subsection evidence',()=>{
 const entries=Array.from('abc').flatMap(x=>Object.entries(JSON.parse(fs.readFileSync(at('v5/classrooms/vol2-'+x+'.json'),'utf8'))));
 a.deepEqual(entries.map(x=>x[0]).sort(),ids);
 const seen=new Set();
 for(const [id,d] of entries){
  const c=byId[id],map=LandauV5LessonMap[id];
  meaning(d.question,5,id);meaning(d.why,8,id);
  meaning(d.model.prompt,5,id);meaning(d.model.interpret,8,id);
  a.ok(d.model.moves.length>=2,id);
  a.equal(new Set(d.model.moves.map(m=>m.value)).size,d.model.moves.length,id);
  const states=new Set();
  for(const m of d.model.moves){
   a.ok(Number.isInteger(m.value)&&m.value>=c.min&&m.value<=c.max,id+' value '+m.value);
   meaning(m.label,2,id);meaning(m.expect,5,id);
   const [svg,read]=LandauExperiments.render(c.model,m.value);
   meaning(read,2,id);a.doesNotMatch(svg+read,/NaN|Infinity/,id);states.add(JSON.stringify([svg,read]));
  }
  a.ok(states.size>=2,id);
  a.deepEqual(d.sections.map(s=>s.anchor),map[2].map(x=>x[0]),id+' subsection order');
  for(const s of d.sections){
   const signature=['goal','action','evidence'].map(k=>{meaning(s[k],5,s.anchor+' '+k);return s[k].trim()}).join('|');
   a.ok(!seen.has(signature),s.anchor);seen.add(signature);
   if(s.check)question(s.check,s.anchor);
  }
  question(d.transfer,id+' transfer');a.notEqual(d.transfer.prompt,d.question,id+' alternate transfer');
 }
 a.equal(seen.size,197);
});
require(at('v5/vol2-labs.js'));
test('Vol 2 all native integer model states render; hand-derived reference observations',()=>{
 const values=[
  [10,/N = 10.*第 11 项/],[20,/补入 2.*连续/],[1,/割线斜率 2\.01.*切线斜率 2/],[20,/青 5.*金 8.*合计 13/],
  [-10,/斜率 3.*二阶 -6/],[-10,/青线斜率 3.*金线斜率 -4/],[2,/近似 2\.5.*误差 2\.183e-1/],[30,/绝对误差 0\.023599/],
  [4,/部分和 0\.9375/],[10,/发散.*第 12 个部分和 12/],[10,/第 2 秒末 5 m/],[4,/右端点和 0\.4688/],
  [200,/新上限 4.*积分 -0\.7568/],[10,/边界 2\.7183.*扣除 1\.7183.*积分 1/],[50,/面积 0\.0833.*高度差 0\.25/],[4,/已积 0\.75.*尾部 0\.25/],
  [180,/坡度 -3.*最大值 5/],[10,/总变化率 3.*分项 1 \+ 2/],[10,/面积 9\.4248 m².*外半径 2 m/],[100,/折线功 1.*对角线功 0\.5/],
  [180,/通量 -6 m³\/s/],[10,/变化率 3.*内部 1.*边界 2/],[20,/一个时间单位后 0\.7358.*初值 2/],
  [40,/一个时间单位后 2\.7358.*平衡值 2/],[-20,/振幅 2\.2361.*四分之一周期位移 -2/],
  [96,/振幅 2\.5515.*固有角频率 1/],[90,/实部 0.*虚部 1.*模长 1/],[20,/方程残差 0.*初值偏差 0.*极限 0/]
 ];
 let states=0;
 for(const [i,k] of ids.entries()){
  const c=byId[k],[x,pattern]=values[i];
  for(let v=c.min;v<=c.max;v++){
   const s=LandauExperiments.render(c.model,v);
   a.ok(s[0]&&s[1],k);a.doesNotMatch(s.join(' '),/NaN|Infinity|undefined/,k);states++;
  }
  a.match(LandauExperiments.render(c.model,x)[1].replace(/−/g,'-').replace(/\s+/g,' '),pattern,k);
 }
 a.equal(states,2458);
});
test('Vol 2 supplemental models: directional limits, invariant view, six faces, distinct resonance peaks',()=>{
 const {slope,gradient,boxFlux,response}=LandauVol2Lab;
 a.equal(slope(.1),2.1);a.equal(slope(-.1),1.9);a.equal(slope(0),null);
 a.equal(slope(-.001,true),-1);a.equal(slope(.001,true),1);
 a.ok(Math.abs(gradient(53.13010235415598)-5)<1e-12);
 a.deepEqual(boxFlux(2),[0,8,0,8,0,8]);
 a.equal(response(1,0).amp,null);
 for(const g of [.2,.5,.8]){
  const best=Math.sqrt(Math.max(0,1-2*g*g));
  for(let i=0;i<=200;i++){
   const w=i/100;
   a.ok(response(w,g).amp<=response(best,g).amp+1e-10);
   a.ok(response(w,g).speed<=response(1,g).speed+1e-10);
  }
 }
});
