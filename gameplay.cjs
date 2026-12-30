const assert=require("node:assert/strict");
(async()=>{
 let b=await require('playwright-core').chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--enable-unsafe-swiftshader']});
 try{
 let p=await b.newPage({viewport:{width:720,height:330},hasTouch:true});const errors=[];
 p.on('pageerror',e=>errors.push(e.message));p.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
 await p.goto('http://127.0.0.1:8256');p.setDefaultTimeout(70000);
 const tap=s=>p.locator(s).first().tap();
 const fs=require('fs'),dir='frames',auto=process.argv[2]==='auto';fs.mkdirSync(dir,{recursive:true});
 const c=await p.context().newCDPSession(p), times=[];
 c.on('Page.screencastFrame',async f=>{
   c.send('Page.screencastFrameAck',{sessionId:f.sessionId}).catch(()=>{});
   fs.writeFileSync(dir+'/'+String(times.length).padStart(5,'0')+'.jpg',Buffer.from(f.data,'base64'));
   times.push(f.metadata.timestamp);
 });
 await c.send('Page.startScreencast',{format:'jpeg',quality:72,maxWidth:640,maxHeight:293,everyNthFrame:1});
 const snap=async id=>{await p.waitForTimeout(440);await p.screenshot({path:dir+'/'+id+'.png',timeout:60000})};
 await snap('home');await tap('#home nav button');await p.waitForSelector('#choose:not([hidden])');await snap('create');await tap('[data-role=knight]');await snap('warrior');
 await p.evaluate(()=>settings.quality='low');
 await tap('#next58');await p.waitForFunction(()=>!!portrait60,null,{timeout:60000});await snap('next');if(process.argv[2]==='final'){await p.locator('#type60').fill('1');await p.waitForFunction(()=>portrait60?.state.type===1,null,{timeout:60000});await snap('female')}
 if(process.argv[2]!=='before'&&await p.evaluate(()=>!launching&&!playing)){await tap('#start60');await snap('aim');await tap(auto?'#aim60 button':'#aim60 button:last-of-type')}
 await p.waitForFunction(()=>el('breakout').classList.contains('opening60')&&!el('breakout').classList.contains('waiting60'),null,{timeout:150000});
 await snap('entry');p.on('dialog',d=>d.accept());assert.equal(await p.evaluate(()=>settings.autoAim),auto);if(auto)await tap('#skip60');
 const touch=(type,x,y)=>c.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y}]});
 await touch('touchStart',130,155);await touch('touchMove',148,135);
 await p.waitForTimeout(460);await snap('floating');
 assert(await p.evaluate(()=>el('runStick').style.bottom==='auto'));
 await touch('touchEnd');
 await tap('#runGuide');
 const a=await p.locator('#runAttack').boundingBox();const x=a.x+a.width/2,y=a.y+a.height/2;
 await touch('touchStart',x,y);await touch('touchMove',x+18,y-16);
 await snap('aiming');await touch('touchMove',x,y);
 
 await p.waitForFunction(()=>el('runObjective').textContent.includes('离开山洞'),null,{timeout:160000});await touch('touchEnd');await snap('guard');assert((await p.innerText("#runObjective")).includes("1/1"));
 if((await p.innerText('#runGuide'))==='寻路')await tap('#runGuide');
 await p.waitForFunction(()=>!el('runModal').hidden,null,{timeout:160000});
 await snap('won');console.log('Guard:',await p.innerText('#runTitle'),errors.slice(0,6));
 assert.match(await p.innerText('#runTitle'),/已离开山洞/);await tap('#runResume');
 await p.waitForFunction(()=>playing||!el('loadRetry').hidden,null,{timeout:270000});
 console.log(await p.evaluate(()=>[playing,el('loadmsg').textContent]),errors.slice(0,5));
 assert(await p.evaluate(()=>playing));
 await snap('play');
 const state=await p.evaluate(()=>slotData(current).world);
 assert.equal(state.region,'I4');assert.equal(state.quests65[65],1);assert.equal(state.quests65[66],-1);
 if(auto)assert.equal(state.quests65[87],1);
 console.log(await p.evaluate(()=>slotData(current).world.quests65));await p.keyboard.down('KeyD');await p.waitForTimeout(2300);await p.keyboard.up('KeyD');
 await p.keyboard.down('Space');await p.waitForTimeout(1200);await p.keyboard.up('Space');await snap('move');
 await c.send('Page.stopScreencast');fs.writeFileSync(dir+'/times.json',JSON.stringify(times));
 console.log(dir,times.length,errors.slice(0,6));assert.deepEqual(errors,[]);
 }finally{await b.close()}
})()
