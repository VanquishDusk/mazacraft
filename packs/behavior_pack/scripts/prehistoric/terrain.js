// Prehistoric terrain: the Early Devonian, about 410 million years ago.
//
// The dimension is created empty (void generator), so this module builds the
// land around players as they explore it, the way it looked when Prototaxites
// was the tallest thing alive on land:
//
//   * low coastal plains with braided rivers, lagoons and shallow pools,
//     rolling hills, and worn red uplands and bare rocky peaks inland;
//   * no trees, no grass and no flowers yet: the ground is bare soil, mud and
//     moss, carpeted with the first land plants (Cooksonia, Rhynia and the
//     club-moss Asteroxylon);
//   * groves of Prototaxites, the giant fungus, standing up to 16 blocks tall;
//   * the hills are Old Red Sandstone: red sandstone and red-brown clay
//     strata, which show on every cliff;
//   * hot springs ringed with white sinter and orange and yellow microbial
//     mats, like the ones that preserved the Rhynie chert fossils.
//
// Everything is a pure function of the block position, so chunks always come
// out the same and line up with their neighbours. A bedrock block at the very
// bottom of each chunk records that it has been generated.

import { BlockPermutation, BlockVolume, system, world } from "@minecraft/server";
import { PREHISTORIC_ID, getPrehistoric } from "./dimension.js";

// ----------------------------------------------------------------- noise
export function hash(x, z, salt) {
  let h = Math.imul(x | 0, 374761393) ^ Math.imul(z | 0, 668265263) ^ Math.imul(salt | 0, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

function hash3(x, y, z, salt) {
  return hash(x, Math.imul(y | 0, 1442695041) ^ z, salt);
}

function smooth(t) {
  return t * t * (3 - 2 * t);
}

function smoothstep(a, b, v) {
  const t = Math.min(1, Math.max(0, (v - a) / (b - a)));
  return smooth(t);
}

function noise(x, z, salt) {
  const x0 = Math.floor(x);
  const z0 = Math.floor(z);
  const fx = smooth(x - x0);
  const fz = smooth(z - z0);
  const a = hash(x0, z0, salt);
  const b = hash(x0 + 1, z0, salt);
  const c = hash(x0, z0 + 1, salt);
  const d = hash(x0 + 1, z0 + 1, salt);
  return a + (b - a) * fx + (c - a) * fz + (a - b - c + d) * fx * fz;
}

export function fbm(x, z, scale, salt, octaves) {
  let sum = 0;
  let amp = 1;
  let norm = 0;
  let f = 1 / scale;
  for (let i = 0; i < octaves; i++) {
    sum += noise(x * f, z * f, salt + i * 31) * amp;
    norm += amp;
    amp *= 0.5;
    f *= 2;
  }
  return Math.min(1, Math.max(0, 0.5 + (sum / norm - 0.5) * 1.7));
}

function mod(n, m) {
  return ((n % m) + m) % m;
}

// ------------------------------------------------------------- the land
export const SEA_LEVEL = 62;

// Height before hot springs are cut in.
function rawY(x, z) {
  const continent = fbm(x, z, 800, 201, 3);
  let h = 60 + (continent - 0.32) * 48;

  const hills = fbm(x, z, 150, 202, 3) - 0.5;
  h += hills * 20 * smoothstep(0.32, 0.55, continent);

  const upland = smoothstep(0.6, 0.8, fbm(x, z, 560, 203, 2));
  if (upland > 0) {
    const ridge = 1 - Math.abs(2 * fbm(x, z, 90, 204, 3) - 1);
    h += upland * smoothstep(0.42, 0.55, continent) * (22 + 70 * ridge * ridge);
  }

  h += (noise(x / 12, z / 12, 205) - 0.5) * 2.5;

  // Braided rivers: a main channel, and where the land is low a tangle of
  // smaller channels splitting off and joining it again.
  const main = Math.abs(fbm(x, z, 420, 206, 2) - 0.5);
  const lowland = h < SEA_LEVEL + 14;
  let cut = main < 0.035 ? 1 - main / 0.035 : 0;
  if (lowland && main < 0.11) {
    const braid = Math.abs(fbm(x, z, 70, 207, 2) - 0.5);
    if (braid < 0.03) cut = Math.max(cut, (1 - braid / 0.03) * smoothstep(0.11, 0.06, main));
  }
  if (cut > 0 && h > SEA_LEVEL - 3) {
    const bed = SEA_LEVEL - 1 - cut * 2.5;
    h = bed + (h - bed) * (1 - smoothstep(0, 0.5, cut));
  }

  // Shallow pools and lagoons on the flats.
  if (h < SEA_LEVEL + 5 && h > SEA_LEVEL - 2) {
    const pool = fbm(x, z, 36, 208, 2);
    if (pool > 0.72) h = Math.min(h, SEA_LEVEL - 1 - (pool - 0.72) * 10);
  }
  return Math.round(Math.min(220, Math.max(-20, h)));
}

// Hot springs: at most one per SPRING_CELL square, on low flat land.
const SPRING_CELL = 128;

function springFor(gx, gz) {
  if (hash(gx, gz, 240) >= 0.6) return undefined;
  const cx = gx * SPRING_CELL + 24 + Math.floor(hash(gx, gz, 241) * (SPRING_CELL - 48));
  const cz = gz * SPRING_CELL + 24 + Math.floor(hash(gx, gz, 242) * (SPRING_CELL - 48));
  const hs = rawY(cx, cz);
  if (hs < SEA_LEVEL + 1 || hs > SEA_LEVEL + 16) return undefined;
  // Fairly flat round about.
  for (const [dx, dz] of [[6, 0], [-6, 0], [0, 6], [0, -6]]) if (Math.abs(rawY(cx + dx, cz + dz) - hs) > 3) return undefined;
  return { cx, cz, hs, r: 3 + Math.floor(hash(gx, gz, 243) * 3) };
}

const springCache = new Map();
function springNear(x, z) {
  const gx = Math.floor(x / SPRING_CELL);
  const gz = Math.floor(z / SPRING_CELL);
  const k = `${gx},${gz}`;
  let s = springCache.get(k);
  if (s === undefined) {
    s = springFor(gx, gz) ?? null;
    if (springCache.size > 4000) springCache.clear();
    springCache.set(k, s);
  }
  if (!s) return undefined;
  const d = Math.hypot(x - s.cx, z - s.cz);
  return d <= s.r + 4 ? { ...s, d } : undefined;
}

// Every hot spring with its centre in the given area (for the steam).
export function springsIn(x0, z0, x1, z1) {
  const out = [];
  for (let gx = Math.floor(x0 / SPRING_CELL); gx <= Math.floor(x1 / SPRING_CELL); gx++) {
    for (let gz = Math.floor(z0 / SPRING_CELL); gz <= Math.floor(z1 / SPRING_CELL); gz++) {
      const s = springFor(gx, gz);
      if (s && s.cx >= x0 && s.cx <= x1 && s.cz >= z0 && s.cz <= z1) out.push(s);
    }
  }
  return out;
}

// Terrain height (top solid block) at a column.
export function terrainY(x, z) {
  const h = rawY(x, z);
  const s = springNear(x, z);
  if (!s) return h;
  if (s.d <= s.r) return s.hs - 2 - (s.d < s.r * 0.5 ? 1 : 0); // the pool floor
  return Math.round(s.hs + (h - s.hs) * smoothstep(s.r, s.r + 4, s.d)); // a level rim
}

// Where something can stand: the land, or the water surface.
export function landY(x, z) {
  const s = springNear(x, z);
  if (s && s.d <= s.r) return s.hs;
  return Math.max(terrainY(x, z), SEA_LEVEL);
}

// Where a portal should open near (x, z): the closest dry, fairly level
// ground, so you arrive on land rather than out on a lagoon. The Prototaxites
// plains are preferred if there are any within 640 blocks; otherwise any dry
// land, searched in widening rings out to 1000 blocks. (x, z) itself if
// nothing is found.
export function findLanding(x, z) {
  const good = (px, pz, plainsOnly) => {
    const h = terrainY(px, pz);
    if (h < SEA_LEVEL + 1 || h > 110 || springNear(px, pz)) return false;
    for (const [dx, dz] of [[3, 0], [-3, 0], [0, 3], [0, -3]]) {
      const n = terrainY(px + dx, pz + dz);
      if (n < SEA_LEVEL + 1 || Math.abs(n - h) > 2) return false;
    }
    return !plainsOnly || biomeAt(px, pz, h) === BIOMES.PLAINS;
  };
  for (const [plainsOnly, max] of [[true, 640], [false, 1000]]) {
    if (good(x, z, plainsOnly)) return { x, z };
    for (let r = 8; r <= max; r += r < 200 ? 8 : 16) {
      const steps = Math.ceil((2 * Math.PI * r) / 8);
      for (let i = 0; i < steps; i++) {
        const a = (i / steps) * Math.PI * 2;
        const px = Math.round(x + Math.cos(a) * r);
        const pz = Math.round(z + Math.sin(a) * r);
        if (good(px, pz, plainsOnly)) return { x: px, z: pz };
      }
    }
  }
  return { x, z };
}

export const BIOMES = {
  SEA: "devonian_sea",
  SHORE: "shore",
  MARSH: "rhynie_marsh",
  PLAINS: "prototaxites_plains",
  UPLANDS: "red_uplands",
  PEAKS: "barren_peaks",
};

export function biomeAt(x, z, h = terrainY(x, z)) {
  if (h < SEA_LEVEL - 1) {
    const s = springNear(x, z);
    return s && s.d <= s.r ? BIOMES.MARSH : BIOMES.SEA;
  }
  if (h > 135) return BIOMES.PEAKS;
  if (h > 96) return BIOMES.UPLANDS;
  const wet = fbm(x, z, 260, 210, 2);
  if (h <= SEA_LEVEL + 1 && wet < 0.55) return BIOMES.SHORE;
  if (h <= SEA_LEVEL + 5 && wet > 0.45) return BIOMES.MARSH;
  if (wet > 0.7 && h <= SEA_LEVEL + 9) return BIOMES.MARSH;
  return BIOMES.PLAINS;
}

// Old Red Sandstone: red and red-brown beds two to four blocks thick, gently
// warped so the layers wave across a hillside.
const STRATA = [
  "minecraft:red_sandstone",
  "minecraft:red_terracotta",
  "minecraft:brown_terracotta",
  "minecraft:red_sandstone",
  "minecraft:hardened_clay",
  "minecraft:red_terracotta",
  "minecraft:orange_terracotta",
  "minecraft:brown_terracotta",
];
function strata(x, y, z) {
  const warp = (noise(x / 80, z / 80, 220) - 0.5) * 12 + (noise(x / 25, z / 25, 221) - 0.5) * 3;
  return STRATA[mod(Math.floor((y + warp) / 3), STRATA.length)];
}

// ----------------------------------------------------- block permutations
const permCache = new Map();
function perm(name, states) {
  const key = states ? name + JSON.stringify(states) : name;
  let p = permCache.get(key);
  if (!p) {
    p = BlockPermutation.resolve(name, states);
    permCache.set(key, p);
  }
  return p;
}

function fill(dim, x, y0, y1, z, name) {
  if (y1 < y0) return;
  if (y0 === y1) dim.setBlockType({ x, y: y0, z }, name);
  else dim.fillBlocks(new BlockVolume({ x, y: y0, z }, { x, y: y1, z }), name);
}

function fillBox(dim, x0, y0, z0, x1, y1, z1, name) {
  const perLayer = (x1 - x0 + 1) * (z1 - z0 + 1);
  const step = Math.max(1, Math.floor(16384 / perLayer));
  for (let y = y0; y <= y1; y += step) {
    dim.fillBlocks(new BlockVolume({ x: x0, y, z: z0 }, { x: x1, y: Math.min(y1, y + step - 1), z: z1 }), name);
  }
}

const STRATA_DEPTH = 14;

function buildBase(dim, x0, z0, lowestStrata) {
  const min = dim.heightRange.min;
  fillBox(dim, x0, min + 1, z0, x0 + 15, min + 1, z0 + 15, "minecraft:bedrock");
  const top = lowestStrata - 1;
  if (top >= min + 2) fillBox(dim, x0, min + 2, z0, x0 + 15, Math.min(0, top), z0 + 15, "minecraft:deepslate");
  if (top >= 1) fillBox(dim, x0, Math.max(1, min + 2), z0, x0 + 15, top, z0 + 15, "minecraft:stone");
  return top;
}

function strataBottomFor(dim, h) {
  return Math.max(dim.heightRange.min + 2, h - STRATA_DEPTH);
}

// What the very top block is, by biome and slope. `steep` is how many blocks
// the land drops to its lowest neighbour.
export function surfaceAt(x, z, h, biome, steep) {
  const r = hash(x, z, 260);
  const patch = fbm(x, z, 18, 261, 2);
  switch (biome) {
    case BIOMES.SEA:
      return patch > 0.62 ? "minecraft:clay" : patch < 0.38 ? "minecraft:gravel" : "minecraft:sand";
    case BIOMES.SHORE:
      return patch > 0.6 ? "minecraft:gravel" : patch < 0.3 ? "minecraft:red_sand" : "minecraft:sand";
    case BIOMES.MARSH:
      if (h < SEA_LEVEL) return patch > 0.55 ? "minecraft:clay" : "minecraft:mud";
      return patch > 0.42 ? "minecraft:moss_block" : "minecraft:mud";
    case BIOMES.PEAKS:
      if (steep >= 3) return r < 0.5 ? "minecraft:stone" : "minecraft:andesite";
      return patch > 0.6 ? "minecraft:gravel" : r < 0.15 ? "minecraft:tuff" : "minecraft:stone";
    case BIOMES.UPLANDS:
      if (steep >= 3) return strata(x, h, z);
      return patch > 0.66 ? "minecraft:gravel" : patch < 0.24 ? "minecraft:red_sand" : "minecraft:coarse_dirt";
    default:
      if (steep >= 4) return strata(x, h, z);
      if (patch > 0.8) return "minecraft:moss_block";
      return r < 0.5 ? "minecraft:coarse_dirt" : r < 0.88 ? "minecraft:dirt" : "minecraft:dirt_with_roots";
  }
}

function buildColumn(dim, x, z, h, biome, steep, baseTop) {
  const strataBottom = strataBottomFor(dim, h);
  fill(dim, x, Math.max(baseTop + 1, 1), strataBottom - 1, z, "minecraft:stone");
  fill(dim, x, baseTop + 1, Math.min(0, strataBottom - 1), z, "minecraft:deepslate");

  // Old Red Sandstone, one fill per run of the same bed.
  let runStart = strataBottom;
  let run = strata(x, strataBottom, z);
  for (let y = strataBottom + 1; y <= h; y++) {
    const c = y === h ? undefined : strata(x, y, z);
    if (c !== run) {
      fill(dim, x, runStart, y - 1, z, run);
      runStart = y;
      run = c;
    }
  }

  const spring = springNear(x, z);
  if (spring && spring.d <= spring.r) {
    // The pool: white sinter floor, hot water up to the rim.
    fill(dim, x, h - 1, h, z, hash(x, z, 270) < 0.5 ? "minecraft:calcite" : "minecraft:white_terracotta");
    fill(dim, x, h + 1, spring.hs, z, "minecraft:water");
    return;
  }
  if (spring && spring.d <= spring.r + 1.5) {
    // Sinter rim.
    fill(dim, x, h - 2, h, z, "minecraft:calcite");
    return;
  }
  if (spring && spring.d <= spring.r + 4) {
    // Bands of microbial mats, hottest (orange) nearest the water.
    const t = spring.d - spring.r - 1.5 + (hash(x, z, 271) - 0.5) * 1.2;
    const mat = t < 1 ? "minecraft:orange_terracotta" : t < 2 ? "minecraft:yellow_terracotta" : "minecraft:lime_terracotta";
    fill(dim, x, h - 1, h, z, mat);
    return;
  }

  const top = surfaceAt(x, z, h, biome, steep);
  const sub =
    top === "minecraft:sand" || top === "minecraft:red_sand"
      ? top === "minecraft:sand" ? "minecraft:sandstone" : "minecraft:red_sandstone"
      : top === "minecraft:mud" || top === "minecraft:clay" || top === "minecraft:moss_block"
        ? "minecraft:mud"
        : top.includes("dirt")
          ? "minecraft:dirt"
          : undefined;
  if (sub) fill(dim, x, h - 2, h - 1, z, sub);
  dim.setBlockType({ x, y: h, z }, top);
  if (h < SEA_LEVEL) fill(dim, x, h + 1, SEA_LEVEL, z, "minecraft:water");
}

// ------------------------------------------------------------ decoration
const PROTO = "mazacraft:prototaxites";
const TRUNK = "mazacraft:prototaxites_trunk";
const TIP = "mazacraft:prototaxites_tip";
const SIDE = "mazacraft:prototaxites_side";

// Prototaxites: a smooth, round trunk, broad and a little flared at the
// foot, tapering gently all the way up to a rounded tip. Built from a core
// of full blocks with side slices round it where it is wider than a block,
// and narrower trunk pieces where it is thinner. Sizes, in block pixels:
//   [height range, base width, top width]
export const PROTO_KINDS = {
  nub: [1, 3, 14, 10],
  small: [4, 7, 16, 11],
  large: [8, 13, 26, 13],
  giant: [14, 22, 34, 14],
};

/** How wide the trunk is (pixels) at each level, from the ground up. */
export function protoProfile(kind, h) {
  const [, , base, top] = PROTO_KINDS[kind];
  const out = [];
  for (let y = 0; y < h; y++) {
    const t = h > 1 ? y / (h - 1) : 0;
    let w = top + (base - top) * Math.pow(1 - t, 1.25);
    if (y === 0) w += h > 3 ? 8 : 2; // the flared foot
    else if (y === 1 && h > 6) w += 3;
    out.push(w);
  }
  return out;
}

/** A width (pixels) as one of the shapes: a full-block core with side slices, or a trunk piece. */
export function protoLevel(w) {
  if (w >= 36) return { side: 12 };
  if (w >= 28) return { side: 8 };
  if (w >= 20) return { side: 4 };
  if (w >= 15) return { core: true };
  if (w >= 13) return { trunk: 14 };
  if (w >= 11) return { trunk: 12 };
  if (w >= 9) return { trunk: 10 };
  return { trunk: 8 };
}

const SIDES = [[0, -1, "south"], [0, 1, "north"], [1, 0, "west"], [-1, 0, "east"]];
// Corner pieces on the diagonals round off the wider feet (V20).
const CORNERS = [[1, -1, "south_west"], [-1, -1, "south_east"], [1, 1, "north_west"], [-1, 1, "north_east"]];

function prototaxites(dim, x, z, s, kind, salt, ground) {
  const [lo, hi] = PROTO_KINDS[kind];
  const h = lo + Math.floor(hash(x, z, salt) * (hi - lo + 1));
  const prof = protoProfile(kind, h);
  let topWidth = 16;
  for (let i = 0; i < h; i++) {
    const y = s + 1 + i;
    const lvl = protoLevel(prof[i]);
    if (lvl.trunk) {
      dim.setBlockPermutation({ x, y, z }, perm(TRUNK, { "mazacraft:width": lvl.trunk }));
      topWidth = lvl.trunk;
      continue;
    }
    dim.setBlockType({ x, y, z }, PROTO);
    topWidth = 16;
    if (!lvl.side) continue;
    const pieces = lvl.side >= 8 ? [...SIDES, ...CORNERS] : SIDES;
    for (const [dx, dz, toward] of pieces) {
      const piece = perm(SIDE, { "mazacraft:depth": lvl.side, "mazacraft:toward": toward });
      dim.setBlockPermutation({ x: x + dx, y, z: z + dz }, piece);
      if (i === 0) {
        // The foot reaches down to the ground even where the ground dips,
        // in the same shape (not whole blocks sticking out under it).
        const g = ground(dx, dz);
        for (let fy = g + 1; fy < y; fy++) dim.setBlockPermutation({ x: x + dx, y: fy, z: z + dz }, piece);
      }
    }
  }
  dim.setBlockPermutation({ x, y: s + h + 1, z }, perm(TIP, { "mazacraft:width": topWidth }));
}

const SOIL = new Set([
  "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:dirt_with_roots", "minecraft:moss_block", "minecraft:mud",
  "minecraft:red_sand", "minecraft:sand", "minecraft:gravel", "minecraft:clay",
]);

// Ground plants, one column at a time. On the plains they stand thick, a
// carpet of green stems with red-orange spore tips, thinning out in patches
// where the bare red-brown soil shows; Psilophyton stands two blocks tall.
const PSILO = "mazacraft:psilophyton";
const PSILO_TOP = "mazacraft:psilophyton_top";

function plantFor(x, z, biome, top) {
  if (!SOIL.has(top)) return undefined;
  const p = hash(x, z, 300);
  const d = Math.min(1, Math.max(0, fbm(x, z, 26, 301, 2) * 1.5 - 0.25));
  const q = hash(x, z, 302);
  if (biome === BIOMES.PLAINS) {
    if (top === "minecraft:gravel") return undefined;
    if (p > 0.92 * (0.45 + 0.55 * d)) return undefined;
    if (q < 0.4) return "mazacraft:cooksonia";
    if (q < 0.6) return PSILO;
    if (q < 0.78) return "mazacraft:zosterophyllum";
    if (q < 0.9) return "mazacraft:rhynia";
    return "mazacraft:asteroxylon";
  }
  if (biome === BIOMES.MARSH) {
    if (p < 0.75 * (0.4 + d)) {
      if (q < 0.35) return "mazacraft:rhynia";
      if (q < 0.6) return "mazacraft:asteroxylon";
      if (q < 0.8) return "mazacraft:zosterophyllum";
      if (q < 0.9) return PSILO;
      return "mazacraft:cooksonia";
    }
    if (top === "minecraft:moss_block" && p < 0.85) return "minecraft:moss_carpet";
    return undefined;
  }
  if (biome === BIOMES.UPLANDS) {
    if (top === "minecraft:coarse_dirt" && p < 0.3 * d) return q < 0.6 ? "mazacraft:cooksonia" : "mazacraft:zosterophyllum";
    return undefined;
  }
  if (biome === BIOMES.SHORE && top !== "minecraft:gravel" && p < 0.05) return "mazacraft:zosterophyllum";
  return undefined;
}

function protoTries(biome, x, z) {
  if (biome === BIOMES.PLAINS) return 1.1 + 6 * smoothstep(0.42, 0.72, fbm(x, z, 240, 230, 2));
  if (biome === BIOMES.MARSH) return 1;
  if (biome === BIOMES.UPLANDS) return 0.45;
  if (biome === BIOMES.SHORE) return 0.25;
  return 0;
}

function tries(value, cx, cz, salt) {
  return Math.floor(value) + (hash(cx, cz, salt) < value % 1 ? 1 : 0);
}

function boulder(dim, x, z, s, salt) {
  const r = hash(x, z, salt) < 0.5 ? 0 : 1;
  for (let dx = -r; dx <= r; dx++) {
    for (let dz = -r; dz <= r; dz++) {
      for (let dy = 0; dy <= r; dy++) {
        if (Math.abs(dx) + Math.abs(dz) + dy > r + 1) continue;
        const q = hash3(x + dx, s + dy, z + dz, salt + 1);
        dim.setBlockType({ x: x + dx, y: s + 1 + dy, z: z + dz },
          q < 0.45 ? "minecraft:mossy_cobblestone" : q < 0.8 ? "minecraft:cobblestone" : "minecraft:andesite");
      }
    }
  }
}

// Ores: [ore, blobs per chunk, min y, max y, blob size]. Little coal: the
// great coal forests are still a hundred million years away.
const ORES = [
  ["coal", 5, 0, 110, 8],
  ["copper", 9, -16, 96, 8],
  ["iron", 11, -40, 72, 7],
  ["gold", 3, -60, 32, 6],
  ["redstone", 4, -60, 15, 6],
  ["lapis", 2, -60, 30, 5],
  ["emerald", 2, -10, 120, 2],
  ["diamond", 1, -60, 14, 5],
];

function placeOres(dim, x0, z0, heights) {
  const min = dim.heightRange.min + 3;
  for (const [ore, blobs, lo, hi, size] of ORES) {
    for (let i = 0; i < blobs; i++) {
      const salt = 700 + ore.length * 17 + i * 3;
      let x = x0 + 1 + Math.floor(hash(x0, z0, salt) * 14);
      let z = z0 + 1 + Math.floor(hash(x0, z0, salt + 1) * 14);
      let y = Math.floor(Math.max(lo, min) + hash(x0, z0, salt + 2) * (hi - Math.max(lo, min)));
      for (let n = 0; n < size; n++) {
        const lx = x - x0;
        const lz = z - z0;
        if (lx < 0 || lx > 15 || lz < 0 || lz > 15) break;
        if (y > heights[lx * 16 + lz] - STRATA_DEPTH - 1 || y < min) break;
        dim.setBlockType({ x, y, z }, y <= 0 ? `minecraft:deepslate_${ore}_ore` : `minecraft:${ore}_ore`);
        const step = Math.floor(hash3(x, y, z, salt + 3) * 6);
        if (step === 0) x++;
        else if (step === 1) x--;
        else if (step === 2) z++;
        else if (step === 3) z--;
        else if (step === 4) y++;
        else y--;
      }
    }
  }
}

// ------------------------------------------------------- chunk generation
const generated = new Set();
const queued = new Set();
const queue = [];
let jobRunning = false;

function chunkKey(cx, cz) {
  return `${cx},${cz}`;
}

function markerLocation(dim, cx, cz) {
  return { x: cx * 16, y: dim.heightRange.min, z: cz * 16 };
}

function isGenerated(dim, cx, cz) {
  const key = chunkKey(cx, cz);
  if (generated.has(key)) return true;
  try {
    const b = dim.getBlock(markerLocation(dim, cx, cz));
    if (b && b.typeId === "minecraft:bedrock") {
      generated.add(key);
      return true;
    }
  } catch (e) {
    // Unloaded.
  }
  return false;
}

function isLoaded(dim, cx, cz) {
  try {
    return dim.isChunkLoaded({ x: cx * 16, y: 0, z: cz * 16 });
  } catch (e) {
    return false;
  }
}

// The column plan for a chunk: heights, biomes, slopes and top blocks.
export function planChunk(cx, cz) {
  const x0 = cx * 16;
  const z0 = cz * 16;
  const heights = [];
  const biomes = [];
  const steeps = [];
  const tops = [];
  const hAt = (lx, lz) =>
    lx >= 0 && lx < 16 && lz >= 0 && lz < 16 ? heights[lx * 16 + lz] : terrainY(x0 + lx, z0 + lz);
  for (let lx = 0; lx < 16; lx++) {
    for (let lz = 0; lz < 16; lz++) {
      const h = terrainY(x0 + lx, z0 + lz);
      heights.push(h);
      biomes.push(biomeAt(x0 + lx, z0 + lz, h));
    }
  }
  for (let lx = 0; lx < 16; lx++) {
    for (let lz = 0; lz < 16; lz++) {
      const h = heights[lx * 16 + lz];
      let steep = 0;
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) steep = Math.max(steep, h - hAt(lx + dx, lz + dz));
      steeps.push(steep);
      tops.push(surfaceAt(x0 + lx, z0 + lz, h, biomes[lx * 16 + lz], steep));
    }
  }
  return { x0, z0, heights, biomes, steeps, tops };
}

function* generateChunk(dim, cx, cz) {
  const { x0, z0, heights, biomes, steeps, tops } = planChunk(cx, cz);
  let lowest = Infinity;
  for (const h of heights) lowest = Math.min(lowest, strataBottomFor(dim, h));
  if (!isLoaded(dim, cx, cz)) return false;
  let baseTop;
  try {
    baseTop = buildBase(dim, x0, z0, lowest);
  } catch (e) {
    return false;
  }
  yield;
  for (let lx = 0; lx < 16; lx++) {
    for (let lz = 0; lz < 16; lz++) {
      if (!isLoaded(dim, cx, cz)) return false;
      const i = lx * 16 + lz;
      try {
        buildColumn(dim, x0 + lx, z0 + lz, heights[i], biomes[i], steeps[i], baseTop);
      } catch (e) {
        return false;
      }
      yield;
    }
  }

  const at = (lx, lz) => lx * 16 + lz;
  const used = new Set();
  const free = (lx, lz, r) => {
    for (let dx = -r; dx <= r; dx++) for (let dz = -r; dz <= r; dz++) if (used.has(at(lx + dx, lz + dz))) return false;
    return true;
  };
  const claim = (lx, lz, r) => {
    for (let dx = -r; dx <= r; dx++) for (let dz = -r; dz <= r; dz++) used.add(at(lx + dx, lz + dz));
  };
  const dryLand = (lx, lz) => heights[at(lx, lz)] > SEA_LEVEL && !springNear(x0 + lx, z0 + lz);

  try {
    placeOres(dim, x0, z0, heights);
    yield;

    // Prototaxites.
    const centre = biomes[at(8, 8)];
    for (let i = 0, n = tries(protoTries(centre, x0 + 8, z0 + 8), cx, cz, 31); i < n; i++) {
      const lx = 3 + Math.floor(hash(cx, cz, 40 + i) * 10);
      const lz = 3 + Math.floor(hash(cx, cz, 50 + i) * 10);
      const r = hash(cx, cz, 60 + i);
      const kind = centre === BIOMES.UPLANDS
        ? (r < 0.5 ? "nub" : "small")
        : r < 0.18 ? "giant" : r < 0.46 ? "large" : r < 0.8 ? "small" : "nub";
      const reach = kind === "giant" || kind === "large" ? 2 : 1;
      if (!dryLand(lx, lz) || steeps[at(lx, lz)] > 1 || !free(lx, lz, reach)) continue;
      claim(lx, lz, reach);
      const s = heights[at(lx, lz)];
      prototaxites(dim, x0 + lx, z0 + lz, s, kind, 70 + i, (dx, dz) => heights[at(lx + dx, lz + dz)]);
      yield;
    }

    // Boulders in the uplands and peaks.
    if (centre === BIOMES.UPLANDS || centre === BIOMES.PEAKS) {
      for (let i = 0, n = tries(0.8, cx, cz, 32); i < n; i++) {
        const lx = 2 + Math.floor(hash(cx, cz, 80 + i) * 12);
        const lz = 2 + Math.floor(hash(cx, cz, 90 + i) * 12);
        if (!dryLand(lx, lz) || !free(lx, lz, 1)) continue;
        claim(lx, lz, 1);
        boulder(dim, x0 + lx, z0 + lz, heights[at(lx, lz)], 100 + i);
      }
    }

    // The carpet of early plants.
    for (let lx = 0; lx < 16; lx++) {
      for (let lz = 0; lz < 16; lz++) {
        const i = at(lx, lz);
        if (used.has(i) || !dryLand(lx, lz)) continue;
        const plant = plantFor(x0 + lx, z0 + lz, biomes[i], tops[i]);
        if (!plant) continue;
        dim.setBlockType({ x: x0 + lx, y: heights[i] + 1, z: z0 + lz }, plant);
        if (plant === PSILO) dim.setBlockType({ x: x0 + lx, y: heights[i] + 2, z: z0 + lz }, PSILO_TOP);
      }
    }
    dim.setBlockType(markerLocation(dim, cx, cz), "minecraft:bedrock");
  } catch (e) {
    return false;
  }
  generated.add(chunkKey(cx, cz));
  return true;
}

// Builds the chunks around a spot right now (so an arriving player lands on
// solid ground). Only loaded chunks can be built.
export function generateAround(x, z, radiusChunks) {
  const dim = getPrehistoric();
  const ccx = Math.floor(x / 16);
  const ccz = Math.floor(z / 16);
  let allDone = true;
  for (let dx = -radiusChunks; dx <= radiusChunks; dx++) {
    for (let dz = -radiusChunks; dz <= radiusChunks; dz++) {
      const cx = ccx + dx;
      const cz = ccz + dz;
      if (isGenerated(dim, cx, cz)) continue;
      if (!isLoaded(dim, cx, cz)) {
        allDone = false;
        continue;
      }
      const gen = generateChunk(dim, cx, cz);
      let r = gen.next();
      while (!r.done) r = gen.next();
      if (!r.value) allDone = false;
    }
  }
  return allDone;
}

const VIEW_RADIUS = 6;

function scanPlayers() {
  const dim = getPrehistoric();
  const players = dim.getPlayers();
  if (players.length === 0) return;
  for (const player of players) {
    const pcx = Math.floor(player.location.x / 16);
    const pcz = Math.floor(player.location.z / 16);
    for (let dx = -VIEW_RADIUS; dx <= VIEW_RADIUS; dx++) {
      for (let dz = -VIEW_RADIUS; dz <= VIEW_RADIUS; dz++) {
        const cx = pcx + dx;
        const cz = pcz + dz;
        const key = chunkKey(cx, cz);
        if (queued.has(key) || generated.has(key)) continue;
        if (!isLoaded(dim, cx, cz) || isGenerated(dim, cx, cz)) continue;
        queued.add(key);
        queue.push({ cx, cz });
      }
    }
  }
  const dist = ({ cx, cz }) =>
    Math.min(...players.map((p) => Math.hypot(cx * 16 + 8 - p.location.x, cz * 16 + 8 - p.location.z)));
  queue.sort((a, b) => dist(a) - dist(b));
}

function runQueue() {
  if (jobRunning || queue.length === 0) return;
  const { cx, cz } = queue.shift();
  const dim = getPrehistoric();
  jobRunning = true;
  system.runJob(
    (function* () {
      try {
        if (!isGenerated(dim, cx, cz)) yield* generateChunk(dim, cx, cz);
      } finally {
        queued.delete(chunkKey(cx, cz));
        jobRunning = false;
      }
    })()
  );
}

system.runInterval(() => {
  try {
    scanPlayers();
  } catch (e) {
    // Dimension not ready yet.
  }
}, 20);

system.runInterval(runQueue, 1);

world.afterEvents.playerDimensionChange.subscribe(({ toDimension }) => {
  if (toDimension.id === PREHISTORIC_ID) system.run(scanPlayers);
});
