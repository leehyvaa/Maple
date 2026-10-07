"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { execFileSync } = require("node:child_process");
const { codecAlgorithmNumberReason: reason } = require("../../lib/codec_algorithm_numbers.cjs");
const FILE = "RootDesk/MyDesk/Shared/Persistence/PersistenceTextKeyCodecLogic.mlua";
test("codec identities exclude only exact Base64 and Adler formulas while budgets stay reviewable", () => {
  assert.equal(reason(FILE, "Packed8191Adler32", "local modulus = 65521", "65521"), "adler32-field-identity");
  const formula = "local v2 = (b1 % 4) * 16 + math.floor(b2 / 16)";
  for (const n of ["4", "16"]) assert.equal(reason(FILE, "Packed8191Base64Encode", formula, n), "base64-bit-packing-identity");
  assert.equal(reason(FILE, "Packed8191Base64Encode", formula.replace("* 16", "* 15"), "16"), "");
  assert.equal(reason(FILE, "AnotherMethod", formula, "16"), "");
  assert.equal(reason(FILE.replace("TextKey", "Another"), "Packed8191Base64Encode", formula, "16"), "");
  assert.equal(reason(FILE, "Packed8191Base64Encode", formula + "; local maxBase64 = 280000", "16"), "");
  for (const [method, line, value] of [
    ["Packed8191Base64Encode", "local maxBase64 = 280000", "280000"],
    ["Packed8191Decompress", "local maxDecoded = 280000", "280000"],
    ["Packed8191Decompress", "if #chunk >= 512 then", "512"],
    ["Packed8191Compress", "local maxComparisons = 4000000", "4000000"],
    ["Packed8191Adler32", "local timeout = 65521", "65521"],
  ]) assert.equal(reason(FILE, method, line, value), "", line);

  // Exercise the production scanner as well, not only a duplicate test parser.
  const report = JSON.parse(execFileSync(process.execPath, [
    "tools/msw/inventory/hardcode_inventory.cjs", "--name=PersistenceTextKeyCodecLogic",
  ], { encoding: "utf8" }));
  const row = report.files.find(r => r.file === FILE);
  const lines = fs.readFileSync(FILE, "utf8").split(/\r?\n/);
  for (const [source, value] of [
    ["local modulus = 65521", "65521"],
    [formula, "16"],
    ["local chunk = string.char(v1 * 4 + math.floor(v2 / 16))", "16"],
  ]) {
    const line = lines.findIndex(x => x.trim() === source) + 1;
    assert.ok(line > 0);
    assert.ok(row.algorithmNumbers.some(x => x.line === line && x.value === value));
    assert.ok(!row.tuningNumbers.some(x => x.line === line && x.value === value));
  }
  for (const value of ["1048576", "280000", "210000", "512"]) {
    // Current exact J4 registrations retain these reviewed encoding limits.
    // They must never inherit the broader mathematical-identity classification.
    assert.ok(row.registeredExceptionNumbers.some(x => x.value === value && x.judgement === "J4"),
      `explicitly reviewed encoding budget ${value}`);
    assert.ok(!row.algorithmNumbers.some(x => x.value === value), `budget is not an identity ${value}`);
  }
});
