// Savior: a wandering swordsman in a leaf hat and a blue robe, and the storm
// he brings. He can only be summoned in the Overworld, with a Lotus Lantern.
//
// While he fights, the sky turns to a downpour, fog rolls in and the wind blows
// hard enough to shove you around. He stalks you on foot and fights with:
//   * a three-cut sword combo up close (four cuts in phase 3);
//   * Iaido Dash: a crouched stance, then a cut straight through you (more
//     dashes per stance in later phases); sidestep it;
//   * Gale Crescent: a sweeping cut that sends a wave of wind along the
//     ground; jump over it (a fan of waves in phase 2, full rings in phase 3);
//   * Counter Stance: blade held flat; hit him and he answers at once from
//     behind you; wait it out and he staggers, open to heavy damage;
//   * Leap: jumps onto anyone who runs or climbs away (the landing is marked);
//   * from phase 2, Storm Call (lightning on marked spots) and Gale Pull (the
//     wind drags everyone to him for a heavy cut).
// At 2/3 and 1/3 health lightning strikes his raised blade and the storm grows.
// No text is shown on screen.

import { EntityDamageCause, GameMode, ItemStack, MolangVariableMap, system, world, WeatherType } from "@minecraft/server";
import { DIMENSIONS, standY, walk } from "../golems/common.js";

export const SAVIOR = "mazacraft:savior";
const MAX_HP = 650;
const ARENA = 44; // players this close to his arena centre are in the fight
const HEIGHT = 2;
const PHASE_FLOOR = { 1: (MAX_HP * 2) / 3, 2: MAX_HP / 3, 3: 0 };
const SPEED = { 1: 0.19, 2: 0.22, 3: 0.25 };
const DAMAGE = { combo: 8, finisher: 11, dash: 13, wave: 10, bolt: 9, slam: 10, counter: 12, wind: 6 };
const NOT_TARGETS = [SAVIOR, "minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:lightning_bolt",
  "minecraft:armor_stand", "minecraft:painting", "minecraft:leash_knot"];

// ------------------------------------------------------------------ maths
function v3(x, y, z) {
  return { x, y, z };
}
function add(a, b) {
  return v3(a.x + b.x, a.y + b.y, a.z + b.z);
}
function flatDist(a, b) {
  return Math.hypot(a.x - b.x, a.z - b.z);
}
function flatDir(from, to) {
  const dx = to.x - from.x;
  const dz = to.z - from.z;
  const l = Math.hypot(dx, dz) || 1;
  return v3(dx / l, 0, dz / l);
}
function rand(lo, hi) {
  return lo + Math.random() * (hi - lo);
}
function randInt(lo, hi) {
  return lo + Math.floor(Math.random() * (hi - lo + 1));
}
function angleOf(d) {
  return Math.atan2(d.z, d.x);
}
function angleDiff(a, b) {
  let d = a - b;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return d;
}

// ------------------------------------------------------------------ effects
function fx(dim, id, loc, values = {}, color) {
  try {
    const m = new MolangVariableMap();
    for (const [k, v] of Object.entries(values)) m.setFloat(`variable.${k}`, v);
    if (color) m.setColorRGB("variable.color", color);
    dim.spawnParticle(id, loc, m);
  } catch (e) {
    // Not loaded.
  }
}
function sound(dim, id, loc, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch (e) {
    // Not loaded.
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
function flash(dim, loc, radius) {
  for (const p of dim.getPlayers({ location: loc, maxDistance: radius })) {
    try {
      p.camera.fade({
        fadeTime: { fadeInTime: 0.04, holdTime: 0, fadeOutTime: 0.45 },
        fadeColor: { red: 0.86, green: 0.9, blue: 1 },
      });
    } catch (e) {
      // No camera control.
    }
  }
}
const BLUE = { red: 0.55, green: 0.8, blue: 1 };
const GOLD = { red: 1, green: 0.85, blue: 0.4 };

function bolt(dim, loc) {
  fx(dim, "mazacraft:storm_bolt", loc, { height: 34 });
  fx(dim, "mazacraft:storm_ring", add(loc, v3(0, 0.05, 0)), { radius: 3, life: 0.5 });
  fx(dim, "mazacraft:gale_puff", add(loc, v3(0, 0.4, 0)), { count: 12, speed: 4 });
  sound(dim, "ambient.weather.lightning.impact", loc, 3, rand(0.8, 1.1));
  sound(dim, "ambient.weather.thunder", loc, 4, rand(0.8, 1));
  flash(dim, loc, 20);
}

/** A cut drawn as a curve of bright marks around `c`, from angle a0 to a1. */
function slashArc(dim, c, a0, a1, r, y, tilt = 0) {
  const n = 9;
  for (let i = 0; i <= n; i++) {
    const a = a0 + ((a1 - a0) * i) / n;
    const f = i / n;
    fx(dim, "mazacraft:slash_trail", v3(c.x + Math.cos(a) * r, y + tilt * (f - 0.5), c.z + Math.sin(a) * r), {
      size: 0.35 + 0.4 * Math.sin(Math.PI * f),
      life: 0.25,
    });
  }
}

// ------------------------------------------------------------------ helpers
function setProp(e, id, value) {
  try {
    if (e.getProperty(id) !== value) e.setProperty(id, value);
  } catch (err) {
    // Gone.
  }
}
function pose(e, p) {
  setProp(e, "mazacraft:pose", p);
}
function health(e) {
  return e.getComponent("minecraft:health");
}
// Everyone near the arena except spectators. Players in Creative are fought
// too, so the fight can be watched there, but victims() keeps them from harm.
function fighters(dim, center) {
  return dim.getPlayers({ location: center, maxDistance: ARENA, excludeGameModes: [GameMode.Spectator] });
}
function victims(dim, loc, r) {
  try {
    return dim
      .getEntities({ location: loc, maxDistance: r, excludeTypes: NOT_TARGETS, excludeFamilies: ["inanimate"] })
      .filter((e) => {
        if (e.typeId !== "minecraft:player") return true;
        const m = e.getGameMode();
        return m !== GameMode.Creative && m !== GameMode.Spectator;
      });
  } catch (e) {
    return [];
  }
}
function hurt(target, amount, boss, s) {
  try {
    target.applyDamage(amount * (s.phase === 3 ? 1.15 : 1), {
      cause: EntityDamageCause.entityAttack,
      damagingEntity: boss,
    });
  } catch (e) {
    // Gone.
  }
}
function push(target, dir, h, v) {
  try {
    if (target.typeId === "minecraft:player") target.applyKnockback({ x: dir.x * h, z: dir.z * h }, v);
    else target.applyImpulse(v3(dir.x * h * 0.6, v * 0.6, dir.z * h * 0.6));
  } catch (e) {
    // Gone, or can't be pushed.
  }
}
function groundAt(dim, x, z, fromY) {
  const y = standY(dim, x, z, fromY + 2, HEIGHT);
  return y ?? fromY;
}
function face(boss, loc) {
  try {
    boss.teleport(boss.location, { facingLocation: v3(loc.x, boss.location.y + 1.6, loc.z) });
  } catch (e) {
    // Gone.
  }
}
function facing(boss) {
  const d = boss.getViewDirection();
  const l = Math.hypot(d.x, d.z) || 1;
  return v3(d.x / l, 0, d.z / l);
}
function moveTo(boss, loc, look) {
  try {
    boss.teleport(loc, look ? { facingLocation: v3(look.x, loc.y + 1.6, look.z) } : undefined);
  } catch (e) {
    // Not loaded.
  }
}

// ------------------------------------------------------------------ state
const fights = new Map(); // entity id -> state

function stateFor(boss) {
  let s = fights.get(boss.id);
  if (s) return s;
  let center;
  try {
    const raw = boss.getDynamicProperty("mazacraft:center");
    if (typeof raw === "string") center = JSON.parse(raw);
  } catch (e) {
    // None saved.
  }
  if (!center) {
    center = { ...boss.location };
    boss.setDynamicProperty("mazacraft:center", JSON.stringify(center));
  }
  const saved = boss.getProperty("mazacraft:pose");
  s = {
    center,
    phase: Number(boss.getProperty("mazacraft:phase") ?? 1),
    mode: saved === "intro" ? "intro" : saved === "kneel" ? "dying" : "stalk",
    t: 0,
    tick: 0,
    data: {},
    cooldown: 60,
    combo: 0,
    leapCooldown: 0,
    last: "",
    lonely: 0,
    brain: {},
    waves: [],
    marks: [],
    wind: { angle: Math.random() * Math.PI * 2, nextGust: 120, gust: 0, level: 1 },
  };
  fights.set(boss.id, s);
  return s;
}

function setMode(boss, s, mode, data = {}) {
  s.mode = mode;
  s.t = 0;
  s.data = data;
}

function endAttack(boss, s, cooldown) {
  setMode(boss, s, "stalk");
  s.cooldown = cooldown ?? { 1: 70, 2: 55, 3: 40 }[s.phase];
  pose(boss, "ready");
}

function target(boss, s, players) {
  let best;
  let bestD = Infinity;
  for (const p of players) {
    const d = flatDist(p.location, boss.location) + Math.abs(p.location.y - boss.location.y);
    if (d < bestD) {
      best = p;
      bestD = d;
    }
  }
  return best;
}

// ------------------------------------------------------------------ the storm
function windDir(s) {
  return v3(Math.cos(s.wind.angle), 0, Math.sin(s.wind.angle));
}

function tickStorm(boss, s, players) {
  const dim = boss.dimension;
  const w = s.wind;
  const dying = s.mode === "dying";
  const level = dying ? (s.t < 30 ? 1 : 0) : s.phase; // the rain stops as he falls
  if (!dying && s.tick % 400 === 1) {
    try {
      dim.setWeather(WeatherType.Thunder, 2400);
    } catch (e) {
      // No weather here.
    }
  }
  setProp(boss, "mazacraft:storm", dying ? 0 : Math.min(3, level));
  w.angle += rand(-0.03, 0.03);
  const dir = windDir(s);

  // Gusts: a rising howl, then the wind shoves everything.
  if (!dying && s.mode !== "intro") {
    w.nextGust--;
    if (w.nextGust === 30) {
      for (const p of players) sound(dim, "mob.breeze.whirl", p.location, 1.4, 0.55);
    }
    if (w.nextGust <= 0) {
      w.gust = 14;
      const gap = { 1: [170, 240], 2: [130, 190], 3: [100, 150] }[s.phase];
      w.nextGust = randInt(gap[0], gap[1]);
      for (const p of players) sound(dim, "breeze_wind_charge.burst", p.location, 1.2, 0.6);
    }
  }
  if (w.gust > 0) {
    w.gust--;
    if (w.gust % 4 === 0) {
      const strength = 0.45 + 0.17 * s.phase;
      for (const p of players) push(p, dir, strength, p.isOnGround ? 0.12 : 0.02);
      for (const e of victims(dim, boss.location, ARENA)) if (e.typeId !== "minecraft:player") push(e, dir, 0.5, 0.1);
    }
  }

  // Rain, wind streaks and leaves around everyone in the fight.
  const strong = w.gust > 0 ? 2 : 1;
  const wind = { wind_x: dir.x * (0.25 + 0.15 * level) * strong, wind_z: dir.z * (0.25 + 0.15 * level) * strong };
  for (const p of players) {
    const at = p.location;
    if (s.tick % 3 === 0 && level > 0) fx(dim, "mazacraft:storm_rain", at, { count: 18 + 14 * level, ...wind });
    if (s.tick % 4 === 0 && level > 0) fx(dim, "mazacraft:gale_streak", at, { count: (1 + level) * strong * strong, ...wind });
    if (s.tick % 10 === 0 && level > 0) fx(dim, "mazacraft:storm_leaf", at, { count: 2 + level, ...wind, spread: 10, height: 2 });
    if (s.tick % 60 === 0 && level > 0) sound(dim, "ambient.weather.rain", at, 0.9, rand(0.8, 1));
    if (s.tick % 50 === 25 && level > 0) sound(dim, "mob.breeze.idle_air", at, 0.7, 0.5);
    if (!dying && !p.hasTag("mazacraft_storm")) {
      try {
        p.runCommand("fog @s push mazacraft:savior_storm mazacraft_savior");
        p.addTag("mazacraft_storm");
      } catch (e) {
        // No fog.
      }
    }
  }
  // Thunder rolling in the distance.
  if (!dying && level > 0 && players.length && Math.random() < 0.004 * level) {
    const p = players[randInt(0, players.length - 1)];
    sound(dim, "ambient.weather.thunder", p.location, 2.5, rand(0.7, 1));
    flash(dim, p.location, 6);
  }
}

// Clear the fog for anyone no longer near a fight.
system.runInterval(() => {
  for (const p of world.getPlayers({ tags: ["mazacraft_storm"] })) {
    let near = false;
    try {
      for (const b of p.dimension.getEntities({ type: SAVIOR, location: p.location, maxDistance: ARENA + 8 })) {
        const s = fights.get(b.id);
        if (!s || (s.mode !== "dying" && s.lonely < 400)) near = true;
      }
    } catch (e) {
      // Not loaded.
    }
    if (!near) {
      try {
        p.runCommand("fog @s remove mazacraft_savior");
      } catch (e) {
        // None to remove.
      }
      p.removeTag("mazacraft_storm");
    }
  }
}, 20);

// ------------------------------------------------------------------ attacks
/** Hit everything in a cone in front of him. */
function cutCone(boss, s, range, halfAngle, damage, knock, up = 0.3) {
  const dim = boss.dimension;
  const at = boss.location;
  const f = angleOf(facing(boss));
  for (const e of victims(dim, at, range + 0.6)) {
    const d = flatDir(at, e.location);
    if (Math.abs(angleDiff(angleOf(d), f)) > halfAngle && flatDist(at, e.location) > 1) continue;
    if (Math.abs(e.location.y - at.y) > 2.6) continue;
    hurt(e, damage, boss, s);
    push(e, d, knock, up);
  }
  const y = at.y + 1.2;
  slashArc(dim, at, f - halfAngle, f + halfAngle, range * 0.8, y, 1);
  sound(dim, "game.player.attack.strong", at, 1.2, rand(0.7, 0.9));
  sound(dim, "item.spear.attack_miss", at, 1, rand(0.8, 1.1));
}

const COMBO_HITS = {
  slash1: { len: 12, hit: 9, range: 3.6, half: 0.9, damage: DAMAGE.combo, knock: 0.5 },
  slash2: { len: 11, hit: 8, range: 3.9, half: 1.35, damage: DAMAGE.combo, knock: 0.6 },
  slash3: { len: 16, hit: 12, range: 4.1, half: 1.0, damage: DAMAGE.finisher, knock: 1.1, up: 0.6 },
};

function startCombo(boss, s, seq) {
  setMode(boss, s, "combo", { seq: seq ?? (s.phase === 3 ? ["slash1", "slash2", "slash1", "slash3"] : ["slash1", "slash2", "slash3"]), i: 0, t0: 0 });
  pose(boss, s.data.seq[0]);
}

function tickCombo(boss, s, tgt) {
  const d = s.data;
  const name = d.seq[d.i];
  const hit = COMBO_HITS[name];
  const t = s.t - d.t0;
  if (tgt && t < hit.hit - 3) face(boss, tgt.location);
  if (tgt && t >= hit.hit - 3 && t < hit.hit && flatDist(boss.location, tgt.location) > 2.2) {
    // Lunge into the cut.
    const f = facing(boss);
    const at = boss.location;
    const nx = at.x + f.x * 0.45;
    const nz = at.z + f.z * 0.45;
    const ny = standY(boss.dimension, nx, nz, at.y, HEIGHT);
    if (ny !== undefined && Math.abs(ny - at.y) < 1.1) moveTo(boss, v3(nx, ny, nz), add(tgt.location, v3(0, 0, 0)));
  }
  if (t === hit.hit) cutCone(boss, s, hit.range, hit.half, hit.damage, hit.knock, hit.up);
  if (t >= hit.len) {
    d.i++;
    d.t0 = s.t;
    if (d.i >= d.seq.length) {
      s.combo = { 1: 45, 2: 32, 3: 22 }[s.phase];
      return endAttack(boss, s, Math.max(s.cooldown, 20));
    }
    pose(boss, d.seq[d.i]);
  }
}

// Iaido Dash
function tickDash(boss, s, tgt) {
  const dim = boss.dimension;
  const d = s.data;
  const stanceLen = d.n === 0 ? { 1: 24, 2: 19, 3: 15 }[s.phase] : 12;
  if (d.step === "stance") {
    if (s.t === 1) {
      pose(boss, "stance");
      sound(dim, "mob.breeze.inhale", boss.location, 1.3, 1.3);
    }
    if (s.t % 3 === 0) fx(dim, "mazacraft:blade_glint", add(boss.location, v3(0, 1.0, 0)), { size: 0.5 + s.t / 30 }, BLUE);
    if (tgt && s.t < stanceLen - 6) face(boss, tgt.location);
    if (s.t === stanceLen - 6) {
      d.dir = tgt ? flatDir(boss.location, tgt.location) : facing(boss);
      fx(dim, "mazacraft:blade_glint", add(boss.location, v3(0, 1.6, 0)), { size: 1.4 }, BLUE);
      sound(dim, "block.bell.hit", boss.location, 0.7, 2);
    }
    if (s.t >= stanceLen) {
      d.step = "dash";
      d.dt = 0;
      d.hit = new Set();
      pose(boss, "dash");
      sound(dim, "item.trident.riptide_1", boss.location, 1.4, 1.2);
      sound(dim, "game.player.attack.strong", boss.location, 1.2, 0.7);
    }
    return;
  }
  if (d.step === "dash") {
    d.dt++;
    const from = boss.location;
    let at = { ...from };
    for (let k = 1; k <= 4; k++) {
      const nx = from.x + d.dir.x * 0.6 * k;
      const nz = from.z + d.dir.z * 0.6 * k;
      const ny = standY(dim, nx, nz, at.y, HEIGHT);
      if (ny === undefined || Math.abs(ny - at.y) > 1.1) {
        d.dt = 99; // hit a wall
        break;
      }
      at = v3(nx, ny, nz);
      fx(dim, "mazacraft:slash_trail", add(at, v3(0, 1.1, 0)), { size: 0.6, life: 0.4 });
      for (const e of victims(dim, add(at, v3(0, 1, 0)), 1.6)) {
        if (d.hit.has(e.id)) continue;
        d.hit.add(e.id);
        hurt(e, DAMAGE.dash, boss, s);
        push(e, v3(-d.dir.z, 0, d.dir.x), 0.8, 0.35);
        sound(dim, "item.trident.hit", e.location, 1, 0.8);
      }
    }
    moveTo(boss, at, add(at, v3(d.dir.x * 4, 0, d.dir.z * 4)));
    if (d.dt >= 5) {
      d.step = "recover";
      s.t = 0;
      slashArc(dim, at, angleOf(d.dir) + 2.2, angleOf(d.dir) + 4.1, 1.4, at.y + 1.2, 0.6);
    }
    return;
  }
  // Recovery: a moment where he's open.
  if (s.t >= 12) {
    d.n++;
    if (d.n < d.count) {
      d.step = "stance";
      s.t = 0;
    } else endAttack(boss, s);
  }
}

// Gale Crescent: waves of wind rolling out along the ground.
function launchWave(boss, s, ang, half, delay = 0) {
  s.waves.push({ origin: { ...boss.location }, ang, half, r: 0.8, delay, hit: new Set() });
}

function tickSweep(boss, s, tgt) {
  const dim = boss.dimension;
  if (s.t === 1) {
    pose(boss, "sweep");
    sound(dim, "mob.breeze.charge", boss.location, 1.5, 0.8);
  }
  if (tgt && s.t < 10) face(boss, tgt.location);
  if (s.t < 13 && s.t % 2 === 0) {
    const a = rand(0, Math.PI * 2);
    fx(dim, "mazacraft:gale_puff", add(boss.location, v3(Math.cos(a) * 2, rand(0.3, 1.8), Math.sin(a) * 2)), { count: 2, speed: 0.4 });
  }
  if (s.t === 14) {
    const f = angleOf(facing(boss));
    sound(dim, "breeze_wind_charge.burst", boss.location, 1.6, 0.7);
    sound(dim, "item.trident.throw", boss.location, 1.4, 0.6);
    slashArc(dim, boss.location, f + 1.6, f - 1.6, 2.4, boss.location.y + 1, 0);
    if (s.phase === 1) launchWave(boss, s, f, 0.9);
    else if (s.phase === 2) for (const o of [-0.95, 0, 0.95]) launchWave(boss, s, f + o, 0.32);
    else {
      launchWave(boss, s, f, Math.PI);
      launchWave(boss, s, f, Math.PI, 16);
    }
  }
  if (s.t >= (s.phase === 3 ? 36 : 28)) endAttack(boss, s);
}

function tickWaves(boss, s) {
  const dim = boss.dimension;
  s.waves = s.waves.filter((w) => {
    if (w.delay > 0) {
      if (--w.delay === 0) sound(dim, "breeze_wind_charge.burst", w.origin, 1.4, 0.6);
      return true;
    }
    w.r += 0.65;
    const arc = w.half * 2 * w.r;
    const n = Math.min(32, Math.max(3, Math.ceil(arc / 1.1)));
    for (let i = 0; i <= n; i++) {
      const a = w.ang - w.half + (2 * w.half * i) / n;
      const x = w.origin.x + Math.cos(a) * w.r;
      const z = w.origin.z + Math.sin(a) * w.r;
      fx(dim, "mazacraft:gale_puff", v3(x, w.origin.y + 0.35, z), { count: 1, speed: 0.6 });
    }
    for (const e of victims(dim, w.origin, w.r + 1.5)) {
      if (w.hit.has(e.id)) continue;
      const dist = flatDist(e.location, w.origin);
      if (Math.abs(dist - w.r) > 0.9) continue;
      const d = flatDir(w.origin, e.location);
      if (Math.abs(angleDiff(angleOf(d), w.ang)) > w.half) continue;
      if (e.location.y > w.origin.y + 0.95) continue; // jumped over it
      w.hit.add(e.id);
      hurt(e, DAMAGE.wave, boss, s);
      push(e, d, 1.1, 0.35);
    }
    return w.r < 18;
  });
}

// Counter Stance
function tickGuard(boss, s, tgt) {
  const dim = boss.dimension;
  const len = { 1: 50, 2: 42, 3: 36 }[s.phase];
  if (s.t === 1) {
    pose(boss, "guard");
    sound(dim, "item.shield.block", boss.location, 1.2, 0.8);
    sound(dim, "block.bell.hit", boss.location, 0.6, 1.6);
  }
  if (tgt) face(boss, tgt.location);
  if (s.t % 5 === 0) fx(dim, "mazacraft:blade_glint", add(boss.location, v3(rand(-0.6, 0.6), rand(1.2, 1.9), rand(-0.6, 0.6))), { size: 0.5 }, BLUE);
  if (s.t >= len) {
    // Nobody took the bait: he loses his footing for a moment.
    setMode(boss, s, "stagger");
    pose(boss, "stagger");
    sound(dim, "game.player.attack.nodamage", boss.location, 1.2, 0.6);
  }
}

function counter(boss, attacker) {
  const s = fights.get(boss.id);
  if (!s || s.mode !== "guard" || !attacker?.isValid) return;
  setMode(boss, s, "counter", { victim: attacker });
  const dim = boss.dimension;
  const view = attacker.getViewDirection();
  const l = Math.hypot(view.x, view.z) || 1;
  const bx = attacker.location.x - (view.x / l) * 1.8;
  const bz = attacker.location.z - (view.z / l) * 1.8;
  const by = standY(dim, bx, bz, attacker.location.y, HEIGHT);
  fx(dim, "mazacraft:gale_puff", add(boss.location, v3(0, 1, 0)), { count: 10, speed: 3 });
  if (by !== undefined && Math.abs(by - attacker.location.y) < 2) moveTo(boss, v3(bx, by, bz), attacker.location);
  else face(boss, attacker.location);
  fx(dim, "mazacraft:gale_puff", add(boss.location, v3(0, 1, 0)), { count: 10, speed: 3 });
  sound(dim, "item.shield.block", boss.location, 1.4, 1.2);
  sound(dim, "mob.breeze.deflect", boss.location, 1.2, 0.9);
  pose(boss, "slash2");
}

function tickCounter(boss, s) {
  const v = s.data.victim;
  if (v?.isValid && s.t < 3) face(boss, v.location);
  if (s.t === 4) cutCone(boss, s, 3.8, 1.3, DAMAGE.counter, 1.2, 0.4);
  if (s.t >= 14) endAttack(boss, s);
}

function tickStagger(boss, s) {
  if (s.t % 6 === 0) fx(boss.dimension, "mazacraft:blade_glint", add(boss.location, v3(0, 2.2, 0)), { size: 0.4 }, GOLD);
  if (s.t >= 44) endAttack(boss, s, 30);
}

// Leap onto someone far away or up high.
function startLeap(boss, s, tgt) {
  const dim = boss.dimension;
  const to = { ...tgt.location };
  const y = standY(dim, to.x, to.z, to.y + 1, HEIGHT) ?? to.y;
  setMode(boss, s, "leap", { from: { ...boss.location }, to: v3(to.x, y, to.z) });
  pose(boss, "leap");
  sound(dim, "mob.breeze.jump", boss.location, 1.4, 0.7);
  fx(dim, "mazacraft:gale_puff", add(boss.location, v3(0, 0.3, 0)), { count: 12, speed: 2 });
  s.leapCooldown = 120;
}

function tickLeap(boss, s) {
  const dim = boss.dimension;
  const d = s.data;
  const T = 18;
  if (s.t % 4 === 1) fx(dim, "mazacraft:storm_ring", d.to, { radius: 3.5, life: 0.3 });
  if (s.t <= T) {
    const f = s.t / T;
    const h = 5 + Math.max(0, d.to.y - d.from.y);
    const p = v3(d.from.x + (d.to.x - d.from.x) * f, d.from.y + (d.to.y - d.from.y) * f + 4 * h * f * (1 - f) * 0.8, d.from.z + (d.to.z - d.from.z) * f);
    moveTo(boss, p, add(d.to, v3((d.to.x - d.from.x) * 2, 0, (d.to.z - d.from.z) * 2)));
    if (s.t === T) {
      pose(boss, "land");
      sound(dim, "mace.heavy_smash_ground", d.to, 1.6, 0.8);
      sound(dim, "breeze_wind_charge.burst", d.to, 1.2, 0.6);
      shake(dim, d.to, 14, 0.3, 0.5);
      fx(dim, "mazacraft:storm_ring", d.to, { radius: 7, life: 0.5 });
      fx(dim, "mazacraft:gale_puff", add(d.to, v3(0, 0.4, 0)), { count: 24, speed: 5 });
      for (const e of victims(dim, d.to, 3.6)) {
        hurt(e, DAMAGE.slam, boss, s);
        push(e, flatDir(d.to, e.location), 1.0, 0.45);
      }
    }
    return;
  }
  if (s.t >= T + 14) endAttack(boss, s, 30);
}

// Storm Call: lightning on marked spots around everyone.
function tickStormCall(boss, s, players) {
  const dim = boss.dimension;
  if (s.t === 1) {
    pose(boss, "raise");
    sound(dim, "mob.evocation_illager.prepare_attack", boss.location, 1.2, 0.6);
  }
  if (s.t === 8) bolt(dim, boss.location);
  if (s.t === 10) {
    const count = s.phase === 3 ? 5 : 3;
    for (const p of players) {
      for (let i = 0; i < count; i++) {
        const off = i === 0 ? v3(0, 0, 0) : v3(rand(-4.5, 4.5), 0, rand(-4.5, 4.5));
        const x = p.location.x + off.x;
        const z = p.location.z + off.z;
        const y = standY(dim, x, z, p.location.y + 2, HEIGHT) ?? p.location.y;
        s.marks.push({ at: v3(x, y, z), delay: 26 + i * 6 });
      }
    }
  }
  if (s.t >= 36) endAttack(boss, s);
}

function tickMarks(boss, s) {
  const dim = boss.dimension;
  s.marks = s.marks.filter((m) => {
    m.delay--;
    if (m.delay % 5 === 0) fx(dim, "mazacraft:storm_ring", m.at, { radius: 2.6 + m.delay * 0.04, life: 0.3 });
    if (m.delay > 0) return true;
    bolt(dim, m.at);
    for (const e of victims(dim, add(m.at, v3(0, 1, 0)), 2.5)) {
      hurt(e, DAMAGE.bolt, boss, s);
      push(e, flatDir(m.at, e.location), 0.3, 0.45);
      try {
        e.setOnFire(3, true);
      } catch (err) {
        // Can't burn.
      }
    }
    return false;
  });
}

// Gale Pull: the wind drags everyone in, then a heavy rising cut.
function tickPull(boss, s, players) {
  const dim = boss.dimension;
  if (s.t === 1) {
    pose(boss, "raise");
    sound(dim, "mob.breeze.inhale", boss.location, 2, 0.6);
  }
  for (const p of players) {
    if (s.t % 2 === 0 && s.t < 24) {
      const from = p.location;
      const d = flatDir(from, boss.location);
      fx(dim, "mazacraft:gale_puff", add(from, v3(d.x * 2, 1, d.z * 2)), { count: 2, speed: 0.4 });
    }
    if (s.t === 12 || s.t === 17 || s.t === 22) {
      const dist = flatDist(p.location, boss.location);
      if (dist > 2.5 && dist < 20) push(p, flatDir(p.location, boss.location), Math.min(1.3, 0.35 + dist * 0.07), 0.2);
    }
  }
  if (s.t >= 26) startCombo(boss, s, ["slash3"]);
}

// Lightning strikes his raised blade; the storm grows.
function tickAscend(boss, s, players) {
  const dim = boss.dimension;
  if (s.t === 1) {
    pose(boss, "raise");
    s.waves = [];
    sound(dim, "mob.evocation_illager.prepare_attack", boss.location, 1.5, 0.5);
  }
  if (s.t === 14) {
    bolt(dim, boss.location);
    setProp(boss, "mazacraft:phase", s.phase);
    shake(dim, boss.location, 24, 0.5, 1);
    fx(dim, "mazacraft:storm_ring", boss.location, { radius: 10, life: 0.6 });
    for (const e of victims(dim, boss.location, 10)) push(e, flatDir(boss.location, e.location), 1.5, 0.5);
    for (const p of players) sound(dim, "breeze_wind_charge.burst", p.location, 1.5, 0.5);
    s.wind.nextGust = 40;
  }
  if (s.t > 14 && s.t % 3 === 0) fx(dim, "mazacraft:blade_glint", add(boss.location, v3(rand(-0.4, 0.4), rand(2.5, 3.6), rand(-0.4, 0.4))), { size: 0.6 }, BLUE);
  if (s.t >= 44) endAttack(boss, s, 30);
}

// ------------------------------------------------------------------ choosing
function chooseSpecial(boss, s, tgt, dist) {
  const options = [
    ["dash", { 1: 3, 2: 3, 3: 4 }[s.phase]],
    ["sweep", 3],
    ["guard", { 1: 2, 2: 2, 3: 1.5 }[s.phase]],
  ];
  if (s.phase >= 2) options.push(["storm", 3], ["pull", dist > 6 ? 3 : 1]);
  if (dist > 8 && s.leapCooldown <= 0) options.push(["leap", 2]);
  const usable = options.filter(([n]) => n !== s.last);
  let roll = Math.random() * usable.reduce((a, [, w]) => a + w, 0);
  let pick = usable[0][0];
  for (const [n, w] of usable) {
    roll -= w;
    if (roll <= 0) {
      pick = n;
      break;
    }
  }
  s.last = pick;
  if (pick === "dash") setMode(boss, s, "dash", { step: "stance", n: 0, count: s.phase });
  else if (pick === "leap") startLeap(boss, s, tgt);
  else setMode(boss, s, pick);
}

function tickStalk(boss, s, tgt) {
  if (!tgt) {
    pose(boss, "idle");
    return;
  }
  const at = boss.location;
  const dist = flatDist(at, tgt.location);
  const dy = tgt.location.y - at.y;
  if (s.cooldown > 0) s.cooldown--;
  if (s.combo > 0) s.combo--;
  if (s.leapCooldown > 0) s.leapCooldown--;
  if (dist <= 3.2 && Math.abs(dy) < 2 && s.combo <= 0) return startCombo(boss, s);
  if (s.cooldown <= 0) return chooseSpecial(boss, s, tgt, dist);
  if ((dist > 18 || dy > 3.5 || (s.brain.fails ?? 0) > 2) && s.leapCooldown <= 0) {
    s.brain.fails = 0;
    return startLeap(boss, s, tgt);
  }
  if (dist <= 2.4) {
    face(boss, tgt.location);
    pose(boss, "ready");
    return;
  }
  const r = walk(boss, s.brain, tgt.location, 2.2, SPEED[s.phase], HEIGHT);
  pose(boss, r === "moving" ? "walk" : "ready");
}

// ------------------------------------------------------------------ the death
/** @type {[string, number, number][]} */
const LOOT = [
  ["mazacraft:savior_katana", 1, 1],
  ["mazacraft:leaf_hat", 1, 1],
  ["minecraft:diamond", 4, 7],
  ["minecraft:emerald", 10, 18],
  ["minecraft:lapis_lazuli", 12, 24],
  ["minecraft:gold_ingot", 6, 10],
  ["minecraft:experience_bottle", 6, 10],
];

function tickDying(boss, s) {
  const dim = boss.dimension;
  const at = boss.location;
  const t = s.t;
  if (t === 1) {
    pose(boss, "kneel");
    s.waves = [];
    s.marks = [];
    sound(dim, "mob.breeze.death", at, 1.5, 0.6);
    sound(dim, "block.bell.hit", at, 2, 0.5);
    fx(dim, "mazacraft:gale_puff", add(at, v3(0, 1, 0)), { count: 30, speed: 4 });
    shake(dim, at, 20, 0.2, 0.6);
  }
  if (t === 30) {
    try {
      dim.setWeather(WeatherType.Clear, 6000);
    } catch (e) {
      // No weather.
    }
  }
  if (t === 40 || t === 70 || t === 100) sound(dim, "block.bell.hit", at, 2.5, [0.6, 0.55, 0.5][(t - 40) / 30]);
  if (t >= 30 && t < 135 && t % 5 === 0) {
    const a = rand(0, Math.PI * 2);
    const r = rand(1.5, 6);
    fx(dim, "mazacraft:sun_ray", v3(at.x + Math.cos(a) * r, at.y, at.z + Math.sin(a) * r));
  }
  if (t >= 20 && t < 135 && t % 4 === 0) {
    fx(dim, "mazacraft:storm_leaf", at, { count: 4, petal: 1, rise: 0.8, spread: 2.5, height: 0.5, wind_x: 0.05, wind_z: 0.05 });
  }
  if (t >= 90) setProp(boss, "mazacraft:glow", Math.min(1, (t - 90) / 40));
  if (t === 136) {
    const dir = windDir(s);
    fx(dim, "mazacraft:storm_leaf", at, { count: 120, petal: 1, rise: 1.6, spread: 1.2, height: 1, wind_x: dir.x * 0.4, wind_z: dir.z * 0.4 });
    fx(dim, "mazacraft:storm_leaf", at, { count: 60, petal: 0, rise: 1.2, spread: 1.2, height: 1, wind_x: dir.x * 0.4, wind_z: dir.z * 0.4 });
    fx(dim, "mazacraft:gale_puff", add(at, v3(0, 1, 0)), { count: 30, speed: 3 });
    sound(dim, "block.bell.hit", at, 3, 0.7);
    sound(dim, "random.orb", at, 1, 0.5);
    dropLoot(dim, at);
    try {
      boss.remove();
    } catch (e) {
      // Already gone.
    }
    fights.delete(boss.id);
  }
}

function dropLoot(dim, at) {
  const spot = v3(at.x, at.y + 0.5, at.z);
  for (const [id, lo, hi] of LOOT) {
    try {
      const item = dim.spawnItem(new ItemStack(id, randInt(lo, hi)), spot);
      item.applyImpulse(v3(rand(-0.15, 0.15), 0.3, rand(-0.15, 0.15)));
    } catch (e) {
      // Not loaded.
    }
  }
  for (let i = 0; i < 30; i++) {
    try {
      dim.spawnEntity("minecraft:xp_orb", v3(at.x + rand(-1, 1), at.y + 1, at.z + rand(-1, 1)));
    } catch (e) {
      // Not loaded.
    }
  }
}

// ------------------------------------------------------------------ main loop
function tickIntro(boss, s) {
  const dim = boss.dimension;
  if (s.t === 1) pose(boss, "intro");
  if (s.t === 24) bolt(dim, boss.location);
  if (s.t === 40) sound(dim, "block.bell.hit", boss.location, 2, 0.8);
  if (s.t === 52) {
    sound(dim, "breeze_wind_charge.burst", boss.location, 2, 0.5);
    fx(dim, "mazacraft:gale_puff", add(boss.location, v3(0, 1, 0)), { count: 30, speed: 5 });
    for (const e of victims(dim, boss.location, 8)) push(e, flatDir(boss.location, e.location), 1.2, 0.4);
  }
  if (s.t >= 62) endAttack(boss, s, 50);
}

function reset(boss, s) {
  health(boss)?.resetToMaxValue();
  s.phase = 1;
  s.waves = [];
  s.marks = [];
  setProp(boss, "mazacraft:phase", 1);
  setProp(boss, "mazacraft:storm", 0);
  try {
    boss.dimension.setWeather(WeatherType.Clear, 6000);
  } catch (e) {
    // No weather.
  }
  moveTo(boss, s.center);
  setMode(boss, s, "stalk");
  pose(boss, "idle");
}

function tickSavior(boss) {
  const s = stateFor(boss);
  s.t++;
  s.tick++;
  if (s.mode === "dying") {
    tickStorm(boss, s, fighters(boss.dimension, s.center));
    return tickDying(boss, s);
  }
  const players = fighters(boss.dimension, s.center);
  if (players.length) s.lonely = 0;
  else if (++s.lonely === 400) reset(boss, s);
  if (s.lonely >= 400) return; // waiting, storm over
  tickStorm(boss, s, players);
  const tgt = target(boss, s, players);
  switch (s.mode) {
    case "intro":
      tickIntro(boss, s);
      break;
    case "combo":
      tickCombo(boss, s, tgt);
      break;
    case "dash":
      tickDash(boss, s, tgt);
      break;
    case "sweep":
      tickSweep(boss, s, tgt);
      break;
    case "guard":
      tickGuard(boss, s, tgt);
      break;
    case "counter":
      tickCounter(boss, s);
      break;
    case "stagger":
      tickStagger(boss, s);
      break;
    case "leap":
      tickLeap(boss, s);
      break;
    case "storm":
      tickStormCall(boss, s, players);
      break;
    case "pull":
      tickPull(boss, s, players);
      break;
    case "ascend":
      tickAscend(boss, s, players);
      break;
    default:
      tickStalk(boss, s, tgt);
  }
  tickWaves(boss, s);
  tickMarks(boss, s);
}

system.runInterval(() => {
  for (const id of DIMENSIONS) {
    let dim;
    try {
      dim = world.getDimension(id);
    } catch (e) {
      continue;
    }
    for (const boss of dim.getEntities({ type: SAVIOR })) {
      try {
        tickSavior(boss);
      } catch (e) {
        // Keep fighting even if one tick fails.
      }
    }
  }
}, 1);

// ------------------------------------------------------------------ damage rules
world.beforeEvents.entityHurt.subscribe((event) => {
  const e = event.hurtEntity;
  if (e.typeId !== SAVIOR) return;
  const s = fights.get(e.id);
  const mode = s?.mode ?? "stalk";
  if (mode === "intro" || mode === "ascend" || mode === "dying") {
    event.cancel = true;
    return;
  }
  const src = event.damageSource;
  if (mode === "guard" || mode === "counter") {
    event.cancel = true;
    const by = src.damagingEntity;
    system.run(() => {
      if (!e.isValid) return;
      sound(e.dimension, "item.shield.block", e.location, 1.2, 1.4);
      fx(e.dimension, "mazacraft:blade_glint", add(e.location, v3(0, 1.5, 0)), { size: 1 }, BLUE);
      if (mode === "guard" && by?.isValid && !src.damagingProjectile && flatDist(by.location, e.location) < 8) counter(e, by);
    });
    return;
  }
  let damage = event.damage * (mode === "stagger" ? 1.6 : 1);
  const hp = health(e)?.currentValue ?? MAX_HP;
  const phase = s?.phase ?? 1;
  const floor = PHASE_FLOOR[phase];
  if (hp - damage <= floor) {
    if (phase < 3) {
      damage = Math.max(0, hp - floor - 0.01);
      system.run(() => {
        const st = fights.get(e.id);
        if (st && e.isValid && st.mode !== "ascend") {
          st.phase = phase + 1;
          setMode(e, st, "ascend");
        }
      });
    } else {
      event.cancel = true;
      system.run(() => {
        const st = fights.get(e.id);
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
  if (deadEntity.typeId !== SAVIOR) return;
  // Killed some other way (commands): at least calm the weather.
  try {
    deadEntity.dimension.setWeather(WeatherType.Clear, 6000);
  } catch (e) {
    // Gone.
  }
  fights.delete(deadEntity.id);
});

// ------------------------------------------------------------------ summoning
const rituals = new Set();

function fizzle(player) {
  sound(player.dimension, "random.fizz", player.location, 1, 1.2);
  fx(player.dimension, "mazacraft:gale_puff", add(player.location, v3(0, 1.2, 0)), { count: 4, speed: 0.5 });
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
  } else inv.setItem(slot, undefined);
}

function underOpenSky(dim, loc) {
  try {
    const top = dim.getTopmostBlock({ x: Math.floor(loc.x), z: Math.floor(loc.z) });
    return !top || top.y < loc.y;
  } catch (e) {
    return false;
  }
}

function ritual(player, key) {
  const dim = player.dimension;
  const look = player.getViewDirection();
  const l = Math.hypot(look.x, look.z) || 1;
  const sx = player.location.x + (look.x / l) * 6;
  const sz = player.location.z + (look.z / l) * 6;
  const sy = standY(dim, sx, sz, player.location.y + 3, HEIGHT) ?? player.location.y;
  const spot = v3(sx, sy, sz);
  const lantern = { ...player.location, y: player.location.y + 1.5 };
  try {
    dim.setWeather(WeatherType.Thunder, 2400);
  } catch (e) {
    // No weather.
  }
  let t = 0;
  const id = system.runInterval(() => {
    t++;
    // The lantern floats up into the darkening sky.
    if (t < 70) fx(dim, "mazacraft:lantern_glow", v3(lantern.x, lantern.y + t * 0.12, lantern.z));
    if (t === 10 || t === 40 || t === 70) sound(dim, "block.bell.hit", spot, 2.5, 0.7);
    if (t % 3 === 0) {
      const a = t * 0.4;
      const r = Math.max(0.6, 5 - t / 20);
      fx(dim, "mazacraft:storm_leaf", v3(spot.x + Math.cos(a) * r, spot.y, spot.z + Math.sin(a) * r), {
        count: 4, spread: 0.5, height: 0.5, rise: 2, wind_x: -Math.sin(a) * 0.3, wind_z: Math.cos(a) * 0.3,
      });
      fx(dim, "mazacraft:gale_puff", v3(spot.x + Math.cos(-a) * r, spot.y + 0.4, spot.z + Math.sin(-a) * r), { count: 2, speed: 0.5 });
    }
    if (t % 20 === 0) sound(dim, "mob.breeze.idle_air", spot, 1.5, 0.5);
    if (t >= 95) {
      system.clearRun(id);
      rituals.delete(key);
      bolt(dim, spot);
      shake(dim, spot, 24, 0.4, 0.8);
      try {
        const boss = dim.spawnEntity(SAVIOR, spot);
        boss.setDynamicProperty("mazacraft:center", JSON.stringify(spot));
        boss.teleport(spot, { facingLocation: player.location });
      } catch (e) {
        // Couldn't spawn here.
      }
    }
  }, 1);
}

const lastUse = new Map();

function useLantern(player) {
  if (!player || player.typeId !== "minecraft:player") return;
  const now = system.currentTick;
  if (now - (lastUse.get(player.id) ?? -100) < 10) return;
  lastUse.set(player.id, now);
  system.run(() => {
    if (!player.isValid) return;
    const dim = player.dimension;
    const key = `${Math.floor(player.location.x / 64)},${Math.floor(player.location.z / 64)}`;
    const busy = dim.getEntities({ type: SAVIOR, location: player.location, maxDistance: 160 }).length > 0;
    if (dim.id !== "minecraft:overworld" || busy || rituals.has(key) || !underOpenSky(dim, player.location)) {
      fizzle(player);
      return;
    }
    rituals.add(key);
    takeOne(player);
    ritual(player, key);
  });
}

world.afterEvents.itemUse.subscribe(({ itemStack, source }) => {
  if (itemStack?.typeId === "mazacraft:lotus_lantern") useLantern(source);
});

system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
  itemComponentRegistry.registerCustomComponent("mazacraft:summon_savior", {
    onUse({ source }) {
      useLantern(source);
    },
  });
});
