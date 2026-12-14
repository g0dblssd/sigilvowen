"""Generate every Sigilwoven model as GLB.

    python3 tools/blender/build_models.py            # everything
    python3 tools/blender/build_models.py hero_templar enemy_ghoul
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "..", "..", "assets", "models", "sigilwoven")

from swlib import core, rig                      # noqa: E402
from swlib import heroes, enemies, npcs, creatures, props  # noqa: E402

REGISTRY = {}
for module in (heroes, enemies, npcs, creatures, props):
    REGISTRY.update(module.MODELS)


def build(name):
    core.reset_scene()
    spec = REGISTRY[name]()
    model = spec["model"]
    skel = spec.get("skel")
    opts = spec.get("bake", {})
    obj = core.build_object(model, **opts)
    if skel:
        arm = skel.build(name)
        rig.bind(obj, arm)
        rig.animate(arm, skel, spec["clips"], spec.get("base"))
    path = os.path.join(OUT, name + ".glb")
    core.export_glb(path, bool(skel))
    print(f"BUILT {name}: {core.tri_count(obj)} tris, {os.path.getsize(path) // 1024} KiB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in (sys.argv[1:] or sorted(REGISTRY)):
        build(name)
