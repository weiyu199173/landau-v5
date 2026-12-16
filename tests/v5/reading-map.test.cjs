const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const root = path.join(__dirname,'../..');
require('../../v5/lesson-map.generated.js');

test('V5 原文目录覆盖八卷所有课号，与教材以及生成器一致', () => {
  const rows = Object.entries(globalThis.LandauV5LessonMap);
  assert.equal(rows.length,178);
  const sizes = Array(8).fill(0);
  let total = 0;
  for (const [id,[url,title,sections]] of rows) {
    assert.match(id,/^L[0-7]-\d{2}$/);
    sizes[Number(id[1])]++;
    assert.ok(title && sections.length);
    assert.ok(sections.some(([, name])=>/练习|习题|自测|小试/.test(name)), id);
    const textbook = fs.readFileSync(path.join(root,url),'utf8');
    assert.equal(new Set(sections.map(([anchor])=>anchor)).size,sections.length);
    for (const [anchor,name] of sections) {
      assert.ok(anchor.startsWith('s-'+id+'-'));
      assert.ok(name.trim() && textbook.includes('id="'+anchor+'"'));
      total++;
    }
  }
  assert.deepEqual(sizes,[30,28,19,23,23,23,22,10]);
  assert.ok(total >= 1330);
  const out = spawnSync('python3',['tools/v5-lesson-map.py','--check'],{cwd:root,encoding:'utf8'});
  assert.equal(out.status,0,out.stderr || out.stdout);
});
