// Run as node pose-test.cjs /absolute/path/to/assets
const assert=require('node:assert/strict');
global.window=global;
const code=process.argv[2]+'/Code/';
global.BABYLON=require(code+'babylon.js');
require(code+'infantry_data.js');
require(code+'infantry.js');
const {bones,pose}=WC2Infantry;
const point=(m,p)=>[0,4,8].map(i=>m[i]*p[0]+m[i+1]*p[1]+m[i+2]*p[2]+m[i+3]);
const dist=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
let count=0,maxGap=0,maxError=0;
for(const [name,r] of Object.entries(WC2InfantryData)){
 const local=p=>r.generic?[-p[2],p[1],p[0]]:p;
 for(const action of ['idle','run','walk','fire','hit','death','victory']){
  for(let i=0;i<=60;i++){
   const t=i/60;
   const p=pose(r,{phase:t,time:t,blend:['walk','run'].includes(action)?1:0,walk:action==='walk',action,t,ground:(x,z)=>.07*x-.04*z});
   assert.equal(p.length,bones);
   assert(p.flat().every(Number.isFinite));
   for(const m of p){
    for(const k of [0,4,8]){
     const err=Math.abs(Math.hypot(...m.slice(k,k+3))-1);
     maxError=Math.max(maxError,err);
     assert(err<.0001,name+' invalid basis '+action+' '+t);
    }
   }
   for(let side=0;side<2;side++){
    const arm=side*4+6,leg=side*4+14;
    for(const [a,b,q] of [[arm,arm+1,r.elbows[side]],[arm+1,arm+2,r.hands[side]],
       [leg,leg+1,r.legs[side][1]],[leg+1,leg+2,r.legs[side][2]]]){
     const gap=dist(point(p[a],local(q)),point(p[b],local(q)));
     maxGap=Math.max(gap,maxGap);
     assert(gap<.004,name+' joint gap '+action+' '+t+' '+a+' '+gap);
    }
    if(side!==r.trigger||action!=='fire'||t<.75){
     if(r.staggered&&side!==r.trigger){
      const a=point(p[arm+2],local(r.hands[side])),b=point(p[13],local(r.hands[side]));
      assert(Math.abs(dist(a,b)-.119)<1e-6);
     }else assert.deepEqual(p[arm+2],p[13]);
    }
   }
   count++;
  }
 }
}
console.log({count,maxGap,maxError});

for(const r of Object.values(WC2InfantryData)){
 const local=p=>r.generic?[-p[2],p[1],p[0]]:p;
 const delta=(a,b)=>a.map((v,i)=>v-b[i]);
 const rear=local(r.sight.rear),front=local(r.sight.rear.map((v,i)=>v+r.sight.axis[i]));
 const bore=t=>{const m=pose(r,{action:'fire',t})[13];return delta(point(m,front),point(m,rear));};
 for(const t of [.19,.60]){
  const a=bore(t),len=Math.hypot(...a);
  assert(dist(a.map(x=>x/len),local([1,0,0]))<1e-6);
  assert(bore(t+.045)[1]>.04);
  assert(Math.abs(bore(t+.10)[1])<bore(t+.045)[1]);
 }
}
console.log('PASS two recoil peaks and calibrated bore direction on all 8 rigs');
