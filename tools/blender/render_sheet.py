"""Render a contact sheet of the exported GLBs (Cycles on the CPU).

    python3 tools/blender/render_sheet.py out.png name [name:Clip:fraction ...] [--cols 6] [--view front|game|side]
"""
import math
import os
import sys
import tempfile

import bpy
from mathutils import Vector
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "..", "..", "assets", "models", "sigilwoven")


def setup(width, height, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.resolution_x, sc.render.resolution_y = width, height
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.16, 0.17, 0.21, 1)
    bg.inputs[1].default_value = 1.0
    for energy, rot, col in ((3.6, (45, 0, -35), (1, 0.93, 0.83)), (1.0, (60, 0, 70), (0.6, 0.7, 1.0)),
                             (2.2, (-55, 0, 25), (0.55, 0.7, 1.0))):
        light = bpy.data.lights.new("s", "SUN")
        light.energy, light.color = energy, col
        ob = bpy.data.objects.new("s", light)
        ob.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(ob)
    mesh = bpy.data.meshes.new("floor")
    mesh.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
    floor = bpy.data.objects.new("floor", mesh)
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.085, 0.082, 0.078, 1)
    b.inputs["Roughness"].default_value = 0.9
    mesh.materials.append(m)
    sc.collection.objects.link(floor)
    return sc


def textured(m, name):
    """Wire the baked albedo/normal/ORM maps the game uses into a preview material."""
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def tex(suffix, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(MODELS, "textures", f"{name}_{suffix}.jpg"))
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        return n

    nt.links.new(tex("albedo", False).outputs["Color"], bsdf.inputs["Base Color"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex("normal", True).outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex("orm", True).outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])


def shoot(spec, view, size, samples, path):
    parts = spec.split(":")
    name = parts[0]
    sc = setup(size[0], size[1], samples)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb"))
    objs = [o for o in sc.collection.all_objects if o.type in ("MESH", "ARMATURE") and o.name != "floor"]
    arm = next((o for o in objs if o.type == "ARMATURE"), None)
    for m in bpy.data.materials:
        if m.name.startswith("sw_atlas"):
            textured(m, name)
    if arm and arm.animation_data:
        for t in arm.animation_data.nla_tracks:
            t.mute = True
        clip = parts[1] if len(parts) > 1 else "Idle"
        frac = float(parts[2]) if len(parts) > 2 else 0.0
        action = bpy.data.actions.get(clip) or next((a for a in bpy.data.actions if a.name.startswith(clip)), None)
        if action:
            arm.animation_data.action = action
            if getattr(arm.animation_data, "action_suitable_slots", None):
                arm.animation_data.action_slot = arm.animation_data.action_suitable_slots[0]
            a, b = action.frame_range
            sc.frame_set(int(round(a + (b - a) * frac)))
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        if o.type != "MESH" or o.name.startswith("Ico"):
            continue
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        pts += [ev.matrix_world @ v.co for v in me.vertices]
        ev.to_mesh_clear()
    for o in objs:
        if o.name.startswith("Ico"):
            o.hide_render = True
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    if view in ("face", "bust"):
        cut = hi.z - (hi.z - lo.z) * (0.17 if view == "face" else 0.45)
        pts = [p for p in pts if p.z > cut and abs(p.x) < (0.16 if view == "face" else 0.5) and abs(p.y) < 0.3]
        lo = Vector([min(p[i] for p in pts) for i in range(3)])
        hi = Vector([max(p[i] for p in pts) for i in range(3)])
    centre = (lo + hi) / 2
    az, el = {"front": (28, 12), "game": (28, 50), "side": (90, 8), "back": (180, 30), "face": (0, 6), "bust": (22, 8)}[view]
    az, el = math.radians(az), math.radians(el)
    direction = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam = bpy.data.cameras.new("c")
    cam.type = "ORTHO"
    ob = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(ob)
    ob.location = centre + direction * 20
    ob.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    sc.camera = ob
    inv = ob.rotation_euler.to_matrix().inverted()
    local = [inv @ (p - centre) for p in pts]
    w = max(p.x for p in local) - min(p.x for p in local)
    h = max(p.y for p in local) - min(p.y for p in local)
    mid = Vector(((max(p.x for p in local) + min(p.x for p in local)) / 2, (max(p.y for p in local) + min(p.y for p in local)) / 2, 0))
    ob.location += ob.rotation_euler.to_matrix() @ mid
    aspect = size[0] / size[1]
    cam.ortho_scale = max(w / min(aspect, 1), h * max(aspect, 1)) * 1.08
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[1:]
    opts = {"--cols": "6", "--view": "front", "--w": "360", "--h": "440", "--samples": "16"}
    rest = []
    i = 0
    while i < len(args):
        if args[i] in opts:
            opts[args[i]] = args[i + 1]
            i += 2
        else:
            rest.append(args[i])
            i += 1
    out, specs = rest[0], rest[1:]
    size = (int(opts["--w"]), int(opts["--h"]))
    cols = min(int(opts["--cols"]), len(specs))
    rows = (len(specs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * size[0], rows * size[1]), (20, 20, 22))
    with tempfile.TemporaryDirectory() as tmp:
        for n, spec in enumerate(specs):
            view = opts["--view"]
            if "@" in spec:
                spec, view = spec.split("@")
            path = os.path.join(tmp, f"{n}.png")
            shoot(spec, view, size, int(opts["--samples"]), path)
            tile = Image.open(path).convert("RGB")
            ImageDraw.Draw(tile).text((8, 6), spec, fill=(235, 225, 200))
            sheet.paste(tile, ((n % cols) * size[0], (n // cols) * size[1]))
    sheet.save(out)


if __name__ == "__main__":
    main()
