const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { readCsv, serializeCsv, existingTextFormat, parseGenerationArgs, finalizeOutputs,
 invariant, indexBy } = require('./dataset_generation_support.cjs');
const themes = [
 ['FOREST','010d50d3f2f94624a4188026620ba629','숲을 향하여','Into the forest'],
 ['LAVA','d082d8384036441386348b80e6e00b82','화산을 향하여','Into the volcano'],
 ['SNOW','e88f80ec6ce24f6baa9e7b9188c252e6','빙하를 향하여','Into the glacier'],
 ['RUINS','f9ee3759ad62404f803d6148c115238e','고대 유적을 향하여','Into the ancient ruins'],
 ['CANYON','47da714ebe7948629d62a042a5a38e1e','바람의 협곡을 향하여','Into the windswept canyon']
];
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
function buildLoadingCatalogs(rootDir) {
const dir = path.join(rootDir, 'RootDesk/MyDesk/Data/Catalogs/');
const outputs = new Map();
function output(name, headers, rows) {
 outputs.set(name, serializeCsv(headers, rows, existingTextFormat(path.join(dir, name))));
}
output('LoadingScreenData.csv', ['themeId','ruid','nameKey'], themes.map(([id,ruid])=>({
 themeId:id, ruid, nameKey:'ui.loading.theme.'+stableId(id).toLowerCase()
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
const translations = readCsv(path.join(dir, 'LocaleAdventureData.csv'));
invariant(['Key','Source','Note','ko','en'].every(key=>translations.headers.includes(key)), 'Loading locale headers missing');
const kept = translations.rows.filter(row=>!row.Key.startsWith('ui.loading.'));
kept.push(...locale.map(([Key,ko,en])=>({Key,Source:'LOADING_SCREEN',Note:'Illustrated loading',ko,en})));
indexBy(kept, 'Key', 'loading locale');
kept.sort((a,b)=>a.Key.localeCompare(b.Key,'en'));
output('LocaleAdventureData.csv', translations.headers, kept);
const keyTable = readCsv(path.join(dir, 'ContentLocaleKeys.csv'));
invariant(keyTable.headers.length === 1 && keyTable.headers[0] === 'localeKey', 'Locale key header missing');
const keys = [...new Set([...keyTable.rows.map(row=>row.localeKey), ...locale.map(row=>row[0])])];
keys.sort((a,b)=>a.localeCompare(b,'en'));
output('ContentLocaleKeys.csv', keyTable.headers, keys.map(localeKey=>({localeKey})));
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
