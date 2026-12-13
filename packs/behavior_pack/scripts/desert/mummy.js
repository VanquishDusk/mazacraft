// The Mummy Pharaoh (V11): the boss of the Great Pyramid.
//
// An easy boss, meant for iron gear before the Wither. No text on screen:
// everything it does is shown by its body, particles and sounds.
//
//   * It sleeps in its sarcophagus in the Pharaoh's Hall. Come close and the
//     lid cracks open, it rises with its arms crossed, and its four canopic
//     jars rise out of the sand round the dais.
//   * The gimmick: the jars guard it. Golden motes stream from each intact jar
//     into the Pharaoh, and while they do, blows glance off it in gold sparks
//     (each jar takes a fifth of every hit). Smash a jar and the Pharaoh reels,
//     and its bandages tear away, showing the dried body underneath. With all
//     four gone it throws its arms wide, roars, and fights faster.
//   * It is dry old linen: fire burns it badly, jars or no jars. The hall has
//     fire pits in the floor...
//   * Attacks: a crook swipe up close; a bandage lash that it winds up, aims,
//     and flings up to 12 blocks, dragging whoever it catches to its feet
//     (dodge sideways, or keep a pillar between you); and a call to the
//     scarabs, which burst out of the floor after a warning spray of sand.
//   * Leave it alone for half a minute and it lies back down, healed, its
//     jars sealed again. Beat it and it crumbles to sand, dropping its
//     Khopesh, and the false door behind the dais falls in: the vault is open.

import { EntityDamageCause, GameMode, ItemStack, MolangVariableMap, system, world } from "@minecraft/server";
import { loadSites, put } from "./terrain.js";
import { pyramidSpots, sarcophagusLid } from "./pyramid.js";

export const PHARAOH = "mazacraft:mummy_pharaoh";
export const JAR = "mazacraft:canopic_jar";
export const SCARAB = "mazacraft:scarab";
const STATE_PROP = "mazacraft:pharaohs";
const WAKE_RANGE = 11;
const RESET_TICKS = 600;
const LASH_RANGE = 12;
const MAX_SCARABS = 6;
const JAR_SHARE = 0.2; // each intact jar soaks up this much of every hit
const ENTOMBED = "mazacraft:entombed"; // tag on the Pharaoh a pyramid raised

// ------------------------------------------------------------- persistence
/** Boss state per pyramid ("x,z"): { boss: "sleeping"|"awake"|"defeated", id, jars: [ids] } */
function loadStates() {
  try {
    const raw = world.getDynamicProperty(STATE_PROP);
    return typeof raw === "string" ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}
let states = undefined;
function saveStates() {
  world.setDynamicProperty(STATE_PROP, JSON.stringify(states));
}
const keyOf = (site) => `${site.x},${site.z}`;

// Live fight state (not saved: rebuilt if the world reloads mid-fight).
const fights = new Map(); // key -> fight
const missing = new Map(); // key -> ticks the saved Pharaoh has not turned up

// ----------------------------------------------------------------- helpers
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const center = (p) => ({ x: p.x + 0.5, y: p.y, z: p.z + 0.5 });

function sound(dim, id, at, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, at, { volume, pitch });
  } catch {
    // Not loaded.
  }
}

function particle(dim, id, at, vars) {
  try {
    dim.spawnParticle(id, at, vars);
  } catch {
    // Not loaded.
  }
}

function setPose(e, pose) {
  try {
    e.setProperty("mazacraft:pose", pose);
  } catch {
    // Gone.
  }
}

function setSpeed(e, v) {
  try {
    e.getComponent("minecraft:movement")?.setCurrentValue(v);
  } catch {
    // Gone.
  }
}

function alive(e) {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
}

function getEntity(id) {
  if (!id) return undefined;
  try {
    const e = world.getEntity(id);
    return e && e.isValid ? e : undefined;
  } catch {
    return undefined;
  }
}

/** Players who count as fighting in this hall (spectators never do). */
function fighters(dim, spots) {
  const h = spots.hall;
  return dim.getPlayers({ excludeGameModes: [GameMode.Spectator] }).filter((p) => {
    const l = p.location;
    return l.x >= h.x0 - 6 && l.x <= h.x1 + 7 && l.z >= h.z0 - 12 && l.z <= h.z1 + 7 && l.y >= h.y0 - 4 && l.y <= h.y1 + 14;
  });
}

/** Players it may hurt: survival and adventure only. */
const victims = (list) =>
  list.filter((p) => {
    try {
      const m = p.getGameMode();
      return m !== GameMode.Creative && m !== GameMode.Spectator;
    } catch {
      return false;
    }
  });

function difficultyScale() {
  try {
    const d = String(world.getDifficulty());
    return d === "Easy" ? 0.75 : d === "Hard" ? 1.25 : 1;
  } catch {
    return 1;
  }
}

function peaceful() {
  try {
    return String(world.getDifficulty()) === "Peaceful";
  } catch {
    return false;
  }
}

// ----------------------------------------------------------------- awaken
/** Remove any Pharaoh, jars or scarabs left in the hall (from an old fight). */
function clearHall(dim, spots) {
  const S = center(spots.sarcophagus);
  for (const type of [PHARAOH, JAR, SCARAB]) {
    try {
      for (const e of dim.getEntities({ type, location: S, maxDistance: 48 })) e.remove();
    } catch {
      // Not loaded.
    }
  }
}

function awaken(dim, site, st) {
  const spots = pyramidSpots(site.x, site.z, site.y);
  const S = center(spots.sarcophagus);
  clearHall(dim, spots);
  st.boss = "awake";
  st.id = undefined;
  st.jars = [];
  saveStates();
  sound(dim, "mob.warden.dig", S, 2, 0.6);
  const fight = newFight(site, spots);
  fights.set(keyOf(site), fight);
  // The lid cracks open, block by block, in a shower of dust.
  const lid = sarcophagusLid(spots.floor);
  lid.forEach(([x, y, z], i) => {
    system.runTimeout(() => {
      const at = { x: site.x + x, y, z: site.z + z };
      put(dim, at.x, at.y, at.z, "minecraft:air");
      particle(dim, "mazacraft:sand_spray", center(at), sandVars(10, 0.4));
      sound(dim, "break.suspicious_sand", at, 1, 0.7);
    }, 6 + i * 3);
  });
  // It rises...
  system.runTimeout(() => {
    let boss;
    try {
      boss = dim.spawnEntity(PHARAOH, { x: S.x, y: spots.sarcophagus.y + 1, z: S.z });
    } catch {
      return;
    }
    try {
      boss.addTag(ENTOMBED);
      boss.setRotation({ x: 0, y: 180 }); // facing north, up the hall
    } catch {
      // Fine either way.
    }
    setPose(boss, "rise");
    setSpeed(boss, 0);
    st.id = boss.id;
    fight.boss = boss;
    fight.rising = 54;
    saveStates();
    sound(dim, "mob.husk.ambient", S, 3, 0.45);
    // ...and its jars rise out of the sand round the dais.
    spots.jars.forEach((p, i) => {
      system.runTimeout(() => {
        try {
          const jar = dim.spawnEntity(JAR, center(p));
          jar.setProperty("mazacraft:lid", i);
          st.jars.push(jar.id);
          fight.jars.push(jar);
          saveStates();
          particle(dim, "mazacraft:sand_spray", center(p), sandVars(14, 0.5));
          particle(dim, "mazacraft:jar_spirit", { x: p.x + 0.5, y: p.y + 0.6, z: p.z + 0.5 });
          sound(dim, "block.decorated_pot.insert", p, 1.2, 0.6 + i * 0.1);
        } catch {
          // Not loaded.
        }
      }, 12 + i * 6);
    });
  }, 6 + lid.length * 3 + 4);
}

function sandVars(count, spread) {
  const v = new MolangVariableMap();
  v.setFloat("variable.count", count);
  v.setFloat("variable.spread", spread);
  return v;
}

function newFight(site, spots) {
  return {
    site,
    spots,
    boss: undefined,
    jars: [],
    rising: 0,
    pose: "none",
    poseTicks: 0,
    lash: undefined,
    lashCd: 120,
    summon: undefined,
    summonCd: 260,
    enraged: false,
    dying: 0,
    lonely: 0,
    scarabs: [],
  };
}

// ------------------------------------------------------------------- tick
function setFightPose(f, pose, ticks) {
  f.pose = pose;
  f.poseTicks = ticks;
  setPose(f.boss, pose);
}

function speed(f) {
  return f.enraged ? 0.29 : 0.22;
}

function tether(dim, f, now) {
  const b = f.boss.location;
  const to = { x: b.x, y: b.y + 1.5, z: b.z };
  for (const jar of f.jars) {
    if (!alive(jar)) continue;
    const j = jar.location;
    const from = { x: j.x, y: j.y + 0.9, z: j.z };
    const len = dist(from, to);
    const steps = Math.min(14, Math.ceil(len / 1.3));
    const phase = (now % 20) / 20;
    for (let i = 0; i < steps; i++) {
      const t = (i + phase) / steps;
      particle(dim, "mazacraft:pharaoh_tether", {
        x: from.x + (to.x - from.x) * t,
        y: from.y + (to.y - from.y) * t + Math.sin(t * Math.PI) * 0.8,
        z: from.z + (to.z - from.z) * t,
      });
    }
  }
}

function startLash(dim, f, target) {
  const b = f.boss.location;
  const t = target.location;
  const len = flat(b, t) || 1;
  // The aim is fixed when it winds up: step aside and the lash misses.
  f.lash = { dir: { x: (t.x - b.x) / len, z: (t.z - b.z) / len }, ticks: 0 };
  setFightPose(f, "lash_windup", 14);
  setSpeed(f.boss, 0);
  try {
    f.boss.lookAt({ x: t.x, y: t.y + 1, z: t.z });
  } catch {
    // Fine.
  }
  sound(dim, "mob.evocation_illager.prepare_attack", b, 1.2, 0.7);
  sound(dim, "mob.husk.ambient", b, 1.5, 0.5);
}

function strikeLash(dim, f, players) {
  const b = f.boss.location;
  const { dir } = f.lash;
  const origin = { x: b.x, y: b.y + 1.4, z: b.z };
  // A pillar or wall in the way stops it short.
  let reach = LASH_RANGE;
  try {
    const hit = dim.getBlockFromRay(origin, { x: dir.x, y: 0, z: dir.z }, { maxDistance: LASH_RANGE });
    if (hit) {
      const l = hit.block.location;
      reach = Math.max(0.5, flat(origin, { x: l.x + 0.5, z: l.z + 0.5 }) - 0.5);
      particle(dim, "mazacraft:sand_spray", { x: l.x + 0.5, y: l.y + 0.5, z: l.z + 0.5 }, sandVars(8, 0.3));
    }
  } catch {
    // No ray: full length.
  }
  sound(dim, "random.bow", origin, 1.4, 0.5);
  for (let d = 1; d < reach; d += 1.5) {
    particle(dim, "mazacraft:linen_scraps", { x: origin.x + dir.x * d, y: origin.y, z: origin.z + dir.z * d });
  }
  // The first player along the line is caught.
  let caught;
  let best = Infinity;
  for (const p of players) {
    const l = p.location;
    const rx = l.x - b.x;
    const rz = l.z - b.z;
    const along = rx * dir.x + rz * dir.z;
    const side = Math.abs(rx * dir.z - rz * dir.x);
    if (along < 0.5 || along > reach + 0.6 || side > 1.3 || Math.abs(l.y - b.y) > 3) continue;
    if (along < best) {
      best = along;
      caught = p;
    }
  }
  if (!caught) return;
  try {
    caught.applyDamage(Math.round(4 * difficultyScale()), { cause: EntityDamageCause.entityAttack, damagingEntity: f.boss });
  } catch {
    // Fine.
  }
  try {
    // Yanked back to its feet.
    const pull = Math.min(2.4, 0.25 + best * 0.2);
    caught.applyKnockback({ x: -dir.x * pull, z: -dir.z * pull }, 0.35);
    caught.addEffect("slowness", 50, { amplifier: 1, showParticles: false });
  } catch {
    // Fine.
  }
  sound(dim, "mob.husk.hurt", caught.location, 1, 0.6);
}

function startSummon(dim, f, players) {
  const free = MAX_SCARABS - f.scarabs.filter(alive).length;
  if (free <= 0) return false;
  const n = Math.min(free, 3 + (f.enraged ? 1 : 0));
  const spots = [];
  for (let i = 0; i < n; i++) {
    const p = players[i % players.length].location;
    const a = Math.random() * Math.PI * 2;
    const r = 2 + Math.random() * 2.5;
    spots.push({ x: Math.floor(p.x + Math.cos(a) * r) + 0.5, y: f.spots.floor + 1, z: Math.floor(p.z + Math.sin(a) * r) + 0.5 });
  }
  f.summon = { spots, ticks: 0 };
  setFightPose(f, "summon", 34);
  setSpeed(f.boss, 0);
  sound(dim, "mob.evocation_illager.prepare_summon", f.boss.location, 1.3, 0.7);
  return true;
}

function summonTick(dim, f) {
  const s = f.summon;
  s.ticks += 2;
  // A warning: sand boils up where they are about to come out.
  if (s.ticks % 6 === 0) for (const p of s.spots) particle(dim, "mazacraft:sand_spray", p, sandVars(6, 0.35));
  if (s.ticks === 10) for (const p of s.spots) sound(dim, "dig.sand", p, 1, 0.7);
  if (s.ticks >= 30) {
    for (const p of s.spots) {
      try {
        const sc = dim.spawnEntity(SCARAB, p);
        f.scarabs.push(sc);
        particle(dim, "mazacraft:sand_spray", p, sandVars(16, 0.5));
        sound(dim, "mob.silverfish.say", p, 1, 1.6);
      } catch {
        // Blocked.
      }
    }
    f.summon = undefined;
  }
}

function jarBroken(dim, f, jar) {
  f.jars = f.jars.filter((j) => j !== jar && alive(j));
  const st = states[keyOf(f.site)];
  if (st) {
    st.jars = f.jars.map((j) => j.id);
    saveStates();
  }
  try {
    const l = jar.location;
    particle(dim, "mazacraft:jar_shards", { x: l.x, y: l.y + 0.5, z: l.z });
    particle(dim, "mazacraft:jar_spirit", { x: l.x, y: l.y + 0.8, z: l.z });
  } catch {
    // Gone already.
  }
  if (!alive(f.boss) || f.dying) return;
  const broken = 4 - f.jars.length;
  try {
    f.boss.setProperty("mazacraft:wraps", Math.max(0, Math.min(4, broken)));
  } catch {
    // Fine.
  }
  const b = f.boss.location;
  particle(dim, "mazacraft:linen_scraps", { x: b.x, y: b.y + 1.5, z: b.z });
  particle(dim, "mazacraft:linen_scraps", { x: b.x, y: b.y + 0.8, z: b.z });
  f.lash = undefined;
  f.summon = undefined;
  if (f.jars.length === 0) {
    // The last one: it throws its arms wide and roars.
    f.enraged = true;
    setFightPose(f, "enrage", 32);
    setSpeed(f.boss, 0);
    sound(dim, "mob.ravager.roar", b, 2, 0.6);
    sound(dim, "mob.husk.ambient", b, 2, 0.4);
    f.lashCd = Math.min(f.lashCd, 60);
  } else {
    setFightPose(f, "stagger", 24);
    setSpeed(f.boss, 0);
    sound(dim, "mob.husk.hurt", b, 1.6, 0.45);
  }
}

function fightTick(dim, f, now) {
  const boss = f.boss;
  const spots = f.spots;
  if (f.dying) return dyingTick(dim, f);
  f.jars = f.jars.filter(alive);
  f.scarabs = f.scarabs.filter(alive);
  const all = fighters(dim, spots);
  const players = victims(all);
  // Wandered off? It goes back to its tomb.
  if (flat(boss.location, spots.sarcophagus) > 34 || boss.location.y < spots.floor - 3) {
    particle(dim, "mazacraft:sand_spray", boss.location, sandVars(20, 0.6));
    try {
      boss.teleport({ x: spots.sarcophagus.x + 0.5, y: spots.floor + 2, z: spots.sarcophagus.z - 3.5 });
    } catch {
      // Fine.
    }
  }
  if (now % 6 === 0) tether(dim, f, now);
  if (f.rising > 0) {
    f.rising -= 2;
    if (f.rising <= 0) {
      setFightPose(f, "none", 0);
      setSpeed(boss, speed(f));
      try {
        boss.triggerEvent("mazacraft:hunt");
      } catch {
        // Fine.
      }
    }
    return;
  }
  if (f.poseTicks > 0) {
    f.poseTicks -= 2;
    if (f.pose === "lash_windup" && f.lash) {
      try {
        const b = boss.location;
        boss.lookAt({ x: b.x + f.lash.dir.x * 4, y: b.y + 1.5, z: b.z + f.lash.dir.z * 4 });
      } catch {
        // Fine.
      }
      if (f.poseTicks <= 0) {
        strikeLash(dim, f, players);
        setFightPose(f, "lash", 18);
        f.lash = undefined;
        return;
      }
    }
    if (f.summon) summonTick(dim, f);
    if (f.poseTicks <= 0) {
      setFightPose(f, "none", 0);
      setSpeed(boss, speed(f));
    }
    return;
  }
  f.lashCd -= 2;
  f.summonCd -= 2;
  if (players.length === 0) return;
  // Pick an attack.
  const b = boss.location;
  const near = players.slice().sort((p, q) => dist(p.location, b) - dist(q.location, b));
  const far = near.find((p) => {
    const d = flat(p.location, b);
    return d > 4 && d < LASH_RANGE - 0.5 && Math.abs(p.location.y - b.y) < 3;
  });
  if (f.lashCd <= 0 && far) {
    startLash(dim, f, far);
    f.lashCd = (f.enraged ? 110 : 170) + Math.floor(Math.random() * 60);
  } else if (f.summonCd <= 0) {
    if (startSummon(dim, f, near)) f.summonCd = (f.enraged ? 300 : 380) + Math.floor(Math.random() * 80);
    else f.summonCd = 100;
  }
}

// -------------------------------------------------------------- the end
function startDying(dim, f) {
  f.dying = 2; // counts up in steps of 2 with the loop (kept even for the timings below)
  f.lash = undefined;
  f.summon = undefined;
  try {
    f.boss.triggerEvent("mazacraft:still");
    f.boss.getComponent("minecraft:health")?.setCurrentValue(1);
  } catch {
    // Fine.
  }
  setSpeed(f.boss, 0);
  setPose(f.boss, "die");
  sound(dim, "mob.husk.death", f.boss.location, 2.5, 0.4);
  // Its servants crumble with it.
  for (const s of f.scarabs) {
    try {
      particle(dim, "mazacraft:sand_spray", s.location, sandVars(8, 0.3));
      s.remove();
    } catch {
      // Gone.
    }
  }
  for (const j of f.jars) {
    try {
      particle(dim, "mazacraft:jar_shards", j.location);
      j.remove();
    } catch {
      // Gone.
    }
  }
  f.scarabs = [];
  f.jars = [];
}

function dyingTick(dim, f) {
  f.dying += 2;
  const boss = f.boss;
  if (!alive(boss)) return finish(dim, f, undefined);
  const b = boss.location;
  if (f.dying % 8 === 0) particle(dim, "mazacraft:linen_scraps", { x: b.x, y: b.y + 1, z: b.z });
  if (f.dying > 40 && f.dying % 4 === 0) particle(dim, "mazacraft:sand_spray", b, sandVars(12, 0.6));
  if (f.dying === 44) sound(dim, "fall.sand", b, 2, 0.6);
  if (f.dying >= 80) {
    const at = { x: b.x, y: b.y + 0.5, z: b.z };
    try {
      boss.remove();
    } catch {
      // Gone.
    }
    finish(dim, f, at);
  }
}

const DROPS = [
  ["mazacraft:khopesh", 1, 1],
  ["minecraft:gold_ingot", 6, 10],
  ["minecraft:emerald", 3, 6],
  ["minecraft:golden_apple", 1, 2],
];

function finish(dim, f, at) {
  if (f.done) return;
  f.done = true;
  const key = keyOf(f.site);
  fights.delete(key);
  const st = states[key];
  if (st) {
    st.boss = "defeated";
    st.id = undefined;
    st.jars = [];
    saveStates();
  }
  const spots = f.spots;
  const where = at ?? { x: spots.sarcophagus.x + 0.5, y: spots.floor + 2, z: spots.sarcophagus.z - 2.5 };
  particle(dim, "mazacraft:sand_spray", where, sandVars(30, 0.8));
  for (const [id, lo, hi] of DROPS) {
    try {
      dim.spawnItem(new ItemStack(id, lo + Math.floor(Math.random() * (hi - lo + 1))), where);
    } catch {
      // Fine.
    }
  }
  for (let i = 0; i < 14; i++) {
    try {
      dim.spawnEntity("minecraft:xp_orb", { x: where.x + Math.random() - 0.5, y: where.y + 0.5, z: where.z + Math.random() - 0.5 });
    } catch {
      // Fine.
    }
  }
  openVault(dim, f.site, spots);
}

/** The false door behind the dais crumbles away, top to bottom. */
function openVault(dim, site, spots) {
  const d = spots.door;
  const cells = [];
  for (let y = d.y1; y >= d.y0; y--) for (let x = d.x0; x <= d.x1; x++) cells.push({ x, y, z: d.z });
  cells.push({ x: site.x, y: d.y1 + 1, z: d.z });
  sound(dim, "vault.open_shutter", { x: site.x, y: d.y0 + 2, z: d.z }, 2, 0.6);
  cells.forEach((c, i) => {
    system.runTimeout(() => {
      put(dim, c.x, c.y, c.z, "minecraft:air");
      particle(dim, "mazacraft:sand_spray", center(c), sandVars(10, 0.4));
      sound(dim, "break.suspicious_sand", c, 1, 0.8);
    }, 30 + i * 4);
  });
}

/** Nobody left to fight: it lies back down, whole again, and the jars sink away. */
function reset(dim, f) {
  if (f.done) return;
  f.done = true;
  const key = keyOf(f.site);
  fights.delete(key);
  for (const e of [f.boss, ...f.jars, ...f.scarabs]) {
    try {
      if (alive(e)) e.remove();
    } catch {
      // Gone.
    }
  }
  clearHall(dim, f.spots);
  for (const [x, y, z, id] of sarcophagusLid(f.spots.floor)) {
    put(dim, f.site.x + x, y, f.site.z + z, id, id.endsWith("slab") ? { "minecraft:vertical_half": "bottom" } : undefined);
  }
  const st = states[key];
  if (st) {
    st.boss = "sleeping";
    st.id = undefined;
    st.jars = [];
    saveStates();
  }
}

// -------------------------------------------------------------- the loop
function resume(dim, site, st) {
  // After a reload: pick the fight back up from the saved entity ids.
  const boss = getEntity(st.id);
  if (!boss) return undefined;
  const f = newFight(site, pyramidSpots(site.x, site.z, site.y));
  f.boss = boss;
  f.jars = (st.jars ?? []).map(getEntity).filter(Boolean);
  f.enraged = f.jars.length === 0;
  for (const s of dim.getEntities({ type: SCARAB, location: boss.location, maxDistance: 40 })) f.scarabs.push(s);
  setFightPose(f, "none", 0);
  setSpeed(boss, speed(f));
  try {
    boss.triggerEvent("mazacraft:hunt");
    boss.setProperty("mazacraft:wraps", 4 - f.jars.length);
  } catch {
    // Fine.
  }
  return f;
}

system.runInterval(() => {
  const now = system.currentTick;
  let dim;
  try {
    dim = world.getDimension("minecraft:overworld");
  } catch {
    return;
  }
  if (now % 10 === 0 || states === undefined) {
    states ??= loadStates();
    for (const site of loadSites()) {
      if (site.kind !== "pyramid" || site.state !== "built") continue;
      const key = keyOf(site);
      const st = (states[key] ??= { boss: "sleeping" });
      if (st.boss === "sleeping" && !fights.has(key)) {
        if (peaceful()) continue;
        const spots = pyramidSpots(site.x, site.z, site.y);
        const S = center(spots.sarcophagus);
        const woke = dim.getPlayers({ excludeGameModes: [GameMode.Spectator] }).some((p) => dist(p.location, S) <= WAKE_RANGE);
        if (woke) awaken(dim, site, st);
      } else if (st.boss === "awake" && !fights.has(key)) {
        const f = resume(dim, site, st);
        if (f) {
          fights.set(key, f);
          missing.delete(key);
        } else {
          // Its body is not loaded (nobody near), or it is gone. If players
          // have been in the hall a good while and it never turns up, it is
          // gone for good (peaceful, a command): it lies back down.
          const spots = pyramidSpots(site.x, site.z, site.y);
          if (fighters(dim, spots).length) {
            const n = (missing.get(key) ?? 0) + 10;
            missing.set(key, n);
            if (n >= 200) {
              missing.delete(key);
              reset(dim, newFight(site, spots));
            }
          } else missing.delete(key);
        }
      }
    }
  }
  if (now % 2 !== 0) return;
  for (const f of [...fights.values()]) {
    if (f.done || f.boss === undefined) continue; // over, or still rising out of the sarcophagus
    if (!alive(f.boss)) {
      if (f.dying) finish(dim, f, undefined);
      else if (fighters(dim, f.spots).length) reset(dim, f); // despawned (peaceful) or removed
      else fights.delete(keyOf(f.site)); // unloaded: picked up again later
      continue;
    }
    if (!f.dying) {
      if (fighters(dim, f.spots).length === 0) {
        f.lonely += 2;
        if (f.lonely >= RESET_TICKS) {
          reset(dim, f);
          continue;
        }
      } else f.lonely = 0;
    }
    fightTick(dim, f, now);
  }
}, 1);

// ------------------------------------------------------------- damage
function fightOf(entity) {
  for (const f of fights.values()) if (f.boss === entity || (f.boss && f.boss.id === entity.id)) return f;
  return undefined;
}

const FIRE = new Set([
  EntityDamageCause.fire,
  EntityDamageCause.fireTick,
  EntityDamageCause.lava,
  EntityDamageCause.campfire,
  EntityDamageCause.soulCampfire,
  EntityDamageCause.magma,
]);

world.beforeEvents.entityHurt.subscribe((e) => {
  const hurt = e.hurtEntity;
  let typeId;
  try {
    typeId = hurt.typeId;
  } catch {
    return;
  }
  if (typeId === JAR) {
    // Only players (and what they shoot or blow up) can break a jar.
    const src = e.damageSource;
    if (src.damagingEntity?.typeId === PHARAOH || src.damagingEntity?.typeId === SCARAB) e.cancel = true;
    return;
  }
  if (typeId !== PHARAOH) return;
  const f = fightOf(hurt);
  if (!f) return;
  if (f.dying || f.rising > 0) {
    e.cancel = true;
    return;
  }
  const cause = e.damageSource.cause;
  let damage = e.damage;
  if (FIRE.has(cause)) {
    // Old dry linen: fire bites deep, whatever guards it.
    damage *= 2.5;
  } else {
    const jars = f.jars.filter(alive).length;
    if (jars > 0) {
      damage *= Math.max(0.1, 1 - JAR_SHARE * jars);
      const b = hurt.location;
      system.run(() => {
        particle(hurt.dimension, "mazacraft:pharaoh_ward", { x: b.x, y: b.y + 1.4, z: b.z });
        sound(hurt.dimension, "item.shield.block", b, 0.9, 1.3);
      });
    }
  }
  let health = 0;
  try {
    health = hurt.getComponent("minecraft:health")?.currentValue ?? 0;
  } catch {
    // Fine.
  }
  if (damage >= health) {
    e.cancel = true;
    system.run(() => startDying(hurt.dimension, f));
    return;
  }
  e.damage = damage;
});

world.afterEvents.entityDie.subscribe((e) => {
  const dead = e.deadEntity;
  let typeId;
  try {
    typeId = dead.typeId;
  } catch {
    return;
  }
  if (typeId === JAR) {
    for (const f of fights.values()) {
      if (f.jars.includes(dead) || f.jars.some((j) => j.id === dead.id)) {
        jarBroken(dead.dimension, f, dead);
        return;
      }
    }
  } else if (typeId === PHARAOH) {
    // Killed some other way (a command, the void): still a win.
    const f = fightOf(dead);
    if (f && !f.dying) finish(dead.dimension, f, dead.location);
  }
});

// A Pharaoh summoned by command, away from its tomb, has no jars and no
// fight to run: it just rises and then hunts like any other mob.
world.afterEvents.entitySpawn.subscribe(({ entity }) => {
  try {
    if (entity.typeId !== PHARAOH) return;
  } catch {
    return;
  }
  system.runTimeout(() => {
    try {
      if (!entity.isValid || entity.hasTag(ENTOMBED) || fightOf(entity)) return;
      setPose(entity, "none");
      setSpeed(entity, 0.22);
      entity.triggerEvent("mazacraft:hunt");
    } catch {
      // Gone.
    }
  }, 52);
});

// Its crook swipe: play the swing whenever it lands a blow.
world.afterEvents.entityHitEntity.subscribe((e) => {
  const boss = e.damagingEntity;
  try {
    if (boss.typeId !== PHARAOH) return;
  } catch {
    return;
  }
  const f = fightOf(boss);
  if (!f || f.dying || f.poseTicks > 0 || f.rising > 0) return;
  setFightPose(f, "swipe", 14);
  sound(boss.dimension, "mob.husk.ambient", boss.location, 1, 0.6);
});

// The Khopesh: a hooked bronze blade. Its hook drags what it hits towards you.
system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
  itemComponentRegistry.registerCustomComponent("mazacraft:khopesh", {
    onHitEntity({ attackingEntity, hitEntity }) {
      try {
        const a = attackingEntity.location;
        const h = hitEntity.location;
        const len = Math.hypot(a.x - h.x, a.z - h.z) || 1;
        if (len > 1.6) hitEntity.applyKnockback({ x: ((a.x - h.x) / len) * 0.45, z: ((a.z - h.z) / len) * 0.45 }, 0.1);
        if (Math.random() < 0.25) hitEntity.addEffect("slowness", 40, { amplifier: 0, showParticles: true });
      } catch {
        // Fine.
      }
    },
  });
});
