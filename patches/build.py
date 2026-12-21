"""Bake the Android overlay from WC2 Babylon 7 GUI and Grip10. No APK output."""
import hashlib,sys,zipfile
import terrain_ground,terrain_shader,terrain_viewer
from pathlib import Path
here=Path(__file__).parent
def read(z,name):
    return z.read('assets/'+name)
def update(s,a,b):
    if s.count(a)!=1:raise ValueError('Expected one match for '+a)
    return s.replace(a,b)
def viewer(s):
    s=update(s,'   faceMapAttack(source,target,uid=null){','''   unitAttackDuration(source,uid){
    return global.WC2UnitAttacks.duration(this,source,uid);
   }
   faceMapAttack(source,target,uid=null){''')
    s=update(s,"    if(unit.type==='infantry'){\n     const height=",'''    if(this.unitAttackDuration(source,unit.uid)){
     if(!global.WC2UnitAttacks.ground(this,source,unit,target))return false;
     if(unit.type==='submarine')this.playSubmarineAttack(unit.uid);
    }else if(unit.type==='infantry'&&!source.sea){
     const height=''')
    s=update(s,'    const animated=!!(now<this._infantryFxUntil','    const animated=!!(this._unitAttacks?.size||now<this._infantryFxUntil')
    s=update(s,'    this.applyFrontUnitOrbit();\n    this.updateImportedThinBatches();','    this.applyFrontUnitOrbit();\n    global.WC2UnitAttacks.tick(this,now);\n    this.updateImportedThinBatches();')
    s=update(s,'try{if(this.updateFrontOrbitThinMatrix(now))return;}','try{if(!this._unitAttacks?.size&&this.updateFrontOrbitThinMatrix(now))return;}')
    s=update(s,'   disposeScene(){','   disposeScene(){\n    global.WC2UnitAttacks.clear(this);')
    s=update(s,'   recycleUnit(root){','   recycleUnit(root){\n    global.WC2UnitAttacks.stop(this,root);')
    s=update(s,'    if(b._aiFastForwarding)return;\n    // The pause','    if(b._aiFastForwarding){global.WC2UnitAttacks.clear(this);return;}\n    // The pause')
    s=update(s,'(this._transitVisual?.unit?._wc2VehicleMotion?.bytes||0);','''(this._transitVisual?.unit?._wc2VehicleMotion?.bytes||0)+
     (this._unitAttacks?.size?Array.from(this._unitAttacks.values()).reduce((n,c)=>n+(c.motion?.bytes||0),0):0);''')
    s=update(s,"const height=this.areaHeight(target)+.045+(target.sea ? .35 : .61);", "const point=global.WC2UnitAttacks.aim(this,target,root?.position);")
    s=update(s,"'fire',.96,[to.x,height,to.z]", "'fire',.96,point.asArray()")
    s=update(s,"const animated=!!(this._unitAttacks?.size||","const animated=!!(this._unitImpacts?.size||this._unitAttacks?.size||")
    return s
def battle(s):
    s=update(s,"  if(unit?.type!=='infantry'||source?.sea||!target||this._aiFastForwarding||","  if(!unit||!target||this._aiFastForwarding||")
    s=update(s,"  if(!viewer.faceMapAttack(source,target,unit.uid))return false;\n  this._rifleVolley={dueAt:performance.now()+960,commit};","""  const ms=unit.type==='infantry'&&!source.sea?960:viewer.unitAttackDuration?.(source,unit.uid);
  if(!ms||!viewer.faceMapAttack(source,target,unit.uid))return false;
  this._rifleVolley={dueAt:performance.now()+ms,commit};""")
    s=update(s,"     if(fired&&phase.target.armies[0].type==='infantry'&&!phase.target.sea&&!viewer.isStrategicOverview()){\n      pending.push({...phase,turnDefender:false,dueAt:now+960});","""     const defender=phase.target.armies[0];
     const ms=defender.type==='infantry'&&!phase.target.sea?960:viewer.unitAttackDuration?.(phase.target,defender.uid);
     if(fired&&ms&&!viewer.isStrategicOverview()){
      pending.push({...phase,turnDefender:false,dueAt:now+ms});""")
    s=s.replace("if(unit.type==='submarine')global.WC2Babylon3D?.playSubmarineAttack?.(unit.uid);","if(!played&&unit.type==='submarine')global.WC2Babylon3D?.playSubmarineAttack?.(unit.uid);")
    s=s.replace("if(attackingUnit?.type==='submarine'&&!this._aiFastForwarding)","if(!played&&attackingUnit?.type==='submarine'&&!this._aiFastForwarding)")
    # Flush the final projectile before game.apply can recycle an occupied tile.
    s=update(s,"  if(!this.destroyed)pending.commit(true);","""  if(!this.destroyed){
   const v=global.WC2Babylon3D;
   if(v?.battle===this&&v._unitAttacks?.size)global.WC2UnitAttacks.tick(v,performance.now());
   pending.commit(true);
  }""")
    # Timed shots own their hit effects, even when the hit destroys the target.
    s=update(s,"if(!played&&viewer?.active&&viewer.battle===this)viewer.faceMapAttack?.(source,target,attackerUid);",
        "const shown=played||(viewer?.active&&viewer.battle===this&&viewer.faceMapAttack?.(source,target,attackerUid));")
    s=update(s,"targetKilled:result.targetKilled},withExplosion);","targetKilled:result.targetKilled},withExplosion&&!shown);")
    s=update(s,"pending.push({...phase,turnDefender:false,dueAt:now+ms});","pending.push({...phase,turnDefender:false,withExplosion:false,dueAt:now+ms});")
    s=update(s,"// CFight::RenderAttackResults: always play the ORIGINAL big-map explosion.","// A timed shot already supplies its own impact.")
    return s
def air(s):
    s=update(s,"!entry.departureDeck&&parked?._wc2UnitUid===entry.callbacks.unitUid","!entry.departureDeck&&parked&&parked._wc2UnitUid===entry.callbacks.unitUid")
    s=update(s,' const country=this.battle.game.currentCountry||this.battle.game.player;', ''' const origin=this.battle.game.areas[entry.callbacks?.sourceId];
 const unit=origin?.armies?.find(u=>u.uid===entry.callbacks?.unitUid);
 const country=(unit&&this.unitDisplayCountry(origin,unit))||this.battle.game.currentCountry||this.battle.game.player;''')
    s=update(s,'  this.ensureImportedUnitRoot(root);\n }\n};\nP.clearAirCardModels','  this.ensureImportedUnitRoot(root);\n  global.WC2UnitAttacks.air(this,entry,root);\n }\n};\nP.clearAirCardModels')
    s=update(s,'P.releaseAirCardModel=function(entry){','P.releaseAirCardModel=function(entry){\n global.WC2UnitAttacks.stop(this,this._airVisuals?.get(entry));')
    s=update(s,'  entry.bombs??=[];', '''  const release=global.WC2UnitAttacks.releasePoint(this._airVisuals.get(entry));
  entry.bombs??=[];''')
    for a in 'xyz':
        s=update(s,'start'+a.upper()+':entry.sortie?this._airVisuals.get(entry).position.'+a,'start'+a.upper()+':entry.sortie?(release||this._airVisuals.get(entry).position).'+a)
    s=update(s,'startY:entry.sortie?(release||this._airVisuals.get(entry).position).y:ground+.59','startY:release?.y??(entry.sortie?this._airVisuals.get(entry).position.y:ground+.59)')
    for a in 'xz':
        s=update(s,'start'+a.upper()+':entry.sortie?(release||this._airVisuals.get(entry).position).'+a+':undefined','start'+a.upper()+':release?.'+a+'??(entry.sortie?this._airVisuals.get(entry).position.'+a+':undefined)')
    s=update(s,'  entry.bombs??=[];', """  const hit=entry._contact=global.WC2UnitAttacks.aim(this,this.battle.game.areas[entry.areaId]);
  entry.bombs??=[];""")
    s=update(s,'x:entry.target[0]*(entry.sortie?.scale||.012),z:entry.target[1]*(entry.sortie?.scale||.012),','x:hit.x,z:hit.z,')
    s=update(s,'endY:ground+.125','endY:hit.y')
    s=update(s,'m[o+12]=sp.x*(entry.sortie?.scale||.012)+rx*dx+ux*dy;',"""const hit=entry._contact,scale=entry.sortie?.scale||.012;
   m[o+12]=(hit?.x??entry.target[0]*scale)+(sp.x-entry.target[0])*scale+rx*dx+ux*dy;""")
    s=update(s,'m[o+13]=ground+Math.max(.03,','m[o+13]=(hit?.y??ground)+Math.max(hit?0:.03,')
    s=update(s,'m[o+14]=entry.target[1]*(entry.sortie?.scale||.012)+','m[o+14]=(hit?.z??entry.target[1]*scale)+')
    return s

def cards(s):
    s=update(s,"""   // CBomber actionType=1: original firing threshold & per-shot position.
   while(a.fireCount<5&&a.planeX>targetX+(-55+a.fireCount*25)/a.zoom){""","""   // Spread ten rounds along the inbound leg. A short sortie has no
   // room for fixed map offsets, so scale the firing window with speed.
   // Keep the existing single onImpact callback and counterfire timing.
   const rounds=10,spacing=a.sortie?.060:.040;
   const lead=a.sortie?Math.min(42,a.sortie.length*.22):0;
   const last=targetX-lead-a.speed*(a.sortie?.198:.12);
   while(a.fireCount<rounds&&a.planeX>=last-(rounds-1-a.fireCount)*spacing*a.speed){""")
    s=update(s,"const spread=(a.fireCount-2)*8/a.zoom;",
        "const spread=(a.fireCount/(rounds-1)-.5)*32/a.zoom;")
    return update(s,"this.spawnNativeAirImpact(a,'effect_airstrike.xml',x,y);",
        "if(!a._airImpacts)this.spawnNativeAirImpact(a,'effect_airstrike.xml',x,y);")

def forward_launcher(blob):
    # WS2B v1. Move the whole turntable to the forward edge of the flat
    # deck and yaw it 180 degrees. The cab, wheels and track UVs stay put.
    import struct
    if hashlib.sha256(blob).hexdigest()!='394c41d27b478669fd00f5048019caa853154dde21955cd6a47681c5d120e353':
        raise ValueError('Unrecognised Panzerwerfer mesh')
    data=bytearray(blob)
    offset=16
    for part in range(8):
        name,width,n,k=struct.unpack_from('<HHII',data,offset)
        offset=(offset+12+name+3)&~3
        mask=[]
        for i in range(n):
            pos=offset+12*i
            x,y,z=struct.unpack_from('<fff',data,pos)
            selected=part==2 or (part==0 and y>.347 and x<-.14 and abs(z)<.132)
            mask.append(selected)
            if selected:
                struct.pack_into('<fff',data,pos,-.45-x,y,-z)
                normal=pos+12*n
                nx,ny,nz=struct.unpack_from('<fff',data,normal)
                struct.pack_into('<fff',data,normal,-nx,ny,-nz)
        assert sum(mask)=={0:525,2:396}.get(part,0)
        offset+=32*n
        for a,b,c in struct.iter_unpack('<'+('H' if width==2 else 'I')*3,data[offset:offset+width*k]):
            assert mask[a]==mask[b]==mask[c], 'split triangle'
        offset+=width*k
    assert offset==len(data)
    return data

def main(apk,grip,dest,atlas=None):
    # Rebuilding code alone can reuse the approved visual data.
    path='wc2-world3d/relief.bin'
    if atlas:
        relief=Path(atlas).read_bytes()
    else:
        with zipfile.ZipFile(here/'WC2_CombinedArms.zip') as previous:
            relief=read(previous,path)
    if relief[:4]!=b'WFR1':raise ValueError('invalid relief atlas')
    assert hashlib.sha256(Path(grip).read_bytes()).hexdigest()=='b2cc0ef6fdc35df54448d336aaa3d847f24340e1ed9ea39ccdd52cf1b93cccb1'
    with zipfile.ZipFile(apk) as base,zipfile.ZipFile(grip) as patch:
        code=('ai_strategy_planner.js babylon-gui-license.md babylon.gui.min.js babylon_hud.js background_resources.js conquest_preload.js conquest_ui.js gamecore.js native_cards_v25.js native_carrier_v25.js native_save_ui.js original_map_loader.js port.js rts_air_visuals.js wc2_map_symbols.js xml_loader.js').split()
        assets={'Code/'+n:read(base,'Code/'+n) for n in code}
        assets.update({n[7:]:patch.read(n) for n in patch.namelist()})
        for n,func in [('babylon_battle3d.js',viewer),('battleui.js',battle),('rts_air_visuals.js',air),('native_cards_v25.js',cards)]:
            path='Code/'+n
            assets[path]=func(assets[path].decode()).encode()
        for name,apply in [('babylon_battle3d',terrain_shader.viewer),
                           ('babylon_battle3d',terrain_shader.flag_stroke),
                           ('babylon_battle3d',terrain_ground.viewer),
                           ('babylon_battle3d',terrain_viewer.viewer),
                           ('rts_air_visuals',terrain_ground.air),
                           ('wc2_map_symbols',terrain_ground.symbols)]:
            target='Code/'+name+'.js'
            assets[target]=apply(assets[target].decode()).encode()
        assets['wc2-world3d/relief.bin']=relief
        assets['wc2-world3d/relief-sources.md']=(here/'geo15'/'README.md').read_bytes()
        launcher='wc2-static/imported/wc2uv3_panzerwerfer_42.lod0.bin'
        assets[launcher]=forward_launcher(read(base,launcher))
        html=assets['index.html'].decode()
        marker='<script src="Code/babylon_battle3d.js" defer></script>'
        tags=''
        for n in ['attack_mounts.js','unit_attacks.js','terrain_relief.js']:
            assets['Code/'+n]=(here/'units'/'Code'/n).read_bytes()
            tags+='<script src="Code/'+n+'" defer></script>'
        assets['index.html']=update(html,marker,tags+marker).encode()
    with zipfile.ZipFile(dest,'w') as z:
        for n,data in sorted(assets.items()):
            z.writestr(zipfile.ZipInfo('assets/'+n),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(len(assets),'files',hashlib.sha256(Path(dest).read_bytes()).hexdigest())
if __name__=='__main__':main(*sys.argv[1:])
