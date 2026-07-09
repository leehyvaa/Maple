---
id: 475
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/TriggerComponent"
content_sha256: a7a36ad8bb9417eb884d9f05deb043cbd5c00e7baa9ffe3ae6e9b031f83bf9dc
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 21
html_tables: 21
type_badges: []
full_official_content: true
---

# TriggerComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `TriggerComponent`
- 분류: `Components / TriggerComponent`
- 페이지 ID: `475`
- 멤버 행: `21`
- 원문 HTML 표: `21`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 13, `Methods` 5, `Events` 3
- 배지: `Deprecated` 2, `Sync` 9, `ReadOnly` 4, `HideFromInspector` 2, `ScriptOverridable` 3

## 소스

[원본 API JSON](../../_source/api/p475.json) · [원본 content](../../_source/pages/p475.md) · [원본 info](../../_source/info/p475.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/TriggerComponent)

## 멤버 빠른 찾기

<a id="member-vector2-boxoffset-0001-8284013d"></a>
### `Vector2 BoxOffset`
- 종류: `Properties`
- 배지: `Deprecated`, `Sync`
- 설명: IsLegacy가 true인 이전 시스템에서 사용할 수 있습니다. 엔티티를 기준으로 충돌체 직사각형의 중심점 위치를 설정합니다.

<a id="member-vector2-boxsize-0002-b4c7cbed"></a>
### `Vector2 BoxSize`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 직사각형 충돌체의 너비와 높이를 지정합니다.

<a id="member-float-circleradius-0003-3c3885d0"></a>
### `float CircleRadius`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 원형 충돌체의 반지름입니다. ColliderType이 Circle일 때 유효합니다.

<a id="member-string-collidername-0004-08f6c5f8"></a>
### `string ColliderName`
- 종류: `Properties`
- 배지: `Deprecated`, `ReadOnly`, `HideFromInspector`
- 설명: 더는 사용하지 않는 프로퍼티입니다. CollisionGroup을 사용하세요.

<a id="member-vector2-collideroffset-0005-338f0540"></a>
### `Vector2 ColliderOffset`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 엔티티를 기준으로 충돌체의 중심점 위치를 설정합니다. IsLegacy가 false인 신규 시스템에서 사용할 수 있습니다.

<a id="member-collidertype-collidertype-0006-999e2646"></a>
### `ColliderType ColliderType`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 충돌체의 타입을 설정합니다. IsLegacy가 false인 신규 시스템에서 사용할 수 있습니다.

<a id="member-collisiongroup-collisiongroup-0007-16ec48e6"></a>
### `CollisionGroup CollisionGroup`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 충돌 그룹을 설정합니다.

<a id="member-boolean-islegacy-0008-686000a8"></a>
### `boolean IsLegacy`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트가 이전의 시스템으로 동작할지를 설정합니다. 신규 시스템은 충돌체가 TransformComponent의 회전과 크기에 영향을 받습니다. 또한 ColliderType을 설정해 원 모양 충돌체를 사용할 수 있습니다.

<a id="member-boolean-ispassive-0009-95fc9fe2"></a>
### `boolean IsPassive`
- 종류: `Properties`
- 배지: `Sync`
- 설명: true인 경우 스스로 충돌 검사를 하지 않습니다. IsPassive가 true인 TriggerComponent끼리 충돌하면 이벤트가 발생하지 않습니다. 이벤트가 발생하기 위해선 적어도 TriggerComponent 중 하나는 IsPassive가 false여야 합니다. 불필요한 충돌 검사를 줄여 월드 성능을 개선할 수 있습니다.

<a id="member-synclist-vector2-polygonpoints-0010-2916a169"></a>
### `SyncList<Vector2> PolygonPoints`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 다각형 충돌체를 이루는 점들의 위치입니다. ColliderType이 Polygon일 때 유효합니다.

<a id="member-boolean-enable-0011-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0012-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0013-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-onentertriggerbody-triggerenterevent-enterevent-0014-b0803462"></a>
### `void OnEnterTriggerBody(TriggerEnterEvent enterEvent)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 트리거 영역에 진입했을 때 호출되는 함수입니다.

<a id="member-void-onleavetriggerbody-triggerleaveevent-leaveevent-0015-408e2f06"></a>
### `void OnLeaveTriggerBody(TriggerLeaveEvent leaveEvent)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 트리거 영역을 벗어날 때 호출되는 함수입니다.

<a id="member-void-onstaytriggerbody-triggerstayevent-stayevent-0016-151d4de7"></a>
### `void OnStayTriggerBody(TriggerStayEvent stayEvent)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 트리거 영역에 진입해서 남아있을 때 매 프레임마다 호출되는 함수입니다.

<a id="member-boolean-isclient-0017-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0018-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-triggerenterevent-0019-f58a64e8"></a>
### `TriggerEnterEvent`
- 종류: `Events`
- 배지: 없음
- 설명: TriggerComponent의 영역이 겹치는 순간 발생하는 이벤트입니다.

<a id="member-triggerleaveevent-0020-b06455bf"></a>
### `TriggerLeaveEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 겹쳐 있던 TriggerComponent의 영역이 떨어지는 순간 발생하는 이벤트입니다.

<a id="member-triggerstayevent-0021-e55b3c38"></a>
### `TriggerStayEvent`
- 종류: `Events`
- 배지: 없음
- 설명: TriggerComponent의 영역이 겹쳐 있는 동안 매 프레임마다 발생하는 이벤트입니다. 월드 성능 하락의 요인이 될 수 있으므로 사용 시 주의가 필요합니다.

<!-- OFFICIAL_CONTENT_START postId=475 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티에 충돌 영역을 설정하고 충돌을 감지할 수 있는 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">BoxOffset</span> <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">IsLegacy가 true인 이전 시스템에서 사용할 수 있습니다. 엔티티를 기준으로 충돌체 직사각형의 중심점 위치를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">BoxSize</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">직사각형 충돌체의 너비와 높이를 지정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">CircleRadius</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">원형 충돌체의 반지름입니다. ColliderType이 Circle일 때 유효합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ColliderName</span> <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 프로퍼티입니다. CollisionGroup을 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">ColliderOffset</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티를 기준으로 충돌체의 중심점 위치를 설정합니다. IsLegacy가 false인 신규 시스템에서 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p854--collidertype.md>ColliderType</a></span> <span style="font-weight:bold">ColliderType</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌체의 타입을 설정합니다. IsLegacy가 false인 신규 시스템에서 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span> <span style="font-weight:bold">CollisionGroup</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌 그룹을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsLegacy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트가 이전의 시스템으로 동작할지를 설정합니다. 신규 시스템은 충돌체가 TransformComponent의 회전과 크기에 영향을 받습니다. 또한 ColliderType을 설정해 원 모양 충돌체를 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsPassive</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true인 경우 스스로 충돌 검사를 하지 않습니다. IsPassive가 true인 TriggerComponent끼리 충돌하면 이벤트가 발생하지 않습니다. 이벤트가 발생하기 위해선 적어도 TriggerComponent 중 하나는 IsPassive가 false여야 합니다. 불필요한 충돌 검사를 줄여 월드 성능을 개선할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1018--synclist-1.md>SyncList&lt;Vector2&gt;</a></span> <span style="font-weight:bold">PolygonPoints</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">다각형 충돌체를 이루는 점들의 위치입니다. ColliderType이 Polygon일 때 유효합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">OnEnterTriggerBody</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p430--triggerenterevent.md>TriggerEnterEvent</a></span></span> <span style="font-weight:normal">enterEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트리거 영역에 진입했을 때 호출되는 함수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">OnLeaveTriggerBody</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p442--triggerleaveevent.md>TriggerLeaveEvent</a></span></span> <span style="font-weight:normal">leaveEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트리거 영역을 벗어날 때 호출되는 함수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">OnStayTriggerBody</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p437--triggerstayevent.md>TriggerStayEvent</a></span></span> <span style="font-weight:normal">stayEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트리거 영역에 진입해서 남아있을 때 매 프레임마다 호출되는 함수입니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p430--triggerenterevent.md>TriggerEnterEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TriggerComponent의 영역이 겹치는 순간 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p442--triggerleaveevent.md>TriggerLeaveEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">겹쳐 있던 TriggerComponent의 영역이 떨어지는 순간 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p437--triggerstayevent.md>TriggerStayEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">TriggerComponent의 영역이 겹쳐 있는 동안 매 프레임마다 발생하는 이벤트입니다. 월드 성능 하락의 요인이 될 수 있으므로 사용 시 주의가 필요합니다. </td> </tr> </tbody> </table>

# Examples
다음은 체력 회복 공간을 만드는 예제입니다.
플레이어가 `Heal`이라는 이름의 Entity의 트리거 영역 안에 있는 동안 Hp를 증가시킵니다.  플레이어가 트리거 영역 안에 들어와 있는지 알기 위해 `TriggerEnterEvent`, `TriggerLeaveEvent`를 사용할 수 있습니다.

```lua
Property:
[Sync]
boolean IsGettingHealed = false
[Sync]
number Hp = 1000
 
Method:
[server only]
void OnUpdate (number delta)
{
	if self.IsGettingHealed then
		local player = self.Entity.PlayerComponent
		     
		self.Hp = self.Hp + (10.0 * delta)
		player.Hp = math.floor(self.Hp)
	end
}
 
Event Handler:
[server only] [self]
HandleTriggerEnterEvent (TriggerEnterEvent event)
{
	-- Parameters
	local TriggerBodyEntity = event.TriggerBodyEntity
	--------------------------------------------------------
	 
	if TriggerBodyEntity.Name == "Heal" then
		self.IsGettingHealed = true
	end
}
 
[server only] [self]
HandleTriggerLeaveEvent (TriggerLeaveEvent event)
{
	-- Parameters
	local TriggerBodyEntity = event.TriggerBodyEntity
	--------------------------------------------------------
	 
	if TriggerBodyEntity.Name == "Heal" then
		self.IsGettingHealed = false
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p462--playercomponent.md>PlayerComponent</a></span>
* <span style="color:#3167ad"><a href=../events/p430--triggerenterevent.md>TriggerEnterEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p442--triggerleaveevent.md>TriggerLeaveEvent</a></span>
* <span style="color:#3167ad"><a href=../lua/p918--math.md>math</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=475 -->
