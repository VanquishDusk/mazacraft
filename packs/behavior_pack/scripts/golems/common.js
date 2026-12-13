// Shared parts of the Hay Golem and the Dirt Golem: walking, the item stash
// each golem carries, working with chests, and the job runner.
//
// The golems walk by stepping a little every tick (the same way the boss
// moves), which lets the script send them exactly where the work is. When
// they have nothing to do they hand control back to the normal mob AI and
// wander around their home spot.

import { BlockVolume, ItemStack, MolangVariableMap, system, world } from "@minecraft/server";
import { RAINBOW_ID } from "../rainbow/dimension.js";

export const HAY = "mazacraft:hay_golem";
export const DIRT = "mazacraft:dirt_golem";
export const DIMENSIONS = ["minecraft:overworld", "minecraft:nether", "minecraft:the_end", RAINBOW_ID];

// ------------------------------------------------------------------ utils
export function v3(x, y, z) {
  return { x, y, z };
}
export function center(b) {
  return v3(b.x + 0.5, b.y, b.z + 0.5);
}
export function flat(a, b) {
  return Math.hypot(a.x - b.x, a.z - b.z);
}
export function randInt(lo, hi) {
  return lo + Math.floor(Math.random() * (hi - lo + 1));
}
export function key(loc) {
  return `${Math.floor(loc.x)},${Math.floor(loc.y)},${Math.floor(loc.z)}`;
}

export function bits(dim, id, loc, count = 12, spread = 0.25) {
  try {
    const m = new MolangVariableMap();
    m.setFloat("variable.count", count);
    m.setFloat("variable.spread", spread);
    dim.spawnParticle(id, loc, m);
  } catch (e) {
    // Not loaded.
  }
}
export function particle(dim, id, loc) {
  try {
    dim.spawnParticle(id, loc);
  } catch (e) {
    // Not loaded.
  }
}
export function sound(dim, id, loc, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch (e) {
    // Not loaded.
  }
}

// ------------------------------------------------------------------ blocks
// Blocks a golem can walk through (plants, crops, torches, carpets...).
const THIN =
  /(sapling|propagule|flower|tulip|short_grass|tall_grass|seagrass|fern|torch|wheat|carrots|potatoes|beetroot|_stem$|nether_wart|vine|rail|button|lever|pressure_plate|redstone_wire|standing_sign|wall_sign|carpet|snow_layer|dandelion|poppy|orchid|allium|bluet|daisy|cornflower|lily_of_the_valley|wither_rose|pitcher|_mushroom$|lichen|kelp|web|petals|leaf_litter|wildflowers|banner|deadbush|dead_bush|hanging_roots|bush$|cactus_flower|firefly|_crop$|structure_void|light_block)/;
const NOT_FLOOR = /(fence|_wall$|cobblestone_wall|blackstone_wall|_door$|sweet_berry_bush|cactus|magma|campfire|fire$|lava|powder_snow|scaffolding)/;

export function passable(b) {
  if (!b) return false; // unloaded: treat as a wall
  if (b.isAir) return true;
  const id = b.typeId.slice(b.typeId.indexOf(":") + 1);
  if (id === "sweet_berry_bush") return false; // walk around the thorns
  return THIN.test(id);
}

function floorOffset(b) {
  const id = b.typeId;
  if (id === "minecraft:farmland" || id === "minecraft:grass_path" || id === "minecraft:dirt_path") return -0.0625;
  if (id.endsWith("_slab") && !id.includes("double")) {
    try {
      if (b.permutation.getState("minecraft:vertical_half") === "bottom") return -0.5;
    } catch (e) {
      // No such state.
    }
  }
  return 0;
}

// Where a golem `height` blocks tall could stand at (x, z), starting near
// fromY: at most one block up, three down. undefined if nowhere.
export function standY(dim, x, z, fromY, height) {
  const top = Math.floor(fromY + 0.3) + 1;
  for (let y = top; y >= top - 4; y--) {
    let below;
    try {
      below = dim.getBlock(v3(x, y - 1, z));
    } catch (e) {
      return undefined;
    }
    if (!below || below.isLiquid || passable(below)) continue;
    if (NOT_FLOOR.test(below.typeId)) return undefined;
    let clear = true;
    for (let h = 0; h < height; h++) {
      const b = dim.getBlock(v3(x, y + h, z));
      if (!passable(b) && !(h === 0 && b?.isLiquid)) {
        clear = false;
        break;
      }
      if (h > 0 && b?.isLiquid) {
        clear = false; // no deep water
        break;
      }
    }
    if (clear) return y + floorOffset(below);
    return undefined; // something solid in the way at this height: blocked
  }
  return undefined;
}

export function findBlocks(dim, middle, r, dy, filter) {
  const from = v3(Math.floor(middle.x) - r, Math.floor(middle.y) - dy, Math.floor(middle.z) - r);
  const to = v3(Math.floor(middle.x) + r, Math.floor(middle.y) + dy, Math.floor(middle.z) + r);
  const out = [];
  try {
    const list = dim.getBlocks(new BlockVolume(from, to), filter, true);
    for (const loc of list.getBlockLocationIterator()) {
      const b = dim.getBlock(loc);
      if (b) out.push(b);
    }
  } catch (e) {
    // Not loaded.
  }
  return out;
}

export function state(b, name) {
  try {
    return b.permutation.getState(name);
  } catch (e) {
    return undefined;
  }
}
export function withState(b, name, value) {
  try {
    b.setPermutation(b.permutation.withState(name, value));
    return true;
  } catch (e) {
    return false;
  }
}

// ------------------------------------------------------------------ brains
const brains = new Map();

export function brain(e) {
  let b = brains.get(e.id);
  if (b) return b;
  let home;
  let stash = {};
  try {
    const raw = e.getDynamicProperty("mazacraft:home");
    if (typeof raw === "string") home = JSON.parse(raw);
    const s = e.getDynamicProperty("mazacraft:stash");
    if (typeof s === "string") stash = JSON.parse(s);
  } catch (err) {
    // Fresh golem.
  }
  b = {
    home: home ?? { ...e.location },
    stash,
    job: undefined,
    blacklist: new Map(),
    think: Math.floor(Math.random() * 10),
    roaming: undefined,
    idle: 0,
    stuck: 0,
    lastLoc: { ...e.location },
    dim: e.dimension,
  };
  if (!home) e.setDynamicProperty("mazacraft:home", JSON.stringify(b.home));
  brains.set(e.id, b);
  return b;
}

export function forget(id) {
  brains.delete(id);
}
export function peek(id) {
  return brains.get(id);
}

export function setHome(e, b, loc) {
  b.home = v3(loc.x, loc.y, loc.z);
  e.setDynamicProperty("mazacraft:home", JSON.stringify(b.home));
}

export function setAction(e, action) {
  try {
    if (e.getProperty("mazacraft:action") !== action) e.setProperty("mazacraft:action", action);
  } catch (err) {
    // Gone.
  }
}

// Native wandering on (resting) or off (working).
export function rest(e, b, on) {
  if (b.roaming === on) return;
  b.roaming = on;
  try {
    e.triggerEvent(on ? "mazacraft:rest" : "mazacraft:work");
  } catch (err) {
    // Gone.
  }
}

export function isLeashed(e) {
  try {
    return !!e.getComponent("minecraft:leashable")?.isLeashed;
  } catch (err) {
    return false;
  }
}

export function blacklisted(b, k) {
  const until = b.blacklist.get(k);
  return until !== undefined && until > system.currentTick;
}
export function ban(b, k, ticks = 1200) {
  b.blacklist.set(k, system.currentTick + ticks);
}

// ------------------------------------------------------------------ stash
function saveStash(e, b) {
  try {
    e.setDynamicProperty("mazacraft:stash", JSON.stringify(b.stash));
  } catch (err) {
    // Gone.
  }
}
export function count(b, id) {
  return b.stash[id] ?? 0;
}
export function give(e, b, id, n) {
  if (n <= 0) return;
  b.stash[id] = (b.stash[id] ?? 0) + n;
  saveStash(e, b);
}
export function take(e, b, id, n) {
  const have = b.stash[id] ?? 0;
  const got = Math.min(have, n);
  if (got <= 0) return 0;
  if (have - got <= 0) delete b.stash[id];
  else b.stash[id] = have - got;
  saveStash(e, b);
  return got;
}
// Items above what the golem keeps for its own work.
export function spare(b, keep) {
  const out = {};
  for (const [id, n] of Object.entries(b.stash)) {
    const extra = n - (keep[id] ?? 0);
    if (extra > 0) out[id] = extra;
  }
  return out;
}
export function total(items) {
  let n = 0;
  for (const v of Object.values(items)) n += v;
  return n;
}

function stacks(id, n) {
  const out = [];
  let max = 64;
  try {
    max = new ItemStack(id, 1).maxAmount;
  } catch (err) {
    return out; // unknown item
  }
  while (n > 0) {
    const k = Math.min(max, n);
    out.push(new ItemStack(id, k));
    n -= k;
  }
  return out;
}

// Put items into a chest or barrel; whatever doesn't fit stays in the stash.
export function deposit(e, b, block, items) {
  const container = block.getComponent("minecraft:inventory")?.container;
  if (!container) return false;
  for (const [id, n] of Object.entries(items)) {
    let stored = 0;
    for (const stack of stacks(id, n)) {
      const amount = stack.amount;
      const left = container.addItem(stack);
      stored += amount - (left?.amount ?? 0);
      if (left) break;
    }
    take(e, b, id, stored);
  }
  const barrel = block.typeId === "minecraft:barrel";
  const dim = block.dimension;
  sound(dim, barrel ? "block.barrel.open" : "random.chestopen", center(block), 0.6, 1.05);
  system.runTimeout(() => sound(dim, barrel ? "block.barrel.close" : "random.chestclosed", center(block), 0.6, 1.05), 12);
  return true;
}

// No chest around: leave the items in a neat pile.
export function dropPile(e, b, loc, items) {
  for (const [id, n] of Object.entries(items)) {
    for (const stack of stacks(id, n)) {
      try {
        e.dimension.spawnItem(stack, v3(loc.x, loc.y + 0.3, loc.z));
      } catch (err) {
        // Not loaded.
      }
    }
    take(e, b, id, n);
  }
  sound(e.dimension, "random.pop", loc, 0.5, 0.9);
}

export function spill(dim, loc, items) {
  for (const [id, n] of Object.entries(items)) {
    for (const stack of stacks(id, n)) {
      try {
        dim.spawnItem(stack, loc);
      } catch (err) {
        // Not loaded.
      }
    }
  }
}

export const CONTAINERS = ["minecraft:chest", "minecraft:trapped_chest", "minecraft:barrel"];

export function nearest(list, from) {
  let best;
  let bestD = Infinity;
  for (const x of list) {
    const loc = x.location ?? x;
    const d = Math.hypot(loc.x + 0.5 - from.x, (loc.y - from.y) * 2, loc.z + 0.5 - from.z);
    if (d < bestD) {
      bestD = d;
      best = x;
    }
  }
  return best;
}

// Loose items on the ground that match `wanted(typeId)`.
export function looseItems(dim, middle, r, wanted) {
  const out = [];
  for (const item of dim.getEntities({ type: "minecraft:item", location: middle, maxDistance: r })) {
    try {
      const stack = item.getComponent("minecraft:item")?.itemStack;
      if (stack && wanted(stack.typeId)) out.push(item);
    } catch (err) {
      // Gone.
    }
  }
  return out;
}

export function pickUp(e, b, item) {
  try {
    if (!item.isValid) return false;
    const stack = item.getComponent("minecraft:item")?.itemStack;
    if (!stack) return false;
    give(e, b, stack.typeId, stack.amount);
    sound(e.dimension, "random.pop", item.location, 0.4, 1.4 + Math.random() * 0.4);
    item.remove();
    return true;
  } catch (err) {
    return false;
  }
}

// ------------------------------------------------------------------ walking
// A* over the block grid: which cells the golem can stand in, stepping up at
// most one block and down at most three. Water costs extra so golems go
// round irrigation channels rather than through them.
function cellKey(x, z) {
  return `${x},${z}`;
}

class Heap {
  constructor() {
    this.a = [];
  }
  push(n) {
    const a = this.a;
    a.push(n);
    let i = a.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (a[p].f <= a[i].f) break;
      [a[p], a[i]] = [a[i], a[p]];
      i = p;
    }
  }
  pop() {
    const a = this.a;
    const top = a[0];
    const last = a.pop();
    if (a.length) {
      a[0] = last;
      let i = 0;
      for (;;) {
        const l = 2 * i + 1;
        const r = l + 1;
        let m = i;
        if (l < a.length && a[l].f < a[m].f) m = l;
        if (r < a.length && a[r].f < a[m].f) m = r;
        if (m === i) break;
        [a[m], a[i]] = [a[i], a[m]];
        i = m;
      }
    }
    return top;
  }
  get size() {
    return this.a.length;
  }
}

const DIRS = [
  [1, 0, 1],
  [-1, 0, 1],
  [0, 1, 1],
  [0, -1, 1],
  [1, 1, 1.414],
  [1, -1, 1.414],
  [-1, 1, 1.414],
  [-1, -1, 1.414],
];

export function findPath(dim, from, goal, reach, height, maxNodes = 300) {
  const sx = Math.floor(from.x);
  const sz = Math.floor(from.z);
  const cache = new Map();
  const stand = (x, z, y) => {
    const k = `${x},${z},${Math.round(y)}`;
    if (!cache.has(k)) {
      const ny = standY(dim, x + 0.5, z + 0.5, y, height);
      let wet = false;
      if (ny !== undefined) wet = !!dim.getBlock(v3(x, ny + 0.1, z))?.isLiquid;
      cache.set(k, ny === undefined ? null : { y: ny, wet });
    }
    return cache.get(k);
  };
  const h = (x, z) => {
    const dx = Math.abs(x + 0.5 - goal.x);
    const dz = Math.abs(z + 0.5 - goal.z);
    return Math.max(dx, dz) + 0.414 * Math.min(dx, dz);
  };
  const open = new Heap();
  const best = new Map();
  const start = { x: sx, z: sz, y: from.y, g: 0, f: h(sx, sz), parent: null };
  open.push(start);
  best.set(cellKey(sx, sz), 0);
  let expanded = 0;
  while (open.size && expanded < maxNodes) {
    const cur = open.pop();
    if (cur.g > (best.get(cellKey(cur.x, cur.z)) ?? Infinity)) continue;
    expanded++;
    const cx = cur.x + 0.5;
    const cz = cur.z + 0.5;
    if (Math.hypot(cx - goal.x, cz - goal.z) <= reach && Math.abs(cur.y - goal.y) <= 2.5) {
      const path = [];
      for (let n = cur; n && n.parent; n = n.parent) path.push(v3(n.x + 0.5, n.y, n.z + 0.5));
      return path.reverse();
    }
    for (const [dx, dz, cost] of DIRS) {
      const nx = cur.x + dx;
      const nz = cur.z + dz;
      const c = stand(nx, nz, cur.y);
      if (!c || c.y - cur.y > 1.05) continue;
      if (dx && dz) {
        // No cutting corners past walls.
        const a = stand(cur.x + dx, cur.z, cur.y);
        const b = stand(cur.x, cur.z + dz, cur.y);
        if (!a || !b || Math.abs(a.y - cur.y) > 0.6 || Math.abs(b.y - cur.y) > 0.6 || Math.abs(c.y - cur.y) > 0.6) continue;
      }
      const g = cur.g + cost + (c.wet ? 3 : 0) + (c.y > cur.y + 0.5 ? 0.5 : 0);
      const k = cellKey(nx, nz);
      if (g >= (best.get(k) ?? Infinity)) continue;
      best.set(k, g);
      open.push({ x: nx, z: nz, y: c.y, g, f: g + h(nx, nz), parent: cur });
    }
  }
  return undefined;
}

// One step along the path to `goal`. Returns "here", "moving" or "stuck".
export function walk(e, b, goal, reach, speed, height) {
  const pos = e.location;
  const d = flat(pos, goal);
  if (d <= reach && Math.abs(goal.y - pos.y) <= 2.5) {
    b.path = undefined;
    return "here";
  }
  const goalKey = `${Math.floor(goal.x)},${Math.floor(goal.y)},${Math.floor(goal.z)}`;
  if (!b.path || b.pathGoal !== goalKey) {
    b.path = findPath(e.dimension, pos, goal, reach, height);
    b.pathGoal = goalKey;
    b.pathI = 0;
    b.stuck = 0;
    if (!b.path) {
      b.fails = (b.fails ?? 0) + 1;
      return "stuck";
    }
    b.fails = 0;
  }
  let wp = b.path[b.pathI];
  while (wp && flat(pos, wp) < 0.15) wp = b.path[++b.pathI];
  if (!wp) {
    // End of the path: the last little bit straight at the target.
    if (b.path.length === 0 || flat(pos, goal) < reach + 1.5) wp = v3(goal.x, pos.y, goal.z);
    else {
      b.path = undefined; // the target moved: plan again
      return "moving";
    }
  }
  const dx = wp.x - pos.x;
  const dz = wp.z - pos.z;
  const dist = Math.hypot(dx, dz);
  const step = Math.min(speed, dist);
  const nx = pos.x + (dx / dist) * step;
  const nz = pos.z + (dz / dist) * step;
  let ny = standY(e.dimension, nx, nz, pos.y, height);
  if (ny === undefined || ny - pos.y > 1.05) ny = wp.y;
  const ahead = b.path[Math.min(b.pathI + 2, b.path.length - 1)] ?? wp;
  const ok = e.tryTeleport(v3(nx, ny, nz), {
    checkForBlocks: true,
    facingLocation: v3(ahead.x, ny + height * 0.8, ahead.z),
  });
  if (!ok) {
    // Something (a mob, a new block) is in the way: re-plan after a moment.
    if (++b.stuck > 20) {
      b.path = undefined;
      if (b.stuck > 60) {
        b.stuck = 0;
        return "stuck";
      }
    }
    return "moving";
  }
  b.stuck = 0;
  if ((b.steps = (b.steps ?? 0) + 1) % 7 === 0) {
    const floor = e.dimension.getBlock(v3(nx, ny - 0.5, nz));
    const id = floor?.typeId ?? "";
    const soft = id.includes("grass") || id.includes("farmland") || id.includes("hay");
    sound(e.dimension, soft ? "step.grass" : "step.gravel", pos, 0.25, 1);
  }
  return "moving";
}

export function face(e, loc) {
  try {
    e.teleport(e.location, { facingLocation: v3(loc.x, e.location.y + 1, loc.z) });
  } catch (err) {
    // Gone.
  }
}

// ------------------------------------------------------------------ jobs
// A job: walk to `goal` (unless `here`), then play `action` for `duration`
// ticks, calling `act` at tick `hitAt` and `during` every tick.
export function startJob(e, b, job) {
  b.job = { phase: job.here ? "act" : "go", t: 0, age: 0, reach: 1.6, duration: 16, hitAt: 8, action: "work", ...job };
  b.path = undefined;
  b.stuck = 0;
  b.idle = 0;
  rest(e, b, false);
  if (b.job.phase === "act") setAction(e, b.job.action);
}

export function endJob(e, b) {
  b.job = undefined;
  setAction(e, "idle");
}

export function runJob(e, b, speed, height) {
  const job = b.job;
  job.age++;
  if (job.phase === "go") {
    const goal = typeof job.goal === "function" ? job.goal() : job.goal;
    if (!goal || job.age > 900) {
      if (job.key) ban(b, job.key);
      return endJob(e, b);
    }
    const r = walk(e, b, goal, job.reach, speed, height);
    if (r === "here") {
      job.phase = "act";
      job.t = 0;
      face(e, goal);
      setAction(e, job.action);
    } else if (r === "stuck") {
      if (job.key) ban(b, job.key);
      endJob(e, b);
      // Couldn't find a way there: take a breather before planning again.
      if (b.fails) b.think = 60;
    } else {
      setAction(e, "walk");
    }
    return;
  }
  job.t++;
  if (job.during) job.during(job.t);
  if (job.t === job.hitAt && job.act) {
    try {
      job.act();
    } catch (err) {
      // Block changed under us.
    }
  }
  if (job.t >= job.duration) endJob(e, b);
}

// ------------------------------------------------------------------ the loop
const ticks = new Map(); // type -> tick function

export function register(type, tickFn) {
  ticks.set(type, tickFn);
}

system.runInterval(() => {
  for (const id of DIMENSIONS) {
    let dim;
    try {
      dim = world.getDimension(id);
    } catch (e) {
      continue;
    }
    for (const [type, fn] of ticks) {
      for (const e of dim.getEntities({ type })) {
        try {
          const b = brain(e);
          b.lastLoc = { ...e.location };
          b.dim = e.dimension;
          // On a lead: drop whatever it was doing and follow.
          if (b.job && isLeashed(e)) endJob(e, b);
          fn(e, b);
        } catch (err) {
          // Keep the other golems working.
        }
      }
    }
  }
}, 1);

// Whatever a golem was carrying falls out when it dies.
world.afterEvents.entityDie.subscribe(({ deadEntity }) => {
  const id = deadEntity.id;
  const b = peek(id);
  if (!b) return;
  forget(id);
  if (Object.keys(b.stash).length) spill(b.dim, b.lastLoc, b.stash);
});
