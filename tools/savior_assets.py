"""Savior: an Overworld boss, a wandering swordsman in a leaf hat and a blue robe.

Writes his model, texture, animations, client entity, the storm particles and
fog, the item icons (Lotus Lantern, Savior's Katana, Leaf Hat) and the hat's
model for players. Called from build.py.
"""
import json
import math
import random

W = H = 128  # texture size

# ------------------------------------------------------------------ palette
ROBE = (46, 92, 166)
ROBE_DARK = (30, 62, 120)
ROBE_LIGHT = (84, 128, 198)
COLLAR = (232, 228, 214)
SASH = (27, 34, 62)
SKIN = (205, 150, 108)
SKIN_DARK = (170, 116, 80)
HAIR = (30, 26, 24)
STRAW = (216, 192, 120)
STRAW_DARK = (176, 148, 84)
STRAW_LINE = (142, 116, 60)
RIBBON = (176, 40, 44)
STEEL = (206, 214, 222)
STEEL_DARK = (150, 160, 172)
EDGE = (244, 247, 250)
WRAP = (24, 24, 30)
RAY = (230, 222, 200)
IRON = (46, 46, 50)
GOLD = (204, 164, 74)
LACQUER = (22, 22, 30)
SANDAL = (120, 84, 50)
TROUSER = (36, 44, 70)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------------ painters
# Each painter fills a face: paint(face, w, h, rng) -> rows of (r, g, b).
def noise(base, var):
    def paint(face, w, h, rng):
        return [[shade(base, 1 - var / 2 + var * rng.random()) for _ in range(w)] for _ in range(h)]
    return paint


def robe(face, w, h, rng):
    rows = []
    for y in range(h):
        row = []
        for x in range(w):
            k = 0.92 + 0.1 * rng.random()
            if face in ("north", "south", "east", "west"):
                if (x + (y // 4)) % 5 == 0:
                    k -= 0.12  # folds
                if y == h - 1:
                    k = 0.75  # hem
            row.append(shade(ROBE, k))
        rows.append(row)
    return rows


def torso(face, w, h, rng):
    rows = robe(face, w, h, rng)
    if face == "north":
        # Crossed collar (left over right) showing the white under-robe.
        for y in range(h):
            for x in range(w):
                a = x - (w / 2 - 0.5)
                if y < 7 and abs(abs(a) - (6 - y) * 0.55) < 0.8:
                    rows[y][x] = COLLAR if a < 0 or y < 2 else shade(COLLAR, 0.9)
                elif y < 6 and abs(a) < (6 - y) * 0.55 - 0.6:
                    rows[y][x] = SKIN_DARK
        for y in range(7, h):
            rows[y][int(w * 0.62)] = ROBE_LIGHT  # the overlap seam
    if face == "up":
        for x in range(w):
            rows[0][x] = COLLAR
    return rows


def sash(face, w, h, rng):
    rows = [[shade(SASH, 0.9 + 0.15 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face in ("north", "south", "east", "west") and h > 1:
        for x in range(w):
            rows[0][x] = shade(SASH, 1.35)
    return rows


def head(face, w, h, rng):
    if face == "north":
        rows = [[shade(SKIN, 0.96 + 0.06 * rng.random()) for _ in range(w)] for _ in range(h)]
        for x in range(w):
            rows[0][x] = HAIR
            rows[1][x] = HAIR if x in (0, 1, 6, 7) else shade(SKIN, 0.8)  # shade of the hat
        rows[2] = [shade(SKIN, 0.85)] * w
        for x in (1, 2, 5, 6):
            rows[3][x] = (52, 36, 28)  # brows
        for x, c in ((1, (240, 240, 236)), (2, (24, 22, 30)), (5, (24, 22, 30)), (6, (240, 240, 236))):
            rows[4][x] = c  # calm eyes
        rows[5][3] = rows[5][4] = SKIN_DARK  # nose
        rows[6][3] = rows[6][4] = (150, 84, 70)  # mouth
        for x in range(w):
            rows[7][x] = shade(SKIN, 0.85)
        rows[7][0] = rows[7][7] = HAIR
        rows[6][0] = rows[6][7] = shade(HAIR, 1.5)  # sideburns
        return rows
    if face == "down":
        return [[SKIN_DARK for _ in range(w)] for _ in range(h)]
    if face in ("east", "west"):
        rows = [[HAIR if x < w // 2 + 1 or y < 3 else shade(SKIN, 0.92) for x in range(w)] for y in range(h)]
        if face == "east":
            rows = [list(reversed(r)) for r in rows]
        for y in range(4, 6):
            rows[y][w // 2] = SKIN_DARK  # ear
        return rows
    # back and top: hair, with a tied knot at the back
    rows = [[shade(HAIR, 0.9 + 0.3 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face == "south":
        for y in range(2, 5):
            for x in range(3, 5):
                rows[y][x] = shade(HAIR, 1.8)
    return rows


def skin(face, w, h, rng):
    return [[shade(SKIN, 0.92 + 0.08 * rng.random()) for _ in range(w)] for _ in range(h)]


def straw(face, w, h, rng):
    """Leaf hat: palm-leaf strips running to the tip, with darker rings."""
    rows = []
    for y in range(h):
        row = []
        for x in range(w):
            k = 0.94 + 0.1 * rng.random()
            c = STRAW
            if face == "up":
                cx, cy = (w - 1) / 2, (h - 1) / 2
                ang = math.atan2(y - cy, x - cx)
                if int((ang + math.pi) / (2 * math.pi) * 24) % 3 == 0:
                    c = STRAW_DARK  # leaf seams running to the tip
                if x in (0, w - 1) or y in (0, h - 1):
                    c = STRAW_LINE
            elif face == "down":
                c = STRAW_DARK
                k *= 0.85
                if (x + y) % 4 == 0:
                    c = STRAW_LINE
            else:
                c = STRAW_DARK
            row.append(shade(c, k))
        rows.append(row)
    return rows


def blade(face, w, h, rng):
    rows = []
    for y in range(h):
        row = []
        for x in range(w):
            if face == "down":
                c = EDGE
            elif face == "up":
                c = STEEL_DARK
            elif face in ("east", "west"):
                # Long faces: spine at the top, a wavy temper line, a bright edge.
                wave = 0.5 + 0.5 * math.sin(x * 0.9)
                c = STEEL_DARK if y == 0 else (EDGE if y >= h - 1 - (1 if wave > 0.6 else 0) else STEEL)
            else:
                c = STEEL
            row.append(shade(c, 0.97 + 0.05 * rng.random()))
        rows.append(row)
    return rows


def tsuka(face, w, h, rng):
    rows = []
    for y in range(h):
        row = []
        for x in range(w):
            if face in ("north", "south"):
                c = GOLD
            else:
                c = RAY if (x + y) % 3 == 0 else WRAP  # diamond wrap over ray skin
            row.append(c)
        rows.append(row)
    return rows


def tsuba(face, w, h, rng):
    return [[GOLD if x in (0, w - 1) or y in (0, h - 1) else shade(IRON, 0.9 + 0.2 * rng.random()) for x in range(w)]
            for y in range(h)]


def saya(face, w, h, rng):
    rows = [[shade(LACQUER, 0.9 + 0.3 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face in ("east", "west", "up", "down"):
        for y in range(h):
            for x in (0, 1, w - 2, w - 1):
                if 0 <= x < w:
                    rows[y][x] = GOLD  # fittings at both ends
            if w > 12:
                rows[y][6] = RIBBON  # the cord
    return rows


def trouser(face, w, h, rng):
    return [[shade(TROUSER, 0.9 + 0.15 * rng.random()) for _ in range(w)] for _ in range(h)]


def sandal(face, w, h, rng):
    if face == "up":
        return [[SKIN_DARK if 1 <= x < w - 1 and y < h - 1 else SANDAL for x in range(w)] for y in range(h)]
    return [[shade(SANDAL, 0.85 + 0.2 * rng.random()) for _ in range(w)] for _ in range(h)]


PAINT = {
    "robe": robe, "torso": torso, "sash": sash, "head": head, "skin": skin, "straw": straw,
    "ribbon": noise(RIBBON, 0.15), "blade": blade, "tsuka": tsuka, "tsuba": tsuba, "saya": saya,
    "trouser": trouser, "sandal": sandal, "cuff": noise(ROBE_DARK, 0.15), "collar": noise(COLLAR, 0.08),
}


# ------------------------------------------------------------------ model
class Atlas:
    """Collects every face, then packs them onto the texture (tallest first) and paints them."""

    def __init__(self):
        self.px = [[(0, 0, 0, 0)] * W for _ in range(H)]
        self.rng = random.Random(7)
        self.todo = []

    def face(self, mat, face, w, h):
        f = {"uv": [0, 0], "uv_size": [w, h]}
        self.todo.append((mat, face, max(1, math.ceil(w - 1e-6)), max(1, math.ceil(h - 1e-6)), f))
        return f

    def pack(self):
        x = y = row = 0
        for mat, face, pw, ph, f in sorted(self.todo, key=lambda t: (-t[3], -t[2])):
            if x + pw > W:
                x, y, row = 0, y + row, 0
            if y + ph > H:
                raise ValueError("texture full")
            f["uv"] = [x, y]
            rows = PAINT[mat](face, pw, ph, self.rng)
            for j in range(ph):
                for i in range(pw):
                    self.px[y + j][x + i] = tuple(rows[j][i][:3]) + (255,)
            x += pw
            row = max(row, ph)
        self.used = y + row


FACE_SIZE = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}


def build_model(atlas):
    bones = []

    def bone(name, parent, pivot, cubes, rotation=None):
        b = {"name": name, "pivot": pivot, "cubes": []}
        if parent:
            b["parent"] = parent
        if rotation:
            b["rotation"] = rotation
        for origin, size, mat, *rest in cubes:
            skip = rest[0] if rest else ()
            uv = {}
            for f, (a, c) in FACE_SIZE.items():
                if f in skip:
                    continue
                if size[a] == 0 or size[c] == 0:
                    if not (f in ("north", "south") and size[2] == 0 or f in ("east", "west") and size[0] == 0
                            or f in ("up", "down") and size[1] == 0):
                        continue
                uv[f] = atlas.face(mat, f, max(size[a], 0.5), max(size[c], 0.5))
            b["cubes"].append({"origin": origin, "size": size, "uv": uv})
        bones.append(b)

    bone("root", None, [0, 0, 0], [])
    bone("waist", "root", [0, 12, 0], [])
    bone("body", "waist", [0, 12, 0], [
        ([-4, 13, -2], [8, 11, 4], "torso"),
        ([-4.5, 11, -2.5], [9, 2.5, 5], "sash"),
        ([-4.25, 22.5, -2.25], [8.5, 1.5, 4.5], "robe", ("down",)),  # shoulders of the robe
    ])
    bone("apron_front", "waist", [0, 11, -2.6], [([-3.5, 2, -2.6], [7, 9, 0], "robe")])
    bone("apron_back", "waist", [0, 11, 2.6], [([-3.5, 2, 2.6], [7, 9, 0], "robe")])
    bone("sash_tail", "waist", [3, 11.5, -2.6], [([2.5, 6.5, -2.7], [1.5, 5, 0], "sash")])
    bone("head", "body", [0, 24, 0], [([-4, 24, -4], [8, 8, 8], "head")])
    # The leaf hat: a shallow cone in thin rings, widest at the brim.
    hat = []
    half, y = 10.0, 30.0
    while half > 0.6:
        skip = () if half == 10.0 else ("down",)
        hat.append(([-half, y, -half], [2 * half, 0.5, 2 * half], "straw", skip))
        half, y = round(half - 0.75, 2), y + 0.5
    bone("hat", "head", [0, 30, 0], hat, rotation=[-6, 0, 0])
    bone("strap", "head", [0, 30, 0], [
        ([-4.3, 23.5, -1.5], [0, 6.5, 1], "ribbon"),
        ([4.3, 23.5, -1.5], [0, 6.5, 1], "ribbon"),
        ([-4.3, 23.4, -1.5], [8.6, 0, 1], "ribbon"),
    ])
    bone("ribbon_tail", "head", [3.5, 24, -1], [([3.6, 20, -1.2], [0, 4, 1], "ribbon")])
    for side, x0, px in (("right", -8, -5), ("left", 4, 5)):
        arm = f"{side}Arm"
        bone(arm, "body", [px, 22, 0], [
            ([x0, 15, -2], [4, 9, 4], "robe"),
            ([x0 - 0.5, 13, -2.5], [5, 3.5, 5], "robe", ("down",)),
            ([x0 - 0.25, 13.1, -2.25], [4.5, 0, 4.5], "cuff"),
            ([x0 + 0.5, 10, -1.5], [3, 3.5, 3], "skin"),
        ])
    # The katana in the right hand: wrapped grip, guard, and a long curved blade.
    bone("katana", "rightArm", [-6, 11.5, 0], [
        ([-6.5, 11, -2.5], [1, 1.2, 8], "tsuka"),
        ([-7.5, 10.1, -3], [3, 3, 0.5], "tsuba"),
        ([-6.35, 10.8, -4.5], [0.7, 1.6, 1.5], "tsuba"),
    ])
    bone("blade", "katana", [-6, 11.6, -4.5], [([-6.25, 10.9, -20], [0.5, 1.5, 15.5], "blade")])
    bone("blade_tip", "blade", [-6, 11.6, -20], [
        ([-6.25, 10.9, -33], [0.5, 1.5, 13], "blade"),
        ([-6.25, 11.4, -35], [0.5, 1, 2], "blade"),
    ], rotation=[-4, 0, 0])
    bone("saya", "waist", [4.6, 11.5, -1], [([4.1, 10.8, -6], [1, 1.4, 26], "saya")], rotation=[-24, -8, 0])
    for side, x0, px in (("right", -4, -2), ("left", 0, 2)):
        bone(f"{side}Leg", "root", [px, 12, 0], [
            ([x0 + 0.1, 1, -2], [3.8, 11, 4], "trouser"),
            ([x0 - 0.2, 4, -2.3], [4.4, 8, 4.6], "robe", ("up",)),
            ([x0 + 0.1, 0, -2.6], [3.8, 1, 4.6], "sandal"),
        ])
    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.mazacraft.savior", "texture_width": W, "texture_height": H,
                            "visible_bounds_width": 5, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.2, 0]},
            "bones": bones,
        }],
    }


def hat_geometry(model):
    """The leaf hat on its own, for players wearing it (same texture spots)."""
    bones = {b["name"]: b for b in model["minecraft:geometry"][0]["bones"]}
    hat = dict(bones["hat"])
    hat["parent"] = "head"
    strap = dict(bones["strap"])
    strap["parent"] = "head"
    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.mazacraft.leaf_hat", "texture_width": W, "texture_height": H,
                            "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.5, 0]},
            "bones": [{"name": "head", "pivot": [0, 24, 0]}, hat, strap],
        }],
    }


# ------------------------------------------------------------------ animations
POSES = ["idle", "walk", "ready", "slash1", "slash2", "slash3", "stance", "dash", "sweep", "guard", "stagger",
         "raise", "leap", "land", "kneel", "intro"]


def rot(x=0, y=0, z=0):
    return [x, y, z]


# Each pose: length (s), loop, and keyframes {time: {bone: rotation or ("pos", [x,y,z])}}.
READY = {"rightArm": rot(-48, 8, 0), "katana": rot(-12, 0, 0), "leftArm": rot(-18, 0, -8),
         "rightLeg": rot(-12, 0, 4), "leftLeg": rot(14, 0, -4), "body": rot(4, -8, 0), "head": rot(-2, 8, 0)}
KNEEL = {"waist": rot(18, 0, 0), "head": rot(22, 0, 0), "rightArm": rot(-58, 6, 0), "katana": rot(74, 0, 0),
         "leftArm": rot(-30, 0, -6), "rightLeg": rot(-86, 0, 6), "leftLeg": rot(70, 0, -4)}
KNEEL_POS = {"root": [0, -6, 0]}


def frames(*keys):
    """keys: (time, rotations{bone: [x,y,z]}, positions{bone: [x,y,z]})"""
    out = {}
    for t, rots, *pos in keys:
        for b, r in rots.items():
            out.setdefault(b, {}).setdefault("rotation", {})[f"{t:.2f}"] = r
        for b, p in (pos[0] if pos else {}).items():
            out.setdefault(b, {}).setdefault("position", {})[f"{t:.2f}"] = p
    # Every bone used anywhere starts and ends somewhere sensible.
    return out


def pose_animations():
    A = {}
    A["idle"] = {"loop": True, "animation_length": 4.0, "bones": {
        "rightArm": {"rotation": ["-34 + math.sin(q.anim_time * 90) * 2", 6, 0]},
        "katana": {"rotation": [22, 0, 0]},
        "leftArm": {"rotation": ["-6 - math.sin(q.anim_time * 90) * 2", 0, -4]},
        "body": {"rotation": ["math.sin(q.anim_time * 90) * 1", 0, 0]},
        "head": {"rotation": ["-math.sin(q.anim_time * 90) * 1", 0, 0]},
    }}
    A["walk"] = {"loop": True, "animation_length": 1.0, "bones": {
        "rightLeg": {"rotation": ["math.sin(q.anim_time * 360) * 32", 0, 0]},
        "leftLeg": {"rotation": ["-math.sin(q.anim_time * 360) * 32", 0, 0]},
        "rightArm": {"rotation": ["-30 - math.sin(q.anim_time * 360) * 12", 6, 0]},
        "katana": {"rotation": [36, 0, 0]},
        "leftArm": {"rotation": ["math.sin(q.anim_time * 360) * 26", 0, -4]},
        "body": {"rotation": [6, "math.sin(q.anim_time * 360) * 4", 0]},
        "root": {"position": [0, "math.abs(math.cos(q.anim_time * 360)) * 0.8", 0]},
    }}
    A["ready"] = {"loop": True, "animation_length": 2.0, "bones": {
        **{b: {"rotation": r} for b, r in READY.items()},
        "waist": {"rotation": ["3 + math.sin(q.anim_time * 180) * 1.5", 0, 0]},
        "root": {"position": [0, "-0.8 + math.sin(q.anim_time * 180) * 0.3", 0]},
    }}
    # Overhead cut: raise (0-0.35 s), strike (0.35-0.5), follow through.
    A["slash1"] = {"loop": "hold_on_last_frame", "animation_length": 0.6, "bones": frames(
        (0.0, READY),
        (0.35, {"rightArm": rot(-168, -10, 0), "katana": rot(-30, 0, 0), "body": rot(-8, 12, 0), "leftArm": rot(-60, 0, -10),
                "rightLeg": rot(-18, 0, 4), "leftLeg": rot(16, 0, -4), "head": rot(-6, 0, 0)}),
        (0.45, {"rightArm": rot(-28, 6, 0), "katana": rot(18, 0, 0), "body": rot(18, -10, 0), "leftArm": rot(-10, 0, -10),
                "rightLeg": rot(-30, 0, 4), "leftLeg": rot(24, 0, -4), "head": rot(4, 0, 0)}),
        (0.6, {"rightArm": rot(-24, 6, 0), "katana": rot(26, 0, 0), "body": rot(16, -10, 0), "leftArm": rot(-10, 0, -10),
               "rightLeg": rot(-30, 0, 4), "leftLeg": rot(24, 0, -4), "head": rot(4, 0, 0)}),
    )}
    # Sideways cut from right to left.
    A["slash2"] = {"loop": "hold_on_last_frame", "animation_length": 0.55, "bones": frames(
        (0.0, READY),
        (0.3, {"rightArm": rot(-88, 70, 0), "katana": rot(80, 10, 0), "body": rot(0, 38, 0), "leftArm": rot(-40, 0, -10),
               "rightLeg": rot(-10, 0, 6), "leftLeg": rot(10, 0, -6), "head": rot(0, -20, 0)}),
        (0.42, {"rightArm": rot(-88, -78, 0), "katana": rot(80, -10, 0), "body": rot(0, -40, 0), "leftArm": rot(-20, 0, -10),
                "rightLeg": rot(-20, 0, 6), "leftLeg": rot(18, 0, -6), "head": rot(0, 20, 0)}),
        (0.55, {"rightArm": rot(-80, -84, 0), "katana": rot(80, -10, 0), "body": rot(0, -42, 0), "leftArm": rot(-20, 0, -10),
                "rightLeg": rot(-20, 0, 6), "leftLeg": rot(18, 0, -6), "head": rot(0, 22, 0)}),
    )}
    # Rising finisher: low guard, then a big upward cut.
    A["slash3"] = {"loop": "hold_on_last_frame", "animation_length": 0.8, "bones": frames(
        (0.0, READY, {"root": [0, 0, 0]}),
        (0.5, {"rightArm": rot(10, 30, 0), "katana": rot(60, 0, 0), "body": rot(24, 20, 0), "leftArm": rot(-30, 0, -20),
               "rightLeg": rot(-40, 0, 6), "leftLeg": rot(30, 0, -6), "head": rot(-12, -10, 0), "waist": rot(10, 0, 0)},
         {"root": [0, -2.5, 0]}),
        (0.62, {"rightArm": rot(-178, -8, 0), "katana": rot(-20, 0, 0), "body": rot(-14, -8, 0), "leftArm": rot(-30, 0, -30),
                "rightLeg": rot(-10, 0, 4), "leftLeg": rot(10, 0, -4), "head": rot(-16, 0, 0), "waist": rot(-6, 0, 0)},
         {"root": [0, 1.5, 0]}),
        (0.8, {"rightArm": rot(-172, -8, 0), "katana": rot(-20, 0, 0), "body": rot(-10, -8, 0), "leftArm": rot(-24, 0, -30),
               "rightLeg": rot(-6, 0, 4), "leftLeg": rot(6, 0, -4), "head": rot(-12, 0, 0), "waist": rot(-4, 0, 0)},
         {"root": [0, 0, 0]}),
    )}
    # Iaido stance: crouched low, blade drawn back at the hip, ready to dash.
    STANCE = {"waist": rot(26, -20, 0), "body": rot(8, -10, 0), "head": rot(-26, 28, 0), "rightArm": rot(22, 40, 20),
              "katana": rot(130, 0, 0), "leftArm": rot(-70, -20, 0), "rightLeg": rot(-50, 10, 8),
              "leftLeg": rot(40, -10, -8)}
    A["stance"] = {"loop": "hold_on_last_frame", "animation_length": 0.3, "bones": frames(
        (0.0, READY, {"root": [0, 0, 0]}),
        (0.3, STANCE, {"root": [0, -3, 0]}),
    )}
    DASHED = {"waist": rot(30, 30, 0), "body": rot(0, 20, 0), "head": rot(-28, -30, 0), "rightArm": rot(-84, -96, 0),
              "katana": rot(80, -20, 0), "leftArm": rot(30, 0, -20), "rightLeg": rot(-60, 0, 8), "leftLeg": rot(50, 0, -8)}
    A["dash"] = {"loop": "hold_on_last_frame", "animation_length": 0.6, "bones": frames(
        (0.0, STANCE, {"root": [0, -3, 0]}),
        (0.08, DASHED, {"root": [0, -2, 0]}),
        (0.6, DASHED, {"root": [0, -1.5, 0]}),
    )}
    # Gale crescent: wind up across the body, then a huge flat sweep.
    A["sweep"] = {"loop": "hold_on_last_frame", "animation_length": 1.0, "bones": frames(
        (0.0, READY, {"root": [0, 0, 0]}),
        (0.65, {"rightArm": rot(-92, 96, 0), "katana": rot(80, 20, 0), "body": rot(6, 52, 0), "waist": rot(8, 10, 0),
                "leftArm": rot(-80, 30, 0), "rightLeg": rot(-20, 0, 10), "leftLeg": rot(20, 0, -10), "head": rot(0, -40, 0)},
         {"root": [0, -2, 0]}),
        (0.75, {"rightArm": rot(-92, -100, 0), "katana": rot(80, -20, 0), "body": rot(6, -56, 0), "waist": rot(8, -10, 0),
                "leftArm": rot(-20, 0, -40), "rightLeg": rot(-24, 0, 10), "leftLeg": rot(24, 0, -10), "head": rot(0, 40, 0)},
         {"root": [0, -2, 0]}),
        (1.0, {"rightArm": rot(-84, -104, 0), "katana": rot(80, -20, 0), "body": rot(4, -58, 0), "waist": rot(6, -10, 0),
               "leftArm": rot(-20, 0, -40), "rightLeg": rot(-24, 0, 10), "leftLeg": rot(24, 0, -10), "head": rot(0, 42, 0)},
         {"root": [0, -1.5, 0]}),
    )}
    # Counter stance: blade held flat in front of the face.
    GUARD = {"rightArm": rot(-96, -40, 0), "katana": rot(0, 0, 0), "leftArm": rot(-92, 40, 0), "body": rot(4, 0, 0),
             "head": rot(4, 0, 0), "rightLeg": rot(-16, 0, 8), "leftLeg": rot(16, 0, -8), "waist": rot(4, 0, 0)}
    A["guard"] = {"loop": True, "animation_length": 1.0, "bones": {
        **{b: {"rotation": r} for b, r in GUARD.items() if b != "katana"},
        "katana": {"rotation": [0, "-88 + math.sin(q.anim_time * 360) * 2", 0]},
        "root": {"position": [0, -1.5, 0]},
    }}
    A["stagger"] = {"loop": "hold_on_last_frame", "animation_length": 0.5, "bones": frames(
        (0.0, GUARD),
        (0.2, {"rightArm": rot(-20, 0, 40), "katana": rot(60, 0, 0), "leftArm": rot(-30, 0, -50), "body": rot(-18, 10, 0),
               "head": rot(-24, -10, 0), "rightLeg": rot(-24, 0, 6), "leftLeg": rot(18, 0, -6), "waist": rot(-10, 0, 0)}),
        (0.5, {"rightArm": rot(-10, 0, 30), "katana": rot(70, 0, 0), "leftArm": rot(-20, 0, -40), "body": rot(-14, 10, 0),
               "head": rot(-16, -10, 0), "rightLeg": rot(-24, 0, 6), "leftLeg": rot(18, 0, -6), "waist": rot(-8, 0, 0)}),
    )}
    RAISED = {"rightArm": rot(-180, 0, 6), "katana": rot(90, 0, 0), "leftArm": rot(-30, 0, -30), "body": rot(-8, 0, 0),
              "head": rot(-30, 0, 0), "rightLeg": rot(-6, 0, 6), "leftLeg": rot(6, 0, -6)}
    A["raise"] = {"loop": "hold_on_last_frame", "animation_length": 0.5, "bones": frames((0.0, READY), (0.5, RAISED))}
    A["leap"] = {"loop": "hold_on_last_frame", "animation_length": 0.4, "bones": frames(
        (0.0, READY),
        (0.4, {"rightArm": rot(-160, 0, 0), "katana": rot(-20, 0, 0), "leftArm": rot(-40, 0, -40), "body": rot(-6, 0, 0),
               "head": rot(-10, 0, 0), "rightLeg": rot(-70, 0, 4), "leftLeg": rot(-20, 0, -4), "waist": rot(-10, 0, 0)}),
    )}
    LANDED = {"rightArm": rot(-40, 0, 0), "katana": rot(70, 0, 0), "leftArm": rot(-20, 0, -30), "body": rot(30, 0, 0),
              "head": rot(-26, 0, 0), "rightLeg": rot(-70, 0, 8), "leftLeg": rot(40, 0, -8), "waist": rot(16, 0, 0)}
    A["land"] = {"loop": "hold_on_last_frame", "animation_length": 0.7, "bones": frames(
        (0.0, LANDED, {"root": [0, -4, 0]}),
        (0.4, LANDED, {"root": [0, -4, 0]}),
        (0.7, READY, {"root": [0, 0, 0]}),
    )}
    A["kneel"] = {"loop": "hold_on_last_frame", "animation_length": 1.2, "bones": frames(
        (0.0, READY, {"root": [0, 0, 0]}),
        (0.5, {**KNEEL, "head": rot(-10, 0, 0)}, {"root": [0, -3, 0]}),
        (1.2, KNEEL, KNEEL_POS),
    )}
    A["intro"] = {"loop": "hold_on_last_frame", "animation_length": 3.0, "bones": frames(
        (0.0, {**KNEEL, "rightArm": rot(-10, 0, 0), "katana": rot(80, 0, 0)}, KNEEL_POS),
        (1.2, {**KNEEL, "rightArm": rot(-10, 0, 0), "katana": rot(80, 0, 0), "head": rot(-20, 0, 0)}, KNEEL_POS),
        (2.0, RAISED, {"root": [0, 0, 0]}),
        (2.6, RAISED, {"root": [0, 0, 0]}),
        (3.0, READY, {"root": [0, 0, 0]}),
    )}
    out = {}
    for name, a in A.items():
        out[f"animation.mazacraft.savior.{name}"] = a
    # The storm tugs at his robe, ribbon and sash; the harder it blows, the more.
    wind = "(1 + q.property('mazacraft:storm'))"
    out["animation.mazacraft.savior.wind"] = {"loop": True, "bones": {
        "apron_front": {"rotation": [f"-math.abs(math.sin(q.life_time * 300)) * 6 * {wind} - 4 * {wind}", 0,
                                     f"math.sin(q.life_time * 410) * 2 * {wind}"]},
        "apron_back": {"rotation": [f"math.abs(math.sin(q.life_time * 330 + 40)) * 6 * {wind} + 4 * {wind}", 0, 0]},
        "sash_tail": {"rotation": [f"-10 * {wind} + math.sin(q.life_time * 600) * 8 * {wind}", 0,
                                   f"-6 * {wind} + math.sin(q.life_time * 500) * 6"]},
        "ribbon_tail": {"rotation": [f"-14 * {wind} + math.sin(q.life_time * 700) * 10 * {wind}", 0,
                                     f"-20 + math.sin(q.life_time * 520) * 8 * {wind}"]},
        "hat": {"rotation": [f"math.sin(q.life_time * 250) * 0.6 * {wind}", 0, f"math.sin(q.life_time * 180) * 0.5 * {wind}"]},
    }}
    return {"format_version": "1.8.0", "animations": out}


def animation_controller():
    states = {}
    for p in POSES:
        states[p] = {
            "animations": [p],
            "blend_transition": 0.12 if p not in ("dash", "slash1", "slash2", "slash3") else 0.05,
            "transitions": [{q: f"q.property('mazacraft:pose') == '{q}'"} for q in POSES if q != p],
        }
    # Start out idling (not in an empty state), so he always moves even
    # before his first pose reaches the client.
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.mazacraft.savior.pose": {"initial_state": "idle", "states": states}}}


def client_entity():
    anims = {p: f"animation.mazacraft.savior.{p}" for p in POSES}
    anims["wind"] = "animation.mazacraft.savior.wind"
    anims["pose"] = "controller.animation.mazacraft.savior.pose"
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {"description": {
            "identifier": "mazacraft:savior",
            "materials": {"default": "entity_emissive_alpha"},
            "textures": {"default": "textures/entity/mazacraft/savior",
                         "storm": "textures/entity/mazacraft/savior_storm"},
            "geometry": {"default": "geometry.mazacraft.savior"},
            "animations": anims,
            "scripts": {"animate": ["wind", "pose"]},
            "render_controllers": ["controller.render.mazacraft.savior"],
            "spawn_egg": {"base_color": "#2E5CA6", "overlay_color": "#D8C078"},
        }},
    }


def render_controller():
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.mazacraft.savior": {
        "arrays": {"textures": {"Array.skins": ["Texture.default", "Texture.storm"]}},
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": ["Array.skins[q.property('mazacraft:phase') == 3]"],
        "overlay_color": {"r": 1, "g": 1, "b": 1, "a": "q.property('mazacraft:glow')"},
    }}}


def attachable():
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": "mazacraft:leaf_hat",
        "materials": {"default": "armor", "enchanted": "armor_enchanted"},
        "textures": {"default": "textures/entity/mazacraft/savior", "enchanted": "textures/misc/enchanted_actor_glint"},
        "geometry": {"default": "geometry.mazacraft.leaf_hat"},
        "scripts": {"parent_setup": "variable.helmet_layer_visible = 0.0;"},
        "render_controllers": ["controller.render.armor"],
    }}}


# ------------------------------------------------------------------ particles
# One small atlas for all the storm particles (32 x 32):
#   rain streak (0,0 1x8), gust streak (2,0 8x1), leaf (0,8 4x4), petal (4,8 4x4),
#   glint (8,8 8x8), puff (16,0 8x8), ring (0,16 16x16), bolt (16,8 16x24 is too tall: see bolt texture)
def particle_atlas():
    px = [[(0, 0, 0, 0)] * 32 for _ in range(32)]

    def put(x, y, c):
        px[y][x] = c

    for y in range(8):  # rain streak, brighter at the head
        put(0, y, (210, 225, 245, 120 + y * 16))
    for x in range(8):  # gust streak
        put(2 + x, 0, (255, 255, 255, int(255 * math.sin(math.pi * (x + 0.5) / 8))))
        put(2 + x, 1, (255, 255, 255, int(140 * math.sin(math.pi * (x + 0.5) / 8))))
    leaf = ["..g.", ".gGg", "gGg.", ".g.."]
    petal = [".pp.", "pPPp", "pPp.", ".p.."]
    for y in range(4):
        for x in range(4):
            if leaf[y][x] != ".":
                put(x, 8 + y, (255, 255, 255, 255) if leaf[y][x] == "G" else (200, 200, 200, 255))
            if petal[y][x] != ".":
                put(4 + x, 8 + y, (255, 255, 255, 255) if petal[y][x] == "P" else (230, 230, 230, 255))
    for y in range(8):  # glint: a four-pointed star
        for x in range(8):
            dx, dy = abs(x - 3.5), abs(y - 3.5)
            a = max(0, 1 - min(dx, dy) * 0.9) * max(0, 1 - max(dx, dy) / 4)
            a = max(a, max(0, 1 - math.hypot(dx, dy) / 2.2))
            put(8 + x, 8 + y, (255, 255, 255, int(255 * min(1, a))))
    for y in range(8):  # puff
        for x in range(8):
            d = math.hypot(x - 3.5, y - 3.5) / 4
            put(16 + x, y, (255, 255, 255, int(200 * max(0, 1 - d) ** 1.5)))
    for y in range(16):  # ring
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            a = max(0, 1 - abs(d - 6.5) / 1.2)
            put(x, 16 + y, (255, 255, 255, int(255 * a)))
    for y in range(16):  # soft beam column (sun rays)
        for x in range(8):
            a = math.sin(math.pi * (x + 0.5) / 8) ** 2 * (1 - abs(y - 7.5) / 8)
            put(16 + x, 16 + y, (255, 255, 255, int(255 * a)))
    return 32, 32, px


def bolt_texture():
    """A jagged lightning bolt, 16 x 64."""
    rng = random.Random(5)
    px = [[(0, 0, 0, 0)] * 16 for _ in range(64)]
    x = 8.0
    for y in range(64):
        x += rng.choice([-1, 0, 0, 1]) * (1.5 if y % 7 == 0 else 0.6)
        x = max(3, min(12, x))
        for dx in range(-3, 4):
            xx = int(round(x)) + dx
            if 0 <= xx < 16:
                a = 255 if abs(dx) == 0 else (190 if abs(dx) == 1 else 60)
                c = (255, 255, 255) if abs(dx) <= 1 else (170, 200, 255)
                px[y][xx] = c + (a,)
        if y % 11 == 5:  # a little fork
            for k in range(5):
                xx = int(round(x)) + k * (1 if y % 2 else -1)
                yy = y + k
                if 0 <= xx < 16 and yy < 64:
                    px[yy][xx] = (210, 225, 255, 200)
    return 16, 64, px


def _particle(identifier, material, texture, components):
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": identifier,
                        "basic_render_parameters": {"material": material, "texture": texture}},
        "components": components}}


TEX = "textures/particle/mazacraft_storm"


def _uv(u, v, w, h, tw=32, th=32):
    return {"texture_width": tw, "texture_height": th, "uv": [u, v], "uv_size": [w, h]}


def particles():
    P = {}
    # Heavy rain around a player, blown by the wind (variable.wind_x / wind_z).
    P["storm_rain"] = _particle("mazacraft:storm_rain", "particles_blend", TEX, {
        "minecraft:emitter_rate_instant": {"num_particles": "variable.count"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_box": {"offset": [0, 9, 0], "half_dimensions": [14, 2, 14], "direction": [0, -1, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.9},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_initial_spin": {"rotation": 0},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0, 0]},
        "minecraft:particle_motion_parametric": {"relative_position": [
            "variable.wind_x * v.particle_age * 14", "-v.particle_age * 24", "variable.wind_z * v.particle_age * 14"]},
        "minecraft:particle_appearance_billboard": {
            "size": [0.035, 0.6], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "custom", "custom_direction": ["variable.wind_x * 14", -24, "variable.wind_z * 14"]},
            "uv": _uv(0, 0, 1, 8)},
        "minecraft:particle_expire_if_in_blocks": ["minecraft:water"],
        "minecraft:particle_motion_collision": {"collision_radius": 0.05, "expire_on_contact": True},
        "minecraft:particle_appearance_tinting": {"color": [0.78, 0.84, 0.95, 0.75]},
    })
    # Gust streaks racing past along the wind.
    P["gale_streak"] = _particle("mazacraft:gale_streak", "particles_blend", TEX, {
        "minecraft:emitter_rate_instant": {"num_particles": "variable.count"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_box": {"offset": [0, 2.5, 0], "half_dimensions": [12, 3, 12]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "0.35 + v.particle_random_1 * 0.3"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_motion_parametric": {"relative_position": [
            "variable.wind_x * v.particle_age * 26", "math.sin(v.particle_age * 400) * 0.15",
            "variable.wind_z * v.particle_age * 26"]},
        "minecraft:particle_appearance_billboard": {
            "size": [1.6, 0.05], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "custom", "custom_direction": ["variable.wind_x", 0, "variable.wind_z"]},
            "uv": _uv(2, 0, 8, 2)},
        "minecraft:particle_appearance_tinting": {
            "color": [1, 1, 1, "0.55 * math.sin(180 * v.particle_age / v.particle_lifetime)"]},
    })
    # Leaves (or petals, with variable.petal = 1) tumbling in the wind.
    P["storm_leaf"] = _particle("mazacraft:storm_leaf", "particles_alpha", TEX, {
        "minecraft:emitter_rate_instant": {"num_particles": "variable.count"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_box": {"offset": [0, "variable.height ?? 2", 0],
                                        "half_dimensions": ["variable.spread ?? 10", 2, "variable.spread ?? 10"]},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_lifetime_expression": {"max_lifetime": "1.5 + v.particle_random_1"},
        "minecraft:particle_initial_spin": {"rotation": "v.particle_random_2 * 360", "rotation_rate": "200 + v.particle_random_3 * 400"},
        "minecraft:particle_motion_parametric": {"relative_position": [
            "variable.wind_x * v.particle_age * 9 + math.sin(v.particle_age * 300 + v.particle_random_4 * 360) * 0.6",
            "(variable.rise ?? -0.6) * v.particle_age + math.sin(v.particle_age * 200) * 0.5",
            "variable.wind_z * v.particle_age * 9 + math.cos(v.particle_age * 260) * 0.6"]},
        "minecraft:particle_appearance_billboard": {
            "size": [0.09, 0.09], "facing_camera_mode": "rotate_xyz",
            "uv": {"texture_width": 32, "texture_height": 32, "uv": ["(variable.petal ?? 0) * 4", 8], "uv_size": [4, 4]}},
        "minecraft:particle_appearance_tinting": {"color": {
            "interpolant": "variable.petal ?? 0", "gradient": {
                "0.0": [0.36 + 0.2 * 0, 0.55, 0.2, 1], "1.0": [1.0, 0.72, 0.84, 1]}}},
    })
    # A star glint (blade flashes before an attack); tinted by variable.color.
    P["blade_glint"] = _particle("mazacraft:blade_glint", "particles_add", TEX, {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"offset": [0, 0, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.35},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_initial_spin": {"rotation": 0, "rotation_rate": 220},
        "minecraft:particle_appearance_billboard": {
            "size": ["(variable.size ?? 0.6) * math.sin(180 * v.particle_age / v.particle_lifetime)",
                     "(variable.size ?? 0.6) * math.sin(180 * v.particle_age / v.particle_lifetime)"],
            "facing_camera_mode": "rotate_xyz", "uv": _uv(8, 8, 8, 8)},
        "minecraft:particle_appearance_tinting": {"color": ["variable.color.r ?? 1", "variable.color.g ?? 1",
                                                            "variable.color.b ?? 1", 1]},
    })
    # One bright cut mark: script draws a slash as a row of these.
    P["slash_trail"] = _particle("mazacraft:slash_trail", "particles_add", TEX, {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"offset": [0, 0, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.3"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_appearance_billboard": {
            "size": ["(variable.size ?? 0.5) * (1 - v.particle_age / v.particle_lifetime)", "variable.size ?? 0.5"],
            "facing_camera_mode": "lookat_xyz", "uv": _uv(16, 0, 8, 8)},
        "minecraft:particle_appearance_tinting": {"color": [0.8, 0.9, 1, "1 - v.particle_age / v.particle_lifetime"]},
    })
    # A puff of wind (the travelling crescent waves, gusts).
    P["gale_puff"] = _particle("mazacraft:gale_puff", "particles_blend", TEX, {
        "minecraft:emitter_rate_instant": {"num_particles": "variable.count ?? 2"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_sphere": {"radius": 0.3, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "0.3 + v.particle_random_1 * 0.25"},
        "minecraft:particle_initial_speed": "variable.speed ?? 1",
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2},
        "minecraft:particle_appearance_billboard": {
            "size": ["0.35 + v.particle_age", "0.35 + v.particle_age"], "facing_camera_mode": "lookat_xyz",
            "uv": _uv(16, 0, 8, 8)},
        "minecraft:particle_appearance_tinting": {"color": [0.86, 0.93, 1, "0.6 * (1 - v.particle_age / v.particle_lifetime)"]},
    })
    # Warning ring on the ground (lightning marks, landing spots); variable.radius.
    P["storm_ring"] = _particle("mazacraft:storm_ring", "particles_add", TEX, {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"offset": [0, 0.08, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life ?? 0.3"},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_appearance_billboard": {
            "size": ["variable.radius ?? 2", "variable.radius ?? 2"], "facing_camera_mode": "direction_y",
            "direction": {"mode": "custom", "custom_direction": [0, 1, 0]}, "uv": _uv(0, 16, 16, 16)},
        "minecraft:particle_appearance_tinting": {"color": [0.7, 0.85, 1, "0.9 * (1 - v.particle_age / v.particle_lifetime)"]},
    })
    # A lightning bolt striking down; tall billboard turning to face the camera.
    P["storm_bolt"] = _particle("mazacraft:storm_bolt", "particles_add", "textures/particle/mazacraft_bolt", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"offset": [0, "(variable.height ?? 30) / 2", 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.35},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_appearance_billboard": {
            "size": [1.6, "(variable.height ?? 30) / 2"], "facing_camera_mode": "lookat_y",
            "uv": {"texture_width": 16, "texture_height": 64, "flipbook": {
                "base_UV": [0, 0], "size_UV": [16, 64], "step_UV": [0, 0], "max_frame": 1}}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, "v.particle_age < 0.12 ? 1 : 1 - (v.particle_age - 0.12) / 0.23"]},
        "minecraft:particle_appearance_lighting": {},
    })
    # Golden sun rays through the parting clouds (death).
    P["sun_ray"] = _particle("mazacraft:sun_ray", "particles_add", TEX, {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"offset": [0, 12, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 2.5},
        "minecraft:particle_initial_speed": 0,
        "minecraft:particle_appearance_billboard": {"size": [1.2, 12], "facing_camera_mode": "lookat_y", "uv": _uv(16, 16, 8, 16)},
        "minecraft:particle_appearance_tinting": {"color": [1, 0.88, 0.55, "0.45 * math.sin(180 * v.particle_age / v.particle_lifetime)"]},
    })
    # The lantern floating up during the summoning.
    P["lantern_glow"] = _particle("mazacraft:lantern_glow", "particles_add", TEX, {
        "minecraft:emitter_rate_instant": {"num_particles": 3},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_sphere": {"radius": 0.25, "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.6},
        "minecraft:particle_initial_speed": 0.2,
        "minecraft:particle_appearance_billboard": {"size": [0.3, 0.3], "facing_camera_mode": "lookat_xyz", "uv": _uv(16, 0, 8, 8)},
        "minecraft:particle_appearance_tinting": {"color": [1, 0.6, 0.45, "0.8 * (1 - v.particle_age / v.particle_lifetime)"]},
    })
    return P


def fog():
    return {"format_version": "1.16.100", "minecraft:fog_settings": {
        "description": {"identifier": "mazacraft:savior_storm"},
        "distance": {
            "air": {"fog_start": 10, "fog_end": 72, "fog_color": "#3E4754", "render_distance_type": "fixed"},
            "weather": {"fog_start": 6, "fog_end": 56, "fog_color": "#363E4A", "render_distance_type": "fixed"},
        },
    }}


# ------------------------------------------------------------------ item icons
def icon(rows, pal):
    return 16, 16, [[pal[c] + (255,) if c != "." else (0, 0, 0, 0) for c in r] for r in rows]


def katana_icon():
    rows = [
        "..............ee",
        ".............esE",
        "............esE.",
        "...........esE..",
        "..........esE...",
        ".........esE....",
        "........esE.....",
        ".......esE......",
        "......esE.......",
        "...g.esE........",
        "....gsE.........",
        "....wgg.........",
        "...wkw..........",
        "..wkw...........",
        ".kwk............",
        "ok..............",
    ]
    pal = {"e": STEEL_DARK, "s": STEEL, "E": EDGE, "g": GOLD, "w": RAY, "k": WRAP, "o": GOLD}
    return icon(rows, pal)


def hat_icon():
    rows = [
        "................",
        "................",
        "................",
        ".......aa.......",
        "......aAAa......",
        ".....aAaAAa.....",
        "....aAAaAAAa....",
        "...aAAAaAAAAa...",
        "..aAAaAAAaAAAa..",
        ".aAAAaAAAAaAAAa.",
        "abbbbbbbbbbbbbba",
        ".dddrdddddrddd..",
        "....r.....r.....",
        ".....r...r......",
        "......rrr.......",
        "................",
    ]
    pal = {"a": STRAW_LINE, "A": STRAW, "b": STRAW_DARK, "d": shade(STRAW_DARK, 0.75), "r": RIBBON}
    return icon(rows, pal)


def lantern_icon():
    rows = [
        ".......kk.......",
        ".......kk.......",
        ".....gggggg.....",
        "....pPPPPPPp....",
        "...pPPyYYPPPp...",
        "..pPPyYYYYPPPp..",
        "..pPPyYYYYPPPp..",
        "..pPPPyYYPPPPp..",
        "..pPPPPPPPPPPp..",
        "...pPPPPPPPPp...",
        "....pPPPPPPp....",
        ".....gggggg.....",
        ".......rr.......",
        "......r..r......",
        "......r..r......",
        "................",
    ]
    pal = {"k": (60, 40, 20), "g": GOLD, "p": (178, 60, 86), "P": (232, 108, 140), "y": (255, 214, 120),
           "Y": (255, 246, 200), "r": RIBBON}
    return icon(rows, pal)


# ------------------------------------------------------------------ write
def write_all(rp, png):
    def dump(rel, obj):
        p = rp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2) + "\n")

    def image(rel, wh_px):
        p = rp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(png(*wh_px))

    atlas = Atlas()
    model = build_model(atlas)
    atlas.pack()
    dump("models/entity/savior.geo.json", model)
    dump("models/entity/leaf_hat.geo.json", hat_geometry(model))
    image("textures/entity/mazacraft/savior.png", (W, H, atlas.px))
    image("textures/entity/mazacraft/savior_storm.png", (W, H, storm_pixels(atlas, model)))
    dump("animations/savior.animation.json", pose_animations())
    dump("animation_controllers/savior.animation_controllers.json", animation_controller())
    dump("entity/savior.entity.json", client_entity())
    dump("render_controllers/savior.render_controllers.json", render_controller())
    dump("attachables/leaf_hat.json", attachable())
    for name, p in particles().items():
        dump(f"particles/{name}.json", p)
    image("textures/particle/mazacraft_storm.png", particle_atlas())
    image("textures/particle/mazacraft_bolt.png", bolt_texture())
    dump("fogs/savior_storm.json", fog())

    items = json.loads((rp / "textures/item_texture.json").read_text())
    for name, data in (("savior_katana", katana_icon()), ("leaf_hat", hat_icon()), ("lotus_lantern", lantern_icon())):
        image(f"textures/items/mazacraft/{name}.png", data)
        items["texture_data"][f"mazacraft_{name}"] = {"textures": f"textures/items/mazacraft/{name}"}
    dump("textures/item_texture.json", items)

    names = {
        "entity.mazacraft:savior.name": "Savior",
        "item.spawn_egg.entity.mazacraft:savior.name": "Savior Spawn Egg",
        "item.mazacraft:lotus_lantern.name": "Lotus Lantern",
        "item.mazacraft:savior_katana.name": "Savior's Katana",
        "item.mazacraft:leaf_hat.name": "Leaf Hat",
    }
    lang = rp / "texts/en_US.lang"
    lines = [l for l in lang.read_text().splitlines() if l.split("=")[0] not in names]
    lang.write_text("\n".join(lines + [f"{k}={v}" for k, v in names.items()]) + "\n")


def storm_pixels(atlas, model):
    """Phase three skin: the blade glows (emissive through alpha 0) and so do his eyes."""
    px = [list(r) for r in atlas.px]
    bones = {b["name"]: b for b in model["minecraft:geometry"][0]["bones"]}
    for name in ("blade", "blade_tip"):
        for cube in bones[name]["cubes"]:
            for f in cube["uv"].values():
                u, v = f["uv"]
                w, h = math.ceil(f["uv_size"][0]), math.ceil(f["uv_size"][1])
                for y in range(v, v + h):
                    for x in range(u, u + w):
                        r, g, b, _ = px[y][x]
                        px[y][x] = mix((r, g, b), (150, 210, 255), 0.55) + (0,)
    head = bones["head"]["cubes"][0]["uv"]["north"]
    u, v = head["uv"]
    for x in (2, 5):
        px[v + 4][u + x] = (120, 200, 255, 0)
    return px
