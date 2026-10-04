"use strict";
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {readCsv} = require('../dataset_generation_support.cjs');
const TITLE_FILE = 'LocaleOperationsData.csv';
function csvCell(value) { return /[",\n]/.test(value) ? '"' + value.replace(/"/g, '""') + '"' : value; }
// New preview visits get `ui.ops.tour.title.<sha256-12>` rows; the English screen label is
// borrowed from an existing visit of the same screen so regenerating never blocks on copy.
function appendMissingTitles(folder, titles, rows) {
  const file = path.join(folder, TITLE_FILE);
  const lines = [];
  for (const ko of titles) {
    const split = ko.match(/^(.+?) \/ (.+)$/);
    const label = split ? split[1] : ko;
    const sibling = rows.find(r => r.ko.startsWith(label + ' / ') && r.en.includes(' / '));
    const title = split && split[2] === '기본 화면' ? 'Main Screen' : split?.[2];
    const en = sibling && split ? sibling.en.slice(0, sibling.en.indexOf(' / ')) + ' / ' + title
      : split ? label + ' / ' + title : ko;
    if (/[가-힣]/.test(en)) throw new Error('UI tour title needs an English translation: ' + ko);
    const key = 'ui.ops.tour.title.' + crypto.createHash('sha256').update(ko, 'utf8').digest('hex').slice(0, 12);
    lines.push([key, ko, 'Maker-only preview visit', ko, en, '', '', '', ''].map(csvCell).join(','));
  }
  if (!lines.length) return;
  insertSorted(file, lines);
  // audit_localization requires every locale key to be registered.
  insertSorted(path.join(folder, 'ContentLocaleKeys.csv'), lines.map(line => line.slice(0, line.indexOf(','))));
}
// Locale files are kept in `localeCompare(…, "en")` key order (LOCALE_KEY_UNSORTED); each new
// single-line row goes before the first record whose key sorts after it.
function insertSorted(file, rows) {
  const text = fs.readFileSync(file, 'utf8');
  const eol = text.includes('\r\n') ? '\r\n' : '\n';
  const lines = text.split(eol);
  if (lines[lines.length - 1] === '') lines.pop();
  const keyOf = (line) => (line.match(/^([A-Za-z0-9_][\w.\-]*)(?:,|$)/) || [])[1];
  for (const row of rows) {
    const key = keyOf(row);
    let at = lines.length;
    for (let i = 1; i < lines.length; i++) {
      const other = keyOf(lines[i]);
      if (other && other.localeCompare(key, 'en') > 0) { at = i; break; }
    }
    lines.splice(at, 0, row);
  }
  fs.writeFileSync(file, lines.join(eol) + eol, 'utf8');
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
