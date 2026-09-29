# 수동 탐험 오류 수정 및 후속 작업

2026-09-29. 전투 조기 종료 수정 후 전투 상세·상태·스택 연출까지 코드와 UI에 반영했다. 5테마 배경·차원 보스 색상 조명도 코드/UI에 반영했다. 운영 QA는 로컬 160개 회귀와 회수 작업함 시나리오를 통과하고 복원·예약 결함을 수정했다. Maker 검증·팬더 사각형 조사·사운드·운영 실기 QA는 남아 있다.

## 전투가 바로 끝나는 원인과 수정

서버 HeadlessCombatLogic.InitializeBattleState는 placement-hex-56-monster-balance-v12를 생성하지만 ExpeditionCombatSessionOrchestratorLogic.BeginCombatReplay는 v11만 재생하도록 남아 있었다. 새 전투가 LEGACY_RESULT_ONLY 분기로 들어가 StopReplay 후 END를 즉시 표시했다. 확인된 원인은 전투 계산과 화면 재생 사이의 버전 판정 불일치다.

- [x] 클라이언트 허용 버전을 서버의 v12와 일치시키고 CURRENT_REPLAY 진단 로그 추가.
- [x] 고유 스킬 Maker 진단 fixture와 현재 규칙을 설명하는 문서의 버전 갱신.
- [x] 회귀 테스트가 서버 소스의 실제 버전을 읽도록 변경. 수동/자동 × 몬스터/보스/라이벌 × 현재/v11/v8/빈 버전 24조합 검증.
- [ ] Maker refresh → build logs → play → 수동 탐험 일반 몬스터·일반/히든/차원 보스 확인. 현재 연결에는 Maker 실행·로그 도구가 없어 미실행.

과거 버전 기록은 기존 정책대로 결과만 표시하고 재계산·재보상하지 않는다. 실기 검증은 정상 Navigate 진입 후 CURRENT_REPLAY 로그와 SPAWN→전투 cue→마지막 타격/사망→END→결과→지도 복귀 순서를 확인한다. 배속·일시정지·스킵·연속 전투·패배 후 후퇴를 포함한다. 로컬 Lua 테스트는 네이티브 화면·사운드 검증을 대체하지 않는다.

## 나눈 작업 문서

1. [전투 상세·상태·스택 연출](Combat_Inspection_Status_Plan_20260929.md)
2. [테마·사운드·팬더 주변 표시](Theme_Audio_Plan_20260929.md)
3. [운영 관리 검증](Operator_Management_QA_Plan_20260929.md)

다음 확인: 전투 수정과 전투 상세·아이콘·툴팁·스택 연출의 Maker 등록/빌드/실기 검증 및 테마 확인 → 팬더 사각형 조사와 사운드. 운영 QA는 별도 테스트 계정으로 진행한다. 전투 상세 구현과 로컬 테스트 결과는 첫 번째 문서에 기록했으며, 실기 완료로 간주하지 않는다.

## 로컬 검증 결과

combat_evolution_deadline_regression 8개(재생 분기 24조합 포함), combat_intro_presentation_regression 5개, combat_outcome_presentation_regression 11개, combat_death_presentation_regression 5개, boss_skill_expansion_regression 11개: 합계 40개 통과. 기존 종료/사망 테스트가 새 ReleasePassiveEffects 메서드를 로드하지 않아 발생한 테스트 환경 오류도 실제 메서드를 로드하도록 보완했다. Maker 빌드·실제 화면 검증은 미실행이다.
