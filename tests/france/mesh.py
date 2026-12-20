"""Inspect the continuous sleeves, sleeve UVs and both hands."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,math,struct,sys
root=Path('installed/assets/wc2-static/imported')
manifest=json.loads((root/'batch_manifest.json').read_bytes())
country=sys.argv[1] if len(sys.argv)>1 else 'fr'
model=manifest['models'][manifest['mapping']['infantry'][country]]
row,texture_area,parts,budgets={
    'am':(64,2048*1024,2,[(8465,13524,487520),(3969,5588,224094),(2193,2702,121532),(1045,1007,56256)]),
    'ja':(384,512*512,3,[(4247,5993,239888),(2936,3601,162610),(2040,2232,111388),(1148,1031,61364)]),
    'cn':(448,2048*1024,1,[(11390,13748,629244),(5401,5502,292296),(3221,2743,171102),(1614,1460,86268)]),
    '*':(0,2048*1024,2,[(10865,14087,606096),(5413,5499,292874),(3222,2642,170564),(1421,1291,76008)]),
    'ru':(192,2048*1024,2,[(10244,14120,576488),(5191,5798,284010),(3069,2810,164228),(1276,1233,68700)]),
    'gb':(256,2048*1024,2,[(8609,13839,496320),(3876,5479,218978),(2074,2661,115572),(1090,1385,60684)]),
    'fr':(320,2048*1024,2,[(15297,23238,873740),(6281,10145,362412),
                           (3023,4378,171428),(1492,2076,84128)]),
    'de':(128,512*512,4,[(6024,8494,340212),(4367,5630,243490),
                         (2484,2820,136244),(1349,1283,72544)])
}[country]
# Finger topology varies by distance. Pin the complete refitted hand sections.
german_hands=[
    '500f11301520471559b62ad88de8ead887d1637b726451fbdc4741f1916523df',
    'aea01f491f7cd1b4876c21c111935ab7e296867ee73dd4c49f54edec859452e0',
    'e3063d82830787e3979e0a7a8642e77147d8e7a3409a726bf74683eb3bbd3c95',
    'e1ab97fd9c3654015835b8a43c00203070eab0a1c5786f7e9d8e15374bda87c7',
]
if country in ('de','gb','*','ru','am','cn','ja'):
    data=Path('installed/assets/Code/infantry_data.js').read_text()
    rigs=json.loads(data.split('=',1)[1].strip().rstrip(';'))
    wrists=rigs[manifest['mapping']['infantry'][country]]['hands']
    if country=='*': wrists=[(-z,y,x) for x,y,z in wrists]

def check_sleeves(level, positions, weights, uv, faces):
    # Weld only texture seams with identical bind position and identical skin.
    for bone in (6,10):
        def sleeve(i):
            a,b,c,d=weights[i]
            return c==0 and d==row and (int(a//2),int(b//2)) in {
                (bone,bone-1),(bone,bone+1),(bone+1,bone+2)}
        edges=Counter()
        graph={}
        bands=Counter()
        for face in faces:
            if not all(sleeve(i) for i in face):
                if country in ("de","ru","*","am","cn","ja"):
                    assert not any(sleeve(i) for i in face), (country,level,"mixed sleeve shader",face)
                continue
            (a,b),(c,d),(e,f)=[uv[i] for i in face]
            twice_area=abs((c-a)*(f-b)-(e-a)*(d-b))*texture_area
            assert twice_area>0.002, (level,bone,'collapsed UV',face)
            bands[int(weights[face[0]][1]//2)]+=1
            loop=[(positions[i],weights[i]) for i in face]
            for i,j in zip(loop,loop[1:]+loop[:1]):
                assert i!=j
                edges[i,j]+=1
                graph.setdefault(i,set()).add(j)
        assert min(bands[x] for x in [bone-1,bone+1,bone+2])>=10
        assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items()),(level,bone,'open edge or winding')
        if country in ('de','gb','*','ru','am','cn','ja'):
            # Cuff vertices have at least 99% hand influence. Weld the UV seam.
            cuff={p for p,(a,b,c,d) in graph if int(b//2)==bone+2 and b%2>=.99}
            assert len(cuff)>=5, (level,bone,'missing cuff')
            center=[sum(axis)/len(cuff) for axis in zip(*cuff)]
            gap=math.dist(center,wrists[(bone-6)//4])
            assert gap<.008, (level,bone,'cuff to wrist center',gap)
            print('LOD',level,'arm',bone,'cuff to wrist center',round(gap,5))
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

def check_equipment(level,weights,uv,faces):
    # The third influence is a zero-weight material marker on new field gear.
    marked=[b<6 and c==46 and d==128 for a,b,c,d in weights]
    count=0
    for face in faces:
        if not any(marked[i] for i in face):
            continue
        assert all(marked[i] for i in face)
        a,b,c=[uv[i] for i in face]
        area=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*texture_area
        assert area>.002,(level,face,'equipment UV')
        count+=1
    assert count==[592,544,390,56][level]
    print('German kit faces',count)

for level,info in enumerate([model,*model['lods'][1:]]):
    buf=(root/info['bin']).read_bytes()
    # Budgets are for the previous uniform, including its hand submesh.
    max_vertices,max_faces,max_bytes=budgets[level]
    assert len(buf)<=max_bytes
    nv=nt=0
    offset=16
    assert info["parts"]==parts
    for part in range(parts):
        if country=="de" and part==3:
            assert sha256(buf[offset:]).hexdigest()==german_hands[level]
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
            if country=="de":
                check_equipment(level,weights,uv,faces)
    assert offset==len(buf)
    assert nv<=max_vertices and nt<=max_faces
    print(country,"LOD",level,nv,"vertices",nt,"faces",len(buf),"bytes")
    hand_ids={8:set(),12:set()}
    counts=Counter()
    edges=Counter()
    for face in faces:
        if country=='cn':
            # Both hands are embedded in the uniform. The rigid support
            # hand stores its only nonzero influence in the third slot.
            bones={int(v//2) for j in face for v in weights[j] if v%2>.999}
            if not bones.intersection((8,12)) or any(weights[j][2]==0 and weights[j][3]==row for j in face):
                continue
        else:
            bones={int(weights[j][0]//2) for j in face}
        assert len(bones)==1
        bone=bones.pop()
        counts[bone]+=1
        hand_ids[bone].update(face)
        for i,j in zip(face,face[1:]+face[:1]):
            edges[tuple(sorted((positions[i],positions[j])))]+=1
    assert set(counts)=={8,12} and min(counts.values())>=(120 if country=="fr" else [300,100,24,12][level]), (level,counts)
    if country in ('am','cn','ja','gb','de','*','ru'):
        # L0 and L1 are continuous hands. Distant silhouettes retain a wrist ring.
        assert all(n==2 for n in edges.values()),(country,level,'unsealed hand')
        for side,bone in enumerate((8,12)):
            ids=sorted(hand_ids[bone])
            near=420 if country in ('gb','de','*','ru') else 552
            assert counts[bone]==[near,118,28,14][level],(country,level,counts)
            if level<2:
                # A solid-angle test checks the actual 3D wrist inside the closed hand.
                local=[face for face in faces if face[0] in hand_ids[bone]]
                assert len(ids)*2-len(local)==4
                oriented=Counter((i,j) for face in local for i,j in zip(face,face[1:]+face[:1]))
                assert all(oriented[b,a]==n==1 for (a,b),n in oriented.items())
                def dot(a,b):
                    return sum(x*y for x,y in zip(a,b))
                def radial(k):
                    p=positions[k]
                    r=math.dist(p,wrists[side])
                    assert r>.007
                    return [(a-b)/r for a,b in zip(p,wrists[side])]
                angle=0
                for face in local:
                    a,b,c=map(radial,face)
                    triple=sum(a[i]*(b[(i+1)%3]*c[(i+2)%3]-b[(i+2)%3]*c[(i+1)%3]) for i in range(3))
                    angle+=2*math.atan2(triple,1+dot(a,b)+dot(b,c)+dot(c,a))
                assert abs(angle-4*math.pi)<1e-6,(country,side,level,angle)
            else:
                cuff=ids[:[4,3][level-2]]
                center=[sum(positions[k][j] for k in cuff)/len(cuff) for j in range(3)]
                assert math.dist(center,wrists[side])<1e-6
            for k in ids:
                assert all(.0<x<1. for x in uv[k])
                assert math.dist(positions[k],wrists[side])<.14
    if country=="fr":
        assert all(n==2 for n in edges.values()),level
    print(country,'LOD',level,'triangles by hand',dict(counts))
