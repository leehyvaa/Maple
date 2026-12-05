# DungeonExplorers 배포·복구 런북

출시 저장 보호의 현재 구현·게임 업무 복구·백업 대조·지원 롤백 기준은 [Live_Release_Hardening.md](Live_Release_Hardening.md)를 함께 따른다. 계정 접속·세션 소유권은 MSW 책임이다. 기존 `account-session:v1`과 계정 seed를 읽기·쓰기·삭제하거나 운영자가 잠금을 해제하는 절차를 만들지 않는다. 공유 게임 문서 최초 생성용 카운터는 [MSW 책임 경계](MSW_Responsibility_Boundary.md)에 따라 별도로 취급한다.

> **2026-10-20 복구 체계 확장 — 설계 승인 후 구현 중.** P0~P7+A·B·C와 추가 지시3을 한 번에 배포한다. 전체 게이트·Maker 리허설은 아직 완료되지 않았다. 호스트 회귀 통과와 아래 리허설 `NOT_RUN`을 구분한다. Maker 검증은 clean feature/live4에 통합한 후 수행하며, 라이브 DB 접근·배포·운영 설정 변경은 별도 승인 전 금지다.

## Operations 문서 안내

이 폴더에는 반복해서 사용하는 지침과 아직 검증해야 할 항목만 둔다. 날짜별 작업 보고·완료 기록·원본 수집 내역은 [Archive 색인](../../Archive/README.md#2026-09-11-operations-정리)에서 찾는다. 기록의 보관은 미결 과제의 완료 판정이 아니다.

| 문서 | 용도 |
|---|---|
| [Release_Runbook.md](Release_Runbook.md) | 배포·복구 순서, 완료 판정과 문서 보관 규칙 |
| [Private_Release_Verification.md](Private_Release_Verification.md) | 게시 환경·다중 사용자·실결제 검증과 미결 항목 |
| [Runtime_UI_Verification.md](Runtime_UI_Verification.md) | Navigate 진입, 화면 소유권·비동기 완료 확인 |
| [Maker_Runtime_Performance.md](Maker_Runtime_Performance.md) | 성능 계측 절차와 과거 측정 해석 시 주의점 |
| [Any_Parameter_Migration.md](Any_Parameter_Migration.md) | 파라미터 타입 변경의 필수 사전 확인 |

기획·데이터 계약은 GDD와 부록, 구조 규칙은 Architecture_Guide, 최신 감사 수치·구조 미결은 Architecture_Audit_Report가 소유한다. 운영 지침 대신 새 날짜별 보고서를 이 폴더에 계속 추가하지 않는다.

## 작업 완료와 검사 범위

2026-10-07 사용자 결정: 라이브 출시 후에는 변경 범위에 필요한 검사만 선택한다. 전체 테스트·감사를 모든 작업의 일률적인 필수 단계로 두지 않는다. 문서·캐시·연구 산출물 정리에는 테스트를 요구하지 않으며, 사용자가 실행을 금지한 세션에서는 실행하지 않는다.

- 저장·재화·인증 같은 공통 경로 변경은 live 보호 묶음과 직접 영향을 받는 기능을 선택한다. live는 15개 파일의 주요 보호이며 모든 기능의 출시 검증을 뜻하지 않는다.
- 일반 기능 변경은 해당 suite 또는 파일/사례만 선택한다. 같은 검사를 개별 실행·suite·종합 감사로 중복 실행하지 않는다.
- 구조 예산·역할 목록·도구 감사는 관련 구조/생성기 변경 또는 명시적인 전체 점검에서만 실행한다. 기존 미해결 부채는 기록을 재사용하고 모든 수정마다 재측정하지 않는다.
- 실제 새 데이터 유실·중복 지급/차감·권한 우회·진행 불능 회귀는 병합·배포 전에 해결한다. 기존 구조 부채의 존재만으로 매 작업에 전체 감사와 과거 실패 재현을 강제하지 않는다.
- 저장 형식 변경은 구버전 읽기·저장 후 재로드·진행 중 작업/영수증 보존을 확인한다. 확인하지 못한 DB 호환성을 업데이트 준비 완료로 보고하지 않는다.
- 호스트 검사와 Maker/게시 환경 검증은 구분한다. 엔진 파일을 바꾼 기능의 실제 작동을 주장하려면 허용된 Maker 경로의 실행 증거가 필요하다. 실행하지 않은 범위는 미검증으로 남긴다.

실행 정책과 명령의 정본은 [검사 안내](../../tools/msw/tests/README.md)다. 인자 없는 실행기는 안내만 표시한다. 전체 호스트 감사는 audit_release.cjs --code-only, 원래 전체 프로필은 --full로 명시한다. gate_report.cjs는 저장한 JSON만 읽으며 감사나 테스트를 시작하지 않는다.

정적 감사는 mLua 컴파일이 아니다. 시그니처·반환형·애노테이션 및 네이티브 실행 성공을 정적 결과만으로 주장하지 않는다.
### 게이트 초록불을 완료로 읽지 마라

이 프로젝트에서 실제로 세 번 사고가 났다. 원문 기록은
[`Archive/Architecture_Remaining_Work_Plan_20260728.md`](../../Archive/Architecture_Remaining_Work_Plan_20260728.md) §0.2에 있다.

| 사고 유형 | 무엇이 통과했는가 | 무엇이 깨졌는가 |
|---|---|---|
| 애노테이션 유실 | 빌드 에러 0 + `ok=true` + 게이트 지표 **개선** | `@Logic`이 사라져 싱글턴이 런타임 nil. Play 로그의 READY 마커 부재로만 검출됨 |
| 선언 데이터 덮어쓰기 | `ok=true failures=0`, Play 정상 | `class_roles.csv` 역할 85건이 이름 추론으로 되돌아가 5커밋 성과 소실. `ROLE_DEPENDENCY`가 **경고**였기 때문에 게이트가 안 잡음 |
| 지시서 숫자 그대로 옮김 | — | 지시서의 "216"은 오집계였고 실측은 151이었다 |
| 생애 종료 teardown 재사용 | 빌드 에러 0 + `ok=true` + 런타임 Error 0 | `ResetSession`이 `OnEndPlay`를 호출해 14개 UI의 버튼 구독이 전량 해제. 입력 프로브로만 검출됨 |

여기서 나오는 **불변 규칙 3개**:

1. `audit_release.cjs`는 **mLua를 컴파일하지 않는다.** 텍스트 스캔이다. 시그니처·반환형 불일치와
   애노테이션 유실은 Maker 빌드/Play 로그에서만 보인다.
2. **경고 지표는 회귀 방어가 아니다.** 변경과 관련된 경고의 영향과 미해결 여부를 기록한다.
   관련 없는 과거 지표를 매 커밋 다시 측정하지 않는다.
3. **과거 숫자를 현재 실측으로 쓰지 않는다.** 새 측정이 필요한 판단에서만 해당 범위를 측정한다.

### 실제 MSW 경로 검증을 수행할 때

엔진 파일을 변경했고 Maker 실행이 허용된 작업에서 적용한다. 호스트 검사는 위의 변경 범위 기준으로 선택하며, 이 절이 전체 감사의 상시 실행을 요구하지 않는다.

```text
1) 선택한 호스트 검사의 결과와 범위 기록 (이번 작업에 필요한 경우)
2) Maker Stop → Refresh Workspace
3) maker_logs(kind="build")                → Error 0
4) Maker Play
5) maker_logs(kind="normal")               → Error 0 + PROJECT_READY + 변경 경로 실행·상태 증거
```

- 5번을 `clear_logs`로 비우고 프로브만 읽는 것은 충족이 아니다.
- 전체 감사를 선택했고 기존 실패가 있다면 기존 부채와 새 회귀를 구분한다.
- 실행하지 않고 "통과했다"고 쓰면 그 보고는 무효다.
- 문서·캐시·연구 산출물 정리에는 이 Maker 절차를 적용하지 않는다. 실행하지 않은 경로는 미실행으로 기록한다.

#### 파라미터 타입을 바꾼 커밋은 빌드 Error 델타를 측정한다

`any` → 구체 타입 전환은 **게이트로 판정할 수 없다**(게이트는 Maker 빌드를 돌리지 않는다).
위 1단위에 다음을 **추가**한다:

```text
0-a) 격리된 기준 worktree를 Maker에서 열고 Refresh → build 로그로 기준 Error 수 기록
0-b) 격리된 후보 worktree를 Maker에서 열고 Refresh → build 로그로 후보 Error 수 기록
```

공유 작업 트리의 무관한 변경을 stash/reset하지 않는다. 각 실행의 커밋·실제 Maker workspace·소스 지문을 기록한다. "Error 0"만 확인하면 부족하다 — **HEAD에 이미 있던 에러**를 내 변경 탓으로 오판하는 사고가
실제로 있었다(`Archive/…_20260728.md` §24의 `LEA 1103` ×4). 판정은 **절대값이 아니라 델타**다.
타입별 가능·불가 판정은 `Docs/Architecture_Guide.md` §9.4를 본다.

### 작업 환경과 증거 수집

- 호스트 Codex는 로컬 파일·PowerShell·Git·Node 도구를 사용한다. 도구 경계는 루트 `AGENTS.md`가 정본이다.
- 과거 특정 터미널의 출력 재사용 문제에 썼던 `.builder-work/run.cjs`·고정 `out.txt`는 현재 환경의 필수 실행 경로가 아니다. 명령·종료 코드·현재 출력 파일을 함께 확인한다. 결과 파일을 쓰는 명령과 그 파일 읽기는 순서대로 실행한다.
- `.builder-work/`는 Git에서 제외된 검증 작업 폴더다. 로그는 실행별 이름과 대상 커밋을 기록하고 한국어 출력의 UTF-8 인코딩을 확인한다.
- `maker_logs`는 실제 연결 도구의 스키마로 호출하고 build/normal을 구분한다. 과거의 로그 수나 지원되지 않는 필터를 고정 가정하지 않으며, 기존 로그를 지워 실패 증거를 감추지 않는다.
- 비동기 전환은 짧은 대기와 로그 재조회로 완료를 확인한다. `maker_mouse_input`의 가상 wait 액션이나 UI 버튼 좌표 추정을 사용하지 않는다. UI는 [Navigate 검증 규칙](Runtime_UI_Verification.md)을 따른다.
- 문서만 변경했다면 Maker 실행은 면제한다. 엔진 파일을 바꾼 경우 Stop → Refresh → build → Play → normal → Stop의 실제 호출을 기록한다.

## 배포 전 고정 순서

1. Maker Edit mode에서 workspace refresh
2. Build Error/Warning 0 확인 (작업 전/후 개수를 숫자로 기록)
3. 신규 계정, 이전 버전 계정, 손상 payload, 중복 action, 재접속 계정 순서로 load
4. 수동 배치 준비/START_COMBAT/확정 전투 재접속·ACK, 신규 자동 RUNNING/행동별 저장/수동 인계/완료 정산·복구와 취소 거절, 기존 비-live 자동 작업의 계산·수령·취소 호환, settlement, character deadline job, snapshot match를 각각 실행
5. 변경 영향에 맞춰 선택한 호스트 검사 결과 기록. 전체 정적 점검을 명시적으로 수행할 때의 명령: `node tools/msw/audit_release.cjs --code-only`, `node tools/msw/inventory/architecture_inventory.cjs --summary`, `node tools/msw/inventory/hardcode_inventory.cjs`
   `audit_release.cjs`가 내부에서 실행하는 회귀·감사 스크립트는 선택한 전체 프로필에서 실행한다. 목록의 정본은 `tools/msw/lib/audit_release_rules.cjs`의 `regressionScripts`이며, 실측 목록은 실행 결과의 `gateScripts.wired`에서 확인한다. 여기에는 UI 전반 QA뿐 아니라 모든 버튼의 조상 CanvasGroup과 모션 알파 대상을 검사하는 `audit_ui_motion_input.cjs`도 포함된다.
   `tools/msw` 루트의 게이트 진입점이 이 목록에도 유예 목록에도 없으면 `GATE_SCRIPT_UNWIRED`로 실패한다 — 새 감사 스크립트를 추가하고 배선을 잊는 것을 게이트가 막는다. `deferredGateScripts`는 현재 비어 있다.
6. 서버 변경 경로의 실행·상태 증거와 payload/Credit 측정 기록
7. Play stop 후 Timer/Event MemoryLeak 0 확인

### 통합 배포 게이트 — 코드 동결 후 6개 기준

2026-10-20 최신 사용자 지시에 따라 **하나의 release candidate를 한 번 배포**하되, 차단 조건은 아래 여섯 가지로 한정한다. 통합·롤백 기준은 `24652947abd7d86b168b64341b4d23c81d75ea09` (`live-20261020`)이다. 단계별 커밋과 무관한 가격·보상 변경 분리는 유지한다. 새 형식의 reader-first 원칙을 유지하며 현재 라이브가 읽지 못하는 writer를 켜지 않는다.

| 필수 게이트 | 합격 증거 | 현재 새 확장 상태 |
|---|---|---|
| 1 데이터 보존 | 출시 형식 load/save/reload, 후보→24652947a load/save/reload→후보; 경제·진행·영수증·quarantine·journal·mapLandmarks 보존 | 호스트와 Maker 결과를 별도 기록 |
| 2 경제 멱등 | 같은 지급·차감 요청의 중복·미확정·늦은 완료에서 중복 지급/이중 차감0 | 최종 후보 실행 필요 |
| 3 관측 장애 네 종류 | 리그 상자1000001·튜토리얼1000001·초기화 우편함·신규 계정 오판 재현에서 kick0 및 자동 복구 | 최종 후보 실행 필요 |
| 4 전원 강퇴 방지 | 요청 예외·잘못된 카탈로그에서 원문 보존·영향 기능 제한, 전원 kick0 | 최종 후보 실행 필요 |
| 5 Maker 핵심 흐름 | Error0, 로그인→출정→정산→상점→시장 정상 | NOT_RUN |
| 6 같은 조건 비용 | 동일 시나리오·시간·작업량의 변경 전/후 Get·Set 모두 감소 | NOT_RUN |

`NOT_RUN`은 PASS도 FAIL도 아니다. 실제 Server RPC197개(2026-10-23 기준: 영혼석 장착·해제, 전술 장비 사용, 무한의탑 준비·시작·Maker 전용 편집기, 리그 1:1 대전 시작·다이아 등록, 공방 조회·전술 장비 제작·영혼석 제작 추가, 구형 리그 진입 관찰·리그 경기 시작 제거. 2026-10-26 마나 정제소 조회·공명기 장착·해제·마나석 판매·정제소 업그레이드 5개 추가로 197개)를 목록화하고 위 여섯 결과만 검사한다. 내부 callback·표시 함수마다 증거를 요구하던 전수 B3/C는 이번 차단 조건에서 제외한다. RPC 등록을 개별 실행으로 보고하지 않으며 누락·skip·미확인인 필수 결과는 “배포 준비 완료”로 보고하지 않는다. 여섯 조건 밖의 표시 예외·잠금, 전체 shadow 연결과 플레이북 확대는 다음 업데이트에 기록하고 이번 작업에서 고치지 않는다. 기존 코퍼스가 모든 미접속·희귀 계정 형식을 포괄한다고 주장하지 않는다.

현재 명령은 다음과 같다. 승인된 로컬 사본만 사용하며 운영 DB를 조회하지 않는다. 기본 scope는 six이고 과거 감사는 `--scope extended`로만 실행한다. Maker 증거 없이 호스트 실행만으로 배포 PASS를 만들지 않는다.

```text
node tools/msw/live_resilience_gate.cjs --live-base 24652947a --scope six --snapshot "<승인된 로컬 계정 사본>" --deadline-utc "<단계 종료 UTC>" --summary "<시스템-임시-폴더/report.json>"
```

2026-10-20 12:02:35 UTC 1단계 실행: 후보 `547549cc`, 라이브 `24652947a`, RPC184·호스트 선택33/33 PASS. 기준1의 Maker 롤백과 기준5/6은 NOT_RUN이므로 전체는 PENDING이다. 제품 기준 위반0으로 2단계 수정 대상은 없고, 메인 WIP70경로 중 후보와11경로가 겹쳐 통합은 처리 방침 대기다. 상세 근거와 다음 업데이트 목록은 [현재 실행 기록](Live_Release_Hardening.md#1단계-완료-기록--2026-10-20-120235-utc)을 따른다.

### B1/B2 형식 반출과 합성 코퍼스

`resilienceShapes` reader를 지원하는 collector와 `storage_shapes.py`, 공개 정본 `tools/msw/fixtures/resilience/storage_shape_contract.json`을 먼저 배포한다. 단독 collector 폴더에는 계약 JSON을 `storage_shapes.py` 옆에 둔다. 기존 secret/DB/다른 의존 파일을 유지하며, 실제 배포는 별도 승인 후 수행한다. 구 collector는 새 봉투를 거절할 수 있으므로 reader 확인 전 `RESILIENCE_SHAPE_CAPTURE_ENABLED`를 켜지 않는다. OFF는 새 수집 및 미전송 형식을 버리고 이미 진행 중인 HTTP를 되돌리지는 않는다. 게임 계정 저장 키·스키마와 원문은 변경하지 않는다.

다음은 **이미 로컬에 있는 승인된 수집 사본**을 조회하는 명령이며 원격 서비스·게임 운영 DB·Discord를 호출하지 않는다. 월드·환경·build를 모두 지정하고, stdout의 값 없는 JSON 배열을 시스템 임시 폴더에 UTF-8로 보관한다.

```text
python tools/msw/liveops/collector.py --database "<승인된 로컬 수집 사본.sqlite>" --storage-shapes --world "<월드ID>" --environment PUBLISHED --shape-build "<buildID>"
python tools/msw/probes/resilience_corpus.py --shapes "<시스템-임시-폴더/shapes.json>" --output "tools/msw/fixtures/<검토한-합성-corpus>.json"
python tools/msw/probes/resilience_corpus.py --write-fixture
```

지문은 migration **전 입력 형식**이며 원문/값/동적 ID/계정 식별자를 포함하지 않는다. world/environment/build/domain/hash별 관측이며 고유 계정 수는 입증하지 않는다. 알려진 정상 저장4 recipe의24형식과 신규 빈 저장소1 recipe의13 ABSENT 형식을 분리한다. 정상 저장4번째 `STARTER_RESAVED_CURRENT_V1`은 이전 형식 계정이 현재 빌드로 로그인·이전·정상 저장된 결과라, 형식을 바꾼 업데이트 뒤에 수집한 계정도 지원 recipe에 대응한다(2026-10-23 영혼석 Inventory v4). 빈 저장소 recipe는 입력이 정확13domain 각1개·전부ABSENT/schema0/root missing/LEGACY_KEY인 독립 집합일 때만 허용한다. 단일·부분·중복·정상 저장형식과 혼합한 ABSENT를 자동으로 새 계정으로 바꾸지 않는다. 전체 반출에 두 종류가 섞였으면 검토된 합성 입력 집합으로 명시 분리한다. 미지원/incomplete/hash 불일치/개인 필드가 있으면 nonzero 실패이며 기본 계정으로 대체하지 않는다. 코퍼스는 공개 seed로만 생성하고 실제 계정 복원 도구로 사용하지 않는다.

게임측 수집은 기존 메모리/HTTP 예산만 사용해 추가 Get/Set0이다. 형식당8,192B·큐64건/262,144B·봉투4형식/32,768B·동일 본문3시도/300초 만료로 제한한다. 공개 합성 정상13영역은4봉투/28,337B였으며 이는 HTTP bytes이지 DB 크레딧이 아니다. 누락/만료/OFF는 관측 공백으로 남긴다. B1 actual producer·privacy·NEW 판정·온오프·예산 호스트12개와 collector7개는 PASS이며, B2·77손상·old-reader·전체 C의 실행 결과는 각 binding으로 별도 확인한다. 최종 Maker와 원격 수신 리허설은 NOT_RUN이다.

기존에 존재하는 명령은 아래와 같다. `live`는 현재15개 기존 보호 파일이며 이번 전 범위를 포함하지 않는다. 동일 검사를 suite·개별·종합 감사로 중복 실행하지 않는다.

```powershell
node tools/msw/tests/run_architecture_review.cjs --suite live --list
node tools/msw/tests/run_architecture_review.cjs --file tools/msw/tests/storage/presentation_repair_rollback_regression.py --lua-deps "<확인한 Lupa 디렉터리>"
node tools/msw/tests/run_architecture_review.cjs --file tools/msw/tests/storage/domain_load_isolation_regression.py --lua-deps "<확인한 Lupa 디렉터리>"
node tools/msw/tests/run_architecture_review.cjs --file tools/msw/tests/storage/league_background_recovery_regression.py --lua-deps "<확인한 Lupa 디렉터리>"
node tools/msw/tests/run_architecture_review.cjs --file tools/msw/tests/storage/operator_compensation_contract_regression.py --lua-deps "<확인한 Lupa 디렉터리>"
node tools/msw/gate_report.cjs "<저장한-report.json>"
```

기존 rollback 회귀는 `DE_RELEASED_SNAPSHOT`이 가리키는 이미 로컬에 있는 사본을 사용한다. 없으면 skip되므로 exit0만으로 합격 처리하지 않는다. `DE_ROLLBACK_REPORT`의 byte/credit는 호스트 모델이며 native 과금이 아니다. 기존 검사는 old mLua를 실행하지만 일부 native/도메인 port를 사용하므로 위 **Maker 왕복 리허설을 대신하지 않는다.**

C1의 `ResilienceMakerFaultFixtureLogic`은 현행 `PersistenceRecoveryStepLogic.Resolve`에 독립 RAM `read/write/alive` 포트를 전달한다. 서버 전용이며 시작·사용·지연 복귀 때 Maker 코드 gate와 검증된 `RESILIENCE_FAULT_INJECTION_ENABLED`를 확인하고 Published에서는 항상 거절한다. 계정·native handle을 받지 않으며 종료/OFF 뒤 native fallback도 없다. “저장됐는데 ACK 유실”의 저장은 합성 RAM durable 사본을 뜻한다. 정상 플레이에서 비활성 fixture는 DB·timer 작업을 하지 않는다. 기존 `SharedStorageLogic`의 단순 실패 주입이나 Python `storage_fault_port.py`만으로 전체 C용 Maker 저장 격리를 주장하지 않는다.

**C1 실행 상태: 호스트 회귀와 Maker 실행을 분리한다. 아래 절차는 최종 clean 통합 후 실행할 명령이며 아직 Maker NOT_RUN이다.** 새 `.mlua`는 Maker Refresh로 등록·자동 `.codeblock` 생성과 build 로그를 먼저 확인한다. 기존 `persistence_recovery_server.lua`는 옛 3회 확인 Resolve 호환 시험이며 현행 C1 대신 쓰지 않는다. 그 파일 하단의 실제 2키 read도 독립 RAM 비용과 구분한다.

서버 검증은 기존 운영 경로로 준비된 **검증된 캐시의 fault flag ON**을 전제로 한다. fixture는 플래그 DB를 쓰거나 자신을 활성화하지 않는다. 아래 결과가 `FAULT_INJECTION_FORBIDDEN`이면 시험 미실행으로 기록하고 guard를 우회하지 않는다. Maker MCP 서버 실행 문맥에서 다음을 실행한 뒤 매번 normal 로그를 읽는다.

```lua
local r = _ResilienceMakerFaultFixtureLogic:RunCase("INCIDENT_6916_COMMITTED", 0)
log("[VRF] C1_RUN_RETURN " .. _HttpService:JSONEncode(r))
```

`INCIDENT_6916_UNCOMMITTED`, `LATE_COMMIT`, `QUOTA_REJECTED`, `READ_QUOTA`, `READ_INTERNAL`, `READ_TIMEOUT`, `PARTIAL_ACK`, `WRITE_ACK_LOSS`, `WRITE_THROW`, `READ_THROW`, `CONFLICT`, `MALFORMED`, `USER_LEAVE`, `USER_LEAVE_WRITE`를 같은 API로 각각 실행한다. `[VRF] RESILIENCE_MAKER_STEP`의 `casePassed`는 안전 조건의 통과 여부이고 `resolved`는 거래 결과 확인 여부다. CONFLICT·예외·퇴장 사례에서 `casePassed=true`를 업무 성공으로 읽지 않는다. `scope=CURRENT_STEP_RAM_ONLY`, 원 요청 ID 유지, `appliedTransitions≤1`, `repeatedApplies=0`와 기대 `resolution`을 대조한다. 실제 계정 지급·native Coordinator/RPC·모든 77행 loader 검증을 이 결과로 대신하지 않는다.

실제 지연은 다음을 **3·10·30초 각각**, `DELAY_READ`와 `DELAY_WRITE` 각각 실행한다. `_UtilLogic.ElapsedSeconds`와 실제 wait를 쓰므로 호스트 숫자 증가를 Maker 실측으로 바꾸지 않는다. 백그라운드 Step 완료 시간과 사용자 최초 응답 시간은 별도다.

```lua
local r = _ResilienceMakerFaultFixtureLogic:RunCase("DELAY_READ", 3)
log("[VRF] C1_DELAY_RETURN " .. _HttpService:JSONEncode(r))
```

UI 대표 시험은 서버에서 `_ResilienceMakerFaultFixtureLogic:EnableClientProbe(3)`을 실행하고 normal 로그로 반환값을 확인한다. 이 메서드는 플래그를 켜는 API가 아니며 검증된 guard가 참일 때만 별도 ClientProbe 권한을 sync한다. 클라이언트에서 `_UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME", "")`를 실행하고 normal 로그의 `TRANSITION_DONE`·소유 화면을 확인한 다음 `tools/msw/fixtures/resilience/maker_ui_wait_probe.lua`를 클라이언트 실행 문맥으로 실행한다. 별도 ClientOnly `ResilienceMakerClientProbeLogic`이 실제 SDK 등록과 타이머 종료를 소유한다. `Open()` 직접 호출은 금지한다. sync가 아직 오지 않았으면 assertion을 실패/미실행으로 남기고 정상 전달 뒤 다시 시작한다.

`[VRF] RESILIENCE_MAKER_UI scope=SDK_ONLY`의 STARTED → VISUAL → EXPIRED/DELAYED_METADATA 시각을 확인한다. 3·10·30초 권한을 각각 받아 반복하고, 30초 시험 중 다른 등록 화면으로 Navigate하여 `STALE_DROPPED`와 늦은 다른 화면 적용0을 확인한다. SDK 최초 visual callback이 2초를 넘거나 hard expiry가 10초를 넘으면 초과를 그대로 FAIL로 기록한다. 프레임 오차를 임의로 더해 PASS하지 않는다. 이 시험은 실제 UIWait/frame-clock 대표 경계이며 콘텐츠 mutator RPC를 발행하지 않고 성공 보상·저장·화면 전체 사용성을 주장하지 않는다.

종료는 서버 `_ResilienceMakerFaultFixtureLogic:Close("MANUAL_END")`, 클라이언트 `_ResilienceMakerClientProbeLogic:Stop("MANUAL_END")` 및 play Stop으로 fixture를 닫는다. 검증 중 flag OFF·Published/비Maker 모의·UserLeave·EndPlay·이미 전달된 callback 재호출의 native 접근0은 영구 호스트 poison 회귀에도 있다. 실제 UserLeave·OnEndPlay와 client timer 정리는 최종 Maker 로그에서 따로 확인한다. 원 DB 불변은 fixture가 native capability를 받지 않는다는 경계에 한정되며, 다른 정상 게임 timer의 동작이나 전체 world DB 비용을 0으로 보고하지 않는다.

대표 C 회귀는 라이브 사건 `6916e16b317f41a1a54e295ac9636c39`의 `LEAGUE_REWARD_CHEST / 1000001 / ATOMIC_COMMIT_UNCERTAIN`(PUBLISHED build `ece44eb58c-68652c6aaf31`)를 포함한다. **`LOAD_FAILED`·`WRITE_UNCERTAIN`·`REQUEST_EXCEPTION`을 경보 제목·eventType에서 구분**한다. `LoadComplete/LoadSucceeded/RequestReady`, 현재 request kind, 업무 stage는 BlockUnsafeSaves/FailLoad가 상태를 초기화하기 **전에** 캡처한다. terminal 전환에는 호출 지점 `file:line`, 요청 종류, stable rule ID가 필수다. 예외는 저장 단계·예외 위치·허용된 스택 요약을 별도로 기록하되 원문 값은 보내지 않는다. 알림의 초기화 이후 `false`나 남아 있는 bootstrap stage만으로 “접속 직후 신규 계정 장애”라고 진단하지 않는다. 이 사건의 실제 commit 여부·플랫폼 원인은 미확정이다.

대표 host 회귀는 `fixtures/storage/live_incident_6916_write_uncertain.json`과 기존 `league_ack_persistence_regression.py`에 등록돼 있다. 설계 승인 전 후보7e1은 전경 wait6초로 실패했다. 승인 후 구현의 최초 commit/미반영/late-commit 세 분기는 전경 확인읽기0·작성 wait0초, 지급1회·중복0·강퇴0을 확인했다. 미확정 상태의 같은 요청 ID 2회 재진입도 추가 쓰기·지급·확인읽기0이다. 전체10개 host test와 대표3분기 추가 검증이 통과했다. 이 시간은 native IO 포트의 합성 시계이며 실제 Maker/UI 응답≤2초·보고 도착·전체 C 리허설은 여전히 NOT_RUN이다.

### 공용 프레젠테이션 실행 증거

기본 부팅의 `PROJECT_READY`와 오류·실패 로그를 확인한 뒤, 변경한 화면의 `TRANSITION_DONE`·OWNER 및 데이터 로드 결과를 확인한다. 단순 클래스 등록·바인딩·렌더 성공은 `DiagnosticLogLogic` 채널로 기본 출력이 제한되므로 모든 모듈의 READY를 상시 요구하지 않는다.

전환·배지·플랫폼 에셋·BGM·온보딩에는 다음 준비 마커도 존재한다. 숫자는 해당 카탈로그의 현재 결과를 확인하고 과거 행 수를 합격 조건으로 고정하지 않는다.

| 대상 | 확인 로그 |
|---|---|
| 전환 | `DE-UI TRANSITION_READY routes=...` |
| 기본 모션 | `DE-UI MOTION_READY presets=SCREEN_ENTER,POP_IN,PRESS,PORTRAIT` |
| 배지 | `DE-UI BADGE_READY definitions=...` |
| 플랫폼 자산 | `DE-ASSET VARIANT_READY entries=...` |
| BGM | `DE-AUDIO BGM_READY states=...` |
| 온보딩 | `DE-TUTORIAL READY flows=...` |

진단이 필요하면 해당 실행 공간에서 `DiagnosticLogLogic.ConfigureServer/ConfigureClient`로 대상 채널만 켜고, 검증 뒤 기본 설정으로 복구한다. 화면 소유권 실패·저장 실패를 상세 채널에 숨기지 않는다.

온보딩을 처음부터 재검증할 때는 Maker·라이브 모두 운영자 메뉴의 계정 초기화에서 자기 계정에 TUTORIAL 범위를 적용한 뒤 재접속한다. 캐릭터와 다른 진행은 보존한 채 `Resources.tutorialState`(진행·지급 세대·확인한 첫 진입 카드)를 초기화한다. 첫 탐험 업적 보상까지 다시 받으려면 PROGRESS·CURRENCY·INVENTORY·ROSTER 범위를 함께 초기화해야 하며, 그때만 수령 기록·자격이 다시 열린다. 성공 증거는 재접속 뒤 `GRANT_OK`(아이템 없는 시작 확인), `STEP ... step=ENTER_EXPEDITION` 순서다. Maker 전용 `tutorialreset` 명령은 2026-10-10에 폐기되어 이제 `COMMAND_NOT_ALLOWED`로 거부된다. TUTORIAL만 초기화해 보유 스킬석이 없으면(이전에 장착해 대원 스킬이 됨) 스킬석 선택·장착 단계는 `STONE_LESSON_SKIPPED`로 건너뛰고, 1번 스카우트 슬롯에 진행 중이거나 수령 대기 중인 작업이 있으면 스카우트 보내기 단계도 건너뛴다. 시간가속기(유료·무료 합계)가 하나도 없으면 즉시완료 단계도 `SCOUT_LESSON_SKIPPED`로 건너뛴다. 첫 탐험 업적 보상의 무료 시간가속기는 업적을 다시 열어야(위 범위 함께 초기화) 다시 받으므로, TUTORIAL만 초기화한 계정은 시간가속기를 따로 보유해야 즉시완료 단계를 볼 수 있다(2026-10-11 Maker 확인: 보유 2개면 단계 표시). 롤백 주의: 2026-10-10 이전 빌드로 되돌리면 `SEND_FIRST_SCOUT`·`FINISH_FIRST_SCOUT` 단계에 저장된 유저는 구 카탈로그에 그 단계가 없어 온보딩이 표시되지 않은 채 멈춘다. 2026-10-11 이전 빌드로 되돌리면 `SKILL_SYNERGY`·`EXPLAIN_RECRUIT`에 저장된 유저가 같은 상태가 된다(구 서버는 이 단계 저장을 `TUTORIAL_STEP_INVALID`로 거부한다). 저장 데이터는 보존되며 신버전 재배포 시 그 단계부터 이어진다.

리그 진행권을 즉시 충전하여 원정대 리그 루프를 반복 검증할 때는 운영자 콘솔에서 `leagueticket` (또는 수량을 지정하여 `leagueticket 10`)을 입력하고 실행한다. 이 명령은 출시 환경에서 차단되며, 차원 결정 소모 없이 지정한 수량(기본 10장)만큼 진행권을 원자적으로 충전하고 당일 충전 횟수를 0으로 리셋하여 즉시 새 경기를 진행할 수 있게 한다. 성공 증거는 `DE-LEAGUE TICKET_RECHARGE_COMMAND before=... after=...` 로그다.

스카우트 1회 결과를 닫고 본부로 복귀하는 회귀 검증에서는 다른 화면을 한 번 더 열지 않아도 `CurrentScreen=PRODUCT_HOME` 상태에서 `DE-TUTORIAL STEP ... step=ENTER_EXPEDITION target=HQ.MANUAL_BUTTON`이 이어져야 한다. navigation 완료 뒤 화면 root나 target 준비가 늦으면 `TutorialFlowLogic`이 0.2초 간격으로 같은 단계를 재확인하며, 이 재확인은 진행 상태를 추가로 advance하지 않는다. 같은 시점에 본부 HUD의 generic `Load`가 이전 `RETURN_HOME`을 반환하면 `DE-TUTORIAL LOAD_STALE_IGNORED reason=STEP incoming=RETURN_HOME current=ENTER_EXPEDITION`이 남고, 2초 뒤에도 active step과 overlay가 `ENTER_EXPEDITION`으로 유지되어야 한다.

운영 관리에서 콘솔로 진입할 때는 이미 성공한 관리자 권한을 재사용하므로 콘솔 입력 화면이 즉시 보여야 한다. `OPEN_OPERATOR_COMMAND` 소유권인데 `OperatorCommandConsoleUILogic.ScreenRoot.Enable == false`인 빈 화면은 정상 상태가 아니다. 직접 진입의 추가 권한 확인이 실패하면 `CLOSE_OVERLAY`로 직전 운영 관리 화면을 복원한다.

화면 진입 검증은 `Navigate()` 직후 값을 읽지 않는다. normal 로그의
`DE-UI TRANSITION_DONE action=<ACTION> layer=<LAYER> screen=<SCREEN>`을 기다린 뒤 소유권을
판정한다. 세부 절차는 `Docs/Operations/Runtime_UI_Verification.md` §0.1을 따른다.

## 정상 부팅과 명시 QA

`PROJECT_READY`는 Catalog·registry·콘텐츠 검증 완료다. 서버 부팅에서 전체 시뮬레이션 fixture를 자동 실행하지 않는다. Maker Server에서 `_TestingFixtureRunnerLogic:RunReadinessDiagnostics()`를 명시 호출하고 `READINESS_DIAGNOSTICS_BEGIN trigger=EXPLICIT`, 하위 fixture 결과 및 완료 로그를 보존한다. 모든 `maker_execute_script` 뒤 normal 로그를 확인한다. 정상 부팅 시간과 QA 수행 시간은 분리한다.

`audit_release.cjs`의 하위 검사 목록은 `gateScripts.wired`가 정본이다. 보안·UI·최적화와 저장·요청 수명 회귀는 프로젝트 루트에서 `node tools/msw/tests/run_architecture_review.cjs --suite <선택한기능> --lua-deps <lupa 설치 경로>`로 묶어 실행한다. 기존 로컬 의존성 경로를 확인하고 사용하며 `.builder-work/ui-review-deps`는 한 환경의 예시다. 별도 실행은 `python tools/msw/security_hardening_regression.py`와 `python tools/msw/optimization_regression.py --lua-deps <lupa 설치 경로>`를 사용한다. Python 환경에 Lupa가 없다면 분리된 가상환경에 `tools/msw/security_test_requirements.txt`의 의존성을 설치한다.

이 호스트 검사는 실제 mLua 본문에 엔진·저장 서비스 대역을 연결한다. MSW 타입 검사·RPC 직렬화·컴포넌트 프록시와 실제 저장·결제를 증명하지 않는다. 명령·대상 커밋·추가 변경 유무·의존성 경로·종료 코드와 결과를 함께 보존하고, Maker·Private Release는 각자의 검증 절차로 확인한다.

저장 이관의 Maker 합성 검증은 `_PersistenceEvolutionFixtureLogic:Run()`과 `RunBootstrapFailureCases(owner)`를 사용한다. 후자는 테스트 계정의 gate와 payload를 잠시 변경한 뒤 복구하므로 격리된 검증 계정에서만 수행한다. 실제 결제·계정 저장 API 성공을 뜻하지 않으며, 각 호출 뒤 normal 로그의 scenario와 DONE, 원본 상태 복구를 확인한다. 실행 계획의 사용자 입력·계정 소유권은 현재 fixture 계약을 확인해 준비한다.

## 저장 장애

2026-10-20 설계 승인 후 격리 브랜치 `fix/live-resilience-design-20261020`에서 구현 중이다. 아래 DRAFT 표기는 리허설 전 절차를 구별하기 위해 유지하며, 설계 재승인을 기다린다는 뜻이 아니다. 단계별 커밋을 모두 완료한 뒤 **한 번만 배포**한다. 라이브 배포·운영 DB 변경은 여전히 별도 승인 대상이다.

### 최종 통합 후 Maker 검증 고정 순서

Maker 작업 폴더는 `C:/DungeonExplorers`로 유지한다. 에이전트는 이 폴더의 파일을 직접 덮어쓰기·복사·체크아웃하거나 임의로 stash/reset하지 않는다. 사용자 전달 WIP는 `2d77428a4`(부모246, 실제36경로)이며 격리 후보에서 merge한다. 실제 충돌은 storage 시험3개뿐이다. CSV7개·AccountResetOverlayUI는 내용 변경/충돌이 없어 다시 작성하지 않고 manifest MINIMUM205 정합을 확인한다. WIP의 미연결 RuntimeError 보고3개는 기존 정본으로 통일하고 우편 코드·UI는 보존한다. 상세 [파일별 정본 판정](Live_Release_Hardening.md#3단계-wip-병합정본-판정)을 따른다.

통합 완료 뒤 **정확한 검증 SHA로의 체크아웃을 사용자에게 요청**한다. 완료 통보와 로컬 HEAD/clean 상태 확인 뒤 Maker Refresh를 실행한다. 후보→246→후보 롤백의 각 체크아웃도 사용자만 수행한다. 후보 브랜치가 격리 worktree에 연결돼 있으면 메인은 해당 SHA의 detached checkout으로 검증할 수 있다. 운영 DB·게시·push는 수행하지 않는다. 4단계3시간 창은 통합 후보 체크아웃 확인 후 검증 시작 시각과 마감을 기록한다.

`24652947a` 병합에서 DB명세·API목록·DataSetManifestData·ClientDisplaySettingsPersistenceLogic·SkillProjectionDomainLogic·test_catalog의6파일 충돌을 확인했다. 표시 설정은 신규 mapLandmarks/6인자 계약과 후보의 원요청 저장 보호를 함께 보존한다. 맨손 표시와 휴식 노드 간격은 라이브 쪽 동작을 유지한다. 이전 e2ac2768 비교의4파일 또는 그 이전2파일 기록은 현재 병합 결과가 아니다.

- [ ] **호스트 게이트:** 위 `--live-base 24652947a --scope six` 명령으로 기준1~4의 호스트 결과와 기준1 Maker 왕복·기준5/6의 미검증 상태를 구분한다. 내부 callback/표시 함수의 extended 감사 미완료는 현재 배포 차단 사유가 아니다.
- [ ] **Maker 등록·빌드:** 신규 `.mlua`의 메타데이터를 Refresh로 생성한다. 실제 통합 소스와 build Error/Warning·normal 변환 오류를 확인한다. 기존 미저장 Maker 편집과 혼합하지 않는다.
- [ ] **정상 플레이:** 기존 대표 계정·신규 계정의 로그인→출정→정산→상점→시장과 저장→재접속, 이전 미수령 보상·진행 작업·결제/중복 처리 영수증을 대조한다. 화면은 `Navigate`와 `TRANSITION_DONE`/OWNER로 검증한다.
- [ ] **대표 장애 6916:** `LEAGUE_REWARD_CHEST` 쓰기1000001+확인읽기1000006을 주입한다. 실제 미저장/ACK 유실/늦은 완료를 나누어 kick0, 사용자 최초 비차단 응답≤2초, 중복 지급0, 수동 재확인 없이 자동 정산, 다음 로그인 저널 일치를 확인한다.
- [ ] **탐험 요청·표시 분리:** 수동/자동 출발·정산·종료·실시간 수동 전환에서 원 응답 유실, 2초 전후 ACK, 10초 이후 확정, 화면 닫기/재방문, 타이머 등록 실패와 플래그 OFF→ON을 재현한다. 원 ID·jobId 유지, 새 차감/지급0, 관측 RPC의 native Get/Set0, 다른 run 적용0을 확인한다. 실시간 보상/전투 결과 화면은 실제 소유권을 확인하고, 진입/복귀 누락의 자동 Navigate는 최대1회인지 기록한다. 도움말이나 실제 보상 화면에 머무는 시간은 전송 장애 시간과 분리한다.
- [ ] **나머지 관측 장애:** 튜토리얼1000001·계정초기화 우편함 읽기 실패·신규 계정 오판에서 강퇴 없이 복구되는지 확인한다. 요청 예외·카탈로그 오류는 해당 기능 제한과 원문 보존을 확인한다. 전체 C의 비경제 표시 예외 확대는 다음 업데이트다.
- [ ] **시장:** 90→180→90 운영 전환에서 실제 서버별 반영 시간과 읽기 간격을 기록하고, 서버마다1명인 경우 배지0회/40회 시나리오의 총 Get을 비교한다. 화면을 열지 않아도 마감 후 한 주기 안에 낙찰/환불 배지, 2서버 동시 CAS·구버전 혼합에서 1회 정산, 일시 실패 다음 주기 회복, 사용자0명/무변경 write0, BuildCountsJson 시장 Get0, 실제 UI/입찰/수령 fresh read를 확인한다.
- [ ] **현재 스위치 전체 교차:** `OperationalFlagData`의 이번 변경 플래그 목록을 통합 SHA에서 고정한다. ON 저장→OFF 로드·플레이·저장→ON 재로드, 원문/영수증·in-flight 보존. 운영 오버라이드 OFF 전파와 새 ON의 검증 읽기, stale revision 거절·반영 로그를 서버 간 확인한다. 출시 데이터 호환 reader는 자동 복구 스위치 OFF에서도 유지한다.
- [ ] **Maker 롤백 리허설:** 신규 빌드로 설정 보정·quarantine·mapLandmarks 포함 대표 사본 생성→`24652947a` 로드·저장·재로드→신규 빌드 재로드. raw·경제 값·진행·receipt·새 키를 비교한다. 구버전 거부는 정상 플레이 PASS로 치환하지 않는다. 실제 운영 계정은 사용하지 않는다.
- [ ] **현재 크레딧:** live246·통합 SHA/source hash·같은 초기 사본/플래그/행동 일정을 고정하고 각각 C11 20분을 실행한다. Get/Set/List/Delete별 native calls·키·UTF-8 bytes/4,000-byte tier·1000005·누락/in-flight를 남긴다. 게이트 `durationSeconds`는 동일한 고정 관측 창(1200초)이고 **실제 벽시계 경과 `observedDurationSeconds`는 각각 원값으로 별도 기록**한다. 분당 환산으로 총량 감소를 대신하거나 실제 시간을1200으로 고쳐 쓰지 않는다. 여섯 번째 기준은 동일 작업량의 Get·Set 총량 모두 감소다. 서버별 시장 고정 예산과 유저별 변동 비용·장애 비용은 별도 보고한다. 로그인·준비·UserLeave 퇴장 창을 분리하고 종료 시 계측 초기화 전에 관측한다. live246의 nil 페이지 row 및 bootstrap storageObservation 전달 차이로 관측 누락이 있으면 NOT_COMPARABLE이며 PASS로 사용하지 않는다. 9/28의7.7 및 다른 workload의 과거 결과는 현재 비교가 아니다.
- [ ] **다음 업데이트 목록:** 여섯 완료 기준 밖의 화면 잠금·표시 예외, 전체C·전체shadow 연결·플레이북1~10 확대는 기록만 한다. 이번 시간 제한 안에서 새 수정을 시작하지 않는다.

위 목록의 확장 절차 중 이번 여섯 기준에 해당하지 않는 것은 참고용이며 추가 차단 조건이 아니다. 여섯 필수 결과 중 하나라도 미실행/실패면 배포 준비 완료로 보고하지 않는다. 게이트1시간→위반 수정2시간→통합→Maker·비용3시간의 각 제한을 넘기면 연장하지 않고 결과를 보고하고 멈춘다. 반복 로그·중간 diff·측정 원문은 프로젝트 밖 임시 폴더, 재사용 회귀 입력과 테스트만 fixtures/tests에 둔다.

- 부분 성공이면 성공 key를 재기록하지 않고 dirty generation을 유지한다.
- schema가 없거나 손상된 payload는 기본값으로 덮어쓰지 않고 save를 차단한다.
- settlement는 operation ID로 마지막 미완료 단계부터 재개한다.
- 신규 자동 탐험은 시작 시 작은 `EPHEMERAL_RUN_V1` 헤더만 durable하게 저장하고 진행은 Player Entity RAM이 권위다. `AUTO_STEP`은 RAM에서 행동별로 진행하며 DataStorage 진행 저장을 하지 않는다. 미확인 전투는 같은 기록을 재생·확인한 뒤 진행하며, 종료·모든 전투 확인 후 `CLAIMABLE` 정산은 RAM 런타임 결과만 사용한다. 화면 이탈·접속 종료 중에는 진행하지 않는다. 기존 비-live 작업의 일괄 계산·정산 재개와 스카우트·치료·승급의 deadline 작업을 구분한다.
- 접속 종료 시 ACTIVE 판은 0보상·입장비 미환불로 정리하고 재접속에서 복구하지 않는다. 로그인 시 남은 `liveCheckpoint` 등 pre-ephemeral 저장본과 non-ephemeral AUTO_EXPLORATION job은 `LEGACY_RUN_DISCARD`로 폐기하며 관련 lock을 해제한다(보상 없음). 같은 접속의 자동→수동 인계(리그 포함)는 기존 Run과 잠금을 인계한다. 인계 응답 유실은 원 요청 확정 증거와 `RequestObserveLiveAuto`의 RAM 관측으로 확인하며 인계 명령을 재전송하지 않는다. 이미 terminal인 정산만 draft로 fence해 재개한다.
- `AUTO_TAKEOVER`의 native 결과 불명은 기존 auto RAM과 준비된 manual draft/token을 보존한다. 계정 원자 쓰기 확정 뒤 `EphemeralTakeoverRecoveryLogic`이 같은 draft를 게시하고 auto RAM을 제거한 다음에만 관련 저장 차단을 해제한다. runtime 후처리 예외의 재실행은 DB 읽기/재쓰기0이며 seed·진행·보상을 다시 계산하지 않는다. 원문·run·operation·draft/token이 달라지면 해당 경로를 수리 필요로 보존하고 반복 조회를 중지한다. 퇴장 이후 후속 실행은 없다. `RECHECK`/`ROLLFORWARD`/`LIVE_RELOAD` OFF의 확인·재전송·적용 중지 의미는 공통 정책을 따른다. 정상 저장 키/바이트 증분0, ACK 유실 후 이미 저장된 경우 회당 확인 BatchGet1·재쓰기0이다. host 회귀와 Maker 검증은 별개이며 통합 Maker 검증은 아직 NOT_RUN이다.
- 큰 자동 정산의 `auto-snapshot:*` 값은 schemaVersion=3 manifest일 수 있다. `AutoSnapshotRetentionLogic.LoadArchive/DeleteArchive` 경로를 사용해 상세를 복원·정리한다. 청크 삭제 실패 시 manifest를 보존하여 다시 정리할 수 있게 한다. 비정상 종료 후 참조 없는 임시 레코드의 자동 청소는 미구현이며, 저장 키 접두사만 보고 진행 중 기록을 일괄 삭제하지 않는다. 키·형식은 [저장 명세](../GDD_Appendices/02_DB_Table_Spec.md#탐험-전투-재생과-분할-체크포인트)를 따른다.
- 이전 UserId 저장은 첫 로그인에서 ProfileCode 저장소로 복사하고 원본은 자동 삭제하지 않는다.
- 로그인 write 예산은 bootstrap 1회 + 선택적 run-lock reconcile 1회, dirty autosave는 batch 1회다.
  clean login/timer tick의 0회 write는 정상이다. `DE-TEST STORAGE_WRITE_BUDGET_OK cases=7`과 실제
  `LOGIN_WRITE_BUDGET ... ok=true`를 함께 확인하며, fixture 검증을 위해 DataStorage를 추가 호출하지 않는다.

### 기능별 킬 스위치 — DRAFT / 미구현

아래 20개 이름과 기본값은 승인된 구현 계약이며 후보의 `OperationalFlagData.csv`에 등록되어 있다. 아직 라이브에 배포하지 않았으며 각 동작의 구현·Maker 교차 검증은 별도로 진행 중이다. `_ResiliencePolicyLogic` 조회는 메모리만 읽고 cold/stale 상태에서는 OFF다. 검증된 최신 override만 ON으로 허용하며, 알려진 OFF revision은 즉시 latch한다. OFF가 원문·reader·영수증·진행 중 거래의 무결성 보호를 끄거나 kick으로 되돌아가면 안 된다.

| 제안 flagId | 기본값 | OFF 동작 | 데이터 영향 |
|---|---|---|---|
| `RESILIENCE_TOLERANT_READ_ENABLED` | true | 추가 호환 해석이 필요한 항목을 readonly로 제한 | reader 자체/원문 보존, 구형으로 재작성 안 함 |
| `RESILIENCE_ITEM_ISOLATION_ENABLED` | true | 항목 표시용 안전 조회를 중지하고 영역 unavailable 표시 사용 | 원문·영역 쓰기 차단 유지; 부분 writer는 이번 배포에 없음 |
| `RESILIENCE_REPAIR_AUDIO_V1_ENABLED` | false | 알려진 음량 설정 수리의 신규 쓰기 중지 | 표시용 기본값과 원문을 분리; 이미 남긴 사본·수리 결과 reader 유지 |
| `RESILIENCE_REPAIR_DISPLAY_V1_ENABLED` | false | 알려진 화면 설정 수리의 신규 쓰기 중지 | 표시용 기본값과 원문을 분리; 미래 schema 강등 금지 |
| `RESILIENCE_ROLLFORWARD_ENABLED` | true | 신규 재전송 중지, RECHECK가 ON이면 이미 제출한 거래 결과 확인 유지 | 동결 payload/거래 ID/원문 유지, 미확정을 미지급으로 바꾸지 않음 |
| `RESILIENCE_RECHECK_ENABLED` | true | 새 배경 재확인 예약 중지, in-flight 결과 수습 | 격리 유지, 자동 해제 지연을 표시·감시; 성공으로 간주하지 않음 |
| `RESILIENCE_LIVE_RELOAD_ENABLED` | true | 검증된 수리/revision 뒤 접속 중 영역 교체의 신규 시작 중지 | 아직 적용하지 않은 상태는 보호 유지; unrelated dirty 값은 교체하지 않음 |
| `RESILIENCE_OPERATOR_REPAIR_ENABLED` | false | 운영자 typed repair의 신규 실행 중지, 조회·감사·기존 제출 결과 확인 유지 | 일반 운영 자산 지급과 분리; 임의 JSON/금액 추정 수리 허용 안 함 |
| `RESILIENCE_SHAPE_CAPTURE_ENABLED` | true | 신규 형식 지문 수집/전송 중지 | 기존 코퍼스·게임 데이터 불변 |
| `RESILIENCE_REPORTING_ENABLED` | true | 신규 회복 상세 이벤트 전송 중지 | 게임/저장 결과 불변; 기존 직접 장애 알림과 생존 counter는 별도 |
| `RESILIENCE_COUNTERS_ENABLED` | true | 신규 counter/heartbeat 전송 중지 | 관측 공백을 정상0으로 처리하지 않음; 게임 데이터 불변 |
| `RESILIENCE_SHADOW_ENABLED` | true | 신규 would-reject 관측 중지 | 현재 경제 안전 검증 유지 |
| `RESILIENCE_ENFORCE_ENABLED` | false | 새 검증 enforcement 해제 | 기존 경제 검증은 유지; reader 호환성 유지 |
| `RESILIENCE_REQUEST_EXCEPTION_GUARD_ENABLED` | true | 새 요청 자동 복원 중지; 실패 범위 readonly와 오류 응답 유지 | 요청 직전 dirty/generation 보존; 경제 barrier·무강퇴 실패 종료는 유지 |
| `RESILIENCE_REQUEST_FAILURE_SUPPRESSION_ENABLED` | true | 신규 반복 실패 억제 판정 중지; 이미 제한한 기능도 60초 냉각 뒤 다음 요청에서 재평가 | 공유 DB/전역 flag 자동 변경 없음; receipt·원문 불변 |
| `RESILIENCE_CLIENT_WAIT_RECOVERY_ENABLED` | true | 새 자동 화면 재조회 중지; 소유 UI의 유한 timeout·비차단 안내 유지 | 표시 timeout은 서버 거래 취소가 아님; late 결과·서버 정산 보호 유지 |
| `RESILIENCE_FAULT_INJECTION_ENABLED` | false | 새 주입 거절·기존 주입 적용 중지 | 코드도 Maker를 요구, Published에서는 미리 설정한 주입도 거절. 공유 포트 잔여 횟수는 OFF 중 소비하지 않고 OnEndPlay에서 제거 |
| `RESILIENCE_MARKET_PERIODIC_ENABLED` | true | 새 서버 주기 REFRESH 중지; 기존 화면 진입 정산·in-flight 수습 유지 | 메모리 배지 snapshot 유지, 공유 schema/key 변경 없음 |
| `RESILIENCE_MARKET_SLOW_POLL_ENABLED` | false | 기본90초 주기 사용; ON이면 카탈로그 절약 주기180초 선택 | 운영 override만 변경, 계정·시장 schema/key 변경 없음 |
| `RESILIENCE_LEGACY_TERMINAL_MIGRATION_ENABLED` | true | 새 legacy terminal 표현 변환 중지(OFF면 해당 계정의 탐험 기록 연관 도메인이 읽기 전용 격리됨 — 긴급 시에만); 미수령 지급권과 원문은 보호 | 이미 변환한 a23 지원 header/draft reader 유지 |

카탈로그 fallback/보유 정의 복구 플래그를 제거한 현재 resilience 플래그는20개(전체40행)다. all-false 문자열 공유 상태의 호스트 직렬화 크기는 761→1,648 bytes로, 4,000-byte Set tier는1→1이다. 기존 출시20개 legacy key 조회 목록은 고정되어 플래그 추가로 정상 읽기가 늘지 않는다. 기존 상태 문서의 정상 갱신은 Get1회이고, 문서 부재의 legacy 읽기는 종전처럼 문서+20키의 Get21회다. Maker 전파/실제 크레딧은 위 체크리스트에서 확인한다.

스위치 조합 규칙: ROLLFORWARD OFF는 재전송만 중단하며 RECHECK ON인 동안 기존 UNKNOWN 확인은 계속한다. RECHECK OFF는 예정된 확인도 정지하므로 자동 해제가 일시 중단되는 긴급 운영 상태다. pending이 있는 OFF는 SEV2로 계속 표시하고 운영자가 원인을 해결한 뒤 RECHECK/LIVE_RELOAD를 다시 켜야 한다. 재활성화 책임을 유저 재시도/재접속으로 넘기지 않는다. 이를 정상 해소나 무중단 계약 PASS로 기록하지 않는다. 두 플래그가 OFF여도 동결 거래·원문·지급 영수증·경제 barrier는 남으며 이미 시작한 native 응답은 안전하게 수습한다.

표의 **20개 플래그**는 새 동작의 선택을 제어한다. 기본 안전 장치(원문/영수증/경제 barrier 보존, 무강퇴 오류 응답, 유한 UI timeout)는 OFF에서도 유지한다. 반복 실패 억제는 추가 지시3의 요청종류+root fingerprint별 메모리 제한으로 제안하며, 전 월드 SEV1 자동 킬 스위치 조작과 다르다. 현재 구현은 **60초 동안 같은 원인 3회 연속 실패** 후 해당 기능만 SEV2 제한하고, 제한 시점부터 **60초 냉각 뒤 다음 요청에서 실패 창을 새로 평가**한다(세션 고정 잠금 아님). 원인이 계속되면 다시 3회 실패 후 제한된다.

**실제 운영 경로:** 본부의 운영 관리(`Navigate("OPEN_OPERATIONS_ADMIN", "")`) → 설정·도구 → **기능 켜기 · 끄기** → 기능 설정에서 flag 선택 → 새 값 확인 → **이 값으로 저장**. `OperatorWorkspaceUILogic.OpenFlag/ReviewDraft`의 typed form을 사용한다. 텍스트 명령 콘솔은 현 코드에서 Maker 전용이므로 라이브 대응 경로로 쓰지 않는다. 필요 권한은 `LIVEOPS_FLAG_WRITE`(OPERATIONS/SECURITY_ADMIN 또는 명시 legacy capability)이며 Maker도 권한을 면제하지 않는다.

**반영 확인:** 서버 성공 ACK와 `DE-P2 FLAG_CHANGED id=... value=...`, 저장 revision, local 적용 revision/value를 확인한다. 각 인스턴스의 새 counter에 observed flag revision을 포함하는 것은 추가 설계다. 현재는 revision hint로 갱신을 앞당기지만 hint 누락 시 300초 reconcile·검증 snapshot 최대660초 정책이므로 “전 월드 즉시 반영”을 보장하지 않는다. 승인안은 대상 인스턴스에서 **30초 안에 적용이 확인되지 않으면 전파 실패/UNKNOWN**으로 판정하는 것이며, 300초 폴링을 즉시 반영이라고 부르지 않는다. 게시 다중 인스턴스 리허설 전에는 즉시 전환 계약을 완료로 쓰지 않는다. 매 요청 DB 읽기를 추가하지 않는 revision push/기존 주기 보완 설계를 [출시 보호 설계](Live_Release_Hardening.md)에서 확정한다. cold cache/조회 실패에서는 새 동작을 OFF로 다루되 필수 reader·원문/영수증 barrier는 유지한다.

기존 `MARKET_NEW_WORK_ENABLED`, `SHOP_NEW_PURCHASES_ENABLED`, `EQUIPMENT_MUTATIONS_ENABLED`, `REWARD_CLAIMS_ENABLED`는 지금 존재한다. 마지막 것은 objective·일반 우편·starter 요청만 막으며 리그 상자와 모든 정산을 막는 전역 switch가 아니다(`OperationalRequestApplicationLogic`). 이미 승인된 유료 지급·환불·run/job 정산·시장 복구는 계속 처리하도록 설계돼 있다. switch 조작 자체는 공유 DB 비용이 있으며 “진단 HTTP DB0”와 별개다.

### 경보 등급·관측 — DRAFT

**수집 서버 운영 상태(사용자 확인, 2026-10-20):** 9/22부터 `DE_DISCORD_WEBHOOK_URL` 미설정으로 PENDING이던79건은 행 삭제 없이 `SKIPPED_BACKLOG`로 보존했다. 운영자가 로그 채널 웹훅을 설정하고 테스트 경보 SENT를 확인했다. 문의 채널 웹훅과 다르다. 백업은 `liveops.pre-webhook-20261019-212035.sqlite` 및 `secrets.env.bak-20261019-212053`다. 이 문서 작성 에이전트가 해당 조치나 새 전송 검증을 수행한 것은 아니다.

현재 collector에는 환경별 경보 필터가 없다는 사용자 확인을 반영해, 새 설계는 `world+env`별 채널 allowlist를 둔다. PUBLISHED는 로그 운영 채널, MAKER는 별도 테스트 채널에만 전달한다. MAKER 대상 웹훅이 없으면 운영 채널로 fallback하지 않고 blocked/drop 원인을 기록한다. 문의 채널은 기존 문의 용도로 유지한다. 배포 게이트에 private 설정 존재 여부(값 비노출), 환경 교차 누출0, 실제 테스트 메시지 ID/SENT 영수증 검증을 추가한다. 예전79건은 재발 통계나 새 테스트 성공으로 합산하지 않고 운영자 승인 없이 다시 발송하지 않는다.

| 등급 | 매핑 | 대응 시작 |
|---|---|---|
| SEV1 | terminal/kick 1건, 경제 원장/영수증 무결성 이상,1000005, 충분한 표본에서 로그인 실패율 급증 | 즉시 |
| SEV2 | 2초 초과율·플레이 중 요청 에러율·client 대기 timeout율 급증, 반복 요청 실패 억제, CATALOG_INVALID 기능 제한, 영역 격리 다발, 결과 불명 쓰기 장기화 | 당일; 배포 감시 중에는 즉시 조사 |
| SEV3 | 사용자 영향 없이 복구된 신규 fingerprint, shadow would-reject | 다음 패치 주기 |

Discord 첫 줄은 `[SEV1] 플레이북 4 · 크레딧 소진`처럼 이 문서의 절 이름을 포함한다. metric 현재값/임계값/이전빌드값/표본수·coverage, 상위 fingerprint3개, 권장 switch, 사건 조회 키를 표시한다. 미관측 시간·최소 표본 미달은 정상0이 아니다.

A2 초기 제안은 로그인 실패율 1% 또는 비교 가능한 이전 빌드 대비 3배, 요청별 2초 초과율 1%, 자동 대처 rate 3배, terminal/kick·1000005는 1건 경보다. **승인 대기 수치안:** 정상 15분 창은 분모 100건·실패 2건 이상, 배포 감시 창은 분모 30건·실패 2건 이상일 때 비율을 판정하고 2시간 누적을 함께 표시한다. heartbeat는 5분 미수신 시 관측 공백 경보이며 서버 종료 판정이 아니다. 정확한 비교 조건·강화값은 [출시 보호 설계](Live_Release_Hardening.md)의 설정 표가 정본이다. 이전 빌드 0/다른 시간대/coverage 누락에 단순 나눗셈을 쓰지 않는다. 새 빌드 최초 관측부터 2시간은 강화된 감시 모드와 15분 비교 리포트이며 기존 빌드와 요청 구성·활성시간 차이를 함께 표시한다.

추가 지시3의 `requestErrorRate`는 **플레이 중 실패 종료한 논리 요청 수 / 처리 결과가 관측된 논리 요청 수**, `clientWaitTimeoutRate`는 **응답 대기 상한을 넘긴 고유 요청 수 / 해당 대기를 시작한 고유 요청 수**다. 시작 수·in-flight·UNKNOWN 수/경과·종료 누락을 따로 표시하고 분모 coverage가 없으면 정상으로 판정하지 않는다. 동일 ID 재전송·재확인을 새 업무 분모로 부풀리지 않는다. 입력 검증 거절, 의도된 사용자 선택/정지, 이미 확정된 보상 연출 시간은 별도 reason으로 분리한다. 2초 표시 초과와 hard timeout도 따로 센다. 두 비율의 초기 제안도 **1% 또는 비교 가능한 이전 빌드의3배**, 위 최소 표본을 적용한다. 단일 경제 무결성 이상·kick은 표본 없이 SEV1이다. 요청 예외는 플레이북2, 대기 timeout은 플레이북3으로 연결한다.

`CLIENT_REPORTED` UI 예외는 위 서버 요청 실패와 구분해 PB3·최대 SEV2로 취급한다(회귀도 경제 SEV1로 승격하지 않음). `occurrenceCount`/`client_recovery_occurrences`는 고정 rule별 화면 자동 대처의 관측 횟수이며 기존 실패율·대기 분모를 변경하지 않는다. 새 필드·metric을 받는 collector reader를 먼저 준비한 뒤 REPORTING을 활성화해야 한다. 클라이언트 원문·오류 문자열·계정 ID는 수집하지 않으며 메모리/HTTP 상한으로 생략된 관측은 `UI.REPORT.OVERFLOW`로 구분한다. 원격 적용과 실제 Discord 전달은 별도 승인·검증 대상이다.

공통 조사 자료는 환경(PUBLISHED/MAKER)·world·build·UTC창·incidentId·stable rule fingerprint·실행 수/실패 수·마지막 heartbeat다. 현재 로컬 분석은 `StartAnalytics.cmd` 또는 `python tools/msw/liveops/analytics.py serve --data "<로컬 분석 SQLite>" --no-browser`의 기술 품질·버전 비교 화면을 사용한다. 새로운 resilience 집계/상태조회는 미구현이며 기존 화면에 있다고 가정하지 않는다. 외부 Oracle 수집기는 MSW 계정 DB 변경 API가 없고 원문 계정 수리는 운영 typed 경로와 별도 승인/감사를 필요로 한다. 비밀 설정·웹훅·경제 raw를 공지/Discord에 붙이지 않는다.

**현재 Oracle 조회 위치:** 승인된 관리 SSH 세션의 `/var/lib/dungeon-liveops/liveops.sqlite`다. Python `sqlite3.connect('file:/var/lib/dungeon-liveops/liveops.sqlite?mode=ro', uri=True)`와 `PRAGMA query_only=ON`으로 연다. `documents`의 `scope`는 `[worldId,environment]` compact JSON, `kind='DE_LIVEOPS_HEALTH'`의 `body.incidents`를 파싱한다. `nativeCode/resolution/operation`으로 고르고 **incidentId를 중복 제거**한다. 저장 카운터는 `(instanceToken,generation,site,methodName,reason)`별 최신값 한 번만 취한다. `alerts`의 state/attempts는 전달 상태이며 사건 수와 합하지 않는다. 전체 body·계정 원문·웹훅은 출력하지 않는다. 이 절은 조회 계약이며 새 resilience UI가 이미 존재한다는 뜻이 아니다.

이번 조회의 재현 입력·최소 결과는 시스템 임시 폴더 `de-resilience-design-e0jilyt4`의 `collector-uncertain-readonly.py` / `collector-uncertain-readonly-result.json`, 해석은 `reviews/uncertain-by-operation.md`다. 조회 시각은2026-10-20 06:10:42.597 KST이며 같은 코드/사유의 고유 사건은 리그 상자1·튜토리얼1이다. 수집 공백·잘린 bucket 때문에 실패율 또는 전 기간1000005 부재를 단정하지 않는다. P1 구현 때 이 조회를 기존 분석 도구의 영구 명령으로 연결하고 실제 `--help`와 출력 schema를 런북에 대체한다.

### 플레이북 1 · 로그인 실패율 급증 — DRAFT

1. **확인(5분):** 빌드·환경·창별 로그인 시도/실패·최소표본·coverage와 상위3개 rule을 확인한다. 49/77은 정적 분류 행 수이며 실제 장애율이 아니다.
2. **즉시 조치:** 새 enforcement/자동 수리가 원인이면 해당 제안 switch를 OFF; 읽기 호환 reader와 원문 보존은 유지한다. 격리 기능을 끄는 것이 더 넓은 readonly로 전환되는지 확인한다.
3. **유저 공지:** 로그인 영향 범위를 확인한 만큼만 아래 발생/조치중 문구로 알린다. 반복 재접속을 해결책으로 요구하지 않는다.
4. **원인 진단:** 수집기에서 leaf code·domain·catalog revision을 대조하고 운영 관리의 계정 조회는 별도 승인 범위에서만 사용한다. 읽기 실패와 missing/new 계정 판정을 분리한다.
5. **패치:** 해당 old-format reader·migration·catalog 규칙을 수정하고 최초 실패 사본/합성 입력을 회귀로 고정한다. 경제 기본값/새 owner ID로 통과시키지 않는다.
6. **검증:** B3 예정 gate와 해당 C 시나리오, 정상 사본 load/save/reload·a23 왕복·ON/OFF·최초응답을 실행한다. 보고 도착/접속 중 해제도 확인한다.
7. **상태 갱신:** 원인을 확인한 fingerprint를 OPEN→PATCHED(build)로 전환하고 승인한 관측창·충분한 coverage에서0건일 때만 VERIFIED. 재발은 REGRESSED.
8. **사후 기록:** RELEASE/INCIDENT 사건에 영향시간·표본·switch revision·패치SHA·검증근거·미확인 범위를 기록한다. 새 배포 승인 전에는 실행하지 않는다.

### 플레이북 2 · kick·terminal 발생 — DRAFT

1. **확인(5분):** terminal/kick 1건도 즉시 확인한다. LOAD_FAILED/WRITE_UNCERTAIN/REQUEST_EXCEPTION, 초기화 전 Loaded/Ready, 요청 종류·예외 위치·terminal 호출 위치를 확인한다. 운영자가 승인한 계정 reset의 의도된 종료와 장애 kick도 구분한다.
2. **즉시 조치:** 원인 writer/enforce를 중지하고 이미 제출한 거래 확인을 유지한다. 계정 session/lease를 만들거나 남은 키를 삭제하지 않는다.
3. **유저 공지:** 실제 접속 영향과 조치 상태만 안내한다. 데이터 복구 완료나 손실 없음은 증거 확보 전 단정하지 않는다.
4. **원인 진단:** incident의 stage/nativeCode/readCode와 원인 rule을 조회한다. stale bootstrap stage를 실제 장애 시점으로 믿지 않으며 UserLeave의 마지막 저장 결과를 함께 본다.
5. **패치:** terminal 경로를 원문 보존+기능 barrier+자동 정산으로 전환한다. 저장 전 예외는 **요청 직전 메모리·dirty·generation**으로 해당 범위만 복원한다. physicalConfirmed를 무조건 덮으면 같은 영역의 앞선 미저장 진행까지 잃으므로 금지한다. shared 부작용/저장 시작/부분 ACK/확정 후 연출 예외를 구분하며 이미 확정한 지급을 원복하지 않는다. 모든 계정 데이터를 못 읽는 상태의 경제 진행은 열지 않는다.
6. **검증:** 동일 failure 주입→kick0(허용된 필수읽기불가 예외는 별도)·독립진행·중복지급0·원문불변·UserLeave·old/new 재로드를 확인한다.
7. **상태 갱신:** PATCHED 뒤 terminal 총수뿐 아니라 해당 rule의 회복 이벤트와 성공 분모를 확인해 VERIFIED/REGRESSED를 판정한다.
8. **사후 기록:** 유저영향/플랫폼 영역/게임 코드 원인을 구분하고, 안전하게 허용한 기능·남긴 barrier·지원조회 키를 사건에 남긴다.

### 플레이북 3 · 2초 초과 비율 급증 — DRAFT

1. **확인(5분):** 요청종류별 입력→첫 응답 p95·2초초과수/처리수·최대값을 확인한다. 최종 저장 확정시간과 서버 native IO시간은 별도다.
2. **즉시 조치:** 새 repair/replay 등 원인 백그라운드 작업의 신규 시작만 중지하고 진행 중 write 확인은 유지한다. 보고/카운터를 먼저 꺼서 증거를 없애지 않는다.
3. **유저 공지:** 지급 처리중과 영향 기능만 표시하며 버튼 연타·재확인·재접속을 요구하지 않는다.
4. **원인 진단:** 계정 업무 대기/처리·encode·nativeIO·report 전송 구간을 대조한다. 수집기 지연이 게임 요청을 동기로 붙잡는지도 본다.
5. **패치:** 2초 뒤 비차단 pending, 소유자별 유한 화면 복구 상한, 늦은 응답의 권위 조회를 적용한다. pcall 실패에도 자신의 busy/spinner/reveal만 해제하며 다른 RESET 소유권을 지우지 않는다. UI 자동 조회 burst는 유한하게, 경제 미확정 재확인은 서버의 낮은 빈도로 계속한다. 완료 전 자산을 다시 쓰도록 허용하는 낙관적 경제 변경은 금지한다.
6. **검증:** 응답 유실·3/10/30초 지연, handler/decode/consumer 예외·timer 생성 실패·화면이탈로2초·소유권·결과1회·추가크레딧을 확인한다. Navigate 완료 뒤 상태를 판정한다. 로그인 서버 최악 시간과 client 복구 창을 같은 정책으로 검증하고 UI 재로드 소진을 사용자의 재접속 요구로 바꾸지 않는다.
7. **상태 갱신:** 동일 rule/요청별 충분한 표본에서초과율 회복을 확인하며 PATCHED→VERIFIED; 소표본은 OBSERVING으로 남긴다.
8. **사후 기록:** first response/settlement latency를 함께 기록하고 2초를 platform IO 취소 보장으로 표현하지 않는다.

### 플레이북 4 · 크레딧 소진(1000005) 발생 — DRAFT

1. **확인(5분):**1000005가 최초 write/read/confirmation 중 어디서 발생했는지와 instance/generation별 Get·Set·기타 누적 delta를 확인한다. 과거7.7값으로 현재 상태를 대체하지 않는다. `SEV2 WRITE_BUDGET_EXCEEDED`는 내부 로그인 쓰기 횟수 기준 초과이며 플랫폼1000005 소진의 증거가 아니다. 이 경보만 발생하면 이미 ACK된 로그인을 유지하고 실제 Get/Set·바이트 수부터 대조한다. `LOGIN_WRITE_BUDGET_OBSERVATION_FAILED`는 비용 관측 자체 실패다.
2. **즉시 조치:** 영향을 주는 신규 경제 업무/불필요 재전송만 제한하고 재확인은 크레딧 회복 주기로 미룬다. 동일 주기 tight loop를 중지한다.
3. **유저 공지:** 저장/지급 지연 안내를 최소화하고 미확정인 자산은 사용제한 범위를 표시한다. 사용자 재시도를 유도하지 않는다.
4. **원인 진단:** 요청량·payload4KB 경계·transaction 배수·사본 중복·설정/권한 조회·재확인 수를 분리한다. 실패 API의 실제 청구량을 host 모델로 확정하지 않는다.
5. **패치:** 중복 Get/Set·새 GUID 사본 반복·고빈도 재시도 원인을 수정한다. receipt 삭제나 장기 대기로 문제를 숨기지 않는다.
6. **검증:**1000005·ACK불명 주입→재전송빈도/중복0/원문보존을 확인하고 동일조건 현재 C11 실제20분을 다시 측정한다.
7. **상태 갱신:** 해당 rule과 전체 quota 관측을 분리해 PATCHED→VERIFIED; 단순 수집 공백을0건으로 세지 않는다.
8. **사후 기록:** 정상 추가Get/Set0, 장애1회/분/세션 누적 비용과 무한 세션 재확인의 총비용은 유한 상한이 없음을 명시한다.

### 플레이북 5 · 카탈로그 기능 차단 — DRAFT

1. **확인(5분):** `CATALOG_INVALID`의 데이터셋/owner·rule·배포SHA·차단된 기능을 확인한다. 로드된 유저 데이터 손상으로 단정하지 않는다. `CATALOG_FALLBACK` 중 `code=PERSIST_CODEC_RELEASED_DICTIONARY_ACTIVE`·`domain=PERSISTENCE_CODEC`는 현 빌드에서도 발생하는 필수 동결 사전 보호 사건이다. 전체 카탈로그 전환이 아니며 정본 alias 오류를 진단한다. 그 밖의 과거 전체 사본 전환 사건은 배포SHA를 확인해 이전 빌드와 구분한다.
2. **즉시 조치:** 서버의 해당 기능 차단을 유지한다. 경제 이상이 확인되면 기존 해당 기능의 신규 업무 스위치를 끈다. 이번 후보에는 전체 카탈로그 사본 전환이나 fallback 스위치가 없다. 동결 저장 코덱 사전과 원문 보호는 끄지 않는다.
3. **유저 공지:** 실제 제한 기능만 점검중으로 안내한다. 전체 계정 데이터 오류로 표시하지 않는다.
4. **원인 진단:** live-base 대비 ID삭제·maxBytes/MaximumStage/멤버수 축소·schema변경·alias(codecId,fingerprint)를 확인한다. `reloadcatalog`는 FeatureCatalog만 reload하며 전체 codec 복구 도구가 아니다.
5. **패치:** 잘못된 정본 CSV/검증 코드를 수정하고 기존 ID·별칭의 저장 해석을 유지한다. 삭제된 정의의 효과나 금액을 추정하지 않는다. 새 codec이면 reader-first로 처리하며 fingerprint 검사를 삭제해 다른 의미로 해독하지 않는다.
6. **검증:** B3 CSVdiff·manifest 행수/MINIMUM·과거 wrapper fixture·잘못된 CSV 주입을 확인한다. 잘못된 시장/리그 표로 독립된 탐험·설정·보호 홈이 차단되지 않고 강퇴0이며, 해당 기능만 거부되는지 검증한다. old/new 왕복과 수정한 정본의 전체 typed/content 검사도 통과해야 한다.
7. **상태 갱신:** 기능 차단 해소와 기존 계정 정상 read/write를 확인해 PATCHED로 표시하고 승인된 coverage 기준 뒤 VERIFIED로 전환한다.
8. **사후 기록:** 실패한 정본 지문·코드 위치·영향 기능·원문 보존·새 검증 결과를 남긴다. 런타임 사본으로 바꿔 해결했다고 기록하지 않으며 유저 원문을 재작성하지 않는다.

### 플레이북 6 · 경제 데이터 격리 — DRAFT

`MAIL.LOGIN.REGISTRY`의 **공유우편 확인 실패**도 이 절로 연결된다. 계정 로그인은 유지되고 캠페인 보상만 기존 최신 레지스트리 확인 전까지 지급되지 않는다. 개인 우편을 초기화하거나 철회를 취소하지 않는다. 일시 오류는 기존 주기의 RECHECK, 문서 손상은 검증된 공유 상태 복구 후 같은 접속에서 재정합한다. confirmationReadCode1000005는 SEV1/PB4로 우선 대응하며, 앞선 timeout 알림이 이 경보를 억제하지 않는다. 메모리 보고 상태만 추가했으며 새 DB 키·스키마는 없다.

`PERSIST.LOGIN.SETTLEMENT`의 **로그인 정산 확인 지연/보호**는 원 run/job·draft·영수증과 관련 영역을 보호하면서 독립 로그인·플레이를 유지하는 사건이다. 이벤트의 `LOAD_FAILED`만으로 `login_failed` 분자를 올리지 않으며 명시적 로그인 결과 counter로 판단한다. 같은 원 거래만 확인하고 포기·환불·새 지급으로 우회하지 않는다. 저장 결과 불명은 PB1, 원시1000005는 SEV1/PB4를 우선 적용하고, 확정된 후속 처리 뒤 **로그인 정산 확인 복구**를 기록한다.

1. **확인(5분):** 유료원장·receipt·wallet의 rule/itemPath와 전체 영향 closure를 확인한다. 실제 금액은 Discord에 포함하지 않는다.
2. **즉시 조치:** 해당 거래/재화 사용·지급과 의존영역 write만 막는다. ITEM_ISOLATION OFF는 안전한 영역 격리로 넓히며 지갑을0으로 만들지 않는다.
3. **유저 공지:** 해당 기능 점검중 안내와 독립 열람/플레이를 제공한다. 피해금액·복구완료를 추정하지 않는다.
4. **원인 진단:** 승인된 ACCOUNT_RAW_READ와 감사권한으로 원문·backupKey·purchase receipt·공유시장/메일 증거를 대조한다. 현재 임의 JSON 수리 메뉴는 없으므로 존재한다고 안내하지 않는다.
5. **패치:** 정답이 유일한 typed repair와 precondition/감사/동일원문 재실행 안전성을 구현한다. amount·owner·first-purchase·미지급 상태 추정 수리는 금지한다.
6. **검증:** 메모리 사본에서 수리→중복실행→저장→동일세션 재로드→old/new 왕복·receipt 보존을 확인한다. 운영 적용은 별도 승인한다.
7. **상태 갱신:** 수리 기록과 대상 rule의 해제 이벤트를 연결한다. 원인패치 없이 수리한 사례는 OPEN/수습 상태로 남긴다.
8. **사후 기록:** 작업자·사유·대상/원문hash·pre/post조건·operationId·audit 결과를 기록한다. 금액 보상은 아래 승인정책과 별개로 결정한다.

### 플레이북 7 · 결과 불명 쓰기 장기화 — DRAFT

1. **확인(5분):** WRITE_UNCERTAIN 사건의 업무 종류·거래 ID·최초 요청·마지막 확인·동결 payload hash·journal/참여 key 상태를 확인한다. 리그 chest는 grantOperationId, 결제는 purchaseId, 시장/우편은 기존 업무 영수증을 대조한다. 대표 사건 `6916e16b317f41a1a54e295ac9636c39`를 LOAD_FAILED로 합치지 않는다. 기록 없음과 read 실패를 분리한다.
2. **즉시 조치:** 신규 replay를 끌 수 있지만 이미 제출된 쓰기의 결과 확인과 barrier는 유지한다. 같은 상자 재추첨·새 거래 ID·수동 재확인 버튼을 만들지 않는다.
3. **유저 공지:** 지급 처리중 배지와 독립 플레이를 제공한다. 완료 전 자산을 사용 가능으로 표시하지 않는다.
4. **원인 진단:** 정확한 완료 상태/정확한 이전 상태/충돌/아직 모름을 journal 및 모든 물리 값으로 구분한다. Core+Resources bundle의 다른 멤버도 포함한다.
5. **패치:** [업무별 설계표](Live_Release_Hardening.md)에 따라 원자 저장·단일 키 Batch·부분 성공 Batch·지연 저장·공유 CAS를 구분한다. 허용된 경우만 동일 문자열·ID로 roll-forward하고 충돌은 증거 보존/운영 수리로 전환한다. Batch 성공 키/generation은 보존하고 공유 문서를 오래된 문자열로 재전송하지 않는다. 경제 상태 미확정에서 원복·추정 보상은 금지한다.
6. **검증:** 실제 commit/ACK 유실, 미commit/무응답, quota, 늦은 응답, UserLeave, 재로드를 독립 포트와 대표 Maker 시나리오로 재현해 중복 0·해제·2초를 확인한다.
7. **상태 갱신:** WRITE_ROLLFORWARD/ISOLATION_RELEASED와 최종 receipt를 연결하고 원인 패치 관측으로 VERIFIED를 판정한다.
8. **사후 기록:** 정산 ID·시도/조회·분당/누적 비용·확정 근거·남은 제한을 사건에 기록한다. 다음 로그인 정산을 동일 세션 해제 검증의 대체로 쓰지 않는다.

### 플레이북 8 · 보고 체계 불통 — DRAFT

1. **확인(5분):** 마지막 heartbeat, 활성 세션/인스턴스 관측, transport/drop count, 호스트 생존 감시를 대조한다. 정상 인스턴스 종료와 서버 불통을 같은 계정 잠금 문제로 보지 않는다.
2. **즉시 조치:** 병목인 신규 상세 전송만 중지할 수 있고 게임·저장 결과는 유지한다. 필요하면 counter는 유지하고 허용 예산 안에서 전송 빈도를 낮춘다.
3. **유저 공지:** 게임 영향이 없으면 사용자 공지는 생략한다. 저장/로그인 영향이 확인된 경우에만 해당 장애 공지를 한다.
4. **원인 진단:** 수집 호스트 상태·기존 `SUPPORT_DISCORD`/ReportDeliveryIssue·로컬 게임 로그를 확인한다. 수집기 자체가 꺼지면 자체 heartbeat 경보도 못 보내므로 호스팅 감시가 필요하다.
5. **패치:** bounded queue/drop counter·HTTP budget·retry_after·비밀 설정 cache 경계를 수정한다. 웹훅/토큰/원문 예외를 로그에 출력하지 않는다.
6. **검증:** 수집기 실패·timeout·Discord 거절·대기열 포화 주입에서 게임 응답/데이터/DB 크레딧 불변, 복구 후 새 event 도착과 drop 기록을 확인한다.
7. **상태 갱신:** 수집 공백을 `UNKNOWN`으로 유지하고 heartbeat 재개 뒤 새 표본으로 PATCHED/VERIFIED를 판정한다. 유실 자료 0건을 근거로 회귀 경보를 해제하지 않는다.
8. **사후 기록:** 공백 구간·실제 drop·확인한 대체 로그·설정 revision·재전송/중복 incident를 남긴다.

### 플레이북 9 · 배포 직후 지표 악화 — DRAFT

1. **확인(5분):** 새 빌드 첫 관측부터 2시간·15분 비교 보고의 동일 지표/분모/coverage와 SEV1 지속을 확인한다. 비교 불가능한 이전 빌드는 N/A로 표시한다.
2. **즉시 조치:** 원인 기능의 신규 동작 switch부터 OFF하고 저장/적용 revision·회복 지표를 확인한다. 해소되지 않으면 아래 rollback 기준표를 적용한다.
3. **유저 공지:** 영향 범위·조치중·다음 안내 시각을 전달한다. rollback 예정과 실제 완료를 구분한다.
4. **원인 진단:** deploy manifest·CSV diff·flag revision·상위 rule·코퍼스 누락을 확인한다. 새 키를 지우거나 운영 계정을 과거 backup으로 덮지 않는다.
5. **패치:** 플래그 해제만으로 안전하면 원인 패치를 준비한다. 그렇지 않고 승인된 기준을 충족하면 검증된 a23 rollback artifact 재게시 승인을 요청한다.
6. **검증:** B3·C·ON/OFF·Maker 후보→a23→후보 왕복과 실제 전환을 재현한다. raw 보존만 한 기존 손상은 구버전이 원래 거부함을 별도 보고하며 full rollback PASS에 포함하지 않는다.
7. **상태 갱신:** rollback을 bugfix VERIFIED로 표시하지 않는다. 원인 rule은 OPEN, 사건은 MITIGATED로 유지하고 수정 빌드 증거를 붙인다.
8. **사후 기록:** 선택 이유·시간 판정/샘플·kill 결과·게시 buildId/SHA·남은 키·후속 정산·공지/보상 여부를 RELEASE 사건에 남긴다.

### 플레이북 10 · 신규 자동 대처 fingerprint — DRAFT

1. **확인(5분):** 새 rule의 eventType·itemPath/valueShape·build·사용자 영향·최소 표본을 확인한다. 경제 관련이면 SEV1로 승격한다.
2. **즉시 조치:** 정상 자동 대처로 영향이 없으면 기능을 유지한다. 수리/격리 오판 증거가 있을 때만 해당 rule switch를 OFF하고 안전 barrier를 유지한다.
3. **유저 공지:** 영향 없으면 생략하고, 기능 제한이 있으면 해당 점검 문구만 표시한다.
4. **원인 진단:** 수집기 rule 집계와 `file:line`/stable rule ID, 출시 형식/corpus를 대조한다. build 포함 event fingerprint와 build를 가로지르는 rule identity를 구분한다.
5. **패치:** 자동 대처 원인을 고치고 최소 재현 사본·회귀를 등록한다. 단순히 경보를 숨기거나 expected 값을 바꿔 통과시키지 않는다.
6. **검증:** 원인 입력의 후보 처리, 관련 정상 형식과 old/new 왕복·ON/OFF·데이터/크레딧/지연/보고 불변을 검증한다.
7. **상태 갱신:** OPEN→PATCHED(수정 빌드)→승인된 N일·관측 coverage 충족 후 VERIFIED, 같은 rule 재발 시 REGRESSED. 수집 누락은 VERIFIED 근거가 아니다.
8. **사후 기록:** 원인·규칙 위치·패치 방향·회귀 ID·관측 조건·남은 미수집 형식을 사건에 남기고 다음 패치 우선순위를 정한다.

### 롤백 판단·재게시 — DRAFT / 미실행

| 상황 | 판단/조치 |
|---|---|
| 원인 switch OFF 후 영향 기능만 안전하게 제한되고 SEV1 해소 | 전체 rollback을 하지 않고 제한 상태에서 패치·검증 |
| 승인한 감시창/최소표본에서 해당 switch 적용 확인 후 SEV1이 5분 지속(승인안) | 검증된 이전 artifact로 rollback 승인 요청. 전파 미확인은 적용 완료가 아니며, 경과시간을 임의 승인으로 보지 않음 |
| 중복 지급·재차감·유료 원장 훼손 또는 추가 경제 손실 가능성이 확인됨 | 신규 경제 업무 즉시 제한·증거 보존. 최소표본이나 5분을 기다리며 rollback/typed repair 판단을 늦추지 않음 |
| 이전 코드가 현재 데이터를 읽지 못함/rollback 미검증 | 재게시 금지. 호환 reader를 유지하는 수정 artifact 또는 안전한 기능 제한으로 대응 |
| telemetry 불통/표본 부족 | 지표 0으로 정상 판정 금지. 대체 로그·호스트 상태를 확인하고 새 경제 writer 확대 금지 |

재게시 순서(승인 후):

1. 통합 candidate·live-base SHA/현재 buildId·flag revision을 기록한다.
2. 원인 신규 writer를 중지하고 in-flight 정산은 유지한다.
3. 격리 worktree의 `24652947abd7d86b168b64341b4d23c81d75ea09` (`live-20261020`) artifact와 **그 기준으로 실행한** 호환성 보고서를 확인한다. a23a64a6/e2ac2768의 과거 결과를 현재 롤백 PASS로 재사용하지 않는다.
4. Maker에서 실제 대상 월드·환경·소스를 확인한 뒤 Stop/Refresh/build와 비공개 검증을 수행한다.
5. 승인된 MSW 게시 절차로 같은 라이브 월드에 이전 artifact를 재게시한다.
6. 새 buildId와 배포 완료를 확인한다.
7. 대표 계정 load/save/reload·receipt/진행 보존·경보/크레딧을 확인한다.
8. 감시 모드를 2시간 유지한다.

**현재 Maker 게시 화면의 버튼/승인 단계와 실제 게시 권한은 아직 검증하지 않았으므로 그 부분을 완료된 조작 절차로 주장하지 않는다.** 구현 단계에서 공식 Maker 절차와 실제 화면으로 채운다.

새 quarantine·복구 표식·journal 키는 삭제하지 않는다. **새 키를 구버전이 무시해도 안전하다는 것은 키 종류별 리허설로 확인한 경우에만 성립**한다. 구버전이 모르는 계정 root 형식을 쓰면 안 되고, 이전 backup으로 계정 전체를 덮어 그 후 진행/거래를 잃게 하면 안 된다. session 키·계정 seed의 순회 삭제는 복구 단계가 아니다.

a23이 원래 거부하던 손상 데이터를 후보가 격리해 받아 준 경우, raw를 보존했다는 이유로 a23에서 정상 플레이까지 보장할 수 없다. gate의 `expectedOldReject`는 원문 보존 검증이며 **rollback 정상 플레이 PASS로 치환하지 않는다.** 이 범위가 남으면 full rollback PASS/전체 배포 준비 완료를 선언하지 않고, 호환 reader 유지 또는 검증된 무손실 수리 방안을 별도 승인받는다.

P3 항목 단위 부분 저장은 이번 배포 검증 대상에서 제외하고 차기 업데이트로 분리한다. 이번 리허설은 손상 core7 영역의 원문 불변·쓰기 차단과 표시용 안전 조회, 독립 정상 영역의 저장, 미확정 거래의 frozen 복원 및 정상 대표 사본의 a23 왕복을 확인한다. 표시용 조회 사본으로 UoW·직접 저장을 실행할 수 없어야 한다. 제거한 부분 writer 전용 테스트의 과거 통과 수를 후보 결과에 합산하지 않는다. 이미 a23이 거부하는 손상 입력은 구버전 정상 플레이 PASS로 치환하지 않는다.

### 유저 공지·보상 정책 — 승인안

| 시점 | 문구 템플릿 |
|---|---|
| 장애 발생 | “[영향 기능] 이용이 지연되는 현상을 확인했습니다. 현재 원인을 확인하고 있습니다. 다음 안내 예정: [시각].” |
| 조치 중 | “[영향 기능]을 점검 중입니다. 이용 가능한 콘텐츠는 계속 플레이하실 수 있으며, 처리 중인 요청은 확인 후 안내하겠습니다.” |
| 복구 완료 | “[시각]부터 [확인한 기능]이 정상 동작함을 확인했습니다. 처리 중이던 요청은 [확인한 정산 범위]까지 확인했습니다. 남은 개별 건은 별도로 확인하겠습니다.” |

공지에도 확인하지 않은 “손실 없음/모든 보상 완료”를 넣지 않는다. 보상 등급 초안은 **영향 없음/5분 미만 표시 지연: 원칙상 안내**, **5~30분 기능 제한: 승인된 고정 무료 자산 template 검토**, **30분 이상 또는 접속/경제 영향: 사건별 별도 승인**이다. 시간 기준·대상 조건·정확 수량·발송 한도는 아직 승인받지 않았으며 자동 발송하지 않는다. 확인된 미지급 원 거래는 동일 거래 정산이 우선이고, 별도 장애 보상으로 원 지급 상태를 추정하지 않는다.

실제 발송은 운영 관리→전체 계정에서 대상 선택→**개인 보상**→등록 자산/수량/무료·유료 구분/사유 검토→**보상 검토**→**보상 우편 보내기**(`OperatorCompensationMailLogic`)를 사용한다. GENERAL_MAIL_WRITE와 해당 flag가 필요하다. **recipient+deliveryId 동일성**과 고정 payload/actor/template 일치가 멱등 경계다. 미리보기마다 새 deliveryId가 만들어지므로 응답 유실에 새 미리보기로 재발송하지 않고 기존 case/incident·operationId·deliveryId를 조회한다. QUEUED/DELIVERED/CLAIMED를 구분한다. incident별 stable 보상 binding은 추가 설계이며 현재 clientActionId만으로 장애별 1회 보상이 보장되지 않는다. 보상 큐·감사는 DB 크레딧을 사용한다.

### 리허설 기록 — 새 확장 전체 NOT_RUN

자동 출정 G9는 `SupportPublishEphemeralAutoRuntime`의 false·활성화 직후 예외를 주입한다. 원 job/token/session·장비 예약·에너지 차감이 유지되고, 다른 PendingJobs 행은 변경되지 않아야 한다. OFF 동안 보존하고 ON 뒤 동일 runtime만 활성화한다. 원 header 교체는 requiresRepair로 멈추며 재차감·추정 환급·새 job 생성이 없어야 한다. UI15의2초 해제와 원 표준/연습 출정 완료 후 읽기만 확인한다. 서버10·클라이언트20 호스트 PASS와 a23 header 비교는 Maker 롤백·전체 장애 재현을 대신하지 않는다.

수동 출정 G8 리허설은 이미 deferred commit된 `PublishEphemeralRuntime`의 false·활성화 직후 예외를 주입한다. 원 run/token·장비 예약·에너지 차감이 한 번만 유지되고, ROLLFORWARD/RECHECK OFF 동안 draft가 남으며 ON 뒤 동일 runtime이 계속되는지 확인한다. 리그는 원 입장의 started 후처리까지 확인한 뒤 UI22가 해당 요청 결과만 관측해야 한다. 원 header/token 교체 시 재생성이나 강퇴 대신 requiresRepair 및 경보가 남아야 한다. 서버13·클라이언트14의 호스트 결과와 실제 Maker 결과를 분리한다.

통합 후 수동 정산(UI18/19)은 `SHOW_MANUAL_SETTLEMENT`의 실제 진입과 `ClaimResult` 응답 유실을 재현한다. 2초 내 `SETTLEMENT_CLAIM` 가림 해제·닫기 가능, 원 claim 전송 1회, 10초 이내 본부 복귀를 로그로 확인한다. 정상 응답은 기존 보상 목록/연출·리그 결산·성장 선택으로 이어져야 한다. 늦은 확정 후에는 원 ID의 metadata와 `RequestObserveManualClaim`만 허용하고 이미 닫힌 화면의 재개방·중복 지급이 없어야 한다. 관측 switch OFF와 dispatch 누락에서도 화면 복귀를 확인한다. 호스트 전용14·기존 보상연출17 및 route19의 검증을 Maker 결과로 대신 기재하지 않는다.

| 플레이북 | 결과 | 경보 수신→switch→해소 시간 | 실제와 런북 차이·근거 |
|---|---|---|---|
| 1 로그인 실패율 | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| 2 kick·terminal | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| 3 2초 초과 | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| 4 1000005 | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| 5 catalog invalid 기능 제한 | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| 6 경제 격리 | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| 7 결과 불명 장기화 | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| 8 보고 불통 | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| 9 배포 악화 | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| 10 신규 fingerprint | NOT_RUN | 미측정 | clean feature/live4 통합 후 Maker |
| Maker 후보→a23→후보 rollback | NOT_RUN | 미측정 | 호스트 과거 4건과 구분 |

실행 후에만 PASS/FAIL로 바꾸고 시나리오별 최초 응답 ms·Get/Set 모델/실측 구분·미확인 항목을 붙인다. 반복 로그/중간 사본은 시스템 임시 폴더, 실제 재사용 입력은 fixtures, 회귀는 tests에 둔다. 선택 근거만 [ReviewEvidence 보관 기준](ReviewEvidence/README.md)으로 연결하며 새 날짜별 런북을 추가하지 않는다.

야간 자동 보호는 **별도 승인 전 미구현**이다. 장점은 SEV1의 신규 경제 writer를 빨리 제한하는 것, 단점은 소표본/관측 공백 오판과 자동 OFF의 연쇄 기능 제한이다. 도입하더라도 허용 목록 writer만 OFF, 자동 ON 없음, reader/receipt/정산 보존, 감사·운영자 알림·수동 복구를 필수로 한다.

### 원자 저장·결제 오류 대응

- 저장 여부가 불확실한 오류·누락 ACK·예외에서는 영향을 받는 물리 키와 경제 업무의 저장 gate를 유지한다. 후보 `7e1ce194`의 리그 상자는 제한된 자동 재확인과 다음 정상 로드의 저널 정산을 지원하지만, 확인 횟수 소진 뒤 접속 중 계속 복구하는 경로는 위 DRAFT의 미구현 범위다. 재접속을 해결책으로 요구하지 않으며, 메모리 롤백본을 임의 저장하거나 영수증을 삭제해 재지급하지 않는다.
- `RunAccountOperation`이 RPC·정기 지급·구매 콜백을 직렬화한다. 종료 시 `Closing`으로 신규 작업을 차단하고 `FlushOnLeave`가 최대 30초 대기 후 남은 dirty 집합을 다시 저장한다. 시간 초과·실패를 무시하지 않는다. 이 경계는 한 서버 세션 내부이며 강제 종료·서버 간 배타권의 보장은 아니다.
- 과거 `LEGACY_PARTIAL` 결제 누계는 확인 가능한 영수증 합계다. 실제 과금 총액으로 단정하거나 `COMPLETE`로 덮지 않는다. 누락 증거는 플랫폼 결제 기록과 별도로 대사한다. 전체 수집은 `PaidCrystalV1:*` 키와 고정 legacy 보관분을 함께 대상으로 하며 자동 내보내기·리셋·환급 도구는 미구현이다.
- 필드·보존·이관 순서는 [부록 02 §4.3~4.7](../GDD_Appendices/02_DB_Table_Spec.md#43-영구-결제-증거와-저장-확장), 실결제·응답 유실 시험은 [Private Release 매트릭스](Private_Release_Verification.md)를 따른다.

### 이적시장 미완료 거래 복구

`TransferMarketPeriodicLogic`는 서버 인스턴스마다 한 작업으로 `MARKET_SETTLEMENT_INTERVAL_SECONDS`(기본90초,90~600초)를 사용한다. 시작 시각만 무작위로 분산한다. 운영 화면의 기능 설정에서 `RESILIENCE_MARKET_SLOW_POLL_ENABLED`를 true로 적용하면 `MARKET_SETTLEMENT_SLOW_INTERVAL_SECONDS`(기본180초)를 선택한다. 숫자는 카탈로그에 있고 실행 중에는 기존 boolean override로 두 값을 선택한다. 새 타이머나 플래그 전용 조회를 만들지 않는다. 이전 실행과의 최소 간격을 검사하므로180→90 전환 직후에도90초 안에 주기 읽기를 반복하지 않는다. 접속자0명·주기 스위치OFF는 I/O0, 변경 없는 REFRESH는 write0, CAS 충돌은 같은 주기에서 재시도하지 않는다. 성공한 정산 상태와 이 서버의 입찰/수령/방출 CAS 결과는 메모리 snapshot을 교체한다. 배지 요청은 이를 읽고 변경된 접속자에게만 push한다. 시장·우편함 열기/닫기의 기존 정산과 실제 시장 UI/입찰/수령의 fresh read는 유지한다.

주기 비용은 승인된 서버별 고정 예산이다. 읽기1회 약3크레딧이면90초에서2 Get 크레딧/분/서버,180초에서1이다. 권한이 있는 운영자가 기존 플래그 변경 사유·확인을 거쳐 적용하고, 적용 revision/증거와 서버의 `GetIntervalSeconds()` 및 연속 주기 읽기의 간격을 대조한다. ON은 권위 문서 재조회 뒤 반영되며 알림 유실 시 기존300초 reconcile로 보완하므로 모든 서버의 즉시180초 전환을 가정하지 않는다. OFF는 기본90초로 복귀한다. 긴 주기는 자동 배지 반영 지연도 늘린다. SDK 청구·실제 전파 시간은 통합 Maker에서 측정한다.

**승인된 실패 경보:** 일시 코드1000001/1000004/1000006은 연속3회 실패 시 경보한다. 디코드 실패·조각 누락, `MARKET_STORAGE_CAPACITY`, `MARKET_CATALOG_INVALID`, 1000005는 첫 발생 즉시 경보한다. CAS 충돌·접속자0명의 skip은 실패에 합산하지 않는다. 수집기는 world+environment+alert code를 기준으로30분 동안 같은 Discord 경보 한 건을 갱신하고, 발생 횟수·서로 다른 서버 수를 누적한다. server/build별로 중복 경보를 만들지 않는다. 1000005는 `SEV1 PB4 크레딧 소진`, 카탈로그 오류는 `SEV2 PB5 카탈로그 기능 차단`, 나머지 정산 실패는 `SEV2 PB7 결과 불명 쓰기 장기화`로 메시지 첫 줄에서 안내한다. 즉시 경보 조건과 SEV 등급은 별개이며, 실제 경제 이상·다수 접속 장애가 확인되면 SEV1로 올린다. 조치·경보 누적은 로컬 fake transport 검증이며 실제 채널 리허설은 미실행이다.

- UI의 실패 응답만으로 환불하지 않는다. 로컬 `DEBITED` 금융 의도와 전역 operation의 매물·금액·소유권 지문, COMMITTED/COMPENSATED 결정을 대조한다. 계정 ACK 뒤 공유 처리만 실패해도 기존 background continuation이 자동 재개하며 로그인/시장/우편 복구 경로를 유지한다. 새 로그인의 발견은 clean·비격리 Resources/Characters/PendingJobs에 이미 저장된 의도·ACK 표식·수령 pin만 사용하고(구형 방출 outbox 행은 게시 없이 로컬 ACK만 한다) 추가 native 조회를 하지 않는다. 미해결 상태를 추정 환불하거나 새 입찰/수령 요청으로 바꾸지 않는다.
- `market_continuation_contract_regression.py`는 합성 native RAM 포트에서 실제 애플리케이션/UoW/coordinator와 스케줄러 콜백을 결합한다. 입찰·환불·낙찰·방출의 계정 UNKNOWN, 계정 ACK 후 공유 실패, 확인 읽기1000006, OFF/dirty/격리, 새 host owner hydration, 실제 a23 시장 storage writer의 CAS 경합을 검사한다. 새 host owner는 전체 Maker 로그인·계정 롤백과 다르며, 90초 주기 예산·다중 서버 실측을 대체하지 않는다. 오래된 boolean 환불 영수증의 미ACK 여부는 추정하지 않고 기존 fresh 조회로 정산한다.
- 전역 결정을 확인하고 로컬 결과를 저장한 뒤 ACK한다. 미확정 입찰·ACK 전 기록·환불 영수증·방출 outbox는 일반 이력 정리 대상에서 제외한다. 방출(2026-10-21~)은 전역 시장을 쓰지 않는 계정 단독 UoW다. 실제 대원 제거를 확인한 뒤 같은 저장에서 이적 보상금(`market-release-payout:*` 영수증)을 지급하며, 새 outbox·매물을 만들지 않는다. 공용 lastActionId를 방출 중복 증거로 사용하지 않는다.
- 용량 부족을 해결하려고 미완료 거래·미수령 권리·영수증을 삭제하지 않는다. CAS head는 일반 49,968 bytes·복구 50,000 bytes 한도를 지키며 큰 논리 상태는 `MARKET_PARTS_1` 불변 조각으로 저장한다. 최초 전환 원본 v1 백업은 남기고, 조각 누락·손상·부분 저장을 빈 시장으로 덮지 않는다. 분할 후 롤백에도 새 reader를 유지해야 한다. 원본 백업은 복구 조사용이며 이후 성립한 거래를 버리고 과거 상태로 되덮지 않는다. 장애 조사에서는 새 변경 요청을 제한하고 저장 증거를 대조하되 원문 개인 식별자·전체 저장 JSON을 콘솔에 남기지 않는다.
- 새 입찰 의도는 대상 `listingVersion`을 비교하며 다른 매물·우편의 전역 revision 증가만으로 보상하지 않는다. 해당 필드가 없는 구형 의도는 종전 `marketVersion` 비교를 유지한다. 경쟁 입찰 환불은 우편 수령으로만 새 지급하고, 이미 지급된 영수증은 공유 ACK만 복구한다. 일괄 환불은 기존 Resources 바이트 한도 안에서 묶음별 저장/ACK하며 뒤 묶음이 실패해도 앞선 지급을 되돌리지 않는다. 확정 CAS 충돌의 미게시 새 조각은 회수하지만 불확실 결과·재사용 조각·원본 백업은 보존한다. 삭제 실패 경고 `UNPUBLISHED_PARTS_PENDING`는 거래 결과와 별도로 조사한다.
- 구형 방출 매물은 시장 REFRESH의 `RetireLegacyUserListings`가 정리한다. `RELEASE_PENDING` 예약과 입찰 없는 `LISTED` 유저 매물은 권리 없이 `DELETED`로 닫고, 입찰이 성립한 경매는 마감까지 정상 정산한다. 계정에 남은 구형 방출 outbox 행은 `ReconcileReleaseOutbox`가 게시 없이 로컬 ACK만 한다. 부분 staging 실패의 확인된 성공 키는 회수하되 성공 여부가 불명확한 키는 보존한다. Resources 완료 입찰 이력은 바이트 기준도 적용하고 신규 차감은 warnBytes 안에서만 시작한다. 운영자 MARKET 초기화가 미완료 입찰 정산 실패 시 보류되는지도 확인한다.
- 첫 전역 key의 동시 초기화, 서로 다른 서버의 CAS, 저장/ACK 전후 중단은 게시 환경에서 검증해야 한다. 호스트 대역의 성공을 실제 `UpdateAndWait` 동작 확정으로 쓰지 않는다. [저장 계약](../GDD_Appendices/02_DB_Table_Spec.md)과 [복구 상태 전이](../StateMachine_Matrix.md)를 함께 확인한다.

## 챔피언십·연맹 장애

- 추가 리뷰(2026-10-02): 시즌 전체의 최근 20개 제한이 다른 참가자의 최신 리플레이를 제거하던 문제를 25개 결과로 재현했다. `ChampionsMatchDomainLogic.PruneReplayBundles`는 실제 참가자별 최신 참조를 보호하고 남은 이력만 정리한다. 공동 viewer·AI·기존 인덱스 복구·저장 후 신규 환경 재로드를 포함해 전용 회귀 17건 통과. Maker 입력 `tools/msw/fixtures/champions_replay_retention_server.lua`로 `VERIFY_REPLAY_RETENTION owners=25 latestPreserved=25 legacyIndexRepaired=true metadataOnly=true`를 확인했다. 이 입력은 독립 메타데이터만 사용하며 실제 시즌·아카이브·계정을 수정하지 않는다. 검사 구간 실행 오류 0, 빌드 오류 0·경고 72건이다. 기존 리플레이 회귀 1건도 통과했다. 게시 다중 계정 검증은 여전히 별도다.
- 코드 리뷰 보완: 조회 실패가 시즌 초기화 카운터를 먼저 소비하던 순서를 수정했다. 알림 기반 조회의 응답 유실과 등록/대기열/편성 응답 시간 초과도 자동 조회로 재확인한다. 명령은 자동 재전송하지 않으며 늦은 응답은 폐기한다. Maker UI 입력 `tools/msw/fixtures/champions_shared_refresh_client.lua`는 실제 명령을 보내지 않고 클라이언트 응답 대기 상태만 주입해 중복 차단·시간 초과 후 읽기 전용 복구를 확인한다. `OPEN_CHAMPIONS` 전환과 첫 조회가 끝난 뒤 실행한다.
- 리뷰 후 검증(2026-10-02): 최초 조회 장애와 idle 화면의 조회 응답 유실을 수정 전 실패로 재현했다. 수정 뒤 전용 회귀 13건·UI 컨텍스트 회귀 5건 통과. Maker에서 `VERIFY_ACK_TIMEOUT duplicateBlocked=true commandRetired=true readOnly=true` 뒤 실제 GetSeason 응답으로 `VERIFY_ACK_RECOVERED needsRefresh=false uncertain=false pending=nil`을 확인했다. 네이티브 시즌 생성·중복/오래된 쓰기 거절 검사도 다시 통과했고 검사 키를 정리했다. 변경 경로 실행 오류 0·빌드 오류 0이며 기존 경고는 75건이다. 게시 다중 계정 검증과 전체 출시 감사의 미통과 항목은 별도로 남는다.

- **릴리즈 최대 플레이어 수는 1명**으로 설정한다. 챔피언십 6인 매칭은 공용 DataStorage의 경기 단위이며 같은 인스턴스 입장을 요구하지 않는다.
- `ChampionsSeasonPartStorageLogic`은 `DE_CHAMPIONS_INIT_V1`을 시즌 문서 최초 생성에만 사용한다. `SEASON_INITIALIZATION_PENDING/UNCONFIRMED`이면 실제 manifest 존재와 초기화 요청 완료 여부를 먼저 확인한다. 불확실한 Set이 남아 있는 상태에서 카운터를 삭제·재설정하지 않는다. 최초 작성자가 크레딧 거절(1000005) 뒤 재시도 성공 전에 나가면 퇴장 저장 후 시즌 키 부재를 다시 확인하고 카운터를 0으로 되돌린다(`DE-CHAMPIONS LEAVE_INIT_RELEASE`). `INIT_RESET_FAILED`·`INIT_RESET_SKIPPED` 경고가 남은 주에 모든 시도가 `SEASON_INITIALIZATION_PENDING`이면 해당 시즌 키의 manifest 부재를 확인한 뒤에만 카운터를 수동으로 되돌린다. 계정 세션 잠금이나 서버 수명 관리로 확대하지 않는다.
- 회귀: `python tools/msw/tests/league/champions_cross_instance_regression.py`. Maker 네이티브 저장 확인: `tools/msw/fixtures/champions_shared_storage_server.lua`를 `server_main`에서 실행하고 `VERIFY_NATIVE_SHARED` 및 정리 로그를 확인한다. 이 입력은 Maker에서만 고유한 검사 키를 사용한다.
- 게시 확인: 최대 인원 1로 접속한 서로 다른 계정의 대기열 합류·동일 경기 ID·편성 제출·자동 결과 갱신·재접속 리플레이를 확인한다. 호스트의 분리 Lua 환경·Maker 단일 인스턴스 검증을 실제 다중 게시 인스턴스 검증으로 보고하지 않는다.
- 검증 기록(2026-10-02): 전용 회귀 9건 통과. 네이티브 저장소를 대역으로 둔 분리 Lua 환경 6개에서 실제 작성된 매칭·제출·CAS 충돌 재적용·3라운드 종료·신규 환경의 리플레이 조회를 실행했다. 전투 계산 자체는 결정론적 대역이다. 기존 챔피언십 규칙 4건·리플레이 1건도 통과했다. Maker는 `GetAndWait`의 `0 + nil` 부재 반환, 최초 생성·중복 생성 거절·오래된 CAS 거절과 검사 키 정리를 확인했다. `OPEN_CHAMPIONS` 전환 완료 뒤 서비스 이벤트 수신→클라이언트 재조회 경로를 확인했다. 빌드 오류 0이며 실제 게시된 다중 인스턴스 전달·다중 계정 확인은 남아 있다. 전체 출시 감사는 구조 한도·미등록 기존 클래스·전투·UI QA 실패로 미통과다.

- 진행 중 Run과 등록 snapshot의 ruleVersion은 변경하지 않는다.
- snapshot pool 장애는 개인 13개 도메인 저장을 롤백하거나 수정하지 않는다.
- 연맹 보상은 사용자별 claim을 독립 재시도하며 전역 ACID/exactly-once를 주장하지 않는다.
- ranking은 정확한 순위 보상 대신 확정된 score 구간 보상을 사용한다.

## 보안·개인정보

- RPC는 sender, PlayerComponent.UserId, ProfileCode ownership, state, version, action ID를 검증한다.
- client에는 private UserId, DataStorage key, seed, 미발견 정보, 전체 장비 내부값을 보내지 않는다.
- 로그에 ProfileCode, token, 전체 save JSON을 남기지 않는다.
- 모든 Server RPC의 선언 Logic과 `RequestRateLimitData.logicName`을 대조한다. `SetServerFunctionRateLimitForLogic`의 함수별 제한과 총량 제한을 Room당 한 번 등록하고 계정별 로컬 token bucket도 같은 정책을 적용한다. Component 대상 등록으로 대체하지 않는다.

## 예산

값은 참고용이다. 판단·변경의 정본은 아래 **소유 데이터셋·키 또는 명시한 구현 경계**다. 코드의 저장·복구 한도를 밸런스 CSV 값으로 간주하지 않는다.

| 항목 | 소유 데이터셋·키 | 현재 값 | 성격 |
|---|---|---:|---|
| 전투 replay cue 상한 | `CombatRuntimeRuleData` · `MAX_CUES` | 1024 | 권위 cue 보존 상한 |
| 전투 cue 비상 예약 | `CombatRuntimeRuleData` · `CUE_CRITICAL_RESERVE` | 256 | `DAMAGE`·`DEATH`·`END` 등 필수 cue 슬롯 |
| 전투 cue 드롭·강등 | `HeadlessCombatResultLogic` + 위 키 | `droppedCues=0`, `budgetOk=true` 필수 | `droppedCues > 0` 또는 `budgetOk=false`는 릴리스 차단. 연출 전용 cue 강등(`degradedCues`)은 허용 |
| 자동 탐험 결정 기록 | `AutoExplorationScalarRuleData` · `AUTO_MAX_TRACE` | 128 | 자동 시뮬에 보존하는 결정 trace 행 상한 |
| 수동 런 저장 결정 기록 | `ExplorationNumericRuleData` · `MANUAL_DECISION_TRACE_MAX_ROWS` | 256 | 수동 탐험 run에 영속하는 trace 행 상한 |
| 자동 시뮬 스텝 | `AutoExplorationScalarRuleData` · `AUTO_MAX_STEPS` | 800 | 자동 탐험 1회 시뮬레이션 최대 스텝 |
| 수동 명령 후 NPC 진행 | `ExplorationNumericRuleData` · `MANUAL_RUN_ADVANCE_MAX_STEPS` | 500 | 수동 탐험에서 명령 1회 후 서버가 진행하는 최대 스텝 |
| Server RPC 함수별 제한 | `RequestRateLimitData` | 실제 선언과 동일한 행 집합의 `maxCalls`/`refillPerSecond` (현재 179행; manifest EXACT 179) | functionName/logicName 1:1 매핑, native 및 계정별 로컬 제한에 같은 정책 적용 |
| Server RPC 총량 제한 | `PersistenceRuntimePolicyData` · `RPC_TOTAL_MAX_CALLS`/`RPC_TOTAL_REFILL_PER_SECOND` | 용량 80 / 초당 40 충전 | 함수별 한도와 별도로 적용. 계정 요청 FIFO 대기는 최대 16개 |
| 개인 도메인 저장 상한 | `PersistenceRuntimePolicyData` · `DATASTORAGE_SET_MAX_BYTES` | 300000 | MSW DataStorage set UTF-8 문자열 공식 상한 |
| 수동 미확인 전투 기록 | `ExplorationBattleReplayPersistenceLogic.Prepare` | 290000 bytes | JSON-safe 정규화 후 검사. 초과 시 결과 공개 차단 |
| 자동 진행·전투 이력·대형 정산 본문 | `ExplorationCheckpointStorageLogic` | 청크당 280000 bytes / 기록당 최대 8개 | UTF-8 경계 분할, 누락·총 바이트·코덱 검증. 정산은 290000 bytes 초과 시 manifest 사용 |
| 자동 UI 복구 | `LiveAutoExplorationUILogic.ScheduleRecovery` | 2/4/8초 뒤 최대 3회 | STEP 정지·서버 재조회, 조회 성공만으로 횟수 초기화하지 않음 |
| 일반 공유 저장 payload 상한 | `SharedStoragePolicyData` · `MAX_PAYLOAD_BYTES` | 32768 | 개인 13개 도메인과 별개. 챔피언십 아카이브·시장은 전용 경계 적용 |
| 챔피언십 아카이브 | `ChampionsReplayArchiveStorageLogic` | manifest + 최대 19개 조각 | UTF-8 바이트 분할·전체 키 원자 저장. 상세 계약은 부록 18 §18.3 |
| 시장 저장 payload | `TransferMarketStorageLogic` | 일반 49,968 / 복구 50,000 bytes | 버전 갱신에 32 bytes 예약. 미완료 거래 삭제로 크기를 맞추지 않는다 |
| 개인 저장 크기 | `PersistenceDomainData` 및 SaveCoordinator 계측 | 13개 도메인별 측정 | 과거 8-key/~5000 bytes 관측을 현행 용량으로 재사용하지 않는다 |
| 저장소 로드 재시도 | `PersistenceRuntimePolicyData` · `LOAD_RETRY_MAX_ATTEMPTS` | 3 | ProfileCode·구 UserId 주소의 일괄/페이지 읽기 실패에 같은 총 시도 상한 적용. 크레딧 소진(1000005)·대기 비활성화는 재시도하지 않음. 저장 CAS 재시도는 별 경로 |

## 출시 전 확인(미결 과제)

2026-09-11 통합 코드 `59fdece9`의 병합 검증 기준 전체 게이트는 **실패 532건·경고 118건**이다. 7월 종결 판정은 당시 이력이며 현재 출시 준비 완료를 뜻하지 않는다. 현행 지표는 [아키텍처 감사 보고서](../Architecture_Audit_Report.md) §2, Maker 검증 범위는 [통합 검증 기록](../../Archive/Operations/20260911/Develop_UI_Merge_Verification_20260911.md)을 따른다.

| 항목 | 관리 주체 | 확인 방법 |
|---|---|---|
| 레거시 persistence 코덱 sunset | `tools/msw/codec_sunset_status.cjs` | **종결 (2026-07-28)**. `operationalGate="SUNSET_COMPLETE"`, `legacyDecoderPresent=false`가 매 게이트 실행에서 재확인된다. 이 값이 뒤집히면 게이트가 실패한다 |
| `PlayerResource` 에너지·지갑 행위 로직 이관 | `Docs/Architecture_Audit_Report.md` §9 | **종결 (2026-07-27)**. 추가 이관 불필요로 판정 |
| 튜닝 후보 기준선 | `tools/msw/audit_baseline.json` | 2026-09-27 실측 1,491 / 기준선 143으로 실패(표현·플랫폼 계약 분류 정정 후). 과거 종결 수치를 재사용하거나 기준선을 올려 통과시키지 않는다. 남은 후보는 [하드코딩 정리 계획](../../Archive/DungeonExplorers_Hardcode_Tuning_Cleanup_Plan_20260927.md) H3·H4에서 이관한다 |

## 문서 보관 규칙

회차 검증 기록은 최근 2회차의 요약·대상·한계만 `Docs/Operations/Private_Release_Verification.md` 본문에 유지한다. 상세 결과는 `Archive/Verification/<주제>_YYYYMMDD.md`, 여러 기능을 함께 다룬 작업 보고는 `Archive/Operations/<보관일>/`에 두고 연결한다. 이전 회차에서 아직 유효한 미결 검증은 현행 매트릭스에 남긴다.

종결된 계획·집행·복구 문서는 `Archive/`로 보관하고 `Docs/`에는 정본만 남긴다. 보관 규칙:

1. 파일명에 보관 기준 날짜를 `_YYYYMMDD`로 붙인다 (예: `Codec_Sunset_Execution_Plan_20260728.md`).
2. `git mv`로 옮겨 이력을 보존한다.
3. 문서 상단에 아카이브 배너를 넣는다 — 보관 사유, **지시문 재실행 금지**, 현행 정본 링크.
4. 보관 문서에서 **여전히 유효한 규칙은 정본으로 이관**한다. 아카이브를 뒤져야 규칙을 알 수 있는 상태로 두지 않는다.
5. `Archive/README.md`의 목록과 "살아남은 규칙이 어디로 갔는가" 표를 같은 커밋에서 갱신한다.

`Docs/`의 기본 정본은 다음과 같다: `Architecture_Guide.md`(규칙) · `Architecture_Audit_Report.md`(실측·미결) ·
`Hardcode_Tuning_Exceptions.md`(예외 등록) · `Asset_Management_Guide.md`(콘텐츠 교체 절차) ·
`GameDesignDocument.md`(+ `GDD_Appendices/`). 전투 요약은 [GDD §5](../GameDesignDocument.md#5-전투와-결과-정산-요약), 상세는 기존 부록 10·13·14·16·17·18의 담당 절에 통합한다. 최초 외부 참고 분석은 [부록 18 §14.11](../GDD_Appendices/18_Technical_Design_Document.md#1411-최초-auto-battler-참고-분석-2026-08-31-이력)에 날짜와 함께 보존하며 현재 구현 계약과 구분한다. 실행 지시서는 수명이 끝난 뒤 보관하고 날짜가 있는 검증 결과를 현재 실행 결과로 소급해서 바꾸지 않는다.

PC/mobile 가독성, SafeArea, focus order, 색각 비의존 표현과 장시간 Private Release soak를 출시 전 확인한다.

인트로만 다시 확인하려면 같은 콘솔에서 `intro`(별칭 `intro.play`, `introreset`)를 실행한다. 메인 안내 버튼은 제거되었다. 이 명령은 튜토리얼 단계나 지급 세대를 바꾸지 않는다. 성공 로그는 `DE-INTRO REPLAY_COMMAND → QUEUED source=COMMAND → START → NODE script=INTRO_1`과 `TRANSITION_DONE action=OPEN_DIALOG ... screen=DIALOG`다. 신규 계정 자동 재생은 `QUEUED source=FIRST_LOGIN`, `PRESENTED_SAVED`로 구별한다.

### 세션 기능 검증 — 화면 종료·치료소·테스트 도구 (2026-09-14)

화면 진입은 [런타임 UI 검증](Runtime_UI_Verification.md)의 Navigate와 전환 완료 로그 규칙을 따른다. 아래는 재검증 절차이며 전체 항목의 실행 완료를 뜻하지 않는다.

| 대상 | 조작·확인 기준 |
|---|---|
| L 화면 | 좌상단 `<`와 ESC의 복귀가 같고 HOME에서 멈춘다. 탐험 준비의 던전→대원 선택처럼 L 경로가 두 단계 이상이면 오른쪽 홈 버튼으로 HOME에 바로 돌아온다. |
| 탐험 진행 | MANUAL_DUNGEON·AUTO_REPLAY·NODE에는 뒤로가기·홈을 표시하지 않는다. ESC는 열린 보조 창만 닫는다. |
| M·S 창 | M은 우상단 X, M·S는 바깥 클릭과 ESC로 최상위 창을 닫는다. 창 내부 빈 공간 클릭은 유지하며, 확인·구매를 대신 실행하지 않는다. |
| 치료소 | `OPEN_LIFECYCLE` → `MODAL/LIFECYCLE`. 빈 슬롯 +→대원 선택→확인 뒤 선택한 1~5 자리에 치료 작업과 작업 비용 스냅샷(등록 무료)이 함께 반영된다. 점유 자리 재등록·6번째 등록은 거절한다. 완료 수령·취소 후 해당 자리가 비는지 확인한다. |
| 시설 강화 | `OPEN_SCOUT` 및 치료소의 우측 하단 업그레이드 팝업에서 보유/필요 재료를 비교한다. Lv1→2는 스카우트 메소 30,000·하급 광석 100, 치료소도 메소 30,000·하급 광석 100이다. 팝업 상단에 현재→다음 레벨 효과가 표시되는지 확인한다. Lv5→6부터 원정대 레벨 10·20·30·40·50(Lv9→10)이 필요하며 미달이면 `EXPEDITION_LEVEL_LOW`로 거부되고 팝업 확정 버튼이 비활성이다. 팝업 X·바깥·ESC는 확정 없이 팝업만 닫는다. |
| 창고 재료 | `OPEN_MANAGEMENT` → 창고(GROWTH_ITEMS) → 재료(MATERIAL). 광석 2종·희귀 자원 수량이 지갑과 일치하고 마나석 3종은 목록에 없다. 기존 마나석 잔액은 로드 후 0이며 정리로 메소가 증가하지 않는다. |
| 제거 기능 | 치료소에 교관 해제·승급 인장·초월 핵을 표시하지 않는다. |

Maker HOME의 미니게임 테스트는 종류 선택→스탯(1~9999 정수)·등급·테마 설정→설정 적용→테스트 시작 순서다. 채광은 힘·감각, 자물쇠는 감각, 쇠창살 경로·화살 회피는 민첩·감각을 설정한다. `DE-MINIGAME_TEST CALCULATED/PREVIEW/START/COMPLETE`로 요청·실행을 구분한다. 설정 변경 시 이전 미리보기를 무효화하며, 실행 중 ESC는 테스트 타이머 정리 후 선택창으로 돌아간다. 실제 대원·보상·탐험은 변경하지 않는다.

운영자 콘솔에서 `invasion`(별칭 `invasionnext`, `invasion.next`)을 입력하면 `DE-INVASION TEST_ARMED remaining=1`이 남는다. 이후 정상 출발한 수동 또는 자동 탐험 한 번에 `TEST_ATTACHED firstTick=1`과 `DE-INVASION START ... tick=1 forced=true`를 확인한다. 신규 자동 탐험은 `RUNNING` 진입 후 정상 `AUTO_STEP`으로 첫 진행 틱까지 진행한다. 출발 응답만으로 침략 시작을 확인했다고 하지 않는다. 반복 명령은 예약을 누적하지 않고 출발 실패·중복 요청은 예약을 추가 소비하지 않는다. 다음 탐험부터 기본 확률로 돌아간다. `intro`·`invasion`·`leagueticket`·`reloadcatalog`는 FEATURE_ADMIN 권한과 Maker 전용 제한을 사용한다.

## 라이브 운영 확장 도구 (2026-09-21)

[라이브 운영·읽기 전용 분석](LiveOps_Console.md)의 accounts/opscase/opsbulk/opsrestrict/opsrole을 사용한다. 최초 제작자 로그인과 운영 기능 접근으로 `roster:v2`가 자동 생성되는지 확인한 뒤, 제작자가 친구의 ProfileCode에 `SECURITY_ADMIN`을 한 번 부여해 공동 관리자 등록을 끝낸다. 세 번째 보안 관리자부터의 승격과 활성 보안 관리자 해임은 서로 다른 기존 관리자 두 명의 7일 내 승인을 확인한다. `SECURITY_REVOKE`의 운영 역할 보존, `REVOKE`의 전체 해임, 마지막 보안 관리자 보호도 비공개 게시 환경에서 확인한다. 배포는 RELEASE 사건에 buildId·검증 결과·복구 참조를 기록한다. 계정 조회, 제한 정책 전파, 운영 계정의 결과 접근 범위를 확인하며 Maker 데이터와 게시 데이터는 분리한다. 새 관측은 5분 표본/30일 보존이므로 종료 직전 손실과 크레딧 비용을 고려한다. 기존 결제/저장 복구 검증은 유지하며 플랫폼 내부 장애를 임의 재현하는 출시 조건은 추가하지 않는다.

## MSW 언어 배포 확인

Default LocaleDataSet 8개는 ko/en 번역을 제공하며 Source와 WorldConfig.SourceLanguage는 한국어다. zh-cn(간체), zh-tw(번체), ja(일본어), es(스페인어)는 빈 번역 열로 준비했으며 LanguageOptionData.enabled=false다. 번역 완료 전에는 지원 언어로 등록하지 않는다. 고정 문구는 IsLocalizationKey·AllowAutomaticTranslation을 모두 켠다. 숫자 접미사가 붙은 이름 필드를 포함해 이름·계정 코드·입력값은 자동번역 대상에서 제외한다.

릴리즈 설정의 지원 언어에 ko/en을 등록하고, 게시 클라이언트의 MSW 메뉴 → 월드 언어에서 영어 및 미지원 언어 자동번역 선택을 확인한다. 외국 접속 자체가 자동번역 선택을 의미하지 않는다. Maker의 GetText/GetLocalizedText 확인은 게시 자동번역 서비스·릴리즈 언어 등록의 검증을 대신하지 않는다.

### Maker 관측 장애4종의 native 주입 경계

기존 RunCase는 계속 RAM_ONLY이다. 추가 ArmAccountCase는 Maker+검증된 RESILIENCE_FAULT_INJECTION_ENABLED ON에서 고정 가상 계정 MFN22/NEW_ACCOUNT, MFL21/LEAGUE_CHEST, MFT21/TUTORIAL, MFR21/RESET_INBOX만 받는다. 실제 계정에 초기화·기본값 덮어쓰기를 주입하지 않는다. LEAGUE_REWARD_CHEST/TUTORIAL_PROGRESS의 실제 native 저장 성공 뒤 ACK 한 번만1000001로 바꾸며 확인 읽기3회만1000006으로 응답한다. RESET은 정확한 운영 inbox 조회1회만1000001이다. NEW는 실제 native nil/*0 행을 관찰하고 데이터를 바꾸지 않는다.

각 저장·읽기·보고 연결에도 Published 거절을 두며, OFF이면 추가 주입/관찰을 하지 않는다. ClearAccountCases 및 OnEndPlay가 RAM 계획을 제거한다. 실행 뒤 운영 플래그를 SetValue(...,"false")로 저장하고 Available=false와 재접속 후 OFF를 확인한다. 주입기의 native 계정 결과와 UI SDK_ONLY 결과는 구분해 기록하며 둘을 합쳐 실제 클라이언트 RPC 왕복 PASS로 보고하지 않는다.

2026-10-21 native 실행 결과:4개 고정 가상 계정의 강퇴 없음·재접속 데이터/영수증·보고 이벤트를 확인했다. add_virtual_player는 개별 client 문맥을 제공하지 않았으므로 같은 계정의 요청 시작→화면2초는 미검증이다. 다른 실제 클라이언트에 안내 RPC를 전달한37/50/30ms 측정을 전체 요청 PASS로 합성하지 않는다. 정확한 결과와 다음 검증 조건은 Live_Release_Hardening.md의 기준3 추가 Maker 결과를 따른다. 같은 프로필로 재접속할 때는 add_virtual_player -user_id "41021002" -nickname "MakerFaultNew2" -profile_code "MFN22"처럼 문자열 인자를 따옴표로 감싸고, Play 전환 완료를 context 목록으로 확인한 다음 실행한다.
