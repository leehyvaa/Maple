"use strict";

function resolveEngravingSourceBudgetKind(monster) {
  if (monster === null || typeof monster !== "object" || Array.isArray(monster)
    || !["NORMAL", "ELITE", "BOSS"].includes(monster.monsterKind)) {
    throw new TypeError("ENGRAVING_SOURCE_BUDGET_INVALID_MONSTER");
  }
  const source = monster.dropTableId;
  if (source !== undefined && typeof source !== "string") {
    throw new TypeError("ENGRAVING_SOURCE_BUDGET_INVALID_TABLE");
  }
  // Retain the published legacy source budget independently of shared encounter roles.
  // Custom and boss definitions keep the existing intrinsic-kind generation policy.
  if (/^dt_(normal|elite)_/.test(source || "")) {
    const family = /^dt_(normal|elite)_(low|mid|high|top)$/.exec(source);
    if (family === null) throw new TypeError("ENGRAVING_SOURCE_BUDGET_INVALID_FAMILY");
    return family[1].toUpperCase();
  }
  return monster.monsterKind;
}

function engravingDropChances(monster) {
  const kind = resolveEngravingSourceBudgetKind(monster);
  if (kind === "NORMAL") return { targeted: 20, chaos: 50, refine: 0 };
  if (kind === "ELITE") return { targeted: 150, chaos: 300, refine: 50 };
  const gradeOrder = Number(monster.sourceGradeOrder);
  if (gradeOrder >= 4) return { targeted: 1200, chaos: 1750, refine: 750 };
  if (gradeOrder === 3) return { targeted: 800, chaos: 1200, refine: 400 };
  if (gradeOrder === 2) return { targeted: 650, chaos: 1000, refine: 300 };
  return { targeted: 500, chaos: 800, refine: 200 };
}

function engravingDropCoverageFailures(monsters, drops) {
  // Dimensional invaders have their own fragment/crystal rewards (GDD 10 and 14).
  // Include the retired dimensional boss definition retained for saved-run compatibility.
  const ordinary = monsters.filter(row => row.dropTableId !== "dt_dimensional_invasion"
    && !row.monsterId.startsWith("boss_dimensional_"));
  const failures = [];
  for (const [entryId, expectedRows] of [
    ["engraving_targeted", ordinary], ["engraving_chaos", ordinary],
    ["engraving_refine", ordinary.filter(row => resolveEngravingSourceBudgetKind(row) !== "NORMAL")],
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

module.exports = { resolveEngravingSourceBudgetKind, engravingDropChances, engravingDropCoverageFailures };
