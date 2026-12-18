'use strict';
try {
 const gl=document.createElement('canvas').getContext('webgl2');
 if(!gl)throw Error('WebGL2 not available');
 let worst=0,count=0;
 for(const {data,inputs,uniforms,shader} of vectors){
  const prog=gl.createProgram();
  function compile(kind,source){
   const s=gl.createShader(kind);
   gl.shaderSource(s,source);gl.compileShader(s);
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
   gl.attachShader(prog,s);
  }
  compile(gl.VERTEX_SHADER,`#version 300 es
  precision highp float;
  #define attribute in
  #define texture2D texture
  ${uniforms}
  ${shader.CUSTOM_VERTEX_DEFINITIONS}
  uniform vec3 origin;
  in vec3 p;
  out vec3 result;
  void main(){
    mat4 finalWorld=mat4(1.);
    finalWorld[3].xyz=origin;
    vec3 positionUpdated=p;
    vec4 worldPos=vec4(p,1.);
    ${shader.CUSTOM_VERTEX_UPDATE_WORLDPOS}
    result=positionUpdated;
    gl_Position=worldPos;
  }`);
  compile(gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float;out vec4 color;void main(){color=vec4(1.);}');
  gl.transformFeedbackVaryings(prog,['result'],gl.INTERLEAVED_ATTRIBS);
  gl.linkProgram(prog);
  if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);
  const tex=gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D,tex);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,3,16*24,0,gl.RGBA,gl.FLOAT,new Float32Array(data));
  const uniform=n=>gl.getUniformLocation(prog,n);
  for(let j=0;j<8;j++)gl.uniform4f(uniform('wc2Actor'+j),j+1,0,0,j+1);
  const buffer=gl.createBuffer();
  gl.bindBuffer(gl.TRANSFORM_FEEDBACK_BUFFER,buffer);
  const group=inputs.length/8;
  const results=new Float32Array(3*group);
  gl.bufferData(gl.TRANSFORM_FEEDBACK_BUFFER,results.byteLength,gl.STREAM_READ);
  gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER,0,buffer);
  gl.enable(gl.RASTERIZER_DISCARD);
  for(let row=0;row<8;row++){
   const batch=inputs.filter(x=>x.row===row);
   if(batch.length!==group)throw Error('Incomplete model row');
   for(const [attribute,key,width] of [['p','position',3],['wc2Skin','skin',4]]){
    const location=gl.getAttribLocation(prog,attribute);
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(batch.flatMap(x=>x[key])),gl.STREAM_DRAW);
    gl.enableVertexAttribArray(location);
    gl.vertexAttribPointer(location,width,gl.FLOAT,false,0,0);
   }
   gl.uniform3f(uniform('origin'),row+1,0,0);
   gl.beginTransformFeedback(gl.POINTS);
   gl.drawArrays(gl.POINTS,0,group);
   gl.endTransformFeedback();
   gl.getBufferSubData(gl.TRANSFORM_FEEDBACK_BUFFER,0,results);
   for(const [i,{cc,lod,expected}] of batch.entries()){
   const result=results.subarray(3*i,3*i+3);
   const e=Math.hypot(...expected.map((x,j)=>x-result[j]));
   if(!(e<.0001)||gl.getError()!==gl.NO_ERROR)throw Error(cc+' LOD'+lod+' error '+e);
   worst=Math.max(worst,e);count++;
   }
  }
 }
 document.body.textContent='PASS '+count+' WebGL2 actual limb vertex samples, maximum CPU/GPU distance '+worst.toExponential(3);
}catch(e){document.body.textContent='FAILED '+e.message;}
