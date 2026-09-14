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

- ✅ 세션 코드 리뷰: 수정, 자동 회귀, Maker 보상·교환 요청·장비 탭 검증 및 전투 전체 지문 확인 완료.

- ✅ 이벤트·침식·이동 왜곡 제거 및 상태 호환
- ✅ 등급별 몬스터·난이도·드롭
- ✅ 탈출 제한·실패 전리품 소실
- ✅ 창고 교환: 요청 정책·manifest 수정, 실제 클라이언트의 파편 부족 응답 및 캐릭터 미선택 요청 확인. 교환·중복 요청·저장 실패 복구는 분리 fixture 검증.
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
- 런타임 핵심/UI 실측 로그: `Docs/Operations/ReviewEvidence/undated/dimensional_invasion_runtime.log`.

## 문서 재검토 (2026-09-12)

- 이전 94종·726행 표기를 현재 몬스터 106종·드롭 703행으로 수정했다. 보스 티어 표의 자원 2배·스킬석/장비 +40%p 보상은 차원 결정 1개로 교체했다.
- 속성 중립·원본 공격 패턴 유지의 대상은 `DIMENSIONAL_BOSS`인 보스이며, 침략 전용 일반·엘리트는 등장 던전 테마의 약점·공격 속성을 적용한다고 명확히 했다.
- 기술 문서의 이동 왜곡 처리 순서를 현재 틱·침식 처리로 교체하고, 저장 필드·탈출 차단 명령·전투 정지점·보라색 지도 표시·창고 교환 API를 보완했다. Archive와 .ai-bridge의 과거 기록은 수정하지 않았다.
- GDD 본문·부록·구조/상태 문서·데이터/자산 편집 안내·이 작업 기록까지 16개 문서를 수정했다. 실제 CSV 행 수·4등급 드롭·서버 명령 식별자·추가한 로컬 링크 검사를 통과했으며 `git diff --check`에서 공백 오류가 없었다. 문서만 수정한 이번 검토에서는 Maker를 다시 실행하지 않았다.

### 공개 교환 경로 재검토 결과

문서 검토 당시 교환 RPC의 rate 정책 누락을 확인했으며, 이 코드 리뷰에서 수정했다. `RequestExchangeDimensionFragments`를 Character bridge에 등록하고 DataSetManifestData EXACT 행 수를 동기화했다. 기존 Maker 시작 검사 RPC는 Session bridge로 이동해 소유권·입력 경계·계정 직렬화·요청 제한을 적용했으며 fixture 실행은 ServerOnly로 유지했다. 공개 Server RPC 125개와 rate 행 125개가 일치한다.

### 코드 리뷰 수정 (2026-09-12)

- P1: 파편 교환 요청이 정책 미등록으로 응답 없이 종료되던 문제 수정.
- P1: 최신 schemaVersion=4 보상 요약에서 차원 결정 파편·결정이 거절되던 문제 수정.
- P1: 침략 처치가 일반 장비 추가 추첨 횟수에도 포함되던 문제 수정.
- P1: 직접 보스를 처치해도 일반 보스 기여도가 0이면 경험치가 누락되던 문제와, 라이벌 처치로 플레이어의 보스 경험치가 승격되던 문제 수정. 처치 소대 ID로 귀속하며 일반 보스 기여도는 유지한다.
- P2: 창고 파편 교환에 선택 캐릭터를 요구하던 조건과 중복 요청 응답의 자원 버전 누락 수정.
- P2: Maker 시작 검사 요청의 공통 보안 경계 누락 수정. 실제 카탈로그는 GameRequestBridge 계열 소유자만 허용하므로 Session bridge에 공개 요청을 배치했다.
- 구조 정합성: 미니게임 Timing/Hazard 로직 2개의 PRESENTATION 역할 등록과 장비 GridPresenter의 UI 전역 역참조 제거. 화면 소유자가 활성 여부 callback을 주입하고 세션 종료 시 해제한다.

수정 전 동작 검사 6건 실패를 재현했으며 수정 후 8개 모두 통과했다. 기존 저장 실패 롤백도 검사했다. 공개 요청 보안 검사 172개 시나리오·374개 진입 경계, 전체 구조 검사, 데이터 생성·던전 콘텐츠·전투 패배·노드 배치·라이벌 AI 검사를 통과했다. Maker에서 빌드 Error 0 / 기존 Warning 15, 프로젝트 준비 및 rate 함수 125개 등록을 확인했다. 실제 클라이언트 요청은 `DIMENSION_FRAGMENT_INSUFFICIENT` 응답을 받았으며 캐릭터 미선택 요청도 서버까지 전달됐다.

Maker의 분리된 런 fixture는 schema v4 보상 JSON 왕복, 처치 소대 경험치·라이벌 처치 제외, 일반 장비 추첨 제외, 침식 중 채집 취소·전투 유지, 실제 강제 리타이어 경로의 전리품 0%를 확인했다. 기존 침식 30틱·보스 사망 후 확산·교환 멱등성·게이지/큐 전투 우선 정지 검사도 통과했다. 계정 재화는 지급·소비하지 않았고 실제 계정의 성공 교환 후 저장·재접속 검증은 수행하지 않았다.

- 전투 엔진 6개 시나리오를 각각 2회 실행해 cue 결정성과 기존 지문 일치를 확인했다. `combat_regression.cjs` 통과. 소스 지문 및 실측 로그만 갱신했다.
- 정비 화면 Navigate 완료 후 장비 카드 16개 공개와 활성 여부 callback, 창고 탭 이동 후 장비 비활성 판정을 확인했다. `ui_entry_loading_regression.py` 18개, 미니게임 타이밍 10개 및 위험 게임 28개 세부 검사를 통과했다.
- 최종 Maker 빌드 Error 0 / 기존 Warning 15, 런타임 Error 0. 시작 smoke의 기능·재현성은 통과했으나 실행 시간 240ms 경고 기준은 초과했다. 이 기능 검증을 성능 통과로 해석하지 않는다.
- 리뷰 실측 로그: `Docs/Operations/ReviewEvidence/undated/dimensional_invasion_review_runtime.log`. 자동 회귀: `tools/msw/tests/exploration/dimensional_invasion_review_regression.py`.
- 현재 코드와 API에 맞춰 GDD 부록 02/03/10/16/17/18, Architecture Guide, StateMachine Matrix, DATA_EDIT_HERE 및 이 작업 기록까지 문서 10개를 최신화했다. 이전 기록의 검사 실패는 위 코드 리뷰에서 해결했다.
