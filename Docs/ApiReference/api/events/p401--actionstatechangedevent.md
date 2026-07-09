---
id: 401
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ActionStateChangedEvent"
content_sha256: c881f3c2ea73e61a08b10ba3c50fbb575e1e4dca00f6087b1526ffd5c4ed4a8b
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 7
html_tables: 7
type_badges: []
full_official_content: true
---

# ActionStateChangedEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ActionStateChangedEvent`
- 분류: `Events / ActionStateChangedEvent`
- 페이지 ID: `401`
- 멤버 행: `7`
- 원문 HTML 표: `7`
- 섹션별 멤버: `Properties` 6, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p401.json) · [원본 content](../../_source/pages/p401.md) · [원본 info](../../_source/info/p401.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ActionStateChangedEvent)

## 멤버 빠른 찾기

<a id="member-string-coreactionname-0001-00967030"></a>
### `string CoreActionName`
- 종류: `Properties`
- 배지: 없음
- 설명: 아바타의 맨몸 액션입니다.

<a id="member-int32-endframeindex-0002-9c15f38f"></a>
### `int32 EndFrameIndex`
- 종류: `Properties`
- 배지: 없음
- 설명: 재생되는 애니메이션의 끝 프레임을 지정합니다. 애니메이션의 총 프레임 개수를 넘을 수 없습니다.

<a id="member-string-partsactionname-0003-18eddd7c"></a>
### `string PartsActionName`
- 종류: `Properties`
- 배지: 없음
- 설명: 아바타 장착 아이템의 액션입니다. 얼굴 장식은 포함되지 않습니다.

<a id="member-float-playrate-0004-5dea5235"></a>
### `float PlayRate`
- 종류: `Properties`
- 배지: 없음
- 설명: 애니메이션 재생 속도입니다.

<a id="member-spriteanimclipplaytype-playtype-0005-20c01132"></a>
### `SpriteAnimClipPlayType PlayType`
- 종류: `Properties`
- 배지: 없음
- 설명: 재생 방식입니다. Onetime은 순서대로 한번만 재생, Loop는 순서대로 반복 재생, ZigzagLoop는 순차 재생과 역순 재생을 반복합니다. 이때 겹치는 순서는 연달아 재생하지 않습니다.

<a id="member-int32-startframeindex-0006-332b46f4"></a>
### `int32 StartFrameIndex`
- 종류: `Properties`
- 배지: 없음
- 설명: 재생되는 애니메이션의 시작 프레임을 지정합니다. 시작 프레임은 EndFramdIndex 값을 넘을 수 없습니다.

<a id="member-actionstatechangedevent-string-coreactionname-string-partsactionname-float-playr-0007-7d1cb298"></a>
### `ActionStateChangedEvent(string coreActionName = "", string partsActionName = "", float playRate = 1, SpriteAnimClipPlayType playType = SpriteAnimClipPlayType.Loop, int32 startFrameIndex = 0, int32 endFrameIndex = 2147483647)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 ActionStateChangedEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=401 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

액션 상태가 변경될 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* AvatarBodyActionSelectorComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">CoreActionName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타의 맨몸 액션입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">EndFrameIndex</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">재생되는 애니메이션의 끝 프레임을 지정합니다. 애니메이션의 총 프레임 개수를 넘을 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">PartsActionName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타 장착 아이템의 액션입니다. 얼굴 장식은 포함되지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">PlayRate</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 재생 속도입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p895--spriteanimclipplaytype.md>SpriteAnimClipPlayType</a></span> <span style="font-weight:bold">PlayType</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">재생 방식입니다. Onetime은 순서대로 한번만 재생, Loop는 순서대로 반복 재생, ZigzagLoop는 순차 재생과 역순 재생을 반복합니다. 이때 겹치는 순서는 연달아 재생하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">StartFrameIndex</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">재생되는 애니메이션의 시작 프레임을 지정합니다. 시작 프레임은 EndFramdIndex 값을 넘을 수 없습니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">ActionStateChangedEvent</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">coreActionName</span> = <span style="font-weight:normal">""</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">partsActionName</span> = <span style="font-weight:normal">""</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">playRate</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad">SpriteAnimClipPlayType</span> <span style="font-weight:normal">playType</span> = <span style="font-weight:normal">SpriteAnimClipPlayType.Loop</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">startFrameIndex</span> = <span style="font-weight:normal">0</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">endFrameIndex</span> = <span style="font-weight:normal">2147483647</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 ActionStateChangedEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=401 -->
