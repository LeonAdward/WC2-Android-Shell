"""Inspect the French continuous sleeves, sleeve UVs and both hands."""
from pathlib import Path
from collections import Counter
import json,struct
root=Path('installed/assets/wc2-static/imported')
manifest=json.loads((root/'batch_manifest.json').read_bytes())
model=manifest['models'][manifest['mapping']['infantry']['fr']]
def check_sleeves(level, positions, weights, uv, faces):
    # Weld only texture seams with identical bind position and identical skin.
    for bone in (6,10):
        def sleeve(i):
            a,b,c,d=weights[i]
            return c==0 and d==320 and (int(a//2),int(b//2)) in {
                (bone,bone-1),(bone,bone+1),(bone+1,bone+2)}
        edges=Counter()
        graph={}
        bands=Counter()
        for face in faces:
            if not all(sleeve(i) for i in face):
                continue
            (a,b),(c,d),(e,f)=[uv[i] for i in face]
            twice_area=abs((c-a)*(f-b)-(e-a)*(d-b))*2048*1024
            assert twice_area>0.002, (level,bone,'collapsed UV',face)
            bands[int(weights[face[0]][1]//2)]+=1
            loop=[(positions[i],weights[i]) for i in face]
            for i,j in zip(loop,loop[1:]+loop[:1]):
                assert i!=j
                edges[i,j]+=1
                graph.setdefault(i,set()).add(j)
        assert min(bands[x] for x in [bone-1,bone+1,bone+2])>=10
        assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()),(level,bone,'open edge or winding')
        seen=set()
        stack=[next(iter(graph))]
        while stack:
            i=stack.pop()
            if i not in seen:
                seen.add(i)
                stack.extend(graph[i]-seen)
        assert len(seen)==len(graph), (level,bone,'separate sleeve shells')
        assert len(graph)-len(edges)//2+sum(bands.values())==2
        print('LOD',level,'arm',bone,'one closed sleeve, faces',sum(bands.values()))

for level,info in enumerate([model,*model['lods'][1:]]):
    buf=(root/info['bin']).read_bytes()
    # Budgets are for the previous uniform, including its hand submesh.
    max_vertices,max_faces,max_bytes=[
        (15297,23238,873740),(6281,10145,362412),
        (3023,4378,171428),(1492,2076,84128)][level]
    assert len(buf)<=max_bytes
    nv=nt=0
    offset=16
    for part in range(2):
        size,width,n,k=struct.unpack_from('<HHII',buf,offset)
        offset=(offset+12+size+3)&~3
        positions=list(struct.iter_unpack('<3f',buf[offset:offset+n*12]))
        uv=list(struct.iter_unpack('<2f',buf[offset+n*24:offset+n*32]))
        weights=list(struct.iter_unpack('<4f',buf[offset+n*32:offset+n*48]))
        offset+=n*48
        assert width==2
        faces=list(struct.iter_unpack('<3H',buf[offset:offset+k*width]))
        offset+=k*width
        nv+=n
        nt+=len(faces)
        if part==0:
            check_sleeves(level,positions,weights,uv,faces)
    assert offset==len(buf)
    assert nv<=max_vertices and nt<=max_faces
    print("French LOD",level,nv,"vertices",nt,"faces",len(buf),"bytes")
    counts=Counter()
    edges=Counter()
    for face in faces:
        bones={int(weights[j][0]//2) for j in face}
        assert len(bones)==1
        counts[bones.pop()]+=1
        for i,j in zip(face,face[1:]+face[:1]):
            edges[tuple(sorted((positions[i],positions[j])))]+=1
    assert set(counts)=={8,12} and min(counts.values())>=120, (level,counts)
    assert all(n==2 for n in edges.values()),level
    print('French LOD',level,'triangles by hand',dict(counts))
