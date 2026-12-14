// Prototaxites wood (V26): doors, trapdoors and fence gates open and shut;
// slabs stack into a double slab; the Prototaxites tools wear down with use,
// and do what vanilla's wooden tools do on right-click (an axe strips logs,
// a shovel makes a path, a hoe tills). No text on screen.

import { BlockPermutation, EquipmentSlot, GameMode, ItemStack, system, world } from "@minecraft/server";

const SLAB = "mazacraft:prototaxites_slab";
const DOOR = "mazacraft:prototaxites_door";
const TRAPDOOR = "mazacraft:prototaxites_trapdoor";
const OPEN = "mazacraft:open";
const DOUBLE = "mazacraft:double";

const SOUNDS = {
  [DOOR]: ["random.door_open", "random.door_close"],
  [TRAPDOOR]: ["open.wooden_trapdoor", "close.wooden_trapdoor"],
  "mazacraft:prototaxites_fence_gate": ["open.fence_gate", "close.fence_gate"],
};

function creative(player) {
  const m = player.getGameMode();
  return m === GameMode.Creative || m === GameMode.Spectator;
}

function setOpen(block, open) {
  try {
    block.setPermutation(block.permutation.withState(OPEN, open));
  } catch (e) {
    // Not ours or gone.
  }
}

function toggle(block) {
  const open = !block.permutation.getState(OPEN);
  setOpen(block, open);
  if (block.typeId === DOOR) {
    // The other half of the door, above or below.
    const part = block.permutation.getState("minecraft:multi_block_part");
    const other = part === 0 ? block.above() : block.below();
    if (other?.typeId === DOOR) setOpen(other, open);
  }
  const [on, off] = SOUNDS[block.typeId] ?? SOUNDS[DOOR];
  block.dimension.playSound(open ? on : off, block.center());
}

// ---------------------------------------------------------- tool wear
function wear(player, amount) {
  if (!player || player.typeId !== "minecraft:player" || creative(player)) return;
  const equip = player.getComponent("minecraft:equippable");
  const item = equip?.getEquipment(EquipmentSlot.Mainhand);
  const dur = item?.getComponent("minecraft:durability");
  if (!item || !dur) return;
  // Unbreaking: each point of wear has a 1 in (level + 1) chance to count.
  const level = item.getComponent("minecraft:enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
  let taken = 0;
  for (let i = 0; i < amount; i++) if (Math.random() < 1 / (level + 1)) taken++;
  if (!taken) return;
  if (dur.damage + taken >= dur.maxDurability) {
    equip.setEquipment(EquipmentSlot.Mainhand, undefined);
    player.dimension.playSound("random.break", player.location);
    return;
  }
  dur.damage += taken;
  equip.setEquipment(EquipmentSlot.Mainhand, item);
}

// Right-click uses, as with vanilla's wooden tools.
const TILL = new Set(["minecraft:grass_block", "minecraft:dirt", "minecraft:grass_path", "minecraft:coarse_dirt"]);
const PATH = new Set(["minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:podzol", "minecraft:mycelium", "minecraft:dirt_with_roots"]);
const LOGS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak"];
const STRIP = new Map([
  ...LOGS.flatMap((w) => [
    [`minecraft:${w}_log`, `minecraft:stripped_${w}_log`],
    [`minecraft:${w}_wood`, `minecraft:stripped_${w}_wood`],
  ]),
  ["minecraft:crimson_stem", "minecraft:stripped_crimson_stem"],
  ["minecraft:warped_stem", "minecraft:stripped_warped_stem"],
  ["minecraft:crimson_hyphae", "minecraft:stripped_crimson_hyphae"],
  ["minecraft:warped_hyphae", "minecraft:stripped_warped_hyphae"],
]);

function useOn(player, item, block) {
  const kind = item.typeId.split("_").pop();
  const air = block.above()?.isAir;
  try {
    if (kind === "hoe" && air && TILL.has(block.typeId)) {
      block.setType(block.typeId === "minecraft:coarse_dirt" ? "minecraft:dirt" : "minecraft:farmland");
      block.dimension.playSound("use.gravel", block.center());
    } else if (kind === "shovel" && air && PATH.has(block.typeId)) {
      block.setType("minecraft:grass_path");
      block.dimension.playSound("use.grass", block.center());
    } else if (kind === "axe" && STRIP.has(block.typeId)) {
      const axis = block.permutation.getState("pillar_axis");
      block.setPermutation(BlockPermutation.resolve(STRIP.get(block.typeId), axis ? { pillar_axis: axis } : {}));
      block.dimension.playSound("use.wood", block.center());
    } else {
      return;
    }
  } catch (e) {
    return;
  }
  wear(player, 1);
}

system.beforeEvents.startup.subscribe(({ blockComponentRegistry, itemComponentRegistry }) => {
  blockComponentRegistry.registerCustomComponent("mazacraft:openable", {
    onPlayerInteract({ block, player }) {
      if (player?.isSneaking && player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)) return;
      toggle(block);
    },
  });
  itemComponentRegistry.registerCustomComponent("mazacraft:wood_tool", {
    onMineBlock({ source }) {
      wear(source, 1);
    },
    onHitEntity({ attackingEntity, itemStack }) {
      wear(attackingEntity, itemStack?.typeId.endsWith("_sword") ? 1 : 2);
    },
    onUseOn({ source, block, itemStack }) {
      if (source && block && itemStack) system.run(() => useOn(source, itemStack, block));
    },
  });
});

// --------------------------------------------------------- slab stacking
world.beforeEvents.playerInteractWithBlock.subscribe((event) => {
  const { block, blockFace, itemStack, player, isFirstEvent } = event;
  if (!isFirstEvent || itemStack?.typeId !== SLAB || block.typeId !== SLAB) return;
  const p = block.permutation;
  if (p.getState(DOUBLE)) return;
  const half = p.getState("minecraft:vertical_half");
  if (!((half === "bottom" && blockFace === "Up") || (half === "top" && blockFace === "Down"))) return;
  event.cancel = true;
  system.run(() => {
    try {
      block.setPermutation(block.permutation.withState(DOUBLE, true));
      block.dimension.playSound("use.wood", block.center());
      if (creative(player)) return;
      const equip = player.getComponent("minecraft:equippable");
      const held = equip?.getEquipment(EquipmentSlot.Mainhand);
      if (held?.typeId !== SLAB) return;
      if (held.amount > 1) {
        held.amount -= 1;
        equip.setEquipment(EquipmentSlot.Mainhand, held);
      } else {
        equip.setEquipment(EquipmentSlot.Mainhand, undefined);
      }
    } catch (e) {
      // Gone.
    }
  });
});

// A double slab drops two slabs.
world.afterEvents.playerBreakBlock.subscribe(({ brokenBlockPermutation, block, player }) => {
  if (brokenBlockPermutation.type.id !== SLAB || !brokenBlockPermutation.getState(DOUBLE) || creative(player)) return;
  try {
    block.dimension.spawnItem(new ItemStack(SLAB, 1), block.center());
  } catch (e) {
    // Nothing more.
  }
});
