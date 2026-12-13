// Rainbow Dimension terrain.
//
// The dimension is created empty (void generator), so this module builds an
// overworld-style landscape around players as they explore it:
//
//   * continents and oceans, rolling plains, hills, big mountain ranges and
//     winding rivers, with a sea level of 62;
//   * the land is made of rainbow clay: stained terracotta laid down in
//     wavy rainbow strata, so every hillside and cliff shows rainbow layers;
//   * stone and deepslate below that, with ores, and a bedrock floor;
//   * rainbow biomes: Prism Plains, Flower Meadows, Candy Forest, Crystal
//     Fields and Rainbow Peaks, plus beaches, rivers and oceans.
//
// Everything is a pure function of the block position, so chunks always come
// out the same and line up with their neighbours. A bedrock block at the very
// bottom of each chunk records that it has been generated.

import { BlockPermutation, BlockVolume, system, world } from "@minecraft/server";
import { RAINBOW_ID, getRainbow } from "./dimension.js";

// ----------------------------------------------------------------- noise
function hash(x, z, salt) {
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

// Fractal noise, roughly 0..1 centred on 0.5.
function fbm(x, z, scale, salt, octaves) {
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
  // Stretch the result back out: summed octaves bunch up around 0.5.
  return Math.min(1, Math.max(0, 0.5 + (sum / norm - 0.5) * 1.7));
}

function mod(n, m) {
  return ((n % m) + m) % m;
}

// ------------------------------------------------------------- the land
export const SEA_LEVEL = 62;

export const RAINBOW = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple"];
const ACCENTS = [...RAINBOW, "magenta", "pink", "cyan"];

// Terrain height (top solid block) at a column.
export function terrainY(x, z) {
  const continent = fbm(x, z, 900, 101, 3);
  let h = 64 + (continent - 0.33) * 70;

  const hills = fbm(x, z, 110, 102, 3) - 0.5;
  h += hills * 26 * smoothstep(0.3, 0.55, continent);

  const range = smoothstep(0.58, 0.78, fbm(x, z, 520, 103, 2));
  if (range > 0) {
    const ridge = 1 - Math.abs(2 * fbm(x, z, 85, 104, 3) - 1);
    h += range * smoothstep(0.4, 0.5, continent) * (30 + 85 * ridge * ridge);
  }

  h += (noise(x / 14, z / 14, 105) - 0.5) * 3;

  // Rivers: narrow winding valleys cut down to just under sea level.
  const river = Math.abs(fbm(x, z, 380, 106, 2) - 0.5);
  if (river < 0.04 && h > SEA_LEVEL - 3) {
    const bed = SEA_LEVEL - 3 - (1 - river / 0.04) * 2;
    h = bed + (h - bed) * smoothstep(0.012, 0.04, river);
  }

  return Math.round(Math.min(230, Math.max(-30, h)));
}

// Where something can stand: the land, or the water surface.
export function landY(x, z) {
  return Math.max(terrainY(x, z), SEA_LEVEL);
}

export const BIOMES = {
  OCEAN: "ocean",
  BEACH: "beach",
  PLAINS: "prism_plains",
  MEADOW: "flower_meadow",
  FOREST: "candy_forest",
  CRYSTAL: "crystal_fields",
  PEAKS: "rainbow_peaks",
};

export function biomeAt(x, z, h = terrainY(x, z)) {
  if (h < SEA_LEVEL - 1) return BIOMES.OCEAN;
  if (h <= SEA_LEVEL + 1) return BIOMES.BEACH;
  if (h > 128) return BIOMES.PEAKS;
  const wet = fbm(x, z, 420, 110, 2);
  const warm = fbm(x, z, 420, 111, 2);
  if (wet > 0.66) return BIOMES.FOREST;
  if (warm > 0.6) return BIOMES.MEADOW;
  if (warm < 0.4 && wet < 0.5) return BIOMES.CRYSTAL;
  return BIOMES.PLAINS;
}

// Rainbow strata: three blocks thick, gently warped so the layers wave
// across hillsides instead of being perfectly flat.
function strataColor(x, y, z) {
  const warp = (noise(x / 90, z / 90, 120) - 0.5) * 14 + (noise(x / 30, z / 30, 121) - 0.5) * 4;
  return RAINBOW[mod(Math.floor((y + warp) / 3), RAINBOW.length)];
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

const STRATA_DEPTH = 16;

// Fills a box, split into slices so no single fill gets too big.
function fillBox(dim, x0, y0, z0, x1, y1, z1, name) {
  const perLayer = (x1 - x0 + 1) * (z1 - z0 + 1);
  const step = Math.max(1, Math.floor(16384 / perLayer));
  for (let y = y0; y <= y1; y += step) {
    dim.fillBlocks(new BlockVolume({ x: x0, y, z: z0 }, { x: x1, y: Math.min(y1, y + step - 1), z: z1 }), name);
  }
}

// The deep layers under a whole chunk at once: bedrock floor, deepslate,
// then stone up to just under the lowest strata in the chunk.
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

function buildColumn(dim, x, z, h, biome, baseTop) {
  const strataBottom = strataBottomFor(dim, h);
  fill(dim, x, Math.max(baseTop + 1, 1), strataBottom - 1, z, "minecraft:stone");
  fill(dim, x, baseTop + 1, Math.min(0, strataBottom - 1), z, "minecraft:deepslate");

  // Rainbow clay strata, one fill per run of the same colour.
  let runStart = strataBottom;
  let runColor = strataColor(x, strataBottom, z);
  for (let y = strataBottom + 1; y <= h; y++) {
    const c = y === h ? undefined : strataColor(x, y, z);
    if (c !== runColor) {
      fill(dim, x, runStart, y - 1, z, `minecraft:${runColor}_terracotta`);
      runStart = y;
      runColor = c;
    }
  }

  // Surface by biome.
  if (biome === BIOMES.MEADOW) {
    fill(dim, x, h - 3, h - 1, z, "minecraft:dirt");
    dim.setBlockType({ x, y: h, z }, "minecraft:grass_block");
  } else if (biome === BIOMES.BEACH || (biome === BIOMES.OCEAN && h >= SEA_LEVEL - 6)) {
    fill(dim, x, h - 2, h, z, "minecraft:sand");
  } else if (biome === BIOMES.PEAKS && h > 150) {
    dim.setBlockType({ x, y: h, z }, "minecraft:snow");
  } else {
    dim.setBlockType({ x, y: h, z }, `minecraft:${strataColor(x, h, z)}_concrete`);
  }

  if (h < SEA_LEVEL) fill(dim, x, h + 1, SEA_LEVEL, z, "minecraft:water");
}

// ------------------------------------------------------------ decoration
function randomAccent(x, z, salt) {
  return ACCENTS[Math.floor(hash(x, z, salt) * ACCENTS.length)];
}

// Round candy tree: birch trunk, blob of one colour of wool, a few glowing
// shroomlights underneath.
function candyTree(dim, x, z, s, salt) {
  const top = s + 4 + Math.floor(hash(x, z, salt + 1) * 3);
  const wool = `minecraft:${randomAccent(x, z, salt + 2)}_wool`;
  const log = perm("minecraft:birch_log", { pillar_axis: "y" });
  for (let y = s + 1; y <= top; y++) dim.setBlockPermutation({ x, y, z }, log);
  const c = top + 1;
  for (let dy = -1; dy <= 1; dy++) {
    const r = dy === 1 ? 1 : 2;
    for (let dx = -r; dx <= r; dx++) {
      for (let dz = -r; dz <= r; dz++) {
        if (Math.abs(dx) === 2 && Math.abs(dz) === 2) continue;
        if (dy === -1 && dx === 0 && dz === 0) continue;
        const glow = dy === -1 && hash(x + dx, z + dz, salt + 3) < 0.15;
        dim.setBlockType({ x: x + dx, y: c + dy, z: z + dz }, glow ? "minecraft:shroomlight" : wool);
      }
    }
  }
}

// Rainbow pine: a cone of rings going red at the bottom to purple on top.
function rainbowPine(dim, x, z, s, salt) {
  const trunk = 2 + Math.floor(hash(x, z, salt + 1) * 2);
  const log = perm("minecraft:birch_log", { pillar_axis: "y" });
  const layers = RAINBOW.length;
  for (let y = s + 1; y <= s + trunk + layers - 1; y++) dim.setBlockPermutation({ x, y, z }, log);
  for (let i = 0; i < layers; i++) {
    const y = s + trunk + i;
    const r = i < 2 ? 3 : i < 4 ? 2 : i < 6 ? 1 : 0;
    const wool = `minecraft:${RAINBOW[i]}_wool`;
    for (let dx = -r; dx <= r; dx++) {
      for (let dz = -r; dz <= r; dz++) {
        if (dx * dx + dz * dz > r * r + 1) continue;
        if (dx === 0 && dz === 0 && i < layers - 1) continue;
        dim.setBlockType({ x: x + dx, y, z: z + dz }, wool);
      }
    }
  }
  dim.setBlockType({ x, y: s + trunk + layers, z }, "minecraft:shroomlight");
}

function crystal(dim, x, z, s, salt) {
  const h = 2 + Math.floor(hash(x, z, salt + 1) * 4);
  fill(dim, x, s + 1, s + h, z, `minecraft:${randomAccent(x, z, salt + 2)}_stained_glass`);
  dim.setBlockPermutation({ x, y: s + h + 1, z }, perm("minecraft:amethyst_cluster", { "minecraft:block_face": "up" }));
}

function candle(dim, x, z, s, salt) {
  dim.setBlockPermutation(
    { x, y: s + 1, z },
    perm(`minecraft:${randomAccent(x, z, salt + 1)}_candle`, { candles: Math.floor(hash(x, z, salt + 2) * 4), lit: true })
  );
}

const FLOWERS = [
  "minecraft:poppy", "minecraft:dandelion", "minecraft:blue_orchid", "minecraft:allium",
  "minecraft:azure_bluet", "minecraft:red_tulip", "minecraft:orange_tulip", "minecraft:pink_tulip",
  "minecraft:white_tulip", "minecraft:oxeye_daisy", "minecraft:cornflower", "minecraft:lily_of_the_valley",
];
const TALL_FLOWERS = ["minecraft:lilac", "minecraft:rose_bush", "minecraft:peony", "minecraft:sunflower"];

function meadowPlant(dim, x, z, s) {
  const r = hash(x, z, 300);
  if (r < 0.2) {
    dim.setBlockType({ x, y: s + 1, z }, FLOWERS[Math.floor(hash(x, z, 301) * FLOWERS.length)]);
  } else if (r < 0.215) {
    const name = TALL_FLOWERS[Math.floor(hash(x, z, 302) * TALL_FLOWERS.length)];
    dim.setBlockPermutation({ x, y: s + 1, z }, perm(name, { upper_block_bit: false }));
    dim.setBlockPermutation({ x, y: s + 2, z }, perm(name, { upper_block_bit: true }));
  } else if (r < 0.4) {
    dim.setBlockType({ x, y: s + 1, z }, "minecraft:short_grass");
  }
}

// Per-biome decoration: [trees, pines, crystals, candles] tries per chunk.
const DECOR = {
  [BIOMES.PLAINS]: [1, 0.5, 1, 5],
  [BIOMES.MEADOW]: [0.6, 0.3, 0, 1],
  [BIOMES.FOREST]: [7, 5, 0, 3],
  [BIOMES.CRYSTAL]: [0, 0.3, 6, 6],
  [BIOMES.PEAKS]: [0, 0, 2, 0],
  [BIOMES.BEACH]: [0, 0, 0, 1],
  [BIOMES.OCEAN]: [0, 0, 0, 0],
};

function tries(value, cx, cz, salt) {
  return Math.floor(value) + (hash(cx, cz, salt) < value % 1 ? 1 : 0);
}

// Ores: [ore, blobs per chunk, min y, max y, blob size].
const ORES = [
  ["coal", 14, 0, 120, 10],
  ["copper", 8, -16, 96, 8],
  ["iron", 10, -40, 72, 7],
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
      const salt = 500 + ore.length * 17 + i * 3;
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

// Rainbow arches: at most one per ARCH_CELL x ARCH_CELL area, on dry land.
const ARCH_CELL = 128;
const ARCH_MAX_R = 22;

function archFor(gx, gz) {
  if (hash(gx, gz, 10) >= 0.5) return undefined;
  const cx = gx * ARCH_CELL + 28 + Math.floor(hash(gx, gz, 11) * (ARCH_CELL - 56));
  const cz = gz * ARCH_CELL + 28 + Math.floor(hash(gx, gz, 12) * (ARCH_CELL - 56));
  const ground = terrainY(cx, cz);
  const biome = biomeAt(cx, cz, ground);
  if (biome !== BIOMES.PLAINS && biome !== BIOMES.MEADOW && biome !== BIOMES.CRYSTAL) return undefined;
  return {
    cx,
    cz,
    alongX: hash(gx, gz, 13) < 0.5,
    r: 14 + Math.floor(hash(gx, gz, 14) * 9),
    baseY: ground - 3,
  };
}

function archesInChunk(dim, x0, z0) {
  const x1 = x0 + 15;
  const z1 = z0 + 15;
  for (let gx = Math.floor((x0 - ARCH_MAX_R) / ARCH_CELL); gx <= Math.floor((x1 + ARCH_MAX_R) / ARCH_CELL); gx++) {
    for (let gz = Math.floor((z0 - ARCH_MAX_R) / ARCH_CELL); gz <= Math.floor((z1 + ARCH_MAX_R) / ARCH_CELL); gz++) {
      const a = archFor(gx, gz);
      if (!a) continue;
      for (let d = -a.r; d <= a.r; d++) {
        for (let p = 0; p <= 1; p++) {
          const x = a.alongX ? a.cx + d : a.cx + p;
          const z = a.alongX ? a.cz + p : a.cz + d;
          if (x < x0 || x > x1 || z < z0 || z > z1) continue;
          const ground = terrainY(x, z);
          for (let dy = 0; dy <= a.r; dy++) {
            const band = Math.floor(a.r - Math.sqrt(d * d + dy * dy));
            if (band < 0 || band >= RAINBOW.length) continue;
            const y = a.baseY + dy;
            if (y <= Math.max(ground, SEA_LEVEL)) continue;
            dim.setBlockType({ x, y, z }, `minecraft:${RAINBOW[band]}_wool`);
          }
        }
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

// Builds one chunk, yielding after every column so it can run as a job.
// Returns early (without the marker) if the chunk unloads part way through;
// it will simply be built again later.
function* generateChunk(dim, cx, cz) {
  const x0 = cx * 16;
  const z0 = cz * 16;
  const heights = [];
  const biomes = [];
  let lowest = Infinity;
  for (let lx = 0; lx < 16; lx++) {
    for (let lz = 0; lz < 16; lz++) {
      const h = terrainY(x0 + lx, z0 + lz);
      heights.push(h);
      biomes.push(biomeAt(x0 + lx, z0 + lz, h));
      lowest = Math.min(lowest, strataBottomFor(dim, h));
    }
  }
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
        buildColumn(dim, x0 + lx, z0 + lz, heights[i], biomes[i], baseTop);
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
  const dry = (lx, lz) => heights[at(lx, lz)] > SEA_LEVEL;

  try {
    placeOres(dim, x0, z0, heights);
    yield;

    const centreBiome = biomes[at(8, 8)];
    const [treeN, pineN, crystalN, candleN] = DECOR[centreBiome];
    const salt = Math.floor(hash(cx, cz, 20) * 1e6);

    for (let i = 0, n = tries(treeN, cx, cz, 21); i < n; i++) {
      const lx = 3 + Math.floor(hash(cx, cz, 30 + i) * 10);
      const lz = 3 + Math.floor(hash(cx, cz, 40 + i) * 10);
      if (!dry(lx, lz) || !free(lx, lz, 2)) continue;
      claim(lx, lz, 2);
      candyTree(dim, x0 + lx, z0 + lz, heights[at(lx, lz)], salt + i * 7);
      yield;
    }
    for (let i = 0, n = tries(pineN, cx, cz, 22); i < n; i++) {
      const lx = 3 + Math.floor(hash(cx, cz, 50 + i) * 10);
      const lz = 3 + Math.floor(hash(cx, cz, 60 + i) * 10);
      if (!dry(lx, lz) || !free(lx, lz, 3)) continue;
      claim(lx, lz, 3);
      rainbowPine(dim, x0 + lx, z0 + lz, heights[at(lx, lz)], salt + 50 + i * 7);
      yield;
    }
    for (let i = 0, n = tries(crystalN, cx, cz, 23); i < n; i++) {
      const lx = 1 + Math.floor(hash(cx, cz, 70 + i) * 14);
      const lz = 1 + Math.floor(hash(cx, cz, 80 + i) * 14);
      if (!dry(lx, lz) || !free(lx, lz, 0)) continue;
      claim(lx, lz, 0);
      crystal(dim, x0 + lx, z0 + lz, heights[at(lx, lz)], salt + 100 + i * 7);
    }
    for (let i = 0, n = tries(candleN, cx, cz, 24); i < n; i++) {
      const lx = Math.floor(hash(cx, cz, 90 + i) * 16);
      const lz = Math.floor(hash(cx, cz, 100 + i) * 16);
      if (!dry(lx, lz) || !free(lx, lz, 0)) continue;
      claim(lx, lz, 0);
      candle(dim, x0 + lx, z0 + lz, heights[at(lx, lz)], salt + 200 + i * 7);
    }
    for (let lx = 0; lx < 16; lx++) {
      for (let lz = 0; lz < 16; lz++) {
        if (biomes[at(lx, lz)] === BIOMES.MEADOW && !used.has(at(lx, lz)) && dry(lx, lz)) {
          meadowPlant(dim, x0 + lx, z0 + lz, heights[at(lx, lz)]);
        }
      }
    }
    yield;
    archesInChunk(dim, x0, z0);
    dim.setBlockType(markerLocation(dim, cx, cz), "minecraft:bedrock");
  } catch (e) {
    return false;
  }
  generated.add(chunkKey(cx, cz));
  return true;
}

// Builds the chunks around a spot right now (used when a player arrives so
// they land on solid ground). Only chunks that are loaded can be built.
export function generateAround(x, z, radiusChunks) {
  const dim = getRainbow();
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

const VIEW_RADIUS = 6; // chunks around each player

function scanPlayers() {
  const dim = getRainbow();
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
  // Closest chunks to any player first.
  const dist = ({ cx, cz }) =>
    Math.min(...players.map((p) => Math.hypot(cx * 16 + 8 - p.location.x, cz * 16 + 8 - p.location.z)));
  queue.sort((a, b) => dist(a) - dist(b));
}

function runQueue() {
  if (jobRunning || queue.length === 0) return;
  const { cx, cz } = queue.shift();
  const dim = getRainbow();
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
  if (toDimension.id === RAINBOW_ID) system.run(scanPlayers);
});
