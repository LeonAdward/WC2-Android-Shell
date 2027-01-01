from surface import *
from dress import decorate,ptr
from scipy.ndimage import distance_transform_edt, gaussian_filter
from PIL import ImageDraw
N=2048
root=Path('/dev/shm/render' if local else '.')
main='sharedassets20.assets';outdoor='sharedassets6.assets'
s=asset(main);g=asset(outdoor)
def append(o,a):
 c=copy.copy(o);c.assets_file=s;c.path_id=max(s.objects)+1
 c.type_id=next(i for i,t in enumerate(s.types)if t.class_id==o.type.value)
 c.serialized_type=s.types[c.type_id];s.objects[c.path_id]=c;c.save_typetree(a)
 return c.path_id
def ext(file,path):
 for i,x in enumerate(file.externals):
  if x.path==path.path:return i+1
 file.externals.append(copy.copy(path));return len(file.externals)
def noise(w,h=None,size=N):
 h=h or w
 a=rng.standard_normal((h,w),dtype='f')
 return np.asarray(Image.fromarray(np.pad(a,2,mode='wrap')).resize((size,size),Image.Resampling.BICUBIC,box=(2,2,w+2,h+2)))
def compress(im):
 buf=bytearray()
 while True:
  w,h=im.size
  buf+=context(6).compress(ac.ASTCImage(ac.ASTCType.U8,w,h,data=im.tobytes()),ac.ASTCSwizzle.from_str('rgba'))
  if w==1:return bytes(buf)
  im=im.resize((w//2,h//2),Image.Resampling.BOX)
def encode(k,rgb):
 im=Image.fromarray(np.clip(rgb,0,255).astype('uint8'))
 o=s.objects[k];a=o.read_typetree()
 buf=compress(im)
 a.update(m_Width=N,m_Height=N,m_CompleteImageSize=len(buf),m_TextureFormat=56,m_MipCount=12,m_StreamingMipmaps=False)
 a['m_TextureSettings'].update(m_FilterMode=2,m_Aniso=4,m_MipBias=-.22)
 a['image data']=buf;o.save_typetree(a)
 print('baked',k,len(buf),flush=True)
def field(k,n):
 global rng
 rng=np.random.default_rng(3791+k)
 def source(k):
  return np.asarray(s.objects[k].read().image.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((N,N),Image.Resampling.BICUBIC),dtype='f')
 atlas=source(k);rgb=atlas[:,:,:3];large=noise(7);mid=noise(48);grit=noise(870)
 rgb[:]*=(1+large[:,:,None]*.046)
 if k>=18:
  dirt=k==18;grass=k==20;stone=k==24
  base={18:[148,111,76],20:[116,108,56],22:[101,75,48],24:[127,115,92]}[k]
  rgb[:]=rgb*.47+np.array(base,dtype='f')*.53
  rgb[:]+=large[:,:,None]*[8,10,5]+mid[:,:,None]*6
  if grass:rgb[:]+=np.clip(noise(12),0,1)[:,:,None]*[-21,-7,1]
  height=mid*2+grit*1.7+noise(230)*2.5
  # Scattered clasts and windblown stems across a seamless tile
  mask=Image.new('L',(N,N));d=ImageDraw.Draw(mask)
  for _ in range(54000 if grass else 9300):
   x,y=rng.integers(0,N,2);r=rng.uniform(1,7 if dirt else 14);l=int(rng.integers(50,255))
   if grass:
    pts=[(x,y),(x+r*.36,y+1),(x+r*.9,y+r*2)]
   else:
    pts=[(x+r*b,y+r*c) for b,c in [(-.9,0),(-.5,-.54),(.33,-.61),(.8,-.16),(.3,.5),(-.3,.63)]]
   for a in ([0,N] if x<16 else [0,-N] if x>N-16 else [0]):
    for b in ([0,N] if y<32 else [0,-N] if y>N-32 else [0]):d.polygon([(u+a,v+b)for u,v in pts],fill=l)
  m=gaussian_filter(np.asarray(mask,dtype='f')/255,.62,mode='wrap')
  height+=m*12
  rgb[:]+=m[:,:,None]*([33,28,8] if grass else [29,28,25])
  if stone:
   # Weathered seams in layered shale
   y,x=np.ogrid[:N,:N];phase=(x*4+y*10)*(math.pi*2/N)+large*1.1+noise(21)*.36+mid*.13
   seam=np.exp(-np.abs(np.sin(phase))*17).astype('f')
   height-=seam*9;rgb[:]-=seam[:,:,None]*32
  rgb[:]+=grit[:,:,None]*6
 elif k==11:
  moss=np.clip(-large+mid*.27-.45,0,1)
  rgb[:]+=moss[:,:,None]*[-10,3,-17]+grit[:,:,None]*5
  height=mid*4+grit*1.45+noise(170)*3
 else:
  grain=noise(420,31)*.65+noise(770,98)*.6
  height=grain*3+mid+grit
  rgb[:]=rgb*[1.07,.98,.86]+grain[:,:,None]*8+grit[:,:,None]*3
 ao=np.clip(gaussian_filter(height,3,mode='wrap')-height,0,12)
 rgb[:]-=ao[:,:,None]*1.2
 encode(k,atlas)
 if n:
  normal=source(n);xy=(normal[:,:,:2]-127.5)/127.5
  for axis in (0,1):
   xy[:,:,axis]+=(np.roll(height,1,1-axis)-np.roll(height,-1,1-axis))*.027
  xy/=np.sqrt(1+(xy**2).sum(2))[:,:,None]
  normal[:,:,:2]=127.5+127.5*xy
  normal[:,:,2]=127.5+127.5*np.sqrt(np.maximum(0,1-(xy**2).sum(2)))
  encode(n,normal)
def repaint(o,span):
 global rng
 rng=np.random.default_rng(span)
 a=o.read_typetree();w=1024
 src=np.asarray(o.read().image.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM))
 layers=np.stack([np.asarray(Image.fromarray(src[:,:,i]).resize((w,w),Image.Resampling.BICUBIC),dtype='f')/255 for i in range(4)],-1)
 layers/=np.maximum(layers.sum(2,keepdims=True),.001)
 path=layers[:,:,3].copy()
 # Extract the centre line from distance ridges; follow the road instead of tiling wheel marks.
 def skeletonize(mask):
  a=np.pad(mask,1).astype('u1');x=a[1:-1,1:-1]
  while True:
   changes=0
   for step in (0,1):
    b=[a[:-2,1:-1],a[:-2,2:],a[1:-1,2:],a[2:,2:],a[2:,1:-1],a[2:,:-2],a[1:-1,:-2],a[:-2,:-2]]
    count=sum(b);runs=sum((v==0).astype('u1')*w for v,w in zip(b,b[1:]+b[:1]))
    N,E,S,W=b[::2]
    cut=(N*E*W+N*S*W if step else N*E*S+E*S*W)
    remove=(x==1)&(count>=2)&(count<=6)&(runs==1)&(cut==0)
    changes+=remove.sum();x[remove]=0
   if not changes:return x.astype(bool)
 center=skeletonize(path>.53)
 dist=distance_transform_edt(~center)*(span/w)
 tracks=np.exp(-((dist-.83)/.21)**2)*np.clip((path-.48)*2,0,1)
 rough=noise(96,size=w)*.08+noise(350,size=w)*.068
 layers[:,:,3]*=1+rough
 layers[:,:,1]+=tracks*.39
 layers[:,:,2]+=np.clip(rough+.1,0,.3)*path*(1-path)*2
 layers[:,:,0]*=1+noise(30,size=w)*.12
 layers/=layers.sum(2,keepdims=True)
 data=bytearray()
 while True:
  v=np.floor(layers*255).astype('u1');v[:,:,3]=255-v[:,:,:3].sum(2)
  data+=v.tobytes()
  if len(v)==1:break
  r=len(v)//2;layers=layers.reshape(r,2,r,2,4).mean((1,3))
 a.update(m_Width=w,m_Height=w,m_MipCount=11,m_CompleteImageSize=len(data))
 a['image data']=bytes(data);return a
def bake():
 for k,n in [(18,19),(20,21),(22,23),(24,25),(11,12),(13,None),(14,15),(16,17)]:
  field(k,n);gc.collect()
 if local:(root/'baked').write_bytes(s.save())
if local and not (root/'baked').exists() or not local:bake()
if local:s=parse((root/'baked').read_bytes())
def refine(o,stone):
 a=o.read_typetree();vd=a['m_VertexData'];v=np.frombuffer(bytes(vd['m_DataSize']),'<f4').reshape(vd['m_VertexCount'],-1).copy()
 assert a['m_IndexFormat']==0 and v.shape[1] in [12,14] and len(a['m_SubMeshes'])==1
 indices=np.frombuffer(bytes(a['m_IndexBuffer']),'<u2').reshape(-1,3)
 tri=indices.astype('i')
 for _ in range(2 if stone and len(tri)<250 else 1):
  edges,inv=np.unique(np.sort(tri[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)),axis=0,return_inverse=True)
  x,y,z=tri.T;b,c,d=inv.reshape(-1,3).T+len(v)
  mid=v[edges].mean(1);p=mid[:,:3]
  X,Y,Z=p.copy().T
  if stone:
   direction=p/np.maximum(np.linalg.norm(p,axis=1,keepdims=True),.01)
   offset=.074*np.sin(X*4+Z*2.4)*np.cos(Y*6+Z)+.04*np.sin(13*Y+X*1.3)+.018
   p+=direction*offset[:,None]
  else:
   p[:,0]+=.007*np.sin(Z*13+Y*2)
   p[:,1]+=.009*np.sin(X*12+Z*5)*np.clip(Y*6,0,1)
   p[:,2]+=.005*np.sin(Y*17+X*8)
  v=np.vstack((v,mid))
  tri=np.column_stack((x,b,d,b,y,c,d,c,z,b,c,d)).reshape(-1,3)
 def unit(a):return a/np.maximum(.00001,np.linalg.norm(a,axis=1,keepdims=True))
 A,B,C=v[tri,:3].transpose(1,0,2)
 normal=unit(np.cross(B-A,C-A));normal*=np.where((normal*v[tri[:,0],3:6]).sum(1,keepdims=True)<0,-1,1)
 acc=np.zeros_like(v[:,3:6]);np.add.at(acc,tri.ravel(),np.repeat(normal,3,axis=0))
 n=unit(v[:,3:6]+unit(acc)*(.75 if stone else .23));v[:,3:6]=n
 t=v[:,6:9];t[:]=unit(t-n*(t*n).sum(1,keepdims=True))
 v[:,9]=np.where(v[:,9]<0,-1,1)
 assert len(v)<65535 and np.isfinite(v).all() and tri.max()<len(v)
 vd.update(m_DataSize=v.astype('<f4').tobytes(),m_VertexCount=len(v))
 a['m_IndexBuffer']=tri.astype('<u2').tobytes()
 sm=a['m_SubMeshes'][0];sm.update(indexCount=tri.size,vertexCount=len(v))
 for box in (sm['localAABB'],a['m_LocalAABB']):
  for axis in 'xyz':box['m_Extent'][axis]+=.21 if stone else .025
 print('mesh',o.path_id,len(indices),len(tri))
 return a
def build():
 global rng
 maps={}
 for k in [29,30,31,37,38,39]:
  o=s.objects[k];o.save_typetree(refine(o,False))
 for k in [293,267,259,358]:
  o=g.objects[k];maps[k]=append(o,refine(o,True))
 a=s.objects[10].read_typetree()
 a['m_SplatDatabase']['m_AlphamapResolution']=1024
 s.objects[10].save_typetree(a);s.objects[3].save_typetree(repaint(s.objects[3],170))
 for i in range(33,37):
  o=s.objects[i];t=o.read_typetree();t.update(m_NormalScale=1.02,m_Smoothness=.095 if i==36 else .05)
  o.save_typetree(t)
 def bind(x):
  if isinstance(x,dict):
   if 'm_FileID' in x and x['m_PathID']:
    x['m_FileID']=ext(s,g.externals[x['m_FileID']-1]) if x['m_FileID'] else next(i+1 for i,e in enumerate(s.externals)if e.path==outdoor)
   else:
    for y in x.values():bind(y)
  if isinstance(x,(list,tuple)):
   for y in x:
    if isinstance(y,(dict,tuple,list)):bind(y)
 obj=g.objects[1196];t=obj.read_typetree();bind(t)
 splat=t['m_SplatDatabase'];splat.update(m_TerrainLayers=[ptr(i)for i in range(33,37)],m_AlphaTextures=[ptr(append(g.objects[241],repaint(g.objects[241],256)))],m_AlphamapResolution=1024)
 terrain=append(obj,t);print('terrain id',terrain)
 pre=s.objects[1].read_typetree();pre['m_Assets'].extend(ptr(k)for k in s.objects if k>39);s.objects[1].save_typetree(pre)
 data=s.save();test=parse(data)
 for k in s.objects:
  if k>=11 or k==3:
   o=test.objects[k];a=o.read_typetree()
   if o.type.value==28:
    assert a['m_Width']==(1024 if k==3 or k>39 else 2048)
    assert len(a['image data'])==a['m_CompleteImageSize']
    assert o.read().image.width==a['m_Width']
 for k,srcobj in [(10,asset(main).objects[10]),(terrain,obj)]:
  assert test.objects[k].read_typetree()['m_Heightmap']==srcobj.read_typetree()['m_Heightmap']
 patch=root/'AshThrone-Orc-Remaster.zip'
 with zipfile.ZipFile(patch,'w',8,compresslevel=5) as output:
  output.writestr(base+main,data)
  for j in (6,20):
   name='level%d'%j;f=parse(decorate(j)[0]);idx=next(i+1 for i,e in enumerate(f.externals)if e.path==main)
   counts=collections.Counter();fixed=set()
   for id,o in f.objects.items():
    if o.type.value not in (33,23,154,218):continue
    a=o.read_typetree();dirty=False
    def swap(r,t):
     nonlocal dirty
     r.update(m_FileID=idx,m_PathID=t);counts[t]+=1;dirty=True
    if 'm_TerrainData' in a and resolve(name,f,a['m_TerrainData'])==(outdoor,1196):swap(a['m_TerrainData'],terrain)
    if 'm_Mesh' in a:
     n,k=resolve(name,f,a['m_Mesh'])
     if n==outdoor and k in maps:swap(a['m_Mesh'],maps[k])
    for r in a.get('m_Materials',[]):
     n,k=resolve(name,f,r)
     if n==outdoor and k==40:swap(r,32)
     if n=='sharedassets4.assets' and k in [14,17,12]:swap(r,{14:26,17:27,12:28}[k])
    if dirty:o.save_typetree(a);fixed.add(id)
   print(j,counts)
   if j==6:assert counts[terrain]==2
   b=f.save();verify=parse(b)
   for id,o in verify.objects.items():
    if id not in fixed:assert o.get_raw_data()==f.objects[id].get_raw_data()
    else:o.read_typetree()
   if len(parts[name])==1:output.writestr(base+name,b)
   else:
    for off in range(0,len(b),1048576):output.writestr(base+name+'.split'+str(off//1048576),b[off:off+1048576])
 with zipfile.ZipFile(patch)as check:
  assert check.testzip() is None
  print('verified',patch.stat().st_size,check.namelist())
if __name__=='__main__':build()
