const fs = require("fs");
for(const p of ['Docs/GDD_Appendices/16_UI_Implementation_Spec.md','Docs/Architecture_Guide.md','RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md','RootDesk/MyDesk/Data/Catalogs/ASSET_EDIT_HERE.md']){
 let s=fs.readFileSync(p,'utf8');
 s=s.replaceAll('UI.SCENE_<variant>.BACK/DECO/FLOOR` 18키','UI.SCENE_<variant>.<slot>` 33키').replaceAll('UI.SCENE_<variant>.BACK/DECO/FLOOR 18키','UI.SCENE_<variant>.<slot> 33키').replaceAll('UI.SCENE_<variant>.BACK/DECO/FLOOR를','UI.SCENE_<variant>.<slot>의 기본·장식 리소스를');
 s=s.replace('발판 4개를 반복 배치한다.','숲은 상단 양쪽/하단 지면을 포함한 합성 잎 발판 1개, 나머지는 발판 4개를 배치한다. 용암 천장·협곡 해골/밧줄·설원 로프 다리·빙항 배/돛·유적 절벽을 함께 구성하며 지면은 장식 앞에 그린다. 용암/협곡/유적의 바닥은 암벽 하단을 마스크로 잘라 연결한다.');
 fs.writeFileSync(p,s);
}
fs.copyFileSync('output/background-ruid/decor-composition.jpg','Docs/Assets/BackgroundRUID_20261005/applied-composition.jpg');
