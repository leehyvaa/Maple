"use strict";

const fs = require("node:fs");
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

const ROOT = path.resolve(__dirname, "../..");
const DATA_DIR = path.join(ROOT, "RootDesk/MyDesk/Data/M2");
const PLAIN_RUID = /^[0-9a-f]{32}$/;

const HEADERS = Object.freeze({
  M2SkillCatalogData: ["sortOrder", "skillId", "legacyAlias", "skillClass", "displayName", "grade", "kind", "targetSelector", "cooldownSec", "targetConditionJson", "targetParamsJson", "triggerJson", "tagsJson", "requirementsJson", "effectsJson", "enabled"],
  M2SkillAliasData: ["alias", "skillId", "skillClass", "enabled"],
  M2EquipmentCatalogData: ["sortOrder", "templateId", "legacyAlias", "slot", "displayName", "level", "powerScore", "damageType", "element", "elementRatio", "attack", "attackIntervalSec", "range", "criticalRate", "physicalReduction", "magicReduction", "elementResistJson", "optionsJson", "enabled"],
  M2MonsterFullData: ["monsterId", "displayName", "sourceGrade", "sourceGradeOrder", "themeId", "monsterKind", "hp", "attack", "damageType", "attackIntervalMs", "physicalReductionBp", "magicReductionBp", "dodgeBp", "elementDefenseJson", "basicAttackJson", "patternsJson", "dropTableId", "localeKey"],
  M2EventData: ["eventId", "displayName", "poolKind", "themeId", "weight", "localeKey"],
  M2EventChoiceData: ["choiceId", "eventId", "actionId", "displayName", "sortOrder", "nature", "stat", "basis", "aggregation", "difficulty", "majorFailEnabled", "costJson", "successJson", "failureJson", "majorFailureJson", "localeKey"],
  M2ContentLocaleKeys: ["localeKey"],
  M2LocaleData: ["Key", "Source", "Note", "ko", "en"],
  M2SkillVisualData: ["skillId", "legacyAlias", "stateKey", "bodyActionStateName", "coreActionCandidate", "effectRuid", "projectileRuid", "rendererContract"],
  M2MonsterVisualData: ["monsterId", "standRuid", "moveRuid", "hitRuid", "dieRuid", "authoredFacing", "rendererContract", "localeKey"],
  M2AvatarVisualData: ["templateId", "bodyRuid", "hairRuid", "faceRuid", "coatRuid", "pantsRuid", "longcoatRuid", "shoesRuid", "oneHandWeaponRuid", "twoHandWeaponRuid", "attackCoreAction"],
  M2EquipmentVisualData: ["templateId", "legacyAlias", "avatarItemRuid", "avatarSlot", "iconImageRuid", "rendererContract"],
  M2StarterRosterData: ["sortOrder", "characterId", "templateId", "scoutTemplateId", "uniqueSkillId", "roleTag", "attackType", "scoutPolicyTagsCsv", "squadId", "isActive"],
  M2BalanceTargetData: ["metricId", "minValue", "maxValue", "unit", "adjustmentPriority", "hardGate"],
});

const OUTPUT_NAMES = [
  "M2LocaleData",
  "M2ContentLocaleKeys",
  "M2SkillVisualData",
  "M2MonsterVisualData",
  "M2AvatarVisualData",
  "M2EquipmentVisualData",
];

const ALLOWED_AVATAR_SLOTS = new Set([
  "BODY", "CAP", "CAPE", "COAT", "EYE_ACCESSORY", "FACE_ACCESSORY", "FACE", "GLOVE",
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
  const avatars = indexBy(rows, "templateId", "M2AvatarVisualData");
  for (const row of rows) {
    for (const column of ["bodyRuid", "hairRuid", "faceRuid", "shoesRuid"]) {
      assertPlainRuid(row[column], `M2AvatarVisualData ${row.templateId}.${column}`);
    }
    for (const column of ["coatRuid", "pantsRuid", "longcoatRuid"]) {
      if (row[column] !== "") assertPlainRuid(row[column], `M2AvatarVisualData ${row.templateId}.${column}`);
    }
    const longcoat = row.longcoatRuid !== "";
    invariant(longcoat ? row.coatRuid === "" && row.pantsRuid === "" : row.coatRuid !== "" && row.pantsRuid !== "",
      `M2AvatarVisualData ${row.templateId}: outfit occupancy is invalid`);
    const weaponCount = Number(row.oneHandWeaponRuid !== "") + Number(row.twoHandWeaponRuid !== "");
    invariant(weaponCount === 1, `M2AvatarVisualData ${row.templateId}: exactly one fallback weapon is required`);
    if (row.oneHandWeaponRuid !== "") assertPlainRuid(row.oneHandWeaponRuid, `${row.templateId}.oneHandWeaponRuid`);
    if (row.twoHandWeaponRuid !== "") assertPlainRuid(row.twoHandWeaponRuid, `${row.templateId}.twoHandWeaponRuid`);
    invariant(row.attackCoreAction !== "", `M2AvatarVisualData ${row.templateId}: attackCoreAction is required`);
  }
  for (const starter of starterRows) {
    invariant(avatars.has(starter.scoutTemplateId),
      `M2StarterRosterData ${starter.scoutTemplateId}: fallback avatar visual is missing`);
  }
}

function serializeForLive(name, rows) {
  const filePath = path.join(DATA_DIR, `${name}.csv`);
  return serializeCsv(HEADERS[name], rows, existingTextFormat(filePath));
}

function buildCanonicalPhase10Plan() {
  const manifest = readManifest(DATA_DIR);
  const tables = Object.fromEntries(Object.keys(HEADERS).map((name) => [name, loadTable(name)]));
  for (const [name, table] of Object.entries(tables)) {
    if (manifest.has(name)) requireMinimum(manifest, name, table.rows);
  }

  const skills = sortedByOrder(tables.M2SkillCatalogData.rows, "M2SkillCatalogData");
  const equipment = sortedByOrder(tables.M2EquipmentCatalogData.rows, "M2EquipmentCatalogData");
  indexBy(skills, "skillId", "M2SkillCatalogData");
  indexBy(equipment, "templateId", "M2EquipmentCatalogData");
  validateAliasOwnership(skills, "skillId", "M2SkillCatalogData", (row) => row.skillClass === "SLOT");
  validateAliasOwnership(equipment, "templateId", "M2EquipmentCatalogData");
  const skillById = indexBy(skills, "skillId", "M2SkillCatalogData");
  const aliasesBySkill = new Map(skills.map((row) => [row.skillId, new Set()]));
  const aliasOwners = new Map();
  for (const skill of skills) {
    if (skill.legacyAlias === "") continue;
    aliasesBySkill.get(skill.skillId).add(skill.legacyAlias);
    aliasOwners.set(skill.legacyAlias, skill.skillId);
  }
  const skillAliasRows = tables.M2SkillAliasData.rows.filter((row) => row.enabled === "true");
  indexBy(skillAliasRows, "alias", "M2SkillAliasData");
  for (const row of skillAliasRows) {
    const definition = skillById.get(row.skillId);
    invariant(definition, `M2SkillAliasData ${row.alias}: missing canonical skill ${row.skillId}`);
    invariant(row.skillClass === definition.skillClass,
      `M2SkillAliasData ${row.alias}: skillClass drift for ${row.skillId}`);
    invariant(!aliasOwners.has(row.alias) || aliasOwners.get(row.alias) === row.skillId,
      `M2SkillAliasData ${row.alias}: alias is owned by both ${aliasOwners.get(row.alias)} and ${row.skillId}`);
    aliasOwners.set(row.alias, row.skillId);
    aliasesBySkill.get(row.skillId).add(row.alias);
  }
  for (const skill of skills) {
    invariant(aliasesBySkill.get(skill.skillId).size > 0,
      `canonical skill ${skill.skillId}: no persisted compatibility alias is registered`);
  }

  const localeRows = tables.M2LocaleData.rows;
  const localeByKey = indexBy(localeRows, "Key", "M2LocaleData");
  const localeContract = indexBy(tables.M2ContentLocaleKeys.rows, "localeKey", "M2ContentLocaleKeys");
  for (const key of localeByKey.keys()) invariant(localeContract.has(key), `M2ContentLocaleKeys: missing ${key}`);
  for (const key of localeContract.keys()) invariant(localeByKey.has(key), `M2ContentLocaleKeys: orphan ${key}`);
  for (const source of [tables.M2MonsterFullData, tables.M2EventData, tables.M2EventChoiceData]) {
    for (const row of source.rows) {
      invariant(row.localeKey !== "" && localeByKey.has(row.localeKey), `${source.source}: missing locale ${row.localeKey}`);
    }
  }

  const skillVisualById = indexBy(tables.M2SkillVisualData.rows, "skillId", "M2SkillVisualData");
  const skillVisualRows = skills.map((skill) => {
    const row = skillVisualById.get(skill.skillId);
    invariant(row, `M2SkillVisualData: missing ${skill.skillId}`);
    invariant(aliasesBySkill.get(skill.skillId).has(row.legacyAlias),
      `M2SkillVisualData ${skill.skillId}: legacyAlias drift`);
    invariant(row.stateKey !== "" && row.bodyActionStateName !== "" && row.coreActionCandidate !== "",
      `M2SkillVisualData ${skill.skillId}: avatar action layers are incomplete`);
    assertPlainRuid(row.effectRuid, `M2SkillVisualData ${skill.skillId}.effectRuid`);
    assertPlainRuid(row.projectileRuid, `M2SkillVisualData ${skill.skillId}.projectileRuid`);
    invariant(row.rendererContract === "PLAIN_RUID", `M2SkillVisualData ${skill.skillId}: rendererContract must be PLAIN_RUID`);
    return row;
  });
  assertExactCoverage(skills, "skillId", tables.M2SkillVisualData.rows, "skillId", "M2SkillVisualData");

  const monsterRows = tables.M2MonsterFullData.rows;
  const monsterVisualById = indexBy(tables.M2MonsterVisualData.rows, "monsterId", "M2MonsterVisualData");
  const monsterVisualRows = monsterRows.map((monster) => {
    const row = monsterVisualById.get(monster.monsterId);
    invariant(row, `M2MonsterVisualData: missing ${monster.monsterId}`);
    for (const column of ["standRuid", "moveRuid", "hitRuid", "dieRuid"]) {
      assertPlainRuid(row[column], `M2MonsterVisualData ${monster.monsterId}.${column}`);
    }
    invariant(row.authoredFacing === "LEFT" || row.authoredFacing === "RIGHT",
      `M2MonsterVisualData ${monster.monsterId}: authoredFacing must be LEFT or RIGHT`);
    invariant(row.rendererContract === "ANIMATIONCLIP_DIRECT",
      `M2MonsterVisualData ${monster.monsterId}: rendererContract must be ANIMATIONCLIP_DIRECT`);
    invariant(row.localeKey === monster.localeKey, `M2MonsterVisualData ${monster.monsterId}: localeKey drift`);
    return row;
  });
  assertExactCoverage(monsterRows, "monsterId", tables.M2MonsterVisualData.rows, "monsterId", "M2MonsterVisualData");

  validateAvatarRows(tables.M2AvatarVisualData.rows, tables.M2StarterRosterData.rows);

  const equipmentVisualById = indexBy(tables.M2EquipmentVisualData.rows, "templateId", "M2EquipmentVisualData");
  const equipmentVisualRows = equipment.map((definition) => {
    const row = equipmentVisualById.get(definition.templateId);
    invariant(row, `M2EquipmentVisualData: missing ${definition.templateId}`);
    invariant(row.legacyAlias === definition.legacyAlias,
      `M2EquipmentVisualData ${definition.templateId}: legacyAlias drift`);
    assertPlainRuid(row.avatarItemRuid, `M2EquipmentVisualData ${definition.templateId}.avatarItemRuid`);
    invariant(ALLOWED_AVATAR_SLOTS.has(row.avatarSlot),
      `M2EquipmentVisualData ${definition.templateId}: invalid avatarSlot ${row.avatarSlot}`);
    invariant(row.iconImageRuid === `thumbnail://${row.avatarItemRuid}`,
      `M2EquipmentVisualData ${definition.templateId}: iconImageRuid must thumbnail the avatar item`);
    invariant(row.rendererContract === "EQUIP_AND_ICON" || row.rendererContract === "ICON_ONLY",
      `M2EquipmentVisualData ${definition.templateId}: invalid rendererContract ${row.rendererContract}`);
    return row;
  });
  assertExactCoverage(equipment, "templateId", tables.M2EquipmentVisualData.rows, "templateId", "M2EquipmentVisualData");

  const balanceIds = indexBy(tables.M2BalanceTargetData.rows, "metricId", "M2BalanceTargetData");
  for (const metricId of ["START_SAFE_COMPLETION", "SAFE_PATH_BREAKDOWN", "LOW_BOSS_LV1_WIN", "LOW_BOSS_LV45_WIN", "SAME_LEVEL_BASIC_DPS_SPREAD", "DAILY_NORMAL_REWARD_RUNS"]) {
    invariant(balanceIds.has(metricId), `M2BalanceTargetData: missing ${metricId}`);
  }

  const outputRows = {
    M2LocaleData: localeRows,
    M2ContentLocaleKeys: localeRows.map((row) => ({ localeKey: row.Key })),
    M2SkillVisualData: skillVisualRows,
    M2MonsterVisualData: monsterVisualRows,
    M2AvatarVisualData: tables.M2AvatarVisualData.rows,
    M2EquipmentVisualData: equipmentVisualRows,
  };
  const outputs = new Map(OUTPUT_NAMES.map((name) => [
    `${name}.csv`,
    name === "M2LocaleData"
      ? fs.readFileSync(path.join(DATA_DIR, "M2LocaleData.csv"))
      : serializeForLive(name, outputRows[name]),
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
