'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),test=require('node:test'),assert=require('node:assert/strict');
const scope={};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../../v5/spacetime/player.js'),'utf8'),scope);
const {project,bounds,describe,sceneParts}=scope.LandauSpacetime;
const c=(a,b)=>assert.ok(Math.abs(a-b)<1e-12,a+' is not '+b);
test('player projects genuine XYZ coordinates without modifying inputs or sample',()=>{
 const sample={lines:[{points:[[0,0,0],[2,0,0]]}],points:[{at:[0,0,2],label:'深度'}],metrics:[{label:'距离',value:2,unit:'m'}]};
 const frame=sceneParts(sample),strong={min:[-2,-2,-2],max:[2,2,2]},fit=bounds(frame,strong);
 const view={mode:'perspective',yaw:0,pitch:0,zoom:1},front=project([0,0,2],view,fit,600,400);
 c(front[0],300);
 const orbit=project([0,0,2],{...view,yaw:90},fit,600,400);
 assert.notEqual(orbit[0],front[0]);assert.equal(frame.metrics[0].value,2);assert.deepEqual(sample.points[0].at,[0,0,2]);
 c(project([0,0,-2],{...view,mode:'front'},fit,600,400)[0],300);
});
test('player model schema supports nanoseconds without converting the physics to display time',()=>{
 const model={duration:280e-9,step:1e-9,timeDisplayScale:1e9,sample:(t)=>({metrics:[{value:t*1e9}]})};
 const z=describe(model);assert.equal(z.duration,280e-9);assert.equal(z.step,1e-9);
 assert.ok(Math.abs(model.sample(z.duration).metrics[0].value-280)<1e-11);
 assert.throws(()=>describe({duration:1,step:0,sample:()=>null}),/模型时间/);
 assert.throws(()=>describe({duration:1,step:.1,sample:()=>null,params:[{id:'amp',min:1,max:2,step:.1,value:3}]}),/物理参数/);
});
test('player preserves explicit numeric fallback when the scene has no geometry',()=>{
 const frame=sceneParts({metrics:[{label:'间隔',value:3,unit:'s'}],points:[{at:[0,Infinity,0]}],events:['回波已到']});
 assert.equal(frame.points.length,0);assert.equal(frame.metrics[0].value,3);assert.equal(frame.events[0],'回波已到');assert.ok(bounds(frame).radius>0);
});
