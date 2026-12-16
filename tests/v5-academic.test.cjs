const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const read=f=>fs.readFileSync(path.join(__dirname,'..',f),'utf8');
const data=JSON.parse(read('v5/review/academic.json'));
const lessons=()=>new Map(data.lessons.map(x=>[x.id,x]));
const card=(file,id)=>{
 const box={window:{}};vm.runInNewContext(read(file),box);
 return box.window.LANDAU_FORMULA_CARDS.find(c=>c.id.endsWith('/'+id));
};
test('学科台账覆盖全部课号，抽样通过不等于整课签发',()=>{
 const map=lessons();
 assert.equal(data.lessons.length,178);
 assert.equal(map.size,178);
 require('../v4/courses.js');
 assert.deepEqual([...map.keys()].sort(),globalThis.LandauCourses.map(x=>x.key).sort());
 for(const row of map.values()){
  assert.ok(fs.existsSync(path.join(__dirname,'..',row.source)),row.id);
  if(row.shortFormulaAndAnswers==='pass_sample')assert.ok(row.evidence,row.id);
  if(row.worksheet==='pass_sample')assert.ok(row.worksheetEvidence,row.id);
  assert.equal(row.release,'blocked_full_scope_not_signed',row.id);
 }
 assert.equal([...map.values()].filter(x=>x.shortFormulaAndAnswers==='pass_sample').length,37);
 assert.equal([...map.values()].filter(x=>x.worksheet==='pass_sample').length,8);
});
test('可复算：张量缩并号差、地球外部真空、引力波臂长和群速度',()=>{
 const f=-2.1e-6,sgn=[1,-1,-1,-1],diag=[2*f,2*f,2*f,2*f];
 const trace=(a,b)=>a.reduce((x,y,i)=>x+y*b[i],0);
 assert.ok(trace(sgn,diag)>0);
 assert.equal(trace(sgn,diag),trace(sgn.map(x=>-x),diag.map(x=>-x)));
 const r=[3,0,0],N2=r.reduce((x,y)=>x+y*y,0);
 const hessian=r.map((x,i)=>r.map((y,j)=>((i===j?1:0)*N2-3*x*y)/N2**2.5));
 assert.equal(hessian.reduce((x,y,i)=>x+y[i],0),0);
 assert.notEqual(hessian[0][0],0);
 const h=1e-21,L=4000,d=h*L/2;
 assert.ok(Math.abs(d-2e-18)<1e-32);
 assert.equal(d-(-d),h*L);
 const group=(k,m)=>k/Math.hypot(k,m);
 assert.ok(group(2,3)<group(2,1));
 assert.ok(group(-2,3)>group(-2,1));
});
test('已订正的原文、对应卡片和遗留题版一致',()=>{
 const earth=read('vol7/L6-11.html'),tt=read('vol8/L7-10.html');
 assert.match(earth,/外侧(?:近似)?真空的里奇标量为零/);
 assert.match(earth,/缩并的迹 \\?\(h\\?\) 不变/);
 assert.doesNotMatch(earth,/只有 \\?\(x\^\{0\}=t\\?\) 时才是/);
 assert.match(tt,/偏振张量与波矢缩并为零/);
 assert.match(tt,/\\mathrm d\\ell\^2=-g_\{ij\}/);
 assert.match(tt,/两臂差分为/);
 assert.match(card('data/formulas/vol07/L6-11.js','f04').steps[2].tex,/^\\partial\^\{\\lambda\}/);
 assert.match(card('data/formulas/vol08/L7-10.js','f03').steps[4].tex,/c\^\{3\}/);
 require('../v4/courses.js');
 for(const id of ['L2-16','L7-03']){
  const original=JSON.parse(read('v4/lessons/'+id+'.json'));
  const generated=globalThis.LandauCourses.find(x=>x.key===id);
  assert.equal(original.ask,generated.ask);
  assert.equal(original.quiz,generated.quiz);
  assert.equal(generated.questionVersion,1);
 }
});
