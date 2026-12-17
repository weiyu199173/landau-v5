'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const at=p=>path.resolve(__dirname,'../..',p);
require(at('v5/lesson-map.generated.js'));
require(at('v4/courses.js'));
require(at('v4/experiments.js'));
const ids=Array.from({length:23},(_,i)=>'L5-'+String(i+1).padStart(2,'0'));
const byId=Object.fromEntries(LandauCourses.map(c=>[c.key,c]));
const meaning=(s,n,k)=>a.ok(typeof s==='string'&&s.trim().length>=n,k);
function question(t,k){
 meaning(t.prompt,5,k);meaning(t.rationale,8,k);
 a.equal(t.choices.length,3,k);a.equal(new Set(t.choices.map(x=>x.trim())).size,3,k);
 a.ok(t.choices.every(x=>typeof x==='string'&&x.trim()),k);a.ok([0,1,2].includes(t.correct),k);
}
test('Vol 6 has 23 real lessons and preserves all 182 original subsection anchors',()=>{
 let count=0;
 for(const id of ids){
  const [file,,anchors]=LandauV5LessonMap[id],html=fs.readFileSync(at(file),'utf8');
  a.equal(file,'vol6/'+id+'.html');
  const doc=[...html.matchAll(new RegExp('id="(s-'+id+'-\\d{2})"','g'))].map(x=>x[1]);
  a.deepEqual(anchors.map(x=>x[0]),doc,id);count+=doc.length;a.ok(byId[id],id);
 }
 a.equal(count,182);
});
test('Vol 6 is a complete authored set, with real changed readings and unique subsection evidence',()=>{
 const entries=Array.from('abc').flatMap(x=>Object.entries(JSON.parse(fs.readFileSync(at('v5/classrooms/vol6-'+x+'.json'),'utf8'))));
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
 a.equal(seen.size,182);
});




require(at('v5/vol6-labs.js'));
test('Vol 6 native renders finite at every integer and pins key readings',()=>{
 const picked=[[9,45,/能流比 0\.5.*两场分量 0\.7071/],[10,20,/能流比 4.*平均能量密度比 4/],[11,10,/标势项 2.*矢势项 -1.*总场 1/],[12,-10,/洛伦兹残差 0.*库仑残差 -1/],[13,20,/漂移速率比 0\.5.*电流比 1/],[14,10,/磁场比 0\.3536/],[15,5,/场强比 0\.5.*电流占比 0\.25/],[16,20,/储能比 4/]];
 let count=0;
 for(const id of ids){
  const {model,min,max}=byId[id];for(let v=min;v<=max;v++){const [svg,read]=LandauExperiments.render(model,v);a.doesNotMatch(svg+read,/NaN|Infinity/,id);a.ok(svg&&read,id);count++;}
 }
 a.equal(count,2955);
 for(const [i,v,re] of picked)a.match(LandauExperiments.render(byId[ids[i-1]].model,v)[1],re,ids[i-1]);
});
test('Vol 6 supplemental polarization, momentum and geometry obey physical comparisons',()=>{
 const {polar,budget,ring,gap}=LandauVol6Lab,near=(x,y)=>a.ok(Math.abs(x-y)<1e-10);
 for(let i=0;i<20;i++){
  const q=polar(1,Math.PI/2,i/20*Math.PI),[y,z]=q.E;
  near(y*q.B[0]+z*q.B[1],0);near(q.S,1);
 }
 a.deepEqual(budget(2,0),{intensity:4,absorbed:4,momentum:4});a.deepEqual(budget(2,1),{intensity:4,absorbed:0,momentum:8});
 near(ring(-1),ring(1));near(ring(1),1/(2*Math.SQRT2));
 a.deepEqual(gap(-2,true),{conducted:-2,displacement:0,total:-2});
 a.deepEqual(gap(-2,false),{conducted:0,displacement:-2,total:-2});
});
test('Vol 6 launch links preserve all print-reader entries',()=>{
 const index=fs.readFileSync(at('vol6/index.html'),'utf8');
 for(const id of ids){
  const start=index.indexOf('href="'+id+'.html"');
  a.ok(start>=0,id);
  const chapter=[...index.slice(0,start).matchAll(/class="toc-ch" id="(ch\d+)"/g)].at(-1)?.[1];
  a.ok(chapter,id);
  a.ok(index.slice(start,index.indexOf('</div>',start)).includes('#'+id+'/'+chapter+'"'),id+' '+chapter);
 }
});
