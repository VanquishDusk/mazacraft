// The Prehistoric's eerie ambience (V27), played to each player while they
// are there: a long drone (whistling wind over low beating tones), deep
// tones now and then, and rare far-off cave groans. Played by script so it
// doesn't depend on the dimension's biome. No text on screen.

import { system, world } from "@minecraft/server";
import { PREHISTORIC_ID } from "./dimension.js";

const DRONE = "ambient.mazacraft.prehistoric.drone";
const MOOD = "ambient.mazacraft.prehistoric.mood";
const ADDITION = "ambient.mazacraft.prehistoric.additions";
const EVERY = 20; // ticks between checks
const DRONE_TICKS = 56 * 20; // the drone is 60 s with 3 s fades: overlap them

const state = new Map(); // player id -> { drone, mood, add } (ticks when next due)
const rand = (a, b) => a + Math.floor(Math.random() * (b - a));

function play(p, id, volume) {
  try {
    p.playSound(id, { volume });
  } catch (e) {
    // Leaving.
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    let here;
    try {
      here = p.dimension.id === PREHISTORIC_ID;
    } catch (e) {
      continue;
    }
    let s = state.get(p.id);
    if (!here) {
      if (s) {
        state.delete(p.id);
        for (const id of [DRONE, MOOD, ADDITION]) {
          try {
            p.runCommand(`stopsound @s ${id}`);
          } catch (e) {
            // Nothing playing.
          }
        }
      }
      continue;
    }
    if (!s) {
      s = { drone: now + 20, mood: now + rand(400, 900), add: now + rand(200, 500) };
      state.set(p.id, s);
    }
    if (now >= s.drone) {
      play(p, DRONE, 0.6);
      s.drone = now + DRONE_TICKS;
    }
    if (now >= s.mood) {
      play(p, MOOD, 0.7);
      s.mood = now + rand(600, 1400);
    }
    if (now >= s.add) {
      play(p, ADDITION, 0.5);
      s.add = now + rand(240, 600);
    }
  }
}, EVERY);

world.afterEvents.playerLeave.subscribe(({ playerId }) => state.delete(playerId));
