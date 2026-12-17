'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const at=p=>path.resolve(__dirname,'../..',p);
require(at('v5/lesson-map.generated.js'));
require(at('v4/courses.js'));
require(at('v4/experiments.js'));
const ids=Array.from({length:10},(_,i)=>'L7-'+String(i+1).padStart(2,'0'));
const byId=Object.fromEntries(LandauCourses.map(c=>[c.key,c]));
const meaning=(s,n,k)=>a.ok(typeof s==='string'&&s.trim().length>=n,k);
function question(t,k){
 meaning(t.prompt,5,k);meaning(t.rationale,8,k);
 a.equal(t.choices.length,3,k);a.equal(new Set(t.choices.map(x=>x.trim())).size,3,k);
 a.ok(t.choices.every(x=>typeof x==='string'&&x.trim()),k);a.ok([0,1,2].includes(t.correct),k);
}
test('Vol 8 has 10 real lessons and preserves all 82 original subsection anchors',()=>{
 let count=0;
 for(const id of ids){
  const [file,,anchors]=LandauV5LessonMap[id],html=fs.readFileSync(at(file),'utf8');
  a.equal(file,'vol8/'+id+'.html');
  const doc=[...html.matchAll(new RegExp('id="(s-'+id+'-\\d{2})"','g'))].map(x=>x[1]);
  a.deepEqual(anchors.map(x=>x[0]),doc,id);count+=doc.length;a.ok(byId[id],id);
 }
 a.equal(count,82);
});
test('Vol 8 is a complete authored set, with real changed readings and unique subsection evidence',()=>{
 const entries=Array.from('abc').flatMap(x=>Object.entries(JSON.parse(fs.readFileSync(at('v5/classrooms/vol8-'+x+'.json'),'utf8'))));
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
 a.equal(seen.size,82);
});






require(at('v5/vol8-labs.js'));
test('Vol 8 native states are finite and checks match analytic observations',()=>{
 const picked=[[4,20,/标势贡献 5.*规范参数 2/],[5,-20,/储能变化率 1.*净流出功率 -2/],[6,10,/相对误差.百分数. 1.*半间距比 10/],[7,10,/波长尺度比 0\.1.*尺度与波长比 10/]];
 let count=0;
 for(const id of ids){
  const {model,min,max}=byId[id];for(let v=min;v<=max;v++){const [svg,read]=LandauExperiments.render(model,v);a.doesNotMatch(svg+read,/NaN|Infinity/,id);a.ok(svg&&read,id);count++;}
 }
 a.equal(count,447);
 for(const [i,v,re] of picked)a.match(LandauExperiments.render(byId[ids[i-1]].model,v)[1],re,ids[i-1]);
});
test('Vol 8 appended gauges, fixed volume, dipole expansion and slit satisfy independent checks',()=>{
 const {electric,flux,dipole,slit}=LandauVol8Lab,near=(x,y)=>a.ok(Math.abs(x-y)<1e-10);
 a.deepEqual(electric(2),{scalar:5,vector:-1,total:4});a.equal(electric(-3).total,4);
 a.deepEqual(flux(-5,2),{p:-5,w:2,change:3});
 near(dipole(4).error,1/16);near((dipole(4).exact-dipole(4).far)/dipole(4).exact,1/16);
 near(slit(8,0),1);near(slit(8,Math.asin(1/8)),0);
});
test('Complete edition has all eight static volume entrances and 1,330 authored original sections',()=>{
 const released=JSON.parse(fs.readFileSync(at('v5/classrooms/releases.json'),'utf8'));
 const counts=[[30,199],[28,197],[19,136],[23,184],[23,166],[23,182],[22,184],[10,82]];
 const folders=['sample','vol2','vol3','vol4','vol5','vol6','vol7','vol8'];
 let lessons=0,total=0;
 for(let v=0;v<8;v++){
  const data=Array.from('abc').flatMap(x=>Object.entries(JSON.parse(fs.readFileSync(at('v5/classrooms/vol'+(v+1)+'-'+x+'.json'),'utf8'))));
  const n=data.reduce((i,[k,c])=>i+c.sections.length,0);
  a.deepEqual([data.length,n],counts[v]);
  a.deepEqual([released[v].lessons,released[v].sections],counts[v]);
  a.ok(fs.existsSync(at('docs/v5/'+released[v].review)));
  const toc=fs.readFileSync(at(folders[v]+'/index.html'),'utf8');
  for(const [id,d] of data){
   a.ok(toc.includes('href="'+id+'.html"'),id);a.ok(toc.includes('#'+id+'/'),id);
   a.deepEqual(d.sections.map(s=>s.anchor),LandauV5LessonMap[id][2].map(x=>x[0]),id);
  }
  lessons+=data.length;total+=n;
 }
 a.equal(lessons,178);a.equal(total,1330);
});
