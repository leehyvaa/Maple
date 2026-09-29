"use strict";

function engravingDropCoverageFailures(monsters, drops) {
  // Dimensional invaders have their own fragment/crystal rewards (GDD 10 and 14).
  // Include the retired dimensional boss definition retained for saved-run compatibility.
  const ordinary = monsters.filter(row => row.dropTableId !== "dt_dimensional_invasion"
    && !row.monsterId.startsWith("boss_dimensional_"));
  const failures = [];
  for (const [entryId, expectedRows] of [
    ["engraving_targeted", ordinary], ["engraving_chaos", ordinary],
    ["engraving_refine", ordinary.filter(row => row.monsterKind !== "NORMAL")],
  ]) {
    const expected = new Set(expectedRows.map(row => row.monsterId));
    const seen = new Set();
    for (const row of drops.filter(item => item.entryId === entryId)) {
      if (!expected.has(row.monsterId)) failures.push(`ENGRAVING_DROP_UNEXPECTED:${entryId}:${row.monsterId}`);
      if (seen.has(row.monsterId)) failures.push(`ENGRAVING_DROP_DUPLICATE:${entryId}:${row.monsterId}`);
      seen.add(row.monsterId);
    }
    for (const id of expected) if (!seen.has(id)) failures.push(`ENGRAVING_DROP_MISSING:${entryId}:${id}`);
  }
  return failures;
}

module.exports = { engravingDropCoverageFailures };
