// The Dirt Golem: a groundskeeper built from two dirt blocks stacked on
// their own with a sapling planted on top (the sapling keeps growing on its
// back). It looks after the land around the spot where it was built:
//   * tills dirt and grass next to the farm into farmland, as far as the
//     water reaches (4 blocks, like real hydration), and re-tills farmland
//     that got trampled back into dirt;
//   * collects saplings lying around and plants them out on open ground away
//     from the farm, spaced apart so they can grow into trees;
//   * every few minutes burrows into the ground and comes back up with
//     something it dug up: bone meal, seeds, clay, flint, nuggets, saplings,
//     and very rarely an emerald or a sniffer egg;
//   * hands seeds, crops and bone meal to the nearest Hay Golem, and brings
//     anything else to a chest or barrel (or leaves it at its home spot).
// Right-click it with bone meal or dirt to heal it, or with a sapling to give
// it saplings to plant.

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
  DIRT,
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
  passable,
  pickUp,
  randInt,
  register,
  rest,
  runJob,
  setHome,
  sound,
  standY,
  startJob,
  take,
  total,
  v3,
} from "./common.js";
import { KEEP as HAY_KEEP } from "./hay_golem.js";

const RANGE = 10; // trees, treasure, items
const TILL_RANGE = 16; // farm work only follows existing farmland and water
const SPEED = 0.11;
const HEIGHT = 2;

export const SAPLINGS = [
  "minecraft:oak_sapling",
  "minecraft:spruce_sapling",
  "minecraft:birch_sapling",
  "minecraft:jungle_sapling",
  "minecraft:acacia_sapling",
  "minecraft:dark_oak_sapling",
  "minecraft:cherry_sapling",
  "minecraft:pale_oak_sapling",
];
const DIRTS = ["minecraft:dirt", "minecraft:coarse_dirt", "minecraft:dirt_with_roots"];
const TILLABLE = ["minecraft:dirt", "minecraft:grass_block"];
const SOIL = new Set([
  "minecraft:grass_block",
  "minecraft:dirt",
  "minecraft:coarse_dirt",
  "minecraft:podzol",
  "minecraft:dirt_with_roots",
  "minecraft:moss_block",
]);
const WATER = ["minecraft:water", "minecraft:flowing_water"];
// Things the Hay Golem uses; the Dirt Golem passes these on.
const FOR_HAY = new Set(Object.keys(HAY_KEEP));

// What it digs up (weight, item, min, max).
const FINDS = [
  [30, "minecraft:bone_meal", 2, 4],
  [14, "minecraft:wheat_seeds", 2, 5],
  [6, "minecraft:beetroot_seeds", 1, 3],
  [6, "minecraft:potato", 1, 2],
  [6, "minecraft:carrot", 1, 2],
  [4, "minecraft:pumpkin_seeds", 1, 2],
  [4, "minecraft:melon_seeds", 1, 2],
  [3, "minecraft:oak_sapling", 1, 1],
  [2, "minecraft:birch_sapling", 1, 1],
  [2, "minecraft:spruce_sapling", 1, 1],
  [6, "minecraft:clay_ball", 2, 4],
  [5, "minecraft:flint", 1, 2],
  [5, "minecraft:bone", 1, 2],
  [4, "minecraft:stick", 2, 4],
  [2, "minecraft:brown_mushroom", 1, 1],
  [2, "minecraft:red_mushroom", 1, 1],
  [3, "minecraft:sweet_berries", 1, 3],
  [2, "minecraft:glow_berries", 1, 2],
  [3, "minecraft:gold_nugget", 2, 6],
  [3, "minecraft:iron_nugget", 3, 8],
  [1, "minecraft:raw_iron", 1, 1],
  [1, "minecraft:emerald", 1, 1],
  [1, "minecraft:torchflower_seeds", 1, 1],
  [1, "minecraft:pitcher_pod", 1, 1],
  [0.3, "minecraft:sniffer_egg", 1, 1],
];
const RARE = new Set(["minecraft:emerald", "minecraft:sniffer_egg", "minecraft:raw_iron", "minecraft:torchflower_seeds", "minecraft:pitcher_pod"]);

function rollFind() {
  let sum = 0;
  for (const f of FINDS) sum += f[0];
  let r = Math.random() * sum;
  for (const [w, id, lo, hi] of FINDS) {
    r -= w;
    if (r <= 0) return [id, randInt(lo, hi)];
  }
  return ["minecraft:bone_meal", 2];
}

// ------------------------------------------------------------------ soil
function survey(e, b) {
  const dim = e.dimension;
  const blocks = findBlocks(dim, b.home, TILL_RANGE + 4, 2, { includeTypes: ["minecraft:farmland", ...WATER, ...CONTAINERS] });
  const farmland = [];
  const water = new Set();
  const chests = [];
  for (const blk of blocks) {
    if (WATER.includes(blk.typeId)) water.add(`${blk.x},${blk.y},${blk.z}`);
    else if (blk.typeId === "minecraft:farmland") farmland.push(blk);
    else if (!blacklisted(b, key(blk))) chests.push(blk);
  }
  return { farmland, water, chests };
}

function hydrated(water, x, y, z) {
  for (let dy = 0; dy <= 1; dy++) {
    for (let dx = -4; dx <= 4; dx++) {
      for (let dz = -4; dz <= 4; dz++) if (water.has(`${x + dx},${y + dy},${z + dz}`)) return true;
    }
  }
  return false;
}

// Dirt or grass right next to the farm that water would keep wet.
function tillSpots(b, land) {
  const seen = new Set();
  const spots = [];
  for (const f of land.farmland) {
    for (const n of [f.north(), f.south(), f.east(), f.west()]) {
      if (!n || !TILLABLE.includes(n.typeId)) continue;
      const k = key(n);
      if (seen.has(k) || blacklisted(b, k)) continue;
      seen.add(k);
      if (flat(n, b.home) > TILL_RANGE + 0.5) continue;
      if (!n.above()?.isAir) continue;
      if (!hydrated(land.water, n.x, n.y, n.z)) continue;
      spots.push(n);
    }
  }
  return spots;
}

function till(e, blk) {
  if (!TILLABLE.includes(blk.typeId) || !blk.above()?.isAir) return;
  const grass = blk.typeId === "minecraft:grass_block";
  blk.setType("minecraft:farmland");
  const top = v3(blk.x + 0.5, blk.y + 1, blk.z + 0.5);
  bits(e.dimension, grass ? "mazacraft:grass_bits" : "mazacraft:dirt_bits", top, 10, 0.3);
  sound(e.dimension, grass ? "use.grass" : "use.gravel", top, 1, 1);
}

// ------------------------------------------------------------------ trees
// A random open spot for a sapling: soil with room to grow, away from the
// farm and other trees.
function treeSpot(e, b, land) {
  const dim = e.dimension;
  for (let i = 0; i < 3; i++) {
    const a = Math.random() * Math.PI * 2;
    const r = 4 + Math.random() * (RANGE - 4);
    const x = Math.floor(b.home.x + Math.cos(a) * r);
    const z = Math.floor(b.home.z + Math.sin(a) * r);
    const y = standY(dim, x + 0.5, z + 0.5, b.home.y + 2, 1);
    if (y === undefined || Math.abs(y - b.home.y) > 4) continue;
    const fy = Math.floor(y);
    const ground = dim.getBlock(v3(x, fy - 1, z));
    if (!ground || !SOIL.has(ground.typeId)) continue;
    let ok = true;
    for (let h = 0; h < 4 && ok; h++) ok = !!dim.getBlock(v3(x, fy + h, z))?.isAir;
    if (!ok) continue;
    if (land.farmland.some((f) => Math.abs(f.x - x) <= 3 && Math.abs(f.z - z) <= 3)) continue;
    // Keep trees apart.
    for (let dx = -3; dx <= 3 && ok; dx++) {
      for (let dz = -3; dz <= 3 && ok; dz++) {
        for (let dy = 0; dy <= 1 && ok; dy++) {
          const id = dim.getBlock(v3(x + dx, fy + dy, z + dz))?.typeId ?? "";
          if (id.endsWith("_sapling") || id.endsWith("_log") || id.endsWith("_wood")) ok = false;
        }
      }
    }
    if (ok) return dim.getBlock(v3(x, fy, z));
  }
  return undefined;
}

function plantSapling(e, b, spot) {
  if (!spot?.isAir) return;
  const ground = spot.below();
  if (!ground || !SOIL.has(ground.typeId)) return;
  const sapling = SAPLINGS.find((s) => count(b, s) > 0);
  if (!sapling || !take(e, b, sapling, 1)) return;
  spot.setType(sapling);
  sound(e.dimension, "use.grass", center(spot), 1, 1);
  particle(e.dimension, "minecraft:villager_happy", v3(spot.x + 0.5, spot.y + 0.5, spot.z + 0.5));
}

// ------------------------------------------------------------------ brain
function nearestHayGolem(e, b) {
  return nearest(
    e.dimension.getEntities({ type: HAY, location: b.home, maxDistance: 24 }),
    e.location
  );
}

function forHay(b) {
  const out = {};
  for (const [id, n] of Object.entries(b.stash)) if (FOR_HAY.has(id)) out[id] = n;
  return out;
}
function forChest(b) {
  const out = {};
  for (const [id, n] of Object.entries(b.stash)) if (!SAPLINGS.includes(id)) out[id] = n;
  return out;
}

function handToHay(e, b, hay) {
  if (!hay?.isValid) return;
  const hb = brain(hay);
  for (const [id, n] of Object.entries(forHay(b))) {
    const got = take(e, b, id, n);
    give(hay, hb, id, got);
  }
  sound(e.dimension, "random.pop", hay.location, 0.7, 1.1);
  particle(e.dimension, "minecraft:villager_happy", v3(hay.location.x, hay.location.y + 2.1, hay.location.z));
  if (!hb.job) startJob(hay, hb, { here: true, goal: hay.location, action: "wave", duration: 24, hitAt: 99 });
}

function burrow(e, b) {
  const dim = e.dimension;
  const pos = e.location;
  const ground = dim.getBlock(v3(pos.x, pos.y - 0.5, pos.z));
  if (!ground || !SOIL.has(ground.typeId)) return false;
  startJob(e, b, {
    here: true,
    goal: pos,
    action: "burrow",
    duration: 130,
    hitAt: 112,
    during: (t) => {
      const feet = v3(pos.x, pos.y + 0.1, pos.z);
      if (t < 100 && t % 6 === 0) {
        bits(dim, ground.typeId === "minecraft:grass_block" && t < 30 ? "mazacraft:grass_bits" : "mazacraft:dirt_bits", feet, 6, 0.5);
        if (t % 12 === 0) sound(dim, "dig.gravel", feet, 0.6, 0.8 + Math.random() * 0.3);
      }
    },
    act: () => {
      const [id, n] = rollFind();
      give(e, b, id, n);
      const top = v3(pos.x, pos.y + 0.6, pos.z);
      bits(dim, "mazacraft:dirt_bits", top, 30, 0.6);
      bits(dim, "mazacraft:grass_bits", top, 12, 0.6);
      sound(dim, "random.pop", top, 1, 0.7);
      if (RARE.has(id)) {
        particle(dim, "minecraft:villager_happy", v3(pos.x, pos.y + 1.4, pos.z));
        sound(dim, "random.orb", top, 0.8, 1.2);
      }
    },
  });
  return true;
}

function think(e, b) {
  const dim = e.dimension;
  const pos = e.location;
  const now = system.currentTick;
  b.nextBurrow ??= now + randInt(600, 2400);

  if (isLeashed(e)) {
    b.wasLeashed = true;
    rest(e, b, true);
    return;
  }
  if (b.wasLeashed) {
    b.wasLeashed = false;
    setHome(e, b, pos);
  }

  const land = survey(e, b);

  // 1. Seeds and bone meal for a Hay Golem.
  if (total(forHay(b)) >= 4 || (total(forHay(b)) > 0 && b.idle > 6)) {
    const hay = nearestHayGolem(e, b);
    if (hay) {
      return startJob(e, b, {
        goal: () => (hay.isValid ? hay.location : undefined),
        key: `golem${hay.id}`,
        reach: 2.2,
        act: () => handToHay(e, b, hay),
      });
    }
  }
  // 2. Till soil next to the farm.
  const spot = nearest(tillSpots(b, land), pos);
  if (spot) {
    return startJob(e, b, { goal: center(spot), key: key(spot), reach: 1.7, duration: 20, hitAt: 12, act: () => till(e, spot) });
  }
  // 3. Plant saplings.
  if (SAPLINGS.some((s) => count(b, s) > 0)) {
    const tree = treeSpot(e, b, land);
    if (tree) {
      return startJob(e, b, { goal: center(tree), key: key(tree), reach: 1.6, act: () => plantSapling(e, b, tree) });
    }
  }
  // 4. Saplings and seeds lying around.
  const loose = nearest(
    looseItems(dim, b.home, RANGE + 4, (id) => SAPLINGS.includes(id) || FOR_HAY.has(id)),
    pos
  );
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
  // 5. Treasure to the chest (or home pile).
  const keep = forChest(b);
  const noHay = !nearestHayGolem(e, b);
  for (const id of Object.keys(keep)) if (FOR_HAY.has(id) && !noHay) delete keep[id];
  if (total(keep) > 0 && (total(keep) >= 8 || b.idle > 20)) {
    const chest = nearest(land.chests, pos);
    if (chest) {
      return startJob(e, b, {
        goal: center(chest),
        key: key(chest),
        reach: 2,
        act: () => {
          const before = total(forChest(b));
          deposit(e, b, chest, keep);
          if (total(forChest(b)) === before) ban(b, key(chest), 2400);
        },
      });
    }
    return startJob(e, b, { goal: b.home, reach: 1.2, act: () => dropPile(e, b, b.home, keep) });
  }
  // 6. Burrow for treasure now and then.
  if (now >= b.nextBurrow && flat(pos, b.home) < RANGE) {
    b.nextBurrow = now + randInt(2400, 4800);
    if (burrow(e, b)) return;
  }
  // Idle: amble around home.
  b.idle++;
  if (flat(pos, b.home) > 6) return startJob(e, b, { goal: b.home, reach: 2, duration: 1, hitAt: 99 });
  rest(e, b, true);
}

register(DIRT, (e, b) => {
  if (b.job) return runJob(e, b, SPEED, HEIGHT);
  if (--b.think > 0) return;
  b.think = 10;
  think(e, b);
});

// ------------------------------------------------------------------ players
const HEAL = { "minecraft:bone_meal": 6, "minecraft:dirt": 4 };

world.beforeEvents.playerInteractWithEntity.subscribe((event) => {
  const { player, target, itemStack } = event;
  if (target?.typeId !== DIRT || !itemStack) return;
  const id = itemStack.typeId;
  if (!HEAL[id] && !SAPLINGS.includes(id)) return;
  event.cancel = true;
  system.run(() => {
    if (!player.isValid || !target.isValid) return;
    const b = brain(target);
    const inv = player.getComponent("minecraft:inventory")?.container;
    const slot = player.selectedSlotIndex;
    const held = inv?.getItem(slot);
    if (!held || held.typeId !== id) return;
    const creative = player.getGameMode() === GameMode.Creative;
    const head = v3(target.location.x, target.location.y + 1.3, target.location.z);
    if (HEAL[id]) {
      const health = target.getComponent("minecraft:health");
      if (!health || health.currentValue >= health.effectiveMax) return;
      health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + HEAL[id]));
      particle(target.dimension, "minecraft:villager_happy", head);
      sound(target.dimension, "dig.gravel", target.location, 0.8, 1.2);
      if (!creative) {
        if (held.amount > 1) {
          held.amount--;
          inv.setItem(slot, held);
        } else inv.setItem(slot, undefined);
      }
      return;
    }
    give(target, b, id, held.amount);
    if (!creative) inv.setItem(slot, undefined);
    particle(target.dimension, "minecraft:villager_happy", head);
    sound(target.dimension, "random.pop", target.location, 0.6, 1.1);
  });
});

// ------------------------------------------------------------------ building
// Two dirt blocks stacked on their own with a sapling planted on top.
function standsAlone(blk) {
  return [blk.north(), blk.south(), blk.east(), blk.west()].every((n) => n && (passable(n) || n.isLiquid));
}

world.afterEvents.playerPlaceBlock.subscribe(({ block, player }) => {
  const sprout = SAPLINGS.indexOf(block.typeId);
  if (sprout < 0) return;
  const top = block.below();
  const bottom = top?.below();
  if (!top || !bottom || !DIRTS.includes(top.typeId) || !DIRTS.includes(bottom.typeId)) return;
  if (!standsAlone(top) || !standsAlone(bottom)) return;
  const dim = block.dimension;
  const at = v3(bottom.x + 0.5, bottom.y, bottom.z + 0.5);
  block.setType("minecraft:air");
  top.setType("minecraft:air");
  bottom.setType("minecraft:air");
  bits(dim, "mazacraft:dirt_bits", v3(at.x, at.y + 1, at.z), 40, 0.5);
  bits(dim, "mazacraft:grass_bits", v3(at.x, at.y + 2, at.z), 14, 0.4);
  sound(dim, "dig.gravel", at, 1, 0.8);
  sound(dim, "break.dirt_with_roots", at, 1, 0.9);
  sound(dim, "random.pop", at, 0.8, 0.7);
  try {
    const golem = dim.spawnEntity(DIRT, at);
    golem.setProperty("mazacraft:sprout", sprout);
    golem.teleport(at, { facingLocation: v3(player.location.x, at.y + 1, player.location.z) });
    setHome(golem, brain(golem), at);
    particle(dim, "minecraft:villager_happy", v3(at.x, at.y + 1.6, at.z));
  } catch (err) {
    // Couldn't spawn here.
  }
});
