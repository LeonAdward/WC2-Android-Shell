"""Terrain placement hooks for the CombinedArms viewer and map symbols."""


def _replace(s, old, new):
    if s.count(old) != 1:
        raise ValueError('Ground hook mismatch: ' + old[:80])
    return s.replace(old, new)


def _section(s, begin, end, text):
    start = s.index(begin)
    stop = s.index(end, start)
    return _replace(s, s[start:stop], text)


# LOD0 samples from the GUI asset pack. Restrict to indexed vertices within
# .017 of the sole. Use 1st/99th percentile X and median abs(Z) within .12
# of each end. Rear and front can have very different widths on split trails.
_CONTACT = """ const GROUND_CONTACT=Object.freeze({
   "rts_v01_armored_car.glb":[-.513,.472,.242,.242],
   "m8_greyhound.glb":[-.457,.48,.259,.259],
   "sd.kfz._222.glb":[-.449,.405,.208,.221],
   "humber_armoured_car_game-ready_asset.glb":[-.398,.422,.276,.276],
   "french_panhard_178.glb":[-.433,.446,.219,.225],
   "armored_car_ba-64.glb":[-.358,.496,.292,.288],
   "l333_tank.glb":[-.379,.374,.283,.283],
   "type_92_chiyoda_outdated.glb":[-.527,.54,.222,.216],
   "vickers_m1933.glb":[-.392,.376,.317,.317],
   "rts_t04_tank_improved.glb":[-.527,.479,.248,.248],
   "m4_sherman.glb":[-.403,.459,.229,.229],
   "panzer_iv.glb":[-.447,.32,.243,.243],
   "tank_t-34-85_d-5t__1943.glb":[-.465,.446,.265,.265],
   "m4_sherman_firefly.glb":[-.48,.262,.18,.18],
   "type_97_chi-ha_shinhoto_47.glb":[-.415,.463,.227,.229],
   "hotchkiss_h35.glb":[-.447,.419,.237,.237],
   "italian_m1542_ww2_tank.glb":[-.394,.407,.243,.243],
   "rts_t08_heavy_improved.glb":[-.536,.374,.291,.291],
   "m26_pershing_eagle_7_tank_model_v2.glb":[-.519,.112,.215,.215],
   "tiger_i.glb":[-.463,.177,.238,.238],
   "soviet_heavy_tanks.glb":[-.405,.43,.246,.246],
   "churchill_vii__war_thunder.glb":[-.366,.348,.188,.188],
   "french_char-b1-bis.glb":[-.424,.388,.197,.216],
   "o-i_world_of_tanks.glb":[-.44,.473,.245,.245],
   "rts_v05_at_2.glb":[-.65,.072,.307,.235],
   "152mm_m-10_howitzer.glb":[-.597,.186,.154,.158],
   "240_mm_howitzer_m1_black_dragon_r.o.c_army.glb":[-.65,.331,.373,.109],
   "flak_88.glb":[-.536,.48,.211,.198],
   "ordnance_quick-firing_6-pounder_7_cwt.glb":[-.625,.138,.467,.206],
   "semovente_m43_bassotto.glb":[-.481,.106,.195,.195],
   "rts_v14_missile_3.glb":[-.476,.456,.231,.231],
   "bm-13_katyusha_hd.glb":[-.43,.551,.164,.152],
   "panzerwerfer_42.glb":[-.46,.506,.215,.22]
 });
"""

_SUPPORT = """   applyGroundSlope(root,a,center){
    if(!root||!a)return;
    const yaw=root._wc2FacingYaw||0;
    root.rotationQuaternion=null;
    root.rotation.set(0,yaw,0);
    if(a.sea)return;
    const type=this.unitDisplayType(a),x=root.position.x,z=root.position.z;
    const feet=type==='infantry'||type==='soldier';
    const contact=GROUND_CONTACT[root._wc2ModelTargetFile];
    if(!feet&&!contact)return;
    center??=this.groundHeightAtWorldPoint(x,z,a);
    // Grip10's skinned foot solvers already sample each ankle and toe.
    // Keep its body upright and avoid double application of the slope.
    if(feet){root.position.y=center+.009;return;}
    const scale=Math.abs(root.scaling.x)||1;
    const rear=scale*contact[0],front=scale*contact[1],wr=scale*contact[2],wf=scale*contact[3];
    const c=Math.cos(yaw),sn=Math.sin(yaw);
    const at=(f,d)=>this.groundHeightAtWorldPoint(x+c*f+sn*d,z-sn*f+c*d,a);
    const rl=at(rear,-wr),rr=at(rear,wr),fl=at(front,-wf),fr=at(front,wf);
    // Least squares support plane in vehicle axes. Bound grade in both axes
    // together and reduce cross-slope tilt on the gun carriage.
    let along=(fl+fr-rl-rr)/(2*(front-rear));
    let across=((rr-rl)*wr+(fr-fl)*wf)/(2*(wr*wr+wf*wf));
    const grade=type==='artillery' ? .30 : .43;
    const weight=Math.max(1,Math.hypot(along,across)/grade,Math.abs(across)/.28);
    along/=weight;across/=weight;
    const roll=-Math.atan(across);
    root.rotation.set(roll,yaw,Math.atan(along*Math.cos(roll)));
    const high=Math.max(rl-rear*along+wr*across,rr-rear*along-wr*across,
     fl-front*along+wf*across,fr-front*along-wf*across);
    // A high outlier on the opposite side of a cliff must not lift a
    // whole vehicle out of its province. The X/Z anchor remains untouched.
    root.position.y=Math.max(center,Math.min(high,center+.115*scale))+.011;
   }
   syncGroundContact(root,a){
    const epoch=this._terrainVisibilityEpoch;
    if(!root||a.sea||root._wc2ContactEpoch===epoch||!root.isEnabled()||
       root===this._transitVisual?.unit||root===this._frontUnitTransition?.newRoot||
       this._wc2DraftArrivals?.has(a.id)||this._unitAttacks?.has(root)||
       root._wc2UnitUid!==a.armies?.[0]?.uid)return;
    // Update a settled model only if a tile under its footprint changed
    // since placement. This also handles the arrival of a neighbouring tile.
    const g=this.battle.geometry,size=g.tileSize/K,x=root.position.x,z=root.position.z;
    const r=GROUND_CONTACT[root._wc2ModelTargetFile] ? .8 : .3;
    let rev=1;
    for(let j=Math.max(0,Math.floor((z-r)/size));j<=Math.min(g.tileRows-1,Math.floor((z+r)/size));j++)
     for(let i=Math.max(0,Math.floor((x-r)/size));i<=Math.min(g.tileCols-1,Math.floor((x+r)/size));i++){
      const tile=this.tiles.get('hd-'+(1+j*g.tileCols+i));
      rev=(Math.imul(rev,31)+(tile?.terrainReady&&tile.mesh.isEnabled()?tile._surfaceVersion||1:0))|0;
     }
    root._wc2ContactEpoch=epoch;
    if(root._wc2ContactRev===rev)return;
    root._wc2ContactRev=rev;
    const height=this.groundHeightAtWorldPoint(x,z,a);
    root.position.y=.045+height;
    this.applyGroundSlope(root,a,height);
    this._thinBatchRevision++;
   }
"""

_PICK = """    // This runs only for a pick. Select the nearest actual terrain
    // triangle before the normal offline area-ID lookup. No sprite, unit
    // or range overlay participates in the ray test.
    let closest=Infinity,point=null;
    for(const tile of this.tiles.values()){
     const mesh=tile.mesh;
     if(!tile.terrainReady||!mesh?.isEnabled()||!mesh.isVisible)continue;
     const box=mesh.getBoundingInfo().boundingBox;
     if(!ray.intersectsBoxMinMax(box.minimumWorld,box.maximumWorld))continue;
     const picked=ray.intersectsMesh(mesh,false);
     if(picked.hit&&picked.pickedPoint&&picked.distance<closest){
      closest=picked.distance;point=picked.pickedPoint;
     }
    }
    if(point)return toGame(point);
    // While geometry is streaming, converge on the local raster height.
"""


def viewer(s):
    hook = ' const VEHICLE_SUSPENSION=Object.freeze({'
    s = _replace(s, hook, _CONTACT + hook)
    s = _section(s, '   applyGroundSlope(root,a){', '   areaHeight(a){', _SUPPORT)
    s = _replace(s, '    this.applyGroundSlope(origin,a);\n    const convertedFile=this.importedStaticFile(type,this.unitDisplayCountry(a,u));',
                 '''    const convertedFile=this.importedStaticFile(type,this.unitDisplayCountry(a,u));
    origin._wc2ModelTargetFile=convertedFile;
    this.applyGroundSlope(origin,a,origin.position.y-.045);''')
    s = _replace(s, '    this.applyGroundSlope(root,a);\n    const fixedScale=', '    const fixedScale=')
    s = _replace(s, '    root.setEnabled(true);this.perf.unitUpdated++;',
                 '    this.applyGroundSlope(root,a,root.position.y-.045);\n    root.setEnabled(true);this.perf.unitUpdated++;')
    s = _replace(s, '      this.restoreUnmaskedUnitRoot(a,old);', '''      this.restoreUnmaskedUnitRoot(a,old);
      this.syncGroundContact(old.unit,a);''')
    s = _replace(s, '      root.position.set(anchor.x+(live?.uid!=null ? .20 : .006),.045+this.areaHeight(area),anchor.z);',
                 '''      const fxX=anchor.x+(live?.uid!=null ? .20 : .006);
      root.position.set(fxX,.009+this.groundHeightAtWorldPoint(fxX,anchor.z,area),anchor.z);''')
    s = _replace(s, '      t.newRoot.position.set(anchor.x,.045+this.areaHeight(currentArea),anchor.z);',
                 '''      t.newRoot.position.set(anchor.x,.045+this.areaHeight(currentArea),anchor.z);
      this.applyGroundSlope(t.newRoot,currentArea,t.newRoot.position.y-.045);''')
    s = _replace(s, '     t.appliedAngle=t.angle;', '''     const area=this.battle?.game?.areas?.[t.id];
     if(area&&!area.sea)this.applyGroundSlope(t.newRoot,area);
     t.appliedAngle=t.angle;''')
    s = _replace(s, '         d.root.position.set(anchor.x,.045+this.areaHeight(restoreArea),anchor.z);',
                 '''         d.root.position.set(anchor.x,.045+this.areaHeight(restoreArea),anchor.z);
         this.applyGroundSlope(d.root,restoreArea,d.root.position.y-.045);''')
    # Approximate a straight fallback route with pointwise heights too.
    s = _section(s, '      const toHeight=this.areaHeight(a);\n      if(m!==this._lastElevationMove)', '      const endAnchor=transit?.toAnchor', '')
    s = _replace(s,'root.position.set(x,movingHull?hullY(x,z):y,z);',
                 'root.position.set(x,movingHull?hullY(x,z):.045+this.groundHeightAtWorldPoint(x,z,a),z);')
    s = _replace(s,'if(!transit?.flight)this.applyGroundSlope(root,a);',
                 'if(!transit?.flight&&!m.flight)this.applyGroundSlope(root,a,root.position.y-.045);')
    s = _replace(s,'    root.position.set(p.x,h(progress),p.z);',
                 '''    // A ridge may be narrower than the route's 48 sample intervals.
    const clearance=wc2SmoothPhase(0,.15,Math.min(progress,1-progress));
    const floor=clearance>0?this.groundHeightAtWorldPoint(p.x,p.z,null)+.14*clearance:SEA_HEIGHT;
    root.position.set(p.x,Math.max(h(progress),floor),p.z);''')
    s = _section(s,'    // A raised province changes the apparent X/Z coordinate', '    let plane=-.045,hit=null;',_PICK)
    return _replace(s,'const next=area?this.areaHeight(area)-.045:-.045;',
                    'const next=area?this.groundHeightAtWorldPoint(hit.x,hit.z,area):SEA_HEIGHT;')


def air(s):
    s = _replace(s, '   const y=sortieHeight(f,path);',
                 '''   // Re-evaluate the actual flight position, including return turns.
   // Keep deck and landing heights when the aircraft is on the ground.
   const margin=easedFlightPhase((path-(f.groundRoll||0))/Math.max(1,.16*f.length))*
    easedFlightPhase(((f.totalDistance??f.outDistance)-path)/Math.max(1,.16*f.length));
   const floor=margin>0?this.groundHeightAtWorldPoint(x,z,null)+.18*margin:0;
   const y=Math.max(sortieHeight(f,path),floor);''')
    return _replace(s,
        '  }else root.position.set(entry.planeX*.012,.65+this.areaHeight(this.battle.game.areas[entry.areaId]),entry.planeY*.012);',
        '''  }else{
   const x=entry.planeX*.012,z=entry.planeY*.012;
   const ground=Math.max(this.areaHeight(this.battle.game.areas[entry.areaId]),this.groundHeightAtWorldPoint(x,z,null));
   root.position.set(x,.65+ground,z);
  }''')


def symbols(s):
    # Project icon visibility at the real construction/installation coordinates.
    s = _replace(s, 'new B.Vector3(x,this.viewer.areaHeight(area),z)',
                 'new B.Vector3(x,this.viewer.groundHeightAtWorldPoint(x,z,area),z)')
    s = _replace(s, 'new B.Vector3(cx,this.viewer.areaHeight(area),cz)',
                 'new B.Vector3(cx,this.viewer.groundHeightAtWorldPoint(cx,cz,area),cz)')
    return _section(s, '   const cy=v.groundHeightAtWorldPoint(cx,cz,area)+.048;',
                    '  matrix[o]=w;matrix[o+1]=sx*w;', '''   // Cache a best-fit 3x3 support plane, then raise it over all nine
   // samples. A crest crossing an edge must not hide the facility.
   const cy=v.groundHeightAtWorldPoint(cx,cz,area)+.024;
   const grid=new Float32Array(9);
   let sx=0,sz=0,lift=0;
   for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++){
    const y=i||j?v.groundHeightAtWorldPoint(cx+i*w*.5,cz+j*h*.5,null):cy-.024;
    grid[4+j*3+i]=y;
    sx+=i*y;sz+=j*y;
   }
   sx=clamp(sx/(3*w),-.36,.36);
   sz=clamp(sz/(3*h),-.36,.36);
   for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++)
    lift=Math.max(lift,grid[4+j*3+i]-(cy-.024+sx*i*w*.5+sz*j*h*.5));
''')
