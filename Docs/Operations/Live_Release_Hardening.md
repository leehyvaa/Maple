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

- 정상 저장은 추가 DB 호출 없이 기존 ACK로 끝낸다. 2026-10-19 저장 응답 복구: 한 확인 회차는 최대 3회·회당 2초 대기이며 추가 IO 시작 예산은 15초다. 이미 실행 중인 네이티브 AndWait 호출을 취소하거나 15초 안에 끝낸다는 보장은 아니다. 조회 1000001/1000004/1000006과 조회 예외는 남은 횟수 안에서만 확인하고, 조회 1000005는 즉시 회차를 끝내며 수동 재확인 간격을 60초로 둔다(그 외 10초). 모든 제출 물리 값과 동일 opsjournal 일치 또는 완전한 ACK만 성공이다. InternalError + 정확한 미변경 원문·표식 부재인 TUTORIAL_PROGRESS·TUTORIAL_INTRO_CARD·LEAGUE_REWARD_CHEST만 같은 문자열·같은 저널로 회차당 최대 2회 재전송하며 업무·보상 계산은 재실행하지 않는다. timeout·쓰기 예외·충돌·기준 원문 부재에는 재쓰기나 미저장 판정을 허용하지 않는다.
- 준비된 계정의 리그 상자만 별도 복구 대상을 유지한다. 마지막 정상 조회가 미변경이고 직전 저장이 InternalError 또는 명시적 무쓰기 거절이면 상자 UoW를 되돌리고 접속·다음 요청을 유지한다. 결과 불명은 UoW를 되돌린 뒤 제출 값·저널·변경 후 PayloadJson·세대를 세션 메모리에 보관하고 요청/저장 gate를 닫지만 퇴장 타이머를 만들지 않는다. 자동 폴링은 끝나고 공용 안내의 다시 확인 버튼만 해당 사건을 한 회차 재확인한다. 서버는 본인·사건 ID·쿨다운·업무 점유를 검증한다. 저장 확인과 참여 도메인 세대 일치 후에만 보관한 PayloadJson을 적용하고 ACK·자동 저장·요청을 재개한다. 미저장 확인이면 원래 상태로 재개한다. 미확인·세대 불일치는 계속 차단하며 조용히 성공 처리하지 않는다. 같은 인스턴스의 쓰기 또는 복구 보류 중 opsjournal 반출·삭제를 막는다. 보류 중 자발적 퇴장은 되돌린 RAM을 저장하지 않고, 재접속은 저장소 원문을 새로 읽는다. 다른 저장·로드 실패 경로의 기존 보호는 유지한다. 저장 키·스키마·콘텐츠 ID 및 MSW 세션 소유권은 변경하지 않는다.
- 읽기는 기존 상한 3회·2초 기반 jitter를 유지하되 `1000001/1000004/1000006`만 재시도한다. 크레딧 소진·손상·미지원 형식·bootstrap 쓰기 실패는 재시도하지 않는다. `CATALOG_NOT_READY`는 기존 정책을 유지한다.
- 튜토리얼은 클라이언트의 전송 중 요청 하나와 미전송 최신 진행 하나만 유지한다. 같은 확인 진행은 서버에서 저장 없이 성공으로 처리한다. 타임아웃/실패 재요청은 최대 3회이며 초기화 세대 변경·종료 시 폐기한다.
- 복구 확인 중에는 공용 유지보수 안내로 입력을 막는다. 회차가 끝나면 무기한 로딩 대신 미확인 사유와 다시 확인 버튼을 표시한다. 버튼은 한 요청만 보내며 자동 RPC가 없고, 클라이언트는 20초 응답 대기 뒤 버튼을 복원한다. 서버의 원래 확인이 진행 중이면 새 확인은 시작하지 않는다. 초기화·TERMINAL 표시가 우선이며 다른 사건의 완료가 이를 해제하지 않는다.
- 사건별 최소 진단은 기존 수집기로 우선 전송하고 실패하면 기존 health sample 저장소에 보관한다. 계정 본문/예외 원문을 전송하지 않는다. 대기열 16개·단계별 최대 3회·재시도 간격 2초의 최선 노력 전송이며, 실패 기록이 선두일 때 최초 시도는 0.01초 타이머로 우선 예약한다. 실패끼리는 접수 순서를 유지하고, 새 기록이 기존 실패의 2초 재시도 예약을 취소하지 않는다. 진행 표본으로 가득 찬 대기열은 전송 중인 표본을 제외한 진행 표본 하나를 비워 실패 기록을 받는다. 취소된 이전 타이머와 HTTP 대기 중 들어온 실패 기록이 현재 ACK 대상을 바꾸지 않도록 보호한다. 화면 안내 호출과 기록은 독립적으로 보호하며, 서버의 UserDisconnectEvent·WorldError 추방도 계정 엔티티가 없어도 이벤트의 프로필/맵 정보로 수집한다. 계정 원문 대신 최초 생성 여부·초기화 단계·준비 상태·빌드·예외 종류와 발생 지점을 기록한다. 게임 런타임 이전 장애와 월드 종료/양쪽 장애에서 전송을 보장하지 않는다. 보관 저장소가 `1000005`를 반환하면 해당 사건은 저장소 재시도 없이 독립 수집기만 재시도한다. 진단 실패 때문에 복구 성공자의 안내가 남지 않도록 표시 해제를 분리한다.

계정 저장 스키마·키·코덱·콘텐츠 ID는 변경하지 않았다. `physicalConfirmed`·사건 ID·클라이언트 대기열은 세션 메모리다. 신규 계정 잠금/lease/강제 인계는 없다. 개인 백업 원문과 일회성 수집 로그는 시스템 임시 폴더에만 보관한다. 이 변경의 호환성 검증 범위는 실제 초기화 전 백업 13개 루트 사본의 코덱 로드→저장→재로드와 원문 보존, 기존 합성 구형/묶음 회귀다. 외부 참조 본문·운영 공유 원장 전체 복구나 게시 장애 재현을 검증한 것으로 확대하지 않는다.

검증 결과:

- 호스트 회귀: `persistence_write_recovery_regression.py` 20건, `persistence_incident_regression.py` 15건, `tutorial_persist_recovery_regression.py` 7건, `account_layout_regression.py` 12건(개인 출시 사본 경로를 명시해 실행), `persistence_architecture_regression.py` 10건, `storage_credit_exhaustion_regression.py` 30건 통과. 기존 bootstrap 18건·로그인 훅 19건·튜토리얼 순서 18건 및 운영자 초기화 스크립트도 통과했다. 5초 퇴장 타이머, 중복 진행의 ALREADY_SAVED, 클라이언트 재시도/초기화 세대 폐기는 호스트의 네이티브 형태 포트로 확인했다.
- Maker `map01`: Refresh 전후 빌드 Error/Warning 0, 실행·Stop까지 Error 0. 기존 시작 성능 경고 `STARTUP_SMOKE_WARN ok=true`는 남는다. `persistence_recovery_server.lua`의 합성 IO 6경로가 통과했고 네이티브 2키 읽기·물리 원문 캐시·13도메인 정상 로그인을 확인했다. 이 장애 주입은 실제 DataStorage를 고장 내거나 계정에 쓰지 않는다.
- `Navigate("OPEN_PRODUCT_HOME", "")` 완료 뒤 실제 서버→클라이언트 RPC의 CHECKING/TERMINAL/DONE을 확인했다. 안내 활성·최상단 순서·사건 ID·네이티브 텍스트 높이(71.37/107.05, 영역 240)·완료 해제를 로그로 검증했다. 테스트 health 사건은 `PERSIST_INCIDENT_DELIVERED route=COLLECTOR`로 ACK를 받았다. 현재 Maker 계정의 완료 튜토리얼 중복은 `STALE_IGNORED unchanged=true`였으며 ALREADY_SAVED 분기의 네이티브 실행으로 주장하지 않는다.
- `architecture_contract_regression.cjs`와 locale 회귀 통과. 추가 번역 행은 실제 카탈로그 검사에서 진단 0이며 HEAD 대비 SCC/상호 의존 관계가 같다. 전체 `audit_release --code-only`는 데이터셋·기존 코드/구조 등의 실패가 남아 통과하지 않았다. 전체 출시 준비 완료 판정과 게시 검증을 대신하지 않으며 이번 작업에서 배포하거나 라이브 DB를 변경하지 않았다.

## 공통 장애 경로 전수 조사와 적용 정책 (2026-10-19)

이 절은 사용자 요청에 따른 **구현 전 조사와 수정 기준**이다. 아래 격리·공통 복구 정책이 이미 구현됐다는 뜻은 아니다. 리그 상자에 추가한 `HoldWriteRecovery`/`ResumeWriteRecovery`와 수동 재확인 UI만으로는 다른 저장·로드 장애를 해결하지 못한다. 일회성 호출점 목록은 시스템 임시 폴더에 보관한다. 원문·비밀값·운영 계정 데이터는 이 문서에 복사하지 않는다.

### 범위와 현재 동작

`RootDesk/MyDesk/**/*.mlua`를 조사한 결과 계정 `FailLoad` 호출 12곳, `BlockUnsafeSaves` 호출 11곳, `HandleTerminalLoadFailure` 호출 4곳이다. `KickUser` 호출은 총 3곳이며, 그중 2곳은 같은 장애 종료 메서드의 타이머/타이머 실패 분기다. 나머지 1곳은 운영자 초기화 완료 후 정상 종료이므로 오류 복구 정책과 분리한다. 카탈로그 클래스 자체의 동명 `FailLoad`는 계정 종료 호출 수에 포함하지 않았다. 동적으로 반환되는 오류는 아래 코드 계열로 추적했으며, 개별 예외의 실제 원인은 실행 당시 기록이 있어야 확정할 수 있다.

모든 계정 로드·쓰기 실패를 데이터 오류/일시 인프라 오류 두 종류만으로 강제 분류하지 않는다. **데이터/스키마, 일시 인프라, 용량·크레딧, 구성·코드, 미확정 쓰기**를 구분하고, 경제·신원·보유권·작업 의존성과 이미 발생한 부수 효과를 따로 판단한다. 검증 실패는 같은 원문에 대한 재시도로 복구되지 않는다. 저장 차단과 강제 퇴장도 별도 결정이어야 한다.

### 계정 FailLoad 호출 12곳

경로는 `Shared/Persistence/PlayerDBManagerComponent.mlua`이며 줄 번호는 이 조사 시점 기준이다.

| 호출 줄 / 메서드 | 원인 또는 전달 경계 | 분류 / 적용 기준 |
|---|---|---|
| 215 `LoadAndBootstrap`, 290 `LoadBootstrapAttempt` | `BOOTSTRAP_EXCEPTION` (2곳) | 코드·파싱·IO 예외가 섞인 미분류 경계. 단계·원인·쓰기 시도 여부를 보존해야 한다. 무조건 인프라 재시도로 바꾸지 않는다. |
| 240 `LoadBootstrapAttempt` | `PLAYER_ID_MISSING` | 필수 신원/컴포넌트 불가. 대체 계정이나 신규 데이터 생성 금지. |
| 249 | `CATALOG_NOT_READY` | 초기 준비 지연과 잘못된 카탈로그를 구분해야 한다. 준비 지연만 제한 재시도, 구성 오류는 운영 진단. |
| 268 | `loaded.code` | 최초·구 주소 조회, 페이지, 물리 묶음 검증. 일시 조회 오류만 재시도하고 저장된 손상·해석 불가 버전은 격리한다. |
| 277 | `migrated.code` | `BOOTSTRAP_PAYLOAD_INCOMPLETE`, `ACCOUNT_DOMAIN_MISSING_RECOVERY_REQUIRED`. 읽기 성공으로 확인된 완전 신규만 생성. 기존 부분 계정을 빈 계정으로 만들지 않는다. |
| 284 | `PROFILE_KEY_COUNT_INVALID` | 필수 도메인 집합 불일치. 누락 도메인과 의존 기능을 식별해야 하며 전체 기본값 보충 금지. |
| 294 | `staged.code` | 코덱·결제 원장·도메인 마이그레이션·백업·최종 저장의 복합 경계. 상세 코드와 도메인이 상위까지 전달돼야 한다. |
| 301 | `HYDRATE_FAILED` | 현재 bool 반환으로 상세 범위가 손실된다. 실패 도메인/필드/원문 위치를 구조화해야 격리 가능하다. |
| 391 `SupportFinalizeBootstrapSuccess` | `RUN_LOCK_RECONCILE_SAVE_FAILED` | 대원과 탐험 작업 결속 복구 저장. 플레이어 세션 lease가 아니라 게임 진행 데이터이며 경제/작업 보호 필요. |
| 400 | `LOGIN_WRITE_BUDGET_EXCEEDED` | 코드·비용 정책 위반. 사용자 데이터 손상이나 일시 읽기 실패로 취급하지 않는다. |
| 418 | `LOGIN_HOOK_FAILED` | 시작 훅의 실패. 우편·보상처럼 부수 효과가 있는 훅과 표시/진단 훅을 나눠야 한다. 전체 훅을 무조건 재실행하지 않는다. |

`loaded.code`의 계열은 `BATCH_GET_*`, `BATCH_GET_PAGE_*`, `LEGACY_BATCH_GET_*`, `LEGACY_BATCH_GET_PAGE_*`, `LEGACY_USERID_PROFILE_PARTIAL`, `ACCOUNT_DOMAIN_STORED_INVALID`, `ACCOUNT_BUNDLE_{LIMIT,JSON,FORMAT,TREE,FIELDS,MEMBERS,MEMBER_LIMIT,MEMBER_CODEC,PACKED_*}`다. 조회의 `1000001/1000004/1000006`은 일시 오류 후보이고 `1000005`는 호출량 억제가 필요한 크레딧 오류다. 성공 코드와 nil pages 조합인 `BATCH_GET_0`은 정상 부재가 아니다.

`staged.code`에는 `PAYLOAD_DECODE_<domain>_<codec error>`, 결제 원장 마이그레이션 오류, `DOMAIN_MIGRATION_FAILED`, `CONTENT_REFERENCE_UNRESOLVED`, `DOMAIN_MIGRATION_CODEC_*`, `CODEC_REWRITE_*`, `PLAYER_CORE_{MISSING,INVALID}`, `BOOTSTRAP_VALIDATION_FAILED`, `PERSIST_*`, `BOOTSTRAP_BATCH_INVALID`, `BOOTSTRAP_PAYLOAD_LIMIT_*`, `ACCOUNT_LAYOUT_*`, `BACKUP_*`, `BOOTSTRAP_OWNER_GONE`, `BOOTSTRAP_WRITE_*`가 포함된다. 코드 계열 이름만으로 저장 성공·실패·경제 영향 범위를 추정하지 않는다. `AccountMigrationLogic.MigrateDomainPayloads`는 대부분의 내부 사유를 `DOMAIN_MIGRATION_FAILED`로 합치고, `HydrateLogical`은 bool만 반환한다. 이것이 공통 격리 정책 적용 전에 고쳐야 할 정보 손실 지점이다.

### BlockUnsafeSaves 호출 11곳

| 파일 / 메서드 | 사유 | 필요한 보호 범위 |
|---|---|---|
| `Exploration/Application/LiveAutoExplorationApplicationLogic:TakeOverEphemeral` | `EPHEMERAL_TAKEOVER_RUNTIME_PUBLISH_FAILED` | 인계가 아니라 게임 탐험 상태 전환의 게시 실패. 이미 확정한 작업/대원/보상 상태 대조 후 해당 탐험 격리. |
| `Exploration/Application/ManualExplorationApplicationLogic:StartRun` | `EPHEMERAL_RUNTIME_PUBLISH_FAILED` | 수동 탐험 시작 비용·작업 결속과 런타임 생성 결과 대조. |
| `Facility/Application/FacilityJobApplicationLogic:StartAutoExplorationMode` | `EPHEMERAL_AUTO_RUNTIME_PUBLISH_FAILED` | 자동 탐험 시작 비용·대원·작업 결속과 런타임 상태 대조. |
| `Season/Application/CommerceApplicationLogic:ApplyWorldShopCrystalPurchase` | `PAID_PURCHASE_EXCEPTION` | 유료 지급·결제 영수증. 성공 확인 전 소비 허용이나 신규 영수증으로 재지급 금지. |
| `Shared/Networking/GameRequestBridgeSupportLogic:RunQueuedRequest` | `RPC_APPLICATION_EXCEPTION` | 업무 예외의 실제 참여 도메인·변경 전 스냅샷·쓰기 시도 여부 필요. 일반 예외를 저장소 장애로 단정 금지. |
| `Shared/Persistence/PlayerSaveCoordinatorComponent:RunAccountOperation` | `ACCOUNT_OPERATION_EXCEPTION` | 위와 같음. 업무 rollback과 원자 저장 확인을 구분. |
| `PlayerSaveCoordinatorComponent:FlushOnLeave` | `EPHEMERAL_TERMINAL_FENCE_FAILED` | 퇴장 중 탐험 종료·보상 중복 방지 경계 보존. |
| `PlayerSaveCoordinatorComponent:FlushOnLeave` | `EPHEMERAL_LEAVE_ABANDON_FAILED` | 퇴장 중 진행 작업 정리 실패. 원문/진행 작업 보존, 후속 로그인에서 대조. |
| `PlayerSaveCoordinatorComponent:RunSerializedSave` | `SAVE_EXCEPTION` | 직렬화 전 실패와 실제 IO 이후 예외를 현재 구분하지 않음. 미쓰기 확정과 결과 불명을 분리. |
| `PlayerSaveCoordinatorComponent:WriteAtomicKeysAndWait` | `ATOMIC_COMMIT_UNCERTAIN` | 원자 거래의 참여 도메인·저널·결제/운영 영수증 전체를 함께 보호. |
| `PlayerSaveCoordinatorComponent:WriteDirtyAndWait` | `BATCH_COMMIT_UNCERTAIN` | 배치의 확인된 키와 미확정 키를 구분. 미확정 키에 오래된 RAM을 덮어쓰지 않음. |

`HandleTerminalLoadFailure`는 `BlockUnsafeSaves`에서 1회, `FailLoad`의 비재시도·타이머 예약 실패·횟수 소진 분기에서 3회 호출된다. 게시 환경은 5초 뒤 `KickReason.WorldError`, 타이머 예약 실패 시 즉시 동일 Kick으로 이어진다. `OperatorAccountResetLogic:KickForReset`의 `KickReason.WorldContent`는 백업·초기화 ACK 뒤 정상 종료이므로 그대로 별도 취급한다.

### 대기·재확인 경로

| 경로 | 현재 상한과 문제 | 공통 정책 |
|---|---|---|
| `PlayerDBManagerComponent:FailLoad` | 총 3회, 기본 2초+최대 750ms jitter. 카탈로그 또는 일시 읽기 오류만 재시도. 그 외는 위 종료 경로. | 오류 종류별 행동 결정. 데이터 오류는 즉시 격리, 실제 인프라 오류만 제한 재시도. |
| `PersistenceWriteRecoveryLogic:Resolve` | 회차당 조회 3회, 대기 2초, 추가 IO 시작 예산 15초. 실행 중 AndWait 응답 시간은 제한하지 못함. | 조회 성공·데이터 충돌·응답 불명을 구분. 시간 경과만으로 성공 또는 미저장 판정 금지. |
| `PlayerSaveCoordinatorComponent:ResumeWriteRecovery` | 회차는 유한하지만 수동 재확인 총회차 제한 없음. 결과 불명·충돌에서 유저가 같은 화면에 남을 수 있음. | 유저의 반복 조작에 복구 책임을 맡기지 않음. 공통 작업 상태·영향 범위·진단으로 전환. |
| `AccountMaintenanceOverlayLogic` | 재확인 RPC 대기 20초 뒤 버튼 복원. 초기 CHECKING은 pending 알림이 오기 전까지 이 watchdog 대상이 아님. | 스피너/화면 차단 시간과 실제 서버 거래 수명을 분리. UI timeout은 IO 취소/거래 실패 증거가 아님. |
| `PlayerSaveCoordinatorComponent:RunAccountOperation` | 기존 업무/쓰기 대기 최대 30초. 들어간 `invoke`/네이티브 호출 자체의 응답 상한은 없음. | 업무 직렬화 유지, 입력 실패와 데이터 손상을 혼동하지 않음. |
| `PlayerSaveCoordinatorComponent:FlushOnLeave` | drain 30초. 미확정 거래가 남으면 되돌린 RAM의 퇴장 저장을 막음. | UserLeave 경계 유지. MSW 세션 소유권을 재구현하지 않음. |
| `GameRequestBridgeSupportLogic:RunQueuedRequest` | 길이 제한 FIFO지만 실행 중 업무의 총시간 상한은 없음. 느린 요청이 뒤 요청을 막음. | 읽기/표시와 위험한 변경의 의존성을 분리하고 대기열 포화 시 명확한 응답. |
| `TutorialFlowLogic:PumpPersist` | 요청당 최대 3회, 실패 후 2초. 최신 미전송 진행 하나 유지. | 표시 진행은 경제 기록과 구분. 데이터 거절을 다시 보내지 않음. |
| `TutorialFlowLogic:RequestStarterGrant` / `OnTutorialRequestResult` | `TutorialGrant`의 모든 실패에 새 재시도 예약. 총횟수·오류 종류 제한 없음. 현재 GrantStarter는 아이템을 지급하지 않고 시작 확인 플래그만 저장함. | 준비 지연만 제한 재시도. 검증/구성 거절은 종료하고 안내 기능만 축소. 과거 지급/초기화 세대 필드는 보존. |
| `TutorialFlowLogic:RequestStarterGrantRecovery` / `OnUpdate` | 무응답 후 Load 재조회가 성공하지 않으면 다시 timeout→재조회 가능. 총횟수 제한 없음. | 유한 복구 후 튜토리얼 표시만 중지. 성공을 꾸며 지급·완료 플래그를 저장하지 않음. |
| `TutorialFlowLogic:ScheduleTargetRetry` | 10초는 종료가 아니라 경고 시점. 0.2초 간격 UI 대상 탐색이 계속됨. DB 재시도는 아니지만 별도 무한 탐색 경로. | UI 대상 실패는 안내 기능만 중지/축소. 저장소 장애와 분리. |
| `PersistenceIncidentLogic` 진단 전송 | 메모리 대기열/제한 재시도. 계정 저장 성공의 증거가 아님. | 전송 실패가 게임 복구를 막지 않게 독립 유지. |

### 데이터 격리 단위와 호환성

현재 저장 도메인은 13개다. `PlayerCore`, `Characters`, `Squads`, `ActiveRun`, `Resources`, `Inventory`, `PendingJobs`, `RunHistory`, `QuestProgress`, `AchievementProgress`, `GeneralMail`, `GameplayFactOutbox`, `League`다. 순수 UI 설정 또는 튜토리얼만의 독립 저장 도메인은 없다.

- `Resources.audioSettings`/`displaySettings`는 비경제 표시 설정이다. `SupportValidateStoredSettings`에서 타입·버전 오류가 발생하면 현재는 전체 Resources 마이그레이션이 거부된다. 이 둘은 읽기용 기본값과 원문 보존/필드 저장 제외를 먼저 적용할 대상이다. 지갑이나 보유 수량을 기본값으로 바꾸지 않는다.
- `Resources.tutorialState`에는 `flowId`, `stepId`, `completed`, `skipped`, `seenCards`뿐 아니라 `grantGeneration`, `rewardGranted`가 있다. 현재 시작 확인에 실제 지급은 없지만 과거 기록과 운영 초기화 세대의 호환 경계다. 안내 표시 필드와 처리 이력을 분리하며 통째로 초기화하지 않는다.
- `Resources`는 `PlayerCore`와 같은 물리 저장 묶음, `QuestProgress`/`AchievementProgress`/`GameplayFactOutbox`도 같은 묶음이다. 논리 도메인만 제외하고 전체 묶음을 직렬화하면 격리 원문을 덮어쓸 수 있다. 필드·논리 도메인·물리 키의 세 경계를 함께 검사한다.
- 재화·유료 영수증뿐 아니라 대원 보유권, 장비 인스턴스, 진행 작업, 보상 claim/ACK, 우편, 퀘스트·업적 지급, 탐험 비용·cargo와 이를 참조하는 기록도 경제 보호 대상이다. `RunHistory`처럼 표시용으로 보이는 영역도 참조/claim 의존성 확인 전 일괄 기본값 처리하지 않는다.
- 알 수 없는 ID는 해당 레코드의 원문·보유량·참조를 보존한다. 화면에서 숨기는 것만으로 해결되지 않으며, 장착·분해·교환·판매·정산 및 다른 컬렉션과의 연결에서도 수정·저장 제외를 보장해야 한다. 확정된 명세 오류와 일시적인 카탈로그 미준비도 구분한다.

### 사용자 원칙을 적용할 순서

1. 실패 결과를 원인/도메인/필드/단계/쓰기 시도 및 확인 상태로 구조화하고, 데이터 검증 거절이 인프라 재시도로 들어가지 않도록 공통 정책에서 결정한다.
2. 표시 설정 등 검토된 비경제 필드를 읽기용 기본값으로 제공하되, 원문을 보존하는 직렬화와 변경 금지를 같은 변경에서 구현한다. 안내 진행과 보상 이력은 분리한다.
3. 격리 데이터와 연결된 명령·자동 저장·마이그레이션·퇴장 저장·결제/시장/우편·운영 초기화 경계를 막는다. 검증된 독립 기능은 계속 제공하며 저장 차단 자체를 Kick 조건으로 삼지 않는다.
4. 경제 업무의 재시도는 동일 거래 ID·동일 확정 내용으로 수행하고 접수/미접수/미확정/완료를 구분한다. 기존 계정 내부의 미지급 기록과 영수증을 사용하며 계정 seed·소유자 목록·세션 token·lease/TTL을 추가하지 않는다.
5. 메모리 대기열은 서버 종료 시 유실 가능하므로, 저장이 불명인 채 누적한 모든 진행을 무손실이라고 보고하지 않는다. 영구 접수도 실패할 수 있고, 저널 조회 실패나 기록 부재만으로 미저장을 확정하지 않는다. 독립 영수증까지 포함한 판정과 참여 데이터 대조가 필요하다.
6. 회귀 검증은 손상 필드/미지원 버전/알 수 없는 ID·일시 읽기 실패·저장 응답 유실·서버 수명 종료로 메모리 소실·중복 요청·늦은 콜백·재접속·구버전 저장/롤백 호환성을 구분한다. 플랫폼 내부 장애를 재현했다는 주장과 게임 경로 검증을 혼동하지 않는다.

### 이번 적용과 남은 범위

표시 설정 오류 완화(2026-10-19): `PlayerResourceMigrationSupportLogic`은 알려진 형식의 `Resources.audioSettings`·`displaySettings` 손상에 한해 잘못된 음량/접근성 필드를 기본값 또는 범위 안의 값으로 보정한다. 정상 필드와 추가 필드는 유지하며, 현재 스키마의 경제 영수증 정리를 이 보정 때문에 실행하지 않는다. `AccountMigrationLogic`의 `quarantineKeys`를 받아 `PersistenceBootstrapWriteBatchLogic.AddQuarantineCopies`가 `quarantine:presentation:<GUID>:<physicalKey>`에 정확한 원문을 추가한다. 원문 사본과 보정 계정은 하나의 bootstrap 원자 저장이며 두 ACK가 모두 있어야 로드를 연다. Resources가 PlayerCore와 묶여 있으면 묶음 원문 전체를 보관한다. 복사할 원문이 없거나 키/크기 한도를 넘으면 덮어쓰지 않는다. 일반 계정은 사본을 추가하지 않고 정상 재로드도 다시 보정하지 않는다. 미래 스키마와 경제 데이터 손상은 이 완화 대상이 아니다.

튜토리얼 장애 격리(2026-10-19): `TutorialFlowLogic`의 시작 확인 전송과 응답 복구 Load는 초기화 세대별 각각 최대 3회다. 준비/일시 서비스/요청 압력 오류만 재시도하고 검증 거절·FEATURE_DISABLED·원인 불명 SAVE_FAILED는 재전송하지 않는다. UI 대상 탐색은 기존 10초 설정에서 경고만 남기고 계속 돌던 동작을 끝내고 해당 세션의 안내를 중지한다. `SuspendGuidance`는 안내·타이머·로컬 대기열만 정리하며 completed/skipped/rewardGranted를 성공으로 만들거나 저장하지 않는다. 계정 전체 입력을 막지 않으며 새 초기화 세대는 예산을 재설정한다. 조회 예산 소진 뒤에는 후속 정상 계정 snapshot의 시작 확인 완료가 있어야 안내를 재개한다. 이 변경은 계정 저장의 미확정 경제 거래를 해결한 것으로 확대하지 않는다.

`AccountMigrationLogic`의 거절 도메인·상세 코드는 `PlayerDBManagerComponent.FailLoadResult`까지 전달·기록한다. 위 목록은 수정 전 조사 시점의 호출 줄 번호다. 완전한 도메인/항목별 저장 격리, 일반 경제 거래의 미확정 저장 큐, 재접속 정산 정책의 범용 적용은 아직 구현되지 않았다. 기존 리그 수동 재확인 경로도 현재 남아 있으며 최종 해결로 보고하지 않는다.

호스트 회귀는 bootstrap 21건·리소스 스키마 9건·출시 보호 12건·튜토리얼 재시도 12건·순서 18건·노드 안내 22건·계정 레이아웃 12건을 통과했다(총 106건). 게시 백업 13도메인 사본의 로드→저장→재로드 검사를 포함한다. 새 보정 테스트는 구형/묶음 계정, 응답 유실에서 원본만 남는 경우와 원본 사본+보정본이 함께 저장된 경우, 재실행, 경제 사유 보존을 확인한다. Maker 합성 데이터에서 보정·원문 사본·결제 손상 거절을 확인했고, 로드된 Maker 계정의 메모리 복사본에서도 보정 후 실제 `SupportValidatePayload` 통과·경제 필드 동일·원래 계정 미변경을 확인했다(`ISOLATION1019 FULL_VALIDATOR_PASS`, 23:58:48). Navigate PRODUCT_HOME 완료 후 안내 조회 상한·안내 숨김·계정 입력 차단 없음도 확인했다. 라이브 DB 변경이나 공개 배포는 하지 않았다.

## 원본 보관과 복구

2026-10-19 리그 상자 장애 `6916e16b317f41a1a54e295ac9636c39` 후속 검증: 배포 커밋 `a23a64a6`·빌드 `ece44eb58c-68652c6aaf31`의 수집 기록은 정상 로그인 약 40분 후 상자 저장 1000001 → 확인 조회 1000006/READ_FAILED 1회 → 보호 종료였다. 최초 접속 유지 수정의 무제한 반복을 제거하고, 회차별 확인 상한·검증된 미저장 rollback·수동 재확인으로 보완했다. 호스트 복구 30건, 리그 ACK/상자 8건(통합 장애 9분기: 응답 유실·부분 조회·장기 조회 실패·이미 저장된 보류·연속 InternalError·지속 장애·세대 충돌·자발적 퇴장·별도 terminal), 사건/UI/RPC 36건, 아카이브 8건, 로그인 훅 19건, bootstrap 18건, 계정 배치 12건을 통과했다(총 131건). 게시 환경의 원시 백업 13도메인 사본으로 코덱 로드→저장→재로드 및 기존 값·영수증 원문 보존을 확인했다. 원본은 읽기 전용이며 사본은 시스템 임시 폴더에만 보관한다. Maker 합성 IO 8경로에서 한 회차 종료·명시적 다음 회차·동일 원문 재전송·조회 크레딧 부족·시간 예산·Closing·쓰기 예외를 확인했다. Navigate OPEN_PRODUCT_HOME 완료 후 실제 서버→클라이언트 보류/DONE과 재확인 버튼 바인딩·중복 클릭 차단·20초 응답 watchdog(시간 인자 주입)·안내 해제를 검증했다. 본문 높이 107.05/영역 240을 native API로 확인했다. 검증 스크립트의 Entity 속성 오기(EnableInHierarchy)를 EnabledInHierarchy로 정정한 뒤 최종 실행(23:02~23:03 KST)은 Runtime Error 0, Build Error/Warning 0이며 기존 STARTUP_SMOKE_WARN ok=true 1건이 있다. 실제 계정에 저장 장애나 보상을 주입하지 않았고, 합성 IO·호스트 전체 업무 검증을 게시 환경 재현으로 확대하지 않는다. locale 회귀 9건과 실제 카탈로그 진단 0을 확인했다. 전체 architecture_contract는 이 수정 밖의 클래스 등록 누락 3건(StarterAppearanceCatalogLogic·OperatorDiscordConnectionLogic·GlobalMailComposeUILogic) 및 이에 따른 검사 실패가 남는다. 따라서 전체 출시 준비 완료를 뜻하지 않는다. MSW 내부 장애 원인·진행 중 네이티브 호출의 최대 응답 시간·게시 환경 복구는 미확인이다. 운영 DB·저장 키·스키마·콘텐츠 ID 변경 및 공개 배포는 하지 않았다.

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

## 장애 수정 배포 단위와 롤백 검증 (2026-10-20)

사용자 승인 전 라이브 배포와 운영 DB 접근을 금지한다. 아래 검증은 기존 로컬 백업 사본과 메모리 저장소 포트만 사용했다. 장애 수정은 독립 브랜치 fix/storage-recovery-20261020에서 현 HEAD 2e0ddec2를 기준으로 분리한다. 상점 가격·보상/드롭·탐험 규칙/지도 UI·운영 우편·스크립트 오류 수집 변경은 포함하지 않는다. 같은 문서·CSV·SaveCoordinator 안의 혼합 변경도 분리했다.

롤백 기준은 라이브 a23a64a6a1805e506e95f4705924e4008c46e1fd다. presentation_repair_rollback_regression.py는 해당 Git 객체의 실제 mLua/카탈로그를 별도 임시 트리에서 읽는다. 로컬 게시 백업의 13도메인을 구형/묶음 물리 형식으로 구성하고 표시 설정만 손상시킨 후, 신버전 보정 저장 → 구버전 LoadAndBootstrap/코덱/리소스 전체 검증 → 구버전 설정 저장 → 신버전 재로드를 실행했다. 구버전 로드는 추가 쓰기 0회, 모든 경제 필드와 quarantine 원문을 보존한다. 구버전 후속 설정 저장도 quarantine을 덮어쓰지 않으며 신버전 재로드 때 재보정하지 않는다. 네이티브 IO·로그인 훅·리소스 외 도메인의 게임 검증은 명시된 호스트 포트다. 따라서 구버전 Maker 전체 게임 실행이나 플랫폼 과금 실측을 완료한 것으로 해석하지 않는다.

| 대표 계정 물리 형식 | quarantine 키 바이트 | 원문 값 바이트 | 추가 Transact Set 크레딧 | 보정+사본 전체 값 바이트 / Set 크레딧 | 정상 재로드 추가 읽기/쓰기 |
|---|---:|---:|---:|---:|---:|
| 구형 Resources 개별 키 | 66 | 3,544 | 2 | 7,112 / 4 | 0 / 0 |
| PlayerCore+Resources 묶음 | 67 | 2,897 | 2 | 5,818 / 4 | 0 / 0 |

계산식은 문서화된 Transact 비용 2 × Σ max(1, ceil(각 값의 UTF-8 바이트 / 4,000))이다. 키 길이는 크레딧에 포함되지 않는다. 원문은 같은 원자 요청에 한 키 추가되므로 별도 요청은 없고, 수정된 값 자체의 크레딧도 위 전체 비용에 포함했다. 손상 보정이 없는 정상 계정은 사본과 추가 IO가 없다. 사본 값 4,000바이트까지 +2, 4,001바이트부터 +4이며, Resources 도메인의 기존 30,720바이트 한도를 모두 쓰면 +16이다. 저장소 수준 사본 방어 상한 300,000바이트는 +150이며 일반 계정 사용량 목표가 아니다. 원문 300,001바이트, 100바이트를 넘는 키, 합계 20키 초과, 충돌/원문 부재는 배치를 바꾸기 전에 거절한다. 사본 자동 삭제는 추가하지 않았다.

분리된 배포 트리 검증: bootstrap 21건·쓰기 복구 30건(로컬 게시 사본 포함)·튜토리얼 재시도 12건·롤백/한도 3건, 합계 66건을 모두 통과했다. 바이트 재현을 위해 호스트 JSON 포트의 키 순서를 고정했으며 네이티브 직렬화 순서에 따라 묶음 크기는 달라질 수 있다. 현 Maker build 로그 Error/Warning 0도 별도 확인했다. 구버전의 전체 Maker 실행을 검증했다는 뜻은 아니다.

다음 별도 단계는 리그 상자 자동 정산과 경제 도메인 격리다. 이 배포 단위의 수동 재확인 경로를 최종 정책으로 간주하지 않는다.

## 리그 상자 자동 정산 단계 (2026-10-20)

2026-10-20 리그 상자 자동 복구: 최초 저장 확인 뒤에도 결과가 불명이면 제출 문자열·저널·변경 후 payload·세대를 유지하고 UoW는 원상 복구한다. RequestReady/LoadComplete는 유지하되 Resources·League 및 같은 물리 키의 모든 논리 구성원을 쓰기 차단한다. UoW 진입·직접 자원 적용·원자 저장·주기/퇴장 저장이 같은 보호 범위를 따른다. 독립 영역은 계속 저장하며 전체 입력 차단과 수동 재확인 요구는 해제한다. 서버 타이머가 최대 3회차만 확인한다(회차당 조회 최대 3회, 추가 IO 시작 예산 15초, 기존 2초 대기). credit 오류는 최소 60초 간격, 그 외는 최소 10초에서 늘린다. 이미 실행 중인 네이티브 AndWait를 취소한다는 보장은 없다. 데이터 충돌·잘못된 조회 결과는 추가 회차를 중지한다. 완전한 ACK 또는 같은 저널과 모든 제출 물리 값이 일치할 때만 저장 결과를 확정하고, 보호 도메인 세대 확인 뒤 메모리를 복구한다. 미저장은 기존 엄격한 판정 조건에서만 확정한다. 독립 도메인의 최신 값·진단 잔액은 유지한다. 퇴장은 타이머를 정리하고 보호 키를 제외한 저장을 UserLeave 안에서 끝낸다. 미확정 키는 오래된 RAM으로 덮어쓰지 않는다.

리그 저널 키는 이미 저장돼 있던 chest.grantOperationId를 사용한 opsjournal:<operationId>이며 계정 도메인 스키마/버전은 그대로다. 기존 DE_ACCOUNT_JOURNAL v1에 chestRecovery(거래·정산 ID·선택 슬롯)만 선택 필드로 추가한다. 새 로그인 훅은 새로 읽은 수령 상태·기존 지급 영수증과 이 저널을 대조하며 보상을 재계산/재지급하지 않는다. 반출된 저널이나 정리된 오래된 영수증 때문에 이미 선택한 상자를 다시 열지 않는다. 조회 실패를 미지급 증거로 취급하지 않으며, 모순된 영수증은 해당 물리 영역을 격리한다. 조회는 미확인 정산 상자가 있는 로그인에서만 1회이며 정상 계정의 quarantine 읽기를 추가하지 않는다.

리그 상자 자동 복구 안내(2026-10-20): ReceiveBackgroundRecovery는 자기 사건의 전역 차단만 해제하고 ui.support.persistence_background 토스트를 한 번 표시한다. 관련 정산은 ACK 없이 보류하고 기존 화면 경로로 복귀한다. 같은 미수령 정산을 자동으로 다시 열지 않으며 후속 정상 snapshot에서 선택 완료가 확인되면 다시 표시할 수 있다. 다른 초기화 안내의 입력 차단은 해제하지 않는다. 기존 Retry UI/메서드는 호환용으로 남지만 자동 복구의 호출 대상이 아니며 RequestWriteRecovery는 추가 IO를 실행하지 않는다.

이 절이 앞의 2026-10-19 수동 확인 정책을 대체한다. 이 단계 이후 적용한 선택적 로드/검증 격리는 아래 절을 따른다. 모든 FailLoad/BlockUnsafeSaves 경로가 없어졌다고 해석하지 않는다. 라이브 배포·운영 DB 접근은 하지 않는다.

분리된 자동 정산 트리 검증: 자동 복구 12건·기존 복구 30건·리그 토큰 10건·상자 닫기 13건·ACK 저장 8건·롤백 4건·저널 반출 8건, 총 85건 통과. 라이브 a23a64a6 재로드에서 새 안정 저널을 보존하고 중복 상자 선택도 추가 지급/쓰기 없이 끝남을 확인했다. Maker에서는 자동 3회차/9회 조회 뒤 계정 원문 동일, 계정 준비 유지·독립 영역 허용, 비차단 안내와 ACK 없는 정상 Navigate 복귀를 확인했다(BG1020 AUTO_PASS/UI_PASS). ReadOnlyDictionary 사용자 열거에 대한 저널 반출 보호도 native에서 확인했다(BG1020 ARCHIVE_GUARD_PASS). 빌드 Error/Warning 0, 검증 중 런타임 Error 0. 테스트는 Maker 읽기/일시 메모리와 로컬 호스트 포트이며 라이브 배포나 운영 DB 직접 접근은 하지 않았다.

## 선택적 경제 영역 격리 (2026-10-20)

`DecodePayloadsForLoad`와 `HydrateLogical`의 격리 허용 목록은 GeneralMail·League·RunHistory·QuestProgress·AchievementProgress·GameplayFactOutbox다. JSON/코덱/스키마/의미 검증 실패와 반환 계정의 해당 키 누락을 즉시 격리하며, 저장소·페이지 읽기 오류는 별도의 유한 재시도 정책을 유지한다. 목표 3영역은 영수증 의존 관계 때문에 함께 보호하고 손상된 묶음을 이전 개별 shadow 키로 대체하지 않는다.

원문은 기존 물리 키와 component PayloadJson에 남는다. 격리 표시와 unavailable 화면용 값은 메모리에만 있으며 신규 계정 기본값으로 저장하지 않는다. 격리 자체의 추가 영구 키·값 바이트·Get/Set 크레딧은 모두 0이다. 실제 표시 설정 보정 시 생성하는 `quarantine:presentation:*` 사본과는 다르다. UoW·CreateWorkingCopy·Store·ReplaceData·bootstrap/코덱/묶음 변환·자동/퇴장 저장이 보호 영역을 거절하거나 제외한다. 정책 Registry는 composition callback으로 현재 보호 상태를 읽고 설치하며 컴포넌트를 직접 참조하지 않는다.

우편 오류는 우편 기능과 공유 발송 대기열 수신 확인을 보류한다. 리그·전투 기록·목표 오류는 ActiveRun/PendingJobs 변경도 보류해 진행 중 작업의 정산·포기·run lock 해제가 손상된 영수증을 소비하지 않게 한다. 독립 재화/인벤토리 기능은 기존 거래 검증을 통과하는 범위에서 계속 사용할 수 있다. 관련 로그인 훅은 보류하고 나머지 계정 준비를 마친다. 관련 요청은 `PERSISTENCE_DOMAIN_UNAVAILABLE` 및 `ui.support.domain_unavailable` 안내로 종료되며 자동/수동 재확인 루프를 만들지 않는다. 다음 접속은 원문을 새로 검증한다.

**남은 범위:** PlayerCore·Resources·Characters·Inventory·Squads·ActiveRun·PendingJobs 자체의 로드 오류와 미분류 예외에는 기존 저장 차단/terminal 처리가 남아 있다. 정상으로 읽힌 ActiveRun/PendingJobs를 의존 영역으로 보호하는 것과 그 원문 자체가 손상됐을 때 안전하게 계속 실행하는 것은 다르다. 전체 경제 데이터의 무강퇴 격리 완료나 라이브 배포 준비 완료로 판정하지 않는다.

검증 범위: 격리 9건, bootstrap 21건, 쓰기 복구 30건, 상자 자동 복구 12건, 리그 토큰 10건, 상자 닫기 13건, ACK 저장 8건, 표시 설정/저널 롤백 4건, 저널 반출 8건, 튜토리얼 복구 12건(합계 127건). 기존 로컬 게시 계정 사본과 메모리 IO를 사용한다. 신버전이 보존한 손상 원문은 구버전에서도 기존과 같은 오류로 거절된다. 이 검사는 구버전에도 격리 동작을 제공한다는 뜻이 아니다. 정상 보정 계정 및 새 상자 저널의 a23a64a6 왕복 로드는 별도 롤백 4건으로 확인한다.

Maker 현재 작업 트리는 빌드 Error/Warning 0, 최종 13도메인 정상 로드, 실제 6개 component 메모리 장애 주입/보호/원문 복원(`ISO1020 NATIVE_PASS`), Navigate PRODUCT_HOME 진입 후 현지화 안내와 화면 유지(`ISO1020 UI_PASS`)를 검증했다. 주입한 미래 schema 999의 SCHEMA_INVALID 6건은 예상 데이터 거절 로그이며 프로그램 예외와 구분한다. 구버전 전체 Maker 실행, 분리 worktree 자체를 Maker로 다시 여는 검증, 전체 release audit는 수행하지 않았다. 라이브 배포와 운영 DB 직접 접근은 하지 않았다.

최종 composition 연결도 Maker에서 `ISO1020 PORT_PASS wired=true sourceUnchanged=true independentReady=true cleanup=true storageIO=false`로 확인했다. 중간 검증 스크립트의 테이블 참조 복원 오류로 임시 보호 표식이 남아 우편 UoW 거절 로그가 발생했으며, 해당 테스트 표식을 제거하고 복사본 복원으로 재검증했다. 원문 저장 변경은 없었다. Registry의 component/port hub 직접 의존 3개가 없는 것도 선택적 역할 검사로 확인했다. 이는 전체 release audit 통과를 뜻하지 않는다.
