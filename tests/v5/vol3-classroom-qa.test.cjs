'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const at=p=>path.resolve(__dirname,'../..',p);
require(at('v5/lesson-map.generated.js'));
require(at('v4/courses.js'));
require(at('v4/experiments.js'));
const ids=Array.from({length:19},(_,i)=>'L2-'+String(i+1).padStart(2,'0'));
const byId=Object.fromEntries(LandauCourses.map(c=>[c.key,c]));
const meaning=(s,n,k)=>a.ok(typeof s==='string'&&s.trim().length>=n,k);
function question(t,k){
 meaning(t.prompt,5,k);meaning(t.rationale,8,k);
 a.equal(t.choices.length,3,k);a.equal(new Set(t.choices.map(x=>x.trim())).size,3,k);
 a.ok(t.choices.every(x=>typeof x==='string'&&x.trim()),k);a.ok([0,1,2].includes(t.correct),k);
}
test('Vol 3 has 19 real lessons and preserves all 136 original subsection anchors',()=>{
 let count=0;
 for(const id of ids){
  const [file,,anchors]=LandauV5LessonMap[id],html=fs.readFileSync(at(file),'utf8');
  a.equal(file,'vol3/'+id+'.html');
  const doc=[...html.matchAll(new RegExp('id="(s-'+id+'-\\d{2})"','g'))].map(x=>x[1]);
  a.deepEqual(anchors.map(x=>x[0]),doc,id);count+=doc.length;a.ok(byId[id],id);
 }
 a.equal(count,136);
});
test('Vol 3 is a complete authored set, with real changed readings and unique subsection evidence',()=>{
 const entries=Array.from('abc').flatMap(x=>Object.entries(JSON.parse(fs.readFileSync(at('v5/classrooms/vol3-'+x+'.json'),'utf8'))));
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
 a.equal(seen.size,136);
});

require(at('v5/vol3-labs.js'));
const byModel=(i,v)=>LandauExperiments.render(byId[ids[i-1]].model,v)[1];
test('Vol 3 native model states and independent numeric benchmarks',()=>{
 let count=0;
 for(const id of ids){
  const {model,min,max}=byId[id];
  for(let v=min;v<=max;v++){
   const [svg,read]=LandauExperiments.render(model,v);
   a.doesNotMatch(svg+read,/NaN|Infinity/,id);a.ok(svg&&read,id);count++;
  }
 }
 a.equal(count,1643);
 for(const [i,v,re] of [[1,30,/0\.5.*0\.866/],[5,15,/63\.6122/],[7,40,/-0\.3831/],[8,15,/0\.05/],[9,-15,/-3 W/],[10,20,/2 m\/s.*2 m²\/s/],[11,50,/22\.5 N.*12\.5 N/],[12,30,/12 rad.*1\.9099 圈/],[14,45,/18\.4349/],[16,90,/-1/],[17,30,/9 J.*6\.5.*-2\.5/],[18,20,/面积 1.*跨度 3/],[19,30,/1\.5.*9\.4248/]])a.match(byModel(i,v),re,ids[i-1]);
});
test('Vol 3 supplemental media implement different physical questions',()=>{
 const {mode,phase,rotateOrders}=LandauVol3Lab;
 a.ok(mode(4,1)<0&&mode(4,2)>0);
 a.ok(Math.abs(mode(Math.PI,1))<1e-12&&mode(Math.PI,2)>0);
 a.notDeepEqual(...rotateOrders([1,.5,0],Math.PI/2,Math.PI/2));
 a.deepEqual(...rotateOrders([1,.5,0],0,Math.PI/2));
 const q=phase(2,Math.PI/2),p=phase(2,0);
 a.equal(q.J,p.J);a.equal(q.q,1);a.equal(p.p,2);
});
test('Vol 3 launch links preserve all print-reader entries',()=>{
 const index=fs.readFileSync(at('vol3/index.html'),'utf8');
 for(const id of ids){
  const start=index.indexOf('href="'+id+'.html"');
  a.ok(start>=0,id);
  const chapter=[...index.slice(0,start).matchAll(/class="toc-ch" id="(ch\d+)"/g)].at(-1)?.[1];
  a.ok(chapter,id);
  a.ok(index.slice(start,index.indexOf('</div>',start)).includes('#'+id+'/'+chapter+'"'),id+' '+chapter);
 }
});
