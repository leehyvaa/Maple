# DungeonExplorers DB SET 후속 연구 계획 — 측정 차단 해소와 독립 후보 검증

- 작성일: 2026-09-25 (KST)
- 문서 버전: 2.0 / 후속 연구용 별도 문서
- 대상: `C:\DungeonExplorers`
- 상태: **후속 연구 실행 완료 / J2·M·R 로컬 적용 유지 / A2·C2·D2 미채택 / native 분당 과금 미측정**
- 선행 문서: [1차 실험 계획](DungeonExplorers_DB_Set_Optimization_Experiment_Plan_20260925.md), [연구 총정리](../Operations/DB_Optimization_Summary.md)
- 인수 근거: [1차 실행 상태](../Operations/ReviewEvidence/2026-09-25/db-set-optimization-experiment/experiment-state.json), [실행 결과](../Operations/ReviewEvidence/2026-09-25/db-set-optimization-experiment/README.md)
- 작성 시 현재 HEAD 재조회 명령은 도구 보안 판정에서 실행 전 차단됐다. HEAD를 추정하지 않는다. 아래 소스 사실은 이번 직접 파일 읽기 기준이며 실행자는 고정 사본의 실제 해시를 새로 기록한다.

## 0. 결론과 이번 연구의 변경점

다음 1순위는 계정 저장 전체 교체가 아니라 **측정 경로를 복구하고, 자동 탐험의 작은 저널 변경분을 기존 PendingJobs 저장 값에 합칠 수 있는지** 확인하는 것이다. 수동 탐험에는 별도 정산 저장 통합과 기존 압축 재사용을 독립적으로 검토한다.

| 트랙 | 후보 | 이번에 달라지는 점 | 기대 효과의 범위 |
|---|---|---|---|
| H | 태그 저장 호스트 포트 연결 | 공용 원본 대신 격리 사본의 누락된 I/O 계약을 보정한다. 기존 helper 연결부터 확인한다. | 측정 정상화. 제품 SET 절감으로 집계하지 않음 |
| J | 외부 저널 기준 구간 + 한 개의 누적 inline 꼬리 | 이미 켜진 일반 inline 기능과 다르다. 저널 분기가 이를 우회하는 경로를 대상으로 한다. | 자동 탐험 체크포인트·마지막 전투 확인의 작은 외부 쓰기 |
| M | 수동 정산의 FactOutbox 같은 UoW 통합 | 채택된 B의 lifecycle 코드를 다시 고치지 않고, 별도 Drain이 남은 ClaimManual에 패턴을 적용한다. | 수동 탐험 정산. 자동 전용 표본의 절감과 분리 |
| R | 수동 리플레이에 기존 bounded Packed8191 재사용 | 새 압축 엔진이 아니라 아직 일반 JSON을 쓰는 manual-replay 전용 저장 경계를 대상으로 한다. | 수동 완료 기록의 SET·저장 바이트 |
| A2 | 기존 감사 캡슐 가설의 수명 비용 증명 | 새 아이디어인 것처럼 반복하지 않는다. 작은 확정 입력으로 미완료 경제성을 먼저 닫는다. | 결과 확인 및 이후 저장의 순비용 |
| C2 / D2 | 기존 계정 참조 / 독립 공통 기록의 소규모 경제성 | 실제 분당 간격을 알아야 계산을 시작할 수 있었던 선행 조건을 제거한다. 제품 채택 조건은 유지한다. | 큰 구조 변경의 후보 선별 |

**핵심 운영 변경:** 현재 전체 캡처 또는 native 환경이 막혀 있어도, 필요한 원문이 있는 후보의 제한된 비용 비교는 진행한다. 다만 그 결과를 현재 전체 사이클·실과금·제품 적용 완료로 승격하지 않는다. B가 이미 구현돼 있다는 확인만으로 나머지 연구 전체를 완료 처리하지 않는다.

## 1. 인수한 사실과 재사용 범위

1차 계획의 작성 당시 머리말·§18.1보다 **최신 실행 기록 §18.0 및 experiment-state.json**을 우선한다. 이전 문서와 증거는 소급 덮어쓰지 않는다.

| 항목 | 인수 상태 | 후속 처리 |
|---|---|---|
| B 구현 | `c1e8dbcff519da63b63285374414fc77b2218497`에서 lifecycle FactOutbox 통합. 현재 FacilityJobApplicationLogic에도 해당 분기가 존재 | 기준 구현으로 유지. 재구현 금지 |
| B 선택 회귀 | PROMOTE/RETIRE 각각 중복·fact-stage 실패·save 실패, 총 6개 PASS 기록 | 영향이 없으면 재사용. 이번 재실행으로 보고하지 않음 |
| SCOUT | B 구현에는 포함되지만 위 6개 사례의 실행 대상은 아님 | 6/6을 SCOUT·모든 B 경계의 완전 검증으로 확대하지 않음 |
| A | 수명 비용 미입증 | 경제성 탈락과 구분. A2에서 필요한 원문만으로 재개 |
| C/D | 진입 조건 미충족으로 미실행 | C2/D2의 표현 비용 비교는 독립 진입 가능 |
| 현재 full-flow | settlement에서 `BatchSetByInfoAndWait` 호스트 포트 누락 | H에서 정확한 포트 계약과 설치 순서만 보정 |
| E | runtime-private transport 활성 여부 미확인 | off/on/failure 조건 모델은 가능. 실제 기여도·제품 채택은 별도 |
| `<10 SET/user/min` | 미검증 | 그대로 유지. 이번 계획에 새 달성 수치를 넣지 않음 |

역사적 BOSS의 65 SET와 account 26 SET, 다른 캡처의 `actualClaimAndFactDrain=28 SET`는 **동일 분모가 아니다**. 출처·producer·플래그·포함 구간이 맞지 않는 숫자를 빼거나 이어 붙이지 않는다. 과거 78초/114.062초 모델을 실제 출정 간격으로 사용하지 않는다.

## 2. 승인 범위와 동결 조건

이 문서를 처음 작성할 당시 요청은 **방안 제시와 계획서 작성**이었다. 이후 사용자가 이 계획의 실행과 유의미한 로컬 최적화 반영을 명시적으로 지시했고, 그 실행 결과는 §16.0과 연구 state에 기록했다. 게시·배포·실계정 쓰기는 여전히 승인 범위가 아니다.

후속으로 이 계획의 연구 실행을 지시받으면 다음 범위를 사용한다.

- 읽기 전용 조사, 시스템 임시 폴더의 고정 소스 복사본, 후보 시제품, 호스트 I/O 포트·fixture의 필요한 격리 보정, 단일 사례 검증을 허용한다. 이 범위의 확인된 문제는 매번 승인 질문으로 멈추지 말고 수정→같은 사례 재검증한다.
- **공용 프로브·공용 하네스 원본은 동결하되, 그 격리 사본의 포트 누락 보정은 명시적으로 허용한다.** assertion 완화·성공 stub·제품 로직 제거와는 다르다. baseline과 후보에 같은 포트 패치를 적용하고 patch hash를 기록한다.
- 제품 작업 트리 반영은 별도 구현 지시가 있을 때만 한다. 격리 Maker/native 시험도 독립 계정·키·환경이 확인되어야 한다. 실계정 오류 주입·원격 게시·운영 데이터 변경은 금지한다.
- 30초 체크포인트, 서버 메모리 일반 진행, UserLeaveEvent 동기 저장, 서버 검증·업무 직렬화·필수 영수증·감사·불확실 저장 차단을 유지한다. 30초는 저장 시도 주기이며 모든 장애에서 최대 되돌림 보장은 아니다.
- 정상 UI 속도·전투 재생·사용 가능한 배속·보상·기록·보관 정책을 줄이지 않는다. 임의 대기, 입장 제한, 클라이언트 보상 권위, 전투 재계산 복구, 계정 lease/TTL·접속 잠금을 추가하지 않는다.
- CSV/UI/시뮬레이터 core·test·scenario, 다른 작업자의 변경, 기존 원본 증거는 수정하지 않는다. Git commit/push/stash/reset/clean, 저장 한도 상향, 테스트 삭제에 의한 통과를 금지한다.

참조: [MSW 책임 경계](../Operations/MSW_Responsibility_Boundary.md), [증분 검사 운영](DungeonExplorers_Incremental_Audit_Repair_Plan_20260925.md). `METHOD_LINE_BUDGET`, `CLASS_LINE_BUDGET` 때문에 연구 범위를 넓히지 않는다. 다른 용량·권한 규칙은 유지한다.

## 3. 실제 소스 근거와 최초 조사 지점

아래 경로는 `RootDesk/MyDesk/` 기준이다. 줄 번호는 작성 시점 위치이며 실행 시 메서드 이름과 실제 내용을 대조한다.

| 후보 | 파일·위치 | 이번 직접 읽기로 확인한 사실 |
|---|---|---|
| J | `Shared/Storage/LiveExplorationCheckpointStorageLogic.mlua:242–253` | `SaveSessionForJob`은 journal reference이면 일반 inline 비용 비교 전에 `SaveJournalSession`으로 반환 |
| J | `Shared/Storage/ExplorationJournalStorageLogic.mlua:168–237` | `Save`는 Diff/Pack 이후 216행에서 외부 `SaveEncoded`를 호출하고 새 part를 추가 |
| J | 같은 파일 `ReadContext`, `DecodeChain`, `ReleaseSuperseded` | 전체 참조·사전·sequence·현재 owner와 기존 body 수명 연동 |
| M | `Exploration/Application/ExplorationSettlementApplicationLogic.mlua:178–313` | ClaimManual의 source UoW에 Quest/Achievement가 없고, source Commit 성공 뒤 310행에서 별도 Drain |
| M | 같은 파일 `ClaimAutoFinalizeResponse:524–547`; `Objectives/Application/GameplayFactOutboxLogic.mlua:66–111` | 자동 정산은 PrepareDrain 재사용 가능. 필수 participants 검증·정렬·중복 처리 보유 |
| R | `Exploration/Application/ExplorationSettlementApplicationLogic.mlua:108–174` | manual archive는 일반 테이블을 SaveUserJson에 전달. 로드는 동일 key와 runId 검증 |
| R | `Shared/Storage/SharedEndgameStorageLogic.mlua:69–109` | SaveUserJson은 JSONEncode 후 SetAndWait, LoadUserJson은 JSONDecode. 이 함수 자체에 압축 선택 없음 |
| R | `Settlement/SettlementRewardSupportLogic.mlua:407–437` | manual-replay의 기존 만료/이력 교체 정리는 한 key 삭제이며 실패한 예약 유지 |
| A2 | `Shared/Persistence/PlayerSaveCoordinatorComponent.mlua:308–327,423–506` | AUTO_SETTLEMENT_ACK는 단일 키 허용 목록 밖이며, 비허용 경로는 감사 포함 Transact |

호스트 근거: `tools/msw/probes/credit_tagged_storage_ports.py:56–110`에 helper가 있고, `credit_storage_prototype_capture.py:86–96`은 `SaveTaggedEncoded/LoadTagged` 직전에 helper를 설치한다. 따라서 helper를 새로 복제하기 전에 **실패한 direct full-flow와 이미 연결된 capture 경로의 차이**부터 확인한다.

## 4. 공통 비용·성능 판정

### 4.1 계산 규격

선행 연구 모델 `c(v)=max(1,ceil(최종 UTF-8 값 바이트/4000))`를 사용한다. Batch는 값별 합계, Transact는 그 합계의 2배다. SET/GET/Delete/List/ListSorted는 독립 집계한다. 호출 수 감소를 크레딧 감소로 바꾸지 않는다.

H에서 실행 환경의 공식 규칙과 반환 계약을 재대조한다. 이번 웹 조회는 공식 제한 안내에서 ByInfo 쓰기가 SET 그룹, 비정렬 GetPages가 List 그룹임을 확인했으나, 비용 안내 1045의 전체 본문은 추출되지 않았다. 4KB·2배·공급량은 선행 검증 모델로 표시하며 이번 계획 작성의 새 native 증명이라고 하지 않는다. 공식 확인 위치는 §17에 있다.

비교 비용은 `실제 관측 비용 + 같은 종료 계약을 맞추는 필수 미완료 작업 비용`이다. 다음을 별도 열로 남긴다: 최초 이관, 반복 저장, 감사 이전, 꼬리 외부화, 기준본 재정리, cold 읽기, 만료 삭제, 실패·재시도, 저장량과 메모리 상한.

**종료 의무를 과소·과대 계산하지 않는다.** 유일한 감사가 RAM에만 있으면 미확정이며 허용하지 않는다. 반면 owner 안의 캡슐이 이미 영속적이고 동일 보관·조회 계약을 충족한다면, 다음 업무가 없는 종료 상태에서 무조건 즉시 외부화하는 가상의 쓰기를 부과하지 않는다. `영속 보관 상태`와 `외부 아카이빙까지 완료한 상태` 두 비교를 각각 제시하고, 실제 정책상 반드시 나중에 수행할 작업만 잔여 의무로 계산한다. J의 inline 꼬리도 owner에 확정돼 있으면 RAM-only가 아니다.

### 4.2 세 단계 증거 수준

| 수준 | 필요한 입력 | 주장할 수 있는 범위 |
|---|---|---|
| SAMPLE_ECONOMICS | 원문·출처·해시가 있는 저장 패킷/연속 after-image | 해당 표본의 표현·크레딧 비용. 전체 현재 플레이/분당 수치 아님 |
| HOST_INTEGRATED | 동일 고정 현재 코드·같은 I/O 포트·실제 업무 경로 | 해당 호스트 workload의 전체 비교 및 실패 처리 |
| NATIVE_MEASURED | 격리 환경의 정상 API/UI 및 실제 카운터 | 측정한 범위의 지연·분당 과금. 대규모 일반화 아님 |

native가 없어도 첫 두 수준의 연구를 종료할 수 있다. 단 제품 적용·분당 달성은 별도 판정이다. 가설의 비용 비교를 시작하는 데 native 분당 값은 필요하지 않다.

### 4.3 채택 게이트 — 제안 기준, 실험 결과가 아님

| 대상 | 경제성 게이트 | 공통 추가 조건 |
|---|---|---|
| J | 대표 자동 연결 표본에서 수명 정산 후 1 SET 이상 순절감. 성장·긴 진행·다분대 셀의 비용 역전 없음 | 단일 작은 꼬리 이득만으로 채택하지 않음 |
| M | fact가 생기는 수동 완료 경로 1 SET 이상 순절감. 중복/비대상 추가 쓰기 없음 | 전체 UoW·사실·감사 의미 보존 |
| R | 비소형 대표 리플레이 1 SET 이상 절감, 작은 값은 기존 저장, 키/조회/삭제 수 증가 없음 | 기존 압축 엔진만 우선 재사용 |
| A2 | ACK와 후속 저장·보관 포함 대상 경로 25% 이상 절감, 정상 반복 순절감 | J와 같은 4KB 여유를 중복 계산하지 않음 |
| C2 | 전체 반복 모델 15% 이상 절감, 성장·다분대 역전 없음 | 작은 표현 비교 후에만 공통 저장 시제품 확대 |
| D2 | 출발+진행+완료 15% 이상 및 전체 사이클 5% 이상 절감 | 독립 상세 수준의 cold 성능·보관량 유지 |

모든 후보는 손실·이중 지급·감사 누락·권한 우회 0, 기존 실패 차단 유지가 필수다. 낮은 효과에 비해 새 저장 체계가 지나치게 커지면 `REJECTED_COMPLEXITY`로 닫는다. 위 J의 1 SET은 추가 안전·성능 게이트를 면제하는 기준이 아니다.

지연은 일반 명령/확정 저장/cold 로그인/cold 상세를 분리한다. 선행 제안 기준(p95 증가 ≤ 기준의 5% 또는 20ms 중 큰 값, 재현되는 100ms 이상 추가 정지 없음)을 유지한다. 각 종류 30표본 미만은 `LOW_SAMPLE`; 30개 확보만으로 통계적으로 확실하다고 단정하지 않는다. 압축·Diff의 CPU뿐 아니라 다음 checkpoint의 실제 성공 시각·최대 미확정 진행 나이도 확인한다. 대기로 SET/분을 낮춘 결과는 무효다.

## 5. H — full-flow 차단을 먼저 좁게 해결

### H의 절차

고정 사본의 source/fixture/CSV/플래그와 기존 evidence 해시를 먼저 기록한다. 현재 제품과 같은 API 계약을 구현하는 I/O 포트 보정은 **측정 보정**이며 제품 최적화가 아니다. 외부화가 켜진 기준과 후보를 동일한 포트로 비교한다.

| ID | 한 번에 할 일 | 통과 조건 |
|---|---|---|
| H-01 | 기존 state·6개 PASS·실패 로그·관련 파일 고정, 실패 storage 객체와 설치 지점 식별 | 제품 오류/포트 미설치 구분. 대규모 캡처 없이 누락 API를 최소 입력으로 설명 |
| H-02 | 격리 사본에서 기존 TaggedUserStoragePort를 정확한 handle 생성 경계에 연결 | 실제 값·Key/Version/Tag·성공 키를 보존. ByInfo를 태그 없는 Set으로 대체하지 않음 |
| H-03 | 포트의 정상·partial·ACK 유실·nil ACK·예외·1000005·다른 계정·cold 재생 입력 검사 | 실패를 성공으로 바꾸지 않음. 실제 내구 records 기준, trace 중복 합산 없음 |
| H-04 | 해당 포트로 같은 실패 지점부터 작은 archive 왕복 및 필요한 현재 BOSS 기준 캡처 | 최소 재현 해소 후에만 연결 실행. 모든 writer 설정·최종 상태·I/O 포함 범위 명시 |

기존 helper는 **빈 Version·비어 있지 않은 Tag·25행 이하 한 페이지**에 제한된 시험 포트다. 이 범위를 벗어난 API를 지원한다고 가정하지 않는다. `written.items()`를 무조건 호출하는 경로는 nil/부분 ACK를 어떻게 모델링할지 검토한다. 26행 이상은 정확한 페이지 포트를 구현하거나 그 셀을 명시 차단한다. 성공 키의 정보만 기록하고, 재생성된 handle과 cold harness에서도 값과 태그의 소유가 유지돼야 한다.

H-03의 목록은 새 게임 테스트 묶음이 아니라 작은 I/O 계약의 매개변수 사례다. 기존 성공과 같은 경우에는 재사용한다. assertion은 실제 반환·내구 내용·그룹별 비용을 모두 검사한다. GetPages를 구현하면서 내부 host 자료 접근을 GET와 List로 이중 과금하지 않는다. 실제 native가 하지 않는 read-back을 넣으면 계측에도 명시한다.

`credit_storage_prototype_capture.py`에는 이미 helper 설치가 있으므로 direct full-flow를 무조건 수정하기보다 그 경로를 재사용할 수 있는지 먼저 확인한다. 다만 그 main은 journal probe와 반복 비교 분기를 호출할 수 있다. **선택 실행 전 하위 호출·자동 반복을 확인**하고, 필요한 current baseline 하나만 얻는 격리 진입점을 사용한다. 이미 탈락한 모든 과거 후보를 실행하는 main은 호출하지 않는다.

H가 차단돼도 원문이 있는 J-E01/R-E01/A2-E01/C2-E01/D2-E01은 SAMPLE_ECONOMICS로 진행한다. 원문 자체가 없으면 해당 후보만 `BLOCKED_INPUT`이다. 도구 보안 차단을 다른 셸·wrapper·인코딩으로 우회하지 않는다.

## 6. J — 자동 탐험 저널의 제한된 누적 inline 꼬리

### 6.1 가설과 이전 방식의 차이

현재 journal Save는 작은 변경도 외부 body를 새로 쓰고, PendingJobs에서 그 body 참조를 확정한다. 기존 일반 inline writer는 이미 켜져 있지만 journal 분기에는 적용되지 않는다. 선행 연구의 438B 꼬리는 분석 사례일 뿐 현재 이득이 입증된 값이 아니다.

새 가설은 **외부에 확정된 기준 구간은 유지하고, 아직 작은 최신 변경분 하나를 PendingJobs에 포함**하는 것이다. 새 저장 형식은 시제품 이름 `LIVE_JOURNAL_TAIL_V2`로 구분하며 현재 존재하는 형식이라고 주장하지 않는다.

### 6.2 시제품의 엄격한 범위

1. immutable prefix의 전체 참조와 확정 상태·사전을 anchor로 고정한다. 첫 기준본은 기존 외부 저장을 유지한다.
2. inline 꼬리는 **anchor → 현재 상태의 누적 변경분 한 개**다. 다음 저장 때 이전 inline 꼬리를 그대로 이어 붙이거나 그 꼬리의 미봉인 사전에 의존하지 않는다. 새 꼬리는 같은 anchor 사전에서 다시 작성한다.
3. inline 교체 횟수와 외부 part sequence를 분리한다. owner/job version 및 명시된 꼬리 revision으로 최신 상태를 구분한다. 단조 진행과 참조 신원을 검증하며 구 reader의 sequence 규칙을 조용히 변경하지 않는다.
4. 첫 시제품의 inline wire 상한은 4,000B로 제안한다. wrapper 포함 최종 PendingJobs 바이트와 기존 논리/확장/참조 한도도 동시에 지켜야 한다. 외부 parts + inline part의 논리 수는 기존 8개 예산 안에서 관리한다.
5. 꼬리가 커지거나 현재 owner가 불리해지면 누적 꼬리를 외부 body 한 번으로 저장→owner ACK 후 새 prefix로 확정한다. **옛 꼬리와 새 꼬리를 모두 외부화해 비용을 숨기지 않는다.** 실패 시 확정 anchor/owner를 보존한다.
6. 일반 행동·30초 checkpoint·terminal·takeover·퇴장의 확정 시점은 그대로다. 저장 형식만 바꾸며 마지막 전투 확인이나 종료 저장을 생략하지 않는다. 필수 보상/영수증 participant가 추가되면 기존 원자 저장을 유지한다.

### 6.3 비교식

같은 시점의 다른 공통 비용을 제외하면, `m`은 owner의 실제 Batch=1 또는 Transact=2 배수다.

```text
외부 꼬리 방식 = c(외부 꼬리) + m × c(참조를 가진 최종 owner)
inline 후보    = m × c(꼬리를 가진 최종 owner)
```

두 owner 모두 실제 codec/layout을 거친 최종 UTF-8로 비교한다. 다른 분대·치료·보관 참조·감사도 포함한다. 외부 꼬리가 1단위이고 owner tier가 그대로일 때의 1 SET 차이는 **그 경계의 산술 가능성**이며 전체 반복 절감이 아니다. 이후 반복 재저장·spill·재정리·완료 보관·만료까지 계산한다.

| ID | 입력·절차 | 기대 결과 |
|---|---|---|
| J-E01 | 실제 journal state/anchor/dictionary 및 PendingJobs로 작은 tail 1건 비교 | 정확한 왕복·최종 tier·실제 선택 근거. 합성 짧은 문자열을 실제 journal로 가장하지 않음 |
| J-E02 | 연속 저장 경계 20개 이상 또는 기존 긴 진행 corpus, spill·8-part 재정리와 완료 포함 | 앞선 inline 사전에 의존하지 않음. 모든 미래 쓰기 포함 순절감 |
| J-E03 | 보관 참조 0/12/20/100, 현재 허용 1/최대 분대, UTF-8 3999/4000/4001·7999/8000/8001 경계 | 정상 셀 역전 없음 또는 적용 범위를 좁힐 근거. 단발 선택식만으로 미래 역전 방지 주장 금지 |
| J-S01 | 매 inline 교체 뒤 RAM 폐기→확정 records로 cold 복원 | 계정·진행·RNG·기록 일치, 재전투/재추첨 0 |
| J-S02 | inline owner 거절/ACK 유실, spill body partial, spill 후 owner 미확정 | old/new 완전 상태만, 불확실 쓰기 차단, 필요한 body 보존 |
| J-S03 | 마지막 battle ACK·중복/순서 역전·완료 전 takeover·다른 분대/ActiveRun dirty·퇴장 | 기존 명령·권한·선행 진행 확정 계약 유지 |
| J-S04 | 다른 anchor·job·revision, 사전 누락·forward ref·중복 part·손상·한도 초과 | 잘못된 상태 복구 거절. 실패를 구 형식 성공 fallback으로 은폐하지 않음 |
| J-S05 | 새/구 reader, writer off, backup·정리·cold 운영 조회 | 참조 그래프와 inline 꼬리 보존, 새 형식 중단 후에도 이미 저장된 값 읽기 가능 |

최소 변경 위치는 journal writer/reader/codec, PendingJobs 준비·ACK·캐시, 백업 참조 열거다. 기존 확정 문맥과 시제품 문맥을 구분한다. 복구·정리 호환까지 계정 전체 포맷 교체가 필요해지면 ‘작은 J’로 취급하지 말고 복잡도 게이트에서 다시 판단한다.

## 7. M — 수동 정산의 별도 fact 저장 통합

ClaimManual은 source Commit 이후 별도 Drain을 호출한다. **B의 lifecycle 완료와 다른 진입점**이며, 자동 정산에는 이미 같은 방향의 구현이 있다.

시제품은 QuestProgress·AchievementProgress·GameplayFactOutbox를 source UoW의 최초 캡처에 포함한다. 기존 source 정산→정확한 원인 업무의 fact Stage→PrepareDrain→한 번의 최종 Commit 순서를 사용한다. 누락된 component를 성공 stub으로 대체하지 않는다. 공유 PrepareDrain 자체를 불필요하게 변경하지 않는다.

중복 claim과 PRACTICE가 새 DUNGEON_CLEAR를 만들지 않는 계약을 유지한다. **기존 pending fact가 있는 중복/비대상 요청의 후속 Drain 동작은 별도 검토**해 남아 있는 사실을 버리지 않는다. BLOCKED_USER_CHOICE 등 원래 부분 진행의 내구 계약도 일괄 rollback으로 바꾸지 않는다. 신규 통합 단계의 실패에서는 최초 캡처한 모든 추가 objective 도메인까지 복구한다.

| ID | 입력·절차 | 기대 결과 |
|---|---|---|
| M-E01 | 실제 수동 최초 완료, baseline의 source+Drain vs 통합 최종 저장 | 감사와 최종 Quest bundle tier 포함 1 SET 이상 순절감. B 절감을 다시 계상하지 않음 |
| M-E02 | PRACTICE·중복·이전 pending fact·성장 계정 대조 | 불필요 새 fact·재화·쓰기 없음. 기존 pending 전달 계약 유지 |
| M-S01 | 최초/동일 ID/새 ID/재접속 후 중복 수동 claim | 보상·레벨·인벤토리·업적 1회, 전체 관련 도메인 일치 |
| M-S02 | Stage/PrepareDrain 실패·예외·필수 participant 누락 | 최초 캡처한 모든 도메인 rollback. 실패 뒤 source만 확정되지 않음 |
| M-S03 | 최종 native Transact 미저장/저장 후 ACK 유실 | 응답·추가 쓰기·cold 복원 처리 기존 계약 유지 |
| M-S04 | 선택 대기 후 재개, 날짜/주간 경계, 256 receipt 경계, 이전 replay 삭제 예약 | 기존 순서·보상·이력·정리 결과 유지. 이미 수행한 외부 삭제를 메모리 복구로 되돌렸다고 주장하지 않음 |

수동 정산 성공이 자동 반복 SET을 낮춘 증거는 아니다. MANUAL, AUTO, 혼합 workload를 따로 보고한다. native 호출 경계 통합은 의도된 차이지만 공개 보상·기록·실패 후 복구 기준은 유지한다.

## 8. R — 수동 리플레이에 기존 무손실 압축 재사용

현재 manual archive는 `SaveManualReplayArchive → SaveUserJson → JSONEncode → SetAndWait`다. 자동 상세에 적용된 압축·태그 최적화를 수동 기록까지 적용했다고 가정하지 않는다.

첫 시제품은 **동일한 manual-replay key 하나에 자기완결형 압축 포장**을 쓰는 범위다. 기존 Packed8191 엔진을 재사용하고, 새 압축 탐색·Huffman 엔진·외부 사전·전체 journal 의존성은 추가하지 않는다. 시제품 codec ID는 manual namespace 전용으로 정하고 reader부터 구현한다.

입력은 기존 검증을 통과하고 CopyJsonSafe/JSONEncode로 만들어진 정확한 원문이다. 압축 해제 후 그 원문 왕복과 기존 `ValidateManualReplayArchive`, runId 일치를 검증한다. 기존 codec의 rawBytes·확장/깊이·체크섬 상한은 유지한다. 체크섬을 악의적 변조 인증으로 오해하지 않으며 권한 검사는 서버 경계에서 유지한다.

`c(전체 압축 포장) < c(기존 원문)`일 때만 새 표현을 선택한다. 작은 입력은 기존 표현 그대로 쓴다. **SharedEndgameStorageLogic.SaveUserJson 전체에 일반 압축을 넣지 않는다.** 다른 우편·공유·영수증 데이터까지 읽기 계약을 확대하지 않는다.

| ID | 입력·절차 | 기대 결과 |
|---|---|---|
| R-E01 | 실제 소형/보통/큰 manual archive에 기존 codec 적용 | 최종 포장 포함 tier 감소와 원문 왕복. 소형은 기존 writer 선택 |
| R-E02 | frozen graph·shared boss runtime·한글/Unicode·미래 필드·빈 구조·숫자 경계, 기존 한도 근처 | 정보 손실·재계산 없음. SET/GET·저장 바이트와 CPU를 분리 |
| R-S01 | 새/구 기록 cold LoadManualReplay, writer off, 자동→수동 인계 runId | 기존 공개 replay/응답 동일. 신형 인식 후 손상은 오류로 처리 |
| R-S02 | archive 저장 실패/응답 유실/중복 claim, 유효하지만 다른 runId 본문 | 기존 실패·재사용 의미 유지. 엉뚱한 기록을 성공으로 인정하지 않음 |
| R-S03 | 이력 한도 교체→한 key 삭제, 삭제 실패→재시도, backup·운영 조회 | manifest/추가 GET가 새로 필요하지 않음. 삭제 예약 유실 없음 |

주의: 현재 ClaimManual은 replay 저장 실패를 replayAvailable=false로 기록하면서 보상 정산을 계속할 수 있다. 압축 연구가 이 정책을 임의로 fail-closed 보상 차단으로 바꾸거나, 반대로 실패를 replay 성공으로 보고하면 안 된다. 제품의 실패 정책 변경은 별도 기획 결정이다.

R은 수동 전용이다. 자동 archive와 같은 비용 표에 섞지 않는다. 긴 실제 입력에서 기존 codec CPU가 쾌적함 기준을 넘으면 새 압축 상한을 늘리지 말고 그 입력의 채택을 중단한다.

## 9. A2 — 감사 캡슐의 미완료 경제성만 독립 재개

1차 A 설계를 구현하기 전에 **한 캡슐의 상태 전이와 전체 비용**부터 작성한다. 정확한 PendingJobs와 audit 원문이 있으면 current full-flow 부재 자체는 이 계산의 차단 사유가 아니다. 과거 입력이면 SAMPLE_ECONOMICS라고 표시한다.

상태는 EMPTY / OWNER_COMMITTED / COPIED_EXTERNALLY / REPLACED / EXTERNALLY_ACKNOWLEDGED로 구분한다. 새 업무의 성공 감사는 owner 확정 전에 공개하지 않는다. 이전 감사의 외부 보관은 이미 확정된 원문만 사용하고, 복사 확인 전 기존 캡슐을 제거하지 않는다. 같은 eventId의 다른 본문은 중복 제거 대상이 아니라 충돌이다.

| ID | 입력·절차 | 기대 결과 |
|---|---|---|
| A2-E01 | ACK→다음 출정→checkpoint→정산→ACK, 최소 2사이클과 20저장 경계 | 캡슐 운반/외부화/추가 Transact 바이트·읽기·정리·종료 의무 포함 순절감 |
| A2-E02 | 다음 업무 없음, 바로 로그아웃, 다음 업무 다중 키, transport off/on/failure, 성장 경계 | 영속 감사와 외부 보관 완료의 비교 종료 조건을 구분. runtime 설정 확인 없이 조건 모델 가능 |
| A2-S01 | 외부 복사 실패, 복사 후 owner 실패, owner ACK 유실 | 감사 유실·미확정 성공 기록 없음. 기존 안전한 원문 보존 |
| A2-S02 | 감사 조회·외부 배출·owner 갱신 경쟁 및 writer off | 확정 캡슐+외부 감사의 정확한 합집합, stale 재생성 루프·무한 적체 없음 |

§4 게이트를 통과한 경우만 1차 계획 A-S01~S10 중 필요한 보호 사례로 확대한다. 미완료 설계 자체는 외부 `BLOCKED_CONTRACT`가 아니라 `PENDING_MODEL` 또는 설계 반례를 가진 `REJECTED_*`로 분류한다. 실제 도구·원문·API 증거가 없을 때만 그 원인을 `BLOCKED_*`로 둔다.

**J와 A2는 모두 PendingJobs의 공간을 사용한다.** 각자 이득이어도 함께 넣으면 tier가 올라갈 수 있다. 둘 다 통과한 경우에만 같은 세 저장 값(J만/A2만/둘 다)을 실제 코덱으로 비교한다. 검증하지 않은 1+2 SET 절감을 합산하지 않는다.

## 10. C2 / D2 — 큰 구조 변경은 작은 비용 비교부터

1차 계획의 ‘A/B 이후 현재 전체 분당 간격 확정’ 조건은 **아래 표현 비용 선별에 한해 대체**한다. 안전·성능·제품 적용 게이트를 제거하는 변경이 아니다.

| ID | 독립적으로 가능한 첫 비교 | 확대 조건 |
|---|---|---|
| C2-E01 | 완전한 현재 참조 + 업무별 불변 전체 본문 + audit 캡슐의 연속 계정 after-image 비용 | root·본문·감사·정리 포함 유효 표본 순절감 |
| C2-E02 | 성장/다분대·원본 이관·결제/운영 영수증 경계 포함 전체 host 비용 | §4 C2 경제성 및 현재 입력 통합 확인 후에만 adapter 시제품 |
| D2-E01 | 동일 checkpoint 값 안의 복구 섹션+독립 완료 블록을 출발부터 완성까지 가격 비교 | 완료에 줄인 만큼 진행 SET이 증가하지 않아야 함 |
| D2-E02 | 기존 part 한계·완료 cold·보관량·만료와 동시 읽기 포함 | §4 D2 경제성 및 기존 독립 상세 수준의 지연·보관량 |

C2의 루트는 현재 모든 도메인의 위치를 완전하게 표현한다. 모르는 필수 본문을 옛 root/빈 값으로 대체하지 않는다. **이관된 계정의 결제·운영자 조치도 최신 루트+필수 영수증을 같은 Transact로 확정**해야 한다. 구 물리 키를 별도 갱신하는 두 권위 상태를 허용하지 않는다. reader·백업·원본 보존·실패 후 차단·참조 정리의 전체 연결을 완료하기 전에는 제품 채택하지 않는다.

D2는 전체 live journal의 장기 공유를 다시 구현하지 않는다. 완료 조회가 과거 사전과 모든 상태 변경분 재생에 의존하면 선행 실패를 해결하지 못한 것이다. 부분 섹션만 사용하더라도 실제 저장 API가 반환하는 전체 값의 바이트·비용을 계산한다. 불필요한 진행 데이터까지 보관되는 양과 최종 소유권 확정 전 삭제 경쟁을 포함한다.

표현 시험은 가능해도 전체 입력이 없으면 `PARTIAL_ECONOMICS`다. 경제성 실패에는 이전 반례를 해소하는 설계 차이 한 번만 재검토하고 같은 파라미터 탐색을 무한 반복하지 않는다. 1차 계획의 실제 보호 사례는 살아남은 후보에만 재사용·추가한다.

## 11. 공통 입력과 작은 실행 순서

### 11.1 입력 묶음

`AUTO_BASE`: 실제 출정부터 정산·확인·다음 출정까지 current trace. `AUTO_JOURNAL`: 각 확정 경계의 state/dictionary/owner 원문. `MANUAL_CLAIM`: 실제 수동 완료 전 도메인/저장 기록. `MANUAL_REPLAY`: 같은 producer의 완성 replay 원문. `AUDIT_SEQUENCE`: 감사 포함 연속 계정 쓰기. `EDGE`: 경계·Unicode·성장·다분대 합성 입력.

합성 입력은 경제성 스트레스이지 실제 성장 계정이라고 부르지 않는다. 최대 동시 분대·캐릭터·인벤토리 한도는 현 코드/카탈로그에서 확인한다. 임의로 ‘4분대’를 가정하지 않는다. 처음부터 모든 조합의 곱을 실행하지 않는다.

게임 RNG/업무 ID/콘텐츠·시작 상태를 고정하고, 저장용 GUID 변경이 다음 탐험에 오염되지 않도록 공통 재개 계정을 사용한다. broad 정규식으로 receipt·jobId·시각 차이를 지우지 않는다. 물리 prefix 차이는 명시 대응표로만 비교한다.

### 11.2 권장 큐

```text
H-01 → H-02 → H-03 → 가능한 경우 H-04
  └ 차단 시: 원문이 있는 독립 표현/업무 사례로 이동

자동 주트랙: J-E01 → J-E02 → J-E03 → 통과한 J의 S01~S05
수동 독립:   M-E01/E02 → 통과한 M의 S01~S04
             R-E01/E02 → 통과한 R의 S01~S03
기존 보류:   A2-E01/E02 → 통과한 A2의 보호 검사
큰 변경:     C2/D2 작은 E01 → 살아남은 후보의 E02 → 조건부 보호 검사
최종:        실제로 통과한 조합만 연결 비교 → 가능한 native/UI 측정
```

각 사례 종료 시 결과·첫 차이·실패 분류를 기록한다. 실패를 미분류한 채 다음 검사를 누적 실행하지 않는다. 환경 차단만 독립 경로 진행을 허용한다. 일반 개발 과정의 모델 미구현은 ‘외부 차단’으로 끝내지 말고 승인된 격리 범위에서 작성한다.

## 12. 도구 재사용과 새 runner의 명세

### 12.1 이미 있는 도구

- `tools/msw/probes/credit_storage_prototype_capture.py`: `--root`, `--output-dir`, `--continuation-runs`, `--resume-baseline`, `--checkpoint-interval-seconds`, `--checkpoint-timer-age-seconds`를 실제로 받는다. baseline 사본·하위 실행 확인 뒤 필요한 경우만 사용한다.
- `tools/msw/probes/credit_tagged_storage_ports.py`: H의 첫 재사용 후보. 지원 범위와 실패 모델을 넘겨 추정하지 않는다.
- `tools/msw/tests/tooling/tagged_storage_port_regression.py` / `TaggedStoragePortRegression.test_recreated_handle_and_cold_metadata_preserve_values_and_function_groups`: 정상·cold·그룹 집계의 기존 선택자. 실제 실행 근거가 유효하면 재사용하고 새 실패 주입 범위는 별도 검사한다.
- `tools/msw/tests/storage/manual_replay_retention_failure_regression.py` / `ManualReplayRetentionFailureRegression.test_failed_claim_commit_restores_reservation_after_cleanup`, `test_rejected_and_duplicate_claims_do_not_delete`: M/R 영향이 실제 발생할 때만 선택한다. 상속된 setup과 비싼 장기 fixture를 확인한다.

위 이름의 존재 확인과 실행 PASS는 다르다. B의 기존 6개 사례는 선행 state의 정확한 이름과 원본 결과로 재사용한다. 공통 함수/로더를 실제 바꾼 경우에만 영향받은 과거 성공을 다시 연다.

### 12.2 새로 만들어야 할 격리 runner

`next_set_research_case.py`는 **이 문서의 신규 인터페이스 명세이며 현재 존재/실행을 주장하지 않는다**.

```text
필수 인자: --source-root --input-manifest --case-id --output
선택 인자: --arm baseline|candidate --variant <등록한 변형>
```

한 번에 등록된 case-id 하나만 실행한다. 내부 경계 매개변수는 그 사례의 명시된 셀만 실행하며 모든 셀 결과를 남긴다. 입력 해시 불일치·미등록 변형·기존 결과 덮어쓰기를 거절한다. 신규 JSON/schema/포트 테스트는 네이티브 부분만 mock하고 실제 UoW·codec·검증 함수를 호출한다.

출력 필수: source/input/portPatch hash, 적용 플래그, 실제 실행 경계, 원문 보존 위치, API 시도·성공·키·바이트·그룹, 논리 차이, 종료 의무, 저장량/CPU/메모리, test count/exit/status. 비용 스크립트에서 0 assertions를 실행한 setup 성공을 안전 PASS로 바꾸지 않는다.

고정 사본에서 기존 선택자 실행 예시(이 문서 작성에서 실행하지 않음):

```powershell
python -B tools/msw/tests/tooling/tagged_storage_port_regression.py `
  TaggedStoragePortRegression.test_recreated_handle_and_cold_metadata_preserve_values_and_function_groups
```

PowerShell 5.1의 `&&`를 사용하지 않는다. Python의 기본 인코딩 추정 대신 UTF-8을 명시한다. 대형 캡처를 파싱하다 실패해 원문 수십 MB를 콘솔에 출력하지 않도록 오류 위치·파일 해시·짧은 메시지만 기록한다. 재현에 필요한 원문은 임시 증거 파일로 보존한다.

## 13. 최종 연결·native·분당 예산 검증

개별 경제성 PASS는 통합 PASS가 아니다. J+A2는 4KB 공간 경쟁, M+R은 같은 수동 정산의 실패/재시도·읽기 비용을 교차 검증한다. C2에 A2를 흡수한 경우 감사 절감을 두 번 더하지 않는다. 살아남은 조합 하나와 같은 baseline을 비교하며 가능한 모든 조합을 전수 실행하지 않는다.

| ID | 최종 확인 | 판정 |
|---|---|---|
| X-01 | 실제 통과 조합의 전체 host cycle, cold·다음 업무·의무 정산 | 대표 AUTO/MANUAL 각각 순절감, 안전성·동일 데이터 |
| X-02 | 독립 Maker의 source build/runtime, 저장→cold 읽기→정리, 실제 UI 경로 | 전달 ok만으로 성공 인정 금지. 신형 reader와 실제 반환 확인 |
| X-03 | 최속 정상 UI 출정→진행/재생→정산→확인→다음 출정, 카운터 계측 | 같은 시간대 비용·전체 경과시간으로 SET/user/min, 최대60초·1초·잔량 추이 |

X-03은 arm별 최소 완전 사이클 5개 및 연속 관측 10분을 기본 표본 규격으로 둔다. 작업 완료까지의 시간 약속이 아니다. 정상 UI에서 허용되는 배속만 사용하며 30초 checkpoint 시각·실제 source flags를 기록한다. 저장이 빨라져 반복 횟수가 늘어나는 효과도 포함한다. 호스트 논리 시계를 늘려 분모를 맞추거나 리플레이를 건너뛰지 않는다.

실험 자원이 없으면 임의 증식하지 않고 부족한 커버리지를 기록한다. 개별 사용자·계정의 집중 사냥을 대기 사용자와 평균내어 숨기지 않는다. 로그인/원본 이관/퇴장/재접속/성장/만료/월드 배경은 분리하면서 같은 관측 구간 총비용에도 포함한다.

목표는 `<10 SET/user/min`, 여유 목표는 `≤8`이다. 다른 그룹도 별도로 충족해야 한다. 순간 60초가 10을 넘는 것과 플랫폼 누적 공급 소진은 같지 않으며, 초기 누적 잔량 덕분에 잠시 버티는 것 역시 장기 목표 달성이 아니다. 실제 카운터 접근이 없으면 `NATIVE_BILLING_NOT_MEASURED`로 두고 host 수치로 대체하지 않는다.

native 환경의 부재는 X-02/X-03만 차단한다. 이를 이유로 실행 가능한 H/J/M/R/A2의 격리 연구를 멈추지 않는다. E는 실제 비용 비중이 확인될 때에만 다음 우선순위로 올리며, transport 토큰/설정 원문을 로그에 넣지 않는다.

## 14. 결과·실패 상태와 성공 재사용

`PENDING_MODEL`, `PENDING`, `RUNNING`, `PASS_NEW`, `PASS_REUSED`, `PASS_REUSED_HISTORY`, `NEEDS_RECHECK`, `PARTIAL_ECONOMICS`, `REJECTED_ECONOMICS/PERFORMANCE/SAFETY/COMPLEXITY`, `BLOCKED_INPUT/HARNESS/ENV/TOOL/CONCURRENT_EDIT`, `DEFERRED_GATE`를 구분한다.

후보 판정은 시험 상태와 분리한다: `UNTESTED`, `CANDIDATE_HOST_VALIDATED`, `ADOPTED_LOCAL`, `REJECTED`, `DEFERRED`. 시험을 일부 통과했다고 제품 적용 상태를 변경하지 않는다. `budgetGoal`은 별도로 `UNMEASURED/UNMET/PASS_IN_MEASURED_SCOPE` 중 하나다.

실패 처리 순서: 해당 ID·입력·실제 제출/종료 정보 저장 → 첫 원인 분류 → 승인된 격리 범위의 최소 보정 → **같은 ID만** 재검사 → 결과 갱신. 제품 의미의 결함 발견은 근거와 영향을 별도 기록하며 최적화 성공을 만들려고 오류를 무시하지 않는다.

원인 분류는 `PRODUCT_DEFECT`, `PROTOTYPE_DEFECT`, `HARNESS_CONTRACT`, `ECONOMIC_REGRESSION`, `INPUT_DRIFT`, `ENV/TOOL_BLOCK`이다. 도구 요청이 제출 전에 차단되면 `submitted=false`, test count/exit는 null이며 실패한 게임 테스트가 아니다. 아직 끝나지 않은 세션은 먼저 기존 출력 확인 후 이어간다.

**그룹/core/전체/무인수 릴리스 감사, 최종 전체 재실행은 하지 않는다.** 범위 밖 과거 실패는 이 연구 완료 조건으로 끌어오지 않는다. 새 후보가 바꾼 계약의 검사는 과거 이름이 같아도 필요한 경우 정확히 다시 검증한다.

## 15. 기록 위치·재개 규격

원본 캡처·격리 소스·포트 패치·중간 로그는 `%TEMP%\de-db-set-next-<unique-id>\`에 둔다. 재개에 필요한 작은 상태와 최종 선별 증거만 다음 위치를 사용한다.

`Docs/Operations/ReviewEvidence/2026-09-25/db-set-next-research/`

이 폴더의 state는 **향후 실행자가 초기화할 예정**이며 이번 계획 작성에서 실험 결과를 만들지 않는다. 선행 `db-set-optimization-experiment/experiment-state.json` 및 증분 감사 state는 읽기 전용 참조다.

```json
{
  "schemaVersion": 1,
  "planVersion": "2.0",
  "planPath": "Docs/plan/DungeonExplorers_DB_Set_Optimization_Next_Research_Plan_20260925.md",
  "priorStateReadOnly": "Docs/Operations/ReviewEvidence/2026-09-25/db-set-optimization-experiment/experiment-state.json",
  "baselineManifest": null,
  "isolatedPortPatch": null,
  "currentCaseId": "H-01",
  "cases": {},
  "candidateDecisions": {},
  "budgetGoal": "UNMEASURED",
  "nativeBillingMeasured": false,
  "nextActions": ["H-01"],
  "history": []
}
```

각 cases 항목에는 command/selector/variant, 입력·source·port patch 지문, dependencies와 내부 실행 목록, 이전 PASS 근거, 제출 여부·session/process·종료 코드·실제 assertions, 로그 경로·해시, 수치 범위, 첫 차이·원인·재개 조건을 기록한다. 상태는 임시 파일→교체로 안전하게 갱신하고 이전 실행 이력은 보존한다.

최종 보고는 `후보 | 대상 workload | 기준/후보 비용 | 수명 의무 | 원문/논리 일치 | 지연/저장량 | 실제 보호 사례 | 판정 | 미실행/차단`이다. **현재 B 유지, 새로운 후보 검증, 제품 적용, 분당 목표**를 별개의 결과로 보고한다.

## 16. 현재 상태와 다음 실행자용 지시

### 16.0 2026-09-25 실행 완료 상태

연구 전용 상태와 선별 증거는 `Docs/Operations/ReviewEvidence/2026-09-25/db-set-next-research/`에 기록했다. 선행 B 구현과 6 PASS는 재실행하지 않았고, 다른 작업의 dirty 파일은 보존했다.

| 범위 | 실제 결과 | 판정 |
|---|---|---|
| H-01~04 | frozen HEAD에서 tagged port 정상/cold 및 실패계약 확인. 올바른 scoped capture로 BOSS `62 GET / 65 SET / 5 Delete / 3 ListSorted / 1 List` 재현 | COMPLETED. 전역 handle 장식으로 나온 2167 SET 표본은 무효 측정으로 폐기 |
| J-E01/J-E02 1차 가설 | 438B tail은 1 SET 절감했지만 1398B mature tail을 무조건 inline하면 PendingJobs tier가 올라 2→2 SET로 이득 0 | **반례 보존.** 이 결과 때문에 무조건-inline 설계는 미채택 |
| J2 guarded revision | `tail<=4000`만으로 선택하지 않고 **실제 whole PendingJobs candidate credit가 기존 owner tier를 올리지 않을 때만** `LIVE_JOURNAL_TAIL_V2` 사용. 나머지는 기존 외부 journal 유지 | 제품 반영. 정상 host cycle `65→64 SET`, `5→4 Delete`, authored-live `18→17`; long rebase stress `92→91 SET`, `13→12 Delete` |
| J2 보호 검사 | cold restore, 손상 tail, V2→새 V1 rebase, 8-part rebase, >4KB fallback, settlement tier 역전 externalize, 후속 owner 49KB overflow externalize+pre-submit rollback, writer-off reader/backup, failed preparation, lost owner ACK | 선택 11개 경계 PASS. 논리 13도메인/공개응답/명령/RNG/session/archive 동일 |
| M-E/S | frozen HEAD는 source save 뒤 standalone Drain. 현재는 manual source UoW 안 PrepareDrain. 정상/중복/PRACTICE/Stage·Prepare 실패·예외/participant 누락/재시도 통과 | **ADOPTED_LOCAL**, fact-bearing manual 완료 최소 4 modeled SET 절감 |
| R-E/S | 작은 값 plain 유지. 100-row 10788→1949B(3→1), 400-row 41328→5036B(11→2), 1000-row 102430→11218B(26→3). reader/손상/ID/retention 회귀 통과 | **ADOPTED_LOCAL** |
| A2-E01/02 | ACK 4→1 SET, 교체 전 외부 spill까지 포함 4→2 SET. mature PendingJobs도 1-credit tier 유지 | 경제성 PASS이나 bootstrap/inspection/recovery/audit-query까지 확장되어 `REJECTED_COMPLEXITY` |
| C2-E01 | run 중 30→24이나 final compaction +14로 lifecycle 30→38 | `REJECTED_ECONOMICS` |
| D2-E01 | current 36, 후보 lower bound 37 또는 36. cold GET 12→14~15, expiry delete ≥5 | `REJECTED_ECONOMICS/PERFORMANCE` |
| X-01 | M+R current manual claim/archive/retention 통합 경로 선택 회귀 통과. AUTO는 guarded J2 연결 캡처로 frozen `65→64 SET` 확인. 단 전체 수동 저장을 한 credit trace로 합친 것은 아님 | PARTIAL_HOST_INTEGRATED |
| X-02/X-03 | 독립 Maker/native 계정·실과금 카운터 없음 | BLOCKED_ENV / `<10 SET/user/min` **UNMEASURED** |

제품 작업트리에는 **J2/M/R 구현**과 해당 선택 검증 결과가 남아 있으며 Git commit/push/publish는 수행하지 않았다. J의 최초 반례는 J2의 exact owner-tier admission으로 해소했다. A2/C2/D2는 위 반례를 해소하는 설계 차이가 생기기 전에는 다시 확대하지 않는다.

### 16.1 이 문서 작성 시점 (실행 전 기록)

| 범위 | 상태 |
|---|---|
| 선행 실행 state와 직접 소스 조사 | 확인 완료. 테스트 실행과 다름 |
| B 구현·선행 6 PASS | 인수. 이번 재구현/재실행 없음 |
| H-01~H-04 | NOT_RUN |
| J/M/R/A2 모든 E·S 사례 | NOT_RUN |
| C2/D2 비용 선별 | NOT_RUN |
| X-01~X-03 / native / 분당 목표 | NOT_RUN / 미측정 |
| 제품 변경·Git 커밋 | 없음 |

### 16.2 그대로 전달할 실행 프롬프트

```text
C:\DungeonExplorers에서
Docs/plan/DungeonExplorers_DB_Set_Optimization_Next_Research_Plan_20260925.md를 기준으로
DB SET 후속 연구를 진행해라.

먼저 §16, 후속 state의 실제 존재/상태, 선행 실험 state를 읽어라.
B=c1e8dbcf와 기존 PROMOTE/RETIRE 6 PASS는 유지하고 중복 구현/재실행하지 마라.

H에서 BatchSetByInfoAndWait 포트 누락을 최소 입력으로 확인하고,
공용 원본이 아닌 고정 격리 사본의 helper 연결/포트 계약을 필요한 만큼 수정해라.
baseline과 후보는 동일한 보정 포트를 사용하고 값/Tag/ACK/실패/비용을 보존해라.
포트 보정은 허용된 연구 준비이며 제품 절감 성과가 아니다.

자동 주 후보 J의 실제 작은 꼬리 경제성부터 진행하고 M/R은 수동 독립 경로로 진행해라.
A2는 미완료 수명 모델을 작성해 판단하되, full-flow/native 미완료만으로 계산을 막지 마라.
C2/D2도 원문이 있으면 작은 표현 비교까지 진행할 수 있다.
전체 입력이 없으면 SAMPLE_ECONOMICS/PARTIAL_ECONOMICS로 범위를 제한해라.

하나씩 검사→즉시 기록→실패 분류→격리 최소 수정→같은 사례 재검증 순서로 진행해라.
사후 외부화·기준본 재정리·감사·다음 저장·cold·만료·잔여 의무를 빠뜨리지 마라.
J와 A2의 4KB 여유, M/R의 수동 절감을 자동 절감에 중복 합산하지 마라.
30초·플레이 속도·기록·보관·서버 권위·영수증·불확실 저장 차단은 유지해라.

현재 제품/CSV/UI/공용 하네스 원본/시뮬레이터 동결 영역/기존 증거는 바꾸지 마라.
새 plan의 진행표와 연구 전용 state만 갱신해라. Git 커밋/푸시/게시/실계정 쓰기 금지.
전체/core/그룹/무인수 릴리스 감사를 돌리거나 마지막 전체 재검사를 하지 마라.
제품 반영은 별도 구현 지시 범위에서만, native는 격리 환경이 확인될 때만 진행해라.

끝에는 새 후보마다 실제 비교 결과 또는 구체적인 차단/미채택 근거를 남겨라.
B가 이미 반영됐다는 설명만으로 후속 연구 전체를 완료 처리하지 마라.
<10 SET/user/min는 정상 UI와 과금 측정이 없으면 미검증으로 남겨라.
```

## 17. 근거와 확인 한계

- 최신 인수: 1차 계획 §18.0, 선행 experiment-state의 B-S01~03/CURRENT-FULL-FLOW, 같은 폴더 README. 선행 요약의 추가 절감 0은 그 작성 당시 범위이며 최신 B 상태와 혼동하지 않는다.
- 실제 후보 근거: §3의 이번 직접 읽은 source 위치. 이는 비용·안전성 실험 완료 증거가 아니다.
- 공식 제한/그룹 표: https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1044
- 공식 비용 안내(실행 시 전체 본문 재확인): https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1045
- 공식 대상 API: https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/UserDataStorage
- 공식 DataStorage/퇴장 안내: https://maplestoryworlds-creators.nexon.com/ko/docs?postId=692 및 https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1073

이번 공식 API 페이지 일부는 본문 대신 페이지 틀만 반환했다. GlobalDataStorage의 검색 결과에 나온 서명을 UserDataStorage 전체의 새 검증으로 대체하지 않는다. H 실행 시 공식 MSW workflow·해당 API 반환 계약과 로컬 공식 mirror를 필요한 경우 대조한다. 연결 도구/문서 제한은 해당 native 증거의 한계이지, 모든 안전한 표현 연구가 불가능하다는 뜻은 아니다.

**완료 기준:** 실행 가능한 신규 후보의 비용 비교와 선별을 실제로 수행하고, 살아남은 후보만 영향받은 보호·성능 검증까지 진행한다. 효과 없는 후보를 근거와 함께 미채택으로 닫는 것은 정상 연구 결과다. 실험 완료·제품 반영·실과금 목표 충족은 각각 구분한다.
