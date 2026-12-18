"""Read real WS2B mesh samples from the installed overlay, no textures required."""
import json,struct,sys,math
from pathlib import Path
root=Path(sys.argv[1])
out=Path(sys.argv[2])
for f in ['infantry_data.js','infantry.js']:
 (out/f).write_bytes((root/'Code'/f).read_bytes())
base=root/'wc2-static/imported'
m=json.loads((base/'batch_manifest.json').read_bytes())
allrows={}
for cc,file in m['mapping']['infantry'].items():
 model=m['models'][file];rows=[]
 for entry in [model]+model['lods'][1:]:
  b=(base/entry['bin']).read_bytes()
  assert b[:4]==b'WS2B'
  n,_,size,_=struct.unpack_from('<HHII',b,16);o=(28+n+3)&~3
  samples=[];feet=[[],[]]
  pool={k:[] for k in [6,7,10,11,16,20]}
  for i in range(size):
   p=struct.unpack_from('<3f',b,o+12*i)
   w=struct.unpack_from('<4f',b,o+32*size+16*i)
   W=[0.]*24
   for x in w:W[int(x%64)//2]+=x%2
   for k in pool:
    if W[k]>.4:pool[k].append([p,w])
   for j,k in enumerate([16,20]):
    if W[k]+W[k+1]>.6 and p[1]<.09:feet[j].append(p)
  for k in [6,7,10,11,16,20,16,20]:
   group=pool[k]
   assert group,(cc,k)
   samples.append(group[len(group)*(2 if len(samples)<6 else 4)//5])
  rows.append(samples)
  if len(rows)==1:
   yaw=[]
   for group in feet:
    points=[(z,-x) if cc=='*' else (x,z) for x,y,z in group]
    a,b=[sum(k)/len(k) for k in zip(*points)]
    points=[(x-a,z-b) for x,z in points]
    yaw.append(.5*math.atan2(2*sum(x*z for x,z in points),sum(x*x-z*z for x,z in points)))
 allrows[file]=dict(cc=cc,yaw=yaw,rows=rows)
(out/'samples.json').write_text(json.dumps(allrows,separators=(',',':')))
