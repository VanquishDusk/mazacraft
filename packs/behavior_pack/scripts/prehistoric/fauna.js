// The animals of the Prehistoric dimension (V15).
//
// Pneumodesmus, the first air-breathing land animal, rolls up into a flat
// spiral when anything big comes close without creeping, or when it is hit,
// and stays rolled until all has been quiet for a few seconds. While rolled,
// hits glance off its armour (the entity file does that), and a hard knock
// gets a puff of sour musk that leaves whoever hit it queasy for a moment.
//
// Cephalaspis keeps to the bottom of lagoons and rivers, and every so often
// stops to grub in the mud with the mouth under its head shield, nose down in
// a little cloud of silt.
//
// No text on screen.

import { MolangVariableMap, system, world } from "@minecraft/server";
import { PREHISTORIC_ID } from "./dimension.js";

export const PNEUMODESMUS = "mazacraft:pneumodesmus";
export const CEPHALASPIS = "mazacraft:cephalaspis";

const DIMENSIONS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end", PREHISTORIC_ID];

function all(type) {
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

function valid(e) {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
}

function sound(dim, id, at, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, at, { volume, pitch });
  } catch {
    // Not loaded.
  }
}

function particle(dim, id, at) {
  try {
    dim.spawnParticle(id, at, new MolangVariableMap());
  } catch {
    // Not loaded.
  }
}

// ------------------------------------------------------------ Pneumodesmus
const ALARM_RANGE = 2.5;    // how close something big may come before it rolls up
const QUIET_TICKS = 80;     // all quiet this long, and it unrolls
const MUSK_COOLDOWN = 60;

/** id -> { until, muskReady } */
const curled = new Map();

function isThreat(e) {
  try {
    if (e.typeId === "minecraft:player") return !e.isSneaking;
    const fam = e.getComponent("minecraft:type_family");
    if (!fam) return false;
    if (fam.hasTypeFamily("pneumodesmus") || fam.hasTypeFamily("inanimate")) return false;
    // Anything bigger than a millipede that moves about: mobs and monsters.
    return fam.hasTypeFamily("mob") || fam.hasTypeFamily("monster");
  } catch {
    return false;
  }
}

function threatened(m) {
  try {
    const near = m.dimension.getEntities({ location: m.location, maxDistance: ALARM_RANGE });
    return near.some((e) => e.id !== m.id && isThreat(e));
  } catch {
    return false;
  }
}

function curl(m) {
  const now = system.currentTick;
  const c = curled.get(m.id);
  if (c) {
    c.until = now + QUIET_TICKS;
    return;
  }
  curled.set(m.id, { until: now + QUIET_TICKS, muskReady: now });
  try {
    m.triggerEvent("mazacraft:curl");
  } catch {
    return;
  }
  sound(m.dimension, "mob.armadillo.roll", m.location, 0.5, 1.8);
}

function uncurl(m) {
  curled.delete(m.id);
  try {
    m.triggerEvent("mazacraft:uncurl");
  } catch {
    return;
  }
  sound(m.dimension, "mob.armadillo.unroll_finish", m.location, 0.4, 1.9);
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, c] of [...curled]) {
    if (c.entity && !valid(c.entity)) curled.delete(id);
  }
  for (const m of all(PNEUMODESMUS)) {
    if (threatened(m)) {
      curl(m);
      const c = curled.get(m.id);
      if (c) c.entity = m;
      continue;
    }
    const c = curled.get(m.id);
    if (c && now >= c.until) uncurl(m);
    else if (!c) {
      // Rolled up from before a reload: put it right.
      try {
        if (m.getProperty("mazacraft:curled")) curled.set(m.id, { until: now + QUIET_TICKS, muskReady: now, entity: m });
      } catch {
        // Gone.
      }
    }
  }
}, 5);

world.afterEvents.entityHurt.subscribe(
  ({ hurtEntity: m, damageSource }) => {
    if (!valid(m)) return;
    curl(m);
    const c = curled.get(m.id);
    if (!c) return;
    c.entity = m;
    const now = system.currentTick;
    const attacker = damageSource.damagingEntity;
    if (now < c.muskReady || !valid(attacker)) return;
    c.muskReady = now + MUSK_COOLDOWN;
    const l = m.location;
    particle(m.dimension, "mazacraft:millipede_musk", { x: l.x, y: l.y + 0.25, z: l.z });
    sound(m.dimension, "random.fizz", l, 0.25, 1.9);
    try {
      const a = attacker.location;
      if (Math.hypot(a.x - l.x, a.y - l.y, a.z - l.z) <= 4) {
        attacker.addEffect("nausea", 140, { amplifier: 0, showParticles: false });
      }
    } catch {
      // Can't be affected.
    }
  },
  { entityTypes: [PNEUMODESMUS] },
);

// ------------------------------------------------------------- Cephalaspis
const GRUB_TICKS = 30;   // the length of the grub animation
const SILT = /sand|gravel|mud|clay|dirt|moss|calcite|terracotta/;

/** id -> { fish, ticks, floorY } */
const grubbing = new Map();

function floorBelow(f, reach) {
  try {
    const b = f.dimension.getBlockBelow(f.location, { maxDistance: reach });
    return b ? b : undefined;
  } catch {
    return undefined;
  }
}

function setPose(f, pose) {
  try {
    if (f.getProperty("mazacraft:pose") !== pose) f.setProperty("mazacraft:pose", pose);
  } catch {
    // Gone.
  }
}

function snout(f) {
  const d = f.getViewDirection();
  const len = Math.hypot(d.x, d.z) || 1;
  const l = f.location;
  return { x: l.x + (d.x / len) * 0.55, z: l.z + (d.z / len) * 0.55 };
}

system.runInterval(() => {
  // Grubs under way: two puffs of silt, then swim on.
  for (const [id, g] of [...grubbing]) {
    if (!valid(g.fish)) {
      grubbing.delete(id);
      continue;
    }
    g.ticks += 2;
    if (g.ticks === 10 || g.ticks === 20) {
      const s = snout(g.fish);
      particle(g.fish.dimension, "mazacraft:silt_puff", { x: s.x, y: g.floorY + 0.1, z: s.z });
      if (g.ticks === 10) sound(g.fish.dimension, "dig.gravel", g.fish.location, 0.2, 1.6);
    }
    if (g.ticks >= GRUB_TICKS) {
      grubbing.delete(id);
      setPose(g.fish, "none");
    }
  }
  if (system.currentTick % 20 !== 0) return;
  for (const f of all(CEPHALASPIS)) {
    if (grubbing.has(f.id)) continue;
    let inWater = false;
    try {
      inWater = f.isInWater;
    } catch {
      continue;
    }
    if (!inWater) continue;
    const floor = floorBelow(f, 1.6);
    if (!floor) {
      // Too high off the bottom: sink back down towards it.
      try {
        f.applyImpulse({ x: 0, y: -0.035, z: 0 });
      } catch {
        // Fine.
      }
      continue;
    }
    if (Math.random() < 0.12 && SILT.test(floor.typeId)) {
      grubbing.set(f.id, { fish: f, ticks: 0, floorY: floor.y + 1 });
      setPose(f, "grub");
    }
  }
}, 2);

system.runTimeout(() => {
  for (const f of all(CEPHALASPIS)) setPose(f, "none");
}, 40);
