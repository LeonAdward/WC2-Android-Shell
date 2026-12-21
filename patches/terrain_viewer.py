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
    s=edit(s,'    this._residentGround?.backdrops?.get(tile.key)?.setEnabled(!enabled);',
           '    global.WC2Relief.syncBackdrop(this,tile,enabled);')
    s=edit(s,'    this._residentGround?.backdrops?.get(key)?.setEnabled(true);',
           '    global.WC2Relief.syncBackdrop(this,t,false);')
    # The independent preview is drawn on the flat paper during streaming.
    # Its quads span entire rows and cannot follow an undulating surface.
    s=edit(s,'pos.push(x,this.groundHeightAtWorldPoint(x,z,game.areas[id]),z);',
           'pos.push(x,this.visualTerrain()?-.045:this.groundHeightAtWorldPoint(x,z,game.areas[id]),z);')
    return s.replace('(tile.mesh?.getTotalVertices?.()||0)*20+(tile.mesh?.getTotalIndices?.()||0)*4',
                     '(tile.mesh?.getTotalVertices?.()||0)*(tile.mesh?._wc2Relief?24:20)+(tile.mesh?.getTotalIndices?.()||0)*(tile.mesh?._wc2Relief?2:4)')
