---
id: 1060
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UITouchDragEvent"
content_sha256: 4208d4484e25f6d4db96afd059575feae867db3d2ee4fadd4484b4a7d8249fd3
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 5
type_badges: []
full_official_content: true
---

# UITouchDragEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `UITouchDragEvent`
- 분류: `Events / UITouchDragEvent`
- 페이지 ID: `1060`
- 멤버 행: `5`
- 원문 HTML 표: `5`
- 섹션별 멤버: `Properties` 4, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p1060.json) · [원본 content](../../_source/pages/p1060.md) · [원본 info](../../_source/info/p1060.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UITouchDragEvent)

## 멤버 빠른 찾기

<a id="member-entity-entity-0001-45466671"></a>
### `Entity Entity`
- 종류: `Properties`
- 배지: 없음
- 설명: 이벤트가 발생한 엔티티입니다.

<a id="member-vector2-touchdelta-0002-66ae9c31"></a>
### `Vector2 TouchDelta`
- 종류: `Properties`
- 배지: 없음
- 설명: 터치 또는 커서가 이동한 거리입니다.

<a id="member-int32-touchid-0003-5852c85d"></a>
### `int32 TouchId`
- 종류: `Properties`
- 배지: 없음
- 설명: 입력 값을 나타내는 식별자입니다. 마우스 좌클릭은 -1, 우클릭은 -2, 휠 클릭은 -3입니다. 모바일 기기에서 터치는 1이고 다중 터치 시 입력 개수만큼 증가합니다.

<a id="member-vector2-touchpoint-0004-9f6004b1"></a>
### `Vector2 TouchPoint`
- 종류: `Properties`
- 배지: 없음
- 설명: 이벤트가 발생한 스크린 좌표입니다.

<a id="member-uitouchdragevent-entity-entity-nil-vector2-touchdelta-vector2-0-0-int32-touchid--0005-abc4d1b7"></a>
### `UITouchDragEvent(Entity entity = nil, Vector2 touchDelta = Vector2(0, 0), int32 touchId = 0, Vector2 touchPoint = Vector2(0, 0))`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 UITouchDragEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1060 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

UI Entity를 드래그 중일 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* UITouchReceiveComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트가 발생한 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">TouchDelta</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">터치 또는 커서가 이동한 거리입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">TouchId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력 값을 나타내는 식별자입니다. 마우스 좌클릭은 -1, 우클릭은 -2, 휠 클릭은 -3입니다. 모바일 기기에서 터치는 1이고 다중 터치 시 입력 개수만큼 증가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">TouchPoint</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트가 발생한 스크린 좌표입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">UITouchDragEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">touchDelta</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">touchId</span> = <span style="font-weight:normal">0</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">touchPoint</span> = <span style="font-weight:normal">Vector2(0, 0)</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 UITouchDragEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1060 -->
