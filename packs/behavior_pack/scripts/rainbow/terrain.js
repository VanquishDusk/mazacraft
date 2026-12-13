// Rainbow Dimension terrain.
//
// The dimension itself is empty (void generator), so this module builds the
// land around players as they explore: a thick floating crust of rolling
// hills striped in rainbow concrete bands (with matching terracotta under
// it and calcite below that), dotted with candy-coloured trees, stained
// glass crystals, lit candles and big rainbow arches.
//
// Everything is a pure function of the block position, so chunks always come
// out the same and line up with their neighbours. A bedrock block at the
// very bottom of each chunk records that it has been generated.

import { BlockPermutation, BlockVolume, system, world } from "@minecraft/server";
import { RAINBOW_ID, getRainbow } from "./dimension.js";

// ----------------------------------------------------------------- noise
function hash(x, z, salt) {
  let h = Math.imul(x | 0, 374761393) ^ Math.imul(z | 0, 668265263) ^ Math.imul(salt | 0, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

function smooth(t) {
  return t * t * (3 - 2 * t);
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

function mod(n, m) {
  return ((n % m) + m) % m;
}

// ------------------------------------------------------------- the land
const BASE_HEIGHT = 72;

export const RAINBOW = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple"];
const ACCENTS = [...RAINBOW, "magenta", "pink", "cyan"];

export function surfaceY(x, z) {
  return Math.round(
    BASE_HEIGHT + (noise(x / 56, z / 56, 1) - 0.5) * 22 + (noise(x / 19, z / 19, 2) - 0.5) * 8
  );
}

function bottomY(x, z, top) {
  return top - 10 - Math.floor(noise(x / 23, z / 23, 3) * 8);
}

function bandColor(x, z) {
  const t = (x + z) / 9 + noise(x / 64, z / 64, 4) * 3;
  return RAINBOW[mod(Math.floor(t), RAINBOW.length)];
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

// ------------------------------------------------------------ decoration
function candyTree(dim, x, z, s, salt, used) {
  const top = s + 4 + Math.floor(hash(x, z, salt + 1) * 3);
  const wool = `minecraft:${ACCENTS[Math.floor(hash(x, z, salt + 2) * ACCENTS.length)]}_wool`;
  const log = perm("minecraft:birch_log", { pillar_axis: "y" });
  for (let y = s + 1; y <= top; y++) dim.setBlockPermutation({ x, y, z }, log);
  const c = top + 1;
  for (let dy = -1; dy <= 1; dy++) {
    const r = dy === 1 ? 1 : 2;
    for (let dx = -r; dx <= r; dx++) {
      for (let dz = -r; dz <= r; dz++) {
        if (Math.abs(dx) === 2 && Math.abs(dz) === 2) continue;
        if (dy === -1 && dx === 0 && dz === 0) continue; // trunk
        const glow = dy === -1 && hash(x + dx, z + dz, salt + 3) < 0.15;
        dim.setBlockType({ x: x + dx, y: c + dy, z: z + dz }, glow ? "minecraft:shroomlight" : wool);
      }
    }
  }
  for (let dx = -2; dx <= 2; dx++) for (let dz = -2; dz <= 2; dz++) used.add(`${x + dx},${z + dz}`);
}

function crystal(dim, x, z, s, salt, used) {
  const h = 2 + Math.floor(hash(x, z, salt + 1) * 3);
  const glass = `minecraft:${ACCENTS[Math.floor(hash(x, z, salt + 2) * ACCENTS.length)]}_stained_glass`;
  fill(dim, x, s + 1, s + h, z, glass);
  dim.setBlockPermutation(
    { x, y: s + h + 1, z },
    perm("minecraft:amethyst_cluster", { "minecraft:block_face": "up" })
  );
  used.add(`${x},${z}`);
}

function candle(dim, x, z, s, salt) {
  const color = ACCENTS[Math.floor(hash(x, z, salt + 1) * ACCENTS.length)];
  dim.setBlockPermutation(
    { x, y: s + 1, z },
    perm(`minecraft:${color}_candle`, { candles: Math.floor(hash(x, z, salt + 2) * 4), lit: true })
  );
}

// Rainbow arches: at most one per ARCH_CELL x ARCH_CELL area.
const ARCH_CELL = 112;
const ARCH_MAX_R = 20;

function archFor(gx, gz) {
  if (hash(gx, gz, 10) >= 0.45) return undefined;
  const cx = gx * ARCH_CELL + 24 + Math.floor(hash(gx, gz, 11) * (ARCH_CELL - 48));
  const cz = gz * ARCH_CELL + 24 + Math.floor(hash(gx, gz, 12) * (ARCH_CELL - 48));
  return {
    cx,
    cz,
    alongX: hash(gx, gz, 13) < 0.5,
    r: 13 + Math.floor(hash(gx, gz, 14) * 8),
    baseY: surfaceY(cx, cz) - 3,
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
          const ground = surfaceY(x, z);
          for (let dy = 0; dy <= a.r; dy++) {
            const band = Math.floor(a.r - Math.sqrt(d * d + dy * dy));
            if (band < 0 || band >= RAINBOW.length) continue;
            const y = a.baseY + dy;
            if (y <= ground) continue;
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
  const surface = [];
  for (let lx = 0; lx < 16; lx++) {
    for (let lz = 0; lz < 16; lz++) {
      if (!isLoaded(dim, cx, cz)) return false;
      const x = x0 + lx;
      const z = z0 + lz;
      const s = surfaceY(x, z);
      const color = bandColor(x, z);
      try {
        fill(dim, x, bottomY(x, z, s), s - 4, z, "minecraft:calcite");
        fill(dim, x, s - 3, s - 1, z, `minecraft:${color}_terracotta`);
        dim.setBlockType({ x, y: s, z }, `minecraft:${color}_concrete`);
      } catch (e) {
        return false;
      }
      surface.push(s);
      yield;
    }
  }
  const sAt = (lx, lz) => surface[lx * 16 + lz];
  const used = new Set();
  try {
    const salt = Math.floor(hash(cx, cz, 20) * 1e6);
    const trees = Math.floor(hash(cx, cz, 21) * 3); // 0-2
    for (let i = 0; i < trees; i++) {
      const lx = 3 + Math.floor(hash(cx, cz, 30 + i) * 10);
      const lz = 3 + Math.floor(hash(cx, cz, 40 + i) * 10);
      if (used.has(`${x0 + lx},${z0 + lz}`)) continue;
      candyTree(dim, x0 + lx, z0 + lz, sAt(lx, lz), salt + i * 7, used);
      yield;
    }
    const crystals = Math.floor(hash(cx, cz, 22) * 3); // 0-2
    for (let i = 0; i < crystals; i++) {
      const lx = 1 + Math.floor(hash(cx, cz, 50 + i) * 14);
      const lz = 1 + Math.floor(hash(cx, cz, 60 + i) * 14);
      if (used.has(`${x0 + lx},${z0 + lz}`)) continue;
      crystal(dim, x0 + lx, z0 + lz, sAt(lx, lz), salt + 100 + i * 7, used);
    }
    const candles = 2 + Math.floor(hash(cx, cz, 23) * 4); // 2-5
    for (let i = 0; i < candles; i++) {
      const lx = Math.floor(hash(cx, cz, 70 + i) * 16);
      const lz = Math.floor(hash(cx, cz, 80 + i) * 16);
      if (used.has(`${x0 + lx},${z0 + lz}`)) continue;
      used.add(`${x0 + lx},${z0 + lz}`);
      candle(dim, x0 + lx, z0 + lz, sAt(lx, lz), salt + 200 + i * 7);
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

const VIEW_RADIUS = 5; // chunks around each player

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
    Math.min(
      ...players.map((p) => Math.hypot(cx * 16 + 8 - p.location.x, cz * 16 + 8 - p.location.z))
    );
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
