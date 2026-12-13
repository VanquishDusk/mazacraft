// Prism Portal: the way into the Rainbow Dimension.
//
// Build a rectangular frame of crying obsidian, just like a Nether portal
// (inside from 2x3 up to 21x21), and light it with flint and steel or a fire
// charge. The frame fills with shimmering rainbow portal blocks. Stand in
// them for a few seconds to travel. The first trip builds a matching portal
// on the other side, and the two stay linked for return trips.
//
// No chat, title or action bar text is ever shown: travel is just a
// coloured screen fade and portal sounds.

import { BlockPermutation, GameMode, system, world } from "@minecraft/server";
import { RAINBOW_ID, OVERWORLD_ID, getRainbow } from "./dimension.js";
import { generateAround, surfaceY } from "./terrain.js";

const FRAME = "minecraft:crying_obsidian";
const PORTAL = "mazacraft:rainbow_portal";
const AXIS_STATE = "mazacraft:axis";
const IGNITERS = new Set(["minecraft:flint_and_steel", "minecraft:fire_charge"]);
const OPENINGS = new Set(["minecraft:air", "minecraft:fire", "minecraft:soul_fire"]);
const MAX_SIZE = 21;
const PLATFORM = "minecraft:calcite";

const FACE_OFFSETS = {
  Up: { x: 0, y: 1, z: 0 },
  Down: { x: 0, y: -1, z: 0 },
  North: { x: 0, y: 0, z: -1 },
  South: { x: 0, y: 0, z: 1 },
  East: { x: 1, y: 0, z: 0 },
  West: { x: -1, y: 0, z: 0 },
};

// axis "x": the portal sheet runs along x (thin along z); "z": along z.
function along(axis, base, a, y = 0) {
  return axis === "x"
    ? { x: base.x + a, y: base.y + y, z: base.z }
    : { x: base.x, y: base.y + y, z: base.z + a };
}

function typeAt(dim, loc) {
  try {
    return dim.getBlock(loc)?.typeId;
  } catch (e) {
    return undefined;
  }
}

// ------------------------------------------------------------ the frame
// Finds a valid empty frame whose opening contains `start`, Nether-portal
// style. Returns { base, axis, width, height } with base = bottom-left
// corner of the opening, or undefined.
function findFrame(dim, start, axis) {
  const isOpen = (loc) => OPENINGS.has(typeAt(dim, loc));
  const isFrame = (loc) => typeAt(dim, loc) === FRAME;
  if (!isOpen(start)) return undefined;

  // Drop to the bottom of the opening.
  let bottom = { ...start };
  for (let i = 0; i < MAX_SIZE && isOpen({ ...bottom, y: bottom.y - 1 }); i++) bottom.y--;
  if (!isFrame({ ...bottom, y: bottom.y - 1 })) return undefined;

  // Slide to the left edge along the frame's bottom.
  let left = 0;
  while (left < MAX_SIZE && isOpen(along(axis, bottom, -left - 1)) && isFrame(along(axis, bottom, -left - 1, -1))) left++;
  if (!isFrame(along(axis, bottom, -left - 1))) return undefined;
  const base = along(axis, bottom, -left);

  // Width along the bottom.
  let width = 0;
  while (width <= MAX_SIZE && isOpen(along(axis, base, width)) && isFrame(along(axis, base, width, -1))) width++;
  if (width < 2 || width > MAX_SIZE || !isFrame(along(axis, base, width))) return undefined;

  // Rise row by row until a full row of frame closes the top.
  for (let h = 0; h <= MAX_SIZE; h++) {
    if (isFrame(along(axis, base, 0, h))) {
      for (let a = 1; a < width; a++) if (!isFrame(along(axis, base, a, h))) return undefined;
      return h >= 3 ? { base, axis, width, height: h } : undefined;
    }
    if (!isFrame(along(axis, base, -1, h)) || !isFrame(along(axis, base, width, h))) return undefined;
    for (let a = 0; a < width; a++) if (!isOpen(along(axis, base, a, h))) return undefined;
  }
  return undefined;
}

function fillPortal(dim, { base, axis, width, height }) {
  const portal = BlockPermutation.resolve(PORTAL, { [AXIS_STATE]: axis });
  for (let a = 0; a < width; a++) {
    for (let h = 0; h < height; h++) dim.setBlockPermutation(along(axis, base, a, h), portal);
  }
}

world.beforeEvents.playerInteractWithBlock.subscribe((event) => {
  const { block, blockFace, itemStack, isFirstEvent } = event;
  if (!isFirstEvent || !itemStack || !IGNITERS.has(itemStack.typeId)) return;
  if (block.typeId !== FRAME) return;
  const o = FACE_OFFSETS[blockFace];
  if (!o) return;
  const dim = block.dimension;
  const start = { x: block.x + o.x, y: block.y + o.y, z: block.z + o.z };
  const frame = findFrame(dim, start, "x") ?? findFrame(dim, start, "z");
  if (!frame) return; // Not a portal frame: let the fire light normally.
  event.cancel = true;
  system.run(() => {
    fillPortal(dim, frame);
    dim.playSound("fire.ignite", start);
    dim.playSound("beacon.activate", start, { pitch: 1.4 });
  });
});

// Portal blocks fall apart (like Nether portal blocks) as soon as the frame
// around them is broken.
system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
  blockComponentRegistry.registerCustomComponent("mazacraft:rainbow_portal", {
    onTick({ block }) {
      const axis = block.permutation.getState(AXIS_STATE);
      const side = axis === "x" ? { x: 1, z: 0 } : { x: 0, z: 1 };
      const neighbours = [
        { x: block.x + side.x, y: block.y, z: block.z + side.z },
        { x: block.x - side.x, y: block.y, z: block.z - side.z },
        { x: block.x, y: block.y + 1, z: block.z },
        { x: block.x, y: block.y - 1, z: block.z },
      ];
      for (const n of neighbours) {
        const t = typeAt(block.dimension, n);
        if (t === undefined) return; // Neighbour chunk not loaded: check later.
        if (t !== PORTAL && t !== FRAME) {
          block.setType("minecraft:air");
          return;
        }
      }
    },
  });
});

// ---------------------------------------------------------- the portal
// Finds the whole portal a portal block belongs to. Its key location is the
// lowest corner of the sheet.
function findPortal(block) {
  const dim = block.dimension;
  const axis = block.permutation.getState(AXIS_STATE) ?? "x";
  const seen = new Set();
  const todo = [block.location];
  let min = { ...block.location };
  while (todo.length && seen.size < MAX_SIZE * MAX_SIZE) {
    const p = todo.pop();
    const k = `${p.x},${p.y},${p.z}`;
    if (seen.has(k) || typeAt(dim, p) !== PORTAL) continue;
    seen.add(k);
    if (p.y < min.y || (p.y === min.y && (axis === "x" ? p.x < min.x : p.z < min.z))) min = { ...p };
    for (const d of [-1, 1]) {
      todo.push(axis === "x" ? { ...p, x: p.x + d } : { ...p, z: p.z + d });
      todo.push({ ...p, y: p.y + d });
    }
  }
  // Lowest row, left-most block.
  let base = { ...min };
  for (const k of seen) {
    const [x, y, z] = k.split(",").map(Number);
    if (y === min.y && (axis === "x" ? x < base.x : z < base.z)) base = { x, y, z };
  }
  return { base, axis };
}

// Builds a 2x3 portal with its frame, clears space around it and gives it a
// small platform so nobody arrives over a drop.
function buildPortal(dim, base, axis) {
  const perp = (loc, p) => (axis === "x" ? { ...loc, z: loc.z + p } : { ...loc, x: loc.x + p });
  for (let a = -2; a <= 3; a++) {
    for (let p = -2; p <= 2; p++) {
      const floor = perp(along(axis, base, a, -1), p);
      const t = typeAt(dim, floor);
      if (t === undefined || t === "minecraft:air" || dim.getBlock(floor)?.isLiquid) {
        dim.setBlockType(floor, PLATFORM);
      }
      for (let y = 0; y <= 4; y++) dim.setBlockType(perp(along(axis, base, a, y), p), "minecraft:air");
    }
  }
  for (let a = -1; a <= 2; a++) {
    dim.setBlockType(along(axis, base, a, -1), FRAME);
    dim.setBlockType(along(axis, base, a, 3), FRAME);
  }
  for (let y = 0; y < 3; y++) {
    dim.setBlockType(along(axis, base, -1, y), FRAME);
    dim.setBlockType(along(axis, base, 2, y), FRAME);
  }
  fillPortal(dim, { base, axis, width: 2, height: 3 });
}

// Where a player stands after arriving: in front of the portal, centred.
function arrivalSpot(base, axis) {
  return axis === "x"
    ? { x: base.x + 1, y: base.y, z: base.z + 1.5 }
    : { x: base.x + 1.5, y: base.y, z: base.z + 1 };
}

// ---------------------------------------------------------------- links
function linkKey(dimId, p) {
  return `mazacraft:link:${dimId}:${p.x},${p.y},${p.z}`;
}

function getLink(dimId, base) {
  const raw = world.getDynamicProperty(linkKey(dimId, base));
  return typeof raw === "string" ? JSON.parse(raw) : undefined;
}

function saveLink(fromDimId, fromBase, fromAxis, toDimId, toBase, toAxis) {
  world.setDynamicProperty(linkKey(fromDimId, fromBase), JSON.stringify({ dim: toDimId, base: toBase, axis: toAxis }));
  world.setDynamicProperty(linkKey(toDimId, toBase), JSON.stringify({ dim: fromDimId, base: fromBase, axis: fromAxis }));
}

// --------------------------------------------------------------- travel
const SURVIVAL_DELAY = 60; // ticks standing in the portal (3 seconds)
const CREATIVE_DELAY = 10;
const COOLDOWN = 60;
const CHECK_EVERY = 5;

const travellers = new Map(); // player id -> { ticks, busy, cooldownUntil }

function portalBlockAt(player) {
  const dim = player.dimension;
  const { x, y, z } = player.location;
  for (const dy of [0, 1]) {
    try {
      const b = dim.getBlock({ x: Math.floor(x), y: Math.floor(y) + dy, z: Math.floor(z) });
      if (b?.typeId === PORTAL) return b;
    } catch (e) {
      // Out of the world or unloaded.
    }
  }
  return undefined;
}

function rainbowFade(player, hold) {
  try {
    player.camera.fade({
      fadeColor: { red: 0.82, green: 0.6, blue: 1.0 },
      fadeTime: { fadeInTime: 0.4, holdTime: hold, fadeOutTime: 0.9 },
    });
  } catch (e) {
    // Camera unavailable: travel works without the fade.
  }
}

async function waitUntil(test, maxTicks) {
  for (let t = 0; t < maxTicks; t += 5) {
    if (test()) return true;
    await system.waitTicks(5);
  }
  return test();
}

function chunkReady(dim, loc) {
  try {
    return dim.isChunkLoaded(loc);
  } catch (e) {
    return false;
  }
}

async function travel(player, portalBlock) {
  const fromDim = portalBlock.dimension;
  const from = findPortal(portalBlock);
  const toRainbow = fromDim.id !== RAINBOW_ID;
  const link = getLink(fromDim.id, from.base);

  rainbowFade(player, 2.2);
  player.playSound("portal.travel", { volume: 0.5 });
  await system.waitTicks(8);
  if (!player.isValid) return;

  const destDim = link
    ? world.getDimension(link.dim)
    : toRainbow
      ? getRainbow()
      : world.getDimension(OVERWORLD_ID);
  const axis = link?.axis ?? from.axis;
  let base = link?.base;

  // Hold the player safely while the destination loads.
  player.addEffect("slow_falling", 300, { showParticles: false });
  player.addEffect("resistance", 300, { amplifier: 4, showParticles: false });

  if (!base && toRainbow) {
    base = { x: from.base.x, y: surfaceY(from.base.x, from.base.z) + 1, z: from.base.z };
  }
  const waitAt = base ?? { x: from.base.x, y: destDim.heightRange.max - 40, z: from.base.z };
  player.teleport(base ? arrivalSpot(base, axis) : { x: waitAt.x + 0.5, y: waitAt.y, z: waitAt.z + 0.5 }, {
    dimension: destDim,
  });

  await waitUntil(() => player.isValid && chunkReady(destDim, waitAt), 200);
  if (!player.isValid) return;

  if (destDim.id === RAINBOW_ID) {
    await waitUntil(() => generateAround(waitAt.x, waitAt.z, 1), 100);
  }

  if (!base) {
    // Back to the overworld with no portal there yet: build one on the surface.
    const top = destDim.getTopmostBlock({ x: waitAt.x, z: waitAt.z });
    base = { x: waitAt.x, y: (top?.y ?? 63) + 1, z: waitAt.z };
  }

  if (typeAt(destDim, base) !== PORTAL) buildPortal(destDim, base, axis);
  if (!link || link.base.x !== base.x || link.base.y !== base.y || link.base.z !== base.z) {
    saveLink(fromDim.id, from.base, from.axis, destDim.id, base, axis);
  }

  player.teleport(arrivalSpot(base, axis), { dimension: destDim });
  player.removeEffect("slow_falling");
  player.removeEffect("resistance");
  player.playSound("mob.endermen.portal", { volume: 0.6, pitch: 1.3 });
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    let state = travellers.get(player.id);
    if (!state) {
      state = { ticks: 0, busy: false, cooldownUntil: 0 };
      travellers.set(player.id, state);
    }
    if (state.busy) continue;
    const portal = portalBlockAt(player);
    if (!portal || now < state.cooldownUntil) {
      state.ticks = 0;
      continue;
    }
    if (state.ticks === 0) player.playSound("portal.trigger", { volume: 0.4 });
    state.ticks += CHECK_EVERY;
    const mode = player.getGameMode();
    const delay = mode === GameMode.Creative || mode === GameMode.Spectator ? CREATIVE_DELAY : SURVIVAL_DELAY;
    if (state.ticks < delay) continue;

    state.busy = true;
    state.ticks = 0;
    travel(player, portal)
      .catch(() => {
        try {
          player.removeEffect("slow_falling");
          player.removeEffect("resistance");
        } catch (e) {
          // Player left.
        }
      })
      .finally(() => {
        state.busy = false;
        state.cooldownUntil = system.currentTick + COOLDOWN;
      });
  }
}, CHECK_EVERY);

world.afterEvents.playerLeave.subscribe(({ playerId }) => travellers.delete(playerId));
