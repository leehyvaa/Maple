# 최근 1주 코드 리뷰 — 2026-09-22 12:21 시작

## 범위와 결과

- Git 범위: 2026-09-15 00:00 KST부터 검토 시작까지의 132개 커밋.
- 시작 HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`, 브랜치 `feature/post-ui4-followup`.
- 주간 이력으로 범위를 정하고 성장·은퇴·고유 스킬, 탐험·전투, 운영 작업의 실제 호출·저장·복구 경계를 선별 검토했다. 전체 변경의 모든 실행 경로를 전수 검증했다는 뜻은 아니다.
- 확정 결함 3건을 수정했다. 제품 수정은 아래 두 파일로 한정했다. 스타일 정리나 추정만으로 한 개선은 포함하지 않는다.
- Git 커밋·스테이징·리셋·체크아웃을 하지 않았다. 실제 계정 저장소나 외부 서비스에 연결하지 않았다.

## 1. 몬스터 스킬의 초→전투 틱 단위 불일치

제품: `RootDesk/MyDesk/Combat/Domain/MonsterSkillCombatLogic.mlua`, `Ticks`.

주간 도입은 `e175dfa0`의 몬스터 스킬 구현이다. 기존 계산은 스킬 투영용 `DEFAULT_HEADLESS_TICK_MS=100`을 사용했지만 실제 전투는 `HeadlessCombatLogic`의 `StepMs=STEP_MS`, 현재 CSV의 50ms로 진행한다. 1초를 10틱으로 만들어 실제 전투에서는 0.5초가 되는 오류이며, 상태 지속·DoT 간격·회복 억제 등 공통 환산 사용부에 영향을 준다.

분모를 `STEP_MS`로 바꾸는 제품 한 줄만 수정했다. 게임 CSV와 스킬 수치는 바꾸지 않았다.

신규 테스트는 실제 `CombatRuntimeCatalogLogic.EnsureLoaded`와 `CombatDefinitionRepositoryLogic` 및 실제 7개 CSV를 사용한다. 테스트가 `IsReady=true`를 직접 주입하지 않는다. 1초=20틱, 상태 0.6초=12틱, 제어 재적용 제한 3.6초=72틱을 독립적으로 확인한다.

최종 fixture에서 HEAD의 이전 `Ticks` 메서드만 Lua 메모리에 바꿔 넣으면 2개 모두 실패한다(`10 != 20`, `6 != 12`). 현재 코드는 2개 모두 통과한다. 비교 도중 제품 파일을 원복하거나 수정하지 않았다.

기존 스케줄러 회귀 9개 중 2개는 1초=10틱에 해당하는 `[11,21,31]`, `15`를 기대하고 있어 제품 수정 뒤 실패했다. 그 두 검사만 원본 런타임 CSV의 밀리초/STEP_MS에서 기대 시각을 독립 계산하도록 수정하고, 세 번째 DoT까지 관찰하도록 창을 늘렸다. 3회 피해, 마지막 펄스와 제거, 정수 틱 기준과의 동일성, 정확한 건너뛴 방문 시각과 방문 수 상한은 유지했다. 수정한 두 검사도 이전 `Ticks`에는 실패하고 현재 코드에는 통과한다. 최종 전체 9개가 통과했다.

근거: `duration_comparison.json`, `scheduler_timing_comparison.json`. 재현 명령은 각 파일의 `command`에 기록했다.

## 2. 회수 복구가 실제 영수증 대신 미리보기 값을 감사에 기록

제품: `RootDesk/MyDesk/Operator/Application/OperatorOperationLogic.mlua`, `CopyResult`.

주간 도입은 `e7ede5f4`의 운영자 회수·감사 구현이다. 대상 자산과 RECLAIM 영수증 저장 직후 중단되면 공유 작업에는 `EXECUTION_RESERVED`와 옛 미리보기 값이 남는다. 로그인 복구는 그 작업과 실제 영수증을 함께 읽지만 기존 `CopyResult`는 영수증 본문을 사용하지 않고 `job.plan.changes`를 RESULT에 기록했다.

실제 소스 재현에서 미리보기 100→90, 실제 회수 150→140인 경우 감사가 100→90으로 기록됐다. 같은 경계에서 장비의 실제 강화 스냅샷 5가 이전 미리보기 1로 기록되는 것도 확인했다. 재현은 메모리 포트이며 실계정 수치가 아니다.

`CopyResult`가 영수증의 kind/schema/operation/effect/owner/actor/changes를 검증한 뒤 실제 변경 내역을 작업과 RESULT에 사용하도록 수정했다. 잘못되거나 다른 작업에 속한 영수증은 완료 처리나 감사 기록 전에 거절한다. 영수증이 이미 존재하는 복구에서는 자산을 다시 차감하지 않는다.

## 3. 이미 저장된 감사의 시각 차이로 회수 작업이 계속 대기

제품: 같은 파일의 `CopyResult`, `OnUpdate`, 신규 `EnsureReclaimAudit`.

감사가 저장된 뒤 공유 작업의 완료 상태 저장만 실패하면 다음 복구에서 새 `atUtcMs`로 같은 RESULT 키를 다시 쓰려 했다. 실제 append-only 감사 저장은 다른 바이트를 `PREVIEW_STALE`로 거절하므로 작업은 `EFFECT_COMMITTED_AUDIT_PENDING`에 남았다. 주기적 감사 작성이 먼저 성공한 뒤 로그인 복구가 뒤따르는 경우에도 재현됐다.

정상 최초 작성은 기존 Append 경로를 유지한다. 충돌일 때만 기존 원장을 읽고 kind/schema/profile/operation/phase/action/effect/receipt key와 실제 changes가 같은지 대조한다. 동일 결과의 기록 시각·JSON 키 순서 차이만 허용해 원본을 다시 쓰지 않고 완료를 진행한다. 서로 다른 내역이나 조회 실패는 성공으로 인정하지 않는다. 주기적 감사 재시도도 같은 helper를 사용한다. 기존 원장은 덮어쓰지 않는다.

신규 회수 회귀는 실제 ApplyReserved/Receipt/Audit/UoW/LoginRecovery를 실행한다. 제품 수정 전 10개 중 7개 검사에서 실패했다(영수증 8종 세부 검사 포함 Lua assertion 오류 14개). 정상·감사 실패 뒤 재시도·서로 다른 감사 보존의 3개 검사는 원래도 통과했다. 수정 후 10개 모두 통과했다. 수정 전 전체 출력은 `reclaim-before-final.json`에 보관했다.

## 최종 검증

아래 단위 테스트 수는 같은 명령의 재실행과 참조 코드의 의도된 실패를 중복 합산하지 않았다. 총 **114개 unittest + 별도 inbox 실행 파일 1개**가 통과했다.

| 명령 | 결과 | 실행 세션 |
|---|---:|---:|
| `python -B tools/msw/tests/storage/operator_reclaim_recovery_regression.py -v` | 10 PASS / exit 0 | 98840 |
| `python -B tools/msw/tests/storage/operator_operation_inbox_regression.py` | 단독 실행 PASS / exit 0 | 98840 |
| `python -B tools/msw/tests/storage/operator_player_management_regression.py` | 18 PASS / exit 0 | 33361 |
| `python -B tools/msw/tests/storage/operator_compensation_contract_regression.py` | 9 PASS / exit 0 | 33361 |
| `python -B tools/msw/tests/storage/liveops_expansion_regression.py` | 20 PASS / exit 0 | 13052 |
| `python -B tools/msw/tests/storage/liveops_durable_regression.py` | 10 PASS / exit 0 | 13052 |
| `python -B tools/msw/tests/lifecycle/unique_selection_inheritance_regression.py` | 8 PASS / exit 0 | worker-1 / 62459 |
| `python -B tools/msw/tests/lifecycle/retirement_claim_retry_regression.py` | 8 PASS / exit 0 | worker-1 / 62459 |
| `python -B tools/msw/tests/exploration/monster_skill_duration_regression.py` | 2 PASS / exit 0 | 14308 |
| `python -B tools/msw/tests/exploration/monster_skill_regression.py` | 20 PASS / exit 0 | 14308 |
| `python -B tools/msw/tests/exploration/monster_skill_scheduler_regression.py` | 9 PASS / exit 0 | 95585 |
| `node tools/msw/architecture_contract_regression.cjs` | 615 scripts / 0 failures / exit 0 | 95585 |
| `git diff --check` | exit 0 | 95585 |

`diff --check`에는 기존 작업 폴더의 줄바꿈 변환 안내가 있었지만 공백 오류는 없었다. 줄바꿈만을 위한 별도 수정은 하지 않았다.

회수 수정과 전투 수정·검사 변경은 각각 한정 READ ONLY 독립 검토를 받았으며 추가 확정 결함 및 검사 완화 지적은 없었다.

## 기존 작업 보존과 변경 경계

시작 시 존재하던 변경·미추적 경로 139개의 상태와 해시를 `baseline.json`에 기록했다. 그중 134개는 바이트 단위로 그대로다. 기존 변경이 있던 운영 로직·두 문서·테스트 README·카탈로그 5개에는 이번 변경만 덧붙였다. 기존 운영 로직의 다른 메서드, 이전 테스트 카탈로그 항목 및 inbox의 기존 assertion은 보존 검사를 통과했다. `preservation.json`을 참조한다.

이번 제품 변경은 두 파일이다. 기존 inbox fixture에는 문자열 `receipt` 대신 생산자 형식의 영수증 envelope를 제공하도록 준비부를 보완했다. 기존 scheduler는 위 두 시간 검사만 보완했다. 신규 회귀 두 파일을 카탈로그와 README에 등록하고 Architecture Guide와 몬스터 스킬 구현 문서에 해당 계약만 반영했다.

## 검증 범위의 한계

- 실제 mLua 소스를 Lua 5.4/Lupa 호스트에서 실행한 검증이다. native 저장·시계·엔티티·최종 저장 트랜잭션 등은 명시된 테스트 포트다. MSW Maker Refresh/Build/Play나 실계정 검증으로 주장하지 않는다.
- 전체 통합 회귀 및 장기 밸런스 시뮬레이션은 실행하지 않았다. 통합 runner의 `--list` 호출은 도구의 보안 상태 판정 오류로 실행되지 않았으며, 대신 카탈로그 JSON의 신규 등록·파일 존재·기존 항목 보존을 검사했다.
- 이미 서로 다른 내용으로 기록된 과거 불변 감사는 자동으로 덮어쓰지 않는다. 이번 수정은 동일 결과의 안전한 재시도와 새 복구 기록의 실제 영수증 사용을 보장하는 범위다.
