"""Reusable garments and plates, expressed as body regions."""
import math

import numpy as np

from swlib.core import V, box, extrude, horn, tube
from .char import AND, OR, smooth01

GOLD = "#8a7040"
BRONZE = "#6e5636"
STEEL = "#8b9096"
DARKSTEEL = "#4d5159"
IRON = "#45413d"
LEATHER = "#4a3222"
LEATHER_D = "#2a1e16"
BONE = "#a89c82"


def torso(z0, z1):
    return lambda d: AND(d.z - z0, z1 - d.z, .42 - d.arm)


def shirt(c, colour, mat="linen", z0=.50, sleeves=2.0, off=.006, neck=.845, tris=900, folds=.004, vneck=0.0):
    def f(d):
        body = AND(d.z - z0, neck - d.z - vneck * np.maximum(0, .05 - np.abs(d.x)) * 4 * (d.y < 0), .5 - d.head)
        arms = AND(sleeves - d.armt, d.arm - .3, d.z - .35)
        return OR(AND(body, .5 - d.arm), arms, AND(body, sleeves - np.maximum(d.armt, 0)))
    c.cover(f, off, mat, colour, tris, smooth=4, folds=folds)


def trousers(c, colour, mat="cloth", z1=.60, legt=2.0, off=.006, tris=800, folds=.004):
    c.cover(lambda d: AND(z1 - d.z, legt - np.where(d.z < .5, d.legt, 0), .42 - d.arm, .5 - d.foot), off, mat, colour, tris, smooth=3, folds=folds)


def boots(c, colour=LEATHER_D, mat="leather", top=1.35, off=.011, tris=600, cuff=None, sole="#14100c"):
    c.cover(lambda d: OR(AND(d.legt - top, d.shin + d.foot - .5), d.foot - .45), off, mat, colour, tris, smooth=14, rim=.008)
    H = c.H
    for s in (".L", ".R"):
        t, h_ = c.j["toe" + s], c.j["heel" + s]
        foot = [c.DV[i] for i in np.nonzero((c.d.foot > .5) & ((c.DV[:, 0] > 0) == (s == ".L")))[0]]
        foot = np.array(foot)
        cx = float(foot[:, 0].mean())
        y0, y1 = float(foot[:, 1].min()) - .012, float(foot[:, 1].max()) + .012
        w = float(foot[:, 0].max() - foot[:, 0].min()) * .52 + .006
        ring = []
        for i in range(14):
            a = math.tau * i / 14
            narrow = 1.0 if math.cos(a) > 0 else .84
            ring.append((math.sin(a) * w * narrow, (y0 + y1) / 2 - math.cos(a) * (y1 - y0) / 2))
        part = extrude(ring, V((cx, 0, .013)), (1, 0, 0), (0, 1, 0), .030, sole, "foot" + s, "leather", .06)
        c.m.add(part)
        kn, an = c.j["knee" + s], c.j["ankle" + s]
        for f_ in (.62, .84):
            if top < 1.0 + f_:
                leg_band(c, s, kn.lerp(an, f_).z, .016, "#1a120c", grow=off + .003)
        if cuff:
            kn, an = c.j["knee" + s], c.j["ankle" + s]
            z = kn.lerp(an, max(0, top - 1)).z
            leg_band(c, s, z, .045 * H, cuff, "leather")


def leg_band(c, side, z, width, colour, mat="leather", grow=.014, bone=None):
    """Strap around a leg at height z."""
    left = side == ".L"
    m = (np.abs(c.DV[:, 2] - z) < .025) & ((c.DV[:, 0] > 0) == left) & (c.d.leg > .5)
    if m.sum() < 4:
        return
    pts = c.DV[m]
    cx, cy = (pts[:, 0].max() + pts[:, 0].min()) / 2, (pts[:, 1].max() + pts[:, 1].min()) / 2
    rx, ry = (pts[:, 0].max() - pts[:, 0].min()) / 2 + grow, (pts[:, 1].max() - pts[:, 1].min()) / 2 + grow
    bone = bone or (("shin" if z < c.j["knee" + side].z else "thigh") + side)
    ring_(c, V((cx, cy, z)), V((0, 0, 1)), rx, ry, width, colour, mat, bone, seg=12)


def arm_band(c, side, t, width, colour, mat="leather", grow=.008):
    """Strap around an arm; t: 0 shoulder, 1 elbow, 2 wrist."""
    a, b = ("shoulder", "elbow") if t <= 1 else ("elbow", "wrist")
    p0, p1 = c.j[a + side], c.j[b + side]
    f = t if t <= 1 else t - 1
    centre = p0.lerp(p1, f)
    left = side == ".L"
    m = (np.abs(c.d.armt - t) < .10) & ((c.DV[:, 0] > 0) == left)
    if m.sum() < 4:
        return
    axis = (p1 - p0).normalized()
    pts = c.DV[m] - np.array(centre)
    pts -= np.outer(pts @ np.array(axis), np.array(axis))
    r = float(np.percentile(np.linalg.norm(pts, axis=1), 85)) + grow
    ring_(c, centre, axis, r, r, width, colour, mat, ("upper_arm" if t <= 1 else "forearm") + side)


def ring_(c, centre, axis, rx, ry, width, colour, mat, weights, seg=14, thick=.007):
    if mat == "linen":                        # wound cloth lies flat and overlaps
        width, thick, rx, ry = width * 1.35, .003, rx - .003, ry - .003
    from swlib.core import Part
    u = V((1, 0, 0)) - axis * axis.x
    u.normalize()
    v = axis.cross(u)
    verts, faces = [], []
    for i in range(seg):
        a = math.tau * i / seg
        d = u * math.sin(a) * rx + v * math.cos(a) * ry
        o = d.normalized() * thick
        verts += [centre + d - axis * width / 2, centre + d - axis * width * .34 + o,
                  centre + d + axis * width * .34 + o, centre + d + axis * width / 2]
    for i in range(seg):
        for k in range(3):
            a, b = i * 4 + k, ((i + 1) % seg) * 4 + k
            faces.append((a, b, b + 1, a + 1))
    c.m.add(Part(verts, faces, weights, colour, mat))


def gloves(c, colour=LEATHER_D, mat="leather", cuff=1.78, off=.0035, tris=700):
    c.cover(lambda d: AND(np.maximum(d.hand - .5, d.armt - cuff), d.arm - .5), off, mat, colour, tris, smooth=0, rim=.004)


def vambraces(c, colour=STEEL, mat="plate", side=None, t0=1.28, t1=1.93, off=.013, trim=GOLD, straps=True):
    for s in ([side] if side else (".L", ".R")):
        left = 1 if s == ".L" else 0
        c.cover(lambda d: AND(d.armt - t0, t1 - d.armt, d.arm - .5, (d.left - .5) * (1 if left else -1)),
                off, mat, colour, 260, smooth=8, rim=.006, hide=False, shell=False)
        for t in (t0 + .04, t1 - .04):
            if trim:
                arm_band(c, s, t, .016, trim, "gold", grow=off + .001)
        if straps:
            arm_band(c, s, (t0 + t1) / 2, .022, LEATHER_D, grow=off + .001)


def greaves(c, colour=STEEL, mat="plate", off=.022, knee=True, trim=GOLD, t0=1.02, t1=1.9):
    for s, sg in ((".L", 1), (".R", -1)):
        c.cover(lambda d: AND(d.legt - t0, t1 - d.legt, d.shin - .4, (d.left - .5) * sg), off, mat, colour, 300, smooth=14,
                rim=.008, hide=False, shell=False)
        H = c.H
        kn = c.j["knee" + s]
        if knee:
            p = kn + V((0, -.040 * H, .004 * H))
            c.m.add(extrude([(0, .040 * H), (.030 * H, .012 * H), (.020 * H, -.028 * H), (0, -.042 * H), (-.020 * H, -.028 * H), (-.030 * H, .012 * H)],
                            p, (1, 0, 0), (0, 0, 1), .026 * H, colour, {"shin" + s: .5, "thigh" + s: .5}, mat, .36))
        leg_band(c, s, kn.z - .045 * H, .018, LEATHER_D, grow=off + .002)
        if trim:
            z = kn.lerp(c.j["ankle" + s], t1 - 1.05).z
            leg_band(c, s, z, .018, trim, "gold", grow=off)


def cuisses(c, colour=STEEL, mat="plate", off=.018, t0=.28, t1=.92):
    for sg in (1, -1):
        c.cover(lambda d: AND(d.legt - t0, t1 - d.legt, d.thigh - .5, .025 - d.y, (d.left - .5) * sg), off, mat, colour, 220,
                smooth=10, rim=.008, hide=False, shell=False)


def cuirass(c, colour=STEEL, mat="plate", z0=.62, z1=.815, off=.020, trim=GOLD, ridge=.012, tris=1100):
    c.cover(lambda d: AND(d.z - z0, z1 - d.z - np.maximum(0, np.abs(d.x) - .075) * .6, .34 - d.arm), off, mat, colour, tris,
            smooth=16, rim=.012, ridge=ridge, bust=True)
    if trim:
        c.band((z0 + .006) * c.H, .022, trim, "gold", grow=.002, thick=.007, segs=30)


def faulds(c, colour=STEEL, z=.60, plates=3, trim=None, mat="plate"):
    """Overlapping waist lames."""
    for i in range(plates):
        top = z - i * .030
        c.skirt(colour, top, top - .042, 1.06 + .02 * i, grow=.022 - i * .002, seg=26, mat=mat, folds=0, rows=2, gap=16)


def gorget(c, colour=STEEL, mat="plate", off=.016):
    c.cover(lambda d: AND(d.z - .815, .868 - d.z, .3 - d.arm, .6 - d.head), off, mat, colour, 240, smooth=10, rim=.008, hide=False, shell=False)


def coif(c, colour="#6e6f72", mat="chain"):
    c.cover(lambda d: AND(d.z - .80, .885 - d.z - np.maximum(0, .03 - d.y) * .3, .3 - d.arm), .008, mat, colour, 300, smooth=8, hide=False)


def sigil(c, z, r=.045, colour=GOLD, glow=None, grow=.012):
    """The woven-sigil badge on the chest."""
    p = c.surface_point(z, 0, grow)
    bone = "chest"
    c.m.add(extrude([(0, r), (r * .62, 0), (0, -r), (-r * .62, 0)], p, (1, 0, 0), (0, 0, 1), r * .22, colour, bone, "gold", .25))
    c.m.add(box(p + V((0, -r * .14, -r * .1)), (r * .15, r * .15, r * 2.4), colour, bone, "gold", bevel=r * .03))
    if glow:
        c.m.add(extrude([(0, r * .42), (r * .26, 0), (0, -r * .42), (-r * .26, 0)], p + V((0, -r * .17, 0)), (1, 0, 0), (0, 0, 1),
                        r * .1, "#ffffff", bone, "glow_" + glow, .3))
