#!/usr/bin/env node
"use strict";

// W13 — legacy codec rewrite completion measurement.
//
// Why this exists: codec_sunset_status.cjs is a STATIC scanner. It reads the policy CSV and checks
// whether the legacy decoder file still exists. It cannot answer "what share of profiles has already
// been rewritten off the legacy codecs", which is exactly the precondition the plan (§15) puts in
// front of LEGACY_CODEC_SUNSET_ENABLED=1. Flipping that flag without a measured ratio makes
// un-migrated profiles unreadable, and that is not cheaply reversible.
//
// Source of truth: the per-profile census line emitted by PlayerDBManagerComponent on every
// successful load:
//
//   DE-PERSIST CODEC_PROFILE_CENSUS state=<REWRITE_COMPLETE|LEGACY_PENDING> keys=N legacy=N
//                                   unwrapped=N clean=N legacyKeys=a|b
//
// The denominator is the number of census lines (= profiles loaded). The numerator is the number of
// lines with legacy=0. Note "unwrapped" rewrites are deliberately NOT counted as legacy: a plain
// unwrapped payload still triggers a rewrite but does not depend on a legacy decoder, so it must not
// hold the sunset open. That distinction is why rewriteReason exists in PersistencePayloadCodecLogic.
//
// LIMITATION (must stay in the report, not just in this comment): this is log-derived, so it only
// covers profiles actually loaded in the sampled sessions. It is a lower-bound sample, NOT a
// population census. Authorizing sunset off a single Maker session would be wrong.

const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");

const CENSUS_TOKEN = "DE-PERSIST CODEC_PROFILE_CENSUS";
const DEFAULT_LOG_CANDIDATES = [
  ".builder-work/normal_logs.txt",
  ".builder-work/out.txt",
];

function parseArgs(argv) {
  const options = { logFiles: [], json: true, minSamples: 1 };
  for (let index = 2; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === "--log") {
      const value = argv[index + 1];
      if (!value) return { error: "MISSING_VALUE:--log" };
      options.logFiles.push(value);
      index += 1;
    } else if (arg.startsWith("--min-samples=")) {
      const value = Number(arg.slice("--min-samples=".length));
      if (!Number.isFinite(value) || value < 1) return { error: `BAD_VALUE:${arg}` };
      options.minSamples = value;
    } else {
      // Unknown arguments are rejected rather than ignored, matching
      // generate_class_roles.cjs which exits 2 on unknown input.
      return { error: `UNKNOWN_ARG:${arg}` };
    }
  }
  return options;
}

function readField(line, field) {
  const match = new RegExp(`\\b${field}=(-?\\d+)`).exec(line);
  return match ? Number(match[1]) : null;
}

function parseCensusLines(text) {
  const samples = [];
  for (const rawLine of text.split(/\r?\n/)) {
    if (!rawLine.includes(CENSUS_TOKEN)) continue;
    const legacy = readField(rawLine, "legacy");
    const unwrapped = readField(rawLine, "unwrapped");
    const clean = readField(rawLine, "clean");
    const keys = readField(rawLine, "keys");
    if (legacy === null) continue;
    const stateMatch = /\bstate=([A-Z_]+)/.exec(rawLine);
    samples.push({
      state: stateMatch ? stateMatch[1] : "UNKNOWN",
      keys: keys ?? 0,
      legacy,
      unwrapped: unwrapped ?? 0,
      clean: clean ?? 0,
    });
  }
  return samples;
}

function main() {
  const options = parseArgs(process.argv);
  if (options.error) {
    console.error(`codec_rewrite_completion: ${options.error}`);
    process.exit(2);
  }

  let logFiles = options.logFiles;
  if (logFiles.length === 0) {
    logFiles = DEFAULT_LOG_CANDIDATES.filter((rel) => fs.existsSync(path.join(root, rel)));
  }

  const readFiles = [];
  const missingFiles = [];
  let combined = "";
  for (const rel of logFiles) {
    const abs = path.isAbsolute(rel) ? rel : path.join(root, rel);
    if (!fs.existsSync(abs)) {
      missingFiles.push(rel);
      continue;
    }
    combined += `\n${fs.readFileSync(abs, "utf8")}`;
    readFiles.push(rel);
  }

  const samples = parseCensusLines(combined);
  const profiles = samples.length;
  const legacyPending = samples.filter((s) => s.legacy > 0).length;
  const rewriteComplete = profiles - legacyPending;
  const unwrappedPending = samples.filter((s) => s.legacy === 0 && s.unwrapped > 0).length;

  // Basis points, floored: 9899bp must not read as "99%" and unlock the gate.
  const completionBp = profiles > 0 ? Math.floor((rewriteComplete * 10000) / profiles) : 0;

  const result = {
    ok: true,
    measurement: "LOG_DERIVED_SAMPLE",
    logFiles: readFiles,
    missingLogFiles: missingFiles,
    profilesSampled: profiles,
    rewriteCompleteProfiles: rewriteComplete,
    legacyPendingProfiles: legacyPending,
    unwrappedPendingProfiles: unwrappedPending,
    completionBp,
    completionPercent: completionBp / 100,
    sampleSufficient: profiles >= options.minSamples,
    minSamples: options.minSamples,
    caveat:
      "Log-derived lower bound: covers only profiles loaded in the sampled sessions. "
      + "Not a population census — do not authorize LEGACY_CODEC_SUNSET_ENABLED=1 from this alone.",
    failures: [],
  };

  if (profiles === 0) {
    // No census lines is NOT a failure: the gate runs on commits that never entered Play.
    // It is reported as an explicitly unmeasured state so it can never be read as 100%.
    result.measurement = "NO_SAMPLE";
    result.note =
      `No '${CENSUS_TOKEN}' lines found. Capture Play normal logs to a file and pass --log <path>. `
      + "completionBp=0 here means UNMEASURED, not 0% complete.";
  }

  console.log(JSON.stringify(result, null, 2));
  if (result.failures.length > 0) process.exitCode = 1;
}

main();
