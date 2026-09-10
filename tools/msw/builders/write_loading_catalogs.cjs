const fs = require('node:fs');
const crypto = require('node:crypto');
const dir = 'RootDesk/MyDesk/Data/Catalogs/';
const themes = [
 ['FOREST','910c3e23c6234c78be5e677d204b919f','숲을 향하여','Into the forest'],
 ['LAVA','2a234a546fb44317aef9b1a57e64d0d9','화산을 향하여','Into the volcano'],
 ['SNOW','8d7f67f8f99d4e928bf7581ce71fd3e0','빙하를 향하여','Into the glacier'],
 ['RUINS','41eaeb51d4f145b293fa33d896547e8b','고대 유적을 향하여','Into the ancient ruins'],
 ['CANYON','87276a2477df470f89fd0488d9ce27c0','바람의 협곡을 향하여','Into the windswept canyon']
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
function csv(rows) { return rows.map(r=>r.map(v=>/[",\n]/.test(v)?'"'+v.replaceAll('"','""')+'"':v).join(',')).join('\n')+'\n'; }
fs.writeFileSync(dir+'LoadingScreenData.csv',csv([['themeId','ruid','nameKey'],...themes.map(([id,ruid])=>[id,ruid,'ui.loading.theme.'+stableId(id).toLowerCase()])]));
if(!fs.existsSync(dir+'LoadingScreenData.userdataset')) {
 const d=JSON.parse(fs.readFileSync(dir+'LoadingTipData.userdataset','utf8')); const id=crypto.randomUUID();
 d.EntryKey='userdataset://'+id; d.ContentProto.Json.id=id; d.ContentProto.Json.name='LoadingScreenData';
 fs.writeFileSync(dir+'LoadingScreenData.userdataset',JSON.stringify(d,null,2)+'\n');
}
const locale=[['ui.loading.startup','원정대의 모험을 준비하는 중','Preparing your expedition']];
for(const [id,,ko,en] of themes) locale.push(['ui.loading.theme.'+stableId(id).toLowerCase(),ko,en]);
const rows=[['tipKey','routeTag','localeKey','weight','enabled']];
for(const [pool,entries] of Object.entries(tips)) entries.forEach(([ko,en],i)=>{
 const key='ui.loading.tip.'+stableId(pool).toLowerCase()+'.'+(i+1);
 rows.push(['TIP_'+stableId(pool)+'_'+(i+1),pool,key,'1','true']);locale.push([key,ko,en]);
});
fs.writeFileSync(dir+'LoadingTipData.csv',csv(rows));
// Append only this feature's locale namespace; preserve every unrelated row verbatim.
const file=dir+'LocaleAdventureData.csv';
const lines=fs.readFileSync(file,'utf8').trimEnd().split(/\r?\n/).filter(l=>!l.startsWith('ui.loading.'));
const header=lines.shift();lines.push(...locale.map(([key,ko,en])=>csv([[key,'LOADING_SCREEN','Illustrated loading',ko,en]]).trimEnd()));
lines.sort((a,b)=>a.split(',')[0].localeCompare(b.split(',')[0],'en'));
fs.writeFileSync(file,header+'\n'+lines.join('\n')+'\n');
const keys=dir+'ContentLocaleKeys.csv';
const existing=fs.readFileSync(keys,'utf8').trimEnd().split(/\r?\n/);const kh=existing.shift();
fs.writeFileSync(keys,kh+'\n'+[...new Set([...existing,...locale.map(x=>x[0])])].sort((a,b)=>a.localeCompare(b,'en')).join('\n')+'\n');
fs.writeFileSync('Assets/Loading/manifest.json',JSON.stringify({generator:'image_gen.imagegen',date:'2026-09-10',themes:themes.map(([themeId,ruid])=>({themeId,ruid,...(themeId === 'CANYON' ? {source:'MSW official resource'} : {file:themeId.toLowerCase()+'.png'})})),bar:{file:'bar.png',ruid:'9c90236aa2d2448e9ebb0836e75025ed'}},null,2)+'\n');
console.log('Loading catalogs: 5 themes, 14 tips, 20 locale keys.');
