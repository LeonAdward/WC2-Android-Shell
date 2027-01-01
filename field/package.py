from surface import *
from dress import decorate
zipfile.ZIP64_LIMIT=0xffffffff
dest='../AshThrone-R3-Field2K.zip'
def texture(g,row,buf):
 n,k,label,*_=row;w,h,dim,color,sharp=config(row)
 block={8:57,10:58,12:59}[dim]
 target=g.objects[k];a=target.read_typetree()
 assert label==a['m_Name'] and a['m_StreamData']['size']==0
 assert max(w,h)==2048
 size=sum(((max(w>>i,1)+dim-1)//dim)*((max(h>>i,1)+dim-1)//dim)*16 for i in range(12))
 assert len(buf)==size,(n,k,len(buf),size)
 a.update(m_Width=w,m_Height=h,m_CompleteImageSize=len(buf),m_TextureFormat=block,m_MipCount=12,m_StreamingMipmaps=False)
 a['image data']=buf;a['m_TextureSettings'].update(m_FilterMode=2,m_Aniso=4)
 target.save_typetree(a)
def replace(n,tasks):
 g=asset(n)
 for shard,row in tasks:
  fn=Path('tiles'+str(shard))/fname(n,row[1])
  texture(g,row,fn.read_bytes() if not local else render(g.objects[row[1]],row))
 b=g.save();test=parse(b);changed={row[1] for _,row in tasks}
 assert len(g.objects)==len(test.objects)
 for k,obj in test.objects.items():
  assert obj.get_raw_data()==(g.objects[k].data or g.objects[k].get_raw_data())
  if k in changed:
   a=obj.read_typetree()
   assert max(a['m_Width'],a['m_Height'])>=2048 and a['m_MipCount']==12
   assert a['m_CompleteImageSize']==len(a['image data'])
 return b
def build():
 todo=collections.defaultdict(list);counts=collections.Counter()
 for i,row in enumerate(plan()):todo[row[0]].append((i%4,row))
 assert len(locations)==54 and len(plan())==1997
 assert not set(todo).intersection('level%d'%j for j in locations)
 with zipfile.ZipFile(dest,'w',8,compresslevel=4) as out:
  def put(n,b):
   p=parts[n]
   if p[0].endswith('.split0'):
    size=1048576;assert len(b)>(len(p)-1)*size,(n,len(b),len(p))
    for i in range(0,len(b),size):out.writestr(base+n+'.split'+str(i//size),b[i:i+size])
   else:
    assert len(p)==1;out.writestr(p[0],b)
   assert all(path in out.NameToInfo for path in p)
  for j in locations:
   b,stats=decorate(j);counts+=stats;put('level%d'%j,b);del b;gc.collect()
  print('Decorations',sum(counts.values()),dict(counts),flush=True)
  for i,(n,tasks) in enumerate(sorted(todo.items())):
   b=replace(n,tasks);put(n,b);del b;gc.collect()
   if i%25==0:print('Texture files',i,len(todo),out.fp.tell(),flush=True)
  for path in overlay.namelist():
   if path not in out.NameToInfo:out.writestr(path,overlay.read(path))
 with zipfile.ZipFile(dest) as result:
  assert result.testzip() is None and len(set(result.namelist()))==len(result.namelist())
  print('ZIP',len(result.namelist()),os.stat(dest).st_size,'extra',len(set(result.namelist())-set(z.namelist())))
if __name__=='__main__':build()
