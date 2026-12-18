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
  gl.bufferData(gl.TRANSFORM_FEEDBACK_BUFFER,12,gl.STREAM_READ);
  gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER,0,buffer);
  const result=new Float32Array(3);
  gl.enable(gl.RASTERIZER_DISCARD);
  for(const {cc,lod,skin,position,expected,dynamic,row} of inputs){
   gl.vertexAttrib3fv(gl.getAttribLocation(prog,'p'),position);
   gl.vertexAttrib4fv(gl.getAttribLocation(prog,'wc2Skin'),skin);
   // Permute active rows in a separate run if expanding to crowds.
   gl.uniform3f(uniform('origin'),dynamic?row+1:25,0,0);
   gl.beginTransformFeedback(gl.POINTS);
   gl.drawArrays(gl.POINTS,0,1);
   gl.endTransformFeedback();
   gl.getBufferSubData(gl.TRANSFORM_FEEDBACK_BUFFER,0,result);
   const e=Math.hypot(...expected.map((x,j)=>x-result[j]));
   if(!(e<.0001)||gl.getError()!==gl.NO_ERROR)throw Error(cc+' LOD'+lod+' error '+e);
   worst=Math.max(worst,e);count++;
  }
 }
 document.body.textContent='PASS '+count+' WebGL2 actual limb vertex samples, maximum CPU/GPU distance '+worst.toExponential(3);
}catch(e){document.body.textContent='FAILED '+e.message;}
