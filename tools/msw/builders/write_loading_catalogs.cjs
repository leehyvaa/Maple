const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { mergeGeneratedLocaleRow, readEnabledLocaleColumns } = require('../lib/locale_catalog.cjs');
const { readCsv, serializeCsv, existingTextFormat, parseGenerationArgs, finalizeOutputs,
 invariant, indexBy, csvCell } = require('./dataset_generation_support.cjs');
const themes = [
 ['FOREST','56e0993fe4b648f0b58961c515b51bc1','숲을 향하여','Into the forest'],
 ['LAVA','e62a7380be03459993aafc3feea0a735','화산을 향하여','Into the volcano'],
 ['SNOW','4d1b786e5b264394b7020e441632ef0d','빙하를 향하여','Into the glacier'],
 ['RUINS','e62a7380be03459993aafc3feea0a735','고대 유적을 향하여','Into the ancient ruins'],
 ['CANYON','e62a7380be03459993aafc3feea0a735','바람의 협곡을 향하여','Into the windswept canyon']
];
const artworkVariants = {
  "SNOW": {
    "phone": "169236c30cad475b9642b8a40cbc9d28",
    "tablet": "705f6b05ef704a64b97733f413258d31"
  },
  "FOREST": {
    "phone": "e3e29a87d12e422385e1b8e8764619d6",
    "tablet": "c221202e5ce54f3bb66283fada4038cf"
  },
  "RUINS": {
    "phone": "73faeed6eaf040b3b0aec93975f85302",
    "tablet": "ff059566b9614ed48b8e040c83d13981"
  },
  "LAVA": {
    "phone": "73faeed6eaf040b3b0aec93975f85302",
    "tablet": "ff059566b9614ed48b8e040c83d13981"
  },
  "CANYON": {
    "phone": "73faeed6eaf040b3b0aec93975f85302",
    "tablet": "ff059566b9614ed48b8e040c83d13981"
  }
};
const tips = {
 COMMON:[['출발 전 소대 편성과 장비를 확인하세요. 던전마다 유리한 조합이 달라집니다.','Check your squad and equipment before departure. Each dungeon favors different strengths.'],['보급품과 체력을 살피며 탈출 경로를 계획하세요.','Watch your supplies and HP, and plan your escape route.'],['정찰로 얻은 정보는 다음 행동을 선택하는 데 도움이 됩니다.','Scouting information helps you choose your next move.'],['일일임무 점수를 모으면 40·60·80·100점마다 보상을 받을 수 있습니다.','Daily mission rewards unlock at 40, 60, 80 and 100 points.']],
 FOREST:[['숲에서는 매복과 기습을 조심하세요. 높은 감각과 정찰이 도움이 됩니다.','Beware of forest ambushes. Perception and scouting can help.'],['숲에서는 흔적이 더 오래 남습니다. 주변 흔적을 살펴보세요.','Tracks linger longer in the forest. Keep an eye on nearby traces.']],
 LAVA:[['화산의 지속 화상은 파티의 체력을 깎습니다. 회복 수단을 준비하세요.','Volcanic burns drain party HP. Bring ways to recover.'],['화산에서는 휴식만 믿고 오래 머무르기보다 탈출 시점도 함께 판단하세요.','In volcanic dungeons, consider when to escape instead of relying only on rest.']],
 SNOW:[['빙하에서는 기동력 회복이 느려집니다. 민첩과 이동 경로가 중요합니다.','Mobility builds more slowly on glaciers. Agility and route planning matter.'],['빙하에서는 이동에 보급품이 더 듭니다. 탈출 경로를 미리 살펴보세요.','Travel on glaciers costs extra supplies. Scout an escape route ahead of time.']],
 RUINS:[['고대 유적에는 함정과 마법 장치가 많습니다. 감각과 지능을 챙기세요.','Ancient ruins hold traps and magical devices. Perception and intelligence help.'],['유적의 퍼즐과 봉인문은 판정이 더 어렵습니다. 소대의 강점을 살펴보세요.','Puzzles and sealed doors are harder in ruins. Consider your squad strengths.']],
 CANYON:[["협곡에서는 이동과 전투 후 보급품 소모가 늘어납니다. 등반 장비를 준비하세요.", "Canyon travel and battles use extra supplies. Prepare your climbing gear."], ["협곡 몬스터는 땅 속성이 약점입니다. 바람 저항과 명중률을 준비하세요.", "Canyon monsters are weak to earth. Prepare wind resistance and accuracy."]]
};
// Save/locale IDs remain stable when the display theme changes.
const stableId = id => id === "CANYON" ? "UNDERWATER" : id;
function splitLogicalCsvRecords(text, source) {
 const normalized = String(text).replace(/^\uFEFF/, '');
 const records = [];
 let start = 0;
 let quoted = false;
 for (let index = 0; index < normalized.length; index += 1) {
  const char = normalized[index];
  if (char === '"') {
   if (quoted && normalized[index + 1] === '"') index += 1;
   else quoted = !quoted;
  } else if (char === '\n' && !quoted) {
   const end = normalized[index - 1] === '\r' ? index - 1 : index;
   records.push(normalized.slice(start, end));
   start = index + 1;
  }
 }
 invariant(!quoted, `${source}: CSV has an unterminated quoted cell`);
 if (start < normalized.length) records.push(normalized.slice(start));
 return records;
}

function serializeRow(headers, row) {
 return headers.map(header=>csvCell(row[header])).join(',');
}

function mergeOwnedCsvRows(filePath, keyColumn, ownsKey, desiredRows) {
 const table = readCsv(filePath);
 invariant(table.headers.includes(keyColumn), `${filePath}: missing key column ${keyColumn}`);
 const existing = indexBy(table.rows, keyColumn, filePath);
 indexBy(desiredRows, keyColumn, `${filePath} generated rows`);
 const original = fs.readFileSync(filePath, 'utf8');
 const rawRecords = splitLogicalCsvRecords(original, filePath);
 // The shared CSV parser ignores trailing empty records. Preserve their formatting
 // separately so an otherwise valid file does not fail the logical-row check.
 let trailingBlankRecords = 0;
 while (rawRecords.at(-1) === '') {
  rawRecords.pop();
  trailingBlankRecords += 1;
 }
 invariant(rawRecords.length === table.rows.length + 1, `${filePath}: raw/logical CSV row count mismatch`);
 const outputRows = [];
 let insertAt = null;
 for (let index = 0; index < table.rows.length; index += 1) {
  const row = table.rows[index];
  const key = row[keyColumn];
  if (!ownsKey(key)) {
   outputRows.push(rawRecords[index + 1]);
   continue;
  }
  if (insertAt === null) insertAt = outputRows.length;
 }
 if (insertAt === null) insertAt = outputRows.length;
 const generated = desiredRows.map(row=>{
  const current = existing.get(row[keyColumn]);
  if (!current) return serializeRow(table.headers, row);
  const unchanged = table.headers.every(header=>(current[header] ?? '') === (row[header] ?? ''));
  if (!unchanged) return serializeRow(table.headers, row);
  const currentIndex = table.rows.indexOf(current);
  return rawRecords[currentIndex + 1];
 });
 outputRows.splice(insertAt, 0, ...generated);
 const format = existingTextFormat(filePath);
 const prefix = format.bom ? '\uFEFF' : '';
 const records = [rawRecords[0], ...outputRows];
 return prefix + records.join(format.newline)
  + format.newline.repeat(trailingBlankRecords + (format.finalNewline ? 1 : 0));
}

function buildLoadingCatalogs(rootDir) {
const dir = path.join(rootDir, 'RootDesk/MyDesk/Data/Catalogs/');
const outputs = new Map();
function output(name, headers, rows) {
 outputs.set(name, serializeCsv(headers, rows, existingTextFormat(path.join(dir, name))));
}
output('LoadingScreenData.csv', ['themeId','ruid','nameKey','phoneRuid','tabletRuid'], themes.map(([id,ruid])=>({
 themeId:id, ruid, nameKey:'ui.loading.theme.'+stableId(id).toLowerCase(),
 phoneRuid:artworkVariants[id].phone, tabletRuid:artworkVariants[id].tablet
})));
if(!fs.existsSync(dir+'LoadingScreenData.userdataset')) {
 const d=JSON.parse(fs.readFileSync(dir+'LoadingTipData.userdataset','utf8')); const id=crypto.randomUUID();
 d.EntryKey='userdataset://'+id; d.ContentProto.Json.id=id; d.ContentProto.Json.name='LoadingScreenData';
 outputs.set('LoadingScreenData.userdataset',JSON.stringify(d,null,2)+'\n');
}
const locale=[['ui.loading.startup','원정대의 모험을 준비하는 중','Preparing your expedition']];
for(const [id,,ko,en] of themes) locale.push(['ui.loading.theme.'+stableId(id).toLowerCase(),ko,en]);
const rows=[];
for(const [pool,entries] of Object.entries(tips)) entries.forEach(([ko,en],i)=>{
 const key='ui.loading.tip.'+stableId(pool).toLowerCase()+'.'+(i+1);
 rows.push({tipKey:'TIP_'+stableId(pool)+'_'+(i+1),routeTag:pool,localeKey:key,weight:'1',enabled:'true'});
 locale.push([key,ko,en]);
});
output('LoadingTipData.csv', ['tipKey','routeTag','localeKey','weight','enabled'], rows);
// Work on logical CSV records: physical-line filtering corrupts quoted multiline translations.
const localePath = path.join(dir, 'LocaleAdventureData.csv');
const translations = readCsv(localePath);
invariant(['Key','Source','Note','ko','en'].every(key=>translations.headers.includes(key)), 'Loading locale headers missing');
const kept = translations.rows.filter(row=>!row.Key.startsWith('ui.loading.'));
const existingLocaleRows = indexBy(translations.rows, 'Key', 'loading translations');
const loadingLocaleRows = locale.map(([Key,ko,en])=>mergeGeneratedLocaleRow(existingLocaleRows.get(Key),
 {Key,Source:ko,Note:'Illustrated loading',ko,en}, translations.headers.slice(3),
 readEnabledLocaleColumns(dir) || translations.headers.slice(3)))
 .sort((a,b)=>a.Key.localeCompare(b.Key,'en'));
indexBy([...kept, ...loadingLocaleRows], 'Key', 'loading locale');
outputs.set('LocaleAdventureData.csv', mergeOwnedCsvRows(localePath, 'Key', key=>key.startsWith('ui.loading.'), loadingLocaleRows));
const keyPath = path.join(dir, 'ContentLocaleKeys.csv');
const keyTable = readCsv(keyPath);
invariant(keyTable.headers.length === 1 && keyTable.headers[0] === 'localeKey', 'Locale key header missing');
const loadingKeys = locale.map(([localeKey])=>({localeKey})).sort((a,b)=>a.localeKey.localeCompare(b.localeKey,'en'));
outputs.set('ContentLocaleKeys.csv', mergeOwnedCsvRows(keyPath, 'localeKey', key=>key.startsWith('ui.loading.'), loadingKeys));
const manifest = readCsv(path.join(dir, 'DataSetManifestData.csv'));
const entries = indexBy(manifest.rows, 'dataSetName', 'dataset manifest');
invariant(entries.has('DataSetManifestData'), 'Manifest must describe itself');
if (!entries.has('LoadingScreenData')) {
 manifest.rows.push({dataSetName:'LoadingScreenData',category:'ASSET',primaryKey:'themeId',minRows:String(themes.length),
  cardinalityMode:'MINIMUM',maintainerNote:'Illustrated loading screens keyed by canonical dungeon theme'});
 // This is the exact manifest row count, not a relaxed runtime-content budget.
 entries.get('DataSetManifestData').minRows = String(manifest.rows.length);
}
output('DataSetManifestData.csv', manifest.headers, manifest.rows);
// Image provenance in Assets/Loading/manifest.json belongs to asset authoring, not catalog generation.
return outputs;
}

if (require.main === module) {
 const rootDir = path.resolve(__dirname, '../../..');
 const liveDir = path.join(rootDir, 'RootDesk/MyDesk/Data/Catalogs');
 const mode = parseGenerationArgs(process.argv.slice(2), {rootDir,liveDir});
 const outputs = buildLoadingCatalogs(rootDir);
 console.log(JSON.stringify(finalizeOutputs({liveDir,outputs,mode,label:'loading-catalogs'}),null,2));
}
module.exports = { buildLoadingCatalogs };
