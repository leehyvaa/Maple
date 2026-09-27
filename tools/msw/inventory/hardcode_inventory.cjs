#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { codecAlgorithmNumberReason } = require("../lib/codec_algorithm_numbers.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const SOURCE_ROOT = path.join(ROOT, "RootDesk", "MyDesk");

function argumentValue(prefix) {
  const argument = process.argv.find((value) => value.startsWith(`${prefix}=`));
  return argument ? argument.slice(prefix.length + 1) : "";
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

function numericLiterals(line) {
  const withoutStrings = line.replace(/(["'])((?:\\.|(?!\1).)*)\1/g, "");
  return withoutStrings.match(/(?<![A-Za-z0-9_])\d+(?:\.\d+)?(?![A-Za-z0-9_])/g) || [];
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
const details = [];
for (const file of files) {
  const relative = path.relative(ROOT, file).replaceAll("\\", "/");
  const isUi = /UI(?:Logic)?\.mlua$/.test(path.basename(file));
  const lines = fs.readFileSync(file, "utf8").split(/\r?\n/);
  const presentationCopy = [];
  const gameplayIds = [];
  const tuningNumbers = [];
  const structuralNumbers = [];
  const validationNumbers = [];
  const fixtureNumbers = [];
  const algorithmNumbers = [];
  const protocolNumbers = [];
  const vendorNumbers = [];
  const inlineTables = [];
  const vendorReason = vendorNumberReason(relative);
  let currentMethod = "";

  lines.forEach((rawLine, index) => {
    const method = rawLine.match(/^\s*method\s+[A-Za-z0-9_<>]+\s+([A-Za-z0-9_]+)/)
      || rawLine.match(/^\s*handler\s+([A-Za-z0-9_]+)/);
    if (method) currentMethod = method[1];
    const line = stripLineComment(rawLine);
    if (line.trim() === "") return;
    const literals = stringLiterals(line);
    for (const value of literals) {
      if (/[가-힣]/.test(value)) {
        presentationCopy.push({ line: index + 1, value });
      } else if (/^[A-Z][A-Z0-9_]{2,}$/.test(value)) {
        gameplayIds.push({ line: index + 1, value });
      }
    }
    for (const value of numericLiterals(line)) {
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
      else tuningNumbers.push({ line: index + 1, value, source: line.trim() });
    }
    if (/\blocal\s+\w+\s*=\s*\{/.test(line) || /\breturn\s*\{/.test(line)) {
      inlineTables.push({ line: index + 1, source: line.trim() });
    }
  });

  if (presentationCopy.length || gameplayIds.length || tuningNumbers.length || inlineTables.length
    || algorithmNumbers.length || protocolNumbers.length || vendorNumbers.length) {
    details.push({
      file: relative,
      layer: vendorReason !== "" ? "VENDOR"
        : isUi ? "PRESENTATION" : /CatalogLogic\.mlua$/.test(file) ? "CATALOG" : "CODE",
      presentationCopyCount: presentationCopy.length,
      gameplayIdCount: gameplayIds.length,
      tuningNumberCount: tuningNumbers.length,
      structuralNumberCount: structuralNumbers.length,
      validationNumberCount: validationNumbers.length,
      fixtureNumberCount: fixtureNumbers.length,
      algorithmNumberCount: algorithmNumbers.length,
      protocolNumberCount: protocolNumbers.length,
      vendorNumberCount: vendorNumbers.length,
      inlineTableCount: inlineTables.length,
      presentationCopy,
      gameplayIds,
      tuningNumbers,
      structuralNumbers,
      validationNumbers,
      fixtureNumbers,
      algorithmNumbers,
      protocolNumbers,
      vendorNumbers,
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
  structuralNumberReferences: selectedDetails.reduce((sum, row) => sum + row.structuralNumberCount, 0),
  validationNumberReferences: selectedDetails.reduce((sum, row) => sum + row.validationNumberCount, 0),
  fixtureNumberReferences: selectedDetails.reduce((sum, row) => sum + row.fixtureNumberCount, 0),
  algorithmNumberReferences: selectedDetails.reduce((sum, row) => sum + row.algorithmNumberCount, 0),
  protocolNumberReferences: selectedDetails.reduce((sum, row) => sum + row.protocolNumberCount, 0),
  vendorNumberReferences: selectedDetails.reduce((sum, row) => sum + row.vendorNumberCount, 0),
  inlineTableCandidates: selectedDetails.reduce((sum, row) => sum + row.inlineTableCount, 0),
  interpretation: {
    presentationCopy: "Move player-visible text to LocaleDataSet; logging and operator-only text may remain in code.",
    gameplayIds: "Identifiers are not automatically data defects; repeated authored lists belong in a typed catalog.",
    tuningNumbers: "Review values that designers may tune. Algorithmic identities and bounds may remain in code.",
    structuralNumbers: "Schema versions, collection structure and annotation values are reported separately and are not balance candidates.",
    validationNumbers: "Catalog parsing bounds and schema invariants protect data contracts; change the schema and validator together.",
    fixtureNumbers: "Readiness and validation samples are deterministic test fixtures, not live balance values.",
    algorithmNumbers: "Versioned deterministic coefficients are replay contracts; change them only behind a new version and migration.",
    protocolNumbers: "Platform result codes, persisted identifier shapes, RUID lengths and sentinels are compatibility contracts.",
    vendorNumbers: "Vendored widget kit values kept comparable with the upstream reference; they are not project tuning values and stay in code.",
    inlineTables: "Transient DTOs are expected; authored lookup tables belong in a UserDataSet-backed catalog.",
  },
};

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
console.log(JSON.stringify(report, null, 2));
