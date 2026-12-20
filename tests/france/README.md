# All infantry WebGL regression

[Download the cumulative overlay](overlay.zip). Use the unpacked WC2 Babylon 7 GUI game assets as the base. Back up the original files and merge the archive at the parent of assets. This is a resource update for a build, not an installer for a signed APK.

The branch workflow installs the archive over the original texture fixtures. It checks the engine hash, mesh topology, pose and damage timing. It then renders the installed WS2B meshes in Chrome with Babylon.js and the game skinning shader. Download france-render from the workflow run to inspect the 70 PNGs. The close-ups deliberately magnify distant levels of detail to expose missing fingers. At distance only idle units use the static palette in these views. This harness does not measure Android frame times.

The rebuild0 sheet shows the new French uniform at rest, running and aiming from two sides. Both coat panels use the original fabric atlas. The front bends with the leading thigh and the rear moves on two auxiliary bones. The French variant also changes helmet scale, shoulder profile, low ready position, running lean and foot roll.

The stride test samples the actual boot vertices at 101 points on flat ground. It applies the running palette to all four meshes offline to check skin weights. Moving units animate at every tested level.

The drape0 sheet shows six points in the run. The coat panels now open to each side as the soldier accelerates. Their lift follows the corresponding knee. The lower front edges are less tightly bound to the thighs.

The cloth test skins the installed geometry with the game pose function. It checks 385 flat-ground poses per mesh, covering idle, running, walking and nine intermediate run blends. It tests the panel triangles against the upper trouser and knee region for strict crossings. Coplanar contact, terrain slopes and fabric self-contact are outside this test.

The fit0 and fit1 sheets inspect the new French sleeves and trousers in idle, run and firing poses. The sleeve checks weld matching positions across UV seams, require two oppositely wound faces per sleeve edge and reject collapsed texture triangles on each sleeve. The hands, rifle and animation code are unchanged. French rig parameters were updated.

Each sleeve is now one connected shell from shoulder to cuff. The mesh check welds matching texture seams only where skinning also matches. The motion test checks for crossings between non-adjacent triangles within each sleeve for 269 sampled poses per arm and level. Contacts between separate pieces such as the sleeve, torso, wrist and equipment are outside this test. Inspect equip0 for the canvas knapsack, strap hardware and cartridge pouches.

The proportion0 sheet shows the French soldier from the front, side and back, then two running views and a firing pose. The new build tapers the sleeves, fits the waist and coat to the pelvis and moves the knees and ankles closer together. No additional geometry, textures or bones are needed. The mesh test checks the previous vertex, triangle and binary size limits separately at each level.

## German greatcoat

The de-proportion0, de-drape0 and de-fit0 sheets show the installed German infantry. The German rig shares the French greatcoat gait. Its boots and leg indices follow the same left and right convention. The new geometry includes separate coat tails, trouser legs, an underarm panel, belt and continuous sleeves. The stock is tapered along the original rifle axis. The hand sections are checked against their previous hashes, and the original four mesh size limits are enforced. The shader, damage logic and existing French meshes are unchanged.

The sleeve crossing and coat clearance checks run independently on both rigs. Distant idle units use the static palette. The movement checks on those levels apply the bone matrices offline.

The de-equipment0 sheet shows the field case, canister, straps and belt in motion. The second German pass replaces the original overlapping trouser portions with a continuous section reaching into each boot. Rear knee weights are distributed over a longer span than the kneecap. Each leg is checked separately for self-intersections using 814 samples, including walk and run blends and 160 uphill and downhill samples. These samples do not test all pairings between different items or all terrain. The equipment test rejects collapsed UV triangles on the new kit. Mesh budgets now use the first German pass as the ceiling.

The third German pass places the arm endpoints at the wrists. The mesh test compares the center of each cuff to its bind wrist on every LOD. The de-joints0 sheet projects the same live bone matrices as de-proportion0. Orange marks the soldier's right, turquoise the left. The guides appear only in the test view.

Follow [the infantry anatomy guidance](../../AGENTS.md) for all nations. The anatomy test samples seven actions at 121 points per rig. It screens segment lengths, symmetry, joint order, flexion and movement using bounds relative to clothed height. The British, generic, Soviet and German rigs have calibrated wrist landmarks. Other rigs use grip proxies, so their lower arm checks cover stability and approximate symmetry only. Extend the calibrated set and mesh checks when fitting each wrist. Passing these checks alone cannot establish anatomical accuracy.

British battledress has continuous sleeves, wrist landmarks and a level boot sole. The gb-joints0 sheet uses the British leg order. British boots use the standard gait with up to 0.18 lift, unlike the slower greatcoat stride. Sleeve checks still cover 269 poses per arm. There are no greatcoat panels on the British rig.

The cumulative overlay is installed before rendering all eight entries in the infantry mapping. The proportion sheets cover all four mesh levels per rig. Each sheet has six camera views. Running and firing must upload bone matrices at every mesh level. Idle views require live uploads at LOD0 and LOD1 and static poses at LOD2 and LOD3. Every cell must contain a visible silhouette. British boots additionally reject cross-leg bone influences below the ankle. These WebGL checks do not certify every pose or device.

The pair-fit0 sheet compares British (top) and French (bottom) sleeves using matched idle, stride and firing views with identical orthographic scale.
The generic-fit0 sheet shows the trigger arm above the support arm during idle, run and fire. Generic wrist landmarks are converted to the local bind axes for cuff checks.
The ru-fit0 sheet shows the Soviet trigger and support arms. The sovietpair-fit0 sheet compares Soviet and French sleeves at equal scale. All four Soviet meshes undergo sleeve topology, UV, motion and cuff checks.

British arm refinement preserves the previous topology while rounding the shoulder and outer elbow and tapering the forearm. German, Soviet and generic sleeves use the green channel of the hand detail map for fabric weave, localized folds and cuff stitching. The original red channel still supplies hand detail. The mesh test rejects triangles crossing between the sleeve and other shader regions on those three rigs.

The American, Chinese and Japanese rigs now use two closed sleeves and a shoulder yoke, with the elbow hinge plane shared by both arm bones. The wrist landmarks match the original hands. Their fit sheets use the same arm views as the Soviet sheet. Joint overlays use the uploaded palette. The Chinese uniform and hands share one part. Its two smallest meshes retain a minimum of 100 faces per sleeve, trading a small increase in those levels against savings at L0/L1.

### Three additional rigs, before and after (vertices, triangles, bytes)

```
am 0 (8465, 13524, 487520) -> 8146 12820 467984
am 1 (3969, 5588, 224094) -> 3778 5187 212522
am 2 (2193, 2702, 121532) -> 2095 2491 115560
am 3 (1045, 1007, 56256) -> 1038 984 55784
cn 0 (11390, 13748, 629244) -> 11179 13407 617070
cn 1 (5401, 5502, 292296) -> 5381 5498 291312
cn 2 (3183, 2643, 168678) -> 3221 2743 171102
cn 3 (1551, 1346, 82560) -> 1614 1460 86268
ja 0 (4247, 5993, 239888) -> 4062 5696 229228
ja 1 (2936, 3601, 162610) -> 2891 3579 160318
ja 2 (2040, 2232, 111388) -> 1940 2098 105784
ja 3 (1148, 1031, 61364) -> 1083 957 57800
```

### Grip geometry for AM, CN and JA

The stock0 sheets follow the wrist bones through idle, run and fire. The top row shows the trigger hand and the bottom row shows the supporting hand. The opposite camera on the firing frame checks the wrap around the fore-end. The L0 and L1 hands have individual digits, while L2 and L3 retain a simplified grasp silhouette. The wrist ring, closed edge counts and hand extents are checked on each mesh. The checks do not certify that all fingers remain clear of the stock in every frame. The trigger hand moves during the existing reload.

Updated geometry by country and level, in vertices, triangles and bytes

```
am 0 8171 13076 470720
am 1 3726 5188 210032
am 2 2066 2487 114144
am 3 1025 982 55148
cn 0 11204 13663 619806
cn 1 5329 5499 288822
cn 2 3192 2739 169686
cn 3 1601 1458 85632
ja 0 4087 5952 231964
ja 1 2839 3580 157828
ja 2 1911 2094 104368
ja 3 1070 955 57164
```

### Remaining five infantry grips

The stock0 sheets follow the trigger and support wrists for every rig, including reversed bone order for Germany and Britain. German, British, Soviet and generic hands wrap their respective stocks and have 420, 118, 28 and 14 faces per hand in order of increasing distance. The French support palm has a localized contact adjustment with edge-length regularization. Its original finger topology and trigger hand are retained. Wrist and edge checks detect gaps or unsealed surfaces but do not rule out every contact overlap.

Updated country, level, vertices, triangles and bytes

```
de 0 5660 8473 322612
de 1 4025 5554 226616
de 2 2209 2739 122560
de 3 1151 1171 62368
gb 0 8102 13241 468396
gb 1 3696 5364 209648
gb 2 1962 2597 109812
gb 3 964 1251 53832
ru 0 9686 13346 545060
ru 1 4875 5423 266592
ru 2 2911 2668 155792
ru 3 1186 1123 63720
fr 0 15297 23238 873740
fr 1 6281 10145 362412
fr 2 3023 4378 171428
fr 3 1492 2076 84128
* 0 9609 12599 536880
* 1 4982 5197 270372
* 2 3040 2605 161604
* 3 1324 1241 71052
```

### Continuous palm, finger webs and rounded grips (Grip10)

For seven rigs the near and middle distance meshes have one connected hand surface per wrist. Each surface follows the previously fitted grip and blends the metacarpal arch, heel, thumb pad and digits. The wrist landmark lies inside the rounded heel. The QA check measures its winding number, edge pairing and Euler characteristic. The two coarsest meshes retain the existing wrist rings and silhouettes. The French meshes keep their original UVs and topology at every level with localized corrections for self-crossings.

The offline check tested strict edge crossings on the rebuilt hands after welding UV seams. This does not certify separation between a hand and the gun or sleeve. Use stock0 to compare the trigger and support hands at idle, in stride and when firing.

Geometry by country, level, vertices, triangles and bytes

```
de 0 5640 8473 321652
de 1 4005 5554 225656
de 2 2209 2739 122560
de 3 1151 1171 62368
gb 0 8082 13241 467436
gb 1 3676 5364 208688
gb 2 1962 2597 109812
gb 3 964 1251 53832
ru 0 9666 13346 544100
ru 1 4855 5423 265632
ru 2 2911 2668 155792
ru 3 1186 1123 63720
fr 0 15297 23238 873740
fr 1 6281 10145 362412
fr 2 3023 4378 171428
fr 3 1492 2076 84128
* 0 9589 12599 535920
* 1 4962 5197 269412
* 2 3040 2605 161604
* 3 1324 1241 71052
am 0 8151 13076 469760
am 1 3706 5188 209072
am 2 2066 2487 114144
am 3 1025 982 55148
cn 0 11184 13663 618846
cn 1 5309 5499 287862
cn 2 3192 2739 169686
cn 3 1601 1458 85632
ja 0 4067 5952 231004
ja 1 2819 3580 156868
ja 2 1911 2094 104368
ja 3 1070 955 57164
```
