import json,hashlib,zipfile as z
with z.ZipFile('base.apk') as base,z.ZipFile('patch-test.zip') as patch,z.ZipFile('test.apk','w') as out:
    assert not any(k.endswith('.json') for k in patch.namelist())
    for item in base.infolist():
        if item.filename.startswith('META-INF/') or item.filename in patch.NameToInfo:continue
        out.writestr(item.filename,base.read(item),item.compress_type,compresslevel=1)
    for k in patch.namelist():out.writestr(k,patch.read(k),z.ZIP_STORED)
with z.ZipFile('base.apk') as base,z.ZipFile('test.apk') as apk:
    assert len(apk.namelist()) == len(set(apk.namelist()))
    assert not any('backup69' in k for k in apk.namelist())
    html=apk.read('assets/index.html')
    assert b'backup69' not in html and b'OPENING70' not in html and b'3.9.16' in html
    assert b'AshAssets' in apk.read('classes.dex')
    names=sorted(k for k in apk.namelist() if k.startswith('assets/') and k.endswith('.json'))
    assert len(names)==682
    for k in names:
        data=apk.read(k)
        assert data==base.read(k)
        json.loads(data)
    print(len(names),'original JSON assets verified byte for byte')
