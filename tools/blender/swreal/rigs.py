"""Skeletons and clips of the non-humanoid summons (hound, spider, phoenix, elemental, wisp)."""
import math

from swlib.core import V
from swlib.rig import Skeleton, Clip, cycle

S = lambda p: math.sin(p * math.tau)
C = lambda p: math.cos(p * math.tau)


def hound():
    sk = Skeleton()
    sk.bone("root", (0, 0, 0), (0, 0, .1))
    sk.bone("hips", (0, .36, .68), (0, .10, .70), "root")
    sk.bone("spine", (0, .10, .70), (0, -.28, .74), "hips")
    sk.bone("neck", (0, -.30, .80), (0, -.48, .94), "spine")
    sk.bone("head", (0, -.48, .94), (0, -.78, .92), "neck")
    sk.bone("jaw", (0, -.54, .87), (0, -.76, .82), "head")
    sk.bone("tail1", (0, .42, .72), (0, .66, .82), "hips")
    sk.bone("tail2", (0, .66, .82), (0, .90, .76), "tail1")
    for s, side in ((1, ".L"), (-1, ".R")):
        for name, parent, pts in (("fore", "spine", ((s * .17, -.24, .70), (s * .20, -.18, .40), (s * .19, -.26, .10), (s * .19, -.36, .03))),
                                  ("rear", "hips", ((s * .15, .32, .68), (s * .19, .18, .42), (s * .18, .42, .22), (s * .18, .34, .03)))):
            p0, p1, p2, p3 = (V(p) for p in pts)
            a, b_, c = name + "_a" + side, name + "_b" + side, name + "_c" + side
            sk.bone(a, p0, p1, parent)
            sk.bone(b_, p1, p2, a)
            sk.bone(c, p2, p3, b_)

    def legs(phase, amp, bend):
        out = {}
        for name, side, off in (("fore", ".L", 0), ("rear", ".R", .05), ("fore", ".R", .5), ("rear", ".L", .55)):
            p = phase + off
            swing = -amp * S(p)
            lift = max(0, C(p))
            out[name + "_a" + side] = (swing, 0, 0)
            out[name + "_b" + side] = ((bend if name == "fore" else -bend * .7) * lift, 0, 0)
            out[name + "_c" + side] = ((-bend * .5 if name == "fore" else bend * .5) * lift, 0, 0)
        return out

    idle = cycle("Idle", 60, lambda p: {"neck": (2 * S(p), 0, 0), "head": (-2 * S(p), 0, 8 * S(p * 1)), "jaw": (10 + 6 * S(p * 2), 0, 0),
                                         "tail1": (0, 0, 14 * S(p)), "tail2": (0, 0, 18 * S(p - .15)), "@hips": (0, 0, .008 * S(p))}, False)

    def run(p):
        out = legs(p, 34, 55)
        out.update({"spine": (5 * S(p * 2), 0, 0), "neck": (10 - 4 * S(p * 2), 0, 0), "head": (-10, 0, 0), "jaw": (20, 0, 0),
                    "tail1": (10 + 8 * S(p * 2), 0, 6 * S(p)), "tail2": (8 * S(p * 2 - .2), 0, 0), "@hips": (0, 0, .045 * abs(S(p)))})
        return out

    bite = Clip("Attack", 18, [(0, {}), (.38, {"neck": (-30, 0, 0), "head": (-6, 0, 0), "jaw": (34, 0, 0), "@hips": (0, .10, -.08),
                                              "fore_a.L": (20, 0, 0), "fore_a.R": (20, 0, 0)}),
                              (.60, {"neck": (30, 0, 0), "head": (6, 0, 0), "jaw": (0, 0, 0), "spine": (6, 0, 0), "@hips": (0, -.22, .02),
                                     "fore_a.L": (-35, 0, 0), "fore_a.R": (-30, 0, 0), "rear_a.L": (28, 0, 0), "rear_a.R": (24, 0, 0)}),
                              (1, {})], ground=False)
    return {"skel": sk, "clips": [idle, cycle("Walk", 18, run, False, 12), bite]}


def spider():
    sk = Skeleton()
    sk.bone("root", (0, 0, 0), (0, 0, .1))
    sk.bone("body", (0, 0, .42), (0, -.3, .42), "root")
    sk.bone("abdomen", (0, .10, .46), (0, .55, .58), "body")
    legs = []
    for s, side in ((1, ".L"), (-1, ".R")):
        for i, (ang, reach) in enumerate(((-52, .80), (-18, .72), (18, .74), (50, .82))):
            a = math.radians(ang)
            d = V((s * math.cos(a), math.sin(a), 0))
            p0 = V((s * .13, -.16 + i * .08, .42))
            p1 = p0 + d * reach * .45 + V((0, 0, .36))
            p2 = p0 + d * reach + V((0, 0, -.40))
            up, low = f"leg{i}_a{side}", f"leg{i}_b{side}"
            sk.bone(up, p0, p1, "body")
            sk.bone(low, p1, p2, up)
            legs.append((up, low, s, i))

    def walk(p, amp=1.0):
        out = {"body": (0, 2 * S(p), 0), "@body": (0, 0, .025 * S(p * 2)), "abdomen": (3 * S(p * 2), 0, 0)}
        for up, low, s, i in legs:
            ph = p + (0 if (i + (s > 0)) % 2 else .5)
            lift = max(0, C(ph)) * 16 * amp
            out[up] = (0, -s * lift, s * -20 * S(ph) * amp)
            out[low] = (0, s * lift * .4, 0)
        return out

    idle = cycle("Idle", 60, lambda p: {"@body": (0, 0, .015 * S(p)), "abdomen": (3 * S(p), 0, 0)}, False)
    lunge = {"body": (-22, 0, 0), "@body": (0, .06, .08)}
    strike = {"body": (16, 0, 0), "@body": (0, -.22, -.04)}
    for up, low, s, i in legs:
        if i == 0:
            lunge[up] = (-30, -s * 30, 0)
            strike[up] = (18, s * 6, 0)
    attack = Clip("Attack", 16, [(0, {}), (.4, lunge), (.6, strike), (1, {})], ground=False)
    return {"skel": sk, "clips": [idle, cycle("Walk", 16, walk, False, 12), attack]}


def phoenix():
    sk = Skeleton()
    sk.bone("root", (0, 0, 0), (0, 0, .1))
    sk.bone("body", (0, .10, 1.15), (0, -.14, 1.30), "root")
    sk.bone("neck", (0, -.14, 1.30), (0, -.28, 1.58), "body")
    sk.bone("head", (0, -.28, 1.58), (0, -.46, 1.58), "neck")
    sk.bone("tail1", (0, .18, 1.10), (0, .55, .90), "body")
    sk.bone("tail2", (0, .55, .90), (0, .95, .62), "tail1")
    for s, side in ((1, ".L"), (-1, ".R")):
        sk.bone("wing_a" + side, (s * .12, -.05, 1.30), (s * .58, .02, 1.45), "body")
        sk.bone("wing_b" + side, (s * .58, .02, 1.45), (s * 1.12, .14, 1.38), "wing_a" + side)
    def fly(p, amp=34, speed=1):
        f = S(p * speed)
        return {"wing_a.L": (0, -amp * f - 6, 0), "wing_a.R": (0, amp * f + 6, 0),
                "wing_b.L": (0, -amp * .8 * S(p * speed - .14), 0), "wing_b.R": (0, amp * .8 * S(p * speed - .14), 0),
                "@body": (0, 0, -.07 * f), "tail1": (6 * S(p * speed - .2), 0, 0), "tail2": (10 * S(p * speed - .35), 0, 0),
                "neck": (-4 * f, 0, 0)}

    swoop = Clip("Attack", 18, [(0, {}), (.4, {"body": (-30, 0, 0), "wing_a.L": (0, -50, 0), "wing_a.R": (0, 50, 0), "neck": (-20, 0, 0)}),
                                (.6, {"body": (30, 0, 0), "@body": (0, -.28, -.12), "wing_a.L": (0, 30, -20), "wing_a.R": (0, -30, 20), "neck": (24, 0, 0)}),
                                (1, {})], ground=False)
    return {"skel": sk, "clips": [cycle("Idle", 30, fly, False, 12), cycle("Walk", 20, lambda p: dict(fly(p, 40), body=(22, 0, 0)), False, 12), swoop]}


def elemental():
    sk = Skeleton()
    sk.bone("root", (0, 0, 0), (0, 0, .1))
    sk.bone("body", (0, 0, .95), (0, 0, 1.45), "root")
    sk.bone("head", (0, -.02, 1.68), (0, -.02, 1.92), "body")
    for s, side in ((1, ".L"), (-1, ".R")):
        sk.bone("arm_a" + side, (s * .36, 0, 1.52), (s * .56, -.02, 1.16), "body")
        sk.bone("arm_b" + side, (s * .56, -.02, 1.16), (s * .62, -.16, .76), "arm_a" + side)
    sk.bone("orbit", (0, 0, 1.2), (0, 0, 1.4), "body")
    def float_(p):
        return {"@body": (0, 0, .05 * S(p)), "arm_a.L": (6 * S(p), -6 - 5 * S(p), 0), "arm_a.R": (6 * S(p - .2), 6 + 5 * S(p), 0),
                "arm_b.L": (-14 - 6 * S(p - .2), 0, 0), "arm_b.R": (-14 - 6 * S(p - .4), 0, 0), "head": (0, 0, 8 * S(p)), "orbit": (0, 0, 360 * p)}

    idle = cycle("Idle", 90, float_, False, 16)
    walk = cycle("Walk", 40, lambda p: dict(float_(p), body=(16, 0, 0)), False, 16)
    slam = Clip("Attack", 18, [(0, {}), (.38, {"body": (-16, 0, 0), "arm_a.L": (-140, -20, 0), "arm_a.R": (-140, 20, 0), "arm_b.L": (-30, 0, 0), "arm_b.R": (-30, 0, 0), "orbit": (0, 0, 60)}),
                               (.60, {"body": (28, 0, 0), "@body": (0, -.18, -.08), "arm_a.L": (-55, 12, 0), "arm_a.R": (-55, -12, 0), "orbit": (0, 0, 200)}),
                               (1, {"orbit": (0, 0, 360)})], ground=False)
    return {"skel": sk, "clips": [idle, walk, slam]}


def wisp():
    m = Model("minion_wisp", 38)
    sk = Skeleton()
    sk.bone("root", (0, 0, 0), (0, 0, .1))
    sk.bone("body", (0, 0, 1.25), (0, 0, 1.45), "root")
    sk.bone("orbit_a", (0, 0, 1.25), (0, 0, 1.45), "body")
    sk.bone("orbit_b", (0, 0, 1.25), (0, 0, 1.45), "body")
    spark = "b8f4ff"
    m.add(ball((0, 0, 1.25), .15, "#ffffff", "body", "glow_" + spark, 3))
    for i in range(14):
        d = V((m.rng.uniform(-1, 1), m.rng.uniform(-1, 1), m.rng.uniform(-1, 1))).normalized()
        pts = [V((0, 0, 1.25)) + d * r + V((m.rng.uniform(-.04, .04), m.rng.uniform(-.04, .04), m.rng.uniform(-.04, .04))) for r in (.13, .21, .28, .36)]
        m.add(tube(pts, [.016, .011, .007, .001], 4, "glow_58c8ff", "#ffffff", "body"))
    for bone, radius, tilt, n in (("orbit_a", .30, .45, 6), ("orbit_b", .40, -.6, 5)):
        for i in range(n):
            a = math.tau * i / n
            c = V((math.cos(a) * radius, math.sin(a) * radius, 1.25 + math.sin(a) * radius * tilt))
            p = ball(c, .050, "#38445a", bone, "stone", 1, (1, 1, 1.5), .3, m.rng)
            p.flat = True
            m.add(p)
            crystal(m, c, c + V((0, 0, .15 if i % 2 else -.15)), .030, "#ffffff", bone, "glow_58c8ff")
    pts = bezier((0, .05, 1.12), (0, .18, .95), (0, .30, .98), (0, .42, .80), 8)
    m.add(tube(pts, [.060, .048, .038, .030, .022, .016, .011, .006, .001], 7, "glow_58c8ff", "#ffffff", "body"))
    idle = cycle("Idle", 48, lambda p: {"@body": (0, 0, .09 * S(p)), "orbit_a": (0, 0, 360 * p), "orbit_b": (0, 0, -360 * p)}, False, 16)
    walk = cycle("Walk", 32, lambda p: {"body": (20, 0, 0), "@body": (0, 0, .06 * S(p)), "orbit_a": (0, 0, 360 * p), "orbit_b": (0, 0, -360 * p)}, False, 16)
    zap = Clip("Attack", 16, [(0, {}), (.4, {"@body": (0, .14, .10), "orbit_a": (0, 0, 120), "orbit_b": (0, 0, -120)}),
                              (.6, {"@body": (0, -.34, -.10), "orbit_a": (0, 0, 260), "orbit_b": (0, 0, -260)}),
                              (1, {"orbit_a": (0, 0, 360), "orbit_b": (0, 0, -360)})], ground=False)
    return {"skel": sk, "clips": [idle, walk, zap]}


def wisp():
    sk = Skeleton()
    sk.bone("root", (0, 0, 0), (0, 0, .1))
    sk.bone("body", (0, 0, 1.25), (0, 0, 1.45), "root")
    sk.bone("orbit_a", (0, 0, 1.25), (0, 0, 1.45), "body")
    sk.bone("orbit_b", (0, 0, 1.25), (0, 0, 1.45), "body")
    idle = cycle("Idle", 48, lambda p: {"@body": (0, 0, .09 * S(p)), "orbit_a": (0, 0, 360 * p), "orbit_b": (0, 0, -360 * p)}, False, 16)
    walk = cycle("Walk", 32, lambda p: {"body": (20, 0, 0), "@body": (0, 0, .06 * S(p)), "orbit_a": (0, 0, 360 * p), "orbit_b": (0, 0, -360 * p)}, False, 16)
    zap = Clip("Attack", 16, [(0, {}), (.4, {"@body": (0, .14, .10), "orbit_a": (0, 0, 120), "orbit_b": (0, 0, -120)}),
                              (.6, {"@body": (0, -.34, -.10), "orbit_a": (0, 0, 260), "orbit_b": (0, 0, -260)}),
                              (1, {"orbit_a": (0, 0, 360), "orbit_b": (0, 0, -360)})], ground=False)
    return {"skel": sk, "clips": [idle, walk, zap]}
