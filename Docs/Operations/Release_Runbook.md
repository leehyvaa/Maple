# DungeonExplorers 배포·복구 런북

## 배포 전 고정 순서

1. Maker Edit mode에서 workspace refresh
2. Build Error/Warning 0 확인
3. 신규 계정, 이전 버전 계정, 손상 payload, 중복 action, 재접속 계정 순서로 load
4. 수동 탐험, 자동 deadline/취소/완료, settlement, character job, snapshot match를 각각 실행
5. 정적 검증 스크립트와 전체 GDD 추적 검사를 통과
6. 서버 positive log와 payload/Credit 측정 기록
7. Play stop 후 Timer/Event MemoryLeak 0 확인

## 저장 장애

- 부분 성공이면 성공 key를 재기록하지 않고 dirty generation을 유지한다.
- schema가 없거나 손상된 payload는 기본값으로 덮어쓰지 않고 save를 차단한다.
- settlement는 operation ID로 마지막 미완료 단계부터 재개한다.
- 자동 탐험은 UTC deadline을 저장하며 Timer가 아니라 login/query/claim에서 READY로 전이한다.
- 이전 UserId 저장은 첫 로그인에서 ProfileCode 저장소로 복사하고 원본은 자동 삭제하지 않는다.

## 챔피언십·연맹 장애

- 진행 중 Run과 등록 snapshot의 ruleVersion은 변경하지 않는다.
- snapshot pool 장애는 개인 8-key 저장을 롤백하거나 수정하지 않는다.
- 연맹 보상은 사용자별 claim을 독립 재시도하며 전역 ACID/exactly-once를 주장하지 않는다.
- ranking은 정확한 순위 보상 대신 확정된 score 구간 보상을 사용한다.

## 보안·개인정보

- RPC는 sender, PlayerComponent.UserId, ProfileCode ownership, state, version, action ID를 검증한다.
- client에는 private UserId, DataStorage key, seed, 미발견 정보, 전체 장비 내부값을 보내지 않는다.
- 로그에 ProfileCode, token, 전체 save JSON을 남기지 않는다.
- 출시 전 모든 Server RPC에 component rate limit이 적용됐는지 확인한다.

## 예산

| 항목 | 상한 |
|---|---:|
| 단일 전체 save payload | 32,768 bytes |
| replay cue | 1,200 |
| DecisionTrace | 128 |
| simulation step | 256 |
| RPC/초 | 8 |
| save retry | 3 |

PC/mobile 가독성, SafeArea, focus order, 색각 비의존 표현과 장시간 Private Release soak를 출시 전 확인한다.
