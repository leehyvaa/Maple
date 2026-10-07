# 의미 있는 결함 검토 후속 — 2026-09-11

## 출발점과 범위

작업 브랜치는 `feature/ui2`, 시작 HEAD는 `0817cb54c7f1036d8a9c494d42e9e1f0ebfb8af6`이다. 직전 검토의 커밋되지 않은 18개 파일을 `.builder-work/review2-baseline-20260911.json`에 원문과 해시로 기록하고 보존했다. 이전 결과는 `Meaningful_Code_Review_20260911.md`에 있으며, 이번 결과와 혼합해 과거 검증 수치를 바꾸지 않는다.

이번에는 기존 전역 검사 기반 위에서 서버 요청의 종료 수명, 붕괴 강제 이동 제외 상태, 리그 경기 정산/재시도/저장 경계를 유한한 범위로 확인했다. UI 최적화, 외형 수정, 클래스 길이만을 위한 분할, 밸런스/난수 알고리즘 변경, `.codeblock`·구조화 에셋 편집은 하지 않았다.

## 확정하여 수정한 경로

### 1. 종료된 서버 Bridge가 요청 대기열 정리를 중단시키는 문제

`RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSupportLogic.mlua:RunRequest`는 요청 시작과 끝에 검증 없이 `work.bridge._T`를 접근했다. 저장 대기 뒤 Bridge가 제거되면 예외가 보호 구간 밖에서 발생하여 해당 계정의 대기열 정리가 완료되지 않았다.

요청 시작의 ID 초기화는 기존 `IsCallerBridge` 검증 안으로 이동했다. 실행 후 초기화는 `isvalid`일 때만 수행한다. 저장 차단·입력 제한·살아 있는 요청의 FIFO 계약은 바꾸지 않았다. 로컬 공식 미러 `Docs/ApiReference/api/events/p428--userleaveevent.md`의 UserLeaveEvent 설명은 긴 종료 처리 도중 엔티티가 먼저 제거될 수 있음을 명시한다.

`review2_request_lifecycle_regression.py`는 제거 후 속성 접근을 거부하는 엔진 핸들 대역과 실제 mLua `RunRequest`/`RunAccountOperation` 본문, coroutine을 사용한다. 수정 전 4개 중 종료 관련 3개가 실패했고 수정 후 4개 모두 통과했다. 실제 네트워크를 끊은 Published 테스트를 수행했다는 뜻은 아니다.

### 2. 활동·소대 조우·전투 중 붕괴 강제 이동

`RootDesk/MyDesk/Exploration/Domain/ManualExplorationEnvironmentDomainLogic.mlua:CheckCollapseIdleForcedRelocation`은 존재하지 않는 `pendingNodeActivity`를 검사했다. 실제 `pendingActivity`, SQUAD 조우 대기, `run.pendingRivalBattle` 참가자가 강제 이동 대상으로 남았다.

실제 활동 kind와 조우/공격·방어 참가자를 확인한다. `pendingActivity=nil` 또는 `kind=NONE`은 정상 대기로 유지하고, 다른 소대의 전투가 무관한 소대까지 막지 않게 했다. 기존 ACTIVE·bossEngaged·pendingNodeBattle 제외와 목적지 해시의 seed/tick/party/node-order 입력은 유지한다.

`review2_relocation_activity_regression.py`에서 수정 전 3개 실패/1개 통과, 수정 후 4개 모두 통과했다. 활동별 FARMING/EVENT/TREASURE_CHEST, SQUAD 조우, 전투 참가자와 무관한 대기 소대, 기존 제외 상태, 결정적 목적지 입력을 검사한다. 아래의 **강제 이동 후 도착 처리 누락 자체를 해결한 것은 아니다.**

### 3. 리그 정산의 대상 일치와 거래 성공 조건

`RootDesk/MyDesk/League/Application/LeagueApplicationLogic.mlua`의 다음 메서드 본문을 변경했다.

| 메서드 | 수정 |
|---|---|
| `SettleMatch` | 서버 CLAIMED run ID·상태·소대·던전·대원 순서·최초 `<entryAction>-run`을 확인한다. 일반 탐험/교체된 run을 열린 리그 경기에 반영하지 않는다. |
| `SettleAutoMatch` | AUTO_EXPLORATION·SETTLEMENT/COMPLETE job과 소대·던전·대원·시작 시각을 확인하고 이전 경기에서 반영한 job ID를 거부한다. |
| `SettleAutoMatch`의 재접속 처리 | 저장 압축 후 projected job의 snapshot에 대원이 없으면 서버 dispatch 아카이브를 읽어 확인한다. 아카이브를 읽지 못하면 현재 대원을 추측하지 않고 거부한다. |
| `ApplyMatchSettlement` | 순위/시즌·진행 중 경기 해제·결산 상태를 League UoW로 저장한 뒤 성공한다. 라운드 또는 승강 판정 실패와 저장 실패는 pending 경기 및 시즌 payload/cache를 복원한다. |
| `AcknowledgeSettlement` | 결산 확인/시즌 이월의 저장 성공 후 ACK 성공을 반환한다. 저장/판정 실패는 복원한다. 기존 정확한 ACK 재요청은 성공으로 유지한다. |

`review2_league_match_integrity.py` 최종 13개가 통과했다. 잘못된 자동/수동 결과, 이전 경기 자동 결과 재사용, 정산/ACK 저장 실패, 원자 저장 후 결과, 라운드/승강 판정 실패 복원, 누락된 아카이브 거부와 정상 재시도를 검사한다. 정상 수동 테스트는 실제 `CommitRunClaim` 결과를 직렬화/재로드해 사용하고, 압축 자동 재시도는 실제 `ProjectAutoJobForClient`를 실행한다. 저장소·게임 규칙 일부는 실패를 주입하는 명시적 대역이며 실제 운영 저장소 통합 시험은 아니다.

### 채택하지 않은 진입 저장 변경

검토 중 시도한 `BeginMatch`/`AbortMatch`의 저장 앞당김은 최종 패치에서 제외했다. MANUAL pendingMatch부터 저장하고 별도 StartRun 전에 중단되면, 엄격한 기존 재개 검사로는 복구되지 않는 영구 반쪽 진입을 새로 만들 수 있었다. 최종 두 메서드는 이번 시작 baseline과 동일하게 보존했다. 채택하지 않은 변경 전용 테스트 두 개도 최종 회귀 묶음에 포함하지 않는다. 기존 테스트를 삭제하거나 실패 기준을 완화한 것이 아니다.

## 구조·유지보수·성능 평가

기존 Bridge/Application/Domain/Policy/Catalog 분리, UoW, 데이터 소유자별 복사/캐시, 결정적 난수는 유용한 기반이다. 이번 문제도 추상화가 없어서라기보다 일부 경로에서 기존 소유권/실패/상태 형식 계약을 적용하지 않은 데서 발생했다. 새 상속 계층이나 비슷한 wrapper를 증설하지 않고 해당 경계에서 기존 수단을 사용했다.

서버 요청 대기열 정리 실패는 메모리/수명 측면에서도 의미가 있지만 처리량 향상 수치를 주장하지 않는다. 리그 정산의 추가 원자 저장은 속도를 위한 패치가 아니라 성공 응답의 내구성과 복원을 위한 비용이다. 자동 job의 아카이브 조회는 압축으로 신원 정보가 빠진 재요청에 한정한다. UI 최적화는 하지 않았다.

## 해결되지 않은 범위

- **붕괴 강제 이동 후 도착 처리:** 실제 본문 실험에서 점유 노드의 조우, 비점유 노드의 기능 수행, tick 결과의 중단 전달 누락을 확인했다. `AdvanceDungeonTick`과 RESOLVE_BOSS_TICK·PrepareActionGauge·수동/자동 actor 선택 호출자들은 현재 timeout 중심 계약이다. 같은 tick에 이동한 여러 소대의 순서를 보존하는 도착 이벤트 처리가 필요하다. 이번 활동 제외 guard 수정만으로 이 통합 결함이 해결됐다고 표시하지 않는다.
- **리그 진입 및 보상-정산 간 장애 복구:** 진입/Run 생성은 2단계이고, 탐험 보상과 League 정산도 별도 트랜잭션이다. 저장 응답 상실·단계 사이 프로세스 종료·이미 CLAIMED인 수동 경기의 UI 재개까지 한 번에 해결했다고 보장하지 않는다. 이번 정산 수정의 메모리 rollback은 원격 저장 취소를 뜻하지 않으며 기존 불확실 저장 격리 정책을 따른다.
- **기존 문서/코드 충돌:** GDD의 전 소대 공용 전투 엔진 서술과 기존 회귀가 고정한 비플레이어 간 NPC_PROXY는 그대로 남아 있다. 규칙을 일방적으로 바꾸지 않았다.
- **기존 전역 부채:** UI 의존성 역참조, 지역화/역할/크기/해시 게이트, 이전 검토의 리소스 등록 문제를 해결했다고 주장하지 않는다. 모든 행·모든 배포 환경을 검증한 것도 아니다.

## 검증 및 증거 위치

추가 회귀는 요청 수명 4 + 강제 이동 제외 4 + 리그 정산 13 = **21개**이며 모두 집계 실행기에 등록했다. 직전 검토의 14개 회귀는 유지했다.

```powershell
python -B tools/msw/tests/storage/review2_request_lifecycle_regression.py
python -B tools/msw/tests/review2_relocation_activity_regression.py
python -B tools/msw/tests/league/review2_league_match_integrity.py
node tools/msw/tests/run_architecture_review.cjs --lua-deps .builder-work/ui-review-deps
node tools/msw/audit_release.cjs
git diff --check
```

로컬 실행 증거는 `.builder-work/review2-host-final.*`, `.builder-work/review2-release-final.*`, `.builder-work/full-review-maker-review2-0911-*.json`으로 보존한다. Maker 실행 요청의 `status=ok`와 실제 완료 로그를 구분한다.

### 최종 결과

| 구분 | 결과 |
|---|---|
| 새 회귀 | 21/21 통과. 직전 검토의 14개도 집계에서 모두 통과. |
| 호스트 집계 | 22개 suite 중 21개 통과, exit 1. 남은 것은 기존 `BOUNDARY_BACK_REFERENCE:ExpeditionMaintenanceGridPresenterLogic->ExpeditionMaintenanceUILogic`. |
| 기존 보안 검사 | 172개 시나리오, RPC 경계 검사 369개 통과. 실제 본문 544개 컴파일. |
| 릴리스 감사 | 578 → 579개 위반, exit 1. 신규 항목은 `CLASS_LINE_BUDGET:LeagueApplicationLogic:role=APPLICATION:actual=755:limit=750` 하나이며 기존 위반은 제거하지 않았다. |
| Maker 빌드 | 오류 0, 경고 15. |
| Maker 정상 시작·기능 진단 | PROJECT_READY 이후 기능 사례 228개, 실패 0. 이번 로그 구간 전체 실행 오류 0. |
| Maker 최종 suite | `status=WARN functional=PASS auto=PASS determinism=PASS champions=PASS autoPerformance=WARN championsPerformance=PASS`. 검토 트리거도 `SUITE_FINISH ok=true status=WARN`으로 완료. |
| 자동 탐험 성능 | Maker 서버 Timer 진입, 합성 표본 12개. worstRunMs=524, worstSeed=2, worstLayoutMs=4, layoutSumMs=40, sumMs=4498, runOk=true, replayMatch=true. 기존 warnThresholdMs=240 초과. |
| Git·최종 실행 상태 | HEAD `0817cb54` 유지, index 비어 있음, `git diff --check` 통과. Maker map01의 edit 상태를 재조회하여 확인. |

리그 클래스 길이 위반은 이번 수정으로 새로 생긴 결과다. 단지 검사를 통과시키려고 허용 기준을 높이거나 빈 줄을 줄이거나 얇은 wrapper를 추가하지 않았다. 이번 변경이 기존 578개 부채를 모두 해결했거나 정적 검사를 전부 통과했다고 표시하지 않는다.

자동 탐험 경고는 직전과 동일 조건의 부하를 통제한 before/after 벤치마크가 아니다. 과거 80ms 기준점 또는 직전 468ms 관측과 단순 비교해 이번 코드의 성능 회귀/개선으로 단정하지 않는다. 원인별 프로파일링과 Published 부하 시험은 하지 않았고, 임계값도 바꾸지 않았다.

`review2-final-integrity.json` 기준으로 기존 18개 파일 중 14개가 byte-identical이고, 나머지는 문서 2개·LeagueApplicationLogic·집계 실행기에 추가 변경이 있다. 기존 리그 `RechargeTicket`뿐 아니라 최종 `BeginMatch`와 `AbortMatch`도 시작 baseline과 동일함을 메서드 단위로 확인했다. 신규 변경은 게임 코드 3개 파일, 회귀 테스트 3개 파일, 집계 등록 및 관련 문서에 한정했다. Git 커밋·스테이징·푸시는 하지 않았다.
