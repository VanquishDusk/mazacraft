// The Prehistoric's own sky (V22): a wide layer of dark, streaky sunset
// cloud. It is a model on one still entity per player, parked high over
// them. The texture repeats every TILE blocks, so the entity only ever moves
// a whole tile at a time: the clouds look fixed to the world, and drift on
// their own (an animation). The vanilla clouds are hidden in this dimension.
// No text on screen.

import { system } from "@minecraft/server";
import { getPrehistoric } from "./dimension.js";

const TYPE = "mazacraft:cloud_layer";
const TILE = 128;
const HEIGHT = 156;
const TAG = "mz_cloud_";

function spotFor(p) {
  const l = p.location;
  return { x: Math.round(l.x / TILE) * TILE, y: HEIGHT, z: Math.round(l.z / TILE) * TILE };
}

system.runInterval(() => {
  let dim;
  try {
    dim = getPrehistoric();
  } catch (e) {
    return;
  }
  let clouds;
  try {
    clouds = dim.getEntities({ type: TYPE });
  } catch (e) {
    return;
  }
  const kept = new Set();
  for (const p of dim.getPlayers()) {
    const tag = TAG + p.id;
    const at = spotFor(p);
    try {
      let c = clouds.find((e) => !kept.has(e.id) && e.hasTag(tag));
      if (!c) {
        c = dim.spawnEntity(TYPE, at);
        c.addTag(tag);
      } else if (c.location.x !== at.x || c.location.z !== at.z || Math.abs(c.location.y - HEIGHT) > 0.5) {
        c.teleport(at);
      }
      kept.add(c.id);
    } catch (e) {
      // Not loaded yet: next time.
    }
  }
  // Clouds left behind by players who went home (or old sessions).
  for (const c of clouds) {
    if (kept.has(c.id)) continue;
    try {
      c.remove();
    } catch (e) {
      // Already gone.
    }
  }
}, 10);
