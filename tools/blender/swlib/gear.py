"""Armour, cloth and weapons fitted to a Body."""
import math
import random

from .core import (V, TAU, Part, ball, bezier, blade, blend, box, extrude, horn, lerp, loft,
                   ring_band, shell, smooth, surface, tube, srgb)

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


def breastplate(b, colour=STEEL, trim=BRONZE, grow=.010, z0=.62, z1=.815, ridge=True, mat="metal"):
    b.torso(colour, mat, grow=grow, z0=z0, z1=z1, cap=(False, True))
    for z, rx, ry in b.torso_rings(grow + .004, z0, z0 + .001)[:1]:
        b.m.add(loft([((0, z[1], z[2] - .008 * b.H), rx, ry), ((0, z[1], z[2] + .012 * b.H), rx, ry)],
                     16, mat, trim, b.torso_w, cap=(False, False), double=True))
    if ridge:
        rings = b.torso_rings(grow, z0 + .03, .79)
        pts = [V((0, c[1] - ry - .002 * b.H, c[2])) for c, rx, ry in rings]
        b.m.add(tube(pts, .007 * b.H, 5, mat, trim, "chest"))


def folds(b, colour, z, grow=.010, n=3, height=.020):
    """Wrapped cloth / leather strips around the waist."""
    h = b.H
    for i in range(n):
        (c, rx, ry) = b.torso_rings(grow + .002 * (i % 2), z + i * height, z + i * height + .001)[0]
        tilt = (i % 2 * 2 - 1) * .006 * h
        rings = [((0, c[1], c[2] - height * h * .62), rx * .99, ry * .99), ((tilt, c[1], c[2]), rx * 1.035, ry * 1.035),
                 ((0, c[1], c[2] + height * h * .62), rx * .99, ry * .99)]
        b.m.add(loft(rings, 18, "cloth", colour, b.torso_w, cap=(False, False), jitter=.0016 * h, rng=b.m.rng, double=True))


def scarf(b, colour):
    """A heavy wound scarf with one end over the chest."""
    h, rng = b.H, b.m.rng
    slim = .9 if b.female else 1.0
    for i, z in enumerate((.826, .846)):
        b.m.add(loft([((0, .006 * h, (z - .014) * h), (.062 - i * .010) * h * slim, (.058 - i * .010) * h * slim),
                      ((0, .002 * h, (z + .002) * h), (.070 - i * .010) * h * slim, (.068 - i * .010) * h * slim),
                      ((0, .006 * h, (z + .016) * h), (.050 - i * .008) * h * slim, (.052 - i * .008) * h * slim)], 16, "cloth", colour, "chest",
                     cap=(False, False), double=True, jitter=.004 * h, rng=rng))
    b.m.add(tube([V((.03 * h, -.050 * h, .815 * h)), V((.050 * h, -.084 * h, .745 * h)), V((.056 * h, -.086 * h, .665 * h))],
                 [.022 * h, .019 * h, .008 * h], 8, "cloth", colour, "chest", flat=.28))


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


def gorget(b, colour=STEEL, size=1.0):
    h = b.H
    b.m.add(loft([((0, .004 * h, .806 * h), .074 * h * size * b.chest ** .5, .060 * h * size),
                  ((0, .004 * h, .835 * h), .047 * h * size, .046 * h * size),
                  ((0, .004 * h, .862 * h), .040 * h * size, .040 * h * size)],
                 14, "metal", colour, "chest", cap=(False, False), double=True))


def bracer(b, side, colour=STEEL, rim=BRONZE, size=1.0, mat="metal"):
    el, wr = b.j["elbow" + side], b.j["wrist" + side]
    h, k = b.H, b.bulk * size
    fa = "forearm" + side
    b.m.add(loft([(el.lerp(wr, .20), .036 * h * k, .036 * h * k, None, rim), (el.lerp(wr, .28), .0345 * h * k, .0345 * h * k),
                  (el.lerp(wr, .80), .027 * h * k, .027 * h * k), (el.lerp(wr, .96), .030 * h * k, .030 * h * k, None, rim)],
                 12, mat, colour, fa, cap=(False, False), double=True))


def greave(b, side, colour=STEEL, rim=BRONZE, knee=True, mat="metal", size=1.0):
    kn, an = b.j["knee" + side], b.j["ankle" + side]
    h, k = b.H, b.leg_bulk ** .8 * size
    sn = "shin" + side
    b.m.add(loft([(kn.lerp(an, .06), .040 * h * k, .043 * h * k, None, rim), (kn.lerp(an, .30), .042 * h * k, .046 * h * k),
                  (kn.lerp(an, .70), .033 * h * k, .037 * h * k), (kn.lerp(an, .93), .034 * h * k, .037 * h * k, None, rim)],
                 12, mat, colour, sn, cap=(False, False), double=True))
    if knee:
        c = kn + V((0, -.031 * h * k, .004 * h))
        b.m.add(extrude([(0, .036 * h), (.028 * h, .008 * h), (.016 * h, -.030 * h), (-.016 * h, -.030 * h), (-.028 * h, .008 * h)],
                        c, (1, 0, 0), (0, 0, 1), .022 * h, colour, {sn: .5, "thigh" + side: .5}, mat, .34, edge=rim))
        b.m.add(horn([c + V((0, -.012 * h, 0)), c + V((0, -.038 * h, .012 * h))], .010 * h, rim, sn, mat))


def cuisse(b, side, colour=STEEL, mat="metal"):
    hp, kn = b.j["hip" + side], b.j["knee" + side]
    h, k = b.H, b.leg_bulk
    th = "thigh" + side
    b.m.add(loft([(hp.lerp(kn, .18), .056 * h * k, .058 * h * k), (hp.lerp(kn, .55), .047 * h * k, .050 * h * k),
                  (hp.lerp(kn, .90), .037 * h * k, .041 * h * k)], 12, mat, colour, th, arc=(-135, 135), double=True))


def belt(b, colour=LEATHER_D, buckle=BRONZE, z=.575, pouches=2, grow=.012):
    h = b.H
    (c, rx, ry) = b.torso_rings(grow, z, z + .001)[0]
    b.m.add(loft([((0, c[1], (z - .018) * h), rx * 1.02, ry * 1.02), ((0, c[1], (z + .018) * h), rx, ry)],
                 16, "matte", colour, b.torso_w, cap=(False, False), double=True))
    b.m.add(box((0, c[1] - ry - .004 * h, z * h), (.042 * h, .012 * h, .040 * h), buckle, "hips", "metal", bevel=.005 * h))
    rng = b.m.rng
    for i in range(pouches):
        a = math.radians((65 + 45 * i) * (-1 if i % 2 else 1))
        pos = (math.sin(a) * rx * 1.08, -math.cos(a) * ry * 1.08 + c[1], (z - .038) * h)
        b.m.add(box(pos, (.040 * h, .034 * h, .052 * h), LEATHER, "hips", bevel=.008 * h, jitter=.001, rng=rng))


def studs(b, z, n, colour=BRONZE, grow=.016, size=.006, arc=(-100, 100)):
    (c, rx, ry) = b.torso_rings(grow, z, z + .001)[0]
    for i in range(n):
        a = math.radians(lerp(arc[0], arc[1], i / max(1, n - 1)))
        b.m.add(ball((math.sin(a) * rx, -math.cos(a) * ry + c[1], c[2]), size * b.H, colour, b.torso_w(V(c)), "metal", 1))


def strap(b, colour=LEATHER, flip=1, width=.018, grow=.014):
    """Diagonal baldric across the chest and back."""
    h = b.H
    for front in (1, -1):
        pts = []
        for i in range(7):
            t = i / 6
            z = lerp(.585, .805, t)
            (c, rx, ry) = b.torso_rings(grow, z, z + .001)[0]
            x = lerp(-.8, .7, t) * rx * flip
            y = -front * ry * math.sqrt(max(0, 1 - (x / rx) ** 2)) * 1.01 + c[1]
            pts.append(V((x, y - front * .002 * h, z * h)))
        b.m.add(tube(pts, width * h * .6, 6, "matte", colour, b.torso_w, flat=.45))


# ------------------------------------------------------------------- cloth

def cape(b, colour, length=.62, width=1.0, ragged=0.0, top=.805, lining=None, seg=10, flare=1.35):
    h = b.H
    rng = random.Random(11)
    cut = [rng.uniform(0, 1) for _ in range(seg + 1)]

    def fn(u, v):
        x = (u - .5) * 2
        half = .105 * h * b.chest * width * lerp(1.0, flare, v)
        fold = math.sin(u * math.pi * 5) * .012 * h * v
        bottom_cut = ragged * h * cut[round(u * seg)] * (v ** 4)
        z = top * h - v * length * h + bottom_cut
        y = (.068 * b.chest ** .6 + .085 * v ** .8) * h + fold - (x * x) * .040 * h * (1 - v * .5)
        return V((x * half, y, z + (1 - abs(x)) * .012 * h * (1 - v)))

    def weights(p):
        z = p.z / h
        if z > .74:
            return blend({"cape1": 1}, {"chest": 1}, smooth((z - .74) / .06))
        if z > .55:
            return {"cape1": 1}
        if z > .40:
            return blend({"cape2": 1}, {"cape1": 1}, smooth((z - .40) / .15))
        return {"cape2": 1}

    part = surface(fn, seg, 9, "cloth", colour, weights)
    if lining:
        inner = surface(lambda u, v: fn(u, v) + V((0, -.006 * h, 0)), seg, 9, "cloth", lining, weights)
        b.m.add(inner)
    return b.m.add(part)


def skirt(b, colour, z0=.585, z1=.27, flare=1.55, gap=0.0, ragged=0.0, grow=.016, seg=18, mat="cloth", back_only=False):
    """Robe skirt / coat tails from the waist. gap opens the front (degrees)."""
    h = b.H
    (c, rx, ry) = b.torso_rings(grow, z0, z0 + .001)[0]
    rng = random.Random(23)
    cut = [rng.uniform(0, 1) for _ in range(seg + 1)]
    a0, a1 = math.radians(gap / 2), TAU - math.radians(gap / 2)
    if back_only:
        a0, a1 = math.radians(75), math.radians(285)

    def fn(u, v):
        a = lerp(a0, a1, u)
        k = lerp(1.0, flare, v ** .85)
        fold = 1 + math.sin(u * math.pi * 14) * .06 * v
        z = lerp(z0, z1, v) * h + ragged * h * cut[round(u * seg)] * v ** 3
        return V((math.sin(a) * rx * k * fold, -math.cos(a) * ry * k * fold * 1.04 + c[1], z))

    return b.m.add(surface(fn, seg, 8, mat, colour, b.lower_w))


def tabard(b, colour, trim=None, z0=.595, z1=.30, width=.075, back=True, grow=.020, emblem=None):
    h = b.H
    for front in ((1, -1) if back else (1,)):
        (c, rx, ry) = b.torso_rings(grow, z0, z0 + .001)[0]

        def fn(u, v, front=front, ry=ry, c=c):
            x = (u - .5) * width * h * lerp(1.0, 1.25, v)
            y = -front * (ry + .004 * h + .040 * h * v) + c[1]
            point = (abs(u - .5) * -2 + 1) * .045 * h * v ** 6
            return V((x, y, lerp(z0, z1, v) * h - point))

        b.m.add(surface(fn, 6, 8, "cloth", colour, b.lower_w))
        if trim:
            for edge in (0.0, 1.0):
                pts = [fn(edge, j / 8) + V((0, -front * .003 * h, 0)) for j in range(9)]
                b.m.add(tube(pts, .005 * h, 5, "metal", trim, b.lower_w))
    if emblem:
        (c, rx, ry) = b.torso_rings(grow, .70, .701)[0]
        sigil(b, V((0, -ry - .012 * h + c[1], .725 * h)), .045 * h, emblem, "chest")


def sigil(b, centre, r, colour, bone, mat="metal"):
    """A small woven-sigil badge: diamond with a vertical bar."""
    b.m.add(extrude([(0, r), (r * .62, 0), (0, -r), (-r * .62, 0)], centre, (1, 0, 0), (0, 0, 1), r * .2, colour, bone, mat, .25))
    b.m.add(box(centre + V((0, -r * .15, 0)), (r * .16, r * .16, r * 2.5), colour, bone, mat, bevel=r * .04))


def mantle(b, colour, size=1.0, fur=True, rng=None):
    """Shoulder mantle / capelet (fur when jittered)."""
    h = b.H
    k = b.chest ** .7 * size
    j = .010 * h if fur else 0
    rings = [((0, .010 * h, .745 * h), .150 * h * k, .092 * h * size), ((0, .010 * h, .790 * h), .158 * h * k, .098 * h * size),
             ((0, .012 * h, .825 * h), .105 * h * k, .080 * h * size), ((0, .010 * h, .852 * h), .045 * h, .045 * h)]

    def weights(p):
        if abs(p.x) > .11 * h:
            return {"chest": .6, ("upper_arm.L" if p.x > 0 else "upper_arm.R"): .4}
        return {"chest": 1}

    b.m.add(loft(rings, 22 if fur else 16, "matte", colour, weights, cap=(False, False), jitter=j, rng=rng or b.m.rng, double=True))
    if fur:
        for i in range(34):
            a = TAU * i / 34
            base = V((math.sin(a) * .148 * h * k, -math.cos(a) * .092 * h * size + .010 * h, .765 * h))
            tip = base + V((math.sin(a) * .022 * h, -math.cos(a) * .022 * h, -.040 * h - .012 * h * (i % 3)))
            b.m.add(tube([base, tip], [.013 * h, .001 * h], 5, "matte", colour, weights))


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


def hair(b, colour, length=0.0, wild=0.0, ponytail=False, locks=44, top=True):
    """Layered locks flowing from the crown; length drops the back below the jaw."""
    locks = int(locks * .8)
    h, k, m = b.H, b.head_scale, b.m
    z0 = b.j["head"].z
    rng = m.rng
    col = srgb(colour)

    def skull_point(a, z, grow=1.07):
        rx, ry = .0465 * grow, .057 * grow
        f = max(.001, 1 - max(0.0, (z - .070) / .0702) ** 3) ** .45
        return V((math.sin(a) * rx * f * h * k, (-math.cos(a) * ry * f + .004) * h * k, z0 + z * h * k))

    # scalp cap with a hairline
    def fn(u, v):
        a = u * TAU
        front = max(0.0, math.cos(a))
        low = lerp(.022, .112, front ** 1.5)
        return skull_point(a, lerp(low, .1402, v), 1.08)

    m.add(surface(fn, 24, 7, "cloth", tuple(c * .75 for c in col), "head", closed_u=True))
    for i in range(locks):
        a = lerp(.55, TAU - .55, (i + rng.uniform(0, .8)) / locks)
        back = max(0.0, -math.cos(a))
        start = skull_point(a + rng.uniform(-.2, .2), rng.uniform(.108, .122), 1.08)
        mid = skull_point(a, rng.uniform(.070, .095), 1.14 + wild * .25)
        drop = .020 + length * (.45 + .55 * back)
        end = skull_point(a, .040, 1.12 + wild * .4)
        end = end + V((math.sin(a) * wild * rng.uniform(0, .03) * h, rng.uniform(0, .02) * h * back, (.015 - drop) * h))
        if end.z < .83 * h:
            end.y += .030 * h * back
        shade = rng.uniform(.75, 1.3)
        c = tuple(min(1.0, v * shade) for v in col)
        pts = bezier(start, mid, mid.lerp(end, .6) + V((math.sin(a), -math.cos(a), 0)) * .012 * h, end, 4)
        m.add(tube(pts, [v * h * k for v in (.0085, .0125, .0110, .0075, .0006)], 4, "matte", c, "head", flat=.45))
    if top:
        # locks swept from the parting over the crown
        for i in range(18):
            a = TAU * (i + rng.uniform(0, .5)) / 18
            front = max(0.0, math.cos(a))
            shade = rng.uniform(.8, 1.25)
            c = tuple(min(1.0, v * shade) for v in col)
            pts = bezier(V((0, .010 * h * k, z0 + .139 * h * k)), skull_point(a, .136, 1.02), skull_point(a, .122, 1.14),
                         skull_point(a, lerp(.074, .108, front), 1.14), 4)
            m.add(tube(pts, [v * h * k for v in (.004, .013, .014, .011, .001)], 4, "matte", c, "head", flat=.3))
    if ponytail:
        pts = bezier((0, .052 * h, z0 + .110 * h), (0, .120 * h, z0 + .130 * h), (0, .120 * h, z0 + .02 * h), (0, .095 * h, z0 - .11 * h), 7)
        m.add(tube(pts, [v * h for v in (.018, .023, .022, .019, .016, .012, .008, .002)], 8, "matte", colour, "head"))


def beard(b, colour, length=.09):
    h, k, rng = b.H, b.head_scale, b.m.rng
    z = b.j["head"].z
    col = srgb(colour)
    b.m.add(loft([((0, -.040 * h * k, z + .016 * h * k), .030 * h * k, .014 * h),
                  ((0, -.046 * h * k, z - .006 * h), .028 * h * k, .018 * h),
                  ((0, -.052 * h * k, z - length * h * .55), .018 * h * k, .012 * h),
                  ((0, -.054 * h * k, z - length * h * .9), .003 * h, .003 * h)], 12, "matte", colour, "head", jitter=.002 * h, rng=rng))
    for i in range(18):
        t = (i / 17) * 2 - 1
        start = V((t * .034 * h * k, -(.052 - .016 * t * t) * h * k, z + (.008 + .022 * t * t) * h * k))
        end = V((t * .022 * h * k, -.058 * h * k + rng.uniform(-.006, .006) * h, z - length * h * (1 - .7 * t * t) * rng.uniform(.7, 1.1)))
        shade = rng.uniform(.75, 1.3)
        b.m.add(tube([start, start.lerp(end, .45) + V((0, -.012 * h, 0)), end], [.0065 * h, .0075 * h, .0006 * h], 5, "matte",
                     tuple(min(1.0, v * shade) for v in col), "head", flat=.6))
    for s in (-1, 1):
        b.m.add(tube(bezier((s * .003 * h, -.060 * h * k, z + .024 * h * k), (s * .018 * h, -.062 * h * k, z + .022 * h * k),
                            (s * .026 * h, -.052 * h * k, z + .006 * h * k), (s * .028 * h, -.048 * h * k, z - .022 * h * k), 5),
                     [v * h for v in (.0040, .0052, .0046, .0036, .0024, .0006)], 6, "matte", colour, "head"))


def mask(b, colour, z_off=.022, mat="matte"):
    h, k = b.H, b.head_scale
    z = b.j["head"].z
    b.m.add(loft([((0, -.004 * h, z - .002 * h), .034 * h * k, .046 * h * k), ((0, -.003 * h, z + z_off * h * k), .045 * h * k, .057 * h * k),
                  ((0, -.001 * h, z + (z_off + .020) * h * k), .047 * h * k, .059 * h * k)], 14, mat, colour, "head",
                 arc=(-110, 110), double=True))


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
    c = V(centre)
    m.add(loft([(c + V((0, .004, -r * .35)), r * .60, r * .70), (c + V((0, .006, .0)), r * .85, r * .98),
                (c + V((0, .012, r * .45)), r * .88, r * 1.02), (c + V((0, .012, r * .82)), r * .62, r * .74),
                (c + V((0, .010, r * .98)), r * .20, r * .25)], 12, "bone", colour, bone))
    for s in (-1, 1):
        eye = c + V((s * r * .36, -r * .86, r * .02))
        m.add(ball(eye, r * .25, "#0a0706", bone, "matte", 1, (1.0, .55, .85)))
        if glow:
            m.add(ball(eye + V((0, -r * .10, 0)), r * .13, "#ffffff", bone, "glow_" + glow, 1))
    m.add(box(c + V((0, -r * .92, -r * .30)), (r * .18, r * .14, r * .30), "#140e0a", bone, "matte", bevel=r * .04))
    m.add(box(c + V((0, -r * .58, -r * .52)), (r * .95, r * .50, r * .28), colour, bone, "bone", bevel=r * .08))
    if jaw:
        m.add(box(c + V((0, -r * .52, -r * .84)), (r * .82, r * .52, r * .24), colour, bone, "bone", bevel=r * .08, taper=1.15))
    for i in range(5):
        x = (i - 2) * r * .17
        m.add(box(c + V((x, -r * .80, -r * .68)), (r * .10, r * .08, r * .16), "#d8ceb2", bone, "bone", bevel=0))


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
