const fs=require('fs');
const {SCENES,floorTiles}=require('../../tools/msw/builders/patch_manual_activity_landscapes.cjs');
const {readCsv}=require('../../tools/msw/builders/dataset_generation_support.cjs');
const csv=readCsv('RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv');
const metadata=new Map();
function collect(x){if(!x||typeof x!=='object')return;if(x.detail?.id&&x.tags?.tags)metadata.set(x.detail.id,x);for(const v of Object.values(x))if(typeof v==='object')collect(v);}
for(const dir of ['output/background-ruid','output/background-ruid/reference-refinement'])
 for(const name of fs.readdirSync(dir).filter(n=>/details|preview/.test(n)&&n.endsWith('.json')))collect(JSON.parse(fs.readFileSync(dir+'/'+name,'utf8')));
const manifestPath='Docs/Assets/BackgroundRUID_20261005/decoration-assets.json',manifest=JSON.parse(fs.readFileSync(manifestPath));
for(const [key,scene]of Object.entries(SCENES))for(const slot of new Set(['FLOOR',...scene.layers.map(l=>l[0])])){
 const assetKey='UI.SCENE_'+key+'.'+slot,row=csv.rows.find(r=>r.assetKey===assetKey);
 if(manifest.some(x=>x.assetKey===assetKey&&x.ruid===row.ruid))continue;
 const meta=metadata.get(row.ruid);if(!meta)throw Error('missing verified metadata '+assetKey);
 const item={assetKey,ruid:row.ruid,label:row.displayName,width:meta.detail.payload.width,height:meta.detail.payload.height,sourcePaths:meta.tags.tags.path,sourceSubPaths:meta.tags.tags.subPath};
 const i=manifest.findIndex(x=>x.assetKey===assetKey);if(i<0)manifest.push(item);else manifest[i]=item;
}
fs.writeFileSync(manifestPath,JSON.stringify(manifest,null,2)+'\n');
const notes={
 LAVA:'천장과 기둥은 화면 상단 밖에서 시작해 지면 안쪽까지 이어진다. 주황 균열의 검은 암반 5개는 측면 테두리를 잘라 반전 경계를 맞추고 갈색으로 착색했다. aswan 암반은 첨부 바닥의 동일 원본이 아닌 대체 리소스다.',
 CANYON:'왼쪽 황갈색 절벽, 화면 오른쪽 끝까지 이어진 얕은 선반, 밧줄과 해골. 하단 돌 바닥은 확대율을 줄이고 8열×4줄을 엇갈려 겹쳐 세로 경계와 빈틈을 줄였다.',
 SNOW_FOREST:'snowyLightrock 자연 눈 바위의 잘린 면은 화면 밖으로 보내고 자연 끝을 안쪽으로 향하게 했다. 다리 양끝 기둥은 눈 바위에 닿는다. 하단 눈 바위 4개는 측면 경계를 자른 반전 조합이다.',
 SNOW_HARBOR:'왼쪽 붉은 줄무늬 돛·객실 탐사선과 오른쪽 얼음집을 유지하고 얼음 계단으로 집과 지면을 연결했다. 눈·얼음 바닥 5개는 측면 경계를 잘라 반전해 연결한다.',
 RUINS:'중앙 회녹색 성채, 양옆 황갈색 절벽과 얕은 바위 덮개, 오른쪽 아치. 하단 돌 바닥은 협곡과 같은 8열×4줄 겹침 배치다. 첨부 중앙 성채의 동일 원본은 아니다.',
 FOREST:'기존 거목 원경과 상단 양쪽·하단 잎이 포함된 합성 발판 1개, 위치·크기를 유지한다.'
};
const old='협곡/유적은 돌 바닥 4열×3줄을 겹쳐 연결하고 용암·설원 숲·빙항은 바닥 원본 4개를 잇는다. 절벽 하단을 자르는 지층 마스크는 사용하지 않는다. 용암은 연속 천장·지면에 붙은 기둥과 양끝 발판, 협곡은 왼쪽 절벽·오른쪽 해골/밧줄 발판, 설원 숲은 자연 눈 바위에 연결된 다리, 빙항은 왼쪽 돛/객실 단일 탐사선·오른쪽 얼음집, 유적은 중앙 직사각형 성채·양옆 절벽·오른쪽 아치로 배치한다.';
const replacement='협곡/유적은 작은 돌 바닥 8열×4줄을 엇갈려 겹치고 용암·빙항은 5개, 설원 숲은 4개를 반전해 연결한다. 용암 천장과 용암·눈·얼음 바닥의 직선 테두리만 개별 마스크로 자른다. 마스크 아래 Artwork가 원본 비율의 실제 sprite이며 ApplyLandscapeSprite는 Artwork에 RUID를 적용하여 마스크를 투명하게 유지한다. 이벤트에서도 위치와 크기에 같은 cover 배율을 사용한다. 용암 기둥은 천장 밖에서 지면 안쪽까지 잇고, 협곡 선반은 화면 끝까지 연장하며, 설원 다리는 양끝 자연 눈 바위에 연결하고, 빙항 집은 얼음 계단으로 바닥에 연결한다. 유적은 중앙 성채와 양옆 절벽·바위 덮개·오른쪽 아치로 구성한다.';
for(const file of ['Docs/GDD_Appendices/16_UI_Implementation_Spec.md','Docs/Architecture_Guide.md','RootDesk/MyDesk/Data/Catalogs/ASSET_EDIT_HERE.md']){
 let text=fs.readFileSync(file,'utf8');if(!text.includes(old)&&!text.includes(replacement))throw Error('missing current landscape paragraph '+file);
 fs.writeFileSync(file,text.replace(old,replacement));
}
const data='RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md';
fs.writeFileSync(data,fs.readFileSync(data,'utf8').replace('숲 구도를 보존하고 나머지 5변형은 바닥/오브젝트를 재배치했다.','숲 구도를 보존하고 나머지 5변형은 바닥 크기·겹침·반전·테두리 자르기와 바위/다리/계단 연결을 수정했다.'));
const file='Docs/plan/Battle_Mining_Background_RUID_Catalog_20261005.md';let text=fs.readFileSync(file,'utf8');
let i=0;text=text.replace(/\*\*현재 적용\/차이:\*\*[^\r\n]+/g,()=>`**현재 적용/차이:** ${notes[['LAVA','CANYON','SNOW_FOREST','SNOW_HARBOR','RUINS','FOREST'][i++]]}`);
text=text.replaceAll('숲 합성 발판 1개·협곡/유적 돌 발판 12개·나머지 발판 4개','숲 합성 발판 1개·협곡/유적 돌 발판 32개·용암/빙항 발판 5개·설원 숲 발판 4개');
text=text.replaceAll('숲 합성 발판 1개, 협곡/유적 돌 발판 12개(4열×3줄), 나머지 반복 발판 4개','숲 합성 발판 1개, 협곡/유적 돌 발판 32개(8열×4줄), 용암/빙항 발판 5개, 설원 숲 발판 4개');
text=text.replace('눈 덮인 침엽수·석재 발판','눈 덮인 침엽수·자연 바위 발판').replace('용암의 암반은 균열이 없는 대체 원본이며','용암 바닥은 주황 균열이 있는 aswan 대체 원본이며');
const section=`## 11. 발판 연결과 자연 지형 수정

숲을 유지하고 광맥·소대 조우·일반 이벤트와 배경 시연의 공용 배치를 수정했다. 크게 확대한 짧은 발판과 같은 위치에 겹친 돌 줄이 만들던 반복 경계를 줄였다. 원본의 직선 측면 테두리를 개별 마스크로 자르고 인접 발판의 경계를 반전해 맞춘다. 협곡·유적은 돌 크기를 줄이고 하단 줄을 엇갈려 배치한다. 지면은 장식보다 앞에 그리며 기존 광석/대원 기준 높이는 유지한다.

| 장면 | 현재 배치 |
|---|---|
${Object.entries(notes).map(([key,note])=>`| ${key} | ${note} |`).join('\n')}

용암 바닥 RUID는 \`1b14855a22d34f9e86920ba1d7c961f2\`(aswan/back/97), 설원 양끝 바위는 \`29ff155eb712474c8fa9b44b28a6f1d6\`(dungeon2/snowyLightrock/foot/0/0), 빙항 계단은 \`4e3b1500f0424d0e9267494f7c623f07\`(acc12/rienFD/nature1/0/0)이다. 협곡·유적의 얕은 바위 덮개는 \`37a0d8cf54244df38cfcd1fbb62a5224\`(guild/syarenian/rock/4/0)이다. 모두 공식 리소스 상세와 원본 이미지를 확인했다.

마스크는 투명한 FLOOR_n/CEILING_n 컨테이너이고 실제 sprite는 그 아래 Artwork다. ApplyLandscapeSprite는 Artwork에 PC/mobile RUID를 적용하며 마스크를 착색하지 않는다. 용암 바닥만 Color(0.72,0.43,0.27,1)로 통일한다. 이벤트의 x/y 위치와 그림 크기는 같은 cover 배율을 사용해 좁은 창에서도 접합부가 벌어지지 않게 한다. 숲은 기존 배율을 유지한다.

![연결부 수정 미리보기](../Assets/BackgroundRUID_20261005/applied-composition.jpg)

위 이미지는 실제 UIBuilder 좌표·마스크·반전·색상과 원본 sprite를 사용한 오프라인 합성 검수 결과이며 Maker 실행 캡처가 아니다. 전체 카탈로그 33키와 미사용 호환 슬롯을 보존했다. 현재 활성 원본은 27종이다. RUID·크기·출처는 [장식 메타데이터](../Assets/BackgroundRUID_20261005/decoration-assets.json)와 JSON appliedAssets를 따른다.

최종 검증: 탐험/시연 4개 영역의 sprite 448개에 대해 RUID·반전·투명 마스크·입력 비활성·지면 순서를 확인했다. Maker MCP에서 배경 시연 12조합, 홈 복귀/재진입, Navigate OPEN_MANUAL 후 탐험 64조합과 27종 원본 로딩을 확인했다. 성공 로그는 BACKGROUND_SHOWCASE_PASS cases=12 callbacks=9, BACKGROUND_SHOWCASE_REOPEN_PASS homeReturn=true defaultsRestored=true callbacks=9, LANDSCAPE_PASS scenes=64 uniqueSprites=27 oreBaseline=-310 squadBaseline=-120 eventRestore=true다. 빌드 오류 0·경고 72, 실행 오류 0·기존 시작 성능 경고 1이다. 지형 구조 회귀와 데이터 검사를 통과했다. 런타임 검사는 등록 이벤트·속성·리소스 로딩이며 실제 마우스 클릭이나 Maker 화면 캡처는 포함하지 않는다. §10의 초기 17종 검사와 전체 릴리스 실패 기록은 당시 이력이다.
`;
text=text.slice(0,text.indexOf('## 11.'))+section;fs.writeFileSync(file,text);
const json=file.replace(/\.md$/,'.json'), j=JSON.parse(fs.readFileSync(json,'utf8'));
j.revision='connected-terrain-seam-refinement';
for(const s of j.scenes){s.layout=SCENES[s.key];s.remaining=notes[s.key];const slots=new Set(['FLOOR',...SCENES[s.key].layers.map(l=>l[0])]);s.appliedAssets=csv.rows.filter(r=>r.assetKey.startsWith('UI.SCENE_'+s.key+'.')&&slots.has(r.assetKey.split('.').at(-1))).map(r=>({assetKey:r.assetKey,ruid:r.ruid}));s.floorTileCount=floorTiles(SCENES[s.key]).length;}
Object.assign(j.implementation,{activeUniqueSprites:27,runtimeActiveSpriteCount:27,staticSpriteChecks:448,terrainSeams:'mirrored trimmed boundaries; staggered stone courses; uniform cover positioning',makerBuildErrors:0,makerBuildWarnings:72});
fs.writeFileSync(json,JSON.stringify(j,null,2)+'\n');
fs.copyFileSync('output/background-ruid/decor-composition.jpg','Docs/Assets/BackgroundRUID_20261005/applied-composition.jpg');
console.log('Updated catalog MD/JSON, UI appendix, architecture, DATA/ASSET guides and composition preview');
