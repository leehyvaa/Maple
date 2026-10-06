# 테마별 전투 배경 이미지

확인일: 2026-10-06 · 적용 범위: 전투 대기와 전투 리플레이의 바닥 배경 · 테마별 하급부터 최상급까지 공통

5개 테마 모두 전투 전용 `COMBAT_BACKDROP` 이미지를 사용한다. 용암은 검은 화산암과 용암 흐름, 설원은 눈과 푸른 얼음, 유적은 낡은 석재 안뜰과 무너진 성벽을 사용한다.

[이미지 갤러리 열기](Combat_Background_Theme_Gallery.html)

## 테마별 연결 현황

| 테마 | 등록 이미지 | 적용 슬롯 | RUID |
|---|---|---|---|
| 숲 `FOREST` | ![숲 등록 이미지](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/forest-registered.png) | `COMBAT_BACKDROP` | `cd4c79afc9174f04bd8c54215ce5ccc6` |
| 용암 `LAVA` | ![용암 등록 이미지](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/lava-registered.png) | `COMBAT_BACKDROP` | `839b97f3e817445d8daaa51b9801ec22` |
| 협곡 `UNDERWATER` | ![협곡 등록 이미지](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/canyon-registered.png) | `COMBAT_BACKDROP` | `becc6a6b19f04bfd9950a498b9da2fc0` |
| 설원 `SNOW` | ![설원 등록 이미지](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/snow-registered.png) | `COMBAT_BACKDROP` | `731ff485aa6b4b079296b20b803cb078` |
| 유적 `RUINS` | ![유적 등록 이미지](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/ruins-registered.png) | `COMBAT_BACKDROP` | `f39f5781cc044b2f9c0faa50b0f05a0c` |

## 테마별 미리보기

### 숲

![숲 전투 배경](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/forest.png)

사용자가 제공한 숲 전투 바닥 이미지. 가장자리의 짙은 수풀과 중앙의 밝은 풀밭.

- RUID: `cd4c79afc9174f04bd8c54215ce5ccc6`
- 연결 키: `DUNGEON.DUN_LOW_FOREST.COMBAT_BACKDROP`
- 미리보기: 원본 미리보기
- 카탈로그 원본 경로: `SourceAssets/MapBackdropTopDownAB_20260929/A_claude/02_forest.png`

### 용암

![용암 전투 배경](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/lava.png)

중앙은 검은 화산암 전투 공간이고 가장자리에는 붉은 용암이 흐른다. 좁은 균열과 잔불로 용암 테마를 표현한다.

- RUID: `839b97f3e817445d8daaa51b9801ec22`
- 연결 키: `DUNGEON.DUN_LOW_LAVA.COMBAT_BACKDROP`
- 미리보기: 원본 미리보기
- 카탈로그 원본 경로: `Assets/Backgrounds/combat-lava-20261006.png`

### 협곡

![협곡 전투 배경](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/canyon.png)

왼쪽 아래·오른쪽 위 낭떠러지를 바깥 모서리로 옮겨 중앙 암반 배치 공간을 넓혔다. 가장자리의 층상 암벽과 절벽 그림자로 협곡의 높이감을 유지한다. 저장 호환 테마 ID는 UNDERWATER.

- RUID: `becc6a6b19f04bfd9950a498b9da2fc0`
- 연결 키: `DUNGEON.DUN_LOW_UNDERWATER.COMBAT_BACKDROP`
- 미리보기: 원본 미리보기
- 카탈로그 원본 경로: `Assets/Backgrounds/combat-canyon-20261006.png`

### 설원

![설원 전투 배경](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/snow.png)

눈과 푸른 얼음이 덮인 중앙 전투 공간을 눈 쌓인 암반과 얼음 결정이 둘러싼다.

- RUID: `731ff485aa6b4b079296b20b803cb078`
- 연결 키: `DUNGEON.DUN_LOW_SNOW.COMBAT_BACKDROP`
- 미리보기: 원본 미리보기 (1536×1024)
- 카탈로그 원본 경로: `Assets/Backgrounds/combat-snow-20261006.png`

### 유적

![유적 전투 배경](D:/NexonMaple/Maple/Docs/Assets/CombatBackgrounds_20261006/ruins.png)

닳은 석재 안뜰과 무너진 성벽·기둥·계단이 연결되고 가장자리의 이끼가 고대 유적 분위기를 만든다.

- RUID: `f39f5781cc044b2f9c0faa50b0f05a0c`
- 연결 키: `DUNGEON.DUN_LOW_RUINS.COMBAT_BACKDROP`
- 미리보기: 원본 미리보기 (1536×1024)
- 카탈로그 원본 경로: `Assets/Backgrounds/combat-ruins-20261006.png`

## 적용 규칙

전투 배경은 `DungeonThemePresentationLogic.ApplyCombat`이 선택한다. 던전의 `COMBAT_BACKDROP`을 먼저 조회하고, 없으면 `ManualExplorationMapViewPolicyLogic.BuildTheme`이 조회한 지도 배경을 사용한다. 높은 등급에 전투 전용 행이 없으면 같은 테마의 `DUN_LOW` 행을 공유한다.

테마 별칭은 `CANYON → UNDERWATER`, `VOLCANO → LAVA`, `GLACIER → SNOW`이다. PC와 모바일은 현재 위 5개 RUID를 사용한다. 실제 전투 화면에는 테마·보스 조명이 더해지므로 원본 이미지와 색감이 조금 달라질 수 있다.

## 원본과 변경 위치

숲 원본은 제공된 `C:/Users/djthe/Downloads/02_forest.png`를 문서 자산 폴더에 그대로 복사했다. 용암은 built-in imagegen으로 제작한 `Assets/Backgrounds/combat-lava-20261006.png`(1536×1024)를 D3vBO 그룹에 신규 등록했다. 생성 문구는 같은 폴더의 `combat-lava-20261006.prompt.txt`에 보존했다. 협곡도 built-in imagegen으로 `Assets/Backgrounds/combat-canyon-20261006.png`(1536×1024)를 새로 제작해 D3vBO 그룹에 등록했다. 낭떠러지를 바깥 모서리로 옮겨 중앙 배치 공간을 넓혔고 가장자리 층상 암벽의 높이감을 유지한다. 수정 문구는 `combat-canyon-20261006.prompt.txt`에 보존했다. 설원·유적도 built-in imagegen으로 제작한 `Assets/Backgrounds/combat-snow-20261006.png`·`combat-ruins-20261006.png`(각 1536×1024)를 D3vBO 그룹에 신규 등록했다. 생성 문구는 각각 같은 이름의 `.prompt.txt`에 보존했다. 모든 등록 썸네일은 현재 연결된 D3vBO 리소스 기준이다.

- [전투 이미지 카탈로그](../../RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv): 전투 전용 `COMBAT_BACKDROP` 및 대체 `MAP_BACKDROP` 연결
- [기기별 이미지 카탈로그](../../RootDesk/MyDesk/Data/Catalogs/PresentationAssetVariantData.csv): PC·모바일 이미지 재정의
- [전투 배경 선택 로직](../../RootDesk/MyDesk/Replay/Presentation/DungeonThemePresentationLogic.mlua): 적용 우선순위와 조명
- [자산 수정 안내](../../RootDesk/MyDesk/Data/Catalogs/ASSET_EDIT_HERE.md)
- [등록 정보와 이미지 목록](CombatBackgrounds_20261006/manifest.json)

광맥·이벤트의 횡스크롤 배경과 발판은 별도 `UI.SCENE_*` 리소스다. 해당 장면은 [채광·캐릭터 전투 배경 및 발판 RUID 후보](../plan/Battle_Mining_Background_RUID_Catalog_20261005.md)를 참고한다.

## 게임 적용 검증 (2026-10-06)

협곡 낭떠러지의 모서리 이동 수정 후 Maker Refresh와 빌드 오류 0건을 확인했다. 실제 client에서 5개 RUID를 `LoadSpriteAndWait`로 로드하고 하급·중급·상급·최상급 및 테마 별칭의 32개 조회가 위 이미지와 일치함을 확인했다. 긍정 로그는 `DE-FIX COMBAT_BACKGROUND_WIDE_PASS themes=5 aliases=32 spritesLoaded=5`다. 협곡 배치 준비 화면에서는 `DE-FIX CANYON_WIDE_RENDER_PASS screen=NODE preparing=true ruid=becc6a6b19f04bfd9950a498b9da2fc0`으로 새 이미지의 활성 연결을 확인했다.

새 용암·설원·유적·협곡은 `Navigate("START_MANUAL_REPLAY", ...)` 경로로 전투 배치 준비에 진입해 활성 Background의 ImageRUID를 확인했다. PC·모바일 variant는 각 새 테마의 동일 RUID를 가리킨다. 전투 대기·리플레이 배경, 보스 조명, 준비 화면 유지 및 종료 시 원상 복원 관련 회귀 검사 4개를 통과했다. 이는 전체 검사 통과를 의미하지 않는다. 갤러리는 1280px·390px에서 모든 이미지 로드와 가로 넘침 없음을 확인했다.
