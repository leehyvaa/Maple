---
id: 598
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/KinematicbodyComponent"
content_sha256: dcedb455aec45d47742f0e1d0f01a842700d77f3da2192cfd6fecfdd6c1496f3
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 30
html_tables: 30
type_badges: []
full_official_content: true
---

# KinematicbodyComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `KinematicbodyComponent`
- 분류: `Components / KinematicbodyComponent`
- 페이지 ID: `598`
- 멤버 행: `30`
- 원문 HTML 표: `30`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 16, `Methods` 9, `Events` 5
- 배지: `Deprecated` 1, `Sync` 12, `HideFromInspector` 2, `ReadOnly` 2, `ScriptOverridable` 2

## 소스

[원본 API JSON](../../_source/api/p598.json) · [원본 content](../../_source/pages/p598.md) · [원본 info](../../_source/info/p598.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/KinematicbodyComponent)

## 멤버 빠른 찾기

<a id="member-vector2-acceleration-0001-9b2b62db"></a>
### `Vector2 Acceleration`
- 종류: `Properties`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 프로퍼티입니다. SpeedFactor 프로퍼티를 사용하세요.

<a id="member-boolean-applyclimbablerotation-0002-f80dd15e"></a>
### `boolean ApplyClimbableRotation`
- 종류: `Properties`
- 배지: `Sync`
- 설명: true인 경우 회전하거나 기울어진 사다리를 탄 캐릭터는 사다리의 모습을 따릅니다. false인 경우 캐릭터는 사다리의 기울기, 회전에 영향을 받지 않습니다.

<a id="member-boolean-enablejump-0003-afafebb6"></a>
### `boolean EnableJump`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 점프 기능을 사용할지 여부를 나타냅니다.

<a id="member-boolean-enableshadow-0004-e032959b"></a>
### `boolean EnableShadow`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 그림자를 사용할지 여부를 나타냅니다.

<a id="member-boolean-enabletilecollision-0005-572bddb8"></a>
### `boolean EnableTileCollision`
- 종류: `Properties`
- 배지: `Sync`
- 설명: RectTileMap과의 충돌 기능을 사용할지 여부를 설정합니다. 값이 false일 경우 충돌 타일과 충돌하지 않습니다. 또한 RectTileCollisionBeginEvent 및 RectTileCollisionEndEvent도 발생하지 않습니다.

<a id="member-float-jumpdrag-0006-fe9ecc78"></a>
### `float JumpDrag`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 점프 속력 감소량입니다. 값이 클수록 지면에 더 빨리 떨어집니다.

<a id="member-float-jumpspeed-0007-721801c2"></a>
### `float JumpSpeed`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 점프 속력입니다. 값이 클수록 더 높이 점프합니다.

<a id="member-vector2-movevelocity-0008-bbc7c5d6"></a>
### `Vector2 MoveVelocity`
- 종류: `Properties`
- 배지: `HideFromInspector`
- 설명: 이동 속도를 설정합니다. SpeedFactor를 곱한 값이 최종 속도가 됩니다.플레이어가 방향키를 이동하거나, MovementComponent:MoveToDirection() 함수를 호출했을 때 MoveVelocity 값이 변경됩니다.

<a id="member-color-shadowcolor-0009-1f8b9917"></a>
### `Color ShadowColor`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 그림자 색상입니다.

<a id="member-vector2-shadowoffset-0010-824288bb"></a>
### `Vector2 ShadowOffset`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 그림자 위치입니다.

<a id="member-float-shadowscalingratio-0011-e48fd395"></a>
### `float ShadowScalingRatio`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 그림자 크기 변화율입니다. 엔티티의 점프 높이에 따라 크기가 변화합니다.

<a id="member-vector2-shadowsize-0012-265af409"></a>
### `Vector2 ShadowSize`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 그림자 크기입니다.

<a id="member-vector2-speedfactor-0013-f16c04a9"></a>
### `Vector2 SpeedFactor`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 이동할 때 X축, Y축 속력에 곱해지는 가중치입니다. 값이 클수록 이동 속력이 빨라집니다.

<a id="member-boolean-enable-0014-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0015-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0016-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-vector2-getgroundposition-0017-73746a49"></a>
### `Vector2 GetGroundPosition()`
- 종류: `Methods`
- 배지: 없음
- 설명: 로컬 좌표 기준으로 바닥 위치를 반환합니다.

<a id="member-vector2-getworldgroundposition-0018-50ce6bb4"></a>
### `Vector2 GetWorldGroundPosition()`
- 종류: `Methods`
- 배지: 없음
- 설명: 월드 좌표 기준으로 바닥 위치를 반환합니다.

<a id="member-boolean-isonground-0019-47aeee22"></a>
### `boolean IsOnGround()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 지면에 닿아 있는 상태인지 확인합니다. 점프 중일 때 false를 반환합니다.

<a id="member-void-onenterrecttile-recttileenterevent-enterevent-0020-05e133eb"></a>
### `void OnEnterRectTile(RectTileEnterEvent enterEvent)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: RectTileEnterEvent 발생 시 호출되는 함수입니다.

<a id="member-void-onleaverecttile-recttileleaveevent-leaveevent-0021-61f8e863"></a>
### `void OnLeaveRectTile(RectTileLeaveEvent leaveEvent)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: RectTileLeaveEvent 발생 시 호출되는 함수입니다.

<a id="member-void-setposition-vector2-position-0022-0751931d"></a>
### `void SetPosition(Vector2 position)`
- 종류: `Methods`
- 배지: 없음
- 설명: 로컬 좌표 기준으로 엔티티의 위치를 설정합니다.

<a id="member-void-setworldposition-vector2-position-0023-42ae2a22"></a>
### `void SetWorldPosition(Vector2 position)`
- 종류: `Methods`
- 배지: 없음
- 설명: 월드 좌표 기준으로 엔티티의 위치를 설정합니다.

<a id="member-boolean-isclient-0024-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0025-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-kinematicbodyjumpevent-0026-ea0d7f43"></a>
### `KinematicbodyJumpEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 점프 상태가 변경될 때 발생하는 이벤트입니다.

<a id="member-recttilecollisionbeginevent-0027-651f8554"></a>
### `RectTileCollisionBeginEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 충돌 가능한 타일과 접촉했을 때 발생하는 이벤트입니다.

<a id="member-recttilecollisionendevent-0028-263cf78e"></a>
### `RectTileCollisionEndEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 충돌한 타일에서 벗어날 때 발생하는 이벤트입니다.

<a id="member-recttileenterevent-0029-09c53312"></a>
### `RectTileEnterEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 특정 사각형 타일에 진입했을 때 발생하는 이벤트입니다.

<a id="member-recttileleaveevent-0030-029daf35"></a>
### `RectTileLeaveEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 특정 사각형 타일에서 벗어났을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=598 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

탑다운 방식의 상하좌우 이동, 점프 및 렉트 타일과의 충돌 기능을 제공합니다. 중력과 가·감속 영항을 받지 않습니다. 타일맵이 RectTile일 때 동작합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Acceleration</span> <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 프로퍼티입니다. SpeedFactor 프로퍼티를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ApplyClimbableRotation</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true인 경우 회전하거나 기울어진 사다리를 탄 캐릭터는 사다리의 모습을 따릅니다. false인 경우 캐릭터는 사다리의 기울기, 회전에 영향을 받지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableJump</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프 기능을 사용할지 여부를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableShadow</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">그림자를 사용할지 여부를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableTileCollision</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">RectTileMap과의 충돌 기능을 사용할지 여부를 설정합니다. 값이 false일 경우 충돌 타일과 충돌하지 않습니다. 또한 RectTileCollisionBeginEvent 및 RectTileCollisionEndEvent도 발생하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">JumpDrag</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프 속력 감소량입니다. 값이 클수록 지면에 더 빨리 떨어집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">JumpSpeed</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프 속력입니다. 값이 클수록 더 높이 점프합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">MoveVelocity</span> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이동 속도를 설정합니다. SpeedFactor를 곱한 값이 최종 속도가 됩니다.<br/>플레이어가 방향키를 이동하거나, MovementComponent:MoveToDirection() 함수를 호출했을 때 MoveVelocity 값이 변경됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span> <span style="font-weight:bold">ShadowColor</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">그림자 색상입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">ShadowOffset</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">그림자 위치입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">ShadowScalingRatio</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">그림자 크기 변화율입니다. 엔티티의 점프 높이에 따라 크기가 변화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">ShadowSize</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">그림자 크기입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">SpeedFactor</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이동할 때 X축, Y축 속력에 곱해지는 가중치입니다. 값이 클수록 이동 속력이 빨라집니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:bold">GetGroundPosition</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">로컬 좌표 기준으로 바닥 위치를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:bold">GetWorldGroundPosition</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 좌표 기준으로 바닥 위치를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsOnGround</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 지면에 닿아 있는 상태인지 확인합니다. 점프 중일 때 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">OnEnterRectTile</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p617--recttileenterevent.md>RectTileEnterEvent</a></span></span> <span style="font-weight:normal">enterEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">RectTileEnterEvent 발생 시 호출되는 함수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">OnLeaveRectTile</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p618--recttileleaveevent.md>RectTileLeaveEvent</a></span></span> <span style="font-weight:normal">leaveEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">RectTileLeaveEvent 발생 시 호출되는 함수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">로컬 좌표 기준으로 엔티티의 위치를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetWorldPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 좌표 기준으로 엔티티의 위치를 설정합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p616--kinematicbodyjumpevent.md>KinematicbodyJumpEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프 상태가 변경될 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p912--recttilecollisionbeginevent.md>RectTileCollisionBeginEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌 가능한 타일과 접촉했을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p913--recttilecollisionendevent.md>RectTileCollisionEndEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌한 타일에서 벗어날 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p617--recttileenterevent.md>RectTileEnterEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 사각형 타일에 진입했을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p618--recttileleaveevent.md>RectTileLeaveEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 사각형 타일에서 벗어났을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples

점프로 타일을 뛰어 넘는 예제입니다.

```lua
Method:
[client only]
void OnUpdate ()
{
	if _UserService.LocalPlayer ~= self.Entity then
		return
	end
	 
	local kinematicbody = self.Entity.KinematicbodyComponent
	 
	local isOnGround = kinematicbody:IsOnGround()
	kinematicbody.EnableTileCollision = isOnGround
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../events/p616--kinematicbodyjumpevent.md>KinematicbodyJumpEvent</a></span>
* <span style="color:#3167ad"><a href=../services/p311--userservice.md>UserService</a></span>
* [RectTileMap에서 캐릭터 이동 제어](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p748.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=598 -->
