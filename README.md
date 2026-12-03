# MHGU Skin Lab

Private test repo for building MHGU skin mods with GitHub Actions.

Pipeline under test:

1. Install Blender 3.0.1 on the runner.
2. Load Daozaa/MT_Framework_Tools (MIT).
3. Import one armor `.arc` (round-trip check).
4. Export it back and upload the result as an artifact.

Next step after a green run: import an MMD (PMX) model, rig it to the
imported MHGU body, export a new `.arc`.

No game files or credentials are stored here. Test asset is a single
modded armor arc used only to validate the toolchain.
