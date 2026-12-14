"""Prototaxites wood (V26): planks and a full set built from them (stairs,
slab, fence, fence gate, door, trapdoor), wooden-tier tools, and recipes.

Textures are vanilla's own oak textures recoloured to the pale grey-tan of
the Prototaxites trunk (see recolour_vanilla() below, run by hand against a
copy of the vanilla resource pack; the PNGs it makes are committed). Every
pixel of vanilla's pattern is kept; tool handles keep vanilla's stick colours.

Shapes are worked out in world terms (x east, z south, block pixels -8..8,
0..16 up) and mirrored in x for the models, since block models mirror x
(+x in a model is west in the world). Collision and selection boxes stay in
world terms.
"""

import json

NS = "mazacraft"
WOOD = "prototaxites"
PLANKS = f"{NS}:{WOOD}_planks"
STAIRS = f"{NS}:{WOOD}_stairs"
SLAB = f"{NS}:{WOOD}_slab"
FENCE = f"{NS}:{WOOD}_fence"
GATE = f"{NS}:{WOOD}_fence_gate"
DOOR = f"{NS}:{WOOD}_door"
TRAPDOOR = f"{NS}:{WOOD}_trapdoor"
TOOLS = ("sword", "pickaxe", "axe", "shovel", "hoe")
LOG = f"{NS}:prototaxites"

DIRS = ["north", "east", "south", "west"]
CORNERS = ["none", "inner_left", "inner_right", "outer_left", "outer_right"]
FORMAT = "1.26.20"


# ------------------------------------------------------------------ shapes
def rot(box, d):
    """Turn a box drawn facing north to face direction d (clockwise seen
    from above: north -> east -> south -> west)."""
    x0, y0, z0, x1, y1, z1 = box
    for _ in range(DIRS.index(d)):
        # (x, z) -> (-z, x)
        x0, z0, x1, z1 = -z1, x0, -z0, x1
    return (min(x0, x1), y0, min(z0, z1), max(x0, x1), y1, max(z0, z1))


def flip_y(box):
    x0, y0, z0, x1, y1, z1 = box
    return (x0, 16 - y1, z0, x1, 16 - y0, z1)


def cube(box):
    """A model cube for a world box (mirrored in x), each face textured as
    the same slice of a whole block, like vanilla's planks shapes."""
    x0, y0, z0, x1, y1, z1 = box
    x0, x1 = -x1, -x0
    w, h, d = x1 - x0, y1 - y0, z1 - z0
    v = 16 - y1
    return {"origin": [x0, y0, z0], "size": [w, h, d], "uv": {
        "north": {"uv": [8 - x1, v], "uv_size": [w, h]},
        "south": {"uv": [x0 + 8, v], "uv_size": [w, h]},
        "east": {"uv": [8 - z1, v], "uv_size": [d, h]},
        "west": {"uv": [z0 + 8, v], "uv_size": [d, h]},
        "up": {"uv": [x0 + 8, z0 + 8], "uv_size": [w, d]},
        "down": {"uv": [x0 + 8, z0 + 8], "uv_size": [w, d]},
    }}


def bbox(box):
    x0, y0, z0, x1, y1, z1 = box
    return {"origin": [x0, y0, z0], "size": [x1 - x0, y1 - y0, z1 - z0]}


def hull(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), min(b[2] for b in boxes),
            max(b[3] for b in boxes), max(b[4] for b in boxes), max(b[5] for b in boxes))


def geo(identifier, bones):
    return {"format_version": "1.21.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": 16, "texture_height": 16},
        "bones": [{"name": n, "pivot": [0, 0, 0], "cubes": [cube(b) for b in boxes]} for n, boxes in bones]}]}


def stair_boxes(d, corner, half):
    """Stairs facing d: the tall step on the d side (you climb walking
    towards d). Left and right are as seen looking towards d."""
    base = (-8, 0, -8, 8, 8, 8)
    back = (-8, 8, -8, 8, 16, 0)
    step = {
        "none": [back],
        "outer_left": [(-8, 8, -8, 0, 16, 0)],
        "outer_right": [(0, 8, -8, 8, 16, 0)],
        "inner_left": [back, (-8, 8, 0, 0, 16, 8)],
        "inner_right": [back, (0, 8, 0, 8, 16, 8)],
    }[corner]
    boxes = [rot(b, d) for b in [base] + step]
    return [flip_y(b) for b in boxes] if half == "top" else boxes


FENCE_POST = (-2, 0, -2, 2, 16, 2)
FENCE_ARM = [(-1, 6, -8, 1, 9, -2), (-1, 12, -8, 1, 15, -2)]


def gate_boxes(d, is_open):
    posts = [(-8, 5, -1, -6, 16, 1), (6, 5, -1, 8, 16, 1)]
    if is_open:
        # The leaves swing away from you, folded against the posts.
        leaves = [(-8, 6, -7, -6, 9, -1), (-8, 12, -7, -6, 15, -1), (-8, 9, -7, -6, 12, -5),
                  (6, 6, -7, 8, 9, -1), (6, 12, -7, 8, 15, -1), (6, 9, -7, 8, 12, -5)]
    else:
        leaves = [(-6, 6, -1, 6, 9, 1), (-6, 12, -1, 6, 15, 1), (-2, 9, -1, 2, 12, 1)]
    return [rot(b, d) for b in posts + leaves]


def door_box(d, is_open):
    # Facing d (the way you faced placing it): shut, it stands at the edge
    # nearest you; open, it swings to the edge on its hinge side.
    return rot((-8, 0, -8, -5, 16, 8) if is_open else (-8, 0, 5, 8, 16, 8), d)


def trapdoor_box(d, half, is_open):
    if is_open:
        return rot((-8, 0, -8, 8, 16, -5), d)
    return (-8, 13, -8, 8, 16, 8) if half == "top" else (-8, 0, -8, 8, 3, 8)


# ------------------------------------------------------------------ blocks
def q(**states):
    parts = []
    for k, v in states.items():
        name = k.replace("__", ":")
        val = f"'{v}'" if isinstance(v, str) else ("true" if v is True else "false" if v is False else v)
        parts.append(f"q.block_state('{name}') == {val}")
    return " && ".join(parts)


def mats(texture, render="opaque"):
    return {"*": {"texture": texture, "render_method": render}}


PLANK_TEX = f"{NS}_{WOOD}_planks"


def common(seconds=2.0, explosion=3):
    return {
        "minecraft:destructible_by_mining": {"seconds_to_destroy": seconds},
        "minecraft:destructible_by_explosion": {"explosion_resistance": explosion},
        "minecraft:flammable": {"catch_chance_modifier": 5, "destroy_chance_modifier": 20},
        "minecraft:map_color": "#B4A68C",
        "minecraft:tags": ["minecraft:is_axe_item_destructible", f"{NS}:{WOOD}_wood"],
    }


def block(identifier, components, group, states=None, traits=None, permutations=None, category="construction"):
    desc = {"identifier": identifier, "menu_category": {"category": category, "group": group}}
    if states:
        desc["states"] = states
    if traits:
        desc["traits"] = traits
    b = {"format_version": FORMAT, "minecraft:block": {"description": desc, "components": components}}
    if permutations:
        b["minecraft:block"]["permutations"] = permutations
    return b


def planks_block():
    return block(PLANKS, {**common(), "minecraft:geometry": "minecraft:geometry.full_block",
                          "minecraft:material_instances": mats(PLANK_TEX)},
                 "minecraft:itemGroup.name.planks")


def stairs_block():
    bones, perms = [], []
    for d in DIRS:
        for c in CORNERS:
            for h in ("bottom", "top"):
                boxes = stair_boxes(d, c, h)
                bones.append((f"{d}_{c}_{h}", boxes))
                perms.append({"condition": q(minecraft__cardinal_direction=d, minecraft__corner=c, minecraft__vertical_half=h),
                              "components": {"minecraft:collision_box": [bbox(b) for b in boxes]}})
    vis = {n: q(minecraft__cardinal_direction=n.split("_")[0], minecraft__corner=n.split("_", 1)[1].rsplit("_", 1)[0],
                minecraft__vertical_half=n.rsplit("_", 1)[1]) for n, _ in bones}
    comps = {**common(), "minecraft:geometry": {"identifier": f"geometry.{NS}.{WOOD}_stairs", "bone_visibility": vis},
             "minecraft:material_instances": mats(PLANK_TEX), "minecraft:light_dampening": 0,
             "minecraft:support": {"shape": "stair"}}
    traits = {"minecraft:placement_direction": {"enabled_states": ["minecraft:corner_and_cardinal_direction"],
                                                "blocks_to_corner_with": [{"name": STAIRS}]},
              "minecraft:placement_position": {"enabled_states": ["minecraft:vertical_half"]}}
    return (block(STAIRS, comps, "minecraft:itemGroup.name.stairs", traits=traits, permutations=perms),
            geo(f"geometry.{NS}.{WOOD}_stairs", bones))


def slab_block():
    shapes = {"bottom": (-8, 0, -8, 8, 8, 8), "top": (-8, 8, -8, 8, 16, 8), "double": (-8, 0, -8, 8, 16, 8)}
    vis = {"bottom": f"!q.block_state('{NS}:double') && q.block_state('minecraft:vertical_half') == 'bottom'",
           "top": f"!q.block_state('{NS}:double') && q.block_state('minecraft:vertical_half') == 'top'",
           "double": f"q.block_state('{NS}:double')"}
    perms = []
    for h in ("bottom", "top"):
        box = bbox(shapes[h])
        perms.append({"condition": f"{vis[h]}", "components": {
            "minecraft:collision_box": box, "minecraft:selection_box": box}})
    perms.append({"condition": vis["double"], "components": {
        "minecraft:collision_box": True, "minecraft:selection_box": True, "minecraft:light_dampening": 15}})
    comps = {**common(), "minecraft:geometry": {"identifier": f"geometry.{NS}.{WOOD}_slab", "bone_visibility": vis},
             "minecraft:material_instances": mats(PLANK_TEX), "minecraft:light_dampening": 0}
    traits = {"minecraft:placement_position": {"enabled_states": ["minecraft:vertical_half"]}}
    return (block(SLAB, comps, "minecraft:itemGroup.name.slab", states={f"{NS}:double": [False, True]},
                  traits=traits, permutations=perms),
            geo(f"geometry.{NS}.{WOOD}_slab", [(k, [v]) for k, v in shapes.items()]))


def fence_block():
    bones = [("post", [FENCE_POST])] + [(d, [rot(a, d) for a in FENCE_ARM]) for d in DIRS]
    vis = {"post": "true", **{d: f"q.block_state('minecraft:connection_{d}')" for d in DIRS}}
    perms = []
    for mask in range(16):
        on = [d for i, d in enumerate(DIRS) if mask >> i & 1]
        boxes = [(-2, 0, -2, 2, 24, 2)] + [rot((-2, 0, -8, 2, 24, -2), d) for d in on]
        sel = [(-2, 0, -2, 2, 16, 2)] + [rot((-2, 0, -8, 2, 16, -2), d) for d in on]
        cond = " && ".join(f"{'' if d in on else '!'}q.block_state('minecraft:connection_{d}')" for d in DIRS)
        perms.append({"condition": cond, "components": {"minecraft:collision_box": [bbox(b) for b in boxes],
                                                        "minecraft:selection_box": bbox(hull(sel))}})
    comps = {**common(), "minecraft:geometry": {"identifier": f"geometry.{NS}.{WOOD}_fence", "bone_visibility": vis},
             "minecraft:material_instances": mats(PLANK_TEX), "minecraft:light_dampening": 0,
             "minecraft:support": {"shape": "fence"},
             "minecraft:connection_rule": {"accepts_connections_from": "all"}}
    traits = {"minecraft:connection": {"enabled_states": ["minecraft:cardinal_connections"]}}
    return (block(FENCE, comps, "minecraft:itemGroup.name.fence", traits=traits, permutations=perms),
            geo(f"geometry.{NS}.{WOOD}_fence", bones))


def gate_block():
    bones, perms = [], []
    for d in DIRS:
        for o in (False, True):
            boxes = gate_boxes(d, o)
            name = f"{d}_{'open' if o else 'shut'}"
            bones.append((name, boxes))
            cond = q(minecraft__cardinal_direction=d, **{f"{NS}__open": o})
            sides = ["east", "west"] if d in ("north", "south") else ["north", "south"]
            c = {"minecraft:selection_box": bbox(hull(boxes) if o else rot((-8, 0, -1, 8, 16, 1), d)),
                 "minecraft:connection_rule": {"accepts_connections_from": "only_fences", "enabled_directions": sides},
                 "minecraft:collision_box": False if o else bbox(rot((-8, 0, -2, 8, 24, 2), d))}
            perms.append({"condition": cond, "components": c})
    vis = {n: q(minecraft__cardinal_direction=n.split("_")[0], **{f"{NS}__open": n.endswith("open")}) for n, _ in bones}
    comps = {**common(), "minecraft:geometry": {"identifier": f"geometry.{NS}.{WOOD}_fence_gate", "bone_visibility": vis},
             "minecraft:material_instances": mats(PLANK_TEX), "minecraft:light_dampening": 0,
             f"{NS}:openable": {}}
    traits = {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"]}}
    return (block(GATE, comps, "minecraft:itemGroup.name.fenceGate", states={f"{NS}:open": [False, True]},
                  traits=traits, permutations=perms),
            geo(f"geometry.{NS}.{WOOD}_fence_gate", bones))


def door_block():
    bones, perms = [], []
    for d in DIRS:
        for o in (False, True):
            box = door_box(d, o)
            bones.append((f"{d}_{'open' if o else 'shut'}", [box]))
            perms.append({"condition": q(minecraft__cardinal_direction=d, **{f"{NS}__open": o}),
                          "components": {"minecraft:collision_box": bbox(box), "minecraft:selection_box": bbox(box)}})
    for part, tex in ((0, "lower"), (1, "upper")):
        c = {"minecraft:material_instances": mats(f"{NS}_{WOOD}_door_{tex}", "alpha_test")}
        if part == 1:
            c["minecraft:loot"] = "loot_tables/empty.json"   # one door from the two halves
        perms.append({"condition": f"q.block_state('minecraft:multi_block_part') == {part}", "components": c})
    vis = {n: q(minecraft__cardinal_direction=n.split("_")[0], **{f"{NS}__open": n.endswith("open")}) for n, _ in bones}
    comps = {**common(3.0), "minecraft:geometry": {"identifier": f"geometry.{NS}.{WOOD}_door", "bone_visibility": vis},
             "minecraft:material_instances": mats(f"{NS}_{WOOD}_door_lower", "alpha_test"),
             "minecraft:light_dampening": 0, f"{NS}:openable": {}}
    traits = {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"]},
              "minecraft:multi_block": {"enabled_states": ["minecraft:multi_block_part"], "parts": 2, "direction": "up"}}
    return (block(DOOR, comps, "minecraft:itemGroup.name.door", states={f"{NS}:open": [False, True]},
                  traits=traits, permutations=perms),
            geo(f"geometry.{NS}.{WOOD}_door", bones))


def trapdoor_block():
    bones = [("shut_bottom", [trapdoor_box("north", "bottom", False)]),
             ("shut_top", [trapdoor_box("north", "top", False)])]
    bones += [(f"open_{d}", [trapdoor_box(d, "bottom", True)]) for d in DIRS]
    vis = {"shut_bottom": f"!q.block_state('{NS}:open') && q.block_state('minecraft:vertical_half') == 'bottom'",
           "shut_top": f"!q.block_state('{NS}:open') && q.block_state('minecraft:vertical_half') == 'top'",
           **{f"open_{d}": f"q.block_state('{NS}:open') && q.block_state('minecraft:cardinal_direction') == '{d}'"
              for d in DIRS}}
    perms = []
    for name, boxes in bones:
        b = bbox(boxes[0])
        perms.append({"condition": vis[name], "components": {"minecraft:collision_box": b, "minecraft:selection_box": b}})
    comps = {**common(3.0), "minecraft:geometry": {"identifier": f"geometry.{NS}.{WOOD}_trapdoor", "bone_visibility": vis},
             "minecraft:material_instances": mats(f"{NS}_{WOOD}_trapdoor", "alpha_test"),
             "minecraft:light_dampening": 0, f"{NS}:openable": {}}
    traits = {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"]},
              "minecraft:placement_position": {"enabled_states": ["minecraft:vertical_half"]}}
    return (block(TRAPDOOR, comps, "minecraft:itemGroup.name.trapdoor", states={f"{NS}:open": [False, True]},
                  traits=traits, permutations=perms),
            geo(f"geometry.{NS}.{WOOD}_trapdoor", bones))


def door_item():
    """The door's own item, so it shows vanilla's flat door icon."""
    return {"format_version": "1.26.30", "minecraft:item": {
        "description": {"identifier": DOOR, "menu_category": {"category": "construction",
                                                              "group": "minecraft:itemGroup.name.door"}},
        "components": {
            "minecraft:icon": {"textures": {"default": f"{NS}_{WOOD}_door"}},
            "minecraft:block_placer": {"block": DOOR, "replace_block_item": True},
            "minecraft:max_stack_size": 64,
        }}}


# ------------------------------------------------------------------- tools
# Wooden tier, like vanilla's wooden tools: 59 uses, mining speed 2.
TOOL_DIG = {
    "pickaxe": "q.any_tag('minecraft:is_pickaxe_item_destructible', 'stone', 'metal', 'rail')",
    "axe": "q.any_tag('minecraft:is_axe_item_destructible', 'wood', 'log', 'pumpkin', 'plant')",
    "shovel": "q.any_tag('minecraft:is_shovel_item_destructible', 'dirt', 'sand', 'gravel', 'grass', 'snow')",
    "hoe": "q.any_tag('minecraft:is_hoe_item_destructible', 'plant', 'crop')",
    "sword": "q.any_tag('minecraft:is_sword_item_destructible')",
}
TOOL_DAMAGE = {"sword": 4, "axe": 3, "pickaxe": 2, "shovel": 1, "hoe": 1}
TOOL_GROUP = {t: f"minecraft:itemGroup.name.{t}" for t in TOOLS}


def tool_item(t):
    dig = [{"block": {"tags": TOOL_DIG[t]}, "speed": 2}]
    if t == "axe":
        dig.append({"block": {"tags": f"q.any_tag('{NS}:{WOOD}_wood')"}, "speed": 2})
    return {"format_version": "1.26.30", "minecraft:item": {
        "description": {"identifier": f"{NS}:{WOOD}_{t}",
                        "menu_category": {"category": "equipment", "group": TOOL_GROUP[t]}},
        "components": {
            "minecraft:icon": {"textures": {"default": f"{NS}_{WOOD}_{t}"}},
            "minecraft:max_stack_size": 1,
            "minecraft:hand_equipped": True,
            "minecraft:damage": {"value": TOOL_DAMAGE[t]},
            "minecraft:durability": {"max_durability": 59},
            "minecraft:digger": {"use_efficiency": True, "destroy_speeds": dig},
            "minecraft:enchantable": {"slot": t, "value": 15},
            "minecraft:repairable": {"repair_items": [{"items": [PLANKS], "repair_amount": 15}]},
            "minecraft:fuel": {"duration": 10},
            "minecraft:tags": {"tags": ["minecraft:wooden_tier", "minecraft:is_tool", f"minecraft:is_{t}"]},
            f"{NS}:wood_tool": {},
        }}}


# ----------------------------------------------------------------- recipes
def shaped(name, pattern, key, result, count=1):
    return {"format_version": "1.21.90", "minecraft:recipe_shaped": {
        "description": {"identifier": f"{NS}:{name}"}, "tags": ["crafting_table"],
        "pattern": pattern, "key": {k: {"item": v} for k, v in key.items()},
        "result": {"item": result, "count": count}}}


def recipes():
    P, S = PLANKS, "minecraft:stick"
    r = {
        f"{WOOD}_planks": {"format_version": "1.21.90", "minecraft:recipe_shapeless": {
            "description": {"identifier": f"{NS}:{WOOD}_planks"}, "tags": ["crafting_table"],
            "ingredients": [{"item": LOG}], "result": {"item": P, "count": 4}}},
        f"{WOOD}_sticks": shaped(f"{WOOD}_sticks", ["#", "#"], {"#": P}, S, 4),
        f"{WOOD}_crafting_table": shaped(f"{WOOD}_crafting_table", ["##", "##"], {"#": P}, "minecraft:crafting_table"),
        f"{WOOD}_chest": shaped(f"{WOOD}_chest", ["###", "# #", "###"], {"#": P}, "minecraft:chest"),
        f"{WOOD}_bowl": shaped(f"{WOOD}_bowl", ["# #", " # "], {"#": P}, "minecraft:bowl", 4),
        f"{WOOD}_slab": shaped(f"{WOOD}_slab", ["###"], {"#": P}, SLAB, 6),
        f"{WOOD}_stairs": shaped(f"{WOOD}_stairs", ["#  ", "## ", "###"], {"#": P}, STAIRS, 4),
        f"{WOOD}_fence": shaped(f"{WOOD}_fence", ["#|#", "#|#"], {"#": P, "|": S}, FENCE, 3),
        f"{WOOD}_fence_gate": shaped(f"{WOOD}_fence_gate", ["|#|", "|#|"], {"#": P, "|": S}, GATE),
        f"{WOOD}_door": shaped(f"{WOOD}_door", ["##", "##", "##"], {"#": P}, DOOR, 3),
        f"{WOOD}_trapdoor": shaped(f"{WOOD}_trapdoor", ["###", "###"], {"#": P}, TRAPDOOR, 2),
        f"{WOOD}_sword": shaped(f"{WOOD}_sword", ["#", "#", "|"], {"#": P, "|": S}, f"{NS}:{WOOD}_sword"),
        f"{WOOD}_pickaxe": shaped(f"{WOOD}_pickaxe", ["###", " | ", " | "], {"#": P, "|": S}, f"{NS}:{WOOD}_pickaxe"),
        f"{WOOD}_axe": shaped(f"{WOOD}_axe", ["##", "#|", " |"], {"#": P, "|": S}, f"{NS}:{WOOD}_axe"),
        f"{WOOD}_shovel": shaped(f"{WOOD}_shovel", ["#", "|", "|"], {"#": P, "|": S}, f"{NS}:{WOOD}_shovel"),
        f"{WOOD}_hoe": shaped(f"{WOOD}_hoe", ["##", " |", " |"], {"#": P, "|": S}, f"{NS}:{WOOD}_hoe"),
    }
    return r


NAMES = {
    f"tile.{PLANKS}.name": "Prototaxites Planks",
    f"tile.{STAIRS}.name": "Prototaxites Stairs",
    f"tile.{SLAB}.name": "Prototaxites Slab",
    f"tile.{FENCE}.name": "Prototaxites Fence",
    f"tile.{GATE}.name": "Prototaxites Fence Gate",
    f"tile.{DOOR}.name": "Prototaxites Door",
    f"item.{DOOR}.name": "Prototaxites Door",
    f"tile.{TRAPDOOR}.name": "Prototaxites Trapdoor",
    **{f"item.{NS}:{WOOD}_{t}.name": f"Prototaxites {t.title()}" for t in TOOLS},
}

SOUNDS = {i: {"sound": "wood"} for i in (PLANKS, STAIRS, SLAB, FENCE, GATE, DOOR, TRAPDOOR)}


def write_all(BP, RP):
    def dump(root, rel, obj):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2) + "\n")

    dump(BP, f"blocks/{WOOD}_planks.block.json", planks_block())
    for name, make in (("stairs", stairs_block), ("slab", slab_block), ("fence", fence_block),
                       ("fence_gate", gate_block), ("door", door_block), ("trapdoor", trapdoor_block)):
        b, g = make()
        dump(BP, f"blocks/{WOOD}_{name}.block.json", b)
        dump(RP, f"models/blocks/{WOOD}_{name}.geo.json", g)
    dump(BP, f"items/{WOOD}_door.json", door_item())
    for t in TOOLS:
        dump(BP, f"items/{WOOD}_{t}.json", tool_item(t))
    for name, r in recipes().items():
        dump(BP, f"recipes/{name}.json", r)

    terrain = json.loads((RP / "textures/terrain_texture.json").read_text())
    for t in ("planks", "door_lower", "door_upper", "trapdoor"):
        terrain["texture_data"][f"{NS}_{WOOD}_{t}"] = {"textures": f"textures/blocks/mazacraft/{WOOD}_{t}"}
    dump(RP, "textures/terrain_texture.json", terrain)
    items = json.loads((RP / "textures/item_texture.json").read_text())
    for t in TOOLS + ("door",):
        items["texture_data"][f"{NS}_{WOOD}_{t}"] = {"textures": f"textures/items/mazacraft/{WOOD}_{t}"}
    dump(RP, "textures/item_texture.json", items)

    blocks = json.loads((RP / "blocks.json").read_text())
    blocks.update(SOUNDS)
    dump(RP, "blocks.json", blocks)

    lang = RP / "texts/en_US.lang"
    lines = [l for l in lang.read_text().splitlines() if l.split("=")[0] not in NAMES]
    lang.write_text("\n".join(lines + [f"{k}={v}" for k, v in NAMES.items()]) + "\n")
