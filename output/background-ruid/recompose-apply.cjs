const fs=require('fs');
const {readCsv,serializeCsv,existingTextFormat}=require('../../tools/msw/builders/dataset_generation_support.cjs');
const changes=[
 ['LAVA','FLOOR','5c309eef839f46fa9525ab5e477e58e4','거친 광산 암반 바닥'],
 ['LAVA','LEDGE','5c309eef839f46fa9525ab5e477e58e4','암반 상단 발판'],
 ['LAVA','CEILING','f38d22ec15ad4bd9974925886bbd617b','용암 동굴 천장'],
 ['CANYON','FLOOR','dc0aeca9343a4852b8785e9d7fa266de','황갈색 돌 바닥'],
 ['CANYON','LEDGE','d7738c7daf6e4343976efb17ae9c0ac2','황갈색 매달린 바위 발판'],
 ['SNOW_FOREST','FLOOR','cc9a03a689024b0d8a33fe52fb1109b2','눈 덮인 자연 암반 바닥'],
 ['SNOW_FOREST','LEDGE','cc9a03a689024b0d8a33fe52fb1109b2','다리와 연결된 눈 덮인 바위'],
 ['SNOW_HARBOR','BOAT','0b0e06f2655a42eb87a5e342c688920d','리에나 줄무늬 돛·객실 탐사선'],
 ['SNOW_HARBOR','FLOOR','6b2413ddef8a428eb8ae5554f5e066e0','빙항 눈 덮인 자연 얼음 절벽 바닥'],
 ['RUINS','FLOOR','dc0aeca9343a4852b8785e9d7fa266de','유적 돌 바닥'],
 ['RUINS','CLIFF','17c2b0592f73446595aba5c4b6c8c63f','유적 양옆 황갈색 절벽'],
 ['RUINS','DECO','79b958208e524b84b46d06bfb0d9f740','중앙 직사각형 회녹색 성채'],
 ['RUINS','BACK','463bdec1a85648669953028b84c77506','유적 오른쪽 석조 아치'],
];
const details=['',2,3,4].flatMap(n=>JSON.parse(fs.readFileSync('output/background-ruid/recompose-details'+n+'.json','utf8')).filter(r=>r.status==='fulfilled').map(r=>r.value));
const base='RootDesk/MyDesk/Data/Catalogs/';
const d=readCsv(base+'PresentationAssetData.csv'),v=readCsv(base+'PresentationAssetVariantData.csv');
const manifestPath='Docs/Assets/BackgroundRUID_20261005/decoration-assets.json';
const manifest=JSON.parse(fs.readFileSync(manifestPath,'utf8'));
for(const [scene,slot,ruid,label]of changes){
 const key='UI.SCENE_'+scene+'.'+slot,meta=details.find(x=>x.id===ruid);if(!meta)throw Error(ruid);
 const row=d.rows.find(r=>r.assetKey===key),vr=v.rows.find(r=>r.logicalAssetKey===key);if(!row||!vr)throw Error(key);
 Object.assign(row,{ruid,displayName:label,'#note':'2026-10-05 재배치: 숲 유지, 나머지 5개 구도 재작성'});Object.assign(vr,{pcRuid:ruid,mobileRuid:ruid});
 const p=meta.detail.payload;const entry={assetKey:key,ruid,label,width:p.width,height:p.height,sourcePaths:meta.tags.tags.path,sourceSubPaths:meta.tags.tags.subPath};
 const i=manifest.findIndex(x=>x.assetKey===key);if(i<0)manifest.push(entry);else manifest[i]=entry;
 fs.copyFileSync('output/background-ruid/recompose-'+ruid+'.png','Docs/Assets/BackgroundRUID_20261005/'+ruid+'.png');
}
for(const [name,csv]of [['PresentationAssetData',d],['PresentationAssetVariantData',v]])fs.writeFileSync(base+name+'.csv',serializeCsv(csv.headers,csv.rows,existingTextFormat(base+name+'.csv')));
fs.writeFileSync(manifestPath,JSON.stringify(manifest,null,2)+'\n');
console.log('Updated '+changes.length+' verified scene slots');
