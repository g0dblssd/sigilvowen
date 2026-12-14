"""Assemble, bake, rig, animate and export one model."""
import os

import bpy

from swlib import core, rig

from . import bake

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "models", "sigilwoven")


def _lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def _remap(part):
    """Map the material names of the shared primitive builders onto baker materials."""
    m = part.material
    if m.startswith("glow_"):
        return m
    col = part.colours[0] if part.colours else (.2, .2, .2)
    r, g, b = bake.linear_to_srgb(__import__("numpy").array(col))
    if m == "metal":
        if r > b * 1.45 and r > .3:
            return "gold"
        return "iron" if _lum((r, g, b)) < .27 else "plate"
    if m == "matte":
        if r > .5 and abs(r - g) < .1 and g > b:
            return "linen"
        if .24 < r < .36 and .18 < g < .26 and b < .18:
            return "wood"
        return "leather"
    return m


def build(name, spec):
    paint = spec.get("paint")
    char = spec.get("char")
    model = spec.get("model") or char.m
    if char:
        char.finalize()
    skel = spec.get("skel") or (char.skel if char else None)
    height = spec.get("height") or (char.H if char else 1.6)
    for part in model.parts:
        part.material = _remap(part)
    obj, data = bake.build_object(name, model.parts)
    os.makedirs(os.path.join(OUT, "textures"), exist_ok=True)
    bake.bake(obj, data, os.path.join(OUT, "textures"), name, spec.get("size", 1024), paint, height,
              spec.get("grime", 1.0), spec.get("seed", getattr(char, "seed", 1)))
    if skel:
        arm = skel.build(name)
        rig.bind(obj, arm)
        rig.animate(arm, skel, spec["clips"], spec.get("base"))
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, export_apply=False, export_vertex_color="NONE",
        export_normals=True, export_texcoords=True, export_animations=bool(skel), export_animation_mode="NLA_TRACKS",
        export_force_sampling=True, export_optimize_animation_size=True, export_skins=bool(skel), export_morph=False,
        export_cameras=False, export_lights=False)
    print(f"BUILT {name}: {core.tri_count(obj)} tris, {os.path.getsize(path) // 1024} KiB")
