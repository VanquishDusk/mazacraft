// The Rainbow Dimension: a custom dimension (void generator) whose land is
// built by terrain.js as players explore it.

import { system, world } from "@minecraft/server";

export const RAINBOW_ID = "mazacraft:rainbow";
export const OVERWORLD_ID = "minecraft:overworld";

system.beforeEvents.startup.subscribe(({ dimensionRegistry }) => {
  try {
    dimensionRegistry.registerCustomDimension(RAINBOW_ID);
  } catch (e) {
    // Already registered (e.g. after /reload): nothing to do.
  }
});

export function getRainbow() {
  return world.getDimension(RAINBOW_ID);
}

export function getOverworld() {
  return world.getDimension(OVERWORLD_ID);
}

export function isRainbow(dimension) {
  return dimension.id === RAINBOW_ID;
}
