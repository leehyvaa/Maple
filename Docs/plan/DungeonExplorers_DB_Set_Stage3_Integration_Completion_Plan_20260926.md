# DungeonExplorers Stage3 미완료 통합 검증 보완 계획서

## v1.0 — 실제 자동 완료 한 경로부터 증명하고 확장한다

- 작성일: **2026-09-26 (KST)**.
- 작업공간: `C:\DungeonExplorers`.
- 상위 정책: [Stage3 v4.1 계획서](DungeonExplorers_DB_Set_Optimization_Stage3_Plan_20260925.md).
- 범위: 이미 구현된 Ephemeral 정책을 다시 설계하지 않고, **아직 입증되지 않은 실제 플레이·정산·재접속·실패 경계·전체 비용을 검증**한다.
- 작성 시 상태: **계획 작성만 완료. 아래 보완 작업과 신규 실험은 실행하지 않았다.** 제품·프로브·테스트·기존 실험 상태 파일은 이 문서 작성으로 변경하지 않는다.
- 우선순위: 사용자 확정 정책은 상위 v4.1을 따른다. 과거 보고서의 ‘전체 연결 완료’와 이 문서의 미충족 증거가 충돌하면, 해당 검증을 **미완료로 재분류한 뒤 실제 증거로 갱신**한다. 정책 변경 문서가 아니다.

> **첫 번째 완료 관문은 다섯 경로의 표가 아니다. 실제 출정 → 실제 전투·획득 → 실제 종료 → 실제 ClaimAuto → 실제 지급·기록 저장을 통과한 자동 한 판이다.** 이 관문이 실패하거나 계산·정산이 대체 함수라면 수동·전환 비용표와 ‘전체 통합 PASS’ 작성으로 넘어가지 않는다. 환경 차단은 차단으로 남기며, 가짜 정산으로 경로를 완성하지 않는다.

## 1. 확정 정책과 작업 범위

### 1.1 다시 선택하지 않을 정책

| 대상 | 유지할 계약 |
|---|---|
| 일반 수동 / live 자동 | 입장 비용과 작은 출정 헤더는 원자 확정. 일반 진행은 해당 접속의 서버 RAM에만 보관 |
| 진행 중 포기·접속 종료 | 미정산 보상 0, 확정 입장 에너지·티켓 미환불, 재접속 이어하기 없음 |
| 같은 접속의 자동→수동 | 현재 RAM 상태를 인계. PendingJobs→ActiveRun의 작은 헤더·필요한 대원 제한·감사만 원자 확정 |
| 전투 중 전환 예약 | 예약 저장 0. 올바른 필수 ACK 뒤 미완료라면 인계, 마지막 전투의 terminal이면 원래 정산 |
| 정상 클리어·탈출·게임 안 패배 | 기존 실제 보상·경험치·부상·완료 기록 규칙 유지 |
| 이미 확정된 정산 / 영속 최종 정산 대기 | 접속 종료로 삭제하지 않음. 중복 지급과 재추첨 금지 |
| 기존 저장 판 / 리그 | 검증된 기존 durable 경로 유지. 일반 신형 성공을 이 영역의 변경 승인으로 해석하지 않음 |
| writer | 기본 OFF 유지. 호스트 비교의 격리 입력과 운영 활성화를 구분 |

Frozen Recipe, 오프라인 자동 진행, 가방·XP 주기 요약, 30% salvage, 전투 재시뮬레이션 복구, RH/BL 등의 새 최적화는 이번에 만들지 않는다. 정상 완료 상세를 없애거나 감사를 빼서 비용을 맞추지 않는다.

### 1.2 실행을 지시받았을 때의 허용 범위

기본 변경 대상은 Stage3 전용 프로브·관련 회귀·필요한 최소 fixture/연결 코드와 기존 진행 문서다. 제품 수정은 **실제 정상 경로 또는 실패 시험으로 재현된 관련 결함**에 한해 최소 변경한다. 문서만 작성하라는 요청에서는 제품 구현·테스트 실행을 시작하지 않는다.

공용 legacy 프로브는 보존한다. 미완료 연결은 Stage3 전용 진입점에서 기존 실제 로더·계정 producer·저장 포트를 재사용해 해결한다. 파일 이름에 `actual` 또는 `production`을 붙이는 것으로 증거 수준을 높이지 않는다.

금지: Git commit/push/stash/reset/clean, unrelated dirty 덮어쓰기, 실계정 재화 주입, 운영 writer 변경·게시, 시뮬레이터 core/test/scenario 동결 위반, 전체/core/그룹/릴리스 감사 반복. 플랫폼 계정 lease·TTL·접속 소유권 잠금·장애 판정기를 추가하지 않는다.

## 2. 인수할 사실과 다시 열어야 할 증거

### 2.1 검토 기준과 한계

직전 리뷰가 확인한 소스는 다음 해시의 파일이다. **과거 검토 대상을 특정하는 값이며, 다음 실행 시 현재 소스와 다시 대조한다.** 이후 변경이 있으면 해당 차이만 분류한다.

```text
tools/msw/probes/stage3_ephemeral_lifecycle_probe.py
e7b3a358aadd8ccd3938951560f538d79f0a834c4154c7fececca4c5627c2fe3

tools/msw/tests/storage/ephemeral_exploration_stage3_regression.py
a69659df682ee153c462e7fbbd42fc74e18eff76c3ade3dce660a8f5f987c476
```

사용자가 제공한 「붙여넣은 텍스트(1).txt」는 작성자의 완료 보고다. 실제 코드 검토·실행 관측과 구분한다. 특히 보고서 13–20행의 `CreateWorkingCopy/ReplaceData/Commit` 사용은 **실제 보상 계산과 정산 application 실행을 대신하는 증거가 아니다.**

### 2.2 해결된 항목은 유지한다

| 항목 | 직전 리뷰의 관측 | 이번 처리 |
|---|---|---|
| RunSerializedSave 이중 호출 | 중복 래퍼 제거 확인 | 재구현하지 않음. 관측 래퍼 변경 시 재발 여부만 확인 |
| 컴포넌트 `_T` 공유 | 독립 `_T`, 새 객체에서 옛 검출값 조회 안 됨 | 인스턴스 생성 규칙으로 승계 |
| 저장 뒤 timeout 모사 | backend에 값을 반영한 뒤 1000004 반환 | 유효한 부분 시험으로 보존. 실제 인계·재로드 연결만 보완 |
| AUTO_TAKEOVER 진입점 | lifecycle에서 실제 Execute 호출 | 호출 유지. 실제 전후 플레이·정산이 붙어야 전체 PASS |
| 기존 단위 회귀 | 정의한 조건의 PASS가 존재 | 실행 원문·입력·의존 해시·assertion 범위가 유효하면 재사용 |

### 2.3 미완료의 구체 근거

줄 번호는 위 해시의 탐색 위치다. 다음 실행에서 현재 함수 본문으로 대응한다.

| 미완료 | 현재 검증 코드의 문제 | 보완할 대상 |
|---|---|---|
| 실제 자동 플레이 | 프로브 328–344행의 SimulateFrozenSnapshotStep가 성공만 반환 | 원 시뮬레이션·전투·드롭·XP 계산 복원 |
| 실제 수동 플레이 | 290–303행의 대체 ACK, 666–675행의 ACK 5회만 실행 | 실제 이동·전투·획득·올바른 ACK 실행 |
| 실제 정산 | 582–599 / 690–707 / 820–837행에서 200/250/300골드와 성공 이력 직접 생성 | ClaimAuto/ClaimManual 및 실제 정산 pipeline |
| 완전한 계정 저장 | 246–272행의 대체 Registry와 누락 시 기본 JSON, 437–465행의 더미 도메인 | 실제 Registry·컴포넌트·validator·layout |
| 기존 방식 비교 | CanStartJournal=false, 직접 checkpoint 쓰기·읽기·삭제 | 현재 J2·30초 버퍼링의 원 코드와 설정 |
| cold load | ready=true로 생성하고 decode 실패/컴포넌트 누락을 건너뜀 | 실제 Load·전체 검증·hook·ready 순서 |
| L1/L2 비교군 | 909–913행의 resume 문자열, 1035–1037행의 ActiveRun 직접 삭제 | 기존 실제 UserLeave/Load/재개 계약 |
| 정산/퇴장 경합 | 회귀 1113–1160행, NONE에서 Claim하여 NOT_OWNER로 거절 | 실제 terminal 판과 저장 중 순서 교차 |
| 재접속 정리 실패 | 회귀 1210–1214행의 대체 Commit 실패 | native 포트에서 실패시켜 실제 UoW/조정자 반응 확인 |
| 누출·응답 유실 | 실제 코드 일부만 연결하고 더미 값/기본 헤더로 검사 | 실제 성공 경로에서 분기한 입력·최종 물리값 검사 |

직전 리뷰의 자동 정산 직전은 `steps=5, turn=0, finished=false`, 실제 정산 클래스 미로드였다. 수동은 ACK 5회 뒤에도 `turn=1, rngState=1234, clock=1000`이었고 실제 종료 전 250골드가 추가됐다. **정상 게임의 비용·보상이 아니라 잘못 연결된 시험의 반례**로만 보존한다.

## 3. 실행 단계와 선행 관문

새 ID는 원 v4.1 요구를 실행 단위로 묶은 것이다. 원 EP-ID의 같은 증거를 재사용하며, 개수를 맞추려고 중복 실행하지 않는다.

| 실행 ID | 작업 | 진입 조건 | 완료 증거 |
|---|---|---|---|
| IC-01 | 원본 보존·상태 정정·요구 대응 | 시작 | 과거 합성 표와 현재 사실 분리, 남은 EP 요구 목록 |
| IC-02 | 실제 계정·함수 연결·동일 runtime | IC-01 | 대체 경계 목록, 실제 함수 결합, 완전한 계정 입력 |
| IC-03 | 계측·시계·단일 호출 확인 | IC-02 | key/namespace/bytes/ACK 기록, 계측기 자체 검사 |
| IC-AUTO | 실제 자동 한 판의 쌍 비교 | IC-02/03 | 실제 terminal·ClaimAuto·지급·archive·ACK |
| IC-MANUAL | 실제 수동 한 판의 쌍 비교 | IC-AUTO | 실제 수동 명령·전투·ClaimManual·M/R 기록 |
| IC-HANDOFF | 자동→수동→완료 | IC-AUTO/MANUAL | 같은 판의 RAM 연속성, 작은 헤더 이동, 최종 지급 1회 |
| IC-L1 | 정상 퇴장 뒤 새 접속 | IC-MANUAL의 실제 ACTIVE 입력 | 실제 leave 저장·전체 cold load·동일 포기 저장 반복 없음 |
| IC-L2 | leave 없이 RAM 소실 뒤 새 접속 | IC-MANUAL의 실제 ACTIVE 입력 | DB-only 로드·ACTIVE 포기·반복 정리 없음 |
| IC-LOAD | 필수 읽기·정리 실패 | IC-L1/L2 연결 | 실제 로드 실패·미확정 정리 후 사용 차단 |
| IC-FAULT | 인계/정산 실패와 경합 | 대응 성공 경로 | §10의 실제 주입 지점 도달·후속 불변식 |
| IC-LEAK | 타이머·다른 업무·backup 누출 | 실제 진행·인계 입력 | 최종 물리값 decode, 진행 쓰기 0·다른 업무 정상 저장 |
| IC-LIFE | 연속·성장·다분대·기록 수명 | 앞선 관련 경로 | 상위 §10.2/EP-E02/T12/L03의 잔여 증거 |
| IC-CLOSE | 상태·문서·한계 정리 | 가능한 호스트 작업 종료 | 증거로 계산한 상태·원문·재개 위치 |
| IC-NATIVE | Maker 정상 UI·native 동작 | 권한·격리 환경 확인 | 실제 도구 호출과 로그, 불가능하면 BLOCKED_ENV |
| IC-BILLING | 실제 정상 반복 비용 | 허용된 관측 환경 | 기존 EP-N03 조건의 billing/user-minute |

**IC-AUTO가 미완료인데 나머지 네 경로의 비용표를 먼저 다시 만들지 않는다.** 문서 정정·연결 준비는 가능하지만 전체 성공을 가정한 결과 생성은 금지한다. 자동 관문을 통과하면 같은 의존 조건에서 다음 경로부터 재개한다.

## 4. IC-01 — 원본 보존과 상태 정정

### 4.1 원본 보존

기존 [상태](../Operations/ReviewEvidence/2026-09-25/db-set-stage3/experiment-state.json), [README](../Operations/ReviewEvidence/2026-09-25/db-set-stage3/README.md), 프로브·회귀·상위 계획의 원문과 해시를 **프로젝트 밖 고유 TEMP 폴더**에 보관한다. 실제 생성에 성공한 경로만 기록한다. 이전 보고의 TEMP 경로가 지금 존재한다고 추정하지 않는다.

RUNNING 작업이 있으면 기존 PID/session/output부터 확인한다. 이미 끝난 실행을 다시 시작해 원문을 덮지 않는다. 검증 도중 관련 source/fixture/loader가 바뀌면 그 사례만 INPUT_DRIFT로 남긴다. 무관한 파일 변경 때문에 모든 성공을 폐기하지 않는다.

### 4.2 비용과 완료 상태의 재분류

다음 세대의 숫자는 원문을 보존하되 **현재 제품의 전체 비용 증거에서 제외**한다.

```text
1차 합성: 자동29→12, 수동51→16, 전환22→20, 중단7→10
이중 저장 포함: 자동28→20, 수동37→32, 전환46→40, L1 13→24, L2 12→24
최근 부분 연결: 자동19→16, 수동22→22, 전환27→26, L1 7→12, L2 6→12
역사적 산술: 64-6-17=41, 약35.94% — 보장된 상한/최소 절감 아님
```

실행자는 `economics.integratedStage3FullLifecycleMeasured`, `classification`, `realLifecycleMeasuredResults`, `progressWriteProof`, `EP-P6`, `stage3DedicatedLifecycleProbe`, `nextActions`의 서로 모순되는 완료 상태를 정정한다. 유효한 단위 PASS를 FAIL로 바꾸지 말고 **UNIT/PARTIAL/HOST_INTEGRATED/NATIVE/BILLING을 분리**한다.

상위 계획의 최신 상태와 마지막 실행 결론에 남은 ‘≤41 상한’도 조건부 산술로 바로잡는다. 당시 원문과 후속 정정을 구분하고, 역사적 로그를 조용히 덮어쓰지 않는다. JSON·버전·문서 해시가 맞다는 이유만으로 게임 검증을 PASS로 올리지 않는다.

### 4.3 기존 EP 요구와 증거 연결

`coverage-map`에 다음을 기록한다: 원 EP-ID, 실제 테스트명, source/fixture 해시, assertion 범위, 원문 위치, 재사용/부분/미실행, 이 계획의 실행 ID. README의 유사한 이름을 실제 선택자로 가정하지 않는다.

주요 대응은 IC-AUTO/MANUAL→EP-S04/S05/X01, IC-HANDOFF→EP-T02/T03/T04, IC-L1/L2/LOAD→EP-S08/S09/S15/S16, IC-FAULT→EP-S10/S11/S12/S14/T06–T10, IC-LEAK→EP-S06/T11, IC-LIFE→EP-E02/X02/L01–L03/T12다. 이 대응만으로 해당 EP가 PASS가 되지는 않는다. 다른 입장·취소·유료 소모·권한·드레인 요구도 기존 유효 증거를 연결하고 빈 부분을 숨기지 않는다.

## 5. IC-02 — 실제 실행 환경 구성

### 5.1 기존 연결 기반을 선택적으로 재사용

| 기존 소스·지점 | 재사용할 부분 | 그대로 가져오면 안 되는 가정 |
|---|---|---|
| `credit_connected_account_probe.py`의 `account_case/generate_account` | 실제 도메인·스키마에 맞는 출발 corpus | 결과를 맞추기 위한 재화·roster 임의 대입 |
| `credit_connected_bootstrap_probe.py`의 `bootstrap_case/load_once` | 실제 로드·검증·ready·hook·분리 저장소 | 과거 ‘13 물리 키/4 hooks’ 고정. 현재 Registry·hook을 확인 |
| `credit_authored_exploration_flow_probe.py`의 `_prepare_account_components`, `_restore_authored_scheduler` | 실제 캐릭터·분대·계산·전투·드롭·CSV 규칙 | inherited fixture에 남은 대체 메서드 |
| 같은 파일의 `_measure_connected_dispatch` | 실제 `FacilityJobApplicationLogic.StartAutoExploration` 연결 | `active['liveCheckpoint']` 필수, 반환 시 runtime 유실 |
| 같은 파일의 `run_authored_live/run_authored_takeover` | STEP/올바른 배틀 ACK 선택·bounded driver | checkpoint로 새 VM 재구성, 고정 thin header version, 예약 영속화 요구 |
| `credit_connected_settlement_probe.py`의 `_install_settlement_products` | 실제 Claim·정산·archive·ACK 의존 설치 | 과거 선택 메서드에 없는 신형 helper를 성공으로 대체 |
| 같은 모듈의 `measure_connected_settlement(..., supplied_front=...)` | 동일 계정/판 검증·실제 정산·기록 검사 | Execute가 이미 정산했는데 다시 Claim, CLAIMABLE 강제 변경 |
| `credit_full_flow_probe.py`의 `_actual_leave`, `_actual_cold_archive` | 실제 UserLeave·완료 기록 reader | 같은 모듈의 역사적 `measure_settlement/measure_connected_settlement/composite`를 완전 정산으로 오인 |
| `credit_tagged_storage_ports.py` | scoped ByInfo 연결·tag 보존·단일 이벤트 | 전역 handle 반복 장식·미지원 페이지 성공 처리 |
| `credit_buffered_exploration_probe.py`의 `CheckpointCadence` | 실제 시계·주기 callback 구동 원리 | 0시간 ACK 수요 모델을 실제 UI 시간으로 보고, 과거 API mapping 무검증 사용 |

위 도구는 **재사용할 구현 근거**이지 현재 Stage3에서 수정 없이 PASS한다는 보증이 아니다. 필요한 로더·연결 차이만 Stage3 전용 코드에 적응한다. 같은 이름의 역사적 fragment와 실제 연결 함수가 서로 다른 모듈에 있으므로 import 경로를 고정한다.

### 5.2 정상 한 판은 같은 객체에서 끝까지 진행

1. 정적 CSV·native 포트·실제 제품 메서드를 먼저 설치한다. 자동 마지막 Execute가 ClaimAuto를 호출할 수 있으므로 **정산 의존성도 첫 STEP 이전에** 설치한다.
2. 실제 bootstrap 또는 출처가 있는 완전한 계정 corpus로 시작한다. 계정 생성 비용은 별도 페이즈다.
3. 한 branch의 입장→진행→인계→정산은 **같은 Lua VM·owner·도메인 인스턴스·저장소**를 사용한다.
4. 단계마다 새 하네스를 만드는 기존 helper는 동일 `_case/owner`를 전달하도록 적응한다. Candidate의 full runtime을 파일로 전달해 다음 VM에 주입하는 것을 정상 연결·재접속 검증으로 쓰지 않는다.
5. Baseline과 Candidate는 서로 독립 VM·저장소 복사본으로 실행한다. 전역 store·클래스 상태를 공유하지 않는다.
6. 실제 재접속 시험에서만 새 VM을 만들며, §9의 raw 저장값과 외부 입력 외에 옛 runtime을 넘기지 않는다.

`mlua_test_harness.load_class()`는 이미 로드된 클래스면 기존 객체를 반환한다. `only=`로 다시 불렀다고 필요한 추가 메서드가 설치됐다고 판단하지 않는다. source-derived reload는 인스턴스 생성 전에 완료하고, `_reload/_extend`가 보존한 메서드에 대체 함수가 남았는지도 확인한다. 활성 runtime 중간에 클래스를 바꿔 초기화하지 않는다.

### 5.3 실제 코드와 허용 대체 경계

**실제 코드 필수:** 출정 검증/차감, Execute/Advance/SimulateFrozenSnapshotStep, 수동 명령·배틀 ACK, 전투·보상·XP, TakeOverEphemeral, ClaimAuto/ClaimManual/SettlementLogic, 관련 도메인, UoW, DBManager, SaveCoordinator, Registry 수집·검증, 코덱/layout, 감사/영수증, archive/retention, 로그인 복구.

**대체 가능:** DataStorage native I/O, 엔진 JSON·시계·타이머·엔티티 조회의 최소 호스트 포트, 현재 CSV를 제공하는 DataService, 사전 고정·검증한 외부 응답 fixture. 각각 실제 계약·비용 포함 범위·한계를 기록한다. 업무 권한·데이터 검증을 무조건 `true`로 바꾸는 권한은 아니다.

컴포넌트의 `GetData/CreateWorkingCopy`는 실제 PayloadJson에서 읽어야 한다. Inventory/History/Outbox/Core/Quest/Achievement를 초기값만 반환하는 더미로 바꾸지 않는다. `GrantExpeditionExperience`, 대원 잠금·해제, archive를 no-op으로 만들지 않는다.

### 5.4 함수 결합 증거

`bindings`에 핵심 메서드별 원 source path/hash, 실제 로드된 메서드, 바인딩, 관측 wrapper의 원본을 기록한다. 관측 wrapper는 **원 함수를 한 번만 호출하고 모든 반환값·예외·yield를 그대로 전달**한다. 이름이나 클래스 로드 횟수만으로 실제 실행 여부를 판정하지 않는다.

준비 이후 핵심 계산·정산 메서드가 대체되면 `HARNESS_CONTRACT`로 중단한다. 거대한 새 추적기를 만들 필요는 없지만 출정·step·실전투·Claim·지급·저장·archive의 실제 호출과 결과는 남겨야 한다. 호출 수 0인 계층을 전체 연결에 포함하지 않는다.

## 6. IC-03 — 계측과 시간의 신뢰성

### 6.1 저장 이벤트

최종 native 요청을 한 번 기록한다. 한 업무에 여러 정당한 저장 요청이 있을 수 있으므로 ‘업무당 API 무조건 1회’로 제한하지 않는다. 실제 후속 저장과 관측 중복을 구분한다.

```json
{
  "schemaVersion": 1,
  "eventId": "example-only",
  "caseId": "IC-AUTO",
  "arm": "candidate",
  "phase": "SETTLEMENT",
  "businessReason": "AUTO_SETTLEMENT",
  "nativeMethod": "TransactSetByInfoAndWait",
  "storeNamespace": "USER:<fixture-alias>",
  "atLogicalMs": 0,
  "requestOrdinal": 0,
  "values": [
    {"key": "<actual-key>", "version": "", "tag": "", "utf8Bytes": 0, "rawSha256": null}
  ],
  "returnCode": null,
  "returnedKeys": [],
  "appliedInHostStore": null,
  "ackObservedByProduct": null,
  "failureInjectionId": null,
  "creditModelVersion": "TO_BE_VERIFIED",
  "nativeBillingObserved": false
}
```

위는 **출력 형식 예시이지 측정 결과가 아니다.** 0/null을 실행값으로 그대로 사용하지 않는다. 전체 raw 값은 TEMP의 해시별 blob에 저장하고 이벤트에서 참조한다. 민감정보는 공개 요약에 노출하지 않는다.

준비 단계에서 다음을 확인한다.

- Lua 배열을 Python으로 넘길 때 `list(luaTable)`의 숫자 첨자를 key로 기록하지 않는다. 실제 배열 값을 꺼내 모든 key가 문자열임을 검사한다.
- USER의 profile별, GLOBAL의 name별, sortable의 name별 store를 분리한다. 모든 서비스가 같은 딕셔너리를 반환하지 않는다.
- ByInfo Key/Version/Tag, List/ListSorted, 페이지와 반환 코드를 보존한다. 미지원 API·페이지면 명시적으로 차단하고 빈 성공·0비용으로 넘기지 않는다.
- Set/Batch/Transact는 layout·압축·감사 추가 후 UTF-8 bytes로 집계한다. 호출 수와 크레딧을 별도 열에 둔다.
- 기존 모델 `max(1,ceil(bytes/4000))`, Transact 배수, GET/삭제/List 계산은 실행 시 공식 계약과 대조한다. 미확인 실패 과금은 별도 unknown으로 남긴다.
- 3,999/4,000/4,001 및 7,999/8,000/8,001바이트, 한글·escape, 여러 값, namespace·tag를 계측기 자체의 작은 검사로 확인한다.
- 계측 때문에 DB에 추가 로그를 쓰지 않는다. 관측 목적으로 추가한 native 읽기는 진단 비용으로 구분하고 정상 UI 요청과 섞지 않는다.

### 6.2 시간·JSON·난수 입력

두 branch의 초기 account·catalog·전략·외부 입력·host JSON 방식·native GUID 조건·게임 RNG 조건을 고정한다. 현재 J2의 압축·journal·buffering을 임의로 OFF하지 않는다. 원칙적으로 바꾸는 것은 Ephemeral writer 입력뿐이다.

엔진 DateTime epoch, Unix 시각 규칙, ElapsedSeconds, timer deadline을 하나의 clock driver로 일관되게 진행한다. NowUtcMs는 1000 고정인데 DateTime만 증가하는 구조를 금지한다. 현재 단위와 기존 source-derived timing을 확인한다.

30초 callback을 실제 발화시킨다. 5분 callback은 누출 전용 사례에서 실행할 수 있지만, 인위적으로 넘긴 시간을 정상 SET/user/min의 분모로 사용하지 않는다. 기존 0시간 ACK 모델은 **호스트 수요 상한 가정**으로 표시하고 실제 전투 재생시간이라고 부르지 않는다.

JSON 정렬 등 호스트 인코딩 조건을 두 branch에서 같게 하고 공개한다. Native byte 완전 일치까지 주장하지 않는다. 저장 GUID 호출 수 차이가 게임 seed에 영향을 주면 입력 비동등으로 설명하며, 출정 후 seed를 고쳐 맞추지 않는다. 무의미한 ID 차이의 좁은 대응표와 게임 RNG·아이템 결합을 지우는 광범위한 제외는 다르다.

## 7. IC-AUTO — 첫 번째 실제 자동 완료 관문

### 7.1 입력과 실제 출정

완전한 account producer 또는 출처가 있는 유효 corpus 하나를 선택한다. 일반 비리그 분대, 현재 유효 던전, 전략·난수 조건을 manifest에 먼저 기록한다. 정상 경로에서 전투·획득을 관측할 수 있는 기존 입력을 사용한다. 결과가 좋게 나올 때까지 seed를 탐색하거나 실행 뒤 적을 약화하지 않는다.

1. 실제 로드 완료 후 모든 논리 도메인과 물리 store를 보존한다. 초기 생성·migration·login hook 비용은 별도다.
2. 실제 `FacilityJobApplicationLogic.StartAutoExploration` 또는 현재의 동일 정규 진입점을 호출한다. Persist helper만 실행하고 전체 출정이라 부르지 않는다.
3. 실제 입장 소모·operationId와 규칙상 에너지/티켓 차감을 확인한다. `energy=80` 같은 결과값을 직접 넣지 않는다.
4. 원자 성공 전에 runtime을 공개하지 않는지, 같은 요청의 비용 중복 처리가 없는지 기존 증거와 연결한다. 중복 진단은 정상 비용에 섞지 않는다.
5. Candidate의 작은 header와 RAM이 같은 runId로 결합하고 재개용 초기 checkpoint/frozen archive writer가 0인지 확인한다. Baseline은 현재 원 저장 방식을 사용한다.

### 7.2 실제 진행 드라이버

드라이버는 권위 상태를 **읽어서 합법적인 다음 요청만 선택**한다. 게임 데이터를 수정하지 않는다.

```text
현재 실제 runtime/legacy 상태 읽기
  ├─ 정상 정산·완료 응답 수신 → 결과 확인으로 이동
  ├─ 유효 pending battle 존재 → 정확한 battleId로 기존 ACK
  ├─ 사용자 선택 대기 → manifest에 정한 유효 선택을 기존 입구로 전달
  ├─ 다음 STEP 시각 전 → 정규 대기 시각까지 clock 진행, due timer도 실행
  └─ 진행 가능 → AUTO_STEP
```

신형의 expectedVersion은 RAM 권위 버전에서 읽는다. 입장 때의 얇은 header 버전을 계속 쓰지 않는다. checkpoint 필수 helper는 read-only 상태 접근부만 분기하고, runtime missing을 seed 재생·빈 세션으로 보충하지 않는다.

Execute/Advance뿐 아니라 `SimulateFrozenSnapshotStep`, 실제 전투·드롭·XP 계산이 원 source여야 한다. 최소 한 번의 실제 전투와 실제 획득/XP 경로를 관측한다. 해당 입력에서 그 조건이 발생하지 않으면 입력 한계로 남기고 보상을 넣어 통과시키지 않는다. 매 STEP마다 모든 지표가 증가할 필요는 없으며 전체 행동·상태 trace로 검증한다.

maxCommands는 기존 bounded driver를 출발점으로 manifest에 고정한다. 상한 초과는 마지막 상태·응답·대기 이유를 보존하고 실패한다. finished=true 또는 CLAIMABLE을 직접 설정하지 않는다.

### 7.3 terminal과 자동 정산의 연결

신형은 마지막 Execute 안에서 ClaimAuto까지 실행할 수 있다. **정산 의존성을 미리 설치하고, 실제 ClaimAuto 입구에서 원 함수를 한 번만 호출하는 관측을 둔다.** 반환 후 runtime이 없어졌다고 복원하지 않는다.

Legacy가 별도 Claim을 요구할 때만 정상 CLAIMABLE 확인 후 그 요청을 보낸다. 이미 정산된 Candidate에 추가 Claim을 넣어 정상 비용을 늘리지 않는다. 옛 supplied_front 형식에 맞추려고 신형 job을 CLAIMABLE로 덮지 않는다.

실제 Claim 입구에서 다음을 채집한다: runId, 서버 terminal 이유, 실제 finished/claimable 조건, 필수 배틀 ACK 여부, 참여자, 현재 가방·누적 XP·부상 입력, 확정 입장 처리, 호출 원인. 이는 관측값이며 프로브가 생성한 완료 결과가 아니어야 한다.

### 7.4 반드시 자동 실패로 처리할 조건

| 검사 | 성공 조건 | 인정하지 않는 대체 |
|---|---|---|
| 출정 | 실제 입장 입구·차감·영수증 대응 | Resources 불변인데 입장 처리됐다고 가정 |
| 플레이 | 원 step/전투/획득 처리와 상태 변화 trace | step 카운터만 증가·성공 stub |
| 종료 | Claim 전 정규 terminal·필수 ACK 조건 성립 | finished=false에서 보상 추가 |
| 정산 | 실제 ClaimAuto와 해당 SettlementLogic 처리 실행 | Commit의 reason만 AUTO_SETTLEMENT |
| 보상 | 실가방·XP 입력으로 기존 규칙이 실도메인에 적용 | 200골드·SUCCESS 이력을 직접 삽입 |
| 저장 | 실제 UoW→Registry 검증→codec/layout→audit→native | 필수 누락을 기본 JSON으로 보충 |
| 단일 지급 | 같은 settlement identity의 성공 경제 효과 한 번 | 재시도마다 별도 지급 |
| 기록 | 실제 완료 archive·이력·ACK·retention 참조 | archive 성공 no-op |
| 의미 동등성 | 정상 보상·XP·부상·완료 기록 의미 동일 | 넓은 차이 제외로 불일치 은폐 |

**함수 호출 0, 주입 미발화, 전제 미도달, 필수 도메인 누락은 목적 검증의 PASS가 아니다.** 이 표를 runner의 명시적인 assertion으로 만든다. 기존 unit 19/19로 대신하지 않는다.

### 7.5 다음 단계로 넘어갈 증거

동일 입력의 두 branch, bindings, 실제 명령 trace, terminal witness, 실제 Claim·경제 효과, 최종 물리값, 완료 기록, 비용 이벤트, 좁은 의미 비교 allowlist, source/fixture hash, 남은 cleanup 의무가 모두 있어야 IC-AUTO를 `PASS_HOST_INTEGRATED`로 올린다.

정상 Claim 한 번이 여러 정당한 native 저장을 필요로 하면 그대로 집계한다. 전체 정산을 한 API로 억지로 바꾸거나 실제 보상 부분을 생략해 숫자를 낮추지 않는다.

## 8. IC-MANUAL / IC-HANDOFF — 같은 기반으로 확장

### 8.1 실제 수동 완료

실제 `ManualExplorationApplicationLogic.StartRun`에서 시작한다. 현재 지원되는 명령·UI 계약을 읽고 이동·실전투·획득·필요한 선택·정확한 ACK를 실행한다. **존재하지 않는 전투에 ACK만 다섯 번 보내는 루프를 금지한다.**

새 클라이언트 API나 복잡한 공략 AI는 만들지 않는다. 기존 회귀의 유효 경로 또는 공개된 노드·선택지만 사용하는 사전 고정 규칙으로 요청한다. 실행 전의 유효 fixture 준비와, 플레이 시작 후 게임 상태 직접 조작을 구분한다.

정규 terminal 뒤 실제 ClaimManual을 호출한다. M의 PrepareDrain, 관련 Quest/Achievement/Outbox, R의 정상 리플레이, 원정대 성장·부상·XP·Inventory·영수증까지 연결한다. 차이가 없는 도메인의 저장을 강제하지 않으며 필요한 도메인을 빼서 비용을 낮추지 않는다.

30초를 넘기는 대표 진행을 포함해 정규 timer가 두 branch에서 실행됐음을 보인다. 자연스럽게 짧은 판은 짧은 표본으로 남긴다. 비용을 부풀리기 위한 강제 checkpoint나 분당 지표를 낮추기 위한 대기시간 삽입은 금지한다.

### 8.2 자동→수동→완료

같은 실제 자동 run의 비terminal 상태에서 정규 전환 요청을 실행한다. 즉시 전환과 실제 전투 중 예약→정확한 ACK의 EP-T02/T03은 같은 기반으로 선택 실행한다.

전환 전후 위치·HP·가방·XP·부상·RNG·보스·run/입장/정산 ID를 비교한다. 허용된 mode/version 외의 차이는 설명돼야 한다. 정상 변환이 표현을 바꾸는 경우 정확한 대응 규칙을 적고, 게임 결과를 재계산해 맞추지 않는다.

native 최종 ActiveRun/PendingJobs/Characters/audit를 실제 decode해서 작은 헤더 이동임을 확인한다. 전체 세션이 어떤 값에라도 들어가면 실패다. 저장 성공 뒤에만 수동 RAM이 공개되고 이전 자동이 진행되지 않아야 한다.

그 뒤 실제 수동 행동을 최소 한 번 실행하고 실제 ClaimManual로 마무리한다. 자동 획득과 수동 획득을 두 번 지급하지 않고, 정상 완료 기록에 두 구간이 보존되는지 확인한다. 마지막 배틀이 terminal이면 수동 판 생성 없이 원래 정상 정산으로 가는 별도 셀을 둔다.

## 9. IC-L1 / IC-L2 / IC-LOAD — 실제 cold 접속과 종료 비용

### 9.1 공통 로드 경계

새 접속은 원칙적으로 **새 Lua VM**으로 만든다. 이전 owner·callback·_T·decoded runtime·ready 값을 넘기지 않는다. 전달 가능한 것은 namespace별 저장 raw bytes·native metadata·동일 정적 입력·외부 clock 조건뿐이다.

1. 새 VM에 원 source를 로드하고 실제 Registry가 요구하는 전체 도메인 컴포넌트를 만든다. 현재 등록 개수를 근거로 하며 13개의 가짜 JSON으로 채우지 않는다.
2. 실제 DBManager 로드 입구, layout 확장, codec, schema/validator, hydrate를 실행한다. 개별 decode 실패를 continue로 무시하지 않는다.
3. 현재 AccountLoginHookRegistry에 **실 EPHEMERAL_EXPLORATION hook**을 연결한다. 기존 helper의 과거 4개 hook만으로 충분하다고 가정하지 않는다.
4. RequestReady는 실제 로더의 성공 전이로만 true가 된다. 생성 시 강제 true는 금지한다.
5. 물리 bundle 안의 논리 도메인을 먼저 확장한다. 별도 물리 키 부재와 필수 논리 도메인 소실을 혼동하지 않는다.
6. 신규 계정·정식 migration의 허용 초기화는 기존 규칙대로 수행한다. 기존 필수 데이터 파손을 시험용 기본값으로 대체하지 않는다.

### 9.2 L1 — 정상 UserLeave 정리 후 재접속

실제 입장→실제 진행의 ACTIVE 입력에서 정규 UserLeave→FlushOnLeave를 호출한다. Prepare 함수만 실행하고 leave 전체라고 부르지 않는다. 정상 terminal 보호, ACTIVE 포기, 다른 dirty 저장을 모두 계측한다.

성공한 store를 export하고 이전 VM을 버린 뒤 새 VM에서 §9.1을 실행한다. 실 Resources·Characters에서 입장비 미환불, 해당 판 미정산 아이템/XP 추가 0, 해당 run 제한 해제를 검사한다.

같은 날 같은 조건으로 다시 새 접속해 **동일 판의 포기 저장이 반복되지 않는지** 확인한다. 로그인 GET, 합법적 자연회복·일일 hook I/O까지 0이라고 요구하지 않는다. 이미 정산 완료 또는 영속 terminal draft가 있는 판은 ACTIVE와 구분해 보호한다.

### 9.3 L2 — leave 없이 RAM 폐기 후 재접속

같은 실제 ACTIVE 입력에서 leave를 호출하지 않고 store만 export한다. 이는 **호스트의 RAM 소실 모델**이지 실제 플랫폼 내부 장애를 일으킨 증거가 아니다.

새 VM의 실제 로드에서 이전 runtime 부재를 확인하고, 검증된 ACTIVE만 0보상·미환불로 닫는다. 해당 제한 해제 저장이 확정되기 전에는 새 출정과 그 대원 이용을 허용하지 않는다. 다음 새 접속에서는 같은 정리가 재발하지 않아야 한다.

### 9.4 비교군의 실제 동작

Baseline에도 실제 UserLeave/Load/기존 재개 규칙을 사용한다. `{"resume":true}` 저장이나 ActiveRun 직접 삭제는 금지한다. Baseline은 재개 대기, Candidate는 포기 종료이므로 최종 상태 동일성이 아니라 **각 정책대로의 결과**를 검증한다.

입장·같은 중단 전 진행·leave·cold read·cold cleanup·잔존 의무를 분리한다. 재개 대기인 Baseline을 수명 전체 종료 비용이라고 부르지 않는다. 과거 +3/+5/+6/+11/+12는 합격 조건도 예상 정답도 아니다.

### 9.5 읽기·정리 실패 셀

실제 유효한 기존 account의 native 응답 또는 보관 blob에 실패를 주입한다. 정상 성공 fixture에서 게임 값을 조작하는 것과 분리한다.

| 셀 | 주입 위치 | 필수 결과 |
|---|---|---|
| LOAD-MISSING | 기존 필수 논리 도메인에 해당하는 읽기 누락 | 실제 loader의 거절/기존 안전 복구. 가짜 초기값으로 포기·지급하지 않음 |
| LOAD-CORRUPT | header/receipt/필수 terminal draft의 손상 raw | ACTIVE/NONE 임의 추정 금지. 안전 확인 전 새 출정 차단 |
| CLEANUP-REJECT | EPHEMERAL_LOGIN_ABANDON native 제출 미적용 거절 | 실 UoW·조정자 rollback/fail-closed, 다음 새 접속에서 1회 정리 |
| CLEANUP-LOST-ACK | 올바른 원자 값은 backend 적용, 응답만 유실 | 추가 저장 차단. 다음 접속에서 이미 정리됐다면 재포기 없음 |
| OTHER-RUN | 다른 분대·시설·SETTLING 제한과 공존 | 해당 run 제한만 해제, 다른 업무 보존 |

## 10. IC-FAULT — 실제 실패 지점 도달부터 확인

### 10.1 모든 실패 셀의 공통 전제

대응하는 **실제 성공 경로**에서 분기한다. 같은 account/run/source 조건을 유지하며, 처음부터 NONE/NOT_OWNER/DOMAIN_MISSING인 요청으로 검사를 끝내지 않는다.

주입을 `case/phase/reason/native method/runId/occurrence`로 좁히고 **targetReached>0, faultTriggered=1**을 요구한다. 사전 거절·주입 미발화·저장 미도달이면 입력/하네스 문제이며 목적의 실패 검증은 PASS가 아니다.

backend 적용 여부와 제품이 ACK를 확인했는지를 분리한다. 호스트만 미적용을 알고 제품은 불명으로 처리한다면 기존 보수적 차단을 유지한다. UnsafeSession을 손으로 해제하지 않는다.

### 10.2 필요한 실패·경합 셀

| 셀 | 실제 전제와 주입 | 성공 조건 |
|---|---|---|
| F-PREPARE | 유효한 자동 run의 detached 변환/검증 등 native 제출 전 실패 | 원 자동 HP·bag·XP·RNG·mode 불변, 수동 미공개, native 요청0 |
| F-HANDOFF-REJECT | 실제 인계의 owner 원자 저장을 1회 거절 | 모든 참가 payload·제한 복구. 이미 처리한 배틀 ACK까지 되돌리지 않음 |
| F-HANDOFF-TIMEOUT | 올바른 after-image 전체를 적용한 뒤 timeout 등 불명 응답 | 실제 조정자가 차단. 추가 진행/저장 없음, 새 접속의 ACTIVE는 확정 헤더로 포기 |
| F-HANDOFF-RPCLOSS | 실제 commit+publish 성공 후 클라이언트 응답만 유실 | 같은 접속 동일/다른 actionId 재요청에 현재 수동 runtime 반환, 추가 인계 commit0 |
| F-LATE-AUTO | 전환 뒤 실제 수동 한 행동 후 늦은 AUTO_STEP/ACK/Claim | 수동 version 회귀0, 자동 부활·이중 진행·지급 없음 |
| F-CLAIM-REJECT | 실 terminal과 실 Claim의 owner 저장 거절 | 보상·XP·부상·이력·Outbox 등 실제 참가자 rollback, 재시도 중복 지급 없음 |
| F-CLAIM-TIMEOUT | 실 정산 저장 성공 뒤 ACK 불명 | 실제 새 로드·영수증 기준 단일 지급, 0보상 포기로 덮어쓰지 않음 |
| F-CLAIM-RPCLOSS | 실 정산 성공 응답만 유실, 동일/다른 요청ID 재요청 | 원 결과 유지, 아이템/XP/원정대 성장/이력 중복 없음 |
| F-LEAVE-DURING-COMMIT | 실 인계/정산 native yield 중 leave 시작 | 기존 Closing/drain이 순서를 보장, 확정 결과 이후 정리, 오래된 값 덮어쓰기 없음 |
| F-TERMINAL-LEAVE | 실 terminal에서 마지막 ACK 전/후를 구분해 leave | 기존 terminal/draft/ACTIVE 우선순위대로 처리, 사전 NOT_OWNER 거절로 통과하지 않음 |
| F-DRAFT-OWNER | 실 terminal draft 본문 뒤 owner 참조 거절/ACK 불명 | orphan 본문만으로 지급하지 않음, 참조 확정된 지급 의무 보존 |
| F-ARCHIVE-CLEANUP | 실 archive/retention 삭제 실패와 재시도 | 기존 필수/임의 저장 계약 보존, 지급·참조 유실과 이중 처리 없음 |

오류 번호는 실행 시 공식 계약을 대조한다. 1000005를 응답 유실의 별명으로 사용하지 않는다. partial/nil/모순 ACK는 **호스트 반환 계약 교란 시험**으로 명시하며, 플랫폼이 반쪽 Transact를 수행했다는 주장은 하지 않는다.

### 10.3 경합을 재현하는 방법

native 포트의 지정 요청에서 협력적 host coroutine을 yield한다. 별도 정상 업무로 leave를 시작해 기존 drain 대기를 관측한 뒤 저장 쪽을 성공/실패로 resume한다. 원 RunAccountOperation/RunSerializedSave/FlushOnLeave는 변경하지 않는다.

native callback 안에서 leave를 동기 호출해 자기 저장 완료를 영원히 기다리게 하지 않는다. clock 중지 또는 OperationInProgress 강제 해제로 통과시키지 않는다. 현 하네스가 순서를 표현하지 못하면 해당 셀만 `BLOCKED_HARNESS`로 남기고 제품에 새 잠금을 추가하지 않는다.

각 셀에 `ready → 실제 target 진입 → 주입/leave → 제품 반응 → 최종 store → 새 로드` 순서 로그가 있어야 한다. 기대 에러 문자열만 검사하지 않는다.

## 11. IC-LEAK / IC-LIFE — 진행 쓰기 0과 후속 수명

### 11.1 간접 저장 누출

실제 수동·자동·전환 후 수동 입력에서 정규 30초 callback, 5분 callback, 기존 설정 변경·유효 우편 수령 등 별도 업무를 실행한다. 모든 업무 종류를 새로 만들지 말고 공통 경로는 같은 증거를 재사용하며 다른 수집 경계만 추가한다.

DomainDirty를 기대값으로 직접 설정하고 그 값만 확인하지 않는다. 별도 업무가 실제 dirty를 생성해야 한다. 가방·XP는 실제 획득을 사용한다. 필요한 canary는 관측 전용 `_T`에 놓아 게임 권위 데이터와 validator를 훼손하지 않는다.

모든 native 최종 값을 **실제 layout 확장→실제 codec decode**하고 헤더 허용 필드를 검사한다. 압축 raw에서 `bagMarker`가 검색되지 않는 것만으로 성공하지 않는다. 다른 key로 우회한 진행 본문도 실패다.

합격: 일반 진행 원인의 Set/Update/Batch/Transact/Delete=0, 예약 저장0, 인계 full-session0, 별도 업무의 변경·영수증·감사 정상 저장, 미선택 domain·다른 분대 보존. Backup/inspection의 진행 재저장 방지도 기존 EP-L03 증거와 연결한다.

### 11.2 기존 계획의 남은 최소 표본

IC-AUTO 성립 후 상위 §10.2에서 미충족한 부분만 묶어 실행한다. 동일한 source/입력의 기존 결과는 재사용한다.

| 장면 | 구체 확인 |
|---|---|
| 정상 연속3회 | 각 결과 account를 다음 입장 입력으로 사용, 새 run/receipt·이력 증가, 중간 재화 주입 없음 |
| 성장 선택 뒤 다음 탐험 | 실제 레벨업/선택 입구로 대기 해소. pending flag 직접 삭제 금지 |
| 이력 교체2회 | 정상 capacity의 축적된 유효 corpus 또는 실제 반복 사용. archive·R reader·만료/삭제retry |
| 다분대·기존 수동 슬롯 | 다른 분대·시설·League·SETTLING은 보존하고 해당 판만 인계/포기 |
| 긴 진행 | 실제 유효 입력으로 RAM 상한·누출·연속성 확인. 정상 SET/min 대표 분모와 분리 |
| 정상 승리·탈출·패배 | EP-X01의 기존 유효 증거를 재사용하고 부족한 outcome만 확인 |
| reader-first·legacy | writer OFF 뒤 신형 기존 header 처리, 기존 durable·리그 계약 보존 |

서로 다른 수익률·속도의 표본을 임의의 절감률 하나로 합치지 않는다. 전환/포기 비중을 모델링할 때는 가정한 가중치를 공개한다. 게임 진행을 늦춰 예산에 맞추는 변경은 금지한다.

## 12. 비용 범위와 합격 판정

### 12.1 범위를 먼저 정의

같은 raw event에서 다음 범위를 구분하고, 겹치는 이벤트를 이중 합산하지 않는다.

```text
BOOTSTRAP: 초기 생성 / migration / login hook
CYCLE: 입장 시작 → 실제 플레이 → 정산 → 결과 확인·그 시점 필수 정리
DIAGNOSTIC: 관측·실패 주입·중복 요청 등 정상 플레이 밖
L1/L2: 중단 전 플레이 + leave 또는 RAM 소실 + 전체 cold load + 정리
RETENTION: 만료/이력 교체 시 후속 업무
PUBLISHED_BILLING: 실제 관측한 user-minute 구간
```

과거 `cycleOnlyTotals=64`는 당시 고유 scope가 있다. 신형 CYCLE과 같은 범위인지 확인하지 않고 감산하지 않는다. 공통 계측 비용을 양쪽에 한 번씩 포함하는 것과, 다른 source·시점의 숫자를 합성하는 것은 다르다.

draft·archive·감사·영수증·공유 공개·결과 ACK·필수 정리 중 stub/미계측 부분이 있으면 `HOST_PARTIAL`이다. 실제 잔여 의무를 비용0으로 지우지 않으며, 필요하지 않은 미래 정리 쓰기를 만들어 추가하지도 않는다.

### 12.2 기능과 경제성을 분리

- 기능 PASS는 실제 경로 도달과 정상 의미·안전 조건을 확인했다는 뜻이다.
- 경제성은 동일 입력·동일 범위의 전체 순증감이다. 감소하지 않으면 그대로 보고하되 기능 PASS까지 자동 취소하지 않는다.
- 특정 포기 경계의 증가는 실제 key/bytes/reason으로 설명하고 진행 중 사라진 쓰기와 구분한다.
- calls 감소를 SET 감소라고 부르지 않으며, 인위적 host clock을 실제 user/min으로 사용하지 않는다.
- 전체 완료 boolean은 사람이 손으로 true를 적는 대신 필수 case와 증거 조건을 확인하는 집계 로직으로 계산한다.

### 12.3 비교 허용 차이

진행 영속 형식·헤더·모드 전환 표식·비업무적 ID 등 허용 차이는 **정확한 JSON 경로와 제약을 가진 allowlist**로 관리한다. 가방·수량·XP·부상·게임 RNG·획득 장비 속성·정산 ID 결합·처리 횟수를 넓게 제외하지 않는다.

두 branch의 최종 물리 bytes가 다른 것은 목적상 정상일 수 있다. 사용자 결과와 경제 상태는 같아야 한다. 종료 정책 자체가 다른 L1/L2는 그 차이를 별도 명시한다.

## 13. 상태·산출물·오판 방지

### 13.1 기존 state에 별도 진행 영역 추가

`experiment-state.json`에 `integrationCompletion` 같은 이름공간을 추가하는 방식을 권장한다. 기존 consumer를 확인하지 않고 최상위 schemaVersion·필드 의미를 바꾸지 않는다. 과거 manifest는 역사적 증거로 남기고 현재 판정의 참조를 명시한다.

```json
{
  "integrationCompletion": {
    "planVersion": "1.0",
    "planPath": "Docs/plan/DungeonExplorers_DB_Set_Stage3_Integration_Completion_Plan_20260926.md",
    "executionStatus": "NOT_STARTED",
    "currentCaseId": "IC-01",
    "hostIntegratedScopes": [],
    "allRequiredHostEvidenceSatisfied": false,
    "nativeExecuted": false,
    "billingMeasured": false,
    "writerEnabledInProduction": false,
    "cases": {},
    "supersededCostEvidence": [],
    "nextActions": ["IC-01"]
  }
}
```

위는 미래 실행자용 제안이며 실제 state에 적용한 결과가 아니다. 본문의 미확정 인터페이스·placeholder도 실행 완료로 취급하지 않는다.

### 13.2 각 사례의 필수 기록

caseId/원EP-ID, scope, source/fixture/loader/flag hash, 실제 명령·selector, 시작/종료·session/PID·exitCode, 원문 stdout/stderr, 실행 assertion, core binding, targetReached/faultTriggered, 최종 정책 결과, storage events/raw blob, 의미 차이·잔여 의무·다음 조치를 남긴다.

큰 자료는 `%TEMP%/de-stage3-integration-completion-<unique-id>/`에 둔다. 프로젝트에는 기존 ReviewEvidence 폴더의 짧은 상태·README와 재사용할 최종 근거만 남긴다. 실제 회귀 fixture만 fixtures에, 재발 검사만 tests에, 재사용 도구만 probes에 둔다. 날짜별 새 폴더와 거대한 일회성 runner를 무분별하게 늘리지 않는다.

상태는 `NOT_RUN / RUNNING / PASS_REUSED_UNIT / PASS_NEW_UNIT / PASS_HOST_PARTIAL / PASS_HOST_INTEGRATED / FAIL_PRODUCT / FAIL_HARNESS / BLOCKED_HARNESS / BLOCKED_INPUT / BLOCKED_ENV / INPUT_DRIFT`를 구분한다. 부분 성공을 전체 성공 개수에 더하지 않는다. 기존 producer가 제품 오류도 `UNSUPPORTED`로 감싸면 실제 code·실패 계층을 확인해 분류한다.

### 13.3 결과 생성을 중단할 조건

```text
실제 terminal 이전인데 정상 완료 비용을 생성
실 Claim/경제 효과 경로 미실행
driver가 gold/XP/winner/finished/이력/receipt 직접 생성
진행·정산·필수Registry·archive를 성공stub으로 대체
missing/decode 실패를 무시하고 ready 강제true
주입 미발화인데 NOT_OWNER 등의 사전 거절로 목적PASS
DB 아닌 이전runtime/decoded fixture를 새 접속에 전달
인위적 baseline per-step저장을 현재30초저장이라고 비교
관측wrapper가 원 함수를 여러 번 실행
namespace 혼합·숫자key·불명API 비용0
관련 source/입력 변경을 무시하고 최신 검증으로 승격
```

대규모 새 감사를 만들 필요는 없다. 대상 runner 준비 체크와 명시적 assertion에서 실패시키고 비용표 생성을 막는다. 단순 정규식 검사만으로 실제 실행을 보장하지 않는다.

## 14. 실행 인터페이스와 증분 재개

현재 Stage3 프로브의 `--json`은 전체 비교 실행 형식이다. 먼저 **단일 case/arm 선택 진입점**을 구현한다. 아래는 제안 인터페이스로, 현재 존재하는 실행 명령이 아니다.

```text
stage3_ephemeral_lifecycle_probe.py
  --case <IC-AUTO|IC-MANUAL|IC-HANDOFF|IC-L1|IC-L2|...>
  --arm <baseline|candidate|pair>
  --manifest <고정 입력·source 조건>
  --output-dir <새 TEMP 출력>
```

없는 case, 빈 선택, 0개 검사, hash 불일치, 출력 덮어쓰기, 선행 관문 누락은 거절한다. import/setUpClass 때 전체 비교가 시작되는 부작용도 확인한다. 실제 지원을 만든 뒤 `--help`와 단일 실행 증거를 기록하고, 가상의 옵션으로 실행했다고 보고하지 않는다.

한 사례 실행→원문 저장→실패 분류→최소 수정→실패 셀과 실제 영향 사례만 재검사→다음으로 진행한다. 유효한 성공 전체를 매번 반복하지 않는다. 실패 분기용 terminal 입력이 필요하면 정규 prefix를 재현해서 분기한다. Legacy의 durable 복원 기능으로 Candidate에 없는 resume를 시험상 만들어 주지 않는다.

제품 결함을 발견하면 실패 당시 source/trace를 남기고 관련 최소 diff와 재검증을 연결한다. 안전 정책을 낮추지 않는다. 테스트 가정이 정당한 기존 계약과 다르면 변경 근거를 제시한다. 최근 source 해시만 적어 과거 검증을 최신 검증처럼 만들지 않는다.

## 15. Maker·billing·활성화의 별도 단계

IC-NATIVE는 실제 Maker 연결, 시험 계정·저장 영역, 외부 HTTP/운영 연동, 사용 권한을 확인한 뒤 실행한다. 공개된 월드를 편집한다는 이유만으로 Maker 저장소와 운영 DB가 같다고 단정하지 않는다. 반대로 격리·권한 확인 없이 기존 데이터를 변경하지 않는다.

writer 기본 false를 유지하고 허용된 시험 환경의 실제 적용값과 생성된 header를 로그로 확인한다. 정상 Navigate/버튼 경로에서 입장·전투·전환 예약·수동 행동·완료·ACTIVE 종료·재접속 정리·1회 안내를 확인한다. script 전달ok만으로 성공하지 말고 실제 build/normal 로그를 남긴다. Maker를 실행하지 않았다면 미실행으로 보고한다.

IC-BILLING은 상위 EP-N03의 **완전한 정상 사이클5회 이상과 연속10분 이상** 조건을 승계한다. 실제 SET, user-minute, 이동60초 최대, 저장 집중도, 배경 업무, writer/모드를 대응시킨다. 호스트 모델, native I/O 관측, 플랫폼 billing은 별개의 증거다. billing 접근 부재는 미완료 호스트 연결을 PASS로 만들 이유가 아니다.

reader-first→reader·기존 서버 공존 확인→승인된 신규 일반 판의 writer 활성화 순서를 유지한다. 운영 플래그·실계정·게시·배포는 별도 권한 없이 수행하지 않는다. 리그·옛 저장 판을 일괄 폐기하지 않는다.

## 16. 종료 보고와 다음 실행자용 프롬프트

### 16.1 최종 보고의 필수 구분

1. 수정 완료로 승계한 항목과 이번에 새로 보완한 항목.
2. 단위/부분 연결/완전 호스트 연결/Maker/billing/운영 writer/게시의 개별 상태.
3. 실제 출정→게임 종료→Claim→지급·기록의 증거와 남은 대체 경계.
4. 각 경로의 scope 포함 비용표. 미완료 경로는 partial, 미관측 값은 unknown.
5. 실패 셀의 targetReached/faultTriggered·최종 store·후속 복구. 사전 거절로 끝나면 미성립.
6. 실제 수정 파일·실행 원문·manifest·재개할 첫 case와 이유.

‘모든 결함100%검증’이라고 쓰지 않는다. 호스트가 끝나도 native·활성화가 없으면 전체 배포 완료라고 하지 않는다. 반대로 실제 남은 것이 환경뿐이면 무엇이 완료됐는지 고정하고 무의미한 전체 재감사로 돌아가지 않는다.

### 16.2 다음 실행자에게 그대로 전달할 지시

```text
C:\DungeonExplorers에서 다음 보완 계획서 v1.0을 실행해라.
Docs/plan/DungeonExplorers_DB_Set_Stage3_Integration_Completion_Plan_20260926.md

상위 Stage3 v4.1 정책은 유지하고 미완료 검증만 보완한다.
수동·자동 접속 종료는 0보상·입장비 미환불이며,
같은 접속에서만 자동→수동 전환이 가능하고 재접속 이어하기는 없다.
Frozen Recipe, salvage, RH/BL, 전체 저장 재설계는 시작하지 마라.

IC-01에서 원본을 TEMP에 보존하고 19→16 등 최근 표도 부분 합성으로 분리해라.
이중 저장 wrapper와 _T 공유는 해결된 것으로 승계하고 무관한 성공 검사를 반복하지 마라.
IC-02/03에서 기존 실제 account/bootstrap/scheduler/settlement/scoped 포트를 재사용해라.
실제 Registry/validator/전체 domain, 게임 계산, Claim, archive, audit를 stub으로 바꾸지 마라.
legacy liveCheckpoint 필수·단계별 새 VM 가정만 동일 runtime의 Stage3 연결에 맞춰라.
실제 정산 의존성을 첫 AUTO_STEP 이전에 모두 설치해라.

먼저 IC-AUTO 한 건만 실제 출정→전투·획득→terminal→ClaimAuto→지급·기록→ACK까지 통과시켜라.
finished=false, Claim 호출 0, 보상 직접 대입, 실제 전투 없음이면 관문을 실패시켜라.
CreateWorkingCopy/ReplaceData/Commit로 표현만 바꾼 고정 보상은 실제 정산이 아니다.
이 관문의 원문 증거가 나오기 전에 다섯 경로의 실측 완료표를 다시 작성하지 마라.

통과 후 같은 기반으로 수동·전환·L1/L2·실패 주입·누출·연속·성장·기록을 확장해라.
수동은 실제 행동·전투를 수행한 뒤 유효한 배틀만 ACK해라.
처음부터 NONE인 판에 NOT_OWNER가 나오는 시험은 정산·퇴장 경합 PASS가 아니다.
cold는 새 VM에 store raw/metadata만 넘기고 실제 Load/hook/ready를 통과시켜라.
입장비·대원 제한도 실제 복원하고 누락·decode 실패를 무시하지 마라.
응답 유실은 backend 적용과 제품 ACK 부재를 분리하고 실제 재요청·새 접속까지 확인해라.
반환 코드뿐 아니라 payload/HP/bag/XP/RNG/제한/세대/영수증을 비교해라.

현재 J2·30초·codec 설정을 Baseline으로 유지하고 인위적인 매 행동 저장을 추가하지 마라.
최종 native 요청을 한 번씩 계측하고 scope/후속 의무/미확인 비용을 구분해라.
41이나 과거 절감률·+5/+6에 결과를 맞추지 마라.
하나 실행→실패 분류→최소 수정→동일 사례 확인→다음 순서로 진행해라.
전체/core/group/release 감사는 하지 마라.
제품은 재현된 관련 결함만 최소 수정하고 unrelated dirty·공용 원 probe·이전 증거를 보존해라.

Maker/billing은 실제 권한·격리를 확인하고 불가능한 단계만 BLOCKED_ENV로 남겨라.
운영 writer·실계정·게시를 임의 변경하지 말고 Git commit/push/stash/reset/clean도 하지 마라.
최종 보고는 원문·source/fixture hash와 연결해 완료/부분/재사용/미실행/환경 차단을 구분해라.
```

## 17. 근거와 작성 시점의 한계

- [Stage3 v4.1](DungeonExplorers_DB_Set_Optimization_Stage3_Plan_20260925.md): §6–10의 정산·포기·인계, §12의 EP-ID, §14–15의 실행·증거 규칙.
- [현재 Stage3 프로브](../../tools/msw/probes/stage3_ephemeral_lifecycle_probe.py): §2에 특정한 source hash와 남은 대체 동작. 줄 번호는 변경 시 이동한다.
- [현재 Stage3 회귀](../../tools/msw/tests/storage/ephemeral_exploration_stage3_regression.py): 원19개의 부분 증거. 개수 대신 전제·실행·assertion으로 대응한다.
- [실제 진행 기반](../../tools/msw/probes/credit_authored_exploration_flow_probe.py): 계정·scheduler·정규 명령 연결과 durable 가정의 적응 지점.
- [실제 connected settlement 기반](../../tools/msw/probes/credit_connected_settlement_probe.py): 실제 Claim/Archive/ACK. 과거 cold-retry 보조 함수의 직접decode는 native 재로드 비용 증거가 아님.
- [실제 bootstrap 기반](../../tools/msw/probes/credit_connected_bootstrap_probe.py): 실제 loader·validator·namespace·afterCommit failure. 현재 hook 연결은 확인이 필요하다.
- [전체flow의 실제 분기와 과거 부분시험](../../tools/msw/probes/credit_full_flow_probe.py): 같은 이름·다른 범위를 혼동하지 않는다.
- [scoped tag 포트](../../tools/msw/probes/credit_tagged_storage_ports.py), [기존 capture](../../tools/msw/probes/credit_storage_prototype_capture.py), [checkpoint cadence](../../tools/msw/probes/credit_buffered_exploration_probe.py): native 대체·관측·시간 재사용 지점.
- [MSW 책임 경계](../Operations/MSW_Responsibility_Boundary.md): 플랫폼 접속 소유권·내부 장애를 재구현하지 않고, 업무 원자성·중복 방지·실패 차단은 유지한다.
- 사용자 제공 「붙여넣은 텍스트(1).txt」: 13–20행의 완료 주장, 29–45행의 비용표, 78–105행의 시험 보고, 150–164행의 환경·활성화 상태. 보고된 주장과 독립 관측은 별개다.

이 문서는 위 소스와 직전 리뷰를 근거로 한 **미완료 작업의 실행 명세**다. 제안한 인터페이스·출력 schema·보완 사례는 아직 실행되지 않았으며 Maker/native/billing 성공을 새로 주장하지 않는다.

## 18. 실행 분리 — 게임 플레이 MCP(Maker) 세션이 필요한 유닛 [v1.1 추가]

> 2026-09-27 추가. **게임을 실제로 플레이하는 MCP(Maker Play Test 실행·조작·로그)가 있어야만 성립하는 유닛**은 이 계획의 호스트 실측과 분리한다. 호스트 포트만으로 진행 가능한 유닛은 여기서 계속 실행한다.

### 18.1 다른 세션으로 넘기는 유닛 (BLOCKED_ENV — 게임 플레이 MCP 필요)

| 유닛 | 원 EP | 왜 게임 플레이 MCP가 필요한가 | 필요한 증거 |
|---|---|---|---|
| **IC-NATIVE** | EP-N01, EP-N02 | 격리된 Maker Play Test에서 정상 입장·진행·전투 ACK·전환 예약·수동 행동·완료·ACTIVE 종료·재접속 정리를 **사람이 버튼/Navigate 경로로** 수행해야 한다. script 전달 ok는 증거가 아니다. | 실제 `maker_play` → 조작 → `maker_logs(kind=build/normal)` 원문. 정상 UI Navigate 경로 사용. 불가하면 `BLOCKED_ENV` |
| **IC-BILLING** | EP-N03 | 게시 격리 계정에서 **완전 사이클 ≥5회·연속 ≥10분**의 실제 billing/user-minute 관측이 필요하다. 호스트 모델·native I/O 관측·플랫폼 billing은 서로 다른 증거다. | 실제 SET·user-minute·이동60초 최대·저장 집중도. billing 접근 불가면 `BLOCKED_ENV` |
| 부분 | EP-N02 응답성 | 실제 조작 p95·메모리 peak 비교는 실플레이가 있어야 한다. | 인위 지연 없음. 30개 미만 표본은 LOW_SAMPLE |

**이 유닛들은 호스트 실측 성공으로 대체되지 않는다.** 반대로 호스트 연결이 남아 있는데 billing 접근 부재만으로 전체를 미완료로 되돌리지도 않는다 — §16.1의 상태 구분을 따른다.

### 18.2 이 세션에서 계속 진행하는 유닛 (게임 플레이 MCP 불필요)

호스트 포트·실제 제품 메서드만으로 성립하는 유닛이다. IC-AUTO에서 세운 패턴(단일 VM, 실제 계정 corpus, 실제 제품 입구, 실제 정산/archive 의존 사전 설치)을 재사용한다.

| 유닛 | 재사용할 진입점 | 추가로 만들 것 |
|---|---|---|
| IC-MANUAL | `ManualExplorationApplicationLogic:StartRun` → `ChooseNode` / `ManualCommand` | 수동 런 드라이버. `FINISHED_UNCLAIMED`에서 인라인 `ClaimManual`을 관측(중복 Claim 금지) — **완료, `PASS_HOST_INTEGRATED` (§18.5)** |
| IC-HANDOFF | `LiveAutoExplorationApplicationLogic:Execute(AUTO_TAKEOVER)` → 수동 1행동 | 같은 VM에서 자동→수동 전환. `TakeOverEphemeral`의 작은 헤더 1커밋·RAM 소유권 전환 |
| IC-L1 | `UserLeaveEvent` / `FlushOnLeave` → 새 VM | 실제 leave 저장 계측 후 cold load |
| IC-L2 | leave 없이 store만 export → 새 VM | DB-only 로드에서 ACTIVE 포기 1회, 반복 정리 없음 |
| IC-LOAD | `DbManager` 로드 입구 + `AccountLoginHookRegistry` | 읽기 누락·손상 raw 주입 (LOAD-MISSING/CORRUPT/CLEANUP-REJECT/CLEANUP-LOST-ACK/OTHER-RUN) |
| IC-FAULT | §10의 대응 성공 경로 | native 포트에서 주입, `targetReached>0`/`faultTriggered=1` 요구 |
| IC-LEAK | 진행 중 30초/5분 callback + 다른 업무 저장 | 최종 물리값 decode, 진행 쓰기 0 |
| IC-LIFE | 연속3회·성장 선택·이력 교체2회·다분대·긴 진행 | 정상 승리/탈출/패배 outcome |
| IC-CLOSE | — | 증거·상태·재개 위치 정리 |

### 18.3 재개 규칙

- 게임 플레이 MCP가 있는 세션: §18.1부터. 이 계획의 §15(IC-NATIVE·IC-BILLING)를 그대로 따른다.
- 게임 플레이 MCP가 없는 세션: §18.2만 진행하고, §18.1은 `BLOCKED_ENV`로 남긴다. **호스트 실측을 native 성공으로 승격하지 않는다.**
- 두 세션 모두 제품 수정은 재현된 관련 결함에 한해 최소 변경하고, Git commit/push/stash/reset/clean은 하지 않는다.

### 18.4 이 계획의 실행 기록 (갱신)

| 유닛 | 상태 | 증거 |
|---|---|---|
| IC-01 | `PASS_NEW_UNIT` | 원본 TEMP 보존, 상태 재분류, `coverage-map.json`, 상위 계획 ≤41 정정 |
| IC-02 | `PARTIAL_INPUT_DRIFT` | `tools/msw/probes/stage3_integration_completion_probe.py`, 드리프트 11건 |
| IC-AUTO | **`PASS_HOST_INTEGRATED`** | pair 성립 — baseline `Set 4835`/101명령, candidate 플레이 중 저장 0·인라인 auto-settle |
| IC-03 | **`PASS_HOST_INTEGRATED`** | 경계값 3999/4000/4001·7999/8000/8001, 시계 결합 202000ms/202.0s |
| IC-MANUAL | **`PASS_HOST_INTEGRATED`** | 실제 `ManualExplorationApplicationLogic:StartRun` → 동일 명령 트레이스 → `START_COMBAT`/`ACK_BATTLE_REPLAY` 실전투 → 인라인 `ClaimManual`(gold 271). candidate 플레이 중 저장 0건, 정산 2건/34크레딧. baseline은 30초 버퍼 flush 1건/49크레딧 + 명시적 `ClaimManual` 2건/130크레딧 (§18.5) |
| IC-HANDOFF ~ IC-CLOSE | 미착수 (§18.2) | 다음 재개 지점: IC-HANDOFF |
| IC-NATIVE, IC-BILLING | `BLOCKED_ENV` (§18.1) | 게임 플레이 MCP 세션 필요 |

상세 상태·수치는 `Docs/Operations/ReviewEvidence/2026-09-25/db-set-stage3/experiment-state.json`의 `integrationCompletion`이 권위다.

### 18.5 IC-MANUAL 실행 기록 [v1.2 추가]

> 2026-09-27 실행. 상세 원문: `%TEMP%/de-stage3-integration-completion-icmanual-9f3c1a/ic_manual_pair_181.json` (재확인 `ic_manual_pair_170.json`).

**실행 방법.** 기존 결선 계정 producer를 그대로 쓰되, dispatch fixture의 시작 입구만 `_FacilityJobApplicationLogic:StartAutoExploration` → `_ManualExplorationApplicationLogic:StartRun`으로 바꾼다(§5.3 허용 범위: 진입점 결선 차이만 적응). 공유 scheduler가 로드하지 않는 수동 클래스(`PlayerRunStateSupportLogic`, `ExplorationBattleReplayPersistenceLogic`, `ExplorationSettlementApplicationLogic`, `ExplorationResultCodecLogic`, `RequestPayloadCodecLogic`, `PersistenceUnitOfWorkLogic`, `ManualExplorationRivalPlunderPolicyLogic` 등)를 추가 로드한다. `StartRun`은 `_HeadlessCombatLogic.IsReady`를 요구하므로 시작 전에 실제 `OnBeginPlay`를 1회 실행한다(플래그 강제 아님).

**드라이버 — 공개 질의만 쓰는 고정 규칙(§8.1의 "사전 고정 규칙" 허용).** 우선순위: `run.manual.preparedCombat` 존재 시 `START_COMBAT`(합법 3-cell 배치) → `run.pendingBattle.battleId`로 `ACK_BATTLE_REPLAY` → `NODE_FUNCTION_CHOICE` `USE` → `ENCOUNTER_CHOICE` `ATTACK` → `MINIGAME_COMPLETE`(`activityToken:miniGameKind:scoreMax`) → `EVENT_CHOICE`(`CHOICE_1`, 제단이면 `PASS`) → 아니면 `GetBossNodeId`로 향하는 BFS 첫 홉(`GetRunNeighbors`+`IsAvailableMove`), 그 이동이 막히면 `WAIT`. 드라이버는 게임 상태를 직접 쓰지 않는다.

**실행으로 확정한 사실.**
- 수동 run의 파티는 `run.manual.parties`에 있고 `run.parties`는 없다.
- `ManualCommand`는 모든 ephemeral 명령에 `result.ephemeral=true`를 붙이므로 정산 표식이 아니다. 인라인 정산은 영속 헤더가 `CLAIMED`로 바뀌는 것으로 관측한다.
- 수동 노드 전투는 2단계 클라이언트 흐름이다: `REPLAY` 정지가 `preparedCombat`(preparation=true) 미리보기를 돌려주고, 클라이언트가 조밀 3-cell 배치와 함께 `START_COMBAT`을 보내야 실제 `RunBattle`이 돌고 `pendingBattle`이 스테이징된다.
- 공유 `AutoExplorationDecisionLogic:ChooseNextNode`는 안개 상태에서 N23↔N24를 왕복했다. 그래서 드라이버는 위 고정 규칙을 쓴다(제품 수정 아님).

**결과.** 두 arm이 동일 계정·동일 명령 트레이스(MOVE_PARTY 10, NODE_FUNCTION_CHOICE USE 4, WAIT 4, START_COMBAT 1, ACK_BATTLE_REPLAY 1, EVENT_CHOICE 1, MINIGAME_COMPLETE 1)로 `CLAIMED`, gold 271. candidate 플레이 중 저장 **0건**, 정산 2건/34크레딧(얇은 헤더). baseline은 실제 30초 버퍼 flush 1건(전체 ActiveRun 192,862바이트, 49크레딧) 후 별도 `ClaimManual` 2건/130크레딧. **네이티브 billing이 아닌 호스트 포트 크레딧**이다.

**남은 의무.** 결과는 승리·탈출이 아니라 공급 소진 패배다. 승리/탈출 수동 판은 IC-LIFE(EP-X01)로 넘긴다. GLOBAL 공유 저장소 트래픽은 별도 비계측 호스트 포트다.
