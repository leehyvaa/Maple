const fs=require('fs');
const {readCsv}=require('../../tools/msw/builders/dataset_generation_support.cjs');
const {SCENES}=require('../../tools/msw/builders/patch_manual_activity_landscapes.cjs');
const base='Docs/plan/Battle_Mining_Background_RUID_Catalog_20261005';
const notes={
 LAVA:'천장을 연속 배치하고 용암 기둥을 지면에 붙였다. 바닥과 양끝 발판은 잘린 절벽 대신 거친 광산 암반 원본을 사용한다. 암반에는 첨부의 주황 균열이 없어 대체 원본이다.',
 CANYON:'왼쪽 절벽을 주 지형으로 두고 오른쪽 뾰족한 바위 발판에 밧줄과 해골을 부착했다. 하단 돌 원본을 세 줄로 겹쳐 틈 없이 연결한다. 완성 지도 전체와 동일한 원본 조합은 아니다.',
 SNOW_FOREST:'눈 덮인 자연 암반 바닥과 양끝 발판을 적용했다. 다리의 양끝 기둥 밑면을 발판 윗면에 맞추고 침엽수는 양옆에 배치했다. 오르비스탑 석재 발판은 사용하지 않는다.',
 SNOW_HARBOR:'첨부와 일치하는 붉은 줄무늬 돛·객실 탐사선 단일 원본을 왼쪽에 적용했다. 오른쪽 얼음집을 바닥에 붙이고 눈 덮인 얼음 절벽 지면으로 연결한다. 항구 전체 배치의 완전 동일 복원은 아니다.',
 RUINS:'뾰족한 성탑을 직사각형 회녹색 성채로 교체했다. 황갈색 절벽은 양옆, 석조 아치는 오른쪽에 두고 하단 돌 바닥을 연결한다. 첨부 중앙 성채와 전체 지형의 동일 원본은 아니다.',
 FOREST:'기존 거목 배경과 상단 양쪽·하단 잎 발판을 그대로 유지했다. 변경 전후 실제 UI의 숲 엔티티 데이터가 동일하다.'
};
const j=JSON.parse(fs.readFileSync(base+'.json','utf8'));
const rows=readCsv('RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv').rows;
for(const scene of j.scenes){
 scene.remaining=notes[scene.key];
 const slots=new Set(['FLOOR',...SCENES[scene.key].layers.map(x=>x[0])]);
 scene.appliedAssets=rows.filter(r=>r.assetKey.startsWith('UI.SCENE_'+scene.key+'.')&&slots.has(r.slot)).map(r=>({assetKey:r.assetKey,ruid:r.ruid}));
 scene.layout=SCENES[scene.key];
}
j.revision='non-forest-grounded-layout-rebuild';
j.implementation.activeUniqueSprites=25;
fs.writeFileSync(base+'.json',JSON.stringify(j,null,2)+'\n');
let m=fs.readFileSync(base+'.md','utf8'),i=0;
m=m.replace(/\*\*현재 적용\/차이:\*\*[^\n]+/g,()=> '**현재 적용/차이:** '+notes[['LAVA','CANYON','SNOW_FOREST','SNOW_HARBOR','RUINS','FOREST'][i++]]);
m=m.replace('활성 배경 1개, 숲 합성 발판 1개·다른 변형 발판 4개,','활성 배경 1개, 숲 합성 발판 1개·협곡/유적 돌 발판 12개·나머지 발판 4개,');
m=m.replace('숲 합성 발판 1개 또는 다른 변형의 반복 발판 4개 순','숲 합성 발판 1개, 협곡/유적 돌 발판 12개(4열×3줄), 나머지 반복 발판 4개 순');
m=m.replace('용암과 설원 숲의 자연 바위 발판은 여전히 대체 구성이며','용암의 암반은 균열이 없는 대체 원본이며 설원 숲은 자연 바위 발판으로 교체했다.');
m=m.slice(0,m.indexOf('## 11.'))+`## 11. 숲 유지·나머지 5개 장면 재배치\n\n광맥·소대 조우·일반 이벤트와 배경 시연은 공용 빌더의 같은 배치를 사용한다. 숲의 원경·잎 발판·위치·크기는 유지하고, 나머지 장면의 지형과 오브젝트 배치를 다시 작성했다. 잘린 절벽 띠를 지면으로 쓰던 마스크를 제거하고 실제 바닥 원본을 사용한다. 지면은 장식보다 앞에 그리며 광석/대원 기준 높이는 유지한다.\n\n| 장면 | 현재 배치 |\n|---|---|\n`+Object.entries(notes).map(([k,v])=>`| ${k} | ${v} |`).join('\n')+`\n\n![재배치 미리보기](../Assets/BackgroundRUID_20261005/applied-composition.jpg)\n\n위 이미지는 실제 UIBuilder 배치 좌표와 원본 sprite로 만든 오프라인 합성 미리보기이며 Maker 실행 캡처가 아니다. 현재 RUID·원본 크기·출처는 [장식 메타데이터](../Assets/BackgroundRUID_20261005/decoration-assets.json)와 JSON appliedAssets에 기록했다. 전체 카탈로그는 호환 슬롯을 포함한 33키다. 사용하지 않는 기존 장식 키도 보존한다.\n\n최종 검증: UIBuilder 정적 검사에서 실제 탐험/시연 4개 영역의 sprite 276개 RUID·입력 비활성·지면 순서·마스크를 확인했다. 숲 엔티티 6개는 변경 전후 데이터가 동일했다. Maker MCP에서 홈 버튼 등록 콜백 → 배경 시연 12조합 → 홈 복귀/재진입 → Navigate OPEN_MANUAL → 탐험 픽스처 순으로 실행했다. 성공 로그는 BACKGROUND_SHOWCASE_PASS cases=12 callbacks=9, BACKGROUND_SHOWCASE_REOPEN_PASS homeReturn=true defaultsRestored=true callbacks=9, LANDSCAPE_PASS scenes=64 uniqueSprites=25 oreBaseline=-310 squadBaseline=-120 eventRestore=true다. 빌드 오류 0·경고 72, 실행 오류 0·기존 시작 성능 경고 1을 확인하고 Play를 종료했다. 검증은 등록 이벤트/속성/실제 리소스 로딩 검사이며 물리 마우스 클릭이나 Maker 화면 캡처는 아니다. 이전 §10의 초기 검색·검증은 당시 이력이다.\n`;
fs.writeFileSync(base+'.md',m);
const current='숲은 합성 잎 발판 1개를 유지한다. 협곡/유적은 돌 바닥 4열×3줄을 겹쳐 연결하고 용암·설원 숲·빙항은 바닥 원본 4개를 잇는다. 절벽 하단을 자르는 지층 마스크는 사용하지 않는다. 용암은 연속 천장·지면에 붙은 기둥과 양끝 발판, 협곡은 왼쪽 절벽·오른쪽 해골/밧줄 발판, 설원 숲은 자연 눈 바위에 연결된 다리, 빙항은 왼쪽 돛/객실 단일 탐사선·오른쪽 얼음집, 유적은 중앙 직사각형 성채·양옆 절벽·오른쪽 아치로 배치한다.';
for(const p of ['Docs/GDD_Appendices/16_UI_Implementation_Spec.md','Docs/Architecture_Guide.md','RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md','RootDesk/MyDesk/Data/Catalogs/ASSET_EDIT_HERE.md']){
 let s=fs.readFileSync(p,'utf8');
 if(p.endsWith('ASSET_EDIT_HERE.md'))s=s.replace('숲은 상단 양쪽/하단 지면을 포함한 합성 잎 발판 1개, 나머지는 발판 4개를 배치한다. 용암 천장·협곡 해골/밧줄·설원 로프 다리·빙항 배/돛·유적 절벽을 함께 구성하며 지면은 장식 앞에 그린다. 용암/협곡/유적의 바닥은 암벽 하단을 마스크로 잘라 연결한다.',current);
 else if(p.endsWith('16_UI_Implementation_Spec.md'))s=s.replace('UI용 발판 그림이고 물리 충돌 발판은 아니다.',current+' UI용 발판 그림이고 물리 충돌 발판은 아니다.');
 else if(p.endsWith('Architecture_Guide.md'))s=s.replace('두 프레젠테이션 CSV가 RUID, patch_manual_activity_landscapes.cjs가 원본 비율·마스크·발판 배치를 소유한다.', '두 프레젠테이션 CSV가 RUID, patch_manual_activity_landscapes.cjs가 원본 비율·영역 마스크·발판 배치를 소유한다. '+current);
 else s=s.replace('지도 `MAP_BACKDROP`와 별도이며 배치는 `ASSET_EDIT_HERE.md` 참조','숲 구도를 보존하고 나머지 5변형은 바닥/오브젝트를 재배치했다. 지도 `MAP_BACKDROP`와 별도이며 배치는 `ASSET_EDIT_HERE.md` 참조');
 fs.writeFileSync(p,s);
}
fs.copyFileSync('output/background-ruid/decor-composition.jpg','Docs/Assets/BackgroundRUID_20261005/applied-composition.jpg');
