/* WC2 infantry. Rest space is forward/up/side. Bones are 3x4 affine maps
   from bind pose to model space, matching the precomputed WS2B weights. */
(function(G){
'use strict';
const B=G.BABYLON, rigs=G.WC2InfantryData, bones=24, slots=8, stride=1.20;
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]], sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul=(a,s)=>[a[0]*s,a[1]*s,a[2]*s],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const len=a=>Math.sqrt(dot(a,a)),unit=a=>mul(a,1/Math.max(len(a),1e-9));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const mix=(a,b,u)=>add(a,mul(sub(b,a),u)),limit=(t,l=0,h=1)=>Math.min(h,Math.max(l,t));
const smooth=t=>{t=limit(t);return t*t*(3-2*t);}, pi=Math.PI;
const zero=[0,0,0],I=[1,0,0,0,0,1,0,0,0,0,1,0];
function vector(m,[x,y,z]){
 return [m[0]*x+m[1]*y+m[2]*z,m[4]*x+m[5]*y+m[6]*z,m[8]*x+m[9]*y+m[10]*z];
}
const origin=m=>[m[3],m[7],m[11]], point=(m,p)=>add(vector(m,p),origin(m));
function place(m,p,q){
 const a=sub(q,vector(m,p)),d=m.slice();d[3]=a[0];d[7]=a[1];d[11]=a[2];return d;
}
function compose(a,b){
 const x=vector(a,[b[0],b[4],b[8]]),y=vector(a,[b[1],b[5],b[9]]),z=vector(a,[b[2],b[6],b[10]]),t=point(a,origin(b));
 return [x[0],y[0],z[0],t[0],x[1],y[1],z[1],t[1],x[2],y[2],z[2],t[2]];
}
function turn(pitch,yaw=0,roll=0){
 const a=Math.cos(pitch),b=Math.sin(pitch),c=Math.cos(yaw),d=Math.sin(yaw),e=Math.cos(roll),f=Math.sin(roll);
 return [a*c,-b*c*e+d*f,b*c*f+d*e,0,b,a*e,-a*f,0,-a*d,b*d*e+c*f,-b*d*f+c*e,0];
}
const pivot=(at,m)=>place(m,at,at);
// Shortest arc from the original shaft to the new one, without twisting the limb.
function align(a,b){
 const u=unit(a),v=unit(b),[x,y,z]=cross(u,v),k=1/Math.max(.000001,1+dot(u,v));
 return [1-k*(y*y+z*z),k*x*y-z,k*x*z+y,0,k*x*y+z,1-k*(x*x+z*z),k*y*z-x,0,k*x*z-y,k*y*z+x,1-k*(x*x+y*y),0];
}
function solve(a,b,c,start,goal,pole){
 const upper=sub(b,a),lower=sub(c,b),l=len(upper),r=len(lower);
 const span=sub(goal,start),dir=unit(span),d=limit(len(span),Math.abs(l-r)+.00001,l+r-.000001);
 const t=(l*l-r*r+d*d)/(2*d),bend=sub(pole,mul(dir,dot(dir,pole)));
 const joint=add(add(start,mul(dir,t)),mul(unit(bend),Math.sqrt(Math.max(0,l*l-t*t))));
 return [place(align(upper,sub(joint,start)),a,start),place(align(lower,sub(goal,joint)),b,joint)];
}
const convert=[0,0,-1,0,0,1,0,0,1,0,0,0],inverse=[0,0,1,0,0,1,0,0,-1,0,0,0];
// Stance has constant backwards velocity. Match the derivative at toe-off
// and touchdown so the swing path and planted stride join smoothly.
function step(phase,walk){
 const stance=walk ? .55:.34, swing=limit((phase-stance)/(1-stance));
 const lift=Math.sin(pi*swing),travel=(walk ? .66:stride)*(stance*.5-phase+smooth(swing));
 return [travel,(walk ? .065:.165)*lift*lift,-.49*lift*Math.sin(pi*2*swing)];
}
function pose(r,opt={}){
 const {time=0,phase=0,blend=0,walk=false,action='',t=0,ground=null}=opt;
 const foot=[],out=[],angle=phase*2*pi,twist=blend*Math.sin(angle);
 const attack=action==='fire',aim=attack?smooth(t/.24)*smooth((.88-t)/.31):action==='aim'?smooth(t/.3):0;
 const recoil=attack?smooth((t-.27)/.06)*smooth((.56-t)/.23):0;
 const reload=attack?smooth((t-.58)/.19)*smooth((1-t)/.23):action==='reload'?Math.sin(pi*t):0;
 const hit=action==='hit'?Math.sin(pi*Math.sqrt(t)):0;
 const victory=action==='victory'?Math.sin(pi*t):0;
 const fall=action==='death'?smooth(t):0;
 const breath=.006*Math.sin(time*2.7)*(1-blend);
 const hip=mix(r.legs[0][0],r.legs[1][0],.5);
 const pelvisR=turn(0,-.085*twist+(r.staggered ? .36*blend:0),.024*twist);
 const oscillation=Math.cos(2*angle-1.92);
 let sink=blend*((walk?-.036:-.064)-.014*oscillation)-.018*aim-.035*hit;
 for(let i=0;i<2;i++){
  const [a,b,c]=r.legs[i],s=step((phase+i*.5)%1,walk);
  const target=add(c,[blend*(s[0]+hip[0]-c[0]),blend*s[1]*(r.coat ? .78:1),0]);
  let pitch=0,roll=0;
  if(ground){
   const h=ground(target[0],target[2]);
   target[1]+=h;
   pitch=Math.atan(limit((ground(target[0]+.105,target[2])-h)/.105,-.37,.37));
   roll=Math.atan(limit((ground(target[0],target[2]+.075)-h)/.075,-.32,.32));
  }
  const thighRoot=point(pivot(hip,pelvisR),a),delta=sub(thighRoot,target);
  const reach=len(sub(a,b))+len(sub(b,c));
  sink=Math.min(sink,Math.sqrt(Math.max(.06,reach*reach-delta[0]**2-delta[2]**2))-delta[1]);
  foot.push([target,pitch+blend*s[2],roll]);
 }
 out[0]=place(pelvisR,hip,add(hip,[0,limit(sink,-.185,0),.009*twist]));
 out[1]=compose(out[0],pivot(hip,turn(-.105*blend-.044*aim+.105*hit+.05*victory,.135*twist)));
 out[2]=compose(out[1],pivot(r.waist,turn(breath-.053*blend+.056*recoil-.077*reload,.05*twist,-.10*hit)));
 // All rest rigs face +forward, trigger side -side. Turn the support
 // shoulder forward and bring the cheek to the stock on the final lift.
 const right=r.shoulders[r.trigger],left=r.shoulders[1-r.trigger];
 const baseline=sub(left,right),yaw=Math.atan2(baseline[0],baseline[2]);
 const quarter=.37+.13*aim;
 const chestTurn=quarter-yaw-(r.staggered ? .36*blend:0);
 out[2]=compose(out[2],pivot(r.waist,turn(-.065*aim,chestTurn)));
 const sight=turn(-.018-.085*aim+.126*blend-.04*reload,-chestTurn-(r.staggered ? .97:0)+.025*Math.sin(time*1.5)*(1-aim),-.22*aim);
 out[3]=compose(out[2],pivot(r.neck,sight));
 out[4]=place(out[3],r.neck,add(point(out[3],r.neck),[.032*aim,-.039*aim,-.025*aim]));
 // Solve in model space so aiming cancels chest pitch and the barrel
 // remains parallel to the direction of travel on every national model.
 const shoulder=point(out[2],right);
 const cal=r.sight,bore=unit(cal.axis);
 const carry=1-aim;
 const pitch=-.29*carry-.095*blend+.044*recoil-.085*reload+.51*victory+.011*twist;
 const direction=vector(turn(pitch,-.16*carry-.08*blend),[1,0,0]);
 const seat=add(shoulder,[.04+.033*carry-.027*recoil,.020-.064*carry+.008*twist,.034]);
 // Aim along the barrel, not along the sloped line from butt to muzzle.
 // Register each model at the bore station above the butt. Blend from
 // low ready to shouldered smoothly, including the short recoil stroke.
 const rotation=align(bore,direction);
 const ready=add(seat,vector(rotation,sub(cal.rear,r.stock)));
 const welded=add(shoulder,[.04-.027*recoil,cal.lift,.034]);
 const rear=mix(ready,welded,aim);
 out[13]=place(rotation,cal.rear,rear);
 if(aim>0){
  const eye=point(out[4],add(r.neck,cal.eye));
  const line=add(rear,vector(turn(pitch,0),[0,cal.height,0]));
  const onSight=add(line,mul(direction,dot(sub(eye,line),direction)));
  const correction=sub(onSight,eye);
  // Limit neck excursion and leave some of the recoil to the weapon.
  const shift=mul(correction,aim*(1-.65*recoil)*Math.min(1,.048/Math.max(1e-6,len(correction))));
  out[4]=place(out[4],r.neck,add(point(out[4],r.neck),shift));
  out[3]=place(out[3],r.neck,add(point(out[3],r.neck),mul(shift,.45)));
 }
 for(let i=0;i<2;i++){
  const k=5+4*i,j=14+4*i;
  const a=r.shoulders[i],b=r.elbows[i],c=r.hands[i];
  // Work the action with the trigger hand while the support hand stays locked.
  const gripMap=r.staggered&&i!==r.trigger?
   compose(out[13],place(I,zero,mul(bore,-.119))):
   i===r.trigger&&reload>0?
   compose(out[13],place(turn(.12*reload),c,add(c,[-.036*reload,.022*reload,0]))):out[13];
  const hand=point(gripMap,c),shoulderStart=point(out[2],a);
  // Share any necessary reach correction across clavicle and shoulder.
  const d=sub(hand,shoulderStart),extra=Math.max(0,len(d)-len(sub(a,b))-len(sub(b,c))+.00001);
  const start=add(shoulderStart,mul(unit(d),extra));
  out[k]=place(out[2],a,start);
  const arm=solve(a,b,c,start,hand,[.02,-1,(i===r.trigger?-1:1)*(i===r.trigger ? .55:.27)]);
  out[k+1]=arm[0];out[k+2]=arm[1];out[k+3]=gripMap;
  const [h,knee,ankle]=r.legs[i],startLeg=point(out[0],h);
  const [end,pitch,roll]=foot[i];
  const raw=sub(knee,h),shank=unit(sub(ankle,h));
  const pole=unit(sub(raw,mul(shank,dot(raw,shank))));
  const leg=solve(h,knee,ankle,startLeg,end,mix(pole,[1,0,i ? .07:-.07],blend));
  out[j]=leg[0];out[j+1]=leg[1];
  out[j+2]=place(turn(pitch,r.staggered?blend*(i?1.13:.39):0,roll),ankle,end);
  out[j+3]=compose(out[j+2],pivot(add(ankle,[.066,-.045,0]),turn(.08*blend*Math.max(0,-pitch))));
 }
 out[22]=out[23]=out[0];
 if(r.coat){
  const front=[],back=[];
  for(let i=0;i<2;i++){
   const knee=r.legs[i][1],shin=out[15+4*i];
   const raised=point(shin,knee),low=point(shin,mix(knee,r.legs[i][2],.53));
   front.push(raised[0]-knee[0]);back.push(low[0]-knee[0]);
  }
  const sweep=Math.max(...front,0),trail=Math.min(...back,0);
  out[22]=place(I,zero,[sweep*.73,sweep*.33+sink*.30,0]);
  out[23]=place(I,zero,[trail*.57,Math.abs(trail)*.23+sink*.48,0]);
 }
 const collapse=fall?pivot([hip[0],.093,hip[2]],turn(1.50*fall,0,.23*fall)):null;
 for(let i=0;i<bones;i++){
  if(collapse)out[i]=compose(collapse,out[i]);
  if(r.generic)out[i]=compose(convert,compose(out[i],inverse));
 }
 return out;
}
// Palette rows are shared across all LODs, thin batches and ordinary instances.
// Only visible, animated roots get a row. Other instances use the static low-ready palette.
const targets=Array.from({length:slots},(_,i)=>'wc2Actor'+i);
class Skin extends B.MaterialPluginBase{
 constructor(mat,rig){
  super(mat,'WC2Skin',170);
  this.rig=rig;this.registerForExtraEvents=true;this._enable(true);
 }
 getAttributes(attrs){attrs.push('wc2Skin');}
 getSamplers(names){names.push('wc2Bones');}
 getUniforms(){
  return {ubo:targets.map(name=>({name,size:4,type:'vec4'})),
   vertex:targets.map(n=>'uniform vec4 '+n+';').join('\n')};
 }
 hardBindForSubMesh(ubo){
  const rig=this.rig;
  ubo.setTexture('wc2Bones',rig.texture);
  for(let i=0;i<slots;i++){
   const pos=rig.active[i]?.position;
   if(pos)ubo.updateFloat4(targets[i],pos.x,pos.y,pos.z,i+1);
   else ubo.updateFloat4(targets[i],0,0,0,0);
  }
 }
 getCustomCode(stage){
  if(stage!=='vertex')return null;
  const search=targets.map(n=>'if('+n+'.w>0.0 && distance(finalWorld[3].xyz,'+n+'.xyz)<0.0008)wc2Row='+n+'.w;').join('\n');
  return {CUSTOM_VERTEX_DEFINITIONS:`
   attribute vec4 wc2Skin;
   uniform highp sampler2D wc2Bones;
   mat4 wc2ReadBone(float idx, float row) {
    float v=(row*${bones}.0+idx+0.5)/${bones*(slots+8)}.0;
    return mat4(texture2D(wc2Bones,vec2(0.1666667,v)),texture2D(wc2Bones,vec2(.5,v)),
                texture2D(wc2Bones,vec2(.8333333,v)),vec4(0.,0.,0.,1.));
   }`,
   CUSTOM_VERTEX_UPDATE_WORLDPOS:`
    float wc2Row=0.0;
    if(wc2Actor0.w>0.0){
     ${search}
    }
    {
     vec4 packedSkin=wc2Skin;
     float modelIndex=floor(packedSkin.w/64.0);
     packedSkin.w-=64.0*modelIndex;
     wc2Row=wc2Row>0.0?wc2Row-1.0:${slots}.0+modelIndex;
     vec4 ids=floor(packedSkin*.5);
     vec4 weights=packedSkin-2.0*ids;
     weights/=dot(weights,vec4(1.0));
     mat4 skin=wc2ReadBone(ids.x,wc2Row)*weights.x;
     if(weights.y>0.0)skin+=wc2ReadBone(ids.y,wc2Row)*weights.y;
     if(weights.z>0.0)skin+=wc2ReadBone(ids.z,wc2Row)*weights.z;
     if(weights.w>0.0)skin+=wc2ReadBone(ids.w,wc2Row)*weights.w;
     positionUpdated=(vec4(positionUpdated,1.0)*skin).xyz;
     worldPos=finalWorld*vec4(positionUpdated,1.0);
     #ifdef NORMAL
     normalUpdated=normalize((vec4(normalUpdated,0.0)*skin).xyz);
     vNormalW=normalize(mat3(finalWorld)*normalUpdated);
     #endif
    }`};
 }
}
function groundSampler(v,root){
 const {x,z}=root.position,scale=Math.max(.0001,Math.abs(root.scaling.x));
 const yaw=root._wc2TravelYaw??(root.rotation.y+(root._wc2ForwardYaw||0));
 const c=Math.cos(yaw)*scale,s=Math.sin(yaw)*scale;
 const center=v.groundHeightAtWorldPoint(x,z,null);
 return (f,d)=>limit((v.groundHeightAtWorldPoint(x+c*f+s*d,z-s*f+c*d,null)-center)/scale||0,-.095,.095);
}
class Rig{
 constructor(v){
  this.viewer=v;this.scene=v.scene;this.active=[];this.actions=new Map();
  this.data=new Float32Array(12*bones*(slots+8));
  this.stats={uploads:0,actors:0,runFrames:0,actions:0,terrain:0,bytes:this.data.byteLength};
  for(const r of Object.values(rigs)){
   let offset=(slots+r.row)*bones*12;
   for(const m of pose(r)){this.data.set(m,offset);offset+=12;}
  }
  const caps=v.engine.getCaps();
  if(!caps.textureFloat||!caps.maxVertexTextureImageUnits){
   console.warn('[WC2 infantry] No vertex float textures; keeping static LODs');return;
  }
  this.texture=B.RawTexture.CreateRGBATexture(this.data,3,bones*(slots+8),v.scene,false,false,
   B.Texture.NEAREST_SAMPLINGMODE,B.Engine.TEXTURETYPE_FLOAT);
  this.texture.name='WC2 infantry joint palette';
 }
 attach(mat,file){
  if(this.texture&&rigs[file]&&!mat._wc2Skin){
   mat._wc2Skin=new Skin(mat,this);
   mat.emissiveColor.set(.042,.040,.035);
   mat.ambientColor.set(.30,.30,.30);
  }
 }
 action(root,name,duration){
  if(!this.texture||!rigs[root?._wc2ModelTargetFile]||!(duration>0))return;
  const start=performance.now();
  this.actions.set(root,{name,start,duration:duration*1000,uid:root._wc2UnitUid});
  this.viewer._needsUpdate=true;
  this.stats.actions++;
 }
 update(now){
  if(!this.texture)return;
  const v=this.viewer,run=v._transitVisual,quality=v.infantryLOD?.()??v.unitAltitudeQuality().level;
  const active=this.active;
  active.length=0;
  const overview=v.isStrategicOverview();
  const animate=(root,params)=>{
   const r=rigs[root?._wc2ModelTargetFile];
   if(!r||active.length===slots||overview||root.isDisposed()||!root.isEnabled()||active.includes(root))return;
   params.time=now*.001+(root.uniqueId%71)*.42;
   if((quality<2||params.blend>0)&&v.groundHeightAtWorldPoint){
    params.ground=groundSampler(v,root);
    this.stats.terrain++;
   }
   const mats=pose(r,params);
   let off=active.length*bones*12;
   for(const m of mats){this.data.set(m,off);off+=12;}
   active.push(root);
  };
  if(run?.stride&&run.unit){
   const walk=!!run.walk;
   animate(run.unit,{phase:run.runPhase,blend:run.runBlend,walk});
   this.stats.runFrames++;
  }
  for(const [root,a] of this.actions){
   const t=Math.max(0,(now-a.start)/a.duration);
   if(t>=1||root.isDisposed()||root._wc2UnitUid!==a.uid){this.actions.delete(root);continue;}
   animate(root,{action:a.name,t});
  }
  // Back off to the static, instanced low-ready pose at strategic zoom. At close
  // zoom use the nearest troops only and keep the game's idle render cadence.
  if(!overview&&quality<2&&active.length<slots){
   const near=[],target=v.camera.target||{x:0,z:0};
   for(const [id,e] of v.meshes){
    const root=e.unit;
    if(e._culled||!root?._wc2ConvertedFile||!rigs[root._wc2ModelTargetFile]||!root.isEnabled()||active.includes(root))continue;
    const d=id===v.battle?.selected?-1:(root.position.x-target.x)**2+(root.position.z-target.z)**2;
    near.push({root,d});
   }
   near.sort((a,b)=>a.d-b.d);
   for(const {root} of near){if(active.length>=slots)break;animate(root,{});}
  }
  this.stats.actors=active.length;
  if(active.length){this.texture.update(this.data);this.stats.uploads++;}
 }
 dispose(){this.texture?.dispose();this.active.length=0;this.actions.clear();}
}
G.WC2Infantry=Object.freeze({create:v=>new Rig(v),pose,stride,bones});
})(window);
