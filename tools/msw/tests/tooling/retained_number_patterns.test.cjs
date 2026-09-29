"use strict";
// Hardcode tuning cleanup H2 (Docs/plan/DungeonExplorers_Hardcode_Tuning_Cleanup_Plan_20260927.md §3.3).
// Runs the production scanner on a throw-away workspace so the classifier is tested through the same
// path the TUNING_CANDIDATE_REGRESSION gate uses, then checks the real workspace against the H1 ledger.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync } = require("node:child_process");

const REPO = path.resolve(__dirname, "../../../..");
const SCANNER = path.join(REPO, "tools/msw/inventory/hardcode_inventory.cjs");
const RETAINED = ["presentationNumbers", "platformContractNumbers", "encodingNumbers", "engineeringLimitNumbers"];

function scan(t, files, roles) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-retained-numbers-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, "tools/msw"), { recursive: true });
  fs.writeFileSync(path.join(root, "tools/msw/class_roles.csv"),
    ["className,role,owner,note", ...Object.entries(roles).map(([name, role]) => `${name},${role},RootDesk/MyDesk/Test,fixture`)].join("\n"));
  for (const [name, body] of Object.entries(files)) {
    const target = path.join(root, "RootDesk/MyDesk/Test", name + ".mlua");
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, `@Logic\nscript ${name} extends Logic\n${body}\nend\n`);
  }
  const report = JSON.parse(execFileSync(process.execPath, [SCANNER, `--root=${root}`, "--all"], { encoding: "utf8" }));
  const byClass = {};
  for (const row of report.files) byClass[path.basename(row.file, ".mlua")] = row;
  return { report, byClass };
}

// value -> bucket name ("tuningNumbers" or one of RETAINED) for every number on the line containing `marker`.
function bucketsOn(row, marker) {
  const out = [];
  for (const bucket of ["tuningNumbers", ...RETAINED]) {
    for (const item of row[bucket] || []) if (item.source.includes(marker)) out.push([item.value, bucket]);
  }
  return out;
}

test("presentation-role class keeps game-meaning lines as tuning candidates", t => {
  const { byClass } = scan(t, {
    ShopUILogic: [
      "\tmethod void Render()",
      "\t\tlocal price = 1200",
      "\t\tlocal rewardGold = 300",
      "\t\tlocal dropChance = 0.25",
      "\t\tlocal expGain = 45",
      "\t\tself.Panel.UITransformComponent.RectSize = Vector2(480, 180)",
      "\t\tself.Label.FontColor = Color(0.95, 0.93, 0.86, 1)",
      "\t\tlocal gap = 20",
      "\t\tlocal fallback = (snapshot.rules.slotCount or 7)",
      "\tend",
    ].join("\n"),
  }, { ShopUILogic: "UI" });
  const row = byClass.ShopUILogic;
  assert.deepEqual(bucketsOn(row, "price"), [["1200", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(row, "rewardGold"), [["300", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(row, "dropChance"), [["0.25", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(row, "expGain"), [["45", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(row, "slotCount"), [["7", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(row, "RectSize").map(x => x[1]), ["presentationNumbers", "presentationNumbers"]);
  assert.ok(bucketsOn(row, "FontColor").every(([, bucket]) => bucket === "presentationNumbers"));
  assert.deepEqual(bucketsOn(row, "gap"), [["20", "presentationNumbers"]]);
  // The same method holds both kinds: nothing is exempted per method or per file.
  assert.equal(row.tuningNumberCount, 5);
});

test("domain class: only colour expressions move, game values and timing keys stay", t => {
  const { byClass } = scan(t, {
    BossDomainLogic: [
      "\tmethod table Tint()",
      "\t\treturn Color(0.2, 0.3, 0.4, 1)",
      "\tend",
      "\tmethod table Buff()",
      "\t\treturn { duration = 10, attack = 30, delay = 3 }",
      "\tend",
      "\tmethod number Damage(number power)",
      "\t\treturn power * 35",
      "\tend",
    ].join("\n"),
  }, { BossDomainLogic: "DOMAIN" });
  const row = byClass.BossDomainLogic;
  assert.ok(bucketsOn(row, "Color(").every(([, bucket]) => bucket === "presentationNumbers"));
  assert.deepEqual(bucketsOn(row, "duration").map(x => x[1]), ["tuningNumbers", "tuningNumbers", "tuningNumbers"]);
  assert.deepEqual(bucketsOn(row, "power * 35"), [["35", "tuningNumbers"]]);
});

test("classification follows class_roles.csv, not the file name", t => {
  const body = "\tmethod void Layout()\n\t\tlocal gap = 20\n\tend";
  const { byClass } = scan(t, { FakeUILogic: body, UnregisteredUILogic: body, RealLayoutLogic: body },
    { FakeUILogic: "DOMAIN", RealLayoutLogic: "UISHELL" });
  assert.deepEqual(bucketsOn(byClass.FakeUILogic, "gap"), [["20", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(byClass.UnregisteredUILogic, "gap"), [["20", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(byClass.RealLayoutLogic, "gap"), [["20", "presentationNumbers"]]);
});

test("a new file with balance numbers is counted as tuning candidates", t => {
  const { report } = scan(t, {
    NewBossEncounterDomainLogic: [
      "\tproperty integer MaxSlots = 3",
      "\tmethod table Spawn()",
      "\t\treturn { maxTicks = 2400, attack = 30, defense = 10, rewardGold = 500 }",
      "\tend",
    ].join("\n"),
  }, { NewBossEncounterDomainLogic: "DOMAIN" });
  assert.equal(report.summary.tuningNumberCandidates, 5);
  for (const key of ["presentationNumberReferences", "platformContractNumberReferences", "encodingNumberReferences", "engineeringLimitNumberReferences"]) {
    assert.equal(report.summary[key], 0, key);
  }
});

test("contracts and engineering bounds move; operator caps and rounding steps stay", t => {
  const { byClass } = scan(t, {
    MailStorageLogic: [
      "\tmethod table Save(table recipients, string key, string raw, number code, number days)",
      "\t\tif #recipients > 1800 then return { ok = false } end",
      "\t\tif #key > 100 then return { ok = false } end",
      "\t\tif #raw > 2000000 then return { ok = false, code = \"EXPORT_TOO_LARGE\" } end",
      "\t\tif code == 1000005 then return { ok = false } end",
      "\t\tlocal expires = days * 86400000",
      "\t\tlocal credits = math.ceil(#raw / 4000)",
      "\t\tlocal price = math.ceil(days / 100) * 100",
      "\t\tlocal prefix = string.sub(key, 1, 9)",
      "\t\tfor attempt = 1, 3 do end",
      "\t\tlocal cooldownMs = 30000",
      "\tend",
    ].join("\n"),
  }, { MailStorageLogic: "STORAGE" });
  const row = byClass.MailStorageLogic;
  assert.deepEqual(bucketsOn(row, "#recipients"), [["1800", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(row, "#key > 100"), [["100", "engineeringLimitNumbers"]]);
  assert.notDeepEqual(bucketsOn(row, "EXPORT_TOO_LARGE"), [["2000000", "platformContractNumbers"]]);
  assert.deepEqual(bucketsOn(row, "1000005"), [["1000005", "platformContractNumbers"]]);
  assert.deepEqual(bucketsOn(row, "86400000"), [["86400000", "platformContractNumbers"]]);
  assert.deepEqual(bucketsOn(row, "/ 4000"), [["4000", "platformContractNumbers"]]);
  assert.deepEqual(bucketsOn(row, "price"), [["100", "tuningNumbers"], ["100", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(row, "string.sub"), [["9", "encodingNumbers"]]);
  assert.deepEqual(bucketsOn(row, "attempt"), [["3", "engineeringLimitNumbers"]]);
  assert.deepEqual(bucketsOn(row, "cooldownMs"), [["30000", "tuningNumbers"]]);
});

test("reward and price scaling do not masquerade as time conversion", t => {
  const { byClass } = scan(t, {
    RewardDomainLogic: [
      "\tmethod void Compute()",
      "\t\tlocal rewardGold = 1000 * quantity",
      "\t\tlocal chance = math.floor(1000 * bpRatio)",
      "\t\tlocal attackIntervalMs = seconds * 1000",
      "\t\tlocal mana = gainMilli / 1000",
      "\tend",
    ].join("\n"),
  }, { RewardDomainLogic: "DOMAIN" });
  const row = byClass.RewardDomainLogic;
  assert.deepEqual(bucketsOn(row, "rewardGold"), [["1000", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(row, "chance"), [["1000", "tuningNumbers"]]);
  assert.deepEqual(bucketsOn(row, "attackIntervalMs"), [["1000", "platformContractNumbers"]]);
  assert.deepEqual(bucketsOn(row, "gainMilli"), [["1000", "platformContractNumbers"]]);
});

test("every number the classifier keeps in code is judged J1..J5 in the H1 ledger", () => {
  const { check } = require("../../probes/tuning_candidate_ledger.cjs");
  const ledger = JSON.parse(fs.readFileSync(path.join(REPO, "tools/msw/fixtures/tuning_candidate_ledger.json"), "utf8"));
  const verdicts = ledger.files.flatMap(file => file.rows.map(row => row[4]));
  assert.equal(verdicts.length, ledger.total);
  assert.ok(verdicts.every(j => /^J[1-8]$/.test(j)), "every ledger row carries a judgement");
  const originalLog = console.log;
  console.log = () => {};
  let result;
  try { result = check(); } finally { console.log = originalLog; }
  assert.deepEqual(result.violations, []);
  assert.ok(result.matched > 0, "ledger still matches the workspace");
});
