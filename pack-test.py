from backup69 import write_backup
from zipfile import *
with ZipFile('base.apk') as base,ZipFile('patch-test.zip') as patch,ZipFile('test.apk','w') as out:
 for item in base.infolist():
  if (item.filename.startswith('assets/') and item.filename.endswith('.json')) or item.filename.startswith('META-INF/') or item.filename in patch.namelist():continue
  out.writestr(item.filename,base.read(item),item.compress_type,compresslevel=1)
 for k in patch.namelist():out.writestr(k,patch.read(k),ZIP_STORED)
 assert write_backup(base,out)=='652621e584f05dbd97e911346563638925e891319251a54e0f9dfe99a6294b3c'
