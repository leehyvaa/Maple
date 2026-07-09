---
id: 386
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/UITransformComponent"
content_sha256: 54ef1cdb6742c30d41973255804dfbe9b75ae992f020540c4ff88c55d2eadee2
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 35
html_tables: 35
type_badges: []
full_official_content: true
---

# UITransformComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `UITransformComponent`
- 분류: `Components / UITransformComponent`
- 페이지 ID: `386`
- 멤버 행: `35`
- 원문 HTML 표: `35`
- 상속 출처: `Component`, `TransformComponent`
- 섹션별 멤버: `Properties` 23, `Methods` 11, `Events` 1
- 배지: `ReadOnly` 4, `HideFromInspector` 4, `Sync` 4

## 소스

[원본 API JSON](../../_source/api/p386.json) · [원본 content](../../_source/pages/p386.md) · [원본 info](../../_source/info/p386.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/UITransformComponent)

## 멤버 빠른 찾기

<a id="member-platformtype-activeplatform-0001-6c8c5504"></a>
### `PlatformType ActivePlatform`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 이 UI가 활성화되는 플랫폼을 설정합니다.

<a id="member-alignmenttype-alignmentoption-0002-4a4018eb"></a>
### `AlignmentType AlignmentOption`
- 종류: `Properties`
- 배지: 없음
- 설명: 앵커의 참조 포인트를 나타냅니다.

<a id="member-vector2-anchoredposition-0003-e7ed77fd"></a>
### `Vector2 anchoredPosition`
- 종류: `Properties`
- 배지: 없음
- 설명: 앵커 참조 포인트를 기준으로 한 UITransform의 중심 위치입니다.

<a id="member-vector2-anchorsmax-0004-fc68179e"></a>
### `Vector2 AnchorsMax`
- 종류: `Properties`
- 배지: 없음
- 설명: 오른쪽 상단 모서리가 고정되는 부모의 UITransform의 정규화된 위치입니다.

<a id="member-vector2-anchorsmin-0005-6f63c7de"></a>
### `Vector2 AnchorsMin`
- 종류: `Properties`
- 배지: 없음
- 설명: 왼쪽 하단 모서리가 고정되는 부모의 UITransform의 정규화된 위치입니다.

<a id="member-vector2-offsetmax-0006-c94cab97"></a>
### `Vector2 OffsetMax`
- 종류: `Properties`
- 배지: 없음
- 설명: 오른쪽 상단 앵커를 기준으로 한 사각형의 오른쪽 상단 모서리의 편차입니다.

<a id="member-vector2-offsetmin-0007-b3bc7d9a"></a>
### `Vector2 OffsetMin`
- 종류: `Properties`
- 배지: 없음
- 설명: 왼쪽 하단 앵커를 기준으로 한 사각형의 오른쪽 상단 모서리의 편차입니다.

<a id="member-vector2-pivot-0008-22654053"></a>
### `Vector2 Pivot`
- 종류: `Properties`
- 배지: 없음
- 설명: UI가 회전할 때 이용되는 정규화된 위치입니다.

<a id="member-vector2-rectsize-0009-5ca516cf"></a>
### `Vector2 RectSize`
- 종류: `Properties`
- 배지: 없음
- 설명: UI가 갖고 있는 크기를 나타냅니다.

<a id="member-uimodetype-uimode-0010-921bac2a"></a>
### `UIModeType UIMode`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 UI가 그려지고 있는 형태를 나타냅니다.

<a id="member-vector3-uirotation-0011-40ff609d"></a>
### `Vector3 UIRotation`
- 종류: `Properties`
- 배지: `HideFromInspector`
- 설명: 회전 값을 오일러 각으로 표현합니다.

<a id="member-vector3-uiscale-0012-b0ba71fc"></a>
### `Vector3 UIScale`
- 종류: `Properties`
- 배지: 없음
- 설명: UI의 상대적인 크기 비율입니다.

<a id="member-vector3-position-0013-2f5ef783"></a>
### `Vector3 Position`
- 종류: `Properties` · 상속: `TransformComponent`
- 배지: `Sync`
- 설명: 엔티티의 부모를 기준으로 좌표를 나타냅니다.

<a id="member-quaternion-quaternionrotation-0014-d5215643"></a>
### `Quaternion QuaternionRotation`
- 종류: `Properties` · 상속: `TransformComponent`
- 배지: `Sync`, `HideFromInspector`
- 설명: 엔티티의 회전 값을 Quaternion으로 나타냅니다.

<a id="member-vector3-rotation-0015-64d369a3"></a>
### `Vector3 Rotation`
- 종류: `Properties` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 엔티티의 회전 값을 오일러 각으로 나타냅니다. 2차원에서는 Z축을 이용하여 회전할 수 있습니다. QuaternitonRotation에 의해 동기화됩니다.

<a id="member-vector3-scale-0016-5211bc5f"></a>
### `Vector3 Scale`
- 종류: `Properties` · 상속: `TransformComponent`
- 배지: `Sync`
- 설명: 엔티티의 크기 비율을 나타냅니다.

<a id="member-vector3-worldposition-0017-66c4ae2e"></a>
### `Vector3 WorldPosition`
- 종류: `Properties` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 엔티티의 월드 기준 좌표를 나타냅니다.

<a id="member-vector3-worldrotation-0018-f6a42ccc"></a>
### `Vector3 WorldRotation`
- 종류: `Properties` · 상속: `TransformComponent`
- 배지: `HideFromInspector`
- 설명: 엔티티의 월드 기준 회전 값을 오일러 각으로 나타냅니다.

<a id="member-float-worldzrotation-0019-003b1ea5"></a>
### `float WorldZRotation`
- 종류: `Properties` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 엔티티의 월드 기준 오일러 각 회전 값 중 Z축의 값을 나타냅니다.

<a id="member-float-zrotation-0020-5bd886a6"></a>
### `float ZRotation`
- 종류: `Properties` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 엔티티의 오일러 각 회전 값 중 Z축의 값을 나타냅니다.

<a id="member-boolean-enable-0021-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0022-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0023-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-table-vector2-getworldcorners-0024-18bfb749"></a>
### `table<Vector2> GetWorldCorners()`
- 종류: `Methods`
- 배지: 없음
- 설명: UI의 사각 영역에 해당하는 4개의 꼭지점의 좌표를 좌하단, 좌상단, 우상단, 우하단 순으로 월드 좌표계로 변환하여 배열로 가져옵니다.

<a id="member-fastvector3-positionasfastvector3-0025-a4d5bcb8"></a>
### `FastVector3 PositionAsFastVector3()`
- 종류: `Methods` · 상속: `TransformComponent`
- 배지: 없음
- 설명: Position값을 FastVector3 타입으로 반환합니다.

<a id="member-void-rotate-float-angle-0026-1cb374b6"></a>
### `void Rotate(float angle)`
- 종류: `Methods` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 이 엔티티를 angle만큼 반시계 방향으로 회전시킵니다.

<a id="member-vector3-tolocaldirection-vector3-worlddirection-0027-a9d2995a"></a>
### `Vector3 ToLocalDirection(Vector3 worldDirection)`
- 종류: `Methods` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 입력 받은 방향을 월드 좌표에서 로컬 좌표로 변환합니다. Scale과 Position에 영향을 받지 않습니다.

<a id="member-vector3-tolocalpoint-vector3-worldpoint-0028-487759e7"></a>
### `Vector3 ToLocalPoint(Vector3 worldPoint)`
- 종류: `Methods` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 입력 받은 월드 좌표를 로컬 좌표로 변환합니다. Scale에 영향을 받습니다.

<a id="member-vector3-toworlddirection-vector3-localdirection-0029-47b79672"></a>
### `Vector3 ToWorldDirection(Vector3 localDirection)`
- 종류: `Methods` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 입력 받은 방향을 로컬 좌표에서 월드 좌표로 변환합니다. Scale과 Position에 영향을 받지 않습니다.

<a id="member-vector3-toworldpoint-vector3-localpoint-0030-3adfbbae"></a>
### `Vector3 ToWorldPoint(Vector3 localPoint)`
- 종류: `Methods` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 입력 받은 로컬 좌표를 월드 좌표로 변환합니다. Scale에 영향을 받습니다.

<a id="member-void-translate-float-deltax-float-deltay-0031-03b82cfb"></a>
### `void Translate(float deltaX, float deltaY)`
- 종류: `Methods` · 상속: `TransformComponent`
- 배지: 없음
- 설명: 이 엔티티의 좌표를 deltaX, deltaY만큼 이동시킵니다.

<a id="member-fastvector3-worldpositionasfastvector3-0032-b75cfcab"></a>
### `FastVector3 WorldPositionAsFastVector3()`
- 종류: `Methods` · 상속: `TransformComponent`
- 배지: 없음
- 설명: WorldPosition 값을 FastVector3 타입으로 반환합니다.

<a id="member-boolean-isclient-0033-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0034-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-uimodetypechangedevent-0035-eb8a225d"></a>
### `UIModeTypeChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: UITransformComponent의 UIMode가 바뀌었을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=386 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

UI Entity를 표시하는 필수 Component입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p886--platformtype.md>PlatformType</a></span> <span style="font-weight:bold">ActivePlatform</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 UI가 활성화되는 플랫폼을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p842--alignmenttype.md>AlignmentType</a></span> <span style="font-weight:bold">AlignmentOption</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">앵커의 참조 포인트를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">anchoredPosition</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">앵커 참조 포인트를 기준으로 한 UITransform의 중심 위치입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">AnchorsMax</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">오른쪽 상단 모서리가 고정되는 부모의 UITransform의 정규화된 위치입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">AnchorsMin</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">왼쪽 하단 모서리가 고정되는 부모의 UITransform의 정규화된 위치입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">OffsetMax</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">오른쪽 상단 앵커를 기준으로 한 사각형의 오른쪽 상단 모서리의 편차입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">OffsetMin</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">왼쪽 하단 앵커를 기준으로 한 사각형의 오른쪽 상단 모서리의 편차입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Pivot</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UI가 회전할 때 이용되는 정규화된 위치입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">RectSize</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UI가 갖고 있는 크기를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p907--uimodetype.md>UIModeType</a></span> <span style="font-weight:bold">UIMode</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 UI가 그려지고 있는 형태를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">UIRotation</span> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">회전 값을 오일러 각으로 표현합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">UIScale</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UI의 상대적인 크기 비율입니다. </td> </tr> </tbody> </table>

##### inherited from TransformComponent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">Position</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 부모를 기준으로 좌표를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1015--quaternion.md>Quaternion</a></span> <span style="font-weight:bold">QuaternionRotation</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 회전 값을 Quaternion으로 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">Rotation</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 회전 값을 오일러 각으로 나타냅니다. 2차원에서는 Z축을 이용하여 회전할 수 있습니다. QuaternitonRotation에 의해 동기화됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">Scale</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 크기 비율을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">WorldPosition</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 월드 기준 좌표를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">WorldRotation</span> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 월드 기준 회전 값을 오일러 각으로 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">WorldZRotation</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 월드 기준 오일러 각 회전 값 중 Z축의 값을 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">ZRotation</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 오일러 각 회전 값 중 Z축의 값을 나타냅니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Vector2&gt;</a></span></span> <span style="font-weight:bold">GetWorldCorners</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UI의 사각 영역에 해당하는 4개의 꼭지점의 좌표를 좌하단, 좌상단, 우상단, 우하단 순으로 월드 좌표계로 변환하여 배열로 가져옵니다. </td> </tr> </tbody> </table>

##### inherited from TransformComponent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1296--fastvector3.md>FastVector3</a></span></span> <span style="font-weight:bold">PositionAsFastVector3</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Position값을 FastVector3 타입으로 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Rotate</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">angle</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 엔티티를 angle만큼 반시계 방향으로 회전시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:bold">ToLocalDirection</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">worldDirection</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력 받은 방향을 월드 좌표에서 로컬 좌표로 변환합니다. Scale과 Position에 영향을 받지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:bold">ToLocalPoint</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">worldPoint</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력 받은 월드 좌표를 로컬 좌표로 변환합니다. Scale에 영향을 받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:bold">ToWorldDirection</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localDirection</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력 받은 방향을 로컬 좌표에서 월드 좌표로 변환합니다. Scale과 Position에 영향을 받지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:bold">ToWorldPoint</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localPoint</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력 받은 로컬 좌표를 월드 좌표로 변환합니다. Scale에 영향을 받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Translate</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">deltaX</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">deltaY</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 엔티티의 좌표를 deltaX, deltaY만큼 이동시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1296--fastvector3.md>FastVector3</a></span></span> <span style="font-weight:bold">WorldPositionAsFastVector3</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">WorldPosition 값을 FastVector3 타입으로 반환합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1057--uimodetypechangedevent.md>UIModeTypeChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UITransformComponent의 UIMode가 바뀌었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples
UI 엔티티 크기를 `StrecthAll`를 활용해 변경하는 예제입니다. `OffsetMin`, `OffsetMax` 값을 이용하여 상하좌우의 값의 편차를 줄 수 있습니다. 사이즈가 주는 상태일 때는 빨간색, 사이즈가 커질 떄는 초록색으로 색상이 변경됩니다.

```lua
Property:
[None]
number offset = 0
[None]
number dir = 1.0

Method:
[client only]
void OnUpdate (number delta)
{
	local offsetPerDelta = delta * 100.0 * self.dir
	self.offset = self.offset + offsetPerDelta
	 
	if self.dir > 0 and self.offset >= 100 then
		self.dir = -1.0
	elseif self.dir < 0 and self.offset <= 0 then
		self.dir = 1.0
	end
	 
	 
	local uiTransform = self.Entity.UITransformComponent
	if uiTransform then
		if uiTransform.AlignmentOption ~= AlignmentType.StretchAll then
			uiTransform.AlignmentOption = AlignmentType.StretchAll
			uiTransform.anchoredPosition = Vector2.zero
			uiTransform.OffsetMax = Vector2.zero
			uiTransform.OffsetMin = Vector2.zero
		end
		 
		uiTransform.OffsetMin = Vector2(self.offset, self.offset)
		uiTransform.OffsetMax = Vector2(-self.offset, -self.offset)
		 
	end
	 
	local guiRenderer = self.Entity.SpriteGUIRendererComponent
	if guiRenderer then
		if self.dir > 0 then
			guiRenderer.Color = Color.red
			elseif self.dir < 0 then
			guiRenderer.Color = Color.green
		else
			guiRenderer.Color = Color.white
		end
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p387--spriteguirenderercomponent.md>SpriteGUIRendererComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p842--alignmenttype.md>AlignmentType</a></span>
* <span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span>
* <span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=386 -->
