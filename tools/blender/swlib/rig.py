"""Skeletons and keyframed animation.

Poses are authored as {bone: (rx, ry, rz)} degrees about the *armature* axes
(relative to the parent's posed frame), so they do not depend on bone rolls:
  rx < 0 swings a hanging limb forward, rx > 0 leans an upright torso forward,
  ry > 0 lifts the right arm sideways (ry < 0 the left one),
  rz > 0 turns the front towards the character's left.
"""
import math

import bpy
from mathutils import Euler, Matrix, Vector

from .core import smooth

V = Vector
FPS = 30


class Skeleton:
    def __init__(self):
        self.order = []
        self.head = {}
        self.tail = {}
        self.parent = {}
        self.feet = []        # (bone, rest point) pairs that must stay on the ground

    def bone(self, name, head, tail, parent=None):
        self.order.append(name)
        self.head[name] = V(head)
        self.tail[name] = V(tail)
        self.parent[name] = parent
        return name

    def fk(self, rots, offsets):
        """World rotation and head position of every bone for a pose."""
        world_r, world_p = {}, {}
        for name in self.order:
            par = self.parent[name]
            r = Euler([math.radians(a) for a in rots.get(name, (0, 0, 0))], "XYZ").to_matrix()
            off = V(offsets.get(name, (0, 0, 0)))
            if par is None:
                world_r[name] = r
                world_p[name] = self.head[name] + off
            else:
                world_r[name] = world_r[par] @ r
                world_p[name] = world_p[par] + world_r[par] @ (self.head[name] - self.head[par] + off)
        return world_r, world_p

    def build(self, name):
        arm = bpy.data.armatures.new(name + "_rig")
        obj = bpy.data.objects.new("Rig", arm)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        for n in self.order:
            b = arm.edit_bones.new(n)
            b.head = self.head[n]
            b.tail = self.tail[n]
            if (b.tail - b.head).length < 0.02:
                b.tail = b.head + V((0, 0, 0.05))
            if self.parent[n]:
                b.parent = arm.edit_bones[self.parent[n]]
        bpy.ops.object.mode_set(mode="OBJECT")
        return obj


def bind(mesh_obj, rig_obj):
    mesh_obj.parent = rig_obj
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = rig_obj


EASE = {
    "in": lambda f: f ** 2.4,                        # accelerating: a falling blow
    "out": lambda f: 1 - (1 - f) ** 2.6,             # sharp start, long settle: impacts
    "back": lambda f: 1 + 2.4 * (f - 1) ** 3 + 1.4 * (f - 1) ** 2,   # slight overshoot
}


class Clip:
    """keys: list of (t in 0..1, {bone: rot, '@bone': offset}[, easing of the segment ending here])."""

    def __init__(self, name, frames, keys, loop=False, ground=True):
        self.name, self.frames, self.keys, self.loop, self.ground = name, frames, keys, loop, ground

    def sample(self, t):
        keys = self.keys
        if t <= keys[0][0]:
            return keys[0][1]
        for (t0, a, *_), (t1, b, *ease) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                f = EASE.get(ease[0] if ease else None, smooth)((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
                out = {}
                for k in set(a) | set(b):
                    va, vb = V(a.get(k, (0, 0, 0))), V(b.get(k, (0, 0, 0)))
                    out[k] = tuple(va.lerp(vb, f))
                return out
        return keys[-1][1]


def cycle(name, frames, fn, ground=True, samples=8):
    """Looping clip from fn(phase 0..1) -> pose."""
    return Clip(name, frames, [(i / samples, fn((i / samples) % 1.0)) for i in range(samples + 1)], True, ground)


def add_pose(*poses):
    out = {}
    for p in poses:
        for k, v in p.items():
            base = out.get(k, (0, 0, 0))
            out[k] = (base[0] + v[0], base[1] + v[1], base[2] + v[2])
    return out


def animate(rig_obj, skel, clips, base=None):
    """Bake clips into actions on NLA tracks. base is a stance added to every pose."""
    base = base or {}
    rest = {b.name: b.matrix_local.to_3x3() for b in rig_obj.data.bones}
    rig_obj.animation_data_create()
    foot_rest = min((p.z for _, p in skel.feet), default=0.0)
    for clip in clips:
        action = bpy.data.actions.new(clip.name)
        rig_obj.animation_data.action = action
        step = 2 if clip.frames > 24 else 1
        frames = list(range(0, clip.frames + 1, step))
        if frames[-1] != clip.frames:
            frames.append(clip.frames)
        prev_q = {}
        for frame in frames:
            pose = clip.sample(frame / clip.frames)
            rots = add_pose(base, {k: v for k, v in pose.items() if not k.startswith("@")})
            offs = add_pose({k[1:]: v for k, v in base.items() if k.startswith("@")},
                            {k[1:]: v for k, v in pose.items() if k.startswith("@")})
            rots = {k: v for k, v in rots.items() if not k.startswith("@")}
            if clip.ground and skel.feet and "hips" in skel.head:
                wr, wp = skel.fk(rots, offs)
                low = min((wp[b] + wr[b] @ (p - skel.head[b])).z for b, p in skel.feet)
                o = offs.get("hips", (0, 0, 0))
                offs["hips"] = (o[0], o[1], o[2] + foot_rest - low)
            for name in skel.order:
                pb = rig_obj.pose.bones[name]
                rm = rest[name]
                delta = Euler([math.radians(a) for a in rots.get(name, (0, 0, 0))], "XYZ").to_matrix()
                q = (rm.inverted() @ delta @ rm).to_quaternion()
                if name in prev_q:
                    q.make_compatible(prev_q[name])
                prev_q[name] = q
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=frame)
                if name in ("root", "hips") or name in offs:
                    pb.location = rm.inverted() @ V(offs.get(name, (0, 0, 0)))
                    pb.keyframe_insert("location", frame=frame)
        track = rig_obj.animation_data.nla_tracks.new()
        track.name = clip.name
        strip = track.strips.new(clip.name, 0, action)
        strip.name = clip.name
        track.mute = True
        rig_obj.animation_data.action = None
    for pb in rig_obj.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
