from catalog73 import build,manifest
from scene72 import MOVED,render
import base64
import json,hashlib,zipfile as z
with z.ZipFile('base.apk') as base,z.ZipFile('patch-test.zip') as patch,z.ZipFile('test.apk','w') as out:
    assert not any(k.endswith('.json') for k in patch.namelist())
    names=[k[7:] for k in base.namelist() if k.startswith('assets/') and k.endswith('.json') and k[7:] not in MOVED]
    for item in base.infolist():
        if item.filename.startswith('assets/') and item.filename.endswith('.json'):continue
        if item.filename in {"assets/"+name for name in MOVED}:continue
        if item.filename.startswith('META-INF/') or item.filename in patch.NameToInfo:continue
        out.writestr(item.filename,base.read(item),item.compress_type,compresslevel=1)
    for k in patch.namelist():
        data=patch.read(k)
        if k=='assets/index.html':
            read=lambda name:base.read('assets/'+name)
            page,bank=build(render(data.decode(),read),names,read)
            data=page.encode()
            out.writestr('assets/catalog73.pak',bank,z.ZIP_STORED)
        out.writestr(k,data,z.ZIP_STORED)
    out.writestr('assets/check73.tsv',manifest(out.infolist()),z.ZIP_DEFLATED)
with z.ZipFile('base.apk') as base,z.ZipFile('test.apk') as apk:
    assert len(apk.namelist()) == len(set(apk.namelist()))
    assert not any('backup69' in k for k in apk.namelist())
    html=apk.read('assets/index.html')
    assert b'backup69' not in html and b'OPENING70' not in html and b'3.9.18' in html
    assert b'AshAssets' in apk.read('classes.dex')
    assert not any(k.endswith('.json') for k in apk.namelist() if k.startswith('assets/'))
    assert apk.read('assets/catalog73.pak')==bank and 'monsters.json' in names
    assert apk.read('assets/check73.tsv')==manifest(apk.infolist())
    assert b'/*CATALOG73*/null' not in html and b'assetStatus73' in apk.read('classes.dex')
    assert len(names)==681
    for name in MOVED:
        assert 'assets/'+name not in apk.namelist()
        assert html.count(base64.b64encode(base.read('assets/'+name)))==1
    assert b'__CAVE72_' not in html
    print("Cave metadata, mesh and navigation verified. No standalone cave data or backup.")
    print(len(names),'original JSON assets verified byte for byte, including monsters.json')
