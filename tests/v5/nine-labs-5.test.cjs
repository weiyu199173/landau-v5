'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {sample}=require('../../v5/nine-labs-5.js');
test('opposed flashes share a coordinate time only in the lab frame',()=>{
 assert.equal(sample(0).order,'两次同时');
 const a=sample(.6),b=sample(-.6);
 assert.ok(Math.abs(a.left-2.25)<1e-12);
 assert.ok(Math.abs(a.right+2.25)<1e-12);
 assert.equal(a.right,b.left);assert.equal(a.left,b.right);assert.equal(b.order,'左侧先发生');
});
