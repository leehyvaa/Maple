> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 던전 테마 약점 적용 및 검증 (2026-09-10)

> 이 문서는 최초 약점 도입 당시 기록이다. `5f2e88ed`의 feature/ui에는 후속 테마 개편까지 병합되었다. 현재 공격/약점은 숲 EARTH/WIND, 용암 FIRE/ICE, 설원 ICE/FIRE, 유적 중립/중립, 협곡 WIND/EARTH이며 해저는 협곡으로 대체되었다. 아래 독·전기·해저 표와 병합 대기 설명을 현재 계약으로 사용하지 않는다. 정본은 ContentThemeData.csv와 [GDD](../../../Docs/GameDesignDocument.md)다.

`feature/ui`에서 분기한 `feature/dungeon-theme-affinity` 작업이다. ui 병합은 별도 지시 후 진행한다.

## 적용 정책

- 숲=독, 용암=냉기, 설원=화염, 해저=전기 약점. 유적은 모든 속성 중립.
- 일반·엘리트·일반 보스·히든 보스 전체에 등장 던전 테마 기준으로 적용한다.
- 차원보스는 테마와 무관하게 모든 속성 중립이다.
- 순환 상성과 몬스터 저항·반감·면역은 적용하지 않는다. 공격 속성과 플레이어 저항은 기존 동작을 유지한다.
- 약점은 기존 공식의 속성 피해 부분 2배이다. 총 피해 100, 속성 비중 30%라면 결과는 130이다.

## 구현 경로

`ContentThemeData.csv.weakElement`를 `DungeonContentRepositoryParseLogic`에서 검증한다. `DungeonCombatCatalogLogic.BuildThemeElementDefense`가 4속성의 명시적 WEAK/NEUTRAL 상태를 만든다. `HeadlessCombatUnitTargetLogic.AppendMonsterUnits`에서도 테마 정책을 적용해 구형 encounter의 수치 저항과 방어 속성이 섞이지 않게 한다. `CombatFormulaLogic`은 NEUTRAL을 명시적으로 처리한다.

기존에 생성된 전투 유닛이나 과거 리플레이를 소급 수정하지 않는다. 새 전투 유닛 생성 시 정책을 적용한다.

## 검증 결과

- Maker refresh 후 build 로그: Error 0. Play 후 최종 build 로그 657건 중 Error 0.
- `dungeon_theme_weakness_checks.lua`: 5테마 × 5종류 × 4속성, 약점/중립 실제 피해 및 속성 비중 30% 계산 통과. 구형 저항·면역 데이터 덮어쓰기, 원본 불변, 테마 별칭, 테마 없는 차원보스 중립 확인. `DE-THEME-WEAKNESS ALL_PASS` 확인.
- `dungeon_theme_encounter_checks.lua`: 실제 던전 카탈로그 20개 × 5종류 생성 검사. `DE-THEME-ENCOUNTER ALL_PASS encounters=100` 확인.
- 런타임 normal 로그에 검사 오류 없음. 검증 후 Maker stop 수행.
- `audit_canonical_dungeon_content.cjs` 통과, contentDrift 0.

검사는 서버에서 전투 데이터와 실제 피해 계산 경로를 실행했다. 일반·자동탐험 UI를 통한 전체 플레이 완료까지 검증한 것은 아니다. 플레이어 계정 보상이나 저장 데이터를 변경하는 테스트는 수행하지 않았다.

기획서 본문, 부록 04·05·09·10, 카탈로그 DATA_EDIT_HERE를 함께 갱신했다.
