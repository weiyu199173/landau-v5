'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const at=p=>path.resolve(__dirname,'../..',p);
require(at('v5/lesson-map.generated.js'));
require(at('v4/courses.js'));
require(at('v4/experiments.js'));
const ids=Array.from({length:30},(_,i)=>'L0-'+String(i+1).padStart(2,'0'));
const byId=Object.fromEntries(LandauCourses.map(c=>[c.key,c]));
const meaning=(s,n,k)=>a.ok(typeof s==='string'&&s.trim().length>=n,k);
function question(t,k){
 meaning(t.prompt,5,k);meaning(t.rationale,8,k);
 a.equal(t.choices.length,3,k);a.equal(new Set(t.choices.map(x=>x.trim())).size,3,k);
 a.ok(t.choices.every(x=>typeof x==='string'&&x.trim()),k);a.ok([0,1,2].includes(t.correct),k);
}
test('Vol 1 has 30 real lessons and preserves all 199 original subsection anchors',()=>{
 let count=0;
 for(const id of ids){
  const [file,,anchors]=LandauV5LessonMap[id],html=fs.readFileSync(at(file),'utf8');
  a.equal(file,'sample/'+id+'.html');
  const doc=[...html.matchAll(new RegExp('id="(s-'+id+'-\\d{2})"','g'))].map(x=>x[1]);
  a.deepEqual(anchors.map(x=>x[0]),doc,id);count+=doc.length;a.ok(byId[id],id);
 }
 a.equal(count,199);
});
test('Vol 1 is a complete authored set, with real changed readings and unique subsection evidence',()=>{
 const entries=Array.from('abc').flatMap(x=>Object.entries(JSON.parse(fs.readFileSync(at('v5/classrooms/vol1-'+x+'.json'),'utf8'))));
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
 a.equal(seen.size,199);
});
const fixtures=[
 [20,/距离 40 m.*位移 40 m/],[15,/2 个时刻 1 s、3 s/],[4990,/距离 1 mm.*合格/],[9,/51200 个/],
 [100,/原式无定义.*多项式 3/],[10,/平行.*无交点/],[-10,/最低点 \(-1, 0\).*向左/],[50,/2 km.*14.8 元/],
 [30,/最高 20 m.*结束时 15 m/],[40,/25 lx.*400 lx·m²/],[4,/平方 16.*指数 16/],
 [30,/树高 4 m/],[270,/横坐标 0.*纵坐标 -1/],[45,/总转角 90°.*高度 1/],[180,/合振幅 1 格/],
 [120,/平方 37 m²/],[-30,/直线 5 m.*沿直角边 7 m/],[0,/左 8 cm.*右 2 cm.*总和 10 cm/],
 [90,/东向 0 km.*北向 6 km/],[30,/水平 86.6025 N.*竖直 50 N/],[90,/\(4, -3\).*长度 5/],
 [180,/功 -1000 J/],[80,/位置 0 m.*路程 16 m.*平均速度 0 m\/s/],[-20,/支持力 480 N/],
 [20,/动能 40 J.*势能 60 J.*速率 6.3246 m\/s/],[-10,/共同速度 1 m\/s.*动能 4.5 → 1.5 J/],
 [80,/向心加速度 8 m\/s².*角速度 1 rad\/s/],[100,/位置 0 m.*速度 -3.1416 m\/s/],
 [4,/波长 3 m.*波速 12 m\/s/],[400,/周期 3.9738 s.*比值 6.2832/],
];
test('Independent numeric fixtures check one scenario per model',()=>{
 a.equal(fixtures.length,ids.length);
 fixtures.forEach(([v,f],i)=>a.match(LandauExperiments.render(byId[ids[i]].model,v)[1].replace(/−/g,'-').replace(/\s+/g,' '),f,ids[i]));
});
