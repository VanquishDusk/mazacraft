// Desert sites (V10): the Oasis and the Desert Shrine.
//
// World generation drops a hidden marker block in deserts (very rarely).
// When a player comes near and the marker ticks, this script builds the site
// into the ground it finds, the same careful way the pillager cities do:
//
//   1. Load the area with a temporary ticking area and survey every column
//      (plants, cacti and dead bushes ignored).
//   2. Pick the site level: the median ground height of the footprint.
//      Spots that are not desert sand, too wet, too steep or too bumpy are
//      rejected (the marker just goes away).
//   3. Shape the ground: flat where the site is, then a slope of at most one
//      block per block back out to the untouched dunes, so the site sits IN
//      the landscape: no hovering, no pillars of blocks under it, no walls of
//      sand. Fill is sand over sandstone, like the desert itself; grass only
//      ever sits on dirt that is fully covered.
//   4. Build and decorate it, then spawn its animals.
//
// Oasis: a spring-fed pond with sand and clay bottom, a sandy beach, a ring
//   of grass with palms (jungle logs and leaves), sugar cane at the water,
//   lily pads, and fennec foxes, a camel and rabbits living there.
// Desert Shrine: a half-buried sandstone ruin. A broken-walled courtyard
//   with pillars, and stairs down into a candle-lit crypt with a chest and
//   pots. Scorpions lie buried in the sand around it.

import { ItemStack, system } from "@minecraft/server";
import {
  Survey,
  addArea,
  cheb,
  distanceField,
  loadSites,
  put,
  removeArea,
  rescuePlayers,
  rngFor,
  runJob,
  saveSite,
  shapeGround,
  sloped,
  spawn,
  waitLoaded,
} from "./terrain.js";
import { SCORPION, FENNEC, setPose } from "./common.js";
import { PYRAMID_SURVEY, buildPyramid } from "./pyramid.js";

const KINDS = {
  oasis: { survey: 22, spacing: 384 },
  shrine: { survey: 13, spacing: 256 },
  // One Great Pyramid per desert region.
  pyramid: { survey: PYRAMID_SURVEY, spacing: 1600 },
};
const ANY_SPACING = 64;

let busy = false;

/** A site already here (to finish), or too close to another; else undefined. */
function blockedBy(kind, x, z) {
  for (const s of loadSites()) {
    const d = Math.hypot(s.x - x, s.z - z);
    if (d === 0) return s;
    // Never overlap another site (a pyramid levels a wide area round itself).
    const apart = Math.max(ANY_SPACING, KINDS[kind].survey + (KINDS[s.kind]?.survey ?? 0) + 8);
    if (d < apart || (s.kind === kind && d < KINDS[kind].spacing)) return s;
  }
  return undefined;
}

// ==================================================================== oasis
function oasisShape(rng) {
  const a = rng() * Math.PI * 2;
  const b = rng() * Math.PI * 2;
  const c = rng() * Math.PI * 2;
  const base = 6 + rng() * 2;
  const pond = (t) => base + 1.4 * Math.sin(2 * t + a) + 0.7 * Math.sin(3 * t + b);
  const grass = (t) => pond(t) + 1.2 + 3 + 1.1 * Math.sin(4 * t + c) + 0.6 * Math.sin(7 * t + a);
  return { pond, beach: (t) => pond(t) + 1.2, grass, flat: (t) => grass(t) + 1.6 };
}

function oasisPlan(shape, level, survey) {
  const field = distanceField(survey, (dx, dz) => Math.hypot(dx, dz) < shape.flat(Math.atan2(dz, dx)));
  return (dx, dz) => {
    const r = Math.hypot(dx, dz);
    if (r > survey.r) return undefined;
    const t = Math.atan2(dz, dx);
    const rp = shape.pond(t);
    if (r < rp) {
      const depth = Math.max(1, Math.min(4, Math.round(1 + 3.2 * (1 - r / rp))));
      return { d: level - 1 - depth, kind: "water" };
    }
    if (r < shape.beach(t)) return { d: level - 1, kind: "beach" };
    if (r < shape.grass(t)) return { d: level, kind: "grass" };
    if (r < shape.flat(t)) return { d: level, kind: "flat" };
    const i = survey.index(dx, dz);
    return { d: sloped(level, survey.s[i], field[i]), kind: "slope" };
  };
}

function palm(dim, x0, y0, z0, ox, oz, rng) {
  const height = 5 + Math.floor(rng() * 3);
  const lean = 0.25 + rng() * 0.2;
  let px = 0;
  let pz = 0;
  for (let k = 0; k < height; k++) {
    const nx = Math.round(ox * lean * k);
    const nz = Math.round(oz * lean * k);
    if (nx !== px || nz !== pz) {
      // Keep the trunk joined: one log level with the old column too.
      put(dim, x0 + nx, y0 + k - 1, z0 + nz, "minecraft:jungle_log");
      px = nx;
      pz = nz;
    }
    put(dim, x0 + px, y0 + k, z0 + pz, "minecraft:jungle_log");
  }
  const tx = x0 + px;
  const ty = y0 + height - 1;
  const tz = z0 + pz;
  const leaf = (x, y, z) => {
    try {
      const b = dim.getBlock({ x, y, z });
      if (b && b.isAir) put(dim, x, y, z, "minecraft:jungle_leaves", { persistent_bit: true });
    } catch {
      // Not loaded.
    }
  };
  leaf(tx, ty + 1, tz);
  for (const [ux, uz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    leaf(tx + ux, ty + 1, tz + uz);
    leaf(tx + 2 * ux, ty + 1, tz + 2 * uz);
    leaf(tx + 3 * ux, ty, tz + 3 * uz);
    if (rng() < 0.7) leaf(tx + 3 * ux, ty - 1, tz + 3 * uz);
  }
  for (const [ux, uz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
    leaf(tx + ux, ty, tz + uz);
    leaf(tx + 2 * ux, ty - 1, tz + 2 * uz);
  }
}

function* decorateOasis(dim, cx, cz, level, plan, shape, survey, rng) {
  const r = survey.r;
  const kindAt = (dx, dz) => plan(dx, dz)?.kind;

  for (let dz = -r; dz <= r; dz++) {
    for (let dx = -r; dx <= r; dx++) {
      const cell = plan(dx, dz);
      if (!cell) continue;
      const x = cx + dx;
      const z = cz + dz;
      if (cell.kind === "beach") {
        const byWater = [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => kindAt(dx + a, dz + b) === "water");
        if (byWater && rng() < 0.3) {
          const tall = 1 + Math.floor(rng() * 3);
          for (let k = 1; k <= tall; k++) put(dim, x, level - 1 + k, z, "minecraft:reeds");
        }
      } else if (cell.kind === "water") {
        if (level - 1 - cell.d >= 2 && rng() < 0.07) put(dim, x, level, z, "minecraft:waterlily");
      } else if (cell.kind === "grass") {
        const roll = rng();
        if (roll < 0.28) put(dim, x, level + 1, z, "minecraft:short_grass");
        else if (roll < 0.4) put(dim, x, level + 1, z, "minecraft:fern");
      } else if (cell.kind === "flat" || cell.kind === "slope") {
        const roll = rng();
        const i = survey.index(dx, dz);
        const untouchedPlants = cell.kind === "slope" && survey.top[i] > survey.h[i] && survey.h[i] === cell.d;
        if (untouchedPlants) continue;
        if (roll < 0.015) put(dim, x, cell.d + 1, z, "minecraft:deadbush");
        else if (roll < 0.022 && Math.hypot(dx, dz) > 4 + shape.flat(Math.atan2(dz, dx))) {
          // A cactus, with nothing beside it to break it.
          const clear = [[1, 0], [-1, 0], [0, 1], [0, -1]].every(([a, b]) => {
            try {
              return dim.getBlock({ x: x + a, y: cell.d + 1, z: z + b })?.isAir;
            } catch {
              return false;
            }
          });
          if (clear) {
            const tall = 1 + Math.floor(rng() * 2);
            for (let k = 1; k <= tall; k++) put(dim, x, cell.d + k, z, "minecraft:cactus");
          }
        }
      }
    }
    yield;
  }

  // Palms on the grass ring, spread round the pond, leaning outward.
  const palms = 3 + Math.floor(rng() * 3);
  const start = rng() * Math.PI * 2;
  for (let k = 0; k < palms; k++) {
    const t = start + (k / palms) * Math.PI * 2 + (rng() - 0.5) * 0.6;
    const rr = (shape.beach(t) + shape.grass(t)) / 2;
    const dx = Math.round(Math.cos(t) * rr);
    const dz = Math.round(Math.sin(t) * rr);
    if (kindAt(dx, dz) !== "grass") continue;
    palm(dim, cx + dx, level + 1, cz + dz, Math.cos(t), Math.sin(t), rng);
    yield;
  }
}

function* populateOasis(dim, cx, cz, level, plan, shape, rng) {
  const spot = (kind, tries = 40) => {
    for (let n = 0; n < tries; n++) {
      const t = rng() * Math.PI * 2;
      const rr = shape.beach(t) + rng() * (shape.flat(t) - shape.beach(t));
      const dx = Math.round(Math.cos(t) * rr);
      const dz = Math.round(Math.sin(t) * rr);
      if (plan(dx, dz)?.kind === kind) return { x: cx + dx, z: cz + dz };
    }
    return undefined;
  };
  for (let k = 0; k < 2; k++) {
    const p = spot("grass");
    if (p) spawn(dim, FENNEC, p.x, level + 1, p.z);
    yield;
  }
  const c = spot("flat") ?? spot("grass");
  if (c) spawn(dim, "minecraft:camel", c.x, level + 1, c.z);
  for (let k = 0; k < 2; k++) {
    const p = spot("grass");
    if (p) spawn(dim, "minecraft:rabbit", p.x, level + 1, p.z);
    yield;
  }
}

async function buildOasis(dim, cx, cz, survey, options) {
  const rng = rngFor(cx, cz, 1);
  const shape = oasisShape(rng);
  const inside = (dx, dz) => Math.hypot(dx, dz) <= shape.flat(Math.atan2(dz, dx));
  const level = options.level ?? survey.evaluate(inside, options.forced, 2.5);
  if (level === undefined) return "reject";
  saveSite("oasis", cx, cz, level, "building");
  const plan = oasisPlan(shape, level, survey);
  await runJob(shapeGround(dim, cx, cz, survey, plan, level, rng));
  rescuePlayers(dim, cx, cz, survey.r);
  await runJob(decorateOasis(dim, cx, cz, level, plan, shape, survey, rng));
  await runJob(populateOasis(dim, cx, cz, level, plan, shape, rng));
  saveSite("oasis", cx, cz, level, "built");
  return "built";
}

// =================================================================== shrine
// Built in local coordinates (front = north, -z), then turned 0-3 quarter
// turns. The courtyard floor is at the site level L; the crypt below it.
const DIRS = ["north", "east", "south", "west"];
const WEIRDO = { east: 0, west: 1, south: 2, north: 3 };
const SHRINE_FLAT = 6;

function turner(cx, cz, turns) {
  const at = (lx, lz) => {
    switch (turns) {
      case 1:
        return [cx - lz, cz + lx];
      case 2:
        return [cx - lx, cz - lz];
      case 3:
        return [cx + lz, cz - lx];
      default:
        return [cx + lx, cz + lz];
    }
  };
  const dir = (d) => DIRS[(DIRS.indexOf(d) + turns) % 4];
  return { at, dir };
}

function shrinePlan(level, survey) {
  return (dx, dz) => {
    const c = cheb(dx, dz);
    if (c > survey.r) return undefined;
    if (c <= SHRINE_FLAT) return { d: level, kind: "flat" };
    return { d: sloped(level, survey.s[survey.index(dx, dz)], c - SHRINE_FLAT), kind: "slope" };
  };
}

function* buildShrineBlocks(dim, cx, cz, L, turns, rng) {
  const T = turner(cx, cz, turns);
  const set = (lx, y, lz, id, states) => {
    const [x, z] = T.at(lx, lz);
    put(dim, x, y, z, id, states);
  };
  const floorTile = (lx, lz) => {
    const c = cheb(lx, lz);
    if (c === 2 && (lx === 0 || lz === 0)) return "minecraft:orange_terracotta";
    if (c === 0) return "minecraft:blue_terracotta";
    const roll = rng() + (c >= 4 ? 0.12 : 0);
    if (roll > 0.92) return "minecraft:sand"; // drifted in
    if (roll > 0.62) return "minecraft:cut_sandstone";
    if (roll > 0.45) return "minecraft:sandstone";
    return "minecraft:smooth_sandstone";
  };

  // The crypt: a 9 x 9 room under the courtyard, walls at |5|.
  for (let lz = -5; lz <= 5; lz++) {
    for (let lx = -5; lx <= 5; lx++) {
      const c = cheb(lx, lz);
      set(lx, L - 7, lz, "minecraft:sandstone");
      if (c === 5) {
        for (let y = L - 6; y <= L - 1; y++) {
          let id = "minecraft:cut_sandstone";
          if (y === L - 3) id = "minecraft:chiseled_sandstone";
          else if (y === L - 4 && (lx === 0 || lz === 0)) id = "minecraft:orange_terracotta";
          else if (y === L - 4 && (Math.abs(lx) === 2 || Math.abs(lz) === 2)) id = "minecraft:blue_terracotta";
          set(lx, y, lz, id);
        }
      } else {
        const cross = lx === 0 || lz === 0;
        set(lx, L - 6, lz, cross ? "minecraft:orange_terracotta" : "minecraft:smooth_sandstone");
        // Roof first, so no sand above is ever left hanging over air.
        set(lx, L - 1, lz, "minecraft:cut_sandstone");
        for (let y = L - 5; y <= L - 2; y++) set(lx, y, lz, "minecraft:air");
      }
    }
    yield;
  }

  // Courtyard floor (on the crypt's roof) and broken outer wall.
  for (let lz = -5; lz <= 5; lz++) {
    for (let lx = -5; lx <= 5; lx++) {
      const c = cheb(lx, lz);
      set(lx, L, lz, floorTile(lx, lz));
      if (c !== 5) continue;
      const corner = Math.abs(lx) === 5 && Math.abs(lz) === 5;
      const gate = lz === -5 && Math.abs(lx) <= 1;
      let hgt;
      if (corner) hgt = rng() < 0.25 ? 2 : 4 + Math.floor(rng() * 2);
      else if (gate) hgt = 0;
      else hgt = Math.floor(rng() * 3.6); // 0..3, broken
      for (let k = 1; k <= hgt; k++) {
        const capped = k === hgt && corner && hgt >= 4;
        set(lx, L + k, lz, capped ? "minecraft:chiseled_sandstone" : k === 1 ? "minecraft:sandstone" : "minecraft:cut_sandstone");
      }
      // Sand drifted against the wall's foot outside, some on the top.
      if (hgt >= 2 && rng() < 0.35) {
        const ox = Math.abs(lx) === 5 ? Math.sign(lx) : 0;
        const oz = Math.abs(lz) === 5 ? Math.sign(lz) : 0;
        if (!corner) set(lx + ox, L + 1, lz + oz, "minecraft:sand");
      }
      if (hgt === 1 && rng() < 0.4) set(lx, L + 1, lz, "minecraft:sandstone_slab", { "minecraft:vertical_half": "bottom" });
    }
    yield;
  }

  // Pillars in the courtyard, some broken, one fallen over.
  for (const [lx, lz] of [[-3, -3], [3, -3], [-3, 3], [3, 3]]) {
    const hgt = rng() < 0.3 ? 1 + Math.floor(rng() * 2) : 3 + Math.floor(rng() * 2);
    for (let k = 1; k <= hgt; k++) set(lx, L + k, lz, k === hgt && hgt >= 3 ? "minecraft:chiseled_sandstone" : "minecraft:cut_sandstone");
    if (hgt <= 2) {
      // Its top lies beside it.
      const ox = lx > 0 ? -1 : 1;
      set(lx + ox, L + 1, lz, "minecraft:cut_sandstone");
    }
  }
  // An altar at the back with candles.
  set(0, L + 1, 3, "minecraft:chiseled_sandstone");
  set(0, L + 2, 3, "minecraft:candle", { candles: 2, lit: true });
  set(-1, L + 1, 3, "minecraft:sandstone_stairs", { weirdo_direction: WEIRDO[T.dir("east")], upside_down_bit: false });
  set(1, L + 1, 3, "minecraft:sandstone_stairs", { weirdo_direction: WEIRDO[T.dir("west")], upside_down_bit: false });
  yield;

  // Stairs down into the crypt from the front of the courtyard.
  const down = { weirdo_direction: WEIRDO[T.dir("north")], upside_down_bit: false };
  for (let k = 0; k <= 4; k++) {
    const lz = -4 + k;
    const y = L - 1 - k;
    for (let lx = -1; lx <= 1; lx++) {
      for (let yy = L - 5; yy < y; yy++) set(lx, yy, lz, "minecraft:cut_sandstone");
      set(lx, y, lz, "minecraft:sandstone_stairs", down);
      for (let yy = y + 1; yy <= L; yy++) set(lx, yy, lz, "minecraft:air");
    }
  }
  for (const lx of [-2, 2]) {
    for (let lz = -4; lz <= 0; lz++) set(lx, L + 1, lz, "minecraft:sandstone_slab", { "minecraft:vertical_half": "bottom" });
  }
  yield;

  // The crypt's things.
  set(0, L - 5, 4, "minecraft:chest", { "minecraft:cardinal_direction": T.dir("north") });
  for (const [lx, lz] of [[-4, 4], [4, 4], [-4, 1], [4, -1]]) set(lx, L - 5, lz, "minecraft:decorated_pot");
  for (const [lx, lz, n] of [[-2, 4, 3], [2, 4, 2], [-4, -2, 1], [4, 2, 0]]) {
    set(lx, L - 5, lz, "minecraft:candle", { candles: n, lit: true });
  }
  set(-3, L - 5, 2, "minecraft:bone_block", { pillar_axis: turns % 2 ? "z" : "x" });
  set(3, L - 5, 3, "minecraft:skeleton_skull", { facing_direction: 1 });
  for (const [lx, lz] of [[-4, 3], [4, 3], [-4, -4], [4, -4]]) if (rng() < 0.7) set(lx, L - 2, lz, "minecraft:web");
  yield;
}

const SHRINE_LOOT = [
  // [item, chance, min, max]
  ["minecraft:gold_ingot", 0.8, 1, 4],
  ["minecraft:gold_nugget", 0.7, 3, 9],
  ["minecraft:emerald", 0.6, 1, 3],
  ["minecraft:bone", 0.8, 2, 6],
  ["minecraft:rotten_flesh", 0.5, 1, 5],
  ["minecraft:iron_ingot", 0.4, 1, 3],
  ["mazacraft:antivenom", 0.6, 1, 2],
  ["mazacraft:scorpion_stinger", 0.5, 1, 2],
  ["minecraft:archer_pottery_sherd", 0.15, 1, 1],
  ["minecraft:skull_pottery_sherd", 0.15, 1, 1],
  ["minecraft:prize_pottery_sherd", 0.15, 1, 1],
  ["minecraft:golden_apple", 0.15, 1, 1],
  ["minecraft:diamond", 0.15, 1, 2],
  ["minecraft:saddle", 0.12, 1, 1],
  ["minecraft:name_tag", 0.12, 1, 1],
  ["minecraft:candle", 0.4, 1, 3],
];

function fillChest(dim, x, y, z, rng) {
  try {
    const c = dim.getBlock({ x, y, z })?.getComponent("minecraft:inventory")?.container;
    if (!c) return;
    const free = [];
    for (let i = 0; i < c.size; i++) free.push(i);
    for (const [id, chance, lo, hi] of SHRINE_LOOT) {
      if (rng() > chance || free.length === 0) continue;
      const slot = free.splice(Math.floor(rng() * free.length), 1)[0];
      try {
        c.setItem(slot, new ItemStack(id, lo + Math.floor(rng() * (hi - lo + 1))));
      } catch {
        // Unknown item in this version: skip it.
      }
    }
  } catch {
    // Not loaded.
  }
}

function* guardShrine(dim, cx, cz, L, survey, rng) {
  // Scorpions lie buried in the sand around the ruin.
  const count = 2 + Math.floor(rng() * 3);
  for (let k = 0; k < count; k++) {
    const t = rng() * Math.PI * 2;
    const rr = 7 + rng() * 3;
    const dx = Math.round(Math.cos(t) * rr);
    const dz = Math.round(Math.sin(t) * rr);
    let y = L;
    try {
      const top = dim.getTopmostBlock({ x: cx + dx, z: cz + dz });
      if (top) y = top.location.y;
    } catch {
      // Use the level.
    }
    const sc = spawn(dim, SCORPION, cx + dx, y + 1, cz + dz);
    if (sc) {
      try {
        sc.triggerEvent("mazacraft:burrow");
        setPose(sc, "buried");
      } catch {
        // It just wanders then.
      }
    }
    yield;
  }
}

async function buildShrine(dim, cx, cz, survey, options) {
  const rng = rngFor(cx, cz, 2);
  const inside = (dx, dz) => cheb(dx, dz) <= SHRINE_FLAT;
  const level = options.level ?? survey.evaluate(inside, options.forced, 2);
  if (level === undefined) return "reject";
  saveSite("shrine", cx, cz, level, "building");
  const turns = Math.floor(rng() * 4);
  const plan = shrinePlan(level, survey);
  await runJob(shapeGround(dim, cx, cz, survey, plan, level, rng));
  rescuePlayers(dim, cx, cz, survey.r);
  await runJob(buildShrineBlocks(dim, cx, cz, level, turns, rng));
  const [chx, chz] = turner(cx, cz, turns).at(0, 4);
  fillChest(dim, chx, level - 5, chz, rng);
  rescuePlayers(dim, cx, cz, survey.r);
  await runJob(guardShrine(dim, cx, cz, level, survey, rng));
  saveSite("shrine", cx, cz, level, "built");
  return "built";
}

// =================================================================== driver
async function buildSite(kind, dim, cx, cy, cz, options = {}) {
  busy = true;
  const r = KINDS[kind].survey;
  let area = false;
  try {
    area = addArea(dim, cx, cy, cz, r);
    if (!(await waitLoaded(dim, cx, cy, cz, r, area ? 600 : 100))) return "retry";
    const survey = new Survey(r);
    await runJob(survey.run(dim, cx, cz));
    if (!survey.complete) return "retry";
    if (kind === "pyramid") return await buildPyramid(dim, cx, cz, survey, options);
    return kind === "oasis" ? await buildOasis(dim, cx, cz, survey, options) : await buildShrine(dim, cx, cz, survey, options);
  } finally {
    if (area) removeArea(dim);
    busy = false;
  }
}

function onMarker(kind, block, dim) {
  if (busy) return;
  const { x, y, z } = block.location;
  const id = block.typeId;
  const removeMarker = () => {
    try {
      if (block.typeId === id) block.setType("minecraft:air");
    } catch {
      // Gone with the shaping.
    }
  };
  if (dim.id !== "minecraft:overworld") return removeMarker();
  const near = blockedBy(kind, x, z);
  let options = {};
  if (near) {
    // Finish a site interrupted by the world closing mid-build.
    if (near.x === x && near.z === z && near.state === "building") options = { level: near.y };
    else return removeMarker();
  }
  removeMarker();
  buildSite(kind, dim, x, y, z, options)
    .then((result) => {
      if (result === "retry") put(dim, x, y, z, id); // try again on a later tick
    })
    .catch(() => {});
}

const kindOf = (params) => {
  const k = /** @type {any} */ (params)?.kind;
  return k in KINDS ? k : "oasis";
};

system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
  blockComponentRegistry.registerCustomComponent("mazacraft:desert_site", {
    onTick({ block, dimension }, { params }) {
      onMarker(kindOf(params), block, dimension);
    },
    onRandomTick({ block, dimension }, { params }) {
      onMarker(kindOf(params), block, dimension);
    },
  });
});

// "/function mazacraft/oasis", "/function mazacraft/desert_shrine" and
// "/function mazacraft/pyramid" build one in front of you, for testing or
// creative worlds (the pyramid's centre is 80 blocks ahead).
const COMMANDS = { "mazacraft:oasis": "oasis", "mazacraft:desert_shrine": "shrine", "mazacraft:pyramid": "pyramid" };
system.afterEvents.scriptEventReceive.subscribe((e) => {
  const kind = COMMANDS[e.id];
  if (!kind) return;
  const p = e.sourceEntity;
  if (!p || p.typeId !== "minecraft:player" || busy) return;
  const v = p.getViewDirection();
  const len = Math.hypot(v.x, v.z) || 1;
  const ahead = kind === "pyramid" ? 80 : 30;
  const x = Math.floor(p.location.x + (v.x / len) * ahead);
  const z = Math.floor(p.location.z + (v.z / len) * ahead);
  buildSite(kind, p.dimension, x, Math.floor(p.location.y), z, { forced: true }).catch(() => {});
});
