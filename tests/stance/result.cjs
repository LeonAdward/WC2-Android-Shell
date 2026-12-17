const fs=require('node:fs');
const log=fs.readFileSync(process.argv[2],'utf8');
const result=log.match(/<body>([^<]+)/)?.[1]||log.slice(-500);
console.log(result);
if(!/^PASS 256 WebGL2/.test(result))process.exit(1);
if(process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY,'\n'+result+'\n');
