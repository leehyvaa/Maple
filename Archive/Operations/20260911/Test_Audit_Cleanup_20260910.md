> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Architecture_Guide.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 테스트 감사 정리 — 2026-09-10

## 대상과 적용

- 수정 기준: `feature/ui`의 `f1ffe4a7` 이후 미커밋 변경.
- Maker 검증: `C:/DungeonExplorers`의 `feature/dungeon-theme-affinity` (`a9e378c1`)와 기존 UI 수정이 있는 작업 트리에 이번 변경 패치만 추가했다. UI 작업 폴더는 `.builder-work/ui-review-commit`이다.
- 게임 규칙 변경 없이 테스트 실행 비용·구현과 어긋난 판정·미실행의 통과 집계를 수정했다.

## 변경

1. 성격 선택의 200,001회 JS 자기 비교 제거. 실제 Lua 선택기의 가중치 경계·결정성·방어적 복사 검사로 대체.
2. 별도 JS 경로 알고리즘 비교는 기본 감사에서 제외하고 `--algorithm-experiment`로 보존. 실제 게임 Dijkstra fixture 유지.
3. 자체 계산 fixture 두 개와 등록 제거(94→92행). 실제 수동 명령 실패 처리와 `ClaimAuto`의 미완료 정산 거절·완료 중복 응답을 호스트 Lua로 검사.
4. 전투의 JS 재구현 제거. 실제 HP 분배·이관·회복 상한·감쇠, 부상 저항·기존 부상 퇴각·중복 처리, 약탈 용량·반올림·원본 보존을 검사.
5. LiveOps 알림·재확인 타이머, outbox의 일일 로그인, CSV의 RPC 소유자, 현재 보상 ledger·추적 응답·세션 초기화 위임을 기준으로 정적 검사 갱신. 고정 전투 규칙 행수와 fallback 인자 수 대신 현재 데이터 및 필수 인자 계약 검사.
6. 전체 감사의 UI·번역 중복 실행 제거. 단독 Priority 감사는 기존 통합 검사를 유지.
7. 전투 pin의 모든 CSV 포함을 실제 전이적 코드의 명시적 카탈로그 참조로 축소. 언어 설정 제외. 기존 SourcePin 및 런타임 로그는 갱신하지 않았다.
8. 공용 mLua 로더 분리. UI 명령은 UI 검사만 실행하고, 보안 스크립트 import는 시나리오를 실행하지 않는다.
9. 보고서 정규화 실행 불가 시 `cases=0, skipped=1, status=NOT_RUN`. 상위 기능·suite 판정에도 반영.

리뷰에 인용된 `tools/msw/dungeon_theme_encounter_checks.lua`는 현재 두 작업 폴더에 없으므로 `count == 100` 수정은 적용하지 않았다. 존재하지 않는 파일을 만들어 이전 테스트를 복원하지 않았다.

## 검증

- UI 작업 폴더: `python -B tools/msw/optimization_regression.py` 26개 통과, `ui_review_regression.py` 72개 통과, `security_hardening_regression.py` 172개 시나리오·372개 RPC 경계 통과. Lua 서비스 대역을 사용하며 Maker 통합 시험과 구분한다.
- 공용 로더는 실행별 Lua 상태를 생성한다. 두 테스트 모듈의 import 출력이 없고, 같은 프로세스의 UI→보안→UI 실행도 각각 통과함을 확인했다. 구조 계약 검사도 532개 스크립트에서 통과했다.
- Maker 작업 폴더: Priority1/2 `--skip-integration`, 성격 카탈로그, 몬스터 편성, 전투 패배 정적 검사 통과.
- 메모리에서 파일 읽기 결과만 바꾼 pin 검사: LanguageOptionData 변경에는 동일, CombatFormulaData/CombatFormulaLogic 변경에는 달라짐.
- Maker refresh 후 빌드 오류 0, 경고 15. Play에서 `PROJECT_READY`, `MANUAL_REPORT_NORMALIZATION_OK cases=1`, `CLEANUP_REPORT cases=1 failed=0 skipped=0`, `CLEANUP_FIXTURE_ROWS count=92` 확인. 검증 후 Stop.
- `audit_release.cjs` 전체는 실패. 구조 예산, UI·번역, master/CSV 일치, 튜닝 수치, 전투 검증 기록의 최신성 등 별도 실패를 유지했다. 첫 실행에서 추가로 드러난 Priority2의 옛 보상·응답·초기화 위치 검사는 현재 위임 경로로 수정한 뒤 단독 검사 통과를 확인했다.
- 최종 전체 감사에서도 Priority1/2 실패는 사라졌다. 공유 Maker 작업 트리에서는 canonical dungeon content·UI motion/input 감사 실패도 남았다. 전체 결과는 `.builder-work/test-cleanup-release-final.log`에 보관했다. 공유 작업 트리 결과를 UI 커밋 단독의 결과로 해석하지 않는다.

전체 감사 통과나 최신 전투 결정성 런타임 증거 확보를 의미하지 않는다. 실제 실패를 제거할 목적으로 기준값·fingerprint·로그를 덮어쓰지 않았다.
