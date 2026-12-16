const fs=require('node:fs'),path=require('node:path'),test=require('node:test'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
require('../v4/courses.js');
require('../v5/curriculum.generated.js');
require('../v5/worksheets.generated.js');
const course=id=>LandauCourses.find(c=>c.key===id);
const card=(p,id)=>JSON.parse(read(p).match(/window\.LANDAU_FORMULA_CARDS = (.*);/)[1]).find(c=>c.eq_id===id);
test('178 个课程目标库存、逐课原文锚点与八卷附加题可重建',()=>{
  execFileSync(process.execPath,['v5/build_curriculum.cjs','--check'],{cwd:root});
  assert.equal(Object.keys(LandauV5Curriculum).length,178);
  assert.equal(Object.keys(LandauV5Worksheets).length,8);
  assert.equal(Object.values(LandauV5Worksheets).reduce((n,w)=>n+w.checks.length,0),19);
  assert.ok(Object.values(LandauV5Curriculum).every(c=>c.editorial==='needs-mapping'));
});
test('独立复习补题设，不改选项答案和版本',()=>{
  assert.equal(LandauCourses.filter(c=>c.reviewContext).length,70);
  for(const c of LandauCourses.filter(c=>c.reviewContext)){
    const s=JSON.parse(read('v4/lessons/'+c.key+'.json'));
    assert.equal(c.reviewContext,s.reviewContext);
    assert.equal(c.questionVersion,1);
    assert.equal(c.right,s.right);
    assert.ok(!/[<>]/.test(c.reviewContext.trim()));
  }
  assert.match(course('L0-08').reviewContext,/10 元包含前 3 公里/);
  assert.match(course('L3-05').reviewContext,/留数分别为 2 和 −1/);
  assert.equal(course('L6-02').unit.trim(),'m');
  assert.equal(course('L6-05').unit,'°');
});
test('电荷守恒和四极远区能流在原文与公式卡一致',()=>{
  const el=read('vol5/L4-15.html'), gw=read('vol8/L7-10.html');
  const e=card('data/formulas/vol05/L4-15.js','eq-5-3-15-04');
  const g=card('data/formulas/vol08/L7-10.js','eq-8-3-10-04');
  const fr=e.tex.includes('\\partial_0j^0');
  assert.ok(fr&&el.includes('\\partial_0j^0'));
  assert.ok(!el.includes('\\partial_0(cj^0)')&&!e.tex.includes('\\partial_0(cj^0)'));
  assert.ok(gw.includes('ML^{2}/T')&&gw.includes('多了一个 \\(T^{2}\\)'));
  for(const s of [g.tex,g.result,gw])assert.ok(s.includes('\\frac{c^{3}}{32\\pi G}'));
  const f=299792458**3*(2*Math.PI*150*1e-21)**2/(32*Math.PI*6.674e-11);
  assert.ok(Math.abs(g.example.calc[1].value-f)<g.example.calc[1].tol);
});
test('旧教材校核线索不再误述条件',()=>{
  assert.match(read('sample/L0-01.html'),/为什么选共轭式/);
  assert.match(read('sample/L0-15.html'),/仍由两分量振幅之和界定/);
  assert.match(read('vol2/L1-01.html'),/物体从静止出发，加速度为/);
  assert.match(read('vol5/L4-01.html'),/速率仍上升/);
  assert.match(read('vol7/L6-11.html'),/左右都有/);
  assert.match(read('vol8/L7-01.html'),/有限分段有误差/);
});
