import hashlib,zipfile,json
bundle=zipfile.ZipFile('wide.bin')
index=json.loads(bundle.read('hash.json'))
def sha256(data):return hashlib.sha256(data).hexdigest()
def expand(n,data):
 if n not in index:return data
 before,after=index[n]
 assert sha256(data)==before,n
 delta=bundle.read(n)
 assert len(data)==len(delta)
 result=(int.from_bytes(data,'little')^int.from_bytes(delta,'little')).to_bytes(len(data),'little')
 assert sha256(result)==after,n
 return result
