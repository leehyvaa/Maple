#!/usr/bin/env node
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const support = require("./builders/dataset_generation_support.cjs");
const { execFileSync } = require("node:child_process");

// W10 compatibility oracle: the pre-change physical-line parser. This intentionally
// does not support multiline cells; use it only for the existing single-line corpus.
function legacyParse(text) {
  const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/);
  while (lines.length > 0 && lines.at(-1) === "") lines.pop();
  const headers = support.parseCsvLine(lines[0]);
  const rows = lines.slice(1).map((line) => {
    const values = support.parseCsvLine(line);
    assert.equal(values.length, headers.length);
    return Object.fromEntries(headers.map((header, index) => [header, values[index]]));
  });
  return { headers, rows };
}

function csvPaths(directory) {
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const file = path.join(directory, entry.name);
    return entry.isDirectory() ? csvPaths(file) : entry.name.endsWith(".csv") ? [file] : [];
  }).sort();
}

function runRegression() {
  const results = [];
  function test(name, body) {
    body();
    results.push(name);
  }
  const { parseCsvText, parseCsvLine, serializeCsv, existingTextFormat } = support;
  const shape = ({ headers, rows }) => ({ headers, rows });

  test("public dataset wrappers retain client publication metadata", () => {
    const directory = path.resolve(__dirname, "../../RootDesk/MyDesk/Data/Catalogs");
    for (const name of fs.readdirSync(directory).filter((entry) => entry.endsWith(".userdataset"))) {
      const wrapper = JSON.parse(fs.readFileSync(path.join(directory, name), "utf8"));
      if (wrapper.ContentProto.Json.serveronly === false) {
        assert.equal(wrapper.UseService, 0, `${name}: public dataset has server-only entry metadata`);
        assert.equal(wrapper.UsePublish, 1, `${name}: public dataset excluded from publication`);
      }
    }
  });

  test("loading builder preserves multiline locales and supports read-only generation", () => {
    execFileSync(process.execPath, ["--test", path.join(__dirname,"tests/tooling/loading_catalog_generation.test.cjs")],
      {encoding:"utf8"});
  });

  test("literal multiline records preserve LF, CRLF, CR and escaped quotes", () => {
    const input = '\uFEFFid,text,empty\r\none,"첫째\n둘째\r\n셋째\r넷째, ""인용""",\r\ntwo,끝,\r\n';
    assert.deepEqual(shape(parseCsvText(input)), {
      headers: ["id", "text", "empty"],
      rows: [
        { id: "one", text: '첫째\n둘째\r\n셋째\r넷째, "인용"', empty: "" },
        { id: "two", text: "끝", empty: "" },
      ],
    });
  });

  test("round trip preserves cells across all BOM, newline and EOF formats", () => {
    const headers = ["id", "text", "empty"];
    const cells = ["한글", "", "쉼표,포함", '"따옴표"', " 앞뒤 ", "\t탭\t",
      "첫째\n둘째", "첫째\r\n둘째", "첫째\r둘째", '\n"끝"\n', "\n", "\r\n"];
    const rows = cells.map((text, index) => ({ id: String(index), text, empty: "" }));
    for (const bom of [false, true]) {
      for (const newline of ["\n", "\r\n"]) {
        for (const finalNewline of [false, true]) {
          const format = { bom, newline, finalNewline };
          const encoded = serializeCsv(headers, rows, format);
          assert.deepEqual(shape(parseCsvText(encoded)), { headers, rows });
          assert.equal(encoded.startsWith("\uFEFF"), bom);
          assert.equal(encoded.endsWith(newline), finalNewline);
          const parsed = parseCsvText(encoded);
          assert.equal(serializeCsv(parsed.headers, parsed.rows, format), encoded);
        }
      }
    }
  });

  test("single-column empty rows are not mistaken for trailing blank records", () => {
    const rows = [{ value: "" }, { value: "x" }, { value: "" }, { value: "" }];
    for (const finalNewline of [false, true]) {
      assert.deepEqual(parseCsvText(serializeCsv(["value"], rows, { finalNewline })).rows, rows);
    }
    assert.equal(serializeCsv(["value"], [{ value: "" }]), 'value\n""\n');
  });

  test("multiline headers and quoted record boundaries", () => {
    const headers = ["key", "header\ntext"];
    const rows = [{ key: "one", "header\ntext": '"\n"' }];
    assert.deepEqual(shape(parseCsvText(serializeCsv(headers, rows))), { headers, rows });
    assert.deepEqual(parseCsvLine('"a""b",,"c,d"'), ['a"b', "", "c,d"]);
    assert.deepEqual(parseCsvText('id,text\n1,""\n2,""""').rows,
      [{ id: "1", text: "" }, { id: "2", text: '"' }]);
  });

  test("empty and malformed records remain errors", () => {
    for (const input of ["", "\uFEFF\r\n\r\n"]) assert.throws(() => parseCsvText(input), /CSV is empty/);
    assert.throws(() => parseCsvText("id,\nx,y"), /empty header/);
    assert.throws(() => parseCsvText("id,id\nx,y"), /duplicate headers/);
    assert.throws(() => parseCsvText('id,text\n1,"unfinished\ntext'), /unterminated quoted cell/);
    assert.throws(() => parseCsvText('id,text\n1,"""'), /unterminated quoted cell/);
    assert.throws(() => parseCsvText('id,text\n1,"a\nb"\n2', "fixture.csv"),
      /fixture\.csv: row 3 has 1 cells; expected 2/);
    assert.throws(() => parseCsvText("id,text\n\n2,x"), /row 2 has 1 cells/);
    assert.throws(() => parseCsvText("id,text\n1,x,y"), /has 3 cells; expected 2/);
  });

  test("header-only tables and historical trailing blank-record policy", () => {
    assert.deepEqual(shape(parseCsvText("id,text\r\n\r\n")), { headers: ["id", "text"], rows: [] });
    assert.deepEqual(parseCsvText("id,text\n1,x\n\n").rows, [{ id: "1", text: "x" }]);
    assert.deepEqual(parseCsvText('value\n""\n\n').rows, [{ value: "" }]);
    assert.equal(parseCsvText("id\nx", "fixture.csv").source, "fixture.csv");
  });

  const files = csvPaths(path.resolve(__dirname, "../../RootDesk/MyDesk"));
  assert(files.length > 0, "No project CSV files found");
  let rowCount = 0;
  let legacyCompared = 0;
  let generatorCompared = 0;
  let generatorDrift = [];
  try {
    const generatorPath = path.resolve(__dirname, "./builders/generate_content_datasets.cjs");
    const generatorSource = fs.readFileSync(generatorPath, "utf8");
    assert(generatorSource.includes("dataset_generation_support.cjs"),
      "Generator must serialize through dataset_generation_support.cjs");
    generatorCompared = 1;
  } catch (error) {
    generatorDrift = [String(error && error.message || error)];
  }
  test("all project CSV values, format options and deterministic serialization", () => {
    for (const file of files) {
      const bytes = fs.readFileSync(file);
      const text = bytes.toString("utf8");
      const parsed = parseCsvText(text, file);
      const format = existingTextFormat(file);
      // New multiline assets remain covered by round-trip checks when the corpus grows.
      if (![...parsed.headers, ...parsed.rows.flatMap(Object.values)].some((cell) => /[\r\n]/.test(cell))) {
        assert.deepEqual(shape(parsed), legacyParse(text), file);
        legacyCompared += 1;
      }
      const serialized = serializeCsv(parsed.headers, parsed.rows, format);
      // Current corpus output must remain byte-identical to the former writer.
      // The deliberate single-column empty-row fix is covered separately above.
      if (!parsed.rows.some((row) => parsed.headers.length === 1 && row[parsed.headers[0]] === "")) {
        const oldRecords = [parsed.headers, ...parsed.rows.map((row) => parsed.headers.map((header) => row[header]))];
        const oldText = `${format.bom ? "\uFEFF" : ""}${oldRecords.map((row) => row.map(support.csvCell).join(",")).join(format.newline)}${format.finalNewline ? format.newline : ""}`;
        assert.equal(serialized, oldText, `Writer byte compatibility: ${file}`);
      }
      const decoded = parseCsvText(serialized, file);
      assert.deepEqual(decoded, parsed, file);
      assert.equal(serializeCsv(decoded.headers, decoded.rows, format), serialized, file);
      assert.equal(serialized.startsWith("\uFEFF"), format.bom, file);
      assert.equal(serialized.endsWith("\n"), format.finalNewline, file);
      assert(fs.readFileSync(file).equals(bytes), `Read-only regression modified ${file}`);
      rowCount += parsed.rows.length;
    }
  });
  return { ok: generatorDrift.length === 0, tests: results.length, csvFiles: files.length,
    legacyCompared, rowCount, generatorCompared, generatorDrift, results };
}

if (require.main === module) console.log(JSON.stringify(runRegression(), null, 2));
module.exports = { runRegression };
