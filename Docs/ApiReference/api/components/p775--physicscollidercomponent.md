---
id: 775
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/PhysicsColliderComponent"
content_sha256: af17b5b7ab768ad669bf6197d7cffed10087f57a9b06df35127a48fef79e6c57
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 24
html_tables: 24
type_badges: []
full_official_content: true
---

# PhysicsColliderComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `PhysicsColliderComponent`
- 분류: `Components / PhysicsColliderComponent`
- 페이지 ID: `775`
- 멤버 행: `24`
- 원문 HTML 표: `24`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 17, `Methods` 5, `Events` 2
- 배지: `Sync` 13, `ReadOnly` 4, `HideFromInspector` 1, `ScriptOverridable` 2

## 소스

[원본 API JSON](../../_source/api/p775.json) · [원본 content](../../_source/pages/p775.md) · [원본 info](../../_source/info/p775.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/PhysicsColliderComponent)

## 멤버 빠른 찾기

<a id="member-vector2-boxsize-0001-b4c7cbed"></a>
### `Vector2 BoxSize`
- 종류: `Properties`
- 배지: `Sync`
- 설명: Box Collider 크기를 설정합니다.

<a id="member-float-circleradius-0002-3c3885d0"></a>
### `float CircleRadius`
- 종류: `Properties`
- 배지: `Sync`
- 설명: Circle Collider의 반지름 길이를 설정합니다.

<a id="member-boolean-clientonly-0003-8b141e11"></a>
### `boolean ClientOnly`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: true일 경우 Client에서 물리 연산이 일어나며, Client 공간에서 함수 사용 및 Property 변경이 가능합니다. 물리 연산 결과가 다른 Clients와 동기화 되지 않습니다. false일 경우 Server 공간에서 함수 사용 및 Property 변경이 가능합니다. 물리 연산 결과가 다른 Clients와 동기화 됩니다.

<a id="member-vector2-collideroffset-0004-338f0540"></a>
### `Vector2 ColliderOffset`
- 종류: `Properties`
- 배지: `Sync`
- 설명: Collider의 오프셋을 설정합니다.

<a id="member-collidertype-collidertype-0005-999e2646"></a>
### `ColliderType ColliderType`
- 종류: `Properties`
- 배지: `Sync`
- 설명: Collider의 모양을 설정합니다.

<a id="member-collisiongroup-collisiongroup-0006-16ec48e6"></a>
### `CollisionGroup CollisionGroup`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 충돌 여부를 결정할 수 있는 충돌 그룹을 설정합니다.

<a id="member-float-density-0007-bf2132c8"></a>
### `float Density`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 연결된 PhysicsRigidbodyComponent의 UseDensity가 true일 경우 사용할 밀도 값을 설정합니다.

<a id="member-boolean-enablecontactevent-0008-f348f7bb"></a>
### `boolean EnableContactEvent`
- 종류: `Properties`
- 배지: `Sync`
- 설명: PhysicsContactBeginEvent와 PhysicsContactEndEvent 발생 여부를 설정합니다. false일 경우 두 Event가 발생하지 않습니다.

<a id="member-float-friction-0009-7411b149"></a>
### `float Friction`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 마찰 계수를 설정합니다. 0 이상의 값만 설정할 수 있습니다. UseCustomPhysicalProperties의 값이 true일 경우 유효합니다.

<a id="member-boolean-islegacy-0010-686000a8"></a>
### `boolean IsLegacy`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Legacy 시스템을 지원할지를 설정합니다. 이전 시스템은 ColliderOffset이 Entity의 SpriteRendererComponent에 영향을 줍니다. 이전 시스템은 더 이상 지원하지 않으며, 추후 삭제 예정입니다.

<a id="member-boolean-issensor-0011-f694e288"></a>
### `boolean IsSensor`
- 종류: `Properties`
- 배지: `Sync`
- 설명: true일 경우 물리적인 상호작용이 일어나지 않지만, 충돌 이벤트는 발생합니다.

<a id="member-synclist-vector2-polygonpoints-0012-2916a169"></a>
### `SyncList<Vector2> PolygonPoints`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 다각형 충돌체를 이루는 점들의 위치입니다. ColliderType이 Polygon일 때 유효합니다.

<a id="member-float-restitution-0013-390bcbf8"></a>
### `float Restitution`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 충돌 후 튀어 오르는 정도를 설정합니다. 0 이상의 값만 설정할 수 있습니다. UseCustomPhysicalProperties가 true일 경우 유효합니다.

<a id="member-boolean-usecustomphysicalproperties-0014-e516d35d"></a>
### `boolean UseCustomPhysicalProperties`
- 종류: `Properties`
- 배지: `Sync`
- 설명: Friction과 Restituion 값이 물리 강체에 적용됩니다. false일 경우 연결된 PhysicsRigidbodyComponent의 값을 사용합니다.

<a id="member-boolean-enable-0015-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0016-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0017-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-physicsrigidbodycomponent-getattachedphysicsrigidbody-0018-e85027c0"></a>
### `PhysicsRigidbodyComponent GetAttachedPhysicsRigidbody()`
- 종류: `Methods`
- 배지: 없음
- 설명: 연결된 PhysicsRigidbodyComponent를 반환합니다.

<a id="member-void-oncontactbegin-physicscontactbeginevent-beginevent-0019-eebc445f"></a>
### `void OnContactBegin(PhysicsContactBeginEvent beginEvent)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 두 물리 강체가 충돌을 시작할 때 호출됩니다.

<a id="member-void-oncontactend-physicscontactendevent-endevent-0020-0d7eed93"></a>
### `void OnContactEnd(PhysicsContactEndEvent endEvent)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 두 물리 강체의 충돌이 끝날 때 호출됩니다.

<a id="member-boolean-isclient-0021-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0022-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-physicscontactbeginevent-0023-1809a7a6"></a>
### `PhysicsContactBeginEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 두 물리 강체가 충돌을 시작할 때 발생하는 이벤트입니다.

<a id="member-physicscontactendevent-0024-e19fdf42"></a>
### `PhysicsContactEndEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 두 물리 강체가 충돌이 끝날 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=775 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

물리 강체의 모양을 설정하고 다른 강체와 충돌 시 이벤트를 발생시킵니다. 자동으로 부모 또는 자신의 PhysicsRigidbodyComponent에 연결됩니다. 연결된 PhysicsRigidbodyComponent가 없으면 Static 강체로 취급됩니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">BoxSize</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Box Collider 크기를 설정합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">CircleRadius</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Circle Collider의 반지름 길이를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ClientOnly</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true일 경우 Client에서 물리 연산이 일어나며, Client 공간에서 함수 사용 및 Property 변경이 가능합니다. 물리 연산 결과가 다른 Clients와 동기화 되지 않습니다. false일 경우 Server 공간에서 함수 사용 및 Property 변경이 가능합니다. 물리 연산 결과가 다른 Clients와 동기화 됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">ColliderOffset</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Collider의 오프셋을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p854--collidertype.md>ColliderType</a></span> <span style="font-weight:bold">ColliderType</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Collider의 모양을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span> <span style="font-weight:bold">CollisionGroup</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌 여부를 결정할 수 있는 충돌 그룹을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Density</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">연결된 PhysicsRigidbodyComponent의 UseDensity가 true일 경우 사용할 밀도 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableContactEvent</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">PhysicsContactBeginEvent와 PhysicsContactEndEvent 발생 여부를 설정합니다. false일 경우 두 Event가 발생하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Friction</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마찰 계수를 설정합니다. 0 이상의 값만 설정할 수 있습니다. UseCustomPhysicalProperties의 값이 true일 경우 유효합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsLegacy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Legacy 시스템을 지원할지를 설정합니다. 이전 시스템은 ColliderOffset이 Entity의 SpriteRendererComponent에 영향을 줍니다. 이전 시스템은 더 이상 지원하지 않으며, 추후 삭제 예정입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsSensor</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true일 경우 물리적인 상호작용이 일어나지 않지만, 충돌 이벤트는 발생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1018--synclist-1.md>SyncList&lt;Vector2&gt;</a></span> <span style="font-weight:bold">PolygonPoints</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">다각형 충돌체를 이루는 점들의 위치입니다. ColliderType이 Polygon일 때 유효합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Restitution</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌 후 튀어 오르는 정도를 설정합니다. 0 이상의 값만 설정할 수 있습니다. UseCustomPhysicalProperties가 true일 경우 유효합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">UseCustomPhysicalProperties</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Friction과 Restituion 값이 물리 강체에 적용됩니다. false일 경우 연결된 PhysicsRigidbodyComponent의 값을 사용합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p776--physicsrigidbodycomponent.md>PhysicsRigidbodyComponent</a></span></span> <span style="font-weight:bold">GetAttachedPhysicsRigidbody</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">연결된 PhysicsRigidbodyComponent를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">OnContactBegin</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p789--physicscontactbeginevent.md>PhysicsContactBeginEvent</a></span></span> <span style="font-weight:normal">beginEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 물리 강체가 충돌을 시작할 때 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">OnContactEnd</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p790--physicscontactendevent.md>PhysicsContactEndEvent</a></span></span> <span style="font-weight:normal">endEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 물리 강체의 충돌이 끝날 때 호출됩니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p789--physicscontactbeginevent.md>PhysicsContactBeginEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 물리 강체가 충돌을 시작할 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p790--physicscontactendevent.md>PhysicsContactEndEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 물리 강체가 충돌이 끝날 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples

`P`를 눌렀을 때 CollisionGroup이 Monster로 변경되어 다른 Monster와 더이상 충돌하지 않게 만드는 예제입니다.
`SleepingMode`를 `NeverSleep`으로 설정해야 합니다.

```lua
Method:
[server only]
void OnBeginPlay ()
{
	self.Entity.PhysicsRigidbodyComponent:Sleep()
}

[server]
void Change ()
{
	self.Entity.SpriteRendererComponent.SpriteRUID = "000000"
	self.Entity.PhysicsColliderComponent.CollisionGroup = CollisionGroups.Monster
}

Event Handler:
[service: InputService]
HandleKeyDownEvent(KeyDownEvent event)
{
	-- Parameters
	local key = event.key
	--------------------------------------------------------
	if key == KeyboardKey.P then
	    self:Change()
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p776--physicsrigidbodycomponent.md>PhysicsRigidbodyComponent</a></span>
* <span style="color:#3167ad"><a href=p385--spriterenderercomponent.md>SpriteRendererComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span>
* <span style="color:#3167ad"><a href=../services/p306--inputservice.md>InputService</a></span>
* [다양한 물리 joint 활용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p760.md)
* [물리 사용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p757.md)
* [엔티티에 물리 적용하기 ](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p761.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=775 -->
