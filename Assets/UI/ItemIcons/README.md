# 아이템·상점 아이콘 교체

각성석 3종은 사용자 지정 공식 RUID로 대체했다. low/mid/high의 표시명·등급은 영웅/전설/궁극이며 잠재력 상한은 80/90/100을 유지한다. `official` 항목의 과거 생성본은 `previousGeneratedAsset`에 보관하며 현재 아이콘으로 사용하지 않는다.

- 범위: GameCatalog 아이템·상점 탭에 연결되는 실제 인게임 아이콘.
- 생성: 내장 ImageGen, 메이플스토리풍 픽셀 아이템, 투명 배경, 글자·슬롯 테두리 제외.
- 저장소: 그룹 `D3vBO`, `asset_create_group_resource_storage_item`, sprite/item.
- 보존: 차원결정(`dimension_crystal`), `skill_stone.*`, `expedition_rename_ticket`. 차원결정 파편은 2026-09-30 생성 아이콘으로 교체해 manifest 항목으로 관리한다.
- `manifest.json`의 항목별 상태·기존 RUID·새 RUID를 확인한다. `uploaded`는 업로드만 완료한 상태이며 인게임 연결·Maker 검증 완료를 뜻하지 않는다.
- PNG는 생성 원본을 보관한다. 같은 기존 아이콘을 공유하던 항목도 아이템 ID별로 연결하며 RUID 전역 치환은 하지 않는다.

총 104종(아이템 101종·상점 전용 3종)을 등록했다. 실제 연결은 `GrowthItemCatalogData.csv`, `PresentationAssetData.csv`, `PresentationAssetVariantData.csv`에서 관리하며 열쇠는 `UI.REWARD_ITEM.TREASURE_KEY`를 사용한다. 생성 프롬프트는 manifest에 보관한다. GameCatalog는 동일 RUID의 업로드 원본을 캐시에 복사하므로 공개 검색 CDN에 없는 그룹 에셋도 표시한다.

검사: `node tools/msw/tests/ui/item_icon_mapping_regression.mjs`. 다시 연결할 때는 `node tools/msw/builders/prepare_item_icon_patch.mjs`가 출력한 패치를 검토해 적용한다.
