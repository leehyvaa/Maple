const fs=require('fs');const {readCsv,serializeCsv,existingTextFormat}=require('../../tools/msw/builders/dataset_generation_support.cjs');
const changes=[
 ['LAVA','FLOOR','1b14855a22d34f9e86920ba1d7c961f2','검은 균열 암반 연결 지면'],
 ['LAVA','LEDGE','4968e746aa5049a4a208cad5631beffa','지면까지 이어진 화산 암벽'],
 ['CANYON','LEDGE','37a0d8cf54244df38cfcd1fbb62a5224','황갈색 얕은 바위 선반'],
 ['SNOW_FOREST','LEDGE','29ff155eb712474c8fa9b44b28a6f1d6','참고 이미지 계열 snowyLightrock 자연 눈 바위'],
 ['SNOW_HARBOR','LEDGE','4e3b1500f0424d0e9267494f7c623f07','빙항 집과 지면을 잇는 얼음 계단'],
];
const details=['seam-details','decor-details','decor2-details','decor3-details','decor4-details','decor5-details'].flatMap(n=>{
 const p='output/background-ruid/'+n+'.json';return fs.existsSync(p)?JSON.parse(fs.readFileSync(p)).filter(r=>r.status==='fulfilled').map(r=>r.value):[];
});
const base='RootDesk/MyDesk/Data/Catalogs/',d=readCsv(base+'PresentationAssetData.csv'),v=readCsv(base+'PresentationAssetVariantData.csv');
const p='Docs/Assets/BackgroundRUID_20261005/decoration-assets.json',manifest=JSON.parse(fs.readFileSync(p));
for(const [scene,slot,ruid,label]of changes){
 const key='UI.SCENE_'+scene+'.'+slot,meta=details.find(x=>x.id===ruid);if(!meta)throw Error('unverified '+ruid);
 Object.assign(d.rows.find(r=>r.assetKey===key),{ruid,displayName:label,'#note':'연결부 수정: 원본 비율, 경계 반전, 자연 지형; 2026-10-05'});
 Object.assign(v.rows.find(r=>r.logicalAssetKey===key),{pcRuid:ruid,mobileRuid:ruid});
 const entry={assetKey:key,ruid,label,width:meta.detail.payload.width,height:meta.detail.payload.height,sourcePaths:meta.tags.tags.path,sourceSubPaths:meta.tags.tags.subPath};
 const i=manifest.findIndex(x=>x.assetKey===key);if(i<0)manifest.push(entry);else manifest[i]=entry;
 const from='output/background-ruid/seam-'+ruid+'.png';if(fs.existsSync(from))fs.copyFileSync(from,'Docs/Assets/BackgroundRUID_20261005/'+ruid+'.png');
}
for(const [name,csv]of [['PresentationAssetData',d],['PresentationAssetVariantData',v]])fs.writeFileSync(base+name+'.csv',serializeCsv(csv.headers,csv.rows,existingTextFormat(base+name+'.csv')));
fs.writeFileSync(p,JSON.stringify(manifest,null,2)+'\n');console.log('Updated '+changes.length+' scene slots');
