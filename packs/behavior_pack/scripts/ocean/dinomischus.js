// Dinomischus (V13): a Cambrian filter feeder on a long stalk.
//
// It is rooted to the sea floor and never moves (the entity file pins it
// down). With its cup of bracts open it feeds, and specks of marine snow
// drift in to it. Anything moving close by (a fish, a mob, a swimming player)
// and it snaps its bracts shut; it opens again slowly, a few seconds after all
// is still. Creep up sneaking and it stays open. A blow shuts it at once.

import { system, world } from "@minecraft/server";
import { DINOMISCHUS, all, particle, setProp, sound } from "./common.js";

const NEAR = 2.6;          // how close a moving thing disturbs it
const MOVING = 0.05;       // blocks per tick
const REOPEN = 60;         // ticks of quiet before it opens again
const IGNORE = new Set([DINOMISCHUS, "minecraft:item", "minecraft:xp_orb", "minecraft:arrow"]);

/** id -> ticks since it was last disturbed */
const quiet = new Map();

function moving(e) {
  try {
    if (IGNORE.has(e.typeId)) return false;
    if (e.typeId === "minecraft:player" && e.isSneaking) return false;
    const v = e.getVelocity();
    return Math.hypot(v.x, v.y, v.z) > MOVING;
  } catch {
    return false;
  }
}

function shut(d, now) {
  quiet.set(d.id, 0);
  try {
    if (d.getProperty("mazacraft:shut")) return;
  } catch {
    return;
  }
  setProp(d, "mazacraft:shut", true);
  sound(d.dimension, "random.click", d.location, 0.25, 0.55 + Math.random() * 0.15);
}

system.runInterval(() => {
  const now = system.currentTick;
  const seen = new Set();
  for (const d of all(DINOMISCHUS)) {
    seen.add(d.id);
    let disturbed = false;
    try {
      const l = d.location;
      const cup = { x: l.x, y: l.y + 1.1, z: l.z };
      disturbed = d.dimension.getEntities({ location: cup, maxDistance: NEAR }).some((e) => e.id !== d.id && moving(e));
    } catch {
      continue;
    }
    if (disturbed) {
      shut(d, now);
      continue;
    }
    const q = (quiet.get(d.id) ?? REOPEN) + 4;
    quiet.set(d.id, q);
    let isShut = false;
    try {
      isShut = d.getProperty("mazacraft:shut");
    } catch {
      continue;
    }
    if (isShut && q >= REOPEN) setProp(d, "mazacraft:shut", false);
    // Feeding: specks of food drift in to the open cup.
    if (!isShut && Math.random() < 0.12) {
      const l = d.location;
      particle(d.dimension, "mazacraft:marine_snow", { x: l.x, y: l.y + 1.35, z: l.z });
    }
  }
  if (now % 400 === 0) for (const id of [...quiet.keys()]) if (!seen.has(id)) quiet.delete(id);
}, 4);

world.afterEvents.entityHurt.subscribe(({ hurtEntity }) => {
  try {
    if (hurtEntity.typeId !== DINOMISCHUS) return;
  } catch {
    return;
  }
  shut(hurtEntity, system.currentTick);
});
