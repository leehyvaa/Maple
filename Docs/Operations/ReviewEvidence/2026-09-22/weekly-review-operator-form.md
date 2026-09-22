# 주간 코드리뷰 — 운영 폼 입력 보존

## 범위와 작업 트리

- 검토 기준: `git log --since="2026-09-15T00:00:00+09:00"`.
- 시작 HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`, 브랜치 `feature/post-ui4-followup`.
- 이력에서 132개 커밋, 변경 파일 2,050개, 그중 RootDesk/tools의 mLua/Python/JavaScript 코드 파일 692개를 추출했다. 이 숫자는 범위 추출 결과이며 모든 파일의 정독·전체 게임 검증 완료를 뜻하지 않는다.
- 성장·고유 스킬·은퇴·전투, 저장·탐험 정산·기록 보존, 운영 명령·일괄 보상에서 실제 영향이 큰 경계를 중심으로 검토했다.
- 시작 시 이미 수정 중이던 운영 UI, 상점, 보상 우편, LiveOps 분석기, 밸런스 시뮬레이터 및 관련 테스트 변경은 이번 구현으로 세지 않는다. 기존 수정·삭제·이동을 되돌리지 않았다.
- 제품 수정은 `RootDesk/MyDesk/Operator/Application/OperatorCommandLogic.mlua` 한 파일이다. 이 파일은 수정 전 clean이었다. Git 커밋·스테이징·reset은 실행하지 않았다.

## 재현한 결함

### 1. 구조화 입력을 명령 문자열로 재해석

도입 커밋은 `fc4832d51fbee972f8812bea3d261968d611fc75`이다. `ExecuteStructured`가 필드를 문자열로 합쳐 `ExecuteForUser`에 전달하면서 고급 콘솔용 `Tokenize`가 일반 입력까지 다시 해석했다.

- 실제 `OperatorWorkspaceUILogic.OnAction` → `ReviewDraft` → `SubmitForm` → `GameRequestBridgeOperatorLogic.ExecuteForm` → 명령 실행 경로에서 공백·따옴표가 있는 공지와 제한 사유가 거절됐다.
- 예약 공지의 본문 따옴표도 같은 경계에서 깨졌다.
- 빈 `templateId`와 `campaignId="other-template campaign-123"`를 보낸 구조화 요청은 빈 위치가 사라지면서 서로 다른 두 인자로 재분할됐다. 테스트는 명령 처리기가 잘못된 필드 조합을 우편 등록 포트에 넘기는 것을 검증하며, 실제 우편을 발송하지 않는다.
- `fields`가 객체가 아닌 숫자·불리언일 때 명시적 입력 거절 대신 Lua 인덱싱 예외가 발생할 수 있었다.

수정은 action별 인자 배열을 직접 구성하고 필드 내용과 내부 빈 위치를 보존하는 것이다. 끝의 생략 가능한 빈 인자만 제거하며 필수값은 기존 `ValidateArguments`가 검증한다. 일반 폼에서는 문자열을 토큰으로 다시 분해하지 않는다.

### 2. 사건 수정 값 전달 누락

같은 도입 커밋의 `opscase` 구조화 요청은 `arg3`까지만 전달했다. 실제 사건 수정은 ID·revision·field·value가 필요하므로 `arg4`의 수정 값이 빠졌다. 기존 resolution이 있는 사건에 새 resolution을 보내도 실제 `OperatorCaseManagementLogic`가 빈 문자열을 저장하는 경계를 재현했다. `arg4`를 기존 순서에 맞게 전달하도록 고쳤다.

## 보존한 계약

`ExecuteForUser`는 고급 콘솔의 기존 `Tokenize`를 그대로 사용한다. 명령 실행 본문은 `ExecuteTokens`로 옮겨 일반 폼과 공유한다. 기존 함수에서 토큰 생성 한 줄을 제외한 본문과 새 함수 본문이 문자열 단위로 동일함을 검사했다.

기능 플래그, 운영자 신원, 명령 카탈로그·별칭, 게시 환경 금지, 인자 수·빈 값, capability, 실행 전 감사 저장, 실행 결과 감사가 그대로 유지된다. 게시 환경에서 Maker 명령을 허용하거나 감사 저장 실패를 무시하는 변경은 없다.

## 운영 폼 회귀 결과

신규 파일: `tools/msw/tests/ui/operator_form_payload_regression.py`.

| 단계 | 정확한 명령 | 결과 |
|---|---|---|
| 수정 전 | `python -B tools/msw/tests/ui/operator_form_payload_regression.py` | 14개 중 8개 오류, exit 1, session 58228. 모두 결함을 확인하는 Lua assertion 실패이며 fixture 로드 오류는 없음 |
| 수정 후 | `python -B tools/msw/tests/ui/operator_form_payload_regression.py` | 14 PASS, exit 0, session 62789 |
| 기존 명령·조회·감사 | `python -B tools/msw/tests/storage/operator_account_inspection_regression.py` | 13 PASS, exit 0, session 62789 |
| 기존 운영 확장 | `python -B tools/msw/tests/storage/liveops_expansion_regression.py` | 20 PASS, exit 0, session 62789. 수정 전 session 37944도 20 PASS |
| 기존 영속 운영 | `python -B tools/msw/tests/storage/liveops_durable_regression.py` | 수정 후 10 PASS, exit 0, session 71550. 수정 전 session 37944도 10 PASS |
| 기존 운영 화면 | `python -B tools/msw/tests/ui/operator_workspace_regression.py` | 21 PASS, exit 0, session 38826 |

신규 14개는 공지·예약 공지 원문, 공백 사유의 실제 정책 저장, 누락된 필수 인자, 사건 수정 값, 잘못된 fields 형식, 선택 인자, 권한·플래그·감사·게시 제한, 고급 콘솔 별칭/구문, RPC 발신자 거절, 정책 저장 실패 후 재시도를 검사한다.

`CommandDefinitionData.csv`를 실제 `OperatorCatalogLogic`으로 읽는다. UI 표시·전송, 신원/capability 조회 포트, 시계, 감사 저장, 공유 저장, 공지 발행은 명시적 호스트 포트다. 실제 Maker 화면·플랫폼 저장·배포 서버에서 실행한 증거가 아니다.

## 성장·전투 독립 검토

중심 커밋: `6f6b05e9`, `2adb902f`, `73ba5abc`, `46bfcdc6`, `d67f80ae`. 새로 확정한 제품 결함 0건. 해당 검토에서 WRITE하지 않았다.

| 명령 | 결과 |
|---|---|
| `python tools/msw/tests/exploration/inherited_unique_combat_regression.py` | 6 PASS |
| `python tools/msw/tests/exploration/inherited_bulwark_prevented_regression.py` | 8 PASS |
| `python tools/msw/tests/exploration/monster_skill_scheduler_regression.py` | 9 PASS |
| `python tools/msw/tests/lifecycle/retirement_claim_retry_regression.py` | 8 PASS |
| `python tools/msw/tests/lifecycle/retirement_auto_occupancy_regression.py` | 5 PASS |
| `python tools/msw/tests/ui/passive_presentation_regression.py` | 6 PASS |
| `python tools/msw/tests/lifecycle/unique_selection_inheritance_regression.py` | 8 PASS |
| `python tools/msw/tests/lifecycle/level_up_monster_skill_regression.py` | 9 PASS |

위 8개 실행은 총 59 PASS이며 전부 exit 0이다. 별도 읽기 전용 검토자가 운영 폼 제품 diff와 신규 회귀만 재검토한 결과도 새 명백한 오류 0건이었다.

## 저장·탐험·리그 검토와 검증 복구

중심 커밋은 `8492a6e6`, `59cef6d2`, `d9a2db7f`, `d02c6c7c`다. 실제 수동/자동 정산의 원자적 저장, 재생 보관 재시도, ACK와 상세 보존, 삭제 예약, live-auto 체크포인트 소유권을 검토했다. 리그 core 자체는 주간 변경이 없고 `8fdfe274`의 진입 UI 변경과 연결된 복구 경계를 검증했다. 이 영역에서 새로 확정한 제품 결함은 0건이며 제품 코드는 수정하지 않았다.

| 명령 | 결과 |
|---|---|
| `python tools/msw/tests/storage/run_history_size_regression.py` | 5 PASS, exit 0, session 48142 |
| `python tools/msw/tests/storage/manual_claim_archive_retry_regression.py` | 12 PASS, exit 0, session 33179 |
| `python tools/msw/tests/storage/auto_archive_retention_reference_regression.py` | 11 PASS, exit 0, session 8026 |
| `python tools/msw/tests/exploration/live_auto_step_budget_regression.py` | 5 PASS, exit 0, session 31414 |
| `python tools/msw/tests/league/league_entry_recovery_regression.py` | 13 PASS, exit 0, session 36375 |
| `python -B tools/msw/tests/storage/replay_segment_credit_regression.py` | 25 PASS, exit 0, session 27298 |
| `python tools/msw/tests/storage/run_history_codec_capacity_regression.py` | 7 PASS, exit 0, session 79689 |
| `python tools/msw/tests/storage/manual_replay_retention_backlog_regression.py` | 3 PASS, exit 0, session 48384. 400회 정산 반복·삭제 실패/예외 후 재시도 포함 |

### 기록 보존 fixture의 초기화 및 저장 포트 복구

`manual_replay_retention_backlog_regression.py`는 주간 byte-bound 변경 이후 코덱을 로드하기 전에 `history:ReplaceData`를 실행했다. 최초 session 65765는 3개가 codec/LiveOps 의존성 오류로 중단됐고, capacity 회귀도 session 64817에서 7개가 초기화 오류로 중단됐다. 테스트 판정이 아니라 fixture가 최신 저장 호출을 따라가지 못한 문제다.

이 fixture 한 파일에서 실제 코덱을 `SETUP` 이전에 로드하고, 기존 저장 포트 바인딩은 `SETUP` 이후에 유지했다. 기존 probe 호출자를 위해 `connect_history_codec(h)`의 기본 동작은 이전처럼 코덱과 저장 포트를 모두 연결하며, 조기 로드에서만 `bind_storage=False`를 사용한다. 현재 저장기가 호출하는 실제 `CollectWritePayloads`, `LiveOpsJournalStorageLogic.Balances/Prepare/Write`, `OperatorOperationReceiptLogic.Normalize`를 추가로 로드했다.

Native `DataStorageKeyInfo`와 `TransactSetByInfoAndWait`는 기존 호스트 저장 포트에 맞게 연결했다. 도메인 값은 원래 transaction·코덱 wrapper를 거치고, 운영 journal은 같은 성공 transaction의 profile records에 보관한다. 실패 코드, 실제 저장 값, 응답 key 확인, 기록 byte 한도와 기존 테스트 본문은 보존했다. journal을 도메인 hydration 입력으로 잘못 섞지 않는다. 수정 중 session 53374의 `SAVE_FAILED`는 추가 저장 메서드 미로드를 확인한 중간 실패이며 최종 통과로 계산하지 않는다.

최종 backlog 3개와 capacity 7개 모두 통과했다. capacity는 실제 생성된 입력 logicalBytes 42,208을 storedBytes 24,189로 저장하고, maxBytes 30,720과 보존 수 20, 동결 alias fingerprint 1320096143을 기존 assertion 그대로 통과했다. 이는 해당 fixture의 계정/기록 입력 검증이며 성숙 계정 전체나 native 저장소의 실제 과금 검증으로 확대하지 않는다.

### 재생 probe의 실제 의존성 누락

`replay_segment_credit_regression.py`는 최초 실행 session 27868에서 `setUpClass`의 `_MonsterSkillCombatLogic` 누락으로 테스트 본문에 진입하지 못했다. 현재 전투/저장 구현이 호출하는 실제 로직 두 개를 `tools/msw/probes/credit_exploration_cycle_probe.py`에 로드했다. 최종 diff는 `MonsterSkillCombatLogic` 및 `OperatorOperationReceiptLogic.Normalize/ValidKey` 로드 두 줄뿐이다.

몬스터 로드만 추가한 중간 실행 session 92484는 운영 영수증 로직 미로드 때문에 초기 저장에서 25개 setup 오류가 발생했다. 두 의존성을 모두 연결한 뒤 focused 1개가 session 42341에서 통과했고, 전체 25개가 session 27298에서 통과했다. focused 실행은 합계에 중복 산입하지 않는다. 기존 테스트 본문, 재생 입력, 전투 결과, 저장 크기 기준, 비교 기준, native 포트의 실패 처리는 변경하지 않았다.

### 구조 검사 메타데이터 누락

`node tools/msw/architecture_contract_regression.cjs` 최초 실행 session 63063은 신규 24개 클래스의 역할 미등록으로 실패했다. `git log --diff-filter=A`에서 해당 24개가 모두 2026-09-20~22 추가 파일임을 확인했다. `node tools/msw/builders/generate_class_roles.cjs --sync`로 누락을 추가한 뒤 새 행의 역할만 실제 책임에 맞게 분류했다.

최종 수정은 검사 도구 메타데이터 `tools/msw/class_roles.csv` 24행 추가/삭제 0이며, 기존 591행과 generator·검사 기준은 보존했다. 게임 수치 CSV가 아니다. 최종 분류는 DOMAIN 3, APPLICATION 6, UI 2, CATALOG 2, STORAGE 3, PRESENTATION 6, POLICY 1, FACADE 1이다. `LiveOpsAnalyticsLogic`은 계정 저장을 소유하는 application이 아니라 커밋 관측을 수집/전송으로 위임하는 횡단 façade로 분류했다. 초기 APPLICATION 분류가 원래 검사에서 노출한 경계 오류를 근거 없이 예외 처리하지 않았다.

최종 session 3630의 두 명령은 모두 exit 0이다.

- `node tools/msw/builders/generate_class_roles.cjs --check`: classes 615 / declaredRows 615, added·removed·ownerStale 모두 없음.
- `node tools/msw/architecture_contract_regression.cjs`: scripts 615, payloadOwners 13, registeredScreens 36, supportContracts 71, failures 없음.

prime이 session 92670에서 위 두 명령과 `git diff --check`를 다시 실행했고 모두 exit 0이었다. session 72471의 독립 비교는 기존 역할 591행의 내용·순서 보존과 정확히 24행 추가, retention의 기존 `test_*` 메서드 AST 일치, probe가 실제 로드 두 줄 외에는 원문과 동일함을 확인했다.

## 등록·문서·정적 확인

- 신규 회귀를 `tools/msw/tests/test_catalog.json`의 ui/core에 등록하고 `tools/msw/tests/README.md`에 추가했다. 기존 항목은 보존했다.
- `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`의 운영 폼 계약 한 항목만 보강했다. 게임 수치, 게임 CSV, 저장 스키마, 공용 하네스, 기존 콘솔 구문, 원본 증거는 변경하지 않았다. 검사 도구의 `class_roles.csv`는 게임 데이터와 구분한다.
- `node tools/msw/tests/run_architecture_review.cjs --suite ui --list`: exit 0. 이는 목록 검사이며 UI 전체 suite 실행을 뜻하지 않는다.
- 대상 `git diff --check`: exit 0. 기존 파일의 LF/CRLF 경고는 있었으나 whitespace 오류는 없었다.
- session 70237에서 기존 명령 권한·감사 본문 일치와 retention 테스트 메서드의 AST 일치를 확인했다. 기존 테스트 판정은 약화하지 않았다.

### 확인 시점 SHA-256

| 파일 | SHA-256 |
|---|---|
| `OperatorCommandLogic.mlua` | `42d327cdfef7ffd6ba77a8391b0ed5097972499cf5bc9f06765a564f6d3cc6ca` |
| `operator_form_payload_regression.py` | `969ebac44572f4c5412008fd3a5a972798c4128ada7a195e98f61b9a76a59acd` |
| `tools/msw/probes/credit_exploration_cycle_probe.py` | `e70403e0b151dd96c5e8ccbc6bc09c072294369daf623c489aaed22689c190e4` |
| `tools/msw/class_roles.csv` | `59d878ba90e17d5e336290b03abe49d4171ab616b11074d03ce82b4b7809e821` |
| `manual_replay_retention_backlog_regression.py` | `67ff173babcabfee6dd509772ebeb3ee976efaf7b89b4888fc953a917d5bcc2e` |

## 최종 결과와 수정 파일

중복 실행을 제외한 21개 Python 회귀 파일의 218개 테스트가 최종 통과했다. 구성은 신규 운영 폼 14, 기존 운영 64, 성장·전투 59, 저장·탐험·재생·리그 81개다. 구조 검사와 클래스 등록 검사는 별도 통과했으며 Python 테스트 수에 더하지 않았다. 실행한 회귀의 최종 미해결 실패는 없다.

이번 작업 파일은 아래 9개다. 시작부터 dirty였던 테스트 목록·README·UI 명세에는 이번 계약/등록만 추가했으며 기존 변경을 제거하지 않았다.

1. `RootDesk/MyDesk/Operator/Application/OperatorCommandLogic.mlua` — 제품 결함 두 가지 수정.
2. `tools/msw/tests/ui/operator_form_payload_regression.py` — 신규 14개 회귀.
3. `tools/msw/tests/storage/manual_replay_retention_backlog_regression.py` — 기존 fixture 의존성 및 native 저장 포트 복구.
4. `tools/msw/probes/credit_exploration_cycle_probe.py` — 실제 로직 로드 두 줄 추가.
5. `tools/msw/class_roles.csv` — 누락된 검사 메타데이터 24행 등록.
6. `tools/msw/tests/test_catalog.json` — 신규 테스트 등록.
7. `tools/msw/tests/README.md` — 신규 테스트 설명.
8. `Docs/GDD_Appendices/16_UI_Implementation_Spec.md` — 필드 원문/인자 위치 계약 보강.
9. `Docs/Operations/ReviewEvidence/2026-09-22/weekly-review-operator-form.md` — 이 검토 기록.

session 66700에서 위 9개 파일 존재·whitespace, 검증한 제품/신규 회귀/backlog 소스 SHA 불변, 시작 HEAD 유지, index가 비어 있음을 확인했다. 커밋·스테이징·reset은 실행하지 않았다.

전체 저장소의 모든 회귀나 실제 Maker/게시 환경 검증을 수행한 것으로 확대하지 않는다.
