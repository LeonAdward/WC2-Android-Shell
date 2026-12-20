const {chromium}=require('playwright-core'), assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try {
  for(const [view,lod,country='fr'] of [['proportion',0,'gb'],['fit',0,'gb'],['drape',0,'gb'],['equipment',0,'de'],['proportion',0,'de'],['fit',0,'de'],['drape',0,'de'],['fit',1,'de'],['fit',2,'de'],['fit',3,'de'],['proportion',0],['equip',0],['fit',0],['fit',1],['drape',0],['rebuild',0],['grasp',0],['tunic',0],['grasp',1],['grasp',2],['grasp',3]]){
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
   if(view==='proportion')assert(result.stats[3].runFrames&&result.stats[4].runFrames&&result.stats[5].actions);
   else if(view==='drape')assert(result.stats.every(s=>s.runFrames));
   else if(lod<2){assert(result.stats[1].runFrames);assert(result.stats[2].actions)}
   const snap=await page.screenshot({path:'renders/'+(country==='fr'?'':country+'-')+view+lod+'.png'});
   assert(snap.length>30000,'Empty frame');
   console.log(country,view,lod,snap.length,result.stats[1],result.stats[2]);
   if(country!=='fr' && view==='proportion' && lod===0){
    assert.equal(await page.evaluate(()=>window.showJoints()),120);
    const annotated=await page.screenshot({path:'renders/'+country+'-joints0.png'});
    assert(!annotated.equals(snap));
   }
   await page.close();
  }
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
