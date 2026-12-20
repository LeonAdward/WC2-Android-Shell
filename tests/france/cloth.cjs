// Flat-ground coat-to-trouser crossings on the installed greatcoat geometry.
const fs=require('node:fs'), assert=require('node:assert/strict');
const root=process.argv[2], base=root+'/wc2-static/imported/';
global.window=global;
global.BABYLON=require(root+'/Code/babylon.js');
require(root+'/Code/infantry_data.js');
require(root+'/Code/infantry.js');
const m=require(base+'batch_manifest.json'), key=m.mapping.infantry[process.argv[3]||'fr'];
const model=m.models[key], rig=WC2InfantryData[key];
const shortJacket=rig.generic||['gb','ru','am','cn','ja'].includes(process.argv[3]);assert(shortJacket||rig.fieldTail);
const cycle=(n,blend,walk=false)=>Array.from({length:n},(_,i)=>({phase:i/n,blend,walk}));
const samples=[{},...cycle(64,1),...cycle(32,1,true),
 ...Array.from({length:9},(_,i)=>cycle(32,(i+1)/10)).flat()];
const poses=samples.map(o=>WC2Infantry.pose(rig,o));
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
// A strict edge crossing excludes tangency and coplanar contact.
function crosses([a,b,c],tri){
 const e=sub(b,a), f=sub(c,a);
 for(let i=0;i<3;i++){
  const v=tri[i], d=sub(tri[(i+1)%3],v);
  const p=cross(d,f), det=dot(e,p);
  if(Math.abs(det)<1e-13)continue;
  const s=sub(v,a), u=dot(s,p)/det;
  if(u<0||u>1)continue;
  const q=cross(s,e), w=dot(d,q)/det;
  if(w<0||u+w>1)continue;
  const t=dot(f,q)/det;
  if(t>0&&t<1)return true;
 }
 return false;
}
function bounds([a,b,c]){
 return [Math.min(a[0],b[0],c[0]),Math.min(a[1],b[1],c[1]),Math.min(a[2],b[2],c[2]),
  Math.max(a[0],b[0],c[0]),Math.max(a[1],b[1],c[1]),Math.max(a[2],b[2],c[2])];
}
function skin({p,weights},pose){
 const v=[0,0,0];
 for(const [id,w] of weights){
  const b=pose[id];
  for(let i=0;i<3;i++){
   const j=i*4;
   v[i]+=w*(b[j]*p[0]+b[j+1]*p[1]+b[j+2]*p[2]+b[j+3]);
  }
 }
 return v;
}
const motions=[{},...cycle(120,1),...cycle(48,1,true),...['fire','hit','victory','death'].flatMap(
 action=>Array.from({length:action==='fire'?61:13},(_,i)=>({action,t:i/(action==='fire'?60:12)})))];
const german=key===m.mapping.infantry.de;
const legMotions=[...motions,...samples,...[-.12,.12].flatMap(slope=>
 cycle(80,1).map(o=>({...o,slope,ground:(x,z)=>x*slope+.05*z})))];
function inspectShell(name,faces,options,minFaces){
 assert(faces.length>=minFaces);
 const verts=new Set(faces.flat());
 for(const opt of options){
  const pose=WC2Infantry.pose(rig,opt);
  for(const v of verts)v.skinned=skin(v,pose);
  const sorted=faces.map(f=>{
   const tri=f.map(v=>v.skinned);
   return {tri,b:bounds(tri),ids:f.map(v=>v.id)};
  }).sort((x,y)=>x.b[0]-y.b[0]);
  for(let i=0;i<sorted.length;i++){
   const {tri,b,ids}=sorted[i];
   for(let j=i+1;j<sorted.length;j++){
    const {tri:other,b:t,ids:keys}=sorted[j];
    if(t[0]>b[3])break;
    if(b[1]>t[4]||b[2]>t[5]||t[1]>b[4]||t[2]>b[5])continue;
    if(ids.some(id=>keys.includes(id)))continue;
    if(crosses(tri,other)||crosses(other,tri))throw Error(name+' self-intersection '+JSON.stringify(opt));
   }
  }
 }
 console.log(name,'faces',faces.length,'passed',options.length,'poses');
}
for(const info of [model,...model.lods.slice(1)]){
 const buf=fs.readFileSync(base+info.bin), n=buf.readUInt32LE(20);
 const start=(28+buf.readUInt16LE(16)+3)&~3;
 assert.equal(buf.readUInt16LE(18),2);
 const vertices=Array.from({length:n},(_,i)=>{
  const p=Array.from({length:3},(_,j)=>buf.readFloatLE(start+12*i+4*j));
  const raw=Array.from({length:4},(_,j)=>buf.readFloatLE(start+32*n+16*i+4*j)%64);
  const ids=raw.map(x=>Math.floor(x/2)), sum=raw.reduce((a,x)=>a+x%2,0);
  const weights=ids.map((id,k)=>[id,(raw[k]%2)/sum]).filter(v=>v[1]);
  const coat=ids[0]===0 && [14,18].includes(ids[1]) && ids[2]>=22;
  const leg=weights.reduce((a,[id,w])=>a+(id>=14&&id<=21?w:0),0);
  const arm=[6,10].find(k=>raw[2]===0&&raw[3]===0&&(
    (ids[0]===k&&[k-1,k+1].includes(ids[1]))||(ids[0]===k+1&&ids[1]===k+2)));
  const pant=german&&!coat&&[14,18].includes(ids[0])&&ids[1]===ids[0]+1?ids[0]:0;
  return {p,weights,coat,leg,arm,pant,id:p.join(',')};
 });
 const coat=[], legs=[], sleeves={6:[],10:[]},pantLegs={14:[],18:[]};
 for(let i=0;i<buf.readUInt32LE(24);i+=3){
  const face=[0,1,2].map(j=>vertices[buf.readUInt16LE(start+48*n+2*(i+j))]);
  if(face[0].arm && face.every(v=>v.arm===face[0].arm))sleeves[face[0].arm].push(face);
  if(face[0].pant && face.every(v=>v.pant===face[0].pant))pantLegs[face[0].pant].push(face);
  if(face.every(v=>v.coat))coat.push(face);
  else if(face.every(v=>!v.coat)&&face.reduce((a,v)=>a+v.leg,0)>.9&&face.some(v=>v.p[1]>.24))legs.push(face);
 }
 for(const [k,faces] of Object.entries(sleeves))inspectShell(info.bin+' sleeve '+k,faces,motions,(shortJacket||german)?100:121);
 if(german)for(const [k,faces] of Object.entries(pantLegs))inspectShell(info.bin+' trouser leg '+k,faces,legMotions,50);
 if(shortJacket)continue;
 assert(coat.length>=80&&legs.length>20);
 const used=new Set([...coat.flat(),...legs.flat()]);
 const ready=face=>{const tri=face.map(v=>v.skinned);return {tri,b:bounds(tri)}};
 for(const [index,pose] of poses.entries()){
  for(const v of used)v.skinned=skin(v,pose);
  const trousers=legs.map(ready).sort((x,y)=>x.b[0]-y.b[0]);
  for(const face of coat){
   const {tri,b}=ready(face);
   for(const {tri:other,b:t} of trousers){
    if(t[0]>b[3])break;
    if(b[0]>t[3]||b[1]>t[4]||b[2]>t[5]||t[1]>b[4]||t[2]>b[5])continue;
    if(crosses(tri,other)||crosses(other,tri))throw Error(info.bin+' coat intersection '+JSON.stringify(samples[index]));
   }
  }
 }
 console.log(info.bin,coat.length,'coat faces',legs.length,'leg faces, passed',poses.length,'samples');
}
