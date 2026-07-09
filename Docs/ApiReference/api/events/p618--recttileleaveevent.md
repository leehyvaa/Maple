---
id: 618
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RectTileLeaveEvent"
content_sha256: 835ae242b607749225eddf878c76cae94dd99462f072c3ad4eb3e32e7c6e35e0
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 6
html_tables: 6
type_badges: []
full_official_content: true
---

# RectTileLeaveEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RectTileLeaveEvent`
- 분류: `Events / RectTileLeaveEvent`
- 페이지 ID: `618`
- 멤버 행: `6`
- 원문 HTML 표: `6`
- 섹션별 멤버: `Properties` 5, `Constructors` 1
- 배지: `Deprecated` 1

## 소스

[원본 API JSON](../../_source/api/p618.json) · [원본 content](../../_source/pages/p618.md) · [원본 info](../../_source/info/p618.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RectTileLeaveEvent)

## 멤버 빠른 찾기

<a id="member-entity-entity-0001-45466671"></a>
### `Entity Entity`
- 종류: `Properties`
- 배지: 없음
- 설명: 타일과 충돌한 엔티티입니다.

<a id="member-kinematicbodycomponent-kinematicbody-0002-9f473dae"></a>
### `KinematicbodyComponent Kinematicbody`
- 종류: `Properties`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 프로퍼티입니다. Entity 프로퍼티를 사용하세요.

<a id="member-recttileinfo-tileinfo-0003-c375fdcb"></a>
### `RectTileInfo TileInfo`
- 종류: `Properties`
- 배지: 없음
- 설명: 타일의 상세 정보입니다.

<a id="member-recttilemapcomponent-tilemap-0004-6e779f13"></a>
### `RectTileMapComponent TileMap`
- 종류: `Properties`
- 배지: 없음
- 설명: 이벤트가 발생한 타일을 소유하고 있는 RectTileMapComponent입니다.

<a id="member-vector2int-tileposition-0005-8395bec1"></a>
### `Vector2Int TilePosition`
- 종류: `Properties`
- 배지: 없음
- 설명: 타일의 위치입니다.

<a id="member-recttileleaveevent-kinematicbodycomponent-kinematicbody-nil-recttilemapcomponent-0006-b709c2c4"></a>
### `RectTileLeaveEvent(KinematicbodyComponent kinematicbody = nil, RectTileMapComponent tileMap = nil, Vector2Int tilePosition = Vector2Int(0, 0), RectTileInfo tileInfo = nil, Entity entity = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 RectTileLeaveEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=618 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

특정 사각형 타일에서 벗어났을 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* KinematicbodyComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">
* SideviewbodyComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일과 충돌한 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../components/p598--kinematicbodycomponent.md>KinematicbodyComponent</a></span> <span style="font-weight:bold">Kinematicbody</span> <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 프로퍼티입니다. Entity 프로퍼티를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p640--recttileinfo.md>RectTileInfo</a></span> <span style="font-weight:bold">TileInfo</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일의 상세 정보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../components/p599--recttilemapcomponent.md>RectTileMapComponent</a></span> <span style="font-weight:bold">TileMap</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트가 발생한 타일을 소유하고 있는 RectTileMapComponent입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1020--vector2int.md>Vector2Int</a></span> <span style="font-weight:bold">TilePosition</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타일의 위치입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">RectTileLeaveEvent</span>(<span style="color:#3167ad">KinematicbodyComponent</span> <span style="font-weight:normal">kinematicbody</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">RectTileMapComponent</span> <span style="font-weight:normal">tileMap</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Vector2Int</span> <span style="font-weight:normal">tilePosition</span> = <span style="font-weight:normal">Vector2Int(0, 0)</span>, <span style="color:#3167ad">RectTileInfo</span> <span style="font-weight:normal">tileInfo</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 RectTileLeaveEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=618 -->
