'use strict';
const {readFileSync}=require('node:fs'),{join}=require('node:path'),{runInNewContext}=require('node:vm');
const assert=require('node:assert/strict'),test=require('node:test');
const read=file=>readFileSync(join(__dirname,'..',file),'utf8');
const scope={};
runInNewContext(read('v5/experience.js'),scope,{filename:'v5/experience.js'});
const {amplitude,decode,encode}=scope.LandauExperience;
test('V5 wave: fully cancel only at equal amplitudes in antiphase; preserve the residual',()=>{
 const close=(x,y)=>assert.ok(Math.abs(x-y)<1e-12,x+' != '+y);
 close(amplitude(180,100),0);
 close(amplitude(180,50),.5);
 close(amplitude(0,100),2);
 close(amplitude(360,50),1.5);
 close(amplitude(90,50),Math.sqrt(1.25));
 close(amplitude(0,0),1);
});
test('V5 wave: share and classroom states encode only model version and two bounded parameters',()=>{
 for(const kind of ['share','course'])for(const phase of [0,45,90,180,360])for(const ratio of [0,33,50,100]){
  const state={phase,ratio,note:'private',answer:2};
  const link=encode(state,kind),data=decode(link,kind);
  assert.doesNotMatch(link,/private|answer|\?/);
  assert.deepEqual(Object.keys(data).sort(),['phase','ratio']);
  assert.equal(data.phase,phase);assert.equal(data.ratio,ratio);
 }
 for(const hash of ['#waves/v2-1-2','#waves/v1-361-10','#waves/v1-10-101','#waves/v1-10-40-record','#L4-15/wave-v1-10-20','#L0-15/wave-v1-10-20?note=abc'])
  assert.equal(decode(hash,hash.startsWith('#L')?'course':'share'),null);
});
test('V5 wave: home has native wave text and all eight volume links independent of scripts',()=>{
 const html=read('index.html');
 assert.match(html,/<a id="waveEnter" href="sample\/L0-15\.html"/);
 const books=html.match(/<div id="volumes"[^>]*>([\s\S]*?)<\/div>/)[1];
 assert.deepEqual([...books.matchAll(/\bhref="([^"]+)"/g)].map(m=>m[1]),['sample',...Array.from({length:7},(_,i)=>'vol'+(i+2))].map(s=>s+'/index.html'));
 assert.match(html,/<noscript>[^]*?0\.50 A/);
});
