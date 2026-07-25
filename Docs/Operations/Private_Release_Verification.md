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

## 2026-07-26 평지 전투 4차 마감 검증

### Maker 실기 결과

| 검증 항목 | 결과 | 근거 |
|---|---|---|
| 몬스터 노드 전투 | 합격 | 기존 저장 데이터 로그인 후 수동 탐험을 재개해 좌측 파티 등장, 서버 판정 리플레이 20Hz, 접근·공격·승패를 실제 Play로 완주. `REPLAY_VISUAL_COMPLETE winner=PARTY tick=143`, runtime Error/Warning 0 |
| 첫 순찰 순간이동 방지 | 합격 | 실제 mLua 진단의 `initialNoDetect=true`, `patrolStepSafe=true`, `detectedAfterPatrol=true`; 첫 순찰 변화량이 `PATROL_SPEED_PER_TICK` 이하 |
| 라이벌 좌우 배치 | 합격 | 실제 mLua `RIVAL` 시나리오가 좌/우 대칭 스폰을 지문에 포함하고 2회 동일 종료 |
| 도발 | 합격 | 실제 mLua 계약 테스트 `taunt=true`, `expiry=true`, `tauntInside=true`; 박스 안 락 대상 우선 및 만료 후 최근접 복귀 |
| 순간이동 | 합격 | 권위 좌표 cue 경로(`TELEPORT`, `Y_OFFSET`)와 이동 직후 재타겟 계약을 실제 mLua 진단으로 확인 |
| 원거리 투사체 | 합격 | 실제 mLua 계약 테스트 `projectileHit=true`, `projectileReplacement=true`, `projectileMiss=true`; 착탄 박스 재판정과 원 대상 사망 대체 타격 확인 |
| 클라이언트 무권한 | 합격 | Play 화면은 서버 cue 스트림만 재생했고 `ATTACK_BOX`는 클라이언트 타겟 선정 입력으로 사용하지 않음. 결과는 서버 종료 cue의 `winner=PARTY`, `tick=143` 그대로 완료 |
| 구버전/기존 저장 진입 | 합격 | 기존 저장 데이터로 본부 로그인, 진행 중 수동 탐험 재개, 몬스터 전투 진입·복귀까지 정상. 리플레이 schemaVersion 2 미만은 결과 요약 경로 유지 |
| Maker Build | 합격 | Stop → Refresh 후 Error 0, Warning 0 |
| Maker Runtime | 합격 | 수정 후 동일 전투 재실행 Error 0, Warning 0 |

실기 중 최초 실행에서 `ATTACK_BOX` cue를 일반 공격 cue로 재생해 `ClearUnitMotionTimer`에 nil unitId가 전달되는 결함을 발견했다. `ATTACK_BOX`를 권위 판정 증거 전용 cue로 분리하고 타이머 API에 nil/초기화 방어를 추가한 뒤 같은 경로를 재실행해 오류 0을 확인했다.

### 결정론 지문

`simRuleVersion=headless-maple-flat-xbox-v4`, `sourcePin=32545d15c7fea0670201247d45c66a60d205afbf16127dc0c0fa5e38e1935696`

| 시나리오 | 3차 지문 | 4차 지문 | 승자/종료 tick |
|---|---|---|---|
| MIXED_ATTRIBUTES | `PARTY:37:14:3:0:123:8:0:596` | `PARTY:111:15:3:0:512:9:0:0` | PARTY / 111 |
| TEMP_REDUCTION | `PARTY:37:14:3:0:123:8:0:593` | `PARTY:111:15:3:0:512:9:0:0` | PARTY / 111 |
| BOSS | `PARTY:71:20:3:0:188:8:0:920` | `PARTY:140:22:3:0:512:9:0:0` | PARTY / 140 |
| MANY_UNITS | `PARTY:65:22:3:0:212:8:0:921` | `PARTY:139:24:3:0:512:9:0:0` | PARTY / 139 |
| RIVAL | 해당 없음 | `PARTY:97:15:3:0:512:9:0:0` | PARTY / 97 |

종료 tick과 cue 수 변화는 좌우 대칭 스폰·실제 순찰 구간·착탄 박스 재판정·박스 내 스킬 선택자 도입에 따른 의도된 규칙 변경이다. 기대 지문 파일의 `reason`에 같은 근거를 기록했다.

### 게이트 음성 테스트

- 기대 지문 1건을 임시 변경했을 때 `FINGERPRINT_MISMATCH:MIXED_ATTRIBUTES`로 차단됨을 확인하고 원복했다.
- 런타임 로그 버전을 임시 변경했을 때 `RUNTIME_LOG_STALE:CURRENT_METADATA`로 차단됨을 확인하고 원복했다.
