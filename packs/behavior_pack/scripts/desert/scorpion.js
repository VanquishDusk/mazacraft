// The Scorpion (V10). Not a spider: it hunts by night and glows under the
// moon, and by day it digs into the sand and waits with only the tip of its
// stinger showing. Walk past without sneaking and it bursts out at you.
//
// Its real weapon is the tail: it rears it back (a clear wind-up, it stops
// and the bulb trembles), then stabs forward over its head. Step out of the
// way or take the venom. Its pincers can also clamp you, holding you still
// for the sting. A tame fennec fox sniffs buried scorpions out, dazed.
//
// Antivenom (glass bottle + stinger + cactus) cures poison and keeps it off
// for five minutes. Fennec foxes never get poisoned.

import { EntityDamageCause, ItemStack, system, world } from "@minecraft/server";
import {
  DIMS, FENNEC, NOT_PLAYING, SCORPION, burst, dist, facing, foxPose, isNight, isTamed, onSand, setPose, sound,
} from "./common.js";

const TICK = 2;
const SIGHT = 10; // matches nearest_attackable_target
const STING_REACH = 3.6;
const AMBUSH_RANGE = 4.5;
const SNIFF_RANGE = 5;
const WINDUP = 12;
const ANTIVENOM = "mazacraft:antivenom_until";

/** id -> state. phase: walk | burrowing | buried | emerging | windup | sting | clamp */
const S = new Map();

function stateOf(sc, now) {
  let st = S.get(sc.id);
  if (!st) {
    const buried = sc.getProperty("mazacraft:pose") === "buried";
    st = { phase: buried ? "buried" : "walk", at: now, cd: now + 40, clampCd: now, calm: now, target: undefined, seen: now };
    if (!buried) setPose(sc, "none");
    S.set(sc.id, st);
  }
  st.seen = now;
  return st;
}

function enter(sc, st, phase, pose, now) {
  st.phase = phase;
  st.at = now;
  setPose(sc, pose);
}

function players(sc, range) {
  return sc.dimension.getPlayers({ location: sc.location, maxDistance: range, excludeGameModes: NOT_PLAYING });
}

/** The nearest thing it would go for: a player, or a fennec that came too close. */
function prey(sc) {
  let best;
  let bd = SIGHT;
  for (const p of players(sc, SIGHT)) {
    const d = dist(p.location, sc.location);
    if (d < bd) {
      bd = d;
      best = p;
    }
  }
  if (!best) {
    for (const f of sc.dimension.getEntities({ type: FENNEC, location: sc.location, maxDistance: 5 })) {
      best = f;
      break;
    }
  }
  return best;
}

function difficultyScale() {
  const d = String(world.getDifficulty()).toLowerCase();
  return d === "hard" ? 1.5 : d === "easy" ? 0.75 : 1;
}

// ---------------------------------------------------------------- burrowing
function startBurrow(sc, st, now) {
  try {
    sc.clearVelocity();
  } catch (err) {
    // Fine.
  }
  sc.triggerEvent("mazacraft:burrow");
  enter(sc, st, "burrowing", "burrow", now);
  burst(sc.dimension, sc.location, "mazacraft:sand_spray", 14, 0.35);
  sound(sc.dimension, "dig.sand", sc.location, 0.8, 0.9);
}

function emerge(sc, st, now, target, dazed) {
  sc.triggerEvent("mazacraft:emerge");
  enter(sc, st, "emerging", "emerge", now);
  st.target = target?.id;
  st.dazed = !!dazed;
  const at = sc.location;
  burst(sc.dimension, at, "mazacraft:sand_spray", 26, 0.5);
  sound(sc.dimension, "dig.sand", at, 1, 0.7);
  sound(sc.dimension, "mob.silverfish.say", at, 1, dazed ? 0.9 : 0.45);
  if (dazed) {
    sc.addEffect("slowness", 60, { amplifier: 2, showParticles: true });
    sc.addEffect("weakness", 60, { amplifier: 0, showParticles: true });
    st.cd = now + 80;
  } else {
    st.cd = now; // it comes out stinging
  }
  st.calm = now;
}

// ---------------------------------------------------------------- the sting
function windup(sc, st, target, now) {
  st.target = target.id;
  enter(sc, st, "windup", "windup", now);
  // It stops to rear back. That pause is the player's warning.
  sc.addEffect("slowness", WINDUP + 4, { amplifier: 6, showParticles: false });
  sound(sc.dimension, "mob.silverfish.say", sc.location, 1, 0.4);
}

function strike(sc, st, now) {
  enter(sc, st, "sting", "sting", now);
  st.cd = now + 60 + Math.floor(Math.random() * 30);
  const target = st.target && world.getEntity(st.target);
  if (!target || !target.isValid || target.dimension.id !== sc.dimension.id) return;
  const d = dist(target.location, sc.location);
  if (d > STING_REACH || facing(sc, target.location) < 0.35) {
    sound(sc.dimension, "mob.armadillo.step", sc.location, 1, 0.6); // the tail slaps the sand
    return;
  }
  const k = difficultyScale();
  try {
    target.applyDamage(Math.round(4 * k), { cause: EntityDamageCause.entityAttack, damagingEntity: sc });
    target.addEffect("poison", Math.round(110 * k), { amplifier: 1 });
  } catch (err) {
    // Immune or gone.
  }
  const at = target.location;
  burst(sc.dimension, { x: at.x, y: at.y + 1, z: at.z }, "mazacraft:venom_drip", 10, 0.3);
  sound(sc.dimension, "mob.bee.sting", at, 1, 0.6);
}

// ---------------------------------------------------------------- per tick
function step(sc, now, night) {
  const st = stateOf(sc, now);
  if (sc.getProperty("mazacraft:glow") !== night) sc.setProperty("mazacraft:glow", night);
  const age = now - st.at;
  switch (st.phase) {
    case "walk": {
      const p = prey(sc);
      if (p) {
        st.calm = now;
        const d = dist(p.location, sc.location);
        if (now >= st.cd && d <= STING_REACH - 0.3 && facing(sc, p.location) > 0.3) windup(sc, st, p, now);
      } else if (!night && now - st.calm > 120 && Math.random() < 0.04 && onSand(sc)) {
        startBurrow(sc, st, now);
      }
      break;
    }
    case "burrowing":
      if (age >= 20) enter(sc, st, "buried", "buried", now);
      break;
    case "buried": {
      // Sneak and it never notices you.
      const walker = players(sc, AMBUSH_RANGE).find((p) => !p.isSneaking);
      if (walker) {
        emerge(sc, st, now, walker, false);
        break;
      }
      for (const fox of sc.dimension.getEntities({ type: FENNEC, location: sc.location, maxDistance: SNIFF_RANGE })) {
        if (!isTamed(fox)) continue;
        foxPose(fox, "alert", 30, now);
        sound(fox.dimension, "mob.fox.screech", fox.location, 0.8, 1.5);
        emerge(sc, st, now, fox, true);
        return;
      }
      if (night && Math.random() < 0.01) emerge(sc, st, now, undefined, false);
      break;
    }
    case "emerging":
      if (age >= 14) {
        enter(sc, st, "walk", "none", now);
        const t = st.target && world.getEntity(st.target);
        if (t && t.isValid && !st.dazed && dist(t.location, sc.location) <= STING_REACH + 0.5) windup(sc, st, t, now);
      }
      break;
    case "windup":
      if (age >= WINDUP) strike(sc, st, now);
      break;
    case "sting":
      if (age >= 10) enter(sc, st, "walk", "none", now);
      break;
    case "clamp":
      if (age >= 16) {
        enter(sc, st, "walk", "none", now);
        st.cd = Math.min(st.cd, now + 4); // pinch, then sting
      }
      break;
    default:
      enter(sc, st, "walk", "none", now);
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  const night = isNight();
  for (const id of DIMS) {
    let dim;
    try {
      dim = world.getDimension(id);
    } catch (err) {
      continue;
    }
    for (const sc of dim.getEntities({ type: SCORPION })) {
      try {
        step(sc, now, night);
      } catch (err) {
        // Unloaded mid-step.
      }
    }
  }
  if (now % 200 === 0) for (const [id, st] of S) if (now - st.seen > 200) S.delete(id);
}, TICK);

// Pincers: a melee hit can clamp on and hold the victim for the sting.
world.afterEvents.entityHitEntity.subscribe(({ damagingEntity, hitEntity }) => {
  if (damagingEntity?.typeId !== SCORPION || !hitEntity?.isValid) return;
  const now = system.currentTick;
  const st = stateOf(damagingEntity, now);
  if (st.phase !== "walk" || now < st.clampCd || Math.random() > 0.35) return;
  st.clampCd = now + 100;
  st.target = hitEntity.id;
  enter(damagingEntity, st, "clamp", "clamp", now);
  try {
    hitEntity.addEffect("slowness", 30, { amplifier: 3 });
  } catch (err) {
    // Fine.
  }
  sound(damagingEntity.dimension, "mob.fox.bite", hitEntity.location, 0.9, 0.55);
});

// Hit a buried scorpion and it comes straight out.
world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource }) => {
  if (hurtEntity?.typeId !== SCORPION || !hurtEntity.isValid) return;
  const now = system.currentTick;
  const st = stateOf(hurtEntity, now);
  st.calm = now;
  if (st.phase === "buried" || st.phase === "burrowing") emerge(hurtEntity, st, now, damageSource?.damagingEntity, false);
});

// ---------------------------------------------------------------- venom immunity
function isPoison(effectType) {
  return String(effectType).replace("minecraft:", "") === "poison";
}

world.beforeEvents.effectAdd.subscribe((ev) => {
  if (!isPoison(ev.effectType)) return;
  const e = ev.entity;
  if (e.typeId === FENNEC) {
    ev.cancel = true;
    return;
  }
  if (e.typeId !== "minecraft:player") return;
  const until = e.getDynamicProperty(ANTIVENOM);
  if (typeof until === "number" && world.getAbsoluteTime() < until) ev.cancel = true;
});

function giveBottle(player) {
  system.run(() => {
    try {
      if (!player.isValid) return;
      const left = player.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack("minecraft:glass_bottle", 1));
      if (left) player.dimension.spawnItem(left, player.location);
    } catch (err) {
      // Gone.
    }
  });
}

system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
  itemComponentRegistry.registerCustomComponent("mazacraft:antivenom", {
    onConsume({ source }, { params }) {
      if (!source) return;
      const seconds = /** @type {any} */ (params)?.seconds ?? 300;
      try {
        source.removeEffect("poison");
        source.setDynamicProperty(ANTIVENOM, world.getAbsoluteTime() + seconds * 20);
      } catch (err) {
        // Not a player.
      }
      if (source.typeId === "minecraft:player") giveBottle(source);
    },
  });
});
