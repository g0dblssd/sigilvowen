"""Mesh primitives, vertex-colour baking and GLB export.

Conventions: Blender Z-up, models face -Y (becomes +Z in Godot), the
character's right hand is on -X, feet rest on z = 0, units are metres.
"""
import math
import random

import bpy  # must be imported before bmesh/mathutils
import bmesh
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

V = Vector
TAU = math.pi * 2.0


def srgb(hex_colour):
    """'#rrggbb' to a linear RGB tuple."""
    h = hex_colour.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def blend(a, b, t):
    """Blend two weight dictionaries."""
    out = {}
    for k, v in a.items():
        out[k] = out.get(k, 0) + v * (1 - t)
    for k, v in b.items():
        out[k] = out.get(k, 0) + v * t
    return out


class Part:
    def __init__(self, verts, faces, weights, colour, material, double=False):
        self.verts = [V(v) for v in verts]
        self.faces = [tuple(f) for f in faces]
        if isinstance(weights, str):
            weights = [{weights: 1.0}] * len(self.verts)
        elif isinstance(weights, dict):
            weights = [weights] * len(self.verts)
        elif callable(weights):
            weights = [weights(v) for v in self.verts]
        self.weights = list(weights)
        if isinstance(colour, str):
            colour = [srgb(colour)] * len(self.verts)
        elif callable(colour):
            colour = [colour(v) for v in self.verts]
        elif isinstance(colour, tuple) and isinstance(colour[0], (int, float)):
            colour = [colour] * len(self.verts)
        self.colours = list(colour)
        self.material = material
        self.double = double

    def move(self, offset):
        o = V(offset)
        self.verts = [v + o for v in self.verts]
        return self

    def xform(self, matrix, pivot=(0, 0, 0)):
        p = V(pivot)
        self.verts = [matrix @ (v - p) + p for v in self.verts]
        return self

    def rot(self, axis, degrees, pivot=(0, 0, 0)):
        return self.xform(Matrix.Rotation(math.radians(degrees), 3, axis), pivot)

    def mirrored(self, rename=True):
        """Copy mirrored over X, swapping .L/.R bone names."""
        def swap(w):
            if not rename:
                return dict(w)
            out = {}
            for k, v in w.items():
                if k.endswith(".L"):
                    k = k[:-2] + ".R"
                elif k.endswith(".R"):
                    k = k[:-2] + ".L"
                out[k] = v
            return out
        return Part([V((-v.x, v.y, v.z)) for v in self.verts],
                    [tuple(reversed(f)) for f in self.faces],
                    [swap(w) for w in self.weights], self.colours, self.material, self.double)


class Model:
    def __init__(self, name, seed=1):
        self.name = name
        self.parts = []
        self.rng = random.Random(seed)

    def add(self, *parts):
        for p in parts:
            if isinstance(p, (list, tuple)):
                self.add(*p)
            elif p is not None:
                self.parts.append(p)
        return parts[0] if len(parts) == 1 else parts

    def both(self, part):
        """Add a part and its mirror image."""
        return self.add(part, part.mirrored())


# --------------------------------------------------------------- primitives

def _frame(tangent):
    t = tangent.normalized()
    ref = V((1, 0, 0))
    u = ref - t * ref.dot(t)
    if u.length < 0.2:
        ref = V((0, 1, 0))
        u = ref - t * ref.dot(t)
    u.normalize()
    return u, t.cross(u)


def loft(rings, seg=10, mat="matte", colour="#777777", weights="root", arc=None,
         cap=(True, True), double=False, jitter=0.0, rng=None):
    """Skin a list of rings. Each ring: (centre, rx, ry[, weights[, colour[, squareness]]]).

    arc=(a0, a1) in degrees (0 = front, 90 = character's left) makes an open shell.
    """
    verts, faces, ws, cs = [], [], [], []
    centres = [V(r[0]) for r in rings]
    full = arc is None
    n = seg if full else seg + 1
    for i, ring in enumerate(rings):
        c, rx, ry = V(ring[0]), ring[1], ring[2]
        w = ring[3] if len(ring) > 3 and ring[3] is not None else weights
        col = ring[4] if len(ring) > 4 and ring[4] is not None else colour
        square = ring[5] if len(ring) > 5 else 1.0
        tan = centres[min(i + 1, len(centres) - 1)] - centres[max(i - 1, 0)]
        if tan.length < 1e-6:
            tan = V((0, 0, 1))
        u, v = _frame(tan)
        for k in range(n):
            a = (TAU * k / seg) if full else math.radians(lerp(arc[0], arc[1], k / seg))
            s, co = math.sin(a), -math.cos(a)
            if square != 1.0:
                s = math.copysign(abs(s) ** square, s)
                co = math.copysign(abs(co) ** square, co)
            p = c + u * (rx * s) + v * (ry * co)
            if jitter and rng:
                p += V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * jitter
            verts.append(p)
            ws.append(w(p) if callable(w) else ({w: 1.0} if isinstance(w, str) else w))
            cs.append(srgb(col) if isinstance(col, str) else (col(p) if callable(col) else col))
    for i in range(len(rings) - 1):
        for k in range(seg):
            a = i * n + k
            b = i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    if full:
        if cap[0]:
            faces.append(tuple(range(n))[::-1])
        if cap[1]:
            faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    return Part(verts, faces, ws, cs, mat, double)


def tube(points, radii, seg=8, mat="matte", colour="#777777", weights="root", cap=(True, True), flat=1.0):
    """Tube along points; radii is a number or list. flat scales the second axis."""
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(points)
    return loft([(p, r, r * flat) for p, r in zip(points, radii)], seg, mat, colour, weights, cap=cap)


def bezier(p0, p1, p2, p3, n):
    p0, p1, p2, p3 = V(p0), V(p1), V(p2), V(p3)
    out = []
    for i in range(n + 1):
        t = i / n
        s = 1 - t
        out.append(p0 * s ** 3 + p1 * 3 * s * s * t + p2 * 3 * s * t * t + p3 * t ** 3)
    return out


def horn(points, r0, colour="#9a8d76", weights="head", mat="matte", seg=6):
    n = len(points)
    return tube(points, [r0 * (1 - 0.92 * i / (n - 1)) for i in range(n)], seg, mat, colour, weights)


def surface(fn, nu, nv, mat="cloth", colour="#555555", weights="root", double=True, closed_u=False):
    """Grid surface from fn(u, v) with u, v in [0, 1]."""
    cols = nu if closed_u else nu + 1
    verts = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(cols)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * cols + i
            b = j * cols + (i + 1) % cols
            faces.append((a, b, b + cols, a + cols))
    return Part(verts, faces, weights, colour, mat, double)


def shell(fn, nu, nv, thickness, mat="metal", colour="#666666", weights="root", rim=None, closed_u=False):
    """Thick surface (armour plate / shield) with a stitched rim."""
    cols = nu if closed_u else nu + 1
    front = [V(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(cols)]
    normals = [V((0, 0, 0)) for _ in front]
    quads = []
    for j in range(nv):
        for i in range(nu):
            a = j * cols + i
            b = j * cols + (i + 1) % cols
            q = (a, b, b + cols, a + cols)
            quads.append(q)
            nrm = (front[q[2]] - front[q[0]]).cross(front[q[3]] - front[q[1]])
            for k in q:
                normals[k] += nrm
    back = [p - (n.normalized() if n.length > 1e-9 else V((0, 0, 0))) * thickness for p, n in zip(front, normals)]
    off = len(front)
    faces = list(quads) + [tuple(off + k for k in reversed(q)) for q in quads]
    border = [(i, i + 1) for i in range(cols - 1)]
    if closed_u:
        border.append((cols - 1, 0))
    top = nv * cols
    border += [(top + (i + 1), top + i) for i in range(cols - 1)]
    if closed_u:
        border.append((top, top + cols - 1))
    else:
        border += [((j + 1) * cols, j * cols) for j in range(nv)]
        border += [(j * cols + cols - 1, (j + 1) * cols + cols - 1) for j in range(nv)]
    faces += [(b, a, a + off, b + off) for a, b in border]
    p = Part(front + back, faces, weights, colour, mat)
    if rim:
        col = srgb(rim)
        for j in range(nv + 1):
            for i in range(cols):
                edge = j in (0, nv) or (not closed_u and i in (0, cols - 1))
                if edge:
                    p.colours[j * cols + i] = col
                    p.colours[off + j * cols + i] = col
    return p


def blade(base, direction, side, stations, thickness, colour="#8a8f96", weights="hand.R",
          mat="metal", edge="#c3c8cc", spine=None):
    """Diamond-section blade. stations: list of (distance, width_left, width_right)."""
    base, d, s = V(base), V(direction).normalized(), V(side)
    s = (s - d * s.dot(d)).normalized()
    nrm = d.cross(s).normalized()
    verts, cols, faces = [], [], []
    for i, (dist, wl, wr) in enumerate(stations):
        c = base + d * dist
        t = thickness * (1.0 if i < len(stations) - 1 else 0.15)
        verts += [c - s * wl, c + nrm * t, c + s * wr, c - nrm * t]
        e, m = srgb(edge), srgb(spine or colour)
        cols += [e, m, e, m]
    for i in range(len(stations) - 1):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append((0, 3, 2, 1))
    last = (len(stations) - 1) * 4
    faces.append((last, last + 1, last + 2, last + 3))
    p = Part(verts, faces, weights, cols, mat)
    p.flat = True
    return p


def extrude(outline, origin, ax_u, ax_v, thickness, colour="#777777", weights="root", mat="metal", inset=0.0, edge=None):
    """Extrude a 2D polygon (u, v) lying on the plane (ax_u, ax_v), with chamfered sides."""
    o, u, v = V(origin), V(ax_u).normalized(), V(ax_v).normalized()
    n = u.cross(v).normalized()
    cu = sum(p[0] for p in outline) / len(outline)
    cv = sum(p[1] for p in outline) / len(outline)
    mid = [o + u * a + v * b for a, b in outline]
    face = [o + u * lerp(a, cu, inset) + v * lerp(b, cv, inset) for a, b in outline]
    k = len(outline)
    verts = [p + n * thickness / 2 for p in face] + mid + [p - n * thickness / 2 for p in face]
    faces = [tuple(range(k)), tuple(range(2 * k, 3 * k))[::-1]]
    for ring in (0, 1):
        for i in range(k):
            j = (i + 1) % k
            faces.append((ring * k + j, ring * k + i, (ring + 1) * k + i, (ring + 1) * k + j))
    cols = [srgb(colour)] * (3 * k)
    if edge:
        cols[k:2 * k] = [srgb(edge)] * k
    p = Part(verts, faces, weights, cols, mat)
    p.flat = True
    return p


def box(centre, size, colour="#666666", weights="root", mat="matte", bevel=0.02, taper=1.0, jitter=0.0, rng=None):
    """Bevelled (chamfered) box; taper scales the top."""
    sx, sy, sz = (s / 2 for s in size)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    for v in bm.verts:
        t = taper if v.co.z > 0 else 1.0
        v.co = V((v.co.x * sx * t, v.co.y * sy * t, v.co.z * sz))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(sx, sy, sz) * 0.8),
                        segments=1, affect="EDGES", profile=0.5)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    verts = [v.co + V(centre) for v in bm.verts]
    if jitter and rng:
        verts = [p + V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * jitter for p in verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    p = Part(verts, faces, weights, colour, mat)
    p.flat = True
    return p


def ball(centre, radius, colour="#777777", weights="root", mat="matte", sub=2, scale=(1, 1, 1), jitter=0.0, rng=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=radius)
    bm.verts.index_update()
    verts = []
    for v in bm.verts:
        p = V((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
        if jitter and rng:
            p *= 1 + rng.uniform(-jitter, jitter)
        verts.append(p + V(centre))
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return Part(verts, faces, weights, colour, mat)


def ring_band(centre, radius, width, height, colour="#777777", weights="root", mat="metal", seg=16, axis="Z", squash=1.0):
    """Closed band with rectangular section (belts, bracelets, hoops)."""
    pts = [(radius + width, -height / 2), (radius + width, height / 2), (radius, height / 2), (radius, -height / 2)]
    verts, faces = [], []
    for i in range(seg):
        a = TAU * i / seg
        for r, z in pts:
            verts.append(V((math.sin(a) * r, -math.cos(a) * r * squash, z)))
    for i in range(seg):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            c = ((i + 1) % seg) * 4
            faces.append((a, b, c + (k + 1) % 4, c + k))
    p = Part(verts, faces, weights, colour, mat)
    p.flat = True
    if axis == "X":
        p.rot("Y", 90)
    elif axis == "Y":
        p.rot("X", 90)
    return p.move(centre)


# --------------------------------------------------------------- assembly

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


_MATERIALS = {
    "matte": dict(rough=0.86, metal=0.0),
    "cloth": dict(rough=0.95, metal=0.0, double=True),
    "metal": dict(rough=0.42, metal=0.62),
    "bone": dict(rough=0.65, metal=0.0),
    "skin": dict(rough=0.66, metal=0.0),
    "stone": dict(rough=0.93, metal=0.0),
}


def material(name):
    key = "sw_" + name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if name.startswith("glow_"):
        col = srgb(name[5:]) + (1.0,)
        bsdf.inputs["Base Color"].default_value = (col[0] * 0.3, col[1] * 0.3, col[2] * 0.3, 1)
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = 2.5
        m.use_backface_culling = True
        return m
    spec = _MATERIALS[name]
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = spec["rough"]
    bsdf.inputs["Metallic"].default_value = spec["metal"]
    m.use_backface_culling = not spec.get("double", False)
    return m


def _recalc(part):
    """Make winding consistent and outward."""
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in part.verts]
    bm.verts.index_update()
    made = []
    for f in part.faces:
        try:
            made.append(bm.faces.new([vs[i] for i in f]))
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=made)
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return faces


def build_object(model, ao_dist=0.3, ao_strength=0.7, rays=20, height_shade=1.3, sharp_angle=42.0,
                 noise_amount=1.0):
    """Join all parts into one mesh object with baked vertex colours."""
    verts, faces, fmat, fflat, weights, colours, vmat = [], [], [], [], [], [], []
    mats = []
    for part in model.parts:
        if part.material not in mats:
            mats.append(part.material)
        off = len(verts)
        for f in _recalc(part):
            faces.append([off + i for i in f])
            fmat.append(mats.index(part.material))
            fflat.append(getattr(part, "flat", False))
        verts += part.verts
        weights += part.weights
        colours += part.colours
        vmat += [part.material] * len(part.verts)

    mesh = bpy.data.meshes.new(model.name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for name in mats:
        mesh.materials.append(material(name))
    for poly, mi, flat in zip(mesh.polygons, fmat, fflat):
        poly.material_index = mi
        poly.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    limit = math.radians(sharp_angle)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            flat = fflat[e.link_faces[0].index]
            ang = e.calc_face_angle(0)
            e.smooth = ang < (math.radians(25) if flat else limit)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    # Bake ambient occlusion, grime and wear into the vertex colours.
    tree = BVHTree.FromPolygons(verts, faces)
    normals = [V(n.vector) for n in mesh.vertex_normals]
    rng = random.Random(7)
    dirs = []
    while len(dirs) < rays:
        d = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if 0.05 < d.length <= 1:
            dirs.append(d.normalized())
    final = []
    for i, p in enumerate(verts):
        n = normals[i]
        hits = 0.0
        total = 0.0
        origin = p + n * 0.006
        for d in dirs:
            dot = d.dot(n)
            if dot < 0:
                d = -d
                dot = -dot
            total += dot
            hit = tree.ray_cast(origin, d, ao_dist)
            if hit[0] is not None:
                hits += dot * (1.0 - 0.5 * hit[3] / ao_dist)
        ao = 1.0 - ao_strength * (hits / max(total, 1e-6))
        c = V(colours[i])
        big = noise.noise(p * 5.5 + V((3.1, 7.7, 1.3)))
        fine = noise.noise(p * 23.0)
        f = 1.0 + noise_amount * (0.28 * big + 0.16 * fine) * (0.25 if vmat[i] == "skin" else 1.0)
        if vmat[i] == "metal" and fine > 0.28 and noise_amount:
            f *= 1.35                                     # scratched highlights
        if height_shade:
            f *= lerp(0.62, 1.0, smooth(p.z / height_shade))  # mud near the ground
        f *= 0.9 + 0.22 * max(n.z, 0.0)                   # sky light for the top-down camera
        c = c * (ao * f)
        if vmat[i] in ("metal", "stone") and big < -0.22 and noise_amount:
            c = c.lerp(V((c.x * 1.25, c.y * 0.85, c.z * 0.65)), 0.6)  # rust / damp stains
        final.append((max(0, c.x), max(0, c.y), max(0, c.z), 1.0))

    # Box-projected UVs from the rest pose drive the shared detail textures in game.
    uv = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        n = poly.normal
        axis = max(range(3), key=lambda a: abs(n[a]))
        a, b_ = ((1, 2), (0, 2), (0, 1))[axis]
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = (co[a] * 2.0, co[b_] * 2.0)

    attr = mesh.color_attributes.new("Col", "BYTE_COLOR", "POINT")
    for i, c in enumerate(final):
        attr.data[i].color = c
    mesh.color_attributes.active_color = attr

    obj = bpy.data.objects.new(model.name, mesh)
    bpy.context.collection.objects.link(obj)

    groups = {}
    for i, w in enumerate(weights):
        total = sum(w.values()) or 1.0
        for bone, value in w.items():
            if value <= 0.001:
                continue
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=bone)
            groups[bone].add([i], value / total, "REPLACE")
    return obj


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def export_glb(path, animated):
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_vertex_color="MATERIAL",
        export_normals=True,
        export_texcoords=True,
        export_animations=animated,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=True,
        export_optimize_animation_size=True,
        export_skins=animated,
        export_morph=False,
        export_cameras=False,
        export_lights=False,
    )
