"""Mazacraft V8 - pillager city building pieces.

Every piece is written as a .mcstructure into BP/structures/mazacraft/city/
and is placed by scripts/city/city.js with world.structureManager.place.

Conventions shared with city.js:
  * y = 0 is the ground layer of the levelled city (it replaces the grass);
    the piece stands on top of it.
  * The front (door) of a piece faces north (low z). city.js rotates pieces
    so the front faces the nearest road.
  * Anything not set is structure void, so the levelled ground shows through.
  * Mobs are marked with the invisible block mazacraft:city_spawn. Its
    "mazacraft:kind" state says what to spawn (see KIND below and city.js).
    city.js removes every marker once the city is populated.
  * Fences, iron bars and fence gates are left with default states: city.js
    connects fences and bars after placing, and places the gate fence gates
    itself, so they look right on every game version.
"""

import random

kit = None  # the build.py module, set by write_all

# city_spawn kinds; must match KINDS in scripts/city/city.js
KIND = {
    "pillager": 0, "vindicator": 1, "evoker": 2, "witch": 3, "ravager": 4,
    "farmer": 5, "armorer": 6, "weaponsmith": 7, "toolsmith": 8,
    "fletcher": 9, "librarian": 10, "mason": 11, "butcher": 12,
    "leatherworker": 13, "cleric": 14, "captain": 15,
}
# A block state can hold at most 16 values, so there are at most 16 kinds.
assert len(KIND) <= 16 and sorted(KIND.values()) == list(range(len(KIND)))

# Stair "weirdo_direction": the side the stair climbs towards.
E, W, S, N = 0, 1, 2, 3
# facing_direction for wall banners and ladders.
FD_N, FD_S, FD_W, FD_E = 2, 3, 4, 5

# Block states here follow the current vanilla names, so the palette is
# stamped with the pack's minimum engine version (1.26.30).
CITY_BLOCK_VERSION = (1 << 24) | (26 << 16) | (30 << 8) | 0

LOOT_KEEP = "loot_tables/chests/mazacraft/city_keep.json"
LOOT_SMITHY = "loot_tables/chests/mazacraft/city_smithy.json"


def _palette():
    global AIR, COBBLE, MOSSY, STONE_BRICKS, MOSSY_BRICKS, CRACKED, ANDESITE
    global PLANKS, LOG_Y, LOG_X, LOG_Z, STRIP_X, STRIP_Z, FENCE, BARS
    global CWALL_POST, SLAB, SLAB_TOP, GRAVEL, HAY, LANTERN, LANTERN_HANG
    global CRAFTING, FLETCHING, TARGET, SMITHING, CARTO, BARREL_UP, MUD_BRICKS
    global WEB, PUMPKIN, GRAY_CARPET, RED_CARPET, BLACK_WOOL, SPRUCE_PLANKS
    k = kit
    AIR = k.blk("air")
    COBBLE = k.blk("cobblestone")
    MOSSY = k.blk("mossy_cobblestone")
    STONE_BRICKS = k.blk("stone_bricks")
    MOSSY_BRICKS = k.blk("mossy_stone_bricks")
    CRACKED = k.blk("cracked_stone_bricks")
    ANDESITE = k.blk("polished_andesite")
    PLANKS = k.blk("dark_oak_planks")
    SPRUCE_PLANKS = k.blk("spruce_planks")
    LOG_Y = k.blk("dark_oak_log", pillar_axis="y")
    LOG_X = k.blk("dark_oak_log", pillar_axis="x")
    LOG_Z = k.blk("dark_oak_log", pillar_axis="z")
    STRIP_X = k.blk("stripped_dark_oak_log", pillar_axis="x")
    STRIP_Z = k.blk("stripped_dark_oak_log", pillar_axis="z")
    FENCE = k.blk("dark_oak_fence")
    BARS = k.blk("iron_bars")
    CWALL_POST = None  # cobblestone walls get their states in finish()
    SLAB = k.blk("dark_oak_slab", **{"minecraft:vertical_half": "bottom"})
    SLAB_TOP = k.blk("dark_oak_slab", **{"minecraft:vertical_half": "top"})
    GRAVEL = k.blk("gravel")
    HAY = k.blk("hay_block", deprecated=k.Int(0), pillar_axis="y")
    LANTERN = k.blk("lantern", hanging=k.Byte(0))
    LANTERN_HANG = k.blk("lantern", hanging=k.Byte(1))
    CRAFTING = k.blk("crafting_table")
    FLETCHING = k.blk("fletching_table")
    TARGET = k.blk("target")
    SMITHING = k.blk("smithing_table")
    CARTO = k.blk("cartography_table")
    BARREL_UP = k.blk("barrel", facing_direction=k.Int(1), open_bit=k.Byte(0))
    MUD_BRICKS = k.blk("mud_bricks")
    WEB = k.blk("web")
    PUMPKIN = k.blk("pumpkin", **{"minecraft:cardinal_direction": "south"})
    GRAY_CARPET = k.blk("gray_carpet")
    RED_CARPET = k.blk("red_carpet")
    BLACK_WOOL = k.blk("black_wool")


def stairs(d, upside=False, wood="dark_oak"):
    return kit.blk(f"{wood}_stairs", upside_down_bit=kit.Byte(1 if upside else 0),
                   weirdo_direction=kit.Int(d))


def cardinal(name, facing, **extra):
    return kit.blk(name, **{"minecraft:cardinal_direction": facing}, **extra)


def chest(facing, loot):
    return cardinal("chest", facing), kit.chest(loot)


def wall_banner(fd):
    return kit.blk("wall_banner", facing_direction=kit.Int(fd)), kit.ominous_banner()


def standing_banner(rot=8):
    return kit.blk("standing_banner", ground_sign_direction=kit.Int(rot)), kit.ominous_banner()


def ladder(fd):
    return kit.blk("ladder", facing_direction=kit.Int(fd))


def spawn(kind):
    return kit.blk("mazacraft:city_spawn", **{"mazacraft:kind": kit.Int(KIND[kind])})


CWALL = "minecraft:cobblestone_wall"


def new(sx, sy, sz):
    return kit.Structure(sx, sy, sz)


def put(s, x, y, z, b_ent):
    """set() for (block, block_entity) pairs."""
    b, ent = b_ent
    s.set(x, y, z, b, ent)


def stone_mix(rng):
    r = rng.random()
    return MOSSY if r < 0.22 else COBBLE


def brick_mix(rng):
    r = rng.random()
    return MOSSY_BRICKS if r < 0.15 else CRACKED if r < 0.27 else STONE_BRICKS


def cobble_wall(s, x, y, z):
    s.set(x, y, z, ("__wall__", ()))


# Blocks a cobblestone wall connects to, besides other walls.
SOLID_NAMES = {
    "minecraft:cobblestone", "minecraft:mossy_cobblestone", "minecraft:stone_bricks",
    "minecraft:mossy_stone_bricks", "minecraft:cracked_stone_bricks",
    "minecraft:polished_andesite", "minecraft:dark_oak_planks", "minecraft:dark_oak_log",
    "minecraft:spruce_planks", "minecraft:mud_bricks", "minecraft:hay_block",
}


def finish(s):
    """Give every cobblestone wall its connection states (they exist in the
    1.21.90 palette, unlike the fence and bar connections)."""
    def kind(x, y, z):
        b = s.blocks.get((x, y, z))
        if b is None:
            return None
        return b[0]
    for (x, y, z), b in list(s.blocks.items()):
        if b[0] != "__wall__":
            continue
        conns = {}
        for side, (dx, dz) in (("north", (0, -1)), ("south", (0, 1)),
                               ("west", (-1, 0)), ("east", (1, 0))):
            n = kind(x + dx, y, z + dz)
            ok = n == "__wall__" or n in SOLID_NAMES
            conns[side] = "short" if ok else "none"
        straight = ((conns["north"] != "none" and conns["south"] != "none"
                     and conns["east"] == "none" and conns["west"] == "none")
                    or (conns["east"] != "none" and conns["west"] != "none"
                        and conns["north"] == "none" and conns["south"] == "none"))
        above = kind(x, y + 1, z)
        post = not straight or (above not in (None, "minecraft:air"))
        s.set(x, y, z, kit.blk(
            "cobblestone_wall",
            wall_connection_type_east=conns["east"], wall_connection_type_north=conns["north"],
            wall_connection_type_south=conns["south"], wall_connection_type_west=conns["west"],
            wall_post_bit=kit.Byte(1 if post else 0)))
    return s


def ring(x0, z0, x1, z1):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x1) or z in (z0, z1):
                yield x, z


def air_box(s, x0, y0, z0, x1, y1, z1):
    s.fill(x0, y0, z0, x1, y1, z1, AIR)


def gable_x(s, x0, x1, z0, z1, y0, wall_x=(), fill=None, wood="dark_oak"):
    """Gable roof whose ridge runs along x. Rows climb from z0 and z1 towards
    the middle, one block up per row, starting at y0. The gable walls at
    wall_x are filled in under the roof."""
    fill = fill or PLANKS
    i = 0
    while True:
        lo, hi, y = z0 + i, z1 - i, y0 + i
        if lo > hi:
            break
        for x in range(x0, x1 + 1):
            if lo == hi:
                s.set(x, y, lo, kit.blk(f"{wood}_slab", **{"minecraft:vertical_half": "bottom"}))
            else:
                s.set(x, y, lo, stairs(S, wood=wood))
                s.set(x, y, hi, stairs(N, wood=wood))
        for wx in wall_x:
            for z in range(lo + 1, hi):
                s.set(wx, y, z, fill)
        i += 1
    return y0 + i - 1


def gable_z(s, z0, z1, x0, x1, y0, wall_z=(), fill=None, wood="dark_oak"):
    """Same as gable_x with the ridge running along z."""
    fill = fill or PLANKS
    i = 0
    while True:
        lo, hi, y = x0 + i, x1 - i, y0 + i
        if lo > hi:
            break
        for z in range(z0, z1 + 1):
            if lo == hi:
                s.set(lo, y, z, kit.blk(f"{wood}_slab", **{"minecraft:vertical_half": "bottom"}))
            else:
                s.set(lo, y, z, stairs(E, wood=wood))
                s.set(hi, y, z, stairs(W, wood=wood))
        for wz in wall_z:
            for x in range(lo + 1, hi):
                s.set(x, y, wz, fill)
        i += 1
    return y0 + i - 1


def frame_walls(s, x0, z0, x1, z1, y_base, height, rng, lower=1, posts=()):
    """Walls of a timber-frame building: a cobblestone course, dark oak plank
    infill, log corner posts and a log top plate at y_base + height."""
    top = y_base + height
    for x, z in ring(x0, z0, x1, z1):
        for y in range(y_base, top):
            s.set(x, y, z, stone_mix(rng) if y < y_base + lower else PLANKS)
    for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)) + tuple(posts):
        for y in range(y_base, top + 1):
            s.set(x, y, z, LOG_Y)
    for x in range(x0 + 1, x1):
        s.set(x, top, z0, LOG_X)
        s.set(x, top, z1, LOG_X)
    for z in range(z0 + 1, z1):
        s.set(x0, top, z, LOG_Z)
        s.set(x1, top, z, LOG_Z)


def floor(s, x0, z0, x1, z1, y, rng, inner=None):
    inner = inner or PLANKS
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            edge = x in (x0, x1) or z in (z0, z1)
            s.set(x, y, z, stone_mix(rng) if edge else inner)


# ------------------------------------------------------------------ pieces
def house_a():
    rng = random.Random(11)
    s = new(10, 10, 10)
    floor(s, 1, 1, 8, 8, 0, rng)
    frame_walls(s, 1, 1, 8, 8, 1, 3, rng)
    air_box(s, 2, 1, 2, 7, 4, 7)
    gable_x(s, 0, 9, 0, 9, 4, wall_x=(1, 8))
    for x in range(2, 8):           # attic air under the roof
        for y, (lo, hi) in ((5, (2, 7)), (6, (3, 6)), (7, (4, 5))):
            for z in range(lo, hi + 1):
                s.set(x, y, z, AIR)
    # Door and windows.
    for x in (4, 5):
        s.set(x, 1, 1, AIR)
        s.set(x, 2, 1, AIR)
        s.set(x, 0, 0, COBBLE)
    for x in (2, 7):
        s.set(x, 2, 1, BARS)
        s.set(x, 2, 8, BARS)
    for z in (4, 5):
        s.set(1, 2, z, BARS)
        s.set(8, 2, z, BARS)
    # Inside.
    s.set(2, 1, 7, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    put(s, 3, 1, 7, chest("north", kit.LOOT_TENT))
    s.set(6, 1, 7, FLETCHING)
    s.set(7, 1, 7, HAY)
    s.set(7, 1, 3, CRAFTING)
    s.set(7, 2, 3, LANTERN)
    for x in (2, 3):
        for z in (4, 5):
            s.set(x, 1, z, GRAY_CARPET)
    s.set(5, 1, 5, spawn("pillager"))
    put(s, 8, 1, 0, standing_banner())
    return finish(s)


def house_b():
    rng = random.Random(12)
    s = new(10, 11, 10)
    floor(s, 1, 1, 8, 8, 0, rng, inner=COBBLE)
    for x, z in ring(1, 1, 8, 8):
        for y in range(1, 4):
            s.set(x, y, z, stone_mix(rng))
        s.set(x, 4, z, PLANKS)
        for y in range(5, 8):
            s.set(x, y, z, PLANKS)
        s.set(x, 8, z, PLANKS)
    for x, z in ((1, 1), (8, 1), (1, 8), (8, 8)):
        for y in range(1, 9):
            s.set(x, y, z, LOG_Y)
    air_box(s, 2, 1, 2, 7, 3, 7)
    s.fill(2, 4, 2, 7, 4, 7, PLANKS)      # first floor ceiling
    air_box(s, 2, 5, 2, 7, 7, 7)
    s.fill(2, 8, 2, 7, 8, 7, PLANKS)      # roof deck
    # Merlons around the roof deck.
    for x, z in ring(1, 1, 8, 8):
        if (x + z) % 2 == 0:
            s.set(x, 9, z, COBBLE)
    # Ladder from the ground to the roof, against the back wall.
    for y in range(1, 9):
        s.set(6, y, 7, ladder(FD_N))
    # Door and windows.
    for x in (4, 5):
        s.set(x, 1, 1, AIR)
        s.set(x, 2, 1, AIR)
        s.set(x, 0, 0, COBBLE)
    for x in (2, 7):
        s.set(x, 2, 1, BARS)
    for x in (3, 6):
        s.set(x, 6, 1, BARS)
        s.set(x, 6, 8, BARS)
    for z in (3, 6):
        s.set(1, 6, z, BARS)
        s.set(8, 6, z, BARS)
        s.set(1, 2, z, BARS)
        s.set(8, 2, z, BARS)
    # Ground floor.
    s.set(2, 1, 7, cardinal("smoker", "east"))
    s.set(2, 1, 6, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(7, 1, 2, LANTERN)
    s.set(4, 1, 5, spawn("vindicator"))
    # Upper floor.
    put(s, 2, 5, 7, chest("east", kit.LOOT_TENT))
    s.set(2, 5, 2, CRAFTING)
    s.set(7, 5, 2, LANTERN)
    for x in (3, 4):
        for z in (4, 5):
            s.set(x, 5, z, RED_CARPET)
    # Lookout on the roof.
    s.set(3, 9, 3, spawn("pillager"))
    s.set(1, 10, 1, LANTERN)
    s.set(8, 10, 8, LANTERN)
    return finish(s)


def barracks():
    rng = random.Random(13)
    s = new(10, 10, 10)
    floor(s, 1, 1, 8, 9, 0, rng)
    frame_walls(s, 1, 1, 8, 9, 1, 3, rng, posts=((1, 5), (8, 5)))
    air_box(s, 2, 1, 2, 7, 4, 8)
    gable_z(s, 0, 9, 0, 9, 4, wall_z=(1, 9))
    for z in range(2, 9):
        for y, (lo, hi) in ((5, (2, 7)), (6, (3, 6)), (7, (4, 5))):
            for x in range(lo, hi + 1):
                s.set(x, y, z, AIR)
    for x in (4, 5):
        s.set(x, 1, 1, AIR)
        s.set(x, 2, 1, AIR)
        s.set(x, 0, 0, COBBLE)
    for z in (3, 7):
        s.set(1, 2, z, BARS)
        s.set(8, 2, z, BARS)
    # Bunks: hay mattresses with grey blankets along both long walls.
    for z in (3, 5, 7):
        for x in (2, 7):
            s.set(x, 1, z, HAY)
            s.set(x, 2, z, GRAY_CARPET)
    s.set(2, 1, 4, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(7, 1, 6, FLETCHING)
    s.set(7, 1, 4, FLETCHING)
    put(s, 4, 1, 8, chest("north", kit.LOOT_TENT))
    s.set(5, 1, 8, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(2, 1, 8, LANTERN)
    s.set(7, 1, 8, LANTERN)
    s.set(4, 1, 4, spawn("pillager"))
    s.set(5, 1, 6, spawn("pillager"))
    s.set(4, 1, 2, spawn("vindicator"))
    put(s, 0, 1, 0, standing_banner())
    put(s, 9, 1, 0, standing_banner())
    return finish(s)


def smithy():
    rng = random.Random(14)
    s = new(10, 8, 10)
    for x in range(0, 10):
        for z in range(0, 10):
            s.set(x, 0, z, brick_mix(rng) if 0 < x < 9 and z < 9 else stone_mix(rng))
    # Back and side walls, open front.
    for x in range(0, 10):
        for y in range(1, 4):
            s.set(x, y, 9, stone_mix(rng))
    for z in range(1, 10):
        for y in range(1, 4):
            s.set(0, y, z, stone_mix(rng))
            s.set(9, y, z, stone_mix(rng))
    for x, z in ((0, 0), (9, 0), (0, 9), (9, 9)):
        for y in range(1, 5):
            s.set(x, y, z, LOG_Y)
    for x in range(1, 9):
        s.set(x, 4, 0, LOG_X)
        s.set(x, 4, 9, LOG_X)
    for z in range(1, 9):
        s.set(0, 4, z, LOG_Z)
        s.set(9, 4, z, LOG_Z)
    s.fill(1, 4, 1, 8, 4, 8, SLAB_TOP)
    air_box(s, 1, 1, 1, 8, 3, 8)
    # Forge and chimney.
    s.set(3, 1, 8, cardinal("lit_blast_furnace", "north"))
    s.set(4, 1, 8, cardinal("lit_blast_furnace", "north"))
    s.set(6, 1, 8, cardinal("lit_furnace", "north"))
    for y in range(1, 7):
        s.set(5, y, 8, stone_mix(rng) if y != 1 else COBBLE)
    s.set(5, 7, 8, kit.blk("cobblestone_slab", **{"minecraft:vertical_half": "bottom"}))
    s.set(2, 1, 4, cardinal("anvil", "east"))
    s.set(7, 1, 4, kit.blk("grindstone", attachment="standing", direction=kit.Int(0)))
    s.set(7, 1, 7, SMITHING)
    s.set(2, 1, 7, kit.blk("cauldron", cauldron_liquid="water", fill_level=kit.Int(6)))
    put(s, 1, 1, 8, chest("east", LOOT_SMITHY))
    s.set(8, 1, 8, BARREL_UP, kit.barrel(LOOT_SMITHY))
    s.set(1, 1, 1, LANTERN)
    s.set(8, 1, 1, LANTERN)
    s.set(5, 1, 4, spawn("vindicator"))
    return finish(s)


def pen():
    rng = random.Random(15)
    s = new(10, 5, 10)
    for x, z in ring(0, 0, 9, 9):
        s.set(x, 0, z, stone_mix(rng))
        cobble_wall(s, x, 1, z)
        s.set(x, 2, z, FENCE)
    for x, z in ((0, 0), (9, 0), (0, 9), (9, 9)):
        for y in range(1, 4):
            s.set(x, y, z, LOG_Y)
        s.set(x, 4, z, LANTERN)
    air_box(s, 1, 1, 1, 8, 3, 8)
    for x, z, h in ((1, 1, 2), (2, 1, 1), (1, 2, 1), (8, 8, 2), (7, 8, 1), (8, 1, 1)):
        for y in range(1, 1 + h):
            s.set(x, y, z, HAY)
    s.set(8, 1, 4, kit.blk("cauldron", cauldron_liquid="water", fill_level=kit.Int(6)))
    s.set(8, 1, 5, kit.blk("cauldron", cauldron_liquid="water", fill_level=kit.Int(6)))
    s.set(4, 1, 5, spawn("ravager"))
    return finish(s)


CAGE_SETS = {
    "cages_a": ("armorer", "weaponsmith", "fletcher", None),
    "cages_b": ("librarian", "mason", "butcher", "leatherworker"),
    "cages_c": ("toolsmith", "cleric", None, "armorer"),
}

WORKSTATION = {
    "farmer": lambda: kit.blk("composter", composter_fill_level=kit.Int(3)),
    "armorer": lambda: cardinal("blast_furnace", "south"),
    "weaponsmith": lambda: kit.blk("grindstone", attachment="standing", direction=kit.Int(0)),
    "toolsmith": lambda: SMITHING,
    "fletcher": lambda: FLETCHING,
    "librarian": lambda: cardinal("lectern", "south", powered_bit=kit.Byte(0)),
    "mason": lambda: cardinal("stonecutter_block", "south"),
    "butcher": lambda: cardinal("smoker", "south"),
    "leatherworker": lambda: kit.blk("cauldron", cauldron_liquid="water", fill_level=kit.Int(0)),
    "cleric": lambda: kit.blk("brewing_stand", brewing_stand_slot_a_bit=kit.Byte(0),
                              brewing_stand_slot_b_bit=kit.Byte(0),
                              brewing_stand_slot_c_bit=kit.Byte(0)),
}


def cages(jobs):
    """Four iron-bar cages either side of a guarded aisle. Each cage holds a
    captive villager and the workstation it is made to work at."""
    rng = random.Random(16)
    s = new(10, 6, 10)
    for x in range(4, 6):
        for z in range(0, 10):
            s.set(x, 0, z, brick_mix(rng))
    spots = ((0, 1, "left"), (6, 1, "right"), (0, 6, "left"), (6, 6, "right"))
    for (x0, z0, side), job in zip(spots, jobs):
        x1, z1 = x0 + 3, z0 + 3
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                s.set(x, 0, z, stone_mix(rng))
                s.set(x, 4, z, SLAB)
        for x, z in ring(x0, z0, x1, z1):
            corner = x in (x0, x1) and z in (z0, z1)
            for y in range(1, 4):
                s.set(x, y, z, LOG_Y if corner else BARS)
        air_box(s, x0 + 1, 1, z0 + 1, x1 - 1, 3, z1 - 1)
        far = x0 + 1 if side == "left" else x1 - 1
        near = x1 - 1 if side == "left" else x0 + 1
        if job is None:
            # An empty cage: cobwebs and a hay bed, a warning to the rest.
            s.set(far, 1, z0 + 1, WEB)
            s.set(near, 3, z1 - 1, WEB)
            s.set(far, 1, z1 - 1, HAY)
        else:
            s.set(far, 1, z0 + 1, WORKSTATION[job]())
            s.set(far, 1, z1 - 1, GRAY_CARPET)
            s.set(near, 1, z0 + 2, spawn(job))
        s.set(x0, 5, z0, LANTERN)
    s.set(4, 1, 5, spawn("vindicator"))
    s.set(5, 1, 0, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    return finish(s)


def farm():
    rng = random.Random(17)
    s = new(10, 5, 10)
    for x, z in ring(0, 0, 9, 9):
        s.set(x, 0, z, stone_mix(rng))
        cobble_wall(s, x, 1, z)
        s.set(x, 2, z, FENCE)
    for x, z in ((0, 0), (9, 0), (0, 9), (9, 9)):
        for y in range(1, 4):
            s.set(x, y, z, LOG_Y)
        s.set(x, 4, z, LANTERN)
    crops = ("wheat", "carrots", "potatoes", "wheat", "beetroot", "wheat", "carrots", "wheat")
    for z in range(1, 9):
        for x in range(1, 9):
            if z == 4:
                s.set(x, 0, z, kit.blk("water", liquid_depth=kit.Int(0)))
                s.set(x, 1, z, AIR)
                continue
            s.set(x, 0, z, kit.blk("farmland", moisturized_amount=kit.Int(7)))
            crop = crops[x - 1]
            if crop == "beetroot":
                s.set(x, 1, z, kit.blk("beetroot", growth=kit.Int(7)))
            else:
                s.set(x, 1, z, kit.blk(crop, growth=kit.Int(7)))
            s.set(x, 2, z, AIR)
            s.set(x, 3, z, AIR)
    # A cobblestone corner for the composter and the overseer.
    for x, z in ((1, 1), (8, 8), (1, 8)):
        s.set(x, 0, z, COBBLE)
        s.set(x, 1, z, AIR)
    s.set(1, 1, 1, kit.blk("composter", composter_fill_level=kit.Int(5)))
    s.set(3, 1, 2, spawn("farmer"))
    s.set(6, 1, 6, spawn("farmer"))
    s.set(8, 1, 8, spawn("pillager"))
    return finish(s)


def storage():
    rng = random.Random(18)
    s = new(10, 7, 10)
    for x in range(0, 10):
        for z in range(1, 10):
            s.set(x, 0, z, PLANKS if 0 < x < 9 and 1 < z < 9 else stone_mix(rng))
    for x, z in ((0, 1), (9, 1), (0, 9), (9, 9), (0, 5), (9, 5)):
        for y in range(1, 5):
            s.set(x, y, z, LOG_Y)
    for x in range(1, 9):
        s.set(x, 4, 1, LOG_X)
        s.set(x, 4, 9, LOG_X)
        for y in range(1, 4):
            s.set(x, y, 9, PLANKS)
    for z in range(2, 9):
        s.set(0, 4, z, LOG_Z)
        s.set(9, 4, z, LOG_Z)
    s.fill(0, 5, 1, 9, 5, 9, SLAB)
    air_box(s, 1, 1, 2, 8, 3, 8)
    # Goods.
    for x, h in ((1, 2), (2, 1), (3, 2)):
        for y in range(1, 1 + h):
            s.set(x, y, 8, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    put(s, 5, 1, 8, chest("north", kit.LOOT_TENT))
    put(s, 6, 1, 8, chest("north", kit.LOOT_SUPPLIES))
    for x, z, h in ((8, 8, 3), (8, 7, 2), (7, 8, 2), (8, 6, 1)):
        for y in range(1, 1 + h):
            s.set(x, y, z, HAY)
    for z in (3, 4, 5):
        s.set(1, 1, z, LOG_Z)
    s.set(1, 2, 4, LOG_Z)
    s.set(8, 1, 3, PUMPKIN)
    s.set(7, 1, 3, PUMPKIN)
    s.set(8, 2, 3, CRAFTING)
    s.set(4, 1, 2, LANTERN)
    s.set(4, 1, 5, spawn("pillager"))
    return finish(s)


def training():
    rng = random.Random(19)
    s = new(10, 5, 10)
    for x in range(0, 10):
        s.set(x, 0, 9, stone_mix(rng))
        s.set(x, 0, 0, GRAVEL)
    for x in (2, 5, 8):
        s.set(x, 1, 8, HAY)
        s.set(x, 2, 8, TARGET)
    for x in (2, 7):        # straw dummies
        s.set(x, 1, 3, FENCE)
        s.set(x, 2, 3, HAY)
        s.set(x, 3, 3, cardinal("carved_pumpkin", "north"))
    s.set(0, 1, 5, FLETCHING)
    s.set(0, 1, 6, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(9, 1, 5, FENCE)
    s.set(9, 2, 5, LANTERN)
    put(s, 0, 1, 1, standing_banner())
    s.set(3, 1, 5, spawn("pillager"))
    s.set(6, 1, 6, spawn("pillager"))
    return finish(s)


def watchtower():
    rng = random.Random(20)
    s = new(10, 15, 10)
    floor(s, 2, 2, 7, 7, 0, rng, inner=COBBLE)
    for x, z in ring(2, 2, 7, 7):
        for y in range(1, 10):
            s.set(x, y, z, stone_mix(rng) if y < 4 else PLANKS)
    for x, z in ((2, 2), (7, 2), (2, 7), (7, 7)):
        for y in range(1, 10):
            s.set(x, y, z, LOG_Y)
    air_box(s, 3, 1, 3, 6, 9, 6)
    s.set(4, 1, 2, AIR)
    s.set(4, 2, 2, AIR)
    s.set(4, 0, 1, COBBLE)
    for y in (5, 8):
        s.set(2, y, 4, BARS)
        s.set(7, y, 5, BARS)
    # Platform with a railing and a little roof.
    s.fill(1, 10, 1, 8, 10, 8, PLANKS)
    for y in range(1, 11):
        s.set(4, y, 6, ladder(FD_N))
    for x, z in ring(1, 1, 8, 8):
        s.set(x, 11, z, FENCE)
    for x, z in ((1, 1), (8, 1), (1, 8), (8, 8)):
        for y in range(11, 14):
            s.set(x, y, z, LOG_Y)
    s.fill(1, 14, 1, 8, 14, 8, SLAB)
    s.set(4, 13, 4, LANTERN_HANG)
    s.set(5, 13, 5, LANTERN_HANG)
    put(s, 4, 7, 1, wall_banner(FD_N))
    s.set(6, 1, 6, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(3, 1, 3, LANTERN)
    s.set(3, 11, 3, spawn("pillager"))
    return finish(s)


def city_tent():
    """The V1 small tent, sunk so its floor is the city's ground layer, with
    no dirt footing and a cobblestone rim instead of coarse dirt."""
    rng = random.Random(27)
    src = kit.small_tent()
    sx, sy, sz = src.size
    s = new(sx, sy - 1, sz)
    for (x, y, z), b in src.blocks.items():
        if y == 0:
            continue
        if b[0] == "minecraft:coarse_dirt":
            b = stone_mix(rng)
        elif b[0] == "minecraft:pillager_camp_marker" or b[0] == "mazacraft:pillager_camp_marker":
            b = spawn("pillager")
        s.set(x, y - 1, z, b, src.block_entities.get((x, y, z)))
    return s


def witch_den():
    rng = random.Random(21)
    s = new(10, 9, 10)
    floor(s, 2, 2, 7, 7, 0, rng, inner=SPRUCE_PLANKS)
    for x, z in ring(2, 2, 7, 7):
        for y in range(1, 4):
            s.set(x, y, z, MUD_BRICKS if y == 1 else SPRUCE_PLANKS)
    for x, z in ((2, 2), (7, 2), (2, 7), (7, 7)):
        for y in range(1, 4):
            s.set(x, y, z, LOG_Y)
    air_box(s, 3, 1, 3, 6, 3, 6)
    gable_x(s, 1, 8, 1, 8, 4, wall_x=(2, 7), fill=SPRUCE_PLANKS, wood="spruce")
    for x in range(3, 7):
        for y, (lo, hi) in ((4, (3, 6)), (5, (3, 6)), (6, (4, 5))):
            for z in range(lo, hi + 1):
                s.set(x, y, z, AIR)
    s.set(4, 1, 2, AIR)
    s.set(4, 2, 2, AIR)
    s.set(4, 0, 1, COBBLE)
    s.set(6, 2, 2, BARS)
    s.set(2, 2, 5, BARS)
    s.set(7, 2, 4, BARS)
    s.set(3, 1, 6, kit.blk("cauldron", cauldron_liquid="water", fill_level=kit.Int(6)))
    s.set(4, 1, 6, kit.blk("brewing_stand", brewing_stand_slot_a_bit=kit.Byte(1),
                           brewing_stand_slot_b_bit=kit.Byte(0),
                           brewing_stand_slot_c_bit=kit.Byte(1)))
    put(s, 6, 1, 6, chest("west", kit.LOOT_TENT))
    s.set(6, 1, 3, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(3, 1, 3, kit.blk("flower_pot", update_bit=kit.Byte(0)))
    s.set(5, 3, 5, LANTERN_HANG)
    s.set(4, 1, 4, spawn("witch"))
    s.set(1, 1, 0, cardinal("lit_pumpkin", "north"))
    s.set(8, 1, 1, cardinal("lit_pumpkin", "north"))
    return finish(s)


def campfire_square():
    rng = random.Random(22)
    s = new(10, 4, 10)
    for x in range(1, 9):
        for z in range(1, 9):
            if (x in (1, 8)) and (z in (1, 8)):
                continue
            s.set(x, 0, z, GRAVEL if rng.random() < 0.35 else stone_mix(rng))
    s.set(4, 1, 5, kit.CAMPFIRE)
    s.set(5, 1, 5, kit.CAMPFIRE)
    for z in (4, 5, 6):
        s.set(2, 1, z, STRIP_Z)
        s.set(7, 1, z, STRIP_Z)
    for x in (4, 5):
        s.set(x, 1, 8, STRIP_X)
    put(s, 1, 1, 1, standing_banner())
    put(s, 8, 1, 1, standing_banner())
    s.set(8, 1, 8, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(1, 1, 8, HAY)
    s.set(3, 1, 2, spawn("pillager"))
    s.set(6, 1, 2, spawn("vindicator"))
    return finish(s)


def keep():
    """The warlord's keep in the middle of the plaza: four storeys with a
    doorway on every side, loot on every floor and the evoker on the roof."""
    rng = random.Random(23)
    s = new(15, 24, 15)
    lo, hi, c = 2, 12, 7
    for x in range(1, 14):
        for z in range(1, 14):
            s.set(x, 0, z, brick_mix(rng))
    for x, z in ring(lo, lo, hi, hi):
        for y in range(1, 6):
            s.set(x, y, z, stone_mix(rng))
        for y in range(6, 18):
            s.set(x, y, z, PLANKS)
        s.set(x, 6, z, STONE_BRICKS)
        s.set(x, 12, z, LOG_X if z in (lo, hi) else LOG_Z)
    for x, z in ((lo, lo), (hi, lo), (lo, hi), (hi, hi), (lo, c - 3), (lo, c + 3),
                 (hi, c - 3), (hi, c + 3), (c - 3, lo), (c + 3, lo), (c - 3, hi), (c + 3, hi)):
        for y in range(1, 18):
            s.set(x, y, z, LOG_Y)
    air_box(s, lo + 1, 1, lo + 1, hi - 1, 17, hi - 1)
    for y in (6, 12):
        s.fill(lo + 1, y, lo + 1, hi - 1, y, hi - 1, PLANKS)
    # Doorways on all four sides, three wide and three high.
    for d in (c - 1, c, c + 1):
        for y in (1, 2, 3):
            s.set(d, y, lo, AIR)
            s.set(d, y, hi, AIR)
            s.set(lo, y, d, AIR)
            s.set(hi, y, d, AIR)
    # Windows.
    for y in (8, 9, 14, 15):
        for d in (c - 1, c + 1):
            s.set(d, y, lo, BARS)
            s.set(d, y, hi, BARS)
            s.set(lo, y, d, BARS)
            s.set(hi, y, d, BARS)
    # Ladder up every floor to the roof.
    for y in range(1, 19):
        s.set(10, y, 11, ladder(FD_N))
    # Roof deck with a railing and a pavilion for the warlord.
    s.fill(1, 18, 1, 13, 18, 13, PLANKS)
    s.set(10, 18, 11, ladder(FD_N))
    for x, z in ring(1, 1, 13, 13):
        s.set(x, 19, z, FENCE)
    for x, z in ((1, 1), (13, 1), (1, 13), (13, 13)):
        s.set(x, 19, z, LOG_Y)
        s.set(x, 20, z, LANTERN)
    for x, z in ((5, 5), (9, 5), (5, 9), (9, 9)):
        for y in range(19, 22):
            s.set(x, y, z, LOG_Y)
    s.fill(4, 22, 4, 10, 22, 10, SLAB)
    s.fill(5, 22, 5, 9, 22, 9, PLANKS)
    s.fill(6, 23, 6, 8, 23, 8, SLAB)
    s.set(7, 21, 7, LANTERN_HANG)
    put(s, 7, 19, 5, standing_banner(0))
    put(s, 7, 19, 9, standing_banner(8))
    # Banners on every face.
    for y in (4, 15):
        put(s, c, y, lo - 1, wall_banner(FD_N))
        put(s, c, y + 0, hi + 1, wall_banner(FD_S))
        put(s, lo - 1, y, c, wall_banner(FD_W))
        put(s, hi + 1, y, c, wall_banner(FD_E))
    # Ground floor: the guard room.
    s.set(3, 1, 3, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(3, 1, 4, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(11, 1, 3, CRAFTING)
    s.set(11, 1, 4, FLETCHING)
    s.set(3, 1, 11, LANTERN)
    s.set(11, 1, 9, LANTERN)
    put(s, 4, 1, 11, chest("north", kit.LOOT_TENT))
    s.set(5, 1, 5, spawn("vindicator"))
    s.set(9, 1, 9, spawn("vindicator"))
    # Second floor: the witch's study.
    s.set(3, 7, 3, kit.blk("brewing_stand", brewing_stand_slot_a_bit=kit.Byte(1),
                           brewing_stand_slot_b_bit=kit.Byte(1),
                           brewing_stand_slot_c_bit=kit.Byte(0)))
    s.set(4, 7, 3, kit.blk("cauldron", cauldron_liquid="water", fill_level=kit.Int(6)))
    s.set(3, 7, 4, cardinal("lectern", "east", powered_bit=kit.Byte(0)))
    put(s, 11, 7, 3, chest("west", LOOT_KEEP))
    s.set(3, 7, 11, LANTERN)
    s.set(11, 7, 9, LANTERN)
    for x in range(5, 10):
        for z in range(5, 10):
            s.set(x, 7, z, RED_CARPET)
    s.set(7, 7, 7, spawn("witch"))
    # Third floor: the treasury.
    put(s, 3, 13, 3, chest("south", LOOT_KEEP))
    put(s, 4, 13, 3, chest("south", LOOT_KEEP))
    s.set(11, 13, 3, CARTO)
    s.set(3, 13, 11, LANTERN)
    s.set(11, 13, 9, LANTERN)
    for x, z in ((5, 11), (6, 11), (3, 6), (3, 7)):
        s.set(x, 13, z, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    s.set(7, 13, 7, spawn("captain"))
    # Roof: the evoker.
    s.set(7, 19, 7, spawn("evoker"))
    return finish(s)


def corner_tower():
    rng = random.Random(24)
    s = new(9, 12, 9)
    lo, hi = 1, 7
    for x in range(lo, hi + 1):
        for z in range(lo, hi + 1):
            s.set(x, 0, z, COBBLE)
    for x, z in ring(lo, lo, hi, hi):
        for y in range(1, 6):
            s.set(x, y, z, stone_mix(rng))
    for x, z in ((lo, lo), (hi, lo), (lo, hi), (hi, hi)):
        for y in range(1, 10):
            s.set(x, y, z, LOG_Y)
    air_box(s, lo + 1, 1, lo + 1, hi - 1, 5, hi - 1)
    s.fill(lo, 6, lo, hi, 6, hi, PLANKS)       # deck, level with the wall walk
    for y in range(1, 7):
        s.set(4, y, 2, ladder(FD_S))
    # Merlons, with gaps where the wall walks come in.
    for x, z in ring(lo, lo, hi, hi):
        along = x if z in (lo, hi) else z
        if along in (3, 4, 5):
            continue
        if (x, z) in ((lo, lo), (hi, lo), (lo, hi), (hi, hi)):
            continue
        if along % 2 == 0:
            s.set(x, 7, z, stone_mix(rng))
    s.fill(lo, 10, lo, hi, 10, hi, SLAB)
    s.fill(lo + 2, 10, lo + 2, hi - 2, 10, hi - 2, PLANKS)
    s.fill(lo + 3, 11, lo + 3, hi - 3, 11, hi - 3, SLAB)
    s.set(4, 9, 4, LANTERN_HANG)
    for p in (2, 6):
        put(s, p, 4, 0, wall_banner(FD_N))
        put(s, p, 4, 8, wall_banner(FD_S))
        put(s, 0, 4, p, wall_banner(FD_W))
        put(s, 8, 4, p, wall_banner(FD_E))
    s.set(4, 1, 5, BARREL_UP, kit.barrel(kit.LOOT_SUPPLIES))
    put(s, 5, 1, 5, chest("north", kit.LOOT_TENT))
    s.set(2, 1, 5, LANTERN)
    s.set(5, 7, 5, spawn("pillager"))
    return finish(s)


def gatehouse():
    """Gate across a wall. Symmetric front to back, so it looks the same from
    inside and outside the city. city.js puts closed fence gates in the
    wall line (z 3..4, x 3..7, y 1)."""
    rng = random.Random(25)
    s = new(11, 10, 8)
    for x0 in (0, 8):
        for x in range(x0, x0 + 3):
            for z in range(1, 7):
                s.set(x, 0, z, COBBLE)
                for y in range(1, 8):
                    s.set(x, y, z, stone_mix(rng) if y < 4 else PLANKS)
        for x, z in ((x0, 1), (x0 + 2, 1), (x0, 6), (x0 + 2, 6)):
            for y in range(1, 9):
                s.set(x, y, z, LOG_Y)
        for x, z in ring(x0, 1, x0 + 2, 6):
            if (x + z) % 2 == 1:
                s.set(x, 8, z, stone_mix(rng))
        s.set(x0 + 1, 8, 3, LANTERN)
        s.set(x0 + 1, 8, 4, LANTERN)
    for x in range(3, 8):
        for z in range(1, 7):
            s.set(x, 0, z, brick_mix(rng))
            for y in range(1, 5):
                s.set(x, y, z, AIR)
            s.set(x, 5, z, PLANKS if z in (1, 6) else LOG_Z)
        for z in (3, 4):
            s.set(x, 6, z, PLANKS)
            s.set(x, 4, z, BARS)        # portcullis teeth
        for z in (1, 6):
            if x % 2 == 1:
                s.set(x, 6, z, stone_mix(rng))
    for x in (1, 9):
        put(s, x, 5, 0, wall_banner(FD_N))
        put(s, x, 5, 7, wall_banner(FD_S))
    return finish(s)


def wall_segment():
    """11 blocks of city wall. z0 is the outside (banners), z1 the outer wall
    course with merlons, z2 the inner course with the wall walk on top."""
    rng = random.Random(26)
    s = new(11, 9, 3)
    for x in range(11):
        for z in (1, 2):
            s.set(x, 0, z, COBBLE)
            for y in (1, 2):
                s.set(x, y, z, stone_mix(rng))
            for y in (3, 4, 5):
                s.set(x, y, z, LOG_Y if x in (0, 5) else PLANKS)
        s.set(x, 6, 1, stone_mix(rng))
        s.set(x, 6, 2, PLANKS)
        if x % 2 == 0:
            s.set(x, 7, 1, stone_mix(rng))
    put(s, 8, 4, 0, wall_banner(FD_N))
    return finish(s)


def probe():
    """A 2x1x2 marker used once per world to learn which way the engine
    turns a structure for Rotate90."""
    s = new(2, 1, 2)
    s.set(1, 0, 0, COBBLE)
    return s


def pieces():
    out = {
        "house_a": house_a(),
        "house_b": house_b(),
        "barracks": barracks(),
        "smithy": smithy(),
        "pen": pen(),
        "farm": farm(),
        "storage": storage(),
        "training": training(),
        "watchtower": watchtower(),
        "tent": city_tent(),
        "witch_den": witch_den(),
        "campfire": campfire_square(),
        "keep": keep(),
        "corner_tower": corner_tower(),
        "gatehouse": gatehouse(),
        "wall": wall_segment(),
        "probe": probe(),
    }
    for name, jobs in CAGE_SETS.items():
        out[name] = cages(jobs)
    return out


def write_all(BP, build_module):
    global kit
    kit = build_module
    _palette()
    out = BP / "structures" / "mazacraft" / "city"
    out.mkdir(parents=True, exist_ok=True)
    all_pieces = pieces()
    for name, s in all_pieces.items():
        s.version = CITY_BLOCK_VERSION
        (out / f"{name}.mcstructure").write_bytes(kit.nbt_file(s.to_nbt()))
    lines = ["// Generated by tools/city_assets.py - do not edit by hand.",
             "// Size [x, y, z] of every pillager city piece (front faces north).",
             "export const PIECES = {"]
    for name, s in all_pieces.items():
        sx, sy, sz = s.size
        lines.append(f"  {name}: [{sx}, {sy}, {sz}],")
    lines.append("};")
    lines.append("")
    lines.append("export const KIND = {")
    for k, v in KIND.items():
        lines.append(f"  {k}: {v},")
    lines.append("};")
    (BP / "scripts" / "city").mkdir(parents=True, exist_ok=True)
    (BP / "scripts" / "city" / "pieces.js").write_text("\n".join(lines) + "\n")
    return all_pieces
