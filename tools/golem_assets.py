"""Generated resource-pack assets for the Hay Golem and the Dirt Golem.

Both golems are textured with the game's own block textures (hay bale, pumpkin,
dirt, grass, rooted dirt, hanging roots, saplings...), so they look exactly like
the blocks they are built from and follow any texture pack. Every texture is a
16x16 block texture, so each model is split into bones by texture and drawn in
several render passes (one per texture, see golems.render_controllers.json).

Called from build.py.
"""
import json

FACES = ("north", "south", "east", "west", "up", "down")
SIDES = ("north", "south", "east", "west")


def _uv(size, face, full=False, v_off=None, u_off=None):
    """A 1:1 pixel crop of a 16x16 texture for one face (whole texture if full)."""
    w, h, d = size
    fw, fh = {"north": (w, h), "south": (w, h), "east": (d, h), "west": (d, h),
              "up": (w, d), "down": (w, d)}[face]
    if full:
        return {"uv": [0, 0], "uv_size": [16, 16]}
    fw, fh = min(16, max(fw, 0.01)), min(16, max(fh, 0.01))
    u = (16 - fw) / 2 if u_off is None else u_off
    v = (16 - fh) / 2 if v_off is None else v_off
    return {"uv": [round(u, 3), round(v, 3)], "uv_size": [round(fw, 3), round(fh, 3)]}


def cube(origin, size, faces, full=False, v_off=None, u_off=None, flip_v=False, inflate=None):
    uv = {}
    for f in faces:
        uv[f] = _uv(size, f, full, v_off, u_off)
        if flip_v:
            u, v = uv[f]["uv"]
            uw, uh = uv[f]["uv_size"]
            uv[f] = {"uv": [u, v + uh], "uv_size": [uw, -uh]}
    c = {"origin": origin, "size": size, "uv": uv}
    if inflate:
        c["inflate"] = inflate
    return c


def bone(name, pivot, cubes=(), parent=None, rotation=None):
    b = {"name": name, "pivot": pivot}
    if parent:
        b["parent"] = parent
    if rotation:
        b["rotation"] = rotation
    if cubes:
        b["cubes"] = list(cubes)
    return b


def geometry(identifier, bones, visible=(3, 3, 1.5)):
    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": identifier,
                "texture_width": 16,
                "texture_height": 16,
                "visible_bounds_width": visible[0],
                "visible_bounds_height": visible[1],
                "visible_bounds_offset": [0, visible[2], 0],
            },
            "bones": bones,
        }],
    }


# ------------------------------------------------------------- Hay Golem
# A scarecrow-like farmhand: a hay-bale barrel body on two short straw legs,
# long straw arms ending in wheat tufts, a carved pumpkin head and a wide
# straw hat. Front is -Z.
#
# Bones are grouped by texture:
#   hay side : body, leg_*, arm_*, hat_crown
#   hay top  : body_ends, hat_brim, hat_top
#   pumpkin  : head (sides/back/bottom), head_top (top), face (front)
#   wheat    : hand_* (crossed planes, alpha)
def hay_golem_geometry():
    bones = [
        bone("root", [0, 0, 0]),
        bone("body", [0, 6, 0], [cube([-7, 6, -5], [14, 12, 10], SIDES, v_off=2)], parent="root"),
        bone("body_ends", [0, 6, 0], [cube([-7, 6, -5], [14, 12, 10], ("up", "down"))], parent="body"),
        bone("leg_left", [3.5, 6, 0], [cube([1.5, 0, -2], [4, 6, 4], FACES)], parent="root"),
        bone("leg_right", [-3.5, 6, 0], [cube([-5.5, 0, -2], [4, 6, 4], FACES)], parent="root"),
        bone("arm_left", [8, 17, 0], [cube([7, 6, -1.5], [3, 11, 3], FACES)], parent="body"),
        bone("arm_right", [-8, 17, 0], [cube([-10, 6, -1.5], [3, 11, 3], FACES)], parent="body"),
        # Wheat tufts poking out of the sleeves.
        bone("hand_left", [8.5, 6, 0], [
            cube([6, 1, 0], [5, 6, 0], ("north", "south"), full=True, flip_v=True),
            cube([8.5, 1, -2.5], [0, 6, 5], ("east", "west"), full=True, flip_v=True),
        ], parent="arm_left"),
        bone("hand_right", [-8.5, 6, 0], [
            cube([-11, 1, 0], [5, 6, 0], ("north", "south"), full=True, flip_v=True),
            cube([-8.5, 1, -2.5], [0, 6, 5], ("east", "west"), full=True, flip_v=True),
        ], parent="arm_right"),
        bone("head", [0, 18, 0], [cube([-6, 18, -6], [12, 12, 12], ("south", "east", "west", "down"), full=True)],
             parent="body"),
        bone("head_top", [0, 18, 0], [cube([-6, 18, -6], [12, 12, 12], ("up",), full=True)], parent="head"),
        bone("face", [0, 18, 0], [cube([-6, 18, -6], [12, 12, 12], ("north",), full=True)], parent="head"),
        bone("hat_brim", [0, 30, 0], [cube([-8.5, 30, -8.5], [17, 1, 17], FACES, full=True)], parent="head",
             rotation=[-4, 0, 3]),
        bone("hat_crown", [0, 30, 0], [cube([-4.5, 31, -4.5], [9, 4, 9], SIDES)], parent="hat_brim"),
        bone("hat_top", [0, 30, 0], [cube([-4.5, 31, -4.5], [9, 4, 9], ("up",))], parent="hat_brim"),
    ]
    return geometry("geometry.mazacraft.hay_golem", bones, (3, 3.5, 1.5))


# ------------------------------------------------------------ Dirt Golem
# A stout, four-legged mound of earth: a dirt body with a grass rim and a
# grassy hump on its back, stubby rooted-dirt legs, a blunt snout with
# coal-black eyes and a beard of hanging roots, and the sapling it was built
# with growing out of its back (plus a little red mushroom). Front is -Z.
#
#   dirt        : body_under, head_under
#   grass side  : body, head
#   grass top   : body_top, hump, head_top
#   rooted dirt : leg_*
#   roots       : beard (alpha)
#   coal        : eyes
#   sapling     : sprout (alpha, texture picked by the sapling used)
#   mushroom    : mushroom (alpha)
def dirt_golem_geometry():
    body = ([-8, 5, -8], [16, 8, 16])
    head = ([-5, 4, -13], [10, 8, 6])
    legs = {
        "leg_front_left": ([3, 0, -7], [5, 5.5, -5]),
        "leg_front_right": ([-7, 0, -7], [-5, 5.5, -5]),
        "leg_back_left": ([3, 0, 3], [5, 5.5, 5]),
        "leg_back_right": ([-7, 0, 3], [-5, 5.5, 5]),
    }
    bones = [
        bone("root", [0, 0, 0]),
        bone("body", [0, 5, 0], [cube(*body, SIDES, v_off=0)], parent="root"),
        bone("body_top", [0, 5, 0], [cube(*body, ("up",), full=True)], parent="body"),
        bone("body_under", [0, 5, 0], [cube(*body, ("down",), full=True)], parent="body"),
        bone("hump", [0, 13, 0], [cube([-6, 13, -5], [12, 3, 12], FACES, v_off=0)], parent="body"),
        bone("head", [0, 8, -8], [cube(*head, ("north", "east", "west"), v_off=0)], parent="body"),
        bone("head_top", [0, 8, -8], [cube(*head, ("up",))], parent="head"),
        bone("head_under", [0, 8, -8], [cube(*head, ("down",))], parent="head"),
        bone("eyes", [0, 8, -8], [
            cube([1.5, 8, -13.6], [2, 2, 1], FACES),
            cube([-3.5, 8, -13.6], [2, 2, 1], FACES),
        ], parent="head"),
        bone("beard", [0, 4, -12], [
            cube([-4, 1, -12.4], [8, 3, 0], ("north", "south"), v_off=0, u_off=4),
            cube([-3, 1.5, -10], [6, 2.5, 0], ("north", "south"), v_off=0, u_off=5),
        ], parent="head"),
        bone("sprout", [0, 16, 1], [
            cube([-6, 16, 1], [12, 12, 0], ("north", "south"), full=True),
            cube([0, 16, -5], [0, 12, 12], ("east", "west"), full=True),
        ], parent="hump"),
        bone("mushroom", [4, 16, -3], [
            cube([1.5, 16, -3], [5, 5, 0], ("north", "south"), full=True),
            cube([4, 16, -5.5], [0, 5, 5], ("east", "west"), full=True),
        ], parent="hump"),
    ]
    for name, (origin, pivot) in legs.items():
        bones.append(bone(name, pivot, [cube(origin, [4, 5.5, 4], FACES)], parent="root"))
    return geometry("geometry.mazacraft.dirt_golem", bones, (3, 2.5, 1))


# ------------------------------------------------------------- animations
def golem_animations():
    sway = "math.sin(q.life_time * 90)"
    hay = {
        "loop": True,
        "bones": {
            "root": {"position": [0, "v.walk * math.abs(math.sin(v.wt)) * 0.6", 0]},
            "body": {"rotation": ["v.work * 14 + v.walk * 3", f"v.walk * 4 * math.sin(v.wt)", f"(1 - v.walk) * 1.5 * {sway}"]},
            "leg_left": {"rotation": ["math.sin(v.wt) * 32 * v.walk", 0, 0]},
            "leg_right": {"rotation": ["-math.sin(v.wt) * 32 * v.walk", 0, 0]},
            "arm_left": {"rotation": [
                "-math.sin(v.wt) * 22 * v.walk + v.work * (-55 - 30 * math.sin(q.life_time * 600)) + v.wave * (-150 + 18 * math.sin(q.life_time * 900))",
                0, f"-5 - 3 * {sway} - v.wave * 10"]},
            "arm_right": {"rotation": [
                "math.sin(v.wt) * 22 * v.walk + v.work * (-55 - 30 * math.sin(q.life_time * 600 + 40))",
                0, f"5 + 3 * {sway}"]},
            "hand_left": {"rotation": [0, f"8 * {sway}", 0]},
            "hand_right": {"rotation": [0, f"-8 * {sway}", 0]},
            "hat_brim": {"rotation": [f"v.walk * 3 * math.sin(v.wt * 2)", 0, f"v.walk * 3 * math.cos(v.wt)"]},
        },
    }
    dirt = {
        "loop": True,
        "bones": {
            "root": {"position": [
                "v.bur * 0.4 * math.sin(q.life_time * 2000)",
                "v.walk * math.abs(math.sin(v.wt)) * 0.5 - v.bur * 17",
                0]},
            "body": {"rotation": ["v.work * 8", f"v.walk * 3 * math.sin(v.wt)", f"v.walk * 3 * math.sin(v.wt) + (1 - v.walk) * {sway}"],
                     "scale": [1, "1 + 0.025 * math.sin(q.life_time * 120)", 1]},
            "head": {"rotation": ["v.work * (18 + 14 * math.sin(q.life_time * 720))", 0, 0]},
            "leg_front_left": {"rotation": ["math.sin(v.wt) * 30 * v.walk - v.work * 35 * math.max(0, math.sin(q.life_time * 720))", 0, 0]},
            "leg_front_right": {"rotation": ["-math.sin(v.wt) * 30 * v.walk - v.work * 35 * math.max(0, -math.sin(q.life_time * 720))", 0, 0]},
            "leg_back_left": {"rotation": ["-math.sin(v.wt) * 30 * v.walk", 0, 0]},
            "leg_back_right": {"rotation": ["math.sin(v.wt) * 30 * v.walk", 0, 0]},
            "beard": {"rotation": [f"4 * {sway} + v.walk * 8 * math.sin(v.wt * 2)", 0, 0]},
            "sprout": {"rotation": [f"v.walk * 5 * math.sin(v.wt)", 0, f"4 * math.sin(q.life_time * 70) + v.bur * 10 * math.sin(q.life_time * 900)"]},
            "mushroom": {"rotation": [0, 0, f"-3 * {sway}"]},
        },
    }
    return {
        "format_version": "1.8.0",
        "animations": {
            "animation.mazacraft.hay_golem.move": hay,
            "animation.mazacraft.dirt_golem.move": dirt,
        },
    }


# ------------------------------------------------------- render controllers
def _pass(texture, bones, material="Material.default", textures=None):
    rc = {
        "geometry": "Geometry.default",
        "materials": [{"*": material}],
        "textures": textures or [f"Texture.{texture}"],
        "part_visibility": [{"*": False}] + [{b: True} for b in bones],
    }
    return rc


def render_controllers():
    rc = {
        # Hay Golem
        "controller.render.mazacraft.hay_golem.hay_side": _pass(
            "hay_side", ["body", "leg_left", "leg_right", "arm_left", "arm_right", "hat_crown"]),
        "controller.render.mazacraft.hay_golem.hay_top": _pass("hay_top", ["body_ends", "hat_brim", "hat_top"]),
        "controller.render.mazacraft.hay_golem.pumpkin": _pass("pumpkin_side", ["head"]),
        "controller.render.mazacraft.hay_golem.pumpkin_top": _pass("pumpkin_top", ["head_top"]),
        "controller.render.mazacraft.hay_golem.face": _pass("face_off", ["face"]),
        "controller.render.mazacraft.hay_golem.face_lit": dict(_pass("face_on", ["face"]), ignore_lighting=True),
        "controller.render.mazacraft.hay_golem.wheat": _pass("wheat", ["hand_left", "hand_right"], "Material.cutout"),
        # Dirt Golem
        "controller.render.mazacraft.dirt_golem.dirt": _pass("dirt", ["body_under", "head_under"]),
        "controller.render.mazacraft.dirt_golem.grass_side": _pass("grass_side", ["body", "head"]),
        "controller.render.mazacraft.dirt_golem.grass_top": _pass("grass_top", ["body_top", "hump", "head_top"]),
        "controller.render.mazacraft.dirt_golem.roots": _pass(
            "rooted_dirt", ["leg_front_left", "leg_front_right", "leg_back_left", "leg_back_right"]),
        "controller.render.mazacraft.dirt_golem.beard": _pass("hanging_roots", ["beard"], "Material.cutout"),
        "controller.render.mazacraft.dirt_golem.eyes": _pass("eyes", ["eyes"]),
        "controller.render.mazacraft.dirt_golem.mushroom": _pass("mushroom", ["mushroom"], "Material.cutout"),
    }
    sprout = _pass(None, ["sprout"], "Material.cutout", ["Array.saplings[q.property('mazacraft:sprout')]"])
    sprout["arrays"] = {"textures": {"Array.saplings": [f"Texture.sapling_{i}" for i in range(len(SAPLINGS))]}}
    rc["controller.render.mazacraft.dirt_golem.sprout"] = sprout
    return {"format_version": "1.8.0", "render_controllers": rc}


# Sapling block ids (as placed) and their vanilla textures, in property order.
SAPLINGS = [
    ("oak_sapling", "sapling_oak"),
    ("spruce_sapling", "sapling_spruce"),
    ("birch_sapling", "sapling_birch"),
    ("jungle_sapling", "sapling_jungle"),
    ("acacia_sapling", "sapling_acacia"),
    ("dark_oak_sapling", "sapling_roofed_oak"),
    ("cherry_sapling", "cherry_sapling"),
    ("pale_oak_sapling", "pale_oak_sapling"),
]


def _client_entity(identifier, textures, geometry, animation, pre, controllers, egg):
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": identifier,
                "materials": {"default": "entity_alphatest", "cutout": "entity_alphatest"},
                "textures": textures,
                "geometry": {"default": geometry},
                "animations": {"move": animation, "look_at_target": "animation.common.look_at_target"},
                "scripts": {"pre_animation": pre, "animate": ["move", "look_at_target"]},
                "render_controllers": controllers,
                "spawn_egg": egg,
            }
        },
    }


WALK_PRE = [
    "v.walk = q.property('mazacraft:action') == 'walk' ? 1 : math.clamp(q.modified_move_speed * 4, 0, 1);",
    "v.wt = (v.wt ?? 0) + q.delta_time * {speed} * (v.walk > 0.05 ? 1 : 0);",
    "v.work = q.property('mazacraft:action') == 'work' ? 1 : 0;",
]


def hay_golem_entity():
    b = "textures/blocks/"
    return _client_entity(
        "mazacraft:hay_golem",
        {"hay_side": b + "hay_block_side", "hay_top": b + "hay_block_top", "pumpkin_side": b + "pumpkin_side",
         "pumpkin_top": b + "pumpkin_top", "face_off": b + "pumpkin_face_off", "face_on": b + "pumpkin_face_on",
         "wheat": "textures/items/wheat"},
        "geometry.mazacraft.hay_golem",
        "animation.mazacraft.hay_golem.move",
        [l.replace("{speed}", "420") for l in WALK_PRE] + [
            "v.wave = q.property('mazacraft:action') == 'wave' ? 1 : 0;"],
        ["controller.render.mazacraft.hay_golem.hay_side", "controller.render.mazacraft.hay_golem.hay_top",
         "controller.render.mazacraft.hay_golem.pumpkin", "controller.render.mazacraft.hay_golem.pumpkin_top",
         {"controller.render.mazacraft.hay_golem.face": "!q.property('mazacraft:lit')"},
         {"controller.render.mazacraft.hay_golem.face_lit": "q.property('mazacraft:lit')"},
         "controller.render.mazacraft.hay_golem.wheat"],
        {"base_color": "#D6B23A", "overlay_color": "#E3861B"},
    )


def dirt_golem_entity():
    b = "textures/blocks/"
    textures = {"dirt": b + "dirt", "grass_side": b + "grass_side_carried", "grass_top": b + "grass_carried",
                "rooted_dirt": b + "dirt_with_roots", "hanging_roots": b + "hanging_roots", "eyes": b + "coal_block",
                "mushroom": b + "mushroom_red"}
    for i, (_, tex) in enumerate(SAPLINGS):
        textures[f"sapling_{i}"] = b + tex
    return _client_entity(
        "mazacraft:dirt_golem",
        textures,
        "geometry.mazacraft.dirt_golem",
        "animation.mazacraft.dirt_golem.move",
        [l.replace("{speed}", "380") for l in WALK_PRE] + [
            "v.bur = math.lerp(v.bur ?? 0, q.property('mazacraft:action') == 'burrow' ? 1 : 0, math.min(1, q.delta_time * 2.5));"],
        ["controller.render.mazacraft.dirt_golem.dirt", "controller.render.mazacraft.dirt_golem.grass_side",
         "controller.render.mazacraft.dirt_golem.grass_top", "controller.render.mazacraft.dirt_golem.roots",
         "controller.render.mazacraft.dirt_golem.beard", "controller.render.mazacraft.dirt_golem.eyes",
         "controller.render.mazacraft.dirt_golem.mushroom", "controller.render.mazacraft.dirt_golem.sprout"],
        {"base_color": "#866043", "overlay_color": "#5DAA3A"},
    )



# ----------------------------------------------------------- Lantern Golem
# A stocky cave companion of cobbled deepslate with a lantern for a head and a
# glowing magma "furnace heart" set into its chest. Front is -Z.
#
#   cobbled deepslate : body, leg_*, arm_*
#   polished deepslate: collar, hands
#   magma             : heart (lit)
#   lantern           : lantern (lit; soul lantern when built with one)
#
# The vanilla lantern texture is 16x48 (three animation frames of 16x16), so
# its UVs are given in a 16x16 space with v divided by 3.
def _luv(u, v, w, h):
    return {"uv": [u, round(v / 3, 4)], "uv_size": [w, round(h / 3, 4)]}


def _lantern_cube(origin, size, side, top):
    return {"origin": origin, "size": size,
            "uv": {"north": side, "south": side, "east": side, "west": side, "up": top, "down": top}}


def lantern_golem_geometry():
    side = _luv(0, 2, 6, 7)
    top = _luv(0, 9, 6, 6)
    cap_side = _luv(1, 0, 4, 2)
    cap_top = _luv(1, 10, 4, 4)
    handle = _luv(11, 1, 3, 4)
    bones = [
        bone("root", [0, 0, 0]),
        bone("leg_left", [3, 7, 0], [cube([1, 0, -2.5], [4, 7, 5], FACES)], parent="root"),
        bone("leg_right", [-3, 7, 0], [cube([-5, 0, -2.5], [4, 7, 5], FACES)], parent="root"),
        bone("body", [0, 7, 0], [cube([-6, 7, -4], [12, 10, 8], FACES)], parent="root"),
        bone("heart", [0, 12, -4], [{"origin": [-3, 9.5, -4.6], "size": [6, 5, 0.6],
                                     "uv": {f: _luv(5, 5, 6, 5) for f in ("north", "east", "west", "up", "down")}}],
             parent="body"),
        bone("collar", [0, 17, 0], [cube([-4.5, 17, -3.5], [9, 1.5, 7], FACES)], parent="body"),
        bone("arm_left", [7.5, 16.5, 0], [cube([6, 5, -2], [3.5, 12, 4], FACES)], parent="body"),
        bone("arm_right", [-7.5, 16.5, 0], [cube([-9.5, 5, -2], [3.5, 12, 4], FACES)], parent="body"),
        bone("hand_left", [7.75, 5, 0], [cube([5.75, 2, -2.25], [4, 3.5, 4.5], FACES)], parent="arm_left"),
        bone("hand_right", [-7.75, 5, 0], [cube([-9.75, 2, -2.25], [4, 3.5, 4.5], FACES)], parent="arm_right"),
        bone("head", [0, 18.5, 0], parent="body"),
        bone("lantern", [0, 18.5, 0], [
            _lantern_cube([-4.5, 18.5, -4.5], [9, 10.5, 9], side, top),
            _lantern_cube([-3, 29, -3], [6, 3, 6], cap_side, cap_top),
            {"origin": [-2.25, 32, 0], "size": [4.5, 4.5, 0], "uv": {"north": handle, "south": handle}},
        ], parent="head"),
    ]
    return geometry("geometry.mazacraft.lantern_golem", bones, (3, 3, 1.2))


# ----------------------------------------------------------- Amethyst Golem
# A geode giant: a crust of smooth basalt, a calcite layer, and a heart of
# amethyst showing through its cracked-open chest, like a geode cut in half.
# Amethyst clusters grow out of its shoulders, back and head. Front is -Z.
#
#   smooth basalt : body, head, leg_*, arm_*
#   calcite       : chest (the cut face), face, fist_*
#   amethyst      : core, eyes (glow when it is on alert)
#   cluster       : crystal1..6 (alpha, lit; shown while it has them)
def _crystal(name, pivot, size, parent, rotation):
    x, y, z = pivot
    return bone(name, pivot, [
        cube([x - size / 2, y, z], [size, size, 0], ("north", "south"), full=True),
        cube([x, y, z - size / 2], [0, size, size], ("east", "west"), full=True),
    ], parent=parent, rotation=rotation)


CRYSTALS = 6


def amethyst_golem_geometry():
    body = ([-8, 10, -5], [16, 13, 10])
    head = ([-4.5, 23, -5.5], [9, 8, 8])
    bones = [
        bone("root", [0, 0, 0]),
        bone("leg_left", [4, 10, 0], [cube([1.5, 0, -3], [5, 10, 6], FACES)], parent="root"),
        bone("leg_right", [-4, 10, 0], [cube([-6.5, 0, -3], [5, 10, 6], FACES)], parent="root"),
        bone("body", [0, 10, 0], [cube(*body, ("south", "east", "west", "up", "down"))], parent="root"),
        bone("chest", [0, 10, 0], [cube(*body, ("north",))], parent="body"),
        bone("core", [0, 16, -5], [cube([-4.5, 12.5, -5.6], [9, 8, 0.6], ("north", "east", "west", "up", "down"))],
             parent="body"),
        bone("head", [0, 23, -1], [cube(*head, ("south", "east", "west", "up", "down"))], parent="body"),
        bone("face", [0, 23, -1], [cube(*head, ("north",))], parent="head"),
        bone("eyes", [0, 23, -1], [
            cube([1, 26.5, -5.9], [2.5, 1.5, 0.5], ("north", "east", "west", "up", "down")),
            cube([-3.5, 26.5, -5.9], [2.5, 1.5, 0.5], ("north", "east", "west", "up", "down")),
        ], parent="head"),
        bone("arm_left", [10, 21, 0], [cube([8, 6, -3], [5, 15, 6], FACES)], parent="body"),
        bone("arm_right", [-10, 21, 0], [cube([-13, 6, -3], [5, 15, 6], FACES)], parent="body"),
        bone("fist_left", [10.5, 6, 0], [cube([7.5, 0.5, -3.5], [6, 5.5, 7], FACES)], parent="arm_left"),
        bone("fist_right", [-10.5, 6, 0], [cube([-13.5, 0.5, -3.5], [6, 5.5, 7], FACES)], parent="arm_right"),
        _crystal("crystal1", [10.5, 21, 0], 8, "arm_left", [0, 0, -28]),
        _crystal("crystal2", [-10.5, 21, 0], 8, "arm_right", [0, 0, 28]),
        _crystal("crystal3", [0, 22.5, 4], 9, "body", [-30, 0, 0]),
        _crystal("crystal4", [5, 17, 5], 7, "body", [-28, 0, -26]),
        _crystal("crystal5", [-5, 17, 5], 7, "body", [-28, 0, 26]),
        _crystal("crystal6", [1.5, 31, -1.5], 6, "head", [0, 0, -14]),
    ]
    return geometry("geometry.mazacraft.amethyst_golem", bones, (3.5, 3.5, 1.5))


def amethyst_shard_geometry():
    """Three crossed planes of the shard texture, so it reads from any side."""
    s = 6
    bones = [bone("shard", [0, 0, 0], [
        cube([-s / 2, -s / 2, 0], [s, s, 0], ("north", "south"), full=True),
        cube([0, -s / 2, -s / 2], [0, s, s], ("east", "west"), full=True),
        cube([-s / 2, 0, -s / 2], [s, 0, s], ("up", "down"), full=True),
    ])]
    return geometry("geometry.mazacraft.amethyst_shard", bones, (1, 1, 0))


def new_golem_animations():
    sway = "math.sin(q.life_time * 90)"
    lantern = {
        "loop": True,
        "bones": {
            "root": {"position": [0, "v.walk * math.abs(math.sin(v.wt)) * 0.5 - v.sit * 5", 0]},
            "body": {"rotation": ["v.place * 28 - v.sit * 4", f"v.walk * 4 * math.sin(v.wt)", f"(1 - v.walk) * 1.2 * {sway}"]},
            "leg_left": {"rotation": ["math.sin(v.wt) * 34 * v.walk * (1 - v.sit) - v.sit * 85", "-v.sit * 12", 0]},
            "leg_right": {"rotation": ["-math.sin(v.wt) * 34 * v.walk * (1 - v.sit) - v.sit * 85", "v.sit * 12", 0]},
            "arm_left": {"rotation": [
                "-math.sin(v.wt) * 26 * v.walk - v.sit * 40", 0, f"-4 - 2 * {sway}"]},
            "arm_right": {"rotation": [
                "math.sin(v.wt) * 26 * v.walk * (1 - v.point) - v.sit * 40 - v.point * (88 + 4 * math.sin(q.life_time * 400)) - v.place * 45",
                "v.point * 6", f"4 + 2 * {sway}"]},
            "lantern": {
                "rotation": [f"v.walk * 5 * math.sin(v.wt * 2)", 0, f"3 * {sway} + v.walk * 4 * math.cos(v.wt)"],
                "scale": "1 + v.point * (0.06 + 0.04 * math.sin(q.life_time * 1100))",
            },
            "heart": {"scale": [1, "1 + 0.06 * math.sin(q.life_time * 160)", 1]},
        },
    }
    amethyst = {
        "loop": True,
        "bones": {
            "root": {"position": [0, "v.walk * math.abs(math.sin(v.wt)) * 0.7", 0]},
            "body": {"rotation": [0, f"v.walk * 3 * math.sin(v.wt)", f"(1 - v.walk) * 1.0 * {sway}"],
                     "scale": [1, "1 + 0.015 * math.sin(q.life_time * 100)", 1]},
            "leg_left": {"rotation": ["math.sin(v.wt) * 26 * v.walk", 0, 0]},
            "leg_right": {"rotation": ["-math.sin(v.wt) * 26 * v.walk", 0, 0]},
            "arm_left": {"rotation": ["-math.sin(v.wt) * 20 * v.walk", 0, f"-3 - 2 * {sway}"]},
            "arm_right": {"rotation": ["math.sin(v.wt) * 20 * v.walk", 0, f"3 + 2 * {sway}"]},
            "core": {"scale": ["1 + v.alert * 0.05 * math.sin(q.life_time * 500)", "1 + v.alert * 0.05 * math.sin(q.life_time * 500)", 1]},
        },
    }
    shoot = {
        "animation_length": 0.6,
        "bones": {
            "arm_right": {"rotation": {"0.0": [0, 0, 0], "0.2": [-150, 0, 10], "0.32": [-55, 0, 0], "0.6": [0, 0, 0]}},
            "body": {"rotation": {"0.0": [0, 0, 0], "0.2": [-4, -14, 0], "0.32": [6, 12, 0], "0.6": [0, 0, 0]}},
        },
    }
    slam = {
        "animation_length": 0.9,
        "bones": {
            "arm_left": {"rotation": {"0.0": [0, 0, 0], "0.35": [-165, 0, -10], "0.5": [-25, 0, -5], "0.75": [-25, 0, -5], "0.9": [0, 0, 0]}},
            "arm_right": {"rotation": {"0.0": [0, 0, 0], "0.35": [-165, 0, 10], "0.5": [-25, 0, 5], "0.75": [-25, 0, 5], "0.9": [0, 0, 0]}},
            "body": {"rotation": {"0.0": [0, 0, 0], "0.35": [-10, 0, 0], "0.5": [22, 0, 0], "0.75": [22, 0, 0], "0.9": [0, 0, 0]}},
            "root": {"position": {"0.0": [0, 0, 0], "0.35": [0, 1, 0], "0.5": [0, -2.5, 0], "0.75": [0, -2.5, 0], "0.9": [0, 0, 0]}},
        },
    }
    spin = {"loop": True, "bones": {"shard": {"rotation": ["q.life_time * 900", "q.life_time * 500", 0]}}}
    return {
        "format_version": "1.8.0",
        "animations": {
            "animation.mazacraft.lantern_golem.move": lantern,
            "animation.mazacraft.amethyst_golem.move": amethyst,
            "animation.mazacraft.amethyst_golem.shoot": shoot,
            "animation.mazacraft.amethyst_golem.slam": slam,
            "animation.mazacraft.amethyst_shard.spin": spin,
        },
    }


def amethyst_controller():
    def to(state, value):
        return {state: f"q.property('mazacraft:action') == '{value}'"}
    return {
        "format_version": "1.10.0",
        "animation_controllers": {
            "controller.animation.mazacraft.amethyst_golem.strike": {
                "initial_state": "default",
                "states": {
                    "default": {"transitions": [to("shoot", "shoot"), to("slam", "slam")]},
                    "shoot": {"animations": ["shoot"], "blend_transition": 0.1,
                              "transitions": [{"default": "q.all_animations_finished || q.property('mazacraft:action') != 'shoot'"}]},
                    "slam": {"animations": ["slam"], "blend_transition": 0.1,
                             "transitions": [{"default": "q.all_animations_finished || q.property('mazacraft:action') != 'slam'"}]},
                },
            }
        },
    }


def new_render_controllers():
    rc = {
        "controller.render.mazacraft.lantern_golem.stone": _pass(
            "stone", ["body", "leg_left", "leg_right", "arm_left", "arm_right"]),
        "controller.render.mazacraft.lantern_golem.polished": _pass("polished", ["collar", "hand_left", "hand_right"]),
        "controller.render.mazacraft.lantern_golem.heart": dict(_pass("heart", ["heart"]), ignore_lighting=True),
        "controller.render.mazacraft.lantern_golem.lantern": dict(_pass("lantern", ["lantern"], "Material.cutout"),
                                                                ignore_lighting=True),
        "controller.render.mazacraft.lantern_golem.soul_lantern": dict(
            _pass("soul_lantern", ["lantern"], "Material.cutout"), ignore_lighting=True),
        "controller.render.mazacraft.amethyst_golem.basalt": _pass(
            "basalt", ["body", "head", "leg_left", "leg_right", "arm_left", "arm_right"]),
        "controller.render.mazacraft.amethyst_golem.calcite": _pass(
            "calcite", ["chest", "face", "fist_left", "fist_right"]),
        "controller.render.mazacraft.amethyst_golem.core": _pass("amethyst", ["core", "eyes"]),
        "controller.render.mazacraft.amethyst_golem.core_lit": dict(_pass("amethyst", ["core", "eyes"]), ignore_lighting=True),
    }
    crystals = _pass("cluster", [], "Material.cutout")
    crystals["part_visibility"] = [{"*": False}] + [
        {f"crystal{i}": f"q.property('mazacraft:crystals') >= {i}"} for i in range(1, CRYSTALS + 1)]
    crystals["ignore_lighting"] = True
    rc["controller.render.mazacraft.amethyst_golem.crystals"] = crystals
    return {"format_version": "1.8.0", "render_controllers": rc}


def lantern_golem_entity():
    b = "textures/blocks/"
    e = _client_entity(
        "mazacraft:lantern_golem",
        {"stone": b + "deepslate/cobbled_deepslate", "polished": b + "deepslate/polished_deepslate",
         "heart": b + "magma", "lantern": b + "lantern", "soul_lantern": b + "soul_lantern"},
        "geometry.mazacraft.lantern_golem",
        "animation.mazacraft.lantern_golem.move",
        [l.replace("{speed}", "460") for l in WALK_PRE] + [
            "v.sit = math.lerp(v.sit ?? 0, q.property('mazacraft:sitting') ? 1 : 0, math.min(1, q.delta_time * 6));",
            "v.point = math.lerp(v.point ?? 0, q.property('mazacraft:action') == 'point' ? 1 : 0, math.min(1, q.delta_time * 8));",
            "v.place = math.lerp(v.place ?? 0, q.property('mazacraft:action') == 'place' ? 1 : 0, math.min(1, q.delta_time * 8));",
        ],
        ["controller.render.mazacraft.lantern_golem.stone", "controller.render.mazacraft.lantern_golem.polished",
         "controller.render.mazacraft.lantern_golem.heart",
         {"controller.render.mazacraft.lantern_golem.lantern": "!q.property('mazacraft:soul')"},
         {"controller.render.mazacraft.lantern_golem.soul_lantern": "q.property('mazacraft:soul')"}],
        {"base_color": "#3A3A40", "overlay_color": "#F2B33D"},
    )
    return e


def amethyst_golem_entity():
    b = "textures/blocks/"
    e = _client_entity(
        "mazacraft:amethyst_golem",
        {"basalt": b + "smooth_basalt", "calcite": b + "calcite", "amethyst": b + "amethyst_block",
         "cluster": b + "amethyst_cluster"},
        "geometry.mazacraft.amethyst_golem",
        "animation.mazacraft.amethyst_golem.move",
        [l.replace("{speed}", "330") for l in WALK_PRE] + [
            "v.alert = math.lerp(v.alert ?? 0, q.property('mazacraft:alert') ? 1 : 0, math.min(1, q.delta_time * 4));"],
        ["controller.render.mazacraft.amethyst_golem.basalt", "controller.render.mazacraft.amethyst_golem.calcite",
         {"controller.render.mazacraft.amethyst_golem.core": "!q.property('mazacraft:alert')"},
         {"controller.render.mazacraft.amethyst_golem.core_lit": "q.property('mazacraft:alert')"},
         "controller.render.mazacraft.amethyst_golem.crystals"],
        {"base_color": "#3F3A45", "overlay_color": "#A77BD8"},
    )
    d = e["minecraft:client_entity"]["description"]
    d["animations"].update({"shoot": "animation.mazacraft.amethyst_golem.shoot",
                            "slam": "animation.mazacraft.amethyst_golem.slam",
                            "strike": "controller.animation.mazacraft.amethyst_golem.strike"})
    d["scripts"]["animate"] = ["move", "look_at_target", "strike"]
    return e


def amethyst_shard_entity():
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "mazacraft:amethyst_shard",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/items/amethyst_shard"},
                "geometry": {"default": "geometry.mazacraft.amethyst_shard"},
                "animations": {"spin": "animation.mazacraft.amethyst_shard.spin"},
                "scripts": {"animate": ["spin"]},
                "render_controllers": ["controller.render.default"],
            }
        },
    }


def lantern_wisp():
    """Glowing specks that drift from the Lantern Golem's lantern to an ore it
    has sensed. variable.dx/dy/dz is the way to the ore, variable.dist how far."""
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "mazacraft:lantern_wisp",
                "basic_render_parameters": {"material": "particles_add", "texture": "textures/particle/particles"},
            },
            "components": {
                "minecraft:emitter_rate_steady": {"spawn_rate": 14, "max_particles": 30},
                "minecraft:emitter_lifetime_once": {"active_time": 1.2},
                "minecraft:emitter_shape_sphere": {"radius": 0.15, "direction": ["variable.dx", "variable.dy", "variable.dz"]},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "1.1"},
                "minecraft:particle_initial_speed": "variable.dist / 1.1",
                "minecraft:particle_motion_dynamic": {},
                "minecraft:particle_appearance_billboard": {
                    "size": ["0.09 - 0.05 * variable.particle_age", "0.09 - 0.05 * variable.particle_age"],
                    "facing_camera_mode": "lookat_xyz",
                    "uv": {"texture_width": 128, "texture_height": 128, "uv": [0, 24], "uv_size": [8, 8]},
                },
                "minecraft:particle_appearance_tinting": {"color": [1.0, 0.85, 0.45, 1.0]},
            },
        },
    }


def resonance_ring():
    """The Amethyst Golem's slam: a ring of crystal glints racing out along the ground."""
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "mazacraft:resonance_ring",
                "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/blocks/amethyst_block"},
            },
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": 90},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_disc": {"plane_normal": "y", "radius": 0.6, "direction": "outwards"},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "0.55 + variable.particle_random_1 * 0.15"},
                "minecraft:particle_initial_speed": "11",
                "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 1.5},
                "minecraft:particle_appearance_billboard": {
                    "size": [0.14, 0.14],
                    "facing_camera_mode": "lookat_xyz",
                    "uv": {"texture_width": 16, "texture_height": 16,
                           "uv": ["math.floor(variable.particle_random_2 * 12)", "math.floor(variable.particle_random_3 * 12)"],
                           "uv_size": [4, 4]},
                },
            },
        },
    }


# --------------------------------------------------------------- particles
def block_bits(identifier, texture):
    """Block-break style crumbs cut from a vanilla block texture."""
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": identifier,
                "basic_render_parameters": {"material": "particles_alpha", "texture": texture},
            },
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": "variable.count"},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_box": {
                    "offset": [0, 0, 0],
                    "half_dimensions": ["variable.spread", "variable.spread", "variable.spread"],
                    "direction": "outwards",
                },
                "minecraft:particle_lifetime_expression": {"max_lifetime": "0.4 + variable.particle_random_1 * 0.6"},
                "minecraft:particle_initial_speed": "1.5 + variable.particle_random_2 * 2",
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -12, 0], "linear_drag_coefficient": 0.4},
                "minecraft:particle_motion_collision": {"collision_radius": 0.05, "coefficient_of_restitution": 0.1,
                                                        "collision_drag": 4},
                "minecraft:particle_appearance_billboard": {
                    "size": [0.06, 0.06],
                    "facing_camera_mode": "lookat_xyz",
                    "uv": {
                        "texture_width": 16,
                        "texture_height": 16,
                        "uv": ["math.floor(variable.particle_random_3 * 13)", "math.floor(variable.particle_random_4 * 13)"],
                        "uv_size": [3, 3],
                    },
                },
                "minecraft:particle_appearance_lighting": {},
            },
        },
    }


def write_all(rp):
    def dump(rel, obj):
        p = rp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2) + "\n")

    dump("models/entity/hay_golem.geo.json", hay_golem_geometry())
    dump("models/entity/dirt_golem.geo.json", dirt_golem_geometry())
    dump("animations/golems.animation.json", golem_animations())
    dump("render_controllers/golems.render_controllers.json", render_controllers())
    dump("entity/hay_golem.entity.json", hay_golem_entity())
    dump("entity/dirt_golem.entity.json", dirt_golem_entity())
    dump("particles/hay_bits.json", block_bits("mazacraft:hay_bits", "textures/blocks/hay_block_side"))
    dump("particles/pumpkin_bits.json", block_bits("mazacraft:pumpkin_bits", "textures/blocks/pumpkin_side"))
    dump("particles/dirt_bits.json", block_bits("mazacraft:dirt_bits", "textures/blocks/dirt"))
    dump("particles/grass_bits.json", block_bits("mazacraft:grass_bits", "textures/blocks/grass_carried"))
    # V14: the Lantern Golem and the Amethyst Golem.
    dump("models/entity/lantern_golem.geo.json", lantern_golem_geometry())
    dump("models/entity/amethyst_golem.geo.json", amethyst_golem_geometry())
    dump("models/entity/amethyst_shard.geo.json", amethyst_shard_geometry())
    dump("animations/golems2.animation.json", new_golem_animations())
    dump("animation_controllers/amethyst_golem.animation_controllers.json", amethyst_controller())
    dump("render_controllers/golems2.render_controllers.json", new_render_controllers())
    dump("entity/lantern_golem.entity.json", lantern_golem_entity())
    dump("entity/amethyst_golem.entity.json", amethyst_golem_entity())
    dump("entity/amethyst_shard.entity.json", amethyst_shard_entity())
    dump("particles/lantern_wisp.json", lantern_wisp())
    dump("particles/resonance_ring.json", resonance_ring())
    dump("particles/amethyst_bits.json", block_bits("mazacraft:amethyst_bits", "textures/blocks/amethyst_block"))
    dump("particles/deepslate_bits.json", block_bits("mazacraft:deepslate_bits", "textures/blocks/deepslate/cobbled_deepslate"))
