const fs=require('fs');const {readCsv,serializeCsv,existingTextFormat}=require('../../tools/msw/builders/dataset_generation_support.cjs');
const changes={
 'UI.SCENE_CANYON.CLIFF':'def17508f6bd4c96830c405e81268ef7',
 'UI.SCENE_CANYON.FLOOR':'175fc95602184e6bb59a27da8fb2fd09',
 'UI.SCENE_CANYON.SURFACE':'37a0d8cf54244df38cfcd1fbb62a5224',
 'UI.SCENE_RUINS.CLIFF':'7158c534caa140babb4340cdb060e48d',
 'UI.SCENE_RUINS.LEDGE':'c7ea8370673b4691bf789bfe6f2b4065',
 'UI.SCENE_RUINS.TOWER':'160aa8e1de4a',
 'UI.SCENE_RUINS.CROWN':'490f',
 'UI.SCENE_RUINS.CORNICE':'490f',
 'UI.SCENE_RUINS.FACADE':'dc81294816a14b119c3974aebe3dd735',
 'UI.SCENE_RUINS.STEPS':'6967fed89aae49ddafa2c8a3a564f998',
 'UI.SCENE_RUINS.SUPPORT':'248e180800e6',
 'UI.SCENE_RUINS.FLOOR':'175fc95602184e6bb59a27da8fb2fd09',
 'UI.SCENE_RUINS.SURFACE':'37a0d8cf54244df38cfcd1fbb62a5224'};
const all=['rebuild','refine','similar'].flatMap(prefix=>JSON.parse(fs.readFileSync('output/background-ruid/'+prefix+'-details.json')).filter(x=>x.status==='fulfilled').map(x=>({...x.value,prefix})));
for(const [key,prefix]of Object.entries(changes)){const match=all.filter(x=>x.id.startsWith(prefix));if(match.length===0)throw Error('unverified '+key+' '+prefix);changes[key]=match[0].id;}
for(const name of ['PresentationAssetData','PresentationAssetVariantData']){
 const f='RootDesk/MyDesk/Data/Catalogs/'+name+'.csv',d=readCsv(f);
 const keyField=name==='PresentationAssetData'?'assetKey':'logicalAssetKey';
 d.rows=d.rows.filter(r=>!r[keyField]?.startsWith('UI.SCENE_SNOW_HARBOR.'));
 const template=d.rows.find(r=>r[keyField]==='UI.SCENE_RUINS.FLOOR');
 for(const [assetKey,ruid]of Object.entries(changes)){let row=d.rows.find(r=>r[keyField]===assetKey);if(!row){row={...template,[keyField]:assetKey};d.rows.push(row);}
  if(name==='PresentationAssetData'){const [owner,slot]=assetKey.slice(3).split('.');row.ruid=ruid;row.ownerId=owner;row.slot=slot;row.displayName=assetKey;row['#note']='참고 이미지 계열 황갈색 연결 지형 · 설원 B 제거 후 적용';}
  else{row.pcRuid=ruid;row.mobileRuid=ruid;row.fallbackKey='';}
 }
 fs.writeFileSync(f,serializeCsv(d.headers,d.rows,existingTextFormat(f)));
}
const manifestPath='Docs/Assets/BackgroundRUID_20261005/decoration-assets.json';const manifest=JSON.parse(fs.readFileSync(manifestPath));
for(const [assetKey,id]of Object.entries(changes)){const r=all.find(x=>x.id===id);const row={assetKey,ruid:id,label:assetKey,width:r.detail.payload.width,height:r.detail.payload.height,sourcePaths:r.tags.tags.path,sourceSubPaths:r.tags.tags.subPath};const at=manifest.findIndex(x=>x.assetKey===assetKey);if(at<0)manifest.push(row);else manifest[at]=row;fs.copyFileSync('output/background-ruid/'+r.prefix+'-'+id+'.png','Docs/Assets/BackgroundRUID_20261005/'+id+'.png');}
fs.writeFileSync(manifestPath,JSON.stringify(manifest,null,2)+'\n');console.log('updated',Object.keys(changes).length,'keys');
