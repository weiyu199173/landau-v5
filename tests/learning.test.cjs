const test=require('node:test'),assert=require('node:assert/strict');
require('../v4/learning.js');
const {create,KEY,IV,OLD}=globalThis.LandauLearning;
const courses=['L0-01','L1-03','L4-01'].map((key,i)=>({key,min:[-40,1,0][i],max:[40,100,99][i],opts:[0,1,2],answers:[0,1,2]}));
const [a,b,c]=courses.map(x=>x.key);
function fixture(seed={}){
 const m=new Map(Object.entries(seed));
 const disk={getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v)};
 const load=()=>create(courses,()=>disk);
 return {m,disk,load};
}
test('空白访问不生成学习记录',()=>{
 const {load,m}=fixture();assert.deepEqual(load().data().lessons,{});assert.equal(m.size,0);
});
test('保留 0、三课中文、滚动与旧键，二次迁移无改写',()=>{
 const s={[OLD+a]:'{"n":0,"step":0,"pre":0,"post":0,"scroll":0,"note":"位移方向"}',
 [OLD+b]:'{"n":1,"note":"导数"}',[OLD+c]:'{"n":99,"post":2}',[OLD+'last']:JSON.stringify(b),'other.app':'keep'};
 const {load,m}=fixture(s),db=load();
 assert.deepEqual(db.data().lessons,{});
 const legacy=db.legacyText();assert.equal(m.has(KEY),false);
 db.replace(legacy);
 assert.deepEqual(db.get(a),JSON.parse(s[OLD+a]));assert.equal(db.get('last'),b);
 assert.equal(db.get(c).n,99);assert.equal(db.get(b).note,'导数');
 const snapshot=[...m];assert.equal(load().exportText(),db.exportText());assert.deepEqual([...m],snapshot);
 db.update(a,{note:'修改'});assert.equal(load().get(a).note,'修改');
 for(const [k,v] of Object.entries(s))assert.equal(m.get(k),v);
});
test('坏字段只跳过异常值，不写回旧记录',()=>{
 const {load,m}=fixture({[OLD+a]:'{"note":"你好","n":999,"post":7}',[OLD+b]:'{',[OLD+c]:'{"version":8}'});
 const db=load(),snapshot=db.legacyText();assert.ok(db.status().notice);
 assert.equal(m.has(KEY),false);db.replace(snapshot);assert.deepEqual(db.get(a),{note:'你好'});
 assert.equal(db.get(c),undefined);assert.equal(m.get(OLD+b),'{');
});
test('当前版本损坏或来自未来时停止覆盖',()=>{
 for(const raw of ['{','{"version":2}','null']){
  const {load,m}=fixture({[KEY]:raw});const db=load();
  assert.equal(db.unreadableText(),raw);
  assert.equal(db.visit(a),false);assert.equal(m.get(KEY),raw);assert.ok(db.status().locked);
 }
});
test('拒绝存储时仍可答题和导出',()=>{
 const db=create(courses,()=>{throw Error()});db.visit(a);db.answer(a,'post',0);
 assert.equal(db.status().saved,false);assert.equal(JSON.parse(db.exportText()).lessons[a].post,0);
});
test('读取中断不得部分迁移',()=>{
 const {load,m,disk}=fixture({[OLD+a]:'{"post":0}'});
 const get=disk.getItem;disk.getItem=k=>{if(k===OLD+b)throw Error();return get(k)};
 const db=load();assert.throws(()=>db.legacyText());assert.equal(m.has(KEY),false);
 assert.equal(db.visit(b),true);assert.equal(m.get(OLD+a),'{"post":0}');
});
test('配额不足保留内存数据，恢复后可重试',()=>{
 const {load,disk}=fixture();const db=load(),set=disk.setItem;
 disk.setItem=()=>{throw Error()};assert.equal(db.update(a,{note:'草稿'}),false);
 assert.equal(db.get(a).note,'草稿');disk.setItem=set;assert.equal(db.visit(a),true);
 assert.equal(load().get(a).note,'草稿');
});
test('多标签页冲突不覆盖另一页',()=>{
 const {load}=fixture(),x=load(),y=load();x.visit(a);assert.equal(y.visit(b),false);
 assert.ok(y.status().locked);assert.equal(load().get('last'),a);
});
test('预测、独立作答、重练历史互不替代',()=>{
 const {load}=fixture(),db=load();db.visit(a);db.answer(a,'pre',0);db.answer(a,'post',1);db.answer(a,'post',0,true);
 db.update(a,{scroll:230});assert.deepEqual(load().get(a).events.map(e=>[e.kind,e.choice,e.review]),[['pre',0,false],['post',1,false],['post',0,true]]);
});
test('备份预览无写入，覆盖后可撤销',()=>{
 const {load,m}=fixture(),db=load();db.visit(a);db.update(a,{note:'中文'});const file=db.exportText();
 db.visit(b);const prior=db.exportText();assert.deepEqual(db.preview(file),{count:1,conflicts:1,removed:1});assert.equal(db.exportText(),prior);
 db.replace(file);assert.equal(load().exportText(),file);assert.ok(JSON.parse(m.get(KEY)).previous);db.undo();assert.equal(load().exportText(),prior);
});
test('拒绝未知课号、错误版本、越界与损坏备份',()=>{
 const {load,m}=fixture(),db=load();db.visit(a);const before=m.get(KEY);
 for(const fields of [{version:2},{lessons:{foreign:{}}},{lessons:{[a]:{n:99}}},{goal:0},{lessons:{[a]:{events:[null]}}}]){
  assert.throws(()=>db.replace(JSON.stringify({...db.data(),...fields})));
 }
 assert.throws(()=>db.replace('{'));assert.equal(m.get(KEY),before);assert.equal(JSON.parse(m.get(KEY)).previous,null);
});
test('导入和撤销发生配额异常时，两份有效记录字节不变',()=>{
 const {load,disk,m}=fixture(),db=load();db.update(a,{note:'甲'});const first=db.exportText();
 db.update(a,{note:'乙'});const second=db.exportText();db.replace(first);
 const before=m.get(KEY),attempts=[];
 const write=disk.setItem;disk.setItem=(k,v)=>{attempts.push(k);throw Error('QuotaExceededError')};
 assert.throws(()=>db.replace(second));assert.throws(()=>db.undo());
 assert.deepEqual(attempts,[KEY,KEY]);
 assert.equal(m.get(KEY),before);assert.equal(load().exportText(),first);assert.equal(load().canUndo(),true);
 disk.setItem=write;const reopened=load();reopened.undo();assert.equal(load().exportText(),second);
 assert.equal(JSON.parse(m.get(KEY)).previous.lessons[a].note,'甲');
});
test('现有 V4 快照须明确导入，恢复操作不会访问或删改原键',()=>{
 const iv=JSON.stringify({format:'landau-iv',version:1,last:a,lessons:{[a]:{note:'第四版',post:0}},goal:5});
 const {load,m,disk}=fixture({[IV]:iv});
 const reads=[],read=disk.getItem;disk.getItem=k=>{reads.push(k);return read(k)};
 const db=load();assert.deepEqual(reads,[KEY]);assert.equal(m.has(KEY),false);
 db.preview(db.legacyText());assert.equal(m.has(KEY),false);assert.equal(db.get(a),undefined);
 db.replace(iv);assert.equal(load().get(a).note,'第四版');assert.equal(JSON.parse(db.exportText()).format,'landau-v5');
 db.undo();assert.equal(load().get(a),undefined);assert.equal(m.get(IV),iv);
});
require('../v4/center.js');
const {summary}=globalThis.LandauCenter;
const start=+new Date(2026,11,14,12,0,0),day=86400000;
const meta=courses.map(c=>({...c,right:0}));
test('预测计入活跃天数，不计错题或独立正确率',()=>{
 const db=fixture().load();db.answer(a,'pre',2,false,start);
 const v=summary(meta,db.data(),start);assert.equal(v.attempts,0);assert.equal(v.rows[0].mistakes,0);assert.equal(v.days.size,1);assert.equal(v.due,0);
});
test('保留重练前的错误，立即订正不算延迟复测',()=>{
 const db=fixture().load();db.answer(a,'post',1,false,start);
 assert.equal(summary(meta,db.data(),start).due,1);
 db.answer(a,'post',0,true,start+10);
 const v=summary(meta,db.data(),start+10);
 assert.equal(v.rows[0].mistakes,1);assert.equal(v.rows[0].delayed,false);
 assert.equal(v.correct,0);assert.equal(v.retries,1);assert.equal(v.due,0);
 assert.equal(summary(meta,db.data(),start+day+10).due,1);
});
test('24 小时后通过重练，7 天后再提醒',()=>{
 const db=fixture().load();db.answer(a,'post',0,false,start);db.answer(a,'post',0,true,start+day);
 const data=db.data();assert.equal(summary(meta,data,start+day).rows[0].delayed,true);
 assert.equal(summary(meta,data,start+8*day-1).due,0);assert.equal(summary(meta,data,start+8*day).due,1);
});
test('周一换周，去重活跃日，未来记录不计本周统计',()=>{
 const db=fixture().load();db.answer(a,'post',0,false,start-day);db.answer(a,'post',0,false,start);
 db.answer(c,'post',2,false,start+20);db.answer(b,'post',1,false,start+day);
 const v=summary(meta,db.data(),start+100);assert.equal(v.attempts,2);assert.equal(v.correct,1);assert.equal(v.days.size,1);
 assert.equal(summary(meta,db.data(),start+8*day).attempts,0);
});
test('收藏、自评、目标和中文笔记可导出恢复',()=>{
 const db=fixture().load();db.update(a,{favorite:true,self:'理解',note:'<b>笔记</b>'});db.goal(5);
 const other=fixture().load();other.replace(db.exportText());assert.deepEqual(other.data(),db.data());assert.throws(()=>other.goal(8));
});
test('笔记原句与索引零可以随备份恢复，异常坐标拒绝写入',()=>{
 const db=fixture().load(),noteAnchor={index:0,quote:'把向右定为正方向。'};
 db.update(a,{note:'方向',noteAnchor,noteStep:0});
 const other=fixture().load();other.replace(db.exportText());
 assert.deepEqual(other.get(a).noteAnchor,noteAnchor);
 assert.throws(()=>other.update(a,{noteAnchor:{index:-1,quote:'异常'}}));
 assert.equal(other.get(a).noteStep,0);
});
