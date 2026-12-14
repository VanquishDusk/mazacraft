#!/usr/bin/env python3
"""Build the Mazacraft add-on.

* Stamps the version from ../VERSION into both pack manifests (V1, V2, ...).
* Generates the pillager tent .mcstructure files (little-endian NBT).
* Generates textures: camp marker, animated Prism Portal and the mobs.
* Zips everything into dist/Mazacraft_V<n>.mcaddon.

Run:  python3 tools/build.py
"""
import colorsys
import json
import sys
import math
import struct
import zlib
import zipfile
from pathlib import Path

import biaurelia_assets
import cooking_assets
import golem_assets
import savior_assets
import city_assets
import desert_assets
import pyramid_assets
import ocean_assets
import prehistoric_assets
import devonian_assets
import wood_assets

ROOT = Path(__file__).resolve().parent.parent
BP = ROOT / "packs" / "behavior_pack"
RP = ROOT / "packs" / "resource_pack"
DIST = ROOT / "dist"

# Block palette version written into structures: 1.21.90.0. All block states
# below match the vanilla block data for this version and later.
BLOCK_VERSION = (1 << 24) | (21 << 16) | (90 << 8) | 0

# ---------------------------------------------------------------- NBT writer
TAG_BYTE, TAG_INT, TAG_STRING, TAG_LIST, TAG_COMPOUND = 1, 3, 8, 9, 10


class Byte(int):
    pass


class Int(int):
    pass


def _tag_type(v):
    if isinstance(v, Byte) or isinstance(v, bool):
        return TAG_BYTE
    if isinstance(v, int):
        return TAG_INT
    if isinstance(v, str):
        return TAG_STRING
    if isinstance(v, list):
        return TAG_LIST
    if isinstance(v, dict):
        return TAG_COMPOUND
    raise TypeError(type(v))


def _str(s):
    b = s.encode("utf-8")
    return struct.pack("<H", len(b)) + b


def _payload(v):
    t = _tag_type(v)
    if t == TAG_BYTE:
        return struct.pack("<b", int(v))
    if t == TAG_INT:
        return struct.pack("<i", int(v))
    if t == TAG_STRING:
        return _str(v)
    if t == TAG_LIST:
        inner = _tag_type(v[0]) if v else TAG_COMPOUND
        return struct.pack("<bi", inner, len(v)) + b"".join(_payload(x) for x in v)
    out = b""
    for k, x in v.items():
        out += struct.pack("<b", _tag_type(x)) + _str(k) + _payload(x)
    return out + b"\x00"


def nbt_file(root):
    return struct.pack("<b", TAG_COMPOUND) + _str("") + _payload(root)


# ------------------------------------------------------------ structure kit
def blk(name, **states):
    return ("minecraft:" + name if ":" not in name else name, tuple(sorted(states.items())))


AIR = blk("air")
DIRT = blk("dirt")
COARSE = blk("coarse_dirt")
PLANKS = blk("dark_oak_planks")
LOG_Y = blk("dark_oak_log", pillar_axis="y")
LOG_X = blk("dark_oak_log", pillar_axis="x")
LOG_Z = blk("dark_oak_log", pillar_axis="z")
STRIPPED_X = blk("stripped_dark_oak_log", pillar_axis="x")
WHITE = blk("white_wool")
GRAY = blk("gray_wool")
GRAY_CARPET = blk("gray_carpet")
CHEST_N = blk("chest", **{"minecraft:cardinal_direction": "north"})
BARREL_UP = blk("barrel", facing_direction=Int(1), open_bit=Byte(0))
CAMPFIRE = blk("campfire", extinguished=Byte(0), **{"minecraft:cardinal_direction": "south"})
FLETCHING = blk("fletching_table")
CRAFTING = blk("crafting_table")
HAY = blk("hay_block", deprecated=Int(0), pillar_axis="y")
LANTERN = blk("lantern", hanging=Byte(0))
TARGET = blk("target")
BANNER = blk("standing_banner", ground_sign_direction=Int(8))
COBBLE = blk("cobblestone")
MOSSY = blk("mossy_cobblestone")


def marker(group):
    return blk("mazacraft:pillager_camp_marker",
               **{"mazacraft:group_size": Int(group), "mazacraft:spawned": Byte(0)})


LOOT_TENT = "loot_tables/chests/mazacraft/pillager_tent.json"
LOOT_SUPPLIES = "loot_tables/chests/mazacraft/pillager_tent_supplies.json"


class Structure:
    def __init__(self, sx, sy, sz):
        self.size = (sx, sy, sz)
        self.blocks = {}  # (x,y,z) -> block; anything unset is structure void
        self.block_entities = {}
        self.version = BLOCK_VERSION

    def set(self, x, y, z, b, entity=None):
        sx, sy, sz = self.size
        assert 0 <= x < sx and 0 <= y < sy and 0 <= z < sz, (x, y, z)
        self.blocks[(x, y, z)] = b
        if entity is not None:
            self.block_entities[(x, y, z)] = entity
        else:
            self.block_entities.pop((x, y, z), None)

    def fill(self, x0, y0, z0, x1, y1, z1, b):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    self.set(x, y, z, b)

    def to_nbt(self):
        sx, sy, sz = self.size
        palette, index_of = [], {}
        layer0 = []
        position_data = {}
        for x in range(sx):
            for y in range(sy):
                for z in range(sz):
                    b = self.blocks.get((x, y, z))
                    if b is None:
                        layer0.append(Int(-1))
                        continue
                    if b not in index_of:
                        index_of[b] = len(palette)
                        palette.append(b)
                    flat = len(layer0)
                    layer0.append(Int(index_of[b]))
                    ent = self.block_entities.get((x, y, z))
                    if ent is not None:
                        data = dict(ent)
                        data.update({"x": Int(x), "y": Int(y), "z": Int(z), "isMovable": Byte(1)})
                        position_data[str(flat)] = {"block_entity_data": data}
        block_palette = [
            {"name": name, "states": {k: v for k, v in states}, "version": Int(self.version)}
            for name, states in palette
        ]
        return {
            "format_version": Int(1),
            "size": [Int(sx), Int(sy), Int(sz)],
            "structure_world_origin": [Int(0), Int(0), Int(0)],
            "structure": {
                "block_indices": [layer0, [Int(-1)] * len(layer0)],
                "entities": [],
                "palette": {
                    "default": {
                        "block_palette": block_palette,
                        "block_position_data": position_data,
                    }
                },
            },
        }


def chest(loot):
    return {"id": "Chest", "LootTable": loot, "LootTableSeed": Int(0), "Findable": Byte(0)}


def barrel(loot):
    return {"id": "Barrel", "LootTable": loot, "LootTableSeed": Int(0), "Findable": Byte(0)}


def ominous_banner():
    # Type 1 = illager (ominous) banner.
    return {"id": "Banner", "Base": Int(15), "Type": Int(1)}


def a_frame_tent(s, x0, z0, width, length, floor_y):
    """A-frame tent. width must be odd. The entrance is on the low-z end (north).

    Layer floor_y-1 is a dirt footing, floor_y is the floor (it replaces the
    surface block), and the canvas starts at floor_y+1.
    Returns the list of interior air cells at floor level (y = floor_y+1).
    """
    x1, z1 = x0 + width - 1, z0 + length - 1
    half = width // 2
    mid = x0 + half
    # Footing and floor.
    s.fill(x0, floor_y - 1, z0, x1, floor_y - 1, z1, DIRT)
    s.fill(x0, floor_y, z0, x1, floor_y, z1, COARSE)
    s.fill(x0 + 1, floor_y, z0 + 1, x1 - 1, floor_y, z1 - 1, PLANKS)
    # Canvas: each row up steps in by one on both sides.
    for step in range(half):
        y = floor_y + 1 + step
        lx, rx = x0 + step, x1 - step
        for z in range(z0, z1 + 1):
            s.set(lx, y, z, GRAY)
            s.set(rx, y, z, GRAY)
            for x in range(lx + 1, rx):
                end = z in (z0, z1)
                s.set(x, y, z, WHITE if end else AIR)
    # Ridge pole.
    ridge_y = floor_y + 1 + half
    for z in range(z0, z1 + 1):
        s.set(mid, ridge_y, z, LOG_Z)
    # Corner posts.
    for x in (x0, x1):
        for z in (z0, z1):
            s.set(x, floor_y + 1, z, LOG_Y)
    # Doorway in the front (north) gable.
    s.set(mid, floor_y + 1, z0, AIR)
    s.set(mid, floor_y + 2, z0, AIR)
    if width >= 7:
        s.set(mid - 1, floor_y + 1, z0, AIR)
        s.set(mid + 1, floor_y + 1, z0, AIR)


def large_tent():
    # 11 x 6 x 13. Tent: x2..8, z4..12, floor at y1. Camp yard: z0..3.
    s = Structure(11, 6, 13)
    a_frame_tent(s, 2, 4, 7, 9, floor_y=1)
    y = 2
    # Inside the tent.
    s.set(6, y, 11, CHEST_N, chest(LOOT_TENT))
    s.set(4, y, 11, BARREL_UP, barrel(LOOT_SUPPLIES))
    s.set(3, y, 11, HAY)
    s.set(7, y, 11, FLETCHING)
    s.set(7, y, 6, LANTERN)
    s.set(3, y, 6, CRAFTING)
    for x in (4, 5, 6):
        for z in (9, 10):
            s.set(x, y, z, GRAY_CARPET)
    s.set(5, y, 7, marker(4))
    # Camp yard in front of the entrance.
    s.set(5, y, 1, CAMPFIRE)
    s.set(3, y, 1, STRIPPED_X)
    s.set(7, y, 1, STRIPPED_X)
    s.set(1, y, 3, BANNER, ominous_banner())
    # Crossbow practice: target on a hay bale.
    s.set(9, y, 0, HAY)
    s.set(9, y + 1, 0, TARGET)
    # Supplies along the right side.
    s.set(9, y, 6, HAY)
    s.set(9, y, 7, HAY)
    s.set(9, y + 1, 6, HAY)
    s.set(9, y, 9, BARREL_UP, barrel(LOOT_SUPPLIES))
    # Woodpile along the left side.
    s.set(1, y, 8, LOG_Z)
    s.set(1, y, 9, LOG_Z)
    s.set(1, y + 1, 8, LOG_Z)
    s.set(1, y, 11, MOSSY)
    s.set(1, y, 12, COBBLE)
    return s


def small_tent():
    # 7 x 5 x 9. Tent: x1..5, z2..8, floor at y1. Campfire in front.
    s = Structure(7, 5, 9)
    a_frame_tent(s, 1, 2, 5, 7, floor_y=1)
    y = 2
    s.set(4, y, 7, CHEST_N, chest(LOOT_TENT))
    s.set(2, y, 7, BARREL_UP, barrel(LOOT_SUPPLIES))
    s.set(2, y, 3, LANTERN)
    s.set(3, y, 5, marker(2))
    s.set(3, y, 0, CAMPFIRE)
    s.set(0, y, 1, BANNER, ominous_banner())
    s.set(6, y, 4, HAY)
    s.set(6, y, 5, HAY)
    return s


# ----------------------------------------------------------------- textures
def png(width, height, pixels):
    """pixels: list of rows, each a list of (r, g, b, a) tuples."""
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def transparent_png(size=16):
    return png(size, size, [[(0, 0, 0, 0)] * size for _ in range(size)])


def rainbow_portal_png(size=16, frames=32):
    """Animated swirl of rainbow colours, stacked vertically for a flipbook."""
    rows = []
    for f in range(frames):
        t = f / frames
        for y in range(size):
            row = []
            for x in range(size):
                cx, cy = x - 7.5, y - 7.5
                r = math.hypot(cx, cy)
                ang = math.atan2(cy, cx) / (2 * math.pi)
                wave = 0.08 * math.sin(2 * math.pi * (x / 8 + t))
                hue = (ang + r * 0.045 - t + wave) % 1.0
                sparkle = 0.5 + 0.5 * math.sin(2 * math.pi * (2 * t + (x * 7 + y * 13) / 23))
                sat = 0.55 + 0.25 * math.sin(2 * math.pi * (r / 6 - t))
                val = 0.85 + 0.15 * sparkle
                rr, gg, bb = colorsys.hsv_to_rgb(hue, sat, val)
                alpha = int(175 + 45 * sparkle)
                row.append((int(rr * 255), int(gg * 255), int(bb * 255), alpha))
            rows.append(row)
    return png(size, size * frames, rows)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [[(0, 0, 0, 0)] * w for _ in range(h)]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = c if len(c) == 4 else (*c, 255)

    def rect(self, x, y, w, h, fn):
        """fn(i, j) -> colour for local pixel (i, j)."""
        for j in range(h):
            for i in range(w):
                self.set(x + i, y + j, fn(i, j))

    def box(self, u, v, w, h, d, side, top=None, front=None):
        """Paints a cube's box UV layout. Each painter is fn(i, j, fw, fh)."""
        top = top or side
        front = front or side
        faces = [  # (x, y, width, height, painter)
            (u + d, v, w, d, top), (u + d + w, v, w, d, top),
            (u, v + d, d, h, side), (u + d, v + d, w, h, front),
            (u + d + w, v + d, d, h, side), (u + 2 * d + w, v + d, w, h, side),
        ]
        for x, y, fw, fh, fn in faces:
            self.rect(x, y, fw, fh, lambda i, j: fn(i, j, fw, fh))

    def png(self):
        return png(self.w, self.h, self.px)


RAINBOW_RGB = [(220, 40, 40), (245, 140, 30), (250, 215, 40), (90, 200, 60),
               (60, 170, 235), (60, 80, 220), (150, 70, 210)]


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def noise_px(i, j, salt):
    return ((i * 73856093) ^ (j * 19349663) ^ (salt * 83492791)) % 1000 / 1000


def glimmerwing_png():
    c = Canvas(32, 32)
    dark = (45, 25, 70)
    c.box(0, 0, 2, 2, 6, lambda i, j, w, h: shade(dark, 0.9 + 0.3 * noise_px(i, j, 1)))
    c.box(16, 0, 2, 2, 2, lambda i, j, w, h: shade(dark, 1.1),
          front=lambda i, j, w, h: (255, 240, 120) if j == 0 else shade(dark, 1.1))
    c.rect(24, 0, 3, 2, lambda i, j: (40, 20, 60) if i != 1 else (0, 0, 0, 0))

    # 7 columns out from the body (i) by 8 rows front to back (j):
    # forewing on top, smaller hindwing below.
    mask = [".#####.", "#######", "#######", "######.", "#####..", "######.", ".#####.", "..###.."]
    spots = {(5, 1), (4, 6)}

    def filled(i, j):
        return 0 <= j < 8 and 0 <= i < 7 and mask[j][i] == "#"

    def wing(i, j):
        if not filled(i, j):
            return (0, 0, 0, 0)
        if (i, j) in spots:
            return (255, 255, 255)
        outline = any(not filled(i + di, j + dj) for di, dj in ((1, 0), (0, 1), (0, -1))) or \
            (i > 0 and not filled(i - 1, j))
        if outline and i > 0:
            return (35, 20, 55)
        return RAINBOW_RGB[i]
    c.rect(0, 10, 7, 8, wing)
    return c.png()


def prismhorn_png():
    c = Canvas(64, 64)
    pearl = (244, 238, 250)

    def coat(i, j, w, h):
        n = noise_px(i, j, 3)
        if n > 0.975:
            return RAINBOW_RGB[int(n * 1000) % 7][:3]
        return shade(pearl, 0.92 + 0.1 * n)
    c.box(0, 0, 10, 8, 16, coat)                      # body
    c.box(0, 24, 4, 8, 4, coat)                       # neck

    def face(i, j, w, h):                             # front of the snout
        return (240, 170, 200) if j >= 2 else coat(i, j, w, h)

    def head_side(i, j, w, h):                        # sides: eye near the back
        if j == 1 and w - 4 <= i <= w - 3:
            return (40, 20, 70) if i == w - 4 else (120, 200, 255)
        if j >= 3 and i <= 2:
            return (235, 175, 205)
        return coat(i, j, w, h)
    c.box(16, 24, 5, 5, 9, head_side, front=face)

    def horn(i, j, w, h):
        return RAINBOW_RGB[(j + i) % 7] if (j + i) % 2 == 0 else (255, 235, 140)
    c.box(44, 24, 1, 5, 1, horn)
    c.box(48, 24, 1, 2, 1, coat)
    c.box(52, 24, 1, 2, 1, coat)

    def stripes(i, j, w, h):
        return shade(RAINBOW_RGB[j % 7], 0.9 + 0.2 * noise_px(i, j, 5))
    c.box(0, 38, 1, 12, 3, stripes)                   # mane
    c.box(8, 38, 2, 9, 2, stripes)                    # tail

    def legs(i, j, w, h):
        return (150, 90, 210) if h == 10 and j >= 8 else coat(i, j, w, h)
    c.box(16, 38, 3, 10, 3, legs)
    return c.png()


# --------------------------------------------------------------------- main
def stamp_version(manifest_path, v, label):
    m = json.loads(manifest_path.read_text())
    m["header"]["name"] = f"Mazacraft {label} V{v}"
    m["header"]["version"] = [v, 0, 0]
    for mod in m["modules"]:
        mod["version"] = [v, 0, 0]
    for dep in m.get("dependencies", []):
        if "uuid" in dep:
            dep["version"] = [v, 0, 0]
    desc = m["header"]["description"]
    m["header"]["description"] = f"Mazacraft V{v}" + desc[desc.index(" - "):]
    manifest_path.write_text(json.dumps(m, indent=2) + "\n")


def check_block_states():
    """The game drops a block whose state has more than 16 values (and with
    it the block's item and every recipe that makes it)."""
    for f in sorted((BP / "blocks").rglob("*.json")):
        states = json.loads(f.read_text())["minecraft:block"]["description"].get("states", {})
        for name, spec in states.items():
            values = spec.get("values", spec) if isinstance(spec, dict) else spec
            n = values["max"] - values["min"] + 1 if isinstance(values, dict) else len(values)
            if n > 16:
                raise SystemExit(f"{f.name}: state {name} has {n} values; the most a block state can have is 16")


def main():
    v = int((ROOT / "VERSION").read_text().strip())
    stamp_version(BP / "manifest.json", v, "BP")
    stamp_version(RP / "manifest.json", v, "RP")

    out = BP / "structures" / "mazacraft"
    out.mkdir(parents=True, exist_ok=True)
    (out / "pillager_tent_large.mcstructure").write_bytes(nbt_file(large_tent().to_nbt()))
    (out / "pillager_tent_small.mcstructure").write_bytes(nbt_file(small_tent().to_nbt()))
    (RP / "textures" / "blocks" / "camp_marker.png").write_bytes(transparent_png())
    (RP / "textures" / "blocks" / "rainbow_portal.png").write_bytes(rainbow_portal_png())
    mobs = RP / "textures" / "entity" / "mazacraft"
    mobs.mkdir(parents=True, exist_ok=True)
    (mobs / "glimmerwing.png").write_bytes(glimmerwing_png())
    (mobs / "prismhorn.png").write_bytes(prismhorn_png())
    biaurelia_assets.write_all(RP, png)
    golem_assets.write_all(RP)
    cooking_assets.write_all(BP, RP, png)
    savior_assets.write_all(RP, png)
    city_assets.write_all(BP, sys.modules[__name__])
    desert_assets.write_all(BP, RP, png)
    pyramid_assets.write_all(BP, RP, png)
    ocean_assets.write_all(BP, RP, png)
    prehistoric_assets.write_all(BP, RP, png)
    devonian_assets.write_all(BP, RP, png)
    wood_assets.write_all(BP, RP)
    check_block_states()

    DIST.mkdir(exist_ok=True)
    target = DIST / f"Mazacraft_V{v}.mcaddon"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for pack, name in ((BP, f"Mazacraft_BP_V{v}"), (RP, f"Mazacraft_RP_V{v}")):
            for f in sorted(pack.rglob("*")):
                if f.is_file():
                    z.write(f, f"{name}/{f.relative_to(pack).as_posix()}")
    print(f"Built {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
