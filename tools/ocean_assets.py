"""V13 ocean life: three real prehistoric sea animals, each acting the way the
fossils say it lived.

* Endoceras: a giant Ordovician nautiloid. A shell like a straight cone, up to
  five blocks long, with the soft body and ten ringed tentacles at the open
  end. It hangs level just above the sea floor (its shell was ballasted at the
  tip), creeps forward slowly, seizes prey in its tentacles and bites with its
  beak, and when threatened it shoots backwards, shell first, by jet.
* Tully Monster (Tullimonstrum): a soft yellow swimmer from muddy coastal
  water. Its eyes sit on the ends of a bar across its back, and it probes the
  mud with a long trunk tipped with a toothed claw.
* Dinomischus: a Cambrian filter feeder. A cup of bracts on a long stalk,
  anchored in the sea floor in little meadows. It never moves: it opens its
  bracts to feed, and snaps them shut when anything comes near.

Called from build.py. Models face -Z. 16 model units = 1 block.
"""
import json
import math

from mobkit import Atlas, Model, icon, mix, noise, shade

# ====================================================================== endoceras
SHELL = (176, 84, 52)
SHELL_D = (122, 50, 34)
SHELL_L = (232, 168, 128)
FLESH = (196, 82, 62)
FLESH_D = (138, 44, 40)
FLESH_L = (232, 150, 120)
TENT = (214, 96, 58)
TENT_L = (244, 168, 120)
EYE = (236, 222, 170)
PUPIL = (40, 26, 22)


def _shell(tone):
    """Growth bands round the shell, with pale streaks along it (like the reference)."""
    base = mix(SHELL, SHELL_D, tone)

    def paint(face, w, h, rng):
        rows = []
        for j in range(h):
            row = []
            for i in range(w):
                # Bands run round the shell: they change along the shell's length,
                # which is the face's width on the sides and its height on top/bottom.
                along = i if face in ("east", "west") else j
                c = base
                if along % 3 == 0:
                    c = shade(base, 0.78)
                if face in ("east", "west") and j in (1, 2) and along % 3 != 0:
                    c = mix(c, SHELL_L, 0.55)  # the light streak along the flank
                if face == "up" and i in (w // 2 - 1, w // 2) and along % 3 != 0:
                    c = mix(c, SHELL_L, 0.45)
                if face == "down":
                    c = shade(c, 0.85)
                row.append(shade(c, 0.93 + 0.12 * rng.random()))
            rows.append(row)
        return rows
    return paint


def _aperture(face, w, h, rng):
    rows = _shell(0)(face, w, h, rng)
    if face == "north":  # the open end: dark inside a pale lip
        for j in range(h):
            for i in range(w):
                lip = i in (0, w - 1) or j in (0, h - 1)
                rows[j][i] = shade(SHELL_L if lip else (60, 24, 20), 0.95 + 0.08 * rng.random())
    return rows


def _flesh(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            r = rng.random()
            c = FLESH_L if r < 0.12 else FLESH_D if r < 0.3 else FLESH
            row.append(shade(c, 0.92 + 0.12 * rng.random()))
        rows.append(row)
    return rows


def _hood(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            c = FLESH_D if rng.random() < 0.5 else shade(FLESH_D, 0.8)
            if rng.random() < 0.08:
                c = FLESH_L
            row.append(c)
        rows.append(row)
    return rows


def _eye(face, w, h, rng):
    rows = [[shade(EYE, 0.95 + 0.08 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face in ("east", "west") and w >= 3 and h >= 3:
        cx, cy = w // 2, h // 2
        rows[cy][cx] = PUPIL           # the pinhole eye, with a Y-shaped slit
        rows[cy - 1][cx - 1] = rows[cy - 1][(cx + 1) % w] = PUPIL
        if cy + 1 < h:
            rows[cy + 1][cx] = shade(PUPIL, 1.4)
    return rows


def _tentacle(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            along = i if face in ("east", "west") else j
            c = TENT_L if along % 3 == 1 else TENT
            if face == "down":
                c = mix(c, TENT_L, 0.4)
            row.append(shade(c, 0.93 + 0.1 * rng.random()))
        rows.append(row)
    return rows


ENDO_PAINT = {
    "shell0": _shell(0.0), "shell1": _shell(0.2), "shell2": _shell(0.4), "shell3": _shell(0.6),
    "aperture": _aperture, "flesh": _flesh, "hood": _hood, "eye": _eye, "tentacle": _tentacle,
    "siphon": noise(FLESH_D, 0.2), "beak": noise((40, 30, 26), 0.2),
}

ENDO_AXIS = 8.0          # height of the shell's axis
ENDO_FRONT = -12.0       # z of the shell's open end
ENDO_APEX = 58.0         # z of its tip
ENDO_TENTACLES = 10
ENDO_SEGS = 12


def endo_radius(t):
    """Shell radius at t (0 = open end, 1 = tip): a long, slightly bowed cone."""
    return 0.8 + 6.4 * (1 - t) ** 1.15


def endo_tentacle_roots():
    out = []
    for i in range(ENDO_TENTACLES):
        a = math.radians(90 + i * 360 / ENDO_TENTACLES)
        out.append((i, a, 3.8 * math.cos(a), ENDO_AXIS + 3.2 * math.sin(a)))
    return out


def endoceras_model():
    atlas = Atlas(128, 128, ENDO_PAINT, seed=13)
    m = Model(atlas)
    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, ENDO_AXIS, 0])
    # The shell: a long cone, each slice a cross of two boxes so it reads round.
    cubes = []
    seg = (ENDO_APEX - ENDO_FRONT) / ENDO_SEGS
    for k in range(ENDO_SEGS):
        r = endo_radius((k + 0.5) / ENDO_SEGS)
        z0 = ENDO_FRONT + k * seg
        mat = "aperture" if k == 0 else f"shell{min(3, k * 4 // ENDO_SEGS)}"
        if k == 0:
            r += 0.5
        q = r * 0.72
        cubes.append(([-r, ENDO_AXIS - q, z0], [2 * r, 2 * q, seg], mat))
        cubes.append(([-q, ENDO_AXIS - r, z0], [2 * q, 2 * r, seg], mat, ("north",) if k else ()))
    m.bone("shell", "body", [0, ENDO_AXIS, 0], cubes)
    # The soft body at the open end: a fleshy head under a leathery hood, big eyes.
    m.bone("head", "body", [0, ENDO_AXIS, ENDO_FRONT], [
        ([-5, ENDO_AXIS - 4.5, ENDO_FRONT - 6], [10, 9, 7], "flesh"),
        ([-5.5, ENDO_AXIS + 3.5, ENDO_FRONT - 7], [11, 2.5, 8], "hood"),
        ([5, ENDO_AXIS - 0.5, ENDO_FRONT - 5], [0.8, 3.5, 3.5], "eye"),
        ([-5.8, ENDO_AXIS - 0.5, ENDO_FRONT - 5], [0.8, 3.5, 3.5], "eye"),
        ([-1.5, ENDO_AXIS - 1.5, ENDO_FRONT - 7.2], [3, 2.5, 1.5], "beak"),
    ])
    # The siphon (hyponome) under the head: it jets water forward to drive the
    # animal backwards.
    m.bone("siphon", "head", [0, ENDO_AXIS - 4, ENDO_FRONT - 2], [
        ([-1.5, ENDO_AXIS - 6.5, ENDO_FRONT - 7], [3, 2.5, 5.5], "siphon"),
    ])
    # Ten ringed tentacles in a ring round the mouth, three joints each.
    zf = ENDO_FRONT - 6
    for i, a, x, y in endo_tentacle_roots():
        out_x, out_y = math.cos(a), math.sin(a)
        rest = [round(-out_y * 14, 1), round(out_x * 14, 1), 0]
        m.bone(f"t{i}a", "head", [x, y, zf], [([x - 0.75, y - 0.75, zf - 9], [1.5, 1.5, 9], "tentacle")], rotation=rest)
        m.bone(f"t{i}b", f"t{i}a", [x, y, zf - 9], [([x - 0.6, y - 0.6, zf - 17], [1.2, 1.2, 8], "tentacle")])
        m.bone(f"t{i}c", f"t{i}b", [x, y, zf - 17], [([x - 0.45, y - 0.45, zf - 23], [0.9, 0.9, 6], "tentacle")])
    geo = m.geometry("geometry.mazacraft.endoceras", visible=(7, 3, 0.5))
    atlas.pack()
    return geo, atlas


# ====================================================================== tully monster
TULLY = (222, 192, 52)
TULLY_D = (124, 116, 86)
TULLY_L = (246, 226, 120)
TULLY_EYE = (24, 22, 20)


def _tully(face, w, h, rng, spots=False):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            c = TULLY
            if face == "down":
                c = TULLY_L
            elif rng.random() < (0.42 if face == "up" else 0.3):
                c = mix(TULLY, TULLY_D, 0.55 + 0.3 * rng.random())  # the grey mottling
            if face in ("east", "west") and j == h - 1:
                c = mix(c, TULLY_L, 0.6)
            row.append(shade(c, 0.94 + 0.1 * rng.random()))
        rows.append(row)
    if spots and face in ("east", "west") and h >= 3:
        y = h // 2
        for i in range(1, w - 1, 2):  # the row of dark segment pouches along its side
            rows[y][i] = shade(TULLY_D, 0.5)
    return rows


def _tully_eye(face, w, h, rng):
    rows = [[shade(TULLY_EYE, 0.9 + 0.2 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face in ("north", "up"):
        rows[0][0] = (236, 236, 224)  # a glint
    return rows


def _jaw(face, w, h, rng):
    rows = _tully(face, w, h, rng)
    if face in ("up", "down", "east", "west"):
        for j in range(h):
            for i in range(w):
                if (face in ("east", "west") and (i + j) % 2 == 0 and (j == 0 or j == h - 1)) or \
                   (face in ("up", "down") and i % 2 == 0 and j % 2 == 0):
                    rows[j][i] = (244, 240, 228)  # tiny teeth
    return rows


def _fin(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            c = mix(TULLY, TULLY_D, 0.25 + 0.35 * rng.random())
            if j == 0 or i == 0:
                c = TULLY_L
            row.append(c + (230,))
        rows.append(row)
    return rows


TULLY_PAINT = {
    "skin": _tully, "side": lambda f, w, h, r: _tully(f, w, h, r, spots=True),
    "eye": _tully_eye, "bar": noise(TULLY_D, 0.2), "trunk": noise(mix(TULLY, TULLY_D, 0.3), 0.15),
    "jaw": _jaw, "fin": _fin,
}


def tully_model():
    atlas = Atlas(64, 64, TULLY_PAINT, seed=29)
    m = Model(atlas)
    y = 3.0  # body axis
    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, y, 0], [
        ([-2.75, y - 2.25, -1], [5.5, 4.5, 6], "side"),
    ])
    m.bone("front", "body", [0, y, -1], [
        ([-2.1, y - 1.75, -5], [4.2, 3.5, 4], "side"),
        ([-1.3, y - 1.1, -7], [2.6, 2.2, 2], "skin"),
    ])
    # The famous eye bar, standing across its back, an eye on each end.
    m.bone("eyebar", "body", [0, y + 2.25, -0.5], [
        ([-6.2, y + 2.6, -0.9], [12.4, 0.7, 0.7], "bar"),
        ([-7.4, y + 2.15, -1.4], [1.6, 1.6, 1.6], "eye"),
        ([5.8, y + 2.15, -1.4], [1.6, 1.6, 1.6], "eye"),
    ])
    # The trunk (proboscis), two joints, ending in a claw lined with teeth.
    m.bone("trunk", "front", [0, y - 0.3, -7], [([-0.5, y - 0.8, -14], [1, 1, 7], "trunk")], rotation=[6, 0, 0])
    m.bone("trunk2", "trunk", [0, y - 0.3, -14], [([-0.45, y - 0.75, -19], [0.9, 0.9, 5], "trunk")], rotation=[10, 0, 0])
    m.bone("jaw_u", "trunk2", [0, y - 0.15, -19], [([-0.8, y - 0.2, -22], [1.6, 0.7, 3], "jaw")], rotation=[-8, 0, 0])
    m.bone("jaw_l", "trunk2", [0, y - 0.45, -19], [([-0.8, y - 1.15, -22], [1.6, 0.7, 3], "jaw")], rotation=[8, 0, 0])
    # The tail, in two parts, ending in a rhomboid fin above and below and
    # little side fins.
    m.bone("tail", "body", [0, y, 5], [([-2, y - 1.75, 5], [4, 3.5, 4], "skin")])
    m.bone("tail2", "tail", [0, y, 9], [
        ([-1.2, y - 1.2, 9], [2.4, 2.4, 3], "skin"),
        ([0, y + 1, 9.5], [0, 3.2, 4], "fin"),
        ([0, y - 4.2, 9.5], [0, 3.2, 4], "fin"),
        ([-4, y, 10.5], [8, 0, 2.5], "fin"),
    ])
    geo = m.geometry("geometry.mazacraft.tully_monster", visible=(2, 1, 0.3))
    atlas.pack()
    return geo, atlas


# ====================================================================== dinomischus
STALK = (214, 196, 160)
STALK_D = (160, 140, 108)
CALYX = (128, 120, 72)
CALYX_D = (86, 74, 44)
BRACT = (164, 62, 42)
BRACT_D = (98, 34, 26)
BRACT_L = (226, 156, 108)
DISC = (224, 186, 96)


def _stalk(face, w, h, rng):
    return [[shade(STALK if (j + i) % 5 else STALK_D, 0.92 + 0.1 * rng.random()) for i in range(w)] for j in range(h)]


def _calyx(face, w, h, rng):
    # A woven, scaly cup.
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            c = CALYX_D if (i + j) % 3 == 0 or (i - j) % 3 == 0 else CALYX
            row.append(shade(c, 0.9 + 0.15 * rng.random()))
        rows.append(row)
    return rows


def _bract(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            if face in ("north", "south"):
                c = BRACT_D if i % 2 == 0 else BRACT  # ribbed
                if j >= h - 1:
                    c = BRACT_L
                if j <= 1:
                    c = mix(c, (220, 170, 90), 0.4)
            else:
                c = BRACT_D
            row.append(shade(c, 0.92 + 0.12 * rng.random()))
        rows.append(row)
    return rows


def _disc(face, w, h, rng):
    rows = [[shade(DISC, 0.9 + 0.15 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face == "up" and w >= 4 and h >= 4:
        rows[h // 2][w // 2] = (90, 50, 30)       # mouth
        rows[h // 2 - 1][w // 2 - 1] = (120, 70, 40)  # and anus, both in the cup
    return rows


DINO_PAINT = {"stalk": _stalk, "holdfast": noise((120, 104, 80), 0.3), "calyx": _calyx,
              "bract": _bract, "disc": _disc}
DINO_BRACTS = 14
DINO_RIM = 21.0  # height of the cup's rim
DINO_R = 2.6     # its radius


def dinomischus_model():
    atlas = Atlas(64, 64, DINO_PAINT, seed=31)
    m = Model(atlas)
    m.bone("root", None, [0, 0, 0], [([-1.5, 0, -1.5], [3, 0.75, 3], "holdfast")])
    m.bone("stalk", "root", [0, 0.5, 0], [([-0.6, 0.5, -0.6], [1.2, 9, 1.2], "stalk")])
    m.bone("stalk2", "stalk", [0, 9.5, 0], [([-0.55, 9.5, -0.55], [1.1, 7, 1.1], "stalk")])
    top = 16.5
    m.bone("cup", "stalk2", [0, top, 0], [
        ([-1.5, top, -1.5], [3, 1.5, 3], "calyx"),
        ([-2.2, top + 1.5, -2.2], [4.4, 1.5, 4.4], "calyx"),
        ([-2.8, top + 3, -2.8], [5.6, 1.5, 5.6], "calyx"),
        ([-2.5, top + 4.45, -2.5], [5, 0.1, 5], "disc"),
    ])
    for i in range(DINO_BRACTS):
        yaw = round(i * 360 / DINO_BRACTS, 2)
        m.bone(f"ring{i}", "cup", [0, DINO_RIM, 0], rotation=[0, yaw, 0])
        m.bone(f"bract{i}", f"ring{i}", [0, DINO_RIM, -DINO_R], [
            ([-0.8, DINO_RIM, -DINO_R - 0.4], [1.6, 5, 0.4], "bract"),
        ], rotation=[DINO_OPEN, 0, 0])
    geo = m.geometry("geometry.mazacraft.dinomischus", visible=(1.5, 2, 0.75))
    atlas.pack()
    return geo, atlas


DINO_OPEN = 48     # bract tilt when feeding (outwards)
DINO_SHUT = -22    # when closed (folded in over the cup)


# ====================================================================== animations
T = "q.life_time"


def _splay(i, amount):
    """Rotation that opens tentacle i away from the mouth (negative closes it)."""
    _, a, _, _ = endo_tentacle_roots()[i]
    return -math.sin(a), math.cos(a), amount


def _tent(i, k, extra_x="0", extra_y="0"):
    dx, dy, _ = _splay(i, 0)
    return [f"{dx:.3f} * ({k}) + {extra_x}", f"{dy:.3f} * ({k}) + {extra_y}", 0]


def endoceras_animations():
    A = {}
    speed = "math.min(q.modified_move_speed * 8, 1)"
    drift = {"body": {"position": [0, f"math.sin({T} * 40) * 0.4", 0]},
             "siphon": {"rotation": [f"math.sin({T} * 120) * 4", 0, 0]}}
    for i in range(ENDO_TENTACLES):
        ph = i * 47
        drift[f"t{i}a"] = {"rotation": _tent(i, f"math.sin({T} * 70 + {ph}) * 6 - {speed} * 10", "4")}
        drift[f"t{i}b"] = {"rotation": [f"math.sin({T} * 80 + {ph + 40}) * 10 + 8", f"math.cos({T} * 65 + {i * 31}) * 8", 0]}
        drift[f"t{i}c"] = {"rotation": [f"math.sin({T} * 90 + {ph + 80}) * 14 + 10", f"math.cos({T} * 75 + {i * 31 + 50}) * 10", 0]}
    A["drift"] = {"loop": True, "bones": drift}

    # The strike: tentacles flare wide, then the whole crown lunges and closes.
    strike = {"head": {"position": {"0.0": [0, 0, 0], "0.15": [0, 0, 1], "0.35": [0, 0, -3], "0.5": [0, 0, -2]}}}
    for i in range(ENDO_TENTACLES):
        dx, dy, _ = _splay(i, 0)
        strike[f"t{i}a"] = {"rotation": {"0.0": [0, 0, 0], "0.15": [round(dx * 32, 2), round(dy * 32, 2), 0],
                                         "0.35": [round(-dx * 14, 2), round(-dy * 14, 2), 0],
                                         "0.5": [round(-dx * 12, 2), round(-dy * 12, 2), 0]}}
    A["strike"] = {"animation_length": 0.5, "loop": "hold_on_last_frame", "bones": strike}

    # Holding prey: tentacles wrapped tight and writhing, the beak working.
    grab = {"head": {"rotation": [f"math.sin({T} * 500) * 3", 0, 0], "position": [0, 0, -2]},
            "body": {"position": [f"math.sin({T} * 900) * 0.15", 0, 0]}}
    for i in range(ENDO_TENTACLES):
        dx, dy, _ = _splay(i, 0)
        grab[f"t{i}a"] = {"rotation": _tent(i, "-14")}
        grab[f"t{i}b"] = {"rotation": _tent(i, f"-26 + math.sin({T} * 300 + {i * 60}) * 8")}
        grab[f"t{i}c"] = {"rotation": _tent(i, f"-38 + math.sin({T} * 340 + {i * 60}) * 10")}
    A["grab"] = {"loop": True, "bones": grab}

    # Jetting backwards: head pulled into the shell, siphon turned forward and
    # pumping, tentacles streaming together out in front.
    jet = {"head": {"position": [0, 0, 2.5]},
           "siphon": {"rotation": [-28, 0, 0], "scale": [1, f"1 + math.max(0, math.sin({T} * 1100)) * 0.5", 1]}}
    for i in range(ENDO_TENTACLES):
        jet[f"t{i}a"] = {"rotation": _tent(i, f"-13 + math.sin({T} * 600 + {i * 36}) * 2")}
        jet[f"t{i}b"] = {"rotation": _tent(i, "-2")}
        jet[f"t{i}c"] = {"rotation": _tent(i, "0")}
    A["jet"] = {"loop": True, "bones": jet}
    return {"format_version": "1.8.0", "animations": {f"animation.mazacraft.endoceras.{k}": v for k, v in A.items()}}


def tully_animations():
    amp = "(0.45 + math.min(q.modified_move_speed * 12, 1.3))"
    A = {"swim": {"loop": True, "bones": {
        "front": {"rotation": [0, f"math.sin({T} * 420 + 120) * 4 * {amp}", 0]},
        "tail": {"rotation": [0, f"math.sin({T} * 420) * 12 * {amp}", 0]},
        "tail2": {"rotation": [0, f"math.sin({T} * 420 - 60) * 20 * {amp}", 0]},
        "trunk": {"rotation": [f"math.sin({T} * 90) * 5", f"math.sin({T} * 130) * 7", 0]},
        "trunk2": {"rotation": [f"math.sin({T} * 110 + 40) * 7", f"math.sin({T} * 150 + 60) * 9", 0]},
        "jaw_u": {"rotation": [f"-math.max(0, math.sin({T} * 70)) * 12", 0, 0]},
        "jaw_l": {"rotation": [f"math.max(0, math.sin({T} * 70)) * 12", 0, 0]},
        "eyebar": {"rotation": [0, 0, f"math.sin({T} * 210) * 2"]},
    }}}
    # Probing the mud: nose down, trunk out, claw open... and snap.
    A["probe"] = {"animation_length": 1.2, "loop": False, "bones": {
        "front": {"rotation": {"0.0": [0, 0, 0], "0.3": [18, 0, 0], "1.0": [18, 0, 0], "1.2": [0, 0, 0]}},
        "trunk": {"rotation": {"0.0": [0, 0, 0], "0.3": [20, 0, 0], "0.6": [30, 0, 0], "0.9": [26, 0, 0], "1.2": [0, 0, 0]}},
        "trunk2": {"rotation": {"0.0": [0, 0, 0], "0.6": [16, 0, 0], "0.75": [8, 0, 0], "1.2": [0, 0, 0]}},
        "jaw_u": {"rotation": {"0.0": [0, 0, 0], "0.5": [-38, 0, 0], "0.72": [6, 0, 0], "1.2": [0, 0, 0]}},
        "jaw_l": {"rotation": {"0.0": [0, 0, 0], "0.5": [38, 0, 0], "0.72": [-6, 0, 0], "1.2": [0, 0, 0]}},
    }}
    return {"format_version": "1.8.0", "animations": {f"animation.mazacraft.tully_monster.{k}": v for k, v in A.items()}}


def dinomischus_animations():
    ph = "(q.position(0) * 23 + q.position(2) * 37)"
    sway = {"stalk": {"rotation": [f"math.sin({T} * 40 + {ph}) * 2.5", 0, f"math.cos({T} * 33 + {ph}) * 2.5"]},
            "stalk2": {"rotation": [f"math.sin({T} * 40 + {ph} - 30) * 4", 0, f"math.cos({T} * 33 + {ph} - 30) * 4"]}}
    for i in range(DINO_BRACTS):
        sway[f"bract{i}"] = {"rotation": [f"math.sin({T} * 90 + {i * 51} + {ph}) * 4", 0, 0]}
    shut = {f"bract{i}": {"rotation": [DINO_SHUT - DINO_OPEN, 0, 0]} for i in range(DINO_BRACTS)}
    shut["cup"] = {"scale": 0.94}
    return {"format_version": "1.8.0", "animations": {
        "animation.mazacraft.dinomischus.sway": {"loop": True, "bones": sway},
        "animation.mazacraft.dinomischus.shut": {"loop": True, "bones": shut},
    }}


def animations():
    return {"endoceras": endoceras_animations(), "tully_monster": tully_animations(),
            "dinomischus": dinomischus_animations()}


# ====================================================================== client side
ENDO_POSES = ["strike", "grab", "jet"]


def _pose_controller(name, base, poses, blend=0.2):
    is_ = lambda p: f"q.property('mazacraft:pose') == '{p}'"
    states = {"default": {"animations": base, "blend_transition": blend,
                          "transitions": [{p: is_(p)} for p in poses]}}
    for p in poses:
        states[p] = {"animations": base + [p], "blend_transition": blend,
                     "transitions": [{"default": is_("none")}] + [{q: is_(q)} for q in poses if q != p]}
    return {"format_version": "1.10.0", "animation_controllers": {
        f"controller.animation.mazacraft.{name}.pose": {"initial_state": "default", "states": states}}}


def controllers():
    dino = {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.mazacraft.dinomischus.bracts": {"initial_state": "open", "states": {
            # Snaps shut fast; opens again slowly, once all is still.
            "open": {"animations": ["sway"], "blend_transition": 0.15,
                     "transitions": [{"shut": "q.property('mazacraft:shut')"}]},
            "shut": {"animations": ["sway", "shut"], "blend_transition": 1.6,
                     "transitions": [{"open": "!q.property('mazacraft:shut')"}]},
        }}}}
    return {"endoceras": _pose_controller("endoceras", ["drift"], ENDO_POSES, 0.15),
            "tully_monster": _pose_controller("tully_monster", ["swim"], ["probe"], 0.2),
            "dinomischus": dino}


def _client(ident, anims, controller, egg, material="entity_alphatest"):
    a = {k: f"animation.mazacraft.{ident}.{k}" for k in anims}
    a["pose"] = controller
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"mazacraft:{ident}",
        "materials": {"default": material},
        "textures": {"default": f"textures/entity/mazacraft/{ident}"},
        "geometry": {"default": f"geometry.mazacraft.{ident}"},
        "animations": a,
        "scripts": {"animate": ["pose"]},
        "render_controllers": ["controller.render.default"],
        "spawn_egg": {"base_color": egg[0], "overlay_color": egg[1]},
    }}}


def clients():
    return {
        "endoceras": _client("endoceras", ["drift"] + ENDO_POSES, "controller.animation.mazacraft.endoceras.pose",
                             ("#B0543A", "#E8A880")),
        "tully_monster": _client("tully_monster", ["swim", "probe"], "controller.animation.mazacraft.tully_monster.pose",
                                 ("#DEC034", "#7C7456")),
        "dinomischus": _client("dinomischus", ["sway", "shut"], "controller.animation.mazacraft.dinomischus.bracts",
                               ("#D6C4A0", "#A43E2A")),
    }


# ====================================================================== behaviour
def _fam(*names):
    return [{"test": "is_family", "subject": "other", "value": n} for n in names]


SWIM_NAV = {"can_swim": True, "can_walk": False, "can_breach": False, "can_sink": False,
            "can_path_over_water": False, "is_amphibious": False}
WATER_ONLY = {"total_supply": 15, "suffocate_time": 0, "breathes_air": False, "breathes_water": True}
LAVA = {"damage_conditions": [{"filters": {"test": "in_lava", "subject": "self", "operator": "==", "value": True},
                               "cause": "lava", "damage_per_tick": 4}]}
PREY = ["fish", "squid", "glow_squid", "tully_monster"]


def _scoop(bucket):
    """Use a water bucket on it to scoop it up, like a fish."""
    return {"interactions": [{
        "on_interact": {"filters": {"all_of": [
            {"test": "has_equipment", "domain": "hand", "subject": "other", "value": "water_bucket"},
            {"test": "is_family", "subject": "other", "value": "player"}]},
            "event": "mazacraft:scooped", "target": "self"},
        "use_item": True, "swing": True, "transform_to_item": bucket}]}


def _wild_groups(despawn=(32, 40)):
    return {
        "mazacraft:wild": {"minecraft:despawn": {"despawn_from_distance": {"min_distance": despawn[0],
                                                                           "max_distance": despawn[1]}}},
        "mazacraft:kept": {"minecraft:persistent": {}},
        "mazacraft:gone": {"minecraft:instant_despawn": {}},
    }


def _wild_events():
    return {
        "minecraft:entity_spawned": {"add": {"component_groups": ["mazacraft:wild"]}},
        "mazacraft:from_bucket": {"remove": {"component_groups": ["mazacraft:wild"]},
                                  "add": {"component_groups": ["mazacraft:kept"]}},
        "mazacraft:scooped": {"add": {"component_groups": ["mazacraft:gone"]}},
    }


def endoceras_entity():
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {
            "identifier": "mazacraft:endoceras", "is_spawnable": True, "is_summonable": True,
            "spawn_category": "water_creature",
            "properties": {"mazacraft:pose": {"type": "enum", "values": ["none"] + ENDO_POSES,
                                              "default": "none", "client_sync": True}},
        },
        "component_groups": {
            "mazacraft:wild": {"minecraft:despawn": {"despawn_from_distance": {"min_distance": 48, "max_distance": 96}}},
        },
        "components": {
            "minecraft:type_family": {"family": ["endoceras", "nautiloid", "aquatic", "mob"]},
            "minecraft:health": {"value": 40, "max": 40},
            "minecraft:attack": {"damage": 3},
            "minecraft:collision_box": {"width": 1.3, "height": 1.0},
            "minecraft:movement": {"value": 0.07},
            "minecraft:underwater_movement": {"value": 0.07},
            "minecraft:movement.sway": {"sway_amplitude": 0},
            "minecraft:navigation.generic": SWIM_NAV,
            "minecraft:physics": {"has_gravity": False},
            "minecraft:breathable": WATER_ONLY,
            "minecraft:knockback_resistance": {"value": 0.6},
            "minecraft:nameable": {},
            "minecraft:loot": {"table": "loot_tables/entities/mazacraft/endoceras.json"},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? Math.Random(4,8) : 0"},
            "minecraft:hurt_on_condition": LAVA,
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:is_hidden_when_invisible": {},
            "minecraft:ambient_sound_interval": {"value": 12, "range": 16, "event_name": "ambient"},
            # It only goes for a player who hurts it; small swimmers are food.
            "minecraft:behavior.hurt_by_target": {"priority": 1},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 3, "must_see": True, "reselect_targets": True, "within_radius": 12,
                "entity_types": [{"filters": {"any_of": _fam(*PREY)}, "max_dist": 12}]},
            "minecraft:behavior.melee_box_attack": {"priority": 2, "speed_multiplier": 2.2, "track_target": True},
            "minecraft:behavior.random_swim": {"priority": 6, "speed_multiplier": 1.0, "xz_dist": 12,
                                               "y_dist": 2, "interval": 60},
            "minecraft:behavior.swim_wander": {"priority": 7, "interval": 10, "look_ahead": 3.0,
                                               "speed_multiplier": 1.0, "wander_time": 5.0},
            "minecraft:behavior.swim_idle": {"priority": 8, "idle_time": 8, "success_rate": 0.2},
        },
        "events": {"minecraft:entity_spawned": {"add": {"component_groups": ["mazacraft:wild"]}}},
    }}


def tully_entity():
    calm_player = {"all_of": [{"test": "is_family", "subject": "other", "value": "player"},
                              {"test": "is_sneaking", "subject": "other", "value": False}]}
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {
            "identifier": "mazacraft:tully_monster", "is_spawnable": True, "is_summonable": True,
            "spawn_category": "water_ambient",
            "properties": {"mazacraft:pose": {"type": "enum", "values": ["none", "probe"],
                                              "default": "none", "client_sync": True}},
        },
        "component_groups": _wild_groups(),
        "components": {
            "minecraft:type_family": {"family": ["tully_monster", "fish", "aquatic", "mob"]},
            "minecraft:health": {"value": 6, "max": 6},
            "minecraft:collision_box": {"width": 0.5, "height": 0.4},
            "minecraft:movement": {"value": 0.12},
            "minecraft:underwater_movement": {"value": 0.12},
            "minecraft:movement.sway": {"sway_amplitude": 0},
            "minecraft:navigation.generic": SWIM_NAV,
            "minecraft:physics": {"has_gravity": False},
            "minecraft:breathable": WATER_ONLY,
            "minecraft:pushable_by_entity": {},
            "minecraft:pushable_by_block": {},
            "minecraft:nameable": {},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? Math.Random(1,3) : 0"},
            "minecraft:hurt_on_condition": LAVA,
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:is_hidden_when_invisible": {},
            "minecraft:interact": _scoop("mazacraft:tully_monster_bucket"),
            # Darts off from big hunters, and from people who don't creep up.
            "minecraft:behavior.avoid_mob_type": {"priority": 1, "entity_types": [
                {"filters": calm_player, "max_dist": 5, "walk_speed_multiplier": 1.5, "sprint_speed_multiplier": 2},
                {"filters": {"any_of": _fam("endoceras", "axolotl", "dolphin")}, "max_dist": 8,
                 "walk_speed_multiplier": 1.6, "sprint_speed_multiplier": 2.2}]},
            "minecraft:behavior.random_swim": {"priority": 3, "speed_multiplier": 1, "xz_dist": 10, "y_dist": 2,
                                               "interval": 0},
            "minecraft:behavior.swim_wander": {"priority": 4, "interval": 0.1, "look_ahead": 2},
            "minecraft:behavior.swim_idle": {"priority": 5},
            "minecraft:flocking": {"in_water": True, "match_variants": False, "use_center_of_mass": True,
                                   "low_flock_limit": 2, "high_flock_limit": 5, "goal_weight": 2,
                                   "loner_chance": 0.2, "influence_radius": 3, "breach_influence": 7,
                                   "separation_weight": 1.75, "separation_threshold": 0.95,
                                   "cohesion_weight": 1.5, "cohesion_threshold": 1.95,
                                   "innner_cohesion_threshold": 1.25, "min_height": 0.5, "max_height": 3,
                                   "block_distance": 2, "block_weight": 0.85},
        },
        "events": _wild_events(),
    }}


def dinomischus_entity():
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {
            "identifier": "mazacraft:dinomischus", "is_spawnable": True, "is_summonable": True,
            "spawn_category": "water_ambient",
            "properties": {"mazacraft:shut": {"type": "bool", "default": False, "client_sync": True}},
        },
        "component_groups": _wild_groups((64, 96)),
        "components": {
            "minecraft:type_family": {"family": ["dinomischus", "aquatic", "mob"]},
            "minecraft:health": {"value": 4, "max": 4},
            "minecraft:collision_box": {"width": 0.5, "height": 1.4},
            # Rooted to the sea floor: it sinks to the bottom and stays put.
            "minecraft:movement": {"value": 0},
            "minecraft:physics": {},
            "minecraft:knockback_resistance": {"value": 1},
            "minecraft:body_rotation_blocked": {},
            "minecraft:breathable": WATER_ONLY,
            "minecraft:nameable": {},
            "minecraft:hurt_on_condition": LAVA,
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:is_hidden_when_invisible": {},
            "minecraft:interact": _scoop("mazacraft:dinomischus_bucket"),
        },
        "events": _wild_events(),
    }}


def spawn_rules():
    def rule(ident, weight, herd, biomes, height=None, density=4):
        cond = {
            "minecraft:spawns_underwater": {},
            "minecraft:distance_filter": {"min": 12, "max": 40},
            "minecraft:weight": {"default": weight},
            "minecraft:herd": {"min_size": herd[0], "max_size": herd[1]},
            "minecraft:density_limit": {"surface": density},
            "minecraft:biome_filter": biomes,
        }
        if height:
            cond["minecraft:height_filter"] = {"min": height[0], "max": height[1]}
        return {"format_version": "1.8.0", "minecraft:spawn_rules": {
            "description": {"identifier": f"mazacraft:{ident}", "population_control": "water_animal"},
            "conditions": [cond]}}

    tag = lambda v, op="==": {"test": "has_biome_tag", "operator": op, "value": v}
    return {
        # Deep open sea, near the bottom.
        "endoceras": rule("endoceras", 3, (1, 1), {"all_of": [tag("ocean"), tag("deep"), tag("frozen", "!=")]},
                          height=(0, 52), density=2),
        # Muddy shallows: rivers, swamps and warm coasts (the Mazon Creek delta).
        "tully_monster": rule("tully_monster", 8, (2, 4), {"any_of": [
            tag("river"), tag("swamp"), tag("mangrove_swamp"), tag("lukewarm"), tag("warm")]}, density=6),
        # Little meadows on the floor of mild seas.
        "dinomischus": rule("dinomischus", 6, (4, 8), {"all_of": [
            tag("ocean"), tag("frozen", "!="), tag("cold", "!=")]}, density=10),
    }


def loot_tables():
    return {"entities/mazacraft/endoceras.json": {"pools": [{"rolls": 1, "entries": [{
        "type": "item", "name": "minecraft:nautilus_shell", "weight": 1,
        "functions": [{"function": "set_count", "count": {"min": 1, "max": 2}},
                      {"function": "looting_enchant", "count": {"min": 0, "max": 1}}]}]}]}}


# ====================================================================== items
BUCKET_ROWS = [
    "................",
    "................",
    "................",
    "...KKKKKKKKKK...",
    "..KLWWWWWWWWLK..",
    "..KMWW1WW1WWMK..",
    "..KMW1222221MK..",
    "...KMW22322MK...",
    "...KMWW1WWWMK...",
    "...KMWWWWWWMK...",
    "....KMWWWWMK....",
    "....KMMMMMMK....",
    ".....KKKKKK.....",
    "................",
    "................",
    "................",
]
DINO_BUCKET_ROWS = [
    "................",
    "................",
    "......1..1......",
    "...KKK2112KKK...",
    "..KLWW3223WWLK..",
    "..KMWWW33WWWMK..",
    "..KMWWW44WWWMK..",
    "...KMWW44WWMK...",
    "...KMWW44WWMK...",
    "...KMWW55WWMK...",
    "....KMWWWWMK....",
    "....KMMMMMMK....",
    ".....KKKKKK.....",
    "................",
    "................",
    "................",
]
BUCKET_PAL = {"K": (44, 44, 52), "M": (150, 152, 162), "L": (206, 208, 216), "W": (58, 92, 196)}


def bucket_icons():
    tully = dict(BUCKET_PAL, **{"1": (124, 116, 86), "2": TULLY, "3": (24, 22, 20)})
    dino = dict(BUCKET_PAL, **{"1": BRACT_L, "2": BRACT, "3": CALYX, "4": STALK, "5": (120, 104, 80)})
    return {"tully_monster_bucket": icon(BUCKET_ROWS, tully), "dinomischus_bucket": icon(DINO_BUCKET_ROWS, dino)}


def bucket_item(name, entity):
    return {"format_version": "1.21.90", "minecraft:item": {
        "description": {"identifier": f"mazacraft:{name}", "menu_category": {"category": "items"}},
        "components": {
            "minecraft:display_name": {"value": f"item.mazacraft:{name}.name"},
            "minecraft:icon": {"textures": {"default": f"mazacraft_{name}"}},
            "minecraft:max_stack_size": 1,
            "mazacraft:creature_bucket": {"entity": entity},
        }}}


# ====================================================================== particles, sounds, names
def particles():
    bubble_uv = {"texture_width": 128, "texture_height": 128, "uv": [0, 16], "uv_size": [8, 8]}
    # A jet of bubbles out of the siphon; the script sets the direction.
    jet = {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "mazacraft:jet_bubbles",
                        "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/particles"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 18},
            "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_point": {"direction": [
                "variable.dx + (variable.particle_random_1 - 0.5) * 0.5",
                "(variable.particle_random_2 - 0.3) * 0.4",
                "variable.dz + (variable.particle_random_3 - 0.5) * 0.5"]},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "0.6 + variable.particle_random_4 * 0.8"},
            "minecraft:particle_initial_speed": "3 + variable.particle_random_2 * 4",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 1.5, 0], "linear_drag_coefficient": 3},
            "minecraft:particle_appearance_billboard": {
                "size": ["0.06 + variable.particle_random_1 * 0.08"] * 2, "facing_camera_mode": "lookat_xyz",
                "uv": bubble_uv},
            "minecraft:particle_appearance_lighting": {},
        }}}
    # Silt kicked up where the Tully Monster's claw hits the mud.
    silt = {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "mazacraft:silt_puff",
                        "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/blocks/mud"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 10},
            "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_sphere": {"radius": 0.15, "direction": "outwards"},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "0.8 + variable.particle_random_1 * 0.8"},
            "minecraft:particle_initial_speed": "0.8 + variable.particle_random_2 * 0.8",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.15, 0], "linear_drag_coefficient": 2.5},
            "minecraft:particle_appearance_billboard": {
                "size": ["0.08 * (1 - v.particle_age / v.particle_lifetime * 0.4)"] * 2, "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": 16, "texture_height": 16,
                       "uv": ["math.floor(variable.particle_random_3 * 13)", "math.floor(variable.particle_random_4 * 13)"],
                       "uv_size": [3, 3]}},
            "minecraft:particle_appearance_lighting": {},
        }}}
    # Marine snow: specks of food drifting in to an open Dinomischus.
    snow = {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "mazacraft:marine_snow",
                        "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/particles"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 4},
            "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_sphere": {"radius": 1.1, "surface_only": True, "direction": "inwards"},
            "minecraft:particle_lifetime_expression": {"max_lifetime": 1.4},
            "minecraft:particle_initial_speed": 0.75,
            "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 0.2},
            "minecraft:particle_appearance_billboard": {
                "size": [0.035, 0.035], "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": 128, "texture_height": 128, "uv": [0, 0], "uv_size": [8, 8]}},
            "minecraft:particle_appearance_tinting": {"color": [0.92, 0.9, 0.8, 0.85]},
            "minecraft:particle_appearance_lighting": {},
        }}}
    return {"jet_bubbles": jet, "silt_puff": silt, "marine_snow": snow}


SOUNDS = {
    "mazacraft:endoceras": {"volume": 1.0, "pitch": [0.45, 0.6], "events": {
        "ambient": "mob.nautilus.ambient.in.water", "hurt": "mob.nautilus.hurt.in.water",
        "death": "mob.nautilus.death.in.water", "attack": "mob.nautilus.eat"}},
    "mazacraft:tully_monster": {"volume": 0.8, "pitch": [1.1, 1.3], "events": {
        "hurt": "mob.tropical_fish.hurt", "death": "mob.tropical_fish.death", "flop": "mob.tropical_fish.flop"}},
    "mazacraft:dinomischus": {"volume": 0.6, "pitch": [1.4, 1.6], "events": {
        "hurt": "mob.fish.hurt", "death": "mob.fish.death"}},
}

NAMES = {
    "entity.mazacraft:endoceras.name": "Endoceras",
    "item.spawn_egg.entity.mazacraft:endoceras.name": "Endoceras Spawn Egg",
    "entity.mazacraft:tully_monster.name": "Tully Monster",
    "item.spawn_egg.entity.mazacraft:tully_monster.name": "Tully Monster Spawn Egg",
    "entity.mazacraft:dinomischus.name": "Dinomischus",
    "item.spawn_egg.entity.mazacraft:dinomischus.name": "Dinomischus Spawn Egg",
    "item.mazacraft:tully_monster_bucket.name": "Bucket of Tully Monster",
    "item.mazacraft:dinomischus_bucket.name": "Bucket of Dinomischus",
}


# ====================================================================== writing
def write_all(BP, RP, png):
    def dump(root, rel, obj):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2) + "\n")

    def image(rel, w, h, px):
        p = RP / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(png(w, h, px))

    models = {"endoceras": endoceras_model, "tully_monster": tully_model, "dinomischus": dinomischus_model}
    anims, ctrls, cls = animations(), controllers(), clients()
    entities = {"endoceras": endoceras_entity(), "tully_monster": tully_entity(), "dinomischus": dinomischus_entity()}
    rules = spawn_rules()
    for name, make in models.items():
        geo, atlas = make()
        dump(RP, f"models/entity/{name}.geo.json", geo)
        image(f"textures/entity/mazacraft/{name}.png", atlas.w, atlas.h, atlas.px)
        dump(RP, f"animations/{name}.animation.json", anims[name])
        dump(RP, f"animation_controllers/{name}.animation_controllers.json", ctrls[name])
        dump(RP, f"entity/{name}.entity.json", cls[name])
        dump(BP, f"entities/{name}.json", entities[name])
        dump(BP, f"spawn_rules/{name}.json", rules[name])
    for rel, table in loot_tables().items():
        dump(BP, f"loot_tables/{rel}", table)

    textures = json.loads((RP / "textures/item_texture.json").read_text())
    for name, (w, h, px) in bucket_icons().items():
        dump(BP, f"items/{name}.json", bucket_item(name, "mazacraft:" + name.replace("_bucket", "")))
        image(f"textures/items/mazacraft_{name}.png", w, h, px)
        textures["texture_data"][f"mazacraft_{name}"] = {"textures": f"textures/items/mazacraft_{name}"}
    dump(RP, "textures/item_texture.json", textures)

    for name, p in particles().items():
        dump(RP, f"particles/{name}.json", p)

    sounds = json.loads((RP / "sounds.json").read_text())
    sounds["entity_sounds"]["entities"].update(SOUNDS)
    dump(RP, "sounds.json", sounds)

    lang = RP / "texts/en_US.lang"
    lines = [l for l in lang.read_text().splitlines() if l.split("=")[0] not in NAMES]
    lang.write_text("\n".join(lines + [f"{k}={v}" for k, v in NAMES.items()]) + "\n")
