# DungeonExplorers — 이전 개선 계획 이행 재검증

검토일: 2026-09-05  
검토 대상: `DungeonExplorers_AI_Handoff.zip` → `DungeonExplorers_AI_Handoff(1).zip`  
판정 기준: 앞서 제공한 `DungeonExplorers_AI_Implementation_Brief.md`의 W00~W13 및 완료 조건.

## 결론

**전체 완료가 아니다.** 공급된 새 스냅샷에서 실제 반영된 것은 CSV 파서 수정, 테스트 집계 계약 추가, 저장 위험 진단 모델 추가, 관련 문서 일부다. 생산 코드의 저장 안전성·정산 흐름·순환 의존·대형 클래스·정비 화면 책임 분리·폴더 정리는 그대로다.

이 결론은 **첨부 ZIP 범위**에 한정한다. 다른 브랜치나 로컬 변경을 하지 않았다고 단정하지 않는다. 파일 비교는 정적 증거이며 실제 배포와 실행까지 증명하지 않는다.

## 1. 변경량과 동일성

| 항목 | 이전 | 이번 | 해석 |
|---|---:|---:|---|
| 전체 파일 | 1,020 | 1,022 | 1,017개 동일, 3개 수정, 2개 신규, 삭제 0 |
| mLua | 508 | 510 | 테스트 Logic 두 개 추가 |
| CJS | 55 | 55 | CSV 유틸리티 하나 수정 |
| CSV | 189 | 189 | 전부 동일 |
| UI 파일 | 41 | 41 | **41개 전부 byte 동일** |

### 실제 변경 파일

- `Docs/Architecture_Guide.md` — 수정
  - SHA-256: `6b47a3eaedb9aaecd652ab14228dcfa533b3ee787ccc1a8e684d6550dd975a8d`
- `RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua` — 수정
  - SHA-256: `5c125524daf262ee8a64427ad389925354ce51b06b2e49b4482f5c7fd265cdff`
- `tools/msw/builders/dataset_generation_support.cjs` — 수정
  - SHA-256: `41d8e737856998943347ab5a744e7453b42ad8de70b9481a64f9034051774db7`
- `RootDesk/MyDesk/Testing/PersistenceUnitOfWorkFixtureLogic.mlua` — 신규
  - SHA-256: `54f241811592dcfb7f0b49677549faa9c2b3c1bf9772a2c181c8ae383e1abdf9`
- `RootDesk/MyDesk/Testing/TestingSuiteContractLogic.mlua` — 신규
  - SHA-256: `c305a5048fe97a35ff1e363877a5bf68459a8abafdd1a51d7b4733d2b316d3ba`

### ZIP 지문

`DungeonExplorers_AI_Handoff.zip`  
`b1716c1a61761a268fbe9b6186cd0562b2da522591430247d8230cf393be3911`

`DungeonExplorers_AI_Handoff(1).zip`  
`0e5b36da14a58c48de3e3b2358677483bca33fc9ea469632695c8e07c884dc4b`

## 2. W00~W13 판정표

| ID | 이전 요구 | 현재 판정 | 근거와 남은 일 |
|---|---|---|---|
| W00 | 기준선·공식 감사·Maker 빌드 | **새 완료 증거 없음** | 이번 ZIP에는 원본 대비 새 실행 환경·빌드·Navigate 스모크 증거가 없다. 소스 비교와 이번 독립 검사는 수행했지만 프로젝트 공식 기준선으로 대체하지 않는다. |
| W01 | 저장 장애 재현 | **부분 반영: 진단 모델** | PersistenceUnitOfWorkFixtureLogic 신규. 9개 시나리오를 모델링하지만 실제 저장·Coordinator·엔진 교차 실행·재접속·중복 액션은 NOT_RUN. 안전성 완료가 아니다. |
| W02 | 저장 경계·실패 안전성 개선 | **미반영** | PersistenceUnitOfWorkLogic와 PlayerSaveCoordinatorComponent 등 실제 저장 경로는 이전 ZIP과 동일하다. 원자 참여 범위와 rollback 교차 보호의 검증·수정이 남아 있다. |
| W03 | 정산 응답의 흐름 소유권 | **미반영** | LeagueSettlementFlowLogic와 관련 UI는 동일하다. A 요청→B 흐름→A 응답, 타임아웃 후 성공, 재개방 시험이 남아 있다. |
| W04 | 테스트 집계 반환 계약 | **구현 확인 / 실행 검증 보류** | TestingSuiteContractLogic와 runner 변경을 확인했다. 기능·결정론·미실행·성능 경고를 구분하고 10개 합성 계약 시험을 추가했다. 실제 Maker 실행·신규 등록 증거는 ZIP에 없다. |
| W05 | 탐험 시간 규칙 순환 제거 | **미반영** | Rules / RulesSupport / FrozenLayoutSupport 소스가 동일하다. |
| W06 | 패배·퇴각·보스·종료 순환 제거 | **미반영** | 해당 도메인 소스가 동일하다. 조정자와 leaf 종료 정책의 책임 분리는 확인되지 않았다. |
| W07 | 자동탐험 의사결정 책임 분리 | **미반영** | AutoExplorationDecisionLogic와 관련 생산 코드가 동일하다. |
| W08 | ChampionsMatch 책임 분리 | **미반영** | ChampionsMatchDomainLogic와 관련 생산 코드가 동일하다. |
| W09 | 정비 UI 상태 소유권 시범 개선 | **미반영** | ExpeditionMaintenance UI 로직·Support와 .ui 모두 동일하다. 새 UI 디자인 작업과 연결할 시범 대상으로 유지한다. |
| W10 | CSV 왕복 계약 | **구현 + 독립 시험 통과** | 새 파서를 직접 실행했다. 합성 왕복 136건, 단일열 빈 값 24건, 잘못된 입력 거절 5건, 기존 CSV 189개·32,227행, CJS 55개 문법 검사를 통과했다. 공식 회귀 스크립트·생성 전체 재현은 증거 미포함. |
| W11 | 폴더·문서·감사 정합성 | **문서 일부만 반영** | Architecture_Guide에 CSV 회귀 설명이 추가됐다. 파일 이동·계층 정리·등록/경로 감사 갱신은 확인되지 않는다. |
| W12 | 실측 기반 성능 개선 | **새 측정 증거 없음** | 정상 Timer/RPC/UI 경로의 before/after, 환경, seed, payload·Entity·지연 자료가 없다. |
| W13 | 조건부 비동기·확장 구조 | **조건부 검토 보류** | 측정상 필요할 때만 적용할 항목이다. 구현하지 않은 것 자체를 실패로 보지 않지만 필요성 판단 근거도 이번 ZIP에는 없다. |

## 3. “진단 PASS”와 “안전성 PASS”를 혼동하면 안 된다

신규 `PersistenceUnitOfWorkFixtureLogic`은 중요한 진단 도구지만 저장 문제의 수정 완료를 의미하지 않는다. 가짜 manager와 메모리 저장 모델을 사용하며 실제 UoW의 Commit/Rollback을 호출한다. Begin의 Entity 계약, 실제 DataStorage, Coordinator 및 엔진 인터리빙은 재현하지 않는다.

9개 모델 시나리오 중 다섯 시나리오의 기대값은 불변식 위반이다. `ok=true`는 **예상한 진단 결과가 나왔다는 뜻**이고, `OBSERVED_CONDITIONAL_VIOLATIONS`는 모델에서 조건부 위반을 관찰했다는 뜻이다. 이 결과를 출시용 저장 무결성 통과로 보고하면 안 된다. 코드의 `storageCalls=0`, `productionBegin/productionCoordinator/engineInterleaving/reconnect/duplicateAction/nativeTimeout=NOT_RUN` 표기도 유지해야 한다.

다음 단계는 실제 저장 API를 통한 오류 주입, 참여 키 성공/무관 dirty 키 실패, A/B 명령 교차, 자동 저장 교차, timeout 결과 불명, 재접속·중복 요청이다. 수정할 때는 기존 CAS·dirty generation·거래 복구 계약을 보존한다.

## 4. 테스트 집계 개선의 평가

새 계약은 PASS/FAIL/NOT_RUN과 성능 WARN을 구분하고 기능·자동탐험·결정론·챔피언스 시뮬레이션 실패를 최종 readiness에 반영한다. 성능은 WARNING_ONLY / OBSERVATION_ONLY로 명시한다. 이전보다 명확한 개선이다.

다만 최종 소비자가 기존 `DOMAIN_FIXTURE_OK`만 읽으면 전체 성공으로 오해할 수 있다. 이 마커는 성능·최종 집계보다 먼저 출력될 수 있으므로, release 파이프라인은 최종 `DE-TEST SUITE_RESULT`와 반환 객체를 읽도록 검증해야 한다. 측정 미실행이 관찰용 suite에 남은 경우의 정책도 문서화한다.

신규 .mlua가 실제 저장소의 .codeblock과 짝을 이루어 등록되는지 확인한다. ZIP에 .codeblock이 없다는 사실은 원 저장소에도 없다는 증거가 아니다. 여기서는 등록·실행을 **미검증**으로 판정한다.

## 5. 이번에 직접 실행한 독립 검사

Node v22.16.0에서 새 CSV 유틸리티를 변경하지 않고 불러 실행했다. 한글·BOM·CRLF/LF·쉼표·따옴표·빈 셀·셀 내부 줄바꿈·파일 끝 줄바꿈을 조합한 136건, 단일열 빈 행 24건, 비정상 입력 5건을 검사했다. 기존 CSV 189개 32,227행은 읽기→쓰기→읽기 후 값 동일성을 검사했다. CJS 55개는 node --check를 통과했다.

이것은 이번 검토자의 독립 검사다. 문서에 언급된 `tools/msw/dataset_generation_regression.cjs`, `audit_release.cjs`가 이번 ZIP에 없어 그 공식 경로는 실행하지 않았다. 전체 생성기의 바이트 재현성, Maker 빌드, 데이터 참조 규칙까지 통과했다고 확대 해석하지 않는다.

## 6. 다음 담당 AI에게 요구할 완료 증거

각 W 항목마다 변경 파일·현재 hash·등록 상태·실행 명령·환경·seed·로그·기존 실패/신규 실패·NOT_RUN·되돌리기 단위를 제출한다. 행 수 감소나 문서에 “완료”를 적는 것으로 종료하지 않는다. 변경이 필요 없다는 결론도 기존 보호 경계와 시험으로 증명한다.

UI 개선은 W05~W08 전체 종료를 기다릴 필요는 없다. 그러나 정산 화면의 재진입·확인 버튼을 바꾸기 전 W03을, UI 수명주기 구조를 바꾸기 전 W09 경계를 함께 다뤄야 한다. 재화 사용·장비 변경의 화면 개선이 서버 안전성 문제를 가려서는 안 된다.
