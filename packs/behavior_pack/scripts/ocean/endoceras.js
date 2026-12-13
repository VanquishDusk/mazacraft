// Endoceras (V13): a giant straight-shelled nautiloid of the Ordovician seas.
//
// How it lived, as far as the fossils tell:
//   * Its shell was ballasted at the tip, so it hung level in the water, just
//     above the sea floor, and moved slowly. (The entity file keeps it level
//     and near the bottom; this script does the rest.)
//   * It was an ambush hunter. When its normal bite lands on prey (fish,
//     squid, Tully Monsters; players only if they attack it first), its
//     tentacles flare, lunge and wrap round the victim, which is held at the
//     mouth and bitten by the beak until it dies or breaks free.
//     A held player breaks free by hitting it.
//   * Like a nautilus it swam by jet: water squirted forward out of the siphon
//     drives it backwards, shell first. When hurt it jets away in pulses,
//     trailing bubbles.
// No text on screen: poses, particles and sounds only.

import { EntityDamageCause, MolangVariableMap, system, world } from "@minecraft/server";
import { ENDOCERAS, ahead, all, difficultyScale, dist, heading, isPlayer, particle, setProp, sound, valid } from "./common.js";

const HOLD = 2.1;           // how far ahead of its middle the tentacles hold prey
const STRIKE_TICKS = 7;     // the flare and lunge before the hold
const BITE_EVERY = 10;
const HOLD_PLAYER = 50;     // a player is let go after this long anyway
const HOLD_PREY = 80;
const JET_TICKS = 24;
const JET_PULSES = [0, 8, 16];
const JET_COOLDOWN = 100;

/** id -> { endo, prey, ticks, phase: "strike" | "hold" } */
const grabs = new Map();
/** id -> { endo, ticks } */
const jets = new Map();
/** id -> tick it may grab or jet again */
const rest = new Map();

function healthFraction(e) {
  try {
    const h = e.getComponent("minecraft:health");
    return h.currentValue / h.effectiveMax;
  } catch {
    return 1;
  }
}

function startGrab(endo, prey) {
  if (grabs.has(endo.id) || jets.has(endo.id)) return;
  if ((rest.get(endo.id) ?? 0) > system.currentTick) return;
  grabs.set(endo.id, { endo, prey, ticks: 0, phase: "strike" });
  setProp(endo, "mazacraft:pose", "strike");
  sound(endo.dimension, "mob.nautilus.dash", endo.location, 0.8, 0.7);
}

function release(id, cooldown = 60) {
  const g = grabs.get(id);
  if (!g) return;
  grabs.delete(id);
  rest.set(id, system.currentTick + cooldown);
  if (valid(g.endo)) setProp(g.endo, "mazacraft:pose", "none");
}

function holdTick(g) {
  const { endo, prey } = g;
  g.ticks++;
  if (g.phase === "strike") {
    if (g.ticks < STRIKE_TICKS) return;
    // Did the lunge reach it?
    if (dist(prey.location, ahead(endo, HOLD - 0.3, 0.2)) > 3.6) return release(endo.id, 30);
    g.phase = "hold";
    g.ticks = 0;
    setProp(endo, "mazacraft:pose", "grab");
    return;
  }
  const player = isPlayer(prey);
  if (g.ticks > (player ? HOLD_PLAYER : HOLD_PREY)) return release(endo.id);
  // Held at the mouth, among the tentacles.
  const at = ahead(endo, HOLD, player ? -0.6 : 0.15);
  if (dist(prey.location, at) > 4) return release(endo.id); // pulled away somehow
  if (!player || dist(prey.location, at) > 0.8) {
    try {
      prey.teleport(at, { keepVelocity: false });
    } catch {
      return release(endo.id);
    }
  }
  if (player && g.ticks % 20 === 1) {
    try {
      prey.addEffect("slowness", 30, { amplifier: 2, showParticles: false });
    } catch {
      // Fine.
    }
  }
  if (g.ticks % BITE_EVERY === 0) {
    try {
      const bite = player ? Math.max(1, Math.round(2 * difficultyScale())) : 3;
      prey.applyDamage(bite, { cause: EntityDamageCause.entityAttack, damagingEntity: endo });
      sound(endo.dimension, "mob.nautilus.eat", at, 0.9, 0.6);
    } catch {
      return release(endo.id);
    }
  }
}

function startJet(endo, force = false) {
  if (jets.has(endo.id)) return;
  if (!force && (rest.get(endo.id) ?? 0) > system.currentTick && !grabs.has(endo.id)) return;
  release(endo.id, 0);
  jets.set(endo.id, { endo, ticks: 0 });
  setProp(endo, "mazacraft:pose", "jet");
}

function jetTick(j) {
  const { endo } = j;
  if (JET_PULSES.includes(j.ticks)) {
    const h = heading(endo);
    try {
      // Water squirts forward; the animal shoots backwards, shell first.
      endo.applyImpulse({ x: -h.x * 0.75, y: 0.02, z: -h.z * 0.75 });
    } catch {
      // Fine.
    }
    const v = new MolangVariableMap();
    v.setFloat("variable.dx", h.x);
    v.setFloat("variable.dz", h.z);
    particle(endo.dimension, "mazacraft:jet_bubbles", ahead(endo, 1.2, 0.2), v);
    sound(endo.dimension, "mob.nautilus.dash", endo.location, 1, 0.5 + j.ticks * 0.01);
  }
  j.ticks++;
  if (j.ticks >= JET_TICKS) {
    jets.delete(endo.id);
    rest.set(endo.id, system.currentTick + JET_COOLDOWN);
    setProp(endo, "mazacraft:pose", "none");
  }
}

system.runInterval(() => {
  for (const [id, g] of [...grabs]) {
    if (!valid(g.endo) || !valid(g.prey)) {
      release(id);
      continue;
    }
    holdTick(g);
  }
  for (const [id, j] of [...jets]) {
    if (!valid(j.endo)) {
      jets.delete(id);
      continue;
    }
    jetTick(j);
  }
  // Tidy the cool-down list now and then.
  if (system.currentTick % 1200 === 0) {
    for (const [id, t] of [...rest]) if (t < system.currentTick) rest.delete(id);
  }
}, 1);

// Its bite landed: the tentacles go for the victim.
world.afterEvents.entityHitEntity.subscribe(({ damagingEntity, hitEntity }) => {
  try {
    if (damagingEntity.typeId !== ENDOCERAS || hitEntity.typeId === ENDOCERAS) return;
  } catch {
    return;
  }
  startGrab(damagingEntity, hitEntity);
});

// Hurt: a held player has struggled free; and it may jet away.
world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource }) => {
  try {
    if (hurtEntity.typeId !== ENDOCERAS) return;
  } catch {
    return;
  }
  const by = damageSource.damagingEntity;
  const g = grabs.get(hurtEntity.id);
  const struggled = g && by && g.prey === by;
  // Struggled free: it lets go and shoots away from the fight.
  if (struggled) return startJet(hurtEntity, true);
  if (!by && !damageSource.damagingProjectile) return; // drowning, lava...
  const low = healthFraction(hurtEntity) <= 0.5;
  if (low || Math.random() < 0.35) startJet(hurtEntity);
});

// When the world loads, anything mid-pose goes back to rest.
system.runTimeout(() => {
  for (const e of all(ENDOCERAS)) setProp(e, "mazacraft:pose", "none");
}, 40);
