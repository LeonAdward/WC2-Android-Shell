from datafield import *
queue=collections.defaultdict(set);done=set();found={};layers={};mats={}
def add(n,g,r,tag):
 if r['m_PathID']:
  fn,k=resolve(n,g,r)
  if fn in parts:queue[fn].add((k,tag))
for j,(tid,n,k) in locations.items():
 queue[n].add((k,'terrain'))
 name='level'+str(j);g=asset(name)
 for o in g.objects.values():
  if o.type.name=='MeshRenderer':
   for r in o.read_typetree()['m_Materials']:add(name,g,r,'prop')
 del g;gc.collect()
while queue:
 n=max(queue,key=lambda x:len(queue[x]))
 req=queue.pop(n)-done
 if not req:continue
 g=asset(n)
 while req:
  k,tag=req.pop()
  if (n,k,tag) in done:continue
  done.add((n,k,tag))
  if k not in g.objects:continue
  o=g.objects[k];ty=o.type.name
  if ty=='TerrainData':
   a=o.read_typetree()
   layers[str((n,k))]=[resolve(n,g,r) for r in a['m_SplatDatabase']['m_TerrainLayers']]
   for r in a['m_SplatDatabase']['m_TerrainLayers']:add(n,g,r,'layer')
   for d in a['m_DetailDatabase']['m_DetailPrototypes']:add(n,g,d['prototypeTexture'],'grass')
  elif ty=='TerrainLayer':
   a=o.read_typetree()
   for t in ('m_DiffuseTexture','m_NormalMapTexture','m_MaskMapTexture'):add(n,g,a[t],t)
  elif ty=='Material':
   a=o.read_typetree();mats[str((n,k))]=a['m_Name']
   for key,v in a['m_SavedProperties']['m_TexEnvs']:add(n,g,v['m_Texture'],key)
  elif ty=='Texture2D':
   a=o.read_typetree()
   found.setdefault((n,k),(a['m_Name'],a['m_Width'],a['m_Height'],a['m_TextureFormat'],a['m_StreamData']['size'],[]))[-1].append(tag)
  if n in queue:req.update(queue.pop(n))
 del g;gc.collect()
json.dump([[*k,*v]for k,v in found.items()],open('catalog.json','w'))
json.dump([layers,mats],open('layers.json','w'))
print(len(found),len(mats))
