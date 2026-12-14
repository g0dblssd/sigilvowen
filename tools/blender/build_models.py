"""Generate every Sigilwoven character model (GLB plus baked PBR textures).

    python3 tools/blender/build_models.py            # everything
    python3 tools/blender/build_models.py hero_templar enemy_ghoul

Needs bpy, numpy, scipy, scikit-image and Pillow, the CC0 MakeHuman data from
https://github.com/makehumancommunity/mpfb2 (SW_MPFB=<checkout>/src/mpfb/data) and
CC0 ambientCG materials, which are downloaded into SW_CC0_CACHE on first use.
"""
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from swlib import core                           # noqa: E402
from swreal import build                         # noqa: E402

REGISTRY = {}
for module in ("heroes", "enemies", "npcs", "creatures", "props"):
    try:
        REGISTRY.update(importlib.import_module("swreal." + module).MODELS)
    except ModuleNotFoundError as e:
        if e.name != "swreal." + module:
            raise


if __name__ == "__main__":
    for name in (sys.argv[1:] or sorted(REGISTRY)):
        t = time.time()
        core.reset_scene()
        build.build(name, REGISTRY[name]())
        print(f"  {time.time() - t:.1f}s", flush=True)
