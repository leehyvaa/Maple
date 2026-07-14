# DungeonExplorers Private Release 검증 매트릭스

## 환경 경계

- Maker Play의 저장소는 Release와 분리된다.
- Private Release의 공개 소대, 이적시장, 연맹, 챔피언십은 GlobalDataStorage를 사용한다.
- 공개 payload에는 UserId, ProfileCode 원문, DataStorage key, 전투 seed를 포함하지 않는다.
- 다중 사용자 합격은 같은 Private Release에 서로 다른 계정 2개 이상이 동시에 접속해야 확정한다.

## 자동·로그 검증

| 항목 | 합격 조건 |
|---|---|
| 환경 감지 | durable shared storage가 Release에서 활성화됨 |
| 2인 이상 접속 | connected=2 이상, multi-user ready |
| 소대 공개 | 두 계정 모두 snapshot 게시 성공 |
| 상대 조회 | 각 계정이 자기 snapshot을 제외한 상대 snapshot을 1개 이상 조회 |
| 개인정보 제거 | privateUserId와 storageKey가 빈 문자열 |
| 연맹 CAS | 동시 기여 후 금고 합계 유실 없음, 제한된 재시도 안에 성공 |
| 챔피언십 중복 등록 | 같은 operation ID 재전송 시 duplicate 처리 |
| 이적시장 경쟁 | 동시 입찰의 listing version 직렬화, outbid 환불과 낙찰 인계 멱등 적용 |
| Maker/Release 격리 | Maker의 공유 상태가 Release 조회에 나타나지 않음 |

## 수동 실행 순서

1. Private Release를 만들고 계정 A와 B로 접속한다.
2. 두 계정이 탐험을 시작해 서로의 공개 소대가 경쟁 소대로 보이는지 확인한다.
3. 계정 A가 연맹을 창설하고 A와 B가 동시에 기여·채팅·공동 던전 행동을 실행한다.
4. 두 계정이 메이저/마이너 챔피언십에 등록해 예선부터 결승까지 대진과 보상이 일관적인지 확인한다.
5. 같은 이적시장 매물에 동시에 입찰하고 환불·낙찰·우편 알림을 확인한다.
6. 서버 로그에 원문 ProfileCode, UserId, 전체 저장 JSON이 없는지 확인한다.
7. 30분 이상 유지 후 runtime Error 0과 timer/event leak 0을 확인한다.

Maker MCP 단일 Play Test는 실제 서로 다른 계정 두 개를 만들 수 없다. 단일 계정 경로와 생성 상대 fallback은 Maker에서 확인하고, 공유 저장 교차 조회·동시성은 Private Release에서 최종 확정한다.
