# DungeonExplorers DB SET 최적화 — 단계별 실험·안전성 검증 계획서

- 작성일: 2026-09-25 (KST)
- 버전: 1.0
- 대상 작업공간: `C:\DungeonExplorers`
- 작성 시 확인한 HEAD: `82d167807e53a1fb746befdf86d1507098e417d5`
- 상태: **1차 실험 및 후속 폐쇄 완료 / B 유지, 후속 J2·M·R 로컬 적용 / native 분당 과금 미측정**
- 선행 연구: `Docs/Operations/DB_Optimization_Summary.md`
- 목표: SET 사용량을 줄이되 정상 플레이 속도·반응성, 데이터 확정성, 서버 권위, 중복 지급 방지를 유지한다. 필요한 복잡도는 저장 어댑터에 제한한다.

## 0. 이 문서의 실행 계약

### 0.1 지금 승인된 작업과 향후 실행 범위

이 문서를 처음 작성할 당시 요청은 **테스트 계획서 작성**이었다. 이후 사용자가 계획 실행과 유의미한 로컬 최적화 반영을 지시했으며, 실제 결과는 §18.0/§18.0.1과 후속 연구 state가 우선한다. 실계정 변경과 게시·배포는 승인되지 않았다.

후속으로 이 계획의 테스트 실행을 지시받으면 우선 읽기 전용 조사, 기존 근거 재사용, 시스템 임시 폴더의 격리 소스·저장 포트 시제품을 수행한다. 제품 작업 트리 반영은 별도의 구현 지시가 있을 때 진행한다. 실제 Maker 저장은 독립 시험 환경·계정·키가 확인된 경우만 수행하고, 불명확하면 해당 단계만 `BLOCKED_ENV`로 남긴다. 실패 주입은 실제 서비스가 아니라 호스트 저장 포트에서 한다.

### 0.2 변경하지 않는 조건

1. 탐험 체크포인트 **30초**, 일반 진행의 서버 메모리 처리, 정상 퇴장의 `UserLeaveEvent` 동기 저장을 유지한다. 30초는 시도 주기이지 장애를 포함한 최대 되돌림 보장이 아니다.
2. 정상 행동·입장·응답을 지연시키거나 배속을 낮춰 분당 숫자를 맞추지 않는다. 클라이언트에 재화·드롭·진행 시계의 권위를 넘기지 않는다.
3. 필요한 원자 저장, 업무 ID·결제 영수증, 감사 기록 내용·보관, 필수 로드 실패·불확실한 저장 이후 차단을 유지한다.
4. 저장된 전투 결과·RNG 상태·기록을 정확히 복원한다. 현재 CSV 또는 시드로 전투·드롭을 다시 계산해 원본을 대체하지 않는다.
5. 계정 세션 lease/TTL, 새 접속 잠금, 서버 장애 판정·강제 인계를 추가하지 않는다. 공유 시장·우편 등 게임 데이터의 경쟁 제어는 유지한다.
6. `git commit/push/stash/reset/clean`, 게시·배포, 실계정 쓰기, 밸런스·CSV·UI 변경, 기존 증거 덮어쓰기, assertion·바이트 한도 완화는 금지한다.
7. 동결된 시뮬레이터 core/test/scenario와 공용 하네스를 건드리지 않는다. 관련 도구 결함이 실제로 확인되면 실패 입력과 최소 수정안을 분리하고, 승인된 범위 또는 격리 사본에서만 보정한다.

### 0.3 검증 운영: 하나 실행 → 결과 기록 → 실패 처리 → 다음

`DungeonExplorers_Incremental_Audit_Repair_Plan_20260925.md`의 성공 재사용 원칙을 따른다. **그룹 → core → 전체 → 릴리스 감사의 반복 실행과 마지막 전체 재검사는 하지 않는다.** `METHOD_LINE_BUDGET`, `CLASS_LINE_BUDGET`은 이 연구의 실행·수정 대상에서 제외하며 다른 안전·용량 규칙까지 제외하지 않는다.

후보의 경제성이 나쁘면 해당 후보를 `REJECTED_ECONOMICS`로 닫는다. 통과시키려고 조건을 느슨하게 만들지 않는다. 실제 코드 결함이면 같은 사례를 최소 수정 후 재검사한다. 환경·도구·병행 변경 문제이면 원인과 재개 조건을 기록하고 독립 후보만 계속한다.

## 1. 기존 사실, 새 가설, 목표를 구분한다

### 1.1 재사용할 기존 연구 결과

| 항목 | 기존 확인값 | 이번 계획에서의 해석 |
|---|---:|---|
| 마지막 고정 BOSS 연결 표본 | SET 65 / GET 62 / Delete 5 / ListSorted 3 / List 1 | 호스트 비용 모델. 현재 코드의 분당 실과금 값이 아님 |
| 그중 계정 출정·정산·확인 | SET 26 = 6 + 16 + 4 | A·C의 주 대상 |
| 진행 저장 | SET 18 = 본문 14 + PendingJobs 확정 4 | D의 대상에 포함 |
| 완료 상세 / 출발 기준본 / 출정 공유 저장 | SET 12 / 6 / 3 | D는 출발·진행·완료의 전체 비용을 비교 |
| 최초 로그인 | SET 28 / GET 47 | 반복 사이클에서 분리. GET 중 월드 시작 범위 21을 사용자마다 중복 귀속하지 않음 |
| 30초 → 60초 | 같은 빈도의 전체 SET 약 6~7% 감소 | 기존 30초 유지 결정 재시험하지 않음 |
| 완전한 참조 + 변경 도메인 불변 본문 | 계정 19경계 SET 81 → 65, 추가 Delete 5 | 전체 1사이클 65와 다른 분모. 새 C의 검증 결과가 아님 |
| 전체 저널 공유 | 완료 SET 12 → 3, 보관량·cold 지연 증가 | 그대로 재구현하지 않음 |

근거: 선행 요약 §3, §5.1~5.4, §8. 현재 코드는 dirty 변경을 포함하므로 HEAD만 같다고 과거 고정 입력과 같다고 판단하지 않는다.

### 1.2 이번 후보와 검증해야 할 가설

| ID | 후보 | 가설 | 우선순위 |
|---|---|---|---|
| A | 결과 확인의 상태 + 감사 캡슐 | 별도 감사 키의 최소 과금·Transact 비용을 줄이고 감사 정보는 보존 가능 | 1 |
| B | 승급·영입·은퇴의 사실 처리 통합 | 기존 `PrepareDrain()`을 재사용해 연속된 두 저장을 하나로 묶을 수 있음 | 2 |
| C | 불변 전체 본문 + 완전한 현재 참조 + 감사 캡슐 | 도메인 본문 재저장과 확정 루트의 감사 비용을 함께 줄일 수 있음 | 3, 조건부 |
| D | 독립 복원 가능한 진행·완료 공통 블록 | 작은 키 추가·전체 저널 재생 없이 중복 기록 쓰기를 줄일 수 있음 | 4, 조건부 |
| E | 관측 로그 전송 확인 분리 | 전송 완료 표시만을 위한 큰 본문 재저장을 피할 수 있음 | 보조, 조건부 |

A의 `4 → 1 SET`은 한 확정 시점만의 낙관적 값이다. 감사 분리 보관을 포함한 `4 → 2 SET`도 아직 가설이다. C·D의 전체 절감률은 미정이다. 후보의 부분 절감률을 서로 더해 목표 달성을 선언하지 않는다.

## 2. 비용과 쾌적함의 판정 기준

### 2.1 비용 모델과 공식 계약 확인

우선 선행 연구의 모델을 사용한다. 최종 직렬화된 **값별 UTF-8 바이트**에 대해 `c(v) = max(1, ceil(bytes(v) / 4000))`, Batch는 키별 합계, Transact는 해당 합계의 2배다. SET·GET·Delete·List·ListSorted는 별도 그룹으로 기록한다. 키/Tag/Version 문자열을 값 바이트와 혼동하지 않는다.

기존 모델의 공급량은 SET/GET 각각 `100 + 10N`/분, Delete/ListSorted 각각 `50 + 2N`/분, List `10 + 2N`/분이다. 새 실행의 `P00`에서 공식 비용표·API 반환 계약·크레딧 누적 방식과 대조한다. 실패 요청의 실제 과금이 불명확하면 **시도 비용 상한 모델**과 **플랫폼 관측**을 구분하며 무료라고 가정하지 않는다.

작성 중 공식 웹 페이지에는 접근했으나 본문 비용표·API 설명이 추출되지 않았다. 위 수치는 선행 연구에서 사용한 모델이며, 이번 문서 작성으로 공식 계약 전체를 새로 검증했다고 주장하지 않는다. `P00`에서 본문을 확인하지 못하면 호스트 경제성은 `MODEL_ASSUMED`로 진행할 수 있지만 native 단일 키 확정·최종 예산 통과는 확정하지 않는다.

공식 재확인 위치: [비용·사용량 안내](https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1045), [DataStorage 사용·Tag·Transact](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=692), [효율적인 저장·퇴장](https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1073). API 이름·서명은 실행 환경의 공식 reference와도 대조한다.

### 2.2 모든 후보에서 산출할 비용

`C_total`은 시작 준비 + 정상 업무 + 체크포인트 + 정산/확인 + 감사 보관/배출 + cold 복원/조회 + 만료 정리 + 명시한 재시도 비용이다. 최초 로그인·마이그레이션은 별도 표와 손익분기 계산에 포함한다.

실험 종료 시 남은 캡슐·미배출 감사·옛 본문·미완료 정리·재정리 작업을 `endingObligations`로 기록한다. `observedCost`와 이를 처리하는 추가 비용을 별도 표시하고, 동일한 종료 조건으로 정산한 `lifecycleCost`로 후보를 비교한다. 미래 의무를 0으로 두거나 정리 시간을 분모에 임의로 더하지 않는다.

평균 SET/분은 `동일 관측 구간의 실제 SET / 실제 경과 분`이다. 여러 사용자이면 총 접속 시간을 합산한 user-minute로도 표시하되, 집중 사냥 사용자별 값과 다분대 값을 따로 남긴다. 월드 기본 제공량을 빼서 개인 비용을 낮추지 않는다. 월드 공통 비용은 인스턴스 수와 함께 별도 귀속한다.

연속 60초 최대 SET, 최대 1초 SET, 보유 크레딧의 시작/최저/종료와 장기 잔량 기울기를 기록한다. **60초 최대가 10을 넘는다는 사실만으로 플랫폼 소진이라고 판단하지 않는다.** 공급·누적·공유 범위와 실제 소진 여부를 함께 본다. 반대로 초기 누적 잔량 덕분에 짧은 시험에서 소진되지 않은 것도 목표 통과가 아니다.

### 2.3 채택 게이트 — 아래 수치는 이 계획의 제안 기준

| 게이트 | 통과 조건 | 실패 처리 |
|---|---|---|
| G0 입력 신뢰성 | 같은 producer/CSV/fixture/플래그, 모든 저장 시도 계측, 동일 시작 계정·업무 입력 | 무효 측정. 절감 계산 중단 |
| G1 경제성 | A는 종료 의무 포함 ACK 경로 25% 이상 절감 및 정상 반복 순절감. B는 사실이 생긴 완료 경로 1 SET 이상 순절감 | 해당 후보 중단. HEAL 등 비대상 이득을 만들지 않음 |
| G1-C 구조 변경 | C는 고정 전체 반복 15% 이상 절감, 성장·다분대 셀에서 비용 역전 없음 | 미채택 또는 재설계 1회만 검토 |
| G1-D 기록 변경 | D는 출발+진행+완료 범위 15% 이상, 전체 사이클 5% 이상 절감 | 완료 시점만 이득이면 중단 |
| G2 데이터 보호 | 손실·이중 지급·필수 로드 우회·감사 누락·권한 우회 사례 0 | 경제성이 좋아도 즉시 차단 |
| G3 쾌적함 | 정상 조작·공개 응답·게임 규칙 유지. 같은 환경의 지연·CPU 기준 충족 | 이득으로 지연 악화를 상쇄하지 않음 |
| G4 유지보수 | 복잡도가 공용 저장 어댑터/기존 application 패턴 안에 있음. reader·복구·중단 경로 완비 | 콘텐츠별 임시 분기·다중 권위 데이터이면 중단 |
| G5 전체 예산 | 실제 최속 정상 반복에서 사용자당 SET < 10/분, GET 등 별도 예산도 충족 | 유효한 절감만 보고, 전체 목표 미달 유지 |

예산 여유 목표는 SET **8/분 이하**로 둔다. 8 초과~10 미만은 ‘목표 충족, 여유 부족’으로 구분한다. 이는 플랫폼 규칙 변경이 아니라 이 계획의 권고 안전 여유다. 승인 없이 합격선을 사후 낮추지 않는다.

지연은 서버 명령 처리/저장 확정/cold 계정/cold 상세를 분리한다. 각 관측 종류 30표본 미만이면 분포 합격 대신 `LOW_SAMPLE`로 남긴다. 제안 기준은 p95 증가가 **기준의 5% 또는 20ms 중 큰 값 이내**이고 재현되는 100ms 이상 추가 정지 없음이다. 기존 코드보다 느려진 원인을 이 범위가 무조건 허용한다는 뜻은 아니다. cold 경로에도 같은 상대 기준을 적용한다. 한 번의 Maker 시간으로 p95/p99를 주장하지 않는다.

## 3. 읽을 코드와 좁은 변경 경계

아래 코드 경로는 `RootDesk/MyDesk/` 기준이다. 줄 번호는 작성 시 탐색용이며 실행 전 메서드명으로 현재 위치를 확인한다.

| 영역 | 파일·진입점 | 확인 이유 |
|---|---|---|
| 계정 확정 | `Shared/Persistence/PlayerSaveCoordinatorComponent.mlua` — `IncludeBufferedExploration`, `WriteAtomicKeysAndWait`, `WriteDirtyAndWait`, `FlushOnLeave` | 최종 participant, 원자성, dirty generation, 불확실 결과 차단 |
| 논리/물리 경계 | `Shared/Persistence/PersistenceAccountLayoutLogic.mlua` — `Prepare`, `Expand`, `Acknowledge` | 선택되지 않은 값은 확정 원문으로 보존 |
| 코덱 | `Shared/Persistence/PersistencePayloadCodecLogic.mlua` | 최종 압축·wrapper·4KB 경계 |
| 로드/복구 | `Shared/Persistence/PlayerDBManagerComponent.mlua`, `PersistenceRecoveryLogic.mlua` | 모든 필수 데이터 검증·마이그레이션 원본 |
| 감사 | `LiveOps/Storage/LiveOpsJournalStorageLogic.mlua` — `Prepare`, `Write`, `ReadPages`, `ArchivePage` | 별도 감사 생성·동시 확정·조회·외부 배출 |
| 결과 확인 | `Facility/Application/FacilityJobApplicationLogic.mlua:262–283` | `AcknowledgeAutoExploration`의 PendingJobs UoW |
| 성장 완료 | 같은 파일 `ClaimLifecycleJobMode` 및 `Character/Application/CharacterMetaApplicationLogic.mlua:817–903` | 일반 lifecycle와 즉시 SCOUT의 후속 Drain |
| 사실 처리 | `Objectives/Application/GameplayFactOutboxLogic.mlua:39–121` | 기존 `PrepareDrain` 재사용. 유형 SCOUT/RETIRE/PROMOTE |
| 선행 통합 사례 | `Exploration/Application/ExplorationSettlementApplicationLogic.mlua:524–547` | 자동 정산의 Stage→PrepareDrain→Commit |
| 진행/완료 | `Shared/Storage/ExplorationJournalStorageLogic.mlua`, `LiveExplorationCheckpointStorageLogic.mlua`, `AutoSnapshotRetentionLogic.mlua` | 기준본·delta·독립 archive·태그·보관 소유권 |
| 세션 캐시 | `Exploration/State/PendingJobComponent.mlua` — `PrepareInlineCheckpointsForPersistence`, `ConfirmBufferedCheckpoints` | 저장 전 준비와 확정 후 정리를 혼동하지 않기 |
| 관측 | `LiveOps/Application/LiveOpsObservationLogic.mlua:159–182,237–266` | 전송 완료 표시의 본문 재저장 |

## 4. 단계 P — 기준 입력·증분 상태 준비

### P00. 규칙·현재 상태 확인

읽기 순서는 이 계획 §18 → `DB_Optimization_Summary.md` → `MSW_Responsibility_Boundary.md` → 기존 증분 계획 §17 및 아래 상태표다.

`Docs/Operations/ReviewEvidence/2026-09-25/de-incremental-review-20260925/incremental-review-state.json`

이 파일은 **기존 작업의 상태**다. 새 연구 상태를 덮어쓰지 않고 필요한 성공 근거만 참조한다. 작성 시 기존 계획은 connected settlement 회귀를 병행 입력 변경으로 차단한 상태였다. 이를 영구 실패나 이번 신규 결함으로 확정하지 말고 실제 재개 시 상태표를 확인한다.

`git status --short`, HEAD, 관련 파일 SHA-256, 코드 플래그의 실제 소유자를 기록한다. 기존 dirty 파일은 보존한다. 변경되지 않은 기존 성공은 재실행하지 않는다. 공식 본문/API 확인 불가, 환경 미격리는 해당 게이트의 차단 사유로 분리한다.

### P01. 고정본과 실험 폴더

전체 소스 복사본·중간 로그·시제품은 `%TEMP%\de-db-set-exp-<unique-id>\` 아래에 둔다. 그 안에 `baseline-source/`, `candidate-source/`, `captures/`, `cases/`, `reports/`를 사용한다. 복사할 source/CSV/loader/fixture의 경로·해시를 manifest로 남긴다.

캡처 전후 입력 해시가 동일해야 한다. 병행 변경이 보이면 한 번 안정 구간을 다시 확인하고, 계속 변하면 `BLOCKED_CONCURRENT_EDIT`로 둔다. dirty라는 이유만으로 자동 실패라고 하지 않지만, 출처·내용·고정 여부를 설명할 수 없는 사본은 비교에 사용하지 않는다.

기존 선별 증거의 경로·해시가 일치하면 재사용한다. `%TEMP%`의 원본이 사라졌으면 `EVIDENCE_MISSING`이며 필요한 기준 캡처 하나만 재생성한다. 요약 숫자만으로 패킷 원문을 추정하지 않는다.

### P02. 최소 공통 입력 묶음

| 입력 ID | 내용 | 출처·용도 |
|---|---|---|
| S0 | 기존 고정 BOSS 1회와 같은 완료 상태에서 이어지는 탐험·정상 치료 | `credit_set_budget_research.json`의 artifact 경로·SHA 대조. 65/97 등 과거 값은 입력 일치할 때만 참조 |
| S1 | 결과 확인 → 다음 출정 → 30초 진행 → 정산 → 결과 확인 | A의 감사 캡슐 보관과 교체·다음 저장 비용 노출 |
| S2 | 보관 참조 0/12/20/100, 실제 허용 범위의 캐릭터·장비·영수증 증가 | 12개·100개는 선행 역전 반례 재사용. 합성 fixture임을 표기 |
| S3 | 한 분대와 현재 제품에서 허용되는 최대 동시 분대 | 같은 계정의 다른 작업·영수증까지 최종 바이트에 포함 |
| S4 | SCOUT/PROMOTE/RETIRE 각각 최초·중복·실패, HEAL 대조군 | B의 대상과 비대상 분리 |
| S5 | 자동 진행, 수동 전환, 마지막 전투 ACK, 새 공유 보스 경로 | 실제 branch 실행 증거 확보. ‘BOSS’ 명칭만으로 공유 보스 커버리지 인정 금지 |
| S6 | 전송 꺼짐/켜짐/실패, 보관 만료 직전·경계·직후 | A·C·D·E의 미뤄진 비용과 수명 검증 |

처음부터 전체 조합을 곱하지 않는다. S0/S1의 가장 작은 경제성 사례 → 경계 입력 → 성장/다분대 대표 입력 순이다. 실제 게임 진행은 기존 캡처를 재사용하고, 저장 경제성용 after-image 재적용은 ‘게임 플레이 재실행’과 명확히 구분한다.

### P03. 시간·RNG·식별자 오염 방지

baseline과 후보의 게임용 RNG, 시작 계정, jobId, 콘텐츠 버전, 공개 명령·논리 시각을 동일하게 둔다. 저장용 GUID 소비량 변화가 다음 탐험 RNG/ID에 들어가지 않게 기존 `--resume-baseline`의 공통 시작 입력을 사용한다. 테스트를 위해 제품 RNG를 변경하지 않는다.

물리 prefix처럼 바뀌어도 되는 저장 식별자는 명시적인 대응표로 참조 그래프를 비교한다. 업무 ID·보상 영수증·삭제 대상 ID는 광범위한 정규식으로 지우지 않는다. 감사 ID가 다른 경우 원본 기록을 보존하고 같은 원인 업무와 내용에 연결한 비교표를 만든다.

### P04. 측정 이벤트와 보고 형식

각 I/O 이벤트에는 `attemptId, phase, reason, user/instance scope, monotonicTime, method, group, keyCount, valueBytes[], modeledCredits, returnCode, ackKeys, retryIndex, durationMs, submitted`를 기록한다. 공개 보고서에는 계정 원문·토큰을 넣지 않는다.

같은 누적 dump의 재수집을 신규 비용으로 합산하지 않는다. List 페이지와 Batch 키별 비용, spill/삭제/이관/실패 시도까지 빠짐없이 집계한다. 계측은 메모리·로컬 출력이며 계측 자체 때문에 DB SET을 추가하지 않는다.

## 5. 후보 A — 결과 확인의 감사 캡슐

### A의 제한된 설계

최초 실험은 `AUTO_SETTLEMENT_ACK`에 한정한다. **최종 저장 participant가 PendingJobs 한 물리 값인 경우**에만 캡슐 확정을 검토한다. 앞선 미저장 수동 탐험 등 `IncludeBufferedExploration()`가 추가한 도메인이 있으면 단일 키로 축소하지 않는다. 결제·운영자 영수증이 있으면 기존 원자 저장 보장을 유지한다.

형식 이름은 시제품 명칭 `PENDING_WITH_AUDIT_V1`로 두며 현재 등록 형식이라고 주장하지 않는다. 논리 PendingJobs JSON은 그대로이고 물리 포장만 다음 정보를 보관한다: 형식/버전, 소유 계정·루트 바인딩, 기존 코덱 원문, 선택적인 감사 원문 한 건. 기존 감사의 eventId·시간·사유·domains·changes·coverage·status를 누락하지 않는다.

활성 캡슐은 한 건, 감사 원문 상한은 첫 시제품에서 4,000B로 제한한다. 상한을 넘으면 기존 외부 감사 경로를 사용한다. wrapper 전체는 기존 저장 크기 한도와 최종 압축을 다시 적용한다. `4,000 + wrapper`가 1크레딧이라고 계산하지 않는다.

**쓰기 경로 전체가 포장을 보존해야 한다.** 이후의 STEP, 정산, 다른 lifecycle, 퇴장, bootstrap/migration이 캡슐을 모른 채 순수 PendingJobs를 덮어쓰면 안 된다. 적용 업무를 ACK 하나로 제한하는 것과 호환 reader/writer를 ACK에서만 구현하는 것은 다르다.

### A의 확정·보관 순서

1. 확정된 기존 물리 값/세대와 논리 변경을 같은 계정 작업 직렬화 안에서 확보한다.
2. 기존 캡슐을 유지할 수 있으면 그대로 운반한다. 교체·외부화가 필요하면 **이미 확정된** 기존 감사 원문을 같은 `opsjournal:<eventId>` 키에 먼저 보관한다.
3. 분리 보관의 성공·키/내용 대응이 확인되기 전에는 기존 캡슐을 제거하지 않는다. 이 단계가 불확실하면 안정 상태를 유지하고 실패 처리한다. 새 이벤트의 성공 기록을 선행 공개하지 않는다.
4. 최종 상태+새 캡슐을 한 키로 제출한다. 모든 선택 데이터가 한 값이라는 계약을 확인했을 때만 단일 키 경로를 사용한다.
5. 실제 ACK와 저장 세대를 확인한 뒤에만 메모리의 확정 원문·dirty·캐시를 전진시킨다. 응답 유실은 기존 불확실 저장 차단으로 처리한다.
6. 감사 조회는 확정 캡슐과 기존 외부 감사의 합집합이다. `(profileCode,eventId)`로 같은 내용의 중복만 제거하고, 같은 ID의 다른 내용은 오류다.

외부 전송 성공 후에도 오래된 reader가 가진 캡슐로 감사 키를 재생성하는 경쟁을 시험한다. 온라인 계정은 기존 작업 직렬화 또는 정확한 세대 대조로 캡슐 이전과 배출을 조정한다. 새 계정 lease는 만들지 않는다. 영구 증거가 다른 곳에 확정돼 있지 않으면 삭제할 수 없다.

### A 경제성 사례 — 어댑터 구현 전에 실행

| ID | 입력·행동 | 기대값 |
|---|---|---|
| A-E01 | S0의 ACK PendingJobs + 실제 감사 원문을 포장 | 원문 왕복 동일. 최종 바이트·SET 표시. 이 시점 값만으로 채택 금지 |
| A-E02 | S1 연속 2사이클, 이어 20회 저장 경계 경제성 재생 | 감사 캡슐 분리·다음 출정·정산의 Transact 배수·마지막 의무 포함 순절감 |
| A-E03 | S2/S3, 최종 3,999/4,000/4,001 및 7,999/8,000/8,001B | 구간 경계와 성장 역전 검출. 패딩은 경계 시험이지 평균 플레이가 아님 |
| A-E04 | 감사 전송 영구 꺼짐, 다음 업무 없음, 다음 업무가 다중 키인 경우 | 감사 1건이 확정 저장에 남음. 즉시 분리/자연 교체 양쪽의 잔여 비용 계산 |

`C_A`에는 캡슐이 추가된 이후 모든 PendingJobs 재저장의 증가분, 분리 보관, 추가 조회·삭제, 최초 원본 보관, 끝에 남은 캡슐의 처리 비용을 포함한다. 미래 크기 예측을 ‘안전하다’고 가정하지 않는다. 비용 역전을 막는다면 다음 **확정 쓰기 전에** 기존 캡슐을 보존하며 외부화하는 규칙과 그 비용도 검증한다.

### A 보호 사례 — G1 통과 후

| ID | 주입·절차 | 반드시 확인할 결과 |
|---|---|---|
| A-S01 | 정상 ACK 후 같은 ID/다른 요청 ID로 반복 ACK | job 제거 1회, 보상 추가 0, 감사 논리 이벤트 추가 0, 불필요 SET 0 |
| A-S02 | 이전 감사 분리 쓰기 거절 | 이전 owner/캡슐 유지. 새로운 성공 응답·새 캡슐 게시 없음 |
| A-S03 | 분리 보관 성공 후 owner 제출 전 중단 | 외부/캡슐 중복은 내용 동일, 조회 1건. 안전하게 재개 |
| A-S04 | 새 owner 미저장+timeout / 저장됨+ACK 유실 각각 | 둘을 추측하지 않음. 추가 쓰기 차단, cold 복원으로 old 또는 new 완전 상태 판별 |
| A-S05 | ACK 키 누락·다른 키·중복 키·예외 | 거짓 성공 불인정. 세대/캐시 미확정, 확정 근거 삭제 없음 |
| A-S06 | 다른 분대 STEP·수동 탐험 dirty 후 ACK·퇴장 | 선행 미저장 탐험이 함께 확정. 추가 participant에서 단일 키 우회 없음 |
| A-S07 | STEP/정산/설정/치료/퇴장이 기존 캡슐을 가진 PendingJobs 갱신 | 캡슐 유실 0. 외부화가 있으면 그 원문·비용 확인 |
| A-S08 | 확정 캡슐/외부 감사 조회 중 이전·배출 경쟁 | 누락된 완전 조회를 반환하지 않음. 반복 보관 루프와 무제한 추가 SET 없음 |
| A-S09 | 새 wrapper·캡슐 손상, 다른 소유자·이벤트 충돌 | 로드 차단. 옛 독립 키·빈 값으로 복구하지 않음 |
| A-S10 | writer off, 구 형식 로그인, 새 형식 로그인, 마이그레이션 실패 | reader 계속 동작. 원본 보관 전 전환 없음. writer off가 캡슐 삭제를 유발하지 않음 |

A의 구현 경계는 account layout/coordinator + 감사 저장/조회 + bootstrap/복구의 물리 포장 처리다. 콘텐츠 도메인마다 wrapper를 해석하게 만들지 않는다. 위 범위를 넘는 독립 계정 저장 시스템이 필요하면 C 수준 변경으로 분류해 A의 작은 변경인 것처럼 보고하지 않는다.

## 6. 후보 B — lifecycle 사실 처리의 같은 UoW 통합

### 구현 가설

현 `StageLifecycle()` 대상은 `SCOUT`, `PROMOTE`, `RETIRE`다. 일반 HEAL은 사실을 만들지 않는다. 자동 정산에 이미 있는 `PrepareDrain()` 패턴을 재사용한다.

UoW 시작 시 기존 participants에 QuestProgress·AchievementProgress·GameplayFactOutbox를 포함한다. 원래 도메인 변경 → `StageLifecycle()` → `PrepareDrain(unit)` → 최종 Commit 순서로 실행하고, 성공 후 별도 Drain이 쓰기를 중복 수행하지 않게 한다. Store가 변경한 도메인만 확정한다. 미적용 fact는 기존처럼 outbox에 남겨 재시도할 수 있어야 한다.

감사 저장을 줄이려고 기존 감사 내용을 삭제하지 않는다. source claim과 fact 반영의 사유·업무 ID·관련 도메인·재화 변화는 확정 기록에 남겨야 한다. 기존 두 물리 transaction 기록을 한 transaction의 하위 논리 기록으로 묶을 경우 그 매핑을 명시하고 외부 조회·분석의 해석을 함께 검사한다. 기존 개별 기록 보존이 필수이면 그 추가 비용을 포함한다.

| ID | 사례 | 기대값 |
|---|---|---|
| B-E01 | SCOUT/PROMOTE/RETIRE 완료 각각 baseline 대비 | 실제 최종 키·바이트·감사 포함 순절감. 호출 2→1만으로 이득 판정 금지 |
| B-E02 | HEAL 및 같은 업무의 무변경 완료 대조군 | HEAL 절감 주장 없음. 추가 facts·추가 저장 없음 |
| B-S01 | 최초 완료와 즉시 중복·재접속 후 중복 | 보상·대원·성장·업적 적용 1회, receipt 정확 |
| B-S02 | fact stage 실패, PrepareDrain 예외, 필수 participant 누락 | source 변경을 포함한 전체 UoW rollback, 성공 응답 없음 |
| B-S03 | 최종 Transact 거절 / 저장됨+응답 유실 | 완전 old/new 상태만 존재. 불확실 상태의 후속 명령 차단 |
| B-S04 | 기존 pending fact가 이미 있는 계정, 동일 시각 fact들 | 기존 정렬·중복 방지 유지. 처리 실패 fact 임의 삭제 없음 |
| B-S05 | 날짜/주간 경계, 기존 receipt 256개 경계와 초과 | 출석·리셋·영수증 수명 계약 유지. 원래 소스 업무의 중복 방지 근거도 확인 |
| B-S06 | 은퇴 장비·분대·교관 링크, 승급 선택·overflow, 즉시 영입 비용 | 관련 원본 경로와 결과 동일. 필요한 추가 입력만 선택 검사 |

B는 별도 독립 실험으로 먼저 판단한다. A 실패 여부와 무관하게 진행 가능하다. A와 B를 함께 쓰는 최종 검증은 두 후보가 각각 G1/G2를 통과한 후 변경 경계의 교차 사례만 수행한다.

## 7. 후보 C — 불변 전체 본문 + 확정 루트

### 진입 조건

A/B 적용 가설을 반영한 예산표에서도 목표 간격이 남고, C의 작은 표현 모델이 G1-C를 통과할 때만 저장 어댑터 시제품을 만든다. API 원자성·호환 쓰기 경로가 미확인인 상태에서 제품 루트를 교체하지 않는다.

### 시제품 명세

루트에는 schema/version, 소유 계정, 단조 commit sequence, **모든 논리 도메인의 현재 위치**, PendingJobs 등 검증된 소형 inline 값, 제한된 감사 캡슐을 둔다. 위치는 검증된 기존 물리 anchor 또는 해당 업무가 생성한 불변 전체 본문이다. root/body의 세대·도메인 집합·바이트·신원을 검증한다.

업무에서 바뀐 도메인의 **완전한 값**들을 한 불변 본문에 묶는다. 공유 본문 중 한 도메인만 교체돼도 다른 도메인이 참조 중이면 그 본문을 삭제하지 않는다. 참조 수를 맞추기 위해 매번 큰 전체 계정을 다시 저장하지 않는다.

순서는 ‘이전 감사 필요 시 안전 분리 → 새 불변 본문 준비·확인 → 루트 확정 → 정확한 ACK 후 메모리 확정 → 더 이상 필요한 참조가 없는 이전 본문 정리’다. 루트 전에 만들어진 새 본문은 확정 계정 상태가 아니다.

### 반드시 해결할 결제·운영자 경로

**‘결제·운영자 코드는 그대로’가 ‘루트 이관 후에도 옛 계정 키를 직접 갱신’이라는 뜻이 되면 안 된다.** 그것은 서로 다른 두 권위 상태를 만드는 오류다.

이관된 계정의 결제·운영 조치는 최신 루트 상태를 사용하고, 새 불변 본문을 준비한 뒤 **루트 + 영구 결제/운영 영수증을 같은 native Transact로 확정**해야 한다. 이 경로의 2배 비용과 기존 보장 유지 검증을 C 전체 비용에 포함한다. 계정 직접 쓰기 우회 경로를 하나라도 연결하지 못하면 C는 `BLOCKED_INTEGRATION`이며 제품 채택 불가다.

| ID | 검사 | 기대값 |
|---|---|---|
| C-E01 | S0의 기존 계정 저장 경계와 같은 입력 | 과거 81→65를 새 결과로 재사용하지 않고 새 캡슐·root·본문 비용 재계산 |
| C-E02 | S2/S3, 최소 20개 저장 업무 경계와 종료 의무 | root 증가·본문 교체·삭제/조회·감사 spill 포함 G1-C 충족 |
| C-E03 | 최초 이관 비용과 정상 반복 순절감 | `ceil(추가 이관 SET / 사이클 순절감)` 손익분기. 순절감≤0이면 미채택 |
| C-S01 | 다중 본문 중 일부만 저장 성공 | root 미게시. old 계정 유지. 새 본문만 미게시 정리 대상으로 추적 |
| C-S02 | root 제출 전 중단 / root 저장됨+ACK 유실 | old/new 완전 상태로 cold 복원. 후속 오래된 메모리 쓰기 차단 |
| C-S03 | root에 명시된 본문 누락·변조·다른 사용자·잘못된 domain | fail-closed. 과거 root/빈 domain fallback 없음 |
| C-S04 | 원본 백업 실패·일부 성공·root 첫 게시 실패 | 원본 보존, 불완전 전환 금지. 해당 비용 누락 없음 |
| C-S05 | 구매·운영 회수 후 다른 콘텐츠 저장·cold 재접속 | 최신 금액·장비·영수증이 같은 root로 유지. legacy 직접 덮어쓰기 0 |
| C-S06 | 여러 도메인이 같은 본문 공유, 한 도메인만 교체 | 남은 참조·백업·정산 기록·현재 읽기가 요구하는 본문 삭제 금지 |
| C-S07 | root 순서 역전 요청, 같은 업무 재시도, 정리 실패 | 구 root 회귀 없음. 중복 지급 없음. 정리 실패만으로 확정 업무 재실행 없음 |
| C-S08 | cold 운영 조회·원본 복구·writer off | 모든 reader가 같은 권위 상태를 읽음. writer off 후 root 형식 유지 |

root를 읽은 뒤 body를 읽는 두 단계 지연은 실제 native cold 검사에 포함한다. 기존 body를 즉시 삭제해 동시 운영 조회를 깨뜨리지 않도록 reader pin 또는 세대 재확인 정책을 정하고, 그 조회·정리 비용도 산출한다. 나이만 보고 삭제하는 신규 GC는 만들지 않는다.

## 8. 후보 D — 독립 복원 가능한 공통 기록 블록

### 이전 실패와 반드시 달라야 하는 점

기존 전체 저널 공유는 오래된 상태·사전까지 보관하고 복원해 보관량·cold 시간이 커졌다. D는 **저널 체인 전체를 완료 상세의 필수 입력으로 만들지 않는다.** 완료 때 줄인 만큼 진행 중 작은 키가 늘어나는 기존 분리안도 반복하지 않는다.

시제품은 기존 한 번의 진행 저장 값 안에 ‘정확한 진행 복구 섹션’과 ‘독립 해독 가능한 완료 공통 블록 섹션’을 함께 담는 표현부터 검토한다. 블록은 해당 기록의 완전한 값이고, 상호 의존하지 않는 형식·사전 경계를 가진다. 읽을 때 어떤 byte/section이 필요하든 실제 DB는 저장 값 전체를 반환할 수 있으므로 부분 읽기 과금 할인은 가정하지 않는다.

완료에 남길 graph/frozen snapshot/전투 결과/trace/report의 필드 대응표를 작성한다. 누락·재계산·확률 재추첨은 금지한다. ACK 후 필요한 body의 소유권이 완료 보관으로 확정 이전되기 전에는 진행 정리로 지우지 않는다. 공유 때문에 남는 불필요 진행 바이트도 보관량에 포함한다.

| ID | 검사 | 기대값 |
|---|---|---|
| D-E01 | S0의 출발·각 checkpoint·마지막 전투·완료 | 새 참조·독립 사전·wrapper를 포함한 전체 크레딧 계산 |
| D-E02 | part 8개 도달·초과 직전, 성장 기록·다분대 | 재정리·외부화의 비용과 원본 한도 유지 |
| D-E03 | 완료 cold 조회·7일 만료 경계까지 | 현재 독립 상세의 Tag 방식과 비교. 보관량 증가 없이 G1-D 충족 |
| D-S01 | 매 checkpoint 메모리 폐기 후 복원 | 동일 상태·RNG·기록. 추가 전투/드롭 실행 0 |
| D-S02 | 완료 참조 저장 실패·정산 root ACK 유실·중복 ACK | 보상과 archive 소유권 어긋남 없음. 필요한 모든 body 보존 |
| D-S03 | 블록 누락·중복·재정렬·바이트 경계 손상·다른 job | 부분 복원·기본값 대체 없음. 오류 분류·후속 쓰기 차단 |
| D-S04 | 진행 정리·완료 만료·조회 동시, 삭제 일부 실패 | 마지막 참조 전 삭제 금지, manifest 재시도 가능 |
| D-S05 | legacy/journal/신형 writer off와 cold 상세 | 기존 상세 공개 값 동일, reader 전방 배포·후방 읽기 유지 |

독립 상세 수준의 지연과 보관량을 못 맞추면 이번 D는 미채택한다. 손실 압축, 기록 생략, 캐시만 빠른 측정을 대안으로 삼지 않는다. 전체 공유 decoder의 과거 유효 결과는 비교 참고이며 D의 성공이 아니다.

## 9. 보조 E — 관측 샘플 전송 확인

먼저 실제 `Configuration().enabled`와 샘플 바이트·재전송 빈도를 읽기 전용으로 확인한다. Analytics의 15초 HTTP 전송을 DB SET으로 계산하지 않는다.

| ID | 검사 | 판정 |
|---|---|---|
| E-E01 | 현재 큰 샘플 재저장 vs 작은 수신 확인 레코드 | 추가 Get/List/Delete·보관 비용 포함 순절감 때만 진행 |
| E-S01 | 전송 꺼짐, HTTP 실패, 수신 성공+ACK 유실 | 원본 관측·재시도·기존 보관 유지. 확인을 추측하지 않음 |
| E-S02 | 중복 수신, 확인 레코드 손상·만료, 두 소비자 경쟁 | sampleId 중복 제어, 누락 없는 조회. 재전송 폭증 없음 |

E는 진단 정보의 별도 경로다. 감사·결제 영수증과 혼동하지 않는다. 기본 전송 비활성이거나 비용 비중이 작으면 `DEFERRED_LOW_IMPACT`로 닫고 주 후보에 집중한다.

## 10. 공통 실패 주입 장치와 보안 기대값

시제품 저장 포트는 다음 반환을 키·호출 번호별로 제어한다: 미제출 거절, 명시적 미저장, 일부 키 성공, 저장 성공 후 응답 유실, 예외, 잘못된 성공 키, 읽기 누락·손상, `1000005 ResourceExhausted`.

이 장치는 native I/O 결과만 대체한다. UoW, 실제 코덱·layout·receipt 검사·업무 로직을 성공 stub으로 바꾸지 않는다. snapshot 이후 메모리를 버리고 **실제 포트의 durable records**로 bootstrap/cold reader를 호출한다.

검증 불변식은 다음과 같다.

- 성공 응답이면 상태·필수 영수증·감사의 필요한 확정 근거가 모두 존재한다. 감사 물리 위치는 달라도 누가/무엇/얼마/원인 업무 정보는 보존된다.
- 실패 또는 불확실 결과가 성공으로 변하지 않는다. 새 immutable body가 있다고 보상 확정으로 해석하지 않는다.
- 같은 원인 업무는 최대 한 번 효과를 낸다. 동일 request ID의 다른 payload·다른 jobId·다른 owner·미래 version 요청은 기존 권한·순서 정책에 따라 거부한다.
- stale RPC, 마지막 ACK 재전송, 재접속, 수동 인계에서 보상·아이템·RNG·전투 시계가 증가하지 않는다.
- 정상 퇴장 저장을 수행하며, 저장 중 새 세대가 생기면 그 세대를 잘못 clean으로 만들지 않는다.
- `ResourceExhausted` 이후 하위/상위 계층의 무의미한 즉시 재시도를 만들지 않는다. 기존 제한된 오류 처리와 불확실 결과 차단을 유지한다.

MSW 내부 복제·서버 네트워크 분할을 새로 구현하거나 강제 재현하는 것이 이 목록의 목적은 아니다. 우리 코드가 API 결과를 잘못 처리하지 않는지를 검사한다.

## 11. 기존 성공 재사용과 검사 선택

### 11.1 사례별 fingerprint

선택 단위는 `file + Class.test_method + args + fixture + backend`다. producer/도구/CSV/입력/플래그의 해시를 연결한다. 상속된 unittest와 setupClass의 내부 실행, subprocess까지 확인해 파일 수준 실행의 숨은 중복을 피한다.

| 상태 | 의미 |
|---|---|
| `PASS_REUSED` | 해당 계약·입력에 영향 변화 없고 충분한 기존 성공 근거가 있음 |
| `PASS_REUSED_HISTORY` | 과거 성공은 있으나 현재 입력 동등성은 불완전. 현재 안전 게이트의 대체 근거로 과장하지 않음 |
| `NOT_RUN` / `PENDING` | 미실행 / 다음 선택 대상 |
| `PASS_NEW` | 새 실행에서 실제 테스트 개수>0, exit 0, 필수 assertion 충족 |
| `FAIL_OPEN` | 재현된 실패. 원인 분류·최소 수정 후 같은 사례 재확인 |
| `NEEDS_RECHECK` | 이번 변경이 특정 성공 계약에 영향을 줬다는 근거가 있음 |
| `BLOCKED_*` | 입력·환경·권한·도구 차단. 성공도 제품 결함 확정도 아님 |
| `REJECTED_*` / `DEFERRED_*` | 후보 판정. 테스트 PASS와 별개 |

**새 후보는 기존 성공 이름만 빌려 안전 통과로 처리할 수 없다.** 형식·writer·reader가 바뀐 관련 사례만 새 입력으로 재검사하고, 무관한 파일은 그대로 재사용한다. 공통 UoW/loader 변경 시 영향받는 사례를 명시하지 못하면 신규 안전 주장도 보류한다.

### 11.2 기존 선택자 예시 — 전부 실행하라는 목록이 아님

| 변경 경계 | 기존 파일 / 선택 사례 |
|---|---|
| layout 확정·불확실 ACK | `tools/msw/tests/storage/account_layout_lifecycle_regression.py` / `AccountLayoutLifecycleRegression.test_atomic_timeout_keeps_shadow_unconfirmed_and_blocks_further_saves` |
| 비선택 dirty 보존 | 같은 파일 / `AccountLayoutLifecycleRegression.test_selected_resources_never_save_unselected_dirty_core` |
| 다른 업무의 탐험 확정 | `tools/msw/tests/storage/exploration_buffered_checkpoint_regression.py` / `BufferedExplorationRegression.test_unrelated_business_commit_includes_buffered_exploration` |
| 탐험 owner ACK 유실 | 같은 파일 / `BufferedExplorationRegression.test_lost_owner_ack_keeps_recovery_bodies_and_blocks_further_writes` |
| 원본 은퇴 실패·재시도 | `tools/msw/tests/lifecycle/retirement_claim_retry_regression.py` / `RetirementClaimRetryRegression.test_first_claim_save_failure_restores_six_domains_then_retries_once` |
| archive 교체 실패 | `tools/msw/tests/storage/tagged_archive_read_regression.py` / `TaggedArchiveReadRegression.test_failed_replacement_keeps_confirmed_archive_until_successful_retry` |
| journal 재정리 경계 | `tools/msw/tests/storage/exploration_journal_checkpoint_regression.py` / `JournalRegression.test_bounded_chain_rebases_and_old_heads_survive_failed_preparation` |

소스에 존재하는 선택자를 확인한 것이지 이 작성에서 실행한 것은 아니다. B에서 participant가 늘면 기존 테스트 이름의 ‘six’가 새 rollback 요구의 전부는 아니다. 신규 사례에서는 실제 전체 participants를 비교한다.

`credit_connected_settlement_regression.py`는 `setUpClass()`에서 probe를 실행하므로 같은 입력의 여러 메서드를 각각 호출하면 비싼 준비가 반복된다. 결과를 한 번 캡처한 뒤 필요한 assertion만 독립 실행하는 격리 준비 방식을 사용하거나, 그 경계가 꼭 필요할 때 최소 선택자로 한 번만 실행한다. 과거 `appliedOps` 차이를 지우는 assertion 완화는 금지한다.

## 12. 실행 명령과 신규 도구의 계약

### 12.1 현재 존재하는 명령

아래는 **향후 실행용**이며 이 계획 작성에서는 실행하지 않았다. PowerShell 5.1에서 `&&`를 쓰지 않는다. 경로 변수는 P01에서 생성·해시 검증한 실제 값을 사용한다.

```powershell
# 고정본이 이미 있고 기준 캡처 재사용이 불가능할 때만 1회.
# $FrozenRoot: P01의 고정 소스 절대 경로
# $CaptureOut: 아직 존재하지 않는 독립 출력 디렉터리
python -B tools/msw/probes/credit_storage_prototype_capture.py `
  --root "$FrozenRoot" --output-dir "$CaptureOut" `
  --continuation-runs 1 --checkpoint-interval-seconds 30 `
  --checkpoint-timer-age-seconds 0
```

같은 준비값에서 후속 탐험을 비교할 때만 `--resume-baseline <실제 입력 파일>`을 사용한다. 과거 도구에 없는 `--candidate`, `--seed`, `--case-id`를 붙이지 않는다. 기본 호스트 시계가 정상 UI의 전체 시간이라는 의미는 아니다. baseline 재현 숫자를 맞추려고 `--step-wait-ms`로 게임 대기를 늘리지 않는다.

```powershell
# 실제 변경 영향이 기록된 선택 사례 한 개의 실행 예시.
# 격리 소스 루트에서 실행하고 stdout/stderr 및 exit code를 사례 기록에 저장한다.
python -B tools/msw/tests/storage/account_layout_lifecycle_regression.py `
  AccountLayoutLifecycleRegression.test_atomic_timeout_keeps_shadow_unconfirmed_and_blocks_further_saves
```

현재 증분 runner의 인터페이스는 다음과 같다. `$RunnerState`는 **그 runner 전용 스키마로 준비된 파일**이다. §17의 실험 상태 JSON을 그대로 넣지 않는다. 새 runner 상태는 기존 `incremental_review.cjs`의 계약을 확인해 준비하고, 기존 공용 상태는 수정하지 않는다.

```powershell
node tools/msw/tests/run_architecture_review.cjs `
  --file tools/msw/tests/storage/account_layout_lifecycle_regression.py `
  --case AccountLayoutLifecycleRegression.test_atomic_timeout_keeps_shadow_unconfirmed_and_blocks_further_saves `
  --state "$RunnerState"
```

`credit_storage_layout_prototype.py`의 무인수 후보 비교 main은 이미 탈락한 여러 계정·기록 변형까지 일괄 실행한다. **그 main을 그대로 다시 돌리지 않는다.** 필요한 codec·after-image 함수만 격리 선택 runner에서 재사용한다.

### 12.2 아직 없는 시제품 runner

경제성·실패 주입의 새 ID를 기존 테스트가 이미 지원한다고 주장하지 않는다. 최초 실행자가 임시 폴더에 `set_experiment_case.py`를 작성한다. 다음은 **새로 구현해야 할 인터페이스 명세**다.

`--source-root`, `--input-manifest`, `--candidate A|B|C|D|E`, `--case <이 문서의 단일 ID>`, `--output <새 파일>`을 필수 인자로 받는다. 후보 하나·사례 하나만 실행하며 입력/producer 해시 불일치, 미정의 ID, 기존 출력 덮어쓰기를 거절한다.

출력은 입력 지문, 실제 assertions 개수, 실제 I/O, 논리 차이, 비용 그룹별 값, 종료 의무, 실패 원인, 실행 시간, exit code를 포함한다. 테스트가 없는 setup 오류를 PASS로 처리하지 않는다. 임시 runner를 재발 방지 도구로 승격할 때만 승인 범위의 `tools/msw/probes/` 또는 `tools/msw/tests/`에 옮긴다.

## 13. Native API·UI·분당 측정 게이트

### N01. 원자성·형식의 작은 native 확인

G1/G2를 통과한 후보에만 시행한다. 연결된 Maker 도구와 독립 시험 계정/저장소를 먼저 확인한다. 프로젝트의 MSW 공식 workflow와 현재 API 서명을 따른다. 격리 prefix에 작은 값·4KB 경계 값·후보 wrapper를 저장→읽기→삭제하고 정확한 키/내용/반환을 확인한다.

단일 키 저장 성공이 다중 키 원자성까지 입증하지 않는다. 저장 응답 유실·부분 실패는 호스트 주입의 증거로 분리한다. 실제 서비스에 오류를 유발하지 않는다. 실행 후 시험 키만, 정확한 소유 확인을 거쳐 정리한다. 상태 복사본 전체를 지우는 명령은 금지한다.

### N02. 정상 UI의 전 구간 측정

baseline이 같은 입력·환경의 유효 기록으로 존재하면 재사용한다. 없으면 정상 UI에서 기준 구간을 한 번 확보한다. 출정 시작 → 진행 → 전투·보스 → 정산 → 확인 → 다음 출정까지 이어서 측정한다. 사용 가능한 배속·건너뛰기만 사용하며 live에 연결되지 않은 기록용 4배속을 사냥 4배속으로 계산하지 않는다.

Maker 화면 진입은 실제 등록된 `Navigate` 경로로 한다. 화면 전환 완료·소유권 로그 확인 후 다음 조작을 한다. 내부 메서드로 재생·RPC·계정 준비를 건너뛴 실험은 별도 성능 probe로 표시하고 최속 정상 플레이 판정에서 제외한다.

각 비교 arm은 **완전한 사이클 5개 이상 및 연속 관측 10분 이상**을 기본 측정 구간으로 삼는다. 이것은 테스트 규격이지 작업 소요시간 약속이 아니다. 정상 이용 가능한 자원이 부족하면 자원을 임의 증식하지 않고 부족한 커버리지를 기록한다. 실제 관측된 출정 간격·동시 분대·사용자 수를 남긴다.

같은 정상 행동 trace를 비교하되 native 시간 차이를 강제로 같게 만들지 않는다. 저장이 빨라지면 더 빠른 반복으로 SET/분이 다시 올라갈 수도 있으므로, **사이클당 절감과 실제 처리량 증가를 동시에 측정**한다. artificial wait와 전투 재생 생략은 금지한다.

### N03. 구간별 결과

반복 사냥, 최초 로그인, 재접속, 완료 상세 조회, 치료/성장, 만료 정리, 월드 관측·운영 작업을 분리 집계하고 같은 시간대의 전체 비용도 계산한다. 상시 사냥 표본과 대부분 대기하는 사용자 표본을 섞어 집중 사냥 비용을 숨기지 않는다.

각 arm에서 30초 실제 checkpoint 시도·성공 시각, 최대 미확정 진행 나이, 명령 응답/저장/cold 지연, 크레딧 잔량을 남긴다. 원래 30초 주기를 유지해도 추가 저장 지연 때문에 미확정 구간이 커지면 G3 실패 후보로 본다.

### N04. 접근 불가·관측 한계 처리

MCP 전달 성공이나 빌드 Error 0만으로 게임 성공을 주장하지 않는다. 같은 실행의 build/runtime 로그와 실제 값이 필요하다. 플랫폼 과금 카운터를 읽을 수 없으면 `HOST_MODEL_PASS / NATIVE_BILLING_NOT_MEASURED`로 남긴다. Maker I/O를 실제 호출한 것과 과금 카운터를 확인한 것은 서로 다른 증거다.

불완전한 native 구간에서 외삽한 사용량은 예측치다. 한도 충족은 측정한 사용자·계정·동시 분대·콘텐츠 범위에만 선언한다. 장기 성장·대규모 동시 접속까지 자동으로 일반화하지 않는다.

## 14. 실패가 나오면 다음 순서로 처리

1. 방금 실행한 ID와 입력 지문, 제출 여부, 실제 테스트 개수, 첫 실패를 상태에 즉시 기록한다. 원본 로그는 보존한다.
2. `PRODUCT_DEFECT`, `PROTOTYPE_DEFECT`, `HARNESS_CONTRACT`, `ECONOMIC_REGRESSION`, `INPUT_DRIFT`, `ENV/TOOL_BLOCK` 중 하나로 근거와 함께 분류한다.
3. 논리 차이가 있으면 최초 다른 경계·필드·업무 ID를 좁힌다. 크레딧 차이는 최초 추가된 키/4KB 구간/Transact/재시도 이벤트로 좁힌다.
4. 수정이 승인된 격리 범위에 있으면 최소 수정 후 동일 ID만 재실행한다. 기존 성공 중 실제 의존성이 변한 사례만 `NEEDS_RECHECK`로 연다.
5. 경제성 실패는 원인을 해소한 설계 차이 하나가 있을 때만 한 번 재설계한다. 같은 후보의 압축 파라미터·묶음을 끝없이 탐색하지 않는다. 해소할 차이가 없으면 미채택 판정으로 완결한다.
6. 도구 보안 판정 차단이면 `submitted=false`, exit/test count는 `null`이다. 래퍼·다른 셸·인코딩으로 같은 차단 명령을 우회하지 않는다. 실제 원인이 해소된 뒤 exact ID만 명시 재개한다.

중간 피드백은 ‘무엇이 얼마 줄었는지 / 어떤 조건에서 역전됐는지 / 다음 독립 항목’을 짧게 알린다. 매 사례마다 승인을 요구하지 않지만, 격리 범위를 넘는 제품 변경이나 실계정 실행을 묵시적으로 확대하지 않는다.

## 15. 최종 조합·채택과 중단

최종 비교 대상은 baseline과 **실제로 살아남은 후보 조합 하나**다. A/B/C/D 개별 예상치를 산술 합산하지 않는다. A가 C에 흡수되면 같은 감사 절감을 두 번 세지 않는다. 두 조합을 병렬 비교할 필요가 생기면 무엇을 결정하려는지 먼저 문서에 남긴다.

안전한 종료는 다음 중 하나다.

- `VALIDATED_CANDIDATE`: 모델·해당 안전/성능 검사 통과. 제품 미반영 상태와 native 측정 범위를 명시한다.
- `ADOPTED_LOCAL`: 별도 구현 지시에 따라 제품 반영과 영향 검사까지 완료. 게시·배포 여부는 별개다.
- `REJECTED_ECONOMICS/PERFORMANCE/SAFETY/COMPLEXITY`: 반례·근거·재개 조건을 남기고 후보 종료.
- `BLOCKED_ENV/CONCURRENT_EDIT/CONTRACT`: 현재 접근·입력·API 근거가 부족한 단계만 남김. 성공이나 경제성 실패로 바꾸지 않는다.
- `BUDGET_GOAL_UNMET`: 유효한 부분 절감은 있으나 전체 분당 목표를 충족하지 못함. 추가 대기나 안전 기준 완화로 닫지 않는다.

제품 반영 승인을 받으면 reader 우선 → 정확한 격리 입력 → writer 기본 off → 검증된 대상의 제한적 활성화 순서로 진행한다. 이전 서버의 미지원 reader가 접근할 가능성을 확인한다. writer off만으로 구 코드 전체 배포 롤백이 안전해지는 것은 아니다. 이미 저장된 새 형식 reader는 유지한다.

변경한 구현에 따라 Architecture_Guide, DB_Table_Spec, 필요한 상태·기획 문서의 해당 서술만 최신화한다. 기획 의미·보관 정책 변경은 이 최적화의 승인 범위가 아니다. 선행 요약에는 실제 채택값/미채택 이유만 추가하고 과거 결과는 고치지 않는다.

## 16. 결과물과 재현 기록

전체 임시 소스·캡처·로그·중간 패킷은 P01의 시스템 임시 폴더에 둔다. 선별된 최종 결과와 재개 상태만 다음 연구 전용 위치에 둔다.

`Docs/Operations/ReviewEvidence/2026-09-25/db-set-optimization-experiment/`

이 경로는 **향후 실행자가 생성할 위치**이며 이번 문서 작성에서 실험 결과를 생성한 것이 아니다. 기존 증분 감사 상태표와 분리한다. 원본 JSON·계정 덤프를 Docs에 대량 복제하지 않는다.

최종 요약 표는 `후보/비교 입력/사이클 SET/관측 SET·GET 등/종료 의무/최종 정산 비용/추가 Get·Delete·List/보관량/CPU·지연/실패 사례/판정/근거 해시`를 포함한다. 분당 칸에는 실제 정상 UI 측정일 때만 숫자를 확정값으로 채운다.

실패·차단·미실행은 수치 0 대신 상태로 남긴다. ‘최적화 연구 완료’, ‘제품 적용 완료’, ‘분당 목표 통과’를 서로 다른 완료 항목으로 보고한다.

## 17. 연구 상태 파일 규격과 증분 재개

`experiment-state.json`의 최소 구조는 아래와 같다. 이는 연구 제어용 스키마이며 기존 incremental runner 스키마가 아니다. 실행자가 초기화할 때 실제 해시·경로를 채우고 실행 전후 임시 파일→교체로 갱신한다. 기존 성공 기록은 append-only 이력으로 보존한다.

```json
{
  "schemaVersion": 1,
  "planVersion": "1.0",
  "planPath": "Docs/plan/DungeonExplorers_DB_Set_Optimization_Experiment_Plan_20260925.md",
  "baselineManifest": null,
  "existingReviewStateReadOnly": "Docs/Operations/ReviewEvidence/2026-09-25/de-incremental-review-20260925/incremental-review-state.json",
  "temporaryRoot": null,
  "currentCaseId": "P00",
  "productWriterEnabled": false,
  "nativeBillingMeasured": false,
  "cases": {},
  "candidateDecisions": {},
  "nextActions": ["P00"],
  "history": []
}
```

각 `cases[id]`에 입력/producer/코덱/fixture 해시, command·selector, `dependencies`, `nestedExecutionReview`, 상태, `submitted`, `processId/sessionId`, 시작/종료 시각, exitCode, assertions/test count, 원본 로그 경로·해시, 비용·의무·논리 차이, 기존 근거, 실패 분류, 재개 조건을 저장한다.

중단 후 재개 시 먼저 기존 실행의 세션/프로세스·출력을 확인한다. 아직 실행 중인데 같은 사례를 다시 시작하지 않는다. `RUNNING`만으로 완료나 실패를 추정하지 않는다. 첫 읽기는 §18과 상태 JSON이며, 같은 입력의 완료·미채택 후보를 처음부터 다시 실행하지 않는다.

## 18. 현재 진행표와 다음 실행자 지시

### 18.0 2026-09-25 실행 갱신

현재 작업공간에서 계획을 재개한 결과, 작성 시점 이후 `c1e8dbcf`에 후보 B의 핵심 구현이 이미 반영되어 있었다. 중복 구현하지 않고 현 소스와 선택 회귀로 검증했다. 연구 상태와 선별 근거는 `Docs/Operations/ReviewEvidence/2026-09-25/db-set-optimization-experiment/`에 기록한다.

| 단계 | 실행 결과 | 판정 / 다음 행동 |
|---|---|---|
| P00/P01 | 공식 비용·원자성 계약 재확인, 기존 고정 lifecycle/input 해시 일치 | PASS_NEW |
| A-E01 | 기존 ACK 입력과 현 coordinator 경계 재확인. `AUTO_SETTLEMENT_ACK`는 단일 PendingJobs여도 현재 Batch allowlist 대상이 아님 | 과거 4 SET 경계의 원인은 설명되나 이것만으로 채택 금지 |
| A-E02~E04 | 캡슐 외부화·다음 저장·종료 잔여 의무를 포함한 수명 경제성 미완료 | BLOCKED_CONTRACT. 제품 형식 변경 없음 |
| B-E01 | SCOUT/PROMOTE/RETIRE가 `StageLifecycle -> PrepareDrain(unit) -> source Commit`을 사용하고 성공 후 별도 Drain을 제거한 현재 구현 확인 | ADOPTED_LOCAL (`c1e8dbcf`) |
| B-S01~S03 핵심 선택 | PROMOTE/RETIRE 중복, save failure, fact stage failure 각 1건씩 총 6건 | 6/6 PASS_NEW |
| current full-flow BOSS 재캡처 | settlement archive host port에 `BatchSetByInfoAndWait`가 없어 중단 | HARNESS_CONTRACT. 공용 probe는 수정하지 않음 |
| C/D | A/B 이후의 현재 full-cycle 간격이 새 입력으로 확정되지 않아 진입 조건 미충족 | DEFERRED |
| E | runtime-private transport enablement를 독립 시험 환경에서 확인하지 못함 | DEFERRED_LOW_IMPACT |
| native / 분당 목표 | 실행하지 않음 | `<10 SET/user/min` 달성은 미검증 |

이번 실행에서는 **후보 B의 유의미한 최적화가 이미 제품 코드에 존재함을 확인하고 그 상태를 유지**했다. 추가 제품 수정은 하지 않았다. A는 즉시 ACK 수치만 보고 구현하면 계획의 수명 비용·감사 보존 게이트를 건너뛰게 되므로 보류한다.

#### 18.0.1 후속 연구로 닫힌 미완료 항목

후속 문서 `DungeonExplorers_DB_Set_Optimization_Next_Research_Plan_20260925.md` 실행에서 이 계획의 미완료 A/C/D를 다시 선별했다. 선행 `experiment-state.json`은 소급 수정하지 않고 후속 상태를 별도 보존한다.

- A2는 실제 ACK 원문에서 현재 4 SET 대비 owner capsule 1 SET, 교체 전 외부 spill 포함 2 SET으로 경제성은 확인됐으나, bootstrap/inspection/recovery reader와 감사 합집합 조회·stale writer 보존까지 필요해 **REJECTED_COMPLEXITY**로 닫았다.
- C2는 선택된 현재 계정 경계에서 run 중 30→24 SET이나 final compaction 14 SET을 포함하면 **30→38**이 되어 **REJECTED_ECONOMICS**다.
- D2는 현재 live+archive 36 SET에 대해 후보 하한이 37 또는 36이고 cold GET·삭제 부담이 증가해 **REJECTED_ECONOMICS/PERFORMANCE**다.
- 후속 자동 후보 J는 최초 무조건-inline 가설의 mature-tail 반례를 유지한 채, exact whole-owner tier가 올라가지 않을 때만 terminal tail을 inline하는 J2로 재설계했다. 이 설계는 정상 host cycle `65→64 SET`, long rebase stress `92→91 SET`과 cold/손상/overflow/ACK-loss 보호 검사를 통과해 **ADOPTED_LOCAL**로 닫았다.
- 후속 독립 후보 M(수동 정산 FactOutbox 통합)과 R(수동 replay Packed8191)은 각각 경제성·선택 안전 검사를 통과해 로컬 작업트리에 유지했다. 이는 B의 절감과 중복 합산하지 않는다.
- 전체 `<10 SET/user/min`은 여전히 native 정상 UI·과금 카운터가 없어 **UNMEASURED**다.

### 18.1 작성 시점 상태

| 단계 | 상태 | 다음 행동 |
|---|---|---|
| 계획서·코드 진입점·실제 선택자 확인 | 문서 작성 완료 | 이 사실을 테스트 PASS로 세지 않음 |
| P00~P04 기준 준비·공식 계약·원본 지문 대조 | NOT_RUN | 기존 상태·근거부터 확인 |
| A-E01~A-E04 | NOT_RUN | 작은 바이트·전체 수명 비용 비교부터 |
| A-S01~A-S10 | NOT_RUN | A의 G1 통과 시에만 |
| B-E01~B-E02 / B-S01~B-S06 | NOT_RUN | B 독립 경제성 → 보호 검사 |
| C-E01~C-E03 / C-S01~C-S08 | NOT_RUN | 예산 간격·G1-C가 있을 때만 확대 |
| D-E01~D-E03 / D-S01~D-S05 | NOT_RUN | 앞 단계로 부족하고 G1-D가 있을 때만 |
| E-E01 / E-S01~E-S02 | NOT_RUN | 실제 전송·기여도 확인 후 |
| N01~N04 및 최종 조합 | NOT_RUN | 살아남은 후보와 격리 환경이 있을 때만 |
| 제품 반영 / 실제 과금 목표 | 미반영 / 미검증 | 별도 완료로 관리 |

### 18.2 실행을 맡기는 프롬프트

```text
C:\DungeonExplorers에서
Docs/plan/DungeonExplorers_DB_Set_Optimization_Experiment_Plan_20260925.md
기준으로 DB SET 최적화 후보를 단계별로 실험해라.

먼저 §18과 연구 전용 experiment-state.json의 존재·실제 상태를 확인하고,
기존 증분 감사 state는 읽기 전용으로 참조하여 성공 사례를 재사용해라.
없는 실험 상태는 §17 규격으로 초기화하되 과거 PASS를 만들어 넣지 마라.

P 기준 준비 → A 경제성 → 통과 시 A 보호 검사 → B 독립 실험 순서로 진행하고,
C/D는 문서의 경제성·확대 조건이 맞을 때만 수행해라.
감사 분리 보관·반복 재저장·마이그레이션·종료 의무·cold/만료 비용까지 합산해라.
검사 하나가 끝날 때마다 결과를 기록하고 실패를 분류·최소 수정한 뒤 다음으로 가라.
기존 성공 전체 재검사, 그룹/core/전체/무인수 릴리스 감사는 하지 마라.

시제품과 중간 소스/로그는 시스템 임시 폴더의 격리 환경에 둬라.
현재 제품·CSV·UI·공용 하네스·기존 증거·다른 작업자의 dirty 변경을 수정하지 마라.
현재 코드를 바탕으로 하되 capture 중 변경되면 해당 입력만 차단해라.
Git 커밋·푸시·게시·실계정 쓰기는 하지 마라.
실제 native 검증은 독립 시험 환경이 확인된 경우에만 하고 아니면 그 단계만 차단해라.
경제성 탈락은 정상적인 연구 결과다. 숫자를 맞추려고 안전·성능 기준을 낮추지 마라.

계획 §18과 연구 상태를 계속 갱신하고, 마지막에는 완료/기존 성공 재사용/미채택/
차단/미실행 및 실제 분당 목표 달성 여부를 분리해 보고해라.
```

## 19. 근거 문서

- [기존 연구 총정리](../Operations/DB_Optimization_Summary.md): 적용·미채택 후보, 비용 구분, 30초 유지, 기존 수치.
- [최신 후속 저장 검토](../Operations/Reviews/2026-09-24/Credit_Next_Storage_Review.md): 참조 루트·공유 decoder·native 관측 범위.
- [선별 비용 근거](../Operations/ReviewEvidence/2026-09-24/credit_set_budget_research.json): 고정 입력 위치와 해시. 이번 작성에서 원본 전체를 재실행하지 않음.
- [MSW 책임 경계](../Operations/MSW_Responsibility_Boundary.md): 계정 직렬화·로드 차단·퇴장·영수증과 플랫폼 책임 분리.
- [증분 검증 운영](DungeonExplorers_Incremental_Audit_Repair_Plan_20260925.md): 성공 재사용·선택 검사·차단과 재개.
- 소스 근거는 §3의 실제 파일·메서드, 기존 검사 선택자는 §11, 현재 CLI는 §12에 기재했다.

**문서 작성 당시 결론:** 현재 최적화 달성값은 추가되지 않았다. 이후 실제 실행 결과와 최종 폐쇄 상태는 §18.0/§18.0.1 및 후속 `db-set-next-research` state가 우선한다.
