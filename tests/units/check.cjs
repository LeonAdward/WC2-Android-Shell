const {chromium}=require('playwright-core'),fs=require('fs'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:540,height:300}});
  const errors=[];
  page.on('console',m=>{if(m.type()==='error'||m.text().includes('[WC2]')) errors.push([m.text(),m.location().url])});
  page.on('pageerror',e=>errors.push(String(e)));
  // Chromium revalidates scripts on the reload between unit and terrain tests.
  page.on('response',r=>{if(!r.ok() && r.status()!==304)errors.push([r.status(),r.url()])});
  await page.goto('http://127.0.0.1:8323/test.html');
  const data=require('./geometry.json'),results=[];
  const manifest=require('./installed/assets/wc2-static/imported/batch_manifest.json');
  const mapped=Object.entries(manifest.mapping).filter(([type])=>type!=='infantry').flatMap(([,v])=>Object.values(v));
  assert.equal(mapped.length,51);
  assert.deepEqual(mapped.sort(),Object.keys(data).sort());
  assert.deepEqual(await page.evaluate(()=>Object.keys(WC2AttackMounts).sort()),mapped);
  let id=0;
  for(const [file,info] of Object.entries(data)){
   const label=String(id++).padStart(2,'0');
   assert.equal(manifest.mapping[info.kind][info.country],file);
   for(const near of (info.nearHash?[false,true]:[false])){
    const version=near?{...info,near,level:0}:info;
    const {frames,...result}=await page.evaluate(params=>checkUnit(...params),[file,version]);
    assert.deepEqual(errors,[]);
    const key=label+(near?'-near':'');
    assert.equal(frames.length,4);
    frames.forEach((png,j)=>{
     const buffer=Buffer.from(png,'base64');assert(buffer.length>2200);
     fs.writeFileSync('renders/'+key+'-'+j+'.png',buffer);
    });
    results.push({key,file,kind:info.kind,country:info.country,level:version.level,...result});
    console.log(key,file,version.level,result);
   }
  }
  fs.writeFileSync('renders/summary.json',JSON.stringify(results,null,2));
  console.log('PASS',results.length,'mesh variants',results.length*4,'WebGL frames');
  await page.reload();
  await page.addScriptTag({url:'terrain_test.js'});
  const {rows,images}=await page.evaluate(()=>terrainQA());
  assert.deepEqual(errors,[]);
  assert.equal(Object.keys(images).length,6);
  for(const [name,png] of Object.entries(images))fs.writeFileSync('renders/'+name+'.png',Buffer.from(png,'base64'));
  fs.writeFileSync('renders/terrain.json',JSON.stringify(rows,null,2));
  console.log('PASS WebGL terrain lighting, LOD, tint, selection and coast',rows);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
