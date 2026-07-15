# 에셋 편집 시작점

자주 교체하는 실제 플레이 에셋은 `M2PresentationAssetData.csv`에서 수정합니다.

## 가장 자주 하는 작업

| 작업 | 수정 파일 |
|---|---|
| 현재 전투 스킬 효과·투사체·M1 몬스터 애니메이션·클릭음 교체 | `M2PresentationAssetData.csv` |
| 성장·탐험 스킬 외형 계약 | `M2SkillVisualData.csv` |
| 몬스터 외형 | `M2MonsterVisualData.csv` |
| 캐릭터 본체·헤어·얼굴·옷·무기 | `M2AvatarVisualData.csv` |
| 랜덤 생성 아바타 후보 | `M2AvatarPartPoolData.csv` |
| 캐시 날개 상품명·소유 상품 | `M2ShopProductData.csv` |
| 캐시 날개 실제 RUID | `M2PresentationAssetData.csv`의 `COSMETIC.<cosmeticId>` |
| 장비 외형과 인벤토리 아이콘 | `M2EquipmentVisualData.csv` |
| 전투 스킬 수치·쿨다운 | `M2CombatSkillData.csv` |
| 전투 스킬 효과 트리 | `M2CombatEffectData.csv` |
| 던전 노드 위치·연결·그래프 변형 | `M2DungeonNodeData.csv`, `M2DungeonEdgeData.csv`, `M2DungeonGraphData.csv`, `M2DungeonGraphNodeData.csv` |
| 실제 월드 맵 배경·타일·오브젝트·NPC·포털 | `map/map01.map`을 Maker 또는 MapBuilder로 수정; 먼저 아래 인벤토리 명령으로 대상 path와 RUID 확인 |

## 월드 맵 에셋을 한눈에 찾기

프로젝트 루트에서 `node tools/msw/asset_inventory.cjs map01 --summary`를 실행하면 MapBuilder가 현재 맵을 읽어 가장 많이 재사용된 에셋 10개와 다음 요약을 JSON으로 보여 줍니다. 특정 모델이나 RUID의 전체 사용처를 찾을 때는 `--summary`를 빼고 `--model=mapobject` 또는 `--ruid=<32자 RUID>`를 붙입니다.

- `tileMapMode`, 중력, 엔티티·foothold 수
- 반복 사용 중인 `modelId`와 배치 개수
- 모든 `SpriteRUID`, `TileSetRUID`, `TemplateRUID` 등의 사용 개수
- 각 RUID를 쓰는 대표 엔티티 path 3개

현재 `map01`은 MapleTile(`TileMapMode=0`)이며 주요 모델 배치는 `foothold` 62개, `rope` 62개, `mapobject` 35개, `staticnpc` 24개, `maplemaplayer` 8개, `tilemap` 8개, `portal` 7개입니다. 전체 반복 인스턴스를 바꿀 때는 원본 모델을, 특정 한 곳만 바꿀 때는 출력된 엔티티 path의 인스턴스를 수정합니다. `.map` JSON을 직접 고치지 말고 Maker 또는 MapBuilder를 사용합니다.

## 스킬 하나를 한눈에 찾기

`node tools/msw/skill_inventory.cjs --summary`는 등급·종류별 개수와 무결성 문제만 짧게 출력합니다. `--id=skill_power_strike`처럼 안정 `skillId`를 넘기면 정의·표시명·등급·쿨다운·레거시 별칭·아바타 액션·효과/투사체 RUID·실시간 전투 타이밍과 효과 노드 수가 한 JSON에 나옵니다. 인자 없이 실행하면 모든 스킬을 출력합니다. `issues`가 비어 있지 않으면 Definition/Presentation/Visual 중 누락되거나 표시명이 어긋난 것이므로 새 스킬을 출시하지 않습니다.

RUID만 교체할 때는 기존 `assetKey`, `category`, `ownerId`, `slot`, `resourceType`, `rendererUsage`를 유지하고 `ruid`만 바꿉니다. 장비는 RUID의 실제 avataritem 카테고리와 `avatarSlot`이 일치해야 합니다. 변경 후 Maker에서 Refresh하고 `DE-ASSET CATALOG_READY`, `DE-ASSET PRESENTATION_BOUND`, `DE-PH10 CONTENT_OK`, `DE-ARCH PROJECT_READY` 로그를 확인합니다.

전체 절차는 `Docs/Asset_Management_Guide.md`를 참고합니다.

수치·확률·비용·시간·저장 스키마를 바꾸려면 같은 폴더의 `DATA_EDIT_HERE.md`에서 도메인별 원본 CSV를 먼저 찾습니다.

아바타 후보 수와 보유 날개 이름은 서버의 `appearanceOptions` DTO로 자동 투영됩니다. 헤어·얼굴·복장 후보를 추가하거나 날개 상품을 교체할 때 `CharacterDetailUILogic.mlua`의 숫자나 라벨을 수정하지 마세요.
