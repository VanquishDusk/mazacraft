// The Hay Golem: a farmhand built from a hay bale and a carved pumpkin (or a
// jack o'lantern). It looks after the farm around the spot where it was
// built:
//   * harvests ripe wheat, carrots, potatoes, beetroot, nether wart, sweet
//     berries, cocoa, and pumpkins/melons grown from a stem, and replants;
//   * plants seeds on empty farmland (matching the crop next to it);
//   * puts spare seeds in a composter, takes the bone meal out when it's
//     ready, and uses it on young crops;
//   * picks up crops and seeds lying around;
//   * brings the harvest to the nearest chest or barrel (or leaves it in a
//     pile at its home spot when there is none).
// Right-click it with wheat or a hay bale to heal it, or with seeds, carrots,
// potatoes, nether wart or bone meal to hand them over.

import { GameMode, system, world } from "@minecraft/server";
import {
  ban,
  bits,
  blacklisted,
  brain,
  center,
  CONTAINERS,
  count,
  deposit,
  dropPile,
  findBlocks,
  flat,
  give,
  HAY,
  isLeashed,
  key,
  looseItems,
  nearest,
  particle,
  pickUp,
  randInt,
  register,
  rest,
  setAction,
  setHome,
  sound,
  spare,
  startJob,
  state,
  take,
  total,
  v3,
  withState,
  runJob,
} from "./common.js";

const RANGE = 14; // farm radius around home
const SPEED = 0.13;
const HEIGHT = 2;

// Kept back for replanting; everything above this goes to the chest.
export const KEEP = {
  "minecraft:wheat_seeds": 32,
  "minecraft:beetroot_seeds": 32,
  "minecraft:carrot": 16,
  "minecraft:potato": 16,
  "minecraft:nether_wart": 16,
  "minecraft:bone_meal": 64,
};

const CROPS = {
  "minecraft:wheat": { seed: "minecraft:wheat_seeds", ripe: 7 },
  "minecraft:carrots": { seed: "minecraft:carrot", ripe: 7 },
  "minecraft:potatoes": { seed: "minecraft:potato", ripe: 7 },
  "minecraft:beetroot": { seed: "minecraft:beetroot_seeds", ripe: 7 },
};
const SEED_TO_CROP = Object.fromEntries(Object.entries(CROPS).map(([crop, c]) => [c.seed, crop]));
const COMPOST_CHANCE = {
  "minecraft:wheat_seeds": 0.3,
  "minecraft:beetroot_seeds": 0.3,
  "minecraft:pumpkin_seeds": 0.3,
  "minecraft:melon_seeds": 0.3,
  "minecraft:poisonous_potato": 0.65,
};
// Things it picks up off the ground.
const WANTED = new Set([
  ...Object.keys(KEEP),
  "minecraft:wheat",
  "minecraft:beetroot",
  "minecraft:poisonous_potato",
  "minecraft:sweet_berries",
  "minecraft:cocoa_beans",
  "minecraft:melon_slice",
  "minecraft:pumpkin",
  "minecraft:pumpkin_seeds",
  "minecraft:melon_seeds",
]);

const SCAN = [
  ...Object.keys(CROPS),
  "minecraft:nether_wart",
  "minecraft:sweet_berry_bush",
  "minecraft:cocoa",
  "minecraft:pumpkin",
  "minecraft:melon_block",
  "minecraft:farmland",
  "minecraft:soul_sand",
  "minecraft:composter",
  ...CONTAINERS,
];

// ------------------------------------------------------------------ survey
function survey(e, b) {
  const dim = e.dimension;
  const found = { ripe: [], young: [], empty: [], composters: [], chests: [] };
  const blocks = findBlocks(dim, b.home, RANGE, 3, { includeTypes: SCAN });
  for (const blk of blocks) {
    const id = blk.typeId;
    if (CONTAINERS.includes(id)) {
      if (!blacklisted(b, key(blk))) found.chests.push(blk);
      continue;
    }
    if (flat(blk, b.home) > RANGE + 0.5) continue;
    if (blacklisted(b, key(blk))) continue;
    if (CROPS[id]) {
      const g = state(blk, "growth");
      if (g >= CROPS[id].ripe) found.ripe.push(blk);
      else found.young.push(blk);
    } else if (id === "minecraft:nether_wart") {
      if (state(blk, "age") >= 3) found.ripe.push(blk);
    } else if (id === "minecraft:sweet_berry_bush") {
      if (state(blk, "growth") >= 2) found.ripe.push(blk);
    } else if (id === "minecraft:cocoa") {
      if (state(blk, "age") >= 2) found.ripe.push(blk);
    } else if (id === "minecraft:pumpkin" || id === "minecraft:melon_block") {
      if (grownFromStem(blk)) found.ripe.push(blk);
    } else if (id === "minecraft:farmland" || id === "minecraft:soul_sand") {
      const above = blk.above();
      if (above?.isAir) found.empty.push(blk);
    } else if (id === "minecraft:composter") {
      found.composters.push(blk);
    }
  }
  return found;
}

function neighbours(blk) {
  return [blk.north(), blk.south(), blk.east(), blk.west()].filter((n) => n);
}

function grownFromStem(blk) {
  const stem = blk.typeId === "minecraft:pumpkin" ? "minecraft:pumpkin_stem" : "minecraft:melon_stem";
  return neighbours(blk).some((n) => n.typeId === stem);
}

// Which crop to plant on this farmland: whatever grows next to it, if we
// have the seeds; otherwise anything we have.
function cropFor(b, farmland) {
  if (farmland.typeId === "minecraft:soul_sand") {
    const wartNear = neighbours(farmland).some((n) => n.above()?.typeId === "minecraft:nether_wart");
    return wartNear && count(b, "minecraft:nether_wart") > 0 ? "minecraft:nether_wart" : undefined;
  }
  const votes = {};
  for (const n of neighbours(farmland)) {
    const crop = n.above()?.typeId;
    if (CROPS[crop]) votes[crop] = (votes[crop] ?? 0) + 1;
  }
  const ranked = Object.keys(votes).sort((a, c) => votes[c] - votes[a]);
  for (const crop of ranked) if (count(b, CROPS[crop].seed) > 0) return crop;
  for (const seed of ["minecraft:wheat_seeds", "minecraft:carrot", "minecraft:potato", "minecraft:beetroot_seeds"]) {
    if (count(b, seed) > 0) return SEED_TO_CROP[seed];
  }
  return undefined;
}

// ------------------------------------------------------------------ work
function harvest(e, b, blk) {
  const dim = e.dimension;
  const id = blk.typeId;
  const at = v3(blk.x + 0.5, blk.y + 0.4, blk.z + 0.5);
  const crop = CROPS[id];
  if (crop) {
    if (state(blk, "growth") < crop.ripe) return;
    if (id === "minecraft:wheat") {
      give(e, b, "minecraft:wheat", 1);
      give(e, b, "minecraft:wheat_seeds", randInt(1, 3));
    } else if (id === "minecraft:beetroot") {
      give(e, b, "minecraft:beetroot", 1);
      give(e, b, "minecraft:beetroot_seeds", randInt(1, 3));
    } else {
      give(e, b, crop.seed, randInt(2, 5));
      if (id === "minecraft:potatoes" && Math.random() < 0.02) give(e, b, "minecraft:poisonous_potato", 1);
    }
    // Replant with one of the seeds.
    if (take(e, b, crop.seed, 1)) withState(blk, "growth", 0);
    else blk.setType("minecraft:air");
    bits(dim, "mazacraft:hay_bits", at, 10, 0.2);
    sound(dim, "dig.grass", at, 0.8, 1.1);
  } else if (id === "minecraft:nether_wart") {
    give(e, b, "minecraft:nether_wart", randInt(2, 4));
    if (take(e, b, "minecraft:nether_wart", 1)) withState(blk, "age", 0);
    else blk.setType("minecraft:air");
    bits(dim, "mazacraft:hay_bits", at, 8, 0.2);
    sound(dim, "dig.grass", at, 0.8, 0.8);
  } else if (id === "minecraft:sweet_berry_bush") {
    const g = state(blk, "growth");
    if (g < 2) return;
    give(e, b, "minecraft:sweet_berries", g >= 3 ? randInt(2, 3) : randInt(1, 2));
    withState(blk, "growth", 1);
    sound(dim, "block.sweet_berry_bush.pick", at, 1, 1);
  } else if (id === "minecraft:cocoa") {
    give(e, b, "minecraft:cocoa_beans", randInt(2, 3));
    withState(blk, "age", 0);
    sound(dim, "dig.wood", at, 0.7, 1.3);
  } else if (id === "minecraft:pumpkin" || id === "minecraft:melon_block") {
    if (id === "minecraft:pumpkin") give(e, b, "minecraft:pumpkin", 1);
    else give(e, b, "minecraft:melon_slice", randInt(3, 7));
    blk.setType("minecraft:air");
    bits(dim, id === "minecraft:pumpkin" ? "mazacraft:pumpkin_bits" : "mazacraft:grass_bits", at, 16, 0.35);
    sound(dim, "dig.wood", at, 1, 0.9);
  }
}

function plant(e, b, farmland) {
  const above = farmland.above();
  if (!above?.isAir) return;
  const crop = cropFor(b, farmland);
  if (!crop) return;
  const seed = crop === "minecraft:nether_wart" ? crop : CROPS[crop].seed;
  if (!take(e, b, seed, 1)) return;
  above.setType(crop);
  sound(e.dimension, "use.grass", center(above), 0.7, 1.2);
  bits(e.dimension, "mazacraft:dirt_bits", v3(above.x + 0.5, above.y + 0.05, above.z + 0.5), 5, 0.2);
}

function fertilize(e, b, blk) {
  const g = state(blk, "growth");
  if (g === undefined || g >= 7) return;
  if (!take(e, b, "minecraft:bone_meal", 1)) return;
  withState(blk, "growth", Math.min(7, g + randInt(2, 5)));
  particle(e.dimension, "minecraft:crop_growth_emitter", v3(blk.x + 0.5, blk.y + 0.3, blk.z + 0.5));
  sound(e.dimension, "item.bone_meal.use", center(blk), 0.8, 1);
}

function compost(e, b, comp) {
  const dim = e.dimension;
  let level = state(comp, "composter_fill_level") ?? 8;
  let filled = false;
  for (const [id, n] of Object.entries(spare(b, KEEP))) {
    const chance = COMPOST_CHANCE[id];
    if (!chance) continue;
    let used = 0;
    while (used < n && level < 7) {
      used++;
      if (Math.random() < chance) {
        level++;
        filled = true;
      }
    }
    take(e, b, id, used);
    if (level >= 7) break;
  }
  withState(comp, "composter_fill_level", level);
  sound(dim, filled ? "block.composter.fill_success" : "block.composter.fill", center(comp), 1, 1);
  particle(dim, "minecraft:crop_growth_emitter", v3(comp.x + 0.5, comp.y + 0.8, comp.z + 0.5));
  if (level >= 7) {
    // Ready a second later, like a real composter.
    system.runTimeout(() => {
      try {
        if (comp.typeId === "minecraft:composter" && state(comp, "composter_fill_level") === 7) {
          withState(comp, "composter_fill_level", 8);
          sound(dim, "block.composter.ready", center(comp), 1, 1);
        }
      } catch (err) {
        // Unloaded.
      }
    }, 20);
  }
}

function collectBoneMeal(e, b, comp) {
  if (state(comp, "composter_fill_level") !== 8) return;
  withState(comp, "composter_fill_level", 0);
  give(e, b, "minecraft:bone_meal", 1);
  sound(e.dimension, "block.composter.empty", center(comp), 1, 1);
}

function compostable(b) {
  for (const id of Object.keys(spare(b, KEEP))) if (COMPOST_CHANCE[id]) return true;
  return false;
}

// What goes to the chest: everything above KEEP, but spare seeds go to the
// composter first when there is one.
function harvestToStore(b, hasComposter) {
  const out = spare(b, KEEP);
  if (hasComposter) for (const id of Object.keys(COMPOST_CHANCE)) delete out[id];
  return out;
}

function store(e, b, chest, hasComposter) {
  const before = total(harvestToStore(b, hasComposter));
  deposit(e, b, chest, harvestToStore(b, hasComposter));
  // Full chest: look for another one for a while.
  if (total(harvestToStore(b, hasComposter)) === before) ban(b, key(chest), 2400);
}

// ------------------------------------------------------------------ brain
function think(e, b) {
  const dim = e.dimension;
  const pos = e.location;

  if (isLeashed(e)) {
    b.wasLeashed = true;
    rest(e, b, true);
    return;
  }
  if (b.wasLeashed) {
    // Moved somewhere new on a lead: that's its new farm.
    b.wasLeashed = false;
    setHome(e, b, pos);
  }

  const farm = survey(e, b);
  const hasComposter = farm.composters.length > 0;
  const toStore = harvestToStore(b, hasComposter);
  const chest = nearest(farm.chests, pos);
  const job = (goal, extra) => ({ goal, key: goal ? key(goal) : undefined, ...extra });

  // 1. Hands full: take it to the chest.
  if (total(toStore) >= 48 && chest) {
    return startJob(e, b, job(center(chest), { reach: 2, act: () => store(e, b, chest, hasComposter) }));
  }
  // 2. Ripe crops.
  const ripe = nearest(farm.ripe, pos);
  if (ripe) return startJob(e, b, job(center(ripe), { act: () => harvest(e, b, ripe) }));
  // 3. Empty farmland.
  const plantable = farm.empty.filter((f) => cropFor(b, f));
  const spot = nearest(plantable, pos);
  if (spot) return startJob(e, b, job(center(spot), { duration: 12, hitAt: 6, act: () => plant(e, b, spot) }));
  // 4. Bone meal waiting in a composter.
  const ready = farm.composters.filter((c) => state(c, "composter_fill_level") === 8);
  if (ready.length && count(b, "minecraft:bone_meal") < 64) {
    const c = nearest(ready, pos);
    return startJob(e, b, job(center(c), { reach: 1.8, act: () => collectBoneMeal(e, b, c) }));
  }
  // 5. Spare seeds into the composter.
  const open = farm.composters.filter((c) => (state(c, "composter_fill_level") ?? 8) < 7);
  if (open.length && compostable(b)) {
    const c = nearest(open, pos);
    return startJob(e, b, job(center(c), { reach: 1.8, duration: 20, hitAt: 10, act: () => compost(e, b, c) }));
  }
  // 6. Bone meal on young crops.
  if (count(b, "minecraft:bone_meal") > 0 && farm.young.length) {
    const young = nearest(farm.young, pos);
    return startJob(e, b, job(center(young), { act: () => fertilize(e, b, young) }));
  }
  // 7. Crops lying around.
  const loose = nearest(looseItems(dim, b.home, RANGE + 2, (id) => WANTED.has(id)), pos);
  if (loose) {
    return startJob(e, b, {
      goal: () => (loose.isValid ? loose.location : undefined),
      key: `item${loose.id}`,
      reach: 1.2,
      duration: 4,
      hitAt: 1,
      act: () => pickUp(e, b, loose),
    });
  }
  // 8. Store the rest of the harvest.
  if (total(toStore) > 0) {
    if (chest) {
      return startJob(e, b, job(center(chest), { reach: 2, act: () => store(e, b, chest, hasComposter) }));
    }
    if (total(toStore) >= 16) {
      return startJob(e, b, { goal: b.home, reach: 1.2, act: () => dropPile(e, b, b.home, harvestToStore(b, false)) });
    }
  }
  // Nothing to do: wander near home, now and then wave at a passing player.
  b.idle++;
  if (flat(pos, b.home) > 6) {
    return startJob(e, b, { goal: b.home, reach: 2, duration: 1, hitAt: 99 });
  }
  rest(e, b, true);
  if (b.idle % 12 === 0 && Math.random() < 0.25) {
    const p = dim.getPlayers({ location: pos, maxDistance: 7 })[0];
    if (p) {
      startJob(e, b, { here: true, goal: pos, action: "wave", duration: 30, hitAt: 99 });
      b.job.during = (t) => t === 1 && face(e, p.location);
    }
  }
}

function face(e, loc) {
  try {
    e.teleport(e.location, { facingLocation: v3(loc.x, e.location.y + 1.6, loc.z) });
  } catch (err) {
    // Gone.
  }
}

register(HAY, (e, b) => {
  if (b.job) return runJob(e, b, SPEED, HEIGHT);
  if (--b.think > 0) return;
  b.think = 10;
  think(e, b);
});

// ------------------------------------------------------------------ players
const HEAL = { "minecraft:wheat": 4, "minecraft:hay_block": 24 };

world.beforeEvents.playerInteractWithEntity.subscribe((event) => {
  const { player, target, itemStack } = event;
  if (target?.typeId !== HAY || !itemStack) return;
  const id = itemStack.typeId;
  if (!HEAL[id] && !(id in KEEP)) return;
  event.cancel = true;
  system.run(() => {
    if (!player.isValid || !target.isValid) return;
    const b = brain(target);
    const inv = player.getComponent("minecraft:inventory")?.container;
    const slot = player.selectedSlotIndex;
    const held = inv?.getItem(slot);
    if (!held || held.typeId !== id) return;
    const creative = player.getGameMode() === GameMode.Creative;
    if (HEAL[id]) {
      const health = target.getComponent("minecraft:health");
      if (!health || health.currentValue >= health.effectiveMax) return;
      health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + HEAL[id]));
      particle(target.dimension, "minecraft:villager_happy", v3(target.location.x, target.location.y + 1.6, target.location.z));
      sound(target.dimension, "dig.grass", target.location, 0.8, 1.2);
      if (!creative) {
        if (held.amount > 1) {
          held.amount--;
          inv.setItem(slot, held);
        } else inv.setItem(slot, undefined);
      }
      return;
    }
    // Seeds and bone meal: the whole stack goes to the golem.
    give(target, b, id, held.amount);
    if (!creative) inv.setItem(slot, undefined);
    sound(target.dimension, "random.pop", target.location, 0.6, 1.2);
    particle(target.dimension, "minecraft:villager_happy", v3(target.location.x, target.location.y + 1.8, target.location.z));
    if (!b.job) {
      startJob(target, b, { here: true, goal: target.location, action: "wave", duration: 24, hitAt: 99 });
    }
  });
});

// ------------------------------------------------------------------ building
// A hay bale with a carved pumpkin or jack o'lantern placed on top.
world.afterEvents.playerPlaceBlock.subscribe(({ block, player }) => {
  const id = block.typeId;
  if (id !== "minecraft:carved_pumpkin" && id !== "minecraft:lit_pumpkin") return;
  const base = block.below();
  if (base?.typeId !== "minecraft:hay_block") return;
  const dim = block.dimension;
  const at = v3(base.x + 0.5, base.y, base.z + 0.5);
  block.setType("minecraft:air");
  base.setType("minecraft:air");
  bits(dim, "mazacraft:hay_bits", v3(at.x, at.y + 0.5, at.z), 30, 0.45);
  bits(dim, "mazacraft:pumpkin_bits", v3(at.x, at.y + 1.5, at.z), 24, 0.45);
  sound(dim, "dig.grass", at, 1, 0.9);
  sound(dim, "dig.wood", at, 1, 0.8);
  sound(dim, "random.pop", at, 0.8, 0.7);
  try {
    const golem = dim.spawnEntity(HAY, at);
    golem.setProperty("mazacraft:lit", id === "minecraft:lit_pumpkin");
    golem.teleport(at, { facingLocation: v3(player.location.x, at.y + 1.6, player.location.z) });
    setHome(golem, brain(golem), at);
    particle(dim, "minecraft:villager_happy", v3(at.x, at.y + 2.2, at.z));
  } catch (err) {
    // Couldn't spawn here.
  }
});

