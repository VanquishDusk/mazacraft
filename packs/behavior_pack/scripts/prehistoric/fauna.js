// The animals of the Prehistoric dimension (V15).
//
// Pneumodesmus, the first air-breathing land animal, rolls up into a flat
// spiral when anything big comes close without creeping, or when it is hit,
// and stays rolled until all has been quiet for a few seconds. While rolled,
// hits glance off its armour (the entity file does that), and a hard knock
// gets a puff of sour musk that leaves whoever hit it queasy for a moment.
//
// Phacops (V16), the trilobite, does the same on the sea floor: it rolls up
// into a ball, head shield against tail shield, when a big hunter or an
// unwary swimmer comes close, and stays shut till the coast is clear.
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
export const PHACOPS = "mazacraft:phacops";

const DIMENSIONS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end", PREHISTORIC_ID];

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

// ------------------------------------------------------------ rolling up
const QUIET_TICKS = 80;     // all quiet this long, and it unrolls
const MUSK_COOLDOWN = 60;

// What each roller fears, and how close it lets it come.
const ROLLERS = {
  // On land: anything bigger than a millipede that moves about.
  [PNEUMODESMUS]: { range: 2.5, pitch: 1.8, fears: (fam) => fam.hasTypeFamily("mob") || fam.hasTypeFamily("monster") },
  // On the sea floor: hunters (not the harmless fish browsing beside it).
  [PHACOPS]: {
    range: 2.5,
    pitch: 2.0,
    fears: (fam) =>
      fam.hasTypeFamily("monster") ||
      ["jaekelopterus", "endoceras", "axolotl", "dolphin", "turtle"].some((f) => fam.hasTypeFamily(f)),
  },
};

/** id -> { until, muskReady, entity } */
const curled = new Map();

function isThreat(e, roller) {
  try {
    if (e.typeId === "minecraft:player") return !e.isSneaking;
    const fam = e.getComponent("minecraft:type_family");
    if (!fam) return false;
    if (fam.hasTypeFamily("inanimate") || fam.hasTypeFamily(roller.typeId.split(":")[1])) return false;
    return ROLLERS[roller.typeId].fears(fam);
  } catch {
    return false;
  }
}

function threatened(m) {
  try {
    const near = m.dimension.getEntities({ location: m.location, maxDistance: ROLLERS[m.typeId].range });
    return near.some((e) => e.id !== m.id && isThreat(e, m));
  } catch {
    return false;
  }
}

export function isCurled(m) {
  return curled.has(m.id);
}

function curl(m) {
  const now = system.currentTick;
  const c = curled.get(m.id);
  if (c) {
    c.until = now + QUIET_TICKS;
    return;
  }
  curled.set(m.id, { until: now + QUIET_TICKS, muskReady: now, entity: m });
  try {
    m.triggerEvent("mazacraft:curl");
  } catch {
    return;
  }
  sound(m.dimension, "mob.armadillo.roll", m.location, 0.5, ROLLERS[m.typeId]?.pitch ?? 1.8);
}

function uncurl(m) {
  curled.delete(m.id);
  try {
    m.triggerEvent("mazacraft:uncurl");
  } catch {
    return;
  }
  sound(m.dimension, "mob.armadillo.unroll_finish", m.location, 0.4, (ROLLERS[m.typeId]?.pitch ?? 1.8) + 0.1);
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, c] of [...curled]) {
    if (c.entity && !valid(c.entity)) curled.delete(id);
  }
  for (const m of [...all(PNEUMODESMUS), ...all(PHACOPS)]) {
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
    if (m.typeId !== PNEUMODESMUS) return; // only the millipede has musk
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
  { entityTypes: [PNEUMODESMUS, PHACOPS] },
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
