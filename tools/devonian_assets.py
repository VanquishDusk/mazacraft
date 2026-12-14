"""Animals of the Prehistoric dimension (V15): the Early Devonian.

Pneumodesmus newmani
    A small millipede, the oldest known animal to breathe air: its fossil
    shows the spiracles (breathing holes) along its sides. It ambles over the
    ground among the first plants, nibbling at rotting plant matter. Threatened
    or hit, it rolls up into a flat spiral, armour outwards, and stays rolled
    until all is quiet; a hard knock gets a puff of its sour defensive musk.

Cephalaspis
    An armoured jawless fish. A broad, flat, horseshoe-shaped bony shield
    covers its head, with two horns trailing back at the corners and the eyes
    close together on top; the body behind is covered in tall narrow scales
    and ends in a tail that turns up. It lives along the bottom of lagoons and
    rivers in loose groups, grubbing in the mud with the mouth under its head
    for food. It darts away from anything big. Scoop it up with a water bucket.

Both are built with mobkit, like the V13 sea animals.
"""
import json
import math

from mobkit import Atlas, Model, icon, mix, noise, shade
from ocean_assets import BUCKET_PAL, BUCKET_ROWS, LAVA, SWIM_NAV, WATER_ONLY, _fam, _scoop, _wild_events

T = "q.life_time"

# ====================================================================== pneumodesmus
MILLI = (58, 34, 26)      # dark chestnut armour
MILLI_D = (34, 20, 16)
MILLI_BAND = (176, 112, 54)  # the pale rear edge of each ring
MILLI_LEG = (196, 160, 112)
SPIRACLE = (16, 10, 8)
SEGMENTS = 11
SEG_LEN = 1.5
SEG_W = 2.2
SEG_H = 1.6
BODY_Y = 0.9  # underside of the rings


def _ring(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            c = mix(MILLI, MILLI_D, 0.5 * rng.random())
            # The pale band runs round the back edge of each ring (south end of
            # the top and side faces; the faces' last column/row).
            if face == "up" and j == h - 1:
                c = MILLI_BAND
            elif face in ("east", "west") and ((face == "east" and i == 0) or (face == "west" and i == w - 1)):
                c = MILLI_BAND
            elif face == "south":
                c = mix(MILLI_BAND, MILLI, 0.4)
            elif face == "down":
                c = mix(MILLI_LEG, MILLI, 0.45)
            row.append(shade(c, 0.92 + 0.12 * rng.random()))
        rows.append(row)
    if face in ("east", "west") and h >= 2 and w >= 2:
        rows[h - 1][w // 2] = SPIRACLE  # a spiracle low on each side
    return rows


def _milli_head(face, w, h, rng):
    rows = [[shade(mix(MILLI, MILLI_D, 0.3), 0.9 + 0.15 * rng.random()) for _ in range(w)] for _ in range(h)]
    if face in ("east", "west") and h >= 2 and w >= 2:
        rows[0][w // 2] = (10, 8, 6)  # the eye patch
    if face == "north":
        for i in range(w):
            rows[h - 1][i] = mix(MILLI_LEG, MILLI, 0.5)  # mouthparts
    return rows


MILLI_PAINT = {
    "ring": _ring, "head": _milli_head, "leg": noise(MILLI_LEG, 0.2),
    "antenna": noise(mix(MILLI_LEG, MILLI, 0.35), 0.2), "tail": noise(MILLI_D, 0.2),
}


def pneumodesmus_model():
    atlas = Atlas(64, 64, MILLI_PAINT, seed=41)
    m = Model(atlas)
    total = SEGMENTS * SEG_LEN
    z0 = -total / 2  # the front of the first ring
    top = BODY_Y + SEG_H
    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, BODY_Y + SEG_H / 2, 0])
    # The head, out in front of the first ring, with the two antennae.
    m.bone("head", "body", [0, BODY_Y + SEG_H / 2, z0], [
        ([-1.0, BODY_Y + 0.15, z0 - 1.3], [2.0, 1.3, 1.3], "head")])
    m.bone("ant_l", "head", [0.6, BODY_Y + 1.1, z0 - 1.2],
           [([0.45, BODY_Y + 1.0, z0 - 3.7], [0.3, 0.3, 2.5], "antenna")], rotation=[-18, -22, 0])
    m.bone("ant_r", "head", [-0.6, BODY_Y + 1.1, z0 - 1.2],
           [([-0.75, BODY_Y + 1.0, z0 - 3.7], [0.3, 0.3, 2.5], "antenna")], rotation=[-18, 22, 0])
    # The rings, each hung from the one in front of it so a curl runs down the
    # body; two pairs of legs on each (a millipede's double segments).
    parent = "body"
    for i in range(SEGMENTS):
        zf = z0 + i * SEG_LEN
        w = SEG_W * (0.82 if i == SEGMENTS - 1 else 1.0)
        hgt = SEG_H * (0.85 if i == SEGMENTS - 1 else 1.0)
        m.bone(f"seg{i}", parent, [0, BODY_Y + SEG_H / 2, zf], [
            ([-w / 2, BODY_Y + (SEG_H - hgt) / 2, zf], [w, hgt, SEG_LEN + 0.05], "ring")])
        if i < SEGMENTS - 1:
            for side, sx in (("l", 1), ("r", -1)):
                x = sx * (w / 2 - 0.2)
                cubes = []
                for k, dz in enumerate((0.3, 1.0)):
                    lx = x + (0 if sx > 0 else -0.3)
                    cubes.append(([lx, BODY_Y - 0.9, zf + dz], [0.3, 1.05, 0.3], "leg"))
                m.bone(f"leg{side}{i}", f"seg{i}", [x, BODY_Y + 0.1, zf + 0.75], cubes,
                       rotation=[0, 0, sx * -28])
        parent = f"seg{i}"
    m.bone("telson", parent, [0, BODY_Y + SEG_H / 2, z0 + total], [
        ([-0.5, BODY_Y + 0.4, z0 + total], [1.0, 0.8, 0.8], "tail")])
    geo = m.geometry("geometry.mazacraft.pneumodesmus", visible=(2, 1, 0.3))
    atlas.pack()
    return geo, atlas


def pneumodesmus_animations():
    amp = "math.min(q.modified_move_speed * 8, 1)"
    walk = {}
    for i in range(SEGMENTS - 1):
        ph = i * 48
        walk[f"legl{i}"] = {"rotation": [f"math.sin({T} * 720 - {ph}) * 32 * {amp}", 0,
                                         f"math.max(0, math.cos({T} * 720 - {ph})) * -12 * {amp}"]}
        walk[f"legr{i}"] = {"rotation": [f"math.sin({T} * 720 - {ph} + 180) * 32 * {amp}", 0,
                                         f"math.max(0, math.cos({T} * 720 - {ph} + 180)) * 12 * {amp}"]}
    for i in range(SEGMENTS):
        walk[f"seg{i}"] = {"rotation": [0, f"math.sin({T} * 200 - {i * 34}) * (1.2 + 2.4 * {amp})", 0]}
    walk["ant_l"] = {"rotation": [f"math.sin({T} * 260) * 8", f"math.sin({T} * 190) * 10", 0]}
    walk["ant_r"] = {"rotation": [f"math.sin({T} * 260 + 70) * 8", f"math.sin({T} * 190 + 50) * 10", 0]}
    walk["head"] = {"rotation": [f"math.sin({T} * 120) * 4", f"math.sin({T} * 90) * 6", 0]}
    # Rolled up: tipped on its side, every ring bent a bit further than the
    # one before (a spiral, head in the middle), the legs tucked in.
    curl = {"root": {"rotation": [0, 0, 90], "position": [-1.9, 1.3, 0]},
            "head": {"rotation": [62, 0, 0]}, "ant_l": {"rotation": [80, 30, 0]}, "ant_r": {"rotation": [80, -30, 0]},
            "telson": {"rotation": [40, 0, 0]}}
    for i in range(SEGMENTS):
        curl[f"seg{i}"] = {"rotation": [-(40 - i * 1.4) if i else -20, 0, 0]}
        if i < SEGMENTS - 1:
            curl[f"legl{i}"] = {"rotation": [0, 0, 70]}
            curl[f"legr{i}"] = {"rotation": [0, 0, -70]}
    return {"format_version": "1.8.0", "animations": {
        "animation.mazacraft.pneumodesmus.walk": {"loop": True, "bones": walk},
        "animation.mazacraft.pneumodesmus.curl": {"loop": True, "bones": curl},
    }}


# ====================================================================== cephalaspis
SHIELD = (122, 104, 64)      # bronze-olive bone
SHIELD_D = (74, 62, 38)
SHIELD_L = (184, 164, 112)   # the sensory fields along the edges
SCALE = (88, 78, 52)
SCALE_D = (52, 46, 30)
BELLY = (196, 184, 146)
FIN = (110, 96, 64)
EYE = (20, 18, 14)


def _shield(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            if face == "down":
                c = mix(BELLY, SHIELD, 0.25)
            else:
                c = mix(SHIELD, SHIELD_D, 0.55 * rng.random() if rng.random() < 0.45 else 0.1)
                # Pitted bone: tiny pale tubercles.
                if rng.random() < 0.08:
                    c = mix(c, SHIELD_L, 0.6)
            row.append(shade(c, 0.94 + 0.1 * rng.random()))
        rows.append(row)
    if face == "up" and w >= 6:
        # The lateral sensory fields: pale strips along each edge of the shield.
        for j in range(1, h):
            rows[j][0] = SHIELD_L
            rows[j][w - 1] = SHIELD_L
        # And the median field down the back of the shield.
        for j in range(h // 2, h):
            rows[j][w // 2] = mix(SHIELD_L, SHIELD, 0.4)
    return rows


def _scales(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            if face == "down":
                c = BELLY
            elif face in ("east", "west"):
                # Tall narrow scales in rows down the flank, paler low down.
                c = SCALE_D if i % 2 == 0 and rng.random() < 0.7 else SCALE
                if j >= h - 1:
                    c = mix(c, BELLY, 0.6)
            else:
                c = mix(SCALE, SCALE_D, 0.4 * rng.random())
            row.append(shade(c, 0.93 + 0.1 * rng.random()))
        rows.append(row)
    return rows


def _ceph_fin(face, w, h, rng):
    rows = []
    for j in range(h):
        row = []
        for i in range(w):
            c = mix(FIN, SCALE_D, 0.3 * rng.random())
            if i % 2 == 0:
                c = shade(c, 0.85)  # fin rays
            row.append(c + (225,))
        rows.append(row)
    return rows


def _ceph_eye(face, w, h, rng):
    rows = [[EYE for _ in range(w)] for _ in range(h)]
    if face == "up":
        rows[0][0] = (200, 196, 170)
    return rows


CEPH_PAINT = {"shield": _shield, "scales": _scales, "fin": _ceph_fin, "eye": _ceph_eye,
              "horn": noise(mix(SHIELD, SHIELD_D, 0.3), 0.18)}


def cephalaspis_model():
    atlas = Atlas(64, 64, CEPH_PAINT, seed=53)
    m = Model(atlas)
    y = 0.4  # underside of the shield
    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, y + 1, 0])
    # The head shield: flat on the bottom, rounded in front, the eyes close
    # together on top.
    m.bone("shield", "body", [0, y + 1, -2], [
        ([-4.0, y, -8.0], [8.0, 1.6, 6.0], "shield"),
        ([-3.2, y, -9.3], [6.4, 1.4, 1.3], "shield"),
        ([-2.0, y, -10.1], [4.0, 1.2, 0.8], "shield"),
        ([-2.2, y + 1.6, -7.2], [4.4, 0.6, 5.0], "shield"),
        ([-1.4, y + 2.2, -6.6], [0.9, 0.5, 0.9], "eye"),
        ([0.5, y + 2.2, -6.6], [0.9, 0.5, 0.9], "eye"),
    ])
    # The horns trailing back from the corners of the shield.
    m.bone("horn_l", "shield", [3.6, y + 0.6, -3], [([3.4, y + 0.2, -3.2], [1.2, 0.9, 5.2], "horn")],
           rotation=[0, -10, 0])
    m.bone("horn_r", "shield", [-3.6, y + 0.6, -3], [([-4.6, y + 0.2, -3.2], [1.2, 0.9, 5.2], "horn")],
           rotation=[0, 10, 0])
    # Paddle fins tucked in behind the horns.
    m.bone("fin_l", "body", [2.0, y + 0.8, -1.5], [([2.0, y + 0.8, -1.5], [2.6, 0, 2.6], "fin")])
    m.bone("fin_r", "body", [-2.0, y + 0.8, -1.5], [([-4.6, y + 0.8, -1.5], [2.6, 0, 2.6], "fin")])
    # The scaly body behind, ridged along the back, then the tail turning up.
    m.bone("trunk", "body", [0, y + 1, -2], [
        ([-2.0, y + 0.1, -2.0], [4.0, 2.6, 4.6], "scales"),
        ([-0.6, y + 2.7, -1.5], [1.2, 0.5, 3.6], "scales"),
    ])
    m.bone("tail", "trunk", [0, y + 1.2, 2.6], [
        ([-1.4, y + 0.3, 2.6], [2.8, 2.0, 3.6], "scales"),
        ([0, y + 2.3, 3.0], [0, 1.6, 2.4], "fin"),  # the dorsal fin
    ])
    m.bone("tail2", "tail", [0, y + 1.3, 6.2], [
        ([-0.8, y + 0.8, 6.2], [1.6, 1.3, 3.0], "scales"),
        ([0, y - 0.6, 6.6], [0, 1.6, 3.4], "fin"),
    ], rotation=[14, 0, 0])
    m.bone("tail3", "tail2", [0, y + 1.4, 9.2], [
        ([-0.4, y + 1.0, 9.2], [0.8, 0.8, 2.0], "scales"),
        ([0, y - 0.4, 9.2], [0, 1.6, 2.4], "fin"),
    ], rotation=[10, 0, 0])
    geo = m.geometry("geometry.mazacraft.cephalaspis", visible=(2, 1, 0.3))
    atlas.pack()
    return geo, atlas


def cephalaspis_animations():
    amp = "(0.4 + math.min(q.modified_move_speed * 12, 1.4))"
    swim = {"loop": True, "bones": {
        "shield": {"rotation": [0, f"math.sin({T} * 380 + 140) * 2.5 * {amp}", 0]},
        "trunk": {"rotation": [0, f"math.sin({T} * 380 + 60) * 5 * {amp}", 0]},
        "tail": {"rotation": [0, f"math.sin({T} * 380) * 12 * {amp}", 0]},
        "tail2": {"rotation": [0, f"math.sin({T} * 380 - 60) * 18 * {amp}", 0]},
        "tail3": {"rotation": [0, f"math.sin({T} * 380 - 120) * 22 * {amp}", 0]},
        "fin_l": {"rotation": [0, 0, f"math.sin({T} * 300) * 14"]},
        "fin_r": {"rotation": [0, 0, f"-math.sin({T} * 300) * 14"]},
    }}
    # Grubbing: snout down into the mud, tail up, a shake of the head.
    grub = {"animation_length": 1.5, "loop": False, "bones": {
        "body": {"rotation": {"0.0": [0, 0, 0], "0.3": [22, 0, 0], "1.2": [22, 0, 0], "1.5": [0, 0, 0]}},
        "shield": {"rotation": {"0.3": [0, 0, 0], "0.45": [0, 7, 0], "0.6": [0, -7, 0], "0.75": [0, 7, 0],
                                "0.9": [0, -7, 0], "1.05": [0, 5, 0], "1.2": [0, 0, 0]}},
        "tail2": {"rotation": {"0.0": [0, 0, 0], "0.3": [10, 0, 0], "1.2": [10, 0, 0], "1.5": [0, 0, 0]}},
    }}
    return {"format_version": "1.8.0", "animations": {
        "animation.mazacraft.cephalaspis.swim": swim, "animation.mazacraft.cephalaspis.grub": grub}}


# ====================================================================== client side
def controllers():
    pneumo = {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.mazacraft.pneumodesmus.curl": {"initial_state": "walk", "states": {
            # Rolls up fast; unrolls slowly.
            "walk": {"animations": ["walk"], "blend_transition": 0.15,
                     "transitions": [{"curled": "q.property('mazacraft:curled')"}]},
            "curled": {"animations": ["curl"], "blend_transition": 0.6,
                       "transitions": [{"walk": "!q.property('mazacraft:curled')"}]},
        }}}}
    ceph = {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.mazacraft.cephalaspis.pose": {"initial_state": "default", "states": {
            "default": {"animations": ["swim"], "blend_transition": 0.2,
                        "transitions": [{"grub": "q.property('mazacraft:pose') == 'grub'"}]},
            "grub": {"animations": ["swim", "grub"], "blend_transition": 0.2,
                     "transitions": [{"default": "q.property('mazacraft:pose') == 'none'"}]},
        }}}}
    return {"pneumodesmus": pneumo, "cephalaspis": ceph}


def _client(ident, anims, controller, egg):
    a = {k: f"animation.mazacraft.{ident}.{k}" for k in anims}
    a["pose"] = controller
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"mazacraft:{ident}",
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": f"textures/entity/mazacraft/{ident}"},
        "geometry": {"default": f"geometry.mazacraft.{ident}"},
        "animations": a,
        "scripts": {"animate": ["pose"]},
        "render_controllers": ["controller.render.default"],
        "spawn_egg": {"base_color": egg[0], "overlay_color": egg[1]},
    }}}


def clients():
    return {
        "pneumodesmus": _client("pneumodesmus", ["walk", "curl"],
                                "controller.animation.mazacraft.pneumodesmus.curl", ("#3A221A", "#B07036")),
        "cephalaspis": _client("cephalaspis", ["swim", "grub"],
                               "controller.animation.mazacraft.cephalaspis.pose", ("#7A6840", "#B8A470")),
    }


# ====================================================================== behaviour
def _roaming(despawn=(64, 128)):
    return {"mazacraft:wild": {"minecraft:despawn": {"despawn_from_distance": {
        "min_distance": despawn[0], "max_distance": despawn[1]}}}}


def pneumodesmus_entity():
    groups = _roaming()
    groups["mazacraft:curled"] = {
        "minecraft:movement": {"value": 0.0},
        "minecraft:body_rotation_blocked": {},
        "minecraft:knockback_resistance": {"value": 1.0},
        # Armour outwards: hits glance off.
        "minecraft:damage_sensor": {"triggers": [{"damage_multiplier": 0.25, "damage_modifier": -0.5}]},
    }
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {
            "identifier": "mazacraft:pneumodesmus", "is_spawnable": True, "is_summonable": True,
            "spawn_category": "creature",
            "properties": {"mazacraft:curled": {"type": "bool", "default": False, "client_sync": True}},
        },
        "component_groups": groups,
        "components": {
            "minecraft:type_family": {"family": ["pneumodesmus", "arthropod", "mob"]},
            "minecraft:health": {"value": 6, "max": 6},
            "minecraft:collision_box": {"width": 0.5, "height": 0.25},
            "minecraft:movement": {"value": 0.09},
            "minecraft:movement.basic": {},
            "minecraft:jump.static": {},
            "minecraft:navigation.walk": {"avoid_water": True, "can_path_over_water": False},
            "minecraft:can_climb": {},
            "minecraft:physics": {},
            "minecraft:pushable_by_entity": {},
            "minecraft:pushable_by_block": {},
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
            "minecraft:nameable": {},
            "minecraft:leashable": {"soft_distance": 3, "hard_distance": 5, "max_distance": 8},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? Math.Random(1,2) : 0"},
            "minecraft:hurt_on_condition": LAVA,
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:is_hidden_when_invisible": {},
            "minecraft:behavior.float": {"priority": 0},
            "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 1.0, "xz_dist": 6, "y_dist": 2},
            "minecraft:behavior.random_look_around": {"priority": 8},
        },
        "events": {
            "minecraft:entity_spawned": {"add": {"component_groups": ["mazacraft:wild"]}},
            "mazacraft:curl": {"add": {"component_groups": ["mazacraft:curled"]},
                               "set_property": {"mazacraft:curled": True}},
            "mazacraft:uncurl": {"remove": {"component_groups": ["mazacraft:curled"]},
                                 "set_property": {"mazacraft:curled": False}},
        },
    }}


def cephalaspis_entity():
    calm_player = {"all_of": [{"test": "is_family", "subject": "other", "value": "player"},
                              {"test": "is_sneaking", "subject": "other", "value": False}]}
    groups = _roaming()
    groups["mazacraft:kept"] = {"minecraft:persistent": {}}
    groups["mazacraft:gone"] = {"minecraft:instant_despawn": {}}
    return {"format_version": "1.26.0", "minecraft:entity": {
        "description": {
            "identifier": "mazacraft:cephalaspis", "is_spawnable": True, "is_summonable": True,
            "spawn_category": "water_ambient",
            "properties": {"mazacraft:pose": {"type": "enum", "values": ["none", "grub"],
                                              "default": "none", "client_sync": True}},
        },
        "component_groups": groups,
        "components": {
            "minecraft:type_family": {"family": ["cephalaspis", "fish", "aquatic", "mob"]},
            "minecraft:health": {"value": 5, "max": 5},
            "minecraft:collision_box": {"width": 0.6, "height": 0.3},
            "minecraft:movement": {"value": 0.11},
            "minecraft:underwater_movement": {"value": 0.11},
            "minecraft:movement.sway": {"sway_amplitude": 0},
            "minecraft:navigation.generic": SWIM_NAV,
            "minecraft:physics": {"has_gravity": False},
            "minecraft:breathable": WATER_ONLY,
            "minecraft:pushable_by_entity": {},
            "minecraft:pushable_by_block": {},
            "minecraft:nameable": {},
            "minecraft:loot": {"table": "loot_tables/entities/mazacraft/cephalaspis.json"},
            "minecraft:experience_reward": {"on_death": "query.last_hit_by_player ? Math.Random(1,3) : 0"},
            "minecraft:hurt_on_condition": LAVA,
            "minecraft:conditional_bandwidth_optimization": {},
            "minecraft:is_hidden_when_invisible": {},
            "minecraft:interact": _scoop("mazacraft:cephalaspis_bucket"),
            "minecraft:behavior.avoid_mob_type": {"priority": 1, "entity_types": [
                {"filters": calm_player, "max_dist": 5, "walk_speed_multiplier": 1.5, "sprint_speed_multiplier": 2},
                {"filters": {"any_of": _fam("endoceras", "axolotl", "dolphin", "drowned", "guardian")},
                 "max_dist": 8, "walk_speed_multiplier": 1.6, "sprint_speed_multiplier": 2.2}]},
            # Keeps low: short hops up and down, long ones along the bottom.
            "minecraft:behavior.random_swim": {"priority": 3, "speed_multiplier": 1, "xz_dist": 10, "y_dist": 1,
                                               "interval": 0},
            "minecraft:behavior.swim_wander": {"priority": 4, "interval": 0.1, "look_ahead": 2},
            "minecraft:behavior.swim_idle": {"priority": 5},
            "minecraft:flocking": {"in_water": True, "match_variants": False, "use_center_of_mass": True,
                                   "low_flock_limit": 3, "high_flock_limit": 7, "goal_weight": 2,
                                   "loner_chance": 0.1, "influence_radius": 3.5, "breach_influence": 7,
                                   "separation_weight": 1.75, "separation_threshold": 1.0,
                                   "cohesion_weight": 1.5, "cohesion_threshold": 2.2,
                                   "innner_cohesion_threshold": 1.4, "min_height": 0.3, "max_height": 2,
                                   "block_distance": 2, "block_weight": 0.85},
        },
        "events": _wild_events(),
    }}


def loot_tables():
    return {"entities/mazacraft/cephalaspis.json": {"pools": [
        {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:cod", "weight": 1, "functions": [
            {"function": "furnace_smelt", "conditions": [{"condition": "entity_properties", "entity": "this",
                                                          "properties": {"on_fire": True}}]}]}]},
        # Its bony armour.
        {"rolls": 1, "entries": [
            {"type": "item", "name": "minecraft:bone_meal", "weight": 1,
             "functions": [{"function": "set_count", "count": {"min": 1, "max": 2}}]},
            {"type": "empty", "weight": 2}]},
    ]}}


# ====================================================================== items, particles, sounds, names
CEPH_BUCKET_ROWS = [
    "................",
    "................",
    "................",
    "...KKKKKKKKKK...",
    "..KLWWWWWWWWLK..",
    "..KMW1111WWWMK..",
    "..KM113311222K..",
    "...KM11112WMK...",
    "...KMW1WWWWMK...",
    "...KMWWWWWWMK...",
    "....KMWWWWMK....",
    "....KMMMMMMK....",
    ".....KKKKKK.....",
    "................",
    "................",
    "................",
]


def bucket_icon():
    pal = dict(BUCKET_PAL, **{"1": SHIELD, "2": SCALE, "3": EYE})
    return icon(CEPH_BUCKET_ROWS, pal)


def bucket_item():
    return {"format_version": "1.21.90", "minecraft:item": {
        "description": {"identifier": "mazacraft:cephalaspis_bucket", "menu_category": {"category": "items"}},
        "components": {
            "minecraft:display_name": {"value": "item.mazacraft:cephalaspis_bucket.name"},
            "minecraft:icon": {"textures": {"default": "mazacraft_cephalaspis_bucket"}},
            "minecraft:max_stack_size": 1,
            "mazacraft:creature_bucket": {"entity": "mazacraft:cephalaspis"},
        }}}


def musk():
    """The puff of sour musk a hard-pressed Pneumodesmus gives off."""
    return {"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "mazacraft:millipede_musk",
                        "basic_render_parameters": {"material": "particles_alpha",
                                                    "texture": "textures/particle/particles"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 14},
            "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_sphere": {"radius": 0.25, "direction": "outwards"},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "1.0 + variable.particle_random_1 * 0.8"},
            "minecraft:particle_initial_speed": "0.6 + variable.particle_random_2 * 0.6",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.35, 0], "linear_drag_coefficient": 2},
            "minecraft:particle_appearance_billboard": {
                "size": ["0.1 + variable.particle_age * 0.12", "0.1 + variable.particle_age * 0.12"],
                "facing_camera_mode": "lookat_xyz",
                "uv": {"texture_width": 128, "texture_height": 128,
                       "flipbook": {"base_UV": [56, 0], "size_UV": [8, 8], "step_UV": [-8, 0], "frames_per_second": 6,
                                    "max_frame": 8, "stretch_to_lifetime": True}}},
            "minecraft:particle_appearance_tinting": {"color": [0.78, 0.74, 0.3, 0.75]},
            "minecraft:particle_appearance_lighting": {},
        }}}


SOUNDS = {
    "mazacraft:pneumodesmus": {"volume": 0.5, "pitch": [1.5, 1.8], "events": {
        "step": "mob.silverfish.step", "hurt": "mob.armadillo.hurt_reduced", "death": "mob.silverfish.kill"}},
    "mazacraft:cephalaspis": {"volume": 0.8, "pitch": [0.9, 1.1], "events": {
        "hurt": "mob.cod.hurt", "death": "mob.cod.death", "flop": "mob.cod.flop"}},
}

NAMES = {
    "entity.mazacraft:pneumodesmus.name": "Pneumodesmus",
    "item.spawn_egg.entity.mazacraft:pneumodesmus.name": "Pneumodesmus Spawn Egg",
    "entity.mazacraft:cephalaspis.name": "Cephalaspis",
    "item.spawn_egg.entity.mazacraft:cephalaspis.name": "Cephalaspis Spawn Egg",
    "item.mazacraft:cephalaspis_bucket.name": "Bucket of Cephalaspis",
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

    models = {"pneumodesmus": pneumodesmus_model, "cephalaspis": cephalaspis_model}
    anims = {"pneumodesmus": pneumodesmus_animations(), "cephalaspis": cephalaspis_animations()}
    ctrls, cls = controllers(), clients()
    entities = {"pneumodesmus": pneumodesmus_entity(), "cephalaspis": cephalaspis_entity()}
    for name, make in models.items():
        geo, atlas = make()
        dump(RP, f"models/entity/{name}.geo.json", geo)
        image(f"textures/entity/mazacraft/{name}.png", atlas.w, atlas.h, atlas.px)
        dump(RP, f"animations/{name}.animation.json", anims[name])
        dump(RP, f"animation_controllers/{name}.animation_controllers.json", ctrls[name])
        dump(RP, f"entity/{name}.entity.json", cls[name])
        dump(BP, f"entities/{name}.json", entities[name])
    for rel, table in loot_tables().items():
        dump(BP, f"loot_tables/{rel}", table)

    textures = json.loads((RP / "textures/item_texture.json").read_text())
    w, h, px = bucket_icon()
    dump(BP, "items/cephalaspis_bucket.json", bucket_item())
    image("textures/items/mazacraft_cephalaspis_bucket.png", w, h, px)
    textures["texture_data"]["mazacraft_cephalaspis_bucket"] = {"textures": "textures/items/mazacraft_cephalaspis_bucket"}
    dump(RP, "textures/item_texture.json", textures)

    dump(RP, "particles/millipede_musk.json", musk())

    sounds = json.loads((RP / "sounds.json").read_text())
    sounds["entity_sounds"]["entities"].update(SOUNDS)
    dump(RP, "sounds.json", sounds)

    lang = RP / "texts/en_US.lang"
    lines = [l for l in lang.read_text().splitlines() if l.split("=")[0] not in NAMES]
    lang.write_text("\n".join(lines + [f"{k}={v}" for k, v in NAMES.items()]) + "\n")
