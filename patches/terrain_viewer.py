"""Integrate the atlas into the existing tile lifetime and upload budget."""
from terrain_ground import _replace as edit, _section as section


def viewer(s):
    s=edit(s,'    const terrainTemplate={world3d:true,version:17};',"""    // Keep the original heights for gameplay costs only. The visual
    // surface is shared by GPU terrain, map picking, units and facilities.
    const url=new URL('wc2-world3d/relief.bin',document.baseURI);
    const response=await fetch(url.href,signal?{signal}:undefined);
    if(!response.ok)throw Error('World relief missing HTTP '+response.status);
    const relief=await response.arrayBuffer();assertCurrent();
    global.WC2Relief.directory(relief);
    this._reliefAtlas=relief;
    const terrainTemplate={world3d:true,version:17};""")
    s=edit(s,'     let raw=this._terrainBinaryCache.get(tile.tileIndex);',"""     const atlas=this.visualTerrain();
     let raw;
     if(!atlas){
     raw=this._terrainBinaryCache.get(tile.tileIndex);""")
    s=edit(s,'     let terrainSubmissionMs=0;','     }\n     let terrainSubmissionMs=0;')
    s=edit(s,'      const vertex=new B.VertexData();\n      const nv=new DataView(raw)',"""      if(atlas){
       global.WC2Relief.install(tile.mesh,null,tile.tileIndex,atlas,B,global.WC2Relief.lod(this));
       this.p34TerrainGeometryChanged(tile);
      }else{
      const vertex=new B.VertexData();
      const nv=new DataView(raw)""")
    s=edit(s,'      tile.mesh.refreshBoundingInfo();tile.mesh.freezeWorldMatrix();tile.terrainReady=true;',
           '      }\n      tile.mesh.refreshBoundingInfo();tile.mesh.freezeWorldMatrix();tile.terrainReady=true;')
    s=edit(s,'   terrainTriangleHeight(worldX,worldZ){',"""   visualTerrain(){
    const g=this.battle?.geometry;
    return g?.babylonOnlyMap&&g.mapWidth===35480&&g.mapHeight===19200&&g.tileSize===1024?this._reliefAtlas:null;
   }
   terrainTriangleHeight(worldX,worldZ){""")
    s=edit(s,'    if(!mesh||!tile.terrainReady||!mesh.isEnabled())return null;',"""    if(!mesh||!tile.terrainReady||!mesh.isEnabled())return null;
    if(mesh._wc2Relief)return global.WC2Relief.heightAt(this._reliefAtlas,worldX*K,worldZ*K,mesh._wc2Relief);""")
    s=edit(s,'    const grid=this._world3dHeightGrid;',"""    const atlas=this.visualTerrain();
    if(atlas)return global.WC2Relief.heightAt(atlas,worldX*K,worldZ*K);
    const grid=this._world3dHeightGrid;""")
    s=edit(s,'    this.drainViewportUnitBuilds();\n    // After admission','    global.WC2Relief.update(this);\n    this.drainViewportUnitBuilds();\n    // After admission')
    s=edit(s,'       terrainSource:this._terrainCacheBytes,','       terrainSource:this._terrainCacheBytes+(this._reliefAtlas?.byteLength||0),')
    # Luxembourg is closed in some scenarios. Show the original neutral
    # artwork only when the surrounding playable regions are open.
    s=edit(s,' const DECORATIVE_LAND_OWNER=',""" const enclosedLand=(areas,id)=>id===3297&&!areas[id]?.enabled&&
  [3204,3265,3339].every(k=>areas[k]?.enabled);
 const DECORATIVE_LAND_OWNER=""")
    s=edit(s,'const decorative=wc2DisabledArtVisible(this.battle.game.id,i);',
           'const decorative=wc2DisabledArtVisible(this.battle.game.id,i)||enclosedLand(areas,i);')
    s=section(s,' // Delta rows encode the same interior IDs',' class WC2BabylonBattle{','')
    s=section(s,"    const response=await fetch(new URL(prefix+'hd_edge_runs.bin'",'    const material=new B.ShaderMaterial(\'opened-terrain-colour\'',"""    const ground=this._residentGround;
    ground.streaming=new Map();
""")
    s=edit(s,'    material.backFaceCulling=false;material.disableDepthWrite=true;\n    this.bindAttackRange(material);',
           '    material.backFaceCulling=false;\n    this.bindAttackRange(material);')
    s=section(s,'    let cursor=8,first=null,meshBytes=0;', '    this.ensureZonePalette();','')
    s=section(s,'    const {markWidth,markHeight,markScale,mapWidth,mapHeight}=geometry;\n    const {mark,game}=this.battle;', '    const url=file=>new URL(\'wc2-static/ground/resident_province_quads.', '')
    s=section(s,'    ground.flagFallback=new Map();','   async buildFlagBorderMeshes(raw,current){',"""    ground.flagMaterials=[];
    await this.buildFlagBorderMeshes(borderRaw,current);
   }
   syncStreamingTerrain(){
    const ground=this._residentGround,atlas=this.visualTerrain();
    if(!ground?.streaming||!atlas)return;
    const g=this.battle.geometry,{mark,game}=this.battle;
    const needed=new Set();
    for(const {key,i,j} of this.getRequiredHdTiles(false)){
     if(this.tiles.get(key)?.mesh?.isEnabled())continue;
     needed.add(key);
     if(ground.streaming.has(key))continue;
     const id=j*g.tileCols+i+1;
     const mesh=new B.Mesh('stream-terrain-'+key,this.scene);
     global.WC2Relief.install(mesh,null,id,atlas,B,global.WC2Relief.lod(this));
     const x0=i*g.tileSize,z0=j*g.tileSize;
     const w=Math.min(g.tileSize,g.mapWidth-x0),d=Math.min(g.tileSize,g.mapHeight-z0);
     mesh.position.set((x0+w/2)/K,-.045,(z0+d/2)/K);
     mesh.scaling.x=mesh.scaling.z=WORLD_MAP_ENLARGE;
     const uv=mesh.getVerticesData('uv'),indices=mesh.getIndices();
     const visible=[];
     for(let n=0;n<indices.length;n+=3){
      const a=indices[n]*2,b=indices[n+1]*2,c=indices[n+2]*2;
      const x=Math.floor((x0+w*(uv[a]+uv[b]+uv[c])/3)/g.markScale);
      const z=Math.floor((z0+d*(uv[a+1]+uv[b+1]+uv[c+1])/3)/g.markScale);
      const cell=z*g.markWidth+x,zone=mark.getUint16(8+2*cell,true);
      if(game.areas[zone]?.enabled||enclosedLand(game.areas,zone)||
         wc2DisabledArtVisible(game.id,zone===65535?WC2_DISABLED_ART_CELLS.get(cell):zone))
       visible.push(a/2,b/2,c/2);
     }
     for(let k=0;k<uv.length;k+=2){
      uv[k]=(x0+w*uv[k])/g.mapWidth;uv[k+1]=(z0+d*uv[k+1])/g.mapHeight;
     }
     mesh.setVerticesData('uv',uv);
     mesh.setIndices(new Uint16Array(visible));
     mesh.material=ground.backdropMaterial;mesh.isPickable=false;
     mesh.freezeWorldMatrix();ground.streaming.set(key,mesh);
    }
    for(const [key,m] of ground.streaming)if(!needed.has(key)){
     m.dispose();ground.streaming.delete(key);
    }
   }
""")
    s=edit(s,'    global.WC2Relief.update(this);','    global.WC2Relief.update(this);this.syncStreamingTerrain();')
    s=edit(s,'    this._residentGround?.backdrops?.get(tile.key)?.setEnabled(!enabled);',"""    const pending=this._residentGround?.streaming?.get(tile.key);
    if(enabled&&pending){pending.dispose();this._residentGround.streaming.delete(tile.key);}""")
    s=edit(s,'this._residentGround?.backdrops?.has(key)','this._residentGround?.streaming?.has(key)')
    s='\n'.join(line for line in s.split('\n') if '?.flagFallback?.' not in line and '?.backdrops?.' not in line)
    return s.replace('(tile.mesh?.getTotalVertices?.()||0)*20+(tile.mesh?.getTotalIndices?.()||0)*4',
                     '(tile.mesh?.getTotalVertices?.()||0)*(tile.mesh?._wc2Relief?24:20)+(tile.mesh?.getTotalIndices?.()||0)*(tile.mesh?._wc2Relief?2:4)')
