# Infantry motion regression

Run `bash probe.sh` with Node, Python and Chrome on Linux. The two sets of production JavaScript and sample vertices come from installed WC2 Anatomy and motion overlays. To refresh either set use `python3 extract.py /path/to/assets after` or replace after with before. The exporter uses the leading WS2B part of every infantry mesh. No APK or texture is included.

The gait test measures the horizontal heading of the principal boot axis estimated from LOD0 relative to model forward on flat terrain. It also checks pitch, joint continuity and segment symmetry. Elbow-to-grip includes the palm. The WebGL2 test executes the original skinning shader in Chrome on eight sampled limb vertices per model and detail tier across five poses per version and compares transform feedback to independent CPU skinning. This is a sampled GPU regression, not a device benchmark.
