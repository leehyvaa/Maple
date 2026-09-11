> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 협곡 전환 잔재 점검 — 2026-09-10

작업 브랜치: `feature/dungeon-theme-affinity`. ui 병합은 하지 않는다.

## 수정한 누락

- 협곡 일반 몬스터 풀의 비행형 70% 우대를 폐기했다. 일반 항목은 모두 가중치 100이며, 몬스터 구성·배치는 후속 작업에서 조정한다. 엘리트·보스의 별도 풀과 협곡 비차원 몬스터 회피 +500bp는 유지한다.
- 리그 `ChampionsTerrainData.dungeonTheme`의 `UNDERWATER`를 `CANYON`으로 바꾸고, 지형 표시 문구 `침수 동굴`을 `바람 협곡`으로 바꿨다.
- 콘텐츠·마스터 몬스터·히든 보스·로딩 생성 도구의 해저 테마, 설명, 배경 RUID를 협곡과 일치시켰다. 생성 도구가 기존 던전·재료 ID와 새 테마 ID를 혼동하지 않도록 분리했다.
- `master/monsters.json`, `events.json`, `dungeon_monster_pools.json`을 현재 CSV와 맞췄다. 마스터에 빠져 있던 기존 이동력 보상 연산도 동기화하여 재생성이 현행 보상을 삭제하지 않게 했다. 장비 참고 데이터의 속성과 협곡 옵션도 최신화했다. 선언 파일·스키마 해시를 갱신했다.
- 야영지의 `IGNORE_POST_COMBAT_SUPPLY_COST`가 옛 필드에 적립만 되고 전투 후 소비되지 않던 누락을 수정했다. `canyonPostCombatSupplyExemptions`로 적립하고, 비용이 발생하는 협곡 전투 종료에서만 1회 소비한다. 옛 `underwaterPostCombatSupplyExemptions`는 읽어서 이전하고 제거한다. 이동·다른 테마 전투에서는 소비하지 않는다.
- 밸런스 상수·탐험 상세·성장/경제 문서와 데이터 편집 안내를 현재 구현에 맞췄다.

## 의도적으로 유지한 호환 식별자

`DUN_*_UNDERWATER`, `MAT_UNDERWATER_ESSENCE*`, `luminous_bloom_underwater`, `evt_air_pocket`, `evt_sunken_altar`, `trap_pool_underwater`, 기존 번역 키, 리그 지형 ID `FLOODED_CAVERN`은 연결 키다. 저장된 진행·인벤토리·이벤트·리그 기록을 끊지 않도록 유지한다. 이 ID가 해저 규칙을 별도로 활성화하지는 않는다. 실제 테마는 `CANYON`, 구 테마 문자열은 `ContentThemeData`의 별칭으로 처리된다. 로딩도 옛 문자열을 협곡으로 정규화한다.

물고기 등 미사용 종의 정의와 예비 `boss_dimensional_underwater`는 남겨 둔다. 현재 협곡 풀과 차원보스 활성 풀을 바꾸는 잔존 분기가 아니며, 몬스터 배치 조정은 이번 범위에서 하지 않는다. 과거 기록인 `Archive/`·`.ai-bridge/`와 미사용 해저 이미지 파일은 소급 삭제하지 않는다. 활성 로딩 manifest는 공식 협곡 리소스를 가리킨다.

## 검증 범위와 결과

- 콘텐츠 재생성: 10개 CSV 모두 현행과 일치, 참조 검사 통과.
- 마스터 검사: 실패 0, 경고 0, CSV 차이 0.
- 로딩 생성 도구: 임시 작업 공간에서 실행하여 화면·팁·번역·키 목록 4개 CSV 일치.
- 히든 보스 생성 도구: 임시 작업 공간에서 던전 20·트리거 40·히든 풀 20 생성. 존재하지 않는 `MAT_CANYON_ESSENCE`나 미정의 보스 ID 생성 없음.
- Maker refresh/build: Error 0. Play 중 `DE-CANYON-AUDIT ALL_PASS` 확인. 동일 가중치, 리그 테마, 구·신 JSON 저장 필드 로드, 보급 면제 적립과 1회 소비, 이동·타 테마 비소비 통과.
- 20개 던전 × 일반·엘리트·일반 보스·히든 보스·차원보스 회귀 검사에서 `DE-FOUR-ELEMENT ALL_PASS` 확인. 테마 공격, 회피 보너스, 차원보스 제외, 구 속성 저장값 호환 통과 후 Play를 종료했다.
- Maker 임의 실행문의 `JSONEncode`는 `UnknownType`으로 실패했다. 따라서 이 검증을 저장 왕복 성공으로 취급하지 않는다. JSONDecode로 구·신 저장 입력을 각각 만들어 실제 도메인 소비 함수를 검증했다.
- DB 점검은 저장 스키마·참조 키·호환 코드와 테스트 입력까지다. 운영 DB의 전체 이용자 레코드를 조회하거나 일괄 수정하지 않았다.
