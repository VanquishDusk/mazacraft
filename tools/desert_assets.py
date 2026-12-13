"""V10 desert content: the Scorpion, the Fennec Fox, their items and particles,
the Desert Shrine structure, and the world-generation markers for the Oasis
and the Shrine. Called from build.py.

Models face -Z. 16 model units = 1 block.
"""
import json
import math
import random

from mobkit import Atlas, Model, frames, icon, mix, noise, shade

# ====================================================================== scorpion
# A desert scorpion, not a spider: a low flat body in plates, eight thin
# two-part legs, two big pincers on jointed arms, and a five-segment tail
# curled over its back ending in an amber venom bulb and a black stinger.
SAND = (214, 172, 98)
SAND_D = (164, 120, 60)
SAND_L = (236, 208, 146)
RUST = (186, 118, 56)
RUST_D = (132, 80, 38)
DARK = (52, 34, 22)
AMBER = (222, 146, 46)
AMBER_L = (255, 206, 120)


def _sc_shell(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            k = 0.93 + 0.12 * rng.random()
            if face == "up":
                c = SAND_D if j == 0 else (shade(SAND, 1.06) if i == w // 2 else SAND)
                if i == 0 or i == w - 1:
                    c = mix(c, SAND_D, 0.5)
            elif face == "down":
                c = shade(SAND_L, 0.92)
            else:
                c = SAND_D if j == h - 1 else mix(SAND, SAND_D, 0.35)
            row.append(shade(c, k))
        rows.append(row)
    return rows


def _sc_head(face, w, h, rng):
    rows = _sc_shell(face, w, h, rng)
    if face == "up":
        # Two median eyes on a little dark mound near the front, and three
        # tiny lateral eyes at each front corner.
        m = w // 2
        for i in (m - 1, m):
            rows[1][i] = (18, 14, 12)
        rows[2][m - 1] = rows[2][m] = shade(SAND_D, 0.8)
        for i in (0, w - 1):
            rows[0][i] = (30, 22, 16)
        rows[0][1] = rows[0][w - 2] = (30, 22, 16)
    if face == "north":
        for i in range(w):
            rows[h - 1][i] = shade(SAND_D, 0.8)
    return rows


def _sc_leg(face, w, h, rng):
    rows = [[shade(mix(SAND_L, SAND, 0.45), 0.9 + 0.12 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face in ("east", "west", "north", "south") and h > 1:
        for i in range(w):
            rows[0][i] = shade(SAND, 0.9)
    return rows


def _sc_arm(face, w, h, rng):
    return [[shade(mix(RUST, SAND, 0.3), 0.92 + 0.12 * rng.random()) for _ in range(w)] for _ in range(h)]


def _sc_claw(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            c = RUST
            if face == "up":
                c = mix(RUST, SAND_L, 0.35 if (i + j) % 3 else 0.5)
            elif face == "down":
                c = shade(RUST, 0.8)
            elif face == "north":
                c = RUST_D
            row.append(shade(c, 0.92 + 0.12 * rng.random()))
        rows.append(row)
    return rows


def _sc_finger(face, w, h, rng):
    c = DARK if face == "north" else mix(RUST_D, DARK, 0.4)
    return [[shade(c, 0.9 + 0.15 * rng.random()) for _ in range(w)] for _ in range(h)]


def _sc_tail(face, w, h, rng):
    rows = _sc_shell("up" if face in ("up", "east", "west") else face, w, h, rng)
    if face in ("east", "west", "up", "down"):
        for j in range(h):
            # Dark joints at both ends of each segment.
            if face in ("east", "west"):
                rows[j][0] = rows[j][w - 1] = SAND_D
        if face in ("up", "down"):
            for i in range(w):
                rows[0][i] = rows[h - 1][i] = SAND_D
    return rows


def _sc_telson(face, w, h, rng):
    rows = [[shade(AMBER, 0.9 + 0.15 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face in ("up", "east", "west"):
        rows[0][min(1, w - 1)] = AMBER_L
    return rows


def _sc_sting(face, w, h, rng):
    return [[shade(DARK, 0.7 + 0.2 * rng.random()) for _ in range(w)] for _ in range(h)]


SCORPION_PAINT = {
    "shell": _sc_shell, "head": _sc_head, "leg": _sc_leg, "arm": _sc_arm, "claw": _sc_claw,
    "finger": _sc_finger, "tail": _sc_tail, "telson": _sc_telson, "sting": _sc_sting,
    "dark": noise(DARK, 0.2),
}

TAIL = [  # (bone, z start, half width, height, length, curl)
    ("tail1", 8.0, 1.75, 2.75, 3.0, 30),
    ("tail2", 11.0, 1.5, 2.5, 3.0, 32),
    ("tail3", 14.0, 1.5, 2.5, 3.0, 38),
    ("tail4", 17.0, 1.25, 2.25, 3.0, 42),
    ("tail5", 20.0, 1.25, 2.25, 3.2, 40),
]
LEG_Z = [-6.5, -3.8, -1.1, 1.6]
LEG_YAW = [-42, -16, 14, 38]  # front legs reach forward, back legs back
LEG_RAISE = 30
LEG_SPLAY = 14
FEMUR = 4.0
TIBIA = 7.0


def scorpion_model():
    atlas = Atlas(64, 64, SCORPION_PAINT, seed=11)
    m = Model(atlas)
    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, 4.5, 0], [
        ([-3.5, 3, -8], [7, 2.8, 7], "head"),
        ([-1.5, 3.2, -9], [3, 1.4, 1], "dark"),
        ([-4.25, 3, -1], [8.5, 3, 3], "shell"),
        ([-4.25, 3, 2], [8.5, 3, 3], "shell"),
        ([-3.75, 3.1, 5], [7.5, 2.8, 3], "shell"),
    ])
    parent = "body"
    for name, z, hw, hh, ln, curl in TAIL:
        m.bone(name, parent, [0, 5, z], [([-hw, 5 - hh / 2 - 0.25, z], [2 * hw, hh, ln], "tail")], rotation=[curl, 0, 0])
        parent = name
    m.bone("telson", "tail5", [0, 5, 23.2], [([-1.5, 3.6, 23.2], [3, 3, 3], "telson")], rotation=[30, 0, 0])
    m.bone("sting", "telson", [0, 5, 26.2], [
        ([-0.5, 4.4, 26.2], [1, 1.2, 1.6], "sting"),
        ([-0.35, 4.55, 27.8], [0.7, 0.8, 1.4], "sting"),
    ], rotation=[38, 0, 0])
    for side, s in (("r", -1), ("l", 1)):
        x0 = 3.0 * s
        x1 = 6.5 * s
        m.bone(f"arm_{side}", "body", [x0, 4.2, -7], [([min(x0, x1), 3.5, -8], [3.5, 1.5, 1.5], "arm")],
               rotation=[0, -22 * s, 0])
        m.bone(f"forearm_{side}", f"arm_{side}", [6 * s, 4.2, -7.5],
               [([6 * s - 0.75, 3.5, -11.5], [1.5, 1.5, 4], "arm")], rotation=[0, 18 * s, 0])
        m.bone(f"claw_{side}", f"forearm_{side}", [6 * s, 4.2, -11.5], [
            ([6 * s - 1.75, 3, -15], [3.5, 2.6, 3.5], "claw"),
            ([6 * s + 0.75 if s > 0 else 6 * s - 1.75, 3.3, -18.5], [1, 1.3, 3.5], "finger"),
        ], rotation=[0, 6 * s, 0])
        inner = 6 * s - 1.75 if s > 0 else 6 * s + 0.75
        m.bone(f"finger_{side}", f"claw_{side}", [inner + 0.5, 4, -15],
               [([inner, 3.3, -18.5], [1, 1.3, 3.5], "finger")], rotation=[0, -14 * s, 0])
        for i, z in enumerate(LEG_Z):
            px = 3.5 * s
            kx = px + FEMUR * s
            m.bone(f"leg_{side}{i}", "body", [px, 4, z],
                   [([min(px, kx), 3.5, z - 0.5], [FEMUR, 1, 1], "leg")],
                   rotation=[0, LEG_YAW[i] * s, LEG_RAISE * s])
            m.bone(f"shin_{side}{i}", f"leg_{side}{i}", [kx, 4, z],
                   [([kx - 0.5, 4 - TIBIA, z - 0.5], [1, TIBIA, 1], "leg")],
                   rotation=[0, 0, LEG_SPLAY * s])
    geo = m.geometry("geometry.mazacraft.scorpion", visible=(3, 2, 0.5))
    atlas.pack()
    return geo, atlas


def scorpion_night(atlas):
    """Scorpions fluoresce blue-green at night (alpha 0 glows with entity_emissive_alpha)."""
    px = [list(r) for r in atlas.px]
    for mat, face, x, y, w, h in atlas.rects:
        for j in range(h):
            for i in range(w):
                r, g, b, _ = px[y + j][x + i]
                lum = (r + g + b) / 765
                if mat in ("telson", "sting"):
                    px[y + j][x + i] = mix((60, 230, 200), (210, 255, 240), lum) + (0,)
                elif lum < 0.12:  # eyes stay dark
                    px[y + j][x + i] = (r, g, b, 255)
                else:
                    c = mix((24, 70, 64), (120, 255, 220), min(1, lum * 1.25))
                    px[y + j][x + i] = c + (70,)
    return px


# Scorpion animations. Rotations add to the rest pose in the model.
# Leg i on side s (r = -1, l = +1): y = -a * s swings it forward, z = +a * s lifts it.
SC_SIDES = (("r", -1), ("l", 1))
SC_TAIL = [t[0] for t in TAIL]
WALK = "q.modified_distance_moved * 62"
SINK = 6.8
WALK_AMP = "math.min(q.modified_move_speed * 3.5, 1)"


def _legs_walk():
    bones = {}
    for side, s in SC_SIDES:
        for i in range(4):
            # Alternating gait: l0 r1 l2 r3 move together, then the others.
            ph = 0 if (i + (0 if s > 0 else 1)) % 2 == 0 else 180
            ph += i * 25
            bones[f"leg_{side}{i}"] = {"rotation": [
                0,
                f"math.sin({WALK} + {ph}) * 16 * {WALK_AMP} * {-s}",
                f"math.max(0, math.cos({WALK} + {ph})) * 12 * {WALK_AMP} * {s}",
            ]}
    return bones


def scorpion_animations():
    A = {}
    move = _legs_walk()
    move["tail1"] = {"rotation": ["math.sin(q.life_time * 70) * 3", "math.sin(q.life_time * 45) * 4", 0]}
    move["telson"] = {"rotation": ["math.sin(q.life_time * 70 + 60) * 5", 0, 0]}
    for side, s in SC_SIDES:
        move[f"finger_{side}"] = {"rotation": [0, f"math.max(0, math.sin(q.life_time * 110 + {40 if s > 0 else 0})) * 12 * {s}", 0]}
        move[f"arm_{side}"] = {"rotation": [0, f"math.sin(q.life_time * 50 + {s * 30}) * 4", 0]}
    move["body"] = {"rotation": [0, f"math.sin({WALK} * 2) * 2 * {WALK_AMP}", 0]}
    A["move"] = {"loop": True, "bones": move}

    # Wind-up for the sting: tail drawn back and high, pincers spread, the bulb trembling.
    windup = {"tail1": [-16, 0, 0], "tail2": [-6, 0, 0], "tail3": [4, 0, 0], "tail4": [6, 0, 0], "body": [-5, 0, 0]}
    wb = {b: {"rotation": r} for b, r in windup.items()}
    wb["telson"] = {"rotation": ["10 + math.sin(q.anim_time * 2400) * 5", 0, 0]}
    for side, s in SC_SIDES:
        wb[f"arm_{side}"] = {"rotation": [0, 18 * s, 0]}
        wb[f"finger_{side}"] = {"rotation": [0, -10 * s, 0]}
    A["windup"] = {"loop": "hold_on_last_frame", "animation_length": 0.6, "bones": wb}

    # The sting: the tail whips forward over the head, then recovers.
    rest = {b: [0, 0, 0] for b in SC_TAIL + ["telson", "body"]}
    cocked = dict(rest, **windup, telson=[10, 0, 0])
    strike = dict(rest, tail1=[60, 0, 0], tail2=[10, 0, 0], tail3=[-8, 0, 0], tail4=[-24, 0, 0], tail5=[-24, 0, 0],
                  telson=[-10, 0, 0], body=[8, 0, 0])
    A["sting"] = {"loop": "hold_on_last_frame", "animation_length": 0.5,
                  "bones": frames((0.0, cocked), (0.1, strike), (0.22, strike), (0.5, rest))}

    # The clamp: both pincers snap shut and pull in, then let go.
    open_ = {}
    shut = {}
    for side, s in SC_SIDES:
        open_.update({f"arm_{side}": [0, 14 * s, 0], f"forearm_{side}": [0, 0, 0], f"finger_{side}": [0, -12 * s, 0]})
        shut.update({f"arm_{side}": [0, -14 * s, 0], f"forearm_{side}": [0, 16 * s, 0], f"finger_{side}": [0, 16 * s, 0]})
    rest_c = {b: [0, 0, 0] for b in open_}
    A["clamp"] = {"loop": "hold_on_last_frame", "animation_length": 0.8,
                  "bones": frames((0.0, open_), (0.1, shut), (0.6, shut), (0.8, rest_c))}

    # Burrowing: the legs dig, the tail flattens, and it sinks into the sand.
    # Straighten the tail fully (cancel its curl) and point the stinger up:
    # buried, only the very tip shows above the sand.
    flat = {name: [-curl, 0, 0] for name, _z, _w, _h, _l, curl in TAIL}
    flat.update({"telson": [-30, 0, 0], "sting": [40, 0, 0]})
    tuck = {}
    for side, s in SC_SIDES:
        tuck.update({f"arm_{side}": [0, -10 * s, 0], f"forearm_{side}": [0, 10 * s, 0]})
    down = dict(flat, **tuck)
    zero = {b: [0, 0, 0] for b in down}
    dig = {}
    for side, s in SC_SIDES:
        for i in range(4):
            dig[f"shin_{side}{i}"] = {"rotation": [0, 0, f"math.sin(q.anim_time * 1300 + {i * 90}) * 14 * {s}"]}
    bur = frames((0.0, zero, {"root": [0, 0, 0]}), (0.35, down, {"root": [0, -1.5, 0]}), (1.0, down, {"root": [0, -SINK, 0]}))
    bur.update(dig)
    A["burrow"] = {"loop": "hold_on_last_frame", "animation_length": 1.0, "bones": bur}
    buried = {b: {"rotation": r} for b, r in down.items()}
    buried["root"] = {"position": [0, -SINK, 0]}
    buried["sting"] = {"rotation": ["40 + math.sin(q.life_time * 40) * 6", 0, 0]}
    A["buried"] = {"loop": True, "bones": buried}

    # Bursting out of the sand, pincers wide and tail up.
    spread = {}
    for side, s in SC_SIDES:
        spread.update({f"arm_{side}": [0, 20 * s, 0], f"finger_{side}": [0, -12 * s, 0]})
    up = dict(windup, **spread)
    allb = sorted(set(down) | set(up))
    pad = lambda d: {b: d.get(b, [0, 0, 0]) for b in allb}
    A["emerge"] = {"loop": "hold_on_last_frame", "animation_length": 0.7, "bones": frames(
        (0.0, pad(down), {"root": [0, -SINK, 0]}),
        (0.25, pad(up), {"root": [0, 2, 0]}),
        (0.45, pad(up), {"root": [0, 0, 0]}),
        (0.7, pad({}), {"root": [0, 0, 0]}))}
    return {"format_version": "1.8.0",
            "animations": {f"animation.mazacraft.scorpion.{k}": v for k, v in A.items()}}


# ====================================================================== fennec fox
# Small and golden, with huge ears (white inside), a white muzzle, a black
# nose and a bushy tail with a dark tip. Sitting, it lies curled up with its
# head on its paws and its tail wrapped round, like a napping fennec.
FUR = (222, 176, 108)
FUR_D = (192, 142, 82)
FUR_L = (234, 198, 136)
CREAM = (242, 226, 192)
WHITE = (248, 244, 236)
INNER = (246, 226, 214)
NOSE = (26, 20, 18)
TIP = (44, 32, 26)


def _fx_fur(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            if face == "down":
                c = CREAM
            elif face == "up":
                c = FUR_D if i in (w // 2 - 1, w // 2) and w > 3 else FUR
            else:
                c = mix(FUR, CREAM, 0.6) if j == h - 1 else FUR
            row.append(shade(c, 0.94 + 0.1 * rng.random()))
        rows.append(row)
    return rows


def _fx_head(face, w, h, rng):
    rows = _fx_fur(face, w, h, rng)
    if face == "north" and w >= 6 and h >= 5:
        for i in range(w):
            for j in (h - 2, h - 1):
                rows[j][i] = shade(WHITE if 1 <= i <= w - 2 else CREAM, 0.97 + 0.05 * rng.random())
        for i in (1, w - 2):  # dark eyes with a light rim under them
            rows[2][i] = NOSE
            rows[3][i] = WHITE
        rows[1][1] = rows[1][w - 2] = FUR_L
    if face in ("east", "west"):
        for i in range(w):
            rows[h - 1][i] = CREAM
    return rows


def _fx_snout(face, w, h, rng):
    rows = [[shade(WHITE, 0.95 + 0.05 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face == "north":
        rows[0][w // 2] = NOSE
    if face == "up":
        for i in range(w):
            rows[h - 1][i] = mix(FUR, CREAM, 0.5)
    return rows


def _fx_ear(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            if face == "north":
                edge = i == 0 or i == w - 1 or j == 0
                c = FUR if edge else (INNER if j < h - 1 else WHITE)
            else:
                c = FUR_D if face == "south" and j == 0 else FUR
            row.append(shade(c, 0.95 + 0.08 * rng.random()))
        rows.append(row)
    return rows


def _fx_leg(face, w, h, rng):
    rows = [[shade(FUR, 0.94 + 0.1 * rng.random()) for _ in range(w)] for _ in range(h)]
    for i in range(w):
        rows[h - 1][i] = CREAM
    return rows


def _fx_tail(face, w, h, rng):
    rows = _fx_fur("up" if face == "up" else ("east" if face != "down" else "down"), w, h, rng)
    return rows


FENNEC_PAINT = {
    "fur": _fx_fur, "head": _fx_head, "snout": _fx_snout, "ear": _fx_ear, "leg": _fx_leg,
    "tail": _fx_tail, "tip": noise(TIP, 0.25), "lid": noise((96, 66, 40), 0.1),
}


def fennec_model():
    atlas = Atlas(64, 64, FENNEC_PAINT, seed=23)
    m = Model(atlas)
    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, 6.5, 0], [([-2.5, 4.5, -4], [5, 4, 9], "fur")])
    m.bone("head", "body", [0, 7.5, -4], [
        ([-3, 5.5, -9], [6, 5, 5], "head"),
        ([-1.5, 5.5, -11], [3, 2, 2], "snout"),
    ])
    m.bone("eyelids", "head", [0, 8, -9], [
        ([-2.5, 7.9, -9.1], [1.5, 0.8, 0], "lid"),
        ([1, 7.9, -9.1], [1.5, 0.8, 0], "lid"),
    ])
    for side, s in (("r", -1), ("l", 1)):
        x0 = 0.5 if s > 0 else -3.5
        m.bone(f"ear_{side}", "head", [1.9 * s, 10.5, -6.5], [([x0, 10.5, -7], [3, 5.5, 1], "ear")],
               rotation=[0, 0, -16 * s])
    for name, x, z in (("leg_fr", -1.5, -2.5), ("leg_fl", 1.5, -2.5), ("leg_br", -1.5, 3.5), ("leg_bl", 1.5, 3.5)):
        m.bone(name, "body", [x, 4.5, z], [([x - 0.75, 0, z - 0.75], [1.5, 4.5, 1.5], "leg")])
    m.bone("tail", "body", [0, 7.5, 5], [([-1.5, 6, 5], [3, 3, 5], "tail")], rotation=[-24, 0, 0])
    m.bone("tail2", "tail", [0, 7.5, 10], [
        ([-1.5, 6, 10], [3, 3, 3.5], "tail"),
        ([-1.25, 6.25, 13.5], [2.5, 2.5, 2], "tip"),
    ])
    geo = m.geometry("geometry.mazacraft.fennec_fox", visible=(1.5, 1.5, 0.5))
    atlas.pack()
    return geo, atlas


FX_LEGS = ("leg_fr", "leg_fl", "leg_br", "leg_bl")
FX_WALK = "q.modified_distance_moved * 40"
FX_AMP = "math.min(q.modified_move_speed * 4, 1)"
LIE = 3.8  # how far the body drops when curled up


def _fx_rest_pose():
    rot = {"leg_fr": [-90, 8, 0], "leg_fl": [-90, -8, 0], "leg_br": [-90, 30, 0], "leg_bl": [-90, -30, 0],
           "head": [22, -34, 8], "tail": [24, 100, 0], "tail2": [0, 75, 0], "ear_r": [-58, 0, 8], "ear_l": [-58, 0, -8]}
    pos = {"body": [0, -LIE, 0], "head": [0, -0.6, 0], "tail": [0, -1.7, 0]}
    return rot, pos


def fennec_animations():
    A = {}
    move = {}
    for n, leg in enumerate(FX_LEGS):
        ph = 0 if n in (0, 3) else 180
        move[leg] = {"rotation": [f"math.sin({FX_WALK} + {ph}) * 38 * {FX_AMP}", 0, 0]}
    move["tail"] = {"rotation": [f"math.sin({FX_WALK} * 2) * 6 * {FX_AMP}",
                                 "math.sin(q.life_time * 90) * 10", 0]}
    move["tail2"] = {"rotation": [0, "math.sin(q.life_time * 90 - 40) * 12", 0]}
    move["ear_r"] = {"rotation": [0, 0, "math.max(0, math.sin(q.life_time * 37) - 0.9) * -120"]}
    move["ear_l"] = {"rotation": [0, 0, "math.max(0, math.sin(q.life_time * 41 + 80) - 0.9) * 120"]}
    move["body"] = {"position": [0, f"math.abs(math.sin({FX_WALK})) * 0.5 * {FX_AMP}", 0]}
    A["move"] = {"loop": True, "bones": move}
    A["look_at_target"] = {"loop": True, "bones": {"head": {"rotation": ["q.target_x_rotation", "q.target_y_rotation", 0]}}}

    # Curled up, like a fennec napping in the shade: legs tucked, head on its
    # paws, the black-tipped tail wrapped round to its nose.
    rot, pos = _fx_rest_pose()
    rest = {b: {"rotation": r} for b, r in rot.items()}
    for b, p in pos.items():
        rest.setdefault(b, {})["position"] = p
    rest["body"]["position"] = [0, f"-{LIE} + math.sin(q.life_time * 80) * 0.15", 0]
    A["rest"] = {"loop": True, "bones": rest}
    A["eyelids"] = {"loop": True, "bones": {"eyelids": {"scale": "q.is_sleeping ? 1 : 0"}}}
    A["sleep_ears"] = {"loop": True, "bones": {"ear_r": {"rotation": [-20, 0, 30]}, "ear_l": {"rotation": [-20, 0, -30]}}}

    # Ears up, head high, tail out: it has heard something.
    A["alert"] = {"loop": True, "bones": {
        "head": {"rotation": ["-14 + math.sin(q.life_time * 300) * 2", 0, 0]},
        "ear_r": {"rotation": [-12, 0, "-14 + math.sin(q.life_time * 500) * 3"]},
        "ear_l": {"rotation": [-12, 0, "14 + math.sin(q.life_time * 500 + 90) * 3"]},
        "tail": {"rotation": [30, 0, 0]},
    }}

    # Digging: nose down, front paws scrabbling at the sand.
    A["dig"] = {"loop": True, "bones": {
        "body": {"rotation": [16, 0, 0], "position": [0, -0.6, 0]},
        "head": {"rotation": [10, "math.sin(q.life_time * 200) * 8", 0]},
        "leg_fr": {"rotation": ["-50 + math.sin(q.life_time * 1100) * 40", 0, 0]},
        "leg_fl": {"rotation": ["-50 + math.sin(q.life_time * 1100 + 180) * 40", 0, 0]},
        "leg_br": {"rotation": [-16, 0, 0]},
        "leg_bl": {"rotation": [-16, 0, 0]},
        "tail": {"rotation": ["40 + math.sin(q.life_time * 400) * 10", "math.sin(q.life_time * 300) * 12", 0]},
    }}
    return {"format_version": "1.8.0",
            "animations": {f"animation.mazacraft.fennec_fox.{k}": v for k, v in A.items()}}


# ====================================================================== client side
SC_POSES = ["windup", "sting", "clamp", "burrow", "buried", "emerge"]


def scorpion_controller():
    """Pose states follow the mazacraft:pose property. The walk always runs."""
    def is_(p):
        return f"q.property('mazacraft:pose') == '{p}'"
    states = {"default": {"transitions": [{p: is_(p)} for p in SC_POSES], "blend_transition": 0.1}}
    for p in SC_POSES:
        states[p] = {
            "animations": [p],
            "blend_transition": 0.05 if p == "sting" else 0.15,
            "transitions": [{"default": is_("none")}] + [{q: is_(q)} for q in SC_POSES if q != p],
        }
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.mazacraft.scorpion.pose": {"initial_state": "default", "states": states}}}


def scorpion_client():
    anims = {p: f"animation.mazacraft.scorpion.{p}" for p in ["move"] + SC_POSES}
    anims["pose"] = "controller.animation.mazacraft.scorpion.pose"
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "mazacraft:scorpion",
        "materials": {"default": "entity_emissive_alpha"},
        "textures": {"default": "textures/entity/mazacraft/scorpion",
                     "night": "textures/entity/mazacraft/scorpion_night"},
        "geometry": {"default": "geometry.mazacraft.scorpion"},
        "animations": anims,
        "scripts": {"animate": [{"move": "q.property('mazacraft:pose') != 'buried'"}, "pose"]},
        "render_controllers": ["controller.render.mazacraft.scorpion"],
        "spawn_egg": {"base_color": "#C8924A", "overlay_color": "#3A2414"},
    }}}


def scorpion_render():
    # At night under the moon a scorpion glows teal, like a real one under UV.
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.mazacraft.scorpion": {
        "arrays": {"textures": {"Array.skins": ["Texture.default", "Texture.night"]}},
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": ["Array.skins[q.property('mazacraft:glow') ? 1 : 0]"],
    }}}


def fennec_controller():
    rest = "q.is_sitting || q.is_sleeping"
    pose = "q.property('mazacraft:pose')"
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.mazacraft.fennec_fox.pose": {"initial_state": "default", "states": {
            "default": {"animations": ["move", "look_at_target"], "blend_transition": 0.2,
                        "transitions": [{"rest": rest}, {"alert": f"{pose} == 'alert'"}, {"dig": f"{pose} == 'dig'"}]},
            "rest": {"animations": ["rest", {"sleep_ears": "q.is_sleeping"}], "blend_transition": 0.4,
                     "transitions": [{"default": f"!({rest})"}]},
            "alert": {"animations": ["move", "alert"], "blend_transition": 0.15,
                      "transitions": [{"rest": rest}, {"default": f"{pose} != 'alert'"}]},
            "dig": {"animations": ["dig"], "blend_transition": 0.2,
                    "transitions": [{"rest": rest}, {"default": f"{pose} != 'dig'"}]},
        }}}}


def fennec_client():
    anims = {p: f"animation.mazacraft.fennec_fox.{p}"
             for p in ("move", "look_at_target", "rest", "eyelids", "sleep_ears", "alert", "dig")}
    anims["pose"] = "controller.animation.mazacraft.fennec_fox.pose"
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "mazacraft:fennec_fox",
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/mazacraft/fennec_fox"},
        "geometry": {"default": "geometry.mazacraft.fennec_fox"},
        "animations": anims,
        "scripts": {"animate": ["pose", "eyelids"]},
        "render_controllers": ["controller.render.default"],
        "spawn_egg": {"base_color": "#DEB06C", "overlay_color": "#F4EAD6"},
    }}}


# ====================================================================== behaviour
def _ev(name):
    return {"event": name, "target": "self"}


def scorpion_entity():
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {
            "identifier": "mazacraft:scorpion", "is_spawnable": True, "is_summonable": True,
            "spawn_category": "monster",
            "properties": {
                "mazacraft:pose": {"type": "enum", "values": ["none"] + SC_POSES, "default": "none", "client_sync": True},
                "mazacraft:glow": {"type": "bool", "default": False, "client_sync": True},
            },
        },
        "component_groups": {
            "mazacraft:active": {
                "minecraft:movement": {"value": 0.3},
                "minecraft:pushable_by_entity": {},
                "minecraft:pushable_by_block": {},
                "minecraft:behavior.hurt_by_target": {"priority": 1},
                "minecraft:behavior.nearest_attackable_target": {
                    "priority": 2, "must_see": True, "reselect_targets": True, "within_radius": 12,
                    "entity_types": [
                        {"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 12},
                        {"filters": {"test": "is_family", "subject": "other", "value": "fennec_fox"}, "max_dist": 6},
                    ]},
                "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": 1.25, "track_target": True},
                "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8},
                "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 8, "probability": 0.03},
                "minecraft:behavior.random_look_around": {"priority": 8},
            },
            # Dug into the sand: it cannot move or be shoved, and waits.
            "mazacraft:buried": {
                "minecraft:movement": {"value": 0},
                "minecraft:knockback_resistance": {"value": 1},
            },
        },
        "components": {
            "minecraft:type_family": {"family": ["scorpion", "arthropod", "monster", "mob"]},
            "minecraft:health": {"value": 16, "max": 16},
            "minecraft:attack": {"damage": 3},
            "minecraft:collision_box": {"width": 0.9, "height": 0.55},
            "minecraft:movement.basic": {},
            "minecraft:navigation.walk": {"avoid_water": True, "avoid_damage_blocks": True},
            "minecraft:jump.static": {},
            "minecraft:physics": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:nameable": {},
            "minecraft:loot": {"table": "loot_tables/entities/mazacraft/scorpion.json"},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 5 : 0"},
            "minecraft:despawn": {"despawn_from_distance": {}},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:ambient_sound_interval": {"value": 10, "range": 14, "event_name": "ambient"},
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:can_climb": {},
            "minecraft:hurt_on_condition": {"damage_conditions": [{
                "filters": {"test": "in_lava", "subject": "self", "operator": "==", "value": True},
                "cause": "lava", "damage_per_tick": 4}]},
        },
        "events": {
            "minecraft:entity_spawned": {"add": {"component_groups": ["mazacraft:active"]}},
            "mazacraft:burrow": {"remove": {"component_groups": ["mazacraft:active"]},
                                 "add": {"component_groups": ["mazacraft:buried"]}},
            "mazacraft:emerge": {"remove": {"component_groups": ["mazacraft:buried"]},
                                 "add": {"component_groups": ["mazacraft:active"]}},
        },
    }}


FENNEC_TAME = ["rabbit"]
FENNEC_BREED = ["egg", "brown_egg", "blue_egg"]


def fennec_entity():
    shy = {"all_of": [
        {"test": "is_family", "subject": "other", "value": "player"},
        {"test": "is_sneaking", "subject": "other", "operator": "!=", "value": True},
    ]}
    scorpions = {"filters": {"test": "is_family", "subject": "other", "value": "scorpion"}, "max_dist": 12}
    nap = {"priority": 8, "cooldown_min": 4.0, "cooldown_max": 12.0, "mob_detect_dist": 10.0, "mob_detect_height": 5.0,
           "can_nap_filters": {"all_of": [
               {"test": "in_water", "subject": "self", "operator": "==", "value": False},
               {"test": "on_ground", "subject": "self", "operator": "==", "value": True},
               {"test": "is_daytime", "subject": "self", "operator": "==", "value": True},
               {"test": "weather_at_position", "subject": "self", "operator": "!=", "value": "thunderstorm"}]},
           "wake_mob_exceptions": {"any_of": [
               {"test": "trusts", "subject": "other", "operator": "==", "value": True},
               {"test": "is_family", "subject": "other", "value": "fennec_fox"},
               {"test": "is_sneaking", "subject": "other", "operator": "==", "value": True}]}}
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {
            "identifier": "mazacraft:fennec_fox", "is_spawnable": True, "is_summonable": True,
            "spawn_category": "creature",
            "properties": {
                "mazacraft:pose": {"type": "enum", "values": ["none", "alert", "dig"], "default": "none", "client_sync": True},
                "mazacraft:sitting": {"type": "bool", "default": False},
            },
        },
        "component_groups": {
            "mazacraft:baby": {
                "minecraft:is_baby": {},
                "minecraft:scale": {"value": 0.55},
                "minecraft:ageable": {"duration": 1200, "feed_items": FENNEC_BREED + ["rabbit"],
                                      "grow_up": _ev("minecraft:ageable_grow_up")},
                "minecraft:behavior.follow_parent": {"priority": 6, "speed_multiplier": 1.1},
            },
            "mazacraft:adult": {
                "minecraft:experience_reward": {"on_bred": "Math.Random(1,7)",
                                                "on_death": "query.last_hit_by_player ? Math.Random(1,3) : 0"},
                "minecraft:loot": {"table": "loot_tables/entities/mazacraft/fennec_fox.json"},
            },
            "mazacraft:wild": {
                "minecraft:tameable": {"probability": 0.33, "tame_items": FENNEC_TAME,
                                       "tame_event": _ev("mazacraft:on_tame")},
                "minecraft:behavior.avoid_mob_type": {"priority": 3, "entity_types": [
                    {"filters": shy, "max_dist": 9, "walk_speed_multiplier": 1.0, "sprint_speed_multiplier": 1.5},
                    {"filters": {"test": "is_family", "subject": "other", "value": "wolf"}, "max_dist": 10,
                     "walk_speed_multiplier": 1.0, "sprint_speed_multiplier": 1.5}]},
                "minecraft:behavior.tempt": {"priority": 4, "speed_multiplier": 0.6, "items": FENNEC_TAME,
                                             "within_radius": 10},
                "minecraft:behavior.nap": nap,
            },
            "mazacraft:tame": {
                "minecraft:is_tamed": {},
                "minecraft:sittable": {},
                # Mirror "sitting" into a property the script can read (only on change).
                "minecraft:environment_sensor": {"triggers": [
                    {"filters": {"all_of": [
                        {"test": "is_sitting", "subject": "self", "value": True},
                        {"test": "bool_property", "subject": "self", "domain": "mazacraft:sitting", "value": False}]},
                     "event": "mazacraft:sat"},
                    {"filters": {"all_of": [
                        {"test": "is_sitting", "subject": "self", "value": False},
                        {"test": "bool_property", "subject": "self", "domain": "mazacraft:sitting", "value": True}]},
                     "event": "mazacraft:stood"}]},
                "minecraft:behavior.stay_while_sitting": {"priority": 2},
                "minecraft:behavior.owner_hurt_by_target": {"priority": 1},
                "minecraft:behavior.owner_hurt_target": {"priority": 3},
                "minecraft:behavior.follow_owner": {"priority": 6, "speed_multiplier": 1.1, "start_distance": 9,
                                                    "stop_distance": 2},
                "minecraft:behavior.teleport_to_owner": {"priority": 1, "filters": {
                    "test": "owner_distance", "operator": ">", "value": 18}},
                "minecraft:breedable": {"require_tame": True, "breed_items": FENNEC_BREED,
                                        "breeds_with": {"mate_type": "mazacraft:fennec_fox",
                                                        "baby_type": "mazacraft:fennec_fox",
                                                        "breed_event": _ev("mazacraft:bred")}},
                "minecraft:behavior.breed": {"priority": 4, "speed_multiplier": 1.0},
                "minecraft:behavior.nap": dict(nap, priority=9),
            },
        },
        "components": {
            "minecraft:type_family": {"family": ["fennec_fox", "fox", "animal", "mob"]},
            "minecraft:health": {"value": 10, "max": 10},
            "minecraft:attack": {"damage": 3},
            "minecraft:collision_box": {"width": 0.5, "height": 0.6},
            "minecraft:movement": {"value": 0.3},
            "minecraft:movement.basic": {},
            "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_water": True, "avoid_damage_blocks": True},
            "minecraft:jump.static": {},
            "minecraft:can_climb": {},
            "minecraft:physics": {},
            "minecraft:pushable_by_entity": {},
            "minecraft:pushable_by_block": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:nameable": {},
            "minecraft:leashable": {},
            "minecraft:balloonable": {},
            "minecraft:despawn": {"despawn_from_distance": {}},
            "minecraft:healable": {"items": [
                {"item": "rabbit", "heal_amount": 4}, {"item": "cooked_rabbit", "heal_amount": 8},
                {"item": "chicken", "heal_amount": 3}, {"item": "cooked_chicken", "heal_amount": 6}]},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.panic": {"priority": 1, "speed_multiplier": 1.4},
            "minecraft:behavior.hurt_by_target": {"priority": 2},
            "minecraft:behavior.nearest_attackable_target": {"priority": 4, "must_see": True,
                                                              "reselect_targets": True,
                                                              "entity_types": [scorpions]},
            "minecraft:behavior.leap_at_target": {"priority": 4, "yd": 0.35, "must_be_on_ground": True},
            "minecraft:behavior.melee_box_attack": {"priority": 5, "speed_multiplier": 1.3, "track_target": True},
            "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.9},
            "minecraft:behavior.look_at_player": {"priority": 10, "look_distance": 6, "probability": 0.03},
            "minecraft:behavior.random_look_around": {"priority": 11},
            "minecraft:ambient_sound_interval": {"value": 12, "range": 16, "event_name": "ambient"},
            "minecraft:conditional_bandwidth_optimization": {},
        },
        "events": {
            "minecraft:entity_spawned": {"randomize": [
                {"weight": 90, "add": {"component_groups": ["mazacraft:adult", "mazacraft:wild"]}},
                {"weight": 10, "add": {"component_groups": ["mazacraft:baby", "mazacraft:wild"]}}]},
            "mazacraft:bred": {"add": {"component_groups": ["mazacraft:baby", "mazacraft:tame"]}},
            "minecraft:entity_born": {"add": {"component_groups": ["mazacraft:baby", "mazacraft:tame"]}},
            "minecraft:ageable_grow_up": {"remove": {"component_groups": ["mazacraft:baby"]},
                                          "add": {"component_groups": ["mazacraft:adult"]}},
            "mazacraft:sat": {"set_property": {"mazacraft:sitting": True}},
            "mazacraft:stood": {"set_property": {"mazacraft:sitting": False}},
            "mazacraft:on_tame": {"remove": {"component_groups": ["mazacraft:wild"]},
                                  "add": {"component_groups": ["mazacraft:tame"]}},
        },
    }}


def spawn_rule(identifier, category, weight, herd, on, light=None, density=4):
    cond = {
        "minecraft:spawns_on_surface": {},
        "minecraft:spawns_on_block_filter": on,
        "minecraft:weight": {"default": weight},
        "minecraft:herd": {"min_size": herd[0], "max_size": herd[1]},
        "minecraft:density_limit": {"surface": density},
        "minecraft:biome_filter": {"test": "has_biome_tag", "value": "desert"},
    }
    if light:
        cond["minecraft:brightness_filter"] = {"min": light[0], "max": light[1], "adjust_for_weather": True}
    if category == "monster":
        cond["minecraft:difficulty_filter"] = {"min": "easy", "max": "hard"}
    return {"format_version": "1.8.0", "minecraft:spawn_rules": {
        "description": {"identifier": identifier, "population_control": category},
        "conditions": [cond]}}


# ====================================================================== items, loot, particles
STINGER_ICON = [
    "................",
    "................",
    "..........KK....",
    ".........KAAK...",
    "........KAaAK...",
    ".......KAaAAK...",
    "......KAaAAK....",
    ".....KAAAAK.....",
    "....KAAAAK......",
    "...KRAAAK.......",
    "..KRRAK.........",
    "..KRRK..........",
    ".KKKK...........",
    ".DD.............",
    "D...............",
    "................",
]
ANTIVENOM_ICON = [
    "................",
    "......kkkk......",
    "......kCCk......",
    ".......kk.......",
    "......kWWk......",
    ".....kW..Wk.....",
    "....kW....Wk....",
    "...kWGGGGGGWk...",
    "...kGgGGGgGGk...",
    "...kGGGgGGGGk...",
    "...kGGGGGGgGk...",
    "...kGgGGGGGGk...",
    "....kGGGGGGk....",
    ".....kkkkkk.....",
    "................",
    "................",
]
ICON_PAL = {
    "K": (52, 34, 22), "A": (222, 146, 46), "a": (255, 206, 120), "R": (186, 118, 56), "D": (24, 16, 12),
    "k": (60, 56, 70), "C": (150, 104, 60), "W": (220, 236, 244), "G": (74, 186, 140), "g": (150, 230, 190),
}


def items():
    stinger = {"format_version": "1.21.90", "minecraft:item": {
        "description": {"identifier": "mazacraft:scorpion_stinger", "menu_category": {"category": "items"}},
        "components": {"minecraft:display_name": {"value": "item.mazacraft:scorpion_stinger.name"},
                       "minecraft:icon": {"textures": {"default": "mazacraft_scorpion_stinger"}},
                       "minecraft:max_stack_size": 64}}}
    antivenom = {"format_version": "1.21.90", "minecraft:item": {
        "description": {"identifier": "mazacraft:antivenom", "menu_category": {"category": "items"}},
        "components": {"minecraft:display_name": {"value": "item.mazacraft:antivenom.name"},
                       "minecraft:icon": {"textures": {"default": "mazacraft_antivenom"}},
                       "minecraft:max_stack_size": 16,
                       "minecraft:food": {"nutrition": 0, "saturation_modifier": 0, "can_always_eat": True},
                       "minecraft:use_animation": "drink",
                       "minecraft:use_modifiers": {"use_duration": 1.6, "movement_modifier": 0.35},
                       "mazacraft:antivenom": {"seconds": 300}}}}
    return {"scorpion_stinger": stinger, "antivenom": antivenom}


def recipe():
    return {"format_version": "1.21.90", "minecraft:recipe_shapeless": {
        "description": {"identifier": "mazacraft:antivenom"},
        "tags": ["crafting_table"],
        "ingredients": [{"item": "minecraft:glass_bottle"}, {"item": "mazacraft:scorpion_stinger"},
                        {"item": "minecraft:cactus"}],
        "result": {"item": "mazacraft:antivenom", "count": 1}}}


def loot_tables():
    def looting(lo, hi):
        return [{"function": "set_count", "count": {"min": lo, "max": hi}},
                {"function": "looting_enchant", "count": {"min": 0, "max": 1}}]
    return {
        "entities/mazacraft/scorpion.json": {"pools": [
            {"rolls": 1, "entries": [{"type": "item", "name": "mazacraft:scorpion_stinger", "weight": 1,
                                      "functions": looting(0, 1)}]},
            {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:string", "weight": 1,
                                      "functions": looting(0, 1)}]}]},
        "entities/mazacraft/fennec_fox.json": {"pools": [
            {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:rabbit_hide", "weight": 1,
                                      "functions": looting(0, 1)}]}]},
    }


def _burst(identifier, texture, uv, uv_size, tex_size, colour, gravity, speed, life, size, collide=True):
    comps = {
        "minecraft:emitter_rate_instant": {"num_particles": "variable.count"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_disc": {"offset": [0, 0.05, 0], "radius": "variable.spread",
                                         "plane_normal": "y", "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": f"{life} + variable.particle_random_1 * {life}"},
        "minecraft:particle_initial_speed": f"{speed} + variable.particle_random_2 * {speed}",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, gravity, 0], "linear_drag_coefficient": 1.2},
        "minecraft:particle_appearance_billboard": {
            "size": [f"{size} * (1 - v.particle_age / v.particle_lifetime * 0.5)"] * 2,
            "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": tex_size, "texture_height": tex_size, "uv": uv, "uv_size": uv_size}},
        "minecraft:particle_appearance_lighting": {},
    }
    if colour:
        comps["minecraft:particle_appearance_tinting"] = {"color": colour}
    if collide:
        comps["minecraft:particle_motion_collision"] = {"collision_radius": 0.05, "coefficient_of_restitution": 0.1,
                                                        "collision_drag": 5}
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": identifier,
                        "basic_render_parameters": {"material": "particles_alpha", "texture": texture}},
        "components": comps}}


def particles():
    sand_uv = ["math.floor(variable.particle_random_3 * 13)", "math.floor(variable.particle_random_4 * 13)"]
    sand = _burst("mazacraft:sand_spray", "textures/blocks/sand", sand_uv, [3, 3], 16, None, -14, 2.0, 0.35, 0.07)
    # Little upward jets so the spray reads as digging, not an explosion.
    sand["particle_effect"]["components"]["minecraft:emitter_shape_disc"]["direction"] = [
        "variable.particle_random_1 - 0.5", 1.6, "variable.particle_random_2 - 0.5"]
    venom = _burst("mazacraft:venom_drip", "textures/particle/mazacraft_venom", [0, 0], [8, 8], 8,
                   [0.45, 0.9, 0.35, 1.0], -4, 0.4, 0.5, 0.09, collide=False)
    venom["particle_effect"]["components"]["minecraft:emitter_shape_disc"]["direction"] = [0, 1, 0]
    return {"sand_spray": sand, "venom_drip": venom}


SOUNDS = {
    "mazacraft:scorpion": {"volume": 0.9, "pitch": [0.55, 0.7], "events": {
        "ambient": "mob.silverfish.say", "hurt": "mob.silverfish.hit", "death": "mob.silverfish.kill",
        "step": {"sound": "mob.armadillo.step", "volume": 0.25, "pitch": [1.3, 1.5]}}},
    "mazacraft:fennec_fox": {"volume": 0.9, "pitch": [1.3, 1.5], "events": {
        "ambient": "mob.fox.ambient", "hurt": "mob.fox.hurt", "death": "mob.fox.death",
        "attack": "mob.fox.bite", "eat": "mob.fox.eat", "sleep": "mob.fox.sleep",
        "step": {"sound": "step.sand", "volume": 0.12, "pitch": 1.6}}},
}

NAMES = {
    "entity.mazacraft:scorpion.name": "Scorpion",
    "item.spawn_egg.entity.mazacraft:scorpion.name": "Scorpion Spawn Egg",
    "entity.mazacraft:fennec_fox.name": "Fennec Fox",
    "item.spawn_egg.entity.mazacraft:fennec_fox.name": "Fennec Fox Spawn Egg",
    "item.mazacraft:scorpion_stinger.name": "Scorpion Stinger",
    "item.mazacraft:antivenom.name": "Antivenom",
    "tile.mazacraft:oasis_marker.name": "Oasis Marker",
    "tile.mazacraft:shrine_marker.name": "Desert Shrine Marker",
}


# ====================================================================== world generation
def marker_block(name, kind):
    return {"format_version": "1.21.90", "minecraft:block": {
        "description": {"identifier": f"mazacraft:{name}",
                        "menu_category": {"category": "none", "is_hidden_in_commands": False}},
        "components": {
            "mazacraft:desert_site": {"kind": kind},
            "minecraft:tick": {"interval_range": [40, 80], "looping": True},
            "minecraft:geometry": "geometry.mazacraft.camp_marker",
            "minecraft:material_instances": {"*": {"texture": "mazacraft_camp_marker", "render_method": "alpha_test"}},
            "minecraft:collision_box": False,
            "minecraft:selection_box": False,
            "minecraft:light_dampening": 0,
            "minecraft:destructible_by_mining": False,
            "minecraft:destructible_by_explosion": False,
            "minecraft:loot": "loot_tables/empty.json",
        }}}


def feature(name):
    return {"format_version": "1.13.0", "minecraft:single_block_feature": {
        "description": {"identifier": f"mazacraft:{name}_feature"},
        "places_block": f"mazacraft:{name}_marker",
        "enforce_placement_rules": False, "enforce_survivability_rules": False}}


def feature_rule(name, denominator):
    return {"format_version": "1.13.0", "minecraft:feature_rules": {
        "description": {"identifier": f"mazacraft:{name}_rule", "places_feature": f"mazacraft:{name}_feature"},
        "conditions": {"placement_pass": "surface_pass", "minecraft:biome_filter": [{"all_of": [
            {"test": "has_biome_tag", "operator": "==", "value": "overworld"},
            {"test": "has_biome_tag", "operator": "==", "value": "desert"}]}]},
        "distribution": {
            "iterations": 1, "scatter_chance": {"numerator": 1, "denominator": denominator},
            "x": {"distribution": "uniform", "extent": [0, 15]},
            "y": "query.above_top_solid(variable.worldx, variable.worldz)",
            "z": {"distribution": "uniform", "extent": [0, 15]}}}}


# ====================================================================== output
def write_all(BP, RP, png):
    def dump(root, rel, obj):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2) + "\n")

    def image(rel, w, h, px):
        p = RP / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(png(w, h, px))

    # Scorpion
    geo, atlas = scorpion_model()
    dump(RP, "models/entity/scorpion.geo.json", geo)
    image("textures/entity/mazacraft/scorpion.png", atlas.w, atlas.h, atlas.px)
    image("textures/entity/mazacraft/scorpion_night.png", atlas.w, atlas.h, scorpion_night(atlas))
    dump(RP, "animations/scorpion.animation.json", scorpion_animations())
    dump(RP, "animation_controllers/scorpion.animation_controllers.json", scorpion_controller())
    dump(RP, "entity/scorpion.entity.json", scorpion_client())
    dump(RP, "render_controllers/scorpion.render_controllers.json", scorpion_render())
    dump(BP, "entities/scorpion.json", scorpion_entity())
    dump(BP, "spawn_rules/scorpion.json",
         spawn_rule("mazacraft:scorpion", "monster", 40, (1, 2), ["minecraft:sand", "minecraft:red_sand"], density=4))

    # Fennec fox
    geo, atlas = fennec_model()
    dump(RP, "models/entity/fennec_fox.geo.json", geo)
    image("textures/entity/mazacraft/fennec_fox.png", atlas.w, atlas.h, atlas.px)
    dump(RP, "animations/fennec_fox.animation.json", fennec_animations())
    dump(RP, "animation_controllers/fennec_fox.animation_controllers.json", fennec_controller())
    dump(RP, "entity/fennec_fox.entity.json", fennec_client())
    dump(BP, "entities/fennec_fox.json", fennec_entity())
    dump(BP, "spawn_rules/fennec_fox.json",
         spawn_rule("mazacraft:fennec_fox", "animal", 6, (1, 2), ["minecraft:sand"], light=(7, 15), density=3))

    # Items, recipe, loot, particles
    for name, item in items().items():
        dump(BP, f"items/{name}.json", item)
    dump(BP, "recipes/antivenom.json", recipe())
    for rel, table in loot_tables().items():
        dump(BP, f"loot_tables/{rel}", table)
    for name, p in particles().items():
        dump(RP, f"particles/{name}.json", p)
    image("textures/particle/mazacraft_venom.png", 8, 8, venom_texture())

    textures = json.loads((RP / "textures/item_texture.json").read_text())
    for name, rows in (("scorpion_stinger", STINGER_ICON), ("antivenom", ANTIVENOM_ICON)):
        w, h, px = icon(rows, ICON_PAL)
        image(f"textures/items/mazacraft/{name}.png", w, h, px)
        textures["texture_data"][f"mazacraft_{name}"] = {"textures": f"textures/items/mazacraft/{name}"}
    dump(RP, "textures/item_texture.json", textures)

    # Sites
    for name, kind, chance in (("oasis", "oasis", 600), ("shrine", "shrine", 420)):
        dump(BP, f"blocks/{name}_marker.block.json", marker_block(f"{name}_marker", kind))
        dump(BP, f"features/{name}_feature.json", feature(name))
        dump(BP, f"feature_rules/{name}_rule.json", feature_rule(name, chance))
    fn = BP / "functions" / "mazacraft"
    (fn / "oasis.mcfunction").write_text("scriptevent mazacraft:oasis\n")
    (fn / "desert_shrine.mcfunction").write_text("scriptevent mazacraft:desert_shrine\n")

    sounds = json.loads((RP / "sounds.json").read_text())
    sounds["entity_sounds"]["entities"].update(SOUNDS)
    dump(RP, "sounds.json", sounds)

    lang = RP / "texts/en_US.lang"
    lines = [l for l in lang.read_text().splitlines() if l.split("=")[0] not in NAMES]
    lang.write_text("\n".join(lines + [f"{k}={v}" for k, v in NAMES.items()]) + "\n")


def venom_texture():
    """An 8 x 8 droplet, white so the particle tint colours it."""
    rows = ["...##...", "..####..", ".######.", ".######.", "########", "########", ".######.", "..####.."]
    return [[(255, 255, 255, 255) if c == "#" else (0, 0, 0, 0) for c in r] for r in rows]
