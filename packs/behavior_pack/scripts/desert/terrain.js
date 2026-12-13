// Shared terrain tools for the desert sites (V10) and the Great Pyramid (V11):
// loading an area, surveying every column, levelling and sloping ground into
// the dunes, and the list of sites already built.

import { BlockPermutation, BlockVolume, system, world } from "@minecraft/server";

export const SITES_PROP = "mazacraft:desert_sites";
export const AREA = "mazacraft_desert";

// ------------------------------------------------------------------ helpers
export function rngFor(x, z, salt) {
  let a = (Math.imul(x, 73856093) ^ Math.imul(z, 19349663) ^ salt ^ 0x2f6b1a3d) >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function runJob(gen) {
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

export function loadSites() {
  try {
    const raw = world.getDynamicProperty(SITES_PROP);
    return typeof raw === "string" ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

export function saveSite(kind, x, z, y, state) {
  const sites = loadSites().filter((s) => !(s.x === x && s.z === z));
  sites.push({ kind, x, z, y, state });
  world.setDynamicProperty(SITES_PROP, JSON.stringify(sites));
}

const perms = new Map();
export function perm(id, states) {
  const key = states ? id + JSON.stringify(states) : id;
  let p = perms.get(key);
  if (p === undefined) {
    try {
      p = BlockPermutation.resolve(id, states);
    } catch {
      p = states ? perm(id) : null; // fall back to the plain block
    }
    perms.set(key, p);
  }
  return p;
}

export function put(dim, x, y, z, id, states) {
  try {
    const p = perm(id, states);
    if (p) dim.setBlockPermutation({ x, y, z }, p);
  } catch {
    // Not loaded or outside the world.
  }
}

export function fill(dim, x, z, y0, y1, id) {
  if (y1 < y0) return;
  try {
    dim.fillBlocks(new BlockVolume({ x, y: y0, z }, { x, y: y1, z }), id);
  } catch {
    for (let y = y0; y <= y1; y++) put(dim, x, y, z, id);
  }
}

export const NOT_GROUND =
  /(leaves|_log$|_wood$|stem|fence|wall|slab|stairs|torch|lantern|carpet|cactus|deadbush|dead_bush|reeds|sugar_cane|grass$|fern|bush|sapling|flower|pot|candle|chest|mazacraft:)/;
export const GROUND = /(grass_block|dirt|stone|granite|diorite|andesite|sand|gravel|clay|terracotta|_ore$|tuff|calcite|deepslate|bedrock|grass_path)/;
export const isGround = (id) => GROUND.test(id) && !NOT_GROUND.test(id);
export const isFluid = (id) => id.endsWith("water") || id.endsWith("lava");
// Blocks that mean someone built here (a village, a temple, a player's base).
export const MANMADE =
  /(cut_|smooth_|chiseled_|polished|bricks|planks|wool|carpet|terracotta|concrete|glass|door|bed$|bell|lantern|torch|crafting|furnace|composter|hay_block|barrel|chest|smoker|loom|cauldron|anvil|grass_path|_slab|_stairs|fence|_wall$|mazacraft:)/;
export const cheb = (dx, dz) => Math.max(Math.abs(dx), Math.abs(dz));

// ------------------------------------------------------------------ loading
export function areaLoaded(dim, cx, cz, r, y) {
  for (let x = cx - r; x <= cx + r + 15; x += 16) {
    for (let z = cz - r; z <= cz + r + 15; z += 16) {
      const p = { x: Math.min(x, cx + r), y, z: Math.min(z, cz + r) };
      try {
        if (!dim.isChunkLoaded(p) || dim.getBlock(p) === undefined) return false;
      } catch {
        return false;
      }
    }
  }
  return true;
}

export function addArea(dim, cx, cy, cz, r) {
  try {
    dim.runCommand(`tickingarea add ${cx - r} ${cy} ${cz - r} ${cx + r} ${cy} ${cz + r} ${AREA}`);
    return true;
  } catch {
    return false;
  }
}

export function removeArea(dim) {
  try {
    dim.runCommand(`tickingarea remove ${AREA}`);
  } catch {
    // Already gone.
  }
}

export async function waitLoaded(dim, cx, cy, cz, r, ticks) {
  for (let t = 0; t < ticks; t += 10) {
    if (areaLoaded(dim, cx, cz, r, cy)) return true;
    await system.waitTicks(10);
  }
  return false;
}

// ------------------------------------------------------------------- survey
export class Survey {
  constructor(r) {
    this.r = r;
    this.n = r * 2 + 1;
    const size = this.n * this.n;
    this.h = new Int16Array(size); // ground height
    this.s = new Int16Array(size); // surface (water top if wet)
    this.top = new Int16Array(size); // highest block of any kind
    this.wet = new Uint8Array(size);
    this.sand = new Uint8Array(size); // ground block is sand
    this.built = new Uint8Array(size); // man-made blocks in the column
    this.complete = false;
  }

  index(dx, dz) {
    return (dz + this.r) * this.n + (dx + this.r);
  }

  *run(dim, cx, cz) {
    const r = this.r;
    for (let dz = -r; dz <= r; dz++) {
      for (let dx = -r; dx <= r; dx++) {
        const col = this.column(dim, cx + dx, cz + dz);
        if (!col) return;
        const i = this.index(dx, dz);
        this.h[i] = col.h;
        this.s[i] = col.s;
        this.top[i] = col.top;
        this.wet[i] = col.wet ? 1 : 0;
        this.sand[i] = col.sand ? 1 : 0;
        this.built[i] = col.built ? 1 : 0;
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
    let water;
    let built = false;
    for (let y = topY; y > topY - 48; y--) {
      let b;
      try {
        b = dim.getBlock({ x, y, z });
      } catch {
        return undefined;
      }
      if (!b) return undefined;
      const id = b.typeId;
      if (MANMADE.test(id)) built = true;
      if (isFluid(id)) {
        if (water === undefined) water = y;
        continue;
      }
      if (isGround(id)) {
        return { h: y, s: water ?? y, top: topY, wet: water !== undefined, sand: /sand/.test(id), built };
      }
    }
    return { h: topY - 48, s: water ?? topY - 48, top: topY, wet: water !== undefined, sand: false, built };
  }

  /**
   * The site level: the median surface height of the cells `inside(dx, dz)`.
   * Undefined if the spot is not sandy, is wet, too bumpy, or the land
   * around is too steep to slope into.
   */
  evaluate(inside, forced, maxDev, edgeTol = 6) {
    const r = this.r;
    const cells = [];
    let wet = 0;
    let sand = 0;
    for (let dz = -r; dz <= r; dz++) {
      for (let dx = -r; dx <= r; dx++) {
        if (!inside(dx, dz)) continue;
        const i = this.index(dx, dz);
        cells.push(this.s[i]);
        wet += this.wet[i];
        sand += this.sand[i];
      }
    }
    const sorted = cells.slice().sort((a, b) => a - b);
    const level = sorted[sorted.length >> 1];
    if (forced) return level;
    let dev = 0;
    for (const s of cells) dev += Math.abs(s - level);
    let edge = 0;
    let edgeBad = 0;
    for (let dz = -r; dz <= r; dz++) {
      for (let dx = -r; dx <= r; dx++) {
        if (cheb(dx, dz) !== r) continue;
        edge++;
        if (Math.abs(this.s[this.index(dx, dz)] - level) > edgeTol) edgeBad++;
      }
    }
    const n = cells.length;
    const ok = level >= 60 && wet === 0 && sand >= n * 0.6 && dev / n <= maxDev && edgeBad <= edge * 0.05;
    return ok ? level : undefined;
  }
}

/** Slope clamp: flat at `level` inside, at most one block per block outside. */
export function sloped(level, surface, k) {
  const c = Math.ceil(k);
  return Math.min(level + c, Math.max(level - c, surface));
}

// Shape the ground. `plan(dx, dz)` returns { d, kind } per column:
//   kind "flat" or "slope": sand top over sandstone (slope cells keep their
//   plants when they are not cut); "grass": grass over dirt over sandstone;
//   "beach": sand; "water": water down to a sand or clay bottom at d.
export function* shapeGround(dim, cx, cz, survey, plan, level, rng) {
  const r = survey.r;
  let n = 0;
  for (let dz = -r; dz <= r; dz++) {
    for (let dx = -r; dx <= r; dx++) {
      const cell = plan(dx, dz);
      if (!cell) continue;
      const i = survey.index(dx, dz);
      const h = survey.h[i];
      const s = survey.s[i];
      const top = Math.max(survey.top[i], s);
      const x = cx + dx;
      const z = cz + dz;
      const { d, kind } = cell;
      const surfaceTop = kind === "water" ? level - 1 : d;
      if (top > surfaceTop && (kind !== "slope" || s > d)) fill(dim, x, z, surfaceTop + 1, top + 1, "minecraft:air");
      if (h < d) {
        fill(dim, x, z, h + 1, d - 3, "minecraft:sandstone");
        fill(dim, x, z, Math.max(h + 1, d - 2), d - 1, "minecraft:sand");
      }
      if (kind === "water") {
        put(dim, x, d, z, rng() < 0.35 ? "minecraft:clay" : "minecraft:sand");
        fill(dim, x, z, d + 1, level - 1, "minecraft:water");
      } else if (kind === "grass") {
        fill(dim, x, z, d - 2, d - 1, "minecraft:dirt");
        put(dim, x, d, z, "minecraft:grass_block");
      } else if (h !== d || kind !== "slope") {
        put(dim, x, d, z, "minecraft:sand");
      }
      if (++n % 40 === 0) yield;
    }
  }
}

export function rescuePlayers(dim, cx, cz, r) {
  for (const p of dim.getPlayers()) {
    const l = p.location;
    if (cheb(l.x - cx, l.z - cz) > r) continue;
    try {
      const feet = dim.getBlock({ x: Math.floor(l.x), y: Math.floor(l.y), z: Math.floor(l.z) });
      const head = feet?.above();
      if ((feet && !feet.isAir && !feet.isLiquid) || (head && !head.isAir && !head.isLiquid)) {
        const top = dim.getTopmostBlock({ x: l.x, z: l.z });
        if (top) p.teleport({ x: l.x, y: top.location.y + 1, z: l.z });
      }
    } catch {
      // Not loaded.
    }
  }
}

export function spawn(dim, id, x, y, z) {
  try {
    return dim.spawnEntity(id, { x: x + 0.5, y, z: z + 0.5 }, { initialPersistence: true });
  } catch {
    return undefined;
  }
}

/**
 * Steps from the flat area for every survey cell (8-way, so neighbouring
 * cells never differ by more than one). The slope uses this, so it climbs
 * at most one block per block however wavy the flat area's edge is.
 */
export function distanceField(survey, isFlat) {
  const r = survey.r;
  const n = survey.n;
  const dist = new Int16Array(n * n).fill(-1);
  const queue = [];
  for (let dz = -r; dz <= r; dz++) {
    for (let dx = -r; dx <= r; dx++) {
      if (!isFlat(dx, dz)) continue;
      const i = survey.index(dx, dz);
      dist[i] = 0;
      queue.push(i);
    }
  }
  for (let q = 0; q < queue.length; q++) {
    const i = queue[q];
    const x = i % n;
    const z = (i - x) / n;
    for (let oz = -1; oz <= 1; oz++) {
      for (let ox = -1; ox <= 1; ox++) {
        const nx = x + ox;
        const nz = z + oz;
        if (nx < 0 || nz < 0 || nx >= n || nz >= n) continue;
        const j = nz * n + nx;
        if (dist[j] !== -1) continue;
        dist[j] = dist[i] + 1;
        queue.push(j);
      }
    }
  }
  return dist;
}
