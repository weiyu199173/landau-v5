'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const at=p=>path.resolve(__dirname,'../..',p);
require(at('v5/lesson-map.generated.js'));
require(at('v4/courses.js'));
require(at('v4/experiments.js'));
const ids=Array.from({length:23},(_,i)=>'L3-'+String(i+1).padStart(2,'0'));
const byId=Object.fromEntries(LandauCourses.map(c=>[c.key,c]));
const meaning=(s,n,k)=>a.ok(typeof s==='string'&&s.trim().length>=n,k);
function question(t,k){
 meaning(t.prompt,5,k);meaning(t.rationale,8,k);
 a.equal(t.choices.length,3,k);a.equal(new Set(t.choices.map(x=>x.trim())).size,3,k);
 a.ok(t.choices.every(x=>typeof x==='string'&&x.trim()),k);a.ok([0,1,2].includes(t.correct),k);
}
test('Vol 4 has 23 real lessons and preserves all 184 original subsection anchors',()=>{
 let count=0;
 for(const id of ids){
  const [file,,anchors]=LandauV5LessonMap[id],html=fs.readFileSync(at(file),'utf8');
  a.equal(file,'vol4/'+id+'.html');
  const doc=[...html.matchAll(new RegExp('id="(s-'+id+'-\\d{2})"','g'))].map(x=>x[1]);
  a.deepEqual(anchors.map(x=>x[0]),doc,id);count+=doc.length;a.ok(byId[id],id);
 }
 a.equal(count,184);
});
test('Vol 4 is a complete authored set, with real changed readings and unique subsection evidence',()=>{
 const entries=Array.from('abc').flatMap(x=>Object.entries(JSON.parse(fs.readFileSync(at('v5/classrooms/vol4-'+x+'.json'),'utf8'))));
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


require(at('v5/vol4-labs.js'));
test('Vol 4 all native states are finite and coarse checks match analytic reference',()=>{
 const raws=[30,45,15,10,12,20,2,20,15,15,2,7,-10,5,5,3,1,25,6,4,16,10,45];
 const re=[/模 1/,/0, -1/,/0\.5.*-0\.5/,/边界.*发散/,/留数和 1/,/0\.3333.*0\.3333/,/1\.2004.*0\.7854/,/1\.5708.*零频值 4/,/卷积值 0\.5/,/总面积 2.*0\.0821/,/0\.3679.*0\.1733/,/折回 1 Hz/,/双曲型.*判别式 1/,/中心 0\.5.*间距 1/,/0\.601/,/0\.125/,/1\.5708.*同阶/,/0\.1875.*跳跃 −1/,/-0\.3125.*南极值 1/,/节点数 4.*0\.46/,/0\.25.*0\.0223/,/上界 2\.5.*超出 1\.5/,/动能 50%.*势能 50%.*合计 100%/];
 let count=0;
 for(let i=0;i<ids.length;i++){
  const id=ids[i],{model,min,max}=byId[id];
  for(let v=min;v<=max;v++){
   const [svg,read]=LandauExperiments.render(model,v);
   a.doesNotMatch(svg+read,/NaN|Infinity/,id);a.ok(svg&&read,id);count++;
  }
  a.match(LandauExperiments.render(model,raws[i])[1],re[i],id);
 }
 a.equal(count,1513);
});
test('Vol 4 supplemental media distinguish reversed pulse, phase folding, cone and harmonic depth',()=>{
 const {fold,wave,harmonic,overlap}=LandauVol4Lab;
 a.equal(overlap(.6).sum,.18);a.ok(Math.abs(overlap(.6,false).sum-.08)<1e-12);
 a.equal(overlap(-1).sum,0);a.equal(overlap(1).sum,.5);
 a.equal(fold(7,8),fold(1,8));a.notEqual(fold(7,16),fold(1,16));
 a.deepEqual(wave(0,1),{l:-1,r:1,displacement:0,integral:1,u:1});
 a.equal(wave(0,1,1,false).u,0);a.equal(wave(2,.5).u,0);
 a.equal(harmonic(3,.5,0),.125);a.equal(harmonic(3,.5,Math.PI/3),-.125);
});
test('Vol 4 launch links preserve all print-reader entries',()=>{
 const index=fs.readFileSync(at('vol4/index.html'),'utf8');
 for(const id of ids){
  const start=index.indexOf('href="'+id+'.html"');
  a.ok(start>=0,id);
  const chapter=[...index.slice(0,start).matchAll(/class="toc-ch" id="(ch\d+)"/g)].at(-1)?.[1];
  a.ok(chapter,id);
  a.ok(index.slice(start,index.indexOf('</div>',start)).includes('#'+id+'/'+chapter+'"'),id+' '+chapter);
 }
});
