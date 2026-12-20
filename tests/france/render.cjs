const {chromium}=require('playwright-core'), assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try {
  const mapping=require('./installed/assets/wc2-static/imported/batch_manifest.json').mapping.infantry;
  const nations=Object.keys(mapping);
  assert.equal(nations.length,8);
  assert.equal(new Set(Object.values(mapping)).size,8);
  const sheets=nations.flatMap(country=>[0,1,2,3].map(lod=>['proportion',lod,country]));
  for(const [view,lod,country='fr'] of [['stock',0,'am'],['stock',0,'cn'],['stock',0,'ja'],['fit',0,'am'],['fit',0,'cn'],['fit',0,'ja'],['fit',0,'ru'],['fit',0,'sovietpair'],['fit',0,'*'],['fit',0,'pair'],...sheets,['fit',0,'gb'],['drape',0,'gb'],['equipment',0,'de'],['fit',0,'de'],['drape',0,'de'],['fit',1,'de'],['fit',2,'de'],['fit',3,'de'],['equip',0],['fit',0],['fit',1],['drape',0],['rebuild',0],['grasp',0],['tunic',0],['grasp',1],['grasp',2],['grasp',3]]){
   const page=await browser.newPage({viewport:lod?{width:660,height:440}:{width:1320,height:880}});
   const errors=[];
   page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   page.on('pageerror',e=>errors.push(String(e)));
   page.on('response',r=>{if(!r.ok())errors.push(r.url())});
   await page.goto('http://127.0.0.1:8321/'+view+'.html?pose=idle&lod='+lod+'&country='+country);
   await page.waitForFunction(()=>!!window.statusSheet,null,{timeout:90000});
   const result=await page.evaluate(()=>window.statusSheet);
   assert(!result.error,result.error);assert.deepEqual(errors,[]);
   assert.equal(result.stats.length,6);
   if((view==='stock'||view==='fit')&&['am','cn','ja','ru','sovietpair','pair','*'].includes(country))assert(result.stats[4].runFrames&&result.stats[5].actions);
   if(view==='proportion'){
    assert(result.stats[3].runFrames&&result.stats[4].runFrames&&result.stats[5].actions);
    for(const [index,stats] of result.stats.entries()){
     const active=index>=3||lod<2;
     assert.equal(stats.actors,Number(active),country+' LOD'+lod+' view '+index);
     assert.equal(stats.uploads,Number(active));
    }
   }
   else if(view==='drape')assert(result.stats.every(s=>s.runFrames));
   else if(lod<2){assert(result.stats[1].runFrames);assert(result.stats[2].actions)}
   const snap=await page.screenshot({path:'renders/'+(country==='fr'?'':country==='*'?'generic-':country+'-')+view+lod+'.png'});
   assert(snap.length>30000,'Empty frame');
   console.log(country,view,lod,snap.length,result.stats[1],result.stats[2]);
   if(['de','gb','am','ja','cn'].includes(country) && view==='proportion' && lod===0){
    assert.equal(await page.evaluate(()=>window.showJoints()),120);
    const annotated=await page.screenshot({path:'renders/'+country+'-joints0.png'});
    assert(!annotated.equals(snap));
   }
   await page.close();
  }
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
