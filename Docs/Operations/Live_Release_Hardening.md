# 라이브 출시 보호 작업

기준: feature/ui4, 2026-09-20. 다른 작업의 변경을 보존한다. 게시 환경 검증 결과를 로컬 테스트로 대신하지 않는다.

- [x] 운영 플래그 독립 갱신, 실패 시 차단, 신규 업무 차단과 정산 구분
- [x] 기존 계정 도메인 누락 및 중첩 미래 스키마 보호
- [x] 게임 업무 중 중복 저장·불확실한 저장 결과 보호 구현·호스트 회귀
- [x] 자체 계정 세션 관리 제거 및 [MSW 책임 경계](MSW_Responsibility_Boundary.md) 확정. 플랫폼 내부 장애 재현은 프로젝트 출시 필수 게이트가 아니다.
- [x] 마이그레이션 전 원본 보관 및 참조 데이터 포함 복구 절차
- [x] 저장 형식 호환·롤백 회귀와 출시 기준 문서
- [x] 숙련도 데이터 행 순서 독립 검증
- [x] 관련 호스트 회귀, Maker 빌드·실행 검증 및 관련 문서 갱신(전체 release audit와 게시 게이트는 아래 별도 기록)

기본 스탯 엔진 전면 개편, 기존 장비 능력치 일괄 변경, 진행 중 탐험의 게임 규칙 동결은 이번 결함 수정에 포함하지 않는다. 별도 기획 결정이 필요하다.

## 운영 플래그

`OperationalFlagLogic`는 `DE_OPERATIONAL_FLAGS_V1` 별칭의 실제 저장소에 `operational-flags:state:v1` 문서를 사용한다. 문서에 schemaVersion/revision/values를 함께 저장한다. 기존 개별 키 override는 문서 최초 생성 때 보존한다. 운영 변경 성공 후 `LiveOpsRevisionChangedEvent(PolicyKey=OPERATIONAL_FLAGS)`로 무효화 힌트를 보내고, 모든 서버가 30초마다 독립 재조회한다. 알림은 값을 직접 적용하지 않는다.

오류·손상·LAST_KNOWN_GOOD 응답은 신규 허용의 근거로 쓰지 않는다. 재조회 실패 시 Values를 비우고 차단하며, 마지막 정상 조회로부터 60초가 지나도 차단한다. 저장소·스케줄러가 정상일 때의 30초 재조회 주기이지 네트워크 장애 중 30초 전파 보장은 아니다. 클라이언트 스냅샷도 같은 판정을 사용한다.

| 스위치 | 차단 대상 | 계속 허용하는 경계 |
|---|---|---|
| MARKET_NEW_WORK_ENABLED | 신규 방출·입찰 | 이미 성립한 거래의 복구·시장 우편 |
| SHOP_NEW_PURCHASES_ENABLED | 게임 상점 신규 구매 요청 | 네이티브 결제 전달·기존 영수증 재처리 |
| EQUIPMENT_MUTATIONS_ENABLED | 신규 각인 준비·강화·계승·분해·차원 파편 교환 | 이미 준비된 혼돈 각인 확정 |
| REWARD_CLAIMS_ENABLED | 목표·일반 우편·무료 시작 보상 신규 수령 | 탐험·시설 정산 및 이미 구매한 시작 장비 권리 수령 |

`OperationalRequestApplicationLogic`가 서버 큐의 실제 RPC 이름으로 인증된 변경 요청에 적용한다. UI 표시만 차단하는 방식이 아니다. 이 표는 모든 게임 기능을 한꺼번에 차단하는 전역 스위치를 뜻하지 않는다.

네이티브 `UpdateAndWait`는 없는 키를 생성하지 않는다(Maker에서 1000002 확인). 최초 문서 생성은 `DE_LIVEOPS_INIT_V1`의 `operational-flags` 원자 증가 결과 1을 받은 단일 초기화자만 `SetOnce`로 수행한다. 무조건 Set 재시도를 하지 않는다. 이후에는 CAS만 사용한다. 초기화 결과 불확실·seed만 존재하는 경우 자동으로 seed를 지우지 않는다. 이전 초기화 작업 종료를 확인한 점검 상태에서 문서 유무와 legacy override를 대조해 복구한다. 구형 per-key writer와 새 문서 writer를 혼합 운영하지 않는다.

## 계정 로드와 저장 세션

현재 출시 기준은 등록된 13개 도메인이 모두 존재하는 계정이다. 표식 없는 완전한 개발 계정은 그대로 읽는다. 기존 계정에서 하나라도 누락됐으면 `ACCOUNT_DOMAIN_MISSING_RECOVERY_REQUIRED`로 저장을 차단한다. 부분 계정에서 Inventory·PendingJobs·우편을 기본값으로 만드는 추정 마이그레이션은 허용하지 않는다. 새 도메인을 도입할 때는 지원할 과거 계정 형식과 필수 키 집합을 명시한 변환을 별도로 작성한다. 전체 계정 저장소가 외부에서 삭제된 상황까지 복구/식별하는 기능은 아니다.

Resources는 변환 시작 전에 알려진 중첩 객체의 미래 schemaVersion을 거부한다. audioSettings/displaySettings가 존재하지만 손상된 경우에도 기본 객체로 바꾸지 않는다. 아예 없는 구형 설정에만 기본값을 추가한다. 저장 스키마, codecId, 콘텐츠 규칙 버전은 서로 다른 계약이다.

접속·재접속 소유권과 엔티티 수명은 MSW에 맡긴다. 자체 SessionToken/SessionOwned, 소유권 확보·해제, 세션 충돌 재시도는 제거했다. `PersistenceSessionOwnershipLogic`는 실행 코드 없는 호환용 빈 타입이다. 과거 잠금과 계정 seed는 읽기·쓰기·삭제하지 않는다. 같은 컴포넌트의 중복 로드는 기존 IsLoading으로 방지한다.

퇴장 저장은 `PlayerBootstrapLogic.OnUserLeave` → `FlushOnLeave`의 동기 호출 경계를 유지한다. `OnEndPlay`나 분리된 비동기 콜백으로 저장을 넘기지 않는다. 근거는 [공식 DataStorage 가이드](https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1073)의 “유저 퇴장 시 UserLeaveEvent Handler에서 Data 저장하기” 절이다. 정상 재접속 이전 저장 완료에 관한 이 문서를 임의의 서버 강제 종료·네트워크 분할까지 실증한 것으로 확대하지 않는다.

현재 계정 다중 키 저장은 조건부 CAS transaction이 아니다. 별도의 분산 lease/fencing을 추가하지 않으며, 임의의 다른 인스턴스가 온라인 계정을 직접 덮는 운영 도구도 허용하지 않는다. 불확실한 저장은 현재 엔티티의 gate를 닫고 새 접속은 저장소를 처음부터 읽는다. 손상된 데이터는 복구 필요로 거부한다. 시장·우편·공용 플래그의 게임 데이터 경합 방어는 유지한다.

## 저장 장애 확인과 접속 안내 (2026-10-12)

2026-10-16 신규 계정 접속 회귀: Maker의 새 가상 프로필에서 `ACCOUNT_DOMAIN_STORED_INVALID`와 bootstrap 저장 0회를 재현했다. `a2966718`(2026-10-07 16:59 KST)이 추가한 반환 행 검증이 네이티브 성공 조회의 `Value=nil`·`KeyInfo.Version="*0"` 부재 응답까지 손상으로 거부했다. 실제 저장된 빈 문자열은 `Value=""`로 돌아오는 대조도 확인했다. 이 부재 조합만 허용하며 손상 값·부분 계정·미지원 형식과 불완전 ACK의 차단을 유지한다. 저장 키/스키마/영수증 변경이나 운영 DB 초기화는 없다. 부재/손상 2건, bootstrap 18건, 저장 묶음 수명 6건의 호스트 회귀가 통과했고 Maker에서 신규 13도메인의 10물리 키 저장·로그인, 같은 프로필 재접속, 기존 계정 준비 상태, 저장된 빈 값의 차단을 확인했다. 공개 서비스 오류 번호 `e6a76760f5e8441a8f7907b5638ff0ac`는 수집 DB에서 찾지 못했으므로 그 사건과의 직접 연결은 미확정이다.

동일 조사에서 공개 문의 2건은 외부 `support.sqlite` 보관을 확인했으나 Discord 수신은 확인되지 않았다. 호스트에 등록된 문의 웹훅의 읽기 검사는 HTTP 200이었고 공개 MSW 비밀 설정과 같은 값인지 확인하지 않았다. `SupportDiscordStorageLogic.ReportDeliveryIssue`를 추가해 대기 작업의 설정/발송 실패 메타데이터를 기존 수집기에 제한적으로 기록한다. Discord 36건·기존 문의 상태 보존 6건 및 재발견 시나리오를 통과했으며, Maker의 미설정 진단은 native 전송 ACK와 외부 SQLite의 동일 사건 기록으로 확인했다. 문의 본문·웹훅·응답 원문은 진단에 포함하지 않는다. 공개 Discord 미수신의 확정 원인과 실제 수신은 새 배포 후 해당 진단으로 확인해야 한다. 관련 계약은 [문의 운영 문서](Support_Inquiries.md)를 따른다.

2026-10-15 접속 장애/Discord 후속 리뷰: 보조 진단 조회 예외와 기본 알림 분리, 종료된 실행의 늦은 응답 차단, 저장 실패를 포함한 TERMINAL 안내, UTF-8 문자 경계 보존, 전송 예외 후 최종 실패 기록을 보완했다. 추가 재검토에서 연속 실패 유입이 먼저 접수한 사건을 계속 뒤로 미루는 문제와 일시 설정 읽기 실패를 300초 비활성 캐시로 취급하는 지연을 재현·수정했다. 실패끼리는 FIFO로 처리하고 기존 2초 재시도 예약을 유지하며 진행 표본보다 우선한다. 설정 조회 실패는 현재 정책상 10초부터 최대 300초로 재확인 간격을 늘리고 1000005는 최소 60초를 기다린다. stale 설정은 사용하지 않으며 확정 부재/비활성/환경 불일치는 기존 캐시를 유지한다. 사건 32건·Discord 32건·기존 문의 상태 보존 6건(총 70건) 및 문의 재발견 시나리오가 통과했다. 구형/현행 bootstrap 18건은 이전 리뷰에서 통과했고 이번에는 저장 형식이나 로그인 동작을 수정하지 않았다. Maker 빌드 Error/Warning 0·런타임 Error 0에서 제어된 메모리 대기 상태의 3건 FIFO와 실제 수집기 ACK 순서를 확인했다. 설정 미등록의 비활성 캐시도 확인했으며 일시 조회 실패/크레딧 부족은 호스트 포트에서 주입했다. 라이브 DB·저장 스키마 변경과 공개 배포는 수행하지 않았다. 실제 Discord 수신은 Maker 웹훅 미설정으로 미확인이다. 범위는 최근 PersistenceIncidentLogic·PlayerDBManagerComponent·SupportDiscordStorageLogic 변경과 인접 경로이며 제보된 신규 넥슨 계정 장애 원인의 재현을 뜻하지 않는다.

2026-10-15 문의 채널 접속 장애 알림: 같은 `SupportDiscordStorageLogic`의 비밀 웹훅을 재사용하며 정상 퇴장과 일반 운영 추방은 제외한다. 알림은 계정/문의 저장 형식을 변경하지 않는 별도 메모리 대기열이고, 기존 사건 수집은 그대로 독립 전송한다. 호스트 회귀는 Discord 전송 21건·사건 수집 26건·기존 문의 상태 보존 6건과 문의 재발견 시나리오를 통과했다. Maker에서 네이티브 연결 종료 주입 → 한국어 요약/전체 사건 ID 투영 → 중복 2회 재입력 후 대기열 1건 유지 및 기존 HTTPS 수집기 ACK를 확인했다. Maker의 문의 웹훅 config가 없으므로 실제 Discord 수신은 미확인이다. 게시 환경의 기존 문의 설정을 사용하며 공개 배포는 수행하지 않았다. 상세 조건은 [LiveOps 알림 계약](LiveOps_Console.md#문의-discord-직접-전송-2026-09-21)을 따른다.

2026-10-15 자동 접속 장애 보고 보완: incident 회귀 23건과 bootstrap 로드·실패 보호 회귀 18건을 통과했다. Maker에서 실제 네이티브 UserDisconnectEvent·WorldError UserKickEvent와 계정 엔티티 없는 초기 장애를 주입했고, 기존 HTTPS 수집기의 정확한 sampleId ACK(`route=COLLECTOR`) 3건 및 정상 계정의 읽기 전용 단계 진단 ACK 1건을 확인했다. 실제 유저를 추방하거나 게임 계정에 장애를 주입하지 않았다. 공개 배포 및 제보된 신규 넥슨 계정의 실패 원인 재현은 아직 수행하지 않았다.

발생 기록: 운영자 초기화의 백업 후 재접속/튜토리얼 진행을 거쳤고, 수집기에는 `PERSIST_SETTLEMENT_ACK COMMITTED` 직후 `TUTORIAL_PROGRESS`의 `TransactSetByInfoAndWait=1000001`, `ATOMIC_COMMIT_UNCERTAIN`이 남았다. 결산 저장 미완료나 백업 손상을 원인으로 확정하지 않는다. 반복 접속 실패의 당시 상세 원인은 수집된 기록만으로 확인하지 못했다.

- 정상 저장은 추가 DB 호출 없이 기존 ACK로 끝낸다. InternalError/TimedOut/불완전 ACK만 기존 `WriteInProgress` 안에서 제출 물리 키와 동일 opsjournal을 최대 3회, 각 2초 대기 후 BatchGet으로 대조한다. 모든 값과 표식이 같아야 성공이다.
- `TUTORIAL_PROGRESS`·`TUTORIAL_INTRO_CARD`의 InternalError에서 모든 값이 마지막 확정 원문 그대로이고 표식이 없을 때에만 동일 문자열·동일 저널을 최대 2회 재전송한다. timeout·예외·충돌·기준 원문 부재에는 재쓰기하지 않는다. 보상/결제/초기화 업무를 재실행하지 않는다. Closing 뒤 추가 IO/ACK 수용도 중단한다.
- 읽기는 기존 상한 3회·2초 기반 jitter를 유지하되 `1000001/1000004/1000006`만 재시도한다. 크레딧 소진·손상·미지원 형식·bootstrap 쓰기 실패는 재시도하지 않는다. `CATALOG_NOT_READY`는 기존 정책을 유지한다.
- 튜토리얼은 클라이언트의 전송 중 요청 하나와 미전송 최신 진행 하나만 유지한다. 같은 확인 진행은 서버에서 저장 없이 성공으로 처리한다. 타임아웃/실패 재요청은 최대 3회이며 초기화 세대 변경·종료 시 폐기한다.
- 복구 확인 중에는 공용 유지보수 안내로 입력을 막는다. 성공하면 해당 사건 표시만 해제한다. 미확정이면 계정 gate를 닫은 채 사건 ID와 재접속 안내를 표시하고 5초 뒤 MSW로 퇴장한다. 타이머 예약 실패 시 기존 즉시 퇴장으로 보호한다. 운영자 초기화의 별도 표시 점유는 보존한다.
- 사건별 최소 진단은 기존 수집기로 우선 전송하고 실패하면 기존 health sample 저장소에 보관한다. 계정 본문/예외 원문을 전송하지 않는다. 대기열 16개·단계별 최대 3회·재시도 간격 2초의 최선 노력 전송이며, 실패 기록이 선두일 때 최초 시도는 0.01초 타이머로 우선 예약한다. 실패끼리는 접수 순서를 유지하고, 새 기록이 기존 실패의 2초 재시도 예약을 취소하지 않는다. 진행 표본으로 가득 찬 대기열은 전송 중인 표본을 제외한 진행 표본 하나를 비워 실패 기록을 받는다. 취소된 이전 타이머와 HTTP 대기 중 들어온 실패 기록이 현재 ACK 대상을 바꾸지 않도록 보호한다. 화면 안내 호출과 기록은 독립적으로 보호하며, 서버의 UserDisconnectEvent·WorldError 추방도 계정 엔티티가 없어도 이벤트의 프로필/맵 정보로 수집한다. 계정 원문 대신 최초 생성 여부·초기화 단계·준비 상태·빌드·예외 종류와 발생 지점을 기록한다. 게임 런타임 이전 장애와 월드 종료/양쪽 장애에서 전송을 보장하지 않는다. 보관 저장소가 `1000005`를 반환하면 해당 사건은 저장소 재시도 없이 독립 수집기만 재시도한다. 진단 실패 때문에 복구 성공자의 안내가 남지 않도록 표시 해제를 분리한다.

계정 저장 스키마·키·코덱·콘텐츠 ID는 변경하지 않았다. `physicalConfirmed`·사건 ID·클라이언트 대기열은 세션 메모리다. 신규 계정 잠금/lease/강제 인계는 없다. 개인 백업 원문과 일회성 수집 로그는 시스템 임시 폴더에만 보관한다. 이 변경의 호환성 검증 범위는 실제 초기화 전 백업 13개 루트 사본의 코덱 로드→저장→재로드와 원문 보존, 기존 합성 구형/묶음 회귀다. 외부 참조 본문·운영 공유 원장 전체 복구나 게시 장애 재현을 검증한 것으로 확대하지 않는다.

검증 결과:

- 호스트 회귀: `persistence_write_recovery_regression.py` 20건, `persistence_incident_regression.py` 15건, `tutorial_persist_recovery_regression.py` 7건, `account_layout_regression.py` 12건(개인 출시 사본 경로를 명시해 실행), `persistence_architecture_regression.py` 10건, `storage_credit_exhaustion_regression.py` 30건 통과. 기존 bootstrap 18건·로그인 훅 19건·튜토리얼 순서 18건 및 운영자 초기화 스크립트도 통과했다. 5초 퇴장 타이머, 중복 진행의 ALREADY_SAVED, 클라이언트 재시도/초기화 세대 폐기는 호스트의 네이티브 형태 포트로 확인했다.
- Maker `map01`: Refresh 전후 빌드 Error/Warning 0, 실행·Stop까지 Error 0. 기존 시작 성능 경고 `STARTUP_SMOKE_WARN ok=true`는 남는다. `persistence_recovery_server.lua`의 합성 IO 6경로가 통과했고 네이티브 2키 읽기·물리 원문 캐시·13도메인 정상 로그인을 확인했다. 이 장애 주입은 실제 DataStorage를 고장 내거나 계정에 쓰지 않는다.
- `Navigate("OPEN_PRODUCT_HOME", "")` 완료 뒤 실제 서버→클라이언트 RPC의 CHECKING/TERMINAL/DONE을 확인했다. 안내 활성·최상단 순서·사건 ID·네이티브 텍스트 높이(71.37/107.05, 영역 240)·완료 해제를 로그로 검증했다. 테스트 health 사건은 `PERSIST_INCIDENT_DELIVERED route=COLLECTOR`로 ACK를 받았다. 현재 Maker 계정의 완료 튜토리얼 중복은 `STALE_IGNORED unchanged=true`였으며 ALREADY_SAVED 분기의 네이티브 실행으로 주장하지 않는다.
- `architecture_contract_regression.cjs`와 locale 회귀 통과. 추가 번역 행은 실제 카탈로그 검사에서 진단 0이며 HEAD 대비 SCC/상호 의존 관계가 같다. 전체 `audit_release --code-only`는 데이터셋·기존 코드/구조 등의 실패가 남아 통과하지 않았다. 전체 출시 준비 완료 판정과 게시 검증을 대신하지 않으며 이번 작업에서 배포하거나 라이브 DB를 변경하지 않았다.

## 원본 보관과 복구

`PersistenceRecoveryLogic.ReleaseId`는 현재 `launch-safety-20260920`이다. 위험한 변환을 추가하는 다음 릴리스에서는 별도 ID를 지정한다. 같은 ID로 기존 원본을 덮어쓰지 않는다. 자동 저장마다 전체 백업하지 않는다.

로그인 변환이 실제 쓰기를 요구하면, 변환 전 raw 도메인 문자열과 그 도메인이 참조하는 체크포인트·세그먼트·리플레이를 먼저 수집한다. 인라인 LIVE_INLINE_V1 본문도 디코딩하여 내부 참조를 따라간다. 중첩 참조는 재귀적으로 읽고 누락·불일치 시 실패한다. GUID별 `recovery-data:*`에 복사한 모든 문자열을 재조회로 대조한 뒤 `recovery:<ReleaseId>` manifest를 마지막에 발행한다. manifest에는 원본 키→보관 키, 크기, 변경 감지용 fingerprint, 원본 도메인 목록이 있다. fingerprint는 암호학적 서명이 아니다. 부분 실패의 미발행 복사본은 자동 삭제하지 않는다.

보관 graph 한도는 512키/깊이80이며 한도를 넘으면 백업 성공으로 가장하지 않고 마이그레이션을 막는다. legacy owner 복사에서는 sourceStorage에서 참조 원본을 읽는다. 별도 결제 영수증·전역 시장·우편 원장은 계정 스냅샷과 함께 롤백하는 대상이 아니다.

복구 절차:

1. 해당 업무 신규 요청을 차단한다. 계정 writer와 결제/시장/우편 관련 비동기 업무가 끝난 것을 확인한다. 온라인 계정에 원본 JSON을 직접 덮지 않는다.
2. 현재 계정 및 관련 영수증·시장 operation·우편 수령 기록을 별도로 보관한다. 복구하려는 snapshot manifest와 `ReadSnapshot`의 크기·fingerprint·필수 도메인 검증을 통과시킨다.
3. snapshot 이후의 결제·거래·수령·환불을 대조한다. 과거 gold/inventory와 현재 paid receipt만 섞어 넣으면 영수증 때문에 지급이 재실행되지 않아 손실이 날 수 있다. 필요한 보정액·아이템·잠금·정산 상태를 사건별로 산출하고 검토한다. 불명확한 원장을 임의로 완료/삭제하지 않는다.
4. 보정된 후보를 격리된 테스트 계정에서 hydrate·schema·replay 참조·재접속·중복 수령 방지로 검증한다. 보조 데이터는 먼저 복원하고 13개 계정 도메인은 20키 한도 안의 한 transaction으로 반영한다. 기존 영수증과 공유 원장을 과거 값으로 덮지 않는다.
5. transaction의 모든 키 ACK를 확인하고 다시 읽는다. 불확실한 응답은 복구 작업의 쓰기를 중단한 채 재조회한다. 확정된 경우에만 재접속·업무 재개를 진행한다. 인스턴스 로컬 소유권을 오프라인 복구의 전역 잠금으로 사용하지 않는다.

`RehearseInMaker(owner)`는 보관 문자열을 `recovery-test:<GUID>:*`의 격리 키로 복원·재조회한다. 실제 유저 도메인 키를 덮지 않는다. 게시 환경에서는 MAKER_ONLY로 거부한다. 이 리허설은 저장/원문 복원 경계의 검증이며 위 3단계의 실결제·공유 원장 대조를 대신하지 않는다.

자체 세션 확보/해제 경로는 없다. 최초 릴리스 백업은 추가 DB 크레딧을 사용한다. 기존 `LOGIN_WRITE_BUDGET`은 계정 bootstrap/reconcile 본문만 세므로 전체 비용으로 해석하지 않는다. manifest가 생성된 뒤의 비용과 최초 백업 비용을 따로 측정한다. 플래그 문서 최초 생성 전에는 legacy 플래그별 읽기가 추가되고 이후 주기 조회는 문서 한 번이다.

## 호환 배포와 롤백

현재 ActiveRun v4 writer를 임의로 v3로 낮추지 않는다. 크기 경계를 넘는 기존 계정이 있을 수 있다. 지원 롤백 릴리스는 `ACTIVE_RUN_TEXT_KEYS_4`, `RUN_HISTORY_ROWS_1`, replay segments 및 replay body reuse를 모두 읽는 빌드여야 한다. 이번 코드의 새 플래그 문서·중첩 schema 거부 계약도 포함해야 한다. 보호를 모르는 과거 개발 커밋은 지원 롤백 대상이 아니다.

다음 형식 도입 시 reader-only 빌드를 먼저 게시하고, 모든 대상 인스턴스와 롤백 빌드가 새 형식을 읽는지 확인한 후 writer를 켠다. 신규 writer → 저장 → 호환 rollback reader → 실제 계정 재접속의 원문/의미 보존 증거를 릴리스 단위로 남긴다. 첫 공개 릴리스 artifact는 배포 시 확정한다. 이번 수정 커밋은 게시·롤백 실증을 대신하지 않는다.

## 후속 코드 리뷰

백업 자체의 schemaVersion·releaseId·complete, 필수 도메인 및 참조 그래프를 `ReadSnapshot`에서 다시 검증한다. 참조 원본이 보관 목록에 없으면 현재 계정 저장소로 보충하지 않고 실패한다. `LoadAndBootstrap`은 Closing 또는 UnsafeSession 상태에서 재진입하지 않으므로 늦은 재시도 타이머가 종료 중 계정 요청·저장 gate를 다시 열지 못한다. 비활성 운영 플래그도 캐시 값과 무관하게 차단한다. 호스트 안전성 테스트는 매 테스트마다 Lua 환경을 새로 만들어 전역 포트 오염을 방지한다.

계획의 코드 보강과 공개 출시 승인은 구분한다. 게임 기능의 게시 통합 검증과 실제 복구 후보의 hydrate·재접속·경제 원장 대조는 아직 완료되지 않았다. 전체 release audit도 실패 상태지만 개별 항목의 출시 위험을 구분한다. 플랫폼 내부 장애 검증은 프로젝트 필수 게이트에서 제외한다. 따라서 모든 권장 항목을 실환경까지 완료했다는 판정은 하지 않는다.

후속 리뷰의 분리된 커밋 후보는 10개 호스트 스위트 113개 테스트를 통과했다. Maker 재검증은 빌드 오류 0, 13개 도메인 계정 로드 및 31키 격리 복원을 확인했다. [항목별 리뷰·증거](ReviewEvidence/2026-09-20/live-release-hardening/review-summary.md)를 따른다.

## 과거 검증 기록과 게임 기능의 남은 통합 검증

- 호스트: `live_release_safety_regression.py` 9개, `bootstrap_load_retry_regression.py` 13개, `active_run_codec_credit_regression.py` 3개, `persistence_architecture_regression.py` 10개, `review2_request_lifecycle_regression.py` 6개, `mutation_entry_contract_regression.py` 12개, `storage_credit_exhaustion_regression.py` 21개, `run_history_codec_capacity_regression.py` 7개, `replay_segment_credit_regression.py` 25개 통과(총 106개). RunHistory 픽스처의 요청 경계·inline 준비 메서드 로딩 누락도 수정했다.
- Maker: 빌드 Error 0 확인. 네이티브 Update의 최초 키 생성 실패를 확인해 최초 초기화 선출 경로를 보완했다. 실제 계정 원본·참조 31키 보관 및 격리 키 31개로 복원·원문 대조 성공. 운영 플래그 native 저장 false→재조회 false→원래 true 복구 성공. 당시 Maker 재시작 후 RequestReady/SessionOwned가 true인 것을 확인했다. 이후 자체 세션 관리 제거로 SessionOwned는 폐기됐으며 현재 계약은 위 책임 경계를 따른다.
- 전체 release audit는 실패했다. HEAD 보관본에서도 1,120개 실패하며, 작업 트리의 UI/체크포인트 등 동시 변경이 추가되어 있어 전체 통과라고 판정하지 않는다. 신규 storage/application 클래스의 원시 저장소 접근·역할 위반은 분리해 수정했다. 원인 비교는 `ReviewEvidence/2026-09-20/live-release-hardening/audit-comparison.json`을 따른다. 이 비교에는 이번 작업 이전부터 존재한 다른 변경도 포함된다.
- MSW 위임: 플랫폼 내부 강제 종료·세션 인계 실증은 프로젝트 필수 게이트에서 제외한다. 정상 로그인·저장·퇴장 경로의 API 사용은 프로젝트에서 검증한다.
- [ ] Private Release: 플래그 알림 유실·조회 오류·복구, 신규 구매 차단 중 기존 결제 전달/환불 완료
- [ ] Private Release: 결제·시장·우편 원장을 포함한 사건별 계정 복구 및 호환 rollback 실제 재접속
