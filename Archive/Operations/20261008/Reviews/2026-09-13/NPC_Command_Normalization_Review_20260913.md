# NPC 명령 정규화 검토 완료

- 식별자: **`NPC-CMD-NORMALIZATION-20260913`**
- 판정: **DONE — 수정, 회귀 검증, Maker 서버 검증, 문서 최신화 완료**
- 일시: 2026-09-13 KST. Maker 최종 NPC 검사 완료 로그 02:30:14.
- 기준: `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`의 미커밋 작업 트리. 시작 전에 있던 tracked 23개·untracked 10개의 변경을 보존했다. commit/amend/push/staging/branch 전환/되돌리기를 하지 않았다.
- 다음 루프: 새 회귀 실패나 관련 계약 변경이 없으면 이 항목을 건너뛴다. [제어 기록](../../Continuous_Review_Control.md)의 재검토 조건을 따른다.

## 결함과 수정

실제 `TickStrategyPlan`과 레거시 `ChooseNextNode`가 반환하는 비이동 명령을 `SupportNormalizeNpcStrategyDecision`이 이동 목표처럼 처리했다. 현재 노드나 빈 목표는 `WAIT`가 됐다. 탈출이 실행되지 않았고, 조우 선택은 `ENCOUNTER_CHOICE_REQUIRED`로 거절됐으며 경계 휴식도 대기로 바뀌었다.

`ManualExplorationSimulationDomainLogic.SupportNormalizeNpcStrategyDecision`의 명령 보존 분기만 보강했다.

| 명령 | 수정 후 계약 |
|---|---|
| `USE_CENTRAL_GATE`, `OPEN_REST_PORTS`, `EMERGENCY_ESCAPE`, `ROUT` | 선택한 명령을 그대로 실행부에 전달, 불필요한 인자는 비움 |
| `WATCH_REST` | 대기로 바꾸지 않고 경계 휴식 효과 적용 |
| `ENCOUNTER_CHOICE` | 명령과 `RETREAT`·`COOPERATE`·`ATTACK` 선택 인자를 함께 보존 |
| 위 비이동 명령에 남은 `nodeId`·`targetNodeId` | 이동 명령으로 해석하지 않음, 이전 이동 목표 해제 |
| 이동·기존 별칭 | 인접 첫걸음 변환, legacy node/target fallback, `REST → USE_NODE`, WAIT·보스 틱 동작 유지 |

명령 실행부의 검증·copy/commit·trace 및 NPC 종료를 플레이어 종료와 구분하는 기존 계약은 유지했다. AI 점수·밸런스·기획·데이터·저장 스키마는 변경하지 않았다.

## 검증 결과

| 검사 | 결과 |
|---|---|
| 새 NPC 로컬 회귀 수정 전 | 5개 테스트 메서드 실행, 예상 assertion 실패 13건, exit 1. 이동/기존 별칭 대조는 통과. |
| 동일 회귀 수정 후 | **5/5 통과**, 9.934초, exit 0. baseline 이후 테스트를 바꾸지 않고 production 분기만 수정. |
| 기존 판단 캐시 회귀 | **4/4 통과**, 8.919초, exit 0. |
| 로그인 훅 실패 회귀 | **11/11 통과**, exit 0. |
| bootstrap 재시도 회귀 | **6/6 통과**, exit 0. |
| 아키텍처 계약 | 통과. scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70. |
| Maker 빌드 | Refresh 반영 후 최종 **Error 0**, 기존 Warning 15, 총 713개 로그. |
| Maker NPC 서버 검사 | **13/13 통과**. `DE-NPC-NORM SUITE_PASS count=13`. 최종 normal 로그에 Error 0 / Warning 0. |
| Maker 로그인 훅 fixture | `ok=true callbacks=6 restored=true storageCalls=0`. |

로컬 회귀는 authored 전략 판단·정규화·NPC step·명령 gate/copy/commit/trace를 실행한다. catalog/native JSON, gauge admission, 환경·HP/schema, encounter resolver 및 rest 효과에는 명시적 대역이 있다. 대역 범위는 [테스트 파일](../../../../../tools/msw/tests/exploration/npc_command_normalization_regression.py) 머리말에 기록했다.

Maker는 `map01`, CoreVersion `26.7.0.0`, `server_main`에서 실제 로드된 Logic과 native 서비스를 사용했다. 격리된 합성 탐험 DTO를 사용하며 계정 Component 수정·저장 API 호출을 fixture에 넣지 않았다. 통상적인 Play 시작 시 로그인/자동 저장 동작과는 별개다. 실행 뒤 `maker_logs(kind="normal")`로 완료·assertion·오류를 확인했고 끝나면 `maker_stop`으로 종료했다.

Maker 13개 사례의 범위:

- 중앙 관문·열린 포트·사용한 포트의 비상 탈출·패주: **4종 × 신형/레거시 전략 = 8사례**. 선택 명령과 실제 trace가 일치하고, NPC 종료 뒤 플레이어/탐험은 ACTIVE, stop은 NONE이었다.
- 경계 휴식: 실제 `BtHideAndReapproach → 정규화 → ApplyCommand`, 1턴 소비와 숲 경계 휴식 `ambushBonusBp=1000`을 확인했다.
- 조우 3선택: 각 선택 인자 보존과 실제 shared precondition gate 통과를 확인했다. ATTACK의 전투 종료나 COOPERATE의 동맹 완료를 검증했다고 확대하지 않는다.
- 실제 후퇴: `TickStrategyPlan → SupportAdvanceNpcPartyStep → ApplyCommand → ResolveEncounterChoice`를 통해 F04→F02 이동, pending NONE, 새 턴 소비 없음까지 확인했다.

최초 Maker fixture의 ROUT 기대값은 `ROUTED`였으나 실제 후속 소진 규칙이 보급 0·소진 3 입력을 `FORCED_ROUTED`로 확정했다. 기존 `ApplyExhaustionIfNeeded`와 로그로 확인하고 **fixture 기대값만** 고쳤다. 최종 13개 전체를 다시 실행해 통과했다. 로컬 회귀의 `ROUTED`는 소진 후처리를 대역 처리한 명령 분기 결과이며, native 최종 상태와 혼동하지 않는다.

## Maker 검증을 막던 기존 빌드 오류

이전 루프의 로그인 훅 변경이 남은 작업 트리를 Refresh하자 `RunLogin(owner, function() ... end)` 호출 두 곳에서 LEA-1102가 발생했다. `ArchitectureContractFixtureLogic.VerifyLoginHooks`와 `PlayerDBManagerComponent.SupportFinalizeBootstrapSuccess`에서 같은 closure를 로컬 `canContinue`에 담아 전달하도록 수정했다. 한 곳씩 반영하며 Error 수가 2→1→0으로 줄어드는 것을 확인했다.

Registry의 계속 실행 조건·저장 실패 차단 정책·메서드 시그니처는 유지했다. 로그인 관련 회귀 17개와 Maker 실제 로그인 완료 로그, registry 복원 fixture를 확인했다. 이 수정은 NPC 명령과 별개인 검증 차단 해소이며 로그인 시스템 전체의 새 검토 완료를 뜻하지 않는다.

## 문서 반영 및 별도 보류 사항

- 부록06과 부록18에 비이동 명령/조우 인자 보존과 현재 NPC 목표 캐시의 pending 차단을 반영했다.
- `SupportTryReuseNpcStrategyObjective`는 정상 초기화의 `{kind="NONE"}`도 차단한다. 과거 문서의 “정상적으로 목표를 재사용한다”는 설명은 현재 구현과 달라 고쳤다. 이 조건만 풀면 미발견 경로와 강제 생존 판단을 건너뛰는 잠재 문제가 있다는 이전 근거를 보존한다. **이번 작업에서 캐시를 활성화하지 않았고, 이것은 명령 정규화 미완료가 아니다.** 추가 활성화는 안전성·효과 근거를 갖춘 별도 최적화로 보류하며 다음 필수 작업으로 자동 이월하지 않는다.
- GDD 본문, Architecture_Guide, StateMachine_Matrix, 관련 appendices 및 데이터 편집 문서의 식별자·계약 대조 결과 위 두 문서 외 추가 기획 문서 영향 없음. 로그인 계약 설명도 그대로 맞는다. Archive/.ai-bridge는 수정하지 않았다.
- `Continuous_Review_Status.md` 첫머리에 현재 DONE 판정을 넣었다. 과거 환경 차단과 “미확정” 이력은 삭제하지 않고 당시 기록으로 구분했다.

## 재현 자산

- 로컬: `python -B tools/msw/tests/exploration/npc_command_normalization_regression.py`
- Maker: [서버 검사 Lua](../../../../../tools/msw/tests/maker/npc_command_normalization_runtime.lua)를 빌드 오류 없는 Play의 `server_main`에서 `maker_execute_script`로 실행하고, normal 로그의 `SUITE_PASS count=13`과 오류 유무를 확인한다. dispatch ok만으로 통과 판정하지 않는다.
- [실제 도구 결과·로그·원문 SHA-256](../../../../../Docs/Operations/ReviewEvidence/2026-09-13/npc_command_normalization_maker_review_20260913.json)

UI 입력·실제 계정 보상 지급·저장 장애·재접속까지의 종단 검증 및 프로젝트 전체 검토 완료를 주장하지 않는다. 이 검토의 종결 범위는 NPC 전략 명령이 정규화에서 유실되는 결함과 그 회귀 방지다.
