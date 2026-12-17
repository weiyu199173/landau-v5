'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'../..');
const html=(v,k)=>fs.readFileSync(path.join(root,'vol'+v,'L'+(v-1)+'-'+k+'.html'),'utf8');
const card=(v,k,f)=>{
 const fn=path.join(root,'data/formulas','vol0'+v,'L'+(v-1)+'-'+k+'.js'), context={window:{}};
 vm.runInNewContext(fs.readFileSync(fn,'utf8'),context,{timeout:500});
 return context.window.LANDAU_FORMULA_CARDS.find(c=>c.id.endsWith('/'+f));
};
const near=(x,y,e=1e-10)=>a.ok(Math.abs(x-y)<=e, String(x)+' vs '+String(y));
test('V4: unit-area box average and continuous Green junction cards carry the independent values',()=>{
 const f=card(4,'18','f02').example, u=.4, e=.001;
 const average=((u+e)**3-(u-e)**3)/(3*2*e);
 near(f.calc[1].value,average);
 near(f.expected,average-u*u);
 const g=card(4,'18','f04').example, x=.3, L=1, left=(L-x)/L, right=-x/L;
 near(g.calc[0].value,left*x);
 near(g.calc[1].value,-right*(L-x));
 near(g.expected,0);near(right-left,-1);
});
test('V4: rectangular response joins continuously, and a positive velocity Hessian does not force least action',()=>{
 const src=html(4,'09');
 a.match(src,/1-\\mathrm e\^\{-1\}\)\\mathrm e\^\{-\(t-1\)\}/);
 near(1-Math.exp(-1),(Math.E-1)*Math.exp(-1));
 const T=2*Math.PI, omega=1, variation=T/2*((Math.PI/T)**2-omega**2);
 a.ok(variation<0);
 a.match(html(4,'22'),/长于半周期/);
});
test('V5: rest-frame train length and a proper acceleration limit are separate frame calculations',()=>{
 const b=.6,c=3e8,L0=300,g=1/Math.sqrt(1-b*b),L=L0/g;
 near(g*b*L/c,.6e-6);near(g*b*L0/c,.75e-6);
 a.match(html(5,'02'),/240\\,\\mathrm m/);
 for(const t of [-3,3]){
  const a0=1e-8,x=Math.sqrt(t*t+a0*a0)-a0;
  near(x,Math.abs(t),2e-8);
 }
 a.match(html(5,'13'),/c\|t\|/);
});
test('V5: causal slope, temporal gauge compatibility and global exactness are not interchangeable conditions',()=>{
 const fluid=html(5,'22');
 a.match(fluid,/partial p\/\\partial\\rho/);
 a.match(fluid,/\\mathbf v\\cdot\\nabla p/);
 a.match(html(5,'16'),/时间规范和洛伦兹规范同时强加/);
 a.match(html(5,'18'),/单连通不够/);
 a.match(card(5,'20','f11').reading,/零尘/);
});
test('V6: orthogonal round trips cancel first order; sample radiation pressure arithmetic preserves amplitude vs average',()=>{
 const b=1e-4,L=10,c=3e8,lambda=500e-9;
 const dt=2*L/c*(1/(1-b*b)-1/Math.sqrt(1-b*b));
 near(2*dt*c/lambda,.4,1e-7);
 const E0=100, expected=E0*E0/(8*Math.PI);
 near(expected,397.88735772973837);
 a.match(html(6,'09'),/一阶项在往返时抵消/);
 a.match(html(6,'21'),/3\.98\\times10\^2/);
});
test('V6: motion Jacobian and near-field endpoint accounting are explicit in both original exercise and formula card',()=>{
 const src=html(6,'17'), b=.6;
 near(1/(1-b),2.5);
 a.match(src,/点源的推迟时间 Jacobian/);
 a.match(card(6,'17','f04').reading,/1−n·β/);
 const tau=1,t1=0,t2=2,x=t=>Math.exp(t/tau);
 const a2dt=(x(t2)**2-x(t1)**2)/2, endpoint=x(t2)**2-x(t1)**2;
 near(a2dt,-a2dt+endpoint);
 a.match(html(6,'22'),/Schott 项/);
 a.match(card(6,'22','f02').reading,/近场能量/);
});
test('V4: all five statement-form quadrature examples agree with orthogonality and analytic norms',()=>{
 const mid=(f,lo,hi,n)=>{let out=0;const dx=(hi-lo)/n;for(let i=0;i<n;i++)out+=dx*f(lo+(i+.5)*dx);return out;};
 const sample=[
  [card(4,'07','f01').example.calc[0],mid(x=>Math.cos(2*x)*Math.cos(5*x),-Math.PI,Math.PI,2500),0],
  [card(4,'07','f01').example.calc[1],mid(x=>Math.sin(2*x)*Math.cos(5*x),-Math.PI,Math.PI,2500),0],
  [card(4,'07','f01').example.calc[2],mid(x=>Math.cos(3*x)**2,-Math.PI,Math.PI,2500),Math.PI],
  [card(4,'15','f10').example.calc[1],mid(x=>Math.sin(2*Math.PI*x)**2,0,.5,2500),.25],
  [card(4,'15','f10').example.calc[2],mid(x=>Math.sin(2*Math.PI*x)*Math.sin(4*Math.PI*x),0,.5,2500),0],
 ];
 for(const [record,actual,expected] of sample){near(actual,expected);a.ok(Math.abs(record.value-expected)<=record.tol+1e-14);}
});
