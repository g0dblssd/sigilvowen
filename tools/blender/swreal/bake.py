"""Join the parts of a character, unwrap them into one atlas and bake PBR albedo, normal and
ORM textures: tiling CC0 maps projected triplanar, plus painted skin, dirt, wear and occlusion."""
import math
import os
import random

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from scipy import ndimage

from . import tex


def linear_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - .055)


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def build_object(name, parts, paint=None, texel_boost=None):
    """One mesh object; returns (object, per-vertex data dict)."""
    verts, faces, fmat, fflat, weights, tint, vmat = [], [], [], [], [], [], []
    spans = []
    for part in parts:
        off = len(verts)
        fs = _recalc(part)
        faces += [[off + i for i in f] for f in fs]
        fmat += [part.material] * len(fs)
        fflat += [getattr(part, "flat", False)] * len(fs)
        verts += [Vector(v) for v in part.verts]
        weights += part.weights
        tint += [tuple(c) for c in part.colours]
        vmat += [part.material] * len(part.verts)
        spans.append((off, len(verts), getattr(part, "texels", None) or (2.2 if part.material in ("skin", "eye") and getattr(part, "head", False) else 1.0)))

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    slots = ["sw_atlas"] + sorted({m for m in fmat if m.startswith("glow_")})
    for slot in slots:
        mesh.materials.append(_material(slot))
    for poly, m, flat in zip(mesh.polygons, fmat, fflat):
        poly.material_index = slots.index(m) if m.startswith("glow_") else 0
        poly.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    for e in bm.edges:
        if len(e.link_faces) == 2:
            flat = fflat[e.link_faces[0].index]
            e.smooth = e.calc_face_angle(0) < math.radians(28 if flat else 55)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    # Unwrap with more texels for faces: enlarge those parts while projecting.
    original = np.empty(len(verts) * 3)
    mesh.vertices.foreach_get("co", original)
    scaled = original.reshape(-1, 3).copy()
    for n, (a, b, boost) in enumerate(spans):
        if boost != 1.0 and b > a:
            c = scaled[a:b].mean(0)
            scaled[a:b] = (scaled[a:b] - c) * boost + c + [0, 0, 0]
    mesh.vertices.foreach_set("co", scaled.ravel())
    mesh.update()
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris(quad_method="BEAUTY")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0, area_weight=0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=.0025, margin_method="FRACTION", shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)
    mesh.vertices.foreach_set("co", original)
    mesh.update()

    groups = {}
    for i, w in enumerate(weights):
        total = sum(w.values()) or 1.0
        for bone, value in w.items():
            if value / total <= .004:
                continue
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=bone)
            groups[bone].add([i], value / total, "REPLACE")

    data = {"tint": linear_to_srgb(np.array(tint, np.float32)).astype(np.float32),
            "mats": vmat}
    return obj, data


def _recalc(part):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in part.verts]
    bm.verts.index_update()
    made = []
    for f in part.faces:
        try:
            made.append(bm.faces.new([vs[i] for i in f]))
        except ValueError:
            pass
    if not getattr(part, "keep_winding", False):
        bmesh.ops.recalc_face_normals(bm, faces=made)
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return faces


def _material(slot):
    if slot in bpy.data.materials:
        return bpy.data.materials[slot]
    m = bpy.data.materials.new("sw_" + slot if slot.startswith("glow_") else slot)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if slot.startswith("glow_"):
        h = slot[5:]
        col = tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)
        bsdf.inputs["Base Color"].default_value = (col[0] * .15, col[1] * .15, col[2] * .15, 1)
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = 1.1
    else:
        bsdf.inputs["Roughness"].default_value = .7
    m.use_backface_culling = False
    return m


def _vertex_ao(obj, rays=24, dist=.22):
    mesh = obj.data
    verts = [v.co.copy() for v in mesh.vertices]
    tree = BVHTree.FromPolygons(verts, [list(p.vertices) for p in mesh.polygons])
    normals = [Vector(n.vector) for n in mesh.vertex_normals]
    rng = random.Random(7)
    dirs = []
    while len(dirs) < rays:
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if .05 < d.length <= 1:
            dirs.append(d.normalized())
    out = np.ones(len(verts), np.float32)
    for i, p in enumerate(verts):
        n = normals[i]
        hits = total = 0.0
        origin = p + n * .004
        for d in dirs:
            dot = d.dot(n)
            if dot < 0:
                d, dot = -d, -dot
            total += dot
            hit = tree.ray_cast(origin, d, dist)
            if hit[0] is not None:
                hits += dot * (1 - .5 * hit[3] / dist)
        out[i] = 1 - hits / max(total, 1e-6)
    return out


def _curvature(obj):
    mesh = obj.data
    co = np.array([v.co for v in mesh.vertices], np.float32)
    nrm = np.array([v.vector for v in mesh.vertex_normals], np.float32)
    e = np.array([list(ed.vertices) for ed in mesh.edges])
    d = co[e[:, 1]] - co[e[:, 0]]
    length = np.linalg.norm(d, axis=1) + 1e-6
    d /= length[:, None]
    acc = np.zeros(len(co), np.float32)
    cnt = np.zeros(len(co), np.float32)
    for side, sign in ((0, 1), (1, -1)):
        np.add.at(acc, e[:, side], -(nrm[e[:, side]] * d).sum(1) * sign)
        np.add.at(cnt, e[:, side], 1)
    return np.clip(acc / np.maximum(cnt, 1) * 2.2, -1, 1)


def bake(obj, data, out_dir, name, size=1024, paint=None, height=1.86, grime=1.0, seed=1):
    mesh = obj.data
    mesh.calc_tangents(uvmap=mesh.uv_layers[0].name)
    nl = len(mesh.loops)
    nt = len(mesh.polygons)
    loop_v = np.empty(nl, np.int64)
    mesh.loops.foreach_get("vertex_index", loop_v)
    uv = np.empty(nl * 2)
    mesh.uv_layers[0].uv.foreach_get("vector", uv)
    uv = uv.reshape(-1, 2)

    def get(attr, n=3):
        a = np.empty(nl * n, np.float32)
        mesh.loops.foreach_get(attr, a)
        return a.reshape(-1, n) if n > 1 else a

    lnorm = get("normal")
    ltan = get("tangent")
    lsign = get("bitangent_sign", 1)
    co = np.array([v.co for v in mesh.vertices], np.float32)
    ao = _vertex_ao(obj)
    curv = _curvature(obj)

    ssize = size
    tri_id = -np.ones((ssize, ssize), np.int32)
    bary = np.zeros((ssize, ssize, 3), np.float32)
    best = np.full((ssize, ssize), -1e9, np.float32)
    starts = np.array([p.loop_start for p in mesh.polygons])
    pmat = np.array([p.material_index for p in mesh.polygons])
    for t in range(nt):
        if pmat[t]:
            continue
        ls = starts[t]
        p = uv[ls:ls + 3] * ssize
        x0, y0 = np.floor(p.min(0) - 1).astype(int)
        x1, y1 = np.ceil(p.max(0) + 1).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, ssize), min(y1, ssize)
        if x1 <= x0 or y1 <= y0:
            continue
        (ax, ay), (bx, by), (cx, cy) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        xs = np.arange(x0, x1) + .5
        ys = np.arange(y0, y1) + .5
        gx, gy = np.meshgrid(xs, ys)
        l0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l2 = 1 - l0 - l1
        inside = np.minimum(np.minimum(l0, l1), l2)
        longest = max(np.linalg.norm(p[0] - p[1]), np.linalg.norm(p[1] - p[2]), np.linalg.norm(p[2] - p[0]), 1e-3)
        tol = 1.2 * longest / abs(den)
        sub = best[y0:y1, x0:x1]
        take = (inside >= -tol) & (inside > sub)
        if not take.any():
            continue
        sub[take] = inside[take]
        tri_id[y0:y1, x0:x1][take] = t
        bary[y0:y1, x0:x1][take] = np.stack([l0, l1, l2], -1)[take]

    ys, xs = np.nonzero(tri_id >= 0)
    t = tri_id[ys, xs]
    w = np.clip(bary[ys, xs], 0, 1)
    w /= w.sum(1, keepdims=True)
    li = starts[t][:, None] + np.arange(3)[None, :]
    vi = loop_v[li]

    def interp(a, idx):
        return (a[idx] * (w[..., None] if a.ndim == 2 else w)).sum(1)

    P = interp(co, vi)
    N = interp(lnorm, li)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    T = interp(ltan, li)
    T -= N * (N * T).sum(1, keepdims=True)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    Bt = np.cross(N, T) * lsign[li[:, 0]][:, None]
    AO = interp(ao, vi)
    CURV = interp(curv, vi)
    TINT = interp(data["tint"], vi)
    names = sorted(set(data["mats"]))
    vm = np.array([names.index(m) for m in data["mats"]])
    mid = vm[vi[:, 0]]

    n = len(P)
    albedo = np.zeros((n, 3), np.float32)
    rough = np.full(n, .7, np.float32)
    metal = np.zeros(n, np.float32)
    nobj = N.copy()
    big = tex.fbm(P, 4.0, seed)
    mid_n = tex.fbm(P, 14.0, seed + 5)
    fine = tex.noise(P, 90.0, seed + 9)

    for m_index, mat in enumerate(names):
        sel = np.nonzero(mid == m_index)[0]
        if not len(sel) or mat.startswith("glow_"):
            continue
        asset, scale, r0, rvar, met, nstr, contrast = tex.MATERIALS[mat]
        p, nn, c = P[sel], N[sel], TINT[sel].copy()
        r = np.full(len(sel), r0, np.float32)
        mt = np.full(len(sel), met, np.float32)
        if asset:
            maps = tex.asset(asset)
            blend = np.abs(nn) ** 4
            blend /= blend.sum(1, keepdims=True)
            lum = np.zeros(len(sel), np.float32)
            rv = np.zeros(len(sel), np.float32)
            bump = np.zeros((len(sel), 3), np.float32)
            for axis, (a, b) in enumerate(((1, 2), (0, 2), (0, 1))):
                m = blend[:, axis] > .02
                u, v = p[m, a] * scale, p[m, b] * scale
                k = blend[m, axis]
                lum[m] += tex.sample(maps["lum"], u, -v) * k
                rv[m] += tex.sample(maps["rough"], u, -v) * k
                nm = tex.sample(maps["normal"], u, -v)
                sub = np.zeros((len(u), 3), np.float32)
                sub[:, a] += nm[:, 0]
                sub[:, b] += nm[:, 1]
                bump[m] += sub * k[:, None]
            total = blend.copy()
            total[blend <= .02] = 0
            norm = total.sum(1)
            lum /= norm
            c *= np.clip(lum, .25, 2.2)[:, None] ** contrast
            r += rv * rvar
            nobj[sel] = nn + bump * nstr

        ao_s, cv = AO[sel], CURV[sel]
        bg, md, fn = big[sel], mid_n[sel], fine[sel]
        edge = np.clip(cv * 1.6, 0, 1)
        if mat in ("plate", "iron", "gold", "chain"):
            tarnish = _smooth(.45, .75, md)
            c *= (1 - .35 * tarnish)[:, None]
            r += .16 * tarnish
            # rust gathers in crevices and on broad patches of iron
            amount = _smooth(.54, .72, bg * .8 + md * .25 + (1 - ao_s) * .45) * (.95 if mat == "iron" else .6 if mat != "gold" else .15)
            rust = tex.sample(tex.asset("Rust004")["color"], p[:, 0] * 1.7 + p[:, 1] * 1.1, p[:, 2] * 1.7 + p[:, 1] * .6)
            c = c + (rust * .75 - c) * amount[:, None]
            r += .28 * amount
            mt *= 1 - .65 * amount
            scratch = _smooth(.70, .86, tex.noise(p * np.array([1.0, 1.0, 5.0], np.float32), 28.0, seed + 3))
            wear = np.clip(edge * _smooth(.3, .6, md) + scratch * .35, 0, 1)
            c = c + (np.minimum(c * 2.1 + .10, .8) - c) * (wear * .75)[:, None]
            r -= .14 * wear
        elif mat in ("leather", "suede", "wood"):
            wear = np.clip(edge * .9 + _smooth(.62, .82, md) * .45, 0, 1)
            c = c + (np.minimum(c * 1.7 + .06, .85) - c) * (wear * .6)[:, None]
            c *= (1 - .35 * _smooth(.52, .78, bg))[:, None]
            r += .1 * (md - .5) - .08 * wear
        elif mat in ("cloth", "linen"):
            c *= (.80 + .42 * bg)[:, None]
            stain = _smooth(.60, .74, tex.fbm(p, 6.5, seed + 21))
            c *= (1 - .38 * stain)[:, None]
            fade = edge * .25
            c = c + (np.minimum(c * 1.5 + .05, .85) - c) * fade[:, None]
        elif mat in ("bone", "stone", "rock"):
            c *= (.72 + .55 * md)[:, None]
            crack = 1 - _smooth(.0, .05, np.abs(tex.fbm(p, 11.0, seed + 31) - .5))
            c *= (1 - .55 * crack * _smooth(.45, .65, bg))[:, None]
            pit = _smooth(.72, .84, fn)
            c *= (1 - .25 * pit)[:, None]
            c = c + (np.minimum(c * 1.35 + .05, .9) - c) * (edge * .6)[:, None]
            if mat == "bone":
                c = c + (c * np.array([.62, .46, .28], np.float32) - c) * np.clip(_smooth(.45, .75, bg) * .7 + (1 - ao_s) * .9, 0, 1)[:, None]
        elif mat == "hair":
            strand = tex.noise(p * np.array([1.0, 1.0, .09], np.float32), 520.0, seed)
            clump = tex.noise(p * np.array([1.0, 1.0, .15], np.float32), 130.0, seed + 2)
            c *= (.45 + .75 * strand + .5 * clump)[:, None]
            r += .25 * (strand - .5)
            d = (strand - .5)
            side = np.cross(nn, np.array([0, 0, 1.0], np.float32))
            nobj[sel] = nn + side * (d * .55)[:, None]
        elif mat == "fur":
            strand = tex.noise(p * np.array([1.0, 1.0, .22], np.float32), 260.0, seed)
            c *= (.45 + 1.0 * strand)[:, None] * (.8 + .4 * md)[:, None]
            nobj[sel] = nn + np.stack([tex.noise(p, 200.0, k) - .5 for k in (4, 5, 6)], 1) * .9
        elif mat == "skin":
            pore = tex.noise(p, 650.0, seed + 4)
            mottle = tex.fbm(p, 38.0, seed + 8)
            red = _smooth(.45, .72, tex.fbm(p, 22.0, seed + 12))
            c *= (.94 + .12 * mottle)[:, None]
            c = c + (c * np.array([1.05, .90, .87], np.float32) - c) * (red * .35)[:, None]
            c *= (1 - .10 * _smooth(.7, .9, pore))[:, None]
            nobj[sel] = nn + np.stack([tex.noise(p, 420.0, k) - .5 for k in (1, 2, 3)], 1) * .22
            r += .18 * (mottle - .5)
            if paint:
                c, r = paint(p, c, r)
        elif mat == "eye" and paint:
            c, r = paint(p, c, r, eye=True)

        # occlusion, cavity dirt and mud towards the ground
        soft = mat in ("skin", "eye")
        cavity = np.clip((1 - ao_s) * 1.25 + np.clip(-cv, 0, 1) * .5, 0, 1)
        c *= (1 - (.30 if soft else .55) * cavity)[:, None]
        if mat != "eye":
            mud = _smooth(.34, .0, p[:, 2] / height + (bg - .5) * .25) * grime
            c = c + (np.array([.13, .095, .065], np.float32) - c) * (mud * (.3 if soft else .7))[:, None]
            r = r + (.9 - r) * mud * .6
            mt *= 1 - mud * .7
            spots = _smooth(.66, .80, tex.fbm(p, 17.0, seed + 40)) * grime * (0.0 if soft else 1.0)
            c *= (1 - (.05 if soft else .28) * spots)[:, None]
        albedo[sel] = c
        rough[sel] = r
        metal[sel] = mt

    nobj /= np.linalg.norm(nobj, axis=1, keepdims=True) + 1e-9
    tn = np.stack([(nobj * T).sum(1), (nobj * Bt).sum(1), np.maximum((nobj * N).sum(1), .2)], 1)
    tn /= np.linalg.norm(tn, axis=1, keepdims=True)

    def image(values, fill):
        a = np.full((ssize, ssize, values.shape[1]), fill, np.float32)
        a[ys, xs] = values
        mask = tri_id >= 0
        _, (iy, ix) = ndimage.distance_transform_edt(~mask, return_indices=True)
        a = a[iy, ix]
        return Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8))

    os.makedirs(out_dir, exist_ok=True)
    image(albedo, .2).save(os.path.join(out_dir, name + "_albedo.jpg"), quality=88)
    image(tn * .5 + .5, .5).save(os.path.join(out_dir, name + "_normal.jpg"), quality=86)
    orm = np.stack([np.clip(.25 + .75 * AO, 0, 1), np.clip(rough, .08, 1), np.clip(metal, 0, 1)], 1)
    image(orm, .5).resize((size // 2, size // 2), Image.LANCZOS).save(os.path.join(out_dir, name + "_orm.jpg"), quality=86)
