"""Pauldrons, helms, hoods, shields and weapons fitted to a character's joints."""
import math
import random

from swlib.core import (V, TAU, Part, ball, bezier, blade, blend, box, extrude, horn, lerp, loft,
                   ring_band, shell, smooth, surface, tube, srgb)

from . import bones

STEEL = "#777d86"
DARKSTEEL = "#474b54"
IRON = "#3a3734"
BRONZE = "#8c6a38"
GOLD = "#b08a3c"
LEATHER = "#4a3020"
LEATHER_D = "#2b1c13"
BONE = "#b9ab8c"
WOOD = "#4b3624"


# ------------------------------------------------------------------ armour

def pauldron(b, side, size=1.0, colour=STEEL, rim=BRONZE, layers=3, spikes=0, mat="metal"):
    s = 1 if side == ".L" else -1
    h = b.H
    sh = b.j["shoulder" + side]
    r = .066 * h * size * b.bulk ** .35
    centre = sh + V((s * .006 * h, 0, .004 * h))
    w = {"upper_arm" + side: .65, "chest": .35}
    for i in range(layers):
        rr = r * (1 - i * .09)
        drop = V((s * i * r * .34, 0, -i * r * .42))
        tilt = math.radians(24 + i * 16)

        def fn(u, v, rr=rr, drop=drop, tilt=tilt, i=i):
            az = lerp(-math.pi * .5, math.pi * .5, u)          # front to back
            el = lerp(-.28, .92 if i == 0 else .55, v) * math.pi * .5 + .25
            x = math.sin(el) * rr * 1.02
            y = math.sin(az) * math.cos(el) * rr * 1.08
            z = math.cos(az) * math.cos(el) * rr * .92
            # dome opening downwards, tipped over the arm
            xx = x * math.cos(tilt) + z * math.sin(tilt)
            zz = -x * math.sin(tilt) + z * math.cos(tilt)
            return centre + drop + V((s * xx, y, zz))

        b.m.add(shell(fn, 8, 4, .006 * h, mat, colour, w if i == 0 else {"upper_arm" + side: 1}, rim=rim))
    for i in range(spikes):
        a = (i - (spikes - 1) / 2) * .55
        base = centre + V((s * r * .42, math.sin(a) * r * .7, math.cos(a) * r * .72))
        tip = base + V((s * r * .75, math.sin(a) * r * .45, math.cos(a) * r * .75))
        b.m.add(horn([base, base.lerp(tip, .5) + V((0, 0, r * .08)), tip], r * .17, "#c7c2b4" if mat != "metal" else colour,
                     w, "bone" if mat != "metal" else "metal"))


def braid(b, colour):
    """A thick plait falling over one shoulder."""
    h, k = b.H, b.head_scale
    z0 = b.j["head"].z
    path = bezier((.030 * h, .030 * h, z0 + .070 * h), (.090 * h, .030 * h, z0 + .000 * h), (.072 * h, -.085 * h, z0 - .050 * h),
                  (.060 * h, -.085 * h, z0 - .160 * h), 13)
    for i in range(len(path) - 1):
        r = lerp(.022, .010, i / (len(path) - 1)) * h
        side = V(((i % 2 * 2 - 1) * r * .28, 0, 0))
        mid = path[i].lerp(path[i + 1], .5) + side
        b.m.add(loft([(path[i] - side, r * .35, r * .3), (mid, r, r * .75), (path[i + 1] + side, r * .3, r * .25)], 8, "matte", colour,
                     "head" if i < 5 else "chest"))
    b.m.add(ball(path[-1], .012 * h, GOLD, "chest", "metal", 1))


# ------------------------------------------------------------------- cloth


def hood(b, colour, depth=1.0, peak=0.0, open_deg=68, drape=True, brow=.108):
    """Deep cowl: open around the face, closing above the brow and overhanging it."""
    h, k = b.H, b.head_scale
    base = b.j["head"].z
    radii = [.064, .068, .070, .072, .068, .052, .006]

    def fn(u, v):
        z = lerp(-.014, .156, v)
        opening = math.radians(open_deg) * (1 - smooth((z - (brow - .040)) / .045)) ** .5
        a = lerp(opening, TAU - opening, u)
        t = v * (len(radii) - 1)
        i = min(int(t), len(radii) - 2)
        rad = lerp(radii[i], radii[i + 1], t - i)
        rad *= 1 + .055 * math.sin(a * 7 + z * 55) * math.sin(v * 3.0) + .035 * math.sin(a * 13 - z * 90) * (1 - abs(2 * v - 1))
        front = max(0.0, math.cos(a))
        brim = front ** 2 * math.exp(-((z - brow) / .035) ** 2)
        y = -math.cos(a) * rad * (1.04 + .16 * front * depth) - .012 * brim * depth + .006 + .045 * peak * v ** 6
        droop = .014 * brim * depth
        return V((math.sin(a) * rad * 1.10 * h * k, y * h * k, base + (z - droop) * h * k))

    b.m.add(surface(fn, 24, 14, "cloth", colour, "head"))
    if drape:
        b.m.add(loft([((0, .006 * h, .778 * h), .128 * h * b.chest ** .6, .092 * h),
                      ((0, .010 * h, .818 * h), .092 * h * b.chest ** .4, .076 * h),
                      ((0, .010 * h, .850 * h), .060 * h, .058 * h),
                      ((0, .012 * h, .884 * h), .050 * h, .054 * h)], 26, "cloth", colour, "chest", cap=(False, False),
                     jitter=.0022 * h, rng=b.m.rng, double=True))


def helm(b, style="great", colour=STEEL, trim=BRONZE, plume=None):
    h, k, m = b.H, b.head_scale, b.m
    z0 = b.j["head"].z

    def at(z, r, ry=None, y=.002):
        return ((0, y * h * k, z0 + z * h * k), r * h * k, (ry or r * 1.12) * h * k)

    if style == "great":
        m.add(loft([at(-.008, .050), at(.020, .055), at(.070, .056), at(.110, .052), at(.135, .036), at(.147, .010)],
                   16, "metal", colour, "head"))
        front = -.062 * h * k
        m.add(loft([at(.056, .0560), at(.068, .0565)], 16, "matte", "#040202", "head", arc=(-62, 62), double=True))
        m.add(box((0, front - .002 * h, z0 + .038 * h * k), (.010 * h * k, .014 * h * k, .070 * h * k), trim, "head", "metal", bevel=.003 * h))
        m.add(loft([at(.069, .0575), at(.080, .0575)], 16, "metal", trim, "head", arc=(-70, 70), double=True))
    elif style == "open":
        m.add(loft([at(.062, .056), at(.095, .056), at(.125, .046), at(.143, .022), at(.150, .006)], 16, "metal", colour, "head"))
        m.add(loft([at(.058, .060), at(.070, .060)], 16, "metal", trim, "head", cap=(False, False), double=True))
        for s in (-1, 1):
            m.add(extrude([(0, .065), (.030, .060), (.022, -.004), (.004, .004)],
                          V((s * .052 * h * k, 0, z0)), (0, -h * k, 0), (0, 0, h * k), .006 * h, colour, "head", "metal")) 
        m.add(box((0, -.062 * h * k, z0 + .050 * h * k), (.011 * h, .010 * h, .052 * h), trim, "head", "metal", bevel=.003 * h))
    elif style == "horned":
        helm(b, "great", colour, trim)
        for s in (-1, 1):
            pts = bezier((s * .048 * h, 0, z0 + .090 * h), (s * .125 * h, .01 * h, z0 + .090 * h),
                         (s * .140 * h, -.02 * h, z0 + .150 * h), (s * .112 * h, -.050 * h, z0 + .215 * h), 8)
            m.add(horn(pts, .022 * h * k, "#8d806a", "head", "bone", 8))
    if style != "horned":
        m.add(tube(bezier((0, -.058 * h * k, z0 + .098 * h * k), (0, -.040 * h * k, z0 + .165 * h * k),
                          (0, .030 * h * k, z0 + .172 * h * k), (0, .064 * h * k, z0 + .085 * h * k), 8),
                   .006 * h, 6, "metal", trim, "head"))
    if plume:
        for i in range(9):
            t = i / 8
            base = V((0, lerp(-.02, .060, t) * h, z0 + lerp(.150, .110, t) * h))
            m.add(tube([base, base + V((0, .030 * h, .045 * h - .02 * h * t)), base + V((0, .075 * h + .03 * h * t, .020 * h - .07 * h * t))],
                       [.010 * h, .012 * h, .001 * h], 6, "matte", plume, "head", flat=.5))


# ----------------------------------------------------------------- weapons
# Weapons are modelled in the rest pose: the fist is at grip, the business end
# points forwards (-Y) with a slight lift so it reads from the game camera.

FORWARD = V((0, -1, .30)).normalized()


def _grip(b, side):
    return b.j["grip" + side].copy(), "hand" + side


def sword(b, side=".R", length=.95, width=.055, colour="#9aa1aa", guard=BRONZE, direction=None, glow=None, curve=0.0):
    g, bone = _grip(b, side)
    d = (direction or FORWARD).normalized()
    s = V((0, 0, 1)) - d * d.z
    s.normalize()
    m = b.m
    m.add(tube([g - d * .13, g + d * .07], .019, 8, "matte", LEATHER_D, bone))
    m.add(ball(g - d * .15, .032, guard, bone, "metal", 1))
    base = g + d * .085
    m.add(tube([base - s * width * 1.9, base, base + s * width * 1.9], [.010, .024, .010], 6, "metal", guard, bone))
    for sg in (-1, 1):
        m.add(ball(base + s * width * 1.95 * sg, .017, guard, bone, "metal", 1))
    st = [(0, width * .9, width * .9), (length * .12, width, width), (length * .7, width * .85, width * .85 + curve * .5),
          (length * .9, width * .6 - curve, width * .6 + curve), (length, .002, .002)]
    m.add(blade(base, d, s, st, .012, colour, bone))
    if glow:
        for sg in (-1, 1):
            n = d.cross(s).normalized() * .0125 * sg
            m.add(tube([base + d * .08 + n * .92, base + d * length * .70 + n * .92], [.0042, .0018], 4, "glow_" + glow, "#ffffff", bone))


def dagger(b, side=".R", colour="#9aa1aa", glow=None, direction=None):
    sword(b, side, .46, .040, colour, IRON, direction or V((0, -1, -.15)), glow, curve=.012)


def axe(b, side=".R", length=.80, head=.24, colour=STEEL, double=False, direction=None):
    g, bone = _grip(b, side)
    d = (direction or FORWARD).normalized()
    s = V((0, 0, 1)) - d * d.z
    s.normalize()
    m = b.m
    m.add(tube([g - d * .24, g, g + d * length], [.022, .024, .021], 8, "matte", WOOD, bone))
    m.add(ball(g - d * .25, .030, IRON, bone, "metal", 1))
    c = g + d * (length - .09)
    k = head
    shape = [(-.14 * k, .06 * k), (-.30 * k, .50 * k), (-.62 * k, .98 * k), (-.20 * k, 1.12 * k), (.30 * k, 1.10 * k),
             (.70 * k, .92 * k), (.34 * k, .46 * k), (.22 * k, .06 * k)]
    for sign in ((-1, 1) if double else (-1,)):
        m.add(extrude([(u, v * sign) for u, v in shape], c, d, s, .022, colour, bone, "metal", .12, edge="#c9ced3"))
    m.add(tube([c - d * .09, c + d * .09], .034, 8, "metal", IRON, bone))
    m.add(horn([c + d * .09, c + d * .20], .022, IRON, bone, "metal"))
    if not double:
        m.add(horn([c + s * .03, c + s * .16 + d * .02], .022, colour, bone, "metal"))


def maul(b, side=".R", length=.95, size=1.0, colour=IRON, direction=None):
    g, bone = _grip(b, side)
    d = (direction or FORWARD).normalized()
    s = V((0, 0, 1)) - d * d.z
    s.normalize()
    m = b.m
    m.add(tube([g - d * .28, g + d * length], [.030, .034], 8, "matte", WOOD, bone))
    c = g + d * length
    head = loft([(c - s * .22 * size, .085 * size, .085 * size), (c - s * .17 * size, .125 * size, .125 * size),
                 (c, .105 * size, .105 * size), (c + s * .17 * size, .125 * size, .125 * size),
                 (c + s * .22 * size, .085 * size, .085 * size)], 8, "metal", colour, bone)
    head.flat = True
    m.add(head)
    for off in (-.12, .12):
        hoop = loft([(c + s * (off - .016) * size, .128 * size, .128 * size), (c + s * (off + .016) * size, .128 * size, .128 * size)],
                    8, "metal", BRONZE, bone, cap=(False, False), double=True)
        hoop.flat = True
        m.add(hoop)
    side_axis = d.cross(s).normalized()
    for off in (-.14, 0, .14):
        for q in (d, side_axis, -side_axis):
            base = c + s * off * size + q * .10 * size
            m.add(horn([base, base + q * .10 * size], .030 * size, "#8b8d90", bone, "metal"))


def mace(b, side=".R", length=.62, colour=STEEL, direction=None):
    g, bone = _grip(b, side)
    d = (direction or FORWARD).normalized()
    s = V((0, 0, 1)) - d * d.z
    s.normalize()
    t = d.cross(s).normalized()
    b.m.add(tube([g - d * .14, g + d * length], [.021, .025], 8, "matte", LEATHER_D, bone))
    c = g + d * length
    b.m.add(ball(c, .068, colour, bone, "metal", 1))
    for i in range(6):
        a = TAU * i / 6
        q = s * math.cos(a) + t * math.sin(a)
        b.m.add(extrude([(-.085, .03), (.0, .135), (.075, .04)], c, d, q, .018, colour, bone, "metal", .1, edge="#c9ced3"))
    b.m.add(horn([c + d * .05, c + d * .17], .028, BRONZE, bone, "metal"))


def staff(b, side=".R", colour=WOOD, top="orb", glow="66ccff", height=2.05, direction=None):
    """A walking staff held near its middle, standing almost upright."""
    g, bone = _grip(b, side)
    d = (direction or V((0, -.30, 1))).normalized()
    m = b.m
    low = g - d * (g.z - .06)
    high = low + d * height
    mid = low.lerp(high, .5)
    m.add(tube([low, low.lerp(mid, .55) + V((.015, 0, 0)), g, mid.lerp(high, .5) + V((-.016, .01, 0)), high],
               [.015, .021, .024, .022, .028], 8, "matte", colour, bone))
    for t in (.3, .62, .9):
        c = low.lerp(high, t)
        m.add(tube([c - d * .02, c + d * .02], .030, 8, "metal", BRONZE, bone))
    u = V((1, 0, 0))
    v = d.cross(u).normalized()
    if top == "orb":
        c = high + d * .16
        for i in range(3):
            a = TAU * i / 3 + .5
            q = u * math.cos(a) + v * math.sin(a)
            m.add(tube(bezier(high - d * .02, high + q * .14, c + q * .15, c + q * .05 + d * .13, 7),
                       [.022, .022, .020, .017, .014, .011, .008, .002], 6, "metal", BRONZE, bone))
        crystal = loft([(c - d * .10, .006, .006), (c, .068, .068), (c + d * .13, .004, .004)], 6, "glow_" + glow, "#ffffff", bone)
        crystal.flat = True
        m.add(crystal)
    elif top == "skull":
        skull(m, high + d * .075, .085, bone, glow=glow)
        for s in (-1, 1):
            m.add(horn(bezier(high + d * .09 + u * s * .05, high + d * .12 + u * s * .17, high + d * .24 + u * s * .17, high + d * .30 + u * s * .08, 6), .024, BONE, bone, "bone"))
    elif top == "lantern":
        arm = high + V((0, -.16, .03))
        m.add(tube(bezier(high - d * .05, high + d * .14, arm + V((0, 0, .14)), arm, 8), .016, 6, "metal", IRON, bone))
        c = arm + V((0, 0, -.13))
        m.add(tube([arm, c + V((0, 0, .085))], .006, 4, "metal", IRON, bone))
        m.add(box(c, (.085, .085, .11), "#ffffff", bone, "glow_" + glow, bevel=.02))
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.add(tube([c + V((sx * .05, sy * .05, -.07)), c + V((sx * .05, sy * .05, .07))], .008, 4, "metal", IRON, bone))
        for z in (-.075, .075):
            m.add(box(c + V((0, 0, z)), (.12, .12, .022), IRON, bone, "metal", bevel=.008))
    elif top == "crook":
        pts = bezier(high, high + d * .22, high + d * .24 + v * .22, high + d * .06 + v * .20, 10)
        m.add(tube(pts, [.028, .027, .025, .023, .021, .019, .017, .015, .013, .010, .006], 8, "matte", colour, bone))
        c = high + d * .085 + v * .10
        m.add(ball(c, .050, "#ffffff", bone, "glow_" + glow, 1))


def scythe(b, side=".R", glow="3fe0b0"):
    g, bone = _grip(b, side)
    d = V((0, -.22, 1)).normalized()
    m = b.m
    low = g - d * .78
    high = g + d * .98
    m.add(tube([low, g, g.lerp(high, .5) + V((.02, 0, 0)), high], [.020, .025, .024, .028], 8, "matte", "#2a211c", bone))
    m.add(horn([low, low - d * .13], .022, IRON, bone, "metal"))
    fwd = V((0, -1, -.05)).normalized()
    shape = [(-.06, -.045), (.02, .085), (.24, .12), (.48, .075), (.66, -.055), (.80, -.27), (.56, -.11), (.36, -.035), (.16, -.015), (.02, -.055)]
    up = fwd.cross(V((1, 0, 0))).normalized()
    if up.z < 0:
        up = -up
    m.add(extrude(shape, high - d * .03, fwd, up, .018, DARKSTEEL, bone, "metal", .14, edge="#b9c4c4"))
    m.add(tube([high - d * .03 + fwd * a + up * b_ for a, b_ in ((.05, .025), (.26, .045), (.46, .012), (.62, -.085))],
               [.016, .014, .011, .004], 5, "glow_" + glow, "#ffffff", bone))
    skull(m, high + d * .02, .05, bone)


def bow(b, side=".L", size=1.0, colour=WOOD, glow=None):
    g, bone = _grip(b, side)
    m = b.m
    top = V((0, -.02, 1)).normalized()
    fw = V((0, -1, 0))
    for s in (1, -1):
        pts = bezier(g, g + top * s * .28 * size + fw * .12, g + top * s * .60 * size + fw * .02, g + top * s * .74 * size - fw * .15, 10)
        m.add(tube(pts, [.028, .027, .026, .024, .022, .020, .018, .016, .013, .010, .006], 7, "matte", colour, bone, flat=.6))
        m.add(horn([pts[-1], pts[-1] + top * s * .05 + fw * .07], .014, BONE, bone, "bone"))
    a = g + top * .72 * size - fw * .14
    c = g - top * .72 * size - fw * .14
    m.add(tube([a, c], .0045, 4, "matte", "#cfc6ae", bone))
    m.add(tube([g - top * .07, g + top * .07], .031, 8, "matte", LEATHER_D, bone))


def quiver(b, colour=LEATHER, fletch="#8a2b22", flip=1):
    h = b.H
    a = V((-.10 * flip, .13, .55 * h))
    c = V((.09 * flip, .15, .80 * h))
    d = (c - a).normalized()
    b.m.add(tube([a, c], [.050, .068], 10, "matte", colour, "chest"))
    for p in (a, c):
        b.m.add(tube([p - d * .02, p + d * .02], .072 if p is c else .056, 10, "metal", BRONZE, "chest"))
    rng = b.m.rng
    for i in range(7):
        o = V((rng.uniform(-.04, .04), rng.uniform(-.03, .03), 0))
        tip = c + d * rng.uniform(.12, .22) + o
        b.m.add(tube([c + o * .5, tip], .006, 4, "matte", WOOD, "chest"))
        for axis in (V((1, 0, 0)), V((0, 1, 0))):
            b.m.add(extrude([(0, -.028), (-.09, -.022), (-.075, 0), (-.09, .022), (0, .028), (.03, 0)],
                            tip, d, axis, .004, fletch, "chest", "matte"))


def shield(b, kind="kite", colour="#5a2320", rim=STEEL, emblem=GOLD, size=1.0, side=".L"):
    """Strapped to the outside of the forearm, facing forwards."""
    s = 1 if side == ".L" else -1
    el, wr = b.j["elbow" + side], b.j["wrist" + side]
    bone = "forearm" + side
    c = el.lerp(wr, .62) + V((s * .05, -.14, .0))
    if kind == "tower":
        w, ht = .34 * size, .62 * size
        outline = lambda v: w * (1.0 if .08 < v < .9 else .86)
    elif kind == "round":
        w, ht = .33 * size, .33 * size
        outline = lambda v: w * math.sqrt(max(.04, 1 - (2 * v - 1) ** 2))
    else:  # kite
        w, ht = .29 * size, .50 * size
        outline = lambda v: w * (math.sqrt(max(0, 1 - ((v - .66) / .36) ** 2)) * .95 if v > .66 else lerp(.03, .95, (v / .66) ** .7))
    turn = math.radians(20) * s

    def surf(x, z):
        bulge = .10 * (1 - (x / (w + .001)) ** 2) * size
        p = V((x, -bulge, z))
        return c + V((p.x * math.cos(turn) - p.y * math.sin(turn), p.x * math.sin(turn) + p.y * math.cos(turn), p.z))

    def fn(u, v):
        return surf((u * 2 - 1) * outline(v), (v * 2 - 1) * ht)

    b.m.add(shell(fn, 10, 12, .03, "metal" if kind == "tower" else "matte", colour, bone, rim=rim))
    edge = [fn(0, j / 12) for j in range(13)] + [fn(i / 8, 1) for i in range(1, 9)] + [fn(1, j / 12) for j in range(11, -1, -1)] + [fn(1 - i / 8, 0) for i in range(1, 9)]
    b.m.add(tube([p + V((0, -.012, 0)) for p in edge], .020 * size, 6, "metal", rim, bone))
    front = lambda x, z: surf(x, z) + V((0, -.03, 0))
    b.m.add(ball(front(0, .08 * size), .072 * size, emblem, bone, "metal", 2, (1, .7, 1)))
    b.m.add(tube([front(0, -ht * .8), front(0, 0), front(0, ht * .85)], .018 * size, 6, "metal", emblem, bone))
    b.m.add(tube([front(-w * .8, .08 * size), front(0, .08 * size), front(w * .8, .08 * size)], .018 * size, 6, "metal", emblem, bone))
    if kind == "tower":
        for x in (-.7, .7):
            for z in (-.75, -.25, .3, .8):
                b.m.add(ball(front(w * x, ht * z), .022, "#b7bcc2", bone, "metal", 1))
        for z in (ht,):
            for x in (-.6, 0, .6):
                base = front(w * x, z)
                b.m.add(horn([base, base + V((0, -.02, .13))], .032, rim, bone, "metal"))


def skull(m, centre, r, bone="head", colour=BONE, glow=None, jaw=True):
    """A small sculpted skull for staff heads and trophies; r is its half height."""
    bones.skull(_Holder(m), tuple(V(centre)), r / .10, bone, "#8d8068", glow, jaw, tris=420)


class _Holder:
    def __init__(self, model):
        self.m = model


def chain(m, points, r, bone, colour=IRON):
    """Oval links strung along a path."""
    pts = [V(p) for p in points]
    flip = False
    for a, c in zip(pts, pts[1:]):
        length = (c - a).length
        n = max(1, int(length / (r * 1.5)))
        for i in range(n):
            mid = a.lerp(c, (i + .5) / n)
            link = ring_band((0, 0, 0), r * .72, r * .30, r * .40, colour, bone, "metal", 8, "Y" if flip else "X")
            m.add(link.move(mid))
            flip = not flip
