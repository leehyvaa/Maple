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

## 2026-07-26 평지 전투 4차 기록 정정 및 5차 cue 예산 마감

4차 기록의 `#cues=512`는 의도된 규칙 변경이 아니라 **상한 포화로 인한 cue 유실(5차에서 수정)**이었다. 서버 계산상 몬스터가 사망했지만 후반 `DAMAGE`·사망·종료 cue가 조용히 버려져 지문의 피해 합계가 `0:0`으로 고정되었다. 5차에서는 이동 cue를 구간 요약으로 바꾸고, 모든 드롭을 계측·로그·게이트 실패로 승격했다.

### Maker 실기 및 진단 결과

| 검증 항목 | 결과 | 근거 |
|---|---|---|
| 몬스터 전투 표시 | 합격 | 4차 실제 수동 전투에서 공격 모션·피해 숫자·사망·승패를 완주한 증거(`REPLAY_VISUAL_COMPLETE winner=PARTY tick=143`)를 유지한다. 5차에서는 새 `PATROL_BEGIN`/집계 이동 cue를 포함한 합성 완전 리플레이를 실제 클라이언트에서 재생해 `REPLAY_VISUAL_COMPLETE winner=PARTY tick=100`, runtime Error/Warning 0을 확인했다. |
| 빠르게 넘기기 | 합격 | 실제 ClientOnly `Skip()` 호출이 남은 terminal cue를 `damage=1 death=1 end=1`로 모두 적용하고 `REPLAY_COMPLETE tick=100 winner=PARTY`로 종료했다. |
| cue 드롭 음성 테스트 | 합격 | `MAX_CUES=32` 임시 실행에서 `CUE_BUDGET_EXHAUSTED`, `dropped=71`, `budgetOk=false`가 발생해 게이트 대상이 됨을 확인하고 512로 원복했다. |
| 순찰 cue 예산 | 합격 | per-tick `PATROL_STEP`을 제거하고 `PATROL_BEGIN` 1회 + 4틱 간격 집계 이동 cue로 전환했다. 30틱 계약 테스트는 모든 시나리오에서 한도 이하였다. |
| 피해 cue 보존 | 합격 | 대표 5시나리오 모두 `damageCues == damageEvents`, `dropped=0`, `budgetOk=true`; 권위 피해 합계도 0이 아니다. |
| 첫 교전 시간 | 합격 | `PATROL_SPEED_PER_TICK=240`에서 일반/보스 37틱, 라이벌 25틱으로 목표 25~40틱을 충족했다. |
| Maker Build | 합격 | Stop → Refresh 후 Build Error 0, Warning 0. |
| Maker Runtime | 합격 | 서버 권위 5시나리오와 ClientOnly 일반 재생/Skip 완료 후 Error 0, Warning 0. |

### 5차 재측정

`simRuleVersion=headless-maple-flat-xbox-v5`, `sourcePin=ce3019785aa05fce10100110d9cc11e24947706d7aac3869947d13f2e69b6a2f`

| 시나리오 | 첫 WINDUP | 종료 tick | cue 수 | 파티 가한 피해 | 파티 받은 피해 | 승자 |
|---|---:|---:|---:|---:|---:|---|
| MIXED_ATTRIBUTES | 37 | 64 | 102 | 556 | 32 | PARTY |
| TEMP_REDUCTION | 37 | 64 | 101 | 572 | 25 | PARTY |
| BOSS | 37 | 101 | 169 | 857 | 75 | PARTY |
| MANY_UNITS | 37 | 67 | 147 | 859 | 76 | PARTY |
| RIVAL | 25 | 58 | 122 | 565 | 57 | PARTY |

최대 cue 수는 169로 `MAX_CUES=512`의 60% 목표인 307보다 낮다. 기대 지문 파일의 갱신 사유는 `5차 cue 예산 수정 및 지문 권위 집계 전환`이며, 지문은 cue 합산이 아니라 `RunBattle`의 권위 피해·방어·회복·처치 집계를 사용한다.

### 게이트 음성 테스트

- 런타임 권위 피해 필드를 임시로 `556 → 557` 변경했을 때 `FINGERPRINT_MISMATCH:MIXED_ATTRIBUTES`로 차단됨을 확인하고 원복했다.
- `MITIGATION_PERCENT`를 임시로 `35 → 36` 변경했을 때 `SOURCE_PIN_PROPERTY_STALE`와 `RUNTIME_LOG_STALE`로 차단됨을 확인하고 원복했다.
- `MAX_CUES=32` 임시 실행에서 드롭 로그와 `budgetOk=false`를 확인하고 CSV를 512로 원복했다.

## 2026-07-26 평지 전투 6차 잔여 정리

6차는 시뮬레이션 행동을 바꾸지 않고 순찰 계약 테스트, 첫 교전 회귀 창의 데이터 소유권, v4 cue 호환 근거만 정리했다. `simRuleVersion=headless-maple-flat-xbox-v5`, `sourcePin=1bfc4a807f2e070ac3cb52592a35cee86d327f4c47709833e7d4994aa95b1296`으로 재고정했으며, 5개 기대 지문은 5차 값과 모두 동일하다.

### 자동·계약 검증

| 항목 | 결과 | 근거 |
|---|---|---|
| 공간 카탈로그 | 합격 | Maker Play 부팅 로그 `SPATIAL_CATALOG_READY rules=24 weapons=13`; 매니페스트와 CSV가 모두 24행이다. |
| 순찰 1틱 상한 | 합격 | `patrolStepSafe=true`; 이동량이 `PATROL_SPEED_PER_TICK` 이하이다. |
| 순찰 누적 스텝 | 합격 | `patrolStepInterval=true`; 4틱 이동량이 0보다 크고 `PATROL_SPEED_PER_TICK × PATROL_STEP_INTERVAL_TICKS` 이하이며, 호출 후 `patrolElapsedTicks=nil`이다. |
| 순찰 경계 clamp | 합격 | `patrolClamp=true`; 4틱 누적 이동이 양쪽 내부 마진을 넘지 않고 경계에서 방향을 반전한다. |
| 첫 교전 창 | 합격 | CSV의 `FIRST_WINDUP_TICK_MIN=25`, `FIRST_WINDUP_TICK_MAX=40`을 읽어 `windupWindow=true`; 일반/보스 37틱, 라이벌 25틱이다. |
| cue 예산 | 합격 | 결정론 5시나리오 모두 `dropped=0`, `budgetOk=true`; 최대 169 cue이다. |
| 지문 불변 | 합격 | MIXED_ATTRIBUTES, TEMP_REDUCTION, BOSS, MANY_UNITS, RIVAL의 지문 5건이 5차와 동일하다. |

### Maker 실기 근거 구분

| 차수·근거 | 검증 범위 | 결과 |
|---|---|---|
| 4차 실제 수동 전투 | 서버 응답으로 받은 실제 전투 리플레이의 공격·피해·사망·승패 화면 재생 | 기존 실제 관찰 근거를 유지한다. |
| 5차 합성 완전 리플레이 | 신규 cue 스키마와 `Skip()` terminal cue 경로를 클라이언트에서 고립 검증 | 합성 근거로만 유지하며 실제 서버 전투 근거로 표기하지 않는다. |
| 6차 실제 수동 전투 | 새 Play 세션에서 서버 전투 생성 → 클라이언트 재생 → 지도 복귀 | `BATTLE_DONE cues=244 dropped=0 budgetOk=true`, `REPLAY_VISUAL_COMPLETE winner=PARTY tick=95`를 확인했다. 공격 모션·피해·사망·승패가 재생됐고 집계 이동 cue 사이의 화면 이동은 보간되어 계단식 순간이동이 보이지 않았다. |
| 6차 실제 빠르게 넘기기 | 실제 서버 전투 결과의 재생 시작 직후 `Skip()` | `BATTLE_DONE cues=317 dropped=0 budgetOk=true`, `REPLAY_SKIP_APPLIED damage=25 death=2 end=1`, `REPLAY_COMPLETE tick=144 winner=PARTY`를 확인했다. 지도 복귀 후 소대 HP는 서버 정산이 반영된 74%였다. |
| 6차 보스·라이벌 | 실제 mLua 결정론 진단의 BOSS/RIVAL 서버 시뮬 완주 | BOSS는 `endTick=101 cues=169`, RIVAL은 `endTick=58 cues=122`; 둘 다 `dropped=0`, `budgetOk=true`, winner=PARTY이다. 클라이언트 연출 근거는 4차 실제 전투 및 6차 일반 전투와 구분한다. |

Task 3의 v4 `PATROL_STEP`은 수동 진행 런에는 저장되지 않지만, `schemaVersion=2`인 v4 자동 탐험 리플레이 아카이브에는 남을 수 있어 2026-Q4 `LEGACY_CODEC_SUNSET` 창까지 클라이언트 호환 분기를 유지한다. v5 서버는 `PATROL_BEGIN`과 집계 `MOVE_SAMPLE`만 발행한다.
