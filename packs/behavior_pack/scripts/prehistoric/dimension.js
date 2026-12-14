// The Prehistoric dimension (V15): Earth in the Early Devonian, about 410
// million years ago, when Prototaxites stood over the first land plants. A
// custom dimension (void generator) whose land is built by terrain.js.

import { system, world } from "@minecraft/server";

export const PREHISTORIC_ID = "mazacraft:prehistoric";

system.beforeEvents.startup.subscribe(({ dimensionRegistry }) => {
  try {
    dimensionRegistry.registerCustomDimension(PREHISTORIC_ID);
  } catch (e) {
    // Already registered (e.g. after /reload).
  }
});

export function getPrehistoric() {
  return world.getDimension(PREHISTORIC_ID);
}
