import zipfile,sys,copy
zipfile.ZIP64_LIMIT=0xffffffff
with zipfile.ZipFile('base.apk') as z,zipfile.ZipFile('AshThrone-R3-Field2K.zip') as patch,zipfile.ZipFile('test.apk','w') as out:
 for n in dict.fromkeys(z.namelist()+patch.namelist()):
  if n=='stamp-cert-sha256' or n.startswith('META-INF/') and n.upper().endswith(('.RSA','.DSA','.EC','.SF','MANIFEST.MF')):continue
  source=patch if n in patch.NameToInfo else z
  item=copy.copy((z if n in z.NameToInfo else patch).getinfo(n))
  if n.startswith('assets/bin/Data/'):item.compress_type=zipfile.ZIP_DEFLATED
  item.extra=b''
  out.writestr(item,source.read(n),compresslevel=3)
 print(len(out.namelist()),out.fp.tell(),flush=True)
