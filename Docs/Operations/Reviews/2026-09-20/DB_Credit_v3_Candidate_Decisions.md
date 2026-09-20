# DB Credit v3 — O01~O11 Candidate Decisions

작성일: 2026-09-20  
대상 브랜치: `feature/ui4`  
초기 문서 작성 시 HEAD: `059cbf1e1926706be7347e37678469095137fb00`; 재개 시 관측 HEAD: `a105b5c3d954bfc3c64a488d75987829b83293ac`  
판정 범위: **repository source + 명시된 호스트 검증 범위만**. 초기 문서 작성은 읽기 전용이었고, 아래 후속 수정은 prime의 실제 테스트 결과와 작업 중 발생한 외부 source 변경을 반영한다. Maker/native DataStorage/운영 DB/배포는 실행하지 않았다.

사용자가 요구한 목표는 **DB Credit 안정권 확보**, **정상 UX/속도·보상·기록·선택권 보존**, **데이터 변조·중복 지급·버그 악용 위험 증가 금지**다. 이 표는 그 목표에 대한 현재 설계 결정을 기록하며, 목표가 실제 운영에서 달성됐다고 선언하지 않는다. 특히 native 비용·late write·다중 서버·실제 렌더/플레이는 별도 관문이다.

**2026-09-20 사용자 책임 경계 우선:** `Docs/Operations/MSW_Responsibility_Boundary.md`에 따라 계정 session ownership은 MSW에 맡긴다. 자체 lease/token/TTL/소유자 표와 플랫폼 내부 장애 실증을 새 필수 과제로 재도입하지 않는다. 이 정정은 게임 저장의 불확실성 처리·재화 원자성·공유 거래 CAS·중복 지급 방지 검사를 줄이는 변경이 아니다.

## 0. Resume5 재개 후 우선 적용하는 정정

재개 인수 HEAD는 `59c325306c3f73ed4c915d508210a7ad6b449d98`이다. 아래 §1~§9의 초기 관측과 과거 실행 숫자는 당시 기록으로 보존한다. **최신 변경·미완료 판정은 이 절과 `DB_Credit_v3_Resume5_Implementation.md`가 우선한다.** 기본 계정 자동저장 300초 dirty-only와 별개로 live 단계별 checkpoint/PendingJobs/이전 본문 삭제가 발생한다.

- **O03:** current injury-v3 입력은 v3 `9426B`, v4 `8110B`로 모두 모델 3크레딧이다. 과거 `9286B→7990B`는 injury-v2 frozen 호환 표본의 숫자이며 현재 입력의 3→2 성공으로 재사용하지 않는다. 새 `ACTIVE_RUN_TEXT_KEYS_5`는 같은 현재 입력을 모든 필드 그대로 `7891B`, 모델 2크레딧으로 저장한다. 기존 v2/v3/v4 별칭과 지문은 고정하고 새 ID의 267행만 추가했다. 전체 사전 행 수는 1206이다. **`EnableActiveRunV5Writes=false`**이며 public ActiveRun descriptor는 계속 v4이다. 새 reader는 v5 저장값을 rollback 때도 읽고 불필요한 downgrade/rewrite를 하지 않는다. 이 한 표본의 성공이 실제 모든 live 단계의 tier 감소나 운영 안정권을 증명하지는 않는다.
- **O04:** 일반 inline writer의 기본값은 계속 false다. `credit_inline_selection_probe.py`는 원래 저장 호출을 각 1회 실행하면서 body/whole-owner 바이트와 선택 탈락 조건만 관측한다. 단위 회귀는 관측 전후 저장값·공개 응답·I/O 동등성을 확인했다. 실제 연결 trace의 추가 절감과 탈락 gate는 별도 실행값으로만 판정하며, 크기 상한을 올리거나 진행 속도를 줄여 성공을 만들지 않는다.
- **O10:** 정산 ACK 후 7일 보존 archive의 정리 참조가 소실되던 누락을 수정했다. 기존 PendingJobs의 `autoSnapshotArchive`에 검증된 원래 job 식별자와 만료 시각의 작은 `AUTO_DETAIL_REF_V1` 참조를 **같은 ACK UoW**로 보존한다. 본문·보존 기간·요약 보존량은 바꾸지 않는다. 정상 cleanup은 원래 만료 뒤 현재 작업에 묶이지 않은 알려진 참조만 1건/호출 처리하고, 읽기·삭제 실패/불확실 결과에는 참조를 보존한다. chunk 삭제 성공 후 owner commit이 실패해도 원래 참조를 복원하고 이후 missing 확인으로 멱등하게 정리한다. 이것은 임의 orphan 검색/삭제 권한이 아니며, 이미 과거 ACK로 참조가 사라진 저장값을 추측 복원하지 않는다. 큐의 whole-owner 바이트와 장기 적체 비용은 별도 검증 대상이다.
- **O09 / O11:** 플랫폼 계정 세션 소유권과 일반 플레이 속도를 조절하는 credit controller를 새로 만들지 않는다. 출시 부하 목표는 **UNCONFIRMED**다. 활동별 비용과 독립 함수 그룹 예산은 `ARCHIVED_MODEL`; native 실제 청구·렌더/플레이·운영 합격은 미실행이다.

후속 증거는 `Docs/Operations/ReviewEvidence/2026-09-20/db-credit-v3-resume5/`에 새 파일로 남긴다. child test exit 0이어도 실행 중 입력이 바뀐 기록은 고정 입력의 최종 PASS로 승격하지 않는다. 기존 전체 검사 등록에서 빠졌던 6개 회귀는 실행 목록에 포함했으며, 이를 위해 경제/화면의 제품 코드나 기존 판정식을 바꾸지 않았다.

## 1. 초기 문서 작성 시 source 상태

직전 R1 ledger 검수 때 기록된 HEAD `52245812b75e176479163bd271e3b15d34f2f47a` 이후 HEAD는 `059cbf1e1926706be7347e37678469095137fb00`으로 이동했다. 그 commit은 기존 9개 화면의 blue-soft-volume/정렬 보정 UI commit이며 DB candidate 자체의 채택 근거로 사용하지 않는다.

현재 HEAD 위에 DB 관련 uncommitted 변경이 남아 있다. 이 문서가 판정한 실제 제품 상태에는 아래 working-tree 소스를 포함한다.

- `RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua`
- `RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua`
- `RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua`
- `RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua`
- `RootDesk/MyDesk/Shared/Common/DiagnosticLogLogic.mlua`
- `Docs/Operations/Reviews/2026-09-19/DB_Credit_Optimization_Implementation.md`

따라서 아래의 “현재 제품”은 HEAD commit만 뜻하지 않고 **현재 working tree의 실제 source**를 뜻한다. 이 문서 작성자는 위 파일을 수정하지 않았다.

## 2. 결정 상태 용어

| 상태 | 의미 |
|---|---|
| `ADOPTED_ACTIVE` | 제품 source에 구현되어 있고 현재 writer/경로가 활성 상태다. native 운영 합격을 뜻하지 않는다. |
| `ADOPTED_SCOPED` | 안전이 확인된 좁은 조건에만 제품 적용한다. 다른 경우는 기존 보수 경로를 유지한다. |
| `READER_READY_WRITER_OFF` | reader/복구/overflow 호환은 제품에 있으나 신규 일반 writer 기본값은 꺼져 있다. |
| `PENDING_VALIDATION` | 제품 코드 후보는 존재하지만 최종 채택/활성화 판단을 보류한다. |
| `RESEARCH_CLOSED_NOT_ADOPTED` | 측정·prototype 연구를 종료했고 제품에는 도입하지 않는다. |
| `READ_ONLY_ONLY` | 분석/후보 식별만 허용하며 삭제/변경 권한은 부여하지 않는다. |
| `UNPROVEN_NATIVE` | application-level 보호는 있어도 필요한 native 보장을 입증하지 못했다. |

## 3. O01~O11 최종 현재 결정표

| ID | 후보 | 현재 결정 | 현재 제품 근거 / flags | 확인된 이득의 범위 | 안전성 근거 | 아직 미확인 |
|---|---|---|---|---|---|---|
| **O01** | 무의미한 반복 read/write 및 confirmed no-op 제거 | **ADOPTED_SCOPED** | `PlayerSaveCoordinatorComponent.mlua:131-156,216-224,435-440`은 generation으로 dirty key만 저장하고 dirty key가 0이면 native write 없이 성공한다. `PersonalMailDeliveryLogic.mlua:38-64`는 5초 read ceiling 안의 반복 mailbox read를 cache 결과로 합친다. live auto도 동일 action/상태의 confirmed no-op 경로를 유지한다. | 전체 account rewrite를 dirty domains로 축소하고, 확정된 반복 조회/동일 상태 저장을 피한다. implementation record §3.1~3.3/§4의 host 관측 범위만 근거다. | dirty generation과 saved-generation 비교, 실패 상태 cache를 성공으로 바꾸지 않는 mail guard, UoW/ACK 경계를 유지한다. | 모든 서비스의 반복 read/write가 제거됐다는 전수 보장은 없음. native 비용/운영 부하 미측정. 기존 관련 test 이름: `storage_credit_integration_regression.py`, `personal_mail_ack_regression.py`, `live_inline_checkpoint_credit_regression.py`(이번 작업에서 미실행). |
| **O02** | 동결·불변 중복 재저장 제거 / 기존 frozen 입력 참조 재사용 | **RESEARCH_CLOSED_NOT_ADOPTED** | 제품 writer 변경 없음. `credit_live_payload_candidate_probe.py:541-592`의 dispatch-reference 후보들은 `productChanged=false`; preferred prototype도 cold recovery에서 기존 dispatch snapshot을 **추가 Get 1회** 읽어야 한다. | authored frozen 1개 입력에서는 whole-owner credit tier를 줄이는 후보가 있었으나 population/native 결과가 아니며, 같은 tier의 더 작은 후보도 있었다. | mutable run/environment는 inline 유지, missing/mismatched dispatch source는 fail-closed여야 한다는 guardrail까지 연구했다. 최신 CSV로 다시 계산해 복원하는 방식은 허용하지 않는다. | dispatch snapshot의 실제 보존 수명, cold Get 비용/지연, 참조 GC/backup lifetime, hotfix 간 exact 복원 근거 부족. 따라서 제품 미채택 유지. |
| **O03** | 무손실 표현/codec 압축 | **기존 v4 codec은 ADOPTED_ACTIVE; LZSS 두 후보는 RESEARCH_CLOSED_NOT_ADOPTED** | `PersistenceDomainData.csv:5` ActiveRun은 `ACTIVE_RUN_TEXT_KEYS_4`. `PersistencePayloadCodecLogic.mlua:12-17,105-145`는 v4 writer와 v2/v3 reader/reader-first fallback을 가진다. `EnableActiveRunV4Writes=true`. LZSS/window 후보에 해당하는 제품 source 식별자는 없고 prior 연구는 종료됐다. | 기존 v4 alias 확장은 implementation record §3.4에서 실제 frozen session 9286B→7990B, 모델 3→2 credits의 한 입력 효과를 기록한다. 이 수치는 일반화하지 않는다. | nil/false/0/schema·논리 JSON을 보존하는 현행 TextKey codec/고정 dictionary reader 호환을 유지한다. | LZSS 4095/8191 후보는 복잡도·canonical/schema/복원 위험 대비 제품 채택 근거 부족. native JSON/실제 계정 분포 미확인. |
| **O04** | checkpoint 생성/삭제를 줄이는 owned-inline 단일 확정 저장 | **partial-spill ADOPTED_SCOPED / 일반 writer READER_READY_WRITER_OFF** | **`InlineSessionWritesEnabled=false` 유지**. reader/validator/fallback/owner cost 선택에 더해 `PendingJobComponent.PrepareInlineCheckpointsForPersistence`가 다중 inline overflow의 불필요한 외부화를 줄인다. | prime의 현행 `live_inline_checkpoint_credit_regression.py` **31/31 PASS**. 두 작업의 한도 경계에서 dirty Batch/atomic Transact 모두 준비 본문 2개 대신 1개, owner 1회이며 기존 all-external의 보수적 credit 하한보다 비싸지 않음을 검사한다. 이 padding 입력은 실제 부하/일반 절감률 자료가 아니다. | 모든 inline body를 첫 I/O 전에 검증하고 whole-owner 최종 UTF8/2배 Transact 비용 증명이 있을 때만 중단한다. 잘못된 후행 참조·응답 유실·mixed physical/inline 냉간 복구·비용 proof 실패 시 기존 전체 외부화 회귀를 포함한다. | 일반 inline writer 활성화와 native JSON/ACK/failure/운영 부하/N01~N07은 미확인. 단독 host PASS 이후에도 최종 전체 catalog 및 현재 입력 해시 일치를 별도로 확인해야 한다. |
| **O05** | replay 누적 재저장 제거 / immutable segment 보존 | **ADOPTED_ACTIVE (P4 제품 기능)** | `LiveAutoExplorationApplicationLogic.mlua:5,7,9` `ReplaySegmentThresholdBytes=16000`, `ReplaySegmentsEnabled=true`, `ReplayBodyReuseEnabled=true`. `PrepareSession`은 closed immutable prefixes를 유지하고 tail만 저장하며 총 replay chunks를 8 이하로 제한한다; `LoadSegmentedReplays`와 `playerLastCombatReplayIndex` 복원 경로가 있다. | implementation record §8.2 host 비교: frozen 4 battles는 Get 205→159, Set 387→127; large 8 battles는 Get 601→521, Set 939→181. 작은 2 battle 입력은 23→23으로 이득이 없었다. | exact replay equality가 맞을 때만 마지막 body를 재사용하고, manifest/총 count를 검증하며 missing archive는 fail-closed, 재시뮬레이션하지 않는다. 8-chunk 초과 전에 consolidation한다. | native byte/page/latency, 장기 GC, 운영 전체-cycle 비용 미확인. 기존 test 이름: `live_auto_checkpoint_regression.py`, `checkpoint_decode_failure_regression.py`, `active_run_codec_credit_regression.py`. 이번 작업에서 미실행. |
| **O06** | single-key Batch 안전 allowlist 확장 | **ADOPTED_SCOPED** | `PlayerSaveCoordinatorComponent.mlua:270-284`는 receipt 없음 + exactly one final key만 허용한다. Resources: `AUDIO_SETTINGS`, `DISPLAY_SETTINGS`, `MUTATION_CONFIG`; PendingJobs: `SCOUT_PREFERENCE`, `AUTO_STEP`, `AUTO_ACK_REPLAY`, 현재 working tree의 `AUTO_TAKEOVER`. 그 외/복수 key/paid receipt는 Transact. | 보존 모델에서 single-key Transact의 2× multiplier를 제거한다. implementation record §4는 4000B 이하 allowlisted commit을 Set 2→1 모델로 기록한다. | multi-domain 경제/paid receipt/실제 handoff는 allowlist 밖에서 Transact를 유지한다. complete ACK/generation/uncertain blocking/UoW rollback은 동일 coordinator path를 사용한다. | native partial/timeout semantics와 실제 billing 미확인. 기존 `storage_credit_integration_regression.py`가 allowlist와 multi/paid Transact 경계를 다룬다고 README에 기록돼 있으나 이번 작업에서 미실행. |
| **O07** | 공유 read 합류/캐시 + UTC 기준 정산, stale 권위 fallback 금지 | **ADOPTED_SCOPED** | `PersonalMailDeliveryLogic.mlua:38-90`은 5초 조회 합치기, 30초 빈 큐 재확인, throttle은 `ElapsedSeconds`, 실제 due는 `_UtcSchedulePolicyLogic:NowUtcMs()`로 분리한다. `SharedStorageLogic.mlua:65-103`의 LastKnownGood는 실패 시 `stale=true`로만 반환한다. Personal mail `Ingest`는 stale state를 지급 권위로 사용하지 않고 실패한다. | 빈 queue polling 감소, 반복 UI refresh/hint read 합치기, UTC 교정이 read ceiling을 우회하거나 정지시키는 문제 제거. implementation record §4는 60초 예에서 반복 조회 12→2의 host-port 결과를 기록한다. | stale fallback을 authority success로 승격하지 않고, 예약/만료/지급 시각은 server UTC, read cadence는 monotonic elapsed time으로 분리한다. mailbox local commit 후 shared ACK 실패는 이미 지급된 상태를 rollback하지 않는다. | 실제 cross-instance hint 전달/유실, native stale/timeout, 시설·시장 전체 장기 시간축 운영 검증 미확인. 기존 test 이름: `personal_mail_ack_regression.py`, `market_outbox_credit_regression.py`, `utc_settlement_credit_regression.py`. 이번 작업에서 미실행. |
| **O08** | 복잡한 delta/patch-chain 저장 | **RESEARCH_CLOSED_NOT_ADOPTED** | persistence layer에 새 delta-chain codec/writer가 없다. 게임 도메인의 `*Delta*` 이름은 전투/표현용 상태 변화이며 O08 저장 포맷 채택 근거가 아니다. | 반복 whole-value 저장을 줄일 가능성은 있으나 현재 실제 native 전체-cycle 측정으로 필요한 이득이 확인되지 않았다. | chain 순서/누락/compact/reconnect/rollback/GC 오류면 복원 위험과 운영 복잡도가 커진다. | 실제 population에서 benefit threshold가 없고 native failure/repair 비용도 미측정. 현 단계 미도입 유지. |
| **O09** | 독립 계정 session fence | **NOT_ADOPTED_PLATFORM_OWNED — 사용자 결정으로 재구현하지 않음** | `PersistenceSessionOwnershipLogic`는 retired 호환 빈 타입이다. durable lease 및 instance-local owner/token 표가 없고 MSW session admission/UserLeave 계약을 사용한다. coordinator queue/Closing/RequestReady/WriteInProgress는 게임 업무 순서만 관리한다. | 과거 6회 lease 비용·중간 local-admission probe를 현행 비용에 더하지 않는다. 제거는 별도 사용자 결정이며 partial-spill 절감으로 합산하지 않는다. | 동기 `OnUserLeave→FlushOnLeave`, 필수 로드/검증 완료 전 쓰기 금지, uncertain 후 후속 save 차단, 재화 원자성과 공유 게임 데이터 CAS를 유지한다. | 플랫폼 내부 강제 종료/네트워크 분할/fencing 재현은 일률적인 출시 필수조건이 아니다. N07은 정상 게임 저장/재접속 사용 경로를 검증하며, 내부 소유권은 MSW 책임으로 남긴다. |
| **O10** | 안전한 임시 checkpoint 수명/GC | **READ_ONLY_ONLY + known-owner cleanup만 ADOPTED** | 제품은 확정 owner 교체/terminal cleanup 후 알려진 old reference만 삭제한다. 별도 `credit_checkpoint_inventory.py:343-364`는 `mode=OFFLINE_REVIEW_ONLY`, `deletionAuthorized=false`, `nativeIoExecuted=false`; prepared/uncertain/read pins을 root로 보호한다. | 참조되지 않은 후보를 오프라인에서 좁혀 정리 backlog를 계측할 수 있다. | incomplete export/active writer/error가 있으면 candidate를 내지 않고, age/absence만으로 deletion authority를 만들지 않는다. | generic orphan auto-delete는 미채택. native late write/read 종료, complete root inventory, `BatchDelete 1000002` mixed semantics, 실제 deletion cost/권한 미확인. |
| **O11** | world-wide credit budget controller / 추가 입장 controller | **RESEARCH_CLOSED_NOT_ADOPTED / LAST-RESORT ONLY** | 정상 요청을 credit 숫자에 맞추기 위해 늦추는 world controller는 제품 persistence path에 도입하지 않았다. `credit_capacity_scenario.py`는 offline scenario 계산기일 뿐 runtime controller가 아니다. | 부하가 실제 한도를 넘는 경우 admission/backpressure가 이론상 peak를 제한할 수 있다. | 현재는 정상 UX/입장/행동 간격을 인위적으로 늦추지 않는 사용자 요구를 우선 유지한다. | 실제 target N·activity mix·native group budget 측정으로 구조 최적화 후에도 부족하다는 근거가 없음. 따라서 추가 입장 controller 도입 근거 없음. |

## 4. P4 현재 제품 대조

v2 implementation record에서 P4는 탐험 저장 최적화 단계다. 현재 source와 대조하면 P4의 **제품에 들어간 부분**과 연구 후보를 다음처럼 구분한다.

- `ACTIVE_RUN_TEXT_KEYS_4`는 현재 `PersistenceDomainData.csv`의 ActiveRun codec이며 `EnableActiveRunV4Writes=true`다. v2/v3 reader와 reader-first writer fallback은 `PersistencePayloadCodecLogic`에 남아 있다. 즉 O03의 **기존 v4 alias codec은 제품 기능**이다.
- replay immutable segment와 마지막 전투 body binding은 `ReplaySegmentsEnabled=true`, `ReplayBodyReuseEnabled=true`이므로 **O05는 제품 기능**이다.
- dispatch frozen/static external reference 후보는 `credit_live_payload_candidate_probe.py`에서 측정만 했고 `productChanged=false`; **O02는 제품 기능이 아니다**.
- owned inline은 reader/validation/overflow 호환이 들어갔지만 `InlineSessionWritesEnabled=false`; **O04는 제품 일반 writer가 아니다**.
- LZSS 두 후보는 기존 v4 alias codec과 별개의 후속 표현 연구이며 제품에 넣지 않는다.

초기 읽기 전용 작성자는 위 test 이름만 확인했다. 이후 prime은 `live_inline_checkpoint_credit_regression.py`를 실제 재실행해 31개 통과를 확인했다. 재개 실행의 원문은 `Docs/Operations/ReviewEvidence/2026-09-20/db-credit-v3-resume3/inline_regression.log`, 명령·종료 코드·로그 해시는 같은 폴더의 `inline_regression_result.json`이다. 나머지 관련 검사의 과거 PASS를 현재 전체 검증으로 승격하지 않는다.

## 5. reader-first와 현재 기본 flags

현재 source 기본값은 다음과 같다.

| flag | 현재 기본값 | 결정 의미 |
|---|---:|---|
| `PersistencePayloadCodecLogic.EnableActiveRunV4Writes` | `true` | v4 alias writer 활성. 필요 시 reader를 유지한 채 previous v3 writer로 내릴 수 있다. |
| `PersistencePayloadCodecLogic.EnableActiveRunV5Writes` | **`false`** | Resume5 신규 reader-first 후보. public descriptor v4 유지, v5 저장값 reader는 항상 제공하며 운영 writer 활성화는 하지 않았다. |
| `LiveAutoExplorationApplicationLogic.ReplaySegmentsEnabled` | `true` | O05 segmented replay writer 활성. |
| `LiveAutoExplorationApplicationLogic.ReplayBodyReuseEnabled` | `true` | O05 exact last-replay body reuse 활성. |
| `LiveAutoExplorationApplicationLogic.InlineSessionWritesEnabled` | **`false`** | O04 일반 owned-inline writer 미활성. reader/overflow 호환과 별개다. |

reader-first는 “새 reader를 먼저 배포한 뒤 writer를 켠다”는 배포 전략이다. 현재 v4/segment flags가 source에서 true라고 해서 실제 운영 mixed-version 배포 안전성이 확인됐다는 뜻은 아니다. O04는 이보다 더 보수적으로 writer 자체가 기본 false다.

## 6. 이득 숫자의 사용 범위

현재 결정에서 인용한 절감 수치는 `DB_Credit_Optimization_Implementation.md`와 기존 host probes의 **동일 입력 비교**다. 다음을 의미하지 않는다.

- 실제 MSW native 과금 잔액 측정.
- 목표 동접 N에서 안정권 달성.
- 모든 계정 크기/전투 길이에서 같은 절감률.
- 클라이언트 UX/렌더 p95 개선.
- 다중 서버 late-write 안전 보장.

O05 큰 session처럼 확실한 host benefit이 있는 후보도 작은 입력에서는 이득이 없을 수 있다. O02처럼 저장 bytes는 줄어도 cold Get·수명·GC 비용을 추가하는 후보는 whole-cycle 근거가 없으면 채택하지 않는다. O11처럼 정상 행동을 늦추어 숫자를 맞추는 방법은 구조적 최적화가 부족하다는 실제 native 근거가 생기기 전에는 사용하지 않는다.

## 7. 안전·UX 판정 경계

현재 채택 결정은 다음 조건을 유지한다.

- 보상, inventory, receipt, run/job ID, RNG, replay, 선택 결과를 비용 절감을 위해 생략하지 않는다.
- 저장 성공 전에 결과를 확정 공개하는 경로를 새로 만들지 않는다.
- multi-domain 경제/paid operation은 single-key Batch 후보에 포함하지 않는다.
- stale shared cache는 지급/정산 authority로 승격하지 않는다.
- timeout/불확실 owner commit에서 candidate를 추측 삭제하지 않는다.
- frozen/static 복원은 최신 CSV를 다시 계산해 역사 상태를 재생성하는 방식으로 바꾸지 않는다.
- generic GC는 read-only candidate discovery까지만 허용하며 `deletionAuthorized=false`를 유지한다.
- 실제 목표 부하가 부족하다는 native 근거 없이 정상 플레이/입장 속도를 늦추는 controller를 추가하지 않는다.

이 조건들이 **코드 의도/호스트 경계에서 유지된다**는 것과 사용자가 요구한 운영 안정권·UX·보안 목표가 최종 달성됐다는 것은 다른 판정이다. 후자는 N01~N12 native 관문과 실제 부하 자료가 필요하다.

## 8. 현재 미확인 / 다음 native 관문에 남기는 항목

1. **O04:** partial-spill의 현행 단독 저장 회귀 31개가 통과했지만 일반 inline writer는 false. 최종 current-input catalog와 native final JSON bytes, partial/timeout/1000005, cold recovery, GC를 확인한 뒤 activation 여부를 다시 결정한다.
2. **O09:** 사용자 결정으로 자체 계정 fencing은 미채택이며 MSW 책임이다. N07에서 동기 UserLeave→정상 재접속 API 사용을 확인하되, 플랫폼 내부 fencing 재현을 새 필수 블로커로 두지 않는다.
3. **O10:** candidate inventory는 삭제 권한이 없다. live roots, uncertain writes, late native completion과 Delete semantics가 확인되기 전 자동 삭제하지 않는다.
4. **O02/O08/O11:** 현재 실제 whole-cycle/native 측정이 제품 복잡도·추가 Get·UX 비용을 정당화하지 못하므로 미채택 상태를 유지한다.
5. **전체:** archived credit model과 host probes로 운영 안정권 PASS를 만들지 않는다.

## 9. 현재 근거 파일

제품 source:

- `RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua`
- `RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv`
- `RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv`
- `RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua`
- `RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua`
- `RootDesk/MyDesk/Shared/Storage/ExplorationCheckpointStorageLogic.mlua`
- `RootDesk/MyDesk/Shared/Storage/SharedStorageLogic.mlua`
- `RootDesk/MyDesk/Mail/Application/PersonalMailDeliveryLogic.mlua`
- `RootDesk/MyDesk/Shared/Persistence/PersistenceSessionOwnershipLogic.mlua`

결정/측정 기록:

- `Docs/Operations/Reviews/2026-09-19/DB_Credit_Optimization_Implementation.md`
- `Docs/Operations/Reviews/2026-09-20/DB_Credit_v3_Platform_Contract_Ledger.md`
- `tools/msw/probes/credit_live_payload_candidate_probe.py`
- `tools/msw/probes/credit_checkpoint_inventory.py`
- `tools/msw/probes/credit_capacity_scenario.py`
- `tools/msw/tests/README.md`

이 문서는 candidate 결정 상태를 동결하는 기록이다. 새 native 반례나 실제 전체-cycle 부하 근거가 생기면 해당 O-row의 미확인 항목을 먼저 갱신하고, 안전/UX 목표를 약화해 기존 결정을 맞추지 않는다.
