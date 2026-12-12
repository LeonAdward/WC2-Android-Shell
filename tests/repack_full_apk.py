"""Repack without rebuilding the Android shell; fail closed on any payload mismatch."""
import argparse, hashlib, json, pathlib, re, zipfile
from collections import Counter
EXPECTED="f74a1e2f92bf7ff68e00b5459af66979e0c142ade31c98f9a5614762acf9b659"
SOURCE="51e781e159a613db7375d96535ebb95d46609327471b31ab2de4d303d7687170"
OLD="bf05e9e6e478e2549915e1c570d7d0ea63bf3e5bd1955dfabfacdf1e3fcaa6a1"
V5={"assets/wc2/expanded/conquest_4.xml":"ba94ca2178e38a597d6fc53d1f12c2663c7f925a917b256e06662a979e051ea1","assets/wc2/expanded/conquest_4.bin":"1eb9a63b94ba3da87efd98dd0c6843f50db4e05673fdd6a9722a236cdae42522"}
def sha(b): return hashlib.sha256(b).hexdigest()
def signature(n):
    return bool(re.fullmatch(r"META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC)|SIG-[^/]+)", n, re.I))
def digest(m):
    return sha("".join(f"{m[n]}  {n}\n" for n in sorted(m)).encode())
def contents(apk):
    with zipfile.ZipFile(apk) as z:
        names=[i.filename for i in z.infolist() if not i.is_dir() and not signature(i.filename)]
        if len(set(names))!=len(names): raise ValueError("Duplicate file paths")
        return {n:sha(z.read(n)) for n in names}
def report(apk,label):
    m=contents(apk)
    pathlib.Path("reports").mkdir(exist_ok=True)
    pathlib.Path(f"reports/{label}.sha256").write_text("".join(f"{m[n]}  {n}\n" for n in sorted(m)))
    result={"entry_count":len(m),"manifest_sha256":digest(m),"expected_count":4413,"expected_sha256":EXPECTED,"v5":{n:m.get(n) for n in V5}}
    pathlib.Path(f"reports/{label}.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return m
def verify(apk,label):
    m=report(apk,label)
    if len(m)!=4413 or digest(m)!=EXPECTED or any(m.get(n)!=h for n,h in V5.items()):
        raise SystemExit("Complete payload is not identical to uploaded APK + V5. Release prohibited.")
def build(source,out,overlay):
    original=pathlib.Path(source)
    with original.open("rb") as f: origin=hashlib.file_digest(f,"sha256").hexdigest()
    m=report(source,"source")
    if origin==SOURCE:
        if overlay: raise SystemExit("Do not use an overlay with exact uploaded APK.")
        replacement={n:pathlib.Path(n).read_bytes() for n in V5}
    elif origin==OLD and overlay:
        replacement={str(p.relative_to(overlay)).replace("\\","/"):p.read_bytes() for p in pathlib.Path(overlay).rglob("*") if p.is_file()}
        replacement.update({n:pathlib.Path(n).read_bytes() for n in V5})
    elif digest(m)==EXPECTED and len(m)==4413:
        replacement={}
    else: raise SystemExit("Unknown source APK; refusing to reconstruct.")
    for n,h in V5.items():
        if sha(replacement[n])!=h if n in replacement else m.get(n)!=h:
            raise SystemExit(f"Conquest 4 V5 mismatch: {n}")
    with zipfile.ZipFile(source) as src,zipfile.ZipFile(out,"w",allowZip64=True) as dst:
        for i in src.infolist():
            n=i.filename
            if signature(n): continue
            if i.is_dir(): dst.writestr(i,b"");continue
            b=replacement.pop(n) if n in replacement else src.read(i)
            dst.writestr(i,b)
        for n,b in sorted(replacement.items()):
            dst.writestr(n,b,compress_type=zipfile.ZIP_DEFLATED)
    verify(out,"unsigned")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("build");b.add_argument("source");b.add_argument("out");b.add_argument("--overlay")
    v=sub.add_parser("verify");v.add_argument("apk");v.add_argument("--label",default="signed")
    r=sub.add_parser("report");r.add_argument("apk");r.add_argument("--label",default="source")
    a=p.parse_args()
    if a.cmd=="build":build(a.source,a.out,a.overlay)
    elif a.cmd=="verify":verify(a.apk,a.label)
    else:report(a.apk,a.label)
