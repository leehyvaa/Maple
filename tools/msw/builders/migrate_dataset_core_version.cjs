#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { walkFiles, readExpectedCoreVersion } = require("../lib/locale_catalog.cjs");
const { invariant, parseGenerationArgs, finalizeOutputs } = require("./dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const DATA_ROOT = path.join(ROOT, "RootDesk", "MyDesk", "Data");
const expectedCoreVersion = readExpectedCoreVersion(ROOT);
const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: DATA_ROOT });
const wrappers = [
  ...walkFiles(DATA_ROOT, ".userdataset"),
  ...walkFiles(DATA_ROOT, ".localedataset"),
].sort((left, right) => left.localeCompare(right, "en"));
const outputs = new Map();
const versions = {};

for (const wrapperPath of wrappers) {
  const original = fs.readFileSync(wrapperPath, "utf8");
  const metadata = JSON.parse(original);
  const current = metadata.CoreVersion || "";
  versions[current] = (versions[current] || 0) + 1;
  const matches = [...original.matchAll(/"CoreVersion"\s*:\s*"([^"]*)"/g)];
  invariant(matches.length === 1, `${path.relative(ROOT, wrapperPath)}: expected exactly one CoreVersion field`);
  const output = original.replace(matches[0][0], matches[0][0].replace(matches[0][1], expectedCoreVersion));
  JSON.parse(output);
  outputs.set(path.relative(DATA_ROOT, wrapperPath).replaceAll("\\", "/"), output);
}

const generation = finalizeOutputs({
  liveDir: DATA_ROOT,
  outputs,
  mode,
  label: "dataset-core-version-migration",
});
console.log(JSON.stringify({
  ok: true,
  expectedCoreVersion,
  wrappers: wrappers.length,
  versions,
  generation,
}, null, 2));
