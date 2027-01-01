from wide_apply import index,expand
import zipfile,base64,json,hashlib,sys,os,copy
# Android accepts classic ZIP offsets up to 4 GiB. Avoid early ZIP64 at 2 GiB.
zipfile.ZIP64_LIMIT=0xffffffff
changes=json.load(open('variant.json'))
def sha(data):return hashlib.sha256(data).hexdigest()
def signing(p):
 return p=='stamp-cert-sha256' or p.startswith('META-INF/') and p.upper().endswith(('.RSA','.DSA','.EC','.SF','MANIFEST.MF'))
def entries(z):
 return {i.filename:(i.file_size,i.CRC) for i in z.infolist() if i.filename not in changes and i.filename not in index and not signing(i.filename)}
with zipfile.ZipFile('base.apk') as base:
 if len(sys.argv)==1:
  with zipfile.ZipFile('variant.apk','w') as out:
   for src in base.infolist():
    name=src.filename
    if signing(name):continue
    data=base.read(src)
    if name in changes:
     desc=changes[name]
     assert sha(data)==desc['before']
     buf=bytearray(data)
     for pos,b64 in desc['changes']:
      part=base64.b64decode(b64)
      buf[pos:pos+len(part)]=part
     buf=buf[:desc.get('size')]
     assert sha(buf)==desc['after']
     data=bytes(buf)
    data=expand(name,data)
    item=copy.copy(src)
    # Deflate only Unity's hash-named data. Keep streamable media and system entries intact.
    if name.startswith('assets/bin/Data/level') or name.startswith('assets/bin/Data/') and len(name)==48 and all(c in '0123456789abcdef' for c in name[16:]):
     item.compress_type=zipfile.ZIP_DEFLATED
    item.extra=b''
    out.writestr(item,data,compresslevel=4)
 else:
  with zipfile.ZipFile(sys.argv[1]) as result:
   assert result.testzip() is None
   assert len(result.namelist())==len(set(result.namelist()))
   assert entries(base)==entries(result), list(entries(base).items() ^ entries(result).items())[:10]
   for name,d in changes.items():
    if name=='lib/arm64-v8a/libil2cpp.so':
     buf=bytearray(base.read(name))
     for pos,b64 in d['changes']:
      part=base64.b64decode(b64);buf[pos:pos+len(part)]=part
     assert expand(name,buf[:d['size']])==result.read(name)
    else:assert name in index or sha(result.read(name))==d['after']
   for name,(_,expected) in index.items():assert sha(result.read(name))==expected
   print('Unchanged entries:',len(entries(result)), 'modified:',list(changes))
