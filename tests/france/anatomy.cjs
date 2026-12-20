// Check body proportions in the same coordinate frame used by the game.
// Height includes the helmet and boots. These broad bounds flag rig errors.
// A non-wrist grip is an attachment, not a forearm landmark.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const root = process.argv[2];
const base = root + '/wc2-static/imported/';
const manifest = require(base + 'batch_manifest.json');
global.window = global;
global.BABYLON = require(root + '/Code/babylon.js');
require(root + '/Code/infantry_data.js');
require(root + '/Code/infantry.js');

const sub = (a,b) => a.map((x,i)=>x-b[i]);
const len = v => Math.hypot(...v);
const dist = (a,b) => len(sub(a,b));
const point = (m,p) => [0,4,8].map(i=>m[i]*p[0]+m[i+1]*p[1]+m[i+2]*p[2]+m[i+3]);
const bend = (a,b,c) => {
  const x=sub(b,a), y=sub(c,b);
  const cos=x.reduce((s,n,i)=>s+n*y[i],0)/(len(x)*len(y));
  return Math.acos(Math.max(-1,Math.min(1,cos)))*180/Math.PI;
};
function check(value,lower,upper,label) {
  assert(value>=lower && value<=upper, label+' '+value+' outside ['+lower+', '+upper+']');
}
function getHeight(info) {
  const buf=fs.readFileSync(base+info.bin);
  let offset=16, top=-Infinity, bottom=Infinity;
  for(let part=0;part<info.parts;part++){
    const width=buf.readUInt16LE(offset+2), count=buf.readUInt32LE(offset+4);
    const indices=buf.readUInt32LE(offset+8);
    offset=(offset+12+buf.readUInt16LE(offset)+3)&~3;
    for(let i=0;i<count;i++){
      const y=buf.readFloatLE(offset+12*i+4);
      top=Math.max(top,y);bottom=Math.min(bottom,y);
    }
    offset+=count*48+indices*width;
  }
  assert.equal(offset,buf.length);
  return top-bottom;
}
const calibratedWrists = new Set(['de','gb','*','ru','am','cn','ja']);
const ranges = {};
for(const [country,file] of Object.entries(manifest.mapping.infantry)){
  const r=WC2InfantryData[file], model=manifest.models[file];
  const H=getHeight(model);
  for(const info of model.lods.slice(1))check(getHeight(info)/H,.96,1.04,country+' LOD height');
  const local=p=>r.generic?[-p[2],p[1],p[0]]:p;
  const lengths=[];
  const isWrist=calibratedWrists.has(country);
  check(dist(...r.shoulders)/H,.155,.24,country+' shoulder joint separation');
  const hipSpan=dist(r.legs[0][0],r.legs[1][0])/H;
  check(hipSpan,.07,.15,country+' hip joint separation');
  for(let i=0;i<2;i++){
    const [hip,knee,ankle]=r.legs[i];
    const s=r.shoulders[i], e=r.elbows[i], h=r.hands[i];
    const upper=dist(s,e),lower=dist(e,h),thigh=dist(hip,knee),shin=dist(knee,ankle);
    lengths.push([upper,lower,thigh,shin]);
    assert(ankle[1]<knee[1]&&knee[1]<hip[1]&&hip[1]<r.waist[1]&&
      r.waist[1]<s[1]&&s[1]<r.neck[1],country+' joint order');
    check(s[1]/H,.74,.84,country+' shoulder height');
    check(hip[1]/H,.46,.56,country+' hip height');
    check(upper/H,.145,.20,country+' upper arm');
    if(isWrist)check(lower/upper,.74,.91,country+' forearm / upper arm');
    check(thigh/H,.205,.275,country+' thigh');
    check(shin/H,.18,.245,country+' shin');
    check(shin/thigh,.80,1.06,country+' shin / thigh');
  }
  for(let i=0;i<4;i++){
    const [a,b]=lengths.map(row=>row[i]);
    check(Math.abs(a-b)/Math.max(a,b),0,(i===1 && !isWrist) ? .06 : .035,country+' left/right '+i);
  }
  let elbow=0,kneeBend=0,stretch=0,clavicle=0;
  for(const action of ['idle','run','walk','fire','victory','death','hit']){
    for(let frame=0;frame<=120;frame++){
      const t=frame/120;
      const matrices=WC2Infantry.pose(r,{action,t,time:t,phase:t,walk:action==='walk',
        blend:action==='walk'||action==='run'?1:0});
      for(let i=0;i<2;i++){
        const at=(j,p)=>point(matrices[j],local(p));
        const j=6+4*i,k=14+4*i;
        const shoulder=at(j,r.shoulders[i]),el=at(j,r.elbows[i]);
        const wrist=at(j+1,r.hands[i]);
        const [hip,knee,ankle]=r.legs[i].map((v,b)=>at(k+b,v));
        const measured=[dist(shoulder,el),dist(el,wrist),dist(hip,knee),dist(knee,ankle)];
        for(let n=0;n<4;n++)stretch=Math.max(stretch,Math.abs(measured[n]/lengths[i][n]-1));
        elbow=Math.max(elbow,bend(shoulder,el,wrist));
        kneeBend=Math.max(kneeBend,bend(hip,knee,ankle));
        clavicle=Math.max(clavicle,dist(shoulder,at(2,r.shoulders[i]))/H);
        if(isWrist)check(dist(wrist,at(j+2,r.hands[i])),0,.00001,country+' wrist contact');
      }
    }
  }
  check(stretch,0,.015,country+' segment length drift');
  check(elbow,0,155,country+' elbow flexion');
  check(kneeBend,0,155,country+' knee flexion');
  check(clavicle,0,.05,country+' shoulder travel');
  ranges[country]={height:H,segments:lengths,elbow,kneeBend,stretch,clavicle};
  console.log(country,'peak flexion',elbow.toFixed(1),kneeBend.toFixed(1),'length drift',stretch.toFixed(6),'shoulder',clavicle.toFixed(4));
}
assert.equal(Object.keys(ranges).length,8);
