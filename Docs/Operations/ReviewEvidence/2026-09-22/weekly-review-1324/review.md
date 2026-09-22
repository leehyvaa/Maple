# 최근 1주 코드리뷰 — 2026-09-22 13:24 시작

## 범위와 기준

- 저장소: `feature/post-ui4-followup`, HEAD `a9fa163662c89cf66ca292af39dfde6b4633a6c0`.
- 최근 7일 기준: `git log --since='2026-09-15T13:24:00+09:00'`의 129개 커밋.
- 정밀 검토는 최근 도입된 분석 계산, 운영자 조회 입력 경계, 성장·고유 스킬 전승/은퇴의 실제 호출과 관련 회귀에 집중했다. 최근 변경 전체의 모든 런타임 동작을 검증했다는 뜻은 아니다.
- 이전 리뷰/사용자 작업의 미커밋 73경로를 `baseline.json`으로 구분했다. 이 기록에는 이미 없어진 파일도 포함되며 ReviewEvidence 하위는 제외한다.

## 수정한 확정 결함

### 1. 운영자 계정 조회의 잘못된 필터가 무시되거나 저장 보호를 발동

원래 `OperatorPlayerDirectoryLogic.List`는 filters가 table인 경우에만 개수 상한을 확인했다. 문자열 컨테이너는 무시되어 필터 없는 조회가 실행됐고, 숫자 원소 또는 table형 field는 이후 QuerySignature/Matches에서 예외를 발생시켰다.

실제 정상 로드 상태의 경로는 `RequestPayloadCodecLogic.DecodeRequestJson` → `GameRequestBridgeOperatorLogic.ListPlayers` → `OperatorPlayerDirectoryLogic.List`이며, 바깥 `GameRequestBridgeSupportLogic.RunRequest`가 실제 `PlayerSaveCoordinatorComponent.RunAccountOperation`을 사용한다. 이 경로의 애플리케이션 예외는 `ACCOUNT_OPERATION_EXCEPTION`으로 해당 운영자 계정의 저장 보호를 발동한다.

List 입력부만 수정해 filters의 table 여부/기존 개수 상한, 각 원소의 table 여부, field/operator의 nil-or-string 타입을 검사한다. 잘못된 입력은 조회 전에 `ARGUMENT_INVALID`로 반환한다. 기존 권한·플래그·정상 필터·페이지 동작과 공통 저장 보호는 변경하지 않았다.

초기 간이 재현의 `RPC_APPLICATION_EXCEPTION` 경로는 최종 근거로 사용하지 않는다. 최종 fixture는 정상 로드 상태와 실제 RunAccountOperation을 사용하며 모든 BlockUnsafeSaves 사유를 기록한다. 실제 애플리케이션 예외를 발생시키는 대조 검사도 여전히 저장 보호가 작동하는지 확인한다.

### 2. 여러 사용자의 동시 활동 시간이 한 사람의 시간으로 축소

`analytics_metrics.activity_windows`가 사용자 구분 없이 모든 구간의 합집합을 계산했다. 두 사용자가 동시에 각각 60초 활동해도 합계가 60초였다.

같은 `(scope, subject_key)`의 겹친 접속만 합집합으로 처리하고 사용자별 합계를 더하도록 수정했다. 원시 관측 합계는 보존한다. 사용자 식별자가 없는 창은 미상 관측과 `unattributed_raw_ms`로 분리하며 그 자료만 있을 때 사용자 시간은 미상으로 남긴다. 실제 집중 시간이나 active/watch 상태별 시간을 새로 추정하지 않는다.

원설계 근거는 `DungeonExplorers_LiveOps_Analytics_Unified_Simple_Plan_v2_20260922.md`의 활동창 계약(508~510행)과 §12.7이다. 새 회귀의 기대값 자체를 설계 근거로 사용하지 않았다.

### 3. 신규 여정의 미성숙 사용자 수가 항상 0

`analytics_metrics.journey_funnel`의 `immature`는 초기화 후 갱신되지 않았다. 명시된 관측창이 남아 있어도 미완료 사용자를 미성숙 집계에서 누락했다.

첫 단계가 관측됐고 아직 완료하지 못한 사용자 중, 저장된 `as_of`가 첫 단계 시각 + `window_ms`보다 이른 사용자를 집계한다. 완료자·기한 만료자·첫 단계 미관측자는 이 집계에 넣지 않는다. 관측창 미지정 시 마감 시각을 임의로 만들지 않으며 기존 단계 인원·전환율은 유지한다.

원설계 근거는 위 계획서 §12.4, 특히 766~770행의 폐쇄형 모집단과 미도달/관측창 미종료 구분이다.

## 검증 결과

| 검사 | 명령/방식 | 결과 | 세션 |
|---|---|---|---|
| 분석 신규 회귀, 수정 전 | `python -B tools/msw/liveops/tests/test_analytics_journey_windows_regression.py` | 14개 중 10 FAIL, 4 PASS; exit 1 | 45569 |
| 분석 신규 회귀, 수정 후 | 같은 명령 | 14 PASS; exit 0 | 82710 |
| 분석 핵심 묶음 | `python -B tools/msw/liveops/verify_analytics.py --suite core` | 신규 14개 포함 135 PASS; exit 0 | 82710 |
| 최종 분석 fixture 전후 재검증 | before 계산 모듈을 메모리에서만 로드해 같은 테스트 실행 | before 10 FAIL/4 PASS, current 14 PASS | 11752 |
| 운영자 신규 최종 fixture 전후 재검증 | before의 List 메서드만 메모리에서 교체해 같은 5개 테스트 실행 | before 3 ERROR/2 PASS, current 5 PASS; 비교 명령 exit 0 | 30771 |
| 운영자 신규 회귀 | `python tools/msw/tests/storage/operator_directory_input_regression.py` | 5 PASS; exit 0 | 33491 |
| 기존 운영자 읽기 회귀 | `python tools/msw/tests/storage/operator_player_read_contract_regression.py` | 3 PASS; exit 0 | 33491 |
| 기존 운영자 inbox 회귀 | `python tools/msw/tests/storage/operator_operation_inbox_regression.py` | PASS; exit 0. 개별 unittest 수로 환산하지 않음 | 33491 |
| 고유 스킬 선택·전승·은퇴 | `python -B tools/msw/tests/lifecycle/unique_selection_inheritance_regression.py` | 8 PASS; exit 0 | 31671 |
| 전승 고유 스킬 전투 | `python -B tools/msw/tests/exploration/inherited_unique_combat_regression.py` | 6 PASS; exit 0 | 31671 |
| 구조 계약 | `node tools/msw/architecture_contract_regression.cjs` | 615 scripts, failures 0; exit 0 | 46931 |
| 문법·범위·등록 | Python AST 및 등록부 비교 | Python 4파일 문법 정상, 계산 함수 변경은 2개뿐, 기존 등록 188개 순서/내용 보존 + 신규 1개 | 46931 |
| 공백 오류 검사 | `git diff --check` | exit 0 | 46931 |

운영자 수정 전 ERROR는 setUp 의존성 실패가 아니라 Lua 내부 assertion이 unittest ERROR로 분류된 것이다. 원본 제품 파일을 되돌리거나 테스트 assertion을 약화하지 않았다. `operator-before.json` / `operator-current.json`과 `analytics-before.json` / `analytics-current.json`에 최종 fixture의 실제 실행 결과를 보관한다.

분석 핵심 묶음에는 루프백 소켓 미종료 ResourceWarning 한 건이 출력됐지만 테스트 실패는 없었다. 이 경고를 이번 수정의 성과나 별도 확정 제품 결함으로 계산하지 않는다.

## 변경 보존과 산출물

- 비즈니스 동작 변경 파일은 `OperatorPlayerDirectoryLogic.mlua`, `analytics_metrics.py` 두 개다.
- 신규 회귀 두 파일, 두 테스트 실행/등록 파일, 관련 README 두 개와 Architecture_Guide를 포함해 이번 작업의 코드·검사·문서 파일은 총 9개다.
- 기존 미커밋 73경로 중 추가 편집이 필요한 6경로를 제외한 67경로는 바이트 해시/부재 상태가 그대로다. 예상하지 않은 변경은 없다. 기존 테스트 파일의 본문/assertion은 변경하지 않았다.
- 운영자 제품 before 사본은 HEAD blob `b0378f1b88020490e57eef469a6023d964fa8f4e`와 일치한다.
- `review-only.patch`는 HEAD 전체 diff가 아니라 작업 시작 사본 대비 **이번 수정만** 담는다.
- `final_state.json`에 최종 파일 해시, 기존 변경 보존, 동일 HEAD와 빈 staging index를 기록했다. Git commit/stage/reset은 수행하지 않았다.
- `architecture-final.log`, `diff-check-final.log`는 마지막 정적 검사 결과다.

## 검증 한계

검증은 로컬 Python/SQLite와 실제 mLua 메서드를 로드한 호스트 회귀다. 운영자 회귀의 JSON·엔티티·권한·조회 저장소 등 외부 경계는 명시적 시험 포트이며 실제 운영 계정을 사용하지 않는다. Maker Refresh/Build/Play와 게시 환경 실전 검증은 수행하지 않았다. 성장/전승 검토 보조 세션의 회수되지 않은 테스트 결과는 사용하지 않고, 위 14개 회귀는 별도 실행해 직접 회수했다.
