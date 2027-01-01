import zipfile,sys,copy,struct,hashlib
zipfile.ZIP64_LIMIT=0xffffffff
with zipfile.ZipFile('base.apk') as z,zipfile.ZipFile('AshThrone-R3-Field2K.zip') as patch,zipfile.ZipFile('test.apk','w') as out:
 for n in dict.fromkeys(z.namelist()+patch.namelist()):
  if n=='stamp-cert-sha256' or n.startswith('META-INF/') and n.upper().endswith(('.RSA','.DSA','.EC','.SF','MANIFEST.MF')):continue
  source=patch if n in patch.NameToInfo else z
  item=copy.copy((z if n in z.NameToInfo else patch).getinfo(n))
  if n.startswith('assets/bin/Data/'):item.compress_type=zipfile.ZIP_DEFLATED
  item.extra=b''
  data=source.read(n)
  if n=='assets/bin/Data/Managed/Metadata/global-metadata.dat':
   data=bytearray(data)
   start,_,strings=struct.unpack_from('<III',data,8)
   pos=start+12641*8
   size,off=struct.unpack_from('<II',data,pos)
   assert data[strings+off:strings+off+size]==b'Orc prison'
   scene=sys.argv[1].encode()
   assert scene in [b'I4',b'G6']
   struct.pack_into('<I',data,pos,2)
   data[strings+off:strings+off+2]=scene
   print('temporary emulator-only location',scene)
  out.writestr(item,data,compresslevel=3)
 print(len(out.namelist()),out.fp.tell(),flush=True)
