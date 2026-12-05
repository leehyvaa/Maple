"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { readCsv, invariant } = require("../dataset_generation_support.cjs");

const SUPPORTED_GRADES = new Map([
  ["LOWER", 1],
  ["INTERMEDIATE", 2],
  ["UPPER", 3],
  ["HIGHEST", 4],
]);

const SUPPORTED_GRAPHS = new Map([
  ["GRAPH_39_LOWER", 39],
  ["GRAPH_49_INTERMEDIATE", 49],
  ["GRAPH_59_UPPER", 59],
]);

// Merged dungeons (2026-10-24) share one ring graph and borrow every content table from their two sources.
const MERGED_GRAPHS = new Map([
  ["GRAPH_73_MERGED", 73],
]);

function themeIndexes(themeRows) {
  const canonical = new Map();
  const aliasToCanonical = new Map();
  for (const row of themeRows) {
    const themeId = row.themeId;
    invariant(themeId && !canonical.has(themeId), `duplicate theme ${themeId}`);
    canonical.set(themeId, row);
    aliasToCanonical.set(themeId, themeId);
    for (const alias of String(row.aliasesCsv || "").split(",").map((part) => part.trim()).filter(Boolean)) {
      invariant(!aliasToCanonical.has(alias), `theme alias ${alias} is ambiguous`);
      aliasToCanonical.set(alias, themeId);
    }
  }
  return { canonical, aliasToCanonical };
}

function assertPositiveInt(value, label) {
  invariant(Number.isInteger(value) && value > 0, `${label} must be a positive integer`);
}

function normalizeDungeon(row, index, themes, localeKeys) {
  const label = `dungeons[${index}]`;
  invariant(row && typeof row === "object", `${label} must be an object`);
  const dungeonId = row.dungeonId;
  invariant(typeof dungeonId === "string" && dungeonId !== "", `${label}.dungeonId is required`);
  assertPositiveInt(row.catalogOrder, `${label}.catalogOrder`);
  assertPositiveInt(row.eventPoolOrder, `${label}.eventPoolOrder`);
  const gradeOrder = SUPPORTED_GRADES.get(row.grade);
  invariant(gradeOrder !== undefined, `${dungeonId} grade ${row.grade} is not a supported grade`);
  invariant(row.gradeOrder === gradeOrder, `${dungeonId} gradeOrder does not match the supported grade`);
  invariant(themes.canonical.has(row.themeId), `${dungeonId} themeId ${row.themeId} is not canonical`);
  invariant(!themes.aliasToCanonical.has(row.themeId) || themes.canonical.has(row.themeId),
    `${dungeonId} themeId must be canonical`);
  invariant(typeof row.displayName === "string" && row.displayName !== "", `${dungeonId} displayName is required`);
  invariant(typeof row.environmentSummary === "string" && row.environmentSummary !== "",
    `${dungeonId} environmentSummary is required`);
  assertPositiveInt(row.recommendedPower, `${dungeonId}.recommendedPower`);
  assertPositiveInt(row.durationMs, `${dungeonId}.durationMs`);
  const graphNodes = SUPPORTED_GRAPHS.get(row.nodeMapId);
  invariant(graphNodes !== undefined, `${dungeonId} nodeMapId ${row.nodeMapId} is not a supported graph`);
  invariant(row.nodeCount === graphNodes, `${dungeonId} nodeCount does not match ${row.nodeMapId}`);
  invariant(row.enabled === true || row.enabled === false, `${dungeonId} enabled must be boolean`);
  invariant(row.dispatchable === undefined || row.dispatchable === true || row.dispatchable === false,
    `${dungeonId} dispatchable must be boolean when present`);
  invariant(typeof row.trapPoolThemeToken === "string" && row.trapPoolThemeToken !== "",
    `${dungeonId} trapPoolThemeToken is required`);
  const tokenCanonical = themes.aliasToCanonical.get(row.trapPoolThemeToken);
  invariant(tokenCanonical === row.themeId,
    `${dungeonId} trapPoolThemeToken ${row.trapPoolThemeToken} does not name its theme`);
  invariant(Array.isArray(row.hiddenBossPool) && row.hiddenBossPool.length > 0,
    `${dungeonId} hiddenBossPool is required`);
  const bosses = row.hiddenBossPool.map((boss, bossIndex) => {
    invariant(boss && typeof boss.monsterId === "string" && boss.monsterId !== "",
      `${dungeonId} hiddenBossPool[${bossIndex}].monsterId is required`);
    assertPositiveInt(boss.weight, `${dungeonId} hiddenBossPool[${bossIndex}].weight`);
    assertPositiveInt(boss.mobility, `${dungeonId} hiddenBossPool[${bossIndex}].mobility`);
    return { monsterId: boss.monsterId, weight: boss.weight, mobility: boss.mobility };
  });
  return {
    dungeonId,
    catalogOrder: row.catalogOrder,
    eventPoolOrder: row.eventPoolOrder,
    grade: row.grade,
    gradeOrder,
    themeId: row.themeId,
    displayName: row.displayName,
    environmentSummary: row.environmentSummary,
    recommendedPower: row.recommendedPower,
    nodeMapId: row.nodeMapId,
    nodeCount: row.nodeCount,
    durationMs: row.durationMs,
    enabled: row.enabled,
    outerSourceDungeonId: "",
    innerSourceDungeonId: "",
    dispatchable: row.dispatchable !== false,
    trapPoolThemeToken: row.trapPoolThemeToken,
    hiddenBossPool: bosses,
  };
}

function normalizeMergedDungeon(row, index, themes, standardById) {
  // A merged row only names its sources: the outer (entry) source sets grade and recommended power, the inner
  // source is one grade higher in the same theme and owns the boss, hidden boss and dimensional invasion.
  const label = `merged[${index}]`;
  invariant(row && typeof row === "object", `${label} must be an object`);
  const dungeonId = row.dungeonId;
  invariant(typeof dungeonId === "string" && dungeonId !== "", `${label}.dungeonId is required`);
  invariant(!standardById.has(dungeonId), `${dungeonId} merged id collides with a standard dungeon`);
  const outer = standardById.get(row.outerSourceDungeonId);
  const inner = standardById.get(row.innerSourceDungeonId);
  invariant(outer !== undefined, `${dungeonId} outerSourceDungeonId ${row.outerSourceDungeonId} is not a standard dungeon`);
  invariant(inner !== undefined, `${dungeonId} innerSourceDungeonId ${row.innerSourceDungeonId} is not a standard dungeon`);
  invariant(outer.themeId === row.themeId && inner.themeId === row.themeId, `${dungeonId} sources must share its theme`);
  invariant(inner.gradeOrder === outer.gradeOrder + 1, `${dungeonId} inner source must be one grade above the outer source`);
  invariant(row.grade === outer.grade && row.gradeOrder === outer.gradeOrder, `${dungeonId} grade must be the outer source's`);
  invariant(typeof row.displayName === "string" && row.displayName !== "", `${dungeonId} displayName is required`);
  invariant(typeof row.environmentSummary === "string" && row.environmentSummary !== "",
    `${dungeonId} environmentSummary is required`);
  assertPositiveInt(row.recommendedPower, `${dungeonId}.recommendedPower`);
  assertPositiveInt(row.durationMs, `${dungeonId}.durationMs`);
  const graphNodes = MERGED_GRAPHS.get(row.nodeMapId);
  invariant(graphNodes !== undefined, `${dungeonId} nodeMapId ${row.nodeMapId} is not a merged graph`);
  invariant(row.nodeCount === graphNodes, `${dungeonId} nodeCount does not match ${row.nodeMapId}`);
  invariant(row.enabled === true || row.enabled === false, `${dungeonId} enabled must be boolean`);
  invariant(row.dispatchable === undefined || row.dispatchable === true || row.dispatchable === false,
    `${dungeonId} dispatchable must be boolean when present`);
  return {
    dungeonId,
    grade: row.grade,
    gradeOrder: row.gradeOrder,
    themeId: row.themeId,
    displayName: row.displayName,
    environmentSummary: row.environmentSummary,
    recommendedPower: row.recommendedPower,
    nodeMapId: row.nodeMapId,
    nodeCount: row.nodeCount,
    durationMs: row.durationMs,
    enabled: row.enabled,
    outerSourceDungeonId: row.outerSourceDungeonId,
    innerSourceDungeonId: row.innerSourceDungeonId,
    dispatchable: row.dispatchable !== false,
  };
}

function normalizeMutationDungeon(row, index, themes) {
  const label = `mutation.dungeons[${index}]`;
  invariant(row && typeof row === "object", `${label} must be an object`);
  const dungeonId = row.dungeonId;
  invariant(typeof dungeonId === "string" && dungeonId.startsWith("DUN_MUT_"), `${label}.dungeonId must start with DUN_MUT_`);
  invariant(row.grade === "MUTATION", `${dungeonId} grade must be MUTATION`);
  invariant(row.gradeOrder === 5, `${dungeonId} gradeOrder must be 5`);
  invariant(themes.canonical.has(row.themeId), `${dungeonId} themeId ${row.themeId} is not canonical`);
  invariant(typeof row.displayName === "string" && row.displayName !== "", `${dungeonId} displayName is required`);
  assertPositiveInt(row.recommendedPower, `${dungeonId}.recommendedPower`);
  const graphNodes = SUPPORTED_GRAPHS.get(row.nodeMapId);
  invariant(graphNodes !== undefined, `${dungeonId} nodeMapId ${row.nodeMapId} is not a supported graph`);
  invariant(row.nodeCount === graphNodes, `${dungeonId} nodeCount does not match ${row.nodeMapId}`);
  assertPositiveInt(row.durationMs, `${dungeonId}.durationMs`);
  assertPositiveInt(row.lifetimeTicks, `${dungeonId}.lifetimeTicks`);
  assertPositiveInt(row.rivalCount, `${dungeonId}.rivalCount`);
  invariant(typeof row.environmentSummary === "string" && row.environmentSummary !== "", `${dungeonId} environmentSummary is required`);
  invariant(row.enabled === true || row.enabled === false, `${dungeonId} enabled must be boolean`);
  return {
    dungeonId,
    grade: row.grade,
    gradeOrder: row.gradeOrder,
    themeId: row.themeId,
    displayName: row.displayName,
    recommendedPower: row.recommendedPower,
    nodeMapId: row.nodeMapId,
    nodeCount: row.nodeCount,
    durationMs: row.durationMs,
    lifetimeTicks: row.lifetimeTicks,
    rivalCount: row.rivalCount,
    environmentSummary: row.environmentSummary,
    enabled: row.enabled,
  };
}

function normalizeMutationCatalog(mutationRaw, themes, standardDungeonIds) {
  if (!mutationRaw) return null;
  invariant(typeof mutationRaw === "object", "mutation must be an object");

  invariant(Array.isArray(mutationRaw.dungeons), "mutation.dungeons must be an array");
  const mutationDungeons = [];
  const mutationDungeonIds = new Set();
  mutationRaw.dungeons.forEach((row, index) => {
    const dungeon = normalizeMutationDungeon(row, index, themes);
    invariant(!mutationDungeonIds.has(dungeon.dungeonId), `duplicate mutation dungeonId ${dungeon.dungeonId}`);
    mutationDungeonIds.add(dungeon.dungeonId);
    mutationDungeons.push(dungeon);
  });

  invariant(Array.isArray(mutationRaw.rotation), "mutation.rotation must be an array");
  const rotations = [];
  const seenRotation = new Set();
  mutationRaw.rotation.forEach((row, index) => {
    const label = `mutation.rotation[${index}]`;
    invariant(Number.isInteger(row.weekday) && row.weekday >= 1 && row.weekday <= 7, `${label}.weekday must be 1..7`);
    invariant(mutationDungeonIds.has(row.dungeonId), `${label} references unknown mutation dungeon ${row.dungeonId}`);
    assertPositiveInt(row.sortOrder, `${label}.sortOrder`);
    const key = `${row.weekday}:${row.dungeonId}`;
    invariant(!seenRotation.has(key), `${label} duplicate weekday rotation for ${key}`);
    seenRotation.add(key);
    rotations.push({
      weekday: row.weekday,
      dungeonId: row.dungeonId,
      sortOrder: row.sortOrder,
    });
  });

  invariant(Array.isArray(mutationRaw.encounterPools), "mutation.encounterPools must be an array");
  const encounterPools = [];
  const seenEncounterPool = new Set();
  mutationRaw.encounterPools.forEach((row, index) => {
    const label = `mutation.encounterPools[${index}]`;
    invariant(mutationDungeonIds.has(row.mutationDungeonId), `${label} unknown mutation dungeon ${row.mutationDungeonId}`);
    invariant(SUPPORTED_GRADES.has(row.monsterTier), `${label} invalid monsterTier ${row.monsterTier}`);
    invariant(standardDungeonIds.has(row.baseDungeonId), `${label} unknown baseDungeonId ${row.baseDungeonId}`);
    const key = `${row.mutationDungeonId}:${row.monsterTier}`;
    invariant(!seenEncounterPool.has(key), `${label} duplicate tier pool for ${key}`);
    seenEncounterPool.add(key);
    encounterPools.push({
      mutationDungeonId: row.mutationDungeonId,
      monsterTier: row.monsterTier,
      baseDungeonId: row.baseDungeonId,
    });
  });

  invariant(Array.isArray(mutationRaw.options), "mutation.options must be an array");
  const options = [];
  const seenOption = new Set();
  const defaultCountByField = new Map();
  mutationRaw.options.forEach((row, index) => {
    const label = `mutation.options[${index}]`;
    invariant(typeof row.fieldId === "string" && row.fieldId !== "", `${label}.fieldId is required`);
    invariant(typeof row.optionKey === "string" && row.optionKey !== "", `${label}.optionKey is required`);
    const key = `${row.fieldId}:${row.optionKey}`;
    invariant(!seenOption.has(key), `${label} duplicate option ${key}`);
    seenOption.add(key);
    invariant(["TEXT", "INTEGER", "BOOLEAN"].includes(row.valueType), `${label}.valueType must be TEXT|INTEGER|BOOLEAN`);
    invariant(Number.isInteger(row.points) && row.points >= 0, `${label}.points must be an integer >= 0`);
    invariant(typeof row.effectValue === "number" && row.effectValue >= 0, `${label}.effectValue must be a number >= 0`);
    invariant(typeof row.label === "string" && row.label !== "", `${label}.label is required`);
    invariant(typeof row.isDefault === "boolean", `${label}.isDefault must be a boolean`);

    if (row.isDefault) {
      defaultCountByField.set(row.fieldId, (defaultCountByField.get(row.fieldId) || 0) + 1);
    } else if (!defaultCountByField.has(row.fieldId)) {
      defaultCountByField.set(row.fieldId, 0);
    }

    options.push({
      fieldId: row.fieldId,
      optionKey: row.optionKey,
      valueType: row.valueType,
      stringValue: row.stringValue || (row.valueType === "TEXT" ? row.optionKey : ""),
      intValue: typeof row.intValue === "number" ? row.intValue : 0,
      boolValue: typeof row.boolValue === "boolean" ? row.boolValue : false,
      points: row.points,
      effectValue: row.effectValue,
      label: row.label,
      isDefault: row.isDefault,
    });
  });

  for (const [fieldId, count] of defaultCountByField) {
    const isBool = options.find((opt) => opt.fieldId === fieldId)?.valueType === "BOOLEAN";
    if (isBool) {
      invariant(count <= 1, `mutation option field ${fieldId} has multiple default options: ${count}`);
    } else {
      invariant(count === 1, `mutation option field ${fieldId} must have exactly one default option, found ${count}`);
    }
  }

  invariant(Array.isArray(mutationRaw.rules), "mutation.rules must be an array");
  const rules = [];
  const seenRule = new Set();
  mutationRaw.rules.forEach((row, index) => {
    const label = `mutation.rules[${index}]`;
    invariant(typeof row.ruleId === "string" && row.ruleId !== "", `${label}.ruleId is required`);
    invariant(!seenRule.has(row.ruleId), `${label} duplicate rule ${row.ruleId}`);
    seenRule.add(row.ruleId);
    invariant(typeof row.unit === "string" && row.unit !== "", `${label}.unit is required`);
    invariant(Number.isInteger(row.intValue), `${label}.intValue must be an integer`);
    rules.push({
      ruleId: row.ruleId,
      unit: row.unit,
      intValue: row.intValue,
    });
  });

  return {
    dungeons: mutationDungeons,
    rotation: rotations,
    encounterPools,
    options,
    rules,
  };
}

function loadLiveDungeonCatalog(filePath, options = {}) {
  const raw = JSON.parse(fs.readFileSync(filePath, "utf8"));
  invariant(raw && (raw.schemaVersion === 1 || raw.schemaVersion === 2) && Array.isArray(raw.dungeons),
    `${filePath} must be { schemaVersion: 1|2, dungeons: [...] }`);
  const themes = themeIndexes(options.themeRows || []);
  invariant(themes.canonical.size > 0, "ContentThemeData is required to normalize dungeon themes");
  const localeKeys = options.localeKeys || null;
  const seenId = new Set();
  const seenCatalog = new Set();
  const seenEvent = new Set();
  const dungeons = raw.dungeons.map((row, index) => {
    const dungeon = normalizeDungeon(row, index, themes, localeKeys);
    invariant(!seenId.has(dungeon.dungeonId), `duplicate dungeonId ${dungeon.dungeonId}`);
    invariant(!seenCatalog.has(dungeon.catalogOrder), `duplicate catalogOrder ${dungeon.catalogOrder}`);
    invariant(!seenEvent.has(dungeon.eventPoolOrder), `duplicate eventPoolOrder ${dungeon.eventPoolOrder}`);
    seenId.add(dungeon.dungeonId);
    seenCatalog.add(dungeon.catalogOrder);
    seenEvent.add(dungeon.eventPoolOrder);
    return dungeon;
  });
  const byCatalog = [...dungeons].sort((left, right) => left.catalogOrder - right.catalogOrder);
  const byEventPool = [...dungeons].sort((left, right) => left.eventPoolOrder - right.eventPoolOrder);
  for (let index = 0; index < byCatalog.length; index += 1) {
    invariant(byCatalog[index].catalogOrder === index + 1, "catalogOrder must be a dense 1..N sequence");
    invariant(byEventPool[index].eventPoolOrder === index + 1, "eventPoolOrder must be a dense 1..N sequence");
  }
  const mutation = normalizeMutationCatalog(raw.mutation, themes, seenId);
  // Merged rows follow the standard rows in DungeonCatalogData; they own no pool, event or trap rows.
  invariant(raw.merged === undefined || Array.isArray(raw.merged), "merged must be an array when present");
  const standardById = new Map(dungeons.map((dungeon) => [dungeon.dungeonId, dungeon]));
  const merged = (raw.merged || []).map((row, index) => {
    const dungeon = normalizeMergedDungeon(row, index, themes, standardById);
    invariant(!seenId.has(dungeon.dungeonId), `duplicate dungeonId ${dungeon.dungeonId}`);
    seenId.add(dungeon.dungeonId);
    return dungeon;
  });
  return { dungeons: byCatalog, eventPoolOrder: byEventPool, merged, catalogRows: [...byCatalog, ...merged], mutation };
}

function themeEventIncluded(event, dungeon) {
  // Both ordinary events and seal A/B belong to the theme, never to a dungeon grade.
  return event.themeId === dungeon.themeId;
}

function catalogRow(dungeon) {
  return {
    dungeonId: dungeon.dungeonId,
    grade: dungeon.grade,
    gradeOrder: dungeon.gradeOrder,
    themeId: dungeon.themeId,
    displayName: dungeon.displayName,
    recommendedPower: dungeon.recommendedPower,
    nodeMapId: dungeon.nodeMapId,
    nodeCount: dungeon.nodeCount,
    durationMs: dungeon.durationMs,
    environmentSummary: dungeon.environmentSummary,
    enabled: dungeon.enabled,
    outerSourceDungeonId: dungeon.outerSourceDungeonId || "",
    innerSourceDungeonId: dungeon.innerSourceDungeonId || "",
    dispatchable: dungeon.dispatchable !== false,
  };
}

function hiddenBossRows(dungeons) {
  const rows = [];
  for (const dungeon of dungeons) {
    for (const boss of dungeon.hiddenBossPool) {
      rows.push({
        dungeonId: dungeon.dungeonId,
        monsterId: boss.monsterId,
        weight: boss.weight,
        mobility: boss.mobility,
      });
    }
  }
  return rows;
}

function extractLiveDungeonCatalog(dataDir) {
  const catalog = readCsv(path.join(dataDir, "DungeonCatalogData.csv"));
  const pools = readCsv(path.join(dataDir, "EventPoolData.csv"));
  const bosses = readCsv(path.join(dataDir, "DungeonHiddenBossPoolData.csv"));
  const themes = readCsv(path.join(dataDir, "ContentThemeData.csv"));
  const locale = readCsv(path.join(dataDir, "LocaleAdventureData.csv"));
  const localeKeys = new Set(locale.rows.map((row) => row.Key));
  const eventOrder = new Map();
  for (const row of pools.rows) {
    if (!eventOrder.has(row.dungeonId)) eventOrder.set(row.dungeonId, eventOrder.size + 1);
  }
  const bossesByDungeon = new Map();
  for (const row of bosses.rows) {
    if (!bossesByDungeon.has(row.dungeonId)) bossesByDungeon.set(row.dungeonId, []);
    bossesByDungeon.get(row.dungeonId).push({
      monsterId: row.monsterId,
      weight: Number(row.weight),
      mobility: Number(row.mobility),
    });
  }
    const dungeons = catalog.rows.filter((row) => (row.innerSourceDungeonId || "") === "").map((row, index) => {
    const dungeonId = row.dungeonId;
    const themeId = row.themeId;
    // Shipped trap pools use the canonical theme id, except CANYON whose pool token is the
    // ContentThemeData alias UNDERWATER. That token is stored explicitly so later readers
    // do not infer it from the dungeon id.
    const trapPoolThemeToken = themeId === "CANYON" ? "UNDERWATER" : themeId;
    const lowered = themeId.toLowerCase();
    return {
      dungeonId,
      catalogOrder: index + 1,
      eventPoolOrder: eventOrder.get(dungeonId),
      grade: row.grade,
      gradeOrder: Number(row.gradeOrder),
      themeId,
      displayName: row.displayName,
      environmentSummary: row.environmentSummary,
      recommendedPower: Number(row.recommendedPower),
      nodeMapId: row.nodeMapId,
      nodeCount: Number(row.nodeCount),
      durationMs: Number(row.durationMs),
      enabled: row.enabled === "true",
      ...(row.dispatchable === "false" ? { dispatchable: false } : {}),
      trapPoolThemeToken,
      hiddenBossPool: bossesByDungeon.get(dungeonId) || [],
    };
  });
  const merged = catalog.rows.filter((row) => (row.innerSourceDungeonId || "") !== "").map((row) => ({
    dungeonId: row.dungeonId,
    grade: row.grade,
    gradeOrder: Number(row.gradeOrder),
    themeId: row.themeId,
    displayName: row.displayName,
    environmentSummary: row.environmentSummary,
    recommendedPower: Number(row.recommendedPower),
    nodeMapId: row.nodeMapId,
    nodeCount: Number(row.nodeCount),
    durationMs: Number(row.durationMs),
    enabled: row.enabled === "true",
    outerSourceDungeonId: row.outerSourceDungeonId,
    innerSourceDungeonId: row.innerSourceDungeonId,
    ...(row.dispatchable === "false" ? { dispatchable: false } : {}),
  }));
  return {
    schemaVersion: 1,
    dungeons,
    merged,
    themeRows: themes.rows,
    localeKeys,
  };
}

module.exports = {
  SUPPORTED_GRADES,
  SUPPORTED_GRAPHS,
  MERGED_GRAPHS,
  loadLiveDungeonCatalog,
  extractLiveDungeonCatalog,
  catalogRow,
  hiddenBossRows,
  themeEventIncluded,
};
