// Shared bits for the V13 sea animals.
import { GameMode, MolangVariableMap, world } from "@minecraft/server";

export const ENDOCERAS = "mazacraft:endoceras";
export const TULLY = "mazacraft:tully_monster";
export const DINOMISCHUS = "mazacraft:dinomischus";

const DIMENSIONS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];

/** Every loaded entity of a type, in every dimension. */
export function all(type) {
  const out = [];
  for (const id of DIMENSIONS) {
    try {
      out.push(...world.getDimension(id).getEntities({ type }));
    } catch {
      // Not loaded.
    }
  }
  return out;
}

export function sound(dim, id, at, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, at, { volume, pitch });
  } catch {
    // Not loaded.
  }
}

export function particle(dim, id, at, vars) {
  try {
    dim.spawnParticle(id, at, vars ?? new MolangVariableMap());
  } catch {
    // Not loaded.
  }
}

export function setProp(e, key, value) {
  try {
    if (e.getProperty(key) !== value) e.setProperty(key, value);
  } catch {
    // Gone.
  }
}

export function valid(e) {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
}

/** The way it faces, flattened to the horizontal (a unit vector). */
export function heading(e) {
  const d = e.getViewDirection();
  const len = Math.hypot(d.x, d.z) || 1;
  return { x: d.x / len, z: d.z / len };
}

/** A point `dist` blocks ahead of it, `up` blocks above its feet. */
export function ahead(e, dist, up = 0) {
  const h = heading(e);
  const l = e.location;
  return { x: l.x + h.x * dist, y: l.y + up, z: l.z + h.z * dist };
}

export const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);

export function isPlayer(e) {
  try {
    return e.typeId === "minecraft:player";
  } catch {
    return false;
  }
}

export function creative(player) {
  try {
    return player.getGameMode() === GameMode.Creative;
  } catch {
    return false;
  }
}

export function difficultyScale() {
  try {
    const d = String(world.getDifficulty());
    return d === "Easy" ? 0.5 : d === "Hard" ? 1.5 : 1;
  } catch {
    return 1;
  }
}
