"""One compressed bank, independent gzip streams for random access."""
import gzip,hashlib,json
def build(html,names,read):
    offsets={}
    bank=bytearray()
    for name in sorted(names):
        data=read(name)
        json.loads(data)
        start=len(bank)
        compressed=gzip.compress(data,compresslevel=4,mtime=0)
        assert gzip.decompress(compressed)==data
        bank.extend(compressed)
        offsets[name]=[start,len(bank)]
    assert len(offsets)==681 and 'monsters.json' in offsets and 'prison.json' not in offsets
    info=dict(size=len(bank),hash=hashlib.sha256(bank).hexdigest(),index=offsets)
    assert html.count('/*CATALOG73*/null')==1
    return html.replace('/*CATALOG73*/null',json.dumps(info,separators=(',',':'))),bytes(bank)
def manifest(entries):
    return ''.join(f'{f.filename}\t{f.file_size}\t{f.CRC}\n' for f in entries if f.filename.startswith('assets/') and not f.is_dir() and f.filename!='assets/check73.tsv').encode()
