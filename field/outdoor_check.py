import base64,json
import zipfile,sys,copy,struct,hashlib
zipfile.ZIP64_LIMIT=0xffffffff
with zipfile.ZipFile('base.apk') as z,zipfile.ZipFile('restored.zip') as patch,zipfile.ZipFile('field/AshThrone-Orc-Remaster.zip') as biome,zipfile.ZipFile('test.apk','w') as out:
 for n in dict.fromkeys(z.namelist()+patch.namelist()+biome.namelist()):
  if n=='stamp-cert-sha256' or n.startswith('META-INF/') and n.upper().endswith(('.RSA','.DSA','.EC','.SF','MANIFEST.MF')):continue
  source=biome if n in biome.NameToInfo else patch if n in patch.NameToInfo else z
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
   scene=b'Orc Plains' if sys.argv[1]=='Orc' else b'I4'
   assert scene in [b'I4',b'Orc Plains']
   struct.pack_into('<I',data,pos,len(scene))
   data[strings+off:strings+off+len(scene)]=scene
   print('temporary emulator-only location',scene)
  if n=='lib/arm64-v8a/libil2cpp.so':
   camera=json.load(open('emulator-camera.json'))
   data=bytearray(data)
   for offset,x in camera['changes']:
    buf=base64.b64decode(x);data[offset:offset+len(buf)]=buf
   data=data[:camera['size']]
   assert hashlib.sha256(data).hexdigest()==camera['after']
   old=struct.pack('<18f',*([39,1,-24]*4+[34,1,-16]*2))
   assert data.count(old)==1
   sights={'I4':[32,11,22,32,11,22,24,11,7,59,11,31,47,11,23,70,1,-32],
           'Orc':[22,8,-50,22,8,-50,88,8,7,-57,8,108,32,2,104,56,2,99]}
   data=data.replace(old,struct.pack('<18f',*sights[sys.argv[1]]))
  out.writestr(item,data,compresslevel=3)
 print(len(out.namelist()),out.fp.tell(),flush=True)
