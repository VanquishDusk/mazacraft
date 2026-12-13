// Shared helpers for the desert creatures (V10).
import { GameMode, MolangVariableMap, world } from "@minecraft/server";

export const SCORPION = "mazacraft:scorpion";
export const FENNEC = "mazacraft:fennec_fox";
export const DIMS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"];
export const NOT_PLAYING = [GameMode.Creative, GameMode.Spectator];
export const SANDS = new Set(["minecraft:sand", "minecraft:red_sand", "minecraft:suspicious_sand"]);

/** Night is when scorpions roam (and glow). */
export function isNight() {
  const t = world.getTimeOfDay();
  return t >= 13000 && t < 23000;
}

export function dist(a, b) {
  const dx = a.x - b.x;
  const dy = a.y - b.y;
  const dz = a.z - b.z;
  return Math.sqrt(dx * dx + dy * dy + dz * dz);
}

/** How squarely `who` faces `at`: 1 straight ahead, 0 side on, -1 behind (flat). */
export function facing(who, at) {
  const v = who.getViewDirection();
  const l = who.location;
  const dx = at.x - l.x;
  const dz = at.z - l.z;
  const len = Math.hypot(dx, dz);
  const vl = Math.hypot(v.x, v.z);
  if (len < 0.01 || vl < 0.01) return 1;
  return (v.x * dx + v.z * dz) / (len * vl);
}

/** The block an entity stands on (the one under its feet). */
export function groundUnder(e) {
  try {
    const l = e.location;
    return e.dimension.getBlock({ x: Math.floor(l.x), y: Math.floor(l.y - 0.05), z: Math.floor(l.z) });
  } catch (err) {
    return undefined;
  }
}

export function onSand(e) {
  const b = groundUnder(e);
  return !!b && SANDS.has(b.typeId);
}

/** A burst of one of our particles. */
export function burst(dim, at, particle, count, spread = 0.4) {
  try {
    const m = new MolangVariableMap();
    m.setFloat("variable.count", count);
    m.setFloat("variable.spread", spread);
    dim.spawnParticle(particle, at, m);
  } catch (err) {
    // Chunk unloaded or particle missing.
  }
}

export function sound(dim, id, at, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, at, { volume, pitch });
  } catch (err) {
    // Fine.
  }
}

export function setPose(e, pose) {
  try {
    if (e.getProperty("mazacraft:pose") !== pose) e.setProperty("mazacraft:pose", pose);
  } catch (err) {
    // Gone.
  }
}

export function isTamed(e) {
  try {
    return !!e.getComponent("minecraft:is_tamed");
  } catch (err) {
    return false;
  }
}

/** Brief fennec poses requested by other modules: id -> { pose, until }. */
export const foxPoses = new Map();

export function foxPose(fox, pose, ticks, now) {
  foxPoses.set(fox.id, { pose, until: now + ticks });
  setPose(fox, pose);
}
