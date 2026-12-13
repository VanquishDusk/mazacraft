// The Copper Cooking Pot.
//
// Fill it with a water bucket, drop in three ingredients and set it over heat
// (a lit campfire, fire, lava, magma or a lit furnace). It bubbles for about
// eight seconds and turns into three servings of stew; scoop them out with
// bowls. Three ingredients that don't make a recipe turn into Mystery Mush.
// An empty bucket scoops the water back out and returns any ingredients.
//
// The block's states hold what is in it (mazacraft:contents), how full it is
// (mazacraft:servings) and how far along the stew is (mazacraft:progress).
// The list of ingredients is kept in a world dynamic property per pot.

import { GameMode, ItemStack, MolangVariableMap, system, world } from "@minecraft/server";
import { COLORS, INGREDIENTS, MUSH, RECIPES } from "./recipes.js";

export const POT = "mazacraft:cooking_pot";
const COOK_STEPS = 16; // ticks of the pot (every 10 game ticks): 8 seconds
const MAX_INGREDIENTS = 3;
const SURFACE_Y = [0, 3.5 / 16, 5.5 / 16, 7.5 / 16];

// Containers that come back when you pour them in.
const RETURNS = {
  "minecraft:milk_bucket": "minecraft:bucket",
  "minecraft:honey_bottle": "minecraft:glass_bottle",
};

const HEAT = new Set([
  "minecraft:fire",
  "minecraft:soul_fire",
  "minecraft:lava",
  "minecraft:flowing_lava",
  "minecraft:magma",
  "minecraft:lit_furnace",
  "minecraft:lit_smoker",
  "minecraft:lit_blast_furnace",
]);

// ------------------------------------------------------------------ helpers
function key(block) {
  return `mazacraft:pot:${block.dimension.id}:${block.x},${block.y},${block.z}`;
}

/** @returns {string[]} */
export function ingredients(block) {
  try {
    const raw = world.getDynamicProperty(key(block));
    return typeof raw === "string" ? JSON.parse(raw) : [];
  } catch (e) {
    return [];
  }
}

function setIngredients(block, list) {
  world.setDynamicProperty(key(block), list.length ? JSON.stringify(list) : undefined);
}

function state(block, name) {
  return block.permutation.getState(/** @type {any} */ (name));
}

function setStates(block, states) {
  let p = block.permutation;
  for (const [k, v] of Object.entries(states)) p = p.withState(/** @type {any} */ (k), v);
  block.setPermutation(p);
}

export function isHot(block) {
  const below = block.below();
  if (!below) return false;
  const id = below.typeId;
  if (id === "minecraft:campfire" || id === "minecraft:soul_campfire") {
    try {
      return !below.permutation.getState("extinguished");
    } catch (e) {
      return true;
    }
  }
  return HEAT.has(id);
}

/** Which dish three ingredients make, or MUSH. Order doesn't matter. */
export function dishFor(list) {
  if (list.length !== 3) return MUSH;
  const orders = [
    [0, 1, 2],
    [0, 2, 1],
    [1, 0, 2],
    [1, 2, 0],
    [2, 0, 1],
    [2, 1, 0],
  ];
  for (const [dish, needs] of Object.entries(RECIPES)) {
    if (orders.some((o) => needs.every((options, i) => options.includes(list[o[i]])))) return dish;
  }
  return MUSH;
}

function colorOf(contents) {
  const c = COLORS[contents] ?? COLORS.broth;
  return { red: c[0], green: c[1], blue: c[2] };
}

function surface(block) {
  const s = state(block, "mazacraft:servings");
  return { x: block.x + 0.5, y: block.y + SURFACE_Y[Math.max(1, Math.min(3, Number(s)))], z: block.z + 0.5 };
}

function bubbles(block, contents, count) {
  try {
    const m = new MolangVariableMap();
    m.setFloat("variable.count", count);
    const c = colorOf(contents);
    if (contents === "rainbow_stew") {
      const h = Math.random();
      c.red = 0.6 + 0.4 * Math.abs(Math.sin(h * 6.28));
      c.green = 0.6 + 0.4 * Math.abs(Math.sin(h * 6.28 + 2.1));
      c.blue = 0.6 + 0.4 * Math.abs(Math.sin(h * 6.28 + 4.2));
    }
    m.setColorRGB("variable.color", c);
    block.dimension.spawnParticle("mazacraft:pot_bubble", surface(block), m);
  } catch (e) {
    // Not loaded.
  }
}

function steam(block, count) {
  try {
    const m = new MolangVariableMap();
    m.setFloat("variable.count", count);
    const at = surface(block);
    block.dimension.spawnParticle("mazacraft:pot_steam", { x: at.x, y: at.y + 0.1, z: at.z }, m);
  } catch (e) {
    // Not loaded.
  }
}

function sound(block, id, volume = 1, pitch = 1) {
  try {
    block.dimension.playSound(id, { x: block.x + 0.5, y: block.y + 0.5, z: block.z + 0.5 }, { volume, pitch });
  } catch (e) {
    // Not loaded.
  }
}

function drop(block, id, amount = 1) {
  try {
    block.dimension.spawnItem(new ItemStack(id, amount), { x: block.x + 0.5, y: block.y + 0.8, z: block.z + 0.5 });
  } catch (e) {
    // Not loaded.
  }
}

// ------------------------------------------------------------------ the player's hand
function creative(player) {
  try {
    return player.getGameMode() === GameMode.Creative;
  } catch (e) {
    return false;
  }
}

/** Use up one of the held item, and hand back `back` (an item id) if given. */
function useHeld(player, back) {
  if (creative(player)) return;
  const inv = player.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  const slot = player.selectedSlotIndex;
  const item = inv.getItem(slot);
  if (!item) return;
  if (item.amount > 1) {
    item.amount -= 1;
    inv.setItem(slot, item);
    if (back) give(player, back);
  } else {
    inv.setItem(slot, back ? new ItemStack(back, 1) : undefined);
  }
}

function give(player, id, amount = 1) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  const left = inv ? inv.addItem(new ItemStack(id, amount)) : new ItemStack(id, amount);
  if (left) {
    try {
      player.dimension.spawnItem(left, player.location);
    } catch (e) {
      // Not loaded.
    }
  }
}

function held(player) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  return inv?.getItem(player.selectedSlotIndex);
}

// ------------------------------------------------------------------ actions
function interact(block, player) {
  const contents = String(state(block, "mazacraft:contents"));
  const item = held(player);
  const id = item?.typeId ?? "";
  const list = ingredients(block);

  if (contents === "empty") {
    if (id === "minecraft:water_bucket") {
      setStates(block, { "mazacraft:contents": "water", "mazacraft:servings": 3, "mazacraft:progress": 0 });
      setIngredients(block, []);
      useHeld(player, "minecraft:bucket");
      sound(block, "bucket.empty_water");
      bubbles(block, "water", 6);
    }
    return;
  }

  if (contents === "water" || contents === "broth") {
    if (id === "minecraft:bucket") {
      // Scoop it all back out: the water, and whatever went in.
      for (const ing of list) drop(block, ing);
      setIngredients(block, []);
      setStates(block, { "mazacraft:contents": "empty", "mazacraft:servings": 0, "mazacraft:progress": 0 });
      useHeld(player, "minecraft:water_bucket");
      sound(block, "bucket.fill_water");
      return;
    }
    if (INGREDIENTS.has(id) && list.length < MAX_INGREDIENTS) {
      list.push(id);
      setIngredients(block, list);
      setStates(block, { "mazacraft:contents": "broth", "mazacraft:progress": 0 });
      useHeld(player, RETURNS[id]);
      sound(block, "cauldron.adddye", 0.8, 0.9 + list.length * 0.1);
      sound(block, "random.splash", 0.25, 1.4);
      bubbles(block, "broth", 8);
      return;
    }
    // Anything else: a little stir.
    bubbles(block, contents, 3);
    return;
  }

  // A finished dish (or the mush).
  const servings = Number(state(block, "mazacraft:servings"));
  if (id === "minecraft:bowl" && servings > 0) {
    useHeld(player, undefined);
    give(player, `mazacraft:${contents}`);
    sound(block, "cauldron.takewater", 1, 1.1);
    sound(block, "random.pop", 0.4, 1.4);
    if (contents !== MUSH) {
      try {
        block.dimension.spawnEntity("minecraft:xp_orb", { x: block.x + 0.5, y: block.y + 1, z: block.z + 0.5 });
      } catch (e) {
        // Not loaded.
      }
    }
    if (servings <= 1) setStates(block, { "mazacraft:contents": "empty", "mazacraft:servings": 0, "mazacraft:progress": 0 });
    else setStates(block, { "mazacraft:servings": servings - 1 });
    return;
  }
  steam(block, 3);
}

function tick(block) {
  const contents = String(state(block, "mazacraft:contents"));
  if (contents === "empty") return;
  const hot = isHot(block);

  if (contents === "water" || contents === "broth") {
    if (!hot) return;
    const list = ingredients(block);
    if (list.length < MAX_INGREDIENTS) {
      // Simmering, waiting for the rest.
      if (Math.random() < 0.5) bubbles(block, contents, 2);
      if (Math.random() < 0.15) steam(block, 1);
      return;
    }
    const progress = Number(state(block, "mazacraft:progress")) + 1;
    bubbles(block, "broth", 3 + Math.floor(progress / 3));
    if (progress % 2 === 0) steam(block, 1 + Math.floor(progress / 6));
    if (progress % 4 === 1) sound(block, "bubble.pop", 0.5, 0.8 + Math.random() * 0.4);
    if (progress < COOK_STEPS) {
      setStates(block, { "mazacraft:progress": progress });
      return;
    }
    // Done.
    const dish = dishFor(list);
    setIngredients(block, []);
    setStates(block, {
      "mazacraft:contents": dish,
      "mazacraft:servings": dish === MUSH ? 2 : 3,
      "mazacraft:progress": 0,
    });
    if (dish === MUSH) {
      sound(block, "random.fizz", 0.6, 0.7);
      sound(block, "mob.slime.small", 0.6, 0.6);
    } else {
      sound(block, "random.orb", 0.5, 0.7);
      sound(block, "bubble.up", 0.8, 1);
    }
    bubbles(block, dish, 14);
    steam(block, 8);
    return;
  }

  // A dish keeps steaming while it's on the heat.
  if (hot) {
    if (Math.random() < 0.4) steam(block, 1);
    if (Math.random() < 0.3) bubbles(block, contents, 1);
  } else if (Math.random() < 0.08) {
    steam(block, 1);
  }
}

function broken(block, permutation) {
  // Ingredients spill out; a finished stew is lost with the pot.
  const contents = String(permutation.getState(/** @type {any} */ ("mazacraft:contents")));
  if (contents === "water" || contents === "broth") {
    for (const ing of ingredients(block)) drop(block, ing);
  }
  setIngredients(block, []);
}

// ------------------------------------------------------------------ hooks
system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
  blockComponentRegistry.registerCustomComponent("mazacraft:cooking_pot", {
    onPlayerInteract({ block, player }) {
      if (player) interact(block, player);
    },
    onTick({ block }) {
      tick(block);
    },
    onPlace({ block, previousBlock }) {
      if (previousBlock?.type?.id !== POT) setIngredients(block, []);
    },
    onBreak({ block, brokenBlockPermutation }) {
      broken(block, brokenBlockPermutation);
    },
  });
});
