"""Humanoid clip set. Every model gets Idle, Walk, Run, Attack, Cast, Hit and Death; heroes add Roll."""
import math

from .rig import Clip, add_pose, cycle

SIN = lambda p: math.sin(p * math.tau)
COS = lambda p: math.cos(p * math.tau)


def arms(r=(0, 0, 0), rf=(0, 0, 0), l=(0, 0, 0), lf=(0, 0, 0)):
    return {"upper_arm.R": r, "forearm.R": rf, "upper_arm.L": l, "forearm.L": lf}


def stance(style, hunch=0.0, crouch=0.0, spread=3.0):
    """Base pose added to every frame."""
    p = {
        "thigh.L": (-crouch, -spread, 0), "thigh.R": (-crouch, spread, 0),
        "shin.L": (crouch * 2, spread * .5, 0), "shin.R": (crouch * 2, -spread * .5, 0),
        "foot.L": (-crouch, spread * .5, 0), "foot.R": (-crouch, -spread * .5, 0),
        "spine": (hunch * .55, 0, 0), "chest": (hunch * .45, 0, 0), "neck": (-hunch * .5, 0, 0), "head": (-hunch * .35, 0, 0),
    }
    hold = {
        "sword": arms((-6, 9, 0), (-22, 0, 0), (-4, -8, 0), (-12, 0, 0)),
        "twohand": arms((-14, 16, 0), (-48, 0, -10), (-12, -12, 0), (-30, 0, 0)),
        "dual": arms((-4, 16, 0), (-28, 0, 0), (-4, -16, 0), (-28, 0, 0)),
        "bow": arms((2, 8, 0), (-14, 0, 0), (-12, -10, 0), (-24, 0, 0)),
        "staff": arms((-16, 17, 0), (-34, 0, 0), (-4, -9, 0), (-18, 0, 0)),
        "claws": arms((-18, 18, 0), (-42, 0, 0), (-18, -18, 0), (-42, 0, 0)),
        "shield": arms((-6, 12, 0), (-22, 0, 0), (-20, -12, 0), (-46, 0, 0)),
        "none": arms((0, 7, 0), (-10, 0, 0), (0, -7, 0), (-10, 0, 0)),
    }[style]
    return add_pose(p, hold, {"upper_arm.L": (-hunch * .8, 0, 0), "upper_arm.R": (-hunch * .8, 0, 0)})


def clips(style, roll=False, heavy=False, robe=False):
    swing = .45 if robe else 1.0

    def idle(p):
        # two breaths per loop over one slow shift of weight from leg to leg
        s, w = SIN(p * 2), SIN(p)
        return {"chest": (1.8 * s, 0, -1.6 * w), "spine": (.5 * s, -1.2 * w, 0), "neck": (-.7 * s, 0, 0),
                "head": (-.6 * s, .6 * w, 5 * SIN(p + .3) + 2 * SIN(p * 2 + .1)),
                "hips": (0, 2.2 * w, 1.6 * w), "thigh.L": (0, -2.2 * w, 0), "thigh.R": (0, -2.2 * w, 0),
                "shin.L": (2.5 * max(0, -w), 0, 0), "shin.R": (2.5 * max(0, w), 0, 0),
                "upper_arm.L": (1.5 * s, -2.2 * s, 0), "upper_arm.R": (1.0 * s, 1.8 * s, 0),
                "forearm.L": (-2.4 * s, 0, 0), "forearm.R": (-1.2 * s, 0, 0), "hand.L": (3 * SIN(p * 2 - .2), 0, 0),
                "cape1": (3 + 2 * s, 0, 0), "cape2": (2 + 3 * SIN(p * 2 - .15), 0, 0),
                "@hips": (.016 * w, 0, -.004 * abs(w))}

    def gait(p, leg, knee, lean, arm, elbow, cape, twist):
        s, c = SIN(p), COS(p)
        tl, tr = -leg * swing * s, leg * swing * s
        kl = 6 + knee * swing * max(0, c) ** 1.2
        kr = 6 + knee * swing * max(0, -c) ** 1.2
        right = .45 if style in ("twohand", "staff") else (.7 if style in ("sword", "bow") else 1.0)
        left = .35 if style == "shield" else (.6 if style == "bow" else 1.0)
        return {"thigh.L": (tl - lean * .5, 0, 0), "thigh.R": (tr - lean * .5, 0, 0),
                "shin.L": (kl, 0, 0), "shin.R": (kr, 0, 0),
                "foot.L": (-(tl + kl) * .6, 0, 0), "foot.R": (-(tr + kr) * .6, 0, 0),
                "hips": (lean * .4, 3.2 * s, -twist * s), "spine": (lean * .4 + 1.6 * abs(c), -2 * s, twist * s),
                "chest": (lean * .3 + 2.0 * SIN(p * 2 - .12), -1.6 * s, twist * s * 1.2),
                "neck": (-lean * .5 - 1.2 * abs(c), 0, -twist * s * .6), "head": (-lean * .3 - 1.4 * SIN(p * 2 - .25), 0, -twist * s * .5),
                "upper_arm.L": (arm * s * left, 0, 0), "upper_arm.R": (-arm * s * right, 0, 0),
                "forearm.L": (-elbow * left - 8 * s * left, 0, 0), "forearm.R": (-elbow * right + 8 * s * right, 0, 0),
                "cape1": (cape + 6 * SIN(p * 2), 0, 3 * SIN(p - .1)), "cape2": (cape * .8 + 11 * SIN(p * 2 - .2), 0, 6 * SIN(p - .22)),
                "@hips": (.022 * swing * s, 0, 0)}

    walk = lambda p: gait(p, 25, 45, 4, 20, 8, 14, 5)
    run = lambda p: gait(p, 42, 82, 16, 40, 40, 34, 8)

    out = [
        cycle("Idle", 72, idle),
        cycle("Walk", 30 if not heavy else 38, walk, samples=12),
        cycle("Run", 20 if not heavy else 28, run, samples=12),
        attack(style),
    ]

    out.append(Clip("Cast", 22, [
        (0, {}),
        (.14, {"chest": (7, 0, 3), "head": (6, 0, 0), "upper_arm.L": (-24, 8, -14), "forearm.L": (-46, 0, 0), "upper_arm.R": (-14, -4, 0),
               "thigh.L": (-7, 0, 0), "thigh.R": (-7, 0, 0), "shin.L": (14, 0, 0), "shin.R": (14, 0, 0), "cape1": (2, 0, 0)}),
        (.36, {"chest": (-12, 0, -8), "head": (-6, 0, 6), "upper_arm.L": (-112, -30, 0), "forearm.L": (-34, 0, 0),
               "upper_arm.R": (-55, 22, 0), "forearm.R": (-12, 0, 0), "cape1": (14, 0, 0), "hand.L": (-25, 0, 0)}),
        (.56, {"chest": (14, 0, 8), "spine": (6, 0, 0), "head": (6, 0, -4), "upper_arm.L": (-84, -6, 0), "forearm.L": (-6, 0, 0),
               "upper_arm.R": (-74, 8, 0), "forearm.R": (8, 0, 0), "cape1": (26, 0, 0), "cape2": (20, 0, 0),
               "thigh.L": (-16, 0, 0), "shin.L": (20, 0, 0), "foot.L": (-4, 0, 0)}, "in"),
        (.75, {"chest": (10, 0, 6), "upper_arm.L": (-78, -6, 0), "forearm.L": (-12, 0, 0), "upper_arm.R": (-62, 8, 0),
               "thigh.L": (-12, 0, 0), "shin.L": (16, 0, 0), "foot.L": (-4, 0, 0)}),
        (1, {}),
    ]))

    out.append(Clip("Hit", 11, [
        (0, {}),
        (.22, {"chest": (-19, 0, 12), "spine": (-9, 0, 4), "head": (-17, 0, 11), "upper_arm.L": (10, -28, 0),
               "upper_arm.R": (10, 26, 0), "forearm.L": (-24, 0, 0), "thigh.R": (16, 0, 0), "shin.R": (14, 0, 0),
               "thigh.L": (-6, 0, 0), "shin.L": (14, 0, 0), "cape1": (-6, 0, 0), "@hips": (0, .075, 0)}, "out"),
        (.6, {"chest": (6, 0, -3), "head": (8, 0, -3), "spine": (3, 0, 0), "cape1": (10, 0, 0), "cape2": (8, 0, 0)}),
        (1, {}),
    ]))

    down = {"root": (-88, 0, 0), "@root": (0, 0, .16), "chest": (-4, 0, 0), "head": (-10, 0, 24),
            "upper_arm.L": (-10, -62, 0), "upper_arm.R": (-22, 56, 0), "forearm.L": (-14, 0, 0), "forearm.R": (-30, 0, 0),
            "thigh.L": (-6, -7, 0), "thigh.R": (-2, 8, 0), "shin.L": (12, 0, 0), "shin.R": (4, 0, 0),
            "cape1": (-10, 0, 0), "cape2": (-6, 0, 0)}
    out.append(Clip("Death", 36, [
        (0, {}),
        (.16, {"chest": (-18, 0, 12), "head": (-22, 0, 0), "upper_arm.L": (-25, -40, 0), "upper_arm.R": (-35, 40, 0)}),
        (.42, {"root": (-14, 0, 0), "@hips": (0, .03, -.20), "chest": (14, 0, 8), "head": (20, 0, 0), "thigh.L": (-50, 0, 0),
               "thigh.R": (-30, 0, 0), "shin.L": (86, 0, 0), "shin.R": (60, 0, 0), "upper_arm.L": (-20, -30, 0),
               "upper_arm.R": (-20, 30, 0)}),
        (.66, down, "in"),
        (.76, dict(down, **{"root": (-82, 0, 0), "@root": (0, 0, .23), "thigh.L": (-22, -7, 0), "shin.L": (30, 0, 0),
                            "head": (10, 0, 20), "upper_arm.L": (-24, -50, 0)}), "out"),
        (.88, down, "in"),
        (1, down),
    ], ground=False))

    if roll:
        tuck = {"spine": (38, 0, 0), "chest": (30, 0, 0), "neck": (18, 0, 0), "head": (16, 0, 0),
                "thigh.L": (-96, -6, 0), "thigh.R": (-88, 6, 0), "shin.L": (118, 0, 0), "shin.R": (108, 0, 0),
                "upper_arm.L": (-58, -14, 0), "upper_arm.R": (-58, 14, 0), "forearm.L": (-70, 0, 0), "forearm.R": (-70, 0, 0),
                "cape1": (-18, 0, 0), "cape2": (-14, 0, 0)}

        def at(angle, z, f=1.0, y=0.0):
            pose = {k: tuple(a * f for a in v) for k, v in tuck.items()}
            pose["hips"] = (angle, 0, 0)
            pose["@hips"] = (0, y, z)
            return pose

        out.append(Clip("Roll", 16, [
            (0, at(0, 0, 0)), (.16, at(60, -.36, .85)), (.34, at(130, -.50)), (.52, at(205, -.52)),
            (.70, at(285, -.46)), (.84, at(335, -.28, .65)), (1, at(360, 0, 0)),
        ], ground=False))
    return out


def attack(style):
    """Strike lands at 60% of the 18-frame clip (0.36 s), matching the game's melee windup."""
    lunge = {"thigh.L": (-28, 0, 0), "shin.L": (30, 0, 0), "foot.L": (-2, 0, 0), "thigh.R": (16, 0, 0), "shin.R": (8, 0, 0)}

    def make(wind, hit, follow):
        # gather (a small move the wrong way), load the back leg, then drive through
        gather = {k: tuple(-.22 * x for x in v) for k, v in wind.items() if not k.startswith("@")}
        gather.update({"spine": (6, 0, 4), "thigh.L": (-8, 0, 0), "shin.L": (16, 0, 0), "thigh.R": (-8, 0, 0), "shin.R": (16, 0, 0)})
        load = {"thigh.R": (-4, 0, 0), "shin.R": (26, 0, 0), "foot.R": (-20, 0, 0), "thigh.L": (-10, 0, 0), "shin.L": (8, 0, 0),
                "@hips": (-.02, .06, 0), "cape1": (-6, 0, 0)}
        peak = {k: tuple(1.12 * x for x in v) for k, v in wind.items() if not k.startswith("@")}
        drag = {"cape1": (22, 0, -10), "cape2": (16, 0, -14), "@hips": (.02, -.10, 0)}
        settle = {k: tuple(.45 * x for x in v) for k, v in follow.items() if not k.startswith("@")}
        return Clip("Attack", 18, [
            (0, {}), (.10, gather), (.34, add_pose(wind, load), "out"), (.45, add_pose(peak, load)),
            (.60, add_pose(hit, lunge, drag), "in"),
            (.74, add_pose(follow, lunge, {"cape1": (30, 0, -6), "cape2": (30, 0, -8)}), "out"),
            (.88, add_pose(settle, {"thigh.L": (-12, 0, 0), "shin.L": (14, 0, 0)})), (1, {})])

    if style in ("sword", "shield"):
        return make(
            {"chest": (-6, 0, -30), "spine": (0, 0, -12), "head": (0, 0, 30), "upper_arm.R": (-118, 46, 0), "forearm.R": (-48, 0, 0), "upper_arm.L": (-25, -12, 0)},
            {"chest": (16, 0, 26), "spine": (8, 0, 12), "head": (-6, 0, -24), "upper_arm.R": (-58, 4, 40), "forearm.R": (6, 0, 0), "upper_arm.L": (22, -18, 0)},
            {"chest": (20, 0, 38), "spine": (10, 0, 14), "head": (-8, 0, -30), "upper_arm.R": (-22, -14, 46), "forearm.R": (-6, 0, 0), "upper_arm.L": (26, -20, 0)})
    if style == "twohand":
        return make(
            {"chest": (-22, 0, -12), "spine": (-10, 0, 0), "upper_arm.R": (-156, 6, 0), "forearm.R": (-22, 0, 8), "upper_arm.L": (-150, 6, 0), "forearm.L": (-36, 0, 0)},
            {"chest": (30, 0, 8), "spine": (18, 0, 0), "head": (-20, 0, 0), "upper_arm.R": (-46, -12, 6), "forearm.R": (26, 0, 0), "upper_arm.L": (-50, 12, -6), "forearm.L": (2, 0, 0), "@hips": (0, -.08, 0)},
            {"chest": (36, 0, 12), "spine": (20, 0, 0), "head": (-22, 0, 0), "upper_arm.R": (-28, -14, 6), "forearm.R": (26, 0, 0), "upper_arm.L": (-34, 14, -6), "@hips": (0, -.08, 0)})
    if style in ("dual", "claws"):
        return make(
            {"chest": (-10, 0, -24), "head": (0, 0, 20), "upper_arm.R": (-120, 52, 0), "forearm.R": (-40, 0, 0), "upper_arm.L": (-40, -46, 0), "forearm.L": (-50, 0, 0)},
            {"chest": (18, 0, 20), "spine": (10, 0, 6), "head": (-10, 0, -16), "upper_arm.R": (-56, 0, 36), "forearm.R": (8, 0, 0), "upper_arm.L": (-92, -34, 0), "forearm.L": (-10, 0, 0)},
            {"chest": (16, 0, -20), "spine": (8, 0, -6), "head": (-8, 0, 16), "upper_arm.R": (-20, -10, 40), "upper_arm.L": (-62, 8, -38), "forearm.L": (4, 0, 0)})
    if style == "bow":
        aim = {"chest": (-4, 0, -34), "head": (0, 0, 30), "upper_arm.L": (-90, 4, 28), "forearm.L": (20, 0, 0), "hand.L": (0, 0, 0)}
        draw = dict(aim, **{"upper_arm.R": (-86, 62, 0), "forearm.R": (-128, 0, 34)})
        release = dict(aim, **{"upper_arm.R": (-70, 68, -30), "forearm.R": (-84, 0, 20), "chest": (-10, 0, -30)})
        return Clip("Attack", 18, [(0, {}), (.10, {"chest": (6, 0, 6), "upper_arm.L": (-20, 0, 0), "shin.L": (8, 0, 0)}),
                                   (.28, dict(aim, **{"upper_arm.R": (-80, -6, 30), "forearm.R": (-30, 0, 0)}), "out"), (.55, draw, "out"),
                                   (.64, dict(release, **{"@hips": (0, .03, 0), "cape1": (8, 0, 0)}), "out"), (.80, release), (1, {})])
    if style == "staff":
        return make(
            {"chest": (-10, 0, -24), "head": (0, 0, 20), "upper_arm.R": (-60, 30, 0), "forearm.R": (-30, 0, 0), "upper_arm.L": (-40, -30, 0)},
            {"chest": (18, 0, 16), "spine": (8, 0, 8), "head": (-10, 0, -12), "upper_arm.R": (-72, 0, 20), "forearm.R": (26, 0, 0), "hand.R": (30, 0, 0), "upper_arm.L": (14, -24, 0)},
            {"chest": (20, 0, 20), "spine": (10, 0, 8), "upper_arm.R": (-52, -6, 24), "forearm.R": (30, 0, 0), "hand.R": (34, 0, 0), "upper_arm.L": (18, -26, 0)})
    return make({"chest": (-8, 0, -26), "upper_arm.R": (-60, 30, 0), "forearm.R": (-90, 0, 0)},
                {"chest": (16, 0, 22), "upper_arm.R": (-94, 0, 16), "forearm.R": (-6, 0, 0)},
                {"chest": (16, 0, 24), "upper_arm.R": (-84, 0, 18)})
