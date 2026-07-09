---
id: 781
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/SideviewbodyComponent"
content_sha256: 9c5d6e36e092a4c6f99071524ffd49fb1fd3e073119cf0fb8b34ef093de1f903
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 19
html_tables: 19
type_badges: []
full_official_content: true
---

# SideviewbodyComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SideviewbodyComponent`
- 분류: `Components / SideviewbodyComponent`
- 페이지 ID: `781`
- 멤버 행: `19`
- 원문 HTML 표: `19`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 9, `Methods` 6, `Events` 4
- 배지: `Sync` 6, `HideFromInspector` 2, `ReadOnly` 2

## 소스

[원본 API JSON](../../_source/api/p781.json) · [원본 content](../../_source/pages/p781.md) · [원본 info](../../_source/info/p781.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/SideviewbodyComponent)

## 멤버 빠른 찾기

<a id="member-boolean-applyclimbablerotation-0001-f80dd15e"></a>
### `boolean ApplyClimbableRotation`
- 종류: `Properties`
- 배지: `Sync`
- 설명: true인 경우 회전하거나 기울어진 사다리를 탄 캐릭터는 사다리의 모습을 따릅니다. false인 경우 캐릭터는 사다리의 기울기, 회전에 영향을 받지 않습니다.

<a id="member-float-downjumpspeed-0002-18af78df"></a>
### `float DownJumpSpeed`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 아래 점프 시 위로 튀어 오르는 속력을 조절합니다. 값이 클수록 더 높게 점프합니다.

<a id="member-boolean-enabledownjump-0003-f9579c5d"></a>
### `boolean EnableDownJump`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 아래 점프 기능을 키거나 끕니다.

<a id="member-float-jumpdrag-0004-fe9ecc78"></a>
### `float JumpDrag`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 점프 속력 감소량을 조절합니다. 값이 클수록 지면에 더 빨리 떨어집니다.

<a id="member-float-jumpspeed-0005-721801c2"></a>
### `float JumpSpeed`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 점프 시 튀어 오르는 속력을 조절합니다. 값이 클수록 더 높게 점프합니다.

<a id="member-vector2-movevelocity-0006-bbc7c5d6"></a>
### `Vector2 MoveVelocity`
- 종류: `Properties`
- 배지: `HideFromInspector`
- 설명: 이동 속도를 설정합니다. MovementComponent가 이동 제어를 위해 사용합니다.

<a id="member-boolean-enable-0007-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0008-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0009-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-recttileinfo-getunderfoottile-0010-7684e840"></a>
### `RectTileInfo GetUnderfootTile()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 밟고 있는 타일 정보를 확인하고, 밟은 타일이 없을 경우 nil을 반환합니다. 수평으로 나란히 배치된 두 타일의 경계 위에 있는 경우 왼쪽 타일을 반환합니다.

<a id="member-boolean-isonground-0011-47aeee22"></a>
### `boolean IsOnGround()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 지면에 닿아 있는 상태인지 아닌지 확인합니다.

<a id="member-void-setposition-vector2-position-0012-0751931d"></a>
### `void SetPosition(Vector2 position)`
- 종류: `Methods`
- 배지: 없음
- 설명: 로컬 좌표 기준으로 엔티티의 위치를 설정합니다.

<a id="member-void-setworldposition-vector2-position-0013-42ae2a22"></a>
### `void SetWorldPosition(Vector2 position)`
- 종류: `Methods`
- 배지: 없음
- 설명: 월드 좌표 기준으로 엔티티의 위치를 설정합니다.

<a id="member-boolean-isclient-0014-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0015-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-recttilecollisionbeginevent-0016-651f8554"></a>
### `RectTileCollisionBeginEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 충돌 가능한 타일과 접촉했을 때 발생하는 이벤트입니다.

<a id="member-recttilecollisionendevent-0017-263cf78e"></a>
### `RectTileCollisionEndEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 충돌한 타일에서 벗어날 때 발생하는 이벤트입니다.

<a id="member-recttileenterevent-0018-09c53312"></a>
### `RectTileEnterEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 특정 사각형 타일에 진입했을 때 발생하는 이벤트입니다.

<a id="member-recttileleaveevent-0019-029daf35"></a>
### `RectTileLeaveEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 특정 사각형 타일에서 벗어났을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=781 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

횡스크롤 방식의 이동 및 점프, 렉트 타일과의 충돌 기능을 제공합니다. 중력의 영향을 받으며, 가·감속 영향은 받지 않습니다. 현재 타일맵 모드가 SideViewRectTileMap일 때 동작합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ApplyClimbableRotation</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true인 경우 회전하거나 기울어진 사다리를 탄 캐릭터는 사다리의 모습을 따릅니다. false인 경우 캐릭터는 사다리의 기울기, 회전에 영향을 받지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">DownJumpSpeed</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아래 점프 시 위로 튀어 오르는 속력을 조절합니다. 값이 클수록 더 높게 점프합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableDownJump</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아래 점프 기능을 키거나 끕니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">JumpDrag</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프 속력 감소량을 조절합니다. 값이 클수록 지면에 더 빨리 떨어집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">JumpSpeed</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프 시 튀어 오르는 속력을 조절합니다. 값이 클수록 더 높게 점프합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">MoveVelocity</span> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이동 속도를 설정합니다. MovementComponent가 이동 제어를 위해 사용합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p640--recttileinfo.md>RectTileInfo</a></span></span> <span style="font-weight:bold">GetUnderfootTile</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 밟고 있는 타일 정보를 확인하고, 밟은 타일이 없을 경우 nil을 반환합니다. 수평으로 나란히 배치된 두 타일의 경계 위에 있는 경우 왼쪽 타일을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsOnGround</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 지면에 닿아 있는 상태인지 아닌지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">로컬 좌표 기준으로 엔티티의 위치를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetWorldPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 좌표 기준으로 엔티티의 위치를 설정합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p912--recttilecollisionbeginevent.md>RectTileCollisionBeginEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌 가능한 타일과 접촉했을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p913--recttilecollisionendevent.md>RectTileCollisionEndEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌한 타일에서 벗어날 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p617--recttileenterevent.md>RectTileEnterEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 사각형 타일에 진입했을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p618--recttileleaveevent.md>RectTileLeaveEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 사각형 타일에서 벗어났을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples
#### GetWallTile
측면에 닿은 벽 타일을 감지하는 예제입니다.

```lua
Property:
[None]
table WallTile = {}
 
Method:
[client only]
table GetWallTile ()
{
	return self.WallTile
}

Event Handler:
[client only] [self]
HandleRectTileCollisionBeginEvent (RectTileCollisionBeginEvent event)
{
	----------------- Native Emitter Info ------------------
	-- Emitter: KinematicbodyComponent
	-- Space: Server, Client
	--------------------------------------------------------
	-- Emitter: SideviewbodyComponent
	-- Space: Server, Client
	--------------------------------------------------------
	      
	-- Parameters
	local Entity = event.Entity
	local Normal = event.Normal
	local Point = event.Point
	local TileInfo = event.TileInfo
	local TileMap = event.TileMap
	local TilePosition = event.TilePosition
	--------------------------------------------------------
	    
	if Normal == Vector2.left or Normal == Vector2.right then
		self.WallTile ={
			info = TileInfo,
			position = TilePosition:Clone(),
			normal = Normal:Clone(),
			tilemap = TileMap
		}
	end 
}
  
[client only] 
[self]
HandleRectTileCollisionEndEvent ( RectTileCollisionEndEvent event )
{
	----------------- Native Emitter Info ------------------
	-- Emitter: KinematicbodyComponent
	-- Space: Server, Client
	--------------------------------------------------------
	-- Emitter: SideviewbodyComponent
	-- Space: Server, Client
	--------------------------------------------------------
	      
	-- Parameters
	local Entity = event.Entity
	local Normal = event.Normal
	local Point = event.Point
	local TileInfo = event.TileInfo
	local TileMap = event.TileMap
	local TilePosition = event.TilePosition
	--------------------------------------------------------
	      
	local currWallTile = self.WallTile
	      
	if currWallTile ~= nil and currWallTile.position == TilePosition then
		self.WallTile = nil
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../events/p912--recttilecollisionbeginevent.md>RectTileCollisionBeginEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p913--recttilecollisionendevent.md>RectTileCollisionEndEvent</a></span>
* <span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span>
* [SideViewRectTile모드로 맵 만들기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p758.md)
* [SideViewRectTileMap에서 캐릭터 이동 제어](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p759.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=781 -->
