'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const at=p=>path.resolve(__dirname,'../..',p);
require(at('v5/lesson-map.generated.js'));
require(at('v4/courses.js'));
require(at('v4/experiments.js'));
const ids=Array.from({length:23},(_,i)=>'L4-'+String(i+1).padStart(2,'0'));
const byId=Object.fromEntries(LandauCourses.map(c=>[c.key,c]));
const meaning=(s,n,k)=>a.ok(typeof s==='string'&&s.trim().length>=n,k);
function question(t,k){
 meaning(t.prompt,5,k);meaning(t.rationale,8,k);
 a.equal(t.choices.length,3,k);a.equal(new Set(t.choices.map(x=>x.trim())).size,3,k);
 a.ok(t.choices.every(x=>typeof x==='string'&&x.trim()),k);a.ok([0,1,2].includes(t.correct),k);
}
test('Vol 5 has 23 real lessons and preserves all 166 original subsection anchors',()=>{
 let count=0;
 for(const id of ids){
  const [file,,anchors]=LandauV5LessonMap[id],html=fs.readFileSync(at(file),'utf8');
  a.equal(file,'vol5/'+id+'.html');
  const doc=[...html.matchAll(new RegExp('id="(s-'+id+'-\\d{2})"','g'))].map(x=>x[1]);
  a.deepEqual(anchors.map(x=>x[0]),doc,id);count+=doc.length;a.ok(byId[id],id);
 }
 a.equal(count,166);
});
test('Vol 5 is a complete authored set, with real changed readings and unique subsection evidence',()=>{
 const entries=Array.from('abc').flatMap(x=>Object.entries(JSON.parse(fs.readFileSync(at('v5/classrooms/vol5-'+x+'.json'),'utf8'))));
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
 a.equal(seen.size,166);
});



require(at('v5/vol5-labs.js'));
test('Vol 5 all native states are finite and sampled values match independent formulas',()=>{
 const picked=[[9,-80,/空间 -1\.3333.*时间 1\.6667.*平方差 1/],[10,-10,/总能 1\.4142.*动能 0\.4142/],[11,20,/剩余质量 0\.8.*辐射总能 0\.2/],[12,60,/合体质量 2\.5.*增量 0\.5/],[13,10,/速度比 0\.7071.*距光速 0\.2929/],[14,60,/电场 -0\.75.*磁场 1\.25.*平方差 1/],[15,80,/密度比 1\.6667.*体积比 0\.6.*总量比 1/],[16,-10,/矢势项 1.*标势项 0.*总场 1/]];
 let count=0;
 for(const id of ids){
  const {model,min,max}=byId[id];for(let v=min;v<=max;v++){const [svg,read]=LandauExperiments.render(model,v);a.doesNotMatch(svg+read,/NaN|Infinity/,id);a.ok(svg&&read,id);count++;}
 }
 a.equal(count,1754);
 for(const [i,v,re] of picked)a.match(LandauExperiments.render(byId[ids[i-1]].model,v)[1],re,ids[i-1]);
});
test('Vol 5 supplemental media resolve two-worldline time, system mass, field type and signal delay',()=>{
 const {twins,photons,mix,retard}=LandauVol5Lab,near=(x,y)=>a.ok(Math.abs(x-y)<1e-10);
 near(twins(.8,10).traveler,6);near(twins(.8,10).far,4);
 near(photons(1,1,Math.PI).mass,2);near(photons(2,9,0).mass,0);
 near(photons(1,1,Math.PI/2).mass,Math.SQRT2);
 for(const [e,b] of [[0,1],[1,0],[1,1]]){const x=mix(e,b,.6),y=mix(x.e,x.b,-.6);near(x.b**2-x.e**2,b*b-e*e);near(y.e,e);near(y.b,b);}
 a.deepEqual(retard(11,6),{emission:5,arrival:11,lag:6});
});
test('Vol 5 launch links preserve all print-reader entries',()=>{
 const index=fs.readFileSync(at('vol5/index.html'),'utf8');
 for(const id of ids){
  const start=index.indexOf('href="'+id+'.html"');
  a.ok(start>=0,id);
  const chapter=[...index.slice(0,start).matchAll(/class="toc-ch" id="(ch\d+)"/g)].at(-1)?.[1];
  a.ok(chapter,id);
  a.ok(index.slice(start,index.indexOf('</div>',start)).includes('#'+id+'/'+chapter+'"'),id+' '+chapter);
 }
});
