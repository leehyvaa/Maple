# DungeonExplorers Private Release 검증 매트릭스

> 현행 코드 연결(2026-09-11): [전투·UI 병합 검증](Develop_UI_Merge_Verification_20260911.md)을 우선 확인한다. 아래 날짜별 실행 결과는 당시 이력이며 전투 버전·지표·통과를 현재 코드의 새 실행 근거로 사용하지 않는다. Private Release 미실행 항목은 여전히 별도 검증 대상이다.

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

## 2026-09-08 통합 후 추가 필수 검증 (미실행)

아래는 실제 게시 환경에서 수행할 항목이며 완료 기록이 아니다. Maker 통합 검증의 거래소 조회 OK와 우편함 `FEATURE_DISABLED`, 아카이브 메모리 대역 결과는 [통합 기록](UI_Branch_Merge_Verification_20260908.md)을 따른다.

| 영역 | 합격 조건 |
|---|---|
| 시장 재시도·용량 | 같은 action ID의 매물/금액 변경 거부, 차감 전 용량 초과의 무차감, 차감 후 응답 유실·재접속의 단일 COMMITTED/COMPENSATED 종결 |
| 시장 ACK·방출 | 전역 결정→로컬 저장→ACK 단계별 중단 후 중복 환불 없음, 확정 outbox로 방출 활성화 복구, 고아 RELEASE_PENDING 정리 |
| 유료 영수증 | 실제 플랫폼 콜백 재전달·응답 유실·재접속에서 Resources/PlayerCore/영수증 3-key 일관성, 중복 지급 없음 |
| 챔피언십 아카이브 | 실제 DataStorage manifest+조각 원자 저장, 다른 인스턴스 조회·재시작 복원, 누락/경합/손상 거부 및 실제 용량·지연 측정 |
| LiveOps | 인스턴스 간 revision 방송, 알림 병합, 알림 유실 뒤 30초 재조회 복구, 실패 시 마지막 정상값 유지 |
| 운영 권한 | 일반 계정의 운영 명령·타인 Bridge 요청 거부, 실제 Room의 Logic별/총량 rate limit과 재접속 상태 정리 |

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

### 2026-08-24 Soul Hero 원본 대미지 스킨 후속 검증

- 원본 부모 RUID `3271c3e79bf04ecba9a107d55495970d`에서 선별한 일반·치명타 숫자 Sprite 20개를 클라이언트 시작 시 preload했고, `DE-PRESENTATION DAMAGE_DIGITS_PRELOADED count=20`을 확인했다.
- 등록 액션 `START_MANUAL_REPLAY`로 `layer=BASE screen=NODE` 소유권을 확보한 뒤 실제 리플레이 `damage` cue 12건을 재생했다. 일반 피해는 주황·금색, 치명타는 분홍·빨강 원본 숫자로 피격 대상 위에 함께 표시됐다.
- 단일 치명타 숫자의 수명 계측은 `T0: scale=1.2468, alpha=0.9954`, `T+0.25s: y +66.5px, scale=1.0068, alpha=0.6525`, `T+0.7s: entity invalid`였다. 상승·축소·페이드와 종료 후 파괴가 모두 확인됐다.
- 별도 재시작한 최종 세션에서 `DE-PRESENTATION REPLAY_READY cues=10`, `DE-PRESENTATION REPLAY_COMPLETE tick=70 winner=PARTY`, runtime Error 0을 확인했다. 해당 합성 리플레이 종료 뒤의 `DE-REWARD RESUME_ABORT reason=SESSION_INACTIVE`는 실제 탐험 세션 없이 재생한 검증 하네스의 정산 복귀 경고이며 대미지 스킨 실패가 아니다.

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

Task 3의 v4 `PATROL_STEP`은 수동 진행 런에는 저장되지 않고, `schemaVersion=2`인 v4 자동 탐험 리플레이 아카이브에만 남을 수 있었다. 당시 계획은 2026-Q4 `LEGACY_CODEC_SUNSET` 창까지 클라이언트 호환 분기를 유지하는 것이었다.

> **2026-07-28 갱신 — 이 호환 창은 닫혔다.** 레거시 persistence 코덱 sunset을 앞당겨 집행하면서 `PATROL_BEGIN`/`PATROL_STEP`/`MOVE_SAMPLE` 클라이언트 호환 분기도 같은 창에서 제거했다. 근거: 이 월드를 플레이한 타인이 0명이므로 호환 창이 보호할 아카이브 데이터가 존재하지 않는다. 현행 cue 계약은 [부록 17](../GDD_Appendices/17_Runtime_Implementation_Contract.md)이 정본이다.

## 2026-07-26 평지 전투 8차 이동·교전 리듬 교정

8차는 전투 동작을 실제로 바꿨다. 후퇴를 쿨타임 구간으로 한정하고 공격 박스 유지 클램프를 넣었으며,
접근·후퇴 한 스텝에 `MOVE_STEP_MAX_TICKS` 상한을 두고 스케줄러가 `MOVING` 유닛의 다음 이동 틱에
깨어나게 했다. 0 HP 캐릭터는 `COMBAT_ENTRY_MIN_HP`로 진입 보정해 전투에 참가시킨다.
`simRuleVersion=headless-maple-flat-xbox-v6`,
`sourcePin=37f39e9db0b5e29ed89e8d942a00340449287417a25c3e2c3fe14cc49c705c57`으로 재고정했다.

### 자동·계약 검증

| 항목 | 결과 | 근거 |
|---|---|---|
| 공간 카탈로그 | 합격 | Maker Play 부팅 로그 `SPATIAL_CATALOG_READY rules=27 weapons=13`; 매니페스트와 CSV가 모두 27행이다(24 → 27, 신규 3키). |
| 쿨타임 한정 후퇴 | 합격 | `retreatOnlyOnCooldown=true`; `nextActionTick <= tick`인 원거리 유닛은 같은 틱에 좌표가 변하지 않았다. |
| 준비 완료 즉시 공격 | 합격 | `attackWhenReady=true`; 쿨타임 종료 + 박스 안에서 같은 틱에 `WINDUP`으로 전이했다. |
| 후퇴 박스 유지 | 합격 | `retreatKeepsBox=true`; 후퇴 변위 700 = `RANGED_SPEED_PER_TICK(175) × MOVE_STEP_MAX_TICKS(4)`이고 후퇴 직후 `IsTargetInAttackBox == true`였다. |
| 이동 스텝 상한 | 합격 | `moveStepSane=true`; 시나리오별 인접 `MOVE_SAMPLE` 최대 변위는 일반 960(=`PATROL_SPEED_PER_TICK × 4`), RIVAL 1610이며 모두 상한 이내다. |
| 카이팅 진동 없음 | 합격 | `noKiteOscillation=true`; 6개 시나리오 모두 파티 유닛 방향 전환 `dirChanges=0`(상한 7~12). |
| 0 HP 진입 참가 | 합격 | `zeroHpEntry=true`; `ZERO_HP_ENTRY unit=C01 entryHp=1 acted=true revived=false`. |
| 0 HP 사망 처리 | 합격 | `zeroHpDeath=true`; 보정 진입 유닛의 HP를 0으로 만들면 `DEATH` cue 1건 + `alive=false` + 이후 스텝에서 cue 0건이다. |
| cue 예산 | 합격 | 6시나리오 모두 `dropped=0`, `budgetOk=true`; 최대 179 cue로 대표 상한 307 이하다. |
| 순찰 계약 | 합격 | `patrolStepSafe` · `patrolStepInterval` · `patrolClamp` · `detectedAfterPatrol` · `patrolCueBudget` 모두 true. |
| 첫 교전 창 | 합격 | `windupWindow=true`; 일반·보스·0HP 37틱, RIVAL 25틱으로 `FIRST_WINDUP_TICK_MIN/MAX`(25~40) 안이다. CSV 재조정은 불필요했다. |
| 결정론 | 합격 | 6시나리오 모두 같은 시드 2회 실행 지문 일치(`match=true`), `SUMMARY ok=true scenarios=6`. |

### 밸런스 변화

| 시나리오 | 첫 `WINDUP` 틱 | 종료 틱 (7차 → 8차) | cue (7차 → 8차) | 파티 가한 피해 | 파티 받은 피해 | 승자 |
|---|---:|---|---|---:|---:|---|
| MIXED_ATTRIBUTES | 37 | 64 → 64 | 102 → 102 | 556 | 32 | PARTY |
| TEMP_REDUCTION | 37 | 64 → 64 | 101 → 101 | 572 | 25 | PARTY |
| BOSS | 37 | 101 → 103 | 169 → 179 | 857 → 877 | 75 | PARTY |
| MANY_UNITS | 37 | 67 → 67 | 147 → 147 | 859 | 76 | PARTY |
| RIVAL | 25 | 58 → 58 | 122 → 112 | 565 | 57 → 52 | PARTY |
| ZERO_HP_ENTRY (신규) | 37 | — → 64 | — → 103 | 481 | 15 | PARTY |

기존 5개 시나리오의 파티는 모두 근접 무기라 후퇴 규칙 변경의 영향을 받지 않았고, 변화는 이동 스텝
상한과 스케줄러 깨우기에서만 나온다. BOSS는 접근이 잘게 쪼개져 교전 시작이 늦어져 2틱 길어졌고,
RIVAL은 원거리 라이벌의 이동 cue가 줄어 10 cue 감소·받은 피해 5 감소했다. 신규 `ZERO_HP_ENTRY`는
파티 1번이 `currentHpBp=0`으로 진입해 HP 1로 참가하고, 2번은 `weaponType=BOW`로 원거리 후퇴 경로를
실제 전투에서 통과시킨다.

### 남은 실기 관찰 항목

아래 두 항목은 실제 Play 조작이 필요하며 이번 자동 검증 범위에 포함하지 않았다.

- 궁수가 쿨타임 동안만 물러나고 쿨타임 종료 시 즉시 발사하는 화면 확인, 이동이 튀지 않는 화면 확인.
- 몬스터 노드 진입 시 이전 그래프가 한 프레임도 보이지 않는지 확인
  (`DE-MANUAL RENDER_SKIPPED reason=STALE_SNAPSHOT` / `reason=NO_DATA`,
  `DE-OPT CLIENT_SNAPSHOT_CACHE_INVALIDATE reason=MonsterNodeEnter` 로그로 교차 확인).
## 2026-07-26 평지 전투 9차 cue 예산 포화 대응

실기 탐험에서 몬스터 노드 전투가 `CUE_BUDGET_EXHAUSTED dropped=1 cues=510`으로 상한에 닿고,
클라이언트가 `REPLAY_DROPPED_CUES_REJECTED`로 리플레이를 통째로 거부해 **몬스터가 한 마리도
보이지 않고 곧바로 종료 처리**되는 결함이 보고됐다. 원인은 두 겹이다.

1. `MAX_CUES=512`는 `NORMAL_MAX_TICKS=1800` · `MOVEMENT_CUE_INTERVAL_TICKS=4` 조합에 비해
   구조적으로 작았다. 8차에서 `MOVING` 유닛의 스케줄러 깨우기를 4틱 간격으로 촘촘하게 만든 뒤
   `MOVE_SAMPLE` 발행 빈도가 올라가 실제 전투가 상한에 먼저 닿았다. 결정론 진단 시나리오는
   64~103틱으로 짧아(최대 179 cue) 이 회귀를 잡지 못했다.
2. 클라이언트가 `droppedCues > 0`이면 재생을 포기하고 `return`했다. 결과가 서버 권위인데도
   화면에는 아무 것도 남지 않아, 열화 재생보다 나쁜 실패 모드였다.

`simRuleVersion=headless-maple-flat-xbox-v7`,
`sourcePin=cecce52713ad0568b71c1cbafd1d6845de23225d2652d0814104d98bbf0e3976`으로 재고정했다.

### 조치

| 대상 | 조치 |
|---|---|
| `CombatRuntimeRuleData.csv` | `MAX_CUES` 512 → 1024, `CUE_CRITICAL_RESERVE=256` 신설(92 → 93행 EXACT) |
| `CombatRuntimeCatalogLogic` | 신규 키를 필수 정수에 등록하고 `CUE_CRITICAL_RESERVE < MAX_CUES`를 검증 |
| `HeadlessCombatResultLogic.PushCue` | 예약 구간부터 연출 전용 cue만 강등하고 `degradedCues`로 집계. `DAMAGE`/`DEATH`/`END`는 항상 수용 |
| `HeadlessCombatLogic.RunBattle` | 결과와 `BATTLE_DONE` 로그에 `degradedCues` 노출. `budgetOk`는 강등에 영향받지 않음 |
| `CombatReplayDirectorLogic.StartReplay` | 전면 거부 제거. `REPLAY_DEGRADED` 경고 후 열화 재생 |

### 자동·계약 검증

| 항목 | 결과 | 근거 |
|---|---|---|
| cue 예산 우선순위 | 합격 | 신규 계약 `cueReserve=true`. 포화 지점에서 `CUE_BUDGET_DEGRADED firstKind=MOVE_SAMPLE cues=768 reserve=256`가 찍히고, 직후 `DAMAGE` · `END`는 그대로 수용돼 `droppedCues=0`이었다. |
| 지문 불변 | 합격 | 6개 시나리오 지문이 v6과 **완전히 동일**하다. 진단 전투는 예산에 닿지 않으므로 강등 경로가 발동하지 않는다(`degraded=0`). |
| 결정론 | 합격 | 같은 시드 2회 실행 지문 일치, `SUMMARY ok=true scenarios=6`, `RETURN ok=true code=OK`. |
| 릴리스 게이트 | 합격 | `node tools/msw/audit_release.cjs` → `ok=true`, `failures: []`. |

### 남은 실기 관찰 항목

- 노드 20개 이상인 실제 던전에서 긴 몬스터 전투가 몬스터를 정상 표시하며 완주하는지.
  포화 시 `DE-COMBAT BATTLE_DONE ... degraded=N budgetOk=true`와
  `DE-PRESENTATION REPLAY_DEGRADED`(경고)가 함께 남고, `CUE_BUDGET_EXHAUSTED`(오류)는
  더 이상 나오지 않아야 한다.
## 2026-07-26 평지 전투 10차 cue 페이로드 구조 개선

9차는 상한을 올려 증상을 막았지만 cue 총량은 여전히 전투 시간에 비례했다. 10차는 실제 분포를
먼저 계측한 뒤 구조를 고쳤다. `simRuleVersion=headless-maple-flat-xbox-v8`,
`sourcePin=34e1759464d1ff25c26b7936336cef706224da33ec0daf25638a283e9f351935`으로 재고정했다.

### 계측이 가설을 뒤집었다

Maker Play에서 시나리오별 cue 종류 히스토그램을 뽑은 결과(v7 기준):

| 시나리오 | 총 cue | `STATE` | `MOVE_SAMPLE` | `ATTACK_BOX` | `STATUS_ADD`+`EXPIRE`+`IFRAME`+`MISS` |
|---|---:|---:|---:|---:|---:|
| MIXED_ATTRIBUTES | 102 | 29 | 12 | 6 | 9 |
| TEMP_REDUCTION | 101 | 28 | 12 | 6 | 9 |
| BOSS | 179 | 57 | 16 | 12 | 23 |
| MANY_UNITS | 147 | 46 | 13 | 10 | 10 |

`MOVE_SAMPLE`은 9~13%에 불과했고, 최대 항목은 `STATE`(28~32%)였다. 더 중요한 사실은
`ExpeditionCombatSessionOrchestratorLogic.RouteReplayCue`에 `state` 분기가 아예 없다는 것이다.
`STATUS_ADD` / `STATUS_EXPIRE` / `IFRAME_BLOCK` / `MISS`도 소비자가 없고, `ATTACK_BOX`는 주석과
함께 `return`한다. 즉 **페이로드의 43~51%가 아무도 재생하지 않는 데이터**였다.

### 조치

| 대상 | 조치 |
|---|---|
| `CombatRuntimeRuleData.csv` | `EMIT_EVIDENCE_CUES=0` 신설(93 → 94행 EXACT), `SIM_RULE_VERSION` v8 |
| `HeadlessCombatResultLogic` | `IsEvidenceOnlyCue`로 미소비 cue를 플래그 뒤로 게이트. `PushMovementCue`(전 유닛 스냅샷) 제거, `PushMovementGoalCue` 신설 |
| `HeadlessCombatActionLogic` | 접근·후퇴·순찰이 `unit.moveGoalMilli`(도착지)를 설정. 공격 진입·기절 시 목표를 해제 |
| `HeadlessCombatLogic.RunBattle` | 주기 스냅샷 제거. 목표가 유의미하게 바뀐 유닛과 멈춘 유닛에만 `MOVE_TO` 발행 |
| `ExpeditionReplayCuePresenterLogic` | `ApplyMoveGoalCue` 신설. `ApplyMoveCue`는 v4~v7 보관 리플레이 호환으로만 유지 |
| `CombatDeterminismFixtureLogic` | `moveStepSane` → `moveGoalSane`(아레나 범위 + 유닛당 발행 간격), `patrolCueBudget`이 `MOVE_TO`를 집계 |

클라이언트 보간은 원래부터 유닛의 목표 x(현재 `context.units[unitId].targetX`, 당시 `unitTargetX` 맵)를
향해 매 프레임 접근하는 **목표 추종** 방식이었다.
`MOVE_TO`는 이 구조에 그대로 맞물리므로 프리젠터 변경은 cue 진입점 하나로 끝났다.

### 절감 결과

| 시나리오 | v7 cue | v8 cue | 절감 | `MOVE_TO` |
|---|---:|---:|---:|---:|
| MIXED_ATTRIBUTES | 102 | 60 | −41% | 14 |
| TEMP_REDUCTION | 101 | 60 | −41% | 14 |
| BOSS | 179 | 90 | −50% | 19 |
| MANY_UNITS | 147 | 84 | −43% | 18 |
| RIVAL | 112 | 68 | −39% | 19 |
| ZERO_HP_ENTRY | 103 | 59 | −43% | 13 |

cue 개수 외에 개별 cue 크기도 줄었다. `MOVE_SAMPLE`은 유닛 수만큼의 좌표 테이블이었고
`MOVE_TO`는 스칼라 3개다. 510 cue로 상한에 닿았던 실기 전투는 이 비율이면 260~300 수준이다.

### 자동·계약 검증

| 항목 | 결과 | 근거 |
|---|---|---|
| 시뮬레이션 불변 | 합격 | 6개 시나리오의 승자·종료 틱·가한/받은 피해·`damageCues`가 v7과 모두 동일하다. 지문에서 바뀐 자리는 cue 수 하나뿐이다. |
| 목표 cue 계약 | 합격 | `moveGoalSane=true`; 모든 `MOVE_TO` 목표가 아레나 안이고 유닛당 발행 간격이 `MOVEMENT_CUE_INTERVAL_TICKS` 이상이다. |
| 카이팅 진동 없음 | 합격 | `noKiteOscillation=true`; 목표 방향 반전 최대 1회(상한 7~12). |
| cue 예산 우선순위 | 합격 | `cueReserve=true`; 포화 지점에서 `CUE_BUDGET_DEGRADED firstKind=MOVE_TO cues=768 reserve=256` 후 `DAMAGE`·`END` 수용, `droppedCues=0`. |
| 결정론 | 합격 | 같은 시드 2회 실행 지문 일치, `SUMMARY ok=true scenarios=6`, `RETURN ok=true code=OK`. |
| 릴리스 게이트 | 합격 | `node tools/msw/audit_release.cjs` → `ok=true`, `failures: []`. |

### 남은 실기 관찰 항목

- 실제 던전 전투에서 유닛 이동이 목표 지점에서 정확히 멈추고 미끄러지지 않는지. `MOVE_TO`는
  도착지를 싣기 때문에 지나치지 않아야 한다.
- 긴 전투에서 `CUE_BUDGET_EXHAUSTED`(오류)가 사라졌는지. 강등이 걸리면
  `BATTLE_DONE ... degraded=N budgetOk=true`와 `REPLAY_DEGRADED`(경고)만 남아야 한다.
- 디싱크가 의심되면 `EMIT_EVIDENCE_CUES=1`로 올려 `STATE`·`ATTACK_BOX` 근거를 다시 켠다.

## 2026-07-26 평지 전투 11차 순찰 제거·즉시 교전·대치 시작

순찰(PATROL)을 서버·클라이언트에서 완전히 제거하고 FSM을 "무대 전역 최근접 감지 → 접근 → 공격"만
수행하도록 바꿨다. 몬스터 노드는 tick 1부터 즉시 교전하고, 라이벌 조우는 접근·대치 연출 후
ATTACK 선택 시 대치 좌표에서 전투가 시작한다.

`simRuleVersion=headless-maple-flat-nopatrol-v9`,
`sourcePin=e2406c0455d896a9583bdf2689ffe007758dce052895885fabd87b8c347661f1`으로 재고정했다.

### 자동·계약 검증

| 항목 | 결과 | 근거 |
|---|---|---|
| 순찰 제거 | 합격 | `noPatrolCues=true` |
| 즉시 교전 | 합격 | `engageImmediately=true`, `firstMoveGoalTick=true` |
| 교착 없음 | 합격 | `noStalemate=true` |
| 라이벌 대치 | 합격 | `standoffStart=true` |
| 등속 이동 | 합격 | `moveGoalTimed=true` |
| 첫 교전 창 | 합격 | `windupWindow=true`; 몬스터 41틱, RIVAL 1틱, 창 `1~45` |
| 결정론 | 합격 | `SUMMARY ok=true scenarios=6` |
| 릴리스 게이트 | 합격 | `node tools/msw/audit_release.cjs` → `ok=true` |

### 남은 실기 관찰 항목

- 몬스터 노드: 진입 즉시 접근, 급가속·점프·미끄러짐 없음.
- 라이벌 조우: 중앙 대치 연출 → ATTACK 시 그 자리에서 전투 시작.
- 타격 임팩트와 데미지·이펙트 동시 발생.
- 디싱크 의심 시 `CombatRuntimeRuleData.csv`의 `EMIT_EVIDENCE_CUES=1`로 올려 `ATTACK_BOX`·`STATE` 근거 cue를 재현한 뒤, 확인 후 다시 `0`으로 되돌린다.

## 2026-07-26 평지 전투 12차 도착시각 동기화·계약 실효화·회귀 창 분리

클라이언트 이동 보간이 `SPAWN.speedMilliPerTick` 폴백 대신 `MOVE_TO.arriveTick`과 재생 커서·배속으로
px/s를 산출하도록 바꿨다. `FIRST_WINDUP` 회귀 창은 조우 종류별 4키(`*_NODE` 30~50, `*_RIVAL` 1~10)로
분리했고, 무대 경계 이중 소유(`ARENA_MIN/MAX` vs `ARENA_*_POSITION_MILLI`)는 `audit_release.cjs`가
검사한다. `RunContractFixtures`의 `noPatrolCues=true` 상수와 `MonsterSpeedContinuityLogged` 죽은 코드를
제거했다.

`simRuleVersion=headless-maple-flat-nopatrol-v9`,
`sourcePin=7e9127d73284f4bc1d7fdf140b33f29fa37f01c14feb1fa37e1359fd5ac75c2b`으로 재고정했다.
6개 시나리오 지문(승자·종료 틱·피해 합계)은 11차와 동일하다.

### 자동·계약 검증

| 항목 | 결과 | 근거 |
|---|---|---|
| 무대 경계 일치 | 합격 | `audit_release.cjs` `ARENA_BOUNDS_MISMATCH` 없음; `CombatSpatialRuleData`·`ExpeditionPresentationRuleData` note에 대응 키 명시, 24 → 26행 |
| 도착시각 동기화 | 합격 | `moveGoalTimed=true`, `slowMoveGoalTimed=true`; `EvaluateMoveGoalTimingContracts`가 이산 이동 시뮬레이션으로 검증 |
| 회귀 창 분리 | 합격 | `windupWindow=true`; 몬스터/보스 41틱(창 30~50), RIVAL 1틱(창 1~10) |
| 계약 실효화 | 합격 | `noPatrolCues`는 시나리오 cue 스캔만 소유; `RunContractFixtures` 상수 `true` 제거 |
| 죽은 코드 제거 | 합격 | `MonsterSpeedContinuityLogged`·`ResetMonsterSpeedContinuityLog` 삭제; `architecture_inventory` `zeroStaticIncoming`은 의도된 부트스트랩·UI 진입점만 |
| 결정론 | 합격 | `SUMMARY ok=true scenarios=6`, `combat_regression.cjs`·`audit_release.cjs` → `ok=true` |
| Maker Build | 합격 | Refresh 후 Build Error 0, Warning 0 |
| Maker Runtime | 합격 | `RunDiagnostics` 완료 후 runtime Error 0 |

### 남은 실기 관찰 항목

- 재생 중 일시정지·배속 변경 시 유닛이 목표 지점에서 멈추고 급가속하지 않는지(`arriveTick`·`replayCursorTick` 동기).
- 라이벌 대치 후 ATTACK 선택 시 대치 좌표에서 전투가 시작하는지(11차와 동일, 회귀만 강화).
- 디싱크 의심 시 `DE-REPLAY MOVE_GOAL` 로그와 `EMIT_EVIDENCE_CUES=1` 근거 cue로 대조한다.
