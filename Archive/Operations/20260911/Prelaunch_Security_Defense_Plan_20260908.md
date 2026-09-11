> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Operations/Release_Runbook.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 출시 전 보안 방어 계획 — DungeonExplorers

작성일: 2026-09-08 (KST)
상태: **최초 조사 시점의 정적 분석·계획 기록. 당시에는 게임 코드·설정·데이터를 수정하지 않았고 런타임 취약점을 재현하지 않았다.**

후속 구현: 사용자의 수정 지시로 feature/ui에서 분기한 feature/security-hardening에 보완했다. 현재 구현·검증 상태는 [Security_Hardening_20260908.md](Security_Hardening_20260908.md)를 따른다. 아래 수치와 발견 사항은 수정 전 조사 결과다.

## 1. 판단과 우선순위

가장 먼저 보완할 곳은 **거래소 입찰의 중복 처리와 차감·환불 상태 관리**다. 같은 요청 ID를 다른 매물에 재사용할 때 차감과 입찰의 중복 판단 범위가 다르다. 코드상 추가 차감을 건너뛰면서 새 입찰을 처리할 수 있는 흐름이 확인된다. 출시 전 수정과 재현 검증이 필요하다.

기본적인 서버 권한 구조는 이미 있다. 모든 사용자 작성 Server RPC 선언에서 `senderUserId` 사용을 확인했고, 주요 경제 변경은 서버 정책과 저장 계층을 거친다. 따라서 전체 시스템을 새로 만드는 대신, 아래 경계의 빈틈을 보완하는 순서가 적절하다.

| ID | 우선순위 | 조사 결과 | 필요한 조치 |
| --- | --- | --- | --- |
| S1 | P0 | 거래소 차감 키와 매물별 입찰 키의 범위·내용 불일치 | 거래 내용에 결합된 중복 처리, 차감·입찰·환불 상태 기록 |
| S2 | P1 | Server RPC 127개 중 요청 제한 표에 없는 진입점 6개 | 누락 보완, 등록 범위 자동 대조, 총량·동시 작업 제한 |
| S3 | P1 | 일부 외부 JSON·table 입력을 크기·타입 검증 전에 처리 | 입력별 상한, 안전한 파싱, 정수·유한수·구조 검증 |
| S4 | P1 | WorldConfig 보안 설정 3개 중 2개 비활성화 | Maker에서 활성화 및 호환성 검증 |
| S5 | P1 | 운영자 권한 조회가 오래된 정상 캐시를 허용 | 권한·회수 판단은 최신 조회 성공 시에만 허용 |
| S6 | P1 | 판매 종료 상품의 결제 재전달을 영수증 확인 전에 거절 | 판매 가능 여부와 이미 성립한 구매의 이행 분리 |
| S7 | P1 | 일부 공통 인증 경로가 bridge 유효성 확인 전에 접근 | 중앙 입력 경계와 로드·보안 준비 상태 검사 보완 |
| V1 | 검증 후 결정 | UnitOfWork의 yield 중 겹침, 공유 저장 실패의 불확실성 | 동시 요청·재접속·장애 주입 검증 후 필요한 잠금 범위 확정 |
| V2 | P2·회귀 검증 | 응답 비공개 필드 제거·운영 제한은 존재하나 전 경로 보증 필요 | 응답 계약, 중복 기록 수명, 운영 경보 회귀 검증 |

P0는 경제 무결성 때문에 출시 전에 닫아야 하는 항목이다. P1도 출시 준비 범위에 포함한다. 우선순위는 정적 코드 검토에 따른 판단이며 CVSS 점수나 실제 피해 발생 판정이 아니다. V 항목은 확인되지 않은 취약점을 확정한 목록이 아니다.

## 2. 조사 범위와 근거의 한계

- `RootDesk/**/*.mlua` 516개를 대상으로 Server RPC 선언과 관련 호출을 탐색했다.
- 정확한 `@ExecSpace("Server")` 선언은 127개, 16개 파일에서 발견했다. Logic 126개와 Component 1개다.
- 각 선언 구간에서 `senderUserId` 사용 여부를 확인했다. 이것만으로 하위 로직 전체의 안전성이 증명되지는 않는다.
- `RequestRateLimitData.csv`의 고유 함수 이름 121개와 대조했다. 실제 Maker에 121개가 모두 적용되어 있다는 뜻은 아니다.
- 공통 인증, 거래소, 재화 저장, 결제 영수증, 주요 입력 파싱, 운영자 권한, 연맹 권한, 클라이언트 응답 투영의 중요 경로를 추가로 읽었다.
- Foundation·스크립팅·문서 검색·저장소·검증 지침, 로컬 Native API 정의, 공식 MSW MCP 검색을 먼저 사용했다. 필요한 공식 가이드의 보존본을 Docs 인덱스에서 찾아 대조했다.
- Maker MCP로 현재 `map01`이 편집 상태임을 확인했다. MapBuilder로 읽은 해당 맵은 TileMapMode 0이며, 이번 작업은 엔티티 배치나 전투 구현 변경이 아니다.
- Play, 공격 요청 전송, 결제, 저장 장애 주입, 배포는 수행하지 않았다. 현재 브랜치의 기존 수정·추가 파일도 조사 대상에 포함했으며 다른 작업 내용을 되돌리지 않았다.
- 서버 코드의 정적 분기와 공식 API 계약에서 도출한 위험을 기록했다. 플랫폼의 패킷 크기 제한, 특수 숫자 직렬화, 동시 세션 보장, 실제 요청 처리량은 별도 검증 대상이다.
- `any` 파라미터는 프로젝트의 [Any Parameter 규정](../../../Docs/Operations/Any_Parameter_Migration.md)을 읽고 해석했다. `any`의 존재나 개수를 보안 취약점으로 취급하지 않는다.

## 3. Docs에서 찾은 공식 MSW 보안 문서

| 문서 | 로컬 보존본 | 공식 원문 | 이번 계획에 적용한 내용 |
| --- | --- | --- | --- |
| 패킷 변조 대비하기 | [p1102](../../../Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1102.md) | [공식 가이드](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1102) | 요청자는 엔진이 제공하는 신원으로 식별하고 중요한 상태 변경은 서버에서 검증 |
| 예시로 알아보는 서버 검증 | [p1084](../../../Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1084.md) | [공식 가이드](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1084) | 소유권뿐 아니라 자원·상태·쿨다운·상호작용 조건도 서버에서 확인 |
| RateLimitService 활용하기 | [p1197](../../../Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1197.md) | [공식 가이드](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1197) | Room 단위 제한, Logic/Component 대상 구분, 제한 초과 이벤트 |
| WorldConfig | [p1101](../../../Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1101.md) | [공식 가이드](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1101) | 세 권한 설정의 적용 범위와 동기화 예외 |
| TargetUserSync와 프로퍼티 동기화 최적화 | [p1119](../../../Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1119.md) | [공식 가이드](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=1119) | 개인 데이터 동기화 대상 제한. Logic에는 적용할 수 없음 |

검색 시작점은 [공식 Docs README](../../../Docs/MapleStoryWorldsOfficialDocs/README.md), TASK_MAP·KEYWORD_INDEX와 [공식 Ref README](../../../Docs/MapleStoryWorldsOfficialRef/README.md), TASK_MAP·TAG_INDEX였다. 직접적인 코드 보안 설명은 위 OfficialDocs 쪽에서 찾았다.

현행 웹 페이지의 제목·업데이트 표시도 확인했다. p1102/p1197은 2026-08-18, p1084는 2026-08-20 표시였으며, 로컬 보존본의 수집일은 2026-07-09다. 웹 본문은 동적 렌더링 때문에 전체 대조하지 못했다. 상세 내용의 근거는 **공식 MCP 응답과 로컬에 보존된 공식 본문**이고, 최신 웹 본문 전체와 동일하다고 단정하지 않는다.

결제 콜백은 공식 MCP의 WorldShopService API 설명 및 [로컬 Native 정의](../../../Environment/NativeScripts/Service/WorldShopService.d.mlua)로 추가 확인했다. 콜백이 true로 완료되지 않은 구매는 사용자가 다시 접속할 때 재전달될 수 있다. 관련 가이드는 [WorldShopService 활용하기](https://maplestoryworlds-creators.nexon.com/ko/docs?postId=659)다.

## 4. 이미 구현된 보호 장치

다음은 유지하고 회귀 검증할 부분이다.

| 보호 장치 | 확인한 근거 | 의미 |
| --- | --- | --- |
| 엔진 호출자 신원과 플레이어 소유권 검사 | [GameRequestBridgeComponent](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeComponent.mlua), ValidateCaller 157행 | 임의로 전달한 다른 플레이어 bridge를 정상 소유자로 승인하지 않음 |
| 로드 성공·저장 중 상태 확인 | [PersistenceUnitOfWorkLogic](../../../RootDesk/MyDesk/Shared/Persistence/PersistenceUnitOfWorkLogic.mlua), Begin 11행 | 주요 경제 변경은 저장 준비가 안 된 상태에서 시작하지 않음 |
| 다중 도메인의 원자적 저장 | [PlayerSaveCoordinatorComponent](../../../RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua), WriteAtomicKeysAndWait 195행 | TransactSetAndWait와 성공 키 확인 사용. 원자적 저장 결과가 불명확하면 후속 저장 차단 |
| 영구 결제 영수증과 동시 콜백 보호 | [CommerceApplicationLogic](../../../RootDesk/MyDesk/Season/Application/CommerceApplicationLogic.mlua), 438·463·487행 | 계정별 처리 중 표시, PurchaseId 원문·소유자·상품 대조, 영수증과 지급의 공동 저장 |
| 내부 상점의 유료 충전 우회 차단 | [CommerceEntitlementDomainLogic](../../../RootDesk/MyDesk/Season/Domain/CommerceEntitlementDomainLogic.mlua), 245행 | CHARGE는 WORLD_SHOP_REQUIRED로 거절. 일반 구매는 상품·수량에 중복 키 결합 |
| 운영자 명령 허용 목록과 세부 권한 | [OperatorCommandLogic](../../../RootDesk/MyDesk/Operator/Application/OperatorCommandLogic.mlua), 238행 | 출시 환경 허용 여부·인자·capability·사전 감사 저장 검사 |
| 연맹 가입·경제 요청의 서버 검증 | [AllianceMemberIdentityDomainLogic](../../../RootDesk/MyDesk/Alliance/Domain/AllianceMemberIdentityDomainLogic.mlua), 66행; [EndgameApplicationLogic](../../../RootDesk/MyDesk/Endgame/Application/EndgameApplicationLogic.mlua), 81행 이후 | 가입 역할은 MEMBER만 허용. 출석 날짜와 미션 점수는 서버에서 결정 |
| 탐험 내부 정보 제거 | [PlayerRunStateClientProjectionSupportLogic](../../../RootDesk/MyDesk/Exploration/State/PlayerRunStateClientProjectionSupportLogic.mlua), 14·33행 | seed·snapshot·trace·정산 내부 필드를 제거하는 응답 경로 존재 |
| 클라이언트 인벤토리 영수증 제거 | [PlayerClientSnapshotProjectorLogic](../../../RootDesk/MyDesk/Shared/Presentation/PlayerClientSnapshotProjectorLogic.mlua), 11행 | appliedOps를 UI 응답에서 제거 |

공유 거래소의 CAS 구현도 존재한다. 문제는 CAS 자체의 부재가 아니라, **플레이어 차감과 공유 거래소 변경 사이의 하나의 거래를 어떻게 끝까지 보증하는가**다.

## 5. 우선 보완할 항목

### S1. 거래소 입찰 중복 처리와 차감·환불 결합 — P0

**확인한 코드**

- [GameRequestBridgeMarketLogic](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeMarketLogic.mlua) RequestPlaceTransferBid 39행: 인증 후 클라이언트의 listingId·amount·clientActionId를 전달한다.
- [TransferMarketApplicationLogic](../../../RootDesk/MyDesk/Market/Application/TransferMarketApplicationLogic.mlua) PlaceBid 420행: 453행에서 `market-bid-debit:`와 clientActionId로 차감한다. 차감 함수가 ok이면 공유 입찰을 계속한다.
- [PlayerResourceSupportLogic](../../../RootDesk/MyDesk/Player/PlayerResourceSupportLogic.mlua) SupportSpendGoldOnce 771행: appliedOps에 키가 있으면 금액 대조와 잔액 차감 없이 ok를 반환한다. 기록값은 boolean이다.
- [TransferMarketLogic](../../../RootDesk/MyDesk/Market/TransferMarketLogic.mlua) ApplyBid 411행: 중복 여부는 해당 매물의 `listing.appliedOps[operationId]`로 확인한다. 다른 매물에 같은 ID를 사용한 이력은 이 검사로 발견하지 못한다.
- PlaceBid 465행 이후: 공유 입찰의 모든 실패에 같은 방식으로 환불을 시도한다. [TransferMarketStorageLogic](../../../RootDesk/MyDesk/Market/Storage/TransferMarketStorageLogic.mlua) 160행의 일반 저장 오류를 거래 결과 불명 상태로 구분하지 않는다.

**위험**

하나의 계정이 성공한 요청 ID를 다른 매물에 재사용하면, 개인 차감은 중복이고 새 매물의 입찰은 신규가 된다. 조회·인증·잔액 검사가 있다는 사실만으로 이 불일치를 막지 못한다. 실패 후 환불된 ID의 재사용도 확인해야 한다. 공유 저장이 성공했지만 응답만 실패하는 상황에서는 즉시 환불이 이중 이익을 만들 수 있고, 차감 직후 접속 종료에는 미완료 거래 복구가 필요하다.

이는 정적 호출 사슬에서 확인한 논리적 결함이다. 실제 서버에서 무료 입찰·복제가 재현됐다고 주장하지 않는다.

**방어 계획**

1. 계정 신원·작업 종류·매물 ID·입찰 금액을 중복 기록에 결합한다. 동일 ID의 내용이 다르면 명확한 충돌로 거절한다. 매물의 중복 키도 요청자 신원에 결합한다.
2. 차감 상태를 DEBITED → COMMITTED 또는 COMPENSATED로 기록한다. 보상 완료된 요청을 새로운 입찰의 지급 근거로 사용하지 못하게 한다.
3. 차감과 복구용 거래 기록은 같은 개인 저장 트랜잭션에 넣는다. 공유 입찰은 같은 거래 ID로 확인·재시도한다.
4. 확정된 거절, CAS 충돌, 저장 결과 불명 상태를 구분한다. 결과 불명 상태에서는 거래소 기록을 재조회·조정하기 전 환불을 확정하지 않는다.
5. 재접속 시 미완료 거래를 복구한다. 완료된 기록의 보관·정리 정책은 재시도 가능 기간과 맞춘다.
6. 기존 financialOps의 fingerprint·상태 전이 개념은 재사용할 수 있다. 현재 Wallet용 메서드를 gold 차감에 그대로 연결하지 말고 실제 gold 저장 구조에 맞게 설계한다.
7. 거래소를 먼저 닫고 수정할 필요가 생기면 **서버 명령 진입점**을 차단하는 운영 장치를 사용한다. UI에서 버튼을 숨기는 것으로 끝내지 않는다.

**완료 조건:** 같은 ID+같은 내용은 정확히 한 번 처리되고, 다른 매물·금액·요청자로 바뀐 내용은 거절된다. 환불 후 재전송, 차감 직후 종료, 공유 저장 응답 유실에도 재화·매물 소유권이 중복되거나 유실되지 않는다.

### S2. 요청 제한 누락과 고비용 조회 — P1

[RequestRateLimitData.csv](../../../RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv)에는 121개 함수가 등록되어 있다. 다음 6개 Server RPC는 없다.

| 함수 | 선언 파일·메서드 행 | 수행하는 일 |
| --- | --- | --- |
| RequestUseMasteryStones | GameRequestBridgeCharacterLogic:119 | 여러 슬롯의 숙련석 소비와 캐릭터·인벤토리 저장 |
| RequestCharacterMetaCustomizeParts | GameRequestBridgeCharacterLogic:243 | 외형 변경 처리 |
| RequestCharacterAppearancePreview | GameRequestBridgeCharacterLogic:254 | 서버 카탈로그로 외형 미리보기 생성 |
| RequestCharacterAppearancePartsPreview | GameRequestBridgeCharacterLogic:267 | 부위별 외형 미리보기 생성 |
| RequestScreenData | GameRequestBridgeSessionLogic:45 | 분대·장비·전투 상세를 포함할 수 있는 화면 데이터 생성 |
| RequestPlacement | GameRequestBridgeComponent:7 | 플레이어 배치 셀 변경. 현재 UI 호출도 존재 |

[PlayerBootstrapLogic](../../../RootDesk/MyDesk/Player/Application/PlayerBootstrapLogic.mlua) ConfigureBridgeRateLimits 124행은 **표에 있는 행만** 순회한다. 따라서 표에 없는 함수가 있어도 그 수만큼의 등록 완료 로그가 남을 수 있다. 현재 등록 함수는 Logic만 대상으로 한다. UseMasteryStones는 Logic 이름 매핑에는 있지만 제한 표에 없으며, 다른 누락 Logic 함수의 이름 매핑도 보완 대상이다.

**방어 계획**

- RPC 선언·정책 행·Logic/Component 대상 매핑을 자동 대조한다. 새 RPC가 무정책 상태로 추가되면 출시 검사에서 실패시킨다.
- 살아 있는 RequestPlacement는 Component 제한을 별도로 등록하거나 기존 정책에 맞게 Logic 경로로 옮기는 방안을 검토한다. 삭제 여부는 UI 호출 영향 확인 후 결정한다.
- 요청별 제한과 함께 총 호출량·계정별 고비용 작업 동시 실행 수를 제한한다. 조회도 CPU·JSON 인코딩·스토리지 비용을 소비한다.
- UI의 정상 재시도·연속 입력을 측정해 토큰 수와 충전 속도를 정한다. 여기서 임의 숫자를 최종 정책으로 확정하지 않는다.
- Room마다 초기화됐는지 확인한다. 재접속·새 Room의 새 버킷이 경제적 쿨다운을 대체하지 않도록 서버의 도메인 규칙을 유지한다.
- 등록 실패 시 보안 준비 상태를 false로 유지하고 해당 기능 요청을 거절한다. 경고 로그만 남기고 기능을 계속 열어두지 않는다.
- 제한 초과는 집계·표본 로그와 경보로 처리한다. 요청마다 긴 payload를 로그에 남기지 않는다.

사용할 API는 대상에 따라 SetServerFunctionRateLimitForLogic / ForComponent, 총량에는 SetTotalServerFunctionRateLimit이다. 총량 제한은 네이티브 기능과 정상 UI 통신에도 영향을 줄 수 있어 부하 검증을 먼저 한다.

**완료 조건:** 현재 127개가 모두 정책을 갖거나 실제로 비공개/삭제됐음이 증명된다. 신규 진입점 누락 검사가 실패해야 하며, 두 명 이상 접속과 재접속 상황에서 정상 UI가 동작해야 한다.

### S3. 외부 JSON·table·숫자 입력 검증 — P1

**확인한 코드**

- [GameRequestBridgeExplorationLogic](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) RequestStartAuto 105행, RequestStartPractice 124행은 입력이 `{`로 시작하면 즉시 JSONDecode를 호출한다. 파싱 전 바이트 상한·pcall·디코드 결과의 table 확인이 없다.
- [EndgameApplicationLogic](../../../RootDesk/MyDesk/Endgame/Application/EndgameApplicationLogic.mlua) SubmitChampionsRound 658행에는 pcall과 table 검사가 있다. 다만 이 파싱 앞에서 문자열 크기를 제한하지 않는다.
- [SkillMasteryProgressPolicyLogic](../../../RootDesk/MyDesk/Skill/Policy/SkillMasteryProgressPolicyLogic.mlua) PlanStoneSpend 150행은 `math.floor(spend.count or 0)`를 먼저 실행한다. count의 타입·유한성·정수 여부·계산 상한을 먼저 확인하지 않는다.
- [CoreSchemaLogic](../../../RootDesk/MyDesk/Shared/Common/CoreSchemaLogic.mlua)에는 범위가 있는 정수 파서·안정 ID 검사가 이미 있다. 모든 복합 입력이 이를 거치는 것은 아니다.

**방어 계획**

- 인증 다음, 파싱·복사·상태 접근보다 앞에서 입력별 바이트 수, 항목 수, 키 길이를 제한한다.
- JSON은 안전한 파싱 후 최상위 타입, 허용 키, 배열 형태, 필수 필드, 중첩 깊이를 검사한다. 파싱 전 크기 제한과 파싱 후 깊이 검사는 서로 대체할 수 없다.
- 숙련석 count는 실제 number, 유한한 양의 정수, 보유 수량 및 도메인 최대치 이내인지 먼저 검사한다. 합계와 count×exp도 안전 범위인지 검사한다. 소수를 floor로 임의 수용하지 않는다.
- spends는 서버의 최대 슬롯 수 이내, 중복 없는 허용 슬롯으로 제한한다. 문자열 숫자·table 숫자·빈 값·음수·거대한 수·희소 배열에 대한 정책을 명확히 한다.
- ID의 길이·문자 집합을 통일한다. 명령·분대·매물·run ID·appearance 선택 코드 등은 각 도메인 규칙도 확인한다.
- 오류는 안정적인 INVALID_PAYLOAD 계열 응답으로 종료하고 그 전에 재화 차감·저장을 하지 않는다.

비정상 값이 플랫폼 직렬화에서 먼저 차단될 가능성은 있다. 이를 앱 검증의 대체물로 가정하지 않으며, NaN/Infinity가 실제 원격 전송 가능하다고 단정하지 않는다.

**완료 조건:** 잘못된 입력이 예외 로그 폭주·상태 변경·과도한 반복/파싱을 일으키지 않는다. 정상 클라이언트가 만드는 최대 크기의 입력은 허용한다.

### S4. WorldConfig 보안 설정 — P1

[Global/WorldConfig.config](../../../Global/WorldConfig.config) 17–19행의 현재 값:

| 설정 | 현재 값 | 계획 |
| --- | --- | --- |
| PlayerEntityAuthorityCheck | true | 유지 |
| ServiceAuthorityCheck | false | 활성화 후 정상 기능 검증 |
| RestrictedPlayerEntitySync | false | 활성화 후 정상 동기화 검증 |

ServiceAuthorityCheck는 네이티브 Service의 Server 함수를 ServerOnly로 제한한다. 로컬 Native 정의에서 TeleportService의 해당 함수군을 확인했으며, 조사한 사용자 작성 mLua에는 직접적인 _TeleportService 사용이 발견되지 않았다. 그래도 네이티브·엔티티 설정 경로의 호환성까지 확인된 것은 아니다.

RestrictedPlayerEntitySync는 플레이어의 네이티브 프로퍼티 동기화를 제한하지만 **MovementComponent·PlayerControllerComponent·StateComponent·TransformComponent는 예외**다. 설정만으로 이동 조작·상태 조작·위치 기반 보상 위조가 모두 막히는 것은 아니다. 실제 보상과 탐험 진행은 서버 상태로 판단해야 한다.

**방어 계획:** Maker의 WorldConfig 편집 기능에서 값을 변경하고, 이동·상태·아바타·말풍선·맵 전환·구매의 정상 동작을 검증한다. 이번 조사에서는 설정 파일을 수정하지 않았다. Logic RPC가 전달받는 다른 플레이어 참조는 이 설정만으로 보호되지 않으므로 S7을 함께 적용한다.

**완료 조건:** 출시 설정 스냅샷에서 세 값이 의도대로 활성화되고, 금지된 네이티브 호출이 거절되는 반면 정상 기능은 회귀하지 않는다.

### S5. 운영자 권한 조회의 오래된 캐시 — P1

[OperatorRosterStorageLogic](../../../RootDesk/MyDesk/Operator/Storage/OperatorRosterStorageLogic.mlua) Load 6행은 SharedStorageLogic:Get 결과의 ok와 값만 확인한다. [SharedStorageLogic](../../../RootDesk/MyDesk/Shared/Storage/SharedStorageLogic.mlua) Get 65행은 저장소 조회 실패 시 마지막 정상 값을 `ok=true, stale=true`로 반환한다. 운영자 조회는 stale을 거절하지 않는다.

이미 권한을 가진 사람의 과거 레코드가 캐시된 Room에서, 다른 곳에서 권한이 회수되고 현재 조회가 실패하면 과거 권한을 다시 인정할 수 있다. **일반 플레이어 누구나 운영자가 된다는 의미는 아니다.** 기존 권한 회수의 신뢰성 문제다.

**방어 계획:** 운영자 권한 조회에는 캐시 대체를 허용하지 않는 엄격한 읽기 정책을 사용한다. stale·조회 실패·손상된 레코드는 거절하고, 필요한 경우 명시적 권한 revision·만료 정책을 둔다. 일반 안내용 데이터의 정상 캐시 정책까지 일괄 폐기하지 않는다. 명령별 권한·출시 허용 목록·실행 전 감사 저장은 유지한다.

**완료 조건:** 권한 회수 후 저장소 장애를 주입해도 이전 권한으로 명령을 실행할 수 없다. 읽기 전용 운영 화면도 허용 범위에 맞게 차단된다.

### S6. 판매 종료와 결제 재전달 — P1

[WorldShopEntitlementAdapterLogic](../../../RootDesk/MyDesk/Season/Integration/WorldShopEntitlementAdapterLogic.mlua) ProcessPurchase 13행은 27행에서 현재 상품 카탈로그를, 32–35행에서 플랫폼의 현재 판매 상태 Ing를 검사한다. 통과해야 37행 이후 영구 영수증 확인에 도달한다.

공식 WorldShopService 계약은 완료되지 않은 구매를 재접속 시 다시 전달할 수 있다고 설명한다. 따라서 판매 중 성립한 구매의 지급이 지연되거나 콜백 완료 응답이 유실된 뒤 상품이 판매 종료되면, 현재 코드는 지급/중복 확인 전에 거절한다. 기존 구매의 이행 문제이며 결제 영수증 위조가 확인된 것은 아니다.

**방어 계획**

- 플랫폼이 호출한 신뢰 경계, 구매자·PurchaseId·ProductId 검사를 유지한다.
- 이미 저장된 일치 영수증은 현재 판매 상태와 무관하게 중복 성공으로 완료할 수 있게 한다.
- 아직 이행되지 않은 과거 구매는 판매 종료 후에도 해석 가능한 상품 이행 정의를 보존한다. 판매 노출 설정과 과거 구매 지급 정의를 분리한다.
- 보상 내용 변경·상품 폐기 시 과거 지급 기준을 어떻게 보존할지 정한다. 클라이언트가 영수증이나 지급 수량을 제출하는 새 RPC는 만들지 않는다.
- 저장 결과 불명 처리, 영구 영수증, 첫 구매 혜택 동시 저장을 유지한다. 알림·일반 로그 오류가 지급 확정의 의미를 바꾸지 않도록 콜백 마지막 단계도 검토한다.
- [audit_worldshop_entitlement_adapter.cjs](../../../tools/msw/audit_worldshop_entitlement_adapter.cjs) 36–42행은 현재 Ing 조건의 존재를 요구한다. 개선 시 이 문자열 검사를 그대로 남기지 말고 판매 종료 후 재전달의 행동 계약으로 함께 바꾼다.

**완료 조건:** 동일 영수증 반복·동시 콜백·저장 후 응답 유실·판매 종료 후 미이행 구매·상품 노출 제거·로드 지연에도 지급은 정확히 한 번 완료된다.

### S7. 공통 요청 경계의 유효성·준비 상태 — P1

[GameRequestBridgeSupportLogic](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSupportLogic.mlua) AuthorizeMutation/Read/Bootstrap 38·44·50행은 bridge:ValidateCaller를 바로 호출한다. 일부 DispatchTracked 경로에는 nil 검사가 있지만 DispatchMutation/Read 등과 직접 인증 경로까지 일관되지는 않다. ValidateCaller도 self.Entity에 먼저 접근한다.

또한 공통 인증과 RequestLoad는 LoadComplete만 확인하고, UnitOfWork는 LoadSucceeded까지 확인한다. 이 차이만으로 모든 경제 변경이 우회된다고 볼 수는 없지만, 저장 실패 계정의 읽기·비경제 변경·공유 기능 요청 정책이 통일되어 있지 않다.

**방어 계획**

1. 엔진 senderUserId로 owner를 찾고, 유효한 Entity·PlayerComponent·Identity·bridge 소속을 검증한다. 전달받은 bridge가 필요하면 엔진에서 찾은 소유자와 일치하는지 확인한다.
2. nil·삭제된 참조·다른 사용자 참조는 첫 상태 접근 전에 거절한다. 잘못된 bridge로 오류 응답을 전송하려다 다시 예외가 나지 않게 한다.
3. Bootstrap에는 명시적인 제한 예외를 두고, 그 외 작업에는 LoadComplete·LoadSucceeded·보안 정책 준비·계정 쓰기 차단 상태를 일관되게 적용한다.
4. 읽기처럼 보이지만 RefreshEnergy·outbox 정리·저장을 수행하는 경로는 실제 부작용에 맞춰 분류한다.
5. 예외 경계는 파싱/요청 처리에 두되, 저장 결과 불명 오류를 단순 실패로 바꾸고 기능을 계속 진행하게 만들지 않는다.

잘못된 참조가 엔진에서 선차단되는지 여부는 런타임 확인 대상이다. 현재 정적 근거는 인증 전 예외 가능성과 검사 불일치이며, 다른 계정 조작이 재현된 것은 아니다.

**완료 조건:** 잘못된 참조·인증 불일치·로드 실패·보안 등록 실패 상태에서 보호 대상 요청은 도메인 작업에 진입하지 않는다.

## 6. 추가로 검증할 영역

### V1. 같은 계정의 작업 겹침과 저장 실패

UnitOfWork Begin은 현재 WriteInProgress를 검사하지만 Begin부터 Commit까지의 전체 구간 잠금을 취득하지 않는다. 저장 코디네이터는 실제 저장 중 잠금을 잡는다. 예를 들어 TransferMarketApplicationLogic:ReconcileReleaseOutbox는 Begin 이후 공유 저장 작업에서 yield할 수 있다. 다른 RPC가 그 사이 성공한 뒤 첫 작업이 오래된 snapshot으로 Rollback하면 문제가 없는지 확인해야 한다.

- 같은 계정의 서로 다른 경제 요청, 경제 요청+조회 부작용, 결제+일반 구매, outbox 복구+정산을 겹쳐 실행한다.
- yield 뒤 owner 유효성과 데이터 버전을 다시 확인하는 위치를 점검한다.
- 필요 시 계정 단위 변경 작업의 획득·해제 보장과 버전 확인을 추가한다. 대기 큐에는 길이·시간 상한을 둔다.
- BatchSetAndWait 경로는 일부 키 성공이 가능한 별도 계약이다. 부분 성공 후 메모리 Rollback과 재로드 결과를 비교한다.
- 같은 계정의 이전 Room 종료와 새 Room 시작이 겹치는지 플랫폼 보장을 확인한다. Room 내 처리 중 플래그가 전역 세션 잠금이라는 가정은 하지 않는다.
- 공유 저장소 최초 생성 시 두 Room이 함께 생성하는 경우도 검증한다. 단순 Get→Set을 조건부 초기화로 가정하지 않는다.

현재 구조에 경합 가능 구간은 확인했지만, 실제 메모리 덮어쓰기나 다중 접속 복제를 재현하지 않았다.

### V2. 비공개 데이터·ID 수명·운영 대응

- 클라이언트 응답은 화면별 허용 필드 계약으로 검증한다. 현재 탐험 필터가 다른 응답에도 모두 적용된다고 가정하지 않는다.
- 개인 응답의 대상 사용자, 다른 계정의 replay/run/mail/character ID 접근, 다른 연맹의 내부 정보, 종료 전 상대 전략 노출을 확인한다.
- TargetUserSync는 필요한 PlayerEntity Component에만 사용한다. 비공개 데이터를 모든 클라이언트에 보낸 뒤 UI에서 숨기는 방식을 방어로 취급하지 않는다.
- 중복 기록 정리 이후 동일 작업을 다시 보낼 수 있는지 도메인별로 검사한다. 일반 appliedOps의 제한된 기록과 영구 결제 영수증을 혼동하지 않는다.
- 명령·채팅·이름의 길이/제어 문자·표시 규칙을 검증한다. MSW 텍스트를 브라우저 HTML/XSS와 동일하게 단정하지 않는다.
- 로그에는 거절 원인·작업 종류·상관 ID·크기·집계 수치를 남긴다. 원본 payload·민감 저장 내용의 상시 출력은 피한다.
- 거래소 입찰, 유료 지급, 운영자 명령은 서버 기능별 차단과 미완료 작업 조회·복구 수단을 갖춘다. 캐시 장애 시 긴급 차단이 어떻게 적용되는지도 검증한다.
- Testing 코드가 있다는 이유만으로 취약점으로 판정하지 않는다. 실제 원격 진입 가능 여부와 출시 환경 허용 검사를 확인한다.

## 7. 구현 순서와 검증 산출물

| 순서 | 범위 | 구현 시 산출물 | 완료 판단 |
| --- | --- | --- | --- |
| 1 | S1 거래소 | 거래 fingerprint·차감/확정/환불 기록·미완료 복구·관련 회귀 검증 | 재사용·재접속·응답 유실에도 경제 불변식 유지 |
| 2 | S2·S3·S7 공통 요청 경계 | RPC 정책 목록, 누락 검사, 입력 스키마, 준비 상태 검사 | 전 진입점의 정책 적용과 비정상 입력 거절 |
| 3 | S4 월드 설정 | Maker 설정 변경 및 출시 설정 검사 | 권한 차단과 정상 기능 호환성 |
| 4 | S5·S6 운영자·결제 | 엄격한 권한 읽기, 과거 구매 이행 경로, 기존 감사 도구의 행동 검증 보강 | 권한 회수·판매 종료 후 재전달 시나리오 통과 |
| 5 | V1·V2 및 전체 회귀 | 동시성·장애·정보 노출 검증 기록과 운영 복구 절차 | 미해결 출시 차단 항목 없음 |

설정과 서버 경계 작업은 거래소 설계를 기다리지 않고 시작할 수 있지만, 실제 변경 권한이 주어지기 전에는 이 문서의 계획으로만 둔다. 소요 일수는 Maker 부하·장애 재현 여건을 확인하기 전 단정하지 않는다.

코드나 데이터 구조를 실제로 변경할 때는 GameDesignDocument, Architecture_Guide, StateMachine_Matrix 및 해당 GDD 부록·데이터 편집 안내의 관련 서술도 같은 작업에서 갱신한다. 이번에는 구현 변경이 없어 기존 기획문서의 수정 영향은 없다.

### 핵심 부정·경합 테스트

| 테스트 | 기대 결과 |
| --- | --- |
| 동일 입찰 ID + 동일 내용 재전송 | 결과 재사용, 추가 차감·추가 환불 없음 |
| 동일 입찰 ID + 다른 매물/금액/요청자 | 명확한 충돌, 경제 상태 변경 없음 |
| 입찰 실패·환불 후 동일 ID 재전송 | 무료 입찰에 재사용 불가 |
| 차감 후 종료, 공유 저장 완료 후 응답 유실 | 재접속 복구로 확정 또는 단 한 번의 정당한 환불 |
| 두 계정이 같은 매물에 동시 입찰 | 승자·환불·잔액 합계의 일관성 |
| 누락 6개를 포함한 진입점 연속 호출 | 정책에 따른 제한, 다른 사용자의 정상 기능 보존 |
| 제한 등록 실패·새 Room·재접속 | 보호 미설정 상태의 요청 실행 없음 |
| JSON 깨짐·과대 입력·배열 아닌 값·깊은 구조 | 상태 변경 전 제한된 비용으로 거절 |
| 숙련석 음수·소수·문자열·거대한 수·중복 슬롯 | 재화·숙련도 변경 없이 거절 |
| nil/삭제 bridge·다른 플레이어 bridge | 인증/입력 오류, 비정상 참조로 응답하지 않음 |
| LoadComplete=true, LoadSucceeded=false | 보호 작업 거절, 기본 데이터로 정상 성공 응답하지 않음 |
| 운영자 권한 회수 후 조회 실패 | 과거 캐시로 권한 재승인하지 않음 |
| 동일 결제 영수증 반복·동시 처리 | 영구 영수증 기준 정확히 한 번 지급 |
| 판매 종료 후 미완료 결제 재전달 | 구매 이행 정의에 따라 처리, 중복 지급 없음 |
| 결제 저장 결과 불명 | 후속 경제 작업 차단·확인·복구 |
| 두 변경 요청의 yield 교차·한쪽 저장 실패 | 성공한 다른 작업을 오래된 Rollback으로 덮어쓰지 않음 |
| 개인 데이터와 타인 ID 조회 | 소유권·허용 정보 범위 밖의 데이터 미노출 |
| 영수증/중복 기록 보관 상한 도달 후 재전송 | 만료된 기록으로 보상·차감을 부당하게 재실행하지 않음 |

특수 숫자나 무효 참조는 플랫폼이 전송 단계에서 거절하는 경우도 기록한다. 서버 도메인 함수를 직접 호출하는 단위 검증과 **클라이언트 RPC 경계를 실제로 통과하는 검증**을 구분한다. 서버 측 직접 호출만으로 senderUserId 인증이 검증됐다고 보고하지 않는다.

### MSW 구현 후 검증 절차

1. 필요한 정적 검사와 기존 관련 회귀 도구를 실행한다. 새 보안 검사는 기존 audit_release에 연결한다. 기존 도구가 통과한다는 것과 이번 보안 시나리오가 검증됐다는 것은 다르다.
2. Maker MCP의 refresh → build 로그 확인 → play → normal 로그 확인 → stop으로 빌드·런타임 증거를 남긴다.
3. 오류 입력·다중 계정·재접속·저장 실패를 통제된 검증 환경에서 실행하고, 재접속 후 저장된 잔액·영수증·거래 상태까지 확인한다.
4. UI 검증이 필요하면 [프로젝트 UI 검증 규정](../../../Docs/Operations/Runtime_UI_Verification.md)에 따라 Navigate 경로로 진입한다. execute_script의 ok만 성공 근거로 삼지 않고 매 호출 뒤 normal 로그를 확인한다.
5. 출시 전 별도 환경에서 확인해야 하는 결제/PublishedPlay 동작은 Maker만으로 검증 완료 처리하지 않는다. 실제 과금이나 운영 데이터 변경을 동반하는 검증은 그 작업의 범위를 별도로 확정한다.

이번 조사에서 기존 audit_release나 Maker Play를 실행해 통과했다고 보고하지 않는다. 현재 audit_release는 Component RPC를 잔여 wrapper로 탐지하는 규칙도 가지고 있어, RequestPlacement의 현재 UI 사용과 향후 처리 방침을 함께 맞춰야 한다.

## 8. 출시 판단 체크리스트

- [ ] S1의 거래소 재사용·환불·결과 불명 시나리오가 통과했다.
- [ ] 127개 현재 진입점과 향후 변경된 진입점의 요청 제한·인증 정책이 전부 대조됐다.
- [ ] 외부 입력 상한과 타입 검증이 상태 변경 전에 적용된다.
- [ ] WorldConfig 세 설정과 예외 동작을 검증했다.
- [ ] 회수된 운영자 권한이 캐시 장애로 살아나지 않는다.
- [ ] 판매 종료 이후에도 성립한 구매를 정확히 한 번 이행한다.
- [ ] 로드 실패·보안 초기화 실패·저장 결과 불명 상태에서 보호 기능이 차단된다.
- [ ] 두 계정·두 Room·재접속·부분 저장 실패의 경제 무결성을 확인했다.
- [ ] 응답 개인정보·내부 상태와 운영 복구 경로를 검증했다.
- [ ] 정적 검사 결과와 Maker·출시 환경 검증 결과를 구분해 기록했다.

미체크는 계획 단계라는 뜻이다. 현재 게임이 이 검증을 통과했다는 의미가 아니다.

## 부록 A. 조사한 Server RPC 목록

아래는 소스 선언에서 추출한 목록이다. 행 번호는 @ExecSpace 선언 위치이며, '정책 있음'은 CSV 이름 대조 결과다. 실제 RateLimitService 등록 성공 또는 각 함수의 전체 보안 보증을 뜻하지 않는다.

| Server RPC | 파일·선언 행 | senderUserId 사용 | 정책 행 |
| --- | --- | --- | --- |
| RequestCreateAlliance | [GameRequestBridgeAllianceLogic.mlua:10](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestDonateAlliance | [GameRequestBridgeAllianceLogic.mlua:19](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestGetAlliance | [GameRequestBridgeAllianceLogic.mlua:28](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestGetAllianceSocial | [GameRequestBridgeAllianceLogic.mlua:37](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestSendAllianceChat | [GameRequestBridgeAllianceLogic.mlua:46](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestSetAllianceNotice | [GameRequestBridgeAllianceLogic.mlua:55](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestUnlockSelectAllianceIdentity | [GameRequestBridgeAllianceLogic.mlua:64](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestJoinAlliance | [GameRequestBridgeAllianceLogic.mlua:74](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestLeaveAlliance | [GameRequestBridgeAllianceLogic.mlua:84](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestTransferAllianceOwnership | [GameRequestBridgeAllianceLogic.mlua:94](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestAttendAlliance | [GameRequestBridgeAllianceLogic.mlua:104](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestCompleteAllianceMission | [GameRequestBridgeAllianceLogic.mlua:114](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestPurchaseAllianceShop | [GameRequestBridgeAllianceLogic.mlua:125](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestDispatchAllianceWar | [GameRequestBridgeAllianceLogic.mlua:136](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestClaimAllianceWar | [GameRequestBridgeAllianceLogic.mlua:146](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAllianceLogic.mlua) | 확인 | 있음 |
| RequestSetAudioSettings | [GameRequestBridgeAudioLogic.mlua:4](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeAudioLogic.mlua) | 확인 | 있음 |
| RequestSetSquad | [GameRequestBridgeCharacterLogic.mlua:10](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestSetSpecialFormation | [GameRequestBridgeCharacterLogic.mlua:19](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestEquipItem | [GameRequestBridgeCharacterLogic.mlua:29](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestSwapEquipment | [GameRequestBridgeCharacterLogic.mlua:38](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestUnequipItem | [GameRequestBridgeCharacterLogic.mlua:47](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestSetGrowthPolicy | [GameRequestBridgeCharacterLogic.mlua:56](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestSetCustomGrowthPolicy | [GameRequestBridgeCharacterLogic.mlua:65](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestResolveLevelUp | [GameRequestBridgeCharacterLogic.mlua:74](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestResolveLevelUpWithBooster | [GameRequestBridgeCharacterLogic.mlua:82](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestResolveSkillChoice | [GameRequestBridgeCharacterLogic.mlua:91](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestRejectSkillChoice | [GameRequestBridgeCharacterLogic.mlua:100](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestUseSkillStone | [GameRequestBridgeCharacterLogic.mlua:109](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestUseMasteryStones | [GameRequestBridgeCharacterLogic.mlua:118](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | **누락** |
| RequestExchangeSkillFragments | [GameRequestBridgeCharacterLogic.mlua:127](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestApplyChaosEngraving | [GameRequestBridgeCharacterLogic.mlua:136](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestApplyTargetedEngraving | [GameRequestBridgeCharacterLogic.mlua:145](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestApplyEngravingRefine | [GameRequestBridgeCharacterLogic.mlua:154](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestPrepareChaosEngraving | [GameRequestBridgeCharacterLogic.mlua:163](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestResolveChaosEngraving | [GameRequestBridgeCharacterLogic.mlua:172](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestApplyMagicEngraving | [GameRequestBridgeCharacterLogic.mlua:181](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestUseAwakeningStone | [GameRequestBridgeCharacterLogic.mlua:190](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestUseInjuryRemedy | [GameRequestBridgeCharacterLogic.mlua:199](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestDismantleEquipment | [GameRequestBridgeCharacterLogic.mlua:208](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestCharacterMetaSnapshot | [GameRequestBridgeCharacterLogic.mlua:217](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestCharacterMetaRename | [GameRequestBridgeCharacterLogic.mlua:225](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestCharacterMetaCustomize | [GameRequestBridgeCharacterLogic.mlua:233](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestCharacterMetaCustomizeParts | [GameRequestBridgeCharacterLogic.mlua:242](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | **누락** |
| RequestCharacterAppearancePreview | [GameRequestBridgeCharacterLogic.mlua:253](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | **누락** |
| RequestCharacterAppearancePartsPreview | [GameRequestBridgeCharacterLogic.mlua:266](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | **누락** |
| RequestCharacterMetaInteract | [GameRequestBridgeCharacterLogic.mlua:279](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestCharacterMetaPersonality | [GameRequestBridgeCharacterLogic.mlua:287](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestCharacterMetaInstructorTendency | [GameRequestBridgeCharacterLogic.mlua:295](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestCharacterMetaInstantScout | [GameRequestBridgeCharacterLogic.mlua:303](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeCharacterLogic.mlua) | 확인 | 있음 |
| RequestPlacement | [GameRequestBridgeComponent.mlua:6](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeComponent.mlua) | 확인 | **누락** |
| RequestSetDisplaySettings | [GameRequestBridgeDisplayLogic.mlua:4](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeDisplayLogic.mlua) | 확인 | 있음 |
| RequestQueryEndgame | [GameRequestBridgeEndgameLogic.mlua:10](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeEndgameLogic.mlua) | 확인 | 있음 |
| RequestPublishPublicSnapshot | [GameRequestBridgeEndgameLogic.mlua:19](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeEndgameLogic.mlua) | 확인 | 있음 |
| RequestStartRun | [GameRequestBridgeExplorationLogic.mlua:17](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestChooseNode | [GameRequestBridgeExplorationLogic.mlua:39](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestManualCommand | [GameRequestBridgeExplorationLogic.mlua:53](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestClaimResult | [GameRequestBridgeExplorationLogic.mlua:75](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestStartAutoExploration | [GameRequestBridgeExplorationLogic.mlua:104](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestStartPracticeAutoExploration | [GameRequestBridgeExplorationLogic.mlua:123](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestGetAutoExploration | [GameRequestBridgeExplorationLogic.mlua:142](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestClaimAutoExploration | [GameRequestBridgeExplorationLogic.mlua:150](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestCancelAutoExploration | [GameRequestBridgeExplorationLogic.mlua:189](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestAcknowledgeAutoExploration | [GameRequestBridgeExplorationLogic.mlua:198](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestAccelerateAutoExploration | [GameRequestBridgeExplorationLogic.mlua:207](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestGetRunHistory | [GameRequestBridgeExplorationLogic.mlua:216](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestGetManualRunDetail | [GameRequestBridgeExplorationLogic.mlua:239](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestGetManualReplay | [GameRequestBridgeExplorationLogic.mlua:265](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeExplorationLogic.mlua) | 확인 | 있음 |
| RequestGetLifecycle | [GameRequestBridgeFacilityLogic.mlua:10](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestSetScoutPreference | [GameRequestBridgeFacilityLogic.mlua:18](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestStartLifecycleJob | [GameRequestBridgeFacilityLogic.mlua:26](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestClaimLifecycleJob | [GameRequestBridgeFacilityLogic.mlua:34](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestUpgradeLifecycleFacility | [GameRequestBridgeFacilityLogic.mlua:42](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestCancelLifecycleJob | [GameRequestBridgeFacilityLogic.mlua:50](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestAssignLifecycleInstructor | [GameRequestBridgeFacilityLogic.mlua:58](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestUnassignLifecycleInstructor | [GameRequestBridgeFacilityLogic.mlua:66](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestAcceleratePromotionJob | [GameRequestBridgeFacilityLogic.mlua:74](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestStartRetirement | [GameRequestBridgeFacilityLogic.mlua:82](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestStartRetirementWithReward | [GameRequestBridgeFacilityLogic.mlua:90](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFacilityLogic.mlua) | 확인 | 있음 |
| RequestGetLiveOps | [GameRequestBridgeFeatureLogic.mlua:10](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestGetPriority2Features | [GameRequestBridgeFeatureLogic.mlua:17](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestGetObjectives | [GameRequestBridgeFeatureLogic.mlua:23](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestClaimObjective | [GameRequestBridgeFeatureLogic.mlua:30](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestClaimAllObjectives | [GameRequestBridgeFeatureLogic.mlua:37](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestGetGeneralMail | [GameRequestBridgeFeatureLogic.mlua:43](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestReadGeneralMail | [GameRequestBridgeFeatureLogic.mlua:50](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestClaimGeneralMail | [GameRequestBridgeFeatureLogic.mlua:57](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestClaimAllGeneralMail | [GameRequestBridgeFeatureLogic.mlua:64](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestStartDialog | [GameRequestBridgeFeatureLogic.mlua:70](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestAdvanceDialog | [GameRequestBridgeFeatureLogic.mlua:77](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestCancelDialog | [GameRequestBridgeFeatureLogic.mlua:84](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestExecuteOperatorCommand | [GameRequestBridgeFeatureLogic.mlua:91](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestGetOperatorCommands | [GameRequestBridgeFeatureLogic.mlua:98](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestGetOperatorCandidates | [GameRequestBridgeFeatureLogic.mlua:105](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestAcceptQuest | [GameRequestBridgeFeatureLogic.mlua:111](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestAbandonQuest | [GameRequestBridgeFeatureLogic.mlua:116](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestTrackQuest | [GameRequestBridgeFeatureLogic.mlua:121](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua) | 확인 | 있음 |
| RequestGetLeague | [GameRequestBridgeLeagueLogic.mlua:10](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeLeagueLogic.mlua) | 확인 | 있음 |
| RequestGetLeagueEntry | [GameRequestBridgeLeagueLogic.mlua:19](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeLeagueLogic.mlua) | 확인 | 있음 |
| RequestRechargeLeagueTicket | [GameRequestBridgeLeagueLogic.mlua:28](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeLeagueLogic.mlua) | 확인 | 있음 |
| RequestAcknowledgeLeagueSettlement | [GameRequestBridgeLeagueLogic.mlua:38](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeLeagueLogic.mlua) | 확인 | 있음 |
| RequestStartLeagueMatch | [GameRequestBridgeLeagueLogic.mlua:49](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeLeagueLogic.mlua) | 확인 | 있음 |
| RequestGetMarketReleaseQuote | [GameRequestBridgeMarketLogic.mlua:10](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeMarketLogic.mlua) | 확인 | 있음 |
| RequestReleaseCharacter | [GameRequestBridgeMarketLogic.mlua:18](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeMarketLogic.mlua) | 확인 | 있음 |
| RequestQueryTransferMarket | [GameRequestBridgeMarketLogic.mlua:30](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeMarketLogic.mlua) | 확인 | 있음 |
| RequestPlaceTransferBid | [GameRequestBridgeMarketLogic.mlua:38](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeMarketLogic.mlua) | 확인 | 있음 |
| RequestGetMarketMailbox | [GameRequestBridgeMarketLogic.mlua:47](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeMarketLogic.mlua) | 확인 | 있음 |
| RequestReadMarketMail | [GameRequestBridgeMarketLogic.mlua:62](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeMarketLogic.mlua) | 확인 | 있음 |
| RequestSummary | [GameRequestBridgeNotificationLogic.mlua:3](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeNotificationLogic.mlua) | 확인 | 있음 |
| RequestGetExpeditionProfile | [GameRequestBridgeProfileLogic.mlua:10](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeProfileLogic.mlua) | 확인 | 있음 |
| RequestSetExpeditionProfile | [GameRequestBridgeProfileLogic.mlua:20](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeProfileLogic.mlua) | 확인 | 있음 |
| RequestGetConvenience | [GameRequestBridgeSeasonLogic.mlua:10](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestGetShop | [GameRequestBridgeSeasonLogic.mlua:18](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestPurchaseShopProduct | [GameRequestBridgeSeasonLogic.mlua:26](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestClaimFirstEscapeReward | [GameRequestBridgeSeasonLogic.mlua:35](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestSetHomeCosmetic | [GameRequestBridgeSeasonLogic.mlua:52](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestGetSeason | [GameRequestBridgeSeasonLogic.mlua:60](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestPurchaseSeasonCosmetic | [GameRequestBridgeSeasonLogic.mlua:68](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestRegisterSeason | [GameRequestBridgeSeasonLogic.mlua:77](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestRegisterChampionsRoster | [GameRequestBridgeSeasonLogic.mlua:88](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestJoinChampionsQueue | [GameRequestBridgeSeasonLogic.mlua:104](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestSubmitChampionsRound | [GameRequestBridgeSeasonLogic.mlua:112](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestLeaveChampionsQueue | [GameRequestBridgeSeasonLogic.mlua:120](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSeasonLogic.mlua) | 확인 | 있음 |
| RequestLoad | [GameRequestBridgeSessionLogic.mlua:14](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSessionLogic.mlua) | 확인 | 있음 |
| RequestScreenData | [GameRequestBridgeSessionLogic.mlua:44](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSessionLogic.mlua) | 확인 | **누락** |
| RequestGrantStarterBundle | [GameRequestBridgeTutorialLogic.mlua:3](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeTutorialLogic.mlua) | 확인 | 있음 |
| RequestPersist | [GameRequestBridgeTutorialLogic.mlua:13](../../../RootDesk/MyDesk/Shared/Networking/GameRequestBridgeTutorialLogic.mlua) | 확인 | 있음 |

## 부록 B. 최종 대조 기록

계획서의 로컬 링크를 확인했다. 조사 시작 후 PaidCrystalLedgerLogic의 영수증 검증 조건이 보강되고 PaidCrystalReceiptStorageLogic이 Season/Integration에서 Shared/Persistence로 이동한 작업 트리 변경을 발견해 새 내용을 다시 읽었다. 이동한 [영수증 저장 경계](../../../RootDesk/MyDesk/Shared/Persistence/PaidCrystalReceiptStorageLogic.mlua)는 같은 읽기 계약을 유지하며, 판매 상태 검사에 관한 S6의 결론에는 영향이 없다. RPC 수와 6개 정책 누락에도 변화가 없었다. 이 조사에서 게임 소스·설정·데이터 파일을 편집한 작업은 없다.

출시 직전에는 최종 배포 후보 버전으로 진입점 목록과 모든 근거를 다시 대조한다.
