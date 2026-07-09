---
id: 374
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/MovementComponent"
content_sha256: 87e1703f721c77fa1d33f0c1a9a95bb1313ac99cdf215f032fe93491ee43de84
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 19
html_tables: 19
type_badges: []
full_official_content: true
---

# MovementComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `MovementComponent`
- 분류: `Components / MovementComponent`
- 페이지 ID: `374`
- 멤버 행: `19`
- 원문 HTML 표: `19`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 6, `Methods` 11, `Events` 2
- 배지: `Sync` 4, `ReadOnly` 3, `HideFromInspector` 2

## 소스

[원본 API JSON](../../_source/api/p374.json) · [원본 content](../../_source/pages/p374.md) · [원본 info](../../_source/info/p374.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/MovementComponent)

## 멤버 빠른 찾기

<a id="member-float-inputspeed-0001-7fdddbbd"></a>
### `float InputSpeed`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 이동 속력을 설정합니다. 값이 클수록 이동 속력이 빨라집니다.- RigidbodyComponent가 true인 경우 좌우의 속력이 변경됩니다.- KinematicMove가 true인 경우 상하좌우의 속력이 변경됩니다.- KinamaticbodyComponent가 true인 경우 상하좌우 속력이 변경됩니다.- SideviewbodyComponent가 true인 경우 좌우 속력이 변경됩니다.

<a id="member-boolean-isclimbpaused-0002-c3d8dad5"></a>
### `boolean IsClimbPaused`
- 종류: `Properties`
- 배지: `Sync`, `ReadOnly`, `HideFromInspector`
- 설명: 등반 도중 멈춘 상태인지를 확인합니다.

<a id="member-float-jumpforce-0003-31bd323d"></a>
### `float JumpForce`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 점프 힘을 설정합니다. 값이 클수록 높게 점프합니다.

<a id="member-boolean-enable-0004-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0005-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0006-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-boolean-downjump-0007-036dff31"></a>
### `boolean DownJump()`
- 종류: `Methods`
- 배지: 없음
- 설명: 아래로 점프합니다. 아래 점프 성공 여부를 반환합니다.

<a id="member-float-getclimbableheight-0008-2a8db16e"></a>
### `float GetClimbableHeight()`
- 종류: `Methods`
- 배지: 없음
- 설명: 캐릭터가 사다리나 로프에 오를 수 있는 상호작용 높이를 반환합니다.이 값은 캐릭터의 Y축 스케일에 비례하며 PlaycerControllerComponent:ActionClimb method의 climbHeight 매개 변수로 사용하기를 권장합니다.

<a id="member-boolean-isfaceleft-0009-fdd19ece"></a>
### `boolean IsFaceLeft()`
- 종류: `Methods`
- 배지: 없음
- 설명: Entity가 왼쪽으로 향하는지 여부를 반환합니다.

<a id="member-boolean-jump-0010-2bb1e67d"></a>
### `boolean Jump()`
- 종류: `Methods`
- 배지: 없음
- 설명: 점프합니다. 점프 성공 여부를 반환합니다.

<a id="member-void-movetodirection-vector2-direction-float-deltatime-0011-4288285d"></a>
### `void MoveToDirection(Vector2 direction, float deltaTime)`
- 종류: `Methods`
- 배지: 없음
- 설명: direction 방향으로 이동합니다. deltaTime은 사다리를 타고 있을 때만 적용되며, 초 단위입니다.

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

<a id="member-void-stop-0014-48a585dc"></a>
### `void Stop()`
- 종류: `Methods`
- 배지: 없음
- 설명: 이동을 멈춥니다.

<a id="member-void-updateclimbableoffset-0015-d7007faf"></a>
### `void UpdateClimbableOffset()`
- 종류: `Methods`
- 배지: 없음
- 설명: 캐릭터가 사다리나 로프를 오르는 동안 ClimbableComponent와의 상대 오프셋을 업데이트합니다.PlayerControllerComponent의 커스텀 스크립트를 구현할 때 사용합니다.

<a id="member-boolean-isclient-0016-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0017-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-changedmovementinputevent-0018-69d73b18"></a>
### `ChangedMovementInputEvent`
- 종류: `Events`
- 배지: 없음
- 설명: MovementComponent에서 이동 입력이 변경될 때 발생합니다.

<a id="member-climbpauseevent-0019-95f6bda9"></a>
### `ClimbPauseEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 물체를 타고 오르다 멈췄을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=374 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

RigidbodyComponent, KinematicbodyComponent, SideviewbodyComponent를 제어하기 위한 이동 관련 기능을 제공합니다. 점프력과 속력을 간단하게 수정할 수 있습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">InputSpeed</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이동 속력을 설정합니다. 값이 클수록 이동 속력이 빨라집니다.<br/><br/>- RigidbodyComponent가 true인 경우 좌우의 속력이 변경됩니다.<br/>- KinematicMove가 true인 경우 상하좌우의 속력이 변경됩니다.<br/>- KinamaticbodyComponent가 true인 경우 상하좌우 속력이 변경됩니다.<br/>- SideviewbodyComponent가 true인 경우 좌우 속력이 변경됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsClimbPaused</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">등반 도중 멈춘 상태인지를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">JumpForce</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프 힘을 설정합니다. 값이 클수록 높게 점프합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DownJump</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아래로 점프합니다. 아래 점프 성공 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">GetClimbableHeight</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">캐릭터가 사다리나 로프에 오를 수 있는 상호작용 높이를 반환합니다.<br/>이 값은 캐릭터의 Y축 스케일에 비례하며 PlaycerControllerComponent:ActionClimb method의 climbHeight 매개 변수로 사용하기를 권장합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsFaceLeft</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Entity가 왼쪽으로 향하는지 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Jump</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프합니다. 점프 성공 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">MoveToDirection</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">direction</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">deltaTime</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">direction 방향으로 이동합니다. deltaTime은 사다리를 타고 있을 때만 적용되며, 초 단위입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">로컬 좌표 기준으로 엔티티의 위치를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetWorldPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 좌표 기준으로 엔티티의 위치를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Stop</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이동을 멈춥니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">UpdateClimbableOffset</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">캐릭터가 사다리나 로프를 오르는 동안 ClimbableComponent와의 상대 오프셋을 업데이트합니다.<br/>PlayerControllerComponent의 커스텀 스크립트를 구현할 때 사용합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p602--changedmovementinputevent.md>ChangedMovementInputEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">MovementComponent에서 이동 입력이 변경될 때 발생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p393--climbpauseevent.md>ClimbPauseEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">물체를 타고 오르다 멈췄을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples

플레이어가 왼쪽을 바라보면 키 입력이 없어도 움직임이 시작됩니다, 또한 특정 엔티티에게 닿으면 점프 높이가 조절되고 점프하며 멈추는 행동을 하는 예제입니다.

```lua
[Sync]
boolean IsStarted = false
[Sync]
boolean IsFinished = false 

Method:
[client only]
void OnUpdate (number delta)
{
	if self.IsFinished then
		-- 입력에 의한 이동도 불가능
		self.Entity.MovementComponent:Stop() 
		return
	end
	 
	if self.IsStarted == false and self.Entity.MovementComponent:IsFaceLeft() then
		self.IsStarted = true
	end
 
	if self.IsStarted == false then
		return
	end
 
	self.Entity.MovementComponent:MoveToDirection(Vector2(1,0), delta)
}

Event Hanlder:
[client only] [self]
HandleTriggerEnterEvent (TriggerEnterEvent event)
{
	-- Parameters
	local TriggerBodyEntity = event.TriggerBodyEntity
	--------------------------------------------------------
 
	if TriggerBodyEntity.Name == "Name" then
		self.Entity.MovementComponent.JumpForce = 1.5
		self.Entity.MovementComponent:Jump()
	elseif TriggerBodyEntity.Name == "Name" then
		self.Entity.MovementComponent:DownJump()
	elseif TriggerBodyEntity.Name == "Name" then
		self.IsFinished = true
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../events/p430--triggerenterevent.md>TriggerEnterEvent</a></span>
* [MovementComponent를 활용한 엔티티의 이동 제어](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p546.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=374 -->
