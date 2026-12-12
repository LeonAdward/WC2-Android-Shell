import json, pathlib, base64, gzip, hashlib, xml.etree.ElementTree as E
p=pathlib.Path('assets/wc2/expanded')
d=json.loads(pathlib.Path('tests/conquest4-upload.gz.b64.json').read_text())
checks={'xml':'ce00edf03e3e27157d63878e5c37bc0cd7f2aaddc4a245ac31de063ec0806981','bin':'1eb9a63b94ba3da87efd98dd0c6843f50db4e05673fdd6a9722a236cdae42522'}
for ext,expected in checks.items():
    data=gzip.decompress(base64.b64decode(d[ext],validate=True))
    actual=hashlib.sha256(data).hexdigest()
    assert actual==expected,(ext,actual,expected)
    (p/('conquest_4.'+ext)).write_bytes(data)
    print('conquest_4.'+ext+': OK '+actual)
b=(p/'conquest_4.bin').read_bytes()
r=E.parse(p/'conquest_4.xml').getroot()
ids=[int(a.get('id')) for a in r[1]]
assert len(b)==7821 and int.from_bytes(b[:4],'little')==7817 and sum(b[4:])==319
assert len(ids)==len(set(ids))==275 and all(b[i+4] for i in ids)
assert sum(a.get('construction')=='port' for a in r[1])==10
print('Exact uploaded scenario verified: 319 enabled areas, 275 explicit, 10 ports.')
# Apply balance V1 only after verifying the original uploaded XML and BIN.
import re
x=p/'conquest_4.xml'
original=x.read_bytes()
root=E.fromstring(original)
countries={c.get('id'):c for c in root[0]}
areas={a.get('id'):a for a in root[1]}
source=original.decode('utf-8')
for country,old,new in [('am','4.000000','2.500000'),('it','1.200000','1.500000'),('es','1.000000','1.200000')]:
    assert countries[country].get('taxfactor')==old
    pattern=r'(<country\b[^>]*\bid="'+country+r'"[^>]*\btaxfactor=")'+re.escape(old)+r'(")'
    source,n=re.subn(pattern,lambda m:m[1]+new+m[2],source)
    assert n==1,(country,n)
for aid in ['4701','4740','4855']:
    a=areas[aid]
    assert a.get('country')=='de' and a.get('construction')=='none' and len(a)==0
    pattern=r'(<area\b[^>]*\bid="'+aid+r'"[^>]*?)/>'
    source,n=re.subn(pattern,lambda m:m[1]+'><army type="infantry" level="1" cards="0"/></area>',source)
    assert n==1,(aid,n)
for aid,kind,old,new in [('3936','infantry','1','2'),('3936','artillery','0','1'),('4378','infantry','1','2')]:
    a=areas[aid]
    assert a.get('country')=='de' and a.get('construction')=='city'
    assert sum(u.get('type')==kind and u.get('level')==old for u in a)==1
    pattern=r'(<area\b[^>]*\bid="'+aid+r'"[^>]*>[^<]*(?:<army\b[^>]*?/>)*?<army\b[^>]*\btype="'+kind+r'"[^>]*\blevel=")'+old+r'(")'
    source,n=re.subn(pattern,lambda m:m[1]+new+m[2],source)
    assert n==1,(aid,kind,n)
data=source.encode('utf-8')
modified=E.fromstring(data)
assert [a.attrib for a in root[1]]==[a.attrib for a in modified[1]]
assert sum(len(a) for a in modified[1] if a.get('country')=='de')==31
assert sum(len(a) for a in modified[1])==sum(len(a) for a in root[1])+3
assert all(E.tostring(a)==E.tostring(c) for a,c in zip(root[1],modified[1]) if a.get('id') not in {'4701','4740','4855','3936','4378'})
assert next(c for c in modified[0] if c.get('id')=='tr').get('aiEntryRound')=='4'
x.write_bytes(data)
pathlib.Path('conquest_4_balance.xml').write_bytes(data)
pathlib.Path('balance-xml.sha256').write_text(hashlib.sha256(data).hexdigest()+'\n')
print('BALANCE V1 XML SHA256',hashlib.sha256(data).hexdigest())
print('Changed taxfactor am=2.5 it=1.5 es=1.2; German garrisons 4701/4740/4855; city defender upgrades 3936/4378.')
# V2 follows the byte-identical V1 scenario; retain all map and AI rules.
assert hashlib.sha256(data).hexdigest()=='8bd935383e62385c8173c382be3c602b31a55673c0c1803f7ce32eb9bea4c8e1'
root=E.fromstring(data)
countries={c.get('id'):c for c in root[0]}
areas={a.get('id'):a for a in root[1]}
for cid,attr,old,new in [('es','taxfactor','1.200000','1.300000'),('de','money','750','850'),('de','industry','440','500')]:
    assert countries[cid].get(attr)==old
    pattern=r'(<country\b[^>]*\bid="'+cid+r'"[^>]*\b'+attr+r'=")'+re.escape(old)+r'(")'
    source,n=re.subn(pattern,lambda m:m[1]+new+m[2],source)
    assert n==1,(cid,attr,n)
for aid,kind,level in [('4596','infantry',2),('4654','infantry',2),('4701','artillery',1),('4503','tank',1)]:
    a=areas[aid]
    assert a.get('country')=='de' and a.get('construction') in ('none','industry') and len(a)<3
    pattern=r'(<area\b[^>]*\bid="'+aid+r'"[^>]*>)([^<]*(?:<army\b[^>]*?/>)*)(</area>)'
    source,n=re.subn(pattern,lambda m:m[1]+m[2]+f'<army type="{kind}" level="{level}" cards="0"/>'+m[3],source)
    assert n==1,(aid,n)
data=source.encode('utf-8')
modified=E.fromstring(data)
assert [a.attrib for a in root[1]]==[a.attrib for a in modified[1]]
assert sum(len(a) for a in modified[1] if a.get('country')=='de')==35
assert sum(map(len,modified[1]))==sum(map(len,root[1]))+4
assert all(E.tostring(a)==E.tostring(c) for a,c in zip(root[1],modified[1]) if a.get('id') not in {'4596','4654','4701','4503'})
assert hashlib.sha256(data).hexdigest()=='1feecfdcc6dcf4a048c3635ee377f542f5321cd630e67df4aeeb087b25f01d6d'
x.write_bytes(data)
pathlib.Path('conquest_4_balance.xml').write_bytes(data)
pathlib.Path('balance-xml.sha256').write_text(hashlib.sha256(data).hexdigest()+'\n')
print('BALANCE V2 XML SHA256',hashlib.sha256(data).hexdigest())
print('V2: de 35 units, money 850, industry 500; es taxfactor 1.3; am/it/de taxfactor unchanged.')
# Balance V3: German quality, Spanish defensive depth, no map or AI changes.
assert hashlib.sha256(data).hexdigest()=='1feecfdcc6dcf4a048c3635ee377f542f5321cd630e67df4aeeb087b25f01d6d'
root=E.fromstring(data)
countries={c.get('id'):c for c in root[0]}
areas={a.get('id'):a for a in root[1]}
for cid,attr,old,new in [('de','taxfactor','2.450000','3.000000'),('de','money','850','1000'),('de','industry','500','650'),('es','taxfactor','1.300000','1.500000'),('es','money','260','360'),('es','industry','130','200')]:
    assert countries[cid].get(attr)==old
    countries[cid].set(attr,new)
upgrades=[('4596','de','infantry','1','panzer','1'),('4654','de','infantry','1','panzer','1'),('4531','de','tank','1','tank','2'),('4547','de','panzer','1','panzer','2'),('4193','de','artillery','1','artillery','2'),('4054','es','tank','0','tank','1'),('4116','es','panzer','0','panzer','1'),('4854','es','infantry','0','infantry','1'),('4854','es','artillery','0','artillery','1')]
for aid,cid,kind,old,newkind,newlevel in upgrades:
    a=areas[aid]; assert a.get('country')==cid
    matches=[u for u in a if u.get('type')==kind and u.get('level')==old and u.get('cards')=='0']; assert len(matches)==1
    matches[0].set('type',newkind); matches[0].set('level',newlevel)
additions=[('3857','infantry',1),('3900','infantry',1),('3942','infantry',1),('3982','tank',1),('4045','artillery',1),('4608','artillery',1)]
for aid,kind,level in additions:
    a=areas[aid]; assert a.get('country')=='es' and a.get('construction') in ('city','industry') and len(a)<3
    E.SubElement(a,'army',{'type':kind,'level':str(level),'cards':'0'})
old=E.fromstring(data)
assert [a.attrib for a in old[1]]==[a.attrib for a in root[1]]
assert [sum(len(a) for a in root[1] if a.get('country')==cid) for cid in ('de','es')]==[35,24]
assert sum(map(len,root[1]))==sum(map(len,old[1]))+6
changed={x[0] for x in upgrades+additions}
assert all(E.tostring(a)==E.tostring(b) for a,b in zip(old[1],root[1]) if a.get('id') not in changed)
assert countries['tr'].get('aiEntryRound')=='4'
data=E.tostring(root,encoding='utf-8').replace(b' />',b'/>')
assert hashlib.sha256(data).hexdigest()=='0cecb9e393bf665ee64331e7d773e0dc1349c725679479506ac2dd59fc23f8a1'
x.write_bytes(data)
pathlib.Path('conquest_4_balance.xml').write_bytes(data)
pathlib.Path('balance-xml.sha256').write_text(hashlib.sha256(data).hexdigest()+'\n')
print('BALANCE V3 XML SHA256',hashlib.sha256(data).hexdigest())
print('V3: de tax=3, money=1000, industry=650, 35 units; es tax=1.5, money=360, industry=200, 24 units.')
# V4: isolate Spanish quality and economic changes, preserving all other countries and unit count.
assert hashlib.sha256(data).hexdigest()=='0cecb9e393bf665ee64331e7d773e0dc1349c725679479506ac2dd59fc23f8a1'
root=E.fromstring(data)
old=E.fromstring(data)
c=next(c for c in root[0] if c.get('id')=='es')
for attr,before,after in [('taxfactor','1.500000','1.800000'),('money','360','500'),('industry','200','300')]:
    assert c.get(attr)==before
    c.set(attr,after)
areas={a.get('id'):a for a in root[1]}
changes=[('3857','infantry','1','panzer','1'),('3900','infantry','1','tank','1'),('4054','tank','1','tank','2'),('4116','panzer','1','panzer','2'),('3982','infantry','1','infantry','2'),('3890','infantry','1','infantry','2'),('4174','artillery','0','artillery','1'),('4608','infantry','0','infantry','1'),('3988','cruiser','0','cruiser','1'),('3988','destroyer','0','destroyer','1')]
for aid,kind,level,newkind,newlevel in changes:
    a=areas[aid]
    assert a.get('country')=='es'
    matches=[u for u in a if u.get('type')==kind and u.get('level')==level]
    assert len(matches)==1
    matches[0].set('type',newkind)
    matches[0].set('level',newlevel)
assert [a.attrib for a in root[1]]==[a.attrib for a in old[1]]
assert all(E.tostring(a)==E.tostring(b) for a,b in zip(root[1],old[1]) if a.get('country')!='es')
assert all(E.tostring(a)==E.tostring(b) for a,b in zip(root[0],old[0]) if a.get('id')!='es')
assert sum(len(a) for a in root[1] if a.get('country')=='es')==24
data=E.tostring(root,encoding='utf-8').replace(b' />',b'/>')
assert hashlib.sha256(data).hexdigest()=='7130bd307ef9b0becc51a84f1b17b22e8bf980fd9bf5f67f23e2a17665e03221'
x.write_bytes(data)
pathlib.Path('conquest_4_balance.xml').write_bytes(data)
pathlib.Path('balance-xml.sha256').write_text(hashlib.sha256(data).hexdigest()+'\n')
print('BALANCE V4 XML SHA256',hashlib.sha256(data).hexdigest())
print('V4 Spain: tax=1.8, money=500, industry=300, 24 units; all other countries unchanged.')
# V5: change only three Spanish economic parameters.
assert hashlib.sha256(data).hexdigest()=='7130bd307ef9b0becc51a84f1b17b22e8bf980fd9bf5f67f23e2a17665e03221'
root=E.fromstring(data)
old=E.fromstring(data)
c=next(c for c in root[0] if c.get('id')=='es')
for attr,before,after in [('taxfactor','1.800000','2.000000'),('money','500','600'),('industry','300','350')]:
    assert c.get(attr)==before
    c.set(attr,after)
assert E.tostring(root[1])==E.tostring(old[1])
assert all(E.tostring(a)==E.tostring(b) for a,b in zip(root[0],old[0]) if a.get('id')!='es')
assert sum(len(a) for a in root[1] if a.get('country')=='es')==24
data=E.tostring(root,encoding='utf-8').replace(b' />',b'/>')
assert hashlib.sha256(data).hexdigest()=='ba94ca2178e38a597d6fc53d1f12c2663c7f925a917b256e06662a979e051ea1'
x.write_bytes(data)
pathlib.Path('conquest_4_balance.xml').write_bytes(data)
pathlib.Path('balance-xml.sha256').write_text(hashlib.sha256(data).hexdigest()+'\n')
print('BALANCE V5 XML SHA256',hashlib.sha256(data).hexdigest())
print('V5 Spain: tax=2.0, money=600, industry=350, 24 units; all deployments and other countries unchanged.')





