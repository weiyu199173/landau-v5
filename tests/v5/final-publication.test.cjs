'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {join}=require('node:path');
const home = join(__dirname,'../..');
const read = p => fs.readFileSync(join(home,p),'utf8');
function cards(v, lesson){
  const source=read('data/formulas/vol0'+v+'/'+lesson+'.js');
  return JSON.parse(source.split('window.LANDAU_FORMULA_CARDS = ')[1].trim().replace(/;$/,''));
}
function card(v,l,n){return cards(v,l).find(c=>c.id.endsWith('/f'+String(n).padStart(2,'0')))}
test('Published search maps uniquely to all current source-backed sections',()=>{
  const context={window:{}};
  vm.runInNewContext(read('data/search-index.js'),context);
  const rows=context.window.SEARCH_INDEX, map=JSON.parse(read('v5/lesson-map.generated.js').split('globalThis.LandauV5LessonMap = ')[1].trim().replace(/;$/,''));
  assert.equal(rows.length,1330);
  assert.equal(new Set(rows.map(r=>r.a)).size,1330);
  assert.deepEqual(Array.from(rows,r=>[r.l,r.a,r.h]),Object.entries(map).flatMap(([k,[_p,_t,h]])=>h.map(([a,t])=>[k,a,t])));
});
test('Physical quantities are not rounded to zero; exact theoretical zeros stay zero',()=>{
  for(const [v,l,n] of [[4,'L3-12',11],[5,'L4-10',1],[6,'L5-22',10],[7,'L6-09',11]]){
    const d=card(v,l,n).example;
    assert.ok(d.calc.some(q=>Math.abs(q.value)>0 && Math.abs(q.value)<1e-10 && /e-/i.test(q.display)),l);
  }
  assert.equal(card(1,'L0-27',7).example.calc[0].value,0);
});
test('Selected sign and boundary corrections stay aligned',()=>{
  const source=read('vol8/L7-05.html');
  assert.match(source,/T\^\\mu\{\}_\\mu=-m\^2A\^2/);
  const f=card(7,'L6-20',11);
  assert.match(f.reading,/更早/);
  assert.match(read('vol7/L6-12.html'),/外部解的有效区域内没有视界/);
  assert.match(card(7,'L6-06',3).tex,/-\\Gamma\^\{\\lambda\}\{\}_\{\\mu\\nu\}/);
});
