// The Lantern Golem (V14): a cave companion, built from two blocks of
// cobbled deepslate stacked on their own with a lantern (or a soul lantern)
// on top. It is tame to whoever built it, and:
//   * follows you like a pet (right-click with an empty hand to make it sit
//     and wait, again to make it follow), and teleports to you if it falls
//     far behind;
//   * carries its light with it: the area round it is lit as it walks (light
//     level 15, or 10 for a soul lantern), so mobs don't spawn near you;
//   * give it torches and, wherever it is dark underground, it plants one on
//     the floor, next to a wall where it can, leaving a trail of torches
//     that leads you back out;
//   * senses ores through the rock: now and then it stops, points at the
//     best ore within a few blocks and sends sparks from its lantern to it.
// Right-click it with coal or charcoal to heal it. No text on screen.

import { GameMode, ItemStack, MolangVariableMap, system, world } from "@minecraft/server";
import { scanBlocks } from "../scan.js";
import { bits, brain, count, face, give, particle, passable, register, setAction, setHome, sound, take, v3 } from "./common.js";

export const LANTERN = "mazacraft:lantern_golem";
const LIGHT = ["minecraft:light_block_15", "minecraft:light_block_10"]; // lantern, soul lantern
const LIGHTS_KEY = "mazacraft:lantern_lights";
const TORCHES = ["minecraft:torch", "minecraft:soul_torch", "minecraft:copper_torch"];
const FUEL = { "minecraft:coal": 8, "minecraft:charcoal": 8 };
const STONE = "minecraft:cobbled_deepslate";

// Blocks that give off a fair bit of light: if one is near, it's not dark here.
export const LIGHT_SOURCES = [
  "minecraft:torch",
  "minecraft:soul_torch",
  "minecraft:copper_torch",
  "minecraft:redstone_torch",
  "minecraft:lantern",
  "minecraft:soul_lantern",
  "minecraft:copper_lantern",
  "minecraft:exposed_copper_lantern",
  "minecraft:weathered_copper_lantern",
  "minecraft:oxidized_copper_lantern",
  "minecraft:waxed_copper_lantern",
  "minecraft:waxed_exposed_copper_lantern",
  "minecraft:waxed_weathered_copper_lantern",
  "minecraft:waxed_oxidized_copper_lantern",
  "minecraft:glowstone",
  "minecraft:sea_lantern",
  "minecraft:shroomlight",
  "minecraft:lit_pumpkin",
  "minecraft:campfire",
  "minecraft:soul_campfire",
  "minecraft:lava",
  "minecraft:flowing_lava",
  "minecraft:fire",
  "minecraft:soul_fire",
  "minecraft:ochre_froglight",
  "minecraft:verdant_froglight",
  "minecraft:pearlescent_froglight",
  "minecraft:end_rod",
  "minecraft:beacon",
  "minecraft:lit_redstone_lamp",
];

// Ores it senses, best first.
export const ORES = [
  ["minecraft:ancient_debris"],
  ["minecraft:diamond_ore", "minecraft:deepslate_diamond_ore"],
  ["minecraft:emerald_ore", "minecraft:deepslate_emerald_ore"],
  ["minecraft:gold_ore", "minecraft:deepslate_gold_ore", "minecraft:nether_gold_ore"],
  ["minecraft:lapis_ore", "minecraft:deepslate_lapis_ore"],
  ["minecraft:redstone_ore", "minecraft:deepslate_redstone_ore", "minecraft:lit_redstone_ore", "minecraft:lit_deepslate_redstone_ore"],
  ["minecraft:iron_ore", "minecraft:deepslate_iron_ore"],
  ["minecraft:copper_ore", "minecraft:deepslate_copper_ore", "minecraft:quartz_ore"],
  ["minecraft:coal_ore", "minecraft:deepslate_coal_ore"],
];
const ORE_RANK = new Map(ORES.flatMap((ids, i) => ids.map((id) => [id, i])));
const ALL_ORES = ORES.flat();

const SENSE_EVERY = 100;
const SENSE_R = 6;
const DARK_R = 6;
const POINT_TICKS = 40;
const PLACE_TICKS = 12;

// Floors a torch can't stand on (or shouldn't).
const NO_TORCH_FLOOR = /(leaves|glass|slab|stairs|fence|wall|ice|carpet|snow_layer|chest|barrel|farmland|path|scaffolding|cactus|magma|campfire|light_block|torch|lantern|door|trapdoor|sign|bed|pane|bars|chain|candle|button|lever|rail|pressure_plate|hopper|piston|composter|cauldron|anvil|bell|sapling|flower)/;

function soul(e) {
  try {
    return e.getProperty("mazacraft:soul") === true;
  } catch (err) {
    return false;
  }
}
function sitting(e) {
  try {
    return e.getProperty("mazacraft:sitting") === true;
  } catch (err) {
    return false;
  }
}
function tamed(e) {
  try {
    return !!e.getComponent("minecraft:is_tamed");
  } catch (err) {
    return false;
  }
}
function lanternAt(e) {
  const l = e.location;
  return v3(l.x, l.y + 1.6, l.z);
}

// ------------------------------------------------------------------ light
// Where each golem's light is, saved so that lights left behind (the world
// was closed, the golem unloaded) are cleaned up later.
/** "dim|x|y|z" -> { dim, x, y, z, golem } (golem: id, or "" once orphaned) */
const lights = new Map();
let lightsDirty = false;
let lightsLoaded = false;

function lightKey(dimId, p) {
  return `${dimId}|${p.x}|${p.y}|${p.z}`;
}
function loadLights() {
  lightsLoaded = true;
  try {
    const raw = world.getDynamicProperty(LIGHTS_KEY);
    if (typeof raw !== "string") return;
    // Every light saved before this load belongs to no golem any more.
    for (const l of JSON.parse(raw)) lights.set(lightKey(l.dim, l), { ...l, golem: "" });
  } catch (err) {
    // Nothing saved.
  }
}
function saveLights() {
  if (!lightsLoaded || !lightsDirty) return;
  lightsDirty = false;
  try {
    world.setDynamicProperty(LIGHTS_KEY, JSON.stringify([...lights.values()].map(({ dim, x, y, z }) => ({ dim, x, y, z }))));
  } catch (err) {
    // Too early.
  }
}

// Take a light block away, if it is still there. false if not loaded.
function unlight(entry) {
  let blk;
  try {
    blk = world.getDimension(entry.dim).getBlock(entry);
  } catch (err) {
    return false;
  }
  if (!blk) return false;
  try {
    if (blk.typeId.startsWith("minecraft:light_block")) blk.setType("minecraft:air");
  } catch (err) {
    return false;
  }
  return true;
}

function dropLight(b) {
  if (!b.light) return;
  const entry = lights.get(b.light);
  b.light = undefined;
  if (!entry) return;
  if (unlight(entry)) lights.delete(lightKey(entry.dim, entry));
  else entry.golem = ""; // clean it up once it's loaded again
  lightsDirty = true;
}

function lightTick(e, b) {
  if (!lightsLoaded) loadLights(); // (lights saved last time are orphans)
  const dim = e.dimension;
  const want = LIGHT[soul(e) ? 1 : 0];
  const l = e.location;
  let spot;
  for (const dy of [1.5, 0.5, 2.3]) {
    const p = v3(Math.floor(l.x), Math.floor(l.y + dy), Math.floor(l.z));
    const k = lightKey(dim.id, p);
    let blk;
    try {
      blk = dim.getBlock(p);
    } catch (err) {
      continue;
    }
    if (!blk) continue;
    if (k === b.light && blk.typeId === want) return; // still lit here
    if (blk.isAir) {
      spot = p;
      break;
    }
  }
  if (!spot) {
    // Under water or squeezed in: keep the old light unless it's left behind.
    const old = b.light && lights.get(b.light);
    if (old && Math.hypot(old.x + 0.5 - l.x, old.z + 0.5 - l.z) > 2.5) dropLight(b);
    return;
  }
  dropLight(b);
  try {
    dim.getBlock(spot).setType(want);
  } catch (err) {
    return;
  }
  const k = lightKey(dim.id, spot);
  lights.set(k, { dim: dim.id, x: spot.x, y: spot.y, z: spot.z, golem: e.id });
  b.light = k;
  lightsDirty = true;
}

// Orphaned lights: take them away once their chunk is loaded.
system.runInterval(() => {
  if (!lightsLoaded) loadLights();
  for (const [k, entry] of [...lights]) {
    if (entry.golem) continue;
    if (unlight(entry)) {
      lights.delete(k);
      lightsDirty = true;
    }
  }
}, 40);
system.runInterval(saveLights, 10);

// ------------------------------------------------------------------ torches
function torchesHeld(b) {
  return TORCHES.reduce((n, id) => n + count(b, id), 0);
}

function isDark(e) {
  const dim = e.dimension;
  const head = lanternAt(e);
  try {
    if (dim.getSkyLightLevel(head) > 0) return false; // open sky (or a window): not a cave
  } catch (err) {
    return false;
  }
  const c = v3(Math.floor(e.location.x), Math.floor(e.location.y), Math.floor(e.location.z));
  const found = scanBlocks(dim, v3(c.x - DARK_R, c.y - 3, c.z - DARK_R), v3(c.x + DARK_R, c.y + 4, c.z + DARK_R), LIGHT_SOURCES);
  return found.length === 0;
}

function solid(blk) {
  return !!blk && !blk.isAir && !blk.isLiquid && !passable(blk);
}

// A floor spot next to the golem for a torch: open, on a solid floor, and
// next to a wall if there is one (out of the way).
function torchSpot(e, owner) {
  const dim = e.dimension;
  const l = e.location;
  const x0 = Math.floor(l.x);
  const y0 = Math.floor(l.y + 0.2);
  const z0 = Math.floor(l.z);
  let best;
  let bestScore = -Infinity;
  for (let dx = -2; dx <= 2; dx++) {
    for (let dz = -2; dz <= 2; dz++) {
      if (!dx && !dz) continue;
      for (const dy of [0, -1, 1]) {
        const p = v3(x0 + dx, y0 + dy, z0 + dz);
        let blk;
        let below;
        try {
          blk = dim.getBlock(p);
          below = blk?.below();
        } catch (err) {
          continue;
        }
        if (!blk || !blk.isAir || !solid(below) || NO_TORCH_FLOOR.test(below.typeId)) continue;
        if (owner && Math.floor(owner.location.x) === p.x && Math.floor(owner.location.z) === p.z) continue;
        let walls = 0;
        for (const n of [blk.north(), blk.south(), blk.east(), blk.west()]) if (solid(n)) walls++;
        const score = walls * 2 - Math.abs(dx) - Math.abs(dz) - Math.abs(dy) * 1.5;
        if (score > bestScore) {
          bestScore = score;
          best = blk;
        }
        break; // one floor per column
      }
    }
  }
  return best;
}

function placeTorch(e, b, owner) {
  const spot = torchSpot(e, owner);
  if (!spot) return false;
  const id = TORCHES.find((t) => count(b, t) > 0);
  if (!id) return false;
  try {
    spot.setType(id);
    try {
      spot.setPermutation(spot.permutation.withState("torch_facing_direction", "top"));
    } catch (err) {
      // Standing is the default anyway.
    }
  } catch (err) {
    return false;
  }
  take(e, b, id, 1);
  face(e, spot.location);
  setAction(e, "place");
  b.actionUntil = system.currentTick + PLACE_TICKS;
  sound(e.dimension, "dig.wood", spot.location, 0.6, 1.3);
  return true;
}

// ------------------------------------------------------------------ ores
function senseOre(e, b) {
  const dim = e.dimension;
  const c = v3(Math.floor(e.location.x), Math.floor(e.location.y + 1), Math.floor(e.location.z));
  const found = scanBlocks(dim, v3(c.x - SENSE_R, c.y - SENSE_R, c.z - SENSE_R), v3(c.x + SENSE_R, c.y + SENSE_R, c.z + SENSE_R), ALL_ORES);
  b.sensed ??= new Map();
  const now = system.currentTick;
  for (const [k, until] of [...b.sensed]) if (until < now) b.sensed.delete(k);
  let best;
  let bestRank = Infinity;
  let bestD = Infinity;
  for (const blk of found) {
    const k = `${blk.x},${blk.y},${blk.z}`;
    if (b.sensed.has(k)) continue;
    const rank = ORE_RANK.get(blk.typeId) ?? 99;
    const d = Math.hypot(blk.x + 0.5 - e.location.x, blk.y + 0.5 - e.location.y - 1, blk.z + 0.5 - e.location.z);
    if (rank < bestRank || (rank === bestRank && d < bestD)) {
      best = blk;
      bestRank = rank;
      bestD = d;
    }
  }
  if (!best) return false;
  // Remember the whole vein so it doesn't keep pointing at the same one.
  for (const blk of found) {
    if (blk.typeId === best.typeId && Math.abs(blk.x - best.x) + Math.abs(blk.y - best.y) + Math.abs(blk.z - best.z) <= 3) {
      b.sensed.set(`${blk.x},${blk.y},${blk.z}`, now + 6000);
    }
  }
  const to = v3(best.x + 0.5, best.y + 0.5, best.z + 0.5);
  face(e, to);
  setAction(e, "point");
  b.actionUntil = now + POINT_TICKS;
  const from = lanternAt(e);
  const d = Math.hypot(to.x - from.x, to.y - from.y, to.z - from.z) || 1;
  try {
    const m = new MolangVariableMap();
    m.setFloat("variable.dx", (to.x - from.x) / d);
    m.setFloat("variable.dy", (to.y - from.y) / d);
    m.setFloat("variable.dz", (to.z - from.z) / d);
    m.setFloat("variable.dist", d);
    dim.spawnParticle("mazacraft:lantern_wisp", from, m);
  } catch (err) {
    // Not loaded.
  }
  sound(dim, "random.orb", from, 0.35, 1.7);
  sound(dim, "block.lantern.hit", from, 0.5, 1.4);
  return true;
}

// ------------------------------------------------------------------ brain
function owner(e) {
  try {
    const t = e.getComponent("minecraft:tameable");
    if (t?.tamedToPlayer) return t.tamedToPlayer;
  } catch (err) {
    // Not tame.
  }
  const id = e.getDynamicProperty("mazacraft:owner");
  if (typeof id !== "string") return undefined;
  return e.dimension.getPlayers().find((p) => p.id === id);
}

register(LANTERN, (e, b) => {
  const now = system.currentTick;
  b.soul = soul(e);
  if (now % 2 === 0) lightTick(e, b);
  if (b.actionUntil && now >= b.actionUntil) {
    b.actionUntil = 0;
    setAction(e, "idle");
  }
  // Built by a player but the taming didn't take: try again.
  if (now % 40 === 0 && !tamed(e)) {
    const id = e.getDynamicProperty("mazacraft:owner");
    const p = typeof id === "string" && world.getPlayers().find((pl) => pl.id === id);
    if (p) tameTo(e, p);
  }
  if (b.actionUntil) return;
  const who = owner(e);
  // Torches in the dark (checked every second).
  if ((now + b.think) % 20 === 0 && torchesHeld(b) > 0 && isDark(e)) {
    if (placeTorch(e, b, who)) return;
  }
  // Ores, now and then, when its owner is around to see.
  if ((now + b.think) % SENSE_EVERY === 0 && who && Math.hypot(who.location.x - e.location.x, who.location.z - e.location.z) < 16) {
    senseOre(e, b);
  }
});

function tameTo(e, player) {
  try {
    e.setDynamicProperty("mazacraft:owner", player.id);
    const t = e.getComponent("minecraft:tameable");
    if (t && !t.isTamed) t.tame(player);
    if (!e.getComponent("minecraft:is_tamed")) e.triggerEvent("mazacraft:on_tame");
  } catch (err) {
    // Try again later.
  }
}

// ------------------------------------------------------------------ players
world.beforeEvents.playerInteractWithEntity.subscribe((event) => {
  const { player, target, itemStack } = event;
  if (target?.typeId !== LANTERN || !itemStack) return;
  const id = itemStack.typeId;
  const isTorch = TORCHES.includes(id);
  // Coal on a wild one tames it (the behaviour pack does that).
  if (!isTorch && !(FUEL[id] && target.getComponent("minecraft:is_tamed"))) return;
  event.cancel = true;
  system.run(() => {
    if (!player.isValid || !target.isValid) return;
    const inv = player.getComponent("minecraft:inventory")?.container;
    const slot = player.selectedSlotIndex;
    const held = inv?.getItem(slot);
    if (!held || held.typeId !== id) return;
    const creative = player.getGameMode() === GameMode.Creative;
    const head = lanternAt(target);
    if (isTorch) {
      give(target, brain(target), id, held.amount);
      if (!creative) inv.setItem(slot, undefined);
      particle(target.dimension, "minecraft:basic_flame_particle", head);
      sound(target.dimension, "random.pop", target.location, 0.6, 1.1);
      return;
    }
    const health = target.getComponent("minecraft:health");
    if (!health || health.currentValue >= health.effectiveMax) return;
    health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + FUEL[id]));
    particle(target.dimension, "minecraft:lava_particle", head);
    sound(target.dimension, "fire.ignite", head, 0.7, 1.2);
    if (!creative) {
      if (held.amount > 1) {
        held.amount--;
        inv.setItem(slot, held);
      } else inv.setItem(slot, undefined);
    }
  });
});

// ------------------------------------------------------------------ building
function standsAlone(blk) {
  return [blk.north(), blk.south(), blk.east(), blk.west()].every((n) => n && (passable(n) || n.isLiquid));
}

world.afterEvents.playerPlaceBlock.subscribe(({ block, player }) => {
  const id = block.typeId;
  if (id !== "minecraft:lantern" && id !== "minecraft:soul_lantern") return;
  try {
    if (block.permutation.getState("hanging")) return;
  } catch (err) {
    // No such state.
  }
  const top = block.below();
  const bottom = top?.below();
  if (!top || !bottom || top.typeId !== STONE || bottom.typeId !== STONE) return;
  if (!standsAlone(top) || !standsAlone(bottom)) return;
  const dim = block.dimension;
  const at = v3(bottom.x + 0.5, bottom.y, bottom.z + 0.5);
  block.setType("minecraft:air");
  top.setType("minecraft:air");
  bottom.setType("minecraft:air");
  bits(dim, "mazacraft:deepslate_bits", v3(at.x, at.y + 1, at.z), 40, 0.5);
  sound(dim, "dig.deepslate", at, 1, 0.8);
  sound(dim, "block.lantern.place", v3(at.x, at.y + 2, at.z), 1, 0.9);
  sound(dim, "fire.ignite", v3(at.x, at.y + 2, at.z), 0.8, 1);
  try {
    const golem = dim.spawnEntity(LANTERN, at);
    if (id === "minecraft:soul_lantern") golem.setProperty("mazacraft:soul", true);
    golem.teleport(at, { facingLocation: v3(player.location.x, at.y + 1.5, player.location.z) });
    setHome(golem, brain(golem), at);
    tameTo(golem, player);
    particle(dim, "minecraft:basic_flame_particle", v3(at.x, at.y + 1.8, at.z));
  } catch (err) {
    // Couldn't spawn here.
  }
});

// ------------------------------------------------------------------ leaving
// Its lantern drops when it dies; its light goes out when it's gone.
world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  if (deadEntity.typeId !== LANTERN) return;
  let s = false;
  let loc;
  try {
    s = deadEntity.getProperty("mazacraft:soul") === true;
    loc = deadEntity.location;
    deadEntity.dimension.spawnItem(new ItemStack(s ? "minecraft:soul_lantern" : "minecraft:lantern", 1), loc);
  } catch (err) {
    // Gone.
  }
});

world.afterEvents.entityRemove.subscribe(({ removedEntityId, typeId }) => {
  if (typeId !== LANTERN) return;
  for (const entry of lights.values()) {
    if (entry.golem !== removedEntityId) continue;
    entry.golem = "";
    lightsDirty = true;
  }
});
