"""Reconstruct the exact uploaded 1939 baseline from the public older release.
Only scenario deltas are stored, never complete game assets.
"""
from pathlib import Path
import hashlib
import xml.etree.ElementTree as E

def sha(b): return hashlib.sha256(b).hexdigest()

folder = Path("assets/wc2/expanded")
xml = folder / "conquest_1.xml"
mask = folder / "conquest_1.bin"
old_xml = "b6a5899d8a5fc0ab18011224f8cb0fdc3c4d8805ff4cccfcaa64afbd055254e3"
old_bin = "2230907e5cfde2544666028721cbc1f261dd8af0ddd013a43c642ddedad3c68c"
new_xml = "fe8e079d4a12ad9a3baa2855c4613f069665f946e48c1bd93640d6b0ebf508cf"
new_bin = "c60c05f9d1510e3dd1f7f1f494eeb2665ce75113ff3342bccabc34bf1c0baaf3"
a,b=xml.read_bytes(),mask.read_bytes()
if (sha(a),sha(b)) == (new_xml,new_bin):
    print("Already matches uploaded baseline")
    raise SystemExit(0)
if (sha(a),sha(b)) != (old_xml,old_bin):
    raise SystemExit("Unknown scenario baseline; refusing to patch")
# id, port flag, owner, ordered army types:level:cards
rows=[
[2397,1,"ru","battleship:1:0"],[2463,0,"",""],[2538,0,"",""],[2550,0,"",""],[2653,0,"",""],[2713,0,"pl","submarine:1:0"],[2766,0,"",""],[2812,0,"",""],[2826,0,"de","cruiser:1:0"],[2841,0,"",""],[2842,0,"",""],[2955,0,"",""],[3007,1,"gb",""],[3216,1,"gb","destroyer:1:0"],[3271,1,"fr","battleship:1:0 cruiser:1:0"],[3508,0,"fr","destroyer:1:0"],[3513,0,"",""],[3632,1,"es","cruiser:1:0"],[3655,0,"",""],[3667,0,"",""],[3719,0,"",""],[3988,1,"es",""],[4000,0,"gr","destroyer:1:0"],[4021,0,"",""],[4081,0,"it","submarine:1:0"],[4089,0,"",""],[4123,1,"pt","destroyer:0:0"],[4175,0,"",""],[4252,1,"it","destroyer:1:0"],[4268,0,"",""],[4267,0,"",""],
[3717,0,"gb","cruiser:1:0"],[7713,0,"",""],[3713,1,"de","battleship:1:0 destroyer:1:0"],[2347,1,"fr","battleship:1:0 destroyer:1:0"],[2286,0,"",""],[7792,0,"it","battleship:1:0 cruiser:1:0"],[3960,1,"it","battleship:1:0 cruiser:1:0"],[3169,0,"",""],[4957,0,"",""],[3937,1,"no","destroyer:1:0"],[3613,1,"nl","destroyer:1:0"],[3844,1,"fl","submarine:1:0"],[1536,0,"ro","destroyer:1:0"],[2796,0,"",""],[2412,0,"gb","battleship:2:8 destroyer:1:0"],[7679,0,"gb","destroyer:1:0"],[7626,0,"de","submarine:1:0"],[2699,0,"de","submarine:1:0"],[7640,0,"de","submarine:1:0"],[3446,0,"",""],[7673,0,"it","submarine:1:0"],[2156,0,"",""],[3881,0,"",""],[3792,0,"",""],[3496,0,"gb","destroyer:2:0"],[7789,0,"",""],[2798,1,"fr","cruiser:1:0 destroyer:1:0"],[7676,0,"gb","destroyer:1:0"],[1362,0,"",""],[3838,0,"",""],[7788,0,"",""],[7695,0,"",""],[3907,1,"it",""]
]
root=E.fromstring(a)
areas=root[1]
lookup={int(e.get("id")):e for e in areas}
for i,port,country,armies in rows:
    e=lookup.get(i)
    if e is None: e=E.SubElement(areas,"area")
    else: e.clear()
    e.attrib.update({"id":str(i),"construction":"port" if port else "none","level":"1" if port else "0","installation":"none"})
    if country: e.set("country",country)
    for u in armies.split():
        t,l,c=u.split(":")
        E.SubElement(e,"army",{"type":t,"level":l,"cards":c})
a=E.tostring(root,encoding="utf-8").replace(b" />",b"/>")
b=bytearray(b)
for i in [1267,1548,1706,1869,2021,2136,2296,2443,7550,7563,7580,7581,7586,7587,7592,7593,7598,7599,7600,7603,7611,7616,7624,7633,7639,7647,7658,7666,7675,7687]:
    b[i]=0
b[7771]=1
assert (sha(a),sha(b))==(new_xml,new_bin),"Baseline reconstruction mismatch"
xml.write_bytes(a)
mask.write_bytes(b)
print("Both scenario assets reconstructed byte-for-byte")
