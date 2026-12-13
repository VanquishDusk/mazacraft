"""Shared helpers for generated mob models: a texture atlas that packs and
paints every cube face, a bone builder, keyframe helpers and item icons.

A model is built from cubes tagged with a material name. Each face gets its
own spot on the texture, painted by that material's painter:
    painter(face, w, h, rng) -> rows of (r, g, b) or (r, g, b, a)
"""
import math
import random

FACE_SIZE = {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def noise(base, var):
    def paint(face, w, h, rng):
        return [[shade(base, 1 - var / 2 + var * rng.random()) for _ in range(w)] for _ in range(h)]
    return paint


class Atlas:
    """Collects every face, then packs them onto the texture (tallest first) and paints them."""

    def __init__(self, w, h, painters, seed=7):
        self.w, self.h = w, h
        self.painters = painters
        self.px = [[(0, 0, 0, 0)] * w for _ in range(h)]
        self.rng = random.Random(seed)
        self.todo = []
        self.rects = []  # (material, face, x, y, w, h) after packing

    def face(self, mat, face, w, h):
        f = {"uv": [0, 0], "uv_size": [w, h]}
        self.todo.append((mat, face, max(1, math.ceil(w - 1e-6)), max(1, math.ceil(h - 1e-6)), f))
        return f

    def pack(self):
        x = y = row = 0
        for mat, face, pw, ph, f in sorted(self.todo, key=lambda t: (-t[3], -t[2], t[0], t[1])):
            if x + pw > self.w:
                x, y, row = 0, y + row, 0
            if y + ph > self.h:
                raise ValueError("texture full")
            f["uv"] = [x, y]
            rows = self.painters[mat](face, pw, ph, self.rng)
            for j in range(ph):
                for i in range(pw):
                    c = rows[j][i]
                    self.px[y + j][x + i] = tuple(c[:3]) + ((c[3],) if len(c) > 3 else (255,))
            self.rects.append((mat, face, x, y, pw, ph))
            x += pw
            row = max(row, ph)
        self.used = y + row


class Model:
    """Bones with cubes; cube = (origin, size, material[, skip_faces[, inflate]])."""

    def __init__(self, atlas):
        self.atlas = atlas
        self.bones = []

    def bone(self, name, parent, pivot, cubes=(), rotation=None):
        b = {"name": name, "pivot": [round(v, 3) for v in pivot]}
        if parent:
            b["parent"] = parent
        if rotation:
            b["rotation"] = rotation
        out = []
        for origin, size, mat, *rest in cubes:
            skip = rest[0] if rest else ()
            uv = {}
            for f, (a, c) in FACE_SIZE.items():
                if f in skip:
                    continue
                uv[f] = self.atlas.face(mat, f, max(size[a], 0.5), max(size[c], 0.5))
            cube = {"origin": [round(v, 3) for v in origin], "size": [round(v, 3) for v in size], "uv": uv}
            if len(rest) > 1 and rest[1]:
                cube["inflate"] = rest[1]
            out.append(cube)
        if out:
            b["cubes"] = out
        self.bones.append(b)
        return b

    def geometry(self, identifier, visible=(2, 2, 0.5)):
        return {
            "format_version": "1.16.0",
            "minecraft:geometry": [{
                "description": {"identifier": identifier, "texture_width": self.atlas.w,
                                "texture_height": self.atlas.h, "visible_bounds_width": visible[0],
                                "visible_bounds_height": visible[1], "visible_bounds_offset": [0, visible[2], 0]},
                "bones": self.bones,
            }],
        }


def frames(*keys):
    """keys: (time, {bone: rotation}, {bone: position}?) -> animation "bones" with keyframes."""
    out = {}
    for t, rots, *pos in keys:
        for b, r in rots.items():
            out.setdefault(b, {}).setdefault("rotation", {})[f"{t:.2f}"] = r
        for b, p in (pos[0] if pos else {}).items():
            out.setdefault(b, {}).setdefault("position", {})[f"{t:.2f}"] = p
    return out


def icon(rows, pal):
    """A 16 x 16 item icon from 16 strings; '.' is transparent."""
    return 16, 16, [[pal[c] + (255,) if c != "." else (0, 0, 0, 0) for c in r] for r in rows]
