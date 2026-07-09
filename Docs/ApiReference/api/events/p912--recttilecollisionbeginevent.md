---
id: 912
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RectTileCollisionBeginEvent"
content_sha256: 56767f3a039172c7d7b6ed07e46ae5a4f81a3114e9abe63153bc080661384778
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 7
html_tables: 7
type_badges: []
full_official_content: true
---

# RectTileCollisionBeginEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RectTileCollisionBeginEvent`
- 분류: `Events / RectTileCollisionBeginEvent`
- 페이지 ID: `912`
- 멤버 행: `7`
- 원문 HTML 표: `7`
- 섹션별 멤버: `Properties` 6, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p912.json) · [원본 content](../../_source/pages/p912.md) · [원본 info](../../_source/info/p912.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RectTileCollisionBeginEvent)

## 멤버 빠른 찾기

<a id="member-entity-entity-0001-45466671"></a>
### `Entity Entity`
- 종류: `Properties`
- 배지: 없음
- 설명: 타일과 충돌한 엔티티입니다.

<a id="member-vector2-normal-0002-82ca4524"></a>
### `Vector2 Normal`
- 종류: `Properties`
- 배지: 없음
- 설명: 충돌한 지점의 법선 벡터입니다.

<a id="member-vector2-point-0003-07ee5d2d"></a>
### `Vector2 Point`
- 종류: `Properties`
- 배지: 없음
- 설명: 충돌한 지점입니다.

<a id="member-recttileinfo-tileinfo-0004-c375fdcb"></a>
### `RectTileInfo TileInfo`
- 종류: `Properties`
- 배지: 없음
- 설명: 타일의 상세 정보입니다.

<a id="member-recttilemapcomponent-tilemap-0005-6e779f13"></a>
### `RectTileMapComponent TileMap`
- 종류: `Properties`
- 배지: 없음
- 설명: 타일이 속한 RectTileMapComponent입니다.

<a id="member-vector2int-tileposition-0006-8395bec1"></a>
### `Vector2Int TilePosition`
- 종류: `Properties`
- 배지: 없음
- 설명: 타일의 위치입니다.

<a id="member-recttilecollisionbeginevent-entity-entity-nil-recttilemapcomponent-tilemap-nil-v-0007-15711f16"></a>
### `RectTileCollisionBeginEvent(Entity entity = nil, RectTileMapComponent tileMap = nil, Vector2Int tilePosition = Vector2Int(0, 0), RectTileInfo tileInfo = nil, Vector2 point = Vector2(0, 0), Vector2 normal = Vector2(0, 0))`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 RectTileCollisionBeginEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=912 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

충돌 가능한 타일과 접촉했을 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* KinematicbodyComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">
* SideviewbodyComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일과 충돌한 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Normal</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌한 지점의 법선 벡터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Point</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌한 지점입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p640--recttileinfo.md>RectTileInfo</a></span> <span style="font-weight:bold">TileInfo</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일의 상세 정보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../components/p599--recttilemapcomponent.md>RectTileMapComponent</a></span> <span style="font-weight:bold">TileMap</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일이 속한 RectTileMapComponent입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span> <span style="font-weight:bold">TilePosition</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일의 위치입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">RectTileCollisionBeginEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">RectTileMapComponent</span> <span style="font-weight:normal">tileMap</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Vector2Int</span> <span style="font-weight:normal">tilePosition</span> = <span style="font-weight:normal">Vector2Int(0, 0)</span>, <span style="color:#3167ad">RectTileInfo</span> <span style="font-weight:normal">tileInfo</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">point</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">normal</span> = <span style="font-weight:normal">Vector2(0, 0)</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 RectTileCollisionBeginEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=912 -->
