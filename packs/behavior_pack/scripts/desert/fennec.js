// The Fennec Fox (V10). Wild ones are shy (sneak up on them), nap through
// the hot day and hunt scorpions at night. Tame one with raw rabbit.
//
// A tame fennec is worth it:
//  - Keen ears: it hears danger first. Ears up, head turned, a sharp yip
//    when a hostile mob comes within 14 blocks of it.
//  - Scorpion sniffer: buried scorpions near it are flushed out dazed (see
//    scorpion.js), and it goes for them. It is immune to their venom.
//  - Treasure digger: every few minutes on sand, near its owner, it digs
//    and turns up something: bones, nuggets, old pottery sherds, now and
//    then an emerald, and tosses it to its owner.

import { ItemStack, system, world } from "@minecraft/server";
import { DIMS, FENNEC, SANDS, burst, dist, foxPoses, foxPose, groundUnder, isTamed, setPose, sound } from "./common.js";

const TICK = 10;
const HEAR = 14;
const OWNER = "mazacraft:owner";
const DIG_MIN = 4800; // 4 minutes
const DIG_SPAN = 4800; // + up to 4 more
const DIG_TIME = 50;

const FINDS = [
  // [item, weight, min, max]
  ["minecraft:bone", 14, 1, 2],
  ["minecraft:dead_bush", 10, 1, 1],
  ["minecraft:string", 10, 1, 3],
  ["minecraft:gold_nugget", 14, 2, 6],
  ["minecraft:rabbit_hide", 8, 1, 2],
  ["minecraft:rabbit_foot", 3, 1, 1],
  ["mazacraft:scorpion_stinger", 5, 1, 1],
  ["minecraft:archer_pottery_sherd", 2, 1, 1],
  ["minecraft:prize_pottery_sherd", 2, 1, 1],
  ["minecraft:skull_pottery_sherd", 2, 1, 1],
  ["minecraft:arms_up_pottery_sherd", 2, 1, 1],
  ["minecraft:brewer_pottery_sherd", 2, 1, 1],
  ["minecraft:emerald", 4, 1, 2],
  ["minecraft:gold_ingot", 3, 1, 1],
];

/** id -> { nextDig, digUntil, yipCd } */
const S = new Map();

function stateOf(fox, now) {
  let st = S.get(fox.id);
  if (!st) {
    st = { nextDig: now + DIG_MIN / 2 + Math.floor(Math.random() * DIG_SPAN), digUntil: 0, yipCd: now, seen: now };
    S.set(fox.id, st);
  }
  st.seen = now;
  return st;
}

function pick() {
  let total = 0;
  for (const f of FINDS) total += f[1];
  let r = Math.random() * total;
  for (const f of FINDS) {
    r -= f[1];
    if (r <= 0) return f;
  }
  return FINDS[0];
}

function owner(fox) {
  const id = fox.getDynamicProperty(OWNER);
  if (typeof id !== "string") return undefined;
  const p = world.getEntity(id);
  return p && p.isValid && p.dimension.id === fox.dimension.id ? p : undefined;
}

function resting(fox) {
  return fox.isSleeping || fox.getProperty("mazacraft:sitting") === true;
}

function finishDig(fox, st, now) {
  st.digUntil = 0;
  st.nextDig = now + DIG_MIN + Math.floor(Math.random() * DIG_SPAN);
  setPose(fox, "none");
  const [id, , lo, hi] = pick();
  let stack;
  try {
    stack = new ItemStack(id, lo + Math.floor(Math.random() * (hi - lo + 1)));
  } catch (err) {
    stack = new ItemStack("minecraft:bone", 1);
  }
  const at = fox.location;
  const item = fox.dimension.spawnItem(stack, { x: at.x, y: at.y + 0.4, z: at.z });
  const to = owner(fox);
  if (to) {
    // A little toss toward its owner.
    const dx = to.location.x - at.x;
    const dz = to.location.z - at.z;
    const len = Math.max(1, Math.hypot(dx, dz));
    try {
      item.applyImpulse({ x: (dx / len) * 0.25, y: 0.25, z: (dz / len) * 0.25 });
    } catch (err) {
      // Fine.
    }
  }
  sound(fox.dimension, "mob.fox.sniff", at, 1, 1.4);
  burst(fox.dimension, at, "mazacraft:sand_spray", 12, 0.3);
}

function step(fox, now) {
  const st = stateOf(fox, now);
  const held = foxPoses.get(fox.id);
  if (held && now >= held.until) {
    foxPoses.delete(fox.id);
    if (!st.digUntil) setPose(fox, "none");
  }
  if (!isTamed(fox)) return;

  // Digging in progress.
  if (st.digUntil) {
    if (resting(fox)) {
      st.digUntil = 0;
      setPose(fox, "none");
    } else if (now >= st.digUntil) {
      finishDig(fox, st, now);
    } else {
      burst(fox.dimension, fox.location, "mazacraft:sand_spray", 6, 0.2);
      sound(fox.dimension, "dig.sand", fox.location, 0.4, 1.4);
    }
    return;
  }
  if (resting(fox)) return;

  // Keen ears.
  if (!foxPoses.has(fox.id)) {
    const threat = fox.dimension.getEntities({ families: ["monster"], location: fox.location, maxDistance: HEAR, closest: 1 })[0];
    if (threat) {
      foxPose(fox, "alert", 30, now);
      try {
        fox.lookAt(threat.location);
      } catch (err) {
        // Fine.
      }
      if (now >= st.yipCd) {
        st.yipCd = now + 200;
        sound(fox.dimension, "mob.fox.aggro", fox.location, 1, 1.6);
      }
      return;
    }
  }

  // Treasure digging.
  if (now >= st.nextDig && fox.isOnGround) {
    const g = groundUnder(fox);
    const near = owner(fox) ?? fox.dimension.getPlayers({ location: fox.location, maxDistance: 12 })[0];
    if (g && SANDS.has(g.typeId) && near && dist(near.location, fox.location) <= 16) {
      st.digUntil = now + DIG_TIME;
      setPose(fox, "dig");
      fox.addEffect("slowness", DIG_TIME + 10, { amplifier: 6, showParticles: false });
    } else {
      st.nextDig = now + 200; // try again soon
    }
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const id of DIMS) {
    let dim;
    try {
      dim = world.getDimension(id);
    } catch (err) {
      continue;
    }
    for (const fox of dim.getEntities({ type: FENNEC })) {
      try {
        step(fox, now);
      } catch (err) {
        // Unloaded mid-step.
      }
    }
  }
  if (now % 400 === 0) for (const [id, st] of S) if (now - st.seen > 400) S.delete(id);
}, TICK);

// Remember who tamed it (the taming itself is the behaviour pack's).
world.afterEvents.playerInteractWithEntity.subscribe(({ player, target }) => {
  if (target?.typeId !== FENNEC || isTamed(target)) return;
  system.runTimeout(() => {
    try {
      if (target.isValid && isTamed(target) && target.getDynamicProperty(OWNER) === undefined) {
        target.setDynamicProperty(OWNER, player.id);
      }
    } catch (err) {
      // Gone.
    }
  }, 2);
});
