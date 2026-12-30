from zipfile import *
with ZipFile('base.apk') as base,ZipFile('patch-test.zip') as patch,ZipFile('test.apk','w') as out:
 for item in base.infolist():
  if item.filename.startswith('META-INF/') or item.filename in patch.namelist():continue
  out.writestr(item.filename,base.read(item),item.compress_type,compresslevel=1)
 for k in patch.namelist():out.writestr(k,patch.read(k),ZIP_STORED)
