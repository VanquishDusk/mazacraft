"""Generated assets for the Prehistoric dimension (V15): the Fossil Portal,
Prototaxites (the giant fungus that towered over the first land plants) and
three of those first plants: Cooksonia, Rhynia and Asteroxylon. Also the
dimension's haze (fog), its particles and the block sounds.

All textures are 16x16 pixel art in the game's own style. Called from build.py.
"""
import colorsys
import json
import math
import random

TERRAIN = "textures/terrain_texture.json"


# ------------------------------------------------------------- helpers
def clamp(v):
    return max(0, min(255, int(v)))


def shade(c, k):
    return tuple(clamp(v * k) for v in c[:3])


def mix(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


def blank(w=16, h=16):
    return [[(0, 0, 0, 0) for _ in range(w)] for _ in range(h)]


def opaque(rows):
    return [[(c[0], c[1], c[2], 255) for c in r] for r in rows]


# ---------------------------------------------------------- Prototaxites
# A pale grey-brown trunk of tightly packed fungal tubes: fine vertical
# fibres on the side, and concentric growth rings on the cut top, the way the
# fossils look in cross-section.
PROTO = (150, 138, 118)


def proto_side(seed=3):
    """Smooth, faintly streaked grey-tan, mottled with olive and brown, like
    the trunks in reconstructions of a Prototaxites grove."""
    rng = random.Random(seed)
    blot = [[0.0] * 16 for _ in range(16)]
    for _ in range(7):  # soft blotches (wrapping, so the bark tiles)
        cx, cy, r, k = rng.random() * 16, rng.random() * 16, 2 + rng.random() * 3, rng.choice((-1, 1)) * (0.5 + 0.5 * rng.random())
        for y in range(16):
            for x in range(16):
                dx = min(abs(x - cx), 16 - abs(x - cx))
                dy = min(abs(y - cy), 16 - abs(y - cy))
                blot[y][x] += k * max(0.0, 1 - math.hypot(dx, dy) / r)
    streak = [0.96 + 0.08 * rng.random() for _ in range(16)]
    olive = (128, 128, 100)
    brown = (138, 118, 92)
    rows = []
    for y in range(16):
        row = []
        for x in range(16):
            b = blot[y][x]
            c = mix(PROTO, olive if b < 0 else brown, min(1.0, abs(b)) * 0.55)
            c = shade(c, streak[x] * (0.96 + 0.07 * rng.random()))
            if rng.random() < 0.03:
                c = shade(c, 0.86)
            row.append(c + (255,))
        rows.append(row)
    return rows


def proto_top(seed=5):
    rng = random.Random(seed)
    rows = []
    for y in range(16):
        row = []
        for x in range(16):
            r = math.hypot(x - 7.5, y - 7.5)
            ring = 0.5 + 0.5 * math.cos(r * 2.0 + rng.random() * 0.4)
            k = 0.86 + 0.2 * ring + 0.05 * rng.random()
            c = shade(PROTO, k)
            if r > 7.2:
                c = shade(PROTO, 0.72 + 0.08 * rng.random())  # the rind
            row.append(c + (255,))
        rows.append(row)
    return rows


# ------------------------------------------------------------- plants
STEM = (84, 112, 56)
STEM_DARK = (62, 96, 40)
STEM_PALE = (114, 136, 72)
SPORANGIUM = (168, 86, 44)
SPORANGIUM_DARK = (142, 70, 30)


def _line(px, x0, y0, x1, y1, col):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        x = round(x0 + (x1 - x0) * i / steps)
        y = round(y0 + (y1 - y0) * i / steps)
        if 0 <= x < 16 and 0 <= y < 16:
            px[y][x] = col + (255,)


# V21: the plants are shaded like vanilla foliage: stems darker at the foot
# and lighter at the tips, two pixels thick low down with a shadow side, and
# spore cases rounded with a lit top and a dark underside.
def _put(px, x, y, col, over=True):
    if 0 <= x < 16 and 0 <= y < 16 and (over or px[y][x][3] == 0):
        px[y][x] = tuple(col[:3]) + (255,)


def _tone(col, y):
    """A colour darker near the ground and lighter up top."""
    return mix(shade(col, 0.72), shade(col, 1.14), (15 - y) / 15)


def _stem(px, x0, y0, x1, y1, col, thick=-1):
    """A stem from (x0, y0) up to (x1, y1); below row `thick` it is two pixels
    wide, the right one in shadow."""
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        x = round(x0 + (x1 - x0) * i / steps)
        y = round(y0 + (y1 - y0) * i / steps)
        c = _tone(col, y)
        _put(px, x, y, c)
        if y > thick >= 0:
            _put(px, x + 1, y, shade(c, 0.74), over=False)


def _pod(px, x, y, w, h, col):
    """A rounded spore case, top-left corner (x, y): lit on top, dark below."""
    for dy in range(h):
        for dx in range(w):
            if w > 2 and h > 2 and dx in (0, w - 1) and dy in (0, h - 1):
                continue      # round off the corners of bigger pods
            k = 1.0
            if dy == 0:
                k = 1.22 if dx < w - 1 or w == 1 else 1.08
            elif dy == h - 1:
                k = 0.7
            elif dx == w - 1:
                k = 0.86
            _put(px, x + dx, y + dy, shade(col, k))


def cooksonia():
    """Little leafless stems that fork in two, each branch tipped with a
    round orange-brown spore case: the ground cover of the first land."""
    px = blank()
    rng = random.Random(11)
    for base_x, h in ((2, 7), (5, 11), (8, 13), (11, 9), (13, 6)):
        top = 15 - h
        fork = top + 3
        lean = rng.choice((-1, 0, 1))
        col = STEM if rng.random() < 0.6 else STEM_PALE
        _stem(px, base_x, 15, base_x + lean, fork, col, thick=12)
        for d in (-1, 1):
            tx = base_x + lean + d * 2
            _stem(px, base_x + lean, fork, tx, top + 2, col)
            _pod(px, tx - (1 if d < 0 else 0), top, 2, 2, SPORANGIUM)
    return px


def rhynia():
    """Taller, slender stems branching again and again, a few with long dark
    spore cases at the tips."""
    px = blank()
    rng = random.Random(17)

    def branch(x, y, length, angle, depth, col):
        x1 = x + math.sin(angle) * length
        y1 = y - math.cos(angle) * length
        _stem(px, round(x), round(y), round(x1), round(y1), col, thick=11 if depth == 2 else -1)
        if depth == 0 or y1 < 2:
            if rng.random() < 0.6:
                _pod(px, round(x1), round(y1) - 2, 1, 3, SPORANGIUM_DARK)
            return
        spread = 0.35 + 0.15 * rng.random()
        branch(x1, y1, length * 0.75, angle - spread, depth - 1, col)
        branch(x1, y1, length * 0.75, angle + spread, depth - 1, col)

    for i, bx in enumerate((3, 8, 12)):
        branch(bx, 15, 5 + rng.random() * 1.5, (rng.random() - 0.5) * 0.3, 2, STEM if i % 2 else STEM_PALE)
    return px


def asteroxylon():
    """A club-moss: upright stems clothed all over in tiny upturned leaves,
    the tips still curled."""
    px = blank()
    rng = random.Random(23)
    leaf = (58, 104, 44)
    for bx, h in ((3, 13), (8, 15), (12, 11)):
        lean = rng.choice((-1, 1)) * 0.12
        for i in range(h):
            y = 15 - i
            x = round(bx + lean * i)
            _put(px, x, y, _tone(STEM_DARK, y))
            for d in (-1, 1):
                if rng.random() < 0.85:
                    c = _tone(leaf, y)
                    _put(px, x + d, y, shade(c, 1.15 if d < 0 else 0.85), over=False)
                    if i > 2 and rng.random() < 0.45:   # leaf tip curving up and out
                        _put(px, x + 2 * d, y - 1, shade(c, 1.3 if d < 0 else 1.0), over=False)
        tx, ty = round(bx + lean * h), 15 - h
        for dx, dy in ((0, 0), (1, 0), (1, 1)):
            _put(px, tx + dx, ty + dy, (128, 172, 78))
    return px


RED_TIP = (160, 64, 38)
RED_TIP_DARK = (128, 46, 26)
PSILO_STEMS = (2, 6, 10, 13)  # where the stems cross from the lower block into the upper


def psilophyton():
    """The lower half of a Psilophyton: tall bare stems dotted with little
    spines, a few side branches."""
    px = blank()
    rng = random.Random(31)
    for i, x in enumerate(PSILO_STEMS):
        base = x + rng.choice((-1, 0, 1))
        col = STEM if i % 2 == 0 else STEM_PALE
        _stem(px, base, 15, x, 0, col, thick=8)
        for y in range(2, 14, 3):
            _put(px, x - 1 + 2 * ((y + i) % 2), y + rng.randrange(2), shade(_tone(col, y), 0.8), over=False)
        if rng.random() < 0.7:
            y = 4 + rng.randrange(6)
            d = rng.choice((-1, 1))
            _stem(px, x, y, x + 2 * d, y - 3, STEM_DARK)
    return px


def psilophyton_top():
    """The upper half: the stems fork and fork again, and every tip droops
    with a pair of spindle-shaped red-orange spore cases."""
    px = blank()
    rng = random.Random(37)

    def branch(x, y, length, angle, depth):
        x1 = x + math.sin(angle) * length
        y1 = y - math.cos(angle) * length
        _stem(px, round(x), round(y), round(x1), round(y1), STEM if depth % 2 else STEM_PALE)
        if depth == 0 or y1 < 3:
            _pod(px, round(x1), round(y1), 1, 3, RED_TIP)
            return
        spread = 0.32 + 0.2 * rng.random()
        branch(x1, y1, length * 0.7, angle - spread, depth - 1)
        branch(x1, y1, length * 0.7, angle + spread, depth - 1)

    for x in PSILO_STEMS:
        branch(x, 16, 6 + rng.random() * 2, (rng.random() - 0.5) * 0.25, 2)
    return px


def zosterophyllum():
    """A dense tuft of upright leafless stems, the upper part of each lined
    with little kidney-shaped yellow-orange spore cases on short stalks."""
    px = blank()
    rng = random.Random(41)
    for bx in (1, 3, 5, 7, 9, 11, 13):
        h = 9 + rng.randrange(6)
        lean = rng.choice((-1, 0, 0, 1))
        _stem(px, bx, 15, bx + lean, 15 - h, STEM if rng.random() < 0.6 else STEM_DARK, thick=12)
        for k in range(3):
            y = 15 - h + 1 + 3 * k
            side = 1 if (k + bx) % 2 else -2
            x = round(bx + lean * (15 - y) / h) + side
            _pod(px, x, y, 2, 1, (190, 130, 56) if k else (172, 104, 44))
    return px


# --------------------------------------------------------- Fossil Portal
PORTAL_GREEN = (26, 70, 34, 225)   # one flat, dark moss green


def fossil_portal_png(png, size=16):
    """The portal's sheet: plain dark green, no swirl and no animation."""
    return png(size, size, [[PORTAL_GREEN] * size for _ in range(size)])


# ---------------------------------------------------------------- blocks
def _block(identifier, components, states=None, permutations=None, category="nature", traits=None):
    desc = {"identifier": identifier, "menu_category": {"category": category}}
    if states:
        desc["states"] = states
    if traits:
        desc["traits"] = traits
    b = {"format_version": "1.21.90", "minecraft:block": {"description": desc, "components": components}}
    if permutations:
        b["minecraft:block"]["permutations"] = permutations
    return b


def portal_block():
    return {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "mazacraft:fossil_portal",
                "menu_category": {"category": "none", "is_hidden_in_commands": False},
                "states": {"mazacraft:axis": ["x", "z"]},
            },
            "components": {
                "mazacraft:fossil_portal": {},
                "minecraft:tick": {"interval_range": [20, 20], "looping": True},
                "minecraft:geometry": "geometry.mazacraft.rainbow_portal",
                "minecraft:material_instances": {"*": {
                    "texture": "mazacraft_fossil_portal", "render_method": "blend",
                    "face_dimming": False, "ambient_occlusion": False}},
                "minecraft:light_emission": 11,
                "minecraft:light_dampening": 0,
                "minecraft:collision_box": False,
                "minecraft:selection_box": False,
                "minecraft:destructible_by_mining": False,
                "minecraft:destructible_by_explosion": False,
                "minecraft:loot": "loot_tables/empty.json",
                "minecraft:map_color": "#B8893F",
            },
            "permutations": [{
                "condition": "query.block_state('mazacraft:axis') == 'z'",
                "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}},
            }],
        },
    }


def prototaxites_block():
    return _block("mazacraft:prototaxites", {
        "minecraft:geometry": "minecraft:geometry.full_block",
        "minecraft:material_instances": {
            "*": {"texture": "mazacraft_prototaxites_side", "render_method": "opaque"},
            "up": {"texture": "mazacraft_prototaxites_top", "render_method": "opaque"},
            "down": {"texture": "mazacraft_prototaxites_top", "render_method": "opaque"},
        },
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 2.0},
        "minecraft:destructible_by_explosion": {"explosion_resistance": 2},
        "minecraft:flammable": {"catch_chance_modifier": 5, "destroy_chance_modifier": 5},
        "minecraft:map_color": "#968A76",
    }, category="nature")


def prototaxites_cap_block():
    """The rounded top of a Prototaxites trunk."""
    return _block("mazacraft:prototaxites_cap", {
        "minecraft:geometry": "geometry.mazacraft.prototaxites_cap",
        "minecraft:material_instances": {
            "*": {"texture": "mazacraft_prototaxites_side", "render_method": "opaque"},
            "up": {"texture": "mazacraft_prototaxites_top", "render_method": "opaque"},
        },
        "minecraft:collision_box": {"origin": [-8, 0, -8], "size": [16, 12, 16]},
        "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 13, 16]},
        "minecraft:light_dampening": 0,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 2.0},
        "minecraft:destructible_by_explosion": {"explosion_resistance": 2},
        "minecraft:flammable": {"catch_chance_modifier": 5, "destroy_chance_modifier": 5},
        "minecraft:loot": "loot_tables/blocks/mazacraft/prototaxites.json",
        "minecraft:map_color": "#968A76",
    }, category="nature")


def cap_geometry():
    boxes = [([-8, 0, -8], [16, 5, 16]), ([-7, 5, -7], [14, 4, 14]), ([-5.5, 9, -5.5], [11, 2.5, 11]),
             ([-3.5, 11.5, -3.5], [7, 1.5, 7])]
    cubes = []
    for origin, size in boxes:
        w, h, d = size
        uv = {}
        for f in ("north", "south", "east", "west"):
            uv[f] = {"uv": [(16 - w) / 2, 16 - origin[1] - h], "uv_size": [w, h]}
        uv["up"] = {"uv": [(16 - w) / 2, (16 - d) / 2], "uv_size": [w, d]}
        uv["down"] = {"uv": [(16 - w) / 2, (16 - d) / 2], "uv_size": [w, d]}
        cubes.append({"origin": origin, "size": size, "uv": uv})
    return {
        "format_version": "1.21.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.mazacraft.prototaxites_cap", "texture_width": 16, "texture_height": 16},
            "bones": [{"name": "cap", "pivot": [0, 0, 0], "cubes": cubes}],
        }],
    }


# The rounded, tapering trunk of a Prototaxites is built from three shapes
# around (and above) a core of full blocks: slices on its four sides for the
# broad base, narrower round-ish trunk pieces for the upper part, and a
# rounded tip. One geometry per shape; block states pick which bone shows.
TRUNK_WIDTHS = [8, 10, 12, 14]
TIP_WIDTHS = [8, 10, 12, 14, 16]
SIDE_DEPTHS = [4, 8, 12]
TOWARD = ["north", "east", "south", "west"]
# V20: corner pieces fill the diagonals of a wide foot so it rounds off
# instead of making a plus shape. The corner named is the one of the block
# nearest the trunk.
CORNERS = ["north_east", "south_east", "south_west", "north_west"]


def _cube(x0, y0, z0, x1, y1, z1):
    """A box in block pixels (-8..8 across, 0..16 up), textured as the same
    slice of a whole block, so the bark runs on across the pieces."""
    w, h, d = x1 - x0, y1 - y0, z1 - z0
    v = 16 - y1
    uv = {
        "north": {"uv": [8 - x1, v], "uv_size": [w, h]},
        "south": {"uv": [x0 + 8, v], "uv_size": [w, h]},
        "east": {"uv": [8 - z1, v], "uv_size": [d, h]},
        "west": {"uv": [z0 + 8, v], "uv_size": [d, h]},
        "up": {"uv": [x0 + 8, z0 + 8], "uv_size": [w, d]},
        "down": {"uv": [x0 + 8, z0 + 8], "uv_size": [w, d]},
    }
    return {"origin": [x0, y0, z0], "size": [w, h, d], "uv": uv}


def _geo(identifier, bones):
    return {"format_version": "1.21.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": 16, "texture_height": 16},
        "bones": [{"name": n, "pivot": [0, 0, 0], "cubes": c} for n, c in bones]}]}


def tip_layers(w):
    """A rounded, slightly pointed top for a trunk w pixels across."""
    k = max(0.7, w / 16) * 1.25
    out, y = [], 0.0
    for shrink, h in ((0, 5), (2, 3), (4.5, 2.5), (7.5, 2), (10, 1.5)):
        lw = w - shrink * w / 16 * 1.0
        if lw < 2:
            break
        out.append((lw, y, y + h * k))
        y += h * k
    return out


def trunk_geometry():
    return _geo("geometry.mazacraft.prototaxites_trunk",
                [(f"w{w}", [_cube(-w / 2, 0, -w / 2, w / 2, 16, w / 2)]) for w in TRUNK_WIDTHS])


def tip_geometry():
    bones = []
    for w in TIP_WIDTHS:
        bones.append((f"w{w}", [_cube(-lw / 2, y0, -lw / 2, lw / 2, y1, lw / 2) for lw, y0, y1 in tip_layers(w)]))
    return _geo("geometry.mazacraft.prototaxites_tip", bones)


DIRS = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}


def piece_boxes(depth, toward):
    """The boxes for one piece of a wide foot: the part of a round foot of
    radius 8 + depth (centred on the trunk, one block over `toward`) that
    falls in this block, in 2-pixel steps, so the foot reads as round."""
    tx = tz = 0
    for part in toward.split("_"):
        dx, dz = DIRS[part]
        tx, tz = tx + dx, tz + dz
    cx, cz = 16 * tx, 16 * tz     # the trunk's centre, in this block's pixels
    r = 8 + depth
    bands = []
    for zb in range(-8, 8, 2):
        dz = zb + 1 - cz
        if abs(dz) >= r:
            bands.append(None)
            continue
        half = math.sqrt(r * r - dz * dz)
        x0 = max(-8, 2 * round((cx - half) / 2))
        x1 = min(8, 2 * round((cx + half) / 2))
        bands.append((x0, x1) if x1 > x0 else None)
    boxes = []   # [x0, z0, x1, z1]; bands with the same x range merge
    for i, band in enumerate(bands):
        if band is None:
            continue
        zb = -8 + 2 * i
        if boxes and boxes[-1][3] == zb and (boxes[-1][0], boxes[-1][2]) == band:
            boxes[-1][3] = zb + 2
        else:
            boxes.append([band[0], zb, band[1], zb + 2])
    boxes = [(x0, 0, z0, x1, 16, z1) for x0, z0, x1, z1 in boxes]
    return boxes or [(-1, 0, -1, 1, 16, 1)]


def side_geometry():
    return _geo("geometry.mazacraft.prototaxites_side",
                # Block models mirror x (+x in the model is west in the world),
                # so the boxes, worked out in world terms, are flipped in x here.
                [(f"d{d}_{t}", [_cube(-x1, y0, z0, -x0, y1, z1) for x0, y0, z0, x1, y1, z1 in piece_boxes(d, t)])
                 for d in SIDE_DEPTHS for t in TOWARD + CORNERS])


PROTO_MATS = {
    "*": {"texture": "mazacraft_prototaxites_side", "render_method": "opaque"},
    "up": {"texture": "mazacraft_prototaxites_top", "render_method": "opaque"},
    "down": {"texture": "mazacraft_prototaxites_top", "render_method": "opaque"},
}


# The foot pieces are bark all over: their tops are the sloping shoulders of
# the foot, not a cut end.
BARK_MATS = {"*": {"texture": "mazacraft_prototaxites_side", "render_method": "opaque"}}


def _proto_part(identifier, geometry, vis, states, perms, mats=PROTO_MATS):
    return _block(identifier, {
        "minecraft:geometry": {"identifier": geometry, "bone_visibility": vis},
        "minecraft:material_instances": mats,
        "minecraft:light_dampening": 0,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 2.0},
        "minecraft:destructible_by_explosion": {"explosion_resistance": 2},
        "minecraft:flammable": {"catch_chance_modifier": 5, "destroy_chance_modifier": 5},
        "minecraft:loot": "loot_tables/blocks/mazacraft/prototaxites.json",
        "minecraft:map_color": "#968A76",
    }, states=states, permutations=perms, category="none")


def trunk_block():
    q = lambda w: f"q.block_state('mazacraft:width') == {w}"
    perms = [{"condition": q(w), "components": {
        "minecraft:collision_box": {"origin": [-w / 2, 0, -w / 2], "size": [w, 16, w]},
        "minecraft:selection_box": {"origin": [-w / 2, 0, -w / 2], "size": [w, 16, w]}}} for w in TRUNK_WIDTHS]
    return _proto_part("mazacraft:prototaxites_trunk", "geometry.mazacraft.prototaxites_trunk",
                       {f"w{w}": q(w) for w in TRUNK_WIDTHS}, {"mazacraft:width": TRUNK_WIDTHS}, perms)


def tip_block():
    q = lambda w: f"q.block_state('mazacraft:width') == {w}"
    perms = []
    for w in TIP_WIDTHS:
        top = min(16, round(tip_layers(w)[-1][2]))
        perms.append({"condition": q(w), "components": {
            "minecraft:collision_box": {"origin": [-w / 2, 0, -w / 2], "size": [w, max(4, top - 2), w]},
            "minecraft:selection_box": {"origin": [-w / 2, 0, -w / 2], "size": [w, top, w]}}})
    return _proto_part("mazacraft:prototaxites_tip", "geometry.mazacraft.prototaxites_tip",
                       {f"w{w}": q(w) for w in TIP_WIDTHS}, {"mazacraft:width": TIP_WIDTHS}, perms)


def side_block():
    q = lambda d, t: f"q.block_state('mazacraft:depth') == {d} && q.block_state('mazacraft:toward') == '{t}'"
    perms = []
    for d in SIDE_DEPTHS:
        for t in TOWARD + CORNERS:
            bxs = piece_boxes(d, t)
            x0, z0 = min(b[0] for b in bxs), min(b[2] for b in bxs)
            x1, z1 = max(b[3] for b in bxs), max(b[5] for b in bxs)
            box = {"origin": [x0, 0, z0], "size": [x1 - x0, 16, z1 - z0]}
            perms.append({"condition": q(d, t), "components": {"minecraft:collision_box": box,
                                                               "minecraft:selection_box": box}})
    return _proto_part("mazacraft:prototaxites_side", "geometry.mazacraft.prototaxites_side",
                       {f"d{d}_{t}": q(d, t) for d in SIDE_DEPTHS for t in TOWARD + CORNERS},
                       {"mazacraft:depth": SIDE_DEPTHS, "mazacraft:toward": TOWARD + CORNERS}, perms,
                       mats=BARK_MATS)


PLANT_FLOORS = [
    "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:dirt_with_roots", "minecraft:grass_block", "minecraft:podzol",
    "minecraft:moss_block", "minecraft:mud", "minecraft:muddy_mangrove_roots", "minecraft:farmland", "minecraft:clay",
    "minecraft:sand", "minecraft:red_sand", "minecraft:gravel",
]


def plant_block(name, color):
    return _block(f"mazacraft:{name}", {
        "minecraft:geometry": "geometry.mazacraft.plant",
        "minecraft:material_instances": {"*": {"texture": f"mazacraft_{name}", "render_method": "alpha_test",
                                               "ambient_occlusion": False, "face_dimming": False}},
        "minecraft:collision_box": False,
        "minecraft:selection_box": {"origin": [-6, 0, -6], "size": [12, 13, 12]},
        "minecraft:light_dampening": 0,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 0},
        "minecraft:replaceable": {},
        "minecraft:flammable": {"catch_chance_modifier": 60, "destroy_chance_modifier": 100},
        "minecraft:placement_filter": {"conditions": [{"allowed_faces": ["up"], "block_filter": PLANT_FLOORS}]},
        "minecraft:map_color": color,
    }, category="nature")


def plant_geometry():
    """Two crossed planes, corner to corner like vanilla's cross, but each a
    single face: vanilla's cross draws a front and a back face on the same
    plane, and with alpha_test (which shows both sides) they z-fight."""
    half = 8 * math.sqrt(2)
    plane = {"origin": [-half, 0, 0], "size": [2 * half, 16, 0],
             "uv": {"north": {"uv": [0, 0], "uv_size": [16, 16]}}}
    return {"format_version": "1.21.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mazacraft.plant", "texture_width": 16, "texture_height": 16},
        "bones": [{"name": "a" if a > 0 else "b", "pivot": [0, 0, 0], "rotation": [0, a, 0], "cubes": [plane]}
                  for a in (45, -45)]}]}


PLANTS = {"cooksonia": "#6E8E3A", "rhynia": "#7C9C46", "asteroxylon": "#3E6A2C", "zosterophyllum": "#7A8C3A",
          "psilophyton": "#5E8434"}


def psilophyton_top_block():
    """The upper half of a Psilophyton: only stays on top of a lower half."""
    b = plant_block("psilophyton_top", "#8C6A34")
    c = b["minecraft:block"]["components"]
    c["minecraft:placement_filter"] = {"conditions": [{"allowed_faces": ["up"], "block_filter": ["mazacraft:psilophyton"]}]}
    c["minecraft:loot"] = "loot_tables/empty.json"
    b["minecraft:block"]["description"]["menu_category"] = {"category": "none"}
    return b


# ------------------------------------------------------------- light (V17)
# The Prehistoric is lit like the picture: a long Devonian sunset. A low warm
# sun, a pink-mauve sky glowing peach and orange at the horizon, and a warm
# haze that softens everything into the distance. The dimension gets its own
# biome (all of it is the one biome), and the biome's client file picks the
# sky, fog and water colours, and (in Vibrant Visuals) the light, the sky's
# scattering and the colour grading.
BIOME_ID = "mazacraft:devonian"
LIGHT_ID = "mazacraft:prehistoric"
SKY = "#7C6880"          # dusky plum-grey overhead (V22: darker, like the picture)
HORIZON = "#A9A0B4"      # misty blue-lavender grey at the horizon: the fog melts into it
WATER = "#3E7A72"        # murky green-teal
GRASS = "#6B7A48"        # dusky olive
FOLIAGE = "#5C6E42"


def dimension_def():
    """The Prehistoric as data, so it can name its biome. The script still
    registers it too (whichever comes second is quietly refused)."""
    return {"format_version": "1.26.50", "minecraft:dimension": {
        "description": {"identifier": "mazacraft:prehistoric"},
        "components": {
            "minecraft:generation": {"generator_type": "void"},
            "minecraft:default_biome": {"biome": BIOME_ID},
            # The vanilla clouds go far below the ground, out of sight: the
            # Prehistoric has its own darker ones (cloud_layer).
            "minecraft:clouds": {"height": -512},
        }}}


def biome():
    # No generation rules: it never turns up in the Overworld. No spawn tags,
    # so no zombies, drowned or modern fish: only the script's Devonian animals.
    return {"format_version": "1.26.0", "minecraft:biome": {
        "description": {"identifier": BIOME_ID},
        "components": {
            "minecraft:climate": {"temperature": 0.9, "downfall": 0.3, "snow_accumulation": [0.0, 0.0]},
            "minecraft:tags": {"tags": ["mazacraft_devonian"]},
        }}}


def client_biome():
    return {"format_version": "1.21.120", "minecraft:client_biome": {
        "description": {"identifier": BIOME_ID},
        "components": {
            "minecraft:sky_color": {"sky_color": SKY},
            "minecraft:fog_appearance": {"fog_identifier": "mazacraft:prehistoric_haze"},
            "minecraft:water_appearance": {"surface_color": WATER, "surface_opacity": 0.75},
            # Muted, dusky olive grass and leaves rather than bright green.
            "minecraft:grass_appearance": {"color": GRASS},
            "minecraft:foliage_appearance": {"color": FOLIAGE},
            "minecraft:atmosphere_identifier": {"atmosphere_identifier": LIGHT_ID},
            "minecraft:lighting_identifier": {"lighting_identifier": LIGHT_ID},
            "minecraft:color_grading_identifier": {"color_grading_identifier": LIGHT_ID},
            # V25: no music (an empty definition), only the eerie ambience.
            "minecraft:biome_music": {"music_definition": ""},
            "minecraft:ambient_sounds": {"loop": LOOP, "mood": MOOD,
                                         "addition": {"asset": ADDITION, "chance": 0.008}},
        }}}


# Ambience (V25): no music, just an eerie hush. Vanilla's sound files,
# slowed and lowered: a low wind droning on, deep tones now and then, and
# rare far-off groans and hisses.
LOOP = "ambient.mazacraft.prehistoric.loop"
MOOD = "ambient.mazacraft.prehistoric.mood"
ADDITION = "ambient.mazacraft.prehistoric.additions"


def sound_definitions():
    nether = "sounds/ambient/nether/"
    flat = lambda name, vol, pitch, weight=1: {"name": name, "is3D": False, "volume": vol, "pitch": pitch, "weight": weight}
    return {"format_version": "1.20.20", "sound_definitions": {
        LOOP: {"category": "ambient", "sounds": [
            {"name": nether + "soulsand_valley/ambience", "is3D": False, "stream": True,
             "allow_concurrent_streaming": False, "volume": 2.2, "pitch": 0.8}]},
        MOOD: {"category": "ambient", "sounds": [
            flat(nether + f"warped_forest/mood{i}", 0.7, 0.75) for i in range(1, 5)]},
        ADDITION: {"category": "ambient", "sounds": [
            *[flat(f"sounds/cave/cave{i}", 0.25, 0.6, 3) for i in range(1, 14)],
            *[flat(nether + f"soulsand_valley/sand{i}", 0.2, 0.7, 6) for i in (1, 2)],
            *[flat(nether + f"soulsand_valley/whisper{i}", 0.35, 0.65, 2) for i in range(1, 6)]]},
    }}


# Times of day run 0..1 from noon: 0.25 sunset, 0.5 midnight, 0.75 sunrise.
def atmosphere():
    return {"format_version": "1.21.40", "minecraft:atmosphere_settings": {
        "description": {"identifier": LIGHT_ID},
        "horizon_blend_stops": {"min": 0.2, "start": 0.55, "mie_start": 0.15, "max": 1.0},
        "rayleigh_strength": 1.3,
        "sun_mie_strength": 2.2,       # a big soft glow round the sun
        "moon_mie_strength": 0.4,
        "sun_glare_shape": 0.55,
        "sky_zenith_color": {"0.0": [116, 96, 124], "0.2": [100, 78, 110], "0.25": [84, 60, 96],
                             "0.3": [38, 26, 52], "0.5": [10, 7, 20], "0.7": [38, 26, 52],
                             "0.75": [84, 60, 96], "0.8": [100, 78, 110], "1.0": [116, 96, 124]},
        "sky_horizon_color": {"0.0": [196, 172, 186], "0.2": [214, 156, 150], "0.25": [212, 126, 110],
                              "0.3": [84, 50, 64], "0.5": [20, 13, 28], "0.7": [84, 50, 64],
                              "0.75": [212, 126, 110], "0.8": [214, 156, 150], "1.0": [196, 172, 186]},
    }}


def lighting():
    return {"format_version": "1.26.0", "minecraft:lighting_settings": {
        "description": {"identifier": LIGHT_ID},
        "directional_lights": {"orbital": {
            # A warm, low-feeling sun all day long, golden at noon and deep
            # orange as it sets; a lilac moon.
            "sun": {"illuminance": {"0.0": 20000.0, "0.2": 9000.0, "0.25": 2500.0, "0.32": 120.0, "0.5": 1.0,
                                    "0.68": 120.0, "0.75": 2500.0, "0.8": 9000.0, "1.0": 20000.0},
                    "color": {"0.0": "#F2C8B0", "0.2": "#F2A888", "0.25": "#E88A68", "0.5": "#E88A68",
                              "0.75": "#E88A68", "0.8": "#F2A888", "1.0": "#F2C8B0"}},
            "moon": {"illuminance": 0.3, "color": "#C9B8FF"},
            "orbital_offset_degrees": 12.0,
        }},
        # Pink light from the hazy sky fills the shadows.
        "ambient": {"color": "#B8A2BC", "illuminance": 0.4},
        "sky": {"intensity": 0.6},
        "emissive": {"desaturation": 0.1},
    }}


def color_grading():
    return {"format_version": "1.21.90", "minecraft:color_grading_settings": {
        "description": {"identifier": LIGHT_ID},
        "color_grading": {
            "midtones": {"contrast": [1.06, 1.06, 1.06], "gain": [0.84, 0.82, 0.86], "gamma": [2.2, 2.2, 2.2],
                         "offset": [0.0, 0.0, 0.0], "saturation": [0.9, 0.9, 0.9]},
            "temperature": {"enabled": True, "temperature": 5800, "type": "color_temperature"},
        }}}


def fog():
    return {
        "format_version": "1.16.100",
        "minecraft:fog_settings": {
            "description": {"identifier": "mazacraft:prehistoric_haze"},
            "distance": {
                # Dusky haze: hills fade into a misty lavender-grey horizon.
                "air": {"fog_start": 0.1, "fog_end": 0.75, "fog_color": HORIZON, "render_distance_type": "render"},
                "weather": {"fog_start": 0.04, "fog_end": 0.55, "fog_color": "#8E8696", "render_distance_type": "render"},
                "water": {"fog_start": 0, "fog_end": 30, "fog_color": "#3E6650", "render_distance_type": "fixed"},
            },
        },
    }


def glow_fog():
    """Vibrant Visuals only: a sunlit haze that lies thickest on the ground,
    scattering a little more red than blue, so low light turns it rose-gold.
    A separate fog, pushed over the haze, so nothing else rests on it."""
    return {
        "format_version": "1.21.90",
        "minecraft:fog_settings": {
            "description": {"identifier": "mazacraft:prehistoric_glow"},
            "volumetric": {
                "density": {"air": {"max_density": 0.1, "max_density_height": 63, "zero_density_height": 80}},
                "media_coefficients": {"air": {"scattering": [0.046, 0.048, 0.056], "absorption": [0.004, 0.004, 0.002]}},
            },
        },
    }


def spores():
    """Fine spores drifting on the air round a player."""
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {"identifier": "mazacraft:spore_drift",
                            "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/particles"}},
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": 14},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_box": {"offset": [0, 3, 0], "half_dimensions": [12, 5, 12], "direction": "outwards"},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "6 + variable.particle_random_1 * 4"},
                "minecraft:particle_initial_speed": 0.15,
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [
                    "math.sin(variable.particle_age * 40 + variable.particle_random_2 * 360) * 0.2", -0.02,
                    "math.cos(variable.particle_age * 33 + variable.particle_random_3 * 360) * 0.2"]},
                "minecraft:particle_appearance_billboard": {
                    "size": [0.035, 0.035], "facing_camera_mode": "lookat_xyz",
                    "uv": {"texture_width": 128, "texture_height": 128, "uv": [56, 0], "uv_size": [8, 8]}},
                "minecraft:particle_appearance_tinting": {"color": [
                    0.82, 0.68, 0.42, "math.clamp(math.min(variable.particle_age, variable.particle_lifetime - variable.particle_age), 0, 1) * 0.9"]},
            },
        },
    }


def mist():
    """Low mist lying over the plains and marshes, drifting slowly."""
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {"identifier": "mazacraft:ground_mist",
                            "basic_render_parameters": {"material": "particles_blend",
                                                        "texture": "textures/particle/campfire_smoke"}},
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": 3},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_disc": {"radius": 2.5, "direction": "outwards"},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "9 + variable.particle_random_1 * 5"},
                "minecraft:particle_initial_speed": 0.12,
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0.02, 0.004, 0.012],
                                                      "linear_drag_coefficient": 0.3},
                "minecraft:particle_appearance_billboard": {
                    "size": ["2.2 + variable.particle_random_2 * 2", "1.2 + variable.particle_random_2 * 1.2"],
                    "facing_camera_mode": "lookat_y",
                    "uv": {"texture_height": 12, "uv": [0, "math.floor(variable.particle_random_3 * 12)"],
                           "uv_size": [1, 1]}},
                "minecraft:particle_appearance_tinting": {"color": [
                    0.84, 0.86, 0.92,
                    "math.clamp(math.min(variable.particle_age, variable.particle_lifetime - variable.particle_age) * 0.3, 0, 1) * 0.42"]},
                "minecraft:particle_appearance_lighting": {},
            },
        },
    }


def steam():
    """Steam rising off a hot spring."""
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {"identifier": "mazacraft:spring_steam",
                            "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/particles"}},
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": 3},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_disc": {"plane_normal": "y", "radius": "variable.radius", "direction": [0, 1, 0]},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "3 + variable.particle_random_1 * 2"},
                "minecraft:particle_initial_speed": 0.6,
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0.08, 0.15, 0.03], "linear_drag_coefficient": 0.6},
                "minecraft:particle_appearance_billboard": {
                    "size": ["0.5 + variable.particle_age * 0.45", "0.5 + variable.particle_age * 0.45"],
                    "facing_camera_mode": "lookat_xyz",
                    "uv": {"texture_width": 128, "texture_height": 128,
                           "uv": ["56 - math.floor(variable.particle_age / variable.particle_lifetime * 7) * 8", 0],
                           "uv_size": [8, 8]}},
                "minecraft:particle_appearance_tinting": {"color": [
                    0.95, 0.95, 0.95, "0.55 * (1 - variable.particle_age / variable.particle_lifetime)"]},
            },
        },
    }


NAMES = {
    "tile.mazacraft:fossil_portal.name": "Fossil Portal",
    "tile.mazacraft:prototaxites.name": "Prototaxites",
    "tile.mazacraft:prototaxites_cap.name": "Prototaxites Cap",
    "tile.mazacraft:cooksonia.name": "Cooksonia",
    "tile.mazacraft:rhynia.name": "Rhynia",
    "tile.mazacraft:asteroxylon.name": "Asteroxylon",
    "tile.mazacraft:prototaxites_trunk.name": "Prototaxites",
    "tile.mazacraft:prototaxites_tip.name": "Prototaxites",
    "tile.mazacraft:prototaxites_side.name": "Prototaxites",
    "tile.mazacraft:psilophyton.name": "Psilophyton",
    "tile.mazacraft:psilophyton_top.name": "Psilophyton",
    "tile.mazacraft:zosterophyllum.name": "Zosterophyllum",
}

SOUNDS = {
    "mazacraft:prototaxites": {"sound": "stem"},
    "mazacraft:prototaxites_cap": {"sound": "stem"},
    "mazacraft:cooksonia": {"sound": "grass"},
    "mazacraft:rhynia": {"sound": "grass"},
    "mazacraft:asteroxylon": {"sound": "grass"},
    "mazacraft:prototaxites_trunk": {"sound": "stem"},
    "mazacraft:prototaxites_tip": {"sound": "stem"},
    "mazacraft:prototaxites_side": {"sound": "stem"},
    "mazacraft:psilophyton": {"sound": "grass"},
    "mazacraft:psilophyton_top": {"sound": "grass"},
    "mazacraft:zosterophyllum": {"sound": "grass"},
    "mazacraft:fossil_portal": {"sound": "glass"},
}


# ---------------------------------------------------------- clouds (V22)
# Outside Vibrant Visuals the game won't let a dimension colour its own
# clouds, so the Prehistoric hides the vanilla ones (dimension_def) and has
# its own: a wide layer of dark, streaky sunset cloud (plum-grey cores, pink
# where it thins), with a fainter layer of peach wisps above. It is a model
# on one still entity per player, parked high over them and moved a whole
# tile at a time, so the clouds stay fixed to the world and drift slowly.
CLOUD_ID = "mazacraft:cloud_layer"
CLOUD_TILE = 128         # blocks per texture tile (the texture repeats this often)
CLOUD_TEX = 256          # texels per tile
CLOUD_REACH = 4          # tiles each way from the middle
CLOUD_GAP = 10           # blocks between the low and high layers


def _periodic_noise(n, cells_x, cells_y, rng):
    g = [[rng.random() for _ in range(cells_x)] for _ in range(cells_y)]
    out = [[0.0] * n for _ in range(n)]
    for y in range(n):
        fy = y * cells_y / n
        j0 = int(fy)
        ty = fy - j0
        ty = ty * ty * (3 - 2 * ty)
        for x in range(n):
            fx = x * cells_x / n
            i0 = int(fx)
            tx = fx - i0
            tx = tx * tx * (3 - 2 * tx)
            a, b = g[j0 % cells_y][i0 % cells_x], g[j0 % cells_y][(i0 + 1) % cells_x]
            c, d = g[(j0 + 1) % cells_y][i0 % cells_x], g[(j0 + 1) % cells_y][(i0 + 1) % cells_x]
            out[y][x] = (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty
    return out


def _cloud_field(seed, stretch):
    """Tileable cloud density 0..1, streaked along x (`stretch` times
    finer across the streaks than along them)."""
    rng = random.Random(seed)
    n = CLOUD_TEX
    total = [[0.0] * n for _ in range(n)]
    amp, norm = 1.0, 0.0
    for o in range(5):
        cx = 3 << o
        layer = _periodic_noise(n, cx, cx * stretch, rng)
        for y in range(n):
            row = total[y]
            for x in range(n):
                row[x] += layer[y][x] * amp
        norm += amp
        amp *= 0.55
    return [[v / norm for v in row] for row in total]


def _smooth(a, b, v):
    t = max(0.0, min(1.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def clouds_png():
    """Two tiles, one above the other: the low dark layer, then the high wisps.
    The model's underside is drawn in shade, so these are a little lighter
    than they look in the sky."""
    rows = []
    low = _cloud_field(91, 4)
    for row in low:
        out = []
        for v in row:
            a = _smooth(0.30, 0.50, v)
            thick = _smooth(0.38, 0.62, v)
            col = mix((244, 152, 134), (66, 52, 80), thick)        # pink edges, dark plum-grey cores
            out.append(col + (int(a * 245),))
        rows.append(out)
    high = _cloud_field(57, 6)
    for row in high:
        out = []
        for v in row:
            a = _smooth(0.50, 0.70, v)
            col = mix((250, 190, 160), (196, 140, 150), _smooth(0.55, 0.8, v))
            out.append(col + (int(a * 150),))
        rows.append(out)
    return rows


def cloud_geometry():
    s = CLOUD_TILE * 16
    tiles = range(-CLOUD_REACH, CLOUD_REACH)

    def layer(y, v):
        return [{"origin": [i * s, y, j * s], "size": [s, 0, s],
                 "uv": {"down": {"uv": [0, v], "uv_size": [CLOUD_TEX, CLOUD_TEX]}}} for i in tiles for j in tiles]

    span = CLOUD_TILE * CLOUD_REACH * 2 + CLOUD_TILE
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mazacraft.cloud_layer", "texture_width": CLOUD_TEX,
                        "texture_height": CLOUD_TEX * 2, "visible_bounds_width": span,
                        "visible_bounds_height": CLOUD_GAP + 4, "visible_bounds_offset": [0, CLOUD_GAP / 2, 0]},
        "bones": [{"name": "low", "pivot": [0, 0, 0], "cubes": layer(0, 0)},
                  {"name": "high", "pivot": [0, 0, 0], "cubes": layer(CLOUD_GAP * 16, CLOUD_TEX)}]}]}


def cloud_animation():
    """Both layers drift a whole tile and loop, so the loop never shows; the
    high wisps a little faster and on a slant."""
    s = CLOUD_TILE * 16
    return {"format_version": "1.8.0", "animations": {"animation.mazacraft.cloud_layer.drift": {
        "loop": True, "animation_length": 1200,
        "bones": {
            "low": {"position": {"0": [0, 0, 0], "1200": [s, 0, 0]}},
            "high": {"position": {"0": [0, 0, 0], "600": [s, 0, s / 2], "1200": [2 * s, 0, s]}},
        }}}}


def cloud_entity():
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {"identifier": CLOUD_ID, "is_spawnable": False, "is_summonable": True},
        "components": {
            "minecraft:type_family": {"family": ["cloud_layer", "inanimate"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:knockback_resistance": {"value": 1},
            "minecraft:fire_immune": {},
        }}}


def cloud_client_entity():
    return {"format_version": "1.10.0", "minecraft:client_entity": {
        "description": {
            "identifier": CLOUD_ID,
            "materials": {"default": "entity_alphablend"},
            "textures": {"default": "textures/entity/mazacraft/cloud_layer"},
            "geometry": {"default": "geometry.mazacraft.cloud_layer"},
            "animations": {"drift": "animation.mazacraft.cloud_layer.drift"},
            "scripts": {"animate": ["drift"]},
            "render_controllers": ["controller.render.default"],
        }}}


def write_all(BP, RP, png):
    def dump(root, rel, obj):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2) + "\n")

    def image(rel, rows):
        p = RP / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(png(len(rows[0]), len(rows), rows))

    textures = {
        "mazacraft_prototaxites_side": proto_side(),
        "mazacraft_prototaxites_top": proto_top(),
        "mazacraft_cooksonia": cooksonia(),
        "mazacraft_rhynia": rhynia(),
        "mazacraft_asteroxylon": asteroxylon(),
        "mazacraft_psilophyton": psilophyton(),
        "mazacraft_psilophyton_top": psilophyton_top(),
        "mazacraft_zosterophyllum": zosterophyllum(),
    }
    terrain = json.loads((RP / TERRAIN).read_text())
    for name, rows in textures.items():
        rel = f"textures/blocks/mazacraft/{name[len('mazacraft_'):]}"
        image(rel + ".png", rows)
        terrain["texture_data"][name] = {"textures": rel}
    (RP / "textures/blocks/fossil_portal.png").write_bytes(fossil_portal_png(png))
    terrain["texture_data"]["mazacraft_fossil_portal"] = {"textures": "textures/blocks/fossil_portal"}
    dump(RP, TERRAIN, terrain)

    flip = json.loads((RP / "textures/flipbook_textures.json").read_text())
    flip = [f for f in flip if f["atlas_tile"] != "mazacraft_fossil_portal"]
    # V19: the portal is one still colour, so it has no flipbook any more.
    dump(RP, "textures/flipbook_textures.json", flip)

    dump(BP, "blocks/fossil_portal.block.json", portal_block())
    dump(BP, "blocks/prototaxites.block.json", prototaxites_block())
    dump(BP, "blocks/prototaxites_cap.block.json", prototaxites_cap_block())
    for name, color in PLANTS.items():
        dump(BP, f"blocks/{name}.block.json", plant_block(name, color))
    dump(BP, "blocks/psilophyton_top.block.json", psilophyton_top_block())
    dump(BP, "blocks/prototaxites_trunk.block.json", trunk_block())
    dump(BP, "blocks/prototaxites_tip.block.json", tip_block())
    dump(BP, "blocks/prototaxites_side.block.json", side_block())
    dump(RP, "models/blocks/prototaxites_cap.geo.json", cap_geometry())
    dump(RP, "models/blocks/prototaxites_trunk.geo.json", trunk_geometry())
    dump(RP, "models/blocks/prototaxites_tip.geo.json", tip_geometry())
    dump(RP, "models/blocks/prototaxites_side.geo.json", side_geometry())
    dump(RP, "models/blocks/plant.geo.json", plant_geometry())
    image("textures/entity/mazacraft/cloud_layer.png", clouds_png())
    dump(RP, "models/entity/cloud_layer.geo.json", cloud_geometry())
    dump(RP, "animations/cloud_layer.animation.json", cloud_animation())
    dump(RP, "entity/cloud_layer.entity.json", cloud_client_entity())
    dump(BP, "entities/cloud_layer.json", cloud_entity())
    dump(BP, "loot_tables/blocks/mazacraft/prototaxites.json", {"pools": [{"rolls": 1, "entries": [
        {"type": "item", "name": "mazacraft:prototaxites", "weight": 1}]}]})

    blocks_path = RP / "blocks.json"
    blocks = json.loads(blocks_path.read_text()) if blocks_path.exists() else {"format_version": [1, 1, 0]}
    blocks.update(SOUNDS)
    dump(RP, "blocks.json", blocks)

    dump(RP, "fogs/prehistoric_haze.json", fog())
    dump(RP, "fogs/prehistoric_glow.json", glow_fog())
    dump(BP, "dimensions/prehistoric.json", dimension_def())
    dump(BP, "biomes/devonian.biome.json", biome())
    dump(RP, "biomes/devonian.client_biome.json", client_biome())
    dump(RP, "sounds/sound_definitions.json", sound_definitions())
    dump(RP, "atmospherics/prehistoric.json", atmosphere())
    dump(RP, "lighting/prehistoric.json", lighting())
    dump(RP, "color_grading/prehistoric.json", color_grading())
    dump(RP, "particles/spore_drift.json", spores())
    dump(RP, "particles/spring_steam.json", steam())
    dump(RP, "particles/ground_mist.json", mist())

    lang = RP / "texts/en_US.lang"
    lines = [l for l in lang.read_text().splitlines() if l.split("=")[0] not in NAMES]
    lang.write_text("\n".join(lines + [f"{k}={v}" for k, v in NAMES.items()]) + "\n")
