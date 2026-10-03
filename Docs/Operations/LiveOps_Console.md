# 라이브 운영·읽기 전용 분석

2026-09-21. 이 문서는 현재 구현의 사용법과 관측 한계를 설명한다. 기존 [문의 조사](Support_Inquiries.md), [개별 계정 조회](Account_Inspection.md), [배포·복구](Release_Runbook.md)를 함께 사용한다.

## 시작

1. 본부 → 운영 → 도구 → 명령어 콘솔로 들어간다. 일반 변경은 운영 화면의 typed form으로 검토·실행하고, 명령 콘솔은 도구 페이지의 예외 경로다.
2. `accounts list` 또는 **유저 목록**을 실행한다. 한 번에 저장소 5개를 표시하며 다음 결과 버튼으로 이어서 조회한다.
3. 상세 요약은 `accountinspect <ProfileCode>`, 전체 지원 도메인은 `accounts export <ProfileCode>`로 읽는다.
4. 여러 계정은 `accounts scan 100`으로 순차 수집한다. 개별 export도 조각을 자동 수집한다. **COPY JSON** 표시에서 결과 입력란을 Ctrl+A/Ctrl+C로 복사해 HTML에 가져온 뒤 **다음 결과** 또는 `accounts copied`를 실행한다. 다음 묶음이 준비될 때마다 반복한다.
5. 분석 화면은 프로젝트 루트의 `StartAnalytics.cmd`(또는 `python tools/msw/liveops/analytics.py serve --data <analytics.sqlite>`)로 연다. 로컬 127.0.0.1에서만 열리며, 자료를 계산하는 것은 이 PC의 분석 프로그램(Python·SQLite)이고 화면은 결과 페이지만 표시한다. 분석 자료는 `analytics.py export`로 만든 패키지 또는 `analytics.py import`로 만든 분석 SQLite를 사용하고, 표 내보내기는 Excel에서 열 수 있는 UTF-8 CSV다.

자동 클립보드 복사·호스트 파일 저장 API는 사용하지 않는다. 모바일의 텍스트 복사는 실기기 검증 대상이다. `scan`은 명시한 저장소 개수까지만 한 계정씩 상세를 수집하고, 복사 대기 중에는 추가 읽기를 멈춘다. 조회/명령 감사도 비용을 쓰므로 필요한 범위를 정해서 실행한다.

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

`LiveOpsObservationLogic`은 서버 응답을 메모리에 집계하고 5분마다 별도 운영 저장소에 기록한다. 진단 응답마다 별도 DB 기록을 추가하지 않는다. 첫 일별 활동 표시와 업무 저장 동봉 이력은 아래 영구 수집 경로다. 성공한 기존 UoW의 Resources/Inventory 전후 순변화만 경제 자료에 넣는다. 모든 지급 사건/재화 이동을 빠짐없이 담는 회계 원장이 아니며 플랫폼 결제 승인·환불 상태를 증명하지 않는다. 지급 문의는 기존 `accountinspect <ProfileCode> <purchaseId>` 및 서버 증거 조회와 대조한다.

창당 64개 응답 그룹·200개 계정·최근 경제 상세 20건·경제 경로 64개를 제한하고 생략 수를 표시한다. 종료 직전 창·저장 실패 후 서버 종료 표본은 손실될 수 있다. 관측 실패로 게임 저장 성공 여부를 바꾸지 않는다. 보존 표본은 30일 뒤 숨기고 전용 namespace에서 5분당 최대 20건씩 정리하므로 물리 삭제는 지연될 수 있다. 계정 DB·문의·감사 자료를 이 정리 루틴에서 삭제하지 않는다.

응답 지연은 서버 승인 진입→응답 구간이며 네트워크 왕복 시간은 아니다. 측정하지 못한 요청은 지연 표본 수에 넣지 않는다. 오류 그룹별 영향 계정은 최대 10개, 성공 계정 로드 관측은 창당 200계정까지다. UoW 관측 ID는 업무 시작에서 발급해 성공 저장의 전후 값과 연결한다. 보존된 경제 상세는 조사 근거이며 모든 업무의 영구 원장으로 해석하지 않는다. 저장 비용 표는 같은 인스턴스/세대의 최신 누계만 사용하여 표본마다 누적값을 중복 합산하지 않는다.

운영 조회 자체의 인증/감사와 네이티브 페이지 읽기도 DB 비용을 쓴다. 화면의 기존 저장 계측은 계측된 호출 범위이며 MSW 청구 크레딧/전 호출 총계가 아니다. 크레딧 잔액·플랫폼 장애·과금 한도는 공식 운영 도구에서 확인한다. Discord 웹훅 수집기를 구현했으며 연결 설정 전에는 비활성이다. 콘솔/HTML 오류 집계와 별도로 저장 실패·실패율·지연·관측 손실 알림을 전송한다. INCIDENT에는 영향 대상·대응·해결을 기록한다.

운영 사건·일괄 작업·역할·제한은 별도 공용 운영 저장소에 기록된다. 사건/작업에는 자동 만료를 두지 않는다. 내보낸 계정 파일은 OS 접근 권한이 제한된 위치에 보관하고 필요가 끝나면 운영자가 삭제한다. 이 HTML은 파일 권한·디스크 암호화를 관리하지 않는다.

## 기존 기능 및 MSW 경계

공지·이벤트 일정·기능 차단/재개·공용 우편은 기존 운영 관리 탭과 명령을 그대로 사용한다. 데이터 정의/상점 가격 변경과 호환 롤백은 기존 카탈로그·배포 절차를 따른다. RELEASE 사건에 버전·검증 결과·공지/복구 참조를 남긴다. 임의 원본 계정 JSON의 덮어쓰기(아래 계정 초기화의 정해진 기본값 덮어쓰기는 예외), 플랫폼 결제 승인/환불, MSW 계정 제재, 서버 수명·세션 잠금·장애 강제 인계는 구현하지 않았다. 저장 복구는 기존 실패 차단·원본 보관·검증된 게임 복구 경로를 유지한다.

## 회수 복원과 예약 처리 계약 (2026-09-29)

복원은 운영 화면의 원본 회수 작업 선택 → 복원 미리보기 → 사유 검토 → 확정 순서다. `OperatorOperationLogic.ReadRestoreReceipt`가 대상 계정의 확정 `RECLAIM` 영수증에서 실제 회수 자산을 읽는다. 미리보기 당시 INTENT의 자산 스냅샷으로 되돌리지 않는다. 영수증 종류·버전·대상 ProfileCode·원본 operationId·양의 정수 수량·자산별 한도를 확인하고, 미리보기와 실행 모두 자산별 권한을 검사한다. 저장 대기 뒤와 실제 변경 직전에도 권한을 재검사한다.

복원 원본의 BIND 생성과 재확인은 계정 작업 경계 안에서 직렬화한다. 이미 연결된 복원은 같은 operationId를 재사용한다. 대상의 RESTORE 영수증이 있으면 자산을 다시 지급하지 않고 `FinishRestore`로 결과 감사만 재확인하며, 대상이 오프라인이어도 완료 여부를 조회할 수 있다. BIND 이후 저장이 실패한 경우에는 확정 영수증을 확인한 뒤 같은 작업으로 재시도한다. 대기 중 다른 작업이 확정돼도 영수증을 다시 확인해 중복 지급을 막는다. 영수증 읽기 실패는 `OPERATION_OUTCOME_UNKNOWN`, 미존재는 `RESTORE_SOURCE_UNCOMMITTED`, 형식/대상 불일치는 `RECEIPT_INVALID`다. 장비는 잠금 해제로 복구하며 장착·탐험·자동 탐험·에너지·보상 상태는 복구하지 않는다. 이미 같은 장비가 있으면 전체 복원을 거부한다. 결과 감사가 늦어도 자산 저장이 완료됐다면 `COMMITTED / AUDIT_RESULT_PENDING`이며 재지급하지 않는다.

이벤트 목록은 조회 시점의 현재 UTC와 최신 카탈로그로 Preview/Active/Grace를 계산한다. 시작·종료 직전의 1초 주기 캐시를 응답 권위로 사용하지 않는다. 삭제·비활성 이벤트는 다음 상태 갱신에서 캐시에서도 제거된다. 겹치는 활성 이벤트는 각각 표시한다.

예약 공지는 시작 시각 이상·종료 시각 미만에서 1초 주기로 확인한다. 다른 이벤트나 다른 공지 수정으로 카탈로그 revision이 바뀌어도 **내용·일정이 같은 공지의 다음 반복 시각은 유지**한다. 해당 공지의 본문·시작/종료·간격·노출 시간·우선순위가 바뀌면 그 공지만 현재 시각/새 시작 시각부터 다시 예약한다. 삭제·비활성·종료 항목은 제외하고 `EnsureLoaded`가 실패하면 그 틱에는 발행하지 않는다. 정상 카탈로그를 이미 보유한 경우의 공유 저장소 재조회 실패는 기존 마지막 정상 카탈로그 유지 정책을 따른다.

동시에 기한이 된 공지는 기존 정책대로 높은 priority 1개만 출력하고, 같은 priority는 messageId 오름차순으로 선택한다. 선택되지 않은 공지도 다음 반복 시각으로 이동하므로 겹치는 공지의 전부 노출을 보장하지 않는다. 기능 정지 동안 놓친 공지를 몰아서 보내지 않는다. 반복 이력은 인스턴스 메모리에만 있으므로 월드 재시작 시 활성 공지가 다시 나올 수 있고, 늦게 접속한 유저에게 과거 공지를 소급 표시하지 않는다. 이 정책을 계정별 영구 1회 공지로 해석하지 않는다.

## 계정 초기화 (2026-10-03)

비공개 출시 테스터를 업데이트 뒤 튜토리얼부터 다시 진행시키려고 만든 기능이며 정식 출시 뒤에도 유지한다. 운영 관리 → 설정·도구 → **계정 초기화** 화면에서 실행한다. 권한은 `ACCOUNT_RESET`(SECURITY_ADMIN 전용), 기능 플래그는 `OPERATOR_ACCOUNT_RESET_ENABLED`(기본 켜짐)다. 게임 데이터와 플래그만 초기화하며 운영자 명부(`roster:v2`)의 역할·권한, 계정 세션·소유권(MSW 영역), 결제 영수증(`PaidCrystalV1:*`)은 건드리지 않는다.

순서: 대상 ProfileCode·사유(필수)·문의 번호(선택)·**초기화 영역 체크** → `서버에서 영향 확인`(서버가 영역별 현재 값을 읽어 보여 줌, 아무것도 쓰지 않음) → 확인 칸에 **대상 ProfileCode를 다시 입력** → `초기화 예약`. 입력이 바뀌면 검토가 무효가 된다. 결제 자산이 걸리거나 전체 초기화이면 위험 확인 버튼을 추가로 눌러야 한다. 같은 대상에 대기 중인 초기화가 있으면 새 검토를 거절(`RESET_ALREADY_PENDING`)하고 기존 작업의 상태 확인·취소를 안내한다.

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
| 기록·업적 | 탐험 기록·퀘스트·업적·게임 사실 발송함(지급 영수증은 보존) | |
| 우편 | 우편함 + 공유 발송 대기 큐 삭제(전체 우편 배달·수령 영수증은 보존해 재배달 방지) | |
| 리그 | 리그 시즌 기록, 다이아 리그 공개 명단에서 비활성화 | |
| 이적시장 | 대상의 등록 매물 삭제(다른 입찰자는 환불), 대상의 입찰 무효(재화를 초기화하지 않으면 대상에게 환불), 시장 우편·(재화/대원 초기화 시) 환불·수령 대기 삭제 | |

모든 초기화는 `PlayerCore.resetEpoch`를 1 올린다. 그 전에 계획된 회수·예약 작업은 epoch 불일치로 `REVIEW_REQUIRED`가 되어 실행되지 않는다. 중복 지급 방지 영수증(Resources·Inventory·PendingJobs `appliedOps`, 우편 delivered/claimed, Outbox receipt)은 영역과 무관하게 보존한다. 키를 지우지 않고 기본값으로 **덮어쓴다**(키 삭제는 로그인 시 레거시 저장 복원·도메인 누락 차단을 일으킨다).

적용 시점: 확정은 작업만 기록한다. 실제 초기화는 대상의 다음 로그인에서 **로드·마이그레이션 직후, 요청 수락(`RequestReady`) 전에** 로그인 훅(`OPERATOR_ACCOUNT_RESET`, 우선순위 10)이 실행한다. 대상이 접속 중이면 게시 환경에서 1.5초 뒤 연결을 끊고(`KickReason.WorldContent`) 재접속 때 적용한다. Maker는 연결을 끊지 않으므로(`RELOGIN_REQUIRED`) 플레이를 다시 시작해야 한다. 인스턴스 시작 직후라 운영 플래그 첫 검증이 끝나지 않았으면 훅이 그 읽기를 최대 15초 기다린 뒤 판정한다. 기능이 꺼져 있으면 새 초기화 실행은 보류하지만 이미 계정 영수증이 확정된 공유 정리는 재개한다. 작업 inbox·본문을 읽지 못하거나 확정된 공유 정리가 미완료이면 로그인 요청 준비를 열지 않는다. 다른 인스턴스에 있는 대상은 `LiveOpsRevisionChangedEvent` 힌트로 같은 처리를 한다. 이 연결 끊기는 초기화 적용 전용이며 일반 제재 기능이 아니다.

백업: 적용 직전 13개 도메인 원본과 선택 영역에서 삭제될 공유 행(시장 매물·환불·수령·시장 우편, 개인 우편 큐, Diamond 공개 명부)을 개인 수집기(`DE_LIVEOPS_TRANSPORT_PRIVATE_V1`)에 `DE_ACCOUNT_RESET_BACKUP`(식별자 `backupId`)으로 보낸다. 수집기 응답(ackId)이 확인되지 않으면 적용하지 않고 작업을 `WAITING_TARGET`으로 남겨 다음 로그인에서 재시도한다. Maker와 게시 환경 모두 수집기 연결이 꺼져 있으면 검토 단계에서 `BACKUP_TRANSPORT_DISABLED`로 거절한다. 계정 저장 전에 공유 정리 식별자와 백업 식별자를 작업에 먼저 저장하고, 계정 영수증에도 재개 정보를 남긴다. 공유 데이터 정리 때는 최신 행을 다시 읽고 해당 행의 추가 백업 응답을 확인한 뒤 저장하며, 충돌하면 재조회와 백업을 반복한다. 감사 기록 뒤 완료 전에도 선택 공유 저장소를 새로 읽어 삭제 대상이 남았는지 검사하고, 잔여 행이나 읽기 실패는 `SHARED_CLEANUP_PENDING`으로 남긴다. 이 마지막 검증 읽기가 각 공유 저장소의 정리 기준 시점이며, 그 이후 다른 독립 생산자가 만든 행까지 단일 분산 트랜잭션으로 묶지는 않는다. 계정 영수증 저장 뒤 공유 정리나 작업 완료 기록이 실패하면 완료로 보고하지 않고 재접속 때 이어서 처리한다. 복원 기능은 없으며 백업은 수동 조사용이다.

상태: `WAITING_TARGET`(접속 대기) → `EXECUTION_RESERVED` → 계정 저장(UoW, 대상 `opsreceipt:v1:<opId>:RESET` 영수증과 같은 트랜잭션) → 공유 데이터 정리 → `COMPLETED`. 작업 본문 저장 후 inbox 연결이 실패하면 동일 `clientActionId` 재요청이 기존 작업 ID의 inbox 연결만 멱등 복구하며 새 초기화 작업을 만들지 않는다. 공유 정리가 실패하면 `SHARED_CLEANUP_PENDING`, 결과 감사만 남으면 `EFFECT_COMMITTED_AUDIT_PENDING`이며 `진행 상태 확인`이나 다음 로그인에서 영수증을 근거로 이어서 처리한다(계정 초기화를 다시 실행하지 않음). 취소는 실행 전(`READY`/`WAITING_TARGET`)에만 된다.

다루지 않는 것: 챔피언스 등록·동맹 소속, 공개 탐험 스냅샷(TTL 만료), 보조 키(체크포인트·자동 탐험 스냅샷·초안·리플레이)는 초기화하지 않는다. 남은 보조 키는 새 진행과 연결되지 않는다.

## 검증 범위

2026-10-02 첨부 운영자 작업 목록을 기준으로 기존 기능을 점검했다. 운영 조회 응답 유실의 30초 대기 해제·수동 재조회와 화면 이탈 후 감사 상세 응답 차단을 보완했다. 보상·회수·복원 등 변경 명령은 자동 재전송하지 않는다. 호스트 회귀 결과와 실제 Maker·게시 계정 검증의 남은 항목은 [점검 기록](Reviews/2026-10-02/Operations_Admin_Worklist_Audit.md)을 따른다.

2026-09-29 운영 관리 QA의 로컬 실행·수정 결과와 Maker 미검증 항목은 [운영 관리 검증 계획](../plan/Operator_Management_QA_Plan_20260929.md)에 기록한다. 아래 과거 검증 범위를 이번 실기 결과로 간주하지 않는다.

호스트: `tools/msw/tests/storage/liveops_expansion_regression.py`, `operator_account_inspection_regression.py`, `live_release_safety_regression.py`, `tools/msw/liveops/analysis.test.cjs`. 브라우저: `tools/msw/liveops/browser_test.cjs` (외부 임시 Playwright 설치 + 로컬 Edge 사용).

Maker에서는 실제 계정 목록·13도메인 상세 내보내기와 Navigate 이후 콘솔 결과를 확인한다. 런타임에서 발견한 빈 테이블 JSON 직렬화 실패는 기존 `CopyJsonSafe` 계약으로 수정하고 다시 검증한다. 게시 환경의 권한 명부·다중 인스턴스 전파·실제 결제·모바일 복사는 이 Maker 검증으로 대체하지 않는다. 최종 실행 결과는 [작업 기록](LiveOps_Expansion_Plan.md)에 남긴다.

## 자동 보관·영구 분석·Discord

`accounts archive <상한:1..1000> [scanId]`는 외부 수집기에 계정·거래 이력·활동일을 자동 보관한다. 수집기 활성화 전에는 TRANSPORT_DISABLED다. 같은 scanId 재실행은 보관된 checkpoint로 상세 재읽기를 생략한다. `scan-status`, `scan-more`, `scan-skip`, `cancel`의 명시적 진행/실패 표시를 유지한다. 전체 목록 완료와 모든 계정 읽기 성공은 다르다.

수집기가 활성화되어 있으면 접속 중인 계정의 스냅샷은 운영자 명령 없이도 모인다. 5분 보관 워커가 접속자를 한 명씩 돌며 거래·활동 보관 뒤에 UTC 하루 한 번 저장본 스냅샷(`trigger=AUTO_DAILY`)을 보낸다. 따라서 `StartAnalytics.cmd`의 다운로드에 플레이한 계정의 대원·장비·탐험 기록이 들어간다. 접속하지 않은 계정은 여전히 `accounts archive`로 훑는다. 분석기의 사용자·계정 화면은 스냅샷 목록과 별도로 사건·재화 일지·활동일·스냅샷 중 하나라도 있는 모든 계정을 최근 활동 순으로 보여 주며, 개요에는 관측된 계정 수가 나온다. 이벤트 수집(`ANALYTICS_CAPTURE_ENABLED`)은 기본값이 켜짐이다.

`opsbulk run <jobId> <revision>`을 확인 실행하면 고정 대상 작업을 60초 간격 한 단계씩 자동 진행한다. 재시작 시 저장된 automatic 작업을 다시 찾고 매 단계 최신 권한과 감사를 확인한다. pause/resume, UNKNOWN 증거 대조, 템플릿 변경 거절, 명확한 사전 실패만 retry하는 경계를 유지한다. 증거 없는 UNKNOWN은 작업을 PAUSED로 남겨 반복 지급을 막는다. QUEUED는 수령 완료를 뜻하지 않는다.

영구 opsjournal은 기존 원자 저장과 함께 남기는 거래별 순증감 이력이며 표본 20건 제한과 별개다. 활동일은 opsactivity로 별도 보존한다. HTML의 영구 기록 영역에서 재화/활동/가입 코호트를 조회·CSV로 내보낸다. 30일 진단 표본과 이 영구 자료를 합산하지 않는다. 추가 크레딧·외부 보관 ACK 후 정리·Discord 비밀 설정·분할 파일 내보내기·웹훅 오류 재개는 [수집기 사용법](../../tools/msw/liveops/README.md)을 따른다.


### 문의 Discord 직접 전송 (2026-09-21)

`SupportDiscordStorageLogic`은 문의 저장 후 MSW 서버의 공식 HttpService에서 Discord로 직접 전송한다. 로컬 수집기·Cloudflare·상시 PC 실행은 이 알림에 필요하지 않다. 웹훅은 서버 전용 GlobalDataStorage `DE_SUPPORT_DISCORD_PRIVATE_V1`의 `config`에 `{enabled:true,worldId:실제월드ID,allowMaker:false,webhook:알림채널비밀URL}`로 등록한다. Maker와 게시 저장소는 별개이며 설정을 따로 등록한다. 코드·클라이언트·로그에 URL을 넣지 않는다. 신규 통합 기록 내보내기는 LiveOps HTTPS 설정의 Oracle 수집 경로를 사용하며 `exportWebhook`은 사용하지 않는다.

새 문의는 안내 버전 7 통합 동의를 요구하고 같은 저장본에 `discord` 상태를 PENDING으로 기록한다. 기존 버전 5·6의 미완료 알림은 계속 재시도하고, 그보다 오래된 안내의 문의는 자동 소급 전송하지 않는다. 10초 주기로 최대 한 건을 처리한다. 메모리 힌트 큐가 비면 운영자 문의함 목록 커서와 분리된 서버 자체 페이지 스캔으로 문의 저장소를 나눠 읽어, SENT/BLOCKED가 아니고 재시도 대기(`nextAttemptAtUtcMs`)에도 걸리지 않은 미발송 문의를 재시작 후 재발견한다. 한 번 전체를 순회하면 5분 뒤 다음 순회를 시작하며, 페이지 읽기 실패는 순회 완료로 처리하지 않고 다음 기회에 다시 시도한다. 비활성/미설정이면 저장된 문의는 그대로 남는다. CAS는 문의 알림에만 적용하고 계정 세션 소유권과 무관하다. PENDING/RETRY → SENDING → SENT이며 일시 실패는 60초부터 지연을 늘려 최대 6회 시도한다. 중단된 SENDING도 120초 후 재시도 대상이다. 한도 초과·확인 가능한 영구 오류는 BLOCKED로 남겨 운영자가 조사한다. 활성 월드 인스턴스가 없으면 실행도 멈추며 다음 인스턴스에서 다시 발견한다. Discord 수신 후 ACK/상태 저장 유실 시 중복 가능성은 있어 문의 번호로 대조한다.

알림 채널 메시지에는 문의 번호·계정 코드·분류·본문·실행 환경만 포함하며 진단 로그는 포함하지 않는다. 통합 기록은 운영자가 명시적으로 내보낼 때 Oracle로 전송한다. Discord 알림에 전체 계정 DB·서버 근거 원문·비밀 설정은 보내지 않는다. 멘션은 비활성이다. 전체 근거는 기존 운영 문의함에서 읽는다. MSW 문의는 30일 보관하며, 큰 문의의 원문은 분할 저장하고 발송 상태는 18,000바이트 이하 헤더에 보관한다. Discord 사본의 삭제는 운영자 책임이며 MSW 만료 삭제와 연동되지 않는다.

수신 확인에는 `wait=true`의 메시지 ID를 사용한다. 네이티브 API가 HTTP 상태/헤더를 직접 제공하지 않으므로 모든 4xx/429 구분을 보장하지 않는다. JSON 응답으로 제공된 retry_after는 반영한다. Maker의 JSONDecode가 Discord timestamp를 Date 토큰으로 거절하므로, 사용하지 않는 timestamp/edited_timestamp 값을 null로 치환해 해석한다. 실패 예외나 응답 원문은 기록하지 않는다.

자료 보관·분석은 MSW 저장본을 필요할 때 기존 accounts export/scan → JSON 복사 → 로컬 HTML/CSV로 이용할 수 있다. 외부 SQLite 수집기와 accounts archive는 선택 기능으로 남으며 문의 직접 알림의 필수 구성 요소가 아니다. 거래·활동 이력을 무기한 쌓는 운영 정책은 별도 용량/보존 검토가 필요하다.
