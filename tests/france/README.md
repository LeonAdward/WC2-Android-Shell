# French infantry render regression

[Download the cumulative overlay](overlay.zip). Use the unpacked WC2 Babylon 7 GUI game assets as the base. Back up the original files and merge the archive at the parent of assets. This is a resource update for a build, not an installer for a signed APK.

The branch workflow installs the archive over the two original texture fixtures. It checks the engine hash, mesh topology, pose and damage timing. It then renders the installed WS2B meshes in Chrome with Babylon.js and the game skinning shader. Download france-render from the workflow run to inspect the nine PNGs. The close-ups deliberately magnify distant levels of detail to expose missing fingers. The two distant levels use the runtime's static palette. This harness does not measure Android frame times.

The rebuild0 sheet shows the new French uniform at rest, running and aiming from two sides. Both coat panels use the original fabric atlas. The front bends with the leading thigh and the rear moves on two auxiliary bones. The French variant also changes helmet scale, shoulder profile, low ready position, running lean and foot roll.

The stride test samples the actual boot vertices at 101 points on flat ground. It applies the running palette to all four meshes offline to check skin weights. Only the two nearest levels animate in the game.

The drape0 sheet shows six points in the run. The coat panels now open to each side as the soldier accelerates. Their lift follows the corresponding knee. The lower front edges are less tightly bound to the thighs.

The cloth test skins the installed geometry with the game pose function. It checks 385 flat-ground poses per mesh, covering idle, running, walking and nine intermediate run blends. It tests the panel triangles against the upper trouser and knee region for strict crossings. Coplanar contact, terrain slopes and fabric self-contact are outside this test.

The fit0 and fit1 sheets inspect the new French sleeves and trousers in idle, run and firing poses. The sleeve checks weld matching positions across UV seams, require two incident faces per upper sleeve edge and reject collapsed texture triangles on each forearm. The hands, rifle and runtime scripts are unchanged from the previous overlay.
