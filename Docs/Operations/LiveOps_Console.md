# 라이브 운영·읽기 전용 분석

2026-09-21. 이 문서는 현재 구현의 사용법과 관측 한계를 설명한다. 기존 [문의 조사](Support_Inquiries.md), [개별 계정 조회](Account_Inspection.md), [배포·복구](Release_Runbook.md)를 함께 사용한다.

> **2026-10-20 승인된 복구 확장 구현 중:** 비율 경보·형식 지문·요청 예외 보고와 기능별 킬 스위치의 로컬 구현·호스트 회귀가 진행됐다. 메뉴 전체/원격 배포/Maker 리허설의 완료를 뜻하지 않는다. 현재 범위와 미확인은 [Live_Release_Hardening](Live_Release_Hardening.md), 운영 플래그 typed 경로·전파 한계·환경별 Discord 분리·실제 전송 확인과10개 플레이북은 [Release_Runbook](Release_Runbook.md)이 정본이다. 라이브 DB·배포·설정 변경 승인은 별도이며 수집 공백을 실패0으로 해석하지 않는다.

형식 지문은 새 운영 화면이 아닌 기존 HTTP 보고 경로의 `resilienceShapes`와 collector 로컬 `--storage-shapes` 조회로 제공한다. 로그인에서 이미 읽은 migration 전 입력의 허용된 경로·타입·schema·배열 길이 구간·codec/bundle만 포함하며 값/동적 ID/계정 식별자는 없다. 격리 영역은 제외한다. 정상 저장 형식과 신규13영역 전체 부재 입력은 구별하고 부분 부재를 신규 계정으로 추정하지 않는다. `RESILIENCE_SHAPE_CAPTURE_ENABLED` OFF는 새 수집과 미전송 큐를 중지하며 저장 보호에는 영향이 없다. 수집기 reader를 먼저 갱신해야 하고, 실제 배포/도착은 아직 NOT_RUN이다. 비용·상한·반출과 합성 코퍼스 명령은 기존 Release_Runbook의 B1/B2 절을 따른다.

보고 채널의 세 스위치는 독립적이다. REPORTING OFF는 상세 이벤트, COUNTERS OFF는 counter/heartbeat의 새 생성 및 미전송 window, SHAPE_CAPTURE OFF는 형식 수집/대기열을 중지한다. COUNTERS OFF 동안 남은 counter/gauge는 폐기하고 다시 켰을 때 과거 구간을 정상0으로 이어 붙이지 않는다. 기존 직접 장애 알림·계정 원문·미확정 거래 barrier는 유지한다. `report_transport_contract_regression.py`는 actual reporter→cached transport→로컬 HTTP collector까지 outage/429·큐 상한·재시작·ACK 유실 중복 및 typed event/fingerprint/counter 도착을 검사한다. Discord 전달 워커는 가짜 응답 포트로만 확인하며 원격 수신과 Maker 실행의 증거가 아니다.

공통 rule ID를 여러 업무가 사용하는 경우 `ruleLocation`은 명시 ruleLocation → 해당 event의 명시 failureLocation → 실패 전 snapshot의 ruleLocation → 공통 rule ID 위치 순서로 정한다. 기존 허용된 method label/숫자 위치만 build source map으로 해석한다. 따라서 Diamond 후처리와 Champions 후처리가 같은 `PERSIST.REQUEST.EXCEPTION`을 쓰더라도 실제 각 업무의 발생 메서드를 가리키며, 계정 원문이나 예외 문자열에서 위치를 추측하지 않는다.

## 시작

1. 본부 → 운영 → 도구 → 명령어 콘솔로 들어간다. 일반 변경은 운영 화면의 typed form으로 검토·실행하고, 명령 콘솔은 도구 페이지의 예외 경로다.
2. `accounts list` 또는 **유저 목록**을 실행한다. 한 번에 저장소 5개를 표시하며 다음 결과 버튼으로 이어서 조회한다.
3. 상세 요약은 `accountinspect <ProfileCode>`, 전체 지원 도메인은 `accounts export <ProfileCode>`로 읽는다.
4. 여러 계정은 `accounts scan 100`으로 순차 수집한다. 개별 export도 조각을 자동 수집한다. **COPY JSON** 표시에서 결과 입력란을 Ctrl+A/Ctrl+C로 복사해 HTML에 가져온 뒤 **다음 결과** 또는 `accounts copied`를 실행한다. 다음 묶음이 준비될 때마다 반복한다.
5. 분석 화면은 프로젝트 루트의 `StartAnalytics.cmd`(또는 `python tools/msw/liveops/analytics.py serve --data <analytics.sqlite>`)로 연다. 로컬 127.0.0.1에서만 열리며, 자료를 계산하는 것은 이 PC의 분석 프로그램(Python·SQLite)이고 화면은 결과 페이지만 표시한다. 분석 자료는 `analytics.py export`로 만든 패키지 또는 `analytics.py import`로 만든 분석 SQLite를 사용하고, 표 내보내기는 Excel에서 열 수 있는 UTF-8 CSV다.

자동 클립보드 복사·호스트 파일 저장 API는 사용하지 않는다. 모바일의 텍스트 복사는 실기기 검증 대상이다. `scan`은 명시한 저장소 개수까지만 한 계정씩 상세를 수집하고, 복사 대기 중에는 추가 읽기를 멈춘다. 조회/명령 감사도 비용을 쓰므로 필요한 범위를 정해서 실행한다.

## 운영 화면의 읽기 갱신

2026-10-08 22:51~23:17 KST 후속 Maker 검증: STARTUP_CONTENT_OK 203개 데이터셋·40,145행, Load OK와 HOME·운영 화면 Navigate 완료, 빌드 Error0/기존 Warning102를 확인했다. 감사 UNAVAILABLE와 별도로 계정 메뉴/목록이 열렸고, 30초 AUTO·초 단위 성공/원천 시각 표시·REUSE 재진입 시각 보존 및 자기 계정 상세 FORCE의 실제 새 스냅샷/세대를 확인했다. 실제 자기 계정 STACKABLE 1개 보상 우편 미리보기의 서버 OK와 23:15:13 최종 버튼 가시/활성·문구 “보상 우편 보내기”, TUTORIAL 초기화 미리보기의 23:15:40 서버 OK·COLLECTOR 경로·최종 버튼 가시/활성 및 범위 변경 시 승인 무효화를 확인했다. 우편 발송·초기화 commit은 호출하지 않았다. 문의함 LIST/READ와 RESOURCE_HUD 실제 요청 모두 성공했고 23:17:11 HOME 복귀 후 부모가 Maker를 종료했다.

이번 네이티브 클라이언트의 실제 ApplyList 실패 경로 주입은 기존 행·성공 시각 보존을 확인했지만 실제 네트워크/저장소 장애를 일으킨 시험은 아니다. 늦은 응답·권한/깊은 사본 경계의 호스트 회귀를 모두 네이티브로 재현한 것은 아니다. normal 로그에는 임시 probe assertion 오류 2건(EnableInHierarchy 대신 EnabledInHierarchy 필요, 최소 문의 목록 행에 없는 profileCode 가정)이 있었고 probe 수정 후 소스 변경 없이 PASS했다. 해당 실행에서 애플리케이션 런타임 오류는 발견하지 못했으나 raw normal Error0으로 기술하지 않는다. 이 22:51~23:17 주기에는 기존 STARTUP_SMOKE_WARN와 감사 원천의 AUDIT_SNAPSHOT_APPEND_UNAVAILABLE가 남아 있었다. 해당 감사 경고는 아래 후속 검증에서 원인을 확인해 해결했으며 모든 과거 장애나 크레딧 고갈 원인을 확인한 것은 아니다. native 텍스트는 base20pt preferredHeight44.61/rect44 및 BestFit18..20이며 전언어/픽셀 배치를 검증했다고 보장하지 않는다. 실제 메일 발송·reset·저장/재접속 및 DB 대기 중 실제 게임 진행·최대 부하/즉시 지연은 미검증이고 월드는 게시하지 않았다. 저장 스키마/키/ID/영수증 의미는 불변이며 구버전 descriptor legacy/bundle 합성 사본은 바이트·잔액·작업·우편·영수증/write0을 보존했지만 실제 운영 export 사본을 검증하지 않았으므로 전체 운영 배포 호환성 완료를 주장하지 않는다. 기존 A4 부분 저장 journal 증거 한계도 유지한다.

2026-10-08 23:47~23:50 KST 부모의 감사 수정 최종 검증: 원인은 미기록된 과거 일자의 SortableDataStorage.GetAndWait가 성공 코드 0과 nil 카운터를 반환하는 네이티브 부재 형태를 AUDIT_INDEX_INVALID로 판정한 것이다. 기존 NotFound 또는 성공0/nil만 missing으로 정규화하여 schema1 일별 이력 조회를 계속하고, 비정상 nonnil 카운터·실제 인덱스/BatchGet/페이지/디코딩 오류는 계속 UNAVAILABLE로 처리한다. schema2 append와 schema1 원본·키·스키마·writer는 그대로이며 감사 행을 재작성·복구·삭제하지 않았고 추가 DB 조회/쓰기도 없다. 실제 작성 메서드와 사본을 사용한 회귀는 수정 전 해당 부재 assertion에서 실패한 뒤 수정 후 14/14 통과(15.56초), 기존 값·false·원문과 write0 및 실제 오류 failclosed를 확인했다. 23:48:15 운영 권한 응답 OK와 OPS_ADMIN_AUDIT FRESH 24행, 23:48:41 미기록 일자 missing=true/keys=0/writes=0, 23:49:36 FRESH 24행을 확인했다. 별도 ListOperatorAudit 그룹 조회와 감사 표는 23:50:18 가시 행 2개를 확인했으며 표에 24행을 표시했다고 해석하지 않는다. 최종 빌드 Error0/기존 Warning102·이번 주기 runtime Error0·감사 조회 불가 경고0이며 STARTUP_SMOKE_WARN 1건(worstRunMs=5699.0)은 남았다. 23:50:19 HOME 완료 후 부모가 Maker Stop/edit를 확인했다. 이번 경고는 부재 인덱스 처리 문제이며 관측된 크레딧 고갈이 아니고 모든 과거 DB 장애의 원인을 확정하지 않는다. 실제 변경 commit·운영 계정 저장/재접속·게시·최대 부하/즉시 지연 미검증 및 기존 A4 부분 저장 journal 증거 한계는 유지한다.

운영 화면은 등록된 Navigate OPEN_OPERATIONS_ADMIN으로 진입한다. 계정 목록·선택 계정의 일반 상세에서 일반 이동/검색/정렬/분류/페이지는 REUSE, 수동 새로고침은 FORCE, 열린 정식 화면의 약30초 갱신은 AUTO다. 한 번에 하나의 읽기만 진행하며 실패·부분·보류는 이전 행/페이지와 성공 시각을 유지한다. 상단 DataFreshness의 초 단위 KST 성공 시각과 목록 요약의 가장 오래된 계정/상세 원천 관찰 시각을 함께 읽는다. FRESH는 모든 계정 원본이 동시에 최신이라는 뜻이 아니다. 목록은 저장 요약·확정 저장 알림과 제한된 미확인 재시도를 쓰며 새 주기 조회를 감사·사건·초안·작업·내보내기에 추가하지 않는다.

같은 성공 세대의 명시 REUSE PAGE는 전체 갱신 실패 중에도 이동할 수 있지만 실패한 FORCE/AUTO는 현재 페이지를 첫 페이지로 되돌리지 않는다. 정렬/검색 재진입의 만료 커서는 이전 화면을 유지해 첫 페이지 REUSE로 한 번만 복구한다. 전역 감사만 실패하면 admin.auditState=UNAVAILABLE/auditErrorCode=AUDIT_UNAVAILABLE와 audit 생략을 표시하며 독립 검증된 권한의 계정 메뉴는 사용할 수 있다. 이전 감사 이력은 같은 계정·검증된 권한 범위에서만 원래 기록 시각과 실패 안내로 표시한다. 감사 조회 불가를 정상 빈 이력이나 변경 성공으로 해석하지 않는다.

사용자 저장소 명부의 GetUserDataStoragePagesAndWait 관측은 ListDataStorage, 항목 GetPagesAndWait는 별도 List 버킷이다. 클라이언트 캐시/원본 계정 재조회0은 명부 권한 읽기까지0을 뜻하지 않으며 모델 크레딧을 실제 청구 잔액으로 보지 않는다.

## 조회·분석 계약

계정 내보내기는 서버의 `OperatorDataExplorerLogic.ExportAccount`에서 대상 DB를 읽기 전과 읽은 후에 `ACCOUNT_READ` 권한을 확인하고, `ExportPart`도 매 조각 요청마다 같은 권한을 확인한다. 화면 RPC·`accounts` 명령·아카이브 작업에 공통 적용된다. 게시 환경과 Maker 모두 활성 운영자 명부의 운영자 또는 계정 조회 권한을 위임받은 역할(`READ` 포함)만 허용한다. 일반 사용자·만료/비활성 명부·명부 조회 실패는 거절하고, 권한이 회수되면 해당 호출자의 캐시된 내보내기도 폐기한다. 조각은 생성한 호출자에게만 반환한다. Maker 자체가 계정 읽기 권한을 부여하지 않는다.

공식 `DataStorageService.GetUserDataStoragePagesAndWait` → `UserDataStoragePages.GetCurrentPageDatas` → `LoadNextPageAndWait`/`MoveToNextPageAndWait`를 사용한다. 존재하는 사용자 저장소를 열거하며, MSW 전체 회원 명단을 제공하는 기능은 아니다. 저장소 ID를 ProfileCode로 단정하지 않고 PlayerCore의 소유자와 일치할 때만 확인된 계정으로 표시한다.

| 명령 | 결과 |
|---|---|
| `accounts list`, `accounts next <cursor>` | PlayerCore·Resources 요약, 계정 확인 여부, 스캔 ID·페이지·완주 여부 |
| `accounts export <ProfileCode>` | PlayerCore, Characters, Squads, ActiveRun, Resources, Inventory, PendingJobs, RunHistory, QuestProgress, AchievementProgress, GeneralMail, GameplayFactOutbox, League |
| `accounts part <exportId> <page>` | 동일 내보내기의 조각 재조회. 대상 계정 DB는 다시 읽지 않고 운영자 명부 권한은 재확인 |
| `accounts scan <1..1000>` | 공식 저장소 열거 + 13도메인 순차 수집 시작. 클라이언트가 복사 묶음마다 멈춤 |
| `accounts scan-status` | DB 호출 없이 진행·상한·실패·완주 상태 확인 |
| `accounts scan-next <scanId> <scanned>` | 진행 위치를 확인한 한 단계. 같은 직전 위치 재시도는 캐시된 첫 조각 재전송 |
| `accounts scan-skip <scanId> <scanned>` | 읽기 실패로 멈춘 정확한 위치만 실패 행으로 남기고 건너뜀 |
| `accounts scan-more <scanId> <1..1000>` | LIMIT_REACHED 상태에서 같은 커서의 수집 상한 추가 |
| `accounts pause`, `accounts resume`, `accounts copied` | 콘솔의 자동 읽기 중단·재개·현재 묶음 복사 확인. 게임 데이터 변경 명령이 아님 |
| `accounts cancel` | 현재 운영자의 읽기 커서·내보낸 바이트 폐기 |
| `accounts health` | 현재 서버 인스턴스의 수집 중 응답·저장·경제 관측 |
| `accounts history [cursor]` | 보존된 5분 표본 한 개씩 읽기 |

상세 조회는 최대 2 MB, 조각당 원본 4,500바이트를 UTF8_HEX로 운반한다. 목록 커서는 10분, 내보내기는 30분 유효하다. 운영자당 요청 간격은 5초, DB를 읽는 explorer 요청은 같은 인스턴스에서 20초 간격이다. 읽기 실패·지원되지 않는 미래 스키마·키 부재를 빈 계정/잔액 0으로 바꾸지 않는다. 저장본을 디코딩할 뿐 초기화·마이그레이션·재저장하지 않는다. 계정 세션 키나 초기화 seed는 읽지 않는다.

관측 시각은 마지막 저장 시각이 아니다. 여러 도메인을 읽는 동안 게임 저장이 발생할 수 있으므로 원자적 스냅샷이 아니다. Maker와 PUBLISHED, worldId를 분리한다. buildId는 문의용 빌드 식별자다. 출시에 해당 빌드 ID 생성 절차를 적용한다.

수집 상태는 READY → COMPLETE 또는 LIMIT_REACHED이며, 실패한 읽기는 그 위치에서 정지한다. 소유자를 확인할 수 없는 저장소는 실패 행으로 기록하고 다음으로 넘어간다. COMPLETE는 **열거 종료**이고 계정 도메인 완전성은 각 export의 complete로 따로 확인한다. 복사 묶음은 38 KB를 넘긴 다음 응답에서 멈추며 60,000자 입력란 한도 안에 유지한다. 이미 복사한 묶음만 `copied`로 비운다. 창을 닫거나 다른 조회를 시작하면 클라이언트 자동 수집이 종료되므로 먼저 출력 자료를 저장한다. 서버 읽기 커서는 마지막 단계부터 30분 동안 유효하며 서버 종료 후 재사용하지 않는다. 복사한 조각은 HTML JSON 저장으로 보존·합칠 수 있다.

분석 화면은 로컬 분석 프로그램(`analytics.py serve`)이 127.0.0.1에서만 제공한다. 지표 계산의 권위는 Python과 SQLite(`analytics_metrics.py`)에 있고, 브라우저는 요청 결과 페이지·품질 표시·CSV/HTML 보고서 내보내기와 영구 자료 리텐션 표시만 담당한다. 외부 네트워크 접속·로그인·DB 쓰기·외부 스크립트 가져오기는 제공하지 않는다. 화면은 다음 지표 화면을 제공한다.

- 개요, 신규 여정, 리텐션, 행동 경로, 콘텐츠, 성장·에너지, 경제, 기술 품질, 버전 비교, 사용자·계정, 컬렉션, 데이터 관리.
- 각 화면은 "이 화면이 답하는 질문·읽는 법" → 품질 표시(한국어 설명 + 원래 코드) → 숫자 카드 → 그림(단계 막대·재방문 히트맵·던전 결과 비율·재화 획득/소모) → 상세 표(한국어 열 이름, 원래 필드명은 열 이름 툴팁) 순서다. 기록이 없는 화면은 필요한 게임 기록을 안내한다. 화면은 계산하지 않고 `analytics_metrics.py` 결과를 이름 붙이고 형식만 바꾼다. 행동 경로 그림은 서버 요청·재화·경험치·에너지처럼 플레이 사이사이 기록이 들어간 흐름을 빼고 그리며, 상세 표와 CSV에는 모두 남는다.
- "데모 보기"는 고정 시드 가상 플레이어 약 150명·28일의 합성 자료(`analytics_demo.py`)로 모든 화면을 채워 보여 주며 계속 `SYNTHETIC_TEST_ONLY`로 표시한다.
- 사용자·계정과 컬렉션 화면은 기존 계정 상세·컬렉션 조회를 이관한 읽기 전용 표·상세다. 조회 계약은 [개별 계정 조회](Account_Inspection.md)를 따른다.
- 영구 자료 리텐션은 확인된 관측 종료(`observationEndUtcMsExclusive`)와 근거(`coverageBasis` METADATA/OPERATOR_CONFIRMED/UNKNOWN)로 D1/D7 분모를 정하고, 근거가 없으면 0%가 아니라 미산정으로 표시한다.
- 새로 생성하는 계정의 `PlayerCore.createdAtUtcMs`와 성공한 게임 계정 로드 관측을 이용한 가입 코호트이며 기존 계정 가입일은 만들지 않는다.

미수집 계정·누락 시간의 결과를 추정하지 않는다. 최초 관측일은 가입일이 아니며 D1/D7 재관측은 전체 이용자 리텐션 지표가 아니다. 이상 탐지는 자동 제재 근거가 아니다. 편성 프리셋의 은퇴 대원 참조는 정상적으로 남을 수 있으므로 오류로 탐지하지 않는다. 파일당 50 MB, 가져온 표현의 누적 크기 100 MB, 계정 표 100개/페이지, 항목 추출 최대 30,000개 제한을 둔다. 더 큰 자료는 나누어 분석한다.

## 문의·사건·배포·이의 기록

Discord 알림 미수신은 문의 접수/외부 보관과 구분한다. `SupportDiscordStorageLogic.ReportDeliveryIssue`의 기존 건강 표본에서 `operation=SUPPORT_DISCORD`와 `resolution`을 확인하면 비밀 설정을 노출하지 않고 미설정·비활성·환경 불일치·HTTP 실패 등의 경계를 좁힐 수 있다. 문의/사건 참조 ID는 `relatedIncidentId`이며 최대 60초에 1건을 시도한다. 원본 문의의 저장 형식과 발송 영수증은 유지한다.

`opscase`는 기존 문의 원문을 덮어쓰지 않는 운영 사건 기록이다. `reference`에 문의 ID/업무 ID/배포 버전을 넣고 문의함의 조사 자료와 연결한다.

```text
opscase create INQUIRY inquiry-id "지급 문의 조사"
opscase create INCIDENT error-code "저장 오류 조사"
opscase create RELEASE build-id "배포 확인"
opscase create APPEAL case-id "제한 이의 검토"
opscase list
opscase read <caseId>
opscase update <caseId> <revision> severity HIGH
opscase update <caseId> <revision> note "확인한 사실과 다음 조치"
```

수정 가능 필드: status, severity, category, assignee, incidentId, affectedProfiles, evidence, resolution, prevention, note. 상태는 OPEN/INVESTIGATING/MITIGATED/RESOLVED/CLOSED이며 해결·종료 전 resolution이 필요하다. revision이 바뀌면 다시 읽고 검토한다. 최근 변경 이력 12건과 생략 수를 기록하며 전체 영구 대화 이력이 아니다. 상세 증거는 별도 내보내기 파일·기존 감사와 연결한다. 자동 사용자 답신은 발송하지 않는다.

## 보상 일괄 작업

기존 개인 우편 큐는 **MSW UserId**를 사용한다. `prepare-profiles`는 공식 UserService로 ProfileCode와 UserId의 일치를 확인한 뒤 미리보기를 만든다. 하나라도 식별할 수 없으면 전체 준비를 거절하며 임의 변환하지 않는다. 준비 단계에서는 우편을 넣지 않는다.

```text
opsbulk prepare <templateId> <caseId> <UserId1,UserId2>
opsbulk prepare-profiles <templateId> <caseId> <ProfileCode1,ProfileCode2>
opsbulk list [cursor]
opsbulk status <jobId>
opsbulk step <jobId> <revision>
opsbulk pause <jobId> <revision>
opsbulk resume <jobId> <revision>
opsbulk reconcile <jobId> <revision> <targetIndex>
opsbulk retry <jobId> <revision> <targetIndex>
```

대상 최대 20명, 한 step에 1명이다. 미리보기에 고정 대상·템플릿·deliveryId가 나온다. UNKNOWN 의도를 먼저 저장하고 `OperatorCompensationMailLogic.QueueFrozen`으로 고정된 본문·첨부·deliveryId를 전달한다. `OPERATOR_COMPENSATION_MAIL_ENABLED`를 확인하며 하위 개인 우편 큐의 중복 방지 계약을 공유한다. 동시 step은 CAS로 충돌 처리한다. QUEUED/COMPLETE는 큐 접수를 뜻하며 우편 수령 완료가 아니다. 기존 로그인·우편함·주기 갱신에서 배달하므로 즉시 화면 반영을 보장하지 않는다. 배달 전까지 템플릿 정의를 변경하지 않는다. 템플릿이 준비 시점과 달라지면 step을 거절한다.

UNKNOWN은 중단·불확실 결과다. reconcile은 현재 큐/보존 영수증에 동일 deliveryId가 있을 때만 해결한다. 기록이 없다는 이유로 재지급하지 않는다. retry는 명확히 큐 진입 전 실패한 FAILED_BEFORE_QUEUE에만 허용한다. 기록 보관 한도를 넘은 불확실 건은 문의 근거·게임 지급 기록과 함께 수동 조사한다. 중복 방지 영수증을 지우거나 다른 deliveryId로 우회 재시도하지 않는다.

## 게임 업무 제한·운영 역할

```text
opsrestrict <ProfileCode> read
opsrestrict <ProfileCode> MARKET 24 "case-id 확인된 사유"
opsrestrict <ProfileCode> MARKET 0 "case-id 해제 사유"
opsrole <친구 ProfileCode> SECURITY_ADMIN "공동 개발 관리자 지정"
opsrole <ProfileCode> READ "조회 담당자 지정"
opsrole <ProfileCode> SUPPORT "문의 담당자 지정"
opsrole <ProfileCode> OPERATIONS "라이브 운영 담당자 지정"
opsrole <ProfileCode> PLAYER_OPS "계정 조치 담당자 지정"
opsrole <ProfileCode> AUDITOR "운영 감사 담당자 지정"
opsrole <ProfileCode> SECURITY_REVOKE "보안 관리자 직위 해제"
opsrole <ProfileCode> REVOKE "담당 업무 전체 종료"
```

게임 제한은 MARKET/SHOP/EQUIPMENT의 지정된 **신규 업무**에만 적용하며 0시간은 해제, 최대 720시간이다. 증거·사유를 남기고 재확인한다. 다른 인스턴스 정책 캐시는 최대 30초 뒤 반영된다. 유료 지급·정산·우편 수령·복구는 제한 대상이 아니다. 로그인 금지·강제 퇴장·플랫폼 제재 기능이 아니다.

게시 환경에서 최초 제작자 ProfileCode `QlJpXE`가 운영 기능을 처음 요청하면 공유 `roster:v2` 명부가 자동 생성되고 해당 계정이 `SECURITY_ADMIN + OPERATIONS`가 된다. 이 값은 최초 생성에만 쓰인다. 명부가 존재하면 제작자도 저장된 역할만 따르며 `REVOKE` 뒤 자동 복구되거나 소스 폴백으로 권한을 얻지 않는다. 기존 v1 사용자별 명부는 해당 운영자가 로그인할 때 ProfileCode 기준 v2 항목으로 자동 이관한다.

첫 공동 `SECURITY_ADMIN`은 제작자가 위 명령을 한 번 실행하면 즉시 등록된다. 보안 관리자가 이미 두 명 이상인 상태에서 새 보안 관리자를 추가하면 첫 명령은 `ADMIN_APPROVAL_PENDING`을 반환하고, **7일 안에 다른 SECURITY_ADMIN이 같은 대상에 같은 명령을 실행**해야 등록된다. 활성 보안 관리자의 `SECURITY_REVOKE` 또는 전체 `REVOKE`도 첫 명령이 `ADMIN_REVOKE_APPROVAL_PENDING`을 반환하며 다른 보안 관리자의 같은 명령으로 확정한다. 따라서 탈취된 관리자 한 명만으로 다른 관리자를 제거하거나 새 관리자를 만들 수 없다. 같은 관리자가 반복해도 승인 수가 늘지 않으며, 첫 승인자가 그 전에 해임·만료되면 승인은 새 첫 요청으로 다시 시작한다. `SECURITY_REVOKE`는 보안 관리자 직위만 제거하고 기존 운영 역할은 유지한다. `REVOKE`는 모든 역할을 중지한다. 마지막 활성 SECURITY_ADMIN의 직위 해제·전체 해임은 `LAST_SECURITY_ADMIN`으로 거절된다.

READ는 기본 조회, SUPPORT는 문의 변경, OPERATIONS는 문의·우편·플래그·공지·이벤트·게임 업무 제한, PLAYER_OPS는 보상 우편·자산 회수, AUDITOR는 전체 감사·원본 계정 조회 권한이다. SECURITY_ADMIN은 이 권한과 역할 관리 권한을 모두 가진다. 계정 초기화 권한 `ACCOUNT_RESET`은 SECURITY_ADMIN에만 있고 다른 역할에는 위임하지 않는다. 일반 역할 지정은 한 명의 SECURITY_ADMIN으로 충분하며 대상의 기존 일반 역할을 새 역할로 교체한다. 오래되거나 실패한 명부 읽기로 권한을 인정하지 않는다. Maker의 개발 권한과 게시 권한은 다르다.

모든 명령은 기존 서버 허용 목록·권한·시도/결과 감사 경계를 통과한다. 감사 기록이 시작되지 않으면 명령을 실행하지 않는다. 변경 뒤에는 결과 코드와 현재 상태를 다시 조회해 확인한다. SECURITY_ADMIN 승격·해임의 두 번째 승인은 위 규칙대로 다른 관리자가 수행한다. 각 업무 자료에는 담당자·시각·사유/참조가 남는다. 감사 결과가 PENDING이면 실제 업무가 실패했다고 단정하거나 다시 지급하지 않는다.

`PLAYER_OPS`는 기본 조회 3개에 `GENERAL_MAIL_WRITE`, `ASSET_RECLAIM_CURRENCY`, `ASSET_RECLAIM_ITEM`, `OPERATOR_AUDIT_SELF_READ`를 추가한다. `AUDITOR`는 기본 조회 3개에 `OPERATOR_AUDIT_ALL_READ`, `ACCOUNT_RAW_READ`를 추가한다. `OPERATIONS`만으로 자산 회수·복원을 허용하지 않는다. 복원할 자산이 재화와 아이템을 함께 포함하면 두 자산 권한이 모두 필요하다.

모든 명령은 기존 서버 허용 목록·권한·시도/결과 감사 경계를 통과한다. 감사 기록이 시작되지 않으면 명령을 실행하지 않는다. 콘솔 변경 명령은 같은 내용을 두 번 실행해 확인한다. 각 업무 자료에는 담당자·시각·사유/참조가 남는다. 감사 결과가 PENDING이면 실제 업무가 실패했다고 단정하거나 다시 지급하지 않는다.

## 감시·비용·보존

`LiveOpsObservationLogic`은 서버 응답을 메모리에 집계하고 15분마다 별도 운영 저장소에 기록한다. 진단 응답마다 별도 DB 기록을 추가하지 않는다. 첫 일별 활동 표시와 업무 저장 동봉 이력은 아래 영구 수집 경로다. 성공한 기존 UoW의 Resources/Inventory 전후 순변화만 경제 자료에 넣는다. 모든 지급 사건/재화 이동을 빠짐없이 담는 회계 원장이 아니며 플랫폼 결제 승인·환불 상태를 증명하지 않는다. 지급 문의는 기존 `accountinspect <ProfileCode> <purchaseId>` 및 서버 증거 조회와 대조한다.

창당 64개 응답 그룹·200개 계정·최근 경제 상세 20건·경제 경로 64개를 제한하고 생략 수를 표시한다. 종료 직전 창·저장 실패 후 서버 종료 표본은 손실될 수 있다. 관측 실패로 게임 저장 성공 여부를 바꾸지 않는다. 보존 표본은 30일 뒤 숨기고 전용 namespace에서 5분당 최대 20건씩 정리하므로 물리 삭제는 지연될 수 있다. 계정 DB·문의·감사 자료를 이 정리 루틴에서 삭제하지 않는다.

응답 지연은 서버 승인 진입→응답 구간이며 네트워크 왕복 시간은 아니다. 측정하지 못한 요청은 지연 표본 수에 넣지 않는다. 오류 그룹별 영향 계정은 최대 10개, 성공 계정 로드 관측은 창당 200계정까지다. UoW 관측 ID는 업무 시작에서 발급해 성공 저장의 전후 값과 연결한다. 보존된 경제 상세는 조사 근거이며 모든 업무의 영구 원장으로 해석하지 않는다. 저장 비용 표는 같은 인스턴스/세대의 최신 누계만 사용하여 표본마다 누적값을 중복 합산하지 않는다.

운영 조회 자체의 인증/감사와 네이티브 페이지 읽기도 DB 비용을 쓴다. 화면의 기존 저장 계측은 계측된 호출 범위이며 MSW 청구 크레딧/전 호출 총계가 아니다. 크레딧 잔액·플랫폼 장애·과금 한도는 공식 운영 도구에서 확인한다. Discord 웹훅 수집기를 구현했으며 연결 설정 전에는 비활성이다. 콘솔/HTML 오류 집계와 별도로 저장 실패·실패율·지연·관측 손실 알림을 전송한다. INCIDENT에는 영향 대상·대응·해결을 기록한다.

운영 사건·일괄 작업·역할·제한은 별도 공용 운영 저장소에 기록된다. 사건/작업에는 자동 만료를 두지 않는다. 내보낸 계정 파일은 OS 접근 권한이 제한된 위치에 보관하고 필요가 끝나면 운영자가 삭제한다. 이 HTML은 파일 권한·디스크 암호화를 관리하지 않는다.

## 기존 기능 및 MSW 경계

저장 장애 사건(2026-10-12)은 `PersistenceIncidentLogic`이 기존 `DE_LIVEOPS_HEALTH` v1의 선택 `incidents` 목록으로 기록한다. 월드/환경과 사건 ID를 기준으로 작업·원시 오류 코드·READ/WRITE/TERMINAL 단계·CHECKING/RECOVERED/UNRESOLVED/TERMINAL 결과를 대조한다. 수집기에 우선 전송하며 실패하면 기존 `sample:` 보관 경로를 쓴다. 실패한 로그인도 서버가 확인한 ProfileCode로 기록한다. 2026-10-15부터 게임 로딩 화면과 무관하게 서버의 네트워크 끊김·WorldError 추방 이벤트도 CONNECTION 단계로 전송한다. buildId, bootstrapStage, accountKind(NEW/RETURNING/UNKNOWN), loadAttempt, loadComplete, requestReady, exceptionType/exceptionContext 및 relatedIncidentId로 실패 지점을 좁힌다. NEW는 게임 계정이 비어 있음을 확인한 결과이며 넥슨 계정의 가입 시각을 뜻하지 않는다. TERMINAL/UNRESOLVED는 진행 표본보다 우선하되 실패끼리는 접수 순서와 기존 재시도 대기를 지켜 전송하고, 화면 안내 예외는 기록을 취소하지 않는다. MSW가 서버 이벤트를 발생시키지 못한 런타임 이전 장애는 수집할 수 없다. 화면의 사건 ID는 상단 개발 콘솔을 열지 못하는 상황의 조회 단서이며 계정 복구 명령이나 백업 ID가 아니다. 전송 상한·데이터 보호·검증 범위는 [라이브 출시 보호 작업](Live_Release_Hardening.md)의 저장 장애 확인 절을 따른다.

공지·이벤트 일정·기능 차단/재개·공용 우편은 기존 운영 관리 탭과 명령을 그대로 사용한다. 공용 우편은 직접 작성(제목·본문·아이템 첨부)과 수신 대상(전체/기존/신규 계정)을 지원하며(직접 작성 내용은 운영 화면 폼으로만 보낸다. 콘솔 `mailglobal`은 템플릿·발송ID·수신 대상까지만 받으며, 콘솔 입력은 큰따옴표를 지우므로 본문 JSON을 전달할 수 없다), 발송 중인 캠페인은 `mailendnew`로 신규 지급만 종료하거나 회수로 미수령분까지 중단한다. 대상 제한·신규 지급 종료는 전 인스턴스가 새 버전일 때만 사용한다(구버전은 두 필드를 무시해 전체에 배달한다). 데이터 정의/상점 가격 변경과 호환 롤백은 기존 카탈로그·배포 절차를 따른다. RELEASE 사건에 버전·검증 결과·공지/복구 참조를 남긴다. 임의 원본 계정 JSON의 덮어쓰기(아래 계정 초기화의 정해진 기본값 덮어쓰기는 예외), 플랫폼 결제 승인/환불, MSW 계정 제재, 서버 수명·세션 잠금·장애 강제 인계는 구현하지 않았다. 저장 복구는 기존 실패 차단·원본 보관·검증된 게임 복구 경로를 유지한다.

## 회수 복원과 예약 처리 계약 (2026-09-29)

복원은 운영 화면의 원본 회수 작업 선택 → 복원 미리보기 → 사유 검토 → 확정 순서다. `OperatorOperationLogic.ReadRestoreReceipt`가 대상 계정의 확정 `RECLAIM` 영수증에서 실제 회수 자산을 읽는다. 미리보기 당시 INTENT의 자산 스냅샷으로 되돌리지 않는다. 영수증 종류·버전·대상 ProfileCode·원본 operationId·양의 정수 수량·자산별 한도를 확인하고, 미리보기와 실행 모두 자산별 권한을 검사한다. 저장 대기 뒤와 실제 변경 직전에도 권한을 재검사한다.

복원 원본의 BIND 생성과 재확인은 계정 작업 경계 안에서 직렬화한다. 이미 연결된 복원은 같은 operationId를 재사용한다. 대상의 RESTORE 영수증이 있으면 자산을 다시 지급하지 않고 `FinishRestore`로 결과 감사만 재확인하며, 대상이 오프라인이어도 완료 여부를 조회할 수 있다. BIND 이후 저장이 실패한 경우에는 확정 영수증을 확인한 뒤 같은 작업으로 재시도한다. 대기 중 다른 작업이 확정돼도 영수증을 다시 확인해 중복 지급을 막는다. 영수증 읽기 실패는 `OPERATION_OUTCOME_UNKNOWN`, 미존재는 `RESTORE_SOURCE_UNCOMMITTED`, 형식/대상 불일치는 `RECEIPT_INVALID`다. 장비는 잠금 해제로 복구하며 장착·탐험·자동 탐험·에너지·보상 상태는 복구하지 않는다. 이미 같은 장비가 있으면 전체 복원을 거부한다. 결과 감사가 늦어도 자산 저장이 완료됐다면 `COMMITTED / AUDIT_RESULT_PENDING`이며 재지급하지 않는다.

이벤트 목록은 조회 시점의 현재 UTC와 최신 카탈로그로 Preview/Active/Grace를 계산한다. 시작·종료 직전의 1초 주기 캐시를 응답 권위로 사용하지 않는다. 삭제·비활성 이벤트는 다음 상태 갱신에서 캐시에서도 제거된다. 겹치는 활성 이벤트는 각각 표시한다.

예약 공지는 시작 시각 이상·종료 시각 미만에서 1초 주기로 확인한다. 다른 이벤트나 다른 공지 수정으로 카탈로그 revision이 바뀌어도 **내용·일정이 같은 공지의 다음 반복 시각은 유지**한다. 해당 공지의 본문·시작/종료·간격·노출 시간·우선순위가 바뀌면 그 공지만 현재 시각/새 시작 시각부터 다시 예약한다. 삭제·비활성·종료 항목은 제외하고 `EnsureLoaded`가 실패하면 그 틱에는 발행하지 않는다. 정상 카탈로그를 이미 보유한 경우의 공유 저장소 재조회 실패는 기존 마지막 정상 카탈로그 유지 정책을 따른다.

동시에 기한이 된 공지는 기존 정책대로 높은 priority 1개만 출력하고, 같은 priority는 messageId 오름차순으로 선택한다. 선택되지 않은 공지도 다음 반복 시각으로 이동하므로 겹치는 공지의 전부 노출을 보장하지 않는다. 기능 정지 동안 놓친 공지를 몰아서 보내지 않는다. 반복 이력은 인스턴스 메모리에만 있으므로 월드 재시작 시 활성 공지가 다시 나올 수 있고, 늦게 접속한 유저에게 과거 공지를 소급 표시하지 않는다. 이 정책을 계정별 영구 1회 공지로 해석하지 않는다.

## 계정 초기화 (2026-10-03)

MARKET 범위를 선택하면 실행 직전 저장된 작업의 현재 권한을 확인하고 차감/ACK 대기 입찰부터 정산한다. 그 뒤 최종 백업과 계정 초기화·공유 시장 정리를 수행한다. `MARKET_RESET_RECONCILE_PENDING`은 초기화 전 보류이며, 입찰 결과를 확인하지 못한 상태에서 의도/영수증을 지워 진행하지 않는다. MARKET을 선택하지 않은 범위는 이 시장 정산 단계를 추가하지 않는다.

출시판 빈 시장 처리: `TransferMarketStorageLogic.LoadState`는 네이티브 읽기의 NotFound와 성공 코드 + 빈 값(nil/빈 문자열)을 `MARKET_STORAGE_MISSING`으로 통일한다. 초기화 백업은 시장을 생성하지 않고 `shared.marketMissing=true`로 기록한 뒤 수집기의 정확한 ACK를 요구한다. 읽기 오류·비어 있지 않은 손상 데이터는 그대로 백업/초기화를 중단한다. `RequireReset`과 영향 확인 후 권한 재검사는 `ResolveCapability`로 실제 권한 거절과 조회 실패를 구분한다. 조회 실패는 `OPERATOR_AUTH_UNAVAILABLE`로 안내하며 이전 역할 표시만으로 실행 권한을 인정하지 않는다.

검증: 호스트 회귀에서 빈 값·NotFound·읽기 실패·손상값·초기화 충돌과 실제 Backup 호출의 marketMissing 기록/ACK 불일치 차단을 확인했다. Maker 네이티브 미존재 키 조회는 `code=0, nil=true`, 현재 계정 RequireReset은 `ok=true, code=OK`였고 권한 조회 실패 안내 문구도 확인했다. 게시 환경에서 이 수정본으로 실제 초기화를 완료하는 검증은 별도다.

**서버 연결 설정:** 운영 관리 → 설정·도구 → 서버 연결 설정에서 SECURITY_ADMIN만 현재 환경의 Oracle 연결을 조회·검사·등록한다. `OperatorConnectionLogic`은 고정된 기존 HTTPS 원점에 수집용 토큰으로 읽기 검사를 한 뒤 `DE_LIVEOPS_TRANSPORT_PRIVATE_V1/config`를 저장하고 재조회한다. 연결 검사에는 계정 데이터나 초기화 요청을 보내지 않는다. MAKER/PUBLISHED는 서버가 자동 판별하며 등록은 환경별 한 번 필요하다. 입력 토큰은 전송·이탈 즉시 지우고 서버 반환값·감사에는 포함하지 않는다. 연결 검사와 초기화 백업의 영구 저장 ACK는 별개이며 초기화는 기존 ACK 조건을 유지한다. 인증 토큰 준비는 `CopyConnectionToken.cmd`, 조회 도구의 기본 환경은 PUBLISHED다. 문의 Discord 알림은 별도의 기존 설정을 사용한다.

2026-10-20 UI51 대기 소유권: 연결 STATUS와 콘솔의 권한·자동완성 조회는 `OperatorReadWaitLogic`에서 현재 방문/native 사용자에만 적용하고 2초 지연 표시·10초 종료를 사용한다. 연결 SAVE/CHECK와 콘솔 명령은 `OperatorCommandWaitLogic`이 원래 요청 ID만 보존하며 토큰·명령 본문을 복구 상태에 넣지 않는다. 화면 닫기/재방문/표시 시간 초과는 원요청을 삭제하거나 다시 전송하지 않는다. 선택적 자동 확인은 원 operation+ID의 서버 메모리 metadata 조회 최대2회이며 정상 추가 조회0, 장애 추가 DataStorage0이다. 첫 확인 응답이 유실돼도 그 표시 조회의10초 만료 뒤 남은 예산만 사용한다. `CONNECTION_SAVE_UNCONFIRMED`/`CONNECTION_FAILED`, 알 수 없는 실패와 `ok=true`인 UNKNOWN 상태도 확정으로 바꾸지 않는다. 연결의 확정 metadata는 전체 요청 context 종료·UoW 확정 후의 `CONNECTION_SAVED`/`CONNECTION_VERIFIED`만 허용한다. 콘솔 metadata는 명령 접수 결과만 확인하며 보고서·지급 효과·다음 내보내기 페이지를 재구성하지 않고 자동 수집을 정지 상태로 유지한다. 늦은 응답은 새 방문의 권한이나 메시지를 덮지 않는다. native 종료에서만 observer를 폐기한다. 기존 Maker 전용 콘솔 서버 권한·감사는 유지한다. 지연 문구2개(`connection.timeout`, `command.result_timeout`)는 수동 재실행을 요구하지 않는다. 호스트 경계 검증이며 Maker/C 통합 검증은 별도다.

비공개 출시 테스터를 업데이트 뒤 튜토리얼부터 다시 진행시키려고 만든 기능이며 정식 출시 뒤에도 유지한다. 운영 관리 → 설정·도구 → **계정 초기화** 화면에서 실행한다. 권한은 `ACCOUNT_RESET`(SECURITY_ADMIN 전용), 기능 플래그는 `OPERATOR_ACCOUNT_RESET_ENABLED`(기본 켜짐)다. 게임 데이터와 플래그만 초기화하며 운영자 명부(`roster:v2`)의 역할·권한, 계정 세션·소유권(MSW 영역), 결제 영수증(`PaidCrystalV1:*`)은 건드리지 않는다.

순서: 대상 ProfileCode·사유(필수)·문의 번호(선택)·**초기화 영역 체크** → `서버에서 영향 확인`(서버가 영역별 현재 값을 읽어 보여 줌, 아무것도 쓰지 않음) → 확인 칸에 **대상 ProfileCode를 다시 입력** → `백업 후 초기화`. 입력이 바뀌면 검토가 무효가 된다. 결제 자산이 걸리거나 전체 초기화이면 위험 확인 버튼을 추가로 눌러야 한다. 같은 대상에 대기 중인 초기화가 있으면 새 검토를 거절(`RESET_ALREADY_PENDING`)하고 기존 작업의 상태 확인·취소를 안내한다.

입력 오류는 대상 코드 누락·형식(영문/숫자/밑줄/하이픈, 64자 이내), 영역 미선택, 사유 누락·길이 부족을 구분해 안내한다. 사유는 문장으로 입력한다(예: 테스트 계정 정리). 서버의 기존 정제 후4~180바이트 규칙을 UI에서도 검사해 `1`·`11` 같은 짧은 사유를 보내지 않으며, 안내에는 한글만 쓰면 최소2자·영문/숫자만 쓰면 최소4자 기준을 표시한다(정책에서 계산). 서버의 짧은 사유 결과는 `RESET_REASON_TOO_SHORT`다. 구버전 서버의 `ARGUMENT_INVALID`도 입력 원인을 찾으면 해당 항목을 안내하고, 입력이 유효하면 서버 요청 검증 실패를 안내한다. 영향 확인은 선택 영역에 필요한13개 논리 도메인을 초기화 전용 허용 목록으로 읽고, 일반 계정 조회의8개 범위를 확대하지 않는다. 검토의 짧은 카운트다운은 2초까지 표시하고 이후 비차단 안내로 바꾼다. 10초에는 표시 대기와 입력 잠금을 끝내며, 새 검토는 운영자의 명시적 요청으로만 시작한다. 늦은 이전 응답은 승인을 만들지 않는다. 검토 예외는 `RESET_PREVIEW_FAILED`로 응답한다. 새 검토는 새 clientActionId를 만들지만 이미 제출한 초기화는 원 ID·서버 검토의 operationId를 유지하며 자동 재전송하지 않는다. 이 검토 단계에서는 초기화·백업·공유 기록 변경을 실행하지 않는다.

2026-10-07 당시 검증 범위(대기 수치는 현재 위 계약으로 대체): 호스트의 실제 메서드 회귀에서 항목별 입력 안내·정책별 최소 글자 수·60→59→40초 카운트다운·초가 바뀔 때만 갱신·60초 타임아웃·빠른 성공/실패·늦은 응답·전송 예외/읽기 예외·권한 및 확정 재시도·퇴장 경계 검사를 통과했다. 기존 레거시13개 개별 키와 현재10개 물리 루트 번들의 대표 계정 사본에서 대원·진행 기록·전체 영역을 검토하고 모든 원본 바이트 불변을 확인했다. 저장 형식·키·초기화 적용 경계 변경은 없다. 실제 운영 계정 초기화나 라이브 DB 변경은 수행하지 않았다. 후속 입력 안내·카운트다운 수정은 사용자 요청에 따라 Maker 검증을 실행하지 않았으며 최종 빌드·네이티브 화면·게시 환경 왕복은 미확인이다. 추가/변경 로케일7키의6개 언어·표시 인자·키 계약은 통과했으나 전체 로케일 분할 검사는 변경하지 않은 HEAD의 LocaleAdventureData/LocaleHeadquartersData 정렬 오류2건 때문에 통과로 보고하지 않는다.

현재 원요청 실패가 명시적인 `NOT_STARTED` 증거를 주지 않으면 동일 초기화 의도는 미확정으로 남고 새 검토/변경 제출을 제한한다. 저장 job도 없고 메모리 증거도 유실된 경우 조회 부재만으로 이를 해제하지 않는다. 화면 이동·게임의 독립 기능은 이용할 수 있다. 호스트 회귀는 서버 Preview가 `operationId`를 발급해도 저장 job을 만들지 않음을 확인했으므로, 원 검토 ID와 일치하는 저장 job의 관측은 접수 증거로만 사용한다.

대상·사유 입력은 상단 분류 메뉴 아래에, 코드 재입력은 하단 확인 영역에 배치한다. `백업 후 초기화`·`진행 상태 확인`·`실행 전 취소`는 처음부터 표시하며 선행 단계가 끝나기 전에는 회색 비활성 상태다. 서버 검토 전 위험 확인 영역에는 `먼저 서버에서 영향을 확인하세요`를 표시하고, 검토가 성공한 뒤에만 실제 위험 확인 필요 여부를 표시한다. 영역 선택 버튼은 전용 9분할 스킨을 유지하며 선택 색과 체크 문구를 바꾼다.

| 영역 | 초기화 내용 | 함께 초기화 |
|---|---|---|
| 튜토리얼 | 튜토리얼 단계·본 카드·인트로 다시 표시. 재화·장비를 같이 초기화하지 않으면 튜토리얼 완료 보상은 다시 주지 않음 | |
| 원정대 정보 | 원정대 이름·문장·원정대 레벨 | |
| 대원 목록 | 보유 대원·편성(시작 대원으로), 대원 장착 해제·시작 장비 재지급 | 진행 탐험, 시설·교관 |
| 장비·아이템 | 장비·소모품(시작 장비로) | 진행 탐험 |
| 재화 | 메소·차원결정(유료 분 포함)·기타 재화·에너지·천장 | |
| 결제 혜택 | 초회 결제 혜택을 다시 받을 수 있게 `benefitEpoch`+1. 영수증·누적 결제는 보존 | |
| 시설·교관 | 시설 레벨·교관·은퇴 기여 | |
| 진행 탐험 | 진행 중 탐험·대기 작업·자동 탐험 결과, 대원 출전 잠금 해제 | |
| 기록·업적 | 탐험 기록·퀘스트·업적·게임 사실 발송함(지급 영수증은 보존). 기록·업적·재화·장비·아이템을 모두 초기화할 때만 Resources의 첫 탐험 업적 수령 기록(`rewardClaims.FIRST_NORMAL_ESCAPE`·`firstNormalEscapeSkillId`)과 자격(`objectiveEligibility.FIRST_NORMAL_ESCAPE`)도 지워 다시 받을 수 있게 한다(2026-10-10, 이전에는 자산이 지워져도 수령 완료로 표시됨) | |
| 우편 | 우편함 + 공유 발송 대기 큐 삭제(전체 우편 배달·수령 영수증은 보존해 재배달 방지) | |
| 리그 | 리그 시즌 기록, 다이아 리그 공개 명단에서 비활성화 | |
| 이적시장 | 대상의 등록 매물 삭제(다른 입찰자는 환불), 대상의 입찰 무효(재화를 초기화하지 않으면 대상에게 환불), 시장 우편·(재화/대원 초기화 시) 환불·수령 대기 삭제 | |

모든 초기화는 `PlayerCore.resetEpoch`를 1 올린다. 그 전에 계획된 회수·예약 작업은 epoch 불일치로 `REVIEW_REQUIRED`가 되어 실행되지 않는다. 중복 지급 방지 영수증(Resources·Inventory·PendingJobs `appliedOps`, 우편 delivered/claimed, Outbox receipt)은 영역과 무관하게 보존한다. 키를 지우지 않고 기본값으로 **덮어쓴다**(키 삭제는 로그인 시 레거시 저장 복원·도메인 누락 차단을 일으킨다).

적용 시점: 확정은 BACKUP_PENDING 작업을 기록하고 대상 서버에서 백업을 준비한다. 접속 중인 대상은 같은 계정 업무 경계에서 초기화 저장까지 수행한 뒤 연결을 종료한다. 접속하지 않은 대상은 다음 로그인에서 **로드·마이그레이션 직후, 요청 수락(`RequestReady`) 전에** 로그인 훅(`OPERATOR_ACCOUNT_RESET`, 우선순위 10)이 실행한다. 접속 중인 대상은 OperatorAccountResetPreparationLogic이 기존 RunAccountOperation으로 게임 요청과 진행 중 저장을 직렬화하고 미저장 변경을 확정한 뒤 백업한다. 정확한 backupId ACK와 작업의 preDisconnectBackup 저장 확인 후 성공 안내를 보내고 1.5초 동안 작업 경계를 유지한다. 작업 취소 여부를 다시 읽고 Execute로 최종 백업·UoW/영수증 저장을 수행한다. 계정 적용이 확인되면 경계를 해제하고 양보 없이 KickUser를 호출하며 UserLeaveEvent는 이 작업이나 완료된 초기화의 로그인 준비를 기다리지 않는다. 백업 실패에는 연결을 끊지 않으며 BACKUP_FAILED를 표시한다. Maker는 초기화 저장 뒤 연결을 끊지 않으므로(`RELOGIN_REQUIRED`) 새 상태로 화면을 시작하려면 플레이를 다시 시작해야 한다. 인스턴스 시작 직후라 운영 플래그 첫 검증이 끝나지 않았으면 훅이 그 읽기를 최대 15초 기다린 뒤 판정한다. 기능이 꺼져 있으면 새 초기화 실행은 보류하지만 이미 계정 영수증이 확정된 공유 정리는 재개한다. 작업 inbox·본문을 읽지 못하거나 확정된 공유 정리가 미완료이면 로그인 요청 준비를 열지 않는다. 다른 인스턴스에 있는 대상은 `LiveOpsRevisionChangedEvent` 힌트로 같은 처리를 한다. 이 연결 끊기는 초기화 적용 전용이며 일반 제재 기능이 아니다.

백업: 적용 직전 13개 도메인 원본과 선택 영역에서 삭제될 공유 행(시장 매물·환불·수령·시장 우편, 개인 우편 큐, Diamond 공개 명부)을 개인 수집기(`DE_LIVEOPS_TRANSPORT_PRIVATE_V1`)에 `DE_ACCOUNT_RESET_BACKUP`(식별자 `backupId`)으로 보낸다. 수집기 응답(ackId)이 확인되지 않으면 적용하지 않는다. 새 작업은 BACKUP_FAILED로 중단하고 진행 상태 확인으로 같은 작업의 백업을 재시도하거나 실행 전 취소할 수 있다. 이전 버전 작업의 WAITING_TARGET 재개는 호환 유지한다. 오프라인 대상은 BACKUP_PENDING을 유지하고 다음 로그인에서 백업 후 적용한다. 접속 종료 전 백업과 별개로 게임 업무 경계 안의 실제 초기화 직전 최신 데이터도 백업하여 원본 보존을 유지한다. Maker와 게시 환경 모두 수집기 연결의 확정 비활성/부재는 `BACKUP_TRANSPORT_DISABLED`, 설정 읽기·파싱·검증 실패는 `BACKUP_TRANSPORT_UNAVAILABLE`로 검토를 거절한다. 후자는 기존 자료 보존과 잠시 후 재검토 안내이며 꺼진 연결로 표시하지 않는다. 내부 TRANSPORT_CONFIG_UNAVAILABLE는 정상 설정 바이트를 보관해도 stale enabled=true를 반환하지 않는다. 정상 설정의300초 캐시·동시 읽기 합치기·무효화 세대 검사는 유지하며 매 중요 작업에 별도 설정 읽기를 강제하지 않는다. 비밀 URL/토큰은 공개하지 않고 정확한 backupId ACK·작업 권한·UoW/영수증은 그대로 요구한다. 계정 저장 전에 공유 정리 식별자와 백업 식별자를 작업에 먼저 저장하고, 계정 영수증에도 재개 정보를 남긴다. 공유 데이터 정리 때는 최신 행을 다시 읽고 해당 행의 추가 백업 응답을 확인한 뒤 저장하며, 충돌하면 재조회와 백업을 반복한다. 감사 기록 뒤 완료 전에도 선택 공유 저장소를 새로 읽어 삭제 대상이 남았는지 검사하고, 잔여 행이나 읽기 실패는 `SHARED_CLEANUP_PENDING`으로 남긴다. 이 마지막 검증 읽기가 각 공유 저장소의 정리 기준 시점이며, 그 이후 다른 독립 생산자가 만든 행까지 단일 분산 트랜잭션으로 묶지는 않는다. 계정 영수증 저장 뒤 공유 정리나 작업 완료 기록이 실패하면 완료로 보고하지 않고 재접속 때 이어서 처리한다. 복원 기능은 없으며 백업은 수동 조사용이다.

상태: `BACKUP_PENDING` → 접속 중 대상 백업 확인 → `WAITING_TARGET`(사전 백업 확인) → `EXECUTION_RESERVED` → 계정 저장(UoW, 대상 `opsreceipt:v1:<opId>:RESET` 영수증과 같은 트랜잭션) → 공유 데이터 정리 → `COMPLETED`. 작업 본문 저장 후 inbox 연결이 실패하면 동일 `clientActionId` 재요청이 기존 작업 ID의 inbox 연결만 멱등 복구하며 새 초기화 작업을 만들지 않는다. 공유 정리가 실패하면 `SHARED_CLEANUP_PENDING`, 결과 감사만 남으면 `EFFECT_COMMITTED_AUDIT_PENDING`이며 `진행 상태 확인`이나 다음 로그인에서 영수증을 근거로 이어서 처리한다(계정 초기화를 다시 실행하지 않음). 취소는 실행 전(`BACKUP_PENDING`/`BACKUP_FAILED`/구형 `READY`/`WAITING_TARGET`)에만 된다. 다른 인스턴스의 진행 안내는 OPERATOR_RESET_PROGRESS 힌트 수신 후 저장된 작업과 실행 운영자 ID를 확인해 전달하며 초기화·종료 권한으로 사용하지 않는다. 백업 포함 UI 표시는 2초에 비차단 안내, 10초에 대기 종료로 바뀐다. 초기화·재개·취소의 미확정 요청은 원 ID를 보존하고 자동 재실행하지 않는다. 장애 시 최대 2회의 기존 `GetOperatorOperation` 읽기로 원 작업 ID·대상·RESET_ACCOUNT 종류를 대조한다. 작업 접수(BACKUP_PENDING 등)는 초기화 완료가 아니고, 재개/취소는 정확한 종결 상태가 확인되어야 해당 요청을 정리한다. 구형 검토의 operationId 누락은 원요청 메모리 metadata만 조회하며 부재를 미실행으로 추정하지 않는다. 대상 계정의 RESET 표시도 2초 비차단·10초 종료이며 같은 작업의 늦은 진행 통지로 다시 차단하지 않는다. 서버 fence·백업·계정 초기화·승인된 접속 종료·공유 정리·영수증 로직은 그대로다. 정상 추가 I/O와 추가 Set은 0, 실패 시 작업 본문 조회는 최대 2 Get이고 현행 30,000 B 쓰기 상한에서 최대 16 Get 크레딧에 기존 권한 조회 비용을 더한다(캐시 적중 시 감소). 호스트 UI·사본 검증과 Maker/게시 실측은 구분하며 이번 변경의 Maker 검증은 미실행이다.

온라인 준비 실패는 BACKUP_FAILED 저장을 확인한 뒤 중단으로 표시한다. 중단 상태 쓰기/조회까지 불확실하면 PREPARATION_UNKNOWN으로 안내하고 연결을 유지한다. 백업 구간에는 기존 계정 작업 직렬화 외에 대상 PlayerRunStateComponent의 프레임 시계도 임시 중지하며 성공·실패 후 메모리 표시를 해제한다. 서버 세션 소유권이나 영구 잠금을 추가하지 않는다.

다루지 않는 것: 챔피언스 등록·동맹 소속, 공개 탐험 스냅샷(TTL 만료), 보조 키(체크포인트·자동 탐험 스냅샷·초안·리플레이)는 초기화하지 않는다. 남은 보조 키는 새 진행과 연결되지 않는다.

## 검증 범위

2026-10-02 첨부 운영자 작업 목록을 기준으로 기존 기능을 점검했다. 운영 조회 응답 유실의 30초 대기 해제·수동 재조회와 화면 이탈 후 감사 상세 응답 차단을 보완했다. 보상·회수·복원 등 변경 명령은 자동 재전송하지 않는다. 호스트 회귀 결과와 실제 Maker·게시 계정 검증의 남은 항목은 [점검 기록](../../Archive/Operations/20261008/Reviews/2026-10-02/Operations_Admin_Worklist_Audit.md)을 따른다.

2026-09-29 운영 관리 QA의 로컬 실행·수정 결과와 Maker 미검증 항목은 [운영 관리 검증 계획](../../Archive/Operator_Management_QA_Plan_20260929.md)에 기록한다. 아래 과거 검증 범위를 이번 실기 결과로 간주하지 않는다.

호스트: `tools/msw/tests/storage/liveops_expansion_regression.py`, `operator_account_inspection_regression.py`, `live_release_safety_regression.py`, `tools/msw/liveops/analysis.test.cjs`. 브라우저: `tools/msw/liveops/browser_test.cjs` (외부 임시 Playwright 설치 + 로컬 Edge 사용).

Maker에서는 실제 계정 목록·13도메인 상세 내보내기와 Navigate 이후 콘솔 결과를 확인한다. 런타임에서 발견한 빈 테이블 JSON 직렬화 실패는 기존 `CopyJsonSafe` 계약으로 수정하고 다시 검증한다. 게시 환경의 권한 명부·다중 인스턴스 전파·실제 결제·모바일 복사는 이 Maker 검증으로 대체하지 않는다. 최종 실행 결과는 [작업 기록](../../Archive/Operations/20261008/LiveOps_Expansion_Plan.md)에 남긴다.

## 자동 보관·영구 분석·Discord

`accounts archive <상한:1..1000> [scanId]`는 외부 수집기에 계정·거래 이력·활동일을 자동 보관한다. 라이브에서는 콘솔 대신 운영 화면 도구의 [전체 계정 내보내기](폼 `accountarchive` start/status/more/skip)로 같은 작업을 시작·확인·연장·건너뛴다. 같은 운영자의 보관이 진행 중(READY)이면 재시작하지 않고 `AUTOMATIC_ARCHIVE_ACTIVE`를, scanId 없는 새 시작에 멈춤(PAUSED)·상한 도달(LIMIT_REACHED) 작업이 남아 있으면 `ARCHIVE_UNFINISHED`를 report와 함께 돌려준다. READY라도 `lastFailure`가 있고 마지막 진행 뒤 `OPS_ARCHIVE_INTERVAL_SECONDS`×2가 지나면 report에 `stalled=true`를 싣고 같은 scanId 재시작만 허용한다(새 scanId·scanId 없는 시작은 계속 `AUTOMATIC_ARCHIVE_ACTIVE`). 같은 scanId 재시작은 이전 상한(scan-more로 늘린 값)을 유지하고, 보관 문서는 단건 내보내기(`exportRaw`)와 분리된 `archiveRaw` 버퍼를 쓴다. 수집기의 확정 비활성/부재는 TRANSPORT_DISABLED, 설정 읽기·파싱·검증 실패는 TRANSPORT_CONFIG_UNAVAILABLE다. 같은 scanId 재실행은 보관된 checkpoint로 상세 재읽기를 생략한다. `scan-status`, `scan-more`, `scan-skip`, `cancel`의 명시적 진행/실패 표시를 유지한다. 전체 목록 완료와 모든 계정 읽기 성공은 다르다.

수집기가 활성화되어 있으면 접속 중인 계정의 스냅샷은 운영자 명령 없이도 모인다. 5분 보관 워커가 접속자를 한 명씩 돌며 거래·활동 보관 뒤에 UTC 하루 한 번 저장본 스냅샷(`trigger=AUTO_DAILY`)을 보낸다. 따라서 `StartAnalytics.cmd`의 다운로드에 플레이한 계정의 대원·장비·탐험 기록이 들어간다. 접속하지 않은 계정은 여전히 `accounts archive`로 훑는다. 분석기의 사용자·계정 화면은 스냅샷 목록과 별도로 사건·재화 일지·활동일·스냅샷 중 하나라도 있는 모든 계정을 최근 활동 순으로 보여 주며, 개요에는 관측된 계정 수가 나온다. 이벤트 수집(`ANALYTICS_CAPTURE_ENABLED`)은 기본값이 켜짐이다.

`opsbulk run <jobId> <revision>`을 확인 실행하면 고정 대상 작업을 60초 간격 한 단계씩 자동 진행한다. 재시작 시 저장된 automatic 작업을 다시 찾고 매 단계 최신 권한과 감사를 확인한다. pause/resume, UNKNOWN 증거 대조, 템플릿 변경 거절, 명확한 사전 실패만 retry하는 경계를 유지한다. 증거 없는 UNKNOWN은 작업을 PAUSED로 남겨 반복 지급을 막는다. QUEUED는 수령 완료를 뜻하지 않는다.

영구 opsjournal은 기존 원자 저장과 함께 남기는 거래별 순증감 이력이며 표본 20건 제한과 별개다. 활동일은 opsactivity로 별도 보존한다. HTML의 영구 기록 영역에서 재화/활동/가입 코호트를 조회·CSV로 내보낸다. 30일 진단 표본과 이 영구 자료를 합산하지 않는다. 추가 크레딧·외부 보관 ACK 후 정리·Discord 비밀 설정·분할 파일 내보내기·웹훅 오류 재개는 [수집기 사용법](../../tools/msw/liveops/README.md)을 따른다.


### 문의 Discord 직접 전송 (2026-09-21)

`SupportDiscordStorageLogic`은 문의 저장 후 MSW 서버의 공식 HttpService에서 Discord로 직접 전송한다. 로컬 수집기·Cloudflare·상시 PC 실행은 이 알림에 필요하지 않다. 웹훅은 서버 전용 GlobalDataStorage `DE_SUPPORT_DISCORD_PRIVATE_V1`의 `config`에 `{enabled:true,worldId:실제월드ID,allowMaker:false,webhook:알림채널비밀URL}`로 등록한다. Maker와 게시 저장소는 별개이며 설정을 따로 등록한다. 코드·클라이언트·로그에 URL을 넣지 않는다. 신규 통합 기록 내보내기는 LiveOps HTTPS 설정의 Oracle 수집 경로를 사용하며 `exportWebhook`은 사용하지 않는다.

운영 설정은 운영자 메뉴 → 설정·도구 → 서버 연결 설정의 로그 수집기/Discord 알림 탭으로 각각 등록한다. Discord 웹훅은 마스킹 입력·서버 SECURITY_ADMIN 재검사·공식 URL GET 검증 뒤 기존 private config에 저장하고 재조회한다. 저장된 주소를 클라이언트에 반환하지 않으며, GET 유효성 확인과 문의의 실제 Discord 도착은 별도로 검증한다. 환경은 서버가 결정하고 기존 문의 발송 상태·설정 확장 필드를 보존한다.

2026-10-15 접속 장애 알림: `PersistenceIncidentLogic.Record`가 문의 전송자에 `QueueIncident`로 제한된 진단 요약을 전달한다. 네이티브 네트워크 끊김·WorldError 추방 및 계정 로드 실패의 TERMINAL이 대상이며 정상 UserLeaveEvent와 일반 운영 추방은 대상이 아니다. 2026-10-21부터 퇴장 저장 실패(`FlushOnLeave`의 드레인 시간 초과·종결 펜스/포기 실패·저장 실패·미확정 도메인 보존, 단계 `LEAVE`)도 매번 직접 알림하며 수집기에는 `PERSIST.INCIDENT.LEAVE`/`WRITE_UNCERTAIN`으로 기록한다. 로그인이 보호 모드(`EnterProtectedShell`, 단계 `LOAD`·결과 `READ_ONLY`)로 끝나도 매번 직접 알림한다(저장 크레딧 소진 1000005는 별도 크레딧 알림이 있어 제외). 플레이 중 저장 확인 실패는 읽기 전용 보호로 끝나며 직접 알림이 아니라 수집기 첫 발생 알림으로 확인한다. 문의를 작성하지 못하는 초기 로딩 장애도 서버가 관찰하면 같은 `config.webhook`에 알린다. 프로필 코드·전체 오류 번호·UTC 시각·빌드·단계·준비 상태·예외 종류/발생 지점만 투영하며 계정 본문·예외 원문·비밀 설정은 보내지 않는다.

접속 장애 알림은 인스턴스 메모리에 최대 100건을 대기시키고 기존 문의와 번갈아 10초당 최대 한 건을 처리한다(현행 DISCORD 정책). 쉬고 있던 전송자는 첫 장애 발생 후 다음 프레임에 재개하되, 직전 HTTP 요청과의 10초 간격 및 retry_after는 지킨다. 같은 오류/관련 오류 번호와 같은 프로필에서 10초 이내 이어지는 종료 이벤트는 합친다. 실패는 60초부터 늘려 최대 6회 재시도하며 응답의 retry_after는 같은 웹훅의 문의에도 적용한다. 문의 재발견 실패나 수집기 ACK/대기열 용량은 접속 장애 알림을 취소하지 않는다. 알림 자체는 인스턴스 수명 내 최선 노력 전송이며 종료 후 재발견하지 않는다. 기존 health 사건 수집·보관은 독립적으로 계속된다. 작업·맵 이름의 100바이트 축약은 UTF-8 문자 경계를 보존한다. 수집기 예외와 보관 실패로 3회 시도를 모두 소진하면 원문 예외 대신 사건 ID가 있는 INCIDENT_DELIVERY_FAILED를 남긴다. 플랫폼이 게임 서버 이벤트를 발생시키기 전의 장애나 서버 프로세스 종료까지 전송을 보장하지 않는다. Discord 설정 조회의 일시 실패·예외·stale 응답은 비활성 설정과 구분한다. 현재 정책상 10초부터 재확인 간격을 늘려 최대 300초까지 기다리고, 1000005 크레딧 부족은 최소 60초 대기한다. 조회 실패 중에는 이전 웹훅을 사용하지 않으며 유효한 설정을 다시 읽으면 지연을 초기화한다. 확정된 설정 부재·비활성·환경 불일치는 기존 300초 캐시를 유지한다. 기존 문의 저장 형식·안내 버전 5/6/7·CAS 배송 상태와 유저 저장 데이터는 변경하지 않는다. 종료된 실행의 설정 읽기·문의 재탐색·페이지 이동·발송 전 저장 응답은 다음 실행의 캐시/대기열을 바꾸거나 새 HTTP 전송을 시작하지 않는다. 이미 시작된 HTTP 전송의 결과는 원래 문의의 CAS 배송 상태로만 확인한다. 플레이 중 저장 확인 실패도 TERMINAL이므로 안내는 로딩에 한정하지 않는 “계정 데이터 확인 실패”로 표시한다.

새 문의는 안내 버전 7 통합 동의를 요구하고 같은 저장본에 `discord` 상태를 PENDING으로 기록한다. 기존 버전 5·6의 미완료 알림은 계속 재시도하고, 그보다 오래된 안내의 문의는 자동 소급 전송하지 않는다. 10초 주기로 최대 한 건을 처리한다. 메모리 힌트 큐가 비면 운영자 문의함 목록 커서와 분리된 서버 자체 페이지 스캔으로 문의 저장소를 나눠 읽어, SENT/BLOCKED가 아니고 재시도 대기(`nextAttemptAtUtcMs`)에도 걸리지 않은 미발송 문의를 재시작 후 재발견한다. 한 번 전체를 순회하면 5분 뒤 다음 순회를 시작하며, 페이지 읽기 실패는 순회 완료로 처리하지 않고 다음 기회에 다시 시도한다. 비활성/미설정이면 저장된 문의는 그대로 남는다. CAS는 문의 알림에만 적용하고 계정 세션 소유권과 무관하다. PENDING/RETRY → SENDING → SENT이며 일시 실패는 60초부터 지연을 늘려 최대 6회 시도한다. 중단된 SENDING도 120초 후 재시도 대상이다. 한도 초과·확인 가능한 영구 오류는 BLOCKED로 남겨 운영자가 조사한다. 활성 월드 인스턴스가 없으면 실행도 멈추며 다음 인스턴스에서 다시 발견한다. Discord 수신 후 ACK/상태 저장 유실 시 중복 가능성은 있어 문의 번호로 대조한다.

문의 알림 메시지에는 문의 번호·계정 코드·분류·본문·실행 환경만 포함하며 진단 로그는 포함하지 않는다. 첨부에 동의한 noticeVersion=7 저장 문의의 통합 기록은 `SupportInquiryArchiveStorageLogic`이 접수 당시 자료만 고정한 format1 본문으로 LiveOps HTTPS 수집기에 자동 보관한다. 기존 v7 inline/blob 저장본도 같은 조건으로 재발견하며 v5/v6는 자동 보관 동의로 추정하지 않고 원본 읽기·수동 내보내기를 유지한다. 운영자의 명시적 수동 내보내기도 계속 제공한다. Discord 알림에 전체 계정 DB·서버 근거 원문·비밀 설정은 보내지 않는다. 멘션은 비활성이다. 전체 근거는 기존 운영 문의함에서 읽는다.

건강한 설정의 새 접수 힌트는 다음 갱신 틱에 우선 처리한다. 전송은 한 건씩, 최초 2건의 여유 후 5초당 한 번 시작하며 별도 재탐색은 초기 1초·이후 60초 주기로 최대 50개 헤더와 네이티브 목록/페이지 한 단계만 읽는다. 전체 순회 완료 뒤에는 300초 쉰다. 비활성 설정은 60초, 일시 조회 불가는 최소 5초 후 확인하고, HTTP 실패는 60초~1시간 재시도·중단된 SENDING은 120초 후 복구한다. 중복 접수 확인은 기존 재시도 시각을 앞당기지 않는다. 네이티브 HTTP 공유 크레딧·대기·30초 시간 초과가 적용되므로 항상 즉시 완료한다고 보장하지 않는다. 원본 접수의 30일 보존과 게임 저장 안전성은 유지한다. 자동 archive.state=STORED는 외부 보관 ACK이며 운영 문의함의 수동 STORED는 단기 링크 준비까지 포함한다. 링크와 PC 저장은 별개이고 자동 자료도 일괄 다운로드할 수 있다. 수동 작업의 일시 설정 불가는 번호·본문을 보존하고 실제 보관 원점이 바뀌면 이전 ACK로 새 원점 링크를 발급하지 않는다. 현재 host/서버·기존 문의 native 확인 성공과 실제 동시 게임 진행 BLOCKED_EXTERNAL 범위는 [문의 운영 문서](Support_Inquiries.md)를 따른다. MSW 문의는 30일 보관하며, 큰 문의의 원문은 분할 저장하고 발송 상태는 18,000바이트 이하 헤더에 보관한다. Discord 사본의 삭제는 운영자 책임이며 MSW 만료 삭제와 연동되지 않는다.

수신 확인에는 `wait=true`의 메시지 ID를 사용한다. 네이티브 API가 HTTP 상태/헤더를 직접 제공하지 않으므로 모든 4xx/429 구분을 보장하지 않는다. JSON 응답으로 제공된 retry_after는 반영한다. Maker의 JSONDecode가 Discord timestamp를 Date 토큰으로 거절하므로, 사용하지 않는 timestamp/edited_timestamp 값을 null로 치환해 해석한다. 실패 예외나 응답 원문은 기록하지 않는다.

자료 보관·분석은 MSW 저장본을 필요할 때 기존 accounts export/scan → JSON 복사 → 로컬 HTML/CSV로 이용할 수 있다. 외부 SQLite 수집기와 accounts archive는 선택 기능으로 남으며 문의 직접 알림의 필수 구성 요소가 아니다. 거래·활동 이력을 무기한 쌓는 운영 정책은 별도 용량/보존 검토가 필요하다.

2026-10-03 연결 설정 검증: Maker에서 OPEN_OPERATIONS_ADMIN 완료 후 도구 버튼 경로로 OPS_CONNECTION 진입, 실제 Oracle 인증 검사·등록(CONNECTION_SAVED), 저장된 연결 검사(CONNECTION_VERIFIED), 플레이 재시작 후 CONNECTION_CONFIGURED와 한국어 상태 표시를 확인했다. 토큰 입력은 전송 후 비어 있으며 응답은 환경·원점·설정/검사 여부만 포함한다. 호스트 회귀는 권한/환경/실패 보존/감사/경합/캐시와 운영 양식 22건·화면 이동 2건을 검사했다. 출시판 설정 등록과 초기화 실행은 수행하지 않았다. Oracle 분석 반출 및 PC 분석·문의 다운로드를 PUBLISHED로 전환하고 실제 문의 목록 조회와 분석 패키지 다운로드·검증을 확인했다.

연결 설정 권한 거절 표시: OPERATOR_ADMIN_ENABLED 비활성·미확인은 FEATURE_DISABLED로, SECURITY_ADMIN 확인 실패는 OPERATOR_FORBIDDEN으로 구분한다. 권한 대기·거절 중에도 토큰 입력란은 보이며 입력만 비활성화한다. 거절 로그 CONNECTION_DENIED에는 환경과 코드만 남긴다. 운영자 역할 화면의 READ 기본값은 변경할 역할이며 현재 역할 조회 결과가 아니다.

본인 역할은 설정 홈의 상단 현재 역할 표시에서 확인한다. 설정 홈에서는 본문과 중복되는 상단 버튼을 숨기고 하위 화면에서만 탐색 버튼을 표시한다. 서버 명부에 등록된 역할만 반환하고 다른 운영자의 명부나 비밀 설정은 보내지 않는다. 조회 중·실패는 별도 표시한다. 명부/운영 설정의 일시 조회 실패와 확인된 권한 회수를 구분해 전자는 화면과 기존 메뉴 가시성을 유지하고 후자만 닫거나 숨긴다. 운영 화면의 새 방문은 이전 권한·보호 조회 캐시를 승인으로 사용하지 않는다. 2초에는 중립 화면을 표시하고 10초에 표시 대기를 끝내되 같은 방문의 원요청 상관관계를 유지한다. 선택적 자동 재조회는 최대 2회이며 OFF에도 표시 정리는 유지한다. 같은 방문에서 이미 확인한 자료는 일시 조회 오류 동안 보존하고, 확인된 권한 거절·다른 native 사용자·화면 종료는 보호 조회 소유권을 정리한다. 원요청의 늦은 성공은 새 요청이 아직 시작되지 않았고 같은 방문·사용자일 때만 반영한다. 정상 경로 조회는 기존 1회이며 게임 업무를 자동 재실행하지 않는다. 서버의 실제 데이터 접근·변경 권한 검사는 완화하지 않는다.

### 운영 조회 화면의 대기 소유권

계정 목록·상세·감사·미리보기·접속 표시와 사건/보상작업 목록·상세·작업/배송 상태·경제 제한·계정 내보내기는 원래 읽기 요청의 ID를 소유한다. 2초에는 지연 안내와 확인된 기존 행을 표시하고, 10초에는 해당 표시 요청을 끝낸다. 연결을 끊거나 성공/빈 데이터로 간주하지 않는다. 타임아웃은 자산 변경·메일 발송·복원·reset의 미확정 상태를 해제하지 않으며 변경 요청이나 최초 내보내기를 자동 재실행하지 않는다. 이미 시작된 읽기의 원래 승인·대상·페이지 검사는 유지한다.

이 표시 복구의 정상/장애 추가 DB 호출은 0이다. 기존 목록/상세 갱신·접속 관측 주기는 그대로이며 사용자가 별도로 시작한 조회의 기존 비용은 발생한다. 이전 페이지·다른 대상·다른 native 사용자·이미 만료된 요청의 늦은 자료는 현재 화면을 덮어쓰지 않는다. 호스트 회귀 결과와 Maker/게시 환경 실측은 구분한다.

운영 자산 변경·typed 명령도 2초에 비차단 안내, 10초에 표시 대기를 끝낸다. 원래 변경 ID·검토에서 받은 작업/반환 원본/배송 ID는 따로 보존하며 타임아웃·화면 이탈·알 수 없는 오류로 재전송하거나 새 ID를 발급하지 않는다. `OperatorAssetActionUILogic`은 최대 2회 읽기로 회수 영수증, 반환의 원본·운영자 BIND·반환 INTENT·동일 변경 영수증, 보상 우편 배송 단계를 대조한다. `GetOperatorOperation`의 `OBSERVE_RECLAIM/OBSERVE_RESTORE` 입력은 조회만 수행하며 기존 문자열 작업 ID 입력도 유지한다. 원문 누락·미래 버전·권한 상실은 UNKNOWN이고 감사/효과를 새로 쓰지 않는다. 일반 양식은 원요청의 메모리 확정 metadata, 기존 작업의 재개·취소는 정확한 작업 ID의 종결 상태만 확인한다. 늦은 확정은 원래 작업 상태를 정리하며 다른 방문을 열거나 덮지 않는다. 배송 대기열 확인은 수령 완료가 아니다.

추가 정상 I/O와 추가 Set은 0이다. 장애 관측 최대 2회 중 회수는 회당 2 Get, 반환은 회당 5 Get이다. 합성 반환 사본은 1,110 B/5 Get 크레딧이었다(권한 캐시 고정 호스트 포트). 현재 쓰기 상한(감사 24,576 B, 영수증 24,000 B)에서 증명 키만의 보수적 상한은 회수 13/반환 33 Get 크레딧/회, 두 번은 각각 26/66이다. 메모리 metadata 조회는 DB 0이다. 재개·취소 상태는 회당 기존 작업 1키 조회, 배송은 기존 프로필 해석·큐 조회 경로를 쓰며 저장 크기/캐시 상태에 따른 기존 권한 조회 비용을 위 숫자에 합산해야 한다. native/Maker 크레딧·실제 네트워크 검증은 아직 별도이며, 사라진 세션 metadata나 영수증 부재를 성공·미실행으로 추정하지 않는다. 저장 스키마·키와 구버전 writer는 바꾸지 않았다.



2026-10-04 검증: Maker에서 Navigate(OPEN_OPERATIONS_ADMIN) 전환 완료 후 도구 버튼 경로로 진입해 현재 역할: 보안 관리자 / 운영 관리, state=ready, shown=true를 확인했다. 좌우 버튼과 표시 영역의 경계가 겹치지 않음을 런타임 좌표로 확인했다. 명부/권한 18건, 기능 접근 21건, 전환 10건, 도구 이동 2건 및 연결·권한 상태 회귀를 통과했다. 일시 실패/시간 초과 유지·재시도·확정 회수 분기는 호스트 회귀로 검증했고 Maker 실패 응답 주입은 플레이 종료로 수행하지 못했다. 검증 중 실제 ItemUseData 95행과 manifest 93행의 불일치를 실제 행 수로 맞춰 PROJECT_READY 복구를 확인했다. 라이브 반영에는 재출시가 필요하다.

2026-10-04 출시 후 수정: 상단 버튼이 눌린 형태로 축소되는 사용자 제보에 따라 역할 표시 추가 시 넣었던 런타임 위치·RectSize 덮어쓰기를 롤백했다. 앞선 역할 문자열·경계 로그는 버튼 스킨과 최초 텍스트 렌더 정상의 증거가 아니었다. 역할 표시는 버튼 아래 별도 줄로 옮겼다. 서버 컴퓨터의 collector.py에 DE_ACCOUNT_RESET_BACKUP 수신 매핑이 미배포된 것을 확인해 해당 매핑만 반영하고 서비스를 재시작했다. 격리 저장소에서 ACK·동일 재전송·충돌 거절을 확인했다. 반영 전 실제 초기화 백업은 0건이었으며 사용자 초기화 완료는 아직 확인하지 못했다. 영향 확인의 TARGET_NOT_VERIFIED는 대상 계정 검증 실패이므로 RESET_ACCOUNT_NOT_VERIFIED로 구분해 작업 없음 문구와 분리했다. 수정 후 Maker 런타임은 Maker 미실행으로 미검증이다.

운영 표 가독성 수정: 사용하지 않는 머리글은 배경까지 숨기고 제목·값에 최소 16 크기의 자동 맞춤을 적용한다. 작업 ID의 목록 축약은 원본 상세 조회를 바꾸지 않는다. 문의 사건 마지막 빈 열은 숨긴다. 설정 홈 상단 중복 버튼 숨김·하위 탐색 유지·표 머리글의 화면별 복원은 호스트 회귀에서 확인했다.

후속 Maker 검증(05:52~05:53): Navigate OPEN_OPERATIONS_ADMIN 완료 후 실제 버튼 핸들러 경로로 확인했다. `OPS_READABILITY toolsDuplicates=0 page=TOOLS`, 현재 역할 문자열과 y=0, AUDIT의 빈 HeadGold 숨김·텍스트 BestFit=true·실제 결과 `적용됨`, `OPS_READABILITY_CASE page=CASE_LIST emptyLastHeader=true`를 확인했다. 최종 빌드 오류 0. 앞선 Maker 미실행 상태는 이 UI 확인 범위에서 해소됐다. 서버 HTTPS 인증 checkpoint 응답은 200/ok=true이며 게시 계정 초기화 백업은 여전히 0건이므로 게시 초기화 완료는 미확인이다.

사전 백업 검증: 초기화 기존 회귀, 사전 백업 순서/실패/취소/종료 경계 회귀, 요청 수명 12건, 도구 이동 2건 통과. Maker의 Navigate OPEN_OPERATIONS_ADMIN → 실제 도구/초기화 버튼 경로에서 진행 RPC만 주입하여 백업 중·실패·Maker 백업 성공 문구를 확인했다(RESET_PROGRESS_TEST/FAILURE/SUCCESS). 실제 초기화 예약·계정 삭제·게시 접속 종료는 실행하지 않았다. 게시 적용은 재출시가 필요하다.

사전 백업 코드 리뷰 수정: 계정 업무 경계에 진입하지 못한 중복 대기 요청은 진행 중 백업의 메모리 중지 표시·종료 허가·작업 상태를 바꾸지 않는다. 준비 실패 정리는 해당 계정 업무 경계 안에서만 수행하고 메모리 표시는 만든 호출만 정리한다. 오프라인 대상의 명시 재시도는 BACKUP_FAILED를 CAS로 BACKUP_PENDING으로 바꾼 뒤 작업 ID를 지정해 힌트를 보낸다. 다른 작업의 힌트와 지연된 실패 작업 힌트는 초기화를 재시도하지 않는다. 대상 서버는 작업에 저장된 actorUserId/actorProfileCode와 현재 명부의 ACCOUNT_RESET 권한을 확인하며 운영자의 로컬 플레이어 엔티티를 요구하지 않는다. 진행 알림은 현재 저장 상태와 일치하는 단계만 표시하며 늦은 초기 접수 응답이 성공/실패 안내를 덮어쓰지 않는다. 처리 중에는 입력과 다른 초기화 요청을 막고 모든 일치 응답·시간 초과에서 버튼 상태를 복원한다.

리뷰 검증: 기존 초기화·사전 백업 회귀, 요청 수명 12건, 도구 이동 2건, 초기화 입력 상태 회귀가 통과했다. 중복 요청의 경계 진입 실패·오프라인 실패 작업 재개·운영자가 대상 인스턴스에 없는 권한 검사·관계없는/오래된 힌트·늦은 접수 응답·오류/서명 불일치 뒤 UI 복원을 재발 검출 대상으로 추가했다. Maker 2026-10-04 07:20~07:21에 RESET_REVIEW_ROSTER ok=true code=OK, Navigate 운영 화면 진입 후 RESET_REVIEW_UI page=OPS_ACCOUNT_RESET locked=true 및 unlocked=true pending=false를 확인했다. UI 검증은 서버 초기화를 실행하지 않는 대기 상태 주입·시간 초과 경로였다. 실제 게시 계정 초기화와 다중 인스턴스 통신은 이 검증에 포함하지 않았다.

운영 화면 성능·연출 보완: 영향 확인은 진행 중 작업을 먼저 조회하고 선택 영역에 필요한 도메인만 ReadDomainKeys로 읽는다. 권한 부트스트랩의 정상 명부를 같은 호출에서 재사용한다. SlicedButtonPresentationLogic은 배율 복원 전에 기존 클릭 모션을 취소하여 오래된 모션이 보정 전 배율을 덮어쓰지 못하게 한다. 운영 탭 스킨은 SkinRuid를 거쳐 짧은 버튼용 축소본을 쓴다. SupportInquiryLIST/READ는 조회로 분류하고 운영 UI 흔들림은 명시적 입력·권한·재화 부족 등 실제 거절에만 적용한다.

`OperatorOperationLogic.Resume` 입구도 명부 조회 실패(`OPERATOR_AUTH_UNAVAILABLE`)와 확정된 권한 거절(`OPERATOR_FORBIDDEN`)을 구분한다. 조회 실패 상태에서는 작업 저장소를 읽거나 실행하지 않는다.

운영 메뉴 조회 중단 수정(2026-10-04 재현 이후 현행 동작): 계정 관리 연속 클릭으로 rows=1→0 뒤 RATE_LIMITED가 남는 현상을 Maker에서 재현했다. 동일 계정 목록 탭은 재조회하지 않고, 같은 조건의 진행 중 조회는 중복 전송하지 않는다. 새로고침·일시 조회 실패에는 이전 행을 유지하며 검색 변경은 그 검색의 정확한 공개 캐시만 복원한다. 확정 권한 거절은 보호 캐시·선택·승인까지 비운다. 스캔 진행은 빈 확정 결과와 구분한다. 운영 이력·사건·일괄 작업·동일 계정 상세도 갱신 대기에 기존 결과를 유지한다. 운영 권한 갱신 실패 때 숨겼던 이벤트·공지 등의 내용을 복원하고, 계정 목록·상세의 명부 읽기 실패는 권한 거절과 구분한다. 운영 RPC 24개는 기존 요청 제한·FIFO를 유지하면서 실행 전 한도/대기열/업무 대기 거절을 원래 요청 ID로 즉시 통지한다. 변경 작업의 자동 재전송은 추가하지 않았다.

검증: 운영 화면 회귀 42건, 계정 조회 계약 4건, 요청 수명/대기열 회귀 15건과 운영 권한 상태 회귀 통과. 보안 구조 감사에서 RPC 163개/정책 163개 일치, 오류 0건. Maker에서 동일 메뉴 재클릭·중복 새로고침 뒤 rows=1을 유지했고, 실제 RATE_LIMITED 응답 뒤에도 rows=1/rowEnabled=true/pending=false였다. 요청 한도 주입에서는 응답이 도착하고 invoke=false임을 확인했다. 카탈로그 권한 읽기 실패 주입 후 내용과 탐색 상태가 복원됐다. 실제 네트워크 단절을 재현한 결과는 아니며 게시 환경에는 재출시가 필요하다.

완료 진행 알림(`RESET_FINISHED`/`RESET_FINISHED_MAKER`) 뒤 도착하는 최초 `BACKUP_PENDING` 응답은 완료 문구를 덮어쓰지 않는다. 이 순서의 UI 회귀를 실패 재현 후 통과시켰다. 붙여넣기 임시 계측은 입력 이벤트 없이 종료되어 성능 판단 자료로 사용하지 않는다.

2026-10-04 추가 검증: Maker에서 12회 탭·누름 모션 반복 후 버튼 너비 약 232와 폰트 23이 유지됐다. 서버 진행 알림으로 백업 오버레이의 표시·raycast·화면 이동 차단·실패 시 해제를 확인했고, 마지막 오버레이 순서는 popup=46/toast=47/maintenance=48(최상단)이었다. TUTORIAL 영향 확인은 시작·성공 로그가 같은 초에 기록됐다. 초기화·사전 백업·입력 상태·버튼 배율·명부·요청 수명 회귀와 재개 권한 구분 회귀(13건)가 통과했다. 실제 게시 계정 초기화·접속 종료·다중 인스턴스 전달은 아직 실측하지 않았다. 완전히 오프라인인 대상은 여전히 다음 로그인 전에 처리하며 즉시 오프라인 저장 초기화는 구현하지 않았다. 사용자에게서 게임 설정 코드 붙여넣기 시 지연이 남는다는 피드백을 받았고, 일반 타이핑과 분리하여 확인 중이다.

활동 기록 전송 보완: `LiveOpsJournalStorageLogic.ArchivePage`는 `opsactivity` 원본 키·본문을 보존하고 전송본의 eventId를 `activity:v2:<profile>:<dayUtc>:<createdAtUtcMs>`로 정한다. 같은 날 계정을 재생성하여 생성 시각이 달라져도 이전 기록과 ID가 충돌하지 않으며 동일 원본 재전송은 같은 ID를 쓴다. 분석기의 활동일 중복 제거 기준(환경·계정·날짜)은 유지한다. Maker에서 발생한 IDENTITY_COLLISION의 기존/현재 생성 시각 차이를 서버 저장본과 대조했고, 수정 후 실제 ArchivePage 응답 ok=true/count=1을 확인했다. 활동 기록·전송 회귀 11건 통과.
