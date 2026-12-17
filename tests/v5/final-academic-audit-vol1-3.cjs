'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),vm=require('node:vm');
const root=process.cwd(),read=p=>fs.readFileSync(path.join(root,p),'utf8');
const issues=[]; const problem=(id,kind,a,b)=>issues.push({id,kind,a,b});
const digest=x=>crypto.createHash('sha1').update(x).digest('hex').slice(0,12);
require(path.resolve('v5/lesson-map.generated.js'));
require(path.resolve('v4/courses.js'));
require(path.resolve('v4/experiments.js'));
const by=Object.fromEntries(LandauCourses.map(c=>[c.key,c]));
function nmatch(s,x){return Array.from(s.matchAll(x));}
function testExpression(c, context, label){
  if(!c||c.expr==null||typeof c.value!=='number'||typeof c.tol!=='number')return false;
  try{
    const y=vm.runInNewContext(c.expr,context,{timeout:60});
    if (typeof y!=='number'||!Number.isFinite(y)||Math.abs(y-c.value)>c.tol+1e-13) problem(label,'card-calc',c.expr,{got:y,expected:c.value,tol:c.tol});
  }catch(e){problem(label,'card-calc-error',c.expr,e.message);}
  return true;
}
const result=[];
for(let v=1;v<=3;v++){
 const count={volume:v,lessons:0,sections:0,figures:0,figLinked:0,eq:0,exerciseAnswers:0,termOccurrences:0,termPanels:0,classroomMoves:0,turnsNative:0,transfer:0,sectionsChecks:0,formulaCards:0,calc:0,extra:0,formulaSourceMismatch:0,formulaMissingTargets:0, glossaryStatus:{}};
 const docs={};
 for(const suffix of 'abc') Object.assign(docs,JSON.parse(read('v5/classrooms/vol'+v+'-'+suffix+'.json')));
 for(const [id,data] of Object.entries(docs)){
  count.lessons++;
  ++count.transfer;
  const [f,title,index]=LandauV5LessonMap[id], html=read(f);
  const li=nmatch(html,/<h2\s+id="(s-[^"]+)"/g).map(m=>m[1]);
  if(JSON.stringify(li)!==JSON.stringify(index.map(x=>x[0])))problem(id,'source-index-mismatch',li,index);
  if(JSON.stringify(li)!==JSON.stringify(data.sections.map(x=>x.anchor)))problem(id,'source-classroom-mismatch',li,data.sections.map(x=>x.anchor));
  count.sections+=li.length;
  const ids=nmatch(html,/(?:^|\s)id="([^"]+)"/g).map(m=>m[1]);
  const fig=nmatch(html,/<figure\b[^>]*\bid="([^"]+)"/g).map(m=>m[1]);
  count.figures+=fig.length;count.eq+=nmatch(html,/<div\b[^>]*\bid="eq-[^"]+"/g).length;
  count.exerciseAnswers+=nmatch(html,/<details\b[^>]*\bclass="(?:sol|answer)\b/g).length;
  count.termOccurrences+=nmatch(html,/<span\b[^>]*\bclass="term\b/g).length;
  const panels=nmatch(html,/<details\b[^>]*\bclass="gloss-item"[^>]*\bdata-status="([^"]+)"/g);count.termPanels+=panels.length;
  for(const [,k] of panels)count.glossaryStatus[k]=(count.glossaryStatus[k]||0)+1;
  for(const s of data.sections){
    if(s.media&&!fig.includes(s.media))problem(id,'bad-figure',s.anchor,s.media);
    if(s.media)count.figLinked++;
    if(s.check)count.sectionsChecks++;
  }
  if(new Set(ids).size!==ids.length)problem(id,'duplicate-html-id',ids.filter((x,i)=>ids.indexOf(x)!==i));
  const c=by[id]; let distinct=new Set();
  for(const m of data.model.moves){
    count.classroomMoves++;
    try{const sample=LandauExperiments.render(c.model,m.value);
      if(!Number.isInteger(m.value)||m.value<c.min||m.value>c.max||sample.join('').match(/NaN|Infinity/))problem(id,'bad-native-preset',m.value,sample);
      distinct.add(String(sample[1]));
    }catch(e){problem(id,'bad-native-render',m.value,e.message);}
  }
  if(distinct.size>1)count.turnsNative++;
  const file='data/formulas/vol0'+v+'/'+id+'.js';
  const env={window:{}};vm.runInNewContext(read(file),env,{timeout:1000});
  for(const card of env.window.LANDAU_FORMULA_CARDS??[]){
   const {id:cardID,position:p,example:e}=card; count.formulaCards++;
   if(p){
     const a=p.anchor_id??card.eq_id;
     if(a&&!ids.includes(a)) {count.formulaMissingTargets++;problem(cardID,'formula-target-missing',a);}
     if(typeof p.snippet==='string'&&p.snippet.length>10&&digest(p.snippet)!==p.hash)problem(cardID,'formula-snippet-digest',p.hash,digest(p.snippet));
     const body=a?.startsWith('eq-')?html.match(new RegExp('id="'+a+'"[^>]*>([\\s\\S]*?)</div>'))?.[1]:undefined;
     if(body!=null&&p.snippet&&body!==p.snippet){
      count.formulaSourceMismatch++;
      const normalize=t=>t.replace(/<[^>]+>|\s/g,'').replace(/&lt;/g,'<').replace(/&gt;/g,'>');
      problem(cardID,normalize(body)===normalize(p.snippet)?'formula-source-style':'formula-source-text',p.snippet,body);
     }
   }
   for(const c of e?.calc??[]) if(testExpression(c,{},cardID+'/'+c.no))count.calc++;
   for(const c of e?.extra_checks??[]) if(testExpression(c,{},cardID+'/extra'))count.extra++;
  }
 }
 result.push(count);
}
console.log(JSON.stringify({result,counts:issues.reduce((acc,x)=>(acc[x.kind]=(acc[x.kind]??0)+1,acc),{}),issues},null,2));
