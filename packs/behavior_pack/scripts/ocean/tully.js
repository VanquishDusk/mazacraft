// Tully Monster (V13): Tullimonstrum, from the muddy deltas of the Carboniferous.
//
// It cruises in small groups near the bottom, eyes held out on the bar across
// its back, and darts away from big hunters and from people who don't creep up
// (the entity file does that). Every so often, close over the mud, it stops,
// points its long trunk down and snaps the toothed claw on the end shut on
// whatever lives in the silt, in a little puff of sediment.

import { system } from "@minecraft/server";
import { TULLY, ahead, all, particle, setProp, sound, valid } from "./common.js";

const PROBE_TICKS = 24; // the length of the probe animation
const SNAP_AT = 14;     // when the claw closes
const SILT = /sand|gravel|mud|clay|dirt|mangrove_roots|seagrass|kelp|sea_pickle|grass_block|moss/;

/** id -> { tully, ticks, floorY } */
const probing = new Map();

function floorBelow(t) {
  try {
    const b = t.dimension.getBlockBelow(t.location, { maxDistance: 2.5 });
    if (!b || !SILT.test(b.typeId)) return undefined;
    return b.y + 1;
  } catch {
    return undefined;
  }
}

system.runInterval(() => {
  // Carry on any probes under way.
  for (const [id, p] of [...probing]) {
    if (!valid(p.tully)) {
      probing.delete(id);
      continue;
    }
    p.ticks += 2;
    if (p.ticks === SNAP_AT) {
      const at = ahead(p.tully, 1.15, 0);
      particle(p.tully.dimension, "mazacraft:silt_puff", { x: at.x, y: p.floorY + 0.1, z: at.z });
      sound(p.tully.dimension, "dig.gravel", at, 0.25, 1.7);
    }
    if (p.ticks >= PROBE_TICKS) {
      probing.delete(id);
      setProp(p.tully, "mazacraft:pose", "none");
    }
  }
  // Now and then, a Tully Monster over the mud stops to feed.
  if (system.currentTick % 20 !== 0) return;
  for (const t of all(TULLY)) {
    if (probing.has(t.id) || Math.random() > 0.08) continue;
    const floorY = floorBelow(t);
    if (floorY === undefined) continue;
    probing.set(t.id, { tully: t, ticks: 0, floorY });
    setProp(t, "mazacraft:pose", "probe");
  }
}, 2);

system.runTimeout(() => {
  for (const t of all(TULLY)) setProp(t, "mazacraft:pose", "none");
}, 40);
