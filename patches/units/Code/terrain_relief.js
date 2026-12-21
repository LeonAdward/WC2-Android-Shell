/* Compact visual terrain. The stock flight-cost raster remains separate. */
(function(global){
 'use strict';
 const cols=35,rows=19,size=1024,width=35480,height=19200;
 const vertices=65*65,record=vertices*6+256,header=4*(1+cols*rows);
 const views=new WeakMap();
 const plain=new Uint16Array([2,0,1,2,1,3]);
 function directory(data){
  let index=views.get(data);
  if(index)return index;
  index=new Uint32Array(data,0,cols*rows+1);
  if(index[0]!==0x31524657)throw Error('Invalid relief atlas');
  let end=header;
  for(let i=1;i<index.length;i++){
   if(!index[i])continue;
   if(index[i]!==end)throw Error('Invalid relief tile '+i);
   end+=record;
  }
  if(end!==data.byteLength)throw Error('Truncated relief atlas');
  views.set(data,index);
  return index;
 }
 // Each fan keeps all edge vertices, so adjacent patches and adjacent
 // tiles may change resolution independently without cracks.
 const rim=[0,1,2,3,4,69,134,199,264,263,262,261,260,195,130,65,0];
 function indices(flags,level){
  let count=8192;
  for(let i=0;i<256;i++)if(flags[i]<=level)count-=16;
  const out=new Uint16Array(count*3);
  let p=0;
  for(let i=0;i<256;i++){
   const base=(i>>4)*260+(i&15)*4;
   if(flags[i]<=level){
    for(let j=0;j<16;j++){
     out[p++]=base+132;out[p++]=base+rim[j];out[p++]=base+rim[j+1];
    }
   }else{
    for(let z=0;z<4;z++)for(let x=0;x<4;x++){
     const a=base+z*65+x;
     out[p++]=a+65;out[p++]=a;out[p++]=a+1;
     out[p++]=a+65;out[p++]=a+1;out[p++]=a+66;
    }
   }
  }
  return out;
 }
 function install(mesh,raw,id,data,B,level=0){
  const offset=directory(data)[id];
  if(offset===undefined)throw Error('Unknown map tile '+id);
  const x=(id-1)%cols,z=Math.floor((id-1)/cols);
  const w=Math.min(size,width-x*size)*.012,d=Math.min(size,height-z*size)*.012;
  const n=offset?64:1,count=(n+1)**2;
  const positions=new Float32Array(count*3),uvs=new Float32Array(count*2);
  const heights=offset?new Uint16Array(data,offset,count):null;
  const flags=offset?new Uint8Array(data,offset+vertices*6,256):null;
  const light=offset?new Uint8Array(data,offset+vertices*2,4*count):
   new Uint8Array([128,255,128,0,128,255,128,0,128,255,128,0,128,255,128,0]);
  for(let j=0,k=0;j<=n;j++)for(let i=0;i<=n;i++,k++){
   positions[3*k]=(i/n-.5)*w;positions[3*k+1]=.045+(offset?heights[k]*.0001:0);
   positions[3*k+2]=(j/n-.5)*d;uvs[k*2]=i/n;uvs[k*2+1]=j/n;
  }
  const vertex=new B.VertexData();
  vertex.positions=positions;vertex.uvs=uvs;vertex.indices=offset?indices(flags,level):plain;
  vertex.applyToMesh(mesh,false);
  mesh.setVerticesBuffer(new B.VertexBuffer(mesh.getEngine(),light,'reliefData',
    {size:4,stride:4,type:B.VertexBuffer.UNSIGNED_BYTE,normalized:true,useBytes:true}),true,count);
  mesh._wc2Relief={flags,level,heights};
 }
 function sample(heights,flags,level,x,z){
  if(!heights)return 0;
  x=Math.max(0,Math.min(64,x));z=Math.max(0,Math.min(64,z));
  const i=Math.min(63,Math.floor(x)),j=Math.min(63,Math.floor(z));
  if(level&&flags[(j>>2)*16+(i>>2)]<=level){
   const cx=(i&~3)+2,cz=(j&~3)+2;
   const dx=x-cx,dz=z-cz,r=Math.max(Math.abs(dx),Math.abs(dz))*.5;
   const center=heights[cz*65+cx];
   if(!r)return center*.0001;
   const side=Math.abs(dx)>Math.abs(dz);
   const a=(side?dz:dx)/r;
   const k=Math.min(1,Math.max(-2,Math.floor(a))),f=a-k;
   const b=(cz+(side?k:Math.sign(dz)*2))*65+cx+(side?Math.sign(dx)*2:k);
   return (center*(1-r)+r*(heights[b]*(1-f)+heights[b+(side?65:1)]*f))*.0001;
  }
  const a=j*65+i,u=x-i,v=z-j;
  return .0001*(u+v<=1?heights[a]*(1-u-v)+heights[a+1]*u+heights[a+65]*v:
   heights[a+66]*(u+v-1)+heights[a+1]*(1-v)+heights[a+65]*(1-u));
 }
 function heightAt(data,px,pz,surface){
  const x=Math.min(cols-1,Math.max(0,Math.floor(px/size))),z=Math.min(rows-1,Math.max(0,Math.floor(pz/size)));
  const offset=directory(data)[z*cols+x+1];
  if(!offset)return 0;
  return sample(surface?.heights||new Uint16Array(data,offset,vertices),surface?.flags,surface?.level||0,
   (px-x*size)*64/Math.min(size,width-x*size),(pz-z*size)*64/Math.min(size,height-z*size));
 }
 // Leave a flat underlay at transitions to a streaming tile. Otherwise
 // oblique views see the clear colour between the coast and flat paper.
 function syncBackdrop(viewer,tile,enabled){
  const back=viewer._residentGround?.backdrops;
  if(!back)return;
  if(!viewer.visualTerrain()){back.get(tile.key)?.setEnabled(!enabled);return;}
  if(tile._reliefBackdrop===enabled)return;
  tile._reliefBackdrop=enabled;
  const id=tile.tileIndex;
  const shown=k=>k===id?enabled:viewer.tiles.get('hd-'+k)?.mesh?.isEnabled();
  const sync=k=>{
   const base=back.get('hd-'+k);
   if(!base)return;
   const col=(k-1)%cols;
   const interior=shown(k)&&(!col||shown(k-1))&&(col===cols-1||shown(k+1))&&
     (k<=cols||shown(k-cols))&&(k>cols*(rows-1)||shown(k+cols));
   base.setEnabled(!interior);
  };
  sync(id);
  if(tile.tileX)sync(id-1);
  if(tile.tileX<cols-1)sync(id+1);
  if(tile.tileZ)sync(id-cols);
  if(tile.tileZ<rows-1)sync(id+cols);
 }
 function lod(viewer){
  const alt=viewer.cameraAltitude(),previous=viewer._visualLod;
  if(alt>(previous===2?19:21))return 2;
  return alt>(previous>0?10:12)?1:0;
 }
 function update(viewer){
  if(!viewer._reliefAtlas)return;
  const next=lod(viewer);
  if(viewer._visualLod===next&&!viewer._pendingRelief)return;
  viewer._visualLod=next;viewer._pendingRelief=false;
  let allowed=3;
  for(const tile of viewer.tiles.values()){
   const m=tile.mesh,r=m?._wc2Relief;
   if(!tile.terrainReady||!r?.flags||r.level===next)continue;
   if(!allowed--){viewer._pendingRelief=true;viewer._needsUpdate=true;break;}
   // The flag clone shares the same Geometry and index buffer.
   m.setIndices(indices(r.flags,next),vertices,false);
   r.level=next;tile._wc2HeightBuckets=null;
   viewer.p34TerrainGeometryChanged(tile);
   tile._surfaceVersion=++viewer._terrainVisibilityEpoch;
  }
 }
 global.WC2Relief={directory,install,heightAt,update,lod,syncBackdrop};
})(window);
