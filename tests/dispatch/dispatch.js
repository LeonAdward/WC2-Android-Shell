 // Per-country, per-turn orders. Yield one native action at a time.
 *aiDispatch(c,ids,visited){
  const version=3;
  if(!this._aiLocalDefense||!this._aiThreatReverse)return;
  const own=a=>a?.enabled&&!a.sea&&a.country===c;
  const incoming=a=>this._aiThreatReverse[a.id]||[];
  const defense=a=>this.aiLocalDefense(c,a);
  const free=a=>4-this.stackSlotsUsed(a);
  const moved=new Set(),claimed=new Set(),lanes=new Set();
  const ready=u=>this.aiGroundGarrison(u)&&u.active&&u.movement>0&&!moved.has(u);
  const ground=a=>a.armies.filter(u=>this.aiGroundGarrison(u));
  const reverse=(u,b)=>this.aiRecentReturn(u,b);
  const safe=(a,u)=>defense(a).strength-u.hp>=defense(a).minimum;
  const order=(a,b,u,reason)=>{
   const i=a.armies.indexOf(u);
   if(i<0||!own(a)||!own(b)||!ready(u)||!safe(a,u)||reverse(u,b)||
     visited.has(`${u.uid}:${a.id}:move:${b.id}`)||
     !this.aiResidualMoveAllowed(c,a,b,u)||!this.reachable(a.id,i).move.has(b.id))return null;
   return {kind:'move',country:c.id,from:a.id,to:b.id,uid:u.uid,armyIndex:i,dispatch:reason};
  };
  const goals=[];
  // Ally needs are recomputed from current positions, never from future orders.
  const requests=new Map();
  if(version>=3){
   for(const id of this.enabled){
    const b=this.areas[id],ally=b.country;
    if(b.sea||!ally||ally===c||ally.defeated||ally.alliance!==c.alliance)continue;
    const pressure=this.aiAdjacentEnemyStrength(b,ally);
    if(!pressure)continue;
    const gap=pressure-ground(b).reduce((n,u)=>n+u.hp,0);
    if(gap<=0)continue;
    for(const j of incoming(b)){
     const e=this.areas[j];
     if(e?.enabled&&!e.sea&&e.country&&e.country.alliance!==c.alliance&&!this.isAiNeutralTarget(c,e))
      requests.set(j,Math.max(gap,requests.get(j)||0));
    }
   }
  }
  for(const id of ids){
   const a=this.areas[id];if(!own(a))continue;
   const d=defense(a);
   let aid=null;
   if(version>=3)for(const j of a.neighbors){
    if(requests.has(j)&&(!aid||requests.get(j)>aid.gap))aid={id:j,gap:requests.get(j)};
   }
   if(!d.direct.size&&!aid)continue;
   const need=Math.max(d.minimum,this.aiAdjacentEnemyStrength(a,c))-d.strength;
   if(need>0||aid||version>=2&&a.armies.some(u=>ready(u)&&this.aiNativeArmyRatio(u)<.6))
    goals.push({a,need,aid,score:need+Math.min(150,aid?.gap||0)});
  }
  goals.sort((x,y)=>y.score-x.score||x.a.id-y.a.id);
  let moves=0;
  for(const {a,need,aid} of goals){
   if(moves>=12||!own(a)||this.ended)break;
   // Vacate only with an adjacent, ready replacement. A crowded rear
   // square may clear one lane first. Every hop is checked again live.
   if(version>=2&&a.armies.length>=2&&defense(a).direct.size){
    const weak=ground(a).filter(u=>ready(u)&&safe(a,u)&&this.aiNativeArmyRatio(u)<.60)
     .sort((x,y)=>this.aiNativeArmyRatio(x)-this.aiNativeArmyRatio(y))[0];
    if(weak){
     let reserve,home;
     for(const id of incoming(a)){
      const b=this.areas[id];if(!own(b)||defense(b).direct.size||!a.neighbors.includes(id))continue;
      for(const u of b.armies)if(ready(u)&&safe(b,u)&&this.aiNativeArmyRatio(u)>=.75&&
       u.hp>weak.hp+15&&!reverse(u,a)&&!reverse(weak,b)&&this.aiResidualMoveAllowed(c,b,a,u)&&
       (!reserve||u.hp>reserve.hp)){reserve=u;home=b;}
     }
     if(home){
      if(!free(home)&&!lanes.has(home.id)){
       clear:for(const id of home.neighbors){
        const dest=this.areas[id];
        if(!own(dest)||!free(dest)||defense(dest).direct.size||claimed.has(id))continue;
        for(const v of home.armies){
         if(v===reserve||!ready(v)||defense(home).strength-v.hp-reserve.hp<defense(home).minimum)continue;
         const act=order(home,dest,v,'clear');
         if(act){if(yield act){moved.add(v);lanes.add(home.id);moves++;}break clear;}
        }
       }
      }
      const back=order(a,home,weak,'withdraw');
      if(back&&(yield back)){
       moved.add(weak);moves++;
       const fill=order(home,a,reserve,'replace');
       if(fill&&(yield fill)){moved.add(reserve);moves++;claimed.add(a.id);}
       continue;
      }
     }
    }
   }
   if(aid&&!requests.has(aid.id)&&need<=0)continue;
   if(!free(a)||claimed.has(a.id)||need<=0&&(!aid||ground(a).length>=2))continue;
   // Reverse shortest path with congestion cost. Full tiles can supply
   // a unit but cannot be intermediate stops. Reserve one approach per goal.
   const queue=[{b:a,cost:0,hop:null}],dist=new Map([[a.id,0]]);
   let budget=48;
   while(queue.length&&budget-->0){
    queue.sort((x,y)=>y.cost-x.cost||y.b.id-x.b.id);
    const {b,cost,hop}=queue.pop();
    if(cost!==dist.get(b.id))continue;
    if(hop){
     const units=ground(b).filter(u=>ready(u)&&this.aiNativeArmyRatio(u)>=.65&&safe(b,u))
       .sort((x,y)=>y.hp-x.hp);
     let sent=false;
     for(const u of units){
      const act=order(b,hop,u,need>0?'reserve':'ally');
      if(act&&(yield act)){
       moved.add(u);claimed.add(a.id);claimed.add(hop.id);moves++;sent=true;
       if(aid)requests.delete(aid.id);
       break;
      }
     }
     if(sent)break;
    }
    if(!free(b)||cost>=24)continue;
    for(const id of incoming(b)){
     const q=this.areas[id];if(!own(q)||claimed.has(id)||defense(q).direct.size)continue;
     const next=cost+3+Math.max(0,3-free(b));
     if(next>=(dist.get(id)??Infinity))continue;
     dist.set(id,next);queue.push({b:q,cost:next,hop:b});
    }
   }
  }
 }
 aiRecentReturn(u,to){
  const last=this._aiDispatchHistory?.get(u);
  return last&&last.from===to.id&&this.round-last.round<=1;
 }
