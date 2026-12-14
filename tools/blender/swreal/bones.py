"""Anatomical bones: skulls and whole skeletons on the humanoid rig."""
import math

import numpy as np

from swlib.core import V, Part, bezier, box, extrude, horn, loft, tube

from . import sdf

BONE = "#a2967a"
DARK = "#120c08"


def skull(c, centre, size=1.0, bone="head", colour=BONE, glow=None, jaw=True, tris=1100, gape=.0, horns=None):
    """A sculpted skull about 0.23 m tall (size 1), facing -Y."""
    ctr = np.array(centre, float)
    s = size
    P = lambda x, y, z: ctr + np.array([x, y, z]) * s
    R = lambda *r: np.array(r) * s
    body = sdf.union(
        sdf.ellipsoid(P(0, .012, .022), R(.072, .090, .074)),
        sdf.ellipsoid(P(0, -.040, -.022), R(.056, .046, .050)),
        sdf.capsule(P(-.044, -.073, .012), P(.044, -.073, .012), .013 * s),
        sdf.capsule(P(-.052, -.058, -.026), P(-.066, -.008, -.022), .011 * s),
        sdf.capsule(P(.052, -.058, -.026), P(.066, -.008, -.022), .011 * s),
        sdf.capsule(P(-.024, -.064, -.052), P(.024, -.064, -.052), .019 * s),
        k=.012 * s)
    holes = [sdf.ellipsoid(P(-.029, -.088, -.010), R(.021, .036, .019)), sdf.ellipsoid(P(.029, -.088, -.010), R(.021, .036, .019)),
             sdf.ellipsoid(P(0, -.092, -.036), R(.010, .028, .016)),
             sdf.ellipsoid(P(-.084, -.030, -.012), R(.024, .040, .034)), sdf.ellipsoid(P(.084, -.030, -.012), R(.024, .040, .034)),
             sdf.ellipsoid(P(0, -.010, -.085), R(.040, .050, .030))]
    V_, F = sdf.build(sdf.cut(body, *holes), P(-.085, -.10, -.075), P(.085, .11, .10), .0048 * s, tris)
    c.m.add(Part(V_.tolist(), F.tolist(), bone, colour, "bone"))
    for sx in (-1, 1):
        c.m.add(_ball(P(sx * .029, -.060, -.010), .017 * s, DARK, bone, "leather"))
        if glow:
            c.m.add(_ball(P(sx * .027, -.072, -.010), .0062 * s, "#ffffff", bone, "glow_" + glow))
    drop = -gape * s
    for up, z, y in ((1, -.070, -.070), (-1, -.084 - gape, -.068)):
        if up < 0 and not jaw:
            continue
        for i in range(10):
            a = (i / 9 - .5) * 1.9
            p = P(math.sin(a) * .030, y + (1 - math.cos(a)) * .030, z)
            c.m.add(horn([V(p), V(p + np.array([0, -.001, -up * .013]) * s)], .0034 * s, "#b3a684", bone, "bone", 4))
    if jaw:
        parts = []
        for sx in (-1, 1):
            parts += [sdf.capsule(P(sx * .050, .004, -.030), P(sx * .046, -.010, -.078 - gape * .4), .009 * s),
                      sdf.capsule(P(sx * .046, -.010, -.078 - gape * .4), P(sx * .020, -.062, -.098 - gape), .010 * s, .012 * s)]
        parts.append(sdf.capsule(P(-.020, -.064, -.098 - gape), P(.020, -.064, -.098 - gape), .012 * s))
        V_, F = sdf.build(sdf.union(*parts, k=.008 * s), P(-.065, -.08, -.115 - gape), P(.065, .02, -.02), .0048 * s, 350)
        c.m.add(Part(V_.tolist(), F.tolist(), bone, colour, "bone"))


def _ball(centre, r, colour, weights, mat):
    from swlib.core import ball
    return ball(tuple(centre), r, colour, weights, mat, 1)


def long_bone(c, p, q, r, weights, colour=BONE, seg=7, knob=(1.9, 1.7)):
    p, q = V(p), V(q)
    u = (q - p)
    rings = [(p - u * .012, r * .7, r * .7), (p + u * .03, r * knob[0], r * knob[0] * .8), (p + u * .12, r * 1.05, r * .95),
             (p + u * .5, r * .80, r * .75), (p + u * .86, r * 1.0, r * .9), (p + u * .97, r * knob[1], r * knob[1] * .75), (p + u * 1.012, r * .7, r * .6)]
    c.m.add(loft(rings, seg, "bone", colour, weights))


def hand(c, side, r=1.0, colour=BONE, claws=None, claw_len=.035):
    bone = "hand" + side
    wr = c.j["wrist" + side]
    for n, f in enumerate(c.human.fingers[side]):
        pts = [V(tuple(p)) for p in f]
        rr = .0062 * r
        if n:
            c.m.add(tube([wr.lerp(pts[0], .15), pts[0]], [rr * 1.3, rr * 1.1], 5, "bone", colour, bone))
        for a, b in zip(pts, pts[1:]):
            c.m.add(tube([a, a.lerp(b, .2), a.lerp(b, .8), b], [rr * 1.35, rr * .85, rr * .85, rr * 1.2], 4, "bone", colour, bone))
            rr *= .88
        if claws:
            d = (pts[-1] - pts[-2]).normalized()
            tip = pts[-1] + d * claw_len + V((0, -claw_len * .5, 0))
            c.m.add(horn([pts[-1] - d * .006, pts[-1] + d * claw_len * .6, tip], rr * 1.5, claws, bone, "bone", 5))


def skeleton(c, colour=BONE, t=1.0, glow="c8601e", jaw=True, skull_size=1.0, hands=True):
    """A complete skeleton at the joints of Char c. t thickens every bone."""
    H, j = c.H, c.j
    k = H / 1.8
    skull(c, (0, c.eye_y + .072 * k, c.eye_z + .004 * k), .98 * k * skull_size, "head", colour, glow, jaw)
    hips, neck = j["hips"], j["neck"]
    cy = c.axis_y

    def back(z):
        return cy(z) + .052 * k

    n = 20
    top = c.eye_z - .075 * k
    for i in range(n):
        z = hips.z + .02 + (top - hips.z - .02) * i / (n - 1)
        w = c.torso_w(V((0, 0, z))) if z < neck.z else ({"neck": 1})
        y = back(min(z, neck.z)) if z < neck.z else cy(neck.z) + .030 * k
        r = (.024 - .010 * i / n) * k * t
        c.m.add(loft([((0, y, z - .012 * k), r * .9, r * .8), ((0, y, z - .006 * k), r, r * .9), ((0, y, z + .008 * k), r * .85, r * .8),
                      ((0, y, z + .012 * k), r * .5, r * .5)], 8, "bone", colour, w))
        c.m.add(horn([V((0, y + r * .5, z)), V((0, y + r + .022 * k, z - .012 * k))], r * .45, colour, w, "bone", 4))
    ribs = [(.000, .090, .070), (.031, .112, .086), (.062, .128, .096), (.094, .138, .102), (.126, .138, .100), (.158, .128, .092),
            (.188, .108, .078), (.214, .082, .060)]
    z_top = neck.z - .015 * k
    for i, (dz, rx, ry) in enumerate(reversed(ribs)):
        rx, ry, _ = rx, ry, dz
    for dz, rx, ry in ribs:
        z = z_top - (.214 - dz) * k
        z = z_top - dz * k * 1.05
    for i, (rx, ry) in enumerate(((.072, .052), (.098, .068), (.116, .082), (.128, .092), (.134, .098), (.132, .096), (.122, .090), (.106, .080))):
        z = z_top - i * .031 * k
        rx, ry = rx * k, ry * k
        cyy = back(z) - ry
        floating = i >= 6
        for s in (-1, 1):
            end = 2.0 if floating else 2.85
            pts = []
            for q in range(9):
                a = .14 + (end - .14) * q / 8
                pts.append(V((s * rx * math.sin(a), cyy + ry * math.cos(a), z - .052 * k * (q / 8) + .012 * k * math.sin(a))))
            c.m.add(tube(pts, [.0078 * k * t] * 2 + [.0086 * k * t] * 5 + [.0072 * k * t, .0055 * k * t], 5, "bone", colour,
                         "chest" if z > j["chest"].z - .03 else "spine", flat=.62))
    st_top, st_bot = z_top - .045 * k, z_top - .20 * k
    ys = back(st_top) - 2 * .080 * k
    yb = back(st_bot) - 2 * .098 * k
    c.m.add(loft([((0, ys, st_top), .022 * k * t, .007 * k), ((0, (ys + yb) / 2, (st_top + st_bot) / 2), .014 * k * t, .007 * k),
                  ((0, yb, st_bot), .010 * k * t, .005 * k)], 8, "bone", colour, "chest"))
    for side, s in ((".L", 1), (".R", -1)):
        sh, el, wr = j["shoulder" + side], j["elbow" + side], j["wrist" + side]
        hp, kn, an = j["hip" + side], j["knee" + side], j["ankle" + side]
        long_bone(c, (s * .012 * k, ys - .004, st_top + .014 * k), sh + V((-s * .02 * k, 0, .012 * k)), .008 * k * t, "chest", colour, 6, (1.5, 1.6))
        yb_ = back(sh.z) - .004
        c.m.add(extrude([(0, 0), (s * .105 * k, .012 * k), (s * .030 * k, -.13 * k), (s * .004 * k, -.09 * k)],
                        V((s * .030 * k, yb_, sh.z - .005)), (1, 0, 0), (0, .12, 1), .011 * k * t, colour, "chest", "bone", .12))
        c.m.add(_ball(sh, .024 * k * t, colour, "upper_arm" + side, "bone"))
        long_bone(c, sh, el, .0125 * k * t, "upper_arm" + side, colour)
        off = V((s * .011 * k, 0, 0))
        long_bone(c, el + off * .9, wr + off, .0072 * k * t, "forearm" + side, colour, 6, (1.9, 1.7))
        long_bone(c, el - off * .9 + V((0, .006, 0)), wr - off, .0068 * k * t, "forearm" + side, colour, 6, (2.1, 1.5))
        # femur with its angled neck
        head_ = hp + V((-s * .010 * k, 0, .012 * k))
        troch = hp + V((s * .040 * k, .004, -.030 * k))
        c.m.add(_ball(head_, .024 * k * t, colour, "thigh" + side, "bone"))
        c.m.add(tube([head_, troch], [.014 * k * t, .018 * k * t], 7, "bone", colour, "thigh" + side))
        long_bone(c, troch, kn, .0165 * k * t, "thigh" + side, colour, 8, (1.4, 2.0))
        c.m.add(_ball(kn + V((0, -.034 * k, .006 * k)), .019 * k * t, colour, "shin" + side, "bone"))
        long_bone(c, kn + V((0, 0, -.008)), an, .0140 * k * t, "shin" + side, colour, 8, (2.2, 1.5))
        long_bone(c, kn + V((s * .026 * k, .010, -.030)), an + V((s * .024 * k, .008, .004)), .0062 * k * t, "shin" + side, colour, 5)
        c.m.add(_ball(an + V((0, .018 * k, -.026 * k)), .025 * k * t, colour, "foot" + side, "bone"))
        toe = j["toe" + side]
        for i, dx in enumerate((-.028, -.012, .004, .018, .030)):
            mid = V((an.x + s * dx * k, an.y - .065 * k, .022 * k))
            c.m.add(tube([an + V((s * dx * .3 * k, -.008, -.025 * k)), mid, V((an.x + s * dx * 1.5 * k, toe.y + i * .006 * k, .008 * k))],
                         [.0085 * k * t, .0070 * k * t, .0035 * k * t], 5, "bone", colour, "foot" + side))
        if hands:
            hand(c, side, k * t, colour)
    # pelvis: flared iliac wings, sacrum and pubic arch
    z0 = hips.z
    ctr = np.array([0, cy(z0), z0])
    P = lambda x, y, z: ctr + np.array([x, y, z]) * k
    blobs = [sdf.ellipsoid(P(0, .040, -.005), np.array([.040, .022, .055]) * k)]
    holes = []
    for s in (-1, 1):
        blobs += [sdf.ellipsoid(P(s * .082, .016, .012), np.array([.052, .030, .056]) * k),
                  sdf.capsule(P(s * .10, -.012, .030), P(s * .074, -.010, -.052), .018 * k),
                  sdf.capsule(P(s * .074, -.010, -.052), P(s * .012, -.048, -.070), .012 * k),
                  sdf.capsule(P(s * .074, -.010, -.052), P(s * .030, .030, -.078), .013 * k)]
        holes += [sdf.ellipsoid(P(s * .070, -.020, .032), np.array([.050, .038, .052]) * k),
                  sdf.ellipsoid(P(s * .096, -.014, -.042), np.array([.020, .022, .020]) * k)]
    V_, F = sdf.build(sdf.cut(sdf.union(*blobs, k=.02 * k), *holes), P(-.15, -.07, -.10), P(.15, .08, .09), .007 * k, 800)
    c.m.add(Part(V_.tolist(), F.tolist(), "hips", colour, "bone"))
