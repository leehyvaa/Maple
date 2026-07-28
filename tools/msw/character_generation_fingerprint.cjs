#!/usr/bin/env node

"use strict";

const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const rulePath = path.join(root, "RootDesk/MyDesk/Data/Catalogs/CharacterGenerationRuleData.csv");
const strategyPath = path.join(root, "RootDesk/MyDesk/Shared/Common/DeterministicRandomLogic.mlua");

function parseCsv(source) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  for (let index = 0; index < source.length; index += 1) {
    const character = source[index];
    if (quoted) {
      if (character === '"' && source[index + 1] === '"') {
        cell += '"';
        index += 1;
      } else if (character === '"') {
        quoted = false;
      } else {
        cell += character;
      }
    } else if (character === '"') {
      quoted = true;
    } else if (character === ",") {
      row.push(cell);
      cell = "";
    } else if (character === "\n") {
      row.push(cell.replace(/\r$/, ""));
      rows.push(row);
      row = [];
      cell = "";
    } else {
      cell += character;
    }
  }
  if (quoted) throw new Error("unterminated quoted CSV cell");
  if (cell.length > 0 || row.length > 0) {
    row.push(cell.replace(/\r$/, ""));
    rows.push(row);
  }
  return rows;
}

function compareAscii(left, right) {
  if (left < right) return -1;
  if (left > right) return 1;
  return 0;
}

function legacyCharacterHashV1(value) {
  const byteMultiplier = 33;
  const primeModulus = 2147483647;
  let hash = 5381;
  for (const byte of Buffer.from(value, "utf8")) {
    hash = (hash * byteMultiplier + byte) % primeModulus;
  }
  return Math.max(1, hash);
}

function fail(message) {
  process.stderr.write(`CHARACTER_GENERATION_FINGERPRINT_FAIL ${message}\n`);
  process.exitCode = 1;
}

const csvRows = parseCsv(fs.readFileSync(rulePath, "utf8").replace(/^\uFEFF/, ""));
if (csvRows.length < 2) {
  fail("rule CSV is empty");
} else {
  const headers = csvRows[0];
  const requiredHeaders = ["ruleId", "numberValue", "minValue", "maxValue", "ruleKind"];
  const column = Object.fromEntries(headers.map((header, index) => [header, index]));
  for (const header of requiredHeaders) {
    if (column[header] === undefined) fail(`missing column=${header}`);
  }

  if (process.exitCode !== 1) {
    const locked = [];
    const seen = new Set();
    for (let rowIndex = 1; rowIndex < csvRows.length; rowIndex += 1) {
      const row = csvRows[rowIndex];
      if (row.every((value) => value === "")) continue;
      if (row[column.ruleKind] !== "COMPATIBILITY_LOCKED") continue;
      const ruleId = row[column.ruleId];
      const numberText = row[column.numberValue];
      const minText = row[column.minValue];
      const maxText = row[column.maxValue];
      if (!/^-?\d+$/.test(numberText) || numberText !== minText || numberText !== maxText) {
        fail(`invalid locked row=${rowIndex + 1} id=${ruleId}`);
        continue;
      }
      if (seen.has(ruleId)) {
        fail(`duplicate locked id=${ruleId}`);
        continue;
      }
      seen.add(ruleId);
      locked.push({ ruleId, value: String(Number(numberText)) });
    }

    const strategy = fs.readFileSync(strategyPath, "utf8");
    const declaredMatch = strategy.match(
      /method\s+integer\s+GetLegacyCharacterGenerationPolicyFingerprintV1\(\)[\s\S]*?return\s+(\d+)[\s\S]*?\bend\b/
    );
    if (!declaredMatch) {
      fail("could not read declared v1 fingerprint");
    } else if (process.exitCode !== 1) {
      locked.sort((left, right) => compareAscii(left.ruleId, right.ruleId));
      const payload = locked.map(({ ruleId, value }) => `${ruleId}=${value}`).join("|");
      const calculated = legacyCharacterHashV1(payload);
      const declared = Number(declaredMatch[1]);
      if (calculated !== declared) {
        fail(`lockedRules=${locked.length} calculated=${calculated} declared=${declared}`);
      } else {
        process.stdout.write(
          `CHARACTER_GENERATION_FINGERPRINT_OK lockedRules=${locked.length} fingerprint=${calculated}\n`
        );
      }
    }
  }
}
