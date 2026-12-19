"""Inspect the French upper sleeves, forearm UVs and both hands."""
from pathlib import Path
from collections import Counter
import json,struct
root=Path('installed/assets/wc2-static/imported')
manifest=json.loads((root/'batch_manifest.json').read_bytes())
model=manifest['models'][manifest['mapping']['infantry']['fr']]
def check_sleeves(level, positions, weights, uv, faces):
    for bone in (6, 10):
        def upper(i):
            a,b,c,d=weights[i]
            return int(a//2)==bone and int(b//2)==bone-1 and c==0 and d==320
        def lower(i):
            a,b,c,d=weights[i]
            return int(a//2)==bone+1 and int(b//2)==bone+2
        edges=Counter()
        uv_faces=0
        for face in faces:
            if all(upper(i) for i in face):
                for i,j in zip(face, face[1:]+face[:1]):
                    edges[tuple(sorted((positions[i], positions[j])))]+=1
            if all(lower(i) for i in face):
                (a,b),(c,d),(e,f)=[uv[i] for i in face]
                twice_area=abs((c-a)*(f-b)-(e-a)*(d-b))*2048*1024
                assert twice_area>0.002, (level,bone,'collapsed sleeve UV',face)
                uv_faces+=1
        assert len(edges)>100 and all(value==2 for value in edges.values()), (level,bone,'open sleeve')
        assert uv_faces>=80, (level,bone,'missing forearm')
        print('LOD',level,'arm',bone,'closed upper sleeve and',uv_faces,'valid forearm UV faces')

for level,info in enumerate([model,*model['lods'][1:]]):
    buf=(root/info['bin']).read_bytes()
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
        if part==0:
            check_sleeves(level,positions,weights,uv,faces)
    assert offset==len(buf)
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
