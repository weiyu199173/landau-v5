'use strict';
const test = require('node:test'), assert = require('node:assert/strict');
const { sphere, tt, mount } = require('../../v5/nine-labs-78.js');
const course = require('../../v5/spacetime/geometry.js');
const close = (x,y) => assert.ok(Math.abs(x-y)<1e-10, x+' ≠ '+y);

test('Vol. 7: standard short great-circle arc and Euclidean chord reproduce textbook values', () => {
  const lab = sphere(4,60);
  close(lab.arc,4*Math.PI/3); close(lab.chord,4);
  close(lab.innerClearance,4*(1-Math.sqrt(3)/2));
  close(sphere(1,90).arc,Math.PI/2); close(sphere(1,90).chord,Math.SQRT2);
});
test('Vol. 7: chord interior leaves sphere and all plotted arc points stay on it', () => {
  for (const a of [20,60,90,140,160]) {
    const lab=sphere(3,a), A=lab.path[0],B=lab.path.at(-1);
    lab.path.forEach(p=>close(Math.hypot(...p),1));
    const middle=A.map((p,i)=>(p+B[i])/2);
    assert.ok(Math.hypot(...middle)<1);
    close(1-Math.hypot(...middle),lab.innerClearance/3);
    assert.ok(lab.arc>lab.chord);
  }
});
test('Vol. 7: compact readings match the existing L6-05 model and scale with radius', () => {
  const small=sphere(1,105),large=sphere(8,105);
  close(large.arc,8*small.arc);close(large.chord,8*small.chord);
  const source=course.sample(0,{radius:8,separation:105});
  close(large.arc,source.metrics[2].value);close(large.chord,source.metrics[3].value);
  assert.deepEqual(small.path,large.path); // Diagram deliberately normalized by R.
});
test('Vol. 8: plus mode stretches x and compresses y with zero first-order diagonal strain', () => {
  const plus=tt('plus',0);
  close(plus.x,.5);close(plus.y,-.5);
  close(plus.diagonal1,0);close(plus.diagonal2,0);close(plus.z,0);
  assert.deepEqual(plus.delta([1,0]),[.5,0,0]);
  assert.deepEqual(plus.delta([0,1]),[0,-.5,0]);
});
test('Vol. 8: cross mode rotates the principal axes by 45°; no longitudinal component', () => {
  const cross=tt('cross',0), s=Math.SQRT1_2;
  close(cross.x,0);close(cross.y,0);
  close(cross.diagonal1,.5);close(cross.diagonal2,-.5);
  const a=cross.delta([s,s]),b=cross.delta([s,-s]);
  close(a[0],s/2);close(a[1],s/2);close(a[2],0);
  close(b[0],-s/2);close(b[1],s/2);close(b[2],0);
});
test('Vol. 8: quarter periods recover the reference ring; half period swaps stretch and compression', () => {
  for(const mode of ['plus','cross']) {
    for(const phase of [90,270]) {
      const s=tt(mode,phase);
      for(const axis of ['x','y','diagonal1','diagonal2','z','plus','cross'])close(s[axis],0);
    }
    const a=tt(mode,35),b=tt(mode,215);
    for (const axis of ['x','y','diagonal1','diagonal2','z']) close(a[axis],-b[axis]);
    close(tt(mode,0).x,tt(mode,360).x);
  }
});
test('Vol. 8: trace-free and transverse for fixed phase sweeps', () => {
  for(let phase=0;phase<=360;phase+=3) for(const mode of ['plus','cross']) {
    const s=tt(mode,phase);
    close(s.x+s.y,0);close(s.diagonal1+s.diagonal2,0);close(s.z,0);
    const [dx,dy,dz]=s.delta([.6,.8]);close(dz,0);
    assert.ok(Math.hypot(dx,dy)<=.5+1e-12);
  }
});

class Element {
  constructor(doc,name) {
    this.ownerDocument=doc;this.nodeName=name;this.attrs={};this.children=[];this.listeners={};this.textContent='';
  }
  setAttribute(k,v){this.attrs[k]=String(v);}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;}
  addEventListener(k,fn){this.listeners[k]=fn;}
  invoke(k){this.listeners[k]();}
  all(){return [this,...this.children.flatMap(c=>c.all())];}
}
test('both real host renderers expose working native range, buttons and readouts without Canvas', () => {
  const doc={
    createElement:name=>new Element(doc,name),createElementNS:(_,name)=>new Element(doc,name),
    querySelectorAll:s=>s.includes('"7"')?[sphereHost]:[ttHost]
  };
  const sphereHost=new Element(doc,'section'),ttHost=new Element(doc,'section');
  mount(doc);mount(doc);
  const outputs=host=>host.all().filter(el=>el.nodeName==='output').map(el=>el.textContent);
  assert.equal(sphereHost.attrs['data-nine-lab-ready'],'true');
  assert.equal(ttHost.attrs['data-nine-lab-ready'],'true');
  assert.deepEqual(outputs(sphereHost),['4.19 km','4.00 km','0.19 km']);
  const native=sphereHost.all().find(el=>el.type==='range');
  native.value=90;native.invoke('input');native.invoke('change');
  assert.deepEqual(outputs(sphereHost),['6.28 km','5.66 km','0.63 km']);
  assert.equal(native.attrs['aria-valuetext'],'90°');
  const before=outputs(sphereHost);
  sphereHost.all().find(el=>el.textContent==='斜看球面').invoke('click');
  assert.deepEqual(outputs(sphereHost),before);
  assert.deepEqual(outputs(ttHost),['+0.50 / −0.50','0.00 / 0.00','不变（0）']);
  const cross=ttHost.all().find(el=>el.textContent==='× 偏振');
  cross.invoke('click');
  assert.equal(cross.attrs['aria-pressed'],'true');
  assert.deepEqual(outputs(ttHost),['0.00 / 0.00','+0.50 / −0.50','不变（0）']);
  const phase=ttHost.all().find(el=>el.type==='range');
  phase.value=90;phase.invoke('input');phase.invoke('change');
  assert.deepEqual(outputs(ttHost),['0.00 / 0.00','0.00 / 0.00','不变（0）']);
});
