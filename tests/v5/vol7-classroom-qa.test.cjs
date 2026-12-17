'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const at=p=>path.resolve(__dirname,'../..',p);
require(at('v5/lesson-map.generated.js'));
require(at('v4/courses.js'));
require(at('v4/experiments.js'));
const ids=Array.from({length:22},(_,i)=>'L6-'+String(i+1).padStart(2,'0'));
const byId=Object.fromEntries(LandauCourses.map(c=>[c.key,c]));
const meaning=(s,n,k)=>a.ok(typeof s==='string'&&s.trim().length>=n,k);
function question(t,k){
 meaning(t.prompt,5,k);meaning(t.rationale,8,k);
 a.equal(t.choices.length,3,k);a.equal(new Set(t.choices.map(x=>x.trim())).size,3,k);
 a.ok(t.choices.every(x=>typeof x==='string'&&x.trim()),k);a.ok([0,1,2].includes(t.correct),k);
}
test('Vol 7 has 22 real lessons and preserves all 184 original subsection anchors',()=>{
 let count=0;
 for(const id of ids){
  const [file,,anchors]=LandauV5LessonMap[id],html=fs.readFileSync(at(file),'utf8');
  a.equal(file,'vol7/'+id+'.html');
  const doc=[...html.matchAll(new RegExp('id="(s-'+id+'-\\d{2})"','g'))].map(x=>x[1]);
  a.deepEqual(anchors.map(x=>x[0]),doc,id);count+=doc.length;a.ok(byId[id],id);
 }
 a.equal(count,184);
});
test('Vol 7 is a complete authored set, with real changed readings and unique subsection evidence',()=>{
 const entries=Array.from('abc').flatMap(x=>Object.entries(JSON.parse(fs.readFileSync(at('v5/classrooms/vol7-'+x+'.json'),'utf8'))));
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
   if(s.media)a.ok(fs.readFileSync(at(map[0]),'utf8').includes('id="'+s.media+'"'),s.media);
  }
  question(d.transfer,id+' transfer');a.notEqual(d.transfer.prompt,d.question,id+' alternate transfer');
 }
 a.equal(seen.size,184);
});





require(at('v5/vol7-labs.js'));
test('Vol 7 all inherited integer states and analytic key frames are finite',()=>{
 const picked=[[9,5,/散度系数 0.*迹项系数 0\.5/],[10,8,/源项倍数 1.*系数倍数 8/],[11,4,/大小 0\.0625/],[12,20,/时间项因子 0\.5.*比 2/],[13,20,/毫弧度. 1.*比 20/],[14,40,/0\.866.*比 4/],[15,15,/势 1.*比 1\.5/],[16,8,/比 3\.8147.*比 0\.8/]];
 let count=0;
 for(const id of ids){
  const {model,min,max}=byId[id];for(let v=min;v<=max;v++){const [svg,read]=LandauExperiments.render(model,v);a.doesNotMatch(svg+read,/NaN|Infinity/,id);a.ok(svg&&read,id);count++;}
 }
 a.equal(count,1047);
 for(const [i,v,re] of picked)a.match(LandauExperiments.render(byId[ids[i-1]].model,v)[1],re,ids[i-1]);
});
test('Vol 7 clocks, light turning, horizon and comoving distance represent distinct quantities',()=>{
 const {red,turning,drop,separation,V}=LandauVol7Lab,near=(x,y)=>a.ok(Math.abs(x-y)<1e-10);
 near(red(2,4),Math.sqrt(2/3));near(red(2,4)*red(4,2),1);
 a.equal(turning(4),null);a.equal(turning(3*Math.sqrt(3)),3);
 const r=turning(6);a.ok(r>3);near(V(r),1/36);
 near(drop(1).reg,.5);near(drop(1).fall,-1);a.equal(drop(1).old,null);near(drop(2).K,1/64);
 near(separation(2,-.5,2),5);
});
test('Vol 7 launch links preserve all print-reader entries',()=>{
 const index=fs.readFileSync(at('vol7/index.html'),'utf8');
 for(const id of ids){
  const start=index.indexOf('href="'+id+'.html"');
  a.ok(start>=0,id);
  const chapter=[...index.slice(0,start).matchAll(/class="toc-ch" id="(ch\d+)"/g)].at(-1)?.[1];
  a.ok(chapter,id);
  a.ok(index.slice(start,index.indexOf('</div>',start)).includes('#'+id+'/'+chapter+'"'),id+' '+chapter);
 }
});
