"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { test } = require("node:test");
const { buildLoadingCatalogs } = require("../builders/write_loading_catalogs.cjs");
const { parseCsvText, serializeCsv, finalizeOutputs } = require("../builders/dataset_generation_support.cjs");

test("loading generation preserves unrelated multiline records and registers its dataset atomically", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-loading-generation-"));
  const liveDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
  fs.mkdirSync(liveDir, { recursive: true });
  try {
    const other = { Key:"ui.other", Source:"TEST", Note:'a, "quoted" note',
      ko:"첫째\nui.loading.not_a_key\r\n마지막", en:'First\r\nlast, "quoted"' };
    const input = new Map([
      ["LocaleAdventureData.csv", serializeCsv(["Key","Source","Note","ko","en"],
        [other, {Key:"ui.loading.startup",Source:"OLD",Note:"",ko:"old",en:"old"}], {bom:true,newline:"\r\n"})],
      ["ContentLocaleKeys.csv", "localeKey\nui.other\n"],
      ["DataSetManifestData.csv", "dataSetName,category,primaryKey,minRows,cardinalityMode,maintainerNote\n"
        + "DataSetManifestData,SYSTEM,dataSetName,1,EXACT,Central catalog\n"],
      ["LoadingScreenData.userdataset", '{"existingId":"keep-me"}\n'],
    ]);
    for (const [file, content] of input) fs.writeFileSync(path.join(liveDir,file),content,"utf8");
    const outputs = buildLoadingCatalogs(root);
    const dry = finalizeOutputs({liveDir, outputs, mode:{mode:"dry-run"}, label:"loading-regression"});
    assert.equal(dry.mode,"dry-run");
    for (const [file, content] of input) assert.equal(fs.readFileSync(path.join(liveDir,file),"utf8"),content);
    assert.equal(fs.existsSync(path.join(liveDir,"LoadingScreenData.csv")),false);
    const locale = parseCsvText(outputs.get("LocaleAdventureData.csv"));
    assert.deepEqual(locale.rows.find(row=>row.Key===other.Key),other);
    assert.ok(outputs.get("LocaleAdventureData.csv").startsWith("\uFEFF"));
    const manifest = parseCsvText(outputs.get("DataSetManifestData.csv"));
    assert.equal(manifest.rows.find(row=>row.dataSetName==="DataSetManifestData").minRows,"2");
    assert.equal(manifest.rows.find(row=>row.dataSetName==="LoadingScreenData").primaryKey,"themeId");
    assert.equal(parseCsvText(outputs.get("LoadingScreenData.csv")).rows.length,5);
    assert.equal(parseCsvText(outputs.get("LoadingTipData.csv")).rows.length,14);
    assert.equal(outputs.has("LoadingScreenData.userdataset"),false);
    finalizeOutputs({liveDir,outputs,mode:{mode:"publish"},label:"loading-regression"});
    const second = finalizeOutputs({liveDir,outputs:buildLoadingCatalogs(root),mode:{mode:"dry-run"}});
    assert.deepEqual(second.changed,[]);
    assert.equal(fs.readFileSync(path.join(liveDir,"LoadingScreenData.userdataset"),"utf8"),input.get("LoadingScreenData.userdataset"));
  } finally {
    fs.rmSync(root, {recursive:true,force:true});
  }
});

test("loading generation fails before writing when an input CSV is malformed", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-loading-generation-"));
  const liveDir = path.join(root,"RootDesk/MyDesk/Data/Catalogs");
  fs.mkdirSync(liveDir,{recursive:true});
  try {
    fs.writeFileSync(path.join(liveDir,"LoadingScreenData.userdataset"),"{}");
    const malformed = 'Key,Source,Note,ko,en\nx,TEST,,"unterminated\n';
    fs.writeFileSync(path.join(liveDir,"LocaleAdventureData.csv"),malformed);
    assert.throws(()=>buildLoadingCatalogs(root),/unterminated/);
    assert.equal(fs.existsSync(path.join(liveDir,"LoadingScreenData.csv")),false);
    assert.equal(fs.readFileSync(path.join(liveDir,"LocaleAdventureData.csv"),"utf8"),malformed);
  } finally {
    fs.rmSync(root,{recursive:true,force:true});
  }
});
