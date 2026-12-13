// The Amethyst Golem (V14): a geode giant that guards your base. Build it by
// stacking two amethyst blocks on their own and placing an amethyst cluster
// on top. It stands guard round the spot where it was built:
//   * when a hostile mob comes within 16 blocks, its amethyst heart and eyes
//     light up and it rings like a struck geode, so you hear trouble coming
//     (and keeps chiming while there is any);
//   * it hurls amethyst shards at hostile mobs it can see, up to 14 blocks
//     away. The shards never hurt players, pets, villagers or other golems;
//   * when mobs crowd round it, a creeper gets close, or something hits it,
//     it slams the ground: a resonance shockwave that hurts and throws back
//     every hostile mob nearby. Each slam costs one of the amethyst clusters
//     on its back; they grow back slowly (one every 30 seconds), or feed it
//     amethyst shards to grow one at once.
// It leaves endermen, piglins, zombified piglins and the warden alone.
// Right-click it with an amethyst shard to heal it and grow a crystal.
// No text on screen.

import { EntityDamageCause, GameMode, MolangVariableMap, system, world } from "@minecraft/server";
import {
  bits,
  brain,
  face,
  flat,
  isLeashed,
  particle,
  passable,
  register,
  rest,
  runJob,
  setAction,
  setHome,
  sound,
  startJob,
  v3,
} from "./common.js";

export const AMETHYST = "mazacraft:amethyst_golem";
export const SHARD = "mazacraft:amethyst_shard";
const GUARD = 16;
const SHOOT_RANGE = 14;
const SHOT_EVERY = 24;
const SHOT_SPEED = 1.6;
const SHOT_GRAVITY = 0.02;
const SHOT_AT = 6; // ticks into the throw when the shard leaves its hand
const SHOT_TICKS = 12;
const SLAM_AT = 10;
const SLAM_TICKS = 18;
const SLAM_TRIGGER = 4.5;
const SLAM_REACH = 6;
const SLAM_DAMAGE = 6;
const SLAM_COOLDOWN = 60;
export const MAX_CRYSTALS = 6;
const REGROW = 600;
const CHIME_EVERY = 60;
const HOME_R = 8;
const SPEED = 0.09;
const HEIGHT = 3;
const NEUTRAL = new Set([
  "minecraft:enderman",
  "minecraft:piglin",
  "minecraft:zombie_pigman",
  "minecraft:warden",
  "minecraft:creaking",
]);

function crystals(e) {
  try {
    return e.getProperty("mazacraft:crystals") ?? 0;
  } catch (err) {
    return 0;
  }
}
function setCrystals(e, n) {
  try {
    e.setProperty("mazacraft:crystals", Math.max(0, Math.min(MAX_CRYSTALS, n)));
  } catch (err) {
    // Gone.
  }
}
function setAlert(e, on) {
  try {
    if (e.getProperty("mazacraft:alert") !== on) e.setProperty("mazacraft:alert", on);
  } catch (err) {
    // Gone.
  }
}

function isHostile(t) {
  try {
    if (!t.isValid || NEUTRAL.has(t.typeId)) return false;
    return !!t.getComponent("minecraft:type_family")?.hasTypeFamily("monster");
  } catch (err) {
    return false;
  }
}

function threats(e) {
  try {
    return e.dimension
      .getEntities({ families: ["monster"], location: e.location, maxDistance: GUARD })
      .filter((t) => !NEUTRAL.has(t.typeId) && t.isValid);
  } catch (err) {
    return [];
  }
}

function dist(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
}

function hand(e) {
  const l = e.location;
  return v3(l.x, l.y + 2.4, l.z);
}

function aimPoint(t) {
  try {
    const h = t.getHeadLocation();
    return v3(h.x, h.y - 0.25, h.z);
  } catch (err) {
    const l = t.location;
    return v3(l.x, l.y + 0.8, l.z);
  }
}

// Can it see the target (no solid block between its hand and the target)?
function canSee(e, t) {
  const from = hand(e);
  const to = aimPoint(t);
  const d = dist(from, to);
  if (d < 0.5) return true;
  try {
    const hit = e.dimension.getBlockFromRay(from, v3((to.x - from.x) / d, (to.y - from.y) / d, (to.z - from.z) / d), {
      maxDistance: d,
      includeLiquidBlocks: false,
      includePassableBlocks: false,
    });
    return !hit;
  } catch (err) {
    return false;
  }
}

// ------------------------------------------------------------------ shards
/** shard id -> tick it was thrown */
const flying = new Map();

function throwShard(e, t) {
  if (!t.isValid) return;
  const from = hand(e);
  let to = aimPoint(t);
  let d = dist(from, to);
  // Lead a moving target a little.
  try {
    const v = t.getVelocity();
    const ticks = d / SHOT_SPEED;
    to = v3(to.x + v.x * ticks, to.y, to.z + v.z * ticks);
    d = dist(from, to);
  } catch (err) {
    // Standing still then.
  }
  const ticks = d / SHOT_SPEED;
  const vel = v3(
    ((to.x - from.x) / d) * SHOT_SPEED,
    ((to.y - from.y) / d) * SHOT_SPEED + 0.5 * SHOT_GRAVITY * ticks,
    ((to.z - from.z) / d) * SHOT_SPEED,
  );
  let shard;
  try {
    shard = e.dimension.spawnEntity(SHARD, v3(from.x + vel.x * 0.5, from.y + vel.y * 0.5, from.z + vel.z * 0.5));
  } catch (err) {
    return;
  }
  flying.set(shard.id, system.currentTick);
  try {
    const p = shard.getComponent("minecraft:projectile");
    p.owner = e;
    p.shoot(vel, { uncertainty: 0 });
  } catch (err) {
    try {
      shard.applyImpulse(vel);
    } catch (err2) {
      // Gone.
    }
  }
  sound(e.dimension, "hit.amethyst_cluster", from, 1, 1.3);
  sound(e.dimension, "chime.amethyst_block", from, 0.6, 1.4 + Math.random() * 0.3);
}

// Shards that missed and flew off.
system.runInterval(() => {
  const now = system.currentTick;
  for (const [id, t] of [...flying]) {
    if (now - t < 80) continue;
    flying.delete(id);
    try {
      world.getEntity(id)?.remove();
    } catch (err) {
      // Gone.
    }
  }
}, 20);

function shatter(dim, loc) {
  bits(dim, "mazacraft:amethyst_bits", loc, 10, 0.15);
  sound(dim, "break.amethyst_cluster", loc, 0.7, 1.4);
}

world.afterEvents.projectileHitEntity.subscribe(({ projectile, dimension, location }) => {
  if (projectile?.typeId !== SHARD) return;
  shatter(dimension, location);
});
world.afterEvents.projectileHitBlock.subscribe(({ projectile, dimension, location }) => {
  if (projectile?.typeId !== SHARD) return;
  shatter(dimension, location);
  system.run(() => {
    try {
      if (projectile.isValid) projectile.remove();
    } catch (err) {
      // Gone.
    }
  });
});

// Shards and slams only ever hurt hostile mobs.
world.beforeEvents.entityHurt.subscribe((event) => {
  const src = event.damageSource;
  const fromShard = src.damagingProjectile?.typeId === SHARD;
  const fromGolem = src.damagingEntity?.typeId === AMETHYST;
  if (!fromShard && !fromGolem) return;
  if (!isHostile(event.hurtEntity)) event.cancel = true;
});

// ------------------------------------------------------------------ slam
function slam(e, b) {
  const dim = e.dimension;
  const l = e.location;
  try {
    const m = new MolangVariableMap();
    dim.spawnParticle("mazacraft:resonance_ring", v3(l.x, l.y + 0.15, l.z), m);
  } catch (err) {
    // Not loaded.
  }
  bits(dim, "mazacraft:amethyst_bits", v3(l.x, l.y + 0.2, l.z), 30, 0.8);
  sound(dim, "resonate.amethyst_block", l, 2, 0.6);
  sound(dim, "break.amethyst_block", l, 1.2, 0.5);
  sound(dim, "dig.stone", l, 1, 0.5);
  for (const t of threats(e)) {
    const d = flat(t.location, l);
    if (d > SLAM_REACH || Math.abs(t.location.y - l.y) > 3) continue;
    try {
      t.applyDamage(SLAM_DAMAGE, { cause: EntityDamageCause.entityAttack, damagingEntity: e });
    } catch (err) {
      // Immune.
    }
    try {
      const k = d < 0.1 ? 1 : 1 / d;
      const push = 2.4 * (1 - d / (SLAM_REACH * 1.5));
      t.applyKnockback(v3((t.location.x - l.x) * k * push, 0, (t.location.z - l.z) * k * push), 0.55);
    } catch (err) {
      // Can't be pushed.
    }
  }
  // One of the clusters on its back shatters.
  const n = crystals(e);
  setCrystals(e, n - 1);
  b.regrow = 0;
  bits(dim, "mazacraft:amethyst_bits", v3(l.x, l.y + 2.4, l.z + 0.3), 16, 0.4);
  sound(dim, "break.amethyst_cluster", v3(l.x, l.y + 2.4, l.z), 1, 0.9);
}

// ------------------------------------------------------------------ brain
function strikeTick(e, b) {
  const s = b.strike;
  s.t++;
  if (s.kind === "shoot") {
    if (s.target?.isValid) face(e, s.target.location);
    if (s.t === SHOT_AT) throwShard(e, s.target);
    if (s.t >= SHOT_TICKS) b.strike = undefined;
  } else {
    if (s.t === SLAM_AT) slam(e, b);
    if (s.t >= SLAM_TICKS) b.strike = undefined;
  }
  if (!b.strike) setAction(e, "idle");
}

function startStrike(e, b, kind, target) {
  b.strike = { kind, target, t: 0 };
  if (b.job) b.job = undefined;
  rest(e, b, false);
  if (target) face(e, target.location);
  setAction(e, kind);
}

register(AMETHYST, (e, b) => {
  const now = system.currentTick;
  // A lead moves its post: wherever it's let go becomes home.
  if (isLeashed(e)) {
    b.leashed = true;
    setAlert(e, false);
    return;
  }
  if (b.leashed) {
    b.leashed = false;
    setHome(e, b, e.location);
  }
  // Crystals grow back.
  const n = crystals(e);
  if (n < MAX_CRYSTALS) {
    b.regrow = (b.regrow ?? 0) + 1;
    if (b.regrow >= REGROW) {
      b.regrow = 0;
      setCrystals(e, n + 1);
      const l = e.location;
      bits(e.dimension, "mazacraft:amethyst_bits", v3(l.x, l.y + 2.4, l.z + 0.3), 8, 0.3);
      sound(e.dimension, "place.amethyst_cluster", l, 0.8, 1.1);
    }
  }
  if (b.strike) return strikeTick(e, b);
  if ((now + b.think) % 5 !== 0) {
    if (b.job) runJob(e, b, SPEED, HEIGHT);
    return;
  }
  const near = threats(e);
  const alert = near.length > 0;
  setAlert(e, alert);
  if (!alert) {
    if (b.alerted) {
      b.alerted = false;
      rest(e, b, true);
    }
    // Strayed from its post: walk back.
    if (!b.job && flat(e.location, b.home) > HOME_R) {
      startJob(e, b, { goal: b.home, reach: 2, duration: 1, hitAt: 99, action: "idle" });
    }
    if (b.job) runJob(e, b, SPEED, HEIGHT);
    else if (b.roaming === false) rest(e, b, true); // home again: potter about
    return;
  }
  // Trouble.
  if (!b.alerted || now - (b.chimed ?? 0) >= CHIME_EVERY) {
    sound(e.dimension, "chime.amethyst_block", e.location, b.alerted ? 2.5 : 4, 0.7 + Math.random() * 0.2);
    if (!b.alerted) sound(e.dimension, "resonate.amethyst_block", e.location, 3, 0.8);
    b.chimed = now;
  }
  b.alerted = true;
  if (b.job) b.job = undefined;
  rest(e, b, false);
  setAction(e, "idle");
  const l = e.location;
  const close = near.filter((t) => flat(t.location, l) <= SLAM_TRIGGER && Math.abs(t.location.y - l.y) < 3);
  const creeper = near.some((t) => t.typeId === "minecraft:creeper" && flat(t.location, l) <= 5);
  const struck = now - (b.struckAt ?? -999) < 40;
  if (crystals(e) > 0 && now >= (b.slamReady ?? 0) && close.length && (close.length >= 2 || creeper || struck)) {
    b.slamReady = now + SLAM_COOLDOWN;
    return startStrike(e, b, "slam");
  }
  if (now < (b.shotReady ?? 0)) return;
  const targets = near
    .filter((t) => dist(t.location, l) <= SHOOT_RANGE)
    .sort((a, c) => dist(a.location, l) - dist(c.location, l));
  const target = targets.find((t) => canSee(e, t));
  if (!target) return;
  b.shotReady = now + SHOT_EVERY;
  startStrike(e, b, "shoot", target);
});

// Something hit it: it slams next time it can.
world.afterEvents.entityHurt.subscribe(({ hurtEntity, damageSource }) => {
  if (hurtEntity.typeId !== AMETHYST) return;
  const by = damageSource.damagingEntity;
  if (!by || !isHostile(by)) return;
  brain(hurtEntity).struckAt = system.currentTick;
});

// ------------------------------------------------------------------ players
world.beforeEvents.playerInteractWithEntity.subscribe((event) => {
  const { player, target, itemStack } = event;
  if (target?.typeId !== AMETHYST || itemStack?.typeId !== "minecraft:amethyst_shard") return;
  event.cancel = true;
  system.run(() => {
    if (!player.isValid || !target.isValid) return;
    const inv = player.getComponent("minecraft:inventory")?.container;
    const slot = player.selectedSlotIndex;
    const held = inv?.getItem(slot);
    if (!held || held.typeId !== "minecraft:amethyst_shard") return;
    const health = target.getComponent("minecraft:health");
    const hurt = health && health.currentValue < health.effectiveMax;
    const n = crystals(target);
    if (!hurt && n >= MAX_CRYSTALS) return;
    if (hurt) health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + 6));
    if (n < MAX_CRYSTALS) setCrystals(target, n + 1);
    const l = target.location;
    bits(target.dimension, "mazacraft:amethyst_bits", v3(l.x, l.y + 2.2, l.z), 10, 0.4);
    particle(target.dimension, "minecraft:villager_happy", v3(l.x, l.y + 2.6, l.z));
    sound(target.dimension, "place.amethyst_cluster", l, 1, 1.2);
    if (player.getGameMode() !== GameMode.Creative) {
      if (held.amount > 1) {
        held.amount--;
        inv.setItem(slot, held);
      } else inv.setItem(slot, undefined);
    }
  });
});

// ------------------------------------------------------------------ building
// Two amethyst blocks stacked on their own with an amethyst cluster on top.
function standsAlone(blk) {
  return [blk.north(), blk.south(), blk.east(), blk.west()].every((n) => n && (passable(n) || n.isLiquid));
}

world.afterEvents.playerPlaceBlock.subscribe(({ block, player }) => {
  if (block.typeId !== "minecraft:amethyst_cluster") return;
  const top = block.below();
  const bottom = top?.below();
  if (!top || !bottom || top.typeId !== "minecraft:amethyst_block" || bottom.typeId !== "minecraft:amethyst_block") return;
  if (!standsAlone(top) || !standsAlone(bottom)) return;
  const dim = block.dimension;
  const at = v3(bottom.x + 0.5, bottom.y, bottom.z + 0.5);
  block.setType("minecraft:air");
  top.setType("minecraft:air");
  bottom.setType("minecraft:air");
  bits(dim, "mazacraft:amethyst_bits", v3(at.x, at.y + 1, at.z), 40, 0.5);
  sound(dim, "break.amethyst_block", at, 1, 0.7);
  sound(dim, "resonate.amethyst_block", at, 1.5, 0.8);
  try {
    const golem = dim.spawnEntity(AMETHYST, at);
    golem.teleport(at, { facingLocation: v3(player.location.x, at.y + 1.5, player.location.z) });
    setHome(golem, brain(golem), at);
    particle(dim, "minecraft:villager_happy", v3(at.x, at.y + 2.4, at.z));
  } catch (err) {
    // Couldn't spawn here.
  }
});
