#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const assert = require("node:assert/strict");
const { loadLocaleCatalog } = require("./lib/locale_catalog.cjs");
const { evaluateLocaleRoutes } = require("./lib/locale_partition_contract.cjs");

const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), "locale-catalog-regression-"));
const catalogRoot = path.join(tempRoot, "RootDesk", "MyDesk", "Data", "Catalogs");
fs.mkdirSync(path.join(tempRoot, "Environment"), { recursive: true });
fs.mkdirSync(catalogRoot, { recursive: true });
fs.writeFileSync(path.join(tempRoot, "Environment", "config"), JSON.stringify({ CoreVersion: "26.7.0.0" }));
fs.writeFileSync(path.join(catalogRoot, "LanguageOptionData.csv"), "localeId,enabled\r\nko,true\r\nen,true\r\n");

function metadata(name, id) {
  return {
    Id: "",
    GameId: "",
    EntryKey: `localedataset://${id}`,
    ContentType: "x-mod/localedataset",
    Content: "",
    Usage: 0,
    UsePublish: 1,
    UseService: 1,
    CoreVersion: "26.7.0.0",
    StudioVersion: "0.1.0.0",
    DynamicLoading: 0,
    ContentProto: { Use: "Json", Json: { name, id, serveronly: false, syncDataSetWebUrl: "", dynamicloading: 0 } },
  };
}

function writeDataset(name, id, rows, headers = ["Key", "Source", "Note", "ko", "en"]) {
  fs.writeFileSync(path.join(catalogRoot, `${name}.localedataset`), `${JSON.stringify(metadata(name, id), null, 2)}\n`);
  const escape = (value) => {
    const text = String(value);
    return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
  };
  const lines = [headers, ...rows].map((row) => row.map(escape).join(","));
  fs.writeFileSync(path.join(catalogRoot, `${name}.csv`), `\uFEFF${lines.join("\r\n")}\r\n`);
}

function clearDatasets() {
  for (const file of fs.readdirSync(catalogRoot)) {
    if (file.endsWith(".localedataset") || (file.endsWith(".csv") && file !== "LanguageOptionData.csv")) {
      fs.rmSync(path.join(catalogRoot, file));
    }
  }
}

function hasDiagnostic(catalog, prefix) {
  return catalog.diagnostics.some((item) => item.startsWith(prefix));
}

const results = [];
function test(name, body) {
  clearDatasets();
  body();
  results.push(name);
}

try {
  test("single dataset", () => {
    writeDataset("LocaleData", "11111111-1111-4111-8111-111111111111", [
      ["ui.asset.alpha", "UI_ALPHA", "note", "알파", "Alpha"],
    ]);
    const catalog = loadLocaleCatalog(catalogRoot, { rootDir: tempRoot, strict: true });
    assert.equal(catalog.datasets.length, 1);
    assert.equal(catalog.byKey.get("ui.asset.alpha").en, "Alpha");
  });

  test("deterministic multi-dataset union", () => {
    writeDataset("ZLocale", "22222222-2222-4222-8222-222222222222", [
      ["ui.asset.zeta", "UI_ZETA", "note, quoted", "제타", "Zeta"],
    ]);
    writeDataset("ALocale", "33333333-3333-4333-8333-333333333333", [
      ["ui.asset.alpha", "UI_ALPHA", "note", "알파", "Alpha"],
    ]);
    const catalog = loadLocaleCatalog(catalogRoot, { rootDir: tempRoot, strict: true });
    assert.deepEqual(catalog.datasets.map((dataset) => dataset.datasetName), ["ALocale", "ZLocale"]);
    assert.equal(catalog.entries.length, 2);
  });

  test("cross-file duplicate", () => {
    writeDataset("ALocale", "44444444-4444-4444-8444-444444444444", [["ui.asset.same", "A", "note", "가", "A"]]);
    writeDataset("BLocale", "55555555-5555-4555-8555-555555555555", [["ui.asset.same", "B", "note", "나", "B"]]);
    assert(hasDiagnostic(loadLocaleCatalog(catalogRoot, { rootDir: tempRoot }), "LOCALE_KEY_DUPLICATE_CROSS_FILE:"));
  });

  test("metadata identity collisions", () => {
    writeDataset("ALocale", "66666666-6666-4666-8666-666666666666", [["ui.asset.a", "A", "note", "가", "A"]]);
    writeDataset("BLocale", "77777777-7777-4777-8777-777777777777", [["ui.asset.b", "B", "note", "나", "B"]]);
    const bPath = path.join(catalogRoot, "BLocale.localedataset");
    const b = JSON.parse(fs.readFileSync(bPath, "utf8"));
    b.ContentProto.Json.name = "ALocale";
    b.ContentProto.Json.id = "66666666-6666-4666-8666-666666666666";
    b.EntryKey = "localedataset://66666666-6666-4666-8666-666666666666";
    fs.writeFileSync(bPath, JSON.stringify(b));
    const catalog = loadLocaleCatalog(catalogRoot, { rootDir: tempRoot });
    assert(hasDiagnostic(catalog, "LOCALE_DATASET_DECLARED_NAME_DUPLICATE:"));
    assert(hasDiagnostic(catalog, "DATASET_UUID_DUPLICATE:"));
  });

  test("missing pair and language drift", () => {
    writeDataset("ALocale", "88888888-8888-4888-8888-888888888888", [["ui.asset.a", "A", "note", "가", "A"]]);
    fs.writeFileSync(path.join(catalogRoot, "Missing.localedataset"), JSON.stringify(metadata("Missing", "99999999-9999-4999-8999-999999999999")));
    writeDataset("Drift", "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", [["ui.asset.b", "B", "note", "나", "B"]], ["Key", "Source", "Note", "en", "ko"]);
    const catalog = loadLocaleCatalog(catalogRoot, { rootDir: tempRoot });
    assert(hasDiagnostic(catalog, "LOCALE_DATASET_PAIR_MISSING:"));
    assert(hasDiagnostic(catalog, "LOCALE_LANGUAGE_COLUMNS_DRIFT:"));
  });

  test("sortedness", () => {
    writeDataset("LocaleData", "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", [
      ["ui.asset.z", "Z", "note", "제트", "Z"],
      ["ui.asset.a", "A", "note", "에이", "A"],
    ]);
    assert(hasDiagnostic(loadLocaleCatalog(catalogRoot, { rootDir: tempRoot }), "LOCALE_KEY_UNSORTED:"));
    assert.throws(() => loadLocaleCatalog(catalogRoot, { rootDir: tempRoot, strict: true }), /LOCALE_KEY_UNSORTED:/);
  });

  test("empty translations remain strict failures without rewriting input", () => {
    for (const locale of ["ko", "en"]) {
      writeDataset("LocaleData", "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", [
        ["ui.asset.label", "LABEL", "note", locale === "ko" ? "" : "문구", locale === "en" ? "" : "Label"],
      ]);
      const file = path.join(catalogRoot, "LocaleData.csv");
      const before = fs.readFileSync(file);
      const catalog = loadLocaleCatalog(catalogRoot, { rootDir: tempRoot });
      assert(catalog.diagnostics.some(item => item.startsWith("LOCALE_VALUE_EMPTY:")
        && item.endsWith(`:locale=${locale}`)));
      assert.throws(() => loadLocaleCatalog(catalogRoot, { rootDir: tempRoot, strict: true }), /LOCALE_VALUE_EMPTY:/);
      assert.deepEqual(fs.readFileSync(file), before);
    }
  });

  test("routing coverage and ambiguity", () => {
    const entries = [
      { key: "owned.one", datasetName: "LocaleData", csvLabel: "fixture.csv", rowNumber: 2 },
      { key: "orphan", datasetName: "LocaleData", csvLabel: "fixture.csv", rowNumber: 3 },
      { key: "owned.overlap", datasetName: "LocaleData", csvLabel: "fixture.csv", rowNumber: 4 },
    ];
    const contract = {
      layout: "single",
      singleDataset: "LocaleData",
      targets: ["One", "Two"],
      rules: [
        { id: "one", owner: "One", target: "One", prefixes: ["owned."] },
        { id: "two", owner: "Two", target: "Two", prefixes: ["owned.overlap"] },
      ],
    };
    const report = evaluateLocaleRoutes(entries, contract);
    assert(report.diagnostics.some((item) => item.startsWith("LOCALE_ROUTE_UNOWNED:orphan:")));
    assert(report.diagnostics.some((item) => item.startsWith("LOCALE_ROUTE_AMBIGUOUS:owned.overlap:")));
  });

  test("partitioned layout inventory", () => {
    const entries = [
      { key: "one.key", datasetName: "One", csvLabel: "One.csv", rowNumber: 2 },
      { key: "two.key", datasetName: "Wrong", csvLabel: "Wrong.csv", rowNumber: 2 },
    ];
    const contract = {
      layout: "partitioned",
      targets: ["One", "Two"],
      retiredDatasets: ["Legacy"],
      rules: [
        { id: "one", owner: "One", target: "One", prefixes: ["one."] },
        { id: "two", owner: "Two", target: "Two", prefixes: ["two."] },
      ],
    };
    const report = evaluateLocaleRoutes(entries, contract, { datasetNames: ["One", "Wrong", "Legacy"] });
    assert(report.diagnostics.some((item) => item.startsWith("LOCALE_ROUTE_WRONG_FILE:two.key:")));
    assert(report.diagnostics.includes("LOCALE_LAYOUT_DATASET_MISSING:Two"));
    assert(report.diagnostics.includes("LOCALE_LAYOUT_DATASET_UNEXPECTED:Wrong"));
  });

  console.log(JSON.stringify({ ok: true, tests: results.length, results }, null, 2));
} finally {
  fs.rmSync(tempRoot, { recursive: true, force: true });
}
