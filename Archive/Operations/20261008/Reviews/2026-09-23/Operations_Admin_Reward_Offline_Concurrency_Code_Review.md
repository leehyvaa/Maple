# 운영관리 보상·오프라인·동시 요청 코드 감사 — 2026-09-23

## 결론

**전체 정상 판정 불가. 재현한 결함 3묶음이 있다.** 이번 요청은 코드 점검이므로 제품 코드와 테스트 계정 데이터는 변경하지 않았다. Maker를 실행하거나 실제 다중 인스턴스 접속을 시험한 결과가 아니다.

검증 방식: 현재 mLua 메서드 본문을 기존 Lua 5.4 하네스에서 실행하고, 네이티브 저장·엔티티 조회 포트에 응답 유실, 충돌, 오프라인, 실행 순서 교차를 주입했다. 소스 검토와 동작 재현을 함께 사용했다. 통과한 회귀 테스트 수는 전체 기능 무결성을 뜻하지 않는다.

## 재현한 결함

### 1. [P1] 다른 인스턴스에 접속한 대상의 회수 힌트가 실행되지 않음

- 위치: `RootDesk/MyDesk/Operator/Application/OperatorOperationRecoveryLogic.mlua:51–52`.
- `OnOperatorHint`가 `PlayerSaveCoordinatorComponent.RequestReady`를 확인한다. 이 속성은 그 컴포넌트에 없으며, 실제 소유자는 `PlayerDBManagerComponent`의 3행이다.
- 실제 선언에서 생성한 coordinator와 RequestReady=true인 manager를 사용해 이벤트 본문을 실행하면 인박스 조회 0회, 회수 실행 0회다. 테스트 포트의 잘못된 객체에 가짜 RequestReady=true를 추가하면 실행 1회로 바뀐다. 제품 코드는 수정하지 않았다.
- 결과: 운영자와 대상이 다른 인스턴스에 있을 때, 이미 접속 중인 대상에 대한 즉시 회수 전달이 중단된다. 업무 문서가 남으므로 다음 로그인 시 복구될 여지는 있지만 즉시 실행 성공으로 볼 수 없다. 같은 인스턴스의 직접 ExecuteOnline 경로와는 다르다.
- 같은 파일 19행의 로그인 분기도 같은 잘못된 속성을 읽는다. 기존 로그인 회귀 포트가 coordinator에 가짜 RequestReady를 넣고, 일반 하네스가 handler를 추출하지 않아 이 누락을 잡지 못했다.
- 수정 방향: 준비 상태는 manager에서 확인하고 coordinator는 Closing/WriteInProgress/OperationInProgress만 담당하게 한다. 실제 두 컴포넌트 선언으로 이벤트 경로를 검사해야 한다.

### 2. [P2] 지급 가능한 스킬석을 운영관리에서 회수할 수 없음

- 위치: `RootDesk/MyDesk/Operator/Catalog/OperatorAccountFieldCatalogLogic.mlua:94`.
- STACKABLE 정책은 `^[%w_]+$`만 허용한다. 정상 스킬석 ID `skill_stone.skill_power_strike`의 마침표가 거부된다.
- 현재 스킬 카탈로그에서 얻은 ID로 지급·수령은 성공했지만 동일 ID 회수 Evaluate는 `OPERATOR_FORBIDDEN`을 반환했다.
- 결과: 모든 보상 종류의 지급/회수 대칭성이 성립하지 않는다.
- 수정 방향: 임의 마침표 문자열을 전부 허용하지 말고, 등록 자원과 유효한 동적 스킬석 ID 계약을 사용한다. 기존 명시적 회수 금지 정책은 별도 유지한다.

### 3. [P1] 장비 첨부 형식·템플릿 검증 누락으로 수령 누락 또는 수령 불가

- 위치: `RootDesk/MyDesk/Mail/Catalog/MailCatalogLogic.mlua:26`, `RootDesk/MyDesk/Economy/Catalog/ResourceLedgerCatalogLogic.mlua:FindInvalidAttachmentEntry`, `RootDesk/MyDesk/Mail/Application/GeneralMailLogic.mlua:48–50`.
- 카탈로그 로드 검사는 items/wallet/stackables만 확인한다. equipment 배열 구조와 templateId는 검사하지 않는다.
- 재현 A: `{"items":{"gold":5},"equipment":{"templateId":"<등록된 장비>"}}`가 카탈로그를 통과한다. 수령은 성공하고 gold 5만 지급되며 장비는 0개다. ipairs가 객체형 equipment를 건너뛰고 우편은 수령 완료된다.
- 재현 B: `{"equipment":[{"templateId":"AUDIT_NONEXISTENT_TEMPLATE"}]}` 역시 로드를 통과하고 수령 단계에서야 `EQUIPMENT_TEMPLATE_NOT_FOUND`로 거부된다.
- 조건: 잘못 작성된 장비 보상 템플릿이 사용될 때 발생한다. 현재 실제 GeneralMailTemplateData는 유효한 메소 전용 WELCOME_MAIL 1행이므로, 기존 발송 우편에서 장비가 소실됐다는 주장과는 다르다.
- 수정 방향: 발송/로드 전 equipment의 배열 구조, 각 행의 타입·필수 ID와 카탈로그 참조를 확인하고, 지급 경계에서도 비정상 형태를 명시적으로 거부한다.

## 정상 동작이 확인된 범위

| 범위 | 코드 실행 결과 | 제한 |
|---|---|---|
| 등록 자원 전체 지급 | enabled 자원 107종 + 현재 카탈로그의 스킬석 1종을 지급해 저장 위치·수량 확인 | 보유량 0에서 각 3개 지급하는 통제 사례 |
| 기존 첨부 형식 호환 | items, wallet, stackables 각각 동일한 108개 ID를 올바른 물리 저장소로 분류 | 네이티브 JSON/저장은 호스트 포트 |
| 재수령 | 같은 우편 재수령은 ALREADY_CLAIMED, 추가 지급 없음 | 다른 우편/다른 업무는 독립 |
| 장비+자원 혼합 | 실제 우편·자원·인벤토리·UoW 메서드로 72개 등록 장비 ID 전달 및 자원 혼합 처리 | BuildInventoryItem은 등록 ID를 확인하는 테스트 대체 구현. 장비 72종의 실제 스탯 생성 검증으로 세지 않음 |
| 창고 부족 | 두 번째 장비에서 INVENTORY_FULL 발생 시 먼저 지급한 자원과 장비, 우편 상태 전체 원복 | 통제 창고 용량 1 |
| 저장 실패 후 재시도 | 자원·장비·우편 상태 원복 후 재시도 시 한 번만 지급 | 원자 저장 포트의 실패 주입 |
| 오프라인 우편 | 엔티티가 없는 수신자에게 대기열 저장 후, 엔티티 등장 시 동결 첨부 전달·중복 전달 방지 | UserId를 알고 있는 큐 경로. ProfileCode 조회 성공까지 보장한 것은 아님 |
| 동시에 들어온 두 수령 요청 | 첫 저장 대기 중 두 번째 요청은 계정 업무 직렬화에서 대기. 저장 1회, 메소 5, 두 번째 ALREADY_CLAIMED | 서로 다른 actionId 사용. 실제 RunAccountOperation/Claim과 호스트 coroutine 실행 순서 |
| 대기열 CAS·ACK 실패 | 동시 추가 보존, 응답 유실/재접속 후 중복 전달 방지, 저장 실패 시 ACK 금지 | 기존 회귀에서 네이티브 저장 포트 대체 |
| 회수·복원 | 영수증 기반 재개, 권한별 차단, 여러 자산 원복, 감사 기록 재시도 | 아래 기존 회귀 범위 |

## 오프라인·다중 접속에서 명확히 구분할 동작

- 우편은 공유 대기열에 저장하며, 계정 본문을 외부에서 직접 덮어쓰지 않는다. 전달 완료와 수령 완료는 별도 상태다.
- 오프라인 회수는 WAITING_TARGET/READY 업무를 인박스에 남겨 로그인 훅에서 처리한다. resetEpoch와 현재 잔액·장비 영향을 다시 평가한다.
- **오프라인 복원은 지원되지 않는다.** `OperatorOperationLogic.Restore:457–458`에서 현재 인스턴스에 owner가 없으면 PROFILE_NOT_LOADED를 반환한다. 복원을 위한 예약 업무는 생성하지 않는다. 다른 인스턴스에 접속한 대상도 이 직접 복원 경로에서는 로드되지 않은 대상으로 취급한다.
- 개인 보상 화면과 ProfileCode 기반 일괄 보상은 GetUserByProfileCode가 UserId를 반환해야 진행한다. 반환하지 못하면 PROFILE_USER_ID_UNRESOLVED가 된다. 오프라인·다른 인스턴스 사용자의 네이티브 조회 가능 범위는 이번 호스트 실행으로 입증하지 않았다. 큐의 오프라인 지원과 프론트 수신자 조회를 혼동하지 않는다.
- 계정 업무 직렬화, 원자 저장, 저장 결과 불확실 시 요청/저장 차단, 영수증 중복 방지를 확인했다. MSW 접속·재접속 소유권을 별도로 재구현하지 않았다.
- 퇴장 저장은 UserLeaveEvent → FlushOnLeave에서 처리한다. 플랫폼 내부 강제 종료까지 보장한다는 의미가 아니다.

## 실행한 기존 회귀

| 실행 파일 (tools/msw/tests/ 아래) | 결과 |
|---|---|
| storage/operator_compensation_contract_regression.py | 9 통과 |
| storage/operator_reclaim_recovery_regression.py | 12 통과 |
| storage/operator_restore_capability_regression.py | 6 통과 |
| storage/operator_player_management_regression.py | 18 통과 |
| economy/mail_working_copy_regression.py | 7 통과 |
| economy/personal_mail_ack_regression.py | 42 통과 |
| storage/mail_initialization_recovery_regression.py | 8 통과 |
| storage/operator_operation_inbox_regression.py | 독립 assert 시나리오 스크립트 PASS (unittest 개수에 합산하지 않음) |

**기존 unittest 총 102개 통과 + 인박스 시나리오 PASS.** 추가 감사 재현기는 13개 결과를 기록했다(정상/대조군 9개, 결함 재현 4개; 결함 원인 3묶음). 기존 테스트 통과와 신규 결함 발견은 모순이 아니다. 기존 포트에 실제 선언에 없는 속성이 들어가거나 장비 보상이 제외된 공백이 있었다.

## 재현 자료

- [추가 코드 실행 재현기](../../../../../Docs/Operations/ReviewEvidence/2026-09-23/operator_reward_code_audit.py)
- [재현 결과](../../../../../Docs/Operations/ReviewEvidence/2026-09-23/operator_reward_code_audit.json)
- [소스 지문·검증 범위](../../../../../Docs/Operations/ReviewEvidence/2026-09-23/operator_reward_code_audit_manifest.json)

프로젝트 루트에서 `python -X utf8 Docs/Operations/ReviewEvidence/2026-09-23/operator_reward_code_audit.py`로 재현할 수 있다. 이 파일은 **현재 결함의 관찰을 기록하는 감사 재현기**이며, 제품 정상 판정을 위한 통과 게이트가 아니다. 실제 저장소·계정은 변경하지 않는다.

제품 구현 변경 없음. 기획문서 영향 없음. 발견한 결함은 아직 수정하지 않았다.
