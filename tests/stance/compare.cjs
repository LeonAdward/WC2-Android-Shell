// Execute the exact before/after pose solvers. Stub only the material host,
// then export the production shader snippets for Chrome transform feedback.
const fs=require('node:fs'), assert=require('node:assert/strict'), vm=require('node:vm');
const profiles=require('./fixtures.json');
const rigs=Object.fromEntries(Object.entries(profiles).map(([cc,{r}])=>[cc,r]));
assert.deepEqual(Object.keys(rigs).sort(),['am','cn','de','fr','gb','generic','ja','ru']);
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]);
const scale=(a,s)=>a.map(x=>x*s),norm=a=>Math.hypot(...a),unit=a=>scale(a,1/norm(a));
const dist=(a,b)=>norm(sub(a,b));
const pt=(m,p)=>[0,4,8].map(i=>m[i]*p[0]+m[i+1]*p[1]+m[i+2]*p[2]+m[i+3]);
const cases=['idle','walk','run','aim','fire','reload','hit','victory','death'];
const summary=['## Eight infantry rigs, Grip vs corrected','',
 'Model | Barrel error at fire (degrees) | Estimated eye to sight line (model units)','---|---:|---:'];
const stats={}, vectors=[];
for(const [version,name] of ['before','after'].entries()){
 const B={MaterialPluginBase:class{_enable(){}},Texture:{},Engine:{},RawTexture:{CreateRGBATexture:()=>({})}};
 const window={BABYLON:B,WC2InfantryData:rigs};
 vm.runInNewContext(fs.readFileSync(name+'.js','utf8'),{window});
 const {pose,create}=window.WC2Infantry;
 const rig=create({engine:{getCaps:()=>({textureFloat:true,maxVertexTextureImageUnits:8})}});
 const mat={emissiveColor:{set(){}},ambientColor:{set(){}}};
 rig.attach(mat,'generic');
 const shader=mat._wc2Skin.getCustomCode('vertex');
 const uniforms=mat._wc2Skin.getUniforms().vertex;
 const inputs=[];
 let cuff=0,count=0,worstGap=0,clavicle=0,maxAngle=0,maxSight=0;
 const reference=new Map();
 for(const [cc,{r,probes}] of Object.entries(profiles)){
  assert.equal(probes.length,4);
  assert(r.shoulders[r.trigger][2]<r.shoulders[1-r.trigger][2]);
  const local=p=>r.generic?[-p[2],p[1],p[0]]:p;
  const forward=p=>r.generic?[p[2],p[1],-p[0]]:p;
  const cal=r.sight;
  for(const action of cases)for(let i=0;i<=60;i++){
   const t=i/60,walk=action==='walk';
   const p=pose(r,{action,t,phase:t,time:t,walk,blend:+(walk||action==='run')});
   count++;
   assert.equal(p.length,24);assert(p.flat().every(Number.isFinite));
   const xyz=(bone,x)=>forward(pt(p[bone],local(x)));
   for(const m of p)for(const j of [0,4,8])assert(Math.abs(norm(m.slice(j,j+3))-1)<1e-5);
   for(let side=0;side<2;side++){
    const k=side*4+6,a=r.shoulders[side],b=r.elbows[side],c=r.hands[side];
    clavicle=Math.max(clavicle,dist(xyz(2,a),xyz(k,a)));
    worstGap=Math.max(worstGap,dist(xyz(k,b),xyz(k+1,b)),dist(xyz(k+1,c),xyz(k+2,c)));
    if(side!==r.trigger||!(action==='reload'||(action==='fire'&&t>.58))){
     const gap=dist(xyz(13,c),xyz(k+2,c));
     assert(Math.abs(gap-(r.staggered&&side!==r.trigger ? .119 : 0))<1e-6);
    }
   }
   const rear=xyz(13,cal.rear),axis=unit(sub(xyz(13,add(cal.rear,cal.axis)),rear));
   const key=action+i;
   if(version&&action!=='death'){
    if(!reference.has(key))reference.set(key,axis);
    assert(dist(reference.get(key),axis)<1e-6,cc+' '+key+' axis');
   }
   if(action==='fire'&&i===15){
    const angle=Math.atan2(Math.hypot(axis[1],axis[2]),axis[0])*180/Math.PI;
    const eye=xyz(4,add(r.neck,cal.eye)), line=xyz(13,add(cal.rear,[0,cal.height,0]));
    const off=sub(eye,line),along=off.reduce((s,x,j)=>s+x*axis[j],0);
    const miss=norm(sub(off,scale(axis,along)));
    maxAngle=Math.max(maxAngle,angle);maxSight=Math.max(maxSight,miss);
    (stats[cc]??=[]).push([angle,miss]);
    rig.data.set(p.flat(),r.row*288);
    for(const [lod,pair] of probes.entries())for(const [position,...weights] of pair){
     const skin=weights[version],row=Math.floor(skin[3]/64);
     assert.equal(row,r.row);
     for(const dynamic of [true,false]){
      const palette=dynamic?p:pose(r);
      const factors=skin.map(x=>x%2),sum=factors.reduce((a,b)=>a+b);
      assert(Math.abs(sum-1)<.0001);
      const expected=skin.reduce((v,x,j)=>add(v,scale(pt(palette[Math.floor(x%64/2)],position),factors[j]/sum)),[0,0,0]);
      if(cc==='cn'&&dynamic&&pair[1][0]===position){
       const offset=dist(expected,xyz(12,r.hands[1]));
       cuff=Math.max(cuff,offset);
       if(version)assert(offset<.10,'CN right cuff separated from hand at LOD '+lod);
      }
      inputs.push({cc,lod,row,dynamic,skin,position,expected});
     }
    }
   }
  }
 }
 console.log(name,{count,cuff,worstGap,clavicle,maxAngle,maxSight});
 assert(worstGap<.0001);
 if(version){assert(maxAngle<.1);assert(maxSight<.005);assert(clavicle<.035);}
 vectors.push({shader,uniforms,data:[...rig.data],inputs});
}
for(const [cc,[[a,b],[c,d]]] of Object.entries(stats)){
 assert(c<a&&d<b,cc+' no improvement');
 summary.push([cc,a.toFixed(2)+' → '+c.toFixed(2),b.toFixed(4)+' → '+d.toFixed(4)].join(' | '));
}
summary.push('','4,392 poses per version. Sight values use estimated facial and weapon landmarks. The WebGL test uses two isolated sleeve samples per detail level per model. Full textured renders are checked separately.','');
console.log(summary.join('\n'));
if(process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY,summary.join('\n'));
fs.writeFileSync('vectors.js','const vectors='+JSON.stringify(vectors)+';');
