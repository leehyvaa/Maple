# 게임 시스템·서비스·연출·UI·데이터 통합 개요

> 범위: 게임 로직/시스템 p32, 게임 서비스 p740, 연출 p738, UI p28, 데이터 p739, 다양한 기능 p1047, 슈피겔만 리메이크 p1099의 하위 문서.

## 공통 아키텍처

게임은 Entity에 Component를 조합하고 Event·상태 전이·Service 호출로 연결한다. 입력과 화면 표현은 Client, 전투 판정·보상·영속 데이터·Room 이동은 Server가 권위를 가져야 한다. 실전 흐름은 다음 네 층으로 분리하면 확장하기 쉽다.

1. DataSet·Type으로 정적 정의를 만든다.
2. Server Component가 권위 있는 런타임 상태를 소유한다.
3. Event 또는 대상 Client 함수로 변경 결과를 알린다.
4. Client UI와 연출이 화면을 갱신한다.

## 게임 로직과 물리

### 권장 구현 흐름

1. 게임 상태와 서버 권위 범위를 먼저 정의한다.
2. 필요한 Component와 충돌 그룹을 배치한다.
3. Client 입력·Trigger·Entity Event는 Server에 의도를 전달한다.
4. Server가 상태 전이, 공격 판정, Room 생성, 보상을 확정한다.
5. Client에는 표시할 최소 결과만 동기화한다.
6. Timer, 반복 Tween, Event 연결, 동적 Map·Room을 종료 시 정리한다.

### 주요 식별자

- 이동·전투: `PortalComponent`, `PlayerComponent`, `AttackComponent`, `HitComponent`, `Attack()`, `OnHit()`, `HitEvent`
- 상태·AI: `StateComponent`, `StateType`, `StateSet`, `StateChangeEvent`, `AIComponent`, `BTNodeType`
- 충돌·물리: `TriggerComponent`, `PhysicsColliderComponent`, `PhysicsRigidbodyComponent`, `PhysicsSimulatorComponent`, `PhysicsContactEvent`
- 흐름·입력: `TimerService`, `SetTimer()`, `ClearTimer()`, `InputService`, `KeyDownEvent`, `ScreenTouchEvent`
- Room·Instance: `RoomService`, `RoomSharedMemory`, `WorldInstanceService`, `WorldInstanceSharedMemory`, `ETag`, `DynamicMapService`
- 기타: `BadgeService`, `ScreenshotService`, `ScreenRecordService`, `TweenLogic`, `DateTime`, `TimeSpan`

### 주의점

- `InputService`는 Client에서 받되 게임 결과는 Server가 검증한다.
- `PhysicsColliderComponent.ClientOnly=true`인 강체는 Client마다 독립 계산되며 공유 결과로 쓰면 안 된다.
- Physics Owner를 Server로 두면 즉시성은 높아질 수 있지만 Server 부하를 측정해야 한다.
- 공유 변수 갱신은 최신 `ETag`를 사용해 경쟁 갱신을 막는다.
- `StateSet` 시작 노드·상태명, Timer ID, Event 해제, 반복 Tween 종료를 빠뜨리지 않는다.

대표 문서: [공격과 피격 p206](../docs/01-basic/p206.md), [StateSet p1398](../docs/01-basic/p1398.md), [행동 트리 p1155](../docs/01-basic/p1155.md), [물리 p761](../docs/01-basic/p761.md), [월드 인스턴스 통신 p999](../docs/01-basic/p999.md), [InputService p209](../docs/01-basic/p209.md), [TweenLogic p746](../docs/01-basic/p746.md).

## 게임 서비스와 운영 기능

상품·배지·번역표 같은 운영 자산은 제작 화면의 등록 상태와 런타임 Service가 한 쌍이다. 상품 목록·구매 UI는 Client에 있어도 결제 결과와 지급은 Server가 확정한다. 구매 처리 callback은 실제 지급이 완료된 경우에만 성공을 반환한다.

로컬라이징은 Server가 번역된 완성 문장을 보내는 구조보다 Key와 포맷 인수만 전달하고 각 Client가 자신의 언어로 표시하는 구조가 안전하다. 민감한 DataSet·공식·쿠폰·내부 로직은 ServerOnly로 격리한다.

주요 식별자:

- `WorldShopService`, `SetProcessPurchaseCallback`, `LogStorageService`
- `LocalizationService`, `LocaleDataSet`, `GetText()`, `GetTextFormat()`, `SmartFormat()`
- `UserService`, `GetUserBanReason()`, `BanGateLogic`, `UserEnterEvent`

대표 문서: [상품 등록 p581](../docs/01-basic/p581.md), [WorldShopService p659](../docs/01-basic/p659.md), [환불 p835](../docs/01-basic/p835.md), [로컬라이징 p951](../docs/01-basic/p951.md), [서버 전용 엔트리 p808](../docs/01-basic/p808.md), [유저 제재 p1376](../docs/01-basic/p1376.md).

## 연출

연출은 게임 상태를 소유하지 않고 상태를 시각·청각적으로 표현한다. 카메라, 화면 전환, 광원, Effect, Sound, Particle은 대부분 Client 중심이다. 생성·재생만 구현하지 말고 원래 상태 복원·중지·삭제까지 생명주기로 설계한다.

주요 식별자:

- `CameraComponent`, `CameraService`, `SwitchCameraTo()`, `ZoomTo()`, `ZoomReset()`
- `ScreenTransitionService`, `FadeInEndEvent`
- `OverlayLightComponent`, `OverlayLightService`, `LightComponent`
- `EffectService`, `PlayEffect()`, `PlayEffectAttached()`
- `SoundComponent`, `SoundService`, `ParticleService`

Server는 연출의 원인이 된 게임 상태만 판정하고 필요한 Client에 시점과 인수를 전달한다. 임시 Camera·Zoom, 반복 Sound·Particle, Loop Effect를 종료 후 복원·삭제한다. 모바일에서 Dissolve와 다수 광원 Texture를 남용하지 않는다.

대표 문서: [플레이어 카메라 p72](../docs/01-basic/p72.md), [CameraService p118](../docs/01-basic/p118.md), [화면 전환 p1345](../docs/01-basic/p1345.md), [EffectService p70](../docs/01-basic/p70.md), [파티클 p1036](../docs/01-basic/p1036.md).

## UI

UI는 `/ui` 아래의 Client 전용 Entity Tree다. `UIGroup`은 화면·단계 Container이고 `UITransformComponent`는 화면 좌표를 사용한다. UI는 입력과 표현을 담당하지만 구매·전투·보상 결과를 결정하면 안 된다.

권장 흐름:

1. 화면 단위 `UIGroup`과 `DefaultShow`를 정한다.
2. `UITransformComponent`에 Renderer·Text·Button·Input을 조합한다.
3. Client에서 Entity 경로를 찾고 Event를 연결한다.
4. 입력은 Server에 전달해 검증한다.
5. Server 결과를 대상 Client 함수나 권위 있는 동기화 상태로 표시한다.

주요 식별자: `UIGroupComponent`, `UITransformComponent`, `CanvasGroupComponent`, `SpriteGUIRendererComponent`, `TextComponent`, `ButtonComponent`, `ButtonClickEvent`, `TextInputComponent`, `EntityService`, `ConnectEvent`.

UI Entity는 Server에서 참조할 수 없다. `_EntityService:GetEntityByPath()`와 Button Event 연결은 Client에서 수행한다. 재진입 때 `ConnectEvent`를 중복 연결하지 말고, PC·모바일·해상도·기본 UI 겹침·터치 영역을 함께 시험한다.

대표 문서: [UI Editor p120](../docs/01-basic/p120.md), [기본 UI Component p744](../docs/01-basic/p744.md), [UI 제작 p64](../docs/01-basic/p64.md), [UI Entity 제어 p1154](../docs/01-basic/p1154.md), [UI 디자인 p816](../docs/01-basic/p816.md).

## 데이터와 DataStorage

DataSet은 제작 시 정의하는 정적·참조 데이터, DataStorage는 실행 중 변경되는 영속 데이터다. DataStorage는 Server 측 비동기 저장소이며 성공 여부·동시성·Version·용량·Credit을 함께 고려한다.

권장 흐름:

1. Schema와 안정적인 Key를 정한다.
2. Global, User, Creator, Sortable 중 범위와 값 Type에 맞는 저장소를 선택한다.
3. Server에서 읽어 Memory Cache에 적재한다.
4. 실제 변경이 있을 때만 Set·Batch·Transact를 호출한다.
5. `errorCode`, 성공 Key, `PartialFailure`를 검사한다.
6. Client에는 표시할 결과만 전달한다.

주요 식별자: `DataService`, `DataStorageService`, `GetGlobalDataStorage()`, `GlobalDataStorage`, `UserDataStorage`, `SortableDataStorage`, `SetAsync()`, `SetAndWait()`, `BatchSetAndWait()`, `DataStorageKeyInfo`.

`SetAsync()` 다음 줄에서 저장 완료를 가정하지 말고 callback에서 후속 처리한다. Tag가 누적된다고 가정하지 않으며, UTF-8 byte 크기와 FunctionGroup별 Credit을 계산한다. 여러 Instance가 같은 값을 갱신하면 Version·Transaction 전략이 필요하다.

대표 문서: [DataSet p69](../docs/01-basic/p69.md), [기본 저장 p68](../docs/01-basic/p68.md), [DataStorage 활용 p692](../docs/01-basic/p692.md), [요청 제한 p1044](../docs/01-basic/p1044.md), [용량·Credit p1045](../docs/01-basic/p1045.md), [변경 시 저장 p1372](../docs/01-basic/p1372.md).

## 슈피겔만 리메이크의 상태 머신

예제의 큰 흐름은 `Static Lobby → Instance Intro → InGame → Outro → Lobby`다. 각 Map Manager는 자기 단계만 책임지고 Player Component와 공용 `InGameInfo`가 단계 간 핵심 데이터를 유지한다.

- Server: 준비 상태, Matching, Room 생성, 팀·역할, Timer, 승패, 보상 저장
- Client: 단계별 UI, Button, MiniMap, Emoticon, 결과 화면
- `SyncTable`: 준비·Timestamp·팀·Loading·사망·상호작용·Outro 상태
- Intro와 InGame 모두 모든 참여자의 도착·Loading 완료 Barrier가 필요하다.

주요 식별자: `RoomService`, `UserService`, `TimerService`, `SyncTable`, `LobbyMatchManager`, `MapEnterLogic`, `PlayerDataLogic`, `InGameInfo`, `IntroManager`, `InGameManager`, `OutroManager`, `BroadcastLogic`, `SoundLogic`.

대표 문서: [전체 구조 p1099](../docs/02-applied/p1099.md), [UI Group p1106](../docs/02-applied/p1106.md), [Player Component p1107](../docs/02-applied/p1107.md), [Lobby p1136](../docs/02-applied/p1136.md), [Intro p1109](../docs/02-applied/p1109.md), [InGame p1110](../docs/02-applied/p1110.md), [Outro p1137](../docs/02-applied/p1137.md).
