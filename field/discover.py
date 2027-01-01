from datafield import *
for j,key in enumerate(scenes):
 if j<4 or j in (5,11,12,56):continue
 n='level%d'%j;g=asset(n)
 def path(o):
  a=o.read_typetree()
  while True:
   go=g.objects[a['m_GameObject']['m_PathID']].read_typetree()
   if not go['m_IsActive']:return '(0)'
   r=g.objects[go['m_Component'][0]['component']['m_PathID']].read_typetree()['m_Father']['m_PathID']
   if not r:return '(1)'
   a=g.objects[r].read_typetree()
 ts=[];ns=[]
 for o in g.objects.values():
  if o.type.name=='Terrain':
   a=o.read_typetree();ts.append((a['m_GameObject']['m_PathID'],*resolve(n,g,a['m_TerrainData']),path(o)))
  if o.type.name=='NavMeshSettings':ns.append(resolve(n,g,o.read_typetree()['m_NavMeshData']))
 if ts:print(j,ts,ns,flush=True)
 del g;gc.collect()
