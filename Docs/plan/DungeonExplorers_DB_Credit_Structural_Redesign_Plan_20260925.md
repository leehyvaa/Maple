# DungeonExplorers DB 크레딧 구조 개편 계획서
## 다시 계산할 수 있는 상태는 저장하지 않는다

- 작성일: 2026-09-25 (KST)
- 문서 버전: 1.0
- 대상: `C:\DungeonExplorers`
- 작성 시 HEAD: `63a07fb473e3b0aa2ada357ac7de4144e241d7f2`. 미커밋 J2·M·R 등 작업트리 변경이 포함된 상태에서 읽었다.
- 상태: **연구·계획서.** 이 문서 작성 과정에서 코드·CSV·UI·기존 문서를 바꾸지 않았고, Maker 실행·호스트 비용 재캡처·플랫폼 과금 측정도 하지 않았다.
- 선행 문서: [연구 총정리](../Operations/DB_Optimization_Summary.md), [1차 실험 계획](DungeonExplorers_DB_Set_Optimization_Experiment_Plan_20260925.md), [후속 연구 계획](DungeonExplorers_DB_Set_Optimization_Next_Research_Plan_20260925.md), [3차 계획](DungeonExplorers_DB_Set_Optimization_Stage3_Plan_20260925.md)
- 보조 자료: 사이클 시간별 분당 추정 계산기는 로컬 Cursor canvas `db-credit-structural-research.canvas.tsx`에 있다(저장소 밖, 이 문서의 수치와 같다).

## 0. 결론 요약

선행 연구는 저장 값을 더 작게 만드는 방향으로 사이클당 SET을 1~4씩 줄여 왔다. 이 계획은 방향을 바꾼다. **저장 대상을 '결과 상태'에서 '입력(시드·동결 입력·확정 시점)'으로 옮기고, 입력으로 다시 계산할 수 있는 상태는 저장하지 않는다.**

근거는 세 가지다.

1. live 자동 탐험의 진행은 출발 기준본과 시드로 똑같이 다시 계산되는 결정적 상태다. 진행 중에는 보상이 계정에 들어가지 않는다. 그런데 고정 BOSS 표본에서 사이클 SET의 28%(65 중 18)를 이 상태를 지키는 데 쓴다.
2. 그 18 중 약 12는 탐험 종료 시점 저장이다. 클라이언트는 종료 응답을 받자마자 정산을 요청하고, 정산은 같은 판의 기록을 완료 상세로 다시 쓴다. 따라서 종료 저장이 보호하는 구간은 RPC 한 번뿐이다.
3. 업무 저장은 허용 목록 밖이면 항상 감사 키를 붙여 Transact(2배)로 쓴다. 그래서 잔액 변화가 없는 결과 확인도 4 SET이 든다.

2026-09-25 사용자 결정으로 1~3단계가 적용 범위다. 고정 BOSS 표본 기준 추정 효과는 다음과 같다.

| 시나리오 | SET/사이클 | 감소 | SET/분 (사이클 2.5분 가정) |
|---|---:|---:|---:|
| 현재 | 65 | — | 26.0 |
| 1단계 | 47 | −28% | 18.8 |
| 1~2단계 | 36 | −45% | 14.4 |
| 1~3단계 | 24 | −63% | 9.6 |

GET 쪽에서는 출정마다 라이벌 본문을 최대 60개 읽고 20개만 쓰는 비용이 발견됐다. 이 비용은 단계와 무관하게 줄일 수 있다(§4.4). 분당 수치는 사이클 시간을 가정한 값이다. 실측은 §6의 M0에서 먼저 한다.

## 1. 사용자 결정과 기존 계약의 변경 범위

### 1.1 2026-09-25 사용자 결정

| 질문 | 결정 | 적용 |
|---|---|---|
| 서버 장애(플레이어가 일으킬 수 없는 경우)에서 허용할 되돌림 | **진행 중인 한 판 재시청까지 허용** | 1·2단계 적용. 5분 되돌림은 선택하지 않았으므로 주기 모델(§4.5)은 미채택 |
| 완료 상세(7일 보관) 기록 | **패치 전에 끝난 판은 요약만 보여도 됨** | 3단계 적용 |

### 1.2 이 결정으로 바뀌는 기존 계약

- **live 자동 탐험의 30초 주기 체크포인트.** 기존 계획들(3차 §2.2, 후속 §2)과 GDD·부록이 30초 유지를 계약으로 둔다. 2단계 A2에서 **live 자동 세션에 한해** 중단한다. 수동 탐험은 30초를 유지한다.
- **완료 상세의 7일 전체 보관.** 3단계 E에서 기록 당시와 규칙 버전이 같으면 재생성해 서명을 검증하고, 다르면 요약만 보여 준다.
- **3차 §2.3 "현재 CSV로 과거 기록 재생성 금지".** E는 기록 당시와 같은 규칙 버전일 때만 다시 계산하고, 서명이 다르면 표시하지 않는다. 따라서 과거 기록을 현재 규칙의 결과로 대체하지 않는다. 구현 문서에는 이 차이를 명시한다.

### 1.3 그대로 유지하는 계약

- 서버 권위, 클라이언트에 보상·재화 권위를 넘기지 않음
- `UserLeaveEvent` 동기 퇴장 저장
- 계정 업무 직렬화, 필수 로드 실패·불확실 저장 뒤 차단
- 정산·결제·운영자 영수증의 원자 저장, 중복 지급 방지
- 공유 게임 데이터(시장·우편·운영 플래그)의 조건부 갱신
- 계정 lease/TTL·세션 잠금 미도입([MSW 책임 경계](../Operations/MSW_Responsibility_Boundary.md))
- 잔액 변화 감사 기록
- 보상·드롭 재추첨 금지
- 게임 속도를 늦추거나 대기를 추가해 분당 수치를 낮추지 않음
- 수동 탐험의 30초 체크포인트

### 1.4 3차 계획과의 관계

- **RH(RunHistory 압축)와 BL(묶음 중첩 압축):** 정산 Transact(16 SET)를 이루는 키의 크기를 줄이는 방향이다. 이 계획은 정산 Transact를 유지하므로 서로 독립이고 병행할 수 있다. 합산할 때 같은 정산 키의 절감을 두 번 세지 않는다.
- **J3(비종료 진행의 누적 꼬리):** A2가 채택되면 live 자동의 비종료 체크포인트는 퇴장 저장뿐이어서 J3가 줄일 대상이 거의 사라진다. J3는 A2를 보류할 때만 의미가 있다.
- **J2(종료 꼬리 inline):** A1이 채택되면 정상 정산 경로에서 종료 꼬리를 저장하지 않는다. J2는 종료 직후 퇴장하는 경우처럼 종료 상태를 실제로 저장하는 경로에서만 쓰인다. J2 reader는 유지한다.
- 선행 문서의 결과·수치는 소급 수정하지 않는다.

## 2. 공식 비용 규칙

로컬 공식 미러 원문([p1045](../MapleStoryWorldsOfficialDocs/docs/01-basic/p1045.md), [p1044](../MapleStoryWorldsOfficialDocs/docs/01-basic/p1044.md), [p1073](../MapleStoryWorldsOfficialDocs/docs/03-effective-msw/p1073.md))에서 확인한 내용이다.

- Set/Get 그룹은 각각 분당 `100 + 접속자 수 × 10`을 지급하고, 지급량의 2배까지 누적한다. 사용량은 월드 인스턴스 전체를 합산한다.
- 값 하나는 4,000B당 1 크레딧이며 최솟값은 1이다. Batch도 **키마다 따로** 올림 계산한다. Transact는 Batch의 2배다.
- 키·Tag·Version 크기는 과금에 영향이 없다. 존재하지 않는 값을 조회해도 과금된다. `UpdateAndWait`는 Set 그룹이다.
- 크레딧은 실제 DB 요청에만 소모된다. 사용량 제한은 출시된 월드에만 적용된다. 현재는 크리티컬 리포트에 기록되고, 제한 도입이 예고되어 있다.
- 공식 권장 저장 시점은 유저 접속 종료, 일정 주기(예시 5분), 반드시 필요한 예외 상황이다.

## 3. 현재 비용 구조와 발견

### 3.1 사이클 구간표

출처는 [연구 총정리](../Operations/DB_Optimization_Summary.md) §8의 고정 BOSS 표본(호스트 비용 모델, 78초 진행, 합계 65)이다. 진행 18을 주기 6과 종료 12로 나눈 값은 같은 문서 §5.4 주기 비교표에서 역산했다. 30초 주기에서는 진행이 18 SET이고, 90초 주기(78초 표본 안에서 주기 저장이 한 번도 일어나지 않음)에서는 12 SET이다. J2 적용 뒤 종료 저장은 약 11이다(합계 64).

| 구간 | 항목 | SET | 지금 저장하는 이유 | 제안 | 단계 |
|---|---|---:|---|---|---|
| 출정 | 계정 Transact | 6 | PendingJobs·Resources·감사 키 ×2 | 정산 Transact에 흡수 (D) | 2 |
| 출정 | live 출발 기준본 | 6 | 동결 입력 + 초기 세션 | 유지 — 장애 복구 기준점 | — |
| 출정 | 공개 스냅샷 재게시 | 3 | 본문 + 전력 인덱스, 매 출정 새 버전 | 10분 간격 제한 (C) | 1 |
| 진행 | 30초 주기 체크포인트 | 6 | 78초 표본에서 2회 | live 자동만 중단 (A2) | 2 |
| 진행 | 종료 즉시 저장 | 12 | 전체 진행 저널 | 버퍼링 후 정산 때 폐기 (A1) | 1 |
| 정산 | 계정 Transact | 16 | 도메인 6키 + 감사 키 ×2 | 유지 — 보상 원자성 | — |
| 정산 | 완료 상세 | 12 | 7일 조회용 독립 본문 | 서명 검증 재시뮬레이션 (E) | 3 |
| 확인 | 결과 확인 Transact | 4 | 슬롯 해제뿐인데 감사 키 ×2 | 다음 저장에 합치기 (B) | 1 |

### 3.2 발견 1 — 종료 저장이 정산과 겹친다

- 메모리 버퍼링은 `not session.finished`일 때만 허용된다. 따라서 종료 전환은 즉시 저장된다(`LiveAutoExplorationApplicationLogic.mlua:320-322`).
- 클라이언트는 `autoFinished`를 받으면 곧바로 `RequestClaimAutoExploration`을 보낸다(`LiveAutoExplorationUILogic.mlua:219-225`).
- 정산 커밋은 `PrepareInlineCheckpointsForPersistence`를 거친다. 이 단계는 PendingJobs를 쓰기 전에 버퍼 세션을 먼저 저장한다(`PendingJobComponent.mlua:702-729`). 그래서 종료 저장만 막으면 같은 비용이 정산 커밋으로 옮겨갈 뿐이다. **정산되는 작업의 버퍼 세션은 저장하지 말고 폐기해야** 절감이 실현된다.
- 선행 연구가 주기를 늘려도 이득이 작다고 본 이유가 이것이다. 주기만 바꿨기 때문에 종료 저장 12가 남았다.

### 3.3 발견 2 — live 자동 진행은 결정적이며, 설계가 이미 이를 전제한다

- live `Advance`는 일괄 시뮬레이션과 같은 `SimulateFrozenSnapshotStep`을 호출한다. 주석에도 "same deterministic rules and watchdog as batch simulation"이라고 되어 있다(`LiveAutoExplorationApplicationLogic.mlua:213-238`).
- 초기 세션은 `CreateFrozenSession(job.seed, frozen…)`로 만든다. 일괄 시뮬레이션도 같은 출발 상태에서 시작한다(`AutoExplorationSimulationLogic.mlua:858-879, 892-895`).
- 전투 판정은 Lua로 구현한 시드 PRNG를 쓴다(`HeadlessCombatDamageResolutionLogic.mlua:238-239`, `NextRandom(rng)`).
- 진행 중 보상은 계정에 들어가지 않고, 정산에서 `MaterializeDeferredCargo`·`BuildFrozenSimulationResult`로 확정된다.
- 현재 설계도 서버 장애가 나면 마지막 성공한 체크포인트에서 이어간다(GDD 249, Architecture_Guide 1044). 체크포인트 이후 구간은 이미 다시 시뮬레이션하고 있다. A2는 새로운 종류의 위험을 만들지 않는다. 다시 계산하는 구간을 한 판으로 넓힐 뿐이다.
- 악용 경로가 생기지 않는다. 클라이언트 강제 종료는 `UserLeaveEvent` → `FlushOnLeave`가 현재 진행을 저장하므로 되돌림이 없다. 서버 장애는 플레이어가 일으킬 수 없다. 결정성이 보장되면 장애 뒤에도 같은 시드에서 같은 결과가 나오므로 재추첨도 불가능하다.
- **결정성의 빈틈.** 시뮬레이션 경로에 `NewGuid()` 토큰이 있다(`ManualExplorationActivityDomainLogic.mlua:14,114,118,414`, `TreasureChestDomainLogic.mlua:127-128`). `weeklySeed`는 비어 있을 때만 `DateTime.UtcNow`로 한 번 정한다(`ManualExplorationRunDomainLogic.mlua:373`). 테이블 순회(`pairs`) 순서 의존 여부는 확인하지 못했다. §5에서 보강하고 검증한다.

### 3.4 발견 3 — 업무 저장은 감사 키 때문에 최소 4 SET

- 단일 키 Batch 허용 목록 밖의 저장은 항상 `opsjournal:<guid>` 감사 키를 추가하고 `TransactSetByInfoAndWait`로 쓴다(`PlayerSaveCoordinatorComponent.mlua:308-327, 460-477`).
- 감사 문서가 선언한 적용 범위는 `COMMITTED_BALANCE_DELTAS…`, 즉 잔액 변화 기록이다(`LiveOpsJournalStorageLogic.mlua:48-51`).
- 결과 확인(`AUTO_SETTLEMENT_ACK`)은 슬롯 제거와 상세 참조 보존만 하고 잔액 변화가 없다(`PendingJobComponent.mlua:470-505`). 그런데도 PendingJobs(1) + 감사(1) × 2 = 4 SET이 든다.

### 3.5 발견 4 — 공개 스냅샷을 매 출정 다시 게시한다

- 출정 UoW 확정 뒤 `PublishSnapshot`을 호출한다(`FacilityJobApplicationLogic.mlua:98-118`). 호출될 때마다 같은 키 `snapshot:<publicOwnerId>`에 본문(`SetByInfoAndWait`)과 전력 인덱스(`SetAndWait`)를 새 버전으로 쓴다(`SharedEndgameStorageLogic.mlua:198-238`, `AsyncSnapshotLogic.mlua:40-68`).
- 공개 스냅샷에는 부상·경험치 등이 들어가므로 판마다 내용이 바뀔 가능성이 크다. 따라서 "내용이 바뀔 때만 게시"보다는 **간격 제한**이 효과적이다.

### 3.6 발견 5 — (GET) 라이벌 본문 최대 60개

- 출정마다 전력 인덱스를 세 구간(유사·하위·상위)으로 `GetSortedAndWait`한다. 누적 상한 20/40/60으로 키를 모은다(`SharedEndgameStorageLogic.mlua:241-277`, `SharedEndgameStorageSupportLogic.mlua:178-201`, `SNAPSHOT_QUERY_LIMIT_MAX=20`).
- 모은 키를 전부 `BatchGetAndWait`하고 모든 페이지를 읽은 뒤(`MasterDataValueLogic.mlua:86-111`), 20개만 균등 표본으로 쓴다(`SharedEndgameStorageSupportLogic.mlua:140-161, 202-240`).
- 본문 하나가 4KB 이하여도 키당 1 크레딧이다. 풀이 크면 출정당 약 60 GET에 ListSorted 3이 더해진다. 선행 고정 표본은 풀이 작아 이 비용이 드러나지 않았을 수 있다.

### 3.7 발견 6 — (GET) 우편 30초 재조회

- 개인 우편은 배송 큐 CAS 뒤 인스턴스 간 이벤트로 수신자에게 힌트를 보낸다. 30초 재조회는 힌트 누락에 대비한 안전망이다(`PersonalMailDeliveryLogic.mlua:10, 110-128`).
- 온라인 사용자마다 약 2 GET/분을 쓴다.

### 3.8 발견 7 — 실측 수단이 이미 있다

- `DiagnosticLogLogic.StorageMetricsEnabled = true`가 기본값이다(`DiagnosticLogLogic.mlua:7`).
- 5분마다 저장되는 LiveOps 건강 샘플(`DE_LIVEOPS_HEALTH`)에 지점·메서드·사유별 저장소 버킷과 활성 프로필이 들어간다(`LiveOpsObservationLogic.mlua:91-113`).
- 게시 월드라면 이 샘플로 활성 사용자당 분당 크레딧을 지점별로 바로 계산할 수 있다.

### 3.9 확인했지만 주요 원인이 아닌 것

- 운영자 요약 저장: 인스턴스당 60초에 1건(GET 1 + SET 1)이다(`OperatorPlayerDirectoryLogic.mlua:342-354`).
- LiveOps 관측 샘플: 인스턴스당 5분에 1건이다.
- 활동일 기록: 계정당 하루 1회이며 메모리에 캐시된다(`LiveOpsActivityStorageLogic.mlua`).
- 공유 데이터 CAS: 이미 `UpdateAndWait`(Set 그룹만)를 쓴다(`SharedStorageLogic.mlua:367-385`).

## 4. 단계별 제안

각 제안의 "검증" 항목은 구현 뒤 실행할 사례다. 이 문서 작성 과정에서 실행한 것은 없다.

### 4.1 1단계 — 현행 보호 계약 그대로 (−18 SET)

#### A1. 종료 저장을 버퍼링하고 정산 때 폐기한다 (−12)

- **변경**
  1. `Execute`에서 `autoFinished`로 전환되는 행동도 메모리 버퍼링을 허용한다.
  2. 정산 커밋의 `PrepareInlineCheckpointsForPersistence`에서, 이번 커밋으로 SETTLEMENT가 되는 작업의 버퍼 세션은 저장하지 않고 폐기한다. 완료 상세가 그 판의 유일한 내구 기록이 된다.
  3. 결과 확인 때 기존처럼 live 세션을 정리한다.
- **구현 위치:** `LiveAutoExplorationApplicationLogic.Execute`, `PendingJobComponent.PrepareInlineCheckpointsForPersistence`, `PlayerSaveCoordinatorComponent.PrepareInlineCheckpoints`
- **안전성:** 종료와 정산 사이는 RPC 한 번이다. 이 사이에 서버가 죽어도 마지막 30초 체크포인트에서 재개하므로 현재의 최악 조건과 같다. 종료 직후 퇴장하면 퇴장 저장이 종료 상태를 저장한다. 30초 주기와 퇴장 저장은 그대로다.
- **주의**
  - 저널 용량 초과로 분리 writer를 쓰는 세션은 완료 상세가 live 리플레이 청크를 참조한다(`liveReplayManifest`, `ExplorationSettlementApplicationLogic.mlua:450-462`). 이 경우는 현행 경로를 유지한다.
  - 정산된 작업을 live 세션에서 읽는 경로(`Execute`의 SETTLEMENT 분기, 268-279)가 오래된 체크포인트를 노출하지 않도록 정리한다.
  - 리그 자동 작업은 정산 요청 안에서 `SettleAutoMatch`가 이어지는 현행 흐름을 유지한다.
- **검증**
  - A1-S01: 정상 판에서 종료 → 정산 → 확인까지 진행한다. 호스트 비용 모델에서 진행 비용 12가 사라지고, 논리 13도메인·공개 응답이 기존과 같은지 확인한다.
  - A1-S02: 종료 뒤 정산 전에 메모리를 폐기한다. 마지막 체크포인트에서 재개해 같은 결과로 정산되는지 확인한다.
  - A1-S03: 종료 직후 퇴장한다. 퇴장 저장이 종료 상태를 확정하고, 재접속 뒤 정산이 가능한지 확인한다.
  - A1-S04: 정산 저장 거절과 ACK 유실에서 기존 불확실 저장 차단이 유지되는지 확인한다.
  - A1-S05: 분리 writer 세션이 현행 경로로 처리되는지 확인한다.
  - A1-S06: SETTLEMENT 작업에 AUTO_LOAD를 보냈을 때 오래된 진행이 노출되지 않는지 확인한다.

#### B. 결과 확인을 다음 저장에 합친다 (−4)

- **변경:** 결과 확인은 메모리에서 슬롯만 비우고 PendingJobs를 dirty로 둔다. 다음 PendingJobs 저장(보통 다음 출정), 5분 자동저장, 퇴장 저장 중 먼저 오는 쪽에 포함한다. live 세션 삭제는 참조를 버린 저장이 확정된 뒤로 옮긴다.
- **안전성:** 결과 확인에는 잔액 변화가 없다. 장애가 나면 결과 화면이 한 번 더 뜰 뿐이고, `HasAppliedOperation`으로 멱등이다.
- **더 작은 대안(−3):** 감사 문서 범위가 잔액 변화이므로, 잔액 변화가 0인 단일 키 업무는 감사 키를 생략하고 Batch를 허용한다(`CanUseSingleKeyBatch`에 `AUTO_SETTLEMENT_ACK` 추가). 이 경우 운영 조회에서 확인 이벤트가 따로 보이지 않는다. 둘 중 하나를 고르며 동시에 적용하지 않는다.
- **검증**
  - B-S01: 확인 뒤 다음 출정이 슬롯 제거와 새 작업을 한 Transact로 확정하는지 확인한다.
  - B-S02: 확인 뒤 장애가 나면 결과 화면이 재표시되고, 중복 확인이 멱등인지 확인한다.
  - B-S03: 확인 뒤 퇴장하면 퇴장 저장에 포함되는지 확인한다.
  - B-S04: live 세션 삭제가 참조 제거 저장 확정 뒤에만 일어나는지 확인한다.

#### C. 공개 스냅샷 재게시 간격을 제한한다 (−2)

- **변경:** 마지막 게시 뒤 10분이 지났거나, 전력이 설정 비율 이상 변했거나, 만료가 임박했을 때만 `PublishSnapshot`을 호출한다. 기준값은 CSV 정책으로 둔다.
- **안전성:** 라이벌 풀은 다른 사용자의 과거 스냅샷이다. 몇 분 늦게 갱신돼도 게임 규칙에 영향이 없다.
- **추정:** 2.5분 사이클 기준 `3 × (1 − 2.5/10) ≈ 2`이다. 만료(TTL)는 간격보다 충분히 길어야 한다.
- **검증:** C-S01 간격 안의 재출정에서 게시를 생략하는지, C-S02 전력 급변 시 즉시 게시하는지, C-S03 만료 임박 시 게시하는지 확인한다.

### 4.2 2단계 — 서버 장애 시 진행 중인 한 판 재시청 허용 (−11 SET)

§5의 결정성 보강(K1~K3)과 오라클 테스트가 **2단계의 전제 조건**이다.

#### A2. live 자동 탐험의 주기 체크포인트를 중단한다 (−6)

- **변경**
  1. `SaveExplorationCheckpoint`의 대상에서 live 자동 세션을 뺀다. ActiveRun(수동)의 30초는 유지한다.
  2. 다른 분대의 업무 저장이 live 자동 버퍼를 강제로 저장하지 않게 한다. `PrepareInlineCheckpointsForPersistence`에서 live 자동 세션을 제외하되, 퇴장 저장과 인계는 예외로 둔다.
  3. 장애 복구 기준점은 출발 기준본이다.
- **안전성:** §3.3 참고. 진행 중 상태는 계정 경제와 결합되지 않는다. 인계(`AUTO_TAKEOVER`)와 정산은 자신의 커밋에 세션을 포함한다.
- **대가:** 서버 장애 시 한 판(약 1~2분)을 다시 본다.
- **검증**
  - A2-S01: 진행 중 장애가 나면 출발 기준본에서 재시작해, 같은 전투·드롭·부상·보상이 나오는지 오라클로 확인한다.
  - A2-S02: 진행 중 퇴장하면 현재 진행이 저장되고, 재접속 뒤 정확히 복원되는지 확인한다.
  - A2-S03: 다른 분대의 출정·치료 저장이 live 자동 버퍼를 쓰지 않는지 확인한다.
  - A2-S04: 수동 탐험은 30초 체크포인트를 유지하는지 확인한다.
  - A2-S05: 인계는 즉시 원자 확정되는지 확인한다.

#### D. 정산을 다음 원자 저장에 합친다 (−5)

- **변경**
  1. 정산 결과를 메모리에 적용하고, 참여 키 전체를 "대기 원자 묶음"으로 조정자에 등록한다.
  2. 이후 어떤 저장이든 묶음의 키 전체를 같은 Transact에 포함한다. 여기에는 다음 출정, 5분 자동저장, 퇴장, 시장·우편 등 공유 업무 직전의 선확정이 모두 해당한다. 기존 `IncludeBufferedExploration`을 일반화한 것이다.
  3. 완료 상세 본문 저장도 그 Transact 직전으로 미룬다.
  4. 보통은 다음 출정 Transact가 정산·확인·출정을 한 번에 확정한다.
- **안전성**
  - 일반 자동 정산은 계정 저장소와 완료 상세만 쓴다. 전역 랭킹 같은 되돌릴 수 없는 공유 상태를 쓰지 않는다. 확인한 `IncreaseAndWait` 사용처는 감사 색인과 초기화 선출뿐이다.
  - 장애 시 내구 상태는 이전 출발 기준본이다. 결정성 덕분에 재시청 뒤 재정산 결과가 같다.
- **제외:** 리그 자동 작업은 같은 요청에서 `SettleAutoMatch`(`GameRequestBridgeExplorationLogic.mlua:204-247`)가 이어지므로 즉시 확정을 유지한다.
- **위험:** 묶음 추적이 한 번이라도 빠지면 부분 확정으로 손실이 생긴다. 조정자 한 곳에서 강제하고 회귀로 막는다. 감사 기록 하나에 여러 업무가 합쳐지므로 사유를 목록으로 기록한다. 운영 조회는 몇 분 늦은 상태를 볼 수 있다.
- **검증**
  - D-S01: 정산 → 다음 출정이 정산·확인·출정을 한 Transact로 확정하는지 확인한다.
  - D-S02: 정산 뒤 작은 업무(설정·구매)가 정산 묶음 전체를 포함하는지 확인한다.
  - D-S03: 정산 뒤 장애가 나면 재시청 뒤 같은 보상을 받고, 중복 지급이 0인지 확인한다.
  - D-S04: 정산 뒤 퇴장·5분 자동저장이 원자 확정하는지 확인한다.
  - D-S05: 리그 자동 작업이 즉시 확정을 유지하는지 확인한다.
  - D-S06: 시장·우편 업무 직전에 묶음을 선확정하는지 확인한다.
  - D-S07: 묶음 확정 저장 거절·ACK 유실 시 기존 불확실 저장 차단이 동작하는지 확인한다.

### 4.3 3단계 — 패치 전에 끝난 판의 상세는 요약만 (−12 SET)

#### E. 완료 상세를 서명 검증 재시뮬레이션으로 대체한다 (−12)

- **변경**
  1. 정산 때 상세 본문 대신 서명(`_ManualExplorationRunDomainLogic:BuildSignature`)과 규칙 버전(`simRuleVersion`·`runRulesVersion`·`balanceVersion`·`contentVersion`·`contentBundleId`)만 기록한다. 이 값들은 PendingJobs 작업 결과와 RunHistory에 이미 저장되는 요약과 함께 둔다.
  2. 출발 기준본을 7일 보관한다.
  3. 상세 조회 시 버전이 일치하면 일괄 시뮬레이션으로 재생성한다. 서명이 일치할 때만 표시하고, 다르면 요약만 보여 준다.
- **근거:** GDD 부록 17의 "스키마 2 미만 구버전 리플레이는 결과 요약만 표시하며 신규 규칙으로 재시뮬레이션하지 않는다" 원칙과 같은 방향이다. 서명이 다르면 표시하지 않으므로 잘못된 상세를 보여 줄 위험이 없다.
- **대가**
  - 패치 이후에는 그 이전 판의 상세가 요약만 남는다(사용자 승인).
  - 조회할 때마다 일괄 시뮬레이션 1회의 CPU가 든다. 서버 프레임을 막지 않도록 분할 실행한다.
  - 7일 보관 대상이 완료 상세에서 출발 기준본으로 바뀌며, 만료 정리 비용(Delete 그룹)은 비슷하다.
- **호환:** 이미 저장된 완료 상세 reader와 태그 조회는 유지한다. writer만 전환한다.
- **검증**
  - E-S01: 버전 일치 시 재생성 서명이 일치하고 기존 상세와 공개 값이 같은지 확인한다.
  - E-S02: 버전 불일치 시 요약만 보여 주는지 확인한다.
  - E-S03: 서명 불일치(비결정성 검출) 시 요약만 보여 주고 경고를 기록하는지 확인한다.
  - E-S04: 출발 기준본의 7일 보관과 만료 정리가 동작하고, 정리 실패 시 재시도하는지 확인한다.
  - E-S05: 기존 형식 상세를 계속 조회할 수 있는지 확인한다.
  - E-S06: 조회 중 서버 프레임 정지가 없는지 확인한다.

### 4.4 GET 제안 — 단계와 무관

#### G1. 라이벌 조회: 표본을 먼저 뽑고 필요한 본문만 읽는다

- **변경**
  1. 인덱스 행(키·전력)으로 먼저 20개를 균등 표본한다.
  2. 그 20개 본문만 `BatchGetAndWait`하고, 만료·자기 제외로 부족하면 소량만 보충한다.
  3. 인스턴스 단위 본문 캐시(수 분 TTL, 스냅샷 만료 시각 준수)를 둔다.
- **효과:** 풀이 크면 출정당 최대 −40 GET이다. 캐시를 더하면 같은 인스턴스·비슷한 전력대의 반복 출정은 거의 0이다.
- **안전성:** 현재도 인덱스 조회 순서가 고정이라 상대 선택은 결정적이다. 캐시로 다양성이 줄지 않는다. 라이벌은 출발 시 동결 입력에 복사되므로 캐시 지연이 진행 중 판에 영향을 주지 않는다.
- **검증:** G1-S01 표본 수·보충·자기 제외를 확인한다. G1-S02 캐시 적중·만료·스냅샷 만료 시각 준수를 확인한다. G1-S03 기존과 같은 풀에서 선택된 상대 목록이 같은지 확인한다.

#### G2. 우편 재조회 주기를 늘린다

- **변경:** `ReconcileSeconds`를 30에서 300으로 바꾼다. 알려진 배송 기한·처리 대기의 5초 경로와 같은 서버의 즉시 반영은 그대로 둔다.
- **효과:** 온라인 사용자당 약 −1.8 GET/분이다.
- **대가:** 인스턴스 알림이 누락되면 우편 표시가 최대 5분 늦어진다.

### 4.5 미채택 — 주기 저장 모델(4단계)

- **내용:** MSW 공식 권장 패턴으로 전환하는 안이다. 결제·운영자 조치·공유 업무·영수증만 즉시 확정하고, 나머지는 5분 원자 저장과 퇴장 저장으로 모은다.
- **추정:** 비용이 플레이 속도와 무관해진다. 3단계를 포함하면 약 5 SET/분이다.
- **미채택 이유:** 서버 장애 시 최대 5분 되돌림이 필요한데, 사용자가 선택하지 않았다.
- **재개 조건:** 사용자가 5분 되돌림을 허용하고, 무작위 결과 업무(스카우트 등)를 즉시 저장하거나 저장된 계정 난수 흐름을 이어 쓰는 설계가 준비되어야 한다. 아키텍처 가이드 §5(권위 mutation 표준 흐름) 개정도 필요하다.

### 4.6 추정 합계와 분당 환산

`SET/분 = 사이클 SET ÷ 사이클 시간(분)`

| 시나리오 | SET/사이클 | 1.5분 | 2분 | 2.5분 | 3분 | 4분 |
|---|---:|---:|---:|---:|---:|---:|
| 현재 | 65 | 43.3 | 32.5 | 26.0 | 21.7 | 16.3 |
| 1단계 | 47 | 31.3 | 23.5 | 18.8 | 15.7 | 11.8 |
| 1~2단계 | 36 | 24.0 | 18.0 | 14.4 | 12.0 | 9.0 |
| 1~3단계 | 24 | 16.0 | 12.0 | 9.6 | 8.0 | 6.0 |

- 모든 값은 고정 BOSS 표본에 대한 산술 추정이다. 제안끼리 값 크기와 4KB 경계가 서로 영향을 줄 수 있다. 예를 들어 D를 적용하면 PendingJobs가 커질 수 있다.
- 실제 한도는 월드 전체 합(`100 + 10N`)이다. 따라서 최속 루프 한 명보다, 대기 중인 사용자를 포함한 실제 평균이 과금 기준이다.
- 3차 계획 §1.2가 지적한 대로, 진행 구간만의 host 지표(13.08 SET/분 등)를 전체 분당 비용으로 쓰지 않는다.

## 5. 결정성 보강과 검증 (2단계 전제)

| ID | 내용 | 완료 조건 |
|---|---|---|
| K1 | 시뮬레이션 경로의 `NewGuid()` 토큰(활동·상자)을 `jobId` + 결정적 순번에서 파생 | 같은 시드·입력에서 토큰 값이 같음. 기존 저장 토큰 reader 유지 |
| K2 | `weeklySeed` 등 실시간 시계 사용처가 출발 기준본에 고정되는지 확인 | 기준본 이후 실시간 시계 값을 읽는 경로 0 |
| K3 | 결정성 오라클: 같은 시드·동결 입력으로 (a) 연속 메모리 실행과 (b) 기준본 JSON 왕복 뒤 재실행을 매 걸음 `BuildSignature`로 비교 | 여러 던전·등급·변이·보스·침략·안개·지진, 출정 버전별 다수 시드에서 불일치 0. `pairs` 순회 순서 의존을 검출하면 원인 경로를 정렬 순회로 고침 |

오라클은 호스트 하네스에서 기존 mLua 로직을 그대로 실행한다. 게임 규칙·RNG·CSV는 바꾸지 않는다. 불일치가 하나라도 남으면 2단계를 보류한다. 1단계는 현재와 같은 되돌림 범위이므로 오라클 결과와 무관하게 진행할 수 있다.

## 6. 실행 순서

```text
M0 실측
  ├─ 게시 월드: LiveOps 건강 샘플로 지점별 SET/GET per active user·min, 활성 사용자 분포
  └─ 미게시: 정상 UI(Navigate 경로)로 출정→진행→정산→확인→다음 출정 사이클 시간 측정
1단계: A1 → B(또는 대안) → C,  GET: G1 → G2
결정성: K1 → K2 → K3
2단계: A2 → D   (K3 통과 후)
3단계: E
재측정: M0와 같은 방법으로 전후 비교
```

- 각 형식 변경은 reader 먼저, writer 플래그 기본 off, 검증된 경로의 제한적 활성화 순서로 한다.
- 성공한 기존 검사를 반복 실행하지 않고, 변경한 계약의 사례만 새로 검증한다([증분 검사 정책](DungeonExplorers_Incremental_Audit_Repair_Plan_20260925.md)).
- 런타임 UI 검증은 `Navigate` 경로와 전환 완료 로그로 한다.
- A1·A2는 작업트리의 미커밋 J2가 수정한 파일(`LiveExplorationCheckpointStorageLogic`, `PendingJobComponent`, `ExplorationCheckpointCodecLogic`)과 겹친다. 반드시 J2가 포함된 작업트리를 기준으로 구현한다.

## 7. 구현 시 갱신할 문서

현재 코드를 설명하는 문서이므로 이 계획서 작성만으로는 고치지 않았다. 해당 단계를 구현할 때 같은 작업에서 갱신한다.

| 단계 | 문서 · 위치 | 갱신 내용 |
|---|---|---|
| A1·A2 | `Docs/GameDesignDocument.md` 249 | 30초 주기·종료 즉시 저장 서술 |
| A1·A2 | `Docs/Architecture_Guide.md` 1044, 1050, 1058 | live 자동 저장 시점, 저널 저장 시점 |
| A1·A2 | `GDD_Appendices/01_MVP_Scope.md` 51, `08_Balance_Constants.md` 343, `10_Dungeon_Exploration_Details.md` 135, `17_Runtime_Implementation_Contract.md` 82-83, `18_Technical_Design_Document.md` 537, 543, 1334 | 30초 주기, 종료 즉시 저장, 장애 시 되돌림 범위 |
| A1·A2·E | `GDD_Appendices/02_DB_Table_Spec.md` 478, 490, 504, 530 | 저장 빈도, 완료 상세 형식·보관 |
| B | `18_Technical_Design_Document.md` 537 | 단일 키 Batch 허용 목록 또는 결과 확인 지연 저장 |
| D | `Docs/Architecture_Guide.md` §5, 871 | 대기 원자 묶음과 업무 확정 시점 |
| E | `Docs/Architecture_Guide.md` 1052, `17_Runtime_Implementation_Contract.md` 83 | 7일 상세 → 버전 일치 재생성·요약 |
| 전체 | `Docs/Operations/DB_Optimization_Summary.md` | 채택값과 미채택 이유 추가(과거 결과는 수정하지 않음) |

## 8. 한계와 미확인

- 코드와 문서의 정적 분석만 했다. Maker 실행, 호스트 캡처, 과금 측정은 하지 않았다.
- SET 수치는 선행 연구의 호스트 비용 모델(고정 BOSS 표본)을 바탕으로 한 산술 추정이다. 진행 18의 6/12 분리는 주기 비교표에서 역산했다.
- 사이클 시간, 실서비스 라이벌 풀 크기, 공개 스냅샷 본문 크기, 최초 로그인(28 SET/47 GET)의 실제 빈도는 실측해야 한다.
- 시뮬레이션의 `pairs` 순회 순서 의존 여부는 확인하지 못했다. K3에서 검증한다.

## 9. 근거 색인

경로는 `RootDesk/MyDesk/` 기준이며, 줄 번호는 2026-09-25 읽기 시점의 위치다.

- live 진행과 결정성: `Exploration/Application/LiveAutoExplorationApplicationLogic.mlua` 29-50(Initialize), 213-238(Advance), 241-386(Execute, 320-330 버퍼링 조건)
- 시뮬레이션 출발 상태: `Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua` 413(SimulateFrozenSnapshotStep 시작), 648-684(BuildFrozenSimulationResult), 761(CreateFrozenSession 시작), 858-879(CreateInitialLiveSession), 892(SimulateWithFrozenSnapshot 시작)
- 전투 난수: `Combat/Domain/HeadlessCombatDamageResolutionLogic.mlua` 238-239
- 클라이언트 즉시 정산 요청: `Exploration/Auto/UI/LiveAutoExplorationUILogic.mlua` 219-225
- 버퍼 세션 선저장: `Exploration/State/PendingJobComponent.mlua` 702-773, 914-988(PrepareSettledInline)
- 결과 확인: `Exploration/State/PendingJobComponent.mlua` 470-505, `Facility/Application/FacilityJobApplicationLogic.mlua` 261-284
- 출정과 공개 스냅샷: `Facility/Application/FacilityJobApplicationLogic.mlua` 61-118, `Shared/Storage/SharedEndgameStorageLogic.mlua` 198-238, `Shared/Storage/AsyncSnapshotLogic.mlua` 40-68, `Endgame/Storage/EndgameSnapshotStorageLogic.mlua` 23-52
- 라이벌 조회: `Shared/Storage/SharedEndgameStorageLogic.mlua` 241-277, `Shared/Storage/SharedEndgameStorageSupportLogic.mlua` 124-240, `Shared/Common/MasterDataValueLogic.mlua` 86-111, `Data/Catalogs/SharedStoragePolicyData.csv` 8
- 저장 조정자와 감사: `Shared/Persistence/PlayerSaveCoordinatorComponent.mlua` 8-32, 308-327, 423-522, 534-602, `LiveOps/Storage/LiveOpsJournalStorageLogic.mlua` 25-78
- 버퍼링 허용 조건: `Shared/Persistence/PersistenceUnitOfWorkLogic.mlua` 70-83
- 자동 정산: `Exploration/Application/ExplorationSettlementApplicationLogic.mlua` 440-521, 524-597, 600-631
- 리그 자동 정산: `Shared/Networking/GameRequestBridgeExplorationLogic.mlua` 204-247
- 주기 타이머: `Shared/Persistence/PlayerDBManagerComponent.mlua` 415-426
- 우편: `Mail/Application/PersonalMailDeliveryLogic.mlua` 1-128
- 실측 수단: `Shared/Common/DiagnosticLogLogic.mlua` 7-38, 135-222, `LiveOps/Application/LiveOpsObservationLogic.mlua` 91-113, 159-233
- 비결정 요소: `Exploration/Domain/ManualExplorationActivityDomainLogic.mlua` 14, 114, 118, 414, `Exploration/Domain/TreasureChestDomainLogic.mlua` 127-128, `Exploration/Domain/ManualExplorationRunDomainLogic.mlua` 373
- 주요 원인이 아닌 것: `Operator/Application/OperatorPlayerDirectoryLogic.mlua` 126-158, 342-354, `Operator/Storage/OperatorPlayerSummaryStorageLogic.mlua`, `LiveOps/Storage/LiveOpsActivityStorageLogic.mlua`, `Shared/Storage/SharedStorageLogic.mlua` 367-385
- 공식 규칙: `Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1044.md`, `p1045.md`, `Docs/MapleStoryWorldsOfficialDocs/docs/03-effective-msw/p1073.md`
- 선행 수치: `Docs/Operations/DB_Optimization_Summary.md` §5.4, §8, 3차 계획 §1.2
