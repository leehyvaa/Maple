# 최근 1주 코드리뷰 및 수정 결과

## 범위와 Git 상태

2026-09-15 00:00 KST 이후 2026-09-22 작업 시점까지의 132개 커밋 변경 목록을 기준으로 전투·탐험·성장·경제 및 운영 기능의 주요 호출 경로를 검토했다. 모든 파일의 모든 줄을 검토했거나 전체 프로젝트에 결함이 없다는 판정은 아니다.

시작 및 최종 확인 HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`, 브랜치 `feature/post-ui4-followup`. 이 리뷰에서는 Git 커밋·스테이징·checkout·reset·stash를 수행하지 않았다. 최종 index diff는 비어 있다.

## 이번 리뷰에서 직접 수정한 제품 결함

### 1. 이전 계정의 회수 검토 승인이 다음 작성에 재사용됨

기존 코드는 PROFILE01의 회수를 검토한 다음 PROFILE02에서 새 회수를 작성해도 이전 `previewId`를 유지했다. 새 작성의 실행 버튼이 `approved-PROFILE01`을 보내는 것을 원본 Git 소스의 호스트 실행으로 재현했다. 실제 운영 계정에 대한 회수는 실행하지 않았다.

`OperatorWorkspaceUILogic`의 `ClearApproval`, `ResetDraft`, `ApplyPreview`, `CommitDraft` 및 보상·복원 응답 경로를 보완했다. 실행하려면 현재 작성 종류·대상 계정·검토 페이지가 승인과 일치해야 한다. 새 작성, 다른 자산/계정, 화면 이탈, 이력 복귀 및 재검토는 이전 승인을 폐기한다. 늦게 도착한 이전 검토도 적용하지 않는다. 이력 복귀는 입력값만 복원하며 다시 서버 검토를 받아야 실행할 수 있다. 같은 승인에 대한 실행 재시도는 같은 요청 ID를 유지한다.

### 2. 서버가 반환한 25개 중 화면에는 3개만 보이고 나머지를 건너뜀

원본 소스와 51개 시험 계정으로 전체 스캔을 마친 뒤 서버 응답 25행, 화면 `PROFILE51,PROFILE50,PROFILE49`를 확인했다. 다음 버튼은 바로 다음 서버 배치를 요청해 `PROFILE26,PROFILE25,PROFILE24`를 표시했다. 첫 배치의 중간 22개는 화면으로 접근할 수 없었다.

기존 세 행 컨트롤과 서버의 25행 배치를 유지하면서 로컬 표시 위치와 이전/다음 배치를 구분했다. 같은 배치 안에서는 추가 서버 조회 없이 모든 행을 표시하고, 행 선택도 실제 표시 위치를 사용한다. 마지막 페이지에서는 목록 조회를 처음부터 재시작하지 않는다. 재화 네 번째 행·장비·아이템·운영 스냅샷에도 같은 규칙을 적용했다.

### 3. 상세·감사 화면의 페이지 버튼이 계정 목록 RPC로 연결됨

장비 상세의 다음 버튼으로 계정 목록 RPC 1회, 상세 RPC 0회를 확인했다. 현재 화면에 맞는 상세 분류 또는 감사 커서로 요청하도록 수정했다. 재화 새로고침은 서버에서 지원하는 `summary` 분류를 사용한다. 상세 응답은 요청한 방문/페이지와 대상이 일치할 때만 적용한다.

감사 검색은 작업 ID 정확 검색으로 연결하고 계정명·숫자 필터와 혼용하지 않는다. 감사 행에는 실제 `operationId`, `action`, `effectState`를 표시한다. 한 번 사용한 감사 스캔 커서는 뒤로/다음 이동 시 재전송하지 않고 이미 받은 배치를 재사용한다. 빈 필터 결과 배치가 앞서 읽은 행의 이동 기록을 지우지 않도록 했다.

제품 수정 파일은 다음 두 개다.

- `RootDesk/MyDesk/Operator/UI/OperatorWorkspaceUILogic.mlua`
- `RootDesk/MyDesk/Operator/UI/OperatorPlayerManagementUILogic.mlua`

전투·탐험 및 성장·은퇴·시설·시장·우편의 지정 검토에서는 추가 제품 결함을 확정하지 않았다. 미재현 가설, 이미 수정된 항목, 스타일·미세 최적화는 제품 수정 대상으로 삼지 않았다.

## 검증기 보완

표준 검증기는 기존 분류 불일치 3개와 미등록 테스트 12개 때문에 실행 전 검사를 통과하지 못했다. 기능 폴더와 등록을 일치시켰으며 검증기의 누락 거절·경로 검사 기준은 변경하지 않았다. 루트에 놓였던 4개 테스트는 기능 폴더로 이동하고 상대 경로 깊이만 보정했다. 신규 운영 UI 회귀도 등록했다.

기존 전투 사망·첫 탈출 검사에는 현재 실제 호출되는 메서드의 로드 의존성을 추가했다. 개인 보상과 고유 스킬 상위 화면 검사는 누락된 unittest 진입점을 추가해 직접 실행 시 실제 검사가 실행되도록 했다.

기록 크기 검사는 실제 `RUN_HISTORY_ROWS_1` 코덱·별칭 CSV를 로드하고 압축 후 저장 바이트를 판정한다. 공유 행 압축 이후에도 서로 다른 설명으로 크기 초과를 유발하며 30,884바이트 경계, 오래된 기록 퇴거, 삭제 영수증 보존, 한 건의 초과 기록 보존 및 저장 실패 롤백을 확인한다. 제품 저장 한도나 코덱 구현은 바꾸지 않았다.

## 검증 결과

아래는 최초 배치와 수정 후 대상 재실행의 **최신 성공 결과를 파일별로 한 번씩 집계**한 것이다. 한 번의 전체 일괄 실행이 모두 통과했다는 뜻이 아니다.

| 실행 파일 — `tools/msw/tests/` 기준 | 최신 결과 |
|---|---:|
| `ui/operator_workspace_regression.py` | 21 PASS |
| `storage/operator_player_read_contract_regression.py` | 3 PASS |
| `storage/operator_player_management_regression.py` | 18 PASS — 병행 작업 추가분 포함 |
| `storage/operator_compensation_contract_regression.py` | 9 PASS |
| `exploration/combat_death_presentation_regression.py` | 5 PASS |
| `economy/first_escape_objective_regression.py` | 9 PASS |
| `lifecycle/level_up_monster_skill_regression.py` | 9 PASS |
| `lifecycle/unique_selection_inheritance_regression.py` | 8 PASS |
| `exploration/monster_skill_regression.py` | 20 PASS |
| `exploration/inherited_unique_combat_regression.py` | 6 PASS |
| `storage/run_history_size_regression.py` | 5 PASS |
| `ui/combat_effect_lifetime_regression.py` | 7 PASS |
| `ui/passive_presentation_regression.py` | 6 PASS |
| `ui/skill_presentation_coverage_regression.py` | 2 PASS |
| `ui/skill_retirement_regression.py` | 5 PASS |
| `ui/unique_skill_edit_parent_regression.py` | 5 PASS |
| `tooling/operations_admin_builder.test.cjs` | 2 PASS |
| **개별 테스트 합계** | **140 PASS** |

별도 직접 실행 스크립트인 `storage/operator_operation_inbox_regression.py`와 `tooling/monster_animation_regression.cjs`도 exit 0이다. 위 140개에 임의로 합산하지 않았다.

`node tools/msw/tests/run_architecture_review.cjs --list`는 exit 0이며 등록 182개 중 Maker 수동 항목은 5개다. **182개 등록은 182개 실행 성공을 뜻하지 않는다.** `git diff --check`도 exit 0이다. 최종 대조에서 제품 UI 두 파일과 테스트 catalog의 해시가 운영 UI 21개 통과 당시와 동일했다.

## 증거와 재실행

- `before_verified.json`: 전체 스캔 완료 후 원본 소스의 행 누락·잘못된 RPC·이전 대상 승인 재사용 재현 수치.
- `probe_baseline.py`: 원본 Git 파일을 메모리에서 실행하는 재현 도구. checkout이나 운영 계정 변경을 하지 않는다.
- `validation_final.json`: 최초 최종 검증 배치의 원문. 병행 수정 도중 실패 및 당시 시험 의존성 누락도 그대로 보존했다.
- `verification_completion.json`: 실제 대상 재실행 결과와 최초 배치를 합친 최신 결과, Git/index/보호 파일/소스 해시 대조. 대상 재실행의 connector session ID도 기록했다.
- `verify_review.py`: 선택한 회귀를 다시 실행하고 새 파일명으로 증거를 남기는 도구. 기존 결과를 덮어쓰지 않는다.

예시: `python -B Docs/Operations/ReviewEvidence/2026-09-22/weekly-review-workspace-0616/verify_review.py validation_next.json`.

`before.json`은 전체 스캔 완료 전의 초기 관측이다. 행 누락의 최종 수치 근거로 사용하지 않고 `before_verified.json`을 사용한다.

## 병행 작업 및 보존

작업 시작 전 기존 변경 12개를 해시로 기록했다. 중간 대조에서는 12개 모두 일치했다. 최종 대조는 11개가 일치하고 `Docs/Architecture_Guide.md`만 다른 작업에 의해 추가 변경된 상태다. 이 리뷰에서는 해당 파일을 편집하거나 되돌리지 않았다.

최종 검증 도중 다른 작업이 `OperatorOperationLogic.mlua`와 `operator_player_management_regression.py`에 복원 경로 수정 및 검사를 추가했다. 이 리뷰는 그 파일들을 수정하지 않았으며 자신의 제품 수정 성과로 계산하지 않는다. 새 테스트가 먼저 추가된 시점의 3 ERROR를 보존했고, 이후 직접 재실행은 18/18 PASS였다. HEAD는 바뀌지 않았으며 스테이징은 비어 있다.

이 리뷰가 갱신한 기존 문서는 `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`, `Docs/plan/Monster_Skill_Implementation.md`, `tools/msw/tests/README.md`다. 역사적 실행 기록과 Archive 자료는 수정하지 않았다.

## 검증 한계

검사는 실제 authored mLua 메서드와 Node 도구를 호스트에서 실행하며 네이티브 UI·시계·저장·전송은 명시적 시험 포트다. Maker 빌드·화면 렌더링·게시 환경 실제 저장/접속은 실행하지 않았다. 실계정 회수·보상·복원도 수행하지 않았다. 전체 등록 호스트 검사를 일괄 실행한 결과로 확대하지 않는다.
