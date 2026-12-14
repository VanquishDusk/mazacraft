// Buckets of Tully Monster and Dinomischus (V13).
//
// Scooping: use a water bucket on one (the entity files swap the bucket for a
// filled one; this file plays the splash). Releasing: use the filled bucket on
// a block. Water is poured where you aim and the animal is let go there, kept
// for good (it won't despawn), and you get the empty bucket back.

import { ItemStack, system, world } from "@minecraft/server";
import { DINOMISCHUS, TULLY, creative, sound } from "./common.js";

// Every animal that goes in a bucket (Cephalaspis came in V15, Phacops in V16).
const BUCKETED = [TULLY, DINOMISCHUS, "mazacraft:cephalaspis", "mazacraft:phacops"];

const STEP = {
  Up: [0, 1, 0], Down: [0, -1, 0], North: [0, 0, -1], South: [0, 0, 1], East: [1, 0, 0], West: [-1, 0, 0],
};

function release(player, block, face, entity) {
  const [dx, dy, dz] = STEP[face] ?? [0, 1, 0];
  const dim = block.dimension;
  const at = { x: block.x + dx, y: block.y + dy, z: block.z + dz };
  let target;
  try {
    target = dim.getBlock(at);
  } catch {
    return;
  }
  if (!target) return;
  const water = target.typeId === "minecraft:water" || target.typeId === "minecraft:flowing_water";
  if (!water && !target.isAir) return;
  const centre = { x: at.x + 0.5, y: at.y + (entity === DINOMISCHUS ? 0 : 0.3), z: at.z + 0.5 };
  if (dim.id === "minecraft:nether") {
    // Boils away, as water does there; the animal can't live in it.
    sound(dim, "random.fizz", centre, 0.6, 1.8);
    return;
  }
  try {
    if (!water) target.setType("minecraft:water");
    const e = dim.spawnEntity(entity, centre);
    e.triggerEvent("mazacraft:from_bucket");
  } catch {
    return;
  }
  sound(dim, "bucket.empty_fish", centre, 1, 1);
  if (creative(player)) return;
  try {
    const inv = player.getComponent("minecraft:inventory")?.container;
    inv?.setItem(player.selectedSlotIndex, new ItemStack("minecraft:bucket", 1));
  } catch {
    // Fine.
  }
}

system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
  itemComponentRegistry.registerCustomComponent("mazacraft:creature_bucket", {
    onUseOn({ source, block, blockFace }, { params }) {
      const entity = /** @type {any} */ (params)?.entity;
      if (!source || !block || !BUCKETED.includes(entity)) return;
      system.run(() => release(source, block, blockFace, entity));
    },
  });
});

// The splash as one is scooped up.
world.afterEvents.dataDrivenEntityTrigger.subscribe(
  ({ entity }) => {
    try {
      sound(entity.dimension, "bucket.fill_fish", entity.location, 1, 1);
    } catch {
      // Gone already.
    }
  },
  { entityTypes: BUCKETED, eventTypes: ["mazacraft:scooped"] },
);
