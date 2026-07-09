---
id: 1058
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UITouchBeginDragEvent"
content_sha256: 122b6ea106092607ba7fa6780648185627399bb8e902de893ec9d6b4cffe311f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# UITouchBeginDragEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `UITouchBeginDragEvent`
- 분류: `Events / UITouchBeginDragEvent`
- 페이지 ID: `1058`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 섹션별 멤버: `Properties` 3, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p1058.json) · [원본 content](../../_source/pages/p1058.md) · [원본 info](../../_source/info/p1058.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UITouchBeginDragEvent)

## 멤버 빠른 찾기

<a id="member-entity-entity-0001-45466671"></a>
### `Entity Entity`
- 종류: `Properties`
- 배지: 없음
- 설명: 이벤트가 발생한 엔티티입니다.

<a id="member-int32-touchid-0002-5852c85d"></a>
### `int32 TouchId`
- 종류: `Properties`
- 배지: 없음
- 설명: 입력 값을 나타내는 식별자입니다. 마우스 좌클릭은 -1, 우클릭은 -2, 휠 클릭은 -3입니다. 모바일 기기에서 터치는 1이고 다중 터치 시 입력 개수만큼 증가합니다.

<a id="member-vector2-touchpoint-0003-9f6004b1"></a>
### `Vector2 TouchPoint`
- 종류: `Properties`
- 배지: 없음
- 설명: 이벤트가 발생한 스크린 좌표입니다.

<a id="member-uitouchbegindragevent-entity-entity-nil-int32-touchid-0-vector2-touchpoint-vecto-0004-32a80b41"></a>
### `UITouchBeginDragEvent(Entity entity = nil, int32 touchId = 0, Vector2 touchPoint = Vector2(0, 0))`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 UITouchBeginDragEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1058 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

UI Entity를 드래그하기 시작할 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* UITouchReceiveComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트가 발생한 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">TouchId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력 값을 나타내는 식별자입니다. 마우스 좌클릭은 -1, 우클릭은 -2, 휠 클릭은 -3입니다. 모바일 기기에서 터치는 1이고 다중 터치 시 입력 개수만큼 증가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">TouchPoint</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트가 발생한 스크린 좌표입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">UITouchBeginDragEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">touchId</span> = <span style="font-weight:normal">0</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">touchPoint</span> = <span style="font-weight:normal">Vector2(0, 0)</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 UITouchBeginDragEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1058 -->
