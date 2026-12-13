// Savior's Katana: a strong sword. Use it (right-click) to dash forward on a
// gust of wind, cutting through anything in the way. 3 second cooldown (set
// on the item); each dash costs a little durability.

import { EntityDamageCause, GameMode, MolangVariableMap, system } from "@minecraft/server";

const SKIP = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:armor_stand", "minecraft:painting"];

function fx(dim, id, loc, values) {
  try {
    const m = new MolangVariableMap();
    for (const [k, v] of Object.entries(values)) m.setFloat(`variable.${k}`, v);
    dim.spawnParticle(id, loc, m);
  } catch (e) {
    // Not loaded.
  }
}

function wear(player) {
  if (player.getGameMode() === GameMode.Creative) return;
  const inv = player.getComponent("minecraft:inventory")?.container;
  const item = inv?.getItem(player.selectedSlotIndex);
  const dur = item?.getComponent("minecraft:durability");
  if (!item || !dur) return;
  if (dur.damage + 2 >= dur.maxDurability) {
    inv.setItem(player.selectedSlotIndex, undefined);
    player.dimension.playSound("random.break", player.location);
    return;
  }
  dur.damage += 2;
  inv.setItem(player.selectedSlotIndex, item);
}

function dash(player) {
  const dim = player.dimension;
  const view = player.getViewDirection();
  const l = Math.hypot(view.x, view.z) || 1;
  const dir = { x: view.x / l, z: view.z / l };
  try {
    player.applyKnockback({ x: dir.x * 2.4, z: dir.z * 2.4 }, 0.18);
  } catch (e) {
    return;
  }
  dim.playSound("item.trident.riptide_1", player.location, { volume: 0.9, pitch: 1.3 });
  dim.playSound("breeze_wind_charge.burst", player.location, { volume: 0.7, pitch: 1.2 });
  wear(player);
  const hit = new Set();
  let t = 0;
  const id = system.runInterval(() => {
    t++;
    if (!player.isValid || t > 7) {
      system.clearRun(id);
      return;
    }
    const at = player.location;
    fx(dim, "mazacraft:slash_trail", { x: at.x, y: at.y + 1, z: at.z }, { size: 0.5, life: 0.35 });
    fx(dim, "mazacraft:gale_puff", { x: at.x, y: at.y + 0.4, z: at.z }, { count: 2, speed: 0.5 });
    for (const e of dim.getEntities({ location: at, maxDistance: 2, excludeTypes: SKIP, excludeFamilies: ["inanimate", "player"] })) {
      if (hit.has(e.id) || e.id === player.id) continue;
      hit.add(e.id);
      try {
        e.applyDamage(9, { cause: EntityDamageCause.entityAttack, damagingEntity: player });
        dim.playSound("item.trident.hit", e.location, { volume: 1, pitch: 1.1 });
      } catch (err) {
        // Gone.
      }
    }
  }, 1);
}

system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
  itemComponentRegistry.registerCustomComponent("mazacraft:katana", {
    onUse({ source }) {
      if (source?.typeId === "minecraft:player") system.run(() => source.isValid && dash(source));
    },
  });
});
