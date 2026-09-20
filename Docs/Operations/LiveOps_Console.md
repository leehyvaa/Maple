# 라이브 운영·읽기 전용 분석

2026-09-21. 이 문서는 현재 구현의 사용법과 관측 한계를 설명한다. 기존 [문의 조사](Support_Inquiries.md), [개별 계정 조회](Account_Inspection.md), [배포·복구](Release_Runbook.md)를 함께 사용한다.

## 시작

1. 본부 → 운영 → 명령어 콘솔로 들어간다. 기존 운영 화면에서 변경 내용을 검토해 콘솔로 넘기는 동선도 유지한다.
2. `accounts list` 또는 **유저 목록**을 실행한다. 한 번에 저장소 5개를 표시하며 다음 결과 버튼으로 이어서 조회한다.
3. 상세 요약은 `accountinspect <ProfileCode>`, 전체 지원 도메인은 `accounts export <ProfileCode>`로 읽는다.
4. 결과 입력란에서 Ctrl+A/Ctrl+C로 JSON을 복사한다. 분할 내보내기는 다음 결과로 마지막 조각까지 복사한다. 각 조각을 별도 파일로 저장하거나 HTML의 붙여넣기에 이어서 넣는다.
5. [로컬 분석 화면](../../tools/msw/liveops/index.html)을 브라우저에서 열고 파일/JSON을 가져온다. 완성되지 않은 조각 수와 수집 범위를 확인한다. 가져온 자료 저장은 JSON, 표 내보내기는 Excel에서 열 수 있는 UTF-8 CSV다.

자동 클립보드 복사·호스트 파일 저장 API는 사용하지 않는다. 모바일의 텍스트 복사는 실기기 검증 대상이다. 대규모 계정의 상세 내보내기는 여러 조각이므로 관심 계정을 선별해 수행한다. 전체 저장소 열거가 전체 상세 데이터를 자동 수집한다는 뜻은 아니다.

## 조회·분석 계약

공식 `DataStorageService.GetUserDataStoragePagesAndWait` → `UserDataStoragePages.GetCurrentPageDatas` → `LoadNextPageAndWait`/`MoveToNextPageAndWait`를 사용한다. 존재하는 사용자 저장소를 열거하며, MSW 전체 회원 명단을 제공하는 기능은 아니다. 저장소 ID를 ProfileCode로 단정하지 않고 PlayerCore의 소유자와 일치할 때만 확인된 계정으로 표시한다.

| 명령 | 결과 |
|---|---|
| `accounts list`, `accounts next <cursor>` | PlayerCore·Resources 요약, 계정 확인 여부, 스캔 ID·페이지·완주 여부 |
| `accounts export <ProfileCode>` | PlayerCore, Characters, Squads, ActiveRun, Resources, Inventory, PendingJobs, RunHistory, QuestProgress, AchievementProgress, GeneralMail, GameplayFactOutbox, League |
| `accounts part <exportId> <page>` | 동일 내보내기의 조각 재조회. DB를 다시 읽지 않음 |
| `accounts cancel` | 현재 운영자의 읽기 커서·내보낸 바이트 폐기 |
| `accounts health` | 현재 서버 인스턴스의 수집 중 응답·저장·경제 관측 |
| `accounts history [cursor]` | 보존된 5분 표본 한 개씩 읽기 |

상세 조회는 최대 2 MB, 조각당 원본 4,500바이트를 UTF8_HEX로 운반한다. 목록 커서는 10분, 내보내기는 30분 유효하다. 운영자당 요청 간격은 5초, DB를 읽는 explorer 요청은 같은 인스턴스에서 20초 간격이다. 읽기 실패·지원되지 않는 미래 스키마·키 부재를 빈 계정/잔액 0으로 바꾸지 않는다. 저장본을 디코딩할 뿐 초기화·마이그레이션·재저장하지 않는다. 계정 세션 키나 초기화 seed는 읽지 않는다.

관측 시각은 마지막 저장 시각이 아니다. 여러 도메인을 읽는 동안 게임 저장이 발생할 수 있으므로 원자적 스냅샷이 아니다. Maker와 PUBLISHED, worldId를 분리한다. buildId는 문의용 빌드 식별자다. 출시에 해당 빌드 ID 생성 절차를 적용한다.

HTML은 네트워크 요청·로그인·DB 쓰기·스크립트 가져오기를 제공하지 않는다. 로컬 메모리에서 다음 기능을 제공한다.

- 계정 검색, 숫자 항목 정렬·최소/최대 필터, 경로별 합계·평균·중앙값·p95.
- 대원·장비 등 임의 컬렉션 경로의 항목별 정렬/CSV, 개별 계정의 도메인·필드 검색.
- 동일 월드·환경·계정의 이전 관측과 차이 비교. 순변화는 개별 수입/소비 이력이 아니다.
- 지원 도메인 결손, 소유자 불일치, 잘못된 수량/레벨, 장비 ID 중복, 편성 참조 누락, 막힌 작업·미확인 시장 처리·사용자 임계값 검토 후보.
- 재화·성장 자료의 보유량 분석과 서버 표본의 응답 성공/실패, 경제 순증감, UTC 일별 관측 활성 계정·최초 관측 코호트 D1/D7 재관측.

미수집 계정·누락 시간의 결과를 추정하지 않는다. 최초 관측일은 가입일이 아니며 D1/D7 재관측은 전체 이용자 리텐션 지표가 아니다. 이상 탐지는 자동 제재 근거가 아니다. 편성 프리셋의 은퇴 대원 참조는 정상적으로 남을 수 있으므로 오류로 탐지하지 않는다. 파일당 50 MB, 가져온 표현의 누적 크기 100 MB, 계정 표 100개/페이지, 항목 추출 최대 30,000개, 화면의 필드 3,000개·항목 1,000개 제한을 둔다. 더 큰 자료는 나누어 분석한다.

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

기존 개인 우편 큐를 사용한다. **ProfileCode가 아닌 MSW UserId**를 확인해야 한다. 준비 단계에서는 우편을 넣지 않는다.

```text
opsbulk prepare <templateId> <caseId> <UserId1,UserId2>
opsbulk status <jobId>
opsbulk step <jobId> <revision>
opsbulk pause <jobId> <revision>
opsbulk resume <jobId> <revision>
opsbulk reconcile <jobId> <revision> <targetIndex>
opsbulk retry <jobId> <revision> <targetIndex>
```

대상 최대 20명, 한 step에 1명이다. 미리보기에 고정 대상·템플릿·deliveryId가 나온다. 상태 저장을 먼저 하고 기존 개인 우편과 공유하는 `PersonalMailQueueStorageLogic.Queue`를 호출한다. 동시 step은 CAS로 충돌 처리한다. QUEUED/COMPLETE는 큐 접수를 뜻하며 우편 수령 완료가 아니다. 기존 로그인·우편함·주기 갱신에서 배달하므로 즉시 화면 반영을 보장하지 않는다. 배달 전까지 템플릿 정의를 변경하지 않는다. 템플릿이 준비 시점과 달라지면 step을 거절한다.

UNKNOWN은 중단·불확실 결과다. reconcile은 현재 큐/보존 영수증에 동일 deliveryId가 있을 때만 해결한다. 기록이 없다는 이유로 재지급하지 않는다. retry는 명확히 큐 진입 전 실패한 FAILED_BEFORE_QUEUE에만 허용한다. 기록 보관 한도를 넘은 불확실 건은 문의 근거·게임 지급 기록과 함께 수동 조사한다. 중복 방지 영수증을 지우거나 다른 deliveryId로 우회 재시도하지 않는다.

## 게임 업무 제한·운영 역할

```text
opsrestrict <ProfileCode> read
opsrestrict <ProfileCode> MARKET 24 "case-id 확인된 사유"
opsrestrict <ProfileCode> MARKET 0 "case-id 해제 사유"
opsrole self OPERATIONS "출시 운영 담당 지정"
opsrole <UserId> READ "조회 담당자 지정"
opsrole <UserId> SUPPORT "문의 담당자 지정"
opsrole <UserId> REVOKE "담당 업무 종료"
```

게임 제한은 MARKET/SHOP/EQUIPMENT의 지정된 **신규 업무**에만 적용하며 0시간은 해제, 최대 720시간이다. 증거·사유를 남기고 재확인한다. 다른 인스턴스 정책 캐시는 최대 30초 뒤 반영된다. 유료 지급·정산·우편 수령·복구는 제한 대상이 아니다. 로그인 금지·강제 퇴장·플랫폼 제재 기능이 아니다.

고정 제작자 ProfileCode `QlJpXE`만 역할을 지정한다. 기본 고정 역할은 OPERATOR_READ/ACCOUNT_READ/SUPPORT_READ이며 변경 권한은 명시적으로 부여해야 한다. READ는 이 3개, SUPPORT는 SUPPORT_WRITE 추가, OPERATIONS는 문의 변경·개인/공용 우편·운영 플래그/공지/이벤트·게임 업무 제한을 추가한다. REVOKE는 명부 권한을 끈다. 고정 제작자는 조회 기본 역할이 남으며 그 역할 자체를 제거하려면 설정 변경 배포가 필요하다. 오래되거나 실패한 명부 읽기로 변경 권한을 인정하지 않는다. Maker의 개발 권한과 게시 권한은 다르다.

모든 명령은 기존 서버 허용 목록·권한·시도/결과 감사 경계를 통과한다. 감사 기록이 시작되지 않으면 명령을 실행하지 않는다. 콘솔 변경 명령은 같은 내용을 두 번 실행해 확인한다. 각 업무 자료에는 담당자·시각·사유/참조가 남는다. 감사 결과가 PENDING이면 실제 업무가 실패했다고 단정하거나 다시 지급하지 않는다.

## 감시·비용·보존

`LiveOpsObservationLogic`은 서버 응답을 메모리에 집계하고 5분마다 별도 운영 저장소에 기록한다. 요청마다 별도 DB 기록을 추가하지 않는다. 성공한 기존 UoW의 Resources/Inventory 전후 순변화만 경제 자료에 넣는다. 모든 지급 사건/재화 이동을 빠짐없이 담는 회계 원장이 아니며 플랫폼 결제 승인·환불 상태를 증명하지 않는다. 지급 문의는 기존 `accountinspect <ProfileCode> <purchaseId>` 및 서버 증거 조회와 대조한다.

창당 64개 응답 그룹·200개 계정·최근 경제 상세 20건·경제 경로 64개를 제한하고 생략 수를 표시한다. 종료 직전 창·저장 실패 후 서버 종료 표본은 손실될 수 있다. 관측 실패로 게임 저장 성공 여부를 바꾸지 않는다. 보존 표본은 30일 뒤 숨기고 전용 namespace에서 5분당 최대 20건씩 정리하므로 물리 삭제는 지연될 수 있다. 계정 DB·문의·감사 자료를 이 정리 루틴에서 삭제하지 않는다.

운영 조회 자체의 인증/감사와 네이티브 페이지 읽기도 DB 비용을 쓴다. 화면의 기존 저장 계측은 계측된 호출 범위이며 MSW 청구 크레딧/전 호출 총계가 아니다. 크레딧 잔액·플랫폼 장애·과금 한도는 공식 운영 도구에서 확인한다. 별도 외부 알림 서비스는 연결하지 않았으며, 콘솔/HTML 오류 집계를 점검하고 INCIDENT에 영향 대상·대응·해결을 기록한다.

운영 사건·일괄 작업·역할·제한은 별도 공용 운영 저장소에 기록된다. 사건/작업에는 자동 만료를 두지 않는다. 내보낸 계정 파일은 OS 접근 권한이 제한된 위치에 보관하고 필요가 끝나면 운영자가 삭제한다. 이 HTML은 파일 권한·디스크 암호화를 관리하지 않는다.

## 기존 기능 및 MSW 경계

공지·이벤트 일정·기능 차단/재개·공용 우편은 기존 운영 관리 탭과 명령을 그대로 사용한다. 데이터 정의/상점 가격 변경과 호환 롤백은 기존 카탈로그·배포 절차를 따른다. RELEASE 사건에 버전·검증 결과·공지/복구 참조를 남긴다. 원본 계정 JSON의 온라인 덮어쓰기, 플랫폼 결제 승인/환불, MSW 계정 제재, 서버 수명·세션 잠금·장애 강제 인계는 구현하지 않았다. 저장 복구는 기존 실패 차단·원본 보관·검증된 게임 복구 경로를 유지한다.

## 검증 범위

호스트: `tools/msw/tests/storage/liveops_expansion_regression.py`, `operator_account_inspection_regression.py`, `live_release_safety_regression.py`, `tools/msw/liveops/analysis.test.cjs`. 브라우저: `tools/msw/liveops/browser_test.cjs` (외부 임시 Playwright 설치 + 로컬 Edge 사용).

Maker에서는 실제 계정 목록·13도메인 상세 내보내기와 Navigate 이후 콘솔 결과를 확인한다. 런타임에서 발견한 빈 테이블 JSON 직렬화 실패는 기존 `CopyJsonSafe` 계약으로 수정하고 다시 검증한다. 게시 환경의 권한 명부·다중 인스턴스 전파·실제 결제·모바일 복사는 이 Maker 검증으로 대체하지 않는다. 최종 실행 결과는 [작업 기록](LiveOps_Expansion_Plan.md)에 남긴다.
