"""Bake the Android overlay from WC2 Babylon 7 GUI and Grip10. No APK output."""
import hashlib,sys,zipfile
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
    s=update(s,'    const heading=-Math.atan2(dz,dx);\n    this._unitHeadings.set(unit.uid,heading);','''    const actor=this.meshes.get(source.id)?.unit;
    const rear=actor?._wc2UnitUid===unit.uid&&global.WC2AttackMounts[actor._wc2ModelTargetFile]?.reverse;
    const heading=-Math.atan2(dz,dx)+(rear?Math.PI:0);
    this._unitHeadings.set(unit.uid,heading);''')
    s=update(s,"    if(unit.type==='infantry'){\n     const height=",'''    if(this.unitAttackDuration(source,unit.uid)){
     if(!global.WC2UnitAttacks.ground(this,source,unit,to,target))return false;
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
    return s
def air(s):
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
    return s
def main(apk,grip,dest):
    assert hashlib.sha256(Path(grip).read_bytes()).hexdigest()=='b2cc0ef6fdc35df54448d336aaa3d847f24340e1ed9ea39ccdd52cf1b93cccb1'
    with zipfile.ZipFile(apk) as base,zipfile.ZipFile(grip) as patch:
        code=('ai_strategy_planner.js babylon-gui-license.md babylon.gui.min.js babylon_hud.js background_resources.js conquest_preload.js conquest_ui.js gamecore.js native_cards_v25.js native_carrier_v25.js native_save_ui.js original_map_loader.js port.js rts_air_visuals.js wc2_map_symbols.js xml_loader.js').split()
        assets={'Code/'+n:read(base,'Code/'+n) for n in code}
        assets.update({n[7:]:patch.read(n) for n in patch.namelist()})
        for n,func in [('babylon_battle3d.js',viewer),('battleui.js',battle),('rts_air_visuals.js',air)]:
            path='Code/'+n
            assets[path]=func(assets[path].decode()).encode()
        html=assets['index.html'].decode()
        marker='<script src="Code/babylon_battle3d.js" defer></script>'
        tags=''
        for n in ['attack_mounts.js','unit_attacks.js']:
            assets['Code/'+n]=(here/'units'/'Code'/n).read_bytes()
            tags+='<script src="Code/'+n+'" defer></script>'
        assets['index.html']=update(html,marker,tags+marker).encode()
    with zipfile.ZipFile(dest,'w') as z:
        for n,data in sorted(assets.items()):
            z.writestr(zipfile.ZipInfo('assets/'+n),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(len(assets),'files',hashlib.sha256(Path(dest).read_bytes()).hexdigest())
if __name__=='__main__':main(*sys.argv[1:])
