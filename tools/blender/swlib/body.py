"""Parametric adult humanoid (about 7.5 heads): joints, skeleton and flesh."""
import math

from .core import V, Part, ball, blend, box, loft, lerp, smooth, tube, srgb
from .rig import Skeleton


class Body:
    def __init__(self, model, H=1.86, shoulders=0.118, bulk=1.0, chest=1.0, belly=0.0,
                 hips=1.0, arm_len=1.0, head=1.0, leg_bulk=None, stance=1.0, female=False):
        self.female = female
        self.m = model
        self.H = H
        self.bulk, self.chest, self.belly, self.hipw = bulk, chest, belly, hips
        self.leg_bulk = leg_bulk or bulk
        self.head_scale = head
        h = H
        j = {}
        j["hips"] = V((0, 0, .530 * h))
        j["spine"] = V((0, 0, .600 * h))
        j["chest"] = V((0, 0, .690 * h))
        j["neck"] = V((0, .008 * h, .830 * h))
        j["head"] = V((0, 0, .868 * h))
        j["top"] = V((0, 0, h))
        for s, side in ((1, ".L"), (-1, ".R")):
            sh = V((s * shoulders * h, 0.004 * h, .800 * h))
            el = sh + V((s * .030, .006, -.170 * arm_len)) * h
            wr = el + V((s * .016, -.020, -.150 * arm_len)) * h
            j["shoulder" + side] = sh
            j["elbow" + side] = el
            j["wrist" + side] = wr
            j["tip" + side] = wr + V((0, -.012, -.085)) * h
            j["grip" + side] = wr + V((0, -.012, -.048)) * h
            hp = V((s * .056 * h * hips, 0, .515 * h))
            kn = V((s * .064 * h * stance, -.004 * h, .285 * h))
            an = V((s * .070 * h * stance, .008 * h, .048 * h))
            j["hip" + side] = hp
            j["knee" + side] = kn
            j["ankle" + side] = an
            j["toe" + side] = V((an.x, -.085 * h, .012 * h))
            j["heel" + side] = V((an.x, .040 * h, .0))
        self.j = j
        self.skel = self._skeleton()

    def _skeleton(self):
        j, h = self.j, self.H
        sk = Skeleton()
        sk.bone("root", (0, 0, 0), (0, 0, .12 * h))
        sk.bone("hips", j["hips"], j["spine"], "root")
        sk.bone("spine", j["spine"], j["chest"], "hips")
        sk.bone("chest", j["chest"], j["neck"], "spine")
        sk.bone("neck", j["neck"], j["head"], "chest")
        sk.bone("head", j["head"], j["top"], "neck")
        for side in (".L", ".R"):
            sk.bone("upper_arm" + side, j["shoulder" + side], j["elbow" + side], "chest")
            sk.bone("forearm" + side, j["elbow" + side], j["wrist" + side], "upper_arm" + side)
            sk.bone("hand" + side, j["wrist" + side], j["tip" + side], "forearm" + side)
            sk.bone("thigh" + side, j["hip" + side], j["knee" + side], "hips")
            sk.bone("shin" + side, j["knee" + side], j["ankle" + side], "thigh" + side)
            sk.bone("foot" + side, j["ankle" + side], j["toe" + side], "shin" + side)
            sk.feet.append(("foot" + side, j["toe" + side] * 1))
            sk.feet.append(("foot" + side, V((j["heel" + side].x, j["heel" + side].y, .012 * h))))
        sk.bone("cape1", (0, .085 * h, .795 * h), (0, .12 * h, .52 * h), "chest")
        sk.bone("cape2", (0, .12 * h, .52 * h), (0, .14 * h, .22 * h), "cape1")
        return sk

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

    # ------------------------------------------------------------- flesh
    TORSO = [(.470, .050, .040), (.505, .086, .060), (.545, .087, .060), (.600, .072, .052),
             (.650, .078, .058), (.710, .098, .070), (.755, .110, .072), (.795, .104, .064),
             (.822, .066, .050), (.848, .034, .033)]

    def torso_rings(self, grow=0.0, z0=0.0, z1=9.0):
        """(z, rx, ry) of the torso surface, clipped to [z0, z1] (fractions of H)."""
        def at(z):
            t = self.TORSO
            for a, b in zip(t, t[1:]):
                if a[0] <= z <= b[0]:
                    f = (z - a[0]) / (b[0] - a[0])
                    return lerp(a[1], b[1], f), lerp(a[2], b[2], f)
            return t[-1][1], t[-1][2]
        zs = [z for z, _, _ in self.TORSO if z0 < z < z1]
        zs = [max(z0, .47)] + zs + [min(z1, .848)]
        out = []
        for z in zs:
            rx, ry = at(z)
            wide = lerp(1.0, self.chest, smooth((z - .58) / .14)) if z > .58 else lerp(self.hipw, 1.0, smooth((z - .53) / .08))
            deep = lerp(1.0, self.chest ** .6, smooth((z - .60) / .12))
            belly = self.belly * max(0.0, 1 - abs(z - .61) / .09)
            bust = 0.0
            if self.female:
                wide *= 1 - .12 * math.exp(-((z - .622) / .045) ** 2)          # waist
                wide *= 1 + .07 * math.exp(-((z - .525) / .040) ** 2)          # hips
                bust = .012 * math.exp(-((z - .728) / .030) ** 2)
            out.append(((0, -(belly * .6 + bust * .8) * self.H, z * self.H), (rx * wide + grow + belly * .6) * self.H,
                        (ry * deep + grow + belly + bust) * self.H))
        return out

    def torso(self, colour, mat="matte", grow=0.0, z0=0.0, z1=9.0, weights=None, seg=16, cap=(True, True), square=.9):
        rings = [(c, rx, ry, None, None, square) for c, rx, ry in self.torso_rings(grow, z0, z1)]
        return self.m.add(loft(rings, seg, mat, colour, weights or self.torso_w, cap=cap))

    # (z above the head joint, half width, half depth, centre y) in fractions of H
    SKULL = [(-.011, .010, .012, -.020), (-.004, .022, .028, -.016), (.008, .033, .041, -.009), (.026, .039, .048, -.005),
             (.048, .0445, .053, -.001), (.072, .0455, .056, .002), (.098, .043, .054, .005), (.118, .034, .043, .006),
             (.130, .018, .024, .006), (.134, .002, .003, .006)]

    def head(self, skin, eyes="#140a08", glow_eyes=None, neck=True, face=True, gaunt=0.0, stubble=None, ears=True):
        m, h, k = self.m, self.H, self.head_scale
        base = self.j["head"]
        table = self.SKULL

        def profile(z):
            for a, c in zip(table, table[1:]):
                if a[0] <= z <= c[0]:
                    f = (z - a[0]) / (c[0] - a[0])
                    return [lerp(a[i], c[i], f) for i in (1, 2, 3)]
            return list(table[-1][1:])

        def g(dx, dz, sx, sz):
            return math.exp(-(dx / sx) ** 2 - (dz / sz) ** 2)

        nu, nv = 26, 22
        zs = [lerp(-.011, .134, j / nv) for j in range(nv + 1)]
        verts, cols, faces = [], [], []
        flesh_c = srgb(skin)
        dark = tuple(c * .30 for c in flesh_c)
        lip = (flesh_c[0] * .55, flesh_c[1] * .36, flesh_c[2] * .36)
        if self.female:
            lip = (flesh_c[0] * .62, flesh_c[1] * .26, flesh_c[2] * .28)
        for j, z in enumerate(zs):
            rx, ry, cy = profile(z)
            rx *= 1 - gaunt * .5 * g(0, z - .020, 1, .022)
            soft = .55 if self.female else 1.0                  # lighter brow and nose
            if self.female:
                rx *= 1 - .17 * g(0, z - .006, 1, .030)          # narrower jaw
            for i in range(nu):
                u = i / nu * 2 - 1                       # -1..1, 0 is the face
                a = math.pi * (.45 * u + .55 * u ** 3)   # denser columns at the front
                x = math.sin(a) * rx
                y = cy - math.cos(a) * ry
                front = max(0.0, math.cos(a)) ** 2
                socket = sum(g(x - q * .0185, z - .050, .0105, .0075) for q in (-1, 1))
                brow = g(x, z - .0615, .033, .006)
                nose = g(x, 0, .0058 + .004 * max(0, (.05 - z) / .02), 1) * (smooth((z - .020) / .014) * (1 - smooth((z - .046) / .022)))
                cheek = sum(g(x - q * .027, z - .036, .012, .012) for q in (-1, 1))
                hollow = sum(g(x - q * .024, z - .018, .010, .012) for q in (-1, 1))
                mouth = g(x, z - .0175, .015, .0032)
                chin = g(x, z - .001, .012, .010)
                if face:
                    y -= front * (.0035 * brow * soft * soft + .0150 * nose * (.75 if self.female else 1.0) + .0028 * cheek + .0035 * chin - .0085 * socket
                                  - .0025 * mouth - hollow * (.001 + .006 * gaunt))
                p = V((x * h * k, y * h * k, base.z + z * h * k))
                verts.append(p)
                c = flesh_c
                if face:
                    s_ = min(1.0, socket * (1.0 + gaunt * .6)) * front
                    c = tuple(lerp(c[n], dark[n], s_) for n in range(3))
                    c = tuple(lerp(c[n], lip[n], min(1, mouth * 1.3) * front) for n in range(3))
                    c = tuple(c[n] * (1 - .45 * gaunt * hollow * front) for n in range(3))
                    if stubble:
                        st = srgb(stubble)
                        amount = smooth((.030 - z) / .016) * front * .75 * (1 - mouth)
                        c = tuple(lerp(c[n], st[n], amount) for n in range(3))
                cols.append(c)
        for j in range(nv):
            for i in range(nu):
                a, b_ = j * nu + i, j * nu + (i + 1) % nu
                faces.append((a, b_, b_ + nu, a + nu))
        faces.append(tuple(range(nu))[::-1])
        faces.append(tuple(range(nv * nu, (nv + 1) * nu)))
        m.add(Part(verts, faces, "head", cols, "skin"))
        if neck:
            r = .028 * h * self.bulk ** .8
            m.add(loft([((0, .008 * h, .815 * h), r * 1.3, r * 1.2, {"chest": 1}),
                        ((0, .006 * h, .850 * h), r, r, {"neck": 1}),
                        ((0, .002 * h, .890 * h), r * .95, r * .95, {"head": 1})], 12, "skin", skin))
        if face:
            z = base.z + .0495 * h * k
            for s in (-1, 1):
                pos = (s * .0180 * h * k, -.0455 * h * k, z)
                if glow_eyes:
                    m.add(ball(pos, .0056 * h * k, "#ffffff", "head", "glow_" + glow_eyes, 1, (1.45, .7, .75)))
                else:
                    m.add(ball(pos, .0058 * h * k, "#c9bfae", "head", "skin", 1, (1.35, .7, .7)))
                    m.add(ball((pos[0], pos[1] - .0036 * h * k, pos[2]), .0032 * h * k, eyes, "head", "skin", 1, (1.0, .6, 1.0)))
                # eyebrows
                m.add(tube([V((s * .006 * h * k, -.0560 * h * k, z + .0105 * h * k)), V((s * .019 * h * k, -.0555 * h * k, z + .0145 * h * k)),
                            V((s * .032 * h * k, -.0465 * h * k, z + .0100 * h * k))], [.0025 * h, .0029 * h, .0012 * h], 5,
                           "matte", stubble or "#2a1c14", "head"))
        if ears:
            for s in (-1, 1):
                m.add(ball((s * .046 * h * k, .006 * h * k, base.z + .044 * h * k), .012 * h * k, skin, "head", "skin", 1, (.45, .8, 1.25)))

    def arm(self, side, upper, lower=None, mat="matte", lower_mat=None, grow=0.0, seg=10):
        m, h, j = self.m, self.H, self.j
        sh, el, wr = j["shoulder" + side], j["elbow" + side], j["wrist" + side]
        b = self.bulk
        ua, fa = "upper_arm" + side, "forearm" + side
        lower = lower or upper
        s = 1 if side == ".L" else -1

        def r(v):
            return (v * b + grow) * h

        inner = sh + V((-s * .030 * h, 0, .004 * h))
        m.add(loft([(inner, r(.030), r(.032), {"chest": 1}), (sh.lerp(el, .04), r(.038), r(.038), {"chest": .4, ua: .6}),
                    (sh.lerp(el, .22), r(.036), r(.035), {ua: 1}), (sh.lerp(el, .55), r(.031), r(.032), {ua: 1}),
                    (sh.lerp(el, .85), r(.025), r(.026), {ua: .85, fa: .15}),
                    (el, r(.0245), r(.0255), {ua: .5, fa: .5})], seg, mat, upper))
        m.add(loft([(el, r(.0245), r(.0255), {ua: .5, fa: .5}), (el.lerp(wr, .14), r(.027), r(.028), {ua: .15, fa: .85}),
                    (el.lerp(wr, .34), r(.029), r(.029), {fa: 1}), (el.lerp(wr, .70), r(.022), r(.022), {fa: 1}),
                    (wr, r(.017), r(.015), {fa: .6, "hand" + side: .4})], seg, lower_mat or mat, lower))

    def hand(self, side, colour, mat="matte", scale=1.0, claws=None):
        m, h, j = self.m, self.H, self.j
        wr = j["wrist" + side]
        s = 1 if side == ".L" else -1
        k = scale * h * self.bulk ** .5
        bone = "hand" + side

        def p(x, y, z):
            return wr + V((s * x, y, z)) * k

        m.add(loft([(p(0, 0, .004), .014 * k, .017 * k), (p(0, -.004, -.024), .013 * k, .025 * k),
                    (p(0, -.006, -.046), .013 * k, .027 * k)], 8, mat, colour, bone))
        if claws:
            for i in range(4):
                y = -.022 + i * .013
                m.add(tube([p(0, y, -.044), p(-.006, y - .006, -.070), p(-.018, y - .010, -.088)],
                           [.0065 * k, .0050 * k, .0036 * k], 6, mat, colour, bone))
                m.add(tube([p(-.018, y - .010, -.088), p(-.034, y - .016, -.108)], [.0036 * k, .0004 * k], 5, "bone", claws, bone))
        else:
            # curled fingers wrapping the grip
            for i in range(4):
                y = -.024 + i * .015
                m.add(tube([p(.004, y, -.040), p(.002, y, -.064), p(-.014, y, -.070), p(-.022, y, -.052)],
                           [.0075 * k, .0072 * k, .0066 * k, .0055 * k], 5, mat, colour, bone))
        m.add(tube([p(-.006, -.022, -.010), p(-.018, -.030, -.030), p(-.022, -.028, -.052)],
                   [.0085 * k, .0075 * k, .0055 * k], 6, mat, colour, bone))

    def leg(self, side, colour, mat="matte", grow=0.0, seg=10):
        m, h, j = self.m, self.H, self.j
        hp, kn, an = j["hip" + side], j["knee" + side], j["ankle" + side]
        th, sn = "thigh" + side, "shin" + side
        b = self.leg_bulk

        def r(v):
            return (v * b + grow) * h

        m.add(loft([(hp + V((0, 0, .028 * h)), r(.048), r(.052), {"hips": 1}), (hp, r(.054), r(.056), {"hips": .5, th: .5}),
                    (hp.lerp(kn, .25), r(.047), r(.049), {th: 1}), (hp.lerp(kn, .65), r(.037), r(.039), {th: 1}),
                    (hp.lerp(kn, .90), r(.031), r(.033), {th: .8, sn: .2}), (kn, r(.031), r(.033), {th: .5, sn: .5}),
                    (kn.lerp(an, .12), r(.031), r(.033), {th: .15, sn: .85}),
                    (kn.lerp(an, .32), r(.034), r(.037), {sn: 1}), (kn.lerp(an, .70), r(.025), r(.027), {sn: 1}),
                    (an, r(.022), r(.023), {sn: .6, "foot" + side: .4})], seg, mat, colour))

    def boot(self, side, colour, mat="matte", height=.55, cuff=None, grow=0.0):
        m, h, j = self.m, self.H, self.j
        kn, an = j["knee" + side], j["ankle" + side]
        sn, ft = "shin" + side, "foot" + side
        b = self.leg_bulk ** .8

        def r(v):
            return (v * b + grow) * h

        top = kn.lerp(an, 1 - height)
        m.add(loft([(top, r(.040), r(.042), {sn: 1}), (kn.lerp(an, .72), r(.030), r(.033), {sn: 1}),
                    (an, r(.029), r(.032), {sn: .5, ft: .5}), (an + V((0, 0, -.022 * h)), r(.030), r(.038), {ft: 1})],
                   12, mat, colour))
        heel = V((an.x, .044 * h, .024 * h))
        m.add(loft([(heel, r(.020), r(.022)), (V((an.x, .020 * h, .030 * h)), r(.031), r(.030)),
                    (V((an.x, -.030 * h, .027 * h)), r(.031), r(.026)), (V((an.x, -.072 * h, .020 * h)), r(.029), r(.019)),
                    (V((an.x, -.098 * h, .016 * h)), r(.012), r(.010))], 10, mat, colour, ft))
        if cuff:
            m.add(loft([(top + V((0, 0, .010 * h)), r(.046), r(.048), {sn: 1}),
                        (top + V((0, 0, -.018 * h)), r(.044), r(.046), {sn: 1})], 12, mat, cuff, cap=(False, False), double=True))

    def flesh(self, skin=None, torso="#333333", upper=None, lower=None, legs="#2c2622", boots="#2a1c12",
              gloves="#2a1c12", claws=None, boot_h=.62, arm_mat="matte", torso_mat="matte", hands=True, legs_mat="matte"):
        """Convenience: torso, both arms, hands, legs and boots."""
        self.torso(torso, torso_mat)
        for side in (".L", ".R"):
            self.arm(side, upper or torso, lower or upper or torso, arm_mat)
            if hands:
                self.hand(side, gloves, claws=claws)
            self.leg(side, legs, legs_mat)
            if boots:
                self.boot(side, boots, height=boot_h)
