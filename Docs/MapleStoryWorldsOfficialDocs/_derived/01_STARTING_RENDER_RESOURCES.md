# 시작하기·객체 표현·리소스 제작 통합 개요

> 범위: 시작하기 p723, 객체 표현 p728, 리소스 제작 p741의 전체 하위 문서. 세부 구현 전에는 연결된 페이지와 공식 원문을 확인한다.

## 핵심 정신모델

### 자산과 실행 객체를 구분한다

- `Workspace`는 모델·스크립트·이미지·데이터 같은 제작 자산을 관리한다.
- `Hierarchy`는 실제 World에 배치된 Entity 계층이다. 기본 축은 `common`, `maps`, `ui`다.
- 실행 객체는 `Entity → Component → Property`로 본다. Entity는 대상, Component는 기능, Property는 설정·상태다.
- 반복 구조는 Scene의 복사본보다 Model로 관리한다. NativeModel은 직접 수정하지 않고 복제·확장한다.

### 좌표계와 렌더러를 섞지 않는다

- 월드 객체: `TransformComponent`, `SpriteRendererComponent`
- UI 객체: `UITransformComponent`, `SpriteGUIRendererComponent`
- 월드·Screen·UI 좌표는 원점과 단위가 다르다. Screen 좌표를 UI Position으로 그대로 대입하지 말고 Anchor·Safe Area를 고려한다.

### 스크립트는 실행 공간을 가진 사용자 정의 Component다

Property는 상태, 메소드는 행동, 기본 이벤트 함수는 생명주기 진입점이다. 서버는 권위 있는 게임 결과를 소유하고 클라이언트는 입력·UI·로컬 표현을 담당한다. 동기화와 실행 제어는 이 경계를 넘기 위한 수단이지 클라이언트 계산을 신뢰하게 만드는 보안 장치가 아니다.

### 표현은 리소스 → 렌더러 → 런타임 제어 순서다

RUID나 웹 리소스를 적절한 Renderer에 연결한 뒤 SortingLayer, 색, Material, 재생 상태를 제어한다. Avatar는 본체·장비·표정·상태 애니메이션의 결합이며 월드와 UI에서 서로 다른 Renderer를 쓴다.

### 제작 리소스의 파일 규격은 데이터 계약이다

Avatar PSD의 폴더·레이어 이름·숫자·위치는 zmap, vslot, 동작, 깊이 정보를 담는다. 회색 가이드와 빨간 vslot은 보존하고 노란 `edithere:` 영역만 편집한다. 런타임에서는 파일명이 아니라 Resource Storage의 RUID를 사용한다.

## 권장 학습·구현 순서

1. [Workspace p121](../docs/01-basic/p121.md), [Hierarchy p453](../docs/01-basic/p453.md), [Scene p1152](../docs/01-basic/p1152.md), [Play p1280](../docs/01-basic/p1280.md)
2. [Entity·Component·Property p54](../docs/01-basic/p54.md), [Model p55](../docs/01-basic/p55.md), [Model 활용 p461](../docs/01-basic/p461.md)
3. [WorldConfig p1101](../docs/01-basic/p1101.md), [맵 레이어 p53](../docs/01-basic/p53.md), [좌표계 p688](../docs/01-basic/p688.md)
4. [Property p205](../docs/01-basic/p205.md), [기본 이벤트 함수 p163](../docs/01-basic/p163.md), [생명주기 p668](../docs/01-basic/p668.md)
5. [서버와 클라이언트 p207](../docs/01-basic/p207.md), [Property 동기화 p208](../docs/01-basic/p208.md), [실행 제어 p210](../docs/01-basic/p210.md)
6. 이미지 Import → Atlas → Sprite·Pixel → Material → 필요 시 Skeleton·Avatar·WebView 순으로 표현 계층을 확장한다.
7. Avatar 리소스는 기본 개념 → 해당 파츠 PSD → Editor 전체 동작 미리보기 → 업로드 → RUID → 실제 World 장착 순으로 검증한다.

## 정확한 주요 식별자

### 구조·참조

- `TransformComponent`, `UITransformComponent`
- `SpriteRendererComponent`, `SpriteGUIRendererComponent`
- `self.Entity`, `Entity.Parent`, `Entity.Children`, `Entity:GetChildByName()`
- `_EntityService:GetEntityByPath()`, `_EntityService:GetEntity()`
- `_UserService.UserEntities`, `_UserService.LocalPlayer`
- `_SpawnService`, `_TeleportService:TeleportToMapPosition()`
- `RoomService`, `WorldInstanceService`

### 생명주기·통신

- `OnInitialize()`, `OnBeginPlay()`, `OnUpdate(number delta)`
- `OnEndPlay()`, `OnDestroy()`, `OnMapEnter()`, `OnMapLeave()`
- `OnSyncProperty(string name, any value)`
- 실행 제어: `Client`, `ClientOnly`, `Server`, `ServerOnly`, `Multicast`
- `SyncTable<V>`, `SyncTable<K,V>`, `EntityRef`, `ComponentRef`
- WorldConfig: `PlayerEntityAuthorityCheck`, `ServiceAuthorityCheck`, `RestrictedPlayerEntitySync`

### 표현

- `PixelRendererComponent`, `SetPixel()`, `SetPixels()`, `FillColor()`, `SetAlpha()`
- `SpriteRendererComponent:ChangeMaterial()`, `_MaterialService:ChangeMaterialProperty()`
- `SkeletonRendererComponent`, `SkeletonGUIRendererComponent`, `SetAnimation()`, `AddAnimation()`
- `AvatarRendererComponent`, `AvatarGUIRendererComponent`, `CostumeManagerComponent`
- `AvatarStateAnimationComponent`, `StateComponent:AddState()`, `StateComponent:ChangeState()`
- `LineRendererComponent`, `PolygonRendererComponent`, `WebViewComponent`

### 리소스 도구

- `AvatarItem Editor`, `Animation Clip Editor`, `AtlasBlueprint`, `Atlas Unpacker`
- `RUID`, `Copy RUID`, `ActionName`, `AutoPlay`
- PSD 레이어 이름과 `edithere:`·`data:vslot:` 키는 임의 변경하지 않는다.

## 서버·클라이언트와 동기화

- 점수·재화·피해·소유권은 서버가 계산한다. 클라이언트는 입력과 표현만 요청한다.
- 서버에서 Property를 바꾼 직후 클라이언트 반영을 가정하지 말고 `OnSyncProperty()`를 사용한다.
- 일반 `any`·`table`은 동기화 제약이 있다. 컬렉션은 지원되는 타입의 `SyncTable`을 검토한다.
- `ServerOnly`·`ClientOnly`는 반대 공간 호출을 무시하며, 실행 제어가 없는 함수는 호출한 공간에서 실행된다.
- Pixel, Material, Avatar Animation, WebView, YouTube 제어는 대체로 Client 중심이다. 모든 사용자가 같은 시점을 봐야 하면 서버 기준 상태·시각을 별도로 전달한다.
- PSD·Animation Clip 제작에는 실행 공간이 없지만, 장비 소유와 장착 상태는 서버가 판정한 뒤 클라이언트 Renderer에 반영해야 한다.

## 흔한 실수

- Workspace Model과 Hierarchy Entity 인스턴스를 같은 것으로 취급한다.
- `OnInitialize()`에서 다른 Entity가 이미 준비되었다고 가정한다.
- `OnUpdate()`에서 매 프레임 Entity 검색·리소스 생성·네트워크 호출을 반복한다.
- 월드 Renderer와 UI Renderer, World 좌표와 UI 좌표를 혼동한다.
- 클라이언트에서 바꾼 Sync Property가 서버 값도 수정할 것으로 기대한다.
- Material Property 이름과 Shader 호환성을 확인하지 않는다.
- Avatar World Renderer와 UI Renderer를 혼동하거나 ActionName 일부만 설정한다.
- Skeleton 등록 시 Spine 버전과 파일 구성 제약을 무시한다.
- PSD 가이드·data·vslot 레이어를 정리한다며 수정하거나 병합한다.
- 앞모습만 보고 엎드림·공격·등반·비행·앉기 동작을 빠뜨린다.
- Atlas 셀 크기·Offset·Padding과 실제 제작 시트를 다르게 설정한다.
- 예제 RUID나 로컬 파일명을 프로젝트의 런타임 식별자로 사용한다.

## 대표 페이지

- 제작 환경과 구조: p121, p453, p54, p55, p461, p1101
- 스크립트와 실행 공간: p205, p163, p668, p207, p208, p210
- 표현: p99, p687, p693, p828, p950, p1343, p820, p953, p763
- Avatar·리소스 제작: p588, p590, p592, p683, p595, p1040
