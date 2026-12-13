"""V11 Pyramid content: the Mummy Pharaoh boss, its four Canopic Jars, the
Scarab swarm it calls up, the Khopesh it drops, particles, and the world
generation marker for the Great Pyramid. Called from build.py.

Models face -Z. 16 model units = 1 block.
"""
import json
import random

from mobkit import Atlas, Model, frames, icon, mix, noise, shade

# ====================================================================== palette
LINEN = (206, 192, 156)
LINEN_D = (162, 146, 108)
LINEN_L = (226, 216, 184)
STAIN = (128, 104, 70)
SKIN = (86, 62, 42)
SKIN_D = (56, 40, 28)
BONE = (222, 210, 178)
GOLD = (232, 182, 58)
GOLD_D = (178, 126, 30)
GOLD_L = (255, 226, 120)
LAPIS = (34, 66, 156)
LAPIS_D = (22, 40, 104)
TURQ = (64, 178, 168)
CARNELIAN = (176, 62, 44)
EYE = (255, 196, 64)
BLACK = (30, 24, 20)


def _wrap_rows(face, w, h, rng, base=LINEN):
    """Linen bandages wound round a limb: 2-pixel bands, slightly skewed, with
    dark seams and a few old stains."""
    rows = []
    skew = rng.randrange(3)
    for j in range(h):
        row = []
        for i in range(w):
            band = (j + (i + skew) // 3) % 3
            c = base if band else LINEN_D
            if band == 1 and (i + j) % 5 == 0:
                c = LINEN_L
            if rng.random() < 0.05:
                c = mix(c, STAIN, 0.45)
            row.append(shade(c, 0.93 + 0.1 * rng.random()))
        rows.append(row)
    return rows


def _wrap(face, w, h, rng):
    return _wrap_rows(face, w, h, rng)


def _foot(face, w, h, rng):
    rows = _wrap_rows(face, w, h, rng)
    if face == "down":
        return [[shade(STAIN, 0.8 + 0.2 * rng.random()) for _ in range(w)] for _ in range(h)]
    return rows


def _chest(face, w, h, rng):
    rows = _wrap_rows(face, w, h, rng)
    if face in ("north", "south"):
        # Two straps crossing the chest.
        for j in range(h):
            for i in range(w):
                if abs(i - j * w / h) < 0.9 or abs((w - 1 - i) - j * w / h) < 0.9:
                    rows[j][i] = shade(LINEN_D, 0.9 + 0.1 * rng.random())
    return rows


def _face(face, w, h, rng):
    rows = _wrap_rows(face, w, h, rng)
    if face == "north":
        # Bandaged face: one eye shows through a gap and glows (painted as the
        # EYE colour; alpha 0 is set later so it shines in the dark).
        ey = h // 2 - 1
        for i in range(w):
            rows[ey][i] = shade(LINEN_D, 0.85)
        rows[ey][1] = rows[ey][2] = SKIN_D
        rows[ey][w - 3] = rows[ey][w - 2] = SKIN_D
        rows[ey][w - 3] = EYE
        rows[ey][w - 2] = EYE
        rows[ey - 1][w - 3] = rows[ey - 1][w - 2] = BLACK
        rows[ey + 1][w - 4] = rows[ey + 1][w - 3] = rows[ey + 1][w - 2] = SKIN_D
        # The other eye is wound shut with a crossing band.
        rows[ey][1] = rows[ey][2] = LINEN_L
        # A dark mouth slit, slightly crooked.
        my = h - 2
        for i in range(2, w - 2):
            rows[my][i] = BLACK if i != 2 else SKIN_D
        rows[my - 1][w // 2] = shade(LINEN_D, 0.8)
    return rows


def _skin(face, w, h, rng):
    return [[shade(SKIN if (i + 2 * j) % 4 else SKIN_D, 0.9 + 0.15 * rng.random()) for i in range(w)] for j in range(h)]


def _finger(face, w, h, rng):
    rows = [[shade(BONE, 0.86 + 0.12 * rng.random()) for _ in range(w)] for _ in range(h)]
    for j in range(0, h, 2):
        for i in range(w):
            rows[j][i] = shade(SKIN_D, 1.2)
    return rows


def _kilt(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            c = (238, 232, 212) if i % 2 else (214, 206, 182)  # pleats
            if j == h - 1:
                c = shade(c, 0.85)
            row.append(shade(c, 0.95 + 0.06 * rng.random()))
        rows.append(row)
    if face in ("up", "down"):
        return [[shade(LINEN_D, 0.9 + 0.1 * rng.random()) for _ in range(w)] for _ in range(h)]
    return rows


def _stripes(cols, vertical=False, period=1):
    def paint(face, w, h, rng):
        rows = []
        for j in range(h):
            row = []
            for i in range(w):
                k = (i if vertical else j) // period
                c = cols[k % len(cols)]
                row.append(shade(c, 0.93 + 0.1 * rng.random()))
            rows.append(row)
        return rows
    return paint


def _apron(face, w, h, rng):
    rows = _stripes([GOLD, LAPIS, GOLD, CARNELIAN, GOLD, LAPIS], vertical=True)(face, w, h, rng)
    for i in range(w):
        rows[0][i] = GOLD_D
        rows[h - 1][i] = GOLD_D
    return rows


def _collar(face, w, h, rng):
    """The usekh broad collar: rings of lapis, gold, turquoise and carnelian beads."""
    bands = [GOLD, LAPIS, TURQ, GOLD, CARNELIAN, LAPIS, GOLD]
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            if face == "up":
                d = min(i, j, w - 1 - i, h - 1 - j)
                c = bands[d % len(bands)]
            elif face == "down":
                c = GOLD_D
            else:
                c = [GOLD, LAPIS, CARNELIAN][j % 3]
                if (i + j) % 2 == 0:
                    c = shade(c, 1.12)
            row.append(shade(c, 0.94 + 0.1 * rng.random()))
        rows.append(row)
    return rows


def _nemes(face, w, h, rng):
    """Royal striped headcloth: gold and lapis bands."""
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            k = i if face in ("up", "down") else j
            c = GOLD if k % 2 == 0 else LAPIS
            if face == "north" and j == h - 1:
                c = GOLD_L  # the gold band across the brow
            row.append(shade(c, 0.92 + 0.1 * rng.random()))
        rows.append(row)
    return rows


def _gold(face, w, h, rng):
    rows = [[shade(GOLD, 0.9 + 0.15 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face in ("up", "north") and w > 1:
        rows[0][0] = GOLD_L
    return rows


def _uraeus(face, w, h, rng):
    rows = _gold(face, w, h, rng)
    if face == "north" and h > 1:
        rows[0][w // 2] = CARNELIAN  # the cobra's eye
    return rows


def _crook(face, w, h, rng):
    return _stripes([GOLD, GOLD, LAPIS], vertical=face in ("up", "down"), period=1)(face, w, h, rng)


def _strip(face, w, h, rng):
    rows = [[shade(LINEN if (j // 2) % 3 else LINEN_D, 0.88 + 0.14 * rng.random()) for i in range(w)] for j in range(h)]
    for j in range(h):
        if rng.random() < 0.2:
            rows[j][rng.randrange(w)] = shade(STAIN, 1.1)
    return rows


MUMMY_PAINT = {
    "wrap": _wrap, "foot": _foot, "chest": _chest, "face": _face, "skin": _skin, "finger": _finger,
    "kilt": _kilt, "apron": _apron, "collar": _collar, "nemes": _nemes, "gold": _gold, "uraeus": _uraeus,
    "beard": _stripes([GOLD, LAPIS_D]), "crook": _crook, "strip": _strip, "lash": _strip,
}
# Materials made of bandages: these unravel as the jars break.
WRAPPED = {"wrap", "foot", "chest", "face", "strip"}

# Mummy rest pose: hunched forward, head lifted, long arms dangling in front.
HUNCH = 22
HEAD_LIFT = -18


def mummy_model():
    atlas = Atlas(128, 64, MUMMY_PAINT, seed=41)
    m = Model(atlas)
    m.bone("root", None, [0, 0, 0])
    for side, s in (("r", -1), ("l", 1)):
        x = 2.6 * s
        m.bone(f"thigh_{side}", "root", [x, 17, 0], [([x - 1.5, 9, -1.5], [3, 8, 3], "wrap")])
        m.bone(f"shin_{side}", f"thigh_{side}", [x, 9, 0], [
            ([x - 1.4, 1.5, -1.4], [2.8, 7.5, 2.8], "wrap"),
            ([x - 1.5, 0, -3.4], [3, 2, 4.6], "foot"),
        ])
    m.bone("waist", "root", [0, 17, 0], [
        ([-4.5, 15, -2.5], [9, 4, 5], "wrap"),
        ([-5, 11.5, -3], [10, 6, 6], "kilt"),
        ([-5.25, 16.5, -3.25], [10.5, 1.5, 6.5], "gold"),
        ([-1.5, 9.5, -3.6], [3, 8, 0.6], "apron"),
    ])
    m.bone("torso", "waist", [0, 18, 0], [
        ([-3.5, 18, -2], [7, 4, 4], "wrap"),
        ([-4.5, 22, -2.5], [9, 7, 5], "chest"),
        ([-5.5, 28, -2.5], [11, 2.5, 5], "wrap"),
        ([-6, 26.75, -3.25], [12, 3, 6.5], "collar"),
    ], rotation=[HUNCH, 0, 0])
    m.bone("streamer", "torso", [1.5, 27, 2.5], [([0.5, 13, 2.6], [2.5, 14, 0], "strip")])
    m.bone("head", "torso", [0, 30.5, 0], [
        ([-3.5, 30.5, -3.5], [7, 7.5, 7], "face"),
        ([-4, 35, -4], [8, 4, 8], "nemes"),
        ([-5.5, 29, -2.5], [2, 7.5, 5], "nemes"),
        ([3.5, 29, -2.5], [2, 7.5, 5], "nemes"),
        ([-5.25, 23.5, -3.4], [2.25, 6, 1.2], "nemes"),
        ([3, 23.5, -3.4], [2.25, 6, 1.2], "nemes"),
        ([-1.5, 28, 3.6], [3, 8, 1.2], "nemes"),
        ([-0.75, 27.5, -3.2], [1.5, 3.5, 1.3], "beard"),
        ([-0.5, 37, -4.6], [1, 2.5, 1], "uraeus"),
        ([-1, 38.5, -4.7], [2, 1.5, 0.8], "uraeus"),
    ], rotation=[HEAD_LIFT, 0, 0])
    for side, s in (("r", -1), ("l", 1)):
        sx = 6.75 * s
        x0 = sx - 1.25
        m.bone(f"arm_{side}", "torso", [sx, 29, 0], [([x0, 19, -1.25], [2.5, 10, 2.5], "wrap")],
               rotation=[-30, 0, -5 * s])
        m.bone(f"forearm_{side}", f"arm_{side}", [sx, 19, 0], [([x0, 8, -1.25], [2.5, 11, 2.5], "wrap")],
               rotation=[-20, 0, 0])
        fingers = [([x0 + 0.1 + k * 0.85, 2, -1.4], [0.6, 4, 0.6], "finger") for k in range(3)]
        m.bone(f"hand_{side}", f"forearm_{side}", [sx, 8, 0], [
            ([x0, 5.5, -1.5], [2.5, 2.5, 3], "skin"),
            *fingers,
            ([sx + 0.6 * s - 0.3, 3.5, -1.6], [0.6, 2.5, 0.6], "finger"),
        ])
        m.bone(f"tatter_{side}", f"forearm_{side}", [sx + 1.25 * s, 17, 0],
               [([sx + 1.3 * s, 9, -0.75], [0, 8, 1.5], "strip")])
    # The golden crook, held upright in the right fist, hook forward.
    m.bone("crook", "hand_r", [-6.75, 6.5, -2.5], [
        ([-7.25, 3, -3], [1, 19, 1], "crook"),
        ([-7.25, 22, -6.5], [1, 1, 4.5], "crook"),
        ([-7.25, 19, -6.5], [1, 3, 1], "crook"),
    ], rotation=[28, 0, 0])
    # The bandage lash: one long strip out of the left hand, scaled in z.
    m.bone("lash", "hand_l", [6.75, 6, -1], [([6, 5.75, -17], [1.5, 0.5, 16], "lash")])
    geo = m.geometry("geometry.mazacraft.mummy_pharaoh", visible=(4, 4, 1.2))
    atlas.pack()
    return geo, atlas


def _h(x, y):
    """Stable per-pixel hash in [0, 1)."""
    n = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n ^ (n >> 16)) / 2 ** 32


TEAR = [0.0, 0.14, 0.27, 0.40, 0.56]  # share of bandage torn away, per broken jar


def mummy_stage(atlas, stage):
    """Texture for a mummy that has lost `stage` jars: bandages tear away to
    dried skin and bone; with all four gone, the cracks glow gold. The eye
    always glows (alpha 0 = full bright with entity_emissive_alpha)."""
    px = [list(r) for r in atlas.px]
    for mat, face, x, y, w, h in atlas.rects:
        for j in range(h):
            for i in range(w):
                c = px[y + j][x + i]
                if c[:3] == EYE:
                    px[y + j][x + i] = EYE + (0,)
                    continue
                if mat not in WRAPPED:
                    continue
                # Tears grow in clumps: use a coarse hash plus a fine one.
                # Bandages come away in strips along the wraps.
                t = 0.75 * _h((x + i) // 4, (y + j) // 2) + 0.25 * _h(x + i, y + j)
                if t < TEAR[stage]:
                    deep = t < TEAR[stage] * 0.35
                    if stage == 4 and deep and mat != "face":
                        px[y + j][x + i] = mix(GOLD_L, (255, 140, 40), _h(i, j)) + (60,)
                    elif mat == "chest" and face == "north" and j % 2 == 0 and 1 <= i < w - 1:
                        px[y + j][x + i] = shade(BONE, 0.85) + (255,)  # ribs
                    else:
                        px[y + j][x + i] = shade(SKIN if (i + j) % 3 else SKIN_D, 0.9 + 0.2 * _h(j, i)) + (255,)
                elif t < TEAR[stage] + 0.05 and stage:
                    px[y + j][x + i] = shade(LINEN_D, 0.8) + (255,)  # frayed edge
    return px


# ====================================================================== canopic jars
# Four alabaster jars, one for each son of Horus: a human head (Imsety), a
# baboon (Hapi), a jackal (Duamutef) and a falcon (Qebehsenuef). Their
# hieroglyphs glow while they still guard the Pharaoh.
CALCITE = (232, 224, 200)
CALCITE_D = (196, 184, 152)
GLYPH = (70, 210, 190)
JACKAL = (40, 36, 40)
FALCON = (170, 120, 70)
BABOON = (150, 150, 140)


def _calcite(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            # Faint banding, like real alabaster.
            c = mix(CALCITE, CALCITE_D, 0.25 + 0.25 * ((j + i // 4) % 3 == 0))
            row.append(shade(c, 0.95 + 0.07 * rng.random()))
        rows.append(row)
    return rows


GLYPHS = [  # little 3 x 3 signs: eye, water, reed, bird, sun
    ["###", "#.#", "##."], ["#.#", ".#.", "#.#"], [".#.", ".#.", "##."], [".##", "##.", ".#."], ["###", "#.#", "###"],
]


def _jar(face, w, h, rng):
    rows = _calcite(face, w, h, rng)
    if face in ("north", "south", "east", "west") and h >= 6:
        # A frieze of glowing hieroglyphs between two painted lines.
        line = shade(CALCITE_D, 0.7)
        for i in range(w):
            rows[1][i] = rows[5][i] = line
        k = {"north": 0, "east": 1, "south": 2, "west": 3}[face]
        for gx in range(0, w - 2, 4):
            g = GLYPHS[k % len(GLYPHS)]
            for gj in range(3):
                for gi in range(3):
                    if g[gj][gi] == "#":
                        rows[2 + gj][gx + gi] = GLYPH
            k += 2
    return rows


def _lid_paint(base, dark, eye=BLACK):
    def paint(face, w, h, rng):
        rows = [[shade(base, 0.92 + 0.1 * rng.random()) for _ in range(w)] for _ in range(h)]
        if face == "north" and w >= 4 and h >= 4:
            ey = h // 2 - 1
            rows[ey][1] = rows[ey][w - 2] = eye
            rows[ey - 1][1] = rows[ey - 1][w - 2] = dark
        if face == "down":
            rows = [[shade(dark, 0.9) for _ in range(w)] for _ in range(h)]
        return rows
    return paint


JAR_PAINT = {
    "jar": _jar, "calcite": _calcite,
    "human": _lid_paint((206, 152, 104), (120, 80, 50)), "hair": _stripes([LAPIS_D, LAPIS, GOLD]),
    "baboon": _lid_paint(BABOON, (90, 90, 84)), "baboon_face": _lid_paint((196, 150, 130), (120, 90, 80)),
    "jackal": _lid_paint(JACKAL, (20, 18, 20), eye=GOLD), "jackal_ear": noise(JACKAL, 0.2),
    "falcon": _lid_paint(FALCON, (90, 60, 30)), "beak": noise((236, 196, 70), 0.15),
    "falcon_cheek": _stripes([FALCON, (60, 40, 24)], vertical=True),
}
LIDS = ["human", "baboon", "jackal", "falcon"]


def canopic_jar_model():
    atlas = Atlas(64, 64, JAR_PAINT, seed=5)
    m = Model(atlas)
    m.bone("root", None, [0, 0, 0])
    m.bone("jar", "root", [0, 0, 0], [
        ([-3, 0, -3], [6, 1, 6], "calcite"),
        ([-3.5, 1, -3.5], [7, 8, 7], "jar"),
        ([-3, 9, -3], [6, 1, 6], "calcite"),
        ([-2.5, 10, -2.5], [5, 1, 5], "calcite"),
    ])
    m.bone("lid_human", "jar", [0, 11, 0], [
        ([-2.5, 11, -2.5], [5, 5, 5], "human"),
        ([-3, 14.5, -2.75], [6, 2, 5.75], "hair"),
        ([-3, 10.5, -1], [1, 3, 3], "hair"),
        ([2, 10.5, -1], [1, 3, 3], "hair"),
        ([-0.5, 11.5, -3], [1, 1.5, 0.5], "human"),
    ])
    m.bone("lid_baboon", "jar", [0, 11, 0], [
        ([-2.5, 11, -2], [5, 4.5, 4.5], "baboon"),
        ([-1.5, 11.25, -3.75], [3, 2.5, 1.75], "baboon_face"),
        ([-3.5, 11.5, -1.5], [1.5, 3, 3.5], "baboon"),
        ([2, 11.5, -1.5], [1.5, 3, 3.5], "baboon"),
    ])
    m.bone("lid_jackal", "jar", [0, 11, 0], [
        ([-2, 11, -2], [4, 4, 4], "jackal"),
        ([-1, 11.25, -5], [2, 2, 3], "jackal"),
        ([-2, 15, -0.5], [1.25, 3.5, 1.25], "jackal_ear"),
        ([0.75, 15, -0.5], [1.25, 3.5, 1.25], "jackal_ear"),
    ])
    m.bone("lid_falcon", "jar", [0, 11, 0], [
        ([-2, 11, -2], [4, 4.5, 4], "falcon"),
        ([-0.75, 12.25, -3.25], [1.5, 1.75, 1.25], "beak"),
        ([-0.5, 11.75, -3.75], [1, 1, 0.5], "beak"),
        ([-2.1, 11.5, -1.5], [0.2, 2, 1], "falcon_cheek"),
        ([1.9, 11.5, -1.5], [0.2, 2, 1], "falcon_cheek"),
    ])
    geo = m.geometry("geometry.mazacraft.canopic_jar", visible=(1, 1.5, 0.5))
    atlas.pack()
    return geo, atlas


def jar_glow(atlas):
    """Glyph pixels shine (alpha 0 = full bright with entity_emissive_alpha)."""
    return [[c[:3] + ((0,) if c[:3] == GLYPH else (255,)) for c in r] for r in atlas.px]


# ====================================================================== scarab
# A dark, oil-sheened sacred beetle with a gold-edged shell and a spiked,
# fan-shaped head. They pour out of the sand when the Pharaoh calls.
SHELL = (34, 52, 58)
SHEEN = (60, 150, 130)
SHEEN2 = (90, 70, 150)


def _scarab_shell(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            t = (i + j) / max(1, w + h - 2)
            c = mix(SHELL, SHEEN if t < 0.5 else SHEEN2, 0.25 + 0.3 * abs(0.5 - t))
            if face == "up" and i == w // 2:
                c = shade(SHELL, 0.6)  # the split between the wing cases
            if face == "up" and (i == 0 or i == w - 1):
                c = GOLD_D
            row.append(shade(c, 0.9 + 0.15 * rng.random()))
        rows.append(row)
    return rows


def _scarab_head(face, w, h, rng):
    rows = [[shade(SHELL, 0.85 + 0.15 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face == "north" and w > 2:
        rows[0][0] = rows[0][w - 1] = (210, 60, 40)  # red eyes
    return rows


SCARAB_PAINT = {"shell": _scarab_shell, "head": _scarab_head, "rake": _stripes([GOLD_D, SHELL], vertical=True),
                "leg": noise((26, 30, 32), 0.3), "belly": noise((50, 44, 40), 0.2)}


def scarab_model():
    atlas = Atlas(32, 32, SCARAB_PAINT, seed=9)
    m = Model(atlas)
    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, 2, 0], [
        ([-3, 1, -3], [6, 3, 7], "shell"),
        ([-2.5, 0.75, -2.5], [5, 0.5, 6], "belly"),
    ])
    m.bone("head", "body", [0, 2, -3], [
        ([-2, 1, -5], [4, 2, 2], "head"),
        ([-2.75, 1.25, -6], [5.5, 0.5, 1.25], "rake"),
    ])
    for side, s in (("r", -1), ("l", 1)):
        for i, z in enumerate((-2, 0.5, 3)):
            x = 2.5 * s
            m.bone(f"leg_{side}{i}", "body", [x, 1.5, z],
                   [([x if s > 0 else x - 3, 1.25, z - 0.25], [3, 0.5, 0.5], "leg")],
                   rotation=[0, [-30, 0, 30][i] * s, 30 * s])
    m.bone("wings", "body", [0, 4, -2], [
        ([-2.75, 3.6, -2], [2.75, 0.3, 6.5], "shell"),
        ([0, 3.6, -2], [2.75, 0.3, 6.5], "shell"),
    ])
    geo = m.geometry("geometry.mazacraft.scarab", visible=(1, 1, 0.3))
    atlas.pack()
    return geo, atlas


# ====================================================================== mummy animations
# Rotations add to the rest pose. Arms and shins point down: -x swings them
# forward. Thighs: -x lifts the knee. Torso and head point up: +x bows them.
M_WALK = "q.modified_distance_moved * 30"
M_AMP = "math.min(q.modified_move_speed * 5, 1)"
M_POSES = ["rise", "swipe", "lash_windup", "lash", "summon", "stagger", "enrage", "die"]
LASH_LEN = 12  # blocks


def mummy_animations():
    A = {}
    # A dragging, lopsided shamble: the right leg stiff, the left one limping.
    walk = {
        "thigh_r": {"rotation": [f"math.sin({M_WALK}) * 22 * {M_AMP}", 0, 0]},
        "thigh_l": {"rotation": [f"-math.sin({M_WALK}) * 30 * {M_AMP}", 0, 0]},
        "shin_l": {"rotation": [f"math.max(0, math.sin({M_WALK})) * 30 * {M_AMP}", 0, 0]},
        "waist": {"rotation": [0, f"math.sin({M_WALK}) * 6 * {M_AMP}", f"math.cos({M_WALK}) * 5 * {M_AMP}"],
                  "position": [0, f"-math.abs(math.sin({M_WALK})) * 0.8 * {M_AMP}", 0]},
        "arm_r": {"rotation": [f"-math.sin({M_WALK}) * 12 * {M_AMP} + math.sin(q.life_time * 60) * 3", 0, 0]},
        "arm_l": {"rotation": [f"math.sin({M_WALK}) * 16 * {M_AMP} + math.sin(q.life_time * 55 + 40) * 3", 0, 0]},
        "forearm_l": {"rotation": [f"math.cos({M_WALK}) * 10 * {M_AMP}", 0, 0]},
        "torso": {"rotation": ["math.sin(q.life_time * 50) * 2", 0, 0]},
        "head": {"rotation": [0, 0, "math.sin(q.life_time * 33) * 6"]},
    }
    A["walk"] = {"loop": True, "bones": walk}
    A["look_at_target"] = {"loop": True, "bones": {"head": {"rotation": ["q.target_x_rotation * 0.6",
                                                                            "q.target_y_rotation * 0.8", 0]}}}
    # Loose bandages always flutter; the lash is hidden unless lashing.
    A["tatters"] = {"loop": True, "bones": {
        "streamer": {"rotation": ["-20 + math.sin(q.life_time * 120) * 8", 0, "math.sin(q.life_time * 70) * 6"]},
        "tatter_r": {"rotation": [0, 0, "-10 + math.sin(q.life_time * 140) * 10"]},
        "tatter_l": {"rotation": [0, 0, "10 + math.sin(q.life_time * 130 + 50) * 10"]},
    }}
    A["hide_lash"] = {"loop": True, "bones": {"lash": {"scale": 0}}}

    # Rising from the sarcophagus: kneeling with arms crossed on the chest,
    # it stands, throws its arms wide and roars.
    kneel = {"thigh_r": [-10, 0, 0], "thigh_l": [-10, 0, 0], "shin_r": [90, 0, 0], "shin_l": [90, 0, 0],
             "torso": [-22, 0, 0], "head": [30, 0, 0],
             "arm_r": [-20, 0, 0], "arm_l": [-20, 0, 0], "forearm_r": [-90, 60, 0], "forearm_l": [-90, -60, 0]}
    stand = {k: [0, 0, 0] for k in kneel}
    wide = dict(stand, arm_r=[-40, 0, 60], arm_l=[-40, 0, -60], forearm_r=[-30, 0, 0], forearm_l=[-30, 0, 0],
                head=[-30, 0, 0], torso=[-16, 0, 0])
    A["rise"] = {"loop": "hold_on_last_frame", "animation_length": 2.6, "bones": frames(
        (0.0, kneel, {"root": [0, -8, 0]}), (0.6, kneel, {"root": [0, -8, 0]}),
        (1.4, stand, {"root": [0, 0, 0]}), (1.8, wide, {"root": [0, 0, 0]}),
        (2.3, wide, {"root": [0, 0, 0]}), (2.6, stand, {"root": [0, 0, 0]}))}

    # Crook swipe: the right arm winds up high and backhands down across.
    up = {"arm_r": [-170, 0, 20], "forearm_r": [-20, 0, 0], "torso": [-10, 25, 0], "crook": [0, 0, 0]}
    down = {"arm_r": [-50, 0, -50], "forearm_r": [-10, 0, 0], "torso": [18, -30, 0], "crook": [40, 0, 0]}
    rest = {k: [0, 0, 0] for k in up}
    A["swipe"] = {"loop": "hold_on_last_frame", "animation_length": 0.9, "bones": frames(
        (0.0, rest), (0.35, up), (0.5, down), (0.65, down), (0.9, rest))}

    # Bandage lash. Windup: the left arm draws back, the body twists, trembling.
    A["lash_windup"] = {"loop": "hold_on_last_frame", "animation_length": 0.5, "bones": {
        "arm_l": {"rotation": {"0.00": [0, 0, 0], "0.40": ["60 + math.sin(q.anim_time * 2000) * 4", 0, -25]}},
        "forearm_l": {"rotation": {"0.00": [0, 0, 0], "0.40": [-50, 0, 0]}},
        "torso": {"rotation": {"0.00": [0, 0, 0], "0.40": [-6, -30, 0]}},
        "head": {"rotation": {"0.00": [0, 0, 0], "0.40": [-10, 20, 0]}},
    }}
    # The lash: arm flung forward, the strip shoots out LASH_LEN blocks and
    # snaps back.
    full = LASH_LEN
    A["lash"] = {"loop": "hold_on_last_frame", "animation_length": 0.9, "bones": {
        "arm_l": {"rotation": {"0.00": [60, 0, -25], "0.12": [-95, 0, -5], "0.60": [-90, 0, -5], "0.90": [0, 0, 0]}},
        "forearm_l": {"rotation": {"0.00": [-50, 0, 0], "0.12": [0, 0, 0], "0.90": [0, 0, 0]}},
        "torso": {"rotation": {"0.00": [-6, -30, 0], "0.12": [12, 20, 0], "0.60": [12, 20, 0], "0.90": [0, 0, 0]}},
        "lash": {"scale": {"0.00": [1, 1, 0], "0.12": [1, 1, full], "0.45": [1, 1, full], "0.75": [1, 1, 0.2],
                           "0.90": [1, 1, 0]},
                 "rotation": {"0.00": [0, 0, 0], "0.12": [0, 0, 0],
                              "0.45": ["math.sin(q.anim_time * 1800) * 1.5", 0, 0]}},
    }}

    # Summoning the scarabs: both arms raised high, crook aloft, trembling.
    A["summon"] = {"loop": True, "bones": {
        "arm_r": {"rotation": ["-160 + math.sin(q.life_time * 900) * 4", 0, -10]},
        "arm_l": {"rotation": ["-160 + math.sin(q.life_time * 900 + 90) * 4", 0, 10]},
        "forearm_r": {"rotation": [-10, 0, 0]}, "forearm_l": {"rotation": [-10, 0, 0]},
        "torso": {"rotation": [-18, 0, 0]}, "head": {"rotation": [-35, "math.sin(q.life_time * 200) * 8", 0]},
    }}
    # A jar shatters: it reels back clutching its head.
    reel = {"torso": [-26, 0, 12], "head": [-20, 0, -15], "arm_l": [-150, 0, 40], "forearm_l": [-70, 0, 0],
            "arm_r": [20, 0, 30], "thigh_r": [-20, 0, 0], "shin_r": [30, 0, 0]}
    A["stagger"] = {"loop": "hold_on_last_frame", "animation_length": 1.2, "bones": frames(
        (0.0, {k: [0, 0, 0] for k in reel}), (0.15, reel), (0.9, reel), (1.2, {k: [0, 0, 0] for k in reel}))}
    # The last jar is gone: it throws its arms wide and shakes with fury.
    spread = {"arm_r": [-60, 0, 70], "arm_l": [-60, 0, -70], "forearm_r": [-40, 0, 0], "forearm_l": [-40, 0, 0],
              "torso": [-25, 0, 0], "head": [-40, 0, 0]}
    shake = {b: {"rotation": {"0.00": [0, 0, 0], "0.25": r, "1.30": r, "1.60": [0, 0, 0]}} for b, r in spread.items()}
    shake["waist"] = {"position": [f"math.sin(q.anim_time * 3000) * 0.4", 0, 0]}
    A["enrage"] = {"loop": "hold_on_last_frame", "animation_length": 1.6, "bones": shake}
    # Death: it sinks to its knees, collapses forward and crumbles into the sand.
    k1 = dict(kneel, arm_r=[10, 0, 10], arm_l=[10, 0, -10], forearm_r=[0, 0, 0], forearm_l=[0, 0, 0],
              head=[-30, 0, 0], torso=[-10, 0, 0])
    k2 = dict(k1, torso=[50, 0, 0], head=[30, 0, 10], arm_r=[-30, 0, 20], arm_l=[-30, 0, -20])
    A["die"] = {"loop": "hold_on_last_frame", "animation_length": 4.0, "bones": frames(
        (0.0, {k: [0, 0, 0] for k in k2}, {"root": [0, 0, 0]}),
        (0.6, k1, {"root": [0, -8, 0]}), (1.6, k1, {"root": [0, -8, 0]}),
        (2.2, k2, {"root": [0, -10, 0]}), (4.0, k2, {"root": [0, -34, 0]}))}
    return {"format_version": "1.8.0",
            "animations": {f"animation.mazacraft.mummy_pharaoh.{k}": v for k, v in A.items()}}


# ====================================================================== client side
def mummy_controller():
    def is_(p):
        return f"q.property('mazacraft:pose') == '{p}'"
    states = {"default": {"animations": ["walk", "look_at_target", "hide_lash"], "blend_transition": 0.2,
                          "transitions": [{p: is_(p)} for p in M_POSES]}}
    for p in M_POSES:
        states[p] = {
            "animations": [p] + ([] if p == "lash" else ["hide_lash"]),
            "blend_transition": {"swipe": 0.08, "lash": 0.04, "die": 0.3}.get(p, 0.15),
            "transitions": [{"default": is_("none")}] + [{q: is_(q)} for q in M_POSES if q != p],
        }
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.mazacraft.mummy_pharaoh.pose": {"initial_state": "default", "states": states}}}


def mummy_client():
    anims = {p: f"animation.mazacraft.mummy_pharaoh.{p}"
             for p in ["walk", "look_at_target", "tatters", "hide_lash"] + M_POSES}
    anims["pose"] = "controller.animation.mazacraft.mummy_pharaoh.pose"
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "mazacraft:mummy_pharaoh",
        "materials": {"default": "entity_emissive_alpha"},
        "textures": {f"wraps{k}": f"textures/entity/mazacraft/mummy_pharaoh_{k}" for k in range(5)},
        "geometry": {"default": "geometry.mazacraft.mummy_pharaoh"},
        "animations": anims,
        "scripts": {"animate": ["tatters", "pose"]},
        "render_controllers": ["controller.render.mazacraft.mummy_pharaoh"],
    }}}


def jar_client():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "mazacraft:canopic_jar",
        "materials": {"default": "entity_emissive_alpha"},
        "textures": {"default": "textures/entity/mazacraft/canopic_jar"},
        "geometry": {"default": "geometry.mazacraft.canopic_jar"},
        "animations": {"wobble": "animation.mazacraft.canopic_jar.wobble"},
        "scripts": {"animate": ["wobble"]},
        "render_controllers": ["controller.render.mazacraft.canopic_jar"],
    }}}


def scarab_client():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "mazacraft:scarab",
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/mazacraft/scarab"},
        "geometry": {"default": "geometry.mazacraft.scarab"},
        "animations": {"walk": "animation.mazacraft.scarab.walk", "emerge": "animation.mazacraft.scarab.emerge"},
        "scripts": {"animate": ["walk", {"emerge": "q.life_time < 0.6"}]},
        "render_controllers": ["controller.render.default"],
        "spawn_egg": {"base_color": "#22343A", "overlay_color": "#B27E1E"},
    }}}


def small_animations():
    jar = {"wobble": {"loop": True, "bones": {"jar": {"rotation": [
        "q.hurt_time > 0 ? math.sin(q.life_time * 2400) * 7 : 0", 0,
        "q.hurt_time > 0 ? math.cos(q.life_time * 2000) * 7 : 0"]}}}}
    walk = "q.modified_distance_moved * 90"
    bones = {"body": {"position": [0, f"math.abs(math.sin({walk})) * 0.3", 0]}}
    for side, s in (("r", -1), ("l", 1)):
        for i in range(3):
            ph = 0 if (i + (s > 0)) % 2 == 0 else 180
            bones[f"leg_{side}{i}"] = {"rotation": [0, f"math.sin({walk} + {ph}) * 28", f"math.max(0, math.cos({walk} + {ph})) * 18 * {s}"]}
    scarab = {
        "walk": {"loop": True, "bones": bones},
        "emerge": {"loop": "hold_on_last_frame", "animation_length": 0.6, "bones": {
            "root": {"position": {"0.00": [0, -5, 0], "0.50": [0, 0, 0]}},
            "body": {"rotation": {"0.00": [-30, 0, 0], "0.50": [0, 0, 0]}}}},
    }
    return ({"format_version": "1.8.0", "animations": {f"animation.mazacraft.canopic_jar.{k}": v for k, v in jar.items()}},
            {"format_version": "1.8.0", "animations": {f"animation.mazacraft.scarab.{k}": v for k, v in scarab.items()}})


def render_controllers():
    lids = [{f"lid_{name}": f"q.property('mazacraft:lid') == {i}"} for i, name in enumerate(LIDS)]
    return {"format_version": "1.8.0", "render_controllers": {
        # The Pharaoh's bandages tear away with every jar that breaks.
        "controller.render.mazacraft.mummy_pharaoh": {
            "arrays": {"textures": {"Array.wraps": [f"Texture.wraps{k}" for k in range(5)]}},
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "textures": ["Array.wraps[q.property('mazacraft:wraps')]"],
        },
        "controller.render.mazacraft.canopic_jar": {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "textures": ["Texture.default"],
            "part_visibility": [{"lid_*": False}] + lids,
        },
    }}


# ====================================================================== behaviour
NO_HURT = [{"cause": c, "deals_damage": "no"} for c in ("fall", "suffocation", "drowning", "fly_into_wall")]


def mummy_entity():
    target = {"priority": 2, "must_see": False, "reselect_targets": True, "within_radius": 40,
              "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"},
                                "max_dist": 40}]}
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {
            "identifier": "mazacraft:mummy_pharaoh", "is_spawnable": False, "is_summonable": True,
            "spawn_category": "monster",
            "properties": {
                "mazacraft:pose": {"type": "enum", "values": ["none"] + M_POSES, "default": "rise", "client_sync": True},
                "mazacraft:wraps": {"type": "int", "range": [0, 4], "default": 0, "client_sync": True},
            },
        },
        "component_groups": {
            # Lying still: rising from the sarcophagus, or dying.
            "mazacraft:dormant": {"minecraft:knockback_resistance": {"value": 1}},
            "mazacraft:hunting": {
                "minecraft:behavior.hurt_by_target": {"priority": 1},
                "minecraft:behavior.nearest_attackable_target": target,
                "minecraft:behavior.melee_box_attack": {"priority": 3, "speed_multiplier": 1.0, "track_target": True,
                                                        "cooldown_time": 1.25},
                "minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.7},
                "minecraft:behavior.look_at_player": {"priority": 8, "look_distance": 16, "probability": 0.05},
                "minecraft:knockback_resistance": {"value": 0.6},
            },
        },
        "components": {
            "minecraft:type_family": {"family": ["mummy_pharaoh", "boss", "undead", "monster", "mob"]},
            "minecraft:health": {"value": 150, "max": 150},
            "minecraft:boss": {"name": "Mummy Pharaoh", "hud_range": 48, "should_darken_sky": False},
            "minecraft:attack": {"damage": 5},
            "minecraft:collision_box": {"width": 0.8, "height": 2.4},
            "minecraft:movement": {"value": 0.22},
            "minecraft:movement.basic": {},
            "minecraft:navigation.walk": {"can_path_over_water": False, "avoid_damage_blocks": False,
                                          "can_open_doors": False},
            "minecraft:jump.static": {},
            "minecraft:physics": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            "minecraft:damage_sensor": {"triggers": NO_HURT},
            "minecraft:follow_range": {"value": 48, "max": 48},
            "minecraft:experience_reward": {"on_death": "0"},
            "minecraft:loot": {"table": "loot_tables/empty.json"},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:ambient_sound_interval": {"value": 6, "range": 8, "event_name": "ambient"},
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:persistent": {},
        },
        "events": {
            "minecraft:entity_spawned": {"add": {"component_groups": ["mazacraft:dormant"]}},
            "mazacraft:hunt": {"remove": {"component_groups": ["mazacraft:dormant"]},
                               "add": {"component_groups": ["mazacraft:hunting"]}},
            "mazacraft:still": {"remove": {"component_groups": ["mazacraft:hunting"]},
                                "add": {"component_groups": ["mazacraft:dormant"]}},
        },
    }}


def jar_entity():
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {
            "identifier": "mazacraft:canopic_jar", "is_spawnable": False, "is_summonable": True,
            "spawn_category": "ambient",
            "properties": {"mazacraft:lid": {"type": "int", "range": [0, 3], "default": 0, "client_sync": True}},
        },
        "components": {
            "minecraft:type_family": {"family": ["canopic_jar", "inanimate"]},
            "minecraft:health": {"value": 10, "max": 10},
            "minecraft:collision_box": {"width": 0.55, "height": 0.95},
            "minecraft:knockback_resistance": {"value": 1},
            "minecraft:physics": {},
            "minecraft:damage_sensor": {"triggers": NO_HURT + [{"cause": "fire", "deals_damage": "no"},
                                                               {"cause": "fire_tick", "deals_damage": "no"},
                                                               {"cause": "lava", "deals_damage": "no"}]},
            "minecraft:fire_immune": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
            "minecraft:loot": {"table": "loot_tables/empty.json"},
            "minecraft:persistent": {},
        },
        "component_groups": {},
        "events": {},
    }}


def scarab_entity():
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": "mazacraft:scarab", "is_spawnable": True, "is_summonable": True,
                        "spawn_category": "monster"},
        "component_groups": {"mazacraft:crumble": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["scarab", "arthropod", "monster", "mob"]},
            "minecraft:health": {"value": 4, "max": 4},
            "minecraft:attack": {"damage": 2},
            "minecraft:collision_box": {"width": 0.55, "height": 0.35},
            "minecraft:movement": {"value": 0.32},
            "minecraft:movement.basic": {},
            "minecraft:navigation.walk": {"avoid_water": True},
            "minecraft:jump.static": {},
            "minecraft:can_climb": {},
            "minecraft:physics": {},
            "minecraft:pushable_by_entity": {},
            "minecraft:pushable_by_block": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:damage_sensor": {"triggers": [{"cause": "fall", "deals_damage": "no"}]},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? 1 : 0"},
            "minecraft:loot": {"table": "loot_tables/empty.json"},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.hurt_by_target": {"priority": 1},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 2, "must_see": False, "reselect_targets": True, "within_radius": 24,
                "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"},
                                  "max_dist": 24}]},
            "minecraft:behavior.leap_at_target": {"priority": 3, "yd": 0.3, "must_be_on_ground": True},
            "minecraft:behavior.melee_box_attack": {"priority": 4, "speed_multiplier": 1.2, "track_target": True},
            "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8},
            # They crumble back into sand after a while.
            "minecraft:timer": {"looping": False, "time": [35, 50], "randomInterval": True,
                                "time_down_event": {"event": "mazacraft:crumble", "target": "self"}},
            "minecraft:ambient_sound_interval": {"value": 4, "range": 6, "event_name": "ambient"},
        },
        "events": {"mazacraft:crumble": {"add": {"component_groups": ["mazacraft:crumble"]}}},
    }}


# ====================================================================== items, loot, particles
KHOPESH_ICON = [
    "................",
    ".....OOOOO......",
    "...OOyyyyyOO....",
    "..OyyYYYYYyyO...",
    ".OyYYOOOOOYYyO..",
    ".OyYO.....OOYO..",
    ".OyYO.......OO..",
    "..OyYO..........",
    "...OyYO.........",
    "....OyYO........",
    ".....OyYO.......",
    "......OGGO......",
    ".......GBG......",
    "........BB......",
    ".........BB.....",
    "..........KK....",
]
ITEM_PAL = {"O": (92, 56, 24), "y": (252, 220, 130), "Y": (214, 156, 58), "G": (244, 196, 64),
            "B": (66, 44, 30), "K": (34, 66, 156)}


def khopesh_item():
    return {"format_version": "1.21.90", "minecraft:item": {
        "description": {"identifier": "mazacraft:khopesh", "menu_category": {"category": "equipment"}},
        "components": {
            "minecraft:display_name": {"value": "item.mazacraft:khopesh.name"},
            "minecraft:icon": {"textures": {"default": "mazacraft_khopesh"}},
            "minecraft:max_stack_size": 1,
            "minecraft:hand_equipped": True,
            "minecraft:damage": {"value": 7},
            "minecraft:durability": {"max_durability": 750},
            "minecraft:enchantable": {"slot": "sword", "value": 20},
            "minecraft:rarity": {"value": "rare"},
            "minecraft:can_destroy_in_creative": False,
            "minecraft:repairable": {"repair_items": [{"items": ["minecraft:gold_ingot"], "repair_amount": 190}]},
            "minecraft:tags": {"tags": ["minecraft:is_sword", "minecraft:is_tool"]},
            "mazacraft:khopesh": {},
        }}}


def particles():
    def mote(identifier, colour, count, speed, gravity, life, size, material="particles_add"):
        return {"format_version": "1.10.0", "particle_effect": {
            "description": {"identifier": identifier,
                            "basic_render_parameters": {"material": material,
                                                        "texture": "textures/particle/mazacraft_sparkle"}},
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": count},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_sphere": {"radius": 0.15, "direction": "outwards"},
                "minecraft:particle_lifetime_expression": {"max_lifetime": f"{life} + variable.particle_random_1 * {life}"},
                "minecraft:particle_initial_speed": f"{speed} * (0.5 + variable.particle_random_2)",
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, gravity, 0],
                                                      "linear_drag_coefficient": 2},
                "minecraft:particle_appearance_billboard": {
                    "size": [f"{size} * (1 - v.particle_age / v.particle_lifetime)"] * 2,
                    "facing_camera_mode": "lookat_xyz",
                    "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
                "minecraft:particle_appearance_tinting": {"color": colour},
            }}}
    out = {
        # A drifting golden mote; the script lays them in a line from each
        # jar to the Pharaoh, so you can see what protects it.
        "pharaoh_tether": mote("mazacraft:pharaoh_tether", [1.0, 0.8, 0.3, 0.9], 1, 0.15, 0.6, 0.45, 0.12),
        # Golden sparks when a guarded blow glances off.
        "pharaoh_ward": mote("mazacraft:pharaoh_ward", [1.0, 0.85, 0.35, 1.0], 9, 3.0, -6, 0.25, 0.1),
        # Turquoise wisps from a jar as it breaks.
        "jar_spirit": mote("mazacraft:jar_spirit", [0.35, 0.95, 0.85, 1.0], 14, 1.4, 1.2, 0.6, 0.16),
    }
    # Shards of alabaster and scraps of linen.
    out["jar_shards"] = _shards("mazacraft:jar_shards", "textures/blocks/calcite", 16, 18)
    out["linen_scraps"] = _shards("mazacraft:linen_scraps", "textures/blocks/wool_colored_white", 12, 10, fall=-3)
    return out


def _shards(identifier, texture, count, speed10, fall=-14):
    uv = ["math.floor(variable.particle_random_3 * 13)", "math.floor(variable.particle_random_4 * 13)"]
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": identifier,
                        "basic_render_parameters": {"material": "particles_alpha", "texture": texture}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": count},
            "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_sphere": {"radius": 0.3, "direction": "outwards"},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "0.8 + variable.particle_random_1 * 0.8"},
            "minecraft:particle_initial_speed": f"{speed10 / 10} * (0.4 + variable.particle_random_2)",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, fall, 0], "linear_drag_coefficient": 1.5},
            "minecraft:particle_motion_collision": {"collision_radius": 0.05, "coefficient_of_restitution": 0.2,
                                                    "collision_drag": 4},
            "minecraft:particle_appearance_billboard": {
                "size": [0.08, 0.08], "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": 16, "texture_height": 16, "uv": uv, "uv_size": [3, 3]}},
            "minecraft:particle_appearance_lighting": {},
        }}}


SOUNDS = {
    "mazacraft:mummy_pharaoh": {"volume": 1.2, "pitch": [0.5, 0.6], "events": {
        "ambient": "mob.husk.ambient", "hurt": "mob.husk.hurt", "death": "mob.husk.death",
        "step": {"sound": "mob.husk.step", "volume": 0.5, "pitch": 0.7}}},
    "mazacraft:canopic_jar": {"volume": 1.0, "pitch": [0.9, 1.1], "events": {
        "hurt": "block.decorated_pot.insert_fail", "death": "break.decorated_pot"}},
    "mazacraft:scarab": {"volume": 0.7, "pitch": [1.5, 1.8], "events": {
        "ambient": "mob.silverfish.say", "hurt": "mob.silverfish.hit", "death": "mob.silverfish.kill",
        "step": {"sound": "mob.silverfish.step", "volume": 0.3, "pitch": 1.8}}},
}

NAMES = {
    "entity.mazacraft:mummy_pharaoh.name": "Mummy Pharaoh",
    "entity.mazacraft:canopic_jar.name": "Canopic Jar",
    "entity.mazacraft:scarab.name": "Scarab",
    "item.spawn_egg.entity.mazacraft:scarab.name": "Scarab Spawn Egg",
    "item.mazacraft:khopesh.name": "Khopesh",
    "tile.mazacraft:pyramid_marker.name": "Great Pyramid Marker",
}

PYRAMID_CHANCE = 360  # one marker per this many desert chunks; most are then turned down


# ====================================================================== output
def write_all(BP, RP, png):
    import desert_assets as D

    def dump(root, rel, obj):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2) + "\n")

    def image(rel, w, h, px):
        p = RP / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(png(w, h, px))

    geo, atlas = mummy_model()
    dump(RP, "models/entity/mummy_pharaoh.geo.json", geo)
    for k in range(5):
        image(f"textures/entity/mazacraft/mummy_pharaoh_{k}.png", atlas.w, atlas.h, mummy_stage(atlas, k))
    dump(RP, "animations/mummy_pharaoh.animation.json", mummy_animations())
    dump(RP, "animation_controllers/mummy_pharaoh.animation_controllers.json", mummy_controller())
    dump(RP, "entity/mummy_pharaoh.entity.json", mummy_client())
    dump(BP, "entities/mummy_pharaoh.json", mummy_entity())

    geo, atlas = canopic_jar_model()
    dump(RP, "models/entity/canopic_jar.geo.json", geo)
    image("textures/entity/mazacraft/canopic_jar.png", atlas.w, atlas.h, jar_glow(atlas))
    dump(RP, "entity/canopic_jar.entity.json", jar_client())
    dump(BP, "entities/canopic_jar.json", jar_entity())

    geo, atlas = scarab_model()
    dump(RP, "models/entity/scarab.geo.json", geo)
    image("textures/entity/mazacraft/scarab.png", atlas.w, atlas.h, atlas.px)
    dump(RP, "entity/scarab.entity.json", scarab_client())
    dump(BP, "entities/scarab.json", scarab_entity())

    jar_anims, scarab_anims = small_animations()
    dump(RP, "animations/canopic_jar.animation.json", jar_anims)
    dump(RP, "animations/scarab.animation.json", scarab_anims)
    dump(RP, "render_controllers/pyramid.render_controllers.json", render_controllers())

    dump(BP, "items/khopesh.json", khopesh_item())
    textures = json.loads((RP / "textures/item_texture.json").read_text())
    w, h, px = icon(KHOPESH_ICON, ITEM_PAL)
    image("textures/items/mazacraft/khopesh.png", w, h, px)
    textures["texture_data"]["mazacraft_khopesh"] = {"textures": "textures/items/mazacraft/khopesh"}
    dump(RP, "textures/item_texture.json", textures)
    for name, p in particles().items():
        dump(RP, f"particles/{name}.json", p)

    # The pyramid marker uses the desert site component and feature helpers.
    dump(BP, "blocks/pyramid_marker.block.json", D.marker_block("pyramid_marker", "pyramid"))
    dump(BP, "features/pyramid_feature.json", D.feature("pyramid"))
    dump(BP, "feature_rules/pyramid_rule.json", D.feature_rule("pyramid", PYRAMID_CHANCE))
    (BP / "functions" / "mazacraft" / "pyramid.mcfunction").write_text("scriptevent mazacraft:pyramid\n")

    sounds = json.loads((RP / "sounds.json").read_text())
    sounds["entity_sounds"]["entities"].update(SOUNDS)
    dump(RP, "sounds.json", sounds)
    lang = RP / "texts/en_US.lang"
    lines = [l for l in lang.read_text().splitlines() if l.split("=")[0] not in NAMES]
    lang.write_text("\n".join(lines + [f"{k}={v}" for k, v in NAMES.items()]) + "\n")
