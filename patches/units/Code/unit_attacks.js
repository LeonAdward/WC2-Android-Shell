/* Babylon map combat. No access to damage, cost, RNG or the combat resolver.
 * Stage motion in local model space before the viewer collects instance matrices. */
(function(global){
 'use strict';
 const B=global.BABYLON, V=B.Vector3, mounts=global.WC2AttackMounts;
 const clamp=t=>Math.max(0,Math.min(1,t));
 const wave=t=>Math.sin(Math.PI*clamp(t));
 const local=port=>V.FromArray(port).scale(.001);
 const styles={
  // wind-up, last impact, recoil distance, pitch, naval arc, flash radius
  panzer:[98,850,.022,.024,0,.052],
  tank:[155,610,.054,.052,0,.088],
  heavytank:[184,700,.063,.061,0,.113],
  artillery:[188,820,.058,.055,0,.102],
  rocket:[145,980,.022,.027,0,.075],
  destroyer:[105,620,.012,.01,.095,.05],
  cruiser:[125,700,.014,.014,.12,.064],
  battleship:[142,835,.019,.016,.15,.076],
  submarine:[110,835,.014,.013,0,.045],
  transportship:[112,545,.009,.012,.05,.035],
  aircraftcarrier:[0,710,0,.016,0,.04],
  fighter:[0,198,.013,.06,0,.041],
  bomber:[0,490,0,.065,0,.04],
  transportplane:[0,610,0,.045,0,.035]
 };
 // Horizontal speeds in model lengths per simulation second, and maximum
 // height above the sight line as a fraction of horizontal range. Map tiles
 // compress distance. The combat clock plays the flight back in slow motion.
 const flights={
  panzer:[30,.007],tank:[29,.008],heavytank:[29,.008],
  artillery:[31,.008],howitzer:[8,.045],heavyHowitzer:[7,.06],rocket:[8.5,.055]
 };
 function riseAt(spec,range,scale){
  if(!explosive(spec))return 0;
  const profile=flights[spec.flight||spec.kind];
  if(!profile)return Math.min(range*styles[spec.kind][4],scale*1.45);
  // Constant horizontal velocity, uniform downward acceleration. Relative
  // to the chord between endpoints, y(u) = g*T²*u*(1-u)/2.
  const [speed,limit]=profile;
  const seconds=range/(speed*scale);
  return Math.min(9.81*scale*seconds*seconds/8,limit*range,scale*.55);
 }
 const ocean=new Set(['destroyer','cruiser','battleship','transportship','submarine','aircraftcarrier']);
 const aircraft=new Set(['fighter','bomber','transportplane']);
 const colors={hot:[1,.91,.47],amber:[1,.39,.047],mist:[.66,.72,.76],smoke:[.38,.355,.314],wake:[.65,.91,.99]};
 function shape(clip,name,color,opacity=1){
  const scene=clip.viewer.scene;
  const flare=name==='muzzle-jet'&&clip.kind!=='submarine';
  const mesh=flare||name==='impact-fire'||name==='impact-smoke'?new B.Mesh(name,scene):B.MeshBuilder.CreateSphere(name,{diameter:2,segments:4},scene);
  if(flare){
   // Short asymmetric lobes, with a pale inner cone and fading tips.
   const vd=new B.VertexData(),positions=[],indices=[],colors=[];
   for(let i=0;i<9;i++){
    const theta=i*2.39996,dx=Math.cos(theta),dy=Math.sin(theta);
    const width=i===0?.47:.21,r=i===0?0:1+(i%3)*.42;
    const z=i===0?1.32:.04+.54*Math.cos(i);
    const k=positions.length/3;
    positions.push(0,0,-1, -dy*width,dx*width,-.53, dx*r,dy*r,z, dy*width,-dx*width,-.53);
    colors.push(1,1,1,1, 1,.96,.65,1, 1,.27,.04,.08, 1,.91,.42,.94);
    indices.push(k,k+1,k+2,k,k+2,k+3);
   }
   Object.assign(vd,{positions,indices,colors});vd.applyToMesh(mesh);
   mesh.hasVertexAlpha=true;
  }
  const mat=new B.StandardMaterial(name+'-color',clip.viewer.scene);
  mat.disableLighting=true;mat.emissiveColor=B.Color3.FromArray(colors[color]);
  if(flare){mat.backFaceCulling=false;mat.alphaMode=B.Engine.ALPHA_ADD;mat.emissiveColor=new B.Color3(1,.78,.42);}
  mat.alpha=opacity;mesh.material=mat;mesh.isPickable=false;
  mesh.renderingGroupId=clip.air?3:1;
  mesh.isVisible=false;clip.fx.push(mesh);return mesh;
 }
 function orb(mesh,point,size,alpha){
  mesh.isVisible=size>0;
  if(!mesh.isVisible)return;
  mesh.scaling.setAll(size);mesh.position.copyFrom(point);mesh.material.alpha=clamp(alpha);
 }
 function streak(mesh,a,b,width){
  const line=b.subtract(a),len=line.length();
  mesh.isVisible=len>.0001;
  if(!mesh.isVisible)return;
  mesh.position.copyFrom(V.Lerp(a,b,.5));mesh.scaling.set(width,width,len*.5);
  mesh.rotationQuaternion??=B.Quaternion.Identity();
  B.Quaternion.FromUnitVectorsToRef(B.Axis.Z,line.normalize(),mesh.rotationQuaternion);
 }
 function world(root,point){return V.TransformCoordinates(point,root.computeWorldMatrix(true));}
 function valid(root){return root&&!root.isDisposed()&&root.isEnabled();}
 // Resolve one contact per salvo before combat can remove or replace the defender.
 // Thin instances share a geometry; cast in the victim's own local frame.
 function aim(v,area,origin,kind,source){
  const root=v.meshes.get(area.id)?.unit,unit=area.armies?.[0];
  const present=valid(root)&&(!unit||unit.uid===root._wc2UnitUid);
  const type=(present&&mounts[root._wc2ModelTargetFile]?.kind)||unit?.type;
  const anchor=v.staticUnitAnchor(area);
  const sea=ocean.has(type)||area.sea;
  const height=sea?(kind==='submarine'?.026:.068):
   type==='infantry'?.74:type==='panzer'?.36:type==='artillery'?.18:type==='rocket'?.26:.25;
  const mid=new V(0,height,0);
  if(!present)return new V(anchor.x,v.areaHeight(area)+.045+height*(sea?1.8:type==='infantry'?.8:1),anchor.z);
  // Animated infantry use a skinned torso, not the unposed source triangles.
  const center=world(root,mid);
  const model=v._importedStaticModels.get(root._wc2ConvertedFile);
  if(!model||type==='infantry')return center;
  const inv=root.getWorldMatrix().clone().invert();
  // Approximate the final approach by the tangent at contact. Use the
  // same trajectory as the tracer, with gravity along world Y on slopes.
  let from=origin;
  const spec=mounts[source?._wc2ModelTargetFile];
  if(origin&&spec&&flights[kind]){
   const range=Math.hypot(center.x-origin.x,center.z-origin.z);
   from=origin.clone();
   from.y+=4*riseAt(spec,range,Math.abs(source.scaling.x)||1);
  }
  const start=from?V.TransformCoordinates(from,inv):new V(0,2,0);
  if(kind==='submarine')start.y=height;
  const slope={battleship:.6,cruiser:.48,destroyer:.38}[kind]||0;
  start.y+=slope*Math.hypot(start.x,start.z);
  const ray=new B.Ray(start,mid.subtract(start).normalize());
  const a=new V(),b=new V(),d=new V();
  let best=Infinity,closest=Infinity,contact=mid.clone();
  for(const part of model.parts){
   const g=part.sourceGeometry,p=g?.getVerticesData('position'),idx=g?.getIndices();
   if(!p||!idx)continue;
   for(let i=0;i<idx.length;i+=3){
    V.FromArrayToRef(p,idx[i]*3,a);V.FromArrayToRef(p,idx[i+1]*3,b);V.FromArrayToRef(p,idx[i+2]*3,d);
    const hit=ray.intersectsTriangle(a,b,d);
    if(hit&&hit.distance>=0&&hit.distance<best)best=hit.distance;
    // Open gun carriages can have a gap through the centre.
    if(best===Infinity){
     const x=(a.x+b.x+d.x)/3,y=(a.y+b.y+d.y)/3,z=(a.z+b.z+d.z)/3;
     const score=x*x+(y-height)**2+z*z;
     if(score<closest){closest=score;contact.set(x,y,z);}
    }
   }
  }
  return world(root,best===Infinity?contact:ray.origin.add(ray.direction.scale(best)));
 }
 function explosive(spec){
  return spec.kind==='panzer'?!!spec.cannon:!['fighter','transportship'].includes(spec.kind);
 }
 // Detached effects survive a killed unit's recycle and the last recoil frame.
 // A camera-facing fan keeps the hot centre visible from any orbit angle.
 function burst(hit,smoke){
  const mesh=shape(hit,smoke?'impact-smoke':'impact-fire','hot');
  const positions=[0,0,0],indices=[],colors=smoke?[.15,.14,.13,.85]:[1,1,.92,1];
  const n=48;
  for(let ring=0;ring<3;ring++){
   for(let i=0;i<n;i++){
    const angle=i*2*Math.PI/n;
    const r=(smoke?[.35,.7,1]:[.32,.68,1.2])[ring]*(1+.15*Math.sin(i*7)+.12*Math.cos(i*3));
    const k=1+ring*n+i,j=1+ring*n+(i+1)%n;
    positions.push(r*Math.cos(angle),r*Math.sin(angle),0);
    if(smoke)colors.push(.24,.22,.21,[.82,.46,0][ring]);
    else colors.push(1,[.86,.31,.08][ring],[.23,.018,0][ring],[1,.84,0][ring]);
    if(!ring)indices.push(0,k,j);
    else indices.push(k-n,k,j,j,j-n,k-n);
   }
  }
  if(!smoke){
   for(let i=0;i<17;i++){
    const a=i*2.4,x=Math.cos(a),y=Math.sin(a),r=1.24+.89*Math.abs(Math.sin(i*3.7)),k=positions.length/3;
    positions.push(.51*x-.041*y,.51*y+.041*x,0,.51*x+.041*y,.51*y-.041*x,0,r*x,r*y,0);
    colors.push(1,1,.47,1,1,.55,.08,1,1,.41,.024,.08);
    indices.push(k,k+1,k+2);
   }
  }
  const data=new B.VertexData();
  Object.assign(data,{positions,indices,colors});data.applyToMesh(mesh);
  mesh.billboardMode=B.Mesh.BILLBOARDMODE_ALL;mesh.hasVertexAlpha=true;
  mesh.material.backFaceCulling=false;mesh.material.emissiveColor=B.Color3.White();
  mesh.alphaIndex=smoke?0:1;
  return mesh;
 }
 // Reuse the radial smoke mesh for an irregular column. The lower puffs
 // drift apart while the hot centre rises, then the edges disperse.
 const smokePuffs=[
  // delay, lateral offset, lift, radius, opacity
  [0,0,.74,1.18,.83],[78,-.61,1.29,.97,.70],[125,.64,1.16,.91,.68],[182,.14,2.1,1.04,.62]
 ];
 function plume(h,age){
  const r=h.radius;
  for(let i=0;i<h.cloud.length;i++){
   const [delay,side,lift,width,alpha]=smokePuffs[i],mesh=h.cloud[i];
   const u=clamp((age-delay)/(h.life-delay));
   const spread=Math.sqrt(u);
   const center=h.point.add(h.right.scale(r*(side*spread+.30*u*u)));
   center.y+=r*(.07+lift*spread);
   orb(mesh,center,r*width*(.24+1.04*spread),alpha*clamp(8*u)*(1-u*u)**2);
   mesh.rotation.z=1.7*i+(i%2?-.54:.42)*u;
   mesh.material.emissiveColor.setAll(.65+1.65*u);
  }
 }
 function impact(c,shot,now){
  if(shot.hit)return;
  const blast=explosive(c.spec),v=c.viewer;
  const hit={viewer:v,air:true,fx:[],point:c.target,started:now,blast,
   radius:blast?Math.min(.32,Math.max(.115,c.style[5]*2.45*c.scale)):.054};
  const strong=['tank','heavytank','artillery','rocket'].includes(c.kind);
  hit.life=strong?(c.kind==='rocket'?820:1080):blast?390:86;
  if(strong)hit.radius*=c.kind==='rocket'?1.22:1.43;
  shot.hit=hit;
  hit.core=shape(hit,'impact-core','hot');
  if(blast){
   hit.flame=burst(hit,false);
   hit.smoke=burst(hit,true);
   if(strong){
    hit.right=v.camera?.getDirection(B.Axis.X)||B.Axis.X;
    const layers=c.kind==='rocket'||v._wc2CachedPressure==='critical'?2:4;
    hit.cloud=[hit.smoke];
    while(hit.cloud.length<layers)hit.cloud.push(burst(hit,true));
   }
   if(!c.sounded){
    c.sounded=true;
    try{new Audio('wc2/exp.wav').play()?.catch?.(()=>{});}catch(_){}
   }
  }
  hit.sparks=shape(hit,'muzzle-jet','amber');hit.sparks.name='impact-sparks';
  (v._unitImpacts??=new Set()).add(hit);
 }
 function updateHits(v,now){
  for(const h of v._unitImpacts||[]){
   const age=now-h.started,r=h.radius,p=h.point;
   const u=clamp(age/(h.cloud?435:h.life));
   if(age>=h.life||h.core?.isDisposed()||v.isStrategicOverview()){
    for(const m of h.fx)m.dispose(false,true);
    v._unitImpacts.delete(h);continue;
   }
   orb(h.core,p,r*(.57+u)*(1-u)**4,1-u);
   orb(h.sparks,p,r*(.6+1.25*wave(u))*(1-u),1-u);
   if(h.blast){
    orb(h.flame,p.add(new V(0,r*u*.46,0)),r*(.42+.68*wave(u))*(1-u*u),
     h.cloud?clamp(1.24-1.24*u):.87*(1-u));
    if(h.cloud)plume(h,age);
    else orb(h.smoke,p.add(new V(0,r*u*1.64,0)),r*(.27+1.19*Math.sqrt(u)),.56*wave(u));
   }
  }
 }
 function locate(viewer,source,uid){
  const entry=viewer.meshes.get(source.id),root=entry?.unit;
  if(entry?._culled||!valid(root)||root._wc2UnitUid!==uid||viewer._transitVisual?.unit===root)return null;
  return mounts[root._wc2ModelTargetFile]?root:null;
 }
 function duration(viewer,source,uid){
  const root=locate(viewer,source,uid),spec=mounts[root?._wc2ModelTargetFile];
  return spec&&!aircraft.has(spec.kind)&&spec.kind!=='aircraftcarrier'?styles[spec.kind][1]:0;
 }
 // Only the firing actor gets private position buffers. Never edit a source
 // shared by another tank. The vehicle-motion path excludes this root from
 // the standard, hardware and thin batches until the clip is retired.
 function prepareTube(c){
  const {viewer:v,root,spec}=c;
  const model=v._importedStaticModels.get(root._wc2ConvertedFile);
  if(!model||!spec.tube||root._wc2VehicleMotion||v._wc2CachedPressure==='critical')return;
  const [x,y,z]=spec.ports[0],[length,radius,rise=0]=spec.tube;
  const parts=[];
  for(const part of model.parts){
   const base=part.sourceGeometry.getVerticesData('position'),indices=[],weights=[];
   if(!base)continue;
   for(let i=0;i<base.length;i+=3){
    const dx=x-base[i]*1000;
    if(dx< -8||dx>length)continue;
    const dy=base[i+1]*1000-y+dx*rise,dz=base[i+2]*1000-z;
    if(dy*dy+dz*dz>radius*radius)continue;
    indices.push(i);weights.push(clamp((length-dx)/Math.min(72,length*.44)));
   }
   if(indices.length)parts.push({name:part.name,base,indices,weights,rise});
  }
  if(!parts.length)return;
  const motion=v.createVehicleMotion(root,model,0,null);
  if(!motion)return;
  c.motion=motion;c.tubes=parts;
  for(const part of parts){
   const mesh=motion.parts[model.parts.findIndex(p=>p.name===part.name)].mesh;
   mesh.makeGeometryUnique();
   part.data=new Float32Array(part.base);part.mesh=mesh;
   mesh.setVerticesData('position',part.data,true);
  }
  for(const mesh of root._wc2LegacyParts||[])mesh.isVisible=false;
 }
 function recoil(c,d){
  for(const part of c.tubes||[]){
   const {mesh,base,data,indices,weights,rise}=part;
   for(let k=0;k<indices.length;k++){
    const i=indices[k],travel=d*weights[k];
    data[i]=base[i]-travel;data[i+1]=base[i+1]-travel*rise;
   }
   mesh.updateVerticesData('position',data,false,false);
  }
 }
 function retire(c){
  const {root,viewer:v}=c;
  v._unitAttacks.delete(root);
  for(const mesh of c.fx)mesh.dispose(false,true);
  if(!root.isDisposed()){
   if(c.motion&&root._wc2VehicleMotion===c.motion)v.clearVehicleMotion(root);
   root.setPivotMatrix(c.before,c.post);root.computeWorldMatrix(true);
  }
  v._thinBatchRevision++;v._needsUpdate=true;
 }
 function stop(v,root){
  const clip=v._unitAttacks?.get(root);
  if(clip)retire(clip);
 }
 function clear(v){for(const c of v._unitAttacks?.values()||[])retire(c);updateHits(v,Infinity);}
 function begin(v,root,target,now,sequence=0){
  const file=root?._wc2ModelTargetFile,base=mounts[file];
  // Distant meshes can omit the tube entirely. Fire at the surviving mantlet.
  const level=v._importedStaticModels.get(root?._wc2ConvertedFile)?.lodLevel;
  const short=base?.short?.[level];
  const spec=short?{...base,ports:[short],tube:null}:base;
  if(!spec||!valid(root)||v.isStrategicOverview()||v.battle?._aiFastForwarding)return false;
  const kind=spec.kind,style=styles[kind];
  // Strafing intervals can be shorter than tracer flight. Keep earlier shots.
  const pass=v._unitAttacks?.get(root);
  if(kind==='fighter'&&pass?.kind===kind&&pass.uid===root._wc2UnitUid){
   // If two thresholds were crossed in one frame, separate their flashes.
   const at=Math.max(now-pass.started,pass.shots[pass.shots.length-1].at+30);
   pass.shots.push({at,end:at+style[1],port:local(spec.ports[sequence%spec.ports.length]),
    flash:shape(pass,'muzzle-core','hot'),jet:shape(pass,'muzzle-jet','amber'),tracer:shape(pass,'flight','hot')});
   pass.style=[...style];pass.style[1]+=at;
   return true;
  }
  stop(v,root);
  const c={viewer:v,root,file,spec,kind,style,target,started:now,uid:root._wc2UnitUid,
   air:aircraft.has(kind),sea:ocean.has(kind),fx:[],shots:[],before:root.getPivotMatrix().clone(),
   post:root.isUsingPostMultiplyPivotMatrix(),scale:Math.abs(root.scaling.x)||1};
  (v._unitAttacks??=new Map()).set(root,c);
  try{
   // Under resource pressure retain the mount and suspension animation.
   try{prepareTube(c);}catch(error){
    if(c.motion)v.clearVehicleMotion(root);
    c.motion=null;c.tubes=null;
    console.warn('[WC2] private barrel unavailable',file,error);
   }
   const ports=spec.ports;
   const count=kind==='panzer'?5:kind==='fighter'?1:ports.length;
   const launch=['aircraftcarrier','bomber','transportplane'].includes(kind);
   const interval=kind==='panzer'?125:kind==='rocket'?112:86;
   for(let i=0;i<count;i++){
    const at=style[0]+i*interval;
    const end=style[1]-(count-1-i)*interval;
    const shot={at,end,port:local(ports[(sequence+i)%ports.length])};
    // The first ground projectile leaves before recoil. Do not let the
    // frame interval move its launch point along the recoiling barrel.
    if(!i&&flights[kind])shot.origin=world(root,shot.port);
    if(!launch){
     shot.flash=shape(c,'muzzle-core',kind==='submarine'?'wake':'hot');
     shot.jet=shape(c,'muzzle-jet',kind==='submarine'?'wake':'amber');
     shot.tracer=shape(c,'flight',kind==='submarine'?'wake':'hot');
     if(kind==='rocket')shot.exhaust=shape(c,'rocket-exhaust','mist',.42);
    }
    if(kind==='transportplane')shot.cargo=shape(c,'airdrop','mist');
    if(!c.air)shot.plume=shape(c,'expansion',c.sea?'mist':'smoke',.5);
    c.shots.push(shot);
   }
   v._thinBatchRevision++;v._needsUpdate=true;
   return true;
  }catch(e){retire(c);console.warn('[WC2] attack visual skipped',file,e);return false;}
 }
 function animate(c,t){
  const {root,kind,style,scale,target}=c;
  const [delay,duration,travel,pitch,,radius]=style;
  let kick=0;
  for(const shot of c.shots){
   const dt=t-shot.at;
   if(dt>=0)kick+=Math.sin(Math.min(1,dt/48)*Math.PI/2)*Math.exp(-Math.max(0,dt-48)/126);
  }
  const p=t/duration;
  const finish=clamp((1-p)*5);
  // Bound cumulative recoil during rapid fire.
  if(kind==='fighter'||kind==='panzer')kick=Math.min(1.35,kick);
  kick*=finish;
  const load=delay?wave(t/delay):0;
  let z=pitch*(kick-.21*load),x=0,y=0,dx=-travel*kick;
  if(c.sea){
   x=.036*wave(p)*Math.sin(2*Math.PI*p);z=pitch*wave(p*1.2);
   y=-.011*wave(p);
   if(kind==='submarine')y=-.043*wave(p);
  }
  if(c.air){
   z=pitch*wave(p)*(kind==='fighter'?-1:1);
   x=(kind==='fighter'?.065:.045)*wave(p);
   y=(kind==='fighter'?-.025:.016)*wave(p);
  }
  const localPose=B.Matrix.RotationYawPitchRoll(0,x,z);
  localPose.setTranslationFromFloats(dx,y,0);
  root.setPreTransformMatrix(c.before.multiply(localPose));
  root.computeWorldMatrix(true);
  const slide=kick*Math.min(.079,(c.spec.tube?.[0]||0)*.00019);
  recoil(c,slide);
  for(const shot of c.shots){
   const elapsed=t-shot.at;
   if(elapsed<0||shot.hit)continue;
   const port=shot.port.clone();
   if(c.tubes){port.x-=slide;port.y-=slide*(c.spec.tube[2]||0);}
   const muzzle=world(root,port);
   const u=clamp(elapsed/(shot.end-shot.at));
   const size=radius*scale;
   if(shot.plume){
    const smoke=shot.origin||muzzle;
    const drift=elapsed*.001;
    orb(shot.plume,smoke.add(new V(-.10*drift,kind==='submarine'?0:.23*drift,.07*drift).scale(scale)),
     size*(.35+2.5*Math.sqrt(u)),.48*(1-u)**1.7);
   }
   if(shot.cargo){
    // Follow the tail only up to release. The existing canopy takes over.
    shot.origin??=muzzle;
    const point=shot.origin.add(new V(0,-.4*u*u*scale,0));
    orb(shot.cargo,point,size*1.15*(1-u*u),1-u**3);
   }
   if(!shot.tracer)continue;
   shot.origin??=muzzle;
   const a=shot.origin,dir=target.subtract(a),distance=dir.length();
   const water=kind==='submarine';
   const glow=clamp(1-elapsed/(kind==='fighter'?58:kind==='panzer'?90:139));
   orb(shot.flash,muzzle,size*.66*glow,1);
   const axis=dir.scale(1/Math.max(.0001,distance));
   const horizontal=Math.hypot(dir.x,dir.z);
   const rise=shot.rise??=riseAt(c.spec,horizontal,scale);
   axis.y+=4*rise/Math.max(.0001,distance);
   axis.normalize();
   streak(shot.jet,muzzle,muzzle.add(axis.scale(size*3.6*glow)),size*(water?.35:.94)*glow);
   const path=f=>{
    const point=V.Lerp(a,target,f);
    if(water){
     // Reach running depth promptly, then stay at the target waterline.
     point.y=target.y+(a.y-target.y)*(1-clamp(f*6))**2;
    }else point.y+=4*f*(1-f)*rise;
    return point;
   };
   const length=water?.36:kind==='rocket'?.16:.185;
   streak(shot.tracer,path(Math.max(0,u-length)),path(u),size*(water?.23:kind==='rocket'?.15:.09));
   if(shot.exhaust){
    streak(shot.exhaust,path(Math.max(0,u-.43)),path(Math.max(0,u-.08)),size*.24);
    shot.exhaust.material.alpha=.52*(1-u);
   }
   if(u>=1){
    for(const m of [shot.tracer,shot.exhaust,shot.plume,shot.jet,shot.flash])if(m)m.isVisible=false;
    impact(c,shot,c.started+t);
   }
  }
 }
 function tick(v,now){
  if(!v._unitAttacks?.size)return updateHits(v,now);
  for(const c of v._unitAttacks.values()){
   const r=c.root;
   if(!valid(r)||r._wc2UnitUid!==c.uid||r._wc2ModelTargetFile!==c.file||
      (c.motion&&r._wc2VehicleMotion!==c.motion)||v.isStrategicOverview()||
      v.battle?._aiFastForwarding){
    retire(c);continue;
   }
   try{
    const t=Math.max(0,now-c.started);
    animate(c,Math.min(t,c.style[1]));
    if(t>=c.style[1])retire(c);
   }
   catch(e){retire(c);console.warn('[WC2] attack visual retired',c.file,e);}
  }
  updateHits(v,now);
  v._thinBatchRevision++;
 }
 function ground(v,source,unit,target){
  const r=locate(v,source,unit.uid);
  if(!r||!duration(v,source,unit.uid))return false;
  const spec=mounts[r._wc2ModelTargetFile];
  const level=v._importedStaticModels.get(r._wc2ConvertedFile)?.lodLevel;
  const origin=world(r,local(spec.short?.[level]||spec.ports[0]));
  return begin(v,r,aim(v,target,origin,spec.kind,r),performance.now());
 }
 function air(v,entry,r){
  const now=performance.now();
  function target(){return entry._contact??=aim(v,v.battle.game.areas[entry.areaId],r.position,"fighter");}
  if(entry.departureDeck&&!entry._deckMotion){
   const carrier=v.meshes.get(entry.callbacks.sourceId)?.unit;
   if(mounts[carrier?._wc2ModelTargetFile]?.kind==='aircraftcarrier'){
    entry._deckMotion=begin(v,carrier,null,now);
   }
  }
  if(entry.id===10&&entry.fireCount>(entry._attackPass||0)){
   for(let j=entry._attackPass||0;j<entry.fireCount;j++)begin(v,r,target(),now,j);
   entry._attackPass=entry.fireCount;
  }else if(!entry._attackPass&&((entry.id===12&&entry.arrived)||entry.bombs?.length)){
   entry._attackPass=1;begin(v,r,null,now);
  }
 }
 function releasePoint(root){
  const spec=mounts[root?._wc2ModelTargetFile];
  return spec&&valid(root)?world(root,local(spec.ports[0])):null;
 }
 global.WC2UnitAttacks={aim,duration,ground,air,tick,clear,stop,releasePoint};
})(window);
