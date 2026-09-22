# 주간 코드 리뷰 — 운영 감사 목록 정합성

## 범위와 보존

- 기준: 2026-09-15 00:00 KST 이후 Git 변경, `feature/post-ui4-followup`, HEAD `a9fa1636`.
- 캐릭터 성장·고유스킬 선택/전승·은퇴·스킬석, 탐험·전투·수동/자동 정산, 운영자 회수·감사 조회의 주요 경로를 검토했다. 주간 변경 파일 전부의 전수 검증이나 Maker 검증으로 해석하지 않는다.
- 시작 작업 트리의 파일 해시는 `baseline.json`에 기록했다. 기존 제품 변경·기존 테스트 본문·데이터 CSV·공용 하네스는 수정하지 않았다. Git stage/commit/reset/checkout/stash를 수행하지 않았다.

## 수정한 확정 결함 1건

`fc4832d5`가 도입한 `OperatorAccountAuditStorageLogic.List`의 작업 단위 병합은 첫 단계가 필터에 맞으면 즉시 복사 행을 반환하고 `emitted`로 고정했다. 같은 작업의 나중 INTENT/RESULT는 내부 병합 객체만 바꾸므로 화면 행에 반영되지 않았다.

- INTENT 먼저: 이미 완료된 작업의 완료 상태가 비었다.
- RESULT 먼저: 대상 계정과 작업 의도 시각이 누락되거나 결과 시각으로 고정되었다.
- BIND 먼저: 작업명·상태·대상이 비어 있는 행이 고정되었다.
- 기간 필터: RESULT 시각은 범위 안이지만 우선 기준인 INTENT 시각은 범위 밖인 작업도 남았다.

현재 UI는 `OperatorPlayerManagementUILogic.RequestAudit`에서 `groupByOperation=true`를 보내고 `OperatorWorkspaceUILogic`이 응답 행을 그대로 표시한다. 신규 테스트의 기대값을 기존 설계 근거로 사용하지 않았다.

제품 수정은 `RootDesk/MyDesk/Operator/Storage/OperatorAccountAuditStorageLogic.mlua` 한 파일이다. 작업 단위 조회는 전체 저장 페이지의 단계 병합 후 필터를 적용하며, 확정 결과를 최대 25행씩 전달한다. 모든 결과가 전달되어야 완료와 빈 커서를 반환한다. 스캔 중에는 확정 행 없이 다음 커서를 유지한다. 원래 개별 기록 스트리밍, 검색 조건의 커서 결합, 저장 페이지 조회 실패의 재시도는 유지했다. 감사 원본이나 계정 자산을 쓰는 변경은 없다.

신규 회귀는 `tools/msw/tests/storage/operator_audit_grouping_regression.py`이며 테스트 목록·README에 등록했다. 구현 설명만 Architecture_Guide와 UI 부록에 반영했다.

## 실행 결과

| 명령 | 결과 |
|---|---|
| `python -B tools/msw/tests/storage/operator_audit_grouping_regression.py -v` 수정 전 | 11개 실행, 4 통과 / Lua assertion 오류 7, exit 1 |
| 같은 명령 수정 후 | 11 통과, exit 0 |
| `python -B tools/msw/tests/storage/operator_player_management_regression.py -v` | 18 통과, exit 0 |
| `python -B tools/msw/tests/storage/operator_player_read_contract_regression.py -v` | 3 통과, exit 0 |
| `python -B tools/msw/tests/ui/operator_workspace_regression.py -v` | 21 통과, exit 0 |
| `python tools/msw/tests/exploration/auto_manual_reward_parity_regression.py` | worker-2 실행: 3 통과, exit 0 |
| `python tools/msw/tests/exploration/live_auto_checkpoint_regression.py` | worker-2 실행: 24 통과, exit 0 |
| `python tools/msw/tests/exploration/monster_skill_scheduler_regression.py` | worker-2 실행: 9 통과, exit 0 |
| `node tools/msw/architecture_contract_regression.cjs` | 615 scripts / failures 0, exit 0 |
| `node tools/msw/tests/run_architecture_review.cjs --suite storage --list` | 44개 등록 항목, 신규 회귀 등록 확인, exit 0; 실행이 아닌 목록 검사 |
| `git diff --check` | exit 0; 기존 파일의 줄바꿈 경고는 별도 |

수정 후 중복을 제외한 호스트 회귀는 89개 통과다. 신규 Python 파일의 문법 검사도 통과했다. 전체 테스트 모음이나 실제 Maker/native 저장·화면 검증을 실행한 것은 아니다. native 저장 페이지·JSON은 명시적 호스트 포트다.

## 독립 검토

worker-1은 성장·전승·은퇴·스킬석 경로에서 이번 주 변경으로 인한 추가 확정 결함을 찾지 못했다. 신규 실행 없이 실제 호출 경로와 주간 diff를 검토했으며 기존 dirty/이동 테스트를 수정하지 않았다.

worker-2는 탐험·전투 검토와 위 36개 기존 회귀를 마친 뒤, 감사 제품 diff와 신규 회귀 두 파일만 READ ONLY로 재검토했다. 병합 완료 시점, 필터, 25행 페이지, 완료 조건, 개별 조회, 실패 커서 보존에 새 명백 결함 0건을 보고했다.

## 검증 자료

`audit-before.log`와 `audit-after.log`는 동일 신규 회귀의 수정 전후 원문이다. 나머지 prime 실행은 각 이름의 `.log`와 명령·exit가 담긴 `.json`으로 보관했다.

`preservation-check-final.json`이 최종 보존 판정이다. 초기에 생성된 `preservation-check.json` / `preservation-check-raw.json`은 검증 보조 코드의 혼합 CRLF/LF 처리 및 패치 도구가 바꾼 README 문맥 줄바꿈 때문에 실패했던 중간 기록이다. 기존 README 문맥의 줄바꿈을 시작 해시와 일치하도록 복원했고, 최종 판정은 텍스트 정규화 없이 원래 바이트 해시를 대조한다. 중간 기록을 덮어쓰지 않았다.
