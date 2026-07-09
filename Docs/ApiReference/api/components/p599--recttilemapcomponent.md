---
id: 599
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/RectTileMapComponent"
content_sha256: 7fcbcb1825bd7c4fe9dfc6f6e04db1720c411c6c8052f5cce2d09c2b643dd549
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 32
html_tables: 32
type_badges: []
full_official_content: true
---

# RectTileMapComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RectTileMapComponent`
- 분류: `Components / RectTileMapComponent`
- 페이지 ID: `599`
- 멤버 행: `32`
- 원문 HTML 표: `32`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 11, `Methods` 20, `Events` 1
- 배지: `Sync` 4, `ReadOnly` 5, `HideFromInspector` 2

## 소스

[원본 API JSON](../../_source/api/p599.json) · [원본 content](../../_source/pages/p599.md) · [원본 info](../../_source/info/p599.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/RectTileMapComponent)

## 멤버 빠른 찾기

<a id="member-vector2-gridsize-0001-143dd9fd"></a>
### `Vector2 GridSize`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 격자의 크기입니다.

<a id="member-boolean-ignoremaplayercheck-0002-fd6014cd"></a>
### `boolean IgnoreMapLayerCheck`
- 종류: `Properties`
- 배지: 없음
- 설명: SortingLayer에 Map Layer 이름을 지정했을 때 자동 치환을 수행하지 않습니다.

<a id="member-boolean-isoddgridposition-0003-ff1f0a44"></a>
### `boolean IsOddGridPosition`
- 종류: `Properties`
- 배지: 없음
- 설명: 타일맵을 그리드의 기준점과 어긋나게 배치합니다.

<a id="member-int32-orderinlayer-0004-6e358d3f"></a>
### `int32 OrderInLayer`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 같은 Layer 내의 우선순위를 결정합니다. 수가 클수록 앞에 보입니다.

<a id="member-boolean-physicsinteractable-0005-d0f50d24"></a>
### `boolean PhysicsInteractable`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: true일 경우 Physics 기능을 사용하는 Dynamic 강체(PhysicRigidbody)와 충돌할 수 있습니다.

<a id="member-string-sortinglayer-0006-6adc8ef8"></a>
### `string SortingLayer`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 2개 이상의 Entity가 겹쳤을 때 Sorting Layer에 따라 보이는 우선순위가 결정됩니다.

<a id="member-int32-tilecount-0007-9bc6f7f4"></a>
### `int32 TileCount`
- 종류: `Properties`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 현재 배치되어 있는 타일의 총 개수입니다.

<a id="member-string-tilesetruid-0008-576aa41f"></a>
### `string TileSetRUID`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 타일셋의 RUID입니다.

<a id="member-boolean-enable-0009-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0010-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0011-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-boxfill-int32-tileindex-vector2int-from-vector2int-to-0012-e3272f58"></a>
### `void BoxFill(int32 tileIndex, Vector2Int from, Vector2Int to)`
- 종류: `Methods`
- 배지: 없음
- 설명: from부터 to까지의 사각형 영역에 타일을 배치합니다. tileIndex는 타일의 인덱스 번호입니다.

<a id="member-void-boxfill-string-tilename-vector2int-from-vector2int-to-0013-3d096831"></a>
### `void BoxFill(string tileName, Vector2Int from, Vector2Int to)`
- 종류: `Methods`
- 배지: 없음
- 설명: from부터 to까지의 사각형 영역에 타일을 배치합니다. tileName은 타일의 Name 프로퍼티입니다.

<a id="member-void-boxremove-vector2int-from-vector2int-to-0014-c49699fd"></a>
### `void BoxRemove(Vector2Int from, Vector2Int to)`
- 종류: `Methods`
- 배지: 없음
- 설명: from부터 to까지의 사각형 영역의 타일을 제거합니다.

<a id="member-void-clear-0015-56766c39"></a>
### `void Clear()`
- 종류: `Methods`
- 배지: 없음
- 설명: 타일들을 모두 제거합니다.

<a id="member-list-vector2int-getalltilepositions-0016-45f45b34"></a>
### `List<Vector2Int> GetAllTilePositions()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 타일맵에 존재하는 모든 타일들의 위치 리스트를 반환합니다.

<a id="member-recttileinfo-gettile-int32-cellpositionx-int32-cellpositiony-0017-69759cca"></a>
### `RectTileInfo GetTile(int32 cellPositionX, int32 cellPositionY)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 위치에 있는 타일의 정보를 반환합니다.

<a id="member-recttileinfo-gettile-vector2int-cellposition-0018-28155a48"></a>
### `RectTileInfo GetTile(Vector2Int cellPosition)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 위치에 있는 타일의 정보를 반환합니다.

<a id="member-void-removetile-int32-cellpositionx-int32-cellpositiony-0019-9c3e7c4c"></a>
### `void RemoveTile(int32 cellPositionX, int32 cellPositionY)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 위치의 타일을 제거합니다.

<a id="member-void-removetile-vector2int-cellposition-0020-f0c95331"></a>
### `void RemoveTile(Vector2Int cellPosition)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 위치의 타일을 제거합니다.

<a id="member-void-reset-0021-6f513017"></a>
### `void Reset()`
- 종류: `Methods`
- 배지: 없음
- 설명: 타일맵을 초기 상태로 되돌립니다.

<a id="member-void-settile-int32-tileindex-int32-cellpositionx-int32-cellpositiony-0022-ca28d58d"></a>
### `void SetTile(int32 tileIndex, int32 cellPositionX, int32 cellPositionY)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 위치에 타일을 배치합니다. tileIndex는 타일의 인덱스 번호입니다.

<a id="member-void-settile-int32-tileindex-vector2int-cellposition-0023-3013bca2"></a>
### `void SetTile(int32 tileIndex, Vector2Int cellPosition)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 위치에 타일을 배치합니다. tileIndex는 타일의 인덱스 번호입니다.

<a id="member-void-settile-string-tilename-int32-cellpositionx-int32-cellpositiony-0024-4f420d93"></a>
### `void SetTile(string tileName, int32 cellPositionX, int32 cellPositionY)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 위치에 타일을 배치합니다. tileName은 타일의 Name 프로퍼티입니다.

<a id="member-void-settile-string-tilename-vector2int-cellposition-0025-0c8e59c7"></a>
### `void SetTile(string tileName, Vector2Int cellPosition)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 위치에 타일을 배치합니다. tileName은 타일의 Name 프로퍼티입니다.

<a id="member-vector2int-tocellposition-float-worldpositionx-float-worldpositiony-0026-5ea8df84"></a>
### `Vector2Int ToCellPosition(float worldPositionX, float worldPositionY)`
- 종류: `Methods`
- 배지: 없음
- 설명: 실수형 월드 공간 좌표를 정수형 타일맵 공간 좌표로 변환합니다.

<a id="member-vector2int-tocellposition-vector3-worldposition-0027-0ad15da7"></a>
### `Vector2Int ToCellPosition(Vector3 worldPosition)`
- 종류: `Methods`
- 배지: 없음
- 설명: 실수형 월드 공간 좌표를 정수형 타일맵 공간 좌표로 변환합니다.

<a id="member-vector3-toworldposition-int32-cellpositionx-int32-cellpositiony-0028-1951eedb"></a>
### `Vector3 ToWorldPosition(int32 cellPositionX, int32 cellPositionY)`
- 종류: `Methods`
- 배지: 없음
- 설명: 정수형 타일맵 공간 좌표를 실수형 월드 공간 좌표로 변환합니다.

<a id="member-vector3-toworldposition-vector2int-cellposition-0029-0ecbc180"></a>
### `Vector3 ToWorldPosition(Vector2Int cellPosition)`
- 종류: `Methods`
- 배지: 없음
- 설명: 정수형 타일맵 공간 좌표를 실수형 월드 공간 좌표로 변환합니다.

<a id="member-boolean-isclient-0030-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0031-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-orderinlayerchangedevent-0032-491b88a0"></a>
### `OrderInLayerChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Component의 OrderInLayer가 변경되었을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=599 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

사각형 타일맵 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">GridSize</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">격자의 크기입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IgnoreMapLayerCheck</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">SortingLayer에 Map Layer 이름을 지정했을 때 자동 치환을 수행하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsOddGridPosition</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일맵을 그리드의 기준점과 어긋나게 배치합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">OrderInLayer</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">같은 Layer 내의 우선순위를 결정합니다. 수가 클수록 앞에 보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">PhysicsInteractable</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true일 경우 Physics 기능을 사용하는 Dynamic 강체(PhysicRigidbody)와 충돌할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">SortingLayer</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">2개 이상의 Entity가 겹쳤을 때 Sorting Layer에 따라 보이는 우선순위가 결정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">TileCount</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 배치되어 있는 타일의 총 개수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">TileSetRUID</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일셋의 RUID입니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BoxFill</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">tileIndex</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">to</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">from부터 to까지의 사각형 영역에 타일을 배치합니다. tileIndex는 타일의 인덱스 번호입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BoxFill</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">tileName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">to</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">from부터 to까지의 사각형 영역에 타일을 배치합니다. tileName은 타일의 Name 프로퍼티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BoxRemove</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">to</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">from부터 to까지의 사각형 영역의 타일을 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Clear</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일들을 모두 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1012--list-1.md>List&lt;Vector2Int&gt;</a></span></span> <span style="font-weight:bold">GetAllTilePositions</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 타일맵에 존재하는 모든 타일들의 위치 리스트를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p640--recttileinfo.md>RectTileInfo</a></span></span> <span style="font-weight:bold">GetTile</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionX</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionY</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 위치에 있는 타일의 정보를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p640--recttileinfo.md>RectTileInfo</a></span></span> <span style="font-weight:bold">GetTile</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">cellPosition</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 위치에 있는 타일의 정보를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RemoveTile</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionX</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionY</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 위치의 타일을 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RemoveTile</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">cellPosition</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 위치의 타일을 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Reset</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일맵을 초기 상태로 되돌립니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetTile</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">tileIndex</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionX</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionY</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 위치에 타일을 배치합니다. tileIndex는 타일의 인덱스 번호입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetTile</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">tileIndex</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">cellPosition</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 위치에 타일을 배치합니다. tileIndex는 타일의 인덱스 번호입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetTile</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">tileName</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionX</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionY</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 위치에 타일을 배치합니다. tileName은 타일의 Name 프로퍼티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetTile</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">tileName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">cellPosition</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 위치에 타일을 배치합니다. tileName은 타일의 Name 프로퍼티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">ToCellPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">worldPositionX</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">worldPositionY</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">실수형 월드 공간 좌표를 정수형 타일맵 공간 좌표로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">ToCellPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">worldPosition</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">실수형 월드 공간 좌표를 정수형 타일맵 공간 좌표로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:bold">ToWorldPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionX</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">cellPositionY</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">정수형 타일맵 공간 좌표를 실수형 월드 공간 좌표로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:bold">ToWorldPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:normal">cellPosition</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">정수형 타일맵 공간 좌표를 실수형 월드 공간 좌표로 변환합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p409--orderinlayerchangedevent.md>OrderInLayerChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Component의 OrderInLayer가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples
밟고 있는 타일에 따라 이동 속력이 바뀌는 예제입니다.

```lua
Method:
[client only]
void OnUpdate ()
{
	if _UserService.LocalPlayer ~= self.Entity then
		return
	end
	 
	local transform = self.Entity.TransformComponent
	local movement = self.Entity.MovementComponent
	local tilemap = self.Entity.CurrentMap:GetFirstChildComponentByTypeName("RectTileMapComponent")
	 
	local worldPos = transform.WorldPosition
	 
	-- 월드 공간 좌표를 타일맵 공간 좌표로 변환
	local cellPos = tilemap:ToCellPosition(worldPos)
	  
	-- 현재 위치에 있는 타일 정보 조회
	local tileInfo = tilemap:GetTile(cellPos)
	 
	if tileInfo == nil then
		return
	end
	 
	if (tileInfo.Name == "Fast Tile") then
		movement.InputSpeed = 2.4
	elseif (tileInfo.Name == "Slow Tile") then
		movement.InputSpeed = 1.2
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p374--movementcomponent.md>MovementComponent</a></span>
* <span style="color:#3167ad"><a href=p463--transformcomponent.md>TransformComponent</a></span>
* <span style="color:#3167ad"><a href=../services/p311--userservice.md>UserService</a></span>
* [RectTileMap의 활용](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p589.md)
* [SideViewRectTile모드로 맵 만들기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p758.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=599 -->
