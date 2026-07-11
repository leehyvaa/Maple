# 부록 03. M1 Player Bridge RPC 계약

> **기술 구현 최우선 계약:** [부록 18. Technical Design Document](18_Technical_Design_Document.md)
>
> 이 문서는 부록 18의 요청·응답 규칙을 M1 구현 단위로 구체화한다. 다른 기획 문서나 이전 API 목록과 충돌하면 **부록 18을 우선**한다.

## 1. 범위와 최종 결정

M1의 Client와 Server 통신은 MSW mLua의 **Player Bridge Component**로만 처리한다.

- ClientOnly UI는 Player Entity에 붙은 GameRequestBridgeComponent의 **@ExecSpace("Server") Request*** method를 호출한다.
- Bridge는 senderUserId, load gate, rate limit, 멱등성, 소유권, expectedVersion, domain 조건을 검증한다.
- 실제 계산과 상태 변경은 ServerOnly Component 또는 Logic이 수행한다.
- 결과는 대상 사용자의 **@ExecSpace("Client")** method로 보내거나 작은 scalar만 **@TargetUserSync**로 동기화한다.
- UI Entity에 Server, ServerOnly, @Sync method 또는 property를 붙이지 않는다.
- Client가 damage, reward, elapsed time, ProfileCode, NPC 결과를 보내지 않는다.
- M1은 solo Run이다. 현재 Monster 노드의 상대는 ServerOnly NPC 소대 1개이며 실사용자는 0명이다.
- 전투 결과는 ServerOnly 20Hz headless simulation이 확정한다.
- 2D 화면은 확정된 compact replay cue를 재생할 뿐 결과를 다시 계산하지 않는다.
- native live combat, 실제 사용자 경쟁, Instance Room은 M1 이후다.

## 2. 실행 흐름

~~~text
ClientOnly UI Button
  → FeatureUILogic (ClientOnly)
  → Player Entity.GameRequestBridgeComponent.Request* (Server)
  → senderUserId == PlayerComponent.UserId
  → PlayerDBManager.LoadComplete
  → rate limit / clientActionId / expectedVersion / ownership
  → ServerOnly domain Component 또는 Logic
  → cache mutation + dirty/generation
  → targeted ReceiveM1Result (Client)
  → Client cache 갱신
  → LocaleDataSet message key 해석
  → UI 다시 그리기
~~~

Run의 권위 소유자는 Client가 보낸 userId가 아니라 Server가 Player Entity에서 얻은 **PlayerComponent.ProfileCode + server-generated runId** 조합이다. ProfileCode는 Client payload와 log에 넣지 않는다.

## 3. Bridge와 UI 경계

### 3.1 Bridge 위치

GameRequestBridgeComponent는 Player Entity에 붙는다. PlayerEntityAuthorityCheck를 Maker에서 활성화하고 모든 Request method 안에서도 senderUserId를 다시 검증한다.

UI Logic은 @Logic + ClientOnly로 구현한다. UI Logic은 Bridge를 찾은 뒤 Request method만 호출한다.

### 3.2 응답 대상 지정

@ExecSpace("Client") method 선언에는 targetUserId parameter를 쓰지 않는다. Server 호출부의 **마지막 추가 인수**로 PlayerComponent.UserId를 붙인다.

~~~lua
self:ReceiveM1Result(
    "ChooseNode",
    result.Ok,
    result.Code,
    result.MessageKey,
    result.PayloadJson,
    result.CurrentVersion,
    player.UserId)
~~~

ReceiveM1Result 선언은 앞의 6개 인수만 가진다. 마지막 UserId는 MSW가 대상 Client를 지정하기 위해 호출부에서만 사용하는 값이다.

### 3.3 TargetUserSync 범위

M1에서 @TargetUserSync는 LoadComplete, PlayerDataVersion, SquadVersion, ActiveRunVersion, HasUnclaimedResult처럼 작은 scalar에만 쓴다. Characters, Squads, ActiveRun, replay cue 전체를 SyncTable로 복제하지 않는다. 화면 snapshot은 targeted Client 응답의 PayloadJson으로 보낸다.

## 4. 공통 요청 계약

| 필드 | 적용 | 규칙 |
|---|---|---|
| **requestId** | RequestLoad | 응답 correlation용. mutation 멱등 key가 아님 |
| **clientActionId** | 모든 mutation | 재시도해도 같은 action을 식별하는 GUID string |
| **expectedVersion** | Run mutation | 현재 ActiveRun.version과 정확히 같아야 함 |
| **expectedSquadVersion** | RequestSetSquad | 현재 Squads.dataVersion과 정확히 같아야 함 |
| **runId** | Run mutation | Server가 발급한 ID. ProfileCode 소유권 재검증 |
| **ID key** | 모든 요청 | UserDataSet 또는 Server cache allow-list에 존재해야 함 |

- RPC 인수는 string, integer, number, boolean처럼 허용된 타입만 사용한다.
- 가변 구조는 JSON string으로 보내고 Server가 JSONDecode 후 field allow-list와 크기를 검증한다.
- any, function, Entity, Component, localized 문장을 payload에 넣지 않는다.
- UI의 연속 클릭 방지는 Server 멱등 검증을 대체하지 않는다.

## 5. 공통 응답 계약

| 필드 | 타입 | 설명 |
|---|---|---|
| **operation** | string | Load, SetSquad, StartRun, ChooseNode, ClaimResult |
| **ok** | boolean | 성공 여부 |
| **code** | string | 기계 판독 결과 code |
| **messageKey** | string | Client LocaleDataSet key |
| **payloadJson** | string | 대상 사용자에게만 보내는 compact snapshot 또는 delta |
| **currentVersion** | integer | 관련 Player, Squad 또는 Run의 최신 version |

- Server는 localized 문장을 만들지 않는다.
- Client는 messageKey를 _LocalizationService로 해석한다.
- 실패 응답도 가능한 경우 currentVersion과 최신 compact snapshot을 포함한다.
- payloadJson에는 ProfileCode, seed, 미발견 node, NPC 의사결정 내부 점수를 포함하지 않는다.

## 6. Server 검증 순서

모든 mutation Request는 아래 순서를 지킨다. 실패한 단계가 있으면 뒤 단계를 실행하지 않는다.

1. senderUserId가 PlayerComponent.UserId와 같은지 확인한다.
2. PlayerDBManager.LoadComplete가 true인지 확인한다.
3. Request별 RateLimitService 제한을 확인한다.
4. clientActionId 형식과 재사용 여부를 확인한다.
5. JSON과 ID 형식, 길이, allow-list를 검증한다.
6. characterId, squadId, runId가 현재 ProfileCode 소유인지 확인한다.
7. expectedSquadVersion 또는 expectedVersion을 비교한다.
8. 현재 state에서 command가 허용되는지 확인한다.
9. gold 비용, 캐릭터 lock, 3인 소대 조건을 검증한다.
10. ServerOnly domain mutation을 실행한다.
11. 변경 domain의 dirty와 SaveGeneration을 증가시킨다.
12. clientActionId와 결과를 bounded ring에 기록한다.
13. 대상 Client에게 결과를 반환한다.

Client가 보낸 userId, ProfileCode, damage, reward, price, random seed, complete time은 검증에 사용하지 않는다.

## 7. 멱등성과 stale 처리

### 7.1 clientActionId

- mutation마다 새 clientActionId를 사용한다.
- 같은 clientActionId와 같은 operation fingerprint가 다시 오면 이전 결과를 반환하고 mutation을 다시 실행하지 않는다.
- 같은 clientActionId를 다른 operation 또는 주요 인수에 재사용하면 **ACTION_ID_REUSED**로 거절한다.
- 최근 action 결과는 ActiveRun.recentActionIds 또는 Resources.appliedOperationIds의 bounded ring에 보관한다.
- 보상 claim은 ring 만료와 무관한 operationId marker로도 보호한다.

### 7.2 expectedVersion

- RequestSetSquad는 expectedSquadVersion을 검사한다.
- RequestChooseNode와 RequestClaimResult는 expectedVersion을 검사한다.
- version이 다르면 state, resource, replay cue를 전혀 변경하지 않는다.
- 실패 응답은 SQUAD_VERSION_STALE 또는 RUN_VERSION_STALE와 최신 version을 반환한다.
- 성공 mutation은 모든 ServerOnly 파생 처리 후 최종 version을 반환한다.

## 8. M1 RPC 5개

M1 구현 대상은 아래 다섯 개뿐이다.

| RPC | mutation | 필수 검증 | 성공 payload |
|---|---:|---|---|
| **RequestLoad** | 아니오 | sender, load gate, rate limit | M1 5-key compact snapshot |
| **RequestSetSquad** | 예 | 3명, 소유권, lock, expectedSquadVersion, clientActionId | squad와 squadVersion |
| **RequestStartRun** | 예 | active Run 없음, 3인 squad, dungeon allow-list, clientActionId | Server runId, version, 시작 node, NPC_ONLY 정책 |
| **RequestChooseNode** | 예 | ProfileCode+runId, state, edge, cost, expectedVersion, clientActionId | stop state, version, delta, replay cue |
| **RequestClaimResult** | 예 | ProfileCode+runId, FINISHED_UNCLAIMED, expectedVersion, clientActionId | 적용 보상, 변경 캐릭터, resource, CLAIMED version |

### 8.1 mLua signature

~~~lua
@ExecSpace("Server")
method void RequestLoad(string requestId)

@ExecSpace("Server")
method void RequestSetSquad(
    string squadId,
    string memberCharacterIdsJson,
    string directiveKey,
    integer expectedSquadVersion,
    string clientActionId)

@ExecSpace("Server")
method void RequestStartRun(
    string squadId,
    string dungeonId,
    string clientActionId)

@ExecSpace("Server")
method void RequestChooseNode(
    string runId,
    string targetNodeId,
    integer expectedVersion,
    string clientActionId)

@ExecSpace("Server")
method void RequestClaimResult(
    string runId,
    integer expectedVersion,
    string clientActionId)

@ExecSpace("Client")
method void ReceiveM1Result(
    string operation,
    boolean ok,
    string code,
    string messageKey,
    string payloadJson,
    integer currentVersion)
~~~

각 실제 method body의 첫 줄에는 method 역할을 설명하는 주석을 둔다.

## 9. RPC별 상세

### 9.1 RequestLoad

RequestLoad는 PlayerDBManager가 login 시 읽은 메모리 cache를 Client에 전달한다. 호출할 때마다 DataStorage를 다시 읽지 않는다.

- LoadComplete=false면 LOAD_NOT_READY다.
- 서버 전용 ownerProfileCode, rng state, 미발견 node를 payload에서 제거한다.
- 같은 requestId 재호출은 현재 cache snapshot을 다시 반환할 수 있다.

### 9.2 RequestSetSquad

- memberCharacterIdsJson은 정확히 3개의 서로 다른 string ID 배열이어야 한다.
- 모두 현재 ProfileCode의 Characters에 있어야 한다.
- 치료 중, Run 잠금, 사용 불가 상태를 거절한다.
- directiveKey는 UserDataSet allow-list에 있어야 한다.
- expectedSquadVersion이 다르면 변경하지 않는다.
- 성공하면 Squads.dataVersion과 SaveGeneration을 증가시키고 dirty 처리한다.

### 9.3 RequestStartRun

- M1은 동시에 하나의 ActiveRun만 허용한다.
- squadId는 현재 ProfileCode 소유이고 정확히 3명이 편성되어야 한다.
- dungeonId는 M1 UserDataSet allow-list에 있어야 한다.
- runId, random seed, NPC snapshot은 Server가 생성한다.
- Run 시작 payload는 realUserCount=0인 NPC_ONLY 정책을 고정한다.
- ActiveRun state는 ACTIVE_WAITING_INPUT, version은 1로 시작한다.
- Run 시작은 event-driven checkpoint save 대상이다.

### 9.4 RequestChooseNode

- ownerProfileCode와 runId를 함께 확인한다.
- state가 ACTIVE_WAITING_INPUT이어야 한다.
- targetNodeId가 현재 node의 공개된 연결 edge여야 한다.
- expectedVersion이 현재 version과 같아야 한다.
- target이 Monster 노드라면 Server는 해당 노드의 NPC 소대 1개를 만들고 전투를 20Hz logical step으로 계산한다.
- 계산은 PLAYER_ACTION_READY, PLAYER_CHOICE_REQUIRED, RUN_FINISHED, SERVER_STEP_LIMIT 중 하나에서 멈춘다.
- Client는 frame 또는 tick RPC를 보내지 않는다.
- 응답에는 공개 가능한 state delta와 compact replay cue만 포함한다.

### 9.5 RequestClaimResult

- state가 FINISHED_UNCLAIMED여야 한다.
- pendingResult가 Server에서 확정되어 있어야 한다.
- expectedVersion이 현재 version과 같아야 한다.
- claim operationId가 이미 적용됐으면 기존 결과를 반환한다.
- 중단돼도 pending claim step부터 재개할 수 있어야 한다.
- 성공 후 state는 CLAIMED이며 같은 runId로 다시 지급하지 않는다.

## 10. Run 상태와 권위

~~~text
NO_RUN
  → ACTIVE_WAITING_INPUT
  → RESOLVING
  → ACTIVE_WAITING_INPUT
  → FINISHED_UNCLAIMED
  → CLAIMING
  → CLAIMED
~~~

- RESOLVING 중 command는 RUN_BUSY다.
- FINISHED_UNCLAIMED에서 ChooseNode를 허용하지 않는다.
- CLAIMED는 terminal이다.
- world instance 종료 후 ActiveRun payload로 복구한다.
- M1 Run은 Player Entity 또는 ProfileCode로 분리된 Server cache가 소유한다.
- 공유 map01의 map-root Component에 플레이어별 Run state를 두지 않는다.

## 11. Headless simulation과 replay

- simulation step은 20Hz, stepMs=50의 논리 시간이다.
- RequestChooseNode 하나가 제한된 MaxStepsPerCommand 안에서 여러 step을 진행할 수 있다.
- 같은 snapshot, command, simRuleVersion, PRNG state, stable sort이면 pure core 결과가 같아야 한다.
- native physics, animation frame, Client FPS는 권위 결과에 포함하지 않는다.
- Server는 combat.started, action.selected, damage.applied, combat.ended 같은 compact cue를 만든다.
- Client ReplayDirectorLogic은 cue를 시각화할 뿐 HP, 승패, 보상을 다시 계산하지 않는다.
- full per-tick 위치 log는 M1 저장 대상이 아니다.

## 12. 오류 code

| code | 의미 | 상태 변경 |
|---|---|---:|
| **OK** | 성공 | 요청에 따름 |
| **AUTH_INVALID** | sender와 Player Entity 불일치 | 없음 |
| **LOAD_NOT_READY** | Player cache 미완료 | 없음 |
| **RATE_LIMITED** | 호출 제한 초과 | 없음 |
| **INVALID_PAYLOAD** | JSON, ID, 길이, allow-list 오류 | 없음 |
| **NOT_OWNER** | character, squad, run 소유권 불일치 | 없음 |
| **ACTION_DUPLICATE** | 동일 action의 기존 결과 반환 | 없음 |
| **ACTION_ID_REUSED** | action ID를 다른 요청에 재사용 | 없음 |
| **SQUAD_VERSION_STALE** | squad version 불일치 | 없음 |
| **RUN_VERSION_STALE** | Run version 불일치 | 없음 |
| **RUN_STATE_INVALID** | 현재 state에서 허용되지 않음 | 없음 |
| **RUN_BUSY** | Server simulation 진행 중 | 없음 |
| **RUN_NOT_FOUND** | 소유한 ActiveRun 없음 | 없음 |
| **RESULT_NOT_READY** | claim 가능한 결과 없음 | 없음 |
| **STORAGE_UNAVAILABLE** | load 또는 checkpoint 저장 실패 | 없음 또는 복구 대기 |
| **INTERNAL_ERROR** | invariant 또는 예상 밖 오류 | 없음 |

각 code에 대응하는 LocaleDataSet key를 준비한다. Server log에는 code와 request correlation만 남기고 localized 문장과 private payload를 남기지 않는다.

## 13. Bridge skeleton

~~~lua
@Component
script GameRequestBridgeComponent extends Component

    @TargetUserSync property boolean LoadComplete = false
    @TargetUserSync property integer ActiveRunVersion = 0

    @ExecSpace("Server")
    method void RequestChooseNode(
        string runId,
        string targetNodeId,
        integer expectedVersion,
        string clientActionId)
        -- Validates the owning player and advances one authoritative M1 node command.
        local userId = senderUserId
        local player = self.Entity.PlayerComponent
        if player == nil or player.UserId ~= userId then
            self:ReceiveM1Result(
                "ChooseNode",
                false,
                "AUTH_INVALID",
                "error.auth_invalid",
                "",
                0,
                userId)
            return
        end

        local result = _DungeonRunServiceLogic:ChooseNode(
            player.ProfileCode,
            runId,
            targetNodeId,
            expectedVersion,
            clientActionId)

        self:ReceiveM1Result(
            "ChooseNode",
            result.Ok,
            result.Code,
            result.MessageKey,
            result.PayloadJson,
            result.CurrentVersion,
            userId)
    end

    @ExecSpace("Client")
    method void ReceiveM1Result(
        string operation,
        boolean ok,
        string code,
        string messageKey,
        string payloadJson,
        integer currentVersion)
        -- Applies a targeted Server result to the local Client cache and UI.
        _DungeonUILogic:ApplyM1Result(
            operation,
            ok,
            code,
            messageKey,
            payloadJson,
            currentVersion)
    end
end
~~~

이 skeleton은 방향과 targeting 계약만 보여 준다. 실제 구현 turn에는 NativeScripts와 MSW 문서를 다시 확인하고 Request method마다 rate limit과 입력 길이 제한을 넣는다.

## 14. M1 제외 범위

다음 기능은 M1 5개 RPC가 Maker에서 검증되기 전까지 만들지 않는다.

- 스카우트, 치료, 승급, 교관
- 장비, 스킬, 각인, 분해
- 자동 파견 deadline, 가속, 취소
- 실제 사용자 경쟁 또는 협동 Room
- 연맹, 랭킹, 우편, 상점
- native live combat 입력
- full replay 다운로드

후속 RPC도 Request Server method + ServerOnly domain + targeted Client response 규칙을 따른다.

## 15. M1 검증 기준

- RequestLoad가 DataStorage를 재조회하지 않고 cache snapshot을 반환한다.
- 다른 Client가 Player Entity Request method를 호출하면 AUTH_INVALID다.
- LoadComplete=false에서 모든 mutation이 LOAD_NOT_READY다.
- 같은 RequestSetSquad clientActionId 재요청은 version과 결과가 한 번만 변한다.
- stale expectedSquadVersion은 squad를 바꾸지 않는다.
- RequestStartRun은 Server runId와 realUserCount=0인 NPC_ONLY 정책을 만든다.
- Monster 노드 진입은 서버 NPC 소대 1개만 생성한다.
- 다른 ProfileCode의 runId는 NOT_OWNER다.
- stale RequestChooseNode는 node, supply, version, replay cue를 바꾸지 않는다.
- 한 ChooseNode 요청이 Server stop reason까지 진행하고 frame RPC를 요구하지 않는다.
- replay 재생 속도 변경이 Server 결과를 바꾸지 않는다.
- RequestClaimResult 중복 요청은 보상을 한 번만 적용한다.
- Server 응답은 호출부 마지막 UserId로 대상 Client 하나에게만 전달된다.
- refresh → build error 0 → play → positive runtime logs → stop 순서를 통과한다.
