/* Babylon map combat. No access to damage, cost, RNG or the combat resolver.
 * Stage motion in local model space before the viewer collects instance matrices. */
(function(global){
 'use strict';
 const B=global.BABYLON, V=B.Vector3, mounts=global.WC2AttackMounts;
 const clamp=t=>Math.max(0,Math.min(1,t));
 const wave=t=>Math.sin(Math.PI*clamp(t));
 const local=port=>V.FromArray(port).scale(.001);
 const styles={
  // wind-up, last impact, recoil distance, pitch, arc, flash radius
  panzer:[98,520,.022,.024,.025,.052],
  tank:[155,610,.054,.052,.07,.088],
  heavytank:[184,700,.063,.061,.085,.113],
  artillery:[188,820,.058,.055,.23,.102],
  rocket:[145,980,.022,.027,.27,.075],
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
 const ocean=new Set(['destroyer','cruiser','battleship','transportship','submarine','aircraftcarrier']);
 const aircraft=new Set(['fighter','bomber','transportplane']);
 const colors={hot:[1,.91,.47],amber:[1,.39,.047],mist:[.66,.72,.76],smoke:[.38,.355,.314],wake:[.65,.91,.99]};
 function shape(clip,name,color,opacity=1){
  const scene=clip.viewer.scene;
  const flare=name==='muzzle-jet'&&clip.kind!=='submarine';
  const mesh=flare?new B.Mesh(name,scene):B.MeshBuilder.CreateSphere(name,{diameter:2,segments:4},scene);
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
 function clear(v){for(const c of v._unitAttacks?.values()||[])retire(c);}
 function begin(v,root,target,now,sequence=0){
  const file=root?._wc2ModelTargetFile,base=mounts[file];
  // Distant meshes can omit the tube entirely. Fire at the surviving mantlet.
  const level=v._importedStaticModels.get(root?._wc2ConvertedFile)?.lodLevel;
  const short=base?.short?.[level];
  const spec=short?{...base,ports:[short],tube:null}:base;
  if(!spec||!valid(root)||v.isStrategicOverview()||v.battle?._aiFastForwarding)return false;
  const kind=spec.kind,style=styles[kind];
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
   const count=kind==='panzer'?3:kind==='fighter'?1:ports.length;
   const launch=['aircraftcarrier','bomber','transportplane'].includes(kind);
   for(let i=0;i<count;i++){
    const at=style[0]+i*(kind==='rocket'?112:kind==='panzer'?84:86);
    const end=style[1]-(count-1-i)*(kind==='rocket'?62:42);
    const shot={at,end,port:local(ports[(sequence+i)%ports.length])};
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
  const [delay,duration,travel,pitch,arc,radius]=style;
  let kick=0;
  for(const shot of c.shots){
   const dt=t-shot.at;
   if(dt>=0)kick+=Math.sin(Math.min(1,dt/48)*Math.PI/2)*Math.exp(-Math.max(0,dt-48)/126);
  }
  const p=t/duration;
  const finish=clamp((1-p)*5);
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
  if(c.spec.reverse){dx=-dx;z=-z;}
  const localPose=B.Matrix.RotationYawPitchRoll(0,x,z);
  localPose.setTranslationFromFloats(dx,y,0);
  root.setPreTransformMatrix(c.before.multiply(localPose));
  root.computeWorldMatrix(true);
  const slide=kick*Math.min(.079,(c.spec.tube?.[0]||0)*.00019);
  recoil(c,slide);
  for(const shot of c.shots){
   const elapsed=t-shot.at;
   if(elapsed<0)continue;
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
   const glow=clamp(1-elapsed/(kind==='fighter'?78:139));
   orb(shot.flash,muzzle,size*.66*glow,1);
   const axis=dir.scale(1/Math.max(.0001,distance));
   if(kind==='rocket')axis.y+=.65;
   streak(shot.jet,muzzle,muzzle.add(axis.scale(size*3.6*glow)),size*(water?.35:.94)*glow);
   const path=f=>{
    const point=V.Lerp(a,target,f);
    point.y+=4*f*(1-f)*Math.min(distance*arc,scale*1.45);
    return point;
   };
   const length=water?.36:kind==='rocket'?.16:.185;
   streak(shot.tracer,path(Math.max(0,u-length)),path(u),size*(water?.23:kind==='rocket'?.15:.09));
   if(shot.exhaust){
    streak(shot.exhaust,path(Math.max(0,u-.43)),path(Math.max(0,u-.08)),size*.24);
    shot.exhaust.material.alpha=.52*(1-u);
   }
   if(u>=1)shot.tracer.isVisible=false;
  }
 }
 function tick(v,now){
  if(!v._unitAttacks?.size)return;
  for(const c of v._unitAttacks.values()){
   const r=c.root;
   if(!valid(r)||r._wc2UnitUid!==c.uid||r._wc2ModelTargetFile!==c.file||
      (c.motion&&r._wc2VehicleMotion!==c.motion)||v.isStrategicOverview()||
      v.battle?._aiFastForwarding||now-c.started>=c.style[1]){
    retire(c);continue;
   }
   try{animate(c,Math.max(0,now-c.started));}
   catch(e){retire(c);console.warn('[WC2] attack visual retired',c.file,e);}
  }
  v._thinBatchRevision++;
 }
 function ground(v,source,unit,to,target){
  const r=locate(v,source,unit.uid);
  if(!r||!duration(v,source,unit.uid))return false;
  return begin(v,r,new V(to.x,v.areaHeight(target)+(target.sea?.09:.31),to.z),performance.now());
 }
 function air(v,entry,r){
  const now=performance.now(),factor=entry.sortie?.scale||.012;
  function target(){return new V(entry.target[0]*factor,v.areaHeight(v.battle.game.areas[entry.areaId])+.09,entry.target[1]*factor);}
  if(entry.departureDeck&&!entry._deckMotion){
   const carrier=v.meshes.get(entry.callbacks.sourceId)?.unit;
   if(mounts[carrier?._wc2ModelTargetFile]?.kind==='aircraftcarrier'){
    entry._deckMotion=begin(v,carrier,null,now);
   }
  }
  if(entry.id===10&&entry.fireCount>(entry._attackPass||0)){
   entry._attackPass=entry.fireCount;
   begin(v,r,target(),now,entry.fireCount-1);
  }else if(!entry._attackPass&&((entry.id===12&&entry.arrived)||entry.bombs?.length)){
   entry._attackPass=1;begin(v,r,null,now);
  }
 }
 function releasePoint(root){
  const spec=mounts[root?._wc2ModelTargetFile];
  return spec&&valid(root)?world(root,local(spec.ports[0])):null;
 }
 global.WC2UnitAttacks={duration,ground,air,tick,clear,stop,releasePoint};
})(window);
