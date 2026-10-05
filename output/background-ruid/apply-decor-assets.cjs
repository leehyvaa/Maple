const fs = require('fs');
const { readCsv, serializeCsv, existingTextFormat } = require('../../tools/msw/builders/dataset_generation_support.cjs');
const changes = [
 ['FOREST','BACK','64f755978e574252b0f77fb50bb732c6','엘리니아 거목·빛줄기 원경'],
 ['FOREST','FLOOR','1afa36cd6d62458bbad3a544c5c32f05','엘리니아 잎 발판 전체 구도'],
 ['LAVA','FLOOR','81decc4e38fc4141b44050a657882335','용암 암벽 하단 지층'],
 ['LAVA','LEDGE','465f1a7339954365ab80be7fb5b5f415','용암 동굴 상단 발판'],
 ['LAVA','CEILING','0e854f3d011f41d79c4fc070153af079','붉은 균열의 동굴 천장'],
 ['LAVA','HAZE','823c78f66aac45dc84e64adee055ee19','용암빛 원경'],
 ['LAVA','ROCK','fd7434ec60df423ca5dc1470cea2e289','용암 균열 바위'],
 ['CANYON','FLOOR','9fc69afa85ad46ef8269661fbf17b988','페리온 절벽 하단 지층'],
 ['CANYON','LEDGE','37a0d8cf54244df38cfcd1fbb62a5224','황갈색 높은 발판'],
 ['CANYON','SKULL','1555c614a6af4654ae904fdf35632c31','페리온 해골·깃털 장식'],
 ['CANYON','ROPE','a17d25f1291840a2b4ffaefdf680cab4','매달린 밧줄'],
 ['SNOW_FOREST','BRIDGE','385aa13d9e984a719ccc10e9243b470b','눈 덮인 로프 다리'],
 ['SNOW_FOREST','LEDGE','d1ee0fabf9f3468aa7b5b9ba6a4e305f','설원 높은 발판'],
 ['SNOW_HARBOR','CLOUD','7a0731ab22644c5a89fc7628beb8d90d','빙항 구름'],
 ['SNOW_HARBOR','BOAT','ce11f89d2a8a4280a8f68908a682a214','리에나 탐사선'],
 ['SNOW_HARBOR','SAIL','40b7881bd2094fc482183c4b82e707d6','붉은 줄무늬 돛'],
 ['SNOW_HARBOR','LEDGE','2eda50dd1dc64485916cdcd5220eda26','얼음집 아래 높은 빙판'],
 ['RUINS','FLOOR','9fc69afa85ad46ef8269661fbf17b988','유적 바위 지층'],
 ['RUINS','CLIFF','9fc69afa85ad46ef8269661fbf17b988','유적 주변 황갈색 절벽'],
 ['RUINS','LEDGE','37a0d8cf54244df38cfcd1fbb62a5224','유적 상단 바위 발판'],
];
const base='RootDesk/MyDesk/Data/Catalogs/';
const data=readCsv(base+'PresentationAssetData.csv');
const variants=readCsv(base+'PresentationAssetVariantData.csv');
const manifest=[];
const old=JSON.parse(fs.readFileSync('Docs/plan/Battle_Mining_Background_RUID_Catalog_20261005.json','utf8'));
const details = [1,2,3,4,5].flatMap(n=>JSON.parse(fs.readFileSync('output/background-ruid/decor'+(n===1?'':n)+'-details.json','utf8')).filter(r=>r.status==='fulfilled').map(r=>r.value));
for(const [scene,slot,ruid,label] of changes) {
 const key='UI.SCENE_'+scene+'.'+slot;
 const prev=data.rows.find(r=>r.assetKey===key);
 const row={assetKey:key,category:'UI',ownerId:'SCENE_'+scene,slot,displayName:label,resourceType:'sprite',ruid,rendererUsage:'IMAGE_RUID',sourcePackId:'',replaceScope:'MANUAL_EXPLORATION','#note':'참고 이미지 장식 구성; 2026-10-05'};
 if(prev)Object.assign(prev,row);else data.rows.push(row);
 const prior=variants.rows.find(r=>r.logicalAssetKey===key);
 const vr={logicalAssetKey:key,assetType:'SPRITE',pcRuid:ruid,mobileRuid:ruid,preloadGroup:'MANUAL_EXPLORATION',fallbackKey:'',enabled:'true'};
 if(prior)Object.assign(prior,{pcRuid:ruid,mobileRuid:ruid});else {
  const template=variants.rows.find(r=>r.logicalAssetKey==='UI.SCENE_FOREST.BACK');
  variants.rows.push({...template,...vr,assetType:template.assetType,enabled:template.enabled,preloadGroup:template.preloadGroup});
 }
 const found=details.find(r=>r.id===ruid);
 const legacy=old.scenes.flatMap(s=>s.assets).find(a=>a.id===ruid);
 const meta=found?{width:found.detail.payload.width,height:found.detail.payload.height,sourcePaths:found.tags.tags.path,sourceSubPaths:found.tags.tags.subPath,thumbnail:found.detail.payload.thumbnail}:legacy;
 if(!meta)throw Error('unverified asset '+ruid);
 manifest.push({assetKey:key,ruid,label,width:meta.width,height:meta.height,sourcePaths:meta.sourcePaths,sourceSubPaths:meta.sourceSubPaths});
 const from=fs.existsSync('output/background-ruid/decor/'+ruid+'.png')?'output/background-ruid/decor/'+ruid+'.png':'Docs/Assets/BackgroundRUID_20261005/'+ruid+'.png';
 const to='Docs/Assets/BackgroundRUID_20261005/'+ruid+'.png';
 if(from!==to)fs.copyFileSync(from,to);
}
data.rows.sort((a,b)=>a.assetKey.localeCompare(b.assetKey,'en'));
variants.rows.sort((a,b)=>a.logicalAssetKey.localeCompare(b.logicalAssetKey,'en'));
fs.writeFileSync(base+'PresentationAssetData.csv',serializeCsv(data.headers,data.rows,existingTextFormat(base+'PresentationAssetData.csv')));
fs.writeFileSync(base+'PresentationAssetVariantData.csv',serializeCsv(variants.headers,variants.rows,existingTextFormat(base+'PresentationAssetVariantData.csv')));
fs.writeFileSync('Docs/Assets/BackgroundRUID_20261005/decoration-assets.json',JSON.stringify(manifest,null,2)+'\n');
console.log('Updated '+changes.length+' asset slots');
