from outdoor import mapscale
import hashlib,zipfile,json
bundle=zipfile.ZipFile('wide.bin')
index=json.loads(bundle.read('hash.json'))
def sha256(data):return hashlib.sha256(data).hexdigest()
def expand(n,data):
 if n=='lib/arm64-v8a/libil2cpp.so':
  data=bytearray(data);mapscale(data);return bytes(data)
 if n not in index:return data
 before,after=index[n]
 assert sha256(data)==before,n
 delta=bundle.read(n)
 if n=='assets/bin/Data/level20':
  assert sha256(delta)==after
  return delta
 assert len(data)==len(delta)
 result=(int.from_bytes(data,'little')^int.from_bytes(delta,'little')).to_bytes(len(data),'little')
 assert sha256(result)==after,n
 return result
