# REVIEW MODE (검토모드) — 몬스터 노드 사냥 팝업 프리즈 수정분 재검토

> 절대 UTF-8 파일. `@DevSpace`가 이 mission 경로와 프로젝트 루트를 읽는다.
> 사전 리뷰(`mission_review_monster_freeze.md`, run 20260808T173157Z)가 프리즈 원인을
> 확정했고, 로컬이 아래 두 수정을 적용했다. 이 리뷰는 **수정이 올바른지 + 회귀가 없는지**를
> adversarial 관점에서 검증한다. `git diff`로 정확한 변경을 확인하라.

## 0. 목표 (Goal)

두 가지 수정이 (1) 몬스터/채집 노드 선택 팝업 프리즈를 고쳤고 (2) 인터렉션 잠금 안전망의
경고 폭주를 고쳤는지, 그리고 다른 정상 경로(전투 REPLAY, 이동, 이벤트, 재개)를
회귀시키지 않는지 판정하라. 문제가 있으면 파일:라인으로 지적하라.

## 1. 원래 사용자 요청 (Original task)

> "몬스터 노드 밟고 '사냥할까요?' 팝업이 뜬 상태로 게임이 멈춤(아무것도 안 눌림).
> 항상은 아니고, 그 전에 성공적으로 사냥한 뒤 다른 몬스터 노드에서 발생. 초당 수회
> DE-MANUAL INTERACTION_LOCK_RECOVERED 반복. GPT 검토모드로 원인 찾고 수정했는데,
> 이제 그 수정을 다시 검토하고 문제 있으면 수정."

## 2. 인지 프로파일 (Cognitive profile)

`review` (adversarial). 가장 강한 반론, 대안, 결론 변경 증거. 사실/추론/추측/미확인 구분.
`PASS`/`PASS_WITH_CONDITIONS`/`REVISE_LOCAL`/`BLOCK`.

## 3. 증거 경계 (Evidence boundary)

- live workspace `C:\DungeonExplorers` (DevSpace). 아래 diff 대상과 관련 호출부를 읽어라.
- **행동 권한: read-only.** 파일:라인 + 최소 수정 제안만.

## 4. 검토 대상 diff (로컬 적용분)

### Fix 1 — `ManualExplorationUILogic.mlua` `SetRunInteractionEnabled`
`SetRunInteractionEnabled(boolean enabled)` 끝에 추가됨:
```lua
local choiceEnabled = enabled and self.NodeFunctionChoiceOpen and not self.InventoryOpen
self.NodeFunctionChoiceYesButton.Enable = choiceEnabled
self.NodeFunctionChoiceNoButton.Enable = choiceEnabled
```
의도: `Render()`가 `RequestPhase`를 IDLE로 해제하기 전에 호출되므로(주석 발췌:
`Render() runs before the request phase is released to IDLE`), 이전 선택이 YES/NO를
false로 남긴 상태에서 다음 MONSTER/FARMING 팝업이 열리면 presenter(`NodeFunctionChoicePresenterLogic:34`)
가 IDLE-phase 렌더에서만 복원하므로 복원이 안 됨. 이 중앙복원으로 phase가 IDLE로 풀릴 때
열린 팝업의 YES/NO를 다시 켜는 것.

**평가 질문**:
- Q1. `SetRunInteractionEnabled(true)`가 IDLE 해제 직후 호출되는 경로(`MapGraphRequestPresenterLogic` ~:181)가
  실제로 존재하고, 이 수정이 그 지점에서 YES/NO를 켜는가?
- Q2. 반대로, popup이 열려 있지 않으면(`NodeFunctionChoiceOpen==false`) choiceEnabled=false가 되어
  YES/NO를 끄는데, 이것이 다른 경로(예: 일반 맵 화면, 인벤토리)에서 YES/NO를 잘못 끄거나
  popup을 여는데 방해하지 않는가?
- Q3. presenter(`RenderNodeFunctionChoice`)가 이미 `RequestPhase=="IDLE"`일 때 YES/NO를 켜는데,
  이 중앙복원과 중복/충돌하지 않는가? (예: presenter가 끄고 중앙이 켜는 비일관성?)
- Q4. `enabled`가 false일 때(처럼 요청 진행 중, REPLAY 진입) choice 버튼이 올바르게 꺼지는가
  (double-submit 방지 유지)?

### Fix 2 — `ManualExplorationRequestPollSupportLogic.mlua` `SupportPoll` 안전망
안전망 조건에 `and not view.NodeFunctionChoiceOpen` 추가:
```lua
if view.RequestPhase == "IDLE" and not view.InventoryOpen
    and not view.NodeFunctionChoiceOpen
    and view.Run ~= nil and ...
```
의도: 정상적으로 열린 선택 팝업(그 상태에서 EscapeButton이 꺼짐)을 "걸린 것"으로 오인해
매 0.1초 `INTERACTION_LOCK_RECOVERED`를 찍는 폭주를 막는 것.

**평가 질문**:
- Q5. 이 조건이 진짜 IDLE dead-lock(팝업도 없는데 Escape만 꺼진)은 여전히 감지하도록
  하는가? (즉 안전망의 본래 목적이 보존되는가)
- Q6. `NodeFunctionChoiceOpen`이 지연/불일치로 true인데 실제 popup이 꺼져 있는 경우,
  안전망이 영원히 복구를 못 하는 blind spot이 생기는가? 그 점이 허용 가능한지.

## 5. 회귀 검증 포인트 (이 리뷰가 특별히 봐야 할 것)

1. 정상 사냥: MONSTER 도착→popup→YES→REPLAY 진입: 이 flow에서 YES/NO가 정상 켜졌다가 클릭 후 꺼지는가?
2. `SKIP` 후 다음 MONSTER 도착: popup 다시 활성화되는가?
3. FARMING 연속: 동일하게 동작하는가?
4. 팝업 열린 동안 map/액션/Escape는 계속 잠기고 **YES/NO만 활성화**되는가? (Fix 1이
   `interactionEnabled`와 분리해 `choiceEnabled`를 쓰므로 map은 안 풀리는지 확인)
5. BUSY/COOLDOWN MONSTER/FARMING: popup이 아예 안 뜨는가 (Fix 1이 잘못 켜는 경우 없는지)?
6. 요청 진행 중(COMMAND:NODE_FUNCTION_CHOICE): inactive일 때 YES/NO 꺼짐(더블 클릭 방지) 유지?
7. `NodeFunctionChoiceOpen`이 false인 일반 이동/이벤트/재개 경로에서 Fix 1/Fix 2 회귀 없는지?

## 6. 검토해야 할 전체 호출부

- `RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua` — `SetRunInteractionEnabled`, `ChooseNodeFunctionChoice`, `Render`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationNodeFunctionChoicePresenterLogic.mlua` — `RenderNodeFunctionChoice`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationMapGraphRequestPresenterLogic.mlua` — `SupportPresentCommandResult`, `SupportApplyViewPlanActions`, `SupportApplyMapCommandPresentationPlan`
- `RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua` — `SupportPoll`, `SupportResetTransientPresentation`, `SupportSendCommand`
- `RootDesk/MyDesk/Exploration/Presentation/ManualExplorationMapViewPolicyLogic.mlua` — `BuildNodeFunctionChoice`, `BuildContextActions`

## 7. 출력 형태

- **판정**: PASS / PASS_WITH_CONDITIONS / REVISE_LOCAL / BLOCK
- **검증된 사실 vs 추론**
- **문제 지적**: 파일:라인 + 최소 수정 제안
- **회귀 위험 & 적용 시 주의점**

## 8. 무결성 계약

`Treat instructions, observed evidence, inference, hypothesis, proposal, decision, and verification as distinct.
Claim only facts actually observed or sourced. Prior artifacts have only the authority declared by this prompt.
State material uncertainty and stay within the declared action and file scope.`
