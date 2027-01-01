from pathlib import Path
import zipfile,os,re,collections,ast,struct,gc,math,random,json,hashlib,base64,copy,sys
import UnityPy,numpy as np
local=Path('/dev/shm/plmod/orig.apk').exists()
z=zipfile.ZipFile('/dev/shm/plmod/orig.apk' if local else '../base.apk')
overlay=zipfile.ZipFile('/dev/shm/hud/restored.zip' if local else '../restored.zip')
base='assets/bin/Data/'
def read(n):return (overlay if n in overlay.namelist() else z).read(n)
parts=collections.defaultdict(list)
for x in z.namelist():
 if x.startswith(base):parts[re.sub(r'\.split\d+$','',x[len(base):])].append(x)
for a in parts.values():a.sort(key=lambda n:int(n.split('split')[-1]) if 'split' in n else 0)
def raw(n):return b''.join(map(read,parts[n]))
def parse(b):return next(iter(UnityPy.load(b).files.values()))
def asset(n):return parse(raw(n))
def resolve(n,g,r):
 i=r['m_FileID'];return (g.externals[i-1].path if i else n,r['m_PathID'])
scenes=[Path(o).stem for o in next(x for x in asset('globalgamemanagers').objects.values() if x.type.name=='BuildSettings').read_typetree()['scenes']]
locations={}
for line in (open('wi') if Path('wi').exists() else []):
 j=int(line.split()[0])
 if j in (11,12):continue
 ts,_=ast.literal_eval('('+line.split(' ',1)[1].replace('] [','], [')+')')
 locations[j]=next(x[:3] for x in ts if '(0)' not in x[-1] or j==23)
if __name__=='__main__':
 print(len(locations),list(enumerate(scenes[13:],13)))
 print(collections.Counter(i.compress_type for i in z.infolist()))
