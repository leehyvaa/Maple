#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const {
  invariant,
  parseCsvText,
  csvCell,
  existingTextFormat,
  parseGenerationArgs,
  finalizeOutputs,
} = require("./dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../..");
const DATA_DIR = path.join(ROOT, "RootDesk", "MyDesk", "Data", "M2");
const LOCALE_PATH = path.join(DATA_DIR, "M2LocaleData.csv");
const KEY_PATH = path.join(DATA_DIR, "M2ContentLocaleKeys.csv");
const TARGETS = {
  ManualExplorationUILogic: "manual",
  ExpeditionMaintenanceUILogic: "maintenance",
  FacilityManagementUILogic: "facility",
  ExpeditionDispatchUILogic: "dispatch",
  HeadquartersUILogic: "headquarters",
  CharacterDetailUILogic: "character",
  AutoExplorationUILogic: "auto",
  SkillChoiceUILogic: "skillchoice",
  ExpeditionPresentationUILogic: "expedition",
  SeasonPassUILogic: "season",
  ShopUILogic: "shop",
  TransferMarketUILogic: "market",
  MailboxUILogic: "mailbox",
  UIScreenCoordinatorLogic: "coordinator",
  ReportProjectorLogic: "report",
  RunHistoryPresenterLogic: "runhistory",
};

function relativeToRoot(filePath) {
  return path.relative(ROOT, filePath).replaceAll("\\", "/");
}

function parseCsv(text, source = "<memory>") {
  const table = parseCsvText(text, source);
  return [table.headers, ...table.rows.map((row) => table.headers.map((header) => row[header]))];
}

function quoteCsv(value) {
  return csvCell(value);
}

function serializeCsv(rows, format) {
  invariant(Array.isArray(rows) && rows.length > 0, "CSV rows and a header are required");
  const newline = format.newline === "\r\n" ? "\r\n" : "\n";
  const suffix = format.finalNewline === false ? "" : newline;
  const body = rows.map((row) => row.map(quoteCsv).join(",")).join(newline);
  return `${format.bom ? "\uFEFF" : ""}${body}${suffix}`;
}

function assertCsvSemantics(text, expectedRows, label) {
  const reparsed = parseCsv(text, `${label} generated output`);
  invariant(JSON.stringify(reparsed) === JSON.stringify(expectedRows),
    `${label}: generated CSV does not preserve the planned cell values`);
}

function walk(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const absolute = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(absolute, out);
    else if (entry.isFile() && entry.name.endsWith(".mlua")) out.push(absolute);
  }
  return out;
}

function sourceIdentifier(prefix, number) {
  return `UI_${prefix.toUpperCase()}_${String(number).padStart(3, "0")}`;
}

function buildOutputs() {
  invariant(quoteCsv(" leading") === "\" leading\"", "CSV cells with leading whitespace must be quoted");
  invariant(quoteCsv("trailing ") === "\"trailing \"", "CSV cells with trailing whitespace must be quoted");

  const localeRows = parseCsv(fs.readFileSync(LOCALE_PATH, "utf8"), LOCALE_PATH);
  const localeHeader = localeRows[0];
  const localeEntries = localeRows.slice(1).filter((row) => row.some((cell) => cell !== ""));
  const keyIndex = localeHeader.indexOf("Key");
  const sourceIndex = localeHeader.indexOf("Source");
  const noteIndex = localeHeader.indexOf("Note");
  const koIndex = localeHeader.indexOf("ko");
  const enIndex = localeHeader.indexOf("en");
  invariant(![keyIndex, sourceIndex, noteIndex, koIndex, enIndex].some((index) => index < 0),
    "M2LocaleData.csv must contain Key, Source, Note, ko, and en columns");

  const existingKeys = new Set(localeEntries.map((row) => row[keyIndex]));
  invariant(existingKeys.size === localeEntries.length, "M2LocaleData.csv contains duplicate keys");
  const files = walk(path.join(ROOT, "RootDesk", "MyDesk"));
  const outputs = new Map();
  const changedFiles = [];
  const appended = [];

  for (const file of files) {
    const className = path.basename(file, ".mlua");
    const prefix = TARGETS[className];
    if (!prefix) continue;
    const keyPrefix = `ui.${prefix}.`;
    const existingByKorean = new Map();
    let nextNumber = 1;
    for (const row of localeEntries) {
      const key = row[keyIndex] || "";
      if (!key.startsWith(keyPrefix)) continue;
      existingByKorean.set(row[koIndex], key);
      const suffix = Number(key.slice(keyPrefix.length));
      if (Number.isInteger(suffix)) nextNumber = Math.max(nextNumber, suffix + 1);
    }

    const original = fs.readFileSync(file, "utf8");
    // Keep every original line separator byte-for-byte. A copy-key replacement
    // must not become an unrelated whole-file newline normalization.
    const segments = original.split(/(\r\n|\n|\r)/);
    let replacements = 0;
    const transformed = segments.map((line, segmentIndex) => {
      if (segmentIndex % 2 === 1) return line;
      if (/^\s*--/.test(line) || /^\s*property\b/.test(line)) return line;
      return line.replace(/"((?:\\.|[^"\\])*)"/g, (whole, rawValue) => {
        if (!/[가-힣]/.test(rawValue)) return whole;
        const korean = rawValue.replaceAll("\\\"", "\"");
        let key = existingByKorean.get(korean);
        if (!key) {
          do {
            key = `${keyPrefix}${String(nextNumber).padStart(3, "0")}`;
            nextNumber += 1;
          } while (existingKeys.has(key));
          const row = new Array(localeHeader.length).fill("");
          row[keyIndex] = key;
          row[sourceIndex] = sourceIdentifier(prefix, nextNumber - 1);
          row[noteIndex] = `${className} presentation copy; edit ko/en here`;
          row[koIndex] = korean;
          row[enIndex] = korean;
          localeEntries.push(row);
          existingKeys.add(key);
          existingByKorean.set(korean, key);
          appended.push({ key, owner: className, ko: korean });
        }
        replacements += 1;
        return `_PresentationCopyCatalogLogic:Text("${key}")`;
      });
    }).join("");

    if (transformed !== original) {
      const relativePath = relativeToRoot(file);
      outputs.set(relativePath, transformed);
      changedFiles.push({ file: relativePath, replacements });
    }
  }

  localeEntries.sort((left, right) => String(left[keyIndex]).localeCompare(String(right[keyIndex]), "en"));
  const plannedLocaleRows = [localeHeader, ...localeEntries];
  const localeOutput = serializeCsv(plannedLocaleRows, existingTextFormat(LOCALE_PATH, {
    bom: true,
    newline: "\r\n",
    finalNewline: true,
  }));
  assertCsvSemantics(localeOutput, plannedLocaleRows, "M2LocaleData.csv");
  outputs.set(relativeToRoot(LOCALE_PATH), localeOutput);

  const keyRows = parseCsv(fs.readFileSync(KEY_PATH, "utf8"), KEY_PATH);
  const keyHeader = keyRows[0];
  invariant(keyHeader.length === 1 && keyHeader[0] === "localeKey", "Unexpected M2ContentLocaleKeys schema");
  const allLocaleKeys = [...new Set(localeEntries.map((row) => row[keyIndex]))]
    .sort((left, right) => left.localeCompare(right, "en"));
  invariant(allLocaleKeys.length === localeEntries.length, "The locale-key contract cannot contain duplicate keys");
  const plannedKeyRows = [keyHeader, ...allLocaleKeys.map((key) => [key])];
  const keyOutput = serializeCsv(plannedKeyRows, existingTextFormat(KEY_PATH, {
    bom: true,
    newline: "\r\n",
    finalNewline: true,
  }));
  assertCsvSemantics(keyOutput, plannedKeyRows, "M2ContentLocaleKeys.csv");
  outputs.set(relativeToRoot(KEY_PATH), keyOutput);

  return { outputs, changedFiles, appendedRows: appended.length, totalLocaleRows: localeEntries.length };
}

const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: ROOT });
const plan = buildOutputs();
const generation = finalizeOutputs({
  liveDir: ROOT,
  outputs: plan.outputs,
  mode,
  label: "ui-copy-catalog-sync",
});

console.log(JSON.stringify({
  generation,
  changedFiles: plan.changedFiles,
  appendedRows: plan.appendedRows,
  totalLocaleRows: plan.totalLocaleRows,
}, null, 2));
