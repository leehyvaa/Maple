"use strict";
const fs = require('node:fs');
const path = require('node:path');
const {readCsv} = require('../dataset_generation_support.cjs');
function localizeTourInventory(data, root) {
  const folder=path.join(root,'RootDesk/MyDesk/Data/Catalogs');
  const byText=new Map();
  for(const file of fs.readdirSync(folder).filter(n=>/^Locale.*Data\.csv$/.test(n)).sort()) {
    for(const row of readCsv(path.join(folder,file)).rows) {
      const text=row.ko.replace(/\\n/g,'\n');
      if(!byText.has(text)) byText.set(text,row.Key);
    }
  }
  function reference(value) {
    if(!value || /^ui\./.test(value)) return value;
    const key=byText.get(value);
    if(!key) throw new Error('UI tour copy has no locale key: '+JSON.stringify(value));
    return 'locale:'+key;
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
