# French infantry render regression

[Download the cumulative overlay](overlay.zip). Use the unpacked WC2 Babylon 7 GUI game assets as the base. Back up the original files and merge the archive at the parent of assets. This is a resource update for a build, not an installer for a signed APK.

The branch workflow installs the archive over the two original texture fixtures. It checks the engine hash, mesh topology, pose and damage timing. It then renders the installed WS2B meshes in Chrome with Babylon.js and the game skinning shader. Download france-render from the workflow run to inspect the five PNGs. The close-ups deliberately magnify distant levels of detail to expose missing fingers. The two distant levels use the runtime's static palette. This harness does not measure Android frame times.
