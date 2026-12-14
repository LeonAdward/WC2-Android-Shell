from pathlib import Path
import sys
p=Path('assets/Code/gamecore.js')
s=p.read_text()
def edit(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
v=int(sys.argv[1])
assert v in [1,2,3]
code=Path('tests/dispatch/dispatch.js').read_text().replace('const version=3;',f'const version={v};')
edit(' *aiActionSteps(',code+' *aiActionSteps(')
edit('  this.aiRefreshSavingsPlan(c,countryAreaIds);','  this.aiRefreshSavingsPlan(c,countryAreaIds);\n  const dispatch=this.aiDispatch(c,countryAreaIds.slice(),visited);let dispatchDone=false,dispatchOK=false;')
edit('   let next=this.aiResidualOccupationAction(c,visited,rejectedCards);','''   let next=null;
   if(!dispatchDone){
    const order=dispatch.next(dispatchOK);dispatchDone=order.done;
    if(!order.done)next=order.value;
   }
   if(!next)next=this.aiResidualOccupationAction(c,visited,rejectedCards);''')
edit('   let ok=yield next;','''   const moving=next.kind==='move'?this.areas[next.from].armies[next.armyIndex]:null;
   let ok=yield next;
   if(next.dispatch)dispatchOK=!!ok;
   if(ok&&moving&&this.aiGroundGarrison(moving)){
    this._aiDispatchHistory ||= new WeakMap();
    this._aiDispatchHistory.set(moving,{from:next.from,round:this.round});
   }''')
edit("    const relief=kind==='move'?this.aiLocalRelief(c,a,u,to):0;", """    const relief=kind==='move'?this.aiLocalRelief(c,a,u,to):0;
    if(kind==='move'&&to.country===c&&this.aiRecentReturn(u,to)&&
       !this.aiAdjacentEnemyStrength(to,c))score-=350;""")
p.write_text(s)
