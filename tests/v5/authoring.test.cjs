'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const {grade,numberValue}=require('../../v5/section-checks.js');
require('../../v5/lesson-map.generated.js');
require('../../v5/authored.generated.js');
const atlas=globalThis.LandauV5LessonMap, authored=globalThis.LandauV5Authored;
test('authored course bank exactly matches every source anchor in each covered course',()=>{
  execFileSync(process.execPath,['v5/build-authoring.cjs','--check'],{cwd:path.join(__dirname,'../..')});
  const entries=Object.entries(authored);
  assert.ok(entries.length>=11&&entries.length<=178);
  assert.ok(new Set(entries.map(([k])=>k[1])).size===8);
  assert.ok(entries.reduce((n,[,v])=>n+v.targets.length,0)>=81);
  for(const [id,course] of entries)assert.deepEqual(course.targets.map(t=>t.anchor),atlas[id][2].map(t=>t[0]));
});
test('numeric grading handles minus, exponent and bounds without partial parsing',()=>{
  const c={kind:'number',answer:-2.5,tolerance:0.01};
  assert.equal(numberValue('−2．５'),-2.5);
  assert.equal(grade(c,'-2.5e0'),'correct');
  assert.equal(grade(c,'-2.501'),'correct');
  assert.equal(grade(c,'2.5'),'wrong');
  for(const x of ['','-2.5m','Infinity','0xff','1e1000','-2.5 + 0'])assert.equal(grade(c,x),'incomplete');
});
test('choice, selection and order distinguish correct, wrong and incomplete',()=>{
  for(const v of Object.values(authored))for(const {check:c} of v.targets)assert.equal(grade(c,c.answer),'correct',c.id);
  const m={kind:'multiple',answer:[0,2],options:['a','b','c']};
  assert.equal(grade(m,[2,0]),'correct');
  assert.equal(grade(m,[0]),'wrong');
  assert.equal(grade(m,[0,0]),'incomplete');
  const o={kind:'order',answer:[2,0,1],options:['a','b','c']};
  assert.equal(grade(o,[0,2,1]),'wrong');
  assert.equal(grade(o,[2,0]),'incomplete');
  assert.equal(grade(o,[2,0,1]),'correct');
});
