"use strict";
// master/manifest.json pins a sha256 for every master/ file and every schemas/ contract. Those hashes
// are the only thing proving "the file the gate audited is the file that is committed", so a stale
// hash is a silent hole, not a cosmetic problem (audit_release reports it as MASTER_FILE_HASH).
//
// Hashes are recomputed, never invented: this tool only re-reads what is on disk. Review the diff -
// a hash moving for a file you did not intend to change means something else edited it.
//
// Usage: node tools/msw/builders/refresh_master_manifest_hashes.cjs [--check]
//   --check  report stale entries, write nothing (exit 1 when any are stale).

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { atomicReplace } = require("./dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const TARGET = path.join(ROOT, "master/manifest.json");
const checkOnly = process.argv.includes("--check");

const text = fs.readFileSync(TARGET, "utf8");
const manifest = JSON.parse(text);
const stale = [];
const missing = [];

for (const entry of [...(manifest.files || []), ...(manifest.contracts || [])]) {
  const absolute = path.join(ROOT, entry.path);
  if (!fs.existsSync(absolute)) {
    missing.push(entry.path);
    continue;
  }
  const actual = crypto.createHash("sha256").update(fs.readFileSync(absolute)).digest("hex");
  if (actual === entry.sha256) continue;
  stale.push({ path: entry.path, recorded: entry.sha256, actual });
  entry.sha256 = actual;
}

if (missing.length > 0) {
  throw new Error(`[refresh-master-manifest] manifest declares missing files: ${missing.join(", ")}`);
}

// The manifest is hand-readable JSON with two-space indent; keep that shape so the diff is hash-only.
const next = `${JSON.stringify(manifest, null, 2)}\n`;
const wouldChange = next !== text;

if (checkOnly) {
  console.log(JSON.stringify({ ok: !wouldChange, stale }, null, 2));
  process.exitCode = wouldChange ? 1 : 0;
} else {
  if (wouldChange) atomicReplace(TARGET, Buffer.from(next, "utf8"));
  console.log(JSON.stringify({ ok: true, written: wouldChange, stale }, null, 2));
}
