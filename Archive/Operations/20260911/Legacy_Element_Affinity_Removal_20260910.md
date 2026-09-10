> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GameDesignDocument.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 레거시 속성 상성 제거 (2026-09-10)

플레이어 속성 계산은 화염·냉기·전기·독 강화와 해당 속성 저항만 사용한다. 던전 테마의 몬스터 약점은 유지한다.

## 변경

- `CombatFormulaLogic.GetElementBp` 및 동일 속성 반감·자연/물 순환·빛/어둠 상성 제거.
- 피해 계산의 HALF/IMMUNE 분기 제거. 명시적 몬스터 WEAK만 속성 피해 2배 적용.
- 플레이어 프로필의 `defenseElement` 수용 및 특정 편성 위치 LIGHT 기본값 제거. 수동탐험 상대 소대 변환에서도 방어 속성을 주입하지 않는다.
- 과거 몬스터 방어 관계를 수치 저항으로 바꾸던 `BuildCanonicalElementResists`와 호환 래퍼 제거.
- 사용하지 않는 동일 속성 반감·면역 상수 행 제거 및 데이터 manifest 행 수 동기화.
- 4대 속성이 아닌 과거 공격 값은 속성 보정 없이 계산. 과거 저장 자료나 리플레이 파일은 소급 변경하지 않는다.
- 기획서 본문, 공식·성장 부록, 카탈로그 편집 안내에 플레이어 계산 정책 명시.

## 검증

첫 Play에서 삭제한 상수 행과 manifest 행 수 불일치로 카탈로그 초기화 오류가 발생했다. manifest 수정 후 재검증했다.

- Maker refresh → build Error 0 (672개 로그), Play에서 `DE-ARCH PROJECT_READY` 확인.
- `element_resistance_only_checks.lua`: 4속성 강화, 저항 50%, 상한 90%, 과거 방어 속성·HALF·IMMUNE 무시, 비지원 속성 보정 없음, 명시적 약점 배율 통과. `DE-ELEMENT-ONLY ALL_PASS` 확인.
- `dungeon_theme_weakness_checks.lua`: 5테마 × 5종류 × 4속성 및 테마 별칭·차원보스 예외 재검증. `DE-THEME-WEAKNESS ALL_PASS` 확인.
- 수정 후 Play normal 로그에서 오류 없음. 검증 후 Maker stop.
- canonical dungeon content audit 통과, contentDrift 0. git diff whitespace 검사 통과.

서버의 실제 피해 계산과 전투 유닛 구성 경로를 검증했다. UI를 통한 PvP 한 경기 전체 진행은 별도로 수행하지 않았다.
