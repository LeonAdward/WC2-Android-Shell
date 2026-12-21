from pathlib import Path
import hashlib,json,zipfile,wave,zlib
from terrain_atlas import verify as verify_terrain
here=Path(__file__).parent
repo=here.parent.parent
root=here/'installed'/'assets'
def digest(data):return hashlib.sha256(data).hexdigest()
with zipfile.ZipFile(repo/'patches/WC2_CombinedArms.zip') as z:
    for name in z.namelist():
        data=(root/name[7:]).read_bytes()
        assert z.read(name)==data,name
        source=repo/'patches/units'/name[7:]
        if source.exists():assert data==source.read_bytes()
with zipfile.ZipFile(here.parent/'france/overlay.zip') as z:
    for name in z.namelist():
        if name.endswith('.bin') or '/infantry' in name:
            assert z.read(name)==(root/name[7:]).read_bytes(),name
assert not (root/'Code/babylon_pixi_compat.js').exists()
assert (root/'retained').read_text()=='original'
index=(root/'index.html').read_text()
assert index.index('attack_mounts.js')<index.index('unit_attacks.js')<index.index('babylon_battle3d.js')
assert index.index('terrain_relief.js')<index.index('babylon_battle3d.js')
verify_terrain((root/'wc2-world3d'/'relief.bin').read_bytes())
with zipfile.ZipFile(here/'geometry.zip') as z:
    (root/'tri').mkdir(exist_ok=True)
    for f,d in json.loads((here/'geometry.json').read_text()).items():
        for ext,key in [('.tri','capture'),('.near.tri','nearHash')]:
            if key not in d:continue
            tri=z.read(f+ext)
            assert digest(tri)==d[key]
            (root/'tri'/(f+ext)).write_bytes(tri)
print('Gradle overlay, base preservation, Grip10 and geometry digests passed')

# Supply a short neutral sample for the fixture-only APK. The game supplies
# its own exp.wav. Missing or incorrect paths still fail the HTTP checks.
(root/'wc2').mkdir(exist_ok=True)
with wave.open(str(root/'wc2'/'exp.wav'),'wb') as out:
    out.setparams((1,2,8000,0,'NONE',''))
    out.writeframes(bytes(800))
(root/'wc2'/'machine_gun.wav').write_bytes((root/'wc2'/'exp.wav').read_bytes())

for tile in (294, 130):
    sample = zlib.decompress((here / f'terrain-{tile}.ids').read_bytes())
    assert len(sample) == 128 * 128 * 2
    (root / f'terrain-{tile}.u16').write_bytes(sample)
