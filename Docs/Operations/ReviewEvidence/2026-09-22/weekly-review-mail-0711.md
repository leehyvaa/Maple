# 주간 코드리뷰 — 보상 우편 배송 확인·재시도 수정

## 범위와 작업 기준

- 검토일: 2026-09-22, KST. Git 범위는 2026-09-15 00:00 KST 이후이며 비병합 커밋 125개를 분류했다.
- 시작 HEAD: `a9fa163662c89cf66ca292af39dfde6b4633a6c0`, branch: `feature/post-ui4-followup`.
- 기준 이전 HEAD: `6b92b8ca396dfda2e19f8cf47a29e220da0a47d0`.
- 기존 미커밋 운영 UI·OperatorOperation·분석기·시뮬레이터·테스트 카탈로그 수정은 이번 변경으로 계산하지 않았다. 해당 기존 작업을 수정하거나 되돌리지 않았다.
- 운영/문의/우편 연결과 탐험/전투/리그, 성장/재화/은퇴/장비의 주요 변경 경계를 분담 검토했다. 모든 커밋의 모든 분기를 동적 실행했다는 의미는 아니다.
- 확인된 제품 결함 2건만 수정했다. 스타일·타입 정리나 기능/밸런스/저장 형식 변경은 하지 않았다. Git commit/add/stash/reset/checkout/revert는 실행하지 않았다.

## 1. 배송된 보상 우편의 공유 영수증 소실

**파일:** `RootDesk/MyDesk/Mail/Application/PersonalMailDeliveryLogic.mlua:204-260`

기존 `Ingest`는 FROZEN 보상 우편을 `DeliverFrozen`으로 계정에 저장한 뒤, 성공 항목을 `pendingBeforeTemplates`에서 제외하고 이를 `state.data.deliveries`에 대입했다. 이후 공유 영수증을 만드는 루프도 이 축소된 목록만 순회했으므로 성공한 FROZEN 항목은 영수증 기록 대상에서 빠졌다. 최종 CAS는 배송 큐에서 해당 건을 지우지만 `receipts[deliveryId]`는 남기지 않았다.

확인한 영향:

- 실제 우편 및 대상 계정의 operator receipt 저장에 성공해도, 운영자 `DescribeDelivery(..., nil)`는 `DELIVERY_NOT_FOUND`를 반환했다.
- 일괄 우편의 결과가 UNKNOWN으로 남은 경우 `OperatorBulkMailLogic.Reconcile`은 배송 큐/공유 영수증 양쪽에서 근거를 찾지 못해 이미 배송된 건의 조정을 완료할 수 없었다.
- 수정 후에는 남은 공유 영수증 때문에 같은 배송 ID를 새 operation으로 다시 큐에 넣으려는 요청도 기존 `DELIVERY_BINDING_UNVERIFIED` 계약으로 거절된다. 실제 보상 이중 수령을 재현했다고 주장하지 않는다.

**수정:** FROZEN 성공 항목은 `deliveredIds`에만 표시하고 공유 ACK 루프까지 원래 배송 목록에 유지한다. 기존 루프가 영수증 기록과 대기 목록 재구성을 함께 수행하게 했다. 템플릿 우편은 기존의 `payloadKind ~= "FROZEN"` 경로를 유지한다.

`DeliverFrozen`의 우편/대상 영수증 원자 저장, 템플릿 우편의 UoW, 공유 CAS 및 실패 재시도는 변경하지 않았다. 저장 실패·미도래 배송은 ACK하거나 제거하지 않는다.

## 2. 가득 찬 우편함이 이미 배송된 건의 완료 처리를 차단

**파일:** `RootDesk/MyDesk/Operator/Application/OperatorCompensationMailLogic.mlua:196-221`

기존 `StageFrozen`은 우편함 수용 한도를 먼저 검사한 뒤 `mailData.delivered[deliveryId]`를 확인했다. 우편 저장은 성공했으나 공유 ACK가 실패한 상태에서 우편함이 가득 차면, 이미 배송된 건도 `MAILBOX_FULL`로 반환되어 공유 큐 정리를 재시도할 수 없었다.

**수정:** payload와 수신자 identity 검증은 그대로 유지하고, 그 다음에 저장된 배송 영수증의 중복 여부를 확인한다. 새로운 배송에만 우편함 수용 한도를 적용한다. 한도를 늘리거나 이미 배송한 우편을 다시 저장하지 않는다.

## 재현과 회귀

기존 `personal_mail_ack_regression.py` 33개는 수정 전 모두 통과했다. FROZEN 계약 검사 3개를 먼저 추가하자 제품 수정 전에는 모두 해당 동작 assertion에서 실패했다. `-k frozen`으로 함께 선택된 기존 UTC 검사 1개는 통과했다.

- 수정 전 명령: `python -B tools/msw/tests/economy/personal_mail_ack_regression.py -k frozen`
- 결과: 4개 중 신규 3개 ERROR, exit 1. 터미널 실행 ID `37974`.
- 실패 근거: `saved frozen delivery was reported missing`, `delivered bulk target lost the evidence required for reconciliation`, `full mailbox blocked acknowledgement of an already saved frozen delivery`.
- 제품 수정 직후 같은 명령: 4/4 PASS, exit 0. 실행 ID `5674`.
- 이후 FROZEN 회귀를 총 9개로 확장했다. 공유 상태 조회·일괄 조정·중복 큐 방지, 가득 찬 우편함, 혼합 배치, 계정 저장 실패, ACK 재시도 소진 후 재로드, 동시 추가/응답 유실, 후속 UoW 거절, 템플릿 저장 롤백을 확인했다.

### 이번 실행의 최종 결과

| 명령 | 최종 결과 |
|---|---|
| `python -B tools/msw/tests/economy/personal_mail_ack_regression.py` | 42 unittest PASS, exit 0 |
| `python -B tools/msw/tests/storage/operator_compensation_contract_regression.py` | 9 unittest PASS, exit 0 |
| `python -B tools/msw/tests/storage/liveops_durable_regression.py` | 10 unittest PASS, exit 0 |
| `python -B tools/msw/tests/storage/liveops_expansion_regression.py` | 20 unittest PASS, exit 0 |
| `python -B tools/msw/tests/storage/manual_claim_archive_retry_regression.py` | 12 scenario PASS, exit 0 |
| `python tools/msw/tests/storage/manual_replay_identity_regression.py` | 6 unittest PASS, exit 0 — 읽기 전용 검토 worker 실행 |
| `python tools/msw/tests/ui/growth_facility_presentation_regression.py` | 7 unittest PASS, exit 0 — 읽기 전용 검토 worker 실행 |
| `python tools/msw/tests/ui/skill_retirement_regression.py` | 5 unittest PASS, exit 0 — 읽기 전용 검토 worker 실행 |

합계: **99 unittest + 12 scenario = 111개 통과**. 수정 전 실행과 중복 재실행은 합산하지 않았다. 최종 제품 상태의 `-k test_frozen_` 재검사 9개도 전부 통과했다. 전체 저장소의 모든 테스트를 실행했다는 의미는 아니다.

`node tools/msw/tests/run_architecture_review.cjs --suite economy --list`도 exit 0이며 기존 개인 우편 테스트가 등록되어 있음을 확인했다. 이는 카탈로그 검증이지 economy 전체 실행 결과가 아니다.

### 제품 결함과 구분한 테스트 연결 보완

1. `tools/msw/tests/storage/liveops_expansion_regression.py`: 기존 두 검사는 이미 제품에서 사용하지 않는 `PersonalMailQueueStorageLogic.Queue`를 가짜 포트로 주입하고, 새 `OperatorAccountFieldCatalogLogic.FeatureOn` 의존성을 로드하지 않았다. 실제 FeatureOn 메서드를 로드하고 테스트 포트를 현재의 `OperatorCompensationMailLogic.QueueFrozen` 경계로 옮겼다. 대상/actor/payload/deliveryId 및 UNKNOWN 선기록, CAS 횟수, 중복 실행 방지 assertion은 유지·강화했다. 첫 실행 20개 중 2개 ERROR → 최종 20개 PASS.
2. `tools/msw/tests/storage/manual_claim_archive_retry_regression.py`: 선택적 로더에 실제 `RunHistoryComponent.BuildBoundedPayload`와 `OperatorRestrictionLogic.Check`가 빠져 setup/인증 단계에서 중단됐다. 두 실제 메서드만 로드 목록에 추가했다. 저장 한도나 업무 제한 검사를 상수 성공으로 대체하지 않았고, 기존 12개 시나리오는 수정 없이 모두 통과했다.

## 별도 검토 결과와 한계

- 탐험/전투: replay 해제→보상 handoff→수동 재개/정산, 패배 연출 후 재진입, 파티 상태 UI 회수, HP 결과 반영, 정산/리플레이 재시도 경로에서 신규 확정 결함 0건.
- 리그: pending match 재개, 수동/자동 정산, pending settlement 및 ACK 재진입에서 신규 확정 결함 0건. 변경 기간 이전부터 있거나 실제 소비 경로가 확인되지 않은 후보는 지적하지 않았다.
- 성장/재화: 고유 스킬 슬롯의 서버 장착, 은퇴→교관/시설 포인트, 시설 업그레이드 차감, 우편함 stale 응답, 창고 장비/성장 아이템 호출 경로에서 신규 확정 결함 0건.
- 우편 제품 두 파일의 수정은 다른 worker가 READ ONLY로 독립 점검했으며, 정상·혼합·저장 실패·ACK 재시도에서 새 결함 0건으로 보고했다.
- 검증은 Lua 5.4/Lupa 호스트 실행이다. 네이티브 저장/계정 원자 저장/JSON/Entity/감사 I/O는 명시적인 포트이며 MSW Maker 빌드·실제 재접속·게시 서버 실행을 검증했다고 주장하지 않는다. 연결된 Maker/공식 Skill 실행 도구는 확인되지 않았다.
- 운영 DB에는 접근하거나 쓰지 않았다. 이미 과거 배송에서 소실된 공유 영수증을 추정하여 채우는 소급 작업도 하지 않았다.

## 문서 및 변경 범위

`Docs/Architecture_Guide.md:817`의 '로컬 우편/영수증 저장 성공 후 공유 큐 ACK' 계약과 `Docs/Operations/MSW_Responsibility_Boundary.md:18-24`의 기존 데이터 보호 원칙을 복원하는 수정이다. 새로운 설계/저장 스키마/배송 정책은 없으므로 작업 중인 기존 설계 문서와 테스트 카탈로그는 수정하지 않았다.

이번 세션은 제품 코드 2파일, 회귀 테스트 3파일을 수정하고 이 보고서만 추가했다. 시작할 때 dirty였던 파일의 변경을 이번 성과에 포함하지 않는다.

최종 `git rev-parse HEAD`는 시작과 같은 `a9fa163662c89cf66ca292af39dfde6b4633a6c0`이다. `git status --short`에는 스테이징된 항목 없이 기존 작업과 이번 미커밋 수정만 남아 있다. `git diff --check`는 exit 0이며 LF/CRLF 변환 예고 외 공백 오류는 없었다.

### 제품·테스트 SHA-256

- `PersonalMailDeliveryLogic.mlua`: `52D6BBBDC1D04181D6F290DA58F7EC930365AB897DD6EA24B5F03CD4006B2D86`
- `OperatorCompensationMailLogic.mlua`: `9C73562126A50F1E0C4CABFCD061014A2F3B115CEF0E227224B104C742554ADD`
- `personal_mail_ack_regression.py`: `36E75078D79D44E6A5B1FC7E95139BF2FE51CD369B0FFC86E2A5213819F4E5E7`
- `liveops_expansion_regression.py`: `36ED33BC5B7D760877B3C4C7286A5C8F0F0AF39CD7A59459FCCDBD9DCAB9C7B7`
