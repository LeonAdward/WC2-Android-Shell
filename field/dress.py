from datafield import *
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt
from scipy.spatial.transform import Rotation
from functools import lru_cache
src=asset('level20')
props={}
for k,o in src.objects.items():
 if o.type.value!=1:continue
 a=o.read_typetree();m=re.fullmatch('I4_(\\w+)_0',a['m_Name'])
 if m:props[m[1]]=[o]+[src.objects[r['component']['m_PathID']]for r in a['m_Component']]
def v(x,y,z):return dict(x=float(x),y=float(y),z=float(z))
def ptr(k):return dict(m_FileID=0,m_PathID=k)
class Assembler:
 def __init__(self,f,name,light):
  self.native={}
  for obj in f.objects.values():
   if obj.type.value!=1:continue
   a=obj.read_typetree()
   if not a['m_IsActive'] or a['m_Tag'] or not re.search('^(?:_?Sp_)?(?:bush|pine|maplespringbush|forestbush|bone|stal_|rock_s0|GenericRockDEP_Small)',a['m_Name'],re.I):continue
   seq=[f.objects[t['component']['m_PathID']]for t in a['m_Component']]
   kinds=[o.type.value for o in seq]
   if not (33 in kinds and 23 in kinds and set(kinds)<={4,193,33,23,64,65,136,208}):continue
   t=seq[0].read_typetree()
   if t['m_Children'] or min(t['m_LocalScale'].values())<.2:continue
   mr=seq[kinds.index(23)].read_typetree()
   if not mr['m_Enabled'] or mr['m_StaticBatchInfo']['subMeshCount'] or not seq[kinds.index(33)].read_typetree()['m_Mesh']['m_PathID']:continue
   key=a['m_Name'].split(' (')[0]
   self.native.setdefault(key,[obj]+seq)
  self.f=f;self.i=max(f.objects);self.name=name;self.light=light
  self.types={t.class_id:i for i,t in enumerate(f.types) if t.class_id!=114}
  self.ext={e.path:i+1 for i,e in enumerate(f.externals)}
 def file(self,i):
  if not i:return 0
  e=src.externals[i-1]
  if e.path not in self.ext:
   assert e.path in parts,e.path
   self.f.externals.append(copy.copy(e));self.ext[e.path]=len(self.f.externals)
  return self.ext[e.path]
 def bind(self,x):
  if isinstance(x,dict):
   if 'm_FileID' in x:
    if x['m_PathID']:
     assert x['m_FileID']
     x['m_FileID']=self.file(x['m_FileID'])
   else:
    for y in x.values():self.bind(y)
  elif isinstance(x,(list,tuple)):
   for y in x:self.bind(y)
 def add(self,key,x,y,z,theta,scale,idx):
  items=props[key] if key in props else self.native[key];f=self.f;go=self.i+1
  for obj in items:
   kind=obj.type.value
   if kind not in self.types:
    t=copy.copy(obj.serialized_type)
    if kind==114:
     sid=copy.copy(src.script_types[t.script_type_index])
     sid.local_serialized_file_index=self.file(sid.local_serialized_file_index)
     t.script_type_index=len(f.script_types);f.script_types.append(sid)
    self.types[kind]=len(f.types);f.types.append(t)
   self.i+=1;c=copy.copy(obj);c.assets_file=f;c.path_id=self.i;c.type_id=self.types[kind];c.serialized_type=f.types[c.type_id];f.objects[self.i]=c
   if kind==114:
    b=bytearray(obj.get_raw_data());struct.pack_into('<q',b,4,go)
    for off in [16,416,428]:struct.pack_into('<i',b,off,self.file(struct.unpack_from('<i',b,off)[0]))
    c.set_raw_data(bytes(b));continue
   a=obj.read_typetree()
   if kind==1:
    a.update(m_Name=f'Field_{self.name}_{key}_{idx}',m_Component=[dict(component=ptr(go+t))for t in range(1,len(items))])
   elif kind==4:
    a.update(m_Father=ptr(0),m_Children=[],m_LocalPosition=v(x,y,z),m_LocalScale=v(scale,scale,scale),m_LocalRotation=dict(x=0.,y=math.sin(theta/2),z=0.,w=math.cos(theta/2)),m_GameObject=ptr(go))
   else:
    a.pop('m_GameObject')
    if key in props:self.bind(a)
    elif kind==23:
     for prop in ('m_StaticBatchRoot','m_ProbeAnchor','m_LightProbeVolumeOverride'):a[prop]=ptr(0)
    a['m_GameObject']=ptr(go)
    if kind==23:
     a['m_LightmapIndex']=0 if self.light else 65535
     if self.light:a['m_LightmapTilingOffset']=dict(x=.0002,y=.0002,z=self.light[0],w=self.light[1])
   c.save_typetree(a)
def polys(nav):
 for tile in nav['m_NavMeshTiles']:
  b=bytes(tile['m_MeshData'])
  if not b:continue
  count,vertices=struct.unpack_from('<ii',b,20)
  pts=np.frombuffer(b,'<f4',vertices*3,72).reshape(-1,3)
  for i in range(count):
   off=72+vertices*12+32*i
   n=b[off+28]
   if n>=3:yield pts[list(struct.unpack_from('<6H',b,off)[:n])]
def world(f):
 trans={};items={};special=[]
 for k,o in f.objects.items():
  if o.type.value==4:trans[k]=o.read_typetree()
  if o.type.value==1:
   a=o.read_typetree()
   if a['m_Component'] and (a['m_IsActive'] or k==711):items[a['m_Component'][0]['component']['m_PathID']]=a['m_Name']
 @lru_cache(None)
 def matrix(k):
  t=trans[k];p=t['m_Father']['m_PathID']
  mat=np.eye(4);mat[:3,3]=list(t['m_LocalPosition'].values())
  mat[:3,:3]=Rotation.from_quat(list(t['m_LocalRotation'].values())).as_matrix()*list(t['m_LocalScale'].values())
  return matrix(p)@mat if p in trans else mat
 positions={}
 for t,name in items.items():
  if t not in trans:continue
  xyz=matrix(t)[:3,3].copy();positions[trans[t]['m_GameObject']['m_PathID']]=xyz
  radius=8 if re.search('entr|spawn|exit|door|quest|travel|npc|portal|trigger|player|dungeon|teleport|ladder|stairs|gateway|waypoint|boss|startpoint',name,re.I) else 1.15
  special.append((xyz[0],xyz[2],radius))
 matrix.cache_clear()
 return positions,special
# Each tuple is a small composition in metres, rotated as a unit around a landmark.
motifs={
 'supply':[('pallet',0,0,0,1.15),('crate',0,0,0,.94,.11),('box',1.09,.08,14,.97),('wheel',-1,.1,35,.85)],
 'convoy':[('cart',0,0,0,1.07),('axle',-.18,-.18,0,.96),('wheel',.95,.55,6,.98),('beam',-1.6,-.4,44,.75),('box',.7,-1.52,-18,.96)],
 'border':[('rail',0,0,0,.89),('post',0,-1.6,12,.96),('fence',.16,2.42,5,.87),('pile',.74,-.65,31,.45)],
 'watch':[('lamp',0,0,0,.88),('rock',-.47,-.32,0,.19),('box',.78,.15,18,.86)],
 'timber':[('beam',0,0,0,1.1),('beam',.32,0,7,.96),('beam',-.32,.3,-7,1.02),('pile',1,.18,90,.64),('post',-.8,-.86,12,.8)],
 'outcrop':[('rock',0,0,0,.56),('rock',.94,.37,70,.31),('rock',-.71,-.72,-35,.21),('pile',.81,-.65,8,.58)],
 'shale':[('rock',0,0,0,.29),('pile',.8,.35,39,.49),('pile',-.56,-.31,142,.35)],
 'ruins':[('post',0,0,0,.84),('post',0,1.21,-14,.62),('beam',-.3,.25,15,.74),('pile',.52,.1,0,.59)],
 'trail':[('pile',0,0,0,.47),('pile',.45,.22,73,.28)],
 'splinters':[('beam',0,0,15,.62),('pile',.39,-.3,25,.32)]}
zones={
 'market':('Town C3 C4 D2 D3 C8 D6 G2 E4','supply watch convoy watch'),
 'frost':('Winterlands A1 A2 A3 A4 A5 B2 B3 B4','outcrop timber shale watch'),
 'forest':('Elven Forest|G6|G7|D7|F3|F6|C6|E5','timber ruins shale border'),
 'quarry':('Mountain Range|E6|J5|D4|D5|F2|G1|B5','outcrop shale supply convoy'),
 'bastion':('B6 B7 C7 F4 F5 E2 E3','border watch supply ruins'),
 'pasture':('Imperial Vale|G3|G4|G5|H4|C5','border convoy supply timber'),
 'camp':('Orc Plains|H3|H5|I3|I4|I5|J4','ruins convoy border supply')}
def theme(s):
 for tag,(names,keys) in zones.items():
  if s in names.split('|' if '|' in names else ' '):return tag,keys.split()
 raise ValueError(s)
dy=dict(cart=.04,wheel=-.04,axle=.51,beam=.025,crate=-.025,box=-.02,pallet=-.02,fence=-.09,rail=-.13,post=-.1,lamp=-.12,rock=-.5,pile=-.09)
radius=dict(cart=1.2,wheel=.55,crate=.64,box=.48,fence=1.55,rail=1.55,post=.32,lamp=.38,rock=1.96)

def decorate(j):
 name='level'+str(j);f=asset(name);k,n,o=locations[j];shared=asset(n)
 def fetch(r):
  path,id=resolve(name,f,r)
  return (shared if path==n else asset(path)).objects[id]
 setting=lambda ty:next(t for t in f.objects.values()if t.type.name==ty).read_typetree()
 lm=setting('LightmapSettings')['m_Lightmaps'];uv=None
 if lm and lm[0]['m_Lightmap']['m_PathID']:
  im=fetch(lm[0]['m_Lightmap']).read().image.convert('L').resize((96,96))
  brightness=np.array(im)
  y,x=np.unravel_index(np.abs(brightness.astype(float)-np.percentile(brightness[brightness>0],69) if brightness.max() else brightness).argmin(),brightness.shape)
  uv=(float((x+.5)/96),float(1-(y+.5)/96))
 nav=fetch(setting('NavMeshSettings')['m_NavMeshData']).read_typetree()
 pos,avoid=world(f);x0,y0,z0=pos[k]
 ground=shared.objects[o].read_typetree();h=ground['m_Heightmap'];res=h['m_Resolution'];sx,sy,sz=h['m_Scale'].values()
 H=np.array(h['m_Heights']).reshape(res,res)*sy/32767+y0
 def height(x,z):
  u=(x-x0)/sx;w=(z-z0)/sz;a,b=int(u),int(w);u-=a;w-=b
  return (H[b,a]*(1-u)+H[b,a+1]*u)*(1-w)+(H[b+1,a]*(1-u)+H[b+1,a+1]*u)*w
 rng=random.Random(2413+j);zone,keys=theme(scenes[j]);assembler=Assembler(f,scenes[j],uv)
 stats=collections.Counter();spots=[];groups=collections.Counter()
 unit=3;szx=int((res-1)*sx*unit);szz=int((res-1)*sz*unit)
 def pix(x,z):return (int((x-x0)*unit),int((z-z0)*unit))
 mask=Image.new('L',(szx,szz));draw=ImageDraw.Draw(mask);flats=[];pads=[]
 for p in polys(nav):
  draw.polygon([pix(x,z) for x,_,z in p],fill=1)
  if np.ptp(p[:,1])<.075:
   center=p.mean(axis=0);flats.append(tuple(map(float,center)))
   if j==23:
    q=p[:,::2]-center[::2];t=np.roll(q,1,axis=0)
    r=np.min(np.abs(q[:,0]*t[:,1]-q[:,1]*t[:,0])/np.maximum(np.linalg.norm(q-t,axis=1),.001))
    if r>1.3:pads.append(flats[-1])
 walk=np.array(mask);assert walk.any(),j
 inside=distance_transform_edt(walk)/unit
 outside=distance_transform_edt(1-walk)/unit
 mask=Image.new('L',(szx,szz));draw=ImageDraw.Draw(mask)
 for x,z,r in avoid:
  u,w=pix(x,z);d=int(r*unit+.5)
  draw.ellipse((u-d,w-d,u+d,w+d),fill=1)
 clear=distance_transform_edt(1-np.array(mask))/unit
 roads=[]
 for a,r in enumerate(ground['m_SplatDatabase']['m_TerrainLayers']):
  fn,i=resolve(n,shared,r)
  if fn==n and re.search('dirt|road|path',shared.objects[i].read_typetree()['m_Name'],re.I):
   ref=ground['m_SplatDatabase']['m_AlphaTextures'][a//4]
   rgb=shared.objects[ref['m_PathID']].read().image.convert('RGBA')
   roads.append(np.asarray(rgb)[::-1,:,a%4])
 def plan(group,x,z,level=None):
  if any((x-xx)**2+(z-zz)**2<gap**2 for xx,zz,gap in spots):return
  angle=rng.uniform(-math.pi,math.pi);c=math.cos(angle);s=math.sin(angle);fac=rng.uniform(.79,1.12);pending=[]
  for key,dx,dz,offset,sc,*lift in motifs[group]:
   X=x+(dx*c+dz*s)*fac;Z=z+(dz*c-dx*s)*fac;u,w=pix(X,Z)
   if not (unit*3<u<szx-unit*3 and unit*3<w<szz-unit*3):return
   scale=sc*fac;rad=radius.get(key,0)*scale
   if rad and outside[w,u]<rad+.75 and inside[w,u]<rad+2.5:return
   if clear[w,u]<rad+.15:return
   if level is None:
    if any(v[int(w*v.shape[0]/szz),int(u*v.shape[1]/szx)]>92 for v in roads):return
    y=height(X,Z);d=max(.31,rad*.75)
    samples=[height(X+d,Z),height(X-d,Z),height(X,Z+d),height(X,Z-d)]
    if max(samples)-min(samples)>(.55 if key=='rock' else .17):return
    y=.5*(min(samples)+y)
   else:y=level
   pending.append((key,X,y+scale*dy[key]+(lift[0]*fac if lift else 0),Z,angle+math.radians(offset),scale))
  for item in pending:
   assembler.add(*item,sum(stats.values()));stats[item[0]]+=1
  groups[group]+=1;spots.append((x,z,6.2 if len(pending)>2 else 4.6))
 target=34 if 6<=j<=10 else 18 if j==4 else 24
 if j!=23:
  rows,cols=np.where((inside>4.3)&((inside<8.5)|(j==7))&(clear>1.8))
  for a in rng.sample(range(len(rows)),min(2600,len(rows))):
   choices=[g for g in keys if groups[g]<target//3+1]
   if not choices:break
   plan(rng.choice(choices),x0+(cols[a]+.5)/unit,z0+(rows[a]+.5)/unit)
   if len(spots)>=target*.72:break
  rows,cols=np.where((outside>1.2)&(outside<3.5)&(clear>1.1))
  for a in rng.sample(range(len(rows)),min(3600,len(rows))):
   plan(rng.choice(keys),x0+(cols[a]+.5)/unit,z0+(rows[a]+.5)/unit)
   if len(spots)>=target:break
  rows,cols=np.where((outside>.1)&(outside<1.6)&(clear>.5))
  for a in rng.sample(range(len(rows)),min(3000,len(rows))):
   plan(rng.choice(['trail','splinters'] if zone not in ('quarry','frost')else ['trail','trail','splinters']),x0+(cols[a]+.5)/unit,z0+(rows[a]+.5)/unit)
   if len(spots)>=target+12:break
 # The walled E4 district is mesh-built. Its two terrain components are inactive.
 if j==23:
  rng.shuffle(pads)
  for x,y,z in pads:
   plan('watch',x,z,y-.08)
   if len(spots)>=10:break
 if len(spots)<target:
  rng.shuffle(flats)
  for x,y,z in flats:
   u,w=pix(x,z)
   if not (3<u<szx-3 and 3<w<szz-3):continue
   if j!=23 and abs(height(x,z)-y)>.22:continue
   plan(rng.choice(['trail','splinters']),x,z,y-.08 if j==23 else None)
   if len(spots)>=target:break
 if assembler.native and j!=23:
  rows,cols=np.where((((outside>1.9)&(outside<3.8))|((j==7)&(inside>4)))&(clear>1.3))
  for a in rng.sample(range(len(rows)),min(1800,len(rows))):
   x=x0+(cols[a]+.5)/unit;z=z0+(rows[a]+.5)/unit
   if not x0+3<x<x0+(res-1)*sx-3 or not z0+3<z<z0+(res-1)*sz-3:continue
   if any((x-xx)**2+(z-zz)**2<16 for xx,zz,gap in spots):continue
   if abs(height(x-1,z)-height(x+1,z))+abs(height(x,z-1)-height(x,z+1))>.85:continue
   key=rng.choice(sorted(assembler.native));sc=rng.uniform(.52,.82)
   if 'pine' in key:sc*=.73
   assembler.add(key,x,height(x,z)-.065,z,rng.uniform(-3.14,3.14),sc,sum(stats.values()))
   stats['local']+=1;spots.append((x,z,4));groups['local']+=1
   if stats['local']>=(26 if zone in ('forest','frost') else 13):break
 print(j,scenes[j],zone,len(spots),sum(stats.values()),dict(groups),flush=True)
 assert spots,j
 blob=f.save();test=parse(blob);assert len(test.objects)==len(f.objects)
 for id,obj in test.objects.items():
  assert obj.get_raw_data()==(f.objects[id].data or f.objects[id].get_raw_data()),(id,obj.type)
  if obj.type.value!=1:continue
  go=obj.read_typetree()
  if not go['m_Name'].startswith('Field_'):continue
  for r in go['m_Component']:
   c=test.objects[r['component']['m_PathID']]
   assert struct.unpack_from('<q',c.get_raw_data(),4)[0]==id
   if c.type.value==114:assert test.script_types[c.serialized_type.script_type_index].local_identifier_in_file==3864
   else:c.read_typetree()
 return blob,stats
if __name__=='__main__':
 for j in list(map(int,sys.argv[1:])) or locations:
  try:decorate(j)
  except Exception:
   import traceback;print('FAIL',j,flush=True);traceback.print_exc()
  gc.collect()
