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
