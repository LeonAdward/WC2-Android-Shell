const {chromium}=require('playwright-core'),fs=require('fs'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const page=await browser.newPage();
 await page.goto('http://127.0.0.1:8388/balance-test.html');
 const seed=Number(process.env.SEED);
 let s=await page.evaluate(n=>initTest(n),seed);
 assert.equal(s.enabled,983);
 assert.equal(Object.values(s.countries).reduce((n,x)=>n+x.units,0),271);
 assert.equal(Object.keys(s.countries).length,19);
 assert.deepEqual(Object.keys(s.countries).filter(k=>s.countries[k].alliance==='n').sort(),['ch','fl','se']);
 for(const [id,rate] of Object.entries({am:1.60,gb:1.30,fr:1.06,ru:1.07}))assert.equal(s.countries[id].taxRate,rate);
 let early;
 for(;;){
 const {round,coalitionWinner,sums,countries,economic,ended}=s;
 fs.appendFileSync('rounds.jsonl',JSON.stringify({seed,round,coalitionWinner,sums,countries,economic})+'\n');
 if(round<=120&&ended)early=coalitionWinner;
 if(ended||round>=301){
 console.log('C7_FINAL',JSON.stringify({seed,at120:early||'open',at300:coalitionWinner||'open',round:Math.min(round,300),sums}));
 break;
 }
 s=await page.evaluate(()=>{const {audit,...v}=step();return v});
 assert(s.ended||s.round===round+1);
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
