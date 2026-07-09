# 이동·아키텍처·보안·성능·운영 통합 개요

> 범위: 지형과 이동 p23, 객체 제어 p730, 보안 및 최적화 p1121, 특수 조작 p834, 응용 가이드, Effective MSW p558, 준수 사항 p665, 수정 가이드 p1051.

## 맵 모드가 이동 시스템을 결정한다

- `MapleTile`: 횡스크롤 발판 이동, `RigidbodyComponent`
- `RectTile`: 탑다운 평면 이동, `KinematicbodyComponent`
- `SideViewRectTile`: RectTile 기반 횡스크롤, `SideviewbodyComponent`

`DefaultPlayer`에 여러 body Component가 있어도 현재 Map Mode에 맞는 Component가 실제 제어 주체다. Body가 Position을 갱신하는 Entity를 `TransformComponent.Position`으로 직접 움직이면 제어가 충돌할 수 있으므로 일반적인 이동은 `MovementComponent`를 우선 검토한다.

MapleTile의 발판은 그림이 아니라 물리·정렬 규칙이다. 다른 Map Layer의 Tile은 외형이 이어져도 별개 발판일 수 있다. 직접 발판은 `CustomFootholdComponent`, Map 전체 발판 정보는 `FootholdComponent`이며 서로 대체하지 않는다. 이동 발판은 `IsDynamicFoothold`와 `RigidbodyMovementOption`도 함께 설정한다.

대표 문서: [Map Mode 비교 p589](../docs/01-basic/p589.md), [SideViewRectTile p758](../docs/01-basic/p758.md), [Maple 이동 p750](../docs/01-basic/p750.md), [통합 이동 p546](../docs/01-basic/p546.md), [발판 p71](../docs/01-basic/p71.md), [이동 발판 p579](../docs/01-basic/p579.md).

## Entity 생명주기와 참조

Entity 삭제는 즉시 값이 사라지는 단일 연산이 아니다. 삭제 요청·대기·삭제 중·완료 단계를 거치므로 Timer, Event, 비동기 callback, Wait 뒤에는 `isvalid()`로 다시 확인한다.

- 정적 Entity: Path·Tag로 찾는다.
- 동적 Entity: Spawn 반환값, Model ID, Tag 같은 안정 식별자를 보관한다.
- 생성: `_SpawnService:SpawnByEntity()`, `SpawnByModelId()`
- 탐색·삭제: `_EntityService`, `_EntityService:Destroy()`, `Entity:Destroy()`

대표 문서: [Entity 탐색 p201](../docs/01-basic/p201.md), [생성·삭제·유효성 p290](../docs/01-basic/p290.md), [UserService p60](../docs/01-basic/p60.md).

## Server는 판정, Client는 입력과 표현

재화·Item·구매·보상·피해·저장처럼 가치가 있는 상태는 Server가 최종 결정한다. Client는 공격 Button, 구매 요청처럼 의도만 보내며 가격·보상량·보유 수량·거리·Cooldown은 Server가 다시 계산한다.

UI, Camera, Sound, Animation, Input은 주로 Client에서 처리한다. 모든 것을 Server로 옮기면 보안이 아니라 Server 부하와 Packet 증가가 생긴다. UI Entity는 Localized Entity이므로 Server에 대응 Entity가 없다. UI가 Server와 통신할 때는 Server에도 존재하는 Player·World Entity의 Component를 중계점으로 사용한다.

Player 이동은 Client 권한 특성이 강한 예외다. Player의 `RigidbodyComponent`는 Client→Server 방향으로 동기화될 수 있으므로 `Jump()`, `DownJump()` 같은 조작은 Player에 한해 Client 호출이 적합할 수 있다. 그러나 이동 결과를 보상·전투 판정의 유일한 근거로 신뢰하면 안 된다.

## 실전 시스템의 네 층

1. `DataSet`, `StructType`: Item·Monster·Equipment·Dialogue·Skill의 정적 정의
2. Server Component: Inventory·재화·진행도 같은 권위 상태
3. EventType 또는 대상 Client 함수: 상태 변경 통지
4. Client-only UI: Slot·Text·Animation 갱신

Monster와 Item 예제는 Spawn → Item Data → Server Inventory → UI Slot → Drop 획득 순서다. 상점 예제도 Item Table → `ItemInfo` → Server Inventory·DataStorage → 변경 Event → UI → Server 구매·판매 검증 순서다.

Model은 반복 생성 단위, Component는 책임 단위로 사용한다. Portal 목적지나 광맥 Level처럼 Property 변경만 필요한 기능을 새 Script로 중복 구현하지 않는다.

## 권장 전체 구현 순서

1. 최신 정책과 사용할 IP·거래·확률·생성형 AI 범위를 확인한다.
2. MapleTile·RectTile·SideViewRectTile 중 Map Mode와 이동 주체를 고른다.
3. 정적 Data Schema와 안정 ID를 만든다.
4. 반복 Object를 Model화하고 Collision Group을 설계한다.
5. Inventory·재화·Damage·보상·저장을 Server Component에 둔다.
6. Input과 UI를 Client에서 연결하고 Server에는 의도만 보낸다.
7. DataStorage Load가 성공한 뒤 관련 기능을 연다. 실패 값을 기본값으로 덮어쓰지 않는다.
8. `senderUserId`, 위치·거리·보유량·가격·Cooldown을 Server에서 검사한다.
9. 반복 호출에는 `RateLimitService`를 적용한다.
10. 공개 상태는 Sync, Player 개인 상태는 `TargetUserSync`, Server 임시 상태는 None으로 둔다.
11. 다중 접속·재접속·모바일·출시 환경을 시험한다.
12. Profiler로 Client FPS, Server Tick, Memory, Entity 수, Execute Space·Sync Byte를 측정한다.

## 주요 API 식별자

| 영역 | 식별자 |
| --- | --- |
| 변형 | `TransformComponent.Position`, `WorldPosition`, `Translate()`, `Rotate()` |
| 통합 이동 | `MovementComponent`, `Jump()`, `DownJump()`, `SetPosition()` |
| MapleTile | `RigidbodyComponent`, `TileMapComponent`, `LayerSettingType` |
| RectTile | `KinematicbodyComponent`, `RectTileMapComponent`, `RectTileEnterEvent` |
| SideView | `SideviewbodyComponent` |
| 발판·등반 | `CustomFootholdComponent`, `IsDynamicFoothold`, `ClimbableComponent` |
| 탐색 | `_EntityService:GetEntityByPath()`, `GetEntityByTag()`, `GetEntitiesSpawnedByModelId()` |
| 생명주기 | `_SpawnService:SpawnByEntity()`, `SpawnByModelId()`, `Entity:Destroy()`, `isvalid()` |
| User | `_UserService.UserEntities`, `LocalPlayer`, `UserEnterEvent`, `UserLeaveEvent` |
| Warp | `_TeleportService:TeleportToEntityPath()`, `WarpUserToWorldAndWait()`, `GetWarpRecord()` |
| Instance | `_WorldInstanceService.WorldInstanceId`, `GetWorldInstanceInfoPagesAndWait()` |
| 데이터 | `_DataService:GetTable()`, `_DataStorageService:GetUserDataStorage()`, `GetAndWait()`, `SetAsync()` |
| 보안 | `_RateLimitService:SetServerFunctionRateLimitForComponent()`, `senderUserId` |
| 모바일 | `_MobileAccelerometerService`, `_MobileGyroscopeService`, `_MobileVibratorService`, `IsHWSupported()` |
| 최적화 | `FastVector2`, `FastVector3`, `FastColor`, `PositionAsFastVector3()` |

## 실행 공간과 동기화 규칙

- `server` 함수는 Client 요청 Packet으로 간주하고 입력을 재검증한다.
- 실제 보상·재화 차감·저장은 외부에서 직접 호출되지 않는 `server only` 경계로 분리한다.
- 특정 User에게 Client 함수를 보낼 때는 공식 규칙의 `targetUserId` 인자를 확인한다.
- `senderUserId`와 요청 대상 Player UserId가 다르면 거부한다.
- `PlayerEntityAuthorityCheck`, `ServiceAuthorityCheck`, `RestrictedPlayerEntitySync`를 활용하되 업무 조건 검증을 대신하게 하지 않는다.
- Sync는 관련 Client 모두가 알아야 하는 공개 상태에만 쓴다.
- `TargetUserSync`는 PlayerEntity Component의 개인 상태에 적합하다. 다른 Entity·Logic·EventType에서는 기대대로 동작하지 않을 수 있다.
- 매 Frame 시간값을 Sync하지 말고 Server 시작 시각 하나를 보내 각 Client가 경과 시간을 계산한다.
- 실행 공간을 넘는 인자는 직렬화 가능한 Type이어야 한다. `any`, 일반 `table`, `FastVector3` 제약을 확인한다.
- Server `OnBeginPlay()` 때 Client 준비가 끝났다고 가정하지 않는다. Client가 준비 완료를 Server에 알리는 Barrier를 둔다.

## 보안·성능 공통 함정

- `OnUpdate()`에서 `wait()`를 호출하거나 매 Frame Sync Property·Server/Client 함수를 변경한다.
- UI Entity에서 Server 함수를 직접 호출한다.
- Client가 보낸 가격·보상량·Item ID를 그대로 믿는다.
- Client Cooldown만 두고 Server Rate Limit을 생략한다.
- DataStorage Load 실패를 기본값으로 간주해 저장한다.
- 연관 재화와 Item 중 하나만 성공한 부분 상태를 허용한다.
- 값이 바뀌지 않아도 DataStorage를 매 Event·Frame 호출한다.
- `OnEndPlay()`의 비동기 저장 완료를 보장된 것으로 생각한다.
- Localized Entity에서 Server·Client 쌍이 있다고 가정한다.
- LocalPlayer 검사를 생략해 다른 Player Event가 내 UI를 갱신한다.
- Model Extend·자동 필요 Component 때문에 같은 Component가 중복된 것을 놓친다.
- `FastVector3.zero` 같은 static 값을 직접 수정하거나 Fast Type을 동기화 인자로 사용한다.
- Mobile Sensor를 Maker에서만 시험하고 `IsHWSupported()`와 대체 UI를 만들지 않는다.
- 월드 간 Warp를 미출시 대상에서 시험한다.

## 운영·정책 주의

IP 허용 범위, 생성형 AI 사용 고지, 확률 정보 공개, 거래 제한은 출시 직전 체크가 아니라 기획 입력이다. 정책은 변경될 수 있으므로 로컬 요약은 탐색용으로만 사용하고 출시·업데이트 전 최신 공식 문서를 다시 확인한다.

대표 문서: [Effective MSW p559](../docs/03-effective-msw/p559.md), [실행 공간 p560](../docs/03-effective-msw/p560.md), [TargetUserSync p1119](../docs/01-basic/p1119.md), [서버 검증 p1084](../docs/01-basic/p1084.md), [RateLimit p1197](../docs/01-basic/p1197.md), [Profiler p1078](../docs/01-basic/p1078.md), [DataStorage 권장 패턴 p1073](../docs/03-effective-msw/p1073.md), [비정상 거래 p1299](../docs/04-compliance/p1299.md), [생성형 AI p1174](../docs/04-compliance/p1174.md), [IP 범위 p1161](../docs/04-compliance/p1161.md), [확률 공개 p667](../docs/04-compliance/p667.md).
