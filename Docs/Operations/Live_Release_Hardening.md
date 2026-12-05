# 라이브 출시 보호 작업

## 현재 승인 범위 — 코드 동결·6개 완료 기준

2026-10-21 사용자 판정: 기준6은 SETTINGS4_BADGES40_20M에서 live Get 하한401 > 후보230, Set24 >22이므로 감소 PASS다. 정확한 Get 감소율은 미확정이다. 배지 요청이 없는 조용한 서버에서는90초 시장 주기 읽기로 Get이 늘 수 있으며, 서버당 고정 예산을 별도로 유지한다. 현재 추가 작업은 기준3 Maker 장애4종 검증뿐이며00:35:38~02:35:38 UTC의2시간 제한이다.

2026-10-20 최신 사용자 지시가 아래 과거 진행 보고와 설계안보다 우선한다. 통합·롤백 기준은 **`24652947abd7d86b168b64341b4d23c81d75ea09` (`feature/live4`, `live-20261020`)**이다. `a23a64a6`·`e2ac2768`의 이전 회귀 결과는 당시 이력이며 현재 라이브 롤백 검증으로 대신하지 않는다.

배포 차단 조건은 다음 여섯 가지뿐이다.

1. 출시 저장 형식의 load→save→reload 및 현재 라이브 코드 왕복에서 데이터 손실·덮어쓰기 없음.
2. 재화·보상 중복 지급·이중 차감 없음.
3. 관측된 네 장애(리그 상자1000001·튜토리얼1000001·초기화 우편함·신규 계정 오판)가 강퇴 없이 복구됨.
4. 요청 예외·카탈로그 오류가 전체 유저 강퇴로 이어지지 않음.
5. Maker build Error0 및 로그인→출정→정산→상점→시장 정상.
6. 같은 시나리오·시간·작업량으로 측정한 Get와 Set이 변경 전보다 모두 낮음.

실제 Server RPC197개(2026-10-23 기준: 영혼석 장착·해제, 전술 장비 사용, 무한의탑 준비·시작·Maker 전용 편집기, 리그 1:1 대전 시작·다이아 등록, 공방 조회·전술 장비 제작·영혼석 제작 추가, 구형 리그 진입 관찰·리그 경기 시작 제거. 2026-10-26 마나 정제소 조회·공명기 장착·해제·마나석 판매·정제소 업그레이드 5개 추가로 197개)를 대상으로 위 결과만 검사한다. 등록 개수는 개별 RPC 실행 증거가 아니다. 내부 callback·표시 함수의 전수 증거, 비경제 화면 예외, P3 항목별 부분 저장, P6 전체 연결 및 플레이북 확대는 이번 차단 조건에서 제외하고 다음 업데이트 목록으로 유지한다. 결함이 여섯 기준을 위반하지 않으면 제품을 고치지 않는다. 기존 전체 B3/C는 `--scope extended`의 참고 감사이며 현재 배포 게이트가 아니다.

순서는 1단계 게이트·위반 목록1시간, 2단계 위반만 수정2시간, 3단계 통합, 4단계 Maker·크레딧3시간이다. 사용자 정지 시간은 제외하며 단계 제한을 넘기면 연장하지 않고 PASS/FAIL/미검증을 보고하고 멈춘다. 1단계 재개 마감은 2026-10-20 12:21:46 UTC로 보수적으로 고정했다. 이전의 16~28시간 추정과 진행률65%는 현재 계획으로 사용하지 않는다.

`C:/DungeonExplorers`·Maker 사용 금지는 해제됐지만 메인 폴더 파일을 직접 덮어쓰거나 복사하지 않는다. 사용자가 전달한 `wip/mail-pending-20261020=2d77428a4e3a64abfa680ca894451b8cbb997748`의 부모는246이며 실제 diff는36경로다. 사전 WIP70경로 중34개는 줄바꿈 차이였고, 실제 겹침은 storage 시험3개뿐이다. CSV7개·AccountResetOverlayUI는 양쪽 내용 충돌이 없어 다시 작성하지 않는다. 격리 후보에서 merge하고 시험의 양쪽 보호 단언을 정본 정책에 맞춰 합친다.

4단계에 한해 사용자가 자동 체크아웃을 승인했다. 전환 직전 tracked 변경0을 확인하고 `git -C C:/DungeonExplorers switch --detach <SHA>`만 사용한다. 허용 SHA는 bef9418a를 조상으로 갖는 후보 커밋 또는 live246이다. 생성 메타의 직접 수정·삭제, clean/reset/stash/브랜치·태그 조작·push는 금지다. 운영 DB 접근·라이브 게시도 금지다. 최종 후보에 detach 상태로 남긴다. 사용자는 마감을 1시간 연장해 **2026-10-21 03:43:24 KST(18:43:24 UTC)**로 변경했다.

새 라이브 계약은 `Resources.displaySettings.schemaVersion=1`과 `mapLandmarks` 보존, 누락 기본값 BOSS=true/TREASURE=false/ALTAR=false, 설정 setter의 nil 인자 시 기존 값 유지, 6인자 표시 설정 RPC, 장착 무기만 표시, 휴식 노드 간격 보존이다. 자동 병합으로 끝내지 않고 저장 왕복과 호출 사슬을 검증한다.


### 기준3 추가 Maker 장애 주입 결과 — 2026-10-21 09:35~10:28 KST

제품 검증 SHA는 `be2e932d6ddf5c39f10edbe656de87b5fe32d2cb`다. 2시간 한도(11:35:38 KST) 안에서 실행했다. 09:56:27 Refresh 뒤 09:56:29 build Error0/Warning4를40초 이상 기다려 확인했다. 아래 서버 PASS와 전체 사용자 화면 검증은 구분한다. **2초 전체 경로가 미검증이므로 기준3 전체 PASS·배포 준비 완료로 선언하지 않는다.**

| 사례 / Maker 프로필 | 강퇴 없이 서버 복구 | 재접속 후 데이터·영수증 | 보고 이벤트 | 요청 시작→화면 ≤2초 | 종합 |
|---|---|---|---|---|---|
| 리그 상자1000001 / MFL21 | PASS: 실제 성공 ACK1회 유실, 확인 읽기3회1000006, ready 유지 | PASS: JOURNAL_CONFIRMED·grantReplayed=false, gold20000→23000, 동일 요청 후23000, 지급 영수증/선택1 보존 | PASS: WRITE_UNCERTAIN·1000001·ATOMIC_COMMIT_UNCERTAIN, Collector 전달 로그 | 미검증 | 미검증 |
| 튜토리얼1000001 / MFT21 | PASS: 동일 ACK 유실, ready 유지 | PASS: SELECT_SQUAD 복원, 재요청ALREADY_SAVED, TUTORIAL_PROGRESS opsjournal1건 보존 | PASS: WRITE_UNCERTAIN·1000001·ATOMIC_COMMIT_UNCERTAIN, Collector 전달 로그 | 미검증 | 미검증 |
| 초기화 우편함 / MFR21 | PASS: inbox1회1000001, 약20.7초 뒤 자동ready, 재접속 요구 없음 | PASS:13영역 의미상 완전 동일 | PASS:LOAD_FAILED→RETRY_RECOVERED, raw1000001·원인 위치 보존 | 미검증 | 미검증 |
| 신규 계정 오판 / MFN22 | PASS: 실제 canonical/legacy 각각13개의 nil/*0로 최초 생성, 초기 대원3·편성1 | PASS:13영역 의미상 완전 동일, 재생성 없음 | PASS:Maker 전용 FAULT_INJECTION_NATIVE_ABSENCE 관찰 이벤트 | 미검증 | 미검증 |

네이티브 장애는 정상 계정 업무 직렬화·인증 검사 아래 서버 요청 본문으로 실행했다. 가상 플레이어의 native UserId를 사용했으며 클라이언트 senderUserId를 위조하거나 인증을 완화하지 않았다. NEW는 과거 오판 입력인 native 부재 행을 관찰하는 시험이며, 존재하는 계정을 빈 데이터로 바꾸는 주입이 아니다. 4계정×13영역=52영역 중49영역은 재접속 전후 동일하고, 나머지3영역은 리그 보상/선택/영수증과 튜토리얼 단계·dataVersion의 예상 변경뿐이다.

**UI 한계:** maker_get_context_keys는 server_main/client 두 문맥뿐이며, 추가한 가상 계정에는 개별 client가 없다. QlJpXE의 PRODUCT_HOME Navigate 완료 후 실제 복구 안내 RPC를 별도로 전달해 비차단 안내를 확인했다(서버 발신→클라이언트 관찰:우편함37ms·리그50ms·튜토리얼30ms). 이는 원 장애 계정의 요청 시작→실제 화면까지의 측정이 아니다. 리그/튜토리얼 서버 요청 본문 반환은 각각5.516초/4.737초였다. 이 값과 안내 RPC 지연을 합성하거나2초 PASS로 바꾸지 않는다. 동일 테스트 계정을 소유한 실제 클라이언트에서 원 요청·입력 차단·안내 타임스탬프를 연결하는 검증이 남는다.

**추가 변경:** be2e932d는 기존 fixture·저장 어댑터에 Maker 전용 ACK/읽기 주입과 관찰 연결을 추가한 시험 지원 커밋이다. 신규 스키마·경제 규칙·보상 변경은 없다. 호스트 검증20개는19개(52.590초)+native 호출 경계1개(2.112초)의 별도 실행 PASS이며 한 번의20개 실행으로 세지 않는다. 실제 Published 실행은 하지 않았으며 fixture Available(:14), ResiliencePolicyLogic IsEnabled(:52~53), LiveOpsJournalStorageLogic AdjustMakerWriteAck(:166) 및 각 호출부의 환경 조건으로 차단을 확인했다.

**종료:** 10:18:47 운영 flag 저장OFF·revision4 확인, Stop/Play 재접속 뒤 Available=false/armed=false, 10:26:46 OFF 상태 ArmAccountCase/ConfigureFailureInjection 거절, 10:28:25 네 계정 loaded/ready=true·UnsafeSession=false 확인 후 Stop했다. 생성 메타64개는 이번 작업 시작본과 경로·바이트 해시 모두 동일하며 사용자 커밋 대상으로 남긴다. 운영 DB 접근·게시·push0.

**다음 업데이트/별도 관찰:** 최초 준비 세션의09:46:17 Maker Stop에서 USER_LEAVE native 저장 ACK 성공 뒤 RunSerializedSave의파괴된 _T 참조 예외2건이 있었다. 이번 네 계정 재접속에서 손실은 관측되지 않았고, 최종 세션에서는 재발하지 않았다. 강제 종료와 일반 퇴장의 정확한 후처리 경계는 별도 점검 대상으로 남기며 데이터 보존 PASS의 증거로 이 예외를 숨기지 않는다. 표시용 DTO를 CopyJsonSafe 없이 JSONEncode한 probe1건은 LEA-3001로 실패했고, 안전 복사 후 재실행했다. 제품 결함 수정으로 세지 않는다.

근거는 프로젝트 밖 `reviews/maker-four-incidents-20261021/`의 four-cases-native.json, reconnect-and-ui-rpc.json, reconnect-domain-diff.json, 20261021_101622·102151/server_main.json, host-fixture-verification.json, generated-metadata-64.json이다. 반복 원문 로그와 생성 메타 목록을 Git에 추가하지 않는다.

### 4단계 실제 검증 기록 — 2026-10-21, 후보83f2e2fe

현재 검증 제품 SHA는 `83f2e2fe37a714ef6436680f97653153984effc5`다. 아래 결과는 과거 NOT_RUN 기록을 갱신하며, 전체 배포 준비 완료 선언이 아니다. 마감은 사용자 승인으로03:43:24 KST까지 연장됐다.

- 새 빌드:02:08:10 Error0/Warning4. 롤백에서 후보 복귀 후에도03:21:16 새 빌드 Error0/Warning4를 Refresh 후40초 이상 기다려 확인했다. 구버전 서명을 참조한 캐시 오류는 내용 변경 없는 touch·Refresh로 해소했으며 추가 제품 수정은 없다.
- 실제 핵심 흐름: 로그인→3명 편성·출정→NODE 전투 승리·정상 ACK·수동 탐험 복귀→항구 탈출·최종 정산→상점 구매→시장 입찰 PASS. 실제 Navigate 전환 완료와 확정 서버 응답을 확인했다. 정산 gold21000→21914, 상점 원정 토큰400→100(300차감), 시장 입찰17590 뒤 gold4324. 유료 상품 구매·시장 낙찰/환불의 네이티브 다중 서버 시험은 아니다.
- 롤백: 후보 저장본을246으로 로드, 구버전 표시 설정 저장 ACK, 구버전 재접속 복원, 후보 재로드를 수행했다. 마지막246 저장본과 후보 재로드의13 PayloadJson 영역은 모두 의미상 동일했다. mapLandmarks 포함. 중간 차이였던 정상 성장 선택2건과 기존 Maker 전용 토큰/에너지 보충은 각각 기존 게임 경로로 설명됐다. 임의 값 수정·DB 초기화·운영 DB 접근은 하지 않았다. quarantine 별도 키와 장애 영수증 조합은 호스트 사본 검증이며 이번 native 계정에 강제 주입하지 않았다.
- 호스트 최종 six 게이트:33/33 신규 실행 PASS, Server RPC184개 목록 오류0, 시작/종료 제품 해시동일. C1 보존·C2 단회 경제·C3 관측 장애4종·C4 요청/카탈로그 범위 보호를 검사했다. C3 네 사건과 C4 장애 주입의 Maker 재현은 미검증으로 남긴다.
- 기준 측정:246에서1200초·명시 배지40회·설정4회·누락0. Get401/Set24 모델크레딧이며 ACCOUNT_INSPECTION_READ1건의 페이지 관측이 완결되지 않아 Get401은 총량 확정값이 아니다. 후보 같은1200초 측정 창은03:23:18~03:43:20이다. 최종 Get/Set·PASS/FAIL·완료 작업량은 외부 phase4-final-report.json 및 phase4-final-report.md를 따른다. 이 문서의 기준 값만으로 C6 통과를 선언하지 않는다. 역사적 C11 출정 반복 실측을 대신하지 않는다.
- 생성 메타:246 Refresh 뒤 후보 전용62 codeblock이 자동 제거돼 directory2개만 남았고, 후보 Refresh가 다시62개를 생성했다. 에이전트의 수작업 삭제·수정·복사0. 최종 경로64개는 원래 목록과 같으며 directory2개 해시는 동일, codeblock62개 해시는 변경됐다. 원본 목록과 복귀 비교는 외부 generated-metadata-to-commit.json / generated-metadata-return-audit.json이다. 사용자가 최종 Maker 생성64개를 커밋해야 한다.
- 정상 정산 전환 중 REQUEST_TIMEOUT 안내 뒤 같은 요청이 성공한 표시 현상은 다음 업데이트 목록에 기록한다. 스크립트 탐색 중 잘못된 메서드 호출/준비 전 assert2건은 검증 probe 오류로 원본 로그에 구분했으며 제품 Error0으로 숨기지 않는다.

실행 증거는 시스템 임시 reviews/phase4-bef9418a의83f2-core-flow-normal.json,246-load-save-normal.json,246-clean-credit-runtime.json,20261021_023736·024633·024838·025414·025830·031925·032249/server_main.json 및246-to-candidate-reload-comparison.json이다. 실제 PUBLISHED에서 과거 SkillSource 실패가 발생했는지는 미확인이다.

### 1단계 완료 기록 — 2026-10-20 12:02:35 UTC

`4da012e3`에서 라이브246 병합, `bae896d2`에서 설정 계약 회귀를 분리했다. 실제 six 게이트는 `547549cc`에서 236.664초 실행했으며 Server RPC184개, 호스트 선택33/33 PASS(신규 실행16·원본 로그/소스 해시 확인 재사용17), 제품 소스 변경0·목록 오류0이다. 원본은 프로젝트 밖 `reviews/stage1-live246-six-final.json`·`stage1-live246-six-run.log`에 보관한다. 등록184개를184개 각각의 실행으로 세지 않는다.

| 완료 기준 | 실제 결과 |
|---|---|
| 1 데이터·설정·영수증 보존 | 호스트 PASS, **Maker 새→246→새 롤백 NOT_RUN** |
| 2 중복 지급·이중 차감 방지 | 선택한 경제 경로 호스트 PASS |
| 3 관측된 강퇴4종 | 대표8개 호스트 PASS |
| 4 요청 예외·카탈로그 강퇴 방지 | 36개 호스트 PASS |
| 5 Maker Error0·핵심 플레이 | NOT_RUN |
| 6 같은 조건 Get·Set 감소 | NOT_RUN |

전체 판정은 **PENDING_RUNTIME_OR_UNEXECUTED**다. 호스트에서 발견한 제품 기준 위반이 없어 2단계 제품 수정 대상은0이며 새 수정을 시작하지 않았다. 3단계는 메인 WIP 처리 방침 대기, 4단계의3시간 검증 창은 아직 시작하지 않았다. 메인 WIP70경로의 작업 전후 해시는 동일하고 후보와11경로가 겹친다. 임의 stash/reset/덮어쓰기·Maker Refresh/Play·운영 DB·게시를 수행하지 않았다. Maker MCP에서 edit/map01 연결 상태만 읽었으며 빌드 성공 증거가 아니다.

별도 새 라이브 계약 검증은 무기/휴식37개, 설정 저장5개·호출10개, 병합 충돌한 숙련 보상8개가 호스트 통과했다. 설정 시험 초기 실패는 모의 Entity·클래스 바인딩 및 공백 정규화 기대의 오류였으며 로그를 보존했다. native RPC의 생략 인자 직렬화와 화면은 Maker에서 별도 확인한다. ShopProductData와 `*Reward*.csv`는 새 라이브 기준 대비 후보의 변경이 없다.

다음 업데이트 목록은 P3 항목별 부분 writer, 여섯 기준 밖의 UI 표시·잠금 예외, 전체 shadow 연결·내부 callback 증거 확대·플레이북1~10 리허설이다. 기존 UI51 감사의 미완료15행(1·3·5·16·17·25·26·27·30·31·32·33·34·35·37)은 **확정 결함15개가 아니라 검증 잔여**이며 이번 배포의 추가 차단 조건으로 올리지 않는다.

### 3단계 WIP 병합·정본 판정

Git의 실제 add/add 충돌은 `domain_load_isolation_regression.py`·`league_background_recovery_regression.py`·`presentation_repair_rollback_regression.py` 세 파일이다. CSV7개와 AccountResetOverlayUI의 이전11경로 겹침 예상은 폐기한다. 정본 카탈로그 입력 검사는205표/CSV213개 PASS이며 manifest의 자기 선언 MINIMUM205가 실제205행과 맞는다. TreasureChestRewardData의 WIP diff는 BOM3바이트뿐이고 보상 셀 변경은 없다.

| 들어온 파일/묶음 | 통합 결정 | 정본과 근거 |
|---|---|---|
| RuntimeErrorReportLogic.mlua와 짝 metadata | incoming 추가분 제외 | 기존 ResilienceReportLogic.Record/Flush 유지. WIP에는 생산 호출자·운영 flag 등록이 없고 별도 큐가 생긴다. WIP의 일반 Send는 cold 설정 Get이 가능하지만 정본은 SendCachedRaw로 보고 경로 DB0을 지킨다. |
| RuntimeErrorPolicyLogic.mlua와 짝 metadata | incoming 추가분 제외 | 기존 EventShape·ResilienceSourceLocationLogic·ClientMetric RecoveryRules 유지. 별도 정책은 위 미연결 producer만 참조한다. 고정 rule/source 계약을 두 벌로 만들지 않는다. |
| GameRequestBridgeRuntimeDiagnosticLogic.mlua와 짝 metadata | incoming 추가분 제외 | 기존 ResilienceClientMetricBridgeLogic.ReportWindow 유지. WIP 새 RPC에는 호출자·rate 행이 없다. 기존 인증·순서·크기·30초 제한을 사용하며 RPC184개를 유지한다. |
| runtime_error_reporting_regression.py | 별도 API 전용 incoming 파일 제외 | 25개 시험은 누락된 flag/rate/consumer를 stub하는 구상이다. privacy·권한·재전송·원문/dirty·busy 보호 의도는 기존 정본 시험에 매핑했다. 원본은2d 커밋과 외부 비교표에 보존한다. |
| GlobalMailComposeUILogic와 metadata·우편 builder2개 | WIP 원본 보존 | 클라이언트 작성기이며 RuntimeError 세 경로에 의존하지 않는다. 기존 template/campaign→mailglobal→Register 및 GLOBAL_MAIL_WRITE 경로는 유지한다. |
| WIP UI9개·dataset metadata·directory | WIP 원본 보존 | 후보와 내용 충돌이 없다. UI를 raw JSON으로 병합하거나 AccountResetOverlayUI를 다시 작성하지 않았다. |
| storage 시험3개 | 양쪽 단언 통합 | 원문·영수증·단회 지급·경제 쓰기 차단을 보존한다. 정책 충돌은 승인된 후보의 영역 readonly와 전경3회 읽기 뒤300초 재확인/OFF 중단으로 정리한다. |

2026-10-22 후속: 위에서 제외한 별도 실행 오류 보고의 목적(공통 화면 catch와 RPC 큐 외곽 예외 관측)은 새 큐·RPC·플래그 없이 기존 `RecoveryRules` 8개와 `ResilienceReportLogic.Record` 한 곳으로 연결했다. 예외 원문·줄 번호는 보내지 않고 catch 위치만 보낸다.

`RuntimeError*`는 출시된 타입이 아니며 들어온 추가 단위만 Git에서 제외했다. `.codeblock` JSON을 손으로 작성·수정하지 않았다. WIP의 직접 Discord 호출은 현재 필터가 SCRIPT/CAPTURED를 거부하므로 실제 발송 근거가 없고, 무조건 수용하는 시험 stub을 실제 알림 성공으로 사용하지 않는다.

**우편의 미확인 범위:** WIP 수기·대상 선택 우편에는 MailCompose 화면 트리·호출자·locale·서버의 audience/content 처리 메서드가 없다. 들어온 코드를 보존했지만 이 기능이 완성되거나 실제 발송된 것은 아니다. WIP의 audience6·수동 지도5·화면 복구14 시험은 원문을 보존하고 feature로 등록했으며 실행 미확인이다. 등록을 PASS로 세거나 skip/expected-failure로 숨기지 않는다. 이번 여섯 조건 밖의 신규 우편 완성과 UI 확대는 시작하지 않는다.

**다음 업데이트로 남긴 보고 구상:** player 생성 전 보고,12행 timeline, 예외 문자열에서 category/symbol 추출, 일부 native JSON/notice 경계의 WIP 단언과 정본의 정확한 동등성은 입증하지 않았다. 미연결 보고 체계를 새로 활성화하는 대신 이 미확인 범위를 명시한다. 비교·단언 매핑은 외부 `reviews/wip-runtime-report-canonical-audit.md`·`wip-tests3-assertion-map.md`, 우편 보존 검토는 `wip-mail-preservation-review.md`에 보관한다.

### 3단계 완료 기록 — 2026-10-20

병합 커밋은 `50c1c3d4695d62cd712f43abc42cca346e23f731`이며 부모는 후보 `1999b3884b3e157f7a5f26a52ff493683ee8e85b`와 WIP `2d77428a4e3a64abfa680ca894451b8cbb997748`다. live246은 조상으로 포함한다. WIP36경로 중 중복 진단7경로를 제외하고29경로를 유지했다. 이 중 비충돌26경로는 WIP Git blob과 동일하고 나머지3경로는 위 시험 정책 병합이다. `ui/AccountResetOverlayUI.ui`는 WIP 변경 목록에 없으며 후보1999의 blob 그대로다. CSV7개도 후보 내용을 유지했다.

| 검증 | 실제 결과 | 한계 |
|---|---|---|
| 저장 충돌 시험3파일 | Domain10 + League12 + Repair4 = 26 PASS, skip0 | 두 정책 충돌은 위 판정대로 영역 readonly·희소 자동 확인으로 정리. standalone Repair의 역사적 a23 기본값은 현재 live246 근거로 사용하지 않음 |
| 정본 보고·인증 경계 | producer3 + client2 = 5 PASS, skip0 | 호스트 포트 기반이며 실제 Oracle/Discord 수신 검증 아님 |
| 우편 보존 | 기존 v1·미수령·영수증 왕복1 PASS | UI template/campaign 필드 시험1 ERROR: fixture의 `_OperatorCommandWaitLogic` 로드 누락으로 우편 처리 전 중단. 제품 실행 결과 미확인 |
| 구조·카탈로그 | 구조 계약915 scripts / 13 payload owners / 40 screens / 108 contracts PASS. 정본205표/CSV213개 PASS | Maker 빌드와 구분 |
| 여섯 완료 기준 호스트 게이트 | 33/33 PASS, 실제 Server RPC184개 | RPC184개는 호출점 목록 수이며184개를 Maker에서 실행했다는 의미가 아님 |
| Maker·비용 | NOT_RUN | 신규→246 로드·저장·재로드→신규, Error0·핵심5흐름, 같은 시나리오 Get/Set 감소는4단계에서 확인 |

six 게이트는 위 병합 SHA에서 14:00:54.762~14:08:58.588 UTC에 실제 실행했다. sourceSha256은 시작/종료 모두 `eb606de40d4435523a4158b93515e7b42c211217f9da5b58a8ef2e164f2619e8`로 같았다. C1 호스트 보존·C2 단회 경제 처리·C3 관측 장애4종·C4 실패 범위 제한은 호스트 PASS다. C1의 Maker rollback과 C5/C6이 없으므로 전체 상태는 `PENDING_RUNTIME_OR_UNEXECUTED`이며 배포 준비 완료가 아니다. 근거는 외부 `reviews/phase3-live246-six-final.json`, `wip-tests3-merge-final-evidence.json`, `merge50c1-canonical-report-evidence.json`, `merge50-mail-two-run2-evidence.json`, `wip-merge-preservation-final.json`이다.

**다음 업데이트/미확인:** 우편 UI fixture 의존성 정합과 새 대상 선택 우편의 미연결 부분을 남긴다. (2026-10-21 후속: 수기·대상 선택 우편, 신규 지급 종료, 수동 지도 배치·상태 복구를 연결했다. 아래 「WIP 보존 기능 완성」 참고.) WIP 원문 `manual_state_recovery_regression.py:328`의 EOF 빈 줄 때문에 전체 `git diff --check`에는 경고1건이 남았고 원본 보존·코드 동결에 따라 고치지 않았다. 앞선 실행 준비의 catalog 미등록/빈 state파일 누락은 테스트0개에서 중단된 도구 오류로 별도 보존했으며 PASS 수에 포함하지 않았다.

현재 RootDesk는 mlua915개, 짝 codeblock853개로 부족62쌍이 후보1999와 동일하다(당시 기록. 2026-10-22 현재는 mlua 914개·codeblock 914개로 부족한 쌍이 없다). `.codeblock`을 손으로 생성하지 않았으며 Maker Refresh 후 등록·빌드는 아직 확인하지 않았다. 메인 파일·체크아웃·운영 DB·게시·push를 변경하지 않았다. 통합 결과 기록 뒤 최종 SHA로의 **사용자 체크아웃 완료를 기다리며**,4단계3시간 창은 아직 시작하지 않는다.

### WIP 보존 기능 완성 — 2026-10-21

3단계에서 원문만 보존한 두 묶음을 연결했다. 우편: 서버 `GlobalMailCampaignLogic.RegisterWithOptions`(대상·수기 사본 검증)·`ResolveAudience`·`EndNewAccounts`, 저장 검증의 새 선택 필드 타입 검사, 운영 명령 `MAIL_GLOBAL` 4인자·`MAIL_END_NEW`, 운영 화면 작성기·첨부 선택·`EndNewButton`과 locale. 수동 탐험: `RefreshMapLayout`(지형·탈출 카드·랜드마크 재배치), 배율 부모를 따르는 `LayerRect`·`BorderHit`, 상태 거절 시 `PauseStateRecovery`→재조회/본부 복귀 선택, 종료 파티 정산 복구, 침식된 보스 자리 표시 차단. 저장 형식은 캠페인 행의 선택 필드 두 개만 추가했고 기존 행은 그대로 읽는다(구형 행 호환 시험 포함). 혼합 배포·롤백 중 구버전은 대상 제한·종료를 무시하므로 해당 기능은 전 인스턴스 배포 뒤에만 쓴다. 호스트 시험 결과와 Maker 확인 범위는 해당 커밋 보고를 따른다.

2026-10-22 리뷰 후속: 상태 복구 분기를 미니게임 완료·전투 재생 확인·보스 준비 전용 복구 뒤로 옮겨 미니게임 원정 ID 검사를 유지했고, Load/Detail 실패 뒤의 도달 불가 분기를 지웠다. `EndNewAccounts`는 `PAYLOAD_TOO_LARGE`를 재시도하지 않고, 서버 종료 정산 복구는 `manual.stopReason=SETTLEMENT`를 함께 기록한다. 직접 작성 본문은 운영 화면 폼 전용이다(콘솔은 큰따옴표를 지워 JSON을 전달할 수 없음). 탐험 상태 복구·지도 배치 서술을 부록 10·12·16, 상태 매트릭스, 아키텍처 가이드에 반영했다.

### 4단계 시작·빌드 차단 — 2026-10-20

사용자 체크아웃 `bef9418a262c7243e55a57425fc982d8b5514428` 확인 후 **14:43:24 UTC에 시작,17:43:24 UTC에 마감**한다. 사용자 보고의23:41:49 build Error0과 달리 실제 MCP가 반환한23:42:16 최신 집계는 Info2374 / Warning4 / Error63이다. 원본을 보관하고 Refresh1회 후에도 같은 시각·건수임을 확인했다. Play는 시작하지 않았고 로그인·출정·정산·상점·시장·비용·Maker 롤백은 모두 미검증이다.

필수 C5 빌드 오류만 격리 후보에서 정리한다. 운영 UI5개의 `_T`→helper `table` 불일치는 선언한 `RequestWaitScope` 하나로 읽기·변경 대기 슬롯의 소유자를 통일한다. 복사·재전송·업무 정책 변경은 없으며 helper의 table 계약을 유지한다. 외형의 일반 snapshot 요청3곳은 기존 기본값0을 명시하고, 스타터 조회2곳은 기존 bridge 구체 타입을 명시한다. `SendPresetSave(2)`의 복구 조회 상한은 유지한다. SharedStorage의 페이지 호출2곳은 실제 소스가 이미2인자이지만 Maker 로그가1인자 구형 서명을 참조한다. 정본 MasterDataValueLogic의 주석만 갱신해 다음 체크아웃·Refresh 때 재검사되도록 하며 페이지 처리 본문은 바꾸지 않는다. Maker에서 Error0을 다시 확인하기 전에는 이 수정의 빌드 통과를 주장하지 않는다.

메인은 tracked 변경 없이 사용자 Refresh가 생성한 **codeblock62 + directory2 = 64개**만 untracked 상태다. 경로·바이트·해시는 외부 `reviews/phase4-bef9418a/generated-metadata-to-commit.json`에 보존했다. 두 directory는 `RootDesk/MyDesk/Champions/Application.directory`·`RootDesk/MyDesk/LiveOps/Domain.directory`이며64개는 사용자가 후보에 커밋한다. 에이전트는 삭제·수정·복사·체크아웃하지 않는다. 구버전 전환 전에 이 메타데이터도 사용자 책임으로 보존·정렬해야 하며, untracked 신버전 메타데이터가 남은 상태를 정확한 구버전 실행으로 판정하지 않는다.

현재 Maker는 map01/Edit, group D3vBO/world ce68c2b7c6484eaa9b7651ffbf40fccb와 일치한다. MCP 설명의 Maker User/Global 로컬 저장소와 네이티브 실행 환경 검사를 근거로 테스트 환경을 확인하되, 초기화 도구는 실행하지 않는다. 공개 계정/운영 DB·게시·push는 금지다. 기존20분 driver의 제거된 API·완료 추정을 그대로 재사용하지 않으며 실제 Navigate와 확정 결과로 판단한다.

### 4단계 abfe 실행·카탈로그 표현 차단 — 2026-10-21 01:09 KST

사용자가 `abfe28bee9ef1c96d90e63eae556d08af22f8e01`로 전환했다. 메인 tracked 변경0을 확인했다. 사용자 touch·Refresh 뒤의00:44:34 MCP build는 **Error0 / Warning4 / Info2336**이며 변환 오류도 없었다. 경고3건은 string.match의 캡처 다중 반환·string.gsub의 사용하지 않는 두 번째 반환값 대입 경고다. 나머지 TrackChildSkillMutation은 현재 선언·콜백·호출이 모두4인자이고 반환형table이며 인자 누락이 아니다. 이전void 서명 캐시 가능성은 있으나 실제 런타임 반환 경계는 미검증이다. 반환값을 제거하거나 업무 코드를 바꾸지 않았다.

00:59~01:09 Maker 실행에서 로그인은 PASS: LoadComplete/LoadSucceeded/RequestReady=true, UnsafeSession=false, 사용자1명, MakerPlay=true·PublishedPlay=false와 PRODUCT_HOME 전환을 확인했다. 시작 카탈로그 오류2건이 있어 전체 runtime Error0은 아니다. `OPEN_DUNGEON_EXPEDITION`의 전환 완료·정상 GetDispatchData·유효한 대원3명 선택까지 확인했지만, SetSquad는 DATA_RULE_INVALID로 거절돼 **출정 FAIL**이다. 정산·상점·시장 및20분 비교·새→246→새 왕복은 아직 미검증이다.

첫 실패는 SkillSourcePresentationFallbackData의1행이다. 디스크4개 SkillSource CSV는 live246과 동일하고 정적 검증은 통과했지만, native GetCell의 fallbackKey/animationRuid/reference/slot/frameCount에는 CSV 바깥따옴표가 값으로 남았다. 따라서 `"5"`가 숫자가 아니고 `"caster"`가 허용 slot이 아니어서 SkillSourceCatalogLogic이 실패하고 CHARACTER 기능 차단이 SetSquad까지 적용됐다. 유저 데이터 손상으로 처리하거나 강퇴하지는 않았다.

필수 C5 복구를 위해 **해당 CSV1개만** 최소 인용으로 정리했다. 실제172행×5열의 논리값·순서 완전 동일, UUID·저장 ID·RUID·수치 변경0, manifest 행수 변경0이다. 모든 셀에 쉼표·개행·따옴표가 없어 인용이 필요 없고,14162→12442바이트로 바깥따옴표만 제거됐다. 범용 parser·다른 CSV·원문 계정·메타데이터를 변경하지 않았다. 기존 DATA_EDIT_HERE.md에 native 읽기 제한을 기록했다. 새 SHA의 사용자 체크아웃·Refresh·실제 GetCell/카탈로그/출정 재검증 전에는 해결 PASS가 아니다.

Play를 Edit로 종료했다. 초기 세션의 native 비용 로그는 보관했지만 정상20분 C11이 아니므로 비용 감소 근거로 사용하지 않는다. 이전 MCP 도구 응답으로 위 관찰을 확인했지만, 대용량 원문 저장 요청이 64000바이트 제한으로 거절된 사실을 후속 파일 점검에서 발견했다. 따라서 이전 latest-build/01~09 JSON 파일을 보관 근거로 인용하지 않는다. 현재94d01 세션은 분할 저장 후 `reviews/phase4-bef9418a/94d01-runtime-through-0142.json`의 로그1902개·SHA256을 실제 재독해 확인했다. CSV 논리 동등성 근거는 `reviews/phase4-fallback-quote-minimal-feasibility.json`이다. 최초17:43:24 UTC 마감은 유지한다.

### 4단계 94d01 재검증·연출 카탈로그 경계 — 2026-10-21 01:40 KST

94d01 체크아웃의 CSV를 Refresh 후 실제 실행했다. build 로그는00:44:34 그대로여서 이번 Refresh 뒤 새 빌드 PASS로 판정하지 않는다. 01:24:47 SKILL_SOURCE_READY(rows357/animations694/fallbacks172), STARTUP_CONTENT_OK, LOAD_OK를 확인했고, 유효한3명 SetSquad→StartRun→OPEN_MANUAL 전환이 실제 성공했다. 현재 후보에서 로그인·출정 PASS이며,01:30:31 서버 전투 승리/XP84 누적은 정산 지급 완료의 증거가 아니다.

전투 START_COMBAT의 성공ACK가 클라이언트에 도착했지만01:40:04까지 screen=NODE·phase=COMMAND:START_COMBAT·SessionActive=true였다. 요청 ID/intent/epoch가 모두 일치하고confirmed=true·expired=true인데 recovery의 Visible이 MANUAL_DUNGEON만 허용해 정상 전투 NODE 응답을 소유권 이탈로 소비한다. 핵심 전투→탐험/정산 흐름이 막히므로 C5 기준 위반으로 최소 수정·회귀 대상에 한정한다. 정산·상점·시장과 matched Get/Set·Maker 롤백은 아직 미검증이다.

라이브246과9/26의10766e8c5는 fallback CSV(14162B·172행)와 엄격한 slot/RUID/frame 검증이 동일하다. 같은 GetCell 값이면 row1에서 전체 SkillSource 로드가 실패한다. 그러나 과거 PUBLISHED의 실제 GetCell·로그를 조회하지 않았으므로 **라이브에서 실제로 실패했는지는 미확인**이다. 조건부 영향은 일부 legacy unique_first_job 연출/이름/아이콘 및 passive 분류이며 모든 현재 스킬·신규 대원·전투 효과 전체의 장애로 확대하지 않는다. 당시 readiness는 SkillSource typed owner를 필수로 묶지 않아 현재 후보의 전원 SetSquad 차단과도 다르다. 근거는 외부 phase4-skill-source-live246-history.md의 정확한246 경로·행에 보관했다.

CSV 교정만으로 닫지 않고 C4를 별도로 수정했다. SkillSourceData의 ID·kind·maxLevel·levelFacts와 실제 전투/경제 규칙은 엄격하게 유지한다. Visual/Animation과 PresentationFallback은 각각 전량 검증 후 캐시를 공개하며 실패 시 연출만 제한한다. manifest의 정확한3개 연출표와 readiness 결과는 PRESENTATION/CATALOG_INVALID로 보고하고 SetSquad·StartRun·ClaimResult·시장 업무의 진입 검증을 막지 않는다. 저장 형식·재화·영수증·DB호출 추가0이다. C4 호스트19개 전체+추가2개 선택, 기존 연출3개를 통과했다. 실제 ValidateCaller 진입 경계의 증거이며 경제 지급 실행 또는 최종 Maker PASS를 대신하지 않는다. sourceMap39규칙/28레이블을 기존 생성기로 갱신했다.

다음 업데이트/미확인: 최초 연출 로딩 중 동시 호출의 legacy 빈 icon 캐시 가능성(정적 위험·미재현), 실패 연출 캐시의 동일 세션 재검증/해제 미지원. 이번 기준 밖의 연출 기능 확장은 하지 않는다. 마감17:43:24 UTC와 운영 DB·게시·push 금지는 유지한다.

### 4단계 C5 정상 전투 응답 수정

ManualRequestRecoveryLogic1파일에서 실제 NODE 화면의 COMMAND:START_COMBAT 요청에만 전투 준비 소유권을 기록한다. 같은 session·epoch·run을 유지할 때만 정상 응답/해당 복구 snapshot을 소비하며, 다른 화면·다른 run·WAIT·preparation 없는 요청·퇴장 이후 응답은 계속 거절한다. 원 명령 재전송이나 서버 경제 변경은 없다. 실제 event decoder→presenter→policy→START_MANUAL_REPLAY 경계를 포함한 기존 회귀20/20 PASS(2.291초)이며 최종 Maker 재검증은 사용자 체크아웃 뒤 수행한다.

94d01 Play는01:46:20 Edit로 종료했고 tracked diff0이다. EPHEMERAL_LEAVE_ABANDON 경로는 기록됐지만 USER_LEAVE 저장ACK는 확인하지 못했으므로 퇴장 저장 성공으로 세지 않는다. 신규 후보→246→신규 Maker 왕복과 matched Get·Set 감소는 아직 미검증이다.

## 과거 진행 기록 — 위 최신 범위로 대체

2026-10-20 19:03 진행률 보고 정정: 대화에서 반복한 "65%"는 이전 보고와 같은 분모·종료 기준으로 산정하지 않았으므로 철회한다. 아래 개별 PASS와 커밋 수는 배포 완료율이 아니다. 11:15 보고(`4ad7bb270`) 이후 RLS206쌍/전환 제거와 manifest 정합, P3 부분 writer 제외, 우편/초기화 로그인 오류 분리, 백업·확정 후 후처리 복구, 시장 주기 예산/90·180초 전환, 튜토리얼·리그 대표 저장/구버전 왕복 검증, 다수 UI 실제 응답 소비/종료 예외 수정을 진행했다. **전체 B3/C 최종 통과·clean feature/live4 통합·Maker 롤백/크레딧/런북 리허설은 여전히 미완료**다. 기존 범위 안에서도 개별 예외 검증을 반복 보강하며 통합 전환을 늦춘 점을 작업 관리 문제로 기록한다. 현재 수정 중인 연맹 응답, UI15, UI 보고 연결만 우선 마감하고, 다음 묶음 착수 전에 원래 필수 잔여 항목과 기존 실행 근거의 연결 부족을 구분해 고정한다. UI37은 읽기 조사만 했으며 제품/시험 변경은 없다. 새 권한이나 필수 게이트 면제를 뜻하지 않는다.

2026-10-20 사용자 현황 보고 요청 시점. 아래 상태는 원 지시의 P0~P7 명칭을 따른다. 보유 카탈로그 호환 보완을 내부 작업에서 P6라고 부른 기록은 원 지시의 **P6 Shadow 검증** 전체 완료를 뜻하지 않는다. 새 범위를 추가하지 않고 기존 분류표·업무군·51개 UI 소유자와 필수 검증만 마무리한다. **전체 배포 준비는 미완료**이며 Maker·라이브 배포·운영 DB 접근은 현재 수행하지 않는다.

| 지시 | 상태 | 구현·근거 / 남은 일 |
|---|---|---|
| P0 분류표 확정 | 완료 | 77행 코드 대조와 대처 분류. 구현 변경에 따른 위치·회귀 연결 최종 갱신은 B/C에서 수행 |
| P1 관측·보고 | 진행 중 | 구조화 이벤트, 원래 로드/준비 상태, 위치·업무 fingerprint, 무DB 전송, 형식 수집 구현. 16종 이벤트와 counter/fingerprint의 로컬 HTTP 전달·장애/429/재시작·중복 및 채널별 OFF 검증 PASS. 실제 Oracle 전달·Discord 수신·운영 리허설 미실행 |
| P2 즉시 위험 제거 | 진행 중 | 격리 원문 백업·동결 codec 사전·메일/bootstrap/로그인 대기 보완. 사용자 축소 지시에 따라 전체 RLS/last-good 전환은 제거하고 정본 오류를 기능별로 제한한다. 관련 장애 주입·Maker 검증 남음 |
| P3 관대한 읽기·영역 보호 | 진행 중 | 이번 배포는 core7 영역/물리 키/의존 업무의 쓰기 차단·원문 보존·표시용 안전 조회까지다. 항목 단위 부분 writer와 관련 전용 시험은 차기 업데이트로 분리하여 후보에서 제거했다. 제외 후 관련 호스트68 PASS, Maker는 미실행 |
| P4 쓰기 경로 2초화 | 진행 중 | 동결 payload·저널 기반 공통 복구, 리그 상자·유료·시장·우편 등 호스트 회귀. 실시간 인계 후 runtime 마무리 보강 중. 모든 업무 후속처리·UI51 경로·실제 p95 검증 미완료 |
| P5 격리 해제·운영 수리 | 진행 중 | 권한·감사·원문/세대 대조·원자 수리·동일 세션 해제 및 운영 UI 구현. 허용 recipe는 설정·구형 terminal 등 고정 범위이며 임의 경제 금액 수리는 제공하지 않음. 수리 범위 정합과 Maker 리허설 남음 |
| P6 Shadow 검증 장치 | 진행 중 | shadow/enforce 분리 플래그와 로그 전용 거부 회귀 구현. 새 검증 전체의 shadow 연결과 ON/OFF 교차·Maker 확인 남음 |
| P7 측정·문서 | 진행 중 | 변경 전 20분 계측 및 a23/후보 시장 가상20분 동일 입력 비용 비교 완료. 조용한 활성 서버의 주기 Get 증가를 별도 명시했다. 최종 통합 SHA의 C11·주요 요청 p95·Maker 시작/메모리 측정 미착수 |
| 추가 A 비율 경보 | 진행 중 | 분모·비율·관측공백·시장 즉시/3회 경보·30분 집계 구현/호스트 확인. 승인 수치의 출처 최종 대조, 실제 전달·배포 후 2시간 감시 미실행 |
| 추가 B 배포 게이트 | 진행 중 | 실행 명령·코퍼스·지문·카탈로그 diff·a23 호환 검사 기반 구현. 합성4입력/13영역/36형식 및 신규→저장→재접속 호스트 검증 PASS. 최종 전체 명령 성공 및 모든 요구 경로 증명 미완료 |
| 추가 C 장애 주입 | 진행 중 | 실제 Step을 쓰는 Maker 전용 RAM 도구와 UIWait SDK 검사기 구현·호스트15회귀 PASS. 제품 RPC 전체를 RAM으로 바꾼 도구는 아니며 전수 업무/화면·Maker 대표 재현은 미완료 |
| 추가2 런북·일괄 배포 | 진행 중 | 기존 Release_Runbook에 등급·플레이북10개·스위치·롤백·공지·체크리스트 확장. 일부 stale 문구 최종 교정, 실제 플레이북·새→a23→새 롤백 리허설 미착수 |
| 추가3 플레이 중 강퇴·대기 | 진행 중 | terminal/예외 전수 표, 업무별 복구·UI51 조사, 대표6916 호스트 회귀. 일반화 후속처리와 잔여 UI·전체 C 실행 남음 |
| 추가4 및 4-보완의 시장 주기정산·배지 | 진행 중 | 서버별90초·무접속skip·CAS충돌skip·메모리 배지·3회/즉시 경보·30분집계 구현과 호스트 회귀. 실제2서버/구버전 혼합·Maker 비용 측정 미착수 |

항목 단위 부분 저장(P3)은 차기 업데이트로 분리했다. UI2·7·18/19·22·23·30·38·41·45·46·47·48·49, UI50~51 운영 경계와 Champions 공유 쓰기의 전용 구현·호스트 회귀를 마쳤다. Diamond membership publication과 필수 RESET 인박스 읽기·동일 영수증 후처리의 전용 호스트 검증도 추가했다. 원 전송 bytes가 없는 cold RESET UNKNOWN은 저장된 결과로 증명되는 단계만 완료하고 보호를 유지한다. 백업 준비와 로그인 중 정산의 자동 재개는 각각20·14개 호스트 회귀를 통과했다. 전수 handler 단계별 증거는 계속 마무리 중이다. 상세 보유 정의 제거 후 관련 호스트108건과 수동/자동 출정의 동일 런타임 활성화 복구를 확인했다. 전체 UI 목록의 통합 회귀·축소된 배포 범위의 B3/C·Maker와 문서 최종 정합은 남아 있다. 개별 회귀 PASS나 공통 deadline 연결을 전체 배포 PASS로 확대하지 않는다. 기존 허용 범위 밖의 기능·최적화·전역 리팩터링은 추가하지 않는다.

축소 후 초기 B3 정적 점검(`reviews/after-evidence-link-scan.json`)에서 정본205표/CSV213개 입력 검사와 sourceMap 검사는 통과했다. 발견319개 진입점은 모두 목록에 등록했고77분류 모두 실행 fixture를 연결했다. 당시268개 진입점의 개별 `testIds` 연결과 다수 정책·장애 단계 근거가 미완성이어서 B3는 FAIL이었다. 이후 공통 저장·상점·챔피언십·보고·우편 근거를 보강했지만 전수 증명은 아직 미완료다. 이는 해당 코드가 모두 고장났다는 판정이나 기존 테스트가 전혀 없다는 뜻이 아니라 필수 검증 연결의 잔여 범위다. `--scan-only`의 NOT_RUN을 실행 실패나 PASS로 세지 않으며 최종 고정 소스에서 전체 실행을 완료해야 한다.

UI51 실제 소유자 감사에서는 선택 경로의 요구6축을 모두 확인한 행이24/36/42/50의4행, 일부만 확인한 행이47행이었다. 이 수치는 테스트 개수나 구현 완료율과 다르며 모든 하위 업무·예외 종류를 포함하지 않는다. 기존218 case의 소유자 연결과 신규9·기존 미등록28 case를 중앙 목록에 연결했지만 `C_CLIENT_WAIT_ALL`은 미완료로 유지한다. 레벨업 알림 타이머 예외는 red 재현 후 수정했고, 공통 client wait·공용 overlay·별도 live-auto parity의 세 파일에서 각각51·98·14개 회귀가 호스트 통과했다. 원문 감사와 각 축의 부족 근거는 프로젝트 밖 `reviews/client-wait-51-evidence.md`·JSON에 보관한다.

P2 분류1·10 잔여 보완: `PLAYER_ID_MISSING`은 네이티브 ProfileCode가 실제로 생길 때까지 메모리만 관찰하며 저장소 조회·임의 신원 생성 없이 보호 상태를 유지한다. LIVE_RELOAD가 켜지고 기존 업무 경계가 안전할 때 원래 로드를 한 번 재개한다. ACK된 로그인 뒤 내부 쓰기 횟수 기준을 넘으면 `WRITE_BUDGET_EXCEEDED / LOGIN_WRITE_BUDGET_EXCEEDED`를 기록하고 로그인을 유지한다. 관측 함수/보고 예외도 준비 상태를 되돌리지 않는다. 이 경보는 플랫폼 오류1000005와 다르며 실제 저장 실패의 보호·재확인 정책은 유지한다.

RLS206쌍 제거와 P3 부분 저장 제외를 반영한 잔여 예상은 **구현·호스트 통합12~20시간 + clean feature/live4 통합 뒤 Maker 장애 주입·롤백·플레이북·크레딧 실측4~8시간, 합계16~28시간**이다. 확정 일정이 아닌 순수 작업시간 추정이며 새 범위는 추가하지 않는다. 전수 근거 연결, 통합 충돌·검증 결함·Maker 실패에 따라 늘어날 수 있다. 승인 대기·배포 직후2시간 감시·장기 fingerprint VERIFIED 관측 기간은 별도다. 최종 C11 자체는20분이지만 준비·로그 대조·퇴장 저장 계측을 포함해야 한다. `feature/live4` e2ac2768과 후보 a06af5a7의 커밋만 비교한 merge-tree에서는 DB명세·DataSetManifestData·SkillProjectionDomainLogic·test_catalog 4파일 충돌을 확인했다. 메인 폴더의 미커밋 변경은 이 예비 비교에 포함되지 않았으며 수정하지 않았다.

잔여 증거 연결: 백업 분류4와 로그인 정산 분류11을 포함하여77행 모두에 실행 가능한 leaf/loader 회귀를 연결했다. 연결 수를 전체 정책 완료율이나 Maker PASS로 해석하지 않는다. 기존 조회 RPC6개 외에 Diamond3개와 대원·시설 등17개 진입점은 `793e6bf8`에 연결했다. 후자의 경제 진입점12개는 flag·rollback·credit 정책36개가 미확인이어서 `UNREVIEWED`로 남긴다. 공통 진입점23개의 감사에서는14개 진입점·39개 단계에 실제 지원 입력 증거를 연결했고, 정책75·단계76·실행근거 없는 진입점9개는 미완료로 유지했다. 전체319개 handler의 단계별 검증은 계속 진행 중이다. 공통 저장 결과 확인30건, 리그 백그라운드12건, 크레딧 통합32건, 요청 수명17건, 계정 묶음12건은 호스트에서 다시 통과했다. 요청 예외는 자동 저장 재개 예외 뒤 복구 증거를 조기에 지우던 결함의 red 재현을 포함해14건 PASS다. 현재 묶음 읽기 예산6건·코덱 오류 격리5건·아카이브 원인 보존5건, 기존 history capacity7건·400회 수령을 포함한 backlog4건도 통과했다. 공통 자동저장·전체 저장 진입점4건과 현재 bootstrap 크레딧 probe의 신규/저장/냉시작1건도 PASS다. 기존 fixture의 이동된 helper/API와 자동 복구 정책을 정합시킨 결과이며 전체 B3 실행 완료나 SDK 청구 실측은 아니다.

분류28~32의 actual Core/paid ledger 회귀7건에서 신원·원장 모순 입력의 원문·경제 쓰기 차단과 정상 대표 사본의 조회1회/쓰기0을 확인했다. `b729d40c`는 구형 영수증의 이미 기록된 owner/purchase 식별자 충돌을 덮어쓰던 경로만 거절하며, 누락 필드의 기존 보충·정상 형식·금액·키는 유지한다. 유료 복구4건과 실제 a23 계정 호환4건도 호스트 PASS다. 후자는 기존 설정 보정·quarantine·상자 왕복 범위이며 Maker 전체 롤백 리허설을 대체하지 않는다.

P2 분류8 보완: 전역 캠페인 조회 실패·stale·손상은 개인 우편 원문/claimed/delivered를 유지하며 로그인은 계속한다. 캠페인 수령은 기존 fresh registry 검사로 차단되고, 기존 주기에서 정상 공유 상태가 확인되면 같은 접속에서 미수령 철회를 저장한다. 데이터 손상에 계정별 재시도 루프를 만들지 않으며 RECHECK OFF의 복구 중지와1000005 최소60초 간격을 검사했다. 호스트 `campaign_revoke_regression.py` 28건 PASS(59.136s), collector22건 PASS(0.990s), a23 실제 shared validator/encoder→현 reader 왕복을 포함한다. 이 a23 검사는 공유 캠페인 문서 경계이며 Maker 전체 계정 롤백 리허설을 대체하지 않는다.

C 공유 메일/inbox·후처리 근거: `shared_mail_continuation_regression.py` 신규7건 전체 PASS(26.532s), 기존 캠페인7건 선택 실행 PASS(16.721s), 필수 RESET inbox3건 선택 실행 PASS(23.127s). 신규 시험은 실제 우편/UoW/coordinator·쓰기 파이프라인·확인 읽기와 합성 native RAM 포트를 연결한다. 일반/고정 본문 운영우편의 배송·수령 결과 불명, 미반영·불완전 ACK, 확인 읽기 실패, 공유 ACK 유실·다른 배송의 동시 추가, OFF/closing에서 원문과 보호를 유지하며 같은 세션의 기존 폴링으로 재개한다. 운영우편의 `MAIL_DELIVERED`/`CLAIMED` target receipt 원문과 단회 지급도 대조했다. 일반 inbox/캠페인 장애는 해당 우편만 제한하고, 필수 RESET inbox가 불명이면 승인된 경제 보호 shell을 유지한 채 같은 owner의 인박스 재확인 뒤 완료 훅·지급을 반복하지 않는다. JSON/시계/entity/카탈로그·payload 수집 및 운영 감사는 명시 포트이며 실제 MSW 과금·Maker/라이브 접속·모든 우편 첨부/SKU·모든 RPC의 B3를 포괄하지 않는다. 새 제품·스키마·저장 호출 변경은 없다.

분류8 비용: 정상 경로 추가 native Get/Set0이다. 합성 v1 mailbox의 복구1회는 Get1(1 credit), TransactSet1·2키·771bytes(4 Set credits)였다. 원문은 외부 `reviews/mail-registry-recovery-credit.json`에 보관했다. 이는4KB 단위 모델이며 SDK 실제 청구 잔고가 아니다. 일반 장애1회 확인 비용은 head와 cold history 페이지 각각의 `max(1, ceil(valueBytes/4000))` 합이며 일시 native 읽기 재시도는 키당최대3회다. 복구 저장은 변경이 있을 때만 기존 우편/저널의 원자 저장 비용을 쓴다. 기존 서버 주기 공용 조회와 계정별 복구 조회를 별도 집계하며, history 페이지 수가 다른 계정에 예시의1Get을 상한으로 적용하지 않는다. 주기 복구가 계속되는 동안 세션 총비용의 유한 상한을 주장하지 않는다.

B1/B2는 개인정보 없는 입력 형식 수집과 합성4입력/13영역/36형식 검증까지 구현했다. 기존 계정의 League만 누락한 입력은 실제 bootstrap과 냉시작에서도 RETURNING을 유지하고, 누락영역 쓰기0·강퇴0·기존12영역의 경제/영수증 동일을 확인했다. 누락된 저장 회귀5파일의21검사도 등록 후 통과했다. 코퍼스는 실제 관측 라이브 형식0개인 합성 범위이며 Maker 및 전체 구버전 왕복을 대신하지 않는다.

시장 비용 기준은 사용자 승인에 따라 **유저별 변동 비용 증가 금지 + 서버별 고정 주기 예산**으로 구분한다. 접속자가 있는 서버에서 주기 읽기는90초당 최대1회, 무변경 Set0이다. 읽기1회 약3크레딧 가정에서 서버당 정상상태 Get은2/분이며, 운영 화면에서 `RESILIENCE_MARKET_SLOW_POLL_ENABLED`를 켜면 카탈로그의180초를 선택하여1/분으로 줄인다. 기존 플래그 캐시를 사용하므로 선택 자체의 추가Get/Set은0이다. 호스트 V1 가상20분에서는90초14회/42크레딧,180초7회/21크레딧을 확인했다(시작 지연을 포함한 유한 창).

서버마다1명일 때 기존 배지 요청을 분당 b회, 나머지 Get을 O라고 하면 기존 O+6b, 후보90초 O+2,180초 O+1이다. b=2인 비교 시나리오는12→2/1로 감소하지만, b=0이면0→2/1로 증가한다. 배지는 이벤트 기반이므로 모든1인 서버에서 총합이 감소한다고 주장할 수 없다. 감소 기준은90초에서3분당1회 초과,180초에서6분당1회 초과다. 상세 계산과 호스트 범위는 DB_Optimization_Summary의 시장 주기 절에 기록한다. 이 승인과 국소 시험은 전체 B_NORMAL_CREDIT_ZERO 또는 Maker P7 통과가 아니다.

중앙 검증 목록에는 리그 실제 RPC·퇴장 뒤 bootstrap 저널 정산·시장 공유 후처리·공통 정책의 범위 증거를 `be44156d`로 반영했다. 이어 UI 소유자 예외/종료20개와 시장 주기/플래그10개를 연결했다. 각 사례는 실제 실행한 메서드·호스트 포트·구버전 범위를 기록하며, `C_CLIENT_WAIT_ALL`과 전체 정상 비용은 여전히 미완료다. `43d7adfc`와 clean commit `feature/live4@e2ac2768`의 병합 사전 검사에서도 DB명세·DataSetManifestData·SkillProjectionDomainLogic·test_catalog의4파일 충돌을 확인했다. 메인 미커밋 변경은 합치거나 수정하지 않았다.

### RLS 제거와 제거 전 측정 이력

최신 사용자 지시에 따라 전체 RLS206쌍·인덱스·repository·revision 전환·typed cache 사본·생성기를 후보에서 제거했다. 첫 제거 묶음은427파일6,468,179bytes이고, 이후 상세 보유 정의466행657,445bytes와 전용 fallback도 별도 커밋으로 제거했다. 현재 `GameDataRepositoryLogic`은 네이티브 정본 표를 직접 읽으며 전체 옛 카탈로그로 전환하지 않는다. 저장 문자열 해석에 필요한 동결 codec ID·별칭 사전은 7코덱/1,207행만 유지한다. `DataSetManifestData` self 선언은 MINIMUM 205이며 현재 선언수205와 일치한다. 카탈로그 오류는 CATALOG_INVALID와 기능별 제한으로 처리하고, 배포 전 현재 CSV·typed owner·교차 참조 검사를 수행한다. 아래 숫자는 **제거 전 비교 이력**이며 현재 제품 크기·시작 비용·배포 성공 근거가 아니다.

제거 전 조사에서는 **RLS_ CSV206개 + userdataset206개 =206쌍**을 확인했다. 최종 제거 전 재측정의 CSV는 **6,024,736 bytes**, wrapper **109,281 bytes**, 합계 **6,134,017 bytes**(약5.85MiB), CSV41,564행이었다. 표시12개 제외 비교 후보는 CSV5,225,570bytes·32,177행이었다. private145/public61·typed validator64개·cache owner78개였으며 사용자 언급208쌍과 구분했다.

전체 복사는 잘못된 candidate를 같은 검증 리비전의 전체 카탈로그로 대체하려던 이전 설계였다. 저장 해석용 사전과 다른 목적이므로 전체206개와 상세 보유 정의466행은 이번 배포에서 유지하지 않는다. 없어지는 정의를 추정해 계정 원문에 저장하지 않고 관련 영역의 기존 보존 경계를 사용한다.

이전 비교에서는 표시 계열12개를 제외한 후보를 호스트에서 측정했으며, 당시 파일을 제거하거나 최소 집합을 입증하지 않았다. 이 후보도 현재 채택하지 않는다.

| 호스트 Lua, 실제 CSV 전량·5회 중앙값 | 현재206개 | 표시12개 제외 후보194개 |
|---|---:|---:|
| BeginCandidate 메모리 사본 생성 | 73.650ms | 63.588ms |
| 최초 전체 셀 fingerprint 검증 | 677.762ms | 645.411ms |
| 사본 생성 뒤 Lua heap 증가 | 11,111.464KiB | 9,778.761KiB |

위 값은 실제 작성한 `BeginCandidate`/`VerifyAll` 함수를 호스트 Lua에서 실행한 값이다. native dataset 전달을 대역으로 두었고, 원래 native 데이터의 메모리·typed catalog 캐시·엔진 import 비용은 제외했다. **서버 시작 시간, MSW 서버 메모리, Maker Refresh 시간은 모두 미측정**이며 이 숫자로 대체하지 않는다. 단순 파일 bytes도 런타임 메모리로 환산하지 않는다. 정상 시작의 manifest 검증에서도 RLS 검증 비용이 생길 수 있으므로 fallback 장애 시에만 드는 비용이라고 주장하지 않는다. 원문은 프로젝트 밖 `reviews/rls-host-profile.json`과 임시 측정 스크립트에 보관했다.

제거 후에는 정본 누락·ID 삭제·잘못된 규칙에서 관련 기능만 제한되는지와 동결 decoder/a23 왕복을 검증한다. Maker 실측은 사용자 지정 통합 시점에 현재 후보로 수행한다. 제거 전 호스트 측정을 현재 Maker 결과로 재사용하지 않는다.

### 한 번의 배포에서 함께 묶을 것과 끌 수 있는 것

| 묶음 | 반드시 함께 포함할 구성 | 재배포 없이 OFF할 수 있는 신규 동작 / OFF에서도 남길 보호 |
|---|---|---|
| 저장 보호 기반 | 원문 보존·request 단계·physical closure·journal/receipt·a23 reader·새 키 무시 호환 | 필수 reader·미확정 저장 차단·멱등 증거는 OFF 불가 |
| 업무별 roll-forward | coordinator/pipeline/UoW 포트 + 각 업무 frozen intent/후속처리 + 결과 통지 | ROLLFORWARD/RECHECK/LIVE_RELOAD 신규 시작은 OFF 가능. 제출된 거래와 보호 장벽은 보존 |
| 화면 복구 | 클라이언트 owner + metadata/관측 RPC + rate/domain 등록 + 이벤트 계약 | CLIENT_WAIT_RECOVERY로 자동 조회 OFF 가능. 이미 시작한2초/10초 표시 정리·원ID 중복 방지는 유지 |
| 카탈로그 정본 검증 | canonical repository·manifest·typed/cross 검사·기능별 차단·경보 | 전체 fallback과 그 스위치는 제거. 필수 동결 codec reader·원문 보존은 계속 적용 |
| 자동 수리·동일 세션 해제 | 허용 recipe·원문 사본·revision 검사·audit·재로드 | REPAIR_AUDIO/DISPLAY, LEGACY_TERMINAL_MIGRATION, OPERATOR_REPAIR를 별도로 OFF 가능 |
| 관측·Shadow | producer schema + collector 호환 parser/rules + fingerprint 상태/운영 조회 | SHAPE_CAPTURE/REPORTING/COUNTERS/SHADOW/ENFORCE 각각 OFF 가능. 보고 OFF가 저장 보호를 해제하지 않음 |
| 시장 주기·배지 | ownerless REFRESH·CAS 결과 snapshot·badge projection·collector 경보 | MARKET_PERIODIC OFF 가능. 정산 결과·기존 수령 영수증은 보존; 실제 시장 조작의 fresh read 유지 |
| 장애 주입·운영 도구 | Maker-only 경계·권한·감사·검증 입력 | FAULT_INJECTION은 기본OFF이며 Published에서는 코드로 차단 |

표의 스위치 접두사는 `RESILIENCE_`, 접미사는 `_ENABLED`이다. 이는 코드 의존성에 따른 배포 묶음이며 분할 배포 제안이 아니다. **최종 배포는 사용자 지시대로 한 번**이고, 플래그 OFF를 코드·카탈로그 파일의 일부 누락과 혼동하지 않는다. 전체 ON/OFF 교차·운영 전파·롤백 리허설 통과 전에는 이 구분만으로 배포 안전을 확정하지 않는다.

현재 구현 브랜치: `fix/live-resilience-design-20261020` (격리 작업 폴더). 사용자 승인한 P0~P7·추가 지시 A/B/C 및 일괄 배포 설계에 따라 구현·호스트 검증 중이다. 앞부분의 날짜별 기록은 당시 범위이며, 현재 상태는 아래 **라이브 복원력 확대 설계 — 승인 후 구현 중** 절을 따른다. 전체 B3/C, 신규 Maker 검증·롤백·플레이북 리허설·현재 통합 빌드 크레딧 재측정은 아직 완료되지 않았다.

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

`OperationalFlagLogic`는 `DE_OPERATIONAL_FLAGS_V1` 별칭의 실제 저장소에 `operational-flags:state:v1` 문서를 사용한다. 문서에 schemaVersion/revision/values를 함께 저장한다. 기존 개별 키 override는 문서 최초 생성 때 보존한다. 운영 변경 성공 후 `LiveOpsRevisionChangedEvent(PolicyKey=OPERATIONAL_FLAGS)`로 무효화 힌트를 보내고, 모든 서버가 300초마다 독립 재조회한다(`OperationsPolicyData.FLAG_RECONCILE_SECONDS`). 알림은 값을 직접 적용하지 않는다.

오류·손상·LAST_KNOWN_GOOD 응답은 신규 허용의 근거로 쓰지 않는다. 2026-10-21부터 재조회 실패는 마지막 정상 스냅샷을 비우지 않는다. 한 번의 저장소 오류로 서버 전체의 우편·목표·대화가 최대 5분 꺼지던 문제를 막기 위해서다. 대신 다음 조회만 앞당겨 `FLAG_FAILURE_RETRY_SECONDS`(15초)부터 연속 실패마다 두 배(상한 `FLAG_RECONCILE_SECONDS`)로 재시도하므로 장애 중 추가 조회는 인스턴스당 몇 회에 그친다. 마지막 정상 조회로부터 660초가 지나면 그대로 차단하고(`FLAG_MAX_VERIFIED_AGE_SECONDS`), 운영자가 커밋한 OFF는 조회 없이 즉시 적용된다. 첫 조회 전(인스턴스 시작 직후)은 여전히 차단 상태다. 저장소·스케줄러가 정상일 때의 300초 재조회 주기이지 네트워크 장애 중 300초 전파 보장은 아니다. 클라이언트 스냅샷도 같은 판정을 사용한다.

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

Resources는 알려진 중첩 객체의 미래 schemaVersion을 거부한다. 현재 후보의 audioSettings/displaySettings 알려진 비경제 손상은 원문을 같은 원자 저장에 보관한 뒤 보정하며, 미래 버전은 낮추지 않는다(아래 2026-10-20 표시 설정 롤백 검증 참조). 저장 스키마, codecId, 콘텐츠 규칙 버전은 서로 다른 계약이다.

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
| `TutorialFlowLogic:Persist` → `TutorialRequestRecoveryLogic:Persist`/`Pump` | 승인 전 일시 거절 코드(`LOAD_NOT_READY`·`ACCOUNT_BUSY`·`RATE_LIMITED` 등)에만 같은 ID로 재전송, 요청당 최대 6회, 대기 2×시도 횟수 초. 불확실 응답은 재전송 없이 결과 조회. 최신 미전송 진행 하나만 대기열에 유지. | 표시 진행은 경제 기록과 구분. 데이터 거절을 다시 보내지 않음. |
| `TutorialFlowLogic:RequestStarterGrant` / `OnTutorialRequestResult` | `TutorialGrant`의 모든 실패에 새 재시도 예약. 총횟수·오류 종류 제한 없음. 현재 GrantStarter는 아이템을 지급하지 않고 시작 확인 플래그만 저장함. | 준비 지연만 제한 재시도. 검증/구성 거절은 종료하고 안내 기능만 축소. 과거 지급/초기화 세대 필드는 보존. |
| `TutorialFlowLogic:RequestStarterGrant` → `TutorialRequestRecoveryLogic:StartGrant` / `OnUpdate` | 무응답이면 재전송하지 않고 같은 요청 ID의 결과 메타데이터를 조회한다. 답이 없으면 30초마다 다시 조회하며 총횟수 제한 없음. | 유한 복구 후 튜토리얼 표시만 중지. 성공을 꾸며 지급·완료 플래그를 저장하지 않음. |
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

후보의 `PersistenceRecoveryLogic.CollectRootReferences`는 이미 격리된 root의 raw 복사와 해독 가능한 root의 참조 탐색을 분리한다. opaque root는 manifest에 `opaqueDomains`와 `dependencyCompleteness=UNKNOWN`으로 남기며 숨은 미수령 draft까지 확인했다고 표시하지 않는다. 정상 root에서 실제로 참조한 draft가 없거나 손상된 경우는 여전히 보관 완료로 처리하지 않는다. 원문 복사·retained manifest 재조회·정상 draft 보존을 포함한21개 호스트 회귀를 통과했으며, opaque 상태를 구버전이 정상 플레이로 받아들인다는 증거는 아니다.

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


## 라이브 복원력 확대 설계 — 승인 후 구현 중 (2026-10-20)

**상태: 사용자 설계 승인 후 격리 브랜치에서 구현·호스트 검증 중.** 설계 비교 기준은 `7e1ce194`, 라이브 롤백 기준은 `a23a64a6`이다. 기존 3개 커밋의 완료 기록을 새 P0~P7·A/B/C 전체 완료 증거로 재사용하지 않는다. P1 보고/20개 스위치, B3/C 게이트 기반, 서버별 시장 정산은 단계별 커밋했으며 core7·일반 업무 복구·클라이언트51경로·카탈로그 보호는 진행 중이다. Maker 새→a23→새 롤백, 전체 스위치 교차, 플레이북1~10 리허설은 **NOT_RUN**이다. Maker 폴더는 전환하지 않고 구현 완료 후 clean `feature/live4` 통합 SHA에서 한 번에 검증한다. 라이브 DB 접근·변경과 배포는 별도 승인 전 금지다.

저장 해석 호환 범위: 사용자 범위 축소에 따라 상세 정의 466행, `ReleasedOwnedCatalogLogic`, `ReleasedOwnedReadRecoveryLogic` 및 전용 owned 재해석 플래그/포트/주기 확인은 제거했다. 동결 코덱 7사전의 ID·별칭·압축 위치는 유지한다. `GetOwned` 계열은 현재 정의만 반환하며, 삭제된 과거 전투 효과·성장 한도·가격·드롭을 런타임 fallback으로 재현하지 않는다. 이는 P6의 새 검증 shadow 관측을 제거한다는 뜻이 아니다.

현재 정의 누락·한도 초과는 원문 보유권을 보존하고 해당 영역/의존 업무를 unavailable로 둔다. 캐릭터 스킬·숙련도·잠재력 및 장비 참조는 정규화 전에 검사하며, 사라진 장비의 저장된 효과를 대신 실행하지 않는다. 현재 cap을 넘는 숙련도는 낮추거나 임의 환급 곡선으로 계산하지 않는다. `ReleasedOwnedWritePolicyLogic`은 과거 정의를 읽지 않는 current 증가 제한으로 UoW dirty/defer 전과 최종 저장 수집에 남는다. 정상 current ID의 진행은 유지한다. 부분 writer는 이번 배포에서 제외하므로 안전 표시 사본을 저장하지 않으며, 격리된 경제 영역의 쓰기 차단을 해제하지 않는다. 이 범위로 A/B/K 전체의 정상 플레이 복구를 주장하지 않는다.

호스트 근거는 재작성한 `released_owned_catalog_regression.py` 9건이다. 실제 현재 catalog parser에서 ID 삭제와 편성/숙련도/potential 축소를 적용하여 원문 보존·영역 거절·과거 효과 미생성, 정상 current 정의를 확인했다. 승인된 로컬 대표 계정 사본은 실제 a23 decoder/캐릭터 migration/validator → 현재 저장 → a23 재로드에서 캐릭터·기존 영수증을 보존했다. `released_alias_resilience_regression.py` 6건은 동결 7코덱과 실제 a23 decoder의 wire/지문 호환, CSV 행 변경 및 플래그 OFF에서도 필수 해석 유지를 검사했다. current-only UI 2건도 통과했다. native IO는 호출 시 실패하는 호스트 포트이며 Maker 전체 게임/게시 환경 검증은 아니다. 제거된 상세 정의/자동 재해석의 과거 시험 수는 이번 후보의 통과 수에 합산하지 않는다.

분류65~69의 현재 검증 거부는 `optional_domain_load_rows_regression.py` 7건으로 확인했다(25.698초). 합성 손상48종을 플래그 ON/OFF 각각 실제 validator와 bootstrap에 넣어 계정 준비 유지, 관련 영역·영수증 의존 업무 차단, 원문 보존, 최초 읽기1회·추가 쓰기0·강퇴0을 검증했다. 퀘스트·업적의 과거 시계 필드 부재는 지원되는 기본값 보충으로 구분했다. RunHistory의 `entries`는 현재 존재 여부만 검사하므로 문자열 타입까지 거부한다는 주장은 하지 않는다. 항목별 부분 writer는 사용하지 않으며, 네이티브 IO·타이머와 무관한 기본 영역 마이그레이션은 호스트 fixture 포트다. 이 시험 자체는 구버전 전체 실행이나 Maker 검증이 아니다.

이 제거/보존 경계의 추가 DataStorage 호출과 계정 필드·quarantine byte는 0이다. 상세 native CSV 657,445 UTF-8 bytes는 제거했다. 현재 플래그 40개(신규20개)의 all-false 공유 상태는 1,648B, 기존20개의761B와 모두 4,000-byte tier1이다. 정상 flag 조회1회·기존 legacy 부재 fallback21회는 유지한다. `FLAG_RECONCILE_SECONDS=300`은 a23와 현재 모두 같으며 30초로 줄이지 않았다. 이는 해당 변경과 flag 경로의 모델 증거이며 전체 후보의 분당 P7 실측을 대신하지 않는다. Maker/C/P7 통합 검증은 **NOT_RUN**이다.

**승인 상태 해석:** 아래의 '제안/승인 전' 표현은 설계 작성 당시의 기록이다. 이후 사용자의 '어 진행해'로 설계와 수치안은 채택되었으며 실행 PASS를 의미하지 않는다. 정상 최소표본100·감시30/분자2, heartbeat5분, switch 적용 후 SEV1 지속5분 롤백 판단, UI2초/일반10초·로그인25초는 채택값이다. SEV1 전역 자동 보호와 실제 라이브 배포·DB 수리는 별도 승인이다. 시장 경보는 추가 답변에 따라 일시 오류 연속3회, 비일시 오류/1000005 즉시, 동일 alert code30분 집계로 확정했다.

구현 근거: 대표6916의 실제 chest/UoW/coordinator 본문을 native IO 포트로 실행해 ACK 유실·미저장·늦은 완료 모두 foreground 확인읽기0/작성된 wait0초, kick0, grant1, 중복0을 확인했다. 10→30→60→300초 백그라운드 확인은 회당1read이며 유저 재시도 없이 완료한다. 요청 예외13회귀는 요청 직전 deferred 진행 보존, 확정 저장 후 표시 실패, native 응답 예외, ACK 후 예외의 추가IO0, 복원 실패 시 범위 차단·busy 해제, 새 사건 상태, 같은 요청만3회 실패 억제, 독립 미확정2건, 스위치 교차, 원장 빈값/unknown 잔액, 공유 시장 후속 정산을 검증한다. 신규/이관 bootstrap4회귀는 동일 문자열 재조회·안전한 재전송·늦은 원래 쓰기 완료 후 자동 재로드를 검증한다. native timeout/exception은 이전 값만 읽었다는 이유로 재전송하지 않으며 경제 영역을 보호한다. 통신 지연을 포함한2초 계약은 Maker에서 별도 검증한다. 이 부분 통과로 전체299개 진입점·51개 UI owner의 검증을 대체하지 않는다.

같은 세션의 표시 설정 수리: `ResilienceScopedRepairLogic`은 Resources의 검증된 오디오/표시 필드만 수정하며 경제값·unknown/null/배열·숫자 원문 표현을 보존한다. 규칙별 기본false 플래그와 LIVE_RELOAD가 켜지면 원문 격리 revision별로 계획하고, 원문 사본+수정값을 하나의 transaction으로 확정한 뒤 해당 barrier만 해제한다. 원문이 바뀌거나 다른 격리 원인이 남으면 해제하지 않는다. planner/finalizer6회귀와 coordinator/native경계5회귀를 통과했다. 승인된 로컬 사본의 손상설정 fixture는 계정 root3,638B+quarantine3,606B, 2키 Transact 모델4 Set이며 계획 Get/Set0·정상계정 추가IO0이다. ACK 유실 확인은 해당2키 BatchGet 1회당 모델2 Get, 검증된 재전송은 동일4 Set 추가다. 이는 4,000B 단위 모델이며 Maker 실측은 아니다. 원문 사본은 a23 reader가 무시·보존하며 실제 구버전 호스트 재로드에서 추가쓰기0을 확인했다.

연맹 후속 정산: 공유 CAS의 오류/예외/응답 유실은 기부 환불로 처리하지 않는다. 확정된 개인 DEBITED/GRANTED 기록을 유지하고 같은 지문·공유 claim으로 완료한다. 현 카탈로그의 판매 중지/기부 한도 축소가 이미 차감·지급된 권리를 바꾸지 않는다. `alliance_continuation_regression.py`의 기부3·상점2회귀와 기존 기부9회귀가 통과했다. 기존 상점7회귀의 영향1개(5 native 실패분기)도 범위 차단 계약으로 재통과했다. 공유 업무 완료 통지는 계정 저장 확인보다 뒤에서만 발행한다. Maker/운영 공유 DB 장애 주입은 실행하지 않았다.

사용자 추가 지시2에 따라 P0~P7+A/B/C 및 추가 지시3의 플레이 중 예외·미확정 쓰기·클라이언트 대기를 **모두 완성해 한 번 배포**하고 단계별 커밋만 분리한다. 상점 가격·드롭/보상 표 등 무관 변경은 포함하지 않는다. 킬 스위치 이름·기본값·OFF 동작과 플레이북 정본은 기존 [Release_Runbook.md](Release_Runbook.md#기능별-킬-스위치--draft--미구현)의 승인 전 설계 절이다. 신규 런북 파일은 만들지 않는다. 추가 지시3 원문까지 확인했으며 아래 신규 계정·업무·대기 조사와 함께 적용한다.

동일 세션의 과거 탐험 변환: `LegacyTerminalMigrationLogic`의 고정 결과/원문 사본 계획도 동일 `SubmitScopedRepair` 경계를 사용한다. 경제 보상을 재계산하지 않으며, ActiveRun/PendingJobs의 원문·generation·격리 revision을 재검증하고 같은 transaction의 ACK/재조회 확인 후에만 해당 격리를 해제한다. 명시적으로 일시적인 외부 draft 조회 실패만 10초(1000005는 60초) 이후 재계획하며, 형식 오류는 같은 revision에서 반복 조회하지 않는다. 변환할 수 없는 구형 기록은 같은 계획에서 원문 사본을 남기고 그 기록만 정리(로그인 경로와 동일)하며, 확정 후 SEV2 `LEGACY_TERMINAL_QUARANTINED`(ITEM_ISOLATED, detailCode=사본 키)를 보고한다. 미래 storageModel은 격리를 유지한다. 정리 시 계정 키 `legacy-terminal-quarantine-index`(최대 64건)에 사본 포인터를 같은 원자 저장으로 남기며, 색인을 읽거나 쓸 수 없으면 정리하지 않고 격리한다. 변환기 예외(`LEGACY_TERMINAL_PLAN_EXCEPTION`)와 draft 조회 실패도 정리·로그인 실패가 아니라 격리한다. 변환한 영역이 쓰기 집합에서 빠지거나 로그인 transaction이 키 한도(20)를 넘으면 메모리를 원문으로 되돌려 격리하고, 로그인 후 범위 복구가 변환한다. 원문/변환본과 다른 영역의 dirty 상태 보존을 실제 Coordinator 호스트 회귀 5개로 확인했다. Maker의 새→a23→새 실행은 여전히 NOT_RUN이다.

저장 책임 분리: `PlayerSaveCoordinatorComponent`는 계정 업무 직렬화·generation·퇴장 저장을 소유한다. `PersistenceRecoverySupportLogic`은 제한된 메모리 핸들과 명시적 상태/ACK 콜백을 받아 복구 예약·확인·완료를 수행하고, `PersistenceWritePipelineLogic`은 기존 participant와 영수증의 실제 저장 경계를 담당한다. raw Component를 table로 넘겨 타입·의존성 검사를 우회하지 않는다. `PersistenceResiliencePortLogic`은 상태 조회·업무 후속 처리·대상 클라이언트 알림·고정 수리 계획을 기존 composition root에 연결한다. 이 분리는 저장 키/형식·스키마·영수증 의미를 바꾸지 않는다.

성공한 복구 조회에서 빈 문자열은 **존재하는 원문**이며, 미존재 `nil/*0`와 다르다. 저장값이 frozen 목표와 확인된 preimage 어느 쪽도 아니면 `CONFLICT`, 잘못된 native row/descriptor는 `READ_INVALID`로 보존·격리하고 자동 조회를 중단한다. 목표/이전 값 혼합이나 timeout/예외의 늦은 완료 가능성은 성공·미저장으로 추정하지 않는다. `recovery_step_regression.py` 10개, 분리 후 `request_exception_recovery_regression.py` 13개·리그 ACK/6916 10개·동맹 후속 처리 6개가 호스트에서 통과했다. 정상 계정 추가 DB 호출은 이 경로에서 없으며, 실제 지연·분당 크레딧은 통합 후 Maker에서 측정한다.

### P0 정정의 의미와 즉시 위험

운영자 수리는 `OperatorTypedRepairLogic`·`OperatorRepairPlanLogic`과 기존 운영 ActionPage에 연결했다. SECURITY_ADMIN/ACCOUNT_REPAIR 권한 및 기본 OFF인 규칙 플래그를 확인하고, `PRESENTATION_SETTINGS_V1`·`LEGACY_TERMINAL_V1` 두 고정 계획만 preview→commit한다. 임의 경제값 수정은 지원하지 않는다. actor의 INTENT/BIND 감사 뒤 대상 원문 사본·고정 수정·영수증을 같은 transaction으로 제출한다. 자기 계정 수리는 기존 RPC가 업무 소유권을 반환한 뒤 한 번만 재검증하며, 여전히 busy이면 NOT_STARTED로 남긴다. 제출 후에는 스위치를 꺼도 같은 영수증 확인·감사를 마치며 재계산하지 않는다. 호스트 서버 15개·UI 10개 회귀가 통과했다. 설정 사본 fixture는 추가 비용 9 Set/8 Get(기존 명부 조회 제외), 정상 유저 경로 추가 0이며 Maker 실측은 아니다.

로그인 훅의 후속 변경 보호: `GameplayFactOutboxLogic.Stage/Drain/OnAccountLogin`은 기존 load 격리뿐 아니라 쓰기 결과 불명 barrier도 공통 정책으로 검사한다. 미확정 outbox에 오늘 LOGIN fact를 추가하지 않으며, 저장 확인 뒤 기존 attendance timer에서 해당 날짜를 한 번만 처리한다. 이 경계는 이전 강퇴 상태에 의존하던 실제 누락을 수정한 것으로, 로그인 훅 20개 회귀에서 원문·generation·날짜 fact 보존과 같은 세션 재개를 확인했다. 운영 우편 회수 23개 회귀도 강퇴 대신 GeneralMail 보호를 유지하면서 기존 claim 금지·원문 보존을 확인했다.

77행은 **77개 발생 사건/빈도**가 아니라 여러 leaf 원인을 묶은 코드 분류다. 원표의 A/B/K=49행을 라이브 장애의 49/77 비율로 해석하지 않는다. B는 불변식 위반 관측이며 과거 버그가 원인임을 증명하지 않는다. A/B/C/D/E/K는 결정적 content/형식 문제, T는 원시 코드·단계로 확인한 일시 인프라 문제에만 사용한다. 동일 wrapper 안의 다른 원인을 분리해 `causeCode/domain/item/ruleId`를 보존한다.

- **71행:** 격리 후 다른 bootstrap 쓰기가 있으면 Preserve가 모든 original root를 다시 해독한다. host에서 malformed GeneralMail+표시 설정 보정은 `BOOTSTRAP_EXCEPTION`, unknown codec+보정은 `BACKUP_DECODE_FAILED`, 각각 ready=false·kick stub1·manifest Get1·Set/Transact0으로 재현됐다. 실제 Maker/운영 kick 재현이 아니다. physical raw 복사와 정상 root의 typed reference 탐색을 분리한다. opaque root는 raw 보존과 `dependencyCompleteness=UNKNOWN`을 구분하고 그 root 변환은 금지한다. 미수령 draft 참조까지 보존했다고 거짓 complete를 쓰지 않는다. 기존 backup 검증도 동일하게 고친다.
- **60·63행:** legacy ACTIVE의 기존 0보상 폐기와 terminal 지급권은 다르다. host에서 validator를 통과한 non-ephemeral FINISHED_UNCLAIMED/CLAIMABLE가 선행 claim0회인 채 NONE/삭제되는 조건부 경로가 확인됐다. 전체 migration·실제 운영 존재는 미확인이다. 관대한 reader가 이 삭제 경로를 새로 열기 전에 terminal의 draft/receipt/권리를 보류·정산하도록 분리한다.
- **22행:** alias 전용 readiness 검사는 없지만 Manifest 존재/행수/PK 검사는 있다. Manifest 미갱신 행 추가는 전역 gate, 갱신 후 기존 codec 사전 변경은 **그 codec**의 저장 fingerprint 불일치를 만든다. 모든 codec의 fingerprint가 함께 바뀐다는 원표 설명은 정정한다.
- 31·32의 receipt owner/publicOwner/initialized, 35·40·41의 tutorial·권리·pity, 48·49 대원/시장ID, 54 장착 map, 58 version, 62 회수 보상은 일반 비경제 기본값 수리 대상이 아니다. 66의 timestamp 누락은 현재도 허용/0 보충되며 present-invalid와 구분한다.

### 사용자 흐름·경제 안전 계약

데이터/카탈로그 오류로 kick하지 않고 최소 범위의 unavailable view를 제공한다. 실제 필수 원문을 읽을 수조차 없는 플랫폼 장애만 제한 재시도 소진 후 접속 제한 예외다. 정상 영역 열람·이동·검증된 독립 콘텐츠는 계속되며, **권한·지갑·지급권을 모르는 상태에서 모든 보상 콘텐츠를 계속할 수 있다고 약속하지 않는다.**

입력→첫 화면 응답은 2초 이내 목표로 즉시 `ACCEPTED_PENDING`/지급 처리 중을 표시한다. 이는 지급 확정 ACK가 아니다. `responseLatency`(클라이언트 입력→표시), `serverResponseLatency`, `commitLatency`를 분리하고 최대값·2초 초과 건수·p95를 보고한다. 최초 native AndWait/late completion 자체에 2초 상한을 약속하지 않는다. 미확정 보상을 spendable 잔액에 넣지 않으며 관련 경제 변경은 보류한다. 재확인을 유저 버튼/재접속에 맡기지 않는다.

| 손상 범위 | 계속 가능한 열람/플레이 | 차단할 쓰기·연결 기능 | 해제 증거 |
|---|---|---|---|
| PlayerCore identity/유료 원장 | 검증된 독립 자료 열람, 기본 화면/무보상 이동 | 유료 지급·사용, identity 참조 공개 등록·시장, 같은 물리 Resources 쓰기 | 기존 owner/receipt/공유 참조가 일치하는 원본 복구. 새 ID/금액 추정 금지 |
| Resources wallet/receipt | 정상 대원/장비 열람, 무보상 콘텐츠 | 해당 통화 사용·지급·환불·상점·정산, Core 묶음 전체 물리 write | 원문 ledger/영수증 대조와 정확한 commit |
| Resources 표시 하위 필드 | 표시 fallback, 경제 원문이 유효하면 정상 콘텐츠 | 알려지지 않은 하위 형식의 재저장; tutorial 지급/권한은 별도 보호 | 명시된 순수 설정 규칙만 원자 사본+멱등 repair |
| Characters 항목/identity | 고유하고 검증된 나머지 대원 열람, 안전한 편성만 사용 | 문제 대원/충돌군·장비 binding·시장·성장·관련 run/job | ID·스킬 소유/성장·영수증 불변식과 교차참조 복구 |
| Inventory 항목/장착 map | 정상 항목 열람, 독립 자산 기능(원문 병합 검증 뒤) | 문제 자산 사용·판매·분해·이전 및 참조 대원 전투 snapshot | item+binding+receipt 함께 검증; 빈 equipped map 금지 |
| Squads | 정상 편성 열람, 문제 없는 별도 콘텐츠 | 해당 편성 출발·변경, 버전/ID 충돌 참조 run/job | frozen 정책/command generation/참조 일치 |
| ActiveRun | 독립 계정 화면, 문제 run과 무관한 안전 기능 | 해당 run 정산·포기·환급·대원 lock 해제, receipt pruning | draft·journal·수령 영수증이 정합적인 정산 상태 |
| PendingJobs | 다른 작업/시설 열람, 충돌 없는 신규 작업(공유 자원 검증 뒤) | 문제 job의 비용·보상·취소·재실행/참조 대원 이동 | lifecycle/비용 snapshot/지급·환급 영수증 대조 |

item unavailable projection은 저장 원문과 분리한다. 나머지 항목 저장은 unknown subtree·null·배열/객체·수치 lexeme의 lossless 보존과 교차 참조 gate를 증명한 writer만 허용한다. 증명 전에는 domain/physical closure로 넓힌다. PlayerCore+Resources, Quest+Achievement+Outbox의 물리 묶음을 무시하고 논리 필드만 풀지 않는다.

**이번 배포 제외 범위:** 2026-10-20 사용자 결정에 따라 Characters 부분 writer 및 Inventory/PendingJobs 확장을 이번 배포에서 제외한다. 항목을 숨긴 사본으로 같은 문서의 정상 항목만 변경·저장하는 연결은 없다. 기존 `PersistenceIsolatedReadViewLogic`은 표시 전용이고, 손상 영역의 원문과 전체 쓰기 차단을 유지한다. `2ad24457`·`bff4eb42`에서 추가한 부분 writer의 과거 호스트 결과는 이번 배포 검증 수에 포함하지 않는다. 차기 작업에서는 unknown subtree·영수증·교차 참조·정원·구버전 왕복과 재접속을 포함한 보존 기록 용량을 다시 설계·검증해야 한다. 이번 배포는 정상 대표 사본 왕복, 손상 영역 원문 불변, 독립 영역 저장, 기존 미확정 거래 복구를 검증한다.

### 미확정 쓰기·백업·자동 해제

보상/비용/선택 결과·같은 거래 ID·정확한 직렬화 문자열을 한번 확정한다. 업무 계산을 다시 실행하지 않는다. 완전한 native ACK 또는 저널+모든 제출 물리 값 일치만 COMMITTED, 명확한 무쓰기 거부와 증명된 noncommit만 취소 가능, 그 외는 UNKNOWN/CONFLICT로 유지한다. 같은 문자열이라는 사실만으로 늦은 native 쓰기·외부 변경에 안전한 것은 아니다. 영향 physical key의 barrier·세대를 유지하고 unrelated dirty 값은 독립 보존한다.

UNKNOWN 동안 rollback/보상우편은 금지다. 원거래 성공 가능성이 남으면 우편 지급도 중복이 된다. 최종 noncommit/취소가 증명된 뒤 별도 compensationId와 기존 보상 우편 영수증으로만 보상한다. 모호한 journal 부재/실패 읽기를 미지급 증거로 쓰지 않는다. 다음 로그인도 먼저 읽은 권리·영수증을 정산하고 재추첨/재지급하지 않는다.

읽기 전용 격리는 원래 physical key가 원본이므로 추가 사본/IO 없이 가능하다. 실제 수리/변환은 원문 사본과 수정값을 같은 atomic write에 포함한다. 사본은 policy+source key+source digest의 결정적 identity를 쓰고, 같은 key/다른 bytes는 충돌로 중단한다. 기존 GUID 사본은 삭제하지 않는다. 100B key/20개 transact key/300KB value/압축 팽창 상한은 유지한다. 원문 보관이 불가능하면 변환 영역 write만 보류하며 변형된 RAM이 후속 dirty save에 섞이지 않게 한다.

일시 장애의 제안 schedule은 10→30→60→300초, 이후 300초, 회당 bounded batch read1회·동시1개다. 1000005는 최소60초이며 이미 긴 대기를 단축하지 않는다. 데이터 오류는 polling을 반복하지 않고 확인된 catalog/운영 수리 revision 변화에 재검사한다. 접속 중 재로드는 기존 업무 직렬화에서 해당 physical/dependency closure만 읽고, dirty/generation/pending transaction을 대조한 뒤 적용한다. 자체 계정 lease/TTL/서버 인계는 만들지 않는다. UserLeave 이후 자체 저장 재개는 하지 않는다.

**무기한 총 재확인과 사건당 유한 총비용은 양립하지 않는다.** 비용은 회당·시간당·관측 접속시간 H별로 보고한다. 회당 Get은 호출1건이 아니라 `C=Σ max(1,ceil(valueBytes/4000))`; 안정 구간 최대12C Get/시간. replay write를 허용하는 회차는 최대1회이며 Set=`2Σ max(1,ceil(valueBytes/4000))`. 실제 chest frozen bytes/키 수와 instance budget을 측정해 숫자를 채운다. 정상 경로 추가 Get/Set=0은 새 report DB fallback 없음, 설정·flag 캐시 추가 읽기 없음, 정상 문서의 4KB credit 구간 증가 없음까지 포함한다. 운영자가 변경/수리할 때의 감사/CAS 비용은 따로 보고한다.

### P1+A: 구조화 보고·비율 경보

eventType 허용 목록은 `LOAD_FAILED`, `WRITE_UNCERTAIN`, `REQUEST_EXCEPTION`, `REPAIRED`, `ITEM_ISOLATED`, `DOMAIN_ISOLATED`, `ISOLATION_RELEASED`, `WRITE_ROLLFORWARD`, `WRITE_ROLLBACK_COMPENSATED`, `RETRY_RECOVERED`, `CATALOG_FALLBACK`, `SHADOW_WOULD_REJECT`, `SLOW_RESPONSE`, `TERMINAL`이다. `TERMINAL`은 최종 상태 전이이며 최초 원인인 `originEventType`을 유지한다. `WRITE_ROLLBACK_COMPENSATED`는 원거래의 확정된 취소와 보상 영수증이 모두 있을 때만 발생한다.

기존 Oracle `DE_LIVEOPS_HEALTH` v1에 선택 `resilienceVersion/events/coverage`를 추가한다. 이벤트 정본 allowlist는 `eventId,incidentId,eventType,originEventType,code,causeCode,classificationRow,classificationVersion,domain,itemPath,valueShape,ruleId,ruleRevision,ruleLocation,build,env,profileCode,backupKey,userVisible,latencyMs,occurredAtUtcMs,requestKind,requestOperation,storageOperation,preFailure,postTransition,terminalTransitionLocation,failureLocation,nativeWriteCode,confirmationReadCode,requestPhase,errorClass,stackFrames,writeAttempts,rootFingerprint,fingerprint,patchHintId`다. itemPath의 실제 ID는 `[*]`로 정규화하고 경제 값·원문·비밀·예외 원문을 넣지 않는다. preFailure/postTransition은 아래 정의한 boolean·phase 허용 필드만 받으며 account payload가 아니다. requestPhase는 요청 전/메모리 지연 확정/native 제출/키별 부분 ACK/완전 ACK/후처리 단계를 구분한다. writeAttempts는 제한된 callsite·상태·키 분류만 담고 값·경제 원문을 넣지 않는다. stackFrames는 최대8개 module/function/file/line 허용 필드이며 raw exception 문자열을 보내지 않는다. 누락된 과거 상태는 unknown으로 표시하고 false를 합성하지 않는다. terminalTransitionLocation은 TERMINAL 전이에서 필수, 그 외는 null이다. 실제 사본 ACK 전에는 backupKey 완료를 표시하지 않는다. `rootFingerprint`는 안정 ruleId+code+domain+shape class(환경 scope), `fingerprint`는 root+build+ruleRevision으로 분리한다. source map은 build+ruleId→file:line+patchHint를 제공해 줄 이동/빌드 변경을 다른 버그로 오인하지 않는다.

게임측은 메모리 bounded enqueue만 한다(초안: 256개/256KiB, batch32개/32KiB, event2KiB, in-flight1). 기존 transport의 Configuration() miss Get, PersistenceIncident의 `sample:` DB fallback, 일반 관측 DB flush에 새 이벤트를 넣지 않는다. 검증된 캐시만 소비하고 부족하면 지연/누락을 센다. 모든 published HTTP(기존 문의/백업/연결 검사 포함)를 중앙 예산으로 배분한다. 제안 reporter budget은 counter heartbeat1/min+event12/min+shape2/min, 재시도 포함 최대30/min; 전체90/min과120한도의 여유30은 **quota scope·기존 workload 실측 후 확정**한다. [공식 HttpService 문서](https://maplestoryworlds-creators.nexon.com/ko/apiReference?postId=805)에서 분당120회·초과시30초 차단·요청 timeout30초는 확인했으나 world/instance/room 중 적용 scope는 명시되지 않았다. 인스턴스별90회만으로 월드 전체120회 준수를 증명하지 않는다. cold config/collector 장애·큐 상한 때문에 외부 도착은 best effort이며, 모든 사건의 영구 전달 보장을 약속하지 않는다.

운영 플래그는 재배포 없이 기존 typed form(운영 관리→설정·도구→기능 켜기·끄기), `LIVEOPS_FLAG_WRITE` 권한과 감사·CAS로 바꾼다. 현재 ACK는 저장 성공이며 전체 서버 반영 완료가 아니다. 현재 서버 재조회, peer revision hint→다음 frame 재조회, 누락시300초 polling·verified660초를 구분한다. 제안 OFF 이벤트는 committed revision의 알려진 flag만 즉시 차단하며 ON은 검증된 저장 snapshot에서만 허용한다. 뒤늦은 이전 true 응답이 OFF를 지우지 못하도록 설정 세대를 대조한다. 진단용 peer 적용 영수증에 build/revision/effectiveValue를 남기되 미관측 서버를 완료로 표시하지 않는다. 이미 시작한 native write, 필수 reader, 원문/영수증 barrier는 OFF로 취소·제거하지 않는다.

플래그 추가도 정상 요청의 설정 read를 만들지 않아야 한다. 기존 동일 state문서/300초 read를 사용하고, 문서가 없을 때 legacy flag별 Get은 **출시된 legacy ID만** 조회한다(현재 전체 catalog 순회는 신규 flag수만큼 비용을 늘림). 2026-10-20 합성 크기 검사는 실제 저장 형태 `{schemaVersion:1, revision:1, values:{flagId:"false", ...}}`의 UTF-8 compact JSON을 사용했다. 기존20개 모두 문자열 "false"이면761B, 런북의 신규18개를 더한38개 모두 문자열 "false"이면1,548B(+787B), 과금은1→1이다. `OperationalFlagLogic.SetValue:159`는 raw 문자열을 저장하고 `LoadState:81`은 문자열만 허용하므로 JSON boolean false 표본(기존20개721B)은 이 저장 크기 비교에 사용하지 않는다. 신규18개는 기존15개와 추가3개 guard/suppression/client-wait 플래그이며, 기본false인 `RESILIENCE_REPAIR_AUDIO_V1_ENABLED`·`RESILIENCE_REPAIR_DISPLAY_V1_ENABLED`만 자동 수리 규칙으로 포함했다. 경제 자동 수리는 없다. 이는 운영 문서 실측이 아니다. 최종 flag와 대표 state의 ON/OFF4KB 경계를 gate에서 다시 검사한다. 관리 변경의 권한·감사·CAS 비용은 정상 플레이0 계약과 분리한다.

collector에서 immutable eventId dedup·fingerprint 집계·영향 계정 수·durable Discord outbox를 관리한다. 상태는 root 단위 OPEN→PATCHED(수정 build)→VERIFIED→REGRESSED. VERIFIED는 N일0건뿐 아니라 rule 실행 분모/heartbeat/무누락 coverage가 충족되어야 한다. 트래픽0·미실행·누락은 관측 부족이다. old build의 늦은 사건은 새 build 회귀로 세지 않는다. Discord는 신규1회·반복 hourly/daily·경제 위험/terminal/회귀 우선 발송이며 mention 비활성·wait=true message ACK를 유지한다. 알림 실패가 게임 저장 결과를 바꾸지 않는다.

60초 닫힌 delta window는 producer diagnostic ID+generation+sequence+build로 중복/누락/재시작을 구분한다. login 시도/성공/실패(유형별)·degraded, active session gauge, terminal/kick, operation별 요청수/>2s/max, eventType별 자동대처, commit 성공/실패/UNKNOWN/1000005와 기존 storage metric 차분을 보낸다. 내부 retry/HTTP 재전송을 새 login/사건으로 세지 않는다. storage cumulative snapshot을 창마다 합산하지 않는다. client response와 native commit latency를 분리한다.

| 승인 대기 임계값 | 평시 제안 | 신규 build 첫 관측부터2시간 제안 |
|---|---|---|
| terminal/비의도 kick,1000005 | 1건 즉시 SEV1 | 동일 |
| 로그인 실패율, operation별 >2s 비율 | 15분 n≥100·해당건≥2·비율>1% | n≥30·해당건≥2; 표본부족은2시간 누적과 함께 판정 보류 |
| 이전 build 대비3배 | 양쪽 최소분모100·현재사건≥3·baseline>0, 같은 환경/operation/시간대 | 최소분모30; baseline0은 무한대 비율로 계산하지 않음 |
| heartbeat 공백 | 60초 window5회=5분 누락 | 동일. 관측 공백이며 MSW 서버 사망/인계 판단 아님 |
| 수정 검증 기간 | 7일 동안 재발0 + 해당 rule 실행 기회≥100 + 보고 누락0 제안 | 첫2시간 감시와 별개. 주간 경계까지 관찰하며 표본 미달은 PATCHED/관측부족 유지 |
| rollback 판단 | SEV1에 원인 기능 신규 작업 즉시 차단, 반영 확인 후5분 지속이면 rollback 판단 | 경제 유실/중복 위험은5분을 기다리지 않고 즉시 판단. 자동rollback 아님 |

100표본은1건=1%의 분해능, 강화30+2건은 저동접 단일 실패 오경보를 줄이는 운영상 절충이며 통계적 유의성 증명이 아니다. 값은 사용자 승인 후 확정하고 collector 설정 파일로 관리한다. 감시 모드는15분마다 최대8회 신규/이전 build 비교, 분모/누락/상위3 root/정확한 kill flag/권장조치를 보낸다. 무트래픽을 PASS로 표시하지 않는다. SEV1 자동kill은 별도 명시 승인 전 구현하지 않는다.

### 대표 incident와 제목·상태 캡처

| origin eventType | Discord 제목 본문 | 기본 플레이북 |
|---|---|---|
| `LOAD_FAILED` | 계정 데이터 불러오기 실패 | 1 로그인 실패율 급증 |
| `WRITE_UNCERTAIN` | 플레이 중 저장 결과 확인 중 | 7 결과 불명 쓰기 장기화 |
| `REQUEST_EXCEPTION` | 플레이 중 요청 처리 오류 | 2 kick·terminal 발생(요청 예외 진단 포함) |
| `TERMINAL` | 원인별 위 제목 + 접속 제한 전환 | 2 kick·terminal 발생 |

첫 줄에는 실제 severity와 플레이북명을 붙인다. 예외나 미확정 쓰기 자체를 접속 종료 예정으로 표시하지 않으며, 실제 TERMINAL 전환에서만 접속 제한 제목을 사용한다. LOAD_FAILED의 재시도 회복·REQUEST_EXCEPTION의 단일 안전 실패와 SEV1 terminal을 같은 등급으로 고정하지 않는다.

`6916e16b317f41a1a54e295ac9636c39`는 `LEAGUE_REWARD_CHEST`의 쓰기 실패 `1000001`과 확인 읽기 `1000006`을 분리한다. read-only collector 조사에서 WRITE/CHECKING→2,018ms 뒤 WRITE/UNRESOLVED(READ_FAILED,reads1,retries0)→1ms 뒤 TERMINAL이 관측됐다. 첫 두 단계 LoadComplete/RequestReady=true, terminal 단계=false다. 이 관측은 실제 저장 결과가 성공/미저장이라는 증거는 아니다.

live a23 PDB:715-726은 readiness를 false로 바꾼 뒤 :781-792에서 Record한다. 마지막 bootstrap stage는 :358 COLLECT_AND_COMMIT, 성공 :421에는 READY 갱신이 없어 초기화 단계가 남는다. 현7e1은 :456-457 READY 갱신이 있지만 :773-785 reset-before-Record는 여전히 있다. 새 설계는 `LOAD_FAILED`와 `WRITE_UNCERTAIN`의 origin을 분리하고 `requestKind`(LOGIN_BOOTSTRAP/USER_MUTATION/PERIODIC_SAVE/USER_LEAVE/OPERATOR_ACTION/BACKGROUND_RECOVERY/PLATFORM_CONNECTION), canonical requestOperation, storageOperation을 보존한다. `BlockUnsafeSaves`/FailLoad **첫 상태 변경 전** immutable preFailure(LoadComplete/LoadSucceeded/RequestReady/IsLoading/UnsafeSession/phase)를 만들고 postTransition을 따로 기록한다. terminalTransitionLocation/file:line, failureLocation, nativeWriteCode, confirmationReadCode가 필수다. owner teardown 뒤에도 최초 snapshot을 덮지 않는다.

```text
[SEV1] 플레이 중 저장 결과 미확정 — PB7 결과 불명 쓰기 장기화
origin=WRITE_UNCERTAIN → TERMINAL / requestKind=USER_MUTATION
PickLeagueRewardChest / LEAGUE_REWARD_CHEST
write=1000001 / confirmationRead=1000006
실패 직전 준비=true / 종료 전환 뒤=false
rule=PERSIST.ATOMIC.RESULT_UNKNOWN / terminal=<build별 PDB file:line>
권장: 해당 roll-forward 신규 시작 차단, frozen 거래·저널 확인; 금액 추정/보상 중복 금지
조회 incident=6916e16b317f41a1a54e295ac9636c39 / fingerprint=<집계키>
```

`RUNTIME_PUBLISH_FAILED`·`USER_LEAVE_RECOVERY_FAILURE`는 eventType을 추가하는 이름이 아니라 causeCode/업무 단계 분류다. 실제 native 제출 여부·RAM 확정/후처리·퇴장 경계에 따라 `REQUEST_EXCEPTION`, `WRITE_UNCERTAIN`, `DOMAIN_ISOLATED` 등의 허용 이벤트와 연결하며, 퇴장 처리 실패를 새로운 로그인 실패로 기록하지 않는다.

실제 사용자 UI에는 위 내부 코드를 표시하지 않는다. 과거 terminal payload에 preFailure가 없으면 동일 사건의 앞선 관측과 별도로 표시하며, 근거 없는 과거 상태를 생성하지 않는다.

수집 아카이브의 동일 `nativeCode=1000001 / resolution=ATOMIC_COMMIT_UNCERTAIN`은 incidentId 중복 제거 후 **LEAGUE_REWARD_CHEST 1건, TUTORIAL_PROGRESS 1건**이었다. 조회 시각은 2026-10-19 21:10:42.597 UTC, 범위는 PUBLISHED/world `ce68c2b7c6484eaa9b7651ffbf40fccb`다. health67개·단계42개·고유사건38개 가운데 일치2건이며, 성공 업무 분모가 없어 업무별 실패율/빈도 우열을 계산하지 않는다. 최신 health 수신은 조회보다7시간15분51초 전, 관측 사이 최대공백5.819일이다. 따라서 두 업무를 우선 조사 대상으로 삼되 나머지 업무에 장애가 없다고 판정하지 않는다. 누적1000001 counter666(읽기665+쓰기1)을 미확정 사건666건으로 세지 않는다. 수집 로그만 읽었으며 게임 운영 DB·실제 거래 원문은 조회하지 않았다.

### B 배포 게이트·형식 코퍼스와 C 장애 주입

**신규 계정 필수 경로:** 두 owner 주소의 실제 native 부재 표식(nil/Version=`*0`)→첫 계정 생성→로드→저장→재로드→a23 왕복을 별도 필수 케이스로 둔다. 저장된 빈 문자열/잘못된 타입을 신규 계정으로 바꾸는 테스트는 실패해야 한다. 관련 수정은 `c9b71119e38e11d783adce50daa95cbfebfce16b`(10/16 작성, `fix: 신규 계정 로드와 접속 장애 알림 안정화`)이며 `a23a64a6`의 조상임을 Git으로 확인했다. 실제10/18 배포 시각은 사용자 확인 사실이다. 기존 `bootstrap_stored_empty_regression.py`가 부재/손상을 구분하는 회귀를 갖고 있고, 현재 격리 의존 메서드의 fixture 누락을 실제 authored IsolateForLoad 로드로 보완한 뒤2개 PASS했다. 이것은 전체 신규 계정 생성/영속화/Maker 재접속의 통과가 아니며 그 전체 경로는 B3에 추가해 실행해야 한다. 사용자 제공28건/13명/후속기록없는11명은 수집 범위의 관측이며 실제 이탈 여부로 확정하지 않는다.

B1 형식 수집은 `PlayerBootstrapWorkflowSupportLogic`→`ResilienceShapeLogic`→기존 `ResilienceReportLogic` HTTP 큐에 구현했다. 이미 읽은 값을 migration 전에 투영하고 실제 로그인 성공 뒤에만 발행하므로 **이번 로그인의 입력 형식**이며 변환 후 최종 저장 형식이 아니다. 허용된 field/type/schema/array-length-bucket/codec/bundle만 남기고 값·문자열·금액·동적 map key/ID·계정 식별자는 전송하지 않는다. 공개 합성 자료에서 검토한 13영역/415경로·schema 번호 계약을 Python collector와 공유한다. 미지원 schema/codec·알 수 없는 필드·깊이/개수 잘림은 `incomplete=true`이며 정상 형식 입증으로 사용하지 않는다. 최대128 field·1,024 방문 node·컨테이너128항목·깊이12·형식8,192B다.

계정 RAM에서 build별 최대64형식을 중복 제거하고 collector는 world/environment/build/domain/SHA-256으로 모은다. 같은 transport sample 재전송은 관측 횟수를 늘리지 않는다. 외부 계정 식별자가 없으므로 횟수는 **형식 관측 횟수**이며 고유 계정 수가 아니다. 격리 영역과 물리 키 의존 영역은 제외한다. 기존 NEW 판정(foundCount0·originalRoots0·격리0)의 입력 부재를 RAM witness로 보존한 경우에만 정확13영역 전체를 `ABSENT/schema0/root missing`으로 발행하며, 성공 activation 및 보호영역0이 추가 조건이다. 기존 계정의 부분 누락·legacy owner·격리를 신규 계정 표본으로 바꾸지 않고 새 load 시 witness를 비운다. 이는 원문 계정을 생성·복원하는 기능이 아니다.

형식 큐는 최대64건/262,144B, 한 HTTP 봉투는 최대4형식/32,768B다. 기존 중앙 HTTP 예산·5초 flush·동일 본문 최대3시도/300초 만료를 사용하고 flag OFF는 미전송 형식도 폐기한다. cold transport 설정을 새로 읽거나 DB fallback하지 않아 추가 Get/Set0이다. 공개 합성13영역의 호스트 실제 producer→transport→collector 대조에서 4봉투(9,136/9,956/7,769/1,476B), 합계28,337B였다. 이것은 HTTP 바이트이며 DB 쓰기 크레딧이 아니다. 큐 상한·만료·OFF·전송 장애에 따른 관측 공백은 허용하며 전달 완료나 모든 계정의 수집을 보장하지 않는다. 새 collector reader와 `storage_shapes.py`/공개 계약 파일을 먼저 배포한 뒤 수집을 켜야 한다. 현재는 로컬 구현·호스트 검증이며 원격 배포·Maker 도착은 NOT_RUN이다.

B2의 `tools/msw/probes/resilience_corpus.py --write-fixture`는 고정 공개 seed·시각·GUID의 actual 빈 저장소 bootstrap13영역→정상 SaveDirty에서 합성 자료만 만든다. JSON 객체 순서는 canonical 사본에서 정리한 뒤 실제 codec/layout로 재직렬화하고 논리 동등성을 대조한다. 실제 계정 원문 bytes로 주장하지 않는다. current bundle/codec, split JSON, audio/display 누락과 알려진 dataVersion 보충의3 recipe가 정상 저장 입력23형식을 지원한다. 전체13 ABSENT 입력은 별도 명시 빈 저장소 recipe로만 연결하며 단일·부분·중복·기존형식과 혼합한 ABSENT는 거절한다. collector의 값 없는 `[{shapeHash,shape}]` 반출은 지원하는 정확한 형식만 합성 recipe에 연결하고, 미지원·incomplete·hash 불일치·개인 필드 추가는 실패한다. 정상 기본 계정으로의 대체는 없다. `synthetic_account_corpus.json`의77손상 입력 인덱스(named67+wholeSuite10)는 각 case 실행을 대신하지 않으며 미접속·희귀·미수집 형식과 전체 old-reader/Maker 왕복은 별도 미확인이다.

현재 B1 actual Lua producer/저장 접근 poison/개인값 제외/NEW 구분/flag·예산12개 PASS25.780s, collector7개 PASS0.817s다. B2는4 recipe·13영역·36 exact shapes(정상 저장23+전체 부재13), 생성 incomplete0이며 actual 생성→save→cold reload·보충 결정성·부분 ABSENT/개인필드/CLI 거절10개 full PASS101.791s, 알려진 schema 계약 추가 영향3개 PASS5.266s다. `DE_RESILIENCE_SHAPE_EXPORT`를 지정하면 B_NORMAL이 그 값 없는 입력도 검증하고 미지원 형식은 즉시 실패한다. 지정하지 않은 실행은 공개 합성 형식만 검증한 것이며 라이브 형식 전체를 입증하지 않는다.

B3 한 명령 gate는 live 기준 commit 인자를 받아 (1) corpus load→보충→save→reload의 정상 kick/격리0·repair 결정성, (2) new-write→live-load/save/reload→new-load, (3) ID삭제/한도축소/alias변경/schema상향 without migrator diff, (4) 정상 host credit 호출·4KB tier 비증가, (5) C 전체 회귀·flag교차를 실행한다. `tools/msw/live_resilience_gate.cjs --live-base … --summary …`와 handler/scenario manifest는 구현되어 일부 실제 case가 연결됐다. 필수 근거 누락·UNREVIEWED·SKIP은 실패이며 전 범위 통과는 아직 미완료다. 명령과 승인된 로컬 사본 조건은 기존 Release_Runbook을 따른다. host PASS는 Maker 빌드/native/20분 실측을 대신하지 않는다.

C는 서버-only+Maker-only+플래그 이중 제한이며 PUBLISHED는 주입을 무조건 거절한다. 실제 DB를 바꾸지 않고 isolated storage port의 read/response를 주입한다. 주입 대상의 UoW뿐 아니라 archive/journal/공유 mail/운영 inbox 등 종속 producer의 모든 write/delete도 in-memory durable 포트로 고정한다. 주입 세션에서 native writer/delete 접근은 즉시 테스트 FAIL로 만들며, 종료 시 native write/delete0 및 원문 before/after hash 동일을 검증한다. 실제 Maker DB를 변조한 뒤 복원하는 방식은 허용하지 않는다. 77행, 일시코드1000001/4/6,1000005,지연,카탈로그/alias,공유 메일/inbox,reporter불통,진행중UserLeave,OFF전환을 영구 회귀에 등록한다.

| 대표 C 시나리오 | 필수 기대 결과 | 현재 상태 |
|---|---|---|
| 6916 경로: 실제 commit 후 실패 ACK/확인 읽기 실패, 나중에 journal 확인 | 빠른 pending 응답·kick0·동일 거래 확정·중복지급0·WRITE_UNCERTAIN→회복 | 현 후보 host 안전성 PASS, 응답6초로 FAIL. 새 구현/Maker/보고 NOT_RUN |
| 실제 미저장·실패응답, 이후 정확한 이전 상태 확인 | absence만으로 취소/재지급 금지, 같은 frozen 값·증명된 replay 조건만 사용 | 현 후보 host 안전성 PASS, 응답6초로 FAIL. 무응답·새 구현/Maker NOT_RUN |
| 늦은 ACK+UserLeave/다른 독립 dirty 저장 | 오래된 callback이 다음 상태를 덮지 않음; 퇴장 저장은UserLeave에서 끝, 해당key 보존 | NOT_RUN |
| 각각의 pending 상태에서 on→off→on | 신규 replay/repair만 중단, reader·원문·receipt barrier 유지, 재추첨/강퇴 없음 | NOT_RUN |
| 71 raw backup+설정 repair, backup 없음/있음 | 격리 원문+미수령 참조 보존, 정상 ready 유지 | 결함 host 재현만; 수정 검증 NOT_RUN |
| 60·63 old/new ACTIVE와terminal·draft/receipt | 의도된 ACTIVE 정책 유지, terminal 권리 삭제0 | 조건부 결함 host 재현만; 수정 검증 NOT_RUN |
| collector/Discord 불통·queue full·재시작·duplicate·429 | 게임 영향0·report 추가Get/Set0·누락 표시·집계중복0 | NOT_RUN |

대표 회귀는 [합성 fixture](../../tools/msw/fixtures/storage/live_incident_6916_write_uncertain.json)와 기존 [league_ack_persistence_regression.py](../../tools/msw/tests/league/league_ack_persistence_regression.py)에 등록했다. 실제 로그의 확인 실패1회와 현 후보의 pending 경계를 재현하려고 연속3회 주입한 합성 조건을 구분한다. 현 후보에서 3분기(ACK 유실/미반영/늦은 commit)의 kick0·실제 잔액/영수증 기준 지급1회·중복0·최종Ready=true는 PASS, 최초 응답은 모두6초로2초 계약 FAIL이다. 전체파일10개 테스트 실행 exit1(신규 시간검사3개 subtest 실패), 파생 지표 보완 뒤 신규2개 재실행도 exit1이었다. 제품 코드는 변경하지 않았고 skip/expectedFailure로 실패를 숨기지 않았다. native I/O·클라이언트 화면 응답·실제 보고 도착은 이 host 검사의 범위 밖이다.

Maker UI는 Navigate 경로, execute_script마다 normal logs 확인, sourceMap/build와 관측 시간을 남긴다. 플레이북1~10과 새→a23→새 실제 Maker 롤백은 기존 런북에 결과별 PASS/FAIL/NOT_RUN을 기록한다. 아직 실행되지 않은 항목은 임의 PASS로 바꾸지 않는다.

### 정본 카탈로그·롤백·검증 매트릭스

정본 카탈로그 전체를 배포 gate에서 검증하며 RLS 사본·last-good·과거 상세 정의 전환은 사용하지 않는다. 런타임에서는 저장 필수 계약과 전체 배포 준비를 구분하고 오류가 영향을 주는 기능만 차단한다. alias는 저장 해석용 사전으로 `(codecId,fingerprint)`별 출시 이력을 보존하며 최신 map으로 추측 decode하지 않는다. 이 reader가 작동하더라도 정본 alias CSV의 순번·이름 변경·삭제·재사용은 배포 gate에서 거부한다. 신규 writer는 a23가 읽는 wire/ID 의미를 유지한다. reader와 비활성 writer를 같은 단일 배포에 넣더라도 a23가 못 읽는 형식을 쓸 권한이 생기는 것은 아니다.

| 입력/경로 | 요구 | 현재 새 설계 상태 |
|---|---|---|
| a23 정상·구형·현재 대표 사본 | new load→보충→save→reload, 미완료 작업/receipt/보유권 동일 | NOT_RUN(기존3커밋의 제한된127건과 별도) |
| 새 writer ON→OFF | 동일 저장본 읽기와 안전한 저장, 원문/backup/권리 유지 | NOT_RUN |
| new→a23 load/save/reload→new | 정상 형식·quarantine/저널 선택키 무시해도 안전, 의미 보존 | host 일부 기존 증거만; 확대host/Maker NOT_RUN |
| 이미 a23가 거부한 손상 | raw 불변·new 격리, old 기존 거절은 별도 표시 | old 정상로드 성공으로 세지 않음 |
| old/new shared market/mail/flags 동시 writer | unknown 필드·receipt·revision 보존, stale overwrite0 | 확대경로 NOT_RUN |
| 지원 못 하는 future/schema/opaque codec | default 저장0, source/참조 보존, bounded decode | NOT_RUN |

새 quarantine/복구 sidecar를 old가 무시해도 안전해야 한다. 그 표식만 있어야 중복 지급을 막는 새 형식은 a23 혼재/롤백 중 금지다. 운영자 repair는 게임측 기존 권한·감사·CAS/UoW를 이용하고 collector에 MSW DB 쓰기 자격을 추가하지 않는다. online reload는 대상 closure의 세대·dirty·미확정 write를 확인하며 unrelated state를 덮지 않는다.

### 단계별 커밋·검증 및 단일 배포

| 단위 | 산출물 | 완료에 필요한 증거 |
|---|---|---|
| P0 | 아래77행 정정·leaf rule/의존표·안전 정책 | 정적 근거 및71/60/63 결함 재현 범위 표시 |
| P1+A | noDB report/60초분모·집계·SEV·회귀·sourceMap | synthetic 규칙/저표본·실제Maker→collector→testDiscord |
| B | privacy shape/generator/corpus/단일gate | 정상/손상·old/current·credit tier·CSVdiff 회귀 |
| P2+C | raw backup71·공유메일/카탈로그·원인보존·부트대기 | 손상+다른쓰기 조합과부트권리·원문보존 |
| P3+C | 이번 배포의 core7 영역/physical/dependency 격리(부분 writer 제외) | 정상 계정 진행·독립 영역 쓰기·손상 원문 불변·old roundtrip |
| P4+C | 대표17개군과 전수 handler manifest의 저장형태별2초응답·frozen 후속처리·예외단계/기존dirty보존·client51개군 | latecommit/notcommit/lateack/leave·Batch부분ACK·paid/shared권리·on/off·중복지급0; manifest 미매핑은FAIL |
| P5 | 접속중reload·운영수리/감사 | 권한·expectedrevision·dirty충돌·미지급권 보존 |
| P6 | 신규검증shadow/enforce·기능별kill | on/off전후 reader·barrier·새writer안전 |
| P7 | 현재C11 실제20분·p95/max·HTTP·문서·런북리허설 | exact source fingerprint/계정조건·구버전Maker왕복·PB1~10 |

9/28의7.7크레딧/분은 **과거 기록**이다. 현재 baseline 측정과 패치 후 동일조건 재측정이 필요하며 Get/Set별 bytes/과금구간/native 오류·실패charge 미확정을 함께 보고한다. Maker main의 무관 변경이 섞인 측정이면 clean candidate 실측으로 표시하지 않는다. 라이브1000005 집계는 수집 window/coverage/중복incident를 구분한 별도 운영 증거를 붙인다.

현재 기준 재측정 상태(2026-10-20): 기존 계측 경로로 실제20분 관측을 완료했다. elapsed=1,201.162초, Set226/11.2891분당, Get430/21.4792분당이다. 이 측정의 계정·행동 조건이9/28 C11과 같지 않으므로7.7 대비 증감비/퇴행률을 계산하지 않는다. 이는 청구 잔액이 아닌 기존4,000바이트 크레딧 모델에 따른 계측 합계이며, 상세 시나리오·계정 조건·소스 fingerprint와 계측 보완 커밋 `6716ab79`는 [DB_Optimization_Summary.md](DB_Optimization_Summary.md)의 현재 측정 절을 정본으로 따른다. 이 값은 구현 전 현재 작업 트리의 관측으로서 clean 후보 전체P0~P7+A/B/C의성능PASS가아니다. 신규복원력패치후동일조건P7재측정은여전히NOT_RUN이다.

### P0 확정 분류표 초안 — 77행

이 표는 정적 재검증에 따른 **승인 대상 최종 정책안**이며 런타임 동작 완료 선언이 아니다. `Δ`는 입력 표의 유형·전제·권장 조치에 정정이 있는 행이다. 아래 근거는 `7e1ce194`의 file:line이며 terminal=T, 메모리 격리=I로 표기한 부분은 **현 코드**다. 60·63·66·71만 명시된 isolated host probe가 있고 나머지는 정적 근거다.

경로 약어는 모두 `RootDesk/MyDesk/` 기준이다. PDB=`Shared/Persistence/PlayerDBManagerComponent.mlua`, REG=`Shared/Persistence/PersistenceDomainRegistryLogic.mlua`, BWB=`Shared/Persistence/PersistenceBootstrapWriteBatchLogic.mlua`, REC=`Shared/Persistence/PersistenceRecoveryLogic.mlua`, LAY=`Shared/Persistence/PersistenceAccountLayoutLogic.mlua`, SAVE=`Shared/Persistence/PlayerSaveCoordinatorComponent.mlua`, PCD=`Shared/Persistence/PersistencePayloadCodecLogic.mlua`, TKC=`Shared/Persistence/PersistenceTextKeyCodecLogic.mlua`, ALIAS=`Shared/Persistence/PersistenceCodecAliasCatalogLogic.mlua`, SHAPE=`Shared/Persistence/PersistenceRecordShapeCodecLogic.mlua`.

READY=`Shared/Common/ProjectReadinessLogic.mlua`, CONTENT=`Shared/Catalog/ContentValidatorLogic.mlua`, MIG=`Player/Application/AccountMigrationLogic.mlua`, HOOK=`Player/AccountLoginHookRegistryLogic.mlua`, BOOT=`Player/Application/PlayerBootstrapLogic.mlua`, RESET=`Operator/Application/OperatorAccountResetLogic.mlua`, OPS=`Operator/Storage/OperatorOperationStorageLogic.mlua`, GLOBALMAIL=`Mail/Application/GlobalMailCampaignLogic.mlua`, POLICY=`LiveOps/Catalog/OperationsPolicyCatalogLogic.mlua`, PCL=`Season/Domain/PaidCrystalLedgerLogic.mlua`, CORE=`Player/PlayerCoreDataComponent.mlua`, RMS/RSL=`Player/PlayerResourceMigrationSupportLogic.mlua`/`PlayerResourceSupportLogic.mlua`, MARKET=`Player/Domain/PlayerResourceMarketDomainLogic.mlua`, ENT/COM=`Season/Domain/EntitlementStateDomainLogic.mlua`/`CommerceEntitlementDomainLogic.mlua`.

CDC/CPP/CDL=`Character/State/CharacterDataComponent.mlua`/`Character/Policy/CharacterPersistencePolicyLogic.mlua`/`Character/Domain/CharacterDomainLogic.mlua`, USE=`Skill/Catalog/UniqueSkillEvolutionCatalogLogic.mlua`, PIC/PIS/BIND=`Inventory/PlayerInventoryComponent.mlua`/`Inventory/PlayerInventorySupportLogic.mlua`/`Inventory/Policy/InventoryEquipmentBindingPolicyLogic.mlua`, SDC/SFR=`Squad/SquadDataComponent.mlua`/`Squad/Policy/SpecialFormationRulesLogic.mlua`.

PRS/PJC/PJS=`Exploration/State/PlayerRunStateComponent.mlua`/`PendingJobComponent.mlua`/`PendingJobSupportLogic.mlua`, FSP=`Facility/Policy/FacilityStatePolicyLogic.mlua`, SETTLE=`Exploration/Application/ExplorationSettlementServiceLogic.mlua`, RETAIN=`Shared/Storage/AutoSnapshotRetentionLogic.mlua`, DEFEAT/REWARD=`Exploration/Domain/ExplorationCombatDefeatDomainLogic.mlua`/`ManualRewardSummaryDomainLogic.mlua`, PLUNDER=`Exploration/Policy/ManualExplorationRivalPlunderPolicyLogic.mlua`, HIST=`Replay/State/RunHistoryComponent.mlua`, OBJ/OUT=`Objectives/Policy/ObjectiveProgressPayloadPolicyLogic.mlua`/`Objectives/State/PlayerGameplayFactOutboxComponent.mlua`, LEAGUE=`League/State/PlayerLeagueComponent.mlua`. MAIL은1~39행에서 `Mail/Application/GeneralMailLogic.mlua`,40~77행에서 `Mail/State/PlayerGeneralMailComponent.mlua`이다.

아래 코드 위치와 당시 처리는 P0 조사 기준이다. 최신 구현 증거는 각 회귀와 현행 소스를 따른다. 사용자 축소 지시에 따라 전체 카탈로그 fallback과 항목별 부분 writer는 이번 배포에서 제외하며, 과거 항목별 권고는 완료된 기능을 뜻하지 않는다. 현재 원문 보존은 도메인/키 읽기 전용 격리로 유지한다.

| 행 | 정정 | 코드 근거·조사 당시 처리 | 재분류 | 대처안 | 보존·경제·롤백 조건 |
|---|---|---|---|---|---|
| 1 | Δ | PDB:255–258는 PlayerComponent/ProfileCode 부재를 `PLAYER_ID_MISSING`으로 종료. 재시도 목록(:816–817)에 없으므로 terminal. | T **가능성**, 원인 미확정. 플랫폼 값 지연인지 구성/생명주기 오류인지 증거 없음. | 소유 엔티티가 유효한 동안 메모리 기반 짧은 readiness 재확인; 부재 지속은 계정 읽기 불가로 보고. 엔티티 소멸이면 작업 중단. | 세션 ProfileCode를 임의 생성하거나 UserId와 무조건 대체하지 않는다. 새 계정 판정·저장 금지. 추가 DB 조회 불필요. |
| 2 | — | READY:61–113의 전역 카탈로그/콘텐츠 gate 실패 → PDB:261–267 `CATALOG_NOT_READY`; :826–847 최대 시도 소진 후 terminal. | K 유지. 단 준비 지연과 결정적 검증 거부를 구분해야 함. | 정본 typed/교차 참조를 배포 전에 검증하고 런타임에는 실패한 기능만 unavailable로 분리한다. 저장 필수 계약과 전체 배포 준비를 구분하며 RLS·last-good 전환은 사용하지 않는다. | 카탈로그 오류를 빈 계정이나 신규 계정으로 해석하지 않는다. 경제 계산을 임의 기본값이나 과거 상세 정의로 대체하지 않는다. |
| 3 | Δ | BWB:144–154의 BatchGet/페이지 실패 → PDB:813–843. 접두사는 BATCH_GET_/LEGACY_BATCH_GET_이고 1000001/4/6만 재시도; 1000005는 즉시 terminal. | T와 영구 오류/잘못된 인자·타이머 장애를 분리. 모든 `<n>`이 T는 아님. | 알려진 일시 읽기 오류만 재확인. 1000005는 즉시 같은 주기로 반복하지 말고 크레딧 회복 주기로 미룬다. 필수 계정 데이터가 끝내 읽히지 않을 때만 제한 접속. | 읽기 오류 ≠ 빈 계정. 전체 읽기 실패를 영역의 빈 데이터로 치환 금지. 쓰기 미확정의 재전송 정책을 이 경로에 섞지 않는다. |
| 4 | Δ | `PersistenceRecoveryLogic.Preserve`·`PlayerBootstrapCommitSupportLogic.Commit/Resume`: 원본/최종 계정 값을 사전 동결하고 참조 수집 뒤 사본 GUID 키/manifest를 첫 사본 쓰기 전에 고정. BACKUP과 ACCOUNT_WRITE 구분. | 일시 native1/4/5/6·예외와 미확정 사본 쓰기, 원본/사본 무결성 실패를 구분. | 기존 계정은 영향 물리 키/의존 영역만 보호하며 독립 플레이 유지. 10/30/60/300초 자동 재개(quota 최소60), 같은 사본 exact readback·동일 bytes 재전송. 고정 manifest 키는 timeout/exception 뒤 부재만으로 재전송하지 않음. manifest 확인 뒤에만 계정 쓰기. 확정 뒤 원문/세대 대조 및 자기 barrier만 해제; 전체 재로드 없음. 신규 계정 부분 준비 금지. | 호스트 신규20 PASS54.638s, 기존 bootstrap32 PASS157.610s·write recovery4 PASS12.502s. 합성13roots+3refs의 정상 backup20Get/17Set은 실제 a23 Preserve와 동일(추가0), 계정1Transact. old ReadSnapshot 원문 동일, 독립 dirty7/saved3·다른 pending 보존, LOGIN_FACT 지연 후1회 확인. 충돌은 수리 대기, manifest 늦은 완료는 sparse 확인 유지. 실제native/Maker/20분과금 및 프로세스 유실 리허설은 미실행. |
| 5 | Δ | BWB:208–212는 code≠0뿐 아니라 code=0/불완전 ACK도 BOOTSTRAP_WRITE_*; PDB:802는 이 접두사를 UnsafeSession으로 전환. `BOOTSTRAP_OWNER_GONE`은 PDB:118에서 **owner 쓰기 전** 반환하며 :802의 Unsafe 조건에 없음. | T/쓰기 결과 불명/소유 엔티티 소멸을 분리. | 최초 payload·물리 key·거래 ID·사본 ID를 동결해 확인/roll-forward. owner 소멸이면 해당 세션 작업 중단. 재로드 결과로 실제 커밋 여부를 정산. | “재로드=재시도”만으로 안전하지 않다. 신규 GUID, 첫 지급, 사본, 마이그레이션을 다시 계산하면 중복·identity 변경 위험. 결과 불명에서 무조건 이전 메모리로 롤백 금지. |
| 6 | Δ | 과거 PDB:418–425의 Characters 보정 Save 실패. 현재 `PlayerBootstrapWorkflowSupportLogic.Activate`·`PersistenceRecoverySupportLogic.HoldWriteRecovery`·`AccountLoginHookRegistryLogic.RunLoginWithProgress`. | 명시적 quota 거부/결과 불명/제출 전 검증·예외 분리. | 최초 Characters+기존 journal 바이트를 보관하고 Characters·ActiveRun·PendingJobs 보호. 필수 안전 훅과 독립 훅을 마쳐 플레이를 열고, 확정 뒤 미실행 의존 훅만 직렬 재개. 완료/예외 훅은 반복하지 않음. | 호스트 `bootstrap_run_lock_recovery_regression` 15개 PASS. 정상 추가 IO0, 합성 550B/2키에서 확인 1 BatchGet=2 Get 크레딧 모델, 증명된 미저장 replay만 추가 Transact 1회=4 Set. 새 계정 키/스키마/영구 진행표 없음. 원본 계산 재실행0; RESET/Closing은 ready 개방 금지. Maker·실측 과금·구버전 전체 재로드는 별도 게이트. |
| 7 | Δ | RESET `OnAccountLogin`의 inbox 실패 → OPS `Read/ReadInbox`가 nativeCode 보존 → `PreserveResetLoginFailure` → 기존 보호 read timer. | 1000001/4/5/6 읽기만 T. 해독·버전·대상 불일치/부재는 자동 재시도하지 않음. | 동일 native owner의 hydrated 문자열·세대와 activation을 보존하고 경제 보호 홈에서 sparse 재확인. RESET은 deferred로 남으며 성공 뒤 이미 완료한 훅/보상은 반복하지 않고 남은 훅만 진행. | 정상 추가 IO0·새 DB키/lease0. 기존 SharedStorage adapter는 일시 오류당 최대3Get, quota는1Get; 작은 inbox의 성공 재확인 추가1Get 모델. OFF/Closing/owner·원문 변경/다른 pending write는 보호 유지. 확정된 frozen participant만 이전 witness/세대를 대조해 갱신. authorized RESET 승인/fence/kick은 유지. |
| 8 | Δ | GLOBALMAIL:227–234는 state 실패 또는 stale에 throw → HOOK:38–41 false → PDB:451–452 LOGIN_HOOK_FAILED. | T/K/A/E 가능: stale/읽기 실패뿐 아니라 공유 문서 검증 실패도 전달될 수 있음. | GeneralMail claim/변경을 격리하고 나머지 로그인 허용. 전역 캠페인 최신 상태와 개인 claimed/receipt를 함께 확인한 뒤 해당 메일 기능 자동 해제. | stale last-good만으로 폐기된 캠페인을 지급하면 안 된다. “읽을 수 있음”과 “지급 가능한 최신 상태” 분리; 전역 메일을 신규/빈 캠페인으로 저장 금지. |
| 9 | Δ | 과거 MAIL:13–17 descriptor.warnBytes·POLICY:63–65 오류가 HOOK 밖 LOGIN_HOOK_FAILED로 전파. 현재 `PersistenceCompositionLogic.InstallLoadIsolationPorts`가 검증된 메모리의 MAIL/OperationsPolicy 오류를 전달. | K 유지. 계정 데이터 이상이나 재시도 가능한 DB 오류로 분류하지 않음. | MAILBOX_MAINTENANCE/GLOBAL_MAIL/PERSONAL_MAIL만 보류하고 독립 로그인 훅·필수 RESET은 기존 경계를 유지. 기존 우편 poll/hint도 잘못된 카탈로그 재해독·추가 IO 없이 보류. | `login_catalog_guard_regression` 8개 호스트 PASS. 정상 추가 Get/Set0, 오류 guard 자체 IO0·신규 키/타이머0. 재개한 본래 우편 정리/배송 업무는 기존 데이터별 IO가 발생하며 전체 재개 비용을 0으로 주장하지 않음. fallback 정책값 없음. 고정 CSV의 현 인스턴스 자동 정상화는 구현하지 않음. 정정 배포의 새 인스턴스 검증이 실제 해제 경로이며, 기존 poll의 미실행 훅 재개는 검증 결과가 실제 정상 전환한 경우에만 허용. 원 수령 fresh-authority 검증 유지. |
| 10 | — | PDB:431–435 ReportLoginWriteBudget 실패면 terminal. 이 시점은 bootstrap/reconcile 쓰기를 이미 실행한 뒤다. | K(코드 회귀) 유지. | budget 초과는 경보/측정 사건으로 전환; 이미 성공한 계정 로드를 되돌리지 않는다. 초과를 유발하는 반복/추가 쓰기 경로를 차단. | 비용 gate 해제와 중복 지급 gate 해제는 다르다. 성공 ACK와 receipt는 보존; 단순히 count를 초기화해 숨기지 않는다. |
| 11 | Δ | `LoadUserJson`→manual `PrepareRunClaim`/`ClaimManual`, auto simulation/`AutoEnvelope`가 nativeCode·failureStage·detailCode를 보존. `PlayerBootstrapLogic`은 명시 deferred 결과와 기존 BOOTSTRAP_HOOKS 복구를 연결. | T 읽기 / 부재·해독·형식 오류 / frozen 쓰기 UNKNOWN 구분. | 원 run/job·version·draft 참조와 물리 의존 closure를 유지하며 독립 로그인·플레이 허용. 명시적 일시 읽기 또는 보관된 쓰기만 자동 재개; 다른 run으로 교체·포기·새 지급 금지. 확정 AUTO_LAZY_READY만 같은 job witness version 갱신. | 신규 호스트14개 전체 PASS31.976s(a23 terminal draft reader·actual producer counter 포함), collector23개 PASS0.953s. 원문/헤더·개인 지급 보존 및 lost ACK는 actual UoW/coordinator, 보상 공식·일부 성공 application은 명시 포트. 기존 manual claim12/run-lock15 회귀 PASS. 정상 추가 IO0·새 스키마0; 실패 draft 확인은 회당1Get 모델, 성공 정산 원비용 별도. 재시작 전체 계정/Maker 재현은 별도 게이트. |
| 12 | — | RETAIN:213–215는 모든 SaveArchive 실패를 AUTO_ARCHIVE_SAVE_*로 포장. :259–281 codec/chunk 저장 실패 전파. 원표가 지정한 CHECKPOINT/JOURNAL *_LIMIT은 결정적. | C 유지(지정 LIMIT 계열 한정); AUTO_ARCHIVE_SAVE 전체는 T/A/E도 포함. | 제한 초과 archive는 해당 기록 저장/정산만 보류. 과거 읽기 한도와 신규 쓰기 한도를 분리하고, 보상 영수증과 재생 기록의 결합을 풀어도 되는지 검증 후 독립화. | 리플레이 버리기로 정산을 강제 성공시키지 않는다. 이미 존재하는 보상/draft/receipt 참조는 보존. 새로운 archive 형식은 old reader 검증 필요. |
| 13 | Δ | RESET `OnAccountLogin` → receipt-bound `BuildCompletionProof`/`ResumeCompletion` → 실제 `Finish`·shared CAS·audit·job transition. | E/A/T/미확정 쓰기/예외 구분; native provenance 없는 실패는 자동 반복하지 않음. | 같은 native owner·operationId·actor/target·scopes·resetEpoch·원 receipt와 현재 권한이 일치해야 남은 정리만 실행. 시장/메일 CAS는 fresh 재대조, audit은 고정 payload와 검증된 결과, Diamond는 frozen publication 조회/CAS/index 단계. 개인 초기화·완료 훅 재실행0. | `operator_reset_completion_recovery_regression` 19개 호스트 PASS(18+읽기13 묶음31 PASS159.060s, 감사 사본 고정 추가1 PASS2.752s). 정상 추가 IO0·새 DB key/schema0. 작은 합성 MAIL 성공 재개는 실제 inbox pruning 포함 9 Get + 3 Set 모델(job 374B/receipt 284B/audit 375B, 각≤4KB; adapter 재시도·실제 tier 별도). a23 실제 operation reader/writer 왕복 PASS이며 전체 계정/Maker 롤백·과금 실측 아님. RAM 유실된 cold UNKNOWN은 저장된 감사 또는 inactive Diamond body만 증거로 쓰며, 원 bytes/증거가 없으면 보호 유지·경보. |
| 14 | — | BWB:117–128은 nil+Version=*0와 저장된 빈값/잘못된 타입을 구분. :159–161는 격리 가능한 key만 격리, 그 외 terminal. | E 유지(저장 값이 잘못됨); native 타입 계약 이상은 별도 진단. | 영역 opaque raw 보존, writer 차단, 검증된 독립 기능만 활성화. null/empty를 신규 기본값으로 치환 금지. | 현재 ValidateLoadedPayloads는 첫 오류만 반환한다. 복수 손상 입력에 대한 재현 필요. 물리 bundle의 원문과 legacy shadow authority를 그대로 유지. |
| 15 | — | PDB:197–202 반환계정 missing key는 6개 격리/7개 terminal. :300–305는 격리 제외 후 key count 재검증. | D 유지. 다만 구버전에 실제 없던 신규 영역이면 A(명시적 migration 필요). | 기존 버전이 증명된 경우에만 additive migration. 그 외 missing domain은 unknown으로 격리하고 계정 진행을 독립 경로로 제한. | “없음=0개/미수령” 금지. schema/마이그레이션 증거 없이 인벤토리·영수증 생성 금지. 신규·복귀 판정 경계 회귀 필수. |
| 16 | — | BWB:173–179 stable owner가 비었을 때 legacy owner 읽기, legacy 기본 key set 일부면 LEGACY_USERID_PROFILE_PARTIAL; terminal. | D 유지, 이전 owner 식별/주소 전환 이슈도 포함. | legacy 원문을 authoritative 후보로 보존하고 읽을 수 있는 부분만 열람; 안정 owner로의 부분 복사·신규 계정 생성은 금지. 명확한 source와 완전성 확인 후 이관. | 다른 owner keyset을 합쳐 빈 구간을 채우면 안 된다. 두 주소에 존재하는 데이터의 최신성/receipt 정산을 별도로 증명해야 함. |
| 17 | Δ | LAY:38–81, :93–94는 Core bundle 오류 거부. :207–213의 예외는 Quest만이라 Core+Resources terminal. | E 중심이나 FORMAT/필드/멤버 수는 A 또는 D/K도 가능. | Core+Resources 물리 bundle 전체 보존·쓰기 차단. 검증되지 않은 wallet/identity 없이 경제 진행 금지, 독립 데이터 열람/무보상 기능은 제공. 알려진 출시 wrapper는 명시 reader로 지원. | 오래된 Resources shadow key로 fallback 금지(:39). 두 영역이 한 물리 key이므로 field 분리 전에 sibling 원문 보존을 증명해야 한다. |
| 18 | Δ | LAY:211–222는 Quest bundle decode 실패 시 Quest/Achievement/Outbox 제거한 임시 view를 만들고 physicalConfirmed는 원문 유지. REG:377–379는 ActiveRun/PendingJobs도 차단. | E뿐 아니라 A/C/D/K 혼합 가능. | 현재 그룹/경제 종속성 barrier 유지, 원인별 재로드·해제 추가. 그룹의 정상 member만 쓰려면 원문 보존 serializer 검증 선행. | shadow legacy key를 재활성화하면 이전 수령 상태로 되돌아갈 위험. REC 전체 재해독을 고치지 않으면 로그인 쓰기에서 terminal 가능. |
| 19 | Δ | LAY:41 하드 280000, :76 descriptor.maxBytes를 **읽기에도** 적용. descriptor nil도 MEMBER_LIMIT에 섞임. | C/K(설정) 및 descriptor 구성 오류 K. | 과거 허용 크기는 안정된 reader envelope로 지원; 신규 write budget과 분리. 초과 항목은 읽기 가능한 경우 열람하면서 추가 쓰기/성장만 차단. | 무제한 해독은 금지: CPU/메모리/압축 팽창 상한은 유지. 원문 크기가 플랫폼 저장 한도와 다르면 단순 한도 제거로 해결 불가. |
| 20 | Δ | PCD:213–220 input/JSON; REG:402–405 pcall 예외를 PERSIST_CODEC_EXCEPTION으로 포장하고 6개만 격리; PDB:334–338 나머지 terminal. | E뿐 아니라 CODEC_EXCEPTION은 K(코드/카탈로그 호출 예외)도 가능. | raw를 opaque로 보존하고 smallest safe domain/physical closure 차단. 오류 context/ruleId를 보존해 parser 손상과 구현 예외를 구분. | 예외를 모두 “깨진 데이터”로 분류하면 정상 유저를 불필요 격리. decoder 실패에서 빈 logical JSON 저장 금지. |
| 21 | Δ | PCD:264–289/:296–316/:397, TKC:323–331/:832–833은 codec 불일치·future schema·잘못된 wrapper 필드를 같은 계열로 거부. | A만 아님: 잘못된 domain codec/invalid type은 E/K 가능. | 확인된 출시/reader-first 버전만 해독, unknown version은 raw 그대로 보존·write 차단. 변경 없는 known raw의 읽기와 semantic schema 검증을 분리. | future schema 번호를 현재 버전으로 낮추는 “관대한 읽기” 금지. a23a64a6가 새 wire를 읽지 못하면 writer는 off 유지. |
| 22 | Δ | ALIAS:105 행수, :167–202 codec별 사전/지문, TKC:333–336 저장 지문 일치 필수. READY:61–104에 alias **전용** 검사 없음. 하지만 READY:108→CONTENT:631→:103–117의 Manifest 존재/EXACT 행수/PK 검사는 있음. | K/A 유지하되 “행 하나→Characters·ActiveRun 전부 지문변경”, “준비 검사 없음” 단정 정정. | 출시 `(codecId,fingerprint)` 저장 사전과 reader는 불변이다. 정본 alias CSV의 변경·삭제·재사용은 배포 gate에서 거부한다. 기존 저장 해석용 ID·별칭만 동결하며 전체 카탈로그 snapshot은 보존하지 않는다. | Manifest 미갱신 행 추가면 전역 CATALOG_NOT_READY. Manifest 갱신+기존 codec 사전 변경이면 **그 codec** 기존 wrapper가 실패. 전역 fingerprint 비교를 단순 제거하면 alias 재매핑으로 재화/진행 의미가 바뀔 수 있다. |
| 23 | Δ | TKC:343–347 ALIAS_PREFIX는 앞선 punctuation 검증과 내부 escape 불일치; :374–379 token/inner schema 거부. | ALIAS_PREFIX는 K(불변식/구현), ALIAS_TOKEN은 E/K, SCHEMA는 A/E 가능. | 모르는 alias token은 값으로 추정하지 않고 원문 보존; correct frozen dictionary reader 적용 가능 여부 확인. 데이터 손상만 운영 수리, 코드 불변식은 패치. | UNKNOWN alias를 삭제하거나 raw property로 저장하면 의미 유실. 원문 byte 기반 fixture로 old/current reader 결과 일치 필요. |
| 24 | Δ | TKC:669–747 checksum/stream decode, :821–843 envelope; PCD:268–275/:300–307 envelope limit. | E 중심이나 SCHEMA/CODEC/ENVELOPE_FIELDS는 A/K, 크기 상한은 C. | checksum/stream 손상은 immutable raw 격리 및 검증 가능한 원본 복원; known format 확장은 별도 reader; 과거 크기는 bounded compatibility reader. | checksum 오류에서 부분 decode된 보상을 사용하거나 숫자를 보정하면 안 된다. hard expansion guard 유지. |
| 25 | Δ | PCD:234–258는 EXPLORATION_RECORD_* envelope reader를 **직접** 분기; SHAPE:166–247 구조/범위 검증. ActiveRun descriptor에 주어지면 reachable. | E/A/C/K 혼합. “도달 가능성 낮음”은 근거 없는 빈도 추정이라 제거. | account ActiveRun로 허용된 wire인지와 archive record wire인지 명시 경계 유지; 알려진 fixture만 통과. 실패 원문/외부 참조 보존하고 해당 run만 보류. | 단순 decoder 통과는 PlayerRunState 의미 검증 성공이 아니다. record.root가 run인지 추정 변환 금지. |
| 26 | Δ | TKC:123 및 :217–229 rowFormat/shape/size 거부. :48은 **encoder**의 logical size gate; :229는 reader size gate. 현재 RunHistory 격리. | PERSIST_HISTORY_LOGICAL_SIZE는 C, ROWS는 E/A/C 혼합. | 기록 단위 격리가 정확한 경계를 복원할 때만 해당 기록 제한, 그렇지 않으면 RunHistory 전체 read-only; 정산 receipt 종속성 유지. | reader size만 완화할 때도 1MiB 이상의 팽창 안전 검토. 모든 history 삭제/entries={} 저장 금지. |
| 27 | — | REG:247–256 descriptor schema와 동등 비교; :288–295 validation 실패의 6개는 격리. primary는 MIG:17–27 마이그레이션 후 이 gate에 도달. | A 유지하되 모든 이전 schema가 바로 실패하는 것은 아님(기존 migrator 존재). | 버전별 reader/migrator와 catalog schema 전환을 묶는다. 새 enforcement는 shadow 가능하나 기존 경제 안전 guard는 유지. unknown/future는 writer 차단. | CSV schemaVersion만 올리면 구·신 reader 양쪽이 거부할 수 있음. “shadow에서 schema mismatch도 저장 허용”은 금지. |
| 28 | Δ | PCL:109–114는 core2 ledger 검증; core1 이외 또는 core1+기존 ledger 거부. | A 중심이나 schema1+ledger 불일치는 B/E도 가능. | 알려진 과거 schema만 lossless migration; future/모순 상태는 PlayerCore 및 유료·관련 wallet 기능 보류, 검증 가능한 비경제 경로 계속. | schema를 낮춰서 ledger를 다시 만들면 과거 결제 합계/첫 구매 이력 중복 또는 손실. |
| 29 | — | PCL:106–107는 Core **또는 Resources**가 table 아님. PDB:143–148는 publicOwner 보충 입력 부재/비table. 실제 일부 입력은 더 앞선 codec gate에서 거부됨. | E/D/내부 K로 분리 필요. | 원인 domain/단계를 보존, 값이 불명인 경제 영역만 안전 closure로 묶어 보류. 기본 ledger 생성 금지. | 이 코드만 보고 “Core 손상”으로 단정하면 정상 Core까지 잘못 수리. Resources.appliedOps가 legacy ledger 증거라는 의존성 유지. |
| 30 | — | PCL:57–82 합계·epoch·receipt 검증; :110–111/:139 PAID_LEDGER_INVALID. | B(불변식 위반) 유지, 과거 버그 원인 단정 금지. | 유료 원장/해당 지갑·결제 사용 차단, 읽을 수 있는 무관 데이터 열람 허용. immutable purchase receipt/공유 증거를 대조한 운영 수리만. | total을 receipt 합으로 임의 재계산하거나 coverage를 COMPLETE로 올리면 안 된다(legacy archive는 부분 집합). |
| 31 | — | PCL:119–136는 old appliedOps를 읽고 :125에서 **coreData.ownerProfileCode를** receipt에 주입; :131 불변식 거부. :148–152는 owner/purchase/product 일치를 authoritative 검사. | B/A 유지. **“세션 owner로 명확히 수리 가능” 권고 삭제.** | missing owner는 stable storage address, core identity, 구매 ID/기존 receipt 등 독립 증거가 일치하는 명시 migration에서만 복원. 증거 없으면 해당 결제 영역 보류·운영 수리. | 현재 접속 계정이라는 사실만으로 과거 receipt의 소유자가 확정되지 않는다. legacy UserId→ProfileCode 이관·운영 복원·공유 문서와 혼동 가능. firstPurchase=true나 금액 추정 금지. |
| 32 | Δ | CORE:33–39 initialized/owner/publicOwner/ledger 필수. PDB:362 초기 Hydrate가 :370 publicOwner 보충보다 앞섬. EnsurePublicOwnerIdPayload(:150–158)는 publicOwnerId만 생성하고 initialized는 보충하지 않음. | A/D/B 구분. **순서 역전은 확인**, “initialized도 새 GUID로 명확 수리”는 틀림. | publicOwner 미도입임이 증명된 출시 schema migration에서만 보충을 첫 strict validation보다 앞에 이동. 이미 발급된 식별자 손실이면 기존 snapshot/참조로 복원, 불명은 identity 쓰기 차단. initialized는 별도 증거 규칙 필요. | `Shared/Storage/AsyncSnapshotLogic:63`은 snapshot ID를 publicOwnerId에서 만들고 League 등록/roster가 참조한다. 이미 발급된 ID를 새로 만들면 유저가 이중 등록되거나 이전 참조 유실. 최초 생성 ID는 거래별 동결/멱등 필요. |
| 33 | Δ | RMS:264–271 missing/잘못된 scalar/future를 구분, MIG:47–52 DOMAIN_MIGRATION_FAILED+detail로 반환, terminal. | future/known historical mismatch A; missing/invalid type은 D/E/B도 가능. | wallet을 추정하지 않는 Resources 격리, 지원되는 과거 schema만 migration. 안전한 비경제 읽기는 별도 projection으로 제공. | 원표 “격리 유지(core라 T 유지)”는 서로 모순. 현재는 terminal이고 목표는 unavailable 기능으로 전환. schema 누락을 임의 현재 버전으로 채우지 않는다. |
| 34 | Δ | RMS:187–210은 present map의 type/schema 검사. wallet/appliedOps/financialOps/energySpendAmounts/energyRefunds 등 포함. unversioned table는 :211–212→:285–287에서 이미 header만 보충. | future=A, 타입/잘못된 header=B/E. header 없는 알려진 table는 현재도 허용. | 유효한 legacy table의 header 추가만 허용; unknown map/future는 해당 경제 기능과 receipt 의존 작업 보류. 도메인 전체 재저장 시 raw subtree를 보존할 수 있는지 별도 증명. | appliedOps/financialOps를 기본 map으로 바꾸면 중복 지급·환불. unknown entries를 canonical serializer가 떨어뜨리지 않도록 검증. |
| 35 | Δ | RMS:207–238 tutorialState/mutationConfigs/dungeonProgress 등 검사; :240–256 **audio/display의 알려진 손상은 이미 presentationRepairs**, future는 거부. RSL:327–333 tutorial에는 rewardGranted/grantGeneration이 있음. | A/B/E 혼합, **모두 비경제라는 분류 오류**. | audio/display만 명시 기본값 수리+원본 사본. tutorial UI 단계와 reward receipt 분리; dungeon unlock·mutation difficulty는 보상/진입 의존 기능만 차단. known old maps는 무손실 reader. | tutorial rewardGranted 초기화는 재지급 위험. dungeonProgress 기본화는 콘텐츠 접근 손실, mutation 기본화는 보상/난도 변경. 미래 audio/display 원문을 현재 schema로 낮추지 않는다. |
| 36 | — | RMS:54–56 accelerator 합산의 정수/overflow, :164–166 misfiled gold source+destination 합 검증, :203–204 paid share 검증. | B(불변식) 유지. known valid 과거 값에는 이미 별도 결정적 migration이 존재. | invalid source/destination 값은 지갑 기능 격리 및 증거 기반 운영 수리. 기존 검증된 1:1 이동 규칙은 source/destination과 receipt 보존 검증을 붙여 유지. | 자동 금액 clamp, 음수→0, paid/free 합산 추정 금지. 실패한 migration에서 일부만 변형한 메모리를 저장하면 안 됨. |
| 37 | — | RMS:76–77 wallet catalog, :276–277 economy catalog; ENT:13–14 COMMERCE_CATALOG_NOT_READY를 RMS:404–406이 code 없이 축약. MIG wrapper로 terminal. | K 유지. missing data(ENT:10–11)는 별도 원인. | 정본 카탈로그 typed readiness와 원인 code 전파; 관련 wallet/entitlement 동작만 unavailable. 정상 저장값을 재해석/삭제하지 않으며 과거 경제 정의 fallback은 사용하지 않는다. | catalog 기본 wallet로 기존 wallet을 대체하면 안 된다. 현재 또는 과거 가격/보상/권한으로 기존 금액을 재평가하지 않는다. |
| 38 | Δ | RSL:307–310 gold/wallet, :347–354 energy 정수·catalog cap/interval 동등성 검사. | 음수/비정수는 B; cap/interval mismatch는 K/A. | amount/current는 추정 수리 금지. catalog 소유 cap/interval은 검증된 정책 migration으로만 갱신하며 current overflow 보존(RMS:114–121). 손상 통화와 사용하는 기능만 보류. | 전체 지갑이 같은 physical bundle이면 독립 쓰기에도 원문 병합 검증 필요. energy=0/full로 치환하면 비용·기존 보유량 변경. |
| 39 | — | RSL:321–324 MARKET_BID status/ack 검사, MARKET:28–36 owner/listing/amount/debit/fingerprint 검사. | B/D/A 가능(잘못된 값·공유 문서 불일치·과거 형식). | 해당 market operation과 gold/환불/재입찰을 묶어 보류. account financialOps와 shared listing/bid journal 증거로 정산 후 자동 해제; 독립 컨텐츠만 허용. | fingerprint를 현재 값으로 다시 만들거나 receipt를 버려 “통과”시키면 안 된다. debit 완료 여부를 모르는데 환불/재차감 금지. a23a64a6의 status/receipt 의미 유지. |
| 40 | Δ | convenience 검증 — RSL:361~372 → T. ENT:44는 루트 헤더를 1로 쓰며, :49~80은 만료/일일 지급 기준도 보충한다. | A 유지, B도 포함. **단순 비경제 헤더 아님**. | 누락된 과거 헤더만 명시적 버전 증거로 보충. 미래 헤더·월정액·claims 손상은 해당 권리/지급 기능 격리. | COM:9~20에서 `lastDailyGrantDay`가 매일 크리스탈 중복 지급을 막고 :32~44에서 만료 시각이 구매권을 결정. 0/-1/default 추정 및 미래 schema를 1로 낮추기 금지. |
| 41 | Δ | tutorial/appearance/pity — RSL:306,315~335,356~359 → T. RMS:313~345,402~403에는 기존 보충/보정도 있음. | B/A 혼합. **전부 비경제라는 분류 취소**. | 순수 화면 필드만 읽기 projection으로 fallback. tutorial ACK 세대·지급 표식, 보존된 pity는 원문 유지하며 그 기능 격리. appearance의 소유권/선택 범위를 확인한 뒤 표시 값만 한정. | 현재 `TutorialProgressSupportLogic:15~20`은 지급을 제거하고 ACK만 기록한다. 그러나 과거 지급 계약/롤백이 안전한지는 별도 검증 필요. pity는 현 코드의 소비 참조를 못 찾았고 보존 필드만 확인: 0으로 초기화할 근거 없음. presentation repair는 음량/화면 전용이라 그대로 확대하면 안 됨. |
| 42 | — | CHAR schema 계열 — CDC:169~190, CPP:11~13,33~35 → T. | A 유지. | 알고 있는 과거 버전은 정확한 reader/migrator. 미래 영역 헤더는 영역 쓰기 중단; 미래 대원 하위 버전은 그 대원만 격리. | 미래 버전 숫자 강등 금지. 보유권·성장·영수증 해석을 변경하지 않음. |
| 43 | — | CHAR_META/RECEIPT_STATE — CPP:10,15~19,30~39 → T. | B 유지; 잘못된 타입은 E 성격도 있음. | rosterExtraSlots 등 구매 가능 권리와 appliedOps는 경제 상태. 훼손된 권리/영수증에 의존하는 모집·거래·성장만 차단, 확실한 대원 열람은 허용. | 메타/영수증 빈 맵 생성 금지. 원문 및 중복 지급 방지 이력 유지. |
| 44 | — | CONTENT_REFERENCE_UNRESOLVED — CDL:64~118, USE:260~281 → T. | A 유지; 원인이 CSV 삭제면 K 병행. | unknown ID 원문을 유지하는 reader. 확인된 alias만 매핑; 해당 스킬을 소비하는 전투/성장 진입 제한. | 슬롯/숙련도/습득 이력을 지우거나 랜덤 대체 금지. old reader가 ID를 못 읽는 경우 writer가 바꾸지 않아도 구버전의 기존 실패는 남음. |
| 45 | Δ | migration CATALOG_NOT_READY / lifecycle nil — CDL:64~68, CDC:48~50 → T. | K 유지. | 정본 카탈로그를 배포 gate와 서버 시작에서 검증하고 해당 콘텐츠만 준비 실패로 분리한다. 결정적 CSV 오류를 재접속·계정 재시도로 해결하려 하지 않는다. | 누락된 현재 정의를 과거 상세 전투·성장 정의로 대체하지 않는다. 영향받는 저장 영역의 원문과 권리는 보존한다. |
| 46 | Δ | UNIQUE_SKILL_HISTORY_INVALID — USE:267~289 → T. | B/A/K 혼합. stage 감소뿐 아니라 슬롯 타입/보유 stage/선택 소유 불변식도 포함. | retired ID/과거 stage만 관대한 reader로 유지. 습득 이력이 모순이면 슬롯 또는 대원의 skill 권한을 격리. | 범위 검사 전부 해제하면 미보유 스킬/단계가 활성화됨. history를 맞추기 위한 무료 습득/삭제 금지. |
| 47 | — | UNIQUE/SKILL slot 오류 — CDL:95~104 → USE:332~386 → T. | B 유지, catalog drift는 A/K. | 해당 슬롯을 unavailable로 projection, 권한 불명인 슬롯의 장착·소비·전투 효과만 차단. | 원문 ID·metadata·숙련도 보존. 그냥 빈 슬롯으로 저장하면 이력 손실. Dedicated selection 오류가 모두 부트에서 호출되는 것은 아님: boot가 직접 호출하는 것은 OWNED_UNIQUE 5번 슬롯 검증. |
| 48 | Δ | 대원 행 범위/타입 — CDC:52~88,142~145 → T. | B 유지, potentialCap 축소는 K. | 대원 단위 격리; 그 대원을 참조하는 편성/장비/작업/시장 항목만 dependency closure. 숫자/스탯/부상 추정 보충 금지. | 대원은 유료 획득·거래 자산이므로 **비경제 하위 데이터 예시로 쓰면 안 됨**. CDC 검증 전에 CDL:167~176에서 합산 등이 먼저 예외 날 수 있어 선행 분류 필요. |
| 49 | Δ | 표시용이라고 묶은 선택 필드 — CDC:92~115 → T; CDL:179~180은 personality 타입이 틀리면 먼저 예외. | B 유지하되 **필드군 분리**. | displayName/baseName 등 순수 표현은 읽기 fallback+원문 유지. equippedUniqueSkillId·identityVersion·marketAssetId·성향/appearance의 권리 관련 부분은 별도 격리/판정. | nil 삭제가 유일 수리라는 결론 취소. 장착 스킬·시장 자산 ID·정체성 버전까지 포함되어 있음. 원문 복사 없이 삭제 금지. |
| 50 | — | characterId/marketAssetId 중복·희소 배열 — CDC:138~157 → T. | B 유지. | 같은 ID의 모든 충돌 후보와 참조를 격리. 키가 고유한 나머지 대원만 읽기/안전한 명령 허용. | 임의 첫 행 선택, 배열 압축 후 중복 제거, 새로운 ID 발급 금지. 공유 시장 소유권 대조 필요. |
| 51 | — | marketAcquisitionReceipts — CDC:130~135 → T. | B 유지(A future header 포함). | listing 단위 영수증을 격리하고 해당 자산 import/재지급/매각 차단. 범위를 결정 못 하면 시장 수신 영역 차단. | receipt 누락으로 간주하면 재수령 가능. item과 receipt 둘을 함께 검증. |
| 52 | — | INVENTORY schema 계열 — PIS:973~995 → T. | A 유지. | 상위 미래 형식은 Inventory 쓰기 차단; 알 수 있는 하위 지점만 보존 reader+부분 불가 뷰. | stackable·장비·잠재 선택·appliedOps 모두 포함. unknown branch를 현재 버전으로 저장 금지. |
| 53 | — | INVENTORY_STATE/DUNGEON_ONLY/SCROLL_BALANCE — PIS:35~60,97~100,988 → T. | B 유지; header 미래는 A. | 잘못된 개별 장비/잔고/원문 backup 충돌을 격리하고 그 자산 이동/사용/변환 차단. | 소모품 수량 추정·negative→0·동일 백업에 중복 가산 금지. 이미 옮긴 값과 원문을 함께 보존. |
| 54 | Δ | v2 items/equippedByCharacter 누락 — PIC:84~88 → T. PIS:1005~1025의 기본 생성은 v1에만 존재; :1106은 binding repair 호출. | D 유지. | items 누락은 holdings 격리. equipped map 누락도 그대로 보존하고 장착·판매·분해·전투용 snapshot을 차단. 항목의 기존 binding에서 **유일 재구성 가능함을 증명한 경우만** 원자 수리. | BIND:53~58은 equipped map을 권위로 삼아 map에 없는 모든 `boundCharacterId`를 `""`로 바꿈. 따라서 `{}` 보충은 장착 해제/판매 제한 해제를 유발할 수 있어 유일 수리가 아님. |
| 55 | — | SQUAD_RULE_NOT_READY/ID_POLICY — SDC:144~145,211~214,231~234 → T. | K 유지. | 정본 squad policy preflight; 미준비 편성 기능만 비활성으로 두며 과거 상세 정책 fallback은 사용하지 않는다. | 카탈로그 수/ID 정규화 변경은 기존 편성·pending job reference를 함께 비교해야 함. |
| 56 | Δ | SQUAD_SCHEMA / nil payload — SDC:147~160 → T. | A는 unsupported schema에만, nil/파싱불가는 E/D로 분리. | 알려진 nil/2→1 역사적 형식만 기존 호환 경로 유지. unknown 형식은 편성/그 편성 쓰는 콘텐츠 격리. | schema 누락을 단순 신규 취급 금지. 현재 2→1 예외를 모든 future version에 일반화 금지. |
| 57 | Δ | SQUAD_ID_CONFLICT / SPECIAL_* — SDC:206~219, SFR:71~97 → T. | ID충돌 B/D, special future header는 A. | 충돌 편성/특수 편성만 보류. alias 충돌 원인 수정 후 자동 reload. | 한쪽 삭제하거나 생성 ID로 바꾸면 run/job 참조가 다른 편성을 가리킬 수 있음. |
| 58 | Δ | POST_MIGRATION_INVALID / DATA_VERSION — SDC:41~62,98~135,162~191 → T. SDC:448,522 및 `SquadApplicationLogic:64`가 version을 command guard로 사용. | B 유지; count/limit CSV 축소 K. | 순수 저장 프리셋은 원문 유지한 unavailable 뷰. 멤버 중복은 해당 편성 격리. 잘못된 `version/dataVersion`은 초기화하지 말고 권한/명령 세대 보류. | SDC:391~399는 **명시적 대원 퇴장 때** 그 대원 포함 프리셋을 삭제하는 업무 규칙으로, 로드 실패를 임의 삭제하는 근거 아님. SDC:243~249가 squadCount 초과 편성을 자르는 기존 위험도 별도 호환 테스트 필요. |
| 59 | Δ | LIFECYCLE_* / job squad conflict — FSP:7~65, PJC:118~120,142~145 → T. | future schema A, state B, 충돌 D/B. | 작업·시설권·영수증별 격리. 비용/환급 snapshot을 가진 작업은 보상/환급/재실행을 보류하고 일관된 나머지 기능 허용. | FSP:29~30의 appliedOps/retirementRewardTotals와 :41 비용/환급은 경제 데이터. 빈 lifecycle로 재생성 금지. |
| 60 | Δ | PendingJobs ephemeral header — PJC:666~670 → PJS:1046~1069 → T. | B/A/K 혼합. **검증하는 ephemeral과 폐기하는 legacy는 다름**. | ephemeral 현재 헤더의 모순은 해당 job 격리. 과거의 추가 필드만 의미가 확정되면 읽기 보존. 멤버 수는 저장 시 frozen policy 기준으로 읽기. | PJS:1183~1187 폐기는 non-ephemeral auto 전용이며 상태를 가리지 않음. legacy CLAIMABLE/SETTLEMENT 지급권을 보존하고 확인하기 전 삭제 불가. 현재 ephemeral SETTLEMENT/draft는 :1176이 보존함. |
| 61 | Δ | PATCH/DEFEAT/PLUNDER_POLICY/GRADE — PRS:666~677,733~736; DEFEAT:54~139; PLUNDER:14~35 → T. | **전부 K 아님**. 저장된 policy 알고리즘 미래=A, frozen policy 타입/숫자 오류=B/E, grade catalog 부재=K/A. | 카탈로그 자체 오류는 해당 기능을 차단한다. 이미 저장된 run의 frozen policy는 지원되는 저장 버전 reader로 해석하며 unknown/corrupt는 해당 영역을 보류한다. | 현재 또는 과거 카탈로그로 저장된 frozen 보상/부상 정책을 덮으면 정산 의미가 변한다. 원문과 거래 계산 결과를 보존한다. |
| 62 | Δ | COMBAT/PLUNDER/RECOVERED_RESOURCE — DEFEAT:143~157,261~265; PLUNDER:65~73; REWARD:324~346 → T. | B 유지, `RECOVERED_RESOURCE_SCHEMA_INVALID` future는 A. | run별 정산 보류, 회수 재화/전투중복 ledger/부상 증거 그대로 보존. 단순 trace만 독립 가능한지 분리. | **비경제 예시가 아님**. 지급·재화·영수증과 연결되므로 0 채우기나 임의 승패 확정 불가. |
| 63 | Δ | ActiveRun state/version/owner/member — PRS:392~463 → T. legacy body cleanup PRS:321~335. | B/A/K 혼합; owner 불일치는 권한 불변식. | 읽을 수 있는 구 terminal은 정확히 정산/영수증 대조 후 완료 처리; invalid이면 run·보상만 보류. ACTIVE 0보상 폐기 정책은 유지하되 terminal과 분리. | **'어차피 폐기'를 완화 근거로 삼지 말 것**. BOOT:34~64 선행 정산은 ephemeral+draft만 처리. legacy FINISHED_UNCLAIMED가 hook에 도달하면 claim 없이 NONE으로 바뀌는 host 흐름 확인(아래). |
| 64 | Δ | BOOTSTRAP_EXCEPTION — `SkillProjectionDomainLogic:126~128`, PIS:1070, PJS:921~922, FSP:89,155~168, `PaidCrystalLedgerLogic:119`, ENT:44 → PDB:228~231,308~311 → UnsafeSession+T. | B 단정 취소. 원본 타입 B/E 또는 코드/port K 등 **원인별 분류 필요**. | arithmetic/index 전 타입 경계에서 structured failure 반환(domain/item/rule). per-item 처리만 건너뛰고 나머지 검증 계속. 알 수 없는 exception은 안전 writes 중단+운영 보고, 유저 화면을 부트 대기와 분리. | payload/exception 원문을 외부 로그에 노출하지 않음. PDB는 exception 종류/단계만 저장하고 상세는 Maker만 출력. 부트 전체 catch를 무조건 성공으로 바꾸면 부분 migration 상태 저장 위험. |
| 65 | Δ | RunHistory maxEntries/entries — HIST:45~47 → I. | B 유지. maxEntries≥1 정수만 검사, entries는 nil 여부만 검사. | 손상된 history entry/참조만 비활성. history count policy는 읽기와 미래 추가쓰기 분리. | 현재 검사에서 entries가 table이라는 보장도 없음. '모든 entries 불변식 검사'로 설명하면 안 됨. 정산 receipt/참조와 독립하지 않은 레코드를 삭제해도 되는지 별도 확인. |
| 66 | Δ | Quest/Achievement reset clocks — OBJ:7~29 → 실패 시 그룹 I. | B/A 유지. **resetAtUtcMs 누락 자체는 거부 안 함**. | present invalid timestamp/header만 분류. claimed/clock 모순은 주기별 지급·리셋 차단; 기존 정상 진행/열람 유지. | Lua table에서 nil 필드는 `pairs(timestamps)`에 안 나타나고 :26~29가 0 보충. 실제 host `{schemaVersion=1}` 통과/reset0, string bad 거부 확인. 무조건 reset 현재시각/0은 보상 재수령 위험. |
| 67 | Δ | Outbox 중복·희소 배열·receipt — OUT:31~60 → 그룹 I. | B 유지. | 고유 fact만 독립 처리하되 **동일 factId의 모든 충돌 후보**를 보류; receipt 키가 불명확하면 관련 객관식 진행/지급도 보류. | 단순 `filter`/하나 선택/중복 삭제로는 정확히 한 번 반영을 증명 못 함. :54~58 receipt 자체도 검증하므로 'fact만 거르면 영수증 안전' 보장 아님. |
| 68 | Δ | GeneralMail duplicate/type — MAIL:31~50,95~99 → I. | B 유지, future collection header A. | mailId 충돌군과 그 ID의 delivered/claimed ledger를 같이 격리. 독립 메일은 계속 열람/수령 가능하도록 안전한 projection+동일 원문 병합 writer. | claimed/read/revoked가 경제 지급과 연결. 중복 하나 선택/claimed=false 보충 금지. 공유 우편 전달 재시도를 수령 미처리로 오인하지 않게 해야 함. |
| 69 | Δ | League chest/member/season — LEAGUE:44~115,163~175 → I. | B/C/D/A 혼합. | chest/pendingSettlement/ticket/season 하위 단위로 분류하되 상호 영수증 의존은 함께 잠금. size 초과라도 원문 보존 읽기, 새 생성만 제한. | '보상 상자 3개 초과'가 아니라 **한 chest의 slots 최대 3** 조건. 보상/수령·seasonOutbox 삭제/정규화로 0 만들지 않음. |
| 70 | Δ | isolation port/component 없음 — REG:365~382 → false → caller T. | K 유지. | composition/startup smoke 검사로 배포 차단. 런타임은 해당 unavailable view와 write barrier를 설치할 수 있는지 확인해 보호 UI로 전환; 계속 writes 허용 금지. | '현행 유지'는 사용자 강퇴 0 계약과 충돌. missing barrier를 무시하면 기본값 저장. 필수 컴포넌트 자체 부재 시 안전 플레이 가능 범위를 보장할 수 없으므로 제한된 shell을 별도로 검증. |
| 71 | Δ | backup가 isolation 무력화 — PDB:104~117 → REC:260~269 또는 :245~250→:42~55 → T. host 재현 완료. | **D → K(코드 결합 결함)+원본 A/E/D**. | physical 원문 복사와 의미 해독/참조 발견을 분리. 격리 root는 raw bytes/shape/hash만 보관, 읽을 수 있는 정상 root만 typed reference walk. 부트 원문 변경 전에 보호 사본 보장. | 단순 모든 해독 skip은 미수령 settlement draft 백업 누락을 만들 수 있음. opaque root에 잠재 참조가 있음을 manifest에 기록하고 해당 root 변환은 금지. unknown codec면 BACKUP_DECODE_FAILED, JSON throw면 BOOTSTRAP_EXCEPTION까지 발생. |
| 72 | Δ | backup missing/bad external refs — REC:100~227 → 이관 쓰기 중 T. | D/E/A 및 native read T로 분리. | replay-only reference는 불가 상태 표시 후 원문 링크 유지하며 이관 가능. 지급 draft/checkpoint/journal은 지급권의 일부이므로 관련 run/job 변환만 보류하고 독립영역 계속. | '끊긴 참조는 기록만 하고 백업 진행'을 지급권 graph에 일괄 적용하면 복구 근거 소실. 실제 read failure와 notfound를 구분해야 함. |
| 73 | Δ | backup/quarantine limits — REC:103,119,294; BWB:79~87 → T. | C + malformed source E/K. `QUARANTINE_SOURCE_INVALID`는 용량만이 아님. | 읽기는 유지하고 문제가 된 이관/수리만 미룸. 원문 physical key는 그대로 쓰기 차단; 분할/예산 내 복사나 운영 수리 후 재개. | 지금처럼 migration 결과가 메모리에 이미 올라간 상태에서 단순 commit skip→정상 writable로 열면 이후 주기 저장이 원문을 덮을 수 있음. 변경된 영역에 별도 barrier 필요. 20-key atomic 한도와 플랫폼 hard bytes는 완화 불가. |
| 74 | Δ | existing backup manifest/copy/root invalid — REC:13~49,245~250 → T. | D/E/K, copy read native T 분리. | 새로운 unrelated 작업/로그인을 old backup semantic completeness에 묶지 않음. 구 원본 사본은 보존하고 unusable 표시; 수리/변환이 그 backup에 의존하면 해당 작업만 보류. | **매 로그인 무조건 아님**: PDB:104~105 empty batch면 Preserve를 호출 안 함. 기존 manifest의 unknown codec도 신규 백업과 같은71 결함. backup copy를 생성 계정 authoritative 값으로 자동 복원 금지. |
| 75 | Δ | BOOTSTRAP_PAYLOAD_LIMIT — PDB:99~101, SAVE:409~433 → T. | C 유지; descriptor 부재 K, CSV 한도축소 K. | 과거 읽기 한도와 신규 쓰기 예산 분리. 이관 결과가 커지면 codec/layout 전환을 보류하고 해당 영역의 원본-compatible writer만 허용. | '쓰기만 생략'으로 user command 성공을 알리면 신규 진행이 저장 안 됨. 기존 raw 그대로 보존+변경권 차단/queue 표시 필요; platform hard cap은 우회 불가. |
| 76 | Δ | internal invariant umbrella — PDB:96~97,551~559,892~900; LAY:141~171; REG:308~332; TKC:263~288; `Player/Application/AccountMigrationLogic:29~31` → T. | **전부 K 아님**. missing port/descriptor K, PERSIST_PAYLOAD_INVALID B/A, alias collision 유효 데이터 내용(접두사 고갈), codec wrapper 원인 E/A 포함. | wrapper 코드와 원래 leaf code/domain을 분리 보존. K는 preflight/health, 데이터 문제는 최소 범위 격리, 인프라만 backoff. | broad catch→default 금지. writer refusal는 economic protection이므로 shadow로 통과시키면 안 됨. |
| 77 | Δ | BOOTSTRAP_PAYLOAD_INCOMPLETE — PDB:177~185; `AccountInitializationLogic:7~15` → 신규 계정만 T. | K 유지(카탈로그/초기화 코드). | 정본 starter roster/starting gold preflight. 준비 불가면 아직 저장되지 않은 신규 계정의 안전한 안내 shell, 현재 시작상태가 검증된 뒤 진행하며 과거 금액으로 대체하지 않는다. | returning damaged account에 이 경로를 적용하면 초기화 사고. 정상 defaults 전체가 확정되기 전 일부 신규 keys 저장 금지. |


## 플레이 중 terminal 호출 전수 조사 — 추가 지시3 승인안

기준은7e1ce194의 authored source이며 정적 조사다. 아래 수정 정책과 추가 회귀의 구현·실행은 승인 전 NOT_RUN이다. 원문의 저장 전 복구를 physicalConfirmed로 일괄 적용하면 기존 지연 저장 진행이 사라져, 요청 직전 before-image를 우선하는 보존 설계로 정정한다.

### 호출 수와 누락 여부

- `BlockUnsafeSaves`: **실제 호출 11곳**, 정의 1곳. 추가 지시의 `PlayerDBManagerComponent:773`은 호출이 아니라 정의다. 제시된 실제 11곳이 모두 일치하며 같은 이름의 추가 authored 호출은 찾지 못했다.
- `HandleTerminalLoadFailure`: **실제 호출 4곳**, 정의 1곳. BlockUnsafeSaves에서 1곳, FailLoad의 종료 분기에서 3곳이다.
- `KickUser`: **실제 호출 3곳**. terminal의 타이머/즉시 fallback 2곳, 의도된 운영 리셋 1곳.
- 합계 문자열 검색 결과 20행 = 호출 18 + 메서드 정의 2. `.codeblock`의 자동 생성 중복은 세지 않았다.
- 다른 클래스의 `FailLoad`는 카탈로그 자기 상태 실패이며 계정 terminal 호출과 동일하지 않다. PlayerDBManagerComponent에 대한 직접 FailLoad 호출은 bootstrap와 로그인 훅에 있어 기존 77행에서 다룬다.

경로 약어는 모두 `RootDesk/MyDesk/` 기준이다: SAVE=`Shared/Persistence/PlayerSaveCoordinatorComponent.mlua`, PDB=`Shared/Persistence/PlayerDBManagerComponent.mlua`, RPC=`Shared/Networking/GameRequestBridgeSupportLogic.mlua`, UOW=`Shared/Persistence/PersistenceUnitOfWorkLogic.mlua`, LAY=`Shared/Persistence/PersistenceAccountLayoutLogic.mlua`, MANUAL=`Exploration/Application/ManualExplorationApplicationLogic.mlua`, AUTO=`Exploration/Application/LiveAutoExplorationApplicationLogic.mlua`, FAC=`Facility/Application/FacilityJobApplicationLogic.mlua`, COM=`Season/Application/CommerceApplicationLogic.mlua`, RESET=`Operator/Application/OperatorAccountResetLogic.mlua`, RESET_PREP=`Operator/Application/OperatorAccountResetPreparationLogic.mlua`, PRS=`Exploration/State/PlayerRunStateComponent.mlua`, PJS=`Exploration/State/PendingJobSupportLogic.mlua`.

### BlockUnsafeSaves 11개 호출

현재 공통 결과는 PDB:773~785가 `UnsafeSession=true`, RequestReady/LoadComplete/LoadSucceeded=false, autosave 중단 후 terminal로 넘기는 것이다. PDB:851~875는 게시 환경에서 5초 뒤 WorldError kick, 타이머 생성 실패 시 즉시 kick한다. 운영 원문을 보호하지만 장애 범위를 계정 전체로 확대한다.

| # / 원인 코드 | 위치 | 발생 상황·현재 처리 | 유형 | 권장 대처 | 안전한 영향 범위/증거 |
|---|---|---|---|---|---|
| G1 `RPC_APPLICATION_EXCEPTION` | RPC:471~530, 호출 :528 | RPC queue의 outer pcall 실패. 대부분의 정상 ready 요청은 내부 RunAccountOperation이 먼저 예외를 잡지만, targetOwned 운영 요청·readiness 미완료 요청·주변 orchestration 예외는 outer까지 올라옴. queue cleanup 후 **bridge owner** 전체를 block. | K/script exception wrapper, underlying B/E/T/UNKNOWN 혼합 | 실제 요청의 UOW target/participants/phase를 보존. 저장 전이면 요청 직전 snapshot만 복원하고 실패 응답; UNKNOWN이면 frozen write 확인; 확인된 commit 뒤 표시/응답 실패면 경제 rollback 없이 응답 복구. | RPC actor와 실제 target이 다를 수 있음(:483~487). 운영자 bridge owner를 대상 계정으로 오인해 rollback/격리하면 안 됨. :517~522에서 activeOperation을 먼저 지우므로 failure capture는 cleanup 전. |
| G2 `ACCOUNT_OPERATION_EXCEPTION` | SAVE:87~119, 호출 :113 | 전체 계정 업무 invoke의 pcall 실패. native I/O 이전/도중/이후 구분 없이 전체 block, 오류 타입만 로그. | K/script wrapper; leaf 원인 별도 | invoke 전 request-local participants/snapshots·dirty/runtime 상태, 각 storage 제출/ACK 증거를 보존. 해당 업무만 실패/격리·자동 확인. 동일 기능 반복 실패는 기능 kill/SEV2. | 여기서 가장 많은 RPC/타이머/구매 예외가 잡히므로 G1만 바꾸면 해결 안 됨. BlockUnsafeSaves가 throw하면 :117의 OperationInProgress 해제를 건너뛸 수 있어 cleanup을 protected-finally로 보장. |
| G3 `EPHEMERAL_TERMINAL_FENCE_FAILED` | SAVE:230~265, 호출 :263; fence :123~144 | **UserLeave 중** terminal draft/header fence가 실패. failed result이면 전체 block/terminal 호출 후 leave flush 중단. | T/UNKNOWN 또는 draft 데이터 B/E/K | terminal 지급권·원문·draft/receipt 보존. 현재 UserLeave 안에서 가능한 확인/독립 dirty flush만 완료하고 관련 closure만 보류. 다음 load에서 동일 durable 지급권 정산. | 이미 떠나는 유저에게 새 kick/사용자 재접속 안내를 예약할 의미가 없음. `FenceEphemeralTerminalsOnLeave`는 외부 draft 저장과 UoW commit을 포함할 수 있으므로 “아무 저장 전 실패”로 단정하지 않음. UserLeave 이후 background 저장 만들지 않음. |
| G4 `EPHEMERAL_LEAVE_ABANDON_FAILED` | SAVE:182~227,268~272, 호출 :270 | UserLeave의 남은 ACTIVE 정리 실패. UoW begin/prepare/commit 실패를 한 wrapper로 전체 block. | B/K/불가 상태·잠금 의존성, 업무에 따라 T/UNKNOWN | 의도된 ACTIVE 0보상 폐기는 유지하되 terminal 지급권을 제외. 정리 전 메모리 snapshot과 해당 job/run/character closure를 보존하고 독립 dirty 저장을 분리. | leave abandon 자체는 `deferKeys`(:209~212)라 성공이 native write 성공을 뜻하지 않는다. 앞서 fence/정산이 수행됐을 수 있어 요청 전체를 과거 DB로 되돌리지 않음. |
| G5 `SAVE_EXCEPTION` | SAVE:484~508, 호출 :504 | RunSerializedSave의 pcall 내 encode/검증/prepare/native write/ACK 적용/후처리 중 어느 예외든 전체 block. WriteInProgress는 :502에서 먼저 해제됨. | wrapper K/B/E/T/UNKNOWN/confirmed-postprocess 분리 필요 | 제출 전 local mutation 복구, 제출 여부 불명은 affected physical keys barrier, 완전 ACK 후 후처리 예외는 COMMITTED 상태 유지하고 cache/response만 복구. | 내부 `ownerAttempted`(:822/896,:999/1015)는 지역 변수이며 exception 결과로 전달되지 않음. `atomicOwnerWriteWitness`는 원자 owner 제출만 표시하고 batch/archive/shared 결과를 모두 설명하지 못함. |
| G6 `ATOMIC_COMMIT_UNCERTAIN` | SAVE:813~962, 호출 :945 | write code≠0 또는 successKeys 불완전(:933). 기존 chest의 제한된 HoldWriteRecovery 및 명시 quota 무쓰기 예외를 제외하면 전체 block. 동기 confirmation 실패도 이 경로. | 실제 UNKNOWN과 명시 rejection을 섞은 wrapper, T만으로 분류 불가 | 모든 업무에서 **증거가 있는 상태**를 COMMITTED/NOT_COMMITTED/PARTIAL/UNKNOWN/CONFLICT로 구분. 허용 업무의 고정 bytes/같은 journal·paid/operator receipt ID로 자동 확인/roll-forward, confirmation read 실패로 terminal 금지. | 논리 participants + 포함된 buffered exploration + physical sibling + journal/receipt/archive를 기록. paid/market/mail 등은 업무별 멱등성 판정 전 blanket replay 금지. late completion과 다른 writer를 막는 기존 업무 barrier 필요. |
| G7 `BATCH_COMMIT_UNCERTAIN` | SAVE:975~1041, 호출 :1031 | dirty batch에서 code=0+불완전ACK 또는 모호한 실패. code1000006은 명시 partial ACK 적용(:1025~1029), 1000005/3/2는 이 block 분기 제외. | UNKNOWN/partial/explicit rejection 구분 | 처음 제출된 exact physical values/세대·키별 ACK를 보존하고 각 key의 확정 여부를 확인. 미확정 key만 동결하고 독립 확정 세대는 유지. | Batch는 전체 원자성이 없음. 명시 partial의 성공 키까지 옛 payload로 rollback/재가산하면 안 됨. 현재값을 다시 직렬화해 전체 batch를 replay하지 말고 frozen 제출본/현재 세대 충돌 검증. |
| G8 `EPHEMERAL_RUNTIME_PUBLISH_FAILED` | `ManualExplorationApplicationLogic.StartRun`·`ManualRuntimeRecoveryLogic` | 세 participant가 모두 defer된 RAM commit 뒤 publish false/예외를 같은 draft/token으로 보존. 전체 account block 대신 기존 BusinessQueue의 MANUAL_RUNTIME 후처리 | K/post-deferred runtime, native UNKNOWN 아님 | 정확한 header·draft·native owner 확인 뒤 publish만 재개. 이미 publish된 동일 객체는 진행을 보존하고 다시 생성하지 않음. 리그는 원 입장 ID의 started 후처리까지 끝내고 전체 완료 metadata를 전달 | 에너지 재차감/새 run/추가 계정 Get·Set0. 바뀐 header/token은 requiresRepair로 반복 중단. 실 a23 header 비교·서버13·클라이언트14 호스트 PASS, Maker NOT_RUN |
| G9 `EPHEMERAL_AUTO_RUNTIME_PUBLISH_FAILED` | `FacilityJobApplicationLogic.StartAutoExplorationMode`·`AutoRuntimeRecoveryLogic` | PendingJobs/Resources deferred commit 뒤 false/예외를 원 draft/token/header로 보존하고 AUTO_RUNTIME 후처리로 재개 | K/post-deferred runtime, native UNKNOWN 아님 | 같은 job/session·장비 예약만 활성화, 이미 진행한 동일 runtime과 다른 PendingJobs 행은 보존. source 변경은 requiresRepair로 반복 중단 | 새 job/seed/차감/계정 Get·Set0. 정상 optional 공개 snapshot1회 유지. 호스트 서버10·클라이언트20 PASS, 실 a23 header 비교 PASS. Maker NOT_RUN |
| G10 `EPHEMERAL_TAKEOVER_RUNTIME_PUBLISH_FAILED` | 조사 기준 AUTO:541~605, 호출 :600. 현재 `TakeOverEphemeral`·`EphemeralTakeoverRecoveryLogic.Finalize` | AUTO→MANUAL transfer의 즉시 UoW commit 뒤 runtime 게시/auto RAM 제거를 공통 write finalizer에 연결했다. 결과 불명은 exact prepared draft와 source RAM을 보존한다. | K/post-commit runtime publish; 이미 COMMITTED일 수 있음 | 완전 ACK면 DB 재전송/재계산 없이 같은 token으로 runtime 완성 후 barrier 해제. 미확정은 공통 frozen descriptor로 확인한다. source/draft/operation 불일치는 requiresRepair로 polling 중지, run 관련 영역만 보호. | ActiveRun/PendingJobs/Characters 및 league 참가 시 League가 원자 참여. 명시 거절만 미제출 draft를 폐기한다. 확정 후 예외는 COMMITTED 후처리 실패로 보존하며 퇴장 뒤 실행하지 않는다. host 회귀 PASS, Maker NOT_RUN. |
| G11 `PAID_PURCHASE_EXCEPTION` | COM:316~340, 호출 :336 | 유료 구매 outer pcall 실패. paidPurchaseBusy는 :334에서 해제. 내부 RunAccountOperation invoke 실패는 대개 G2에서 먼저 처리되어 G11까지 exception으로 오지 않음. | K/paid callback wrapper; receipt read T 또는 write UNKNOWN 혼합 | 플랫폼 purchaseId/제품/owner의 immutable receipt를 기준으로 pending 상태 보존, 중복 callback은 같은 지급을 확인. pre-submit이면 request-local 변경만 복구하고 이미 승인된 결제를 취소 완료로 표시하지 않음. | paidReceipt+Resources+Core/physical sibling 포함. 증거 없는 unpaid 판단·재화 재차감·임의 환불 금지. 구매 시스템 승인/환불 자체는 범위 밖이며 전달/지급 멱등성은 보호. |

### HandleTerminalLoadFailure와 KickUser 경계

| 메서드/위치 | 상황·현재 처리 | 분류/최종 정책 |
|---|---|---|
| PDB:785 → HandleTerminalLoadFailure | 위 11개 block 요청이 합류. readiness를 false로 만든 뒤 Record 실행. | `WRITE_UNCERTAIN`, `REQUEST_EXCEPTION`, `RUNTIME_PUBLISH_FAILED`, `USER_LEAVE_RECOVERY_FAILURE`의 origin과 preFailure 상태를 **block 첫 변경 전** 보존. 데이터 보호와 강퇴를 분리. |
| PDB:823 → HandleTerminalLoadFailure | FailLoad의 nonretryable 또는1000005. | 기존 로그인77행 대상. native read 불가/데이터·카탈로그/설정/스크립트를 구분하고 후자는 기능 격리. |
| PDB:843 → HandleTerminalLoadFailure | load retry timer 생성 실패. | 코드/플랫폼 scheduler 불가. 단순 T/data 오류로 합치지 않음. 로드 상태·재확인 가능성 보고, 초기 계정 쓰기 금지. |
| PDB:847 → HandleTerminalLoadFailure | 허용 retry 총 횟수 소진 또는 대기 비활성. | 모든 필수 데이터를 읽을 수 없는 검증된 인프라 예외만 접속 제한 허용. 설정0/잘못된 catalog를 인프라 예외로 둔갑시키지 않음. |
| PDB:871 `_UserService:KickUser(...WorldError)` | published, terminal timer 5초 후 entity 유효·terminal 유지 조건. | 위 허용 infra 예외로 호출 범위를 제한. 경제 안전 barrier가 있다고 자동 kick하지 않음. 실제 API 호출이므로 incident와 kick outcome을 분리 기록. |
| PDB:875 같은 KickUser | timer 생성 pcall 실패/잘못된 timerId면 즉시 WorldError kick. | 5초 유예조차 없는 fallback. allowed terminal origin 판정 전에는 이 직접 fallback도 도달 불가여야 함. |
| RESET:369 `_UserService:KickUser(...WorldContent)` | `KickForReset`: published·같은 user entity·Closing=false·resetBackupReady=true. RESET_PREP:208~214의 reset 적용/backup 또는 RESET:508~516의 login reset 후 의도된 disconnect. | **장애 강퇴가 아닌 명시적 운영 리셋 절차**. 보호를 없애지 말고 `intentionalOperatorReset=true`로 accidental terminal/kick 통계와 분리. 실행 권한·대상·operation/backup/receipt 감사 유지. 운영 리셋 disconnect까지 없앨지는 별도 제품 요구이며 이 장애 패치가 임의 변경하지 않음. |

### 세 단계 표식만으로 부족한 지점과 안전한 예외 복구

추가3의 저장 전/중/후는 최소 분류다. 아래 결과 증거가 없으면 “저장 후”를 한꺼번에 UNKNOWN로 만들거나 모든 과거 RAM을 rollback하는 문제가 남는다.

| 관측 상태 | 안전한 복구 기준 | 하면 안 되는 것 |
|---|---|---|
| 요청 시작 전 정상 RAM, 이미 dirty/deferred 변경 있음 | request-local before image(해당 UoW의 payload·runtime draft·기존 dirty/generation) 캡처. UOW:40~44의 현재 snapshot은 payload만 저장. | 오래된 `accountLayout.physicalConfirmed`로 되돌리면 같은 도메인의 이전 성공 deferred 비용/보상/성장도 지움. unrelated domain뿐 아니라 **같은 domain의 이전 dirty**도 보존해야 함. |
| local mutation 후, 어떤 native mutation도 제출 안 함 | 그 요청이 추가한 변경만 before image로 복구. 추가 생성된 draft만 제거. 원래 dirty 세대/미저장 작업은 그대로. | rollback 대상 전체를 clean으로 marking하거나 `SavedGeneration`을 현재값으로 올리지 않음. |
| deferKeys commit 성공 / native 미제출 | “메모리 확정”과 “영속 확정”을 구분. publish 실패 시 해당 요청의 before image 복구는 다른 커밋이 없었다는 증거 아래에서만. | Commit.ok를 native ACK로 해석하거나 단순 함수 호출 순서가 뒤라는 이유로 UNKNOWN 경제 거래를 만들지 않음. |
| native 제출됨 / ACK 없거나 예외 | 제출 exact values·key list·operation/journal/receipt·저장 전 version·generation을 동결. 영향 physical/dependency barrier, 자동 확인/roll-forward. | 이전 RAM을 나중 flush하도록 열거나 새 ID로 재실행, 조회 실패/키 없음 하나만으로 noncommit 확정. |
| Batch 명시 partial | 확정 key/세대만 ACK, 나머지 frozen key의 결과 확인. | 성공한 키까지 이전 상태로 되돌리거나 성공 키 재가산. |
| 완전 ACK / receipt 일치 후 projection·RAM publish·응답 예외 | **COMMITTED_POSTPROCESS_FAILED**로 보존. 경제 결과는 유지하고 cache/runtime/UI/reply만 같은 업무 결과로 복구. | 이미 지급된 경제 변경을 “예외니까” rollback하거나 무조건 동일 거래를 다시 지급 계산. |
| 한 요청에 여러 저장/공유 부작용 | phase는 request 단일 문자열뿐 아니라 **write attempt별 ledger**로 기록. 완료된 sub-operation과 미제출 작업을 분리. | 마지막 owner write의 bool만으로 앞선 archive/shared/보상·시장 CAS를 없었던 것으로 취급. |

`physicalConfirmed`는 last confirmed **physical** 원문이라 논리 domain의 직접 Hydrate 입력도 아닐 수 있다(LAY:185~200). 그 snapshot은 비교/복구 증거이며 요청 직전의 수정 가능한 logical RAM을 대체하지 않는다. 복구가 실패하면 해당 closure를 unavailable로 두고 dirty 초안을 별도 보존한 채 재로드하며, DB reload가 이전 deferred 진행을 버리지 않도록 충돌을 판정한다.

현재 `atomicOwnerWriteWitness`(SAVE:556~562,898)는 기존 서버 내부 제출 증거다. 계정 lease나 MSW 세션 소유권 token이 아니다. 이를 과도하게 제거하거나 새로운 자체 lease로 확대하지 않는다. 그러나 다음 한계 때문에 보편적인 예외 phase 증거로 단독 사용하면 안 된다.

- dirty Batch에는 이 witness 갱신이 없다.
- `PrepareInlineCheckpoints`(:539~547)의 battle replay flush는 owner write 앞에서 storage 부작용을 낼 수 있다.
- 여러 business sub-commit과 공유 DB CAS는 별도의 결과 증거가 필요하다.
- 완전 ACK 뒤 Acknowledge/cleanup/projection이 throw할 수 있으므로 submitted/committed를 따로 표시해야 한다.

### 오류 provenance와 busy cleanup

- RPC outer pcall은 `executed`만 받고 exception 값을 버린다(:471). 또 activeOperation을 :519에서 지운 뒤 :528에서 block한다. exception 위치/요청·target·preFailure는 catch 직후 immutable context로 기록해야 한다.
- SAVE:109는 result exception 값을 받지만 type만 기록한다. :113의 handler가 throw하면 :117의 busy release를 건너뛸 수 있다. request queue, paidPurchaseBusy, OperationInProgress, 화면 잠금은 예외/late callback/owner gone 각각 cleanup 경로를 검증해야 한다.
- RunSerializedSave는 WriteInProgress를 :502에서 해제하지만 그 뒤 global unsafe가 진행 전체를 막는다. 향후 일반화할 때 미확정 physical barrier를 먼저 설치한 뒤 업무 mutex를 해제해야 독립 플레이를 안전하게 열 수 있다.
- 공개 보고에는 stable ruleId/build별 file:line·request operation·target 역할(계정 원문 제외)·write attempt stage·sanitized stack frame 요약만 보낸다. raw exception 문구는 금액·payload·private URL을 포함할 수 있으므로 그대로 전송하지 않는다.
- 반복 예외 비율은 내부 retry를 새 사용자 요청으로 세지 않는다. 동일 기능만 신규 시작 OFF하고 이미 제출된 거래의 증거/receipt/barrier는 유지한다.


## 업무별 미확정 저장 자동 정산 — 추가 지시3 승인안

아래17개 업무군은 현재 `7e1ce194` 소스의 실제 reason·참여 키·영수증·저장 방식을 조사한 **설계표**다. 일반화 복구·동일세션 자동 해제는 미구현/NOT_RUN이며 리그 상자의 기존 제한적 복구 완료와 혼동하지 않는다. 플레이 중 예외 호출점과 before-image·write-attempt 단계는 바로 위 전수 조사 절이 정본이다. 순수 prewrite, RAM_COMMITTED_DEFERRED, SHARED_SIDE_EFFECT_STARTED, STORAGE_STARTED/UNKNOWN, PARTIAL_ACK, COMMITTED/POSTPROCESS를 구별하고 동일 도메인에 원래 있던 정상 deferred 진행도 보존한다.

read-only 수집 범위에서 native1000001/ATOMIC_COMMIT_UNCERTAIN의 chest1·tutorial1은 확인됐지만 관측 누락과 표본 범위가 있어 발생 간격·전체 장애율로 외삽하지 않는다. 이 둘은 업무 회귀 입력이며 실제 원래 write 성공/미저장 결과의 증거는 아니다. 일반화 시 모든 업무를 무조건 Transact로 승격하거나 새 intent/journal을 정상 경로에 추가하지 않는다.

### 공통 저장 형태와 실제 물리 키

주요 파일 약어는 `RootDesk/MyDesk/` 아래다.

- UOW=`Shared/Persistence/PersistenceUnitOfWorkLogic.mlua`
- SAVE=`Shared/Persistence/PlayerSaveCoordinatorComponent.mlua`
- LAYOUT=`Shared/Persistence/PersistenceAccountLayoutLogic.mlua`
- JOURNAL=`LiveOps/Storage/LiveOpsJournalStorageLogic.mlua`
- SETTLE=`Exploration/Application/ExplorationSettlementServiceLogic.mlua`
- MANUAL=`Exploration/Application/ManualExplorationApplicationLogic.mlua`
- FACILITY=`Facility/Application/FacilityJobApplicationLogic.mlua`
- COMMERCE=`Season/Application/CommerceApplicationLogic.mlua`
- MARKET=`Market/Application/TransferMarketApplicationLogic.mlua`
- MAIL=`Mail/Application/GeneralMailLogic.mlua`
- TUTORIAL=`Tutorial/Application/TutorialProgressSupportLogic.mlua`

`L`=업무의 논리 변경 key set, `E(L)`=SAVE:7-29가 추가하는 dirty ActiveRun/PendingJobs 및 관련 fact 3영역, `Φ(E(L))`=현재 account layout의 실제 physical closure. LAYOUT:9-12는 PlayerCore←{PlayerCore,Resources}, QuestProgress←{QuestProgress,AchievementProgress,GameplayFactOutbox}를 묶는다. bundle이 아닌 계정은 개별 physical key다. **잠금은 요청이 실제 제출한 Φ key와 read/write 의존 domain**에 적용한다. 고정된 2개 영역이라 추측하지 않고 제출 descriptor에 정확히 캡처한다. chest만 E 확장에서 제외된다(SAVE:494-496).

| 저장 형태 | 현재 코드 | 복구 판정 |
|---|---|---|
| A: 업무 atomic | UOW:158-167→SAVE:813-910→JOURNAL.Write:110-129. 물리 값+opsjournal, 필요 paid/operator receipt/archive를 TransactSetByInfoAndWait | complete ACK 또는 모든 frozen physical 값+동일 journal/receipt 확인. journal 한 개만 같다고 현재 account 모든값이 일치하는 것은 아님. |
| B: 검토된 single-value Batch | SAVE:512-535,873,899-902. 경제 변화0·receipt 없음인 특정 reason만. journal 추가 없음 | 한 physical 값의 complete ACK 또는 정확한 제출값 비교. 미저장/unknown/다른값을 구분. journal을 새로 더하는 방식으로 정상 비용을 올리지 않음. |
| C: dirty Batch | SAVE:975-1038. 비재화는 BatchSet; 재화차이 있으면 WriteAtomicKeysAndWait로 가지만 reason이 PERIODIC이면 JOURNAL.WriteBatch로 **non-atomic** | 성공 key별 generation ACK. 실패/unknown key만 보호/재확인. journal ACK를 다른 physical key 성공으로 확대하지 않음. |
| D: RAM deferred | UOW:135-156, caller deferKeys. 아직 native 호출 없음 | UNKNOWN 저장이 아님. 기존 RAM/dirty가 권위, native flush 시작 시점에 C/A descriptor를 만든다. native 시작 전 예외 복구는 요청 snapshot과 runtime publication을 기준으로 판단. |
| E: 공유 업무 continuation | 시장/메일의 예약→계정 적용→공유 ACK, 기존 CAS/receipt/outbox | 계정 A/C와 공유 CAS의 성공을 따로 기록. 전체 공유 문서를 frozen 옛 bytes로 무조건 덮어쓰지 않음. 해당 business ID의 재조회/CAS continuation만 재개. |

**Batch PartialFailure는 금지할 상황이 아니다.** SAVE:1023-1029는 명시된 성공 physical key만 AcknowledgeSaved하고, :914-924는 periodic tagged Batch의 1000006 성공 key를 반영한다. 이 처리는 유지한다. 성공 key 안의 모든 논리 sibling과 해당 captured generation만 확정하고 나머지는 dirty/미확정으로 남긴다. unrelated 신규 generation까지 clear하지 않는다. 같은 Batch journal이 먼저 성공한 경우 이를 account atomic 완료 영수증처럼 읽으면 안 된다. `JOURNAL.WriteBatch:87-88` 주석도 full-value batch임을 명시한다.

### 대표17개 업무군의 reason·영수증·잠금·재전송 정책

**17개는 대표 업무군이며 전체 요청 handler의 개수가 아니다. 이 표의17개만 PASS해도 추가 지시3의 각 handler 예외 주입 계약을 충족하지 못한다.** 아래 대표군과 별개로 실제 모든 RPC 등록·직접 timer/native 구매 callback·UserLeave·dirty 저장의 handler/reason→C scenario manifest를 B3의 필수 입력으로 만들고, 미매핑·중복충돌·근거 없는 N/A를 FAIL 처리한다. 51개 UI 가족도 각각의 서버 handler 전체를 대체하지 않는다.

비용 표기: frozen 확인 대상의 `G=Σmax(1,ceil(UTF8(value)/4000))`; atomic replay=`2G` Set, batch replay=`G` Set. 확인1회는 같은 대상의 G Get(없는 key도1). D의 아직 IO 없는 단계는 추가Get/Set0이다. shared continuation은 추가로 실제 읽기/CAS value의 G를 별도 더한다. 숫자 G는 실제 frozen 값 크기를 측정하기 전 임의로 정하지 않는다. 안정 재확인300초라면 최대12G Get/시간이며 총 반복 무제한의 총비용은 유한이라고 주장하지 않는다.

| 업무 / 실제 reason·근거 | 실제 L·형태·영수증/저널 | roll-forward 전제와 충돌 보호 | 잠금·독립 진행·추가 비용 | 세션 종료 후 자동 정산·종결 계약 |
|---|---|---|---|---|
| 리그 상자 `LEAGUE_REWARD_CHEST` (LeagueApplicationLogic:541-630) | L={Resources,League}(:553-556), A. JOURNAL:65-73만 `chest.grantOperationId`를 journal ID로 사용; selected slot/action+기존 자원 appliedOps. | 같은 chest/settlement, 지급결과/슬롯/문자열 동결. 완전 ACK/정확한 journal+모든 physical 값. read1000006은 UNKNOWN 유지. next login은 persisted picked/receipt를 먼저 보며 재추첨하지 않음. | `Φ(L)`; Core bundle은 Resources sibling도 보호. 현 baseline은 Resources·League closure이며 실제 participation이 우선. 나머지 도메인 정상 진행. 회당 G Get+허용된 replay2G Set. | 저장된 chest.grantOperationId/pickedSlot/appliedOps와 해당 opsjournal만 대조. post이면 확정, 증명된 pre이면 기존 미개봉 권리를 유지. RAM에만 있던 선택 슬롯의 자동 재현은 보장하지 않으며 임의 슬롯을 골라 지급하지 않음. |
| 튜토리얼 `TUTORIAL_GRANT`, `TUTORIAL_PROGRESS`, `TUTORIAL_INTRO_CARD` (TUTORIAL:4-35,39-80,84-113) | L={Resources}, A+E 확장. grantGeneration/rewardGranted/seenCards, tutorial progress순서. 직접 previousPayload 캡처·Restore(:8/26,:47/73,:94/109), stable business journal ID는 없음(NewGuid). | state generation/기존 step보다 역행 여부/동일 step 확인. 실패 뒤 새 dataVersion/새 journal로 다시 계산하지 않음. 현재 GRANT는 새 scout 지급이 아닌 ACK지만 과거 reward 의미 보존. | Φ(E(Resources))이므로 대개 Core 묶음+이미dirty run/jobs까지 포함 가능. UI 안내는 계속, 지갑 write는 frozen sibling 보호가 필요. G/2G. 정상 저장에 추가 저널/읽기 없음. | Resources의 저장된 grantGeneration/step/seenCards가 권위. post이면 해당 진행 완료, pre이면 원래 진행·지급권 유지. 유실된 NewGuid journal을 매 로그인 전수 scan하지 않고 과거 grant를 새로 만들지 않음. |
| 수동 출정 `MANUAL_DISPATCH` | L={ActiveRun,Characters,Resources}, D: 세 키 모두 deferKeys. runId·entry charge·run lock·prepared draft가 같은 RAM 진행. `GetOrCreatePublicOwnerId`는 현재 source에서 기존 ID를 읽는 순수 reader | `ManualRuntimeRecoveryLogic`이 native IO 없이 같은 runtime을 활성화한다. false/예외는 `MANUAL_DISPATCH_RUNTIME` 또는 `LEAGUE_DISPATCH_RUNTIME` 후처리로 재개. 원 RPC 완료 metadata는 후처리 완료 후 캐시하고 원 subscriber에만 전송 | 정상·일반 runtime 장애 추가 Get/Set0, 새 key/byte0. 리그 started 표시도 기존 deferred League 필드. 기존 optional 공유 snapshot은 정상처럼 1회만 시도하며 실패한 publication을 blind replay하지 않음. 이후 flush는 실제 A/C 경계 | 새 seed·run·차감·보상을 재계산하지 않는다. a23 실제 header builder와 필드/byte 길이 동일. 프로세스 소멸의 RAM-only run·비용은 기존 deferred 정책이며 새 durable intent나 전체복구 보장은 추가하지 않음 |
| 자동 출정 `AUTO_DISPATCH` | L={PendingJobs,Resources}, D: 두 키 defer. jobId/squad/runtime draft·energy 지출 | `AutoRuntimeRecoveryLogic`이 동일 draft/token/session을 publish. header/owner 불일치는 기능 제한이며 새 seed/job/차감 금지. 정확한 전체 후처리 완료 뒤 원 출정 metadata 제공 | 정상·일반 runtime 복구 추가 계정 Get/Set0·새 key/byte0. 공개 snapshot은 기존1회만 시도, 이후 native flush는 실제 Φ(E(L)) 경계 | a23 실제 header builder와 필드/bytes 동일. RAM-only 작업의 프로세스 소멸은 기존 deferred 정책이고 새 durable intent나 추정 재출정은 없음 |
| 수동 정산 `SETTLEMENT_ACK` (SETTLE:331-340,349-365,496-506) | L 후보={ActiveRun,Resources,Characters,Inventory,RunHistory,Outbox,Quest,Achievement,Core}. draft없는 EPHEMERAL은 전부D, draft-backed/기타 실제변경은 A. run.settlement.settlementId·applied receipt·history summary가 frozen 지급을 증명. | 보상 계산 stage 재실행 금지. 중복은 frozen history/receipt 재생(:355). durable draft는 계정commit 확정 전 삭제 금지. legacy terminal 보존 선행. | 실제변경Φ+run/대원/보상ledger 전체 dependency. independent뷰 허용. D는0, A G/2G, draft read는 실제크기 G 별도. | durable run/settlementId/draft/history/receipt가 있으면 그 frozen 결과로 정산. 저장되지 않은 RAM-only 정산 결과는 정확한 복원 보장 없음; pre의 기존 권리를 유지하고 새 보상을 추정하지 않음. |
| 자동 정산 `AUTO_SETTLEMENT`/`AUTO_LAZY_READY` (SETTLE:811-843,893-908) | L={PendingJobs,Resources,Inventory,Characters,RunHistory,Outbox,Core}, combined facts면Quest/Achievement. draft없는 ephemeral은 모든참여D, 그외A. job/settlement+draft/history/receipt. | in-session deferred completion과 durable draft commit을 분리. prepared facts 결과/보상/retention을 동결하고 동일run journal증거로 정상화. | Φ(E(L)), 해당job/대원/receipt. D0, A G/2G+draft I/O. lazy ready를 지급미완료와 합쳐 재계산 금지. | durable job/settlementId/draft/history/receipt 기준으로 정산. RAM-only 결과 소실은 기존 deferred 경계, 동일 결과 재전송 보장 아님. partial 지급/참조 불일치는 운영 대조까지 보호. |
| 진행 명령 `MANUAL_COMMAND`, `AUTO_STEP`, `AUTO_ACK_REPLAY`, `AUTO_TAKEOVER` (UOW:73-84; SAVE:524-533; LiveAutoExplorationApplicationLogic:596) | 단일ActiveRun/PendingJobs이면 D 또는 B(조건부), 실제 takeover는 ActiveRun/Characters 등 참여 시A. command version/RNG/replay receipt/runId를 같은 값에 보관. | 순수 pending intent와 실제 handoff를 구분. 같은본문은 동일version일때만 replay; 뒤의명령version이 진행되면 오래된값 재전송 금지. | 실제 physical key/run 멤버. B에는 journal없음: 정확값/completeACK로 확인. G Get/G Set, A는2G. | 저장된 run/job version·RNG·replay receipt를 권위로 로드. 확인된 command 후상태를 재연산하지 않음. 유실된 RAM 명령의 복원은 보장하지 않으며 terminal 지급권과 ACTIVE 종료 정책을 분리. |
| 유료 월드샵 `WORLD_SHOP_CRYSTAL` (COMMERCE:344-405) | L={Resources,Core}, A+`PaidCrystalV1:<hash1>:<hash2>:<purchaseId.length>` receipt+opsjournal. owner·purchaseId·productId 모두 검증, firstPurchaseClaims/paid ledger와 지갑 같은원자저장(SAVE:830-838). | platform callback의 purchaseId 권위. receipt raw를읽어 fullidentity 확인(:355-364). 이미receipt있으면 duplicate success; 같은구매를다시grant하지않음. 실패/UNKNOWN 때 callback true 금지. 확정 후엔 응답/로그 실패로 grantrollback 금지. | Core/Resources물리묶음, 해당purchase receipt/journal, E에포함된dirty관계. G/2G, 기존정상purchase receipt lookup는기준비용으로분리. 플랫폼승인/환불을직접재구현하지않음. | 플랫폼 purchaseId+owner/product로 PaidCrystalV1 receipt를 정확히 조회. post이면 duplicate success, 미확정이면 지급 보류. 확정 pre에서만 기존 구매 재처리 계약 사용; 과거 RAM-only 계산 결과 자체의 보존은 별도 증거 필요. |
| 게임상점 `SHOP_PURCHASE`, `TRUSTED_ENTITLEMENT`, 월정액 `MONTHLY_DAILY` (COMMERCE:56-63,199-241,267-300) | SHOP L=Resources+Characters+조건Inventory/Core. trusted=Resources+Characters+Core. monthly=Resources. A; purchase/entitlement/appliedOps·firstpurchase·lastDailyGrantDay등각업무증거. | frozen 상품/비용/보상 snapshot, 같은clientActionId/entitlement/날짜권리. 재조회시현재가격으로 재계산금지, 일일권리를default로바꾸지않음. | Φ(E(L)) +관련가격/권리읽기의존. G/2G. 외부결제callback과내부상점request를서로대체하지않음. | 기존 entitlement/appliedOps/일일 지급 표식이 post이면 중복 지급 없음. pre이고 durable 주문 의도가 없으면 자동 재구매하지 않고 비용·권리를 유지. NewGuid의 미확정 주문을 새가격으로 추정 복원 금지. |
| 시설 시작/업그레이드/취소 `LIFECYCLE_START`,`LIFECYCLE_FACILITY_UPGRADE`,`LIFECYCLE_CANCEL`,`PROMOTION_ACCELERATE`,`RETIREMENT_START` (FACILITY:423-468,675-722,819-830) | 시작/취소/은퇴시작=PendingJobs+Resources+Inventory, 업그레이드/가속=PendingJobs+Resources; A. lifecycle.appliedOps[operationId],jobId, 비용/환급 snapshot( FacilityJobDomain:226-229, FacilityStateDomain:72-75). | 동일job+operationId와 frozen 비용/기간/환급. UNKNOWN에서 작업을없다고보고재시작/환급금지. 현재카탈로그deadline 재계산 금지. | Φ(E(L)) +job의대원·장비바인딩. G/2G, 부가archive 없으면추가key없음. | 저장된 jobId/lifecycle.appliedOps/비용·환급 snapshot으로 정산. pre의 미생성 job은 자동 신규 시작하지 않음. 계정/공유 결과가 모순이면 해당 작업을 보류하고 운영 대조. |
| 시설 수령/은퇴 `LIFECYCLE_CLAIM`,`RETIREMENT_CLAIM` (FACILITY:508-523,584,612) | PendingJobs+Characters+Squads+Inventory+Resources+Outbox, 선택Mail·Quest·Achievement. A; job.claimedAt/status/operation, 은퇴archiveWrites가 같은원자저장에추가. | job상태·보상·대원변경·archive page동결. ClaimJob:525-567의 opaque handler는미수령유지. archive receipt commit전삭제금지. | 실제Φ(E(L))+archivepages+해당job/대원참조. G/2G는archive bytes포함; 키20/값상한필수. | 기존 jobId/claimedAt/결과 seed·archive 참조와 receipt로 수령 확인. durable 결과가 있을 때만 재정산. RAM-only 선택/난수 결과는 동일 결과 보장 불가; 기존 미수령 job 보존·추정 지급 금지. |
| 시장 방출 `MARKET_RELEASE`,`MARKET_RELEASE_OUTBOX_RECONCILE` (`TransferMarketApplicationLogic.ReleaseCharacter_CommitLocal`·`ReconcileReleaseOutbox`) | 계정L={Characters,PendingJobs,Resources,Squads,Inventory,선택GeneralMail}, A. 2026-10-21부터 공유 시장 쓰기·listing 예약 없음. payout receipt(`market-release-payout:*`)/판매메일key. 구형 outbox ACK는 PendingJobs 단독 UoW. | 실제 대원 제거 확인 후 같은 저장에서 보상 지급. 새 outbox·매물을 만들지 않음. 구형 outbox 행은 게시 없이 로컬 ACK만. | Φ(E(L)). 계정G/2G, 공유 load/CAS 없음. | 저장 결과 UNKNOWN이면 같은 releaseId 재시도가 payout receipt로 이미 처리됨을 보고하며 이중 지급하지 않음. 공유 시장의 구형 예약·무입찰 매물은 REFRESH의 `RetireLegacyUserListings`가 닫고, 입찰이 성립한 경매는 마감까지 정산. |
| 시장 입찰 `MARKET_BID_DEBIT`,`MARKET_BID_RESOLVE`,`MARKET_BID_ACK` (MARKET:748-763,878-915) | 계정L=Resources, A; financialOps operationId/fingerprint/listingVersion와escrow. 공유 BID/ACK는E/CAS. | 계정debit확정전sharedBID계속금지. receipt+listingVersion로shared결과대조, 실패응답만으로환급/재차감금지. 같은fulloldmarketpayloadreplay아님. | Core/Resources물리key +해당bid의금액사용/환급/재입찰. 계정G/2G+shared단계비용. | 계정 financialOps의 operationId/fingerprint/listingVersion 및 공유 bid receipt를 대조. debit post이면 같은 BID/ACK continuation, pre이면 자동 새입찰 안 함. 불일치는 escrow/환급 보호·공유 운영 대조. |
| 시장 우편 수령 `MARKET_ENTITLEMENTS`,`MARKET_REFUND_ACK` (MARKET:632-645,920-934) | 계정import/refund영역 Resources·Characters·Inventory(실제참여),A; acquisitionReceipts/assetId, appliedOps[refund entitlementId]. 후속sharedACK 후receiptpin해제. | import/credit확정후 shared ACK만재개. 이미imported/receipt면신규지급안함(:603-625). 앞서확정한batch를후속실패때되돌리지않음. | 관련자산/영수증영역Φ. independent환불/권리는검증된batch별처리. 계정G/2G+shared ACK/load 비용. | 공유 entitlementId와 계정 acquisition/refund receipt로 이미 지급된 건은 ACK만. 미지급권은 공유 queue에 유지하고 정확한 해당 권리만 처리. 매물/자산 모순은 운영 대조. |
| 일반우편 `GENERAL_MAIL_CLAIM/CLAIM_ALL` (MAIL:397-451,477-540) | L={GeneralMail,Resources,선택Inventory/League}, A. claimed[mailId], grant operation; 운영메일이면CLAIMED opsreceipt 동봉. | 메일첨부·claim일시/ID를동결. campaign최신state유효성확인후처음grant; pending후만료/철회는이미확정한계정transaction과구분. receipt있으면shared후속ACK만. | Φ(E(L))+해당mail/첨부대상. G/2G, operatorreceipt bytes포함. sharedcampaignread는기존계약/복구추가분별도. | 저장된 mailId/claimed와 operator receipt를 대조. post이면 지급완료, pre이면 미수령 메일 권리 유지. RAM-only claim 의도는 자동 claim으로 추정하지 않으며 campaign/shared 상태 모순은 운영 대조. |
| 개인·운영 메일 전달 `PERSONAL_MAIL_INGEST`,`OPERATOR_MAIL_DELIVER` (PersonalMailDeliveryLogic:190,286) | 계정GeneralMail+operator receipt 필요시A, 공유deliveryqueue는E. delivered/deliveryId와실제계정receipt. | 계정수신확정전queue ACK금지. ACK실패때새메일생성하지않고같은deliveryId확인후ACK재개. template삭제후에도이미저장된delivery영수증인정. | GeneralMail및해당queue업무. 계정G/2G+sharedread/CAS. 수령과전달을별도거래로분리. | 공유 deliveryId queue+개인 delivered/opsreceipt로 재발견. 계정 post면 queue ACK만, pre면 같은 deliveryId로 전달. 새 메일 ID 발급/중복 수령 없이 자동 continuation 가능(검증 필요). |
| 주기/퇴장 저장 `PERIODIC*`,`USER_LEAVE*` (SAVE:230-280,975-1038,886-909) | 실제dirty키만. 재화차이없는C, PERIODIC재화차이는taggedC+opsjournal, USER_LEAVE재화차이는A. partialsuccess perkey/generation. | immutable flush descriptor와before/latest generations 비교. confirmed key를다시roll-back하지않음. unresolved key에old frozen쓰기와newer현재쓰기의경주금지. leave는UserLeave에서끝,shutdown후worker추가금지. | unresolved physical키/관련경제dependency만잠금. C확인G/replayG, A확인G/replay2G. 새normaljournal/강제주기단축금지. | 각 physical key의 실제 저장본/receipt·업무 참조로 로드. tagged Batch journal만으로 모든 key post라고 판단 금지. RAM dirty 소실은 기존 최대10분 정책; cross-key partial 모순은 관련 경제 영역 보호·운영 대조. |


**테이블 범위:** 실제 native 제출 key는 변경된 참여자·deferKeys·E(L)·layout·receipt/archive에 따라 달라지므로 위 L을 static all-keys로 바꿔 무조건 저장하지 않는다. 구현은 제출 전 descriptor에 실제 keys/raw/byteCredits/generation/receiptIdentity를 기록해 그 값으로 잠금과 비용을 산정해야 한다. 이 감사에서 운영 계정 payload/실제 fault G를 읽지 않았다.

### 대표군 밖의 독립 UoW와 전수 C manifest

추가 정적 확인된 다음 독립 use case도 별도 행과 scenario가 필요하다. generic 장비/수령/시설 그룹에 이름만 포함시킨 것으로 검증 완료 처리하지 않는다. 참조는 `RootDesk/MyDesk/` 기준이다.

| 독립 reason / 근거 | 대표군과의 관계 | 별도 C 검증에 필요한 계약 |
|---|---|---|
| `SKILL_STONE_USE` — `Skill/Application/SkillEquipmentApplicationLogic:167` | 장비·성장 계열 독립 UoW | 사용석·대원스킬·appliedOps·선택결과를 동결, 동일 요청의 소비/재지급 없음; 실제 participants/물리 키를 manifest에 기록 |
| `CHAOS_ENGRAVING`/`CHAOS_ENGRAVING_PREPARE`/`CHAOS_ENGRAVING_RESOLVE` — 같은 파일:240/360/401 | prepare/선택/확정이 서로 다른 업무 단계 | 이미 생성된 후보·선택 token·재료 소비를 다시 계산하지 않고 각각 before/native/after 예외 검증 |
| `EQUIPMENT_DISMANTLE`/`OPTIMIZE_EQUIPMENT` — 같은 파일:622/763 | 장비 파괴/가치 이동·최적화 | 원본 장비와 환원 보상·가격·binding을 함께 보존; forceSave 차이와 partial/unknown 이후 중복 환원 방지 |
| `OBJECTIVE_CLAIM`/`OBJECTIVE_CLAIM_ALL` — `Objectives/Application/ObjectiveProgressLogic:535/581` | objective clock·지급권의 독립 수령 | claimed/주기 clock·보상·Outbox/quest bundle 의존, 일괄 수령의 성공 항목/영수증 분리 |
| `CHARACTER_CUSTOMIZE` — `Character/Application/CharacterMetaApplicationLogic:662` | 외형 변경의 별도 UoW (`PERSONALITY_CHOICE`는 2026-10-21 승급 성격 선택 폐지로 제거) | 비용·소유권·이미 적용된 결과 보존; 외형을 전부 비경제로 취급하지 않음 |
| `SCOUT_INSTANT_COMPLETE_AND_CLAIM` — 같은 파일:937 | 가속 비용+시설 수령 복합 업무 | 완료/수령·신규대원·가속재화·job receipt 전체 동결, 중간 성공/후처리 예외 별도 증거 |
| `STARTER_WEAPON_CLAIM` — `Season/Application/StarterPackageLogic:33` | 기존 구매/시작 권리 수령의 독립 UoW | 이미 소유한 starter 권리·weapon 생성·수령 표식을 같이 정산; 신규계정/기존권리/중복요청 별도 검증 |

manifest 필수 열은 `entryKind, handlerFile, handlerMethod, requestKind, reason, participants, physicalKeyPolicy, storageMode, receiptPolicy, stageCases, flagCases, rollbackCases, creditCase, sourceEvidence, testIds`다. 동적으로 reason을 조립하는 경로는 가능한 값/분기 및 생성 근거를 함께 등록한다. 요청이 native 쓰기를 전혀 하지 않는 경우도 empty 항목으로 생략하지 않고 코드 근거와 RAM/공유 부작용 여부를 검사한 N/A를 남긴다. published에서 접근 불가한 Testing 전용 경로는 환경 guard 근거를 요구한다.

B3는 실제 등록 목록과 manifest/test catalog를 양방향 대조한다. 새 handler/reason이 생겼는데 testIds가 없거나, 원본 handler가 바뀌었는데 이전 sourceEvidence만 남았거나, 적용 가능한 단계가 N/A면 실패한다. 각 handler에 저장 전·native 중·명시 partial ACK·확정 ACK 후·표시/응답 예외를 적용하고, 불가능한 단계만 검증 가능한 근거로 제외한다. 같은 도메인의 이전 deferred 진행, actor와target이 다른 운영 요청, 직접 timer/paid callback도 포함한다. manifest·실행 binding 검증과 일부 실제 host 회귀는 구현됐으며 **전수 연결·전 범위 실행은 미완료**다. read-only N/A도 해당 handler를 실제 실행한 무쓰기/무IO 근거가 필요하고 조회0과 경제쓰기0을 구별한다.

### 동일 문자열 재전송의 안전 전제

기존 WriteRecovery.CompareSnapshot:4-19는 동일journal+모든값 일치만 COMMITTED, journal충돌은 CONFLICT, baseline과다르면UNKNOWN, 정확한이전상태만UNCHANGED다. :84-95는 **완료된 InternalError+정확한UNCHANGED**의 reviewed reason만replay하고 timeout/exception/receipt없음만으로미저장을확정하지않는다. 확대해도 아래 전제를 제거하지 않는다.

1. 업무 결과/ID/직렬화 값은 최초 한번만 고정. 신규 RNG/시각/가격/배율/보상계산/receipt ID 생성 금지.
2. native 호출 시작전에 해당physical set과receipt/outbox의후속의존을barrier로보호. 같은키의다음generation 저장은앞거래해결뒤에만시작. 안전한independent키는별도업무직렬화경계에서계속처리.
3. ACK는실제제출key집합을검증. atomic incompleteACK는전체미확정, batch명시partialACK는해당key만확정. 일부ACK를전체성공/전체미저장으로승격금지.
4. 확인read1000001/4/6·예외·없는page는재확인실패이며account값0·미수령·noncommit증거가아님. query실패로terminal로넘기지않음.
5. 타임아웃/예외는late-native completion이남을수있다. 동일값replay도나중세대저장과겹치면old값이덮는다. native종료/일관성보장없이“원문같음”만보고barrier해제금지. 충돌/외부운영변경은자동overwrite대신해당기능보류+운영대조.
6. sharedCAS는expected현재value/version과businessreceipt로새로확인한continuation. stale공유snapshot의전체재전송은다른유저거래를덮으므로금지.
7. receipt/paid/nativeworldshop처리성공과clientpresentation성공을분리. 저장성공후UI/analytics예외면원장rollback없이응답재게시/읽기재정합만한다.

### 재접속·프로세스 종료의 한계

**승인 때 결정해야 할 경계:** 정상 추가 I/O0·현재 저장 형식을 유지하면, 기존 durable 업무 ID/영수증으로 증명되는 결과만 다음 load에서 자동 정산할 수 있다. 모든 atomic 요청의 정확한 RAM-only 선택/난수 결과를 프로세스 소멸 후 무조건 roll-forward한다는 보장은 채택하지 않는다. post이면 확정된 결과 유지, 증명된 pre이면 이전 권리 유지, 불명/공유 모순이면 범위 제한과 운영 대조로 종결한다. 사용자가 '모든 미제출 의도까지 동일 결과를 영구 보장'을 요구하면 추가 durable intent 또는 저장 형태 변경과 비용/rollback 계약을 다시 승인받아야 하며, 이 미해결 조건을 단순 businessRef 검토로 완료 처리하지 않는다.

기존 transaction에 businessRef를 선택 필드로 동봉하는 안도 native call 수가 같다는 사실만으로 비용0이 아니다. 대표값의4KB tier·key/byte한도·a23 unknown-field 보존을 통과하기 전에는 정상 추가credit0/rollback안전을 보장하지 않는다.


메모리 frozen descriptor는 프로세스 종료시 사라진다. 이미 durable한 run/job/paid purchaseId/mail entitlement/chest권리와영수증으로다음로그인정산은가능하지만, **어느키에도영구반영되지않은신규요청의정확한결과를복원하는것은자동으로보장되지않는다.** chest는사전결정된rewardChest권리가있고유료는플랫폼purchaseId가있지만다른업무는stable참조를개별검증해야한다. session내유지와next-login재정산보장은분리한다.

현재 journal은chest이외NewGuid이고대부분domain에서그ID를참조하지않는다. 다음로그인에서모르는ID의opsjournal전체scan을매번추가하면정상Get0위반이다. 기존필요receipt/도메인결과로판정하거나, 기존동일거래journal의선택businessRef와이미durable한작업ID를연결하는reader-first설계를검토한다. 새참조가a23에무시돼도경제적으로안전하고4KB과금구간이증가하지않음을gate로검증해야한다. 새영구intent를모든request앞에쓰기추가하는설계는채택하지않는다.


### 요청 예외 이벤트·추가 플래그

이 문서와 collector/event 명칭은 `REQUEST_EXCEPTION`으로 통일한다. RPC_APPLICATION_EXCEPTION/SAVE_EXCEPTION/PAID_PURCHASE_EXCEPTION 등 원시 code는 causeCode로 보존한다. requestKind, canonical requestOperation, actor/target 역할, write-attempt 단계, failure ruleId와 build별 file:line, 최대 개수·문자 길이를 제한한 stack frame(함수/파일/줄만), preFailure/postTransition, confirmed/unknown key 수를 기록한다. raw exception 문구·locals·arguments·경제값·private URL은 전송하지 않는다. `LOAD_FAILED`, `WRITE_UNCERTAIN`, `REQUEST_EXCEPTION`은 서로 다른 origin이며 terminal로 확대돼도 최초 원인을 유지한다.

기능 중단 스위치 정본은 [Release_Runbook.md](Release_Runbook.md#기능별-킬-스위치--draft--미구현)의 **18개 승인안**이다. 이번 추가3의 `RESILIENCE_REQUEST_EXCEPTION_GUARD_ENABLED`, `RESILIENCE_REQUEST_FAILURE_SUPPRESSION_ENABLED`, `RESILIENCE_CLIENT_WAIT_RECOVERY_ENABLED`는 모두 기본true 제안이다. 앞의 두 개는 단계별 요청 복구 및 같은 요청 종류의 반복 실패 억제, 마지막은 UI owner별2초 비차단 전환·hard deadline·late response 재정합의 신규 시작을 제어한다. OFF에서도 보존된 요청 snapshot, 이미 제출된 거래의 receipt/barrier, 필수 호환 reader, in-flight cleanup은 제거하지 않는다. 다른 요청의 정상 진행을 되돌리거나 kick 경로로 복귀하지 않는다.

반복 실패 억제는 같은 operation+rootFingerprint가 연속3회/60초 실패하면 해당 인스턴스의 그 신규 요청만 비활성하고 SEV2를 보내는 **승인 전 수치안**이다. 전역 운영 flag를 오류마다 CAS하거나 lease/TTL을 만들지 않는다. 기존 제출 거래 정산은 계속하며 cooldown 뒤 실제 경제 요청을 자동 실행해 시험하지 않는다. 검증된 patch/config 변경 또는 부작용 없는 probe의 해제 기준을 확정한 뒤 구현한다. addendum2의 SEV1 전역 자동 보호는 별도 승인 사항으로 남긴다.

## 클라이언트 대기 51개 경로 — 추가 지시3 승인안

850개 authored `.mlua`의 대기/owner 패턴 검색에서128개 후보, client outbound 기준63개 파일을 추렸고 아래51개 요청 가족과 별도 overlay/전투 ACK 경계를 정적으로 추적했다. 이는 모든 runtime 분기를 실행한 무누락 증명이 아니다. 표의 시간은 **현 코드/CSV 상수**이며 새2초 계약의 실측값이나 PASS가 아니다. 표의 '없음'은 owner에 timeout/소진 후 해제 경로가 확인되지 않았다는 뜻으로 C 장애 주입 검증 전에는 실제 무한대기 발생률로 표현하지 않는다.

2초에는 화면 응답과 비차단 pending 상태를 제공하고, hard deadline에는 **그 요청이 소유한** spinner/버튼잠금/overlay/RevealHold만 회수한다. 업무 write barrier를 UI timer로 취소하지 않는다. 정상 사용자 선택·도움말/일시정지·확정 보상 연출은 서버 응답 대기와 별도 지표다. alpha0/Visible=false만으로 입력 차단이 사라졌다고 판정하지 않는다. 늦은 응답은 과거 화면을 재개방하지 않고 operation 결과를 기록한 뒤 필요한 범위의 authoritative 조회로 정합시킨다.

로그인은 화면 준비를 위해 우리 코드가 추가하는 blocking sleep/대기0을 목표로 즉시 중립 shell을 제공하고, 늦어도2초에는 비차단 상태를 표시한다. 아래25초는 **백그라운드 읽기 복구를 관측하는 window**이며 유저를25초간 로딩 화면에 묶거나 새 sleep을 넣는 값이 아니다. 초기 native 읽기/권한·리셋 정합성이 확인되지 않은 동안 경제 ready만 제한하고 화면 탐색과 안전한 열람을 분리한다.

**표시 시간 정책도 승인 전 제안이다.** 모든 요청의 최초 비차단 화면 응답은2초, 일반 표시 owner의 hard deadline은10초로 통일한다. 10초에 해당owner의가림/입력잠금만회수하고, 미확정 경제 작업은 서버상태와barrier로유지한다. 로그인은 읽기복구window25초·자동read최대2회(동시1개·동일조회세대)로제안하며, window소진후중립적인비차단안내와안전한화면을유지하고새Load루프를자동생성하지않는다. 서버의설정대기약5.5초+reset대기15초=20.5초에4.5초여유를둔운영안이며 **native I/O를포함한서버완료상한이아니다**. native read/응답이25초를넘어도빈계정/실패확정으로해석하거나경제ready를켜지않는다. 실제timer등록실패/프레임정지/3·10·30초지연/late응답은C에서측정해야하며현재PASS가아니다.

로그인20×500ms 폴링은 LOAD_NOT_READY 응답을 받은 뒤에만 작동하므로 최초 응답 유실도 따로 처리해야 한다. 서버 부팅phase·필수 원문읽기 진행과 client visual deadline을 연결하되 긴 native read를 default계정으로 대체하지 않는다. 자동 UI 조회는 동일세대·동시1개·burst상한으로 묶고 전체13영역Load 반복을 피한다. 장기 경제 UNKNOWN은 서버 업무별 재확인에서 담당하며 새 clientActionId로 재지급을 반복하지 않는다.

### 공통 UI 소유권 경계

모든 경로는 `RootDesk/MyDesk/` 기준. `S`=화면/방문 소유권, `R`=요청 ID, `G`=세대/버전, `W`=서버 업무/경제 barrier. S/R의 timeout이 W를 취소해도 된다는 의미는 아니다.

| 지점·근거 | 소유권 / 현재 상한 | 늦은 응답·busy 해제 | 제안 |
|---|---|---|---|
| `Shared/UIShell/Screen/UIScreenRequestSessionLogic:15–90` | 화면별 active+operation+actionId,12초. timeout은 R을 지우고 recovering=true. 자동 read2회 | Accept가 S/R 일치1회 소비; Close는 active=false. recovery read 성공만 ConfirmRecovery. 소진 후 CanRequest=false | 2초 visual deadline과 별도 operation 상태. 화면 자동 해제/낮은빈도 조회/사건보고. W는 보존 |
| `Shared/Networking/GameRequestBridgeComponent:299–323`; `GameRequestBridgeSupportLogic:268–276` | `LOAD_NOT_READY` **응답을 받았을 때만** 같은R로20×500ms 재조회. retry map은 요청별 | 성공/최종실패→CancelLoadRetry. 응답 자체가 유실되면 이 루프가 시작되지 않음 | 부팅/화면 load transport watchdog 추가. 무한 새R 생성 대신 동일 조회세대+총UI복구상한 |
| `GameRequestBridgeSupportLogic:256–305` | ResultSequence/LastR, snapshot epoch 적용. 전 기능 공통timeout/try-finally는 없음 | REQUEST_RESULT event로 분배; 전체 이벤트 전파 전에 decode/merge 가능 | shared ingress/dispatch의 transport correlation과 UI owner를 별도 record. decode/consumer 예외에도 owner 종료 이벤트 필요 |
| `Shared/Presentation/AccountMaintenanceOverlayLogic:48–68/88–117/149–156` | source별 claim+incidentId+priority. **claim 전체 수명 상한 없음** | chest 배경알림은 해당 PERSISTENCE claim만 release. DONE 동일ID만해제/retired64개. legacy retry20초watchdog는 버튼만복원; server RequestWriteRecovery는 no-op | 2초 후 전체blocking에서상태badge로전환. source별 만료/안전한화면해제. RESET 권한/업무fence까지해제하면안됨 |
| `Shared/UIShell/Screen/UITransitionStatusLogic:9–58` | BusyOwners/RevealHolds map, 자체시계없음 | 각각 owner SetBusy(false)/SetRevealHold(false) 필요 | owner token+최대표시deadline+pcall cleanup. 다른owner일괄삭제금지 |
| `Shared/UIShell/Screen/UITransitionLogic:568–595/607–688` | 단일route generation,5초 | Tick/Dispatch pcall→Recover,권한gate는중립shell/정상HOME복원,Finish→ReleaseOverlay | 2초에중립shell,5초hardrecovery유지/측정. 권한응답늦다고운영데이터노출금지 |
| `Shared/UIShell/Screen/UIScreenShellPortsLogic:19–38` | dispatch phase·admin authorization이fade gate,member/appearance read가cover gate | UITransition/IllustratedLoading가가림해제; 각view의read완료는별도 | gate deadline과viewrequest deadline연결. cover해제≠dataready |
| `Shared/UIShell/Screen/IllustratedLoadingLogic:465–488/547–579/630–652` | STARTUP/진입30초; RETURN6초,RevealHold있으면14초 | RETURN pcall→Cancel; Cancel은ILLUSTRATED busy해제. 일반모드는2개의warmup호출이timeout검사앞 | 일반mode도전체tick pcall/finally.2초후화면shell/처리중,에셋/서버읽기별deadline |
| `Shared/UIShell/Widgets/UILoadingSpinner:40–49` | 회전위젯만;요청ID/timeout없음 | owner가Entity를끄는것에의존 | 위젯자체로timeout보장주장금지;스피너owner필수등록 |

### 요청 owner별 51개 경로

| # | 기능·발생 지점(file:line) | 현재 상한 / 소유권 / late 처리 | 복구·busy 현재 상태 / 안전한 변경 |
|---|---|---|---|
| 1 | 부팅Load·브리지 배선 `GameRequestBridgeComponent:107/149/172/299`; `GameRequestBridgeClientCompositionLogic:5–30` | LocalPlayer/component/port 준비 후Load.응답LOAD_NOT_READY는약10초총poll.최초무응답watchdog는브리지에없음 | Illustrated30초와서버retry최대5.5초+reset15초와불일치. 로그인phase표시/소유deadline일원화;플랫폼필수read중엔경제진입금지 |
| 2 | 출정 initial/refresh/편성·설정·프리셋/긴급 종료 `ExpeditionDispatchRequestRecoveryLogic` | 공통 2초/10초, 원 명령 ID 보존, metadata 1회+확정 후 fresh read 1회. 읽기 복구 최대 2회 | 일반 snapshot으로 미확정 명령 해제0, 늦은 편성 응답으로 강제 출정0. 원 탐험 종료 확인과 최신 동일 탐험 검증 후에만 고정 claim ID로 수령1회. OFF 정확한2/10초·만료 조회의 로딩 복귀·확정 조회 표시 예외·편성 해독 예외를 보강하여 전용17개 호스트 PASS44.137초. 일부 소비자 예외 축과 Maker는 미검증 |
| 3 | 수동출정/기존진행취소 `HeadquartersExplorationEntryLogic` | 공통2초/10초, 원 cleanup ID 보존. 응답 해독 실패는 기존 Fail/Reset | 실제 정리 발행 7분기에서 OFF·전송 예외·EndPlay 뒤 재전송0, 잘못된 읽기·navigation 예외에서 버튼/읽기 소유권 해제 호스트 검증. 잘못된 조회로 슬롯 비움/취소 성공을 추정하지 않음. 성장 화면 소비자 등 별도 미검증 축과 Maker는 남음. |
| 4 | 정비 첫 load/refresh `ExpeditionMaintenanceUILogic.TrackMaintenanceWait` | 공통2초 상태/10초 load ID·loading 회수, 캐시 보존 | 실제 읽기 owner의 OFF·전송 예외·OnEndPlay와 응답→OnUpdate→ApplyLoadedSnapshot의 envelope/payload 해독·Render 예외, 이전/닫힌 방문을 호스트 검증. 실패한 해독은 원 캐시를 유지하고 화면 loading을 해제. 엔진 렌더링·Maker는 미실행. |
| 5 | 정비장비/성장정책/스킬/승급/방출/최적화 `ExpeditionMaintenanceUILogic.TrackMaintenanceMutation` | 2초 확인창 해제·10초 표시 ID 회수, 원 outstanding 보존 | 문구 조회 예외보다 확인창을 먼저 해제. 장비/성장/시설 시작/방출/최적화 owner의 OFF·EndPlay 검증은 전체 action controller·스킬·warehouse 하위 업무 검증으로 확대하지 않음. Maker NOT_RUN. |
| 6 | 교관배치/해임/성향 `MaintenanceInstructorRequestRecoveryLogic` | 공통 2초/10초, 원 instructor/character/ID 보존, metadata 1회+확정 후 읽기 1회 | 다른 교관 열람 허용, 원 명령 재전송0. 제출 뒤4개 RPC 예외/OFF 정확한2·10초, payload 해독·확정 결과3소비자·native 상태 문구 예외를 보강해 전용15개 PASS2.573초. 서버 저장·Maker는 별도 검증 |
| 7 | 본부 champions 등록·큐·편성·조회 `ChampionsRequestRecoveryLogic` | SDK 2초 비차단·10초 표시 종료, 원 ID 보존; mutation 재전송 0, metadata 1 + pure 조회 1, 일반 조회 자동 재시도 최대 2 | 원 ID/RPC가 일치하는 CHAMPIONS_SEASON proof와 확정 거절 metadata를 구분. 다른 방문의 늦은 표시·리플레이 자동 열기 0. UI17 full PASS54.030초+확정 표시 예외/OFF·소진 예산2개 선택 PASS. 네 명령과 초기 조회의 OFF 정확한2/10초, 버튼 렌더/해독/투영 소비 예외 확인(서버 저장과 실제 Maker 화면은 별도). frozen shared/round 신규19 full PASS50.182s, 기존 six-world29 full PASS93.741s. 정상 추가 DB 0, 반영된 manifest 확인 호스트 Get1·Set0; pure 조회 합성 시즌 Get3·Set0. 최초 ticket 귀속 불명·peer 변경의 증거 부재는 업무 제한 유지이며 자동 완료로 세지 않음. Maker NOT_RUN |
| 8 | 연맹 Create/Join/Leave/ownership/Attend/Mission/Shop/WarClaim/chat/notice/identity `HeadquartersAlliancePresenterLogic.BeginRequest/ConsumeResponse` | R/screen/revision·공통2초/10초 표시 owner. 15종 owner의 exact2/10 OFF·이탈 후 late 거절·실제 본부 OnEndPlay 검증 | 실제 HQ 소비자의 READ/Attend/Donate 표시 예외·원 응답 해독·OFF/이전 방문·정상 추가조회0을 대표 경계로 검증. 확정 결과는 되돌리지 않고 기존 최대2 pure 조회만 사용. 서버 업무별 저장 단계와 Maker는 별도. |
| 9 | 연맹기부 `HeadquartersAlliancePresenterLogic.DonateAlliance/FinishDonation` | 보조 native timer 없이 공통2초/10초, 같은 금액/ID 보존 | native timer·실제 전송 예외·OFF 및 응답 해독/확정 후 소비자 예외를 검증. 재시도 가능·개인 저장 미확정 응답은 responseObserved로 소비하지 않아 실제 업무 완료 증거를 뒤에 수락한다. 그전에는 첫조회만, 정확한 proof 뒤 남은1조회; 원 거래 재전송0. Maker NOT_RUN. |
|10| 리그본부조회/티켓충전 `HeadquartersLeagueRequestLogic` | 실제 READ/BUY 전송 예외·OFF에서 정확히 2초/10초, 원 recharge ID 보존, metadata 1회+확정 후 GetLeague | actual decoder 실패 뒤 원 ID·CONTENT 상태 유지, 정확한 충전 proof의 SetState 표시 예외에도 예약 조회 유지. 입장권·에너지 전용 16 전체 PASS; 전체 본부 소비자/native 예외와 Maker는 미검증 |
|11| 에너지구매 `HeadquartersEnergyPurchaseUILogic` | 실제 전송·초기 native Render 예외·OFF에서 정확히 2초/10초, 원 수량/ID 동결, metadata+확정 HUD 조회 | 확정 HUD 소비 전 자기 popup 종료, EndPlay는 owner/ID/조회 queue 먼저 분리. 빠른 계정 proof도 ENERGY만 닫고 LEAGUE 확인창 보존. 전용16 전체+신규1/영향4 재검증 PASS, 기존 에너지8 PASS; Maker NOT_RUN |
|12| 스카우트 시작/즉시완료/수령 `FacilityRequestRecoveryLogic`·관리 UI | 공통2초/10초, 원 intent별 metadata1+확정 후 lifecycle read1 | 실제 3발행 경로 OFF·전송 예외, success payload 해독·수령 연출 예외, EndPlay/timer 해제·late를 검증. 확정 원 ID를 보존하고 새 snapshot만 조회하며 변경·연출 재실행0. 시설12/13 전용18 호스트 PASS; Maker NOT_RUN. |
|13| 치료 배치/완료/일괄작업 `FacilityRequestRecoveryLogic`·치료 UI | 공통2초/10초, 동일 job intent·visit 유지, 최대2read | 실제 수령/즉시완료/취소 OFF·전송 예외와 배치 해독/표시 예외·종료를 검증. 원 명령의 확정 후 정상 snapshot을 받은 때만 다음 슬롯1회. 기존 clinic7/scout4/selection9 호스트 PASS; Maker NOT_RUN. |
|14| 수동Run start/command/detail/load/minigame `ManualRequestRecoveryLogic` | 공통2초/10초, mutation metadata1+확정 후 detail1, 읽기 재조회 최대2 | actual presenter/policy의 decode·Render·Navigate, 확인 후 detail decode, 암전/로딩 취소 예외를 대표 경계로 검증. 같은 원 owner·확정 상태·기존 조회 예산 보존, 새 명령 재전송0·이탈 후 재open0. 전용18 전체 PASS2.186초, 영향 기존7파일62회귀 PASS. Maker NOT_RUN |
|15| 일반auto dispatch/GetAuto/claim/ACK `AutoRequestRecoveryLogic` | 공통2초/10초, 원 intent 보존, metadata1+확정 뒤 RAM관측1; 읽기 복구 최대2 | actual 로딩 취소·성공 해독·응답 Render·loading route 예외4경계를 보강. 확인 상태·원 ID·기존 예산 유지, mutation 재전송0. ACK 사전거절만 원 ID 총3회 이내. 전용24 전체 PASS2.907초 뒤 정상 actual 응답 비교를 보강한 해당1 선택 PASS2.465초, 기존정산5/예산2 PASS. Maker NOT_RUN |
|16| live-auto STEP/LOAD/ACK/TAKEOVER/exit `LiveAutoRequestRecoveryLogic` | 공통2초/10초, job별 원 ID·방문 세대 보존, metadata1+detached RAM관측1 | 클릭·재방문으로 예산 초기화/미확정 명령 재전송0, 닫힌 화면 재open0. 전용16회귀 PASS. 서버 takeover 확정 후 runtime publish는 별도 후속 검증; Maker NOT_RUN |
|17| live-auto reward route/outcome대기 `LiveAutoExplorationUILogic` | 진입/복귀 누락2초, outcome 표시대기10초, 복귀 Navigate 최대1회 | 실제 보상 확인·RULE_CODEX 대기는 유지. 누락된 route의 반복 Navigate/미시청 ACK0, 화면 폴링 타이머 실패 시 OnUpdate 경로. parity14회귀 PASS(13+fixture 보완1); Maker NOT_RUN |
|18| 일반/수동ClaimResult `ManualSettlementRequestRecoveryLogic` | 원 run·claim ID 보존, 공통2초/10초; metadata1+확정 후 완료영수증 RAM관측1 | 실제 Support 전달·Decode·Navigate 예외에도 동일 확정 owner 보존, 새 claim·추가 관측0. 정상 추가조회0·닫힌화면재open0. 전용21 전체 및 기존 route19 전체 호스트 PASS. Maker NOT_RUN |
|19| 정산표시 pending/reveal hold `RewardSummaryUILogic` | claim2초 뒤 가림해제/닫기허용, 추가8초 본부복귀; 실제 보상연출은 유지 | 실제 reveal·문구·타이머/연출 취소·합계 렌더·닫기 예외와 OFF에서도 유한 해제, 영수증 원문/완료 콜백1회 보존. 확인은 본부복귀이며 재수령0. 전용21·기존 보상연출17 전체 호스트 PASS; Maker NOT_RUN |
|20| 리그상자 pick `LeagueMatchSettlementUILogic` | SDK 2초 비차단·10초 표시 관측 회수와 동결 settlement/slot/actionId를 분리. 5초 간격의 같은 ID 전송은 기존 최초+2회 상한 | 실제 10초 Entries→Retired를 검증하며 그때 원 intent를 지우거나 새 선택을 만들지 않음. pending/barrier 응답은 즉시 중단, 늦은 확정으로 재open·보상 연출 0. 전용 20 호스트 PASS; 서버 경제 정산·Maker는 별도. |
|21| 리그정산 ACK `LeagueSettlementFlowLogic` | 같은 ACK ID로 기존 5초×최대 3전송. SDK 2초 비차단·10초 관측 회수, metadata 1회 | recovery OFF에도 표시 종료·원 ID/상한 유지, 선택적 확인 읽기 0. 다시 ON이면 원 ID metadata 1회 후 정확한 늦은 proof만 완료; 새 ACK·이전 화면 재open·보상 재생 0. 전용 19 호스트 PASS, Maker 미실행. |
|22| ~~리그 입장·프리셋 `LeagueEntryUILogic` + `LeagueEntryRequestRecoveryLogic`~~ (2026-10-23 1:1 개편으로 두 로직 제거, 당시 기록) | READ/START/PRESET actual 전송·decode·OFF에서 정확2/10, 원 roster/slot/version/ID 보존, 기존 pure observer 예산 | 확정 render/options 및 actual Navigate 예외 검증. 실패한 동일 방문 복원+원 ID 조회1회만 전달 재시도, mutation 재전송0·이탈 뒤 늦은 이동0. 전용21 전체+정상 registration 조회 보존1/영향2 재검증 및 기존 loading4 호스트 PASS. 서버 Diamond absent body 완료/실제 Maker는 별도 |
|23| 성장선택큐 load/resolve `PostSettlementGrowthQueueLogic` | actual Load/Resolve 전송·OFF 정확2/10, 원 offer·ID 유지; 읽기 최대2회 | 소비 뒤 decoder/확정 summary 전달/복귀 Navigate·Cancel 예외에도 큐 표시 종료, 확정 Snapshot 보존·resolve/ACK 재전송0. 전용14 전체 PASS; 기존 response8은3+실제 helper 로딩 후5 분할 PASS. Maker NOT_RUN |
|24| **원정대 level 알림 ACK** `PostSettlementGrowthQueueLogic.SendAcknowledgement` | 원 ACK ID·level 보존, 공통 2초 관측/10초 회수, HUD 자동 확인 최대 2회 | 실제 알림 확인 완료 후 팝업을 숨기고 ACK 발행. 알림 타이머 생성·해제·연출 예외에도 완료 한 번, ACK 전송/해독 예외에도 변경 재전송 0. OFF·늦은 응답·EndPlay를 실제 owner로 호스트 검증. 원 ACK는 정확한 level/저장 증거만 해제. Maker 미실행. |
|25| SkillChoice/은퇴/선택거절 `SkillChoiceRequestRecoveryLogic` | 공통 2초/10초, 원 offer/job/character/ID 보존, metadata 1회+정확한 retirement snapshot 1회 | 무응답 mutation 재전송 0·선택권 자동 포기 0·같은 offer 자동 재open 0. 전용 10 호스트 PASS; Maker NOT_RUN |
|26| SkillLoadout/stone/equip `SkillLoadoutUILogic` | 공통 2초/10초, 원 operation/character/ID 보존, metadata 1회+확정 후 snapshot 1회 | 무응답 mutation 재전송 0, 일반 snapshot을 원 소비 영수증으로 해석하지 않음. 전용 8 호스트 PASS; Maker NOT_RUN |
|27| 승급성향결과 `PromotionPersonalityUILogic`(2026-10-21 승급 성격 선택 폐지로 제거) | 공통 2초/10초, 후보·원 ResolveId 보존, metadata 1회+확정 후 조회 1회 | 닫힌 popup 재open 0·미확정 선택 재전송 0. 전용 11·기존 18 호스트 PASS; Maker NOT_RUN |
|28| 외형 snapshot/page/preview/preset `CharacterAppearanceRequestRecoveryLogic` | 실제 RPC throw·OFF에서 정확히 2초/10초, exact target/visit/generation, 읽기 최대 2회. preset 원 slot/revision/ID 보존 | 실제 payload decoder·Snapshot 소비 후 decoder/render·대원 EndPlay native clear 예외를 추가 검증. 실패한 projection은 이전 값 보존+편집 잠금, 늦은 응답·새 차감 0. 외형 전용 25 및 기존 43 호스트 PASS; asset preload/렌더의 전체 예외와 Maker는 미검증 |
|29| 외형 토큰 구매/적용 `CharacterAppearanceSelectionSupportLogic` | BUY/APPLY 각 원 ID·선택 문자열 보존, RPC 예외·OFF에도 2초 확인창 해제/10초 표시 종료, 자동 metadata 최대 1회+확정 후 조회 | 확정 구매의 label renderer 예외에도 preallocated applyId 1회, decoder 실패 원 ID 보존, 실제 support EndPlay clear 예외 뒤 owner 종료. 숨긴 방문 자동 적용·거래 재전송 0. 외형 전용 25 호스트 PASS; 플랫폼 결제/native Maker 미검증 |
|30| 스킬숙련·초기무기·각인상속팝업 `SkillMasteryUILogic:534–538`; `StarterWeaponUILogic:137–138`; `EngravingInheritanceUILogic:174–178` |자체대기아니고요청직후Close.숙련parentmutationport,상속은공통session Track후Close | 부모정비/각인owner가완료를받아야함.팝업닫았다고업무끝아님;부모R전달/실패유지C검증 |
|31| 각인화면/choice/refine `MagicEngravingUILogic:177–219/382`; ActionController:30–101 |공통12초+2read,screen/operation/actionId | snapshot복구후ConfirmRecovery,소진timeout안내.2초비차단,적용불명각인같은장비후속변경차단 |
|32| 목표/업적 claim/all/choice `QuestAchievementUILogic` | 공통 2초/10초, 원 claim ID·objective 유지, metadata 1회+확정 후 GetObjectives 1회 | 일반 snapshot으로 지급 완료 추정 0·무응답 재지급 0·늦은 보상 popup/튜토리얼 재생 0. 전용 6 호스트 PASS; Maker NOT_RUN |
|33| 시장query/bid/release/recover `TransferMarketUILogic:354–370/417–432` |12초;LatestQuery/MutationID+visit.자동read2회 | timeoutR폐기+marketReadyfalse,보유cachedrowsreadonly.수동Refresh예산reset.자동낮은빈도조회/해제와2초안내 |
|34| 일반·시장우편list/read/claim/all `MailboxUILogic:556–579/605–611` |12초;operation별R+visit+source.자동refresh1회 | 이후탭/재open수동.기존목록/선택보존하되claim불명W보호;late동일source만;serverreceipt조회로자동해제 |
|35| 상점구매 `ShopUILogic:525–557/1064/1118` |12초;shopOrder고정R/상품/수량,자동query2회 | 소진retryReady+ConfirmPopup **수동**.PurchaseInFlightfalse라도W아직미확정.새주문허용조건을serverauthority와연결 |
|36| **상점 일반 GetShop** `ShopUILogic.TrackShopRead` | 별도 조회 owner의 2초 중립 표시·10초 ID 회수, 자동 조회 최대 2회 | 실제 Refresh/응답/Reset/EndPlay에서 OFF·이전 방문·RPC/해독/Render 예외를 호스트 검증. 원 캐시는 보존하며 구매 영수증의 확인과 분리. OFF에서 새 자동 조회를 예약하지 않음. Maker 미실행. |
|37| 원정대 profile GET/SET `ExpeditionProfileUILogic` | 공통 2초/10초, 이름·엠블럼·원 ID 동결. GET 복구 최대 2회, SET metadata 1회+확정 후 fresh read | 2초 HOME 복귀, 수동 이름 변경 재전송 0·다른 방문 강제 재open 0. 전용 6·기존 popup 9·이름 변경권 8 호스트 PASS; Maker NOT_RUN |
|38| 대화 Start/Next/Choice `DungeonDialogUILogic` | 원 visit는 2초에 종료하고 10초에 SDK의 닫힌 관측을 회수. 이전 응답 거절; 선택 재전송 0 | 이미 2초에 닫힌 visit는 10초의 활성 HARD 분모에 추가하지 않으며 Retired.closed를 유지, 두 번째 Close/Navigate 0. 현재 server choice는 보상 없는 transient 노드 이동. 전용 16 호스트 PASS, Maker 미실행. |
|39| Tutorial 시작ACK/진행Persist `TutorialRequestRecoveryLogic` | 공통2초/10초, metadata proof1회+ACK 확정 후 snapshot1회. 명시 일시 사전거절만 원 ID 총3시도 | 실제 grant/persist 전송·grant 해독·확정 후 표시 소비자 예외를 추가 검증. 확정 상태는 보존하고 표시 실패 시 기존 안내만 숨기며 재적용/재요청0. target 포함 호스트28회귀 PASS; 원 세대/값과 정상 DB 경로 유지. Maker NOT_RUN. |
|40| Tutorial target 준비 `TutorialFlowLogic.ScheduleTargetRetry` | 2초 안내 숨김·10초 관측 회수, 0.2초 재탐색의 timer 예약 실패는 기존 frame fallback | 실제 targetWait 소유권·OFF·예약/해제 예외·이전 callback·EndPlay·표시 소비자 예외를 호스트 검증. 이전 callback은 새 target attempts/표시를 바꾸지 않음. 진행 저장/건너뛰기0. Maker NOT_RUN. |
|41| IntroCard seen ACK `FeatureIntroCardLogic` | 원 card/ID 보존, metadata 1회; 2초/10초 공통 계측, 정상 추가 조회 0 | actual FinishCard·ACK 소비자에서 gate 전달/캐시 무효화 예외가 원 seen 발행이나 다음 원 ID를 누락하지 않음. 무응답 재전송 0, 명시 admission 거절만 같은 ID 총 3시도. 로컬 dismiss·순서·OFF 유지. 전용 15·기존 welcome 9 호스트 PASS, Maker 미실행. |
|42| **이벤트보드 GetLiveOps** `LiveOpsEventBoardUILogic.TrackBoardRead` | 2초 중립 표시·10초 ID 회수, 자동 조회 최대 2회 | 실제 Refresh/응답/Reset/EndPlay에서 OFF·이전 방문·RPC/해독/표시 소비자 예외를 호스트 검증. 이전 요청의 결과로 새 방문을 덮지 않으며, 확인 실패 시 기능 제한 표시 후 닫기 가능. Maker 미실행. |
|43| 음량·표시설정저장 `ClientAudioSettingsPersistenceLogic`·`ClientDisplaySettingsPersistenceLogic` | 0.35초 debounce, 공통 2초 저장지연 표시·10초 관측 종료. 원 요청 ID·현재 로컬 값 보존, 확인 조회 최대 2회 | OFF에서도 표시 기한 유지, native timer 생성·해제·전송 예외에도 변경 재전송 0. 늦은 정확한 저장 proof만 상태 완료. ancillary18 호스트 PASS, Maker 미실행. |
|44| Equipment spec hover조회 `EquipmentSpecPresenterLogic` | 요청별 공통 2초 비차단·10초 관측 종료, 템플릿별 총 2회 실패 상한·세션 캐시 | 타이머 생성 실패는 프레임 시계로 처리. payload 해독 예외·잘못된 타입에서도 정확한 pending 항목을 해제하고 자동 재조회 0. OFF·이탈 뒤 추가 조회 0을 실제 owner로 검증. ancillary18 호스트 PASS, Maker 미실행. |
|45| badge/전투력/월정액 후 snapshot `NotificationBadgeLogic`·`PowerChangeFeedbackLogic`·`CommerceShopPresentationLogic` | 배지·상점 projection은 원 요청/actor와 공통 2초·10초. 추가 조회 최대 2회; 전투력은 표시 캡처만 10초 정리 | 실제 badge RenderAll·전투력 PresentDelta 소비자 예외, 상점 읽기 취소·전송·해독·알림 예외와 OFF/late/teardown 검증. local owner 정리를 먼저 끝내고 경제 명령·유료 지급 재실행 0. ancillary18 및 commerce10 호스트 PASS; 모든 UI 소비자 조합·Maker는 별도. |
|46| 문의작성/list/read/case pages `SupportInquiryUILogic` | 원 제출/조각 ID 보존, 2초 비차단·10초 표시해제. metadata 최대2조회·실패 witness의 전체조각 대조 최대2Read | 실제 Status/RenderRows/완료 카드 소비자 예외에도 원문·확정 receipt 유지 및 재제출0. UI12 호스트 PASS; 기존 저장 대조 근거 유지. 합성500행 대조1회105 Get크레딧(2회210), writer 상한168/회·336/2회, 정상 추가0·추가Set0. witness 부재/만료 UNKNOWN 유지, Maker 미실행. |
|47| 운영권한gate `OperationsAdminUILogic` | 공통2초 중립 shell·10초 표시 종료, 같은 방문의 원ID 및 선택적 조회 최대2회 | actual 역할 렌더링 예외가 조회를 막지 않으며, 확정 거절은 audit grid 정리 예외에도 권한·보호 조회를 철회. 늦은 다른 방문 승인0, OFF 정리 유지. 전용9·기존admin10 호스트 PASS, Maker 미실행. |
|48| 운영계정/상세/감사/미리보기 `OperatorPlayerManagementUILogic.TrackRead`·`OperatorWorkspaceUILogic.TrackRead` | 실제 Workspace11+Player5 읽기의 공통2초/10초, 원 조회·방문 소유권 | 복구 OFF/ON에도 같은 기한·자동 재발행0. 실제 16개 표시 소비자 예외와 이전 방문/정리 경계를 호스트 검증(전용8개 PASS). 이 읽기 owner는 선택적 자동 조회를 만들지 않으며 데이터·권한 결과를 추정하지 않음. Maker NOT_RUN. |
|49| 운영변경·보상/회수/복원 `OperatorAssetActionUILogic`·`OperatorCommandWaitLogic`·Workspace | 공통2초/10초 표시와 원 변경 ID·검토의 작업/원본/배송 ID를 분리, 확인 조회 최대2회 | 표시·완료 소비자 예외가 원ID 확인을 생략하거나 확정 효과를 취소하지 않음. 정확한 영수증·BIND·작업 상태만 종결, 자동 변경 재전송0. asset8·workspace8 호스트 PASS; 서버 fence·원문 보존 유지, Maker 미실행. |
|50| 운영reset진행overlay `OperatorAccountResetUILogic:48/95–113/151–175` |60초응답;RESET claim은BACKUP60초/후속5초메시지 | 실패에표면복원.시각overlay해제와server의authorizedreset업무fence를분리;대상실제W무조건release금지 |
|51| 운영서버연결/명령콘솔 `OperatorConnectionUILogic`·`OperatorCommandConsoleUILogic` | 조회는 현재 방문의2초/10초, 변경은 별도 원 ID와 제한된 metadata 확인. 콘솔 Maker 전용 | native 출력·알림 소비자 예외에도 원ID 확인/종결을 유지. 확인 metadata 또는 보고서 표시 실패는 자동 수집과 이전 다음 명령을 지워 재실행0. credential 재전송·권한 추정0, 전용16 호스트 PASS, Maker 미실행. |

### 연출·전투 ACK의 추가 대기 경계

| 지점 | 현재 경계 | 안전한 대처 |
|---|---|---|
| `Replay/CombatReplayDirectorLogic:83–90/142–192/389–413` LIVE boss READY·chunk·speed ACK | LIVE idle recovery 한 번통지; pending speed는1초마다계속재송신(총횟수상한없음).R 대신run/boss/combat/sequence.일시정지동안의사용자대기는별도 | 무응답speed변경이RPC폭주하지않도록frequency/backoff,요청소유/종료정리.실제combat종료를합성END로꾸미지말고owner조회로회복 |
| `Shared/UIShell/Motion/BattleTransitionOverlayLogic:114/139/226/440` | BATTLE_FX busy,routewait6초후Abort.이미확정된replay를보여주는연출시간과분리 | 2초후새입력피드백/비차단상태,route실패는해당busy만해제.전투ACK자동완료로속이지않기 |
| `Shared/UIShell/Motion/SupplyBlackoutOverlayLogic:116/301/458–460/520–527` | SUPPLY_BLACKOUT busy,탈출/예상탈진서버응답20초.정산revealhold대기 |2초뒤상태안내+가림완화,20초지나원맵복원/권위read.보상정산은원문유지 |
| `Shared/UIShell/Motion/RewardAcquireOverlayLogic`와 `LeagueChestOpeningPresenterLogic` | 확정reward의시각sequence/callback;리그상자연출은0.75+stagger0.6+rewardhold2 등 | 연출2초초과자체는서버응답위반아님.확정전reward표시/확정후callback유실을분리해ownerwatchdog/skip/cleanup검증 |
| `Character/UI/RecruitRevealUILogic:187/291` 및 RecruitArrivalPresentation | avatar/레이다/가시성준비및연출,서버로스터신규생성응답뒤localqueue | 무한자산준비와서버미확정분리;실패시placeholder+원대원보유권유지.서버대기분모에연출사용자선택을섞지않음 |
| `Shared/UIShell/Screen/UIProgressiveFillLogic`, `MaintenanceDetailLayoutLogic:1246–1289` | 카드/레이아웃프레임준비,서버요청이아님.카드grace/portraitwait CSV0.3/0.35초 |전체spinner아닌placeholder,UIgeneration유실시cleanup;보상데이터를누락/재지급하지않음 |
| `Shared/UIShell/Screen/UIScreenHistoryLogic`와appearance cover gate | history.Pending가coverReady를막을수있으나외부RETURN6/14초가그림가림상한 | 실패historyrestore가현재screenownership를위조하지않도록owner기반복원.신규서버조회세대를인계해야함 |

### 공통 UI 복구 계약 — 승인 전 제안

1. `presentationOwner = screen + visitGeneration + requestId`와 `businessOperationId`를 별개로 둔다. 2초 뒤 visualState=PENDING_NONBLOCKING, 지정 hard deadline 뒤 소유 spinner/button/reveal claim만 해제한다. W를 취소하지 않는다.
2. 종료·예외·화면이탈·교체응답 모든 경로에서 owner별 idempotent cleanup을 호출한다. `pcall`은 에러를 삼키는 것으로 끝내지 말고 실패상태/cleanup/report를 실행한다. 하나의 overlay owner가 다른 RESET/confirmation 소유권을 지우지 않는다.
3. 최초 visual response·request terminal/unknown·business commit·reconcile completion 시각을 각각 측정한다. 3/10/30초 delay/lost reply/malformed response/consumer throw/timer creation failure/OnEndPlay late callback을 가족별 C에 추가한다.
4. late response는 현재화면을강제로다시열지않고operation상태만소비한다. 필요하면같은authoritative범위read를합친다. correlation불일치무시만하고pending을영구보존하면안된다.
5. 수동재확인대신 UI 자동조회는최대burst/동시1개/전체페이지재생성상한을둔다. 지속되는경제unknown의확인은server계정업무경계에서낮은빈도로담당한다. 클라이언트가새거래ID로업무를반복하지않는다.
6. 정상경로 추가DB0을 유지한다. 기존응답/cachedprojection/flagcache를활용하고모든UItimeout마다13도메인fullLoad를보내지않는다. 장애추가비용은operation별query key/시도수/페이지수로보고한다.
7. client timeout counter는per-kind 분모와coverage를함께보고하며모든timeout을platform/data실패로단정하지않는다. 사용자도움말/정지/선택과화면전환자산대기를별도reason으로남긴다.


### A2 추가 지표와 배포 prerequisite

`requestErrorRate`의 분모는 operation별 **같은 집계 window에 처리 결과가 관측된 logical 사용자 요청**이며, 분자는 그 중 REQUEST_EXCEPTION/실패 종료 건이다. 집계 기준 시각은 결과 관측 시각으로 고정하며 그 창의 시작 요청 수를 이 종료 분모와 섞지 않는다. `acceptedCount`, `completedCount`, 창 끝의 `inFlightCount`, `unknownCount/age`, 누락 coverage를 각각 함께 표시한다. clientActionId 재전송·서버 내부 retry는 같은 요청의 별도 시도 지표로 기록한다. 아직 UNKNOWN인 요청은 실패로 단정하지 않으며, 종료가 누락된 요청까지 전체 성공·실패율을 증명했다고 표시하지 않는다.

`clientWaitTimeoutRate`의 분모는 requestKind별 해당 visual/hard deadline의 **판정 기회가 집계 창에 도래한** client logical 대기 등록 수이며, 분자는 그 deadline을 넘긴 **고유 요청 수**다. 아직 판정 시각이 오지 않은 새 요청을 성공처럼 분모에 먼저 넣지 않는다. 2초 초과와 hard timeout은 deadline별 별도 분모/분자로 계산하고 한 요청에서 여러 timer가 울려도 같은 지표에 중복 가산하지 않는다. 애니메이션 재생시간·사용자 선택·의도 pause는 이 분모에서 제외한다. 클라이언트 표본은 transport 손실과 사용자 보고의 범위를 표시하고 서버 장애 원인을 직접 증명하는 것으로 쓰지 않는다. 두 rate의 경보는 1% 초과 또는 이전 빌드 대비3배를 제안한다. 절대율은 정상15분 n≥100·분자≥2, 배포 감시는 n≥30·분자≥2이며2시간 누적 표본부족을 병기한다. 상대율은 양쪽 최소표본·현재사건≥3·baseline>0 조건을 앞 A 승인안과 동일하게 적용한다. baseline0/coverage누락은비율확정이아니다. 값은 아직 운영 확정/실행 PASS가 아니다.

B3 배포 gate의 필수 초기 경로는 **신규 계정 생성→로드→저장→재로드**다. native NotFound 및 nil/Version=*0와 저장된 empty/malformed, 기존계정의 일부domain 누락을 구분한다. 기존 대표 사본의 old→new→old 왕복과 신규 계정 경로를 각각 통과해야 한다. 10/18 신규 계정 버그 수정은 정확한 commit·해당 regression 연결을 조사 근거로 남기고, 이 문서의 새로운 정상/손상 fixture가 과거 수정의 미검증 빈틈을 덮는지 확인한다. 초기 starter/identity/지급이 부분 생성되거나 returning 계정이 NEW로 초기화되는 경로는 허용하지 않는다.

collector Discord는 **사용자가 제공한 운영 사실**에 따르면2026-10-20 private webhook 설정, 과거79건의 행을 삭제하지 않은 SKIPPED_BACKLOG 전환, 테스트 SENT 확인이 완료됐다. 이는 이 설계의 새 이벤트·counter·fingerprint·PUBLISHED 도착 검증 PASS를 뜻하지 않는다. 배포 prerequisite는 (1) 로그채널 webhook과 문의 직접알림 webhook의 분리, (2) MAKER/PUBLISHED별 채널 routing 또는MAKER필터, (3) 비밀 미노출·멘션없음·실제message ID ACK, (4) 전송설정 실패와collector불통/queue drop의coverage경보, (5) 테스트채널에서각새유형및rate알림도착검증이다. 기존 collector는환경필터없이다같은webhook을사용하므로설정형filter/routing을추가한다. SKIPPED_BACKLOG를SENT로재해석하거나행을삭제하지않는다.

C 확대에는 업무17개군×prewrite/native중/확정후예외, 응답유실·3/10/30초지연,1000001write→1000006confirm,lateACK+UserLeave,동일domain이전dirty존재,부분BatchACK+새generation,paidduplicate/marketsharedACK/mailclaim을포함한다. client51개군은 owner cleanup·2초visual·hard deadline·late correlation·timer생성실패·decode/consumer예외·화면이탈/재진입을검증한다. 대표Maker는Navigate→TRANSITION_DONE→상태로그를사용하고execute_script후logs확인필수다. 현재 결과는**NOT_RUN**이며임의PASS로바꾸지않는다.

### 추가 지시 일관성 확인

- 원문1의 경제 보호/77행·원문 보존, 추가1의 A분모/Bgate/C주입, 추가2의 단일배포/기능kill/기존런북/PB리허설, 추가3의 플레이중예외·모든업무UNKNOWN·client대기를 같은release candidate에 포함한다. 단계별커밋을분리배포승인으로해석하지않는다.
- 요청전정상dirty보존,원자저장과Batch부분ACK,이미확정된지급과후처리실패,공유부작용과accountnative경계를분리한다. 모든경로를samebytes만으로무조건replay하는정책은채택하지않는다.
- 지속재확인은총비용유한보장이아니며회당/시간당/관측H로보고한다. 정상추가Get/Set0은새영구intent없음·journal없는경로유지·4KBtier비증가까지검사한다.
- 데이터오류/코드예외는최소기능격리로진행을이어가되필수경제권위가없으면관련보상/소비를열지않는다. 운영자가명시적으로요청한resetkick은장애kick통계와분리한다.
- 모든새경로on/off,신규계정,old/native왕복,플레이북1~10,실제현재C11·패치후동일조건실측,보고도착의미확인범위는별도표시한다. 설계승인/배포승인/라이브DB승인은여전히별개이며현재구현완료·배포준비완료선언은없다.
