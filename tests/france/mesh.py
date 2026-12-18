"""Check each hand separately on the installed French infantry meshes."""
from pathlib import Path
from collections import Counter
import json,struct
root=Path('installed/assets/wc2-static/imported')
manifest=json.loads((root/'batch_manifest.json').read_bytes())
model=manifest['models'][manifest['mapping']['infantry']['fr']]
for level,info in enumerate([model,*model['lods'][1:]]):
    buf=(root/info['bin']).read_bytes()
    offset=16
    for part in range(2):
        size,width,n,k=struct.unpack_from('<HHII',buf,offset)
        offset=(offset+12+size+3)&~3
        positions=list(struct.iter_unpack('<3f',buf[offset:offset+n*12]))
        weights=list(struct.iter_unpack('<4f',buf[offset+n*32:offset+n*48]))
        offset+=n*48
        assert width==2
        faces=list(struct.iter_unpack('<3H',buf[offset:offset+k*width]))
        offset+=k*width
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
