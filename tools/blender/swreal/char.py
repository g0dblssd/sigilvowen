"""A character: a morphed MakeHuman body plus layered clothing, armour, hair and gear.

Exposes the joints and weight helpers that the plate, weapon and accessory builders in
swlib.gear are written against."""
import math
import random

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree

from swlib.core import Model, Part, V, bezier, blend, box, loft, smooth, srgb, surface, tube, ring_band
from swlib.rig import Skeleton

from . import mesh as M
from .human import B, BONES, Human, macro
from . import tex


class D:
    """Dense body attributes used by region fields."""


def smooth01(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def AND(*f):
    return np.minimum.reduce(np.broadcast_arrays(*f))


def OR(*f):
    return np.maximum.reduce(np.broadcast_arrays(*f))


class Char:
    # ------------------------------------------------------------ weights
    def torso_w(self, p):
        z = p.z / self.H
        if z < .555:
            return {"hips": 1}
        if z < .625:
            return blend({"hips": 1}, {"spine": 1}, smooth((z - .555) / .07))
        if z < .66:
            return {"spine": 1}
        if z < .72:
            return blend({"spine": 1}, {"chest": 1}, smooth((z - .66) / .06))
        return {"chest": 1}

    def lower_w(self, p):
        """Robes, tabards and skirts: follow the hips, lean towards the legs lower down."""
        h = self.H
        hipz = .54 * h
        if p.z >= hipz:
            return self.torso_w(p)
        t = smooth(min(1.0, (hipz - p.z) / (hipz - .30 * h)))
        leg = .82 * t
        side = max(0.0, min(1.0, .5 + p.x / (.11 * h)))
        low = max(0.0, min(1.0, (.30 * h - p.z) / (.20 * h)))
        return {"hips": 1 - leg,
                "thigh.L": leg * side * (1 - .6 * low), "thigh.R": leg * (1 - side) * (1 - .6 * low),
                "shin.L": leg * side * .6 * low, "shin.R": leg * (1 - side) * .6 * low}

    def __init__(self, name, H=1.86, sex=1.0, age=.15, muscle=.6, weight=.5, race=(0, 0, 1), details=None,
                 seed=1, grip=1.0, head_scale=1.0, bulk=None, arm_out=.035, stretch=1.0, head_size=1.0):
        self.name = name
        self.H = H
        self.female = sex < .5
        self.m = Model(name, seed)
        self.seed = seed
        h = Human(H, macro(sex, age, muscle, weight, race), details, grip=grip, arm_out=arm_out, stretch=stretch, head_size=head_size)
        self.human = h
        J = h.J
        self.J = J
        self.bulk = bulk or 1.0 + (muscle - .5) * .35 + (weight - .5) * .45
        self.leg_bulk = self.bulk
        self.chest = 1.0 + (muscle - .5) * .3 + (weight - .5) * .3 - (.07 if self.female else 0)
        self.head_scale = head_scale
        self.j = {k: V(tuple(v)) for k, v in J.items()}
        eye = J["eye.L"]
        self.eye_y, self.eye_z = float(eye[1]), float(eye[2])
        self.eye_x = float(eye[0])
        # anchor for the hood/helm builders, which measure from the old head origin
        self.j["head"] = V((0, self.eye_y + .045 * H, self.eye_z - .0495 * H))
        self.skel = self._skeleton()

        # ----------------------------------------------- dense body (body faces only)
        ids = h.body_ids
        remap = -np.ones(len(h.v), int)
        remap[ids] = np.arange(len(ids))
        tris = []
        for f in h.faces["body"]:
            a, b, c, d = (remap[i] for i in f)
            tris += [(a, b, c), (a, c, d)]
        self.DF = np.array(tris)
        self.DV = h.v[ids]
        self.DW = h.W[ids]
        self.DM = {k: m[ids] for k, m in h.masks.items()}
        self.DN = M.normals(self.DV, self.DF)
        self.d = self._fields()
        self.covered = np.full(len(ids), -1.0)
        self.layers = []
        self.tree = cKDTree(self.DV)
        torso = (self.d.arm < .3) & (self.d.head < .5)
        self.shell = []                       # (V, F) layers that belts, straps and skirts wrap around
        self._add_shell(self.DV, self.DF[torso[self.DF].all(1)])

    # ------------------------------------------------------------ setup
    def _skeleton(self):
        J, H = {k: V(tuple(v)) for k, v in self.J.items()}, self.H
        sk = Skeleton()
        sk.bone("root", (0, 0, 0), (0, 0, .12 * H))
        sk.bone("hips", J["hips"], J["spine"], "root")
        sk.bone("spine", J["spine"], J["chest"], "hips")
        sk.bone("chest", J["chest"], J["neck"], "spine")
        sk.bone("neck", J["neck"], J["head"], "chest")
        sk.bone("head", J["head"], J["top"], "neck")
        for side in (".L", ".R"):
            sk.bone("upper_arm" + side, J["shoulder" + side], J["elbow" + side], "chest")
            sk.bone("forearm" + side, J["elbow" + side], J["wrist" + side], "upper_arm" + side)
            sk.bone("hand" + side, J["wrist" + side], J["tip" + side], "forearm" + side)
            sk.bone("thigh" + side, J["hip" + side], J["knee" + side], "hips")
            sk.bone("shin" + side, J["knee" + side], J["ankle" + side], "thigh" + side)
            sk.bone("foot" + side, J["ankle" + side], J["toe" + side], "shin" + side)
            sk.feet.append(("foot" + side, J["toe" + side].copy()))
            sk.feet.append(("foot" + side, V((J["heel" + side].x, J["heel" + side].y, .012 * H))))
        sk.bone("cape1", (0, .085 * H, .795 * H), (0, .12 * H, .52 * H), "chest")
        sk.bone("cape2", (0, .12 * H, .52 * H), (0, .14 * H, .22 * H), "cape1")
        return sk

    def _fields(self):
        d = D()
        H, W, P = self.H, self.DW, self.DV
        d.x, d.y, d.z = (P[:, 0] / H, P[:, 1] / H, P[:, 2] / H)

        def w(*names):
            return W[:, [B[n + s] for n in names for s in (".L", ".R")]].sum(1)

        d.ua, d.fa, d.hand = w("upper_arm"), w("forearm"), w("hand")
        d.arm = d.ua + d.fa + d.hand
        d.thigh, d.shin, d.foot = w("thigh"), w("shin"), w("foot")
        d.leg = d.thigh + d.shin + d.foot
        d.head = W[:, B["head"]]
        d.neck = W[:, B["neck"]]
        d.left = (P[:, 0] > 0).astype(float)

        def along(a, b):
            out = np.zeros(len(P))
            for s in (".L", ".R"):
                m = P[:, 0] > 0 if s == ".L" else P[:, 0] <= 0
                p0, p1 = self.J[a + s], self.J[b + s]
                ax = p1 - p0
                out[m] = (P[m] - p0) @ ax / (ax @ ax)
            return out

        d.tua = along("shoulder", "elbow")
        d.tfa = along("elbow", "wrist")
        d.tth = along("hip", "knee")
        d.tsh = along("knee", "ankle")
        # arm coordinate: 0 shoulder, 1 elbow, 2 wrist
        d.armt = np.where(d.arm > .3, np.where(d.tfa > 0, 1 + d.tfa, np.minimum(d.tua, 1.0)), -1.0)
        # leg coordinate: 0 hip, 1 knee, 2 ankle
        d.legt = np.where(d.tsh > 0, 1 + d.tsh, np.minimum(d.tth, 1.0))
        d.dz = (P[:, 2] - self.eye_z) / H
        d.dy = (P[:, 1] - self.eye_y) / H
        return d

    def weights_at(self, P):
        d, i = self.tree.query(P, k=4)
        w = 1 / (d + .004) ** 2
        w /= w.sum(1, keepdims=True)
        return (self.DW[i] * w[..., None]).sum(1)

    def _add_shell(self, V_, F):
        self.shell.append((np.array(V_), np.array(F)))
        self._bvh = None

    def bvh(self):
        if self._bvh is None:
            verts, faces, off = [], [], 0
            for v, f in self.shell:
                verts += v.tolist()
                faces += (f + off).tolist()
                off += len(v)
            self._bvh = BVHTree.FromPolygons(verts, faces)
        return self._bvh

    # ------------------------------------------------------------ parts
    def part(self, V_, F, weights, colour, material, double=False):
        """Add a triangle mesh. weights: matrix over BONES, bone name, dict or callable."""
        if isinstance(weights, np.ndarray):
            weights = [{BONES[j]: float(row[j]) for j in np.nonzero(row > .01)[0]} for row in weights]
        if isinstance(colour, np.ndarray) and colour.ndim == 2:
            colour = [tuple(c) for c in colour]
        p = Part(V_.tolist(), F.tolist(), weights, colour, material, double)
        return self.m.add(p)

    def cover(self, field, off=.006, mat="cloth", colour="#444444", tris=900, smooth=0, rim=None, folds=0.0,
              hide=True, shell=True, ridge=0.0, taper=None, grow=None, bust=False):
        """A garment or plate made from the body region where field(d) > 0, pushed out by `off` metres."""
        d = self.d
        f = field(d)
        if self.female and smooth >= 7:
            smooth *= 3                       # plate and leather do not follow every curve
        A = np.hstack([self.DN, self.DW, f[:, None]])
        V_, F, A = M.clip(self.DV, self.DF, f, A)
        if len(F) == 0:
            return None
        base = V_.copy()
        N0 = A[:, :3] / (np.linalg.norm(A[:, :3], axis=1, keepdims=True) + 1e-9)
        if smooth:
            V_ = M.smooth(V_, F, smooth)
        N = M.normals(V_, F)
        offset = np.full(len(V_), off)
        if grow is not None:
            offset = offset + grow(V_ / self.H)
        sunk = np.maximum(0, -((V_ - base) * N0).sum(1))
        V_ = V_ + N * offset[:, None] + N0 * sunk[:, None]
        if folds:
            a = np.arctan2(V_[:, 0], V_[:, 1] + 1e-6)
            wave = (np.sin(a * 17 + V_[:, 2] * 31) * .5 + (tex.noise(V_.astype(np.float32), 17.0, self.seed) - .5) * 2)
            V_ = V_ + N * (np.clip(wave, -.6, 1) * folds)[:, None]
        if bust and self.female:
            # one rounded front instead of following the body underneath
            H = self.H
            zone = (np.abs(V_[:, 2] / H - .715) < .075) & (np.abs(V_[:, 0]) < .085 * H) & (V_[:, 1] < 0)
            if zone.any():
                tip = V_[zone, 1].min() + .004 * H
                x, dz = V_[zone, 0] / (.10 * H), (V_[zone, 2] / H - .722) / .075
                V_[zone, 1] = np.minimum(V_[zone, 1], tip + (x ** 2 + dz ** 2 * 1.0) * .034 * H)
        if ridge:
            front = smooth01(.0, -.05 * self.H, V_[:, 1]) * np.exp(-(V_[:, 0] / (.014 * self.H)) ** 2)
            V_[:, 1] -= front * ridge
        W = A[:, 3:3 + len(BONES)]
        if shell:
            torso_like = W[:, [B[b + s] for b in ("upper_arm", "forearm", "hand") for s in (".L", ".R")]].sum(1) < .3
            sel = F[torso_like[F].all(1)]
            if len(sel):
                self._add_shell(V_, sel)
        if tris and len(F) > tris:
            V2, F2 = M.decimate(V_, F, tris)
            W = self._transfer(V_, W, V2)
            V_, F = V2, F2
        depth = off * .9 + .004 if rim is None else rim
        if hide:
            self.covered = np.maximum(self.covered, f)
        self.layers.append((V_, F, W, colour, mat, off, f, depth, hide))

    def finalize(self):
        """Emit the garments, dropping whatever a later, thicker layer hides completely."""
        for n, (V_, F, W, colour, mat, off, f, depth, hide) in enumerate(self.layers):
            above = [l[6] for l in self.layers[n + 1:] if l[8] and l[5] >= off]
            if above:
                over = np.maximum.reduce(above)
                _, i = self.tree.query(V_, k=1)
                field = .016 - over[i]
                if (field < 0).any():
                    V_, F, W = M.clip(V_, F, field, W)
            if len(F) >= 4:
                V_, F, W = M.rim(V_, F, W, depth)
                self.part(V_, F, W, colour, mat)
        self.layers = []

    @staticmethod
    def _transfer(V0, W, V1):
        d, i = cKDTree(V0).query(V1, k=3)
        w = 1 / (d + .002) ** 2
        w /= w.sum(1, keepdims=True)
        return (W[i] * w[..., None]).sum(1)

    def skin(self, colour, tris=2600, head_tris=2700, head=True, hands=True, mat="skin", margin=.012):
        """Whatever the clothes leave bare (call after all covers)."""
        d = self.d
        is_head = OR(d.head - .45, AND(d.neck - .3, d.z - .862))
        hidden = self.covered
        for region, target, is_h in ((AND(-is_head, margin - hidden), tris, False), (AND(is_head, margin - hidden), head_tris if head else 0, True)):
            if not target:
                continue
            A = np.hstack([self.DW])
            V_, F, W = M.clip(self.DV, self.DF, region, A)
            if len(F) < 4:
                continue
            V0, W0 = V_, W
            n_tris = max(150, int(target * (1 if is_h else min(1.0, len(F) / 6000 + .25))))
            V_, F = M.decimate(V_, F, n_tris)
            p = self.part(V_, F, self._transfer(V0, W0, V_), colour, mat)
            p.head = is_h

    def eyes(self, sclera="#8f8578"):
        h = self.human
        for g in ("helper-l-eye", "helper-r-eye"):
            quads = h.faces[g]
            ids = sorted({i for f in quads for i in f})
            remap = {i: n for n, i in enumerate(ids)}
            F = np.array([t for f in quads for t in ((remap[f[0]], remap[f[1]], remap[f[2]]), (remap[f[0]], remap[f[2]], remap[f[3]]))])
            V_, F = M.decimate(h.v[ids], F, 90)
            p = self.part(V_, F, "head", sclera, "eye")
            p.head = True

    def painter(self, iris="#4a3420", lips="#6e3a34", brows="#241a14", stubble=None, scars=0, pale=0.0,
                warpaint=None, blood=0.0, glow=None, rot=0.0, veins=0.0):
        """Per-texel face and body painting used by the baker."""
        H = self.H
        tree, DM = self.tree, self.DM
        e = [np.array(self.J["eye" + s], np.float32) for s in (".L", ".R")]
        rng = random.Random(self.seed + 3)
        col = lambda x: np.array([int(x[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
        cuts = []
        for _ in range(scars):
            a = np.array([rng.uniform(-.03, .03) * H, self.eye_y, self.eye_z + rng.uniform(-.06, .04) * H])
            cuts.append((a, a + [rng.uniform(-.025, .025) * H, 0, rng.uniform(-.05, .05) * H]))

        def paint(p, c, r, eye=False):
            if eye:
                for ep in e:
                    m = np.linalg.norm(p - ep, axis=1) < .03 * H
                    q = p[m] - ep
                    rr = np.hypot(q[:, 0], q[:, 2])
                    front = q[:, 1] < 0
                    iris_m = (rr < .0036 * H) & front
                    pupil = (rr < .0015 * H) & front
                    sub = c[m]
                    sub[iris_m] = col(glow if glow else iris)
                    sub[pupil] = .02
                    c[m] = sub
                return c, r
            d, i = tree.query(p, k=3)
            w = 1 / (d + .0015) ** 2
            w /= w.sum(1, keepdims=True)

            def mask(name):
                return (DM[name][i] * w).sum(1).astype(np.float32)

            def toward(c, target, amount):
                return c + (target - c) * np.clip(amount, 0, 1)[:, None]

            if pale:
                grey = c @ np.array([.3, .59, .11], np.float32)
                c = toward(c, np.stack([grey * 1.02, grey * 1.0, grey * 1.02], 1), np.full(len(p), pale, np.float32))
            face = mask("face")
            dz = (p[:, 2] - self.eye_z) / H
            dy = (p[:, 1] - self.eye_y) / H
            front = smooth01(.045, .005, dy)
            c = toward(c, col(lips), mask("lips") * .8 * (1 - pale * .5))
            c = toward(c, c * np.array([.82, .6, .58], np.float32), mask("eyelids") * .6)
            c = toward(c, c * np.array([1.08, .80, .76], np.float32), mask("ears") * .5)
            nose = np.exp(-((p[:, 0] / (.014 * H)) ** 2) - ((dz + .03) / .016) ** 2) * front
            c = toward(c, c * np.array([1.08, .80, .76], np.float32), nose * .6)
            for ep in e:
                q = (p - ep) / H
                socket = np.exp(-(q[:, 0] / .017) ** 2 - (q[:, 2] / .011) ** 2) * front
                c = c * (1 - .20 * socket * (1 + pale))[:, None]
                # lash line and eyebrow
                lash = np.exp(-(q[:, 0] / .0085) ** 2 - ((q[:, 2] - .0026 - .0010 * (1 - (q[:, 0] / .008) ** 2)) / .0011) ** 2) * front
                c = toward(c, col(brows or "#2a2018") * .6, lash * .8)
                if brows:
                    arc = .0125 - 2.6 * (q[:, 0]) ** 2 + .12 * np.abs(q[:, 0]) * .2
                    brow = np.exp(-(q[:, 0] / .0135) ** 4 - ((q[:, 2] - arc) / .0030) ** 2) * front
                    hairs = tex.noise(p * np.array([1.0, 1.0, .35], np.float32), 900.0, 3)
                    c = toward(c, col(brows), brow * (.35 + 1.1 * hairs))
            if stubble:
                area = smooth01(-.026, -.040, dz) * smooth01(.06, .035, dy) * smooth01(-.11, -.085, dz)
                area *= 1 - mask("lips")
                dots = smooth01(.42, .72, tex.noise(p, 700.0, 7))
                c = toward(c, col(stubble), area * (.30 + .55 * dots))
            for a, b in cuts:
                ab = b - a
                t = np.clip(((p - a) * [1, 0, 1]) @ ab / (ab @ ab), 0, 1)
                dist = np.linalg.norm((p - (a + ab * t[:, None])) * [1, 0, 1], axis=1) / H
                line = np.exp(-(dist / .0016) ** 2) * front * (np.abs(dz) < .1)
                c = toward(c, c * np.array([1.25, .78, .74], np.float32) + .03, line * .9)
            if veins:
                v = 1 - smooth01(.0, .03, np.abs(tex.fbm(p, 24.0, 51) - .5))
                c = toward(c, c * np.array([.55, .5, .72], np.float32), v * veins)
            if rot:
                patch = smooth01(.56, .70, tex.fbm(p, 9.0, 61))
                c = toward(c, np.array([.22, .17, .12], np.float32), patch * rot)
                sores = smooth01(.68, .76, tex.fbm(p, 30.0, 62))
                c = toward(c, np.array([.30, .05, .04], np.float32), sores * rot)
                r = r - .25 * sores * rot
            if warpaint:
                stripes = np.maximum(np.exp(-((dz + .002 * np.sin(p[:, 0] * 90)) / .011) ** 2) * front * (np.abs(dz) < .1),
                                     np.exp(-((np.abs(p[:, 0]) - .035 * H + (p[:, 2] - .72 * H) * .35) / (.008 * H)) ** 2) * (p[:, 2] < .82 * H))
                flake = smooth01(.3, .6, tex.fbm(p, 45.0, 71))
                c = toward(c, col(warpaint), stripes * (.45 + .5 * flake))
            if blood:
                splat = smooth01(.62, .70, tex.fbm(p, 13.0, 81)) * smooth01(.45, .62, tex.fbm(p, 4.0, 82))
                c = toward(c, np.array([.20, .015, .01], np.float32), splat * blood)
                r = r - .2 * splat * blood
            return c, r

        return paint

    # ------------------------------------------------------- hair and beard
    HAIRLINE = ([-.03, .000, .016, .030, .046, .062, .085, .2], [.040, .038, .030, .014, .018, -.020, -.038, -.040])

    def _hair_field(self, raise_=0.0):
        d = self.d
        line = np.interp(d.dy, *self.HAIRLINE) + raise_
        jag = (tex.noise(self.DV.astype(np.float32), 110.0, self.seed) - .5) * .008
        return AND(d.dz - line + jag, d.head + d.neck - .5)

    def hair(self, colour="#3a2618", length=0.0, locks=40, volume=.008, wild=0.0, cap=True, raise_=0.0, part=True):
        """Scalp shell plus locks that fall with gravity over the head and shoulders."""
        H, rng = self.H, random.Random(self.seed + 17)
        field = self._hair_field(raise_)
        if cap:
            crown = self.eye_z + .02 * H
            self.cover(lambda d: field, off=volume * .7, mat="hair", colour=colour, tris=600, rim=.002, hide=False, shell=False,
                       grow=lambda P: volume * smooth01(crown / H, crown / H + .03, P[:, 2]) * (.4 + tex.noise(P.astype(np.float32), 55.0, self.seed)))
        ids = np.nonzero(field > .002)[0]
        if not len(ids) or not locks:
            return
        verts = self.DV.tolist()
        head_tree = self._skin_tree()
        col = np.array(srgb(colour))
        for n in range(int(locks * 1.3)):
            i = int(ids[rng.randrange(len(ids))])
            p = Vector(self.DV[i])
            nrm = Vector(self.DN[i])
            p = p + nrm * (volume * .8)
            back = max(0.0, min(1.0, (p.y - self.eye_y) / (.07 * H)))
            total = (.035 + length * (.35 + .65 * back)) * H * rng.uniform(.75, 1.2) + .02 * H
            steps = 6
            pts = [p.copy()]
            flow = Vector((math.copysign(.55, p.x) * (1 - back * .6), .55, -.45)).normalized()
            for s in range(steps):
                g = min(1.0, (s + 1) / 3.0)
                direction = flow.lerp(Vector((math.copysign(wild * rng.random(), p.x), wild * rng.uniform(-.4, .6), -1)), g).normalized()
                p = p + direction * (total / steps)
                hit = head_tree.find_nearest(p)
                if hit[0] is not None:
                    q, qn = hit[0], hit[1]
                    lift = volume * (1.0 + .8 * rng.random()) + wild * .02 * s
                    if (p - q).dot(qn) < lift:
                        p = q + qn * lift
                # never fall across the face
                if p.y < self.eye_y + .02 * H and abs(p.x) < .045 * H and p.z < self.eye_z + .035 * H:
                    p.x = math.copysign(.048 * H, p.x)
                pts.append(p.copy())
            width = rng.uniform(.0030, .0060) * H
            radii = [width * .6, width, width * .9, width * .75, width * .55, width * .3, width * .03]
            shade = rng.uniform(.7, 1.35)
            c = tuple(np.minimum(1, col * shade))
            z_w = lambda v: ({"head": 1} if v.z > self.eye_z - .09 * H else {"chest": .7, "head": .3})
            self.m.add(tube(pts, radii, 3, "hair", c, z_w, cap=(False, False), flat=.3))

    def _skin_tree(self):
        if not hasattr(self, "_st"):
            self._st = BVHTree.FromPolygons(self.DV.tolist(), self.DF.tolist())
        return self._st

    def beard(self, colour="#2e2016", length=.05, moustache=True, tufts=40):
        H, rng = self.H, random.Random(self.seed + 29)
        d = self.d
        lips = self.DM["lips"]
        jag = (tex.noise(self.DV.astype(np.float32), 140.0, self.seed) - .5) * .006
        f = AND(-d.dz - .036 + jag, d.dz + .092, .048 - d.dy, d.head + d.neck * .6 - .5, (.35 - lips) * .05,
                self.DM["face"] * .05 + .02 - np.maximum(0, d.dz + .07) * 0)
        if moustache:
            m = AND(-d.dz - .0325, d.dz + .046, .0 - d.dy + .012, .020 - np.abs(d.x), (.35 - lips) * .05)
            f = OR(f, m)
        self.cover(lambda d_: f, off=.006, mat="hair", colour=colour, tris=600, rim=.002, hide=False, shell=False,
                   grow=lambda P: .003 * tex.noise(P.astype(np.float32), 80.0, self.seed + 1) + np.clip((self.eye_z / H - .06 - P[:, 2]) * H * .4, 0, .010))
        ids = np.nonzero((f > .003) & (d.dz < -.055))[0]
        col = np.array(srgb(colour))
        for n in range(tufts if len(ids) else 0):
            i = int(ids[rng.randrange(len(ids))])
            p = Vector(self.DV[i]) + Vector(self.DN[i]) * .006
            l = length * H * rng.uniform(.4, 1.0) * max(.25, 1 - abs(p.x) / (.06 * H))
            end = p + Vector((-p.x * .25, -.006 * H - rng.uniform(0, .008) * H, -l))
            mid = p.lerp(end, .45) + Vector(self.DN[i]) * .008
            shade = rng.uniform(.7, 1.35)
            self.m.add(tube([p, mid, end], [.0026 * H, .0032 * H, .0003 * H], 3, "hair", tuple(np.minimum(1, col * shade)),
                            {"head": 1}, cap=(False, False), flat=.45))

    # ------------------------------------------------------ wrapping layers
    def surface_point(self, z, angle, grow=0.0, centre=None):
        """Outermost point of the clothed torso at height z (metres), angle 0 = front."""
        cy = self.axis_y(z)
        direction = Vector((math.sin(angle), -math.cos(angle), 0))
        origin = Vector((0, cy, z)) + direction * .9
        hit = self.bvh().ray_cast(origin, -direction, .9)
        if hit[0] is None:
            return Vector((0, cy, z)) + direction * (.07 * self.H)
        return hit[0] + direction * grow

    def axis_y(self, z):
        J = self.J
        return float(np.interp(z, [J["hips"][2], J["spine"][2], J["chest"][2], J["neck"][2]],
                               [J["hips"][1], J["spine"][1], J["chest"][1], J["neck"][1]]))

    def band(self, z, width, colour="#2b1c13", mat="leather", grow=.008, thick=.008, segs=28, tilt=0.0, sag=0.0, weights=None):
        """A belt or wrap hugging the outermost layer."""
        pts = []
        for i in range(segs):
            a = math.tau * i / segs
            zz = z + tilt * math.sin(a) - sag * max(0, math.cos(a))
            zs = (zz - width / 2, zz, zz + width / 2)
            far = max((self.surface_point(q, a, grow) for q in zs), key=lambda p: math.hypot(p.x, p.y - self.axis_y(zz)))
            pts.append((far, a, zz))
        verts, faces = [], []
        for p, a, zz in pts:
            o = Vector((math.sin(a), -math.cos(a), 0)) * thick
            verts += [Vector((p.x, p.y, zz - width / 2)), Vector((p.x, p.y, zz - width * .36)) + o,
                      Vector((p.x, p.y, zz + width * .36)) + o, Vector((p.x, p.y, zz + width / 2))]
        for i in range(segs):
            for k in range(3):
                a, b = i * 4 + k, ((i + 1) % segs) * 4 + k
                faces.append((a, b, b + 1, a + 1))
        return self.m.add(Part(verts, faces, weights or self.torso_w, colour, mat))

    def strap(self, z0, z1, a0, a1, width=.028, colour="#2b1c13", mat="leather", grow=.008, n=16):
        """A strap running over the torso from (z0, angle a0) to (z1, angle a1), degrees."""
        path = []
        for i in range(n + 1):
            t = i / n
            path.append(self.surface_point(z0 + (z1 - z0) * t, math.radians(a0 + (a1 - a0) * t), grow))
        verts, faces = [], []
        for i, p in enumerate(path):
            tan = (path[min(i + 1, n)] - path[max(i - 1, 0)]).normalized()
            out = Vector((p.x, p.y - self.axis_y(p.z), 0)).normalized()
            side = tan.cross(out).normalized() * width / 2
            verts += [p - side - out * .004, p - side * .8 + out * .004, p + side * .8 + out * .004, p + side - out * .004]
        for i in range(n):
            for k in range(3):
                a = i * 4 + k
                faces.append((a, a + 1, a + 5, a + 4))
        self.m.add(Part(verts, faces, self.torso_w, colour, mat))
        return path

    def pouch(self, angle, z, size=1.0, colour="#3a2618", grow=.006):
        H = self.H
        p = self.surface_point(z, math.radians(angle), grow + .012 * H * size)
        w, d_, h = .042 * H * size, .026 * H * size, .052 * H * size
        rot = math.radians(angle)
        for part in (box((0, 0, 0), (w, d_, h), colour, "hips", "leather", bevel=d_ * .35, taper=.85),
                     box((0, -d_ * .5, h * .28), (w * 1.04, d_ * .2, h * .36), colour, "hips", "leather", bevel=.003)):
            part.flat = False
            part.rot("Z", math.degrees(rot))
            self.m.add(part.move(p - V((0, 0, h * .5))))
        self.m.add(box(p + V((math.sin(rot), -math.cos(rot), 0)) * d_ * .7 - V((0, 0, h * .42)),
                       (w * .16, w * .16, w * .22), "#8c6a38", "hips", "gold", bevel=.002))

    def rivets(self, z, angles, colour="#9a8a6a", grow=.006, r=.006, mat="gold"):
        for a in angles:
            p = self.surface_point(z, math.radians(a), grow)
            out = Vector((p.x, p.y - self.axis_y(z), 0)).normalized()
            self.m.add(tube([p - out * .006, p + out * .004, p + out * r], [r, r, r * .25], 6, mat, colour, self.torso_w(p)))

    # ------------------------------------------------------------- cloth
    def skirt(self, colour, z0=.585, z1=.27, flare=1.3, gap=0.0, ragged=0.0, grow=.010, seg=40, mat="cloth",
              arc=None, folds=1.0, rows=10, trim=None):
        """Robe skirt, coat tails or fauld from the waist down. gap opens the front (degrees)."""
        H = self.H
        rng = random.Random(self.seed + int(z0 * 1000) + seg)
        cut = [rng.random() for _ in range(seg + 1)]
        cut = [(cut[i - 1] + 2 * cut[i] + cut[(i + 1) % len(cut)]) / 4 for i in range(len(cut))]
        a0, a1 = arc if arc else (gap / 2, 360 - gap / 2)
        full = not arc and gap == 0
        angles = [math.radians(a0 + (a1 - a0) * i / seg) for i in range(seg + 1)]
        base = [self.surface_point(z0 * H, a, grow) for a in angles]
        hip = [max((self.surface_point(q * H, a, grow) for q in (z0, z0 - .035, z0 - .07, .50) if q <= z0), key=lambda p: p.xy.length)
               for a in angles]

        def fn(u, v):
            i = min(seg, int(round(u * seg)))
            a = angles[i]
            z = (z0 + (z1 - z0) * v) * H
            t = min(1.0, v * 3.5)
            r0 = base[i].lerp(Vector((hip[i].x, hip[i].y, base[i].z)), t)
            cy = self.axis_y(z0 * H)
            radial = Vector((r0.x, r0.y - cy, 0))
            drop = max(0.0, v - .2) / .8
            k = 1 + (flare - 1) * drop
            fold = math.sin(a * 11 + math.sin(a * 3) * 2) * .012 * H * v * folds
            p = Vector((0, cy, z)) + radial * k + radial.normalized() * fold
            if v > .8:
                p.z += ragged * H * (cut[i] * 1.2 + .14 * (i % 2)) * ((v - .8) / .2) ** 1.5
            return p

        def grid(u, v):
            return fn(u, v)

        part = surface(grid, seg, rows, mat, colour, self.lower_w, closed_u=False)
        self.m.add(part)
        if trim:
            for v in (.96,):
                pts = [fn(i / seg, v) for i in range(seg + 1)]
                self.m.add(tube(pts, .0045 * H, 4, "gold", trim, self.lower_w, cap=(False, False)))
        return part

    def tabard(self, colour, z0=.60, z1=.24, width=.075, back=True, grow=.018, trim=None, ragged=.02, mat="cloth"):
        H = self.H
        rng = random.Random(self.seed + 5)
        for front in ((1, -1) if back else (1,)):
            a = 0 if front > 0 else math.pi
            top = self.surface_point(z0 * H, a, grow)
            low = self.surface_point(.50 * H, a, grow + .012)
            y_top = top.y
            y_low = min(top.y, low.y) if front > 0 else max(top.y, low.y)
            cut = [rng.random() for _ in range(7)]

            def fn(u, v, front=front, y_top=y_top, y_low=y_low, cut=cut):
                x = (u - .5) * width * H * (1 + .3 * v)
                y = y_top + (y_low - y_top) * min(1, v * 2.5) - front * .045 * H * max(0, v - .25)
                y += -front * math.sin(u * math.pi * 3 + v * 5) * .006 * H * v
                z = (z0 + (z1 - z0) * v) * H + ragged * H * cut[int(round(u * 6))] * v ** 4
                return Vector((x, y, z))

            self.m.add(surface(fn, 6, 9, mat, colour, self.lower_w))
            if trim:
                for edge in (0.0, 1.0):
                    self.m.add(tube([fn(edge, j / 9) + Vector((0, -front * .003, 0)) for j in range(10)], .004 * H, 4, "gold", trim, self.lower_w))

    def cape(self, colour, length=.62, width=1.0, ragged=.05, top=.815, seg=20, rows=14, flare=1.35, mat="cloth", folds=1.0):
        H = self.H
        rng = random.Random(self.seed + 41)
        cut = [rng.random() for _ in range(seg + 1)]
        backs = []
        for q in (.815, .78, .72, .66, .58, .52):
            backs.append(max(self.surface_point(q * H, math.radians(a), 0).y for a in (150, 180, 210)))
        half0 = max(abs(self.J["shoulder.L"][0]) * 1.05, .10 * H) * width

        def fn(u, v):
            x = (u - .5) * 2
            z = top * H - v * length * H
            back = float(np.interp(z / H, [.52, .58, .66, .72, .78, .815], backs[::-1]))
            half = half0 * (1 + (flare - 1) * v)
            y = back + .018 * H + .085 * H * v ** 1.2 - (x * x) * .050 * H * (1 - v * .7)
            y += math.sin(u * math.pi * 9 + math.sin(u * 7) * 1.5) * .016 * H * min(1, v * 2.5) * folds
            if v < .08:
                y -= (1 - v / .08) * .015 * H
            z += (1 - x * x) * .012 * H * (1 - v)
            if v > .75:
                z += ragged * H * (cut[int(round(u * seg))] + .15 * (int(round(u * seg)) % 2)) * ((v - .75) / .25) ** 2
            return Vector((x * half, y, z))

        def weights(p):
            z = p.z / H
            if z > .74:
                t = min(1, (z - .74) / .06)
                return {"cape1": 1 - t, "chest": t}
            if z > .55:
                return {"cape1": 1}
            if z > .40:
                t = (z - .40) / .15
                return {"cape2": 1 - t, "cape1": t}
            return {"cape2": 1}

        self.m.add(surface(fn, seg, rows, mat, colour, weights))
        # thick rolled collar where it hangs from the shoulders
        self.m.add(tube([fn(i / 10, 0) for i in range(11)], .011 * H, 6, mat, colour, {"chest": 1}))

    def fur(self, colour="#3a3026", z=.80, size=1.0, tufts=150, droop=.045):
        """Fur mantle over the shoulders: a padded shell bristling with tufts."""
        H, rng = self.H, random.Random(self.seed + 53)
        d = self.d
        jag = (tex.noise(self.DV.astype(np.float32), 30.0, self.seed) - .5) * .03
        f = AND(d.z - (z - .055 * size) + jag, .865 - d.z + jag * .3, .55 - d.fa - np.maximum(0, d.tua - .45 * size), .5 - d.head)
        self.cover(lambda d_: f, off=.026 * size, mat="fur", colour=colour, tris=700, smooth=6, hide=False, shell=True, folds=.006)
        ids = np.nonzero(f > .004)[0]
        col = np.array(srgb(colour))
        for n in range(tufts):
            i = int(ids[rng.randrange(len(ids))])
            nr = Vector(self.DN[i])
            p = Vector(self.DV[i]) + nr * (.024 * size)
            tip = p + nr * .025 * size + Vector((rng.uniform(-.012, .012), rng.uniform(-.012, .012), -droop * rng.uniform(.5, 1.3)))
            w = self.weights_at(np.array([p]))[0]
            ws = {BONES[j]: float(w[j]) for j in np.nonzero(w > .03)[0]}
            shade = rng.uniform(.6, 1.6)
            self.m.add(tube([p - nr * .01, p.lerp(tip, .5) + nr * .012, tip], [.012 * size, .008 * size, .0008], 3, "fur",
                            tuple(np.minimum(1, col * shade)), ws, cap=(False, False), flat=.5))
