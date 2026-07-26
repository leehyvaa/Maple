# 부록 17. 런타임 탐험·전투·검증 계약

> 기술 구현 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> 이 문서는 현재 런타임 경계를 정의한다. 문서 변경만으로 runtime PASS를 주장하지 않는다.

## 1. 실행 topology

- `map01`은 `TileMapMode = 0` MapleTile presentation 공간이다.
- 월드 동적 Entity에는 해당 맵 규칙에 맞는 Body를 사용한다.
- 노드 그래프, 소대 AI와 전투 결과는 ServerOnly 논리 상태다.
- 공유 map-root는 사용자별 Run, RNG, 보상과 NPC HP를 소유하지 않는다.
- 사용자별 권위 상태는 Player Entity cache와 UserDataStorage(ProfileCode)에 둔다.
- Room이나 SharedMemory는 영구 저장 원본이 아니다.

## 2. 소유권과 동시 탐험

```text
owner = PlayerComponent.ProfileCode
manualRun = ActiveRun 한 개
autoRuns = PendingJobs에서 squadId별 한 개
```

- Client는 ProfileCode를 요청 인수로 보내지 않는다.
- Bridge는 senderUserId와 PlayerComponent.UserId를 대조한다.
- 수동 Run은 계정당 하나만 활성화한다.
- 자동 탐험은 소대별로 독립 저장한다.
- 대원이 수동 Run 또는 자동 Job에 잠겨 있으면 다른 충돌 출전을 막는다.
- 진행 중인 소대를 열면 저장된 정지점 또는 자동 상태에서 이어간다.
- 자동 취소는 보상·완료 history 없이 출전 전 상태로 복구한다.

## 3. Run 시작과 경쟁 roster

Run 시작 시 다음을 고정한다.

- dungeonId, 등급, 테마와 graph version
- 플레이어 3인 소대 snapshot
- 총 탐험 소대 수와 외곽 시작점
- 공개 가능한 사용자 소대 snapshot
- 부족분을 채우는 생성 소대 snapshot
- 던전의 몬스터·사건·보상 rule version
- `runRulesVersion`, `balanceVersion`, `contentVersion`과 실제 node/edge/encounter 수치 복사본. 활성 Run은 hot reload 뒤에도 시작 당시 값으로 끝냅니다.

| 그래프 | 총 소대 |
|---:|---:|
| 13노드 | 4 |
| 18노드 | 6 |
| 21노드 | 8 |

Run 시작 뒤 다른 사용자 저장소를 행동마다 다시 조회하지 않는다. 모든 소대는 서로 다른 외곽 시작점에서 시작하고 중앙 보스 노드를 향해 독립적으로 이동한다.

## 4. 수동 진행

유효한 사용자 명령 하나는 다음 정지점 중 하나까지 진행한다.

1. 다음 노드 또는 행동 선택
2. 전투 replay
3. 자원·상자·함정 미니게임
4. 사건 또는 다른 소대 조우 선택
5. 정산 또는 실패
6. 전략 처리 상한

- 입력이 없으면 수동 Run은 다음 선택을 자동 확정하지 않는다.
- 노드 이동 가능 여부는 현재 node, edge 상태, 보급과 version으로 검증한다.
- Client marker 애니메이션 완료는 권위 이동 조건이 아니다.
- 도착 상태를 먼저 확정하고 Client가 간선 이동과 도착 연출을 재생한다.

## 5. 자동 탐험

- 파견 시 소대, dungeon, 지침, 완료 UTC와 경쟁 roster를 snapshot으로 고정한다.
- 화면을 닫거나 다른 메뉴로 이동해도 Job은 유지된다.
- 완료 시 같은 수동 탐험 core를 사용해 전체 노드 진행을 계산한다.
- 결과 수령은 정산과 RunHistory 반영을 한 번만 수행한다.
- 취소는 시작 전 상태로 되돌리고 출전 lock을 해제한다.
- 기존 자동 저장은 소대별 Job 구조로 migration한다.

## 6. 노드 활동

### 6.1 몬스터 전투

- 해당 등급·테마 풀에서 최소 3종 중 허용 몬스터를 선택한다.
- encounter는 여러 몬스터를 구성할 수 있다.
- 일반, 엘리트, 보스의 능력치·보상 규칙을 구분한다.

### 6.2 자원과 함정

- FARMING 노드 진입 뒤 Client가 자원 맵 이동과 채집 모션을 재생한다.
- 함정은 자원 이동 중 서버 판정으로 발생한다.
- 감각 성공은 해체 연출 후 채집을 계속한다.
- 감각 실패는 쇠창살 또는 화살 회피 입력을 요구한다.
- 미니게임 점수는 서버가 허용 범위와 현재 activity token을 검증해 결과로 변환한다.

### 6.3 사건과 조우

- 사건 ID, 선택지와 결과는 Run snapshot의 rule version으로 처리한다.
- 다른 소대 조우는 경쟁·협력·후퇴 중 현재 상태가 허용하는 선택만 받는다.
- 상대의 공개 정보 단계보다 많은 스킬·장비·식별자를 노출하지 않는다.

## 7. Headless 전투

| 항목 | 계약 |
|---|---|
| 실행 공간 | ServerOnly |
| logical rate | 20 Hz |
| fixed step | 0.05초 |
| 전투원 | 플레이어 3인 snapshot과 encounter 몬스터 다수 |
| 결과 | 승패, 최종 HP, compact replay cue, reward fact |

- 같은 snapshot, command sequence, rule version과 PRNG state는 같은 결과를 내야 한다.
- 전역 `math.randomseed`에 의존하지 않는다.
- target·effect tie-break는 안정적인 integer와 entityId 순서를 사용한다.
- native physics, Client FPS, sprite frame은 판정에 관여하지 않는다.
- 한 전투의 step 수와 replay cue 크기에 상한을 둔다.

한 step의 기본 순서:

1. 예약 사망·이탈 확정
2. 상태 지속시간·cooldown 감소
3. target과 action 선택
4. 논리 이동
5. 공격·스킬 effect queue
6. projectile 도달 처리
7. shield·damage·heal·status 안정 정렬
8. HP clamp와 사망 확정
9. 승패·timeout 검사
10. compact replay cue 기록

## 8. Client replay

- 서버가 전투를 확정한 뒤 순서가 고정된 cue를 보낸다.
- Client는 avatar와 몬스터 이동, 공격, 피해, 회복과 사망을 재생한다.
- 속도 변경은 재생 시간만 바꾼다.
- `원정 지도로 돌아가기`는 표시 화면만 바꾸며 판정 결과를 취소하지 않는다.
- Client가 피해, target, RNG와 보상을 다시 계산하지 않는다.
- sprite 색상, 그림자, SortingLayer와 몬스터 다수 배치를 실제 스크린샷으로 검증한다.

## 9. 저장과 복구

- PlayerDBManager가 로그인 때 stable key를 일괄 로드한다.
- load와 migration이 모두 성공한 뒤 요청 gate를 연다.
- setter는 dirty와 SaveGeneration을 증가시킨다.
- checkpoint와 autosave는 변경 key만 저장한다.
- Client가 호출한 mutation은 관련 PayloadJson을 먼저 snapshot하고 동기 저장의 success key를 확인한 뒤에만 성공 응답을 보낸다. 실패하면 메모리 payload도 원복하고 `SAVE_FAILED`를 반환한다.
- UserLeaveEvent에서는 완료를 기다리는 마지막 저장을 수행한다.
- success key와 저장 당시 generation이 모두 일치할 때만 dirty를 해제한다.
- DataStorage를 전투 step, OnUpdate와 짧은 animation timer에서 호출하지 않는다.
- 재접속 시 수동 정지점, 소대별 자동 Job, 정산 대기 상태를 복구한다.

## 10. 보안·성능

- 모든 mutation은 sender, 소유권, version, action ID와 현재 상태를 검사한다.
- ProfileCode, seed, 전체 저장 payload, 다른 사용자의 원본 snapshot을 Client나 로그에 노출하지 않는다.
- ActiveRun Client projector는 내 소대의 표시 상태와 발견된 지도 정보만 내보냅니다. 미발견 노드, seed·trace, 상대 원본 능력치·스킬·장비·소유자 식별자, 정산 내부 원장을 제거하고 감각 판정으로 공개된 상대 요약만 허용합니다.
- DataSet은 Run 시작 전에 cache하고 simulation loop에서 다시 읽지 않는다.
- 사용자별 state를 UI Entity, 공유 map-root 또는 process 전역 mutable table에 두지 않는다.

## 11. 검증 루프

구현 변경은 다음 순서로 검증한다.

```text
maker_stop
→ maker_refresh_workspace
→ build logs
→ maker_play
→ 실제 입력과 화면 왕복
→ runtime logs
→ screenshot
→ 발견 문제 수정 후 반복
→ maker_stop
```

필수 확인:

- 최초 운영실과 3소대 현황
- 편성 저장과 탐험 중 대원 표시
- 수동 1개 제한과 소대별 자동 탐험
- 4·6·8소대 시작점과 지도 이동
- 다수 몬스터 전투와 지도 복귀
- 채광·자물쇠·쇠창살·화살 미니게임 입력
- 자동 취소와 정산 멱등성
- 재접속 복구와 build/runtime error 부재

검증이 끝나면 Maker를 Edit mode로 종료한다.

<!-- MAPLE_FLAT_COMBAT_V5 -->
## 서버 권위 전투/리플레이 계약 v2

- `HeadlessCombatLogic`과 leaf들이 배치부터 승패까지 유일한 결과 권위다.
- 클라이언트 입력·로컬 좌표·로컬 감지는 타겟, 피해, 상태, 사망에 영향을 주지 않는다.
- 리플레이 스키마는 2, `SIM_RULE_VERSION=headless-maple-flat-xbox-v5`다.
- 스키마 2 미만 구버전 리플레이는 결과 요약만 표시하며 신규 규칙으로 재시뮬레이션하지 않는다.
- 수동 진행 런은 replay cue 스트림을 저장하지 않는다. 다만 자동 탐험 보관소에 남을 수 있는
  스키마 2/v4 `PATROL_STEP`은 `LEGACY_CODEC_SUNSET` 목표 창(2026-Q4)까지 클라이언트가
  호환 처리한다. v5 서버는 이 cue를 발행하지 않는다.
- cue: `PATROL_BEGIN`, 집계 `MOVE_SAMPLE`, `DETECT`, `CHASE_TARGET`, `ATTACK_BOX`, `TAUNT`,
  `TELEPORT`, `KNOCKBACK`, `Y_OFFSET`, `PROJECTILE`, `PROJECTILE_IMPACT`와
  기존 피해/상태/사망/`END`.
- 이동은 집계 cue와 클라이언트 보간으로 표현하고 상태 전이만 개별 cue로 기록한다.
  순찰 중 per-tick cue를 발행하지 않는다.
- cue 누락, `droppedCues>0`, `budgetOk=false`, 상한 도달은 릴리스 실패다. 클라이언트는
  해당 리플레이를 거부하고 결과를 추론하거나 부분 cue로 HP를 복원하지 않는다.

`PROJECTILE`은 발사·비행 연출을 시작하고 `PROJECTILE_IMPACT`는 서버 착탄 박스와 실제
피격 대상 집합을 확정한다. 프레젠터는 착탄 cue를 받으면 로컬 보간 타이머를 즉시 종료한다.
