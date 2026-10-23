# 부록 17. 런타임 탐험·전투·검증 계약

> 기술 구현 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> 이 문서는 현재 런타임 경계를 정의한다. 문서 변경만으로 runtime PASS를 주장하지 않는다.

## 1. 실행 topology

- `map01`은 `TileMapMode = 0`, Gravity=0인 최소 실행 공간이다. 기존 맵 레이어·지형·장식은 제거하고 맵 본체·단색 배경·시작 위치만 유지한다. 원정대 조우·채광은 ClientOnly UI에서 표시한다.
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
- 수동·자동과 수동 탐험 속 AI 라이벌은 `ManualProgressionCargoSupportLogic`의 같은 가방 로직을 사용한다. 전투·이벤트·미니게임의 획득 행동에서 장비·스킬석·소모품·`MATERIAL`/`GATHERING_MATERIAL`을 실제 `recoveredItems`에 넣는다. 자동 라이벌 전투와 수동 NPC 충돌은 사본 안에서 양측 가방을 채운 후 같은 `BuildRivalPlunderPlan`/`ApplyRivalPlunderPlan`을 실행하며, 부분 실패는 공개하지 않는다. NPC의 미니게임·몬스터 보상도 자동 탐험과 같은 점수·전투·드롭 경로를 사용한다. `recoveredResources`/`recoveredItems`와 drop 영수증은 기존 저장 경계에 함께 기록하고 저장 성공 후 `ProjectClientCargo`로 공개한다.
- `carriedRewardsMaterializedVersion=1`은 재료까지 포함한 공통 가방 전환을 나타낸다. 기존 `liveCarriedRewardsVersion=1`만 있는 저장은 완료본으로 오인하지 않는다. `EnsureCarriedRewardsCurrent`가 수동 재개/정산과 자동 복구에서 같은 가방을 보충하고, 자동 결과 생성은 전 파티 보상 보충 뒤 이 표식을 남긴다. 최종 지급은 실제 남은 가방과 보존율만 사용하며, 약탈로 잃은 아이템을 이력으로 다시 생성하지 않는다. 완료된 정산·과거 확정 약탈을 재분배하지 않는다. 구 저장의 약탈 outcome이 특정 아이템의 손실을 증명하는데 원본 drop 영수증이 없어 보충 시 그 아이템이 다시 생기는 경우에는 `AUTO_CARGO_LEGACY_PLUNDER_AMBIGUOUS`로 원본을 보존하고 복구를 거절한다. 이는 모든 구버전 약탈을 막는 조건이 아니다.
- 신규 live 자동 작업은 R1 탐험 진입 팝업에서 미정산 작업을 취소할 수 있다. 취소는 PendingJob 제거를 저장한 뒤 체크포인트를 정리하며 시작 에너지는 환불하지 않는다. 완료된 `SETTLEMENT`는 기존 정산 확인 경로로 종료한다. 기존 비-live 작업은 종전 취소 자격과 시작 에너지 1회 환불 호환을 유지한다.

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
- 클라이언트는 상대 파티의 실제 미감지 `otherParty.nodeId`를 직접 수신하지 않으며, 서버 권위 상태(`rivalIntelByPartyId`)에서 viewer에게 승인된 known node 위치만 수신할 수 있다.

### 4.1 차원 침략의 행동 정지점

공유 전투 종료는 시뮬레이션 `runtime.terminal`만으로 화면에 확정하지 않는다. `BuildRosterReplay`의 LIVE 완료 플래그는 확정된 encounter 상태를 따르고 준비 로스터는 완료로 내보내지 않는다. `TakeReplayChunk`는 참가·보상·패배 상태의 확정까지 `END`와 종료 플래그를 보류하고 실제 전달한 cue까지만 커서를 이동한다. 처리 실패 재시도 후 동일 종료 cue를 한 번 전달한다. `AdvanceUntilStop`의 전투 대기는 로컬 소대의 `bossEngaged`에 한정하며 다른 소대의 교전이 후퇴한 플레이어의 입력을 점유하지 않는다.

다른 소대가 다음 라운드를 시작했더라도 이탈한 플레이어는 기존 `sharedBossReplayCombatId`로 태그된 종료 cue까지 받는다. 다음 라운드의 cue·승리 요약은 섞지 않는다. `PublishSharedBossReplay`는 전송 전에 같은 Run·battle·보스·combat ID의 기존 RAM 리플레이에 전달 cue와 확정 terminal·victory를 복사한다. 화면 이탈 중 청크가 소비되어도 재진입은 완료 기록을 재생할 수 있고, `ExpeditionCombatSessionOrchestratorLogic`의 terminal BEGIN은 보관된 승리 요약을 예약한다. 이 보관은 접속 세션 RAM에 한정하며 접속 종료 후 미종료 탐험을 재개한다는 의미가 아니다.

`SupportAcknowledgeBattleReplay`는 일치하는 battle ID를 확인한 뒤 서버가 확정한 노드로 wrapper 위치·현재 노드 타입을 갱신한다. `ACTIVE_WAITING_INPUT`의 플레이어가 공용 `IsPlayerTerminalForSettlement` 조건을 만족하면 기존 `SupportFinalizeManualCommandSettlement`를 호출해 `FINISHED_UNCLAIMED`를 게시한다. 이미 확정된 전리품·부상·패배 영수증은 다시 적용하지 않는다. 중복 ACK는 무변경 성공, 다른 battle ID는 무변경 거절이다.

배회 보스의 `EnsureEncounter`는 `IDLE` 재교전에서 위치만 갱신하며 HP·기여도·참가 순번·영수증을 보존한다. `ReleaseMovement`는 처치된 배우의 `DEFEATED`를 유지한다. `TryJoin`·`DetachParty`·`EndRound`·`FinalizeDefeat`는 `ExecuteTransition`의 공통 동기 RAM 경계에서 실행한다. HP 반영 전 스냅샷을 만들고 명시적 실패·예외·잘못된 결과에서 `CaptureTableState/RestoreTableState`로 파티·환경·보스·runtime 참조를 제자리 복원한다. 복구 후 기존 종료/정산 재시도 표식을 설정하며 미확정 영수증·재화·END는 게시하지 않는다. DB 호출·저장 형식·저장 주기를 추가하지 않는다.

권리 포기의 `TryForfeitParty`도 같은 경계의 `FORFEIT`로 처리한다. `ForfeitBossContributionOnExit`는 이 결과가 실패이면 종료 상태를 확정하지 않으며, 마지막 이탈의 중첩 `EndRound` 실패도 `DetachParty`로 반환한다. 기존 `ForfeitParty` void API는 호환용으로 유지하고 업무 호출자는 실패 결과를 확인하는 API를 사용한다.

탈진 명령과 던전 폐쇄도 권리 포기/강제퇴장 실패를 정상 정산으로 소비하지 않는다. `ApplyExhaustionIfNeeded`·`SupportApplyDungeonClosureTimeout`·`UpdateClosureClock`는 결과 table을 반환한다. `SupportApplyCommandCore`·`UpdateEnvironment`·`AdvanceDungeonTick`까지 실패를 전달하여 기존 작업 복사본 게시 또는 권위 시계 경계의 확정을 차단한다. 두 번째 소대의 폐쇄 퇴장 실패도 첫 번째 소대의 변경과 함께 원복하며 실패 제거 후 같은 폐쇄를 재시도한다.

지속 실패는 플레이어를 전투 화면에 무한 대기시키지 않는다. 시계 호출은 실패한 공유 전이를 한 번 시도한 뒤 catch-up을 중단하고, 자기 pending 전투의 3회 실패 관측은 컴포넌트 `_T`의 복구 정지 상태로 바꾼다. LIVE 청크/준비 무진행 3초, 잘못된 LIVE 초기 재생과 재생 타이머 생성 실패도 기존 지도 복구 UI를 연다. 자기 pending/ready/동일 combat의 정상 활성 전투는 틱 증가 시 전투 시간 1초 간격의 `progressOnly/currentTick`을 기존 CHUNK로 보낸다. 준비 완료 후 증가하는 동일 전투 틱만 무응답 시계를 초기화하며, 진행 신호는 replay/cue cursor/DB를 변경하지 않는다. LIVE 재생에서 청크를 기다리며 이미 보여 준 빈 시간은 `LiveWaitingTicks`에 배속·일시정지를 반영해 보관한다. 다음 실제 cue를 받으면 그 cue 직전의 빈 간격에만 사용하고, cue 자체와 뒤 효과들의 간격은 생략하지 않는다. `progressOnly`만으로 cursor를 바꾸지 않으며, 중복·빈 청크는 재생 타이머나 무응답 시계를 초기화하지 않는다. terminal·실패 대기는 진행 신호를 보내지 않고 중복/역행/다른 전투 틱과 준비 미완료는 감시를 늦추지 않는다. `RESUME_MANUAL`은 복구 중 ACK/콘텐츠 projection을 건너뛰고 다시 시도/기존 탐험 포기만 허용한다. `RETRY_SHARED_BOSS`는 소유권·version·battle ID와 같은 보스/combat을 검사하며 재생 복원과 RAM 재시도 예산만 재개한다. 미확정 END는 초기/복구 재생에도 보류하고 서버 조기 ACK를 거절한다. 늦은 확정 terminal은 동일 식별자일 때 정상 ACK와 토벌 요약 표시로 연결한다. pending 전투가 소멸·교체되거나 교전이 끝나면 이전 서버 정지 상태를 해제한다. 복구 정보는 영속 데이터에 추가하지 않으며 포기는 기존 확인/UoW/Run 내부 결과 포기 정책을 유지한다.

- 수동·자동 탐험은 같은 `DimensionalInvasionDomainLogic`을 사용한다. 침략 시작·침식 확산·전용 몬스터 드롭·실패 손실은 서버가 결정한다.
- `PrepareActionGauge`와 시뮬레이션 큐는 `HasPendingPlayerBattle`로 차원 침략자 보스 전투를 확인한다. 수동 전투가 열리면 대기 중 이동을 실행하거나 틱을 더 소비하지 않고 `REPLAY`에서 정지한다.
- 침식된 노드는 조회 결과가 `MONSTER`이며 고정 그래프 원본을 바꾸지 않는다. 진행 중 채집·휴식은 중단하지만 이미 시작한 전투는 보존한다. 보스가 사망해도 침식 상태와 확산은 유지한다.
- 침식된 현재 노드에서는 비상 탈출·탈출 포트·중앙 게이트를 사용할 수 없다. 해당 지점의 탐험 실패로 `invasionCargoLost`가 설정되면 이번 Run 전리품을 모두 잃는다. 2026-10-22 이후 시작한 탐험(`nodeLootRuleVersion=1`)은 `ApplyFailureLoss`가 표식을 남기지 않아 일반 실패와 같다. 정상 탈출이 아닌 종료는 `DungeonEquipmentDomainLogic.DropDeadParties`가 명령·STEP 경계마다 첫 칸을 뺀 가방·보급품·착용 장비를 그 노드에 떨어뜨린다(2026-10-23).
- Client는 `invasionActive`·`invasionStartTick`·`erosionRevision`·`erodedNodes`와 공개 `dimensionalInvader`를 받아 지도와 1회 시작 팝업을 표시한다. Client의 표시 상태가 보상·침식 판정을 변경하지 않는다.

## 5. 자동 탐험

- 파견 시 소대, dungeon, 지침과 경쟁 roster를 snapshot으로 고정한다. 완료 예정 시각을 기다리는 방식은 사용하지 않는다.
- 화면을 닫거나 다른 메뉴로 이동해도 이미 시작한 서버 Job·정산 상태는 유지된다.
- Stage3 일반 정규 자동 탐험은 시작 UoW에서 비용과 `EPHEMERAL_RUN_V1` 작은 PendingJobs header만 저장하고 fixed snapshot/session/RNG/가방/replay는 같은 Player Entity RAM에 둔다. `AUTO_STEP`/`AUTO_ACK_REPLAY`/`AUTO_LOAD` 및 30초·다른 업무 저장은 일반 진행 본문을 쓰지 않는다. 미확인 전투 동안 다음 행동은 차단되며 화면 이탈만으로 접속이 끊기지 않으면 RAM에서 대기한다. 접속 종료 시 terminal을 먼저 fence/정산하고 남은 ACTIVE는 0보상·입장비 미환불로 종료한다. 새 접속에서 ACTIVE runtime을 복원하거나 재시뮬레이션하지 않는다.
- `LIVE_JOURNAL_V1`·inline·분할 checkpoint는 legacy/J2 저장본, writer-off 및 현재 Stage3 대상 밖인 리그를 위한 호환 경로다. 기존 Reader/ACK/retention과 30초 저장 계약은 유지하며 Stage3 writer 활성화가 이 값을 삭제·변환하지 않는다.
- 결과 수령은 정산과 RunHistory 반영을 한 번만 수행한다.
- Stage3 신규 일반 live 작업은 `AUTO_TAKEOVER`로 같은 접속의 현재 RAM run·고정 입력·HP·보급·화물을 수동 인계한다. 미확인 전투 중 전환 의도는 RAM에만 예약한다. ACK 뒤 미종료 상태에서 PendingJobs 작은 header 제거·ActiveRun 작은 header·Characters 제한을 한 UoW로 저장하고 ACK 성공 후 RAM 모드를 바꾼다. 전체 세션 본문 저장·재접속 takeover는 없다. 리그는 이번 writer 대상이 아니므로 기존 인계 UoW를 유지한다. Stage3 미정산 취소는 시작 에너지를 환불하지 않고 작은 header/runtime만 정리한다.
- 기존 자동 저장은 소대별 Job 구조로 migration한다.

## 6. 노드 활동

### 6.1 몬스터 전투

- 해당 등급·테마의 일반 후보 풀은 최소 2종(`DUNGEON_NORMAL_POOL_MIN_ROWS`)을 검증한 뒤 허용 몬스터를 선택한다. 후보 종수와 실제 출현 마릿수는 다르며 [부록 14 §1.4](14_Monster_Event_Master_Data.md#14-몬스터-노드-편성-규칙)를 따른다.
- encounter는 여러 몬스터를 구성할 수 있다.
- 일반, 엘리트, 보스의 능력치·보상 규칙을 구분한다.

### 6.2 자원과 함정

- FARMING 노드 진입 뒤 Client가 자원 맵 이동과 채집 모션을 재생한다.
- 함정은 자원 이동 중 서버 판정으로 발생한다.
- 감각 성공은 해체 연출 후 채집을 계속한다.
- 감각 실패는 쇠창살 또는 화살 회피 입력을 요구한다.
- 미니게임 점수는 서버가 허용 범위와 현재 activity token을 검증해 결과로 변환한다.
- `FARMING`과 `TREASURE_CHEST`의 공개 pending activity는 현재 `activityToken`, 서버가 계산한 `senseModifierBp`, `displayUnits.basisPointsPerPercent`·`displayUnits.minigameScoreMax`를 전달한다. Client는 이 값을 조작 보정과 점수 제출에 사용하며, 서버는 현재 token과 결과 종류·점수 범위를 다시 검증한다. `claimToken`, 함정 정의와 내부 판정 입력은 공개하지 않는다.
- 저장된 `runtimeGraphSchemaReady`는 `nodeFunctionCooldownRuleVersion=node-function-cooldown-v3`일 때만 재개 검증의 빠른 경로에 사용할 수 있다. 규칙 버전 누락·빈 값·v1·v2는 기존 점유/쿨다운 정규화를 거치며, 함정 단계가 바뀌어도 고정 `claimToken`으로 유효한 채집 점유를 보존한다. 지원하지 않는 버전 문자열은 준비 표식과 무관하게 `RECOVERY_REQUIRED`로 거절하고, 실패한 수동 명령의 정규화·점유 변경은 원본 Run에 게시하지 않는다.

### 6.3 사건과 조우

- 사건 ID, 선택지와 결과는 Run snapshot의 rule version으로 처리한다.
- 다른 소대 조우는 전투개시·협력·후퇴 중 현재 상태가 허용하는 선택만 받는다. 수동 탐험의 협력 UI는 검증 완료 전까지 메이커에서만 표시하며, 출시 클라이언트의 협력 선택 핸들러는 요청 전송 전에 종료한다. 서버·AI·동맹 판정은 유지한다. 동맹은 최대 2팀이며, 서버가 조우 준비 시 `cooperationAvailable`(추가 필드, 없으면 표시)을 내려 제3 소대·만료 쌍·실시간 자동탐험에서는 협력 버튼을 숨기고 같은 조건의 협력 명령은 다른 선택을 기다린다. 자동탐험 AI는 플레이어 소대 대신 협력을 고르지 않는다(2026-10-17).
- 상대의 공개 정보 단계보다 많은 스킬·장비·식별자를 노출하지 않는다.

## 7. Headless 전투

- 출시 클라이언트가 직접 읽는 공개 카탈로그는 `.userdataset`의 `serveronly=false`, `UseService=0`, `UsePublish=1`을 함께 유지한다. `CombatSpatialRuleData`를 포함한 공개 엔트리 메타데이터는 데이터 생성 회귀에서 검사하며 Maker 조회 성공만으로 출시 배포를 확인했다고 판단하지 않는다.

- 공유 보스의 메모리 런타임을 복사할 때 빈 전투 컬렉션을 보존한다. `PlayerRunStateComponent`의 ephemeral 준비·작업 복사·교체와 live auto 메모리 복사는 `CopyValue`를 사용한다. JSON용 빈 분기 제거를 메모리 사본에 적용하면 다음 틱의 `shieldStacks` 길이 조회가 실패한다.
- `TickShields`는 과거 사본의 누락된 `shieldStacks`만 `{}`로 복구한다. 남아 있는 보호막은 원래 수치·만료 틱을 유지하고, 만료 cue는 제거 시 한 번만 생성한다.

| 항목 | 계약 |
|---|---|
| 실행 공간 | ServerOnly |
| logical rate | 20 Hz |
| fixed step | 0.05초 |
| 전투원 | 플레이어 3인 snapshot과 encounter 몬스터 다수 |
| 결과 | 승패, 최종 HP, compact replay cue, reward fact |

- 같은 snapshot, command sequence, rule version과 PRNG state는 같은 결과를 내야 한다.
- 전역 `math.randomseed`에 의존하지 않는다.
- 타깃 동률은 실제 선택기의 안정된 유닛 입력 순서를 따르고, 육각 이웃 탐색은 셀 ID 순서를 따른다. 효과 전체를 entityId 순으로 재정렬하거나 동시에 적용하는 계약은 없다.
- native physics, Client FPS, sprite frame은 판정에 관여하지 않는다.
- 한 전투의 step 수와 replay cue 크기에 상한을 둔다.

`HeadlessCombatLogic:RunBattle(combatantSnapshots, encounter, seed)`는 `InitializeBattleState → EmitBattleSpawnCues → RunBattleTickLoop → AssembleBattleResult`로 실행한다. 실제 틱 처리 순서는 [부록 18 §14.3](18_Technical_Design_Document.md#143-step과-budget)에 둔다. 전투 상한은 일반 1,800틱·보스 2,400틱이며 `TIMEOUT_WINNER=MONSTER`다. 틱 시작 효과 뒤와 같은 틱의 `StepUnits` 뒤에 각각 승패를 확인하여 마지막 유닛 사망이 확정된 뒤 다음 틱 효과를 실행하지 않는다. `EvaluateWinner`는 아군 전멸을 먼저 확인하므로 양 팀 전멸도 MONSTER로 판정한다.
- **서버 실행 분할**: 요청 기반 `RunBattle`, 자동 탐험, 챔피언십은 `HeadlessCombatLogic.SimulationBudget`의 프레임 공유 8ms 목표 예산을 따른다. 완결된 틱/행동 사이에서 cue 예산·임시 상수를 해제한 뒤 네이티브 wait로 다음 실제 프레임까지 양보하고, 반환은 기존 전체 결과로 유지한다. 네이티브 프레임은 시간만 누적하고 단일 타이머 작업을 예약한다. 작업은 기존 계정 업무 경계 안에서 Run을 다시 검증한 뒤 공유 시계·NPC 전투까지 양보하며 처리한다. 대기 중에는 부분 Run을 조회하지 않고 새 시간만 누적하며 완료 후 replay를 게시한다. 타이머 실패·계정 점유·대기 중 사용자 요청은 시간 차감 없이 다음 프레임에 재시도한다. 스케줄러 상태는 비영속이며 저장 스키마·시뮬레이션 규칙 버전·영수증·CAS는 바꾸지 않는다. 단일 원자적 단계·초기화·결과 조립은 목표 예산을 넘을 수 있다.
- **분할 재개와 실패 경계**: 대기 작업은 FIFO로 프레임 실행 기회를 받으며 미사용 기회는 콜백 재개 여유(기본 250ms) 뒤 회수한다. 공유 시계의 현재 Run 재진입은 보류하고 그 안의 보스 합류는 바깥 시계가 진행한다. 전체 배치 실패의 `batchRolledBack` 또는 재진입의 `deferred` 결과는 새 delta가 수락되지 않았음을 뜻하므로 프레임 누적에 한 번 반환한다. 부분 성공의 기존 `combatDebtMs`를 또 누적하지 않는다. 이 표시는 호출 결과/RAM 전용이며 저장 버전·영수증은 유지한다.
- **공유 증분 보스 런타임 (`SHARED_INCREMENTAL_V1`)**: 세 보스(일반·히든·차원)는 `HeadlessCombatLogic:AdvanceBattleTo(state, targetCombatTick)`를 통해 50ms 스텝 단위로 증분 진행한다. 다중 세션 교차 진행 시 `HeadlessCombatResultLogic:PushCueBudget/PopCueBudget`과 `HeadlessCombatActionLogic:PushCombatConsts/PopCombatConsts`로 세션별 버짓과 상수를 격리한다. 전투 계산 중 예외가 나도 이전 바인딩을 복원하고 오류를 전파한다. 공유 보스의 `PushCombatContext/PopCombatContext`도 같은 예외 정리 규칙을 사용한다.
- **수동 전투 라이브 진행 (`LIVE_V1`, 2026-10-22)**: `manual.rules.manualCombatPacing="LIVE_V1"` Run의 플레이어 몬스터·라이벌 전투는 `BeginLiveBattle` → 서버 프레임마다 `AdvanceBattleTo(state, currentTick+n)` → `IsLiveBattleFinished`이면 `FinishLiveBattle`로 진행한다. `FinishLiveBattle`은 `RunBattleTickLoop`과 같은 시간 초과 승자(`TIMEOUT_WINNER`)·END 큐·`MirrorBudgetToSingleton` 순서로 `AssembleBattleResult`를 만든다. 클라 준비 신호(`RequestSharedBossReplayReady`)가 `LIVE_MANUAL_COMBAT_READY_TIMEOUT_MS`(5000) 안에 없으면 서버 시계가 스스로 시작한다. 배속은 공유 보스 배속 RPC를 같이 쓴다. 전투 엔진 예외 시 `faulted`로 멈추고 기존 라이브 복구(`RETRY_SHARED_BOSS`)로 한 번 더 시도한다.
- **Run 단일 권위 시계**: 던전 1틱은 50ms 전투 20스텝(1,000ms)이다. 수동 지도와 자동 탐험의 `AdvanceDungeonTick`은 조합 루트의 포트를 통해 `SharedBossClockSupportLogic:AdvanceMapTick`을 호출하여 보스전과 던전 경계를 함께 진행한다. 자동 Run은 플레이어 소대가 참가해도 이 시계의 소유권을 유지한다. 수동 플레이어가 직접 참가한 LIVE 보스전만 지도 틱을 보류하고 `AdvanceAuthority`의 프레임 시계로 진행하며, 수동 플레이어가 이탈하면 해당 프레임의 남은 시간을 버린다. 플레이어 행동권의 입력 대기에는 서버 프레임을 소비하지 않는다. 자동 보스 즉시 해결 경로도 `AdvanceAuthority`의 같은 비율을 사용한다. 이미 확정한 잔여 시간(`subTickMs`)은 다음 경계에 반영하되 지도·배치 대기의 미처리 시간은 누적하지 않는다. 보스 수·참가 소대 수에 비례하여 던전 틱을 중복 가산하지 않는다.

- **LIVE 배속 요청**: `RequestSharedBossPlaybackSpeed`는 기존 소유자·준비 완료·요청 제한·계정 작업 큐를 거치며 큐 실행 시 Run/보스/combat ID와 실제 활성 참가를 재검증한다. `ExpeditionPresentationRuleData`의 허용 배속만 `_T.sharedBossPlaybackSpeed`에 보관하고 서버 프레임만 시간으로 환산한다. 요청 순서 번호로 예전 선택을 거절하며 클라이언트는 마지막 선택만 미응답 중 1초 간격으로 재전송한다. 성공은 기존 replay-ready도 멱등 해제하고 `speedControl` ACK를 기존 CHUNK 경로로 돌려준다. ACK는 cue·전투 진행·무응답 시계에 영향을 주지 않는다. 구형 클라이언트·새 접속·다른 전투는 서버 1배속으로 시작하며 저장 키·스키마·영수증을 추가하지 않는다.
- **지도 틱 실패 경계**: `AdvanceMapTick`은 한 던전 틱의 전투·RNG·정산·환경 변경을 같은 RAM 경계로 묶는다. 실패하면 호출 전 객체 참조와 값을 복원하고 명령 실패를 전파한다. NPC 행동 선택은 기존 수동 스케줄러가 수행하여 같은 게이지를 두 번 소비하지 않는다. NPC 자동 전투 어댑터는 참가만 확정하고 수동 지도 시간을 앞서 소모하지 않는다.
- **자동 공유 보스 관전**: 참가 roster와 원본 cue 시계를 유지한 완료 LIVE 기록을 기존 `autoBattleReplays`에 게시한다. 기록 게시는 참가 종료의 RAM 트랜잭션에 포함되며 실패한 보상/패배 전이는 관전 완료로 소비하지 않는다. 행동 선택이 정상 완료되고 시계가 새 기록을 만들면 다음 행동을 실행하기 전에 반환하여 기존 재생 ACK를 기다린다. 같은 행동 선택의 후속 틱이 실패하면 새 기록 유무보다 실패 반환을 우선하여 상위 STEP 경계에서 전체를 원복한다. 미완료 관전 커서는 영속 체크포인트와 수동 인계에 포함하지 않는다.
- **동시 보스 처리와 예외**: 보스전은 `bossInstanceId` 정렬 순서, 같은 보스전의 동시 패배는 `partyOrder` 순서로 처리하여 저장 재로드와 해시 순서에 따른 후퇴 위치 변화를 막는다. `AdvanceAuthority`의 예외는 호출 전체의 HP·RNG·큐·영수증·던전 시계를 함께 원복하고 `SHARED_BOSS_CLOCK_FAILED`를 반환한다. 한쪽 전투만 진행한 중간 상태를 공개하지 않는다. 기존 명시적 전이 실패의 수락 단계 보존 및 제한 재시도는 유지한다.
- **공유 보스 패배 전이 실패**: `SharedBossEncounterDomainLogic:DetachParty`는 전멸 후 후퇴·부상·강제 퇴장 처리의 실패를 확인하고 RAM의 HP·참가 슬롯·대원 유닛·기여도·영수증을 호출 전 상태로 복원한다. `EndRound`의 시간 초과 처리는 모든 참가 소대의 변경을 함께 확정하며, 뒤 소대의 처리 실패도 앞 소대의 변경까지 되돌린다. 이미 terminal인 전투도 미완료 패배·라운드 종료를 재시도하되 전투 틱·RNG·피해를 다시 진행하지 않는다. 이 복원은 `MasterDataValueLogic.CaptureTableState/RestoreTableState`로 기존 객체 참조와 빈 컬렉션을 유지하는 RAM 경계이며 영속 저장 취소나 스키마 마이그레이션이 아니다.
- **효과 격리 및 파티별 어그로**: 탐험대 간에는 상호 비공격(휴전)하며 아군 버프·힐·보호막은 자기 소대에만 적용된다. 보스의 공격은 단일 `committedAttackPartyId`에 결속되어 해당 파티만 피격되고 다른 참가 소대는 공격을 계속한다. 어그로는 실측 피해×2 + 힐×1(정수 위협)로 계산하며 110% 초과 시 다음 공격부터 전환한다. 보스 본체의 피격 iFrame은 `lastHitTickByParty`로 공격자 파티별로 분리 관리한다.

## 8. Client replay

- `CombatReplayDirectorLogic`은 현재 cue 목록에 속한 sequence 집합·최댓값을 유지한다. 새 청크는 추가분만 인덱스에 반영하며 목록 교체·외부 길이 변화에서는 다시 구축하고 종료 시 폐기한다. 기존 중복 제거·누락 경고·전투 ID 검사·속도 ACK·진행 신호·END 계약과 cue 순서는 유지한다.
- 상태창의 같은 cue 묶음 갱신은 `CombatInspectionPresenterLogic.Flush`로 합치고, 고정 구조와 시간별 표시를 분리한다. 효과 만료·선택·페이지·언어 변경은 구조 갱신을 일으키며, 충돌 뒤 실제 적용되는 HP/MP·상태와 END는 즉시 반영한다. 모션·투사체·음향·피해·스택 발동을 합치거나 건너뛰지 않는다.

`PlayerRunStateComponent.OnUpdate`는 새 프레임 밀리초에 검증된 LIVE 배속을 한 번 곱해 RAM에 누적하고 `STEP_MS` 단위로 공통 서버 시계에 전달한다. 이미 쌓인 소수 시간·저장 대기 시간·combatDebtMs를 배속 변경 때 다시 환산하지 않는다. 기존 계정 작업·저장 쓰기 중에는 같은 Run의 시간만 대기시켰다가 반영하며, Run 교체·퇴장·프로필 저장 차단 시에는 넘기지 않는다. 경계 실패 전 성공한 전투 단계와 재시도 부채도 다음 작업 사본에 반영한다. 전멸 소대의 후퇴는 저장된 `partyOrder`를 따르며, 목록에 없는 기존 참가자는 ID 정렬 순서로 처리한다. 이 프레임 누적 상태는 저장 키·세션 소유권·영수증을 추가하지 않는다.

EPHEMERAL의 프레임 진행 결과는 이미 소유한 `record.data`에 반영되므로 마지막 진행 분기에서 본문 전체를 다시 복사하지 않는다. 별도 명령의 작업 사본 생성·검증 후 분리 게시와 기존 저장형의 직렬화는 유지한다. 전체 RAM 원복 범위와 cue·전송 커서·보관 다시보기는 같은 시간 경계에서 갱신한다.

공유 보스 `TryJoin`은 분리된 참가 변경 경계를 갖는다. `EnsureRuntime`·`AppendPartyUnits`의 HP 스냅샷 오류와 실제 전투 초기화/대원 생성의 invalid 반환은 기존 기본값 전투로 진행하지 않고 원래 오류를 반환한다. 참가 거절 시 HP·노드·슬롯·역사적 참가/기여도·기존 전투 틱/RNG·재생 큐를 같은 객체 그래프로 복원한다. 이미 살아 있는 전투에는 실패한 난입 소대가 일부 추가되지 않는다.

공유 LIVE 보스의 수신 준비는 새 Entity RAM 형식과 기존 전체 저장 Run 형식에 동일하게 적용한다. `MarkSharedBossReplayReady`는 Run·보스·전투 ID가 모두 일치할 때만 수신을 열며 기존 형식에서는 해당 `GetData` 캐시를 사용한다. 준비 확인만으로 저장 payload·전투 틱·HP·기여도·보상을 바꾸지 않는다. `EPHEMERAL_RUN_V1`의 RAM이 없을 때는 저장 헤더로 대신 진행하지 않는다.

`PlayerRunStateComponent.ReceiveSharedBossReplay`는 기존 Entity의 `UIPresentationEvent`에 `Topic=REPLAY_TRANSPORT`, `Action=CHUNK`, `{runId,replayJson}`을 실어 전송만 맡는다. `ExpeditionPresentationUILogic`의 기존 LocalPlayer 구독이 `ExpeditionCombatSessionOrchestratorLogic.ReceiveSharedBossReplay`로 전달하고, 오케스트레이터가 LIVE/복구 재생의 run·bossInstanceId·combatId를 확인한 뒤 원래 replayJson을 CHUNK로 게시한다. 저장 컴포넌트가 화면/재생 전역을 직접 호출하지 않으며 새 영속 필드·DB 호출·이벤트 타입은 추가하지 않는다.

- 수동 몬스터·보스 조우는 아래 준비 계약을 거친다. Stage3 Ephemeral 수동은 확정 전투 결과·cue·pendingBattle/replay를 같은 Entity RAM에 원자적으로 게시하고 replay staging 실패 시 명령 전 runtime으로 복원한다. legacy 수동은 `pendingBattle` 저장 참조, legacy 자동은 진행 checkpoint/전투 이력으로 복구한다. terminal 보상 저장 실패 시 새 지급 결과를 공개하지 않는 계약은 두 형식 모두 같다.

`PlayerRunStateComponent.BuildPersistenceData`는 호환 직렬화 경로에서 `run.manual.parties[*].lastCombatReplay.cues`만 복사본에서 제외한다. 승패·HP/MP·보상·RNG 결과와 준비 preview·미해결 라이벌 전투·별도 replay 원문은 보존한다. `EncodeData`는 EPHEMERAL_RUN_V1의 RAM 게시에는 이 축소를 적용하지 않아 다음 명령 이후에도 전체 cue를 보존한다. 현행 Stage3 Ephemeral 진행 본문은 Entity RAM에 남으므로 일반 명령마다 이 본문을 ActiveRun에 저장하지 않는다. 기존 196608바이트 상한은 늘리지 않는다.
- `PlacementCombatPresenterLogic`이 56칸 보드의 아바타·몬스터, HP 바·수치, 아군 MP 바, 이동·공격·피격·사망·드롭을 표시한다. MP 숫자 텍스트는 표시하지 않는다.
- HP 0에서는 HP 표시와 이동을 종료하고 배우는 마지막 충돌 위치에 유지한다. `DEATH`에서 기존 드롭을 한 번 시작하며 일반 몬스터는 `dieRuid`를 Onetime으로 재생한다(0.18초 유지 + 0.17초 페이드). 보스는 `SPAWN.boss`로 구분해 `UIPresentationRuleData.BOSS_DEATH_HOLD_SECONDS`(1.6초) 유지 + `BOSS_DEATH_FADE_SECONDS`(0.55초) 페이드를 적용하고, 유지 중 `PlacementBossDeathPresenterLogic`이 일정 박자(`BOSS_DEATH_BLAST_INTERVAL_SECONDS`)의 연쇄 폭발·붉은 점멸·부풀기와 마지막 대폭발(`ScreenShakeData.BOSS_DEATH` 흔들림)을 그리고, 대폭발 순간 공유 보스 토벌 데이터의 `dropRows`(모든 소대 몫을 합친 전리품)를 일반 드롭 계층으로 쏟아내며(2026-10-05) 사망 재생 배속은 최대 1.5배로 제한한다(최소 0.4초). 아군·라이벌 아바타는 메이플 기본 `Dead` 사망 동작을 재생한다(1초 유지 + 0.35초 페이드). 사망 시계는 네이티브 초기화 뒤 시작하며 배속·일시정지를 따른다. 동시 사망은 병렬 진행하고 `END`는 충돌 대기열과 모든 사망 연출 종료 뒤 승패 마감을 시작한다. 일반 승리 0.4초·보스 승리 `BOSS_VICTORY_OUTRO_SECONDS`(1.4초)·패배 1.1초 마감 후 완료 콜백을 한 번 전달하며 기존 후속 2초 대기는 더하지 않는다. 건너뛰기는 즉시 퇴장하고 화면 이탈은 진행 중인 사망을 취소한다.
- 현재 보드 진입 시 기존 횡스크롤 배우·속도/복귀 조작을 숨긴다. 보드의 Inspection/ReplayControls `Speed5` 버튼 하나가 `REPLAY_SPEED` 순서(0.5→1→2→0.5)로 배속을 바꾸고 현재 배속을 표시하며(Speed10·Speed20은 숨김, 2026-10-16) 준비 단계부터 선택할 수 있다. CombatReplayDirectorLogic.StartReplay는 유효한 기존 속도를 유지하고, 새 클라이언트 세션에서는 기본 1배속을 사용한다. LIVE 보스전의 속도는 서버에서 검증한 뒤 해당 Run 전체의 시간 배율로도 적용한다. 일반 확정 기록의 속도는 시각 재생에만 적용한다. 피해·보상은 항상 서버가 확정한다.
- `WINDUP`에서 시작한 공격을 같은 대상의 `ATTACK`에서 중복 시작하지 않는다. MP cue는 `SkillVisualData.skill_power_strike`의 동작과 대상 부착 이펙트를 재생한다.
- 렌더 계층은 육각 칸 → 아군·몬스터 배우 → 드롭 → HP·전투 문구다. 드롭 표시 슬롯은 재사용하며 비활성/수량 0 표시는 비운다.
- 완료 리플레이는 `BeginWithCompletion`으로 재생한다. 종료·화면 이탈 시 드래그·타이머·이동·스킬 이펙트·드롭·완료 콜백을 정리한다. 화면 이탈은 서버 명령 취소와 같지 않다.
- 보드의 투사체·타격·장판은 공통 객체 풀을 사용한다. 동시 이펙트는 모두 재생하고 완료된 유휴 객체만 최대 32개 보관하며, 전투 종료·교체 시 모두 정리한다. 재사용 때 회전·배속·색·반전·프레임 범위를 복원하고 이전 재생의 완료 이벤트를 토큰으로 거절한다. 배우 부착 스킬 풀도 재시전·전투 세대를 확인한 완료 구독을 사용한다. 일반 스킬의 완료 impact job은 기본 공격과 같은 1초 정리 규칙을 따른다. 이는 클라이언트 연출 수명 변경이며 서버 스킬 효과와 저장·DB 크레딧 경로는 유지한다.
- 미확인 일반 전투는 Stage3 Ephemeral에서는 같은 접속 RAM에서만 다시 보여 주며 접속 종료 뒤 ACTIVE run 자체를 재개하지 않는다. legacy 저장본은 재접속 시 저장된 기록을 처음부터 재생한다. `ACK_BATTLE_REPLAY`/`AUTO_ACK_REPLAY`는 대기만 해제하고 피해·화물을 다시 적용하지 않는다. 신규 공유 보스전의 권위 시간은 서버 프레임과 검증된 LIVE 배속으로 진행한다. ACK와 감상용 일시정지는 권위 시간을 진행·정지시키지 않는다. 일반 전투의 확인 전 행동 잠금은 유지한다.
- 클라이언트는 피해·target·RNG·승패를 다시 계산하지 않는다. 화면의 크기·자산·레이어 상세는 [부록 10 §6.9](10_Dungeon_Exploration_Details.md#69-현재-2d-표시와-후속-플랫폼-확장), UI 흐름은 [부록 16 §8](16_UI_Implementation_Spec.md#8-전투-화면)에 둔다.

## 9. 저장과 복구

- QuestProgress·AchievementProgress의 `GetData`와 `CreateWorkingCopy`는 `ObjectiveProgressPayloadPolicyLogic.Normalize`의 같은 지원 V1·구형 컬렉션·유한 비음수 정수 시각 검증과 기본값/UTC 보충을 사용한다. 전체 입력 검증 전에 기존 컬렉션을 초기화하지 않으며 facts·진행 행·claimed·추가 필드를 보존한다. GameplayFactOutbox의 `NormalizeData`는 지원 V1 pending 맵 또는 중복 ID 없는 연속 구형 배열과 receipt 시각 맵을 전체 검증한 뒤 정규화한다. 손상·미지원·혼합/희소 배열을 빈 상태로 해석하지 않는다. `Store`의 직렬화 실패는 Stage·PrepareDrain에 반환되어 기존 업무/UoW 실패 복원을 따른다. DB 키·스키마 버전·fact ID·영수증 보관·지연 저장 계약은 유지한다.

- 지원 문의 알림의 `SupportDiscordStorageLogic.ResolveReadyDelivery`는 발견·발송 양쪽에서 같은 문의 v1·실제 저장 키·안내 버전 5/6/7·기한·배송 상태·시도/대기 값을 검증한다. 미래 버전·미지원 배송 상태는 전송/CAS 없이 원문을 보존한다. 실제 누락인 구형 시도/대기 필드는 기존 0 기본값을 유지한다. 시도 횟수는 비음수 안전 정수이며, 기존 재시도 계산이 만든 소수 밀리초 마감시각은 유한 숫자로 그대로 읽는다. 상태 전이는 기존 discord 분기의 미지 필드와 선택형 v1 header를 보존하면서 알려진 필드만 바꾸고, SENDING 진입은 이전 messageId를 비운다. 진입·완료 한도는 같은 DISCORD_MAX_ATTEMPTS 정책을 사용하며 기존 CAS·응답 유실 후 재시도 계약은 유지한다.

- 우편 읽기는 저장 형식 검증 뒤 정규화한다. `PlayerGeneralMailComponent.ValidateStoredData`는 미지원 mails/delivered/claimed 분기와 미래 collection header를 원문 보존·거절하며, 구형 우편 배열의 누락/중복 ID를 변환으로 삭제하거나 덮어쓰지 않는다. 정상 v1 map·배열과 누락 legacy 컬렉션의 보충, UTC 변환 및 미지 필드는 유지한다.
- `PersonalMailQueueStorageLogic.ValidateStoredState`는 배송 큐와 ACK ledger를 이관·배송·CAS 이전에 검증한다. v1→v2는 분리된 원본에서 완료 행을 ACK로 옮기며 기존 timestamp·미지 필드를 보존한다. `EncodeState`는 deliveries의 빈 배열을 명시하고 나머지 envelope를 그대로 저장한다. 개인 큐·전역 캠페인의 실제 누락은 기존 초기화 경로를 유지하지만 존재하는 빈 문서는 기존 오류 코드로 거절한다.
- 전역 우편 신규 등록은 v1 행의 선택 필드 `templateSnapshot`에 발송 내용을 고정한다. `GlobalMailCampaignStateStorageLogic`은 사본 존재 시 버전·필드·첨부 JSON을 검증하고 손상/미지원 사본을 현재 템플릿으로 대체하지 않는다. 사본이 없는 출시 행의 종전 배송·회수·멱등 계약은 유지한다. `MAIL_CAMPAIGNS_MAX`는 활성 건수에만 적용하며 회수 이력과 ID는 영구 보존한다. 운영 상세는 등록 사본을 표시한다.
- 전역 우편 이력 분할은 `BuildCampaignWrite`로 한도 내 쓰기를 계산하고 `SaveCampaignState`가 이전 루트 원문 보관 → ACK/최신 읽기 확인 → 루트 CAS 순서로 수행한다. v1/v2를 모두 읽으며 v2의 `historyPageKey` 연결에서 루트의 활성 행과 회수 이력을 복원한다. 불변 페이지는 인스턴스에서 캐시하고 세션 종료 시 비운다. 참조 페이지 누락·손상·순환·잘못된 revision·stale 읽기는 새 발송/회수/지급을 차단한다. 분할 뒤 구버전은 거절하므로 배포·롤백은 DB 명세의 호환 경계를 따른다.
- 전체 우편 단건/일괄 수령은 현재 서버 발송 기록의 활성 상태를 확인한 뒤에만 `GrantAttachmentWithApproval`의 캠페인 유료 지급 승인을 전달한다. 기존 미수령 전체 우편에도 적용하지만 기수령 원장과 잔액을 소급 변경하지 않는다. 일반 개인 템플릿의 유료→무료 방어와 FROZEN 전용 energy/leagueTicket 제한은 유지한다. 운영 보상 큐 확정 뒤 `NotifyDeliveryRevision`을 전달하고 알림 예외는 확정된 발송을 실패로 바꾸지 않는다.
- 유료 전체 우편의 새 수령에는 같은 UoW에서 우편 행의 `campaignPaidCrystalGranted`를 기록한다. 서버 조회의 `paidCrystalAttachment`는 미수령 전체 우편·새 유료 수령·기존 FROZEN 승인에만 true이며, 표시용으로 읽을 때 원본을 저장하지 않는다. 과거 무료로 수령한 전체 우편의 표시와 잔액은 유지한다. 우편함 요약 및 보상 카드도 이 구분을 사용하며 유료/무료 카드의 합산 ID를 분리한다.
- `LiveOpsOverrideSupportLogic.Load`는 실제 누락과 존재하는 빈 문자열을 구분하며, envelope·revision·items 버전 오류를 원문 보존·거절한다. 예약 공지는 오래 기다린 기한 우선, 동률이면 priority 내림차순·ID 오름차순으로 선택한다. 선택한 공지만 다음 반복 시각을 갱신하며 표시 시간은 인스턴스 경과 시간으로 보장한다. 대기 중 삭제/종료된 공지는 발행하지 않는다.
- `GeneralMailLogic.IsClaimed`는 기존 우편 플래그 또는 영구 claimed ledger를 같은 지급 완료 근거로 판단한다. 단건/전체 수령·운영 영수증 용량 계산·표시·terminal 이력 정리가 이 판정을 공유한다. 구형 행의 claimed=false가 기존 수령 timestamp를 무효화하지 않으며 새 action ID로도 재지급하지 않는다. 신규 수령의 기존 자산+우편+운영 영수증 UoW 저장 경계는 유지한다.

- 하급·중급·상급 마나석은 탐험가방 전용 아이템이다. 종료 시 회수 규칙 적용 후 전량 메소로 자동 정산하고 영구 인벤토리·창고·지갑 보유분으로 지급하지 않는다. 구 지갑 필드의 무보상 0 정리 호환 처리는 진행 중 가방과 확정된 정산 영수증을 변경하지 않는다.

- PlayerDBManagerComponent가 로그인 때 구형 주소를 포함한 13개 stable key를 한 BatchGet으로 조회하고 `PersistenceAccountLayoutLogic`이 물리 묶음을 논리 도메인으로 확장한다. 변환된 계정의 권위 루트는 10개이며 형식 손상 시 구형 잔존 키로 fallback하지 않는다.
- hydrate·migration 이후 LoadComplete/LoadSucceeded를 설정하고, Run lock 복구 저장·로그인 훅까지 성공한 뒤 RequestReady로 외부 요청 gate를 연다.
- 로그인 Registry는 DBManager가 전달한 유효성·로드 성공 조건을 실행 시작 전과 각 훅 완료 뒤 확인한다. 훅 저장 실패로 계정이 차단되면 뒤 훅과 autosave 등록·LOAD_OK를 생략하고 원래 terminal 실패를 유지한다. 훅 실행 중 RequestReady=false 자체는 실패가 아니다.
- ProfileCode 저장소와 UserId 구주소 저장소의 일괄 조회·페이지 조회 오류에는 같은 서버 로드 재시도 정책을 적용한다. 크레딧 소진(1000005), 시도 상한, 비활성 대기 정책은 종료하며 부분 계정·payload 해석 오류를 자동 재시도하지 않는다.
- `PersistenceBootstrapWriteBatchLogic.ReadStoredAccount`는 현재/구주소의 조회·페이지 처리·bundle 확장·검증을 같은 경계에서 처리하고, `LoadBootstrapStoragePayloads`는 계정 선택과 구주소 복사 적재를 담당한다. `ValidateLoadedPayloads`는 실제 존재하는 도메인의 빈 문자열·누락 Value·문자열이 아닌 값을 `ACCOUNT_DOMAIN_STORED_INVALID`로 거절한다. ProfileCode의 손상된 값에서 UserId 구주소로 폴백하거나 신규 계정 기본값을 적재하지 않는다. 정상 bundle이 권위를 가진 경우 폐기된 구 member 키는 검사 대상에서 제외하며, 조회에서 키가 아예 빠진 신규 계정과 구주소 이관은 기존 경로를 유지한다.
- `PlayerResourceMigrationSupportLogic.SupportRepairMisfiledWalletKeys`는 기존 `wallet.gold` 등 GOLD 저장소의 잘못된 배치를 수량 그대로 `gold`에 옮긴다. 모든 원본 수량·현재 gold·전체 합산이 안전한 비음수 정수인지 먼저 검사하며, 음수·소수·비유한 값·정밀도 상한 초과는 `RESOURCE_MISFILED_GOLD_INVALID`로 실패시켜 working copy를 게시하지 않는다. 정상 이관은 영수증·다른 재화·미지 필드를 유지하고 다시 읽어도 중복 지급하지 않는다.
- Resources 이관은 최상위 schemaVersion이 1~4의 정수일 때만 기존 버전별 단계를 적용한다. 0·소수·문자열·비유한 값은 `RESOURCE_SCHEMA_INVALID`, 버전 누락은 `RESOURCE_SCHEMA_MISSING`, 미래 정수 버전은 `RESOURCE_SCHEMA_FUTURE`로 필드 보충 전에 거절한다. 영수증 정리도 `COMMITTED`·`COMPENSATED`·`GRANTED` 중 공유 ACK가 끝난 행만 제거하며, `DEBITED`·알 수 없는 상태·상태 누락·해석할 수 없는 행은 미확인 거래 근거로 유지한다.
- `ResourceEconomyCatalogLogic.BuildInitialWallet`은 검증된 초기 잔액과 함께 기존 지원 map header `schemaVersion=1`을 작성한다. 신규 계정의 첫 재로드가 header 보충만으로 Resources dataVersion을 추가 변경하지 않는다. 구형 지갑 읽기·버전 검증·잔액/영수증 보존과 migration은 그대로 유지한다.
- `SupportMigrateResourceSchemaVersions`의 1→2→3→4 전이는 새 필드가 실제로 없을 때만 에너지·지갑·receipt 순서를 보충한다. 구형 버전 표시와 함께 이미 존재하는 잔액·에너지 초과 보유·receipt FIFO·미지 필드를 기본값으로 초기화하지 않으며, 후속 정책 정규화와 receipt 정리는 각 소유 계약을 적용한다.
- `SupportBuildReceiptOrder`는 applied/financial 양쪽에 동일한 순서 불변조건을 적용한다. 실제 영수증 ID만 중복 없이 FIFO로 보존하고 미등재 receipt는 정렬하여 보충하며, schemaVersion·sentinel·없는 ID는 보유량 제한에 포함하지 않는다. applied의 핀·에너지 보조 행 정리 계약은 유지하고, financial의 완료 행 정리는 배열 중간 삭제 없이 한 번 순회하여 남은 순서를 구성한다.
- `SupportIndexAppliedOperation`은 owner pin 정보가 없는 일반 변경에서는 영수증과 FIFO 위치만 기록한다. 진행 중 탐험·작업의 소비 영수증과 보조 비용을 먼저 삭제하지 않으며, 기존 `PrepareForPersistence`가 완전한 owner pin을 수집한 뒤 같은 개수·바이트 한도를 적용한다. 명시적 pinSet이 있는 호출과 로그인 migration의 기존 정리 경로는 유지한다.
- boolean 완료 표식을 사용하는 소비·지급·교환은 순수 payload 판단인 `ResourceLedgerDomainLogic.ReadBooleanReceipt`에서 부재/완료/미지원 상태를 구분한 뒤 지원 로직에서 변경한다. 존재하는 false·숫자·문자열·다른 구조의 receipt는 신규 요청으로 재소비·재지급하거나 덮어쓰지 않고 `OPERATION_RECEIPT_UNSUPPORTED`로 보존한다. 시장 환급·결제의 구조형 receipt는 각 기존 해석 계약을 유지한다.
- `ResourceLedgerDomainLogic.ApplyToPayloads`는 GOLD·WALLET·STACKABLE 목적지의 지급 후 잔액을 하나의 계획으로 먼저 검증한다. 잘못된 기존 잔액이나 안전 정수 범위 초과는 `RESOURCE_RANGE_INVALID`로 거절하며 어느 payload도 일부 변경하지 않는다. 검증된 계획만 함께 반영하고, 외부 업무 영수증과 저장은 기존 호출자의 책임으로 유지한다.
- `DimensionCrystalSplitLogic.CreditGraded`는 유료·무료 복원 모두 비음수 안전 정수 금액과 합산 후 총량을 검증한다. 무료 복원도 음수·소수·범위 초과를 보정하여 성공 처리하지 않으며 `AMOUNT_INVALID`/`RESOURCE_RANGE_INVALID`에서 원문을 보존한다. 정상 무료 복원은 총량만, 유료 복원은 총량·유료분을 함께 증가시키고 운영 영수증·재시도·저장은 기존 호출자가 소유한다.
- 선택 저장 필드 `paidDimensionCrystal`의 판정은 `ValidateStoredPaidShare`가 소유한다. 구형 필드 누락은 허용하되 존재하는 값은 비음수 안전 정수여야 한다. 로드 migration은 미지원 값을 `RESOURCE_PAID_CRYSTAL_INVALID`로 원문 보존·거절하고 저장 validator도 같은 계약을 적용한다. `Settle`은 미지원 원본을 숫자 변환·내림·0으로 치환하지 않으며 정상 숫자 유료분의 무료 우선 소비 후 총량 이하 정리만 수행한다.
- `SupportAddWalletOnce`는 legacy 별칭을 canonical wallet ID별 지급 계획으로 합산한 뒤 전체 목적지 잔액을 검증한다. 실패 시 draft 잔액·버전·완료 receipt를 바꾸지 않으며, 검증된 계획만 함께 적용한 뒤 기존 boolean 완료 표식을 기록한다. 정상 별칭 지급과 저장 후 중복 요청의 반환 계약은 유지한다.
- `SupportRefundConsumedEnergy`는 소비·환불의 boolean 표식과 기존 소비→환불 연결을 에너지 회복보다 먼저 판정한다. 미지원 증거는 `OPERATION_RECEIPT_UNSUPPORTED`로 원문을 보존하고, 신규 환불의 기록된 비용은 양의 안전 정수여야 한다(`ENERGY_COST_INVALID`). 비용이 실제로 없는 구형 기록만 기존 카탈로그 비용을 사용한다. 정상 boolean 환불 표식 또는 비어 있지 않은 기존 연결은 중복 환불하지 않고, 신규 환불은 잔액·연결·완료 표식을 함께 기록한다.
- `OperationalFlagLogic`의 주기 확인은 읽기가 진행 중이면 대기 요청을 소모하지 않는다. 이전 읽기 중 변경된 revision은 기존 generation 판정으로 오래된 결과를 버리고, 읽기가 끝난 다음 프레임에 새 저장 상태를 확인한다. 확인 전 신규 진입 차단과 기존 운영 주기·유효 시간은 유지한다.
- `SharedStorageBatchLogic.Write`와 `TransferMarketStorageLogic.ReadRetiredRecord`의 global/user 주소 선택은 profileCode로 명시적으로 분기한다. 선택된 handle의 부재가 다른 owner namespace로 폴백하는 조건이 될 수 없다. 정상 네이티브 부분 ACK·원본 값·호출 횟수와 호출자의 실패 처리 책임은 유지한다.
- `ReadRetiredRecord`는 기존 global 문서의 listingId가 `retired:<listingId>` 조회 키와 일치하는지, 사용자 문서의 sellerProfileCode·전체 release operation이 해당 profileCode·`mr:` 조회 키에 묶이는지 검증한다. 불일치는 `MARKET_ARCHIVE_INVALID`로 거절하고 원문을 보존한다. 기존 버전 표식 없는 archive와 미지 필드를 다시 쓰거나 새 스키마로 바꾸지 않는다.
- 연맹 상점의 `alliance-shop:` 개인 GRANTED 영수증은 기존 marketAckPending 표식으로 공유 SHOP_ACK의 DELIVERED까지 pin한다. 남아 있는 legacy 표식 누락도 정리하지 않고 재전송에서 재지급 없이 보충한다. `SupportAcknowledgeAllianceShopGrant`는 공유 완료 확인 후 기존 Resources UoW로 개인 pin을 해제하며, 완료 영수증 부재는 no-op이고 실패는 재시도 가능 상태로 반환한다. 미지원 header/표식은 거절하고 새 금융 상태·키·버전을 추가하지 않는다. 이미 소실된 과거 증거의 복구와 구형 writer/caller의 pin 생성·해제를 포함한 전체 혼합 버전·롤백 보장은 확인하지 못했다.
- `SupportBeginWalletDebit`의 기존 operation 재전송은 fingerprint뿐 아니라 `DEBITED`·`COMMITTED`·`COMPENSATED`의 알려진 debit 상태를 확인한다. 누락·미지원 상태나 credit의 `GRANTED` 상태를 차감 증거로 해석하지 않고 `OPERATION_STATE_INVALID`로 거절하며 원문·잔액을 보존한다. Commit/Compensate와 같은 상태 전이 계약을 따르고 정상 재전송을 다시 차감하지 않는다.
- `SupportCompensateWalletDebit`는 모든 메소·지갑 환급액과 지급 후 잔액을 먼저 검증한다. 하나라도 거절되면 잔액·버전·`DEBITED` 영수증을 그대로 유지한다. 전체 검증 후 잔액을 함께 반영하고 한 번만 `COMPENSATED`로 전이하며 재로드·재시도는 추가 지급하지 않는다. 금액·범위·키 오류 코드와 기존 지급 목적지를 유지한다.
- 선택 지갑·영수증·설정 map은 `SupportStoredMapError`의 같은 누락·구형 무버전 허용 계약으로 검증하고, audio/display는 별도의 필수 버전·필드 계약으로 검증한다. 손상된 `wallet`·`appliedOps`·`financialOps` 등을 신규 기본값/빈 영수증으로 교체하지 않는다. 실제 누락 필드와 버전 없는 구형 ledger의 기존 보충 경로, audio/display의 기존 오류 코드는 유지한다.
- 선택적 `energySpendAmounts`·`energyRefunds`의 누락 보충은 다른 잔액·설정 변경 여부와 독립적으로 수행한다. 기존 map과 적용/환불 표식은 덮어쓰지 않고, 보충 자체를 migration 변경으로 기록하여 JSON 저장 후 재로드에도 한 번만 반영한다. schema marker 전이는 버전 단계 메서드가 소유하고 마지막 직렬화 단계에서 다시 설정하지 않는다.
- `mutationConfigs`는 부모 map뿐 아니라 테마별 저장 config의 버전도 같은 `SupportStoredMapError` 계약으로 확인한 뒤 런타임 DTO 정규화를 호출한다. 자식의 미래·잘못된 버전을 현재 v1 config로 덮어쓰지 않는다. 정상 v1과 버전 표식 없는 구형 config는 기존 경로로 읽는다.
- 저장 검증이 허용한 버전 표식 없는 구형 map은 `legacyMapKeys`로 분류하고, migration이 같은 map의 schemaVersion만 1로 보충한 뒤 직렬화한다. 읽기 허용과 저장 시 필수 header가 서로 어긋나지 않으며, 잔액·적용/환불/진행 영수증·기존 map 행을 빈 데이터로 교체하지 않는다.
- `SharedStorageLogic.Get`은 네이티브 성공/nil·NotFound를 실제 부재로, 저장된 빈 문자열을 기존 값으로 구분한다. `OperationalFlagLogic.LoadState`는 기존 운영 상태 문서가 빈 문자열이면 기본 플래그/구형 플래그로 폴백하거나 초기화하지 않고 기능 진입·수정을 차단한다. 실제 문서 부재의 기존 초기화 경로는 유지한다.
- `DurableOutboxPortLogic.ResolveOutbox`는 reserve/list/ack의 분기 해석을 함께 소유한다. 누락된 구형 분기만 새 v1 outbox를 만들 수 있고, 기존 비-table·미지원 버전은 `OUTBOX_BRANCH_INVALID`/`OUTBOX_SCHEMA_UNSUPPORTED`로 예약·ACK를 거절하며 원문을 보존한다. 미지원 분기는 경고와 빈 조회 목록으로 처리하여 현 버전의 배송 요청으로 노출하지 않고 삭제·초기화하지 않는다. 정상 v1·무버전 구형 분기, 기존 row/미지 필드, detached 목록과 중복 요청 계약은 유지한다.
- `AccountMigrationLogic.MigrateDomainPayloads`는 같은 실행 목록으로 필수 컴포넌트 확인·전체 hydrate·순서별 migration·변경 payload 수집을 연결한다. Characters→Resources→Inventory→Squads→PendingJobs→ActiveRun의 기존 순서와 Resources의 탐험·작업 pin 입력을 유지하고 첫 실패에서 후속 migration을 호출하지 않는다. 실패는 저장 후보 없이 기존 오류 계약으로 반환하며, 모두 성공한 뒤에만 승급 선택 복구·구형 스킬 조각 접기와 changed 도메인 수집을 수행한다. 입력 원본·키·스키마·저장 순서는 변경하지 않는다.
- setter는 dirty와 SaveGeneration을 증가시킨다.
- checkpoint와 autosave는 변경된 논리 도메인을 선택한다. Stage3 Ephemeral ACTIVE 진행은 PlayerRunState/PendingJobs의 서버 runtime과 분리되어 dirty 대상이 아니므로 30초 checkpoint와 다른 업무 저장에 진행 본문이 포함되지 않는다. legacy/J2 진행은 기존 선택 저장을 유지한다. 부분 원자 저장이 QuestProgress·AchievementProgress·GameplayFactOutbox 중 하나를 선택하면 나머지 dirty 사실 도메인도 같은 저장에 선택하여 진행과 ACK를 함께 확정한다. 그 밖의 PlayerCore+Resources 및 사실 묶음 미선택 멤버는 마지막 성공 저장본으로 채우며 관련 없는 dirty 메모리를 함께 확정하지 않는다.
- 새 수동 `StartRun`은 사전 검증 이후, 이전 CLAIMED run과 연결된 미확인 리그 결과를 `PreserveClaimedRunBeforeDispatch`로 복구·저장한 뒤 ActiveRun을 교체한다. 이미 메모리에서만 복구된 pendingSettlement도 포함하며 보존 저장 실패 시 기존 완료 run을 유지한다. 불확실한 네이티브 저장은 기존 계정 차단·재접속 재로드를 따른다.
- Client mutation은 `PersistenceUnitOfWorkLogic`으로 참여 payload를 snapshot하고 변경된 논리 도메인을 물리 키로 변환해 원자 저장한 뒤 전체 물리 success key를 확인해야 성공 응답을 보낸다. `atomic`·`saveAll` 선택지는 없으며 유료 영수증은 전용 원자 저장 경로를 사용한다. 독립 dirty autosave는 Batch 경계를 유지한다.
- `PersistenceWritePipelineLogic.CanUseSingleKeyBatch`는 영수증 없는 단일 League 키의 `LEAGUE_SETTLEMENT_ACK`도 허용한다. 최종 경제 이력 changeCount=0·운영 영수증 없음·전체 ACK와 저장 세대 검증이 필수이며, 시즌 보상 등 복수 참여자는 기존 Transact를 유지한다. AUTO_STEP/AUTO_ACK_REPLAY/AUTO_TAKEOVER/MANUAL_COMMAND 허용 사유는 legacy/J2 저장 진행에 대한 호환 최적화다. Stage3 Ephemeral 일반 진행과 전환 예약은 저장을 열지 않는다. 실제 Stage3 takeover는 PendingJobs 작은 header 제거·ActiveRun 작은 header·Characters(+필요 참가 제한)의 UoW이며, 정산·지급·입장 비용은 기존 원자 저장과 불확실 결과 차단을 그대로 사용한다.
- UoW 저장 실패 시 참여 소유자의 `RestorePayload`로 메모리를 복원한다. 결과가 불확실하면 `BlockUnsafeSaves`가 후속 저장을 차단한다. 메모리 복원은 이미 반영된 저장을 취소하지 않는다. 개인·공유 저장을 함께 바꾸는 시장 작업은 영속 의도와 outbox를 보존하고 전역 결정 확인 또는 확정 거절에 따른 보상으로 복구한다.
- 유료·운영 영수증을 한 `PersistenceUnitOfWorkLogic.Commit`에 동시에 지정하면 `PERSISTENCE_RECEIPT_CONFLICT`로 거절하고 참여 payload를 복원한다. dirty 표시·저장·변경 없는 성공 응답보다 먼저 검사하여 거절한 변경이 다음 autosave에 남지 않도록 한다.
- 13개 payload 소유자는 공유 읽기 캐시 `GetData()`와 분리된 명령 사본 `CreateWorkingCopy()`를 제공한다. 현재 `ObjectiveProgressLogic.ApplyClaim`은 자격 검사 전에 공유 캐시의 주기·milestone을 계산하며, UoW 시작 전 거절에는 rollback이 실행되지 않는다. 이후 `BuildSnapshot`은 재계산 변화가 없으면 `Store`를 생략할 수 있다. 저장된 진행·facts·core에서 파생한 캐시 계산과 실제 수령의 `Store`·UoW Commit을 구분한다. `RestorePayload`는 같은 문자열을 복원해도 읽기 캐시를 폐기하며 migration을 다시 실행하지 않는다.
- UserLeaveEvent에서는 `GameRequestBridgeComponent`가 부착된 경우 `GameRequestBridgeSupportLogic:ReleaseRequestState(playerEntity)`로 대기 요청·제한 상태를 정리하고 `PlayerSaveCoordinatorComponent:FlushOnLeave(leaveHooks)`를 호출한다. `leaveHooks`는 `PlayerBootstrapLogic:BuildLeaveLeagueHooks`가 만드는 리그 콜백(`manualSettled`·`autoSettled`·`abandoned`)이며, 저장 계층이 리그를 직접 참조하지 않도록 주입한다. Closing으로 신규 작업을 차단하고 진행 중 계정 작업·저장·bootstrap을 drain한 뒤, Stage3 terminal runtime은 exact settlement draft/header로 fence하여 정상 정산을 시도하고 성공한 판은 리그 콜백으로 채점한다. 그 다음 남은 ACTIVE Ephemeral manual/auto만 0보상·입장비 미환불로 header/Characters 제한을 정리하고(`deferKeys`로 즉시 쓰지 않음) RAM을 해제하며, 유실된 리그 엔트리는 `abandoned` 콜백(`LeagueApplicationLogic:ResolveEntryAfterAbandon`)이 처리한다. 마지막으로 기존 dirty key를 재수집해 `USER_LEAVE` 한 번의 쓰기로 저장한다. terminal fence·abandon 저장 실패는 unsafe save 차단으로 fail closed하며 강제 종료의 플랫폼 저장 보장으로 해석하지 않는다.

- 리그(`squad-league`)를 포함한 모든 탐험이 항상 `EPHEMERAL_RUN_V1` 작은 헤더만 durable하게 남긴다. `EPHEMERAL_EXPLORATION_WRITER` 플래그와 reader-first 전환·리그 legacy 예외는 제거되었고, 로그인 시 pre-ephemeral 저장본(`liveCheckpoint` 포함)은 `LEGACY_RUN_DISCARD`로 폐기한다.
- 물리 success key를 그 쓰기에서 선택한 논리 도메인으로 매핑한 뒤 저장 당시 generation도 일치할 때만 dirty를 해제한다. timeout·불완전 ACK는 확정본 cache를 갱신하지 않고 기존 안전 차단을 유지한다.
- `LIVE_INLINE_V1/V2/V3` reader는 항상 유지하고 writer만 `InlineSessionWritesEnabled`로 제어한다(기본 true). V2는 정확히 같은 고정 입력을, V3는 누적 의사결정·완료 파티 전투 기록도 별도 불변 본문으로 분리한다. 기록은 잘라내거나 재시뮬레이션하지 않으며 8구간/총 8청크 한도를 넘으면 새 전체 본문으로 합친다. 선택한 inline 원문은 다른 모든 작업을 포함한 최종 PendingJobs 한 값과 같이 커밋하며, 저장 확인 전에는 이전 저장본이 참조하는 본문을 삭제하지 않는다. 일반 진행 결과는 서버 메모리에서 응답한다. 소유 저장 제출 전 실패는 그 호출에서 만든 미게시 본문만 정리한다. 실제 native 제출 여부의 서버 로컬 객체 witness는 정리 판단에만 사용하며 인스턴스 간 fencing 증거가 아니다. 제출 이후 timeout/불완전 ACK/예외는 본문을 보존하고 기존 안전 차단으로 처리한다. 다른 작업 때문에 owner가 커지면 inline 본문들을 먼저 불변 main으로 외부화한 뒤 owner를 확정하며 세대가 바뀐 초안으로 덮어쓰지 않는다.
- DataStorage를 전투 내부 tick·렌더링 OnUpdate·짧은 animation timer에서 직접 호출하지 않는다. 자동 `AUTO_STEP`은 서버 탐험 행동 단위 요청으로, 일반 행동 상태는 메모리에 반영하고 변경분을 주기 체크포인트에 저장한다. 저장 참조와 크기 제한은 [부록 02](02_DB_Table_Spec.md#탐험-전투-재생과-분할-체크포인트)를 따른다.
- 재접속 시 수동 정지점, 소대별 자동 Job, 정산 대기 상태를 복구한다.
- 자동 리플레이의 닫힌 구간+tail은 총 8청크 안에서 유지하고 초과 전 전체 원문으로 합친다. player `lastCombatReplay`를 별도 이력과 공유 저장한 경우에도 읽기/응답/다음 행동 전에 독립된 원문으로 복원한다. 새 본문 준비·main 성공·PendingJobs 확정·캐시/공개·이전 참조 차집합 삭제 순서와 구/신 reader 호환을 유지한다. writer 플래그 해제는 decoder 제거나 과거 저장본 복귀 권한이 아니다.
- 크레딧 관측은 `DiagnosticLogLogic`의 제한된 서버 메모리 버킷으로 실제 네이티브 호출과 페이지를 기록한다. 키별 UTF-8·Transact 배수의 추정치이며 실제 플랫폼 잔액이 아니다. 관측 예외는 저장/조회 결과를 바꾸지 않는다. 공용 저장의 1000005는 즉시 재시도를 중단하고 원래 코드·재시도 가능 여부를 상위 CAS 루프까지 전달한다. 정상 탐험 간격을 늦추는 예산 차단은 추가하지 않는다.
- 개인 우편의 온라인 ingest는 계정 작업 소유권을 확보한 뒤 읽는다. 준비 전·종료 중·다른 작업 중이면 DB를 읽지 않으며 로그인 훅은 기존 bootstrap 경계에서 직접 ingest한다. 배송 CAS 이후 수신자 revision 알림은 조회 힌트일 뿐 지급 근거가 아니다. 빈 큐는 30초 재확인, 알려진 배송 기한과 처리 대기는 기존 5초 polling, 직접 우편함 조회/중복 힌트는 계정별 5초 조회 한도로 동작한다. 조회 중 새 힌트는 다음 polling에 남기고 실패·stale 읽기는 빈 큐의 정상 revision으로 확정하지 않는다. 우편 수령 영수증·첨부 원자 지급은 그대로 유지한다.
- 명시 우편함 갱신에서 배송 읽기 실패/stale·UoW/저장 실패는 RPC 실패로 전달한다. 5초 합치기 구간에도 직전 실패를 보존하여 재요청을 false OK로 바꾸지 않는다. 시도한 갱신은 이전 30초 idle deadline을 대체하고, 신선한 읽기 성공이 오류 상태를 해제한다. 이미 개인 우편이 영속 저장된 뒤 전역 배송 ACK만 실패한 경우는 DELIVERY_ACK_DEFERRED로 구분하여 지급/영수증을 되돌리거나 성공한 개인 우편을 감추지 않는다.

- 개인 배송의 5초 조회 합치기·실패 재시도와 30초 빈 큐 재확인 간격은 인스턴스 경과 시간(`UtilLogic.ElapsedSeconds`)으로 계산한다. 서버 UTC 역행·정지가 갱신을 막거나 UTC 급증이 조회 한도를 우회하지 못하게 한다. 알려진 예약 배송의 `deliverAtUtcMs`는 별도로 유지하며 실제 배송·생성·만료 판정은 기존 UTC를 사용한다. 경과 시간·다음 확인 시각은 서버 메모리 전용으로 계정 payload에 저장하지 않는다.

- 저장 지연 관측은 7구간 히스토그램을 함께 출력하며 정확한 p95/p99가 아닌 구간으로만 분석한다. `Activity/Observation` 행은 계정 대기/서버 작업, payload 수집, 로그인 전체/훅, live 캐시와 stale 대체값 관측이다. native 호출·바이트·크레딧에 합산하지 않으며 겹치는 상위/하위 시간을 더하지 않는다. 계정별 또는 지역 token과 `pcall`을 사용하고 진단 실패가 저장 결과·준비 완료 상태를 바꾸지 않는다. native와 Activity의 기본 합계 버킷 상한은 128개다.

## 10. 보안·성능

- RAM 실패 복구의 `CaptureTableState/RestoreTableState`는 전체 소유 그래프의 참조·순환·빈 테이블과 캡처 순서를 유지한다. 테이블마다 키·값을 번갈아 넣는 평탄 배열로 항목을 보관해 필드별 임시 테이블 할당을 제거한다. 중첩 복구 경계·영수증·저장 형식은 바꾸지 않는다.
- `PlayerRunStateClientProjectionSupportLogic.ProjectClientManual`은 방문·이벤트 공개·현재 노드 집합을 응답당 한 번 계산해 파티·그래프·노드 상태에 명시적으로 전달한다. 인접 노드의 공개 범위와 미탐색 정보 차단은 유지하며 다음 응답까지 캐시하지 않는다. 자동 탐험의 독립 `ProjectClientPlayerParty(manual, party)` 호출도 유지한다.

- 모든 mutation은 sender, 소유권, version, action ID와 현재 상태를 검사한다.
- ProfileCode, seed, 전체 저장 payload, 다른 사용자의 원본 snapshot을 Client나 로그에 노출하지 않는다.
- ActiveRun Client projector는 내 소대의 표시 상태와 발견된 지도 정보만 내보냅니다. 미발견 노드, seed·trace, 상대 원본 능력치·스킬·장비·소유자 식별자, 정산 내부 원장을 제거하고 감각 판정으로 공개된 상대 요약만 허용합니다.
- `ManualExplorationApplicationLogic.Result()`는 Component의 상태 반영에 사용하는 내부 `domainResult.payloadJson`을 응답용 복사본에서 제거한 뒤 직렬화한다. 성공과 `SAVE_FAILED` 모두 전체 ActiveRun 저장 문자열을 중첩 응답으로 보내지 않는다. 바깥 응답 `payloadJson`과 정상 결과의 공개 `run`·`manual` 계약은 유지한다.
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
→ 필요 시 전체 화면 전환 확인용 screenshot
→ 발견 문제 수정 후 반복
→ maker_stop
```

정상 부팅은 Catalog·registry·콘텐츠 검증만 수행한다. 전체 도메인 fixture는 Maker Server의 `_TestingFixtureRunnerLogic:RunReadinessDiagnostics()`로 명시 실행하고 BEGIN·하위 fixture·완료 로그를 확인한다. `PROJECT_READY`만으로 fixture 통과를 판정하지 않는다.

전체 콘텐츠 검증의 자동 호출은 ProjectReadinessLogic:EnsureReady()가 단독으로 소유한다. ContentValidatorLogic의 별도 OnBeginPlay 타이머를 제거해 시작 시 중복 검증을 없앴으며, 성공한 readiness는 캐시한다. 검증 실패는 계속 준비 완료를 차단하고, 명시적 ContentValidatorLogic:RunValidationSuite()는 최신 콘텐츠를 다시 검증한다.

Maker 경량 시작 검사(2026-10-07): 첫 클라이언트의 Load 성공 적용 이후 브리지 조립 지점의 결과 포트가 호출하는 GameRequestBridgeSessionLogic:RequestStartupSmokeAfterLoad(bridge)가 소유권·rate 정책을 검증하고 ServerOnly GameRequestBridgeMakerTestingSupportLogic:ScheduleStartupSmokeAfterLoad()를 서버당 한 번만 예약한다. 1초 후 SAFE(seed=1), 이어서 0.5초 간격으로 BOSS(seed=7)를 각 1회씩 실행한다(총 2회). 매번 새 테스트 대원 스냅샷(C001/C002/C003)을 사용한다. 동일 시드 재실행 비교는 자동 시작 검사에서 제외하고 기존 명시적 전체 QA에서 유지한다. 완료 로그는 samples=2 replayChecks=0이며, 실패 또는 1회 240ms 초과는 STARTUP_SMOKE_WARN으로 기록한다. 플레이어 저장·재화·보상을 변경하지 않고, 클라이언트와 서버 모두 Maker 환경을 확인하여 출시 환경에서는 실행하지 않는다. 세션 종료 시 대기 타이머를 해제한다. 이 검사는 전체 QA나 UI 검증을 대체하지 않는다. 2026-10-13 실측: 전투 상세 투영이 모든 NPC 전투의 매 틱마다 만들어져 BOSS 표본이 10초 서버 제한을 넘어 Play가 종료됐다. 재생되지 않는 전투의 투영 생략 후 Maker에서 SAFE 1,724ms·BOSS 3,329ms(`STARTUP_SMOKE_WARN`, 기준 240ms 초과는 남음)이다.


필수 확인:

- 메인 메뉴의 원정대 레벨·마크·이름 헤더와 실제 보유 소대 현황
- 편성 저장과 탐험 중 대원 표시
- 수동 1개 제한과 소대별 자동 탐험
- 4·6·8소대 시작점과 지도 이동
- 다수 몬스터 전투와 지도 복귀
- 채광·자물쇠·쇠창살·화살 미니게임 입력
- 신규 live 자동의 무환불 취소·저장 후 체크포인트 정리·수동 인계·전투 재접속·ACK 멱등성, 기존 비-live 작업의 취소 환불 호환과 정산 멱등성
- 재접속 복구와 build/runtime error 부재

검증이 끝나면 Maker를 Edit mode로 종료한다. UI 진입은 `Navigate` 경로와 전환 완료·소유권 로그로 검증하며 스크린샷에서 작은 텍스트·상태를 읽었다고 판정하지 않는다. 문서만 수정한 작업은 [릴리스 런북](../Operations/Release_Runbook.md)의 문서 변경 예외에 따라 링크·소스 대조를 검증한다.

2026-09-11 병합 당시의 Maker 빌드·전투 6개 시나리오 반복·출시 무기 20종·테마 조우 100건 결과는 [병합 검증 기록](../../Archive/Operations/20260911/Develop_UI_Merge_Verification_20260911.md)에 보존한다. 이 과거 기록은 모바일 성능·장시간 다중 사용자·저장 장애나 현재 작업의 새 실행 결과를 대신하지 않는다.

## 서버 권위 전투/리플레이 계약 v2

- `HeadlessCombatLogic`과 leaf들이 배치부터 승패까지 유일한 결과 권위다.
- 클라이언트 입력·로컬 좌표·로컬 감지는 타겟, 피해, 상태, 사망에 영향을 주지 않는다.
- 리플레이 스키마는 2, 신규 전투의 `simRuleVersion=placement-hex-56-rival-loadout-v13`이다. v13은 라이벌 대원 전투 구성·고유스킬 발동·사망 회복 차단과 장착 정보가 있는 소대의 실제 액티브 로드아웃을 반영한다. 장착 액티브가 없으면 기본 공격만 사용하고 무료 직업 액티브를 추가하지 않는다. v12의 몬스터 스킬 v2·희귀도/유형 분리·자연 MP 회복·장판·장애물 규칙은 유지한다. 고유 슬롯과 전승 고유는 독립 상태와 공유 MP 3을 유지하고, 행동 가능한 시점에 준비된 몬스터 마나 스킬을 우선한다. 기존 몬스터 스킬·패시브 표현 및 모든 고유 효과의 예약·만료 시각을 빈 틱 건너뛰기에 반영한다.
- 스키마 2 미만 또는 현재 보드 규칙 버전과 다른 구버전 리플레이는 결과만 표시하며 신규 규칙으로 재시뮬레이션하지 않는다. 스키마가 2라는 이유만으로 현재 보드 재생 호환을 보장하지 않는다.
- 수동 진행 런은 replay cue 스트림을 저장하지 않는다.
- 실제 라이벌 대원 전투 결과는 `partyStates` 외에 `rivalStates`(멤버 ID·HP·최대 HP·HP bp)를 기록한다. `ApplyRivalBattleResult`는 기존 멤버 HP 검증·커밋 경계를 재사용하며 수동·자동의 결과 트랜잭션 사본에서 호출한다. 잘못된 상대 ID·누락·중복·HP 범위는 부분 반영 없이 거절한다. 실제 종료 HP 반영 후 기존 패배 회복 하한·약탈·부상을 적용한다. 이 선택 필드가 없는 기존 저장 결과와 NPC 프록시는 기존 동작을 유지하며 재시뮬레이션하지 않는다. 시뮬레이션·cue 규칙과 스키마 버전은 변경하지 않는다.
- **`PATROL_BEGIN` / `PATROL_STEP` 호환 창은 2026-07-28에 닫혔다.** 서버는 v9부터 발행하지 않고,
  클라이언트의 호환 분기도 `LEGACY_CODEC_SUNSET` 집행과 같은 창에서 제거했다. 지금 이 cue 이름이
  코드에 남아 있는 곳은 `CombatDeterminismFixtureLogic`의 **도달 불가 회귀 가드** 하나뿐이며,
  "patrol cue가 다시 생기지 않음"을 지키는 용도이므로 삭제하지 않는다.
- cue: `SPAWN`(+`cell`, 실제 `rangeCells`, `mp`, `maxMp`), `CELL_MOVE`(+`fromCell`, `cell`), `MP`, `MANA_SKILL`, `SKILL_AREA`, `OBSTACLE_ADD/REMOVE`, 기존 공격·투사체·피해·회복·상태·사망·종료 cue.
- 아군과 몬스터 모두 `CELL_MOVE`를 발행하며 인접한 비점유 칸으로 이동합니다. 시작 배치의 왼쪽/오른쪽 영역 제한은 전투 중 이동에 적용하지 않습니다. 기존 `MOVE_TO` 발행과 횡스크롤 재생 경로는 비활성화했습니다.
- 결정론 진단 시나리오에서 `droppedCues>0` 또는 `budgetOk=false`는 릴리스 실패다.
- 실전 런타임에서 예산이 포화되면 cue를 통째로 버리지 않고 **연출 전용 cue만 강등**한다
  (아래 "cue 예산 우선순위 계약" 참조). 클라이언트는 강등·드롭 리플레이를 거부하지 않고
  경고 로그와 함께 열화 재생한다. 거부는 화면에 아무 것도 남기지 않아 더 나쁜 실패였다.

`PROJECTILE`의 서버 효과·비행 틱 계산은 유지하며 착탄 대상은 저장된 `landingCell`의 유닛입니다. 보드 프레젠터는 공격 동작과 확정 피해를 표시하고 기존 횡스크롤 투사체 연출을 실행하지 않습니다.

### cue 예산 우선순위 계약 (9차)

완성본을 한 번에 전달하는 유한 리플레이는 `MAX_CUES=1024`, `CUE_CRITICAL_RESERVE=256`을 사용한다. `#cues >= MAX_CUES - CUE_CRITICAL_RESERVE`부터
`HeadlessCombatResultLogic.PushCue`는 연출 전용 cue를 받지 않고 `degradedCues`만 올린다.

| 등급 | cue | 처리 |
|---|---|---|
| 미소비 evidence | `STATE`, `ATTACK_BOX` | `EMIT_EVIDENCE_CUES=0`이면 **애초에 발행하지 않는다**. 드롭도 강등도 아니다 |
| 연출 전용 | `MISS`, `IFRAME_BLOCK`, `MOVE_TO`, `MOVE_SAMPLE`, `CHASE_TARGET`, `DETECT`, `PIERCE`, `STATUS_ADD`, `STATUS_EXPIRE`, `STATUS_DISPEL`, `SHIELD_ADD`, `SHIELD_EXPIRE` 및 켜진 evidence cue | 포화 시 강등(`degradedCues++`), `budgetOk` 불변 |
| 예약 영역 사용 | 위 두 분류 이외의 cue. `CELL_MOVE`, `MP`, `MANA_SKILL`, `DAMAGE`, `HEAL`, `DEATH`, `END`, `SPAWN`, `WINDUP`, `PROJECTILE*`, `STATUS_TICK` 등 | 예약 구간을 사용할 수 있으나 전체 `MAX_CUES` 상한은 유지 |

미소비 evidence cue를 게이트하는 근거는 계측이다. v7까지 리플레이 페이로드의 43~51%가
`RouteReplayCue`에 분기가 없는 cue였다. 재현이 필요할 때만 플래그를 1로 올린다.

`MISS`·`IFRAME_BLOCK`은 기존 `type/tick/sourceId/targetId`만 전달하는 결과 표시 cue이며 디버그 플래그와 무관하게 소비한다. 완전 흡수 `BLOCK`은 기존 `DAMAGE.absorbed/amount`를 재사용한다. cue 상한·예약량·디버그 기본값은 늘리지 않는다.

따라서 연출 강등 시 회피·차단·모션·상태·보호막 표시 일부가 생략될 수 있지만 승패·HP·사망 시점은 보존된다. 권위 증거까지
넘치면 그때는 기존대로 `droppedCues`와 `CUE_BUDGET_EXHAUSTED` 오류로 남는다.
결정론 진단의 `cueReserve` 계약이 이 우선순위를 게이트한다.

공유 보스 LIVE 스트림은 위 유한 리플레이 한도를 보스 전체 생애에 적용하지 않는다(2026-10-14). `SharedBossEncounterDomainLogic.BindRuntime`이 기존 전투별 cue budget에 `streamed=true`를 설정하고 `HeadlessCombatResultLogic.PushCue`는 실제 소비되는 피해·연출 cue를 모두 보관한다. 합류 SPAWN과 라운드 END도 누적 개수 때문에 누락하거나 기존 cue를 덮어쓰지 않는다. `ReleaseUnobservedReplayCues`는 같은 보스를 구독하는 소대가 없고 플레이어 교전도 아닐 때만 전달용 큐를 비운다. 준비된 화면의 수신 대기와 이전 라운드 END 대기는 보존하며, 구독 중에는 커서·sequence를 재배치하지 않는다. HP·RNG·기여도·보상 영수증은 정리 대상이 아니다. 구형 체크포인트에 stream 표시가 없어도 기존 카운터를 유지하면서 실행 시 보충한다.

### 수동 배치 시작 요청 계약

`PlayerRunStateSupportLogic`의 `REPLAY`·`RIVAL_REPLAY` 정지 경로는 미확정 `preparedCombat`과 `PREPARING` 상태를 만들고 SPAWN 미리보기만 반환한다. 이미 결과가 확정된 구형 라이벌 복구는 준비를 다시 요구하거나 결과를 재계산하지 않는다. 자동 탐험·저장 기록에도 새 배치를 요구하지 않는다.

1. 등록된 화면 진입 경로가 `PreparePlacement`로 미리보기를 표시한다. 플레이어 준비 중에는 해당 던전의 다른 전투·이동·게이지·환경 타이머도 모두 정지한다. 서버는 `ExplorationRunQueryLogic.GetPlayerPreparationStopReason`으로 미리보기 생성 전의 pending 진입부터 판정한다. 개시 성공 후 정지 기간을 catch-up하지 않고 재개한다.
2. `StartPreparedBattle`은 최종 세 셀의 배열을 `START_COMBAT`으로 보낸다. 요청 중 중복 시작·재배치는 잠근다.
3. 수동 명령 경계의 소유권·버전·상태 검증 뒤 배치 처리부가 JSON 디코드, 길이 3의 빈 인덱스 없는 배열, 숫자 정수, 1~56 범위, 왼쪽 아군 영역, 중복 금지를 확인한다.
4. 준비 정보를 확정해 같은 서버 전투 경로를 계산한다. 실패 시 확정 표식을 복구하며 유효한 현재 화면의 실패 응답 처리에서 준비 입력을 다시 허용한다. 오래된 응답이나 화면 종료가 이미 처리 중인 서버 작업을 취소하지는 않는다.

준비 상태와 상대 편성은 해당 Run 상태에 보관한다. Stage3 Ephemeral은 같은 접속의 Entity RAM에서만 유지하며 접속 종료 후 진행을 재개하지 않는다. 시작 전 클라이언트에서 바꾼 배치는 `START_COMBAT` 요청 때 확정한다. 시작 성공 시 `party.lastPlacementByCharacterId`에 시작 셀을 기록하고 다음 미리보기의 전투 스냅샷에 적용한다. 실패한 시작은 이전 기억을 바꾸지 않는다. `PlacementCombatGridLogic.ResolveRememberedPartyCells`는 유효한 기억을 먼저 확보한 뒤 나머지 대원을 기본/빈칸에 놓는다. 공유 보스는 `BuildPreparationReplay`의 분리된 draft에만 기억을 적용하며 실제 보스·다른 탐험대 상태는 유지한다. 전투 종료 위치는 기억의 입력이 아니며 새 Run에는 기억을 이월하지 않는다. 배치 제한 시간은 미구현이다. 요구사항과 화면 조작은 [부록 10 §6.10](10_Dungeon_Exploration_Details.md#610-전투-시스템-서버-육각-칸-판정--클라이언트-보드-재생)을 따른다.

### 배치 좌표 계약

스킬 추격 계약: `PlacementCombatGridLogic.Approach`와 `NextCell`은 선택 중인 `decisionSkill`, 예약된 `pendingSkill`, `basicSkill` 순서로 `CombatSkillRangePolicyLogic.Reach`를 해석하며 공격 콜라이더와 같은 도달 거리를 사용한다. PARTY와 라이벌 MONSTER 모두 먼 적을 인식한 뒤 현재 스킬 사거리까지 접근하고, MP는 그 거리 안에서 선딜을 시작할 때 소비한다. 장비 `rangeCells`와 스킬 데이터 자체의 수치는 변경하지 않는다. 예외로 공유 보스(`sharedBossAnchored`)는 `Approach`로 이동하지 않으며, 매 행동 단계 시작에 `SharedBossCombatPolicyLogic.RefreshAnchoredReach`가 대상 파티의 가장 가까운 생존 대원·예약/결정 대상·도발자까지의 거리를 `anchoredReachCells`로 기록한다. `CombatSkillRangePolicyLogic.Reach`/`EquippedReach`와 `PlacementCombatGridLogic.Candidates`, V2 직선 대상은 이 값과 기존 사거리 중 큰 값을 쓴다. 이동 가능한 유닛은 확장값이 0이라 판정이 바뀌지 않는다.

`CombatGridGeometryLogic`의 56칸 육각 좌표·거리·인접 칸이 서버·보드 공통 기준이며, `PlacementCombatGridLogic`은 점유·이동·접근 경로를 소유합니다. `CELL_MOVE`는 정확히 한 칸의 확정 이동이며 클라이언트는 해당 칸 중앙으로 이동시킵니다. 칸 이동은 점유 근거이므로 연출 강등 대상에 넣지 않습니다. 기본 아군·몬스터 이동 간격은 `AI_DECISION_INTERVAL_MS`이며 감속 상태만 간격을 늘립니다. 아군의 공격 사거리는 미장착 1칸 + 장비 `rangeBonusCells`입니다. `EquipmentCatalogLogic → PlayerInventorySupportLogic → equipmentBonuses → HeadlessCombatUnitTargetLogic → rangeCells → SPAWN cue`로 전달되며, 일반 공격의 이동 중단·대상 후보·타격 판정은 같은 칸 수를 사용합니다. 보드 위 적 대상 `ApplyEffect`도 현재 시전자의 `rangeCells`를 상한으로 육각 거리를 검사합니다. 효과 자체의 대상 규칙·조건 검사는 별도로 유지합니다.

`PlacementCombatGridLogic`의 56칸 육각 좌표가 서버·보드 공통 기준입니다. `CELL_MOVE`는 정확히 한 칸의 확정 이동이며 클라이언트는 해당 칸 중앙으로 이동시킵니다. 칸 이동은 점유 근거이므로 연출 강등 대상에 넣지 않습니다. 기본 아군·몬스터 이동 간격은 `AI_DECISION_INTERVAL_MS`이며 감속 상태만 간격을 늘립니다. 아군의 공격 사거리는 미장착 1칸 + 장비 `rangeBonusCells`입니다. 검 +0·창 +1·활 +2·스태프 +3(등급 공통)이며, 저장된 장비도 `EquipmentCatalogLogic:ProjectCurrentItem`을 거쳐 최신 보너스를 사용합니다. `EquipmentCatalogLogic → PlayerInventorySupportLogic → equipmentBonuses → HeadlessCombatUnitTargetLogic → rangeCells → SPAWN cue`로 전달되며, 일반 공격의 이동 중단·대상 후보·타격 판정은 같은 칸 수를 사용합니다. 보드 위 적 대상 `ApplyEffect`도 현재 시전자의 `rangeCells`를 상한으로 육각 거리를 검사합니다. 효과 자체의 대상 규칙·조건 검사는 별도로 유지합니다.

셀 ID는 위에서부터 행마다 왼쪽→오른쪽으로 1~56, 행·열 인덱스는 0부터 시작한다. 홀수 행을 오른쪽으로 이동시킨 육각 보드에서 `gridQ = column - floor(row / 2)`, `gridR = row`로 거리를 계산한다. `positionMilli`는 기존 소비자 호환 필드이며 1차원 거리를 현재 전투 판정에 사용하지 않는다. 기본 아군은 19·27·35(추가 슬롯 11·43), 적 기본 목록은 23·31·39·15·47로, 일반 몬스터와 라이벌은 기존 위치보다 오른쪽 한 열에서 시작한다. 배치 미리보기와 서버 전투가 같은 카탈로그를 사용하며 전투 중에는 기존 이동 규칙을 따른다.

양 팀 모두 사거리 밖에서는 빈칸을 BFS로 탐색해 한 칸 이동한다. 이웃 셀은 ID 순으로 방문하고, 현재 대상의 경로가 막히면 다른 살아 있는 적으로 향하는 경로를 확인한다. 가능한 빈칸이 없으면 현재 셀을 유지한다. 좌우 영역 제한은 초기 배치에만 적용한다.

### MP 고유 스킬 발동 계약

지속 장판의 스탯 효과는 대상이 내부에 머무르는 동안 같은 상태 행과 장판 만료 시각을 유지한다. 동일한 효과를 매 50ms마다 다시 만들거나 상태 추가 cue를 반복하지 않는다. 이탈 시 해당 장판 효과만 제거하고 상태 만료 cue로 아이콘도 종료하며 재진입·해제 후에는 남은 장판 시간 동안 다시 적용한다. 피해·회복·쿨다운 효과의 기존 틱과 대상 제한은 유지한다.

- `PlacementCombatManaLogic`은 고유 액티브/혼합 또는 `MONSTER_STRIKE` 장착자에게 팀과 무관하게 `mp=0`, `maxMp=3`을 부여한다. 마나 사용형 스킬이 없는 패시브 전용 유닛은 MP 발동에 참여하지 않는다. 자연 회복은 초당 0.3이며 적중 +1·피격 +0.5 충전을 유지한다. 자연 회복률 변화와 회복 정지는 이 자연 회복분만 바꾼다.
- 상대 팀에 실제 HP 피해를 준 이벤트마다 공격자는 +1, 생존 피격자는 +0.5를 얻는다. 지속 피해도 포함한다. 빗나감·0 피해·보호막 전부 흡수는 충전하지 않는다.
- `TryCast`는 기절·선딜·회복·쿨다운 처리를 지난 행동 가능한 결정에서 실행한다. MP가 가득 차면 일반 공격 선택보다 먼저 전량 소모하고 발동 횟수를 증가시킨다. 다음 행동·결정 틱을 의사결정 주기 뒤로 잡고 `RECOVERY`로 전환한다.
- `ExecuteSkill`은 `MANA_SKILL(skillId=보유 고유 스킬 ID, targetId, castCount)` cue 및 진단 로그와 함께 `GetCombatRule`의 실제 피해·버프·약화를 적용한다. 공격·디스오더는 사거리 내 살아 있는 적이 있어야 MP를 소모하며 자기 버프는 시전자를 대상으로 한다. 연타는 동일 시전 안에서만 피격 무적을 우회하며, 시전 전 무적은 유지한다. 시간제 스탯 보정은 재시전 시 갱신하고 만료 시 해당 증감분만 복원한다. 클라이언트는 네이티브 모션 시작 후 충돌 시점에 타격 이펙트·숫자·HP·사망을 함께 반영한다. 같은 시전자·tick의 결과는 대상별 순서를 보존하며 충돌까지 대기하고, 독립 타격 이펙트는 사망 후에도 마무리한다. 이동·모션·투사체는 같은 배속·일시정지 정책을 사용하며 종료 결과는 대기열 소진과 사망 연출 완료 뒤 전달한다. 패시브는 MP 발동에서 제외하고 서버에서 스탯·주기 회복 효과를 처리한다.
- `TryCast` 자체가 `MANA_SEAL`을 검사하며, 봉인 중에는 MP를 소모하지 않는다. 공격·디스오더의 대상 부재·사망·팀·사거리 검사도 MP 소모 전에 수행한다. 이 사전 거절을 효과 적용 도중의 실패 환급이나 외부 참고 구현의 `SkillCheck` 전체 이식으로 해석하지 않는다.

### 전투 진입 HP 보정 계약 (8차, D1)

- 전투 진입 시 파티·라이벌 조립 경계에서 `hp = max(COMBAT_ENTRY_MIN_HP, min(maxHp, startingHp))`, 공통 회복 경계 HeadlessCombatVitalEffectLogic.ApplyHealKindEffect는 HP 0 또는 alive=false인 대상의 회복·초과 회복 보호막·회복 기여도·cue를 생략한다. 같은 틱에서 사망 처리가 아직 끝나지 않은 대상도 되살리지 않으며 살아 있는 대상의 기존 회복량은 유지한다.
  `alive = true`를 적용한다. 현재 HP 0인 캐릭터도 타겟·행동 대상에 포함된다.
- 이 보정은 **시뮬레이터 경계 전용**이다. 영속 HP(`memberHpBp`, `hpPercent`)를 되돌리지
  않으며, 전투 결과는 `ApplyBattleResultToParty`가 그대로 기록한다.
- 보정 HP로 싸우다 다시 0이 되면 `DEATH` cue를 발행하고 부활하지 않는다. 파티 평균 HP가
  0이 되어 `FORCED_RETIRED`가 되는 기존 정책도 그대로 유지한다.
- 전투 이전 편성·파견 경로에는 현재 HP를 근거로 캐릭터를 제외하는 게이트가 없다(검증 결과
  `SQUAD_INVALID`은 인원 수만 검사). 부상·치료·파견 쿨타임 정책은 변경하지 않았다.

### Auto Battler 채택 프레젠테이션 계약

- `CombatReportProjectorLogic`은 서버 전투 결과의 `partyStates`와 파티 합계만 복사·정규화한다. 공개 결과의 `healing`은 시전자가 자신·아군에게 제공한 유효 회복, `protectionDone`은 제공자의 보호막이 실제 흡수한 피해다. `displayName`과 `appearance`도 전투 스냅샷에서 복사하며 UI가 이름을 재생성하거나 초상화를 다른 권위에서 찾지 않는다. 이름 필드가 비어 동결된 진행 중 런은 `PlayerRunStateComponent:ReconcileMemberIdentities()`가 `ManualCommand()` 안에서 `CharacterDataComponent`의 권위 이름을 채운다. Projector는 대원별 `support = healing + protectionDone`을 만들고, 가한 피해·받은 피해는 각각의 파티 합계, 회복·보호막 구간은 공통 `partyHealing + partyProtectionDone` 지원 합계를 분모로 점유율을 계산한다. UI는 `PortraitMask/Avatar`에 `PreserveAvatar=None`으로 맵 HUD와 같은 얼굴 크롭을 적용하고 행에 현재 체력을 바인딩하지 않으며, 3개 통계의 수치·점유율과 지원 하위 두 항목의 수치만 렌더링하고 합계·기여도·종료 결과를 권위 값 밖에서 재계산하지 않는다.
- `OPEN_COMBAT_REPORT`와 `OPEN_RULE_CODEX`는 `UIScreenCoordinatorLogic` 등록 액션이며 각각 `MODAL/COMBAT_REPORT`, `MODAL/RULE_CODEX`를 소유한다. 전투 직후 report readiness는 `CombatReportUILogic`이 END cue까지 검증하고, `RewardSummaryUILogic`은 전투 종류의 확정 보상에서만 진입 버튼을 노출한다. 리포트 payload의 허용된 `returnAction=OPEN_REWARD_SUMMARY`는 원본 확정 보상 JSON을 함께 보존해 닫을 때 다시 `Prepare` 검증을 거친다. 수동 탐험의 [도움말] 버튼은 2026-10-02부터 `OPEN_RULE_CODEX`로 전환하지 않고 같은 화면 위에 `HelpOverlayLogic` 오버레이를 토글하므로 화면 소유권과 탐험 세션이 바뀌지 않는다. `RESUME_MANUAL` 복귀 액션은 호환 경로로 남는다. 도움말 오버레이·첫 진입 카드는 등록 Navigate 액션이 아니라 현재 화면 위의 비소유 레이어다.
- 일반 등록 Navigate는 `UITransitionLogic`의 단일 `PREPARING → CROSS_FADING → IDLE` 경로와 `SCREEN_SWAP_OUT`·`SCREEN_SWAP_IN` 순차 교체를 사용한다. 기존 route의 늦은 콜백은 Generation으로 격리하고, 중단은 `TRANSITION_SUPERSEDED`, 완료는 실제 소유권 정리 뒤 `TRANSITION_DONE`으로 구분한다. `UITransitionStyleSupportLogic`·`UITransitionOverlaySupportLogic`·`TransitionGroup` 실행 경로는 제거했다. 활동 상태는 `UITransitionStatusLogic`이 소유한다.
- 전환 준비·프레임/읽기 게이트 예외는 복구 후 입력과 캡처한 화면 상태를 정리한다. 실패한 권한 게이트를 완료로 간주하지 않으며 본부 등 등록된 복구 액션으로 이동한다. 진단·모션 취소 실패는 이 정리를 막지 않고, 즉시 표시 경로는 예외 뒤에도 `ImmediatePresentation`을 해제한다. `UI_TRANSITION_TIMEOUT_SECONDS`의 기존 상한과 정상 중립 셸·권한 응답 처리를 유지한다.
- `UITransitionRouteData.loadingMode`는 호환 필드이며 일러스트 표시 조건이 아니다. 전체 로딩은 `IllustratedLoadingLogic`이 최초 실행·확정된 탐험 출발에서 별도로 소유한다. 최초 실행은 5개 테마 무작위, 탐험은 선택 테마를 사용하고 팁은 테마/COMMON 풀을 먼저 50:50으로 선택한다. 두 경로 모두 이미지 준비 후 최소 4초를 유지하며 콘텐츠 완료와 목적지 전환을 기다린다. 바는 준비 상태·유지 시간의 연출 진행률이며 실제 서버 처리율은 아니다. 일반 화면 데이터 준비는 내부 LoadingOverlay가 소유한다.
- 본부 `.ui` UUID와 공개 콜백은 `HeadquartersUILogic` facade가 유지한다. 내부 전환·상태·히스토리는 `HeadquartersNavigationSupportLogic`, 언어·오디오·감소 모션 설정은 `HeadquartersSettingsSupportLogic`, 버튼 수명은 `HeadquartersLifecycleSupportLogic`, 챔피언십 상태 문구는 `HeadquartersChampionsPresenterLogic`이 소유한다. 감소 모션은 `Resources.displaySettings`에 저장하고 `audioSettings`에 섞지 않는다.
- `COMBAT_REPORT`·`RULE_CODEX`·`DIALOG`·`REWARD_SUMMARY`는 `OpenExclusive()` 뒤 `UIScreenFocusPresenterLogic:ApplyOwner(screen, rootPath)`가 `OWNER_DIM`만 적용한다. 정책 없는 화면은 no-op이다. dim의 어둡기·입력 봉인·페이드는 프레젠터가 직접 쓰지 않고 `_UIMotionLogic:Spotlight()`이 소유한다.
- 공식 대화는 `OPEN_DIALOG` Navigate만 사용한다. 현재 콘텐츠는 단일 초상화 fallback을 사용한다. 좌·우 참여자와 `speakerSlot`은 opt-in 카탈로그 모듈이 소유하며 LEFT·RIGHT가 모두 활성일 때만 켜진다. 패널 클릭은 `Next()`다.
- 매칭 전투력 토스트는 `PowerChangeFeedbackLogic`이 같은 `clientActionId` snapshot으로만 띄우며 Notice FIFO를 막지 않는다. 연속 변경은 pending generation을 교체하고, 편성은 소대 멤버만 합산한다. mutation 실패·버전 충돌·Bridge 없음·fresh Load 실패·snapshot 디코드 실패는 Pending을 지운다. 무관한 `REQUEST_RESULT`는 Pending이 있을 때만 본다.
- `DAMAGE` cue의 `bossImpact`는 보스 비기본 스킬에만 true인 클라이언트 흔들림 선택용이다. 피해 수식과 전투 결정론을 바꾸지 않으며 일반 hit에는 흔들림을 연결하지 않는다. 보스 충격이 치명타보다 우선한다.
- 상점 페이지 번호는 `PaginationEntity`/`UICenteredPagination`이고 페이지당 상품 슬롯은 6개다. 선택된 페이지 칸은 `현재 / 전체`로 표시하고, 상점이 열려 있고 구매 확인창이 닫힌 동안 마우스 휠 한 칸(0.25초 간격 제한)이 한 페이지를 넘긴다. 출정 명단·우편·보상 요약·전투 리포트·규칙 도감 목록은 `RecycleScrollView`다. 마우스 휠은 `ScrollLogic.HandleWheelScroll` 하나가 모든 목록에 나눠 준다(2026-10-11). 커서가 사각형 안에 있는 목록 가운데 UIGroup `GroupOrder`가 가장 높고, 같으면 가장 작은 목록 하나만 움직인다. 카드·버튼이 포인터를 가져가도 목록 사각형으로 판정하므로 카드 위에서도 내려간다. 대상은 스스로 등록하는 `RecycleScrollView`와 처음 휠 때 수집하는 네이티브 `ScrollLayoutGroupComponent`·`GridViewComponent`(UseScroll이고 내용이 넘칠 때; 엔진 자체는 휠에 반응하지 않음, 예: 이적시장 캐릭터 정보·정비 갤러리·장비 그리드·탐험 가방·본부 보고서)다. RecycleScrollView가 붙은 엔티티의 네이티브 부품은 중복으로 움직이지 않는다. 한 칸 이동량은 `UIPresentationRuleData.UI_WHEEL_SCROLL_STEP`(480 UI 단위, 이전 96의 5배)이며 네이티브 목록은 넘치는 길이로 나눈 정규화 위치(0이 맨 위·왼쪽)로 옮긴다.
- 수동 탐험 사건 문구는 `LocaleAdventureData`의 `ui.manual.*`가 소유한다. `AutoBattlerPresentationFixtureLogic` 역할은 `FIXTURE`다.
- `AudioCueLogic`은 ClientOnly이고 cue 실패는 호출자 진행을 막지 않는다. 음량은 LOADED·LOCAL_CHANGED의 loaded=true 스냅샷만 반영하며 전송용 SERVER_LOADED·저장 실패 알림은 이미 준비된 재생을 차단하지 않는다. BGM과 generation을 공유하지 않으며 SFX는 `MasterVolume × SFXVolume`, BGM은 `MasterVolume × BGMVolume` 버스를 사용한다. 동적 몬스터 RUID와 `UICompoundButton` 클릭음도 중앙 cue 정책을 거친다. 일회음·loop는 같은 그룹의 점유 시간·우선순위·동시 재생 수와 cue별 cooldown을 적용하며, SoundService가 개별 handle을 제공하지 않는 shared RUID는 안전하게 중단할 수 없으면 새 재생을 거부한다. 최종 RUID가 같으면 서로 다른 cue·그룹·동적 override도 공통 최소 간격 80ms와 최대 동시 점유 3개를 지킨다(`UIPresentationRuleData.AUDIO_RUID_COOLDOWN_MS`·`AUDIO_RUID_MAX_VOICES`). 공통 제한과 무음 판정은 기존 소리 선점보다 먼저 실행하고, 실제 재생만 간격을 갱신한다. `ActiveWindowsByGroup`의 소유권과 `ActiveWindowsByRuid`의 실제 재생 점유를 구분해 부분 그룹 정리 뒤 남아 있는 소리도 계속 합산하며, 음소거·종료에서는 남은 점유까지 중단·해제한다.
- 배경음악 시작·반복(2026-10-01): `BGMTrackData.startSeconds`는 최초 시작 및 반복 복귀 위치(초)다. EXPLORATION=16, NODE_DANGER=5이며 나머지는 0이다. 2026-10-04부터 THEME_FOREST/SNOW/LAVA/RUINS/CANYON 5행은 기존 협곡 음원(7586bf26fa90474fa04bf5d4204c30ce)을 0초부터 공유한다. trackId와 stateKey는 테마별로 유지하며 향후 각 행의 ruid·시작 위치를 개별 교체할 수 있다. `BGMStateLogic`은 0초 곡과 오프셋 곡 모두 상시 활성 `CommonBackgroundUI/BGMSpeaker`의 독립 SoundComponent(Bgm=false)로 재생한다(2026-10-14: SoundService.PlayBGM으로 곡을 교체하면 새 곡이 늦게 들려 상점·전투·보스·던전 진입 BGM이 지연됐다). 0초 곡은 Loop=true로 처음부터 반복하고, 스피커 시작 시 맵에 배치된 엔진 BGM 채널은 StopBGM으로 끈다. 스피커를 아직 찾지 못한 0초 곡만 SoundService.PlayBGM/SetBGMVolume으로 대체 재생한다(`PlaybackBackend`). 음량 0에서 Play를 먼저 요청하고 클립 로드·재생 시작을 확인한 뒤 SetTimePosition으로 이동하여 현재 Master×BGM×트랙 음량을 복원한다. 서비스의 사전 로드만으로 컴포넌트 준비가 끝났다고 가정하지 않으며, 로드 확인 후 Play를 다시 호출하지 않는다. 오프셋 곡은 종료 감지 후 같은 절차로 지정 지점부터 반복한다. UI 참조가 늦으면 경로로 다시 연결하고, 15초 대기 실패 후에는 다음 동일 상태 요청으로 재시도할 수 있다. 대화·관리·소셜은 ApplyState에서 HOME으로 통합하여 화면 이동 중 위치와 진행 중인 페이드를 유지한다. 던전 지도 위에 뜬 즉시 보상창(`REWARD_SUMMARY` + `UIScreenStateLogic.ManualRewardUnderlay`)은 RESULT 대신 `MANUAL_DUNGEON`과 같은 던전 음악을 유지한다(2026-10-14, 채광 보상에서 던전 BGM이 끊기던 문제). 최종 정산·정산 대기는 계속 RESULT다. 사운드 시연도 같은 시작 위치를 사용하며, 정지·선택 변경·세션 종료는 로딩과 반복을 취소한다.
- 사운드 시연(2026-10-14): Maker 홈 → 시연 메뉴 → 사운드 시연은 `Navigate("OPEN_SOUND_SHOWCASE")`로 연다. 기존 효과음·스킬·몬스터·BGM 목록과 검색·재생·정지·반복·이전·다음에 음원별 0~100% 정수 슬라이더, ±1 버튼, 50% 복원, 음량 저장·저장 연결을 제공한다. `SoundVolumeData.csv`는 RUID별 `volumePercent`를 저장하며 누락값은 50이다. 50%는 기존 음량 그대로, 51%는 1.02배, 0%는 음소거이며 같은 RUID는 조절값을 공유한다. 기존 cue/track 기준 음량과 개인 master/bgm/sfx는 유지하고 `volumePercent / 50`을 추가로 곱한 뒤 최종 출력을 0~1로 제한한다. 초안은 미리 듣기에만 적용되며 선택·검색·화면 이동 중 유지한다. `StartSoundSimulator.cmd`(기존 `StartArtSimulator.cmd`와 같은 저장 도구)를 실행하고 저장하면 `SoundVolumeEditorLogic`의 Maker 전용 RPC → 고정 로컬 `/v1/sound-volumes` → `SoundVolumeData.csv` 원자 교체와 ACK를 거친 뒤 현재 게임 재생에도 반영된다. 저장한 CSV는 Refresh·재실행·배포 뒤에도 사용하며 공개 플레이에는 편집·HTTP 호출이 없다. 버전 충돌·저장 실패는 초안을 보존하고 저장 완료로 표시하지 않는다. 시연 중 일반 cue/BGM은 멈추고 홈 복귀 시 음악을 복원하며 종료 때는 재시작하지 않는다. 계정 데이터·개인 음량 설정·운영 DB는 변경하지 않는다.
- `ContextAdviceLogic`의 노출 횟수와 cooldown은 세션 메모리에만 존재한다. 수동·자동 탐험 정산 NAVIGATION 구독은 제거되어 보급 부족·휴식 권장 토스트를 띄우지 않는다. `tutorialState`, `grantGeneration`, step order와 도메인 저장을 수정하지 않는다.

무기를 장착한 상대 캐릭터도 `ManualExplorationEncounterDomainLogic.BuildRivalCombatEncounter`에서 `rangeCells`와 `MAGIC → MAGICAL` 공격 타입을 보존합니다. 일반 몬스터는 별도 칸 수가 없으면 기존 1칸을 사용합니다. 실제 라이벌 조우는 BuildRivalCombatEncounter의 rivalCombatants를 통해 대원용 전투 구성 경로를 재사용한다. 적 진영·배치·M ID는 유지하고 isRivalCharacter로 고유스킬 MP·발동과 원거리 행동을 허용한다. 전체 장착 스킬·숙련도·패시브·성격 보정과 최대 HP/현재 HP를 유지하며 매복 보너스는 원래 보정에 더한다. 일반 몬스터와 해당 필드 없는 구형 조우는 기존 경로를 사용한다.

현재 `MonsterDropData`는 678행이다. 일반·정예 BASE 스킬석은 2%, 일반 보스는 8%이며 기존 테마·기여도·행운 보정을 유지한다. 히든·차원 보스는 등급별 1개씩인 신규 5개 스킬 중 던전 등급 상한까지 지닌 스킬마다 `BOSS_TIER_SKILL_STONE_CHANCE_BP`(역할×던전 등급×스킬 등급)로 각각 판정한다. 궁극 등급 보스 스킬석은 최상급에서만 나온다(테마·기여도 보정 전 히든 7%·차원 10%). CSV의 신규 보스 스킬석 45행은 소유권·설명 자료이며 해당 정산에서 중복 추첨하지 않는다. 영수증 키는 서로 같은 등급인 스킬도 구별하도록 skillId를 포함한다. 내부 `SKILL_STONE` 분류는 유지하고, 제거한 75종의 보유 스킬·스킬북 ID는 현행 교체 대상으로 전환한다.


## 활동 경험치 장부와 정산 (2026-09-22)

수동·자동의 논리 탐험 파티에 선택적 `dungeonExperience={schemaVersion=1,total,mining,monster,boss,appliedKeys}`를 저장합니다. 활동 확정과 누적·중복 방지 키는 같은 기존 작업 사본·체크포인트·UoW로 저장합니다. 별도 저장 호출은 추가하지 않습니다. 기존 JSON·텍스트 키·압축 코덱은 미등록 키를 그대로 보존하므로 기존 사전 슬롯을 변경하지 않습니다.

`DungeonExperienceLogic.ReadSupportedLedger`는 활동 누적과 정산 투영이 공유하는 읽기 경계입니다. 기존 장부의 schemaVersion 1, total·mining·monster·boss의 유한 비음수 정수 및 비어 있지 않은 활동 ID→true의 appliedKeys를 검증합니다. 손상·미지원 장부는 원본을 보존하고 실패하며, 실제 장부 누락만 신규 활동에서 초기화합니다. 장부가 없는 이전 진행 중 탐험은 새 규칙 이후 발생한 활동부터 0에서 누적합니다. 과거 전리품·드롭·보스 플래그로 소급 생성하지 않습니다. 이미 확정된 settlement cargo는 기존 금액·버전을 유지해 재시도하며 재산정하지 않습니다. 새 cargo 버전은 `settlement-v9-emergency-bag`, 내역은 `experienceSettlement={schemaVersion=1,ruleVersion,accumulated,mining,monster,boss,retainedBp,granted,lost}`입니다. 기존 settlement ID의 중복 지급 방지와 레벨업·숙련도 처리를 유지합니다.

누적 경험치는 가방 약탈로 이전되지 않으며 최종 종료 사유의 보존율을 적용합니다. 보스 처치 전에 이탈한 참가자는 적립 대상에서 제외하고 일반/강화·히든·차원 보스의 중복 방지는 각각 독립입니다.

### 몬스터·스킬 병합 (2026-09-29)

2026-10-05 확정 로스터: 일반·정예 공용 50종·던전별 일반 보스 20종·테마 히든 5종·등급 차원 4종, 정식 79종입니다. 일반 출현 풀은 100행이며 정예와 다음 등급 일반이 같은 ID·스킬·기본 능력치를 공유합니다. 공용 스킬은 다음 등급 일반 항목을 기준으로 통일합니다. 일반 스킬은 하급 일반·중급 희귀·상급 영웅·최상급 전설이고 최상급 정예도 전설입니다. 침략 전용 일반·정예의 스킬 등급도 이 등급/역할 규칙을 따릅니다. 최상급 일반 보스는 자기 전설과 다른 무작위 전설 하나를 보유하며 추가 스킬은 HP 50% 이하부터 사용합니다. 히든·차원 보스는 일반~궁극 각 1개, 총 5개를 소유하고 난이도별로 3/4/4/5개를 사용합니다. 몬스터 궁극은 히든 5개·차원 4개만이며 캐릭터의 4차 승급 후 5단계 고유스킬 10종이 궁극입니다. 평상시 정예는 다음 등급 일반의 최종 스펙을 공유하며, 2026-10-17부터 던전별 주는 피해 배율로 권장 전투력 기준 소대의 평균 HP 손실 약 65%를 목표로 합니다. 받는 피해는 100%이며 침략 정예의 기존 50%/150% 보정은 유지합니다. 기본 공격력·방어력 감소와 별도 정예 HP 약화는 폐기합니다. 전체 정의·외형 149행에는 침략 12종·저장 호환 58행이 포함되며, 스킬 189행(대표 144·전용 45) 중 호환 대표 62행은 획득 비활성입니다. 신규 38개 정의는 기존에 검증한 효과·아이콘·모션을 새 ID로 연결하고 기존 75개 교체 별칭과 이미 소유한 정예 전용 효과를 보존합니다. MonsterDropData는 678행이며 비활성 스킬의 드롭 확률은 0입니다.

마나 자연 회복은 `CombatManaStateLogic`, v2 피격·회복은 `HeadlessCombatHitPipelineLogic`·`HeadlessCombatDamageResolutionLogic`·`HeadlessCombatVitalEffectLogic`, 투사체·장판 표시는 `PlacementCombatEffectsPresenterLogic`에 연결한다. `PlacementCombatPresenterLogic`은 설치형 화면 컨텍스트와 장애물 액터를 유지한다.

전투 즉시 결산 버그: 서버의 `placement-hex-56-monster-balance-v12`를 화면이 v11 외 구형 기록으로 오판했던 경로를 수정했다. 현재 `ExpeditionCombatSessionOrchestratorLogic.BeginCombatReplay`는 v11·v12·v13의 인트로와 저장 cue를 재생하며 지원 목록 밖의 기록만 결과 화면을 표시한다. 저장 전투를 재계산하거나 보상을 다시 지급하지 않는다. `combat_intro_presentation_regression.py::ReplayVersionRegression`은 서버 생성 버전과 화면 허용 버전·기존 v11/v12 재생 호환을 함께 검사한다.

## 라이벌 V3 계약

`PendingJobSupportLogic.SupportBuildAutoFrozenSnapshot`은 매칭 객체 전체를 분리 복사해 `rivalRoster={schemaVersion=2,parties,targetCount,...}`로 기록한다. `NormalizeRivalRoster`는 이 형식과 이전 dispatch 배열을 실제 팀 수 그대로 복원하며 재생성·7팀 보충·절단을 하지 않는다. 현재 형식의 목록/버전/개수 오류는 `RECOVERY_REQUIRED`이고 `CreateFrozenSession`도 실패를 전파하며 로스터+플레이어 수와 frozen layout의 수를 비교한다. schema 1의 별도 구형 helper 로스터 보충 계약은 유지한다. `SupportBuildAutoDungeonLayout`과 수동 `ConfigureDungeonSession`은 리그 대진의 6팀과 시작점 수가 같도록 그래프를 선택한다. 최상급 던전의 일반 8팀 그래프를 리그에 그대로 사용하지 않으며, 등급·테마·몬스터 풀은 선택한 던전의 값을 유지한다. 전투 cue 및 저장 결과 버전은 바꾸지 않는다.

일반 수동·자동 시작은 던전 권장 전투력 90/100/110%와 실제 장비·스킬 합계의 AI를 사용한다. AI는 선택한 3명의 위치별 레벨·승급을 맞추며 스킬 정책을 우회하지 않는다. 비슷함·강함 각 1팀만 ±2%인 외부 계정 DB 소대를 사용할 수 있다. 본인과 불명 소유자 소대는 제외한다. `QueryDungeonSnapshots`는 비슷함·강함 목표 ±2%를 각 최대 10키로 분리 조회하고 한 BatchGet으로 읽는다. 잘못된 3명 전투 데이터는 AI로 대체하고 root power 대신 실제 대원 합계로 적합성을 판정한다. 공개 전투 투영은 explorationModifiers를 보존한다.

공유 `SnapshotMatchingPolicyLogic.IsUsable`은 후보의 유한 정수 version·유한 만료시각·공개 표식을 비교 전에 판정한다. 손상된 문자열/boolean/비유한 값은 후보에서 제외하며 다음 후보 선택과 저장 원문을 보존한다. 실제 누락 필드의 기존 기본값(version·기한 0, 공개 표식 빈 값), 최소 버전 이상 허용과 소수 만료시각은 유지한다. 저장 후보를 정규화하거나 공개 DB를 다시 쓰지 않는다.

`ManualExplorationRunDomainLogic.SupportBuildRunParties`는 익명 공개 라이벌 복사본에만 누락된 멤버 ID를 `rival:<partyId>:S<slot>`으로 부여한 뒤 멤버 HP를 초기화한다. 수동 생성과 자동 `CreateFrozenSession`은 이 공통 경계를 사용하므로 같은 소대 순서로 복원하면 같은 HP 키를 유지한다. 원본 공개 소대와 플레이어·AI·리그의 기존 ID는 바꾸지 않고 재공개 시 내부 ID를 제거한다. 플레이어 ID 누락·중복 등 기존 HP 검증은 유지한다.

변이 던전의 라이벌 강화는 `AsyncSnapshotLogic.ScaleCombatantsByPowerPercent`에서 확정된 대원 `power` 합계에 125%를 적용한다. `matchingPowerBreakdown.schemaVersion=1`은 현재 매칭 단위를 식별하며 공개 투영에서도 분리 복사한다. 구성 점수는 강화 전 로드아웃 사실로 보존하고 런 복사본의 `power`·실전 스탯·파생 전투 수치를 강화한다. 장비·패시브 적용 후 스탯을 다시 매칭 점수로 환산하거나 장착 스킬·부상을 재적용하지 않는다. 현재 매칭 사실이 없는 구형 NPC의 별도 전투력 단위 변환은 유지한다. 저장된 기존 런·결과는 재산정하지 않는다.

(개편 전 던전 시즌 기록. 리그 던전 진입은 2026-10-23 제거, 아래 run/job 대조는 업데이트 전에 열린 경기에만 적용) 리그 시작은 일반 던전 매칭 대신 pendingMatch 대진에 있는 고정 상대 5팀을 주입한다. AI는 해당 등급 던전 평균 목표를 첫 승인된 출전 편성에 맞춘 후 시즌 동안 유지한다. 입장 거절은 성장 로스터 사본을 폐기하여 고정 상태와 기존 상대를 보존한다. `ResolveEntryRunMatch`가 소대·던전·진행 모드·대원 순서와 수동 시작 action(`pendingMatch.clientActionId .. "-run"`)을 검증한 뒤 고정 상대를 투영한다. 불일치는 비용 차감·run/job 생성 전에 거절한다. 다이아 주력 등록 응답 `registrationOnly=true`는 UI 갱신만 수행하고 탐험을 열지 않는다. 개인 마커·공개 발행·고정 로스터 저장이 끝나야 경기 진입을 허용한다. AI compact는 기본 스탯·장비/스킬 ID 외에 frozenEquipmentBonuses·frozenPowerBreakdown을 보존한다. 시즌 소속의 개인 forceSave 성공 전에는 공개 membership을 바꾸지 않는다. 공개 인덱스 실패는 안정 키의 본문을 보존하고 재시도하며, 등록 재시도는 확정한 시즌 상대 팀을 바꾸지 않는다. 다이아 등록 대원이 삭제·은퇴하면 다음 리그 조회에서 등록 완료를 해제하고 개인 저장 후 공개 후보를 비활성화한다. 등록 intent와 조회한 expectedEntryVersion을 명시한다. MATCH 신청에서 무효 주력이 발견되면 LEAGUE_REGISTRATION_REQUIRED로 거절하고 명시적 REGISTER 신청으로 유효 3명을 재등록한다. 재등록은 진행권을 쓰거나 확정 상대를 바꾸지 않는다. 공개 전투 소대는 확정된 modifiers(몬스터 패시브 포함)·성격과 적용 여부·피해 감소·회피·상태 저항·치명타·속성·방어 보정을 복사한다. 원래 없던 선택 수치는 추가하지 않고 명시적 0은 유지하며, 전투력·스탯을 재산정하거나 개인 대원 ID를 공개하지 않는다. 기존 저장본에 없던 보정은 소급 추정하지 않고 다음 발행부터 반영한다.

몬스터 기본 공격 연출(2026-09-30): `PlacementCombatEffectsPresenterLogic.MonsterPoses`는 전투 칸·서버 좌표를 바꾸지 않고 UI 표시 좌표·크기·회전만 합성한다. 근접은 축소·기울임 준비 → 표적 앞 돌진 → 충돌 확대 → 원위치·원각도 복귀 순서이고 피해 표시는 충돌 시점까지 대기한다. 보스(`SPAWN cue.boss`)는 몸을 기울이지 않고(회전 0) 돌진 거리를 일반 몬스터의 40%로 줄여 큰 몸집의 무게감을 유지한다(2026-10-07). 보스 스프라이트는 생성 시 첫 대원 앞 형제 순서로 옮겨 겹칠 때 대원이 앞에 보이며, 전투 시작 시 `ArrangeBoardLayers`가 순서를 복원한다. 원거리는 0.2초 몸 흔들기와 발사 반동을 주며 서버 PROJECTILE cue 뒤 투사체를 최소 0.25초 표시한다. 재생 속도·일시정지를 따르고 사망·건너뛰기·화면 종료·감소 모션에서 원래 변환을 복원한다.

몬스터 이미지 하단 정렬(2026-10-07): `Spawn`은 일반 88×74·보스 176×148 표시 영역과 하단 중앙 피벗을 사용한다. `PlacementCombatEffectsPresenterLogic.PrepareMonsterImage`는 클립 프레임 크기를 비동기로 로드·캐시하며, `FitMonsterImageFrame`은 클립 전체에 같은 픽셀 배율을 사용해 프레임별 비율을 보존한다. `PreserveSprite=None`과 프레임별 `LocalScale`로 원본 월드 피벗·오프셋 영향을 없앤다. 기존 HP 기준점(배우 위치 y−28), 이동·공격 자세·넉백 연동은 유지한다. 전투 종료·상태 변경 후 늦은 로드는 토큰으로 무효화하고 `ReleaseMotion`은 프레임 구독을 해제한다. 호스트 회귀는 크기·비율·간격·구독 및 지연 로딩 계약을 검사한다. **몬스터 크기 보정(2026-10-10)**: 88×74·176×148 영역에 그대로 맞추면 큰 몬스터(다크드레이크·붉은켄타우로스·마뇽·크림슨 발록·다크스톤골렘·예티와페페 등)가 슬라임과 같은 크기로 줄어든다. `MonsterArtScale`은 기존 영역 맞춤 배율을 하한으로 두고, 클립 대표 크기 √(최대 폭×최대 높이)가 58px일 때 75px로 그리는 기준에서 크기^0.85로 커지게 한다. 상한은 일반·엘리트 190×150, 보스 320×260이며, 보스는 이 결과에 `BossArtBoost`(1.4배)를 더 곱해 모든 보스를 크게 그린다(최대 약 448×364). 값은 `PlacementCombatEffectsPresenterLogic`의 `MonsterArt*`·`BossArt*` 속성이다. 작은 몬스터는 기존 크기를 유지한다. 터치·상세 선택 영역(RectSize)은 기존 88×74·176×148이다. `ACTOR:mon_red_drake`의 수동 2배 보정은 1배로 되돌렸다. 차원 보스(`boss_dimensional_forest`·`ruins`·`snow`·`lava`·`underwater`: 스우·윌·데미안·루시드 등)는 원본 프레임이 넓어 상한에 먼저 걸리므로 `CombatVisualPresetData`의 `ACTOR:<monsterId>` 보정으로 1.4배를 추가한다(보스 1.4배와 합쳐 상한 크기 기준 약 1.96배). 2026-10-11 추가 보정: 예티와페페 1.2배, 타나토스(일반·엘리트)·스톤골렘·파이렛(일반·엘리트)·피아누스(엘리트·로스터)·심연 비룡(`invader_g4_raider`)·게이트키퍼(`mon_ruins_gatekeeper_roster`) 1.4배, 엘리트 크림슨 발록(`mon_ruins_crimson_balrog_elite`) 1.6배를 같은 `ACTOR:<monsterId>` 보정으로 준다. 크림슨 발록 클립은 원본 재생이 빨라 `PlacementCombatEffectsPresenterLogic.MonsterClipRate`가 보스·엘리트 크림슨 발록의 스프라이트 재생 속도를 0.6배로 낮춘다(배속·일시정지·히트스톱 배율에 곱함). 기준점 정렬(2026-10-11): 원본 몬스터 프레임은 창·날개·꼬리 때문에 몸통 기준점(Sprite.Pivot)이 프레임 가운데에서 벗어난 경우가 많아(켄타우로스 +28px, 게이트키퍼 +12px, 심연 비룡 최대 +23px 등), 확대하면 HP 바와 그 아래 버프·디버프 줄이 몸통 중앙에서 어긋났다. `PrepareMonsterImage`는 프레임별 Pivot.x를 함께 캐시하고, `FitMonsterImageFrame`은 (0.5−Pivot.x)×그려진 폭만큼 `LocalPosition.x`를 옮겨 프레임마다 기준점을 배우 앵커(HP 바 x) 아래에 둔다. `ApplyMonsterImageOffset`은 FlipX에 맞춰 부호를 뒤집으며 전투 프레임 루프(`ApplyMotionPlaybackRate`)와 아트 시뮬레이터 `Layout`에서 다시 적용한다. HP·상태 줄 좌표 계산은 바꾸지 않는다. **HP 숫자 가림 수정(2026-10-15)**: Maker 실측 결과 `SpriteGUIRendererComponent.LocalScale`은 하단 피벗이 아니라 **표시 영역 중심**을 기준으로 확대한다. 그래서 영역(88×74·176×148)보다 크게 그려지는 몬스터는 (그린 높이−영역 높이)/2만큼 앵커 아래로 내려와 HP 바·숫자를 가렸다. `FitMonsterImageFrame`은 프레임마다 `monsterImageLift = max(0, (그린 높이−영역 높이)/2)`를 계산하고 `ApplyMonsterImageOffset`이 이를 `LocalPosition.y`로 적용해, 모든 몬스터 그림의 아래끝을 배우 앵커(HP 라벨 중심보다 28 위, 라벨 위끝보다 17 위)에 맞춘다. 영역보다 작은 몬스터는 내리지 않는다(올리기만 함). 적중 이펙트 기준점도 같은 양만큼 올리고, `CombatVisualPresetLogic.Head`는 중심 기준 확대로 머리 위치를 계산한다(키 큰 몬스터의 상태 아이콘·문구 위치는 그대로). 이 버그를 손으로 보정하던 `ACTOR:mon_red_drake`(y −16)·`HUD:mon_red_drake:HP`(y +20) 행은 삭제했다.

전투 즉시 결산 버그: 서버의 `placement-hex-56-monster-balance-v12`를 화면이 v11 외 구형 기록으로 오판했다. `ExpeditionCombatSessionOrchestratorLogic.BeginCombatReplay`는 v11·v12 모두 인트로와 cue를 재생하고 더 오래된 기록만 결과 화면을 표시한다. 저장 전투를 재계산하거나 보상을 다시 지급하지 않는다. `combat_intro_presentation_regression.py::ReplayVersionRegression`은 서버 생성 버전과 화면 허용 버전의 연결을 검사한다.

2026-10-01 탐험 음악 전환: 캐릭터 선택과 MANUAL/AUTO 로딩 중에는 EXPLORATION을 유지한다. 로딩창 종료 시 현재 화면 음악을 다시 결정하며, 탐험 지도와 활동 장면은 던전의 THEME_FOREST/SNOW/LAVA/RUINS/CANYON을 사용한다. 같은 테마의 지도·활동 전환은 음악을 재시작하지 않는다. 기존 위험 노드(NODE_DANGER)·전투·결과 음악 전환은 유지한다.

### 포기·접속 종료의 런 결과 초기화 계약 (2026-10-01)

진행 중 수동 탐험의 `ABANDON_RUN`·`CANCEL_RUN`과 접속 종료는 해당 런의 `resolvedCombatInjuries`·보상·경험치·진행 결과를 폐기하고 출발 전 캐릭터 부상 상태를 유지한다. Characters에는 새 부상을 적용하지 않고 런 잠금만 해제하며, 작은 ActiveRun 헤더 정리와 같은 UoW로 처리한다. 커밋 성공 뒤 RAM을 해제하고 저장 실패 때 헤더·캐릭터·RAM을 보존해 재시도할 수 있게 한다. 재생 확인 전 pendingBattle은 포기할 수 있으며, 최종 전투도 ACK 전이면 동일하다. ACK가 끝난 FINISHED_UNCLAIMED와 CLAIMED는 초기화하지 않고 정상 정산 경로를 따른다. 기존 입장 에너지 미환불 정책은 유지한다.

전투 조작·원거리 기본 공격 수정(2026-10-01): 준비 화면의 대원 이동은 드래그로만 한다(2026-10-03 갱신: 칸 클릭 이동 폐지). 대원을 눌러 끌면 들어 올려져 따라오고, 빈 왼쪽 칸에 놓으면 이동, 다른 대원 위나 그 칸에 놓으면 자리를 교환한다. 끌지 않고 누른 뒤 떼면 그 대원의 스킬 창을 연다. 놓기·자리 교환은 기존 배치 커밋 경로를 사용한다. 활의 ARROW 기본 공격은 shoot1 Onetime과 화살 클립을, 스태프의 MAGIC 기본 공격은 마법탄을 사용한다. 각 basicAttackId의 PROJECTILE cue에서 한 번 발사하며 아바타 동작 종료 신호를 기다리지 않는다. 피해·사망은 서버 확정 및 최소 0.25초 비행 완료 뒤 반영한다.

### 전투 정보 투영과 장비 최적화 책임

`CombatInspectionProjectionLogic.Build`는 전투 유닛의 공개 수치·효과·스킬 마감시각을 복사한 DTO를 만들고 변경된 투영만 기존 재생 경로에 게시한다. RNG나 원본 상태를 변경하지 않는다. 장비 귀속 허용·최적화 보너스 투영·최대 HP 적용은 `EquipmentOptimizationPolicyLogic.CanEquip`·`ApplyConfiguredProjectionBonus`·`ApplyMaxHp`의 공통 정책을 따른다. 읽기/표시 정책은 저장된 최적화 귀속·수량·영수증을 변경하지 않는다. 손상된 이전 문구에서 네이티브 실행 성공을 추정하지 않는다. 다시보기가 저장되지 않는 자동탐험 전투(`encounter.skipInspection=true`)는 틱별 투영 게시를 생략한다(2026-10-13). 결과·저장 다시보기는 동일하다.

탐험 표시 보완: 테마 육각 노드는 투명한 사각 여백 대신 육각형 분리축으로 발자국과 충돌 검사합니다. 채광 배경 Forest는 정적 displayOrder=0 및 PrepareActivityLandscape의 sibling index=1로 광석·대원 뒤에 유지합니다. 활동 외형 적용 콜백은 같은 활동이 아직 활성일 때 현재 걷기/작업 모션을 복원합니다. 조우 후 상대가 실제 도망에 성공하면 명령 응답의 rivalRetreated만 SupportBuildManualCommandResult로 전달하고 SupportPresentRivalRetreatNotice가 “적이 도망쳤습니다!”를 1회 팝업으로 표시합니다. 도착 노드의 후속 활동·후퇴 목적지 공개 범위는 유지하며 알림 플래그를 Run에 저장하지 않습니다.

`ExplorationJournalPresenterLogic.Render`는 기존 `BuildFootprintSignature`로 변경을 판정한 뒤 비어 있지 않은 trace의 실제 표식 재렌더에서만 `BuildFootprintGeometry`를 계산합니다. 공개 노드 위치와 현재 UI의 그려진 크기를 고정 크기 간선 배치에 공유하며, 동일 시그니처 호출과 빈 trace에서는 geometry·장애물·육각 판정·여백 벡터를 만들지 않습니다. 빈 trace도 기존 표식·받침·플래시·툴팁을 정리합니다. geometry는 지역 테이블이고 독립 비어 있지 않은 `RenderFootprints`·배치 조회인 `FootprintLayout`·`FootprintPositionsAtScale` 호출마다 새로 읽습니다. geometry에 없는 metadata·scalar trace 키는 `FootprintPositionWithGeometry`가 기존 좌표 reader의 안전한 기본값으로 위임합니다. 기존 시그니처 문자열과 양방향 간선·가림 회피·플래시·만료 계약을 유지합니다. 표식은 33×33 캔버스·24×32 받침 고정 크기이며 짧은 구간은 한 개부터 배치하고 기본 보폭 30·간선당 최대 32개를 유지합니다.

운영 공지 게시 저장 계약: `SharedStorageLogic.InitializeLiveOpsDocument`는 예약 공지/이벤트 일정 문서만 최초 생성하며 신선한 readback으로 ACK 유실을 확인한다. mail/roster/liveops의 선출 값 해제는 `ResetRejectedSharedInitializer` 한 경계에서 크레딧 거절과 신선한 문서 부재를 모두 검사한다. 허용한 공유 문서 counter namespace만 사용하며 업무별 scope·선출·복구 응답은 각 initializer가 유지한다. 불명확한 과거 실패를 자동 해제하지 않는다. `LiveOpsOverrideSupportLogic.Load`는 stale 상태를 유지하고 쓰기에서 차단한다. `LiveOpsRuntimeCatalogSupportLogic.MutateOverride`는 저장 ACK와 이후 목록/인스턴스 갱신을 구분하며 갱신 실패에도 저장 성공·revision을 보존하고 재갱신을 예약한다. `schemaVersion`은 공지 ID로 사용할 수 없다. 저장 완료·갱신 지연 결과는 운영자 화면에서 별도 다국어 안내로 표시한다.

2026-10-14 전투 사운드: `AudioCueLogic.BattleVictorySoundEnabled=true`로 승리음을 활성화했다. 일반 전투 배너·보스 승리 회고·보스 fallback은 `BATTLE_RESULT_VICTORY`(RUID `18316ad4461f4f4ea3c85f92ac69e2b0`)를 재생하며 기존 `VICTORY` cue도 같은 음원을 가리킨다. 사용자 제공 4초 WAV는 `Assets/Audio/BattleVictory/`에 원본과 등록용 OGG·manifest를 보관하고 그룹 `D3vBO`에 등록했다. 점유 시간은 4000ms이며 전투 외 `UI_REWARD_FANFARE`는 유지한다. `BattleIntroSoundEnabled=true`로 칼·방패 진입음을 활성화하고 `BATTLE_INTRO_STING`을 사용자 제공 3초 `sword-shield-original-refined.wav`(RUID `b1c44a5a98194b809e33ee7e55bf4135`)로 교체했다. 원본·등록용 OGG·manifest는 `Assets/Audio/BattleIntro/`에 보관하며, 이전 `BATTLE_INTRO_SLASH`를 겹쳐 재생하지 않는다. `BGMTrackData.MAPLE_COMBAT`은 `bc730b6f06c7434880ff08cd1d112634`로 교체했다. 일반 몬스터·다른 탐험대 배치와 실제 전투가 동일 `COMBAT` 상태를 사용하므로 시작 버튼 후에도 같은 재생 위치를 이어 간다. 보스 BGM 및 기존 RUID별 조절값·개인 음량 설정·계정 데이터는 유지한다.
