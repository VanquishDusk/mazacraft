// The Great Pyramid (V11).
//
// One giant pyramid per desert region, built into the dunes the same careful
// way as the other desert sites: the ground is levelled into a sand plaza and
// sloped back out to the untouched desert, so the pyramid sits IN the land.
//
// Above ground: 41 layers of sandstone, faced with smooth sandstone steps and
// capped in gold, with sand drifted against its feet.
//
// Inside, laid out like the real one at Giza:
//   * the original entrance high on the north face under a chevron gable,
//     opening into the long Descending Passage;
//   * the Ascending Passage, still blocked by its granite plugs, and the
//     rough Robbers' Tunnel hacked round them from the foot of the north face;
//   * a vestibule with the Well Shaft dropping back down to the Descending
//     Passage, the low corridor to the gabled Queen's Chamber, and the Grand
//     Gallery climbing on to the red granite King's Chamber, its relieving
//     chambers stacked above and two air shafts running out to the faces;
//   * deep under the bedrock, the unfinished Subterranean Chamber with its
//     pit, and below that the Pharaoh's Hall: a great pillared hall under a
//     starry blue ceiling, where the Mummy Pharaoh lies with its four canopic
//     jars, and a sealed treasure vault behind a false door.
//
// mummy.js runs the boss fight; it finds the hall through pyramidSpots().

import { BlockVolume, ItemStack } from "@minecraft/server";
import { put, rngFor, runJob, saveSite, cheb, sloped, distanceField, shapeGround, rescuePlayers } from "./terrain.js";

export const PYRAMID_SURVEY = 60;
const H = 40; // the pyramid is 2H + 1 blocks wide at the base and H + 1 tall
const PLAZA = H + 4; // flat sand round it

// Block ids used a lot.
const SS = "minecraft:sandstone";
const SMOOTH = "minecraft:smooth_sandstone";
const CUT = "minecraft:cut_sandstone";
const CHISELED = "minecraft:chiseled_sandstone";
const GRANITE = "minecraft:polished_granite";
const AIR = "minecraft:air";
const STEP = "minecraft:smooth_sandstone_stairs";
const SLAB = "minecraft:smooth_sandstone_slab";

// weirdo_direction: the side a stair climbs towards.
const CLIMB = { east: 0, west: 1, south: 2, north: 3 };
const stair = (dir, upside = false) => ({ weirdo_direction: CLIMB[dir], upside_down_bit: upside });
// A ladder's facing_direction: the way it faces, away from its wall.
const LADDER = { north: 2, south: 3, west: 4, east: 5 };

/** Where the boss fight happens, relative to the pyramid centre and level. */
export function pyramidSpots(x, z, L) {
  const floor = L - 38;
  return {
    floor,
    sarcophagus: { x, y: floor + 2, z: z + 50 },
    jars: [
      { x: x - 4, y: floor + 3, z: z + 49 },
      { x: x + 4, y: floor + 3, z: z + 49 },
      { x: x - 4, y: floor + 3, z: z + 52 },
      { x: x + 4, y: floor + 3, z: z + 52 },
    ],
    // The arena: the hall floor, with the stair ramp in the middle of its north half.
    hall: { x0: x - 16, x1: x + 16, z0: z + 22, z1: z + 54, y0: floor, y1: L - 18 },
    door: { x0: x - 1, x1: x + 1, y0: floor + 1, y1: floor + 4, z: z + 55 },
    vault: { x0: x - 4, x1: x + 4, z0: z + 56, z1: z + 59 },
  };
}

// =================================================================== layout
// Every room or passage is a list of boxes in local coordinates (x and z from
// the centre, y absolute). The builder lines them all first, then carves them
// all, so where two spaces meet they always open into each other.

/** Half-width of the pyramid layer at height y (above the ground). */
const half = (L, y) => L + 1 + H - y;

function box(x0, x1, y0, y1, z0, z1) {
  return { x0: Math.min(x0, x1), x1: Math.max(x0, x1), y0: Math.min(y0, y1), y1: Math.max(y0, y1), z0: Math.min(z0, z1), z1: Math.max(z0, z1) };
}

// Descending Passage floor: down one block for every two, from the entrance
// at L+7 on the north face to L-12 deep under the pyramid.
const DP_Z0 = -34;
const DP_Z1 = 5;
const dpFloor = (L, z) => L + 7 - Math.floor((Math.min(z, 4) - DP_Z0) / 2);
// Ascending Passage: a stair from the Descending Passage roof up to the vestibule.
const AP_Z0 = -24;
const AP_Z1 = -18;
const apFloor = (L, z) => L + 6 + (z - AP_Z0);
// Robbers' Tunnel: at the foot of the north face, then climbing round the plugs.
const RT_X0 = -5;
const RT_X1 = -3;
const rtFloor = (L, z) => (z <= -33 ? L : z <= -22 ? L + (z + 33) : L + 11);
// Grand Gallery: from the vestibule ledge up to the Great Step.
const GG_Z0 = -12;
const GG_Z1 = 1;
const ggFloor = (L, z) => L + 16 + Math.floor((z - GG_Z0) / 3);

export function pyramidLayout(L) {
  const S = {};
  const add = (name, lining, rough, ...boxes) => {
    S[name] = { lining, rough, boxes };
  };

  // Descending Passage (3 wide, 3 high above a slanted floor).
  const dp = [];
  for (let z = DP_Z0; z <= DP_Z1; z++) {
    const f = dpFloor(L, z);
    dp.push(box(-1, 1, f + 1, f + 3, z, z));
    // Where the floor is a half slab, the slab's own block is open too.
    if (z < 4 && (z - DP_Z0) % 2 === 1) dp.push(box(-1, 1, f, f, z, z));
  }
  // Under the granite plugs the passage roof is open, so you can see them.
  dp.push(box(-1, 1, L + 6, L + 6, AP_Z0, AP_Z0));
  add("descending", SMOOTH, false, ...dp);

  const ap = [];
  for (let z = AP_Z0 + 1; z <= AP_Z1; z++) ap.push(box(-1, 1, apFloor(L, z) + 1, apFloor(L, z) + 3, z, z));
  ap.push(box(-1, 1, L + 7, L + 9, AP_Z0, AP_Z0));
  add("ascending", SMOOTH, false, ...ap);

  const rt = [];
  for (let z = -42; z <= -19; z++) {
    const f = rtFloor(L, z);
    rt.push(box(RT_X0, RT_X1, f + 1, f + 3, z, z));
  }
  rt.push(box(-2, -2, L + 12, L + 14, -20, -19)); // broken through into the Ascending Passage
  add("robbers", SS, true, ...rt);

  add("vestibule", SMOOTH, false, box(-2, 2, L + 13, L + 20, -17, -13));
  // The Well Shaft: a ladder from the vestibule floor down to the Descending Passage.
  add("well", SS, false, box(2, 2, dpFloor(L, -17), L + 12, -17, -17));
  add("queens_corridor", SMOOTH, false, box(-1, 1, L + 13, L + 14, -12, -4));
  add("queens_chamber", SMOOTH, false,
    box(-3, 3, L + 13, L + 15, -3, 3), box(-2, 2, L + 16, L + 16, -3, 3), box(-1, 1, L + 17, L + 17, -3, 3),
    box(4, 4, L + 13, L + 15, -1, 1), box(5, 5, L + 13, L + 14, 0, 0));

  // Grand Gallery: 5 wide at the bottom, corbelled in to 3 and then 1 at the top.
  const gg = [];
  for (let z = GG_Z0; z <= GG_Z1; z++) {
    const f = ggFloor(L, z);
    gg.push(box(-2, 2, f + 1, f + 3, z, z), box(-1, 1, f + 4, f + 6, z, z), box(0, 0, f + 7, f + 8, z, z));
  }
  gg.push(box(-2, 2, L + 22, L + 28, 2, 2)); // above the Great Step
  add("gallery", SMOOTH, false, ...gg);
  add("antechamber", GRANITE, false, box(-1, 1, L + 22, L + 24, 3, 3));
  add("kings_chamber", GRANITE, false, box(-5, 5, L + 22, L + 26, 4, 8));
  add("relieving", GRANITE, false, box(-4, 4, L + 28, L + 28, 5, 7), box(-4, 4, L + 30, L + 30, 5, 7),
    box(-3, 3, L + 32, L + 32, 5, 7), box(-1, 1, L + 33, L + 33, 5, 7));

  // Under the bedrock.
  add("subterranean", SS, true, box(-6, 5, L - 11, L - 8, 6, 17), box(0, 0, L - 11, L - 10, 18, 27));
  add("pit", SS, false, box(-1, 1, L - 22, L - 12, 12, 14));
  add("lower_corridor", SMOOTH, false, box(-1, 1, L - 22, L - 20, 15, 21));
  add("hall", CUT, false, box(-16, 16, L - 37, L - 18, 22, 54));
  add("vault", SMOOTH, false, box(-4, 4, L - 37, L - 33, 56, 59));
  return S;
}

// The two air shafts of the King's Chamber, out to the south and north faces.
function shafts(L) {
  const cells = [];
  for (let t = 0; t <= 6; t++) {
    cells.push([0, L + 23 + t, 9 + t], [0, L + 24 + t, 9 + t]);
    if (half(L, L + 23 + t) < 9 + t) break;
  }
  for (let t = 0; t <= 12; t++) {
    cells.push([4, L + 23 + t, 3 - t], [4, L + 24 + t, 3 - t]);
    if (half(L, L + 23 + t) < Math.abs(3 - t)) break;
  }
  return cells;
}

// =================================================================== builder
class Builder {
  constructor(dim, cx, cz, L, rng) {
    this.dim = dim;
    this.cx = cx;
    this.cz = cz;
    this.L = L;
    this.rng = rng;
  }

  set(x, y, z, id, states) {
    put(this.dim, this.cx + x, y, this.cz + z, id, states);
  }

  /** Fill a box (local x/z), one horizontal slice at a time. */
  box(b, id) {
    for (let y = b.y0; y <= b.y1; y++) this.slice(b.x0, b.x1, y, b.z0, b.z1, id);
  }

  slice(x0, x1, y, z0, z1, id) {
    if (x1 < x0 || z1 < z0) return;
    try {
      this.dim.fillBlocks(
        new BlockVolume({ x: this.cx + x0, y, z: this.cz + z0 }, { x: this.cx + x1, y, z: this.cz + z1 }),
        id
      );
    } catch {
      for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) this.set(x, y, z, id);
    }
  }

  /** Line a box: inside the pyramid only where the body is (never out in the open air). */
  line(b, grow, id) {
    const L = this.L;
    for (let y = b.y0 - grow; y <= b.y1 + grow; y++) {
      let x0 = b.x0 - grow;
      let x1 = b.x1 + grow;
      let z0 = b.z0 - grow;
      let z1 = b.z1 + grow;
      if (y > L) {
        const h = half(L, y) - 1; // keep the casing steps
        if (h < 0) continue;
        x0 = Math.max(x0, -h);
        x1 = Math.min(x1, h);
        z0 = Math.max(z0, -h);
        z1 = Math.min(z1, h);
      }
      this.slice(x0, x1, y, z0, z1, id);
    }
  }
}

function* body(B) {
  const { L, rng } = B;
  // A solid sandstone footing under the whole pyramid.
  B.slice(-H, H, L, -H, H, SS);
  const weather = (x, z, y) => {
    const n = Math.sin(x * 0.31 + y * 0.7) + Math.sin(z * 0.27 - y * 0.45) + Math.sin((x + z) * 0.13);
    return n > 2.1;
  };
  for (let k = 0; k <= H; k++) {
    const y = L + 1 + k;
    const hs = H - k;
    if (hs <= 1) {
      // The pyramidion: capped in gold.
      B.slice(-hs, hs, y, -hs, hs, "minecraft:gold_block");
      continue;
    }
    B.slice(-hs + 1, hs - 1, y, -hs + 1, hs - 1, SS);
    for (let i = -hs; i <= hs; i++) {
      const corner = i === -hs || i === hs;
      for (const [x, z, dir] of [
        [i, -hs, "south"],
        [i, hs, "north"],
        [-hs, i, "east"],
        [hs, i, "west"],
      ]) {
        if (corner) {
          B.set(x, y, z, SMOOTH);
          continue;
        }
        if (weather(x, z, y)) {
          // Worn patches: rougher stone, and here and there a step fallen away.
          const r = rng();
          if (r < 0.25) continue; // missing: the plain stone behind shows
          B.set(x, y, z, r < 0.7 ? "minecraft:sandstone_stairs" : STEP, stair(dir));
        } else {
          B.set(x, y, z, STEP, stair(dir));
        }
      }
    }
    yield;
  }
}

function* carve(B, layout) {
  // Line everything first...
  for (const s of Object.values(layout)) {
    for (const b of s.boxes) B.line(b, s.rough ? 2 : 1, s.lining);
    yield;
  }
  // ...then open everything up.
  for (const s of Object.values(layout)) {
    for (const b of s.boxes) B.box(b, AIR);
    yield;
  }
  for (const [x, y, z] of shafts(B.L)) B.set(x, y, z, AIR);
}

// ------------------------------------------------------------- passages
function* passages(B) {
  const { L, rng } = B;
  // Entrance: a clean threshold and the great chevron gable above it.
  for (let x = -1; x <= 1; x++) B.set(x, L + 7, DP_Z0, SMOOTH);
  for (let j = 0; j <= 3; j++) {
    const y = L + 11 + j;
    const z = -half(L, y);
    for (let x = -3 + j; x <= 3 - j; x++) {
      if (j === 0 || Math.abs(x) === 3 - j) B.set(x, y, z, j === 3 ? CHISELED : CUT);
    }
  }
  // Descending Passage floor: full blocks and half slabs make a smooth ramp.
  for (let z = DP_Z0 + 1; z <= DP_Z1; z++) {
    const f = dpFloor(L, z);
    for (let x = -1; x <= 1; x++) {
      if (z < 4 && (z - DP_Z0) % 2 === 1) B.set(x, f, z, SLAB, { "minecraft:vertical_half": "bottom" });
      else B.set(x, f, z, SMOOTH);
    }
  }
  yield;
  // Ascending Passage: a stair, its lowest three blocks sealed with granite plugs.
  for (let z = AP_Z0 + 1; z <= AP_Z1; z++) {
    for (let x = -1; x <= 1; x++) B.set(x, apFloor(L, z), z, STEP, stair("south"));
  }
  for (let z = AP_Z0; z <= AP_Z0 + 2; z++) {
    const f = z === AP_Z0 ? L + 6 : apFloor(L, z);
    B.box(box(-1, 1, f + 1, f + 3, z, z), GRANITE);
  }
  // Robbers' Tunnel: rough, uneven, littered.
  for (let z = -42; z <= -19; z++) {
    const f = rtFloor(L, z);
    for (let x = RT_X0; x <= RT_X1; x++) {
      if (z > -33 && z <= -22) B.set(x, f, z, "minecraft:sandstone_stairs", stair("south"));
      else if (rng() < 0.3) B.set(x, f, z, rng() < 0.5 ? "minecraft:gravel" : "minecraft:sand");
      else B.set(x, f, z, SS);
    }
    // Hacked-out walls: bites taken out here and there.
    if (rng() < 0.35) B.set(RT_X0 - 1, f + 1 + Math.floor(rng() * 2), z, AIR);
    if (rng() < 0.3) B.set(RT_X0 + Math.floor(rng() * 3), f + 4, z, AIR);
  }
  for (let x = RT_X0; x <= RT_X1; x++) B.set(x, L + 11, -19, SS);
  B.set(-2, L + 11, -20, SS);
  B.set(-2, L + 11, -19, SS);
  B.set(RT_X0, L + 12, -21, "minecraft:web");
  B.set(RT_X1, L + 1, -36, "minecraft:skeleton_skull", { facing_direction: 1 });
  B.set(RT_X0, L + 1, -35, "minecraft:bone_block", { pillar_axis: "z" });
  yield;
}

// --------------------------------------------------------------- chambers
function* chambers(B, loot) {
  const { L, rng } = B;
  // Vestibule: floor, the stair up to the gallery ledge, the ledge itself.
  B.box(box(-2, 2, L + 12, L + 12, -17, -13), SMOOTH);
  for (let i = 0; i < 4; i++) {
    const y = L + 13 + i;
    const z = -17 + i;
    if (i > 0) B.box(box(-2, -2, L + 13, y - 1, z, z), SMOOTH);
    B.set(-2, y, z, STEP, stair("south"));
  }
  B.box(box(-1, 2, L + 16, L + 16, -14, -13), SMOOTH);
  B.set(-2, L + 16, -13, SMOOTH);
  B.set(0, L + 20, -15, "minecraft:soul_lantern", { hanging: true });
  // The Well Shaft: open through the vestibule floor, a ladder on its east wall.
  B.set(2, L + 12, -17, AIR);
  for (let y = dpFloor(L, -17) + 1; y <= L + 13; y++) B.set(2, y, -17, "minecraft:ladder", { facing_direction: LADDER.west });
  yield;

  // Queen's Chamber: a gabled limestone room with a niche, pots and candles.
  B.box(box(-3, 3, L + 12, L + 12, -3, 3), SMOOTH);
  for (const [x, z] of [[-3, -3], [3, -3], [-3, 3]]) B.set(x, L + 13, z, "minecraft:decorated_pot");
  B.set(4, L + 13, 0, "minecraft:decorated_pot");
  B.set(-2, L + 13, 3, "minecraft:candle", { candles: 2, lit: true });
  B.set(2, L + 13, 3, "minecraft:candle", { candles: 1, lit: true });
  B.set(3, L + 13, 3, "minecraft:chest", { "minecraft:cardinal_direction": "north" });
  loot.push({ x: 3, y: L + 13, z: 3, table: "chamber" });
  yield;

  // Grand Gallery floor: blocks with half steps, rising one block in three.
  for (let z = GG_Z0; z <= GG_Z1; z++) {
    const f = ggFloor(L, z);
    for (let x = -2; x <= 2; x++) {
      B.set(x, f, z, SMOOTH);
      if ((z - GG_Z0) % 3 === 2) B.set(x, f + 1, z, SLAB, { "minecraft:vertical_half": "bottom" });
    }
  }
  // The Great Step, then the antechamber with its portcullis stone.
  B.box(box(-2, 2, L + 21, L + 21, 2, 3), SMOOTH);
  B.box(box(-1, 1, L + 24, L + 24, 3, 3), GRANITE);
  // King's Chamber: granite floor, the empty sarcophagus, a chest and a lamp.
  B.box(box(-5, 5, L + 21, L + 21, 4, 8), GRANITE);
  B.box(box(-5, -3, L + 22, L + 22, 5, 8), GRANITE);
  B.box(box(-4, -4, L + 22, L + 22, 6, 7), AIR);
  B.set(4, L + 22, 8, "minecraft:chest", { "minecraft:cardinal_direction": "north" });
  loot.push({ x: 4, y: L + 22, z: 8, table: "chamber" });
  B.set(3, L + 22, 8, "minecraft:candle", { candles: 3, lit: true });
  B.set(0, L + 26, 6, "minecraft:lantern", { hanging: true });
  // A forgotten offering in the topmost relieving chamber, for those who dig.
  B.set(0, L + 32, 6, "minecraft:chest", { "minecraft:cardinal_direction": "north" });
  loot.push({ x: 0, y: L + 32, z: 6, table: "secret" });
  yield;

  // Subterranean Chamber: never finished. A rough floor with lumps of rock left in it.
  for (let x = -6; x <= 5; x++) {
    for (let z = 6; z <= 17; z++) {
      if (x >= -1 && x <= 1 && z >= 12 && z <= 14) continue; // the pit
      const r = rng();
      B.set(x, L - 12, z, r < 0.2 ? "minecraft:gravel" : r < 0.35 ? "minecraft:sand" : SS);
      if (x < -2 && z > 8 && rng() < 0.35) {
        B.set(x, L - 11, z, SS);
        if (rng() < 0.4) B.set(x, L - 10, z, SS);
      }
    }
  }
  B.set(4, L - 11, 16, "minecraft:web");
  B.set(-5, L - 11, 7, "minecraft:web");
  B.set(3, L - 11, 7, "minecraft:bone_block", { pillar_axis: "x" });
  // The pit: a ladder down its north wall to the corridor into the hall.
  B.box(box(-1, 1, L - 23, L - 23, 12, 21), SMOOTH);
  for (let y = L - 22; y <= L - 12; y++) B.set(0, y, 12, "minecraft:ladder", { facing_direction: LADDER.south });
  B.set(0, L - 20, 18, "minecraft:soul_lantern", { hanging: true });
  yield;
}

// ------------------------------------------------------------------- hall
const PILLAR_X = [-13, -8, 8, 13];
const PILLAR_Z = [28, 34, 40, 46];

function* hall(B) {
  const { L, rng } = B;
  const F = L - 38; // floor level
  const top = L - 18; // highest open layer
  // Floor: smooth sandstone, with a processional way of cut sandstone.
  B.box(box(-16, 16, F, F, 22, 54), SMOOTH);
  B.box(box(-2, 2, F, F, 40, 54), CUT);
  // Ceiling: night-sky blue with glowing stars, as in the royal tombs.
  B.box(box(-16, 16, top + 1, top + 1, 22, 54), "minecraft:blue_terracotta");
  for (let x = -16; x <= 16; x++) {
    for (let z = 22; z <= 54; z++) if (rng() < 0.045) B.set(x, top + 1, z, "minecraft:glowstone");
  }
  yield;
  // Walls: friezes of carved and painted bands.
  const band = (y, pick) => {
    for (let x = -16; x <= 16; x++) {
      B.set(x, y, 21, pick(x));
      B.set(x, y, 55, pick(x));
    }
    for (let z = 22; z <= 54; z++) {
      B.set(-17, y, z, pick(z));
      B.set(17, y, z, pick(z));
    }
  };
  const glyphs = ["minecraft:chiseled_sandstone", CUT, "minecraft:orange_terracotta", CUT, "minecraft:light_blue_terracotta", CUT];
  band(F + 3, () => CHISELED);
  band(F + 8, (i) => glyphs[((i % 6) + 6) % 6]);
  band(F + 9, (i) => glyphs[((i + 3) % 6 + 6) % 6]);
  band(top - 2, () => CHISELED);
  yield;

  // The entrance terrace and the grand stair down to the floor.
  B.box(box(-4, 4, F + 1, L - 23, 22, 25), CUT);
  B.box(box(-4, 4, L - 23, L - 23, 22, 25), SMOOTH);
  for (let z = 26; z <= 39; z++) {
    const y = L - 23 - (z - 25);
    if (y - 1 >= F + 1) B.box(box(-4, 4, F + 1, y - 1, z, z), CUT);
    for (let x = -3; x <= 3; x++) B.set(x, y, z, STEP, stair("north"));
    B.set(-4, y, z, CUT);
    B.set(4, y, z, CUT);
    B.set(-4, y + 1, z, CHISELED);
    B.set(4, y + 1, z, CHISELED);
  }
  for (const x of [-4, 4]) for (let z = 22; z <= 25; z++) B.set(x, L - 22, z, CHISELED);
  yield;

  // Pillars: chiseled bases, shafts banded with carved glyphs and paint, lotus capitals.
  for (const px of PILLAR_X) {
    for (const pz of PILLAR_Z) {
      B.box(box(px - 1, px + 1, F + 1, F + 2, pz - 1, pz + 1), CHISELED);
      for (let y = F + 3; y <= top - 4; y++) {
        const k = y - F;
        const ring = k % 5 === 0 ? "minecraft:light_blue_terracotta" : k % 5 === 1 ? "minecraft:orange_terracotta" : null;
        for (let x = px - 1; x <= px + 1; x++) {
          for (let z = pz - 1; z <= pz + 1; z++) {
            const edge = x !== px && z !== pz;
            B.set(x, y, z, ring ?? (edge ? SMOOTH : k % 2 ? CHISELED : CUT));
          }
        }
      }
      B.box(box(px - 1, px + 1, top - 3, top - 3, pz - 1, pz + 1), "minecraft:cyan_terracotta");
      B.box(box(px - 1, px + 1, top - 2, top - 2, pz - 1, pz + 1), "minecraft:yellow_terracotta");
      B.box(box(px - 2, px + 2, top - 1, top, pz - 2, pz + 2), SMOOTH);
      // A lantern at each pillar's foot.
      B.set(px, F + 1, pz - 2, "minecraft:lantern", { hanging: false });
      yield;
    }
    // Architraves along each row, hung with lanterns between the pillars.
    B.box(box(px - 1, px + 1, top, top, PILLAR_Z[0], PILLAR_Z[PILLAR_Z.length - 1]), SMOOTH);
    for (const z of [31, 37, 43]) {
      B.set(px, top - 1, z, "minecraft:iron_chain", { pillar_axis: "y" });
      B.set(px, top - 2, z, "minecraft:lantern", { hanging: true });
    }
  }
  yield;

  // Fire pits in the floor (a mummy is all dry linen...), braziers by the dais.
  for (const [x, z] of [[-4, 43], [4, 43], [-10, 50], [10, 50]]) {
    B.set(x, F, z, "minecraft:campfire", { extinguished: false, "minecraft:cardinal_direction": "north" });
  }
  // The dais, the Pharaoh's sarcophagus and the four jar stands.
  B.box(box(-6, 6, F + 1, F + 1, 48, 54), SMOOTH);
  for (let x = -6; x <= 6; x++) B.set(x, F + 1, 47, STEP, stair("south"));
  for (const [x, z] of [[-6, 53], [6, 53]]) {
    B.box(box(x, x, F + 2, F + 3, z, z), CHISELED);
    B.set(x, F + 4, z, "minecraft:soul_campfire", { extinguished: false, "minecraft:cardinal_direction": "north" });
  }
  sarcophagus(B, F);
  for (const [x, z] of [[-4, 49], [4, 49], [-4, 52], [4, 52]]) B.set(x, F + 2, z, CHISELED);
  // The false door in the south wall: the vault lies behind it.
  B.box(box(-2, 2, F + 1, F + 5, 55, 55), CHISELED);
  B.box(box(-1, 1, F + 1, F + 4, 55, 55), "minecraft:cut_red_sandstone");
  B.set(0, F + 5, 55, "minecraft:chiseled_red_sandstone");
  yield;
}

/** The Pharaoh's sarcophagus, lid striped in gold and lapis. Exported: the fight re-seals it. */
export function sarcophagusBlocks(F) {
  const out = [];
  for (let z = 48; z <= 52; z++) {
    for (let x = -1; x <= 1; x++) out.push([x, F + 2, z, x === 0 ? SMOOTH : CUT]);
  }
  return out;
}

export function sarcophagusLid(F) {
  const out = [];
  for (let z = 48; z <= 52; z++) {
    out.push([0, F + 3, z, z % 2 === 0 ? "minecraft:gold_block" : "minecraft:lapis_block"]);
    for (const x of [-1, 1]) out.push([x, F + 3, z, SLAB]);
  }
  return out;
}

function sarcophagus(B, F) {
  for (const [x, y, z, id] of sarcophagusBlocks(F)) B.set(x, y, z, id);
  for (const [x, y, z, id] of sarcophagusLid(F)) {
    B.set(x, y, z, id, id === SLAB ? { "minecraft:vertical_half": "bottom" } : undefined);
  }
}

function* vault(B, loot) {
  const { L } = B;
  const F = L - 38;
  B.box(box(-4, 4, F, F, 56, 59), SMOOTH);
  B.box(box(-1, 1, F, F, 57, 58), "minecraft:gold_block");
  for (const [x, z] of [[-3, 59], [0, 59], [3, 59]]) {
    B.set(x, F + 1, z, "minecraft:chest", { "minecraft:cardinal_direction": "north" });
    loot.push({ x, y: F + 1, z, table: "vault" });
  }
  for (const [x, z] of [[-4, 56], [4, 56], [-4, 59], [4, 59]]) B.set(x, F + 1, z, "minecraft:decorated_pot");
  B.set(-2, F + 1, 59, "minecraft:raw_gold_block");
  B.set(2, F + 1, 59, "minecraft:raw_gold_block");
  B.set(0, F + 4, 58, "minecraft:lantern", { hanging: true });
  yield;
}

// ------------------------------------------------------------- outside
function* drifts(B) {
  const { L } = B;
  // Sand blown against the foot of the faces, in long low dunes.
  const drift = (x, z) => {
    const t = Math.atan2(z, x);
    const n = Math.sin(t * 7 + 1.3) + 0.6 * Math.sin(t * 13 + 0.4) + 0.4 * Math.sin(t * 23 + 2.2);
    return Math.max(0, Math.round(1 + n * 1.2));
  };
  for (let x = -PLAZA; x <= PLAZA; x++) {
    for (let z = -PLAZA; z <= PLAZA; z++) {
      const c = cheb(x, z);
      if (c < H - 4) continue;
      if (z < 0 && Math.abs(x) <= 7 && Math.abs(z) >= Math.abs(x)) continue; // keep the north entrances clear
      const d = drift(x, z);
      if (d === 0) continue;
      if (c > H) {
        const top = L + d - Math.ceil((c - H) / 2);
        for (let y = L + 1; y <= top; y++) B.set(x, y, z, y === top ? "minecraft:sand" : SS);
      } else {
        const face = L + 1 + (H - c);
        const top = L + d + Math.floor((H - c) / 2);
        for (let y = face; y <= top; y++) B.set(x, y, z, y === top ? "minecraft:sand" : SS);
      }
    }
    if ((x & 7) === 0) yield;
  }
}

// ------------------------------------------------------------------- loot
const LOOT = {
  chamber: [
    ["minecraft:gold_ingot", 2, 6, 10],
    ["minecraft:gold_nugget", 4, 12, 8],
    ["minecraft:lapis_lazuli", 3, 9, 8],
    ["minecraft:emerald", 1, 3, 6],
    ["minecraft:bone", 2, 6, 6],
    ["minecraft:bread", 1, 3, 4],
    ["minecraft:golden_apple", 1, 1, 3],
    ["minecraft:name_tag", 1, 1, 2],
    ["minecraft:dune_armor_trim_smithing_template", 1, 1, 2],
  ],
  secret: [
    ["minecraft:gold_ingot", 4, 9, 10],
    ["minecraft:diamond", 1, 3, 5],
    ["minecraft:golden_apple", 1, 2, 5],
    ["minecraft:dune_armor_trim_smithing_template", 1, 1, 4],
  ],
  vault: [
    ["minecraft:gold_ingot", 4, 12, 12],
    ["minecraft:gold_block", 1, 2, 4],
    ["minecraft:emerald", 3, 8, 10],
    ["minecraft:diamond", 1, 3, 6],
    ["minecraft:lapis_lazuli", 6, 16, 8],
    ["minecraft:golden_apple", 1, 3, 6],
    ["minecraft:enchanted_golden_apple", 1, 1, 1],
    ["minecraft:golden_horse_armor", 1, 1, 3],
    ["minecraft:iron_ingot", 3, 8, 6],
    ["minecraft:dune_armor_trim_smithing_template", 1, 1, 4],
    ["minecraft:name_tag", 1, 1, 3],
  ],
};

function fillChests(B, loot) {
  for (const c of loot) {
    const table = LOOT[c.table];
    const total = table.reduce((s, e) => s + e[3], 0);
    try {
      const block = B.dim.getBlock({ x: B.cx + c.x, y: c.y, z: B.cz + c.z });
      const inv = block?.getComponent("minecraft:inventory")?.container;
      if (!inv) continue;
      const rolls = c.table === "vault" ? 7 : 4;
      for (let i = 0; i < rolls; i++) {
        let pick = B.rng() * total;
        let entry = table[0];
        for (const e of table) {
          pick -= e[3];
          if (pick <= 0) {
            entry = e;
            break;
          }
        }
        const [id, lo, hi] = entry;
        const slot = Math.floor(B.rng() * inv.size);
        try {
          inv.setItem(slot, new ItemStack(id, lo + Math.floor(B.rng() * (hi - lo + 1))));
        } catch {
          // An item this version does not know.
        }
      }
    } catch {
      // Chest not there.
    }
  }
}

// =================================================================== site
export function pyramidPlan(level, survey) {
  const field = distanceField(survey, (dx, dz) => cheb(dx, dz) <= PLAZA);
  return (dx, dz) => {
    if (cheb(dx, dz) <= PLAZA) return { d: level, kind: "flat" };
    const i = survey.index(dx, dz);
    return { d: sloped(level, survey.s[i], field[i]), kind: "slope" };
  };
}

/** Can the pyramid go here? Wide, dry, sandy, untouched and gentle enough to level. */
export function pyramidLevel(survey, forced) {
  const level = survey.evaluate((dx, dz) => cheb(dx, dz) <= PLAZA, forced, 3.5, 14);
  if (level === undefined || forced) return level;
  const r = survey.r;
  for (let dz = -r + 2; dz <= r - 2; dz++) {
    for (let dx = -r + 2; dx <= r - 2; dx++) {
      const i = survey.index(dx, dz);
      if (survey.wet[i] || survey.built[i]) return undefined;
    }
  }
  return level >= 62 && level <= 110 ? level : undefined;
}

export async function buildPyramid(dim, cx, cz, survey, options) {
  const level = options.level ?? pyramidLevel(survey, options.forced);
  if (level === undefined) return "reject";
  saveSite("pyramid", cx, cz, level, "building");
  const rng = rngFor(cx, cz, 11);
  const B = new Builder(dim, cx, cz, level, rng);
  await runJob(shapeGround(dim, cx, cz, survey, pyramidPlan(level, survey), level, rng));
  rescuePlayers(dim, cx, cz, survey.r);
  const loot = [];
  await runJob(body(B));
  await runJob(carve(B, pyramidLayout(level)));
  await runJob(passages(B));
  await runJob(chambers(B, loot));
  await runJob(hall(B));
  await runJob(vault(B, loot));
  await runJob(drifts(B));
  fillChests(B, loot);
  rescuePlayers(dim, cx, cz, survey.r);
  saveSite("pyramid", cx, cz, level, "built");
  return "built";
}

