const {chromium}=require('playwright-core'),fs=require('fs');
(async()=>{
const browser=await chromium.launch(process.env.LOCAL?{executablePath:'/usr/bin/chromium'}:{channel:'chrome'});
try{
const page=await browser.newPage();page.on('pageerror',console.error);
await page.goto('http://127.0.0.1:8388/balance-test.html');
const seed=+process.env.SEED;
let s=await page.evaluate(n=>initTest(n),seed);
if(s.enabled!==499||Object.values(s.countries).reduce((n,c)=>n+c.units,0)!==207||await page.evaluate(()=>g.areas.some(a=>a.enabled&&g.stackSlotsUsed(a)>4)))throw Error('setup');
for(;;){
const {round,coalitionWinner,sums,countries,economic}=s;
console.log(seed,round,coalitionWinner,sums.a,sums.b);
fs.appendFileSync('rounds.jsonl',JSON.stringify({seed,round,coalitionWinner,sums,countries,economic})+'\n');
if(s.ended||round>=300){
 console.log('FINAL',seed,round,coalitionWinner||'open',sums.a,sums.b,JSON.stringify(await page.evaluate(()=>moves)));
 break;
}
s=await page.evaluate(()=>{const {audit,...v}=step();return v});
}
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
