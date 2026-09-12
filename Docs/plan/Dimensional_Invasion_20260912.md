# 차원 침략 전환

2026-09-12 사용자 요청. 기존 던전 붕괴를 기획·코드·데이터·UI 전부 전환한다.

## 확정 규칙

- 탐험당 1%로 초반 발생. 알림: “불길한 기분이 들고 주변의 마나가 탁해지고 있습니다.”
- 이동 왜곡 삭제. 차원 침략자 보스는 네 모서리 중 하나에서 생성되고 기존 차원 보스 이동·난이도를 유지한다.
- 생성·이동 노드는 보라색 침식. 침식된 노드가 주변으로 계속 확산하며 보스 처치 후에도 멈추지 않는다.
- 침식 노드는 전용 몬스터 노드로 전환되며 탈출 불가. 침식 지점에서 탐험 실패로 리타이어하면 이번 탐험에서 얻은 자원을 전부 잃는다.
- 하급/중급/상급/최상급 각각 일반 2종+엘리트 1종+보스 1종. 일반·엘리트 난이도 1.5배.
- 몬스터마다 5%로 차원 결정 파편 3/5/10/15개, 보스는 등급과 무관하게 차원 결정 1개. 창고에서 파편 100개→결정 1개.

## 구현 선택

- 침식 확산 간격 30 시뮬레이션 틱. 각 침식 지점의 침식 시점을 기준으로 인접 노드에 전파한다.
- 기존 붕괴의 채굴 희귀율·탈출 경험치·협력 보너스를 제거한다.
- 종료 제한시간(기존 collapseTick)은 침략 이벤트와 독립적으로 유지한다.

## 작업 상태

- ✅ 이벤트·침식·이동 왜곡 제거 및 상태 호환
- ✅ 등급별 몬스터·난이도·드롭
- ✅ 탈출 제한·실패 전리품 소실
- 🟡 창고 교환: 도메인·UI fixture 검증은 통과했으나 공개 RPC의 요청 제한 정책 등록과 해당 경로 재검증이 남음
- ✅ 지도·팝업·문서 최신화
- ✅ 침략 콘텐츠·코어 회귀 검사 및 Maker 분리 fixture 실행 검증

## 검증 기록

- Maker Refresh 후 빌드 Error 0, 기존 Warning 15. map01에서 Play 검증.
- `dimensional_invasion_content_runtime.lua`: 네 모서리 소환·이동 침식, 4등급 각각 일반 2종/엘리트 1종/보스 1종, HP·공격력 1.5배, 파편 3/5/10/15개 및 실패 드롭 확인. `TEST_CONTENT_PASS`.
- `dimensional_invasion_core_runtime.lua`: 30틱 확산과 보스 사망 후 지속, 결정 중복 지급 방지, 세 탈출 명령 차단, 실패 시 자원·장비·소모품 유지율 0, 99개 교환 거절/100개 교환/재요청 멱등성, 게이지 대기와 시뮬레이션 큐에서 전투 진입 우선 처리. `TEST_CORE_PASS`.
- `Navigate(OPEN_MANUAL)` 완료 후 노드 4개 상태 스프라이트의 보라색과 시작 팝업 문구·표시 확인. `TEST_MAP_PASS`, `TEST_POPUP_PASS`.
- `Navigate(OPEN_MANAGEMENT)` 완료 후 창고의 차원 결정 파편과 100개 교환 버튼 활성화 확인. `TEST_UI_PASS`.
- 모든 데이터/경제 시험은 분리된 메모리 fixture를 사용했다. 실제 계정 재화를 지급하거나 소비하지 않았다. 네이티브 버튼 클릭 및 실제 계정 저장 재접속 검증은 이 기록에 포함하지 않는다.
- 데이터 회귀: `dimensional_invasion_regression.cjs`, `audit_canonical_dungeon_content.cjs`, `dataset_generation_regression.cjs`, `locale_catalog_regression.cjs` 통과. 전투 패배·고정 노드·라이벌 AI 회귀 통과.
- 전체 구조 검사는 별도 동시 작업의 미등록 미니게임 로직 2개와 `ExpeditionMaintenanceGridPresenterLogic → ExpeditionMaintenanceUILogic` 역참조가 남아 통과하지 않았다. 이번에 추가한 침략 도메인/교환 애플리케이션 역할 등록은 완료했다.
- 전투 엔진 6개 시나리오를 각각 2회 실행하여 전체 cue 결정성 및 기존 지문 일치 확인. 전투 기준 지문 메타데이터와 실측 로그를 최신화했다. `combat_regression.cjs` 통과.
- 런타임 핵심/UI 실측 로그: `tools/msw/tests/dimensional_invasion_runtime.log`.

## 문서 재검토 (2026-09-12)

- 이전 94종·726행 표기를 현재 몬스터 106종·드롭 703행으로 수정했다. 보스 티어 표의 자원 2배·스킬석/장비 +40%p 보상은 차원 결정 1개로 교체했다.
- 속성 중립·원본 공격 패턴 유지의 대상은 `DIMENSIONAL_BOSS`인 보스이며, 침략 전용 일반·엘리트는 등장 던전 테마의 약점·공격 속성을 적용한다고 명확히 했다.
- 기술 문서의 이동 왜곡 처리 순서를 현재 틱·침식 처리로 교체하고, 저장 필드·탈출 차단 명령·전투 정지점·보라색 지도 표시·창고 교환 API를 보완했다. Archive와 .ai-bridge의 과거 기록은 수정하지 않았다.
- GDD 본문·부록·구조/상태 문서·데이터/자산 편집 안내·이 작업 기록까지 16개 문서를 수정했다. 실제 CSV 행 수·4등급 드롭·서버 명령 식별자·추가한 로컬 링크 검사를 통과했으며 `git diff --check`에서 공백 오류가 없었다. 문서만 수정한 이번 검토에서는 Maker를 다시 실행하지 않았다.

### 공개 교환 경로 미해결 항목

`RequestExchangeDimensionFragments`는 구현되어 있으나 `RequestRateLimitData.csv`의 정책 행이 없다. `GameRequestBridgeSupportLogic.AdmitRequest`는 정책이 없으면 false를 반환하고 `RunRequest`는 application 호출 전 종료한다. 따라서 분리된 도메인 fixture와 버튼 활성화 확인만으로 실제 교환 요청 성공을 주장할 수 없다. 기존 완료 표기의 교환 항목을 미완료로 정정했다.

필요한 후속 작업은 함수 소유자 `GameRequestBridgeCharacterLogic`의 rate 정책 등록, `DataSetManifestData` 수량 정합성 수정, 공개 요청 경로 및 저장 복구 검증이다. 이번 문서 검토에서는 코드·CSV를 변경하지 않았다.

실행한 `audit_security_hardening.cjs`는 실패했다. 검사 시점의 공개 Server RPC는 125개, rate 행은 123개였으며, 침략 교환 외에 별도 작업의 `TestingFixtureRunnerLogic.RequestStartupSmokeAfterLoad`도 정책·소유권·요청 경계 검사에서 실패했다. 이 시점 수치는 다른 작업의 추가·삭제에 따라 바뀔 수 있으므로 고정 계약으로 사용하지 않는다.
