// Finding blocks of some types in a box.

import { BlockVolume } from "@minecraft/server";

function xyz(x, y, z) {
  return { x, y, z };
}

/**
 * Every block of the given types between corners `from` and `to`.
 * @minecraft/server 2.8.0 has no Dimension.getBlocks, so this splits the box
 * in halves, drops each half that containsBlock says has none of the types,
 * and reads single blocks only in small boxes that do.
 */
export function scanBlocks(dim, from, to, types) {
  const out = [];
  const want = new Set(types);
  const filter = { includeTypes: types };
  const visit = (a, b) => {
    const sx = b.x - a.x + 1;
    const sy = b.y - a.y + 1;
    const sz = b.z - a.z + 1;
    if (sx <= 0 || sy <= 0 || sz <= 0) return;
    try {
      if (!dim.containsBlock(new BlockVolume(a, b), filter, true)) return;
    } catch (e) {
      return; // not loaded
    }
    if (sx * sy * sz <= 48) {
      for (let x = a.x; x <= b.x; x++) {
        for (let y = a.y; y <= b.y; y++) {
          for (let z = a.z; z <= b.z; z++) {
            try {
              const blk = dim.getBlock({ x, y, z });
              if (blk && want.has(blk.typeId)) out.push(blk);
            } catch (e) {
              // Not loaded.
            }
          }
        }
      }
      return;
    }
    if (sx >= sy && sx >= sz) {
      const m = a.x + Math.floor(sx / 2) - 1;
      visit(a, xyz(m, b.y, b.z));
      visit(xyz(m + 1, a.y, a.z), b);
    } else if (sz >= sy) {
      const m = a.z + Math.floor(sz / 2) - 1;
      visit(a, xyz(b.x, b.y, m));
      visit(xyz(a.x, a.y, m + 1), b);
    } else {
      const m = a.y + Math.floor(sy / 2) - 1;
      visit(a, xyz(b.x, m, b.z));
      visit(xyz(a.x, m + 1, a.z), b);
    }
  };
  visit(xyz(Math.floor(from.x), Math.floor(from.y), Math.floor(from.z)), xyz(Math.floor(to.x), Math.floor(to.y), Math.floor(to.z)));
  return out;
}
