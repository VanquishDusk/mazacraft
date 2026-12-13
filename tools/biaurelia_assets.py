"""Generated assets for Biaurelia, the Rainbow Dimension boss, and its fight.

Writes the geometry, animations and textures for:
  * Biaurelia (giant rainbow jellyfish) and its Jellylings (same model, small)
  * Prism Bolts (the boss's projectiles)
  * boss particles, the Prismatic Pearl / Prismatic Jelly items and the
    Prismatic Core block.
Called from build.py.
"""
import colorsys
import json
import math

# --------------------------------------------------------------- geometry
BELL_TIERS = [  # (half width, y bottom, height)
    (24, 44, 6),
    (20, 50, 6),
    (15, 56, 5),
    (9, 61, 3),
]
TENTACLES = 8
TENTACLE_RADIUS = 19
ARMS = 4


def _face(u, v, w, h):
    return {"uv": [u, v], "uv_size": [w, h]}


def biaurelia_geometry():
    bones = [
        {"name": "root", "pivot": [0, 0, 0]},
        {"name": "body", "parent": "root", "pivot": [0, 44, 0]},
        {"name": "bell", "parent": "body", "pivot": [0, 44, 0], "cubes": []},
    ]
    bell = bones[2]
    for i, (hw, y, h) in enumerate(BELL_TIERS):
        band = 3 - i  # tier 0 (rim) uses the bottom band of the side gradient
        side = _face(0, band * 8, 64, 8)
        s = round(64 * hw / 24)
        top = _face(64 + (64 - s) // 2, (64 - s) // 2, s, s)
        bell["cubes"].append({
            "origin": [-hw, y, -hw], "size": [hw * 2, h, hw * 2],
            "uv": {"north": side, "south": side, "east": side, "west": side, "up": top, "down": top},
        })
    # Frilly skirt hanging from the rim.
    frill = _face(32, 32, 32, 8)
    bell["cubes"] += [
        {"origin": [-24, 38, -24.2], "size": [48, 6, 0], "uv": {"north": frill, "south": frill}},
        {"origin": [-24, 38, 24.2], "size": [48, 6, 0], "uv": {"north": frill, "south": frill}},
        {"origin": [-24.2, 38, -24], "size": [0, 6, 48], "uv": {"east": frill, "west": frill}},
        {"origin": [24.2, 38, -24], "size": [0, 6, 48], "uv": {"east": frill, "west": frill}},
    ]
    core = _face(0, 32, 32, 32)
    bones.append({
        "name": "core", "parent": "body", "pivot": [0, 48, 0],
        "locators": {"core": [0, 48, 0]},
        "cubes": [{"origin": [-8, 41, -8], "size": [16, 12, 16],
                   "uv": {k: core for k in ("north", "south", "east", "west", "up", "down")}}],
    })
    shield = _face(64, 64, 64, 64)
    bones.append({
        "name": "shield", "parent": "body", "pivot": [0, 40, 0],
        "cubes": [{"origin": [-34, 0, -34], "size": [68, 72, 68],
                   "uv": {k: shield for k in ("north", "south", "east", "west", "up", "down")}}],
    })
    # Tentacles: three segments each, hanging from under the rim.
    for k in range(TENTACLES):
        a = 2 * math.pi * k / TENTACLES
        x = round(math.cos(a) * TENTACLE_RADIUS)
        z = round(math.sin(a) * TENTACLE_RADIUS)
        parent = "body"
        for seg, (top, length, width) in enumerate(((44, 14, 2), (30, 14, 2), (16, 14, 1))):
            side = _face(4 * seg, 64, 4, 21)
            cube = {"origin": [x - width / 2, top - length, z - width / 2], "size": [width, length, width],
                    "uv": {"north": side, "south": side, "east": side, "west": side,
                           "up": _face(0, 64, 2, 2), "down": _face(0, 64, 2, 2)}}
            bone = {"name": f"tentacle{k}_{seg}", "parent": parent, "pivot": [x, top, z], "cubes": [cube]}
            if seg == 2:
                bone["locators"] = {f"tip{k}": [x, top - length, z]}
            bones.append(bone)
            parent = bone["name"]
    # Oral arms: frilly ribbons in the middle.
    for k in range(ARMS):
        a = 2 * math.pi * k / ARMS + math.pi / 4
        x = round(math.cos(a) * 5)
        z = round(math.sin(a) * 5)
        along_x = k % 2 == 0
        parent = "body"
        for seg, top in enumerate((42, 22)):
            f = _face(16, 64 + 32 * seg, 24, 32)
            size = [8, 20, 0] if along_x else [0, 20, 8]
            origin = [x - 4, top - 20, z] if along_x else [x, top - 20, z - 4]
            faces = {"north": f, "south": f} if along_x else {"east": f, "west": f}
            bone = {"name": f"arm{k}_{seg}", "parent": parent, "pivot": [x, top, z],
                    "cubes": [{"origin": origin, "size": size, "uv": faces}]}
            bones.append(bone)
            parent = bone["name"]
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mazacraft.biaurelia", "texture_width": 128, "texture_height": 128,
                        "visible_bounds_width": 12, "visible_bounds_height": 12, "visible_bounds_offset": [0, 4, 0]},
        "bones": bones}]}


def prism_bolt_geometry():
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mazacraft.prism_bolt", "texture_width": 32, "texture_height": 16,
                        "visible_bounds_width": 1.5, "visible_bounds_height": 1.5, "visible_bounds_offset": [0, 0.25, 0]},
        "bones": [{"name": "bolt", "pivot": [0, 4, 0],
                   "cubes": [{"origin": [-3, 1, -3], "size": [6, 6, 6], "uv": [0, 0]}]}]}]}


# -------------------------------------------------------------- animations
def biaurelia_animations():
    pulse_bones = {
        "bell": {"scale": ["1 + 0.08 * math.sin(v.pt)", "1 - 0.11 * math.sin(v.pt)", "1 + 0.08 * math.sin(v.pt)"]},
        "body": {"position": [0, "1.6 * math.sin(v.pt - 70)", 0]},
        "core": {"scale": "1 + 0.12 * math.sin(v.pt * 2) + 0.25 * v.charge"},
    }
    for k in range(TENTACLES):
        a = 360 * k / TENTACLES
        # Flare outward (away from the centre) as the bell contracts.
        ax, az = math.sin(math.radians(a)), -math.cos(math.radians(a))
        for seg in range(3):
            amp = (6, 10, 14)[seg]
            wave = f"math.sin(v.pt - {40 * seg + 25 * k})"
            flare = f"(({amp} * {wave}) + 6 * (v.flare - 1)) * v.flare"
            sway = f"{round(amp * 0.6, 3)} * math.cos(v.pt * 0.5 + {k * 45 + seg * 30})"
            pulse_bones[f"tentacle{k}_{seg}"] = {"rotation": [
                f"{ax:.3f} * {flare} + {az:.3f} * {sway}", 0, f"{az:.3f} * {flare} - {ax:.3f} * {sway}"]}
    for k in range(ARMS):
        for seg in range(2):
            pulse_bones[f"arm{k}_{seg}"] = {"rotation": [
                f"{5 + 4 * seg} * math.sin(v.pt * 0.7 + {k * 90 + seg * 50})", 0,
                f"{4 + 4 * seg} * math.cos(v.pt * 0.6 + {k * 90 + seg * 50})"]}

    drips = {}
    for i, t in enumerate(("0.0", "0.25", "0.5", "0.75")):
        drips[t] = [{"effect": "drip", "locator": f"tip{(i * 2 + j * 5) % TENTACLES}"} for j in range(2)]

    death_bones = {
        "root": {
            "rotation": [0, "math.pow(q.anim_time, 2.2) * 55", 0],
            "scale": {"0.0": [1, 1, 1], "4.5": [1.08, 1.08, 1.08], "5.6": [1.35, 1.35, 1.35], "5.85": [1.6, 1.6, 1.6],
                      "6.0": [0.01, 0.01, 0.01]},
        },
        "bell": {"scale": {
            "0.0": [1, 1, 1],
            "3.5": ["1 + 0.15 * math.sin(q.anim_time * 1400)", "1 - 0.15 * math.sin(q.anim_time * 1400)",
                    "1 + 0.15 * math.sin(q.anim_time * 1400)"],
            "5.0": [1.5, 1.2, 1.5], "5.7": [1.9, 1.5, 1.9]}},
        "core": {"scale": {"0.0": [1, 1, 1], "4.0": [1.6, 1.6, 1.6], "5.5": [2.6, 2.6, 2.6], "5.9": [3.2, 3.2, 3.2]}},
        "body": {"position": {"0.0": [0, 0, 0],
                              "4.0": ["math.sin(q.anim_time * 2000) * 0.8", "math.cos(q.anim_time * 1700) * 0.8", 0],
                              "5.5": [0, 4, 0]}},
    }
    for k in range(TENTACLES):
        a = 360 * k / TENTACLES
        ax, az = math.sin(math.radians(a)), -math.cos(math.radians(a))
        for seg in range(3):
            flail = f"math.sin(q.anim_time * {700 + 90 * seg} + {k * 70}) * {25 + 10 * seg} * math.min(q.anim_time, 2) / 2"
            curl = 60 + 35 * seg  # tentacles curl up and outward as the bell swells
            death_bones[f"tentacle{k}_{seg}"] = {"rotation": {
                "0.0": [0, 0, 0],
                "4.2": [flail, 0, f"{az:.3f} * {flail}"],
                "5.4": [f"{ax:.3f} * {curl}", 0, f"{az:.3f} * {curl}"],
            }}
    return {"format_version": "1.8.0", "animations": {
        "animation.mazacraft.biaurelia.pulse": {"loop": True, "animation_length": 1.0, "bones": pulse_bones,
                                                "particle_effects": drips},
        "animation.mazacraft.biaurelia.death": {"loop": "hold_on_last_frame", "animation_length": 6.0,
                                                "bones": death_bones,
                                                "particle_effects": {f"{t / 4:.2f}": {"effect": "burst", "locator": "core"}
                                                                     for t in range(0, 24)}},
        "animation.mazacraft.prism_bolt.spin": {"loop": True, "bones": {
            "bolt": {"rotation": ["q.life_time * 540", "q.life_time * 720", 0]}},
            "particle_effects": {"0.0": {"effect": "trail"}}},
    }}


def biaurelia_animation_controllers():
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.mazacraft.biaurelia": {
            "initial_state": "alive",
            "states": {
                "alive": {"animations": ["pulse"],
                          "transitions": [{"dying": "q.property('mazacraft:mode') == 'dying'"}]},
                "dying": {"animations": ["pulse", "death"]},
            }}}}


# ---------------------------------------------------------------- textures
def _rgb(h, s, v, a=255):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0, min(1, s)), max(0, min(1, v)))
    return (int(r * 255), int(g * 255), int(b * 255), int(max(0, min(255, a))))


def _hash(i, j, salt):
    return ((i * 73856093) ^ (j * 19349663) ^ (salt * 83492791)) % 1000 / 1000


def biaurelia_frame(shift):
    """One 128x128 frame; `shift` (0..1) rotates every hue for the colour cycle."""
    W = H = 128
    px = [[(0, 0, 0, 0)] * W for _ in range(H)]

    def put(x, y, c):
        px[y][x] = c

    # A: bell sides, 64x32 - rainbow from the crown (red) down to the rim (violet).
    for y in range(32):
        for x in range(64):
            rib = x % 8 == 0
            spark = _hash(x, y, 1) > 0.97
            hue = shift + 0.82 * y / 32
            put(x, y, _rgb(hue, 0.15 if spark else (0.45 if rib else 0.7), 1.0, 235 if spark else (200 if rib else 165)))
    # B: bell top/underside, 64x64 radial rings with radial canals.
    for y in range(64):
        for x in range(64):
            dx, dy = x - 31.5, y - 31.5
            r = math.hypot(dx, dy) / 32
            ang = math.atan2(dy, dx)
            canal = abs(math.sin(ang * 4)) < 0.08
            spark = _hash(x, y, 2) > 0.975
            hue = shift + 0.82 * min(r, 1)
            put(64 + x, y, _rgb(hue, 0.15 if spark else (0.4 if canal else 0.65), 1.0,
                               235 if spark else (205 if canal else 160)))
    # C: glowing core, 32x32 (opaque).
    for y in range(32):
        for x in range(32):
            n = 0.5 + 0.5 * math.sin(x * 0.7 + math.sin(y * 0.5) * 2)
            hue = shift + 0.85 + 0.25 * n
            put(x, 32 + y, _rgb(hue, 0.25 + 0.35 * _hash(x // 2, y // 2, 3), 1.0, 255))
    # H: rim frill, 32x8 with a wavy lower edge.
    for x in range(32):
        depth = 5 + 3 * math.sin(x * 0.9)
        for y in range(8):
            if y <= depth:
                put(32 + x, 32 + y, _rgb(shift + 0.7 + 0.15 * x / 32, 0.55, 1.0, 175))
    # D: tentacles, three 4x21 strips along the length.
    for seg in range(3):
        for y in range(21):
            for x in range(4):
                t = (seg * 21 + y) / 63
                band = (y // 3) % 2
                put(4 * seg + x, 64 + y, _rgb(shift + t * 0.85, 0.6 - 0.15 * band, 1.0, 215))
    # E: oral arms, 24x64 frilly ribbons.
    for y in range(64):
        half = 6 + 4 * math.sin(y * 0.45) + 1.5 * math.sin(y * 1.3)
        for x in range(24):
            if abs(x - 11.5) <= half:
                edge = abs(x - 11.5) > half - 1.5
                put(16 + x, 64 + y, _rgb(shift + 0.75 + 0.2 * y / 64, 0.35 if edge else 0.5, 1.0, 230 if edge else 185))
    # F: shield bubble, 64x64 faint grid with sparkles.
    for y in range(64):
        for x in range(64):
            grid = x % 8 == 0 or y % 8 == 0
            spark = _hash(x, y, 4) > 0.985
            a = 210 if spark else (120 if grid else 55)
            put(64 + x, 64 + y, _rgb(0.52 + 0.1 * math.sin((x + y) * 0.1) + shift * 0.2, 0.15 if spark else 0.35, 1.0, a))
    return W, H, px


def prism_bolt_texture():
    W, H = 32, 16
    px = [[(0, 0, 0, 0)] * W for _ in range(H)]
    for y in range(12):
        for x in range(24):
            hue = ((x + y) % 12) / 12
            edge = x % 6 in (0, 5) or y % 6 in (0, 5)
            px[y][x] = _rgb(hue, 0.25 if edge else 0.75, 1.0)
    return W, H, px


def sparkle_texture():
    W = H = 8
    px = [[(0, 0, 0, 0)] * W for _ in range(H)]
    for y in range(8):
        for x in range(8):
            dx, dy = abs(x - 3.5), abs(y - 3.5)
            d = math.hypot(dx, dy)
            star = min(dx, dy) < 0.6 and d < 3.6
            a = 255 if d < 1.2 else (200 if star else max(0, int(160 - d * 55)))
            px[y][x] = (255, 255, 255, a)
    return W, H, px


def pearl_texture():
    W = H = 16
    px = [[(0, 0, 0, 0)] * W for _ in range(H)]
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            r = math.hypot(dx, dy)
            if r > 6.6:
                continue
            if r > 5.6:
                px[y][x] = (40, 18, 70, 255)
                continue
            hue = (math.atan2(dy, dx) / (2 * math.pi) + r * 0.06) % 1
            hl = math.hypot(x - 5, y - 5) < 1.6
            px[y][x] = (255, 255, 255, 255) if hl else _rgb(hue, 0.55, 1.0 - r * 0.04)
    return W, H, px


def jelly_texture():
    W = H = 16
    px = [[(0, 0, 0, 0)] * W for _ in range(H)]
    for y in range(3, 14):
        for x in range(2, 14):
            inset = 1 if y in (3, 13) else 0
            if x < 2 + inset or x > 13 - inset:
                continue
            edge = y in (3, 13) or x in (2, 13) or (inset and x in (3, 12))
            hue = (y - 3) / 11 * 0.82
            hl = (x in (4, 5) and y in (5, 6))
            px[y][x] = (255, 255, 255, 240) if hl else _rgb(hue, 0.45 if edge else 0.6, 1.0, 245 if edge else 205)
    return W, H, px


def prismatic_core_texture(frames=16):
    rows = []
    for f in range(frames):
        t = f / frames
        for y in range(16):
            row = []
            for x in range(16):
                v = (math.sin(x * 0.55 + t * 2 * math.pi) + math.sin(y * 0.45 - t * 2 * math.pi)
                     + math.sin((x + y) * 0.3 + t * 4 * math.pi)) / 3
                hue = (v * 0.6 + t + (x + y) / 64) % 1
                frame = x in (0, 15) or y in (0, 15)
                row.append(_rgb(hue, 0.35 if frame else 0.7, 0.85 if frame else 1.0))
            rows.append(row)
    return 16, 16 * frames, rows


# --------------------------------------------------------------- particles
_RAINBOW = ["math.clamp(0.5 + 0.75 * math.cos(v.hue), 0, 1)",
            "math.clamp(0.5 + 0.75 * math.cos(v.hue - 120), 0, 1)",
            "math.clamp(0.5 + 0.75 * math.cos(v.hue + 120), 0, 1)"]


def _particle(identifier, components, curves=None):
    tint_vars = {"minecraft:particle_initialization": {
        "per_particle_expression": "v.hue = variable.particle_random_1 * 360;"}}
    comps = dict(tint_vars)
    comps.update(components)
    comps["minecraft:particle_appearance_tinting"] = {
        "color": _RAINBOW + ["1 - math.pow(v.particle_age / v.particle_lifetime, 2)"]}
    effect = {"description": {"identifier": identifier, "basic_render_parameters": {
        "material": "particles_add", "texture": "textures/particle/mazacraft_sparkle"}},
        "components": comps}
    if curves:
        effect["curves"] = curves
    return {"format_version": "1.10.0", "particle_effect": effect}


def _billboard(size):
    return {"size": [size, size], "facing_camera_mode": "rotate_xyz",
            "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}}


def particles():
    out = {}
    # Burst of sparks flying outward. variable.count / variable.speed / variable.size from scripts;
    # the boss's death animation uses the defaults.
    out["prism_spark"] = _particle("mazacraft:prism_spark", {
        "minecraft:emitter_rate_instant": {"num_particles": "variable.count > 0 ? variable.count : 24"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_sphere": {"radius": "variable.size > 0 ? variable.size : 1.0", "direction": "outwards"},
        "minecraft:particle_initial_speed": "(variable.speed > 0 ? variable.speed : 4) * (0.5 + variable.particle_random_2)",
        "minecraft:particle_lifetime_expression": {"max_lifetime": "0.7 + variable.particle_random_3 * 0.9"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -2.0, 0], "linear_drag_coefficient": 1.6},
        "minecraft:particle_appearance_billboard": _billboard("0.14 + variable.particle_random_4 * 0.16"),
    })
    # Flat ring on the ground: variable.radius (shockwaves, warnings, summoning).
    out["prism_ring"] = _particle("mazacraft:prism_ring", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.max(10, variable.radius * 9)"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_disc": {"radius": "math.max(0.3, variable.radius)", "surface_only": True,
                                         "plane_normal": [0, 1, 0], "direction": [0, 1, 0]},
        "minecraft:particle_initial_speed": "variable.particle_random_2 * 0.6",
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.35},
        "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 2},
        "minecraft:particle_appearance_billboard": _billboard(0.22),
    })
    # Vertical column of light: variable.height.
    out["prism_beam"] = _particle("mazacraft:prism_beam", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.max(20, variable.height * 8)"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_box": {"offset": [0, "variable.height * 0.5", 0],
                                        "half_dimensions": [0.35, "math.max(0.5, variable.height * 0.5)", 0.35],
                                        "direction": [0, 1, 0]},
        "minecraft:particle_initial_speed": "2 + variable.particle_random_2 * 4",
        "minecraft:particle_lifetime_expression": {"max_lifetime": "0.4 + variable.particle_random_3 * 0.3"},
        "minecraft:particle_appearance_billboard": _billboard("0.22 + variable.particle_random_4 * 0.15"),
    })
    # A single glowing droplet falling from tentacle tips.
    out["prism_drip"] = _particle("mazacraft:prism_drip", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"direction": [0, -1, 0]},
        "minecraft:particle_initial_speed": 0.3,
        "minecraft:particle_lifetime_expression": {"max_lifetime": 1.6},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -1.2, 0], "linear_drag_coefficient": 0.8},
        "minecraft:particle_appearance_billboard": _billboard("0.08 + variable.particle_random_4 * 0.08"),
    })
    # Trail left behind Prism Bolts.
    out["prism_trail"] = _particle("mazacraft:prism_trail", {
        "minecraft:emitter_rate_steady": {"spawn_rate": 40, "max_particles": 60},
        "minecraft:emitter_lifetime_looping": {"active_time": 1},
        "minecraft:emitter_shape_sphere": {"radius": 0.15, "direction": "outwards"},
        "minecraft:particle_initial_speed": 0.2,
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.6},
        "minecraft:particle_appearance_billboard": _billboard("0.15 * (1 - v.particle_age / v.particle_lifetime) + 0.03"),
    })
    return out


def write_all(rp, png):
    """rp: resource pack Path; png(width, height, rows) -> bytes."""
    def dump(rel, obj):
        p = rp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2) + "\n")

    def image(rel, wh_px):
        p = rp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(png(*wh_px))

    dump("models/entity/biaurelia.geo.json", biaurelia_geometry())
    dump("models/entity/prism_bolt.geo.json", prism_bolt_geometry())
    dump("animations/biaurelia.animation.json", biaurelia_animations())
    dump("animation_controllers/biaurelia.animation_controllers.json", biaurelia_animation_controllers())
    for name, effect in particles().items():
        dump(f"particles/{name}.json", effect)
    for f in range(8):
        image(f"textures/entity/mazacraft/biaurelia_{f}.png", biaurelia_frame(f / 8))
    image("textures/entity/mazacraft/prism_bolt.png", prism_bolt_texture())
    image("textures/particle/mazacraft_sparkle.png", sparkle_texture())
    image("textures/items/prismatic_pearl.png", pearl_texture())
    image("textures/items/prismatic_jelly.png", jelly_texture())
    image("textures/blocks/prismatic_core.png", prismatic_core_texture())
