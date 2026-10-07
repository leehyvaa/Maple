# 전체 호스트 회귀 재검증 — 2026-09-18

## 요청과 기준

이전 전술행동·변이 던전 검토의 중간 결과 `65/80`이 현재도 유지되는지 확인하고, 현재 등록된 전체 호스트 회귀를 모두 통과하도록 보완한다. 시작 HEAD는 `d9a26eb63f7a630a2eeff9912c876cd410d002ea`, 브랜치는 `feature/ui4`다. 시작 시 존재한 미커밋 파일 69개는 별도 백업했다. 커밋·스테이징·리셋·스태시는 하지 않는다.

이전 보고 후 테스트가 추가되어 현재 실행 대상은 **호스트 90개 스위트와 별도 Maker 스니펫 5개**다. 호스트 전체 명령은 다음과 같다.

```text
node tools/msw/tests/run_architecture_review.cjs --suite all
```

## 수정 전 전체 실행

현재 트리를 변경하기 전에 실행한 결과는 **88/90**, 실패 2개다. 과거 `65/80`을 현재 결과로 재사용하지 않았다.

| 기능 그룹 | 수정 전 |
|---|---:|
| storage | 8/8 |
| economy | 14/14 |
| lifecycle | 18/18 |
| league | 5/5 |
| exploration | 28/29 |
| ui | 8/9 |
| tooling | 7/7 |
| 합계 | 88/90 |

실패한 파일은 `tools/msw/tests/exploration/cargo_plunder_parity_regression.py`와 `tools/msw/ui_review_regression.py`다. [수정 전 전체 실행 요약](../../../../../Docs/Operations/ReviewEvidence/2026-09-18/host_suite_completion_before.json)과 [원문 로그](../../../../../Docs/Operations/ReviewEvidence/2026-09-18/host_suite_completion_before.log)를 보존했다.

## 확정 원인과 수정

### 1. 약탈 복구 테스트의 불완전한 저장 세션

테스트의 `test_legacy_recovery_preserves_receipted_loss_and_rejects_missing_evidence`는 저장 시 `{schemaVersion, jobId, run}`만 직접 구성했다. 실제 `AutoExplorationSimulationLogic.CreateFrozenSession`은 `summary`를 생성하고, `LiveAutoExplorationApplicationLogic.Initialize`는 `steps`와 `acknowledgedBattles`를 초기화한다. 현재 `LoadSession`은 이 실행 필수 필드를 검증하므로, 정상 복구를 검사하려던 축약 입력이 `CHECKPOINT_INVALID`로 거절된 것이다.

이전 검토 기준 커밋 `654b4e0e`의 두 생성 메서드도 읽기 전용 `git show`로 대조했다. 당시부터 같은 집계·진행·ACK 필드를 생성하고 있었다. 이 회귀에서 말하는 legacy는 화물 완료 표식의 구버전이며, 세션 집계까지 없는 저장 형식을 정상으로 인정해야 한다는 계약이 아니다.

공통 live 체크포인트 fixture가 제공하는 완전한 세션을 복사하고, 해당 테스트의 job ID와 복구한 run만 교체하도록 보완했다. 게임의 세션 검증을 완화하거나 누락 값을 서버에서 임의 보충하지 않았다. 기존 전체 run·가방·약탈 영수증 비교와 재추첨 금지 검사를 유지하고, 재로드 후 집계·진행·ACK 카운터 보존 및 입력과의 참조 분리도 검사한다.

변경 파일: `tools/msw/tests/exploration/cargo_plunder_parity_regression.py`.

### 2. UI fixture에 실제 화면 메서드 연결 누락

실제 `ExpeditionDispatchLifecycleSupportLogic.ApplyDispatchRequestResult`는 서버 설정을 반영할 때 화면의 `ApplyMutationConfigs`를 호출한다. 이 메서드는 실제 `ExpeditionDispatchUILogic`에 있지만, 기존 UI 회귀의 축약 view에는 없어서 `attempt to call a nil value (method 'ApplyMutationConfigs')`로 실패했다.

실제 authored `ApplyMutationConfigs`를 로드해 fixture에 연결했다. `NormalizeConfigMap`도 실제 정책을 실행하며, 화면 렌더링만 명시적인 포트로 둔다. 기존 요청 소유권·응답 범위·UoW 검사는 유지했다. 오래된 응답 및 잘못된 범위의 응답이 설정을 바꾸지 않는지, 정상 응답이 설정 전체를 교체하는지, 원본과 참조를 공유하지 않는지, 빈 권위 설정이 이전 테마를 지우는지 검사를 추가했다.

변경 파일: `tools/msw/ui_review_regression.py`, `tools/msw/ui_review_cases.lua`. `ui_improvement_cases.lua`의 거래·일괄 수령·UoW 검사는 수정 없이 실행한다.

## 개별 재검증

| 검사 | 결과 |
|---|---:|
| cargo_plunder_parity_regression.py | 9/9 |
| live_auto_session_validation_regression.py | 4/4 |
| live_auto_bag_rewards_regression.py | 10/10 |
| ui_review_regression.py | 78개 검사 통과 |
| mutation_difficulty_editor_regression.py | 6/6 |
| ui_request_ownership_regression.py | 7/7 |
| git diff --check | 통과 |

이전에 보완되어 있던 스킬 교환·시설·승급·은퇴·전투 fixture 10개도 읽기 전용으로 대조했다. 실제 진화 스킬 카탈로그 및 전투 로직, `SkillPowerScoreData.csv` 기반의 최대 고유 스킬 단계 조회 연결이 필요해진 변경을 반영한 것이었다. 이 10개는 별도 실행에서 59/59 통과했다. 외형 변경의 성격 비교는 JSON 키 순서만 정규화하고 필드·값·타입 비교를 유지하며, 저장 실패 복원은 여전히 원본 payload 바이트 일치를 검사한다. 이 보완들은 이번 작업 시작 전에 존재한 변경이며 이번 수정으로 중복 집계하지 않는다.

## 최종 전체 재실행

**90/90 스위트 통과, 실패 0, 종료 코드 0.** 2026-09-18 09:12:04~09:25:16 KST에 원래 실행기 한 번으로 전체를 실행한 결과이며, 개별 실행 결과의 합산이 아니다.

| 기능 그룹 | 수정 전 | 최종 전체 실행 |
|---|---:|---:|
| storage | 8/8 | 8/8 |
| economy | 14/14 | 14/14 |
| lifecycle | 18/18 | 18/18 |
| league | 5/5 | 5/5 |
| exploration | 28/29 | 29/29 |
| ui | 8/9 | 9/9 |
| tooling | 7/7 | 7/7 |
| 합계 | 88/90 | 90/90 |

[최종 전체 실행 요약](../../../../../Docs/Operations/ReviewEvidence/2026-09-18/host_suite_completion_after.json), [원문 로그](../../../../../Docs/Operations/ReviewEvidence/2026-09-18/host_suite_completion_after.log), [실행 전후 무결성 기록](../../../../../Docs/Operations/ReviewEvidence/2026-09-18/host_suite_completion_integrity.json), [입력 파일 해시](../../../../../Docs/Operations/ReviewEvidence/2026-09-18/host_suite_completion_input_hashes.json)를 함께 보존했다.

동일한 실행기와 90개 등록 목록을 사용했다. 소스·테스트·데이터·구조화 에셋 1,868개 파일의 실행 전후 SHA-256 비교에서 변경 0개였고 HEAD·인덱스도 동일했다. 테스트 삭제·우선순위 변경·제외·시간 제한 완화는 하지 않았다. 호스트 결과에 양수인 skipped/todo 집계는 없다. Maker 전용 5개는 원래 실행기의 별도 미실행 목록으로 유지한다.

[작업 보존 기록](../../../../../Docs/Operations/ReviewEvidence/2026-09-18/host_suite_completion_preservation.json)에서 시작 시 미커밋 파일 69개 모두 원본 SHA-256 유지, 테스트 등록 목록 동일, staged diff 없음도 확인했다. 이번 추가 수정은 위 테스트 파일 3개와 이 보고서·증거·색인에 한정한다. 커밋은 하지 않았다.

## 범위

이번 수정은 회귀 fixture와 그 검증 항목에 한정한다. 실제 게임의 `.mlua`, `.codeblock`, `.ui`와 서버 스키마 검증은 변경하지 않는다. Lua 5.4 호스트에서 실제 authored 메서드를 실행하되, 테스트별 native 저장·Entity·화면 렌더링 등의 포트는 실제 Maker 검증과 구분한다.

Maker 스니펫 5개, 실제 엔진 빌드·Play·재접속 및 실서비스 DataStorage는 이 전체 호스트 실행에 포함되지 않는다. 별도의 `audit_release.cjs` 릴리스 감사 통과를 주장하는 결과도 아니다.
