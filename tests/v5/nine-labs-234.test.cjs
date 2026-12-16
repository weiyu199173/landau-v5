const a = require('node:assert/strict');
const f = require('../../v5/nine-labs-234.js');
const near = (x,y,e=1e-9) => a.ok(Math.abs(x-y)<=e, x+' != '+y);
for (const h of [-1.5,-1,-0.05,0,0.05,1.5]) {
  const s=f.secant(h);
  a.equal(s.tangent,2);
  if (h===0) a.equal(s.slope,null);
  else near(s.slope,(s.y1-s.y0)/h);
}
for (const p of [.03,.1,.24]) {
  const o=f.sweptOrbit(p);
  near(o.near.area, o.far.area);
  near(o.near.area, Math.PI*.8*p);
  a.ok(o.near.angularSweep > o.far.angularSweep);
  // Numerically measure the sector on the plotted sampled path independently.
  for (const sector of [o.near,o.far]) {
    const polygonArea=sector.sample.slice(1).reduce((s,v,i)=>{
      const u=sector.sample[i]; return s+u.x*v.y-u.y*v.x;
    },0)/2;
    near(polygonArea, sector.area, .0002);
    for (const c of sector.sample) near(((c.x+.6)/1)**2+(c.y/.8)**2,1);
  }
}
near(f.partialSquare(0,20),0);
near(f.squareStats(1).peak, 4/Math.PI);
near(f.squareStats(20).overshootOfJump,.08959,.0002);
for (const n of [1,2,4,8,20]) {
  const s=f.squareStats(n);
  a.equal(s.last,2*n-1);
  a.ok(s.peak>1 && s.peak>f.partialSquare(s.firstPeakAt*.99,n));
  a.ok(s.peak>f.partialSquare(s.firstPeakAt*1.01,n));
}
console.log('Secant, Kepler-sector, and Gibbs numeric fixtures passed');
