# Combined arms WebGL QA

Run bash run.sh from tests/units with Chrome, Gradle 8.9, SDK 35, JDK 17, Node and Python 3. The Gradle task imports a small APK-shaped test fixture with deliberately stale entries. Tests compare all installed patch files and every Grip10 infantry binary, then run the battle UI and load the production viewer in Chrome.

Geometry captures come from the local Babylon 7 GUI APK. Rebuild them with python3 capture.py path/to/file.apk and NumPy. These are diagnostic triangles without original materials, UVs, textures or gameplay resources. Each capture preserves the exact triangle coordinates of the selected in-game LOD, including a second capture at LOD0 for multi-level armored cars, tanks and artillery. The renderer uses a neutral inspection material and fixed test camera. It checks motion, recoil where a barrel survives, independently shared geometry, effect lifetime and one-shot commit. Aircraft tests use scripted flight events. This is not a full campaign run or an Android performance test.

## Terrain

The terrain checks compare every shared height edge in the installed atlas and count triangles at three detail levels. Chrome renders tiles 294 and 130 with the production terrain shader, samples 270 vertical rays against the visible mesh, and checks ownership tint, selection, lighting and sea colour. The fixtures contain downsampled zone IDs and a water bit. The test uses solid colours in place of game artwork. Six images and `terrain.json` appear in `renders/`.

Run the terrain checks alone with Python Playwright, Chromium, and the same Babylon.js 9.35.0 browser bundle used by `run.sh`.

```sh
python3 terrain_local.py ../../patches/WC2_CombinedArms.zip /path/to/babylon.js --chrome /usr/bin/chromium
```

To regenerate the numerical fixtures, install Pillow and run `python3 capture_masks.py /path/to/file.apk` using the same source as the geometry captures.
