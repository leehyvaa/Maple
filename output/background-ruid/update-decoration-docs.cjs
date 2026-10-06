const fs = require('fs');
const base = 'Docs/plan/Battle_Mining_Background_RUID_Catalog_20261005';
const updates = {
  LAVA: '용암빛 원경·천장·바위를 추가했다. 높은 발판의 석재 상단과 암벽 하단을 잘라 만든 지면은 참고 이미지와 다른 대체 구성이다.',
  CANYON: '해골·깃털 장식과 밧줄을 추가했다. 하단 지면은 절벽 스프라이트를 잘라 반복한 구성으로 참고 이미지의 동일 지면 원본은 아니다.',
  SNOW_FOREST: 'snowyLightrock 로프 다리를 추가했다. 자연 바위 발판은 미확인으로 눈 덮인 석재 발판을 유지한다.',
  SNOW_HARBOR: '구름·붉은 줄무늬 돛·탐사선을 레이어로 배치했다. 돛과 배는 별도 원본의 조합으로 첨부의 배 전체와 동일하지 않다.',
  RUINS: '성탑·무너진 아치·황갈색 절벽을 조합했다. 중앙 폐성과 하단 지면은 동일 원본이 아닌 대체 구성이다.',
  FOREST: '첨부와 일치하는 lv200/magician 거목 배경과 상단 양쪽·하단 잎 발판 원본을 찾아 적용했다.'
};
const j=JSON.parse(fs.readFileSync(base+'.json','utf8'));
const {readCsv}=require('../../tools/msw/builders/dataset_generation_support.cjs');
const {SCENES}=require('../../tools/msw/builders/patch_manual_activity_landscapes.cjs');
const rows=readCsv('RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv').rows;
for(const scene of j.scenes){
 scene.remaining=updates[scene.key];
 scene.initialCandidates=scene.assets; delete scene.assets;
 const slots=new Set(['FLOOR',...SCENES[scene.key].layers.map(x=>x[0])]);
 scene.appliedAssets=rows.filter(r=>r.assetKey.startsWith('UI.SCENE_'+scene.key+'.')&&slots.has(r.assetKey.split('.').pop())).map(r=>({assetKey:r.assetKey,ruid:r.ruid}));
}
j.revision='reference-image-decoration';
j.implementation.assetKeyPattern='UI.SCENE_<variant>.<slot>';j.implementation.catalogKeys=33;
j.implementation.decorationManifest='../Assets/BackgroundRUID_20261005/decoration-assets.json';
j.implementation.compositionPreview='../Assets/BackgroundRUID_20261005/applied-composition.jpg';
fs.writeFileSync(base+'.json',JSON.stringify(j,null,2)+'\n');
let m=fs.readFileSync(base+'.md','utf8');
m=m.replace('적용·검증 범위는 §10을 따른다.','현재 적용·검증 범위는 §10~11을 따른다. §2~7 표는 최초 검색 후보이며 현재 적용 목록은 §11 및 JSON의 appliedAssets다.');
let n=0;m=m.replace(/\*\*남은 확인:\*\*[^\n]+/g,()=> '**현재 적용/차이:** '+updates[['LAVA','CANYON','SNOW_FOREST','SNOW_HARBOR','RUINS','FOREST'][n++]]);
m=m.replace('잎이 풍성한 발판은 아직 확정하지 않았다.','이후 §11에서 첨부와 일치하는 거목·잎 발판 조합으로 교체했다.');
m=m.replace('활성 배경 1개, 발판 4개,','활성 배경 1개, 숲 합성 발판 1개·다른 변형 발판 4개,');
m=m.replace('`UI.SCENE_<변형>.BACK`, `.DECO`, `.FLOOR` 총 18키','`UI.SCENE_<변형>.<slot>` 총 33키(기본 BACK/DECO/FLOOR 및 LEDGE/CEILING/HAZE/ROCK/SKULL/ROPE/BRIDGE/CLOUD/BOAT/SAIL/CLIFF 장식 슬롯)');
m=m.replace('배경색 → 원경/장식 → 반복 발판 4개 순','배경색 → 원경/장식 → 숲 합성 발판 1개 또는 다른 변형의 반복 발판 4개 순');
m=m.replace('- 용암·설원 숲·숲 발판은 위에서 명시한 대체 후보를 실제 배치한 상태다. 참고 이미지와 동일한 자연 바위·잎 지면을 찾았다는 의미는 아니다. 용암 빈 영역은 주황 바탕색으로 채웠다.','- 숲은 첨부와 일치하는 거목·잎 발판 원본을 적용했다. 용암과 설원 숲의 자연 바위 발판은 여전히 대체 구성이며 자세한 차이는 §11을 따른다.');
m=m.replace('검증은 Maker MCP `refresh', '초기 적용 검증은 Maker MCP `refresh');
m+='\n## 11. 첨부 이미지 구도 반영\n\n광맥·소대 조우·일반 이벤트와 배경 시연에 같은 공용 장면을 적용했다. 숲은 밝은 거목 원경과 상단 양쪽/하단 잎 발판 원본, 용암은 붉은 균열 천장·기둥·높은 발판·용암빛 원경, 협곡은 절벽·해골·밧줄, 설원 숲은 침엽수·눈 발판·로프 다리, 빙항은 왼쪽 배와 돛·오른쪽 높은 얼음집, 유적은 중앙 성탑·양쪽 절벽·무너진 아치로 구성한다. 장식은 입력을 받지 않으며 기존 광석·대원 기준 높이를 유지한다. 지면은 장식보다 앞에 그려지고, 용암·협곡·유적은 지층 부분을 마스크로 잘라 잇는다.\n\n![적용 배치 미리보기](../Assets/BackgroundRUID_20261005/applied-composition.jpg)\n\n위 이미지는 실제 UIBuilder 배치 좌표와 원본 sprite로 만든 오프라인 합성 미리보기이며 Maker 실행 캡처가 아니다. 변경된 20개 슬롯의 RUID·원본 크기·출처는 [장식 메타데이터](../Assets/BackgroundRUID_20261005/decoration-assets.json)에 기록했다. 전체 카탈로그는 33키이며 현재 숲 장면에서 사용하지 않는 기존 DECO 슬롯을 포함한다. 숲 이외의 대체 원본 차이는 §2~6의 현재 적용/차이에 명시한다.\n';
fs.writeFileSync(base+'.md',m);
for(const p of ['Docs/GDD_Appendices/16_UI_Implementation_Spec.md','Docs/Architecture_Guide.md','RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md','RootDesk/MyDesk/Data/Catalogs/ASSET_EDIT_HERE.md']){
 let s=fs.readFileSync(p,'utf8');
 s=s.replaceAll('UI.SCENE_<variant>.BACK/DECO/FLOOR` 18키','UI.SCENE_<variant>.<slot>` 33키').replaceAll('UI.SCENE_<variant>.BACK/DECO/FLOOR 18키','UI.SCENE_<variant>.<slot> 33키').replaceAll('UI.SCENE_<variant>.BACK/DECO/FLOOR를','UI.SCENE_<variant>.<slot>의 기본·장식 리소스를');
 s=s.replace('발판 4개를 반복 배치한다.','숲은 상단 양쪽/하단 지면을 포함한 합성 잎 발판 1개, 나머지는 발판 4개를 배치한다. 용암 천장·협곡 해골/밧줄·설원 로프 다리·빙항 배/돛·유적 절벽을 함께 구성하며 지면은 장식 앞에 그린다. 용암/협곡/유적의 바닥은 암벽 하단을 마스크로 잘라 연결한다.');
 fs.writeFileSync(p,s);
}
fs.copyFileSync('output/background-ruid/decor-composition.jpg','Docs/Assets/BackgroundRUID_20261005/applied-composition.jpg');
