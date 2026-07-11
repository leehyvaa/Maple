# DungeonExplorers M2 Private Release 검증 매트릭스

## 환경 경계

- Maker Play의 저장소는 Release와 분리된다.
- Private Release의 공개 소대, 연맹, 시즌은 GlobalDataStorage를 사용한다.
- 공개 payload에는 UserId, ProfileCode 원문, DataStorage key, 전투 seed를 포함하지 않는다.
- 다중 사용자 합격은 같은 Private Release에 서로 다른 계정 2개 이상이 동시에 접속해야 확정한다.

## 자동 검증

| 항목 | 합격 로그 |
|---|---|
| 환경 감지 | M2-PRIVATE_RELEASE USER_MATRIX, durableSharedStorage=true |
| 2인 이상 접속 | connected=2 이상, multiUserReady=true |
| 소대 공개 | 두 계정 모두 PublishSnapshot 성공 |
| 상대 조회 | 각 계정이 자기 snapshot을 제외한 상대 snapshot을 1개 이상 조회 |
| 개인정보 제거 | privateUserId와 storageKey가 빈 문자열 |
| 연맹 CAS | 동시 기여 후 금고 합계가 유실 없이 증가, CAS 재시도 3회 이하 |
| 시즌 중복 등록 | 같은 operation ID 재전송 시 duplicate=true |
| Maker/Release 격리 | Maker에서 만든 연맹과 snapshot이 Release 조회에 나타나지 않음 |

## 수동 실행 순서

1. Private Release를 만들고 계정 A와 B로 접속한다.
2. 두 계정에서 운영 메뉴 → 연맹 → 소대 공개를 누른다.
3. 공개 소대 조회에서 서로의 소대가 보이는지 확인한다.
4. 계정 A가 연맹 창설, A와 B가 동시에 연맹 기여를 실행한다.
5. 두 계정에서 이번 주 챔피언십 등록을 실행한다.
6. 서버 로그에서 원문 ProfileCode, UserId, 전체 저장 JSON이 출력되지 않았는지 확인한다.
7. 30분 이상 유지 후 M2-SOAK PASS와 runtime Error 0을 확인한다.

## 현재 자동화 한계

Maker MCP 단일 Play Test는 실제 서로 다른 계정 두 개를 만들 수 없다. 코드, Maker fallback, RPC, CAS 경로는 자동 검증하고 connected>=2와 Release 공유 저장 교차 조회만 Private Release에서 최종 확정한다.
