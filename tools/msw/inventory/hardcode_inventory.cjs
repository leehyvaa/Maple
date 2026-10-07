#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { codecAlgorithmNumberReason } = require("../lib/codec_algorithm_numbers.cjs");
const { numericOccurrences, retainedNumberReason } = require("../lib/retained_number_patterns.cjs");
const { loadTuningLineExceptions, normalize: normalizeExceptionSource } = require("../lib/tuning_line_exceptions.cjs");

function argumentValue(prefix) {
  const argument = process.argv.find((value) => value.startsWith(`${prefix}=`));
  return argument ? argument.slice(prefix.length + 1) : "";
}

// --root lets host tests scan a throw-away workspace with the production classifier.
const ROOT = argumentValue("--root") !== "" ? path.resolve(argumentValue("--root")) : path.resolve(__dirname, "../../..");
const SOURCE_ROOT = path.join(ROOT, "RootDesk", "MyDesk");
const CLASS_ROLES = path.join(ROOT, "tools", "msw", "class_roles.csv");

function loadClassRoles() {
  const roles = new Map();
  if (!fs.existsSync(CLASS_ROLES)) return roles;
  for (const row of fs.readFileSync(CLASS_ROLES, "utf8").split(/\r?\n/).slice(1)) {
    const [className, role] = row.split(",");
    if (className && role) roles.set(className.trim(), role.trim());
  }
  return roles;
}

function walk(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const absolute = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(absolute, out);
    else if (entry.isFile() && entry.name.endsWith(".mlua")) out.push(absolute);
  }
  return out;
}

function stripLineComment(line) {
  let quote = "";
  let escaped = false;
  for (let index = 0; index < line.length - 1; index += 1) {
    const char = line[index];
    if (escaped) {
      escaped = false;
      continue;
    }
    if (char === "\\") {
      escaped = true;
      continue;
    }
    if (quote !== "") {
      if (char === quote) quote = "";
      continue;
    }
    if (char === "\"" || char === "'") {
      quote = char;
      continue;
    }
    if (char === "-" && line[index + 1] === "-") return line.slice(0, index);
  }
  return line;
}

function stringLiterals(line) {
  const values = [];
  const pattern = /(["'])((?:\\.|(?!\1).)*)\1/g;
  let match;
  while ((match = pattern.exec(line)) !== null) values.push(match[2]);
  return values;
}

function structuralNumberReason(value, line) {
  if (["0", "1", "2"].includes(value)) return "identity-or-index";
  if (/schemaVersion|ruleVersion|oldVersion|currentVersion|targetVersion|CoreVersion/i.test(line)) return "schema-version";
  if (new RegExp(`\\[\\s*${value}\\s*\\]`).test(line)) return "collection-index";
  if (/\b(version|index|count|length|size|order|slot)\b/i.test(line)) return "collection-structure";
  if (/^\s*@/.test(line)) return "annotation";
  return "";
}

function fixtureClassReason(relative) {
  if (/\/CombatDeterminismFixtureLogic\.mlua$/.test(relative)) return "determinism-fixture";
  if (/TestingFixtureRunnerLogic\.mlua$/.test(relative)) return "domain-fixture";
  if (/\/TestingSuiteContractLogic\.mlua$/.test(relative)) return "domain-fixture";
  if (/FixtureLogic\.mlua$/.test(relative)) return "domain-fixture";
  return "";
}

function fixtureNumberReason(relative, methodName) {
  const classReason = fixtureClassReason(relative);
  if (classReason !== "") return classReason;
  if (relative.endsWith("/ContentValidatorLogic.mlua")) return "validation-fixture";
  if (/^(?:BuildReadinessSnapshots|RunValidationSuite|RunSelfTest|BuildTest)/.test(methodName)) {
    return "readiness-fixture";
  }
  return "";
}

function algorithmNumberReason(relative, methodName, line) {
  if (relative.endsWith("/DeterministicRandomLogic.mlua")) return "versioned-deterministic-algorithm";
  if (/SeedPolicyLogic\.mlua$/.test(relative)) return "versioned-seed-domain-policy";
  if (/FixedPointMathLogic\.mlua$/.test(relative)) return "fixed-point-unit-contract";
  if (/FacilityRandomPolicyLogic\.mlua$/.test(relative) && /^Legacy.*SeedV\d+$/.test(methodName)) {
    return "versioned-deterministic-algorithm";
  }
  if (/(?:epsilon|tolerance)/i.test(line)) return "numeric-precision-contract";
  if (/progress\s*\*\s*progress\s*\*\s*\(\s*3\s*-\s*2\s*\*\s*progress\s*\)/.test(line)) {
    return "smoothstep-polynomial";
  }
  // Same class of value as smoothstep above, just collected into one shared curve library instead of
  // being inlined at a call site: the coefficients of the standard easing curves (the cubic
  // midpoint split, the cubic factor, the back-overshoot constant) define the curve itself. They are
  // not values a designer tunes - a designer picks a curve BY NAME through the preset catalog's
  // easeKind column, and re-tuning a coefficient would silently redefine that named curve everywhere.
  if (/\/UIMotionRunnerSupportLogic\.mlua$/.test(relative) && methodName === "Ease") {
    return "easing-curve-polynomial";
  }
  if (/^(?:StableRewardRoll|BuildInjuryRoll|StableHash|Hash|Next|DeterministicRoll)/.test(methodName)
    && /(?:hash|seed|salt|roll|modul|multiplier|increment|prime|stride|offset|byte|quotient|remainder)/i.test(line)) {
    return "deterministic-algorithm";
  }
  return "";
}

function protocolNumberReason(relative, line, methodName) {
	if (relative.endsWith("/Exploration/Domain/ExplorationCombatDefeatDomainLogic.mlua")
		&& /^(?:CreateLegacyCombatDefeatPolicy|CreateCombatDefeatPolicy)$/.test(methodName)) {
		return "versioned-persisted-policy-contract";
	}
	if (relative.endsWith("/CoreSchemaLogic.mlua")
		&& /^(?:OperationIdMinimumLength|OperationIdMaximumLength|ManualCommandMaximumLength|ManualArgumentMaximumLength|StableIdMaximumLength)$/.test(methodName)) {
		return "persisted-schema-boundary";
	}
	if (relative.endsWith("/PresentationUnitConversionLogic.mlua")) {
		return "measurement-unit-identity";
	}
	if (relative.endsWith("/Facility/FacilityScoutPolicyLogic.mlua")
		&& /^(?:SecondsPerMinute|MinutesPerHour|BasisPointsPerPercent)$/.test(methodName)) {
		return "measurement-unit-identity";
	}
	if (relative.endsWith("/ExpeditionDispatchUILogic.mlua")
		&& /(?:SelectDungeon|SelectSquad|OpenFormation)\(3\)/.test(line)) return "ui-control-slot-contract";
	if (relative.endsWith("/ExpeditionMaintenanceUILogic.mlua")
		&& /CycleSpecialSlot\(.+,\s*(?:3|4)\)/.test(line)) return "ui-control-slot-contract";
	if (relative.endsWith("/AutoExplorationUILogic.mlua")
		&& /(?:SetReplaySpeed\(4\)|speed\s*~=\s*4)/.test(line)) return "ui-control-slot-contract";
	if (relative.endsWith("/SkillChoiceUILogic.mlua")
		&& /GeneralSkillIds\[3\]/.test(line)) return "ui-control-slot-contract";
  if (/(?:SharedEndgameStorageLogic|TransferMarketStorageLogic)\.mlua$/.test(relative)
    && /\b(?:1000002|2000000)\b/.test(line)) {
    return "msw-datastorage-result-code";
  }
	if (relative.endsWith("/ReportProjectorLogic.mlua") && methodName === "LegacyBasisPointsPerPercent") {
		return "persisted-report-unit-contract";
	}
  if (relative.endsWith("/CharacterDataComponent.mlua") && /marketCharacterIdSuffixLength/.test(line)) {
    return "persisted-id-contract";
  }
  if (/(?:PresentationAssetCatalogLogic|CharacterGenerationCatalogLogic)\.mlua$/.test(relative)
    && /string\.len\(.+\)\s*==\s*32/.test(line)) return "ruid-schema-contract";
  if (/\b(?:oldestSequence|bestDistance|nearestEnemy|nextOfferLevel)\b/.test(line)
    && /2147483647/.test(line)) return "max-int-sentinel";
  if (/offer\.level\s+or\s+2147483647/.test(line)) return "max-int-sentinel";
  return "";
}

// Vendored layer: the widget kit under Shared/UIShell/Widgets was imported from an external
// reference (see Asset_Management_Guide.md section 7) and is kept comparable with upstream. Its
// numbers are not project balance values an operator would tune, and moving them into a CSV would
// break the upstream comparison the package manifest exists to preserve. They are reported in
// their own bucket so the tuning candidate count answers "how much project tuning debt is there".
function vendorNumberReason(relative) {
  if (/^RootDesk\/MyDesk\/Shared\/UIShell\/Widgets\//.test(relative)) return "vendored-widget-kit";
  return "";
}

function validationNumberReason(relative, line, methodName) {
  if (/ReadRequired(?:Integer|Number)\s*\(/.test(line)) return "dataset-range-contract";
  if (!/(?:Catalog|Repository|Registry|Validator)Logic\.mlua$/.test(relative)) return "";
  if (/RegistryLogic\.mlua$/.test(relative) && /^(?:IsDomainKey|IsComponentType)$/.test(methodName)) {
    return "registry-schema-boundary";
  }
  if (/^(?:BuildSpecs|Validate|GetDeclaredMinimum|Load|Read|Parse|GetExpected|BuildExpected)/.test(methodName)) {
    return "catalog-validator-contract";
  }
  if (methodName === "EnsureLoaded" && /(?:<=|>=|~=|<|>|GetRowCount|sortOrder|minimum|maximum)/.test(line)) {
    return "catalog-load-invariant";
  }
  if (/\bminimum\s*=|\bmaximum\s*=/.test(line)) return "catalog-range-contract";
  if (/return\s+(?:false|\{\s*ok\s*=\s*false)/.test(line) && /(?:<=|>=|~=|<|>)/.test(line)) {
    return "catalog-invariant";
  }
  return "";
}

const files = walk(SOURCE_ROOT).sort();
const classRoles = loadClassRoles();
const lineExceptions = loadTuningLineExceptions(ROOT);
const details = [];
for (const file of files) {
  const relative = path.relative(ROOT, file).replaceAll("\\", "/");
  const className = path.basename(file, ".mlua");
  const role = classRoles.get(className) || "";
  const isUi = /UI(?:Logic)?\.mlua$/.test(path.basename(file));
  const lines = fs.readFileSync(file, "utf8").split(/\r?\n/);
  const presentationCopy = [];
  const gameplayIds = [];
  const tuningNumbers = [];
  const registeredExceptionNumbers = [];
  const sourceOccurrences = new Map();
  const structuralNumbers = [];
  const validationNumbers = [];
  const fixtureNumbers = [];
  const algorithmNumbers = [];
  const protocolNumbers = [];
  const vendorNumbers = [];
  const retained = { presentation: [], platformContract: [], encoding: [], engineeringLimit: [] };
  const inlineTables = [];
  const vendorReason = vendorNumberReason(relative);
  let currentMethod = "";

  lines.forEach((rawLine, index) => {
    const method = rawLine.match(/^\s*method\s+[A-Za-z0-9_<>]+\s+([A-Za-z0-9_]+)/)
      || rawLine.match(/^\s*handler\s+([A-Za-z0-9_]+)/);
    if (method) currentMethod = method[1];
    const line = stripLineComment(rawLine);
    if (line.trim() === "") return;
    const sourceKey = currentMethod + "\u0001" + normalizeExceptionSource(line);
    const sourceOccurrence = (sourceOccurrences.get(sourceKey) || 0) + 1;
    sourceOccurrences.set(sourceKey, sourceOccurrence);
    const literals = stringLiterals(line);
    for (const value of literals) {
      if (/[가-힣]/.test(value)) {
        presentationCopy.push({ line: index + 1, value });
      } else if (/^[A-Z][A-Z0-9_]{2,}$/.test(value)) {
        gameplayIds.push({ line: index + 1, value });
      }
    }
    const seenValues = new Map();
    for (const occurrence of numericOccurrences(line).occurrences) {
      const value = occurrence.value;
      const ordinal = (seenValues.get(value) || 0) + 1;
      seenValues.set(value, ordinal);
      const structuralReason = structuralNumberReason(value, line);
      const fixtureReason = fixtureNumberReason(relative, currentMethod);
      const classFixture = fixtureClassReason(relative) !== "";
      const algorithmReason = codecAlgorithmNumberReason(relative, currentMethod, line, value)
        || algorithmNumberReason(relative, currentMethod, line);
      const protocolReason = protocolNumberReason(relative, line, currentMethod);
      const validationReason = validationNumberReason(relative, line, currentMethod);
      if (vendorReason !== "") vendorNumbers.push({ line: index + 1, value, reason: vendorReason, source: line.trim() });
      else if (algorithmReason !== "") algorithmNumbers.push({ line: index + 1, value, reason: algorithmReason, source: line.trim() });
      else if (protocolReason !== "") protocolNumbers.push({ line: index + 1, value, reason: protocolReason, source: line.trim() });
      else if (structuralReason !== "") structuralNumbers.push({ line: index + 1, value, reason: structuralReason, source: line.trim() });
      else if (fixtureReason !== "" || classFixture) fixtureNumbers.push({ line: index + 1, value, reason: fixtureReason || fixtureClassReason(relative), source: line.trim() });
      else if (validationReason !== "") validationNumbers.push({ line: index + 1, value, reason: validationReason, source: line.trim() });
      else {
        // Only numbers every older rule left as tuning candidates reach the H2 patterns, so the
        // existing buckets above keep exactly their previous members.
        const kept = retainedNumberReason({ role, className }, line, occurrence);
        const row = { line: index + 1, method: currentMethod, value, occurrence: ordinal, sourceOccurrence, source: line.trim() };
        if (kept !== null) retained[kept.bucket].push({ ...row, reason: kept.reason });
        else {
          const exception = lineExceptions.match(relative, row);
          if (exception) registeredExceptionNumbers.push({ ...row, ...exception });
          else tuningNumbers.push(row);
        }
      }
    }
    if (/\blocal\s+\w+\s*=\s*\{/.test(line) || /\breturn\s*\{/.test(line)) {
      inlineTables.push({ line: index + 1, source: line.trim() });
    }
  });

  const retainedCount = Object.values(retained).reduce((sum, rows) => sum + rows.length, 0);
  if (presentationCopy.length || gameplayIds.length || tuningNumbers.length || inlineTables.length
    || algorithmNumbers.length || protocolNumbers.length || vendorNumbers.length || retainedCount || registeredExceptionNumbers.length) {
    details.push({
      file: relative,
      role,
      layer: vendorReason !== "" ? "VENDOR"
        : isUi ? "PRESENTATION" : /CatalogLogic\.mlua$/.test(file) ? "CATALOG" : "CODE",
      presentationCopyCount: presentationCopy.length,
      gameplayIdCount: gameplayIds.length,
      tuningNumberCount: tuningNumbers.length,
      registeredExceptionNumberCount: registeredExceptionNumbers.length,
      structuralNumberCount: structuralNumbers.length,
      validationNumberCount: validationNumbers.length,
      fixtureNumberCount: fixtureNumbers.length,
      algorithmNumberCount: algorithmNumbers.length,
      protocolNumberCount: protocolNumbers.length,
      vendorNumberCount: vendorNumbers.length,
      presentationNumberCount: retained.presentation.length,
      platformContractNumberCount: retained.platformContract.length,
      encodingNumberCount: retained.encoding.length,
      engineeringLimitNumberCount: retained.engineeringLimit.length,
      inlineTableCount: inlineTables.length,
      presentationCopy,
      gameplayIds,
      tuningNumbers,
      registeredExceptionNumbers,
      structuralNumbers,
      validationNumbers,
      fixtureNumbers,
      algorithmNumbers,
      protocolNumbers,
      vendorNumbers,
      presentationNumbers: retained.presentation,
      platformContractNumbers: retained.platformContract,
      encodingNumbers: retained.encoding,
      engineeringLimitNumbers: retained.engineeringLimit,
      inlineTables,
    });
  }
}

const nameFilter = argumentValue("--name").toLowerCase();
const layerFilter = argumentValue("--layer").toUpperCase();
const selectedDetails = details.filter((row) => {
  if (nameFilter !== "" && !row.file.toLowerCase().includes(nameFilter)) return false;
  if (layerFilter !== "" && row.layer !== layerFilter) return false;
  return true;
});
const ranked = [...selectedDetails].sort((left, right) => {
  const leftScore = left.presentationCopyCount * 5 + left.tuningNumberCount * 2 + left.inlineTableCount;
  const rightScore = right.presentationCopyCount * 5 + right.tuningNumberCount * 2 + right.inlineTableCount;
  return rightScore - leftScore;
});
const liveCandidateRanked = ranked.filter((row) => row.presentationCopyCount > 0 || row.tuningNumberCount > 0);
const inlineTableRanked = [...selectedDetails]
  .filter((row) => row.inlineTableCount > 0)
  .sort((left, right) => right.inlineTableCount - left.inlineTableCount);

const summary = {
  filesScanned: files.length,
  filesWithCandidates: selectedDetails.length,
  presentationCopyCandidates: selectedDetails.reduce((sum, row) => sum + row.presentationCopyCount, 0),
  gameplayIdCandidates: selectedDetails.reduce((sum, row) => sum + row.gameplayIdCount, 0),
  tuningNumberCandidates: selectedDetails.reduce((sum, row) => sum + row.tuningNumberCount, 0),
  registeredExceptionNumberReferences: selectedDetails.reduce((sum, row) => sum + row.registeredExceptionNumberCount, 0),
  structuralNumberReferences: selectedDetails.reduce((sum, row) => sum + row.structuralNumberCount, 0),
  validationNumberReferences: selectedDetails.reduce((sum, row) => sum + row.validationNumberCount, 0),
  fixtureNumberReferences: selectedDetails.reduce((sum, row) => sum + row.fixtureNumberCount, 0),
  algorithmNumberReferences: selectedDetails.reduce((sum, row) => sum + row.algorithmNumberCount, 0),
  protocolNumberReferences: selectedDetails.reduce((sum, row) => sum + row.protocolNumberCount, 0),
  vendorNumberReferences: selectedDetails.reduce((sum, row) => sum + row.vendorNumberCount, 0),
  presentationNumberReferences: selectedDetails.reduce((sum, row) => sum + row.presentationNumberCount, 0),
  platformContractNumberReferences: selectedDetails.reduce((sum, row) => sum + row.platformContractNumberCount, 0),
  encodingNumberReferences: selectedDetails.reduce((sum, row) => sum + row.encodingNumberCount, 0),
  engineeringLimitNumberReferences: selectedDetails.reduce((sum, row) => sum + row.engineeringLimitNumberCount, 0),
  inlineTableCandidates: selectedDetails.reduce((sum, row) => sum + row.inlineTableCount, 0),
  interpretation: {
    presentationCopy: "Move player-visible text to LocaleDataSet; logging and operator-only text may remain in code.",
    gameplayIds: "Identifiers are not automatically data defects; repeated authored lists belong in a typed catalog.",
    tuningNumbers: "Review values that designers may tune. Algorithmic identities and bounds may remain in code.",
    registeredExceptionNumbers: "Reviewed J1-J5 exceptions match an exact file, method, full source, value and occurrence. Stale registrations fail the inventory.",
    structuralNumbers: "Schema versions, collection structure and annotation values are reported separately and are not balance candidates.",
    validationNumbers: "Catalog parsing bounds and schema invariants protect data contracts; change the schema and validator together.",
    fixtureNumbers: "Readiness and validation samples are deterministic test fixtures, not live balance values.",
    algorithmNumbers: "Versioned deterministic coefficients are replay contracts; change them only behind a new version and migration.",
    protocolNumbers: "Platform result codes, persisted identifier shapes, RUID lengths and sentinels are compatibility contracts.",
    vendorNumbers: "Vendored widget kit values kept comparable with the upstream reference; they are not project tuning values and stay in code.",
    presentationNumbers: "Colour, UI layout and motion values stay in code by the 2026-09-27 user decision. Reported, not gated. Presentation-role lines with a game-meaning token stay tuning candidates.",
    platformContractNumbers: "MSW result codes, integer limits, sentinels and time/basis-point/credit unit conversions are platform contracts.",
    encodingNumbers: "String positions, UTF-8 byte ranges and RUID lengths belong to the text format being parsed.",
    engineeringLimitNumbers: "Depth/node guards, identifier lengths, payload byte caps and retry counts on a rejecting line. Operator-tunable caps stay tuning candidates.",
    inlineTables: "Transient DTOs are expected; authored lookup tables belong in a UserDataSet-backed catalog.",
  },
};

const { tuningFileWarnings } = require("../lib/tuning_file_ratchet.cjs");
const fileWarnings = tuningFileWarnings(ROOT, selectedDetails);
summary.tuningFileWarningCount = fileWarnings.length;
const compact = process.argv.includes("--summary");
const includeAll = process.argv.includes("--all");
const filters = { name: nameFilter, layer: layerFilter };
const report = compact
  ? {
      summary,
      filters,
      highestPriority: liveCandidateRanked.slice(0, 20).map((row) => ({
        file: row.file,
        layer: row.layer,
        presentationCopyCount: row.presentationCopyCount,
        gameplayIdCount: row.gameplayIdCount,
        tuningNumberCount: row.tuningNumberCount,
        structuralNumberCount: row.structuralNumberCount,
        validationNumberCount: row.validationNumberCount,
        fixtureNumberCount: row.fixtureNumberCount,
        algorithmNumberCount: row.algorithmNumberCount,
        protocolNumberCount: row.protocolNumberCount,
        inlineTableCount: row.inlineTableCount,
      })),
      largestInlineTableSurfaces: inlineTableRanked.slice(0, 10).map((row) => ({
        file: row.file,
        layer: row.layer,
        inlineTableCount: row.inlineTableCount,
        tuningNumberCount: row.tuningNumberCount,
      })),
    }
  : { summary, filters, highestPriority: includeAll ? ranked : ranked.slice(0, 30), files: selectedDetails };
report.fileWarnings = fileWarnings;
report.exceptionValidation = lineExceptions.validate();
if (report.exceptionValidation.length) process.exitCode = 1;
if (process.argv.includes("--tuning-details")) {
  // Ledger checks consume only candidate/retained buckets. Avoid repeating large
  // unrelated structural-source lines in the JSON transport; classification is unchanged.
  const buckets = new Set(["tuningNumbers", "presentationNumbers", "platformContractNumbers",
    "encodingNumbers", "engineeringLimitNumbers", "registeredExceptionNumbers"]);
  const project = row => Object.fromEntries(Object.entries(row)
    .filter(([key, value]) => !Array.isArray(value) || buckets.has(key)));
  report.files = report.files.map(project);
  report.highestPriority = report.highestPriority.map(project);
}
console.log(JSON.stringify(report, null, 2));
