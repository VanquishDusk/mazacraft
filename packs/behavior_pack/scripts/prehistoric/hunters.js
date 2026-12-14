// The hunters of the Prehistoric dimension (V16).
//
// Trigonotarbid: a small eight-legged arachnid (not yet a spider: no silk,
// no venom). It crouches still among the stems and waits, then leaps on a
// passing millipede (the entity file does the hunting). Here: the strike pose
// whenever its bite lands. A millipede that rolls up in time is safe; its
// armour is too hard to bite (the entity file won't pick rolled ones as prey).
//
// Jaekelopterus: the giant sea scorpion, the biggest arthropod there has ever
// been. It cruises along the bottom of the deep water after fish and anyone
// swimming. When something is in front of it and in reach, it throws its
// great claws wide open for a moment (the warning: back off now), then lunges
// and snaps them shut. Whatever is still in reach takes a hard bite. Between
// snaps it rests a little. It keeps low, near the sea floor.
//
// No text on screen: poses, sounds and particles only.

import { EntityDamageCause, GameMode, system, world } from "@minecraft/server";
import { all } from "./fauna.js";

export const TRIGONOTARBID = "mazacraft:trigonotarbid";
export const JAEKELOPTERUS = "mazacraft:jaekelopterus";

function valid(e) {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
}

function setPose(e, pose) {
  try {
    if (e.getProperty("mazacraft:pose") !== pose) e.setProperty("mazacraft:pose", pose);
  } catch {
    // Gone.
  }
}

function sound(dim, id, at, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, at, { volume, pitch });
  } catch {
    // Not loaded.
  }
}

function heading(e) {
  const d = e.getViewDirection();
  const len = Math.hypot(d.x, d.z) || 1;
  return { x: d.x / len, z: d.z / len };
}

const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);

function difficultyScale() {
  try {
    const d = String(world.getDifficulty());
    return d === "Easy" ? 0.5 : d === "Hard" ? 1.5 : 1;
  } catch {
    return 1;
  }
}

// ------------------------------------------------------------ Trigonotarbid
const STRIKE_TICKS = 10;
/** id -> { entity, ticks } */
const strikes = new Map();

world.afterEvents.entityHitEntity.subscribe(
  ({ damagingEntity: t }) => {
    if (!valid(t)) return;
    strikes.set(t.id, { entity: t, ticks: 0 });
    setPose(t, "strike");
    sound(t.dimension, "mob.spider.say", t.location, 0.35, 2.0);
  },
  { entityTypes: [TRIGONOTARBID] },
);

// ------------------------------------------------------------ Jaekelopterus
const REACH = 2.3;          // how far ahead of its middle the claws close
const SPOT_RANGE = 3.6;     // what's this close in front gets the warning
const OPEN_TICKS = 14;      // claws held open before the snap
const SNAP_TICKS = 8;
const REST_TICKS = 30;
const SNAP_DAMAGE = 7;
const PREY = ["mazacraft:cephalaspis", "mazacraft:phacops", "mazacraft:tully_monster", "minecraft:cod",
  "minecraft:salmon", "minecraft:tropicalfish", "minecraft:pufferfish", "minecraft:squid", "minecraft:glow_squid"];

/** id -> { jaek, phase: "open" | "snap", ticks } */
const claws = new Map();
/** id -> tick it may open its claws again */
const rest = new Map();

function playerTarget(p) {
  try {
    const mode = p.getGameMode();
    if (mode === GameMode.Creative || mode === GameMode.Spectator) return false;
    return p.isInWater;
  } catch {
    return false;
  }
}

/** The point between the claws, a little in front of its head. */
function clawPoint(j) {
  const h = heading(j);
  const l = j.location;
  return { x: l.x + h.x * REACH, y: l.y + 0.3, z: l.z + h.z * REACH };
}

/** Something to bite, in front and near: a swimming player or a small swimmer. */
function quarry(j) {
  let near;
  try {
    near = j.dimension.getEntities({ location: j.location, maxDistance: SPOT_RANGE + 1 });
  } catch {
    return undefined;
  }
  const h = heading(j);
  const l = j.location;
  let best;
  let bestD = Infinity;
  for (const e of near) {
    if (e.id === j.id) continue;
    const ok = e.typeId === "minecraft:player" ? playerTarget(e) : PREY.includes(e.typeId);
    if (!ok) continue;
    const dx = e.location.x - l.x;
    const dz = e.location.z - l.z;
    const d = Math.hypot(dx, dz) || 0.01;
    if (d > SPOT_RANGE || Math.abs(e.location.y - l.y) > 2) continue;
    if ((dx * h.x + dz * h.z) / d < 0.35) continue; // not in front
    if (d < bestD) {
      best = e;
      bestD = d;
    }
  }
  return best;
}

function openClaws(j) {
  claws.set(j.id, { jaek: j, phase: "open", ticks: 0 });
  setPose(j, "open");
  sound(j.dimension, "open.iron_trapdoor", j.location, 0.8, 0.55);
}

function snap(c) {
  const j = c.jaek;
  c.phase = "snap";
  c.ticks = 0;
  setPose(j, "snap");
  sound(j.dimension, "close.iron_trapdoor", j.location, 1, 0.6);
  // A short lunge, then whatever is between the claws is bitten.
  const h = heading(j);
  try {
    j.applyImpulse({ x: h.x * 0.35, y: 0, z: h.z * 0.35 });
  } catch {
    // Fine.
  }
  const at = clawPoint(j);
  let near = [];
  try {
    near = j.dimension.getEntities({ location: at, maxDistance: 1.7 });
  } catch {
    return;
  }
  for (const e of near) {
    if (e.id === j.id) continue;
    const player = e.typeId === "minecraft:player";
    if (player ? !playerTarget(e) : !PREY.includes(e.typeId)) continue;
    try {
      const dmg = player ? Math.max(2, Math.round(SNAP_DAMAGE * difficultyScale())) : SNAP_DAMAGE + 3;
      e.applyDamage(dmg, { cause: EntityDamageCause.entityAttack, damagingEntity: j });
      sound(j.dimension, "mob.guardian.hit", at, 0.7, 0.8);
    } catch {
      // Out of reach.
    }
  }
}

function floorBelow(e, reach) {
  try {
    return e.dimension.getBlockBelow(e.location, { maxDistance: reach });
  } catch {
    return undefined;
  }
}

system.runInterval(() => {
  // Trigonotarbid strikes ending.
  for (const [id, s] of [...strikes]) {
    if (!valid(s.entity)) {
      strikes.delete(id);
      continue;
    }
    s.ticks += 2;
    if (s.ticks >= STRIKE_TICKS) {
      strikes.delete(id);
      setPose(s.entity, "none");
    }
  }
  // Jaekelopterus claws under way.
  const now = system.currentTick;
  for (const [id, c] of [...claws]) {
    if (!valid(c.jaek)) {
      claws.delete(id);
      continue;
    }
    c.ticks += 2;
    if (c.phase === "open" && c.ticks >= OPEN_TICKS) snap(c);
    else if (c.phase === "snap" && c.ticks >= SNAP_TICKS) {
      claws.delete(id);
      rest.set(id, now + REST_TICKS);
      setPose(c.jaek, "none");
    }
  }
  if (now % 10 !== 0) return;
  for (const j of all(JAEKELOPTERUS)) {
    let inWater = false;
    try {
      inWater = j.isInWater;
    } catch {
      continue;
    }
    if (!inWater) continue;
    if (!claws.has(j.id) && (rest.get(j.id) ?? 0) <= now && quarry(j)) openClaws(j);
    // It keeps near the bottom: if it has drifted high, it sinks back.
    if (now % 20 === 0 && !floorBelow(j, 3)) {
      try {
        j.applyImpulse({ x: 0, y: -0.05, z: 0 });
      } catch {
        // Fine.
      }
    }
  }
  for (const [id, t] of [...rest]) if (t < now) rest.delete(id);
}, 2);

// When the world loads, anything mid-pose goes back to rest.
system.runTimeout(() => {
  for (const e of [...all(TRIGONOTARBID), ...all(JAEKELOPTERUS)]) setPose(e, "none");
}, 40);
