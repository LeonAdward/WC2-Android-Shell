"""Non-playable geometry captures for CI. Recreate from a local WC2 Babylon 7 GUI APK with numpy."""
import sys,json,hashlib,zipfile,struct
from pathlib import Path
import numpy as np

def capture(blob):
    magic,version,count,_=struct.unpack_from('<4sIII',blob)
    assert magic==b'WS2B' and version in (1,2)
    offset=16
    triangles=[]
    for part in range(count):
        name,width,n,k=struct.unpack_from('<HHII',blob,offset)
        offset=(offset+12+name+3)&~3
        points=np.frombuffer(blob,'<f4',3*n,offset).reshape(-1,3)
        offset+=n*(48 if version==2 else 32)
        faces=np.frombuffer(blob,'<u%d'%width,k,offset)
        offset+=k*width
        triangles.append(points[faces])
    assert offset==len(blob)
    # Preserve every original triangle and float position. Omit textures,
    # UVs, normal maps, rigging and game materials. Weld coincident positions.
    coords=np.vstack(triangles)
    p,index=np.unique(coords,axis=0,return_inverse=True)
    assert np.array_equal(p[index.ravel()],coords)
    return struct.pack('<II',len(p),len(coords))+p.astype('<f4').tobytes()+index.astype('<u2' if len(p)<65536 else '<u4').tobytes()

if __name__=='__main__':
    base='assets/wc2-static/imported/'
    with zipfile.ZipFile(sys.argv[1]) as apk,zipfile.ZipFile('geometry.zip','w',zipfile.ZIP_DEFLATED,compresslevel=7) as out:
        data=json.loads(apk.read(base+'batch_manifest.json'))
        info={}
        for kind,variants in data['mapping'].items():
            if kind=='infantry':continue
            for country,file in variants.items():
                model=data['models'][file]
                levels=[model]+model.get('lods',[])[1:]
                level=len(levels)-1
                raw=apk.read(base+levels[level]['bin'])
                tri=capture(raw)
                info[file]=dict(country=country,kind=kind,level=level,src=levels[level]['bin'],sha256=hashlib.sha256(raw).hexdigest(),capture=hashlib.sha256(tri).hexdigest())
                out.writestr(file+'.tri',tri)
                if level and kind in ('panzer','tank','heavytank','artillery'):
                    raw0=apk.read(base+model['bin'])
                    near=capture(raw0)
                    out.writestr(file+'.near.tri',near)
                    info[file]['nearHash']=hashlib.sha256(near).hexdigest()
                    info[file]['nearSource']=hashlib.sha256(raw0).hexdigest()
        Path('geometry.json').write_text(json.dumps(info,indent=2)+'\n')
