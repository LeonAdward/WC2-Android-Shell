from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
helper='''aiEconomicFrontState(c,areaIds=null){
  this._aiEconomicFront ||= new Map();
  const old=this._aiEconomicFront.get(c.id);
  if(old?.round===this.round)return old;
  const hostile=b=>b?.enabled&&!b.sea&&b.country&&b.country.alliance!==c.alliance&&!this.isAiNeutralTarget(c,b);
  let tiles=0,slots=0,nearFull=0,ground=0,contact=0,urgent=0;
  for(const a of this.aiCountryAreas(c,areaIds)){
   if(a.sea)continue;
   const ids=new Set([...a.neighbors,...(this._aiThreatReverse?.[a.id]||[])]);
   const enemies=[...ids].map(id=>this.areas[id]).filter(hostile);
   if(!enemies.length)continue;
   tiles++;
   const used=Math.min(4,this.stackSlotsUsed(a));
   slots+=used;if(used>=3)nearFull++;
   ground+=a.armies.filter(u=>this.aiGroundGarrison(u)).length;
   if(enemies.some(b=>b.armies.some(u=>this.aiGroundGarrison(u))))contact++;
   const d=this.aiLocalDefense(c,a);
   if(d&&d.minimum>0&&d.strength<d.minimum*.65)urgent++;
  }
  const saturated=tiles>0&&contact>0&&slots>=3*tiles&&nearFull>=.6*tiles&&ground>=2*tiles;
  const v={round:this.round,tiles,slots,nearFull,ground,contact,urgent,saturated};
  this._aiEconomicFront.set(c.id,v);return v;
 }
 aiEconomicInvestment(c,areaIds,rejected){
  const f=this.aiEconomicFrontState(c,areaIds);
  if(!f.saturated||f.urgent>0)return null;
  const income=this.income(c),honor=100+10*clamp(Math.trunc(num(c.warMedal?.[5])),0,3);
  const recruit=this.getCard(0,c),armor=this.getCard(1,c);
  let reserveMoney=Math.max(120,recruit?2*this.cardPrice(recruit,c):0,armor?this.cardPrice(armor,c):0,Math.min(500,Math.ceil(income.money*.25)));
  let reserveIndustry=Math.max(35,recruit?2*this.cardIndustry(recruit,c):0,armor?this.cardIndustry(armor,c):0,Math.min(150,Math.ceil(income.industry*.25)));
  const goal=c.aiSavingsPlan?.goals?.[0];
  if(goal&&this.aiSavingsGoalValid(c,goal)&&(goal.card>=6||this.aiSavingsEmergency(c,{card:goal.card,target:goal.target}))){
   reserveMoney=Math.max(reserveMoney,goal.money);
   reserveIndustry=Math.max(reserveIndustry,goal.industry);
  }
  const affordable=id=>{
   if(rejected?.has(id)||!this.aiNativeDraftCardEnabled(c,id))return false;
   const card=this.getCard(id,c);
   return card&&c.money-this.cardPrice(card,c)>=reserveMoney&&c.industry-this.cardIndustry(card,c)>=reserveIndustry;
  };
  // Research remains a real card with native price, cooldown and three-turn delay.
  if(c.tech<5&&c.techTurn===0&&affordable(21)&&this.canUseCard(21,-1))
   return {kind:'card',country:c.id,card:21,target:-1,stage3Investment:true};
  const moneyNeed=(income.money<4*income.industry?1.5:.9)*(c.money<4*c.industry?1.3:1);
  const industryNeed=(income.money>4*income.industry?1.8:1)*(c.money>4*c.industry?1.4:1);
  const ids=[14,15].filter(affordable);
  if(!ids.length)return null;
  let best=null,bestScore=-Infinity;
  for(const a of this.aiCountryAreas(c,areaIds)){
   if(a.sea||this.aiAdjacentEnemyStrength(a,c)>0)continue;
   const neighbors=new Set([...a.neighbors,...(this._aiThreatReverse?.[a.id]||[])]);
   if([...neighbors].some(id=>{const b=this.areas[id];return b?.enabled&&b.country&&b.country.alliance!==c.alliance&&!this.isAiNeutralTarget(c,b);}))continue;
   for(const id of ids){
    if(!this.canUseCard(id,a.id))continue;
    const card=this.getCard(id,c);
    const levels=a.construction==='none'?(a.kind==='capital'?(id===14?4:3):a.kind==='large city'?(id===14?3:2):a.kind==='normal city'&&id===14?2:1):1;
    const gain=id===14?5*levels*c.taxRate*honor/100:5*levels*honor/100;
    const cost=1+this.cardPrice(card,c)/Math.max(5,income.money)+this.cardIndustry(card,c)/Math.max(5,income.industry);
    const value=gain/Math.max(5,id===14?income.money:income.industry)*(id===14?moneyNeed:industryNeed)/cost;
    // Select by marginal income return, not the military category's spend weight.
    if(value>bestScore){bestScore=value;best={kind:'card',country:c.id,card:id,target:a.id,score:value,stage3Investment:true};}
   }
  }
  return best;
 }
 '''
rep('aiSituationCardAction(c,areaIds=null,rejected=null,deferDraft=false){',helper+'aiSituationCardAction(c,areaIds=null,rejected=null,deferDraft=false){')
rep('  // Once the goal becomes affordable, actually buy it. During a genuine','''  // Preserve an immediately affordable emergency military response.
  const investment=this.aiEconomicInvestment(c,areaIds,rejected);
  if(investment&&!(emergency&&emergencyScore>0&&![14,15,16,21].includes(emergency.card)))return investment;
  // Once the goal becomes affordable, actually buy it. During a genuine''')
rep('    this.aiInvalidateLocalDefense(next);','''    this.aiInvalidateLocalDefense(next);
    if(next.kind==='move'||next.kind==='attack'||next.kind==='transportLoad'||next.kind==='transportDrop'||next.kind==='card'&&(next.card<=13||next.card===29))this._aiEconomicFront?.delete(c.id);''')
# Reset at the start of the actual country turn even if a replay resumes the same round.
rep('  const stall=this.aiStallState(c);','  this._aiEconomicFront?.delete(c.id);\n  const stall=this.aiStallState(c);')
p.write_text(s)
