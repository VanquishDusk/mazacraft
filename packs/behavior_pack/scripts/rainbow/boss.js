// Biaurelia, the giant rainbow jellyfish that rules the Rainbow Dimension.
//
// Summoning: use a Prismatic Pearl in the Rainbow Dimension. A ritual plays
// where you stand and Biaurelia slowly descends from the sky.
//
// The fight (all driven from here; the entity file only holds stats):
//   Phase 1  Drifts around the arena firing fans of Prism Bolts, and dives
//            down to sting anything underneath it (the melee window).
//            Hit a Prism Bolt to knock it back into her for big damage.
//   2/3 hp   Rises inside a shield and releases Jellylings. Kill them all to
//            shatter the shield; she drops, stunned and taking extra damage.
//   Phase 2  Adds Rainbow Rain (glowing circles under each player become
//            beams of light a moment later) and tentacles that pull you in.
//   1/3 hp   Shield and Jellylings again.
//   Phase 3  Faster everything, plus Bell Slam (rises, tracks a player and
//            plunges into the ground) and Prism Shockwaves (rings racing
//            along the ground - jump over them).
//   Death    A six-second death: she spins, flails and strobes, swells as
//            her heartbeat speeds up, then bursts into a huge rainbow
//            explosion and showers loot.
//
// No text is ever shown on screen; everything is told with particles,
// sounds, screen flashes and the boss bar.

import { EntityDamageCause, GameMode, ItemStack, MolangVariableMap, system, world } from "@minecraft/server";
import { RAINBOW_ID } from "./dimension.js";

const BOSS = "mazacraft:biaurelia";
const JELLYLING = "mazacraft:jellyling";
const BOLT = "mazacraft:prism_bolt";

const MAX_HP = 600;
const HOVER = 9; // blocks above the arena floor (to the tentacle tips)
const LEASH = 20; // how far she strays from the arena centre
const ARENA = 48; // players within this of the centre are in the fight
const CORE_Y = 4.6; // her glowing core, above her position
const PHASE_FLOOR = { 1: (MAX_HP * 2) / 3, 2: MAX_HP / 3, 3: 0 };

const DIMENSIONS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end", RAINBOW_ID];

// ------------------------------------------------------------------ utils
function v3(x, y, z) {
  return { x, y, z };
}
function add(a, b) {
  return v3(a.x + b.x, a.y + b.y, a.z + b.z);
}
function sub(a, b) {
  return v3(a.x - b.x, a.y - b.y, a.z - b.z);
}
function scale(a, s) {
  return v3(a.x * s, a.y * s, a.z * s);
}
function len(a) {
  return Math.hypot(a.x, a.y, a.z);
}
function norm(a) {
  const l = len(a) || 1;
  return scale(a, 1 / l);
}
function flatDist(a, b) {
  return Math.hypot(a.x - b.x, a.z - b.z);
}
function rand(lo, hi) {
  return lo + Math.random() * (hi - lo);
}
function randInt(lo, hi) {
  return Math.floor(rand(lo, hi + 1));
}
function pick(list) {
  return list[Math.floor(Math.random() * list.length)];
}

function vars(values) {
  const m = new MolangVariableMap();
  for (const [k, v] of Object.entries(values)) m.setFloat(`variable.${k}`, v);
  return m;
}
function fx(dim, id, loc, values = {}) {
  try {
    dim.spawnParticle(id, loc, vars(values));
  } catch (e) {
    // Location not loaded.
  }
}
function spark(dim, loc, count, speed, size = 0.5) {
  fx(dim, "mazacraft:prism_spark", loc, { count, speed, size });
}
function ring(dim, loc, radius) {
  fx(dim, "mazacraft:prism_ring", loc, { radius });
}
function beam(dim, loc, height) {
  fx(dim, "mazacraft:prism_beam", loc, { height });
}
function sound(dim, id, loc, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch (e) {
    // Location not loaded.
  }
}
function shake(dim, loc, radius, intensity, seconds) {
  try {
    dim.runCommand(
      `camerashake add @a[x=${loc.x.toFixed(1)},y=${loc.y.toFixed(1)},z=${loc.z.toFixed(1)},r=${radius}] ${intensity} ${seconds} positional`
    );
  } catch (e) {
    // No one there.
  }
}

// The floor under (x, fromY, z): the first solid block straight down.
function groundY(dim, x, z, fromY) {
  try {
    const below = dim.getBlockBelow(v3(x, fromY, z), { maxDistance: 64, includeLiquidBlocks: true });
    if (below) return below.y + 1;
    const top = dim.getTopmostBlock({ x: Math.floor(x), z: Math.floor(z) });
    if (top) return top.y + 1;
  } catch (e) {
    // Unloaded.
  }
  return Math.floor(fromY);
}
function feet(entity) {
  return groundY(entity.dimension, entity.location.x, entity.location.z, entity.location.y + 0.5);
}

function fighters(dim, center) {
  return dim.getPlayers({
    location: center,
    maxDistance: ARENA,
    excludeGameModes: [GameMode.Creative, GameMode.Spectator],
  });
}

function hurt(target, amount, boss) {
  try {
    target.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: boss });
  } catch (e) {
    // Target gone.
  }
}

function knock(target, from, horizontal, vertical) {
  const d = norm(v3(target.location.x - from.x, 0, target.location.z - from.z));
  try {
    target.applyKnockback({ x: d.x * horizontal, z: d.z * horizontal }, vertical);
  } catch (e) {
    // Target gone.
  }
}

function setProp(entity, id, value) {
  try {
    if (entity.getProperty(id) !== value) entity.setProperty(id, value);
  } catch (e) {
    // Entity gone.
  }
}

function health(entity) {
  return entity.getComponent("minecraft:health");
}

// ------------------------------------------------------------------ state
const bosses = new Map(); // entity id -> fight state

function stateFor(boss) {
  let s = bosses.get(boss.id);
  if (s) return s;
  let center;
  try {
    const raw = boss.getDynamicProperty("mazacraft:center");
    if (typeof raw === "string") center = JSON.parse(raw);
  } catch (e) {
    // No saved centre.
  }
  const pos = { ...boss.location };
  if (!center) {
    center = v3(pos.x, groundY(boss.dimension, pos.x, pos.z, pos.y), pos.z);
    boss.setDynamicProperty("mazacraft:center", JSON.stringify(center));
  }
  const savedMode = boss.getProperty("mazacraft:mode");
  const resume = savedMode === "dying" || savedMode === "intro" || savedMode === "shield";
  s = {
    center,
    pos,
    phase: boss.getProperty("mazacraft:phase") ?? 1,
    mode: resume ? savedMode : "idle",
    // A shield that was already up keeps its Jellylings instead of releasing more.
    t: savedMode === "shield" ? 31 : 0,
    tick: 0,
    angle: Math.random() * Math.PI * 2,
    cooldown: 60,
    lonely: 0,
    rings: [],
    strikes: [],
    data: {},
  };
  bosses.set(boss.id, s);
  if (!resume) setMode(boss, s, "idle");
  if (s.mode !== "shield") setProp(boss, "mazacraft:shielded", false);
  return s;
}

function setMode(boss, s, mode, data = {}) {
  s.mode = mode;
  s.t = 0;
  s.data = data;
  setProp(boss, "mazacraft:mode", mode);
}

function hoverY(s) {
  return s.center.y + HOVER;
}

function clampToArena(s, p) {
  const d = flatDist(p, s.center);
  if (d <= LEASH) return p;
  const k = LEASH / d;
  return v3(s.center.x + (p.x - s.center.x) * k, p.y, s.center.z + (p.z - s.center.z) * k);
}

function moveToward(boss, s, goal, maxStep) {
  const d = sub(goal, s.pos);
  const l = len(d);
  s.pos = l <= maxStep ? { ...goal } : add(s.pos, scale(d, maxStep / l));
  try {
    boss.teleport(s.pos, { keepVelocity: false, checkForBlocks: false });
  } catch (e) {
    // Chunk not loaded.
  }
  return l <= maxStep;
}

// --------------------------------------------------------------- bolts
const bolts = new Map(); // bolt id -> { vel, target, bossId, age, reflected, reflector, damage }

function fireBolt(boss, s, origin, dir, speed, target) {
  let bolt;
  try {
    bolt = boss.dimension.spawnEntity(BOLT, origin);
  } catch (e) {
    return;
  }
  bolts.set(bolt.id, {
    pos: { ...origin },
    vel: scale(norm(dir), speed),
    target,
    bossId: boss.id,
    age: 0,
    homing: [0, 0.004, 0.01, 0.016][s.phase],
    damage: 4 + s.phase,
  });
}

function volleyAt(boss, s, target, count, spread) {
  const origin = add(s.pos, v3(0, CORE_Y - 0.8, 0));
  const aim = norm(sub(add(target.location, v3(0, 1, 0)), origin));
  // Fan the bolts out sideways around the aim line, whatever the angle.
  const flat = Math.hypot(aim.x, aim.z);
  const side = flat > 0.05 ? v3(-aim.z / flat, 0, aim.x / flat) : v3(1, 0, 0);
  for (let i = 0; i < count; i++) {
    const a = count === 1 ? 0 : -spread / 2 + (spread * i) / (count - 1);
    const dir = add(aim, scale(side, Math.tan(a)));
    fireBolt(boss, s, origin, dir, 0.42 + 0.06 * s.phase, target);
  }
  sound(boss.dimension, "mob.breeze.shoot", origin, 1.5, 0.8 + 0.1 * s.phase);
  spark(boss.dimension, origin, 18, 3);
}

function popBolt(bolt, big) {
  const dim = bolt.dimension;
  const loc = bolt.location;
  spark(dim, loc, big ? 40 : 12, big ? 5 : 2.5, 0.2);
  sound(dim, big ? "random.explode" : "chime.amethyst_block", loc, big ? 0.6 : 1, big ? 1.6 : 1.3);
  bolts.delete(bolt.id);
  try {
    bolt.remove();
  } catch (e) {
    // Already gone.
  }
}

function tickBolt(bolt) {
  const b = bolts.get(bolt.id);
  if (!b) {
    // Left over from before a reload.
    try {
      bolt.remove();
    } catch (e) {
      // Gone.
    }
    return;
  }
  b.age++;
  const dim = bolt.dimension;
  const boss = world.getEntity(b.bossId);

  if (b.reflected) {
    if (!boss || !boss.isValid) return popBolt(bolt, false);
    const core = add(boss.location, v3(0, CORE_Y, 0));
    b.vel = scale(norm(sub(core, b.pos)), 0.9);
    if (len(sub(core, b.pos)) < 2.6) {
      popBolt(bolt, true);
      hurt(boss, 12, b.reflector?.isValid ? b.reflector : undefined);
      return;
    }
  } else {
    if (b.age > 200) return popBolt(bolt, false);
    const t = b.target;
    if (t?.isValid) {
      const want = scale(norm(sub(add(t.location, v3(0, 1, 0)), b.pos)), len(b.vel));
      b.vel = add(scale(b.vel, 1 - b.homing), scale(want, b.homing));
    }
    for (const p of dim.getPlayers({ location: b.pos, maxDistance: 2.5 })) {
      const body = add(p.location, v3(0, 1, 0));
      if (len(sub(body, b.pos)) < 1.25) {
        hurt(p, b.damage, boss?.isValid ? boss : undefined);
        return popBolt(bolt, false);
      }
    }
  }

  b.pos = add(b.pos, b.vel);
  try {
    const block = dim.getBlock(b.pos);
    if (block && !block.isAir && !block.isLiquid && !b.reflected) return popBolt(bolt, false);
    bolt.teleport(b.pos, { keepVelocity: false, checkForBlocks: false });
  } catch (e) {
    return popBolt(bolt, false);
  }
}

// Hitting a bolt sends it straight back into Biaurelia.
function reflectBolt(bolt, player) {
  const b = bolts.get(bolt.id);
  if (!b || b.reflected) return;
  b.reflected = true;
  b.reflector = player;
  sound(bolt.dimension, "random.orb", bolt.location, 1, 1.8);
  sound(bolt.dimension, "chime.amethyst_block", bolt.location, 1.5, 0.8);
  spark(bolt.dimension, bolt.location, 16, 3, 0.2);
}

// -------------------------------------------------------------- jellylings
function minionTag(boss) {
  return `mazacraft:minion_${boss.id}`;
}

function releaseJellylings(boss, s, count) {
  const dim = boss.dimension;
  for (let i = 0; i < count; i++) {
    const a = (Math.PI * 2 * i) / count;
    const loc = add(s.pos, v3(Math.cos(a) * 3, 2, Math.sin(a) * 3));
    try {
      const j = dim.spawnEntity(JELLYLING, loc);
      j.addTag(minionTag(boss));
      spark(dim, loc, 20, 2.5, 0.3);
    } catch (e) {
      // Couldn't spawn here.
    }
  }
  sound(dim, "bubble.pop", s.pos, 3, 0.6);
}

function jellylingsLeft(boss, s) {
  return boss.dimension.getEntities({ type: JELLYLING, tags: [minionTag(boss)], location: s.center, maxDistance: 96 })
    .length;
}

function clearMinions(boss) {
  const dim = boss.dimension;
  for (const j of dim.getEntities({ type: JELLYLING, tags: [minionTag(boss)] })) {
    spark(dim, j.location, 16, 2, 0.3);
    try {
      j.remove();
    } catch (e) {
      // Gone.
    }
  }
  for (const bolt of dim.getEntities({ type: BOLT })) {
    if (bolts.get(bolt.id)?.bossId === boss.id) popBolt(bolt, false);
  }
}

// ---------------------------------------------------------------- attacks
const ATTACKS = {
  1: [["volley", 5], ["sting", 4]],
  2: [["volley", 3], ["sting", 3], ["rain", 4]],
  3: [["volley", 2], ["sting", 1], ["rain", 2], ["slam", 3], ["pulse", 3]],
};
// Each new phase opens with its new attack.
const PHASE_OPENER = { 2: "rain", 3: "slam" };

function chooseAttack(s) {
  if (s.next) {
    const next = s.next;
    s.next = undefined;
    return next;
  }
  const table = ATTACKS[s.phase];
  let total = 0;
  for (const [, w] of table) total += w;
  let r = Math.random() * total;
  for (const [name, w] of table) {
    r -= w;
    if (r <= 0 && name !== s.last) return name;
  }
  return table[0][0];
}

// Shockwave ring racing outward along the ground. Jump to dodge it.
function startShockwave(dim, s, origin) {
  s.rings.push({ origin, r: 1, hit: new Set() });
  sound(dim, "mob.warden.sonic_boom", origin, 1.2, 1.3);
  shake(dim, origin, 24, 0.35, 0.6);
}

function tickShockwaves(boss, s) {
  const dim = boss.dimension;
  for (const w of s.rings) {
    w.r += 0.5;
    ring(dim, add(w.origin, v3(0, 0.25, 0)), w.r);
    for (const p of fighters(dim, s.center)) {
      if (w.hit.has(p.id)) continue;
      const d = flatDist(p.location, w.origin);
      if (Math.abs(d - w.r) < 0.9 && p.isOnGround && Math.abs(p.location.y - w.origin.y) < 4) {
        w.hit.add(p.id);
        hurt(p, 8, boss);
        knock(p, w.origin, 1.2, 0.45);
      }
    }
  }
  s.rings = s.rings.filter((w) => w.r < 26);
}

// Rainbow Rain: a warning circle under a player, then a beam of light.
function markStrike(dim, s, target) {
  const spot = v3(target.location.x, feet(target), target.location.z);
  s.strikes.push({ spot, t: 0 });
  sound(dim, "chime.amethyst_block", spot, 2, 0.7);
}

function tickStrikes(boss, s) {
  const dim = boss.dimension;
  const delay = s.phase >= 3 ? 24 : 30;
  for (const k of s.strikes) {
    k.t++;
    if (k.t < delay) {
      if (k.t % 3 === 0) ring(dim, add(k.spot, v3(0, 0.15, 0)), 2.2);
      if (k.t % 6 === 0) ring(dim, add(k.spot, v3(0, 0.15, 0)), 2.2 * (1 - k.t / delay));
    } else if (k.t === delay) {
      beam(dim, k.spot, 14);
      spark(dim, add(k.spot, v3(0, 0.5, 0)), 40, 5, 0.6);
      ring(dim, add(k.spot, v3(0, 0.2, 0)), 2.4);
      sound(dim, "beacon.deactivate", k.spot, 2, 1.6);
      sound(dim, "firework.blast", k.spot, 2, 0.8);
      for (const p of fighters(dim, s.center)) {
        if (flatDist(p.location, k.spot) < 2.3 && Math.abs(p.location.y - k.spot.y) < 4) {
          hurt(p, s.phase >= 3 ? 11 : 9, boss);
        }
      }
    }
  }
  s.strikes = s.strikes.filter((k) => k.t < delay + 1);
}

// ------------------------------------------------------------------ modes
function tickIntro(boss, s) {
  const dim = boss.dimension;
  const goal = v3(s.center.x, hoverY(s), s.center.z);
  if (s.t % 10 === 0) ring(dim, add(s.center, v3(0, 0.2, 0)), 3 + ((s.t / 10) % 6) * 2);
  if (s.t % 4 === 0) beam(dim, add(s.center, v3(0, 0, 0)), Math.max(2, s.pos.y - s.center.y));
  if (s.t % 30 === 0) sound(dim, "mob.warden.heartbeat", s.pos, 4, 0.6);
  if (moveToward(boss, s, goal, 0.22)) {
    spark(dim, add(s.pos, v3(0, CORE_Y, 0)), 120, 8, 2);
    ring(dim, add(s.center, v3(0, 0.3, 0)), 10);
    sound(dim, "mob.enderdragon.growl", s.pos, 4, 0.7);
    sound(dim, "beacon.activate", s.pos, 3, 0.6);
    shake(dim, s.pos, 40, 0.3, 1);
    setMode(boss, s, "idle");
    s.cooldown = 40;
  }
}

function tickIdle(boss, s, players) {
  s.angle += 0.010 + 0.004 * s.phase;
  const r = 10;
  const goal = v3(
    s.center.x + Math.cos(s.angle) * r,
    hoverY(s) + Math.sin(s.tick / 35) * 1.5,
    s.center.z + Math.sin(s.angle) * r
  );
  moveToward(boss, s, goal, 0.3);
  if (players.length === 0) return;
  if (--s.cooldown > 0) return;
  const attack = chooseAttack(s);
  s.last = attack;
  const target = pick(players);
  setMode(boss, s, attack, { target });
  if (attack === "volley") {
    spark(boss.dimension, add(s.pos, v3(0, CORE_Y, 0)), 30, 1.5, 1.2);
    sound(boss.dimension, "beacon.power", s.pos, 2, 1.5);
  }
}

function endAttack(boss, s) {
  s.cooldown = { 1: 50, 2: 38, 3: 26 }[s.phase];
  setMode(boss, s, "idle");
}

function tickVolley(boss, s, players) {
  moveToward(boss, s, v3(s.pos.x, hoverY(s), s.pos.z), 0.15);
  const bursts = s.phase >= 3 ? 4 : 3;
  if (s.t >= 14 && (s.t - 14) % 18 === 0 && (s.t - 14) / 18 < bursts) {
    const target = s.data.target?.isValid ? s.data.target : pick(players);
    if (target) volleyAt(boss, s, target, 5 + 2 * s.phase, 0.9);
  }
  if (s.t > 14 + 18 * bursts) endAttack(boss, s);
}

function tickSting(boss, s, players) {
  const dim = boss.dimension;
  const target = s.data.target;
  if (s.t <= 50) {
    // Dive down over the target.
    if (target?.isValid) {
      const g = feet(target);
      s.data.goal = clampToArena(s, v3(target.location.x, g + 0.8, target.location.z));
    }
    if (s.data.goal) moveToward(boss, s, s.data.goal, 0.38);
    if (s.t === 1) sound(dim, "mob.elderguardian.curse", s.pos, 1.5, 1.4);
  } else if (s.t <= 140) {
    // Sting everything under the bell; from phase 2 the tentacles pull you in.
    const base = s.pos;
    if (s.t % 4 === 0) ring(dim, v3(base.x, s.center.y + 0.15, base.z), 3.4);
    if (s.t % 10 === 0) {
      sound(dim, "mob.warden.heartbeat", base, 2, 1.2);
      for (const p of players) {
        const d = flatDist(p.location, base);
        const dy = p.location.y - base.y;
        if (d < 3.4 && dy > -2 && dy < 6) {
          hurt(p, 4, boss);
          p.addEffect("poison", 60, { amplifier: 0 });
          knock(p, base, 0.4, 0.15);
        } else if (s.phase >= 2 && d < 9 && Math.abs(dy) < 6) {
          const pull = norm(v3(base.x - p.location.x, 0, base.z - p.location.z));
          try {
            p.applyKnockback({ x: pull.x * 0.55, z: pull.z * 0.55 }, 0.05);
          } catch (e) {
            // Gone.
          }
        }
      }
    }
  } else {
    if (moveToward(boss, s, v3(s.pos.x, hoverY(s), s.pos.z), 0.3) || s.t > 200) endAttack(boss, s);
  }
}

function tickRain(boss, s, players) {
  moveToward(boss, s, v3(s.pos.x, hoverY(s) + 3, s.pos.z), 0.12);
  const waves = s.phase >= 3 ? 3 : 2;
  if (s.t % 40 === 1 && Math.floor(s.t / 40) < waves) {
    sound(boss.dimension, "mob.evocation_illager.prepare_attack", s.pos, 2, 1.2);
    spark(boss.dimension, add(s.pos, v3(0, CORE_Y, 0)), 40, 2, 1.5);
    for (const p of players.slice(0, 6)) markStrike(boss.dimension, s, p);
  }
  if (s.t > 40 * waves + 10) endAttack(boss, s);
}

function tickSlam(boss, s, players) {
  const dim = boss.dimension;
  const d = s.data;
  if (s.t <= 25) {
    moveToward(boss, s, v3(s.pos.x, hoverY(s) + 9, s.pos.z), 0.5);
    if (s.t === 1) sound(dim, "mob.enderdragon.growl", s.pos, 3, 1.4);
  } else if (s.t <= 55) {
    const target = d.target?.isValid ? d.target : pick(players);
    if (target) {
      d.spot = clampToArena(s, v3(target.location.x, 0, target.location.z));
      d.spot.y = groundY(dim, d.spot.x, d.spot.z, target.location.y + 0.5);
    }
    if (d.spot) {
      moveToward(boss, s, v3(d.spot.x, hoverY(s) + 9, d.spot.z), 0.55);
      if (s.t % 3 === 0) ring(dim, add(d.spot, v3(0, 0.2, 0)), 5.5 * (1 - (s.t - 25) / 40));
    }
  } else if (s.t <= 66) {
    // Locked on: hangs for a moment, shaking, then drops.
    if (!d.spot) return endAttack(boss, s);
    if (s.t === 56) sound(dim, "mob.evocation_illager.prepare_attack", s.pos, 3, 0.7);
    if (s.t % 2 === 0) ring(dim, add(d.spot, v3(0, 0.2, 0)), 6);
    moveToward(boss, s, add(s.pos, v3(rand(-0.15, 0.15), 0, rand(-0.15, 0.15))), 0.2);
  } else if (!d.landed) {
    if (s.t === 67) sound(dim, "mob.enderdragon.flap", s.pos, 3, 0.6);
    const done = moveToward(boss, s, v3(d.spot.x, d.spot.y + 0.2, d.spot.z), 1.4);
    if (done || s.t > 110) {
      d.landed = true;
      const impact = d.spot;
      sound(dim, "random.explode", impact, 3, 0.6);
      sound(dim, "mob.warden.sonic_boom", impact, 2, 0.9);
      shake(dim, impact, 30, 0.7, 1.2);
      spark(dim, add(impact, v3(0, 0.5, 0)), 120, 7, 1.5);
      for (const r of [1.5, 3, 4.5, 6]) ring(dim, add(impact, v3(0, 0.2, 0)), r);
      for (const p of players) {
        const dist = flatDist(p.location, impact);
        if (dist < 6 && Math.abs(p.location.y - impact.y) < 5) {
          hurt(p, Math.max(3, Math.round(14 * (1 - dist / 7))), boss);
          knock(p, impact, 1.6, 0.7);
        }
      }
      startShockwave(dim, s, impact);
      setMode(boss, s, "stunned", { duration: 45 });
    }
  }
}

function tickPulse(boss, s) {
  const dim = boss.dimension;
  if (s.t === 1) s.data.floor = groundY(dim, s.pos.x, s.pos.z, s.pos.y + 0.5);
  const g = s.data.floor;
  moveToward(boss, s, v3(s.pos.x, g + 2.5, s.pos.z), 0.3);
  if (s.t === 1) sound(dim, "beacon.power", s.pos, 3, 0.7);
  if (s.t < 30 && s.t % 5 === 0) spark(dim, add(s.pos, v3(0, CORE_Y, 0)), 25, 1, 1.5);
  if (s.t === 30 || s.t === 58 || (s.phase >= 3 && s.t === 86)) startShockwave(dim, s, v3(s.pos.x, g, s.pos.z));
  if (s.t > 110) endAttack(boss, s);
}

function tickShield(boss, s) {
  const dim = boss.dimension;
  moveToward(boss, s, v3(s.center.x, hoverY(s) + 5, s.center.z), 0.3);
  if (s.t === 1) {
    setProp(boss, "mazacraft:shielded", true);
    sound(dim, "beacon.activate", s.pos, 3, 0.5);
    sound(dim, "mob.elderguardian.curse", s.pos, 2, 0.8);
    spark(dim, add(s.pos, v3(0, CORE_Y, 0)), 80, 5, 2);
  }
  if (s.t === 30) releaseJellylings(boss, s, s.phase === 1 ? 4 : 6);
  // Keep up some pressure while the shield is up.
  if (s.t > 60 && s.t % 90 === 0) {
    const players = fighters(dim, s.center);
    if (players.length) volleyAt(boss, s, pick(players), 5, 0.7);
  }
  if (s.t % 40 === 0) sound(dim, "mob.warden.heartbeat", s.pos, 3, 0.8);
  if (s.t > 50 && s.t % 10 === 0 && jellylingsLeft(boss, s) === 0) {
    // Shield shatters.
    setProp(boss, "mazacraft:shielded", false);
    sound(dim, "random.glass", s.pos, 3, 0.6);
    sound(dim, "random.glass", s.pos, 3, 1.0);
    sound(dim, "random.totem", s.pos, 1.5, 1.3);
    spark(dim, add(s.pos, v3(0, CORE_Y, 0)), 200, 9, 3);
    shake(dim, s.pos, 40, 0.4, 0.8);
    s.phase = Math.min(3, s.phase + 1);
    s.next = PHASE_OPENER[s.phase];
    setProp(boss, "mazacraft:phase", s.phase);
    setMode(boss, s, "stunned", { duration: 60 });
  }
}

function tickStunned(boss, s) {
  const dim = boss.dimension;
  if (s.data.floor === undefined) s.data.floor = groundY(dim, s.pos.x, s.pos.z, s.pos.y + 0.5);
  moveToward(boss, s, v3(s.pos.x, s.data.floor + 1.2, s.pos.z), 0.25);
  if (s.t % 20 === 0) spark(dim, add(s.pos, v3(0, CORE_Y, 0)), 10, 1, 1.5);
  if (s.t > (s.data.duration ?? 60)) {
    if (moveToward(boss, s, v3(s.pos.x, hoverY(s), s.pos.z), 0.3) || s.t > (s.data.duration ?? 60) + 80) {
      endAttack(boss, s);
    }
  }
}

// --------------------------------------------------------------- the death
const LOOT = [
  ["mazacraft:prismatic_jelly", 3, 5],
  ["mazacraft:prismatic_core", 1, 1],
  ["minecraft:diamond", 4, 7],
  ["minecraft:emerald", 8, 14],
  ["minecraft:amethyst_shard", 10, 18],
  ["minecraft:glowstone_dust", 8, 16],
  ["minecraft:experience_bottle", 6, 10],
];
const DYES = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple", "magenta", "pink"];

function tickDying(boss, s) {
  const dim = boss.dimension;
  const t = s.t;
  const core = add(s.pos, v3(0, CORE_Y, 0));
  moveToward(boss, s, add(s.pos, v3(0, 0.02, 0)), 0.02);

  if (t === 1) {
    clearMinions(boss);
    s.rings = [];
    s.strikes = [];
    setProp(boss, "mazacraft:shielded", false);
    sound(dim, "mob.enderdragon.growl", core, 5, 0.5);
    sound(dim, "mob.elderguardian.curse", core, 3, 0.6);
    shake(dim, core, 48, 0.25, 6);
  }
  // Heartbeat speeding up, colours bursting out of her.
  const beatEvery = Math.max(3, 22 - Math.floor(t / 5));
  if (t < 100 && t % beatEvery === 0) {
    sound(dim, "mob.warden.heartbeat", core, 4, 0.7 + t / 110);
    spark(dim, core, 20 + t, 2 + t / 20, 1.5);
    ring(dim, v3(core.x, s.center.y + 0.2, core.z), rand(3, 10));
  }
  if (t >= 60 && t < 112 && t % 2 === 0) {
    // Rainbow rings rising off her body.
    ring(dim, add(core, v3(0, (t - 60) * 0.25, 0)), 3 + ((t - 60) % 8));
    beam(dim, core, 6 + (t - 60) / 2);
  }
  if (t === 80) sound(dim, "beacon.deactivate", core, 4, 0.5);
  if (t === 104) sound(dim, "firework.launch", core, 4, 0.5);

  if (t === 120) {
    // The burst.
    spark(dim, core, 400, 14, 2.5);
    spark(dim, core, 200, 6, 1);
    beam(dim, v3(core.x, s.center.y, core.z), 48);
    for (const r of [2, 5, 8, 12, 16]) ring(dim, v3(core.x, s.center.y + 0.3, core.z), r);
    sound(dim, "firework.large_blast", core, 6, 0.7);
    sound(dim, "random.explode", core, 4, 0.5);
    sound(dim, "random.totem", core, 3, 0.8);
    shake(dim, core, 64, 1.0, 1.5);
    for (const p of dim.getPlayers({ location: core, maxDistance: 64 })) {
      try {
        p.camera.fade({
          fadeColor: { red: 1, green: 0.92, blue: 1 },
          fadeTime: { fadeInTime: 0.05, holdTime: 0.2, fadeOutTime: 1.8 },
        });
      } catch (e) {
        // No camera.
      }
    }
    for (const p of fighters(dim, s.center)) {
      try {
        p.addExperience(300);
      } catch (e) {
        // Gone.
      }
    }
    dropLoot(dim, core);
    afterglow(dim, core, s.center.y);
    bosses.delete(boss.id);
    try {
      boss.remove();
    } catch (e) {
      // Gone.
    }
  }
}

function launch(entity, up) {
  try {
    entity.applyImpulse({ x: rand(-0.35, 0.35), y: up, z: rand(-0.35, 0.35) });
  } catch (e) {
    // Gone.
  }
}

function dropLoot(dim, at) {
  const stacks = LOOT.map(([id, lo, hi]) => [id, randInt(lo, hi)]);
  for (let i = 0; i < 10; i++) stacks.push([`minecraft:${pick(DYES)}_dye`, randInt(1, 3)]);
  for (const [id, n] of stacks) {
    try {
      launch(dim.spawnItem(new ItemStack(id, n), at), rand(0.3, 0.6));
    } catch (e) {
      // Item missing.
    }
  }
  for (let i = 0; i < 40; i++) {
    try {
      launch(dim.spawnEntity("minecraft:xp_orb", at), rand(0.2, 0.5));
    } catch (e) {
      break;
    }
  }
}

// A few seconds of glittering rain and twinkles after the burst.
function afterglow(dim, at, groundLevel) {
  let n = 0;
  const id = system.runInterval(() => {
    n++;
    for (let i = 0; i < 6; i++) {
      fx(dim, "mazacraft:prism_drip", v3(at.x + rand(-9, 9), at.y + rand(0, 6), at.z + rand(-9, 9)));
    }
    if (n % 8 === 0) spark(dim, v3(at.x + rand(-6, 6), groundLevel + rand(1, 8), at.z + rand(-6, 6)), 20, 3, 0.4);
    if (n === 8 || n === 20) sound(dim, "firework.twinkle", at, 4, 1);
    if (n > 80) system.clearRun(id);
  }, 2);
}

// ---------------------------------------------------------------- the loop
function reset(boss, s) {
  clearMinions(boss);
  health(boss)?.resetToMaxValue();
  s.phase = 1;
  s.rings = [];
  s.strikes = [];
  setProp(boss, "mazacraft:phase", 1);
  setProp(boss, "mazacraft:shielded", false);
  setMode(boss, s, "idle");
  s.lonely = 0;
}

function tickBoss(boss) {
  const s = stateFor(boss);
  s.t++;
  s.tick++;
  const dim = boss.dimension;
  const players = fighters(dim, s.center);

  if (s.mode === "dying") return tickDying(boss, s);

  // Nobody left fighting: she slowly recovers and waits.
  if (s.mode !== "intro") {
    s.lonely = players.length ? 0 : s.lonely + 1;
    if (s.lonely === 600) reset(boss, s);
  }

  // Heartbeat pulse and drifting glitter while she lives.
  const beat = { 1: 40, 2: 30, 3: 22 }[s.phase];
  if (s.tick % beat === 0) {
    sound(dim, "mob.warden.heartbeat", s.pos, 2.5, 0.55 + 0.1 * s.phase);
    fx(dim, "mazacraft:prism_drip", add(s.pos, v3(rand(-2, 2), CORE_Y - 1, rand(-2, 2))));
  }

  switch (s.mode) {
    case "intro":
      tickIntro(boss, s);
      break;
    case "volley":
      tickVolley(boss, s, players);
      break;
    case "sting":
      tickSting(boss, s, players);
      break;
    case "rain":
      tickRain(boss, s, players);
      break;
    case "slam":
      tickSlam(boss, s, players);
      break;
    case "pulse":
      tickPulse(boss, s);
      break;
    case "shield":
      tickShield(boss, s);
      break;
    case "stunned":
      tickStunned(boss, s);
      break;
    default:
      tickIdle(boss, s, players);
  }
  tickShockwaves(boss, s);
  tickStrikes(boss, s);
}

system.runInterval(() => {
  for (const id of DIMENSIONS) {
    let dim;
    try {
      dim = world.getDimension(id);
    } catch (e) {
      continue;
    }
    for (const boss of dim.getEntities({ type: BOSS })) {
      try {
        tickBoss(boss);
      } catch (e) {
        // Keep the fight running even if one tick fails.
      }
    }
    for (const bolt of dim.getEntities({ type: BOLT })) tickBolt(bolt);
  }
}, 1);

// ------------------------------------------------------------- damage rules
world.beforeEvents.entityHurt.subscribe((event) => {
  const e = event.hurtEntity;
  if (e.typeId === BOLT) {
    event.cancel = true;
    const by = event.damageSource.damagingEntity;
    if (by?.typeId === "minecraft:player") system.run(() => reflectBolt(e, by));
    return;
  }
  if (e.typeId !== BOSS) return;

  const s = bosses.get(e.id);
  const mode = s?.mode ?? "idle";
  if (mode === "intro" || mode === "dying" || mode === "shield") {
    event.cancel = true;
    if (mode === "shield") {
      system.run(() => {
        sound(e.dimension, "random.glass", e.location, 0.6, 1.8);
        spark(e.dimension, add(e.location, v3(0, CORE_Y, 0)), 8, 2, 3);
      });
    }
    return;
  }
  const hp = health(e)?.currentValue ?? MAX_HP;
  let damage = event.damage * (mode === "stunned" ? 1.25 : 1);
  const phase = s?.phase ?? 1;
  const floor = PHASE_FLOOR[phase];
  if (hp - damage <= floor) {
    if (phase < 3) {
      damage = Math.max(0, hp - floor - 0.01);
      system.run(() => {
        const st = bosses.get(e.id);
        if (st && e.isValid && st.mode !== "shield") setMode(e, st, "shield");
      });
    } else {
      event.cancel = true;
      system.run(() => {
        const st = bosses.get(e.id);
        if (st && e.isValid && st.mode !== "dying") {
          setMode(e, st, "dying");
          health(e)?.setCurrentValue(1);
        }
      });
      return;
    }
  }
  if (damage <= 0) event.cancel = true;
  else event.damage = damage;
});

world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  if (deadEntity.typeId !== JELLYLING) return;
  try {
    const loc = deadEntity.location;
    spark(deadEntity.dimension, add(loc, v3(0, 0.6, 0)), 24, 3, 0.3);
    sound(deadEntity.dimension, "bubble.pop", loc, 1.5, 1.2);
  } catch (e) {
    // Gone.
  }
});

// ----------------------------------------------------------------- items
function bossNear(dim, loc) {
  return dim.getEntities({ type: BOSS, location: loc, maxDistance: 160 }).length > 0;
}

const rituals = new Set();

function summon(player, key) {
  const dim = player.dimension;
  const loc = player.location;
  const center = v3(Math.floor(loc.x) + 0.5, feet(player), Math.floor(loc.z) + 0.5);
  sound(dim, "block.end_portal.spawn", center, 3, 0.8);
  let t = 0;
  const id = system.runInterval(() => {
    t++;
    for (let k = 0; k < 3; k++) {
      const a = t * 0.3 + (k * Math.PI * 2) / 3;
      const r = Math.max(0.5, 4 - t / 20);
      spark(dim, v3(center.x + Math.cos(a) * r, center.y + t * 0.12, center.z + Math.sin(a) * r), 3, 0.3, 0.1);
    }
    if (t % 10 === 0) ring(dim, add(center, v3(0, 0.2, 0)), 4 + (t % 30) / 5);
    if (t === 40) sound(dim, "mob.elderguardian.curse", center, 2, 0.7);
    if (t >= 70) {
      system.clearRun(id);
      rituals.delete(key);
      beam(dim, center, 40);
      spark(dim, add(center, v3(0, 8, 0)), 120, 6, 1);
      sound(dim, "mob.enderdragon.growl", center, 5, 0.6);
      try {
        const boss = dim.spawnEntity(BOSS, add(center, v3(0, HOVER + 32, 0)));
        boss.setDynamicProperty("mazacraft:center", JSON.stringify(center));
      } catch (e) {
        // Couldn't spawn here.
      }
    }
  }, 1);
}

function fizzle(player) {
  sound(player.dimension, "random.fizz", player.location, 1, 1.2);
  spark(player.dimension, add(player.location, v3(0, 1.2, 0)), 8, 1, 0.3);
}

function takeOne(player) {
  if (player.getGameMode() === GameMode.Creative) return;
  const inv = player.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  const slot = player.selectedSlotIndex;
  const item = inv.getItem(slot);
  if (!item) return;
  if (item.amount > 1) {
    item.amount -= 1;
    inv.setItem(slot, item);
  } else {
    inv.setItem(slot, undefined);
  }
}

const lastPearlUse = new Map(); // player id -> tick

function usePearl(player) {
  if (!player || player.typeId !== "minecraft:player") return;
  const now = system.currentTick;
  if (now - (lastPearlUse.get(player.id) ?? -100) < 10) return;
  lastPearlUse.set(player.id, now);
  system.run(() => {
    if (!player.isValid) return;
    const dim = player.dimension;
    const key = `${Math.floor(player.location.x / 64)},${Math.floor(player.location.z / 64)}`;
    if (dim.id !== RAINBOW_ID || bossNear(dim, player.location) || rituals.has(key)) {
      fizzle(player);
      return;
    }
    rituals.add(key);
    takeOne(player);
    summon(player, key);
  });
}

world.afterEvents.itemUse.subscribe(({ itemStack, source }) => {
  if (itemStack?.typeId === "mazacraft:prismatic_pearl") usePearl(source);
});

system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
  itemComponentRegistry.registerCustomComponent("mazacraft:summon_biaurelia", {
    onUse({ source }) {
      usePearl(source);
    },
  });

  itemComponentRegistry.registerCustomComponent("mazacraft:prismatic_jelly", {
    onConsume({ source }) {
      const p = source;
      if (!p) return;
      try {
        p.addEffect("regeneration", 200, { amplifier: 1 });
        p.addEffect("absorption", 2400, { amplifier: 1 });
        p.addEffect("night_vision", 1200, { amplifier: 0, showParticles: false });
        p.addEffect("jump_boost", 600, { amplifier: 1 });
        p.addEffect("slow_falling", 300, { amplifier: 0 });
        spark(p.dimension, add(p.location, v3(0, 1, 0)), 30, 2.5, 0.6);
        sound(p.dimension, "random.levelup", p.location, 0.6, 1.6);
      } catch (e) {
        // Gone.
      }
    },
  });
});
