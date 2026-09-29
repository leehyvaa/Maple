# 수동 탐험 오류 수정 및 후속 작업

2026-09-29. 전투 조기 종료 수정 후 전투 상세·상태·스택 연출까지 코드와 UI에 반영했다. 5테마 배경·차원 보스 색상 조명도 코드/UI에 반영했다. 운영 QA는 로컬 160개 회귀와 회수 작업함 시나리오를 통과하고 복원·예약 결함을 수정했다. Maker 검증·팬더 사각형 조사·사운드·운영 실기 QA는 남아 있다.

## 전투가 바로 끝나는 원인과 수정

서버 HeadlessCombatLogic.InitializeBattleState는 placement-hex-56-monster-balance-v12를 생성하지만 ExpeditionCombatSessionOrchestratorLogic.BeginCombatReplay는 v11만 재생하도록 남아 있었다. 새 전투가 LEGACY_RESULT_ONLY 분기로 들어가 StopReplay 후 END를 즉시 표시했다. 확인된 원인은 전투 계산과 화면 재생 사이의 버전 판정 불일치다.

- [x] 클라이언트에서 서버의 v12와 기존 v11 cue 재생을 허용하고 CURRENT_REPLAY 진단 로그 추가. 현재 화면 컨텍스트의 GetCombatPresentationKind로 종류를 읽는다.
- [x] 고유 스킬 Maker 진단 fixture와 현재 규칙을 설명하는 문서의 버전 갱신.
- [x] 회귀 테스트가 서버 소스의 실제 버전을 읽도록 변경. 수동/자동 × 몬스터/보스/라이벌 × 현재/v11/v8/빈 버전 24조합 검증.
- [ ] 실제 수동 탐험 일반 몬스터·일반/히든/차원 보스의 조우부터 결과까지 종합 확인. 병합 후 Maker 빌드와 합성 v12 재생 검증은 아래 범위에서 완료했다.

v11은 저장 cue를 재생하며, 더 오래된 버전 기록은 결과만 표시한다. 어느 경로도 재계산·재보상하지 않는다. 실기 검증은 정상 Navigate 진입 후 CURRENT_REPLAY 로그와 SPAWN→전투 cue→마지막 타격/사망→END→결과→지도 복귀 순서를 확인한다. 배속·일시정지·스킵·연속 전투·패배 후 후퇴를 포함한다. 로컬 Lua 테스트는 네이티브 화면·사운드 검증을 대체하지 않는다.

## 나눈 작업 문서

1. [전투 상세·상태·스택 연출](Combat_Inspection_Status_Plan_20260929.md)
2. [테마·사운드·팬더 주변 표시](Theme_Audio_Plan_20260929.md)
3. [운영 관리 검증](Operator_Management_QA_Plan_20260929.md)

다음 확인: 전투 수정과 전투 상세·아이콘·툴팁·스택 연출의 Maker 등록/빌드/실기 검증 및 테마 확인 → 팬더 사각형 조사와 사운드. 운영 QA는 별도 테스트 계정으로 진행한다. 전투 상세 구현과 로컬 테스트 결과는 첫 번째 문서에 기록했으며, 실기 완료로 간주하지 않는다.

## 친구 브랜치에서 기록한 로컬 검증 결과

combat_evolution_deadline_regression 8개(재생 분기 24조합 포함), combat_intro_presentation_regression 5개, combat_outcome_presentation_regression 11개, combat_death_presentation_regression 5개, boss_skill_expansion_regression 11개: 합계 40개 통과. 기존 종료/사망 테스트가 새 ReleasePassiveEffects 메서드를 로드하지 않아 발생한 테스트 환경 오류도 실제 메서드를 로드하도록 보완했다. Maker 빌드·실제 화면 검증은 미실행이다.

## 현재 브랜치 병합 검증 (2026-09-29)

친구 커밋 `76d5b695`의 CURRENT_REPLAY 진단과 테스트를 현재 sessionKey/설치형 화면 컨텍스트에 맞춰 통합했다. 자동 병합에 남은 폐기된 `facadeView` 참조는 `ctx.GetCombatPresentationKind()`로 수정했다. 기존 v11·v12 cue 재생 정책과 옛 몬스터 스킬 75종의 현행 교체 정책을 유지했다. Archive로 이동된 옛 기획문서 두 개는 Docs/plan에 중복 복원하지 않았다.

회귀는 진화 일정 8개·인트로 7개·결산 12개·사망 5개, 합계 32개를 통과했다(재생 버전 24조합 포함). 분리된 `PlacementCombatEffectsPresenterLogic`과 실제 `BuildPresenterContext`를 테스트에 연결했고, 결산 문구는 실제 KO 카탈로그를 사용했다. Maker 빌드 오류 0·경고 48, 시작 데이터 검증 성공을 확인했다. 합성 v12 replay를 `Navigate("START_MANUAL_REPLAY", ...)`로 전달하여 `BASE/NODE` 전환 완료·`CURRENT_REPLAY`·인트로·공격·tick 80 종료·결산·`RESUME_MANUAL` 전환 완료를 확인했으며 실행 오류와 LEGACY_RESULT_ONLY 로그는 없었다. 실제 계정의 보상 지급·모든 보스·배속/스킵/패배 시나리오를 전부 검증한 결과는 아니다.
