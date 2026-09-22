# 주간 코드 리뷰 — 탐험·성장·문의 저장 경계

## 기준과 범위

- 기간: 2026-09-15 00:00 KST부터 검토 시점까지.
- 기준 커밋: `6b92b8ca396dfda2e19f8cf47a29e220da0a47d0`.
- 검토 HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`.
- 브랜치: `feature/post-ui4-followup`; 주간 커밋 수 132개(merge 포함).
- 기존 미커밋 변경을 기준 상태로 취급했다. 시작 상태와 86개 기존 변경 경로의 해시는 `baseline.json`에 기록했다.
- 주요 검토 대상은 탐험·정산, 성장·고유스킬·은퇴·시설, 문의 접수·분할 로그 저장·Discord 전송·오프라인 보고서다. 주간 변경 전체의 모든 실행 분기를 검증했다는 의미는 아니다.
- 이전 리뷰에서 이미 수정한 Shop, LiveOps, Mail, Operator 변경은 이번 신규 발견으로 세지 않는다.

## 제품 코드 검토 결과

새로 확정한 게임 동작 결함은 0건이다. 스타일·명명·추측성 방어 코드 추가를 위한 제품 수정은 하지 않았다.

| 범위 | 실제로 확인한 연결 |
| --- | --- |
| 탐험·정산 | 변이 진입의 서버 재검증과 설정 동결, 수동 진행 오류 전파, 자동 탐험 체크포인트와 수동 인계, 동일 정산 재시도 및 정산 시각 고정 |
| 성장·시설 | 승급·성격 선택·스킬 선택의 저장 단위, 은퇴 시작/수령의 자원·편성·장비 정리, 전승 스킬의 서버 검증, 교관 양방향 연결과 시설 포인트 |
| 문의 접수·저장 | 제출 ID 중복 확인, 30초/일일 할당량과 문의의 원자 저장, 500개 진단 로그·128개 서버 기록 보존, 분할 조각 누락/충돌과 저장 실패 처리 |
| 문의 내보내기 | 권한 재확인, 분할 전송 순서/중복/재시작, 실패 시 PC 수신 커서 보존, 원본 JSON 보존과 HTML 입력 문자열 격리 |

주요 근거: `MutationDifficultyPolicyLogic.mlua:192/207`, `LiveAutoExplorationApplicationLogic.mlua:176/410/584/706/833`, `ExplorationSettlementApplicationLogic.mlua:177/323/360/450`, `FacilityJobApplicationLogic.mlua:373-455/554-577`, `PendingJobSupportLogic.mlua:309-495`, `SupportInquiryApplicationLogic.mlua:4-95`, `SupportInquiryStorageLogic.mlua:7-139`, `SupportCaseEvidenceLogic.mlua:65-118`, `support_case_receiver.py:152-237`, `support_case_html.py:17-95`.

## 확인된 검증 준비부 문제

`promotion_overflow_claim_regression.py`와 이를 가져오는 `promotion_personality_retry_regression.py`가 현재 제품의 고유스킬 카탈로그 의존성을 로드하지 않았다. 제품의 성장 결과를 검사하기 전에 `NormalizeCharacter -> BackfillCharacter -> BackfillCharacterSkills`에서 `_UniqueSkillEvolutionCatalogLogic` nil 오류로 중단됐다.

수정 전 실행 결과는 overflow 6 unittest 메서드 / 22개 ERROR, personality 4 unittest 메서드 / 10개 ERROR다. 반복 subtest 오류를 별도 unittest 메서드로 합산하지 않는다. Prime도 두 파일을 `python -B`로 직접 실행해 같은 오류를 재현했다(session 7989, 두 명령 모두 exit 1). 제품 결함으로 집계하지 않는다. 수정 범위는 이 두 파일의 실제 카탈로그 메서드·속성·CSV 로드 연결로 제한하며 기존 시나리오·assertion·제품·게임 CSV·공용 하네스는 변경하지 않는다.

최종 변경은 두 테스트 파일의 준비부에 한정됐다(39줄 추가, 8줄 삭제).

- `promotion_overflow_claim_regression.py:12/35-52/73-95`: 기존 CSV dataset 어댑터를 연결하고 현재 캐릭터 정규화에 필요한 실제 고유스킬·몬스터 스킬·스킬 정의·생성/선택 메서드를 로드했다. 실제 CSV를 DataService 포트로 제공하며 CharacterGeneration/Unique/Monster/SkillDefinition/CombatSkill의 실제 `EnsureLoaded` 성공을 검사한다. CharacterGeneration도 Rules/IsReady를 직접 지정하지 않고 이름·외형·생성 규칙 등 실제 6개 데이터셋과 검증 helper를 거쳐 초기화한다.
- `promotion_personality_retry_regression.py:24-29`: 위에서 준비한 실제 CharacterGenerationCatalog 객체를 작은 두 메서드짜리 table로 덮어쓰던 5줄을 제거했다. 실제 카탈로그 로더에서 검증한 메서드와 속성을 그대로 사용한다.
- 테스트 클래스·Python helper·기존 `lua.execute` 본문의 AST를 HEAD와 대조해 모두 동일함을 확인했다(최종 session 64735, exit 0). 판정 조건을 삭제하거나 기대값을 바꿔 통과시키지 않았다.
- 최종 재실행은 overflow 6 tests / 22개 실행 조합 PASS, personality 4 tests / 10개 subtest PASS다. 두 명령 모두 exit 0이며 worker-2 완료 보고에 더해 Prime도 최종 파일로 전체 두 회귀를 독립 재실행해 확인했다(session 36546, 두 명령 모두 exit 0).
- Prime의 별도 승급 4단계 × 이월량 4경계 실행도 PASS(session 60471, exit 0). 이는 아래 6개 테스트 중 하나의 재실행이므로 합계에 중복 산입하지 않는다.

## 실행 완료한 검증

모든 명령의 작업 디렉터리는 저장소 루트다. 다음 표의 실행은 모두 exit 0이다. unittest 메서드 수와 별도 스크립트 수를 섞어 합산하지 않는다.

| 명령 | 결과 |
| --- | --- |
| `python -B tools/msw/tests/storage/support_case_transport_regression.py` | 8 tests PASS |
| `python -B tools/msw/tests/storage/support_case_html_regression.py` | 4 tests PASS |
| `node tools/msw/tests/storage/support_case_timeline_regression.cjs` | 스크립트 PASS |
| `node tools/msw/tests/storage/support_case_download_regression.cjs` | 스크립트 PASS |
| `python -B tools/msw/tests/storage/support_full_logs_regression.py` | 8 tests PASS |
| `python -B tools/msw/tests/storage/support_inquiry_regression.py` | 24 tests PASS |
| `python -B tools/msw/tests/storage/support_case_evidence_regression.py` | 13 tests PASS |
| `python -B tools/msw/tests/storage/support_discord_regression.py` | 10 tests PASS |
| `python -B tools/msw/tests/storage/support_discord_discovery_regression.py` | 스크립트 PASS |
| `python -B tools/msw/tests/tooling/support_case_review_regression.py` | 5 tests PASS |
| `python tools/msw/tests/exploration/mutation_entry_contract_regression.py` | 12 tests PASS |
| `python tools/msw/tests/exploration/mutation_gameplay_regression.py` | 9 tests PASS |
| `python tools/msw/tests/exploration/live_auto_checkpoint_regression.py` | 24 tests PASS |
| `python tools/msw/tests/exploration/live_auto_step_budget_regression.py` | 5 tests PASS |
| `python tools/msw/tests/economy/settlement_time_regression.py` | 5 tests PASS |
| `python tools/msw/tests/exploration/cargo_plunder_parity_regression.py` | 9 tests PASS |
| `python tools/msw/tests/lifecycle/facility_upgrade_retry_regression.py` | 8 tests PASS |
| `python tools/msw/tests/lifecycle/retirement_claim_retry_regression.py` | 8 tests PASS |
| `python tools/msw/tests/lifecycle/retirement_auto_occupancy_regression.py` | 5 tests PASS |
| `python tools/msw/tests/lifecycle/promotion_close_recovery_regression.py` | 5 tests PASS |
| `python -B tools/msw/tests/lifecycle/promotion_overflow_claim_regression.py` | 최종 수정 후 6 tests PASS |
| `python -B tools/msw/tests/lifecycle/promotion_personality_retry_regression.py` | 최종 수정 후 4 tests PASS |
| `node tools/msw/architecture_contract_regression.cjs` | 615 scripts, 13 payload owners, 36 screens, 71 support contracts, failures 0 |
| `node tools/msw/tests/run_architecture_review.cjs --suite storage --list` | 등록 검증 PASS; 테스트 실행 수에 포함하지 않음 |
| `git diff --check` | exit 0; 줄바꿈 변환 안내는 기존 working copy 경고 |

위 목록은 172개 unittest 메서드와 추가 동작 검증 스크립트 3개다. Prime 검증 세션: 42778, 83898, 95778, 36546. 분담 검증은 각 worker의 완료 보고로 회수했고 수정한 두 회귀는 Prime도 독립 재실행했다. 주간 저장소의 전체 테스트 집합을 모두 실행했다는 의미는 아니며, 이번에 선택·실행한 검증의 합계다.

## 검증 한계와 Git

호스트 Python/Lua 하네스와 Node 정적·회귀 검증이다. 실제 MSW Maker, 게시 서버, Discord 네트워크, 플랫폼 저장소의 실행 검증은 수행하지 않았다. 테스트 포트와 실제 제품 메서드의 실행을 플랫폼 검증으로 혼동하지 않는다.

제품 동작 계약을 바꾸지 않으므로 GDD·아키텍처·상태 전이 문서의 동작 명세에는 영향이 없다. 문서 및 테스트 등록부의 해당 파일 참조를 확인했고 기존 테스트 목적과 등록은 그대로 유효하다(session 27983). 별도 플랫폼 소유권/잠금 체계나 새로운 기능을 추가하지 않았다. `git commit`, `git add`, `git reset`, `git stash`는 실행하지 않았다. 최종 Git 검사에서도 HEAD는 위 값과 같았고 staged diff는 비어 있었다(session 36868, exit 0).

시작 시 이미 변경돼 있던 86개 파일 경로의 현재 내용/삭제 상태를 `baseline.json`의 SHA-256과 재대조한 결과, 달라진 경로는 없었다(최종 session 36868, exit 0, `CHANGED_EXISTING_PATHS []`). 이번에 보완한 승급 테스트 두 파일은 시작 시 clean인 파일이므로 기존 변경 보존 검사와 분리했다. 이번 작업에서 추가한 검토 기록은 이 `review.md`와 `baseline.json`이다.
