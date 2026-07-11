# M2 잔여 Release 작업 구현·검증 보고서

## 완료한 구현

### Phase 9 실제 Player payload / RPC / 시설 UI

- PendingJobs 플레이어 저장 키 안에 lifecycle 상태를 통합했다.
- 시설 scout, clinic, academy 레벨과 7종 작업 상태를 계정별로 저장한다.
- 작업 시작 비용은 PlayerResourceComponent의 operation ID 기반 골드 차감과 연결했다.
- 작업 수령은 CharacterDataComponent에 반영되고 PendingJobs와 함께 8-key transaction으로 저장된다.
- GetLifecycle, StartLifecycleJob, ClaimLifecycleJob, UpgradeLifecycleFacility RPC와 개별 rate limit을 추가했다.
- M2LifecycleUI에서 시설 강화, 스카우트, 치료, 훈련, 승급, 완료 작업 수령을 실행할 수 있다.

검증:

- GetLifecycle RPC 성공
- SCOUT 작업 시작 RPC 성공
- 8-key 저장 성공
- 총 payload 22,105 bytes / 상한 32,768 bytes

### Phase 12~14 공유 저장·연맹·시즌

- Maker는 메모리 fallback, Private Release는 GlobalDataStorage를 사용한다.
- 공개 소대는 DataStorageKeyInfo의 PublicSnapshot 태그로 저장·조회한다.
- 공개 payload에서 private UserId, storage key, seed를 제거한다.
- 연맹 생성은 연맹 record와 member record를 transaction으로 기록한다.
- 연맹 기여와 시즌 등록은 UpdateAndWait CAS, 최대 3회 재시도를 사용한다.
- 운영 메뉴의 연맹·챔피언십 화면을 실제 Player RPC에 연결했다.
- Private Release 접속자 수와 다중 사용자 준비 상태를 자동 로그로 남긴다.

Maker fallback 검증:

- PublishSnapshot 성공
- QueryEndgame 성공
- CreateAlliance 성공
- DonateAlliance 성공
- RegisterSeason 성공

### 30분 soak

- 실제 Maker Play 경과 30분
- heartbeat 31회
- runtime Error 0
- payloadOk=true
- 종료 타이머 cleanup=true
- heartbeat는 DataStorage를 호출하지 않는다.

합격 로그:

M2-SOAK PASS minutes=30 heartbeats=31 payloadOk=true timerCleanup=true

### PC / mobile QA 자동화

- 6개 주요 UI 파일의 버튼 71개를 검사했다.
- 모든 버튼 최소 터치 영역을 88 x 88 이상으로 보정했다.
- 일반 패널 alpha 1, 의도적 Dim/Loading/Submit 오버레이만 예외로 허용했다.
- UIBuilder lint와 별도 정적 QA를 통과했다.
- PC 실측: 1920 x 1080, landscape=true, UI root 6/6.
- 모바일 접속 시 M2ClientDeviceQALogic이 실제 ScreenWidth, ScreenHeight, platform, root 상태를 자동 기록한다.

PC 합격 로그:

M2-DEVICE-QA platform=PC screen=1920x1080 landscape=true uiRoots=6/6 minTouchTarget=88 anchorStrategy=true

## 외부 환경에서만 확정 가능한 항목

다음 두 항목은 Maker MCP 단일 계정 환경에서는 실제 합격 처리가 불가능하다.

1. Private Release에 서로 다른 계정 2개 이상 동시 접속
2. 실제 모바일 단말 또는 Maker Galaxy S10+ simulator 육안 가독성

구현과 자동 로그는 완료했다. 최종 절차는 M2-Private-Release-Matrix.md를 따른다.

## 최종 자동 감사

- Maker build Error: 0
- 최종 PC runtime Error: 0
- Release static audit: OK
- server RPC count: 21
- UI static QA: OK
- UserDataSet pair audit: OK
- Timer cleanup audit: OK
- 민감 로그 audit: OK
