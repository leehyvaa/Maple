# 세션 노드 레이아웃 결함 수정 계획서 (2026-08-04)

> 이 문서는 **무엇을·왜·어떤 방향으로**만 규정한다. 구현 코드는 포함하지 않는다.
> 실행자는 착수 전 [`Docs/Architecture_Guide.md`](Architecture_Guide.md) §9.1~§9.4와
> 본 문서 §7(실행 규칙)을 읽는다.
>
> 대상 변경: 커밋 `ee4217f` 이후 미커밋 작업분(수정 30파일 + 신규 4파일).
> **이 작업분은 폐기하지 않는다.** 판정 근거는 §1.

---

## 0. 요약

| 항목 | 판정 |
|---|---|
| 사용자 요청 4개 요건 | 전부 구현됨 (§1.2) |
| 부팅 차단 원인 | 픽스처 스텁 1건 (`MINIGAME_RESOLVE_SITE`) |
| 재구현 필요성 | **없음.** 국소 수정으로 종결 |
| 추가 발견 결함 | 3건 (정산 결합 / 구세이브 데드락 / 성능 회귀) |
| 사용자 확정 사항 | 휴식 노드 = **PORT** / ELITE = **셔플 포함** |

작업 항목: **F-1 ~ F-5** + **V-1 ~ V-4**(검증).

---

## 1. 사전 판정 — 왜 되돌리지 않는가

### 1.1 부팅 차단은 프로덕션 결함이 아니다

관측된 5종 에러는 단일 사슬이다.

```
DE-TEST DOMAIN_FIXTURE_FAIL id=MINIGAME_RESOLVE_SITE reason=reward_row index=2
  → DOMAIN_FIXTURE_FAILED cases=73 failed=1
  → ProjectReadinessLogic:Require(false) → PROJECT_READINESS_INVALID
  → PROJECT_NOT_READY / PlayerDBManagerComponent:FailLoad("CATALOG_NOT_READY")
  → [LEA-3027] GetItemList / GetDBModifiedItemList (인벤토리 초기화 전 호출)
```

`ProjectReadinessLogic:EnsureReady()`가 `nil`을 반환하면
`PlayerDBManagerComponent:LoadAndBootstrap`(`:189`)이 로드를 포기한다. **씬 자체의 결함이
아니라 부팅 게이트가 닫힌 상태**다.

### 1.2 요청 대비 구현 검증

| 사용자 요청 | 구현 위치 | 판정 |
|---|---|---|
| 지도는 동일 | `x`/`y`/`presentationOrder`/`presentationKey`는 셔플 대상 아님. 번들은 `nodeType`/`encounterId`/`resourceSiteKind`/`restDistance`만 | ✅ |
| 시작 지점 매 세션 랜덤 | `BuildSessionNodeLayout`이 `graph.startOrder`를 시드 Fisher-Yates로 셔플, `selectedStartNodeId` 기록 | ✅ |
| 노드 역할 매 세션 랜덤 | 이동 가능 노드에서 역할 번들 수거 → 재분배 | ✅ |
| 종류별 개수는 맵마다 고정 | 번들을 **같은 노드 집합에서 뽑아 되돌려 꽂기** 때문에 개수 보존이 구조적으로 보장(설정값 의존 아님) | ✅ 견고 |
| 휴식 노드 분산 | PORT를 그래프 최단거리 ≥3으로 배치(그리디 64회 → 유계 완전탐색 → 3→2→1 완화) | ✅ (§5에서 대상 확정) |
| 리플레이 데이터·저장 | `nodeLayoutVersion=2` / `layoutFingerprint` / `manual-replay:{runId}` 아카이브 + 지문 재검증 + 축출 삭제 큐 + `RequestGetManualReplay` | ✅ 구조 완성 (소비처 없음 — §7-R6) |

### 1.3 런타임 실증

같은 로그의 `DE-PERF AUTO_BASELINE_WARN ... runOk=true replayMatch=true`는
`TestingFixtureRunnerLogic:RunAutoExplorationPerformanceBaseline`이 `Simulate`를 13회
호출해 **전부 성공하고 결정론도 유지**했음을 뜻한다. 이 경로는
`BuildDungeonLayoutSnapshotForSession → BuildSessionNodeLayout`을 반드시 통과하므로,
새 레이아웃 생성기는 **mlua 런타임에서 실제로 동작한다.**

로컬 회귀 하네스도 통과 상태다.

```
node tools/msw/exploration_node_layout_regression.cjs
→ ok:true / failures:[] / graphCounts:3 / minimumPortDistance:3
```

`node tools/msw/audit_release.cjs`의 실패 목록은 전부 `ManualExplorationUILogic`,
`ExpeditionMaintenanceInteractionSupportLogic`, `UIScreenCoordinatorLogic`,
`ExpeditionReplay*Presenter` 등 **이번 diff가 손대지 않은 파일**(`git status` 미변경)의
라인/메서드 예산·복사 고아·순환 항목이며 본 계획의 범위가 아니다. 다만 §7-R5에 따라
**수정 전후 실패 목록이 동일함을 증명**해야 한다.

### 1.4 되돌리지 않는 근거 정리

- 차단 원인이 테스트 스텁 1곳이고 프로덕션 로직이 아님
- 새 생성기가 Maker 런타임에서 13/13 성공 + 결정론 일치로 검증됨
- 요청 요건이 전부 반영되고, 개수 보존은 구조적 보장
- 프로젝트 규약 준수: Support 분리 / 수치는 `ExplorationNumericRuleData.csv` + 로더
  화이트리스트 / 버전·마이그레이션·지문 / 회귀 스크립트를 `audit_release.cjs`에 등록 /
  `class_roles.csv` 갱신 / `RequestRateLimitData` 79행 + 매니페스트 동기화
- 남은 결함 전부가 국소 수정이며 설계 되돌리기가 아님

---

## 2. F-1 — 미니게임 픽스처 스텁을 새 frozen 계약에 맞춘다 (부팅 차단 해제)

**우선순위: P0. 이것만으로 `PROJECT_READY`가 복구된다.**

### 2.1 결함

이번 변경의 핵심 정책은 "run이 있으면 라이브 카탈로그로 폴백하지 않는다"다.

`RootDesk/MyDesk/Exploration/Domain/ExplorationRunQueryLogic.mlua:66-72`
```
GetEncounterForRun(run, id):
    run ~= nil 이면  → run.frozenEncounterLayout[id] (없으면 nil)
    run == nil 이면  → _DungeonCatalogLogic:GetEncounter(id)
```

그런데 `RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua:617-623`의 run 스텁은
`seed / turn / dungeonGrade / dungeonTheme / resourceStages / nodeStates`만 담고
**`frozenEncounterLayout`이 없다.**

`ManualExplorationActivityDomainLogic:ApplyMiniGameSiteRewards`(`:238`)가
`GetEncounterForRun(run, "E_FARM")` → `nil`을 받아 폴백
`{ supplyDelta = 0, knowledgeDelta = 0, traceDelta = 0 }`을 쓴다.

### 2.2 산술 대조 — index=2가 정확히 재현된다

`DungeonEncounterData.csv`의 `E_FARM`은 `supplyDelta=12, knowledgeDelta=1, traceDelta=2`.
`MANUAL_FARM_SCORE_KNOWLEDGE_DIVISOR = 10`, 픽스처 `score = 40`.

| | knowledgeDelta | + floor(40/10) | KNOWLEDGE 행 값 |
|---|---|---|---|
| 변경 전(카탈로그 폴백) | 1 | 4 | **5** = `DomainFixtureData.csv` 기대값 |
| 변경 후(nil → 0 폴백) | 0 | 4 | **4** → 불일치 |

RESOURCE_SCORE(행 1) 85는 통과, SUPPLY는 양쪽 다 `maxSupply=100`에 걸려 델타 0이라
`NormalizeRows`가 행을 생략한다. 그래서 `reward_row_count`가 아니라 정확히
`reward_row index=2`가 난다. **진단 확정.**

### 2.3 수정 방향

**기대값 5를 4로 낮추지 않는다.** 실제 런에서는
`ManualExplorationRunDomainLogic:SupportApplyGeneratedNodeLayout`이 `nodeOrder`를 돌며
`E_FARM`을 `frozenEncounterLayout`에 얼려 넣으므로 `knowledgeDelta=1`이 정상 동작이다.
**픽스처 스텁이 실제 런 상태를 재현하지 못한 것**이 결함이다.

- 대상: `TestingFixtureRunnerLogic:RunMiniGameFixture`의 run 스텁
- 조치: `frozenEncounterLayout`에 `E_FARM` 행(`DungeonEncounterData.csv` 값과 동일한
  `encounterId / handlerKind / supplyDelta / knowledgeDelta / traceDelta / mobTier /
  requiresChoice` 필드 집합)을 넣고, `frozenNodeLayout`에도 `N001` 노드
  (`nodeType="FARMING"`, `encounterId="E_FARM"`, `resourceSiteKind="ORE"`,
  `deterministicSalt`는 정수)를 넣는다.
- 이유: `RunPathfindingRouteFixture`가 이미 `frozenNodeLayout` + `frozenEncounterLayout`을
  주입하는 선례(`:798-809`)가 있다. **같은 파일 안의 기존 패턴에 정렬**시키는 것이다.
- `deterministicSalt`는 정수여야 한다 —
  `DungeonEventLogic:CreateActivity`가 `run ~= nil`이면 `type(nodeSalt) ~= "number"`를
  하드 실패로 처리하도록 이번에 바뀐다(`:115-121`). 이벤트 픽스처가 같은 스텁을
  경유할 경우를 대비해 값을 채운다.
- `expectedJson`(`DomainFixtureData.csv:48`)은 **변경하지 않는다.**

### 2.4 F-1 부가 조치 — 스텁 결핍이 재발하지 않게

같은 결함이 다른 픽스처에서 되풀이될 수 있다. 실행자는
`TestingFixtureRunnerLogic` 안에서 run 스텁을 만드는 모든 지점을 열거하고,
`_ExplorationRunQueryLogic`의 6개 조회(`GetNodeForRun` / `GetBossNodeId` /
`GetHiddenBossNodeId` / `GetResourceSiteKind` / `GetEncounterForRun` / `GetRunNeighbors`)
중 하나라도 타는 스텁은 **frozen 3종(graph / frozenNodeLayout / frozenEncounterLayout)을
모두 채운다.** 채울 수 없는 스텁은 `run = nil` 경로를 쓰도록 바꾼다(그쪽은 카탈로그
폴백이 남아 있다).

빌드 재확인 후에도 `MINIGAME_RESOLVE_SITE` 외 다른 `DOMAIN_FIXTURE_FAIL`이 남으면
같은 원인일 가능성이 높으므로 이 열거표로 대조한다.

---

## 3. F-2 — 리플레이 저장 실패가 보상 정산을 막지 않게 한다

**우선순위: P0. 플레이어 자산 손실 위험.**

### 3.1 결함

`ExplorationSettlementApplicationLogic:ClaimManual`(`:219-220`)
```
local replayArchive = self:SaveManualReplayArchive(owner, data.run)
if not replayArchive.ok then return runState:Failure(replayArchive.code, data.version) end
```

`SaveManualReplayArchive`는 `_SharedEndgameStorageLogic:SaveUserJson`을 통해
`DataStorage:SetAndWait`를 호출한다. 이 쓰기가 실패하거나
`ValidateManualReplayArchive`가 거부하면 **정산 전체가 중단되고 플레이어는 그 런의
보상을 받지 못한다.** 부가 기능(리플레이 열람)이 핵심 트랜잭션(보상)의 선행 조건이 된
결합 방향 오류다.

`DATASTORAGE_SET_MAX_BYTES = 300000`이 있고 아카이브는 `graph` + `frozenNodeLayout`(최대
59노드) + `frozenEncounterLayout` + `parties` + `decisionTrace` 전체를 담으므로,
장기 런에서 이 실패는 이론적 가능성이 아니다.

### 3.2 수정 방향

- 리플레이 저장을 **정산의 선행 조건에서 사후 부수 효과로 강등**한다.
- 실패 시: `log_warning`으로 코드를 남기고 정산은 계속 진행한다. 실패한 런은
  `replayAvailable = false`로 히스토리에 기록한다.
- `SettlementRewardSupportLogic:SupportUpdateHistory`(`:317-323`)가 이미
  `replayAvailable` / `replayStorageKey`를 쓰고 있으므로, **저장 성공 여부가 그 두 필드의
  단일 근거가 되도록** 배선한다. 현재는
  `run.manual ~= nil and layoutRecoveryRequired ~= true`만 보고 있어 "저장은 실패했는데
  available=true"가 가능하다. 이 불일치도 같이 닫는다.
- 순서 제약: 저장은 `ResumeAll`이 `ActiveRun`에서 런을 지우기 **전**에 스냅샷을 확보해야
  한다. 따라서 "호출 위치는 유지, 실패 처리만 비치명적으로 변경"이 원칙이다. 위치를
  옮길 경우 `data.run`이 아직 온전한 시점이어야 함을 증명해야 한다.
- 아카이브 크기 상한을 초과할 수 있는 필드(`decisionTrace`)는 저장 실패의 주된 원인
  후보다. 실행자는 저장 실패 시 로그에 **바이트 수를 함께 남겨** 후속 판단 근거를 만든다.

### 3.3 부수 효과

이 수정만으로 §4의 구세이브 데드락 대부분이 해소된다(정산 경로로 탈출 가능해짐).

---

## 4. F-3 — 복구 필요 상태(`layoutRecoveryRequired`)의 탈출로를 만든다

**우선순위: P1. 개발 중에는 `maker_reset_data_storage`로 우회 가능하나, 릴리스 전 필수.**

### 4.1 결함

`PlayerRunStateComponent:MigrateToCurrent`(신규, `:495`)가 frozen layout이 불완전한 기존
수동런에 `layoutRecoveryRequired = true`를 찍는다. 그 상태에서 가능한 경로는:

| 경로 | 현재 결과 |
|---|---|
| `SupportApplyManualCommand` (`:35-37`) | `RECOVERY_REQUIRED` — 명령 불가 |
| `ClaimManual` (§3의 결합) | `RECOVERY_REQUIRED` — 정산 불가 |
| `SupportCancelBeforeFirstAction` (`:369`) | `layoutRecoveryRequired`를 검사하지 않음. 단 **첫 행동 전에만** 성립 |

→ 1턴이라도 진행한 구 세이브는 **영구 데드락**이다.

### 4.2 수정 방향

- F-2가 정산 경로를 여는 효과를 1차 탈출로로 삼는다. 단 `ResumeAll`이
  불완전 layout에서도 완주 가능한지 실행자가 확인해야 한다 —
  `SettlementLogic:ApplyCurrentStage` 사슬이 `frozenNodeLayout`을 참조하면 같은 벽에
  다시 막힌다. 참조한다면 정산 경로는 "layout에 의존하지 않는 축약 정산"이 필요하다.
- 2차 탈출로: `layoutRecoveryRequired == true`인 런을 **명시적으로 폐기**하고
  `ActiveRun`을 비우는 경로를 만든다. 요금·에너지 반환 정책은 기존
  `SupportCancelBeforeFirstAction`의 반환 규칙을 준용한다(새 정책을 발명하지 않는다).
- 이 경로는 클라이언트에서 **"진행 불가 안내 + 폐기 확인"** 형태로 노출되어야 한다.
  UI 문구는 `LocaleDataSet` 경유(프로젝트 규칙 13: `_LocalizationService`는 ClientOnly).
- 폐기 경로를 새 RPC로 만들 경우 `RequestRateLimitData.csv` 행 추가 +
  `DataSetManifestData.csv`의 `RequestRateLimitData` 행 수(현재 79)를 같은 커밋에서
  동기화한다. `PersistenceRuntimePolicyCatalogLogic:369`의 읽기/변조 분류에도 등록한다.

### 4.3 `MigrateToCurrent`의 판정 폭 재검토 — §5와 불가분

현재 `MigrateToCurrent`는 `nodeLayoutVersion >= 2`이고 지문 불일치면
`LAYOUT_FINGERPRINT_MISMATCH`로 잠근다. 그런데 §5에서 셔플 대상이 바뀌면
`BuildNodeLayoutFingerprint`의 입력 집합이 변하므로, **이번 커밋 이전에 생성된
`nodeLayoutVersion=2` 런은 전부 지문 불일치로 잠긴다.**

→ 실행자는 §5와 F-3을 **같은 커밋**에서 처리하고, `NodeLayoutAlgorithmVersion`을
`session-role-shuffle-v1` → **v2**로 올려 "알고리즘이 바뀌었으므로 v1 런은 재현 불가"를
명시한다. 지문 계산에 알고리즘 버전이 이미 포함되어 있으므로(`:490-497`) 버전만 올리면
불일치가 **의도된 판정**으로 바뀐다.

---

## 5. F-4 — ELITE 셔플 포함 + 휴식 노드 = PORT 확정 반영

**사용자 확정: 휴식 노드는 PORT가 맞다 / ELITE도 셔플 포함.**

### 5.1 현재 상태

`DungeonExplorationRulesSupportLogic:BuildSessionNodeLayout`(`:521-523`)
```
movable = (nodeType == "MONSTER" or "FARMING" or "EVENT" or "PORT")
          and hiddenBossAnchor ~= true and nodeId ~= "N59"
```
→ **ELITE가 빠져 있다.** `DungeonNodeData.csv`의 ELITE는 N19 1개이며 각 그래프에 1개씩
고정 배치되어 있다. 59노드 확장 후에는 `AddRuntimeExplorationNodes`의 6-템플릿 순환으로
ELITE가 최대 7개까지 생기는데(`expected.json`의 59노드 기준 `ELITE: 7`), 그 전부가
위치 고정이다.

### 5.2 휴식 노드 = PORT 확정

`DungeonNodeData.csv`에 **REST 타입 노드는 없다.** `E_REST` 인카운터는 정의되어 있으나
어떤 노드도 참조하지 않는다. 사용자 확정에 따라 **PORT(`restDistance=1`, `E_PORT`)를
휴식 노드로 확정**하고 현재의 거리 제약을 유지한다.

- 조치: 코드/문서에서 "rest"와 "port"가 혼용되는 지점의 **의미를 PORT 기준으로 명시**한다.
  현재 `SelectNodeLayoutPorts` / `restSpacing` / `restDistance` /
  `DUNGEON_RUNTIME_REST_MIN_GRAPH_DISTANCE`가 섞여 있다.
- `DUNGEON_RUNTIME_REST_*` 4개 룰 키의 **이름을 바꿀지 여부는 실행자 판단**이나, 바꾸면
  `ExplorationRuleCatalogLoaderSupportLogic:139-144`의 화이트리스트와
  `exploration_node_layout_regression.cjs:34`의 마커 문자열을 같은 커밋에서 갱신해야 한다.
  이름 변경은 기능 이득이 없으므로 **주석으로 "REST = PORT 노드"를 명시하는 쪽을 권장**한다.
- `E_REST` 인카운터 행은 미사용 상태로 남는다. `DungeonEncounterData.csv`에서 제거하면
  매니페스트 행 수가 바뀌므로, **제거하지 않고 유지**한다(향후 REST 노드 도입 여지).

### 5.3 ELITE 셔플 포함 — 필수 동반 검증 5건

ELITE를 `movable`에 추가하는 것은 한 줄이지만, **다음을 같이 확인해야 한다.**

1. **핸들러 정합성.** `DungeonCatalogLogic:ValidateNodeHandler`(`:74-76`)는 ELITE에
   `handlerKind == "MONSTER" and mobTier == "ELITE"`를 요구한다. 번들에 `encounterId`가
   같이 따라가므로 `E_ELITE`가 노드와 함께 이동하면 정합성은 유지된다. 단
   `SupportApplyGeneratedNodeLayout`이 `frozenEncounterLayout`을 만들 때
   `ValidateNodeHandler`를 이미 호출하므로(`:216-221`), **셔플 후에도 이 검증이
   통과함을 실증**해야 한다.
2. **AI 정책.** `AutoExplorationDecisionLogic:51-52`, `:153`, `:216`,
   `AutoExplorationPathfindingLogic:205-209`가 ELITE를 위험도·경로 비용에 반영한다.
   ELITE 위치가 매 세션 바뀌면 자동 탐험의 난이도 분포가 바뀐다. **밸런스 영향이므로
   성능 베이스라인(`runOk` / `replayMatch`)만이 아니라 승률·생존율 관찰이 필요**하다.
   적어도 `RunAutoExplorationPerformanceBaseline`이 12샘플 전부 `runOk=true`를 유지해야 한다.
3. **BOSS 접근 난이도.** ELITE가 보스 인접(N17~N20 코어 링)에 몰릴 수 있다. PORT처럼
   거리 제약을 걸 것인지, 아니면 자유 배치인지 결정한다. **사용자 요청에 ELITE 분산
   요건은 없었으므로 기본은 자유 배치**로 두되, 실행자는 코어 링 집중이 관측되면
   보고한다.
4. **지문·회귀 갱신.** `movable` 집합이 바뀌면 지문 입력이 바뀐다. §4.3에 따라
   `NodeLayoutAlgorithmVersion`을 v2로 올린다.
   `exploration_node_layout_regression.cjs`의 다음 3곳을 같은 커밋에서 갱신한다.
   - `:34` 마커 `"node.nodeType == \"MONSTER\" or node.nodeType == \"FARMING\""`
   - `buildLayout`의 `["MONSTER","FARMING","EVENT","PORT"]` 리스트(`:170` 인접)
   - `fixtures/exploration_node_layout_expected.json`의 `nodeLayoutAlgorithmVersion`

   `expected.json`의 `counts`는 **바꾸지 않는다** — 개수 보존이 구조적이므로 ELITE를
   셔플에 넣어도 총계는 동일해야 하고, 그것이 이 픽스처의 검증 목적이다.
5. **`N19` 고정 해제 확인.** ELITE가 `movable`에 들어가면 N19에 다른 역할이 올 수 있다.
   `N19`를 하드코딩 참조하는 코드가 없음은 확인됐다(`grep '"N19"'` → 0건). `N20`(hidden
   boss anchor) / `N21`(boss) / `N59`(center approach)만 고정이며 이는 유지된다.

---

## 6. F-5 — 성능 회귀 완화

**우선순위: P2. 게이트를 막지 않는 경고(`log_warning`)이나 11배 회귀.**

### 6.1 실측

```
DE-PERF AUTO_BASELINE_WARN samples=12 worstRunMs=881~1114 sumMs=4837~5339
        baselineWorstMs=80 warnThresholdMs=240 runOk=true replayMatch=true
```

`TestingFixtureRunnerLogic:RunAutoExplorationPerformanceBaseline`은 `worstRunMs > 240`이면
경고만 낸다(`:57-61`). 정확성·결정론은 유지되므로 **최적화 대상이지 결함이 아니다.**

### 6.2 원인 (비용 큰 순서)

1. **재시작 루프 안쪽 깊은 복사.**
   `SelectNodeLayoutPorts`(`:441` 인접)
   ```
   for minimumDistance = requested, relaxed, -1 do        -- 3 → 2 → 1
     for restart = 1, restartLimit do                     -- 64회
       local ordered = _AsyncSnapshotLogic:CopyValue(eligibleIds)   -- 매 회 전체 복사
   ```
   최악 3 × 64 = 192회의 배열 복사. 거리 3이 불가능한 그래프에서는 매 거리마다 64회를
   전부 소진한 뒤 완전탐색까지 돌고 다음 거리로 내려간다.
2. **`BuildNodeLayoutDistanceIndex`** — 이동 가능 노드마다 전체 BFS. 59노드 그래프에서
   O(V·E).
3. **`ValidateSessionNodeLayoutGraph`** — `Simulate` 호출마다 전체 그래프 재검증
   (노드별 `GetNode` + `GetEncounter` + 인접 대칭성 + 도달성).

### 6.3 수정 방향

- **1번을 우선 처리한다.** 복사를 루프 밖으로 빼고 셔플 대상 배열을 재사용하거나,
  셔플을 제자리(in-place)로 하고 매 회 시드만 바꾼다. 결정론이 깨지지 않도록
  **셔플 시드 도메인(`"PORT_GREEDY:" .. distance .. ":" .. restart`)은 그대로 유지**한다.
  이것이 지문·리플레이 호환의 유일한 보증이다.
- 2·3번은 1번 처리 후 재측정하고, 여전히 `warnThresholdMs`를 넘으면 착수한다.
  섣부른 캐싱은 "카탈로그를 런 중에 다시 읽지 않는다"는 이번 변경의 핵심 정책과
  충돌할 수 있으므로 **캐시 도입 시 캐시 키에 `layoutSeed`를 포함**해야 한다.
- 목표: `worstRunMs <= 240`(경고 소멸). 달성 못 하면 **베이스라인 값을 올리지 말고**
  현 수치와 원인을 `Docs/Architecture_Audit_Report.md`에 기록한다
  (`audit_baseline.json` 상향은 §7-R4에서 금지).

---

## 7. 실행 규칙 (필수 준수)

### R1. 커밋 분할

| 커밋 | 범위 | 게이트 조건 |
|---|---|---|
| C-1 | F-1 (픽스처 스텁) | `PROJECT_READY` 로그 확인 |
| C-2 | F-2 (정산 결합 해제) + F-3 (탈출로) | 정산 시나리오 통과 |
| C-3 | F-4 (ELITE 셔플 + PORT 명시) + 알고리즘 v2 + 회귀 픽스처 | 회귀 스크립트 통과 |
| C-4 | F-5 (성능) | 재측정 수치 기록 |

**C-1을 먼저 단독으로 검증한다.** 부팅이 열리지 않으면 이후 검증이 전부 불가능하다.

### R2. 빌드 에러 델타 실측 (프로젝트 규칙)

`any` 파라미터를 구체 타입으로 바꾸는 변경이 포함될 경우, `CLAUDE.md`의
「PROJECT RULE — `any` 파라미터」에 따라 **게이트만으로 판정하지 않고 빌드 에러 델타를
실측**한다.

```
git stash → maker_refresh_workspace → maker_logs(kind="build") Error 수 기록
git stash pop → maker_refresh_workspace → 재측정 → 비교
```

`UserDataSet` 표면만 쓰는 파라미터는 `any`가 정답이므로 부채로 세지 않는다.
`Archive/Architecture_Remaining_Work_Plan_20260728.md` §24를 인용할 때는 **반드시
§24.1까지 읽는다**(§24의 "달성 불가"는 `UserDataSet` 한정 판정이다).

### R3. 런타임 UI 검증은 Navigate 경로로만 (프로젝트 규칙)

F-3의 안내/폐기 UI를 검증할 때 뷰 로직의 `Open()`을 직접 호출하지 않는다.
`_UIScreenStateLogic:Navigate("<ACTION>", "<payloadJson>")`을 쓰고, 진입 직후

```
log("CHK layer=" .. tostring(_UIScreenStateLogic.CurrentLayer)
 .. " screen=" .. tostring(_UIScreenStateLogic.CurrentScreen))
```

로 화면 소유권을 증명한다. `execute_script`의 `ok`는 성공이 아니므로 **모든 호출 뒤
`maker_logs(kind="normal")`을 확인**한다. 스크린샷으로 아이템명·스탯·좌표를 읽었다고
서술하지 않는다.

### R4. 게이트 기준선 상향 금지 — 이번 작업분에 이미 위반이 있다

- `tools/msw/audit_baseline.json`의 `tuningNumberCandidatesExFixture`는 이번 작업분에서
  이미 142 → **143**으로 올라가 있다(측정: stash 시 142, 현재 143).
  증가분 1은 `DungeonExplorationRulesSupportLogic:496`의 지문 시드 상수 `17`이 유력하다.
  `Docs/Hardcode_Tuning_Exceptions.md`가 **"기준선 값을 올리는 커밋은 거부 대상"**으로
  못박고 있으므로, 실행자는 둘 중 하나를 택한다.
  - **(a) 권장** — 해당 상수를 `ExplorationNumericRuleData.csv`로 이관하고 기준선을 142로
    되돌린다. 지문 알고리즘 버전이 v2로 올라가는 C-3에서 함께 처리하면 리플레이
    호환 부담이 없다.
  - (b) `Docs/Hardcode_Tuning_Exceptions.md`에 예외 근거를 명시 등록하고 143을 유지한다
    (지문 시드는 balance 값이 아니라 알고리즘 계수라는 논거). 문서가 예외를
    늘리는 방향이므로 차선이다.
- `methodLineBudgetFailThreshold = 80`을 넘는 신규 메서드를 만들지 않는다. 현재
  `SelectNodeLayoutPorts`가 **55줄**, `BuildSessionNodeLayout`이 **53줄**로 여유가 크지
  않다. F-4/F-5가 이들을 키우면 분리한다.
- 클래스 예산: `DungeonExplorationRulesSupportLogic`은 SUPPORT(650줄/40메서드)에
  현재 **586줄 / 28메서드**. `ExplorationFrozenLayoutSupportLogic`은 340줄/12메서드.
  `TestingFixtureRunnerLogic`은 FIXTURE(900/60)에 **896줄 / 31메서드** — **F-1이 4줄만
  늘려도 초과한다.** 스텁 헬퍼를 별도 메서드로 빼거나 기존 픽스처 빌더를 재사용해
  줄 수를 억제한다. 이 제약을 놓치면 C-1이 게이트에서 막힌다.

### R5. 게이트 실패 목록 동일성 증명

`node tools/msw/audit_release.cjs`의 실패 목록은 §1.3의 미변경 UI 파일 항목들이다.
각 커밋 후 **실패 목록이 커밋 전과 문자열 단위로 동일함**을 확인한다. 새 항목이
생기면 그 커밋의 책임이다.

### R6. 사용하지 않는 신규 표면 처리

`RequestGetManualReplay` RPC와 `LoadManualReplay`는 **소비처가 없다**
(클라이언트/UI 참조 0건 확인). `GameRequestBridgeComponent:69`가
`"ManualReplay"`를 캐시 안전 읽기로 분류해 둔 것이 전부다.

- 이번 작업 범위에서 소비처를 만들지 않는다(요청 범위 밖).
- 대신 `Docs/Architecture_Audit_Report.md`에 **"소비처 미배선 표면"으로 등록**해
  ghost surface가 조용히 자라지 않게 한다. `SkillCatalogLogic`이 30/32 메서드가
  무참조였던 전례(`audit_release.cjs`의 R-6a 주석)가 있다.

### R7. 문서 갱신

- 본 계획서는 집행 완료 후 `Archive/`로 이동하고 파일명에 보관 날짜를 붙인다
  (`Docs/Operations/Release_Runbook.md` 「문서 보관 규칙」 소유).
- 실측 수치는 `Docs/Architecture_Audit_Report.md`로 이관한다.
- `class_roles.csv`는 `ExplorationFrozenLayoutSupportLogic` 등록이 이미 반영되어 있다.
  새 클래스를 만들면 같은 커밋에서 등록한다(`ROLE_UNREGISTERED` 실패 방지).

---

## 8. 검증 계획

### V-1. 부팅 (C-1 직후, 필수 선행)

1. `maker_stop` → `maker_refresh_workspace` → `maker_logs(kind="build")`로 Error 0 확인
2. `maker_play` → `maker_logs(kind="normal")`에서 다음을 확인
   - `DE-TEST DOMAIN_FIXTURE_OK cases=NN failed=0` (기존 73 + F-1 추가분)
   - `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`
   - `DE-PH3 LOAD_FAILED` **부재**
   - `[LEA-3027]` **부재**

### V-2. 레이아웃 무작위성·개수 보존 (C-3)

1. `node tools/msw/exploration_node_layout_regression.cjs` → `failures: []`
2. 런타임: 서로 다른 `runId`로 수동 탐험 2회 시작 후
   `DE-MANUAL DUNGEON_CONFIGURED ... layout=<fingerprint>` 로그의 지문이 **다름**을 확인
3. 같은 `seed` + 같은 `runId`로 재생성 시 지문이 **같음**을 확인(결정론)
4. `roleCounts`가 그래프별 기대값과 일치함을 로그로 확인
   (G13 기준 MONSTER 1 / FARMING 1 / EVENT 3 / PORT 2 / ELITE 1 / BOSS 1 / START 4)
5. PORT 간 최단거리 ≥ `achievedDistance`이고 `fallbackUsed` 값이 기록됨을 확인
6. **ELITE 위치가 세션마다 달라지는지** 확인(F-4의 사용자 요건)

### V-3. 정산·복구 (C-2)

1. 정상 런 완주 → `ClaimManual` 성공 → 보상 지급 확인
2. 리플레이 저장 실패 주입(스토리지 키 충돌 등) → **정산은 성공**하고
   히스토리 항목의 `replayAvailable = false` 확인 + `log_warning` 확인
3. `layoutRecoveryRequired = true` 런 주입 → 탈출로(정산 또는 폐기) 동작 확인
4. `historyMaxEntries = 20` 초과 시 `pendingReplayDeletes`가 쌓이고
   `RequestGetRunHistory` 경로에서 소진되는지 확인

### V-4. 성능 (C-4)

`DE-PERF AUTO_BASELINE_*` 로그에서 `worstRunMs` / `sumMs`를 수정 전후로 기록한다.
목표 `worstRunMs <= 240`. 미달 시 §6.3에 따라 수치와 원인만 기록한다.

---

## 9. 범위 밖 (이번에 하지 않는 것)

| 항목 | 이유 |
|---|---|
| 리플레이 재생 UI / 소비처 배선 | 사용자 요청은 "데이터 구조와 저장"까지. R6으로 등록만 |
| REST 타입 노드 신설 | 사용자가 PORT로 확정 |
| `E_REST` 인카운터 행 제거 | 매니페스트 행 수 변동 + 향후 여지 |
| ELITE 거리 제약 | 요청에 없음. 코어 링 집중 관측 시 보고만 |
| `ManualExplorationUILogic` 등 기존 게이트 실패 4종 | 이번 diff 무관. 별도 작업 |
| `DUNGEON_RUNTIME_REST_*` 키 개명 | 기능 이득 없음. 주석 명시로 대체 권장 |

---

## 10. 추적 지표 요약 (수정 전 기준선)

집행 후 대조하기 위해 **수정 전 실측값**을 고정 기록해 둔다.

| 지표 | 수정 전 값 | 산정 방법 |
|---|---|---|
| 도메인 픽스처 | cases=73 failed=**1** | `maker_logs(kind="normal")` |
| `PROJECT_READY` | **미달성** | 같은 로그 |
| 레이아웃 회귀 | `failures: []` | `node tools/msw/exploration_node_layout_regression.cjs` |
| 자동 탐험 성능 | worstRunMs **881~1114** / sumMs 4837~5339 | `DE-PERF AUTO_BASELINE_WARN` |
| 결정론 | `replayMatch=true` | 같은 로그 |
| 릴리스 게이트 | failures **16건** (전부 미변경 UI 파일) | `node tools/msw/audit_release.cjs` |
| 튜닝 후보 | **143** (기준선 143, stash 시 142) | `node tools/msw/inventory/hardcode_inventory.cjs --summary` |
| 클래스 예산 여지 | `TestingFixtureRunnerLogic` 896/900줄, 31/60메서드 | 직접 계수 |

