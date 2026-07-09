---
id: 378
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/RigidbodyComponent"
content_sha256: e66364a8147e05f31e46b9cb6483b6c6c87dbf4f6f351c996b39fa23c9c97877
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 51
html_tables: 51
type_badges: []
full_official_content: true
---

# RigidbodyComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RigidbodyComponent`
- 분류: `Components / RigidbodyComponent`
- 페이지 ID: `378`
- 멤버 행: `51`
- 원문 HTML 표: `51`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 26, `Methods` 17, `Events` 8
- 배지: `Sync` 3, `HideFromInspector` 3, `ReadOnly` 2, `Deprecated` 1

## 소스

[원본 API JSON](../../_source/api/p378.json) · [원본 content](../../_source/pages/p378.md) · [원본 info](../../_source/info/p378.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/RigidbodyComponent)

## 멤버 빠른 찾기

<a id="member-float-airaccelerationx-0001-a7dd3161"></a>
### `float AirAccelerationX`
- 종류: `Properties`
- 배지: 없음
- 설명: 공중에서의 속도를 보정합니다. 값이 증가할 수록 공중에서의 이동 속도가 빨라집니다.

<a id="member-float-airdecelerationx-0002-80e0307a"></a>
### `float AirDecelerationX`
- 종류: `Properties`
- 배지: 없음
- 설명: 공중에서의 입력이 없을 경우 X축의 이동 속도가 얼마나 빠르게 멈추는지를 보정합니다.

<a id="member-boolean-applyclimbablerotation-0003-f80dd15e"></a>
### `boolean ApplyClimbableRotation`
- 종류: `Properties`
- 배지: `Sync`
- 설명: true인 경우 회전하거나 기울어진 사다리를 탄 캐릭터는 사다리의 모습을 따릅니다. false인 경우 캐릭터는 사다리의 기울기, 회전에 영향을 받지 않습니다.

<a id="member-float-downjumpspeed-0004-18af78df"></a>
### `float DownJumpSpeed`
- 종류: `Properties`
- 배지: 없음
- 설명: 아래 점프 시 위로 튀어 오르는 속도를 조절합니다.

<a id="member-boolean-enablekinematicmovejump-0005-a36b66a1"></a>
### `boolean EnableKinematicMoveJump`
- 종류: `Properties`
- 배지: 없음
- 설명: KinematicMove가 true일 때, 점프 기능을 사용할지 여부를 설정합니다.

<a id="member-float-fallspeedmaxx-0006-ef553387"></a>
### `float FallSpeedMaxX`
- 종류: `Properties`
- 배지: 없음
- 설명: 공중에서의 X축 최대 속도 제한값을 보정합니다.

<a id="member-float-fallspeedmaxy-0007-f53d510a"></a>
### `float FallSpeedMaxY`
- 종류: `Properties`
- 배지: 없음
- 설명: 공중에서의 Y축 최대 속도 제한값을 보정합니다.

<a id="member-float-gravity-0008-9340883f"></a>
### `float Gravity`
- 종류: `Properties`
- 배지: 없음
- 설명: 중력값입니다. 공중에서 이동할 때에 지상으로 얼마나 빨리 떨어질 것인가와 연관이 있습니다. 입력값이 클수록 더욱 더 빠르게 떨어집니다.

<a id="member-boolean-ignoremoveboundary-0009-eb7f8554"></a>
### `boolean IgnoreMoveBoundary`
- 종류: `Properties`
- 배지: 없음
- 설명: true인 경우 지형에 의해 생성된 맵 영역을 벗어날 수 있습니다.

<a id="member-boolean-isblockverticalline-0010-1c38d91d"></a>
### `boolean IsBlockVerticalLine`
- 종류: `Properties`
- 배지: 없음
- 설명: true일 경우 기본 이동과 다르게 세로 지형이 무조건 막힙니다. 벽 같은 지형을 무조건 통과할 수 없도록 할 때 사용합니다.

<a id="member-boolean-isolatedmove-0011-b18907fe"></a>
### `boolean IsolatedMove`
- 종류: `Properties`
- 배지: 없음
- 설명: 값이 true일 경우 발판 끝에 도달해도 떨어지지 않습니다. 점프 같은 외부 이동으로는 발판을 벗어날 수 있습니다.

<a id="member-float-jumpbias-0012-a02eb653"></a>
### `float JumpBias`
- 종류: `Properties`
- 배지: 없음
- 설명: 캐릭터가 얼마만큼 공중에 처음 뜰지를 설정합니다.

<a id="member-boolean-kinematicmove-0013-954d3500"></a>
### `boolean KinematicMove`
- 종류: `Properties`
- 배지: 없음
- 설명: true인 경우 탑다운 방식의 상하좌우 이동으로 변경됩니다.

<a id="member-vector2-kinematicmoveacceleration-0014-fefd564e"></a>
### `Vector2 KinematicMoveAcceleration`
- 종류: `Properties`
- 배지: 없음
- 설명: 이동 속력을 설정합니다. KinematicMove가 true일 때 동작합니다.

<a id="member-automaticlayeroption-layersettingtype-0015-9b3dfaec"></a>
### `AutomaticLayerOption LayerSettingType`
- 종류: `Properties`
- 배지: `Sync`
- 설명: RigidbodyComponent와 foothold, 사다리, 로프의 SortingLayer 값의 관계를 설정합니다.

<a id="member-float-mass-0016-cd1e5d29"></a>
### `float Mass`
- 종류: `Properties`
- 배지: 없음
- 설명: 질량을 설정합니다. 값이 클 수록 가감속이 느려지고 외부 요인에 대한 반응성이 낮아집니다. 0보다 큰 값만 설정할 수 있습니다.

<a id="member-vector2-movevelocity-0017-bbc7c5d6"></a>
### `Vector2 MoveVelocity`
- 종류: `Properties`
- 배지: `HideFromInspector`
- 설명: 이동에 필요한 입력값입니다. 주로 MovementComponent에서 입력을 제어합니다. X가 양수일 경우 오른쪽, Y가 양수일 경우 위쪽을 나타냅니다.

<a id="member-vector2-realmovevelocity-0018-c3ebf875"></a>
### `Vector2 RealMoveVelocity`
- 종류: `Properties`
- 배지: `HideFromInspector`
- 설명: 직전에 이동된 양을 나타냅니다. 읽기 전용이며 이동량 정보가 필요할 때 사용합니다. 이동 주체에 따라 유효한 실행공간이 존재하며 LocalPlayer는 Client, 그 외는 Server에서 값을 가집니다.

<a id="member-float-walkacceleration-0019-5c2d1360"></a>
### `float WalkAcceleration`
- 종류: `Properties`
- 배지: 없음
- 설명: 지형 이동 시 가감속 값을 나타냅니다. 입력값이 클수록 더욱 더 빠르게 최대 속도에 도달합니다.

<a id="member-float-walkdrag-0020-0feabe28"></a>
### `float WalkDrag`
- 종류: `Properties`
- 배지: 없음
- 설명: 지형 이동 시 미끄러짐에 저항하는 힘입니다. 입력값이 클수록 미끄러지지 않고 빠르게 멈추게 됩니다. 맵, 지형, 캐릭터의 속성을 계산해 최종 적용 값은 0.5부터 2 사이의 범위입니다.

<a id="member-float-walkjump-0021-2c4fb5fe"></a>
### `float WalkJump`
- 종류: `Properties`
- 배지: 없음
- 설명: 점프 시 얼마나 높게 뛰어오를지에 대한 값입니다. 값이 클수록 높게 뜁니다.

<a id="member-float-walkslant-0022-677a39ea"></a>
### `float WalkSlant`
- 종류: `Properties`
- 배지: 없음
- 설명: 지형 이동 시 경사를 얼마나 잘 넘을 수 있는지와 연관된 값입니다. 입력값이 크면 급경사를 넘어갈 수 있습니다. 0부터 1 사이의 값을 가집니다.

<a id="member-float-walkspeed-0023-52109a47"></a>
### `float WalkSpeed`
- 종류: `Properties`
- 배지: 없음
- 설명: 지형 이동 시 최대 이동 속도 값을 조절합니다.

<a id="member-boolean-enable-0024-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0025-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0026-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-addforce-vector2-forcepower-0027-cba49779"></a>
### `void AddForce(Vector2 forcePower)`
- 종류: `Methods`
- 배지: 없음
- 설명: 엔티티에 가해지는 힘을 더합니다. 엔티티는 기존 힘에 추가로 더해진 힘의 방향으로 가·감속 운동을 하게 됩니다.

<a id="member-void-attachto-string-entityid-vector3-offset-0028-9c386914"></a>
### `void AttachTo(string entityId, Vector3 offset)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이 엔티티를 entityId에 해당하는 엔티티에게 붙힙니다. 이로서 이 엔티티는 물리 동작을 하지 않고 붙혀진 엔티티의 이동에 종속되게 됩니다.

<a id="member-void-detach-0029-759b662d"></a>
### `void Detach()`
- 종류: `Methods`
- 배지: 없음
- 설명: RigidbodyComponent:AttachTo(string, Vector3)로 다른 엔티티에 붙어 있던 엔티티를 떼어냅니다.

<a id="member-boolean-downjump-0030-036dff31"></a>
### `boolean DownJump()`
- 종류: `Methods`
- 배지: 없음
- 설명: 아래 점프를 수행합니다. 아래 점프는 지형 위에 있을 때만 유효합니다.

<a id="member-foothold-getcurrentfoothold-0031-86e097ef"></a>
### `Foothold GetCurrentFoothold()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 밟고 있는 Foothold를 반환합니다.

<a id="member-vector2-getcurrentfootholdperpendicular-0032-fb829e73"></a>
### `Vector2 GetCurrentFootholdPerpendicular()`
- 종류: `Methods`
- 배지: 없음
- 설명: 밟고 있는 지형의 수직선을 반환합니다.

<a id="member-boolean-isonground-0033-47aeee22"></a>
### `boolean IsOnGround()`
- 종류: `Methods`
- 배지: 없음
- 설명: 지형 위에 서 있는지를 확인합니다.

<a id="member-boolean-justjump-vector2-jumprate-0034-39ce3ef3"></a>
### `boolean JustJump(Vector2 jumpRate)`
- 종류: `Methods`
- 배지: 없음
- 설명: 대상을 점프시킵니다.

<a id="member-void-positionreset-0035-6c3af6fd"></a>
### `void PositionReset()`
- 종류: `Methods`
- 배지: 없음
- 설명: 누적된 위치 계산 정보를 삭제하고, 현재 위치를 기반으로 새롭게 계산합니다.

<a id="member-boolean-predictfootholdend-float-distance-boolean-isfoward-0036-7a25539b"></a>
### `boolean PredictFootholdEnd(float distance, boolean isFoward)`
- 종류: `Methods`
- 배지: 없음
- 설명: 지금 밟고 있는 발판에서 distance만큼 이동할 수 있는지 확인합니다. isForward가 true면 오른쪽, false면 왼쪽 방향을 확인합니다.현재 위치에서 발판 끝까지 거리가 distance보다 멀면 true, 가까우면 false를 반환합니다. 발판을 밟고 있지 않다면 false를 반환합니다.

<a id="member-void-setforce-vector2-forcepower-0037-e8fd0ff0"></a>
### `void SetForce(Vector2 forcePower)`
- 종류: `Methods`
- 배지: 없음
- 설명: 엔티티에 가해지는 힘을 설정합니다. 엔티티는 설정한 힘의 방향으로 가·감속 운동을 하게 됩니다.

<a id="member-void-setforcereserve-vector2-forcepower-0038-0628869b"></a>
### `void SetForceReserve(Vector2 forcePower)`
- 종류: `Methods`
- 배지: 없음
- 설명: 힘을 즉시 가하지 않고, 현재 프레임에서의 이동이 끝난 후 주어진 입력값으로 힘을 대체합니다.

<a id="member-void-setposition-vector2-position-0039-0751931d"></a>
### `void SetPosition(Vector2 position)`
- 종류: `Methods`
- 배지: 없음
- 설명: 로컬 좌표 기준으로 엔티티의 위치를 설정합니다.

<a id="member-void-setusecustommove-boolean-isuse-0040-3a0ebea1"></a>
### `void SetUseCustomMove(boolean isUse)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. RigidbodyComponent의 Enable 프로퍼티를 사용하세요.

<a id="member-void-setworldposition-vector2-position-0041-42ae2a22"></a>
### `void SetWorldPosition(Vector2 position)`
- 종류: `Methods`
- 배지: 없음
- 설명: 월드 좌표 기준으로 엔티티의 위치를 설정합니다.

<a id="member-boolean-isclient-0042-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0043-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-footholdcollisionevent-0044-b29ab8a9"></a>
### `FootholdCollisionEvent`
- 종류: `Events`
- 배지: 없음
- 설명: RigidBodyComponent가 발판에 충돌했을 때 발생하는 이벤트입니다.

<a id="member-footholdenterevent-0045-5cdebffd"></a>
### `FootholdEnterEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티가 발판에 붙었을 때 발생하는 이벤트입니다.

<a id="member-footholdleaveevent-0046-25b42d32"></a>
### `FootholdLeaveEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티가 발판에서 떨어졌을 때 발생하는 이벤트입니다.

<a id="member-rigidbodyattachevent-0047-4e77f94a"></a>
### `RigidbodyAttachEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티가 RigidbodyComponent:AttachTo(string, Vector3)를 통해 특정 엔티티에 붙었을 때 발생하는 이벤트입니다. 플레이어는 클라이언트에서 발생하고, 그 외의 엔티티는 서버 공간에서 발생합니다.

<a id="member-rigidbodyclimbableattachstartevent-0048-7033cc15"></a>
### `RigidbodyClimbableAttachStartEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Avatar가 사다리, 로프를 타기 전에 발생하는 이벤트입니다.

<a id="member-rigidbodyclimbabledetachendevent-0049-6ae41bc3"></a>
### `RigidbodyClimbableDetachEndEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Avatar가 사다리, 로프에서 떨어진 후에 발생하는 이벤트입니다.

<a id="member-rigidbodydetachevent-0050-b4142c45"></a>
### `RigidbodyDetachEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티가 RigidbodyComponent:Detach()를 통해 Attach 상태가 해제될 때 발생하는 이벤트입니다. 플레이어는 클라이언트에서 발생하고, 그 외의 엔티티는 서버 공간에서 발생합니다.

<a id="member-rigidbodykinematicmovejumpevent-0051-7a33d006"></a>
### `RigidbodyKinematicMoveJumpEvent`
- 종류: `Events`
- 배지: 없음
- 설명: KinematicMove 프로퍼티가 true인 경우 점프하거나 착지하면 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=378 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

메이플스토리 움직임을 적용합니다. 중력 및 가·감속 영향을 받습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">AirAccelerationX</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공중에서의 속도를 보정합니다. 값이 증가할 수록 공중에서의 이동 속도가 빨라집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">AirDecelerationX</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공중에서의 입력이 없을 경우 X축의 이동 속도가 얼마나 빠르게 멈추는지를 보정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ApplyClimbableRotation</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true인 경우 회전하거나 기울어진 사다리를 탄 캐릭터는 사다리의 모습을 따릅니다. false인 경우 캐릭터는 사다리의 기울기, 회전에 영향을 받지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">DownJumpSpeed</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아래 점프 시 위로 튀어 오르는 속도를 조절합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableKinematicMoveJump</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">KinematicMove가 true일 때, 점프 기능을 사용할지 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">FallSpeedMaxX</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공중에서의 X축 최대 속도 제한값을 보정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">FallSpeedMaxY</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공중에서의 Y축 최대 속도 제한값을 보정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Gravity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">중력값입니다. 공중에서 이동할 때에 지상으로 얼마나 빨리 떨어질 것인가와 연관이 있습니다. 입력값이 클수록 더욱 더 빠르게 떨어집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IgnoreMoveBoundary</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true인 경우 지형에 의해 생성된 맵 영역을 벗어날 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsBlockVerticalLine</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true일 경우 기본 이동과 다르게 세로 지형이 무조건 막힙니다. 벽 같은 지형을 무조건 통과할 수 없도록 할 때 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsolatedMove</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값이 true일 경우 발판 끝에 도달해도 떨어지지 않습니다. 점프 같은 외부 이동으로는 발판을 벗어날 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">JumpBias</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">캐릭터가 얼마만큼 공중에 처음 뜰지를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">KinematicMove</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true인 경우 탑다운 방식의 상하좌우 이동으로 변경됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">KinematicMoveAcceleration</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이동 속력을 설정합니다. KinematicMove가 true일 때 동작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p955--automaticlayeroption.md>AutomaticLayerOption</a></span> <span style="font-weight:bold">LayerSettingType</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">RigidbodyComponent와 foothold, 사다리, 로프의 SortingLayer 값의 관계를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Mass</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">질량을 설정합니다. 값이 클 수록 가감속이 느려지고 외부 요인에 대한 반응성이 낮아집니다. 0보다 큰 값만 설정할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">MoveVelocity</span> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이동에 필요한 입력값입니다. 주로 MovementComponent에서 입력을 제어합니다. X가 양수일 경우 오른쪽, Y가 양수일 경우 위쪽을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">RealMoveVelocity</span> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">직전에 이동된 양을 나타냅니다. 읽기 전용이며 이동량 정보가 필요할 때 사용합니다. 이동 주체에 따라 유효한 실행공간이 존재하며 LocalPlayer는 Client, 그 외는 Server에서 값을 가집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">WalkAcceleration</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지형 이동 시 가감속 값을 나타냅니다. 입력값이 클수록 더욱 더 빠르게 최대 속도에 도달합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">WalkDrag</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지형 이동 시 미끄러짐에 저항하는 힘입니다. 입력값이 클수록 미끄러지지 않고 빠르게 멈추게 됩니다. 맵, 지형, 캐릭터의 속성을 계산해 최종 적용 값은 0.5부터 2 사이의 범위입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">WalkJump</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">점프 시 얼마나 높게 뛰어오를지에 대한 값입니다. 값이 클수록 높게 뜁니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">WalkSlant</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지형 이동 시 경사를 얼마나 잘 넘을 수 있는지와 연관된 값입니다. 입력값이 크면 급경사를 넘어갈 수 있습니다. 0부터 1 사이의 값을 가집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">WalkSpeed</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지형 이동 시 최대 이동 속도 값을 조절합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">AddForce</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">forcePower</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티에 가해지는 힘을 더합니다. 엔티티는 기존 힘에 추가로 더해진 힘의 방향으로 가·감속 운동을 하게 됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">AttachTo</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">entityId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">offset</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 엔티티를 entityId에 해당하는 엔티티에게 붙힙니다. 이로서 이 엔티티는 물리 동작을 하지 않고 붙혀진 엔티티의 이동에 종속되게 됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Detach</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">RigidbodyComponent:AttachTo(string, Vector3)로 다른 엔티티에 붙어 있던 엔티티를 떼어냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DownJump</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아래 점프를 수행합니다. 아래 점프는 지형 위에 있을 때만 유효합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p707--foothold.md>Foothold</a></span></span> <span style="font-weight:bold">GetCurrentFoothold</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 밟고 있는 Foothold를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:bold">GetCurrentFootholdPerpendicular</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">밟고 있는 지형의 수직선을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsOnGround</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지형 위에 서 있는지를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">JustJump</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">jumpRate</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">대상을 점프시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">PositionReset</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">누적된 위치 계산 정보를 삭제하고, 현재 위치를 기반으로 새롭게 계산합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">PredictFootholdEnd</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">distance</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isFoward</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지금 밟고 있는 발판에서 distance만큼 이동할 수 있는지 확인합니다. isForward가 true면 오른쪽, false면 왼쪽 방향을 확인합니다.<br/>현재 위치에서 발판 끝까지 거리가 distance보다 멀면 true, 가까우면 false를 반환합니다. 발판을 밟고 있지 않다면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetForce</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">forcePower</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티에 가해지는 힘을 설정합니다. 엔티티는 설정한 힘의 방향으로 가·감속 운동을 하게 됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetForceReserve</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">forcePower</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">힘을 즉시 가하지 않고, 현재 프레임에서의 이동이 끝난 후 주어진 입력값으로 힘을 대체합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">로컬 좌표 기준으로 엔티티의 위치를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetUseCustomMove</span>(<span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isUse</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. RigidbodyComponent의 Enable 프로퍼티를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetWorldPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 좌표 기준으로 엔티티의 위치를 설정합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p435--footholdcollisionevent.md>FootholdCollisionEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">RigidBodyComponent가 발판에 충돌했을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p698--footholdenterevent.md>FootholdEnterEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 발판에 붙었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p699--footholdleaveevent.md>FootholdLeaveEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 발판에서 떨어졌을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p915--rigidbodyattachevent.md>RigidbodyAttachEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 RigidbodyComponent:AttachTo(string, Vector3)를 통해 특정 엔티티에 붙었을 때 발생하는 이벤트입니다. 플레이어는 클라이언트에서 발생하고, 그 외의 엔티티는 서버 공간에서 발생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p959--rigidbodyclimbableattachstartevent.md>RigidbodyClimbableAttachStartEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Avatar가 사다리, 로프를 타기 전에 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p960--rigidbodyclimbabledetachendevent.md>RigidbodyClimbableDetachEndEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Avatar가 사다리, 로프에서 떨어진 후에 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p916--rigidbodydetachevent.md>RigidbodyDetachEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 RigidbodyComponent:Detach()를 통해 Attach 상태가 해제될 때 발생하는 이벤트입니다. 플레이어는 클라이언트에서 발생하고, 그 외의 엔티티는 서버 공간에서 발생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1336--rigidbodykinematicmovejumpevent.md>RigidbodyKinematicMoveJumpEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">KinematicMove 프로퍼티가 true인 경우 점프하거나 착지하면 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples

#### AttachTo
특정 오브젝트에 닿으면 Attach 되고 attach 된 상태에서 3초 후 Dtach됩니다.

```lua
Property:
[Sync]
number time = 0
[Sync]
boolean isAttached = false

Method:
[client]
void AttachTo (string entityId)
{
	self.Entity.RigidbodyComponent:AttachTo(entityId, Vector3.zero)
	self.isAttached = true
}

[client only]
void OnUpdate (number delta)
{
	if self.isAttached == false then
		return
	end
	 
	self.time = self.time + delta
	 
	if self.time >= 3.0 then
		self.Entity.RigidbodyComponent:Detach()
		self.time = 0
		self.isAttached = false
	end
}

Event Handler:
[self]
HandleTriggerEnterEvent (TriggerEnterEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: TriggerComponent
	-- Space: Server, Client
	---------------------------------------------------------
	
	-- Parameters
	local TriggerBodyEntity = event.TriggerBodyEntity
	---------------------------------------------------------
	if TriggerBodyEntity.Name == "Name" then
		self:AttachTo(TriggerBodyEntity.Id)
	end
}
```

#### PredictFootholdEnd
발판의 끝점이 특정 distance만큼 떨어져 있는지 판별합니다. 캐릭터가 밟고 있는 발판에서 양의 방향으로 발판의 끝이 10보다 가까우면 true, 멀다면 false를 반환합니다.
이에 따라 Entity의 Enable이 변경됩니다.

```lua
Method:
[client only]
void OnUpdate (number delta)
{
	local entity = _EntityService:GetEntityByPath(EntityPath)
	if self.Entity.RigidbodyComponent:PredictFootholdEnd(10, true) then
		entity.Enable = true
	else
		entity.Enable = false
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p475--triggercomponent.md>TriggerComponent</a></span>
* <span style="color:#3167ad"><a href=../events/p430--triggerenterevent.md>TriggerEnterEvent</a></span>
* [메이플 이동 개념 이해하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p750.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=378 -->
