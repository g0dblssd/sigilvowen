#!/usr/bin/env python3
"""Generates every world prop mesh into assets/models/world/props.glb (bpy module, no GUI).

Usage: python3 tools/blender/world_props.py
Objects are smooth shaded with hard edges kept above 38 degrees, carry vertex-colour tints and use material *names* only
("rock", "stone", "slab", "rust", "bark", "wood", "iron", "cloth", "bone", "foliage", "gold", "glow", "dark");
the game swaps them for its own shaders (scripts/world/WorldMaterials.cs).
Blender space is used while building: Z up, the camera-facing front of a prop is -Y.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector, noise

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "models", "world")
MATERIALS = {}


def material(name):
    if name not in MATERIALS:
        MATERIALS[name] = bpy.data.materials.new(name)
    return MATERIALS[name]


class Prop:
    def __init__(self, name, seed):
        self.name = name
        self.rng = random.Random(seed)
        self.verts, self.faces, self.mats, self.cols = [], [], [], []

    def add(self, verts, faces, mat, color=(1, 1, 1), matrix=None, jitter=0.07):
        base = len(self.verts)
        for v in verts:
            v = Vector(v)
            self.verts.append(matrix @ v if matrix else v)
        shade = 1.0 + self.rng.uniform(-jitter, jitter)
        for f in faces:
            self.faces.append([base + i for i in f])
            self.mats.append(mat)
            self.cols.append(tuple(min(1.0, c * shade) for c in color))

    # ---- primitives ----
    def box(self, center, size, mat, color=(1, 1, 1), rot=(0, 0, 0), bevel=0.0, jitter=0.07, warp=0.0):
        hx, hy, hz = (s * 0.5 for s in size)
        b = min(bevel, hx * 0.45, hy * 0.45, hz * 0.45)
        if b <= 0:
            v = [(x, y, z) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
            f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        else:
            v, index = [], {}
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        index[(sx, sy, sz, 0)] = len(v)
                        v.append((sx * hx, sy * (hy - b), sz * (hz - b)))
                        index[(sx, sy, sz, 1)] = len(v)
                        v.append((sx * (hx - b), sy * hy, sz * (hz - b)))
                        index[(sx, sy, sz, 2)] = len(v)
                        v.append((sx * (hx - b), sy * (hy - b), sz * hz))
            f = []
            loop = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            for s in (-1, 1):
                for axis in range(3):
                    quad = []
                    for a, c in loop:
                        key = [a, c]
                        key.insert(axis, s)
                        quad.append(index[(*key, axis)])
                    f.append(quad)
            for axis in range(3):
                o = [i for i in range(3) if i != axis]
                for a in (-1, 1):
                    for c in (-1, 1):
                        ends = []
                        for t in (-1, 1):
                            key = [0, 0, 0]
                            key[o[0]], key[o[1]], key[axis] = a, c, t
                            ends.append((index[(*key, o[0])], index[(*key, o[1])]))
                        f.append([ends[0][0], ends[0][1], ends[1][1], ends[1][0]])
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        f.append([index[(sx, sy, sz, i)] for i in range(3)])
        if warp:
            v = [(x + self.rng.uniform(-warp, warp), y + self.rng.uniform(-warp, warp), z + self.rng.uniform(-warp, warp)) for x, y, z in v]
        # make every face wind outwards
        fixed = []
        for face in f:
            pts = [Vector(v[i]) for i in face]
            mid = sum(pts, Vector()) / len(pts)
            normal = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            fixed.append(list(face) if normal.dot(mid) >= 0 else list(reversed(face)))
        m = Matrix.Translation(Vector(center)) @ euler(rot)
        self.add(v, fixed, mat, color, m, jitter)

    def tube(self, points, radii, mat, color=(1, 1, 1), sides=7, cap=True, jitter=0.05, twist=0.0):
        """Tapered tube through a polyline."""
        rings, verts = [], []
        side_ref = None
        for i, p in enumerate(points):
            p = Vector(p)
            a = Vector(points[max(0, i - 1)])
            c = Vector(points[min(len(points) - 1, i + 1)])
            d = (c - a).normalized()
            if side_ref is None:
                side_ref = d.orthogonal().normalized()
            else:
                side_ref = (side_ref - d * side_ref.dot(d)).normalized()
            other = d.cross(side_ref)
            ring = []
            for s in range(sides):
                ang = math.tau * s / sides + twist * i
                ring.append(len(verts))
                verts.append(p + (side_ref * math.cos(ang) + other * math.sin(ang)) * radii[i])
            rings.append(ring)
        faces = []
        for a, b in zip(rings, rings[1:]):
            for s in range(sides):
                n = (s + 1) % sides
                faces.append((a[s], a[n], b[n], b[s]))
        if cap:
            faces.append(tuple(reversed(rings[0])))
            faces.append(tuple(rings[-1]))
        self.add(verts, faces, mat, color, jitter=jitter)

    def lathe(self, profile, mat, color=(1, 1, 1), sides=12, center=(0, 0, 0), jitter=0.04):
        """Surface of revolution around Z. profile = [(radius, height), ...] bottom to top."""
        verts, faces = [], []
        for r, z in profile:
            for s in range(sides):
                a = math.tau * s / sides
                verts.append((math.cos(a) * r, math.sin(a) * r, z))
        for i in range(len(profile) - 1):
            for s in range(sides):
                n = (s + 1) % sides
                a, b = i * sides, (i + 1) * sides
                faces.append((a + s, a + n, b + n, b + s))
        faces.append(tuple(reversed(range(sides))))
        faces.append(tuple(range((len(profile) - 1) * sides, len(profile) * sides)))
        self.add(verts, faces, mat, color, Matrix.Translation(Vector(center)), jitter)

    def rock(self, center, size, mat="rock", color=(1, 1, 1), subdiv=3, rough=0.35, flat_base=True):
        t = (1 + 5 ** 0.5) / 2
        verts = [Vector(v).normalized() for v in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
                                                  (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]
        faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
                 (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        for _ in range(subdiv):
            cache, nf = {}, []

            def mid(a, b):
                k = (min(a, b), max(a, b))
                if k not in cache:
                    cache[k] = len(verts)
                    verts.append(((verts[a] + verts[b]) * 0.5).normalized())
                return cache[k]
            for a, b, c in faces:
                ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
                nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            faces = nf
        off = Vector((self.rng.uniform(0, 50), self.rng.uniform(0, 50), self.rng.uniform(0, 50)))
        planes = [(Vector((self.rng.uniform(-1, 1), self.rng.uniform(-1, 1), self.rng.uniform(-0.4, 1))).normalized(),
                   self.rng.uniform(0.62, 0.9)) for _ in range(9)]
        out = []
        for v in verts:
            p = v.copy()
            for n, d in planes:  # chisel flat facets
                over = p.dot(n) - d
                if over > 0:
                    p -= n * over
            p *= 1 + noise.noise(p * 1.6 + off) * rough + noise.noise(p * 4.0 + off) * rough * 0.35 + noise.noise(p * 9.0 + off) * rough * 0.14
            q = Vector((p.x * size[0] * 0.5, p.y * size[1] * 0.5, p.z * size[2] * 0.5))
            if flat_base and q.z < -size[2] * 0.22:
                q.z = -size[2] * 0.22
            out.append(q + Vector(center))
        self.add(out, faces, mat, color, jitter=0.05)

    def prism(self, outline, depth, mat, color=(1, 1, 1), matrix=None, jitter=0.05):
        """Extrude a 2D outline (x, z), counter-clockwise, along Y."""
        n = len(outline)
        verts = [(x, -depth / 2, z) for x, z in outline] + [(x, depth / 2, z) for x, z in outline]
        faces = [tuple(range(n)), tuple(reversed(range(n, n * 2)))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, i + n, j + n, j))
        self.add(verts, faces, mat, color, matrix, jitter)

    def card(self, pts, mat, color=(1, 1, 1), jitter=0.12):
        """Two-sided blade / cloth polygon."""
        n = len(pts)
        self.add(pts, [tuple(range(n))], mat, color, jitter=jitter)

    def build(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        names = sorted(set(self.mats))
        for n in names:
            mesh.materials.append(material(n))
        for i, poly in enumerate(mesh.polygons):
            poly.material_index = names.index(self.mats[i])
            poly.use_smooth = True
        attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        for i, poly in enumerate(mesh.polygons):
            c = self.cols[i]
            for li in poly.loop_indices:
                attr.data[li].color = (c[0], c[1], c[2], 1.0)
        mesh.color_attributes.active_color_index = 0
        mesh.set_sharp_from_angle(angle=math.radians(38))
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def euler(rot):
    return Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")


# ------------------------------------------------------------------ nature
def rocks():
    for i, (sx, sy, sz) in enumerate([(2.2, 1.8, 1.5), (1.4, 1.3, 2.4), (3.0, 2.2, 1.6), (1.0, 0.9, 0.6)]):
        p = Prop(f"rock_{i}", 100 + i)
        p.rock((0, 0, sz * 0.2), (sx, sy, sz))
        if i < 3:
            p.rock((sx * 0.48, -sy * 0.2, 0.08), (sx * 0.4, sy * 0.45, sz * 0.35), subdiv=1)
        p.build()


def cliffs():
    for i in range(3):
        p = Prop(f"cliff_{i}", 200 + i)
        r = p.rng
        # stacked strata of chiselled blocks
        z, width = 0.0, 8.5
        for level in range(3):
            h = r.uniform(2.4, 3.4)
            x = -width / 2
            while x < width / 2 - 0.6:
                w = r.uniform(2.6, 4.4)
                p.rock((x + w * 0.45, r.uniform(-0.5, 0.5) + level * 0.75, z + h * 0.35), (w * 1.3, r.uniform(3.6, 4.8), h * 1.45),
                       color=(0.9 + level * 0.05,) * 3, subdiv=3, rough=0.22, flat_base=False)
                x += w * 0.85
            z += h * 0.8
            width -= 0.9
        for k in range(4):
            p.rock((r.uniform(-4, 4), -2.2 + r.uniform(-0.4, 0.4), 0.2), (r.uniform(0.8, 1.9),) * 2 + (r.uniform(0.7, 1.5),), subdiv=1)
        p.build()


def branch(p, start, direction, length, radius, depth, color):
    r = p.rng
    pts, radii = [Vector(start)], [radius]
    d = Vector(direction).normalized()
    cur = Vector(start)
    segs = 4 if depth > 0 else 3
    for i in range(segs):
        d = (d + Vector((r.uniform(-0.38, 0.38), r.uniform(-0.38, 0.38), r.uniform(-0.12, 0.28)))).normalized()
        cur = cur + d * (length / segs)
        pts.append(cur.copy())
        radii.append(radius * (1 - (i + 1) / segs * (0.55 if depth > 0 else 0.92)))
    p.tube(pts, radii, "bark", color, sides=11 if radius > 0.15 else 6 if radius > 0.05 else 3, cap=False)
    if depth <= 0:
        return
    for k in range(r.randint(2, 4) if depth > 1 else 2):
        t = r.randint(1, segs)
        side = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.15, 0.9))).normalized()
        branch(p, pts[t], side, length * r.uniform(0.45, 0.68), radii[t] * 0.72, depth - 1, color)


def trees():
    for i in range(4):
        p = Prop(f"tree_{i}", 300 + i)
        r = p.rng
        lean = Vector((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), 1))
        height = [5.2, 6.4, 4.3, 3.6][i]
        col = (0.95, 0.9, 0.85)
        branch(p, (0, 0, -0.1), lean, height, 0.38 if i < 3 else 0.3, 4, col)
        for k in range(5):  # roots
            a = math.tau * k / 5 + r.uniform(-0.4, 0.4)
            d = Vector((math.cos(a), math.sin(a), 0))
            p.tube([d * 0.1 + Vector((0, 0, 0.55)), d * 0.5 + Vector((0, 0, 0.14)), d * r.uniform(0.9, 1.4) + Vector((0, 0, -0.08))],
                   [0.17, 0.12, 0.02], "bark", col, sides=5)
        p.build()
    p = Prop("stump", 320)
    p.lathe([(0.55, -0.05), (0.42, 0.2), (0.36, 0.7)], "bark", sides=9)
    for k in range(6):
        a = math.tau * k / 6
        p.tube([(math.cos(a) * 0.3, math.sin(a) * 0.3, 0.65), (math.cos(a) * 0.34, math.sin(a) * 0.34, 0.75 + p.rng.random() * 0.5)],
               [0.1, 0.0], "wood", (0.8, 0.65, 0.45), sides=3)
    p.build()
    p = Prop("log", 321)
    p.tube([(-1.6, 0, 0.28), (-0.4, 0.1, 0.3), (0.7, -0.05, 0.27), (1.6, 0.05, 0.25)], [0.3, 0.28, 0.25, 0.22], "bark", sides=9)
    p.tube([(-0.2, 0.05, 0.4), (-0.5, -0.5, 0.75)], [0.1, 0.02], "bark", sides=5)
    p.build()


def vegetation():
    for i, (blades, height, color) in enumerate([(13, 0.44, (0.42, 0.5, 0.22)), (9, 0.32, (0.6, 0.46, 0.22)), (15, 0.6, (0.3, 0.42, 0.2))]):
        p = Prop(f"grass_{i}", 400 + i)
        r = p.rng
        for _ in range(blades):
            a = r.uniform(0, math.tau)
            base = Vector((math.cos(a), math.sin(a), 0)) * r.uniform(0, 0.2)
            lean = Vector((math.cos(a), math.sin(a), 0)) * r.uniform(0.08, 0.3)
            h = height * r.uniform(0.6, 1.25)
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.04
            mid = base + lean * 0.35 + Vector((0, 0, h * 0.65))
            tip = base + lean + Vector((0, 0, h))
            p.card([base - side, base + side, mid + side * 0.6, mid - side * 0.6], "foliage", color)
            p.card([mid - side * 0.6, mid + side * 0.6, tip], "foliage", tuple(min(1, c * 1.25) for c in color))
        p.build()
    p = Prop("reed", 410)
    r = p.rng
    for _ in range(9):
        x, y, h = r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), r.uniform(0.8, 1.6)
        lx, ly = r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2)
        p.tube([(x, y, 0), (x + lx * 0.4, y + ly * 0.4, h * 0.6), (x + lx, y + ly, h)], [0.018, 0.014, 0.004], "foliage", (0.55, 0.55, 0.28), sides=3, cap=False)
        if r.random() < 0.5:
            p.tube([(x + lx * 0.75, y + ly * 0.75, h * 0.82), (x + lx * 0.95, y + ly * 0.95, h * 0.97)], [0.038, 0.034], "wood", (0.45, 0.25, 0.12), sides=5)
    p.build()
    p = Prop("fern", 411)
    r = p.rng
    for k in range(8):
        a = math.tau * k / 8 + r.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-d.y, d.x, 0))
        length = r.uniform(0.45, 0.75)
        pts = [d * 0.04, d * length * 0.45 + Vector((0, 0, 0.3)), d * length * 0.8 + Vector((0, 0, 0.27)), d * length + Vector((0, 0, 0.1))]
        widths = [0.03, 0.12, 0.09, 0.0]
        for i in range(3):
            p.card([pts[i] - s * widths[i], pts[i] + s * widths[i], pts[i + 1] + s * widths[i + 1], pts[i + 1] - s * widths[i + 1]], "foliage", (0.17, 0.26, 0.13))
    p.build()
    p = Prop("mushroom", 412)
    r = p.rng
    for _ in range(6):
        x, y, h = r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), r.uniform(0.1, 0.34)
        p.tube([(x, y, 0), (x + 0.02, y, h)], [0.028, 0.022], "bone", (0.85, 0.82, 0.7), sides=5, cap=False)
        w = h * 0.42 + 0.02
        p.lathe([(w, h - 0.01), (w * 0.8, h + w * 0.45), (w * 0.2, h + w * 0.7)], "glow", (0.3, 0.22, 0.34), sides=8, center=(x, y, 0))
    p.build()
    p = Prop("pebbles", 413)
    r = p.rng
    for _ in range(6):
        s = r.uniform(0.07, 0.2)
        p.rock((r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), s * 0.15), (s * 1.3, s, s * 0.7), subdiv=0, rough=0.2, color=(0.85, 0.82, 0.78))
    p.build()
    p = Prop("leaves", 414)
    r = p.rng
    for _ in range(26):
        c = Vector((r.uniform(-0.7, 0.7), r.uniform(-0.7, 0.7), r.uniform(0.008, 0.04)))
        a = r.uniform(0, math.tau)
        d = Vector((math.cos(a), math.sin(a), 0)) * r.uniform(0.05, 0.1)
        s = Vector((-d.y, d.x, r.uniform(-0.02, 0.03))) * 0.55
        p.card([c - d, c - s, c + d, c + s], "foliage", r.choice([(0.75, 0.4, 0.14), (0.5, 0.28, 0.1), (0.65, 0.55, 0.18), (0.45, 0.16, 0.08)]))
    p.build()
    p = Prop("lily", 415)
    r = p.rng
    for _ in range(5):
        cx, cy, rad = r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), r.uniform(0.12, 0.28)
        start = r.uniform(0, math.tau)
        pts = [(cx, cy, 0.07)] + [(cx + math.cos(start + k * 0.62) * rad, cy + math.sin(start + k * 0.62) * rad, 0.07) for k in range(10)]
        p.card(pts, "foliage", (0.13, 0.26, 0.12))
    p.build()


def bones():
    p = Prop("skull", 500)
    bone = (0.92, 0.86, 0.72)
    p.rock((0, 0, 0.15), (0.34, 0.38, 0.32), "bone", bone, subdiv=2, rough=0.04, flat_base=False)
    p.box((0, -0.15, 0.06), (0.2, 0.13, 0.11), "bone", bone, bevel=0.03)
    for sx in (-1, 1):
        p.box((sx * 0.065, -0.175, 0.16), (0.08, 0.05, 0.07), "dark", (0.05, 0.04, 0.04), bevel=0.02)
    p.build()
    p = Prop("bones", 501)
    r = p.rng
    for _ in range(7):
        c = Vector((r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), 0.04))
        a = r.uniform(0, math.tau)
        d = Vector((math.cos(a), math.sin(a), r.uniform(-0.05, 0.05))) * r.uniform(0.14, 0.34)
        p.tube([c - d, c - d * 0.85, c + d * 0.85, c + d], [0.045, 0.022, 0.022, 0.045], "bone", bone, sides=5)
    for k in range(4):  # rib arc
        x = 0.1 + k * 0.1
        p.tube([(x, 0.3 - 0.17, 0.02), (x, 0.3 - 0.1, 0.2), (x, 0.3 + 0.08, 0.22), (x, 0.3 + 0.17, 0.04)], [0.016, 0.02, 0.018, 0.008], "bone", bone, sides=4)
    p.build()


# ------------------------------------------------------------------ graveyard & ruins
def graves():
    stone = (0.85, 0.87, 0.9)
    p = Prop("grave_round", 600)
    outline = [(-0.36, 0), (0.36, 0), (0.36, 0.78)] + [(math.cos(a) * 0.36, 0.78 + math.sin(a) * 0.36) for a in [math.pi * k / 8 for k in range(1, 8)]] + [(-0.36, 0.78)]
    p.prism(outline, 0.17, "slab", stone)
    p.box((0, 0, 0.07), (0.92, 0.38, 0.16), "slab", (0.65, 0.66, 0.68), bevel=0.04)
    p.box((0, -0.095, 0.72), (0.07, 0.02, 0.36), "slab", (0.45, 0.45, 0.48))
    p.box((0, -0.095, 0.8), (0.24, 0.02, 0.07), "slab", (0.45, 0.45, 0.48))
    p.build()
    p = Prop("grave_cross", 601)
    p.box((0, 0, 0.72), (0.2, 0.17, 1.45), "slab", stone, bevel=0.04)
    p.box((0, 0, 1.06), (0.82, 0.17, 0.2), "slab", stone, bevel=0.04)
    ring = [(math.cos(a) * 0.27, 0, 1.06 + math.sin(a) * 0.27) for a in [math.tau * k / 12 for k in range(13)]]
    p.tube(ring, [0.045] * 13, "slab", stone, sides=5, cap=False)
    p.box((0, 0, 0.08), (0.62, 0.45, 0.2), "slab", (0.65, 0.66, 0.68), bevel=0.05)
    p.build()
    p = Prop("grave_gothic", 602)
    p.prism([(-0.32, 0), (0.32, 0), (0.32, 0.95), (0.18, 1.12), (0, 1.45), (-0.18, 1.12), (-0.32, 0.95)], 0.16, "slab", stone)
    for sx in (-1, 1):
        p.box((sx * 0.4, 0, 0.5), (0.14, 0.24, 1.0), "slab", (0.72, 0.73, 0.76), bevel=0.03)
        p.lathe([(0.1, 1.0), (0.11, 1.08), (0.0, 1.3)], "slab", stone, sides=4, center=(sx * 0.4, 0, 0))
    p.box((0, 0, 0.06), (1.05, 0.4, 0.14), "slab", (0.6, 0.61, 0.63), bevel=0.04)
    p.build()
    p = Prop("grave_broken", 603)
    p.prism([(-0.36, 0), (0.36, 0), (0.36, 0.52), (0.1, 0.42), (-0.06, 0.66), (-0.36, 0.58)], 0.18, "slab", stone)
    p.prism([(-0.3, -0.2), (0.3, -0.1), (0.2, 0.25), (-0.28, 0.2)], 0.15, "slab", stone,
            Matrix.Translation((0.15, -0.5, 0.11)) @ euler((math.radians(80), 0, 0.4)))
    p.build()
    p = Prop("grave_slab", 604)
    p.box((0, 0, 0.09), (0.95, 2.0, 0.2), "slab", (0.6, 0.62, 0.62), bevel=0.06, warp=0.02)
    p.box((0, 0, 0.21), (0.13, 1.3, 0.05), "slab", stone)
    p.box((0, 0.3, 0.21), (0.55, 0.13, 0.05), "slab", stone)
    p.build()
    p = Prop("coffin", 605)
    hexa = [(-0.24, -1.0), (0.24, -1.0), (0.46, 0.4), (0.3, 1.0), (-0.3, 1.0), (-0.46, 0.4)]
    p.prism(hexa, 0.42, "wood", (0.55, 0.4, 0.3), Matrix.Translation((0, 0, 0.23)) @ euler((math.radians(-90), 0, 0)))
    p.prism([(x * 0.86, z * 0.92) for x, z in hexa], 0.08, "wood", (0.66, 0.48, 0.34), Matrix.Translation((0.1, 0, 0.49)) @ euler((math.radians(-90), 0, 0.09)))
    for y in (-0.55, 0.45):
        p.box((0, y, 0.25), (0.98 if y > 0 else 0.7, 0.07, 0.46), "iron", (0.6, 0.6, 0.6))
    p.build()


def fence():
    p = Prop("fence", 610)
    iron = (0.55, 0.55, 0.6)
    for x in (-1.5, 1.5):
        p.box((x, 0, 0.68), (0.14, 0.14, 1.36), "rust", iron, bevel=0.02)
        p.lathe([(0.09, 1.36), (0.1, 1.44), (0.0, 1.62)], "rust", iron, sides=6, center=(x, 0, 0))
    for z in (0.32, 1.02):
        p.box((0, 0, z), (3.0, 0.05, 0.06), "rust", iron)
    for k in range(9):
        x = -1.2 + k * 0.3
        lean = p.rng.uniform(-0.05, 0.05)
        top = 1.28 if p.rng.random() > 0.15 else 0.8
        p.tube([(x, 0, 0.1), (x + lean, 0, top)], [0.022, 0.022], "rust", iron, sides=4)
        p.lathe([(0.045, top), (0.0, top + 0.14)], "rust", iron, sides=4, center=(x + lean, 0, 0))
    p.build()


def bricks(p, width, thickness, profile, color=(1, 1, 1), bh=0.36, bw=0.72, x0=None, y=0.0):
    """Ragged masonry wall: profile(x) gives the local wall height."""
    x0 = -width / 2 if x0 is None else x0
    rows = int(10 / bh)
    for row in range(rows):
        z = row * bh
        x = x0 - (bw * 0.5 if row % 2 else 0)
        while x < x0 + width - 0.05:
            w = bw * p.rng.uniform(0.75, 1.25)
            a, b = max(x, x0), min(x + w, x0 + width)
            x += w
            if b - a < 0.12 or z + bh > profile((a + b) / 2) + p.rng.uniform(-0.15, 0.15):
                continue
            p.box(((a + b) / 2, y + p.rng.uniform(-0.025, 0.025), z + bh / 2), (b - a - 0.025, thickness, bh - 0.025),
                  "stone", color, bevel=0.045, jitter=0.2, warp=0.028,
                  rot=(p.rng.uniform(-0.02, 0.02), p.rng.uniform(-0.035, 0.035), p.rng.uniform(-0.03, 0.03)))


def walls():
    for i, fn in enumerate([lambda x: 2.9 - abs(x + 0.8) * 0.7, lambda x: 1.5 + math.sin(x * 1.7) * 0.5, lambda x: 0.95 + (0.35 if x < -0.6 else 0)]):
        p = Prop(f"wall_{i}", 620 + i)
        bricks(p, 4.0, 0.55, fn)
        for _ in range(6):
            p.box((p.rng.uniform(-2, 2), p.rng.choice([-1, 1]) * p.rng.uniform(0.45, 0.85), 0.1), (p.rng.uniform(0.25, 0.6), 0.3, 0.22),
                  "stone", rot=(p.rng.uniform(-0.3, 0.3), p.rng.uniform(-0.3, 0.3), p.rng.uniform(0, 3)), bevel=0.04)
        p.build()
    p = Prop("pillar_post", 625)
    p.box((0, 0, 0.14), (0.95, 0.95, 0.3), "stone", bevel=0.05)
    p.box((0, 0, 0.95), (0.7, 0.7, 1.4), "stone", bevel=0.07)
    p.box((0, 0, 1.75), (0.92, 0.92, 0.24), "stone", bevel=0.06)
    p.lathe([(0.34, 1.86), (0.16, 2.1), (0.2, 2.22), (0.0, 2.42)], "stone", sides=8)
    p.build()


def column(p, height, broken):
    p.box((0, 0, 0.16), (1.3, 1.3, 0.34), "stone", bevel=0.07)
    p.lathe([(0.58, 0.32), (0.62, 0.44), (0.5, 0.55)], "stone", sides=12)
    sides = 20
    verts, faces = [], []
    levels = 6
    for i in range(levels + 1):
        z = 0.55 + (height - 0.55) * i / levels
        for s in range(sides):
            a = math.tau * s / sides
            r = (0.47 - 0.07 * i / levels) * (1.0 if s % 2 else 0.88)
            top = z
            if broken and i == levels:
                top = z + math.sin(a * 2 + 1) * 0.3 + p.rng.uniform(-0.18, 0.18)
            verts.append((math.cos(a) * r, math.sin(a) * r, top))
    for i in range(levels):
        for s in range(sides):
            n = (s + 1) % sides
            faces.append((i * sides + s, i * sides + n, (i + 1) * sides + n, (i + 1) * sides + s))
    faces.append(tuple(range(levels * sides, (levels + 1) * sides)))
    p.add(verts, faces, "stone")
    if not broken:
        p.lathe([(0.41, height), (0.6, height + 0.28), (0.6, height + 0.36)], "stone", sides=12)
        p.box((0, 0, height + 0.5), (1.3, 1.3, 0.3), "stone", bevel=0.07)


def ruins():
    p = Prop("column", 630)
    column(p, 4.6, False)
    p.build()
    p = Prop("column_broken", 631)
    column(p, 2.4, True)
    p.rock((1.0, -0.3, 0.15), (0.9, 0.7, 0.5), "stone", subdiv=1)
    p.build()
    p = Prop("column_fallen", 632)
    for k, (x, ang) in enumerate([(-1.3, 0.05), (0.05, -0.1), (1.55, 0.22)]):
        axis = Vector((math.cos(ang), math.sin(ang), 0))
        c = Vector((x, ang, 0.4))
        p.tube([c - axis * 0.6, c + axis * 0.6], [0.45, 0.43], "stone", sides=14, jitter=0.12)
    p.rock((-2.3, 0.3, 0.1), (0.8, 0.8, 0.45), "stone", subdiv=1)
    p.build()
    # pointed gothic arch of voussoirs on two piers
    p = Prop("arch", 633)
    for sx in (-1, 1):
        p.box((sx * 2.25, 0, 0.2), (1.25, 1.2, 0.4), "stone", bevel=0.07)
        for k in range(7):
            p.box((sx * 2.25, 0, 0.65 + k * 0.5), (0.85 + 0.08 * (k % 2), 0.85, 0.48), "stone", bevel=0.05, jitter=0.15)
        span = 2.25
        for k in range(9):  # arc centred on the opposite pier
            a = math.radians(4 + k * 6.6)
            cx = -sx * span * 0.0 - sx * 1.0
            rad = 3.25
            x = cx + sx * math.cos(a) * rad
            z = 3.95 + math.sin(a) * rad
            if x * sx < -0.1:
                continue
            p.box((x, 0, z), (0.7, 0.78, 0.4), "stone", rot=(0, -sx * a, 0), bevel=0.05, jitter=0.15)
    p.box((0, 0, 7.05), (0.55, 0.9, 0.75), "stone", bevel=0.09)
    p.build()
    p = Prop("statue", 634)
    stone = (0.75, 0.8, 0.82)
    p.box((0, 0, 0.3), (1.4, 1.4, 0.6), "stone", bevel=0.08)
    p.box((0, 0, 0.85), (1.05, 1.05, 0.55), "stone", bevel=0.06)
    p.lathe([(0.52, 1.1), (0.34, 2.0), (0.3, 2.45), (0.4, 2.8), (0.18, 3.0)], "stone", stone, sides=10)
    p.lathe([(0.05, 2.9), (0.24, 3.05), (0.27, 3.3), (0.2, 3.5), (0.02, 3.62)], "stone", stone, sides=10)
    p.lathe([(0.3, 3.02), (0.31, 3.34), (0.24, 3.55), (0.04, 3.74)], "stone", (0.5, 0.54, 0.56), sides=8, center=(0, 0.09, 0))
    p.tube([(0.36, 0, 2.75), (0.42, -0.32, 2.35), (0.08, -0.45, 2.28)], [0.12, 0.1, 0.08], "stone", stone, sides=6)
    p.tube([(-0.36, 0, 2.75), (-0.42, -0.32, 2.35), (-0.08, -0.45, 2.28)], [0.12, 0.1, 0.08], "stone", stone, sides=6)
    p.box((0, -0.5, 1.85), (0.08, 0.06, 1.35), "iron", (0.7, 0.7, 0.72))
    p.box((0, -0.5, 2.3), (0.42, 0.08, 0.08), "iron", (0.7, 0.7, 0.72))
    for sx in (-1, 1):  # broken wings
        p.prism([(0, 0), (sx * 1.15, 0.55), (sx * 1.3, 1.45), (sx * 0.7, 1.05), (sx * 0.5, 1.3), (sx * 0.2, 0.75)][::sx], 0.1, "stone", stone,
                Matrix.Translation((sx * 0.15, 0.3, 2.2)))
    p.build()
    p = Prop("standing_stone", 635)
    p.rock((0, 0, 1.2), (1.3, 0.8, 3.4), color=(0.8, 0.84, 0.86), rough=0.18, subdiv=2)
    for k in range(4):
        z = 0.9 + k * 0.42
        p.box((p.rng.uniform(-0.1, 0.1), -0.4, z), (p.rng.uniform(0.12, 0.34), 0.05, 0.06), "glow", (0.25, 0.95, 0.75), rot=(0, p.rng.uniform(-0.8, 0.8), 0))
    p.build()
    p = Prop("mausoleum", 640)
    bricks(p, 4.4, 0.5, lambda x: 3.3, y=2.0)
    for sx in (-1, 1):
        for k in range(9):
            for j, y in enumerate((-1.45, -0.55, 0.35, 1.25)):
                p.box((sx * 2.0, y + (0.2 if k % 2 else 0), 0.18 + k * 0.36), (0.45, 0.86, 0.34), "stone", bevel=0.035, jitter=0.16)
        bricks(p, 1.25, 0.5, lambda x: 3.3, x0=sx * 1.4 - 0.62, y=-1.75)
        p.lathe([(0.3, 0), (0.22, 0.25), (0.2, 2.9), (0.32, 3.2)], "stone", sides=8, center=(sx * 0.95, -2.25, 0))
        p.box((sx * 2.2, -2.05, 1.6), (0.5, 0.5, 3.2), "stone", bevel=0.08)
        p.lathe([(0.3, 3.2), (0.0, 4.3)], "stone", sides=4, center=(sx * 2.2, -2.05, 0))
    p.box((0, -1.95, 3.35), (4.6, 0.8, 0.36), "stone", bevel=0.06)
    p.prism([(-2.35, 0), (2.35, 0), (0, 1.6)], 0.4, "stone", (0.8, 0.8, 0.82), Matrix.Translation((0, -1.95, 3.52)))
    for sx in (-1, 1):
        p.box((sx * 1.17, 0.15, 4.3), (2.85, 4.5, 0.22), "rock", (0.45, 0.47, 0.55), rot=(0, sx * 0.6, 0), bevel=0.05)
    p.box((0, -1.55, 1.3), (1.35, 0.14, 2.6), "dark", (0.03, 0.025, 0.02))
    for k in range(4):
        p.box((-0.48 + k * 0.32, -1.68, 1.25), (0.06, 0.06, 2.45), "iron", (0.6, 0.6, 0.62))
    p.box((0, -2.55, 0.09), (2.6, 0.9, 0.18), "stone", bevel=0.05)
    p.box((0, -1.95, 5.6), (0.16, 0.16, 1.1), "stone", bevel=0.03)
    p.box((0, -1.95, 5.8), (0.66, 0.16, 0.16), "stone", bevel=0.03)
    p.build()


# ------------------------------------------------------------------ town & camp
def lights():
    iron = (0.6, 0.56, 0.52)
    p = Prop("brazier", 700)
    for k in range(3):
        a = math.tau * k / 3
        d = Vector((math.cos(a), math.sin(a), 0))
        p.tube([d * 0.46, d * 0.16 + Vector((0, 0, 0.62)), d * 0.34 + Vector((0, 0, 0.98))], [0.065, 0.055, 0.065], "rust", iron, sides=8)
    p.lathe([(0.14, 0.82), (0.42, 0.98), (0.55, 1.2), (0.47, 1.2), (0.36, 1.06)], "rust", iron, sides=18)
    p.lathe([(0.55, 1.17), (0.59, 1.2), (0.55, 1.23)], "iron", sides=18)
    for _ in range(7):
        p.rock((p.rng.uniform(-0.25, 0.25), p.rng.uniform(-0.25, 0.25), 1.1), (0.22, 0.22, 0.16), "glow", (1.0, 0.32, 0.05), subdiv=0, flat_base=False)
    p.build()
    p = Prop("lantern", 701)
    p.lathe([(0.22, 0), (0.1, 0.16)], "stone", sides=8)
    p.tube([(0, 0, 0.1), (0.02, 0, 1.4), (0, 0, 2.55)], [0.075, 0.06, 0.05], "wood", (0.4, 0.3, 0.22), sides=6)
    p.tube([(0, 0, 2.45), (0.3, 0, 2.7), (0.55, 0, 2.6)], [0.035, 0.03, 0.025], "iron", iron, sides=5)
    p.tube([(0.55, 0, 2.6), (0.55, 0, 2.42)], [0.012, 0.012], "iron", iron, sides=4)
    p.lathe([(0.19, 2.3), (0.05, 2.45)], "iron", iron, sides=6, center=(0.55, 0, 0))
    p.lathe([(0.1, 1.97), (0.14, 2.14), (0.11, 2.3)], "glow", (1.0, 0.62, 0.22), sides=6, center=(0.55, 0, 0))
    p.lathe([(0.15, 1.92), (0.13, 1.97)], "iron", iron, sides=6, center=(0.55, 0, 0))
    for k in range(3):
        a = math.tau * k / 3
        p.tube([(0.55 + math.cos(a) * 0.14, math.sin(a) * 0.14, 1.95), (0.55 + math.cos(a) * 0.15, math.sin(a) * 0.15, 2.31)], [0.012, 0.012], "iron", iron, sides=4)
    p.build()
    p = Prop("campfire", 702)
    for k in range(9):
        a = math.tau * k / 9
        p.rock((math.cos(a) * 0.7, math.sin(a) * 0.7, 0.07), (0.36, 0.32, 0.26), subdiv=1, color=(0.55, 0.52, 0.5))
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        p.tube([(math.cos(a) * 0.55, math.sin(a) * 0.55, 0.06), (-math.cos(a) * 0.06, -math.sin(a) * 0.06, 0.5)], [0.085, 0.07], "bark", (0.45, 0.35, 0.3), sides=6)
    for _ in range(9):
        p.rock((p.rng.uniform(-0.3, 0.3), p.rng.uniform(-0.3, 0.3), 0.05), (0.2, 0.2, 0.12), "glow", (1.0, 0.25, 0.03), subdiv=0)
    p.build()
    p = Prop("candles", 703)
    for _ in range(9):
        x, y, h = p.rng.uniform(-0.3, 0.3), p.rng.uniform(-0.2, 0.2), p.rng.uniform(0.08, 0.34)
        p.lathe([(0.045, 0), (0.038, h)], "bone", (0.95, 0.9, 0.75), sides=6, center=(x, y, 0))
        p.lathe([(0.012, h + 0.01), (0.022, h + 0.035), (0.0, h + 0.09)], "glow", (1.0, 0.65, 0.2), sides=4, center=(x, y, 0))
    p.build()


def camp():
    p = Prop("tent", 710)
    cloth = (0.3, 0.22, 0.15)
    r = p.rng
    front, back, h, w = -1.4, 1.4, 2.1, 1.7
    for sx in (-1, 1):
        rows = 5
        for k in range(rows):
            t0, t1 = k / rows, (k + 1) / rows
            sag0 = math.sin(t0 * math.pi) * 0.14
            sag1 = math.sin(t1 * math.pi) * 0.14
            a = (sx * (w * t0 - sag0), front, h * (1 - t0) - sag0 * 0.5)
            b = (sx * (w * t1 - sag1), front, h * (1 - t1) - sag1 * 0.5)
            c = (b[0], back, b[2])
            d = (a[0], back, a[2])
            p.card([a, b, c, d], "cloth", tuple(v * (1.15 if k % 2 else 0.85) for v in cloth))
    p.card([(-w, back, 0), (w, back, 0), (0, back, h)], "cloth", (0.35, 0.15, 0.1))
    p.card([(-w, front, 0), (-0.45, front, 0), (0, front, h)], "cloth", cloth)
    p.card([(0.45, front, 0), (w, front, 0), (0, front, h)], "cloth", cloth)
    for y in (front, back):
        p.tube([(0, y, 0), (0, y, h + 0.35)], [0.06, 0.05], "wood", (0.5, 0.35, 0.22), sides=6)
    p.tube([(0, front - 0.15, h), (0, back + 0.15, h)], [0.05, 0.05], "wood", (0.5, 0.35, 0.22), sides=6)
    p.build()
    wood = (0.72, 0.52, 0.32)
    p = Prop("crate", 711)
    p.box((0, 0, 0.45), (0.86, 0.86, 0.86), "wood", wood, bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.box((sx * 0.41, sy * 0.41, 0.45), (0.12, 0.12, 0.92), "wood", (0.5, 0.35, 0.2), bevel=0.02)
    for z in (0.05, 0.86):
        for sy in (-1, 1):
            p.box((0, sy * 0.43, z), (0.9, 0.06, 0.1), "wood", (0.55, 0.4, 0.24))
            p.box((sy * 0.43, 0, z), (0.06, 0.9, 0.1), "wood", (0.55, 0.4, 0.24))
    p.build()
    p = Prop("barrel", 712)
    p.lathe([(0.34, 0), (0.43, 0.28), (0.45, 0.55), (0.43, 0.82), (0.34, 1.08)], "wood", wood, sides=12)
    for z, r2 in ((0.14, 0.4), (0.34, 0.455), (0.76, 0.455), (0.96, 0.4)):
        p.lathe([(r2, z - 0.035), (r2 + 0.012, z), (r2, z + 0.035)], "iron", sides=12)
    p.build()
    p = Prop("stake", 713)
    for k in range(7):
        x = -1.2 + k * 0.4
        h = p.rng.uniform(1.5, 2.2)
        lean = p.rng.uniform(-0.12, 0.12)
        p.tube([(x, 0, -0.1), (x + lean * 0.5, 0, h - 0.35), (x + lean, 0, h)], [0.17, 0.15, 0.01], "bark", (0.85, 0.7, 0.55), sides=6)
    p.tube([(-1.35, -0.18, 0.9), (1.35, -0.18, 1.05)], [0.07, 0.07], "bark", (0.7, 0.55, 0.4), sides=5)
    p.build()
    p = Prop("cart", 714)
    p.box((0, 0, 0.7), (2.2, 1.2, 0.12), "wood", wood)
    for sy in (-1, 1):
        p.box((0, sy * 0.6, 0.98), (2.2, 0.08, 0.45), "wood", (0.6, 0.42, 0.26), bevel=0.02)
        ring = [(math.cos(a) * 0.52, sy * 0.78, 0.52 + math.sin(a) * 0.52) for a in [math.tau * k / 14 for k in range(15)]]
        p.tube(ring, [0.07] * 15, "wood", (0.45, 0.32, 0.2), sides=6, cap=False)
        for k in range(4):
            a = math.pi * k / 4
            d = Vector((math.cos(a), 0, math.sin(a))) * 0.5
            c = Vector((0, sy * 0.78, 0.52))
            p.tube([c - d, c + d], [0.03, 0.03], "wood", (0.6, 0.45, 0.28), sides=4)
    p.tube([(1.05, -0.4, 0.66), (2.4, -0.35, 0.12)], [0.06, 0.05], "wood", wood, sides=5)
    p.tube([(1.05, 0.4, 0.66), (2.4, 0.35, 0.12)], [0.06, 0.05], "wood", wood, sides=5)
    p.build()
    p = Prop("banner", 715)
    p.rock((0, 0, 0.08), (0.7, 0.66, 0.3), "rock", subdiv=2)
    p.tube([(0, 0, 0), (0.03, 0, 1.9), (-0.02, 0, 3.6)], [0.08, 0.065, 0.055], "wood", (0.6, 0.5, 0.42), sides=8)
    p.tube([(-0.6, -0.08, 3.46), (0.6, -0.08, 3.34)], [0.035, 0.035], "iron", sides=6)
    cloth_sheet(p, lambda u, v: (-0.48 + u * 0.96 + math.sin(v * 5 + u * 3) * 0.03, -0.1 - math.sin(u * 9) * 0.05 * v - v * 0.05,
                                 3.43 - u * 0.11 - v * 1.75), (0.3, 0.06, 0.045), ragged=0.42)
    p.lathe([(0.09, 3.6), (0.05, 3.72), (0.0, 4.0)], "iron", sides=6)
    p.build()


def cloth_sheet(p, at, color, nu=10, nv=9, ragged=0.0, holes=0.04):
    """Draped, frayed fabric: at(u, v) gives the surface, v = 1 is the torn hem."""
    cut = [1.0 - p.rng.random() * ragged * (1.0 if k % 2 else 0.35) for k in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            if j > 1 and p.rng.random() < holes:
                continue
            quad = []
            for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                u, v = (i + di) / nu, (j + dj) / nv
                quad.append(at(u, v * cut[i + di]))
            p.card(quad, "cloth", color, jitter=0.09)


def planks(p, x0, x1, y, z, thickness, width, color=(1, 1, 1)):
    """One warped board running along X."""
    p.box(((x0 + x1) / 2, y, z), (x1 - x0, width, thickness), "wood", color, bevel=0.012, jitter=0.2, warp=0.012,
          rot=(0, p.rng.uniform(-0.008, 0.008), p.rng.uniform(-0.02, 0.02)))


def stalls():
    wood = (0.9, 0.82, 0.74)
    old = (0.6, 0.54, 0.5)
    p = Prop("stall", 720)
    for sx in (-1, 1):
        p.tube([(sx * 1.55, -0.6, 0), (sx * 1.52, -0.57, 1.1), (sx * 1.56, -0.6, 2.2)], [0.1, 0.085, 0.075], "wood", old, sides=8)
        p.tube([(sx * 1.55, 0.7, 0), (sx * 1.5, 0.68, 1.5), (sx * 1.53, 0.72, 2.85)], [0.11, 0.09, 0.08], "wood", old, sides=8)
        p.tube([(sx * 1.55, -0.72, 2.16), (sx * 1.54, 0.88, 2.93)], [0.05, 0.05], "wood", old, sides=6)
        p.tube([(sx * 1.55, -0.58, 1.65), (sx * 1.05, -0.58, 2.2)], [0.035, 0.03], "wood", old, sides=5)
    p.tube([(-1.72, -0.66, 2.2), (1.72, -0.66, 2.17)], [0.055, 0.055], "wood", old, sides=6)
    p.tube([(-1.72, 0.76, 2.88), (1.72, 0.76, 2.9)], [0.055, 0.055], "wood", old, sides=6)
    for k in range(3):  # thick counter boards
        planks(p, -1.62, 1.62, -0.66 + k * 0.23, 0.94, 0.09, 0.22, wood)
    for k in range(10):
        x = -1.4 + k * 0.31
        p.box((x, -0.56, 0.45), (0.28, 0.06, 0.86 + p.rng.uniform(-0.03, 0.03)), "wood", old, bevel=0.012, jitter=0.24, warp=0.012)
    for z in (0.18, 0.72):
        p.box((0, -0.6, z), (3.14, 0.03, 0.08), "rust", bevel=0.008)
        for k in range(11):
            p.box((-1.45 + k * 0.29, -0.625, z), (0.035, 0.03, 0.035), "iron", bevel=0.01)
    # sagging, patched and torn oiled canvas
    roof = lambda u, v: (-1.82 + u * 3.64, 0.9 - v * 1.05,
                         2.98 - v * 0.55 - math.sin(u * math.pi * 3) ** 2 * 0.24 * (0.4 + math.sin(v * math.pi)) + math.sin(u * 29 + v * 7) * 0.035)
    cloth_sheet(p, roof, (0.46, 0.39, 0.28), nu=18, nv=6, ragged=0.22, holes=0.05)
    cloth_sheet(p, lambda u, v: (-1.8 + u * 3.6, -0.66 - math.sin(u * 23) * 0.03, 2.2 - math.sin(u * math.pi * 3) ** 2 * 0.05 - v * 0.34),
                (0.2, 0.05, 0.035), nu=18, nv=3, ragged=0.75, holes=0.0)
    patch = [(0.35, 0.55, 2.74), (1.0, 0.5, 2.72), (0.95, 0.1, 2.52), (0.42, 0.15, 2.54)]
    p.card([(x, y, z + 0.015) for x, y, z in patch], "cloth", (0.16, 0.1, 0.07))
    # hanging charms, hooks and a skull
    for x, drop in ((-1.2, 0.55), (-0.75, 0.34), (0.8, 0.45), (1.25, 0.62)):
        p.tube([(x, -0.68, 2.16), (x, -0.68, 2.16 - drop)], [0.008, 0.008], "iron", sides=4)
        p.lathe([(0.02, 2.0 - drop), (0.085, 2.05 - drop), (0.07, 2.13 - drop), (0.015, 2.17 - drop)], "rust", sides=9, center=(x, -0.68, 0))
    p.rock((0.1, -0.7, 1.93), (0.22, 0.22, 0.22), "bone", (0.9, 0.82, 0.68), subdiv=2, rough=0.05, flat_base=False)
    for sx in (-1, 1):
        p.box((0.1 + sx * 0.045, -0.8, 1.94), (0.05, 0.03, 0.045), "dark", (0.05, 0.04, 0.04), bevel=0.012)
    # wares: ledgers, reliquaries, bottles, coins, a blade
    for x, y in ((-1.25, -0.5), (-1.22, -0.48)):
        p.box((x, y, 1.03 + (x + 1.25) * 2), (0.34, 0.26, 0.06), "wood", (0.45, 0.2, 0.15), rot=(0, 0, x), bevel=0.012)
    for x, h in ((-0.82, 0.3), (-0.68, 0.2), (1.28, 0.26)):
        p.lathe([(0.07, 0.985), (0.08, 1.02 + h * 0.4), (0.025, 1.02 + h * 0.7), (0.025, 0.99 + h), (0.035, 1.01 + h)], "dark", (0.5, 0.9, 0.6), sides=10, center=(x, -0.42, 0))
    p.box((-0.2, -0.45, 1.08), (0.46, 0.3, 0.19), "wood", old, bevel=0.035)
    p.box((-0.2, -0.45, 1.15), (0.48, 0.32, 0.035), "gold", bevel=0.01)
    for k in range(40):
        x, y = 0.45 + p.rng.gauss(0, 0.11), -0.52 + p.rng.gauss(0, 0.07)
        p.lathe([(0.032, 0), (0.032, 0.008)], "gold", sides=8, center=(x, y, 0.987 + p.rng.random() * 0.03))
    p.box((0.95, -0.55, 1.0), (0.55, 0.07, 0.018), "iron", (1.6, 1.6, 1.7), rot=(0, 0, 0.3), bevel=0.006)
    p.box((0.65, -0.64, 1.01), (0.14, 0.05, 0.035), "wood", old, rot=(0, 0, 0.3))
    p.box((-0.95, 0.55, 0.3), (0.64, 0.52, 0.6), "wood", wood, bevel=0.025, warp=0.012)
    p.rock((0.2, 0.55, 0.26), (0.7, 0.55, 0.7), "cloth", (0.3, 0.23, 0.15), subdiv=2, rough=0.12)
    p.lathe([(0.26, 0), (0.33, 0.3), (0.24, 0.66)], "wood", wood, sides=14, center=(1.0, 0.5, 0))
    for z in (0.12, 0.5):
        p.lathe([(0.32, z - 0.025), (0.335, z + 0.025)], "rust", sides=14, center=(1.0, 0.5, 0))
    p.build()

    # The Crooked Wheel: a heavy, iron-shod wheel of weathered timber above a gambler's table.
    p = Prop("fortune_board", 721)
    hub = 1.78
    for sx in (-1, 1):
        p.tube([(sx * 1.1, 0.34, 0), (sx * 0.16, 0.32, hub + 0.05)], [0.12, 0.1], "wood", old, sides=8)
        p.tube([(sx * 0.9, 0.8, 0), (sx * 0.16, 0.36, hub)], [0.08, 0.07], "wood", old, sides=6)
    p.box((0, 0.34, 0.07), (2.6, 0.3, 0.15), "wood", old, bevel=0.03, warp=0.015)
    for k in range(12):
        a = math.tau * (k + 0.5) / 12
        d = Vector((math.cos(a), 0, math.sin(a)))
        p.tube([Vector((0, 0.06, hub)) + d * 0.15, Vector((0, 0.06, hub)) + d * 0.5, Vector((0, 0.06, hub)) + d * 0.98],
               [0.052, 0.035, 0.048], "wood", wood, sides=6)
        a0, a1 = math.tau * k / 12, math.tau * (k + 1) / 12
        outline = [(math.cos(t) * r, math.sin(t) * r) for r, t in ((0.93, a0 + 0.012), (1.12, a0 + 0.012), (1.12, a1 - 0.012), (0.93, a1 - 0.012))]
        shade = [(0.95, 0.85, 0.75), (0.5, 0.4, 0.36), (0.8, 0.7, 0.62)][k % 3]
        p.prism(outline, 0.15, "wood", shade, Matrix.Translation((0, 0.06, hub)), jitter=0.12)
        if k % 4 == 1:  # a few segments stained with old blood
            p.prism(outline, 0.012, "cloth", (0.22, 0.02, 0.015), Matrix.Translation((0, -0.025, hub)))
        p.tube([(math.cos(a0) * 1.03, -0.02, hub + math.sin(a0) * 1.03), (math.cos(a0) * 1.03, -0.13, hub + math.sin(a0) * 1.03)],
               [0.028, 0.018], "bone", (0.9, 0.82, 0.66), sides=6)
    for rad, thick in ((1.15, 0.05), (0.92, 0.025)):
        ring = [(math.cos(a) * rad, 0.0, hub + math.sin(a) * rad) for a in [math.tau * k / 36 for k in range(37)]]
        p.tube(ring, [thick] * 37, "rust", sides=8, cap=False)
    p.tube([(0, -0.14, hub), (0, 0.34, hub)], [0.19, 0.19], "iron", sides=14)
    p.rock((0, -0.17, hub), (0.22, 0.16, 0.24), "bone", (0.9, 0.82, 0.68), subdiv=2, rough=0.05, flat_base=False)
    for sx in (-1, 1):
        p.box((sx * 0.045, -0.255, hub + 0.02), (0.05, 0.03, 0.045), "dark", (0.05, 0.03, 0.03), bevel=0.012)
    p.prism([(-0.09, 0.3), (0.09, 0.3), (0, 0)], 0.07, "iron", matrix=Matrix.Translation((0, -0.1, hub + 1.02)))
    # the table
    for k in range(5):
        half = [0.5, 0.72, 0.78, 0.72, 0.5][k]
        planks(p, -half, half, -0.95 + k * 0.19, 0.8, 0.08, 0.18, wood)
    for sx in (-1, 1):
        for y in (-0.82, -0.32):
            p.tube([(sx * 0.55, y, 0), (sx * 0.46, y, 0.78)], [0.07, 0.085], "wood", old, sides=8)
    for x, y, a in ((-0.3, -0.72, 0.3), (-0.17, -0.6, -0.5), (0.02, -0.76, 0.9), (-0.38, -0.5, 1.4)):
        p.box((x, y, 0.846), (0.11, 0.17, 0.006), "bone", (0.75, 0.66, 0.5), rot=(0, 0, a))
    for x, y in ((0.2, -0.55), (0.3, -0.66)):
        p.box((x, y, 0.88), (0.08, 0.08, 0.08), "bone", (0.95, 0.88, 0.72), rot=(0, 0, x * 3), bevel=0.012)
        p.box((x, y, 0.921), (0.02, 0.02, 0.004), "dark", (0.03, 0.02, 0.02), rot=(0, 0, x * 3))
    for cx, cy, n in ((0.48, -0.5, 8), (0.54, -0.6, 5), (0.4, -0.38, 3)):
        for k in range(n):
            p.lathe([(0.042, 0), (0.042, 0.011)], "gold", sides=10, center=(cx + p.rng.uniform(-0.008, 0.008), cy, 0.842 + k * 0.014))
    p.lathe([(0.06, 0.84), (0.04, 1.06)], "bone", (0.95, 0.9, 0.75), sides=8, center=(-0.56, -0.4, 0))
    p.lathe([(0.012, 1.07), (0.024, 1.1), (0.0, 1.17)], "glow", (1.0, 0.6, 0.18), sides=5, center=(-0.56, -0.4, 0))
    p.build()
    p = Prop("lectern", 722)
    p.lathe([(0.55, 0), (0.42, 0.14), (0.18, 0.3), (0.16, 0.95), (0.34, 1.1)], "stone", sides=8)
    p.box((0, -0.04, 1.2), (0.9, 0.62, 0.1), "wood", wood, rot=(0.35, 0, 0), bevel=0.02)
    for sx in (-1, 1):
        p.box((sx * 0.2, -0.06, 1.29), (0.37, 0.46, 0.05), "bone", (0.95, 0.88, 0.68), rot=(0.35, -sx * 0.12, 0))
    p.lathe([(0.08, 1.75), (0.14, 1.92), (0.0, 2.2)], "glow", (0.45, 0.6, 0.7), sides=4, center=(0, 0.35, 0))
    p.lathe([(0.0, 1.5), (0.14, 1.75)], "glow", (0.45, 0.6, 0.7), sides=4, center=(0, 0.35, 0))
    p.build()
    p = Prop("shelf", 723)
    for sx in (-1, 1):
        p.box((sx * 0.8, 0, 0.9), (0.1, 0.5, 1.8), "wood", wood, bevel=0.02)
    for z in (0.35, 0.95, 1.55):
        p.box((0, 0, z), (1.6, 0.48, 0.07), "wood", wood)
        x = -0.65
        while x < 0.65:
            w = p.rng.uniform(0.07, 0.13)
            h = p.rng.uniform(0.24, 0.45)
            p.box((x, 0, z + 0.04 + h / 2), (w, 0.3, h), "cloth", p.rng.choice([(0.3, 0.09, 0.07), (0.13, 0.13, 0.14), (0.2, 0.18, 0.11), (0.36, 0.26, 0.13)]))
            x += w + 0.02
    p.build()


def vault():
    p = Prop("vault_gate", 800)
    dark = (0.55, 0.5, 0.68)
    # steps down into a black mouth, framed by two horned pylons and a pointed arch
    p.box((0, 0.2, 0.05), (3.6, 2.2, 0.1), "stone", dark, bevel=0.03)
    p.box((0, 0.35, 0.11), (1.9, 1.7, 0.04), "dark", (0.015, 0.0, 0.03))
    for k in range(3):
        p.box((0, -0.35 + k * 0.33, 0.14 - k * 0.012), (1.8 - k * 0.1, 0.22, 0.04), "stone", tuple(v * (0.8 - k * 0.22) for v in dark))
    for sx in (-1, 1):
        p.box((sx * 1.42, 0.5, 0.35), (0.9, 0.9, 0.6), "stone", dark, bevel=0.08)
        p.box((sx * 1.42, 0.5, 1.45), (0.62, 0.62, 1.7), "stone", dark, bevel=0.07)
        p.lathe([(0.42, 2.28), (0.36, 2.55), (0.0, 3.35)], "stone", dark, sides=4, center=(sx * 1.42, 0.5, 0))
        for z in (0.95, 1.4, 1.85):
            p.box((sx * 1.42, 0.17, z), (0.2, 0.05, 0.24), "glow", (0.5, 0.18, 0.7), rot=(0, sx * 0.4, 0))
        arc = [(sx * 1.42, 0.55, 2.2), (sx * 1.1, 0.55, 2.9), (sx * 0.55, 0.55, 3.4), (0, 0.55, 3.7)]
        p.tube(arc, [0.23, 0.21, 0.19, 0.17], "stone", dark, sides=6)
        p.tube([(sx * 1.6, 0.5, 2.3), (sx * 2.05, 0.5, 2.75), (sx * 2.0, 0.5, 3.35)], [0.14, 0.09, 0.0], "bone", (0.6, 0.55, 0.5), sides=5)
    p.lathe([(0.0, 3.55), (0.24, 3.95), (0.0, 4.35)], "glow", (0.5, 0.18, 0.7), sides=4, center=(0, 0.55, 0))
    p.build()
    p = Prop("vault_pillar", 801)
    dark = (0.6, 0.6, 0.66)
    p.box((0, 0, 0.3), (2.6, 2.6, 0.6), "stone", dark, bevel=0.12)
    p.lathe([(1.0, 0.6), (0.82, 1.0), (0.75, 6.0), (1.05, 6.6)], "stone", dark, sides=8)
    for k in range(4):
        a = math.tau * k / 4
        p.tube([(math.cos(a) * 0.95, math.sin(a) * 0.95, 0.6), (math.cos(a) * 0.85, math.sin(a) * 0.85, 5.8)], [0.2, 0.16], "stone", dark, sides=6)
    p.box((0, 0, 6.9), (2.4, 2.4, 0.6), "stone", dark, bevel=0.12)
    p.lathe([(0.8, 7.2), (0.0, 9.0)], "iron", sides=4)
    p.build()
    p = Prop("crystal", 802)
    for k in range(6):
        a = math.tau * k / 6 + p.rng.uniform(-0.3, 0.3)
        d = 0.0 if k == 0 else p.rng.uniform(0.2, 0.55)
        h = 1.7 if k == 0 else p.rng.uniform(0.5, 1.1)
        base = Vector((math.cos(a) * d, math.sin(a) * d, -0.1))
        tip = base + Vector((math.cos(a) * d * 0.7, math.sin(a) * d * 0.7, h))
        p.tube([base, base.lerp(tip, 0.75), tip], [0.14 * h, 0.12 * h, 0.0], "glow", (1, 1, 1), sides=5, jitter=0.25)
    p.rock((0, 0, 0.05), (1.3, 1.3, 0.55), subdiv=1)
    p.build()
    p = Prop("chain_post", 803)
    p.box((0, 0, 0.55), (0.34, 0.34, 1.1), "stone", (0.6, 0.6, 0.66), bevel=0.05)
    p.lathe([(0.22, 1.1), (0.0, 1.45)], "iron", sides=4)
    p.build()
    p = Prop("spike_cluster", 804)
    for k in range(7):
        a = math.tau * k / 7
        d = 0.0 if k == 0 else p.rng.uniform(0.35, 0.8)
        h = 2.6 if k == 0 else p.rng.uniform(0.8, 1.9)
        base = Vector((math.cos(a) * d, math.sin(a) * d, -0.2))
        tip = base + Vector((math.cos(a) * d * 0.6, math.sin(a) * d * 0.6, h))
        p.tube([base, tip], [0.16 * h, 0.0], "rock", (0.35, 0.3, 0.34), sides=5, jitter=0.2)
    p.build()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for fn in (rocks, cliffs, trees, vegetation, bones, graves, fence, walls, ruins, lights, camp, stalls, vault):
        fn()
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "props.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_vertex_color="ACTIVE",
                              export_all_vertex_colors=True, export_animations=False, export_texcoords=False)
    print("objects", len(bpy.context.scene.objects), "tris",
          {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects})


if __name__ == "__main__":
    main()
