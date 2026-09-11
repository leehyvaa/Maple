> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Operations/Release_Runbook.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 출시 보안 보완 구현·검증 기록

> 후속 상태: 시즌패스 제거 후 상거래 소유자는 CommerceApplicationLogic이며 `5f2e88ed`의 RPC/정책은 각각 124개다. RPC·월정액 타이머·구매 콜백은 동일한 계정 작업 경계를 사용한다. 아래 127개와 과거 클래스명·직렬화 범위는 당시 구현/검증 기록이다. 최신 보완은 [UI 리뷰 수정 기록](UI_Review_Fixes_20260910.md)을 따른다.

작성일: 2026-09-08 (KST)

feature/ui의 df9bdf0c734f471cd15c1cb0f9460e24f399fb2d에서 feature/security-hardening을 분기해 C:/DungeonExplorers-security 독립 worktree에서 작업했다. 원래 C:/DungeonExplorers 작업 트리와 다른 AI의 미커밋 변경은 수정하지 않았다. Oracle·DevSpace·다른 에이전트에 위임하지 않고 로컬에서 직접 수행했다.

상태: **코드·설정·데이터·문서 보완 및 로컬 보안 검증 완료. Maker import/빌드·런타임과 Private Release 검증은 미완료. 출시 승인 기록이 아니다.**

최초 조사와 공식 MSW 자료 목록은 [보안 방어 계획](Prelaunch_Security_Defense_Plan_20260908.md)을 참고한다. 계획서의 취약 경로·RPC 누락 수는 수정 전 시점의 기록이다.

## 1. 적용 범위

| 항목 | 적용한 변경 | 직접 확인한 증거 |
|---|---|---|
| S1 입찰 | 계정·매물·금액 지문, 서버 operationId, 차감/의도 원자 저장, 전역 성공·거절 결정 보존, terminal 저장 뒤 ACK | 동일 ID/다른 매물·금액, 타임아웃 전후, 재접속, 매물 삭제, ACK 실패 주입 |
| S2 호출 제한 | 누락 6개를 포함한 127 RPC/127 정책 행 대조, CSV logicName 매핑, 총량·함수별 native 등록 및 서버 token bucket, 16개 대기 큐 | 실제 RPC 선언 전수 검사, FIFO/yield/넘침, 최초 등록/재등록 방지, 토큰 충전·시계 역행 |
| S3 입력 | 파싱 전 JSON 길이/깊이, 값 합산 예산, 정수·유한수·dense array, 숙련석 비용·개수 검증, operation ID 제어문자 거절 | NaN/무한대/소수/문자 숫자/순환/희소 테이블/초과 길이 및 정상 입력 |
| S4 설정 | ServiceAuthorityCheck와 RestrictedPlayerEntitySync를 true로 변경; PlayerEntityAuthorityCheck=true 유지 | 디스크 설정 검사만 통과; 실제 Maker 호환성 미검증 |
| S5 운영 권한 | stale 캐시 및 비정상 응답으로 운영자 권한을 허용하지 않음 | 오래된 조회 거절·최신 정상 조회 허용 |
| S6 결제 | 영구 영수증 우선, disabled CHARGE 지급 정의 보존, 실제 grantItemId 계약 사용, 잔액 안전 정수 범위 확인 | 판매 종료·중복·다른 상품/소유자·알 수 없는 SKU·지급 실패·잔액 초과 |
| S7 요청 경계 | bridge 역참조 전 정확한 소유 Entity/부착 Component 확인, SecurityReady 및 성공한 load 검사, 지연 실행 전 신원 캡처 | 127 RPC × nil bridge/다른 사용자/잘못된 입력 = 381회 실제 메서드 호출 |
| V1 동시성·불확실한 저장 | authored RPC 계정 큐, 예외 후 저장 차단, 방출 outbox snapshot 범위 축소, 활성화 응답 실패 시 커밋된 대원/보상 rollback 제거 | yield 순서·예외 정리·오래된 snapshot 복원·활성화 응답 유실 주입 |
| V2 이력·노출 | 미완료 입찰과 ACK 전 환불 기록 pin, 공개 시장/전체 snapshot/자원 HUD의 원장 비노출 회귀 검사, 예외 원문 로그 제거 | 일반 이력 정리 후 기록 보존, ACK 재시도, private marker 비노출·원본 기록 유지 |

모든 응답·백그라운드 작업·다중 접속·운영 관측의 전 경로를 검증했다는 뜻은 아니다. 기존 서버 권한·DTO 투영·영구 결제 원장 구조를 사용하면서 확인된 경계를 보완했다.

## 2. 거래 복구 계약

### 입찰

1. 예상 BID 결과가 일반 CAS 예산 49,968 bytes 안에 드는지 먼저 확인한다. 초과하면 차감·의도 저장 없이 거절한다. Resources의 market-bid:<clientActionId>에 MARKET_BID 의도, [profileCode, listingId, amount] 지문, 실제 차감액, 서버 발급 operationId와 확인한 전역 marketVersion을 보존한다. 차감과 DEBITED 기록은 같은 저장이다.
2. 저장 확인 뒤 서버 operationId로 같은 marketVersion의 BID를 보낸다. 전역 bidOperations의 기존 결정은 버전 비교와 다른 매물의 마감 처리보다 먼저 확인한다. 새 결정을 저장할 때는 성공과 거절을 모두 남기며 이 기록은 매물 삭제와 독립적이다.
3. 기존 결정이 없고 marketVersion이 증가했으면 이전 CAS 토큰은 더 이상 일치할 수 없으므로 BID_STATE_CHANGED로 종결한다. 용량 부족으로 결정을 추가할 수 없으면 기존 상태의 version만 CAS 갱신해 이전 요청을 차단한 성공 응답을 확인한 뒤 종결한다. 복구 CAS 결과 불명·버전 역행은 환불 근거가 아니며 DEBITED를 유지한다.
4. 전역 성공이면 COMMITTED, 확정 거절이면 원래 차감액을 한 번 환불하고 COMPENSATED를 저장한다.
5. 로컬 terminal 저장이 확인된 후 ACK_BID로 전역 결정을 정리하고, 다시 로컬 marketAckPending 해제를 저장한다.
6. 로그인 및 시장/우편 조회가 저장된 의도를 재처리한다. 동일 계정에서 미완료 또는 ACK 대기 입찰이 있으면 먼저 복구한다.

최근 64건으로 제한되는 일반 금융 이력과 미완료 거래의 수명을 분리했다. DEBITED 및 marketAckPending 기록은 일반 정리에서 제거하지 않는다. 구형 boolean 입찰 차감 영수증을 새 입찰의 지급 증거로 인정하지 않는다.

### 환불·방출

- 환불 영수증은 entitlementId에 금액을 결합하고 전역 ACK 전에는 appliedOps 개수/바이트 정리에서 제외한다. 전역 ACK 이후 로컬 pin 해제가 실패해도 다음 조회에서 재지급 없이 정리한다.
- 남아 있는 구형 boolean 환불 영수증은 재지급 없이 pin 기록으로 이관한다. 이전 버전에서 이미 제거된 과거 기록은 자동 복구할 수 없다.
- 방출 예약은 계정으로 범위를 나눈 operation ID와 계정/대원/버전 지문을 사용한다. 로컬 Characters·PendingJobs·Resources 커밋 뒤 전역 활성화가 불확실하면 marketReleaseOutbox를 유지한다.
- 성공한 계정 로드와 진행 중인 로컬 저장이 없음을 확인한 뒤 RECONCILE_RELEASES 한 번의 CAS로 자기 RELEASE_PENDING 예약과 outbox를 대조한다. outbox에 있으면 활성화하고, 없으면 예약·캐릭터 사본·listingOrder/appliedOps 연결을 함께 제거한다. 다른 계정 및 활성 매물은 제거하지 않는다.
- outbox 정리의 로컬 snapshot은 전역 복구 호출이 끝난 뒤 확보한다. 저장을 기다리는 동안 진행된 다른 작업을 과거 snapshot으로 되돌리지 않는다.

### 저장 한계와 복구 운영

- Published 시장 상태는 기존 GlobalDataStorage CAS를 사용한다. 초기화의 무조건 Set은 제거하고 UpdateAndWait(key, "", initialJson) 뒤 재조회한다. **누락 key에 빈 expected value를 사용하는 생성 동작은 실제 MSW에서 아직 확인하지 못했다.** 미지원이면 기존 값을 덮어쓰지 않고 실패한다. 출시 전 비어 있는 테스트 저장소와 두 서버 경합으로 확인해야 한다.
- Published 일반 CAS/입찰 사전검사는 49,968 bytes까지 허용해 native 50,000 bytes 한도 안에 복구 version 갱신용 32 bytes를 남긴다. 예약 정리·version 갱신만 복구 한도를 사용한다. 활성 거래/환불 기록을 삭제해서 한도를 맞추지 않는다. 전역 단일 key의 예상 출시 부하·성장량 측정과 필요 시 key 분할은 남아 있다.
- 미해결 입찰은 같은 계정의 재접속 또는 다음 시장/우편 조회로 복구한다. 입찰 실패 표시만 보고 수동 환불하거나 financialOps/bidOperations를 지우지 않는다.
- 실제 저장소 장애·크기 초과로 복구가 계속 실패하면 기존 운영 통제로 관련 신규 요청을 제한하고, 개인 DEBITED 기록과 전역 operationId/지문/결정을 함께 대조한다. 원장 원문을 일반 게임 로그나 Client에 출력하지 않는다.
- 플랫폼 결제 콜백은 기존 SeasonPassApplicationLogic의 직렬화·영구 영수증 트랜잭션을 사용한다. RPC 큐가 모든 native 콜백/백그라운드 작업을 포괄하지 않으므로 실제 동시성 검증은 별도다.

## 3. 입력·호출 제한

RequestRateLimitData.csv는 functionName, maxCalls, refillPerSecond 및 실제 선언 logicName을 소유한다. 새 RPC, 이름 변경 또는 Logic 이동은 CSV·manifest·호출부·검사를 같은 변경으로 갱신한다. RequestPlacement는 GameRequestBridgeExplorationLogic에 있고 Component의 ApplyPlacement는 ServerOnly다.

PersistenceRuntimePolicyData.csv의 RPC_TOTAL_MAX_CALLS=80, RPC_TOTAL_REFILL_PER_SECOND=40은 계정 token bucket의 용량/초당 충전량이다. 함수별 정책과 함께 적용한다. Room당 native 설정은 한 번만 등록해 다른 사용자의 입장 때 제한 상태를 초기화하지 않는다. native 설정이 경고만 남기는 경우에도 서버 로컬 제한이 적용된다.

입력 경계는 문자열 16,384 bytes/개, 합산 값 예산 32,768 bytes, 노드 512개, 테이블 깊이 8이다. 합산 예산은 전송 패킷 전체 크기의 실측이 아니라 authored 입력 검증 기준이다. JSON은 파싱 전에 길이와 문자열 escape를 고려한 중첩을 확인한다. 허용된 범위라도 도메인 상태·소유권·가격·행동 조건 검증을 계속 거친다.

수치와 큐 상한은 정상 UI burst 및 저장 크레딧을 실제 서버에서 측정해 조정해야 한다. 현재 수치만으로 서비스 거부 공격 전체나 정상 사용성까지 보증하지 않는다.

## 4. 로컬 검증

독립 worktree 루트에서 실행한다. Python 의존성은 별도 가상환경에 설치할 수 있다.

```powershell
python -m venv .venv-security
.venv-security/Scripts/python -m pip install -r tools/msw/security_test_requirements.txt
.venv-security/Scripts/python tools/msw/security_hardening_regression.py
node tools/msw/audit_security_hardening.cjs
node tools/msw/audit_worldshop_entitlement_adapter.cjs
node tools/msw/audit_magic_engraving.cjs
node tools/msw/audit_release.cjs
git diff --check
```

이번 실행은 프로젝트 파일을 오염시키지 않도록 OS 임시 폴더에 Lupa 2.6을 설치했다. native/storage 포트를 테스트 대역으로 두고 **실제 authored mLua 메서드 본문**을 추출해 Lua 5.4에서 실행했다. 메서드 선언 타입을 제거하고 지원하는 mLua 복합 대입을 변환한다. MSW의 타입 검사·RPC 직렬화·컴포넌트 프록시·저장 서비스·결제 서비스는 재현하지 않는다.

| 검사 | 결과 |
|---|---|
| security_hardening_regression.py | PASS: 메서드 본문 526개 구문 컴파일, 검증 조건 159개, 실제 RPC 경계 호출 381개 |
| audit_security_hardening.cjs | PASS: Server RPC 127개, rate 정책 127행, 위반 0 |
| WorldShop adapter / magic engraving 기존 감사 | PASS: 새 영수증 순서·상품 인덱스·CSV 매핑에 맞게 계약 검사 갱신 |
| git diff --check | PASS |
| audit_release.cjs | FAIL: 기준 287건 → 변경 후 282건; 아래 차이 참조 |
| Maker import/빌드/런타임 | 미수행 |
| Private Release 다계정·실제 CAS/결제 | 미수행 |

보안 구조 검사는 audit_release.cjs에 연결했다. Python/Lua 행동 검사는 별도 명령이며 위 명령을 함께 실행해야 한다.

### 전체 출시 감사의 변화

전체 감사 기준을 완화하거나 기존 실패를 숨기지 않았다. 새 실패 종류는 없지만 기존 수치 초과 중 일부는 늘었다.

- 해소 5건: 미등록 직접 인증 3개(appearance preview 2개와 ScreenData), Component의 RequestPlacement wrapper, GetRequestBridgeLogicName 메서드 99줄 초과.
- EndgameApplicationLogic: 785 → 783줄, 기존 750줄 기준 초과 유지.
- PlayerResourceSupportLogic: 792 → 907 → 908줄, 기존 650줄 기준 초과 증가. 원자 차감/보상 및 영수증 정리를 기존 등록 소유자에 모으면서 커졌다. 후속 책임 분리 과제다.
- TUNING_CANDIDATE_REGRESSION: 1039 → 1076 → 1079, 기준 143 초과 증가. 입력/저장 방어 상수 등이 추가됐으며 검사 수치 자체를 승인 근거로 바꾸지 않았다.
- 다른 구조·UI·현지화 관련 기존 실패는 이번 보안 변경 범위에서 일괄 수정하지 않았다.

### 리뷰 후속 수정 검증 (2026-09-08)

리뷰 대상 f11c612e에서 재현한 두 회귀를 같은 보안 브랜치에서 수정했다. 기존 122개 조건에 37개를 추가해 159개가 통과했다.

- 실제 StorageLogic의 Published 경로에 native CAS 대역을 연결한 약 50KB 상태: 차감 전 용량 거절, 재접속 후 골드 1,000 유지, 금융 의도 없음, 시장/우편 조회 유지.
- 사전검사와 차감 저장 사이의 전역 변경, 차감 후 늦은 CAS 도착: 원래 버전에서만 재시도하며 보상 뒤 늦은 CAS는 conflict로 거절. 중복 환불 없음.
- marketVersion이 없는 기존 DEBITED 의도: 용량 부족에서 version-only CAS 응답 유실 시 환불하지 않고, 다음 확인 성공 뒤 한 번 보상.
- 이미 저장된 성공 영수증: 이후 시장 용량 증가·매물 마감·버전 변경이 있어도 기존 성공을 먼저 확인하며 오환불하지 않음.
- 로컬 방출 저장 실패: 원래 캐릭터/골드를 보존하고 outbox에 없는 자기 예약·순서·operation 연결을 제거. 다른 사용자 예약과 활성 매물 보존.
- 로컬 저장 성공 후 응답 유실, 저장 진행 중, 전역 활성화 ACK 유실: 확정되지 않은 상태를 삭제하지 않으며 재로드한 outbox로 활성화·ACK를 재처리.
- 정적 전체 감사는 후속 수정 전후 282건 실패로 동일하다. 기존 클래스 줄 수 및 튜닝 후보 수치 초과가 위와 같이 증가했고 새 실패 종류는 없다.
- Maker get_world_info 호출은 성공했지만 worktree 경로를 반환하거나 대상 worktree를 지정하는 기능이 없어 공용 Maker의 Refresh/Play/Stop은 실행하지 않았다. 본문 실행 증거는 Lua 5.4 + 저장소 대역이며 실제 Maker 런타임 증거가 아니다.

## 5. 별도 세션에서 남은 필수 검증

현재 연결된 Maker 도구에는 worktree를 지정하는 인자가 없어, 다른 AI가 사용하는 원래 작업 공간을 Refresh/Play/Stop하지 않았다. 파일의 존재나 Lua 테스트 성공을 Maker 빌드 증거로 취급하지 않는다.

1. 이 브랜치를 연 독립 Maker에서 Refresh → build/normal 로그 → Play → 실제 요청·저장 positive log → Stop을 수행한다. 변경한 property/method/ExecSpace의 재등록, Lua closure의 yield, CSV 신규 logicName 열을 확인한다.
2. 보안 설정 활성화 상태에서 로드·화면 이동·외형 미리보기·배치·탐험·상점 등의 정상 요청이 유지되는지 확인한다. UI 진입은 프로젝트 규칙대로 Navigate를 사용한다.
3. Private Release의 2개 계정/2개 서버에서 첫 시장 key 초기화 경합, 동시 입찰·outbid·마감·삭제, 저장 전후 응답 유실, 이탈/재접속, ACK 전후 복구를 확인한다.
4. 실제 WorldShop 테스트 구매에서 구매 성공 뒤 판매 종료, 같은 구매 재전달, 지급 저장 실패 뒤 재전달을 확인한다. 카탈로그에서 종료한 CHARGE 행과 지급 정의를 삭제하지 않는다.
5. 정상 UI 요청량·대기 시간·시장 payload bytes·저장 크레딧을 측정한다. 전역 key 용량 부족과 과거 영수증 소실은 테스트 대역 성공만으로 해소됐다고 판단하지 않는다.

## 6. 함께 갱신한 문서

- Docs/GameDesignDocument.md: 출시 보안 단계와 검증 상태.
- Docs/Architecture_Guide.md: 요청 직렬화·경제 saga·영수증·설정 경계.
- Docs/StateMachine_Matrix.md: 입찰/환불/방출 복구 전이.
- Docs/GDD_Appendices/02_DB_Table_Spec.md: 금융 의도·전역 결정·환불 pin 저장.
- Docs/GDD_Appendices/03_API_List.md: 127 RPC, 소유권·입력 검증, CSV Logic 매핑, 배치 요청.
- Docs/GDD_Appendices/18_Technical_Design_Document.md: 설정 활성화, 결제 이행, 복구 순서와 남은 실검증.
- RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md: rate 정책 및 판매 종료 SKU 유지 규칙.

기존 게임 수치·보상 기획 의도를 변경하지 않았으며, 자산 편집 문서 영향은 없다. Archive와 .ai-bridge는 수정하지 않았다.


## UI 브랜치 통합 후 검증 (2026-09-08)

이 문서의 당시 결과는 유지한다. 이후 UI 통합에서 추가한 수정, Maker 빌드·런타임 검증, 잔여 릴리스 항목은 [UI 통합 코드 리뷰 및 검증](UI_Branch_Merge_Verification_20260908.md)을 따른다.
