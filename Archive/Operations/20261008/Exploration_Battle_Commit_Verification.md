# 전투 확정·재접속 재생·자동→수동 전환 검증

검증일: 2026-09-14. 환경: 호스트 프로젝트와 연결된 MSW Maker 개발 저장소. 배포 서버 검증 기록이 아니다.

## 구현 계약

- 서버가 전투 결과와 공개 재생 데이터를 저장한 뒤 클라이언트에 응답한다. 저장 실패 시 성공 결과와 재생 데이터를 공개하지 않고 변경을 되돌린다.
- 미확인 전투는 재접속 시 저장된 재생 데이터를 처음부터 재생한다. 재생 확인은 대기 표시만 해제하며 피해·보상을 다시 적용하지 않는다.
- 새 자동 탐험은 서버 시뮬레이터의 행동 단위로 진행하고 체크포인트를 저장한다. 미확인 전투가 있으면 다음 행동을 막는다. 접속 종료 또는 탐험 화면 이탈 중에는 마지막 저장 지점에서 대기한다.
- 지도와 전투 화면의 수동 전환 버튼이 같은 서버 명령을 사용한다. 전투 중 요청은 저장해 두었다가 재생 확인 후 처리한다. 다른 수동 탐험이 이미 진행 중이면 요청을 거절한다.
- 인계는 `PendingJobs`, `ActiveRun`, `Characters`를 함께 저장한다. 리그는 `League`도 포함한다. 탐험 ID·진행 상태·체력·게이지·고정 입력을 유지하며 입장 비용을 다시 받지 않는다.
- 기존 비실시간 자동 작업과 챔피언십의 일괄 시뮬레이션 경로는 유지한다.

## Maker 실측

화면 진입에는 `Navigate`를 사용했고, 스크립트 실행마다 normal 로그를 확인했다. 화면 소유권은 `TRANSITION_DONE`으로 판정했다.

| 시나리오 | 확인 결과 |
|---|---|
| 체크포인트 분할 저장 | 300,000바이트 한글 문자열을 2개 청크로 저장·복원하여 원문 일치 확인 후 테스트 키 삭제 |
| 자동 탐험 완료와 정산 | 실제 자동 행동 저장과 완료 후 정산 저장 성공. 정산 요약의 빈 테이블 직렬화 오류를 수정한 뒤 같은 저장 작업에서 정산 재개 성공 |
| 전투 도중 수동 전환 | 실제 전투 화면 버튼 이벤트로 요청. 전환 예약만 먼저 저장되고 전투 종료 전 인계되지 않음 |
| 전투 중 종료·재시작 | Maker stop→play 후 부트스트랩이 같은 미확인 전투를 다시 열었으며 전환 예약도 유지 |
| 재접속 전후 전투 일치 | 클라이언트 재생 데이터 전체를 캡처하고 객체 키 순서를 정규화해 비교. **141개 cue를 포함한 전체 데이터가 동일** |
| 재생 완료 후 인계 | 같은 탐험 ID로 3개 저장 도메인 커밋 성공, 수동 지도 진입 확인 |
| 인계 후 수동 진행 | 실제 `WAIT` 요청 성공, 수동 버전 1440→1441 저장 |
| 마지막 수정 후 재검증 | refresh→build→play 후 수동 지도를 다시 열어 동일 run ID와 version=1441 복원 확인. 이후 stop |

검증 탐험 ID는 `auto:c6080fcfc4e64d2baafeb3d446ce13c8`이다. 재접속 시 재생 초기화 경로에서 새 `REPLAY_BEGIN`이 발생했다. 관찰 스크립트가 실행될 때에는 이미 cueIndex=87까지 진행했으므로, 스크립트로 첫 프레임을 관찰했다는 의미는 아니다.

주요 실제 로그:

```text
DE-AUTO LIVE_COMMITTED command=AUTO_TAKEOVER run=auto:c6080fcfc4e64d2baafeb3d446ce13c8 version=11
CHK REJOIN battle=auto:c6080fcfc4e64d2baafeb3d446ce13c8:1 requested=true cueIndex=87
DE-PH3 ATOMIC_SAVE_ATTEMPT reason=AUTO_TAKEOVER bytes=228541 byKey=PendingJobs:28094,ActiveRun:159637,Characters:40810
DE-PH3 ATOMIC_SAVE_OK reason=AUTO_TAKEOVER keys=3 dirtyAfter=true
DE-AUTO TAKEOVER_COMMITTED run=auto:c6080fcfc4e64d2baafeb3d446ce13c8 version=1440
DE-AUTO UI_TAKEOVER_COMPLETE run=auto:c6080fcfc4e64d2baafeb3d446ce13c8
CHK FINAL_RESTORED screen=MANUAL_DUNGEON run=auto:c6080fcfc4e64d2baafeb3d446ce13c8 version=1441 liveJob=
```

최종 Maker build 로그: 오류 **0**, 경고 **16**. 마지막 플레이에서 수집한 normal 로그 587건의 오류는 **0**이다. 시작 시 자동 시뮬레이터 smoke도 `ok=true replayMatch=true`를 기록했다. 경고나 교차 스크립트 참조 Info가 없다는 주장은 하지 않는다.

## 초기 구현 회귀 테스트

다음 Python 회귀 테스트의 합계 **60개 통과**. 새 전투·인계 테스트는 실제 mLua 메서드를 실행하되 저장소와 시뮬레이터 경계에 제어 가능한 대역을 사용한다. 따라서 Maker 실측과 구분한다.

| 경로 (`tools/msw/tests/` 기준) | 통과 수 |
|---|---:|
| exploration/manual_command_response_regression.py | 11 |
| exploration/live_auto_checkpoint_regression.py (`LiveAutoCheckpointRegression`) | 6 |
| ui/live_auto_replay_ui_regression.py | 4 |
| exploration/auto_decision_cache_regression.py | 4 |
| exploration/minigame_persistence_regression.py | 6 |
| storage/active_run_integer_boundary_regression.py | 5 |
| ui/ui_request_ownership_regression.py | 7 |
| league/manual_claim_recovery_regression.py | 5 |
| exploration/gameplay_domain_review_exploration_projection_regression.py | 1 |
| lifecycle/growth_settlement_review_regression.py | 4 |
| exploration/exploration_journal_regression.py | 7 |

주요 새 검증은 반복 재접속·중복 요청의 재시뮬레이션 차단, 잘못된 전투 ID·소유자·버전 거절, 저장 실패 시 결과 비공개와 롤백, 마지막 전투 확인 후 정산, 인계 원자성, 리그 모드와 잠금의 동시 변경, 클라이언트 응답 대기 중 재생 확인 유실 방지다.

## 검증 범위와 운영 조건

- 실제 반복 재접속 전투 검증은 새 자동 탐험에서 수행했다. 수동 전투 재접속과 리그 인계의 상세 실패 분기는 회귀 테스트로 검증했다.
- 배포 환경의 다중 기기·다중 인스턴스 장애 주입 및 부하 시험은 수행하지 않았다.
- 수동 전투 저장 레코드는 290,000바이트, 자동 체크포인트는 청크당 280,000바이트·최대 8개 제한을 둔다. 초과하면 저장 실패로 진행을 막는다.
- 불변 데이터 저장 직후 소유 참조 커밋 전에 서버가 종료되면 참조 없는 저장 키가 남을 수 있다. 진행 결과로 사용하지 않으며 자동 청소 작업은 이번 범위에 포함하지 않았다.
- Maker 개발 저장소에는 인계 후 수동 진행을 확인한 테스트 탐험이 남아 있다. 최종 상태는 위 로그의 version=1441이며 Maker는 편집 모드로 반환했다.

## 함께 갱신한 문서

`GameDesignDocument.md`, `Architecture_Guide.md`, `StateMachine_Matrix.md`, GDD 부록 `02_DB_Table_Spec`, `03_API_List`, `06_Auto_Exploration_AI`, `07_Screens_User_Flows`, `16_UI_Implementation_Spec`, `17_Runtime_Implementation_Contract`, `18_Technical_Design_Document`의 구현 계약을 갱신했다. 데이터 편집 안내에는 추가 변경이 필요한 충돌이 없었다.

## 후속 코드리뷰와 수정 (2026-09-14)

| 문제 | 수정 |
|---|---|
| 자동 ACK 실패 후 완료 표시를 버려 재생도 다음 진행도 막힘 | 완료 ID 유지, 2/4/8초 간격으로 최대 3회 서버 재조회 후 ACK 재전송. 조회만으로 실패 횟수를 초기화하지 않음 |
| 수동 ACK 실패 후 pending 전투가 있는 지도에 머무름 | ManualRunDetail로 저장된 재생을 다시 조회 |
| 요청 처리 중 누른 수동 전환이 무시됨 | 전환 의도를 보관하고 진행 중 요청이 끝난 뒤 전송 |
| 모든 행동 저장에 과거 전투 이력이 반복 포함됨 | 이력과 진행 상태를 분리하고 새 전투가 생길 때만 이력을 재저장. 기존 인라인 저장도 복원 |
| 큰 자동 정산 상세가 키당 300000바이트 한도를 넘음 | 290000바이트 초과 기록에 분할 저장과 manifest 적용. 로드·보존 기간 정리도 함께 처리 |
| 전투 원문의 빈 선택 테이블과 잘못된 명령 JSON이 예외를 유발함 | 크기 검사 전 JSON-safe 정규화, 입력 JSON decode 보호와 타입 검증 |

전체 관련 회귀 테스트를 다시 실행해 **78개 통과**했다. 기존 표에서 manual_command_response는 12개, live_auto_checkpoint는 11개, live_auto_replay_ui는 10개로 늘었으며, 새 `storage/exploration_checkpoint_archive_regression.py` 6개를 추가했다. 다른 테스트 수는 동일하다. 실패 저장·이전 참조 보존·구형 인라인 이력 이관·누락 청크·대형 기록·청크 삭제 실패 재시도·JSON 오류·요청 대기 중 전환·수동 ACK 실패를 확인한다.

이번 Maker 실측은 일반 탐험 상태를 바꾸지 않는 별도 테스트 저장 키와 실제 UI 컨트롤러를 사용했다. 대형 정산 기록 테스트에서 발견한 체크포인트 코덱 schemaVersion 불일치는 원본 archive를 schemaVersion=1 봉투에 담도록 수정한 뒤 재검증했다. 최종 테스트 키는 삭제했다.

```text
DE-AUTO ARCHIVE_CHUNKED job=review-ec8ee1ae5fb540788904b501c950b7e6 chunks=2
REVIEW ARCHIVE saved=true code=OK equal=true cleanup=true
REVIEW CHECKPOINT saved=true code=OK reused=true detached=true cleanup=true
REVIEW UI queued=true recovery=DETAIL phase=LOADING:BATTLE_RECOVERY
REVIEW RESTORED screen=MANUAL_DUNGEON run=auto:c6080fcfc4e64d2baafeb3d446ce13c8 version=1441
```

최종 build 748건 중 오류 0·경고 16, 마지막 normal 로그 593건 중 오류 0. UI 큐 검증은 현재 요청을 대기 상태로 설정한 뒤 실제 Send 메서드가 의도를 보존하는지 확인한 것으로, 마우스 클릭이나 전체 장애 시나리오를 실측했다는 의미는 아니다. 실제 저장 테스트는 300000바이트 한글 본문을 포함한 정산 기록의 분할 저장·복원·삭제 및 전투 이력 참조 재사용을 확인했다.

운영 한계는 남아 있다. 진행 상태의 행동별 저장은 계속 필요하므로 실제 동시접속 규모에서 저장 크레딧과 RPC 부하를 측정해야 한다. 분할 기록의 최대 8개 청크 제한, 참조 없는 기록의 자동 청소 미구현, 배포 환경 다중 인스턴스 장애 시험 미수행도 유지된다. 이번 리뷰는 이 범위의 무결성을 보장한다고 주장하지 않는다.

리뷰 수정과 함께 Architecture_Guide, 부록 02와 16, 이 검증 기록을 갱신했다. 기획 의도·보상 정책·전투 판정 규칙의 변경은 없다.
