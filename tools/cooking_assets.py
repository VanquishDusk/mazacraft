"""Cooking: the Copper Cooking Pot, its stews and a few simple new foods.

Everything about the dishes lives in the tables below. From them this writes:
  * the behavior pack items, the pot block, and crafting/smelting recipes;
  * scripts/cooking/recipes.js (pot recipes for the script);
  * item icons, pot textures, the bubbling stew surfaces and two particles;
  * the item names in en_US.lang.
Called from build.py.
"""
import colorsys
import json
import random

# --------------------------------------------------------------- the data
BEEF = ["minecraft:beef", "minecraft:cooked_beef"]
PORK = ["minecraft:porkchop", "minecraft:cooked_porkchop"]
MUTTON = ["minecraft:mutton", "minecraft:cooked_mutton"]
CHICKEN = ["minecraft:chicken", "minecraft:cooked_chicken"]
FISH = ["minecraft:cod", "minecraft:cooked_cod", "minecraft:salmon", "minecraft:cooked_salmon"]
POTATO = ["minecraft:potato", "minecraft:baked_potato"]
MEAT = BEEF + PORK + MUTTON

# id, name, soup colour, chunk colours, ingredients, nutrition, saturation,
# effects (id, seconds, level from 1), cures
STEWS = [
    ("hearty_stew", "Hearty Stew", (112, 62, 32), [(232, 120, 30), (226, 206, 150), (70, 38, 22)],
     [BEEF, POTATO, ["minecraft:carrot"]], 10, 1.0,
     [("health_boost", 180, 1), ("regeneration", 6, 1)], []),
    ("chicken_soup", "Chicken Soup", (224, 178, 82), [(246, 226, 186), (236, 128, 34), (250, 240, 200)],
     [CHICKEN, ["minecraft:carrot"], ["minecraft:wheat"]], 8, 1.0,
     [("regeneration", 12, 1)], ["poison", "wither", "hunger", "nausea", "weakness", "slowness"]),
    ("fish_chowder", "Fish Chowder", (234, 222, 196), [(238, 136, 112), (214, 190, 130), (92, 140, 60)],
     [FISH, POTATO, ["minecraft:milk_bucket"]], 9, 1.0,
     [("water_breathing", 240, 1), ("conduit_power", 120, 1)], []),
    ("pumpkin_soup", "Pumpkin Soup", (228, 126, 30), [(250, 236, 200), (186, 90, 18), (250, 170, 70)],
     [["minecraft:pumpkin"], ["minecraft:milk_bucket"], ["minecraft:sugar"]], 8, 0.9,
     [("absorption", 120, 2)], []),
    ("forest_stew", "Forest Stew", (116, 64, 50), [(150, 108, 78), (200, 30, 40), (226, 64, 52)],
     [["minecraft:brown_mushroom"], ["minecraft:red_mushroom"], ["minecraft:sweet_berries"]], 8, 0.9,
     [("night_vision", 180, 1), ("speed", 120, 1)], []),
    ("miners_goulash", "Miner's Goulash", (142, 34, 34), [(96, 22, 30), (226, 206, 150), (200, 120, 100)],
     [PORK, ["minecraft:beetroot"], POTATO], 10, 1.0,
     [("haste", 180, 2)], []),
    ("nether_chili", "Nether Chili", (186, 52, 18), [(250, 200, 40), (110, 30, 14), (240, 120, 20)],
     [MEAT, ["minecraft:beetroot"], ["minecraft:blaze_powder"]], 9, 0.9,
     [("fire_resistance", 240, 1), ("strength", 90, 1)], []),
    ("rainbow_stew", "Rainbow Stew", None, [(255, 255, 255), (250, 180, 230), (180, 240, 255)],
     [["mazacraft:prismatic_jelly"], ["minecraft:glow_berries"], ["minecraft:sweet_berries"]], 12, 1.2,
     [("regeneration", 15, 2), ("speed", 300, 1), ("jump_boost", 300, 1), ("night_vision", 300, 1)], []),
]
MUSH = ("mystery_mush", "Mystery Mush", (112, 120, 78), [(80, 86, 54), (150, 150, 100), (96, 70, 50)],
        None, 3, 0.3, [("nausea", 10, 1)], [])

# Anything edible-ish can go in the pot (and ruin the stew if it's wrong).
EXTRA_INGREDIENTS = [
    "minecraft:rabbit", "minecraft:cooked_rabbit", "minecraft:apple", "minecraft:bread", "minecraft:egg",
    "minecraft:brown_egg", "minecraft:blue_egg", "minecraft:kelp", "minecraft:dried_kelp", "minecraft:rotten_flesh",
    "minecraft:spider_eye", "minecraft:cocoa_beans", "minecraft:melon_slice", "minecraft:honey_bottle",
    "minecraft:tropical_fish", "minecraft:pufferfish", "minecraft:golden_carrot", "minecraft:wheat_seeds",
    "minecraft:beetroot_seeds", "minecraft:poisonous_potato", "minecraft:sugar", "minecraft:nether_wart",
]

EGGS = ["minecraft:egg", "minecraft:brown_egg", "minecraft:blue_egg"]
# id, name, nutrition, saturation, effects, stack
SIMPLE_FOODS = [
    ("fried_egg", "Fried Egg", 4, 0.6, [], 64),
    ("breakfast_sandwich", "Breakfast Sandwich", 14, 1.1, [], 16),
    ("apple_pie", "Apple Pie", 8, 0.6, [("speed", 60, 1)], 64),
    ("berry_pie", "Sweet Berry Pie", 8, 0.6, [("speed", 60, 1)], 64),
]

POT = "mazacraft:cooking_pot"
CONTENTS = ["empty", "water", "broth"] + [s[0] for s in STEWS] + [MUSH[0]]


# --------------------------------------------------------------- items
def food_item(ident, nutrition, saturation, effects, cures, stack, bowl, sparkle=False):
    meal = {"effects": [{"id": e, "seconds": s, "level": lv} for e, s, lv in effects]}
    if cures:
        meal["cures"] = cures
    if sparkle:
        meal["sparkle"] = True
    food = {"nutrition": nutrition, "saturation_modifier": saturation}
    if cures or sparkle:
        food["can_always_eat"] = True
    # The empty bowl is handed back by scripts/cooking/meals.js (it knows the
    # bowl foods from BOWL_FOODS in recipes.js), not by "using_converts_to" or
    # a component setting, so these items match the Prismatic Jelly, a custom
    # food that is known to show up in game.
    components = {
        "minecraft:display_name": {"value": f"item.mazacraft:{ident}.name"},
        "minecraft:icon": {"textures": {"default": f"mazacraft_{ident}"}},
        "minecraft:max_stack_size": stack,
        "minecraft:food": food,
        "minecraft:use_animation": "eat",
        "minecraft:use_modifiers": {"use_duration": 1.6, "movement_modifier": 0.35},
        "minecraft:tags": {"tags": ["minecraft:is_food"]},
    }
    if effects or cures or sparkle or bowl:
        components["mazacraft:meal"] = meal if (effects or cures or sparkle) else {}
    return {
        "format_version": "1.21.90",
        "minecraft:item": {
            "description": {"identifier": f"mazacraft:{ident}",
                            "menu_category": {"category": "items"}},
            "components": components,
        },
    }


def shapeless(ident, ingredients, result, unlock):
    return {
        "format_version": "1.21.90",
        "minecraft:recipe_shapeless": {
            "description": {"identifier": ident},
            "tags": ["crafting_table"],
            "ingredients": [{"item": i} for i in ingredients],
            "unlock": [{"item": unlock}],
            "result": {"item": result},
        },
    }


def recipes():
    out = {}
    out["cooking_pot"] = {
        "format_version": "1.21.90",
        "minecraft:recipe_shaped": {
            "description": {"identifier": "mazacraft:cooking_pot"},
            "tags": ["crafting_table"],
            "pattern": [" S ", "C C", "CCC"],
            "key": {"S": {"item": "minecraft:stick"}, "C": {"item": "minecraft:copper_ingot"}},
            "unlock": [{"item": "minecraft:copper_ingot"}],
            "result": {"item": POT},
        },
    }
    for egg in EGGS:
        short = egg.split(":")[1]
        out[f"fried_egg_from_{short}"] = {
            "format_version": "1.21.90",
            "minecraft:recipe_furnace": {
                "description": {"identifier": f"mazacraft:fried_egg_from_{short}"},
                "tags": ["furnace", "smoker", "campfire", "soul_campfire"],
                "input": egg,
                "output": "mazacraft:fried_egg",
            },
        }
        out[f"apple_pie_{short}"] = shapeless(f"mazacraft:apple_pie_{short}",
                                              ["minecraft:apple", "minecraft:sugar", egg, "minecraft:wheat"],
                                              "mazacraft:apple_pie", "minecraft:apple")
        out[f"berry_pie_{short}"] = shapeless(f"mazacraft:berry_pie_{short}",
                                              ["minecraft:sweet_berries", "minecraft:sweet_berries", "minecraft:sugar",
                                               egg, "minecraft:wheat"], "mazacraft:berry_pie", "minecraft:sweet_berries")
    out["breakfast_sandwich"] = shapeless("mazacraft:breakfast_sandwich",
                                          ["minecraft:bread", "mazacraft:fried_egg", "minecraft:cooked_porkchop"],
                                          "mazacraft:breakfast_sandwich", "mazacraft:fried_egg")
    return out


# ------------------------------------------------------------------ pot block
def pot_block():
    def instances(surface):
        m = {
            "*": {"texture": "mazacraft_pot_side", "render_method": "opaque"},
            "inner": {"texture": "mazacraft_pot_inner", "render_method": "opaque"},
            "rim": {"texture": "mazacraft_pot_rim", "render_method": "opaque"},
            "bottom": {"texture": "mazacraft_pot_bottom", "render_method": "opaque"},
        }
        if surface:
            m["surface"] = {"texture": f"mazacraft_pot_{surface}", "render_method": "opaque"}
        return m

    level = "q.block_state('mazacraft:servings')"
    filled = "q.block_state('mazacraft:contents') != 'empty'"
    return {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": POT,
                "menu_category": {"category": "items"},
                "states": {
                    "mazacraft:contents": CONTENTS,
                    "mazacraft:servings": {"values": {"min": 0, "max": 3}},
                    "mazacraft:progress": {"values": {"min": 0, "max": 15}},
                },
            },
            "components": {
                "minecraft:geometry": {
                    "identifier": "geometry.mazacraft.cooking_pot",
                    "bone_visibility": {
                        "surface_1": f"{filled} && {level} == 1",
                        "surface_2": f"{filled} && {level} == 2",
                        "surface_3": f"{filled} && {level} == 3",
                    },
                },
                "minecraft:material_instances": instances(None),
                "minecraft:collision_box": {"origin": [-7, 0, -7], "size": [14, 9, 14]},
                "minecraft:selection_box": {"origin": [-7, 0, -7], "size": [14, 9, 14]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5},
                "minecraft:destructible_by_explosion": {"explosion_resistance": 6},
                "minecraft:light_dampening": 0,
                "minecraft:map_color": "#C06A45",
                "minecraft:tick": {"interval_range": [10, 10], "looping": True},
                "mazacraft:cooking_pot": {},
            },
            "permutations": [
                {"condition": f"q.block_state('mazacraft:contents') == '{c}'",
                 "components": {"minecraft:material_instances": instances(c)}}
                for c in CONTENTS if c != "empty"
            ],
        },
    }


def pot_geometry():
    """A copper pot: a narrow base, 12x8x12 walls and a rolled lip.

    Each ring of walls is one north piece turned four times, so the inside
    face always points inwards whichever way the game mirrors the x axis."""
    def face(u, v, w, h, mat=None):
        f = {"uv": [u, v], "uv_size": [w, h]}
        if mat:
            f["material_instance"] = mat
        return f

    def piece(half, length, y, height, turn, outside, inside, top, v_out):
        cube = {"origin": [-length / 2, y, -half], "size": [length, height, 1], "uv": {
            "north": face((16 - length) / 2, v_out, length, height, outside),
            "south": face((16 - length) / 2, v_out, length, height, inside),
            "east": face(0, v_out, 1, height, outside),
            "west": face(15, v_out, 1, height, outside),
            "up": face((16 - length) / 2, 0, length, 1, top),
            "down": face((16 - length) / 2, 0, length, 1, "bottom"),
        }}
        if turn:
            cube["pivot"] = [0, 0, 0]
            cube["rotation"] = [0, turn, 0]
        return cube

    def ring(half, y, height, outside, inside, top, v_out):
        long, short = 2 * half, 2 * half - 2
        return [piece(half, long, y, height, 0, outside, inside, top, v_out),
                piece(half, long, y, height, 180, outside, inside, top, v_out),
                piece(half, short, y, height, 90, outside, inside, top, v_out),
                piece(half, short, y, height, -90, outside, inside, top, v_out)]

    def handle(x):
        uv = {f: face(0, 4, 4, 1, "rim") for f in ("east", "west")}
        uv.update({f: face(0, 4, 1, 1, "rim") for f in ("north", "south")})
        uv.update({f: face(0, 4, 1, 4, "rim") for f in ("up", "down")})
        return {"origin": [x, 5, -2], "size": [1, 1, 4], "uv": uv}

    cubes = ring(6, 1, 8, None, "inner", "rim", 8)        # walls, y 1-9
    cubes += ring(7, 7.5, 1.5, "rim", "rim", "rim", 0)     # rolled lip
    cubes += [
        {"origin": [-5, 0, -5], "size": [10, 1, 10], "uv": {  # base
            f: face(3, 3, 10, 1, "bottom") for f in ("north", "south", "east", "west")} | {
            "down": face(3, 3, 10, 10, "bottom")}},
        {"origin": [-5, 1, -5], "size": [10, 1, 10], "uv": {  # floor inside
            "up": face(3, 3, 10, 10, "inner"), "down": face(3, 3, 10, 10, "bottom")}},
        handle(7), handle(-8),
    ]
    bones = [{"name": "pot", "pivot": [0, 0, 0], "cubes": cubes}]
    for i, y in ((1, 4.5), (2, 6), (3, 7.5)):
        bones.append({"name": f"surface_{i}", "parent": "pot", "pivot": [0, 0, 0], "cubes": [
            {"origin": [-5, y, -5], "size": [10, 0, 10], "uv": {"up": face(3, 3, 10, 10, "surface")}}]})
    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.mazacraft.cooking_pot", "texture_width": 16, "texture_height": 16,
                            "visible_bounds_width": 2, "visible_bounds_height": 1.5, "visible_bounds_offset": [0, 0.5, 0]},
            "bones": bones,
        }],
    }


def recipes_js():
    def short(ids):
        return json.dumps(ids)

    recipes = ",\n".join(f'  {s[0]}: [{", ".join(short(r) for r in s[4])}]' for s in STEWS)
    accepted = sorted({i for s in STEWS for req in s[4] for i in req} | set(EXTRA_INGREDIENTS))
    colors = [(s[0], s[2] or (230, 170, 230)) for s in STEWS + [MUSH]] + [("water", (90, 130, 230)), ("broth", (150, 160, 150))]
    color_lines = ",\n".join(f"  {c}: [{', '.join(str(round(v / 255, 3)) for v in col)}]" for c, col in colors)
    return "\n".join([
        "// Generated by tools/cooking_assets.py: edit the tables there, not this file.",
        "",
        "// Pot recipes: three ingredients, in any order, each one of the listed items.",
        "export const RECIPES = {", recipes, "};",
        "",
        f'export const MUSH = "{MUSH[0]}";',
        "",
        "// Foods served in a bowl: eating one gives the bowl back.",
        "export const BOWL_FOODS = new Set([" + ", ".join(f'"mazacraft:{s[0]}"' for s in STEWS + [MUSH]) + "]);",
        "",
        "// Everything the pot accepts (the wrong mix makes Mystery Mush).",
        "export const INGREDIENTS = new Set([", ",\n".join(f'  "{i}"' for i in accepted), "]);",
        "",
        "// Soup colours for the bubbles (0-1).",
        "export const COLORS = {", color_lines, "};",
        "",
    ])


# --------------------------------------------------------------- textures
def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def grid(rows, palette):
    return [[(palette[ch] + (255,)) if ch != "." else (0, 0, 0, 0) for ch in row] for row in rows]


# A wide, shallow wooden bowl like the vanilla stews; S is soup.
BOWL = [
    "................",
    "................",
    "................",
    "................",
    "................",
    "....aaaaaaaa....",
    "..aaSSSSSSSSaa..",
    ".aSSSSSSSSSSSSa.",
    ".aSSSSSSSSSSSSe.",
    ".affSSSSSSSSffe.",
    ".akkffffffffhie.",
    "..jkggggggghie..",
    "...jgggggghie...",
    "....eehhhhee....",
    "......eeee......",
    "................",
]
WOOD = {"a": (63, 43, 11), "e": (31, 21, 2), "f": (69, 50, 13), "g": (113, 79, 15), "h": (83, 57, 9),
        "i": (58, 39, 6), "j": (48, 33, 9), "k": (138, 100, 30)}


def rainbow(x, y):
    r, g, b = colorsys.hsv_to_rgb(((x + y * 0.5) / 12) % 1, 0.45, 0.95)
    return (int(r * 255), int(g * 255), int(b * 255))


def bowl_icon(soup, chunks, seed):
    rng = random.Random(seed)
    px = grid([row.replace("S", ".") for row in BOWL], WOOD)
    cells = [(x, y) for y, row in enumerate(BOWL) for x, ch in enumerate(row) if ch == "S"]
    for x, y in cells:
        base = rainbow(x, y) if soup is None else soup
        k = {6: 1.14, 7: 1.0, 8: 0.95, 9: 0.82}[y] + 0.08 * rng.random()
        px[y][x] = shade(base, k) + (255,)
    # Bits of the ingredients floating in it.
    spots = [(x, y) for x, y in cells if y in (7, 8) and 3 <= x <= 12]
    rng.shuffle(spots)
    for i, (x, y) in enumerate(spots[:6]):
        px[y][x] = shade(chunks[i % len(chunks)], 0.95 + 0.1 * rng.random()) + (255,)
    for x, y in ((4, 6), (5, 6)):
        px[y][x] = mix(px[y][x][:3], (255, 255, 255), 0.35) + (255,)
    return 16, 16, px


def fried_egg_icon():
    rows = [
        "................",
        "................",
        "......ggggg.....",
        "....ggwwwwwgg...",
        "...gwwwwwwwwwg..",
        "..gwwwwwwwwwwwg.",
        "..gwwwwyYYywwwg.",
        ".gwwwwyYlYYywwg.",
        ".gwwwwyYYYYywwg.",
        ".gwwwwwyYYywwwg.",
        "..gwwwwwwwwwwg..",
        "..gcwwwwwwwwcg..",
        "...ggwwwwwwgg...",
        ".....gcggcg.....",
        "................",
        "................",
    ]
    pal = {"g": (180, 168, 150), "w": (248, 246, 236), "y": (236, 160, 20), "Y": (250, 196, 34), "l": (255, 236, 150),
           "c": (196, 140, 70)}
    px = grid(rows, pal)
    rng = random.Random(3)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "w" and rng.random() < 0.15:
                px[y][x] = (236, 232, 220, 255)
    return 16, 16, px


def sandwich_icon():
    rows = [
        "................",
        "................",
        "................",
        "....oooooooo....",
        "..ooCCCCCCCCoo..",
        ".oCCcCCCCcCCCCo.",
        ".oTTTTTTTTTTTTo.",
        ".gwwwYYwwwwwwwwg",
        ".gwwwwwwwwYYwwwg",
        ".pPPpPPPPpPPPPp.",
        ".oPPPPpPPPPPpPo.",
        ".oTTTTTTTTTTTTo.",
        ".oDCCCCCCCCCCDo.",
        "..oooooooooooo..",
        "................",
        "................",
    ]
    pal = {"o": (92, 54, 22), "C": (178, 110, 44), "c": (204, 140, 66), "T": (232, 196, 128), "g": (190, 180, 160),
           "w": (248, 246, 236), "Y": (250, 190, 30), "p": (150, 60, 50), "P": (214, 110, 96), "D": (140, 82, 32)}
    return 16, 16, grid(rows, pal)


def pie_icon(filling, light):
    """A whole round pie with a lattice top."""
    rows = [
        "................",
        "................",
        "................",
        ".....oooooo.....",
        "...ooCCCCCCoo...",
        "..oCCFLFFLFCCo..",
        ".oCFLLLLLLLLFCo.",
        ".oCFFLFFLFFLFCo.",
        ".oCLLLLLLLLLLCo.",
        ".oCCFLFFLFFLCCo.",
        ".odCCCCCCCCCCdo.",
        ".oDDdDDDdDDDdDo.",
        "..oDDDDDDDDDDo..",
        "...oooooooooo...",
        "................",
        "................",
    ]
    pal = {"o": (92, 54, 22), "C": (214, 160, 84), "D": (176, 116, 52), "d": (150, 96, 40), "L": (238, 200, 128),
           "F": filling}
    px = grid(rows, pal)
    rng = random.Random(7)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "F" and rng.random() < 0.35:
                px[y][x] = light + (255,)
            elif ch == "C" and rng.random() < 0.2:
                px[y][x] = (230, 180, 104, 255)
    return 16, 16, px


# Pot: copper, mapped 1:1 (walls use rows 7-15 of the side texture).
COPPER = (192, 106, 69)


def pot_side():
    """Outside of the walls (rows 8-15 are used)."""
    rng = random.Random(11)
    px = []
    for y in range(16):
        row = []
        for x in range(16):
            if y == 8:
                c = shade(COPPER, 0.72)  # in the shadow of the lip
            elif y == 15:
                c = (110, 58, 38)
            elif y == 14:
                c = (150, 80, 54)
            else:
                k = 0.93 + 0.1 * rng.random() + (0.13 if x in (4, 5) else 0) - (0.07 if x in (11, 12) else 0)
                c = shade(COPPER, k)
            row.append(c + (255,))
        px.append(row)
    for x in (3, 12):  # rivets
        px[11][x] = (240, 172, 132, 255)
        px[12][x] = (122, 64, 42, 255)
    return 16, 16, px


def pot_rim():
    rng = random.Random(6)
    px = []
    for y in range(16):
        row = []
        for x in range(16):
            k = 1.12 + 0.08 * rng.random()
            if y == 1:
                k = 0.95  # underside of the roll
            row.append(shade(COPPER, k) + (255,))
        px.append(row)
    for x in range(0, 16, 5):
        px[0][x] = shade(COPPER, 1.35) + (255,)  # glints
    return 16, 16, px


def flat_texture(base, var, seed):
    rng = random.Random(seed)
    return 16, 16, [[shade(base, 1 - var / 2 + var * rng.random()) + (255,) for _ in range(16)] for _ in range(16)]


def surface(base, chunks, kind, seed, frames=4):
    """A bubbling liquid surface: `frames` 16x16 frames stacked vertically."""
    rng = random.Random(seed)
    noise = [[rng.random() for _ in range(16)] for _ in range(16)]
    bits = [(rng.randrange(16), rng.randrange(16), rng.randrange(len(chunks)) if chunks else 0) for _ in range(14)]
    bubbles = [(rng.randrange(16), rng.randrange(16), rng.randrange(frames)) for _ in range(6)]
    rows = []
    for f in range(frames):
        for y in range(16):
            row = []
            for x in range(16):
                b = rainbow(x + f, y) if base is None else base
                if kind == "water":
                    ripple = 0.08 * ((x + y * 2 + f * 3) % 7 < 2)
                    c = shade(b, 0.9 + 0.14 * noise[y][x] + ripple)
                else:
                    c = shade(b, 0.88 + 0.18 * noise[y][x])
                row.append(c + (255,))
            rows.append(row)
        top = f * 16
        if kind != "water":
            for x, y, i in bits:
                xx = (x + (f if i % 2 else 0)) % 16
                rows[top + y][xx] = shade(chunks[i], 0.95) + (255,) if chunks else rows[top + y][xx]
        for x, y, start in bubbles:
            if (f - start) % frames < 2:
                r = (f - start) % frames
                for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)) if r else ((0, 0),):
                    px = rows[top + (y + dy) % 16][(x + dx) % 16]
                    rows[top + (y + dy) % 16][(x + dx) % 16] = mix(px[:3], (255, 255, 255), 0.45) + (255,)
    return 16, 16 * frames, rows


def soft_dot(size=8):
    px = []
    c = (size - 1) / 2
    for y in range(size):
        row = []
        for x in range(size):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5 / (size / 2)
            a = max(0, 1 - d) ** 1.3
            row.append((255, 255, 255, int(255 * a)))
        px.append(row)
    return size, size, px


# --------------------------------------------------------------- particles
def particles():
    bubble = {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {"identifier": "mazacraft:pot_bubble",
                            "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/particles"}},
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": "variable.count"},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_box": {"offset": [0, 0, 0], "half_dimensions": [0.26, 0, 0.26], "surface_only": False,
                                                "direction": [0, 1, 0]},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "0.25 + variable.particle_random_1 * 0.35"},
                "minecraft:particle_initial_speed": "0.2 + variable.particle_random_2 * 0.3",
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.6, 0]},
                "minecraft:particle_appearance_billboard": {
                    "size": ["0.04 + variable.particle_random_3 * 0.04", "0.04 + variable.particle_random_3 * 0.04"],
                    "facing_camera_mode": "lookat_xyz",
                    "uv": {"texture_width": 128, "texture_height": 128, "uv": [0, 16], "uv_size": [8, 8]},
                },
                "minecraft:particle_appearance_tinting": {
                    "color": ["variable.color.r", "variable.color.g", "variable.color.b", 1]},
            },
        },
    }
    steam = {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {"identifier": "mazacraft:pot_steam",
                            "basic_render_parameters": {"material": "particles_blend", "texture": "textures/particle/mazacraft_steam"}},
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": "variable.count"},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_box": {"offset": [0, 0, 0], "half_dimensions": [0.25, 0, 0.25], "direction": [0, 1, 0]},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "1.4 + variable.particle_random_1 * 1.2"},
                "minecraft:particle_initial_speed": "0.3 + variable.particle_random_2 * 0.3",
                "minecraft:particle_motion_dynamic": {"linear_acceleration": ["math.sin(v.particle_age * 120 + v.particle_random_4 * 360) * 0.2", 0.35, 0],
                                                      "linear_drag_coefficient": 0.6},
                "minecraft:particle_appearance_billboard": {
                    "size": ["0.12 + v.particle_age * 0.18", "0.12 + v.particle_age * 0.18"],
                    "facing_camera_mode": "lookat_xyz",
                    "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]},
                },
                "minecraft:particle_appearance_tinting": {
                    "color": [1, 1, 1, "0.35 * (1 - v.particle_age / v.particle_lifetime)"]},
            },
        },
    }
    return {"pot_bubble": bubble, "pot_steam": steam}


# --------------------------------------------------------------- writing
def all_foods():
    """(id, name, item json, icon) for every new food."""
    out = []
    for i, s in enumerate(STEWS + [MUSH]):
        ident, name, soup, chunks, _, nut, sat, eff, cures = s
        out.append((ident, name, food_item(ident, nut, sat, eff, cures, 16, True, sparkle=ident == "rainbow_stew"),
                    bowl_icon(soup, chunks, 100 + i)))
    icons = {"fried_egg": fried_egg_icon(), "breakfast_sandwich": sandwich_icon(),
             "apple_pie": pie_icon((178, 104, 28), (222, 150, 50)), "berry_pie": pie_icon((150, 20, 52), (204, 40, 70))}
    for ident, name, nut, sat, eff, stack in SIMPLE_FOODS:
        out.append((ident, name, food_item(ident, nut, sat, eff, [], stack, False), icons[ident]))
    return out


def write_all(bp, rp, png):
    def dump(path, obj):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, indent=2) + "\n")

    def image(path, wh_px):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(png(*wh_px))

    names = {}
    item_tex = json.loads((rp / "textures/item_texture.json").read_text())
    for ident, name, item, icon in all_foods():
        # Same layout as the Prismatic Jelly: item file at the top of items/,
        # icon at the top of textures/items/ (prefixed, so no vanilla clash).
        dump(bp / f"items/{ident}.json", item)
        image(rp / f"textures/items/mazacraft_{ident}.png", icon)
        item_tex["texture_data"][f"mazacraft_{ident}"] = {"textures": f"textures/items/mazacraft_{ident}"}
        names[f"item.mazacraft:{ident}.name"] = name
    dump(rp / "textures/item_texture.json", item_tex)

    for name, recipe in recipes().items():
        dump(bp / f"recipes/cooking/{name}.json", recipe)
    dump(bp / "blocks/cooking_pot.block.json", pot_block())
    (bp / "scripts/cooking/recipes.js").write_text(recipes_js())
    dump(rp / "models/blocks/cooking_pot.geo.json", pot_geometry())

    terrain = json.loads((rp / "textures/terrain_texture.json").read_text())
    flip = json.loads((rp / "textures/flipbook_textures.json").read_text())
    flip = [f for f in flip if not f["atlas_tile"].startswith("mazacraft_pot_")]
    for tex, data in (("side", pot_side()), ("inner", flat_texture(shade(COPPER, 0.62), 0.16, 5)),
                      ("rim", pot_rim()), ("bottom", flat_texture(shade(COPPER, 0.5), 0.12, 7))):
        image(rp / f"textures/blocks/mazacraft/pot_{tex}.png", data)
        terrain["texture_data"][f"mazacraft_pot_{tex}"] = {"textures": f"textures/blocks/mazacraft/pot_{tex}"}
    liquids = [("water", (63, 118, 228), [], "water"), ("broth", (128, 140, 120), [(210, 190, 140), (90, 120, 60), (180, 90, 60)], "broth")]
    liquids += [(s[0], s[2], s[3], "stew") for s in STEWS + [MUSH]]
    for i, (c, base, chunks, kind) in enumerate(liquids):
        image(rp / f"textures/blocks/mazacraft/pot_{c}.png", surface(base, chunks, kind, 40 + i))
        terrain["texture_data"][f"mazacraft_pot_{c}"] = {"textures": f"textures/blocks/mazacraft/pot_{c}"}
        flip.append({"flipbook_texture": f"textures/blocks/mazacraft/pot_{c}", "atlas_tile": f"mazacraft_pot_{c}",
                     "ticks_per_frame": 5})
    dump(rp / "textures/terrain_texture.json", terrain)
    dump(rp / "textures/flipbook_textures.json", flip)

    image(rp / "textures/particle/mazacraft_steam.png", soft_dot())
    for name, effect in particles().items():
        dump(rp / f"particles/{name}.json", effect)

    names["tile.mazacraft:cooking_pot.name"] = "Copper Cooking Pot"
    lang = rp / "texts/en_US.lang"
    lines = [l for l in lang.read_text().splitlines() if l.split("=")[0] not in names]
    lang.write_text("\n".join(lines + [f"{k}={v}" for k, v in names.items()]) + "\n")
