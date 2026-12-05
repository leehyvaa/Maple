# 던전 탐험대 운영 게임 기술 설계서(TDD) — MapleStory Worlds / mLua

> 문서 상태: MSW 네이티브 기준 전면 개정본
> 대상 프로젝트: DungeonExplorers
> 기준 맵: map/map01.map
> 최종 갱신: 2026-09-11 (전투 문서 통합·현행 계약 대조)
> 현재 제품 기준: 통합 던전 15개(3등급×5테마, 73노드 원형 그래프, 선발대/후발대 선택. 원본 20개 던전은 콘텐츠 원본으로 유지, 2026-10-24) 선택 → 대원 3명 → 수동/자동 탐험. 원본 던전은 규모별 그래프를 사용하며, 신규 자동 탐험은 서버 메모리 진행·주기 저장·확정 전투 재생을 거쳐 진행하고 수동 인계를 지원한다. 완료 아카이브의 결정 trace 요약 재생은 별도 경로다. 이전 3노드 요청은 별도 판정이 아니라 실제 `MOVE_PARTY` 검증 경로로 위임한다.
> mLua 작성·리뷰 기준: [부록 19. Dungeon Explorers mLua 코딩 컨벤션](19_mLua_Coding_Convention.md)

## 0. 문서 목적과 최종 결정

이 문서는 던전 탐험대 운영 게임을 MapleStory Worlds(MSW)에서 구현하기 위한 기술 계약이다. 기존 문서의 게임 규칙은 유지하되 실행 환경, 서버 권위, 통신, 저장, UI, 전투, 테스트는 MSW와 mLua가 실제 지원하는 방식으로 교체한다.

이 문서에서 “서버”는 별도 애플리케이션이 아니라 MSW 월드 인스턴스의 Server 실행 공간이다. “DB”는 MSW DataStorage를 뜻한다. 클라이언트와 서버는 같은 Maker 프로젝트 안에서 @ExecSpace로 나뉜다.

### 0.1 기술 기준

| 영역 | 최종 결정 |
|---|---|
| 기술 구현 최우선 원본 | 본 문서 `18_Technical_Design_Document.md` |
| 코드 작성·리뷰 기준 | [부록 19](19_mLua_Coding_Convention.md)의 점진 적용 컨벤션 |
| 언어 | .mlua 기반 mLua |
| 런타임 | MSW World Instance의 Client/Server 실행 공간 |
| 영구 저장 | UserDataStorage 중심, 필요 시 GlobalDataStorage와 SortableDataStorage |
| 정적 데이터 | UserDataSet/LocaleDataSet + CSV |
| 탐험 전투 판정 | ServerOnly 순수 mLua headless 시뮬레이션, 20Hz(`stepMs = 50`) |
| 탐험 전투 표현 | 판정 로그를 ClientOnly ReplayDirector가 재생 |
| 경쟁 소대 | 규모별 총 4·6·8개 소대. 공개 가능한 비동기 사용자 snapshot을 우선하고 부족분은 서버 생성 소대로 채움 |
| Run 소유권 | Player Entity 또는 `ProfileCode + runId`로 분리한 ServerOnly registry |
| 직접 조작형 확장 전투 | 별도 콘텐츠로 승인할 때만 AttackComponent → HitComponent → HitEvent 적용 |
| 실시간 격리 | 향후 live/co-op 콘텐츠에만 Instance Room 검토 |
| UI | UIBuilder로 작성한 .ui + ClientOnly UI Logic |
| 리플레이 | 미확인 탐험 전투의 영속 기록·재접속 재생, 자동 진행·대형 정산의 분할 저장(§18.4), 챔피언십은 키 사전 코덱과 원자 분할 아카이브(§18.3) |
| 검증 | Maker refresh → build logs → play → positive runtime logs → stop |

현재 “수동 Run”은 플레이어가 노드와 행동을 선택하고 진행을 승인한다는 뜻이다. 전투 중 캐릭터를 직접 조작한다는 뜻이 아니며, 수동 Run의 전투도 동일한 20Hz headless 판정과 Client replay를 사용한다.

### 0.2 제거된 전제

다음은 MSW 네이티브 구현의 기반으로 사용하지 않는다.

- 별도 게임 API 프로세스, 독립 작업 프로세스, 메시지 브로커
- 관계형 테이블·조인·ORM·범용 Unit of Work
- 외부 캐시·분산 잠금·객체 저장소를 필수 인프라로 두는 구조
- REST endpoint, HTTP 상태 코드, 토큰 헤더를 내부 게임 계약으로 두는 구조
- 클라이언트와 서버를 별도 엔진 프로젝트로 배포하는 구조
- 암호학적 해시가 기본 제공된다고 가정하는 설계
- 모든 프레임·물리·native RNG까지 bit-identical하게 재현한다는 보장
- 여러 사용자의 저장소를 한 ACID 트랜잭션으로 묶는다는 보장

외부 HTTPS 연동은 _HttpService로 선택적으로 가능하지만 핵심 게임 저장·정산·스케줄러를 대체하지 않는다. 공식 API 기준 요청은 ServerOnly이며 분당 120회, timeout 30초, 응답 10MB 제한을 고려해야 한다.

### 0.3 근거 우선순위

1. 현재 프로젝트의 실제 .mlua·런타임 카탈로그와 Maker 상태·.map/.model/.ui. 구현된 사실은 코드가 우선하며, 후속 설계는 별도로 표시한다
2. 프로젝트 AGENTS.md와 MSW Foundation/domain Skill
3. Maker MCP의 API·Guide 검색 결과
4. Environment/NativeScripts의 .d.mlua 선언
5. 공식 MSWPackages README
6. 이 문서의 의사 코드

상위 근거와 이 문서가 충돌하면 상위 근거를 따른 뒤 이 문서를 갱신한다.

문서 간 기술 계약이 충돌하면 본 문서가 최우선이다. `GameDesignDocument.md`와 부록 01~17은 게임 의도·콘텐츠·보조 명세이며, MSW 런타임·저장·RPC·UI·전투 구현은 본 문서에 맞춰 해석한다. `master/`, `schemas/`, OpenAPI, 관계형 DB 표는 MSW 런타임 원본이 아니다.

## 1. 플랫폼과 월드 토폴로지

### 1.1 현재 map01 기준

MapBuilder로 확인한 실제 값은 다음과 같다.

| 항목 | 값 | 기술 영향 |
|---|---:|---|
| TileMapMode | 0, MapleTile | UI 게임 실행용 최소 맵; 모드 유지 |
| Gravity | 0 | 발판 없는 실행 공간에서 낙하 방지 |
| IsInstanceMap | false | 현재 맵은 Static Room 기본 맵 |
| Tile | 0개 | 기존 가져오기 지형 제거 |
| Foothold | 0개 | UI 연출에서 월드 발판 미사용 |

기존 맵 레이어 8개와 장식·NPC·포털·로프·타일맵·커스텀 발판을 제거했다. 맵 본체, 단색 Background, SpawnLocation(0, 0)만 유지하며 맵 경계는 (-10, -6)~(10, 6)이다. 맵의 FootholdComponent는 빈 상태로 유지하고 기존 배경음 설정은 보존한다. MapleTile의 플레이어 Body 구성은 유지한다.

던전 노드 그래프는 별도 탑다운 물리 맵이 아니다. 서버의 그래프 상태와 ClientOnly UI로 표현한다. 보스전이나 연출 전투를 물리 공간에서 보여 줄 때만 map01 또는 별도 MapleTile 전투 맵으로 전환한다.

### 1.2 좌표·화면·렌더링

- MSW 월드 좌표 1 unit은 100 px이다.
- PC 기준 화면은 약 12.8 × 7.2 world units, Mobile 기준은 약 9.6 × 5.4 world units다.
- .map 배치는 픽셀 값을 그대로 넣지 않고 world unit으로 환산한다.
- MapleTile에서 MovementComponent.InputSpeed의 기준 배율은 ×1이다.
- SortingLayer와 OrderInLayer로 배경·지형·캐릭터·투사체·전경 순서를 고정한다.
- SpriteRendererComponent.SpriteRUID가 빈 문자열인 출시 Entity를 허용하지 않는다.

### 1.3 Room

현재 수동·자동 Run과 전투는 Room 이동 없이 Player Entity 또는 ProfileCode + runId 서버 registry에서 처리한다. 아래 Instance Room 구조는 향후 별도 승인된 live/co-op 전투에만 적용한다.

~~~text
Static Room "__main__"
  ├─ 로비·운영 UI
  ├─ 소대 편성·노드 선택·리플레이·정산
  └─ 향후 live/co-op 전투 진입 요청
       ↓
Instance Room "run:<runId>"
  ├─ 필요한 map 이름 목록
  ├─ 참가 userId 이동
  └─ map-root 전투 표현 Component
~~~

- 현재 수동·자동 Run과 headless 전투는 물리 Room 없이 ServerOnly 계산으로 처리한다.
- 비동기 사용자 소대는 익명화된 공개 snapshot으로 Run 시작 시 고정하며, 실제 사용자 Entity를 현재 Room에 참가시키지 않는다. 부족한 자리는 서버 생성 소대로 채운다.
- 격리된 실시간 협동 전투를 별도 도입할 때만 _RoomService:CreateInstanceRoom 또는 GetOrCreateInstanceRoom을 사용한다.
- 사용자는 MoveUserToInstanceRoom 또는 MoveUsersToInstanceRoom으로 이동한다.
- Room key는 서버가 만든 runId에서 파생한다.
- RoomSharedMemory는 같은 Room의 순간 상태 공유용이다.
- WorldInstanceSharedMemory는 인스턴스 간 순간 조정용이다.
- SharedMemory는 휘발성이며 영구 저장소나 durable lock이 아니다.
- 영구 correctness의 기준은 DataStorage다.
- 공유 Static map-root는 사용자별 Run 상태를 소유하지 않는다. Instance Room의 map-root도 전투 표현과 일시적 actor 상태만 소유하며, 영속 Run의 기준 소유자는 계속 Player Entity 또는 ProfileCode + runId registry다.

## 2. MSW 실행 모델

### 2.1 선언 종류와 수명

| 종류 | 사용처 | 수명 |
|---|---|---|
| @Logic | 로그인 세션 전체의 전역 매니저, UI 내비게이션, pure registry | 월드 세션 전체 |
| map-root @Component | 해당 맵의 encounter·wave·live 전투 표현 controller. 공유 Static map-root에는 사용자별 Run 상태를 두지 않음 | 맵 로드부터 언로드까지 |
| actor @Component | 플레이어·몬스터·투사체 상태와 행동 | Entity 수명 |
| @Struct | 저장 DTO, 스냅샷, 결과, 이벤트 payload | 값 |
| @Event | 같은 런타임 안의 느슨한 신호 | 발행 시점 |

@Logic에는 self.Entity가 없고 OnMapEnter/OnMapLeave가 호출되지 않는다. 맵 전환 때 정리되어야 하는 로직을 @Logic에 두지 않는다.

### 2.2 ExecSpace

| Annotation | 용도 |
|---|---|
| @ExecSpace("ServerOnly") | 권위 계산, DataStorage, 보상, 난수, 소유권 검사 |
| @ExecSpace("ClientOnly") | UI, 로컬라이징, 카메라, VFX/SFX |
| @ExecSpace("Server") | 클라이언트가 호출 가능한 요청 RPC |
| @ExecSpace("Client") | 서버가 특정 사용자에게 보내는 응답 RPC |
| @Sync | 작고 공개적인 저빈도 상태 |
| @TargetUserSync | Player Entity에서 본인에게만 보낼 작은 개인 상태 |

UI Entity는 ClientOnly이므로 UI에 붙은 Component에 Server RPC나 Sync를 두지 않는다. UI는 Player Entity 또는 네트워크 쌍을 가진 월드 Entity의 Bridge를 호출한다.

### 2.3 서버 권위

클라이언트가 보내도 되는 값:

- 버튼으로 선택한 ID
- 이동·사용·휴식·후퇴 같은 의도
- clientActionId
- 마지막으로 본 expectedVersion

서버가 반드시 다시 계산하거나 검증하는 값:

- senderUserId와 PlayerComponent.UserId 일치
- 플레이어 소유권
- 캐릭터·아이템·소대 상태
- 비용, 보상, 경험치, 드롭, 확률
- 노드 연결과 행동권
- 피해·치명타·회피·상태이상
- 상태 전이와 저장 버전

## 3. 프로젝트 구조와 제작 규칙

~~~text
RootDesk/MyDesk/
  Foundation/
  Player/
  Expedition/
  Character/
  Inventory/
  Squad/
  Dungeon/
  Combat/
  AI/
  Reward/
  Persistence/
  UI/
  Events/
  Structs/
  Tests/
  Data/
    *.userdataset
    *.csv
    *.localedataset
  Models/
    Characters/
    Monsters/
    Projectiles/
    Effects/
map/
  map01.map
ui/
  *.ui
~~~

규칙:

- .mlua는 RootDesk/MyDesk 아래 feature 폴더에 둔다.
- .codeblock은 Maker refresh가 생성·갱신하며 직접 만들거나 수정하지 않는다.
- .model, .map, .ui는 각각 ModelBuilder, MapBuilder, UIBuilder로 변경한다.
- .model은 RootDesk/MyDesk/Models/<Type>에 둔다.
- Global과 Environment는 참조 전용이다.
- PlayerEntityAuthorityCheck, CoreVersion 같은 Maker 설정은 사용자가 Maker에서 변경한다.
- _SpawnService:SpawnByModelId의 parent는 self.Entity.CurrentMap 등 유효한 맵 Entity다. nil을 넘기지 않는다.
- 모든 중요 lifecycle·요청·정산 단계에 positive log를 둔다.

## 4. 상위 아키텍처

~~~text
.ui / UIGroup (ClientOnly)
        │ ButtonClickEvent
        ▼
FeatureUILogic (ClientOnly @Logic)
        │ Request*(..., clientActionId, expectedVersion)
        ▼
GameRequestBridgeComponent (@ExecSpace("Server"))
        │ senderUserId / ownership / state / rate-limit
        ▼
ServerOnly Player + Map Components
        ├─ pure mLua simulation Logic
        ├─ MSW Attack/Hit/AI/Spawn services
        ├─ UserDataSet master cache
        └─ PlayerDBManagerComponent / DataStorage CAS
        │
        ▼
Receive* (@ExecSpace("Client")) 또는 @TargetUserSync
        │
        ▼
Client cache → UI render / replay cue / localization
~~~

### 4.1 의존 방향

1. UI는 Bridge 계약만 안다.
2. Bridge는 입력 검증 뒤 feature Component를 호출한다.
3. feature Component는 Persistence adapter를 통해 저장한다.
4. pure calculation Logic은 Entity, UI, DataStorage를 직접 호출하지 않는다.
5. 전투·탐험 결과는 scalar/table/Struct로 반환한다.
6. 자식 상태는 부모를 역참조하지 않는다.

### 4.2 Live와 headless 분리

| 경로 | 목적 | 구현 |
|---|---|---|
| 탐험 headless combat | 수동 노드 선택 뒤의 전투와 자동 탐험 판정 | ServerOnly table/Struct + 20Hz 제한 tick loop |
| 탐험 replay | headless 결과를 플레이어에게 표현 | compact event log + ClientOnly ReplayDirector |
| 직접 조작형 확장 전투 | 별도 콘텐츠에서 플레이어가 캐릭터를 직접 조작하는 전투 | Entity/Component + Attack/Hit pipeline |
| 공통 | 피해·회피·보상 수식 | 부작용 없는 CombatFormulaLogic |

현재 탐험에는 headless 경로 하나만 권위 판정으로 존재한다. “수동”은 노드·선택지 입력 방식이고 전투 판정 방식이 아니다. 직접 조작형 확장 경로를 추가할 때 두 경로는 수식을 공유할 수 있지만 엔진 물리 결과까지 같다고 주장하지 않는다.

## 5. mLua 공통 계약

### 5.1 타입

- ID는 검증된 string이다.
- 개수·tick·버전·고정소수점은 integer다.
- 퍼센트는 basis point 또는 SCALE = 10000 고정소수점이다.
- 반올림 위치와 clamp 순서를 수식별로 고정한다.
- 저장 DTO는 scalar, table, @Struct만 사용한다.
- 저장 DTO에 Entity, Component, 함수 참조를 넣지 않는다.
- RPC 인수에 any와 엔진 enum을 사용하지 않는다.
- enum은 string key 또는 integer code로 보낸다.
- runId와 actionId는 _UtilLogic:NewGuid()로 만든다.

### 5.2 공통 결과

~~~lua
@Struct
script OperationResultData
    property boolean Ok = false
    property string Code = ""
    property string MessageKey = ""
    property string PayloadJson = ""
    property integer CurrentVersion = 0
end
~~~

MessageKey는 LocaleDataSet key다. 문장은 ClientOnly _LocalizationService:GetText 또는 GetTextFormat으로 만든다.

### 5.3 시간

- 영구 deadline은 DateTime.UtcNow.Elapsed의 UTC epoch milliseconds로 저장한다.
- 시뮬레이션은 integer Tick을 사용한다.
- _UtilLogic.ServerElapsedSeconds는 현재 world instance 수명 시간이므로 영구 작업에 사용하지 않는다.
- _TimerService는 현재 세션 UI·연출·짧은 콜백과 LiveOps의 휘발성 재조회에 사용한다. 영구 일정의 권위는 저장된 UTC 시각이다.
- Timer ID는 OnEndPlay에서 ClearTimer한다.

### 5.4 결정적 순서와 난수

순수 시뮬레이션의 결정성 범위:

- 같은 simRuleVersion
- 같은 시작 snapshot
- 같은 명령열
- 같은 integer PRNG state
- 같은 정렬 comparator

보장 대상은 pure mLua 상태와 compact event 순서다. 엔진 물리, 프레임 스케줄, native RNG, VFX는 대상이 아니다.

규칙:

- authoritative 계산에서 정렬되지 않은 pairs() 결과에 의존하지 않는다.
- 후보는 priority → stableId → localSequence 순으로 table.sort한다.
- _UtilLogic:Random 계열과 math.randomseed를 결정적 core에서 쓰지 않는다.
- snapshot에 rngVersion, rngState, drawIndex를 저장한다.
- PRNG는 integer state를 받고 value와 nextState를 반환한다.
- JSON dictionary key 순서를 checksum 입력으로 믿지 않는다.
- 회귀 확인에는 정렬 직렬화 + 비보안 checksum만 사용한다.
- seed는 결과 확정 전 Client에 보내지 않는다.

## 6. 요청·응답·이벤트

### 6.1 Player Bridge 예시

아래는 구조 계약을 보이는 mLua 예시다. 구현 시 NativeScripts 진단을 다시 통과해야 한다.

~~~lua
@Component
script GameRequestBridgeComponent extends Component

    @ExecSpace("Server")
    method void RequestChooseNode(
        string runId,
        string targetNodeId,
        integer expectedVersion,
        string clientActionId)
        -- 서버는 호출자, 소유권, 중복 ID, 상태와 버전을 먼저 검사한다.
        local userId = senderUserId
        local player = self.Entity.PlayerComponent
        if player == nil or player.UserId ~= userId then
            self:ReceiveOperationResult(
                "RequestChooseNode",
                false,
                "AUTH_INVALID",
                "error.auth_invalid",
                "",
                0,
                userId)
            return
        end

        local result = _ManualExplorationApplicationLogic:ChooseNode(
            self.Entity,
            runId,
            targetNodeId,
            expectedVersion,
            clientActionId)

        self:ReceiveOperationResult(
            "RequestChooseNode",
            result.Ok,
            result.Code,
            result.MessageKey,
            result.PayloadJson,
            result.CurrentVersion,
            userId)
    end

    @ExecSpace("Client")
    method void ReceiveOperationResult(
        string operation,
        boolean ok,
        string code,
        string messageKey,
        string payloadJson,
        integer currentVersion)
        -- 클라이언트는 서버 결과를 cache에 반영하고 UI를 다시 그린다.
        self.ResultPort(
            operation,
            ok,
            code,
            messageKey,
            payloadJson,
            currentVersion)
    end
end
~~~

대상 Client RPC의 UserId는 메서드 선언이 아니라 서버 호출의 마지막 인수로 붙인다.

현재 구현에서는 `GameRequestBridgeComponent`가 기능별 `GameRequestBridge*Logic`(예: `GameRequestBridgeExplorationLogic.RequestChooseNode`)에 위임하고, 이 Logic이 호출자·요청 형식·권한을 검사한 뒤 `ManualExplorationApplicationLogic.ChooseNode`를 호출한다. 결과는 `SendApplicationResult`/`SendTrackedResult` → Client `ReceiveTrackedResult` → `DeliverResult`가 설치된 `ResultPort`로 UI 쪽(`UIScreenCoordinatorLogic` 계열)에 전달한다.

### 6.2 요청 필드

| 필드 | 목적 |
|---|---|
| clientActionId | 재시도 중복 제거 |
| expectedVersion | stale 화면 명령 차단 |
| runId/targetId | 서버 소유권 재검증 |
| actionType + payload | 허용 목록 기반 dispatch |

실패 응답은 code, messageKey, detailsJson, currentVersion, optionalSnapshot을 대상 Client RPC로 보낸다.

### 6.3 Rate limit

- 각 Server 함수에 _RateLimitService의 Component/Logic rate limit을 적용한다.
- burst와 refill은 feature별로 둔다.
- 매 frame·매 combat tick RPC를 금지한다.
- 동일 clientActionId는 기존 결과를 반환하거나 no-op한다.

### 6.4 이벤트

| 종류 | 구현 | 용도 |
|---|---|---|
| Child signal | method 반환/table | aggregate 내부 변화 |
| Runtime event | custom @Event | 같은 runtime의 느슨한 알림 |
| Client cue | 대상 @ExecSpace("Client") | UI/VFX/SFX |
| Cross-room transient | Room/WorldInstance Service | 순간 방송 |
| Durable pending action | UserDataStorage field | 다음 로그인/claim에서 재개 |

Room/WorldInstance event는 durable event bus가 아니다. Entity reference 대신 scalar ID만 보낸다.

LiveOps는 override CAS 성공 뒤 `LiveOpsRevisionChangedEvent(PolicyKey, Revision)`를 `_WorldInstanceService:RequestSendEventToAllWorldInstancesAsync`로 보낸다. 수신 `LiveOpsCatalogLogic`은 이미 반영한 revision을 무시하고 새 알림을 0.1초 동안 합쳐 저장소의 이벤트·공지 문서를 조회한다. 방송은 무효화 힌트이며 문서 자체가 권위다. 5분(300초) 주기의 재조회가 누락된 방송을 복구하고, 조회 실패 시 마지막 정상 카탈로그를 계속 제공한다. 정상 응답·변경 없음 기준의 반복 조회는 인스턴스당 5분에 1쌍이며(2026-09-28 크레딧 절감으로 30초→300초) 초기 로드와 운영 변경 조회는 별도다. revision이 같으면 후보 재구성을 생략하고, 변경 시에는 가져온 문서를 그대로 사용해 두 번째 조회 쌍을 만들지 않는다.

명시 `Reload()`는 다른 조회가 진행 중이면 스케줄러 대기로 합류한 뒤, 별도의 새 조회와 후보 적용을 완료하고 결과를 반환한다. 준비된 카탈로그가 있다는 이유만으로 적용 전 성공을 반환하지 않는다. 운영 변경은 CAS 성공 직후 먼저 방송하고 로컬 재로드의 성공·실패를 전달한다. 대기/조회 도중 세션이 끝나면 `LOAD_SESSION_ENDED`로 실패한다. 일반 `EnsureLoaded()`는 정상 카탈로그가 있으면 대기 없이 캐시를 제공한다.

## 7. 정적 데이터·로컬라이징·리소스

### 7.1 UserDataSet

| DataSet | 주요 열 |
|---|---|
| CharacterGrowthData | level, stat, baseGain, potentialCap, promotion |
| SkillData | skillId, kind, magnitude, duration, targetRule |
| CombatFormulaData | key, integerValue, balanceVersion |
| MonsterData | monsterId, modelId, stats, actionSheet |
| DungeonMapData | mapId, startNode, bossNode, ruleVersion |
| DungeonNodeData | nodeId, nodeType, links, difficulty, rewardTableId |
| DungeonEventData | eventId, choiceId, resultRule |
| DropTableData | tableId, entryId, weight, min, max |
| JobDurationData | jobType, tier, durationMs, cost |
| EquipmentData | itemId, slot, requirements, stats |
| UIConfigData | key, value |

정적 규칙은 .userdataset + .csv로 관리한다. _DataService:GetTable(name)으로 읽고 모든 셀이 string이라는 전제로 tonumber, boolean parser, ID validator를 호출한다.

중첩 effect graph는 임의 reflection 대신 kind와 행 ID로 평탄화하고 mLua handler registry가 해석한다. Run 시작 시 필요한 값은 RunSnapshot에 복사한다. 진행 중 Run은 현재 DataSet을 다시 읽어 과거 결정을 바꾸지 않는다.

### 7.2 LocaleDataSet

- 서버는 report.boss_defeated 같은 key와 값만 보낸다.
- Default 방식의 .localedataset + .csv 8개에 Key, Source, Note, ko, en, zh-cn, zh-tw, ja, es 열을 둔다. WebSync는 사용하지 않는다. Source는 한국어 원문이며 WorldConfig.SourceLanguage=ko다. 현재 6개 언어 모두 LanguageOptionData.enabled=true이며 등록된 5946개 키(`ContentLocaleKeys`, 2026-10-22 실측)의 6개 언어 번역값이 모두 채워져 있다. MSW 릴리즈의 지원 언어 등록은 별도로 확인한다.
- 정적 Text/PlaceHolder에는 키를 직접 연결하고 IsLocalizationKey=true, AllowAutomaticTranslation=true로 저작한다. 입력값·이름·계정 코드에는 키 플래그를 켜지 않으며 자동번역도 적용하지 않는다.
- 인수·수치가 포함된 문구는 ClientOnly GetTextFormat/SmartFormat으로 처리한다. printf 형식의 기존 데이터는 FormatLegacy에서 정밀도를 보존하며 네이티브 포맷으로 넘긴다.
- 언어는 MSW CurrentLocaleId가 소유한다. 활성 6개 언어의 지원 언어 등록과 미지원 언어의 자동번역 선택은 릴리즈 설정·MSW 월드 언어 메뉴에서 확인한다. 준비 중인 언어는 8개 표의 번역을 모두 작성하고 enabled=true 및 로컬라이제이션 감사를 통과한 뒤 지원 언어로 등록한다. enabled는 프로젝트 번역 검증·목록 설정이며 MSW 릴리즈 설정을 변경하지 않는다.
- _LocalizationService는 ClientOnly다.
- locale key 누락은 출시 검증 실패다.

### 7.3 MSW 리소스

- 월드 Sprite는 SpriteRendererComponent.SpriteRUID에 실제 RUID를 넣는다.
- UI 이미지는 SpriteGUIRendererComponent.ImageRUID의 DataRef 규칙을 따른다.
- avatar item, skeleton, animationclip의 정적 아이콘은 thumbnail://<RUID>다.
- CostumeManagerComponent에는 avatar item RUID 자체를 사용한다.
- 먼저 Resource Pack/검색으로 RUID를 찾는다.
- State key, avatar body action, renderer action 이름을 구분한다.

## 8. 플레이어 영구 저장

### 8.1 저장소 선택

| 데이터 | 저장소 |
|---|---|
| 플레이어 프로필·캐릭터·인벤토리·Run·작업 | `GetUserDataStorage(ProfileCode)`; `UserId` 컨테이너는 이전 저장 마이그레이션에만 사용 |
| 월드 공용의 작은 영구 값 | named GlobalDataStorage |
| integer 랭킹 score | named SortableDataStorage |
| 제작자 공용 데이터가 꼭 필요한 경우 | CreatorDataStorage |
| 정적 밸런스·마스터 | UserDataSet |
| Room/instance 순간 상태 | SharedMemory |

현재 제품의 정식 저장소 선택자는 `PlayerComponent.ProfileCode`다. 이전 빌드가 `UserId` 컨테이너에 기록한 5/8-key 프로필은 첫 로그인에서 ProfileCode 컨테이너로 한 번 복사하고, 원본은 복구 가능성을 위해 자동 삭제하지 않는다. `ownerProfileCode + runId`는 요청 소유권 검증에도 함께 사용한다.

### 8.2 UserDataStorage key

| Key | 내용 | 목표 |
|---|---|---|
| PlayerCore | schema 2: 계정 식별자·resetEpoch·영구 결제 누계·초회 수령 epoch·고정 legacy 영수증 보관 | 64KiB 경고 / 128KiB 상한; 신규 영수증은 별도 키 |
| PaidCrystalV1:* | 결제 ID·소유 계정·상품·기본/보너스/실지급량·지급 시각·benefitEpoch/resetEpoch의 건별 영구 영수증 | 건당 4,000 bytes 이하; 일반 autosave 대상 제외 |
| Characters | 캐릭터 인스턴스·성장·상태 | 필요 시 분할 |
| Resources | 재화·AppliedOperationIds | 4KB 안팎 |
| Squads | 정규 소대 1개·리그 전용 편성·자동 탐험 연결·구형 특수편성 호환 데이터 | 24KiB 경고 / 30KiB 상한 |
| ActiveRun | 계정당 수동 Run 1개·version·미확인 전투 참조. 자동→수동 인계 후에도 같은 runId 사용 | 160KiB 경고 / 192KiB 상한 |
| Inventory | 장비·소비·잠금·기간·pendingEngravingChoice | 64KiB 경고 / 128KiB 상한 |
| PendingJobs | 소대별 자동 탐험(전략·진행 체크포인트·미확인 전투·전환 예약·결과 참조)·시설 수명주기 잡·이적시장 outbox·AppliedOps | 48KiB 경고 / 64KiB 상한 |
| RunHistory | 최근 N개 bounded ring | bounded |
| QuestProgress | 퀘스트 진행·주기·보상 수령 | bounded |
| AchievementProgress | 업적 진행·주기·보상 수령 | bounded |
| GeneralMail | 일반·전역 우편·읽음·수령 상태 | bounded |
| GameplayFactOutbox | 사실 전달·중복 방지. 자동 정산은 보상과 동일 commit에 반영 가능 | bounded |
| League | 원정대 리그 시즌·순위·고정 로스터·진행권·pendingMatch·pendingSettlement | bounded |

GeneralMail은 활성 우편과 welcome/global campaign 중복 방지 증거를 보존한다. terminal 표시 이력은 30일·최대 32건이며, 24KiB 경고 한도에 가까우면 가장 오래된 terminal 본문부터 정리한다. personal/frozen 로컬 배송 영수증은 공유 배송 큐 ACK 확인 뒤 제거한다. 활성 본문만으로 경고 한도를 넘는 신규 배송은 커밋 전에 거절한다.

공식 API 제약:

- DataStorage는 ServerOnly다.
- 일반 Set 값은 최대 300,000 bytes다.
- Update 값은 최대 50,000 bytes다.
- Get/Set Credit은 각 키 값의 UTF-8 4,000 bytes마다 올림하며 키마다 최소 1이다. Batch 호출 하나가 1크레딧이라는 뜻이 아니다. 부재 키 조회도 소모되고 실제 추가 페이지 요청만 별도로 계측한다.
- TransactSet 계열은 같은 storage에서 최대 20 key다.
- Transact는 같은 입력의 Batch보다 2배 Credit 모델이며 expected-value CAS가 아니다. 함수 그룹별 예산은 월드 인스턴스 전체가 공유하며 관측값은 실제 잔액 조회가 아니다.
- BatchSet 계열의 두 번째 결과는 성공 key 목록이다.
- Maker와 Release DataStorage는 분리된다.

### 8.3 Load/cache/save

~~~text
UserEnter
  → PlayerComponent.ProfileCode로 UserDataStorage 획득
  → UserId는 접속 sender 검증과 이전 UserId 컨테이너의 1회 마이그레이션에만 사용
  → 필요한 key를 한 번에 BatchGetAndWait
  → pages 끝까지 읽기
  → 기존 결제 증거 보존 → schema migration
  → 모든 domain Component hydrate/의미 검증 → 최종 codec 인코딩 및 크기 검증
  → 변경된 bootstrap key만 한 번의 TransactSetAndWait로 저장
  → LoadComplete / LoadSucceeded = true (hydrate 완료)
  → Run lock 복구 저장 → 시작 전·각 훅 완료 뒤 로드 성공·유효성을 확인하며 순서대로 실행
  → autosave 타이머 준비 → RequestReady = true (외부 요청 허용)

플레이 중
  → 메모리 상태만 변경
  → domain key generation 증가 + dirty
  → 일반 dirty-only 저장 300초, 변경된 탐험은 별도 30초 타이머로 SaveDirtySerialized
  → successKeys와 savedGeneration이 일치한 key만 dirty 해제

UserLeaveEvent
  → 요청 대기 상태 정리 → Closing으로 신규 계정 작업 차단
  → FlushOnLeave: 진행 중 계정 작업·저장·bootstrap을 최대 30초 대기
  → 남은 dirty key를 다시 수집하여 최종 저장
  → 대기 timeout·저장 실패를 기록 (강제 종료 시 저장 보장을 뜻하지 않음)
~~~

위 로그인 성공 경로는 훅이 로드 상태를 실패로 바꾸면 즉시 중단한다. `RunLogin(owner, canContinue)`의 조건 함수는 DBManager가 제공하므로 Registry는 저장 Component나 개별 Application에 의존하지 않는다. `BlockUnsafeSaves` 이후에는 원래 terminal 실패를 유지하고 뒤 훅·autosave 등록·LOAD_OK를 실행하지 않는다.

2026-10-20 리그 상자 자동 복구: 최초 저장 확인 뒤에도 결과가 불명이면 제출 문자열·저널·변경 후 payload·세대를 유지하고 UoW는 원상 복구한다. RequestReady/LoadComplete는 유지하되 Resources·League 및 같은 물리 키의 모든 논리 구성원을 쓰기 차단한다. UoW 진입·직접 자원 적용·원자 저장·주기/퇴장 저장이 같은 보호 범위를 따른다. 독립 영역은 계속 저장하며 전체 입력 차단과 수동 재확인 요구는 해제한다. 서버 타이머가 최대 3회차만 확인한다(회차당 조회 최대 3회, 추가 IO 시작 예산 15초, 기존 2초 대기). credit 오류는 최소 60초 간격, 그 외는 최소 10초에서 늘린다. 이미 실행 중인 네이티브 AndWait를 취소한다는 보장은 없다. 데이터 충돌·잘못된 조회 결과는 추가 회차를 중지한다. 완전한 ACK 또는 같은 저널과 모든 제출 물리 값이 일치할 때만 저장 결과를 확정하고, 보호 도메인 세대 확인 뒤 메모리를 복구한다. 미저장은 기존 엄격한 판정 조건에서만 확정한다. 독립 도메인의 최신 값·진단 잔액은 유지한다. 퇴장은 타이머를 정리하고 보호 키를 제외한 저장을 UserLeave 안에서 끝낸다. 미확정 키는 오래된 RAM으로 덮어쓰지 않는다. 리그 저널 키는 이미 저장돼 있던 chest.grantOperationId를 사용한 opsjournal:<operationId>이며 계정 도메인 스키마/버전은 그대로다. 기존 DE_ACCOUNT_JOURNAL v1에 chestRecovery(거래·정산 ID·선택 슬롯)만 선택 필드로 추가한다. 새 로그인 훅은 새로 읽은 수령 상태·기존 지급 영수증과 이 저널을 대조하며 보상을 재계산/재지급하지 않는다. 반출된 저널이나 정리된 오래된 영수증 때문에 이미 선택한 상자를 다시 열지 않는다. 조회 실패를 미지급 증거로 취급하지 않으며, 모순된 영수증은 해당 물리 영역을 격리한다. 조회는 미확인 정산 상자가 있는 로그인에서만 1회이며 정상 계정의 quarantine 읽기를 추가하지 않는다.

읽기 재시도의 네이티브 오류 허용 목록은 `1000001`·`1000004`·`1000006`이다. `CATALOG_NOT_READY`의 기존 제한 재시도는 유지한다. 오류별 사건 ID와 종료 플래그는 서버 메모리에만 두고, 실패 후 도착한 로드 타이머가 계정 준비 상태를 다시 열지 못하게 한다.

`FailLoad`의 제한 재시도는 현재 ProfileCode 주소의 `BATCH_GET_*`와 구주소 이관의 `LEGACY_BATCH_GET_*`에 동일하게 적용한다(다음 페이지 조회 포함). `1000005` 크레딧 소진은 재시도하지 않으며, 시도 상한·대기 비활성화·타이머 예약 실패의 종료 처리를 유지한다. 부분 계정·payload 해석·bootstrap 저장 오류는 이 읽기 재시도 대상이 아니다. `LoadAndBootstrap`는 전체 `LoadBootstrapAttempt`를 예외 경계 안에서 실행한다. 저장소 핸들 준비·hydrate·성공 후처리 등에서 예상하지 못한 예외가 나면 기존 `BOOTSTRAP_EXCEPTION` 종료로 로드/요청 플래그를 내리고 불확실한 상태의 저장을 차단한다. 예외 객체를 문자열로 바꾸거나 원문을 로그에 넣지 않는다. 재시도 대상이 아닌 종료는 재시도 카탈로그를 다시 읽지 않으며, 게시 환경은 기존 `KickUser(WorldError)` 경로를 유지한다.

`BufferExplorationEnabled=true`에서 탐험 진행은 Ephemeral RAM이 권위이며 ActiveRun/PendingJobs에는 작은 헤더만 dirty로 남는다. 30초 탐험 체크포인트 타이머는 제거했고(2026-09-28), 헤더는 10분 주기 dirty flush·UserLeaveEvent에서 저장하며 업무 원자 저장에도 dirty ActiveRun/PendingJobs를 포함한다. 출정·정산의 defer 범위는 부록 02 Unit of Work 절을 따르고, 계정 영수증은 지연하지 않는다. 아래 단일 키 Batch 규칙은 실제 영속화할 때 적용한다. 원자 저장의 검증·소유권·실패 처리는 유지하되, 최종 키 하나/영수증 없음 조건의 설정 4종(AUDIO_SETTINGS, DISPLAY_SETTINGS, MUTATION_CONFIG, SCOUT_PREFERENCE)과 AUTO_STEP/AUTO_ACK_REPLAY/AUTO_TAKEOVER 및 ActiveRun의 MANUAL_COMMAND를 coordinator의 키별 allowlist에 따라 단일 Batch로 저장한다. 경제 이력 changeCount=0과 운영 영수증 없음도 검사하며 수동 취소·환불·정산은 제외한다. AUTO_TAKEOVER의 한 키 저장은 미확인 전투 중의 예약이며, ACK 후 실제 인계는 PendingJobs·ActiveRun·Characters(+League)를 Transact로 확정한다. 현재 버전/ActiveRun 검증 뒤 같은 전투의 이미 켜진 예약은 반복 변경·저장을 생략한다. 다른 키·여러 참여자·미검토 이유·결제는 Transact다.

기존 저장 및 journal 용량 초과 전환 경로에서는 기본 true인 `InlineSessionWritesEnabled`가 켜져 있으면, AUTO_STEP/ACK의 준비된 main 원문을 LIVE_INLINE_V1, 고정 입력을 분리한 LIVE_INLINE_V2 또는 진행 기록도 분리한 LIVE_INLINE_V3로 최종 PendingJobs에 넣어 별도 main 저장/삭제를 줄일 수 있다. 원문 `min(49152, InlineSessionBodyLimitBytes)`B(writer 기본 49152)·복원 논리 196608B·전체 owner 경고/최대 한도 및 다른 작업 비용을 모두 검사한다. 최종 owner 값의 비용이 별도 owner 최소 1 + main 비용보다 이미 작거나 같으면 선택 결과가 달라질 수 없으므로 비교용 두 번째 전체 JSONEncode만 생략한다. 큰 다른 작업이 있으면 기존 정확한 omitted-reference 비교를 실행한다. 실제 값·필드·receipt·validation을 생략하지 않는다. 영속화의 replay 선저장 → owner 확인 → 저장 캐시 갱신 → 이전 참조 정리와 기존 행동 주기를 유지한다. 일반 진행 응답은 서버 메모리를 사용한다. reader는 writer를 32768로 낮추거나 끄는 롤백에도 49152B까지 검증한다. PendingJobs 경고/최대 한도 자체는 변경하지 않는다.

기존 분리 저장의 진행 기록은 `ExplorationCheckpointStorageLogic.PackRunRecords/ExpandRunRecords`가 이전 trace의 정확한 prefix와 변경된 완료 파티 리플레이만 분리·복원한다. `runRecordManifest`의 최대 8구간/총 8청크 한도를 넘으면 새 전체 본문으로 합치며 이전 저장본은 소유 저장의 성공 확인까지 보존한다. `PrepareSettledInline`은 AUTO_SETTLEMENT의 2배 과금 절감이 본문 선저장 비용보다 클 때만 완료 checkpoint를 물리 참조로 바꾼다. 자동 정산의 `PrepareDrain`은 QuestProgress·AchievementProgress·GameplayFactOutbox 참여자 소유권을 확인한 뒤 원본 보상 UoW 안에서 사실을 반영한다. 오류 시 전체 UoW를 복원하고 비활성 기능의 사실은 pending으로 보존한다. 30초 시도 주기·게임 진행·기록 보관 기간·보상 원자성은 유지한다.

`JournalStartsEnabled=true`인 신규 자동 탐험은 `ExplorationJournalStorageLogic`의 `LIVE_JOURNAL_V1`을 사용한다. 출발 snapshot과 초기 진행을 한 기준본으로 저장하고 이후에는 서버가 확정한 변경 값·새 기록만 불변 본문에 추가한다. 같은 전투 값은 코덱 사전에서 한 번만 저장하며 복원 시 독립된 게임 상태를 만든다. 최대 8구간/총 8청크 전에 전체 기준본을 다시 저장한다. 30초 주기·업무·퇴장 저장, 즉시 정산 및 보상 원자성은 바꾸지 않는다. 새 본문 성공 → PendingJobs 참조 확정 → 이전 참조 차집합 정리 순서를 지킨다. 복원은 현재 카탈로그 재계산 없이 확정한 값만 적용하며 잘못된 순서·다른 job·누락·사전 오류를 거절한다. 인코딩 상한은 출발 snapshot까지 보존한 뒤 기존 분리 Writer로 전환하고, 읽기/저장 실패는 이 전환으로 숨기지 않는다. 시작 플래그를 꺼도 이미 생성한 journal Reader/Writer는 유지한다.

완료 상세는 독립 `EXPLORATION_ARCHIVE_PACKET_V1` 사전 본문을 가격 비교 후 선택한다. `DecodeArchive`와 복구 snapshot 수집이 같은 엄격한 사전 decoder를 사용하며 보관 기한·영수증·공유 리플레이 reader는 유지한다. 부상 정산은 `SupportApplyResolvedCombatInjuries`의 정렬된 키 순회로 보고서 재현성을 보장한다.

`DiagnosticLogLogic`은 직접 storage 호출·페이지의 키별 바이트/추정 크레딧/호출과 완료/오류/지연을 최대 128개 기본 버킷 안에서 관측한다. `ReportStorageMetrics`의 누적 로그와 `StorageMetricsSnapshot` JSON은 `tools/msw/storage_credit_report.cjs`로 오프라인 분석한다. 인스턴스/세대별 반복 덤프를 중복 합산하지 않으며 기간이 맞지 않는 창의 분당 소비를 임의 합치지 않는다. `--users`는 운영자가 준 월드 전체 접속자 수의 독립 그룹 예산 시나리오일 뿐 운영 합격·잔액 증거가 아니다. 계측은 추가 DB 요청을 하지 않고, native 결과를 바꾸지 않도록 격리한다. 캐시·정리·재시도까지 포함한 실제 출시 부하/지연 검증은 별도 배포 관문이다.

진단 출력의 `latency` 7구간·`errors` 10구간·`unverifiedCharges`는 이미 수집한 메모리 카운터다. 분석기는 제공된 히스토그램 합계를 완료/실패 수와 대조하고 모순된 카운터를 거절한다. 과거 형식의 필드 부재를 잘못된 필드와 구별한다. `latencyByEpoch`는 실패를 포함한 완료 native 시도의 백분위 구간만 제공하고 미완료 지연이나 정확한 p95/p99를 생성하지 않는다.

`Activity`는 native API가 아니라 크레딧·키 수·바이트가 0인 내부 계측 분류다. `ACCOUNT_QUEUE/ACCOUNT_OPERATION`, `PAYLOAD_COLLECTION`, `LOGIN_TOTAL/LOGIN_HOOKS`, `LIVE_SESSION_HIT/MISS`, `SHARED_STALE_FALLBACK`을 같은 기본 128개 버킷에 수집한다. 지역 token 또는 DBManager의 계정별 `_T`를 사용하고 예외는 격리한다. 분석 결과 `activityByEpoch`는 모든 native 합계/예산과 분리하며, 로그인 전체에 포함되는 훅·I/O 같은 중첩 시간을 더하지 않는다. 실제 클라이언트 네트워크/렌더 시간 및 모든 서비스의 캐시 적중률까지 관측한 것은 아니다.

금지:

- OnUpdate나 짧은 Timer에서 DataStorage 호출
- load 실패 상태를 기본값으로 덮어쓰기
- async save 후 무조건 dirty 해제
- OnEndPlay 비동기 호출에 최종 저장 의존
- Maker 데이터가 Release에도 있다고 가정

### 8.4 schema migration

저장 key는 버전과 무관하게 고정하고 각 JSON payload 안에 schemaVersion을 둔다. 새 스키마가 생겨도 PlayerCore:v2 같은 새 key를 만들지 않는다.

~~~text
decode raw
→ version 확인
→ v1→v2→v3 순차 pure migration
→ invariant 검증
→ 메모리 hydrate
→ 실제 변경됐을 때만 dirty
~~~

raw가 손상되면 저장을 중지하고 오류를 기록한다.

`PersistenceDomainData.lifecyclePolicy`는 `PRESERVE`·`SELECTIVE`·`RESET`·`DRAIN`·`REVIEW` 중 하나를 필수로 선언한다. 이 분류 자체는 데이터를 초기화하지 않는다. `PlayerCore.resetEpoch`와 결제 원장의 `benefitEpoch`는 0에서 시작하며, 이를 올리는 경로는 운영자 계정 초기화(`OperatorAccountResetLogic`)뿐이다. 이 초기화도 lifecyclePolicy를 쓰지 않고 영역별 고정 규칙으로 덮어쓴다. 시즌 단위 일괄 리셋은 미구현이다. `PendingJobs.lifecycle.instructors`는 보존 대상이 섞인 하위 데이터이므로 PendingJobs 전체 초기화로 처리할 수 없다. 향후 작업 계약은 [저장 확장 계약](02_DB_Table_Spec.md#43-영구-결제-증거와-저장-확장)에 있다.

### 8.5 동시성과 CAS

UpdateAndWait(key, expectedRawString, newRawString)을 낙관적 동시성 기준으로 쓴다.

1. key의 raw와 domain version을 읽는다.
2. 요청 expectedVersion과 비교한다.
3. 서버에서 새 상태를 계산한다.
4. 방금 읽은 raw 자체를 expected 값으로 전달한다.
5. 충돌 시 bounded retry하거나 RUN_VERSION_STALE을 반환한다.

SharedMemory의 ETag CAS는 hot coordination에만 사용한다. 영구 정확성은 DataStorage CAS로 보장한다.

## 9. 멱등 정산

### 9.1 보장 수준

- 한 사용자 안의 정산은 CAS와 AppliedOperationIds로 idempotent하게 만든다.
- 서로 다른 사용자의 UserDataStorage는 하나의 ACID 단위가 아니다.
- 파티 보상은 사용자별 독립 claim으로 기록한다.
- 실패한 사용자만 재시도한다.
- 전역 exactly-once라는 표현을 사용하지 않는다.

### 9.2 per-user CAS saga

~~~text
Settlement:<runId> load
→ resultId/resultChecksum 검증
→ PREPARED → APPLYING CAS claim
→ Resources 적용 + AppliedOps[settlementId] CAS
→ Inventory 적용 + AppliedOps[settlementId] CAS
→ Characters/XP 적용 + AppliedOps[settlementId] CAS
→ Injury/History 적용
→ Settlement step마다 DONE CAS
→ COMPLETED CAS
~~~

재요청은 각 domain의 AppliedOps를 확인해 완료 단계는 no-op한다. AppliedOps는 최근 N개와 watermark로 compact한다.

인벤토리 용량 부족은 정산 전체를 망가뜨리지 않는다. 지급 전 simulation으로 용량을 검증하고 BLOCKED_INVENTORY로 대기시키거나 공식 Mail package를 검토한다.

## 10. 장기 작업
- 은퇴 시작 재확인은 작업에 저장된 `retirementStartOperationId`·`retirementStartSkillId`와 캐릭터 ID가 모두 원 요청과 같은 경우만 재생한다. 시작 영수증이 정리되어도 작업 기록의 결속을 사용하며, 기존 영수증에 작업 결속이 없으면 성공으로 간주하지 않는다. 새 은퇴 요청은 스킬 카탈로그 검증을 통과해야 한다.

스카우트·치료·승급 대기에 영구 worker를 사용하지 않는다. 자동 탐험은 예약 완료 시각 없이 RUNNING으로 생성하고 인증된 요청마다 한 행동을 확정하므로 아래 장기 대기 흐름에 포함하지 않는다. 미확인 전투 및 접속 종료 시 저장 지점에서 대기한다.

~~~text
start
  → 서버가 결과 seed/snapshot과 completeAtUtcMs 저장
  → 비용 차감과 RUNNING 전이를 CAS

online timer
  → 남은 시간 UI 갱신만 담당

login/query/claim
  → DateTime.UtcNow.Elapsed >= completeAtUtcMs 비교
  → READY lazy transition
  → claim에서 최종 효과 적용
~~~

불변식:

- 시작 시 확정한 결과는 READY 뒤에 다시 굴리지 않는다.
- RUNNING → READY → CLAIMED 전이를 지킨다.
- 비용은 RUNNING 진입에서 차감한다.
- 취소 환불은 costSnapshot으로 계산한다.
- Timer가 사라져도 결과는 달라지지 않는다.

## 11. 플레이어 도메인

### 11.1 계정·재화

- PlayerCoreData와 PlayerResourceData를 Player Entity의 서버 Component가 소유한다. 일반 수동·자동 탐험 공용 에너지·재화·차원 결정 상점/원정대 보급 편의권·월정액 상태와 계정 오디오 설정(`audioSettings`: master/bgm/sfx), 계정 표시 설정(`displaySettings`: schemaVersion/reducedMotion)은 현재 `Resources` stable key 안의 bounded 하위 구조다. 접근성 값은 `audioSettings`에 섞지 않는다. 일반 자동 탐험은 수동 탐험과 같은 에너지 원장을 사용한다.

표시 설정 오류 완화(2026-10-19): `PlayerResourceMigrationSupportLogic`은 알려진 형식의 `Resources.audioSettings`·`displaySettings` 손상에 한해 잘못된 음량/접근성 필드를 기본값 또는 범위 안의 값으로 보정한다. 정상 필드와 추가 필드는 유지하며, 현재 스키마의 경제 영수증 정리를 이 보정 때문에 실행하지 않는다. `AccountMigrationLogic`의 `quarantineKeys`를 받아 `PersistenceBootstrapWriteBatchLogic.AddQuarantineCopies`가 `quarantine:presentation:<GUID>:<physicalKey>`에 정확한 원문을 추가한다. 원문 사본과 보정 계정은 하나의 bootstrap 원자 저장이며 두 ACK가 모두 있어야 로드를 연다. Resources가 PlayerCore와 묶여 있으면 묶음 원문 전체를 보관한다. 복사할 원문이 없거나 키/크기 한도를 넘으면 덮어쓰지 않는다. 일반 계정은 사본을 추가하지 않고 정상 재로드도 다시 보정하지 않는다. 미래 스키마와 경제 데이터 손상은 이 완화 대상이 아니다.

- 재화 증감은 ServerOnly다.
- 음수 잔액을 허용하지 않는다.
- 수동 탐험 충전 회복은 UTC deadline으로 계산한다.
- operationId로 중복 지급·차감을 막는다.
- 일반 재화·충전은 공식 Resource package를 우선 검토한다.

### 11.2 캐릭터

핵심 규칙:

- 6개 능력치
- 레벨 1~50 연속 (승급 차수별 상한 `PromotionProgressionData.levelCap` 10/20/30/40/50, 상한에서 얻은 경험치는 버림)
- 승급 최대 4회 (1차~4차 승급, 현재 상한 도달 시 승급 가능·수령 시 레벨 +1, 승급 조건 사전 확인 팝업 지원)
- 스킬 슬롯 5개 (승급 차수에 따라 0차 1개, 1차 2개, 2차 3개, 3차 4개, 4차 5개 순차 해금). 해금 차수는 `SkillSlotUnlockData.minPromotion`이 소유하며 레벨과 무관하다
- 슬롯 성격도 같은 데이터셋이 소유한다: `activeAllowed`가 액티브 허용 여부, `topAllowed`가 궁극(`ULTIMATE` 등급, 액티브·패시브 무관) 허용 여부다. 패시브는 모든 슬롯에 들어간다. 현재 저작값은 1·3·5번 `activeAllowed=true`, 5번만 `topAllowed=true`이므로 액티브는 최대 3개, 궁극은 5번 슬롯 1개다. 5번은 궁극·추가 보유 고유·전승·일반~전설 액티브/패시브를 모두 받는 공용 슬롯이며, 로더는 `topAllowed` 슬롯이 `activeAllowed`가 아니면 거부한다
- 슬롯 성격 위반은 `SkillLoadoutPolicyLogic:EvaluateSlotKindRule`이 서버·클라이언트 공통으로 판정하고 `ACTIVE_SLOT_RESTRICTED` / `TOP_SLOT_RESTRICTED`를 반환한다. 궁극 스킬에 스탯 요구 조건은 없다
- 스킬 장착/교체: 기장착 슬롯 선택 시 교체 확인 팝업 모달, 슬롯 성격 위반 시 장착 제한 알림 모달
- 잠재력 cap과 성장 정책
- 경상·중상·회복 상태
- pending level-up 저장 후 사용자 선택

CharacterData가 권위 상태다. 전투 진입 시 CombatantSnapshotData로 복사한다.

승급 수령(`FacilityJobDomainLogic.ClaimJob_HandlePromote`)은 경험치·`overflowExp`를 0으로 만들고 새 상한(`min(GetMaxLevel, GetLevelCap(promotion))`) 아래이면 레벨을 1 올린 뒤 `pendingLevelUps.offers`에 `promotion:<jobId>:<characterId>:<level>` PENDING 제안을 더한다(`job.result.level` 기록). 작업이 CLAIMED가 되므로 재시도해도 다시 오르지 않고, 능력치·스킬은 기존 `ResolveLevelUp`이 굴린다. 잠재력 상승은 `FacilityTrainingPolicyLogic.RollPotentialGain`(→ `CharacterProgressionRepositoryLogic.RollPotentialGain`)이 `PotentialGrowthData`의 `minGain`~`gain`에서 `StableHash("promotion-potential:<jobId>:<seed>:<characterId>")` 시드로 뽑아 같은 수령 재시도에서도 같은 값을 준다(2026-10-18, 이전에는 구간별 고정값). `GetPotentialGain`/`ResolvePotentialGain`은 구간의 최대값을 돌려주는 호환 API로 남는다. 이미 수령된 과거 승급은 소급하지 않는다. 승급 완료는 `personalityTag`를 바꾸지 않으며 `pendingPersonalityChoice`·`personalityCandidate`를 만들지 않는다(2026-10-21, 성격은 생성 시 고정). 구버전 저장에 남은 `PENDING` 선택은 데이터에서 지우지 않고 다음 로그인 `AccountMigrationLogic.CloseUnresolvedPromotionChoices`가 `RESOLVED`/`appliedCandidate=false`/`resolutionReason=CONNECTION_CLOSED`(operationId `promotion-default-keep:<characterId>:<promotion>`)로 종결해 기존 bootstrap write batch에 포함한다. 이미 `RESOLVED`인 명시적 선택은 보존하며, 클라이언트 스냅샷은 이 필드를 더 이상 전달하지 않는다. 일반 스냅샷·코스메틱 저장 경로에서는 이 종결 처리를 실행하지 않는다.

이름·외형 변경은 변경권 1개 차감과 `Characters` 변경을 같은 UoW로 저장한다. 캐릭터 메타 처리 이력이 먼저 정리됐더라도 `rename:<operationId>` 또는 `appearance:<operationId>` 지갑 영수증이 남아 있으면 재전송은 재차감뿐 아니라 이름·외형 재적용과 해당 변경을 위한 commit도 하지 않는다. Application은 `SpendWalletOnce`의 `ok`와 `mutated`를 구분하며 새 차감(`mutated=true`)에만 변경을 적용한다. 정상적인 새 요청 비용, 실패 시 두 aggregate 복원, 기존 이력 보관 한도와 응답 스냅샷의 별도 갱신 경계는 유지한다.

### 11.3 인벤토리·장비

- 장비 슬롯 3개
- 장비당 각인 소켓 3개. 레거시 단일 각인은 로드 시 1번 소켓으로 이관한다.
- 장착 시 소유권, 요구조건, 잠금, 현재 착용 binding과 영구 최적화 주인을 검증한다. `optimizedCharacterId`·`optimizedCharacterName`·`optimizationActionId`는 Inventory에 보존하며 기존 저장의 필드 누락은 미최적화다. 최적화는 `RequestOptimizeEquipment` → `SkillEquipmentApplicationLogic.OptimizeEquipment` → `PlayerInventoryComponent.OptimizeEquipment` 경로로 Inventory·Characters를 원자 저장한다. 해제는 `boundCharacterId`만 비우며, 맞교환은 양쪽 장비의 최적화 주인을 검사한다.
- 해체는 미장착·미잠금만 가능하다.
- 스킬석 중복은 등급별 숙련의 돌(일반 1·희귀 2·영웅 4·전설 8·궁극 16개)로 전환한다.
- 지급 simulation과 apply를 분리한다.
- 공식 Inventory package를 우선 검토하고 다중 캐릭터 binding을 확장한다.

### 11.4 소대

- 한 소대는 정확히 3명이다.
- 중복 캐릭터, 중상, 작업 중, 다른 Run 잠금을 금지한다.
- directive는 DataSet 허용 key만 받는다.
- Run 시작 시 소대와 장비 snapshot을 고정하고 원본을 잠근다.

### 11.5 스카우트·교관·작업

- `FacilityStatePolicyLogic.GetValidationCode`는 개별 작업·교관 레코드와 성향 후보의 선언된 버전도 검사한다. 구형 무표기 및 0/1 표기는 읽되, 미지원 버전·잘못된 레코드/후보 형식은 정규화·명령·저장 전에 거절한다. 원문, 배정, 전승 ID/등급, 미수령 작업 및 영수증을 초기화하지 않는다.
- 현재 은퇴 버튼은 기능 점검 미완료로 차단되어 있다. 코드·호스트 검토 수정은 이 진입 차단을 해제하지 않는다.

- Scout: EMPTY → RUNNING → READY → CLAIMED 또는 CANCELLED
- Treatment/Promotion: CREATED → RUNNING → READY → CLAIMED 또는 CANCELLED
- 교관은 은퇴 캐릭터의 허용 스킬 하나를 상속한다.
- 교관 스냅샷은 정비하기 목록·상세 표시를 위해 은퇴 당시 대원 이름과 원본 대원 ID를 함께 보존한다.
- claim에서만 캐릭터 생성·부상 회복·승급 효과를 적용한다.

### 11.6 차원 결정 상점·원정대 보급·차원 결정 충전

- 상품 ID, 탭, 가격, 통화, 지급 종류와 수량은 ServerOnly 카탈로그가 소유한다. Client는 `productId`와 action ID만 보낸다.
- 차원 결정 상점은 `dimension_crystal`, 원정대 토큰 상점(`SUPPLY`)은 `expedition_token`을 사용하며(토큰 결제는 이 탭만 허용) 스카우트권·시간가속기·외형 변경권을 제공한다. 전승 보조제와 오로라 엔젤 날개는 상품 행을 유지한 채 `enabled=false`로 목록·신규 구매에서 제외한다. 스카우트권은 결정 1개당 유료권 `scout_ticket` 1개, 토큰 1,000개당 무료권 `scout_ticket_free` 1개로 분리한다. `PaidRandomPolicyLogic`이 서버 API를 조회하고 `ArePaidRandomItemsRestricted == true` 확인 시에만 유료 확률 소모품 구매·사용을 제한한다. false·조회 중·nil·오류에는 지역 제한을 적용하지 않는다. 스카우트권·시간가속기·전승 보조제·혼돈 주문서·정제석은 기존 ID와 무료 `_free` ID를 나누고 무료분을 먼저 사용한다. 정책 제한은 스카우트권·전승 보조제·혼돈 주문서·정제석 네 품목에만 적용한다. 시간 단축용 즉시완료권은 유·무료 모두 허용하며, true 유저의 기존 유료 스카우트 작업 수령·가속은 원래 뽑기 출처로 차단한다. 경상·중상 치료제는 판매·신규 지급·표시·사용을 폐지하고 기존 저장 ID만 호환용으로 보존한다.
- `dimension_crystal`은 유료 충전과 게임 내 무료 획득이 같은 지갑 잔액을 사용한다. 차원 침략자 보스 처치의 결정 총량은 1개이고, 자격 파티의 기여도 최대잔여법으로 한 파티가 받는다. 창고에서는 `dimension_crystal_fragment` 100개를 1개로 교환한다. 무료 획득·교환은 유료 구매 영수증을 생성하지 않는다.
- 월정액과 대원 정원 확장도 같은 카탈로그에서 보유 여부와 상한을 서버가 검사한다.
- 유료 차원 결정은 `WorldShopService.SetProcessPurchaseCallback` → `WorldShopEntitlementAdapterLogic` → `CommerceApplicationLogic.ApplyWorldShopCrystalPurchase` 서버 경계로만 지급한다. `ApplyTrustedEntitlement`는 별도의 서버 전용 권리 지급 경계다.
- WorldShop 콜백은 현재 판매 상태를 조회하기 전에 영구 영수증과 기존 지급 결과를 대조한다. MonetizationCatalogLogic은 disabled CHARGE 정의를 PaidShopProductById에 보존하되 일반 판매 목록에는 노출하지 않는다. 미지의 SKU는 거절하며, 기존 SKU ID를 재사용하거나 과거 지급 수량을 변경하지 않는다.
- 유료 차원 결정 구매는 Resources·PlayerCore와 건별 영구 영수증을 한 트랜잭션으로 저장한다. 영수증에는 초회 2배를 포함한 실제 지급량을 기록하며 현재 상품 수량으로 과거 금액을 다시 계산하지 않는다. 상품별 초회 수령 epoch는 잔액과 독립적으로 PlayerCore에 둔다. 저장 실패 시 `SAVE_FAILED`를 반환하고, 결과가 불확실하면 후속 저장을 차단한다. 내부 재화 상품은 필요한 도메인의 기존 UoW를 사용한다.

## 12. 던전 Run

### 12.1 snapshot

RunSnapshotData:

- schemaVersion, runRulesVersion, balanceVersion, contentVersion
- runId, owner 내부 ID, mode
- 필요한 map/node/edge 정적 수치 복사본
- 던전 규모에 따라 플레이어 소대를 포함한 총 4·6·8개 소대
- 나머지 3·5·7개 자리는 익명화된 공개 사용자 소대 snapshot을 우선하고 부족분은 서버 생성 소대로 보완
- 팀당 3인 CombatantSnapshot
- start node, boss node, escape port
- rngVersion과 rngState
- startedAtUtcMs (탐험에는 예약 완료 시각 completeAtUtcMs를 저장하지 않음)

snapshot에 Entity, Component, 함수, DataSet row 객체를 넣지 않는다.

### 12.2 권위 객체

- 수동 Run: Player Entity의 PlayerRunStateComponent가 소유
- 별도 대안 registry는 없다. 런 조회는 PlayerRunStateComponent 상태를 순수 질의 Logic(`ExplorationRunQueryLogic`)으로 읽는다.
- 영속 DTO: UserDataStorage의 stable key ActiveRun, payload 내부 schemaVersion
- 동일 ProfileCode의 활성 수동 Run은 1개로 제한하고, 자동 Run은 소대별로 저장하며 서버가 runId·squadId 소유권을 매 요청 재검증
- 공유 Static map-root는 RunHeader, PendingChoice, version, reward cargo를 보관하지 않는다.
- 향후 Instance Room을 사용하는 직접 조작 전투의 DungeonRunControllerComponent는 live 표현과 actor 수명만 관리하며 Player 소유 Run을 참조한다.

주요 상태:

- RunHeader
- RunWorldState
- RunPartyState 규모별 bounded list(총 4·6·8개)
- DungeonNodeState
- rivalIntelByPartyId (viewer별 감지/흔적 상태)
- intelEvents (결정론적 인텔 이벤트 로그)
- TraceState
- RunAllianceState
- PendingChoice
- RewardCargo
- bounded DecisionTrace

### 12.3 상태 기계

~~~text
CREATING
  ├─ manual → ACTIVE_WAITING_INPUT ↔ ADVANCING
  └─ auto → RUNNING → 행동별 확정/전투 재생 확인 → CLAIMABLE → SIMULATING(확정 결과 정산)

ADVANCING
  ├─ ACTIVE_WAITING_INPUT
  ├─ PENDING_ENCOUNTER_CHOICE
  ├─ PENDING_EVENT_CHOICE
  ├─ PENDING_SETTLEMENT
  └─ FAILED

PENDING_*_CHOICE → ADVANCING
SIMULATING → PENDING_SETTLEMENT | FAILED_RETRYABLE
PENDING_SETTLEMENT → SETTLING → COMPLETED
SETTLING → SETTLEMENT_BLOCKED | COMPLETED
~~~

불변식:

- terminal 상태에서 새로운 탐험 행동을 받지 않는다. 종료 후 남은 전투 재생 ACK·결과 조회·정산은 별도 허용 경계다.
- 수동 입력은 ACTIVE_WAITING_INPUT 또는 해당 PENDING choice에서만 받는다.
- 상태를 변경해 commit한 요청은 해당 도메인 version을 1 증가시킨다. 조회·중복 확인·대기 중 AUTO_STEP처럼 상태가 바뀌지 않은 성공 응답은 version을 올리지 않는다.
- PENDING_SETTLEMENT 뒤 simulation 상태를 바꾸지 않는다.
- business workflow에는 StateComponent 대신 서버 property와 guarded transition을 쓴다.

### 12.4 Run command

| command key | 사전 조건 | 결과 |
|---|---|---|
| MOVE_PARTY | 연결 edge, 행동권, 보급 | 위치·보급·흔적·인텔 |
| USE_NODE | 현재 node 기능 | node behavior |
| REST | rest node, 이용 가능 | 회복·보급·port |
| IDLE | AI 소대만(플레이어 수동 판 거부) | gauge만 (2026-10-25, `WAIT` 폐지) |
| AMBUSH | 행동권 | 체력 5 회복·다른 탐험대와의 감지 비교 +10·보급 −4 |
| RECON | 행동권 | 위험 해골 감지 +10(노드 한정)·보급 −4 (2026-10-25, `REMOVE_TRACE` 폐지 → `MOVE_PARTY` `\|ERASE_TRACE`) |
| ENCOUNTER_CHOICE | pending encounter | 공격·협력·후퇴 |
| EVENT_CHOICE | pending event | 선택 결과 |
| EMERGENCY_ESCAPE | 탈출 조건 | 보전율·retire |
| ADVANCE_TICK | active | gauge·만료·환경 |
| RESOLVE_AI | AI ready | AI command |
| OPEN_REST_PORTS | open tick | port 활성 |
| CLOSE_DUNGEON | timeout | 남은 팀 retire |
| RESOLVE_BOSS_TICK | boss active | combat delta |
| ACK_BATTLE_REPLAY | 소유 run·version·pendingBattle ID 일치 | 전투 대기 참조 해제, 결과 재적용 없음 |
| AUTO_LOAD | 소유 job ID·squadId 일치 | 저장된 자동 상태 또는 인계된 수동 Run 조회 |
| AUTO_STEP | RUNNING, 미확인 전투 없음, 서버 다음 행동 시각 경과 | 일반 행동은 서버 메모리 반영 후 공개, 종료는 즉시 저장 확인 후 공개 |
| AUTO_ACK_REPLAY | 현재 미확인 battleId 일치 | 확인 위치 저장 후 다음 전투·인계·정산으로 진행 |
| AUTO_TAKEOVER | 다른 활성 수동 Run 없음 | 전투 확인 대기 예약 또는 미종료 Run 원자 인계 |

action type은 허용 목록으로 dispatch한다. client가 보낸 함수명, 비용, 결과를 사용하지 않는다.

### 12.5 AdvanceUntilStop

~~~text
validate external command
apply command
while steps < MaxStepsPerChunk:
  collect ready parties in stable order
  resolve system/AI action
  apply environment pipeline
  append compact events
  if user choice, combat presentation, settlement, terminal:
    break
return delta + version
~~~

무제한 while은 금지한다. 남은 계산은 다음 frame/chunk에서 계속한다. 자동 claim에도 최대 tick과 최대 combat duration을 둔다.

전역 틱 중 최초 침략 생성의 충돌 전투가 실패하면 행동 선택자는 `ok=false`와 원래 오류 코드를 반환하고, `AdvanceUntilStop`은 이를 `USER_CHOICE`나 정상 종료로 바꾸지 않는다. 수동 명령의 게이지 준비·`RESOLVE_BOSS_TICK`·명령 후 환경 갱신도 같은 실패를 전달하여 `ApplyCommand`의 작업 복사본을 게시하지 않는다. 자동 batch/live 진행은 선택 실패를 단계 실패로 전달한다. 정상 NPC 패배와 수동 전투 재생 대기는 오류와 구분한다.

### 12.6 Node behavior

| node type | 처리 |
|---|---|
| Monster | 등급·테마 풀에서 다수 몬스터를 구성하고 20Hz headless combat으로 판정 |
| Farming | stage 채집, 현장 이동 중 trap 하위 사건, depletion |
| Rest | HP·보급 회복, port |
| Event | DataSet choice와 result rule |
| Boss | 참가 팀, boss combat, gate/escape |

공통 진입 순서:

1. node와 party 상태 확인
2. 이동 완료 시 arrival trace interpretation 및 proximity sensing 반영
3. 행동 비용 예약
4. behavior handler 실행
5. compact event
6. derived state와 AI cache 갱신

### 12.7 encounter·retreat·alliance

- 같은 node/edge 조건에서 encounter를 연다.
- 각 팀은 ATTACK, COOPERATE, RETREAT 중 하나를 선택한다.
- choice matrix는 DataSet rule로 처리한다.
- retreat는 speed, injury, terrain, tracking을 integer 수식으로 계산한다.
- alliance는 party IDs, 시작·종료 tick, 공유 정보 범위만 가진다.
- alliance expiry, betrayal, boss end를 event로 남긴다.

### 12.8 trace·arrival intel·proximity sensing

- 파티의 정보 상태는 `rivalIntelByPartyId`에 viewer-scoped로 저장되며, 타 파티의 실제 미감지 위치를 클라이언트에 공개하지 않는다.
- 미발견 node type 및 미감지 rival 위치는 Client projection/replay에서 엄격히 차단한다.
- TraceState는 owner, node, fromNodeId, toNodeId, strength, expiresAtTick을 가진다.
- 노드 도착 시 자동 흔적 해석 결과는 tier 및 upgrade 규칙에 따라 기록된다.
- 동일/인접 노드 접근 시 viewer→target 독립 Sense 비교로 위치 감지(proximity)를 갱신하며 거리 2 이상 이탈 시 즉시 제거된다.
- trace 제거 결과와 정보 공개 범위를 event에 남긴다.

### 12.9 환경

`ManualExplorationRunDomainLogic.AdvanceDungeonTick`의 순서는 다음과 같다.

~~~text
신규 공유 보스전이 살아 있으면 Run 시계는 `SharedBossClockSupportLogic` 하나다. 전투 50ms마다 모든 활성 보스를 한 스텝만 진행하고, 1000ms마다 `elapsedTicks`를 1만 올린다. 참가자 수나 보스 수로 틱을 더하지 않는다. 활성 보스가 없으면 아래 입력 기반 진행을 유지한다.

elapsedTicks + 1
→ UpdateDungeonGlobalClocks (폐쇄·보스 세션 시계, 실패 또는 TIMEOUT이면 즉시 반환)
→ UpdateEarthquake (구버전 임시 간선 폐쇄 만료 → 경고 구역 HP 감소·붕괴 → 폐쇄 노드 잔류 소대 밀어내기)
→ HiddenBossAltarDomainLogic.AdvanceSummon (실패 시 즉시 반환)
→ 활동 가능 소대 게이지 충전
→ 소대 기동력·이벤트 효과 만료
→ 교전 중이 아닌 히든/차원 침략자 보스 게이지 충전
→ DimensionalInvasionDomainLogic.Advance
~~~

`ManualExplorationEnvironmentDomainLogic.UpdateEnvironment`는 상대 정보 만료 → 던전 공용 시계 → 지진 → 안개 → 환경 흔적 만료 → 히든 보스 환경 처리 → 차원 침략 순서다. 침략은 탐험당 5%(현재 `INVASION_CHANCE_BP=0`으로 비활성)로 초반 1~20틱에 시작한다. 시작 시 일반 보스를 처치 처리 없이 철수시키고 중앙 포트를 개방하며 휴식 포트 시각은 유지한다. 자연 확산은 `invasionNextSpreadTick`마다 40틱 이상 침식된 노드의 미침식 이웃을 수집하고 고정 노드 순서의 1칸만 적용한다. 같은 호출의 연쇄 확산은 없으며 소환·이동 노드는 즉시 침식된다. 선택 필드가 없는 구형 Run은 현재 틱+40만 보충하고 기존 침식 시각·HP·진행 기록·영수증을 보존한다.

공용 시계의 폐쇄 퇴장 실패는 환경/던전 틱 호출자에 그대로 반환한다. `SupportApplyDungeonClosureTimeout`·`UpdateClosureClock`는 결과 table을 반환하며 실패를 정상 `TIMEOUT`으로 확정하지 않는다. 명령 처리의 `ApplyExhaustionIfNeeded`도 결과 table을 반환하고 실패 시 명령 확정을 중단한다. 기존 권위 시계 RAM 원복과 작업 복사본 성공 게시 경계를 사용하며 DB 저장 호출·스키마는 추가하지 않는다.

침식은 불변 `frozenNodeLayout`을 수정하지 않고 `GetNodeForRun`의 `MONSTER` 기능으로 덮어쓴다. 침식된 노드의 자원·휴식·사건·탈출 기능은 사라지며 보스 처치 후에도 확산한다. 폐쇄 제한시간과 침략 시작·침식 시계는 독립적이다. 플레이어 이동 왜곡은 없으며, 게이지 대기·시뮬레이션 중 차원 침략자 보스 전투가 열리면 대기 명령 실행보다 `REPLAY` 정지점을 우선한다.

## 13. 자동 탐험 AI

Run AI는 ServerOnly pure decision layer다. 물리 Entity AIComponent와 노드 그래프 전략 AI를 구분한다.

### 13.1 Blackboard

- tick, 위치, 보급, HP, 부상
- 발견 node/edge
- boss까지 최단 비용
- escape port
- alliance/trace
- directive
- forced rule 결과

Blackboard는 읽기 복사본이며 evaluator가 Run state를 직접 변경하지 않는다.

### 13.2 결정 pipeline

~~~text
ForcedRuleChain
→ CandidateGenerator
→ DijkstraPathfinder
→ NodeUtilityScorer
→ DirectiveModifier
→ Survival/Risk penalty
→ BossProximity specification
→ stable TieBreaker
→ Run command + DecisionTrace
~~~

강제 규칙:

- 즉시 사망 위험이면 escape/rest 우선
- supply 0이면 비용 이동 금지
- terminal/pending choice면 새 후보 금지
- 유일한 port가 곧 닫히면 survival 우선

DecisionTrace는 상위 K 후보, forced rule, score breakdown, tie-break 이유만 보존한다.

`AutoExplorationDecisionLogic.TickStrategyPlan`은 한 소대의 한 번의 판단 동안 간선 인덱스와 출발 노드 기준 경로 테이블을 공유합니다. `FinishBtTick`은 명령과 진단을 확정한 뒤 `ClearDecisionCaches`로 판단용 캐시를 폐기하며, 이후 조우와 다음 소대의 경로 조회는 현재 위치·상태·통로를 기준으로 계산합니다. 이 캐시 정리 자체는 전략 목표를 삭제하지 않습니다. 다만 수동 탐험 라이벌의 `SupportTryReuseNpcStrategyObjective`는 pending 객체가 있으면 목표를 지우고 전체 전략을 재평가하며, 현재 정상 초기화·명령 적용 뒤의 `{kind="NONE"}`도 차단합니다. 이 조건만 완화하면 미발견 경로·생존 판단을 건너뛸 수 있으므로 목표 재사용 활성화는 별도 보류 사항입니다.

수동 탐험 라이벌의 `SupportAdvanceNpcPartyStep → SupportNormalizeNpcStrategyDecision → ApplyCommand` 경로는 `USE_CENTRAL_GATE`·`OPEN_REST_PORTS`·`EMERGENCY_ESCAPE`·`ROUT`·`AMBUSH`를 그대로 전달하고, `ENCOUNTER_CHOICE`는 선택 인자까지 유지합니다. 이 명령들은 잔류 `nodeId`·`targetNodeId` 때문에 이동이나 대기로 바뀌지 않으며 이전 이동 목표를 지웁니다. `MOVE_PARTY`는 인접 첫걸음으로 변환하고, 플레이어 버튼이 없는 `REST`·`USE_NODE`와 남은 `WAIT`·첫걸음 없는 이동은 계속 이동(`SupportNpcKeepMovingCommand`)으로 바꿉니다(2026-10-24, 열린 통로가 없을 때만 `WAIT`). NPC의 종료는 플레이어가 계속 ACTIVE인 탐험 전체를 종료시키지 않습니다. 검증 범위와 재검토 조건은 [NPC 명령 정규화 완료 기록](../../Archive/Operations/20261008/Reviews/2026-09-13/NPC_Command_Normalization_Review_20260913.md)에 있습니다.

## 14. 전투

전투의 상위 요약은 [GDD §5](../GameDesignDocument.md#5-전투와-결과-정산-요약), 게임 규칙은 [부록 10 §6.10](10_Dungeon_Exploration_Details.md#610-전투-시스템-서버-육각-칸-판정--클라이언트-보드-재생), 데이터는 [부록 13](13_Skill_Equipment_Master_Data.md)·[부록 14](14_Monster_Event_Master_Data.md), UI는 [부록 16 §8](16_UI_Implementation_Spec.md#8-전투-화면), 요청·좌표·MP·리플레이 계약은 [부록 17](17_Runtime_Implementation_Contract.md)에 둔다. 이 절은 실제 실행 순서와 기술 경계를 설명하고, §14.11에 최초 외부 참고 분석을 보존한다.

현재 신규 전투의 규칙 버전은 `placement-hex-56-rival-loadout-v13`, 리플레이 스키마는 2다. v11·v12·v13 기록은 저장된 cue를 재생하며 지원 목록 밖의 규칙 버전은 결과만 표시한다. 이전 기록을 현재 규칙으로 재시뮬레이션하거나 다시 정산하지 않는다. 장착 정보가 있는 소대는 실제 액티브 로드아웃만 사용하고 장착 액티브가 없으면 기본 공격으로 진행한다. 장착 정보가 없는 구형 입력만 직업 기본 스킬 fallback을 유지한다.

### 14.1 서버 권위 전투와 클라이언트 재생

권위 전투는 §14.3의 20Hz headless step이다. 서버는 snapshot과 명령을 계산해 bounded combat event log와 결과를 만들고, 클라이언트는 이를 56칸 보드의 UI 아바타·몬스터 배우로 재생할 뿐 HP·명중·보상을 판정하지 않는다.

다음 파이프라인은 향후 직접 조작형 전투를 별도 콘텐츠로 승인했을 때만 적용한다.

~~~text
custom AttackComponent
  → Attack / AttackFast / AttackFrom
  → HitComponent.IsHitTarget / OnHit
  → HitEvent
  → HP·shield·status·death
  → Client VFX/SFX/camera cue
~~~

- 직접 조작 전투의 Player HP는 PlayerComponent.Hp/MaxHp를 사용한다.
- 직접 조작 전투의 Monster HP는 custom Server-authoritative Component를 사용한다.
- UI가 보낸 damage를 적용하지 않는다.
- 직접 조작 전투는 Attack→Hit pipeline을 우회해 HP만 직접 차감하지 않는다.
- native override에는 부모 선언과 맞지 않는 @ExecSpace를 추가하지 않는다.

### 14.2 Entity 구성

아래 Entity 구성은 직접 조작형 확장 전투용이다. 현재 탐험 전투는 Entity를 대량 spawn하지 않고 snapshot table/Struct로 계산한 뒤 이벤트를 재생한다.

| Script | 역할 |
|---|---|
| DungeonCombatControllerComponent | map-root 전투 수명·승패·cue |
| CombatantComponent | team, stats snapshot, action state |
| DungeonAttackComponent | damage, crit, hit count |
| DungeonHitComponent | target filter, shield, HitEvent |
| StatusEffectComponent | buff/debuff 중첩·만료 |
| ProjectileComponent | 이동·수명·충돌·공격 |
| AIComponent | live monster tree |

### 14.3 step과 budget

- headless combat은 20Hz, stepMs = 50이다.
- 전투 기준 공간은 7행 × 8열의 56칸 육각 보드다.
- live 공유 보스의 `OnUpdate(delta)`는 시간 누적과 단일 타이머 예약만 수행한다. `ScheduleSharedBossFrame`은 `PersistenceHooksLogic.TryAccountOperation`을 통해 기존 직렬화 경계를 사용하고 `UpdateSharedBossFrame`이 Run을 재검증·진행한다. 공유 시계의 NPC 일반 전투도 양보할 수 있으며, 계정당 작업은 하나다. 새 프레임의 `pendingMs`와 수락한 `combatDebtMs`를 구분하고 완료 전 부분 replay를 게시하지 않는다. 네이티브 OnUpdate 안에서는 wait하지 않는다.
- 밀린 step을 한 frame에 무한 처리하지 않는다. 대기한 시뮬레이션은 FIFO로 다음 프레임의 실행 기회를 받고, 미사용 기회는 콜백 재개 여유(기본 250ms) 뒤 해제한다. 보스 자동 참가가 이미 실행 중인 Run 시계나 네이티브 프레임을 재진입해 완료까지 계산하지 않는다.
- `AI_DECISION_INTERVAL_MS=500`, 일반 상한 1,800틱(90초), 보스 상한 2,400틱(120초)이며 시간 초과는 `TIMEOUT_WINNER=MONSTER`로 처리한다.

headless 실행 순서(`HeadlessCombatLogic:RunBattleTickLoop`):

1. `AdvanceTick`: 상태 틱 → MP 자연 회복·기존 고유 버프 만료·재생 → 보호막 만료 → 구형 몬스터 시간 효과 → 몬스터 v2 예약 효과·장판·장애물 만료 → 장착한 일반 고유스킬 효과 → 예약 투사체 착탄.
2. `EvaluateWinner`: 사망 반영 후 생존 팀 판정.
3. 행동 시점이면 안정된 유닛 순서로 `StepUnits`, 이후 `EvaluateWinner`가 사망을 반영하고 같은 틱의 승패를 판정한다. 한 팀이 전멸하면 그 틱에서 종료하며 이후 예약 효과를 실행하지 않는다. 양 팀 전멸 시 기존 MONSTER 우선 판정은 유지한다.
4. 양 팀이 생존한 경우에만 `FindNextRelevantBattleTick`으로 다음 필요한 틱에 진행. 상한 도달 시 `TIMEOUT_WINNER` 적용 후 END cue와 결과 조립.

시간 단위는 고정 50ms지만 비어 있는 틱을 전부 순회하지 않는다. 모든 유닛의 효과를 모아 동시 적용하는 별도 intent 큐는 현재 실행 순서가 아니다. 보드·행동·MP의 상세 경계는 [부록 17](17_Runtime_Implementation_Contract.md)을 따른다.

`UniqueSkillEvolutionCombatLogic:FindNextRelevantTick`은 유닛이 소유한 예약 타격, 주기 회복·피해, 영역·연결·표식 및 상태 만료의 다음 시각을 읽기 전용으로 계산한다. 몬스터 스킬은 `MonsterSkillV2CombatLogic:FindNextTick` 하나가 대상 소유 지속 피해의 다음 발동/만료·회복 감소 종료·조건부 패시브와 시전자 예약 피해·장판·표식·바위 만료를 함께 계산한다. `HeadlessCombatLogic:FindNextRelevantBattleTick`은 이를 기존 행동·상태·보호막·투사체·MP 자연 회복 시각과 비교한다. 구형 입력도 전투용 사본에서 같은 실행 규칙으로 정규화하며 캐릭터·창고 및 동결 modifier 원본을 수정하지 않는다. 대상 소유 지속 피해를 먼저 처리하고 모든 유닛의 시전자 예약 피해를 처리한 뒤 표식을 만료시켜 마지막 지속 피해와 기존 이벤트 순서를 보존한다. 같은 시간 처리를 V1/V2로 중복 호출하지 않는다. V1 중계 메서드와 V2의 단순 공통 연산 중계를 제거했다. 피해·치유·상태·대상 연산은 `CombatSkillPrimitiveLogic`을 직접 호출하며 별도 미사용 피해 계산기를 두지 않는다. 공유 보스 추가 합류도 `MonsterSkillV2CombatLogic.Initialize`로 새 대원만 한 번 초기화한다. 일반 전투와 추가 합류 모두 상시 고유스킬 보정이 끝난 뒤 V2 기준 스탯을 기록한다. 재시전으로 교체되거나 완료된 일정·사망한 소유자의 일정은 기존 규칙에 따라 처리하며 활성 시간 효과가 없는 유닛은 추가 폴링을 만들지 않는다.

### 14.4 행동 상태

~~~text
IDLE → MOVING | WINDUP
WINDUP → RESOLVING → RECOVERY → IDLE
ANY_NON_DEAD → STUNNED → IDLE/허용 복귀
ANY → DEAD
~~~

DEAD는 terminal이다. `StepUnits`는 유닛별 행동 직전에 `alive`와 `hp > 0`을 함께 확인하므로, 같은 틱의 앞선 공격으로 HP가 0이 된 유닛은 사망 플래그 갱신 전이라도 예약 행동을 실행하지 않는다. 유닛별로 기절 → 진행 중 선딜 → 회복 → 쿨다운 → 이동 상태 → 새 행동 결정을 처리한다. 회복·쿨다운 중에도 조건부 이동이 가능하며, 새 행동 결정의 MP 고유 스킬 발동은 일반 공격·스킬 선택보다 먼저 검사한다. 예약 효과의 생존·사거리 검사는 실제 effect 경로를 따르며, 효과 전체를 death resolution 직전까지 모아 동시 적용한다고 가정하지 않는다.

### 14.5 target selection

이동 목표는 `HeadlessCombatEngagementLogic`이 도발 락과 육각 거리의 최근접 적을 해석한다. 아군 도발 락은 공격 사거리 안의 대상일 때 적용하며, 최근접 거리 동률은 안정된 유닛 입력 순서로 결정한다. 실제 스킬 후보는 `HeadlessCombatTargetSelectionLogic`과 `CombatColliderLogic`이 팀·생존·사거리·선택 규칙을 검증한다. 원거리 이동 목표와 공격 가능한 후보를 같은 목록으로 가정하지 않는다. 지원 규칙 이름은 해당 로직·카탈로그를 따르며 구현에 없는 `HIGHEST_THREAT`를 문서 목록만 보고 추가하지 않는다.

### 14.6 Live AI와 animation (직접 조작형 확장 시)

다음은 §14.1의 후속 직접 조작형 전투에만 해당한다. 현재 headless 보드는 이 Native BT·이동 파이프라인을 사용하지 않는다.

- AIComponent.IsLegacy = false와 Server authority를 기준으로 한다.
- SelectorNode, SequenceNode, custom leaf를 사용한다.
- code-built tree와 .behaviourtree asset 중 하나를 선택한다.
- custom movement가 velocity를 소유하면 AIChase/AIWander와 충돌하지 않게 한다.
- StateComponent, ActionSheet, avatar action mapping을 함께 검증한다.

### 14.7 skill/effect

현재 효과는 `CombatEffectData`와 카탈로그가 검증한 effect table을 `HeadlessCombatEffectLogic`의 명시적 kind 분기로 처리한다. 일반 피해·회복·보호막·상태·도발·투사체와 반복/분기 효과의 실제 허용 종류는 코드·카탈로그가 정본이다. 성장용 `SkillData.kind`와 별도의 `EffectIntent` 동시 적용 큐가 있다고 가정하지 않는다. 배치 전투에서 위치 변경·넉백 효과는 비활성이다. MP 고유 스킬의 피해는 `PlacementCombatManaLogic:ExecuteDamage`가 같은 `HeadlessCombatEffectLogic:ApplyEffect` 경로를 호출해 계산한다. 자기 버프·약화·패시브는 `PlacementCombatManaLogic`의 해당 처리 경로를 따른다.

### 14.8 피해 수식

~~~text
raw = basePower × attackerScale
mitigated = defenseRule(raw, defense)
elementAdjusted = applyElement(mitigated, elementTable)
criticalAdjusted = crit ? applyCrit(...) : value
shieldAbsorb = min(shield, criticalAdjusted)
hpDamage = max(0, criticalAdjusted - shieldAbsorb)
~~~

모든 단계는 integer 고정소수점과 명시적 clamp/round를 사용한다. evade/crit draw는 PRNG address와 함께 기록한다.

### 14.9 status와 shield

현재 headless 전투는 유닛 table의 상태·보호막 목록을 서버 틱과 `HeadlessCombatEffectLogic` 계열에서 처리한다. 아래 Native Component 구성은 §14.1의 후속 직접 조작형 전투 설계이며, 현재 보드가 이 컴포넌트들을 사용한다는 뜻이 아니다.

- custom StatusEffectComponent와 HitComponent로 구현한다.
- status: key, sourceId, magnitude, stackCount, expiresAtTick
- stack policy: REPLACE, REFRESH, ADD_STACK, MAX_MAGNITUDE
- shield: sourceId, remaining, priority, expiresAtTick
- 상태마다 Timer를 만들지 않고 controller의 단일 update에서 처리한다.

### 14.10 projectile

현재 headless 투사체는 예약 착탄 틱과 `landingCell`로 판정한다. 보드 프레젠터는 확정 공격·피해를 표시하며 기존 횡스크롤 투사체 이동 경로는 사용하지 않는다.

아래 Body 없는 projectile model은 §14.1의 후속 직접 조작형 전투에만 적용한다:

~~~text
Transform + SpriteRenderer + ProjectileComponent + Attack
→ SpawnByModelId(modelId, uniqueName, pos, self.Entity.CurrentMap)
→ ServerOnly OnUpdate(delta) Translate
→ distance check 또는 Trigger
→ AttackFrom/Attack
→ hit/maxLifetime에서 Destroy
~~~

parent nil은 금지한다. VFX는 ClientOnly, 판정은 ServerOnly다.

### 14.11 최초 Auto Battler 참고 분석 (2026-08-31 이력)

다음은 전투 교체 문서에 있던 외부 저장소 분석을 옮긴 기록이다. 외부 원본의 맵·BT·스킬·투사체 설명이며 현재 프로젝트의 구현 계약이 아니다. 현행 계약은 §14.1~14.10과 부록 17에서 확인하되 실제 코드와 다르면 코드를 우선한다. 현재 MP 고유 스킬 경로에는 `MANA_SEAL`·대상·사거리 사전 검사와 실제 피해 처리가 구현되어 있으나, 이를 아래 외부 스킬 시스템이나 원본 시너지·경제·전체 스킬의 완전한 이식으로 해석하지 않는다. 기존 출처를 보존한 것이며 이번 통합에서 외부 저장소나 라이선스를 새로 검증한 결과는 아니다.

#### 14.11.1 전장

- `Arena.map`과 `Lobby.map`은 `TileMapMode=1`, 즉 RectTile 기반이다.
- 전투 타일은 `Zone`, `type`, `horizontalNum`, `verticalNum`을 가진다.
- 경로 계산은 타일 좌표를 노드 좌표로 변환하고 여섯 이웃 방향을 탐색한다.
- 유닛은 현재 타일과 다음 타일을 관리하며, 점유된 칸을 고려해 경로를 선택한다.

근거:

- [`TileComponent_New.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/TileComponent_New.mlua)
- [`BTLogic_New.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/System/BTLogic_New.mlua)

#### 14.11.2 유닛 행동 트리

`UnitAIWanderComponent`는 런타임에 다음 트리를 만든다.

```text
Sequence(root)
├─ Selector(Target)
│  └─ TargetCheck
└─ Selector(Behavior)
   ├─ SkillCheck
   ├─ MoveCheck
   └─ AttackCheck
```

따라서 한 판단 주기 안에서 대상이 먼저 확보되어야 하며, 행동은 스킬, 이동, 일반 공격 순서로 평가된다.

근거: [`UnitAIWanderComponent.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/01_UnitComponent/UnitAIWanderComponent.mlua)

#### 14.11.3 대상 선택

- 대상 확인 기본 주기는 소스상 0.5초다.
- 기존 대상이 죽었거나 공격 불가·무적 상태이거나 유효 타일을 잃으면 대상을 해제한다.
- 기본 규칙은 가장 가까운 공격 가능 적 선택이다.
- 특수 시너지에 따른 HP·마법 저항력 기반 대상 규칙도 존재하지만 이번 범위에서는 도입하지 않는다.

근거: [`TargetCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/TargetCheck.mlua)

#### 14.11.4 스킬, 이동, 일반 공격

- `SkillCheck`: 유효 대상, 최대 MP 초과가 아닌 최대 MP 도달, 최대 MP가 0이 아님, 기절·침묵이 아님, 스킬 사거리 이내일 때 스킬을 실행한다.
- `MoveCheck`: MP가 가득 찬 경우 스킬 사거리, 그 외에는 일반 공격 사거리를 기준으로 이동 필요 여부를 판단한다. 경로가 있으면 다음 한 칸을 선택한다.
- `AttackCheck`: 대상이 일반 공격 사거리 안에 있고 기절·무장 해제가 아니면 공격한다. 조건을 만족하면 MP도 얻는다.

근거:

- [`SkillCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/SkillCheck.mlua)
- [`MoveCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/MoveCheck.mlua)
- [`AttackCheck.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/BT/AttackCheck.mlua)

#### 14.11.5 투사체와 종료

- 참고 투사체는 목표를 추적하며 0.01초 반복 타이머로 이동한다.
- 목표가 사라지거나 죽거나 전투가 끝나면 투사체를 종료한다.
- 목표와의 거리가 0.5 이하가 되면 공격 컴포넌트에 피해 처리를 위임한다.
- 10초가 지나면 강제로 종료한다.
- `GameManager`는 Setting, Battle, Clean 등의 단계를 진행하며, 한쪽 유닛 수가 0이 되면 결과를 정한다.

근거:

- [`AProjectileInfo.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Unit/00_ProjectileComponent/AProjectileInfo.mlua)
- [`GameManager.mlua`](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler/RootDesk/MyDesk/InGame/Managers/GameManager.mlua)

#### 14.11.6 참고 출처 기록

최초 분석 대상은 [MSW-Git/MSWRemake의 고정 커밋 `373805e11`](https://github.com/MSW-Git/MSWRemake/tree/373805e11fbb3485230f2ffccf8e25d2160cbe2f/%5BRemake%5D%20Maple%20Auto%20Battler)이다. 당시 문서의 [라이선스 참조](https://github.com/MSW-Git/MSWRemake/blob/373805e11fbb3485230f2ffccf8e25d2160cbe2f/LICENSE)도 보존한다. 원본 코드·에셋의 사용 범위나 라이선스를 이번 문서 동기화로 새 검증했다고 주장하지 않는다. 통합 전 제안 전문과 수정 이력은 `e3756f1b`의 `Docs/Combat_System_Replacement_Detailed.md` Git 기록에 남아 있다.

## 15. 보상·성장·보고서

### 15.1 drop

공식 DropTableResolver package를 우선 검토한다. sample의 client 지급은 서버 권위로 바꾸고 결정성이 필요하면 random adapter를 custom integer PRNG로 교체한다.

~~~text
table selection
→ weighted entry
→ min/max quantity
→ luck modifier
→ fractional carry
→ RewardCargoData
~~~

### 15.2 cargo와 retention

Run 중 보상은 RewardCargo에 누적한다. 탈출·전멸·retire 사유에 retention rate를 적용해 RunResultDraftData를 만든 뒤 정산한다.

### 15.3 boss contribution

damage, heal, shield, objective, survival을 ServerOnly pure function으로 합산한다. partyId stable sort를 사용한다.

### 15.4 XP와 level-up

- XP 요구량은 UserDataSet에서 읽는다.
- 여러 level을 올라도 단계별 offer를 만든다.
- 선택이 필요하면 PendingLevelUps에 저장한다.
- 정산은 BLOCKED_USER_CHOICE에서 멈췄다가 재개한다.
- skill slot이 가득 차면 replace/reject를 요구한다.
- coach inheritance와 unique skill은 promotion snapshot을 따른다.

### 15.5 injury·treatment·promotion

Run 결과의 injury fact를 정산에서 CharacterData에 반영한다. 치료·승급은 §10의 deadline/claim 모델을 사용한다.

### 15.6 report

서버는 문장 대신 fact를 저장한다.

~~~json
{
  "code": "BOSS_DEFEATED",
  "tick": 842,
  "actors": ["party-player", "party-npc-02"],
  "values": {"bossId": "boss-forest-01", "contributionBp": 4120},
  "messageKey": "report.boss_defeated"
}
~~~

Client projector가 LocaleDataSet으로 문장을 만든다.

## 16. 정산 상태

~~~text
CREATED
→ APPLY_RETENTION
→ GRANT_INVENTORY
→ GRANT_RESOURCES
→ GRANT_EXPERIENCE
→ CREATE_LEVELUP_OFFERS
→ APPLY_INJURIES
→ UPDATE_HISTORY
→ COMPLETE
~~~

각 step:

~~~text
NOT_STARTED → RUNNING → DONE
                    ├→ FAILED_RETRYABLE
                    └→ BLOCKED_USER_CHOICE
~~~

단계는 도메인 영수증과 계정 UnitOfWork로 재개한다. `settlementId`에서 파생한 업무 ID의 기존 영수증이 있으면 해당 지급을 반복하지 않으며, 원자 저장 실패 시 참여 도메인을 복원한다.

`SettlementRewardSupportLogic.SupportApplyCurrentStage`가 성공한 작업의 단계 완료를 한 곳에서 기록한다. 경험치·부상·기록 작업은 `{ok, code}` 결과로 실패를 전달하며, 작업 미준비·실패·불완전 결과는 완료 표시와 다음 전이를 만들지 않는다. `SettlementLogic.ApplyCurrentStage`는 재화 지급 단계에서만 재화 사본을 읽고 적용 결과를 복원한다. 다른 단계는 자신이 담당하는 도메인만 읽으므로 재화 읽기 실패에 종속되지 않는다. 각 도메인의 영수증 ID와 기존 단계명은 유지한다.

수동·자동 terminal 초안의 다음 키는 `ExplorationSettlementServiceLogic.BuildNextSettlementDraftKey`가 계산한다. 기존 `manual-settlement-draft:`·`auto-settlement-draft:` 접두사와 무리비전/`:rN` 읽기 호환성을 유지한다. 새 초안은 기존 header가 참조하는 초안을 덮어쓰지 않으며, 계정 저장 성공 뒤에만 이전 참조를 삭제한다.

`SettlementLogic.BuildRecoveredWallet`은 확정된 자원 보유량을 그대로 읽고 최종 보존율을 적용한다. 등급 규칙은 구형 자원 점수에서 빠진 광석량을 유도할 때만 사용하며, 이미 기록된 다른 광석량을 다시 계산하지 않는다. 유도에 필요한 등급 규칙이 없으면 빈 wallet을 cargo로 확정하지 않고 정산을 재시도할 수 있게 둔다. 구형 progression item 생성도 필수 등급 규칙의 부재를 빈 목록과 구분한다. `BuildRewardCargo`는 아이템·wallet 생성이 모두 성공한 뒤에만 cargo를 확정한다. 이미 저장된 cargo·영수증은 현행 규칙으로 재계산하지 않는다.

자원 맵의 `ManualRewardSummaryDomainLogic.ValidateRecoveredResources`는 부재와 지원된 무버전/V1/V2를 손상·미지원 데이터와 구분한다. `EnsureRunRecoveredResourcesForRun`은 모든 소대의 검증·변환 준비를 먼저 마친 뒤 V2 맵을 함께 게시하여 부분 변환을 남기지 않는다. 구형 맵의 빠진 광석·희귀 자원 보유량은 `SettlementRewardPolicyLogic.BuildRecoveredWallet`의 기존 점수·개수 규칙으로 확정한 뒤 V2 기본값을 보충한다. `PlayerRunStateComponent.MigrateToCurrent`는 바깥 run의 던전 등급도 전달하며, 기존 `EnsureRunRecoveredResources` 호출 계약과 `SettlementLogic.BuildRecoveredWallet` 공개 진입점은 유지한다. 구형 맵의 추가 필드·처리 이력·원본도 분리 복사해 보존하며, V2의 빠진 기본 필드 보충도 `changed`로 보고해 기존 마이그레이션 저장 경로에 포함한다. 잘못된 맵이나 필요한 등급 규칙의 부재는 로드 게이트에서 실패하고 직접 변경 경계에서도 기본값으로 덮어쓰지 않는다.

`PrepareRunClaim`은 RAM 런과 콜드 정산 초안의 내장 자원에도 같은 경계를 적용한다. 이미 저장된 cargo가 있으면 `ValidateRunRecoveredResources`로 원본 맵만 검증하고 현행 등급 규칙으로 재계산하지 않는다. 새 cargo가 필요한 경우에만 `EnsureRunRecoveredResourcesForRun`으로 구형 보유량을 먼저 준비한다. 실패는 claim 이전에 반환하여 계정 header와 원본 draft를 보존한다.

고정 레이아웃 복구는 `ExplorationFrozenLayoutSupportLogic`에서 저장된 노드 집합과 `graph.nodeOrder`가 중복·누락 없이 일치하는지 확인한다. 신규 세션과 고정 스냅샷은 같은 인접 경로 검사로 행 존재·참조 유효성·중복 및 자기 연결 부재·상호 연결을 검증하며 기존 오류 코드 계열을 유지한다. 잘못된 그래프 shape는 런 메타데이터 게시 전에 실패 결과로 반환한다. 지원 V3의 내장 graph와 구형 nodes/edges 기반 재구성은 현재 카탈로그를 조회하거나 원본을 바꾸지 않는다.

가방 조회·비상 탈출 선택·carried item 정산은 `ManualProgressionCargoSupportLogic.BuildCarriedBagView`의 동일 정규화 사본을 읽는다. bag/order만 복사하고 원본 소대·drop 영수증·구형 아이템 증거를 조회 때문에 바꾸지 않는다. 명시 가방 변경에서만 V1 정규화를 게시하며, 가방이 아예 없는 구버전의 기본값 보충과 손상·미지원 schema/rows/ledger의 거부를 구분한다. 후자는 원본을 빈 가방으로 덮어쓰지 않는다.

`StoreCarriedProgressionItems`는 bag/order와 입력 아이템을 분리해 전체 보상 묶음을 적용한 뒤 성공할 때만 가방과 drop 영수증을 게시한다. 중간 실패는 일부 아이템·영수증·정규화 증거를 남기지 않으며, 같은 묶음을 재시도해도 중복 지급하지 않는다. 빈 묶음은 데이터 변경·카탈로그 조회를 하지 않고, 재료 이름용 전체 성장 카탈로그 사본은 실제 재료가 있는 묶음에서 한 번만 읽는다. `MaterializePendingRewards`는 이 저장 경계를 사용한 뒤 보상 약속을 지우며 전체 소대를 다시 복사하지 않는다. `AppendAuthoredMonsterDropsForBattle`의 공유 보스 아이템 조회는 기존 수령 표식을 읽고 후보 표식만 반환한다. `MaterializeCombatRewards`가 가방 저장 성공 뒤 `sharedBossDropClaimed`를 게시하므로 조회나 저장 실패가 미수령 보상을 소비하지 않는다.

`APPLY_INJURIES`는 부상 카탈로그 확인 실패 시 `CHARACTER_LIFECYCLE_RULE_MISSING`으로 대기하며 다음 단계로 넘어가지 않는다. 회복·확정 부상 행의 적용 표시·대원 저장 전에 카탈로그를 확인하고, 복구 뒤 같은 정산 ID로 재시도한다. 기존 부상 지급 영수증과 PRACTICE의 무부상 처리는 카탈로그 없이도 멱등적으로 완료한다.

`UPDATE_HISTORY`도 새 기록을 추가하기 전에 검증된 보관 규칙을 요구한다. 카탈로그 실패를 `maxEntries=0`으로 저장하지 않고 같은 오류로 대기하여 기존 기록·순번·리플레이 삭제 대기표와 정산 단계를 보존한다. 규칙 복구 뒤 같은 정산 ID로 한 번 기록하며, 이미 존재하는 정산 기록의 중복 확인은 현행 카탈로그를 다시 읽지 않는다.

새 STANDARD 정산의 outcome 보상 규칙이 없으면 `SETTLEMENT_REWARD_MISSING`으로 중단하고 cargo·정산 영수증을 생성하지 않는다. 카탈로그 복구 후 원래 종료 상태에서 재시도하며, 이미 저장된 cargo·지급 영수증은 현재 보상 규칙을 조회하거나 재계산하지 않는다. PRACTICE의 명시 0보상은 유지한다.

## 17. UI

### 17.1 UIGroup

| 용도 | type/order |
|---|---|
| HUD | DefaultType, 1~3 |
| 주요 메뉴 | UIType, 5~7 |
| Popup | 10 |
| Toast | 20 |
| System Modal | 50+ |

루트는 UITransformComponent + UIGroupComponent + CanvasGroupComponent를 쓴다. 내부 묶음은 panel/empty를 사용한다. 모든 .ui는 UIBuilder로 생성·수정하고 write bind로 .mlua UUID binding을 주입한다.

### 17.2 화면 상태

~~~text
CLOSED → LOADING → CONTENT
                 ├→ EMPTY
                 └→ ERROR
CONTENT → SUBMITTING → CONTENT | ERROR
~~~

- 전역 화면 전환은 ClientOnly `UIScreenStateLogic`(현재 layer·screen 소유, `Navigate`)·`UIScreenCoordinatorLogic`(액션 핸들러 등록)·`UITransitionLogic`(비동기 전환 연출)이 담당한다.
- UI 표시/숨김은 Enable을 사용하고 Visible을 사용하지 않는다.
- ButtonClickEvent handler를 저장하고 종료 시 해제한다.
- Timer/Tween/Event를 화면 종료 때 정리한다.
- DefaultShow=false 내부 controller lifecycle을 기대하지 않는다.

### 17.3 화면 목록

현재 제품의 최초 화면은 원정대 운영실이며, 상세 화면 목록과 버튼 명칭은 부록 16을 정식 기준으로 사용한다.

| 화면 영역 | 현재 역할 |
|---|---|
| 원정대 운영실 | 정비하기·탐험하기·이적시장·우편함 등 상위 진입 |
| 정비하기 | 대원·교관(목록/상세/배정/해제)·성장·장비·탐험 편성 프리셋 관리 |
| 탐험하기 | 정규 소대 1개 현황 → 던전 선택 → 수동/자동 방식 선택 |
| 수동 노드맵 | 규모별 그래프, 대원 marker 이동, 발견 정보와 경쟁 소대 표시 |
| 활동·전투 | 자원·유적·이벤트 미니게임과 서버 확정 전투 replay |
| 정산·자동 결과 | 확정 결과 수령, 미확인 전투 우선 재생·재접속 복구와 탐험 지도 복귀. 신규 live 작업은 수동 전환, 기존 비-live 작업만 취소 호환 |
| 전투 리포트 | 서버 확정 자기 소대 통계, 공개된 보스 기여도, 결과 기반 상황 조언 |
| 규칙 도감 | 설정 창 [도감 열기]·전투 리포트 상황 조언 [자세히] 진입, 규칙 주제와 게임 데이터(테마·던전·몬스터·장비·스킬·아이템·상태 효과·사건) 분류 접기/펴기 목록·상세·관련 주제와 원래 화면 복귀. 수동 탐험 [도움말]은 한 화면 도움말 필름(설명 동시 표시) |

캐릭터는 정적 단일 이미지가 아니라 `CostumeManagerComponent + AvatarGUIRendererComponent` 조합으로 표현한다. 기본 Body에 Hair, Face, Cap, Coat/Pants 또는 Longcoat, Glove, Shoes, Cape(일반 망토 또는 날개), 1H/2H Weapon avatar item RUID를 17슬롯 계약에 맞춰 조립하고 `UseCustomEquipOnly = true`로 사용자 외형 유입을 막는다. 편성에서는 전신을, 운영실에서는 같은 조립체를 Mask로 crop한 얼굴 초상으로 표시한다. 전투 replay는 전신 avatar를 재사용하며 권위 판정을 월드 actor 물리에 의존하지 않는다.

대원 기록 외형 선택은 카드를 눌렀을 때 클라이언트의 헤어·얼굴·피부색·귀 모양·얼굴 장식·눈 장식·귀걸이·모자·상의·한벌옷·하의·장갑·신발·망토 독립 인덱스를 변경하고 `PreviewAppearance` 읽기 요청을 보낸다. 좌우 버튼은 후보 페이지만 이동한다. 헤어·눈동자 색은 `variantGroupId`로 같은 스타일의 공식 RUID 변형을 찾으며 선택한 헤어·얼굴 인덱스에 반영한다. 서버는 캐릭터 소유권, 모든 부위 인덱스 범위, `outfitMode`, 보유 날개를 검증한 뒤 `CharacterGenerationCatalogLogic`의 현재 풀로 일회성 17슬롯 외형을 반환하며 저장과 외형 변경권 차감은 수행하지 않는다. 커스터마이즈 미리보기에서는 장착 전투 장비 합성을 제외해 선택한 기본 복장을 그대로 보여 준다. 상의·하의 선택은 `COAT_PANTS`, 한벌옷 선택은 `LONGCOAT` 모드로 전환하며, 일반 망토와 캐시 날개는 동일한 Cape 슬롯에서 날개가 우선한다. 클라이언트는 최신 request id와 일치하는 응답만 받아 RUID를 프리로드한 다음 `AvatarGUIRendererComponent`의 `CostumeManagerComponent`에 적용하므로 빠른 연속 입력의 역순 응답이 이전 미리보기를 덮지 않는다.

캐릭터 생성은 엔진 성별 대신 저장 필드 `appearanceStyle(MASCULINE|FEMININE)`을 사용한다. `AvatarPartPoolData.presentationTag`가 같은 성향이거나 `NEUTRAL`인 파츠만 자동 생성 후보가 되며, 명시적 커스터마이징 인덱스는 전체 풀을 순회해 착용을 제한하지 않는다. 자동 생성은 `outfitSetId`가 있는 상의/한벌옷을 기준으로 같은 세트의 하의·장갑·신발·모자를 우선 해석하지만, 사용자가 직접 바꾼 뒤에는 각 부위 인덱스와 `outfitMode`가 정본이다. `AppearanceCode`에도 모든 독립 부위 인덱스를 포함해 replay 및 저장 재구성에서 선택 결과를 유지한다.

문서에 화면이 나열되어 있다는 사실만으로 구현 완료를 주장하지 않는다. 각 화면은 UIBuilder 검증과 Maker 실제 입력·스크린샷·runtime log를 통과해야 한다.

### 17.4 node graph

- node는 UIBuilder button, edge는 LineGUIRendererComponent로 표현한다.
- 미발견 node type을 Client payload에 넣지 않는다.
- 이동 불가 node interaction을 끈다.
- 그래프를 GridView나 RecycleScrollView로 왜곡하지 않는다.
- `ExplorationJournalPresenterLogic`은 기존 `BuildFootprintSignature`가 달라진 비어 있지 않은 trace의 실제 표식 렌더에서만 `BuildFootprintGeometry`를 계산하고 `RenderFootprintsWithGeometry`·`FootprintLayoutWithGeometry`가 공유한다. 동일 시그니처 호출과 빈 trace는 geometry·장애물 계산을 생략하며, 빈 trace의 표식·받침·플래시·툴팁 정리는 유지한다. `schemaVersion`과 scalar는 충돌 노드가 아니며 잘못된 trace 키의 위치는 기존 좌표 reader의 기본값으로 위임한다. 숨겨진 경로나 서버 원본을 조회하지 않고 geometry를 상태 필드에 보관하지 않아 다음 렌더에서 위치·크기·스킨 변화를 다시 읽는다. 기존 독립 호출 형식과 시그니처·충돌·표식 표현 계약을 유지한다. 실제 메서드 호스트 비교의 4노드·2간선 변경 렌더는 위치 조회 26→8회, 크기 계산 12→8회, 노드 자식 조회 84→56회이며, 동일 시그니처 반복과 첫/정리용 빈 렌더의 위치 4회·크기 4회·자식 28회는 원본과 같다. 이는 서명과 렌더를 별도로 계산하는 최종 설계의 포트 계수이며 Maker 프레임 시간 실측은 아니다.

### 17.5 responsive/accessibility

- SafeArea 계층을 둔다.
- 모바일 touch target은 최소 88 × 88 px을 기준으로 한다.
- PC 상단 시스템 UI 예약 영역을 침범하지 않는다.
- 긴 문장은 BestFit, Ellipsis, preferred height를 검증한다.
- 색만으로 상태를 전달하지 않는다.
- 자동 보장할 수 없는 screen reader/focus order는 수동 검증 항목으로 둔다.

### 17.6 공용 화면 전환·배지·온보딩

- `UITransitionRouteData`에서 활성인 일반 Navigate 액션은 `UITransitionLogic.RequestPopup`의 `PREPARING → CROSS_FADING → IDLE` 경로를 사용합니다. 한 타이머가 이전 루트를 `SCREEN_SWAP_OUT`으로 먼저 물리고 새 루트를 `SCREEN_SWAP_IN`의 delay 뒤 들이는 순차 교체를 구동하며(`CROSS_FADE_BEGIN ... simultaneous=false`), 크기 채널은 루트의 원래 UIScale에 곱한 뒤 해제 때 복원합니다. `fadeGate.<screen>` 포트(`begin`·`pending`·선택 `maxWaitSeconds`·`readyLog`)가 새 화면의 읽기 대기를 알리면 교체를 보류하고, 상한이 있으면 그 시간 뒤 `FADE_GATE_CAPPED`로 진행합니다. L·M·S 크기에 따른 전체 준비 화면 분기는 없습니다. 전환 데이터에 없거나 비활성인 등록 액션(`OPEN_MEMBER_DETAIL`, `OPEN_APPEARANCE` 등)은 즉시 실행한 뒤 `FinishImmediate`에서 진입 준비 모션을 취소하고 현재 루트의 저장된 알파(없으면 1)와 입력을 복원합니다. 명시적 즉시 전리품·도감·탐험 복귀도 같은 완료 처리를 공유합니다. 전환 완료는 소유권 불변식과 `DE-UI TRANSITION_DONE`으로 확인하고 새 Navigate는 `AbortInFlight()`로 이전 소유권을 회수합니다. 전체 일러스트는 별도 `IllustratedLoadingLogic`과 `IllustratedLoadingUI`가 소유합니다. `RequestPopup`/`PreparePopup`와 `Tick`/`TickFrame`의 예외 경계는 준비 중 타이머가 생기기 전이나 프레임 콜백 실패에서도 복구를 실행합니다. 게이트 시작·조회가 실패하면 권한이 해제되었다고 간주하지 않고 등록된 복구 액션(기본 `OPEN_PRODUCT_HOME`)으로 이동합니다. `ObserveTransition`의 진단 및 모션 취소 오류는 입력·알파·타이머 정리를 중단하지 않습니다. 새 화면의 준비 모션 취소가 실패해도 `CaptureFadeRoot`는 기존 보관 알파 또는 즉시 복구와 같은 기본 알파 1·사용 가능한 입력 상태를 목표로 캡처하고 정상 전환 시계를 계속 사용합니다. 권한 게이트가 대기 중이면 새 화면은 여전히 공개하지 않습니다. 즉시 전리품/복귀 경로도 예외 뒤 `ImmediatePresentation`을 해제하고 현재 소유 화면의 입력을 복원하며 같은 라우트를 재실행하지 않습니다.
- 본부의 관리·탐험·우편·목표·이벤트 메뉴는 `NotificationBadgeLogic`이 `GameRequestBridgeNotificationLogic`의 tracked 응답 중 최신 request ID만 수용해 0건 숨김, 주황색 점 표시(본부는 28.6×28.6 테마 이미지, 그 외 기본 배지는 14×14 무광 원), source overwrite 규칙으로 표시한다. 서버 집계는 `NotificationBadgeProjectionLogic`에 분리되며 badge catalog는 DOT-only 부모 graph의 존재성과 비순환성을 검증한다. 이적시장 결과는 별도 GlobalDataStorage market mail이지만 같은 `MailboxUI`의 MARKET 탭에서 읽으므로 시장 버튼이 아니라 우편함 점에 합산한다. 배지는 `HeadquartersUI.ui`의 해당 버튼 아래 `NotificationBadge` 자식으로 오른쪽 위 8px 안쪽에 배치한다. 버튼과 상위 화면의 Enable·CanvasGroup 페이드·렌더 순서를 상속하므로 전환 중에도 버튼과 같은 시점에 사라진다. 별도 좌표 추적·전환 완료 후 숨김은 사용하지 않으며, 기존 `NotificationBadgeGroup.ui`는 자식 없는 비활성 루트다.
- 이벤트·공지 알림은 LiveOpsEventLogic.BuildBoardPayload의 검증된 runtime 캐시를 기존 이벤트 시계에서 변경 시에만 push한다. NotificationBadgeProjectionLogic.ReadBoardSnapshot은 UTC 시각을 한 번 읽으며 LiveOpsBoardProjectionLogic은 이벤트·공지의 모든 행을 그 시각으로 계산한다. 이벤트 상태 계산에는 UtcSchedulePolicyLogic.ResolveStatusAt을 사용해 행마다 현재 시각을 다시 읽지 않는다. 운영 데이터는 기존 300초 reconcile/revision 갱신으로 읽으며 배지 전용 DB 조회·저장을 추가하지 않는다. 일반 우편은 기존 배송·수령·철회 저장 성공 뒤 수신자에게 cached count만 보내고, ACK 실패 뒤에도 확정된 우편의 배지를 유지한다. 클라이언트는 우편·게시판 revision을 비교하여 늦은 응답을 거절한다. 게시판에서 성공적으로 표시한 이벤트·공지 fingerprint만 접속 중 메모리에서 확인 처리한다. 재접속 후에는 다시 확인하며, 열린 게시판의 push 갱신은 추가 GetLiveOps 요청을 하지 않는다.

- 프레젠테이션 에셋은 logical key별 `pcRuid`와 `mobileRuid`를 별도 보유한다. 초기에는 동일 에셋을 쓰며 모바일에서 문제가 확인된 키만 교체한다.
- BGM은 HOME·MANAGEMENT·EXPLORATION·COMBAT·RESULT·SOCIAL·DIALOG·SHOP 의미 상태별 복수 트랙 카탈로그를 사용한다. 재생 시 MANAGEMENT·DIALOG·SOCIAL은 HOME 곡을 끊지 않고 이어 가며, SHOP은 전용 트랙(`MAPLE_SHOP`, 재즈풍 피아노)을 재생한다.
- 첫 온보딩은 시작 즉시 하급 숲 던전·대원 3명 선택 후 수동 탐험, 노드 이동 안내(메시지와 이동 가능한 연결 노드의 테두리, 첫 이동으로 완료), 첫 탐험 종료 대기, 임무 업적에서 첫 탐험 스킬석 수령, 정비에서 목록 첫 번째 대원에게 장착, 자동 본부 복귀, 스카우트 탭 진입, 첫 스카우트 보내기·즉시완료권으로 즉시 완료까지 21단계로 안내한다(2026-10-10, 이전 19단계. 스카우트 단계는 버튼 비활성·슬롯 상태에 따라 `TutorialFlowLogic.IsScoutLessonDone`이 건너뜀). 탐험 화면 설명은 노드 종류별 첫 도착 필름(`ManualNodeGuideLogic` → `FeatureIntroCardLogic.RaiseTrigger` → `HelpOverlayLogic`)으로 나눠 보여 주고, 첫 안내 탐험은 서버가 휴식 노드를 시작 2칸 이내로 옮긴다. 초기 저장 단계는 `ENTER_EXPEDITION`이며 과거 저장 단계 `OPEN_SCOUT`·`RETURN_HOME`·폐지된 스카우트 단계는 `ENTER_EXPEDITION`으로 재개한다. 클릭 자체가 아니라 출정·업적 수령·스킬석 장착 UI의 성공 신호가 단계 완료를 확정한다. TARGET_CLICK의 지연 완료는 flow·step·grantGeneration을 묶은 pending record가 한 번만 소비하며, 교체 클릭·Advance·Skip·reset·End/Begin은 ClearAdvance로 이전 소유권을 해제한다. 타이머 예약 실패 0은 같은 완료 경로로 즉시 정착하고 오래된 콜백은 새 단계나 새 예약을 진행하지 않는다. 기능별 설명은 `HelpOverlayLogic`(? 도움말 필름)이 맡고, 첫 진입 때는 `FeatureIntroCardLogic`(확인 상태 `seenCards`)이 가리킨 같은 필름이 한 번 자동으로 열린다. 강제 튜토리얼은 이 필름과 로딩·전환이 화면을 덮는 동안 숨는다. navigation 완료 뒤에는 비동기 target을 `TUTORIAL_TARGET_RETRY_SECONDS` 간격으로 재확인하되 `TUTORIAL_TARGET_TIMEOUT_SECONDS`를 넘으면 진단 로그만 남기고 현재 단계를 유지한다. 저장과 초기 지급은 `GameRequestBridgeTutorialLogic` → `TutorialProgressSupportLogic` 경계를 사용하며, 모든 응답은 request ID로 상관관계를 확인한다. 서버는 `grantGeneration` 불일치, 이전 step order, terminal 상태 회귀를 저장하지 않는다. generic `Load`의 과거 snapshot도 `TutorialFlowLogic:ShouldApplyLoadedSnapshot()`이 거부한다. 진행 상태와 지급 세대는 Resources aggregate의 `tutorialState`에 저장되어 재접속 시 복원된다. 온보딩 시작 확인(`GrantStarter`)은 더 이상 아이템을 지급하지 않으며, 시작 메소 20,000은 계정 생성(`AccountInitializationLogic`, `STARTING_GOLD`)에서 한 번 준다. 첫 진입 필름 확인(탭해 닫음)은 `RequestMarkIntroCardSeen` → `TutorialProgressSupportLogic.MarkIntroCardSeen`이 같은 `tutorialState.seenCards`에 멱등 저장한다. 운영자 계정 초기화의 TUTORIAL 범위(`OperatorAccountResetScopeLogic`)가 다른 진행을 보존한 채 이 상태(확인한 카드 포함)를 초기화하고 지급 세대를 올리며, PROGRESS·CURRENCY·INVENTORY·ROSTER 범위를 모두 함께 초기화할 때만 첫 탐험 업적 수령 기록·자격도 지운다(2026-10-10 Maker 전용 `tutorialreset` 명령은 폐기했다).

신규 계정은 환영 안내인 대화를 자동 재생하지 않고 기존 튜토리얼로 바로 진행한다. `DungeonDialogUILogic.QueueFirstLoginIntro`는 저장된 `Resources.introPending` 값과 무관하게 자동 대기와 튜토리얼 차단을 해제한다. 해당 저장 필드는 호환성을 위해 유지하며 자동 대화 때문에 추가 저장하지 않는다. 메인 `GuideButton`은 없다. 운영자 콘솔의 Maker 전용 `intro`(별칭 `intro.play`, `introreset`)는 명시적인 점검용 재생만 지원하며 튜토리얼 진행·지급 세대·캐릭터를 초기화하지 않는다.

- `UITransitionRouteData.loadingMode`는 `NONE`/`DATA`/`SCENE`의 호환 필드입니다. 현재 등록 route는 로컬 페이드가 우선하므로 이 필드로 일러스트를 켜거나 팁을 회전시키지 않습니다. `IllustratedLoadingLogic`은 최초 실행 시 5개 테마 중 무작위로, 확정된 수동·자동 탐험 출발 시 선택 테마로 시작합니다. 로딩 배경은 `phoneRuid`(960×540)·`tabletRuid`(1280×720)·원본 `ruid`(1672×941)를 화면 크기에 따라 3단계로 선택한다. 유효 가로폭은 min(ScreenWidth, ScreenHeight×16/9)이며 첫 선택은 1440px 이하 PHONE, 1440px 초과·1840px 미만 TABLET, 1840px 이상 ORIGINAL이다. 표시 중 0.2초마다 크기를 확인하고 약 0.3초 이상 안정된 뒤 PHONE→TABLET는 1560px 초과, TABLET→PHONE은 1320px 미만에서 교체한다. ORIGINAL 승급은 1880px 이상, ORIGINAL에서 축소본으로 전환은 1760px 미만이다(1320px 미만이면 PHONE으로 직접 전환). 새 이미지를 preload한 뒤 교체하며 실패하면 기존 이미지를 유지하고 2초 후 재시도한다. 세션·크기 변경으로 오래된 응답을 무효화하고 팁·진행률·최소 표시시간은 초기화하지 않는다. `LoadingScreenData`의 이미지와 `LoadingTipData`의 COMMON/테마 풀을 읽고 풀부터 50:50으로 선택한 뒤 내부에서 균등하게 한 팁을 고릅니다. 탐험은 이미지 준비 이후 최소 4초와 콘텐츠 완료를 모두 기다리고, 최초 실행에는 인위적 4초 대기가 없습니다. 진행 바는 시간·준비 상태 기반의 연출 진행률이며 실제 다운로드/RPC 완료율이 아닙니다. 준비 전에는 100%를 표시하지 않고 목적지 전환 후 공개하며 실패/30초 timeout에는 오버레이를 해제합니다. 일반 화면의 데이터 로딩은 각 화면 내부의 LoadingOverlay가 맡습니다.
- `AudioCueLogic`은 `AudioCueData`를 통해 cue별 priority·concurrency·cooldown·occupancy·volume·loop 허용 정책을 적용한다. 일회음과 loop를 같은 concurrency group으로 계산하고 shared RUID의 파괴적 선점은 거부한다. cue·그룹·동적 override를 가로질러 최종 RUID별 최소 80ms 간격·최대 3개 점유를 추가 적용한다(`UIPresentationRuleData.AUDIO_RUID_COOLDOWN_MS`·`AUDIO_RUID_MAX_VOICES`). 무음·제한 초과 요청은 선점 전에 거부하며, 부분 그룹 정리로 실제 중단하지 못한 소리도 만료·중단까지 점유에 포함한다. BGM은 `Master × BGM × track × volumePercent / 50`, SFX는 `Master × SFX × cue × volumePercent / 50`로 계산하고 0~1로 제한한다. RUID별 `SoundVolumeData.volumePercent`의 기본값 50은 이전 음량을 유지하며 계정 음량은 `Resources.audioSettings`에 원자적으로 저장한다. 감소 모션은 별도 `Resources.displaySettings`다. 설정 application·클라이언트 persistence·본부 설정 렌더링은 각각 별도 Logic이 소유한다.
- 본부 UI facade는 UUID와 공개 콜백만 유지한다. 내부 화면 전환·상태·히스토리는 `HeadquartersNavigationSupportLogic`, 설정 렌더링(언어·오디오·감소 모션)은 `HeadquartersSettingsSupportLogic`, 이벤트 연결 수명은 `HeadquartersLifecycleSupportLogic`, 챔피언십 상태 문구 조립은 `HeadquartersChampionsPresenterLogic`으로 분리한다.
- 출정 명단·우편·보상 요약·전투 리포트 대원 행·규칙 도감 주제 목록은 UIShell `RecycleScrollView`를 사용한다. 상점 페이지 번호는 `UICenteredPagination`이며 페이지당 상품 슬롯은 6개다.
- 전투 리포트는 `CombatReportProjectorLogic`이 `schemaVersion`, `winner`, `endTick`, `partyStates`와 파티 합계를 읽기 전용 모델로 변환한다. 전투 스냅샷은 `displayName`/`baseName`과 `appearance`를 보존하고, 공개 `partyStates`는 이 값을 대원 행 초상화·이름에 그대로 넘긴다. 이름 필드가 없던 시절에 동결된 진행 중 런은 `PlayerRunStateComponent:ReconcileMemberIdentities()`가 `ManualExplorationApplicationLogic:ManualCommand()` 트랜잭션 안에서 `CharacterDataComponent`의 권위 이름으로 채워 넣으므로, 리포트가 `characterId`로 되돌아가지 않는다. 대원 행 초상화는 `PortraitMask` 안의 oversized `Avatar`를 `PreserveAvatar=None`으로 잘라 맵 노드 파티 HUD와 같은 얼굴을 보이며, 행에 현재 체력은 두지 않는다. 크롭 원본은 `PartyStatusHudPresentationRuleData`이고 `build_combat_report_member_row.cjs`가 행 폭에 맞춰 축소 저작한다. 대원별 출력은 가한 피해·받은 피해·지원량 3개이며, 지원량은 시전자 유효 회복 `healing`과 보호막 제공자 실제 흡수량 `protectionDone`을 합산한다. 지원 막대의 회복·보호막 구간은 파티 전체 지원량을 같은 분모로 사용한다. 행에는 3개 통계의 수치·점유율과 회복·보호막 각각의 수치를 표시하고 하위 점유율은 숨긴다. 보스 기여도는 서버 필드가 없으면 숨기고, 0 합계의 점유율은 0으로 처리한다.
- `RequestSetAudioSettings`와 `RequestSetDisplaySettings`는 각각 `Resources.audioSettings`와 `Resources.displaySettings`만 원자 저장한다. UI는 최종 믹스나 접근성 확정 값을 보내지 않고, 실패 시 서버 snapshot으로 복구한다.
- `UIScreenFocusPresenterLogic:ApplyOwner(screen, rootPath)`는 `UIScreenFocusPolicyData` 행이 있는 화면만 `OWNER_DIM`을 적용한다. 현재 등록은 `COMBAT_REPORT`·`RULE_CODEX`·`DIALOG`·`REWARD_SUMMARY`다. 미등록 화면은 `OpenExclusive()` 기본값이다. 프레젠터는 정책 해석과 dim 경로 결정만 소유하고 실제 적용은 `_UIMotionLogic:Spotlight(dimEntity, dimAlphaBp / 10000, blockDimInput)`에 위임한다. `Spotlight`는 `CanvasGroup`이 있으면 sprite alpha를 1로 두고 group만 정책 alpha까지 페이드하며, 없으면 sprite가 그 alpha를 직접 든다 — 두 채널이 곱해져 요청보다 어두워지지 않는다. 네 모달의 `ScreenRoot/Dim`은 authored `.ui`에 `CanvasGroupComponent`를 갖는다.
- 공식 대화는 `Navigate("OPEN_DIALOG")`만 사용한다. 기본은 단일 초상화 fallback이다. `DialogParticipantData`의 LEFT·RIGHT 완전한 활성 쌍이 선택형 2인 모듈을 켜고 `DialogScriptData.speakerSlot`이 화자를 지정한다. 현재 `INTRO` 두 행은 비활성이며 한쪽만 활성인 설정은 거부한다. `speakerSlot` 열은 기존 `nextScriptId`/`choiceJson`/`enabled` 뒤에 둔다.
- `PowerChangeFeedbackLogic`은 장비·스킬·편성·성장처럼 서버가 매칭 전투력을 바꾼 성공 mutation만 같은 `clientActionId`의 before/after snapshot으로 비차단 토스트를 띄운다. 연속 변경은 pending generation을 교체하고 마지막 성공만 표시하며, mutation 실패·버전 충돌·Bridge 없음·fresh Load 실패·snapshot 디코드 실패는 Pending을 지운다. 편성(`FORMATION_CHANGED`)은 해당 소대 `memberIds`만 합산한다. 클라이언트가 전투력을 재계산하지 않는다. 소대 합산·원인 키 조립은 `PowerChangeFeedbackSupportLogic`이 담당한다.
- `UIPresentationMotionLogic`은 `SCREEN_ENTER`/`POP_IN`/`PRESS`만 소유하고, 대화 초상화 역할과 로컬 패널 흔들림은 `UIPresentationWidgetMotionLogic`에 위임한다. 대상이 실행 중 사라지면 `AbortMotionKey`가 Restore 없이 타이머와 원본 상태를 버린다.
- 그 밖의 모든 UI 모션은 `UIMotionLogic` 하나가 공개 진입점이다. 화면은 `Play(entity, presetId)` 한 줄, 수치 재조정이 필요하면 `PlayTuned(entity, presetId, overrides)`를 쓰고, `.ui` 엔티티에 `UIMotionComponent`를 붙이면 진입·닫기 모션이 코드 없이 붙는다. 수치는 전부 `UIMotionPresetData`(preset)와 `UIMotionColorData`(모션 자체 색)가 소유하며 코드에 재생 상수를 두지 않는다. 카탈로그는 채널·easing 화이트리스트와 범위를 fail-closed 검증하고 코드가 이름으로 참조하는 preset이 빠지면 publish 자체를 거부한다. 프레임 적용은 `UIMotionRunnerSupportLogic`, 다단·stagger·카운트업은 `UIMotionSequenceSupportLogic`, 화면 전환의 준비·순차 교체는 `UITransitionLogic`, 전환 활동 상태는 `UITransitionStatusLogic`, 배너·스킬 카드·보상 폭죽 오버레이는 `UIMotionOverlayPresenterLogic`이 소유한다. Runner는 preset이 선언한 채널만 캡처·복원하므로 모션 중 일어난 무관한 레이아웃 변경을 덮어쓰지 않고, alpha는 `alphaBase`(현재 alpha가 0이면 1)에 곱해 이전 hide가 이후 fade를 0에 고정하지 못하게 한다. ALPHA 채널 preset인데 대상에 `CanvasGroup`도 sprite alpha 경로도 없으면 조용히 넘기지 않고 entity+preset당 1회 `DE-UI MOTION_ALPHA_CHANNEL_UNCARRIED`를 남긴다. stagger 슬롯의 계산된 delay는 카탈로그의 단일 권위 `MaxDelaySeconds()`로 클램프하고 초과 시 `DE-UI MOTION_STAGGER_DELAY_CLAMPED`를 남긴다(캐스케이드 전체를 중단하지 않는다). `reducedMotion`이면 타이머 없이 종료 상태로 즉시 정착한다. 보상 폭죽은 화면 전환 뒤에서 소모되지 않도록 `IsScreenCovered()`가 false가 될 때까지(상한은 `UI_TRANSITION_TIMEOUT_SECONDS`) 재생을 미룬다. `UIMotionComponent`는 컴포넌트이지만 셸 모션을 구동하므로 역할은 `UISHELL`이고, `PlayNow()`는 캡처 전에 `_UIPresentationMotionLogic:Cancel()`으로 legacy 엔진의 소유권을 먼저 회수한다.
- 카메라 흔들림은 `ScreenShakeData`의 `HIT_KILL`·`HIT_BOSS`·`HIT_CRITICAL`을 전투 리플레이 피격에 연결한다. 처치 일격(피해 적용 뒤 HP 0)은 `HIT_KILL`이 우선한다. 착탄 무게감(넉백·히트스톱·처치/아군 피격음·처치 폭발)은 클라이언트 표시 전용이며 서버 cue 시각·피해·HP를 바꾸지 않는다. `DAMAGE` cue의 `bossImpact`는 보스가 기본 공격이 아닌 스킬로 가한 피해에만 true인 선택용 메타데이터이며 피해 수식을 바꾸지 않는다. 보스 충격이 치명타보다 우선하고, 같은 키 쿨다운과 활성 흔들림의 낮은 우선순위는 `MAX_OR_REPLACE`로 거부한다.
- `ContextAdviceLogic`은 전투 리포트의 받은 피해 과다 조언을 세션 한정 cooldown·노출 상한으로 제어하며 `TutorialFlowLogic`의 저장·지급·완료 상태를 읽거나 쓰지 않는다.

## 18. Replay

### 18.1 저장 수준

| 수준 | 위치 | 내용 |
|---|---|---|
| Live cue | session memory | VFX/SFX용 event |
| Run summary | UserDataStorage | 시작·핵심 결정·결과 |
| Recent replay | session 또는 bounded JSON | 제한 핵심 event |
| Pending exploration battle | Stage3 current connection RAM / legacy ProfileCode UserDataStorage | Stage3 일반 정규 탐험은 수동·자동 pending replay를 Player Entity RAM에만 두고 ACK한다. legacy 저장본·writer-off·리그는 수동 `battle-replay:*` 또는 자동 전투 이력 체크포인트를 사용 |
| Live auto checkpoint / settlement archive | Stage3 RAM + ProfileCode UserDataStorage terminal records | Stage3 ACTIVE는 작은 PendingJobs header만 durable하고 진행 checkpoint 없음. terminal 선택 대기에는 `auto-settlement-draft:*`, 정상 완료 상세에는 기존 `auto-snapshot:*` manifest/분할 본문. 리그 포함 모든 탐험이 동일하며 legacy `liveCheckpoint` 경로는 제거됨 |
| Championship archive | 공유 GlobalDataStorage + bounded byte cache | 서버 확정 리플레이를 사전 코덱으로 저장하고 viewer별로 투영(§18.3) |
| Full per-tick | native 범위 밖 | 필요 시 외부 별도 설계 |

### 18.2 Client playback

ClientOnly CombatReplayDirectorLogic(보드 표시는 PlacementCombatPresenterLogic):

- local cursor + speed
- event type → visual cue adapter
- seek용 display checkpoint
- HP/position/status 표시 state
- inactive Entity pool
- pool 반환 시 Timer/Event/Status reset

Replay는 서버 event의 시각 재생이다. Client가 reward나 victory를 다시 계산하지 않는다. `DAMAGE` cue의 `bossImpact`는 보스가 기본 공격이 아닌 스킬로 가한 피해의 카메라 흔들림 선택용 메타데이터이며 피해 수식·HP를 바꾸지 않는다. 처치 일격이면 `HIT_KILL`, 아니면 보스 충격이면 `HIT_BOSS`, 치명타면 `HIT_CRITICAL`을 재생하고 일반 hit에는 흔들림 대신 짧은 넉백만 준다.

### 18.3 챔피언십 아카이브 저장 계약

#### 1인 월드 인스턴스 간 챔피언십

- 월간 달력은 매월 1일 한국시간 05:00 시작, 명단 제출 5일·예선 2일·본선 2일·결승 1일·정산 2일이다. 현재 기능 점검 미완료로 프론트 진입을 차단하며, 서버 리뷰 수정은 이 차단을 변경하지 않는다.
- `ValidateSeasonForRepair`는 경기와 편성의 선언된 버전도 검사한다. 구형의 버전 누락은 허용하되 미지원/잘못된 선언 버전이나 손상된 경기 구조는 저장 전에 거절한다. 기존 키·버전·영수증을 초기화하지 않는다.
- `CreateMatch`는 압축 경기 ID가 이미 존재하면 시퀀스 증가·AI 생성·기존 경기 변경 전에 실패한다. `TryResolveQueue`는 규칙과 생성 성공을 확인한 뒤 실제 참가자를 소비하며, 호출 사슬은 실패를 CAS 전에 반환한다. 등록 로스터 누락은 예외로 시즌 전체 진행을 중단하지 않고 해당 경기의 만료로 격리한다.
- 공통 `SharedBossCombatPolicyLogic.ResolveCommittedPartyWins`에 위임하는 기존 `ResolveCommittedBossWins`는 공유 전투 모드에서 `DEFEATED`와 확정 `settlementReceipt.rows`의 참가자별 처치 사실을 사용한다. MAIN·HIDDEN·DIMENSIONAL을 구분하며 전리품 지급의 `eligible`과 처치 참여를 혼동하지 않는다. 구형 세션 모드의 판정과 이미 저장된 결과는 바꾸지 않는다.
- `BuildScrubbedReplayEnvironment`는 클라이언트 복사본에서 서버 내부 `bossEncounters`를 제거한다. 원본 아카이브, 공개 보스 HP, 소유자 전투 재생과 기존 세션 투영은 유지한다.
- 현재 `CreateRoundArchiveKey`는 준비된 저장마다 GUID 주소를 생성한다. 시즌 CAS에서 진 다른 편성의 아카이브가 확정 라운드의 본문을 덮어쓰지 않으며, 기존 키의 아카이브 읽기는 유지한다. 개인 보상은 이미 확정된 시즌 claim을 먼저 확인하므로 보상 티어 중지 후 재조회·재시도도 추가 지급 없이 기존 claim을 수용한다.

- 릴리즈 최대 인원은 1이다. `EndgameApplicationLogic`은 각 요청에서 공용 `season:<seasonId>`를 읽고 등록·대기열·편성·마감 처리를 적용한다. 충돌하면 다시 읽어 명령을 재적용한다. 원격 참가자의 Entity 조회·Room 이동은 없다.
- `ChampionsSeasonPartStorageLogic.CommitSeasonManifest`는 없는 키에 `UpdateAndWait`를 호출하지 않는다. 최초 생성은 `DE_CHAMPIONS_INIT_V1`의 시즌 키 원자 증가에서 1을 받은 작성자만 `SetAndWait`한다. 이후에는 읽은 manifest 원문과 비교하는 CAS만 허용한다. 초기화는 공용 게임 문서 생성에 한정하며 계정·서버 소유권이나 장애 인계가 아니다. 저장 응답 유실은 재조회로 확인하고 불확실한 Set을 반복하지 않는다. 명백한 크레딧 거절과 키 부재가 함께 확인된 경우에만 초기화 카운터를 되돌린다. 배포 저장 경로의 최초 작성자는 크레딧 거절 뒤에도 같은 선출 값을 유지해 재시도한다. 그 작성자가 재시도 성공 전에 나가면 `PlayerBootstrapLogic.OnUserLeave`가 계정 퇴장 저장을 끝낸 뒤 composition 포트(`LeaveRelease`)로 `ChampionsCommandRecoveryLogic.ReleaseInitializerOnLeave`를 호출한다. 마지막 Set이 1000005로 끝났고 선출 값이 1이며 시즌 키를 다시 읽어 부재가 확인될 때만 `ChampionsSeasonPartStorageLogic.ReleaseRejectedInitializer`가 카운터를 0으로 되돌린다. 응답 불명·읽기 실패·진행 중 Set이면 되돌리지 않는다.
- 시즌 조각·아카이브를 먼저 저장한 뒤 manifest를 확정하는 기존 순서를 유지한다. 성공한 저장만 `ChampionsSeasonChangedEvent(SeasonId)`를 알린다. 1초 안의 알림을 시즌별로 합치며 알림 오류는 이미 확정된 저장 결과를 실패로 바꾸지 않는다. 이벤트에는 명단·계정 식별자·전투 결과가 없다.
- `ChampionsSeasonRefreshLogic`은 `MODAL/PRODUCT_HOME`의 `CHAMPIONS`가 열려 있을 때 기존 인증된 `RequestGetSeason` 경로를 사용한다. 알림 기반 조회는 최소 5초 간격, 대기·경기 중 누락/마감 재확인은 15초 간격이며 `UIPresentationRuleData`의 `CHAMPIONS_REFRESH_*`가 소유한다. 리플레이나 다른 화면에서는 조회하지 않는다. 진행 중 명령과 조회의 요청 ID를 보존하고, 30초 무응답 조회는 교체하고 명령 응답 유실은 조회로 재확인한다(`CHAMPIONS_READ_TIMEOUT_SECONDS`). 늦은 이전 응답은 기존 ID 검사에서 제외한다.
- 유휴 상태는 계속 조회하지 않고 `ObserveSeason`이 서버 시각(`serverNowUtcMs`)·단계별 마감·다음 월 시작으로 예약한 경계에서 갱신한다. 등록 명단 선택용 `playerRegistration.rosterCandidates`는 소유자의 고정 명단 ID·이름만 투영하며 전투 스냅샷을 추가 공개하지 않는다. 서버 시각·명단 표시 정보는 응답 전용이고 기존 시즌 저장 형식에는 추가하지 않는다.
- 서버 작업은 접속자의 요청으로 진행된다. 모든 참가자가 떠난 동안 실행 중인 서버를 자체 유지하지 않으며, 다음 조회에서 공용 UTC 마감 시각을 기준으로 처리한다.

검증은 [릴리즈 런북](../Operations/Release_Runbook.md#챔피언십연맹-장애)에 기록한다. 호스트의 6개 격리 환경은 통신/DB 대역을 사용하며, Maker 네이티브 저장 검사·단일 인스턴스 이벤트 전달 검사와 실제 게시 다중 계정 검증을 구분한다.

리뷰 보완: 최초 manifest의 부재/손상 조회는 생성 카운터 증가 **전에** 끝낸다. 단순 조회 장애로 유일한 생성 기회를 잃지 않게 하며, Set 응답이 불확실할 때 생성권을 임의로 넘기지 않는 보호는 유지한다. 비동기 알림 발송 자체가 예외를 던져도 경고로 격리하고 나머지 시즌 알림을 계속 처리한다. 클라이언트는 성공한 시즌 DTO를 받기 전까지 재확인 필요 상태를 유지한다. `BeginChampionsMutation`으로 등록·대기열·편성 명령을 한 번에 하나만 보내고, 30초간 응답이 없으면 기존 명령 ID를 폐기한 뒤 `GetSeason`만 요청한다. 명령을 자동 재전송하지 않으며 재확인이 성공하기 전에는 새 명령도 보내지 않는다. 일반 조회가 진행 중일 때 사용자가 새 명령을 내리면 기존 조회 ID를 무효화하는 경로는 유지한다.

#### 리플레이 포맷과 보관

- `ChampionsMatchDomainLogic.PruneReplayBundles`는 실제 참가자별 최신 리플레이 메타데이터를 먼저 보호한다. `REPLAY_BUNDLE_KEEP_COUNT`(20)는 기본 이력 보관 수이며 보호할 서로 다른 번들이 더 많으면 그 수까지 보존한다. 공동 번들은 실제 참가자 모두에게 더 최신 결과가 생긴 뒤에만 정리 대상이 된다. AI 참조는 보관을 고정하지 않는다. 기존 시즌의 누락·다른 소유자 참조는 남아 있는 viewer 정보로 복구하고, 제거한 번들의 인덱스도 정리한다. 이미 삭제된 과거 메타데이터를 복원하는 기능은 아니다.
- 소유자는 `ChampionsReplayArchiveStorageLogic`이다. `BuildChampionshipRawReplay`는 live party의 `lastCombatReplay`를 바꾸지 않고, 아카이브 party에서만 이 중복 필드를 복사하지 않는다. 전투 재생 원본은 `battleReplays`에 유지한다.
- 저장 포맷 `CHAMPIONS_REPLAY_KEYS_1`은 반복 객체 필드명을 `fields` 사전에 한 번 두고 `payload`에서 별칭으로 참조한다. 숫자·문자열·boolean cue 값은 유지하고 로드 시 원래 키로 복원한다. `CopyJsonSafe`는 객체의 `false`도 보존한다. 이전의 코덱 없는 단일 JSON 아카이브도 읽는다.
- 기존 root key `championship-replay:<cacheKey>`와 `SEASON_STORAGE_NAME`을 유지한다. 값당 한도는 `min(MAX_PAYLOAD_BYTES, 32768)` byte다. 작은 아카이브는 단일 Set, 큰 아카이브는 UTF-8 경계를 보존한 `championship-replay-part:<cacheKey>:<index>` 조각과 root manifest를 저장한다.
- 조각 최대 19개 + manifest 1개를 **하나의 20-key `TransactSetAndWait`**로 확정하고 전체 성공 키를 대조한다. 원자성이 필요한 이유는 라운드 결과를 적용하기 전에 리플레이 전체가 영속 저장되어야 하기 때문이다. Transact의 비용은 Batch보다 높으므로 일반 저장 경로로 확장하지 않는다.
- 현재 한도에서 압축 JSON은 최대 622,592 byte이며 UTF-8 경계에 따라 실효 한도가 조금 작아질 수 있다. 더 큰 아카이브나 100-byte 초과 key는 저장 전에 실패한다. 조각을 잘라 버리거나 published 저장 실패를 성공으로 바꾸지 않는다. 시즌 문서 등 다른 저장 값의 한도는 그대로 유지한다.
- manifest의 byte 수와 `HashV1(7919, encoded)`는 **저장한 바이트열의 재결합 검증**에만 쓴다. 별도로 JSON을 재직렬화한 결과의 동일성·시뮬레이션 결정성·보안 서명을 증명하는 값이 아니다. BatchGet의 모든 페이지를 읽는다. 동시 덮어쓰기로 조각 누락·체크섬 불일치가 생기면 `LoadChampionshipReplay`가 `ReadChampionshipReplayOnce`를 통해 manifest부터 다시 조회한다. `ReplayReadAttemptMax=3`은 최초 시도를 포함한 한도다. 정상 조회와 일반 저장소·페이지 오류에는 재시도를 추가하지 않는다. 3회 후에도 불일치하면 retryable 실패를 반환하고 캐시하지 않는다.
- 읽기 캐시는 Lua 객체 그래프 대신 직렬화 문자열을 보관한다. FIFO 항목 수는 기존 `SIMULATION_CACHE_MAX`, 전체 문자열 예산은 2 MiB다. 반환 table은 요청마다 분리되고, 덮어쓰기·삭제·종료 시 캐시를 무효화한다. 2 MiB는 캐시 문자열의 합계로, 일시적인 디코딩 메모리나 프로세스 전체 메모리의 상한은 아니다.
- Maker에서는 동일 포맷·조각 reader를 프로세스 메모리로 시험한다. Maker 메모리의 성공은 published DataStorage 내구성 증거가 아니며, 실제 저장 및 인스턴스 간 전달은 별도 검증한다. 공개 리플레이의 viewer 정보 필터는 복원 이후 기존 경계에서 계속 적용한다.

### 18.4 탐험 전투 확정·자동 체크포인트

- Stage3 `ExplorationBattleReplayPersistenceLogic:PrepareEphemeral`은 일반 정규 수동 전투 결과와 replay를 `PlayerRunStateComponent._T`에만 보관한다. ActiveRun durable header에는 `manual/seed/pendingBattle` 진행 본문을 넣지 않으며 staging 실패는 command 전 runtime으로 복원한다. legacy 수동은 기존 `battle-replay:*` 선저장/ACK 삭제 계약을 유지한다.
- Stage3 `LiveAutoExplorationApplicationLogic`은 출발 시 작은 `EPHEMERAL_RUN_V1` PendingJobs header를 저장하고 전체 `RUNNING` session/frozen snapshot을 `PendingJobComponent._T.ephemeralAutoRuns`에 보관한다. `AUTO_STEP`/ACK는 이 RAM 객체만 갱신하며 30초 timer/다른 업무 저장은 진행 본문을 쓰지 않는다. STEP 내부 오류는 step 전 job/session 사본으로 복원한다. 플레이어 행동 뒤 서버 간격은 `LIVE_AUTO_STEP_INTERVAL_MS`(현재 1250ms)이며 UI는 응답의 남은 간격을 따른다. NPC 전용 batch·LOAD·ACK는 플레이어 간격을 새로 시작하지 않는다.
- 과거 `SaveSession`·`LoadSession` 진행 체크포인트 경로는 제거되었다. `ExplorationJournalStorageLogic`과 codec은 정상 완료 아카이브 압축에 사용하며, 미확인 전투 선택은 `ExplorationCheckpointCodecLogic.PendingBattle`이 소유한다. 일반·리그 진행 본문은 RAM이 권위이고, 로그인 시 pre-ephemeral 진행본은 기존 `LEGACY_RUN_DISCARD` 정책을 따른다. 구버전 저장 호환 경계는 [부록 02](02_DB_Table_Spec.md)를 따른다.
- Stage3 `AUTO_TAKEOVER`는 미확인 전투 중 의사를 RAM에만 예약한다. ACK 후 미종료 탐험의 current RAM을 detached manual draft로 만들고 `PendingJobs` 작은 header 제거·`ActiveRun` 작은 header·`Characters`를 한 commit으로 확정한 뒤 성공 ACK 후 RAM 모드를 전환한다. 전체 session/가방/XP 본문 저장은 0이며 재접속 takeover는 없다. `squad-league`도 같은 인계 경로를 사용하며 일치하는 League pendingMatch의 모드를 같은 commit에서 MANUAL로 전환한다.
- 일반·리그 live claim은 current RAM의 정확한 finished session/frozen input에서 정산 결과를 만들며 탐험을 재시뮬레이션하지 않는다. 즉시 완료할 수 없는 terminal은 exact settlement draft로 fence한다. RAM이 사라져도 이미 저장된 terminal/settlement draft는 기존 정산 복구 경로를 따르며, 챔피언십 공용 일괄 시뮬레이션은 별도 조정 경로를 유지한다.
- 작은 자동 정산 기록은 기존 단일 `auto-snapshot:*` 값을 사용한다. 큰 기록은 `AutoSnapshotRetentionLogic`이 같은 키에 schemaVersion=3 manifest를 저장하고 원문은 schemaVersion=1 봉투 안에서 분할 저장한다. 조회 반환 형식은 기존 상세와 같다. 정확한 키·바이트 한도·청크 검증·삭제 순서는 [부록 02](02_DB_Table_Spec.md#탐험-전투-재생과-분할-체크포인트)를 따른다.

### 18.5 재생 확인 실패 복구

자동 UI는 요청 대기 중 전환 의도와 완료된 전투 ACK를 보존한다. Stage3 Ephemeral에서는 2/4/8초 `AUTO_LOAD` 복구가 **같은 접속/같은 Player Entity RAM**을 재조회하는 기능이며 새 접속에서 ACTIVE session을 복원하는 기능이 아니다. 접속 종료 뒤 ACTIVE는 0보상·미환불 cleanup되고 durable terminal draft/완료 결과만 정산 복구한다. legacy 저장본은 기존 checkpoint 기반 AUTO_LOAD/replay 복구를 유지한다. 정상 Stage3 terminal에서 서버가 즉시 `ClaimAuto`까지 끝낸 경우 ManualCommand 응답은 `autoSettled=true`와 `settlementPayloadJson`을 실어 UI가 추가 claim 없이 결과 화면으로 전환한다.

## 19. 보안

- WorldConfig의 PlayerEntityAuthorityCheck, ServiceAuthorityCheck, RestrictedPlayerEntitySync를 모두 활성화했다. 공유 Maker를 조작하지 않은 독립 브랜치 변경이므로 실제 import·호환성 검증은 남아 있다.
- 모든 Server RPC는 bridge 접근 전에 엔진 senderUserId와 실제 소유 Entity/부착 Component를 검증합니다. SecurityReady와 필요한 요청의 LoadComplete·LoadSucceeded·RequestReady를 함께 확인합니다. RPC 실행, 월정액·출석 타이머, 유료 구매 콜백은 준비된 계정의 RunAccountOperation 경계를 공유하며 외부 저장 대기·롤백까지 점유합니다. 로그인 훅은 RequestReady를 열기 전에 완료합니다.
- client가 보낸 userId, damage, reward, price, elapsed time을 믿지 않는다.
- Server RPC 선언과 RequestRateLimitData의 functionName/logicName 집합을 자동 대조합니다. 선택형 업적 수령 `RequestClaimObjectiveChoice`도 이 집합에 포함됩니다. Room당 native 등록은 한 번 수행하며, 서버 로컬 token bucket도 같은 함수별 정책과 총량 정책(용량 80, 초당 40 충전)을 적용합니다. 신규·삭제 RPC는 실제 집합과 manifest를 함께 갱신합니다.
- 공용 보스 리플레이 수신 준비 `RequestSharedBossReplayReady`는 `GameRequestBridgeExplorationLogic`에서 소유자·입력 예산·정수 combatId·호출 제한·계정 FIFO를 적용합니다. 대기 후 `AuthorizeRead`로 run을 재검증하고 `PlayerRunStateComponent.MarkSharedBossReplayReady`(ServerOnly)가 현재 보스/전투 ID와 일치할 때만 준비 상태를 기록합니다. 중복 준비는 무시하며 전투 참가·진행·피해·보상은 변경하지 않습니다.
- 입력 문자열 16 KiB/개, 합산 값 예산 32 KiB, 노드 512개, 테이블 깊이 8을 제한한다. JSON 파싱 전 길이·중첩을 확인하고 용도별 정수·유한수·dense array·ID 검증을 적용한다.
- 계정별 RPC FIFO는 한 번에 하나만 실행하며 대기는 최대 16개다. 예외 발생 시 불확실한 메모리를 자동 저장하지 않도록 BlockUnsafeSaves를 적용한다. 이 경계가 플랫폼 결제 콜백이나 모든 백그라운드 작업을 대체하지는 않는다.
- 운영자 권한 저장 조회는 stale 캐시를 거절한다.
- 운영 계정 표의 접속 상태는 `OperatorPlayerPresenceLogic`의 별도 읽기 RPC로 현재 다섯 행만 관측하고 응답 후 30초마다 갱신한다. 게시 환경은 MSW 인스턴스 페이지 순회와 `OperatorPresenceEvent` 요청/응답으로 다른 서버의 현재 유저도 확인한다. 양성 관측은 접속 중, 완전한 응답의 음성만 미접속, 조회/전송 실패·누락은 접속 미확인으로 표시한다. Maker는 현재 인스턴스만 조회한다. 8초 대기와 인스턴스/동시 요청 상한은 공개 운영 정책 데이터에서 관리하고, DB 검색·계정 상태 저장·세션 소유권 구현은 추가하지 않는다. 권한·동일 엔티티·UI 방문/페이지 상관관계를 결과 전달 시 재검증한다.
- seed, 미발견 node, NPC strategy를 Sync하지 않는다.
- private data는 대상 Client RPC 또는 Player Entity @TargetUserSync를 쓴다.
- log에 ProfileCode, token, seed, full save JSON을 쓰지 않는다.
- SharedMemory lock은 최적화일 뿐 correctness 근거가 아니다.

## 20. 관측성과 성능

### 20.1 log

~~~text
[Feature][Side][Action][requestId] key=value
~~~

- log: 시작·성공·중요 값
- log_warning: stale, retry, partial save
- log_error: invariant, storage failure
- Lua Profiler scope
- Maker/Release Performance Profiler

외부 metric/tracing backend가 있다고 가정하지 않는다.

### 20.2 초기 예산

- Client FPS 최소 30
- 전투 중심 server update 목표 30Hz 이상
- 비실시간 server update 최소 10Hz
- headless combat logical step 20Hz
- Mobile client memory 1GB 미만
- Mobile Entity 5,000 이하
- 누적 Timer/Tween 300 미만
- per-frame cross-ExecSpace RPC 0
- per-frame DataStorage call 0
- @Sync byte/count profiler 확인
- 자동 탐험 step/chunk 상한 명시

## 21. 장애·복구

| 장애 | 복구 |
|---|---|
| Client 중복 요청 | clientActionId no-op/기존 결과 |
| stale version | 최신 version/snapshot |
| CAS 충돌 | bounded retry 후 재동기화 |
| Batch partial success | successKeys만 dirty 해제 |
| load 실패 | save gate 유지, 오류 UI |
| world instance 종료 | deadline/checkpoint 재평가 |
| 정산 중 종료 | Settlement step과 AppliedOps로 재개 |
| Room 이동 실패 | Static Room 유지, rollback/retry |
| DataSet row 오류 | 시작 차단 + error log |
| Replay version 불일치 | summary만 표시 |
| 탐험 전투 중 종료 | 저장된 미확인 전투를 처음부터 재생, ACK까지 다음 행동·정산 보류 |
| 자동 수동 인계 응답 유실 | 같은 접속 Stage3는 commit된 ActiveRun + 현재 Entity RAM으로 중복 응답. legacy는 AUTO_LOAD에서 같은 job ID·소대·소유자의 transferredFromAuto ActiveRun 복구 |
| Stage3 Ephemeral runtime 부재 | ACTIVE 진행을 재생성·재시뮬레이션하지 않음. cold login은 0보상·미환불 cleanup, terminal draft/완료 상태만 정산 복구. 수동 초안은 envelope·runData·run의 `schemaVersion=1`과 소유자·runId를 확인하며 미지원 형식은 `SETTLEMENT_DRAFT_INVALID`로 거부하고 원본 초안과 계정 header를 보존 |
| legacy 자동 체크포인트 누락·크기 초과 | 진행 실패를 반환하고 임의 재계산·기록 절삭으로 복구하지 않음 |

## 22. 테스트와 Maker 검증

### 22.1 계층

| 계층 | 방법 |
|---|---|
| 정적 | folder, annotation, 금지 pattern, 빈 RUID |
| pure logic | Maker-only table-driven TestRunner |
| determinism | 같은 snapshot/commands/PRNG 비교 |
| DataSet | type/link/reference validator |
| DataStorage | Maker와 Private Release load/save/CAS |
| multiplayer | Room/RPC/authority/stale |
| 탐험 combat | 20Hz headless step과 동일 seed 결과, Client avatar motion·skill FX·HP·hit/death positive log |
| 직접 조작형 확장 combat | 해당 콘텐츠를 도입한 경우에만 Attack→Hit→HitEvent positive log |
| UI | UIBuilder lint, preview, click, safe-area |
| performance | Lua/Performance Profiler, soak |

TestRunner는 Maker play에서만 실행되도록 guard한다.

정상 서버 시작의 `ProjectReadinessLogic:EnsureReady()`는 Catalog·registry·basis-points·콘텐츠 검증을 유지하고 전체 시뮬레이션 fixture는 실행하지 않는다. QA는 Maker의 Server 컨텍스트에서 `_TestingFixtureRunnerLogic:RunReadinessDiagnostics()`를 명시 호출하여 기존 `RunDomainFixtures()` 전체를 실행한다. `DE-TEST READINESS_DIAGNOSTICS_BEGIN trigger=EXPLICIT`과 반환 결과·하위 fixture 로그를 함께 확인한다. QA는 서버 시작 시간 측정과 분리하며, 로컬 Lua 회귀 시험은 Maker 빌드·플레이를 대체하지 않는다.

전체 콘텐츠 검증의 자동 호출은 ProjectReadinessLogic:EnsureReady()가 단독으로 소유한다. ContentValidatorLogic의 별도 OnBeginPlay 타이머를 제거해 시작 시 중복 검증을 없앴으며, 성공한 readiness는 캐시한다. 검증 실패는 계속 준비 완료를 차단하고, 명시적 ContentValidatorLogic:RunValidationSuite()는 최신 콘텐츠를 다시 검증한다.

Maker 경량 시작 검사(2026-10-07): 첫 클라이언트의 Load 성공 적용 이후 브리지 조립 지점의 결과 포트가 호출하는 GameRequestBridgeSessionLogic:RequestStartupSmokeAfterLoad(bridge)가 소유권·rate 정책을 검증하고 ServerOnly GameRequestBridgeMakerTestingSupportLogic:ScheduleStartupSmokeAfterLoad()를 서버당 한 번만 예약한다. 1초 후 SAFE(seed=1), 이어서 0.5초 간격으로 BOSS(seed=7)를 각 1회씩 실행한다(총 2회). 매번 새 테스트 대원 스냅샷(C001/C002/C003)을 사용한다. 동일 시드 재실행 비교는 자동 시작 검사에서 제외하고 기존 명시적 전체 QA에서 유지한다. 완료 로그는 samples=2 replayChecks=0이며, 실패 또는 1회 240ms 초과는 STARTUP_SMOKE_WARN으로 기록한다. 플레이어 저장·재화·보상을 변경하지 않고, 클라이언트와 서버 모두 Maker 환경을 확인하여 출시 환경에서는 실행하지 않는다. 세션 종료 시 대기 타이머를 해제한다. 이 검사는 전체 QA나 UI 검증을 대체하지 않는다. 2026-10-13 실측: 전투 상세 투영이 모든 NPC 전투의 매 틱마다 만들어져 BOSS 표본이 10초 서버 제한을 넘어 Play가 종료됐다. 재생되지 않는 전투의 투영 생략 후 Maker에서 SAFE 1,724ms·BOSS 3,329ms(`STARTUP_SMOKE_WARN`, 기준 240ms 초과는 남음)이다.


### 22.2 필수 루프

~~~text
stop
→ clear logs
→ refresh
→ build logs: error 0
→ play
→ scenario input
→ runtime logs
→ 기대 branch/value/event order positive log
→ stop
~~~

오류가 없다는 사실만으로 PASS가 아니다. 의도한 lifecycle, RPC, save, HitEvent가 실행됐다는 log가 필요하다.

### 22.3 핵심 case

- 시작 캐릭터 3명과 정규 소대 1개 슬롯 bootstrap
- 13·18·21노드 그래프와 대응 간선 무결성 검증
- 규모별 총 4·6·8개 소대, 공개 사용자 snapshot 우선·서버 생성 소대 보완
- 등급·테마별 몬스터 풀과 다수 몬스터 조우
- 자원 채집 중 함정 하위 사건과 상황별 미니게임
- 20Hz headless step order
- target tie-break
- same seed pure result
- compact Client replay가 권위 결과를 바꾸지 않음
- duplicate clientActionId와 claim no-op
- CAS conflict/stale response
- Batch partial generation
- 수동 ActiveRun·소대별 자동 탐험 Job reconnect와 공유 Static map 사용자 격리
- 현재 제품 UI의 locale key와 직관적 메뉴 명칭
- Event/Timer cleanup

회귀 테스트: level/promotion, skill/equipment, 규모별 경쟁 소대, 자동 탐험, shield/status, projectile, deadline job.

## 23. 현재 제품 구현 기준

- 신규 로그인 → 시작 캐릭터 3명 자동 지급 → 정규 소대 1개와 원정대 운영실 진입
- 계정당 수동 탐험 1개, 소대별 자동 탐험. Stage3 일반 정규 탐험은 작은 durable header + same-connection RAM 진행·전투 확인·수동 인계·정상 terminal 정산·disconnect ACTIVE abandon을 사용하고 재접속 진행 재개는 하지 않는다. 신규 리그 탐험도 같은 RAM 진행·ACTIVE abandon 규칙을 따르며 열린 경기의 재시작은 거절한다. legacy 완료 정산의 reader 호환은 유지한다.
- 던전 규모에 따라 총 4/6/8개 경쟁 소대가 서로 다른 외곽에서 출발하고 중앙 보스 포탈을 목표로 이동
- 수동 지도에서 NPC 공유 보스전은 실제 진행한 던전 틱에 연동한다. 행동력 충전 10틱이면 내부 전투 200단계를 진행하고 플레이어 입력 대기에는 정지한다. 직접 참가한 LIVE 보스전만 수동 Run의 서버 프레임을 소비하며, 플레이어 이탈 시 남은 프레임 처리를 중단한다. 자동 탐험은 기존 자동 진행을 사용한다.

- LIVE 보스전은 소유자가 선택한 0.5/1/2배속을 해당 Run의 서버 프레임 시간에 한 번 적용한다. 일반·히든 등 동시 보스전과 비전투 탐험대·환경 경계가 같은 시간을 받는다(2배속 실제 5초 = 던전 10틱 = 각 전투 200단계). 요청은 기존 계정 큐와 Run/보스/combat 식별자를 검증하며, 마지막 선택의 재시도·ACK만 RAM에 둔다. 지도 틱·자동 시뮬레이션의 이미 환산된 시간을 다시 배속하지 않고 일반 전투의 전략 시간 0 규칙을 유지한다.
- 노드 그래프, 캐릭터 이동 연출, 발견 노드 종류 기억, 몬스터 다중 조우, 자원·유적·이벤트 연출과 상황별 미니게임
- 수동 몬스터·보스·라이벌 조우는 56칸 보드에서 대원 3명의 시작 배치 후 전투 시작. 플레이어 배치 중 해당 Run의 모든 전투·이동·게이지·환경 시계를 멈추며 정지 기간을 개시 뒤 누적 처리하지 않는다. 보스 이동은 준비 진입부터 교전 종료까지 잠긴다. 같은 Run의 마지막 확정 시작 배치를 대원 ID별로 기억해 다음 준비 화면에 복원하며 전투 종료 위치·미확정 드래그는 기억하지 않는다. 새 Run에는 이월하지 않는다. 서버가 양 팀 이동·무기 사거리·피해를 계산하고 UI 배우·HP·MP·드롭으로 재생한다. 기존 횡스크롤 속도 조작은 숨기며 확정 기록 재생에는 새 배치를 요구하지 않는다.
- 성장·장비·시설·자동 AI·이적시장·우편함·연맹·원정대 리그·챔피언십·시즌 혜택·차원 결정 상점/원정대 보급 도메인
- login BatchGet, dirty/generation 저장, 퇴장 동기 저장, idempotency, stale version 거절, 이전 UserId 저장 마이그레이션

모든 기능 변경의 종료 조건은 Stop → Refresh → build log → Play → runtime log → 실제 화면 상호작용 → Stop이다.

## 24. Script·Data catalog

| 이름 | 종류 | 수명/부착 | ExecSpace | 저장/비고 |
|---|---|---|---|---|
| PlayerDBManagerComponent | Component | Player Entity | ServerOnly | 로드·검증·저장 조정, 초기화·migration·로그인 후처리는 전용 로직에 위임 |
| AccountInitializationLogic / AccountMigrationLogic / AccountLoginHookRegistryLogic | Logic | World session | ServerOnly | 최초 payload 생성 / 구버전 변환 / 기능별로 등록한 로그인 콜백 실행 |
| GameRequestBridgeComponent | Component | Player Entity | Server/Client | RPC |
| PlayerCoreDataComponent | Component | Player Entity | ServerOnly/Target | stable key PlayerCore |
| CharacterDataComponent | Component | Player Entity | ServerOnly/Target | stable key Characters, 최초 대원 3명 |
| PlayerInventoryComponent | Component | Player Entity | ServerOnly/Target | stable key Inventory |
| PlayerResourceComponent | Component | Player Entity | ServerOnly/Target | stable key Resources |
| SquadDataComponent | Component | Player Entity | ServerOnly/Target | stable key Squads, 일반 탐험 소대 1개 + 별도 LEAGUE 특수 편성 |
| PendingJobComponent | Component | Player Entity | ServerOnly/Target | stable key PendingJobs, 소대별 자동 탐험·시설 작업 |
| PlayerRunStateComponent | Component | Player Entity | ServerOnly/Target | ActiveRun의 계정당 수동 Run 소유 |
| PlayerLeagueComponent | Component | Player Entity | ServerOnly/Target | stable key League, 시즌·순위·진행권·pendingMatch 소유 |
| ManualExplorationApplicationLogic | Logic | World session | ServerOnly | 수동 Run 명령 처리. Run 조회는 `ExplorationRunQueryLogic`, 스키마 보정은 `ManualExplorationRunDomainLogic` |
| HeadlessCombatLogic | Logic | World session | ServerOnly | 화면 없는 전투 시뮬레이션과 cue 생성 |
| AutoExplorationSimulationLogic / AutoExplorationDecisionLogic | Logic | World session | ServerOnly | 자동 탐험 시뮬레이션 / 행동 판단 |
| CombatFormulaLogic | Logic | World session | ServerOnly | pure |
| ExplorationSettlementServiceLogic | Logic | World session | ServerOnly | ActiveRun·Resources·Inventory·RunHistory 정산 |
| UIScreenStateLogic / UIScreenCoordinatorLogic / UITransitionLogic | Logic | Client | ClientOnly | 화면 상태·액션 라우팅·전환 연출 |
| ManualExplorationUILogic / ManualExplorationMapPresenterLogic | Logic | Client | ClientOnly | 탐험 화면·node graph |
| ExpeditionCombatSessionOrchestratorLogic / PlacementCombatPresenterLogic | Logic | Client | ClientOnly | 전투 세션·배치 전투 HUD/cue |
| CombatReplayDirectorLogic | Logic | Client | ClientOnly | playback |

직접 조작형 확장 전투용 컴포넌트(맵 루트 컨트롤러, Attack/Hit 파생, 상태이상·투사체 컴포넌트)는 구현되어 있지 않다. 전투는 위 headless 시뮬레이션과 클라이언트 재생으로만 동작한다. RPC 결과·Run 스냅샷·정산 입력·전투 cue는 별도 Struct/Event 스크립트 없이 table로 주고받는다.

## 25. RPC catalog

| 현재 요청 | Server 처리 |
|---|---|
| RequestLoad | load gate를 통과한 서버 cache 반환, 반복 DataStorage read 금지 |
| RequestSetSquad | 단일 일반 탐험 소대의 대원 lock·expectedSquadVersion 검증 |
| RequestStartRun | 사전 검증 후 `PreserveClaimedRunBeforeDispatch`로 이전 CLAIMED run에 연결된 미확인 리그 결과를 먼저 복구·저장. 실패 시 기존 완료 run 유지. 이후 13·18·21노드 snapshot, server runId, 규모별 경쟁 roster 생성 |
| RequestChooseNode | 이전 Client 호환용으로만 받고 실제 canonical `MOVE_PARTY` command 검증 경로에 위임 |
| RequestManualCommand | ProfileCode + runId/jobId 소유권·expectedVersion·command/argument 길이·rate limit 검증 후 수동 행동 또는 AUTO_LOAD/STEP/ACK_REPLAY/TAKEOVER 처리. Stage3 Ephemeral 수동/auto 일반 진행은 RAM only, CANCEL/ABANDON은 미정산 0보상·입장비 미환불 작은 header cleanup. legacy는 기존 저장 규칙 유지 |
| RequestStartAutoExploration | 대상 소대 lock·던전·전략 검증. Stage3 일반 정규 writer는 `PendingJobs`에 작은 `EPHEMERAL_RUN_V1` header만 저장하고 frozen/session은 RAM에 publish; writer-off/리그는 기존 checkpoint job 저장 |
| RequestCancelAutoExploration | 미정산 live·비-live 작업을 취소해 소대 슬롯 해제. Stage3 Ephemeral live는 시작 에너지 환불 없이 작은 header/runtime 정리, legacy live는 저장 성공 후 checkpoint 정리, 비-live는 기존 취소 자격·환불 규칙 유지 |
| RequestClaimResult | 미확인 전투가 없는 FINISHED_UNCLAIMED 수동 탐험을 정산하며 저장된 CLAIMED 완료 결과의 중복 요청도 수용. claim 성공 뒤 `SettleMatch`가 같은 MANUAL pendingMatch의 식별을 검증하고, 기존 공개 run 투영과 저장된 COMPLETE cargo로 성과 점수를 반영 |
| RequestGetLeague / RequestGetLeagueEntry | 시즌·순위·진행권과 출전 후보·고정 상대 로스터의 클라이언트 투영 반환. GetLeagueEntry만 열린 수동 경기와 일치하는 저장된 CLAIMED·COMPLETE cargo로 결산 대기를 먼저 복구; HOME GetLeague는 복구하지 않음 |
| ~~RequestStartLeagueMatch~~ (2026-10-23 제거, 당시 계약 기록) | 로스터 3명·`autoProgress` 검증 후 다이아 최초 등록 또는 삭제·은퇴한 주력의 재등록은 `registrationOnly`로 응답해 개인 마커와 익명 공개 소대를 저장하며 진행권·run을 생성하지 않음. AI 성장 단계와 고정 상대를 첫 편성에 맞춘 뒤 새 경기만 진행권을 소모하고 최초 `progressMode` 저장. 수동은 후속 `StartRun`, 자동은 ActiveRun 없이 자동 파견 화면 계약 반환. 실제 시작은 `ResolveEntryRunMatch`로 소대·던전·모드·대원 순서와 수동 시작 action을 검증하며 불일치 시 에너지 차감·run/job 생성을 하지 않음. 입장 거절은 첫 AI 성장 로스터를 고정하지 않음. 열린 경기의 시작 재요청은 `LEAGUE_MATCH_ALREADY_OPEN`으로 거절; 자동→수동 인계는 같은 접속의 기존 run/job에서 처리 공개 전투 소대는 확정된 modifiers(몬스터 패시브 포함)·성격과 적용 여부·피해 감소·회피·상태 저항·치명타·속성·방어 보정을 복사한다. 원래 없던 선택 수치는 추가하지 않고 명시적 0은 유지하며, 전투력·스탯을 재산정하거나 개인 대원 ID를 공개하지 않는다. 기존 저장본에 없던 보정은 소급 추정하지 않고 다음 발행부터 반영한다. 실제 라이벌 조우는 BuildRivalCombatEncounter의 rivalCombatants를 통해 대원용 전투 구성 경로를 재사용한다. 적 진영·배치·M ID는 유지하고 isRivalCharacter로 고유스킬 MP·발동과 원거리 행동을 허용한다. 전체 장착 스킬·숙련도·패시브·성격 보정과 최대 HP/현재 HP를 유지하며 매복 보너스는 원래 보정에 더한다. 일반 몬스터와 해당 필드 없는 구형 조우는 기존 경로를 사용한다. 공통 회복 경계 HeadlessCombatVitalEffectLogic.ApplyHealKindEffect는 HP 0 또는 alive=false인 대상의 회복·초과 회복 보호막·회복 기여도·cue를 생략한다. 같은 틱에서 사망 처리가 아직 끝나지 않은 대상도 되살리지 않으며 살아 있는 대상의 기존 회복량은 유지한다. |
| RequestRechargeLeagueTicket | 서버 UTC 지급·보유 상한·일일 충전 한도·차원 결정 잔액을 검증하고 결제 성공 뒤 진행권 증가 |
| RequestAcknowledgeLeagueSettlement | 클라이언트의 2단계 정산 연출 완료 ACK를 받아 pendingSettlement를 해제하고 필요 시 시즌 롤오버 진행 |
| RequestExecuteOperatorCommand / RequestGetOperatorCandidates | Maker Play에서만 텍스트 콘솔 명령 실행·후보 목록을 제공하며 인증된 ProfileCode의 `roster:v2` 역할·허용 목록·감사를 검증. 라이브의 버튼형 운영 업무는 RequestExecuteOperatorForm과 개별 운영 RPC를 사용. 명부가 있는 경우 v1 이관 실패·철회 경합에서 옛 권한으로 되돌아가지 않으며 이관 전 REVOKE도 차단 행을 저장. 최초 제작자는 명부를 한 번 자동 생성하고, 첫 공동 SECURITY_ADMIN은 즉시 등록하며 이후 승격·활성 관리자 해임은 서로 다른 두 관리자의 7일 내 승인과 마지막 관리자 보호를 적용 |
| RequestPreviewOperatorRepair / RequestCommitOperatorRepair / RequestGetOperatorRepairStatus | SECURITY_ADMIN의 ACCOUNT_REPAIR 권한으로 현재 인스턴스에서 로드된 계정의 표시·오디오 설정 보정 또는 frozen 증거가 있는 구형 탐험 정산 형식 변환만 제안·실행·조회한다. 기본 OFF인 RESILIENCE_OPERATOR_REPAIR_ENABLED와 각 수리 규칙의 스위치를 확인하며 임의 JSON·경제값 수정을 받지 않는다. preview에서 operationId·원본 크기·영향 영역·예상 쓰기 크레딧을 고정하고 actor INTENT/BIND를 먼저 보관한다. 기존 coordinator가 정확한 원본 사본·변경 문자열·target receipt를 한 Transact로 저장하며 resetEpoch·원문·격리 revision·dirty 경합을 재검증한다. 자신을 대상으로 할 때는 actor RPC 종료 뒤 단발 callback으로 재검증하며 업무 busy를 우회하지 않는다. ACCEPTED/PENDING은 저장 완료가 아니고, CONFIRMED는 영수증으로 확정하며, 확실한 미제출만 NOT_STARTED로 반환한다. 결과 불명은 같은 거래를 자동 확인하고 감사 장애는 복구된 플레이를 다시 막지 않는다. OFF에서도 기존 결과 조회·확정 후 정리는 유지하며 금액·영수증·소유권의 답을 추정할 수 없는 경제 오류는 격리와 증거 확인 상태를 유지한다. |
| RequestClaimAutoExploration | Stage3 일반 정규 live는 종료·모든 전투 확인 후 current RAM 또는 durable terminal draft를 정산. legacy live는 확정 checkpoint, 기존 비-live는 종전 계산·정산 경로 사용. 멱등 정산·archive/RunHistory/FactOutbox 계약 유지 |
| RequestGetShop | 서버 상품 카탈로그와 공개 가능한 잔액·보유 편의권 반환 |
| RequestPurchaseShopProduct | 서버 가격·통화·지급량으로만 구매하고 저장 ACK 뒤 결과 반환 |
| RequestDismantleEquipment | 미장착·미잠금·비귀속 장비의 레벨별 서버 판매식 적용 |
| RequestGetEquipmentSpecs | 보상 칸 장비 툴팁용 읽기 전용 조회. 템플릿 ID 최대 32개의 카탈로그 기본 `slot`·`bonuses`만 반환하고 계정 데이터는 읽거나 쓰지 않음 (2026-10-10) |
| RequestExchangeDimensionFragments | 서버가 파편 100개 차감·결정 1개 지급을 Resources UoW로 처리하고 operation ID로 중복 차단. Character bridge 소유권·rate 정책을 통과해야 실행하며 저장 실패 시 두 잔액·receipt를 함께 복구. 캐릭터 선택 불필요, 중복 요청은 현재 자원 버전 반환 |
| RequestAcceleratePromotionJob | RUNNING 승급에 시간가속기 1개(무료분 우선)를 소비해 READY로 만든다. 수령은 하지 않으며 플레이어가 [완료]로 따로 수령한다. 보유 부족·RUNNING 아님은 무차감 거절 |

모든 mutation은 clientActionId를, Run mutation은 expectedVersion을 포함한다. 응답은 요청한 Player에만 전달하며 code, messageKey, payloadJson, currentVersion을 포함한다. 스카우트·성장·장비·시장·우편·연맹·시즌 RPC도 같은 Bridge와 검증 순서를 사용한다.

## 26. Event catalog

### 26.1 Exploration event

- run.started
- run.tick_advanced
- party.gauge_changed
- party.moved
- party.waited
- party.scouted
- trace.created
- trace.removed
- node.resource_harvested
- node.trap_resolved
- node.event_choice_resolved
- rest.performed
- escape.port_opened
- escape.port_consumed
- encounter.opened
- encounter.choice
- encounter.resolved
- alliance.activated
- alliance.expired
- dungeon.closure_warning
- boss.combat_started
- boss.defeated
- party.escaped
- party.retired
- run.finished

탐험 이벤트의 저장된 선택지와 현재 카탈로그 선택지가 모두 없으면 `DungeonEventLogic.ResolveActivity`는 `ok=false/code=EVENT_CHOICE_MISSING`를 반환한다. `ResolveEventActivity`는 대기 이벤트와 소대 trace·자원·보급을 보존하며 노드 사용 횟수·쿨다운·보상을 진행하지 않는다. 저장된 선택지가 있거나 PASS를 선택한 기존 경로는 유지한다.

이벤트 해결 결과는 정상 완료·능력치 판정 실패·PASS 모두 `ok=true/code=OK`를 명시하며, 판정 성공 여부는 별도 `success`로 유지한다. 호출자는 `ok=true`인 해결 결과만 활동 완료로 전이하고 불완전 결과는 `EVENT_RESOLUTION_INVALID`로 거부한다. 이전 이벤트 기록에 새 status 기본값을 덮어쓰거나 과거 보상을 재해석하지 않는다.

차원 침략의 현재 관측 지점은 진단 로그 `DE-INVASION START`, `DE-INVASION ERODED`, `DE-INVASION BOSS_DEFEATED`, `DE-INVASION FRAGMENT_DROP`, `DE-INVASION CARGO_LOST`다. 이 표기를 영속 이벤트 버스나 저장된 event ID로 해석하지 않는다.

### 26.2 Combat event

- combat.started
- combatant.spawned
- combatant.moved
- action.selected
- cast.started
- attack.released
- projectile.spawned
- projectile.hit
- attack.evaded
- damage.applied
- heal.applied
- shield.added
- shield.absorbed
- status.applied
- status.refreshed
- status.expired
- action.cancelled
- combatant.died
- combat.ended

payload에는 scalar ID와 작은 값만 넣는다. 매 tick position 전체, Entity reference, function, Component, localized sentence는 넣지 않는다.

## 27. 저장 JSON 예시

### 27.1 ActiveRun

ActiveRun payload는 ownerProfileCode를 포함하고 서버가 PlayerComponent.ProfileCode와 일치하는지 검사한다. Stage3 일반 정규 탐험의 현재 durable shape는 진행 본문을 넣지 않는 작은 `EPHEMERAL_RUN_V1` header다.

~~~json
{
  "schemaVersion": 1,
  "ownerProfileCode": "profile-...",
  "version": 12,
  "state": "ACTIVE_WAITING_INPUT",
  "run": {
    "storageModel": "EPHEMERAL_RUN_V1",
    "runId": "4db0...",
    "ownerProfileCode": "profile-...",
    "version": 12,
    "dungeonId": "DUN_LOW_FOREST",
    "squadId": "squad-01",
    "memberIds": ["c1", "c2", "c3"],
    "rewardMode": "STANDARD",
    "settlementId": "claim:4db0...",
    "entryChargeOperationId": "manual-charge:...",
    "originMode": "MANUAL",
    "currentMode": "MANUAL",
    "headerRevision": 1,
    "settlementDraftStorageKey": ""
  }
}
~~~

ACTIVE header에는 `manual`, RNG seed/state, pendingBattle/replay, 현재 노드·HP·가방·XP 본문을 저장하지 않는다. 아래 full-run shape는 legacy/writer-off/리그 저장 호환 예시다.

~~~json
{
  "schemaVersion": 2,
  "version": 12,
  "runId": "4db0...",
  "mode": "MANUAL",
  "state": "ACTIVE_WAITING_INPUT",
  "simRuleVersion": "sim-1",
  "balanceVersion": "balance-1",
  "tick": 184,
  "rng": {"version": 1, "state": 38192841, "drawIndex": 17},
  "party": {
    "nodeId": "N-12",
    "supply": 76,
    "visited": ["N-01", "N-04", "N-12"],
    "discoveredNodeTypes": {"N-01": "REST", "N-04": "FARMING", "N-12": "MONSTER"},
    "rivalIntelByPartyId": {
      "schemaVersion": 1,
      "R-02": {
        "proximity": {"schemaVersion": 1, "tier": "FOUND_TRACE_ROUGH_AGE", "nodeId": "N-13", "observedTurn": 3, "observedTick": 42}
      }
    }
  },
  "intelEvents": {
    "schemaVersion": 1,
    "nextSequence": 2,
    "rows": []
  },
  "pendingChoice": null,
  "updatedAtUtcMs": 1783651200000
}
~~~

### 27.2 PendingJob

Stage3 일반 정규 live-auto의 durable job 예시는 다음과 같다. ACTIVE에서는 `snapshotStorageKey`가 비어 있어야 하며 완료 SETTLEMENT archive가 실제 생성된 뒤에만 완료 기록 key를 가진다.

~~~json
{
  "storageModel": "EPHEMERAL_RUN_V1",
  "jobId": "auto:...",
  "jobType": "AUTO_EXPLORATION",
  "liveAuto": true,
  "state": "RUNNING",
  "version": 4,
  "dungeonId": "DUN_LOW_FOREST",
  "directive": "BOSS",
  "rewardMode": "STANDARD",
  "entryEnergyOperationId": "auto-energy:...",
  "snapshot": {"squadId": "squad-01", "memberIds": ["c1", "c2", "c3"]},
  "settlementId": "claim:auto:...",
  "originMode": "LIVE_AUTO",
  "currentMode": "LIVE_AUTO",
  "headerRevision": 1,
  "settlementDraftStorageKey": "",
  "snapshotStorageKey": "",
  "result": {"status": "PENDING"}
}
~~~

seed/frozen snapshot/session/current node/HP/가방/XP/replay/nextStep/takeover 예약은 ACTIVE 동안 RAM only다. 아래 예시는 시설/legacy PendingJob 일반형이다.

~~~json
{
  "schemaVersion": 1,
  "jobs": [
    {
      "jobId": "job-...",
      "type": "SCOUT",
      "state": "RUNNING",
      "startedAtUtcMs": 1783651200000,
      "completeAtUtcMs": 1783654800000,
      "resultSnapshot": {"candidateKey": "scout-result-17"},
      "costSnapshot": {"gold": 500}
    }
  ]
}
~~~

### 27.3 Error response

~~~json
{
  "ok": false,
  "code": "RUN_VERSION_STALE",
  "messageKey": "error.run_version_stale",
  "details": {"expected": 11, "current": 12},
  "currentVersion": 12
}
~~~

## 28. 공식 package 적용 결정

| package | 결정 | 보강 |
|---|---|---|
| PlayerData | 비채택 | 기존 5-key `PlayerDBManagerComponent`와 loading/admin/component 충돌. 현 generation snapshot 계약 유지 |
| Inventory | 비채택 | job 중심 장착 대신 다중 캐릭터 3-slot binding/Run lock 전용 도메인 구현 |
| Resource | 조건부 비채택 | UTC 충전 필드만 참고. 기존 Resources key와 operation ID 정산 saga 유지 |
| DropTableResolver | core 비채택 | DataSet 구조만 참고하고 ServerOnly integer PRNG resolver 사용 |
| GameEvent | 전역 일정이 필요할 때 검토 | core scheduler 대체 아님 |
| RecycleScrollView | 공식 package는 추가 설치하지 않음. 기존 UIShell `RecycleScrollView`를 목록 UI에 사용 | 던전 노드 graph에는 사용하지 않음 |
| Mail | overflow 요구가 확정될 때 검토 | MVP 기본 의존 아님 |

package를 설치하기 전 README, component 충돌, 저장 key, authority를 검토한다.

## 29. 기존 0~105절 변환 추적

아래 표는 기존 문서의 모든 절이 이 개정본 어디로 이동했는지 보여 준다.

| 기존 절 | MSW 개정 위치·결정 |
|---:|---|
| 0 | §0 목적·근거·MSW 범위 |
| 1 | §4 단일 MSW 프로젝트 아키텍처 |
| 2 | §4·§6 UI→Bridge→Server context |
| 3 | §2·§4 ExecSpace 계층 |
| 4 | §3·§24 feature script map |
| 5 | §1 Room + §10 lazy job |
| 6 | §4.1 ownership와 signal |
| 7 | §4·§12~16 명시적 handler/state/pipeline |
| 8 | §3 RootDesk/map/ui 구조 |
| 9 | §5 mLua type/fixed-point/result/time |
| 10 | §5.4 custom integer PRNG |
| 11 | §6 RPC command framework |
| 12 | §6.4 runtime/client/durable event 분류 |
| 13 | §18 compact replay |
| 14 | §4.1 Component-owned state와 저장 Struct |
| 15 | §11.1 resource |
| 16 | §11.2 character/growth |
| 17 | §11.3 inventory/equipment |
| 18 | §11.4 squad |
| 19 | §10·§11.5 scout/coach/job |
| 20 | §7 UserDataSet catalog |
| 21 | §12.1 RunSnapshot |
| 22 | §12.2 Run authority state |
| 23 | §12.4 Run command |
| 24 | §12.3 guarded state machine |
| 25 | §12.5 budgeted AdvanceUntilStop |
| 26 | §12.6 node handler |
| 27 | §12.7 encounter/retreat/alliance |
| 28 | §12.8 trace/arrival intel/proximity sensing |
| 29 | §12.9 environment pipeline |
| 30 | §13 Run AI |
| 31 | §14.1 live/headless combat boundary |
| 32 | §14.2 combat Entity/Component |
| 33 | §14.3 step order/budget |
| 34 | §14.5 target rule |
| 35 | §14.6 AIComponent/BT |
| 36 | §14.7 DataSet effect handler |
| 37 | §14.8 damage pipeline |
| 38 | §14.9 custom status/shield |
| 39 | §14.10 bodyless projectile |
| 40 | §18·§26 compact combat event |
| 41 | §15 reward boundary |
| 42 | §15.1 DropTableResolver/DataSet |
| 43 | §15.2 RewardCargo |
| 44 | §15.3 boss contribution |
| 45 | §15.2 RunResultDraft |
| 46 | §9·§16 per-user CAS settlement |
| 47 | §15.4 XP/level-up |
| 48 | §10·§15.5 injury/treatment/promotion |
| 49 | §15.6 localized report fact |
| 50 | §10 deadline lazy evaluation |
| 51 | §6 Bridge command/query boundary |
| 52 | §25 request methods |
| 53 | §25 RPC mapping |
| 54 | §4 architecture sequence |
| 55 | §5.2·§6 result/error/delta |
| 56 | §9 idempotency |
| 57 | §8.5 CAS concurrency |
| 58 | §8 PlayerDBManagerComponent, no generic repository |
| 59 | §8.2 key schema, no relational schema |
| 60 | §18 compact summary, no runtime blob |
| 61 | §6.4 durable pending action, no worker outbox |
| 62 | §17 ClientOnly UI architecture |
| 63 | §17.2 screen state |
| 64 | §17 UI Logic + UUID binding |
| 65 | §17.2 client cache/render |
| 66 | §6 mLua RPC networking |
| 67 | §7 DataSet snapshot/version |
| 68 | §17.4 node graph |
| 69 | §18 CombatReplayDirectorLogic |
| 70 | §18.2 Entity/GridView reuse |
| 71 | §17 popup/toast/modal |
| 72 | §7.2·§17.5 localization/accessibility |
| 73 | §19 threat model |
| 74 | §2.3·§6 validation/rate limit |
| 75 | §20 MSW logs/profiler |
| 76 | §20.2 Entity/RPC/Sync/DataStorage budget |
| 77 | §21 state/checkpoint recovery |
| 78 | §22 MSW test layers |
| 79 | §3·§30 static architecture review |
| 80 | §22.3 value/domain invariant tests |
| 81 | §22.3 table-driven/property cases |
| 82 | §5.4·§22 determinism scope |
| 83 | §18·§22 compact golden event |
| 84 | §14·§22 combat tests |
| 85 | §12·§22 exploration tests |
| 86 | §13·§22 AI score/path tests |
| 87 | §11·§15·§22 economy/growth tests |
| 88 | §6·§25 RPC contract tests |
| 89 | §8 DataStorage integration tests |
| 90 | §17 UI state/click/cleanup tests |
| 91 | §22 Maker-only chunked simulation |
| 92 | §20·§22 Private Release soak/profiler |
| 93 | §21 storage/CAS/Room fault scenarios |
| 94 | §23 MSW implementation phases |
| 95 | §13 AI work units |
| 96 | §32 Definition of Done |
| 97 | §24 script/data catalog |
| 98 | §12.4·§25 command/RPC catalog |
| 99 | §26 custom/compact event catalog |
| 100 | §10·§12.3·§14.4·§16 state machines |
| 101 | §27 DataStorage/RPC JSON |
| 102 | §31 requirements trace |
| 103 | §30 forbidden patterns/review |
| 104 | §33 implementation assistant prompt |
| 105 | §34 final acceptance |

## 30. 금지 pattern과 review checklist

### 30.1 반드시 거부

- UI Entity의 Server, ServerOnly, Multicast, @Sync
- Server method에서 UI Entity 직접 접근
- RPC 인수 any
- frame/tick마다 RPC
- frame/tick마다 DataStorage
- @Logic의 self.Entity
- @Logic의 OnMapEnter/OnMapLeave
- UI 숨김에 Visible 사용
- 해제하지 않은 Event/Timer/Tween
- @Sync 남용
- client 계산 damage/reward 신뢰
- DataStorage load 실패 후 save
- raw .ui/.model/.map 편집
- .codeblock, Global, Environment 수정
- 정렬되지 않은 pairs() 결과 의존
- 영구 deadline에 ServerElapsedSeconds 사용
- SpawnByModelId parent nil
- 빈 SpriteRUID
- Attack→Hit 우회 HP 차감
- 서로 다른 UserDataStorage의 ACID 주장
- SharedMemory를 durable DB/lock으로 사용
- Room/WorldInstance event를 durable bus로 사용
- full replay를 DataStorage에 무제한 저장
- server에서 localized sentence 생성

### 30.2 review

- target TileMapMode와 Body가 맞는가
- world unit으로 좌표를 계산했는가
- script 수명에 맞는 Logic/Component인가
- 모든 mutation이 sender/ownership/state/version을 검증하는가
- rate limit이 있는가
- DataStorage errorCode와 successKeys를 처리하는가
- dirty generation race를 막는가
- load gate가 있는가
- transaction key가 20개 이하인가
- CAS payload가 50KB 미만인가
- static data가 DataSet에 있는가
- locale은 ClientOnly인가
- Event/Timer handler가 정리되는가
- Builder와 refresh를 사용했는가
- positive runtime log가 있는가

## 31. 요구사항 추적

| 현재 제품 기준 | MSW 구현 | 검증 |
|---|---|---|
| 서버 권위 | ExecSpace + Player Bridge | sender·ownership tamper |
| 시작 캐릭터 3명 | Characters payload | first login default·중복 지급 없음 |
| 일반 탐험 소대 1개·3명 + 리그 별도 3명 편성 | Squads payload | 편성·대원 lock·3→1 구형 저장 migration·LEAGUE 보정 |
| 수동 1개·자동 소대별 | ActiveRun + PendingJobs | 동시 제한·취소·재접속 복구 |
| 원정대 리그 수동·자동 선택 | League.pendingMatch + ActiveRun/PendingJobs | 진행권 중복 소모 없음·열린 경기 재시작 거절·같은 접속의 자동→수동 인계 시 모드와 run을 원자적으로 변경·현재 모드와 다른 claim 무효·수동 run 불일치 차단 |
| 13·18·21노드 | UserDataSet | 규모별 node·edge validator |
| 총 4·6·8개 경쟁 소대 | 공개 snapshot + 생성 소대 | 외곽 시작점·중앙 보스·개인정보 비노출 |
| 등급·테마별 다수 몬스터 | headless encounter snapshot | 일반 후보 풀 최소 2종·복수 적 배치 |
| 자원 채집과 함정 하위 사건 | activity state + 미니게임 token | drag·판정·채집 재개 |
| 20Hz 전투 | pure headless engine | same seed step golden |
| Client replay | bounded cue + CombatReplayDirectorLogic/PlacementCombatPresenterLogic + AvatarGUIRenderer | HP·hit/death·재생 속도가 결과 불변 |
| 복합 정산 | Resources·Inventory·Characters·RunHistory + AppliedOps | duplicate claim no-op |
| 사용자별 Run | PlayerRunState/ProfileCode+runId | 동시 사용자 미혼합 |
| version concurrency | expectedVersion/UpdateAndWait | stale no mutation |
| 원정대 운영실과 제품 UI 흐름 | UIBuilder + Bridge + composite avatar pool | 운영실→소대→던전→방식→지도·결과 E2E, UI lint clean |

스킬·장비·몬스터·이벤트의 행 수와 장기 콘텐츠 범위는 각 마스터 데이터 부록에서 추적한다. 문서 행의 존재만으로 구현 또는 Maker 검증 완료를 주장하지 않는다.

## 32. Definition of Done

- .mlua가 feature folder 아래 있다.
- .codeblock을 직접 수정하지 않았다.
- Global/Environment를 수정하지 않았다.
- .map/.model/.ui를 Builder로 변경했다.
- map01의 MapleTile/Rigidbody 규칙을 지켰다.
- Spawn parent가 유효하다.
- SpriteRUID가 비어 있지 않다.
- UI access method가 ClientOnly다.
- mutation마다 sender/ownership/state/version/rate limit을 검증한다.
- DataStorage error/Credit/partial success를 처리한다.
- migration/load gate/dirty generation이 있다.
- locale key 누락이 없다.
- Event/Timer/Tween을 정리한다.
- 탐험 headless 전투가 20Hz step·동일 seed 결정성·bounded replay를 통과한다.
- 공개 사용자 snapshot과 서버 생성 소대가 규모별 roster를 구성하며 두 사용자의 Run 상태가 섞이지 않는다.
- 직접 조작형 확장 전투를 구현한 경우에만 Attack→Hit→HitEvent를 통과한다.
- Maker와 Private Release에서 저장을 검증한다.
- profiler 예산을 확인한다.
- refresh/build/play/positive logs/stop을 통과한다.

## 33. 구현 보조 AI 기준 prompt

~~~text
이 프로젝트는 MapleStory Worlds 프로젝트다.

매 turn:
1. msw-general을 먼저 로드한다.
2. msw-ui-system을 다음으로 로드한다.
3. platform, workspace, entity, authoring reference를 전부 읽는다.
4. 실제 map의 TileMapMode를 확인하고 matching platform reference를 읽는다.
5. 요청 domain skill과 required reference를 읽는다.
6. standard system이면 MSWPackages를 먼저 확인한다.
7. exact API는 Maker MCP와 NativeScripts에서 확인한다.
8. .model/.map/.ui는 Builder로만 변경한다.
9. .codeblock, Global, Environment는 수정하지 않는다.
10. refresh/build/play/runtime positive logs/stop으로 검증한다.

권위 계산은 ServerOnly다.
UI는 ClientOnly다.
UI의 요청은 Player/World Bridge의 Server method로 보낸다.
DataStorage는 load/cache/dirty/batch/CAS 규칙을 따른다.
SpawnByModelId parent는 nil이 아니다.
~~~

## 34. 최종 합격 조건

다음 질문에 모두 예라고 답할 수 있어야 한다.

1. 실제 map01의 MapleTile/Body/Foothold 규칙을 따르는가?
2. UI와 권위 상태가 분리되어 있는가?
3. 모든 Client mutation이 Player Bridge를 통과하는가?
4. senderUserId와 ownership을 서버가 검증하는가?
5. 탐험 전투가 ServerOnly 20Hz headless 판정인가?
6. Client replay가 권위 결과를 바꾸지 않는가?
7. 규모별 경쟁 roster가 익명화된 공개 사용자 snapshot과 서버 생성 소대로 구성되는가?
8. deterministic 보장의 범위를 pure core로 제한했는가?
9. PlayerData가 load gate와 generation save를 사용하는가?
10. logout save가 UserLeaveEvent의 Wait 호출로 끝나는가?
11. 정산이 per-user CAS saga로 재개 가능한가?
12. 여러 사용자 ACID를 주장하지 않는가?
13. Run이 Player Entity 또는 ProfileCode + runId registry에 귀속되는가?
14. 공유 Static map-root에 사용자별 Run 상태가 없는가?
15. static balance가 UserDataSet에 있는가?
16. server가 locale 문장을 만들지 않는가?
17. replay가 compact/bounded한가?
18. Builder/refresh workflow를 지키는가?
19. Maker/Private Release positive log가 있는가?
20. profiler와 DataStorage Credit 예산을 통과하는가?

## 35. 공식 근거

### 35.1 Native API

아래 선언을 본 문서와 교차 확인했다.

- Environment/NativeScripts/Service/DataStorageService.d.mlua
- Environment/NativeScripts/Misc/UserDataStorage.d.mlua
- Environment/NativeScripts/Misc/GlobalDataStorage.d.mlua
- Environment/NativeScripts/Misc/SortableDataStorage.d.mlua
- Environment/NativeScripts/Service/RoomService.d.mlua
- Environment/NativeScripts/Service/WorldInstanceService.d.mlua
- Environment/NativeScripts/Service/TimerService.d.mlua
- Environment/NativeScripts/Misc/DateTime.d.mlua
- Environment/NativeScripts/Service/RateLimitService.d.mlua
- Environment/NativeScripts/Service/HttpService.d.mlua
- Environment/NativeScripts/Service/DataService.d.mlua
- Environment/NativeScripts/Service/LocalizationService.d.mlua
- Environment/NativeScripts/Service/SpawnService.d.mlua
- Environment/NativeScripts/Component/PlayerComponent.d.mlua
- Environment/NativeScripts/Component/AttackComponent.d.mlua
- Environment/NativeScripts/Component/HitComponent.d.mlua
- Environment/NativeScripts/Component/AIComponent.d.mlua
- Environment/NativeScripts/Event/HitEvent.d.mlua

### 35.2 공식 package

- PlayerData: https://github.com/MSW-Git/MSWPackages/tree/main/player-data-package
- Inventory: https://github.com/MSW-Git/MSWPackages/tree/main/inventory-package
- Resource: https://github.com/MSW-Git/MSWPackages/tree/main/resource-package
- DropTableResolver: https://github.com/MSW-Git/MSWPackages/tree/main/droptable-resolver-package
- GameEvent: https://github.com/MSW-Git/MSWPackages/tree/main/game-event-package
- RecycleScrollView: https://github.com/MSW-Git/MSWPackages/tree/main/recyclescrollview-package

### 35.3 운영 원칙

- exact API/member는 구현 turn마다 다시 검색한다.
- package는 README와 충돌 검토 뒤 통합한다.
- 문서 수정만으로 runtime 동작을 주장하지 않는다.
- 실제 구현의 최종 증거는 Maker MCP play/log와 Private Release 검증이다.

## 36. 이적시장·우편함 기술 설계

### 36.1 권위와 저장

- 이적시장 전역 상태는 순수 상태 전이 로직과 별도 저장 어댑터로 분리한다.
- Published·Maker 모두 GlobalDataStorage CAS를 사용한다(`TransferMarketStorageLogic`). 2026-10-10까지 Maker는 서버 메모리에 시장을 두어, Maker를 껐다 켜면 방출 매물·입찰·환불이 사라지고 이미 차감된 입찰 메소만 남았다. Maker 테스트 플레이의 DataStorage는 플레이를 끝내도 유지되므로(설정 → 데이터 스토리지에서만 초기화) 이제 재시작 뒤에도 매물·입찰이 이어진다. 2026-10-21부터 매물은 시스템 일일 매물(`SYSTEM_DAILY`)뿐이며 생성 때 정한 마감까지 열린다. 유저 방출 매물(`USER_RELEASE`)은 더 만들지 않고, `USER_LISTING_MS`·`AUCTION_MS` 카탈로그 값은 읽지 않는다. 서버가 마감·정산한다. Maker와 출시 환경은 저장소를 공유하지 않는다.
- 현행 시장 조회는 `RequestQueryTransferMarketPage` → `QueryMarketPage` → `BuildMarketPage`로 전체 매물/내 최고 입찰 필터를 적용한 뒤 서버 페이지를 반환한다. 페이지 최대 크기는 `PUBLIC_LISTING_MAX_ROWS`(24), 현행 UI 요청은 6행이며 `pageIndex/pageSize/pageCount/totalCount/filter`를 검증한다. 정렬은 남은 시간·매물 ID 순이다. 기존 `BuildMarketView`의 24개+내 입찰 DTO는 구형 호출과 명령 응답 호환용으로 유지한다. `PlaceBid`는 이 제한된 DTO 대신 저장 상태의 대상 매물을 서버에서 검증한다.
- Player UserDataStorage와 전역 저장을 하나의 원자 트랜잭션으로 가정하지 않는다. 2026-10-21부터 방출은 전역 시장을 쓰지 않는 계정 단독 저장이다(이전의 `RESERVE_RELEASE → 로컬 저장 → ACTIVATE_RELEASE` saga와 `CANCEL_RELEASE`·`RECONCILE_RELEASES`·`PublishRelease`는 제거했고, 해당 명령은 `MARKET_ACTION_INVALID`로 거절한다).
- 방출 커밋 UoW는 Characters·PendingJobs·Resources에 Squads·Inventory·GeneralMail(우편함이 있을 때)을 더한다. `ReleaseCharacter_CommitLocal`이 `RemoveCharacterFromAllSquads`→`DetachCharacterForMarket`→`SellOptimizedForCharacter`를 먼저 적용하고 실패하면 전체를 롤백한다. 방출 식별자는 `releaseId = "release:" .. clientActionId`이며 정리는 작업 ID `market-release-cleanup:<releaseId>`를 쓰고 재실행 시 더 지울 것이 없어 멱등이다. 성공 로그 `DE-MARKET RELEASE_CLEANUP`에 판매 장비 ID와 `saleGold`를 남긴다. 귀속 장비 판매가는 `PlayerInventorySupportLogic.PriceOptimizedSale`이 분해 보상 메소 규칙으로 계산한다(2026-10-09, 이전에는 `DestroyOptimizedForCharacter`로 소멸). 2026-10-10부터 판매 대금 총합은 같은 UoW에 참여한 GeneralMail 도메인에 `PlayerGeneralMailComponent.DeliverEquipmentSaleProceeds("market-release-sale:<releaseId>")`로 우편 1통(`templateId=EQUIPMENT_SALE_PROCEEDS`, 첨부 `{"items":{"gold":N}}`, 90일, 문구 `SystemTextData`의 `equipment.sale.mail_*`)을 넣는다. 같은 키의 `delivered`·`mail:<키>`가 있으면 추가하지 않는다. `GENERAL_MAIL_ENABLED`가 꺼졌거나 우편함을 읽지 못했거나 저장 한도(`warnBytes`)를 넘으면 같은 키로 `AddGoldOnce` 즉시 지급한다. 이적 보상금(`ReleasePayout(snapshot)`)은 같은 UoW에서 `market-release-payout:<releaseId>` 영수증으로 즉시 지급한다. 실패 시 전체 롤백하며, 재실행은 판매할 장비가 없어 `saleGold=0`이다. 결과 payload의 `saleGold`·`saleMailed`로 클라이언트가 보상 연출 카드를 정한다. 우편 배지 갱신은 응답 뒤 브리지(`GameRequestBridgeMarketLogic`/`GameRequestBridgeFacilityLogic`)가 `NotificationBadgeProjectionLogic.PushMail`로 한다. 은퇴 수령(`FacilityJobApplicationLogic.ClaimLifecycleJobMode`)도 정리 직후 `SellRetiredMemberGear`로 같은 판매·우편을 수행하며 키는 `retirement-cleanup:<jobId>`(판매)·`retirement-sale:<jobId>`(우편)다. 판매는 최초(비중복) 수령에서만 실행하고 중복 수령은 `SellRetiredMemberGear`를 부르지 않는다(판매 기능 전에 은퇴한 대원의 창고 장비 보호). 판매 대상(`OptimizedItemsFor`, 견적과 공용)에서 잠긴 장비와 `starter-package-weapon`은 빼며, 은퇴 판매는 각인 선택이 남은 장비를 건너뛰고 창고에 남긴다(방출은 `ValidateReleasePreparationData`가 이런 장비가 있으면 `ITEM_LOCKED`로 방출을 막는다, 2026-10-10).
- `RemoveForMarket`는 Characters 공용 `lastActionId`만으로 중복 성공을 반환하지 않는다. 버전·잠금·정원 검사 후 실제 대원을 제거하며, `ReleaseCharacter_CommitLocal`도 `mutated=true`와 대상의 명단 부재를 확인해야 보상을 진행한다. 같은 방출의 재시도는 `ReleaseCharacter`가 자격 검사보다 먼저 `Resources.appliedOps["market-release-payout:<releaseId>"]` 영수증과 대상 부재를 확인해 `duplicate=true`, 보상 0의 성공을 반환한다(재지급·보상 연출 없음). 같은 요청 ID로 아직 남아 있는 다른 대원을 방출하려 하면 `OPERATION_FINGERPRINT_CONFLICT`로 거절한다. 영수증은 기존 FIFO 보존 한도로 정리될 수 있으며 그 뒤의 재시도는 대상 부재로 `CHARACTER_NOT_FOUND`가 되어 역시 재지급하지 않는다. 새 저장 필드나 기존 ID 재해석은 없다(2026-10-13, 2026-10-21).
- 2026-10-21 이후 방출은 `marketReleaseOutbox`를 기록하지 않는다(`EnqueueMarketRelease` 제거). 이전 방출이 남긴 행은 그 방출의 제거·보상이 이미 저장됐다는 증거일 뿐이므로 `ReconcileReleaseOutbox`가 시장에 아무것도 게시하지 않고 PendingJobs 단독 UoW(`MARKET_RELEASE_OUTBOX_RECONCILE`, ACK 작업 ID `market-release-retired:<listingId>`)로 확인 처리한다. LoadComplete/LoadSucceeded가 참이고 로컬 저장이 진행 중이지 않을 때만 수행하며, 저장 실패는 롤백해 행을 보존하고 다음 조회·재접속 복구(MARKET_RELEASES continuation)에서 다시 시도한다. 분기 키와 행 형식은 계속 읽으므로 구형 저장도 그대로 로드된다.
- `REFRESH`는 더 이상 다른 판매자의 계정 저장을 읽지 않는다(`FindCommittedReleases`·`LoadReleaseOutbox` 제거). 대신 `RetireLegacyUserListings`가 `USER_RELEASE` 중 `RELEASE_PENDING`과 입찰 없는 `LISTED`를 `DELETED`(`deletedReason=RELEASE_LISTING_DISCONTINUED`, 대원 스냅샷 제거, 버전 증가)로 닫고, 기존 `PlanRetiredListings`/`ArchiveRetiredRecords`가 다음 쓰기에서 보관 기록(`retired:`, 판매자 `mr:`)으로 옮긴다. 영입 권리·환불은 만들지 않는다(방출 보상은 방출 때 지급됨).
- 입찰이 성립한 구형 `BIDDING` 유저 매물은 저장된 `auctionEndsAtUtcMs`까지 입찰을 받고 `ProcessDueListings`/`FinalizeListing`이 낙찰 영입·환불·알림을 만든다. 입찰 없는 구형 `LISTED` 유저 매물은 닫히는 중이므로 `ApplyBid`가 첫 입찰을 `LISTING_NOT_AVAILABLE`로 거절하며, DEBITED 의도의 재시도는 이 기록된 거절로 기존 보상 경로를 탄다.
- 경쟁 입찰·마감은 전역 listing version/CAS로 직렬화한다. 시스템 매물의 마감은 생성 때 정해지며 입찰로 연장하지 않는다.
- 입찰은 후보 상태의 검증·직렬화 가능 여부를 먼저 검사하고, 확인한 전역 `marketVersion`과 대상 `listingVersion`, MARKET_BID/DEBITED 의도·escrow 차감을 Resources에 원자 저장한다. 지문은 계정·매물·금액의 JSON 배열이고 전역 요청 ID는 서버가 발급한다. 새 의도는 대상 매물이 그대로면 다른 매물·우편 변경 뒤에도 재시도하며, listingVersion이 없는 기존 의도는 종전 전역 버전 비교를 유지한다. bidOperations의 기존 결정 확인은 버전 비교와 다른 매물의 마감 처리보다 먼저 수행한다.
- `PreparePersistenceDraft`가 환불 용량 예측과 실제 저장 준비의 공통 초안을 만들며, 예측만으로 컴포넌트를 변경하지 않는다. `PrepareMarketBidDebit`는 기존 소유자별 pin을 적용한 Resources 정리 뒤 신규 차감 상태가 `warnBytes`(24,576) 안에 드는지 확인한다. `maxBytes`(30,720)와의 차이는 결정/ACK 저장 여유로 남기고 부족하면 UoW를 되돌려 차감 저장 전에 거절한다. `SupportCanEvictFinancialReceipt`는 개수·바이트 정리에 공통으로 쓰이며 완료·ACK된 financialOps도 FIFO 정리한다. DEBITED·ACK 대기·미지원 상태·영구 보유권/공유 지급 증거는 보존한다. 이력 상한 64와 저장 스키마·키를 변경하지 않는다.
- 전역 결정 확인 → 로컬 COMMITTED 또는 COMPENSATED 저장 → ACK_BID → 로컬 marketAckPending 해제 저장 순서다. 전역 결과가 불확실하면 차감 의도를 보존하고 재시도하며, 확정된 거절에만 원래 차감액을 한 번 환불한다. 미해결 입찰은 계정당 한 건으로 제한한다. 전역 결정이 없고 새 의도의 대상 listingVersion이 증가했으면 이전 CAS가 반영될 수 없으므로 BID_STATE_CHANGED로 보상한다. listingVersion이 없는 기존 의도에만 전역 marketVersion 증가를 같은 근거로 사용한다. 용량 부족으로 기록을 추가할 수 없을 때도 기존 상태의 version만 CAS 갱신해 늦은 입찰을 차단한 성공 응답을 받은 뒤 보상한다. 버전 역행이나 복구 CAS 결과 불명은 보상 근거가 아니다.
- 계정 차감/수령 저장이 정상 ACK된 뒤 공유 처리만 실패한 경우도 `DeferConfirmedMarketWork`가 MARKET_BIDS / MARKET_ENTITLEMENTS continuation을 등록한다. 재접속 시 clean Resources의 MARKET_BID·refund marketAckPending 및 Characters의 수령 영수증을 같은 worker에 연결한다. 재확인·roll-forward 스위치 OFF는 새 실행만 멈추고 원래 영수증을 보존한다. ACK 미완료 표식이 없는 오래된 boolean 환불 영수증은 기존 fresh 조회의 재지급 없는 ACK 경로를 유지하며 부재한 표식을 추정해 새 거래를 만들지 않는다.
- `PlayerResourceMarketDomainLogic.PendingBids`가 미완료 입찰의 단일 판정이며 신규 입찰·복구·초기화가 공유한다. MARKET 범위의 운영자 초기화는 저장된 작업의 현재 권한 확인 → 미완료 입찰 정산 → 최종 백업 → 계정 초기화 → 공유 purge 순서다. 정산 실패 시 초기화를 보류하며 `ApplyAccount`도 남은 미완료 의도를 거절한다. 거래 영수증 삭제로 초기화를 우회하지 않는다.
- 전역 초기화: native `UpdateAndWait`는 없는 key를 만들지 않는다(2026-10-10 Maker에서 빈 expected value 갱신이 1000002를 반환해 시장 조회가 `MARKET_STORAGE_INIT_1000002`로 실패함을 확인). `TransferMarketStorageLogic.InitializeState`가 `DE_MARKET_INIT_V1` SortableDataStorage의 `<저장소명>:<상태 key>` 원자 증가 번호 1을 받은 서버 하나만 선출하고, 선출 서버도 한 번 더 새로 읽어 비어 있을 때만 빈 aggregate를 `SetAndWait`로 한 번 쓴다(2026-09-08 이전 빌드는 같은 key를 일반 Set으로 만들었으므로 기존 매물이 있으면 절대 덮어쓰지 않는다). 선출되지 않은 서버는 재조회만 하고, 아직 비어 있으면 재시도 가능한 실패로 닫는다. 쓰기 전 읽기 실패와, 할당량 거절(1000005)이면서 새 조회로 부재가 증명된 경우만 번호를 0으로 되돌린다. 시간 초과 등 결과가 불명확한 생성은 번호를 되돌리지 않는다.
- 작은 상태는 기존 v1 문서를 유지한다. 일반 CAS 문서가 49,968 bytes를 넘거나 이미 분할된 상태라면 `MARKET_PARTS_1` 물리 envelope(schema 2)를 같은 `market:v1` key에 저장한다. listings/listingOrder/refunds/acquisitions/mails/appliedOps/bidOperations/metadata 8개 필드를 각각 최대 4,000 UTF-8 bytes의 불변 조각으로 분할한다. 논리 schema·ID·미수령 권리·영수증은 유지한다. 최초 전환 원본 v1 문자열의 별도 백업과 새 조각 전체를 BatchSet으로 확인한 뒤 작은 head만 CAS로 게시한다. 바이트가 같은 필드는 재사용하며 확정 CAS 뒤 교체된 조각만 정리하고 원본 백업은 남긴다. 현재 head의 누락/손상·알 수 없는 코덱은 저장을 차단한다. 명시적으로 충돌한 CAS는 `DiscardUnpublishedParts(plan.values)`로 그 시도에서 새로 쓴 미게시 키만 회수한다. 조각 staging이 부분 실패하면 head CAS를 보내지 않고 성공 ACK가 확인된 미게시 키를 같은 정리 경로로 회수한다. 성공 여부가 불명확한 staging 키와 결과 불확실 CAS의 조각, 재사용 조각·원본 백업은 삭제하지 않는다. 삭제 API 실패/누락 ACK는 `UNPUBLISHED_PARTS_PENDING` 경고를 남기며 충돌 결과와 정상 head를 바꾸지 않는다. 이미 분할된 head의 writer는 필드별로만 직렬화한다. 실제 BID 쓰기의 승인은 저장 계획이 담당하며 전체 aggregate를 추가 직렬화하던 중복 검사를 제거했다. 차감 전 `PrepareBid`의 직렬화 사전 검사는 유지한다. 분할 후 구형 writer는 schema 2를 거절하므로 롤백도 새 reader를 유지해야 하며, 원본 백업으로 이후 거래를 덮어쓰지 않는다. 논리 상태 전체 조회·CAS 경합은 남으므로 실제 저장 크레딧·누적 부하 검증은 별도다.

### 36.2 지연 정산

- 마감 시 승자 계정을 오프라인 직접 수정하지 않는다. acquisition/refund/mail outbox를 생성한다.
- 유저가 이적시장 또는 우편함을 조회할 때 마감된 유료 경매를 먼저 정렬해 모든 만료 매물을 한 REFRESH에서 finalize한다. 환불·낙찰 대원은 미수령 우편으로 남기며 조회만으로 새 지급을 하지 않는다. 이미 로컬 지급 영수증이 저장된 권리만 공유 ACK를 복구한다.
- 낙찰 대원(acquisition)은 조회만으로 들이지 않는다(2026-10-10). `WithAcquisitionMails`가 아직 들이지 않은 PENDING acquisition마다 MARKET 우편 행(`mailId = entitlementId`, `claimable=true`, 첨부 `{character={name}}`)을 응답에 덧붙이며, 공유 시장 레코드의 수령권 자체가 우편이므로 새 저장 필드·스키마가 없다. 이 버전 이전에 낙찰된 수령권도 같은 우편으로 보인다. 유저가 [받기]/[모두 받기]를 누르면 `RequestClaimMarketAcquisition`(`entitlementId`, ""는 전부) → `ClaimMarketAcquisition` → `SyncEntitlementsClaiming(claimIds)`가 그 수령권만 정원 검사 후 가져오기·저장·ACK하고 계약 연출을 보낸다. 기존 `marketAcquisitionReceipts`로 재시도·중복 클릭에도 한 번만 들어온다. 이미 들인 수령권(영수증 또는 구버전 자동 수령으로 생긴 `MARKET_` 행)은 우편으로 다시 내놓지 않고 조회 때 ACK만 한다. 정원 부족(`ROSTER_CAPACITY_FULL`)·검증 실패(`MARKET_CHARACTER_INVALID`)는 그 수령권을 미확인 상태로 보류해 우편을 남긴다. 받은 우편은 수령권이 ACK되며 목록에서 사라진다(별도 수령 기록 없음). 롤백 시에도 수동 수령 정책과 §36.1의 분할 reader를 유지해야 한다.
- 경쟁 입찰 환불도 `WithAcquisitionMails`가 MARKET 우편(`mailId=refund entitlementId`, 메소 첨부, 만료 없음)으로 투영한다. 기존 `RequestClaimMarketAcquisition` RPC는 `acquire:`와 `refund:` ID를 받으며 빈 ID는 두 종류의 전체 수령이다. 새 환불 생성 시간은 선택 필드로 보충하고 구형 권리도 그대로 수령한다. `AddGoldOnce`·금액 영수증 저장 이후에만 공유 ACK하며 구형 boolean 영수증은 재지급 없이 보충한다. 클라이언트는 성공한 메소 수령만 획득 오버레이로 보여 준다. `SyncEntitlementsClaiming`은 이미 지급된 권리를 먼저 ACK 복구하고, 실제 `SupportAddGoldOnce`의 직렬화 결과와 Resources `warnBytes`(묶음 목표)/`maxBytes`(차단 상한)로 신규 환불 묶음을 구성한다. `SyncEntitlementBatch`마다 지급 저장→공유 ACK를 끝내며 ACK 불확실 시 다음 묶음을 중단한다. 한 건도 상한에 들어가지 않으면 `MARKET_REFUND_STORAGE_FULL`로 미수령 권리를 유지한다. 뒤 묶음 실패 때 이미 지급된 분량은 성공한 일부 수령으로 반환하고 남은 우편을 보존한다. 대원 수령은 환불 처리 후 기존 정원/검증 규칙으로 처리한다.
- 조회의 `SyncEntitlements`가 기존 지급 복구·로컬 저장 실패를 반환하면 `QueryMarket`·`QueryMailbox`는 성공 응답을 만들지 않고, `PlaceBid`도 새 입찰 의도와 차감 전에 종료한다. 명시적 일괄 수령은 앞서 확정한 묶음이 있으면 그 지급 사실과 남은 우편을 함께 응답하며 이미 지급한 분량을 롤백하지 않는다. 로컬 지급이 확정된 뒤 공유 ACK만 지연된 `ok=true / MARKET_ACK_PENDING`은 기존 영수증을 유지한 채 정상 복구 대상으로 취급한다.
- `ProjectAfterEntitlements`는 확인된 REFRESH snapshot에서 이번에 처리한 ID만 제외해 응답한다. 지급 영수증이 로컬 보존 한도로 정리되어도 받은 우편을 다시 표시하지 않는다. 변경 없는 시장/우편 조회는 REFRESH 1회 읽기다(2026-10-21 방출 예약 대조 읽기 제거, 그 전에는 2회). `MarkMailRead`는 READ_MAIL이 확인한 state에서 환불·낙찰권을 합쳐 응답하므로 후속 조회 실패로 첨부를 잃지 않는다. 응답은 해당 확인 시점의 snapshot이며 이후 다른 유저의 거래는 다음 조회에서 반영한다.
- 공개 매물 DTO의 `maximumBid`는 기존 `BID_AMOUNT_MAX`, `isOwnListing`은 조회자와 판매자의 일치 여부를 투영한다(표시용 안내만 바꾸며 입찰을 막지 않는다. 2026-10-10부터 `ApplyBid`는 판매자 본인의 입찰도 받는다). 저장 매물·계정 스키마·영구 키·영수증을 변경하지 않는다. 구형 DTO에 두 표시 필드가 없더라도 클라이언트는 읽을 수 있으며 최종 입찰 검증은 서버가 맡는다.
- 캐릭터 인계는 `marketAssetId`, 환불은 `entitlementId`, 방출 보상은 `market-release-payout:release:<clientActionId>` 영수증으로 중복을 막는다(2026-10-21 이전 방출은 `listingId` 기반).
- 환불 영수증은 amount와 marketAckPending을 저장한다. 전역 ACK 이전에는 일반 appliedOps 개수/바이트 정리에서 제거하지 않고, ACK 후 새 로컬 UoW에서 해제한다. 전역 ACK만 성공한 뒤 끊겨도 다음 조회가 로컬 미해제 영수증을 대조해 정리한다.
- 아직 남아 있는 구형 boolean 환불 영수증은 재지급 없이 pinned 기록으로 변환한다. 이미 삭제된 과거 영수증까지 복구한다고 가정하지 않는다.

### 36.3 공식 메일 package 평가

공식 mail-package의 수신/읽음/만료 데이터 계약을 참고하되, 현재 프로젝트는 DefaultPlayer `PlayerMail`과 독립된 `PersistenceDomainData` 기반 13개 논리 도메인 저장 관리자를 이미 사용하므로 package 전체를 직접 부착하지 않는다. 프로젝트 native mailbox adapter가 동일한 읽음·만료 의미를 제공하고 기존 저장 hook 충돌을 피한다.

### 36.4 필수 검증

2026-10-13에는 환불 우편·서버 페이지·분할 저장·입찰 버전·일괄 마감의 호스트 회귀를 추가했다. 사용자 지시로 수정 후 Maker 검증은 수행하지 않았다. 실제 실행 수치, 합성 구형 저장 형식과 운영 사본의 구분, 기존 정적 감사 실패 및 재개 조건은 [Private Release 매트릭스](../Operations/Private_Release_Verification.md)의 이적시장 수정 절을 따른다. 아래 Maker 결과는 수정 전 이력이다.

2026-10-09 후속 Maker 검증에서 이적시장 실제 조회·매물 5개 표시, 입력/중복 요청 차단, 응답 유실 후 재조회와 선택·입력·스크롤 유지를 확인했다. 실제 서버 도메인의 분리 사본으로 입찰 차액·환불·마감·낙찰을 검사했으며 원본 시장 상태는 유지했다. 챔피언십·플레이오프 검증도 같은 실행에서 완료했다. 최종 빌드 Error 0/Warning 0, 최종 재검사 구간 normal Error 0이며 강제 응답 유실 Warning 2건은 예상 결과다. 운영 DB 거래·재접속·다중 계정 경합 검증과 구분하며 상세 근거는 [런타임 검증 기록](../Operations/Runtime_UI_Verification.md)에 보관한다. 아래 2026-10-08의 Maker 미수행 기록은 당시 호스트 검증의 범위다.

2026-10-08 코드 검토에서는 시장 회귀 40개와 `market_request_state_regression.py`의 UI 회귀 12개, `security_hardening_regression.py`의 177개 시나리오·494개 RPC 입력 경계 검사가 통과했다. 실제 mLua 메서드 본문을 호스트 Lua와 저장·네트워크 대역으로 실행한 결과이며 Maker 빌드·화면·운영 DB 검증은 수행하지 않았다. 구형 시장 v1/헤더 생략 형식의 테스트 데이터에서 미수령 권리·대기 방출·영수증·알 수 없는 확장 필드의 저장 후 재로드를 확인했고, 신규 표시 필드가 없는 공개 DTO도 읽는다. 저장 형식·영구 키는 바꾸지 않았다. 전체 정적 보안 검사에는 문의/시연 RPC 경계의 별도 오류가, 전체 로케일 생성 검사에는 기존 정렬·CoreVersion 불일치가 남아 있으므로 전체 출시 검증 통과로 해석하지 않는다.

2026-09-08 통합 당시 보안 회귀 172개 시나리오·381개 RPC 경계 검사와 정적 검사를 통과했다. Maker에서는 이적시장 Navigate 완료, `MODAL/TRANSFER_MARKET` 소유권과 조회 RPC 응답 OK를 확인했다. 당시 우편함은 `FEATURE_DISABLED`여서 데이터 조회 성공으로 세지 않았다. 그 실행은 아래 전체 시나리오 중 빈 우편함 직렬화·방출 견적/취소·Private Release 다중 계정 거래를 증명하지 않는다. 당시 근거는 [통합 검증 기록](../../Archive/Operations/20260911/UI_Branch_Merge_Verification_20260908.md), 장애 주입 범위는 [보안 구현 기록](../../Archive/Operations/20260911/Security_Hardening_20260908.md)에 보존한다. 현행 실행 절차와 미결 관리는 [런북](../Operations/Release_Runbook.md#이적시장-미완료-거래-복구)과 [Private Release 매트릭스](../Operations/Private_Release_Verification.md)를 따른다.

- pure probe: 고정 방출 보상, outbid 환불, 낙찰 acquisition/mail, UTC 일일 5명, 무장비. 2026-10-21부터 방출은 매물을 만들지 않으므로 첫 입찰 24시간·7일 무입찰 삭제는 이미 게시된 구형 경매에만 해당한다.
- Maker runtime: 홈→이적시장/우편함, 실제 RPC 결과, 빈 우편함 직렬화, 방출 견적/취소, 화면 소유권과 Error 0.
- Private Release: 2계정 이상 동시 입찰, 재접속 환불/획득, 시스템 매물 마감 실제 deadline, 방출 보상·판매 우편 도착.

## 37. 리소스와 프레젠테이션 자산 유지보수

### 37.1 중앙 카탈로그

- 런타임 교체 자산은 `PresentationAssetData`의 안정 `assetKey`로 논리/default 계약을 조회하고, `PresentationAssetVariantData`가 같은 logical key의 `pcRuid`/`mobileRuid`를 최종 해석한다. `displayName`은 바꿀 수 있지만 이미 사용 중인 키는 바꾸지 않는다.
- 캐릭터 조립 파츠, 장비 착용 RUID/아이콘, 몬스터 동작 세트는 각각 전용 시각 데이터셋에서 관리한다.
- UI 아이콘의 `avataritem`·`skeleton`·`animationclip`은 `thumbnail://<RUID>`, Costume 장착과 월드 렌더러는 plain RUID를 사용한다.
- `background` 타입은 `SpriteGUIRendererComponent.ImageRUID`가 아니라 현재 맵 루트 또는 직계 `Background` 자식의 `BackgroundComponent:ChangeBackgroundByTemplateRUID()`에 전달하며, 던전 선택 배경은 `DUNGEON.<dungeonId>.MAP_BACKDROP` asset key로 조회한다. 현재 배경 타입은 적용 게이트가 아니며, 적용 전 타입별 원본 값을 캡처해 화면 이탈 시 대응 API로 복구한다.
- 같은 몬스터의 stand/move/hit/die는 가능하면 같은 resource pack에서 선택하고, 스킬 효과와 projectile은 `skillId`·`projectileKind`로 연결한다.

### 37.2 교체 절차

1. 공식 리소스 검색에서 가능하면 resource pack을 먼저 찾고 실제 리소스 타입을 확인한다.
2. 대상 logical key의 실제 RUID는 `PresentationAssetVariantData`에서 교체한다. PC/mobile 공통 변경이면 base fallback인 `PresentationAssetData.ruid`도 동기화하고, 모바일 전용 변경이면 `mobileRuid`만 바꾼다.
3. 정적 UI 자산은 UIBuilder, 모델은 ModelBuilder, 맵은 MapBuilder를 사용하며 구조 JSON을 직접 고치지 않는다.
4. 빈 RUID·중복 키·끊긴 참조를 콘텐츠 검증기가 차단하도록 유지한다.
5. Stop → Refresh → build log → Play → runtime log → 실제 화면 순서로 검증한다.

`map01`은 기존 가져오기 맵의 지형·장식을 제거한 최소 실행 맵이다. MapLayerComponent와 TileMapComponent는 없으며 단색 Background와 SpawnLocation만 맵 루트 아래에 둔다. 원정대 조우·채광 장면은 ManualExplorationUI의 ActivityRoot에서 표시한다.

## 38. 씬 객체 소유권과 계층

- 가져온 foothold, rope, tile map, map layer, map object, NPC, portal은 환경 영역이다. 시각적 폴더 정리를 이유로 이름이나 부모를 바꾸지 않는다.
- 플레이어 저장·권한·요청 Bridge·활성 Run은 Player Entity와 ProfileCode 소유이며 정적 map root에 두지 않는다.
- 새 map-scoped 객체가 실제로 필요할 때만 `Gameplay`, `SpawnAnchors`, `Presentation`, `Debug` 루트를 사용하고 빈 정리용 Entity는 만들지 않는다.
- 반복 Entity는 `.model` 템플릿으로 만들며 큰 inline component 묶음을 복제하지 않는다.
- UI는 `UIGroup → ScreenRoot → Window/Dim → Content`를 기본으로 하고 한 문서가 한 기능 surface를 소유한다. 런타임은 UIBuilder가 주입한 UUID binding을 사용한다.
- 수명은 세계 전체 `@Logic`, 맵 수명 map-entity `@Component`, actor 수명 actor `@Component`로 나눈다.

## 39. 데이터 유지보수 계약

- 정적 마스터는 `*.csv + *.userdataset` 쌍이며, 플레이어 진행은 `PersistenceDomainData.csv`에 등록된 ProfileCode UserDataStorage의 13개 논리 도메인(`PlayerCore`, `Characters`, `Squads`, `ActiveRun`, `Resources`, `Inventory`, `PendingJobs`, `RunHistory`, `QuestProgress`, `AchievementProgress`, `GeneralMail`, `GameplayFactOutbox`, `League`)에 기록한다. `PersistenceAccountLayoutLogic`은 PlayerCore+Resources와 QuestProgress+AchievementProgress+GameplayFactOutbox를 두 값에 묶고 나머지는 독립 저장하여 권위 루트 10개를 사용한다. 영구 유료 차원 결정 영수증은 같은 UserDataStorage의 `PaidCrystalV1:*` 별도 키로 보존한다. 온보딩의 flow/step/completed/skipped/grantGeneration/rewardGranted는 `Resources.tutorialState`에 둔다.
- 화면 문구는 LocaleDataSet에 두고 저장 데이터에는 번역 완료 문장을 넣지 않는다. 알고리즘 계약은 코드에, 운영 중 바뀌는 밸런스 값은 CSV에 둔다.
- 각 도메인 Catalog/Repository가 한 번 읽고 타입 변환·중복 ID·참조 무결성을 검사한다. `MasterDataRepositoryLogic`은 호환·준비도 조합 경계이며 모든 도메인의 신규 조회를 중앙으로 모으지 않는다. 도메인 로직이 `_DataService:GetTable()`을 반복 호출하거나 같은 표를 복제하지 않는다.
- 로그인은 `BatchGetAndWait`, 주기·퇴장 저장은 재화 순증감이 없으면 dirty key의 `BatchSetAndWait`, 있으면 운영 이력을 동봉한 `TransactSetByInfoAndWait`, 최초 생성·스키마 확장·소유자 이전은 `TransactSetAndWait`를 사용한다. 일반 UoW 저장의 제한된 단일 키 Batch와 경제 Transact 구분은 §8.3을 따른다.
- 저장 callback은 시작 generation과 일치할 때만 dirty를 해제한다. 정산 claim과 자동 탐험 dispatch/claim처럼 복구 경계가 중요한 전이는 변경한 도메인 집합을 명시해 원자 저장한다. 전체 계정 13개 논리 도메인의 물리 루트 저장은 의도적으로 `SaveEveryDomainAtomicAndWait`를 호출한 경우에만 허용한다.
- CSV 헤더와 안정 ID를 함부로 바꾸지 않고 참조 ID가 실제 행을 가리키는지 검증한다. 새 마스터는 담당 Catalog 로더·중앙 데이터 등록 정보·콘텐츠 참조 무결성 검증에 함께 등록한다.

## 배치 전투 책임 분리

| leaf | 책임 |
|---|---|
| `CombatGridGeometryLogic` | 56칸 좌표·육각 거리·인접 칸 공통 계산 |
| `PlacementCombatGridLogic` | 실제 rangeCells·점유·양 팀 접근 경로·확정 이동 후크 |
| `PlacementCombatPresenterLogic` | 배치 준비·시작 요청, 보드 배우·HP/MP·드롭·공격 cue 표시와 종료 정리 |
| `PlacementCombatManaLogic` | 아군 MP 충전·전량 소비·시험용 MANA_SKILL cue. 실제 추가 피해는 미구현 |
| `CombatDropCueDomainLogic` | 기존 몬스터 드롭·보상 증가량을 DEATH cue에 연결하는 순수 값 처리, 지급·RNG 변경 없음 (`CombatDropPresentationLogic.Attach`는 호환 위임) |
| `UIFloatingIconFxLogic.PlayDrop`·`BeginDropPickup`·`UpdateDropPickup` | 공통 포물선·3~4회 회전·정방향 착지. 일반 몬스터·탐험대 전투 승리 시 종료 대기 절반에 생존 아군에게 낮은 포물선으로 흡수·도착 제거. 마감 시계 공유와 소유자별 정리, 보스·패배 제외 |
| `CombatSpatialCatalogLogic` | 기존 스킬·투사체 호환 수치 검증/조회 |
| `HeadlessCombatEngagementLogic` | 칸 거리 최근접 타겟·도발 락 해석 |
| `CombatColliderLogic` | 공격자의 rangeCells 안 후보, 안정 정렬, `maxTargets`, 칸 착탄 |
| `HeadlessCombatActionLogic` | `alive`와 `hp > 0`을 만족하는 유닛의 기절·선딜·회복·쿨다운·이동 처리 후 새 결정, MP 고유 스킬 발동 또는 일반 스킬/공격 |
| `HeadlessCombatEffectLogic` | 피해, i-frame, 회복·상태·도발; 배치 전투의 위치 변경·넉백 비활성화 |

`CombatDeterminismFixtureLogic.RunDiagnostics`는 Maker 서버에서 생산 코드를 같은 시드로 두 번
실행해 일반 속성, 임시 피해감소, 보스, 다수 난전, 라이벌, HP 0 진입의 6개 시나리오 지문을 비교한다.
로그에는 `SIM_RULE_VERSION`과 정규화된 전투 mLua/CSV `sourcePin`을 함께 남긴다.
`combat_regression.cjs`는 현재 소스, 런타임 로그, 기대 지문 JSON의 버전·핀·시나리오 집합을
1:1 대조하며 하나라도 오래됐으면 `RUNTIME_LOG_STALE`, 결과가 다르면
`FINGERPRINT_MISMATCH`로 실패한다.


릴리스 전투 회귀 검증은 Maker 서버의 `CombatDeterminismFixtureLogic:RunDiagnostics()`으로 수행합니다. `CombatFixtureLogic:RunPlacementRegression()`은 별도 배치 진단용 진입점입니다. 일반 속성·임시 피해감소·보스·다수 유닛·라이벌·HP 0 진입의 6개 시나리오를 같은 시드로 각각 두 번 실행하여 결과와 cue의 결정성, 아군·몬스터 양쪽의 인접 한 칸 이동, 점유 충돌 없음, 공격자의 rangeCells 이내 사거리, 기존 횡 이동 cue 미발생을 검사합니다. 이전 횡 전투 기대 지문은 새 규칙의 통과 근거로 사용하지 않습니다.


### 저장·UI 책임 경계 (2026-09-08)

목표 저장 입력의 호환 경계: QuestProgress·AchievementProgress는 `ObjectiveProgressPayloadPolicyLogic.Normalize`에서 지원 V1·기존 컬렉션의 무버전/V1·유한 비음수 정수 시각을 먼저 확인한 뒤, 없는 컬렉션과 구형 UTC 시각만 같은 규칙으로 보충·변환한다. `GetData`와 `CreateWorkingCopy`가 이 경계를 공유하며 기존 facts·진행 행·claimed·알 수 없는 추가 필드는 유지한다. GameplayFactOutbox의 `NormalizeData`는 지원 V1의 pending 맵 또는 중복 ID 없는 연속 구형 배열, receipt 시각 맵을 전체 검증한 뒤 정규화한다. 손상·미지원 버전·혼합/희소 배열은 빈 데이터로 해석하지 않고 원문을 보존해 검증을 실패시킨다. `Store`의 직렬화 실패는 Stage·PrepareDrain에 전달되고 기존 UoW가 진행도와 outbox 영수증을 함께 복원한다. 기존 DB 키·스키마 버전·fact ID·영수증 보관 정책과 지연 저장 경계는 유지한다.

저장 Component 13종은 `GetData()` 읽기 캐시와 `CreateWorkingCopy()` 변경 사본을 구분한다. 완료된 사본은 `ReplaceData()`로 게시하며, rollback은 migration 없는 `RestorePayload()`로 원래 JSON과 캐시를 복구한다. 다중 도메인 UoW는 변경된 참여 key의 원자 저장을 항상 사용하고 재화 변경이 없는 dirty 자동 저장의 Batch와 분리한다. 불확실한 저장 결과는 후속 저장 차단 및 재접속 복구 대상이며 메모리 복원으로 durable rollback을 단정하지 않는다.

위 사본 API의 제공이 모든 기존 호출자의 전환 완료를 뜻하지는 않는다. `ObjectiveProgressLogic.ApplyClaim`은 공유 캐시에 `ApplyCycleReset`·`RefreshMilestones`를 적용한 뒤 자격 부족으로 UoW 시작 전에 반환할 수 있다. 이때 저장 문자열은 그대로이고 다음 `BuildSnapshot`도 변화가 없으면 게시를 생략한다. 해당 계산은 기존 facts·진행 rows·core 및 현재 주기에서 재구성된다. 후속 유효한 수령은 quest/achievement의 `Store`와 보상 UoW Commit으로 게시하며, 기존 출석 receipt 보정도 별도 UoW에서 두 진행 payload를 저장한다. 이 경로의 캐시 계산을 새로운 사실의 저장 완료나 조기 반환 rollback으로 해석하지 않는다.

화면 ID·루트·정리 함수는 `UIScreenRegistryLogic`에 함께 등록한다. 정비 GridView는 `ExpeditionMaintenanceGridPresenterLogic`이 셀·DTO·이벤트 수명을 소유하며 UI에서 필요한 데이터·선택 콜백·장비/창고 탭 활성 여부 콜백을 받는다. 지연된 그리드 공개는 이 활성 콜백을 다시 확인하며 화면 로직을 전역 역참조하지 않는다. `PlayerClientSnapshotProjectorLogic`의 `DISPATCH_MEMBERS` 응답은 대원별 `combatDetails.practicalStats`·`derivedStats`와 전체 공통 `combatDetails.radarScaleMax`를 투영한다. 파생값은 `HeadlessCombatUnitTargetLogic.BuildPartyUnitDerivedCombatStats`를 재사용하며, 클라이언트의 `ExpeditionMaintenanceRosterPolicyLogic`과 `ExpeditionMaintenancePresenterLogic`은 이 값을 육각 능력치와 세부 스탯으로만 표현한다. 마법각인의 `UIScreenRequestSessionLogic`은 방문별 operation/actionId를 일치시켜 늦은 응답·중복 응답을 거부하며, 자동 복구 조회는 2회로 제한한다. 콘텐츠별 유료 원요청 재확인·우편 조회 1회·성장 미확정 방문 취소는 [Architecture_Guide](../Architecture_Guide.md)의 콘텐츠별 무응답 복구 계약을 따른다. 전환 상태 조회는 `UITransitionStatusLogic:IsIdle()`, 전투 재생 완료는 `BeginWithCompletion()`의 콜백 계약을 사용한다.

로그인 후처리는 `GameplayFactOutboxLogic`·`GeneralMailLogic`·`GlobalMailCampaignLogic`·`PersonalMailDeliveryLogic`이 시작 시 `RegisterOrdered`로 등록한다. 기본 순서는 100·200·300·400이며 동일 priority는 hook ID로 정렬한다. 새 hook도 priority·ID 순서로 실행되고 같은 ID 재등록은 이전 콜백을 대체한다. 등록 목록은 월드 세션 종료 시 해제한다.

`GLOBAL_MAIL` 훅의 최신 전역 캠페인 조회가 실패해도 독립 계정 로드는 계속된다. `LoadCampaignState`의 stale·손상·native 오류는 우편 정산 보류와 `MAIL.LOGIN.REGISTRY` 보고로 전달하고, 개인 우편을 비우거나 claimed/delivered 영수증을 변경하지 않는다. 캠페인 보상은 기존 fresh registry 검사 전에는 수령할 수 없다. 일시 오류는 기존 주기에서 자동 재확인하며, 결정적 손상은 기존 서버 주기 검증에서 정상 상태가 확인된 뒤 같은 접속에서 미수령 철회를 반영한다. RECHECK OFF에서는 새로운 장애 복구 조회를 멈춘다. 정상 NotFound와 기능 비활성화는 오류로 취급하지 않는다. 로그인 훅 자체의 영속 저장 보장과 온라인 재정합의 저장 ACK를 구분하며, 이미 수령한 보상은 회수하지 않는다.


### 2026-09-08 UI 통합 리뷰 보완

- `PlayerResourceComponent`의 자원·시장 지원 함수는 읽기 캐시 대신 `CreateWorkingCopy()`를 전달하고 `ApplySupportPayload()`에서만 결과를 게시한다. 실패·예외가 기존 읽기 참조를 오염시키지 않는다.
- `PlayerResourceSupportLogic:SupportNormalizeAppliedLedger()`는 중복 순서를 정리하고 가장 오래된 일반 영수증부터 제거한다. 최신 요청 영수증과 `marketAckPending`·trusted entitlement pin은 유지한다. 없는 legacy 순서도 재구성하며 같은 입력의 정규화 결과는 안정적이다.
- 연맹 상점의 alliance-shop: GRANTED 개인 영수증은 기존 marketAckPending=true로 공유 SHOP_ACK의 DELIVERED까지 보존한다. 남아 있는 legacy 표식 누락도 정리에서 제외하고 재전송에서 재지급 없이 보충한다. 공유 완료 뒤 SupportAcknowledgeAllianceShopGrant가 Resources UoW로 pin을 해제하며, 이미 정리된 완료 영수증은 no-op, 실패는 재시도 가능으로 반환한다. 새 상태·키·금융 버전·기능 활성화는 추가하지 않는다. 이미 소실된 과거 영수증과 구형 writer/caller의 전체 혼합 버전·롤백 경계는 확인하지 못했다.
- 길이·깊이·노드 수를 제한하는 `DecodeRequestJson`·`IsRequestEnvelope` 구현은 `RequestPayloadCodecLogic`이 소유한다. 공용 `CoreSchemaLogic`에는 일반 값·정수·배열 검증만 둔다. Endgame Application은 Bridge 지원 로직을 참조하지 않는다. RPC 진입점의 같은 검증 제한은 유지한다.
- 로그아웃 시 `PlayerBootstrapLogic`은 `GameRequestBridgeComponent`가 부착된 경우 `GameRequestBridgeSupportLogic:ReleaseRequestState(playerEntity)`로 해당 계정 대기 요청과 rate 상태를 정리한 뒤 저장한다.


### UI 통합 리뷰: 아카이브 체크섬 계산 (2026-09-08)

`ChampionsReplayArchiveStorageLogic.ComputeArchiveChecksum`은 기존 `HashV1(7919, bytes)`와 같은 결과를 세 바이트씩 계산한다. 문자열 API 호출과 반복 횟수를 줄이면서 manifest·분할 키·체크섬 값과 기존 아카이브 읽기 호환성을 유지한다. 세 바이트 접기의 중간값은 2^53 미만이므로 double에서도 정수 정밀도를 잃지 않는다. 전투 난수·공용 해시 함수는 바꾸지 않았다. Maker 비교 및 통합 결과는 `Archive/Operations/20260911/UI_Branch_Merge_Verification_20260908.md`를 따른다.

### 치료소·테스트 도구 현재 계약 (2026-09-14)

치료소는 새 저장 도메인이나 RPC를 만들지 않는다. `OPEN_LIFECYCLE`과 `FacilityManagementUI`의 ALL 모드를 유지하고, `FacilityClinicUILogic`이 5슬롯 및 SELECT/UPGRADE/CANCEL 내부 팝업을 표시한다. `RequestStartLifecycleJob`의 치료 kind에 `:1`~`:5`를 붙여 원하는 자리를 전달하며 작업의 `clinicSlotIndex`와 비용을 같은 저장 단위로 확정한다. 점유·중복 대원·재료 검증은 서버가 소유한다. 자세한 요청·저장 계약은 [부록 03](03_API_List.md#54-대원시설성장), [부록 02](02_DB_Table_Spec.md#54-pendingjobs)를 따른다.

스카우트 조회는 티켓 2종 외에 업그레이드 재료 잔액도 반환한다. 시설 비용·치료 시간은 서버 facilityRules DTO가 소유한다. 승급 즉시완료 Application(`AcceleratePromotionJob`)은 PendingJobs+Resources 작업 단위로 즉시완료권을 소비하고 `PROMOTION_ACCELERATE` 사유로 저장한다. 상점의 두 상품(`SUPPLY_PROMOTION_SPEED` 200토큰, `CASH_PROMOTION_SPEED` 차원결정 1)은 활성이다. 승급 인장·초월 핵은 신규 지급을 중지하고 저장 호환 필드만 남긴다.

`MiniGameTestUILogic`은 Maker 전용 설정·미리보기·로컬 시험 결과를 소유하며 실제 탐험 제출·보상을 만들지 않는다. 미리보기는 `GameRequestBridgeSessionLogic.RequestCalculateMiniGameTest`의 소유 Bridge·bounded envelope·계정 FIFO·rate limit을 거쳐 `TestingFixtureRunnerLogic`의 ServerOnly 계산으로 전달된다. 결과는 같은 플레이어의 `GameRequestBridgeComponent` 수신함을 통해 request ID가 일치하는 UI 요청에만 소비된다. `invasion` 명령은 `ExplorationTestOverrideLogic`을 통해 Resources에 다음 탐험 1회 예약을 저장하고 출발 UoW에서 수동·자동 탐험 환경으로 소비한다. 게시 플레이에서는 차단된다. 실제 조작·로그 확인 절차는 [릴리스 실행 안내](../Operations/Release_Runbook.md)를 따른다.

### 운영 관측 자료의 별도 저장 (2026-09-21)

기존 `DiagnosticLogLogic` 자체는 추가 DB 호출을 만들지 않는다. 새 `LiveOpsObservationLogic`이 계측과 서버 응답 그룹/성공 UoW의 재화 순변화를 제한된 5분 표본으로 별도 저장한다. 표본 크기·개수 상한, 30일 만료와 지연 정리, 종료 직전 손실 가능성이 있다. 현재 창은 인스턴스 범위이며 전체 서비스 전수 지표/과금 크레딧 총계가 아니다. 직렬화는 기존 `MasterDataValueLogic.CopyJsonSafe`의 빈 선택 분기 생략 계약을 사용하며 해당 리더가 기본 빈 컬렉션을 복원한다. [세부 계약](../Operations/LiveOps_Console.md)

관측 표본에 서버 승인→응답 지연 구간, 오류 그룹당 최대 10개 영향 계정, 성공 계정 로드와 확인된 생성 시각을 추가한다. `PlayerCore.createdAtUtcMs`는 신규 생성 때만 최초 저장에 포함하는 선택 필드이며 기존 schemaVersion 2/코덱과 과거 계정의 미상 값을 유지한다. 분석 화면의 가입 코호트는 PC 시각이나 "UTC 관측일 종료"가 아니라 확인된 관측 종료(`observationEndUtcMsExclusive`)와 근거(`coverageBasis` METADATA/OPERATOR_CONFIRMED/UNKNOWN)로 D1/D7 분모를 정하고, 근거가 없으면 미산정으로 표시한다. 비용 누계는 같은 인스턴스/세대의 최신 표본을 사용한다. 보존 RunHistory 정산은 settlementId로 중복 제거하고 던전·콘텐츠/밸런스 버전을 나누어 집계한다.

### 영구 운영 기록·외부 수집 (2026-09-21)

`PlayerSaveCoordinatorComponent`는 검토된 비재화 단일 키 Batch를 제외한 업무 원자 저장에 `opsjournal:<GUID>` 1개를 함께 확정한다. 유료 지급은 Resources·PlayerCore 묶음, PaidCrystalV1 영수증, opsjournal의 물리 3개 키를 같은 TransactSetByInfoAndWait로 확정하며 기존 성공 키 전체 확인·불확실 저장 차단을 유지한다. 재화 변경 dirty 저장도 이 경로를 사용한다. 이력은 전체 숫자 잔액 경로의 거래별 순증감이고 원 요청의 모든 세부 행동/플랫폼 승인 내역은 아니다. UTC 활동일은 opsactivity 태그의 별도 일별 자료다. 이 두 태그는 기존 13개 도메인 로드나 schemaVersion을 바꾸지 않는다. 외부 ACK 후 자기 이력만 삭제하며, 미전송 이력은 남아 저장량이 증가할 수 있다. 진단 표본의 30일 만료와 다르다. 서버 비밀 설정·원자 저장 추가 비용·Discord 재시도·확인 응답 유실 한계는 [수집기 계약](../../tools/msw/liveops/README.md)을 따른다.


### 문의 직접 알림 (2026-09-21)

운영 문의함의 **이 문의 로그 다운로드**는 공식 HttpService와 LiveOps HTTPS 설정으로 Oracle 수집기에 전송한다. 수집기는 분석 문서와 분리된 `support.sqlite`에 원자 저장하고, `tools/msw/liveops/StartSupportExports.cmd`가 인증된 새 자료를 `SupportExports/MAKER/` 또는 `SupportExports/PUBLISHED/`의 원본 JSON과 HTML로 내려받는다. HTML에서 최초 전송 기준 분 단위 구간으로 유저/서버 응답 로그를 함께 좁히고 선택 구간 JSON을 저장할 수 있다. 원본 전체는 보존하며 클라이언트 시계와 구버전 시간 환산은 미검증/근사로 표시한다. ID를 비우면 접수 당시 자료만 사용하고, 입력하면 현재 계정/관련 기록 심화 조회를 사용한다. 최대 1,200,000바이트이며 길이·체크섬·SHA-256·스키마 검증 전에는 완료 처리하지 않는다. 게임의 STORED는 Oracle 커밋 및 선택 문의의 5분 유효 링크 발급 완료다. 표시된 주소를 브라우저에 붙여넣어 해당 문의의 HTML/JSON을 받으며 프로젝트·Python·CMD가 필요하지 않다. 만료 후 다시 요청하며 PC 저장 여부는 브라우저 다운로드 목록에서 확인한다. tools/msw/liveops/StartSupportExports.cmd는 이미 내보낸 자료의 선택적 일괄 보관 도구다. Discord에는 문의 알림만 보내며 MSW 엔진 전체 로그는 사용하지 않는다.

문의 안내 버전 7은 통합 동의 후 게임 기록 자동 첨부, 운영자 Discord 알림, 통합 기록의 개발자 관리 서버 보관을 알린다. 기존 버전 5·6 문의의 알림 재시도도 계속 지원한다. 새 문의는 MSW 저장본의 discord 필드에 PENDING/SENDING/SENT/RETRY/BLOCKED 및 시도 횟수를 보존한다. SupportDiscordStorageLogic은 서버 전용 `config.webhook`으로 알림 채널에 문의 내용을 발송하며 전체 진단 로그는 포함하지 않는다. 접속 장애는 같은 알림 채널로 오류 번호·프로필 코드·시각·초기화 단계 등 제한된 진단 요약을 별도 전송한다. 통합 기록은 운영자가 명시적으로 내보낼 때 Oracle로 전송한다.

경로 분리: `config.webhook`은 Discord 문의 알림 전용이고, 통합 기록은 LiveOps HTTPS 설정으로 Oracle에 보관한다. 신규 내보내기에 `exportWebhook`·Discord 봇·로그 채널은 사용하지 않는다. PC 다운로드 토큰은 ingest·분석 반출 토큰과 분리한다.


## 활동 경험치 장부와 정산 (2026-09-22)

수동·자동의 논리 탐험 파티에 선택적 `dungeonExperience={schemaVersion=1,total,mining,monster,boss,appliedKeys}`를 저장합니다. 활동 확정과 누적·중복 방지 키는 같은 기존 작업 사본·체크포인트·UoW로 저장합니다. 별도 저장 호출은 추가하지 않습니다. 기존 JSON·텍스트 키·압축 코덱은 미등록 키를 그대로 보존하므로 기존 사전 슬롯을 변경하지 않습니다.

활동 누적과 정산 투영은 `DungeonExperienceLogic.ReadSupportedLedger`의 같은 읽기 경계를 사용합니다. 장부가 있으면 schema V1, 비음수 유한 정수 경험치 4개와 비어 있지 않은 활동 ID→`true` 처리 표식의 `appliedKeys` 맵을 요구하며 손상·미지원 버전을 빈 장부나 0보상으로 해석하지 않습니다. 실패는 원본과 처리 이력을 보존하고 새 cargo 확정을 중단합니다. 추가 필드는 그대로 보존하며 이미 확정된 cargo는 장부를 재해석하지 않습니다.

장부가 없는 이전 진행 중 탐험은 새 규칙 이후 발생한 활동부터 0에서 누적합니다. 과거 전리품·드롭·보스 플래그로 소급 생성하지 않습니다. 이미 확정된 settlement cargo는 기존 금액·버전을 유지해 재시도하며 재산정하지 않습니다. 새 cargo 버전은 `settlement-v9-emergency-bag`, 내역은 `experienceSettlement={schemaVersion=1,ruleVersion,accumulated,mining,monster,boss,retainedBp,granted,lost}`입니다. 기존 settlement ID의 중복 지급 방지와 레벨업·숙련도 처리를 유지합니다.

누적 경험치는 가방 약탈로 이전되지 않으며 최종 종료 사유의 보존율을 적용합니다. 보스 처치 전에 이탈한 참가자는 적립 대상에서 제외하고 일반/강화·히든·차원 보스의 중복 방지는 각각 독립입니다.

### 기타 감사 수정의 데이터·소유 경계 (2026-10-01)

스킬·장비·리그·탐험의 기존 수치 25개는 기존 규칙 CSV의 필수 키로 관리한다. 값·저장 형식·지급 횟수를 바꾸지 않는다. 장비 최적화 유틸리티에는 장비 소유자가 비율을 인자로 전달하고, 리그 토큰 검사는 `GetMaxExpeditionTokenReward`를 사용하여 다른 Logic의 OnBeginPlay 순서에 의존하지 않는다.

고유 스킬의 서버 최대 단계는 서버 전용 `PromotionProgressionData`의 연속 승급 행으로 결정한다. 클라이언트의 최대 표시 단계는 공개 `UniqueSkillEvolutionData`로만 계산한다. 클라이언트는 승급 표나 서버 전용 `DataSetManifestData`를 조회하지 않는다. 서버의 표 행수·단계별 후보·기존 보유 이력 검증을 유지한다.

콘텐츠 생성기의 이벤트 풀 끝부분은 `master/events.json.pool_tail_event_ids`로 저작하고 기존 CSV 순서를 보존한다. 마스터 목록은 직접 입력·간접 생성 입력·참조 자료를 구분하며, 간접 require를 통한 실제 생성기 소비도 검사한다. 스킬 효과 스키마 생성기는 원본 검증 후 원자적으로 게시하므로 낡은 생성 파일도 안전하게 갱신할 수 있다.

시즌 분할의 파트 처리·확인 정책은 `ChampionsSeasonPartStorageLogic`으로 이동했다. 공용 배치 IO는 서버 전용 `SharedStorageBatchLogic`이 기존 global/user 저장소 선택·인자·호출 횟수·네이티브 페이지 및 성공 키 객체를 보존해 반환한다. 관찰 로깅 실패는 본문 IO 결과를 바꾸지 않는다. MSW의 세션·서버 수명을 대신 구현하지 않는다.


등급 폴백 데이터 검증: `SkillEconomyCatalogLogic.EnsureLoaded_ParseGradeEconomy`는 `SkillGradeEconomyData.lowerGrade`의 존재 검증 뒤 자기/다중 순환을 거부한다. 정산의 `SettlementRewardPolicyLogic.SelectDroppedSkillId`도 같은 등급을 재방문하지 않으며 순환 진단으로 끝낸다. 정상 등급 하강·스킬 선택·기존 동결 cargo/영수증·저장 스키마는 유지한다.

### 로드 격리 순서 (2026-10-20)

성공한 저장소 페이지 읽기 → DecodePayloadsForLoad → 주 도메인 마이그레이션 → 의미 검증/격리 → 쓰기 가능한 키의 코덱 재작성 → publicOwnerId 보충 → 최종 hydrate → 보호 키를 제외한 Collect/Commit 순서다. 최종 hydrate는 identity 보충값을 component 저장 payload에 반영한다. 격리 시 새 bundle migration을 시작하지 않는다. 로그인 훅은 Registry의 격리 정책을 확인해 관련 업무만 보류한다. 허용 목록은 리그·우편·전투 기록·목표 3영역이며 핵심 7개 오류의 strict 처리는 남아 있다.
