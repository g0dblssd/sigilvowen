"""Summoned minions: hound, spider, phoenix, imp, bone golem, grave servant, elemental and wisp."""
import math

from .anims import clips, stance
from .body import Body
from .core import V, Model, ball, bezier, box, extrude, horn, loft, tube, lerp, ring_band, srgb
from .rig import Skeleton, Clip, cycle
from . import gear as g
from .enemies import skeleton_body

S = lambda p: math.sin(p * math.tau)
C = lambda p: math.cos(p * math.tau)


def crystal(m, a, b, r, colour, bone, mat):
    a, b = V(a), V(b)
    p = loft([(a, r * .25, r * .25), (a.lerp(b, .35), r, r), (b, r * .04, r * .04)], 6, mat, colour, bone)
    p.flat = True
    m.add(p)


# ------------------------------------------------------------------ hound

def hound():
    m = Model("minion_hound", 31)
    sk = Skeleton()
    sk.bone("root", (0, 0, 0), (0, 0, .1))
    sk.bone("hips", (0, .36, .68), (0, .10, .70), "root")
    sk.bone("spine", (0, .10, .70), (0, -.28, .74), "hips")
    sk.bone("neck", (0, -.30, .80), (0, -.48, .94), "spine")
    sk.bone("head", (0, -.48, .94), (0, -.78, .92), "neck")
    sk.bone("jaw", (0, -.54, .87), (0, -.76, .82), "head")
    sk.bone("tail1", (0, .42, .72), (0, .66, .82), "hips")
    sk.bone("tail2", (0, .66, .82), (0, .90, .76), "tail1")
    fur, dark, bone = "#3a2e2a", "#1c1614", "#b4a684"
    for s, side in ((1, ".L"), (-1, ".R")):
        for name, parent, pts in (("fore", "spine", ((s * .17, -.24, .70), (s * .20, -.18, .40), (s * .19, -.26, .10), (s * .19, -.36, .03))),
                                  ("rear", "hips", ((s * .15, .32, .68), (s * .19, .18, .42), (s * .18, .42, .22), (s * .18, .34, .03)))):
            p0, p1, p2, p3 = (V(p) for p in pts)
            a, b_, c = name + "_a" + side, name + "_b" + side, name + "_c" + side
            sk.bone(a, p0, p1, parent)
            sk.bone(b_, p1, p2, a)
            sk.bone(c, p2, p3, b_)
            m.add(loft([(p0 + V((0, 0, .06)), .07, .10, {parent: 1}), (p0.lerp(p1, .2), .095, .13, {a: .7, parent: .3}),
                        (p0.lerp(p1, .65), .065, .085, {a: 1}), (p1, .046, .056, {a: .5, b_: .5}), (p1.lerp(p2, .4), .040, .046, {b_: 1}),
                        (p2, .028, .032, {b_: .5, c: .5}), (p3 + V((0, .02, .04)), .032, .032, {c: 1})], 10, "matte", fur))
            m.add(ball(p3 + V((0, -.01, .012)), .052, dark, c, "matte", 2, (1.0, 1.35, .65)))
            for dx in (-.028, 0, .028):
                q = p3 + V((dx, -.07, .012))
                m.add(horn([q, q + V((dx * .3, -.045, -.012))], .011, bone, c, "bone", 4))
    sk.feet = []

    def bw(p):
        t = max(0, min(1, (.28 - p.y) / .36))
        return {"hips": 1 - t, "spine": t}

    m.add(loft([((0, .50, .68), .05, .07), ((0, .40, .68), .15, .17), ((0, .22, .66), .14, .15), ((0, .04, .65), .15, .17),
                ((0, -.18, .66), .21, .25), ((0, -.32, .73), .18, .22), ((0, -.40, .80), .10, .13)], 16, "matte", fur, bw, jitter=.012, rng=m.rng))
    m.add(loft([((0, -.28, .74), .15, .17, {"spine": 1}), ((0, -.42, .88), .095, .11, {"neck": 1}), ((0, -.52, .94), .085, .09, {"head": 1})],
               12, "matte", fur))
    m.add(loft([((0, -.46, .95), .09, .095), ((0, -.55, .97), .11, .10), ((0, -.64, .95), .085, .075), ((0, -.72, .93), .055, .050),
                ((0, -.82, .92), .045, .040), ((0, -.855, .92), .020, .022)], 14, "matte", fur, "head"))
    m.add(loft([((0, -.54, .87), .065, .035), ((0, -.68, .845), .042, .024), ((0, -.79, .835), .026, .016)], 10, "matte", dark, "jaw"))
    m.add(ball((0, -.855, .93), .026, "#0c0908", "head", "matte", 1, (1.2, .9, .9)))
    for s in (-1, 1):
        m.add(ball((s * .062, -.655, .995), .018, "#ffffff", "head", "glow_ff3a10", 1, (1.3, .8, .8)))
        m.add(tube([V((s * .04, -.66, 1.022)), V((s * .10, -.60, 1.01))], [.022, .012], 6, "matte", dark, "head"))
        m.add(horn([V((s * .065, -.52, 1.05)), V((s * .11, -.48, 1.16)), V((s * .12, -.42, 1.22))], .040, dark, "head"))
        for i in range(4):
            y = -.67 - i * .045
            x = s * (.048 - i * .006)
            m.add(horn([V((x, y, .905)), V((x, y - .005, .862 - (.02 if i == 3 else 0)))], .010, "#e0d6bc", "head", "bone", 4))
            m.add(horn([V((x * .9, y + .02, .850)), V((x * .9, y + .015, .882))], .007, "#e0d6bc", "jaw", "bone", 4))
    # mane and bone spines
    for i in range(46):
        t = i / 45
        y = lerp(-.50, .20, t)
        z = .96 - .07 * t if y < -.40 else .93 - .11 * min(1, (y + .40) * 2)
        x = m.rng.uniform(-.11, .11) * (1 - t * .5)
        base = V((x, y, z - abs(x) * .5))
        m.add(horn([base, base + V((x * .4, .10, .06 - .04 * t))], .030, dark, "head" if y < -.45 else ("neck" if y < -.34 else "spine")))
    for i in range(7):
        y = -.30 + i * .11
        z = .95 - min(.14, (y + .30) * .5)
        m.add(horn([V((0, y, z - .04)), V((0, y + .05, z + .09 - .006 * i))], .030, bone, "spine" if y < .12 else "hips", "bone", 5))
    m.add(tube([V((0, .46, .72)), V((0, .66, .82)), V((0, .92, .76))], [.055, .040, .008], 8, "matte", fur,
               lambda p: {"tail1": 1} if p.y < .66 else {"tail2": 1}))
    m.add(ring_band((0, -.40, .84), .115, .022, .050, "#2a1a12", "neck", "matte", 18, "Y"))
    for i in range(10):
        a = math.tau * i / 10
        d = V((math.cos(a), 0, math.sin(a)))
        base = V((0, -.40, .84)) + d * .135
        m.add(horn([base, base + d * .065], .016, "#8d9096", "neck", "metal", 4))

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
    return {"model": m, "skel": sk, "clips": [idle, cycle("Walk", 18, run, False, 12), bite]}


# ------------------------------------------------------------------ spider

def spider():
    m = Model("minion_spider", 32)
    sk = Skeleton()
    sk.bone("root", (0, 0, 0), (0, 0, .1))
    sk.bone("body", (0, 0, .42), (0, -.3, .42), "root")
    sk.bone("abdomen", (0, .10, .46), (0, .55, .58), "body")
    shell_c, pale, ice = "#1f2c3c", "#8fb4cc", "7fe4ff"
    m.add(ball((0, -.08, .44), .20, shell_c, "body", "matte", 3, (1.0, 1.25, .68), jitter=.02, rng=m.rng))
    m.add(ball((0, .34, .55), .29, "#26384c", "abdomen", "matte", 3, (.95, 1.25, .88), jitter=.03, rng=m.rng))
    for i in range(3):
        y = .24 + i * .14
        for s in (-1, 1):
            crystal(m, (s * (.09 + .03 * (i == 1)), y, .72), (s * (.20 - .02 * i), y + .12, .98 - .05 * i), .045, "#ffffff", "abdomen", "glow_" + ice)
        crystal(m, (0, y + .04, .76), (0, y + .16, 1.05 - .06 * i), .055, "#bfeaff", "abdomen", "metal")
    m.add(ball((0, -.31, .43), .11, shell_c, "body", "matte", 2, (1.1, .9, .8)))
    for dx, dz, r in ((-.045, .045, .028), (.045, .045, .028), (-.085, .02, .015), (.085, .02, .015), (-.02, .08, .013), (.02, .08, .013)):
        m.add(ball((dx, -.392 + abs(dx) * .3, .44 + dz), r, "#ffffff", "body", "glow_" + ice, 1))
    for s in (-1, 1):
        m.add(tube([V((s * .05, -.38, .42)), V((s * .07, -.45, .36))], [.038, .026], 7, "matte", shell_c, "body"))
        m.add(horn([V((s * .07, -.45, .36)), V((s * .07, -.50, .28)), V((s * .03, -.50, .20))], .026, "#d8f4ff", "body", "bone", 6))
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
            m.add(tube([p0, p0.lerp(p1, .5) + V((0, 0, .02)), p1], [.052, .044, .036], 7, "matte", shell_c, up))
            m.add(ball(p1, .042, pale, up, "matte", 1))
            m.add(tube([p1, p1.lerp(p2, .5) + d * .06, p2], [.034, .024, .005], 7, "matte", shell_c, low))
            m.add(horn([p1, p1 + d * .06 + V((0, 0, .11))], .020, pale, up, "bone", 4))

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
    return {"model": m, "skel": sk, "clips": [idle, cycle("Walk", 16, walk, False, 12), attack]}


# ------------------------------------------------------------------ phoenix

def phoenix():
    m = Model("minion_phoenix", 33)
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
    red, orange, gold = "#8c1c08", "#d85410", "#e8a018"
    m.add(loft([((0, .24, 1.02), .03, .03), ((0, .12, 1.12), .13, .14), ((0, -.03, 1.22), .17, .18), ((0, -.14, 1.31), .12, .13),
                ((0, -.20, 1.42), .07, .075, {"neck": 1}), ((0, -.27, 1.55), .055, .055, {"head": 1})], 14, "matte", orange, "body"))
    m.add(ball((0, -.31, 1.60), .090, orange, "head", "matte", 3, (1.0, 1.15, 1.0)))
    m.add(horn([V((0, -.39, 1.61)), V((0, -.47, 1.59)), V((0, -.50, 1.52))], .040, "#3a2410", "head", "bone", 7))
    for s in (-1, 1):
        m.add(ball((s * .062, -.372, 1.622), .017, "#ffffff", "head", "glow_fff0a0", 1))
    for i in range(5):
        x = (i - 2) * .026
        m.add(tube(bezier((x, -.31, 1.68), (x * 2, -.22, 1.82), (x * 3, -.08, 1.82), (x * 4, .04, 1.90 - abs(x)), 6),
                   [.018, .022, .020, .016, .012, .007, .001], 5, "glow_ff8a10" if i % 2 else "matte", gold, "head", flat=.4))
    m.add(ball((0, -.165, 1.22), .075, "#ffffff", "body", "glow_ff9a10", 2, (1, .5, 1.2)))

    def feather(base, tip, width, bone, mat, colour):
        base, tip = V(base), V(tip)
        mid = base.lerp(tip, .45)
        p = loft([(base, width * .45, .008), (mid, width, .010), (base.lerp(tip, .8), width * .55, .006), (tip, .003, .003)], 6, mat, colour, bone)
        p.flat = True
        m.add(p)

    for s, side in ((1, ".L"), (-1, ".R")):
        a, b_ = "wing_a" + side, "wing_b" + side
        m.add(tube([V((s * .12, -.05, 1.30)), V((s * .58, .02, 1.45))], [.060, .040], 8, "matte", red, a))
        m.add(tube([V((s * .58, .02, 1.45)), V((s * 1.12, .14, 1.38))], [.040, .012], 8, "matte", red, b_))
        for i in range(9):
            t = i / 8
            base = V((s * lerp(.16, .56, t), lerp(-.04, .03, t), lerp(1.30, 1.44, t)))
            feather(base, base + V((s * .10 * t, .34 + .08 * t, -.20 - .10 * t)), .058, a, "matte", orange if i % 2 else red)
            feather(base + V((0, -.012, .012)), base + V((s * .05 * t, .18, -.05)), .050, a, "matte", gold)
        for i in range(11):
            t = i / 10
            base = V((s * lerp(.58, 1.10, t), lerp(.02, .14, t), lerp(1.45, 1.38, t)))
            tip = base + V((s * (.05 + .42 * t ** 2), .44 - .12 * t, -.26 + .24 * t))
            feather(base, tip, .055, b_, "glow_ff7a08" if i > 6 else "matte", orange if i % 2 else red)
            feather(base + V((0, -.012, .012)), base.lerp(tip, .45) + V((0, 0, .03)), .045, b_, "matte", gold)
    for i in range(7):
        x = (i - 3) * .06
        long = 1.0 - abs(i - 3) * .12
        mid = V((x * 1.8, .56, .90))
        feather((x * .4, .20, 1.08), mid, .055, "tail1", "matte", red if i % 2 else orange)
        feather(mid + V((0, -.08, .03)), (x * 3.2, .56 + .55 * long, .90 - .34 * long), .060, "tail2", "glow_ff9a10" if i % 2 == 0 else "matte", gold)

    def fly(p, amp=34, speed=1):
        f = S(p * speed)
        return {"wing_a.L": (0, -amp * f - 6, 0), "wing_a.R": (0, amp * f + 6, 0),
                "wing_b.L": (0, -amp * .8 * S(p * speed - .14), 0), "wing_b.R": (0, amp * .8 * S(p * speed - .14), 0),
                "@body": (0, 0, -.07 * f), "tail1": (6 * S(p * speed - .2), 0, 0), "tail2": (10 * S(p * speed - .35), 0, 0),
                "neck": (-4 * f, 0, 0)}

    swoop = Clip("Attack", 18, [(0, {}), (.4, {"body": (-30, 0, 0), "wing_a.L": (0, -50, 0), "wing_a.R": (0, 50, 0), "neck": (-20, 0, 0)}),
                                (.6, {"body": (30, 0, 0), "@body": (0, -.28, -.12), "wing_a.L": (0, 30, -20), "wing_a.R": (0, -30, 20), "neck": (24, 0, 0)}),
                                (1, {})], ground=False)
    return {"model": m, "skel": sk, "clips": [cycle("Idle", 30, fly, False, 12), cycle("Walk", 20, lambda p: dict(fly(p, 40), body=(22, 0, 0)), False, 12), swoop]}


# ------------------------------------------------------------------ imp

def imp():
    m = Model("minion_imp", 34)
    b = Body(m, H=1.05, shoulders=.125, bulk=.88, chest=1.05, head=1.55, arm_len=1.25, leg_bulk=.95)
    h = b.H
    for s, side in ((1, ".L"), (-1, ".R")):
        b.skel.bone("wing" + side, (s * .07, .09, .78), (s * .50, .20, 1.02), "chest")
    b.skel.bone("tail", (0, .07, .55), (0, .42, .42), "hips")
    skin, dk = "#9a2a14", "#4a120a"
    b.flesh(torso=skin, upper=skin, lower=skin, legs=dk, boots=None, gloves=dk, claws="#e8c890")
    z0 = b.j["head"].z
    b.head(skin, glow_eyes="ffd020", gaunt=.8, ears=False)
    for s, side in ((1, ".L"), (-1, ".R")):
        m.add(horn([V((s * .06, .0, z0 + .06)), V((s * .15, .03, z0 + .09)), V((s * .22, .06, z0 + .16))], .030, skin, "head", "skin", 6))
        m.add(horn(bezier((s * .04, -.04, z0 + .17), (s * .08, -.06, z0 + .25), (s * .13, .02, z0 + .28), (s * .12, .08, z0 + .24), 6), .026, "#2a1a14", "head", "bone"))
        an = b.j["ankle" + side]
        m.add(loft([(an, .024, .026), (an + V((0, -.05, -.035)), .030, .020), (an + V((0, -.10, -.045)), .026, .012)], 8, "skin", dk, "foot" + side))
        root = V((s * .07, .09, .78))
        elbow = V((s * .36, .17, 1.06))
        tips = [V((s * .66, .26, 1.00)), V((s * .55, .26, .72)), V((s * .38, .22, .56)), V((s * .16, .14, .56))]
        bone = "wing" + side
        m.add(tube([root, elbow, tips[0]], [.022, .018, .004], 6, "skin", dk, bone))
        for t in tips[1:3]:
            m.add(tube([elbow, t], [.011, .002], 5, "skin", dk, bone))
        edge = [elbow] + tips
        for i in range(len(edge) - 2):
            pass

        def membrane(u, v, root=root, elbow=elbow, tips=tips):
            path = [elbow.lerp(tips[0], .98)] + tips
            f = u * (len(path) - 2) + 1
            i = min(int(f), len(path) - 2)
            outer = path[i].lerp(path[i + 1], f - i)
            sag = abs(math.sin(u * math.pi * 3)) * .05
            outer = outer.lerp(elbow, sag)
            inner = elbow.lerp(root, u)
            return inner.lerp(outer, v)

        m.add(g.surface(membrane, 18, 3, "cloth", "#7a1a0c", bone))
        m.add(horn([elbow, elbow + V((s * .02, -.02, .08))], .016, "#e8c890", bone, "bone", 4))
    pts = bezier((0, .07, .55), (0, .32, .38), (0, .48, .46), (0, .50, .68), 9)
    m.add(tube(pts, [.035, .030, .026, .022, .019, .016, .014, .012, .010, .008], 7, "skin", skin, "tail"))
    m.add(extrude([(-.05, 0), (0, .11), (.05, 0), (0, .025)], pts[-1], (1, 0, 0), (0, .05, 1), .016, "#ff8a18", "tail", "matte", .2))
    m.add(ball((0, -.075, .73), .040, "#ffffff", "chest", "glow_ff8a10", 2, (1, .5, 1)))
    c = b.j["grip.R"] + V((-.02, -.06, .0))
    m.add(ball(c, .055, "#ffffff", "hand.R", "glow_ff7a08", 2))
    crystal(m, c, c + V((0, .02, .17)), .042, "#ffffff", "hand.R", "glow_ffc030")
    g.skirt(b, "#2a1a12", .555, .36, flare=1.5, ragged=.2)

    def flap(clip, amp, rate):
        keys = []
        n = max(8, clip.frames // 2)
        for i in range(n + 1):
            t = i / n
            pose = dict(clip.sample(t))
            f = S(t * rate)
            pose.update({"wing.L": (0, -amp * f, -amp * .7 * f), "wing.R": (0, amp * f, amp * .7 * f), "tail": (10 * S(t), 0, 22 * S(t + .2))})
            keys.append((t, pose))
        return Clip(clip.name, clip.frames, keys, clip.loop, clip.ground)

    base_clips = {c.name: c for c in clips("claws")}
    out = [flap(base_clips["Idle"], 14, 3), flap(base_clips["Run"], 30, 2), flap(base_clips["Attack"], 26, 2)]
    out[1].name = "Walk"
    return {"model": m, "skel": b.skel, "clips": out, "base": stance("claws", 18, 20, 7)}


# ------------------------------------------------------------------ undead

def grave_servant():
    m = Model("minion_servant", 35)
    b = skeleton_body(m, 1.72, "#a8a684", "50ff80", 1.25)
    g.helm(b, "open", g.IRON, "#5a5a48")
    g.pauldron(b, ".L", 1.0, g.IRON, "#5a5a48", 2)
    g.belt(b, "#232016", "#6a6a50", z=.56, pouches=0, grow=.010)
    g.skirt(b, "#1e3a26", .555, .30, flare=1.35, ragged=.18, gap=50, grow=.014)
    g.cape(b, "#1a3020", .48, .8, ragged=.3)
    g.sword(b, ".R", .78, .050, "#7a776a", "#5a5a48", glow="40e870")
    g.shield(b, "round", "#2a3a28", "#6a6a58", "#8a8a68", .85)
    m.add(ball((0, 0, 1.22), .075, "#ffffff", "chest", "glow_40e870", 2))
    return {"model": m, "skel": b.skel, "base": stance("shield", 12, 10, 4),
            "clips": [c for c in clips("shield") if c.name in ("Idle", "Walk", "Attack", "Death")]}


def bone_golem():
    """A hulking construct of fused remains around a corpse-light core."""
    m = Model("minion_golem", 36)
    b = Body(m, H=2.3, shoulders=.160, bulk=1.7, chest=1.45, hips=1.0, head=.9, leg_bulk=1.3, arm_len=1.22, stance=1.3)
    h, j = b.H, b.j
    bone, dark, glow = "#b0a27e", "#4a4234", "58ffb0"
    g.skull(m, V((0, -.10, j["head"].z + .03)), .165, "head", bone, glow=glow)
    for s in (-1, 1):
        m.add(horn(bezier((s * .12, -.06, j["head"].z + .12), (s * .30, -.02, j["head"].z + .14), (s * .38, -.14, j["head"].z + .22),
                          (s * .32, -.26, j["head"].z + .30), 7), .055, dark, "head", "bone", 7))
    m.add(tube([V((0, .08, h * .53)), V((0, .13, h * .68)), V((0, .06, h * .84))], [.09, .11, .08], 10, "bone", dark, b.torso_w))
    m.add(ball((0, -.02, h * .70), .18, "#ffffff", "chest", "glow_" + glow, 2, (1, .7, 1.15), jitter=.18, rng=m.rng))
    for i, z in enumerate((.615, .655, .698, .742, .786)):
        rx = (.22, .30, .36, .37, .30)[i]
        for s in (-1, 1):
            m.add(tube([V((s * rx * math.sin(a), .06 + rx * .72 * math.cos(a), z * h - .05 * a)) for a in (.1, .65, 1.35, 2.05, 2.7)],
                       [.042, .048, .046, .038, .020], 7, "bone", bone, "chest" if z > .66 else "spine"))
    for i in range(9):
        a = m.rng.uniform(-1.4, 1.4)
        g.skull(m, V((math.sin(a) * .27, .14 + math.cos(a) * .12, h * m.rng.uniform(.64, .80))), m.rng.uniform(.070, .100), "chest", "#9a8c6a")
    for i in range(12):
        x = m.rng.uniform(-.28, .28)
        z = m.rng.uniform(.68, .82) * h
        m.add(horn([V((x, .22, z)), V((x * 1.6, .40 + m.rng.uniform(0, .12), z + .16))], .050, bone, "chest", "bone", 6))
    m.add(loft([((0, 0, h * .50), .17, .12), ((0, 0, h * .55), .20, .14), ((0, 0, h * .60), .12, .10)], 12, "bone", dark, "hips", jitter=.02, rng=m.rng))
    for side in (".L", ".R"):
        s = 1 if side == ".L" else -1
        sh, el, wr = j["shoulder" + side], j["elbow" + side], j["wrist" + side]
        hp, kn, an = j["hip" + side], j["knee" + side], j["ankle" + side]

        def limb(p, q, r, name, n=2):
            for i in range(n):
                off = V((m.rng.uniform(-1, 1), m.rng.uniform(-1, 1), 0)) * r * .8 * (i > 0)
                m.add(tube([p + off, p.lerp(q, .15) + off, p.lerp(q, .5) + off * .6, p.lerp(q, .85) + off, q + off],
                           [r * 1.5, r * 1.05, r * .75, r * 1.0, r * 1.35], 9, "bone", bone if i == 0 else dark, name))

        limb(sh, el, .068, "upper_arm" + side, 3)
        limb(el, wr, .085, "forearm" + side, 4)
        limb(hp, kn, .082, "thigh" + side, 3)
        limb(kn, an, .070, "shin" + side, 3)
        g.skull(m, sh + V((s * .08, -.04, .07)), .145, "upper_arm" + side, bone, glow=glow if s > 0 else None)
        for i in range(3):
            p = sh + V((s * (.10 + i * .05), .04 + i * .05, .10 - i * .02))
            m.add(horn([p, p + V((s * .14, .04, .22 - i * .04))], .060, bone, "upper_arm" + side, "bone", 6))
        # club fists
        m.add(ball(wr + V((0, -.01, -.10)), .13, dark, "hand" + side, "bone", 2, (1, 1, 1.15), jitter=.2, rng=m.rng))
        for i in range(5):
            a = -1.6 + i * .8
            base = wr + V((math.sin(a) * .09, -math.cos(a) * .09, -.16))
            m.add(horn([base, base + V((math.sin(a) * .07, -math.cos(a) * .10, -.14))], .045, bone, "hand" + side, "bone", 6))
        m.add(ball(an + V((0, -.05, -.05)), .11, dark, "foot" + side, "bone", 2, (1, 1.5, .55), jitter=.18, rng=m.rng))
        for dx in (-.06, .0, .06):
            p = an + V((dx, -.17, -.07))
            m.add(horn([p, p + V((dx * .4, -.10, -.02))], .032, bone, "foot" + side, "bone", 5))
    g.chain(m, [V((-.30, -.20, 1.82)), V((-.10, -.30, 1.45)), V((.16, -.27, 1.30)), V((.30, -.14, 1.55))], .045, "chest", "#4a4844")
    return {"model": m, "skel": b.skel, "base": stance("claws", 16, 12, 7),
            "clips": [c for c in clips("claws", heavy=True) if c.name in ("Idle", "Walk", "Attack", "Death")]}


# ------------------------------------------------------------------ storm spirits

def elemental():
    m = Model("minion_elemental", 37)
    sk = Skeleton()
    sk.bone("root", (0, 0, 0), (0, 0, .1))
    sk.bone("body", (0, 0, .95), (0, 0, 1.45), "root")
    sk.bone("head", (0, -.02, 1.68), (0, -.02, 1.92), "body")
    for s, side in ((1, ".L"), (-1, ".R")):
        sk.bone("arm_a" + side, (s * .36, 0, 1.52), (s * .56, -.02, 1.16), "body")
        sk.bone("arm_b" + side, (s * .56, -.02, 1.16), (s * .62, -.16, .76), "arm_a" + side)
    sk.bone("orbit", (0, 0, 1.2), (0, 0, 1.4), "body")
    rock, spark = "#2c3448", "9fe8ff"

    def stone(c, r, bone, scale=(1, 1, 1)):
        p = ball(c, r, rock, bone, "stone", 2, scale, .26, m.rng)
        p.flat = True
        m.add(p)

    stone((0, .03, 1.42), .27, "body", (1.3, .85, 1.0))
    stone((0, .04, 1.04), .14, "body", (1.1, .9, 1.1))
    stone((0, .02, .72), .085, "body", (1, 1, 1.4))
    stone((0, 0, .45), .050, "orbit", (1, 1, 1.5))
    m.add(ball((0, -.17, 1.40), .11, "#ffffff", "body", "glow_" + spark, 2, (1, .7, 1.2), jitter=.2, rng=m.rng))
    stone((0, -.02, 1.80), .15, "head", (1, 1, 1.15))
    for s in (-1, 1):
        m.add(ball((s * .056, -.16, 1.81), .024, "#ffffff", "head", "glow_" + spark, 1, (1.5, .7, .6)))
        crystal(m, (s * .08, 0, 1.90), (s * .22, .06, 2.20), .055, "#ffffff", "head", "glow_58b8ff")
        crystal(m, (s * .34, .02, 1.60), (s * .58, .08, 1.98), .090, "#ffffff", "body", "glow_58b8ff")
        crystal(m, (s * .24, .14, 1.56), (s * .34, .34, 1.92), .065, "#9ac8e8", "body", "metal")
        side = ".L" if s > 0 else ".R"
        stone((s * .40, 0, 1.52), .15, "arm_a" + side)
        stone((s * .53, -.02, 1.22), .09, "arm_a" + side, (1, 1, 1.4))
        stone((s * .60, -.10, .96), .12, "arm_b" + side, (1, 1, 1.35))
        stone((s * .63, -.17, .70), .14, "arm_b" + side)
        for i in range(3):
            base = V((s * (.60 + i * .035), -.20 - .02 * (i == 1), .62))
            crystal(m, base, base + V((s * .02 * i, -.08, -.20)), .034, "#ffffff", "arm_b" + side, "glow_" + spark)
        for a, b_, bone in (((s * .30, -.06, 1.50), (s * .52, -.04, 1.22), "arm_a" + side), ((s * .55, -.04, 1.18), (s * .62, -.14, .78), "arm_b" + side)):
            a, b_ = V(a), V(b_)
            pts = [a] + [a.lerp(b_, t) + V((m.rng.uniform(-.06, .06), m.rng.uniform(-.08, -.02), m.rng.uniform(-.04, .04))) for t in (.25, .5, .75)] + [b_]
            m.add(tube(pts, .013, 4, "glow_" + spark, "#ffffff", bone))
    for i in range(7):
        a = math.tau * i / 7
        c = V((math.cos(a) * .50, math.sin(a) * .36, .90 + .18 * math.sin(a * 2)))
        crystal(m, c - V((0, 0, .07)), c + V((0, 0, .09)), .038, "#ffffff", "orbit", "glow_58b8ff")

    def float_(p):
        return {"@body": (0, 0, .05 * S(p)), "arm_a.L": (6 * S(p), -6 - 5 * S(p), 0), "arm_a.R": (6 * S(p - .2), 6 + 5 * S(p), 0),
                "arm_b.L": (-14 - 6 * S(p - .2), 0, 0), "arm_b.R": (-14 - 6 * S(p - .4), 0, 0), "head": (0, 0, 8 * S(p)), "orbit": (0, 0, 360 * p)}

    idle = cycle("Idle", 90, float_, False, 16)
    walk = cycle("Walk", 40, lambda p: dict(float_(p), body=(16, 0, 0)), False, 16)
    slam = Clip("Attack", 18, [(0, {}), (.38, {"body": (-16, 0, 0), "arm_a.L": (-140, -20, 0), "arm_a.R": (-140, 20, 0), "arm_b.L": (-30, 0, 0), "arm_b.R": (-30, 0, 0), "orbit": (0, 0, 60)}),
                               (.60, {"body": (28, 0, 0), "@body": (0, -.18, -.08), "arm_a.L": (-55, 12, 0), "arm_a.R": (-55, -12, 0), "orbit": (0, 0, 200)}),
                               (1, {"orbit": (0, 0, 360)})], ground=False)
    return {"model": m, "skel": sk, "clips": [idle, walk, slam]}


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
    return {"model": m, "skel": sk, "clips": [idle, walk, zap]}


MODELS = {
    "minion_hound": hound, "minion_spider": spider, "minion_phoenix": phoenix, "minion_imp": imp,
    "minion_servant": grave_servant, "minion_golem": bone_golem, "minion_elemental": elemental, "minion_wisp": wisp,
}
