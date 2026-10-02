"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const cp = require("node:child_process");
const path = require("node:path");
const { textContractFailures, collectDynamicTextIds, isUserOwnedTextPath } = require("../../lib/ui_localization_contract.cjs");
const { mergeGeneratedLocaleRow, localeFormatFailures, loadLocaleCatalog } = require("../../lib/locale_catalog.cjs");
const { readCsv, serializeCsv } = require("../../builders/dataset_generation_support.cjs");
const { applyNativeLocalization } = require("../../builders/localize_authored_ui.cjs");
const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

test("engraving regeneration preserves current shop prices, copy and all locale columns", () => {
  const root=path.resolve(__dirname,"../../../..");
  const stage=fs.mkdtempSync(path.join(os.tmpdir(),"native-locale-engraving-"));
  try {
    cp.execFileSync(process.execPath,["tools/msw/builders/sync_magic_engraving_distribution.cjs","--staging-dir",stage],{cwd:root,encoding:"utf8"});
    for (const file of ["ShopProductData.csv","LocaleEconomyData.csv"]) {
      const live=fs.readFileSync(path.join(root,"RootDesk/MyDesk/Data/Catalogs",file));
      assert.deepEqual(fs.readFileSync(path.join(stage,file)),live,file);
    }
  } finally {
    assert(path.resolve(stage).startsWith(path.resolve(os.tmpdir())+path.sep+"native-locale-engraving-"));
    fs.rmSync(stage,{recursive:true,force:true});
  }
});

test("authored localization preserves layout and protects indexed names on regeneration", () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),"native-locale-regenerate-"));
  const savedLog=console.log;console.log=()=>{};
  try {
    const catalog=path.join(root,"RootDesk/MyDesk/Data/Catalogs");
    fs.mkdirSync(catalog,{recursive:true});fs.mkdirSync(path.join(root,"Environment"));fs.mkdirSync(path.join(root,"ui"));
    fs.writeFileSync(path.join(root,"Environment/config"),JSON.stringify({CoreVersion:"26.7.0.0"}));
    const id="99999999-9999-4999-8999-999999999999";
    fs.writeFileSync(path.join(catalog,"LocaleTest.localedataset"),JSON.stringify({EntryKey:"localedataset://"+id,
      ContentType:"x-mod/localedataset",CoreVersion:"26.7.0.0",ContentProto:{Json:{id,name:"LocaleTest",serveronly:false}}}));
    fs.writeFileSync(path.join(catalog,"LocaleTest.csv"),"Key,Source,Note,ko,en,zh-cn,zh-tw,ja,es\nui.name,이름,test,이름,Name,名字,名字,名前,Nombre\nui.title,제목,test,제목,Title,标题,標題,タイトル,Título\n");
    fs.writeFileSync(path.join(catalog,"LocalizedUIBindingData.csv"),"uiPath,localeKey,textMode,textField\n");
    const file=path.join(root,"ui/HeadquartersUI.ui");
    new UIBuilder("HeadquartersUI").text("Title","제목",{pos:[20,40],rect_size:[300,50],size:26})
      .text("PlayerNameText1","이름",{pos:[10,-40],rect_size:[200,50]}).write(file);
    const before=UIBuilder.read(file);
    const original=fs.readFileSync(file,"utf8");
    assert.throws(()=>applyNativeLocalization(root,{write:true,onUIOutputs:()=>{throw Error("Reject planned outputs");}}),/Reject planned outputs/);
    assert.equal(fs.readFileSync(file,"utf8"),original);
    assert.equal(readCsv(path.join(catalog,"LocalizedUIBindingData.csv")).rows.length,0);
    const first=applyNativeLocalization(root,{write:true});
    assert.equal(first.staticCount,1);assert.equal(first.dynamicCount,1);
    const after=UIBuilder.read(file);
    const title=after.getComponent("Title","MOD.Core.TextGUIRendererComponent");
    const name=after.getComponent("PlayerNameText1","MOD.Core.TextGUIRendererComponent");
    assert.equal(title.Text,"ui.title");assert.equal(title.IsLocalizationKey,true);assert.equal(title.AllowAutomaticTranslation,true);
    assert.equal(name.IsLocalizationKey,false);assert.equal(name.AllowAutomaticTranslation,false);
    for (const node of before.listEntities()) {
      assert.equal(before.getId(node.path),after.getId(node.path));
      assert.deepEqual(before.getComponent(node.path,"MOD.Core.UITransformComponent"),after.getComponent(node.path,"MOD.Core.UITransformComponent"));
    }
    assert.deepEqual(applyNativeLocalization(root).changedFiles,[]);
    const languageFile=path.join(catalog,"LanguageOptionData.csv");
    const languages="localeId,enabled\nko,true\nen,true\nzh-cn,false\nzh-tw,false\nja,false\nes,false\n";
    fs.writeFileSync(languageFile,languages);
    const localeFile=path.join(catalog,"LocaleTest.csv");
    const table=readCsv(localeFile);
    for (const row of table.rows) for (const locale of ["zh-cn","zh-tw","ja","es"]) row[locale]="";
    fs.writeFileSync(localeFile,serializeCsv(table.headers,table.rows));
    const pending=loadLocaleCatalog(catalog,{rootDir:root,strict:true});
    assert.deepEqual(pending.localeColumns,["ko","en","zh-cn","zh-tw","ja","es"]);
    assert.deepEqual(pending.enabledLocaleColumns,["ko","en"]);
    assert.deepEqual(applyNativeLocalization(root).changedFiles,[]);
    fs.writeFileSync(languageFile,languages.replace("ja,false","ja,true"));
    assert.throws(()=>loadLocaleCatalog(catalog,{rootDir:root,strict:true}),/LOCALE_VALUE_EMPTY:.*locale=ja/);
  } finally {
    console.log=savedLog;
    assert(path.resolve(root).startsWith(path.resolve(os.tmpdir())+path.sep+"native-locale-regenerate-"));
    fs.rmSync(root,{recursive:true,force:true});
  }
});

test("translation formatting preserves argument types, rich tags and line breaks", () => {
  const row={Key:"ui.format",ko:"<b>%s %.1f%%</b>\\n{0}개",en:"<b>%s %.1f%%</b>\\n{0:plural:one|{} items}"};
  assert.deepEqual(localeFormatFailures(row,["ko","en"]),[]);
  for (const ja of ["<b>%s %d%%</b>\\n{0}","%s %.1f%%\\n{0}","<b>%s %.1f%%</b>{0}","<b>%s %.1f%%</b>\\n{1}"]) {
    assert(localeFormatFailures({...row,ja},["ko","ja"]).length>0);
  }
});

test("locale regeneration preserves translations and uses Korean source", () => {
  const current = {Key:"ui.test",Source:"OLD_ID",ko:"확인",en:"OK",ja:"確認",es:"Aceptar","zh-cn":"确认","zh-tw":"確認"};
  const columns = ["ko","en","zh-cn","zh-tw","ja","es"];
  const next = mergeGeneratedLocaleRow(current,{Key:"ui.test",ko:"확인",en:"Confirm",Source:"INTERNAL_ID"},columns);
  assert.equal(next.Source,"확인");
  for (const locale of columns.slice(2)) assert.equal(next[locale],current[locale]);
  assert.throws(()=>mergeGeneratedLocaleRow(current,{Key:"ui.test",ko:"취소",en:"Cancel"},columns),/RETRANSLATION_REQUIRED/);
  assert.throws(()=>mergeGeneratedLocaleRow(null,{Key:"ui.new",ko:"확인",en:"OK"},columns),/TRANSLATION_REQUIRED/);
  const pending=mergeGeneratedLocaleRow({...current,ja:""},{Key:"ui.test",ko:"확인",en:"Confirm"},columns,["ko","en"]);
  assert.equal(pending.ja,"");
});

test("native key lookup does not require the former runtime binding table", () => {
  const node = { path: "/ui/Test/Title", field: "Text", component: {
    Text: "ui.title", IsLocalizationKey: true, AllowAutomaticTranslation: true,
  } };
  assert.deepEqual(textContractFailures(node, new Map([["ui.title", {}]])), []);
  assert(textContractFailures(node, new Map()).some(x => x.startsWith("LOCALE_UI_KEY_MISSING:")));
});

test("indexed player names and account codes remain user-owned", () => {
  for (const leaf of ["Name", "PlayerNameText1", "CharacterName2", "AccountCodeText", "TeamNameText12"]) {
    assert(isUserOwnedTextPath(`/ui/Test/${leaf}`),leaf);
  }
  assert(!isUserOwnedTextPath("/ui/Test/Title"));
  assert(!isUserOwnedTextPath("/ui/Test/InputPlaceholder"));
});

test("native and dynamic writers cannot own the same label", () => {
  const node = { path: "/ui/Test/Title", field: "Text", component: {
    Text: "ui.title", IsLocalizationKey: true, AllowAutomaticTranslation: true,
  } };
  assert(textContractFailures(node, new Map([["ui.title", {}]]), {textMode:"DYNAMIC"})
    .some(x => x.startsWith("LOCALE_UI_OWNER_CONFLICT:")));
  assert(textContractFailures({...node,component:{...node.component,AllowAutomaticTranslation:false}}, new Map([["ui.title", {}]]))
    .some(x => x.startsWith("LOCALE_UI_AUTOTRANSLATION_DISABLED:")));
});

test("input localization uses placeholder rather than user-entered text", () => {
  const node={path:"/ui/Test/Input",field:"PlaceHolder",component:{
    Text:"Player name",PlaceHolder:"ui.placeholder",IsLocalizationKey:true,AllowAutomaticTranslation:true,
  }};
  assert.deepEqual(textContractFailures(node,new Map([["ui.placeholder",{}]])),[]);
});

test("button ports and value roles are detected without treating literal keys as mutable text", () => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),"native-locale-owner-"));
  try {
    const dir=path.join(root,"RootDesk/MyDesk");fs.mkdirSync(dir,{recursive:true});
    fs.writeFileSync(path.join(dir,"View.mlua"),`@Logic
script View extends Logic
property ButtonComponent FarmButton = "11111111-1111-4111-8111-111111111111"
property TextGUIRendererComponent Title = "22222222-2222-4222-8222-222222222222"
method void Render()
 self:SetButtonText(self.FarmButton, tostring(self.Quantity))
 self.Title.Text = "ui.title"
end
end`);
    const nodes=new Map([
      ["button",{id:"11111111-1111-4111-8111-111111111111",path:"/ui/Test/FarmButton",field:"Text"}],
      ["title",{id:"22222222-2222-4222-8222-222222222222",path:"/ui/Test/Title",field:"Text"}],
      ["gold",{id:"33333333-3333-4333-8333-333333333333",path:"/ui/Test/GoldText",field:"Text"}],
    ]);
    const {dynamic}=collectDynamicTextIds(root,nodes);
    assert(dynamic.has(nodes.get("button").id));
    assert(dynamic.has(nodes.get("gold").id));
    assert(!dynamic.has(nodes.get("title").id));
    fs.writeFileSync(path.join(dir,"CardView.mlua"),`@Logic
script CardView extends Logic
property TextGUIRendererComponent ProductName1 = "44444444-4444-4444-8444-444444444444"
method TextGUIRendererComponent GetName(integer index)
 return self.ProductName1
\tend
method void Render()
 local label = self:GetName(1)
 label.Text = tostring(self.Product.name)
end
end`);
    nodes.set("product",{id:"44444444-4444-4444-8444-444444444444",path:"/ui/Test/ProductName1",field:"Text"});
    assert(collectDynamicTextIds(root,nodes).dynamic.has(nodes.get("product").id));
  } finally {
    assert(path.resolve(root).startsWith(path.resolve(os.tmpdir())+path.sep+"native-locale-owner-"));
    fs.rmSync(root,{recursive:true,force:true});
  }
});
