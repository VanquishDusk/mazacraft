// Life and air in the Prehistoric dimension:
//   * a warm sunset haze over the land (a fog, only while you are there; in
//     Vibrant Visuals also a rose-gold glow lying low on the ground);
//   * spores drifting on the air, and low mist over the lowlands;
//   * steam rising off the hot springs;
//   * the animals of the Early Devonian, kept around each player there (the
//     dimension has no natural spawning of its own for custom mobs).
// No text on screen.

import { MolangVariableMap, system, world } from "@minecraft/server";
import { PREHISTORIC_ID, getPrehistoric } from "./dimension.js";
import { BIOMES, SEA_LEVEL, biomeAt, springsIn, terrainY } from "./terrain.js";

const FOG_ID = "mazacraft:prehistoric_haze";
const GLOW_ID = "mazacraft:prehistoric_glow"; // Vibrant Visuals ground haze (V17)
const FOG_SLOT = "mazacraft_prehistoric";

// ---------------------------------------------------------------- haze
const hazed = new Set();

function setHaze(player, on) {
  if (on === hazed.has(player.id)) return;
  try {
    player.runCommand(on ? `fog @s push ${FOG_ID} ${FOG_SLOT}` : `fog @s remove ${FOG_SLOT}`);
    if (on) hazed.add(player.id);
    else hazed.delete(player.id);
  } catch (e) {
    // Try again next time.
    return;
  }
  if (!on) return;
  try {
    // On top of the haze, under the same name, so one remove clears both.
    player.runCommand(`fog @s push ${GLOW_ID} ${FOG_SLOT}`);
  } catch (e) {
    // Without it, the haze alone.
  }
}

system.runInterval(() => {
  for (const p of world.getAllPlayers()) {
    try {
      setHaze(p, p.dimension.id === PREHISTORIC_ID);
    } catch (e) {
      // Leaving.
    }
  }
}, 20);

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (!initialSpawn) return;
  // Clear any haze left over from the last session; it is put back if needed.
  try {
    player.runCommand(`fog @s remove ${FOG_SLOT}`);
  } catch (e) {
    // There was none.
  }
  hazed.delete(player.id);
});
world.afterEvents.playerLeave.subscribe(({ playerId }) => hazed.delete(playerId));

// ------------------------------------------------------- spores, steam
function airTick() {
  let dim;
  try {
    dim = getPrehistoric();
  } catch (e) {
    return;
  }
  const t = system.currentTick;
  for (const p of dim.getPlayers()) {
    const l = p.location;
    try {
      if (t % 30 === 0 && l.y > SEA_LEVEL - 4) dim.spawnParticle("mazacraft:spore_drift", l);
      if (t % 20 === 0) {
        // Low mist lying over the lowlands, in banks a little way off.
        for (let i = 0; i < 2; i++) {
          const a = Math.random() * Math.PI * 2;
          const r = 8 + Math.random() * 22;
          const x = l.x + Math.cos(a) * r;
          const z = l.z + Math.sin(a) * r;
          const h = terrainY(Math.floor(x), Math.floor(z));
          if (h > SEA_LEVEL + 14) continue;
          dim.spawnParticle("mazacraft:ground_mist", { x, y: Math.max(h, SEA_LEVEL) + 1.2, z });
        }
      }
      if (t % 10 === 0) {
        for (const s of springsIn(l.x - 48, l.z - 48, l.x + 48, l.z + 48)) {
          const m = new MolangVariableMap();
          m.setFloat("variable.radius", s.r * 0.8);
          dim.spawnParticle("mazacraft:spring_steam", { x: s.cx + 0.5, y: s.hs + 1, z: s.cz + 0.5 }, m);
        }
      }
    } catch (e) {
      // Not loaded there.
    }
  }
}
system.runInterval(airTick, 10);

// ------------------------------------------------------------- animals
// What lives where, kept topped up near each player: how many at most within
// 64 blocks, how many come at once, in which lands, and whether in the water
// (`depth`: at least this deep; `bottom`: on the sea floor; `chance`: how
// likely a round is to try at all, for the rare ones).
export const SPAWNS = [
  // Millipedes among the plants of the plains and marshes.
  { type: "mazacraft:pneumodesmus", cap: 4, group: [1, 2], biomes: [BIOMES.PLAINS, BIOMES.MARSH] },
  // Loose groups of Cephalaspis along the bottom of lagoons, rivers and pools.
  { type: "mazacraft:cephalaspis", cap: 8, group: [3, 5], biomes: [BIOMES.SEA, BIOMES.MARSH, BIOMES.SHORE], water: true },
  // A trigonotarbid or two lying in wait among the plants.
  { type: "mazacraft:trigonotarbid", cap: 2, group: [1, 1], biomes: [BIOMES.PLAINS, BIOMES.MARSH] },
  // Trilobites crawling over the sea floor.
  { type: "mazacraft:phacops", cap: 6, group: [2, 3], biomes: [BIOMES.SEA, BIOMES.SHORE, BIOMES.MARSH], water: true,
    bottom: true },
  // Now and then, out in the deep water, the great sea scorpion.
  { type: "mazacraft:jaekelopterus", cap: 1, group: [1, 1], biomes: [BIOMES.SEA], water: true, depth: 6, bottom: true,
    chance: 0.3 },
];

const OPEN = /air|cooksonia|rhynia|asteroxylon|psilophyton|zosterophyllum|moss_carpet/;

const CHECK_EVERY = 200;
const RANGE = 64;
const MIN_DIST = 16;
const MAX_DIST = 40;
const SPOTS_PER_ROUND = 4;

function randInt(lo, hi) {
  return lo + Math.floor(Math.random() * (hi - lo + 1));
}

// One go at a spot for a group: true if it came (or none were needed).
function trySpawn(dim, player, spawn) {
  const here = dim.getEntities({ type: spawn.type, location: player.location, maxDistance: RANGE }).length;
  if (here >= spawn.cap) return true;
  if (spawn.chance !== undefined && Math.random() > spawn.chance) return true;
  const depth = spawn.depth ?? 2;
  const angle = Math.random() * Math.PI * 2;
  const d = MIN_DIST + Math.random() * (MAX_DIST - MIN_DIST);
  const x = Math.floor(player.location.x + Math.cos(angle) * d);
  const z = Math.floor(player.location.z + Math.sin(angle) * d);
  const h = terrainY(x, z);
  const biome = biomeAt(x, z, h);
  if (!spawn.biomes.includes(biome)) return false;
  if (spawn.water ? h > SEA_LEVEL - depth : h <= SEA_LEVEL) return false;
  try {
    if (!dim.isChunkLoaded({ x, y: 0, z })) return false;
  } catch (e) {
    return false;
  }
  // A spot each member of the group can have: in deep enough water, or on
  // open ground (not inside a Prototaxites or a boulder).
  const fits = (mx, mz) => {
    const mh = terrainY(mx, mz);
    if (spawn.water) {
      if (mh > SEA_LEVEL - depth) return undefined;
      return spawn.bottom ? mh + 1 : randInt(mh + 1, SEA_LEVEL - 1);
    }
    if (mh <= SEA_LEVEL || Math.abs(mh - h) > 1) return undefined;
    try {
      const b = dim.getBlock({ x: mx, y: mh + 1, z: mz });
      return b && OPEN.test(b.typeId) ? mh + 1 : undefined;
    } catch {
      return undefined;
    }
  };
  if (fits(x, z) === undefined) return false;
  const count = Math.min(randInt(spawn.group[0], spawn.group[1]), spawn.cap - here);
  for (let i = 0; i < count; i++) {
    const mx = i ? x + randInt(-1, 1) : x;
    const mz = i ? z + randInt(-1, 1) : z;
    const y = fits(mx, mz);
    if (y === undefined) continue;
    try {
      dim.spawnEntity(spawn.type, { x: mx + 0.5, y, z: mz + 0.5 });
    } catch (e) {
      // Not ready; next round.
    }
  }
  return true;
}

system.runInterval(() => {
  let dim;
  try {
    dim = getPrehistoric();
  } catch (e) {
    return;
  }
  for (const player of dim.getPlayers()) {
    for (const spawn of SPAWNS) {
      for (let i = 0; i < SPOTS_PER_ROUND && !trySpawn(dim, player, spawn); i++);
    }
  }
}, CHECK_EVERY);

export { BIOMES };

// ------------------------------------------------------------- planting
// A Psilophyton planted by hand grows its upper half at once.
world.afterEvents.playerPlaceBlock.subscribe(({ block }) => {
  try {
    if (block.typeId !== "mazacraft:psilophyton") return;
    const above = block.above();
    if (above?.isAir) above.setType("mazacraft:psilophyton_top");
  } catch (e) {
    // Out of reach.
  }
});
