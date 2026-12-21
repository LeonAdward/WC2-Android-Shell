// Uses the production Babylon terrain program and topography. The two input
// masks sample geographic IDs only. The paper and political colours are test
// values, so this test also runs on CI without the game's map textures.
'use strict';

async function terrainQA() {
 const atlas = await (await fetch('wc2-world3d/relief.bin')).arrayBuffer();
 // A streamed neighbour must reveal the flat underlay on both sides
 // before its raised edge disappears. Also cover the first/last column.
 for(const id of [1,35,294,665]){
  const tiles=new Map(),backdrops=new Map();
  const v={visualTerrain:()=>atlas,tiles,_residentGround:{backdrops}};
  const key='hd-'+id;
  for(const k of [id,id-1,id+1,id-35,id+35]){
   if(k<1||k>665||Math.abs((id-1)%35-(k-1)%35)>1)continue;
   const name='hd-'+k;
   tiles.set(name,{tileIndex:k,tileX:(k-1)%35,tileZ:Math.floor((k-1)/35),key:name,mesh:{isEnabled:()=>true}});
   backdrops.set(name,{setEnabled(value){this.active=value;}});
  }
  WC2Relief.syncBackdrop(v,tiles.get(key),true);
  check(backdrops.get(key).active===false,'flat paper beneath complete relief');
  const neighbor=tiles.get('hd-'+(id>35?id-35:id+35));
  WC2Relief.syncBackdrop(v,neighbor,false);
  check(backdrops.get(key).active&&backdrops.get(neighbor.key).active,'streaming underlay missing');
  WC2Relief.syncBackdrop(v,neighbor,true);
  check(!backdrops.get(key).active,'underlay retained after streaming');
 }
 const images = {}, rows = [];
 engine.setSize(960, 600);
 for (const id of [294, 130]) {
  const ids = new Uint16Array(await (await fetch('terrain-'+id+'.u16')).arrayBuffer());
  check(ids.length === 128*128, 'terrain numeric fixture');
  const scene = new B.Scene(engine);
  scene.clearColor = new B.Color4(.06, .09, .13, 1);
  const camera = new B.ArcRotateCamera('terrain-camera', Math.PI/2, .84, 12, new V(0, 1.1, 0), scene);
  camera.mode = B.Camera.ORTHOGRAPHIC_CAMERA;
  const context = Object.create(viewer);
  Object.assign(context, {
   camera, scene, _cameraAltitudeLimits:{min:3,max:30}, _reliefAtlas:atlas,
   battle:{geometry:{tileSize:1024,tileCols:35,tileRows:19}}, tiles:new Map()
  });
  const tex = (data,w,h) => {
   const t = B.RawTexture.CreateRGBATexture(data,w,h,scene,false,false,B.Texture.NEAREST_SAMPLINGMODE);
   t.wrapU = t.wrapV = B.Texture.CLAMP_ADDRESSMODE;
   return t;
  };
  const index = new Uint8Array(128*128*4), paper = new Uint8Array(index.length);
  const palette = new Uint8Array(128*64*4), owners = new Uint8Array(palette.length);
  const colours = [[58,142,148,178],[195,92,70,178],[170,141,76,178],[77,125,172,178]];
  const selected = (ids[64*128+64]&32767)-1;
  for(let i=0;i<ids.length;i++) {
   const plus=ids[i]&32767, water=ids[i]>>>15, slot=4*(plus-1);
   index.set([plus&255,plus>>>8,water?0:255,255],4*i);
   paper.set(water?[61,124,153,255]:[210,198,160,255],4*i);
   owners.set(water?[0,255,0,64]:[1,1,0,255],slot);
   if(!water)palette.set(colours[plus%4],slot);
  }
  const blank = tex(Uint8Array.of(0,0,0,0),1,1);
  const samplers = {
   baseTexture:tex(paper,128,128), zoneTexture:blank, zoneIndexTexture:tex(index,128,128),
   zonePaletteTexture:tex(palette,128,64), countryFlagLookupTexture:tex(owners,128,64),
   tintMaskTexture:blank, countryFlagPatternTexture:blank, countryFlagBoundsTexture:blank, attackRangeRays:blank
  };
  const params = {
   zoneUV:new B.Vector4(0,0,1,1), zoneIndexUV:new B.Vector4(0,0,1,1),
   zoneColourCells:new B.Vector2(128,128), baseTexelStep:new B.Vector2(1/128,1/128),
   tintMaskCells:B.Vector2.Zero(), borderTexelStep:B.Vector2.Zero(), attackRangeUV:B.Vector4.Zero(),
   selectionTint:new B.Color3(1,.9,.23), selectionPulse:.8, selectedID:selected,
   independentFlagLayer:1, zoneMode:1, selectionActive:0, provinceLinesEnabled:1,
   useResidentColour:0, residentBackdrop:0, borderMetaEnabled:0, flagDetail:0,
   flagViewBlend:0, flagOpaque:0, flagMapAspect:19200/35480
  };
  check(selected>=0&&selected<8192,'selection ID');
  let previous;
  for(const lod of [0,1,2]){
   const altitude=[3,16,30][lod];
   camera.beta=[.87,.65,.38][lod];
   camera.radius=altitude/Math.cos(camera.beta);
   const span=[5.6,6.6,8.25][lod];
   camera.orthoTop=span*.625;camera.orthoBottom=-span*.625;
   camera.orthoRight=span;camera.orthoLeft=-span;
   const strength=context.terrainReliefStrength();
   check(strength>0 && strength<=1 && (!previous||strength<previous.strength),'terrain strength');
   const mesh=new B.Mesh('terrain-'+id+'-'+lod,scene);
   mesh.position.y=-.045;mesh.scaling.x=mesh.scaling.z=1.2;
   WC2Relief.install(mesh,null,id,atlas,B,lod);
   context.tiles.set('hd-'+id,{mesh,terrainReady:true});
   check(mesh.isVerticesDataPresent('reliefData'),'missing relief attribute');
   // Match production height interpolation to Babylon rays against rendered
   // triangles. The camera test centres each tile on the origin.
   let maxError=0;
   mesh.computeWorldMatrix(true);
   for(let j=0;j<45;j++){
    const u=((j*149)%1009+.37)/1009, v=((j*311)%1013+.91)/1013;
    const px=((id-1)%35+u)*1024,pz=(Math.floor((id-1)/35)+v)*1024;
    const eye=new V((u-.5)*1024*.0144,10,(v-.5)*1024*.0144);
    const ray=new B.Ray(eye,B.Axis.Y.scale(-1));
    const sample=context.terrainTriangleHeight(px*.0144,pz*.0144);
    const hit=ray.intersectsMesh(mesh,false);
    check(hit.hit&&Number.isFinite(sample),'uncovered terrain point');
    maxError=Math.max(maxError,Math.abs(hit.pickedPoint.y-sample));
   }
   check(maxError<.0001,'height/triangle disagreement: '+maxError);
   const triangles=mesh.getTotalIndices()/3;
   check(triangles>0 && (!previous||triangles<=previous.triangles),'terrain LOD regression');
   const mat = mesh.material = new B.ShaderMaterial('terrain-check',scene,{vertex:'wc2Terrain',fragment:'wc2Terrain'},{
    attributes:['position','uv'],uniforms:['worldViewProjection',...Object.keys(params)],samplers:Object.keys(samplers)
   });
   mat.backFaceCulling=false;
   for(const [k,v] of Object.entries(params)) {
    if(typeof v==='number') mat.setFloat(k,v);
    else if(v instanceof B.Vector2)mat.setVector2(k,v);
    else if(v instanceof B.Color3)mat.setColor3(k,v);
    else mat.setVector4(k,v);
   }
   for(const [k,t] of Object.entries(samplers))mat.setTexture(k,t);
   context.bindTerrainRelief(mesh,mat);
   context.applyTerrainIndex(mat,samplers.zoneIndexTexture);
   await mat.forceCompilationAsync(mesh);
   check(mat.isReady(mesh),'incomplete terrain material');
   const draw=async(name,light,tint,active=0)=>{
    mat.setFloat('reliefStrength',light);mat.setFloat('zoneMode',tint);mat.setFloat('selectionActive',active);
    scene.render();
    if(name)images['terrain-'+id+'-'+name]=engine.getRenderingCanvas().toDataURL('image/png').split(',')[1];
    return engine.readPixels(0,0,960,600);
   };
   const off=await draw('',0,1);
   const lit=await draw(lod===0?'political':lod===2?'far':'',strength,1);
   const row={id,lod,triangles,strength,maxError};
   if(lod===0){
    const neutral=await draw(id===294?'paper':'',strength,0);
    const selectedPixels=id===294?await draw('selected',strength,1,1):null;
    let shaded=0,tinted=0,highlighted=0,sea=0;
    for(let i=0;i<lit.length;i+=4){
     const d=Math.abs(lit[i]-off[i])+Math.abs(lit[i+1]-off[i+1])+Math.abs(lit[i+2]-off[i+2]);
     if(d>4)shaded++;
     if(Math.abs(lit[i]-neutral[i])>10)tinted++;
     if(selectedPixels&&Math.abs(selectedPixels[i+2]-lit[i+2])>20)highlighted++;
     if(lit[i]===61&&lit[i+1]===124&&lit[i+2]===153)sea++;
    }
    check(shaded>250,'no lit slopes on tile '+id);
    check(tinted>5000,'missing ownership tint');
    if(selectedPixels)check(highlighted>500,'selection not visible');
    if(id===130)check(sea>1000,'sea tint leak');
    Object.assign(row,{shaded,tinted,highlighted,sea});
   }
   previous=row;rows.push(row);
   mesh.dispose();mat.dispose();
  }
  scene.dispose();
 }
 return {rows,images};
}
