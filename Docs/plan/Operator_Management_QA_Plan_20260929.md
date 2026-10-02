# 운영 관리 기능 검증 계획

> 2026-10-02 후속: 첨부 운영자 작업 목록을 기준으로 기존 기능을 점검하고 조회 무응답 복구·화면 이탈 후 감사 상세 응답 차단을 보완했다. 신규 조회 회귀 6개를 포함한 실행 결과, 오래된 테스트 설정 수정과 Maker 미실행 항목은 [후속 점검 기록](../Operations/Reviews/2026-10-02/Operations_Admin_Worklist_Audit.md)을 따른다. 아래 2026-09-29 결과는 당시 기록으로 유지한다.

2026-09-29. 운영 관리 문서에 따라 로컬 회귀 검증과 확인된 결함 수정을 진행했다. 실제 mLua를 Lua 하네스로 실행하되 저장소·시계·엔진 IO는 메모리 대역을 사용했다. 160개 unittest와 별도 회수 작업함 시나리오가 통과했다. Maker MCP 실행·빌드·로그 도구가 현재 연결에 없어 Maker/게시 환경의 아래 종단간 시나리오는 모두 미실행이다. 실계정 변경·우편 발송·예약 등록도 실행하지 않았다.

## 기준과 준비

[계정 조회](../Operations/Account_Inspection.md), [라이브 운영 콘솔](../Operations/LiveOps_Console.md), [배포 절차](../Operations/Release_Runbook.md)를 기준으로 한다. OperatorWorkspaceUILogic에 계정·자산·회수 검토·복원·보상·이벤트 일정·예약 공지·전체 우편 페이지가 있다. 권한은 OperatorAuthorizationLogic, 작업은 OperatorOperationLogic/OperatorAssetMutationLogic, 복구·영수증은 OperatorOperationRecoveryLogic/OperatorOperationReceiptLogic, 보상은 OperatorCompensationMailLogic/OperatorBulkMailLogic를 확인한다. 화면 존재는 처리 성공의 증거가 아니다.

Maker/게시 저장소를 분리하고 테스트 계정 A(온라인), B(오프라인), 권한별 운영자를 준비한다. ProfileCode와 MSW UserId를 혼용하지 않는다. 시작 잔액·대원·아이템·우편·영수증과 기대 최종값을 기록한다. 화면은 Navigate("OPEN_OPERATIONS_ADMIN", "")로 진입한다.

| ID | 검증 절차 | 기대 결과와 증거 |
|---|---|---|
| OPS-01 | 계정코드 정확/원정대명 부분 검색, 페이지 이동, 대상 변경 중 지연 응답 | 계정 결과 혼입 없음. 요청 ID·대상·조회 시각·누락 상태 기록 |
| OPS-02 | 대원 목록/상세, 정렬·빈 목록·다수 대원·은퇴 대원·장비 연결 | 저장 자료와 ID/이름/능력치/상태 일치. 표본과 전체 목록 구분 |
| OPS-03 | 재화 회수 미리보기→취소→다시 검토→확정 | 취소는 잔액 불변, 확정만 정량 감소. 음수/0/초과량/오래된 검토본 처리 확인. 감사·영수증 대조 |
| OPS-04 | 같은 회수 요청 재전송·타임아웃·재접속·오프라인 대상 | 변경은 한 번. 미확정 결과를 실패로 단정해 다시 회수하지 않음. 로그인 후 복구 상태 확인 |
| OPS-05 | 확정 RECLAIM 영수증 복원, 중복·타 계정·미확정 영수증 | 회수 자산만 한 번 복원. 장착/탐험/에너지/보상 상태 임의 복구 없음. 전후 잔액·영수증 연결 |
| OPS-06 | 개인 보상/일반·공용 우편, 온라인/오프라인 배달, 수령·중복 수령·만료 | 큐 접수/배달/수령 구분. 같은 deliveryId 중복 지급 없음. 자산·우편 상태 대조 |
| OPS-07 | 일괄 우편 준비·검토·일시정지·재개·부분 실패 | 준비는 발송하지 않음. 고정 대상·템플릿 확인. UNKNOWN은 근거 대조 전 재지급 금지, FAILED_BEFORE_QUEUE만 재시도 |
| OPS-08 | 이벤트 등록·수정·종료/취소, 시작 직전/정각/종료, 겹치는 일정 | 저장과 활성 효과 일치. 중복/겹침은 카탈로그 계약 기준. 재시작 후 누락/이중 적용 없음 |
| OPS-09 | 예약 공지 등록·시각 수정·취소·시각 도달·재접속 | 조기 노출 없음, 취소 반영, 중복 표시 정책 준수. 입력 시간대/저장 시각과 KST/UTC 변환 대조 |
| OPS-10 | 무권한/READ/SUPPORT/OPERATIONS, 권한 철회 후 화면·직접 요청 | UI와 서버 양쪽 권한 확인. 역할별 허용 업무만 가능. Maker 권한을 게시 검증 증거로 사용하지 않음 |
| OPS-11 | 감사 시작 실패, 결과 감사 지연, 도메인 읽기 실패 | 감사 시작 실패는 변경 차단. PENDING을 업무 실패로 단정하지 않음. 읽기 실패를 잔액 0으로 표시하지 않음 |

## 기록과 종료 기준

각 케이스에 환경/빌드, 계정 별칭, 실행자 역할, 요청/작업/영수증 ID, 실행 시각·시간대, 시작 상태, 실행 단계, 기대/실제값, 응답·감사 상태, 전후 화면, PASS/FAIL/미실행, 후속 조치를 기록한다. 매뉴얼의 과거 검증 결과를 이번 결과로 복사하지 않는다.

명부 캐시의 다중 인스턴스 전파·게시 저장소는 게시 테스트 환경에서 따로 확인한다. 개인정보·비밀 설정·전체 계정 JSON을 증거 화면에 그대로 남기지 않는다. 실패 케이스는 재현 테스트를 추가하고 실제 구현과 충돌하는 매뉴얼을 함께 갱신한다.

## 이번 로컬 검증 결과

환경: Windows 호스트, Python 3.13 / Lupa 2.8, `tools/msw/mlua_test_harness.py`. 실제 작성 mLua의 분기 실행 결과이며 MSW 변환·빌드·RPC·화면 조작·실저장 내구성의 통과 증거는 아니다.

| 범위 | 실행 결과 | 확인한 부분 / 남은 실기 |
|---|---|---|
| OPS-01·02 | 로컬 관련 회귀 통과 | 페이지·표본/전체 구분·선택 대상의 지연 응답·읽기 실패·대원 정렬. 실제 검색/스크롤/장비 상세 표시 대조 필요 |
| OPS-03·04 | 로컬 관련 회귀 + inbox 시나리오 통과 | 미리보기 무변경, 초과 회수 거절, 장비 해제·탐험 종료 영향, 중복 작업 연결, 로그인 복구·감사 지연. 실제 저장 중단/재접속 필요 |
| OPS-05 | 신규 복원 회귀 13개 통과 | 확정 영수증 사용, 미확정/타 대상/잘못된 영수증 거부, 권한 분리/철회, 중복 BIND, 기존 장비 충돌, 감사 실패, 미리보기 만료. 온라인 계정 원자 저장 실기 필요 |
| OPS-06·07 | 관련 우편·일괄 작업 회귀 통과 | 큐 ACK·중복 방지·미확정 결과·준비/단계 실행·재개. 실제 온/오프라인 배달·수령·만료 UI 및 다중 인스턴스 필요 |
| OPS-08·09 | 신규 예약 회귀 15개 통과 | 이벤트 5상태 경계·수정·삭제·겹침, 공지 시작/종료·반복·취소·우선순위·로드 실패·재시작. 화면 시간 입력의 KST/UTC 변환, 실제 예약 저장/전파·배너 필요 |
| OPS-10 | 역할표·철회 관련 회귀 통과 | 무권한·READ·SUPPORT·OPERATIONS·PLAYER_OPS·AUDITOR·REVOKE의 실제 권한 로직, stale/실패 명부 차단. 게시 계정별 UI/직접 요청 재검증 필요 |
| OPS-11 | 관련 실패 주입 회귀 통과 | 감사 시작 실패 차단, 결과 감사 지연과 효과 확정 분리, 도메인 읽기 실패·크레딧 소진. 네이티브 장애 실기 필요 |

실행 묶음:

- `storage/operator_*regression.py`: 46개 unittest + `operator_operation_inbox_regression.py`의 `PASS` 시나리오.
- `storage/liveops_*regression.py`: 46개 unittest.
- `economy/*mail*regression.py`: 40개 unittest.
- `ui/operator_workspace_result_regression.py`: 7개 unittest.
- `storage/storage_credit_exhaustion_regression.py`: 21개 unittest.

테스트 경로의 기준은 `tools/msw/tests/`다. Python에서 Lupa를 사용할 수 있는 환경으로 아래 명령을 실행한다.

```powershell
py -3.13 -m unittest discover -s tools/msw/tests/storage -p "operator_*regression.py"
py -3.13 -m unittest discover -s tools/msw/tests/storage -p "liveops_*regression.py"
py -3.13 -m unittest discover -s tools/msw/tests/economy -p "*mail*regression.py"
py -3.13 tools/msw/tests/ui/operator_workspace_result_regression.py
py -3.13 tools/msw/tests/storage/storage_credit_exhaustion_regression.py
```

## 수정한 결함

1. 이벤트 응답이 이전 주기의 상태를 재사용해 시작·종료 경계나 일정 수정 직후 잘못 표시하던 문제: 조회 때 현재 UTC로 계산하고 삭제/비활성 상태를 정리했다.
2. 다른 이벤트·공지 수정만으로 기존 공지가 반복 간격 전에 다시 표시되던 문제: 동일 공지의 다음 발행 시각을 보존했다. 카탈로그 준비 실패 틱은 발행을 중단하며 세션 종료 상태도 정리한다.
3. 복원에서 확정 회수 영수증의 내용을 검증하지 않고 INTENT 미리보기 자료를 사용하던 문제: 대상·작업 ID·종류·수량을 검증한 영수증으로 미리보기와 복원을 통일했다.
4. 아이템 권한만으로 재화 복원이 가능하고 저장 대기 중 권한 철회를 놓치던 문제: 자산별 권한 및 변경 직전 재검사를 추가했다. 계정 작업 대기 중 생긴 복원 BIND도 다시 확인한다.
5. 기존 일괄 우편 회귀 2개가 이전 Queue 경로를 대역 처리하던 문제: 현재 QueueFrozen 경로와 고정 수신자·첨부·deliveryId를 검증하도록 보완했다.

`LiveOps_Console.md`의 우편 경로·역할표·복원·예약 계약, GDD·Architecture·StateMachine의 관련 계약과 이 작업 문서를 최신화했다. 데이터/에셋 편집 안내는 변경한 식별자와 충돌하는 설명이 없어 추가 수정하지 않았다. 최종 실기 Verify는 완료 처리하지 않는다.
