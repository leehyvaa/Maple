"use strict";

const CLASSIFICATIONS = [
  "ADDITION",
  "PRESENTATION_ONLY",
  "BALANCE_CHANGE",
  "ACQUISITION_STOP",
  "IDENTITY_BREAK",
  "UNKNOWN_REFERENCE",
];

const PRESENTATION_FIELDS = new Set(["displayName", "description", "visualName", "maintainerNote", "titleKey", "descriptionKey"]);
const BALANCE_FIELDS = new Set(["recommendedPower", "chanceBp", "minQuantity", "maxQuantity", "attack", "hp", "parametersJson", "value"]);

function indexRows(rows, keyName) {
  const map = new Map();
  for (const row of rows || []) {
    const key = row[keyName];
    if (key !== undefined && key !== "") map.set(key, row);
  }
  return map;
}

function classifyRowDiff(before, after, identityFields) {
  if (before && !after) return "IDENTITY_BREAK";
  if (!before && after) return "ADDITION";
  const changes = [];
  const keys = new Set([...Object.keys(before), ...Object.keys(after)]);
  for (const key of keys) {
    if (before[key] === after[key]) continue;
    if ((identityFields || []).includes(key)) return "IDENTITY_BREAK";
    if (key === "acquisitionEnabled" || key === "generationEnabled" || key === "dropEnabled" || key === "enabled") {
      if (after[key] === "false" || after[key] === false) changes.push("ACQUISITION_STOP");
      else changes.push("PRESENTATION_ONLY");
    } else if (PRESENTATION_FIELDS.has(key)) changes.push("PRESENTATION_ONLY");
    else if (BALANCE_FIELDS.has(key)) changes.push("BALANCE_CHANGE");
    else changes.push("UNKNOWN_REFERENCE");
  }
  if (changes.includes("IDENTITY_BREAK")) return "IDENTITY_BREAK";
  if (changes.includes("UNKNOWN_REFERENCE")) return "UNKNOWN_REFERENCE";
  if (changes.includes("ACQUISITION_STOP")) return "ACQUISITION_STOP";
  if (changes.includes("BALANCE_CHANGE")) return "BALANCE_CHANGE";
  if (changes.length === 0) return null;
  return "PRESENTATION_ONLY";
}

function compareCatalogs(previousRows, candidateRows, keyName, identityFields) {
  const previous = indexRows(previousRows, keyName);
  const candidate = indexRows(candidateRows, keyName);
  const diffs = [];
  const ids = new Set([...previous.keys(), ...candidate.keys()]);
  for (const id of [...ids].sort()) {
    const kind = classifyRowDiff(previous.get(id), candidate.get(id), identityFields);
    if (kind) diffs.push({ id, kind });
  }
  return diffs;
}

function assessRollback(rows, supportedBehaviors) {
  const supported = new Set(supportedBehaviors || []);
  const breaks = [];
  for (const row of rows || []) {
    const behavior = row.behaviorKey || row.familyId || "";
    if (behavior !== "" && !supported.has(behavior)) {
      breaks.push({ id: row.stageSkillId || row.familyId || behavior, kind: "IDENTITY_BREAK", reason: "UNSUPPORTED_BEHAVIOR" });
    }
  }
  return breaks;
}

module.exports = { CLASSIFICATIONS, compareCatalogs, classifyRowDiff, assessRollback };
