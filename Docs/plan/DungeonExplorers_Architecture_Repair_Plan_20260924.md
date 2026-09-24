# DungeonExplorers 구조 경계 복구 상세 계획서

**작성일:** 2026-09-24  
**문서 상태:** 실행 인계 중. 아래 진행 기록은 2026-09-24의 격리 작업 사본에서 한 시도이며, 원본 작업 폴더에 제품 코드를 합류하거나 배포한 결과가 아니다.  
**대상:** 최근 리뷰의 ① 자동탐험 저장 경계 ② 운영자 UI 상태 소유권 ③ 변이 던전 데이터 경계 ④ 전투 효과 순환 의존.  
**최우선 제약:** 현재 진행 중인 DB 크레딧 최적화를 보존하고 추가 절감을 계속한다. 구조 개선의 성공과 크레딧 한도 충족의 성공을 별도로 판정한다.

---

## 2026-09-24 진행 기록과 다음 구현자 인계

이 절은 아래 0~8절의 인수 조건을 완화하지 않는다. 사용자가 다른 에이전트에게 구현을 이어 맡기기로 하여 현재 작업을 여기서 중단했다. **원본 `C:/DungeonExplorers`에는 이 인계 문서만 수정하며, 아래 1-R1 코드는 합류하지 않았다.** Git 커밋·push·배포·실계정 쓰기도 하지 않았다.

| 항목 | 현재까지 확인한 사실 | 판정 |
|---|---|---|
| 기준 소스 | HEAD `0bfbc92cf87887bb3021791be5ac7f041fdb0d19`; 시작 당시 미커밋/신규 파일의 SHA-256·dirty diff를 시스템 임시 폴더에 보관했다. 다른 세션이 `DungeonExplorers_Live_Content_Extensibility_Implementation_Plan_20260923.md`를 구현 중이며, 기준 측정 도중 `dungeon_catalog_extension_regression.py`가 바뀌었다. | **C0 미완료**. 합류 시 최신 소스로 새 지문 필요 |
| 변경 전 회귀 관측 | `exploration_buffered_checkpoint_regression.py` 12/12, `exploration_journal_checkpoint_regression.py` 14/14, `account_layout_lifecycle_regression.py` 5/5 통과. `live_inline_checkpoint_credit_regression.py`는 35개 중 7개 ERROR, `takeover_cancel_regression.py`는 4개 시험에서 16개 하위 ERROR를 관측했다. 실행 중 소스 변경 가능성이 있으므로 동결 기준 결과로 승격하지 않는다. | 기존 실패의 원인 분류·동결 재실행 필요 |
| 비용 기준 | `credit_journal_lifecycle_probe.py`가 `SOURCE_CHANGED`로 중단됐다. 출력에 Set 89 등 관측값이 포함되어도 입력이 바뀌었으므로 기준 크레딧으로 사용하지 않는다. | **R/O/L 비용 판정 없음** |
| 격리 1-R1 시도 | 별도 worktree에 `ExplorationCheckpointCodecLogic.mlua`를 추가하고, 기존 App/Storage/Journal의 순수 검증·참조 helper를 그쪽으로 내린 뒤 기존 공개 메서드는 하향 위임하게 했다. `PendingJobComponent`의 inline/journal 검증 호출도 Codec으로 바꾸고 역할 등록 및 호스트 fixture 로드를 보탰다. 원본 폴더의 `.mlua`·테스트·역할표에는 적용하지 않았다. | **시도 중, 미합류·미검증** |
| 격리 시도 회귀 | buffered 12/12, journal 14/14 통과. inline 시험은 35개 중 8개 ERROR였다. 변경 전의 7개 ERROR와 정확한 델타를 인정하려면 동일 동결 입력으로 재실행해야 한다. 추가 1건은 기존 시험이 `LiveAutoExplorationApplicationLogic.DecodeInlineCheckpoint`를 monkeypatch하는데 새 `PendingJobComponent` 호출은 Codec으로 향해 계측 대상이 달라진 사례로 보인다. | 시험 계측 갱신 후 재검증 필요 |
| 나머지 범위 | 1-R2~R5, 1-O, 1-L, 문제 2·3·4, Maker Refresh/Play/로그, 통합 문서 갱신은 진행하지 않았다. | 전부 미완료 |

격리 사본은 `C:/Users/k05n1/AppData/Local/Temp/de-arch-worktree-df22e6aa62aa453c88a30f79b0c4758a`(1-R1 후보)와 `C:/Users/k05n1/AppData/Local/Temp/de-arch-pre-r1-e875389ce52d4c24a7ab022868a55315`(동일 사본에서 1-R1 파일만 원복한 비교용)에 있다. 전체 복사 당시 변경 중인 파일은 없었고, 복사한 76개 파일의 해시 원장은 첫 사본 옆의 `-source-manifest.json`이다. 시작 시점 dirty diff와 해시 목록은 `C:/Users/k05n1/AppData/Local/Temp/de-arch-baseline-45ecc6770a0d429f8a4596365909dc38`에 있다. 이 경로들은 **임시 보조 자료**이므로 다음 구현자는 존재·해시를 확인하고, 사라졌다면 최신 원본에서 다시 동결해야 한다. 후보를 원본에 통째로 복사하거나 임시 사본을 새 기준으로 가정하지 않는다.

1-R1을 계속할 때의 구체 순서는 다음과 같다.

1. 두 격리 사본의 차이를 **1-R1 대상 파일만** 검토한다. 후보 Codec에는 `SameTableValue`, `FixedRunFields`, `CollectReferenceKeys`, `ValidateFixedRunReference`, `DenseRecordRows`, `RunRecordReferences`, `ValidateRunRecordManifest`, `IsInlineCheckpoint`, `DecodeInlineCheckpoint`, `ReplayReferences`, `IsJournalReference`, `ValidateJournalReference`를 한 구현으로 모았다. 기존 공개 메서드의 위임 wrapper는 호출자 전환 중 호환에만 쓴다. 최종 단계에서 사용처가 0인 wrapper만 제거한다.
2. 다음 구현자가 먼저 `live_inline_checkpoint_credit_regression.py`의 **기존 계측 의도**를 확인한다. `test_positive_validation_cache_is_exact_bounded_and_not_authority_for_changed_inputs`는 Application의 decode를 바꿔 호출 횟수를 센다. 새 경계에서는 Codec의 decode를 계측하도록 바꾸되, 기대 횟수와 `kind/body/jobId` 재검증·불변 문자열 witness의 의미를 그대로 유지한다. 신규 Codec을 직접 쓰는 다른 호스트 하네스도 실제 소스를 명시적으로 로드해야 한다. 나머지 7개 기존 오류는 저장 payload의 `jobs`가 nil이 되는 원인을 별도로 분류한다.
3. 비교용/후보 사본을 각각 한 번씩 **서로 간섭 없이** 실행해 동일 입력, 플래그, source-timed 옵션의 `credit_journal_lifecycle_probe.py --output <각각 다른 임시 JSON>` 결과를 얻는다. `--legacy`와 `--step-wait-ms` 연장은 쓰지 않는다. 각 측정에서 `SOURCE_CHANGED`가 없어야 하며, 단계별 Get/Set/Delete/ListSorted, 최종 물리 값 UTF-8 바이트, 최대 이동 60초를 비교한다. R 단계에서 하나라도 증가하면 그 단계의 코드를 합류하지 않는다. 호스트 추정값을 Maker/게시 네이티브 청구 검증이라고 부르지 않는다.
4. 현재 원본의 다음 네 파일이 1-R1 출발 시점과 같은지 먼저 확인한다. `LiveAutoExplorationApplicationLogic.mlua` SHA-256 `896642279237F492590E0291E29AF9BBE16C9894EA8F196ABDF7108A92E2CF0C`, `PendingJobComponent.mlua` `86E36132E0E163244AE2DB57443BE34EB17C8C841F139E1BF743A6B7984336D5`, `ExplorationCheckpointStorageLogic.mlua` `8AC9544BD20774917B3269B81086E88FD81A35DB16A8C58E525C17B59CB0CD80`, `ExplorationJournalStorageLogic.mlua` `FDB1842A97EB63116986048128D9F3400A9AB29179C95EC03C1F32AB5A01D9FF`. 하나라도 다르면 `SOURCE_CHANGED`로 보고 최신 구현과 수동 합류한다. `.codeblock`은 복사·편집하지 않고 Maker Refresh에 맡긴다.
5. 합류 후에만 Stop→Refresh→build/normal 로그→Play→대표 저장 경로를 확인한다. 실제 owner ACK 이후의 cache 확정, 불확실한 제출 뒤 body 보존, 30초 체크포인트/중요 업무 즉시 저장, 기존 reader의 round-trip을 확인한다. 그다음 1-R2~R5를 저장 준비·캐시 소유·출발/정산 역참조의 순서로 진행한다. 다른 세션의 콘텐츠 확장 작업과 겹치는 문제 3은 그 세션의 최신 생성기·카탈로그 계약을 먼저 합류하고 진행한다.

**DB 크레딧 보호를 위한 추가 구현 기준:** 1-R1은 검증 코드 이동만으로 native I/O와 writer 선택이 달라지지 않아야 한다. 1-R2 이후 표현 후보 비교는 업무 초안·영수증·세대를 한 번만 만들고 기존 `PersistencePayloadCodecLogic` 및 `PersistenceAccountLayoutLogic.Prepare`로 **최종 물리 owner 값**을 산출한 뒤 무I/O로 비교한다. 선택하지 않은 후보의 body를 시험 쓰지 않으며, 선택된 준비 bytes를 owner 제출에서 재사용한다. 기존 확정 raw 이외의 live 값을 묶음의 미선택 도메인에 끼워 넣지 않는다. 비용이 줄지 않는 O 후보는 채택하지 않고 기각 원장만 남긴다.

---

## 0. 결론과 실행 원칙

이 작업은 전면 재작성이나 클래스 수 늘리기가 아니다. 기능과 실패 계약을 유지한 채 실제로 얽힌 책임을 제자리로 옮기는 작업이다. 특히 1번은 다음 세 가지 관문을 통과해야 한다.

| 관문 | 목적 | 합격 조건 |
|---|---|---|
| R — 구조 복구 | 상위 Application을 알아야 하는 저장·상태 컴포넌트의 역의존 제거 | 동일 입력의 논리 결과·저장 순서·기존 비용이 유지되고, 지정한 역참조가 없어짐 |
| O — 추가 최적화 | 현재 최적화된 저장 경로보다 실제 비용 감소 | 최종 인코딩된 물리 값과 전체 작업 주기로 절감 확인. 기능·보존·속도·안전성을 희생하지 않음 |
| L — 운영 한도 검증 | 실제 실행 조건에서 크레딧 부족 여부 확인 | 함수군별 사용량·이동 60초 피크·실제 동시 실행 부하를 현재 공식 한도와 대조해 충족 |

**R을 통과해도 O·L이 미충족이면 “DB 크레딧 문제 해결”로 보고하지 않는다.** 반대로 O 실험이 아직 진행 중이라는 이유로 안전하게 완료된 R 경계 복구를 무조건 폐기하지도 않는다. 각 결과와 남은 조건을 분리한다.

### 0.1 이번 작업에서 바꾸지 않을 것

- 자동탐험 배속·행동량·보상·경험치·장비·스킬·부상·난수 소비·수동 인계·전투 ACK 계약을 바꾸지 않는다.
- 승인되어 현재 적용된 30초 체크포인트와 중요 업무 즉시 저장을 보존한다. 체크포인트 간격을 늘리거나 사용자에게 기다림·재접속을 추가해 비용을 낮춘 것처럼 만들지 않는다.
- 기록·리플레이·운영 감사·영수증을 버리거나 보존 기간을 줄이지 않는다. 영수증 수와 저장 키 수 감소를 혼동하지 않는다.
- 이미 진행 중인 계정 물리 묶음, 저널, 압축, 정산 최적화를 이전 HEAD로 되돌리지 않는다.
- UI 외형을 리디자인하지 않는다. 전투 Presenter는 파일이 크다는 이유로 추가 분리하지 않는다.
- 계정 세션 lease/TTL, 자체 접속 소유권, 분산 잠금·강제 인계를 추가하지 않는다. 기존 업무 직렬화와 불확실한 저장 후 차단은 유지한다.
- 현재 감사기의 예산·역할 허용표를 완화하거나 역할 이름만 바꿔 통과시키지 않는다.
- Git 커밋·push·배포·실계정 데이터 변경은 이 계획서 작성에 포함되지 않는다.

### 0.2 현재 기준과 변경 충돌 처리

확인한 HEAD는 `0bfbc92cf87887bb3021791be5ac7f041fdb0d19`다. 그러나 워킹 트리에 저널 연결, `PersistenceAccountLayoutLogic`, PendingJobs 압축, 카탈로그·운영 도구 후속 수정 등이 있으므로 **HEAD 해시만으로 현재 구현을 식별할 수 없다.**

구현 시작 시 `HEAD + 대상 파일 실제 바이트 해시 + dirty diff + 필요한 untracked 파일 + 데이터/플래그/하네스 버전`을 하나의 비교 기준으로 고정한다. 기존 미커밋 파일을 stash/reset/checkout으로 치우지 않는다. 동시에 같은 파일이 바뀌면 해당 단계의 비교 증거를 `SOURCE_CHANGED`로 무효화하고 최신 결과를 합친 뒤 다시 측정한다. 과거 보고서를 최신 소스에서 재실행한 결과로 재사용하지 않는다.

본 문서의 파일·메서드는 계획 작성 시 확인한 코드 기준이다. **“신규 제안”으로 표시한 이름은 아직 존재하는 API가 아니다.** 구현 시 동등한 기존 소유자가 확인되면 그 소유자를 재사용하되, 아래 책임·의존 방향·완료 조건은 유지한다.

---

## 1. 전체 실행 순서와 변경 단위

| 순서 | 작업 단위 | 선행 조건 | 산출물/종료 조건 |
|---|---|---|---|
| 0 | 기준 고정 및 기존 실패 분류 | 현재 dirty 최적화 포함 | 소스 지문, 비용 원장, 구조 위반 목록, 기존 테스트 결과 |
| 1 | 1-R1: 체크포인트 순수 검증·표현 경계 추출 | 기준 고정 | 기존 형식 왕복 및 신규 역참조 금지 검사 |
| 2 | 1-R2: 저장 준비·캐시·확정 책임 분리 | 1-R1 | 비용 비증가, 불확실한 owner 저장/복원 검증 |
| 3 | 1-O: 실제 물리 비용 기준의 추가 절감 | 1-R2 또는 별도 격리 실험 | 채택/기각 근거, 현재 최적화 대비 절감 원장 |
| 4 | 2: 운영자 UI 상태 소유권 복구 | 서버 운영 계약 유지 | 계정 조회부터 업무별 단계 전환까지 단일 소유권 |
| 5 | 3: 변이 데이터 이관 | 생성기·현행 카탈로그 계약 고정 | 데이터만 추가하는 확장 시험 및 기존 입력 동일성 |
| 6 | 4: 전투 공통 연산/스킬 연결 정리 | 전투 기준 스냅샷 고정 | 직접·파생 타격 구별, 호출 그래프 및 결정론 동등성 |
| 7 | 최종 통합 + 1-L 재측정 | 선택한 모든 변경 합류 | 최신 최종 소스로 구조·기능·비용을 다시 판정 |

2·3의 독립 작업은 1번의 크레딧 실험을 중단시키지 않도록 별도 작업 사본에서 진행할 수 있다. 다만 `class_roles.csv`, `support_contracts.csv`, `test_catalog.json`, 공용 하네스·생성기, `ProjectReadinessLogic`, 문서 통합은 한 담당자가 순차 반영한다. 전투·콘텐츠 변경은 탐험 결과와 저장 바이트에 영향을 줄 수 있으므로 최종 합류 뒤 크레딧 증거를 다시 만든다.

각 변경 단위는 **변경 전 재현/기준 → 최소 수정 → 해당 범위 검증 → 비용·호출 경계 대조 → 문서 갱신**으로 닫는다. 한 단계에 저장 형식 변경, 게임 규칙 변경, API 개명, UI 리디자인을 함께 넣지 않는다.

---

## 2. 문제 1 — 자동탐험 저장 경계 복구와 추가 크레딧 절감

### 2.1 현재 구현에서 반드시 이어받을 최적화

다음은 계획 작성 때 읽은 소스와 기존 보고서의 현재 계약이다. 이 항목을 제거하는 리팩터링은 채택하지 않는다.

| 기존 소유자 | 보존할 계약 |
|---|---|
| `PlayerSaveCoordinatorComponent` | 일반 진행은 30초 주기/퇴장 저장, 경제 업무에는 dirty 탐험 상태 동봉, 중요 업무는 즉시 저장 |
| `ExplorationJournalStorageLogic` / `ExplorationJournalCodecLogic` | 신규 자동탐험 `LIVE_JOURNAL_V1`, 확정 값의 차분·사전 재사용, 재시뮬레이션 없는 복원 |
| 기존 checkpoint/inline reader | 물리 참조, `LIVE_INLINE_V1/V2/V3`, fixed run, record manifest, segmented replay 읽기 유지 |
| `AutoSnapshotRetentionLogic` | 완료 상세는 독립 archive 후보와 비교하여 선택. live journal을 지워도 보존 상세 유지 |
| `PersistenceAccountLayoutLogic` | PlayerCore+Resources, QuestProgress+AchievementProgress+GameplayFactOutbox의 물리 묶음. 논리 도메인 13개 유지 |
| `PersistencePayloadCodecLogic` | PendingJobs 포함 기존 domain별 packed writer/reader. 실제 크레딧 구간이 낮아질 때 압축 선택 |
| `PersistenceUnitOfWorkLogic` 및 저장 조정자 | 소유 대상·세대 확인, 참여 도메인의 원자성, 영수증과 실제 효과의 동시 확정, 실패 복원 |

기존 `Credit_Account_Storage_Implementation.md`에 기록된 동일 BOSS 호스트 사례는 dispatch 15 + 진행 18 + 정산 28 + ACK 4 = **주기당 Set 65**다. 직전 저널 단계는 73이었다. **진행 구간 자체는 여전히 Set 18/78초, 약 13.85/분, 최대 이동 60초 Set 18**로 기록돼 있다. 이 수치는 본 계획 작성 중 새로 측정한 값이 아니다.

78초는 해당 호스트 모델의 진행 시간이며 출발·정산·전체 실제 사용자 시간이 아니다. 따라서 `65 ÷ 78초`를 실서비스 전체 주기의 분당 비용으로 사용하지 않는다. 완료 리플레이의 로컬 배속 재생 비용 0도 진행 중 자동탐험 ×4 비용 0을 뜻하지 않는다.

**실행 결정:** 구조부터 예쁘게 고치고 크레딧을 나중에 보는 순서를 쓰지 않는다. 현재 비용 측정을 유지한 상태에서 비용 비증가형 경계 복구를 진행하고, 절감 효과가 확인된 후보만 순차 채택한다.

### 2.2 현재 혼합된 책임과 이동 대상

아래 경로는 `RootDesk/MyDesk/` 기준이다.

| 현재 파일·메서드 | 최종 책임/조치 |
|---|---|
| `Exploration/Application/LiveAutoExplorationApplicationLogic.Initialize` | 기존 Application의 출발 조정 책임만 유지. 순수 session 생성과 저장 표현 선택 분리 |
| 같은 파일 `Advance`, `Execute`, `TakeOver`, `RecoverDeferredCargo` | Application에 남김. 명령·전이·UoW·실패 응답의 책임 |
| 같은 파일 `IsInlineCheckpoint`, `DecodeInlineCheckpoint`, `ReplayReferences` | 신규 제안 `ExplorationCheckpointCodecLogic`으로 순수 검증·형식 조회 이동 |
| 같은 파일 `PrepareSession`, `WritePreparedSession`, `SaveSessionForJob`, `SaveJournalSession`, 저장 관련 `LoadSession`, `LoadSegmentedReplays`, `DeleteSession`, `DeleteSupersededReplays` | 신규 제안 `LiveExplorationCheckpointStorageLogic` 및 기존 저널/청크 writer로 이동. 게임 진행 금지 |
| 같은 파일 `PendingBattle`, `MaterializeDeferredCargo`, `MaterializeTakeoverProgression`, `ValidateDeferredCargoPlunderHistory` | 저장 경계가 아니라 순수 session/전리품 처리. 기존 `AutoExplorationSimulationLogic`·`ManualProgressionCargoSupportLogic` 중 실제 책임에 맞는 곳으로 이동 |
| `Exploration/State/PendingJobComponent.PrepareInlineCheckpointsForPersistence`, `PrepareSettledInline`, `PrepareInlineOverflow` | 컴포넌트는 자기 payload/캐시의 입출력만 소유. 표현 후보 생성·저장 판단은 하위 저장 경계에 위임 |
| 같은 파일 `ValidateInlineCheckpoint`, `ValidatePayload` | 하위 Codec만 호출. Application 호출 및 네이티브 I/O 금지 |
| 같은 파일 `ConfirmBufferedCheckpoints`, `DiscardInlinePreparation` | 자기 상태 확정/복원 담당. 실제 body 정리는 확인된 준비 결과를 하위 Storage에 전달 |
| `Shared/Storage/ExplorationCheckpointStorageLogic`의 순수 reference/manifest 검증 | 신규 Codec으로 단일화. Storage 쪽 공개 함수가 당분간 필요하면 하향 위임만 유지 |
| `Shared/Storage/ExplorationJournalStorageLogic`의 PendingJob 직접 조회·`_T` 수정 | 제거. caller가 주는 제한된 표현 context를 읽고 새 context를 반환 |

검증 함수를 “Codec”으로 옮긴 뒤 다시 Storage의 순수 helper를 호출하게 만들지 않는다. `CollectReferenceKeys`, `ValidateFixedRunReference`, `ValidateRunRecordManifest`, `DenseRecordRows` 등 그 검증에 필요한 의존 묶음도 같이 내린다. 중복 구현을 두지 않는다.

### 2.3 목표 호출 구조

```text
기존 인증된 Bridge / 출발·정산 Application
  ├─ LiveAutoExplorationApplicationLogic: 명령·전이·UoW
  │    ├─ 기존 simulation/cargo domain: 게임 상태 계산
  │    ├─ PendingJobComponent: 논리 payload와 계정별 메모리 소유
  │    └─ LiveExplorationCheckpointStorageLogic [신규 제안]
  │          ├─ ExplorationCheckpointCodecLogic [신규 제안, 순수]
  │          ├─ 기존 Journal / Checkpoint Storage
  │          └─ 기존 PayloadCodec / 물리 Layout의 무부수효과 준비 경로
  └─ PlayerSaveCoordinatorComponent
       ├─ PendingJobComponent의 제한된 준비/확정 API
       ├─ 기존 AccountLayout + 경제/운영 영수증
       └─ owner 값 네이티브 제출·ACK·세대 확인의 단일 소유자
```

Storage는 자동탐험 `Execute/Advance/TakeOver`를 호출하지 않는다. Storage가 `PendingJobComponent` 전체를 보관하거나 `owner:GetComponent("script.PendingJobComponent")`로 상태를 획득하지 않는다. Entity/계정 식별자를 받는 경우에도 기존 I/O 주소 확인에만 사용한다. 캐시와 게임 객체를 섞어 넘기지 않는다.

### 2.4 신규 제안 API와 메모리 소유권

다음 계약명은 구현할 제안이며 저장 스키마가 아니다.

| 제안 소유자/API | 입력 | 출력·책임 |
|---|---|---|
| Codec `ValidateReference(reference, jobId)` | 분리된 참조 DTO | 순수 검증 결과. 조회·수정·새 GUID 생성 없음 |
| Codec `DecodeInline(reference, jobId)` | 기존 raw codec 문자열 | 검증된 논리 본문 또는 기존 실패 코드. 캐시 게시 없음 |
| Storage `PrepareWrite(accountScope, session, oldReference, representationContext, ownerEncodingContext)` | 한 요청의 확정 입력/초안 | 새 참조·새 불변 본문·다음 context·폐기 가능 후보 목록. owner 제출 없음 |
| Storage `Load(accountScope, reference, representationContext)` | 전체 참조 지문과 선택적 일치 캐시 | 완전히 검증된 분리 session + 표현 context. 부분 결과 게시 금지 |
| Storage `ReleaseSuperseded(accountScope, confirmedPlan)` | owner 확정 증거와 이전/현재 참조 | 참조 차집합만 삭제. 새 권위 판단/게임 계산 없음 |
| PendingJob `GetCheckpointReadContext(jobId, reference)` | job와 전체 참조 | 그 job에 한정된 읽기 context. 전체 `_T`/전체 컴포넌트 반환 금지 |
| PendingJob `StageCheckpointResult(plan)` | 준비 결과 | 이번 제출 후보만 staging. 확정 캐시를 덮어쓰지 않음 |
| PendingJob `ConfirmCheckpointResult(plan, logicalAck, generation)` | 실제 owner ACK와 세대 | 같은 준비·같은 논리 세대일 때만 확정 캐시로 승격 |
| PendingJob `DiscardCheckpointResult(plan, submissionState)` | 미제출/불확실 여부 | 미제출이면 자신의 초안·자신의 신규 body만 복원/정리. 불확실하면 보존 |

**메모리 계획의 필수 필드:** `jobId`, 이전 전체 reference identity, 준비 전 payload identity/세대, 준비 후 payload identity, `createdReferences`, `retainedReferences`, `nextReference`, `nextRepresentationContext`, owner 제출 상태. 자료는 기존 한 계정의 실행/저장 수명에만 존재한다. 별도 DB 키·주기 저장·전역 계정 캐시·세션 fence가 아니다.

캐시는 다음 세 종류를 구분한다.

1. **현재 진행 메모리:** 아직 주기 저장되지 않은 정상 게임 진행. 일반 ReplaceData 때 통째로 비우지 않는다.
2. **마지막 owner 확정 표현 context:** 저장된 reference와 정확히 대응하는 사전·기준 상태. cold read 없이 재사용한다.
3. **이번 저장의 준비 context:** body는 써졌어도 owner가 미확정인 후보. owner가 확정되기 전 2번으로 승격하지 않는다.

`RestorePayload` 하나에 무조건 “모든 cache 삭제”를 추가하지 않는다. hydrate/rollback/정상 payload 갱신/owner ACK를 구별하여 마지막 확정본과 미저장 진행을 보존한다. 캐시 이중화가 필요한 순간에도 완전 session·사전을 무조건 복제하지 않고, 불변 기준본 공유와 기존 bounded copy 계약을 사용한다. 메모리 피크와 cold Get 증가를 함께 검사한다.

### 2.5 단계별 변경 절차

**1-R0. 현 최적화 기준을 고정한다.**

호스트 비교에서는 시계 입력·GUID 공급 순서·외부 포트 응답까지 고정한다. 실제 환경의 발급 ID가 다른 비교에서는 승인된 식별자 일대일 대응만 사용하고, 기록 배열 순서·내용·키 개수·바이트를 비교에서 제거하지 않는다.

현재 저널·계정 묶음·PendingJobs packed 플래그가 동일하게 켜진 기준을 만든다. `--legacy`나 과거 코덱을 비교 기준으로 삼지 않는다. 신규 계정 bootstrap, 기존 계정 cold load, 출발, 진행, 전투 ACK, 정산, 완료 ACK, 재접속, 수동 인계, 보존 종료 정리를 단계별로 분리해 실제 네이티브 호출·키·최종 바이트를 수집한다. 테스트 더블과 Maker/게시 환경 실측을 구분한다.

**1-R1. 순수 형식 검사부터 내린다.**

Inline V1/V2/V3와 물리 참조의 검증 helper 및 관련 manifest 검증을 Codec으로 이동한다. `PendingJobComponent.ValidatePayload`가 Application을 전혀 참조하지 않도록 바꾼다. 여기서는 형식·상한·오류 코드·writer 플래그를 바꾸지 않는다. 유효/무효 입력 모두 I/O 0회를 확인한다.

**1-R2. 저장 표현 책임을 옮긴다.**

기존 분할·fixed·record·journal 경로의 선택과 본문 준비를 하위 Storage 경계로 옮긴다. 처음에는 기존 선택 결과를 그대로 재현한다. “선택 개선”을 동시에 넣지 않는다. 본문 작성 순서, 이전 reference 비교, 실패 때 남길 본문, ownerJson 재사용을 보존한다.

**1-R3. 캐시 소유권을 정리한다.**

Live Application, Journal Storage, Facility Application이 `pending._T.liveAutoSessions/liveJournalCodecs/inlineCheckpointValidation`를 직접 만지는 지점을 제거한다. 위 제한 API로 교체하고, `Stage → Confirm/Discard`를 기존 저장 조정자의 실제 제출·ACK 위치에 연결한다. 호스트 관측 probe도 공개된 진단용 읽기 snapshot으로 계측하며, 실제 비용 원장을 축소하거나 결과를 합성하지 않는다.

**1-R4. 출발·정산·취소의 역참조까지 닫는다.**

- `PendingJobSupportLogic.SupportPersistAutoJob`의 `LiveAuto...CanStartJournal/Initialize` 호출을 제거한다. 순수 출발 session 생성은 기존 Auto simulation domain으로, 출발 저장 조정은 기존 `FacilityJobApplicationLogic.StartAutoExplorationMode`의 같은 작업/UoW 경계로 올린다. Support는 검증된 작업 초안과 frozen 입력을 반환한다.
- `ExplorationSettlementApplicationLogic.SupportSimulateAutoSettleJob`는 checkpoint Storage에서 읽고, 미확인 전투/전리품 계산은 순수 session/domain helper를 호출한다. 다른 Application을 데이터 조회 도구로 사용하지 않는다.
- Facility의 취소·완료 ACK는 기존 owner 제거 저장 성공 뒤 하위 Storage의 정리 API를 호출한다. 인계·정산 실패에는 정리하지 않는다.
- `ManualExplorationApplicationLogic.Result/Failure`는 신규 제안 `ExplorationResultCodecLogic`의 순수 envelope 기능으로 공통화한다. Live→Manual Application 역참조를 없앤다.
- AUTO 명령 선택은 기존 `GameRequestBridgeExplorationLogic.RequestManualCommand`의 **인증·입력 검증·직렬화 내부**에서 각 Application으로 분기한다. 기존 command/argument 길이 검사는 공용 입력 경계로 보존한다. RPC 이름·rate mapping·응답 `updateActiveVersion` 의미는 바꾸지 않는다.

**1-R5. R 관문을 판정한다.**

동일 입력에서 논리 결과·단계별 native 호출·물리 값 비용·콜드 읽기·정리 비용의 비증가를 확인한다. 신규 단방향 연결이 다시 PendingJob/Journal/Manual Application으로 돌아가지 않는지 전이적 호출 그래프를 검사한다. 기존 역할 미등록 항목은 실제 책임으로 등록하되, 미등록을 해결했다는 이유만으로 호출 역전까지 해결됐다고 보고하지 않는다.

### 2.6 비용 계산 경계 — 현재 코드에서 특별히 반영할 항목

**`PASS_THROUGH`는 최종 물리 값이 항상 원시 JSON이라는 뜻이 아니다.** 현재 `PersistencePayloadCodecLogic.AccountPackedCodecId`는 PendingJobs도 packed 대상으로 반환하고 `EncodePayload`가 이를 적용한다. 따라서 `SaveSessionForJob`, `PrepareSettledInline`, `PrepareInlineOverflow`의 원시 JSON 길이 기반 판단을 그대로 새 설계의 최종 비용 기준으로 확정하지 않는다.

이 작업에서 사용하는 기본 계산은 현재 프로젝트 `DiagnosticLogLogic.StorageValueCredits/StorageMethodSpec`의 **추정 모델**을 단일 소유자로 삼는다. 모델상 값별 `q(bytes)=max(1, ceil(bytes/4000))`, Batch 계열과 Transact 계열의 배율을 구분한다. 실제 운영 한도·지원 메서드·과금 계약은 구현 시점 공식 문서와 네이티브 관측으로 재확인한다. 여기서 모델을 현행 실제 청구 검증 결과라고 부르지 않는다.

후보 비교는 다음 순서를 따른다.

```text
한 번 확정한 논리 초안·영수증·reason·세대
  → 각 후보의 기존 domain codec 인코딩
  → 기존 AccountLayout.Prepare의 무부수효과 물리 매핑
  → 실제 거래 방식에 해당하는 journal/receipt 포함
  → 키별 최종 UTF-8 문자열 크기와 Get/Set/Delete/ListSorted 벡터 비교
  → 선택된 후보의 본문만 제출
  → 같은 준비 bytes를 owner 제출에서 재사용
```

`CollectWritePayloads`나 경제 journal 준비를 후보마다 반복 호출해 게임 상태/영수증/시각을 바꾸지 않는다. 업무 준비를 한 번 수행하고 순수한 표현 후보 계산에 필요한 불변 입력을 제공한다. 후보 비교 중 GUID·RNG·operation ID·dataVersion을 추가 소비하거나 네이티브 저장소에 시험 쓰기를 하지 않는다.

계정 묶음에서는 선택되지 않은 도메인 값을 **현재 live 객체가 아니라 마지막 확정 raw**에서 가져온다. 신규 물리 묶음·저장 키를 추가하는 것은 이 경계 복구의 기본 해법이 아니다.

### 2.7 추가 절감 후보의 검증 순서

| 우선순위 | 후보 | 구현/실험 방법 | 채택 조건·주의 |
|---|---|---|---|
| O1 | 최종 packed owner를 고려한 inline/외부화 선택 | 2.6의 동일 초안으로 두 기존 표현을 무I/O 비교 | 원시 길이 개선이 아니라 실제 함수군 비용 감소. 다른 job·영수증·이력 포함 |
| O2 | 변하지 않은 확정 내용의 중복 쓰기 방지 | 요청별 실제 payload/reference/세대 동일성을 대조해 기존 no-op 경로 확장 가능성 검사 | `dataVersion`, ACK, 영수증, 종료 상태 등 확정할 변화가 하나라도 있으면 생략 금지 |
| O3 | journal의 delta/base 선택 비용 개선 | 기존 decoder가 읽는 범위에서 delta와 재기준본의 최종 바이트·필요 읽기를 비교 | 8구간/총8청크 상한 유지. 작은 Set 절감을 위해 cold Get/메모리/정리 비용 급증 금지 |
| O4 | 완료 상세·정산의 반복 표현 제거 | 이미 도입된 독립 archive packet과 기존 후보를 동일 최종 owner 기준으로 대조 | 기존에 기각된 full journal chain 재사용을 근거 없이 재도입하지 않음 |
| O5 | 명령·ACK·화면 요청의 실질적 중복 | source trace에서 동일 action/read/cache miss 중복을 찾아 원인별 제거 | 정상 사용자 행동·ACK·poll 복구를 삭제하거나 타이밍을 늦춰서는 안 됨 |

기존 계정 묶음으로 줄어든 73→65를 이번 계획의 미래 절감량으로 다시 계산하지 않는다. binary/varint/압축 사전 변경처럼 이전에 비용 구간을 낮추지 못한 실험은 새 실측 근거가 있을 때만 재검토한다. 파일 분리, Python/Lua CPU 최적화, Batch로의 API 호출 수 감소 자체를 크레딧 절감으로 산정하지 않는다.

각 후보는 `실행 입력 → 현재 최적화 baseline → 새 후보 → 단계별 비용 차이 → 실패·호환 결과 → 채택/기각`의 한 행으로 남긴다. 효과가 없으면 기각하고 복잡도를 추가하지 않는다. 예측 절감률을 확정 보장하지 않는다.

### 2.7.1 기존 표현 선택만으로 부족할 때의 조건부 실험

현재 기록된 78초 진행 모델만 평균 10/분 이하로 맞추려 해도 Set 18→13 이하, 즉 최소 5 감소가 필요하다. 같은 모델의 최대 이동 60초 18을 10 이하로 맞추려면 해당 창에서 최소 8 감소가 필요하다. 각각 약 27.8%, 44.4%이며 **앞으로 달성한다고 보장하는 절감률이 아니라 필요한 감소량의 산술**이다. 출발·정산·다른 업무 부하는 별도로 남는다.

O1~O5의 실측 기여가 부족하면 형식 재작성부터 시작하지 말고 다음 한 가지 후보의 **오프라인 원문 비교 실험**을 먼저 한다.

**O6 — 짧은 journal tail을 PendingJobs owner 값에 함께 확정하는 후보.** 기존은 새 불변 body를 쓴 뒤 그 참조를 owner에 쓰는 구조다. 짧은 최신 차분을 owner와 같은 값으로 저장할 수 있다면 body의 별도 write/read를 줄일 가능성이 있다. 단, 더 커진 owner에 Transact 배율·escape·packed 효과가 적용되므로 단순히 두 호출이 한 호출로 줄었다고 절감으로 인정하지 않는다.

신규 형식이 필요할 때의 제안 계약은 `LIVE_JOURNAL_INLINE_TAIL_V2`다. **현재 존재하는 형식이 아니고, R 단계에 포함하지 않는 조건부 후보**다.

- 필드 제안: `kind`, `jobId`, `externalReference`, `tailFirstSequence`, `tailLastSequence`, `tailPacket`. externalReference는 확인된 기존 불변 외부 prefix만 가리킨다. inline 참조가 또 inline 참조를 가리키는 재귀 연결은 금지한다.
- 초기 frozen dispatch/base는 기존 방식으로 보존한다. inline tail은 마지막 외부 prefix 이후의 모든 확정 변경과 필요한 사전 추가분을 담는 **하나의 누적 packet**이다. 이전 tail에만 있던 기록·값·사전 항목을 누락해서는 안 된다.
- 다음 checkpoint는 같은 외부 기준과 최신 session 사이에서 tail을 만들거나 검증된 누적 방식으로 갱신한다. 전투/AI 재실행은 하지 않는다. 기존 작업 상태와 기록을 정확히 복원할 수 있는지 먼저 증명한다.
- 최종 packed PendingJobs/owner의 크기·credit·논리 한도와 기존 총 청크 예산을 함께 비교한다. 후보가 더 비싸거나 크면 기존 외부 body 경로를 선택한다. 비교를 위해 두 경로에 모두 실제 write하지 않는다.
- 외부화가 필요하면 새 불변 body 성공→owner의 새 외부 참조 확정→이전 불필요 참조 정리 순서를 유지한다. owner에 있던 tail도 새 owner 성공 전까지 권위가 있다.
- owner 제출이 불확실하면 이전 prefix와 새 복구 body를 모두 보존한다. 읽기 실패·손상·타 job 참조를 “비싼 형식이므로 fallback”으로 덮지 않는다.
- cold restore는 owner에서 읽은 tail을 기존 외부 prefix에 적용한다. extra format-discovery key나 별도 조회를 추가하지 않는다. lookup 사전은 준비 context와 확정 context를 구분한다.

실험 순서는 `현재 기록 원문 수집 → 두 표현의 최종 물리 비용 비교 → byte/논리 왕복 검사 → 실패 주입 prototype → 해당 workload의 최대60초/전체 cycle 재측정`이다. 기존 decoder를 사용하지 않는 새로운 kind라면 **reader-first 등록·배포·positive read 확인 후 writer를 켠다.** writer 비활성화 뒤에도 이미 쓴 형식의 reader/완료 경로는 유지한다.

채택에는 R의 모든 안전성 조건과 O/L의 비용 증거가 필요하다. 매 checkpoint당 아낄 수 있는 최소 key 비용만으로 목표가 부족하면 부족한 양을 그대로 적는다. 예상량을 채우기 위해 영수증 축소, 기록 생략, 큰 계정에서만 비싸지는 묶음, checkpoint 지연을 합치지 않는다. prototype이 절감 구간을 낮추지 못하면 신규 production 형식을 추가하지 않는다.

### 2.8 안전성·비용 회귀 시험

| 상황 | 반드시 보존할 결과 |
|---|---|
| 일반 STEP, 중복 요청, 변경 없는 주기 | 기존과 같은 게임 진행. 기존 0-write 경로는 계속 0-write |
| 첫 body 저장 실패/불완전 ACK | owner 제출 없음. 이전 body·owner 유효. 이번 비소유 신규 body만 기존 규칙으로 정리 |
| body 성공, owner 제출 전 검증 실패 | 자기 prepared 초안만 복원. 다른 세대와 기존 본문을 덮거나 지우지 않음 |
| owner 제출 후 응답 유실/예외 | owner가 성공했을 가능성을 보존. 새/기존 복구 본문 유지, 후속 위험 저장 차단 |
| dirty Batch 부분 ACK | 실제 성공 물리 키를 선택된 논리 키로 번역. 같은 generation만 clean/confirm |
| 제출 동안 이후 세대 변경 | 이전 ACK로 새 세대를 clean 처리하지 않음. 오래된 cache binding 게시 금지 |
| cold read의 손상·누락·타 job 참조 | 원본 보존, 실패 반환. 현재 데이터로 재생성하거나 과거 개별 계정 키로 fallback 금지 |
| 인계·정산·취소 실패 | 자원·HP·가방·진행 상태·리플레이 소유권을 기존 UoW 의미대로 유지 |
| owner 성공 후 삭제 실패 | 새 권위는 유지. 실패한 정리를 성공으로 꾸미거나 보존 참조를 없애지 않음 |
| writer flag rollback | 신규 선택만 중단. 기존 journal/inline/packed/account bundle reader와 필요한 writer 유지 |
| 압축/UTF-8 경계 | 3999/4000/4001 및 7999/8000/8001 최종 바이트, 한글/escape/반복 문자열에서 정확 비교 |
| 작은 계정·성숙 계정·다른 facility job 동시 보유 | 초기 작은 계정에서만 절감되는 설계를 전체 합격으로 승격하지 않음 |

**신규 제안 회귀 파일:** `tools/msw/tests/storage/checkpoint_boundary_regression.py`와 `checkpoint_physical_cost_regression.py`. 위 시나리오는 기존 파일에 자연스럽게 들어가면 그 파일을 확장하고 새 파일을 중복 생성하지 않는다.

기존 필수 재사용 시험:

- 저장 경계: `exploration_buffered_checkpoint_regression.py`, `exploration_journal_checkpoint_regression.py`, `exploration_journal_codec_regression.py`, `live_inline_checkpoint_credit_regression.py`, `replay_segment_credit_regression.py`, `manual_buffered_replay_regression.py`.
- 계정 묶음: `account_layout_regression.py`, `account_layout_migration_regression.py`, `account_layout_lifecycle_regression.py`, `account_packed_credit_regression.py`.
- 실패·정리: `storage_credit_exhaustion_regression.py`, `manual_replay_retention_failure_regression.py`, `manual_replay_retention_backlog_regression.py`, `auto_archive_retention_reference_regression.py`.
- 실제 탐험 경로: `tests/exploration/takeover_cancel_regression.py`, `live_auto_session_validation_regression.py`, `live_auto_step_budget_regression.py`, `live_auto_bag_rewards_regression.py`.
- 원장/하네스: 기존 `tests/tooling/credit_*_regression.py` 중 출발·정산·인계·retention·전체 cycle 및 source snapshot 항목.

### 2.9 ×4·분당·공유 한도 판정

측정 행에는 `sourceFingerprint, scenarioId, phase, accountShape, command, method, physicalKeyKind, finalBytes, attempts, resultCode, observedTime, creditGroup`를 남긴다. 계정·개인정보 원문은 불필요하게 기록하지 않는다. 관측 때문에 추가 DataStorage write를 만들지 않는다.

- 그룹별 총량과 평균, **최대 이동 60초**, 출발/정산이 같은 창에 몰린 피크를 함께 보고한다. Get·Set·Delete·ListSorted 예산을 합치거나 서로 상쇄하지 않는다.
- 실제 ×4 client timer, server gate, replay/ACK 시간 및 네이티브 응답 시간을 포함한다. 호스트 upper-demand 모델과 실측을 별도 열로 구분한다.
- 신규 bootstrap/이관, 정상 반복 탐험, cold reconnect, 운영 조회·일반 업무의 부하를 따로 보여 주고 합류 피크도 확인한다.
- 검증 workload 제안: SAFE/FAST/TREASURE/BOSS, seed 11/12/13, 하급~최상급의 대표 던전, 작은 계정/성숙 계정, ×1/×4. 이 값들은 검증 입력 제안이지 기존 실측 표본 수가 아니다.
- 동시 사용자 수 N과 현재 함수군별 공급/한도는 운영 입력으로 둔다. N=25 같은 숫자를 임의 확정하지 않는다. 사용자별 10을 서로 독립된 물리 quota라고 가정하지 않는다.
- 프로젝트의 “유저당 분당 10 이하” 목표와 공식 공유 예산 적합성을 모두 표시한다. 권고 여유율 20%는 **본 계획의 제안값**이며 공식 규정이나 이미 승인된 목표가 아니다.

기본식은 `C_g(W)=해당 시간창 W에서 실제 시도한 g군 비용의 합`이다. 동일 N·동일 부하 조건에서 `max C_g(60초)`를 현재 확인된 해당 그룹 예산 및 초기 잔량/회복 모델과 대조한다. 유저당 지표를 계산할 때는 실제 active user-minute 분모를 명시한다.

**R 비용 합격:** 동일 입력·플래그·타이밍·실패 주입 조건에서 단계별 및 전체 비용 벡터가 증가하지 않는다. 예상된 표현 선택 차이가 생겼다면 그 차이는 O 단계 변경으로 분리해 다시 증명한다.

**O/L 최종 합격:** 지정한 workload의 최신 소스 결과가 절감과 운영 한도를 함께 충족해야 한다. 그래도 한도를 넘으면 `구조 완료 / 추가 절감 검증 중 / 운영 한도 미충족`으로 정확히 보고하고, 가장 큰 비용 원인과 다음 후보를 남긴다. 보상을 줄이거나 저장 안전성을 완화해 합격시킬 수 없다.

### 2.10 1번 완료 조건

- PendingJob·Journal·Checkpoint 계층에서 Live/Manual Application 호출 0. Storage의 PendingJob 내부 `_T` 직접 쓰기 0.
- 출발·정산·취소 호출도 새 경계로 합류하고, 오래된 얇은 wrapper가 다시 사용되는 경로 0.
- 논리 도메인 수·기존 format reader·영수증 의미·30초/즉시 저장·동일 게임 결과 유지.
- 모든 준비/확정/복원 경계의 실패 시험 통과. 새 write/format discovery key/주기 polling 0.
- R/O/L을 따로 기록. 구조 검사만 통과한 상태를 크레딧 해결로 표시하지 않음.

## 3. 문제 2 — 운영자 UI의 단일 상태 소유권 복구

### 3.1 목표

워크스페이스는 화면 틀·현재 페이지·페이지 이동을 소유한다. 계정 목록/상세, 회수·복원·보상, 사건, 대량 우편, 감사/반출, 운영 설정은 각 업무 수명을 소유한다. **서로의 `_T`, 요청 ID, 승인 상태, 커서, 위젯을 직접 수정하지 않는다.** 기존 UI 모양과 서버 RPC/권한/감사/멱등성은 유지한다.

현재 문제의 직접 근거는 `OperatorWorkspaceUILogic.ClearApproval/ResetDraft/RequestSection`과 `OperatorPlayerManagementUILogic.OnPlayerList/OnPlayerDetail/OnPreview/OnCommit/OnAudit`다. 단순히 이 메서드를 Support 파일로 옮기고 전체 workspace를 전달하는 방식은 해결로 인정하지 않는다.

### 3.2 소유권 표

아래 신규 분리는 한 번에 전부 만들지 않고 3.6 순서대로 진행한다. “같은 상태 수명과 실패 계약”이 실제로 묶이는 업무만 같은 모듈에 둔다.

| 상태/책임 | 단일 소유자 | 다른 객체에 허용할 것 |
|---|---|---|
| 최상위 ScreenRoot·Navigate 진입/닫힘·운영 권한 조회 응답 | 기존 `OperationsAdminUILogic`을 진입 facade로 축소 | 확인된 capability·정적 운영 snapshot의 읽기 DTO, 제한된 UI binding 전달 |
| 현재 page, workspace 방문 세대, 공통 navigation/history | 기존 `OperatorWorkspaceUILogic` | 기능 모듈에 `visitId/pageInstanceId` 값 전달. 기능별 승인·조회 커서 보관 금지 |
| 계정 검색/필터/정렬, 목록 snapshot/cursor/페이지, 선택 profile, 상세 snapshot/section/1회 만료 재조회 | 기존 `OperatorPlayerManagementUILogic` | 목록/상세 ViewModel과 현재 선택의 분리 snapshot 반환 |
| 공통 표·입력 폼·결과 영역의 Entity binding 및 그리기 | 신규 제안 `OperatorWorkspacePresenterLogic` | `Render(viewModel)`, `ReadForm(fields)`. 서버 요청/업무 승인 상태는 소유하지 않음 |
| 회수·원 회수 기반 복원·단일 보상 우편의 초안/검토/승인/commit 결과 | 신규 제안 `OperatorAssetActionUILogic` | kind별 분리 상태. 원 operation, 대상, 승인 fingerprint를 외부에서 직접 수정 못함 |
| 사건 목록/상세/생성/수정 | 신규 제안 `OperatorCaseUILogic` | 사건 화면 DTO와 navigation intent |
| 대량 우편 준비 job·실행/일시정지/취소/상태 | 신규 제안 `OperatorBulkMailUILogic` | 서버 jobId/revision의 상태 DTO. 화면 닫기와 서버 작업 취소를 구분 |
| 감사 조회와 계정 반출 | 신규 제안 `OperatorEvidenceUILogic` | 서로 분리된 읽기 channel. 반출 문서/커서/페이지와 감사 필터는 별개 |
| 기존 이벤트·공지·플래그·역할·제한·전체 우편 편집 | 신규 제안 `OperatorCatalogEditorUILogic` | 기존 typed form·확인·응답 처리 유지. Root facade를 다시 업무 모듈로 참조하지 않음 |
| 자산/작업 결과 문구 조립 | 기존 `OperatorAccountPresenterLogic`, `OperatorOperationPresenterLogic` | 표시용 순수 입력/출력. 요청 ID·서버 승인 보관 금지 |

운영 기능의 서버 진실은 기존 Application/Storage에 남는다. 위 client capability DTO는 버튼 노출용일 뿐, 서버 권한 검사를 대체하지 않는다.

### 3.3 목표 연결과 제안 인터페이스

```text
기존 UIScreenCoordinator / Navigate
  → OperationsAdminUILogic: root 진입 facade
    → OperatorWorkspaceUILogic: 페이지 구성/이동
      ├─ PlayerManagement / AssetAction / Case / BulkMail / Evidence / CatalogEditor
      │     └─ 기존 Bridge RPC 및 각 모듈의 응답 channel
      └─ WorkspacePresenter: 전달받은 ViewModel 렌더링
```

기능 모듈은 `OperationsAdminUILogic`·`OperatorWorkspaceUILogic` 전역을 참조하지 않는다. 결과는 **필요한 ViewModel/이동 의도만 전달하는 방문 한정 callback** 또는 기존 이벤트 버스의 명시적인 topic으로 반환한다. 전체 workspace, `_T`, 범용 `CallMethod(name, ...)` 같은 우회 통로를 주지 않는다. 좁은 callback은 자기 업무 완료/표시만 알며 상대 객체의 임의 상태를 변경할 권한이 없다.

제안 공통 표면:

- `Enter(pageContext, savedInput, emitView, requestNavigation)` — 등록 시 전달된 제한 binding과 방문 값으로 시작한다.
- `HandleAction(actionId, inputDto)` — 해당 기능의 버튼·입력만 처리한다.
- `CaptureEditableState()` — 뒤로가기에 필요한 입력만 반환한다. 승인/commit request ID는 제외한다.
- `Leave(pageInstanceId)` — 읽기·표시 소유권을 닫는다. 이미 전송된 서버 mutation을 취소하지 않는다.
- `Dispose()` — 실제 OnEndPlay에서만 영구 이벤트 연결·타이머·binding을 해제한다.

`pageContext`는 `visitId`, `pageInstanceId`, `pageId`, 필요할 때 전달된 `targetProfileCode`, capability snapshot을 담는 client-only 값 객체다. 서버 session 소유권 토큰이 아니다. `ViewModel`에는 표 행·선택 표시·문구·버튼 활성 조건만 포함한다. Entity·Component·함수는 서버 전송 DTO에 넣지 않으며, 로컬 UI binding도 업무 snapshot과 분리한다.

### 3.4 요청·초안·승인 상태 계약

**식별자를 분리한다.**

| 식별자 | 수명 | 초기화 규칙 |
|---|---|---|
| workspace `visitId` | 운영 화면 한 번 열기 | 최상위 종료/재진입 때 증가 |
| `pageInstanceId` | 특정 페이지 방문 | 같은 페이지 재방문도 새 값. 늦은 표시 응답 차단 |
| `requestId` | 특정 RPC 응답 | 전송 전에 기록, 첫 일치 응답에서 소비 |
| `draftRevision` | 편집 중인 내용 | 대상·종류·항목·수량·사유·case·템플릿 변경 때 증가 |
| `previewId` / 승인 fingerprint | 서버에서 검토받은 정확한 초안 | draftRevision/대상/종류 변경, 승인 만료 시 무효화 |
| commit `clientActionId` | 한 번 제출한 동일 변경 의도 | 응답 유실만으로 새로 생성하지 않는다. 명시적 재시도도 같은 의도일 때 동일 ID |
| 서버 `operationId/jobId/revision` | 서버 업무/대량 작업 | 페이지 종료로 제거·재발급하지 않는다. 읽기 재개 근거 |

회수·복원·단일 보상은 공통 상태 이름을 쓰되 서로 다른 승인 컨테이너를 둔다.

```text
EDITING → PREVIEW_PENDING → REVIEW_READY → COMMIT_PENDING
                                    ├─ 확정 결과 → RESULT
                                    └─ 무응답/불확실 → OUTCOME_UNKNOWN → 기존 상태 조회/동일 작업 재확인
```

이는 제안하는 UI 내부 상태다. 새 서버 상태·저장 키를 추가하지 않는다.

- 초안 변경은 승인만 무효화하고 이미 전송한 commit을 없던 일로 만들지 않는다.
- REVIEW_REQUIRED/권한 변경/대상 변경에는 예전 승인을 재사용하지 않는다.
- 뒤로가기 복원은 편집한 수량·사유·case·원 작업 선택만 복원한다. 검토 승인이나 실행 요청 ID를 활성 승인으로 복원하지 않는다.
- `ClearApproval()`이 다른 객체의 PreviewRequestId를 지우는 대신, 자산 업무 소유자 자신의 `InvalidateApproval(reason)`만 호출한다.
- `ResetDraft()`은 새 입력 수명을 만들며, in-flight 변경의 결과 불확실성을 별도 읽기 상태로 유지한다. 다른 업무로 종류를 바꾸면 이전 mutation의 도착 결과가 새 종류의 결과를 덮지 못한다.
- 목록·상세 조회는 목표 계정과 section, snapshot, 방문을 함께 대조한다. `SNAPSHOT_EXPIRED`의 기존 “선택당 최대 1회 fresh 조회”를 보존한다. 다른 오류는 자동 반복하지 않는다.
- `SCAN_IN_PROGRESS`의 빈 행은 확정 계정 행으로 선택할 수 없다. 현재 조회의 provisional/cursor 의미를 그대로 유지한다.

### 3.5 기존 공용 요청 세션 재사용 범위

`UIScreenRequestSessionLogic`은 한 session당 단일 in-flight와 기본 12초 timeout을 가진다. 이를 운영 화면 전체에 하나만 붙여 목록·상세·상태 조회를 서로 막지 않는다. **실제 독립 요청 channel별**로 사용한다.

반출은 현재 **15초 읽기 timeout과 1.1초 페이지 요청 간격**을 보존한다. 12초 공용 기본값을 강제로 적용하지 않는다. 기본값을 보존하는 선택적 timeout 인자를 추가하거나, 기존 반출 타이머는 해당 Evidence 모듈로 그대로 이동한다. 이 작업 때문에 새 서버 polling을 추가하지 않는다.

OnEndPlay는 실제 생애 종료 정리다. 페이지 Leave/Reset에서 OnEndPlay를 호출하지 않는다. 한 번 연결한 버튼은 화면을 왕복한 뒤에도 살아 있어야 하며, callback을 이전 방문에 연결한 채 재사용해서도 안 된다.

### 3.6 단계별 수정

**2-A. cross-write를 먼저 제한한다.**

현재 `ClearApproval`, `ResetDraft`, `RequestSection`, 목록 만료 처리의 직접 쓰기를 테스트로 포착한다. PlayerManagement에 방문/대상/section을 명시 입력으로 받는 API를 추가하고, 자기 요청과 cache만 정리하게 한다. 첫 단계에서는 회수·commit 전송의 기존 동작을 보존하면서 다른 객체가 쓰는 내부 필드부터 없앤다.

**2-B. 목록·상세와 공통 그리기를 분리한다.**

`RequestDirectory`, `RequestList`, `RequestDetail`, `SendDetail`, `ClearDetailCache`, `OnPlayerList`, `OnPlayerDetail`는 PlayerManagement가 소유한다. Workspace의 중복 Search/Filters/Sort/Cursor/Snapshot은 삭제하거나 표시 snapshot으로만 대체한다. `ApplyList/ApplyDetail`에서 업무 상태를 다시 만드는 대신 Presenter에 전달한다. UI row offset과 서버 cursor는 구분하고, 기존 앞/뒤 페이지 이동을 보존한다.

**2-C. 자산 변경의 한 수명을 모은다.**

PlayerManagement의 `RequestPreviewWithCase/RequestCommit`와 관련 응답, Workspace의 회수/복원/단일 보상 초안·승인·결과 분기를 AssetAction으로 옮긴다. `player-commit-` 등 기존 서버가 요구하는 ID 형태는 유지한다. Reclaim/Restore/Compensation의 서버 권한·영수증·Preview API는 변경하지 않는다. 구형 호출이 남으면 같은 새 소유자에게만 하향 위임하고, 최종 이관 단계에서 사용자가 없는 wrapper만 제거한다.

**2-D. 나머지 독립 업무를 차례로 분리한다.**

`OnWorkspaceResult`의 사건, 대량 우편, 감사/반출, 운영 설정 분기를 각각 해당 소유자로 옮긴다. 한 업무씩 전환하여 등록된 action→owner 매핑과 응답 action→channel 매핑을 대조한다. 중앙 Workspace에는 공통 navigation과 active page dispatch만 남긴다. 여러 새 모듈이 한 원본 `_T`를 같이 받는 방식은 금지한다.

**2-E. Root facade 방향을 고정한다.**

Admin→Workspace 진입만 허용한다. Workspace의 `Control()`이 Admin을 다시 호출하지 않게 실제 root/binding을 초기화 때 주입한다. 권한/정적 운영 snapshot은 완료된 읽기 DTO로 전달한다. 기존 Admin이 소유하던 catalog 편집 상태·메서드는 CatalogEditor로 옮기고, Workspace가 Admin의 Snapshot/Authorization/GridRows를 직접 읽는 연결을 제거한다.

**2-F. 수명·뒤로가기·권한 재조회 검증 후 종료한다.**

기존 `CaptureState/RestorePageState`는 각 기능의 editable state로 구성한다. Snapshot 복원이 승인 복원으로 변하지 않는지 검사한다. 동일 사용자 경로의 RPC 횟수와 서버 mutation 횟수가 증가하지 않아야 한다. UI 분리 때문에 DB 조회가 늘면 원인부터 제거한다.

### 3.7 필수 UI 회귀 사례

| 사례 | 기대 결과 |
|---|---|
| A 계정 상세 요청 후 B 계정 선택, A 응답 늦게 도착 | B 화면/선택/캐시/승인 변경 없음 |
| 목록의 이전 검색 응답이 새 검색 뒤 도착 | 새 검색의 rows/cursor 유지 |
| 상세 snapshot 만료 | 같은 계정에 fresh 재조회 최대 1회. 다른 계정 snapshot 재사용 없음 |
| 동일 성공/실패 응답 반복 | 단 한 번 소비. 재시도 예산·mutation·화면 전환 중복 없음 |
| 회수 검토 후 수량/사유/case/대상 변경 | 승인 무효, 새 검토 필요 |
| 복원 화면에 다른 원 operation 결과 도착 | 무시. 기존 회수 영수증 기반 복원값 유지 |
| commit 이중 클릭/응답 유실/뒤로가기 | 새 무료 실행이나 새 operation 생성 없음. 상태 조회/동일 작업 확인만 가능 |
| 보상 우편 템플릿 변경 | 예전 preview 승인 재사용 없음 |
| 권한 축소 또는 GENERAL_MAIL_DISABLED 응답 | 기존 거절 코드/안내 유지. UI 숨김으로 서버 거절을 성공 처리하지 않음 |
| 대량 우편 실행 중 페이지 이탈/재진입 | 새 job을 만들지 않고 기존 jobId/revision으로 확인 |
| 반출 timeout | 현재 복사 내용 유지, 15초 후 읽기 잠금 해제. mutation 재전송 없음 |
| 페이지·최상위 화면 반복 왕복 | 영구 버튼 연결 생존, 이전 방문 callback 폐기, 중복 이벤트 연결 없음 |
| 한 계정/한 작업의 정상 경로 | 이전과 동일 또는 더 적은 RPC 수. 추가 DB 폴링 0 |

기존 재사용: `tools/msw/tests/ui/operator_workspace_regression.py`, `operator_tools_navigation_regression.py`, `operator_form_payload_regression.py`; 서버 계약 보존 확인은 `tests/storage/operator_player_read_contract_regression.py`, `operator_player_management_regression.py`, `operator_compensation_contract_regression.py`, `operator_reward_boundary_regression.py`.

신규 제안: `tests/ui/operator_state_ownership_regression.py` — cross-write/다른 UI 전역 참조 금지와 위 늦은 응답·수명 사례. 실제 화면은 `Navigate("OPEN_OPERATIONS_ADMIN", ...)` 경로와 전환 완료/owner 로그로 확인한다. 직접 `Open()` 호출만으로 화면 검증을 통과시켰다고 보고하지 않는다.

### 3.8 2번 완료 조건

다른 업무 UI의 내부 상태 직접 쓰기 0, 요청/승인의 단일 소유자 확정, 페이지 종료 후 늦은 결과 반영 0, 동일 요청의 서버 중복 실행 0, 기존 버튼·뒤로가기·권한·감사 기능 유지, 동일 경로의 RPC/DB 비용 비증가가 모두 필요하다. 파일 길이가 줄었다는 사실만으로 완료하지 않는다.

---

## 4. 문제 3 — 변이 던전 정의·일정·난이도를 데이터 경계로 복구

### 4.1 이관 방식의 결정

현재 일반 던전의 정본은 `master/live_dungeon_catalog.json`이다. `master/dungeons.json`은 reference이므로 새 정본으로 사용하지 않는다. 현재 일반 던전 생성기는 등급 1~4와 각 던전의 이벤트·보스 풀 계약을 검증한다. 여기에 변이 5개를 일반 행처럼 단순 추가하면 불필요한 pool 생성과 계약 변경을 일으킬 수 있다.

따라서 **동일 저작 원본에 변이 전용 section을 추가하고, 일반 던전 배열과 출력은 보존**한다. `master/live_dungeon_catalog.json`의 제안 저작 스키마 v2는 기존 `dungeons`와 별도 `mutation` section을 가진다. 생성기는 v1도 계속 읽고, v2의 추가 부분만 신규 변이 dataset으로 생성한다. 이 저작 버전은 플레이어 저장 스키마·runRulesVersion 변경이 아니다.

```text
master/live_dungeon_catalog.json
  ├─ dungeons: 기존 일반 던전 저작/생성 유지
  └─ mutation [신규 제안]
       ├─ dungeons: 변이 정의
       ├─ rotation: 요일별 개방
       ├─ encounterPools: 난이도별 기존 던전 참조
       ├─ options: 선택지/점수/표시 key
       └─ rules: 변이 전용 조정 수치
```

각 값은 이 section과 그 생성 산출물 중 **저작 원본 한 곳에서만 편집**한다. 생성 CSV를 따로 손편집하거나 정책 코드의 배열을 두 번째 정본으로 남기지 않는다.

### 4.2 신규 제안 데이터셋 스키마

| 데이터셋 | PK | 주요 열과 검증 |
|---|---|---|
| `MutationDungeonData` | `dungeonId` | `sortOrder`, `grade`, `gradeOrder`, `themeId`, `displayName`, `recommendedPower`, `nodeMapId`, `nodeCount`, `durationMs`, `lifetimeTicks`, `rivalCount`, `environmentSummary`, `enabled`, `themeAliasesCsv`. 기존 descriptor 값 그대로 이관 |
| `MutationRotationData` | `(weekday, dungeonId)` | `weekday` 1~7, `sortOrder`, 정의된 dungeon FK. 초기 20행은 기존 주중 2개/주말 5개 순서와 동일 |
| `MutationEncounterPoolData` | `(mutationDungeonId, monsterTier)` | `baseDungeonId`. 초기 5×4=20행. 각 변이의 LOWER/INTERMEDIATE/UPPER/HIGHEST에 대해 정확한 기존 일반 던전 FK |
| `MutationDifficultyOptionData` | `(fieldId, optionKey)` | `valueType`, `value`, `points`, `effectKind`, `effectValue`, `sortOrder`, `labelKey`, `isDefault`. TEXT/INTEGER/BOOLEAN을 엄격히 해석하고 config DTO에는 원래 타입으로 반환 |
| `MutationRuleData` | `ruleId` | `value`, `unit`, `minValue`, `maxValue`. 점수당 XP/드롭/메소 배율 등 실제 변이 조정값만 포함 |

`MutationDifficultyOptionData`의 `fieldId`는 현재 config schema v1에 존재하는 항목만 허용한다. 데이터 행을 넣는 것만으로 새로운 임의 config 필드나 서버 효과를 생성하지 않는다. **새 종류의 기믹은 여전히 코드 계약 변경이 필요하고, 기존 기믹의 수치·조합·던전 추가는 데이터 편집으로 끝나게 한다.**

초기 타입·값 이관 예:

| field/규칙 | 초기값 |
|---|---|
| `monsterTier` 점수 | LOWER 0, INTERMEDIATE 2, UPPER 5, HIGHEST 9 |
| `physicalDef`, `magicRes` | 선택 0/1/2/3 → 0/30/50/100%, 점수 0/1/2/3 |
| `monsterAtk` | 선택 0/1/2/3 → 0/20/40/80%, 점수 0/1/2/3 |
| boolean 선택 점수 | supplyShortage 3, trapOverload 2, recoveryReduction 2, rivalBuff 2 |
| 점수당 보너스 | XP 5%, 드롭 3%, 메소 4% |

나머지 실제 변이 소비 수치는 호출부까지 추적하여 원래 값·단위·읽는 지점을 이관표에 적는다. 주석만 보고 적용값을 추정하거나, 효과가 서로 다른 수치를 같은 rule로 합치지 않는다.

### 4.3 반드시 보존할 ID·표현·순서

현재 변이 ID는 `DUN_MUT_FOREST`, `DUN_MUT_LAVA`, `DUN_MUT_SNOW`, `DUN_MUT_RUINS`, **`DUN_MUT_UNDERWATER`**다. 마지막 ID의 현재 테마는 **CANYON**이다. 이름을 깔끔하게 하려고 저장 ID를 CANYON으로 바꾸지 않는다.

현재 5개 정의는 `grade=MUTATION`, `gradeOrder=5`, 권장 전투력 12000, `GRAPH_59_UPPER`, 59노드, duration 43200000ms, lifetime 72tick, rivalCount 1이다. 최초 이관에서는 해당 값과 이름·설명·목록 순서를 그대로 유지한다.

`ResolveThemeKey`에서 이미 인정하는 VOLCANO/CANYON/UNDERWATER 등의 별칭은 그 **테마 설정 해석 범위**에서만 보존한다. 이 별칭을 신규 진입용 dungeonId alias로 자동 확장하지 않는다. 기존 `GetDungeon`이 인정하지 않던 ID를 이관 때문에 새로 인정하면 입력 계약 변경이다.

### 4.4 런타임 소유자와 로딩 방향

신규 제안 `MutationCatalogLogic`은 위 데이터의 로드·원자 검증·읽기 전용 복사본을 소유한다. 일반 `DungeonCatalogLogic.GetDungeons/GetDungeon`는 MutationCatalog를 읽되 MutationSchedulePolicy를 더 이상 호출하지 않는다.

```text
DungeonCatalogLogic → MutationCatalogLogic → 정적 데이터 Repository
MutationSchedulePolicyLogic → MutationCatalogLogic + 기존 UTC 일정 helper
MutationDifficultyPolicyLogic → MutationCatalogLogic + 기존 공용 검증 helper
UI/Presenter → 공개 옵션 DTO·표시 key
서버 진입 Application → Difficulty/일정 Policy → 검증된 선택
```

**MutationCatalog→DungeonCatalog 역참조는 금지한다.** baseDungeon FK는 생성 단계의 기존 일반 정의 인덱스와 서버 준비도 조합 단계에서 확인한다. 재귀 로드 없이 raw 정적 Repository/검증용 인덱스로 대조한다. 로드 중 후보를 부분 게시하지 않고 모든 표·PK·FK·기본값·순서 검증이 성공한 뒤 한 번에 교체한다.

현재 정책에서 client가 사용하던 공개 정의/선택지/요일 자료는 client-safe 데이터로 제공한다. 서버 전용 일반 콘텐츠 원본을 client `EnsureLoaded`에서 읽지 않는다. 서버 권위인 저장 config와 확정 environment는 기존 snapshot/RPC 경계로만 전달한다.

### 4.5 메서드별 변경

| 기존 메서드/속성 | 변경 |
|---|---|
| `DungeonCatalogLogic.GetDungeons/GetDungeon` | MutationCatalog의 방어적 조회 사용. 기존 목록·ID·empty ID 기본 선택 유지 |
| `MutationSchedulePolicyLogic.RotationByDay` | dataset의 일정 인덱스로 교체 |
| 같은 파일 `GetMutationDungeons/GetMutationDungeon` | 실소유자를 MutationCatalog로 옮김. 기존 호출 호환이 필요하면 하향 위임 후 이관 완료 때 제거 |
| `GetDayOfWeek/IsDungeonOpenToday/GetOpenDungeonsToday` | 판단만 남김. 현재 KST 04시/epoch 처리·요일 번호 유지 |
| `GetDayName` | client locale의 요일 key로 표시. 서버가 표시 문자열을 필요로 하면 기존 SystemText 경로 사용 |
| `MutationDifficultyPolicyLogic.TierPoints/DefOptions/ResOptions/AtkOptions` | option dataset의 방어적 조회. UI가 이 table을 직접 읽던 지점도 새 공개 DTO로 변경 |
| `ComputeTotalScore/GetExpBuffPercent/GetDropRateBuffPercent/GetMesoMultiplierPercent` | 계산은 Policy, 수치는 Catalog |
| `FormatRewardSummary` 및 옵션 label | 신규 제안 `MutationDifficultyPresenterLogic` 또는 기존 적합 Presenter로 이동. 서버 로케일 호출 금지 |
| `ResolveEncounterDungeonId/ResolveEncounterGradeOrder/ResolveThemeKey` | 명시적 mapping·기존 canonical/alias 규칙 사용. 신규 입력에서 ID 문자열을 조립해 정의를 추측하지 않음 |
| `NormalizeConfig/ValidateConfig/ConfigEquals/NormalizeConfigMap/ResolveEntryConfig/BuildEnvironmentMutation` | 기존 v1 타입·기본값·canonical 우선순위·UoW 경계를 보존하며 dataset 값을 소비 |

기존 공개 helper의 잘못된 입력 fallback이 실제 caller에서 사용되는지는 이관 전에 검사한다. 기존 동작을 조용히 바꾸지 않는다. 호환이 필요한 입력은 별도 명시된 호환 경로로 남기고, 새 정상 경로는 유효한 카탈로그 ID만 받게 한다. 이 구조 작업에 임의의 게임 동작 수정까지 섞지 않는다.

### 4.6 생성기·등록·문서 수정 범위

기존 `tools/msw/builders/generate_content_datasets.cjs`와 `builders/lib/live_dungeon_catalog.cjs`에 변이 section의 normalize/plan 출력을 추가한다. 기존 `dataset_generation_support.cjs` staging/publish 경로를 사용하며 새 직접 파일 writer를 만들지 않는다.

동일 변경 단위에 다음을 포함한다.

- `schemas/live-dungeon-catalog.schema.json`, `master/manifest.json`의 원본/계약 해시, 생성 산출물 정합성 검사.
- 신규 CSV와 같은 이름의 `.userdataset`, 고유 UUID, manifest 등록. 확장 가능한 행 집합은 MINIMUM 정책으로 두되 초기 행 수와 필수 FK/기본값은 별도로 검증한다.
- locale key의 기존 partition/등록/번역 규칙. 직접 한국어 문구만 별도 hardcode로 이동하지 않는다.
- `ProjectReadinessLogic`의 카탈로그/FK 준비 확인, `class_roles.csv`, 필요한 정확한 Support 계약, `test_catalog.json`.
- `Architecture_Guide.md`, 관련 Runtime/TDD 부록, 콘텐츠 편집 안내. 구현된 결과와 충돌하는 서술만 갱신한다.

현재 다른 세션이 수정 중인 `ContentBuildCatalogLogic`·콘텐츠 해시/복원 테스트와 충돌하면 그 최신 계약에 합류한다. 별도 생성기나 두 번째 content hash 체계를 만들지 않는다.

### 4.7 구현 단계와 회귀 시험

**3-A. 동등 데이터 추출:** 현재 함수 결과에서 정의/요일/옵션/config 기본값을 한 번 추출하여 테스트 입력으로 보존한다. 소스 리터럴을 수동으로 기억해 다시 작성하지 않는다.

**3-B. 생성·로드 추가:** 아직 기존 소비자를 바꾸지 않고 새 dataset 생성→로드→동일 결과 대조를 통과시킨다. 일반 DungeonCatalogData와 기존 풀의 의도하지 않은 diff는 0이어야 한다.

**3-C. 정책과 UI 소비 전환:** 데이터 정의, 일정 판단, 표현 순으로 한 책임씩 전환한다. 수동/자동 출발 양쪽 `ResolveEntryConfig`와 실제 freeze 경계를 모두 확인한다.

**3-D. 중복 원본 제거:** 모든 caller가 새 소유자를 쓸 때만 기존 코드 배열/표시 문자열/ID별 정상 분기를 제거한다. 구형 저장 해석 코드와 frozen snapshot은 삭제하지 않는다.

| 시험 | 기대 결과 |
|---|---|
| 최초 5개 정의·7요일·20개 pool mapping·모든 기존 옵션 | 기존과 동일 값·타입·순서 |
| 요일 경계 | KST 03:59:59.999/04:00:00, 주말↔주중, 월말·윤일, 기존 epoch 입력 동일 |
| 설정이 없거나 일부만 있는 저장본 | 기존 기본값/Normalize 결과 유지 |
| canonical과 legacy alias 동시 저장 | 기존 canonical 우선순위 유지 |
| 하루가 바뀐 뒤 같은 출발 요청 재전송 | 기존 영수증으로 재출발·에너지 재차감 없음 |
| 이미 진행 중인 변이 탐험 중 데이터 패치 | 시작 때 frozen 난이도·환경·버전·보상 유지 |
| 옵션 범위 밖/중복 PK/깨진 FK/기본값 중복 | 부분 publish·추측 fallback 없이 명시 실패 |
| 기존 behavior의 6번째 변이 정의+일정+pool 추가 | 테스트 사본의 데이터 수정만으로 조회/진입 준비 가능. 일반/변이 정책 코드 변경 없음 |
| UI 표기와 서버 계산 | 같은 옵션 DTO/수치에서 점수·보너스 일치 |
| DB 비용 | 새 설정용 저장 키·추가 접속 write·진입 전 DB round trip 없음 |

기존 재사용: `tests/exploration/mutation_entry_contract_regression.py`, `mutation_gameplay_regression.py`, `tests/ui/mutation_difficulty_editor_regression.py`, `tools/msw/dataset_generation_regression.cjs` 및 기존 dungeon/content extension 검사. 신규 제안: `tests/exploration/mutation_catalog_boundary_regression.py`와 필요한 생성기 테스트.

### 4.8 3번 완료 조건

Catalog→MutationPolicy 직접/간접 참조 0, 정의·일정·선택지의 단일 저작 원본 확정, 기존 config/ID/frozen run 동일성, 6번째 데이터 확장 시험, 생성 재실행의 결정적 동일 출력, 추가 DB 비용 0을 모두 만족한다. 새 기믹 종류까지 코드 없이 임의 실행할 수 있는 범용 시스템은 만들지 않는다.

---

## 5. 문제 4 — 공통 전투 효과와 스킬 실행의 순환 의존 해소

### 5.1 변경 전략

전투는 새 이벤트 큐·비동기 콜백·범용 스킬 프레임워크로 다시 만들지 않는다. 현재의 **일반 직접 타격 파이프라인과 파생 타격의 재발동 차단**을 구분하여 계층을 나눈다. 하위 피해 연산에서 상위 스킬 실행기를 호출하지 않도록 만드는 것이 핵심이다.

현재 확인한 중요한 차이는 다음과 같다.

- `MonsterSkillCombatLogic.Strike`의 실제 공격은 일반 타격이다. 피해·MP·피격 패시브·고유 스킬 후속 처리를 통과해야 한다.
- Monster의 DOT/STORE 추가 피해는 현재 `evolutionDerived=true`와 `monsterDerived=true`를 지정한다.
- `UniqueSkillEvolutionCombatLogic.Damage`는 현재 `evolutionDerived=true`를 지정한다.
- Monster BeforeHit/AfterHit는 위 파생 표식에 따라 종료하지만, Unique AfterHit의 차단 기준은 `evolutionDerived`다. **`monsterDerived`만 있는 값을 같은 파생 경로로 묶으면 안 된다.**
- 파생 타격도 피해 감소·보호막·실제 피해 통계·공유 보스 기여·피해받은 대상의 기존 MP root 처리는 유지한다. “파생”은 “계산 생략”이라는 뜻이 아니다.

이 구분 덕분에 파생 연산은 후속 스킬 실행기로 돌아가지 않는 하위 경로로 내릴 수 있다. 일반 타격은 명시적인 hit orchestration 계층에서 기존 hook 순서를 유지한다. 직접 순환을 callback 등록 뒤에 숨기는 방식은 사용하지 않는다.

### 5.2 목표 계층과 소유자

| 소유자 | 책임 | 금지 |
|---|---|---|
| 기존 `HeadlessCombatEffectLogic` | 효과 종류/복합 효과/투사체 진입·주기 조정. 하위 hit/vital 연산 호출 | 하위 객체가 이 dispatcher를 역참조 |
| 신규 제안 `HeadlessCombatHitPipelineLogic` | 일반 타격의 IFrame→판정→BeforeHit→적용→AfterHit 순서를 조정 | 계산식·개별 스킬 수치 복제 |
| 기존 `HeadlessCombatDamageResolutionLogic` 확장 | 피해 수정값·판정·확정 피해/보호막/MP 적용 및 파생 타격 하위 경로 | Monster/Unique 실행기, 원래 Effect dispatcher 호출 |
| 신규 제안 `HeadlessCombatVitalEffectLogic` | 회복·보호막·상태·일시 buff의 공통 적용 | 액티브 스킬 선택/실행, 화면 연출 객체 호출 |
| 신규 제안 `CombatManaStateLogic` | MP 증감, 기존 timed bonus/만료, 초→tick, passive cue 제한의 공통 상태 연산 | Unique/Monster cast·Effect dispatcher 호출 |
| 기존 `PlacementCombatManaLogic` | 초기 loadout 준비와 발동 가능 여부·시전 조정 | 하위 공용 상태 연산의 두 번째 구현 |
| 신규 제안 `UniqueSkillEffectPolicyLogic` | `States/BehaviorKey`, 행동별 damage modifier, 초과 회복 보호막의 계산 계약 | 실제 타격 실행·상위 Unique executor 호출 |
| 신규 제안 `MonsterSkillPassiveLogic` | Monster의 passive 초기화/BeforeHit/AfterHit/AfterAction 및 그 공통 buff/status 반응 | 일반 Monster active Strike나 상위 Effect dispatcher 호출 |
| 기존 `MonsterSkillCombatLogic` | Monster active Strike·타깃/연타·DOT tick 조정 | 원래 Effect dispatcher의 일반 API를 다시 호출 |
| 기존 `UniqueSkillEvolutionCombatLogic` | 고유 스킬 cast/tick/기존 proc 순서. 파생 피해와 vital 하위 연산 사용 | 일반 hit pipeline 또는 원래 Effect dispatcher를 역참조 |

이 표는 새 파일을 일괄 생성하라는 지시가 아니다. 기존 적절한 하위 소유자가 있으면 재사용한다. 다만 `HeadlessCombatDamageResolutionLogic`을 다시 만능 스킬 처리기로 만들지 않고, 선언된 책임별로 이동한다.

목표의 핵심 DAG:

```text
Effect dispatcher / Mana 시전 조정
  ├─ Monster active executor → 일반 HitPipeline
  ├─ 일반 HitPipeline
  │    ├─ 공통 DamageResolution
  │    ├─ MonsterPassive → 파생 DamageResolution / Vital
  │    └─ Unique executor의 후속 반응 → 파생 DamageResolution / Vital
  └─ Unique cast/tick → 파생 DamageResolution / Vital

DamageResolution / Vital
  → UniqueEffectPolicy, ManaState, 공통 공식·대상 조회·기하·결과 cue
  (어떤 경로로도 Effect/HitPipeline/Monster active/Unique executor로 돌아가지 않음)
```

공통 연산이 구체 스킬을 알아야 하는 대신, **상위 hit orchestration이 필요한 hook을 연결**한다. 기존 두 스킬군 내부의 새 behavior는 자신의 모듈/데이터에서 추가하고, 공통 HP·보호막·MP 연산을 다시 고치지 않도록 한다. 새로운 hook 종류가 필요하면 명시적 상위 연결 계약을 변경하며 무제한 문자열 dispatch나 전역 service locator로 숨기지 않는다.

### 5.3 구체적 메서드 이동

**A. MP/시간/연출 신호의 하위 연산을 먼저 분리한다.**

`PlacementCombatManaLogic`의 `SecondsToTicks`, `PushPassiveCue`, `ApplyTimedBonus`, `TickPassives`, `Gain`, `OnDamage`를 `CombatManaStateLogic`으로 옮긴다. MaxMp/DamageDealtGain/DamageTakenGain의 실제 단일 소유자도 같이 옮기거나 기존 정본을 조회한다. 두 클래스에 수치를 복제하지 않는다.

Unique/Monster/DamageResolution은 이 하위 연산만 호출한다. `PlacementCombatManaLogic.Initialize/TryCast/ExecuteSkill`는 시전 조정 책임으로 남긴다. 기존 외부 호출 호환 wrapper는 일시적으로 하향 위임할 수 있으나, 하위 연산자가 wrapper를 사용하면 완료하지 않는다.

**B. Unique의 공용 상태·보정 계산을 분리한다.**

`BehaviorKey`, `States`, `ModifyDamage`를 새 순수 Policy로 이동한다. `StateOverheal`은 “각 단계가 요청하는 보호막량/소유 표식/만료” 계산과 “실제 stack 삽입·cue” 적용을 구분한다. Policy는 이전 단계를 적용한 뒤의 현재 global shield 여유를 인자로 받아 계산하고, Vital 계층이 순서대로 실제 적용한다.

`States`가 반환하는 battle 작업 상태와 Catalog의 방어적 DTO는 구분한다. 동일 battle의 상태를 수정해야 하는 내부 helper를 무조건 deep-copy로 바꿔 효과가 사라지게 하지 않는다. 반대로 다른 battle/session의 상태는 공유하지 않는다. 현재 코드가 사용하는 `family`와 `behaviorKey` 조건을 옮기는 김에 임의 정규화하지 않는다. 그 차이를 고치려면 별도 기능 수정 근거가 필요하다.

**C. 순수 피해·vital 적용을 내린다.**

`HeadlessCombatEffectLogic.ResolveDamageKindModifiers`, `ApplyDamageKindHitResult`의 공통 연산을 기존 DamageResolution로 이동한다. 그 안의 Unique 상태 조회/보정은 새 Policy, MP 증감은 새 ManaState를 사용한다. IFrame·명중/치명타 난수·보호막 흡수·피해 수치·보스 기여·MP root·넉백·자가회복의 원래 적용 순서를 보존한다.

`ApplyHealKindEffect`, `ApplyStatusKindEffect`, `ApplyBuffKindEffects`의 실제 적용 부분은 Vital로 내린다. 상태/회복 계수·초과 회복·shield cap·cue 생성은 단일 구현을 유지한다. 원래 `ApplyEffect`를 경유할 때 실행되던 target/depth/eligibility/range 검사는 공용 진입 정책으로 추출하여 같은 위치에서 호출한다. 낮은 damage 함수로 직행해서 그 검사를 건너뛰면 안 된다.

현재 `HeadlessCombatTargetSelectionLogic` 등 순수 하위 선택 소유자를 재사용할 수 있는지 먼저 확인한다. 해당 클래스가 다시 상위 초기화/시전 경로로 이어지면 필요한 순수 조회만 별도 하위 모듈로 분리한다. 이 조건을 검사 없이 “기존 helper니까 안전하다”고 가정하지 않는다.

**D. 파생 타격의 하위 진입을 만든다.**

제안 `DamageResolution.ApplyDerivedDamage(context)`는 **이미 `evolutionDerived=true`로 확인된 내부 요청에만** 사용한다. 기존 일반 파이프라인과 같은 IFrame·판정·hit serial·확정 피해·MP 처리를 실행하되, 원래 즉시 return하던 Monster/Unique proc hook만 호출하지 않는다. `monsterDerived`만 참인 타격은 이 경로로 보내지 않는다.

Unique `Damage`, Monster DOT/STORE의 해당 call site를 이 경로로 옮긴다. reflection이 명중/치명타 난수 추첨을 건너뛰는 기존 조건, root별 방어자 MP 지급, 살아 있는 대상 판단을 그대로 유지한다. 잘못된 내부 call site는 테스트에서 차단한다. 새 정상 입력에 오류를 내서 게임을 바꾸는 것이 아니라 올바른 경로 배정을 증명한다.

**E. Monster passive와 active를 나눈다.**

`BeforeHit`, `AfterHit`, `AfterAction`, passive 초기화와 공통 `Buff/Status/Cue`를 MonsterPassive에 모은다. STORE 추가 피해는 D의 하위 파생 연산을 사용한다. Monster active의 `Strike`는 일반 HitPipeline을 호출한다. Buff/Status는 Vital/하위 신호로 내려가므로 MonsterPassive→Effect dispatcher 순환이 사라진다.

Unique가 호출하는 Monster `AfterAction`도 새 Passive 소유자로 변경한다. 단일 MONSTER_STRIKE, 다중 target, chain, support branch의 기존 의미를 보존한다.

**F. 일반 타격 orchestration을 연결한다.**

`HeadlessCombatHitPipelineLogic.ApplyDirectDamage(context)`에 기존 `ApplyDamageKindEffect`의 hook 순서를 옮긴다. Effect dispatcher의 DAMAGE, Monster active Strike, Mana의 일반 공격 경로가 이 소유자로 합류한다. 일반 효과 진입을 거치던 경로에는 C의 target 검사를 유지하고, 이미 판별된 단일 hit 내부 경로는 원래 호출 계약에 맞게 구분한다.

중요한 원래 순서:

```text
IFrame 확인 → damage modifier/명중·치명타 → MISS면 종료
→ beforeHp 확보 / monsterHitSerial 증가
→ Monster BeforeHit
→ 공통 피해·보호막·MP 적용
→ Monster AfterHit 및 그 안의 즉시 파생 피해 완료
→ 그 시점의 HP로 Unique actualHp 인자를 다시 계산
→ Unique AfterHit: 방어 단계 반응 → 공격 단계 반응
```

Monster AfterHit 전에 계산한 actualHp를 Unique 단계에 그대로 재사용하지 않는다. 현재 코드는 Monster 후속 피해까지 끝난 뒤 HP 차이를 다시 읽는다. 반사 피해로 공격자가 사망하면 뒤의 고유 공격 proc 판단도 그 상태를 보아야 한다. 모든 파생 피해를 틱 끝으로 미루는 큐로 바꾸면 이 순서가 깨지므로 금지한다.

**G. 간접 순환의 탈출 경로까지 검사한다.**

`PlacementCombatGridLogic.InitializeUnits`는 현재 Mana 초기화를 호출한다. 하위 스킬/공식이 같은 Grid의 Distance/Cell을 쓰면 새 계층에서도 간접 순환이 생길 수 있다. 필요하면 순수 `EnsureGeometry/Cell/Distance/Neighbors`를 **신규 제안 `PlacementCombatGeometryLogic`**로 내리고, 배치·시전 초기화는 기존 상위 조정에 남긴다. 실제 거리 cache는 하나만 유지하고 타깃별 전체 복사나 매번 새 계산을 추가하지 않는다.

공유 보스 Policy와 Grid의 좌표 조회, `HeadlessCombatUnitTargetLogic`의 생성/조회 혼합도 동일하게 확인한다. 필요한 순수 `GetUnitById/HasAllyBelow`만 신규 하위 query 소유자로 내리는 것은 허용하되 unrelated targeting/보스 규칙 전체 재작성을 하지 않는다. 관련 전이적 경로를 기존 의존 추출기로 확인한 뒤 실제 필요 범위만 확정한다.

### 5.4 보존해야 하는 관측 값

| 분류 | 비교 내용 |
|---|---|
| 난수 | seed, 추첨 횟수, 추첨 위치·순서, 명중/치명타 결과. 새로운 handler 정렬 때문에 추가 추첨 금지 |
| 생존/피해 | hit별 HP, shield stacks/소유자/만료, 사망 시각, overkill의 기존 통계 처리 |
| 자원 | MP 증가/소모, root별 중복 차단, mana seal, 시전/행동 대기 상태 |
| 스킬 | 고유/전승 stage, 사용 순서, passive 사용 표식, cooldown, DOT/field/link/event 예약 |
| 시간 | STEP_MS, FindNextRelevantTick 결과, timer/deadline, 동일 tick의 반사·회복·사망 순서 |
| 공개 기록 | cue 타입·순서·tick·대상·내용, 전체 replay/report, 전투 결과·보상·기여도 |
| 상태 보존 | 임시 `unit.evolution`/`resolvingSkill` 교체·복원, 다른 대원/다른 battle 격리 |
| 비용/성능 | 전투 때문에 늘어난 저장·조회 0. 동일 결과라도 CPU·할당량·메모리 피크 급증은 별도 실패 |

`DamageEffectScratch`·defender scratch를 중첩 파생 호출 너머로 그대로 빌려 두지 않는다. 부모가 이후에도 써야 하는 값은 필요한 scalar/작은 결과만 보존하고, full battle clone을 도입하지 않는다. 이동 중 scratch 수명이 바뀌지 않았는지 중첩 proc 사례로 확인한다.

### 5.5 검증 및 도입 순서

**4-A. 변경 전 실제 코드로 기준을 만든다.** 기존 스킬·전투 fixture와 동결 입력을 실행해 전체 결과를 보존한다. 새로운 테스트가 직접 기대 결과를 만들어 놓고 자기 결과와 비교하는 방식은 금지한다. 원래 소스 실행 결과와 신규 소스 실행 결과를 대조한다.

**4-B. A/B의 하위 helper를 추출한다.** 난수/효과 실행은 옮기지 않은 상태에서 helper 호출만 바꿔 검증한다. 검토 단위가 작아야 실패 시 원인을 좁힐 수 있다.

**4-C. C/D의 공통 값 적용·파생 경로를 이관한다.** 파생 차단 조건의 positive/negative 시험을 먼저 통과시킨다. 그 다음 Monster/Unique call site를 전환한다.

**4-D. E/F의 passive/일반 hit 연결을 전환한다.** 전체 명중/반사/회복·타겟·스킬 소비 순서를 대조한다. old/new 전투를 실서비스에서 둘 다 실행하는 검증은 하지 않는다. 비교 실행은 독립된 호스트/Maker 시험 상태에서 한다.

**4-E. G의 전이적 그래프를 닫고 최종 시험한다.** 선택한 공통 연산↔실행기 폐쇄 범위에서 순환이 없어야 한다. 다른 도메인의 오래된 UI 순환까지 고치는 작업으로 확대하지 않는다. 남은 관련 간접 순환이 있으면 직접 한 쌍만 없어졌다는 이유로 완료하지 않는다.

필수 조합 시험:

| 조합 | 주안점 |
|---|---|
| 일반 평타/일반 몬스터 스킬/첫 단계 고유 액티브 | 명중·치명타·연타·target/range 검증과 일반 hook 호출 유지 |
| `evolutionDerived=true`, `monsterDerived=true` 각각 및 조합 | 파생 차단 조건을 서로 혼동하지 않음 |
| 방벽 반사·STORE·보호막으로 HP 피해 0 | 순서·MP·통계·다음 proc 동일 |
| 반사로 공격자 사망 | 이후 공격 proc/회복이 원래 순서와 결과를 유지 |
| 다중 전승 고유 스킬·같은 계열 여러 단계 | stage별 상태/반사/저장량 분리 |
| vitality 초과 회복·global shield cap | stage별 순차 적용과 공용 상한 유지 |
| DOT·연계·chain·resonance 예약 | 기존 정렬·이벤트 생성·deadline·root ID 동일 |
| MONSTER_STRIKE의 support/knockback/primaryOnly | 공통 target gate를 우회하지 않음 |
| 공유 보스 여러 파티 | hostility·party별 hit 간격·기여·위협 target 동일 |
| 배치 준비→실행→중단→다음 전투 | 이전 battle의 scratch/state/cue 누출 0 |
| old run/replay 복원 | 재시뮬레이션 없이 기존 기록 보존. 현재 스킬 선택으로 과거 결과 변경 금지 |

기존 필수 시험: `tools/msw/tests/exploration/monster_skill_regression.py`, `monster_skill_duration_regression.py`, `monster_skill_scheduler_regression.py`, `monster_book_effect_delivery_regression.py`, `inherited_unique_combat_regression.py`, `unique_behavior_extension_regression.py`, `combat_healing_liveness_regression.py`, `combat_evolution_deadline_regression.py`, `shared_boss_incremental_regression.py`; 전승 연결은 `tests/lifecycle/unique_selection_inheritance_regression.py`.

신규 제안: `tests/exploration/combat_effect_boundary_regression.py` — 일반/파생 경로와 hook 순서, 다중 stage, 중첩 scratch 사례. 구조는 기존 extractor에 신규 금지 의존/폐쇄 범위 검사를 추가한다. 실제 behavior 시험을 정규식 검사만으로 대체하지 않는다.

### 5.6 밸런스 시뮬레이터·캐시와의 연결

새 mLua 클래스가 들어오면 공용 하네스의 실제 로드 의존성, 동결 source manifest, 전투 provider source fingerprint에 포함한다. 기존 snapshot에 없는 클래스를 현재 live tree에서 조용히 가져오는 fallback을 만들지 않는다.

동일 결과가 증명된 순수 이동 때문에 저장된 게임 규칙 버전/과거 replay를 강제로 바꿀 필요는 없다. 그러나 **소스 fingerprint는 실제 코드가 바뀌면 바뀐다.** 이전 bank/캐시를 새 소스와 같다고 속이지 않고 기존 무효화·검증 절차를 따른다. 캐시 무효화와 게임 규칙 변경을 구분한다.

### 5.7 4번 완료 조건

지정한 전투 실행/공통 연산 폐쇄 범위에 직접·간접 순환이 없고, 하위 연산이 전체 상위 context/실행 callback을 보관하지 않으며, 기존 결과·난수·cue·deadline·MP·기여도·저장 출력이 같아야 한다. 검사 예산을 올리거나 결과 hash에서 순서·피해 세부 필드를 빼서 동등하게 보이게 하지 않는다.

---

## 6. 공통 등록·검증·문서·롤백 계획

### 6.1 등록과 도구 수정의 경계

신규 mLua는 `RootDesk/MyDesk/`의 책임에 맞는 폴더에 둔다. `.codeblock`을 직접 작성·편집·삭제하지 않는다. 공개 method/property/ExecSpace 변화가 있으면 Maker Refresh를 통한 실제 등록, build, 대표 호출을 확인한다. 파일 쌍 존재만으로 등록 성공을 주장하지 않는다.

작성 시 확인한 `SharedBossClockSupportLogic`의 Support 계약 누락, 저널 두 클래스의 역할 등록 누락은 실제 책임에 맞춰 등록한다. 신규 클래스도 같은 변경에서 `class_roles.csv`와 필요한 `support_contracts.csv`를 갱신한다. 이때 `SUPPORT`를 wildcard처럼 쓰거나 새 예외로 의존성 위반을 허용하지 않는다.

새 회귀는 `tools/msw/tests/test_catalog.json`과 README에 등록한다. 새 소스가 필요한 하네스는 실제 코드를 로드하도록 최소 수정한다. 기존 실패를 감추기 위해 테스트를 삭제하거나 계산/저장 함수를 모조 성공으로 대체하지 않는다.

### 6.2 검증 실행 예시

다음은 **구현 때 실행할 명령 예시**다. 본 계획 작성에서 실행한 테스트 결과가 아니다. PowerShell 5.1에서 명령을 각각 실행하며 최초 실패를 확인한 뒤 후속 검증 여부를 결정한다.

```powershell
# 전체 구조 진입점: 기존 실패와 새 실패를 별도 비교한다.
node tools/msw/architecture_contract_regression.cjs
node tools/msw/inventory/architecture_inventory.cjs --summary
node tools/msw/audit_release.cjs

# 1번: 대표 저장 경계. 필요 의존성은 기존 호스트 설치/하네스 계약을 따른다.
python -B tools/msw/tests/storage/exploration_buffered_checkpoint_regression.py
python -B tools/msw/tests/storage/exploration_journal_checkpoint_regression.py
python -B tools/msw/tests/storage/live_inline_checkpoint_credit_regression.py
python -B tools/msw/tests/storage/account_layout_lifecycle_regression.py
python -B tools/msw/tests/exploration/takeover_cancel_regression.py

# 2번
python -B tools/msw/tests/ui/operator_workspace_regression.py
python -B tools/msw/tests/ui/operator_tools_navigation_regression.py
python -B tools/msw/tests/ui/operator_form_payload_regression.py

# 3번
python -B tools/msw/tests/exploration/mutation_entry_contract_regression.py
python -B tools/msw/tests/exploration/mutation_gameplay_regression.py
python -B tools/msw/tests/ui/mutation_difficulty_editor_regression.py
node tools/msw/dataset_generation_regression.cjs

# 4번
python -B tools/msw/tests/exploration/monster_skill_regression.py
python -B tools/msw/tests/exploration/inherited_unique_combat_regression.py
python -B tools/msw/tests/exploration/shared_boss_incremental_regression.py
```

비용 probe 출력은 프로젝트 밖 임시 폴더의 **새 파일**에 만든다. 같은 파일 덮어쓰기나 과거 증거 재작성은 하지 않는다.

```powershell
$evidence = Join-Path $env:TEMP ('de-architecture-credit-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $evidence | Out-Null
python -B tools/msw/probes/credit_journal_lifecycle_probe.py --output (Join-Path $evidence 'current-optimized.json')
```

`credit_journal_lifecycle_probe.py`는 기존 BOSS 호스트 lifecycle 측정 도구다. baseline과 candidate의 각각 고정된 source tree에서 동일 옵션으로 실행한다. `--legacy`를 붙여 예전 writer를 비교 기준으로 만들거나 `--step-wait-ms`를 늘려 분당 값을 낮추지 않는다. 다양한 directive/실제 ×4/동시 사용자 판정은 기존 full-flow/source-timed 도구의 지원 범위를 확인하여 별도 실시한다. 호스트 도구에 native 과금 확인을 했다는 표시를 넣지 않는다.

### 6.3 전체 감사가 이미 실패할 때의 판정

전체 audit의 현재 기존 실패를 한 번 기록한다. 이 작업의 완료 조건은 해당 네 경계의 지정된 위반 제거, 새 위반 0, 관련 기능/비용 회귀 통과다. 관련 실패를 “기존에도 많다”는 이유로 방치하지 않는다. 반대로 unrelated 오래된 위반 전부를 고치기 위해 범위를 넓히지 않는다.

최종 보고에는 `전체 audit: PASS/FAIL`, `이 작업 범위: PASS/FAIL`, `기존 실패`, `신규 실패`, `미실행`을 각각 표시한다. 일부 검사 통과를 전체 릴리스 green으로 표현하지 않는다.

### 6.4 Maker 및 실제 환경 확인

- 신규 공개 표면은 Stop→Refresh→build 로그→Play→대표 실행의 실제 도구 결과로 확인한다. 호스트 Lua 통과로 Maker 통과를 대신하지 않는다.
- UI는 Navigate 완료/소유권 확인 후 대상 페이지와 요청 상태를 검사한다. 화면 왕복 후 버튼 연결도 확인한다.
- 저장은 실제 native 호출의 성공·실패·페이지·크기 관측을 남긴다. 테스트 환경·게시 환경·실계정 여부를 구분한다.
- 실제 데이터 write 검증은 기존 허용된 격리 테스트 계정/범위에서만 한다. 계획 문서 작성 권한으로 실계정을 조작하지 않는다.
- 공식 MSW DataStorage 문서에서 현재 함수별 비용/한도·지원 API를 확인한 근거와 확인일을 기록한다. 이번 웹 조회는 관련 공식 문서의 제목/갱신 표면만 반환하여 상세 현재 quota를 검증한 근거로 쓰지 않았다.

### 6.5 되돌림 조건과 방법

| 변경 | 되돌림/중단 조건 | 방법 |
|---|---|---|
| 1-R 경계 분리 | 동일 조건 비용 증가, 새 I/O, cache 유실, 복구/ACK 불일치 | 해당 변경 단위만 기준 사본과 비교해 복원. 이미 존재하던 저널·계정 묶음 최적화는 제거하지 않음 |
| 1-O 후보 | 비용 구간 절감 없음, 다른 그룹/피크 악화, CPU/메모리 부하 부적합 | 새 후보 선택만 비활성화/기각. 이미 쓴 형식의 reader는 유지 |
| 2 UI 분리 | 중복 mutation, 잘못된 대상/승인, 늦은 응답 표시, 버튼 유실 | 해당 업무의 로컬 연결을 이전 검증된 구현으로 복원. 서버 operation·감사 기록 삭제 금지 |
| 3 데이터 이관 | 기존 정의/요일/옵션/진입 결과 차이, 일반 pool 예상 외 drift | 새 데이터/소비자 변경을 같은 배포 단위로 복구. 기존 저장 ID/run 원문 손대지 않음 |
| 4 전투 분리 | 첫 RNG/cue/HP/상태/deadline 불일치 | 마지막 작은 이동 단위까지 복구해 첫 차이를 조사. 허용 오차를 키우거나 버전만 올려 통과 금지 |

“롤백”은 현재 작업자의 변경을 선택적으로 복원하는 뜻이다. 사용자의 기존 dirty 상태 전체를 Git HEAD로 초기화하는 뜻이 아니다. 데이터 형식을 이미 쓰기 시작한 경우에는 새 선택을 끄더라도 새 형식을 읽고 완료할 수 있는 최소 호환 코드를 유지한다.

### 6.6 최종 문서 갱신 대상

구현 후 `Docs/Architecture_Guide.md`, 관련 `Docs/GDD_Appendices/02_DB_Table_Spec.md`, `17_Runtime_Implementation_Contract.md`, `18_Technical_Design_Document.md`, 실제 콘텐츠/데이터 편집 안내, 테스트 안내를 맞춘다. 현재 크레딧 계획·구현 보고서는 그 결과가 재현된 범위만 최신화한다. 과거 ReviewEvidence/Archive의 당시 원문과 숫자를 소급 변경하지 않는다.

---

## 7. 최종 인수 체크리스트

| ID | 인수 조건 | 확인 자료 |
|---|---|---|
| C0 | baseline에 HEAD뿐 아니라 현재 dirty·신규 파일·플래그가 포함됨 | source manifest/diff/hash |
| C1 | 저장 상태 컴포넌트·Codec·Storage가 Application을 역참조하지 않음 | 추출 그래프·정확한 caller 목록 |
| C2 | 일반 진행·정산·인계·복원·영수증 계약 유지 | 기존 실제 소스 호스트 회귀 + Maker 확인 |
| C3 | R 구조 단계의 비용 비증가 | 단계별 최종 물리 바이트/호출/비용 벡터 |
| C4 | O 추가 절감 후보가 현재 최적화 대비 개선됨 | 후보별 채택/기각 원장 |
| C5 | L ×4·이동60초·공유 그룹 한도가 충족됨 | 최신 최종 소스 실측. 미충족이면 별도 미완료 표기 |
| C6 | 운영 UI의 요청·초안·승인·cursor에 단일 소유자가 있음 | 소유권 표와 cross-write 검사 |
| C7 | UI의 늦은 응답·재방문·mutation 불확실성 처리가 보존됨 | 실제 event/RPC 회귀와 화면 왕복 |
| C8 | 변이 정의/일정/선택지/매핑의 단일 정본이 있음 | master→generated drift 검사 |
| C9 | 기존 변이 결과 및 데이터-only 확장 가능성이 검증됨 | 동등성/6번째 정의/FK 실패 시험 |
| C10 | 공통 전투 연산↔실행기의 관련 간접 순환까지 제거됨 | closure 그래프/구조 회귀 |
| C11 | 전투 결과·RNG·cue·deadline·MP·stage 상태가 같음 | 전체 동결 결과·최초 차이 비교 |
| C12 | 신규 mLua/roles/tests가 실제 등록됨 | Maker build/호출, registry/catalog 검사 |
| C13 | 공용 도구·문서와 최종 소스가 일치함 | 테스트 manifest와 문서 diff |
| C14 | 기존 dirty·실계정·과거 증거를 임의 변경하지 않음 | 전후 상태 및 선택 변경 목록 |

최종 보고 형식은 “변경 파일·핵심 책임 변화·기존 동작 보존 근거·실제 테스트 수/결과·비용 변화·미실행/한계·롤백 조건”으로 한다. `R=PASS, O=미확정, L=FAIL` 같은 상태를 허용하되 이를 모두 해결했다고 포장하지 않는다.

---

## 8. 근거 위치와 해석 범위

아래는 이번 계획 작성에서 읽은 실제 소스/기존 보고서다. 경로는 저장소 상대 경로이며 줄 번호는 계획 작성 시점이므로 구현 후에는 메서드명으로 재확인한다. Core 도구가 제공한 번호 기반 출처이며 Library 파일 인용 마커는 아니다.

| 근거 | 확인 내용 |
|---|---|
| `Docs/Operations/Reviews/2026-09-24/Credit_Journal_Implementation.md` | 저널/독립 archive·기존 호환·호스트 시간 모델·검증 한계 |
| `Docs/Operations/Reviews/2026-09-24/Credit_Below_Ten_Followup.md` | 진행 18/78초 미해결, 이미 기각한 최적화 후보, 비용 분모 주의 |
| `Docs/Operations/Reviews/2026-09-24/Credit_Account_Storage_Implementation.md` | 현재 기록된 cycle Set65·진행 비용 유지·물리 묶음/ACK/호환 |
| `Docs/plan/2026-09-24_Credit_Halving_Implementation.md` 및 `2026-09-24_Credit_Account_Storage_Implementation.md` | 승인된 최적화 범위와 금지 사항 |
| `Docs/Operations/MSW_Responsibility_Boundary.md` | 플랫폼 소유권과 업무 저장/복구의 책임 경계 |
| `RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua:22–325, 339–614, 676–1029` | 저장 표현/명령 혼합, inline 비용 선택, peer Application·캐시 연결 |
| `RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua:702–948` | 준비·확정·overflow·validation에서 상위 호출, 캐시 상태 |
| `RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua:41–96` | 출발 Support의 Live Application 호출 |
| `RootDesk/MyDesk/Exploration/Application/ExplorationSettlementApplicationLogic.mlua:381–443` | 정산의 Live session 조회/전리품 materialization 연결 |
| `RootDesk/MyDesk/Shared/Storage/ExplorationJournalStorageLogic.mlua:68–110, 180–265` | read context·저널 준비·컴포넌트 `_T` 직접 수정·삭제 |
| `RootDesk/MyDesk/Shared/Storage/ExplorationCheckpointStorageLogic.mlua:5–308, 312–559` | 순수 검증과 I/O, 불변 body-before-owner·청크/복원 계약 |
| `RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua:106–164` | PASS_THROUGH인 PendingJobs도 최종 packed 가능 |
| `RootDesk/MyDesk/Shared/Persistence/PersistenceAccountLayoutLogic.mlua:9–197` | 그룹 mapping·confirmed raw·Prepare/Acknowledge |
| `RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua:419–616` | 최종 owner 제출·layout/영수증·부분 ACK·generation·정리 |
| `RootDesk/MyDesk/Operator/UI/OperatorWorkspaceUILogic.mlua:130–249, 415–438, 781–793, 1689–1835` | 페이지/초안 복원과 다른 UI 상태 쓰기, 중앙 결과 분기 |
| `RootDesk/MyDesk/Operator/UI/OperatorPlayerManagementUILogic.mlua:42–160, 287–409` | 요청·snapshot 재조회·승인/commit·Workspace 역참조 |
| `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenRequestSessionLogic.mlua:5–63` | 단일 in-flight·기본12초·응답 단회 소비·닫힘 계약 |
| `RootDesk/MyDesk/Exploration/Catalog/DungeonCatalogLogic.mlua:355–389` | Catalog→MutationSchedulePolicy 호출 |
| `RootDesk/MyDesk/Exploration/Policy/MutationSchedulePolicyLogic.mlua:12–94` | 현재 정의·요일·ID·표시 원본 |
| `RootDesk/MyDesk/Exploration/Policy/MutationDifficultyPolicyLogic.mlua:5–220` | 점수/옵션/표시/alias/config/freeze 계약 |
| `master/live_dungeon_catalog.json`, `master/manifest.json`, `tools/msw/builders/lib/live_dungeon_catalog.cjs:7–129` | 일반 던전 정본·지원 등급/그래프·생성기 제약 |
| `RootDesk/MyDesk/Combat/Domain/HeadlessCombatEffectLogic.mlua:455–682` | 판정·MP·Monster→Unique hook 순서·반복 HP 차이 계산 |
| `RootDesk/MyDesk/Combat/Domain/MonsterSkillCombatLogic.mlua:28–112, 164–267` | active 일반 hit와 DOT/STORE 파생·passive 경로 |
| `RootDesk/MyDesk/Combat/Domain/UniqueSkillEvolutionCombatLogic.mlua:165–188, 391–597, 820–914` | 파생 guard·동기 chain/proc·stage별 반사/초과회복 |
| `RootDesk/MyDesk/Combat/Domain/PlacementCombatManaLogic.mlua:9–228` | 하위 상태와 시전 조정 혼합 |
| `RootDesk/MyDesk/Combat/Domain/PlacementCombatGridLogic.mlua:10–84` | 기하 helper와 Mana 초기화가 같은 클래스에 있는 간접 연결 |

**이번 산출물의 한계:** 실제 소스·기존 기록을 읽어 구현 계획을 작성했다. 계획의 신규 API를 구현하거나 신규 비용 절감률을 측정하지 않았다. 위 테스트 명령은 실행 계획이며 새 PASS 결과가 아니다. 현재 소스가 계속 변경되고 있으므로 실제 구현 전 기준을 다시 고정해야 한다.
