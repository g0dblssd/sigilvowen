# 3D assets and textures

Character models are assembled by the scripts in `tools/blender/` from the CC0 sources below
plus original procedural geometry. No third-party game assets are used.

## MakeHuman / MPFB2 data (CC0 1.0)

https://github.com/makehumancommunity/mpfb2, `src/mpfb/data` (see its `LICENSE.ASSETS.md`):

- base mesh `3dobjs/base.obj` (hm08), including eye helpers and UV layout
- morph targets under `targets/`
- `rigs/standard/rig.game_engine.json` and `weights.game_engine.json`
- paint masks `textures/mpfb_{face,lips,eyelids,ears,fingernails}.jpg`

Only these data files are used. MPFB's GPL code is not included or derived from.

## ambientCG materials (CC0 1.0), https://ambientcg.com

1K-JPG sets, projected and baked into each model's atlas:
Metal038, Metal046B, Rust004, Chainmail001, Leather037, Leather026, Fabric030, Fabric062,
Wood049, Rock030, Rock051.
