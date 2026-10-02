import assert from 'node:assert/strict';
import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
import {parseCsv, readText} from '../../../../GameCatalog/lib/common.mjs';
const dir='RootDesk/MyDesk/Data/Catalogs/';
const read=name=>parseCsv(readText(dir+name),name);
const rows=read('GrowthItemCatalogData.csv');
const baseline=parseCsv(execFileSync('git',['show','HEAD:'+dir+'GrowthItemCatalogData.csv'],{encoding:'utf8'}).replace(/^\uFEFF/,''),'HEAD');
for(const id of ['expedition_rename_ticket']){
 assert.equal(rows.find(r=>r.itemId===id)?.iconImageRuid,baseline.find(r=>r.itemId===id)?.iconImageRuid,'Protected icon changed: '+id);
}
const manifest=JSON.parse(fs.readFileSync('Assets/UI/ItemIcons/manifest.json','utf8'));
const assets=read('PresentationAssetData.csv'),variants=read('PresentationAssetVariantData.csv');
const crystal=JSON.parse(fs.readFileSync('SourceAssets/UI/Shop/DimensionCrystal/manifest.json','utf8'));
assert.equal(crystal.owner.groupCode,'D3vBO');
assert.equal(rows.find(r=>r.itemId==='dimension_crystal')?.iconImageRuid,crystal.ruid);
assert.equal(assets.find(r=>r.assetKey==='UI.REWARD_ITEM.DIMENSION_CRYSTAL')?.ruid,crystal.ruid);
assert(fs.readFileSync(crystal.source).equals(fs.readFileSync(crystal.selectedSample)),'Selected crystal PNG changed');
const stones=JSON.parse(fs.readFileSync('Assets/UI/SkillStones/manifest.json','utf8'));
assert.equal(stones.owner.groupCode,'D3vBO');assert.equal(stones.grades.length,5);
assert.equal(rows.find(r=>r.itemId==='skill_stone.').iconImageRuid,stones.grades.find(g=>g.grade==='COMMON').ruid);
for(const stone of stones.grades){
 const key='UI.SKILL_STONE.'+stone.grade;
 assert.equal(assets.find(r=>r.assetKey===key)?.ruid,stone.ruid);
 const variant=variants.find(r=>r.logicalAssetKey===key);
 assert.equal(variant?.pcRuid,stone.ruid);assert.equal(variant?.mobileRuid,stone.ruid);
}
const ruids=new Set();
for(const m of manifest.items){
 assert(['uploaded','official'].includes(m.status),m.id);
 assert.match(m.ruid,/^[0-9a-f]{32}$/);
 assert(!ruids.has(m.ruid),'Duplicate new icon '+m.id);ruids.add(m.ruid);
 if(m.status==='uploaded'){const png=fs.readFileSync(m.path);assert.equal(png.toString('hex',0,8),'89504e470d0a1a0a',m.id);assert.equal(png[25],6,'RGBA required '+m.id);}
 const row=rows.find(r=>r.itemId===m.id);
 if(m.visualGrade)assert.equal(row?.visualGrade,m.visualGrade,m.id);
 if(m.id!=='treasure_key'&&!m.id.startsWith('shop_'))assert.equal(row?.iconImageRuid,m.ruid,m.id);
}
for(const asset of assets.filter(r=>r.assetKey.startsWith('UI.REWARD_ITEM.')||r.assetKey.startsWith('UI.SHOP.'))){
 const v=variants.find(r=>r.logicalAssetKey===asset.assetKey);
 assert(v,'Missing variant '+asset.assetKey);assert.equal(v.pcRuid,asset.ruid);assert.equal(v.mobileRuid,asset.ruid);
}
for(const row of rows){
 const before=baseline.find(r=>r.itemId===row.itemId);
 const retiredScroll=(row.itemId.startsWith('engraving_scroll_')&&row.itemId!=='engraving_scroll_chaos')||row.itemId.startsWith('skill_fragment_')||['MAT_HIDDEN_SEAL_FRAGMENT','MAT_SLIME_GEL'].includes(row.itemId);
 if(retiredScroll)assert.equal(row.enabled,'false',row.itemId);
 if(before)for(const key of Object.keys(before))if(!['iconImageRuid','maintainerNote','visualGradeReason'].includes(key)&&!(retiredScroll&&key==='enabled'))assert.equal(row[key],key==='visualGrade'?(manifest.items.find(m=>m.id===row.itemId)?.visualGrade||before[key]):before[key],row.itemId+'.'+key);
}
console.log('PASS item icon mappings, PNGs, protected icons, unchanged item fields: '+manifest.items.length);
