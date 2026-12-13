// Rainbow Dimension mobs.
//
// The dimension has no natural mob spawning of its own for custom mobs, so
// this keeps a few of them around each player there:
//   * Glimmerwing - rainbow butterflies fluttering over the land, any biome.
//   * Prismhorn   - rainbow-maned ponies in herds on open grassy/clay land.
// Mobs appear 16-40 blocks from a player, and only up to a small cap per
// player, so the dimension never fills up.

import { system } from "@minecraft/server";
import { getRainbow } from "./dimension.js";
import { BIOMES, SEA_LEVEL, biomeAt } from "./terrain.js";

const SPAWNS = [
  {
    type: "mazacraft:glimmerwing",
    cap: 7,
    group: [1, 3],
    biomes: [BIOMES.PLAINS, BIOMES.MEADOW, BIOMES.FOREST, BIOMES.CRYSTAL, BIOMES.BEACH],
    lift: [2, 5], // they hover above the ground
  },
  {
    type: "mazacraft:prismhorn",
    cap: 5,
    group: [2, 4],
    biomes: [BIOMES.PLAINS, BIOMES.MEADOW, BIOMES.CRYSTAL],
    lift: [1, 1],
  },
];

const CHECK_EVERY = 200; // ticks
const RANGE = 64;
const MIN_DIST = 16;
const MAX_DIST = 40;

// Blocks a land mob may be spawned on top of.
function isGround(typeId) {
  return (
    typeId === "minecraft:grass_block" ||
    typeId === "minecraft:sand" ||
    typeId === "minecraft:snow" ||
    typeId.endsWith("_concrete") ||
    typeId.endsWith("_terracotta")
  );
}

function randInt(lo, hi) {
  return lo + Math.floor(Math.random() * (hi - lo + 1));
}

function trySpawn(dim, player, spawn) {
  const here = dim.getEntities({ type: spawn.type, location: player.location, maxDistance: RANGE }).length;
  if (here >= spawn.cap) return;

  const angle = Math.random() * Math.PI * 2;
  const dist = MIN_DIST + Math.random() * (MAX_DIST - MIN_DIST);
  const x = Math.floor(player.location.x + Math.cos(angle) * dist);
  const z = Math.floor(player.location.z + Math.sin(angle) * dist);
  if (!spawn.biomes.includes(biomeAt(x, z))) return;

  let top;
  try {
    if (!dim.isChunkLoaded({ x, y: 0, z })) return;
    top = dim.getTopmostBlock({ x, z });
  } catch (e) {
    return;
  }
  // Flowers and grass tufts sit on top of the real ground.
  if (top && !isGround(top.typeId)) {
    const below = top.below();
    top = below && isGround(below.typeId) ? below : undefined;
  }
  if (!top || top.y < SEA_LEVEL) return;

  const count = Math.min(randInt(spawn.group[0], spawn.group[1]), spawn.cap - here);
  for (let i = 0; i < count; i++) {
    const loc = {
      x: x + 0.5 + (Math.random() - 0.5) * 4,
      y: top.y + randInt(spawn.lift[0], spawn.lift[1]),
      z: z + 0.5 + (Math.random() - 0.5) * 4,
    };
    try {
      dim.spawnEntity(spawn.type, loc);
    } catch (e) {
      // Spot not ready; try again next round.
    }
  }
}

system.runInterval(() => {
  let dim;
  try {
    dim = getRainbow();
  } catch (e) {
    return;
  }
  for (const player of dim.getPlayers()) {
    for (const spawn of SPAWNS) trySpawn(dim, player, spawn);
  }
}, CHECK_EVERY);
