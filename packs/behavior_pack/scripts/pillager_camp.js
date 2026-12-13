// Mazacraft - Pillager tents (added in V1)
//
// Every pillager tent has a hidden "camp marker" block inside it. The first
// time the marker ticks (when a player is close enough for the chunk to be
// simulated) it spawns the tent's pillager group. Afterwards it slowly
// tops the group back up, like a pillager outpost does, but never in front
// of a nearby player and never above the group size.
//
// Only plain pillagers are ever spawned here: no evokers, vindicators,
// ravagers or witches.

import { system } from "@minecraft/server";

const COMPONENT_ID = "mazacraft:pillager_camp";
const GROUP_STATE = "mazacraft:group_size";
const SPAWNED_STATE = "mazacraft:spawned";

const PILLAGER = "minecraft:pillager";
const CAMP_RADIUS = 24; // pillagers within this range count as "at the camp"
const NO_SPAWN_NEAR_PLAYER = 12; // don't pop pillagers in next to a player
const RESPAWN_CHANCE = 0.25; // chance per marker tick to top the group up by one

function countPillagers(dimension, location) {
  return dimension.getEntities({
    type: PILLAGER,
    location,
    maxDistance: CAMP_RADIUS,
  }).length;
}

function playerNearby(dimension, location, distance) {
  return dimension.getPlayers({ location, maxDistance: distance }).length > 0;
}

function spawnPillager(dimension, base) {
  // Spread them around the inside of the tent a little.
  const location = {
    x: base.x + 0.5 + (Math.random() - 0.5),
    y: base.y,
    z: base.z + 0.5 + (Math.random() - 0.5),
  };
  try {
    dimension.spawnEntity(PILLAGER, location);
  } catch (e) {
    // Chunk not ready or spawn blocked; try again on a later tick.
  }
}

function tickCamp(block, dimension, allowRespawn) {
  const permutation = block.permutation;
  const groupSize = permutation.getState(GROUP_STATE) ?? 3;
  const spawned = permutation.getState(SPAWNED_STATE) ?? false;
  const location = block.location;

  if (!spawned) {
    // First visit: spawn the whole group, then remember that we did.
    const missing = groupSize - countPillagers(dimension, location);
    for (let i = 0; i < missing; i++) spawnPillager(dimension, location);
    block.setPermutation(permutation.withState(SPAWNED_STATE, true));
    return;
  }

  if (!allowRespawn || Math.random() > RESPAWN_CHANCE) return;
  if (playerNearby(dimension, location, NO_SPAWN_NEAR_PLAYER)) return;
  if (countPillagers(dimension, location) >= groupSize) return;

  spawnPillager(dimension, location);
}

system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
  blockComponentRegistry.registerCustomComponent(COMPONENT_ID, {
    onTick({ block, dimension }) {
      tickCamp(block, dimension, true);
    },
    // Backup in case a world-generated block never got its first scheduled
    // tick: random ticks reach every block in simulated chunks.
    onRandomTick({ block, dimension }) {
      tickCamp(block, dimension, false);
    },
  });
});
