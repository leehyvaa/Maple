"use strict";
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {readCsv, serializeCsv, existingTextFormat} = require('../dataset_generation_support.cjs');
const {mergeGeneratedLocaleRow, readEnabledLocaleColumns} = require('../../lib/locale_catalog.cjs');
const {translateTitle, categoryTranslations} = require('../../translations/part1_data_titles.cjs');
const titleTranslations = require('../../translations/LocaleOperationsData.json');
const TITLE_FILE = 'LocaleOperationsData.csv';
// New preview visits get `ui.ops.tour.title.<sha256-12>` rows; the English screen label is
// borrowed from an existing visit; other locales use the reviewed seed or explicit title translator.
function appendMissingTitles(folder, titles, rows) {
  const file = path.join(folder, TITLE_FILE);
  const additions = [];
  const localeColumns = readCsv(file).headers.slice(3);
  const requiredLocales = readEnabledLocaleColumns(folder) || localeColumns;
  for (const ko of titles) {
    const split = ko.match(/^(.+?) \/ (.+)$/);
    const label = split ? split[1] : ko;
    const sibling = rows.find(r => r.ko.startsWith(label + ' / ') && r.en.includes(' / '));
    const title = split && split[2] === '기본 화면' ? 'Main Screen' : split?.[2];
    const englishLabel = categoryTranslations[label]?.en || label;
    const en = sibling && split ? sibling.en.slice(0, sibling.en.indexOf(' / ')) + ' / ' + title
      : split ? englishLabel + ' / ' + title : englishLabel;
    if (/[가-힣]/.test(en)) throw new Error('UI tour title needs an English translation: ' + ko);
    const key = 'ui.ops.tour.title.' + crypto.createHash('sha256').update(ko, 'utf8').digest('hex').slice(0, 12);
    additions.push(mergeGeneratedLocaleRow(null, {
      Key: key, Source: ko, Note: 'Maker-only preview visit', ko, en,
      ...(titleTranslations[key] || translateTitle(ko)),
    }, localeColumns, requiredLocales));
  }
  if (!additions.length) return;
  const keysFile = path.join(folder, 'ContentLocaleKeys.csv');
  // Parse and prepare both outputs before publishing either; every locale key is registered.
  const outputs = [
    [file, sortedCsvText(file, additions, 'Key')],
    [keysFile, sortedCsvText(keysFile, additions.map(row => ({localeKey: row.Key})), 'localeKey')],
  ];
  for (const [target, text] of outputs) fs.writeFileSync(target, text, 'utf8');
}
// Match the authoritative locale_catalog comparator and preserve complete CSV records.
function sortedCsvText(file, additions, keyColumn) {
  const table = readCsv(file);
  const rows = [...table.rows, ...additions]
    .sort((left, right) => left[keyColumn].localeCompare(right[keyColumn], 'en'));
  return serializeCsv(table.headers, rows, existingTextFormat(file));
}
function localizeTourInventory(data, root, options = {}) {
  const folder=path.join(root,'RootDesk/MyDesk/Data/Catalogs');
  const byText=new Map(), keys=new Set(), rows=[];
  function load() {
    byText.clear(); keys.clear(); rows.length=0;
    for(const file of fs.readdirSync(folder).filter(n=>/^Locale.*Data\.csv$/.test(n)).sort()) {
      for(const row of readCsv(path.join(folder,file)).rows) {
        const text=row.ko.replace(/\\n/g,'\n');
        rows.push(row); keys.add(row.Key);
        if(!byText.has(text)) byText.set(text,row.Key);
      }
    }
  }
  load();
  if (options.appendMissingTitles) {
    const missing = [...new Set(data.pages.map(p => p.title).filter(t => t && !/^ui\./.test(t) && !byText.has(t)))];
    if (missing.length) { appendMissingTitles(folder, missing, rows); load(); }
  }
  const hangul=/[가-힣]/;
  function reference(value) {
    if(!value || /^ui\./.test(value)) return value;
    const key=byText.get(value);
    if(key) return 'locale:'+key;
    // Authored text that is already a locale key (e.g. skill.desc.stat.str).
    if(keys.has(value)) return 'locale:'+value;
    // Symbols, numbers and English entity names are not user copy.
    if(!hangul.test(value)) return value;
    throw new Error('UI tour copy has no locale key: '+JSON.stringify(value));
  }
  for(const page of data.pages) page.title=reference(page.title);
  for(const group of data.groups) for(const node of group.nodes) {
    if(node.text!==undefined) node.text=reference(node.text);
    if(node.sampleRows?.text!==undefined) node.sampleRows.text=reference(node.sampleRows.text);
  }
  return data;
}
const resolverMlua = `\t@ExecSpace("ClientOnly")
\tmethod table ResolveLocaleReferences(table values)
\t\t-- Resolve generated text keys on each fresh load, including nested sample rows.
\t\tfor key, value in pairs(values) do
\t\t\tif type(value) == "table" then
\t\t\t\tself:ResolveLocaleReferences(value)
\t\t\telseif type(value) == "string" and string.sub(value, 1, 7) == "locale:" then
\t\t\t\tvalues[key] = _PresentationCopyCatalogLogic:Text(string.sub(value, 8))
\t\t\tend
\t\tend
\t\treturn values
\tend
`;
module.exports={localizeTourInventory,resolverMlua};
