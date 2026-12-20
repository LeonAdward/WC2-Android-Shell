// Exercise the installed greatcoat infantry boots with the game's own bone palette.
const fs=require('node:fs'), assert=require('node:assert/strict');
const root=process.argv[2], base=root+'/wc2-static/imported/';
global.window=global;
global.BABYLON=require(root+'/Code/babylon.js');
require(root+'/Code/infantry_data.js');
require(root+'/Code/infantry.js');
const m=require(base+'batch_manifest.json'), key=m.mapping.infantry[process.argv[3]||'fr'];
const model=m.models[key], rig=WC2InfantryData[key];
const shortJacket=['am','cn','ja'].includes(process.argv[3]);
const british=key===m.mapping.infantry.gb;assert(rig.generic||shortJacket||british||rig.fieldTail);
assert.deepEqual(Object.keys(WC2InfantryData).filter(k=>WC2InfantryData[k].fieldTail).sort(),
 [m.mapping.infantry.fr,m.mapping.infantry.de].sort());
const poses=Array.from({length:101},(_,i)=>WC2Infantry.pose(rig,{phase:i/100,blend:1}));
for(const info of [model,...model.lods.slice(1)]){
 const buf=fs.readFileSync(base+info.bin);
 const n=buf.readUInt32LE(20), start=(28+buf.readUInt16LE(16)+3)&~3;
 const boots=[[],[]], tails=[0,0];
 for(let i=0;i<n;i++){
  const p=Array.from({length:3},(_,j)=>buf.readFloatLE(start+12*i+4*j));
  const weights=[];
  for(let j=0;j<4;j++){
   const v=buf.readFloatLE(start+32*n+16*i+4*j)%64;
   const id=Math.floor(v/2), w=v-2*id;
   if(w>0)weights.push({id,w});
   if(w>.65&&(id===22||id===23))tails[id-22]++;
  }
  if(british && p[1]<.09){
   const own=p[2]<0?14:18;
   assert(weights.every(({id})=>id>=own+1&&id<=own+3),info.bin+' cross-leg boot weight');
  }
  if(p[1]>=.09)continue;
  for(let s=0;s<2;s++){
   const leg=16+4*s;
   if(weights.reduce((a,{id,w})=>a+((id===leg||id===leg+1)?w:0),0)>.4)
    boots[s].push({p,weights});
  }
 }
 for(const [s,boot] of boots.entries()){
  assert((rig.generic||shortJacket||british||tails[s]>0) && boot.length>0);
  const heights=poses.map(pose=>Math.min(...boot.map(({p,weights})=>
   weights.reduce((a,{id,w})=>{
    const b=pose[id];
    return a+w*(b[4]*p[0]+b[5]*p[1]+b[6]*p[2]+b[7]);
   },0))));
  const low=Math.min(...heights), high=Math.max(...heights);
  console.log(info.bin,s,boot.length,low,high);
  assert(low>=-.001 && low<.002 && high>.10 && high<((british||shortJacket||rig.generic)?.18:.16));
  assert(Math.abs(heights[0]-heights.at(-1))<.001);
 }
}
