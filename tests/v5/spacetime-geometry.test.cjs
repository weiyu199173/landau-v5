'use strict';
const test=require('node:test'), assert=require('node:assert/strict');
const sphere=require('../../v5/spacetime/geometry.js');
function near(a,b){assert.ok(Math.abs(a-b)<1e-9,`${a} != ${b}`)}
test('quarter circle on an ideal sphere has independent arc and chord',()=>{
 const d=sphere.sample(0,{radius:1,separation:90});
 near(d.metrics[2].value,Math.PI/2);near(d.metrics[3].value,Math.SQRT2);
});
test('turning time changes traversed path, not the length of either route',()=>{
 const a=sphere.sample(0,{radius:8,separation:90});
 const b=sphere.sample(3,{radius:8,separation:90});
 const c=sphere.sample(6,{radius:8,separation:90});
 assert.deepEqual(a.metrics.slice(0,4),b.metrics.slice(0,4));
 assert.deepEqual(b.metrics.slice(0,4),c.metrics.slice(0,4));
 near(b.metrics[4].value,2*Math.PI);near(c.metrics[4].value,4*Math.PI);
 assert.equal(c.events.length,1);
});
test('geometric markers lie on the sphere, not on the measurement chord',()=>{
 for(let t=0;t<=12;t+=.2){
  const d=sphere.sample(t,{radius:6000,separation:105});
  for(const p of d.points)near(Math.hypot(...p.at),1);
  assert.ok(d.metrics[2].value>d.metrics[3].value);
  assert.ok(d.metrics[4].value<=d.metrics[2].value);
 }
});
