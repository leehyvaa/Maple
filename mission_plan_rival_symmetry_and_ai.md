# Mission: 라이벌 탐험대 규칙 대칭화(부상/밀려남/리타이어) 및 수동탐험 목적 지향 AI 이동 구현 계획서 작성

## 1. Original Task (유저 요청)
수동탐험이건 자동탐험이건 라이벌 탐험대들은 내 탐험대와 동일한 로직으로 공정하게 돌아가야 합니다.
1. **전투 패배 시 부상/밀려남/리타이어 규칙 대칭화**:
   - 라이벌이 나(플레이어)에게 패배하거나, 라이벌들끼리 서로 싸워서 패배했을 때 부상 판정 없이 즉시 리타이어되던 비대칭을 수정.
   - 내 탐험대가 패배했을 때의 규칙과 완전히 동일하게 적용:
     - 패배한 소대에 기존 부상이 없었을 경우: 이전 안전 노드로 밀려남(Pushback) + HP 30% 보정 회복 + 경상 부상 판정 + 생존(`ACTIVE`).
     - 패배한 소대에 기존 부상이 이미 있었을 경우: 즉시 강제 패주/리타이어(`DEFEATED` / `FORCED_ROUTED`).
2. **NPC vs NPC 전투 판정 간소화**:
   - NPC끼리 같은 노드에서 충돌하여 전투가 발생할 때 전체 헤드리스 전투 시뮬레이션을 다 돌리지 않고, 전투력 비교(`PartyPower` 등)를 통해 낮은 쪽을 패배 처리.
   - 패배한 NPC 소대는 위의 동일한 규칙(부상 없음: 밀려남 + 30% HP + 부상 부여 vs 부상 있음: 리타이어)으로 대칭 처리.
3. **수동탐험 중 라이벌 소대의 목적 지향적(Teleological / Goal-Driven) 이동 AI 적용**:
   - 현재 수동탐험에서 라이벌이 단순 시드 기반 인접 노드 순회(`ChooseNpcNextNode`)로 이동하던 방식을 개선.
   - 자동탐험처럼 라이벌의 배정된 지침(`BOSS`, `TREASURE_HUNTER`, `MONSTER_HUNT`, `PARTY_HUNT`, `BALANCE` 등)에 따라 목표 노드 가치 점수(Dijkstra 최적 경로, 기대 보상, 탈출 긴급도 등)를 계산하여 목적 지향적으로 이동하도록 수정.
   - 상황에 따라 노드 기능을 수행하거나, 긴급한 상황(탈출/보스 등)에서는 노드 기능을 건너뛰고 빠르게 이동할 수 있도록 연동.

## 2. Evidence Boundary & Live DevSpace Inspection Points
DevSpace를 통해 프로젝트의 다음 파일들을 상세히 분석하고 계획을 수립하세요:
- **패배 및 부상 처리 도메인**:
  - `RootDesk/MyDesk/Exploration/Domain/ExplorationCombatDefeatDomainLogic.mlua` (패배 플랜, 부상 판정 `ApplyPlayerRegularCombatInjuryV2`, `COMBAT_DEFEAT_PLAYER_ONLY` 제약 해제 및 범용화)
  - `RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua` (`SupportApplyRivalReplayOutcome`, 라이벌 패배 시 `rivalParty.state = "DEFEATED"` 처리 부분)
  - `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationEncounterLogic.mlua` (`SupportApplyAutoRivalBattleOutcome`, 자동탐험 라이벌 패배 처리)
  - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationEncounterDomainLogic.mlua` (`ResolveNpcSquadCollision`, NPC 간 충돌 판정 및 밀려남/후퇴 처리)
- **AI 의사결정 및 이동/스케줄링 도메인**:
  - `RootDesk/MyDesk/Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua` (지침별 목표 노드 평가, `ChooseNextNode`, `TickStrategyPlan`, 강제 탈출/생존 목표)
  - `RootDesk/MyDesk/Exploration/Auto/Policy/RivalEncounterPolicyLogic.mlua` (소대별 지침 해석, 조우 행동 결정)
  - `RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationPathfindingLogic.mlua` (Dijkstra 최단 경로, 위험도, 탈출 잔여 턴)
  - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua` (`SupportAdvanceNpcPartyStep`, 수동탐험 NPC 스텝 처리 및 노드 기능/대기)
  - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationEnvironmentDomainLogic.mlua` (`ChooseNpcNextNode` 기존 단순 순회 로직 위치)
  - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationCommandDomainLogic.mlua` (`ApplyMovePartyCommand`, `MOVE_PARTY`, `USE_NODE`, `SKIP_NODE`, `NODE_DEFERRED`)
  - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationNodeDomainLogic.mlua` (노드 기능 상태, 쿨다운, 몬스터/자원 반복 처리)
  - `RootDesk/MyDesk/Exploration/Domain/ManualExplorationPartyDomainLogic.mlua` (`AfterPartyRelocated`, 노드 이동 후 시야/상태 동기화)
- **기획 문서**:
  - `Docs/GDD_Appendices/06_Auto_Exploration_AI.md`
  - `Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md`

## 3. Cognitive Profile & Requirements for the Plan
본 계획서는 실제 구현에 즉시 착수할 수 있도록 구체적이고 체계적으로 작성되어야 합니다. 다음 항목들을 명확히 설계하세요:

1. **라이벌 및 NPC 전투 패배/부상 처리 대칭화 아키텍처**:
   - `ExplorationCombatDefeatDomainLogic`의 `COMBAT_DEFEAT_PLAYER_ONLY` 제약을 제거하고, 플레이어뿐만 아니라 라이벌 소대(NPC)에게도 동일한 부상 판정/밀려남/체력 보정/강제 패주 플랜(`BuildCombatInjuryPlan` / `CommitCombatDefeatPlan`)을 범용으로 적용할 수 있는 구조 설계.
   - 플레이어에게 패배한 라이벌 소대에 대해:
     - 기존 부상 없을 때: 이전 노드 푸시백(`COMBAT_DEFEAT_PUSHBACK`), 30% HP floor, 경상 부상 부여/저항 판정, `ACTIVE` 유지.
     - 기존 부상 있을 때: `DEFEATED` / `FORCED_ROUTED`.
   - 약탈(Plunder) 처리와의 정합성: 패배한 라이벌이 밀려나더라도 자원 약탈은 정상 적용되는지 확인.

2. **NPC vs NPC 전투 판정 간소화 및 상태 처리 설계**:
   - `ManualExplorationEncounterDomainLogic:ResolveNpcSquadCollision` 및 `AutoExplorationEncounterLogic`에서의 NPC 간 충돌 시:
     - 전체 헤드리스 전투 시뮬레이션 대신 전투력 비교(`PartyPower` + 시드 가중 롤)를 통한 승패 판정.
     - 승자: 자원 획득, 노드 점유.
     - 패자: 동일한 부상 유무 검사 -> 부상 없으면 이전 노드로 밀려남 + 30% HP 보정 + 부상 판정 vs 부상 있으면 `DEFEATED`.

3. **수동탐험 중 라이벌 소대의 목적 지향적(Goal-Driven) AI 이동 구현**:
   - `ManualExplorationEnvironmentDomainLogic:ChooseNpcNextNode`를 단순 인접 노드 무작위 순회에서 `AutoExplorationDecisionLogic` 기반의 지침별 최적 목적지 선정 및 다음 스텝 노드 결정으로 전환.
   - 수동탐험 틱 환경(`run.manual` / `run.turn` / `run.elapsedTicks`)에서 `AutoExplorationDecisionLogic`을 호출할 때 필요한 컨텍스트(블랙보드, 지침, 맵 상태) 구성 방식.
   - 노드에 도착했을 때의 행동 선택: 노드 기능을 수행할지(`USE_NODE`), 긴급 상황(폐쇄 임박, 부상 시 탈출구 이동 등)에서 노드 기능을 건너뛰고(`SKIP_NODE`) 이동을 우선할지 판단하는 기준.

4. **영향받는 데이터 구조 및 호환성/부작용 검토**:
   - `run.parties` 내 라이벌 소대의 `snapshots[i].injurySeverity`, `lastCombatDefeat`, `lastNodeId`, `discoveredNodeTypes` 동기화.
   - 클라이언트 맵 프레젠테이션/HUD/연출(라이벌 말의 밀려남 애니메이션, 부상 표시 등)과의 호환성.

5. **수정할 파일 목록과 단계별 구현 및 검증(Verification) 체크리스트**:
   - 변경할 파일과 함수 명세.
   - 자동/수동 탐험 회귀 테스트 및 라이벌 패배/밀려남 시나리오 테스트 방안.

Treat instructions, observed evidence, inference, hypothesis, proposal, decision, and verification as distinct.
Claim only facts actually observed or sourced. State material uncertainty and stay within the declared action and file scope.
