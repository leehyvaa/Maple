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
  const keys = row.hiddenSealLocaleKeys;
  invariant(keys && typeof keys.A === "string" && keys.A !== "" && typeof keys.B === "string" && keys.B !== "",
    `${dungeonId} hiddenSealLocaleKeys A/B are required`);
  if (localeKeys) {
    invariant(localeKeys.has(keys.A), `${dungeonId} missing locale ${keys.A}`);
    invariant(localeKeys.has(keys.B), `${dungeonId} missing locale ${keys.B}`);
  }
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
    trapPoolThemeToken: row.trapPoolThemeToken,
    hiddenBossPool: bosses,
    hiddenSealLocaleKeys: { A: keys.A, B: keys.B },
  };
}

function loadLiveDungeonCatalog(filePath, options = {}) {
  const raw = JSON.parse(fs.readFileSync(filePath, "utf8"));
  invariant(raw && raw.schemaVersion === 1 && Array.isArray(raw.dungeons),
    `${filePath} must be { schemaVersion: 1, dungeons: [...] }`);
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
  return { dungeons: byCatalog, eventPoolOrder: byEventPool };
}

function themeEventIncluded(event, dungeon) {
  if (event.themeId !== dungeon.themeId) return false;
  if (event.hiddenBossTriggerId == null || event.hiddenBossTriggerId === "") return true;
  return event.ownerDungeonId === dungeon.dungeonId;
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
    const dungeons = catalog.rows.map((row, index) => {
    const dungeonId = row.dungeonId;
    const themeId = row.themeId;
    // Shipped trap pools use the canonical theme id, except CANYON whose pool token is the
    // ContentThemeData alias UNDERWATER. That token is stored explicitly so later readers
    // do not infer it from the dungeon id.
    const trapPoolThemeToken = themeId === "CANYON" ? "UNDERWATER" : themeId;
    const lowered = dungeonId.toLowerCase();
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
      trapPoolThemeToken,
      hiddenBossPool: bossesByDungeon.get(dungeonId) || [],
      hiddenSealLocaleKeys: {
        A: `event.hidden_seal.${lowered}.a`,
        B: `event.hidden_seal.${lowered}.b`,
      },
    };
  });
  return {
    schemaVersion: 1,
    dungeons,
    themeRows: themes.rows,
    localeKeys,
  };
}

module.exports = {
  SUPPORTED_GRADES,
  SUPPORTED_GRAPHS,
  loadLiveDungeonCatalog,
  extractLiveDungeonCatalog,
  catalogRow,
  hiddenBossRows,
  themeEventIncluded,
};
