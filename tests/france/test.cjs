const assert=require('node:assert/strict'),fs=require('node:fs');
global.window=global;
global.WC2Hud={ArtCache:{registerImageCacheProvider(){}}};
let now=0;
global.performance={now:()=>now};
const path=process.argv[2]+'/Code/';
require(path+'battleui.js');
const ui=fs.readFileSync(path+'battleui.js','utf8');
const start=ui.indexOf('   const commit=played=>');
const player=new Function('enemy','unit','a','b','fromId','toId','sourceSnapshot','targetSnapshot',ui.slice(start,ui.indexOf('\n  });',start)));
for(const ai of [false,true])for(const type of ['infantry','tank']){
 now=0;const b=Object.create(WC2Battle.prototype);
 const areas=[0,1].map(id=>({id,army:[id,0],armies:[{uid:id+1,type:id?'infantry':type,hp:100}]}));
 const [a,d]=areas;
 let applications=0,faces=0,events=[];
 const attack=()=>{applications++;d.armies[0].hp-=19;return {ok:true,result:{damageToTarget:19,damageToAttacker:7}}};
 Object.assign(b,{game:{areas,apply:attack,executeAiAction:attack,unitCountry:()=>1,attackableDefender:t=>t.armies[0]},
 camera:{},_nativeAiWait:0,_nativeAiIterator:[{kind:'attack',from:0,to:1}][Symbol.iterator](),applyCamera(){},refresh(){},maskPendingOccupation(){},emitMapAttackResult(s,t,r){events.push([r.damageToTarget,r.damageToAttacker])}});
 global.WC2Babylon3D={active:true,battle:b,isStrategicOverview:()=>false,faceMapAttack(){faces++;return true}};
 if(ai)b.tickNativeAiTurn(.01);else player.call(b,d.armies[0],a.armies[0],a,d,0,1,a,d);
 if(type==='infantry'){
  for(now of [100,200,510,600,930,959]){b.tickMapAttackResults(.01);assert.equal(applications,0);assert.equal(d.armies[0].hp,100)}
  now=960;b.tickMapAttackResults(.01);b.finishRifleVolley();
  assert(!b.nativeAirCardBusy);
 }
 assert.equal(faces,1);assert.equal(applications,1);assert.equal(d.armies[0].hp,81);
 assert.deepEqual(events,[[19,0]]);
 now+=500;b.tickMapAttackResults(.01);assert.equal(faces,2);assert.equal(events.length,1);
 now+=960;b.tickMapAttackResults(.01);b.tickMapAttackResults(.01);
 assert.deepEqual(events,[[19,0],[0,7]]);assert.equal(applications,1);
 console.log('PASS',ai?'AI':'player',type);
}
