// Mazacraft - Pillager cities (added in V8)
//
// A very rare world-generation feature drops a hidden marker block on open
// land (plains, savanna, meadow). When a player comes close enough for the
// marker to tick, this script turns the spot into a walled pillager city:
//
//   1. Load the whole area with a temporary ticking area.
//   2. Survey the ground (ignoring trees and plants) and pick the city's
//      level: the median height of the footprint. Spots that are too steep
//      or too wet are rejected and the marker is removed.
//   3. Level the ground. Inside the footprint everything is cut or filled to
//      that level with dirt under a grass top (stone deeper down). Around it
//      a ring of up to 14 blocks clamps the terrain to a slope of at most one
//      block per block, so the city sits in the landscape with grass slopes
//      instead of cliffs, floating ledges or bare dirt walls.
//   4. Paint the roads, then place the pieces (structures from
//      tools/city_assets.py): the keep, walls, corner towers, gatehouses and
//      32 building plots.
//   5. Connect fences and iron bars, close the gates with fence gates, and
//      spawn the garrison from the hidden mazacraft:city_spawn markers.
//
// Everything spawned is persistent, so the city stays full until a player
// clears it, and nothing respawns afterwards. Captive villagers are their own
// mob (mazacraft:captive_villager): illagers ignore them, so they survive in
// their cages. Using one turns it back into a real villager of the same job.

import { world, system, BlockPermutation, BlockVolume, StructureRotation } from "@minecraft/server";
import { PIECES, KIND } from "./pieces.js";

const MARKER_COMPONENT = "mazacraft:pillager_city";
const CAPTIVE = "mazacraft:captive_villager";
const CITIES_PROP = "mazacraft:pillager_cities";
const ROT_PROP = "mazacraft:structure_turns_clockwise";
const TICKING_AREA = "mazacraft_city";
const CITY_TAG = "mazacraft_city";

const SPACING = 640; // minimum distance between two cities
const FLAT = 46; // levelled square: |dx|, |dz| <= FLAT (walls at 41..43)
const SURVEY = 60; // the slope ring reaches out to here
const SIZE = SURVEY * 2 + 1;
const HEIGHT = 26; // tallest piece (the keep) above the ground layer

const CELL_SPANS = [
  [3, 12],
  [15, 26],
  [29, 38],
];
const WALL_STARTS = [-38, -27, -16, 6, 17, 28];
const ROTATIONS = [
  StructureRotation.None,
  StructureRotation.Rotate90,
  StructureRotation.Rotate180,
  StructureRotation.Rotate270,
];
const N = 0,
  E = 1,
  S = 2,
  W = 3;

const MOBS = {
  [KIND.pillager]: "minecraft:pillager",
  [KIND.vindicator]: "minecraft:vindicator",
  [KIND.evoker]: "minecraft:evocation_illager",
  [KIND.witch]: "minecraft:witch",
  [KIND.ravager]: "minecraft:ravager",
  [KIND.captain]: "minecraft:pillager",
};
// city_spawn kind -> index into the vanilla villager profession textures.
const JOBS = {
  [KIND.farmer]: 1,
  [KIND.fletcher]: 4,
  [KIND.librarian]: 5,
  [KIND.cleric]: 7,
  [KIND.armorer]: 8,
  [KIND.weaponsmith]: 9,
  [KIND.toolsmith]: 10,
  [KIND.butcher]: 11,
  [KIND.leatherworker]: 12,
  [KIND.mason]: 13,
};
// profession texture index -> villager_v2 "become" event suffix.
const BECOME = {
  1: "farmer",
  4: "fletcher",
  5: "librarian",
  7: "cleric",
  8: "armorer",
  9: "weaponsmith",
  10: "toolsmith",
  11: "butcher",
  12: "leatherworker",
  13: "mason",
};

// What goes in the 32 plots. Cages first so they get plots on the main roads.
const PLOTS = [
  "cages_a", "cages_b", "cages_c", "cages_a",
  "watchtower", "watchtower", "farm", "farm", "pen", "pen",
  "barracks", "barracks", "barracks", "smithy", "smithy", "storage", "storage",
  "training", "training", "tent", "tent", "tent", "witch_den", "campfire", "campfire",
  "house_a", "house_a", "house_a", "house_a", "house_b", "house_b", "house_b",
];

let busy = false;

// ------------------------------------------------------------------ helpers
function rngFor(x, z) {
  let a = (Math.imul(x, 73856093) ^ Math.imul(z, 19349663) ^ 0x5bd1e995) >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function pick(rng, list) {
  return list[Math.floor(rng() * list.length)];
}

function runJob(gen) {
  return new Promise((resolve, reject) => {
    system.runJob(
      (function* () {
        try {
          yield* gen;
          resolve();
        } catch (e) {
          reject(e);
        }
      })()
    );
  });
}

function loadCities() {
  try {
    const raw = world.getDynamicProperty(CITIES_PROP);
    return typeof raw === "string" ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function saveCity(x, z, y, state) {
  const cities = loadCities().filter((c) => !(c.x === x && c.z === z));
  cities.push({ x, z, y, state });
  world.setDynamicProperty(CITIES_PROP, JSON.stringify(cities));
}

function nearestCity(x, z) {
  let best;
  let bestD = Infinity;
  for (const c of loadCities()) {
    const d = Math.hypot(c.x - x, c.z - z);
    if (d < bestD) {
      bestD = d;
      best = c;
    }
  }
  return best ? { city: best, distance: bestD } : undefined;
}

function setType(dim, x, y, z, id) {
  try {
    dim.setBlockType({ x, y, z }, id);
  } catch {
    // Outside the world or not loaded; skip.
  }
}

function fillColumn(dim, x, z, y0, y1, id) {
  if (y1 < y0) return;
  try {
    dim.fillBlocks(new BlockVolume({ x, y: y0, z }, { x, y: y1, z }), id);
  } catch {
    for (let y = y0; y <= y1; y++) setType(dim, x, y, z, id);
  }
}

const NOT_GROUND =
  /(leaves|_log$|_wood$|stem|hyphae|fence|wall|slab|stairs|button|plate|torch|lantern|wire|vine|carpet|snow_layer|mushroom_block|bee_nest|pumpkin|melon|bamboo|cactus|dripstone|amethyst|sapling|mazacraft:)/;
const GROUND =
  /(grass_block|dirt|podzol|mycelium|stone|granite|diorite|andesite|sand|gravel|clay|terracotta|_ore$|tuff|calcite|deepslate|mud$|moss_block|snow$|ice$|bedrock|grass_path)/;

function isGround(id) {
  return GROUND.test(id) && !NOT_GROUND.test(id);
}

function isFluid(id) {
  return id.endsWith("water") || id.endsWith("lava");
}

function cheb(dx, dz) {
  return Math.max(Math.abs(dx), Math.abs(dz));
}

// ------------------------------------------------------------------ loading
function chunkPoints(cx, cz, r, y) {
  const pts = [];
  for (let x = cx - r; x <= cx + r + 15; x += 16) {
    for (let z = cz - r; z <= cz + r + 15; z += 16) {
      pts.push({ x: Math.min(x, cx + r), y, z: Math.min(z, cz + r) });
    }
  }
  return pts;
}

function areaLoaded(dim, cx, cz, y) {
  return chunkPoints(cx, cz, SURVEY, y).every((p) => {
    try {
      return dim.isChunkLoaded(p) && dim.getBlock(p) !== undefined;
    } catch {
      return false;
    }
  });
}

function addTickingArea(dim, cx, cy, cz) {
  try {
    dim.runCommand(
      `tickingarea add ${cx - SURVEY} ${cy} ${cz - SURVEY} ${cx + SURVEY} ${cy} ${cz + SURVEY} ${TICKING_AREA}`
    );
    return true;
  } catch {
    return false;
  }
}

function removeTickingArea(dim) {
  try {
    dim.runCommand(`tickingarea remove ${TICKING_AREA}`);
  } catch {
    // Already gone.
  }
}

async function waitLoaded(dim, cx, cy, cz, ticks) {
  for (let t = 0; t < ticks; t += 10) {
    if (areaLoaded(dim, cx, cz, cy)) return true;
    await system.waitTicks(10);
  }
  return false;
}

// ------------------------------------------------------------------- survey
class Survey {
  constructor() {
    this.h = new Int16Array(SIZE * SIZE); // ground height
    this.s = new Int16Array(SIZE * SIZE); // surface (water top if wet)
    this.top = new Int16Array(SIZE * SIZE); // highest block of any kind
    this.wet = new Uint8Array(SIZE * SIZE);
    this.complete = false;
  }

  static index(dx, dz) {
    return (dz + SURVEY) * SIZE + (dx + SURVEY);
  }

  *run(dim, cx, cz) {
    for (let dz = -SURVEY; dz <= SURVEY; dz++) {
      for (let dx = -SURVEY; dx <= SURVEY; dx++) {
        const col = this.column(dim, cx + dx, cz + dz);
        if (!col) return;
        const i = Survey.index(dx, dz);
        this.h[i] = col.h;
        this.s[i] = col.s;
        this.top[i] = col.top;
        this.wet[i] = col.wet ? 1 : 0;
        if ((dx & 15) === 0) yield;
      }
    }
    this.complete = true;
  }

  column(dim, x, z) {
    let top;
    try {
      top = dim.getTopmostBlock({ x, z });
    } catch {
      return undefined;
    }
    if (!top) return undefined;
    const topY = top.location.y;
    let water = undefined;
    for (let y = topY; y > topY - 64; y--) {
      let b;
      try {
        b = dim.getBlock({ x, y, z });
      } catch {
        return undefined;
      }
      if (!b) return undefined;
      const id = b.typeId;
      if (isFluid(id)) {
        if (water === undefined) water = y;
        continue;
      }
      if (isGround(id)) return { h: y, s: water ?? y, top: topY, wet: water !== undefined };
    }
    return { h: topY - 64, s: water ?? topY - 64, top: topY, wet: water !== undefined };
  }

  // The city level: the median surface height of the levelled square.
  // Returns undefined if the spot is too wet, rough or steep for a city.
  evaluate(forced) {
    const flat = [];
    let wet = 0;
    for (let dz = -FLAT; dz <= FLAT; dz++) {
      for (let dx = -FLAT; dx <= FLAT; dx++) {
        const i = Survey.index(dx, dz);
        flat.push(this.s[i]);
        if (this.wet[i]) wet++;
      }
    }
    flat.sort((a, b) => a - b);
    const level = flat[flat.length >> 1];
    if (forced) return level;
    let dev = 0;
    let far = 0;
    for (const s of flat) {
      dev += Math.abs(s - level);
      if (Math.abs(s - level) > 10) far++;
    }
    let edge = 0;
    let edgeBad = 0;
    for (let dz = -SURVEY; dz <= SURVEY; dz++) {
      for (let dx = -SURVEY; dx <= SURVEY; dx++) {
        if (cheb(dx, dz) < SURVEY - 1) continue;
        edge++;
        if (Math.abs(this.s[Survey.index(dx, dz)] - level) > SURVEY - FLAT - 1) edgeBad++;
      }
    }
    const n = flat.length;
    const ok =
      level >= 60 && wet <= n * 0.02 && dev / n <= 5 && far <= n * 0.08 && edgeBad <= edge * 0.02;
    return ok ? level : undefined;
  }
}

// ----------------------------------------------------------------- levelling
// Target height of a column: flat inside, clamped to a 1-in-1 slope outside.
function targetHeight(dx, dz, level, surface) {
  const c = cheb(dx, dz);
  if (c <= FLAT) return level;
  const k = c - FLAT;
  return Math.min(level + k, Math.max(level - k, surface));
}

function* levelGround(dim, cx, cz, level, survey) {
  let n = 0;
  for (let dz = -SURVEY; dz <= SURVEY; dz++) {
    for (let dx = -SURVEY; dx <= SURVEY; dx++) {
      const i = Survey.index(dx, dz);
      const h = survey.h[i];
      const s = survey.s[i];
      const top = Math.max(survey.top[i], s);
      const d = targetHeight(dx, dz, level, s);
      const c = cheb(dx, dz);
      const x = cx + dx;
      const z = cz + dz;
      // Cut: everything above the new top goes, including trees next to
      // the walls. Untouched slope columns further out keep their plants.
      if (top > d && (s > d || c <= FLAT + 4)) fillColumn(dim, x, z, d + 1, top + 1, "minecraft:air");
      // Fill: dirt under the top, stone deeper down, never bare dirt on top.
      if (h < d) {
        fillColumn(dim, x, z, h + 1, d - 4, "minecraft:stone");
        fillColumn(dim, x, z, Math.max(h + 1, d - 3), d - 1, "minecraft:dirt");
      }
      if (h !== d || c <= FLAT) setType(dim, x, d, z, "minecraft:grass_block");
      if (++n % 48 === 0) yield;
    }
  }
}

// Where the slope ring meets untouched land that is more than a block
// higher or lower, the step shows its side. Face any dirt there with stone,
// like a natural cliff, so no bare dirt is left showing.
function* faceEdges(dim, cx, cz, level, survey) {
  const faceColumn = (x, z, y0, y1) => {
    for (let y = y0; y <= y1; y++) {
      try {
        const b = dim.getBlock({ x, y, z });
        if (b && (b.typeId === "minecraft:dirt" || b.typeId === "minecraft:grass_block")) b.setType("minecraft:stone");
      } catch {
        // Not loaded.
      }
    }
  };
  for (let dz = -SURVEY; dz <= SURVEY; dz++) {
    for (let dx = -SURVEY; dx <= SURVEY; dx++) {
      if (cheb(dx, dz) !== SURVEY) continue;
      const i = Survey.index(dx, dz);
      const d = targetHeight(dx, dz, level, survey.s[i]);
      for (const [ox, oz] of [[Math.sign(dx), 0], [0, Math.sign(dz)]]) {
        if ((ox === 0 && oz === 0) || (ox !== 0 && Math.abs(dx) !== SURVEY) || (oz !== 0 && Math.abs(dz) !== SURVEY)) continue;
        const outside = survey.column(dim, cx + dx + ox, cz + dz + oz);
        if (!outside) continue;
        if (outside.s >= d + 2) faceColumn(cx + dx + ox, cz + dz + oz, d + 1, outside.s - 1);
        if (d >= outside.s + 2) faceColumn(cx + dx, cz + dz, outside.s + 1, d - 1);
      }
    }
    yield;
  }
}

function rescuePlayers(dim, cx, cz) {
  for (const p of dim.getPlayers()) {
    const l = p.location;
    if (cheb(l.x - cx, l.z - cz) > SURVEY) continue;
    try {
      const feet = dim.getBlock({ x: Math.floor(l.x), y: Math.floor(l.y), z: Math.floor(l.z) });
      const head = feet?.above();
      if ((feet && !feet.isAir && !feet.isLiquid) || (head && !head.isAir && !head.isLiquid)) {
        const top = dim.getTopmostBlock({ x: l.x, z: l.z });
        if (top) p.teleport({ x: l.x, y: top.location.y + 1, z: l.z });
      }
    } catch {
      // Not loaded; leave them be.
    }
  }
}

// ------------------------------------------------------------------ building
// Learn once per world which way Rotate90 turns a structure, so every
// piece can be turned to face its road.
function rotationSense(dim, x, y, z) {
  const saved = world.getDynamicProperty(ROT_PROP);
  if (typeof saved === "boolean") return saved;
  let clockwise = true;
  try {
    world.structureManager.place("mazacraft:city/probe", dim, { x, y, z }, { rotation: StructureRotation.Rotate90 });
    const se = dim.getBlock({ x: x + 1, y, z: z + 1 });
    const nw = dim.getBlock({ x, y, z });
    if (se && !se.isAir) {
      clockwise = true;
      world.setDynamicProperty(ROT_PROP, true);
    } else if (nw && !nw.isAir) {
      clockwise = false;
      world.setDynamicProperty(ROT_PROP, false);
    }
  } catch {
    // Fall back to clockwise.
  }
  for (const [ax, az] of [[0, 0], [1, 0], [0, 1], [1, 1]]) setType(dim, x + ax, y, z + az, "minecraft:air");
  return clockwise;
}

// Place a piece turned `turns` quarter turns clockwise (its front then
// faces N/E/S/W for 0/1/2/3), centred in the box x0..x1, z0..z1.
function placePiece(dim, name, x0, x1, z0, z1, y, turns, clockwise) {
  const [sx, , sz] = PIECES[name];
  const odd = turns % 2 === 1;
  const w = odd ? sz : sx;
  const d = odd ? sx : sz;
  const px = x0 + Math.floor((x1 - x0 + 1 - w) / 2);
  const pz = z0 + Math.floor((z1 - z0 + 1 - d) / 2);
  const rotation = ROTATIONS[clockwise ? turns % 4 : (4 - (turns % 4)) % 4];
  try {
    world.structureManager.place(`mazacraft:city/${name}`, dim, { x: px, y, z: pz }, { rotation });
  } catch {
    // A missing structure must not stop the rest of the city.
  }
}

function roadBlock(rng, w) {
  const r = rng();
  if (Math.abs(w) === 2) return r < 0.25 ? "minecraft:mossy_cobblestone" : "minecraft:cobblestone";
  return r < 0.12 ? "minecraft:cracked_stone_bricks" : r < 0.22 ? "minecraft:mossy_stone_bricks" : "minecraft:stone_bricks";
}

function pathBlock(rng) {
  const r = rng();
  return r < 0.68 ? "minecraft:grass_path" : r < 0.88 ? "minecraft:gravel" : "minecraft:cobblestone";
}

function lampPost(dim, x, y, z) {
  setType(dim, x, y, z, "minecraft:cobblestone");
  setType(dim, x, y + 1, z, "minecraft:dark_oak_fence");
  setType(dim, x, y + 2, z, "minecraft:dark_oak_fence");
  setType(dim, x, y + 3, z, "minecraft:lantern");
}

function* paintGround(dim, cx, cz, T, rng) {
  // Plaza around the keep.
  for (let dz = -12; dz <= 12; dz++) {
    for (let dx = -12; dx <= 12; dx++) {
      const edge = cheb(dx, dz) === 12;
      const r = rng();
      const id = edge
        ? "minecraft:stone_bricks"
        : (dx + dz) % 2 === 0
          ? "minecraft:polished_andesite"
          : r < 0.2
            ? "minecraft:cracked_stone_bricks"
            : "minecraft:stone_bricks";
      setType(dim, cx + dx, T, cz + dz, id);
    }
    yield;
  }
  // Alleys between the plots and a ring path inside the walls.
  const lanes = [13, 14, 27, 28, 39, 40];
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      for (let v = 3; v <= 40; v++) {
        for (const u of lanes) {
          setType(dim, cx + sx * u, T, cz + sz * v, pathBlock(rng));
          setType(dim, cx + sx * v, T, cz + sz * u, pathBlock(rng));
        }
      }
      yield;
    }
  }
  // Main roads from the plaza out through the gates.
  for (let t = 13; t <= 46; t++) {
    for (let w = -2; w <= 2; w++) {
      for (const sgn of [-1, 1]) {
        setType(dim, cx + w, T, cz + sgn * t, roadBlock(rng, w));
        setType(dim, cx + sgn * t, T, cz + w, roadBlock(rng, w));
      }
    }
    if (t % 4 === 0) yield;
  }
  // Lamps along the main roads and campfires at the plaza corners.
  for (const t of [16, 24, 32]) {
    for (const sgn of [-1, 1]) {
      lampPost(dim, cx + 2, T, cz + sgn * t);
      lampPost(dim, cx - 2, T, cz + sgn * (t + 4));
      lampPost(dim, cx + sgn * t, T, cz - 2);
      lampPost(dim, cx + sgn * (t + 4), T, cz + 2);
    }
  }
  for (const [dx, dz] of [[-10, -10], [10, -10], [-10, 10], [10, 10]]) {
    setType(dim, cx + dx, T + 1, cz + dz, "minecraft:campfire");
  }
  for (const [dx, dz] of [[-12, -5], [12, 5], [5, -12], [-5, 12]]) lampPost(dim, cx + dx, T, cz + dz);
  yield;
}

function plotCells(rng) {
  const cells = [];
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      for (let i = 0; i < 3; i++) {
        for (let j = 0; j < 3; j++) {
          if (i === 0 && j === 0) continue; // the plaza
          let face;
          if (j === 0) face = sz > 0 ? N : S; // onto the east-west road
          else if (i === 0) face = sx > 0 ? W : E; // onto the north-south road
          else face = sz > 0 ? N : S; // onto the alley nearer the middle
          cells.push({ sx, sz, i, j, face, key: rng() });
        }
      }
    }
  }
  return cells.sort((a, b) => a.key - b.key);
}

function assignPlots(rng) {
  const cells = plotCells(rng);
  const taken = new Set();
  const out = [];
  const prefer = {
    cages_a: (c) => c.i === 0 || c.j === 0,
    cages_b: (c) => c.i === 0 || c.j === 0,
    cages_c: (c) => c.i === 0 || c.j === 0,
    watchtower: (c) => c.i === 2 && c.j === 2,
    farm: (c) => c.i === 2 || c.j === 2,
    pen: (c) => c.i === 2 || c.j === 2,
  };
  for (const name of PLOTS) {
    const want = prefer[name];
    let cell = want && cells.find((c) => !taken.has(c) && want(c));
    if (!cell) cell = cells.find((c) => !taken.has(c));
    if (!cell) break;
    taken.add(cell);
    out.push({ name, cell });
  }
  return out;
}

function* buildPieces(dim, cx, cz, T, clockwise, rng) {
  yield* paintGround(dim, cx, cz, T, rng);
  placePiece(dim, "keep", cx - 7, cx + 7, cz - 7, cz + 7, T, 0, clockwise);
  yield;
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      const x = cx + sx * 42;
      const z = cz + sz * 42;
      placePiece(dim, "corner_tower", x - 4, x + 4, z - 4, z + 4, T, 0, clockwise);
    }
  }
  yield;
  placePiece(dim, "gatehouse", cx - 5, cx + 5, cz - 45, cz - 38, T, 0, clockwise);
  placePiece(dim, "gatehouse", cx - 5, cx + 5, cz + 38, cz + 45, T, 0, clockwise);
  placePiece(dim, "gatehouse", cx + 38, cx + 45, cz - 5, cz + 5, T, 1, clockwise);
  placePiece(dim, "gatehouse", cx - 45, cx - 38, cz - 5, cz + 5, T, 1, clockwise);
  yield;
  for (const a of WALL_STARTS) {
    placePiece(dim, "wall", cx + a, cx + a + 10, cz - 43, cz - 41, T, N, clockwise);
    placePiece(dim, "wall", cx + a, cx + a + 10, cz + 41, cz + 43, T, S, clockwise);
    placePiece(dim, "wall", cx + 41, cx + 43, cz + a, cz + a + 10, T, E, clockwise);
    placePiece(dim, "wall", cx - 43, cx - 41, cz + a, cz + a + 10, T, W, clockwise);
    yield;
  }
  for (const { name, cell } of assignPlots(rng)) {
    const [u0, u1] = CELL_SPANS[cell.i];
    const [v0, v1] = CELL_SPANS[cell.j];
    const xa = cx + cell.sx * u0;
    const xb = cx + cell.sx * u1;
    const za = cz + cell.sz * v0;
    const zb = cz + cell.sz * v1;
    placePiece(dim, name, Math.min(xa, xb), Math.max(xa, xb), Math.min(za, zb), Math.max(za, zb), T, cell.face, clockwise);
    yield;
  }
}

// ------------------------------------------------------- fences, gates, mobs
const PANES = /(iron_bars|glass_pane)$/;
const FENCES = /(_fence|_fence_gate)$/;
const SOLID =
  /(planks|_log$|_wood$|cobblestone$|stone_bricks$|polished_andesite|mud_bricks|hay_block|^minecraft:stone$|_bricks$|target|table$|barrel|furnace|smoker)/;

function connects(selfIsPane, nb) {
  if (!nb) return false;
  const id = nb.typeId;
  if (SOLID.test(id)) return true;
  return selfIsPane ? PANES.test(id) || id.endsWith("_wall") : FENCES.test(id);
}

function connectBlock(block) {
  const pane = PANES.test(block.typeId);
  const states = {
    "minecraft:connection_north": connects(pane, block.north()),
    "minecraft:connection_south": connects(pane, block.south()),
    "minecraft:connection_east": connects(pane, block.east()),
    "minecraft:connection_west": connects(pane, block.west()),
  };
  try {
    block.setPermutation(BlockPermutation.resolve(block.typeId, states));
  } catch {
    // Older game versions work the connections out by themselves.
  }
}

function gatePermutation(facing) {
  const old = { south: 0, west: 1, north: 2, east: 3 }[facing];
  for (const states of [
    { "minecraft:cardinal_direction": facing, open_bit: false, in_wall_bit: false },
    { direction: old, open_bit: false, in_wall_bit: false },
  ]) {
    try {
      return BlockPermutation.resolve("minecraft:dark_oak_fence_gate", states);
    } catch {
      // Try the next naming.
    }
  }
  return undefined;
}

function* closeGates(dim, cx, cz, T) {
  const ns = gatePermutation("north");
  const ew = gatePermutation("east");
  for (let w = -2; w <= 2; w++) {
    for (const d of [41, 42]) {
      for (const sgn of [-1, 1]) {
        try {
          if (ns) dim.setBlockPermutation({ x: cx + w, y: T + 1, z: cz + sgn * d }, ns);
          if (ew) dim.setBlockPermutation({ x: cx + sgn * d, y: T + 1, z: cz + w }, ew);
        } catch {
          // Not loaded.
        }
      }
    }
  }
  yield;
}

function* scanCity(dim, cx, cz, T, spawns) {
  const types = ["mazacraft:city_spawn", "minecraft:iron_bars", "minecraft:dark_oak_fence"];
  const r = FLAT;
  for (let x = cx - r; x <= cx + r; x += 16) {
    for (let z = cz - r; z <= cz + r; z += 16) {
      const from = { x, y: T, z };
      const to = { x: Math.min(x + 15, cx + r), y: T + HEIGHT, z: Math.min(z + 15, cz + r) };
      let found;
      try {
        found = dim.getBlocks(new BlockVolume(from, to), { includeTypes: types }, true);
      } catch {
        continue;
      }
      const bars = [];
      for (const loc of found.getBlockLocationIterator()) {
        const b = dim.getBlock(loc);
        if (!b) continue;
        if (b.typeId === "mazacraft:city_spawn") {
          spawns.push({ kind: b.permutation.getState("mazacraft:kind") ?? 0, loc: { ...loc } });
          b.setType("minecraft:air");
        } else bars.push(b);
      }
      for (const b of bars) connectBlock(b);
      yield;
    }
  }
}

function spawnMob(dim, id, loc) {
  try {
    const e = dim.spawnEntity(id, loc, { initialPersistence: true });
    e.addTag(CITY_TAG);
    return e;
  } catch {
    return undefined;
  }
}

function* populate(dim, cx, cz, T, spawns, rng) {
  for (const { kind, loc } of spawns) {
    const at = { x: loc.x + 0.5, y: loc.y, z: loc.z + 0.5 };
    if (kind in JOBS) {
      const c = spawnMob(dim, CAPTIVE, at);
      try {
        c?.triggerEvent(`mazacraft:job_${JOBS[kind]}`);
      } catch {
        // Keeps the plain look.
      }
    } else if (MOBS[kind]) {
      const e = spawnMob(dim, MOBS[kind], at);
      if (e && kind === KIND.captain) {
        try {
          e.triggerEvent("minecraft:promote_to_illager_captain");
        } catch {
          // A plain pillager then.
        }
      }
    }
    yield;
  }
  // Ravagers with pillager riders patrol the main roads.
  const roads = [
    { x: cx, z: cz - 26 },
    { x: cx + 26, z: cz },
    { x: cx, z: cz + 30 },
    { x: cx - 30, z: cz },
  ];
  roads.splice(Math.floor(rng() * roads.length), 1); // three of the four roads
  for (const p of roads) {
    const at = { x: p.x + 0.5, y: T + 1, z: p.z + 0.5 };
    const ravager = spawnMob(dim, "minecraft:ravager", at);
    const rider = spawnMob(dim, "minecraft:pillager", at);
    try {
      if (ravager && rider) ravager.getComponent("minecraft:rideable")?.addRider(rider);
    } catch {
      // They patrol separately then.
    }
    yield;
  }
}

// ------------------------------------------------------------------- driver
async function buildCity(dim, cx, cy, cz, options = {}) {
  busy = true;
  let area = false;
  try {
    area = addTickingArea(dim, cx, cy, cz);
    if (!(await waitLoaded(dim, cx, cy, cz, area ? 1200 : 200))) return "retry";
    const survey = new Survey();
    await runJob(survey.run(dim, cx, cz));
    if (!survey.complete) return "retry";
    const level = options.level ?? survey.evaluate(options.forced);
    if (level === undefined) return "reject";
    saveCity(cx, cz, level, "building");
    const rng = rngFor(cx, cz);
    await runJob(levelGround(dim, cx, cz, level, survey));
    await runJob(faceEdges(dim, cx, cz, level, survey));
    rescuePlayers(dim, cx, cz);
    const clockwise = rotationSense(dim, cx, level + 40, cz);
    await runJob(buildPieces(dim, cx, cz, level, clockwise, rng));
    await system.waitTicks(20);
    const spawns = [];
    await runJob(scanCity(dim, cx, cz, level, spawns));
    await runJob(closeGates(dim, cx, cz, level));
    rescuePlayers(dim, cx, cz);
    await runJob(populate(dim, cx, cz, level, spawns, rng));
    saveCity(cx, cz, level, "built");
    return "built";
  } finally {
    if (area) removeTickingArea(dim);
    busy = false;
  }
}

function onMarker(block, dim) {
  if (busy) return;
  const { x, y, z } = block.location;
  const removeMarker = () => {
    try {
      if (block.typeId === "mazacraft:pillager_city_marker") block.setType("minecraft:air");
    } catch {
      // Already gone with the levelling.
    }
  };
  if (dim.id !== "minecraft:overworld") return removeMarker();
  const near = nearestCity(x, z);
  let options = {};
  if (near && near.distance < SPACING) {
    // Finish a city that was interrupted (the world closed mid-build).
    if (near.distance === 0 && near.city.state === "building") options = { level: near.city.y };
    else return removeMarker();
  }
  buildCity(dim, x, y, z, options)
    .then((result) => {
      if (result !== "retry") removeMarker();
    })
    .catch(() => removeMarker());
}

system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
  blockComponentRegistry.registerCustomComponent(MARKER_COMPONENT, {
    onTick({ block, dimension }) {
      onMarker(block, dimension);
    },
    // Backup in case the world-generated marker never got its first tick.
    onRandomTick({ block, dimension }) {
      onMarker(block, dimension);
    },
  });
});

// "/function mazacraft/pillager_city" builds one 70 blocks in front of you,
// on any terrain, for testing or for creative worlds.
system.afterEvents.scriptEventReceive.subscribe((e) => {
  if (e.id !== "mazacraft:pillager_city") return;
  const p = e.sourceEntity;
  if (!p || p.typeId !== "minecraft:player" || busy) return;
  const v = p.getViewDirection();
  const len = Math.hypot(v.x, v.z) || 1;
  const x = Math.floor(p.location.x + (v.x / len) * 70);
  const z = Math.floor(p.location.z + (v.z / len) * 70);
  buildCity(p.dimension, x, Math.floor(p.location.y), z, { forced: true }).catch(() => {});
});

// Using a captive villager sets it free: it becomes a real villager with
// the same job (and the illagers will go after it, so clear them first).
world.afterEvents.dataDrivenEntityTrigger.subscribe(
  ({ entity }) => {
    if (!entity.isValid) return;
    const dim = entity.dimension;
    const loc = entity.location;
    const job = BECOME[entity.getComponent("minecraft:variant")?.value ?? 0];
    entity.remove();
    try {
      const v = dim.spawnEntity("minecraft:villager_v2", loc);
      if (job) v.triggerEvent(`minecraft:become_${job}`);
      dim.spawnParticle("minecraft:villager_happy", { x: loc.x, y: loc.y + 1.2, z: loc.z });
      dim.playSound("mob.villager.yes", loc);
    } catch {
      // Unloaded mid-way; nothing to do.
    }
  },
  { entityTypes: [CAPTIVE], eventTypes: ["mazacraft:free"] }
);
