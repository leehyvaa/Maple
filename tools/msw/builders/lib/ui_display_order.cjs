"use strict";
// Direct children of a .ui entity in their current draw order. UIBuilder.listEntities() is alphabetical, so
// re-numbering siblings from it silently reorders overlapping text and panels.
function orderedChildren(b, parentPath) {
  const prefix = parentPath.endsWith("/") ? parentPath : parentPath + "/";
  return b.listEntities().map(e => e.path)
    .filter(p => p.startsWith(prefix) && !p.slice(prefix.length).includes("/"))
    .map((p, index) => {
      const raw = b.find(p).jsonString;
      const order = (typeof raw === "string" ? JSON.parse(raw) : raw || {}).displayOrder;
      return { name: p.slice(prefix.length), order: Number.isFinite(order) ? order : Number.MAX_SAFE_INTEGER, index };
    })
    .sort((a, c) => a.order - c.order || a.index - c.index)
    .map(x => x.name);
}

module.exports = { orderedChildren };
