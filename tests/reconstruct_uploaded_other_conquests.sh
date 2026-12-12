#!/usr/bin/env bash
set -euo pipefail
# Recover the six exact uploaded non-Conquest-4 scenario entries.
python3 tests/reconstruct_1939_baseline.py
python3 - <<'PY'
'
import xml.etree.ElementTree as E
p='assets/wc2/expanded/conquest_1.xml'
t=E.parse(p)
root=t.getroot()
econ={'de':('3.5','750','400'),'ru':('1.35','400','180'),'gb':('1.9','445','215'),'fr':('1.7','325','165'),'it':('3','340','190'),'pl':('1.35','245','115'),'es':('2.5','150','90'),'ro':('2.5','220','140'),'bg':('2.3','130','75'),'hu':('2.5','175','110'),'fl':('2.5','210','125')}
for c in root[0]:
    c.attrib.pop('aiEntryRound',None)
    if c.get('id') in econ:
        c.attrib.update(zip(('taxfactor','money','industry'),econ[c.get('id')]))
reinf={'1402':'infantry','1585':'infantry','1696':'infantry','1925':'infantry','2184':'infantry','2331':'infantry','2860':'tank','2872':'tank','2908':'infantry','3008':'infantry','3035':'infantry','3061':'infantry','3130':'infantry','3131':'artillery','3170':'tank','3306':'infantry','3310':'infantry tank','3367':'infantry tank','3368':'artillery','3391':'artillery','3404':'infantry','3443':'infantry','3447':'infantry','3460':'infantry tank','3500':'infantry','3512':'infantry','3540':'infantry','3585':'infantry','3611':'infantry tank','3712':'infantry','3807':'infantry','3817':'artillery','3829':'tank','3833':'artillery','3857':'infantry','3862':'infantry','3890':'tank','3934':'infantry','4193':'infantry','4238':'infantry','4282':'artillery','4511':'infantry','4602':'infantry','4740':'infantry','3284':'tank'}
added=0
for a in root[1]:
    for u in reinf.get(a.get('id'),'').split():
        E.SubElement(a,'army',{'type':u,'level':'1','cards':'0'})
        added+=1
assert added==49,added
import hashlib,json
def canonical(e): return [e.tag,sorted(e.attrib.items()),(e.text or '').strip(),[canonical(c) for c in e]]
h=hashlib.sha256(json.dumps(canonical(root),ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
assert h=='976057d75a2469b140881d7cd6671c91b10c9993e8602b694f34a78df6809b71',h
data=E.tostring(root,encoding='utf-8').replace(b' />',b'/>')
assert hashlib.sha256(data).hexdigest()=='e1bb12e8fa91f1dd526fb6e4fc5b39e7d382c4c902bab6891a844a8ded40b924'
from pathlib import Path
Path(p).write_bytes(data)
PY
printf '%s' 'H4sIAAAAAAAC/+2YgW4CMAhE+35k/7u/XqYutvQO6hY3l0BijAoVjjuKvr+Ntra2trbfMxqC/wsh3di21xMCK/duLwmO7JE4Dq+ffx54eXxHByEbqItC+c1vfp158SXNCJnN9RkZZyLuSZjqsMWRAsd8BkfAspx8DWLpGXsout1ociTAIJMiwMOwbrF0KlphIFshlszDFhLLhJNUFEzE3rCSnpXaBUeSinw8Gz9BayeQGKU+HFyBeXqYoE7NaOBHD7bhbjgczaidxuILpiGT6+GeK9bdYIKUHhXZM+ZQsmViAgz8YJIMkGRLyvT4DdMvcp16HQ7UlNuJhIaOCjfVjQy4qLgk0l1TGWDkmVdKgATJcRrMeERnWrgbdyivrmwCHlTws2Wd9J6g3LaowSxJRrW2iCF6sH1VguM6K3kES3mbHPAHv3aMbJtcbr7wRVj6bdolpjq7M/MAvWpAJC53Z7OHg95H5jNId3d2Dyw7me9OdgGZTrt9Ej+ixCJtRiD7nE6pRtwm6d/obW1tr/HvzBNOnrbZy2UM8Pys83+ZSH9MPbKGtv0dYXkukQ0z+ABh+UL5jR4AAA==' | base64 -d | gzip -dc > assets/wc2/expanded/conquest_2.bin
printf '%s' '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' | base64 -d | gzip -dc > assets/wc2/expanded/conquest_2.xml
python3 - <<'PY'
'
import pathlib, xml.etree.ElementTree as E, hashlib
p=pathlib.Path('assets/wc2/expanded/conquest_2.xml')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='c84fb4b82b7047b78ab69343082f4b6aac0e8fa758479471f36aa0de8f833765'
root=E.parse(p).getroot()
econ={'ja':('2.400000','800','260'),'am':('2.200000','1000','600'),'ru':('1.250000','300','200'),'tw':('1.450000','500','220'),'au':('1.500000','450','250')}
for c in root[0]:
    c.attrib.pop('aiEntryRound',None)
    c.attrib.update(zip(('taxfactor','money','industry'),econ[c.get('id')]))
for a in root[1]:
    if a.get('id') in ['3256','3468','5641']:
        E.SubElement(a,'army',{'type':'infantry','level':'1','cards':'0'})
    if a.get('id')=='5285':
        for u in a:
            u.set('level','2')
    if a.get('id') in ('5278','5607'):
        a.set('construction','none')
        a.set('level','0')
    if a.get('id')=='5522':
        a.set('construction','port')
        a.set('level','1')
        a.set('country','am')
data=E.tostring(root,encoding='utf-8').replace(b' />',b'/>')
assert hashlib.sha256(data).hexdigest()=='17696654e5ecebe086ced23ea9a946f5ab7cc658993b338a14a04807cdc7f710'
p.write_bytes(data)
PY
python3 - <<'PY'
import base64,gzip,json,hashlib,pathlib
d=json.loads(pathlib.Path('tests/uploaded-conquest3-exact.gz.b64.json').read_text())
for ext,h in {'xml':'5976fbedbaa8307cb47a23c3232568659bd8f513a268867486576bb72a9727dd','bin':'397eb8946b4525904599ff59124adbbdba4dff12ea0a2c2a3e2fb06f05fbad1a'}.items():
    b=gzip.decompress(base64.b64decode(d[ext],validate=True))
    assert hashlib.sha256(b).hexdigest()==h,ext
    pathlib.Path('assets/wc2/expanded/conquest_3.'+ext).write_bytes(b)
PY
sha256sum -c <<'HASHES'
e1bb12e8fa91f1dd526fb6e4fc5b39e7d382c4c902bab6891a844a8ded40b924  assets/wc2/expanded/conquest_1.xml
c60c05f9d1510e3dd1f7f1f494eeb2665ce75113ff3342bccabc34bf1c0baaf3  assets/wc2/expanded/conquest_1.bin
17696654e5ecebe086ced23ea9a946f5ab7cc658993b338a14a04807cdc7f710  assets/wc2/expanded/conquest_2.xml
8341867a5f59115c82c49bda2cdbae044fffd326a78f474e9e79ac3bb6fdb81d  assets/wc2/expanded/conquest_2.bin
5976fbedbaa8307cb47a23c3232568659bd8f513a268867486576bb72a9727dd  assets/wc2/expanded/conquest_3.xml
397eb8946b4525904599ff59124adbbdba4dff12ea0a2c2a3e2fb06f05fbad1a  assets/wc2/expanded/conquest_3.bin
HASHES
