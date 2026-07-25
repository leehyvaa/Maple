#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const policyCsv = path.join(root, "RootDesk/MyDesk/Data/Catalogs/PersistenceRuntimePolicyData.csv");
const aliasCsv = path.join(root, "RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv");
const legacyCodec = path.join(root, "RootDesk/MyDesk/Persistence/LegacyPersistencePackedCodecLogic.mlua");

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
const legacyDecoderPresent = fs.existsSync(legacyCodec)
  && fs.readFileSync(legacyCodec, "utf8").includes("LegacyPersistencePackedCodecLogic");
const aliasRows = Math.max(0, aliasData.length - 1);

const sunsetEnabled = policy.LEGACY_CODEC_SUNSET_ENABLED === 1;
const thresholdBp = policy.LEGACY_CODEC_REWRITE_COMPLETION_THRESHOLD_BP ?? 0;
const result = {
  ok: true,
  sunsetEnabled,
  rewriteCompletionThresholdBp: thresholdBp,
  rewriteCompletionThresholdPercent: thresholdBp / 100,
  legacyDecoderPresent,
  codecAliasCatalogRows: aliasRows,
  operationalGate: sunsetEnabled
    ? "SUNSET_ENABLED — verify rewrite ratio in live metrics before decoder removal"
    : "SUNSET_DISABLED — decoders remain; monitor rewrite completion toward threshold",
  targetWindow: "2026-Q4",
  failures: [],
};

if (sunsetEnabled && legacyDecoderPresent) {
  result.failures.push("SUNSET_ENABLED_BUT_LEGACY_DECODER_REMAINS");
}
if (sunsetEnabled && aliasRows > 0) {
  result.failures.push("SUNSET_ENABLED_BUT_CODEC_ALIASES_REMAIN");
}
if (!sunsetEnabled && new Date() >= new Date("2027-01-01T00:00:00Z")) {
  result.warning = "SUNSET_TARGET_WINDOW_ELAPSED";
}

console.log(JSON.stringify(result, null, 2));
if (result.failures.length > 0) process.exitCode = 1;
