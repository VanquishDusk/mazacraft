// Effects of the new foods. Each food item lists its effects in its own JSON
// under the "mazacraft:meal" component, for example
//   "mazacraft:meal": { "effects": [{ "id": "haste", "seconds": 180, "level": 2 }], "cures": ["poison"] }
// Stews (BOWL_FOODS) give the empty bowl back.

import { ItemStack, MolangVariableMap, system } from "@minecraft/server";
import { BOWL_FOODS } from "./recipes.js";

/** Give back the empty bowl a stew was served in (or drop it if full). */
function returnBowl(player) {
  system.run(() => {
    try {
      if (!player.isValid) return;
      const bowl = new ItemStack("minecraft:bowl", 1);
      const left = player.getComponent("minecraft:inventory")?.container?.addItem(bowl);
      if (left) player.dimension.spawnItem(left, player.location);
    } catch (e) {
      // Gone.
    }
  });
}

function eat(player, params, typeId) {
  if (!player) return;
  if (BOWL_FOODS.has(typeId) && player.typeId === "minecraft:player") returnBowl(player);
  params ??= {};
  for (const name of params.cures ?? []) {
    try {
      player.removeEffect(name);
    } catch (e) {
      // Not a valid effect.
    }
  }
  for (const e of params.effects ?? []) {
    try {
      player.addEffect(e.id, Math.round(e.seconds * 20), { amplifier: Math.max(0, (e.level ?? 1) - 1) });
    } catch (err) {
      // Not a valid effect.
    }
  }
  if (params.sparkle) {
    try {
      const m = new MolangVariableMap();
      m.setFloat("variable.count", 18);
      m.setFloat("variable.speed", 1.6);
      m.setFloat("variable.size", 0.35);
      const at = player.location;
      player.dimension.spawnParticle("mazacraft:prism_spark", { x: at.x, y: at.y + 1, z: at.z }, m);
      player.dimension.playSound("random.levelup", at, { volume: 0.4, pitch: 1.8 });
    } catch (err) {
      // Not loaded.
    }
  }
}

system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
  itemComponentRegistry.registerCustomComponent("mazacraft:meal", {
    onConsume({ source, itemStack }, { params }) {
      let typeId;
      try {
        typeId = itemStack?.typeId;
      } catch (e) {
        // Fine.
      }
      eat(source, /** @type {any} */ (params), typeId);
    },
  });
});
