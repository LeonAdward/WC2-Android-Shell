const assert = require('node:assert/strict');
const fs = require('node:fs');
const source = fs.readFileSync(process.argv[2], 'utf8');
new Function(source);
function section(start, end) {
  const i = source.indexOf(start);
  const j = source.indexOf(end, i);
  assert(i >= 0 && j > i);
  return source.slice(i, j);
}
const helpers = section('function viewportPacing', '// BabylonJS 9.35');
const grant = section('async v7WaitGpuSubmission', 'async withTerrainGpuSlot');
const policy = section('adaptiveModelUploadPolicy(){', 'async waitP16RetiredUploads');
const app = {uiStats:{frames:1}, _lastFrameMs:4};
let pressure = 'normal', mode = 'open', clock = 0;
const host = {WC2_BABYLON_APP:app, WC2_MEMORY_POLICY:{sample:()=>pressure,viewportMode:()=>mode}};
const {viewer, pace} = new Function('global','performance','sceneDisposed',helpers+
  'return {viewer:{'+grant+','+policy+'},pace:viewportPacing}')(host,{now:()=>clock},()=>false);
const fast = pace(4,null,.2,'normal');
assert(fast.buildBudgetMs > pace(11,null,.2,'normal').buildBudgetMs);
assert.equal(pace(30,fast,.1,'normal').uploadBudgetMs,0);
assert.equal(pace(3,fast,.1,'critical').buildBudgetMs,0);
assert(pace(3,fast,.98,'normal').uploadBudgetMs < fast.uploadBudgetMs);
let frames = 0, polls = 0, deleted = 0;
Object.assign(viewer,{
 scene:{},_v8SceneEpoch:1, _adaptiveModelUploadSamples:0,
 isStrategicOverview:()=>false,isResourceStreamingPaused:()=>false,
 waitForResourceWindow:()=>true,isCameraGpuBusy:()=>false,p33ModelCoverage:()=>1,
 v7GpuBudgetSnapshot:()=>({totalUsed:1,totalBudget:10}),
 waitForSceneTurn(){
   assert(++frames<80);
   app.uiStats.frames++;
   clock+=17;
   return true;
 }
});
async function batch(count,cost=0){
 const start=frames;
 const results=await Promise.all(Array.from({length:count},async()=>{
   const ok=await viewer.v7WaitGpuSubmission('base-geometry',()=>true,4096);
   clock+=cost;
   return ok;
 }));
 assert(results.every(Boolean));
 return frames-start;
}
(async()=>{
 assert.equal(await batch(6),1);
 assert.equal(await batch(4,12),4);
 app._lastFrameMs=32;
 assert.equal(await batch(4),4);
 app._lastFrameMs=3;
 pressure='critical';
 assert.equal(await batch(3),3);
 pressure='normal';
 viewer.engine={_gl:{TIMEOUT_EXPIRED:1,WAIT_FAILED:2,fenceSync:()=>({}),
   clientWaitSync(sync,flags,timeout){assert.equal(timeout,0);polls++;return 1;},
   deleteSync(){deleted++;}}};
 await batch(12);
 assert.equal(polls,8);
 assert.equal(deleted,1);
 mode='blocked';
 assert.equal(await viewer.v7WaitGpuSubmission('model-texture',()=>true),false);
 mode='open';
 const pending=viewer.v7WaitGpuSubmission('terrain',()=>true);
 viewer._v8SceneEpoch++;
 assert.equal(await pending,false);
 console.log('PASS: pacing, grants, slow uploads, pressure, GPU timeout, cleanup, blocked models, scene cancellation');
})().catch(e=>{console.error(e);process.exitCode=1;});
