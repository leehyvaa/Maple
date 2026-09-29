# DungeonExplorers Stage3 잔여 검증 실행 계획서

## v1.1 — 2026-09-27 실행 상태·인계 갱신

- 작성일: **2026-09-27, KST**.
- 작업공간: `C:\DungeonExplorers`.
- 정책 기준: [Stage3 v4.1](DungeonExplorers_DB_Set_Optimization_Stage3_Plan_20260925.md).
- 승계할 실행 명세: [미완료 통합 검증 보완 계획](DungeonExplorers_DB_Set_Stage3_Integration_Completion_Plan_20260926.md), 특히 §5–16과 최신 §18.
- 기존 실행 대장: [experiment-state.json](../Operations/ReviewEvidence/2026-09-25/db-set-stage3/experiment-state.json), [README](../Operations/ReviewEvidence/2026-09-25/db-set-stage3/README.md), [coverage-map](../Operations/ReviewEvidence/2026-09-25/db-set-stage3/coverage-map.json).
- 현재 진입점: [stage3_integration_completion_probe.py](../../tools/msw/probes/stage3_integration_completion_probe.py). **또 다른 전체 lifecycle runner를 처음부터 만들지 않는다.**
- 이 문서의 §1–18은 최초 v1.0 실행 명세를 보존한다. **2026-09-27 실제 실행 결과·수정·증거·재개 위치는 §19가 최신 기준**이며, 과거의 “미실행” 문구나 nextCaseId=IC-HANDOFF보다 §19를 우선한다.

> **최신 상태는 §19.9(종료 기록, v1.2)이다.** 호스트 범위는 닫혔다. IC-LIFE PASS, IC-FAULT 12셀 중 11셀, AUTO·MANUAL pair 사후 재확인 PASS. F-PREPARE 미완, IC-NATIVE BLOCKED_ENV, IC-BILLING UNMEASURED로 남는다. §19.1–19.8은 v1.1 인계 당시 기록이다.

## 1. 목적·우선순위·변경 권한

### 1.1 목적

이번 작업은 Ephemeral 정책을 다시 설계하거나 새 절감 가설을 개발하는 일이 아니다. 다음을 입증하는 **기존 구현의 검증 마무리**다.

1. 현재 제품의 J2·압축·버퍼·기록 저장 설정을 유지하고 Ephemeral writer만 다르게 한 비교인가?
2. 실제 명령·전투·획득·정산을 실행했고, 정규 타이머와 다른 계정 업무를 거쳐도 신형 진행이 저장되지 않는가?
3. 같은 정상 플레이 입력의 보상·경험치·부상·기록이 같고, 입장부터 결과 확인까지의 실제 저장 요청을 빠짐없이 집계했는가?
4. 같은 접속의 수동 전환, 접속 종료·새 접속, 저장 실패·응답 유실, 기존 저장판 공존이 승인된 계약대로 동작하는가?

우선순위는 **사용자 확정 정책 → [MSW 책임 경계](../Operations/MSW_Responsibility_Boundary.md) → 이 문서의 비교·증거 보정 → 상위 Stage3 정책과 기존 IC 요구**다. 이 문서는 기존 요구를 없애지 않는다. 상위 문서의 과거 PASS나 재개 위치와 충돌하는 부분만 본문의 보정 순서를 따른다.

### 1.2 고정 정책

| 대상 | 바꾸지 않을 규칙 |
|---|---|
| 일반 수동·live 자동 | 입장 비용·작은 헤더는 확정, 일반 진행은 해당 접속의 서버 RAM |
| 진행 중 포기·접속 종료 | 미정산 아이템·재화·XP 0, 이미 확정된 입장 에너지·티켓 미환불, 이어하기 없음 |
| 같은 접속의 자동→수동 | 실제 RAM 상태 그대로 인계. 작은 헤더·필요한 대원 제한·감사만 원자 저장 |
| 전투 중 전환 예약 | RAM only. 필수 ACK 후 비terminal이면 인계, 마지막 전투면 기존 정상 정산 |
| 정상 클리어·탈출·게임 안의 패배 | 기존 보상·XP·부상·이력·리플레이 계약 유지 |
| 이미 확정된 정산·영속 terminal 지급 근거 | 접속 종료를 이유로 0보상 포기로 덮지 않음. 중복 지급·재추첨 금지 |
| 기존 durable 판·리그 | 검증된 기존 writer/reader 유지 |
| 운영 writer | 기본 OFF 유지. 호스트 비교와 승인된 격리 검증만 별도 입력 |

Frozen Recipe, 오프라인 자동, 30% 재접속 salvage, 가방·XP 주기 저장, 전체 계정 지연 저장, RH/BL 추가 연구는 제외한다. 비용을 맞추려고 완료 기록·감사·필수 영수증을 삭제하거나 게임 진행을 늦추지 않는다.

### 1.3 실행 요청을 받았을 때의 수정 범위

기본 수정은 현재 Stage3 전용 프로브, 필요한 최소 재사용 helper/fixture, 관련 회귀, 기존 상태·README·coverage-map·계획의 실제 진행 기록이다. 공용 legacy probe 원본은 보존하고, 필요한 연결 차이는 Stage3 측 adapter로 제한한다.

실제 제품 결함이 정규 입력으로 재현될 때만 관련 `.mlua`를 최소 수정한다. 테스트 로더의 누락을 제품 기능 결함으로 오인하지 않는다. 제품 변경이 발생하면 관련 기획 문서의 충돌 부분만 갱신한다. 기존 dirty 변경·CSV·UI·리그·J2/B/M/R을 임의로 되돌리거나 일반 리팩터링하지 않는다.

금지: Git commit/push/stash/reset/clean, 다른 에이전트 중단, 실계정 쓰기, 승인 없는 운영 플래그·게시, 시뮬레이터 core/test/scenario 동결 위반, 전체/core/그룹/릴리스 감사 반복. 플랫폼 계정 lease·TTL·세션 소유권 잠금을 새로 만들지 않는다.

## 2. 인수 사실과 이번에 다시 열 부분

### 2.1 작성 시점의 코드·상태

현재 대장은 `integrationCompletion.executionStatus=IN_PROGRESS`, `currentCaseId=IC-MANUAL`, `nextCaseId=IC-HANDOFF`, `allRequiredHostEvidenceSatisfied=false`다. **직전 보고 자체도 전체 계획 완료 보고가 아니라 수동 한 유닛 완료 보고**다.

수동은 실제 `StartRun → ManualCommand → START_COMBAT/ACK → ClaimManual` 연결로 진전됐다. 공급 소진 패배도 유효한 정상 정산 사례다. 결과가 승리가 아니라는 이유로 버리지 않는다. 이중 저장 래퍼 제거, `_T` 격리, 실제 전환 진입점 사용, backend 반영 후 timeout을 모사한 기존 부분 증거도 의존성이 그대로면 재사용한다.

| 항목 | 확인된 근거 | 이번 조치 |
|---|---|---|
| 수동 압축 설정 | Stage3 `_manual_dispatch`의 `CodecMeter()` → 공용 기본값 `active_run_packed_8191=False` → 실제 코덱에 적용. 제품 선언은 true | RV-01에서 현재 설정으로 교정. 이전 비용을 현재 설정의 비용으로 인용하지 않음 |
| 자동 버퍼·저장 설정 | Stage3 baseline은 공용 `run_authored_live`의 `buffered=False/fixed=False/inline_writer=False` 기본 인자를 물려받음 | RV-01에서 실제 설정·저널 경로를 복원. 4,835 SET은 그 시험 설정의 기록으로만 보존 |
| 타이머 | 현재 `stage3ManualCall/stage3Call`은 두 시계를 2초 증가시키지만 due timer 실행을 연결하지 않음 | RV-02에서 등록된 실제 callback 실행과 원인별 I/O를 기록 |
| pair 비교 | `main()`은 두 arm을 각각 실행해 OK로 기록. 전체 경제 의미 비교 assertion이 없음 | RV-03에서 동일 corpus·의미상 trace·경제 결과·기록을 실제 비교 |
| 비용 범위 | `io_start`가 출정 뒤. GLOBAL은 별도 비계측 저장소. 자동 candidate는 정산 뒤 종료하고 baseline은 ACK까지 수행 | RV-04에서 입장 이전부터 같은 종료 지점까지 한 계측으로 연결 |
| 호출 수 이름 | `progressStorageCallCount`가 마지막 정산 호출까지 포함 | 일반 진행·terminal·ACK·정리를 별도 출력. 3 calls를 3 SET으로 읽지 않음 |
| 증거 파일 | 수동 `_181.json`, `_170.json`은 별도 실행이며 바이트 수·크레딧이 일부 다름 | 정확한 파일 해시와 수치 행을 연결. 다른 실행 숫자 혼합 금지 |
| 해시 경쟁 | `producer_hashes()`가 `tools/msw/**/*.py`까지 수집해 balance 생성물도 포함 | RV-00에서 입력 격리 또는 실제 비의존성 입증 후 범위 조정. 가드 전체 OFF 금지 |

탐색 위치: Stage3 프로브 91–95, 128–134, 269, 387, 410–413, 499–515, 599, 641–647, 670–769, 937–945, 1051–1058, 1061–1122, 1132–1193행. 공용 authored 프로브 574–578, 1176–1225행. 줄 번호는 작성 시점 기준이며 다음 실행에서는 함수 본문으로 대응한다.

### 2.2 과거 수치의 취급

`수동 진행49·정산130 → 진행0·정산34`, `자동 baseline4835`, `candidate terminal3 calls`는 **실제 연결의 일부를 관측한 자료**다. 이전의 고정 보상 합성 시험과 동일시하지 않는다. 다만 현재 압축·J2·타이머·완전 비용·pair 동등성이 미충족하므로 **현 제품 대비 확정 절감률과 전체 PASS에는 사용하지 않는다.**

과거 자동 표본의 terminal 세 요청을 합친 92 SET도 그 표본·해당 구간의 모델값일 뿐이다. 입장·GLOBAL·결과 확인이 포함된 한 판 전체 비용으로 승격하지 않는다. `41`, `35.94%`, `+3/+5/+6/+11/+12`도 예상 정답으로 쓰지 않는다.

수동 명령 23/22는 구형의 별도 Claim 1회 차이로 설명될 수 있다. 비교에서는 gameplay trace와 business trace를 분리한다. **명령 빈도와 골드271 일치만으로 모든 결과 동등성을 선언하지 않는다.**

### 2.3 작성 기준 해시

다음은 문서 작성 전에 읽은 파일을 특정한다. 미래 실행의 최신성을 보증하는 값은 아니다.

```text
tools/msw/probes/stage3_integration_completion_probe.py
35b37d34bd05a183547dabb6b8e2c7627a509329b5acac945bc07ec357789320
tools/msw/probes/credit_authored_exploration_flow_probe.py
343eae152487c6abba37c6c0d923908ae1ec1ed6414208af273aca1442fbf392
tools/msw/probes/credit_full_flow_probe.py
716463e35c3cca9e38241a125b1ad48972cf92c8e1c58182a346e1eee8581281
Docs/plan/DungeonExplorers_DB_Set_Stage3_Integration_Completion_Plan_20260926.md
5c3afbd5d735f968bd2fc19981f6d6b583c8554711959ce698d0e8017276a33a
Docs/Operations/ReviewEvidence/2026-09-25/db-set-stage3/experiment-state.json
43bec594ed37c40266ba23c4721b1ee856ef5faca8d2c6294f1ce5b8bab22cd1
```

## 3. 실행 순서와 기존 요구 대응

RV는 새 기능이나 새 전체 감사가 아니라 기존 IC-AUTO/MANUAL/03의 부족한 조건을 보완하는 관문이다. 아래 **16개 실행 단위**를 한 번씩 무조건 재실행하는 목록으로 해석하지 않는다. 유효 증거가 있으면 같은 요구에 연결한다.

| 실행 단위 | 작업 | 선행 조건 | 완료 판단 |
|---|---|---|---|
| RV-00 | 증거 분류·의존 입력 고정 | 시작 | 같은 비교 입력, 보존·변경·재사용 대장 |
| RV-01 | 현재 설정의 Baseline/Candidate | RV-00 | 실효값 동일, writer만 다름, 재로드 뒤에도 유지 |
| RV-02 | 두 시계·due timer 실행 | RV-00 | 실제 30초 callback·업무 원인·I/O 연결 |
| RV-03 | 읽기 전용 드라이버·의미 pair 비교 | RV-00 | 출발·행동·경제·기록 차이 검사 및 실패 가능 |
| RV-04 | 입장~결과 확인 전체 계측 | RV-00 | namespace·물리값·태그·응답·단일 이벤트·범위 완전 |
| RV-05 | 교정 AUTO→MANUAL 재캡처 | RV-01~04 | 두 정상 경로의 실제 연결·동등성·전체 비용 |
| IC-HANDOFF | 같은 접속 자동→수동→정산 | RV-05 | RAM 연속·헤더 원자 이동·단일 지급 |
| IC-L1 | 정상 퇴장 후 새 접속 | 교정된 실제 ACTIVE 입력 | 해당 판만 포기·다음 접속 중복 정리 없음 |
| IC-L2 | leave 없이 RAM 소실 후 새 접속 | 교정된 실제 ACTIVE 입력 | DB-only 실제 로드·ACTIVE 정리 1회 |
| IC-LOAD | 읽기·정리 실패 5셀 | L1/L2 | 안전 차단·실제 재로드·다른 업무 보존 |
| IC-FAULT | 인계·정산 실패/경합 | 대응 성공 경로 | 지정 지점 도달·주입·후속 불변식 |
| IC-LEAK | 주기·다른 업무·backup 누출 | RV-02/04, Handoff | 최종 decode 검사·일반 진행 쓰기0 |
| IC-LIFE | 연속·성장·기록 교체·다분대·결과 | 관련 성공 경로 | 기존 미충족 표본만 보완 |
| IC-CLOSE | 상태·원문·최종 범위 정리 | 가능한 호스트 단계 종료 | 항목별 실제 증거로 상태 계산 |
| IC-NATIVE | 승인된 Maker 정상 조작 | 환경·권한과 관련 호스트 경로 | 도구·정상 경로·로그·응답성 |
| IC-BILLING | 승인된 실제 사용량 관측 | 환경·권한 | 기존 EP-N03 조건의 비용/user-minute |

작업 구현은 RV-01~04의 공통 준비를 묶어 진행할 수 있다. **비싼 전체 실행은 그 준비가 끝난 뒤 자동 pair 1회부터** 한다. 설정 오류를 발견할 때마다 전체 자동/수동을 반복하지 말고 짧은 setup 검사로 먼저 잡는다.

RV-05 성공 뒤에는 기존 IC-HANDOFF부터 이어간다. 특정 실패 셀만 막히면 독립적인 다른 셀은 계속할 수 있으나, 선행 증거가 없는 셀을 PASS로 집계하지 않는다. Maker/billing 차단은 호스트 작업 중단 사유가 아니다.

## 4. RV-00 — 상태 정정·원본 보존·병행 변경 격리

### 4.1 원본과 증거를 보존한다

현재 runner·관련 helper·실행 상태·README·coverage-map·계획의 관련 구간과 Git diff를 고유 `%TEMP%/de-stage3-remaining-verification-<id>/`에 보관한다. 디렉터리 생성 성공과 원문 해시를 확인하고, 원래 이름을 덮어쓰지 않는다. 이전 TEMP 경로는 실제 존재할 때만 인수한다.

`ReviewEvidence`가 Git 제외인 것은 정상이다. 그렇다고 보관이 보장된 것은 아니다. 최종 증거로 사용할 원문은 실제 경로·해시·복구 위치를 대장에 연결하고, 폴더 전체를 강제 add하지 않는다.

상태를 수정할 때 IC-AUTO/MANUAL의 실제 제품 연결 성과는 `productPathReached=true` 등 별도 근거로 남긴다. 현재 설정의 공정한 pair 비용·타이머·동등성은 `NEEDS_REVALIDATION`으로 분리한다. 전체 계획의 `allRequiredHostEvidenceSatisfied=false`는 유지한다. 과거 PASS 로그를 삭제하지 않고 후속 재분류를 추가한다.

### 4.2 동일 입력을 보장하는 방법

가능하면 현재 dirty 작업본의 **실제 필요한 소스·카탈로그·하네스·fixture를 TEMP의 독립 root에 복사**하여 실행한다. `git archive HEAD`만으로 만들면 미커밋 Ephemeral 구현을 놓칠 수 있으므로 사용하지 않는다. 파일을 복사하기 전후 live 해시와 복사본 해시를 비교하여 일관된 스냅샷인지 확인한다. 복사 도중 관련 변경이 있었으면 해당 복사만 다시 준비한다.

실행 root에는 상대 경로 구조·필요한 NativeScript/설정·실제 import dependency를 유지한다. 모듈의 `ROOT`와 import 경로가 다시 live 프로젝트를 가리키지 않도록 확인한다. 미지원 모듈이나 데이터가 생기면 오류로 노출하고, 기본 객체로 보충하지 않는다.

전체 복사를 피해야 할 때는 실제 dependency manifest를 사용한다. 포함 대상은 로드된 `.mlua`, 그 의존 로직, 읽은 CSV, registry/config, Python import와 fixture다. 파일 추가·삭제도 해시에 포함한다. `balance/runs/snapshot_*`를 제외하려면 **그 실행에서 import·glob·자료 읽기의 입력으로 사용되지 않는다는 근거**를 남긴다. 재사용 helper의 동적 검색 범위를 바꿨다면 그 영향도 기록한다.

`producer_hashes()`를 `{}` 반환으로 대체하거나 전후 체크를 끄지 않는다. 공용 helper의 보수적인 범위는 그대로 두고 격리 복사본에서 검증하는 방식을 우선한다. 관련 없는 생성물 변동 때문에 기존 모든 PASS를 폐기하지 않는다.

### 4.3 증거 재사용 키

`sourceDependencyHash + fixtureHash + effectiveConfigHash + driverHash + clockPolicyHash + instrumentationHash + scopeId`가 재사용 기준이다. 문서만 바뀌면 게임 테스트를 다시 하지 않는다. 관련 제품 변경은 해당 경로만 무효화한다. 계측만 바뀌었고 완전한 raw 요청 원문이 있으면 저장 비용을 재집계할 수 있지만, **압축 OFF였던 실행을 계산만으로 ON 실행으로 바꾸지는 못한다.**

완료 조건: 원본이 실제 보존됐고, 비교가 사용할 한 입력 root와 해시가 고정됐으며, 재사용/재검증/미실행 항목이 분리돼 있다.

## 5. RV-01 — 현재 제품 설정을 정확히 물려주는 비교 구성

### 5.1 설정의 원천과 기대값

다음은 작성 시점 제품 선언값이다. 실행자는 시작 시 source와 승인된 명시적 override를 다시 읽어 manifest를 고정한다. **현재 호스트 제품 설정의 비교**이며, 알 수 없는 출시 환경의 실제 override까지 확인했다고 주장하지 않는다.

| 소유자 | 설정 | 작성 시 선언값 | 적용 시점 |
|---|---|---|---|
| PlayerSaveCoordinator | BufferExplorationEnabled | true | 입장·진행·타이머·정산 |
| PlayerSaveCoordinator | ExplorationCheckpointIntervalSeconds | 30 | 타이머 등록·발화 |
| PersistencePayloadCodec | EnableActiveRunV4Writes | true | 모든 Encode |
| PersistencePayloadCodec | EnableActiveRunV5Writes | false | 모든 Encode |
| PersistencePayloadCodec | EnableActiveRunPacked8191Writes | true | 전체/얇은 ActiveRun |
| PersistencePayloadCodec | EnableAccountPacked8191Writes | true | 계정 저장 |
| PersistencePayloadCodec | EnableRecordShapeWrites | true | 기록 저장 |
| LiveExplorationCheckpointStorage | InlineSessionWritesEnabled / FixedSessionWritesEnabled | true / true | 구형 초기화·저장 |
| LiveExplorationCheckpointStorage | JournalStartsEnabled / JournalInlineTailWritesEnabled | true / true | 실제 J2 경로 |
| LiveExplorationCheckpointStorage | RunRecordWritesEnabled / ReplaySegmentsEnabled / ReplayBodyReuseEnabled | true / true / true | 기록·본문 |
| LiveExplorationCheckpointStorage | InlineSessionBodyLimitBytes / JournalInlineTailLimitBytes | 49152 / 4000 | 원 admission 규칙 |
| LiveExplorationCheckpointStorage | ReplaySegmentThresholdBytes | 12000 | 기록 분할 |
| 실제 플래그 provider | EPHEMERAL_EXPLORATION_WRITER | baseline false / candidate true | 해당 실행의 유일한 정책 차이 |

B/M/R·정산 사실 통합·보관 용량·압축 work bound·응답 제한·계정 layout도 양쪽에서 유지한다. 사용된 설정의 정확한 소유 객체를 기록한다. 이름이 같은 미사용 application 필드를 만들어 값을 넣는 것은 설정 적용이 아니다.

### 5.2 수정 위치와 방법

1. Stage3 전용의 작은 `capture_effective_config(case)` / `assert_effective_config(case, expected, phase)` 같은 helper를 둔다. 이름은 제안이며 현재 존재하지 않는다. 실제 Lua 인스턴스의 값을 읽는다.
2. `_ephemeral_dispatch`와 `_manual_dispatch`의 `CodecMeter()` 기본 인자를 그대로 쓰지 않는다. 고정 manifest의 `active_run_packed_8191`, `account_packed_8191`, `record_shapes`, `active_run_v5`를 명시한다. 다른 호출자를 바꾸려고 공용 생성자 기본값을 수정하지 않는다.
3. 자동 baseline의 `run_authored_live` 호출은 `buffered/fixed/inline_writer`를 현재 의도한 값으로 명시하되, §5.3의 같은-VM 조건도 해결한다. **인자만 true로 바꾸고 실제 저장 참조가 구형 비저널 상태인 채면 J2 재현으로 인정하지 않는다.**
4. 출정 전에 `_ExplorationJournalStorageLogic`와 그 codec 의존성이 실제 로드됐는지 검사한다. `JournalStartsEnabled=true`여도 helper 누락 때문에 `CanStartJournal=false`라면 연결 실패다. 새 참조 종류와 원 writer 분기를 관측하고, 정당한 크기 fallback이면 실제 사유를 남긴다.
5. `_stage3_create_harness()`의 ‘그 외 모든 플래그 true’는 현재 제품 플래그의 증거가 아니다. 실제 OperationalFlag provider와 유효한 운영 문서 fixture를 사용하거나, 읽는 플래그별 값·원천을 확정한 host input을 제공한다. 권한 검사·제한을 무조건 true로 대체하지 않는다. 양쪽 fixture는 Ephemeral 값만 다르게 한다.
6. `_install_manual_products`, `_install_current_auto_policy`, `_install_settlement_products`, account hydration 뒤의 클래스 재로드가 설정을 덮지 않게 한다. 정산 의존성은 첫 명령 전에 모두 설치한다. 모든 제품 메서드는 실제 source-derived body를 사용한다.

### 5.3 한 판·한 VM과 안전한 출정 연결

현재 자동 baseline은 공용 `run_authored_live()`가 `prepare_cycle()`로 새 case를 만드는 경로를 재사용한다. 이는 출정부터 단일 VM이라는 요구와 다르다. Stage3 측에서 실제 출정 case/owner/store를 유지하고 구형 상태 accessor만 연결한다. 구형은 현재 메모리/저널 조회 계약대로 읽고 신형은 RAM accessor를 사용하되, 공통 command driver와 clock을 사용한다. 구형의 DB 조회를 관측용 편의로 매 step 추가한 경우 정상 비용과 분리한다.

수동 출정의 자동 fixture 입구 대체는 준비 단계의 **실제 StartRun 위임**으로 한정한다. `_manual_dispatch()`의 광범위한 `except AssertionError`는 제거하거나, 정확히 알려진 ‘자동 active key 후조건’만 code/발생 위치로 식별한다. source hash 실패·비용 부족·등록 도메인 오류를 함께 삼키지 않는다. 가능한 경우 원 출정 반환값을 보존하고 mode별 후조건을 수행해 예외를 정상 제어 흐름으로 쓰지 않는다.

실제 StartRun 성공, 정규 비용 차감, 작은 헤더/구형 상태 저장, runtime 존재를 별도로 assertion한다. **헤더가 있다는 이유만으로 출정의 모든 후조건이 성공했다고 간주하지 않는다.**

### 5.4 필요한 짧은 검증

입장 전·입장 직후·첫 명령 전·첫 timer 전·Claim 직전·결과 확인 직전에 실제 설정 snapshot을 남긴다. 경로 중 값이 달라지면 `CONFIG_DRIFT`로 중단한다. 판별 대상이 없는 신형 전용 실행에서도 codec 공통값은 확인하며, 쓰지 않는 저널 함수 호출을 억지로 만들지는 않는다.

검증기 자체의 작은 반례는 별도 VM에서 `packed=false` 또는 `buffered=false`인 잘못된 입력을 주어, 첫 비용 비교 전에 `BASELINE_CONFIG_MISMATCH`가 나는지 확인한다. 이 반례는 제품 성과 수치가 아니며 전체 게임을 돌릴 필요가 없다.

완료 조건: 양쪽 실효 설정의 차이가 writer 하나뿐이고, 필요한 J2·B/M/R helper가 실제 설치되며, 원치 않는 클래스 재로드·비저널 fallback·불특정 flag true가 없다.

## 6. RV-02 — 시계 증가와 실제 타이머 실행을 연결

### 6.1 공통 ClockDriver

현재의 ‘명령 전에 무조건 2초 더하기’를 양쪽 공통 clock driver로 모은다. 기존 2초 cadence를 재현 입력으로 유지할 수는 있으나 **호스트 가정**으로 표시한다. 실제 UI 재생·네트워크·DB 지연이나 SET/user/min 증거가 아니다.

실제 `PlayerDBManager`의 타이머 등록 경로를 확인하여 `_TimerService:SetTimerRepeat/Once/ClearTimer`의 최소 host 구현으로 콜백·주기·초기 deadline·취소 상태를 보관한다. 완전한 pre-dispatch corpus를 쓰는 정상 실행은 필요한 등록 메서드를 실제 source로 실행해도 되지만, 전체 bootstrap을 검증했다는 뜻으로 확대하지 않는다.

아래는 제안 절차이며 실행된 코드가 아니다.

```text
advance_to(target):
  현재 clock보다 과거면 실패
  target 이전/동일 시각의 활성 timer를 deadline, 등록순으로 처리
    deadline에 UTC와 ElapsedSeconds를 함께 이동
    timer-fired(reason, deadline, observed-time, callback-id) 기록
    원 callback을 정확히 한 번 실행
    반복 timer는 원 주기만큼 다음 deadline 이동; 취소는 존중
  target에 두 clock을 함께 이동
  정규 요청 실행
```

타이머와 요청이 같은 시각이면 위 순서를 고정해 양쪽에 동일 적용한다. 저장 중 `wait/yield`는 명령·timer가 가진 원 `OperationInProgress/WriteInProgress/Closing` 규칙을 보존한다. 단일 스레드 native callback 안에서 스스로의 저장 완료를 기다리는 퇴장을 재귀 호출하지 않는다.

### 6.2 실제 증거

30초 경계 앞뒤의 실제 ACTIVE 입력에서 다음을 남긴다: `timerRegistered`, `deadline`, `timerFired`, `callbackMethod`, callback 직전/직후 dirty keys·generations, 관련 eventId, businessReason. 30초 저장의 reason은 실제 `SaveExplorationCheckpoint → SaveDirtySerialized` 호출에서 채집한다. 임의 태그를 붙인 BatchSet을 타이머 저장이라고 부르지 않는다.

baseline에서 timer가 발화해도 dirty가 없다면 저장0이 정답일 수 있다. **1건/49크레딧을 정답으로 고정하지 않는다.** candidate는 실제 timer가 발화했고 해당 판의 진행을 저장하지 않았음을 보여야 한다.

### 6.3 최소 확인과 범위

타이머 자체는 29.9→30→30.1→60.1초 이동에서 등록 주기대로 정확한 callback 수와 취소 동작을 짧게 확인한다. 실제 값은 현재 등록 시작점을 기준으로 한다. 이 작은 clock 검사는 게임 시간을 늘려 얻은 경제성 표본이 아니다.

실제 AUTO/MANUAL pair에는 동일한 정상 cadence를 사용한다. 자연스럽게 30초를 넘는 기존 수동 표본을 활용하고, timer를 일부러 빠뜨린 test-input에서 완료 gate가 실패하는지 확인한다. 5분 발화·긴 대기는 IC-LEAK의 별도 검증이며 정상 분당 비용 분모에 섞지 않는다.

완료 조건: 두 시계의 delta 일치뿐 아니라 **등록→deadline→실제 callback→reason→I/O** 연결이 있고, timer 누락·중복을 검증기가 검출한다.

## 7. RV-03 — 드라이버와 두 실행의 의미 동등성

### 7.1 실제 드라이버를 유지하되 읽기 전용 조건을 확인

현재 수동의 preparedCombat→START_COMBAT→pendingBattle ACK, 노드 선택·미니게임·이벤트 흐름은 재사용한다. `_HeadlessCombatLogic:OnBeginPlay()`의 실제 초기화도 보존한다. 고정 규칙 때문에 공급 소진으로 끝난 표본을 성공 승리로 조작하지 않는다.

다음은 같은 ‘공개 선택지만 사용·게임 상태 직접 쓰기 금지’ 요구를 확인하는 제한된 보완이다.

- `stage3ManualDecide()`가 호출하는 `EnsureActivityToken(activity)`는 이름과 달리 토큰을 만들 수 있다. 제품이 이미 발급한 토큰을 읽어 전송하는 방식으로 제한한다. 토큰이 없으면 정규 진입/조회 계약으로 생성되는지 확인하고, driver가 임의 토큰을 보충하지 않는다. 기존 표본에서 no-op이었는지 여부와 일반 잠재 경로를 구분한다.
- BFS의 `GetBossNodeId/GetRunNeighbors/IsAvailableMove`는 서버 내부 전체 그래프를 읽을 수 있다. 해당 선택에 필요한 노드·연결이 실제 DTO/공개 지도에서 제공되는지 확인한다. 공개되지 않은 위치를 사용한 표본은 기능 검증용 host oracle로 명시하고 정상 사용자 대표 경로로 보고하지 않는다. 일반 비용 표본에는 공개 이웃과 관측된 방문 정보의 사전 고정 규칙을 쓴다.
- 미니게임 최고 점수는 미리 정한 합법 client input fixture로 사용할 수 있으나, 토큰·최소 진행시간·단계 검증을 우회하지 않는다. 평균 사용자 성능이라고 부르지 않는다.

decision 함수 호출 전후 실제 게임 상태가 불변인지 작은 관측 검사로 확인한다. driver 전용 탐색 메모리는 별도 host 객체에 둔다. 전체 상태 복사를 매 정상 step의 성능 비용으로 계산하지 않는다.

### 7.2 동일한 출발 corpus

기준 account producer의 결과를 **한 번 생성·검증·보존**하고 각 arm의 독립 VM/store에 같은 raw/논리 corpus를 제공한다. 두 번 별도로 생성하고 ‘동일 함수 호출’만으로 동일 입력이라고 주장하지 않는다.

manifest에는 account·catalog·던전·전략·game seed/초기 RNG·외부 snapshot·시간 정책·JSON 방식·native GUID 조건을 넣는다. 초기 계정 생성비용은 CYCLE 밖이지만 입장 validation과 차감부터는 CYCLE 안이다. 전체 논리 도메인은 현재 Registry 기준으로 수집한다. 개수를 13으로 하드코딩해 새 필수 도메인을 누락하지 않는다.

저장 업무의 GUID 호출 수 변화가 게임 seed를 바꾸면 원인을 드러내 `INPUT_NOT_EQUIVALENT`로 멈춘다. 출정 후 seed·획득 아이템을 고쳐 맞추거나 모든 GUID를 같은 상수로 바꾸지 않는다. 필요한 외부 seed 입력 통제는 실행 전에 native port의 실제 계약 안에서 고정하고 근거를 남긴다.

### 7.3 실제 Claim 앞의 terminal witness

ClaimAuto/ClaimManual 원 함수를 **한 번만 호출하는 관측 wrapper**를 첫 게임 명령 전에 설치한다. 원 반환값·예외·yield를 그대로 보존한다. 수동 `result.ephemeral=true`는 정산 표식으로 사용하지 않는다.

Claim 직전 다음을 캡처한다: 실제 runId·참여 대원·terminal 원인·필수 ACK 상태·현재 가방·누적 XP·부상 입력·입장 영수증·RNG, 호출 원인과 ordinal. Claim 뒤에는 실제 저장 commit·지급 결과·archive·헤더를 확인한다. RAM이 해제되기 전에 읽어야 하며 관측 때문에 정산을 다시 호출하지 않는다.

실제 Claim/전투/지급 호출0, 미terminal, 존재하지 않는 배틀 ACK, 누락 도메인 기본값 대체는 `HARNESS_CONTRACT`다. 전투/드롭/XP 수치를 driver에서 직접 만들지 않는다.

### 7.4 비교 대상과 허용 차이

| 비교 계층 | 반드시 비교할 값 | 허용 차이의 방식 |
|---|---|---|
| 초기 입력 | 전체 논리 account·catalog·전략·초기 game RNG·외부 입력 | 저장 방식 플래그 외 원칙적으로 같음 |
| gameplay trace | 순서·명령·선택 대상·배치·점수·실제 배틀/활동 대응 | ID는 아래 일대일 대응, 단순 빈도 일치는 불충분 |
| terminal | 원인·승패/탈출·ACK·가방 잔량·누적 XP·HP·부상 입력 | 미세한 JSON 포장 차이는 정확한 필드 대응 |
| Resources/Inventory | 재화 delta·아이템 종류/수량/옵션/귀속·입장 비용 | 장비 ID만 대응 가능, 옵션/수량을 제외하지 않음 |
| Characters/PlayerCore | 대원별 XP·레벨·잠재력/성장·부상·제한·원정대 XP | 합법적 시간 변화는 별도 ledger로 입증 |
| Quest/Achievement/Outbox | fact의 업무 의미·적용 횟수·drain 결과 | 영속 표현·비업무 observation ID만 대응 |
| RunHistory/archive | 같은 판·결과·replay 내용·조회·retention 참조 | 전체 헤더/압축 bytes 차이는 정상, 기록 내용 유실은 실패 |
| 다른 도메인 | 관련 없는 상태의 보존 | 실제 공통 hook 변화는 원인별 기록 |

`ClaimManual(explicit)`은 구형 business trace에만 있을 수 있다. gameplay 22/22와 전체 요청23/22를 구분하고, 차이 한 개를 지우는 이유를 명시한다. 자동도 정산 인라인 여부와 결과 ACK를 분리한다.

ID 대응표는 `kind + 생성 이벤트 ordinal + 부모 run + 용도`로 일대일 결합한다. 활동 토큰·battleId가 서로 다른 실제 이벤트를 가리키거나 하나가 두 개에 매핑되면 실패다. 모든 `id/version/time`을 재귀 삭제하거나 정렬해서 행동 순서를 지우지 않는다. 비교 예외는 정확한 JSON 경로·이유·검사 조건을 기록한다.

### 7.5 pair의 합격은 실행 두 번 OK와 다르다

`main()`에서 arm 결과가 나온 뒤 `compare_pair`에 해당하는 검증을 실행한다. 함수명은 제안이다. `inputEquivalent`, `traceEquivalent`, `terminalEquivalent`, `economyEquivalent`, `archiveEquivalent`, `unexpectedDifferences=[]`를 실제 비교로 만든다.

비교기 자체는 **완료한 관측 결과의 복사본**에서 아이템 수량1·XP1·부상 대상·행동 순서·토큰 대응을 하나씩 바꿔 실패를 검출하는 작은 검사로 확인한다. 게임 runtime이나 운영 데이터를 변조하는 시험이 아니다. 허용한 영수증 ID 대응만 달라진 복사본은 통과해야 한다.

완료 조건: 실제 둘의 결과 동등성이 assertion으로 판정되고, 골드만 같은 잘못된 결과가 PASS하지 않는다. 차이가 기능 결함인지 입력·하네스 차이인지 먼저 분류한다.

## 8. RV-04 — 같은 전체 범위의 저장 요청 계측

### 8.1 계측 시작과 끝

출정 전에 USER/GLOBAL/SORTABLE native 포트를 같은 evidence sink에 연결한다. 첫 기록 시점을 현재 `io_start=출정 뒤`에서 **정규 출정 요청 직전**으로 옮긴다. bootstrap 비용은 별도 scope로 보존하고 CYCLE에서만 제외한다. 출정 중 공개 snapshot·영수증·검증 목적 조회가 실제 발생하면 CYCLE에 포함한다.

정상 CYCLE 끝은 `정산 완료 → 기존 결과 확인/닫기 → 그 시점 필수 정리 완료`다. baseline만 ACK하고 candidate는 SETTLEMENT 헤더를 남긴 채 끝내지 않는다. 현재 UI/업무에 별도 ACK가 없는 모드에는 새로운 ACK 쓰기를 만들어 넣지 않는다. 정확한 종료 조건과 남은 의무를 기록한다.

수동·자동 GLOBAL 포트의 무계측 `bucket[key]=raw`를 실제 API 계약을 모사하는 관측 port로 대체한다. 입장 뒤 `stage3GlobalRecords={}`로 저장소를 새로 비워 앞 단계의 공개 기록·운영 플래그를 잃지 않는다. namespace별 저장소와 캐시의 실제 수명을 유지한다. 미계측 경계가 하나라도 있으면 전체 비용은 `null/INCOMPLETE`, 관측 구간만 별도 보고한다.

### 8.2 이벤트 형식 — 최소 필수 필드

아래 JSON은 **제안 schema 예시**다. null을 측정값으로 사용하지 않는다.

```json
{
  "eventId": "example-only",
  "caseId": "IC-MANUAL",
  "arm": "candidate",
  "scope": "CYCLE",
  "phase": "SETTLEMENT",
  "businessReason": null,
  "parentRequestId": null,
  "atLogicalMs": null,
  "nativeMethod": "TransactSetByInfoAndWait",
  "storeNamespace": "USER:<fixture-alias>",
  "values": [{"key": "ActiveRun", "tag": null, "version": null, "utf8Bytes": null, "rawSha256": null}],
  "returnCode": null,
  "returnedKeys": [],
  "backendApplied": null,
  "productAckObserved": null,
  "modeledCredits": null,
  "creditGroup": "Set",
  "nativeBillingObserved": false
}
```

최종 layout·압축·감사 추가 뒤의 raw UTF-8 bytes와 해시를 기록한다. USER는 profile별, GLOBAL/SORTABLE은 이름별로 구분한다. `namespace='USER'`를 사후 일괄 대입하지 않는다. source-defined single Set을 Batch에 위임해 모사한다면 외부 진입 메서드 이름을 보존하고 내부 helper를 native 호출로 두 번 기록하지 않는다.

원문은 TEMP의 JSONL/blob에 append하며 누락 없이 보관한다. `_strip_events()`의 `list[:64]`는 화면용 preview에만 허용한다. 101개 명령의 원문을 64개로 자른 출력을 최종 trace로 사용하지 않는다. `_case`를 `default=str`로 덤프한 문자열은 런타임·최종 계정 증거가 아니다. 실제 데이터만 명시적으로 추출하고 필수 schema의 모르는 객체는 오류 처리한다.

### 8.3 정확한 phase 분류

`ENTRY / ORDINARY_PROGRESS / TIMER / HANDOFF_RESERVATION / HANDOFF_COMMIT / TERMINAL_PREPARE / SETTLEMENT / ARCHIVE / RESULT_ACK / REQUIRED_CLEANUP`를 원인 호출에서 분류한다. 마지막 ManualCommand/Execute 안에서도 Claim 진입 전후 이벤트를 분리한다. **마지막 명령의 모든 I/O를 통째로 정산으로 분류해 진행 저장을 숨기지 않는다.**

timer는 trigger이며 업무 phase와 교차할 수 있다. 하나의 eventId는 전체 합계에 한 번만 들어간다. phase 합계·namespace 합계·native 총합을 같은 원문 집합에서 계산한다.

필드 명칭은 `ordinaryProgressWriteCalls`, `terminalSettlementWriteCalls`, `terminalSettlementSetCredits`, `cycleTotals`, `unknownBoundaries`로 분리한다. 실제 쓰기가 Set/Batch/Transact/Update/Delete 중 무엇인지 보존한다. 포기 정리·최종 정산의 정당한 쓰기를 ‘진행0’ 목표 때문에 없애지 않는다.

### 8.4 과금 모델과 작은 자체 검사

기존 호스트 모델의 값당 `max(1, ceil(UTF8Bytes/4000))`와 Transact 배수는 실행자가 현재 공식 계약에 재대조해 출처·날짜를 기록한다. 이는 호스트 추정 모델이며 native 청구 카운터와 다르다. GET/Delete/List/ListSorted/Update는 실제 API 계약별로 매핑하고 이름에 Get이 없다는 이유로 모두 Set으로 분류하지 않는다. 실패 요청의 실제 과금이 확인되지 않으면 성공 비용과 분리한 unknown으로 남긴다.

기존 숫자 경계 함수 검사는 재사용한다. 추가로 실제 포트에 3999/4000/4001·7999/8000/8001 UTF-8 바이트 값, 한글·escape, 여러 값의 Batch/Transact, ByInfo tag/version, 분리 namespace, 없는 키 읽기, 사용 중인 페이지 API를 통과시켜 **저장 내용과 이벤트·계산이 일치하는지** 확인한다. 모사 API 자체 검사는 데이터스토리지 host 안에서만 실행한다.

미지원 API·페이지는 `UNSUPPORTED_STORAGE_API`로 중단한다. 빈 성공이나 0비용으로 대체하지 않는다. 호출마다 DB 관측 로그를 추가하지 않는다.

### 8.5 후속 의무

정산 draft·archive 본문이 남아 있으면 `recordObligations`에 key·생성 이유·owner 참조·retention 계약·삭제 trigger·현재 처리 상태를 기록한다. 이미 영속 보관 계약을 충족한 기록을 종료 때 강제로 지우는 가상 비용을 만들지 않는다. 반대로 실제 필요한 외부화·정리·다음 이력 교체 비용은 누락하지 않는다.

완료 조건: 한 entry부터 같은 정책상의 cycle end까지 모든 실제 저장 namespace/API가 계측되고, 전체 합계가 원문으로 재계산되며, 한 번의 native 요청은 하나의 eventId다.

## 9. RV-05 — 교정된 AUTO/MANUAL만 먼저 다시 캡처

### 9.1 재실행 전 짧은 관문

RV-01의 설정 오류 검출, RV-02의 timer 자체 검사, RV-03 비교기 반례, RV-04 포트 자체 검사가 먼저 성공해야 한다. 전체 실행을 돌려 발견할 수밖에 없는 연결 차이는 실제 code/stack과 함께 분류한다.

### 9.2 실행 순서

1. **IC-AUTO pair**: 동일 corpus의 정규 출정→실제 STEP/ACK→terminal→실제 Claim→지급/기록→결과 ACK/필수 정리. 구형 current J2·30초·압축 사용을 확인한다. 신형은 같은 VM에서 진행하며 인라인 정산 의존성이 첫 STEP 전 설치돼 있어야 한다.
2. AUTO의 `config/timer/meaning/scope` 네 gate 통과 후 **IC-MANUAL pair**: 현재 실제 수동 드라이버를 사용해 이동·배틀·획득·terminal·ClaimManual·완료 기록을 연결한다. 공급 소진 패배 표본은 계속 사용한다. 종료 원인을 승리로 맞추지 않는다.
3. 각 pair의 최종 계정·raw store·archive·전체 trace·입장 및 결과 ACK를 보존하고 비교한다. 실제 지급량이 기존 271과 달라도 먼저 입력·seed·규칙 차이를 확인한다. 271은 assertion 상수가 아니다.
4. 두 pair가 조건을 충족하면 기존 IC-AUTO/MANUAL/03의 최신 증거 참조를 교체한다. 원래 IC-03의 산술·clock 부분 PASS는 남기고, namespace·포트·timer까지 추가 충족됐다는 범위를 구분한다.

### 9.3 상태 판정

`productPathReached`, `configEquivalent`, `timersExecuted`, `outcomesEquivalent`, `costScopeComplete`, `sourceStable`를 분리한다. 한 항목이라도 false/unknown이면 `PASS_HOST_INTEGRATED`로 올리지 않는다. 기능 연결이 성공했다는 사실까지 FAIL로 지우지는 않는다.

실제 비용이 줄지 않거나 일부 구간이 늘어도 정확한 수치라면 그대로 보고한다. 경제성은 기능 안전성의 대체 조건이 아니며, 숫자가 마음에 들지 않는다는 이유로 baseline을 불리하게 만들지 않는다.

## 10. IC-HANDOFF — 실제 자동→수동→완료

### 10.1 시작 상태와 즉시 인계

교정된 자동 드라이버로 같은 접속에서 실제 비terminal 상태까지 진행한다. 사용자 소유·분대·수동 슬롯·배틀 ACK 조건을 정규 입구로 검사한다. `Execute(AUTO_TAKEOVER)` 직전에 위치·HP·보급·가방·XP·부상·게임 RNG·보스/기믹·runId·입장 operationId를 관측한다.

전환 뒤 수동 표현에 대한 정확한 대응으로 같은 값을 비교한다. PendingJobs/ActiveRun/Characters/audit의 실제 최종 물리값을 decode해 작은 헤더 이동과 필요한 참가 제한만 저장됐는지 확인한다. 입장 재차감·중간 지급0, 전체 세션 본문 쓰기0, **실제 원자 확정 후 RAM 공개**를 증명한다. 하나의 원자 경계를 1 SET으로 계산하지 않는다.

### 10.2 전투 중 예약과 마지막 전투

실제 pending battle이 있을 때 전환을 요청한다. 예약 쓰기0을 확인하고, 올바른 ACK 후 수동 슬롯·자격을 다시 검사한다. 비terminal이면 다음 자동 행동보다 먼저 인계한다. 마지막 전투면 수동 run을 생성하지 않고 정상 정산한다. 잘못된 battleId/옛 ACK와 이미 점유된 수동 슬롯의 거절도 원래 EP-T03/T04/T05에 연결한다.

### 10.3 전환 이후의 완료

수동 상태에서 실제 명령을 한 번 이상 실행하고 정규 종료·ClaimManual까지 진행한다. 자동·수동 획득이 각각 한 번만 반영되고 완료 상세에 두 구간이 보존돼야 한다. 늦은 AUTO_STEP/ACK/Claim은 수동 상태를 되돌리지 않아야 한다. 해당 요청은 진단 scope로 분리한다.

전환 실패·RPC 유실은 §12의 실제 성공 prefix를 재사용한다. 신형 전환 상태를 파일로 저장해 다른 VM에 재주입하는 재접속 takeover는 만들지 않는다.

## 11. IC-L1/L2/LOAD — 실제 접속 종료와 DB-only 새 로드

### 11.1 공통 조건

새 접속은 **새 Lua VM**이다. 전달 가능한 것은 namespace별 raw bytes·native metadata·정적 catalog·고정 외부 입력과 clock 조건뿐이다. 이전 runtime, callback, `_T`, decoded 세션, RequestReady 값은 넘기지 않는다.

실제 Registry가 요구하는 도메인을 생성하고 `PlayerDBManager.LoadAndBootstrap → layout 확장 → decode/검증/hydrate → 실제 로그인 hook → RequestReady`를 통과한다. 유효한 전체 corpus를 읽기 비용0의 직접 Restore로 주입한 것을 cold load라고 부르지 않는다. 필수 domain 누락·decode 실패를 continue로 넘기지 않는다. backup/migration·자연회복·일일 hook이 실제 발생하면 별도 reason으로 계측한다.

대원 제한은 계정 접속 소유권 잠금이 아니라 해당 게임 업무의 참가 제한이다. MSW 소유권 lease/TTL을 추가하지 않는다.

### 11.2 L1: 정상 퇴장 정리 성공

실제 ACTIVE 입력에서 `PlayerBootstrapLogic.OnUserLeave → FlushOnLeave` 전체를 실행한다. terminal 보호, ACTIVE 포기, 다른 dirty 저장을 포함한다. 이전 VM을 폐기한 뒤 저장소만 새 VM에 넘겨 실제 로드한다.

검사: 해당 판 미정산 지급0, 확정 입장비 미환불, 해당 판 제한 해제, 다른 분대·시설·terminal 지급 의무 보존, 이어하기 불가. 같은 조건으로 두 번째 새 접속을 실행해 동일 포기 저장이 반복되지 않음을 확인한다. 로그인 전체 GET/SET이 무조건0일 필요는 없다.

### 11.3 L2: leave 없이 RAM 소실

같은 정책의 실제 ACTIVE 입력에서 leave를 호출하지 않고 store만 넘긴다. 이는 host RAM 소실 모델이며 플랫폼 내부 장애 실증이라고 하지 않는다. 실제 로그인에서 ACTIVE 표식을 닫고 해당 대원 제한을 해제한다. 정리 성공 전 해당 대원 재출정은 차단한다. 다음 새 접속에서는 같은 정리가 재발하지 않는다.

각 경로를 수동·자동 모두에 대응시킨다. 공통 cleanup 구현은 증거를 공유하되 PendingJobs와 ActiveRun의 서로 다른 수집 경계를 누락하지 않는다. 이미 정산된 판이나 owner 참조가 확정된 terminal draft를 ACTIVE 포기로 지우지 않는다.

### 11.4 비교군과 5개 실패 셀

구형도 실제 UserLeave/로드/기존 재개를 실행한다. `{"resume":true}` 저장 또는 직접 `Delete('ActiveRun')` 금지. 구형은 재개 대기, 신형은 포기라는 정책 차이를 명시하고 최종 경제 상태 동일을 요구하지 않는다. 입장·중단 전 진행·leave·cold read·cleanup·잔존 의무를 분리한다.

| 기존 셀 | 주입/입력 | 필수 관측 |
|---|---|---|
| LOAD-MISSING | 유효 기존 계정의 필수 논리 데이터 응답 누락 | 실제 loader 차단/정식 복구, 가짜 default 저장 없음 |
| LOAD-CORRUPT | header·receipt·필수 terminal draft raw 손상 | ACTIVE/NONE을 임의 추정하지 않음, 안전 확인 전 요청 차단 |
| CLEANUP-REJECT | 정리 Transact를 native 경계에서 미적용 거절 | 실제 UoW·조정자 반응, 제한 조기 해제 없음, 새 접속 재정리 |
| CLEANUP-LOST-ACK | 정리 after-image 적용 뒤 timeout | 추가 쓰기 차단, 다음 로드에서 중복 포기 없음 |
| OTHER-RUN | 다른 분대·시설·SETTLING/리그 제한 공존 | 해당 runId 범위만 정리, 나머지 보존 |

성공 prefix에서 분기하고 `targetReached>0, faultTriggered=1`을 확인한다. 위 셀은 이전 IC-LOAD의 재정의가 아니라 실제 결선에서 완료할 같은 요구다.

## 12. IC-FAULT — 실제 저장 실패·응답 유실·경합

### 12.1 공통 원칙

실제 성공 경로에서 `case/arm/phase/reason/nativeMethod/runId/occurrence`로 실패를 특정한다. 준비 전부터 NONE/NOT_OWNER/DOMAIN_MISSING인 요청은 목적 경합 시험이 아니다. 실패 주입의 적용 시점·backend before/after·제품 ACK 여부를 원문에 남긴다.

실제 UoW/조정자/DBManager/Claim을 실패 반환 stub으로 바꾸지 않는다. native 포트만 거절·timeout·예외·ACK 교란을 모사한다. backend가 미적용이란 사실을 제품도 알고 있다고 가정하지 않는다. 제품이 보수적으로 차단하면 그 차단을 무시하거나 UnsafeSession을 수동 해제하지 않는다.

### 12.2 승계할 12셀

| 기존 셀 | 실제 주입 시점 | 검사할 결과 |
|---|---|---|
| F-PREPARE | 유효 인계의 detached 초안/검증, 제출 전 | 원 자동 payload·HP·bag·XP·RNG 불변, 수동 미공개, 저장0 |
| F-HANDOFF-REJECT | 작은 헤더 인계의 실제 Transact 거절 | PendingJobs/ActiveRun/Characters 복구·차단, 이미 처리한 ACK는 재전투하지 않음 |
| F-HANDOFF-TIMEOUT | 인계 after-image 전체 적용 후 응답 유실 | 불확실 결과 차단, 추가 자동·수동 진행 없음, 새 접속은 확정 ACTIVE를 포기 |
| F-HANDOFF-RPCLOSS | commit·RAM 공개 성공 뒤 client 응답만 유실 | 같은 접속 동일/다른 actionId 재요청에 현재 수동 상태, 추가 commit0 |
| F-LATE-AUTO | 수동 인계 후 실제 수동 행동 뒤 옛 자동 요청 | version 회귀·자동 부활·이중 진행/지급0 |
| F-CLAIM-REJECT | 실제 terminal Claim의 owner 원자 저장 거절 | 아이템·XP·부상·성장·이력·Outbox 등 실제 참가자 복구, 안전 재시도 |
| F-CLAIM-TIMEOUT | 실제 정산 after-image 적용 후 불명 ACK | 새 실제 로드와 영수증 기준 지급1회, 정상 정산을 포기로 덮지 않음 |
| F-CLAIM-RPCLOSS | 정상 정산 성공 응답만 유실 | 동일/다른 요청ID에도 원 지급·기록 보존, 중복0 |
| F-LEAVE-DURING-COMMIT | 인계/정산 native yield 중 leave | 원 Closing/drain 순서 보존, 옛 값 덮어쓰기0 |
| F-TERMINAL-LEAVE | 실제 마지막 배틀 ACK 전/후 leave | 현재 terminal/draft 정책대로 처리, 지급 근거 유실0 |
| F-DRAFT-OWNER | draft 본문 저장 후 owner 참조 거절/불명 | orphan 본문만으로 지급하지 않음, 확정 참조의 의무 보존 |
| F-ARCHIVE-CLEANUP | archive/retention 저장·삭제 실패와 재시도 | 기존 필수/선택 계약, 지급·조회·참조 일관성과 중복 방지 |

전환 상태가 이미 있다는 이유로 `ACTIVE_RUN_EXISTS`를 확인한 것은 F-HANDOFF-RPCLOSS의 대체가 아니다. 실제 전환 성공부터 공개 재요청 경로까지 이어야 한다. 고정 빈 입력으로 SAVE_EXCEPTION만 확인한 시험도 이 전체 셀의 대체가 아니다.

경합은 협력적 coroutine에서 native 대기 지점에 yield하고 별도 leave 업무를 진행한 뒤 원 저장을 resume한다. 실제 플랫폼 서버를 강제 종료하거나 자체 분산 잠금 기능을 만들지 않는다. 하네스가 이 순서를 지원하지 못하면 해당 셀만 `BLOCKED_HARNESS`다.

오류 번호는 실행 시 공식 API 계약에 대조한다. 실제 원자 저장은 전부 적용/미적용으로 모사하고, nil/partial/모순 ACK는 반환 계약 교란으로 명시한다. 플랫폼이 부분 Transact를 수행한다고 주장하지 않는다.

### 12.3 기존 EP 요구 누락 방지

위 12셀 외에 이미 승인된 **입장 제출 전 실패, 입장 응답 유실, 첫 행동 전 취소의 미환불, 조작된 seed/옛 version/소유권 거절**도 coverage-map에서 기존 유효 증거를 연결한다. 해당 분기가 바뀌었거나 실제 증거가 없을 때만 관련 최소 셀을 추가한다. 셀 개수를 맞추는 실행은 금지한다.

## 13. IC-LEAK / IC-LIFE — 일반 진행과 후속 업무의 연결

### 13.1 IC-LEAK

교정된 clock·포트·성공 runtime을 재사용한다. 수동, 자동, 인계 후 수동에서 실제 30초 callback·5분 callback·다른 계정 업무를 실행한다. 공통 수집 경계는 같은 증거를 재사용하되 세 모드의 분기 차이를 확인한다.

다른 업무는 실제 설정 변경 또는 유효 우편 수령처럼 현 계정에 존재하는 정상 진입점 하나부터 사용한다. paid/operator 영수증 저장 경계는 기존 유효 증거로 연결하고, 없으면 격리 host fixture에서 해당 실제 application을 실행한다. native 결제 승인이나 실운영 회수를 만들지 않는다. `DomainDirty['Resources']=true`를 직접 세팅하는 것으로 대체하지 않는다.

검사할 값은 최종 native raw를 **실제 layout 확장→codec decode**한 결과다. 압축 문자열에 canary가 없다는 검사는 부족하다. ActiveRun/PendingJobs 외 다른 키·backup·inspection 값으로 진행 내용이 새어 나오는지도 확인한다. canary는 관측용 `_T`에만 두고 실제 가방·XP는 정규 획득값을 사용한다.

합격: 일반 진행·전환 예약 원인의 쓰기0, 인계 full-session0, 다른 업무의 실제 변경·감사·영수증 정상 저장, 미선택 도메인과 다른 분대 보존. terminal/정산/포기 정리의 정당한 쓰기는 별도 phase로 남긴다.

### 13.2 IC-LIFE의 최소 잔여 장면

| 장면 | 실제 입력/실행 | 합격·범위 |
|---|---|---|
| 정상 연속3회 | 직전 결과 계정/store를 다음 입장에 그대로 사용 | 판별 영수증·이력 증가, 중간 재화 주입 없음, 필수 정리 연결 |
| 성장 선택 후 다음 판 | 실제 level-up/성장 선택 입구 | 대기 flag 직접 삭제 없음, 선택 반영 후 정상 출정 |
| 인벤토리 부족·정산 대기 | 사전 검증한 가득 찬 유효 corpus | terminal 지급 근거 영속화·새 접속 재시도·지급1회 |
| 이력 교체2회 | 정상 cap의 유효 누적 corpus와 실제 완료 | R reader·참조·정리/삭제 재시도, cap을 낮춰 대체하지 않음 |
| 다분대·시설·수동 슬롯 | 현 기능이 허용하는 동시 업무 | 해당 판만 인계/포기, 다른 제한·진행·SETTLING 보존 |
| 긴 진행 | 사전 고정한 실제 유효 던전/명령 | bounded RAM·반복 실행 누수·정상 응답, 가상 시간을 billing 분모로 사용 금지 |
| 승리·탈출·패배 | 기존 공급 소진 패배는 유지, 부족한 정상 outcome만 추가 | 실제 결과 의미 동등. 적 HP/승패 flag 직접 변경 금지 |
| 유료 소모·확정 부상 후 포기 | 원 EP-S17/X03의 유효 prefix | 소비·불이익 정책 보존, 연결 종료로 확정 경제효과 취소 없음 |
| reader-first/구형 공존 | 신규 header 뒤 writer OFF, 기존 durable·리그 | 새 ACTIVE 정리·terminal 복구, 구형 원 계약, reader 제거 없음 |

한 실행이 여러 항목을 충족하면 원문 하나를 공유한다. 실제 전투가 없는 입력으로 승리·탈출 coverage를 채우지 않는다. 긴 진행·용량 검사는 대표 정상 비용과 별도 scope로 표시한다.

## 14. 증거·상태·CLI의 실패 판정

### 14.1 제안 상태 schema

기존 `integrationCompletion`을 유지하고 그 아래 `remainingVerification`을 추가한다. 아래는 **실행자가 적용할 제안 예시**이며 이 문서 작성으로 state가 바뀐 것은 아니다. 최상위 기존 소비자 schema를 무단 변경하지 않는다.

```json
{
  "remainingVerification": {
    "planVersion": "1.0",
    "planPath": "Docs/plan/DungeonExplorers_DB_Set_Stage3_Remaining_Verification_Plan_20260927.md",
    "executionStatus": "NOT_STARTED",
    "nextCaseId": "RV-00",
    "requiredHostSatisfied": false,
    "costComparisonAdmissible": false,
    "cases": {},
    "nativeExecuted": false,
    "billingMeasured": false,
    "productionWriterEnabled": false
  },
  "caseResultExample": {
    "caseId": "IC-MANUAL",
    "status": "NEEDS_REVALIDATION",
    "productPathReached": true,
    "currentConfigVerified": false,
    "timerCoverageVerified": false,
    "pairMeaningVerified": false,
    "fullCostScopeVerified": false,
    "sourceStable": null,
    "evidenceFile": null,
    "evidenceSha256": null,
    "unknownBoundaries": [],
    "reusedEvidence": []
  }
}
```

기존 `evidenceLevels.HOST_INTEGRATED=ABSENT`, README의 ‘현재 지원 case는 AUTO/03뿐’, 상태의 ‘MANUAL PASS’처럼 서로 낡은 필드는 **현재 실제 증거에서 동일하게 생성**해 정리한다. 역사적 원문은 보존하고 최신 판정 참조만 일치시킨다. `hostIntegratedScopes`는 충족한 범위를 가진 사례만 포함한다.

### 14.2 원문과 집계

한 실행마다 `manifest/config-snapshots/commands/terminal-witnesses/economic-before-after/archives/storage-events/raw-blobs/comparison/stdout/stderr/result`를 TEMP에서 연결한다. 이는 산출물 역할 목록이며 동일 파일로 합칠 수 있다. 거대한 범용 프레임워크는 필요 없다. 요약에서 원문 파일의 정확한 해시를 가리킨다.

각 이벤트의 UTF-8 크기·크레딧, calls와 credits, phase 합계·전체 합계가 일치해야 한다. 재확인 파일 `_170`의 바이트 수를 `_181`의 크레딧과 조합하지 않는다. namespace 라벨을 나중에 바꾼 경우 원문 metadata가 있어야 재분류 가능하며, 없으면 재캡처한다.

source·fixture·driver·clock·config·instrumentation 해시, 실행 root, 명령, 시작/종료, 실제 PID/session, exitCode를 기록한다. Git 제외 폴더의 존재만으로 영구 보관 완료라고 보고하지 않는다. 최종 작은 참조와 재사용 증거만 기존 ReviewEvidence에 남긴다.

### 14.3 CLI exit와 자동 실패

작성 시 지원되는 것은 `--case IC-AUTO|IC-MANUAL|IC-03`, `--arm baseline|candidate|pair`, `--max-commands`, `--output`이다. 현재 main은 arm 예외를 JSON에 기록한 뒤 정상 종료할 수 있다. **FAIL 결과를 저장해도 exitCode0으로 완료 취급되지 않도록** 최종 실패/미충족 gate를 프로세스 exit에 반영한다.

새 옵션의 예시는 `--manifest`, `--preflight-only`, `--compare-only`, `--fault-cell`, 추가 IC case다. **아직 구현되지 않았다.** 필요한 최소 옵션부터 구현하고 `--help`와 선택 실행으로 확인한 뒤에만 재개 명령에 쓴다. RV 단위는 문서 작업 ID이며 반드시 CLI case로 추가할 필요는 없다.

UNKNOWN case, 선택0개, 출력 덮어쓰기, 관련 hash drift, 잘못된 설정, due timer 누락, 실제 Claim0, 미terminal, driver 게임 상태 변경, pair 불일치, 미계측 namespace, 결과 원문 잘림, 전환/정산 사전거절로 실패 셀 대체는 성공을 막는다. 단순 정규식 통과나 py_compile만으로 이 조건을 충족하지 않는다.

### 14.4 단계별 완료와 전체 완료

`PASS_REUSED_UNIT / PASS_HOST_PARTIAL / PASS_HOST_INTEGRATED / NEEDS_REVALIDATION / FAIL_PRODUCT / FAIL_HARNESS / BLOCKED_INPUT / BLOCKED_HARNESS / BLOCKED_ENV / INPUT_DRIFT`를 구분한다. 새 상태명이 기존 소비자와 충돌하면 evidence 세부 필드로 같은 의미를 표현한다.

`requiredHostSatisfied`는 RV-00~05와 기존 host IC 유닛 및 coverage-map의 필수 원 EP 요구가 **실제 증거로 충족됐는지**에서 계산한다. 양쪽 실행 OK나 파일 해시 일치만으로 true를 쓰지 않는다. 비용이 증가한 정확한 비교는 안전성 PASS와 공존할 수 있지만, 절감 성공으로 보고하지 않는다.

호스트 전체가 끝나고 Maker/billing만 막혔다면 `HOST_COMPLETE_NATIVE_PENDING`처럼 범위를 명확히 종료한다. 플랫폼 내부 장애 재현을 새 필수 출시 요건으로 추가하지 않는다. 운영 활성화·배포를 하지 않았다면 제품 적용 완료와 구분한다.

## 15. 실행 명령·증분 재개·파일별 수정표

### 15.1 지금 존재하는 명령과 사용 순서

아래는 현재 문법에 맞는 명령이다. **RV-01~04를 고치기 전에 다시 돌려 기존 잘못된 비용을 공식 결과로 채택하지 않는다.** PowerShell의 `%TEMP%` 문자열 확장을 기대하지 말고 실제 `$env:TEMP`를 사용한다.

```powershell
Set-Location 'C:\DungeonExplorers'
python -B tools/msw/probes/stage3_integration_completion_probe.py --help

# RV 보정과 짧은 사전검사가 완료된 뒤, 새 출력 이름으로 실행한다.
$out = Join-Path $env:TEMP ('de-stage3-rv-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $out | Out-Null
python -B tools/msw/probes/stage3_integration_completion_probe.py --case IC-AUTO --arm pair --output (Join-Path $out 'auto-pair.json')
if ($LASTEXITCODE -ne 0) { throw 'IC-AUTO failed: inspect saved result and stderr' }
# 위 결과의 config/timer/pair/scope gate까지 통과한 뒤 별도로 IC-MANUAL을 실행한다.
```

격리 root를 쓰면 첫 Set-Location은 확인된 복사본 root로 바꾼다. 새 runner의 result schema validator가 아직 없다면 수동으로 gate를 확인하되 그 상태에서 자동 전체 PASS를 계산하지 않는다. import/--help는 전체 게임을 시작하지 않아야 한다.

### 15.2 실패 후 작업 방식

한 사례 실행→실제 원문 보존→제품/하네스/입력/환경 실패 분류→관련 최소 수정→그 사례와 영향 사례만 재검증→대장 갱신→다음 순서다. 진행 중 프로세스가 있으면 소유한 session/PID의 출력부터 확인한다. 이미 끝난 실행을 이름만 바꿔 계속 재시작하지 않는다.

원13도메인→신규 클래스 추가 같은 단순 dependency drift는 같은 source method를 로드해 해결한다. 미정의 함수의 성공 반환, 임의 catalog 값, terminal flag 덮기로 통과하지 않는다. 제품 들여쓰기/메서드 경계의 parser 보정은 동일 본문을 컴파일했음을 확인하고 다른 제품 메서드를 누락하지 않는다.

### 15.3 수정 위치

| 파일/함수 | 필요한 변경 | 반드시 보존 |
|---|---|---|
| Stage3 runner `apply_stage3_adapters/_stage3_create_harness` | 명시적 플래그·source-derived helper·실효 설정 관측 | 게임 규칙·권한·validator |
| `_manual_dispatch/_ephemeral_dispatch` | 명시적 CodecMeter 설정·실제 Start 결과·동일 VM·정확한 후조건 | 입장비·영수증·기존 dirty |
| `_baseline_ic_auto` | current J2·buffer·같은 VM의 실제 구형 driver | 구형 reader/writer·정규 ACK |
| `_run_ephemeral_manual/_run_ephemeral_auto` | 공통 ClockDriver·due timer·read-only 결정·Claim witness | 실제 STEP/전투/정산·전환 정책 |
| `_normalize_storage_events`와 native ports | 입장부터 namespace·method·tag·raw·reason 보존 | 한번만 실행·미지원 실패 |
| `_strip_events/main` | 전체 raw trace 별도 보존·pair assertion·실패 exit | 화면 preview와 원문 분리 |
| 관련 Stage3 회귀 파일 | 설정/timer/비교기/누출의 필요한 재발 검출 | 기존 유효 단위 증거 재사용 |
| 공용 connected/cadence/helper | 원 구현을 참조·재사용; 수정 필요 시 Stage3 격리 adapter 우선 | 공용 legacy 동작·옛 증거 |
| 기존 state/README/coverage-map/계획 진행표 | 실제 evidence에서 최신 범위·재개 위치·수치 생성 | 역사 로그·정책 원문 |

## 16. IC-NATIVE / IC-BILLING / 활성화

Maker 연결 여부와 별개로 실제 Play·정상 Navigate·서버 로그가 있어야 IC-NATIVE다. 시험 계정·저장소·외부 HTTP/운영 연동·플래그 override의 격리를 먼저 확인한다. 운영 중인 월드를 편집한다는 이유만으로 Maker 검증이 무조건 운영 DB 변경이라고 단정하지도, 확인 없이 기존 시험 데이터를 덮지도 않는다.

승인된 환경에서 수동 입장·진행·완료·ACTIVE 종료, 자동 진행·전투 중 인계 예약·수동 행동·완료·종료/재접속·1회 안내를 정규 UI 진입으로 확인한다. 실제 writer 적용값과 생성된 `EPHEMERAL_RUN_V1`을 로그로 확인한다. `execute_script ok`는 실행 결과가 아니며 build/normal 로그를 함께 남긴다. 응답 p95·메모리 peak는 실제 표본수·조건을 표시한다.

IC-BILLING은 기존 EP-N03의 **완전한 정상 사이클 5회 이상·연속 10분 이상**을 승계한다. 실제 비용·실제 관측 user-minute·이동60초 최대·저장 집중도·배경 업무를 구분한다. 가상 2초/command를 분모로 쓰지 않는다. 여러 계정의 비용을 한 계정 시간으로 나누거나 모드별 다른 수익률을 근거 없이 혼합하지 않는다.

실제 billing 접근이 없으면 해당 단계만 BLOCKED_ENV/UNMEASURED다. native I/O에 공식 모델을 적용한 추정과 플랫폼 과금 카운터는 다른 증거다. 원래 `<10 SET/user/min` 목표는 실제 관측 전 NOT PROVEN으로 남긴다.

reader-first 후 호환 검증, 승인된 신규 일반 판의 writer 활성화 순서를 유지한다. writer OFF 롤백에도 신형 header/draft reader와 정리를 제거하지 않는다. 기본값·시험 override·운영 적용값·배포 여부를 별도 보고한다. 이번 검증 지시만으로 운영 변경·게시를 승인받은 것으로 해석하지 않는다.

## 17. 종료 보고와 다음 실행자 프롬프트

### 17.1 최종 보고 형식

보고의 첫 문장에는 **어떤 범위가 완료됐는지** 쓴다. 실제 수동/자동 경로 연결, 현재 설정·timer·pair·scope, 남은 host, Maker, billing, writer, 배포를 구분한다.

비용표는 동일 manifest의 `baseline / candidate / delta`로 작성하고, ENTRY·일반 진행·terminal·ACK·필수 정리와 USER/GLOBAL/SORTABLE을 분해한다. 호출 수와 크레딧을 별도 열에 둔다. 미관측 전체 합계는 null, 단순 미발생은 실제 계측0이다. 정산 대기·retention은 현재 완료 의무와 미래 유효 보관을 구분한다.

각 실패 셀은 실제 targetReached/faultTriggered와 before/after·재요청/새 로드 결과를 붙인다. 원문과 exact hash가 없는 PASS는 증거 목록에 넣지 않는다. 이번에 수정한 파일, 재사용한 성공, 실행 안 한 범위, 환경 차단, 다음 첫 유닛을 끝에 명시한다.

**검사 N/N 통과를 ‘모든 결함100% 검증’으로 표현하지 않는다.** 전체 비용이 정확히 측정돼도 목표 미달이면 그대로 남긴다. 반대로 모두 충족한 host 결과를 미세 스타일 지적으로 다시 열지 않는다.

### 17.2 최초 v1.0 실행 지시 — 역사적 참고용

> 아래 블록은 최초 실행 지시를 보존한 것이다. **다른 세션에서 이어갈 때는 §19.8의 최신 인계 프롬프트를 사용한다.**

```text
C:\DungeonExplorers에서 다음 계획서 v1.0을 실행해라.
Docs/plan/DungeonExplorers_DB_Set_Stage3_Remaining_Verification_Plan_20260927.md

사용자 정책은 확정이다. 수동·live 자동 모두 접속 종료 시 미정산0보상·입장비 미환불·이어하기 없음.
같은 접속을 유지한 동안의 자동→수동 RAM 인계는 유지한다.
Frozen Recipe, 30% salvage, RH/BL, 새 계정 저장 구조는 만들지 마라.

현재 IC-MANUAL의 실제 StartRun/ManualCommand/전투/ClaimManual 연결은 보존해라.
이중 저장 제거·_T 격리·기존 유효 단위 PASS를 무조건 다시 구현하거나 전체 재실행하지 마라.
그러나 지금 nextCaseId=IC-HANDOFF로 곧장 넘어가지 말고 RV-00~05를 먼저 완료해라.

RV-00: 원문/해시/현재 dirty 구현 보존. 같은 입력 root와 의존성을 고정해라.
balance/runs 생성물 때문에 가드를 끄지 말고, 일관된 TEMP source copy 또는 입증된 dependency 범위를 사용해라.
실제 연결 성공과 현재 설정의 공정한 비용·timer·pair 미검증을 분리해 상태를 정정해라.

RV-01: CodecMeter 기본 packed=false와 run_authored_live buffered/fixed/inline=false를 그대로 쓰지 마라.
현재 source의 J2·압축·30초·기록·B/M/R를 양쪽에 유지하고 writer만 false/true로 비교해라.
실제 owner 객체의 설정을 입장 전후·timer·Claim 직전 다시 읽어 다르면 실패시켜라.
저널 helper 누락을 false fallback으로 숨기지 마라. 같은 판은 출정부터 정산까지 같은 VM이다.

RV-02: 시각만 더하지 말고 실제 등록된 30초 callback을 deadline 순서로 실행해라.
두 clock·timer fired·실제 save reason·native event를 연결해라. 5분 누출 검사는 정상 분모와 분리해라.

RV-03: 동일 corpus를 두 VM에 사용하고 의미상 trace·terminal·가방·XP·부상·전체 경제·archive를 비교해라.
골드271과 명령 빈도 일치는 충분하지 않다. ID 차이는 일대일 사건 대응으로만 허용해라.
driver에서 EnsureActivityToken으로 권위 상태를 보충하거나 숨은 그래프 정보를 정상 플레이로 포장하지 마라.
실제 Claim을 관측하고 copy/ReplaceData/Commit로 직접 보상을 만들어 대체하지 마라.

RV-04: 출정 이전부터 결과 확인과 필수 정리까지 모든 USER/GLOBAL/SORTABLE native 요청을 계측해라.
입장 뒤 GLOBAL store를 비우지 마라. terminal Claim 전에 난 저장을 정산에 합쳐 진행0으로 숨기지 마라.
single/Batch/ByInfo 메서드·tag·응답·raw bytes를 보존해라. preview64개와 전체 원문을 분리해라.
progress calls와 terminal calls/credits를 나누고 unknown을0으로 쓰지 마라.

RV-05: 위 작은 사전검사가 끝나면 IC-AUTO pair 한 건부터 교정 재캡처하고, 통과 후 IC-MANUAL pair를 수행해라.
옛4835/49/130/34/41/35.94%는 예상 정답이 아니다. 실제 차이가 줄거나 반전돼도 그대로 보고해라.
pair assertion 실패·scope 누락·timer 미발화·hash drift를 기록만 하고 exit0으로 끝내지 마라.

그 다음 기존 IC-HANDOFF → IC-L1/L2/LOAD → IC-FAULT/LEAK/LIFE → IC-CLOSE를 이어가라.
cold는 새 VM에 store raw/metadata만 넘겨 실제 Load/validator/hook/ready를 통과시켜라.
실패는 실제 성공 prefix에서 native 경계에 주입하고 targetReached>0/faultTriggered=1을 요구해라.
NONE/NOT_OWNER로 끝난 요청은 정산/퇴장 경합 PASS가 아니다.
정상 완료 보상/기록과 확정 terminal 지급 근거는 포기로 지우지 마라.

실제 Maker/billing은 권한·격리 확인 후 그 단계만 수행한다. 접근 불가면 그 단계만 BLOCKED_ENV로 남긴다.
운영 writer·실계정·게시·Git commit/push/stash/reset/clean은 하지 마라.
제품은 재현된 관련 결함만 최소 수정하고 unrelated dirty·공용 원본·옛 증거는 보존해라.
한 사례→실패 분류→최소 수정→같은/영향 사례 확인→다음 순서로 실행한다. 전체 감사는 하지 마라.

기존 experiment-state.integrationCompletion에 remainingVerification을 연결하고,
README·coverage-map·기존 계획의 최신 상태/재개 위치가 실제 증거와 일치하도록 갱신해라.
호스트 연결·비용 타당성·Maker·billing·writer·배포를 분리해 보고해라.
```

## 18. 근거 파일과 작성 시점 한계

- [현재 Stage3 runner](../../tools/msw/probes/stage3_integration_completion_probe.py): 실제 수동 경로와 본문 §2/5–8의 설정·timer·pair·계측 보정 지점.
- [공용 full flow](../../tools/msw/probes/credit_full_flow_probe.py): `CodecMeter` 기본 인자와 codec 설정.
- [공용 authored flow](../../tools/msw/probes/credit_authored_exploration_flow_probe.py): `_measure_connected_dispatch`, `run_authored_live` 설정 대입·새 case·기존 정규 driver.
- [connected settlement](../../tools/msw/probes/credit_connected_settlement_probe.py): 실제 Claim·archive·ACK, 중복 진단과 정상 비용의 분리.
- [connected bootstrap](../../tools/msw/probes/credit_connected_bootstrap_probe.py): 실제 loader·hook·namespace와 failure port의 재사용 근거. 현 코드에서의 완전 성공 보증은 아님.
- [기존 cadence](../../tools/msw/probes/credit_buffered_exploration_probe.py): 시각·checkpoint callback을 잇는 원리. 0시간 replay ACK 모델을 native 시간으로 오인하지 않음.
- [scoped tagged 포트](../../tools/msw/probes/credit_tagged_storage_ports.py): ByInfo 경계 재사용. [producer hash](../../tools/msw/probes/credit_capacity_scenario.py): `tools/msw/**/*.py` 수집 범위.
- [제품 codec](../../RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua), [제품 checkpoint writer](../../RootDesk/MyDesk/Shared/Storage/LiveExplorationCheckpointStorageLogic.mlua), [저장 조정자](../../RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua): 작성 시 현재 선언값과 저장 책임.
- [수동 application](../../RootDesk/MyDesk/Exploration/Application/ManualExplorationApplicationLogic.mlua), [정산 application](../../RootDesk/MyDesk/Exploration/Application/ExplorationSettlementApplicationLogic.mlua), [DBManager](../../RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua): 실제 명령·Claim·로드·타이머 연결.
- [기존 Stage3 회귀](../../tools/msw/tests/storage/ephemeral_exploration_stage3_regression.py): UNIT 증거와 실패 셀의 실제 범위를 대응할 대상.

이 문서는 현재 repo의 텍스트·선행 리뷰·사용자 보고를 대조한 **미실행 작업 명세**다. 과거 보고의 전면 완료 주장과 source hash 자체는 실제 통합 성공의 대체 증거가 아니다. 이번 문서 작성에서는 게임 테스트·Maker·billing을 실행하지 않았고, 실제 절감량이나 배포 성공을 새로 주장하지 않는다.

---

## 19. 2026-09-27 실제 실행 인계 상태

### 19.1 현재 요약

**RV 보정과 host 핵심 경로는 상당 부분 완료됐지만 전체 Stage3 검증은 아직 종료되지 않았다.**

- 완료: RV 계측·설정·ClockDriver·semantic comparator 보정, IC-HANDOFF, IC-L1, IC-L2, IC-LOAD, IC-LEAK.
- 부분 완료: IC-FAULT — host-integrated 4셀, 유효 UNIT 재사용 6셀, BLOCKED_HARNESS 1셀, NEEDS_HOST_REVALIDATION 1셀.
- 실패/다음 작업: IC-LIFE — source-stable 실행이 CHARACTER_HEAVY_INJURY에서 실패.
- 미실행: IC-CLOSE, IC-NATIVE, IC-BILLING.
- 운영 writer는 계속 OFF다. Maker/에디터 직접 실행, native billing, 배포·게시를 하지 않았다.
- 같은 worktree에 다른 세션의 item/skill balance dirty 변경이 많이 있다. reset/stash/clean/revert하지 말고 Stage3 관련 파일만 좁게 수정한다.

### 19.2 이번 세션에서 완료한 RV 보정

tools/msw/probes/stage3_integration_completion_probe.py를 기존 connected producer/dispatch/settlement 재사용 구조 안에서 확장했다. 새 전체 lifecycle framework는 만들지 않았다.

완료 내용:

1. OperationalFlagData.csv의 현재 boolean default를 읽고 EPHEMERAL_EXPLORATION_WRITER만 arm override한다. unknown flag를 암묵 true로 만들지 않는다.
2. 현재 codec 설정을 명시적으로 사용한다. 특히 EnableActiveRunPacked8191Writes=true, EnableAccountPacked8191Writes=true, EnableRecordShapeWrites=true를 기본 인자에 맡기지 않는다.
3. 현재 ExplorationJournalCodecLogic / ExplorationJournalStorageLogic을 같은 VM에 실제 로드한다.
4. 실제 owner의 current J2/buffer/checkpoint/storage 설정을 runtime에서 읽고 drift면 실패시키는 config snapshot을 추가했다.
5. ClockDriver를 추가해 _UtilLogic.ElapsedSeconds와 DateTime.UtcNow를 함께 진행시키고 등록된 30초/300초 callback을 deadline 순서로 실제 실행한다.
6. USER/GLOBAL/SORTABLE 저장 이벤트를 namespace, native method, key/raw bytes, tag, host credit model과 함께 수집한다. 이 값은 native billing이 아니다.
7. AUTO/MANUAL pair에 동일 corpus, semantic comparator, 반례 selftest, process non-zero exit gate를 연결했다.
8. 수동 마지막 전투가 FINISHED_UNCLAIMED가 된 뒤에도 pending battle replay ACK를 건너뛰지 않도록 Stage3 driver 종료 조건을 교정했다.
9. timer save 경로의 실제 PersistenceBootstrapWriteBatchLogic 누락, journal helper 누락은 성공 stub으로 숨기지 않고 authored class를 로드했다.

RV raw:

| 구분 | 원문 | SHA-256 | 주의 |
|---|---|---|---|
| AUTO pair | %TEMP%/de-stage3-rv-auto-pair-fixed-5d0574f1f2044ddbb1aa4b698a15ac76.json | 28110bc51b6145af63239b114e4eff08ca41fc1e755eb92bb74349ec00e321f4 | 동일 corpus/same-VM/semantic comparator raw. 이후 §19.4 제품 fix가 있었으므로 최종 close 직전 post-fix 재확인이 필요 |
| MANUAL pair | %TEMP%/de-stage3-rv-manual-pair-final-839966aa0e9847ca8ef97f36a0d7f77f.json | 7fda6dec2edd95cd9bbd83765661f23495ed37d5ac1055e76edd07f31322ca99 | comparator-only 재평가까지 통과. 역시 최종 제품 fix 이전 raw |

위 RV raw는 버리지 않는다. §19.4 제품 수정 이후 최종 IC-CLOSE 직전 AUTO pair와 MANUAL pair를 각각 한 번만 post-fix closure recheck 한다. RV 설계를 처음부터 다시 만들 필요는 없다.

### 19.3 source-stable host 증거

아래가 현재 가장 강한 source-stable 원문이다. TEMP 경로이므로 영구 보관으로 오인하지 말고, 다음 세션에서 필요한 작은 요약과 해시만 ReviewEvidence 대장에 옮긴다.

| Case | 상태 | 원문 / SHA-256 | 확인된 핵심 |
|---|---|---|---|
| IC-HANDOFF | PASS_HOST_INTEGRATED | %TEMP%/de-stage3-ic-handoff-postfix-058769919d384f72b4d51a0cdf9b6f4a.json / 04922b4ec758fa0660bd4966136710b172f4ba19298e6c45e36b9c7660105323 | same VM AUTO→MANUAL, handoff atomic Transact 1회, unrelated economy 0변경, 수동 진행 저장0, Claim 완료, 늦은 AUTO 요청 저장/계정 변화0 |
| IC-L1 | PASS_HOST_INTEGRATED | %TEMP%/de-stage3-ic-l1-b210d5219f684e8aa7d0321415946416.json / 5fc45912ed8ee2fe36f05629b3ff5b075ac6f6312a1490c3c4e9b9364d26aad1 | 실제 PlayerBootstrapLogic:OnUserLeave 실행, ActiveRun/RAM 정리, Resources/RunHistory 불변, 첫 cold login ephemeral cleanup 재실행0, 두 번째 login 전체 write0 |
| IC-L2 | PASS_HOST_INTEGRATED | %TEMP%/de-stage3-ic-l2-7a41a2a65210447daa87310df49d4ddd.json / 8d465ceb810bed731e526866e9d17a2aab00f4eb1b090e22ec5377ac08d57f96 | leave 없이 RAM 소실 후 raw store만 새 VM 전달. 첫 login ActiveRun NONE, 두 번째 새 VM write0, cleanup 반복0 |
| IC-LOAD | PASS_HOST_INTEGRATED 5/5 | %TEMP%/de-stage3-ic-load-bfe886a55bdd4003a177fffadf13751b.json / 8a336cf22462cddbe25293bb2dab97e513c6ade1bdd9588fa40f5b3b4af2af4c | LOAD-MISSING/CORRUPT/CLEANUP-REJECT/LOST-ACK/OTHER-RUN 모두 target 도달. 누락/손상 write0 차단, reject/lost-ACK는 ATOMIC_COMMIT_UNCERTAIN, retry 정상, 다른 SETTLEMENT auto + lifecycle SCOUT 보존 |
| IC-FAULT | 부분 | %TEMP%/de-stage3-ic-fault-ab536811d6ea4e24a069053208c633ba.json / 285fca4684cac64119ea13668cfe22d81bd9ae76a21e6c427ecd39cd83be4c3c | §19.5 참조. sourceStable=true |
| IC-LEAK | PASS_HOST_INTEGRATED | %TEMP%/de-stage3-ic-leak-78fde153df364fa2b6b3f73f00256b4d.json / d745a3621d5cff55970ab247f7c6c0183b91ad74cf490ac9e7ba66547635db5d | manual/auto/handoffManual 3모드 모두 실제 unrelated settings 저장1회, 30초 callback 10회 + 300초 callback 1회, timer storage0, decoded ActiveRun/PendingJobs 불변 |
| IC-LIFE | FAIL_PRODUCT_OR_SCENARIO_PENDING_CLASSIFICATION | %TEMP%/de-stage3-ic-life-7add49979cc04971991c6863aed23dc3.json / a94a4070af20a598376d707a96ec29a447ea79ab063c0a4138f4c2b4cf7d415b | sourceStable=true. LuaError: CHARACTER_HEAVY_INJURY |

IC-HANDOFF raw storage sidecar:

- %TEMP%/de-stage3-ic-handoff-postfix-058769919d384f72b4d51a0cdf9b6f4a.storage-events.jsonl
- SHA-256: 3d476bcf5c521c8b5a4e2f8d003f27cbd6eb69e26eb3e107926db79550236b1b
- 9 raw events, truncate 없음.

### 19.4 실제 제품 결함 발견·수정

IC-FAULT/F-HANDOFF-REJECT를 public Execute(..., AUTO_TAKEOVER, ...) 경로에서 실제 native 경계 거절로 실행했을 때 실제 제품 결함을 재현했다.

- durable UoW는 rollback되어 account/ActiveRun/Characters/PendingJobs가 원상복구됐다.
- 그러나 outer Execute가 native submit 전에 세운 RAM job.takeoverRequested=true가 실패 뒤에도 남았다.
- 기존 direct TakeOverEphemeral unit test는 outer reservation mutation을 지나지 않아 이 결함을 놓쳤다.

최소 제품 수정:

    RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua

    AUTO_TAKEOVER -> TakeOver(...) 실패 + ephemeral이면
    job.takeoverRequested = false

확인:

- Stage3 focused regression 19/19 PASS.
- 수정 후 정상 IC-HANDOFF 재실행 exit 0, sourceStable=true.
- 수정 후 F-HANDOFF-REJECT에서 durable account 복구 + RAM reservation clear 확인.

현재 관련 파일 해시:

    tools/msw/probes/stage3_integration_completion_probe.py
    bff4cb034afcbcbb64fdfdec84403121d63a5b9438bbc03ec7b8b84fd27a88da

    RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua
    b3e8c63534ded7146c9945165b9a0f1e025b630eb3d2299dd1992f802fc0dfb0

### 19.5 IC-FAULT 현재 판정

%TEMP%/de-stage3-ic-fault-ab536811d6ea4e24a069053208c633ba.json 기준:

| 셀 | 상태 | 결과 |
|---|---|---|
| F-HANDOFF-REJECT | PASS_HOST_INTEGRATED | target1/fault1, SAVE_FAILED, durable account rollback, RAM reservation clear |
| F-HANDOFF-TIMEOUT | PASS_HOST_INTEGRATED | backend after-image 적용 뒤 ACK loss, coordinator uncertainty lockout, 새 cold login에서 committed ACTIVE를 NONE으로 포기 |
| F-HANDOFF-RPCLOSS | PASS_HOST_INTEGRATED | commit+publish 성공 후 응답 유실 가정. 동일/다른 actionId 재요청 모두 현재 수동 상태 반환, 추가 commit0 |
| F-LATE-AUTO | PASS_HOST_INTEGRATED_REUSED | IC-HANDOFF 본문에서 실제 manual WAIT 뒤 stale AUTO_STEP 실행. RAM/account/store 변화0 |
| F-PREPARE | NEEDS_HOST_REVALIDATION | 현재 안전한 native-only pre-submit injection이 없어 UNIT만 존재. 제품 helper를 stub으로 바꿔 PASS시키지 말 것 |
| F-CLAIM-REJECT | PASS_REUSED_UNIT | settlement support의 failed-save rollback + retry |
| F-CLAIM-TIMEOUT | PASS_REUSED_UNIT | response-loss/reload duplicate evidence |
| F-CLAIM-RPCLOSS | PASS_REUSED_UNIT | response-loss 동일/새 request duplicate evidence |
| F-LEAVE-DURING-COMMIT | BLOCKED_HARNESS | 현재 in-memory native port가 TransactSetByInfoAndWait 내부 cooperative yield/resume을 제공하지 않아 실제 native-yield 경합을 만들 수 없음 |
| F-TERMINAL-LEAVE | PASS_REUSED_UNIT | settlement-vs-leave race unit |
| F-DRAFT-OWNER | PASS_REUSED_UNIT | terminal draft/owner header + cold login unit |
| F-ARCHIVE-CLEANUP | PASS_REUSED_UNIT | manual_claim_archive_retry_regression.py 현재 standalone 12/12 PASS |

따라서 IC-FAULT 전체를 PASS_HOST_INTEGRATED로 승격하면 안 된다.

- host-integrated: 4
- reused UNIT: 6
- BLOCKED_HARNESS: 1
- NEEDS_HOST_REVALIDATION: 1
- allRequiredHostSatisfied=false

### 19.6 회귀 fixture 보정과 현재 미해결

현재 helper ownership 분리로 오래된 회귀 loader가 깨진 부분은 제품 결함과 구분해 fixture만 최소 보정했다.

완료:

- tools/msw/tests/storage/ephemeral_exploration_stage3_regression.py
  - PendingJobSupportLogic 현재 ownership adapter.
  - 최신 header/runtime helper 재로드.
  - 19/19 PASS.
- tools/msw/tests/exploration/takeover_cancel_regression.py
  - current PendingJobSupportLogic, PublishCheckpointSession 연결.
  - 4/4 PASS.
- tools/msw/tests/storage/manual_claim_archive_retry_regression.py
  - ExpeditionPresentationViewRegistryLogic, UI bridge 현재 ownership 연결.
  - standalone main 12/12 PASS.
- tools/msw/tests/lifecycle/promotion_auto_occupancy_regression.py
  - 최신 SkillGrowthRuleCatalogLogic가 요구하는 ValidationResultLogic 추가.
  - 5/5 PASS.

남은 fixture drift:

- tools/msw/tests/league/manual_claim_recovery_regression.py
  - LeagueApplicationSupportLogic 분리까지는 반영했지만 support selection에 Failure가 빠져 여러 case가 attempt to call a nil value (method 'Failure')로 ERROR.
  - 기존 대장에서도 BLOCKED_INPUT_DRIFT_LEAGUE_HELPER 계열이었다.
  - manual_claim_archive_retry_regression.py standalone 12/12 성공과 혼동하지 말 것.
  - LIFE/CLOSE에 필요하면 LeagueApplicationSupportLogic:Failure 포함 현재 authored helper를 추가 로드한 뒤 이 파일만 재검증한다. 전체 감사를 돌리지 않는다.

IC-LIFE 최신 실패:

    sourceStable=true
    LuaError: CHARACTER_HEAVY_INJURY

현재 run_ic_life()는 정산 3연속 + 실제 pending level-up 해소를 시도하지만, 앞선 판에서 생긴 실제 heavy injury를 처리하지 않은 채 다음 manual start로 넘어간다.

다음 세션의 첫 실제 작업은 실패 위치를 재현하고, 제품의 실제 치료/facility/wait 경로 또는 같은 계정의 합법적인 다른 squad 선택으로 다음 cycle을 이어가는 것이다.

금지:

- injury 필드를 fixture에서 직접 지우기.
- start validator 무력화.
- cycle마다 새 account corpus를 만들어 연속 계정 요구를 피하기.

### 19.7 다음 세션 재개 순서

이미 PASS인 Handoff/L1/L2/LOAD/LEAK을 처음부터 다시 돌리지 않는다.

1. IC-LIFE 실패 재개
   - 최신 원문: %TEMP%/de-stage3-ic-life-7add49979cc04971991c6863aed23dc3.json
   - CHARACTER_HEAVY_INJURY가 어느 cycle/대원에서 발생했는지 좁힌다.
   - 실제 치료/facility/wait 또는 같은 계정의 합법 squad 교체로 연속 3판을 이어간다.
   - pending level-up은 현재 _stage3_resolve_pending_growth()의 실제 GrowthApplicationLogic.ResolveLevelUp 경로를 유지한다.

2. IC-FAULT 잔여 2셀
   - F-PREPARE: native submit 전 실제 product validation 실패를 만드는 정규 입력 기반 host case가 있는지 먼저 찾는다. helper 성공/실패 stub을 만들지 않는다.
   - F-LEAVE-DURING-COMMIT: 현재 host port에 cooperative yield를 관측 adapter 범위로 넣을 수 있는지 검토한다. 실제 저장 본문을 재구현해야 한다면 BLOCKED_HARNESS 유지.

3. post-fix closure recheck
   - §19.4 제품 수정 이후 source가 안정된 시점에 AUTO pair + MANUAL pair를 각각 한 번만 재캡처한다.
   - RV framework를 다시 설계하지 않는다.
   - semantic comparator/config/timer/scope/sourceStable 모두 통과해야 한다.

4. IC-CLOSE
   - experiment-state.json, README.md, coverage-map.json을 실제 최신 증거에서 갱신한다.
   - 역사 로그는 보존한다.
   - Handoff/L1/L2/LOAD/LEAK host PASS, FAULT의 부분 상태, LIFE 최종 결과를 정확히 기록한다.
   - 필수 host가 남아 있으면 allRequiredHostEvidenceSatisfied=false를 유지한다.

5. IC-NATIVE / IC-BILLING
   - 사용자 지시상 에디터를 직접 실행해야 하는 부분은 이번 세션에서 패스했다.
   - 다음 세션도 직접 실행할 수 없다면 각각 BLOCKED_ENV / UNMEASURED로 문서화만 한다.
   - host credit model을 실제 native billing이라고 쓰지 않는다.

권장 재개 명령:

    Set-Location 'C:\DungeonExplorers'
    python -B tools/msw/probes/stage3_integration_completion_probe.py --help

    $out = Join-Path $env:TEMP ('de-stage3-ic-life-' + [guid]::NewGuid().ToString('N') + '.json')
    python -B tools/msw/probes/stage3_integration_completion_probe.py --case IC-LIFE --arm candidate --max-commands 256 --output $out
    if ($LASTEXITCODE -ne 0) { Write-Output $out; throw 'IC-LIFE failed' }

영향 회귀만 필요할 때:

    python -B tools/msw/tests/storage/ephemeral_exploration_stage3_regression.py
    python -B tools/msw/tests/exploration/takeover_cancel_regression.py
    python -B tools/msw/tests/storage/manual_claim_archive_retry_regression.py

전체/core/group/release audit를 다시 돌리지 않는다.

### 19.8 다른 세션에 그대로 전달할 최신 인계 프롬프트

    C:\DungeonExplorers에서 아래 계획서를 기준으로 Stage3 잔여 검증을 이어서 진행해라.
    Docs/plan/DungeonExplorers_DB_Set_Stage3_Remaining_Verification_Plan_20260927.md

    반드시 §19부터 읽어라. §1~18은 최초 계획 원문이고 §19가 최신 실행 상태다.

    이미 완료된 것을 처음부터 반복하지 마라.
    - IC-HANDOFF PASS_HOST_INTEGRATED
    - IC-L1 PASS_HOST_INTEGRATED
    - IC-L2 PASS_HOST_INTEGRATED
    - IC-LOAD 5/5 PASS_HOST_INTEGRATED
    - IC-LEAK PASS_HOST_INTEGRATED
    - Stage3 focused regression 19/19 PASS
    - takeover_cancel 4/4 PASS
    - manual_claim_archive_retry standalone 12/12 PASS

    IC-FAULT는 전체 완료가 아니다.
    - host-integrated 4
    - reused UNIT 6
    - F-LEAVE-DURING-COMMIT = BLOCKED_HARNESS
    - F-PREPARE = NEEDS_HOST_REVALIDATION
    원문: %TEMP%/de-stage3-ic-fault-ab536811d6ea4e24a069053208c633ba.json

    실제 제품 결함을 하나 수정했다.
    LiveAutoExplorationApplicationLogic의 public AUTO_TAKEOVER가 native commit 실패 시 RAM job.takeoverRequested를 true로 남겼다.
    TakeOver 실패 + ephemeral이면 takeoverRequested=false로 되돌리는 최소 수정이 들어가 있다.
    이 수정 뒤 정상 Handoff와 Stage3 19/19은 PASS했다. 이 코드를 되돌리지 마라.

    현재 첫 재개 대상은 IC-LIFE다.
    최신 source-stable 실패:
    %TEMP%/de-stage3-ic-life-7add49979cc04971991c6863aed23dc3.json
    SHA256=a94a4070af20a598376d707a96ec29a447ea79ab063c0a4138f4c2b4cf7d415b
    오류=CHARACTER_HEAVY_INJURY

    연속 계정의 실제 injury를 fixture에서 지우지 마라.
    실제 치료/facility/wait 경로 또는 같은 계정의 합법 squad 교체로 다음 cycle을 이어가고,
    pending level-up은 실제 GrowthApplicationLogic.ResolveLevelUp을 유지해라.

    IC-LIFE가 닫힌 뒤 F-PREPARE host 가능 여부와 F-LEAVE-DURING-COMMIT harness 가능 여부를 최소 범위로 처리하고,
    마지막에 제품 fix 이후 AUTO/MANUAL pair를 closure recheck로 각각 1회 재캡처한 뒤 IC-CLOSE를 갱신해라.

    manual_claim_recovery_regression.py는 LeagueApplicationSupportLogic ownership drift가 아직 남아 있다.
    필요 시 Support Logic의 Failure 포함 실제 authored methods를 추가 로드하고 그 파일만 재검증해라.
    이 league fixture 오류를 제품 결함으로 오인하지 마라.

    다른 세션의 item/skill balance dirty 변경이 많이 존재한다.
    git commit/push/stash/reset/clean 금지, unrelated 파일 되돌리기 금지.
    Stage3 관련 최소 파일만 수정해라.

    Maker/에디터 직접 실행과 native billing은 이 세션에서 수행하지 않았다.
    직접 실행할 수 없으면 IC-NATIVE/IC-BILLING만 BLOCKED_ENV/UNMEASURED로 문서에 남겨라.
    host credit model을 실제 native billing이라고 쓰지 마라.


### 19.9 v1.2 종료 기록 (2026-09-27 22:10 KST)

**결론: 호스트에서 검증할 수 있는 범위는 닫았다. `allRequiredHostEvidenceSatisfied=false`는 F-PREPARE 한 셀 때문에 유지된다.** 제품 코드는 §19.4의 수정 한 건 외에 바꾸지 않았다. 운영 writer는 OFF다.

종료 실행 네 건은 같은 프로브 해시에서 돌았다.

    tools/msw/probes/stage3_integration_completion_probe.py  a659bed98877cf248fff1860c0040b8bb7fcc80ffb7d4544056476c9563d8db3
    source manifest (after)                                  4273e08eed086fce083de6f1f1e475b2e53657c85fa4da4cd37894c23b557e58
    LiveAutoExplorationApplicationLogic.mlua                 b3e8c63534ded7146c9945165b9a0f1e025b630eb3d2299dd1992f802fc0dfb0

| Case | 상태 | 원문 / SHA-256 |
|---|---|---|
| IC-LIFE | PASS_HOST_INTEGRATED | %TEMP%/de-stage3-final3-ic-life-d4c485ddbff84e1f983a77258ba24628.json / 9498ed84ee470dc8dc4dfdc83f6955ff3d49a3ae0e25c32714573cb7c568bf89 |
| IC-FAULT | 11/12 (host 5, 단위 재사용 6) + F-PREPARE 미완 | %TEMP%/de-stage3-final3-ic-fault-73df1aa019ad4d4f84d56b58955a0622.json / 529b550f3acf6ee6e26ccd35808169ed29ebebf56b3b127302393078c623ded0 |
| AUTO pair 사후 재확인 | PASS | %TEMP%/de-stage3-final3-ic-auto-0bdbe8d37bd745538b6bb62abfe3ecdb.json / 002ebcf7fe83c1b82547e23ceee8e38c7d5d0070f5dc04d340bcc2199c36f131 |
| MANUAL pair 사후 재확인 | PASS | %TEMP%/de-stage3-final3-ic-manual-45e2886d8c76451da5622317bd50be83.json / ad10dc451bf15df5a1ebe92b1ba0529ade664d3109e3b5b20ffc52e6239f7604 |
| IC-NATIVE | BLOCKED_ENV | 아래 참조 |
| IC-BILLING | UNMEASURED | 과금 접근 없음. `<10 SET/user/min`은 NOT PROVEN |

**IC-LIFE.** 한 계정으로 수동 3판을 연속 정산했다. 판마다 진행 저장 0건, 정산 저장 1건이다. 판 사이 HEAVY 부상 3명은 실제 치료소 `StartLifecycleJob`→`ClaimLifecycleJob`으로 치료했고, 2판 뒤 레벨업 대기 3건은 `GrowthApplicationLogic.ResolveLevelUp`으로 해소했다. 실제 플레이 결과로 패배(수동 3판)와 승리(자동 1판, winner=PARTY)를 확보했다. 긴급 탈출은 다른 파티가 이미 사용한 포트 위에서만 허용되므로 정상 입력으로 도달하지 못했다. 그래서 단위 증거(`settlement_support_evidence_regression` 10/10, `abandon_run_experience_regression` 5/5)로 대체했다. 프로브에서 바로잡은 하네스 결함은 세 가지다: 스냅샷 투영 클래스 누락, 판마다 새 VM이 GUID를 처음부터 매겨 판 ID가 겹치던 문제, 판마다 같은 치료 요청 ID가 중복 처리되던 문제. 시작 지점에서 EMERGENCY_ESCAPE를 보내던 기존 탈출 표본은 제품 규칙상 불가능한 입력이어서 삭제했다.

**IC-FAULT.** F-LEAVE-DURING-COMMIT을 BLOCKED_HARNESS에서 PASS_HOST_INTEGRATED로 올렸다. 첫 USER Transact가 백엔드에 적용된 직후, 응답이 돌아오기 전에 실제 `PlayerBootstrapLogic:OnUserLeave`를 별도 코루틴으로 시작했다. 제품의 `wait()`은 코루틴 양보로 동작하게 해 MSW의 협력적 양보 순서를 재현했고, 제품 코드는 바꾸지 않았다.
- 인계: takeover가 commit된 뒤 퇴장이 대기했다가 수동 판을 포기 처리했다. ActiveRun NONE, 보상·환불 0, 재접속 정상.
- 정산: 정산 commit이 먼저 끝났고 퇴장이 그것을 지우지 않았다. 이력 +1, CLAIMED.

F-PREPARE는 승인된 테스트 계정이 분대 1개(squad-01, 3명 모두 자동 출정 중)뿐이다. 그래서 "전투 대기 중 인계 예약 → 다른 분대로 수동 출정 → ACK" 경합을 정상 입력으로 만들 수 없다. 나머지 제출 전 실패 코드는 데이터 무결성 검사다. 분대가 2개 이상인 승인 계정이 생기면 재개한다.

**pair 비교기 보정.** 새 비교기는 아래 두 가지를 차이로 판정하고 있었다. 이전 PASS 원문의 비교기는 두 가지를 모두 이미 허용하고 있었다. 이번에 정확한 경로 목록으로 허용하고, 목록 밖 경로가 하나라도 다르면 실패하게 했다.
- 수동 ActiveRun: 정산 후 신형은 작은 헤더만, 구형은 정산된 본문 전체를 남긴다.
- 자동 ACK 후 PendingJobs.dataVersion: 구형 writer가 체크포인트를 쓸 때마다 올리는 카운터다.

수동 판은 명령 14개로 끝나 플레이 시간이 28초다. 30초 체크포인트 타이머가 발화할 수 없어 타이머 조건은 "도달 불가"로 기록한다. 실제 타이머 실행은 IC-LEAK(30초×10회, 300초×1회)로 입증되어 있다. 비교기 자체 검사(반례 거부)는 계속 통과한다.

**회귀(종료 시점).** Stage3 19/19, takeover 4/4, league manual_claim_recovery 10/10, settlement_support_evidence 10/10, abandon_run_experience 5/5 통과. league 회귀는 fixture만 보정했다: `LeagueApplicationSupportLogic`의 `Failure`를 로드하고 stub을 support에도 연결했다.
- `manual_claim_archive_retry_regression`은 17:40에는 12/12였지만 종료 시점에는 `reply=nil`로 실패한다. 21:14–21:37 사이 다른 세션이 `GameRequestBridge*` 의존성 순환 해소 P2 리팩터를 진행 중(미커밋)이었고, 그 뒤에 생긴 실패다. Stage3 소스 변경은 없었으므로 그 리팩터가 끝난 뒤 재확인한다.
- 범위 밖 `npc_command_normalization_regression`은 로더 누락(`_AutoExplorationPathIndexDomainLogic`)으로 실패하며 증거로 쓰지 않았다.

**IC-NATIVE.** Maker Play가 두 번 모두 곧바로 편집 모드로 돌아왔다. 빌드 로그에는 `GameRequestBridgeComponent` 타입 파라미터에 대한 `LEA-4002`/`LEA-1118` 오류가 있고, 같은 다른 세션의 P2 리팩터 파일이 원인이다(`Docs/plan/DungeonExplorers_Dependency_Cycle_Resolution_Plan_20260927.md` "Maker 빌드 문제와 원인(해결 중)"). 다른 세션의 진행 중 작업이라 수정하지 않았다. 재개 조건: 그 리팩터의 refresh 후 빌드 Error 0 → Play → `OPEN_MANUAL` Navigate → 정규 출정·명령·정산 → normal 로그에서 `EPHEMERAL_RUN_V1` 확인. writer 시험 override는 로컬 Maker 저장소에서만 켜고 끝나면 되돌린다.

**남은 항목.** F-PREPARE(분대 2개 이상 승인 계정), IC-NATIVE(빌드 Error 0 이후), IC-BILLING(과금 접근), archive retry 회귀 재확인(브리지 리팩터 완료 후).

### 19.10 IC-NATIVE 에디터 실측 진행 기록과 인계 (2026-09-27 23:05 KST)

**상태: 기존 방식(writer OFF) 1판은 실측을 마쳤다. 신형 방식(writer ON) 1판은 아직 측정하지 못했다.** 계측은 프로젝트의 `_DiagnosticLogLogic:StorageMetricsSnapshot()`이다. 실제 native 저장 호출을 세고, 4KB당 1크레딧 모델로 환산한다. 플랫폼 과금 카운터는 아니지만 실제 플레이 시간을 분모로 쓸 수 있다.

**기존 방식 실측 (판 B2, DUN_LOW_FOREST, 결과 패배, 입장~정산 약 5분)**

| 저장 원인 (site/reason) | 횟수 | 크레딧 |
|---|---|---|
| PLAYER_ATOMIC/MANUAL_DISPATCH (입장, 42KB) | 1 | 26 |
| PLAYER_ATOMIC/MANUAL_COMMAND (진행 중 ActiveRun, 1회 약 39KB) | 2 | 20 |
| PLAYER_DIRTY/OTHER (주기 저장) | 2 | 22 |
| USER_JSON_WRITE (리플레이 기록) | 2 | 16 |
| PLAYER_ATOMIC/SETTLEMENT_ACK (정산 확정, 114KB) | 1 | 66 |
| PLAYER_ATOMIC/OTHER (분대 변경 등) | 2 | 16 |
| 탐험 관련 합계 | | 약 166 (분당 약 30) |

LIVEOPS_RECORD/STORAGE(약 21크레딧)는 탐험과 무관한 배경 저장이라 합계에서 뺐다. 가장 큰 단일 비용은 정산 확정 저장(114KB, 66크레딧)이다. 신형 방식에서도 이 비용이 남는지가 분당 10 목표의 핵심이다.

**에디터 조작에서 확인한 사실**
- 명령·정산을 `server_main` 스크립트에서 직접 호출(`ManualCommand`, `ClaimManual`)하면 `*AndWait` 저장에서 멈춘다. 멈춘 스크립트는 계정 잠금을 메모리에 남긴다. 복구하려면 빈 스크립트로 중단한 뒤 Play를 다시 시작한다.
- 따라서 조작은 client 컨텍스트에서 실제 버튼 핸들러로만 한다. `tools/msw/probes/stage3_native_manual_driver_client.lua`가 그 경로를 쓴다.
- 정산 화면 이름은 `RESULT`, 전투 뒤 보상 화면은 `REWARD_SUMMARY`(`_RewardSummaryUILogic:Confirm`)다.
- 정산 뒤 원정 레벨업 화면은 `SKILL_CHOICE`로 뜨고 `_SkillChoiceUILogic:Close`로는 닫히지 않는다. 측정 종료 지점으로 취급한다.
- 운영 스위치는 client에서 `RequestExecuteOperatorCommand(bridge, "flag EPHEMERAL_EXPLORATION_WRITER true", id)`로 바꾼다. Maker 로컬 저장소에만 반영되고, 로그는 `DE-P2 FLAG_CHANGED`다. **현재 로컬 값은 true로 켜져 있다.**
- 테스트 계정은 분대 1개(squad-01)다. 판마다 중상자가 생기므로 시작 전에 건강한 3명을 확인하고 `RequestSetSquad`로 바꾼다. 필요하면 `RequestStartLifecycleJob(HEAL_HEAVY)`로 치료하고 완료된 작업은 `RequestClaimLifecycleJob`으로 수령한다.
- 마지막 확인 값(23:00 전): ActiveRun version 1676, squad version 65(64에서 분대 변경 1회 성공), 건강 인원 char-guardian·SCOUT_JOB_4·SCOUT_JOB_9. 다음 세션은 이 값을 다시 읽어서 쓴다.

**신형 방식 판 C1이 측정되지 않은 이유.** 분대 변경은 성공했다. 입장 요청을 보낸 뒤 `OPEN_MANUAL`을 해도 화면이 MANUAL_DUNGEON에 머물고 `view.Run`이 비어 있어, 조작 스크립트가 명령 0개로 끝났다. StartRun 응답(`CLIENT_RESULT operation=StartRun`)을 확인하지 못했다. 이후 Play가 종료됐고, 그때 `DE-EPHEMERAL LEAVE_TERMINAL_FENCE_FAILED code=PERSISTENCE_NOT_READY`와 `DE-PH3 LOAD_TERMINAL reason=EPHEMERAL_TERMINAL_FENCE_FAILED`가 남았다. 이 현상이 제품 결함인지는 아직 분류하지 않았다.

**다음 세션 순서**
1. Play → `server_main`에서 계측 스냅샷, 스위치 값(`IsFeatureEnabled`), ActiveRun 상태, 건강 인원을 읽는다. 로드 후 ActiveRun이 NONE인지, 그리고 위 퇴장 오류의 영향이 있는지 먼저 본다.
2. 드라이버의 `__LABEL__`/`__RSVER__`/`__SQVER__`/`__M1..3__`을 채워 client에서 실행한다. StartRun `CLIENT_RESULT`가 ok인지, ActiveRun의 `storageModel=EPHEMERAL_RUN_V1`인지 확인한다. 화면이 MANUAL_DUNGEON에 머물면 `OPEN_MANUAL` Navigate 뒤 `TRANSITION_DONE`을 기다린다.
3. 판이 끝나면 스냅샷 차이를 원인별로 표로 만들어 위 기존 방식 표와 비교한다. 특히 SETTLEMENT_ACK 크기를 비교한다.
4. 끝나면 `flag EPHEMERAL_EXPLORATION_WRITER false`로 로컬 스위치를 되돌리고 `FLAG_CHANGED value=false`를 확인한다.
5. Maker 로그는 매우 크다. 읽을 때는 서브에이전트로 `S3N` 접두 줄만 추출한다. 큰 JSON을 PowerShell `ConvertFrom-Json`으로 읽지 않는다.

**인계 프롬프트**

    C:\DungeonExplorers에서 Docs/plan/DungeonExplorers_DB_Set_Stage3_Remaining_Verification_Plan_20260927.md §19.10부터 읽고
    에디터(Maker MCP)에서 신형 저장 방식(EPHEMERAL_EXPLORATION_WRITER=true, 로컬 저장소에 이미 켜져 있음)으로
    수동 탐험 1판을 실제 버튼 경로로 끝까지 플레이해 저장 크레딧을 측정해라.
    드라이버: tools/msw/probes/stage3_native_manual_driver_client.lua (client 컨텍스트, 자리표시자 교체).
    서버 스크립트로 ManualCommand/ClaimManual을 직접 호출하지 마라(AndWait에서 멈춤).
    측정 전후 _DiagnosticLogLogic:StorageMetricsSnapshot()을 원인별로 기록하고 §19.10의 기존 방식 표(약 166크레딧/5분)와 비교해라.
    퇴장 시 LEAVE_TERMINAL_FENCE_FAILED PERSISTENCE_NOT_READY가 재현되는지도 확인해라.
    끝나면 로컬 스위치를 false로 되돌리고 결과를 §19.10에 이어 적어라. Git commit/push 금지.


#### 19.10.1 신형 방식 판 C2 결과 (2026-09-27 23:20 KST)

**결론: 신형 방식은 수동 판을 시작하지 못한다. 크레딧은 측정하지 못했다.** 원인은 제품 결함이다. writer를 켜면 수동 입장이 매번 서버 예외로 끝나고 계정이 LOAD_TERMINAL로 막힌다. 판 C1(§19.10)의 증상도 같은 원인으로 보인다. 제품 코드는 고치지 않았다(요청 범위 밖, 아래 수정안 참고).

**시작 전 상태 (23:12, server_main)**
- writer=true, ActiveRun CLAIMED version 1676, squad-01 version 65
- 분대: char-guardian, SCOUT_JOB_4, SCOUT_JOB_9 (모두 부상 없음, runLock 없음)
- 빌드 로그는 21:37의 LEA-4002/LEA-1118 기록 그대로였다. 그래도 Play는 정상으로 떴다(LOAD_OK keys=13, HOME_READY).
- 계측 PRE 스냅샷(창 112초, 로그인 읽기만): BOOTSTRAP_READ 51, SHARED_GET 19, LIVEOPS_STORAGE Get 5, List 계열 7. 쓰기 버킷은 0개.

**판 C2 진행**
1. 23:13:17 client에서 실제 버튼 핸들러 `RequestStartRun(bridge, 1676, …, "MANUAL", "DUN_LOW_FOREST", "squad-01")`를 호출했다.
2. 23:13:18 `DE-PERSIST ACCOUNT_OPERATION_EXCEPTION reason=RequestStartRun … LEA-3001 LuaTableToJsonType.UnknownType`
3. 곧바로 `DE-PH3 LOAD_TERMINAL reason=ACCOUNT_OPERATION_EXCEPTION`이 났다. `CLIENT_RESULT operation=StartRun`은 오지 않았고 `view.Run`은 비어 있었다. 화면은 PRODUCT_HOME에 머물렀다.
4. 커밋 전에 예외가 났으므로 저장 쓰기는 0건이다. 다음 Play에서 ActiveRun은 CLAIMED 1676으로 그대로였고 load도 정상이었다.

**원인 (server_main에서 같은 데이터로 재현)**
- MSW native `_HttpService:JSONEncode`는 최상위 `{}`는 인코딩한다. 그러나 다른 테이블 안에 든 빈 테이블(`{ x = {} }`)이 있으면 LEA-3001을 던진다.
- 비종료 판에서 `PlayerRunStateComponent:BuildEphemeralHeader`는 `run.resultReport`를 `{}`로 채운다(`terminal and … or {}`).
- `PrepareEphemeralRuntime`이 이 헤더를 `JSONEncode(header)`로 인코딩하다가 예외를 던진다.
- 헤더 키를 하나씩 인코딩해 보니 실패하는 것은 `run.resultReport` 하나뿐이었다.
- 종료 판 경로의 `combat`·`settlement.reportFacts`도 비어 있으면 같은 식으로 실패할 수 있다. 이 경로는 실측하지 않았다.
- 자동 헤더(`SupportBuildEphemeralAutoHeader`)는 코드를 읽어 봤을 때 빈 중첩 테이블이 없다.
- 호스트 회귀가 이 결함을 놓친 이유는 확인하지 않았다. 호스트 JSON 인코더가 빈 테이블을 허용하기 때문으로 추정한다.

**퇴장 오류 재현 여부**
- 재현됐다. 23:17:08 Stop 때 `DE-EPHEMERAL LEAVE_TERMINAL_FENCE_FAILED code=PERSISTENCE_NOT_READY`와 `DE-PH3 LOAD_TERMINAL reason=EPHEMERAL_TERMINAL_FENCE_FAILED`가 남았다.
- 이것은 별개 결함이 아니다. 위 StartRun 예외로 계정 저장이 이미 막힌 뒤에 따라 나온 결과다.
- 대조 실험: 예외 없이 끝난 세션(재접속 → 스위치 끄기 → Stop, 23:20:33)에서는 fence·LOAD_TERMINAL 로그가 0건이었다.

**기존 방식과 비교:** 불가. 신형 방식 판이 한 번도 시작되지 않아 비교할 값이 없다. 기존 방식 약 166크레딧/5분(분당 약 30)은 그대로 기준값으로 남는다. 분당 10 목표는 계속 NOT PROVEN이다.

**스위치 복원:** 23:19:41 `DE-P2 FLAG_CHANGED id=EPHEMERAL_EXPLORATION_WRITER value=false`, `CLIENT_RESULT ExecuteOperatorCommand ok=true`. server_main에서 다시 읽은 값도 writer=false였다.

**재개 조건과 수정안** — 23:30에 1·2를 반영했고 3은 §19.10.2에 기록했다.
1. `BuildEphemeralHeader`에서 빈 선택 필드를 빼서 저장한다. 비종료 `resultReport`는 nil로 둔다. 종료 판의 빈 `combat`·`reportFacts`도 같은 원칙을 따른다. 읽는 쪽은 이미 `or {}`로 복원한다(CopyJsonSafe 규칙과 같다).
2. 이 결함을 잡는 회귀를 추가한다. 중첩된 빈 테이블을 거부하는 인코더 fixture를 쓰고, 수동 StartRun의 ephemeral 경로에 적용한다.
3. 위 두 가지를 마친 뒤 이 절의 인계 프롬프트대로 판 C3을 다시 측정한다. 활성 판 1676 · squad 65 · 건강 인원 3명은 그대로 쓸 수 있다.


#### 19.10.2 헤더 수정 후 신형 방식 판 C3 결과 (2026-09-27 23:48 KST)

**결론: 신형 방식 수동 1판(패배 정산)의 저장 크레딧은 86이다. 기존 방식 약 166보다 약 48% 줄었다.** 퇴장 fence 오류는 재현되지 않았다.

**수정 내용**
- `PlayerRunStateComponent:BuildEphemeralHeader`는 이제 빈 선택 필드를 헤더에 넣지 않는다. 대상은 비종료 판의 `resultReport`, 종료 판의 빈 `combat`·`resultReport`, `settlement.reportFacts`다. 값은 CopyJsonSafe 결과를 그대로 쓰므로 비어 있으면 nil이 된다.
- 비종료 판의 `combat`은 전과 같이 `{ status = "PENDING" }`이다.
- 읽는 쪽은 모두 `or {}` 또는 nil 검사를 한다(Grep으로 확인). ValidatePayload는 이 필드를 요구하지 않는다.
- 회귀 테스트 `test_manual_header_encodes_with_native_strict_encoder`를 추가했다(`tools/msw/tests/storage/ephemeral_exploration_stage3_regression.py`). native처럼 중첩된 빈 테이블을 거부하는 인코더를 쓴다.
  - 수정 전 코드: FAILED (errors=1)
  - 수정 후: 전체 20개 OK
- Maker refresh 후 빌드 로그에 PlayerRunStateComponent 관련 Error·Warning은 없었다. Error 24건은 모두 다른 세션이 작업 중인 GameRequestBridgeComponent의 LEA-1103이다.

**진행 (실제 버튼 핸들러 경로, 드라이버 LABEL=C3)**
- 스위치를 켰다. 23:35:18 `FLAG_CHANGED value=true`.
- 23:36:24 StartRun `MANUAL_START code=OK version=1677`이 나왔다. 이어서 `TRANSITION_DONE action=OPEN_MANUAL screen=MANUAL_DUNGEON`.
- 이동·이벤트·전투 명령은 모두 `DE-EPHEMERAL MANUAL_RUNTIME_ONLY`로 처리됐다. 저장 쓰기는 없었다.
- 23:40:35까지 헤더와 런타임이 모두 `CLAIMED/1702`, `EPHEMERAL_RUN_V1`이 됐다. 결과는 winner=MONSTER, FAILED, 보상 242다. 헤더 크기는 5,325B다.
- 로그 정리 중에 드라이버의 END 로그를 잃었다. 그래서 정확한 플레이 시간은 모른다. StartRun부터 CLAIMED 확인까지는 약 4분 11초 안이다.

**판 때문에 늘어난 저장 계측 (POST − PRE, §19.10 표와 같은 범위)**

| 원인 (site / reason) | 호출 | 크레딧 | 쓰기 바이트 | 기존 방식 (B2) |
|---|---:|---:|---:|---|
| PLAYER_ATOMIC / MANUAL_DISPATCH | 1 | 18 | 25,062 | 1회 26 (42KB) |
| MANUAL_COMMAND | 0 | 0 | 0 | 2회 20 |
| PLAYER_ATOMIC / SETTLEMENT_ACK | 1 | 46 | 78,262 | 1회 66 (114KB) |
| USER_JSON_WRITE / OTHER | 1 | 16 | 63,258 | 2회 16 |
| USER_JSON_DELETE / OTHER | 1 | 1 | 0 | — |
| PLAYER_DIRTY / PERIODIC_5M_SERIALIZED | 1 | 5 | 16,111 | PLAYER_DIRTY/OTHER 2회 22 |
| PLAYER_ATOMIC / OTHER | 0 | 0 | 0 | 2회 16 |
| **합계** | **5** | **86** | **182,693** | **약 166** |

- 제외한 항목: LIVEOPS_RECORD/STORAGE 쓰기·삭제 14크레딧(기존 방식에서도 약 21로 제외했다).
- 읽기 증가분도 표와 따로 적는다. SHARED_GET +34, LIVEOPS/SUPPORT 목록 +21, LIVEOPS_STORAGE Get +3, OTHER +1이다. §19.10 표에는 읽기가 없어서 직접 비교하지 않았다.
- PRE 스냅샷은 스위치를 켠 직후에 찍었다. 그래서 스위치 명령의 쓰기(AUDIT 2·SHARED 3)는 차감에서 빠진다.
- 남은 큰 비용은 SETTLEMENT_ACK(46, 78KB)와 USER_JSON_WRITE(16, 63KB)다. USER_JSON_WRITE는 호출 지점을 확인하지 않았다. 정산 초안이나 기록 저장으로 추정한다.
- 판 하나의 비용이다. 4분 안에 끝났으므로 분당으로는 약 20 이상이다. 분당 10 목표는 아직 NOT PROVEN이다.

**퇴장·재접속**
- 23:44 Stop 로그에 `LEAVE_TERMINAL_FENCE_FAILED`, `PERSISTENCE_NOT_READY`, `LOAD_TERMINAL`은 0건이었다.
- 다시 Play했을 때 헤더는 `CLAIMED/1702 EPHEMERAL_RUN_V1`, loadOk=true였다. 스위치를 false로 바꾼 뒤에도 같은 헤더가 정상으로 읽혔다.
- 따라서 §19.10의 퇴장 오류는 StartRun 인코딩 예외에서 따라 나온 것으로 결론 낸다.

**스위치 복원:** 23:48:08 `FLAG_CHANGED id=EPHEMERAL_EXPLORATION_WRITER value=false`. 다시 읽은 값도 writer=false였다.

**남은 일:** 승리 정산 판, 그리고 5분 이상 걸리는 판의 분당 비용을 측정한다. SETTLEMENT_ACK 크기를 줄일 방법을 검토한다.

#### 19.10.3 신형 단일화·이어하기 제거·분당 10 최적화 결과 (2026-09-28 05:40 KST)

**결론:** 연속 수동 플레이(20분, 5판 정산)에서 **분당 7.7 크레딧**(쓰기 5.7 + 읽기 2.0)을 측정했다. 분당 10 목표를 달성했다. 기존 방식은 약 30/분(§19.10), 신형 최적화 전은 약 20/분이었다. 커밋은 하지 않았다.

**구조 변경 (사용자 결정 반영)**
- 저장 스위치 `EPHEMERAL_EXPLORATION_WRITER`를 제거했다(CSV 행과 매니페스트 19→18). 일반·리그, 수동·자동 모두 항상 `EPHEMERAL_RUN_V1`을 쓴다.
- 구형 writer를 삭제했다: 수동 명령마다 하던 commit, live 체크포인트·저널, 30초 탐험 타이머. 로그인·퇴장 때 구형 ActiveRun과 자동 job은 폐기한다(`LEGACY_RUN_DISCARD`).
- 던전 이어하기를 제거했다: 이어하기 팝업·진행중 배지, 접속 직후 전투 재개, 리그 경기 재개.
  - 리그 판을 도중에 잃으면 0점 처리하고 입장권은 돌려주지 않는다(`ForfeitMatch`). 입장만 하고 판을 시작하지 못했으면 로그인 때 환불한다(`AbortMatch`).
- 신형 방식 결함 2건을 고쳤다.
  - 명령 안에서 정산이 끝난 경우 결과 화면이 뜨지 않던 문제: 서버 응답에 `run.terminalSettled`를 추가했다.
  - 스위치 행 삭제로 행 개수 검사가 실패해 로그인이 막히던 문제.

**크레딧 최적화 (서버 권위·영수증 중복 방지는 유지)**
- `Commit`에 `deferKeys` 옵션을 추가했다. 지정한 키는 dirty로만 표시하고 주기 저장 또는 `USER_LEAVE` 저장에 싣는다.
  - 대상: 수동·자동 출정, 초안(draft) 없는 정산, fact drain·append, 부스터 없는 레벨업, 퇴장 이탈 정리.
  - 대상 아님: 유료·운영 영수증, 부스터, 상점·우편·거래·장비 조작.
- 주기 저장을 10분 간격(`AUTOSAVE_INTERVAL_SECONDS` 300→600)과 비트랜잭션 batch(×1)로 바꿨다. 부분 실패하면 성공한 키만 ACK하고 나머지는 다음 저장에서 재시도한다.
- 수동 리플레이 보관본에서 파티별 `lastCombatReplay`를 뺐다. 보관본은 57KB에서 약 34KB가 됐다.
- 서버 공용 백그라운드 조회 주기를 늘렸다.
  - 운영 스위치·LiveOps 카탈로그 재조회: 30초 → 300초
  - 문의 정리: 60초 → 600초
  - 텔레메트리 샘플: 300초 → 900초
  - 계정 저널 보관 작업: 60초 → 300초
  - 대량 우편 작업 조회: 60초 → 300초
- 감수한 위험: MSW 서버가 비정상 종료되어 퇴장 저장이 실행되지 못하면, 마지막 저장 이후 최대 10분 동안의 탐험 보상과 비용이 함께 사라질 수 있다. 중복 지급은 생기지 않는다.

**실측 (Maker, DUN_LOW_FOREST, 실제 버튼 핸들러 드라이버)**

| 판 | 조건 | 결과 |
|---|---|---|
| C7 | 1차 최적화 후, 4판 · 12.4분 | 250 → 20/분 |
| C8 | 주기 batch ×1 적용 후, 3판 · 13.9분 | 221 → 15.9/분 |
| **C11** | 최종, 5판 · 20.0분 | **153 → 7.7/분** |
| 대기 | 탐험 없음, 12.1분 | 29 → 2.4/분 |
| A1 | 자동 1판(100 STEP) · 4.9분 | 18 (보관 7, 읽기 9 포함; 정산분은 다음 주기 저장에 반영) |

C11 원인별 내역(20분): 주기 저장 2회 53 · 리플레이 보관 5회 45 · 읽기 40 · LiveOps 기록 8 · 기타 7.

**퇴장·재접속 검증**
- 이 과정에서 결함을 하나 찾아 고쳤다. 판 도중 퇴장하면 이탈 정리 원자 저장과 dirty 저장이 따로 나가서, 앞서 받은 보상 1판분(골드 12,863)이 사라졌다.
- 이탈 정리도 defer해서 `USER_LEAVE` 저장 한 번(106KB)으로 합쳤다.
- 재검증: 1판을 정산하고 2판째 도중에 퇴장한 뒤 재접속했다. 골드 101,599(1판 보상 반영), 에너지 910(2판 비용 반영), 헤더 NONE, `DISCONNECT_ABANDON`, 잠금 0으로 모두 일치했다.

**테스트:** 관련 호스트 테스트 68개 중 41개가 통과했다.
- 나머지 실패는 다른 세션의 작업 중 변경 때문이다. 같은 입력을 제 변경만 뺀 복사본에서 돌렸을 때 실패 개수가 같았다.
- 구형 전용 테스트와 fixture는 삭제하거나 수정했다. `test_catalog.json`과 README도 갱신했다.
- 새 회귀를 추가했다: 중첩 빈 테이블 인코딩, 구형 데이터 폐기, `deferKeys`.
- Maker 빌드 Error는 0이다.

**미검증·남은 일**
- 리그 판(수동·자동)은 Maker에서 실제로 돌려보지 않았다. 호스트 회귀만 통과했다.
- 자동 판의 정산 이후 주기 저장 비용은 따로 측정하지 않았다.
- 리플레이 보관본 추가 축소는 지원 증거 용도를 확인한 뒤 검토한다. 판마다 약 9크레딧이 든다.
- `RunHistory`가 30KB로 크기 경고를 내고 있다. 보관 개수 정책을 검토해야 한다.
- 과거 checkpoint 크레딧 probe(`tools/msw/probes/credit_*`)는 삭제된 fixture를 참조한다. 해당 테스트 2개는 삭제했고, probe 파일은 남겼다.
