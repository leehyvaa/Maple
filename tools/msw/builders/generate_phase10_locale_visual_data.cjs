"use strict";

const path = require("node:path");
const {
  invariant,
  readCsv,
  serializeCsv,
  existingTextFormat,
  expectHeaders,
  indexBy,
  readManifest,
  requireMinimum,
  parseGenerationArgs,
  finalizeOutputs,
} = require("./dataset_generation_support.cjs");
const { loadLocaleCatalog } = require("../lib/locale_catalog.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const DATA_DIR = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const PLAIN_RUID = /^[0-9a-f]{32}$/;

const HEADERS = Object.freeze({
  SkillCatalogData: ["sortOrder", "skillId", "legacyAlias", "skillClass", "displayName", "grade", "kind", "targetSelector", "cooldownSec", "targetConditionJson", "targetParamsJson", "triggerJson", "tagsJson", "requirementsJson", "effectsJson", "enabled"],
  SkillAliasData: ["alias", "skillId", "skillClass", "enabled"],
  // reachMilliOverride was added to the CSV by the maple flat-combat migration and is consumed by
  // EquipmentCatalogLogic + weapon_reach_alignment.cjs, but this list was never updated. Because
  // audit_phase10_data.cjs is not wired into audit_release.cjs, the resulting hard failure stayed
  // invisible. Column order matters: expectHeaders compares the array, not a set.
  EquipmentCatalogData: ["sortOrder", "templateId", "legacyAlias", "slot", "displayName", "level", "powerScore", "damageType", "element", "elementRatio", "attack", "attackIntervalSec", "range", "criticalRate", "physicalReduction", "magicReduction", "elementResistJson", "optionsJson", "enabled", "reachMilliOverride", "dropEnabled", "rangeBonusCells", "sourceItemId"],
  MonsterFullData: ["monsterId", "displayName", "sourceGrade", "sourceGradeOrder", "themeId", "monsterKind", "hp", "attack", "damageType", "attackIntervalMs", "physicalReductionBp", "magicReductionBp", "dodgeBp", "elementDefenseJson", "basicAttackJson", "patternsJson", "dropTableId", "localeKey", "experienceLOW", "experienceMID", "experienceHIGH", "experienceTOP"],
  EventData: ["eventId", "displayName", "poolKind", "themeId", "weight", "localeKey", "hiddenBossTriggerId", "notificationLocaleKey", "promptLocaleKey"],
  EventChoiceData: ["choiceId", "eventId", "actionId", "displayName", "sortOrder", "nature", "stat", "basis", "aggregation", "difficulty", "majorFailEnabled", "costJson", "successJson", "failureJson", "majorFailureJson", "localeKey"],
  ContentLocaleKeys: ["localeKey"],
  LocaleData: ["Key", "Source", "Note", "ko", "en"],
  SkillVisualData: ["skillId", "legacyAlias", "stateKey", "bodyActionStateName", "coreActionCandidate", "effectRuid", "projectileRuid", "rendererContract"],
  MonsterVisualData: ["monsterId", "standRuid", "moveRuid", "hitRuid", "dieRuid", "authoredFacing", "rendererContract", "localeKey", "modelId", "attackSfxRuid", "damageSfxRuid", "dieSfxRuid"],
  AvatarVisualData: ["templateId", "bodyRuid", "hairRuid", "faceRuid", "coatRuid", "pantsRuid", "longcoatRuid", "shoesRuid"],
  EquipmentVisualData: ["templateId", "legacyAlias", "avatarItemRuid", "avatarSlot", "iconImageRuid", "rendererContract", "equipmentLevel"],
  StarterRosterData: ["sortOrder", "characterId", "templateId", "scoutTemplateId", "uniqueSkillId", "roleTag", "attackType", "scoutPolicyTagsCsv", "squadId", "isActive"],
  BalanceTargetData: ["metricId", "minValue", "maxValue", "unit", "adjustmentPriority", "hardGate"],
});

const OUTPUT_NAMES = [
  "ContentLocaleKeys",
  "SkillVisualData",
  "MonsterVisualData",
  "AvatarVisualData",
  "EquipmentVisualData",
];

const ALLOWED_AVATAR_SLOTS = new Set([
  "BODY", "CAP", "CAPE", "COAT", "EAR_ACCESSORY", "EYE_ACCESSORY", "FACE_ACCESSORY", "FACE", "GLOVE",
  "HAIR", "LONGCOAT", "ONE_HANDED_WEAPON", "PANTS", "SHOES", "SUB_WEAPON", "TWO_HANDED_WEAPON",
]);

function loadTable(name) {
  const table = readCsv(path.join(DATA_DIR, `${name}.csv`));
  expectHeaders(table, HEADERS[name], name);
  return table;
}

function assertPlainRuid(value, label) {
  invariant(PLAIN_RUID.test(value || ""), `${label}: expected a lowercase 32-character RUID`);
}

function sortedByOrder(rows, label) {
  return rows.map((row) => {
    const order = Number(row.sortOrder);
    invariant(Number.isInteger(order) && order > 0, `${label}: invalid sortOrder ${row.sortOrder}`);
    return row;
  });
}

// Derived visual tables must not inherit the physical row order of their source table.
// SkillCatalogData scopes sortOrder per skillClass (SLOT 1..39, UNIQUE 1..18), so a global sort is
// wrong; the canonical order is "each class in its declared sequence, classes in first-appearance
// order". The flat-combat migration appended skill_guardian_challenge (SLOT sortOrder 39) to the end
// of the file, past the UNIQUE block, which made the generated SkillVisualData order disagree with
// the committed file by one row. Deriving order from the declared columns removes that coupling.
function orderedByClassAndOrder(rows, classKey, label) {
  const classSequence = [];
  const seenPerClass = new Map();
  const decorated = rows.map((row, index) => {
    const className = row[classKey] || "";
    invariant(className !== "", `${label}: row ${index + 2} has an empty ${classKey}`);
    if (!seenPerClass.has(className)) {
      seenPerClass.set(className, new Set());
      classSequence.push(className);
    }
    const order = Number(row.sortOrder);
    const seen = seenPerClass.get(className);
    invariant(!seen.has(order), `${label}: duplicate sortOrder ${order} within ${className}`);
    seen.add(order);
    return { row, classRank: 0, order };
  });
  const rankByClass = new Map(classSequence.map((name, rank) => [name, rank]));
  for (const entry of decorated) entry.classRank = rankByClass.get(entry.row[classKey]);
  decorated.sort((left, right) => (left.classRank - right.classRank) || (left.order - right.order));
  return decorated.map((entry) => entry.row);
}

function assertExactCoverage(definitions, definitionKey, mappings, mappingKey, label) {
  const definitionIds = new Set(definitions.map((row) => row[definitionKey]));
  const mappingIds = new Set(mappings.map((row) => row[mappingKey]));
  for (const id of definitionIds) invariant(mappingIds.has(id), `${label}: missing mapping for ${id}`);
  for (const id of mappingIds) invariant(definitionIds.has(id), `${label}: orphan mapping ${id}`);
}

function validateAliasOwnership(rows, idKey, label, requiresAlias = () => true) {
  const aliases = new Set();
  for (const row of rows) {
    if (row.legacyAlias === "") {
      invariant(!requiresAlias(row), `${label}: ${row[idKey]} has no legacyAlias`);
      continue;
    }
    invariant(!aliases.has(row.legacyAlias), `${label}: duplicate legacyAlias ${row.legacyAlias}`);
    aliases.add(row.legacyAlias);
  }
}

function validateAvatarRows(rows, starterRows) {
  const avatars = indexBy(rows, "templateId", "AvatarVisualData");
  for (const row of rows) {
    for (const column of ["bodyRuid", "hairRuid", "faceRuid", "shoesRuid"]) {
      assertPlainRuid(row[column], `AvatarVisualData ${row.templateId}.${column}`);
    }
    for (const column of ["coatRuid", "pantsRuid", "longcoatRuid"]) {
      if (row[column] !== "") assertPlainRuid(row[column], `AvatarVisualData ${row.templateId}.${column}`);
    }
    const longcoat = row.longcoatRuid !== "";
    invariant(longcoat ? row.coatRuid === "" && row.pantsRuid === "" : row.coatRuid !== "" && row.pantsRuid !== "",
      `AvatarVisualData ${row.templateId}: outfit occupancy is invalid`);
    invariant(row.oneHandWeaponRuid === undefined && row.twoHandWeaponRuid === undefined
      && row.attackCoreAction === undefined,
      `AvatarVisualData ${row.templateId}: legacy weapon/attack columns must stay removed`);
  }
  for (const starter of starterRows) {
    invariant(avatars.has(starter.scoutTemplateId),
      `StarterRosterData ${starter.scoutTemplateId}: fallback avatar visual is missing`);
  }
}

function serializeForLive(name, rows) {
  const filePath = path.join(DATA_DIR, `${name}.csv`);
  return serializeCsv(HEADERS[name], rows, existingTextFormat(filePath));
}

function buildCanonicalPhase10Plan() {
  const manifest = readManifest(DATA_DIR);
  const tables = Object.fromEntries(Object.keys(HEADERS)
    .filter((name) => name !== "LocaleData")
    .map((name) => [name, loadTable(name)]));
  const localeCatalog = loadLocaleCatalog(DATA_DIR, { rootDir: ROOT, strict: true });
  tables.LocaleData = { rows: localeCatalog.rows, source: "LocaleCatalog" };
  for (const [name, table] of Object.entries(tables)) {
    if (manifest.has(name)) requireMinimum(manifest, name, table.rows);
  }

  const skills = orderedByClassAndOrder(
    sortedByOrder(tables.SkillCatalogData.rows, "SkillCatalogData"),
    "skillClass",
    "SkillCatalogData",
  );
  const equipment = sortedByOrder(tables.EquipmentCatalogData.rows, "EquipmentCatalogData");
  indexBy(skills, "skillId", "SkillCatalogData");
  indexBy(equipment, "templateId", "EquipmentCatalogData");
  validateAliasOwnership(skills, "skillId", "SkillCatalogData", (row) => row.skillClass === "SLOT");
  validateAliasOwnership(equipment, "templateId", "EquipmentCatalogData");
  const skillById = indexBy(skills, "skillId", "SkillCatalogData");
  const aliasesBySkill = new Map(skills.map((row) => [row.skillId, new Set()]));
  const aliasOwners = new Map();
  for (const skill of skills) {
    if (skill.legacyAlias === "") continue;
    aliasesBySkill.get(skill.skillId).add(skill.legacyAlias);
    aliasOwners.set(skill.legacyAlias, skill.skillId);
  }
  const skillAliasRows = tables.SkillAliasData.rows.filter((row) => row.enabled === "true");
  indexBy(skillAliasRows, "alias", "SkillAliasData");
  for (const row of skillAliasRows) {
    const definition = skillById.get(row.skillId);
    invariant(definition, `SkillAliasData ${row.alias}: missing canonical skill ${row.skillId}`);
    invariant(row.skillClass === definition.skillClass,
      `SkillAliasData ${row.alias}: skillClass drift for ${row.skillId}`);
    invariant(!aliasOwners.has(row.alias) || aliasOwners.get(row.alias) === row.skillId,
      `SkillAliasData ${row.alias}: alias is owned by both ${aliasOwners.get(row.alias)} and ${row.skillId}`);
    aliasOwners.set(row.alias, row.skillId);
    aliasesBySkill.get(row.skillId).add(row.alias);
  }
  for (const skill of skills) {
    invariant(aliasesBySkill.get(skill.skillId).size > 0,
      `canonical skill ${skill.skillId}: no persisted compatibility alias is registered`);
  }

  const localeRows = tables.LocaleData.rows;
  const localeByKey = indexBy(localeRows, "Key", "LocaleData");
  const localeContract = indexBy(tables.ContentLocaleKeys.rows, "localeKey", "ContentLocaleKeys");
  for (const key of localeByKey.keys()) invariant(localeContract.has(key), `ContentLocaleKeys: missing ${key}`);
  for (const key of localeContract.keys()) invariant(localeByKey.has(key), `ContentLocaleKeys: orphan ${key}`);
  for (const source of [tables.MonsterFullData, tables.EventData, tables.EventChoiceData]) {
    for (const row of source.rows) {
      invariant(row.localeKey !== "" && localeByKey.has(row.localeKey), `${source.source}: missing locale ${row.localeKey}`);
    }
  }

  const skillVisualById = indexBy(tables.SkillVisualData.rows, "skillId", "SkillVisualData");
  const skillVisualRows = skills.map((skill) => {
    const row = skillVisualById.get(skill.skillId);
    invariant(row, `SkillVisualData: missing ${skill.skillId}`);
    invariant(aliasesBySkill.get(skill.skillId).has(row.legacyAlias),
      `SkillVisualData ${skill.skillId}: legacyAlias drift`);
    invariant(row.stateKey !== "" && row.bodyActionStateName !== "" && row.coreActionCandidate !== "",
      `SkillVisualData ${skill.skillId}: avatar action layers are incomplete`);
    assertPlainRuid(row.effectRuid, `SkillVisualData ${skill.skillId}.effectRuid`);
    assertPlainRuid(row.projectileRuid, `SkillVisualData ${skill.skillId}.projectileRuid`);
    invariant(row.rendererContract === "PLAIN_RUID", `SkillVisualData ${skill.skillId}: rendererContract must be PLAIN_RUID`);
    return row;
  });
  assertExactCoverage(skills, "skillId", tables.SkillVisualData.rows, "skillId", "SkillVisualData");

  const monsterRows = tables.MonsterFullData.rows;
  const monsterVisualById = indexBy(tables.MonsterVisualData.rows, "monsterId", "MonsterVisualData");
  const monsterVisualRows = monsterRows.map((monster) => {
    const row = monsterVisualById.get(monster.monsterId);
    invariant(row, `MonsterVisualData: missing ${monster.monsterId}`);
    for (const column of ["standRuid", "moveRuid", "hitRuid", "dieRuid"]) {
      assertPlainRuid(row[column], `MonsterVisualData ${monster.monsterId}.${column}`);
    }
    invariant(row.authoredFacing === "LEFT" || row.authoredFacing === "RIGHT",
      `MonsterVisualData ${monster.monsterId}: authoredFacing must be LEFT or RIGHT`);
    invariant(row.rendererContract === "ANIMATIONCLIP_DIRECT",
      `MonsterVisualData ${monster.monsterId}: rendererContract must be ANIMATIONCLIP_DIRECT`);
    invariant(row.localeKey === monster.localeKey, `MonsterVisualData ${monster.monsterId}: localeKey drift`);
    invariant(/^mob\/\d+\.img$/.test(row.modelId),
      `MonsterVisualData ${monster.monsterId}: invalid modelId ${row.modelId}`);
    for (const column of ["attackSfxRuid", "damageSfxRuid", "dieSfxRuid"]) {
      if (row[column] !== "") {
        assertPlainRuid(row[column], `MonsterVisualData ${monster.monsterId}.${column}`);
      }
    }
    return row;
  });
  assertExactCoverage(monsterRows, "monsterId", tables.MonsterVisualData.rows, "monsterId", "MonsterVisualData");

  validateAvatarRows(tables.AvatarVisualData.rows, tables.StarterRosterData.rows);

  const equipmentVisualById = indexBy(tables.EquipmentVisualData.rows, "templateId", "EquipmentVisualData");
  const weaponRuids = new Set();
  const equipmentVisualRows = equipment.map((definition) => {
    const row = equipmentVisualById.get(definition.templateId);
    invariant(row, `EquipmentVisualData: missing ${definition.templateId}`);
    invariant(row.legacyAlias === definition.legacyAlias,
      `EquipmentVisualData ${definition.templateId}: legacyAlias drift`);
    invariant(Number(row.equipmentLevel) === Number(definition.level),
      `EquipmentVisualData ${definition.templateId}: equipmentLevel drift`);
    assertPlainRuid(row.avatarItemRuid, `EquipmentVisualData ${definition.templateId}.avatarItemRuid`);
    invariant(ALLOWED_AVATAR_SLOTS.has(row.avatarSlot),
      `EquipmentVisualData ${definition.templateId}: invalid avatarSlot ${row.avatarSlot}`);
    invariant(row.iconImageRuid === `thumbnail://${row.avatarItemRuid}`,
      `EquipmentVisualData ${definition.templateId}: iconImageRuid must thumbnail the avatar item`);
    invariant(row.rendererContract === "EQUIP_AND_ICON" || row.rendererContract === "ICON_ONLY",
      `EquipmentVisualData ${definition.templateId}: invalid rendererContract ${row.rendererContract}`);
    const isWeapon = row.avatarSlot === "ONE_HANDED_WEAPON" || row.avatarSlot === "TWO_HANDED_WEAPON";
    if (isWeapon) {
      invariant(row.rendererContract === "EQUIP_AND_ICON",
        `EquipmentVisualData ${definition.templateId}: weapons require EQUIP_AND_ICON`);
      invariant(!weaponRuids.has(row.avatarItemRuid),
        `EquipmentVisualData ${definition.templateId}: unintended weapon avatarItemRuid duplicate`);
      weaponRuids.add(row.avatarItemRuid);
    }
    return row;
  });
  assertExactCoverage(equipment, "templateId", tables.EquipmentVisualData.rows, "templateId", "EquipmentVisualData");

  const balanceIds = indexBy(tables.BalanceTargetData.rows, "metricId", "BalanceTargetData");
  for (const metricId of ["START_SAFE_COMPLETION", "SAFE_PATH_BREAKDOWN", "LOW_BOSS_LV1_WIN", "LOW_BOSS_LV45_WIN", "SAME_LEVEL_BASIC_DPS_SPREAD", "DAILY_NORMAL_REWARD_RUNS"]) {
    invariant(balanceIds.has(metricId), `BalanceTargetData: missing ${metricId}`);
  }

  const outputRows = {
    LocaleData: localeRows,
    ContentLocaleKeys: [...localeRows]
      .sort((left, right) => left.Key.localeCompare(right.Key, "en"))
      .map((row) => ({ localeKey: row.Key })),
    SkillVisualData: skillVisualRows,
    MonsterVisualData: monsterVisualRows,
    AvatarVisualData: tables.AvatarVisualData.rows,
    EquipmentVisualData: equipmentVisualRows,
  };
  const outputs = new Map(OUTPUT_NAMES.map((name) => [
    `${name}.csv`,
    serializeForLive(name, outputRows[name]),
  ]));
  return {
    outputs,
    counts: Object.fromEntries(Object.entries(outputRows).map(([name, rows]) => [name, rows.length])),
  };
}

function main() {
  const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: DATA_DIR });
  const plan = buildCanonicalPhase10Plan();
  const generation = finalizeOutputs({
    liveDir: DATA_DIR,
    outputs: plan.outputs,
    mode,
    label: "phase10-locale-visual",
  });
  console.log(JSON.stringify({ ok: true, counts: plan.counts, generation }, null, 2));
}

if (require.main === module) {
  try {
    main();
  } catch (error) {
    console.error(JSON.stringify({ ok: false, error: error.message }, null, 2));
    process.exitCode = 1;
  }
}

module.exports = { buildCanonicalPhase10Plan };
