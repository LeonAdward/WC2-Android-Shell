set -eu
gh api -H 'Accept: application/octet-stream' "repos/$GITHUB_REPOSITORY/releases/assets/943639358" > source.zip
unzip -p source.zip Powerlust.apk >base.apk
echo 'b6d07441b0cdc561cc8181f65b8602554aac4a9acccc6ed2419c8f247be2f995  base.apk' | sha256sum -c
python - <<'PY'
import zipfile,json,base64,hashlib
d=json.load(open("variant.json"))
d["lib/arm64-v8a/libil2cpp.so"]=json.load(open("tap.json"))
with zipfile.ZipFile("base.apk") as src,zipfile.ZipFile("restored.zip","w",8) as out:
    for n in d:
        if n=="resources.arsc":continue
        data=bytearray(src.read(n))
        for p,s in d[n]["changes"]:
            part=base64.b64decode(s)
            data[p:p+len(part)]=part
        data=data[:d[n]["size"]]
        assert hashlib.sha256(data).hexdigest()==d[n]["after"]
        out.writestr(n,data)
    with zipfile.ZipFile("wide.bin") as wide:
        for n in sorted(json.loads(wide.read("hash.json"))):
            if n not in d:out.writestr(n,src.read(n))
PY
python -m pip install -q UnityPy==1.25.4 astc-encoder-py==0.1.12 numpy pillow
cd field
python discover.py > wi
python catalog.py
