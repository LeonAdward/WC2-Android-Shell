from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
helper='''aiStallLaneAction(c,visited,areaIds){
  const state=this._aiStallHistory?.get(c.id);
  if(!state?.stalled||state.round!==this.round)return null;
  state.laneCleared ||= new Set();
  state.stage2 ||= {deferred:0,sweeps:0,rotations:0,clearances:0};
  // Prefer an existing legal rotation. If the rear is full, open one real
  // slot using a safe legal move, never a synthetic swap or extra capacity.
  for(const a of this.aiCountryAreas(c,areaIds)){
   if(a.sea||state.vacated.has(a.id)||this.stackSlotsUsed(a)<4)continue;
   const here=this.aiAdjacentEnemyStrength(a,c);if(!here)continue;
   const site=this.aiLocalDefense(c,a);if(!site)continue;
   for(let i=a.armies.length-1;i>=0;i--){
    const u=a.armies[i];
    if(!this.aiGroundGarrison(u)||!u.active||u.movement<=0||state.rotated.has(u.uid)||this.aiNativeArmyRatio(u)>=.65||site.strength-u.hp<Math.max(45,Math.ceil(site.minimum*.75)))continue;
    const legal=this.reachable(a.id,i).move;
    for(const id of a.neighbors){
     const b=this.areas[id];
     if(!b?.enabled||b.sea||b.country!==c||this.aiAdjacentEnemyStrength(b,c)>here*.25)continue;
     if(legal.has(id)&&!visited.has(`${u.uid}:${a.id}:move:${id}`)&&this.aiStallRotation(c,a,u,b)&&this.aiResidualMoveAllowed(c,a,b,u))
      return {kind:'move',country:c.id,from:a.id,to:id,uid:u.uid,armyIndex:i,stage2Rotation:true};
     if(this.stackSlotsUsed(b)<4||state.laneCleared.has(a.id)||state.stage2.clearances>=3)continue;
     const reserves=[];
     for(const rid of this._aiThreatReverse?.[a.id]||a.neighbors){
      const r=this.areas[rid];if(!r?.enabled||r.sea||r.country!==c||r.id===a.id)continue;
      for(const v of r.armies)if(this.aiGroundGarrison(v)&&v.active&&v.movement>0&&this.aiNativeArmyRatio(v)>=.75&&v.hp>=u.hp+25&&!state.rotated.has(v.uid))reserves.push(v.uid);
     }
     if(!reserves.length)continue;
     for(let j=b.armies.length-1;j>=0;j--){
      const v=b.armies[j];if(!this.aiGroundGarrison(v)||!v.active||v.movement<=0||state.rotated.has(v.uid)||!reserves.some(uid=>uid!==v.uid))continue;
      for(const dest of this.reachable(b.id,j).move){
       const d=this.areas[dest];if(!d?.enabled||d.sea||d.country!==c||d.id===a.id||this.aiAdjacentEnemyStrength(d,c)>0||visited.has(`${v.uid}:${b.id}:move:${dest}`)||!this.aiResidualMoveAllowed(c,b,d,v)||!this.aiPreservesGarrison(c,b,v,'move',d))continue;
       return {kind:'move',country:c.id,from:b.id,to:dest,uid:v.uid,armyIndex:j,stage2Clearance:a.id};
      }
     }
    }
   }
  }
  return null;
 }
 '''
rep('aiMoveAction(c,visited,areaIds=null){',helper+'aiMoveAction(c,visited,areaIds=null,deferHolds=false){')
rep('   const u=a.armies[armyIndex],targets=this.reachable(a.id,armyIndex),candidates=[];','''   const order=[armyIndex];
   if(deferHolds&&!a.sea)for(let i=armyIndex-1;i>=0;i--)if(a.armies[i]?.active&&a.armies[i].movement>0)order.push(i);
   for(const actorIndex of order){
   armyIndex=actorIndex;
   const u=a.armies[armyIndex],targets=this.reachable(a.id,armyIndex),candidates=[];''')
rep('   if(chosen){const {score,mask,...action}=chosen;','''   if(deferHolds&&!a.sea&&this.aiGroundGarrison(u)&&(!chosen||chosen.kind==='hold')){
    const st=this._aiStallHistory.get(c.id);st.stage2 ||= {deferred:0,sweeps:0,rotations:0,clearances:0};st.stage2.deferred++;continue;
   }
   if(chosen){const {score,mask,...action}=chosen;''')
rep("   return {kind:'hold',country:c.id,from:a.id,to:a.id,uid:u.uid,armyIndex};\n  }\n  return null;\n }\n *aiActionSteps", "   return {kind:'hold',country:c.id,from:a.id,to:a.id,uid:u.uid,armyIndex};\n   }\n  }\n  return null;\n }\n *aiActionSteps")
rep('  let maneuverFirst=Boolean(stall?.stalled);','  let maneuverFirst=Boolean(stall?.stalled),deferHolds=maneuverFirst;')
rep('   if(!next)next=this.aiMoveAction(c,visited,priorityMovementAreas());','''   if(!next&&deferHolds)next=this.aiStallLaneAction(c,visited,countryAreaIds);
   if(!next)next=this.aiMoveAction(c,visited,priorityMovementAreas(),deferHolds);
   if(!next&&deferHolds){
    deferHolds=false;stall.stage2 ||= {deferred:0,sweeps:0,rotations:0,clearances:0};stall.stage2.sweeps++;continue;
   }''')
rep('   if(ok&&rotation){stall.rotated.add(next.uid);stall.vacated.add(next.from);}','''   if(ok&&rotation){stall.rotated.add(next.uid);stall.vacated.add(next.from);}
   if(ok&&stall?.stalled){
    stall.stage2 ||= {deferred:0,sweeps:0,rotations:0,clearances:0};
    if(rotation)stall.stage2.rotations++;
    if(Number.isInteger(next.stage2Clearance)){stall.laneCleared.add(next.stage2Clearance);stall.stage2.clearances++;}
    if(next.kind!=='hold')deferHolds=true;
   }''')
p.write_text(s)
