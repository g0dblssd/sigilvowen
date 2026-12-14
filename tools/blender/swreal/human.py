"""CC0 MakeHuman base mesh: morph targets, skin weights and posing into the game rest pose.

Only data files from MPFB2 (CC0, see its LICENSE.ASSETS.md) are read; no MPFB code is used.
Set SW_MPFB to the `src/mpfb/data` folder of a checkout of https://github.com/makehumancommunity/mpfb2.
"""
import gzip
import json
import math
import os

import numpy as np
from PIL import Image

DATA = os.environ.get("SW_MPFB", "/home/claude/mpfb2/src/mpfb/data")

BONES = ["root", "hips", "spine", "chest", "neck", "head",
         "upper_arm.L", "forearm.L", "hand.L", "thigh.L", "shin.L", "foot.L",
         "upper_arm.R", "forearm.R", "hand.R", "thigh.R", "shin.R", "foot.R", "cape1", "cape2"]
B = {n: i for i, n in enumerate(BONES)}


def _target(path):
    with gzip.open(os.path.join(DATA, "targets", path + ".target.gz"), "rt") as f:
        rows = [line.split() for line in f if line.strip() and not line.startswith("#")]
    a = np.array(rows, dtype=float)
    if a.size == 0:
        return np.zeros(0, int), np.zeros((0, 3))
    return a[:, 0].astype(int), a[:, 1:4]


class _Base:
    cache = None

    @classmethod
    def get(cls):
        if cls.cache:
            return cls.cache
        verts, uvs, groups, faces, fuv = [], [], {}, {}, {}
        group = None
        with open(os.path.join(DATA, "3dobjs", "base.obj")) as f:
            for line in f:
                if line.startswith("v "):
                    verts.append([float(x) for x in line.split()[1:4]])
                elif line.startswith("vt "):
                    uvs.append([float(x) for x in line.split()[1:3]])
                elif line.startswith("g "):
                    group = line.split()[1]
                    faces.setdefault(group, [])
                    fuv.setdefault(group, [])
                elif line.startswith("f "):
                    items = [t.split("/") for t in line.split()[1:]]
                    faces[group].append([int(t[0]) - 1 for t in items])
                    fuv[group].append([int(t[1]) - 1 for t in items])
        for g, fs in faces.items():
            groups[g] = sorted({i for f in fs for i in f})
        with open(os.path.join(DATA, "rigs", "standard", "rig.game_engine.json")) as f:
            rig = json.load(f)
        with open(os.path.join(DATA, "rigs", "standard", "weights.game_engine.json")) as f:
            weights = json.load(f)["weights"]
        cls.cache = (np.array(verts), np.array(uvs), faces, fuv, groups, rig, weights)
        return cls.cache


def macro(sex=1.0, age=0.0, muscle=0.5, weight=0.5, race=(0.0, 0.0, 1.0)):
    """Target weights for MakeHuman's macro axes. sex 0 female .. 1 male, age 0 young .. 1 old,
    muscle/weight 0 min .. .5 average .. 1 max, race = (african, asian, caucasian)."""
    out = {}

    def tri(v):
        return {"min": max(0, 1 - v * 2), "average": 1 - abs(v - .5) * 2, "max": max(0, v * 2 - 1)}

    genders = {"female": 1 - sex, "male": sex}
    ages = {"young": 1 - age, "old": age}
    for g, gw in genders.items():
        for a, aw in ages.items():
            for name, rw in zip(("african", "asian", "caucasian"), race):
                if gw * aw * rw > 1e-4:
                    out[f"macrodetails/{name}-{g}-{a}"] = gw * aw * rw
            for m, mw in tri(muscle).items():
                for wn, ww in tri(weight).items():
                    w = gw * aw * mw * ww
                    if w > 1e-4:
                        out[f"macrodetails/universal-{g}-{a}-{m}muscle-{wn}weight"] = w
    return out


def _rot_between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v = np.cross(a, b)
    c = float(a @ b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def _axis_angle(axis, deg):
    x, y, z = axis / np.linalg.norm(axis)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


class Human:
    """A morphed, posed MakeHuman figure in Blender space (Z up, faces -Y, metres)."""

    def __init__(self, H=1.86, macros=None, details=None, grip=1.0, head_scale=1.0, arm_out=0.03,
                 stretch=1.0, head_size=1.0):
        verts, uvs, faces, fuv, groups, rig, weights = _Base.get()
        v = verts.copy()
        targets = dict(macros or macro())
        targets.update(details or {})
        for name, w in targets.items():
            idx, d = _target(name)
            v[idx] += d * w
        v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1) * 0.1

        # ------------------------------------------------ weights (finger-level)
        names = list(weights)
        W = np.zeros((len(v), len(names)))
        for j, n in enumerate(names):
            for i, w in weights[n]:
                W[i, j] = w
        total = W.sum(1)
        W[total > 0] /= total[total > 0, None]

        def joint(spec):
            if spec.get("strategy") == "CUBE":
                return v[groups[spec["cube_name"]]].mean(0)
            if spec.get("strategy") == "MEAN":
                return v[spec["vertex_indices"]].mean(0)
            return v[spec["vertex_index"]]

        heads = {n: joint(rig[n]["head"]) for n in rig}
        tails = {n: joint(rig[n]["tail"]) for n in rig}
        parent = {n: rig[n]["parent"] for n in rig}
        order = []
        while len(order) < len(rig):
            order += [n for n in rig if n not in order and (not parent[n] or parent[n] in order)]

        # ------------------------------------------------ rest pose: arms down, fingers curled
        local = {}
        newdir = {}
        for side, s in (("l", 1), ("r", -1)):
            ua, fa = "upperarm_" + side, "lowerarm_" + side
            d_up = np.array([s * arm_out, .006, -.17])
            d_lo = np.array([s * arm_out * .55, -.022, -.15])
            r_up = _rot_between(heads[fa] - heads[ua], d_up)
            r_lo = _rot_between(r_up @ (heads["hand_" + side] - heads[fa]), d_lo)
            local[ua] = r_up
            newdir[fa] = r_lo                      # world-space extra rotation
            if grip > 0:
                knuckles = heads["index_01_" + side] - heads["pinky_01_" + side]
                for finger in ("index", "middle", "ring", "pinky"):
                    for seg, ang in (("01", 46), ("02", 62), ("03", 44)):
                        n = f"{finger}_{seg}_{side}"
                        local[n] = ("curl", knuckles, ang * grip, n)
                for seg, ang in (("02", 22), ("03", 26)):
                    n = f"thumb_{seg}_{side}"
                    local[n] = ("curl", heads["thumb_01_" + side] - heads["index_01_" + side], ang * grip, n)
        sign = {}
        for side, s in (("l", 1), ("r", -1)):
            if grip > 0:
                k = heads["index_01_" + side] - heads["pinky_01_" + side]
                tip = tails["middle_03_" + side] - heads["middle_01_" + side]
                palm = np.cross(k, tip)
                # fingers close towards the palm; in the A pose the palm looks down and forwards
                down = np.array([-s * .5, -.3, -.8])
                sign[side] = 1.0 if (np.cross(k / np.linalg.norm(k), tip) @ down) > 0 else -1.0

        world_r, world_p = {}, {}
        for n in order:
            p = parent[n]
            R = local.get(n, np.eye(3))
            if isinstance(R, tuple):
                _, axis, ang, bone = R
                side = bone[-1]
                if bone.startswith("thumb"):
                    towards = heads["index_02_" + side] - heads[bone]
                    cur = tails[bone] - heads[bone]
                    a = np.cross(cur, towards)
                    R = _axis_angle(a, ang)
                else:
                    R = _axis_angle(axis, ang * sign[side])
            pr = world_r[p] if p else np.eye(3)
            world_r[n] = pr @ R
            if n in newdir:
                world_r[n] = newdir[n] @ world_r[n]
            world_p[n] = world_p[p] + pr @ (heads[n] - heads[p]) if p else heads[n].copy()

        posed = np.zeros_like(v)
        acc = np.zeros(len(v))
        for j, n in enumerate(names):
            m = W[:, j] > 0
            posed[m] += W[m, j, None] * ((v[m] - heads[n]) @ world_r[n].T + world_p[n])
            acc[m] += W[m, j]
        posed[acc == 0] = v[acc == 0]
        # helpers (eyes) follow the head
        for g in ("helper-l-eye", "helper-r-eye"):
            posed[groups[g]] = v[groups[g]] + (world_p["head"] - heads["head"])

        def moved(n, point):
            return world_r[n] @ (point - heads[n]) + world_p[n]

        J = {
            "hips": world_p["pelvis"], "spine": world_p["spine_02"], "chest": world_p["spine_03"],
            "neck": world_p["neck_01"], "head": world_p["head"],
        }
        for side, S in (("l", ".L"), ("r", ".R")):
            J["shoulder" + S] = world_p["upperarm_" + side]
            J["elbow" + S] = world_p["lowerarm_" + side]
            J["wrist" + S] = world_p["hand_" + side]
            mid = world_p["middle_01_" + side]
            mid2 = world_p["middle_02_" + side]
            J["tip" + S] = world_p["hand_" + side] + (mid - world_p["hand_" + side]) * 2.0
            J["grip" + S] = (mid * .65 + mid2 * .35) * .9 + world_p["hand_" + side] * .1
            J["hip" + S] = world_p["thigh_" + side]
            J["knee" + S] = world_p["calf_" + side]
            J["ankle" + S] = world_p["foot_" + side]
            J["toe" + S] = world_p["ball_" + side].copy()
            J["eye" + S] = posed[groups[f"helper-{side}-eye"]].mean(0)

        fingers = {}
        for side, S in (("l", ".L"), ("r", ".R")):
            fingers[S] = []
            for name in ("thumb", "index", "middle", "ring", "pinky"):
                chain = [f"{name}_0{i}_{side}" for i in (1, 2, 3)]
                pts = [world_p[n] for n in chain]
                pts.append(moved(chain[-1], tails[chain[-1]]))
                fingers[S].append(np.array(pts))

        # ------------------------------------------------ long-limbed horrors
        if stretch != 1.0:
            for side, S in (("l", ".L"), ("r", ".R")):
                el, wr = J["elbow" + S].copy(), J["wrist" + S].copy()
                axis = wr - el
                idx = {n: j for j, n in enumerate(names)}
                low = W[:, idx["lowerarm_" + side]]
                hand = sum(W[:, j] for n, j in idx.items() if n.endswith("_" + side) and n.split("_")[0] in ("hand", "index", "middle", "ring", "pinky", "thumb"))
                t = np.clip((posed - el) @ axis / (axis @ axis), 0, 1)
                shift = axis * (stretch - 1)
                posed += shift * (low * t + hand)[:, None]
                # fingers grow as well
                posed += (posed - (wr + shift)) * ((stretch - 1) * hand)[:, None]
                for key in ("wrist", "tip", "grip"):
                    J[key + S] = J[key + S] + shift
                fingers[S] = [f + shift + (f + shift - (wr + shift)) * (stretch - 1) for f in fingers[S]]

        if head_size != 1.0:
            pivot = J["head"].copy()
            w = G_head = sum(W[:, j] for j, n in enumerate(names) if n == "head")
            for g in ("helper-l-eye", "helper-r-eye"):
                w[groups[g]] = 1.0
            posed += (posed - pivot) * ((head_size - 1) * w)[:, None]
            for key in ("eye.L", "eye.R"):
                J[key] = pivot + (J[key] - pivot) * head_size

        # ------------------------------------------------ normalise height
        body_ids = np.array(groups["body"])
        z0 = posed[body_ids, 2].min()
        top = posed[body_ids, 2].max()
        k = H / (top - z0)
        posed = (posed - [0, 0, z0]) * k
        J = {n: (p - [0, 0, z0]) * k for n, p in J.items()}
        J["top"] = np.array([0, J["head"][1], H])
        for S in (".L", ".R"):
            t = J["toe" + S]
            J["toe" + S] = np.array([t[0], t[1] - .03 * H, .012 * H])
            J["heel" + S] = np.array([J["ankle" + S][0], J["ankle" + S][1] + .03 * H, 0.0])
        for n in ("hips", "spine", "chest", "neck", "head", "top"):
            J[n] = J[n] * [0, 1, 1]
        self.fingers = {S: [(f - [0, 0, z0]) * k for f in fs] for S, fs in fingers.items()}

        # ------------------------------------------------ merge to game bones
        G = np.zeros((len(v), len(BONES)))
        for j, n in enumerate(names):
            side = ".L" if n.endswith("_l") else ".R"
            base = n[:-2] if n[-2:] in ("_l", "_r") else n
            if base in ("Root", "pelvis"):
                G[:, B["hips"]] += W[:, j]
            elif base == "spine_01":
                G[:, B["hips"]] += W[:, j] * .3
                G[:, B["spine"]] += W[:, j] * .7
            elif base == "spine_02":
                G[:, B["spine"]] += W[:, j]
            elif base == "spine_03":
                G[:, B["chest"]] += W[:, j]
            elif base == "clavicle":
                G[:, B["chest"]] += W[:, j] * .75
                G[:, B["upper_arm" + side]] += W[:, j] * .25
            elif base == "neck_01":
                G[:, B["neck"]] += W[:, j]
            elif base == "head":
                G[:, B["head"]] += W[:, j]
            elif base == "upperarm":
                G[:, B["upper_arm" + side]] += W[:, j]
            elif base == "lowerarm":
                G[:, B["forearm" + side]] += W[:, j]
            elif base == "thigh":
                G[:, B["thigh" + side]] += W[:, j]
            elif base == "calf":
                G[:, B["shin" + side]] += W[:, j]
            elif base in ("foot", "ball"):
                G[:, B["foot" + side]] += W[:, j]
            else:
                G[:, B["hand" + side]] += W[:, j]

        # ------------------------------------------------ skin masks from MakeHuman's UV paint maps
        quads = faces["body"]
        vuv = np.zeros((len(v), 2))
        for f, fu in zip(quads, fuv["body"]):
            for i, u in zip(f, fu):
                vuv[i] = uvs[u]
        self.masks = {}
        for key in ("lips", "eyelids", "ears", "face", "fingernails"):
            img = np.asarray(Image.open(os.path.join(DATA, "textures", f"mpfb_{key}.jpg")).convert("L"), float) / 255
            h_, w_ = img.shape
            x = np.clip((vuv[:, 0] * (w_ - 1)).astype(int), 0, w_ - 1)
            y = np.clip(((1 - vuv[:, 1]) * (h_ - 1)).astype(int), 0, h_ - 1)
            m = img[y, x]
            full = np.zeros(len(v))
            full[body_ids] = m[body_ids]
            self.masks[key] = full

        self.H = H
        self.v = posed
        self.J = J
        self.W = G
        self.faces = {k_: faces[k_] for k_ in ("body", "helper-l-eye", "helper-r-eye")}
        self.body_ids = body_ids
