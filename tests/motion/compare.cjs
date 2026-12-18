const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const vectors=[],rows=['## Infantry motion · 8 rigs × 4 LODs','','Version | Model | Max boot yaw at stride (°) | Max toe lift (°) | Arm length asymmetry (%) | Elbow gap','---|---|---:|---:|---:|---:'];
const pt=(m,p)=>[0,4,8].map(i=>m[i]*p[0]+m[i+1]*p[1]+m[i+2]*p[2]+m[i+3]);
const diff=(a,b)=>a.map((x,i)=>x-b[i]), dist=(a,b)=>Math.hypot(...diff(a,b));
for(const version of ['before','after']){
 const window={BABYLON:{MaterialPluginBase:class{_enable(){}},Texture:{},Engine:{},RawTexture:{CreateRGBATexture:()=>({})}}};
 for(const f of ['infantry_data','infantry'])vm.runInNewContext(fs.readFileSync(version+'/'+f+'.js','utf8'),{window});
 const sample=require('./'+version+'/samples.json'), rigs=Object.entries(window.WC2InfantryData);
 assert.equal(rigs.length,8);
 const {pose,create}=window.WC2Infantry;
 const rig=create({engine:{getCaps:()=>({textureFloat:true,maxVertexTextureImageUnits:8})}});
 const mat={emissiveColor:{set(){}},ambientColor:{set(){}}};
 rig.attach(mat,rigs[0][0]);
 const uniforms=mat._wc2Skin.getUniforms().vertex, shader=mat._wc2Skin.getCustomCode('vertex');
 for(const [file,r] of rigs){
  const local=p=>r.generic?[-p[2],p[1],p[0]]:p, model=p=>r.generic?[p[2],p[1],-p[0]]:p;
  let maxYaw=0,maxLift=0,gap=0;
  const lengths=[0,1].map(i=>[dist(r.shoulders[i],r.elbows[i]),dist(r.elbows[i],r.hands[i])]);
  const asym=Math.max(...lengths[0].map((x,i)=>100*Math.abs(x-lengths[1][i])/x));
  for(let j=0;j<=100;j++){
   const phase=j/100;
   const m=pose(r,{phase,blend:1,time:phase});
   for(let i=0;i<2;i++){
    const k=6+i*4;
    gap=Math.max(gap,dist(pt(m[k],local(r.elbows[i])),pt(m[k+1],local(r.elbows[i]))));
    const yaw=sample[file].yaw[i],toe=local([Math.cos(yaw),0,Math.sin(yaw)]);
    const v=model(diff(pt(m[16+4*i],toe),pt(m[16+4*i],[0,0,0])));
    maxYaw=Math.max(maxYaw,Math.abs(Math.atan2(v[2],v[0]))*180/Math.PI);
    maxLift=Math.max(maxLift,Math.asin(v[1])*180/Math.PI);
   }
  }
  rows.push([version,sample[file].cc,maxYaw.toFixed(2),maxLift.toFixed(2),asym.toFixed(2),gap.toFixed(6)].join(' | '));
  if(version==='after'){
   assert(maxYaw<.1&&maxLift<6&&gap<.0001&&asym<.1,rows.at(-1));
   assert(lengths.every(([a,b])=>a/b>.90&&a/b<.94));
  }
 }
 for(const opts of [{},{phase:.32,blend:1},{phase:.84,blend:1},{action:'fire',t:.19},{action:'fire',t:.60}]){
  const data=Array.from(rig.data),inputs=[];
  for(const [file,r] of rigs){
   const mats=pose(r,opts),row=r.row;
   data.splice(row*288,288,...mats.flat());
   sample[file].rows.forEach((parts,lod)=>parts.forEach(([position,skin])=>{
    const expected=[0,0,0];
    for(const s of skin)pt(mats[Math.floor(s%64/2)],position).forEach((v,i)=>expected[i]+=v*(s%2));
    inputs.push({cc:sample[file].cc,lod,position,skin,expected,row,dynamic:true});
   }));
  }
  vectors.push({data,inputs,uniforms,shader});
 }
}
console.log(rows.join('\n'));
if(process.env.GITHUB_STEP_SUMMARY)fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY,rows.join('\n')+'\n');
fs.writeFileSync('vectors.js','const vectors='+JSON.stringify(vectors));
