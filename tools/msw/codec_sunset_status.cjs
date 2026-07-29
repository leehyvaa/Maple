#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const policyCsv = path.join(root, "RootDesk/MyDesk/Data/Catalogs/PersistenceRuntimePolicyData.csv");
const aliasCsv = path.join(root, "RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv");
const legacyCodecFiles = [
  "LegacyPersistencePackedCodecLogic.mlua",
  "PersistenceIterativePackedCodecLogic.mlua",
  "PersistenceIterativePackedCodecSupportLogic.mlua",
].map((fileName) => path.join(root, "RootDesk/MyDesk/Shared/Persistence", fileName));
const completionTool = path.join(root, "tools/msw/codec_rewrite_completion.cjs");
const censusEmitter = path.join(root, "RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua");

function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  const source = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  for (let index = 0; index < source.length; index += 1) {
    const char = source[index];
    if (quoted) {
      if (char === '"' && source[index + 1] === '"') {
        cell += '"';
        index += 1;
      } else if (char === '"') quoted = false;
      else cell += char;
    } else if (char === '"') quoted = true;
    else if (char === ",") {
      row.push(cell);
      cell = "";
    } else if (char === "\n") {
      row.push(cell);
      rows.push(row);
      row = [];
      cell = "";
    } else if (char !== "\r") cell += char;
  }
  if (cell !== "" || row.length > 0) {
    row.push(cell);
    rows.push(row);
  }
  return rows;
}

const rows = parseCsv(fs.readFileSync(policyCsv, "utf8"));
const header = rows[0];
const policy = {};
for (let index = 1; index < rows.length; index += 1) {
  const key = rows[index][header.indexOf("policyKey")];
  const value = rows[index][header.indexOf("numberValue")];
  if (key) policy[key] = Number(value);
}

const aliasData = parseCsv(fs.readFileSync(aliasCsv, "utf8"));
const legacyDecoderFilesPresent = legacyCodecFiles
  .filter((fileName) => fs.existsSync(fileName))
  .map((fileName) => path.basename(fileName));
const legacyDecoderPresent = legacyDecoderFilesPresent.length > 0;
const aliasRows = Math.max(0, aliasData.length - 1);
// TEXT_KEYS_2 aliases are current schema compatibility, not legacy decoder debt.
// Only packed-codec aliases must be gone before sunset can complete.
const legacyAliasRows = aliasData.slice(1)
  .filter((row) => /_PACKED_\d+$/.test((row[0] || "").trim()))
  .length;

const sunsetEnabled = policy.LEGACY_CODEC_SUNSET_ENABLED === 1;
const thresholdBp = policy.LEGACY_CODEC_REWRITE_COMPLETION_THRESHOLD_BP ?? 0;
const result = {
  ok: true,
  sunsetEnabled,
  rewriteCompletionThresholdBp: thresholdBp,
  rewriteCompletionThresholdPercent: thresholdBp / 100,
  legacyDecoderPresent,
  legacyDecoderFilesPresent,
  codecAliasCatalogRows: aliasRows,
  legacyCodecAliasRows: legacyAliasRows,
  operationalGate: sunsetEnabled
    ? "SUNSET_COMPLETE — policy enabled and physical decoder removal verified"
    : "SUNSET_DISABLED — decoders remain; monitor rewrite completion toward threshold",
  targetWindow: "EXECUTED_2026-07-28",
  failures: [],
};

// W13: the threshold above is meaningless without a way to measure the ratio it gates on. Report
// whether the measurement path exists at all, so "99% threshold" can never be mistaken for
// "99% measured". measurementAvailable=false is the state the plan (§15-2) said to fix before
// touching the flag.
result.rewriteMeasurementTool = fs.existsSync(completionTool)
  ? "tools/msw/codec_rewrite_completion.cjs"
  : null;
result.rewriteCensusMarkerWired = fs.existsSync(censusEmitter)
  && fs.readFileSync(censusEmitter, "utf8").includes("CODEC_PROFILE_CENSUS");
result.measurementAvailable = result.rewriteMeasurementTool !== null && result.rewriteCensusMarkerWired;
if (!result.measurementAvailable) {
  result.measurementNote =
    "No rewrite-completion measurement path. Do not enable LEGACY_CODEC_SUNSET_ENABLED.";
}

if (sunsetEnabled && legacyDecoderPresent) {
  result.failures.push("SUNSET_ENABLED_BUT_LEGACY_DECODER_REMAINS");
}
if (sunsetEnabled && legacyAliasRows > 0) {
  result.failures.push("SUNSET_ENABLED_BUT_CODEC_ALIASES_REMAIN");
}
// Enabling sunset without any way to measure the rewrite ratio is the irreversible mistake this
// item exists to prevent, so it fails the gate rather than warning.
if (sunsetEnabled && !result.measurementAvailable) {
  result.failures.push("SUNSET_ENABLED_WITHOUT_REWRITE_MEASUREMENT");
}
if (!sunsetEnabled && new Date() >= new Date("2027-01-01T00:00:00Z")) {
  result.warning = "SUNSET_TARGET_WINDOW_ELAPSED";
}

result.ok = result.failures.length === 0;
console.log(JSON.stringify(result, null, 2));
if (result.failures.length > 0) process.exitCode = 1;
